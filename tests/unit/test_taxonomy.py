import pytest

from atlas.eligibility.taxonomy import classify, title_maybe_relevant


@pytest.mark.parametrize("t,fam", [("Data Analyst I", "data_analytics_bi"), ("Junior BI Developer", "data_analytics_bi"),
  ("Associate Data Engineer", "technical_data"), ("2027 Graduate Analyst Programme", "graduate_programs"),
  ("Analytics Engineer", "technical_data")])
def test_families(t, fam):
    assert classify(t).family == fam and classify(t).relevant

@pytest.mark.parametrize("t", ["Data Analyst Intern", "Sales Representative", "Warehouse Associate", "Software Engineer"])
def test_irrelevant(t):
    assert not classify(t).relevant

def test_tier2_needs_signals():
    assert not classify("Compliance Analyst", "Review contracts and policies with legal team.").relevant
    assert classify("Compliance Analyst", "Build SQL dashboards and Tableau reporting for KPIs.").relevant

def test_semantic_expansion():
    c = classify("Associate, Performance Office", "SQL, Python, Tableau dashboards, forecasting, statistics and KPI reporting")
    assert c.relevant and "review" in c.reason

def test_prefilter():
    assert title_maybe_relevant("Financial Analyst") and not title_maybe_relevant("Account Executive")

@pytest.mark.parametrize("t", ["Product Design Engineer (Early Career)", "Site Reliability Engineer - Data Engineering", "SRE, Data Platform"])
def test_false_positives_from_live_run(t):
    assert not classify(t).relevant
