from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[3] / "config" / "taxonomy.yaml"


@dataclass(frozen=True)
class Classification:
    family: str | None
    tier: int | None
    relevant: bool
    reason: str


@lru_cache(maxsize=4)
def _load(path: str = str(CONFIG)):
    cfg = yaml.safe_load(open(path))
    fams = [(name, f["tier"], re.compile("|".join(f["title"]), re.I), f.get("require_signals", False))
            for name, f in cfg["families"].items()]
    hard = re.compile("|".join(cfg.get("hard_signals", cfg["signals"])), re.I)
    return fams, re.compile("|".join(cfg["signals"]), re.I), re.compile("|".join(cfg["exclude_title"]), re.I), cfg["search_terms"], hard


def search_terms() -> list[str]:
    return _load()[3]


def title_maybe_relevant(title: str) -> bool:
    """Cheap pre-filter before any detail fetch or NLP."""
    fams, _, excl, _, _ = _load()
    return not excl.search(title) and any(p.search(title) for _, _, p, _ in fams)


def classify(title: str, description: str = "") -> Classification:
    fams, sig, excl, _, hard = _load()
    if excl.search(title):
        return Classification(None, None, False, "excluded title")
    for name, tier, pat, need_sig in sorted(fams, key=lambda f: f[1]):
        if pat.search(title):
            if need_sig and description and (len(set(m.lower() for m in sig.findall(description))) < 2 or not hard.search(description)):
                return Classification(name, tier, False, "title needs data work (SQL, Python, BI tools) in the description")
            # a plain "Business Analyst" title is often requirements gathering, not analytics: needs data work in the text
            if re.search(r"business analyst", title, re.I) and not re.search(r"data|intelligence|\bbi\b|insight|analytics", title, re.I) \
                    and description and not hard.search(description):
                return Classification(name, tier, False, "business analyst without data work (SQL, Python, BI tools) in the description")
            return Classification(name, tier, True, f"title matches {name}")
    # semantic expansion: unconventional title, but description is strongly analytical
    if description and len(set(m.lower() for m in sig.findall(description))) >= 5 and hard.search(description) and re.search(r"analyst|engineer|scientist|associate", title, re.I):
        return Classification("data_analytics_bi", 1, True, "unconventional title with strong analytics signals (review)")
    return Classification(None, None, False, "no family match")
