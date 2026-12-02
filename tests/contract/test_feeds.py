"""Contract tests for feed adapters with HAND-WRITTEN fixtures modeled on vendor docs (no network in the sandbox).
They prove parsing, conservative date semantics and error handling, NOT that the live feeds still match."""
from datetime import datetime, timezone

import httpx
import pytest
import respx

from atlas.adapters.base import AdapterError, ErrorClass
from atlas.adapters.feeds import Personio, Remotive, Teamtailor, WeWorkRemotely, safe_xml
from atlas.contracts.models import TimestampSemantics as S
from atlas.discovery.detect_more import detect_more

TT_URL = "https://acme.teamtailor.com/jobs.rss?per_page=100&offset=0"
TT_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:tt="https://teamtailor.com/locations">
 <channel><title>Acme jobs</title>
  <item>
   <title>Data Analyst</title>
   <description>&lt;p&gt;SQL and &lt;b&gt;Python&lt;/b&gt;&lt;/p&gt;&lt;ul&gt;&lt;li&gt;dbt&lt;/li&gt;&lt;/ul&gt;</description>
   <pubDate>Mon, 30 Nov 2026 10:00:00 +0100</pubDate>
   <link>https://acme.teamtailor.com/jobs/123-data-analyst</link>
   <guid>https://acme.teamtailor.com/jobs/123-data-analyst</guid>
   <tt:department>Analytics</tt:department>
   <tt:locations><tt:location><tt:name>Stockholm</tt:name></tt:location></tt:locations>
  </item>
 </channel>
</rss>"""

PERSONIO_URL = "https://acme.jobs.personio.de/xml"
PERSONIO_XML = """<?xml version="1.0" encoding="UTF-8"?>
<workzag-jobs>
 <position>
  <id>98765</id>
  <subcompany>Acme GmbH</subcompany>
  <office>Munich</office>
  <additionalOffices><office>Berlin</office></additionalOffices>
  <department>Data</department>
  <recruitingCategory>Tech</recruitingCategory>
  <name>Junior Data Engineer</name>
  <jobDescriptions>
   <jobDescription><name>Your tasks</name><value><![CDATA[<ul><li>Build pipelines</li></ul>]]></value></jobDescription>
  </jobDescriptions>
  <employmentType>permanent</employmentType>
  <seniority>entry-level</seniority>
  <schedule>full-time</schedule>
  <createdAt>2016-05-31T12:14:07+0200</createdAt>
 </position>
</workzag-jobs>"""

WWR_URL = "https://weworkremotely.com/categories/remote-programming-jobs.rss"
WWR_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>WWR</title>
 <item>
  <title>Acme Inc: Senior Data Engineer</title>
  <region>Anywhere in the World</region>
  <category>Programming</category>
  <type>Full-Time</type>
  <description>&lt;p&gt;Spark&lt;/p&gt;</description>
  <pubDate>Mon, 30 Nov 2026 15:04:05 +0000</pubDate>
  <guid>https://weworkremotely.com/remote-jobs/acme-inc-senior-data-engineer</guid>
  <link>https://weworkremotely.com/remote-jobs/acme-inc-senior-data-engineer</link>
 </item>
</channel></rss>"""

REMOTIVE_URL = "https://remotive.com/api/remote-jobs?category=data"
REMOTIVE_JSON = {"job-count": 1, "jobs": [{
    "id": 2001, "url": "https://remotive.com/remote-jobs/data/analyst-2001", "title": "Data Analyst",
    "company_name": "Acme", "category": "Data", "tags": ["sql"], "job_type": "full_time",
    "publication_date": "2026-11-29T10:23:26", "candidate_required_location": "USA", "salary": "",
    "description": "<p>Looker</p>"}]}

XML_CASES = {
    "teamtailor": (Teamtailor, "acme", TT_URL, TT_RSS),
    "personio": (Personio, "acme", PERSONIO_URL, PERSONIO_XML),
    "weworkremotely": (WeWorkRemotely, "remote-programming-jobs", WWR_URL, WWR_RSS),
}
ALL_CASES = {**{k: v[:3] for k, v in XML_CASES.items()}, "remotive": (Remotive, "data", REMOTIVE_URL)}


async def _run(cls, slug, url, **resp):
    with respx.mock:
        respx.get(url).mock(return_value=httpx.Response(**resp))
        async with httpx.AsyncClient() as c:
            a = cls(c)
            return a, await a.fetch(slug)


@pytest.mark.parametrize("platform", XML_CASES)
async def test_xml_feeds_parse(platform):
    cls, slug, url, body = XML_CASES[platform]
    a, jobs = await _run(cls, slug, url, status_code=200, text=body)
    assert len(jobs) == 1
    j = jobs[0]
    assert j.title and j.apply_url.startswith("https://") and j.external_id and j.platform == platform
    assert j.dates and all(d.value.tzinfo for d in j.dates)
    assert "<" not in j.description_text
    assert all(d.semantics != S.ORIGINAL_PUBLISH for d in j.dates)  # none documents first publication
    assert a.complete


async def test_teamtailor_fields():
    _, (j,) = await _run(Teamtailor, "acme", TT_URL, status_code=200, text=TT_RSS)
    assert j.dates[0].name == "pubDate" and j.dates[0].semantics == S.UNKNOWN
    assert j.dates[0].value == datetime(2026, 11, 30, 9, 0, tzinfo=timezone.utc)  # RFC 822 pubDate converted
    assert j.location_raw == "Stockholm" and j.department == "Analytics"
    assert "dbt" in j.description_text and "Python" in j.description_text


async def test_teamtailor_paginates():
    item = "<item><title>J{i}</title><link>https://acme.teamtailor.com/jobs/{i}</link></item>"
    page = lambda r: "<rss><channel>" + "".join(item.format(i=i) for i in r) + "</channel></rss>"  # noqa: E731
    with respx.mock:
        respx.get("https://acme.teamtailor.com/jobs.rss?per_page=100&offset=0").mock(
            return_value=httpx.Response(200, text=page(range(100))))
        respx.get("https://acme.teamtailor.com/jobs.rss?per_page=100&offset=100").mock(
            return_value=httpx.Response(200, text=page(range(100, 130))))
        async with httpx.AsyncClient() as c:
            a = Teamtailor(c)
            jobs = await a.fetch("acme")
    assert len(jobs) == 130 and a.complete


async def test_personio_fields():
    _, (j,) = await _run(Personio, "acme", PERSONIO_URL, status_code=200, text=PERSONIO_XML)
    assert j.dates[0].name == "createdAt" and j.dates[0].semantics == S.CREATED
    assert j.dates[0].value == datetime(2016, 5, 31, 10, 14, 7, tzinfo=timezone.utc)  # "+0200" offset honoured
    assert j.location_raw == "Munich; Berlin" and j.company_name == "Acme GmbH"
    assert j.apply_url == "https://acme.jobs.personio.de/job/98765"
    assert "Your tasks" in j.description_text and "Build pipelines" in j.description_text


async def test_wwr_splits_company_and_attribution():
    _, (j,) = await _run(WeWorkRemotely, "remote-programming-jobs", WWR_URL, status_code=200, text=WWR_RSS)
    assert j.company_name == "Acme Inc" and j.title == "Senior Data Engineer"
    assert j.location_raw == "Anywhere in the World" and j.dates[0].semantics == S.UNKNOWN
    assert "weworkremotely.com" in j.extra["attribution"]
    assert WeWorkRemotely(None).endpoint("all") == "https://weworkremotely.com/remote-jobs.rss"


async def test_remotive_parse_and_terms():
    _, (j,) = await _run(Remotive, "data", REMOTIVE_URL, status_code=200, json=REMOTIVE_JSON)
    assert j.external_id == "2001" and j.company_name == "Acme" and j.description_text == "Looker"
    assert j.dates[0].semantics == S.UNKNOWN and j.dates[0].value.tzinfo
    assert Remotive.min_interval_hours == 6 and "Remotive" in Remotive.attribution
    assert Remotive(None).endpoint("all") == "https://remotive.com/api/remote-jobs"


@pytest.mark.parametrize("platform", ALL_CASES)
@pytest.mark.parametrize("status,klass", [(404, ErrorClass.NOT_FOUND), (429, ErrorClass.RATE_LIMITED), (503, ErrorClass.SERVER)])
async def test_errors_classified(platform, status, klass):
    cls, slug, url = ALL_CASES[platform]
    with pytest.raises(AdapterError) as e:
        await _run(cls, slug, url, status_code=status)
    assert e.value.klass == klass


BOMB = """<?xml version="1.0"?>
<!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">]>
<rss><channel><item><title>&lol2;</title></item></channel></rss>"""
XXE = """<?xml version="1.0"?><!doctype r [<!entity x SYSTEM "file:///etc/passwd">]><workzag-jobs>&x;</workzag-jobs>"""


@pytest.mark.parametrize("platform", XML_CASES)
@pytest.mark.parametrize("body", [BOMB, XXE, "<rss><channel><item>", "not xml at all"])
async def test_malicious_or_broken_xml_is_parse_error(platform, body):
    cls, slug, url, _ = XML_CASES[platform]
    with pytest.raises(AdapterError) as e:
        await _run(cls, slug, url, status_code=200, text=body)
    assert e.value.klass == ErrorClass.PARSE


def test_safe_xml_accepts_plain():
    assert safe_xml(b"<a><b>1</b></a>").tag == "a"


async def test_wrong_root_is_parse_error():
    with pytest.raises(AdapterError) as e:
        await _run(Personio, "acme", PERSONIO_URL, status_code=200, text=TT_RSS)
    assert e.value.klass == ErrorClass.PARSE


@pytest.mark.parametrize("url,expected", [
    ("https://acme.teamtailor.com/jobs/123-data-analyst", "teamtailor:acme"),
    ("https://acme.na.teamtailor.com/jobs", "teamtailor:acme.na"),
    ("https://www.teamtailor.com/en/pricing", None),
    ("https://app.teamtailor.com/companies/x", None),
    ("https://acme.jobs.personio.de/job/98765", "personio:acme"),
    ("https://acme.jobs.personio.com/", "personio:acme"),
    ("https://www.personio.de/", None),
    ("https://boards.greenhouse.io/acme", None),
    ("not a url", None),
])
def test_detect_more(url, expected):
    t = detect_more(url)
    assert (t.source_id if t else None) == expected

SF_RSS = """<?xml version="1.0" encoding="UTF-8" ?><rss version='2.0'><channel>
<item><title><![CDATA[Associate Data Analyst (Waltham, MA, US, 02451)]]></title><link>https://jobs-ats.example.com/job/Waltham-Associate-Data-Analyst-MA-02451/1234567/</link>
<guid>https://jobs-ats.example.com/job/Waltham-Associate-Data-Analyst-MA-02451/1234567/</guid><pubDate>Tue, 01 Dec 2026 14:00:00 GMT</pubDate>
<description><![CDATA[<p>SQL and Tableau</p>]]></description></item></channel></rss>"""

async def test_successfactors_parses_and_dedups():
    import atlas.adapters.successfactors as m
    from atlas.adapters.successfactors import SuccessFactors
    from atlas.contracts.models import TimestampSemantics as TS

    async def nosleep(_):
        return None
    m.asyncio = type("A", (), {"sleep": staticmethod(nosleep)})
    with respx.mock:
        respx.get(url__startswith="https://jobs-ats.example.com/services/rss/job/").mock(return_value=httpx.Response(200, text=SF_RSS, headers={"content-type": "application/rss+xml"}))
        async with httpx.AsyncClient() as c:
            a = SuccessFactors(c)
            jobs = await a.fetch("jobs-ats.example.com")
    assert len(jobs) == 1 and jobs[0].title == "Associate Data Analyst" and jobs[0].location_raw == "Waltham, MA, US, 02451"
    assert jobs[0].external_id == "1234567" and jobs[0].dates[0].semantics == TS.UNKNOWN and not a.complete

def test_successfactors_detection():
    from atlas.discovery.detect import detect
    assert detect("https://careers.paramount.com/job/Burbank-Lead-Engineer-CA-91505/1300123456/").source_id == "successfactors:careers.paramount.com"
    assert detect("https://example.com/about/") is None
