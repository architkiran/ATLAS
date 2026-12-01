"""Strict 24h freshness engine.

Rules (spec section 14):
- Only a date whose semantics are ORIGINAL_PUBLISH may qualify a job for the verified feed.
- last-updated / unknown-semantics dates can only bound the posting (post <= that date) or be shown as
  "source reported", never as verified.
- First observation is never an original posting time.
- A repost/refresh signal (updated far later than created) downgrades to REPOSTED.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from atlas.contracts.models import DateField, FreshnessClass, TimestampSemantics

WINDOW = timedelta(hours=24)
# Source clock skew tolerance: a "published" time slightly in the future is clamped, far future is contradictory.
FUTURE_TOLERANCE = timedelta(minutes=10)


@dataclass(frozen=True)
class FreshnessResult:
    klass: FreshnessClass
    original_published_at: datetime | None
    earliest_possible: datetime | None
    latest_possible: datetime | None
    in_verified_24h: bool
    in_unverified_new_feed: bool
    reason: str


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def assess(dates: list[DateField], first_observed: datetime, now: datetime,
           prior_observed: bool = False, reposted: bool = False) -> FreshnessResult:
    """prior_observed: True when we had already seen this canonical job before `first_observed`
    within a different cycle (used only to reject 'new' claims on first-seen-only data)."""
    now = _utc(now)
    first_observed = _utc(first_observed)
    orig = [d for d in dates if d.semantics == TimestampSemantics.ORIGINAL_PUBLISH and d.value]
    upd = [d for d in dates if d.semantics == TimestampSemantics.LAST_UPDATED and d.value]
    created = [d for d in dates if d.semantics == TimestampSemantics.CREATED and d.value]
    unk = [d for d in dates if d.semantics == TimestampSemantics.UNKNOWN and d.value]

    # Contradiction: multiple ORIGINAL_PUBLISH values that disagree by more than a day,
    # or a publish time clearly in the future.
    if orig:
        vals = sorted(_utc(d.value) for d in orig)
        if vals[-1] - vals[0] > timedelta(days=1):
            return FreshnessResult(FreshnessClass.CONTRADICTORY, None, None, None, False, False,
                                   "multiple original-publish values disagree")
        p = vals[0]
        if p - now > FUTURE_TOLERANCE:
            return FreshnessResult(FreshnessClass.CONTRADICTORY, None, None, None, False, False,
                                   "publication time is in the future")
        p = min(p, now)
        # date-only values cannot prove a 24h boundary unless the whole day is inside the window.
        date_only = all(d.date_only for d in orig)
        if date_only:
            day_start = p.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            return FreshnessResult(
                FreshnessClass.RELIABLE_BOUNDED, None, day_start, min(day_end, now), False, False,
                "date-only publication: interval known, 24h membership not provable unless full day in window")
        # A later updated_at is an edit, not a repost. REPOSTED is set by the pipeline only when a closed
        # vacancy reappears under a new source id (observed republication), never inferred from modification time.
        if reposted:
            return FreshnessResult(FreshnessClass.REPOSTED, p, p, p, False, False,
                                   "vacancy closed earlier and reappeared under a new listing")
        inside = now - p <= WINDOW
        return FreshnessResult(FreshnessClass.VERIFIED_ORIGINAL, p, p, p, inside, False,
                               "source field documented as original publication")

    # No original-publish field. A created timestamp is a bound, not proof.
    bounds = [_utc(d.value) for d in created + upd + unk]
    lows = [_utc(d.earliest) for d in created + upd + unk if d.earliest]
    earliest = max(lows) if lows else None
    if bounds:
        latest = min(min(bounds), now)
        # If every source date is older than the window the job is certainly not a 24h original post.
        if latest < now - WINDOW and not upd:
            return FreshnessResult(FreshnessClass.SOURCE_UNCERTAIN, None, earliest, latest, False, False,
                                   "source-reported date older than window, semantics unverified")
        # Updated-only data never qualifies as new.
        return FreshnessResult(FreshnessClass.SOURCE_UNCERTAIN, None, earliest, latest, False,
                               first_observed >= now - WINDOW and not prior_observed,
                               "source date has uncertain semantics; shown in unverified feed only")
    return FreshnessResult(FreshnessClass.FIRST_OBSERVED_ONLY, None, None, first_observed, False,
                           first_observed >= now - WINDOW and not prior_observed,
                           "no source date; first observation is not an original posting time")
