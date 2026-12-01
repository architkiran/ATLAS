import re

import httpx

H = {"User-Agent": "ATLAS-personal-research/0.1 (private, non-commercial)"}
pages = {
 "uk": "https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers",
 "uscis": "https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub/h-1b-employer-data-hub-files",
 "uscis2": "https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub",
 "dol": "https://www.dol.gov/agencies/eta/foreign-labor/performance",
 "lmia": "https://open.canada.ca/data/en/dataset/90fed587-1364-4f33-a9ee-208181dc0b97",
}
with httpx.Client(headers=H, follow_redirects=True, timeout=30) as c:
    for k, u in pages.items():
        try:
            r = c.get(u); links = sorted(set(re.findall(r'href="([^"]+\.(?:csv|xlsx|xls|zip))"', r.text, re.I)))
            print(f"== {k} {r.status_code} {len(r.text)}B links={len(links)}"); [print("  ", l) for l in links[:14]]
        except Exception as e:
            print(f"== {k} EXC {e!r}"[:200])
    r = c.get(pages["uk"]); m = re.search(r'href="(https://assets\.publishing\.service\.gov\.uk/[^"]+\.csv)"', r.text)
    if m:
        with c.stream("GET", m.group(1)) as s:
            head = b""
            for chunk in s.iter_bytes():
                head += chunk
                if len(head) > 1500: break
        print("UK CSV head:", head[:600].decode("utf-8", "replace"))
