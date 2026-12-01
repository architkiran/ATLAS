from datetime import datetime, timedelta, timezone

import httpx
import respx

from atlas.adapters.workday import Workday, WorkdayLane, relative_interval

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
            WorkdayLane.reset(interval=0); w = Workday(c, terms=["analyst", "data"])
            jobs = await w.fetch("acme|wd1|Ext")
    assert len(jobs) == 2 and jobs[0].dates[0].earliest is not None
    assert jobs[0].apply_url == "https://acme.wd1.myworkdayjobs.com/Ext/job/Boston/Data-Analyst_R1"

async def test_429_closes_lane_and_probe_says_retry():
    url = "https://acme.wd1.myworkdayjobs.com/wday/cxs/acme/Ext/jobs"
    WorkdayLane.reset(interval=0)
    with respx.mock:
        respx.post(url).mock(return_value=httpx.Response(429))
        async with httpx.AsyncClient() as c:
            w = Workday(c)
            assert await w.probe("acme|wd1|Ext") == "retry"
            assert await w.probe("acme|wd1|Ext") == "retry"   # lane closed, no further request
    assert WorkdayLane.used == 1

async def test_lane_budget():
    WorkdayLane.reset(budget=0, interval=0)
    async with httpx.AsyncClient() as c:
        assert await Workday(c).probe("acme|wd1|Ext") == "retry"
