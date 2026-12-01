# ATLAS Source Intelligence: Research Notes

Researched 2026-12-01 using WebFetch/WebSearch only. Nothing here was tested live (shell has no internet).
Evidence grades: **[OFFICIAL]** vendor docs fetched this session. **[3P]** third-party blog/scraper listing (weak evidence). **UNVERIFIED** could not confirm; do not build on it without a live test.

Legend for "Permitted": YES = documented public/keyed API for this use. GREY = undocumented endpoint used by the vendor's own careers page, no explicit ToS permission or prohibition found. NO = ToS prohibits.

## 1. Capability table (ATS)

| Source | Endpoint pattern | Auth | Pagination | Date field and semantics | Permitted | Reliability | Job-level posting date? |
|---|---|---|---|---|---|---|---|
| Greenhouse | `GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs[?content=true]`; detail `/jobs/{id}` | None for reads (Basic auth only for application POST) | None documented for list (response has `meta.total`) | `updated_at` (list + detail). `first_published` documented on detail only. Docs do not define what triggers `updated_at` | YES (public Job Board API) | High | PARTIAL: `first_published` needs a per-job detail call; list gives only `updated_at` (UNVERIFIED whether list also returns first_published) |
| Lever | `GET https://api.lever.co/v0/postings/{site}?mode=json` (EU: `api.eu.lever.co`); single `/{site}/{posting_id}` | None documented for GET (key only for POST apply) | `skip`, `limit`; filters location/commitment/team/department/level | `createdAt` NOT mentioned on the README page I fetched. UNVERIFIED (widely reported as epoch ms creation time) | YES | High | UNVERIFIED (likely yes via `createdAt`) |
| Ashby | `GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}?includeCompensation=true` | None | None documented (single response) | `publishedAt` ISO, doc says "when the job was last published" (so may reset on republish, not guaranteed original) | YES | High | YES but semantics = last published |
| SmartRecruiters | `GET https://api.smartrecruiters.com/v1/companies/{companyIdentifier}/postings` | Posting endpoint examples show no credentials; the separate "Public Posting API" page says API key or OAuth (scope `internal_postings_read`) for INTERNAL postings. Treat public list as no-auth but UNVERIFIED | `limit`, `offset`, response has `totalFound`; max limit not documented | `releasedDate` ISO; docs do not define it (first release vs re-release) | YES (public postings) | Medium-High | YES (semantics unverified) |
| Workable | `GET https://www.workable.com/api/accounts/{subdomain}?details=true` (public, no auth per readme spec). Widget form `apply.workable.com/api/v1/widget/accounts/{slug}` is UNVERIFIED (only seen via 3P) | None for public endpoint; the real API `https://{sub}.workable.com/spi/v3/jobs` needs token scope `r_jobs` (employer only) | None documented for public endpoint | `published_on` and `created_at`, both `YYYY-MM-DD` strings | YES (documented public endpoint) | Medium | YES (`published_on`, date only) |
| Recruitee | `GET https://{company}.recruitee.com/api/offers/` (filters `department`, `tag`); XML feed documented at docs.recruitee.com/docs/feed | Not described on fetched page; used by public careers sites. Auth UNVERIFIED | None documented | JSON field names not confirmed. XML feed: `<posted>` = "Date when job was added to the feed", `<updated>` = last update | YES for public Careers Site API (documented) | Medium-High | PARTIAL (`posted` is feed-add date) |
| Personio | `https://{company}.jobs.personio.de/xml` (doc example `myaccount.jobs.personio.de/xml`) | None documented (public feed) | None | `createdAt` in sample, e.g. `2016-05-31T12:14:07+0200` (only in example, not field table) | YES (documented XML feed) | Medium | YES (`createdAt`, creation date) |
| Teamtailor | RSS: `https://{company}.teamtailor.com/jobs.rss` (or custom domain `/jobs.rss`), params `offset`, `per_page` (default 100) | None (employer states data is public). JSON:API exists but needs employer key | `offset` + `per_page` | `pubDate` (publication date; only date field) | YES (official RSS guide) | High | YES |
| BambooHR | `https://{company}.bamboohr.com/careers/list` (+ `/careers/{id}/detail`) **[3P only]** | None | n/a | Not confirmed. UNVERIFIED | GREY (undocumented, used by their own careers page) | Medium | UNVERIFIED |
| Breezy HR | `https://{company}.breezy.hr/json` **[3P only]**. Official developer.breezy.hr only documents an authenticated API (`/signin` token) and no public feed | None for /json (UNVERIFIED officially) | n/a | "Published date" per 3P | GREY | Medium | PARTIAL, UNVERIFIED |
| JazzHR | Account API with employer API key; no open feed **[3P]** | Employer key | n/a | n/a | NO for third parties without key | Low | n/a |
| Pinpoint | `https://{company}.pinpointhq.com/postings.json` **[3P]** (replaces `jobs.json`). Respect `compensation_visible` | None | n/a | 3P says no posted date. UNVERIFIED | GREY | Medium | NO (per 3P) |
| Comeet | `GET https://www.comeet.co/careers-api/2.0/company/{company_uid}/positions?token=...` **[OFFICIAL]** | Company `token` required (employer must share; not discoverable) | None documented; use 60 s timeout | `time_updated` only (last update, not publish) | YES with token | High if token known | NO |
| Workday | `POST https://{tenant}.wd{N}.myworkdayjobs.com/wday/cxs/{tenant}/{site}/jobs` JSON body (offset, limit, searchText, appliedFacets); detail `GET .../wday/cxs/{tenant}/{site}{externalPath}` **[3P]** | None | `limit` max 20 (larger returns empty/400), step `offset`, stop at `total` | List `postedOn` = localized relative string ("Posted Today"), NOT a date; changes with Accept-Language. Detail `startDate` `YYYY-MM-DD` | GREY. No official public API for third parties; I found no explicit ToS statement (UNVERIFIED). Customer-facing careers site endpoint | Medium (per-tenant behavior, may change without notice) | PARTIAL: list is relative only; real date needs detail call |
| iCIMS | Standard XML job feed for job boards; approved partner access with OAuth2 **[3P]** | Partner approval | n/a | n/a | NO for ATLAS (partner only) | Low | n/a |
| Oracle Recruiting (ORC/CE) | Official REST docs list `recruitingCEJobRequisitions` (docs.oracle.com `op-recruitingcejobrequisitions-get.html`); public candidate-experience sites call `https://{host}/hcmRestApi/resources/latest/recruitingCEJobRequisitions` UNVERIFIED for anonymous use | Official REST API needs credentials. Anonymous CE use UNVERIFIED | UNVERIFIED | UNVERIFIED | GREY / UNVERIFIED | Unknown | UNVERIFIED |
| SuccessFactors | Official: Standard XML job feed / Job Distribution for approved job boards (SAP learning pages). No public JSON found | Customer-configured | n/a | n/a | NO for ATLAS (customer/partner configured) | Low | UNVERIFIED |
| Rippling | `GET https://api.rippling.com/platform/api/ats/v1/board/{slug}/jobs` **[3P]** thin list | None | n/a | None listed | GREY | Low | NO |

Notes
- Greenhouse docs: `https://docs.greenhouse.io/job-board.html` (old `developers.greenhouse.io` redirects there). Rate limit text: "Requests may be rate limited for security and traffic reasons", no numbers.
- Lever README: application POST limited to 2 req/s with 429; no GET limit stated.
- SmartRecruiters (customer API) limits: 10 req/s, 8 concurrent, 429 on excess, per credential. Source: developers.smartrecruiters.com/docs/rate-limiting. Whether this applies to anonymous public posting calls is UNVERIFIED.
- Workable authenticated v3 default `limit` 50, max 100; sorted ascending by insertion; filters `created_after`, `updated_after`. Not usable without employer token.

## 2. Tenant slug discovery (all ATS)

No ATS offers a legitimate directory of tenants. Compliant approaches:
1. Take the slug from a real job URL or "Apply" link already known (e.g. `boards.greenhouse.io/{token}`, `jobs.lever.co/{site}`, `jobs.ashbyhq.com/{name}`, `jobs.smartrecruiters.com/{id}`, `apply.workable.com/{slug}`, `{co}.recruitee.com`, `{co}.jobs.personio.de`, `{co}.teamtailor.com`, `{co}.bamboohr.com/careers`, `{co}.breezy.hr`, `{co}.pinpointhq.com`, `*.myworkdayjobs.com/{site}`). Workday: tenant, shard `wdN`, and site are all in any posting URL; they cannot be guessed [3P dev.to article].
2. Read the employer's own careers page HTML for ATS embed/iframe URLs.
3. Maintain a user-curated seed list (companies the user targets) and probe each ATS's slug with the company name variants. Probing is low volume and treated as GREY, keep to a few requests per company.
4. Comeet needs a token and Personio/Teamtailor need the exact subdomain; both come from the employer's careers page.
5. Do not brute-force slug dictionaries at scale (looks like scraping; not covered by any ToS reviewed).

## 3. Capability table (boards and aggregators)

| Source | Endpoint | Auth | Pagination | Date field | Limits / ToS | Permitted | Reliability | Job-level date? |
|---|---|---|---|---|---|---|---|---|
| USAJOBS | `GET https://data.usajobs.gov/api/Search` **[OFFICIAL]** | Free key; headers `Host: data.usajobs.gov`, `User-Agent: <registered email>`, `Authorization-Key: <key>` | `Page`, `ResultsPerPage` (max 500); response `NumberOfPages`, `SearchResultCountAll`. Max 10,000 rows per query | `PublicationStartDate` (posted date), also `PositionStartDate`, `PositionEndDate`, `ApplicationCloseDate`. Query `DatePosted` 0 to 60 days | Rate limit page lists only row caps; no req/s number found | YES | High | YES |
| Adzuna | `https://api.adzuna.com/v1/api/jobs/{country}/search/{page}?app_id=&app_key=` | Free `app_id` + `app_key` | Page number in path; page size param UNVERIFIED | `created` field UNVERIFIED (not on fetched page) | Rate limits and attribution UNVERIFIED; ToS at developer.adzuna.com/docs/terms_of_service (not read). Interactive docs at developer.adzuna.com/activedocs | YES (keyed API) | Medium-High | UNVERIFIED (`created` expected) |
| Jooble | REST API, key via request form at jooble.org/api/about | Key | UNVERIFIED | UNVERIFIED | Endpoint, method, limits UNVERIFIED (docs given after signup). ToS jooble.org/info/terms not read | YES with key | Unknown | UNVERIFIED |
| Remotive | `GET https://remotive.com/api/remote-jobs` (params `category`, `company_name`, `search`, `limit`); RSS `remotive.com/remote-jobs/rss-feed` | None | None (use `limit`) | `publication_date` (publication on remotive.com, e.g. `2020-02-15T10:23:26`) | Docs: max 4 requests/day advised, >2/min blocked; data delayed 24h; must link back and name Remotive; do not resell to other job sites. Source: github.com/remotive-com/remote-jobs-api and remotive.com/remote-jobs/api | YES with attribution | High | YES (24h delayed) |
| RemoteOK | `GET https://remoteok.com/api` (first element is legal notice) | None | Single array | Per job `date` (ISO) and `epoch` | ToS in feed: must link back with follow link and name Remote OK, else access suspended; no logo use | YES with attribution | High | YES |
| We Work Remotely | RSS `https://weworkremotely.com/remote-jobs.rss` plus per-category RSS (`/categories/remote-programming-jobs.rss` etc.) | None | None | RSS pubDate expected, UNVERIFIED | Only requirement stated: attribute links back to WWR | YES | High | UNVERIFIED (RSS pubDate typical) |
| Himalayas | `GET https://himalayas.app/jobs/api` (cursor), `/jobs/api/search` (page) | Optional free key `Authorization: Bearer` | Browse: `cursor`/`nextCursor`, limit max 20. Search: `page` | `pubDate` = LAST UPDATED (unix seconds), not original publish. `expiryDate` unix seconds | Keyed 60 req/min and 10,000/day; keyless lower (unspecified); responses cached 1h+; must show source link, use `applicationLink` unchanged, do not redistribute to other boards; api terms at himalayas.app/terms#api | YES for own use (personal display ok; check redistribution clause) | High | NO (updated, not original) |
| Arbeitnow | `GET https://www.arbeitnow.com/api/job-board-api` (UK: arbeitnow.co.uk) | None | Not described (Postman docs link) UNVERIFIED | `created_at` UNVERIFIED on fetched page | Commercial use requires contacting author for a fee; free for non-commercial | YES for personal non-commercial | Medium | UNVERIFIED |
| Reed (UK) | `GET https://www.reed.co.uk/api/1.0/search`, `/api/1.0/jobs/{id}` | Free key as Basic Auth username, blank password | `resultsToTake` (max 100), `resultsToSkip` | Details include expiration date; search lists no date on the fetched page (real API has `date`, UNVERIFIED) | No rate limit or ToS on fetched page | YES with key | Medium | UNVERIFIED |
| Job Bank Canada open data | Monthly CSV bulk files at open.canada.ca dataset `ea639e28-c0fc-48bf-b5dd-b8899bd43072` (EN and FR per month, Jan 2023 to Oct 2026) | None | n/a (files) | Dataset-level dates only; column-level posting date UNVERIFIED (not inspected) | Open Government Licence - Canada; updated monthly so ~1 month latent. No live API found | YES | High but stale | UNVERIFIED |
| Civil Service Jobs (UK) | Site returned a bot-verification interstitial; no API or RSS found | n/a | n/a | n/a | UNVERIFIED terms; do not scrape. Use Find a Job / official feeds only if documented | NOT VERIFIED, treat as NO | n/a | n/a |
| YC Work at a Startup | `workatastartup.com` robots.txt allows all (empty Disallow). No official public API found; only third-party scrapers | n/a | n/a | n/a | ToS not read, UNVERIFIED. Treat as GREY; prefer company ATS pages of YC companies | GREY | Low | n/a |
| HN Who is hiring | Official HN Firebase API `https://hacker-news.firebaseio.com/v0/` (no auth, "no rate limit" per README). Threads are posted by user `whoishiring`; Algolia search API (`hn.algolia.com/api`) docs page did not render, so Algolia endpoints UNVERIFIED | None | Item ids, comment `kids` array | Item `time` = unix creation time of the comment | Public API, permitted | YES | High (free text, needs parsing) | YES (comment time) |
| GitHub open job lists | Raw markdown/JSON in public repos (e.g. new-grad/internship lists). I did not verify any specific repo this session | None (GitHub API or raw files; unauthenticated 60 req/h) | n/a | Varies, often only commit dates | Per-repo license UNVERIFIED | YES in principle | Low-Medium (curation lag, dead links) | Usually NO (use git commit date as proxy) |

## 4. NOT permitted: LinkedIn, Indeed, Glassdoor, Handshake, ZipRecruiter

| Site | Position | Evidence |
|---|---|---|
| LinkedIn | User Agreement prohibits scraping and bots (section 8.2). Direct fetch was blocked by robots.txt so clause text is UNVERIFIED this session. Only partner/Talent APIs exist (learn.microsoft.com/linkedin/talent). Do not scrape or automate. | Known policy, text UNVERIFIED here |
| Indeed | ToS Acceptable Use: no crawling, scraping or extracting data, no reproducing content, no AI-training use | conductatlas.com/platform/indeed/indeed-terms-of-service/provision/CA-P-028619/ (3P summary of ToS) |
| Glassdoor | Terms of Use has an automated scraping/data mining prohibition (3P summary). Direct page fetch failed | conductatlas.com/platform/glassdoor/glassdoor-terms-of-use/provision/CA-P-027567/ |
| ZipRecruiter | Terms bar crawling/scraping and use of content to train AI models | conductatlas.com/platform/ziprecruiter/ziprecruiter-terms-of-use/provision/CA-P-039718/ |
| Handshake | NOT RESEARCHED / UNVERIFIED. Login-gated student platform; assume no scraping. | none |

Mitigation: use only the employer's own ATS listing or an official keyed API. Do not log in with the user's accounts for automated collection. Using in-session MCP connectors (Indeed, ZipRecruiter) is a user-driven, separate path and not part of ATLAS bulk discovery.

## 5. Which sources expose reliable job-level posting dates

Reliable original or publish date (use for "posted at" filtering):
- USAJOBS `PublicationStartDate`
- Teamtailor RSS `pubDate`
- RemoteOK `date`/`epoch`
- Remotive `publication_date` (24h delayed)
- Workable public endpoint `published_on` (date only)
- Personio `createdAt` (from sample)
- HN comment `time`

Present but semantics are "last updated or republished" (do NOT treat as first-seen):
- Greenhouse `updated_at` (list); `first_published` only on detail
- Ashby `publishedAt` ("last published")
- Himalayas `pubDate` (explicitly last updated)
- Comeet `time_updated`
- Recruitee XML `<updated>`; `<posted>` is "added to feed"
- SmartRecruiters `releasedDate` (undefined)

No usable date: Workday list (relative string; detail `startDate` available), Rippling, Pinpoint (per 3P), Comeet publish date, BambooHR/Breezy (unconfirmed).

Recommendation: store `first_seen_at` locally for every job and use source dates only as a hint, because most ATS dates are update-flavored.

## 6. Verdict summary

- Tier 1 (build first, documented and keyless): Greenhouse, Lever, Ashby, Teamtailor RSS, Personio XML, Recruitee, SmartRecruiters, Workable public endpoint, USAJOBS (free key), RemoteOK, Remotive, WWR RSS, HN Firebase.
- Tier 2 (grey, undocumented but public careers-page endpoints, low request volume, handle breakage): Workday CXS, BambooHR, Breezy, Pinpoint, Rippling.
- Tier 3 (needs keys or partner access): Adzuna, Jooble, Reed, Comeet (token), Himalayas key.
- Skip: JazzHR, iCIMS, SuccessFactors, LinkedIn, Indeed, Glassdoor, Handshake, ZipRecruiter, Civil Service Jobs.

## 7. Items I could not verify (explicit)

- Lever `createdAt` semantics; Lever GET rate limits.
- Greenhouse pagination behavior and whether list returns `first_published`.
- SmartRecruiters public list auth, max `limit`, `releasedDate` meaning.
- Recruitee JSON offer fields and auth; Careers Site API auth page failed to load.
- Workable widget URL `apply.workable.com/api/v1/widget/accounts/{slug}`.
- Adzuna rate limits, `created`, page size, ToS; Jooble endpoint/limits; Arbeitnow pagination/fields; Reed `date` field and limits.
- Oracle ORC anonymous endpoint and fields; SuccessFactors public JSON.
- Workday ToS stance (no official statement found; 3P only).
- BambooHR, Breezy, Pinpoint, Rippling endpoints (3P only).
- LinkedIn/Glassdoor clause text (fetch blocked), Handshake policy, Civil Service Jobs terms, YC Work at a Startup ToS.
- WWR RSS date element; Job Bank CSV column names; HN Algolia endpoints; any specific GitHub job-list repo.

## 8. Citations (URLs)

Official: https://docs.greenhouse.io/job-board.html ; https://github.com/lever/postings-api ; https://developers.ashbyhq.com/docs/public-job-posting-api ; https://developers.smartrecruiters.com/docs/endpoints ; https://developers.smartrecruiters.com/docs/posting-api ; https://developers.smartrecruiters.com/docs/rate-limiting ; https://workable.readme.io/reference/jobs ; https://workable.readme.io/reference/jobs-1 ; https://docs.recruitee.com/reference/offers ; https://docs.recruitee.com/docs/feed ; https://developer.personio.de/docs/retrieving-open-job-positions ; https://support.teamtailor.com/en/articles/11171756-rss-feed-how-to-guide ; https://developers.comeet.com/reference/company_uidpositions ; https://developer.breezy.hr/llms.txt ; https://developer.usajobs.gov/api-reference/get-api-search ; https://developer.usajobs.gov/guides/authentication ; https://developer.usajobs.gov/guides/rate-limiting ; https://developer.adzuna.com/overview ; https://jooble.org/api/about ; https://github.com/remotive-com/remote-jobs-api ; https://remotive.com/remote-jobs/api ; https://remoteok.com/api ; https://weworkremotely.com/remote-job-rss-feed ; https://himalayas.app/api ; https://www.arbeitnow.com/blog/job-board-api ; https://www.reed.co.uk/developers/jobseeker ; https://open.canada.ca/data/en/dataset/ea639e28-c0fc-48bf-b5dd-b8899bd43072 ; https://github.com/HackerNews/API ; https://docs.oracle.com/en/cloud/saas/human-resources/farws/op-recruitingcejobrequisitions-get.html ; https://www.workatastartup.com/robots.txt

Third-party (weak): https://cavuno.com/blog/ats-platforms-public-job-posting-apis.md ; https://dev.to/udaninn/workday-job-boards-have-a-json-api-too-its-just-better-hidden-23fl ; https://conductatlas.com/platform/indeed/indeed-terms-of-service/provision/CA-P-028619/prohibition-on-scraping-automated-access-and-bot-activity/ ; https://conductatlas.com/platform/ziprecruiter/ziprecruiter-terms-of-use/provision/CA-P-039718/prohibition-on-scraping-and-ai-training/ ; https://conductatlas.com/platform/glassdoor/glassdoor-terms-of-use/provision/CA-P-027567/prohibition-on-automated-scraping-or-data-mining/
