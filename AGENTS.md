# ATLAS: notes for coding agents

- Spec: ATLAS_MASTER_PROMPT.md (local only, gitignored). Progress: PROGRESS.md. Decisions: docs/adr/.
- Never mark a source operational without a real successful run. Never add mock data to the UI.
- The repo is public: never commit config/profile.yaml, resumes, or personal data.
- Tests: `pytest -q`; lint: `ruff check src tests scripts`; web: `cd apps/web && npm run build`.
- The dev sandbox has no access to job sources. Verify live behaviour with the `diag` and `live-smoke` workflows.
