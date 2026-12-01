import pytest

from atlas.eligibility.experience import extract, passes_gate


def t(title, desc): return extract(title, desc)

def test_required_vs_preferred():
    r = t("Data Analyst", "Requires 1+ years of experience with SQL. 3+ years of experience with Tableau is a plus.")
    assert r.required_years_min == 1 and r.preferred_years == 3 and passes_gate(r)

def test_range_uses_lower_bound():
    assert t("Analyst", "3-5 years of experience in analytics").required_years_min == 3

def test_three_years_fails_gate():
    assert not passes_gate(t("Business Analyst", "Minimum 3 years of experience in BI."))

def test_senior_title_blocked():
    assert not passes_gate(t("Senior Data Engineer", "2 years of experience"))

def test_entry_title_conflicting_body_goes_to_review():
    r = t("Junior Data Analyst", "5+ years of experience required")
    assert r.needs_review and not passes_gate(r)

def test_no_experience_required():
    r = t("Graduate Analyst", "No prior experience required. Recent graduates welcome.")
    assert r.required_years_min == 0 and passes_gate(r)

def test_masters_substitution_only_when_explicit():
    r = t("Data Scientist", "3 years of experience; a Master's degree may be substituted for 1 year equivalent.")
    assert r.masters_substitution
    assert not passes_gate(t("Data Scientist", "3 years of experience; MS preferred."))

def test_unknown_requirement_not_auto_passed():
    r = t("Analyst", "Join our team and analyze data.")
    assert r.needs_review and not passes_gate(r)

@pytest.mark.parametrize("title", ["Staff Analyst", "Lead Data Engineer", "Analytics Manager", "Principal Scientist"])
def test_seniority_words(title):
    assert t(title, "").seniority == "senior"

def test_section_headings_decide_required_vs_preferred():
    desc = "Minimum Qualifications\n• 3+ years of experience in analytics\nPreferred Qualifications\n• 5+ years of experience with Tableau"
    r = t("Data Analyst", desc)
    assert r.required_years_min == 3 and r.preferred_years == 5 and not passes_gate(r)

def test_strip_html_keeps_blocks():
    from atlas.adapters.base import strip_html
    out = strip_html("<h3>Preferred</h3><ul><li>4 years of experience</li></ul><p>Basic</p><ul><li>1 year of experience</li></ul>")
    r = t("Analyst", out)
    assert "\n" in out and r.preferred_years == 4

def test_systems_is_not_a_masters_degree():
    r = t("Data Analyst", "BS in Information Systems or equivalent. 4+ years of experience.")
    assert not r.masters_substitution and not passes_gate(r)

def test_a_plus_applies_to_its_own_clause():
    r = t("Data Analyst", "Bachelor's with 5+ years of experience, Tableau experience a plus. 1+ years of SQL.")
    assert r.required_years_min == 5 and not passes_gate(r)
