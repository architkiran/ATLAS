"""Country detection from free-text locations. Returns ISO-2 for the four target countries, 'OTHER', or None."""
from __future__ import annotations

import re

US_STATES = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split()
US_NAMES = ["united states", "usa", "u.s.", "new york", "california", "texas", "massachusetts", "boston", "san francisco", "seattle",
            "chicago", "atlanta", "washington", "illinois", "new jersey", "pennsylvania", "virginia", "north carolina", "colorado", "florida",
            "georgia", "austin", "denver", "los angeles", "charlotte", "dallas", "houston", "phoenix", "minneapolis", "pittsburgh", "detroit"]
CA = ["canada", "ontario", "toronto", "vancouver", "montreal", "montréal", "calgary", "ottawa", "british columbia", "quebec", "québec",
      "alberta", "waterloo", "edmonton", "winnipeg", "halifax", "mississauga"]
CA_PROV = "ON BC QC AB MB SK NS NB NL PE".split()
UK = ["united kingdom", "england", "scotland", "wales", "northern ireland", "london", "manchester", "edinburgh", "glasgow", "birmingham",
      "leeds", "bristol", "cambridge, uk", "belfast", "cardiff", "reading, uk", "\\buk\\b", "great britain"]
AU = ["australia", "sydney", "melbourne", "brisbane", "perth", "adelaide", "canberra", "new south wales", "victoria, au", "queensland",
      "\\bnsw\\b", "\\bvic\\b", "\\bqld\\b", "\\bact\\b, au"]
OTHER = ["india", "bangalore", "bengaluru", "hyderabad", "pune", "chennai", "mumbai", "gurgaon", "gurugram", "noida", "delhi", "germany", "berlin", "munich", "france", "paris", "netherlands", "amsterdam",
         "ireland", "dublin", "singapore", "japan", "tokyo", "poland", "warsaw", "spain", "madrid", "brazil", "mexico", "china", "israel",
         "tel aviv", "switzerland", "zurich", "philippines", "romania", "portugal", "lisbon", "italy", "sweden", "hong kong", "costa rica"]


def _rx(words):
    def b(w):  # word boundaries only where the term starts/ends with a word character ("u.s." must still match)
        return (r"\b" if w[0].isalnum() else "") + re.escape(w) + (r"\b" if w[-1].isalnum() else "")
    return re.compile("|".join(w if w.startswith("\\b") else b(w) for w in words), re.I)


_US, _CA, _UK, _AU, _OT = _rx(US_NAMES), _rx(CA), _rx(UK), _rx(AU), _rx(OTHER)
_ST = re.compile(r",\s*(" + "|".join(US_STATES) + r")\b")
_PR = re.compile(r",\s*(" + "|".join(CA_PROV) + r")\b")


def countries(loc: str | None) -> list[str]:
    if not loc:
        return []
    out = []
    other = bool(_OT.search(loc))
    for code, rx in (("CA", _CA), ("GB", _UK), ("AU", _AU)):
        if rx.search(loc):
            out.append(code)
    if _PR.search(loc) and "CA" not in out and not _ST.search(loc):
        out.append("CA")
    if _US.search(loc) or (_ST.search(loc) and not other):   # "Bengaluru, KA, IN" is not Indiana
        out.append("US")
    if not out and other:
        out.append("OTHER")
    return out


def arrangement(loc: str | None, extra: str = "") -> str | None:
    t = f"{loc or ''} {extra}".lower()
    if "hybrid" in t:
        return "hybrid"
    if "remote" in t:
        return "remote"
    return "onsite" if loc else None
