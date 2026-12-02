# Source capability matrix

Status rule: **operational** requires a real successful ingestion. Evidence below is from the `live-smoke`
GitHub Actions run on 2026-12-01 (public tenants, no authentication).

| Platform | Access | Live ingest | Date field and semantics | Notes |
|---|---|---|---|---|
| Greenhouse | public Job Board API | verified (7/7 tenants, ~2,800 jobs) | `first_published` (original) + `updated_at` (modified). Live data shows updated_at often months after first_published, so updated_at is correctly NOT used as posting time | `content=true` returns descriptions |
| Lever | public Postings API | verified (2/4; plaid, kraken slugs 404) | `createdAt` only (epoch ms). Treated as CREATED, never as verified publication | Slug discovery needed; guessed slugs fail |
| Ashby | public posting API | verified (5/5) | `publishedAt` treated as LAST_UPDATED (docs say "last published"); never qualifies for verified 24h feed | Samples include 2021-dated postings, so age filter matters |
| SmartRecruiters | public Posting API | verified (2/3; `Visa` returned 0) | `releasedDate` (original) | Capped at 100 per page; pagination added and tested |
| Workable | public widget API | verified (1/2) | `published_on`, date only (cannot prove a 24h boundary) | `workable` slug 404 |
| Recruitee | public offers API | verified (1/2) | `published_at` + `created_at` | `recruitee` slug 404 |

| Workday | public career-site JSON (grey, see ADR 0003) | partial: works, but GitHub runner IPs get HTTP 429 after ~3 requests | `postedOn` relative string -> interval, never verified | paced single lane, 40 requests/run budget |

| SAP SuccessFactors (Career Site Builder) | public RSS feed `/services/rss/job/` | verified live on 4 employer sites (2026-12-01) | `pubDate` (meaning undocumented: UNKNOWN) | keyword queries, ~20 items each, partial fetch; 67 candidate hosts found by discovery |
| Teamtailor, Personio, We Work Remotely, Remotive, JSON-LD pages | public feeds / schema.org | contract-tested; awaiting first live run | conservative (UNKNOWN / CREATED) | Remotive: max 4 requests/day, attribution |

Not yet implemented: iCIMS, Oracle, SuccessFactors, Personio, Teamtailor, BambooHR, and all job boards.
LinkedIn, Indeed, Glassdoor, Handshake: no permitted free automated access is assumed; import paths only (see RESEARCH_SOURCES.md when ready).
Hand-written fixtures prove parsing only; live results above are the evidence of operation.
