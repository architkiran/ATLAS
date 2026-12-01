"""LIVE smoke test, meant for GitHub Actions (open internet). Fetches real public tenants per adapter,
prints a markdown report incl. raw date samples so field semantics can be verified, writes JSON."""
import asyncio
import json
import sys

import httpx

from atlas.adapters.base import AdapterError
from atlas.adapters.registry import ADAPTERS

TENANTS = {
 "greenhouse": ["stripe", "airbnb", "databricks", "robinhood", "coinbase", "datadog", "figma"],
 "lever": ["palantir", "spotify", "plaid", "kraken"],
 "ashby": ["ramp", "notion", "linear", "openai", "ashby"],
 "smartrecruiters": ["Visa", "BoschGroup", "Ubisoft2"],
 "workable": ["workable", "huggingface"],
 "recruitee": ["recruitee", "bunq"],
}

async def main():
    results, lines = [], ["| platform | tenant | status | jobs | sample dates (name=value, semantics) |", "|---|---|---|---|---|"]
    async with httpx.AsyncClient(follow_redirects=True) as c:
        for plat, slugs in TENANTS.items():
            for slug in slugs:
                try:
                    jobs = await ADAPTERS[plat](c).fetch(slug)
                    sample = "; ".join(f"{d.name}={d.value.isoformat()} ({d.semantics.value})" for d in (jobs[0].dates if jobs else []))
                    results.append({"platform": plat, "tenant": slug, "ok": True, "jobs": len(jobs), "sample": sample, "title": jobs[0].title if jobs else None})
                    lines.append(f"| {plat} | {slug} | ok | {len(jobs)} | {sample or '-'} |")
                except AdapterError as e:
                    results.append({"platform": plat, "tenant": slug, "ok": False, "error": e.klass.value})
                    lines.append(f"| {plat} | {slug} | {e.klass.value} | 0 | |")
                except Exception as e:  # noqa
                    results.append({"platform": plat, "tenant": slug, "ok": False, "error": repr(e)[:120]})
                    lines.append(f"| {plat} | {slug} | EXC {repr(e)[:60]} | 0 | |")
                await asyncio.sleep(0.5)
    open("live_smoke.json", "w").write(json.dumps(results, indent=1))
    print("\n".join(lines))
    if not any(r["ok"] and r["jobs"] for r in results):
        sys.exit(1)

asyncio.run(main())
