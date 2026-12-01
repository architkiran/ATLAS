"""Typed contracts shared by every ATLAS stage. Adapters emit RawPosting; nothing downstream
may assume anything about the source platform."""
from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class TimestampSemantics(str, Enum):
    """What a source date field is KNOWN to mean. Never guess: UNKNOWN is the safe default."""
    ORIGINAL_PUBLISH = "original_publish"      # documented/verified first publication time
    LAST_UPDATED = "last_updated"              # modification time, NOT publication
    CREATED = "created"                        # record creation, may differ from publication
    UNKNOWN = "unknown"


class DateField(BaseModel):
    name: str
    value: datetime | None            # timezone-aware UTC, or None
    semantics: TimestampSemantics
    date_only: bool = False           # source gave a day without a time
    earliest: datetime | None = None  # lower bound when the source only gives an interval (e.g. 'Posted 3 Days Ago')


class RawPosting(BaseModel):
    source_id: str
    platform: str
    external_id: str
    company_slug: str
    company_name: str | None = None
    title: str
    location_raw: str | None = None
    description_text: str = ""
    apply_url: str
    canonical_url: str | None = None
    employment_type_raw: str | None = None
    department: str | None = None
    dates: list[DateField] = Field(default_factory=list)
    retrieved_at: datetime
    extra: dict = Field(default_factory=dict)


class SourceHealth(str, Enum):
    DISCOVERED = "discovered"
    PENDING_VALIDATION = "pending_validation"
    APPROVED = "approved"
    ACTIVE = "active"
    DEGRADED = "degraded"
    TEMP_UNAVAILABLE = "temporarily_unavailable"
    AUTH_REQUIRED = "authentication_required"
    MANUAL_IMPORT = "manual_import_supported"
    RESTRICTED = "restricted"
    DISABLED = "disabled"
    RETIRED = "retired"


class FreshnessClass(str, Enum):
    VERIFIED_ORIGINAL = "verified_original"
    RELIABLE_BOUNDED = "reliable_bounded_interval"
    SOURCE_UNCERTAIN = "source_reported_uncertain_semantics"
    FIRST_OBSERVED_ONLY = "first_observed_only"
    REPOSTED = "reposted"
    UNKNOWN = "unknown"
    CONTRADICTORY = "contradictory"


class SponsorClass(str, Enum):
    A = "A"  # role-specific sponsorship confirmed
    B = "B"  # strong employer evidence, role unconfirmed
    C = "C"  # historical only
    D = "D"  # insufficient evidence
    E = "E"  # explicitly unavailable / incompatible
