from __future__ import annotations

import hashlib
import re

_SUFFIX = re.compile(r"\b(inc|llc|ltd|limited|plc|corp|corporation|co|company|group|holdings|gmbh|sa|ag|pty|lp|llp|the)\b\.?", re.I)


def norm_company(name: str) -> str:
    s = _SUFFIX.sub(" ", (name or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def norm_title(t: str) -> str:
    s = (t or "").lower()
    s = re.sub(r"\(.*?\)|\[.*?\]", " ", s)
    s = re.sub(r"\b(i|1)\b", "i", s)
    s = re.sub(r"\s*[-–|,/]\s*(remote|hybrid|onsite|on-site|\w+, \w\w)$", "", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def norm_loc(loc: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (loc or "").lower()).strip()[:60]


def fingerprint(company: str, title: str, loc: str | None, req: str | None = None) -> str:
    """Layer 1/2: requisition when present; else company+title+location. Distinct requisitions never merge."""
    key = f"{norm_company(company)}|req:{req.strip().lower()}" if req else f"{norm_company(company)}|{norm_title(title)}|{norm_loc(loc)}"
    return hashlib.sha1(key.encode()).hexdigest()[:20]


def name_from_slug(slug: str) -> str:
    base = slug.split("|")[0]
    return re.sub(r"[-_]+", " ", base).strip().title()
