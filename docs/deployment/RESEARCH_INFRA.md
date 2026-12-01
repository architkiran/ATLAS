# ATLAS Infra Free-Tier Research (as of 2026-12-01)

Method: WebFetch of official pages. "UNVERIFIED" = not confirmed on an official page in this session. No figure here is from memory unless flagged.

## Supabase (Free)
Source: https://supabase.com/pricing ; https://supabase.com/docs/guides/deployment/going-into-prod ; https://supabase.com/docs/guides/database/connecting-to-postgres ; https://supabase.com/docs/guides/platform/billing-faq
- DB size 500 MB per project; egress 5 GB (+5 GB cached); file storage 1 GB; 50,000 MAU; 2 active projects (paused ones uncapped).
- Pausing: pricing page says free projects pause after 1 week of inactivity; docs say Supabase "may pause" projects with low activity over 7 days. Pro guarantees no pause. Restore from dashboard (restore time limit: not stated in fetched docs, UNVERIFIED).
- Mitigation: scheduled job that does a trivial query/REST call at least every few days (our GitHub Actions cron). Whether API pings count as "activity": UNVERIFIED, test it.
- No automatic/downloadable backups on Free. Plan own pg_dump to GitHub release artifact or R2.
- Pooler: shared pooler (Supavisor) available on Free; session port 5432, transaction port 6543 (no prepared statements). Shared pooler is IPv4-only; free-plan direct connection (db.<ref>.supabase.co:5432) is IPv6 only. GitHub-hosted runners are IPv4, so use the pooler from Actions.
- Auth and RLS: Auth included (50k MAU). RLS is standard Postgres; no plan gating seen. Not individually confirmed on a docs page this session (UNVERIFIED).
- Credit card: NOT stated on pricing or billing FAQ pages (FAQ says only that paid plans accept cards). UNVERIFIED; check at signup.

## Cloudflare Pages (Free)
Source: https://developers.cloudflare.com/pages/platform/limits/
- 500 builds/month, 1 concurrent build, 20 min build timeout, 20,000 files/site, 25 MiB per asset, 100 custom domains/project, 100 projects/account, deployments kept 30 days.
- Bandwidth: no cap listed on the limits page; "unlimited" static bandwidth is commonly claimed but not confirmed from an official page here (UNVERIFIED). Pages Functions count against Workers quotas.
- pages.dev subdomain: assumed standard (UNVERIFIED on a fetched page).

## GitHub Actions
Sources: https://docs.github.com/en/get-started/learning-about-github/githubs-plans ; https://docs.github.com/en/billing/managing-billing-for-your-products/managing-billing-for-github-actions/about-billing-for-github-actions ; https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- PUBLIC repos: standard GitHub-hosted runners free; self-hosted free.
- PRIVATE repos, Free plan: plans page says 2,000 minutes/month and 500 MB packages. Billing page frames it as $12 monthly credit at per-minute rates (Linux 1-core $0.002, Linux 2-core $0.006). $12 / $0.006 = 2,000 min, consistent. Cache 10 GB/repo, artifacts 500 MB shared.
- Minute multiplier / per-job round-up to whole minute: not confirmed in fetched docs (UNVERIFIED; historically Linux 1x, Windows 2x, macOS 10x).
- Schedule: POSIX cron, min interval 5 min, UTC default (IANA tz supported), workflow file must be on default branch, runs on latest default-branch commit. Delays possible under load, especially at top of hour; jobs may be dropped under high load, so avoid :00. Scheduled workflows in PUBLIC repos auto-disable after 60 days without repo activity (re-enable manually). Private repos: the 60-day rule is stated only for public repos in the docs fetched.
- Mitigation: commit a heartbeat (or use a keepalive step) if public; use off-peak minutes e.g. 17,43.

## Budget math: 5 runs/day
- 5 x 30 = 150 runs/month (155 in a 31-day month).
- Private repo, 2,000 min: average budget 13.3 min/run (12.9 for 31 days) on Linux 1x. If each run takes 5 min: 750 min (37.5%). 10 min: 1,500 (75%). 15 min: 2,250 (over).
- If each job rounds up (UNVERIFIED), multiple small jobs per run inflate cost; keep one job per run.
- Public repo: unlimited standard runners, but repo contents are public (do not commit private data, CV, secrets); 60-day inactivity rule applies.
- Recommendation: private repo, one job/run, target <=10 min, add a timeout-minutes cap.

## Fallback databases
- Neon Free (https://neon.com/pricing): no card; 100 projects; 100 CU-hours/project/month; scale to zero after 5 min; 1 GB/project (20 GB across projects); 5 GB egress/project; over-limit pauses compute or blocks writes, data not deleted. Best Postgres fallback (1 GB > Supabase 500 MB, no 7-day pause, but cold start).
- Cloudflare D1 (https://developers.cloudflare.com/d1/platform/pricing/): Free 5M rows read/day, 100k rows written/day, 5 GB total, 10 databases; resets 00:00 UTC. SQLite, fits Pages/Workers.
- Turso (https://turso.tech/pricing): Free 100 databases, 5 GB, 500M rows read/month, 10M rows written/month, 1-day PITR, "no credit card required".
