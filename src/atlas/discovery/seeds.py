"""Discovery seeds. Each seed yields (url, company_name|None, origin). Open lists are used ONLY to learn which employers use
which ATS tenant; their curated content (titles, sponsorship labels) is not stored or republished. See docs/adr/0002."""
from __future__ import annotations

import re

import httpx

GITHUB_SEEDS = [
    ("https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/dev/.github/scripts/listings.json", "json_listings"),
    ("https://raw.githubusercontent.com/SimplifyJobs/Summer2026-Internships/dev/.github/scripts/listings.json", "json_listings"),
    ("https://raw.githubusercontent.com/speedyapply/2026-SWE-College-Jobs/main/NEW_GRAD_USA.md", "markdown"),
    ("https://raw.githubusercontent.com/speedyapply/2026-AI-College-Jobs/main/NEW_GRAD_USA.md", "markdown"),
]
URL_RX = re.compile(r"https?://[^\s\"'<>)\]]+")


async def github_seed_urls(client: httpx.AsyncClient):
    for url, kind in GITHUB_SEEDS:
        try:
            r = await client.get(url, timeout=60)
            if r.status_code != 200:
                yield None, None, f"seed_failed:{url}:{r.status_code}"
                continue
        except httpx.HTTPError as e:
            yield None, None, f"seed_failed:{url}:{type(e).__name__}"
            continue
        origin = "github:" + url.split("githubusercontent.com/")[1].split("/")[0] + "/" + url.split("/")[4]
        if kind == "json_listings":
            for j in r.json():
                yield j.get("url", ""), j.get("company_name"), origin
        else:
            for u in URL_RX.findall(r.text):
                yield u, None, origin


def urls_in_text(text: str) -> list[str]:
    return URL_RX.findall(text or "")


async def issue_seed_urls(client: httpx.AsyncClient, repo: str, token: str):
    """User-submitted sources: open issues labelled `source-request` on the repo. Only issues opened by the repo OWNER are
    used, so strangers cannot inject sources into a public repo. Yields (url, None, origin)."""
    r = await client.get(f"https://api.github.com/repos/{repo}/issues", params={"labels": "source-request", "state": "open", "per_page": 50},
                         headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}, timeout=30)
    if r.status_code != 200:
        yield None, None, f"seed_failed:issues:{r.status_code}"
        return
    for issue in r.json():
        if issue.get("author_association") != "OWNER" or "pull_request" in issue:
            continue
        for u in URL_RX.findall(f"{issue.get('title', '')} {issue.get('body') or ''}"):
            yield u, None, f"user_submitted:issue#{issue['number']}"
