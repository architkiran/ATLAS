"""Failure cases from the labelled accuracy audit (docs/ACCURACY_REPORT.md), kept so they never regress."""
import pytest

from atlas.eligibility.experience import extract, passes_gate
from atlas.eligibility.taxonomy import classify
from atlas.sponsorship.text import analyze


@pytest.mark.parametrize("txt,sig", [
 ("We are not considering applicants for this position that require any type of immigration sponsorship now or in the future (e.g. F1-OPT, F1-CPT, H-1B).", "explicit_no"),
 ("Please note this position is not eligible for employment visa sponsorship.", "explicit_no"),
 ("Seeq does not sponsor US F1 or H-1B work visas.", "explicit_no"),
 ("CapTech cannot transfer nor sponsor a work visa for this position.", "explicit_no"),
 ("Visa Sponsorship No", "explicit_no"),
 ("SECRET Security Clearance Required", "citizenship_required"),
 ("Clearance Level: TS/SCI, Must Have Clearance to Start", "citizenship_required"),
 ("Currently possesses and is able to maintain an active U.S. Secret security clearance", "citizenship_required"),
 ("Must be able to obtain and maintain a Public Trust clearance.", "citizenship_required"),
 ("TS/SCI with CI Poly Eligibility", "citizenship_required"),
 ("you will need to be eligible for UK Security Clearance (SC)", "citizenship_required"),
 ("you may need to be eligible for UK Security Clearance (SC) and willing to work on site", "none"),
 ("All employment is contingent upon ServiceNow obtaining any export license or other approval that may be required.", "none"),
])
def test_sponsorship_audit_cases(txt, sig):
    assert analyze(txt).signal == sig

def test_masters_route_applies():
    r = extract("Associate Data Scientist II", "Required: Bachelor's Degree and 2 years of experience; OR Master's Degree and 0 years of experience.")
    assert passes_gate(r)

def test_degree_routes_in_one_sentence():
    r = extract("Data Scientist", "6+ years of experience with a BS / 3+ years of experience with an MS / 1+ year with a PhD")
    assert r.masters_route_years == 3 and not passes_gate(r)

def test_spelled_out_and_wordy_years():
    assert extract("Analyst", "Minimum four (4) years of experience in Internal Audit").required_years_min == 4
    assert extract("Analyst", "5 years of Business Analysis experience required").required_years_min == 5

def test_residency_years_are_not_experience():
    assert extract("Analyst", "Must have lived in the UK for 5+ years. 1+ years of experience with SQL.").required_years_min == 1

def test_flattened_text_headings():
    r = extract("Engineer", "Intro text here BASIC QUALIFICATIONS: 1+ years of experience in SQL PREFERRED QUALIFICATIONS: 4+ years of experience with Spark")
    assert r.required_years_min == 1 and r.preferred_years == 4

@pytest.mark.parametrize("title", ["FPGA Engineer, New Grad", "Propulsion Engineer - New Grad", "Business Systems Analyst", "Sr Business Analyst - IT (SAP)"])
def test_relevance_false_positives(title):
    assert not classify(title, "Requirements gathering, stakeholder workshops, Excel reporting.").relevant
