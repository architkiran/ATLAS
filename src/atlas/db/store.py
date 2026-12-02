"""SQLite store used until a Supabase project is authorized. Mirrors database/migrations/0001_init.sql semantics.
All timestamps are ISO-8601 UTC strings."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
create table if not exists sources (
  id text primary key, platform text not null, slug text not null, company_name text, state text not null default 'discovered',
  discovery_method text not null, discovered_from text, priority real not null default 0.5, consecutive_failures int not null default 0,
  last_attempt_at text, last_success_at text, next_run_at text, last_error text,
  jobs_seen int not null default 0, relevant_jobs int not null default 0, created_at text not null);
create index if not exists sources_due on sources(state, next_run_at);
create table if not exists frontier (
  id integer primary key, platform text not null, slug text not null, company_name text, origin text not null,
  relevance real not null default 0.5, status text not null default 'queued', discovered_at text not null, validated_at text, result text,
  unique(platform, slug));
create table if not exists source_runs (id integer primary key, source_id text not null, pipeline_run_id int, started_at text not null,
  finished_at text, ok int, error_class text, jobs_fetched int, jobs_relevant int, jobs_new int, duration_ms int);
create table if not exists pipeline_runs (id integer primary key, kind text not null, scheduled_for text, started_at text not null,
  finished_at text, status text not null default 'running', stats text not null default '{}');
create table if not exists jobs (
  id text primary key, fingerprint text not null, company_key text not null, company_name text not null, title text not null,
  family text, tier int, seniority text, countries text not null default '[]', location text, arrangement text, employment_type text,
  description text, required_years real, preferred_years real, masters_sub int default 0,
  canonical_url text not null, apply_url text not null, requisition_id text,
  original_published_at text, freshness_class text, freshness_reason text, earliest_possible_at text, latest_possible_at text,
  in_verified_24h int default 0, in_unverified_new int default 0, reposted int default 0,
  first_observed_at text not null, last_observed_at text not null, status text not null default 'open',
  sponsorship_class text not null default 'D', sponsorship_signal text, sponsorship_excerpt text,
  experience_evidence text, needs_review int default 0, review_reasons text default '[]', eligible int default 0, gate_reasons text default '[]',
  match_score real, rank_score real, priority text, score_breakdown text, matched_skills text, missing_skills text,
  updated_at text not null);
create index if not exists jobs_fp on jobs(fingerprint);
create index if not exists jobs_rank on jobs(eligible, rank_score);
create table if not exists observations (
  source_id text not null, external_id text not null, job_id text not null, source_url text, raw_dates text not null default '[]',
  first_seen_at text not null, last_seen_at text not null, active int not null default 1, primary key(source_id, external_id));
create table if not exists sponsor_register (
  country text not null, dataset text not null, employer_norm text not null, employer_name text not null, detail text,
  dataset_version text, retrieved_at text not null, primary key(country, dataset, employer_norm));
create table if not exists applications (job_id text primary key, stage text not null, notes text, updated_at text not null);
"""


class Store:
    def __init__(self, path: str | Path = "data/atlas.db"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path))
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        cols = {r[1] for r in self.db.execute("pragma table_info(jobs)")}
        for col, typ in (("reposted", "int default 0"), ("deadline", "text"), ("deadline_evidence", "text"), ("salary_min", "real"),
                         ("salary_max", "real"), ("salary_currency", "text")):
            if col not in cols:   # forward migration for existing state files
                self.db.execute(f"alter table jobs add column {col} {typ}")

    def q(self, sql: str, args: tuple | dict = ()):
        return self.db.execute(sql, args).fetchall()

    def x(self, sql: str, args: tuple | dict = ()):
        return self.db.execute(sql, args)

    def commit(self):
        self.db.commit()

    @staticmethod
    def j(v) -> str:
        return json.dumps(v, default=str)
