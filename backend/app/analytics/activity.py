"""Reconcile daily activity from latest published Apple Health observations."""

import re
from bisect import bisect_left
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from backend.app.ingestion.normalization import SCALES, UNITS


STEPS = "HKQuantityTypeIdentifierStepCount"
DISTANCE = "HKQuantityTypeIdentifierDistanceWalkingRunning"
ACTIVE_ENERGY = "HKQuantityTypeIdentifierActiveEnergyBurned"
BASAL_ENERGY = "HKQuantityTypeIdentifierBasalEnergyBurned"
EXERCISE = "HKQuantityTypeIdentifierAppleExerciseTime"
STAND_TIME = "HKQuantityTypeIdentifierAppleStandTime"
STAND_HOUR = "HKCategoryTypeIdentifierAppleStandHour"
ACTIVITY_UNITS = {
    metric: SCALES.get(UNITS[metric], (UNITS[metric], 0))[0]
    for metric in (STEPS, DISTANCE, ACTIVE_ENERGY, BASAL_ENERGY, EXERCISE, STAND_TIME)
}
ACTIVITY_UNITS[STAND_HOUR] = "h"
RING_FIELDS = {
    ACTIVE_ENERGY: "activeEnergyBurned",
    EXERCISE: "appleExerciseTime",
    STAND_HOUR: "appleStandHours",
}
STAND_VALUES = {
    "HKCategoryValueAppleStandHourStood": Decimal(1),
    "HKCategoryValueAppleStandHourIdle": Decimal(0),
}
DEVICE_HARDWARE = re.compile(r"(?:^|,)\s*hardware:\s*(Watch|iPhone)\d")
SOURCE_PRIORITY = {"watch": 0, "iphone": 1, "other": 2}
DAY = timedelta(days=1)
HOUR = timedelta(hours=1)


@dataclass(frozen=True)
class ActivityObservation:
    metric_id: str
    start_at: datetime
    end_at: datetime
    source_id: int
    value: str


@dataclass(frozen=True)
class RingCheck:
    values: tuple[Decimal, ...]
    status: str
    difference: Decimal | None = None


@dataclass(frozen=True)
class ActivityMeasure:
    unit: str
    value: Decimal | None
    accepted_count: int
    observed_duration: timedelta | None
    flags: tuple[str, ...]
    ring_check: RingCheck | None


@dataclass(frozen=True)
class _Interval:
    start: datetime
    end: datetime
    value: Decimal
    priority: int
    source_id: int

    @property
    def duration(self) -> timedelta:
        return self.end - self.start


def device_family(device: str | None) -> str:
    hardware = DEVICE_HARDWARE.search(device or "")
    return hardware.group(1).lower() if hardware else "other"


def _nonnegative(value: str) -> Decimal | None:
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if number.is_finite() and number >= 0 and abs(number.as_tuple().exponent) <= 256:
        return number
    return None


def _ring_check(
    field: str, summaries: Iterable[Mapping[str, str]], value: Decimal | None,
) -> RingCheck:
    values = set()
    problems = set()
    for summary in summaries:
        if field not in summary:
            continue
        if field == RING_FIELDS[ACTIVE_ENERGY] and summary.get("activeEnergyBurnedUnit") != "kcal":
            problems.add("unsupported_ring_unit")
            continue
        number = _nonnegative(summary[field])
        if number is None:
            problems.add("invalid_ring_value")
        else:
            values.add(number)

    recorded = tuple(sorted(values))
    if len(recorded) > 1:
        return RingCheck(recorded, "conflicting_ring_values")
    if problems:
        return RingCheck(recorded, sorted(problems)[0])
    if not recorded:
        return RingCheck(recorded, "missing_ring_value")
    if value is None:
        return RingCheck(recorded, "missing_interval_value")
    difference = value - recorded[0]
    return RingCheck(recorded, "discrepancy" if difference else "agreement", difference)


def _interval_total(
    intervals: list[_Interval], flags: set[str],
) -> tuple[Decimal | None, int, timedelta]:
    accepted = []
    for interval in sorted(
        (item for item in intervals if item.start < item.end),
        key=lambda item: (item.priority, item.duration, item.source_id, item.start, item.value),
    ):
        start, end = interval.start, interval.end
        left = bisect_left(accepted, start, key=lambda item: item.start)
        if left and accepted[left - 1].end > start:
            left -= 1
        right = bisect_left(accepted, end, lo=left, key=lambda item: item.start)
        if left == right:
            accepted.insert(left, interval)
            continue

        overlaps = accepted[left:right]
        coverage = sum((min(end, item.end) - max(start, item.start) for item in overlaps), timedelta())
        if coverage < interval.duration:
            flags.add("partial_overlap")
        if any(item.priority == interval.priority and (item.start, item.end, item.value)
               != (start, end, interval.value) for item in overlaps):
            flags.add("conflicting_overlap")

    if accepted:
        return (sum((item.value for item in accepted), Decimal(0)), len(accepted),
                sum((item.duration for item in accepted), timedelta()))
    points = {item.start for item in intervals}
    return (Decimal(0) if points else None), len(points), timedelta()


def _stand_total(
    intervals: list[_Interval], timezone: ZoneInfo, flags: set[str],
) -> tuple[Decimal | None, int, None]:
    hours = defaultdict(list)
    for interval in intervals:
        local = interval.start.astimezone(timezone)
        hours[local.hour, local.fold].append(interval)

    total = Decimal(0)
    for evidence in hours.values():
        winner = min(evidence, key=lambda item: (item.priority, item.value))
        if any(item.value != winner.value for item in evidence):
            flags.add("conflicting_stand_hour")
        total += winner.value
    return (total if hours else None), len(hours), None


def reconcile_activity(
    observations: Iterable[ActivityObservation],
    summaries: Iterable[tuple[date, Mapping[str, str]]],
    start_date: date,
    end_date: date,
    timezone: ZoneInfo,
    source_devices: Mapping[int, str | None],
) -> dict[date, dict[str, ActivityMeasure]]:
    """Return each requested local date and metric, using an exclusive end date.

    Supply latest canonical observations overlapping the date window, including
    records that start earlier. Summaries use their imported date components.
    """
    if start_date >= end_date:
        raise ValueError("Activity end date must follow its start date")

    source_ranks = {source: SOURCE_PRIORITY[device_family(device)] for source, device in source_devices.items()}
    intervals = defaultdict(list)
    flags = defaultdict(set)
    for observation in observations:
        metric = observation.metric_id
        if metric not in ACTIVITY_UNITS:
            continue
        start, end = observation.start_at, observation.end_at
        if start.utcoffset() is None or end.utcoffset() is None:
            raise ValueError("Activity observation timestamps must include a UTC offset")
        start, end = start.astimezone(UTC), end.astimezone(UTC)
        if end < start:
            raise ValueError("Activity observation end must follow its start")
        day = start.astimezone(timezone).date()
        last = (end - datetime.resolution).astimezone(timezone).date() if end > start else day
        if metric != STAND_HOUR and day != last:
            for ordinal in range(max(day, start_date).toordinal(),
                                 min(last.toordinal() + 1, end_date.toordinal())):
                flags[date.fromordinal(ordinal), metric].add("cross_midnight")
            continue
        if not start_date <= day < end_date:
            continue
        key = day, metric
        value = (STAND_VALUES.get(observation.value) if metric == STAND_HOUR
                 else _nonnegative(observation.value))
        if value is None:
            flags[key].add("invalid_observation_value")
        elif start == end and metric != STAND_HOUR and value:
            flags[key].add("zero_duration")
        else:
            rank = source_ranks.get(observation.source_id, SOURCE_PRIORITY["other"])
            intervals[key].append(_Interval(start, end, value, rank, observation.source_id))

    ring_summaries = defaultdict(list)
    for day, summary in summaries:
        ring_summaries[day].append(summary)

    days = {}
    day = start_date
    while day < end_date:
        next_day = day + DAY
        day_duration = (datetime.combine(next_day, time.min, timezone).astimezone(UTC)
                        - datetime.combine(day, time.min, timezone).astimezone(UTC))
        measures = {}
        for metric, unit in ACTIVITY_UNITS.items():
            key = day, metric
            notes = flags[key]
            if metric == STAND_HOUR:
                value, count, duration = _stand_total(intervals[key], timezone, notes)
                partial = count * HOUR < day_duration
            else:
                value, count, duration = _interval_total(intervals[key], notes)
                partial = duration < day_duration
            if value is None:
                notes.add("no_accepted_observations")
            elif partial:
                notes.add("partial_day")
            ring = (_ring_check(RING_FIELDS[metric], ring_summaries[day], value)
                    if metric in RING_FIELDS else None)
            measures[metric] = ActivityMeasure(unit, value, count, duration, tuple(sorted(notes)), ring)
        days[day] = measures
        day = next_day
    return days
