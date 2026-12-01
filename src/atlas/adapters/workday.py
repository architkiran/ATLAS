"""Workday career-site JSON (CXS). Undocumented but it is the same public JSON every Workday career page loads
in the browser. Status: GREY (see docs/adr/0003). Conservative use: server-side text search for relevant terms only,
small page size, hard page ceiling, polite delay. postedOn is a relative string -> interval, semantics UNKNOWN."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime, timedelta, timezone

from atlas.adapters.base import USER_AGENT, Adapter, AdapterError, ErrorClass, classify, strip_html
from atlas.contracts.models import DateField, RawPosting
from atlas.contracts.models import TimestampSemantics as S


def relative_interval(text: str | None, now: datetime) -> tuple[datetime, datetime] | None:
    """'Posted Today' -> elapsed since local midnight is < 24h in every timezone, so [now-24h, now].
    'Posted Yesterday' -> [now-48h, now-0h]; 'Posted N Days Ago' -> [now-(N+1)d, now-(N-1)d]; '30+' -> (None, now-29d)."""
    if not text:
        return None
    t = text.lower()
    if "today" in t:
        return now - timedelta(hours=24), now
    if "yesterday" in t:
        return now - timedelta(hours=48), now
    m = re.search(r"(\d+)\+?\s*days?\s*ago", t)
    if m:
        n = int(m.group(1))
        if "+" in t:
            return datetime(1970, 1, 1, tzinfo=timezone.utc), now - timedelta(days=n - 1)
        return now - timedelta(days=n + 1), now - timedelta(days=max(n - 1, 0))
    return None


class Workday(Adapter):
    platform = "workday"
    date_semantics = {"postedOn": S.UNKNOWN, "startDate": S.UNKNOWN}
    PAGE = 20
    MAX_PAGES_PER_TERM = 5
    DELAY = 0.4

    def __init__(self, client, terms: list[str] | None = None):
        super().__init__(client)
        self.terms = terms or [""]

    @staticmethod
    def split(slug: str):
        tenant, wd, site = slug.split("|")
        return tenant, wd, site

    def base(self, slug):
        t, wd, site = self.split(slug)
        return f"https://{t}.{wd}.myworkdayjobs.com", f"/wday/cxs/{t}/{site}"

    def endpoint(self, slug):
        host, path = self.base(slug)
        return f"{host}{path}/jobs"

    async def probe(self, slug):
        try:
            r = await self.client.post(self.endpoint(slug), json={"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""},
                                       headers={"User-Agent": USER_AGENT, "Accept": "application/json"}, timeout=20)
            return r.status_code == 200 and "jobPostings" in r.text
        except Exception:  # noqa: BLE001
            return False

    def parse(self, p, slug, sid, now):
        host, _ = self.base(slug)
        t, _, site = self.split(slug)
        out = []
        for j in p.get("jobPostings", []):
            if not j.get("externalPath"):
                continue
            iv = relative_interval(j.get("postedOn"), now)
            dates = []
            if iv:
                dates.append(DateField(name="postedOn", value=iv[1], earliest=iv[0], semantics=S.UNKNOWN))
            url = f"{host}/{site}{j['externalPath']}"
            out.append(RawPosting(source_id=sid, platform=self.platform, external_id=j["externalPath"].rsplit("_", 1)[-1],
                                  company_slug=t, title=j.get("title", "").strip(), location_raw=j.get("locationsText"),
                                  apply_url=url, canonical_url=url, dates=dates, retrieved_at=now,
                                  extra={"externalPath": j["externalPath"], "postedOn": j.get("postedOn"),
                                         "bullets": j.get("bulletFields"), "needs_detail": True}))
        return out

    async def fetch(self, slug, source_id=None):
        seen, out = set(), []
        sid = source_id or f"{self.platform}:{slug}"
        for term in self.terms:
            for page in range(self.MAX_PAGES_PER_TERM):
                body = {"appliedFacets": {}, "limit": self.PAGE, "offset": page * self.PAGE, "searchText": term}
                try:
                    r = await self.client.post(self.endpoint(slug), json=body, timeout=30,
                                               headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
                except Exception as e:  # noqa: BLE001
                    raise AdapterError(ErrorClass.NETWORK, str(e)) from e
                if r.status_code == 422:  # unknown site path
                    raise AdapterError(ErrorClass.NOT_FOUND, "workday site")
                classify(r)
                try:
                    p = r.json()
                    rows = self.parse(p, slug, sid, datetime.now(timezone.utc))
                except (ValueError, KeyError, TypeError) as e:
                    raise AdapterError(ErrorClass.PARSE, repr(e)) from e
                for x in rows:
                    if x.external_id not in seen:
                        seen.add(x.external_id); out.append(x)
                await asyncio.sleep(self.DELAY)
                if len(rows) < self.PAGE or (page + 1) * self.PAGE >= int(p.get("total") or 0):
                    break
        return out

    async def hydrate(self, posting: RawPosting) -> RawPosting:
        """Detail call for a relevance-passing posting: description, req id, startDate (date only)."""
        host, path = self.base(posting.source_id.split(":", 1)[1])
        r = await self.client.get(f"{host}{path}{posting.extra['externalPath']}", headers={"User-Agent": USER_AGENT, "Accept": "application/json"}, timeout=30)
        classify(r)
        info = r.json().get("jobPostingInfo", {})
        posting.description_text = strip_html(info.get("jobDescription", ""))
        posting.employment_type_raw = info.get("timeType")
        posting.extra.update({"requisition_id": info.get("jobReqId"), "country": (info.get("country") or {}).get("descriptor"), "needs_detail": False})
        d = self._date("startDate", info.get("startDate"), date_only=True)
        if d:
            posting.dates.append(d)
        await asyncio.sleep(self.DELAY)
        return posting
