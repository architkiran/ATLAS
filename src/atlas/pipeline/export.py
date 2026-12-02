"""Static JSON export consumed by the web app. Contains only public job/source data and measured metrics: no resume,
profile or application data. Every number here is computed from the store; nothing is estimated."""
from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from atlas.crypto import encrypt
from atlas.db.store import Store

JOB_COLS = ["id", "company_name", "title", "family", "tier", "seniority", "countries", "location", "arrangement", "employment_type",
            "required_years", "preferred_years", "masters_sub", "apply_url", "canonical_url", "requisition_id", "original_published_at",
            "freshness_class", "freshness_reason", "earliest_possible_at", "latest_possible_at", "in_verified_24h", "in_unverified_new",
            "first_observed_at", "last_observed_at", "status", "sponsorship_class", "sponsorship_signal", "sponsorship_excerpt",
            "experience_evidence", "needs_review", "review_reasons", "eligible", "gate_reasons", "rank_score", "priority",
            "score_breakdown", "matched_skills", "missing_skills", "deadline", "deadline_evidence", "salary_min", "salary_max",
            "salary_currency", "reposted"]
JSON_COLS = {"countries", "sponsorship_excerpt", "experience_evidence", "review_reasons", "gate_reasons", "score_breakdown", "matched_skills", "missing_skills"}


def _row(r) -> dict:
    d = {k: r[k] for k in JOB_COLS}
    for k in JSON_COLS:
        d[k] = json.loads(d[k] or "[]")
    d["countries"] = sorted({c if c in ("US", "CA", "GB", "AU") else "OTHER" for c in d["countries"]})
    for k in ("in_verified_24h", "in_unverified_new", "needs_review", "eligible", "masters_sub", "reposted"):
        d[k] = bool(d[k])
    return d


def export(store: Store, out_dir: str) -> dict:
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    gen = datetime.now(timezone.utc).isoformat()
    rows = store.q(f"select {','.join(JOB_COLS)}, description from jobs where family is not null and status='open' order by rank_score desc")
    jobs, descs = [], {}
    for r in rows:
        jobs.append(_row(r))
        descs[r["id"]] = (r["description"] or "")[:8000]
    obs = store.q("select job_id, source_id, source_url, raw_dates, first_seen_at, last_seen_at, active from observations")
    by_job: dict = {}
    for o in obs:
        by_job.setdefault(o["job_id"], []).append({"source_id": o["source_id"], "url": o["source_url"], "raw_dates": json.loads(o["raw_dates"]),
                                                   "first_seen_at": o["first_seen_at"], "last_seen_at": o["last_seen_at"], "active": bool(o["active"])})
    for j in jobs:
        j["observations"] = by_job.get(j["id"], [])
    sources = [dict(r) for r in store.q("select * from sources order by relevant_jobs desc, jobs_seen desc")]
    frontier = Counter(r["status"] for r in store.q("select status from frontier"))
    frontier_by_platform = Counter((r["platform"], r["status"]) for r in store.q("select platform, status from frontier"))
    runs = [dict(r) | {"stats": json.loads(r["stats"])} for r in store.q("select * from pipeline_runs order by id desc limit 60")]
    src_runs = [dict(r) for r in store.q("select * from source_runs order by id desc limit 400")]
    by_source = Counter()
    for j in jobs:
        for s in {o["source_id"] for o in j["observations"]}:
            by_source[s.split(":")[0]] += 1
    elig = [j for j in jobs if j["eligible"]]
    total_rel = max(1, sum(by_source.values()))
    top2 = sum(c for _, c in by_source.most_common(2)) / total_rel
    stale = [s["id"] for s in sources if s["state"] in ("active", "degraded") and s["last_success_at"] and
             (datetime.now(timezone.utc) - datetime.fromisoformat(s["last_success_at"])).days >= 3]
    coverage = {
        "generated_at": gen,
        "sources": {"registered": len(sources), "by_state": Counter(s["state"] for s in sources),
                    "by_platform": Counter(s["platform"] for s in sources),
                    "active_by_platform": Counter(s["platform"] for s in sources if s["state"] == "active"), "by_method": Counter(s["discovery_method"] for s in sources),
                    "never_succeeded": sum(1 for s in sources if not s["last_success_at"]), "stale_3d": len(stale)},
        "frontier": {"by_status": frontier, "by_platform": {f"{p}|{st}": c for (p, st), c in frontier_by_platform.items()}},
        "jobs": {"relevant_open": len(jobs), "eligible": len(elig), "verified_24h": sum(j["in_verified_24h"] for j in jobs),
                 "eligible_verified_24h": sum(j["in_verified_24h"] for j in elig), "unverified_new": sum(j["in_unverified_new"] for j in jobs),
                 "needs_review": sum(j["needs_review"] for j in jobs),
                 "by_country": Counter(c for j in jobs for c in j["countries"]), "by_family": Counter(j["family"] for j in jobs),
                 "by_sponsorship": Counter(j["sponsorship_class"] for j in jobs), "by_freshness": Counter(j["freshness_class"] for j in jobs),
                 "eligible_by_sponsorship": Counter(j["sponsorship_class"] for j in elig),
                 "timestamp_verified_rate": round(sum(1 for j in jobs if j["original_published_at"]) / max(1, len(jobs)), 3),
                 "duplicates_merged": sum(1 for j in jobs if len({o["source_id"] for o in j["observations"]}) > 1)},
        "relevant_jobs_by_platform": by_source, "top2_platform_share": round(top2, 3),
    }
    key = os.environ.get("ATLAS_DATA_KEY")
    import yaml
    rules = yaml.safe_load(open(Path(__file__).resolve().parents[3] / "config" / "immigration_rules.yaml"))
    reg = {r["dataset"]: {"employers": r["n"], "version": r["v"], "retrieved_at": r["t"]}
           for r in store.q("select dataset, count(*) n, max(dataset_version) v, max(retrieved_at) t from sponsor_register group by dataset")}
    files = {"jobs.json": jobs, "descriptions.json": descs, "sources.json": sources, "coverage.json": coverage,
             "runs.json": {"pipeline": runs, "source_runs": src_runs}, "countries.json": {"rules": rules, "registers": reg}, "meta.json": {"generated_at": gen, "jobs": len(jobs)}}
    for name, data in files.items():
        raw = json.dumps(data, default=str, separators=(",", ":")).encode()
        if key:
            (out / (name + ".enc")).write_bytes(encrypt(raw, key))
            (out / name).unlink(missing_ok=True)
        else:
            (out / name).write_bytes(raw)
    # meta.json stays readable so the app knows whether to ask for the passphrase; it holds no data
    (out / "meta.json").write_text(json.dumps({"encrypted": bool(key), "format": 1}))
    return coverage
