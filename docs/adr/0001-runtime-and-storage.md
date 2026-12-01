# ADR 0001: Runtime and storage

Status: accepted (2026-12-01)

Context: $0 recurring budget; laptop may be off; the development sandbox cannot reach job sources; no Supabase project
has been authorized yet.

Decision: Python pipeline runs on GitHub Actions on a schedule (repo is public, so standard-runner minutes are free). State
lives in a SQLite file on an orphan `data` branch, restored at the start of each run and force-pushed at the end (history
not kept, so the branch stays small). The store layout mirrors `database/migrations/0001_init.sql`; moving to Supabase
Postgres is a storage swap, not a redesign, and happens once the user authorizes a Supabase project.

Consequences: no always-on backend; the web app reads a static JSON export. Public repo means the `data` branch is
public: it holds only public job/source data and measured metrics. The candidate profile is supplied via the
`ATLAS_PROFILE_YAML` secret and never committed. Resumes and the application tracker must never be committed.
