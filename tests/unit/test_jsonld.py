import json
from datetime import datetime, timezone

import httpx
import pytest
import respx

from atlas.adapters.base import AdapterError, ErrorClass
from atlas.adapters.jsonld import JsonLdPage, extract_jobpostings, safe_public_url
from atlas.contracts.models import TimestampSemantics as S

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
PAGE = "https://careers.acme.com/jobs/42"

JP = {
    "@context": "https://schema.org", "@type": "JobPosting", "title": "Data Analyst",
    "hiringOrganization": {"@type": "Organization", "name": "Acme Corp"},
    "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": "Boston",
                                                  "addressRegion": "MA", "addressCountry": "US"}},
    "description": "&lt;p&gt;SQL &amp;amp; Tableau&lt;/p&gt;",
    "datePosted": "2026-11-30", "validThrough": "2027-01-30T00:00:00Z",
    "identifier": {"@type": "PropertyValue", "name": "Acme", "value": "REQ-42"},
    "url": "/jobs/42", "employmentType": ["FULL_TIME", "CONTRACTOR"],
    "baseSalary": {"@type": "MonetaryAmount", "currency": "USD",
                   "value": {"@type": "QuantitativeValue", "minValue": 70000, "maxValue": 90000, "unitText": "YEAR"}},
}


def _html(*blocks, raw=None):
    scripts = "".join(f'<script type="application/ld+json">{json.dumps(b)}</script>' for b in blocks)
    return f"<html><head>{scripts}{raw or ''}</head><body>x</body></html>"


def test_maps_fields_and_unknown_date():
    (p,) = extract_jobpostings(_html(JP), PAGE, "jsonld:" + PAGE, NOW)
    assert p.title == "Data Analyst" and p.company_name == "Acme Corp" and p.platform == "jsonld"
    assert p.location_raw == "Boston, MA, US" and p.description_text == "SQL & Tableau"
    assert p.external_id == "REQ-42" and p.apply_url == "https://careers.acme.com/jobs/42"
    assert p.employment_type_raw == "FULL_TIME, CONTRACTOR" and p.company_slug == "careers.acme.com"
    (d,) = p.dates
    assert d.name == "datePosted" and d.semantics == S.UNKNOWN and d.date_only and d.value.tzinfo
    assert p.extra["validThrough"] == "2027-01-30T00:00:00Z"
    assert p.extra["baseSalary"] == {"currency": "USD", "min": 70000, "max": 90000, "value": None, "unit": "YEAR"}


def test_graph_and_lists_and_other_types():
    other = dict(JP, title="Data Engineer", identifier="DE-1", jobLocationType="TELECOMMUTE")
    other.pop("jobLocation")
    graph = {"@context": "https://schema.org", "@graph": [{"@type": "WebSite", "name": "Acme"}, other,
                                                         {"@type": ["Thing", "JobPosting"], "title": "BI Analyst"}]}
    html = _html(graph, [JP, {"@type": "Organization", "name": "Acme"}])
    ps = extract_jobpostings(html, PAGE, "s", NOW)
    titles = sorted(p.title for p in ps)
    assert titles == ["BI Analyst", "Data Analyst", "Data Engineer"]
    de = next(p for p in ps if p.title == "Data Engineer")
    assert de.location_raw == "Remote" and de.external_id == "DE-1"
    bi = next(p for p in ps if p.title == "BI Analyst")
    assert bi.dates == [] and bi.apply_url == PAGE and len(bi.external_id) == 16  # stable hash fallback


def test_broken_block_does_not_hide_good_one():
    html = _html(JP, raw='<script type="application/ld+json">{not json</script>')
    assert len(extract_jobpostings(html, PAGE, "s", NOW)) == 1


def test_no_jsonld_returns_empty():
    assert extract_jobpostings("<html><script>var x=1</script></html>", PAGE, "s", NOW) == []


@pytest.mark.parametrize("url,ok", [
    ("https://careers.acme.com/jobs", True),
    ("https://jobs.example.co.uk/a?b=1", True),
    ("http://careers.acme.com/jobs", False),
    ("ftp://careers.acme.com", False),
    ("https://localhost/x", False),
    ("https://foo.localhost/x", False),
    ("https://127.0.0.1/x", False),
    ("https://10.0.0.5/x", False),
    ("https://192.168.1.1/", False),
    ("https://169.254.169.254/latest/meta-data", False),
    ("https://[::1]/x", False),
    ("https://[fd00::1]/x", False),
    ("https://2130706433/", False),
    ("https://0x7f000001/", False),
    ("https://0177.0.0.1/", False),
    ("https://intranet/x", False),
    ("https://db.internal/x", False),
    ("https://printer.local/", False),
    ("https://user:pw@careers.acme.com/", False),
    ("https://careers.acme.com:8443/", False),
    ("", False),
    ("not a url", False),
])
def test_safe_public_url(url, ok):
    assert safe_public_url(url) is ok


async def test_adapter_fetch_parses_page():
    with respx.mock:
        respx.get(PAGE).mock(return_value=httpx.Response(200, text=_html(JP)))
        async with httpx.AsyncClient() as c:
            (p,) = await JsonLdPage(c).fetch(PAGE)
    assert p.source_id == f"jsonld:{PAGE}" and p.title == "Data Analyst"


async def test_adapter_rejects_unsafe_url_without_request():
    with respx.mock(assert_all_called=False) as m:
        route = m.get("https://127.0.0.1/jobs")
        async with httpx.AsyncClient() as c:
            with pytest.raises(AdapterError) as e:
                await JsonLdPage(c).fetch("https://127.0.0.1/jobs")
            assert await JsonLdPage(c).probe("http://careers.acme.com/") == "absent"
    assert e.value.klass == ErrorClass.NOT_FOUND and not route.called


async def test_redirect_to_private_host_blocked():
    with respx.mock:
        respx.get(PAGE).mock(return_value=httpx.Response(302, headers={"location": "https://169.254.169.254/meta"}))
        async with httpx.AsyncClient() as c:
            with pytest.raises(AdapterError) as e:
                await JsonLdPage(c).fetch(PAGE)
    assert e.value.klass == ErrorClass.NOT_FOUND


async def test_safe_redirect_followed():
    final = "https://careers.acme.com/jobs/42/"
    with respx.mock:
        respx.get(PAGE).mock(return_value=httpx.Response(301, headers={"location": "/jobs/42/"}))
        respx.get(final).mock(return_value=httpx.Response(200, text=_html(JP)))
        async with httpx.AsyncClient() as c:
            ps = await JsonLdPage(c).fetch(PAGE)
    assert len(ps) == 1


@pytest.mark.parametrize("status,klass", [(404, ErrorClass.NOT_FOUND), (429, ErrorClass.RATE_LIMITED), (500, ErrorClass.SERVER)])
async def test_adapter_errors(status, klass):
    with respx.mock:
        respx.get(PAGE).mock(return_value=httpx.Response(status))
        async with httpx.AsyncClient() as c:
            with pytest.raises(AdapterError) as e:
                await JsonLdPage(c).fetch(PAGE)
    assert e.value.klass == klass
