"""Probe SAP SuccessFactors Career Site Builder hosts (jobs2web) for a public job RSS feed. Hosts came from job-alert emails."""
import re

import httpx

H = {"User-Agent": "ATLAS-personal-research/0.1 (private, non-commercial)"}
HOSTS = ["jobs-ats.nationalgrid.com", "careers.keyence.com", "jobs.indoramaventures.com", "careers.paramount.com"]
PATHS = ["/services/rss/job/?locale=en_US&keywords=analyst", "/services/rss/job/?locale=en_US", "/sitemap.xml", "/robots.txt"]
with httpx.Client(headers=H, follow_redirects=True, timeout=25) as c:
    for h in HOSTS:
        for p in PATHS:
            try:
                r = c.get(f"https://{h}{p}")
                body = r.text
                items = len(re.findall(r"<item>", body)); locs = len(re.findall(r"<loc>", body))
                print(f"{h}{p} -> {r.status_code} {r.headers.get('content-type','')[:30]} items={items} locs={locs} | {body[:160].replace(chr(10),' ')}")
                if items:
                    m = re.search(r"<item>.*?</item>", body, re.S); print("   SAMPLE:", m.group(0)[:700].replace("\n", " "))
            except Exception as e:
                print(f"{h}{p} -> EXC {e!r}"[:160])
