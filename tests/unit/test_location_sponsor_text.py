import pytest

from atlas.eligibility.location import countries
from atlas.sponsorship.text import analyze


@pytest.mark.parametrize("loc,exp", [("Boston, MA", ["US"]), ("Toronto, ON", ["CA"]), ("London, UK", ["GB"]), ("Sydney, NSW", ["AU"]),
  ("Remote - United States", ["US"]), ("Bengaluru, India", ["OTHER"]), ("New York, NY; London, United Kingdom", ["GB", "US"]),
  ("Vancouver, British Columbia, Canada", ["CA"]), (None, [])])
def test_countries(loc, exp):
    assert sorted(countries(loc)) == sorted(exp)

@pytest.mark.parametrize("txt,sig", [
 ("We are unable to sponsor visas for this role.", "explicit_no"),
 ("Applicants must be authorized to work in the United States without the need for current or future sponsorship.", "explicit_no"),
 ("This company will not provide visa sponsorship.", "explicit_no"),
 ("Sponsorship is not available for this position.", "explicit_no"),
 ("U.S. citizenship is required due to government contracts.", "citizenship_required"),
 ("Candidates must have an active Secret clearance.", "citizenship_required"),
 ("Visa sponsorship is available for this role.", "explicit_yes"),
 ("We will sponsor H-1B visas for qualified candidates.", "explicit_yes"),
 ("OPT candidates are welcome to apply.", "opt_welcome"),
 ("We are unable to sponsor at this time.", "explicit_no"),
 ("We do not offer H-1B sponsorship.", "explicit_no"),
 ("ITAR REQUIREMENTS: To conform to U.S. Government export regulations, applicant must be a (i) U.S. citizen or national, (ii) U.S. lawful, permanent resident (aka green card holder)", "citizenship_required"),
 ("U.S. Person status is required as this position needs to access export controlled data.", "citizenship_required"),
 ("We comply with export regulations and value diverse teams.", "none"),
 ("U.S. citizenship or permanent residency is required.", "citizenship_required"),
 ("Great team, SQL and Python.", "none"),
 ("Visa sponsorship is available. Note: we do not sponsor visas for contractors.", "conflicting"),
])
def test_text(txt, sig):
    assert analyze(txt).signal == sig

@pytest.mark.parametrize("loc,exp", [("Bengaluru, KA, IN", ["OTHER"]), ("Indianapolis, IN", ["US"]), ("Pune, MH, IN", ["OTHER"])])
def test_state_code_collisions(loc, exp):
    assert countries(loc) == exp
