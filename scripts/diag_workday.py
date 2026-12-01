import httpx, json
for slug in ["micron|wd1|External", "gehc|wd5|GEHC_ExternalSite", "blackstone|wd1|bx_external_site"]:
    t, wd, site = slug.split("|")
    url = f"https://{t}.{wd}.myworkdayjobs.com/wday/cxs/{t}/{site}/jobs"
    for hdr in [{"User-Agent": "ATLAS-personal-research/0.1"}, {"User-Agent": "ATLAS-personal-research/0.1", "Accept": "application/json", "Content-Type": "application/json"}]:
        for limit in (1, 20):
            try:
                r = httpx.post(url, json={"appliedFacets": {}, "limit": limit, "offset": 0, "searchText": ""}, headers=hdr, timeout=20)
                print(slug, limit, sorted(hdr), r.status_code, r.headers.get("content-type"), r.text[:160].replace("\n", " "))
            except Exception as e:
                print(slug, limit, "EXC", repr(e)[:120])
