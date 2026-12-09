from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import Date, cast, func, select, tuple_
from sqlalchemy.orm import aliased

from backend.app.ingestion.normalization import SCALES, UNITS
from backend.app.models import Observation, ObservationRevision
from backend.app.schemas.metrics import DailyCoverage, Metric, MetricCoverage


MAX_DAYS = 31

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
        return tuple(datetime.combine(day, time.min, zone).astimezone(UTC)
                     for day in (window.start_date, window.end_date))
    except OverflowError:
        raise ValueError("Date bounds are outside the supported range") from None


def observation_page(metric_id, bounds, cursor, limit):
    revision = aliased(ObservationRevision)
    latest = (select(revision.id).where(revision.observation_id == Observation.id)
              .order_by(revision.revision_number.desc()).limit(1).scalar_subquery())
    query = select(
        Observation.id, Observation.start_at, Observation.end_at, Observation.source_id,
        ObservationRevision.details["canonical_value"].as_string().label("value"),
    ).join(ObservationRevision, ObservationRevision.id == latest).where(
        Observation.metric_type == metric_id,
        Observation.start_at >= bounds[0],
        Observation.start_at < bounds[1],
    )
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
