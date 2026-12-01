"""Deterministic experience/seniority extraction with evidence excerpts. Ambiguity routes to review."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

SENIOR_TITLE = re.compile(r"\b(senior|sr\.?|staff|principal|lead|manager|head of|director|vp|vice president|architect|chief)\b", re.I)
JUNIOR_TITLE = re.compile(r"\b(junior|jr\.?|associate|graduate|entry[- ]level|analyst i|engineer i|scientist i|new grad|early career|trainee|apprentice)\b|\b(analyst|engineer|scientist|developer) (i|1)\b", re.I)
NUM = r"(\d{1,2})"
RANGE = re.compile(rf"{NUM}\s*(?:\+|plus)?\s*(?:-|–|to)\s*{NUM}\s*\+?\s*(?:years?|yrs?)", re.I)
PLUS = re.compile(rf"{NUM}\s*\+\s*(?:years?|yrs?)", re.I)
PLAIN = re.compile(rf"(?:at least|minimum(?: of)?|min\.?|over|more than)?\s*{NUM}\s*(?:years?|yrs?)(?:'|’)?\s*(?:of\s+)?(?:relevant\s+|professional\s+|work\s+|industry\s+|hands[- ]on\s+)*(?:experience|exp)", re.I)
PREF = re.compile(r"\b(prefer(?:red)?|nice to have|a plus|bonus|desirable|ideally|advantageous)\b", re.I)
MASTERS_SUB = re.compile(r"\b(?:master'?s(?: degree)?|m\.?s\.?|graduate degree)\b.{0,60}\b(?:in lieu of|substitut\w*|counts? (?:as|for)|may replace|can replace)\b|\b(?:in lieu of|substitut\w*)\b.{0,40}\b(?:with|by) (?:a )?(?:master'?s|graduate degree)\b", re.I)
NO_EXP = re.compile(r"\b(no (?:prior |previous )?(?:work )?experience (?:required|necessary)|0\s*(?:-|to)\s*\d\s*years|recent graduates? (?:welcome|encouraged))\b", re.I)


@dataclass
class ExperienceResult:
    required_years_min: float | None = None
    preferred_years: float | None = None
    seniority: str = "unclear"        # entry | mid | senior | unclear
    masters_substitution: bool = False
    needs_review: bool = False
    evidence: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


HEAD_PREF = re.compile(r"^\W*(preferred|nice[- ]to[- ]have|bonus|desired|desirable|additional|plus)\b.{0,40}$", re.I)
HEAD_REQ = re.compile(r"^\W*(required|requirements|minimum|basic|must[- ]have|qualifications|what you(?:'|’)ll need|who you are|you have|about you)\b.{0,40}$", re.I)


def _sentences(text: str) -> list[tuple[str, bool]]:
    """(sentence, under_preferred_heading). Headings are short standalone lines."""
    out, pref_section = [], False
    for line in (text or "").split("\n"):
        ln = line.strip(" •-*\t")
        if not ln:
            continue
        if len(ln) <= 60 and HEAD_PREF.match(ln):
            pref_section = True; continue
        if len(ln) <= 60 and HEAD_REQ.match(ln):
            pref_section = False; continue
        for s in re.split(r"(?<=[.!?;])\s+", ln):
            if s.strip():
                out.append((s.strip(), pref_section))
    return out


def extract(title: str, description: str) -> ExperienceResult:
    r = ExperienceResult()
    req: list[float] = []
    pref: list[float] = []
    for s, in_pref in _sentences(description):
        found = False
        for clause in re.split(r"[,;]\s+|\s+(?:and|while)\s+(?=\w+ (?:experience|skills))", s):   # "a plus" applies to its own clause only
            nums: list[float] = []
            m = RANGE.search(clause)
            if m:
                nums.append(float(m.group(1)))      # lower bound is the requirement
            else:
                nums += [float(x) for x in PLUS.findall(clause)]
                nums += [float(x) for x in PLAIN.findall(clause)]
            if nums:
                found = True
                (pref if (in_pref or PREF.search(clause)) else req).extend(nums)
        if found:
            r.evidence.append(s[:240])
    if req:
        r.required_years_min = max(req)
    if pref:
        r.preferred_years = max(pref)
    r.masters_substitution = bool(MASTERS_SUB.search(description))
    if r.masters_substitution:
        r.reasons.append("master's degree may substitute for some experience")
    if NO_EXP.search(description) and r.required_years_min is None:
        r.required_years_min = 0.0

    senior_t, junior_t = bool(SENIOR_TITLE.search(title)), bool(JUNIOR_TITLE.search(title))
    if senior_t and not junior_t:
        r.seniority = "senior"
    elif junior_t and not senior_t:
        r.seniority = "entry"
    elif r.required_years_min is not None:
        r.seniority = "entry" if r.required_years_min <= 2 else ("mid" if r.required_years_min <= 5 else "senior")
    # conflicts between title label and body evidence go to review; labels are never trusted alone
    if r.seniority == "entry" and r.required_years_min is not None and r.required_years_min > 2:
        r.needs_review = True; r.reasons.append("entry-level title but body requires >2 years")
    if r.seniority == "senior" and r.required_years_min is not None and r.required_years_min <= 2:
        r.needs_review = True; r.reasons.append("senior title but body requires <=2 years")
    if r.required_years_min is None and r.seniority in ("unclear", "mid"):
        r.needs_review = True; r.reasons.append("no explicit experience requirement found")
    return r


def passes_gate(r: ExperienceResult, max_years: float = 2.0) -> bool:
    """Hard gate. Master's substitution can lower an effective requirement by up to 2y only if explicit."""
    if r.seniority == "senior":
        return False
    if r.required_years_min is None:
        return False  # unknown -> not auto-published; routed to review
    eff = r.required_years_min - (2.0 if r.masters_substitution else 0.0)
    return eff <= max_years
