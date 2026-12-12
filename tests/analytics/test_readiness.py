from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from backend.app.analytics.heart import SDNN, daily_heart_series
from backend.app.analytics.load import LoadWorkout, training_load
from backend.app.analytics.sleep import EpisodeKind, SleepEpisode, SleepState
from backend.app.readiness import RESTING_HEART_RATE, heart_indicators, load_indicator, sleep_indicator
from backend.app.schemas.activity import WorkoutEffort


DAY = date(2026, 12, 8)
NEXT_DAY = DAY + timedelta(days=1)
ZONE = ZoneInfo("Asia/Kolkata")


def _heart_point(days_before, hour, source, value):
    return (datetime.combine(DAY - timedelta(days=days_before), time(hour), ZONE), source, str(value))


def _heart(hrv, resting_hr):
    sdnn = [_heart_point(i, 6, 1, 36 + i) for i in range(1, 8)]
    sdnn += [_heart_point(0, 6, 1, hrv), _heart_point(0, 7, 1, 80), _heart_point(0, 6, 2, 50)]
    resting = [_heart_point(i, 6, 1, 56 + i) for i in range(1, 8)]
    resting.append(_heart_point(0, 7, 1, resting_hr))
    return heart_indicators({
        metric: daily_heart_series(metric, points, DAY, NEXT_DAY, ZONE)
        for metric, points in ((SDNN, sdnn), (RESTING_HEART_RATE, resting))
    }, DAY)


def _night(day, minutes, *, gap=False):
    wake = datetime.combine(day, time(6), UTC)
    asleep = timedelta(minutes=minutes)
    states = {SleepState.CORE: asleep}
    unobserved = timedelta(minutes=20) if gap else timedelta()
    if gap:
        states[SleepState.UNOBSERVED] = unobserved
    return SleepEpisode(
        wake_date=day, kind=EpisodeKind.NIGHT, sleep_start_at=wake - asleep - unobserved, wake_at=wake,
        duration_by_state=states, asleep_duration=asleep, in_bed_duration=None, efficiency=None,
        efficiency_null_reason="missing_in_bed",
    )


def _sleep(minutes, *, gap=False, constant=False):
    nights = {
        DAY - timedelta(days=i): _night(DAY - timedelta(days=i), 420 if constant else 416 + i)
        for i in range(1, 8)
    }
    nights[DAY] = _night(DAY, minutes, gap=gap)
    nights[NEXT_DAY] = _night(NEXT_DAY, 999)
    return sleep_indicator(nights, DAY)


def _workout(days_before, minutes, kinds):
    return LoadWorkout(
        day=DAY - timedelta(days=days_before), seconds=Decimal(minutes) * 60 if minutes is not None else None,
        device="watch", zones=[], efforts=[WorkoutEffort(kind=kind, value=5, devices=["watch"]) for kind in kinds],
    )


def _load(recent, recent_kinds=(), prior_kinds=(), *, sparse=False):
    workouts = [_workout(i, 30, prior_kinds) for i in ((8, 15, 22) if sparse else (8, 15, 22, 29))]
    workouts += [_workout(1, recent, recent_kinds), _workout(0, 90, ("recorded", "estimated"))]
    return load_indicator(training_load(workouts, DAY, "watch"))


def test_heart_uses_only_the_same_source_and_sdnn_hour():
    sdnn, wrong_hour, wrong_source, resting = _heart(44, 60)
    assert (sdnn.value, sdnn.baseline, sdnn.direction, sdnn.reference_count) == (44, 40, "above", 7)
    assert (sdnn.source_id, sdnn.local_hour) == (1, 6)
    assert wrong_hour.reason == wrong_source.reason == "insufficient_history"
    assert (resting.direction, resting.baseline, resting.local_hour) == ("equal", 60, None)


def test_sleep_excludes_incomplete_nights_and_preserves_zero_spread_reason():
    assert (_sleep(400).direction, _sleep(420).direction, _sleep(440).direction) == ("below", "equal", "above")
    assert _sleep(440, gap=True).reason == "incomplete_sleep_coverage"
    constant = _sleep(430, constant=True)
    assert (constant.baseline, constant.direction, constant.reason) == (420, None, "zero_baseline_spread")
    incomplete_history = {
        DAY - timedelta(days=i): _night(DAY - timedelta(days=i), 420, gap=i == 1) for i in range(8)
    }
    assert sleep_indicator(incomplete_history, DAY).reference_count == 6
    assert sleep_indicator(incomplete_history, DAY).reason == "insufficient_history"
    assert sleep_indicator({}, DAY).reason == "no_observations"


@pytest.mark.parametrize(("recent_kinds", "prior_kinds", "method", "value", "baseline"), [
    (("recorded", "estimated"), ("recorded", "estimated"), "recorded_effort", 200, 150),
    (("recorded", "estimated"), ("estimated",), "estimated_effort", 200, 150),
    (("estimated",), ("recorded",), "volume", 40, 30),
])
def test_load_chooses_a_compatible_complete_method_and_excludes_selected_date(
    recent_kinds, prior_kinds, method, value, baseline,
):
    load = _load(40, recent_kinds, prior_kinds)
    assert (load.method, load.value, load.baseline, load.direction) == (method, value, baseline, "above")
    assert (load.current_end, load.recent_workouts, load.prior_workouts) == (DAY, 1, 4)
    assert load.reference_count == 4


def test_load_reports_sparse_weeks_and_incomplete_duration():
    sparse = _load(40, sparse=True)
    assert (sparse.value, sparse.baseline, sparse.reference_count, sparse.reason) == (
        40, None, 3, "insufficient_history",
    )
    assert _load(None).reason == "incomplete_workout_coverage"
    assert load_indicator(training_load([], DAY, "all")).reason == "no_observations"


def test_synthetic_composite_masks_conflict_and_is_weight_sensitive():
    # Synthetic candidate v1. Directions are signed for this experiment only.
    def candidate(indicators, weights):
        if any(indicator.direction is None for indicator in indicators):
            return None
        direction = {"below": -1, "equal": 0, "above": 1}
        favorable = (1, -1, 1, -1)
        return sum(
            weight * sign * direction[indicator.direction]
            for indicator, weight, sign in zip(indicators, weights, favorable, strict=True)
        ) / sum(weights)

    sdnn, _, _, resting = _heart(45, 65)
    conflicting = (sdnn, resting, _sleep(440), _load(40))
    equal_weights = (1, 1, 1, 1)
    assert {indicator.direction for indicator in conflicting} == {"above"}
    assert candidate(conflicting, equal_weights) == 0
    assert candidate(conflicting, (2, 1, 1, 1)) > 0
    assert candidate(conflicting, (1, 2, 1, 1)) < 0
    assert candidate((*conflicting[:2], _sleep(430, gap=True), conflicting[3]), equal_weights) is None
    assert candidate((_heart(35, 65)[0], *conflicting[1:]), equal_weights) < candidate(conflicting, equal_weights)
