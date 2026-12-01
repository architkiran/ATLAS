from datetime import datetime, timedelta, timezone

import httpx
import respx

from atlas.adapters.workday import Workday, relative_interval

NOW = datetime(2026, 12, 1, 18, tzinfo=timezone.utc)

def test_relative_intervals():
    assert relative_interval("Posted Today", NOW) == (NOW - timedelta(hours=24), NOW)
    lo, hi = relative_interval("Posted 3 Days Ago", NOW); assert lo == NOW - timedelta(days=4) and hi == NOW - timedelta(days=2)
    lo, hi = relative_interval("Posted 30+ Days Ago", NOW); assert hi == NOW - timedelta(days=29)
    assert relative_interval("garbage", NOW) is None

async def test_fetch_dedups_across_terms_and_paginates():
    url = "https://acme.wd1.myworkdayjobs.com/wday/cxs/acme/Ext/jobs"
    page = {"total": 2, "jobPostings": [{"title": "Data Analyst", "externalPath": "/job/Boston/Data-Analyst_R1", "postedOn": "Posted Today"},
                                        {"title": "BI Analyst", "externalPath": "/job/NYC/BI_R2", "postedOn": "Posted 2 Days Ago"}]}
    with respx.mock:
        respx.post(url).mock(return_value=httpx.Response(200, json=page))
        async with httpx.AsyncClient() as c:
            w = Workday(c, terms=["analyst", "data"]); w.DELAY = 0
            jobs = await w.fetch("acme|wd1|Ext")
    assert len(jobs) == 2 and jobs[0].dates[0].earliest is not None
    assert jobs[0].apply_url == "https://acme.wd1.myworkdayjobs.com/Ext/job/Boston/Data-Analyst_R1"
