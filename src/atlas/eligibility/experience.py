"""Deterministic experience/seniority extraction with evidence excerpts. Ambiguity routes to review."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

SENIOR_TITLE = re.compile(r"\b(senior|sr\.?|staff|principal|lead|manager|head of|director|vp|vice president|architect|chief)\b", re.I)
JUNIOR_TITLE = re.compile(r"\b(junior|jr\.?|associate|graduate|entry[- ]level|analyst i|engineer i|scientist i|new grad|early career|trainee|apprentice)\b|\b(analyst|engineer|scientist|developer) (i|1)\b", re.I)
NUM = r"(\d{1,2})"
WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
NOT_JOB = re.compile(r"\b(lived|resid\w*|time\s?frame|years?\s+old|age[sd]?\b|warranty|contract\s+term|commitment\s+of)", re.I)
MASTER_RX = re.compile(r"\b(master'?s|m\.?s\.?|graduate\s+degree|mba)\b", re.I)
BACH_RX = re.compile(r"\b(bachelor'?s|b\.?s\.?|b\.?a\.?|undergraduate)\b", re.I)
RANGE = re.compile(rf"{NUM}\s*(?:\+|plus)?\s*(?:-|–|to)\s*{NUM}\s*\+?\s*(?:years?|yrs?)", re.I)
PLUS = re.compile(rf"{NUM}\s*\+\s*(?:years?|yrs?)", re.I)
PLAIN = re.compile(rf"(?:at least|minimum(?: of)?|min\.?|over|more than)?\s*{NUM}\s*(?:years?|yrs?)(?:'|’)?\s*(?:of\s+)?(?:[\w/&-]+\s+){{0,4}}?(?:experience|exp)\b", re.I)
PREF = re.compile(r"\b(prefer(?:red)?|nice to have|a plus|bonus|desirable|ideally|advantageous)\b", re.I)
MASTERS_SUB = re.compile(r"\b(?:master'?s(?: degree)?|m\.?s\.?|graduate degree)\b.{0,60}\b(?:in lieu of|substitut\w*|counts? (?:as|for)|may replace|can replace)\b|\b(?:in lieu of|substitut\w*)\b.{0,40}\b(?:with|by) (?:a )?(?:master'?s|graduate degree)\b", re.I)
NO_EXP = re.compile(r"\b(no (?:prior |previous )?(?:work )?experience (?:required|necessary)|0\s*(?:-|to)\s*\d\s*years|recent graduates? (?:welcome|encouraged))\b", re.I)


@dataclass
class ExperienceResult:
    required_years_min: float | None = None
    preferred_years: float | None = None
    seniority: str = "unclear"        # entry | mid | senior | unclear
    masters_substitution: bool = False
    masters_route_years: float | None = None
    needs_review: bool = False
    evidence: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)


HEAD_PREF = re.compile(r"^\W*(preferred|nice[- ]to[- ]have|bonus|desired|desirable|additional|plus)\b.{0,40}:?$", re.I)
HEAD_REQ = re.compile(r"^\W*(required|requirements|minimum|basic|must[- ]have|qualifications|what you(?:'|’)ll need|who you are|you have|about you)\b.{0,40}$", re.I)


def _sentences(text: str) -> list[tuple[str, bool]]:
    """(sentence, under_preferred_heading). Headings are short standalone lines."""
    out, pref_section = [], False
    # flattened text (no line breaks): recover structure at ALL-CAPS headings such as "BASIC QUALIFICATIONS:"
    text = re.sub(r"\s+((?:BASIC|MINIMUM|REQUIRED|PREFERRED|DESIRED|ADDITIONAL|NICE[- ]TO[- ]HAVE|BONUS|KEY|WHAT\s+YOU|ABOUT\s+YOU|QUALIFICATIONS|REQUIREMENTS)[A-Z &/'’-]{0,40}:)\s*", r"\n\1\n", text or "")
    for line in text.split("\n"):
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
    masters_routes: list[float] = []
    for s, in_pref in _sentences(description):
        s = re.sub(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\s*\((\d{1,2})\)", r"\2", s, flags=re.I)   # "four (4) years"
        s = re.sub(r"\b(one|two|three|four|five|six|seven|eight|nine|ten)\b(?=\+?\s*(?:years?|yrs?)\b)", lambda m: str(WORDNUM[m.group(1).lower()]), s, flags=re.I)
        # alternatives ("4+ years; OR 3+ years with ...", "6+ with a BS / 3+ with an MS") are routes: keep the lowest, and remember the MS route
        alts = [c for c in re.split(r"\bor\b|\s/\s|;", s, flags=re.I) if re.search(r"\d\s*\+?\s*(?:-|to)?\s*\d*\s*(?:years?|yrs?)", c, re.I) and not NOT_JOB.search(c)]
        if len(alts) > 1:
            route_vals = []
            for c in alts:
                m = RANGE.search(c) or PLUS.search(c) or PLAIN.search(c)
                if m:
                    v = float(m.group(1)); route_vals.append(v)
                    if MASTER_RX.search(c) and not BACH_RX.search(c):
                        masters_routes.append(v)
            if route_vals:
                r.evidence.append(s[:240])
                (pref if (in_pref or PREF.search(s)) else req).append(min(route_vals))
                continue
        found = False
        for clause in re.split(r"[,;]\s+|\s+(?:and|while)\s+(?=\w+ (?:experience|skills))", s):   # "a plus" applies to its own clause only
            nums: list[float] = []
            if NOT_JOB.search(clause):   # "lived in the UK for 5 years" is not work experience
                continue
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
    if masters_routes:   # the candidate profile holds a master's degree: the master's route is the one that applies
        r.masters_route_years = min(masters_routes)
        r.reasons.append(f"master's route requires {r.masters_route_years:g} years")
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


def passes_gate(r: ExperienceResult, max_years: float = 2.0, has_masters: bool = True) -> bool:
    """Hard gate. Master's substitution can lower an effective requirement by up to 2y only if explicit."""
    if r.seniority == "senior":
        return False
    if r.required_years_min is None:
        return False  # unknown -> not auto-published; routed to review
    eff = r.required_years_min - (2.0 if r.masters_substitution else 0.0)
    if has_masters and r.masters_route_years is not None:   # profile holds a master's: its route applies, not a PhD/bachelor's route
        eff = r.masters_route_years
    elif not has_masters:
        eff = r.required_years_min   # substitution and master's routes only help candidates who hold one
    return eff <= max_years
