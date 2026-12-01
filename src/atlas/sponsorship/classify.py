"""Combine role-level text evidence with employer-level register evidence into A-E. Restrictions always win."""
from __future__ import annotations

import json
from dataclasses import dataclass

from atlas.sponsorship.text import TextSponsorship

# Which register datasets count as strong current employer evidence for a country (B), vs historical (C).
STRONG = {"GB": {"uk_sponsor_register"}, "US": {"us_h1b_recent"}, "CA": {"ca_lmia_recent"}}
HISTORICAL = {"US": {"us_h1b_historical"}, "CA": {"ca_lmia_historical"}}


@dataclass
class SponsorDecision:
    klass: str
    reason: str
    evidence: list[dict]
    needs_review: bool = False


def decide(text: TextSponsorship, countries: list[str], register_hits: list[dict]) -> SponsorDecision:
    if text.signal in ("explicit_no", "citizenship_required"):
        return SponsorDecision("E", f"posting states {text.signal.replace('_', ' ')}", [{"type": "posting_text", "excerpt": text.excerpt}])
    if text.signal == "explicit_yes":
        return SponsorDecision("A", "posting explicitly offers sponsorship", [{"type": "posting_text", "excerpt": text.excerpt}])
    if text.signal == "conflicting":
        return SponsorDecision("D", "posting contains conflicting sponsorship statements", [{"type": "posting_text", "excerpt": text.excerpt}], True)
    note = [{"type": "posting_text", "excerpt": text.excerpt, "note": "OPT/CPT eligibility stated; this is not a sponsorship offer"}] if text.signal == "opt_welcome" else []
    strong = [h for h in register_hits if h["country"] in countries and h["dataset"] in STRONG.get(h["country"], set())]
    if strong:
        return SponsorDecision("B", "employer name matches a current official sponsorship record in the job country; legal entity and role not confirmed",
                               note + [{"type": "register", **h, "detail": json.loads(h["detail"] or "{}")} for h in strong])
    hist = [h for h in register_hits if h["country"] in countries and h["dataset"] in HISTORICAL.get(h["country"], set())]
    if hist:
        return SponsorDecision("C", "employer has historical sponsorship records only", note + [{"type": "register", **h} for h in hist])
    return SponsorDecision("D", "no sponsorship evidence found", note)
