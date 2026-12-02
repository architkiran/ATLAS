"""Deadline and salary extraction from posting text. Conservative: only explicit, parseable statements."""
from __future__ import annotations

import re
from datetime import datetime, timezone

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_DL = re.compile(r"(?:application\s+deadline|applications?\s+(?:close|closes|closing|due)|apply\s+(?:by|before)|closing\s+date|deadline(?:\s+to\s+apply)?)\s*(?:is|on|:)?\s*([^.\n;]{4,40})", re.I)
_D1 = re.compile(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(20\d\d)")
_D2 = re.compile(r"([A-Za-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)")
_D3 = re.compile(r"(20\d\d)-(\d\d)-(\d\d)")
_D4 = re.compile(r"(\d{1,2})/(\d{1,2})/(20\d\d)")


def _date(s: str, country_hint: str | None = None) -> datetime | None:
    try:
        if m := _D3.search(s):
            return datetime(int(m[1]), int(m[2]), int(m[3]), tzinfo=timezone.utc)
        if m := _D1.search(s):
            mo = MONTHS.get(m[2][:3].lower())
            return datetime(int(m[3]), mo, int(m[1]), tzinfo=timezone.utc) if mo else None
        if m := _D2.search(s):
            mo = MONTHS.get(m[1][:3].lower())
            return datetime(int(m[3]), mo, int(m[2]), tzinfo=timezone.utc) if mo else None
        if m := _D4.search(s):
            a, b = int(m[1]), int(m[2])
            if a > 12 or b > 12 or country_hint in ("GB", "AU"):   # day-first outside the US, or unambiguous
                d, mo = (a, b) if (a > 12 or country_hint in ("GB", "AU")) else (b, a)
            else:
                d, mo = b, a
            return datetime(int(m[3]), mo, d, tzinfo=timezone.utc)
    except ValueError:
        return None
    return None


def deadline(text: str, country_hint: str | None = None) -> tuple[datetime | None, str | None]:
    for m in _DL.finditer(text or ""):
        d = _date(m.group(1), country_hint)
        if d:
            return d, m.group(0).strip()[:160]
    return None, None


_CUR = {"$": "USD", "£": "GBP", "€": "EUR", "a$": "AUD", "aud": "AUD", "c$": "CAD", "cad": "CAD", "usd": "USD", "gbp": "GBP"}
_SAL = re.compile(r"(A\$|C\$|\$|£|AUD\s?|CAD\s?|USD\s?|GBP\s?)\s?(\d{2,3}(?:[,.]\d{3})+|\d{2,3}(?:\.\d)?\s?[kK])\s*(?:-|–|to)\s*(?:A\$|C\$|\$|£|AUD\s?|CAD\s?|USD\s?|GBP\s?)?\s?(\d{2,3}(?:[,.]\d{3})+|\d{2,3}(?:\.\d)?\s?[kK])(?!\s*(?:/|per)\s*(?:hour|hr|h)\b)")


def _num(s: str) -> float:
    s = s.replace(" ", "")
    return float(s[:-1]) * 1000 if s[-1] in "kK" else float(s.replace(",", "").replace(".", ""))


def salary(text: str, country_hint: str | None = None) -> tuple[float | None, float | None, str | None]:
    for m in _SAL.finditer(text or ""):
        lo, hi = _num(m[2]), _num(m[3])
        if 15_000 <= lo <= hi <= 1_000_000:   # annual figures only
            cur = _CUR.get(m[1].strip().lower())
            if cur == "USD" and country_hint in ("CA", "AU"):
                cur = {"CA": "CAD", "AU": "AUD"}[country_hint]   # "$" outside the US is the local dollar
            return lo, hi, cur
    return None, None, None
