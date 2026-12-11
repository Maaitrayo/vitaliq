from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from backend.app.analytics.activity import (
    ACTIVE_ENERGY, BASAL_ENERGY, DISTANCE, EXERCISE, STAND_HOUR, STAND_TIME, STEPS,
    ActivityObservation, RingCheck, reconcile_activity,
)
from backend.app.ingestion.normalization import normalize_record


DAY = date(2026, 12, 7)
KOLKATA = ZoneInfo("Asia/Kolkata")
MIDNIGHT = datetime.combine(DAY, time.min, KOLKATA)
DEVICES = {
    1: "<<HKDevice: 0x42>, name:Watch, hardware:Watch7,5>",
    2: "<<HKDevice: 0x43>, name:Phone, hardware:iPhone16,1>",
    3: None,
}
STOOD = "HKCategoryValueAppleStandHourStood"
IDLE = "HKCategoryValueAppleStandHourIdle"


def observation(metric, start, end, value, source=1):
    return ActivityObservation(
        metric, MIDNIGHT + timedelta(minutes=start), MIDNIGHT + timedelta(minutes=end),
        source, str(value),
    )


def report(rows, summaries=(), days=1):
    return reconcile_activity(rows, summaries, DAY, DAY + timedelta(days=days), KOLKATA, DEVICES)


@pytest.mark.parametrize("metric", [STEPS, DISTANCE, ACTIVE_ENERGY, BASAL_ENERGY, EXERCISE, STAND_TIME])
def test_each_quantity_uses_whole_intervals_and_device_priority(metric):
    rows = [
        observation(metric, 0, 5, 99, 2),
        observation(metric, 0, 10, 10),
        observation(metric, 10, 20, 20, 3),
        observation(metric, 20, 30, 30, 2),
        observation(metric, 20, 30, 99, 3),
    ]
    measure = report(rows)[DAY][metric]
    assert measure.value == 60
    assert measure.accepted_count == 3
    assert measure.observed_duration == timedelta(minutes=30)
    assert measure.flags == ("partial_day",)
    assert report(reversed(rows))[DAY][metric] == measure


def test_overlap_covered_by_adjacent_watch_records_and_partial_phone_interval():
    rows = [
        observation(EXERCISE, 10, 15, 2),
        observation(EXERCISE, 15, 20, 3),
        observation(EXERCISE, 10, 20, 9, 2),
    ]
    assert report(rows)[DAY][EXERCISE].flags == ("partial_day",)
    rows.append(observation(EXERCISE, 18, 24, 6, 2))
    measure = report(rows, [(DAY, {"appleExerciseTime": "8"})])[DAY][EXERCISE]
    assert measure.value == 5
    assert measure.flags == ("partial_day", "partial_overlap")
    assert measure.ring_check == RingCheck((Decimal(8),), "discrepancy", Decimal(-3))


def test_same_source_duplicates_and_conflicts_use_one_interval():
    first = observation(STEPS, 10, 15, 30)
    assert report([first, first])[DAY][STEPS].flags == ("partial_day",)
    rows = [first, first, observation(STEPS, 10, 15, 40), observation(STEPS, 10, 20, 60)]
    measure = report(rows)[DAY][STEPS]
    assert measure.value == 30
    assert measure.flags == ("conflicting_overlap", "partial_day", "partial_overlap")
    assert report(reversed(rows))[DAY][STEPS] == measure


def test_cross_midnight_records_are_flagged_on_every_affected_date():
    rows = [
        observation(STEPS, -10, 10, 100),
        observation(STEPS, 1435, 1440, 10),
        observation(STEPS, 1435, 1450, 80),
        observation(STEPS, 1440, 1445, 20),
        observation(STEPS, 2875, 2880, 30),
    ]
    days = report(rows, days=3)
    assert [measures[STEPS].value for measures in days.values()] == [10, 50, None]
    assert ["cross_midnight" in measures[STEPS].flags for measures in days.values()] == [
        True, True, False,
    ]


def test_zero_missing_and_full_day_are_distinct():
    measures = report([
        observation(BASAL_ENERGY, 0, 1440, 0),
        observation(EXERCISE, 0, 0, 0),
        observation(EXERCISE, 0, 0, 0, 2),
        observation(STEPS, 3, 3, 20),
        observation(STEPS, 5, 5, 0),
        observation(STEPS, 4, 8, 100),
    ])[DAY]
    assert measures[BASAL_ENERGY].value == 0
    assert measures[BASAL_ENERGY].flags == ()
    assert measures[EXERCISE].value == 0
    assert measures[EXERCISE].accepted_count == 1
    assert measures[EXERCISE].observed_duration == timedelta()
    assert measures[STEPS].value == 100
    assert measures[STEPS].accepted_count == 1
    assert measures[STEPS].flags == ("partial_day", "zero_duration")
    assert measures[DISTANCE].value is None
    assert measures[DISTANCE].flags == ("no_accepted_observations",)


def test_units_and_ring_values_remain_separate():
    normalized = normalize_record({
        "type": DISTANCE, "unit": "km", "value": "0.25", "sourceName": "Synthetic Watch",
        "startDate": "2026-12-07 02:00:00 +0530", "endDate": "2026-12-07 02:02:00 +0530",
    })
    record = normalized["observation"]
    rows = [
        ActivityObservation(DISTANCE, record["start_at"], record["end_at"], 1,
                            normalized["revision"]["details"]["canonical_value"]),
        observation(ACTIVE_ENERGY, 0, 10, "7.5"),
        observation(BASAL_ENERGY, 0, 10, 4),
        observation(STAND_TIME, 0, 10, 3),
        observation(STAND_HOUR, 0, 60, IDLE, 2),
        observation(STAND_HOUR, 10, 50, STOOD),
        observation(STAND_HOUR, 15, 40, STOOD),
        observation(STAND_HOUR, 60, 120, IDLE),
    ]
    summary = {"activeEnergyBurned": "7.50", "activeEnergyBurnedUnit": "kcal", "appleStandHours": "1",
               "appleExerciseTime": "8", "appleMoveTime": "10"}
    measures = report(rows, [(DAY, summary), (DAY, summary)])[DAY]
    assert (measures[DISTANCE].value, measures[DISTANCE].unit) == (250, "m")
    assert measures[ACTIVE_ENERGY].unit == measures[BASAL_ENERGY].unit == "kcal"
    assert measures[ACTIVE_ENERGY].ring_check == RingCheck((Decimal("7.50"),), "agreement", Decimal(0))
    assert measures[BASAL_ENERGY].ring_check is None
    assert (measures[STAND_TIME].value, measures[STAND_TIME].unit) == (3, "min")
    assert measures[STAND_TIME].ring_check is None
    assert (measures[STAND_HOUR].value, measures[STAND_HOUR].unit) == (1, "h")
    assert measures[STAND_HOUR].accepted_count == 2
    assert measures[STAND_HOUR].flags == ("conflicting_stand_hour", "partial_day")
    assert measures[STAND_HOUR].ring_check.status == "agreement"
    assert measures[EXERCISE].ring_check.status == "missing_interval_value"


def test_unavailable_ring_checks_preserve_interval_values():
    rows = [observation(ACTIVE_ENERGY, 10, 20, 10), observation(EXERCISE, 10, 20, 2)]
    summaries = [
        (DAY, {"activeEnergyBurned": "10", "activeEnergyBurnedUnit": "kJ",
               "appleExerciseTime": "2", "appleStandHours": "NaN"}),
        (DAY, {"appleExerciseTime": "3"}),
    ]
    measures = report(rows, summaries)[DAY]
    assert measures[ACTIVE_ENERGY].value == 10
    assert measures[ACTIVE_ENERGY].ring_check == RingCheck((), "unsupported_ring_unit")
    assert measures[EXERCISE].value == 2
    assert measures[EXERCISE].ring_check == RingCheck((Decimal(2), Decimal(3)), "conflicting_ring_values")
    assert measures[STAND_HOUR].ring_check == RingCheck((), "invalid_ring_value")
    assert report(rows)[DAY][EXERCISE].ring_check == RingCheck((), "missing_ring_value")


def test_stand_hours_distinguish_repeated_local_hour_and_idle_zero():
    day = date(2026, 11, 1)
    zone = ZoneInfo("America/New_York")
    first = datetime(2026, 11, 1, 5, tzinfo=UTC)
    second = first + timedelta(hours=1)
    rows = [
        ActivityObservation(STAND_HOUR, first, second, 1, STOOD),
        ActivityObservation(STAND_HOUR, second, second + timedelta(hours=1), 1, STOOD),
    ]
    end = day + timedelta(days=1)
    measure = reconcile_activity(rows, [], day, end, zone, DEVICES)[day][STAND_HOUR]
    assert measure.value == measure.accepted_count == 2
    idle = report([observation(STAND_HOUR, 60, 120, IDLE)], [(DAY, {"appleStandHours": "0"})])
    assert idle[DAY][STAND_HOUR].ring_check == RingCheck((Decimal(0),), "agreement", Decimal(0))
