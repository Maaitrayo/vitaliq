from collections import defaultdict
from dataclasses import asdict
from datetime import UTC, timedelta
from decimal import Decimal
import re
from zoneinfo import ZoneInfo

from sqlalchemy import Date, cast, func, or_, select, tuple_

from backend.app.analytics.activity import (
    ACTIVITY_UNITS, DEVICE_HARDWARE, EXERCISE, STEPS, ActivityObservation, device_family, reconcile_activity,
)
from backend.app.analytics.heart import HEART_RATE
from backend.app.analytics.load import LoadWorkout, load_dates, training_load
from backend.app.models import ActivitySummary, Observation, ObservationRevision, Source, Workout, WorkoutChild
from backend.app.readiness import load_indicator
from backend.app.schemas.activity import (
    ActivityGoal, ActivityPeriod, ActivityPeriodMeasure, ActivityReport, ActivityTrendDay, DailyActivityMeasure,
    RingComparison,
    WorkoutEffort, WorkoutHistory, WorkoutSession, WorkoutStatistic,
)
from backend.app.schemas.metrics import ObservationCursor
from backend.app.services.metrics import (
    REPORT_TIME_ZONE, _utc_midnight, heart_zones, latest_observations, recorded_seconds, stored_number,
)


ZONE = ZoneInfo(REPORT_TIME_ZONE)
EFFORT_TYPES = {
    "HKQuantityTypeIdentifierWorkoutEffortScore": "recorded",
    "HKQuantityTypeIdentifierEstimatedWorkoutEffortScore": "estimated",
}
STATISTIC_TYPE = re.compile(r"HK(?:Quantity|Category)TypeIdentifier[A-Za-z0-9]{1,90}")
UNIT = re.compile(r"[A-Za-z0-9%°·/. -]{1,32}")
GOAL_FIELDS = (
    ("move", "kcal", "activeEnergyBurned"),
    ("exercise", "min", "appleExerciseTime"),
    ("stand", "h", "appleStandHours"),
)


def _workout_filters(bounds, source):
    start, end = bounds
    filters = [Workout.start_at >= start, Workout.start_at < end]
    if source != "all":
        family = func.coalesce(func.lower(func.substring(Source.device, DEVICE_HARDWARE.pattern)), "other")
        filters.append(family == source)
    return filters


def _period(start, end, daily, counts):
    measures = {}
    for metric, unit in ACTIVITY_UNITS.items():
        days = [daily_measures[metric] for day, daily_measures in daily.items() if start <= day < end]
        values = [measure.value for measure in days if measure.value is not None]
        measures[metric] = ActivityPeriodMeasure(
            unit=unit, value=sum(values, Decimal(0)) if values else None, observed_days=len(values),
            flagged_days=sum(bool(measure.flags) for measure in days),
        )
    return ActivityPeriod(start_date=start, end_date=end, measures=measures,
                          workout_count=sum(count for day, count in counts.items() if start <= day < end))


def _activity_observations(bounds, scope):
    if scope == "periods":
        # A set-based latest-revision lookup cuts random reads on a month-sized window.
        query = select(
            Observation.id, Observation.start_at, Observation.end_at, Observation.source_id, Observation.metric_type,
            ObservationRevision.details["canonical_value"].as_string().label("value"),
        ).join(ObservationRevision).where(Observation.metric_type.in_(ACTIVITY_UNITS)).distinct(
            Observation.id,
        ).order_by(Observation.id, ObservationRevision.revision_number.desc())
    else:
        query = latest_observations(tuple(ACTIVITY_UNITS))
    return query.where(Observation.start_at < bounds[1], or_(
        Observation.start_at >= bounds[0], Observation.end_at > bounds[0],
    ))


def _activity_goals(summaries):
    goals = []
    for kind, unit, field in GOAL_FIELDS:
        values, targets = set(), set()
        for summary in summaries:
            if kind == "move" and summary.get("activeEnergyBurnedUnit") != unit:
                continue
            value = stored_number(summary.get(field))
            target = stored_number(summary.get(f"{field}Goal"))
            if value is not None and value >= 0:
                values.add(value)
            if target is not None and target > 0:
                targets.add(target)
        goals.append(ActivityGoal(
            kind=kind, unit=unit, value=next(iter(values)) if len(values) == 1 else None,
            goal=next(iter(targets)) if len(targets) == 1 else None,
        ))
    return goals


def activity_report(session, day, scope, source, include_recovery=False):
    end = day + timedelta(days=1)
    monday = day - timedelta(days=day.weekday())
    month_start = day.replace(day=1)
    start = min(monday, month_start) if scope == "periods" else day
    bounds = _utc_midnight(start, ZONE), _utc_midnight(end, ZONE)
    inputs = [ActivityObservation(row.metric_type, row.start_at, row.end_at, row.source_id, row.value)
              for row in session.execute(_activity_observations(bounds, scope))]
    devices = dict(session.execute(select(Source.id, Source.device).where(
        Source.id.in_({observation.source_id for observation in inputs}),
    )).all())
    summaries = session.execute(select(ActivitySummary.local_date, ActivitySummary.measures).where(
        ActivitySummary.local_date >= start, ActivitySummary.local_date < end,
    )).all()
    daily = reconcile_activity(inputs, summaries, start, end, ZONE, devices)
    workout_day = cast(func.timezone(REPORT_TIME_ZONE, Workout.start_at), Date)
    counts = dict(session.execute(select(workout_day, func.count()).select_from(Workout).join(Source).where(
        *_workout_filters(bounds, source),
    ).group_by(workout_day)).all())
    measures = {}
    for metric, measure in daily[day].items():
        measures[metric] = DailyActivityMeasure(
            unit=measure.unit, value=measure.value, accepted_count=measure.accepted_count,
            observed_seconds=measure.observed_duration.total_seconds() if measure.observed_duration is not None else None,
            flags=measure.flags,
            ring_check=RingComparison(**asdict(measure.ring_check)) if measure.ring_check is not None else None,
        )
    return ActivityReport(
        date=day, timezone=REPORT_TIME_ZONE, measures=measures, workout_count=counts.get(day, 0),
        week=_period(monday, end, daily, counts) if scope == "periods" else None,
        month=_period(month_start, end, daily, counts) if scope == "periods" else None,
        goals=_activity_goals([summary for summary_day, summary in summaries if summary_day == day])
        if scope == "periods" else [],
        trend=[
            ActivityTrendDay(date=trend_day, steps=values[STEPS].value, exercise_minutes=values[EXERCISE].value,
                             workout_count=counts.get(trend_day, 0))
            for trend_day, values in daily.items() if trend_day >= month_start
        ] if scope == "periods" else [],
        training_load=_training_load(session, end, source) if scope == "periods" else None,
        recovery=load_indicator(_training_load(session, day, source)) if include_recovery else None,
    )


def _statistic(attributes, activity_position):
    metric, unit = attributes.get("type", ""), attributes.get("unit", "")
    if not STATISTIC_TYPE.fullmatch(metric) or not UNIT.fullmatch(unit):
        return None
    values = {}
    for key in ("sum", "average", "minimum", "maximum"):
        value = stored_number(attributes.get(key))
        if value is not None:
            values[key] = value
    return WorkoutStatistic(activity_position=activity_position, type=metric, unit=unit, values=values) if values else None


def _workout_statistics(session, ids):
    statistics = defaultdict(list)
    for workout_id, kind, position, details in session.execute(
        select(WorkoutChild.workout_id, WorkoutChild.kind, WorkoutChild.position, WorkoutChild.details)
        .where(WorkoutChild.workout_id.in_(ids), WorkoutChild.kind.in_(("WorkoutStatistics", "WorkoutActivity")))
        .order_by(WorkoutChild.kind.desc(), WorkoutChild.position)
    ):
        if kind == "WorkoutStatistics":
            records = [(None, details["attributes"])]
        else:
            records = [(position, child["attributes"]) for child in details["children"]
                       if child["kind"] == "WorkoutStatistics"]
        for activity_position, attributes in records:
            statistic = _statistic(attributes, activity_position)
            if statistic is not None:
                statistics[workout_id].append(statistic)
    return statistics


def _workout_efforts(session, ids):
    efforts = defaultdict(lambda: defaultdict(set))
    rows = latest_observations(tuple(EFFORT_TYPES)).add_columns(Source.device).join_from(
        Observation, Source, Source.id == Observation.source_id,
    ).where(Observation.workout_id.in_(ids))
    for row in session.execute(rows):
        value = stored_number(row.value)
        if value is not None and value >= 0:
            efforts[row.workout_id][EFFORT_TYPES[row.metric_type], value].add(device_family(row.device))
    return {
        workout_id: [WorkoutEffort(kind=kind, value=value, devices=sorted(devices))
                     for (kind, value), devices in sorted(evidence.items(), key=lambda entry: (
                         entry[0][0] == "estimated", entry[0][1],
                     ))]
        for workout_id, evidence in efforts.items()
    }


def _training_load(session, end, source):
    prior_start, _ = load_dates(end)
    bounds = _utc_midnight(prior_start, ZONE), _utc_midnight(end, ZONE)
    query = select(Workout, Source.device).join(Source).where(*_workout_filters(bounds, source))
    rows = session.execute(query.order_by(Workout.start_at, Workout.id)).all()
    if not rows:
        return training_load([], end, source)

    ids = [workout.id for workout, _ in rows]
    efforts = _workout_efforts(session, ids)
    groups = defaultdict(list)
    for workout_id, details in session.execute(select(WorkoutChild.workout_id, WorkoutChild.details).where(
        WorkoutChild.workout_id.in_(ids), WorkoutChild.kind == "WorkoutZoneGroup",
    )):
        if details["attributes"].get("type") == HEART_RATE:
            groups[workout_id].append(details)

    workouts = []
    for workout, device in rows:
        seconds = recorded_seconds(workout.duration, workout.duration_unit)
        elapsed = Decimal(str((workout.end_at - workout.start_at).total_seconds()))
        if seconds is not None and seconds > elapsed:
            seconds = None
        workout_groups = groups.get(workout.id, ())
        zones = heart_zones(None, workout_groups[0], seconds).zones if len(workout_groups) == 1 else []
        workouts.append(LoadWorkout(
            day=workout.start_at.astimezone(ZONE).date(), device=device_family(device), seconds=seconds,
            efforts=efforts.get(workout.id, []), zones=zones,
        ))
    return training_load(workouts, end, source)


def workout_history(session, bounds, source, cursor, limit):
    query = select(Workout, Source.device).join(Source).where(*_workout_filters(bounds, source))
    if cursor is not None:
        query = query.where(tuple_(Workout.start_at, Workout.id) < cursor)
    rows = session.execute(query.order_by(Workout.start_at.desc(), Workout.id.desc()).limit(limit + 1)).all()
    ids = [workout.id for workout, _ in rows[:limit]]
    statistics = _workout_statistics(session, ids) if ids else {}
    efforts = _workout_efforts(session, ids) if ids else {}
    workouts = []
    for workout, device in rows[:limit]:
        duration = stored_number(workout.duration)
        workouts.append(WorkoutSession(
            id=workout.id, activity_type=workout.activity_type,
            start_at=workout.start_at.astimezone(UTC), end_at=workout.end_at.astimezone(UTC),
            device=device_family(device), duration=duration if duration is not None and duration >= 0 else None,
            duration_unit=workout.duration_unit if UNIT.fullmatch(workout.duration_unit or "") else None,
            elapsed_seconds=(workout.end_at - workout.start_at).total_seconds(),
            statistics=statistics.get(workout.id, []), efforts=efforts.get(workout.id, []),
        ))
    next_cursor = None
    if len(rows) > limit:
        last = workouts[-1]
        next_cursor = ObservationCursor(start_at=last.start_at, id=last.id)
    return WorkoutHistory(workouts=workouts, next_cursor=next_cursor)
