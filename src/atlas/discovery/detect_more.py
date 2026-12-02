"""Detection for feed-based ATS tenants (Teamtailor, Personio). Pure function, no network. Merge into detect() later."""
from __future__ import annotations

import re
from urllib.parse import urlparse

from atlas.discovery.detect import Tenant, _ok

_TT_RESERVED = {"www", "app", "api", "career", "careers", "support", "status", "docs", "partners", "blog"}
_TT_REGIONS = {"na", "eu"}  # UNVERIFIED: regional career-site hosts such as acme.na.teamtailor.com


def detect_more(url: str) -> Tenant | None:
    try:
        host = (urlparse((url or "").strip()).hostname or "").lower().rstrip(".")
    except ValueError:
        return None
    m = re.fullmatch(r"([a-z0-9-]+)(?:\.([a-z]{2}))?\.teamtailor\.com", host)
    if m:
        sub, region = m.group(1), m.group(2)
        if sub in _TT_RESERVED or not _ok(sub) or (region and region not in _TT_REGIONS):
            return None
        return Tenant("teamtailor", f"{sub}.{region}" if region else sub)
    # Personio: the documented feed lives on .jobs.personio.de; .com hosts are assumed to share the subdomain (UNVERIFIED).
    m = re.fullmatch(r"([a-z0-9-]+)\.jobs\.personio\.(?:de|com)", host)
    if m and _ok(m.group(1)) and m.group(1) != "www":
        return Tenant("personio", m.group(1))
    return None
