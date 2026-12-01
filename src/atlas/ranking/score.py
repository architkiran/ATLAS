"""Mandatory gates first, then an interpretable weighted score. Not a hiring probability."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import yaml

_CFG = Path(__file__).resolve().parents[3] / "config"
# Private profile (untracked, or written from the ATLAS_PROFILE_YAML secret in CI); example used only as fallback.
PROFILE = _CFG / "profile.yaml" if (_CFG / "profile.yaml").exists() else _CFG / "profile.example.yaml"
SPONSOR_SCORE = {"A": 1.0, "B": 0.7, "C": 0.4, "D": 0.15, "E": 0.0}
FAMILY_SCORE = {1: 1.0, 4: 0.9, 3: 0.85, 2: 0.7}


@lru_cache(maxsize=2)
def profile(path: str = str(PROFILE)) -> dict:
    return yaml.safe_load(open(path))


@dataclass
class Score:
    eligible: bool
    gate_reasons: list[str] = field(default_factory=list)
    total: float = 0.0
    breakdown: dict = field(default_factory=dict)
    matched: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    priority: str = "ineligible"


def skill_match(text: str, skills: list[str]) -> tuple[list[str], float]:
    t = (text or "").lower()
    matched = [s for s in skills if re.search(r"(?<![a-z])" + re.escape(s) + r"(?![a-z])", t)]
    # score saturates: 6 matched profile skills in a posting is a strong match
    return matched, min(1.0, len(matched) / 6)


JD_SKILLS = ["sql", "python", "r", "excel", "tableau", "power bi", "looker", "spark", "pyspark", "airflow", "dbt", "snowflake", "bigquery",
             "redshift", "aws", "azure", "gcp", "java", "scala", "sas", "stata", "vba", "kafka", "databricks", "machine learning", "statistics",
             "pandas", "a/b testing", "etl", "data modeling", "postgresql", "mysql", "javascript", "docker", "kubernetes", "salesforce", "sap"]


def score(job: dict, now: datetime) -> Score:
    p = profile()
    w = p["ranking_weights"]
    s = Score(eligible=True)
    if not job["relevant"]:
        s.gate_reasons.append("not a target job family")
    if not set(job["countries"]) & set(p["target_countries"]):
        s.gate_reasons.append("outside target countries")
    if job["sponsorship_class"] == "E" and p.get("needs_sponsorship"):
        s.gate_reasons.append("explicit sponsorship restriction or citizenship/clearance requirement")
    if not job["experience_ok"]:
        s.gate_reasons.append("experience requirement above limit or unknown")
    from atlas.pipeline.normalize import norm_company
    if job["company_norm"] in {norm_company(c) for c in p.get("excluded_employers", [])}:
        s.gate_reasons.append("excluded employer")
    s.eligible = not s.gate_reasons

    s.matched, skills = skill_match(f"{job['title']} {job['description']}", p["skills"])
    jd = {k for k in JD_SKILLS if re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", (job["description"] or "").lower())}
    s.missing = sorted(jd - set(s.matched))
    if not job["description"]:
        skills = 0.3  # unknown, not zero
    ry = job.get("required_years")
    exp = 1.0 if ry is None or ry <= 0 else 0.9 if ry <= 1 else 0.75 if ry <= 2 else 0.2
    if job.get("required_years") is None:
        exp = 0.5
    fam = FAMILY_SCORE.get(job.get("tier"), 0.0)
    if job.get("in_verified_24h"):
        fresh = 1.0
    elif job.get("latest_possible_at"):
        age_d = max(0.0, (now - job["latest_possible_at"]).total_seconds() / 86400)
        fresh = max(0.0, 1 - age_d / 30) * (0.8 if not job.get("original_published_at") else 1.0)
    else:
        fresh = 0.3
    evid = (0.5 if job.get("original_published_at") else 0.0) + (0.25 if job.get("required_years") is not None else 0) + \
           (0.25 if job["sponsorship_class"] in ("A", "E") else 0.0)
    s.breakdown = {"sponsorship": SPONSOR_SCORE[job["sponsorship_class"]], "skills": round(skills, 3), "experience": exp,
                   "family": fam, "freshness": round(fresh, 3), "evidence": evid}
    s.total = round(100 * sum(w[k] * v for k, v in s.breakdown.items()), 1)
    if not s.eligible:
        s.priority = "ineligible"
    elif s.total >= 70:
        s.priority = "exceptional"
    elif s.total >= 55:
        s.priority = "strong"
    elif s.total >= 40:
        s.priority = "worth_investigating"
    else:
        s.priority = "lower"
    return s
