"""Reconcile published Apple Health sleep classifications on an elapsed-time timeline."""

from bisect import bisect_right
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from itertools import groupby
from statistics import pstdev
from zoneinfo import ZoneInfo


class SleepState(StrEnum):
    CORE = "core"
    DEEP = "deep"
    REM = "rem"
    ASLEEP_UNSPECIFIED = "asleep_unspecified"
    ASLEEP_STAGE_CONFLICT = "asleep_stage_conflict"
    AWAKE = "awake"
    AWAKE_ASLEEP_CONFLICT = "awake_asleep_conflict"
    UNKNOWN = "unknown"
    UNOBSERVED = "unobserved"
    IN_BED = "in_bed"


class EpisodeKind(StrEnum):
    NIGHT = "night"
    NAP = "nap"
    OTHER_OVERNIGHT = "other_overnight"


STAGES = {SleepState.CORE, SleepState.DEEP, SleepState.REM}
ASLEEP = STAGES | {SleepState.ASLEEP_UNSPECIFIED, SleepState.ASLEEP_STAGE_CONFLICT}
CLASSIFIED = ASLEEP | {SleepState.AWAKE}
CATEGORY_STATES = {
    f"HKCategoryValueSleepAnalysis{suffix}": state
    for suffix, state in {
        "AsleepCore": SleepState.CORE,
        "AsleepDeep": SleepState.DEEP,
        "AsleepREM": SleepState.REM,
        "Asleep": SleepState.ASLEEP_UNSPECIFIED,
        "AsleepUnspecified": SleepState.ASLEEP_UNSPECIFIED,
        "Awake": SleepState.AWAKE,
        "InBed": SleepState.IN_BED,
    }.items()
}
EPISODE_GAP = timedelta(minutes=90)
TREND_DAYS = 7
MIN_CONSISTENCY_NIGHTS = 3


@dataclass(frozen=True)
class SleepSegment:
    start_at: datetime
    end_at: datetime
    state: SleepState
    source_ids: tuple[int, ...]
    in_bed: bool
    conflicting_labels: tuple[SleepState, ...]

    @property
    def duration(self) -> timedelta:
        return self.end_at - self.start_at


@dataclass(frozen=True)
class SleepEpisode:
    wake_date: date
    kind: EpisodeKind
    sleep_start_at: datetime
    wake_at: datetime
    duration_by_state: dict[SleepState, timedelta]
    asleep_duration: timedelta
    in_bed_duration: timedelta | None
    efficiency: float | None
    efficiency_null_reason: str | None


@dataclass(frozen=True)
class SleepReconciliation:
    segments: tuple[SleepSegment, ...]
    episodes: tuple[SleepEpisode, ...]


@dataclass(frozen=True)
class SleepTrend:
    start_date: date
    observed_nights: int
    onset_spread_seconds: float | None
    wake_spread_seconds: float | None
    shortfall_nights: int
    shortfall_seconds: float | None
    shortfall_null_reason: str | None


def sleep_trend(
    primary_nights: dict[date, SleepEpisode],
    day: date,
    timezone: ZoneInfo,
    target_minutes: int | None,
) -> SleepTrend:
    start = date.fromordinal(max(1, day.toordinal() - TREND_DAYS + 1))
    nights = [
        night for ordinal in range(start.toordinal(), day.toordinal() + 1)
        if (night := primary_nights.get(date.fromordinal(ordinal))) is not None
    ]
    onset_spread = wake_spread = None
    if len(nights) >= MIN_CONSISTENCY_NIGHTS:
        onsets, wakes = [], []
        for night in nights:
            midnight = datetime.combine(night.wake_date, time.min, tzinfo=timezone)
            onsets.append((night.sleep_start_at.astimezone(timezone) - midnight).total_seconds())
            wakes.append((night.wake_at.astimezone(timezone) - midnight).total_seconds())
        onset_spread, wake_spread = pstdev(onsets), pstdev(wakes)

    qualified = [night for night in nights if night.duration_by_state.keys() <= CLASSIFIED]
    shortfall = None
    reason = "target_not_set"
    if target_minutes is not None:
        reason = "insufficient_coverage"
        if qualified:
            shortfall = sum(
                max(0.0, target_minutes * 60 - night.asleep_duration.total_seconds())
                for night in qualified
            )
            reason = None
    return SleepTrend(start, len(nights), onset_spread, wake_spread, len(qualified), shortfall, reason)


def _resolve_segment(start, end, active, priority):
    classified = [(source, state) for source, state in active if state in CLASSIFIED]
    labels = {state for _, state in classified}
    conflicting = len(labels & STAGES) > 1 or (
        SleepState.AWAKE in labels and bool(labels & ASLEEP)
    )
    in_bed = any(state == SleepState.IN_BED for _, state in active)
    if classified:
        preferred = min(priority.get(source, len(priority)) for source, _ in classified)
        winners = {
            state for source, state in classified
            if priority.get(source, len(priority)) == preferred
        }
        stages = winners & STAGES
        if SleepState.AWAKE in winners:
            state = SleepState.AWAKE_ASLEEP_CONFLICT if winners & ASLEEP else SleepState.AWAKE
        elif len(stages) > 1:
            state = SleepState.ASLEEP_STAGE_CONFLICT
        elif stages:
            state, = stages
        else:
            state = SleepState.ASLEEP_UNSPECIFIED
    elif any(label == SleepState.UNKNOWN for _, label in active):
        state = SleepState.UNKNOWN
    else:
        state = SleepState.IN_BED if in_bed else SleepState.UNOBSERVED
    return SleepSegment(
        start, end, state, tuple(sorted({source for source, _ in active})), in_bed,
        tuple(sorted(labels)) if conflicting else (),
    )


def _segments(observations, priority):
    events = defaultdict(Counter)
    for start, end, source, value in observations:
        if start.utcoffset() is None or end.utcoffset() is None:
            raise ValueError("Sleep observation timestamps must include a UTC offset")
        start, end = start.astimezone(UTC), end.astimezone(UTC)
        if end < start:
            raise ValueError("Sleep observation end must follow its start")
        if start == end:
            continue
        key = source, CATEGORY_STATES.get(value, SleepState.UNKNOWN)
        events[start][key] += 1
        events[end][key] -= 1

    active = Counter()
    previous = None
    for instant in sorted(events):
        if previous is not None:
            yield _resolve_segment(previous, instant, active, priority)
        for key, change in events[instant].items():
            active[key] += change
            if not active[key]:
                del active[key]
        previous = instant


def _episode_ranges(segments):
    first = last = None
    for index, segment in enumerate(segments):
        if segment.state not in ASLEEP:
            continue
        if last is None:
            first = index
        elif segment.start_at - segments[last].end_at > EPISODE_GAP:
            yield first, last
            first = index
        last = index
    if last is not None:
        yield first, last


def _bed_windows(segments):
    for in_bed, group in groupby(segments, key=lambda segment: segment.in_bed):
        if in_bed:
            window = tuple(group)
            yield (
                window[0].start_at,
                window[-1].end_at,
                sum((part.duration for part in window if part.state in ASLEEP), timedelta()),
                all(part.state in CLASSIFIED for part in window),
            )


def reconcile_sleep(
    observations: Iterable[tuple[datetime, datetime, int, str]],
    timezone: ZoneInfo,
    source_priority: Sequence[int] = (),
) -> SleepReconciliation:
    """Summarize latest published (start_at, end_at, source_id, category) values.

    List preferred sources first. Supply complete episodes and in-bed windows
    before filtering by wake date. Segment and episode timestamps are UTC.
    """
    priority = {source: index for index, source in enumerate(dict.fromkeys(source_priority))}
    segments = tuple(_segments(observations, priority))
    bed_windows = list(_bed_windows(segments))
    bed_starts = [start for start, _, _, _ in bed_windows]
    episodes = []
    overnight_by_date = defaultdict(list)
    for first, last in _episode_ranges(segments):
        start, wake = segments[first].start_at, segments[last].end_at
        local_start, local_wake = start.astimezone(timezone), wake.astimezone(timezone)
        wake_date = local_wake.date()
        daytime = (
            local_start.date() == wake_date
            and local_start.time() >= time(9)
            and local_wake.time() <= time(18)
        )
        durations = defaultdict(timedelta)
        for segment in segments[first:last + 1]:
            durations[segment.state] += segment.duration
        asleep = sum((durations[state] for state in durations.keys() & ASLEEP), timedelta())

        in_bed = efficiency = None
        reason = "missing_in_bed"
        bed_index = bisect_right(bed_starts, start) - 1
        if bed_index >= 0:
            bed_start, bed_end, bed_asleep, covered = bed_windows[bed_index]
            if bed_end >= wake:
                if bed_asleep != asleep:
                    reason = "shared_in_bed_window"
                else:
                    in_bed = bed_end - bed_start
                    reason = "incomplete_sleep_wake_coverage"
                    if covered:
                        efficiency = asleep / in_bed
                        reason = None

        if not daytime:
            overnight_by_date[wake_date].append(len(episodes))
        episodes.append(SleepEpisode(
            wake_date, EpisodeKind.NAP if daytime else EpisodeKind.OTHER_OVERNIGHT,
            start, wake, dict(durations), asleep, in_bed, efficiency, reason,
        ))

    for indices in overnight_by_date.values():
        primary = max(indices, key=lambda index: episodes[index].asleep_duration)
        episodes[primary] = replace(episodes[primary], kind=EpisodeKind.NIGHT)
    return SleepReconciliation(segments, tuple(episodes))
