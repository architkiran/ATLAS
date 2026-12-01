-- ATLAS core schema (PostgreSQL / Supabase). Claims are stored apart from evidence.
create extension if not exists pgcrypto;

create table companies (
  id uuid primary key default gen_random_uuid(),
  canonical_name text not null,
  domain text, industry text, hq_country text,
  created_at timestamptz not null default now()
);
create unique index companies_name_uq on companies (lower(canonical_name));
create table company_aliases (
  company_id uuid not null references companies(id) on delete cascade,
  alias text not null, primary key (company_id, alias)
);
create table company_entities (  -- legal entities per country; parent evidence never auto-applies
  id uuid primary key default gen_random_uuid(),
  company_id uuid not null references companies(id) on delete cascade,
  legal_name text not null, country text not null, parent_entity_id uuid references company_entities(id)
);

create type source_state as enum ('discovered','pending_validation','approved','active','degraded','temporarily_unavailable',
  'authentication_required','manual_import_supported','restricted','disabled','retired');
create table source_registry (
  id text primary key,                         -- e.g. greenhouse:stripe
  platform text not null, slug text, name text, careers_url text, endpoint text,
  company_id uuid references companies(id),
  countries text[] not null default '{}', state source_state not null default 'discovered',
  discovery_method text not null, discovered_from text, permission_note text,
  priority real not null default 0.5, consecutive_failures int not null default 0,
  last_attempt_at timestamptz, last_success_at timestamptz, next_run_at timestamptz,
  jobs_seen int not null default 0, relevant_unique_jobs int not null default 0, created_at timestamptz not null default now()
);
create index source_registry_due on source_registry (state, next_run_at);
create table source_discovery_frontier (
  id bigserial primary key, candidate_platform text, candidate_slug text, candidate_url text,
  origin text not null, relevance real not null default 0.5, est_cost real not null default 1,
  policy_status text not null default 'unchecked', status text not null default 'queued',
  discovered_at timestamptz not null default now(), validated_at timestamptz, result text,
  unique (candidate_platform, candidate_slug)
);
create table source_runs (
  id bigserial primary key, source_id text not null references source_registry(id), started_at timestamptz not null,
  finished_at timestamptz, ok boolean, error_class text, jobs_fetched int, jobs_new int, duration_ms int
);
create table pipeline_runs (
  id bigserial primary key, kind text not null, scheduled_for timestamptz, started_at timestamptz not null default now(),
  finished_at timestamptz, status text not null default 'running', stats jsonb not null default '{}'
);

create table job_postings (   -- one canonical vacancy
  id uuid primary key default gen_random_uuid(),
  company_id uuid references companies(id), company_name text not null,
  title text not null, normalized_title text, family text, seniority text,
  country text, city text, locations jsonb not null default '[]', arrangement text, employment_type text,
  description_text text, required_years numeric, preferred_years numeric, masters_substitution boolean default false,
  salary_min numeric, salary_max numeric, salary_currency text,
  canonical_url text not null, apply_url text not null, requisition_id text,
  original_published_at timestamptz, freshness_class text not null default 'unknown',
  earliest_possible_at timestamptz, latest_possible_at timestamptz,
  first_observed_at timestamptz not null, last_observed_at timestamptz not null,
  deadline timestamptz, status text not null default 'open',
  sponsorship_class char(1) not null default 'D' check (sponsorship_class in ('A','B','C','D','E')),
  verification_state text not null default 'unverified', needs_review boolean not null default false,
  match_score real, rank_score real, priority text, duplicate_cluster_id uuid,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create index jp_country_date on job_postings (country, original_published_at desc);
create index jp_fresh on job_postings (freshness_class, original_published_at desc);
create index jp_rank on job_postings (rank_score desc nulls last) where status = 'open';
create index jp_review on job_postings (needs_review) where needs_review;
create table job_observations (  -- one row per (source, external id); provenance for every claim
  id bigserial primary key, job_id uuid references job_postings(id) on delete cascade,
  source_id text not null references source_registry(id), external_id text not null,
  source_url text, raw_dates jsonb not null default '[]', content_hash text,
  first_seen_at timestamptz not null, last_seen_at timestamptz not null, active boolean not null default true,
  unique (source_id, external_id)
);
create table job_status_history (id bigserial primary key, job_id uuid not null references job_postings(id) on delete cascade,
  status text not null, at timestamptz not null default now(), note text);

create table evidence_records (
  id uuid primary key default gen_random_uuid(), category text not null, url text, authority text, excerpt text,
  content_hash text, legal_entity_id uuid references company_entities(id), country text, route text,
  retrieved_at timestamptz not null, published_at timestamptz, review_by timestamptz,
  confidence real, verification_state text not null default 'unverified'
);
create table verified_claims (
  id uuid primary key default gen_random_uuid(), entity_type text not null, entity_id text not null,
  claim_type text not null, claim_value jsonb not null, evidence_ids uuid[] not null default '{}',
  extraction_method text not null, confidence real, verification_state text not null default 'unverified',
  contradicts uuid[] not null default '{}', created_at timestamptz not null default now(), last_verified_at timestamptz
);
create index claims_entity on verified_claims (entity_type, entity_id, claim_type);
create table sponsorship_evidence (
  id bigserial primary key, company_entity_id uuid references company_entities(id), country text not null,
  dataset text not null, dataset_version text, fiscal_year int, filings int, occupation text, wage_level text,
  evidence_id uuid references evidence_records(id)
);
create table immigration_rule_versions (
  id bigserial primary key, country text not null, rule_key text not null, summary text not null,
  source_url text not null, effective_from date, last_verified date not null, review_by date not null, status text not null
);

-- single-user private data; RLS on everything personal
create table candidate_profiles (user_id uuid primary key, profile jsonb not null, updated_at timestamptz not null default now());
create table applications (
  id uuid primary key default gen_random_uuid(), user_id uuid not null, job_id uuid references job_postings(id),
  stage text not null default 'saved', notes text, applied_at timestamptz, follow_up_at timestamptz,
  created_at timestamptz not null default now()
);
create table application_events (id bigserial primary key, application_id uuid not null references applications(id) on delete cascade,
  kind text not null, at timestamptz not null default now(), detail text);
create table resource_usage (day date not null, resource text not null, used numeric not null, cap numeric, primary key (day, resource));
create table audit_events (id bigserial primary key, at timestamptz not null default now(), actor text, action text, detail jsonb);

alter table candidate_profiles enable row level security;
alter table applications enable row level security;
alter table application_events enable row level security;
create policy own_profile on candidate_profiles using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy own_apps on applications using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy own_events on application_events using (exists (select 1 from applications a where a.id = application_id and a.user_id = auth.uid()));
