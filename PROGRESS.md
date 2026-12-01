# ATLAS progress log

Last updated: 2026-12-01 (evening ET). Every number here comes from real runs; see "Measured results".

## Where things stand

| Area | Status |
|---|---|
| Source adapters | Greenhouse, Lever, Ashby, SmartRecruiters, Workable, Recruitee: live-verified. Workday: works but heavily rate-limited from GitHub runners (see Limitations) |
| Autonomous discovery | Live. Seeds: public GitHub job lists + links inside vacancies. Frontier with probe-based validation; ~4,100 candidate tenants found on first run, none hand-picked |
| Pipeline | Live on GitHub Actions, 5 runs/day, state on the `data` branch, adaptive cadence, backoff, lifecycle, reassess pass |
| Freshness | Strict 24h engine; only documented original-publish fields verify; edits are not reposts; cross-source dates combined |
| Eligibility | Config-driven taxonomy; section-aware experience extraction; country detection |
| Sponsorship | Posting-text restrictions/offers (A/E); UK Skilled Worker register and USCIS H-1B hub (B/C) resolved from publication pages |
| Ranking | Gates first, then weighted score with breakdown |
| Web app | Built (Overview, Opportunities with evidence, Graduate, Employers, Sources, Runs, Review, Applications, Settings), light/dark, mobile, encrypted-data unlock. Not deployed: needs owner decision |
| Privacy | Profile is a secret; optional AES-256-GCM encryption of all published data; guard blocks unencrypted private profile |
| Independent review | Done once (15 findings, all fixed with regression tests) |

## Measured results
- Run 1 (2026-12-01): 93 sources, 11,096 postings fetched, 407 relevant canonical roles.
- Run 2: 202 active sources across 7 platforms, 47,618 postings fetched, 1,254 relevant canonical roles, 79% with a verified original posting time.
- Workday: 3 requests before HTTP 429 from GitHub runner IPs; lane closed itself as designed.

## Limitations (honest)
- Workday (largest platform in discovery seeds, ~1,700 tenants) is effectively unavailable from shared CI IPs. Legitimate option: run `python -m atlas.pipeline.run --mode acquire` locally from your own connection. No evasion will be added.
- DOL LCA site returns 403 to CI; US employer evidence uses the USCIS H-1B hub instead. Canada LMIA current files not located yet. Australia has no public named sponsor list.
- Register matching is exact normalized-name only; subsidiaries and trading names can be missed.
- No labelled accuracy dataset yet, so precision/recall are unmeasured.
- Job boards (Adzuna, USAJOBS, Reed, Jooble) need free API keys from the owner; not integrated. LinkedIn, Indeed, Glassdoor, Handshake: no permitted automated access; import paths not built yet.
- No resume parsing yet: matching uses the profile skills list.
- Application tracker lives in browser storage only.

## Needs the owner
1. Add repository secrets `ATLAS_PROFILE_YAML` (your private profile) and `ATLAS_DATA_KEY` (a long passphrase). Until then the pipeline uses the example profile and publishes unencrypted job data.
2. Choose web hosting: GitHub Pages (free, public URL, data encrypted) or Cloudflare Pages + Access (free, login-gated). See docs/deployment/DEPLOYMENT.md.
3. Optional free API keys for USAJOBS / Adzuna / Reed.

## Next
- Labelled accuracy dataset and measured precision/recall
- Resume upload and parsing, semantic matching
- Job board adapters (after keys), RSS/JSON-LD/email-import acquisition paths
- Canada LMIA dataset, country intelligence pages, notifications
