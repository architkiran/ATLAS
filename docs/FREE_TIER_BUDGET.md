# $0 budget

| Resource | Plan | Limit that matters | How ATLAS stays inside it |
|---|---|---|---|
| GitHub Actions | public repo, standard runners | free minutes for public repos; 25 min job timeout set | 5 runs/day, 15 min wall-clock budget per run |
| GitHub repo storage | `data` branch | force-pushed single commit, so no history growth | relevant jobs only; descriptions capped at 20k chars |
| Job sources | public endpoints | per-source rate limits | adaptive cadence, Workday paced lane, request budgets |
| Web hosting | not deployed yet | see DEPLOYMENT.md | static files only |

No paid service, API key or billing account is used. If GitHub changes public-repo minute policy, reduce cadence in
`.github/workflows/pipeline.yml`. The pipeline records every run's duration in `pipeline_runs`.
