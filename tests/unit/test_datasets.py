from atlas.sponsorship.classify import decide
from atlas.sponsorship.datasets import parse_uk, parse_uscis
from atlas.sponsorship.text import TextSponsorship

UK = """Organisation Name,Town/City,County,Type & Rating,Route
Barclays Bank PLC,London,,Worker (A rating),Skilled Worker
Barclays Bank PLC,Glasgow,,Worker (A rating),Global Business Mobility: Senior or Specialist Worker
Everest Kitchen Ltd T/A Gurkha Swindon,Swindon,Wiltshire,Worker (A rating),Skilled Worker
Seasonal Farm Ltd,Kent,,Temporary Worker (A rating),Seasonal Worker
"""
US = """Fiscal Year,Employer,Initial Approval,Initial Denial,Continuing Approval,Continuing Denial,NAICS,Tax ID,State,City,ZIP
2025,"STRIPE, INC.","12","0","40","1",54,1,CA,SAN FRANCISCO,94080
2025,STRIPE INC,"3","0","0","0",54,1,CA,SAN FRANCISCO,94080
"""

def test_uk_only_skilled_worker_and_trading_names():
    r = parse_uk(UK)
    assert set(r) == {"barclays bank", "everest kitchen"}

def test_uscis_aggregates_name_variants():
    r = parse_uscis(US)
    assert r["stripe"]["initial_approvals"] == 15 and r["stripe"]["continuing_approvals"] == 40

def test_register_gives_b_only_in_matching_country():
    hit = [{"country": "GB", "dataset": "uk_sponsor_register", "employer_name": "Barclays Bank PLC", "detail": "{}"}]
    none = TextSponsorship("none", None)
    assert decide(none, ["GB"], hit).klass == "B"
    assert decide(none, ["US"], hit).klass == "D"            # UK licence says nothing about a US role
    assert decide(TextSponsorship("explicit_no", "x"), ["GB"], hit).klass == "E"   # role restriction overrides

def test_opt_welcome_is_not_sponsorship():
    from atlas.sponsorship.text import analyze
    assert decide(analyze("STEM OPT candidates are welcome."), ["US"], []).klass == "D"
