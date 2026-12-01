# ATLAS

A private career-intelligence system for international graduates. It discovers early-career data and analytics roles
across the US, Canada, the UK and Australia, verifies posting times and sponsorship evidence, ranks roles against a
private candidate profile, and shows how every claim is known.

It runs on a $0 budget: GitHub Actions does the work on a schedule, state lives on the repo's `data` branch, and the web
app reads the latest export. No paid APIs, no LLMs required.

## How it works

1. **Discovery** reads public GitHub job lists and links inside vacancies, maps each URL to an ATS tenant
   (`src/atlas/discovery/detect.py`) and queues it in a frontier. Nothing is hand-picked.
2. **Validation** probes each candidate's own public endpoint. Only a real successful probe activates a source.
3. **Acquisition** fetches active sources through typed adapters (Greenhouse, Lever, Ashby, SmartRecruiters, Workable,
   Recruitee, Workday) with adaptive cadence, backoff and per-platform rate limits.
4. **Processing** classifies the job family, extracts experience requirements, assesses posting-time evidence, detects
   sponsorship language, matches official sponsor registers, deduplicates and ranks.
5. **Export** writes JSON for the web app. Every number shown is measured.

## Run locally

```bash
pip install -e ".[dev]"
cp config/profile.example.yaml config/profile.yaml   # edit: this file is gitignored
pytest
python -m atlas.pipeline.run --minutes 10             # needs normal internet access
cd apps/web && npm ci && VITE_DATA_URL=./data/ npm run dev   # after copying an export into apps/web/public/data
```

## Status

See `PROGRESS.md` for what works, what doesn't, and measured results. See `docs/sources/CAPABILITY_MATRIX.md` for
per-source evidence.
