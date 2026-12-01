"""Universal adapter interface. Adding a platform = one new subclass + one registry line."""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from html import unescape
from typing import ClassVar

import httpx

from atlas.contracts.models import DateField, RawPosting, TimestampSemantics

USER_AGENT = "ATLAS-personal-research/0.1 (private, non-commercial; respects robots and rate limits)"


class ErrorClass(str, Enum):
    NOT_FOUND = "not_found"            # tenant slug invalid: prune from frontier
    RATE_LIMITED = "rate_limited"
    AUTH = "auth_required"
    SERVER = "server_error"
    NETWORK = "network"
    PARSE = "parse_error"              # schema drift: degrade source, alert
    OVERSIZED = "oversized"


class AdapterError(Exception):
    def __init__(self, klass: ErrorClass, msg: str = ""):
        super().__init__(f"{klass.value}: {msg}")
        self.klass = klass


MAX_BYTES = 80 * 1024 * 1024  # large Greenhouse boards with content=true exceed 25 MB


def classify(resp: httpx.Response) -> None:
    if resp.status_code in (404, 410):
        raise AdapterError(ErrorClass.NOT_FOUND, str(resp.url))
    if resp.status_code == 429:
        raise AdapterError(ErrorClass.RATE_LIMITED, resp.headers.get("retry-after", ""))
    if resp.status_code in (401, 403):
        raise AdapterError(ErrorClass.AUTH, str(resp.status_code))
    if resp.status_code >= 500:
        raise AdapterError(ErrorClass.SERVER, str(resp.status_code))
    if len(resp.content) > MAX_BYTES:
        raise AdapterError(ErrorClass.OVERSIZED, "")


def probe_result(status: int) -> str:
    if status == 200:
        return "ok"
    if status in (404, 410, 422):
        return "absent"
    return "retry"


def strip_html(html: str) -> str:
    """HTML -> text that keeps block structure (one block per line), so section headings such as
    'Preferred qualifications' stay attached to their own lines instead of bleeding into neighbours."""
    text = re.sub(r"(?is)<(script|style).*?</\1>", " ", unescape(html or ""))
    text = re.sub(r"(?i)<\s*(br|/p|/div|/li|/h[1-6]|/tr|/ul|/ol)\s*/?>", "\n", text)
    text = re.sub(r"(?i)<\s*li[^>]*>", "\n• ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = unescape(text).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def parse_dt(v) -> datetime | None:
    """ISO strings or epoch seconds/millis -> aware UTC datetime."""
    if v in (None, ""):
        return None
    try:
        if isinstance(v, (int, float)):
            return datetime.fromtimestamp(v / 1000 if v > 1e11 else v, tz=timezone.utc)
        s = str(v).strip()
        s = re.sub(r"\s*UTC$", "+00:00", s).replace("Z", "+00:00")
        dt = datetime.fromisoformat(s)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, OSError):
        return None


class Adapter(ABC):
    platform: ClassVar[str]
    # Documented meaning of each source field. Anything not listed is UNKNOWN. `verified_live` is flipped
    # only after a live CI smoke test confirms the semantics against real data (see docs/sources).
    date_semantics: ClassVar[dict[str, TimestampSemantics]] = {}
    supports_incremental: ClassVar[bool] = False

    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        # False when the last fetch returned only part of the tenant (page caps, throttling, search-term filtering).
        # Lifecycle must not close jobs that a partial fetch merely did not return.
        self.complete = True

    @abstractmethod
    def endpoint(self, slug: str) -> str: ...

    @abstractmethod
    def parse(self, payload, slug: str, source_id: str, now: datetime) -> list[RawPosting]: ...

    async def probe(self, slug: str) -> str:
        """Capability detection. Returns 'ok' (tenant exists), 'absent' (404/410/422), or 'retry' (throttled, server or
        network error). Only 'absent' may reject a candidate; a throttled probe is never evidence a tenant is missing."""
        try:
            r = await self.client.get(self.endpoint(slug), headers={"User-Agent": USER_AGENT})
        except httpx.HTTPError:
            return "retry"
        return probe_result(r.status_code)

    async def fetch(self, slug: str, source_id: str | None = None) -> list[RawPosting]:
        try:
            r = await self.client.get(self.endpoint(slug), headers={"User-Agent": USER_AGENT}, timeout=30)
        except httpx.HTTPError as e:
            raise AdapterError(ErrorClass.NETWORK, str(e)) from e
        classify(r)
        try:
            payload = r.json()
            return self.parse(payload, slug, source_id or f"{self.platform}:{slug}", datetime.now(timezone.utc))
        except (ValueError, KeyError, TypeError) as e:
            raise AdapterError(ErrorClass.PARSE, repr(e)) from e

    def _date(self, name: str, value, **kw) -> DateField | None:
        dt = parse_dt(value)
        if dt is None:
            return None
        return DateField(name=name, value=dt, semantics=self.date_semantics.get(name, TimestampSemantics.UNKNOWN), **kw)
