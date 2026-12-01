"""Contract tests with HAND-WRITTEN fixtures following vendor docs. They prove parsing and error handling,
NOT that the live API still matches. Live confirmation: tests/live + .github/workflows/live-smoke.yml."""
import httpx
import pytest
import respx

from atlas.adapters.base import AdapterError, ErrorClass
from atlas.adapters.registry import ADAPTERS
from atlas.contracts.models import TimestampSemantics as S

CASES = {
 "greenhouse": ("https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true",
   {"jobs": [{"id": 1, "title": "Data Analyst I", "updated_at": "2026-11-30T10:00:00-05:00", "first_published": "2026-11-30T09:00:00-05:00",
              "location": {"name": "Boston, MA"}, "absolute_url": "https://boards.greenhouse.io/acme/jobs/1", "content": "&lt;p&gt;SQL&lt;/p&gt;"}]}),
 "lever": ("https://api.lever.co/v0/postings/acme?mode=json",
   [{"id": "a", "text": "BI Analyst", "createdAt": 1764500000000, "hostedUrl": "https://jobs.lever.co/acme/a", "categories": {"location": "NYC"}, "descriptionPlain": "SQL"}]),
 "ashby": ("https://api.ashbyhq.com/posting-api/job-board/acme?includeCompensation=true",
   {"jobs": [{"id": "x", "title": "Junior Data Engineer", "publishedAt": "2026-11-30T12:00:00.000+00:00", "jobUrl": "https://jobs.ashbyhq.com/acme/x", "location": "Remote", "descriptionPlain": "ETL"},
             {"id": "y", "title": "Hidden", "isListed": False, "jobUrl": "u"}]}),
 "smartrecruiters": ("https://api.smartrecruiters.com/v1/companies/acme/postings?limit=100&offset=0",
   {"content": [{"id": "1", "name": "Graduate Analyst", "releasedDate": "2026-11-30T08:00:00.000Z", "location": {"city": "London", "country": "gb"}}]}),
 "workable": ("https://apply.workable.com/api/v1/widget/accounts/acme?details=true",
   {"name": "Acme", "jobs": [{"shortcode": "AB12", "title": "Analyst", "published_on": "2026-11-30", "city": "Toronto", "country": "Canada", "url": "https://apply.workable.com/acme/j/AB12/"}]}),
 "recruitee": ("https://acme.recruitee.com/api/offers/",
   {"offers": [{"id": 5, "title": "Reporting Analyst", "published_at": "2026-11-30 09:00:00 UTC", "created_at": "2026-11-20T09:00:00Z", "careers_url": "https://acme.recruitee.com/o/5", "location": "Sydney"}]}),
}

@pytest.mark.parametrize("platform", CASES)
async def test_parse_and_semantics(platform):
    url, body = CASES[platform]
    with respx.mock:
        respx.get(url).mock(return_value=httpx.Response(200, json=body))
        async with httpx.AsyncClient() as c:
            jobs = await ADAPTERS[platform](c).fetch("acme")
    assert len(jobs) == 1 and jobs[0].title and jobs[0].apply_url and jobs[0].external_id
    assert jobs[0].dates, "every adapter must emit at least one date field"
    assert all(d.value.tzinfo for d in jobs[0].dates)
    if platform == "lever":
        assert jobs[0].dates[0].semantics == S.CREATED   # never silently promoted to publish time

@pytest.mark.parametrize("platform", CASES)
@pytest.mark.parametrize("status,klass", [(404, ErrorClass.NOT_FOUND), (429, ErrorClass.RATE_LIMITED), (503, ErrorClass.SERVER)])
async def test_errors_classified(platform, status, klass):
    url, _ = CASES[platform]
    with respx.mock:
        respx.get(url).mock(return_value=httpx.Response(status))
        async with httpx.AsyncClient() as c:
            with pytest.raises(AdapterError) as e:
                await ADAPTERS[platform](c).fetch("acme")
    assert e.value.klass == klass

async def test_schema_drift_is_parse_error():
    url, _ = CASES["greenhouse"]
    with respx.mock:
        respx.get(url).mock(return_value=httpx.Response(200, json={"unexpected": 1}))
        async with httpx.AsyncClient() as c:
            with pytest.raises(AdapterError) as e:
                await ADAPTERS["greenhouse"](c).fetch("acme")
    assert e.value.klass == ErrorClass.PARSE

async def test_recruitee_publish_date_parsed():
    url, body = CASES["recruitee"]
    with respx.mock:
        respx.get(url).mock(return_value=httpx.Response(200, json=body))
        async with httpx.AsyncClient() as c:
            j = (await ADAPTERS["recruitee"](c).fetch("acme"))[0]
    assert {d.name for d in j.dates} == {"published_at", "created_at"}

async def test_smartrecruiters_paginates():
    base = "https://api.smartrecruiters.com/v1/companies/acme/postings?limit=100"
    mk = lambda i: {"id": str(i), "name": f"J{i}", "releasedDate": "2026-11-30T08:00:00.000Z"}  # noqa: E731
    with respx.mock:
        respx.get(base + "&offset=0").mock(return_value=httpx.Response(200, json={"totalFound": 150, "content": [mk(i) for i in range(100)]}))
        respx.get(base + "&offset=100").mock(return_value=httpx.Response(200, json={"totalFound": 150, "content": [mk(i) for i in range(100, 150)]}))
        async with httpx.AsyncClient() as c:
            jobs = await ADAPTERS["smartrecruiters"](c).fetch("acme")
    assert len(jobs) == 150
