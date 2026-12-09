"""Daily summaries and prior-only baselines for published heart observations."""

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from statistics import mean, median
from zoneinfo import ZoneInfo

from backend.app.ingestion.normalization import UNITS


HEART_RATE = "HKQuantityTypeIdentifierHeartRate"
SDNN = "HKQuantityTypeIdentifierHeartRateVariabilitySDNN"
HEART_UNITS = {
    metric: UNITS[metric]
    for metric in (
        HEART_RATE,
        "HKQuantityTypeIdentifierRestingHeartRate",
        "HKQuantityTypeIdentifierWalkingHeartRateAverage",
        SDNN,
        "HKQuantityTypeIdentifierVO2Max",
    )
}
BASELINE_DAYS = 28
MIN_BASELINE_DAYS = 7


@dataclass(frozen=True)
class HeartDay:
    date: date
    source_id: int
    local_hour: int | None
    value: Decimal | None
    sample_count: int
    baseline_start: date
    baseline_days: int
    baseline_median: Decimal | None
    baseline_mad: Decimal | None
    standardized_deviation: Decimal | None
    null_reason: str | None
    deviation_null_reason: str | None


def daily_heart_series(
    metric_id: str,
    observations: Iterable[tuple[datetime, int, str]],
    start_date: date,
    end_date: date,
    timezone: ZoneInfo,
) -> list[HeartDay]:
    """Summarize latest canonical values supplied as (start_at, source_id, value).

    Supply observations for the requested local dates and the preceding 28 days.
    The result includes every requested day for each source/hour seen in that span.
    """
    if metric_id not in HEART_UNITS:
        raise ValueError("Unsupported heart metric")
    if start_date >= end_date:
        raise ValueError("Heart series end date must follow its start date")

    start = start_date.toordinal()
    end = end_date.toordinal()
    first_reference_day = max(1, start - BASELINE_DAYS)
    buckets = defaultdict(lambda: defaultdict(list))
    for start_at, source_id, value in observations:
        if start_at.utcoffset() is None:
            raise ValueError("Heart observation timestamp must include a UTC offset")
        local = start_at.astimezone(timezone)
        day = local.date().toordinal()
        if first_reference_day <= day < end:
            hour = local.hour if metric_id == SDNN else None
            buckets[source_id, hour][day].append(Decimal(value))

    aggregate = mean if metric_id == HEART_RATE else median
    series = []
    for (source_id, hour), days in sorted(buckets.items()):
        values = {day: aggregate(samples) for day, samples in days.items()}
        for day in range(start, end):
            reference_start = max(1, day - BASELINE_DAYS)
            history = [values[prior] for prior in range(reference_start, day) if prior in values]
            value = values.get(day)
            center = spread = deviation = None
            if len(history) >= MIN_BASELINE_DAYS:
                center = median(history)
                spread = median(abs(prior - center) for prior in history)

            null_reason = None if value is not None else "no_observations"
            deviation_reason = null_reason
            if value is not None:
                if center is None:
                    deviation_reason = "insufficient_history"
                elif spread == 0:
                    deviation_reason = "zero_baseline_spread"
                else:
                    deviation = (value - center) / (Decimal("1.4826") * spread)

            series.append(HeartDay(
                date=date.fromordinal(day), source_id=source_id, local_hour=hour,
                value=value, sample_count=len(days.get(day, ())),
                baseline_start=date.fromordinal(reference_start), baseline_days=len(history),
                baseline_median=center, baseline_mad=spread, standardized_deviation=deviation,
                null_reason=null_reason, deviation_null_reason=deviation_reason,
            ))
    return series


def recorded_workout_zone_groups(
    children: Iterable[tuple[str, int, dict]],
) -> Iterator[tuple[int | None, dict]]:
    """Yield stored zone groups with their activity position, or None for workout scope."""
    for kind, position, details in children:
        if kind == "WorkoutZoneGroup":
            yield None, {"kind": kind, **details}
        elif kind == "WorkoutActivity":
            for child in details["children"]:
                if child["kind"] == "WorkoutZoneGroup":
                    yield position, child
