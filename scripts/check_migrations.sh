#!/usr/bin/env bash
# Applies migrations to a throwaway Postgres; stubs Supabase's auth.uid() so RLS policies compile.
set -euo pipefail
: "${DATABASE_URL:?}"
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -c "create schema if not exists auth; create or replace function auth.uid() returns uuid language sql as 'select null::uuid';"
for f in database/migrations/*.sql; do echo "applying $f"; psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f "$f" >/dev/null; done
psql "$DATABASE_URL" -c "\dt" | tail -3
