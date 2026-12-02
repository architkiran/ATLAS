"""schema.org JobPosting extraction from <script type="application/ld+json"> blocks on employer career pages.

datePosted is mapped with UNKNOWN semantics: sites commonly refresh it (SEO reposting), so it can never qualify a job
as verified-fresh on its own. validThrough is an expiry, not a posting date, so it goes to extra, not dates.
"""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import httpx

from atlas.adapters.base import USER_AGENT, Adapter, AdapterError, ErrorClass, classify, parse_dt, strip_html
from atlas.contracts.models import DateField, RawPosting
from atlas.contracts.models import TimestampSemantics as S

MAX_PAGE_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 3
_SCRIPT = re.compile(r"""(?is)<script\b[^>]*\btype\s*=\s*["']?application/ld\+json["']?[^>]*>(.*?)</script\s*>""")
_BLOCKED_SUFFIXES = (".localhost", ".local", ".internal", ".localdomain", ".home.arpa", ".lan", ".corp")
_NUMERIC_HOST = re.compile(r"^(0x[0-9a-f]+|[0-9]+)(\.(0x[0-9a-f]+|[0-9]+))*\.?$", re.I)


def safe_public_url(url: str) -> bool:
    """SSRF guard: https only, default port, a dotted DNS name, never an IP literal (v4, v6, decimal/hex/octal forms),
    localhost or an internal-only suffix. Hostname-level only: it does NOT resolve DNS, so a public name pointing at a
    private address is not caught here (the fetch runs from CI runners, not a private network)."""
    try:
        u = urlparse((url or "").strip())
        port = u.port
    except ValueError:
        return False
    if u.scheme != "https" or port not in (None, 443) or u.username or u.password:
        return False
    host = (u.hostname or "").rstrip(".").lower()
    if not host or "." not in host or host == "localhost" or host.endswith(_BLOCKED_SUFFIXES):
        return False
    if _NUMERIC_HOST.match(host):
        return False
    try:
        ipaddress.ip_address(host.strip("[]"))
        return False
    except ValueError:
        pass
    return bool(re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?)+", host))


def _types(node: dict) -> set[str]:
    t = node.get("@type")
    vals = t if isinstance(t, list) else [t]
    return {str(v).rsplit("/", 1)[-1] for v in vals if v}


def _walk(obj, out: list[dict], depth: int = 0) -> None:
    if depth > 6:
        return
    if isinstance(obj, list):
        for x in obj:
            _walk(x, out, depth + 1)
    elif isinstance(obj, dict):
        if "JobPosting" in _types(obj):
            out.append(obj)
            return
        if "@graph" in obj:
            _walk(obj["@graph"], out, depth + 1)
        for k in ("mainEntity", "itemListElement", "item"):
            if k in obj:
                _walk(obj[k], out, depth + 1)


def _first(v):
    return v[0] if isinstance(v, list) and v else v


def _str(v) -> str | None:
    v = _first(v)
    if isinstance(v, dict):
        v = v.get("name") or v.get("@value") or v.get("value")
    if v is None:
        return None
    s = str(v).strip()
    return s or None


def _location(jp: dict) -> str | None:
    locs = jp.get("jobLocation")
    out = []
    for loc in (locs if isinstance(locs, list) else [locs]):
        if not loc:
            continue
        if isinstance(loc, str):
            out.append(loc.strip())
            continue
        addr = loc.get("address") if isinstance(loc, dict) else None
        if isinstance(addr, str):
            out.append(addr.strip())
        elif isinstance(addr, dict):
            parts = [_str(addr.get(k)) for k in ("addressLocality", "addressRegion", "addressCountry")]
            joined = ", ".join(p for p in parts if p)
            if joined:
                out.append(joined)
        elif isinstance(loc, dict) and _str(loc.get("name")):
            out.append(_str(loc.get("name")))
    seen = list(dict.fromkeys(x for x in out if x))
    if not seen and str(_first(jp.get("jobLocationType")) or "").upper() == "TELECOMMUTE":
        return "Remote"
    return "; ".join(seen) or None


def _identifier(jp: dict) -> str | None:
    ident = _first(jp.get("identifier"))
    if isinstance(ident, dict):
        return _str(ident.get("value")) or _str(ident.get("@id"))
    return _str(ident)


def _salary(v) -> dict | None:
    v = _first(v)
    if not isinstance(v, dict):
        return None
    val = v.get("value")
    if isinstance(val, dict):
        return {"currency": v.get("currency"), "min": val.get("minValue"), "max": val.get("maxValue"),
                "value": val.get("value"), "unit": val.get("unitText")}
    return {"currency": v.get("currency"), "value": val, "unit": v.get("unitText")}


def extract_jobpostings(html: str, page_url: str, source_id: str, now: datetime) -> list[RawPosting]:
    nodes: list[dict] = []
    for block in _SCRIPT.findall(html or ""):
        txt = block.strip().removeprefix("<!--").removesuffix("-->").strip()
        try:
            data = json.loads(txt, strict=False)
        except ValueError:
            continue  # one broken block must not hide the others
        _walk(data, nodes)
    host = (urlparse(page_url).hostname or "").lower()
    out: list[RawPosting] = []
    for jp in nodes:
        title = _str(jp.get("title")) or _str(jp.get("name"))
        if not title:
            continue
        url = _str(jp.get("url"))
        url = urljoin(page_url, url) if url else page_url
        ext = _identifier(jp) or (url if url != page_url else None) \
            or hashlib.sha1(f"{page_url}|{title}".encode()).hexdigest()[:16]
        dates = []
        dp = parse_dt(_str(jp.get("datePosted")))
        if dp:
            dates.append(DateField(name="datePosted", value=dp, semantics=S.UNKNOWN,
                                   date_only=bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", _str(jp.get("datePosted")) or ""))))
        org = jp.get("hiringOrganization")
        emp = jp.get("employmentType")
        out.append(RawPosting(
            source_id=source_id, platform="jsonld", external_id=str(ext), company_slug=host,
            company_name=_str(org) if not isinstance(org, dict) else _str(org.get("name")),
            title=title, location_raw=_location(jp), description_text=strip_html(_str(jp.get("description")) or ""),
            apply_url=url, canonical_url=url,
            employment_type_raw=", ".join(map(str, emp)) if isinstance(emp, list) else _str(emp),
            dates=dates, retrieved_at=now,
            extra={"validThrough": _str(jp.get("validThrough")), "baseSalary": _salary(jp.get("baseSalary")),
                   "jobLocationType": _str(jp.get("jobLocationType")), "page_url": page_url}))
    return out


class JsonLdPage(Adapter):
    """Any public careers page that embeds schema.org JobPosting. Slug = full https URL of the page."""
    platform = "jsonld"
    date_semantics = {"datePosted": S.UNKNOWN}

    def endpoint(self, slug): return slug

    async def probe(self, slug):
        if not safe_public_url(slug):
            return "absent"
        return await super().probe(slug)

    async def fetch(self, slug, source_id=None):
        url = slug
        for _ in range(MAX_REDIRECTS + 1):
            if not safe_public_url(url):
                raise AdapterError(ErrorClass.NOT_FOUND, f"unsafe or non-public url: {url}")
            try:
                r = await self.client.get(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"},
                                          timeout=30, follow_redirects=False)
            except httpx.HTTPError as e:
                raise AdapterError(ErrorClass.NETWORK, str(e)) from e
            if r.is_redirect and r.headers.get("location"):
                url = urljoin(url, r.headers["location"])  # re-validated at the top of the loop
                continue
            break
        else:
            raise AdapterError(ErrorClass.NETWORK, "too many redirects")
        classify(r)
        if len(r.content) > MAX_PAGE_BYTES:
            raise AdapterError(ErrorClass.OVERSIZED, str(len(r.content)))
        return extract_jobpostings(r.text, url, source_id or f"{self.platform}:{slug}", datetime.now(timezone.utc))

    def parse(self, payload, slug, source_id, now):
        return extract_jobpostings(payload, slug, source_id, now)
