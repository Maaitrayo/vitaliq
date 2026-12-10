from collections import defaultdict
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from statistics import mean
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import Date, cast, func, select, true, tuple_

from backend.app.analytics.heart import (
    BASELINE_DAYS, HEART_RATE, HEART_UNITS, daily_heart_series, recorded_workout_zone_groups,
)
from backend.app.ingestion.normalization import NUMBER, SCALES, UNITS
from backend.app.models import Observation, ObservationRevision, Workout, WorkoutChild
from backend.app.schemas.metrics import (
    DailyCoverage, HeartReport, HeartSeries, HeartZone, HeartZoneGroup, Metric, MetricCoverage,
    WorkoutHeartCoverage, WorkoutHeartRate,
)


MAX_DAYS = 31
REPORT_TIME_ZONE = "Asia/Kolkata"
RUNNING = "HKWorkoutActivityTypeRunning"

METRICS = {
    key: Metric(id=key, value_kind="category" if unit is None else "decimal",
                unit=SCALES[unit][0] if unit in SCALES else unit)
    for key, unit in sorted(UNITS.items())
}


def window_bounds(window):
    days = (window.end_date - window.start_date).days
    if not 1 <= days <= MAX_DAYS:
        raise ValueError("Date window must span 1 to 31 local days")
    try:
        zone = ZoneInfo(window.timezone)
    except (ValueError, ZoneInfoNotFoundError):
        raise ValueError("Unknown IANA time zone") from None
    try:
        return tuple(_utc_midnight(day, zone) for day in (window.start_date, window.end_date))
    except OverflowError:
        raise ValueError("Date bounds are outside the supported range") from None


def _utc_midnight(day, zone):
    return datetime.combine(day, time.min, zone).astimezone(UTC)


def _latest_observations(metric_ids, bounds):
    latest = (select(ObservationRevision.details["canonical_value"].as_string().label("value"))
              .where(ObservationRevision.observation_id == Observation.id)
              .order_by(ObservationRevision.revision_number.desc()).limit(1).lateral())
    return select(
        Observation.id, Observation.start_at, Observation.end_at, Observation.source_id,
        Observation.metric_type, Observation.workout_id, latest.c.value,
    ).join(latest, true()).where(
        Observation.metric_type.in_(metric_ids),
        Observation.start_at >= bounds[0],
        Observation.start_at < bounds[1],
    )


def observation_page(metric_id, bounds, cursor, limit):
    query = _latest_observations((metric_id,), bounds)
    if cursor is not None:
        query = query.where(tuple_(Observation.start_at, Observation.id) > cursor)
    return query.order_by(Observation.start_at, Observation.id).limit(limit + 1)


def daily_counts(metric_ids, bounds, timezone):
    day = cast(func.timezone(timezone, Observation.start_at), Date)
    return select(Observation.metric_type, day, func.count()).where(
        Observation.metric_type.in_(metric_ids),
        Observation.start_at >= bounds[0],
        Observation.start_at < bounds[1],
    ).group_by(Observation.metric_type, day)


def coverage(metric_ids, window, rows):
    counts = {(metric, day): count for metric, day, count in rows}
    days = [window.start_date + timedelta(days=offset)
            for offset in range((window.end_date - window.start_date).days)]
    result = []
    for metric in metric_ids:
        buckets = []
        for day in days:
            count = counts.get((metric, day), 0)
            buckets.append(DailyCoverage(date=day, sample_count=count,
                                         null_reason=None if count else "no_observations"))
        result.append(MetricCoverage(metric=METRICS[metric], days=buckets))
    return result


def _nonnegative_number(raw):
    if not isinstance(raw, str) or len(raw) > 128 or not NUMBER.fullmatch(raw):
        return None
    try:
        number = Decimal(raw)
    except InvalidOperation:
        return None
    return number if number >= 0 and abs(number.as_tuple().exponent) <= 128 else None


def _seconds(raw, unit):
    number = _nonnegative_number(raw)
    if number is None or unit not in ("s", "min"):
        return None
    return number * 60 if unit == "min" else number


def _heart_zones(activity_position, group, scope_seconds):
    invalid = HeartZoneGroup(activity_position=activity_position, zones=[], reason="invalid_zone_definition")
    if group["attributes"].get("unit") != HEART_UNITS[HEART_RATE] or not group["children"]:
        return invalid

    zones = []
    last_position = len(group["children"]) - 1
    for position, child in enumerate(group["children"]):
        attrs = child["attributes"]
        minimum = _nonnegative_number(attrs.get("minimum"))
        maximum = _nonnegative_number(attrs.get("maximum"))
        if (child["kind"] != "WorkoutZone" or
                minimum is None and (position != 0 or "minimum" in attrs) or
                maximum is None and (position != last_position or "maximum" in attrs) or
                minimum is not None and maximum is not None and minimum >= maximum or
                minimum is None and maximum is None or
                zones and minimum != zones[-1].maximum):
            return invalid
        seconds = _seconds(attrs.get("duration"), attrs.get("durationUnit"))
        if seconds is None:
            return HeartZoneGroup(activity_position=activity_position, zones=[],
                                  reason="insufficient_interval_coverage")
        zones.append(HeartZone(minimum=minimum, maximum=maximum, seconds=seconds))

    total = sum(zone.seconds for zone in zones)
    if scope_seconds is None or not 0 < total <= scope_seconds:
        return HeartZoneGroup(activity_position=activity_position, zones=[],
                              reason="insufficient_interval_coverage")
    return HeartZoneGroup(activity_position=activity_position, zones=zones,
                          covered_seconds=total, scope_seconds=scope_seconds)


def heart_report(session, window, bounds):
    zone = ZoneInfo(window.timezone)
    history_ordinal = window.start_date.toordinal() - BASELINE_DAYS
    history_start = (_utc_midnight(date.fromordinal(history_ordinal), zone)
                     if history_ordinal > 1 else datetime.min.replace(tzinfo=UTC))
    rows = session.execute(_latest_observations(tuple(HEART_UNITS), (history_start, bounds[1])))
    observations = defaultdict(list)
    linked_heart_rate = defaultdict(list)
    for row in rows:
        observations[row.metric_type].append((row.start_at, row.source_id, row.value))
        if row.metric_type == HEART_RATE and row.workout_id is not None and row.start_at >= bounds[0]:
            linked_heart_rate[row.workout_id].append(row)

    workout_filter = (Workout.start_at >= bounds[0], Workout.start_at < bounds[1])
    workouts = session.scalars(select(Workout).where(*workout_filter).order_by(Workout.start_at.desc(), Workout.id))
    children = defaultdict(list)
    for workout_id, kind, position, details in session.execute(
        select(WorkoutChild.workout_id, WorkoutChild.kind, WorkoutChild.position, WorkoutChild.details)
        .join(Workout).where(*workout_filter, WorkoutChild.kind.in_(("WorkoutZoneGroup", "WorkoutActivity")))
        .order_by(WorkoutChild.kind, WorkoutChild.position)
    ):
        children[workout_id].append((kind, position, details))

    workout_reports = []
    for workout in workouts:
        recorded_children = children[workout.id]
        activity_attributes = {pos: detail["attributes"] for kind, pos, detail in recorded_children
                               if kind == "WorkoutActivity"}
        groups = []
        for position, group in recorded_workout_zone_groups(recorded_children):
            if group["attributes"].get("type") != HEART_RATE:
                continue
            if position is None:
                scope = _seconds(workout.duration, workout.duration_unit)
            else:
                attrs = activity_attributes[position]
                scope = _seconds(attrs.get("duration"), attrs.get("durationUnit"))
            if scope is not None:
                scope = min(scope, Decimal(str((workout.end_at - workout.start_at).total_seconds())))
            groups.append(_heart_zones(position, group, scope))

        running = defaultdict(list)
        if workout.activity_type == RUNNING:
            for sample in linked_heart_rate[workout.id]:
                if workout.start_at <= sample.start_at < workout.end_at and sample.end_at <= workout.end_at:
                    running[sample.source_id].append(Decimal(sample.value))
        workout_reports.append(WorkoutHeartCoverage(
            id=workout.id, date=workout.start_at.astimezone(zone).date(), activity_type=workout.activity_type,
            running_heart_rate=[WorkoutHeartRate(source_id=source, value=mean(values), sample_count=len(values))
                                for source, values in sorted(running.items())],
            zone_groups=groups,
        ))

    return HeartReport(window=window, metrics=[
        HeartSeries(metric=METRICS[metric], days=daily_heart_series(
            metric, observations[metric], window.start_date, window.end_date, zone,
        )) for metric in HEART_UNITS
    ], workouts=workout_reports)
