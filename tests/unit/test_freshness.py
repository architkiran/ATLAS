from datetime import datetime, timedelta
from datetime import timezone as tz

from atlas.contracts.models import DateField
from atlas.contracts.models import FreshnessClass as F
from atlas.contracts.models import TimestampSemantics as S
from atlas.freshness.engine import assess

NOW = datetime(2026, 12, 1, 18, 0, tzinfo=tz.utc)
def d(v, s, **k): return DateField(name="x", value=v, semantics=s, **k)

def test_original_within_24h_is_verified():
    r = assess([d(NOW - timedelta(hours=5), S.ORIGINAL_PUBLISH)], NOW, NOW)
    assert r.klass == F.VERIFIED_ORIGINAL and r.in_verified_24h

def test_boundary_exactly_24h_included_25h_excluded():
    assert assess([d(NOW - timedelta(hours=24), S.ORIGINAL_PUBLISH)], NOW, NOW).in_verified_24h
    assert not assess([d(NOW - timedelta(hours=25), S.ORIGINAL_PUBLISH)], NOW, NOW).in_verified_24h

def test_updated_at_never_verifies():
    r = assess([d(NOW - timedelta(hours=1), S.LAST_UPDATED)], NOW - timedelta(hours=1), NOW)
    assert not r.in_verified_24h and r.klass == F.SOURCE_UNCERTAIN

def test_first_observed_only_goes_to_unverified_feed():
    r = assess([], NOW - timedelta(hours=2), NOW)
    assert r.klass == F.FIRST_OBSERVED_ONLY and r.in_unverified_new_feed and not r.in_verified_24h

def test_previously_seen_job_not_new():
    r = assess([], NOW - timedelta(hours=2), NOW, prior_observed=True)
    assert not r.in_unverified_new_feed

def test_later_update_is_an_edit_not_repost():
    r = assess([d(NOW - timedelta(days=60), S.ORIGINAL_PUBLISH), d(NOW - timedelta(hours=2), S.LAST_UPDATED)], NOW, NOW)
    assert r.klass == F.VERIFIED_ORIGINAL and not r.in_verified_24h

def test_observed_repost():
    r = assess([d(NOW - timedelta(hours=2), S.ORIGINAL_PUBLISH)], NOW, NOW, reposted=True)
    assert r.klass == F.REPOSTED and not r.in_verified_24h

def test_future_publish_contradictory():
    assert assess([d(NOW + timedelta(days=2), S.ORIGINAL_PUBLISH)], NOW, NOW).klass == F.CONTRADICTORY

def test_conflicting_originals_contradictory():
    r = assess([d(NOW - timedelta(days=5), S.ORIGINAL_PUBLISH), d(NOW - timedelta(hours=1), S.ORIGINAL_PUBLISH)], NOW, NOW)
    assert r.klass == F.CONTRADICTORY

def test_date_only_cannot_prove_24h():
    r = assess([d(datetime(2026, 12, 1, tzinfo=tz.utc), S.ORIGINAL_PUBLISH, date_only=True)], NOW, NOW)
    assert not r.in_verified_24h and r.klass == F.RELIABLE_BOUNDED

def test_naive_datetimes_treated_as_utc():
    r = assess([d((NOW - timedelta(hours=3)).replace(tzinfo=None), S.ORIGINAL_PUBLISH)], NOW, NOW)
    assert r.in_verified_24h
