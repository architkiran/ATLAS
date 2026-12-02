"""Turn RawPostings into canonical, assessed, ranked jobs. Pure-ish: all I/O goes through Store."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone

from atlas.contracts.models import DateField, RawPosting
from atlas.db.store import Store
from atlas.eligibility.experience import extract, passes_gate
from atlas.eligibility.extras import deadline, salary
from atlas.eligibility.location import arrangement, countries
from atlas.eligibility.taxonomy import classify
from atlas.freshness.engine import assess
from atlas.pipeline.normalize import fingerprint, name_from_slug, norm_company
from atlas.ranking.score import profile, score
from atlas.sponsorship.classify import decide
from atlas.sponsorship.text import analyze


def _iso(d):
    return d.isoformat() if d else None


def _dt(s):
    return datetime.fromisoformat(s) if s else None


def register_hits(store: Store, company_norm: str) -> list[dict]:
    return [dict(r) for r in store.q("select * from sponsor_register where employer_norm = ?", (company_norm,))]


def process(store: Store, p: RawPosting, company_name: str | None, now: datetime | None = None) -> tuple[str, bool]:
    """Returns (job_id, is_new_canonical)."""
    now = now or datetime.now(timezone.utc)
    company = p.company_name or company_name or name_from_slug(p.company_slug)
    cnorm = norm_company(company)
    obs = store.q("select job_id, first_seen_at from observations where source_id=? and external_id=?", (p.source_id, p.external_id))
    req = p.extra.get("requisition_id")
    fp = fingerprint(company, p.title, p.location_raw, str(req) if req else None)
    job_id, is_new, reposted = None, False, False
    if obs:
        job_id = obs[0]["job_id"]
        first_seen = _dt(obs[0]["first_seen_at"])
    else:
        first_seen = now
        hit = store.q("""select id, status from jobs where fingerprint=? and not exists
                         (select 1 from observations o where o.job_id = jobs.id and o.source_id = ?)""", (fp, p.source_id))
        if hit:   # same vacancy seen through ANOTHER source; two listings from one source are never merged
            job_id = hit[0]["id"]
            reposted = hit[0]["status"] == "closed"  # it had disappeared everywhere, now back under a new listing
    prior = store.q("select first_observed_at, reposted, countries from jobs where id=?", (job_id,)) if job_id else []
    reposted = reposted or bool(prior and prior[0]["reposted"])   # once observed as reposted, stays reposted
    job_first = min(_dt(prior[0]["first_observed_at"]), first_seen) if prior else first_seen
    if not job_id:
        job_id, is_new = str(uuid.uuid4()), True

    cls = classify(p.title, p.description_text)
    exp = extract(p.title, p.description_text)
    ctry = countries(p.location_raw)
    if not ctry and isinstance(p.extra.get("country"), str) and len(p.extra["country"]) == 2:
        code = p.extra["country"].upper().replace("UK", "GB")
        ctry = [code if code in ("US", "CA", "GB", "AU") else "OTHER"]
    if not ctry and prior:   # keep countries learned earlier (e.g. from a Workday detail call) when the location text is vague
        ctry = json.loads(prior[0]["countries"] or "[]")
    # dates from every source of this vacancy count: a newer date from a second source can't hide an older original
    other = [DateField.model_validate(d) for o in store.q("select raw_dates from observations where job_id=? and source_id<>?", (job_id, p.source_id))
             for d in json.loads(o["raw_dates"])]
    fr = assess(p.dates + other, job_first, now, reposted=reposted)  # job_first carries prior observations, so re-seen jobs are never "new"
    txt = analyze(p.description_text)
    sp = decide(txt, ctry, register_hits(store, cnorm))
    review = list(exp.reasons) if exp.needs_review else []
    if sp.needs_review:
        review.append(sp.reason)
    if "review" in cls.reason:
        review.append(cls.reason)
    if not p.description_text:
        review.append("description not retrieved")
    if txt.signal not in ("citizenship_required",) and re.search(r"\b(?:security|secret|ts/sci|top secret|public trust)\s+clearance\b", p.description_text, re.I):
        review.append("security clearance mentioned (preferred or unspecified); eligibility for visa holders unclear")
    job = {"relevant": cls.relevant, "countries": ctry, "sponsorship_class": sp.klass, "experience_ok": passes_gate(exp, profile()["max_required_years"],
                                                                         any(re.search(r"\b(ms|m\.s\.|master|mba|msc)\b", d, re.I) for d in profile().get("degrees", []))),
           "company_norm": cnorm, "title": p.title, "description": p.description_text, "required_years": exp.required_years_min,
           "tier": cls.tier, "in_verified_24h": fr.in_verified_24h, "latest_possible_at": fr.latest_possible,
           "original_published_at": fr.original_published_at}
    dl, dl_ev = deadline(p.description_text, ctry[0] if ctry else None)
    smin, smax, scur = salary(p.description_text, ctry[0] if ctry else None)
    sc = score(job, now)
    if sc.eligible and any("clearance" in r for r in review):   # unresolved eligibility question: hold out of the eligible feed
        sc.eligible, sc.priority = False, "ineligible"
        sc.gate_reasons.append("held for review: security clearance mentioned")
    row = dict(id=job_id, fingerprint=fp, company_key=cnorm, company_name=company, title=p.title, family=cls.family, tier=cls.tier,
               seniority=exp.seniority, countries=Store.j(ctry), location=p.location_raw, arrangement=arrangement(p.location_raw, p.extra.get("workplaceType") or ""),
               employment_type=p.employment_type_raw, description=p.description_text[:20000], required_years=exp.required_years_min,
               preferred_years=exp.preferred_years, masters_sub=int(exp.masters_substitution), canonical_url=p.canonical_url or p.apply_url,
               apply_url=p.apply_url, requisition_id=str(req) if req else None, original_published_at=_iso(fr.original_published_at),
               freshness_class=fr.klass.value, freshness_reason=fr.reason, earliest_possible_at=_iso(fr.earliest_possible),
               latest_possible_at=_iso(fr.latest_possible), in_verified_24h=int(fr.in_verified_24h), in_unverified_new=int(fr.in_unverified_new_feed),
               first_observed_at=_iso(job_first), last_observed_at=_iso(now), status="open" if not (dl and dl < now) else "closed", reposted=int(reposted),
               deadline=_iso(dl), deadline_evidence=dl_ev, salary_min=smin, salary_max=smax, salary_currency=scur, sponsorship_class=sp.klass, sponsorship_signal=sp.reason,
               sponsorship_excerpt=Store.j(sp.evidence), experience_evidence=Store.j(exp.evidence), needs_review=int(bool(review) and cls.relevant),
               review_reasons=Store.j(review), eligible=int(sc.eligible), gate_reasons=Store.j(sc.gate_reasons), match_score=sc.breakdown.get("skills"),
               rank_score=sc.total, priority=sc.priority, score_breakdown=Store.j(sc.breakdown), matched_skills=Store.j(sc.matched),
               missing_skills=Store.j(sc.missing), updated_at=_iso(now))
    cols = ",".join(row)
    store.x(f"insert into jobs ({cols}) values ({','.join(':' + k for k in row)}) on conflict(id) do update set "
            + ",".join(f"{k}=excluded.{k}" for k in row if k not in ("id", "first_observed_at")), row)
    store.x("""insert into observations (source_id, external_id, job_id, source_url, raw_dates, first_seen_at, last_seen_at, active)
               values (?,?,?,?,?,?,?,1) on conflict(source_id, external_id) do update set last_seen_at=excluded.last_seen_at, raw_dates=excluded.raw_dates, active=1""",
            (p.source_id, p.external_id, job_id, p.apply_url, Store.j([d.model_dump() for d in p.dates]), _iso(first_seen), _iso(now)))
    return job_id, is_new
