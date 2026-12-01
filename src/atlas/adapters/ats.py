"""Public, documented ATS job-board endpoints. Semantics below come from vendor docs and are marked
unverified until a live smoke test confirms them (see docs/sources/CAPABILITY_MATRIX.md)."""
from __future__ import annotations

from datetime import datetime, timezone

from atlas.adapters.base import Adapter, strip_html
from atlas.contracts.models import RawPosting
from atlas.contracts.models import TimestampSemantics as S


def _mk(platform, source_id, slug, ext, title, loc, desc, url, now, dates, name=None, emp=None, dept=None, extra=None):
    return RawPosting(source_id=source_id, platform=platform, external_id=str(ext), company_slug=slug, company_name=name,
                      title=(title or "").strip(), location_raw=loc, description_text=desc, apply_url=url,
                      canonical_url=url, employment_type_raw=emp, department=dept,
                      dates=[d for d in dates if d], retrieved_at=now, extra=extra or {})


class Greenhouse(Adapter):
    platform = "greenhouse"
    # updated_at is last modification. first_published (when present) is first publication.
    date_semantics = {"updated_at": S.LAST_UPDATED, "first_published": S.ORIGINAL_PUBLISH}

    def endpoint(self, slug): return f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"

    def parse(self, p, slug, sid, now):
        out = []
        for j in p["jobs"]:
            out.append(_mk(self.platform, sid, slug, j["id"], j["title"], (j.get("location") or {}).get("name"),
                           strip_html(j.get("content", "")), j["absolute_url"], now,
                           [self._date("first_published", j.get("first_published")), self._date("updated_at", j.get("updated_at"))],
                           name=j.get("company_name"), dept=((j.get("departments") or [{}])[0] or {}).get("name"),
                           extra={"requisition_id": j.get("requisition_id")}))
        return out


class Lever(Adapter):
    platform = "lever"
    date_semantics = {"createdAt": S.CREATED}  # posting creation; Lever docs do not state publish==create

    def endpoint(self, slug): return f"https://api.lever.co/v0/postings/{slug}?mode=json"

    def parse(self, p, slug, sid, now):
        out = []
        for j in p:
            cat = j.get("categories") or {}
            desc = j.get("descriptionPlain") or strip_html(j.get("description", ""))
            out.append(_mk(self.platform, sid, slug, j["id"], j["text"], cat.get("location"), desc, j["hostedUrl"], now,
                           [self._date("createdAt", j.get("createdAt"))], emp=cat.get("commitment"), dept=cat.get("team"),
                           extra={"workplaceType": j.get("workplaceType"), "country": j.get("country")}))
        return out


class Ashby(Adapter):
    platform = "ashby"
    date_semantics = {"publishedAt": S.LAST_UPDATED}  # research: Ashby documents this as "last published"; conservative until proven

    def endpoint(self, slug): return f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"

    def parse(self, p, slug, sid, now):
        out = []
        for j in p["jobs"]:
            if j.get("isListed") is False:
                continue
            out.append(_mk(self.platform, sid, slug, j["id"], j["title"], j.get("location"),
                           j.get("descriptionPlain") or strip_html(j.get("descriptionHtml", "")), j["jobUrl"], now,
                           [self._date("publishedAt", j.get("publishedAt"))], emp=j.get("employmentType"), dept=j.get("department"),
                           extra={"isRemote": j.get("isRemote"), "applyUrl": j.get("applyUrl")}))
        return out


class SmartRecruiters(Adapter):
    platform = "smartrecruiters"
    date_semantics = {"releasedDate": S.ORIGINAL_PUBLISH}

    PAGE = 100
    MAX_PAGES = 30  # hard ceiling per tenant per run (3000 postings); protects free-tier budget

    def endpoint(self, slug): return f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit={self.PAGE}"

    async def fetch(self, slug, source_id=None):
        from atlas.adapters.base import AdapterError, ErrorClass, classify
        out, offset = [], 0
        self.complete = False
        for _ in range(self.MAX_PAGES):
            try:
                r = await self.client.get(self.endpoint(slug) + f"&offset={offset}", timeout=30)
            except Exception as e:  # noqa: BLE001
                raise AdapterError(ErrorClass.NETWORK, str(e)) from e
            classify(r)
            try:
                p = r.json()
                page = self.parse(p, slug, source_id or f"{self.platform}:{slug}", datetime.now(timezone.utc))
            except (ValueError, KeyError, TypeError) as e:
                raise AdapterError(ErrorClass.PARSE, repr(e)) from e
            out += page
            offset += self.PAGE
            if not page or offset >= int(p.get("totalFound", 0)):
                self.complete = True
                break
        return out

    def parse(self, p, slug, sid, now):
        out = []
        for j in p["content"]:
            loc = j.get("location") or {}
            locs = ", ".join(x for x in (loc.get("city"), loc.get("region"), (loc.get("country") or "").upper()) if x)
            url = f"https://jobs.smartrecruiters.com/{slug}/{j['id']}"
            out.append(_mk(self.platform, sid, slug, j["id"], j["name"], locs, "", url, now,
                           [self._date("releasedDate", j.get("releasedDate"))], name=(j.get("company") or {}).get("name"),
                           emp=(j.get("typeOfEmployment") or {}).get("label"), dept=(j.get("department") or {}).get("label"),
                           extra={"experienceLevel": (j.get("experienceLevel") or {}).get("id"), "needs_detail": True}))
        return out


class Workable(Adapter):
    platform = "workable"
    date_semantics = {"published_on": S.ORIGINAL_PUBLISH}  # date-only in widget API

    def endpoint(self, slug): return f"https://apply.workable.com/api/v1/widget/accounts/{slug}?details=true"

    def parse(self, p, slug, sid, now):
        out = []
        for j in p["jobs"]:
            loc = ", ".join(x for x in (j.get("city"), j.get("state"), j.get("country")) if x)
            out.append(_mk(self.platform, sid, slug, j["shortcode"], j["title"], loc, strip_html(j.get("description", "")),
                           j.get("url") or j.get("application_url"), now,
                           [self._date("published_on", j.get("published_on"), date_only=True)], name=p.get("name"),
                           emp=j.get("employment_type"), dept=j.get("department")))
        return out


class Recruitee(Adapter):
    platform = "recruitee"
    date_semantics = {"published_at": S.ORIGINAL_PUBLISH, "created_at": S.CREATED}

    def endpoint(self, slug): return f"https://{slug}.recruitee.com/api/offers/"

    def parse(self, p, slug, sid, now):
        out = []
        for j in p["offers"]:
            out.append(_mk(self.platform, sid, slug, j["id"], j["title"], j.get("location"),
                           strip_html((j.get("description") or "") + " " + (j.get("requirements") or "")), j["careers_url"], now,
                           [self._date("published_at", j.get("published_at")), self._date("created_at", j.get("created_at"))],
                           name=j.get("company_name"), emp=j.get("employment_type_code"), dept=j.get("department"),
                           extra={"min_hours": j.get("min_hours")}))
        return out
