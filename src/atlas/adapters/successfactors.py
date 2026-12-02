"""SAP SuccessFactors Career Site Builder (jobs2web) public RSS feed: https://{host}/services/rss/job/?locale=en_US&keywords=...
Verified live 2026-12-01 on 4 employer sites (application/rss+xml, not disallowed by robots.txt). The feed returns at most
~20 items per query, so we query target keywords and treat every fetch as partial. pubDate meaning is undocumented: UNKNOWN."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx

from atlas.adapters.base import USER_AGENT, Adapter, AdapterError, ErrorClass, classify, probe_result, strip_html
from atlas.adapters.feeds import safe_xml
from atlas.contracts.models import DateField, RawPosting
from atlas.contracts.models import TimestampSemantics as S

TERMS = ["analyst", "data", "graduate", "analytics", "intelligence"]
_LOC = re.compile(r"^(.*?)\s*\(([^()]*)\)\s*$")


class SuccessFactors(Adapter):
    platform = "successfactors"
    date_semantics = {"pubDate": S.UNKNOWN}

    def endpoint(self, slug: str, term: str = "") -> str:
        return f"https://{slug}/services/rss/job/?locale=en_US" + (f"&keywords={quote(term)}" if term else "")

    async def probe(self, slug: str) -> str:
        try:
            r = await self.client.get(self.endpoint(slug), headers={"User-Agent": USER_AGENT}, timeout=20)
        except httpx.HTTPError:
            return "retry"
        res = probe_result(r.status_code)
        if res == "ok" and "rss" not in r.headers.get("content-type", "") and "<rss" not in r.text[:300]:
            return "absent"   # host answers but is not a SuccessFactors career site
        return res

    def parse(self, root, slug, sid, now):
        out = []
        for it in root.iter("item"):
            title_raw = (it.findtext("title") or "").strip()
            m = _LOC.match(title_raw)
            title, loc = (m.group(1), m.group(2)) if m else (title_raw, None)
            link = (it.findtext("link") or "").strip()
            if not link or not title:
                continue
            ext = (it.findtext("guid") or link).strip().rstrip("/").rsplit("/", 1)[-1]
            dates = []
            pd = it.findtext("pubDate")
            if pd:
                try:
                    dt = parsedate_to_datetime(pd)
                    dates.append(DateField(name="pubDate", value=dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc), semantics=S.UNKNOWN))
                except (TypeError, ValueError):
                    pass
            out.append(RawPosting(source_id=sid, platform=self.platform, external_id=ext, company_slug=slug, title=title,
                                  location_raw=loc, description_text=strip_html(it.findtext("description") or ""), apply_url=link,
                                  canonical_url=link, dates=dates, retrieved_at=now))
        return out

    async def fetch(self, slug, source_id=None):
        sid, seen, out = source_id or f"{self.platform}:{slug}", set(), []
        self.complete = False   # keyword-filtered, ~20 items per query
        for term in TERMS:
            try:
                r = await self.client.get(self.endpoint(slug, term), headers={"User-Agent": USER_AGENT}, timeout=30)
            except httpx.HTTPError as e:
                raise AdapterError(ErrorClass.NETWORK, str(e)) from e
            classify(r)
            for p in self.parse(safe_xml(r.content), slug, sid, datetime.now(timezone.utc)):
                if p.external_id not in seen:
                    seen.add(p.external_id); out.append(p)
            await asyncio.sleep(0.5)
        return out
