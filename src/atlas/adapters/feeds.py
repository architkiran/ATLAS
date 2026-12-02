"""RSS / XML / JSON feed adapters: Teamtailor, Personio, We Work Remotely, Remotive.

Formats follow docs/sources/RESEARCH_SOURCES.md. Contract tests use hand-written fixtures; none of these is
operational until a live smoke run succeeds. Date semantics are deliberately conservative: a field is marked
ORIGINAL_PUBLISH only when the vendor documents it as FIRST publication, which none of these do yet.

XML safety: defusedxml is not available, so any payload containing a DOCTYPE or ENTITY declaration is rejected
before it reaches ElementTree (blocks billion-laughs / external-entity tricks).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import ClassVar

import httpx

from atlas.adapters.ats import _mk
from atlas.adapters.base import USER_AGENT, Adapter, AdapterError, ErrorClass, classify, strip_html
from atlas.contracts.models import TimestampSemantics as S


def safe_xml(content: bytes | str) -> ET.Element:
    """Parse XML after refusing DTD/entity declarations. Raises AdapterError(PARSE)."""
    raw = content.encode("utf-8", "replace") if isinstance(content, str) else content
    head = raw.upper()
    if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
        raise AdapterError(ErrorClass.PARSE, "xml with DOCTYPE/ENTITY rejected")
    try:
        return ET.fromstring(raw)
    except ET.ParseError as e:
        raise AdapterError(ErrorClass.PARSE, repr(e)) from e


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _child(el: ET.Element, name: str) -> ET.Element | None:
    """First direct child whose local (namespace-free) name matches."""
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def _text(el: ET.Element | None, name: str | None = None) -> str | None:
    node = _child(el, name) if (el is not None and name) else el
    if node is None or node.text is None:
        return None
    t = node.text.strip()
    return t or None


def _rfc822(v: str | None) -> str | None:
    """RSS pubDate (RFC 822) -> ISO string usable by Adapter._date; ISO input passes through."""
    if not v:
        return None
    try:
        dt = parsedate_to_datetime(v)
    except (TypeError, ValueError, IndexError):
        return v
    if dt is None:
        return v
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()


class _XmlFeed(Adapter):
    """Single GET, XML body. Subclasses implement parse(root, ...)."""

    async def _get_root(self, url: str) -> ET.Element:
        try:
            r = await self.client.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
        except httpx.HTTPError as e:
            raise AdapterError(ErrorClass.NETWORK, str(e)) from e
        classify(r)
        return safe_xml(r.content)

    async def fetch(self, slug: str, source_id: str | None = None):
        root = await self._get_root(self.endpoint(slug))
        try:
            return self.parse(root, slug, source_id or f"{self.platform}:{slug}", datetime.now(timezone.utc))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            raise AdapterError(ErrorClass.PARSE, repr(e)) from e


def _rss_items(root: ET.Element) -> list[ET.Element]:
    if _local(root.tag) != "rss":
        raise AdapterError(ErrorClass.PARSE, f"expected <rss>, got <{_local(root.tag)}>")
    channel = _child(root, "channel")
    if channel is None:
        raise AdapterError(ErrorClass.PARSE, "rss without <channel>")
    return [c for c in channel if _local(c.tag) == "item"]


class Teamtailor(_XmlFeed):
    """Official RSS guide (support.teamtailor.com 'RSS feed how-to'): /jobs.rss, params offset + per_page (default 100).
    Slug is the career-site subdomain (may include a region label, e.g. 'acme.na': UNVERIFIED)."""
    platform = "teamtailor"
    # Guide calls pubDate the publication date but does not say FIRST publication: UNKNOWN until a live run proves it.
    date_semantics = {"pubDate": S.UNKNOWN}
    PER_PAGE = 100
    MAX_PAGES = 20

    def endpoint(self, slug): return f"https://{slug}.teamtailor.com/jobs.rss"

    async def fetch(self, slug, source_id=None):
        sid = source_id or f"{self.platform}:{slug}"
        out: list = []
        self.complete = False
        for page in range(self.MAX_PAGES):
            root = await self._get_root(f"{self.endpoint(slug)}?per_page={self.PER_PAGE}&offset={page * self.PER_PAGE}")
            try:
                batch = self.parse(root, slug, sid, datetime.now(timezone.utc))
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                raise AdapterError(ErrorClass.PARSE, repr(e)) from e
            out += batch
            if len(batch) < self.PER_PAGE:
                self.complete = True
                break
        return out

    def parse(self, root, slug, sid, now):
        out = []
        for it in _rss_items(root):
            link = _text(it, "link")
            ext = _text(it, "guid") or link
            if not ext or not link:
                continue
            # Teamtailor adds namespaced extras (department, locations); element names UNVERIFIED, matched by local name.
            loc_el = _child(it, "locations")
            locs = [_text(c, "name") or _text(c, "city") or _text(c) for c in (loc_el if loc_el is not None else [])]
            loc = "; ".join(x for x in locs if x) or _text(it, "location")
            out.append(_mk(self.platform, sid, slug, ext, _text(it, "title"), loc, strip_html(_text(it, "description") or ""),
                           link, now, [self._date("pubDate", _rfc822(_text(it, "pubDate")))],
                           dept=_text(it, "department"), extra={"remote_status": _text(it, "remoteStatus")}))
        return out


class Personio(_XmlFeed):
    """Official: developer.personio.de 'Retrieving open job positions' -> https://{company}.jobs.personio.de/xml.
    Root <workzag-jobs> with <position> children."""
    platform = "personio"
    date_semantics = {"createdAt": S.CREATED}  # creation of the position record, not publication

    def endpoint(self, slug): return f"https://{slug}.jobs.personio.de/xml"

    def parse(self, root, slug, sid, now):
        if _local(root.tag) != "workzag-jobs":
            raise AdapterError(ErrorClass.PARSE, f"expected <workzag-jobs>, got <{_local(root.tag)}>")
        out = []
        for pos in (c for c in root if _local(c.tag) == "position"):
            pid = _text(pos, "id")
            if not pid:
                continue
            offices = [_text(pos, "office")]
            extra_off = _child(pos, "additionalOffices")
            if extra_off is not None:
                offices += [_text(o) for o in extra_off]
            parts = []
            descs = _child(pos, "jobDescriptions")
            for d in (descs if descs is not None else []):
                name, value = _text(d, "name"), _text(d, "value")
                parts.append(f"<h3>{name}</h3>{value or ''}" if name else (value or ""))
            url = f"https://{slug}.jobs.personio.de/job/{pid}"
            out.append(_mk(self.platform, sid, slug, pid, _text(pos, "name"), "; ".join(o for o in offices if o),
                           strip_html("".join(parts)), url, now, [self._date("createdAt", _text(pos, "createdAt"))],
                           name=_text(pos, "subcompany"), emp=_text(pos, "employmentType"), dept=_text(pos, "department"),
                           extra={"schedule": _text(pos, "schedule"), "seniority": _text(pos, "seniority"),
                                  "yearsOfExperience": _text(pos, "yearsOfExperience"),
                                  "recruitingCategory": _text(pos, "recruitingCategory")}))
        return out


class WeWorkRemotely(_XmlFeed):
    """weworkremotely.com/remote-job-rss-feed: all jobs at /remote-jobs.rss, per category at /categories/{key}.rss.
    Slug = category key (e.g. 'remote-programming-jobs', documented example) or 'all'.
    UNVERIFIED: other category keys (e.g. a data category) and item fields beyond title/link/pubDate/description;
    titles are commonly 'Company: Role' and <region> carries location. Terms: attribute with a link back to WWR."""
    platform = "weworkremotely"
    date_semantics = {"pubDate": S.UNKNOWN}  # research: pubDate expected, semantics UNVERIFIED
    attribution: ClassVar[str] = "Jobs via We Work Remotely (https://weworkremotely.com)"

    def endpoint(self, slug):
        if slug in ("all", "", "remote-jobs"):
            return "https://weworkremotely.com/remote-jobs.rss"
        return f"https://weworkremotely.com/categories/{slug}.rss"

    def parse(self, root, slug, sid, now):
        out = []
        for it in _rss_items(root):
            link = _text(it, "link")
            ext = _text(it, "guid") or link
            if not ext or not link:
                continue
            raw_title = _text(it, "title") or ""
            company, title = (raw_title.split(":", 1) if ":" in raw_title else (None, raw_title))
            out.append(_mk(self.platform, sid, slug, ext, title, _text(it, "region"),
                           strip_html(_text(it, "description") or ""), link, now,
                           [self._date("pubDate", _rfc822(_text(it, "pubDate")))],
                           name=(company or "").strip() or None, emp=_text(it, "type"),
                           extra={"category": _text(it, "category"), "attribution": self.attribution}))
        return out


class Remotive(Adapter):
    """Official: github.com/remotive-com/remote-jobs-api. GET /api/remote-jobs (params category, company_name, search, limit).
    Terms: at most ~4 requests/day (>2/min blocked), data delayed 24h, must link back and name Remotive, no resale.
    Slug = category slug or 'all'. Scheduler must honour min_interval_hours."""
    platform = "remotive"
    # 'publication_date' = publication on remotive.com, 24h delayed. Not documented as first publication: UNKNOWN.
    date_semantics = {"publication_date": S.UNKNOWN}
    min_interval_hours: ClassVar[int] = 6
    data_delay_hours: ClassVar[int] = 24
    attribution: ClassVar[str] = "Jobs via Remotive (https://remotive.com)"

    def endpoint(self, slug):
        base = "https://remotive.com/api/remote-jobs"
        return base if slug in ("all", "") else f"{base}?category={slug}"

    def parse(self, p, slug, sid, now):
        out = []
        for j in p["jobs"]:
            out.append(_mk(self.platform, sid, slug, j["id"], j["title"], j.get("candidate_required_location"),
                           strip_html(j.get("description", "")), j["url"], now,
                           [self._date("publication_date", j.get("publication_date"))], name=j.get("company_name"),
                           emp=j.get("job_type"), dept=j.get("category"),
                           extra={"salary": j.get("salary") or None, "tags": j.get("tags") or [],
                                  "attribution": self.attribution}))
        return out
