# ATLAS progress log

Last updated: 2026-12-01

## Environment findings
- Cloud workspace and the user's Mac sandbox both block outbound access to job APIs (allowlist: GitHub, PyPI only).
  Live verification therefore runs in GitHub Actions (`live-smoke.yml`), and results are read back via `gh`.
- Until a live smoke run confirms a platform, its adapter is **contract-tested only** (hand-written fixtures), and
  its date semantics are unverified. No platform is marked operational without a live run.

## Done
- Package skeleton, typed contracts, 6 ATS adapters (Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee) with error classification
- 24h freshness engine (strict; updated_at never verifies), experience/seniority extractor, budget manager
- Live smoke run: ~4,500 real postings from 19 real tenants; SmartRecruiters pagination fixed after live run exposed 100-row cap
- CI + live-smoke workflows; unit and contract tests

## Done (research)
- docs/sources/RESEARCH_SOURCES.md, RESEARCH_VISA_DATA.md, docs/deployment/RESEARCH_INFRA.md (agent-written, UNVERIFIED items flagged; to be confirmed by CI runs)
- Core Postgres schema (database/migrations/0001_init.sql) with RLS, validated in CI against Postgres 16
- Ashby publishedAt downgraded to last-updated per research (never qualifies as verified original)

## In progress
- Persistence layer and pipeline runner

## Pending
- Pipeline persistence, dedup, discovery frontier, sponsorship datasets, ranking, UI, deployment

## Operational status (honest)
| Platform | Status |
|---|---|
| greenhouse, lever, ashby, smartrecruiters, workable, recruitee | live-verified 2026-12-01 via CI (see docs/sources/CAPABILITY_MATRIX.md) |
| everything else | not implemented |
