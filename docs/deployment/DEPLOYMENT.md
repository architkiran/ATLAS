# Deployment

## Pipeline (live)
`.github/workflows/pipeline.yml` runs 5 times a day. State: `data` branch. No setup needed beyond the optional
`ATLAS_PROFILE_YAML` secret (contents of your private profile.yaml). Without it, the example profile is used.

## Web app (needs an owner decision)
The app is static and reads data from the public `data` branch, so it updates without rebuilding.

| Option | Cost | Private? | Setup by owner |
|---|---|---|---|
| GitHub Pages (`web.yml`) | $0 | No: public URL | Settings → Pages → Source: GitHub Actions, then run `web` |
| Cloudflare Pages + Cloudflare Access | $0 (free plan) | Yes, email login | Create Cloudflare account, connect repo, build `apps/web`, add an Access policy for your email |
| Local | $0 | Yes | `cd apps/web && npm run dev` |

Job data is already public on the `data` branch, but the tracker and profile are not exposed in any option.
