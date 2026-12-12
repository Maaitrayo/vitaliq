from datetime import date, timedelta
from decimal import Decimal

from backend.app.analytics.load import LoadWorkout, training_load
from backend.app.schemas.activity import WorkoutEffort
from backend.app.schemas.metrics import HeartZone


END = date(2026, 12, 3)


def workout(days_ago, *efforts, seconds=1800, zones=()):
    return LoadWorkout(
        day=END - timedelta(days=days_ago), device="watch",
        seconds=Decimal(seconds) if seconds is not None else None,
        efforts=[WorkoutEffort(kind=kind, value=value, devices=["watch"]) for kind, value in efforts],
        zones=list(zones),
    )


def test_load_separates_effort_types_and_distinguishes_missing_from_zero():
    load = training_load([
        workout(7, ("recorded", 2), ("estimated", 5)),
        workout(1, ("recorded", 7)),
        workout(1, ("recorded", 0)),
        workout(2, ("recorded", 2), ("recorded", 4)),
        workout(2),
        workout(2, ("recorded", 10), seconds=None),
        workout(0, ("recorded", 10)),
        workout(36, ("recorded", 10)),
    ], END, "all")

    assert load.recent_workouts == 6
    assert load.volume.recent.totals == [150]
    assert load.volume.recent.days == 3
    assert load.recorded_effort.recent.totals == [270]
    assert load.recorded_effort.recent.sessions == 3
    assert load.estimated_effort.recent.totals == [150]
    assert load.prior_workouts == 0
    assert load.volume.prior.totals == []
    assert training_load([workout(1, ("recorded", 0))], END, "all").recorded_effort.recent.totals == [0]


def test_weekly_comparison_requires_evidence_in_each_reference_week_by_method():
    reference = [workout(days, ("recorded", 4)) for days in (8, 14, 15, 22, 35)]
    load = training_load(reference + [workout(1, ("recorded", 2), ("estimated", 5))], END, "watch")
    assert load.recent_start == END - timedelta(days=7)
    assert load.prior_start == END - timedelta(days=35)
    assert load.volume.prior.totals == [150]
    assert load.volume.prior_weekly == [Decimal("37.5")]
    assert load.recorded_effort.prior_weekly == [150]
    assert load.estimated_effort.prior_weekly == []

    sparse = training_load(reference[:-1], END, "watch").recorded_effort
    assert sparse.prior.totals == [480]
    assert sparse.prior.weeks == 3
    assert sparse.prior_weekly == []


def test_zone_exposure_groups_matching_bounds_and_keeps_partial_minutes():
    def zones(bound):
        return [HeartZone(minimum=None, maximum=bound, seconds=300),
                HeartZone(minimum=bound, maximum=None, seconds=600)]

    load = training_load([
        workout(1, zones=zones(120)), workout(2, zones=zones(130)),
        *(workout(days, zones=zones(120)) for days in (8, 15, 22, 29)),
    ], END, "all")
    matching, changed = load.zones
    assert matching.bounds == ((None, 120), (120, None))
    assert matching.recent.totals == matching.prior_weekly == [5, 10]
    assert matching.prior.sessions == 4
    assert changed.recent.totals == [5, 10]
    assert changed.prior_weekly == []
    assert load.volume.recent.totals == [60]
