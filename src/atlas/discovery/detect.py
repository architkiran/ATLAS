"""Platform detection: URL -> (platform, tenant key). Used on any URL we encounter (open lists, job descriptions,
employer sites, user submissions). Pure function, no network."""
from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse


@dataclass(frozen=True)
class Tenant:
    platform: str
    slug: str          # adapter key; for workday: "tenant|wdN|site"

    @property
    def source_id(self) -> str:
        return f"{self.platform}:{self.slug}"


_BAD = {"", "embed", "jobs", "job", "api", "v1", "careers", "en-us", "en", "search", "apply", "o", "j"}
_SLUG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,80}$")


def _ok(s: str) -> bool:
    return bool(s) and s.lower() not in _BAD and bool(_SLUG.match(s))


def detect(url: str) -> Tenant | None:
    try:
        u = urlparse(url.strip())
    except ValueError:
        return None
    host = (u.hostname or "").lower()
    parts = [p for p in u.path.split("/") if p]
    q = parse_qs(u.query)
    if host.endswith("greenhouse.io"):
        if "for" in q and _ok(q["for"][0]):
            return Tenant("greenhouse", q["for"][0].lower())
        if parts and parts[0] == "embed" and len(parts) > 1:
            return None
        if parts and _ok(parts[0]):
            return Tenant("greenhouse", parts[0].lower())
    elif host == "jobs.lever.co" or host == "jobs.eu.lever.co":
        if parts and _ok(parts[0]):
            return Tenant("lever", parts[0].lower())
    elif host == "jobs.ashbyhq.com":
        if parts and _ok(parts[0]):
            return Tenant("ashby", parts[0])
    elif host in ("jobs.smartrecruiters.com", "careers.smartrecruiters.com"):
        if parts and _ok(parts[0]):
            return Tenant("smartrecruiters", parts[0])
    elif host == "apply.workable.com":
        if parts and _ok(parts[0]):
            return Tenant("workable", parts[0].lower())
    elif host.endswith(".recruitee.com"):
        sub = host.split(".")[0]
        if _ok(sub) and sub != "www":
            return Tenant("recruitee", sub)
    elif host.endswith(".teamtailor.com") or ".jobs.personio." in host:
        from atlas.discovery.detect_more import detect_more
        return detect_more(url)
    elif host.endswith(".myworkdayjobs.com"):
        m = re.match(r"^([a-z0-9-]+)\.(wd\d+)\.myworkdayjobs\.com$", host)
        if m:
            p = [x for x in parts if not re.fullmatch(r"[a-z]{2}-[A-Za-z]{2}", x)]  # drop locale segment
            if p and _ok(p[0]) and p[0].lower() not in ("job", "details"):
                return Tenant("workday", f"{m.group(1)}|{m.group(2)}|{p[0]}")
    # SuccessFactors Career Site Builder (jobs2web): job pages look like /job/<title-slug>/<numeric id>/ on the employer's own host.
    # This is a candidate only; validation confirms it by probing the host's RSS feed.
    if host and re.search(r"/job/[^/]+/\d{6,}/?$", u.path) and not re.search(r"(lever|greenhouse|ashby|workable|smartrecruiters|myworkday)", host):
        return Tenant("successfactors", host)
    return None
