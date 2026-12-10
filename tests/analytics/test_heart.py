from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from backend.app.analytics.heart import (
    HEART_RATE, HEART_UNITS, SDNN, daily_heart_series, recorded_workout_zone_groups,
)


TARGET = date(2026, 3, 15)
NEXT_DAY = TARGET + timedelta(days=1)
UTC_ZONE = ZoneInfo("UTC")


def sample(value, days_ago=0, *, source=1, hour=6):
    instant = datetime.combine(TARGET - timedelta(days=days_ago), time(hour), UTC)
    return instant, source, str(value)


def test_prior_baseline_uses_observed_days_and_resists_outliers():
    history = [sample(value, days_ago) for days_ago, value in zip(
        (28, 19, 11, 8, 5, 3, 1), (10, 11, 12, 13, 14, 15, 999), strict=True,
    )]
    old_and_future = [sample(1000, 29), sample(1000, -2)]
    other_source = [sample(80, 1, source=2), sample(100, source=2)]
    rows = history + old_and_future + [sample(14), sample(16)] + other_source

    current, missing, other, _ = daily_heart_series(
        HEART_RATE, reversed(rows), TARGET, NEXT_DAY + timedelta(days=1), UTC_ZONE,
    )

    assert current.value == 15
    assert current.sample_count == 2
    assert current.baseline_start == TARGET - timedelta(days=28)
    assert current.baseline_days == 7
    assert current.baseline_median == 13
    assert current.baseline_mad == 2
    assert current.standardized_deviation == Decimal(2) / Decimal("2.9652")
    assert current.deviation_null_reason is None
    assert (missing.value, missing.sample_count, missing.null_reason) == (None, 0, "no_observations")
    assert missing.baseline_days == 7
    assert missing.baseline_median == 14
    assert missing.standardized_deviation is None
    assert missing.deviation_null_reason == "no_observations"
    assert (other.source_id, other.value, other.baseline_days) == (2, 100, 1)
    assert other.baseline_median is None
    assert other.deviation_null_reason == "insufficient_history"


@pytest.mark.parametrize(("name", "unit"), [
    ("RestingHeartRate", "count/min"),
    ("WalkingHeartRateAverage", "count/min"),
    ("VO2Max", "mL/min·kg"),
])
def test_daily_median_and_zero_baseline_spread(name, unit):
    metric = f"HKQuantityTypeIdentifier{name}"
    history = [sample(20, offset) for offset in range(1, 8)]
    current, = daily_heart_series(
        metric, history + [sample(0), sample(30), sample(100)], TARGET, NEXT_DAY, UTC_ZONE,
    )

    assert HEART_UNITS[metric] == unit
    assert (current.value, current.sample_count) == (30, 3)
    assert (current.baseline_median, current.baseline_mad) == (20, 0)
    assert current.standardized_deviation is None
    assert current.deviation_null_reason == "zero_baseline_spread"


def test_sdnn_matches_local_hour_and_groups_by_local_date():
    zone = ZoneInfo("Asia/Kolkata")
    history = [sample(15, offset + 1, hour=20) for offset in range(1, 8)]
    history += [sample(500, offset, hour=5) for offset in range(1, 8)]
    history += [sample(800, offset + 1, source=2, hour=20) for offset in range(1, 8)]
    current = [sample(0, 1, hour=20), sample(10, 1, hour=20), sample(90, 1, hour=20)]

    matching, missing, other = daily_heart_series(SDNN, history + current, TARGET, NEXT_DAY, zone)

    assert HEART_UNITS[SDNN] == "ms"
    assert (matching.date, matching.local_hour, matching.value) == (TARGET, 1, 10)
    assert (matching.baseline_days, matching.baseline_median) == (7, 15)
    assert (missing.local_hour, missing.value, missing.baseline_median) == (10, None, 500)
    assert (other.source_id, other.value, other.baseline_median) == (2, None, 800)


def test_zero_observation_is_retained_and_empty_range_has_no_series():
    current, = daily_heart_series(HEART_RATE, [sample(0)], TARGET, NEXT_DAY, UTC_ZONE)
    assert (current.value, current.sample_count, current.null_reason) == (0, 1, None)
    assert daily_heart_series(HEART_RATE, [sample(0, 29)], TARGET, NEXT_DAY, UTC_ZONE) == []


def test_rejects_unknown_metric_invalid_window_and_naive_timestamp():
    with pytest.raises(ValueError, match="Unsupported heart metric"):
        daily_heart_series("unknown", [], TARGET, NEXT_DAY, UTC_ZONE)
    with pytest.raises(ValueError, match="end date"):
        daily_heart_series(HEART_RATE, [], TARGET, TARGET, UTC_ZONE)
    with pytest.raises(ValueError, match="UTC offset"):
        daily_heart_series(HEART_RATE, [(datetime(2026, 3, 15), 1, "50")], TARGET, NEXT_DAY, UTC_ZONE)


def test_recorded_workout_zone_groups_keep_definitions_and_scope():
    group = {
        "attributes": {"type": "fixture", "unit": "count/min", "source": "Recorded"},
        "children": [{"kind": "WorkoutZone", "attributes": {"lowerBound": "125"}, "children": []}],
    }
    zone_group = {"kind": "WorkoutZoneGroup", **group}
    children = [
        ("WorkoutZoneGroup", 1, group),
        ("WorkoutStatistics", 1, {"attributes": {}, "children": []}),
        ("WorkoutActivity", 2, {"attributes": {}, "children": [zone_group]}),
    ]
    assert list(recorded_workout_zone_groups(children)) == [(None, zone_group), (2, zone_group)]
