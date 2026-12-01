# ADR 0003: Workday career-site JSON

Status: accepted with restrictions (2026-12-01)

Workday has no documented public job API. Every Workday career page loads its listings from a public JSON endpoint
(`/wday/cxs/{tenant}/{site}/jobs`) without authentication. ATLAS uses it as "permitted employer career page" retrieval,
classified GREY, under these limits: server-side search for target terms only, 20 per page, max 5 pages per term,
0.4 s delay, detail calls only for titles passing the relevance pre-filter, capped per run, descriptive User-Agent, no
evasion of any kind. If a tenant blocks or errors, it degrades and backs off. `postedOn` is a relative string, so Workday
jobs can never enter the verified 24h feed; they appear in the unverified feed with a bounded interval.
