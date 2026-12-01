"""End-to-end over the real processing path with a fake adapter feed and a temp SQLite store (no network)."""
from datetime import datetime, timedelta, timezone

from atlas.contracts.models import DateField, RawPosting
from atlas.contracts.models import TimestampSemantics as S
from atlas.db.store import Store
from atlas.pipeline.export import export
from atlas.pipeline.process import process

NOW = datetime(2026, 12, 1, 18, tzinfo=timezone.utc)

def post(ext, title, desc, loc="Boston, MA", src="greenhouse:acme", pub=NOW - timedelta(hours=3), req=None):
    return RawPosting(source_id=src, platform=src.split(":")[0], external_id=ext, company_slug="acme", company_name="Acme Inc", title=title,
                      location_raw=loc, description_text=desc, apply_url=f"https://x/{ext}",
                      dates=[DateField(name="first_published", value=pub, semantics=S.ORIGINAL_PUBLISH)], retrieved_at=NOW,
                      extra={"requisition_id": req} if req else {})

def test_end_to_end(tmp_path):
    st = Store(tmp_path / "t.db")
    good = "0-2 years of experience. SQL, Python, Tableau, Excel, dashboards. Visa sponsorship is available."
    j1, new1 = process(st, post("1", "Data Analyst I", good), None, NOW)
    j2, new2 = process(st, post("2", "Data Analyst I", good, src="lever:acme"), None, NOW)  # same vacancy, another source
    j3, _ = process(st, post("3", "Junior Data Analyst", "1 year of experience with SQL. We are unable to sponsor visas."), None, NOW)
    j4, _ = process(st, post("4", "Senior Data Engineer", "7+ years of experience"), None, NOW)
    st.commit()
    assert new1 and not new2 and j1 == j2, "cross-source duplicate must merge"
    r = {x["id"]: x for x in map(dict, st.q("select * from jobs"))}
    assert r[j1]["eligible"] == 1 and r[j1]["sponsorship_class"] == "A" and r[j1]["in_verified_24h"] == 1
    assert r[j3]["eligible"] == 0 and r[j3]["sponsorship_class"] == "E"
    assert r[j4]["eligible"] == 0
    cov = export(st, str(tmp_path / "out"))
    assert cov["jobs"]["duplicates_merged"] == 1 and cov["jobs"]["eligible"] == 1

def test_reseen_job_not_new(tmp_path):
    st = Store(tmp_path / "t.db")
    p = RawPosting(source_id="workday:a|wd1|x", platform="workday", external_id="R1", company_slug="a", title="Data Analyst",
                   location_raw="NYC, NY", apply_url="u", dates=[], retrieved_at=NOW)
    process(st, p, None, NOW - timedelta(days=3)); process(st, p, None, NOW)
    row = dict(st.q("select * from jobs")[0])
    assert row["in_unverified_new"] == 0 and row["freshness_class"] == "first_observed_only"

def test_distinct_requisitions_never_merge(tmp_path):
    st = Store(tmp_path / "t.db")
    a, _ = process(st, post("1", "Data Analyst", "x", req="R-1"), None, NOW)
    b, _ = process(st, post("2", "Data Analyst", "x", req="R-2"), None, NOW)
    assert a != b

def test_reassess_applies_new_rules(tmp_path, monkeypatch):
    from atlas.pipeline.run import reassess
    st = Store(tmp_path / "t.db")
    process(st, post("1", "Product Design Engineer (Early Career)", "SQL Python"), None, NOW - timedelta(days=1))
    st.x("update jobs set family='graduate_programs', updated_at=?", ((NOW - timedelta(days=1)).isoformat(),)); st.commit()
    log = {}; reassess(st, NOW.isoformat(), log)
    assert log["reassessed"] == 1 and st.q("select family from jobs")[0]["family"] is None

def test_reviewer_regressions(tmp_path):
    st = Store(tmp_path / "t.db")
    # qualifiers distinguish vacancies
    a, _ = process(st, post("1", "Data Analyst (Marketing)", "x"), None, NOW)
    b, _ = process(st, post("2", "Data Analyst (Finance)", "x"), None, NOW)
    assert a != b
    # two listings from the same source never merge
    c, _ = process(st, post("3", "BI Analyst", "x"), None, NOW)
    d, _ = process(st, post("4", "BI Analyst", "x"), None, NOW)
    assert c != d
    # an older original on one source plus a fresh date on another is not "verified 24h"
    old, _ = process(st, post("5", "Reporting Analyst", "x", pub=NOW - timedelta(days=40)), None, NOW)
    new, _ = process(st, post("6", "Reporting Analyst", "x", src="smartrecruiters:acme", pub=NOW - timedelta(hours=1)), None, NOW)
    row = dict(st.q("select * from jobs where id=?", (new,))[0])
    assert old == new and not row["in_verified_24h"]
