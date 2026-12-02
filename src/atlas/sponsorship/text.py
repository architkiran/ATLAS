"""Role-level sponsorship language in the posting itself. Explicit restrictions override all employer history."""
from __future__ import annotations

import re
from dataclasses import dataclass

NEG = [
    r"(?:will|does|do|can|could|are|is)\s*not\s+(?:be\s+able\s+to\s+)?(?:provide|offer|consider|support|sponsor)\w*\s+(?:\w+\s+){0,4}(?:visa|sponsorship|work authori[sz]ation|immigration)",
    r"(?:unable|not able)\s+to\s+(?:provide|offer|support|sponsor)\w*\s+(?:\w+\s+){0,4}(?:visa|sponsorship|immigration)",
    r"(?:unable|not able)\s+to\s+sponsor\b",
    r"cannot\s+(?:transfer\s+(?:nor|or)\s+)?sponsor",
    r"(?:does|do|will)\s*(?:not|n't)\s+sponsor\b",
    r"not\s+considering\s+(?:applicants|candidates).{0,80}?(?:require|need)\w*\s+(?:\w+\s+){0,4}sponsorship",
    r"not\s+eligible\s+for\s+(?:\w+\s+){0,3}sponsorship",
    r"visa\s+sponsorship\s*[:\-]?\s*(?:no|none|not\s+available)\b",
    r"(?:do|does|will|can|are)\s*(?:not|n't)\s+(?:currently\s+)?(?:offer|provide|support)\s+(?:any\s+)?(?:h-?1b|visa|employment|work)?\s*(?:visa\s+)?sponsorship",
    r"(?:not|n't)\s+(?:currently\s+)?sponsor(?:ing)?\s+(?:any\s+)?(?:new\s+)?(?:h-?1b|visas?|applicants|candidates|employment)",
    r"(?:without|not require|no)\s+(?:the\s+)?(?:need\s+for\s+)?(?:current\s+or\s+future\s+)?(?:employer\s+|employment\s+|visa\s+)?sponsorship",
    r"sponsorship\s+(?:is\s+)?not\s+(?:available|offered|provided|supported)",
    r"no\s+(?:visa\s+)?sponsorship",
    r"must\s+(?:be\s+)?(?:legally\s+)?authori[sz]ed\s+to\s+work\s+(?:in\s+the\s+\w+(?:\s+\w+)?\s+)?(?:on\s+a\s+permanent\s+basis\s+)?without",
    r"(?:not\s+eligible|ineligible)\s+for\s+(?:visa\s+)?sponsorship",
]
CITIZEN = [r"\bu\.?s\.?\s+citizen(?:ship)?\s+(?:is\s+)?(?:required|only)",
           r"\bu\.?s\.?\s+citizen(?:ship)?\s+or\s+(?:lawful\s+)?permanent\s+residen\w*\s+(?:status\s+)?(?:is\s+)?required",
           r"must\s+be\s+a\s+u\.?s\.?\s+(?:citizen|person)", r"\bu\.?s\.?\s+persons?\s+only",
           # export-control (ITAR/EAR) eligibility: F-1/OPT holders cannot satisfy these
           r"must\s+be\s+(?:a\s+)?(?:\(i\)\s*)?u\.?s\.?\s+citizen",
           r"(?:itar|ear|export\s+(?:control|regulation)s?|export[- ]controlled).{0,200}(?:u\.?s\.?\s+citizens?|u\.?s\.?\s+persons?|lawful,?\s+permanent\s+residen|green\s+card)",
           r"u\.?s\.?\s+person\s+(?:status\s+)?(?:is\s+)?required",
           # clearances stated as a requirement (soft "nice to have" wording is handled as a review flag, not here)
           r"(?:secret|top\s+secret|ts/sci|ts|public\s+trust|sc|dv)\s+(?:security\s+)?clearance\s+(?:is\s+)?(?:required|needed|mandatory)",
           r"clearance\s+level\s*:\s*(?:secret|top\s+secret|ts)",
           r"must\s+(?:have|hold|possess|be\s+able\s+to\s+obtain(?:\s+and\s+maintain)?)\s+(?:an?\s+)?(?:active\s+)?(?:\w+\s+){0,3}clearance",
           r"(?:possess\w*|hold\w*)\s+(?:and\s+(?:is\s+)?able\s+to\s+maintain\s+)?an?\s+active\s+(?:u\.?s\.?\s+)?(?:secret|top\s+secret|ts/sci)",
           r"ts/sci\s+with\s+(?:ci\s+|full[- ]scope\s+)?poly",
           r"(?<!may\s)(?<!might\s)(?:need|required)\s+to\s+be\s+eligible\s+for\s+(?:uk\s+)?security\s+clearance",
           r"(?:have\s+)?lived\s+in\s+the\s+(?:united\s+states|u\.?s\.?|uk|united\s+kingdom)\s+for\s+(?:at\s+least\s+)?(?:\w+\s+){0,5}years",
           r"without\s+(?:the\s+need\s+for\s+)?(?:sponsorship\s+for\s+)?an?\s+export\s+licen[cs]e", r"must\s+be\s+a\s+(?:u\.?s\.?\s+)?citizen",
           r"(?:active|current|ability to obtain)\s+(?:a\s+)?(?:secret|top secret|ts/sci|security)\s+clearance",
           r"citizenship\s+is\s+required", r"\bitar\b.{0,80}(?:u\.?s\.?\s+person|citizen)", r"canadian citizens? (?:or permanent residents? )?only",
           r"\bsc clearance\b|\bdv clearance\b|\bbaseline clearance\b|\bnv1\b|\bnv2\b"]
POS = [r"(?:visa|h-?1b|work permit|immigration|skilled worker)\s+sponsorship\s+(?:is\s+)?(?:available|offered|provided|supported|possible)",
       r"(?:we|will|can|able to|happy to|willing to)\s+(?:\w+\s+){0,2}sponsor\w*\s+(?:\w+\s+){0,3}(?:visa|h-?1b|work permit|candidates|employment)",
       r"sponsorship\s+(?:is\s+)?(?:available|offered|provided)", r"open\s+to\s+(?:visa\s+)?sponsorship",
]
# OPT/CPT eligibility is a work-authorization statement, not a sponsorship offer; recorded but never upgrades the class.
OPT = re.compile(r"\b(?:stem\s+)?(?:opt|cpt)\b\s+(?:candidates\s+)?(?:are\s+)?(?:welcome|eligible|encouraged|accepted)", re.I)
NEG_R, CIT_R, POS_R = (re.compile("|".join(x), re.I) for x in (NEG, CITIZEN, POS))


@dataclass
class TextSponsorship:
    signal: str          # explicit_no | citizenship_required | explicit_yes | conflicting | opt_welcome | none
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
    o = OPT.search(t)
    if o:
        return TextSponsorship("opt_welcome", _excerpt(t, o))
    return TextSponsorship("none", None)
