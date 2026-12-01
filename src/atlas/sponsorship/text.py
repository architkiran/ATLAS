"""Role-level sponsorship language in the posting itself. Explicit restrictions override all employer history."""
from __future__ import annotations

import re
from dataclasses import dataclass

NEG = [
    r"(?:will|does|do|can|could|are|is)\s*not\s+(?:be\s+able\s+to\s+)?(?:provide|offer|consider|support|sponsor)\w*\s+(?:\w+\s+){0,4}(?:visa|sponsorship|work authori[sz]ation|immigration)",
    r"(?:unable|not able)\s+to\s+(?:provide|offer|support|sponsor)\w*\s+(?:\w+\s+){0,4}(?:visa|sponsorship|immigration)",
    r"(?:without|not require|no)\s+(?:the\s+)?(?:need\s+for\s+)?(?:current\s+or\s+future\s+)?(?:employer\s+|employment\s+|visa\s+)?sponsorship",
    r"sponsorship\s+(?:is\s+)?not\s+(?:available|offered|provided|supported)",
    r"no\s+(?:visa\s+)?sponsorship",
    r"must\s+(?:be\s+)?(?:legally\s+)?authori[sz]ed\s+to\s+work\s+(?:in\s+the\s+\w+(?:\s+\w+)?\s+)?(?:on\s+a\s+permanent\s+basis\s+)?without",
    r"(?:not\s+eligible|ineligible)\s+for\s+(?:visa\s+)?sponsorship",
]
CITIZEN = [r"\bu\.?s\.?\s+citizen(?:ship)?\s+(?:is\s+)?(?:required|only)", r"must\s+be\s+a\s+(?:u\.?s\.?\s+)?citizen",
           r"(?:active|current|ability to obtain)\s+(?:a\s+)?(?:secret|top secret|ts/sci|security)\s+clearance",
           r"citizenship\s+is\s+required", r"\bitar\b.{0,80}(?:u\.?s\.?\s+person|citizen)", r"canadian citizens? (?:or permanent residents? )?only",
           r"\bsc clearance\b|\bdv clearance\b|\bbaseline clearance\b|\bnv1\b|\bnv2\b"]
POS = [r"(?:visa|h-?1b|work permit|immigration|skilled worker)\s+sponsorship\s+(?:is\s+)?(?:available|offered|provided|supported|possible)",
       r"(?:we|will|can|able to|happy to|willing to)\s+(?:\w+\s+){0,2}sponsor\w*\s+(?:\w+\s+){0,3}(?:visa|h-?1b|work permit|candidates|employment)",
       r"sponsorship\s+(?:is\s+)?(?:available|offered|provided)", r"open\s+to\s+(?:visa\s+)?sponsorship",
       r"(?:opt|stem opt|cpt)\s+(?:candidates\s+)?(?:are\s+)?(?:welcome|eligible|encouraged)"]
NEG_R, CIT_R, POS_R = (re.compile("|".join(x), re.I) for x in (NEG, CITIZEN, POS))


@dataclass
class TextSponsorship:
    signal: str          # explicit_no | citizenship_required | explicit_yes | conflicting | none
    excerpt: str | None


def _excerpt(text: str, m: re.Match) -> str:
    a, b = max(0, m.start() - 80), min(len(text), m.end() + 80)
    return text[a:b].strip()


def analyze(text: str) -> TextSponsorship:
    t = text or ""
    neg, cit = NEG_R.search(t), CIT_R.search(t)
    neg_spans = [m.span() for m in NEG_R.finditer(t)]
    pos = next((m for m in POS_R.finditer(t) if not any(a < m.end() and m.start() < b for a, b in neg_spans)), None)
    if cit:
        return TextSponsorship("citizenship_required", _excerpt(t, cit))
    if neg and pos:
        return TextSponsorship("conflicting", _excerpt(t, neg) + " || " + _excerpt(t, pos))
    if neg:
        return TextSponsorship("explicit_no", _excerpt(t, neg))
    if pos:
        return TextSponsorship("explicit_yes", _excerpt(t, pos))
    return TextSponsorship("none", None)
