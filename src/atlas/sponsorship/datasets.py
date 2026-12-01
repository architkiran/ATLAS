"""Official employer-level sponsorship datasets. Links are resolved from the publication page on every refresh because
file names change per release. Matching is exact on normalized employer name and is labelled as a name match: a parent
or similarly named entity is never assumed to be the hiring entity."""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, timezone

import httpx

from atlas.db.store import Store
from atlas.pipeline.normalize import norm_company

H = {"User-Agent": "ATLAS-personal-research/0.1 (private, non-commercial)"}
UK_PAGE = "https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers"
USCIS_PAGE = "https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub/h-1b-employer-data-hub-files"


def _fy(now: datetime) -> int:  # US federal fiscal year starts Oct 1
    return now.year + (1 if now.month >= 10 else 0)


def parse_uk(text: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in csv.DictReader(io.StringIO(text)):
        if (r.get("Route") or "").strip() != "Skilled Worker":
            continue
        name = (r.get("Organisation Name") or "").strip()
        key = norm_company(re.split(r"\bT/A\b", name, flags=re.I)[0])
        if not key:
            continue
        e = out.setdefault(key, {"name": name, "towns": set(), "ratings": set()})
        e["towns"].add((r.get("Town/City") or "").strip().title())
        e["ratings"].add((r.get("Type & Rating") or "").strip())
    return out


def parse_uscis(text: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    rdr = csv.DictReader(io.StringIO(text))
    cols = {c.lower().strip(): c for c in rdr.fieldnames or []}
    emp = cols.get("employer") or cols.get("employer (petitioner) name")
    ia = next((cols[c] for c in cols if c.startswith("initial approval")), None)
    ca = next((cols[c] for c in cols if c.startswith("continuing approval")), None)
    fy = next((cols[c] for c in cols if "fiscal year" in c), None)
    if not emp or not ia:
        raise ValueError(f"unexpected USCIS columns: {rdr.fieldnames}")
    num = lambda v: int(re.sub(r"[^0-9]", "", v or "0") or 0)  # noqa: E731
    for r in rdr:
        key = norm_company(r[emp])
        if not key:
            continue
        e = out.setdefault(key, {"name": r[emp].strip(), "initial_approvals": 0, "continuing_approvals": 0, "fiscal_year": None})
        e["initial_approvals"] += num(r[ia]); e["continuing_approvals"] += num(r.get(ca, "0") if ca else "0")
        if fy and r.get(fy):
            e["fiscal_year"] = num(r[fy])
    return out


def _save(store: Store, country: str, dataset: str, rows: dict[str, dict], version: str) -> int:
    now = datetime.now(timezone.utc).isoformat()
    store.x("delete from sponsor_register where country=? and dataset=?", (country, dataset))
    store.db.executemany("insert into sponsor_register values (?,?,?,?,?,?,?)",
                         [(country, dataset, k, v["name"], json.dumps({x: (sorted(y) if isinstance(y, set) else y) for x, y in v.items() if x != "name"}),
                           version, now) for k, v in rows.items()])
    store.commit()
    return len(rows)


def refresh(store: Store, client: httpx.Client, log: dict, max_age_days: int = 6) -> None:
    def age(dataset: str) -> float:
        r = store.q("select max(retrieved_at) t from sponsor_register where dataset=?", (dataset,))
        return 1e9 if not r or not r[0]["t"] else (datetime.now(timezone.utc) - datetime.fromisoformat(r[0]["t"])).days
    res = {}
    if age("uk_sponsor_register") >= max_age_days:
        try:
            page = client.get(UK_PAGE).text
            url = re.search(r'href="(https://assets\.publishing\.service\.gov\.uk/[^"]+\.csv)"', page).group(1)
            res["uk"] = _save(store, "GB", "uk_sponsor_register", parse_uk(client.get(url, timeout=120).text), url.rsplit("/", 1)[-1])
        except Exception as e:  # noqa: BLE001
            res["uk_error"] = repr(e)[:200]
    if age("us_h1b_recent") >= max_age_days * 4:
        try:
            page = client.get(USCIS_PAGE).text
            links = {int(y): l for l, y in re.findall(r'href="([^"]*h1b_datahubexport-(\d{4})\.csv)"', page)}
            fy_now = _fy(datetime.now(timezone.utc))
            merged: dict[str, dict[str, dict]] = {"us_h1b_recent": {}, "us_h1b_historical": {}}
            for y in sorted(links, reverse=True)[:3]:
                url = links[y] if links[y].startswith("http") else "https://www.uscis.gov" + links[y]
                ds = "us_h1b_recent" if y >= fy_now - 3 else "us_h1b_historical"
                for key, v in parse_uscis(client.get(url, timeout=180).text).items():
                    if v["initial_approvals"] + v["continuing_approvals"] == 0:
                        continue
                    e = merged[ds].setdefault(key, {"name": v["name"], "initial_approvals": 0, "continuing_approvals": 0, "fiscal_years": []})
                    e["initial_approvals"] += v["initial_approvals"]; e["continuing_approvals"] += v["continuing_approvals"]
                    e["fiscal_years"].append(v["fiscal_year"] or y)
                res[f"us_fy{y}"] = "parsed"
            for ds, rows in merged.items():
                if rows:
                    res[ds] = _save(store, "US", ds, rows, ",".join(f"FY{y}" for y in sorted(links, reverse=True)[:3]))
        except Exception as e:  # noqa: BLE001
            res["us_error"] = repr(e)[:200]
    log["sponsor_datasets"] = res
