"""Orchestrator: discovery -> validation -> acquisition -> processing -> lifecycle -> export.
Bounded by wall-clock budget, per-run source cap and the BudgetManager mode. Idempotent: safe to re-run."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import time
from datetime import datetime, timedelta, timezone

import httpx

from atlas.adapters.base import AdapterError, ErrorClass
from atlas.adapters.jsonld import safe_public_url
from atlas.adapters.registry import ADAPTERS, BOARD_SEEDS
from atlas.adapters.workday import Workday, WorkdayLane
from atlas.db.store import Store
from atlas.discovery.detect import detect
from atlas.discovery.seeds import github_seed_urls, issue_seed_urls, urls_in_text
from atlas.eligibility.taxonomy import search_terms, title_maybe_relevant
from atlas.pipeline.process import process

UTC = timezone.utc


def now() -> datetime:
    return datetime.now(UTC)


def iso(d: datetime) -> str:
    return d.isoformat()


def add_frontier(store: Store, platform: str, slug: str, company: str | None, origin: str, relevance: float = 0.5) -> bool:
    cur = store.x("insert or ignore into frontier (platform, slug, company_name, origin, relevance, discovered_at) values (?,?,?,?,?,?)",
                  (platform, slug, company, origin, relevance, iso(now())))
    return cur.rowcount == 1


async def discover(store: Store, client: httpx.AsyncClient, log: dict) -> None:
    added = 0
    async for url, company, origin in github_seed_urls(client):
        if url is None:
            log.setdefault("seed_errors", []).append(origin)
            continue
        t = detect(url)
        if t and t.platform in ADAPTERS:
            added += add_frontier(store, t.platform, t.slug, company, origin)
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if repo and token:
        async for url, _, origin in issue_seed_urls(client, repo, token):
            if url is None:
                log.setdefault("seed_errors", []).append(origin)
                continue
            t = detect(url)
            if t and t.platform in ADAPTERS:
                added += add_frontier(store, t.platform, t.slug, None, origin, 0.95)   # owner asked for it: validate first
            elif safe_public_url(url):   # unknown platform: try schema.org JobPosting data on the page itself
                added += add_frontier(store, "jsonld", url.split("#")[0], None, origin, 0.9)
            else:
                log.setdefault("unsupported_submissions", []).append(url[:200])
    for plat, slug in BOARD_SEEDS:
        store.x("""insert or ignore into sources (id, platform, slug, company_name, state, discovery_method, priority, next_run_at, created_at)
                   values (?,?,?,?, 'active', 'board_registry', 0.6, ?, ?)""", (f"{plat}:{slug}", plat, slug, None, iso(now()), iso(now())))
    store.commit()
    log["frontier_added"] = added


async def validate(store: Store, client: httpx.AsyncClient, limit: int, log: dict) -> None:
    """Probe queued frontier candidates; only a successful real probe activates a source."""
    # legacy: before 2026-12-01 a throttled probe was recorded as a rejection; give those candidates another chance
    store.x("update frontier set status='queued', result='requeued: earlier probe was throttled, not absent' where result='probe failed'")
    # spread the expansion budget across platforms so one slow platform cannot starve the rest
    per = max(10, limit // max(1, len(ADAPTERS)))
    rows = []
    for plat in ADAPTERS:
        cap = min(per, WorkdayLane.budget // 3) if plat == "workday" else per
        rows += store.q("select * from frontier where status='queued' and platform=? order by relevance desc, id limit ?", (plat, cap))
    sem, ok = asyncio.Semaphore(8), 0
    retry = 0

    async def one(r):
        nonlocal ok, retry
        async with sem:
            a = ADAPTERS[r["platform"]](client)
            res = await a.probe(r["slug"])
        sid = f"{r['platform']}:{r['slug']}"
        if res == "retry":
            retry += 1
            store.x("update frontier set result='probe throttled or errored; will retry', relevance=relevance*0.95 where id=?", (r["id"],))
            return
        good = res == "ok"
        store.x("update frontier set status=?, validated_at=?, result=? where id=?",
                ("validated" if good else "rejected", iso(now()), "probe ok" if good else "tenant not found (404/410/422)", r["id"]))
        if good:
            ok += 1
            store.x("""insert or ignore into sources (id, platform, slug, company_name, state, discovery_method, discovered_from, priority, next_run_at, created_at)
                       values (?,?,?,?, 'active', 'autonomous_discovery', ?, ?, ?, ?)""",
                    (sid, r["platform"], r["slug"], r["company_name"], r["origin"], r["relevance"], iso(now()), iso(now())))

    await asyncio.gather(*(one(r) for r in rows))
    store.commit()
    log["validated"], log["validated_ok"], log["validate_retry"] = len(rows), ok, retry


async def hydrate(adapter, posting):
    if posting.platform == "workday":
        return await adapter.hydrate(posting)
    if posting.platform == "smartrecruiters":
        r = await adapter.client.get(f"https://api.smartrecruiters.com/v1/companies/{posting.company_slug}/postings/{posting.external_id}", timeout=30)
        if r.status_code == 200:
            secs = (r.json().get("jobAd") or {}).get("sections") or {}
            from atlas.adapters.base import strip_html
            posting.description_text = strip_html(" ".join((v or {}).get("text", "") for v in secs.values()))
    return posting


async def acquire(store: Store, client: httpx.AsyncClient, run_id: int, max_sources: int, deadline: float, detail_cap: int, log: dict):
    due = store.q("""select * from sources where state in ('active','degraded','approved') and (next_run_at is null or next_run_at <= ?)
                     order by priority desc, coalesce(last_success_at,'') asc limit ?""", (iso(now()), max_sources))
    sem = asyncio.Semaphore(6)
    stats = {"sources_attempted": 0, "sources_ok": 0, "fetched": 0, "prefiltered": 0, "processed": 0, "new_jobs": 0, "details": 0, "failures": {}}
    detail_budget = [detail_cap]
    lock = asyncio.Lock()

    async def one(src):
        async with sem:
            if time.monotonic() > deadline:   # checked after acquiring a slot, so queued sources don't start late
                stats["skipped_deadline"] = stats.get("skipped_deadline", 0) + 1
                return
            started, t0 = now(), time.monotonic()
            stats["sources_attempted"] += 1
            adapter = Workday(client, terms=search_terms()) if src["platform"] == "workday" else ADAPTERS[src["platform"]](client)
            try:
                postings = await adapter.fetch(src["slug"], src["id"])
            except AdapterError as e:
                if e.klass == ErrorClass.RATE_LIMITED:   # throttling is not the source's fault: back off, don't degrade
                    async with lock:
                        store.x("update sources set last_attempt_at=?, last_error=?, next_run_at=? where id=?",
                                (iso(started), e.klass.value, iso(now() + timedelta(hours=3)), src["id"]))
                    stats["failures"]["rate_limited"] = stats["failures"].get("rate_limited", 0) + 1
                    return
                fails = src["consecutive_failures"] + 1
                state = "retired" if e.klass == ErrorClass.NOT_FOUND and fails >= 2 else "degraded" if fails >= 3 else src["state"]
                backoff = timedelta(hours=min(72, 2 ** fails))
                async with lock:
                    store.x("update sources set consecutive_failures=?, state=?, last_attempt_at=?, last_error=?, next_run_at=? where id=?",
                            (fails, state, iso(started), e.klass.value, iso(now() + backoff), src["id"]))
                    if state == "retired":   # a tenant that no longer exists has no live listings
                        store.x("update observations set active=0 where source_id=?", (src["id"],))
                    store.x("insert into source_runs (source_id, pipeline_run_id, started_at, finished_at, ok, error_class, duration_ms) values (?,?,?,?,0,?,?)",
                            (src["id"], run_id, iso(started), iso(now()), e.klass.value, int((time.monotonic() - t0) * 1000)))
                stats["failures"][e.klass.value] = stats["failures"].get(e.klass.value, 0) + 1
                return
            cand = [p for p in postings if title_maybe_relevant(p.title)]
            for p in cand:
                if p.extra.get("needs_detail") and detail_budget[0] > 0 and time.monotonic() < deadline:
                    detail_budget[0] -= 1
                    try:
                        await hydrate(adapter, p)
                        stats["details"] += 1
                    except Exception:  # noqa: BLE001  detail failure leaves description empty -> review
                        pass
            async with lock:
                new = 0
                seen_ids = [p.external_id for p in cand]
                for p in cand:
                    _, is_new = process(store, p, src["company_name"])
                    new += is_new
                    for u in urls_in_text(p.description_text):  # autonomous expansion from links inside vacancies
                        t = detect(u)
                        if t and t.platform in ADAPTERS and t.source_id != src["id"]:
                            add_frontier(store, t.platform, t.slug, None, f"job_description:{src['id']}", 0.6)
                # lifecycle: postings no longer returned by a successful fetch are inactive; jobs with no active observation close
                ph = ",".join("?" * len(seen_ids)) or "''"
                if adapter.complete:
                    store.x(f"update observations set active=0 where source_id=? and external_id not in ({ph})", (src["id"], *seen_ids))
                else:   # partial fetch: only listings unseen for 7 days are treated as gone
                    store.x(f"update observations set active=0 where source_id=? and external_id not in ({ph}) and last_seen_at < ?",
                            (src["id"], *seen_ids, iso(now() - timedelta(days=7))))
                rel = store.q("select count(*) c from jobs j join observations o on o.job_id=j.id where o.source_id=? and o.active=1 and j.family is not null", (src["id"],))[0]["c"]
                hours = 4 if rel >= 3 else 12 if rel >= 1 else 72   # adaptive cadence by unique relevant yield
                hours = max(hours, getattr(adapter, "min_interval_hours", 0))   # honour source terms (e.g. Remotive)
                store.x("""update sources set consecutive_failures=0, state='active', last_attempt_at=?, last_success_at=?, last_error=null,
                           next_run_at=?, jobs_seen=?, relevant_jobs=? where id=?""",
                        (iso(started), iso(now()), iso(now() + timedelta(hours=hours)), len(postings), rel, src["id"]))
                store.x("""insert into source_runs (source_id, pipeline_run_id, started_at, finished_at, ok, jobs_fetched, jobs_relevant, jobs_new, duration_ms)
                           values (?,?,?,?,1,?,?,?,?)""", (src["id"], run_id, iso(started), iso(now()), len(postings), len(cand), new, int((time.monotonic() - t0) * 1000)))
                store.commit()
            stats["sources_ok"] += 1; stats["fetched"] += len(postings); stats["prefiltered"] += len(cand)
            stats["processed"] += len(cand); stats["new_jobs"] += new

    await asyncio.gather(*(one(s) for s in due))
    store.x("""update jobs set status='closed' where status='open' and not exists
               (select 1 from observations o where o.job_id = jobs.id and o.active=1)""")
    store.commit()
    stats["workday_requests"] = WorkdayLane.used
    log.update(stats)


def reassess(store: Store, touched_since: str, log: dict) -> None:
    """Re-apply current rules (taxonomy, experience, freshness, sponsorship, ranking) to stored open jobs not refreshed
    in this run, so logic fixes take effect immediately instead of waiting for each source's next fetch."""
    from atlas.contracts.models import DateField, RawPosting
    rows = store.q("""select j.*, o.source_id, o.external_id, o.raw_dates from jobs j
                      join observations o on o.job_id = j.id and o.active = 1
                      where j.status='open' and j.updated_at < ? group by j.id""", (touched_since,))
    n = 0
    for r in rows:
        p = RawPosting(source_id=r["source_id"], platform=r["source_id"].split(":")[0], external_id=r["external_id"],
                       company_slug=r["company_key"], company_name=r["company_name"], title=r["title"], location_raw=r["location"],
                       description_text=r["description"] or "", apply_url=r["apply_url"], canonical_url=r["canonical_url"],
                       employment_type_raw=r["employment_type"], dates=[DateField.model_validate(d) for d in json.loads(r["raw_dates"])],
                       retrieved_at=now(), extra={"requisition_id": r["requisition_id"]} if r["requisition_id"] else {})
        process(store, p, r["company_name"])
        n += 1
    store.commit()
    log["reassessed"] = n


async def main(args) -> dict:
    store = Store(args.db)
    t_end = time.monotonic() + args.minutes * 60
    run_id = store.x("insert into pipeline_runs (kind, scheduled_for, started_at) values (?,?,?)", (args.mode, args.scheduled_for, iso(now()))).lastrowid
    store.commit()
    log: dict = {}
    WorkdayLane.reset(budget=args.workday_budget)
    limits = httpx.Limits(max_connections=20, max_keepalive_connections=10)
    async with httpx.AsyncClient(follow_redirects=True, limits=limits, timeout=30) as client:
        if args.mode in ("full", "datasets"):
            from atlas.sponsorship.datasets import H, refresh
            with httpx.Client(headers=H, follow_redirects=True, timeout=60) as sync:
                refresh(store, sync, log)   # same thread: the SQLite connection is thread-bound
        if args.mode in ("full", "discover"):
            await discover(store, client, log)
        if args.mode in ("full", "discover", "validate"):
            await validate(store, client, args.validate, log)
        run_started = iso(now())
        if args.mode in ("full", "acquire"):
            await acquire(store, client, run_id, args.max_sources, t_end, args.detail_cap, log)
        if args.mode in ("full", "acquire", "reassess", "datasets"):
            reassess(store, run_started, log)
    store.x("update pipeline_runs set finished_at=?, status='ok', stats=? where id=?", (iso(now()), json.dumps(log), run_id))
    store.commit()
    from atlas.pipeline.export import export
    export(store, args.export)
    print(json.dumps(log, indent=1))
    return log


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/atlas.db")
    ap.add_argument("--mode", default="full", choices=["full", "discover", "validate", "acquire", "reassess", "datasets"])
    ap.add_argument("--minutes", type=float, default=12)
    ap.add_argument("--max-sources", type=int, default=250)
    ap.add_argument("--validate", type=int, default=300, help="frontier candidates to probe this run (expansion budget)")
    ap.add_argument("--detail-cap", type=int, default=700)
    ap.add_argument("--scheduled-for", default=None)
    ap.add_argument("--workday-budget", type=int, default=150, help="max Workday requests per run (shared per-IP limit)")
    ap.add_argument("--export", default="apps/web/public/data")
    asyncio.run(main(ap.parse_args()))


if __name__ == "__main__":
    cli()
