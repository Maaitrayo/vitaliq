from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from backend.app.analytics.sleep import EpisodeKind, SleepState, reconcile_sleep, sleep_trend
from backend.app.ingestion.normalization import normalize_record


KOLKATA = ZoneInfo("Asia/Kolkata")
NEW_YORK = ZoneInfo("America/New_York")
UTC_ZONE = ZoneInfo("UTC")
PREFIX = "HKCategoryValueSleepAnalysis"


def interval(day, start_hour, end_hour, category, source=1):
    start = datetime(2026, 12, day, tzinfo=KOLKATA)
    return (
        start + timedelta(hours=start_hour),
        start + timedelta(hours=end_hour),
        source,
        PREFIX + category,
    )


def test_published_category_crosses_midnight_in_reporting_zone():
    start, end, source, value = interval(4, 23, 29, "AsleepCore")
    record = normalize_record({
        "type": "HKCategoryTypeIdentifierSleepAnalysis",
        "sourceName": "Synthetic watch",
        "startDate": start.strftime("%Y-%m-%d %H:%M:%S %z"),
        "endDate": end.strftime("%Y-%m-%d %H:%M:%S %z"),
        "value": value,
    })
    observation = record["observation"]
    result = reconcile_sleep([
        (
            observation["start_at"], observation["end_at"], source,
            record["revision"]["details"]["canonical_value"],
        ),
    ], KOLKATA)
    night, = result.episodes
    assert night.wake_at.date() == date(2026, 12, 4)
    assert night.wake_date == date(2026, 12, 5)
    assert night.kind == EpisodeKind.NIGHT
    assert night.duration_by_state == {SleepState.CORE: timedelta(hours=6)}
    assert night.in_bed_duration is None
    assert night.efficiency is None
    assert night.efficiency_null_reason == "missing_in_bed"


@pytest.mark.parametrize(("start", "end", "elapsed"), [
    (datetime(2026, 3, 8, 0), datetime(2026, 3, 8, 5), timedelta(hours=4)),
    (datetime(2026, 11, 1, 0), datetime(2026, 11, 1, 5), timedelta(hours=6)),
    (datetime(2026, 11, 1, 1, 30), datetime(2026, 11, 1, 1, 30, fold=1), timedelta(hours=1)),
])
def test_duration_uses_elapsed_time_across_dst(start, end, elapsed):
    result = reconcile_sleep([
        (start.replace(tzinfo=NEW_YORK), end.replace(tzinfo=NEW_YORK), 1, PREFIX + "Asleep"),
    ], NEW_YORK)
    night, = result.episodes
    assert night.wake_date == end.date()
    assert night.asleep_duration == elapsed
    assert night.duration_by_state == {SleepState.ASLEEP_UNSPECIFIED: elapsed}


def test_overlaps_are_reconciled_without_double_counting_minutes():
    generic = interval(4, 22, 29, "AsleepUnspecified")
    rows = [
        generic, generic,
        interval(4, 22, 28, "Asleep", source=2),
        interval(4, 23, 26, "AsleepCore", source=2),
        interval(4, 24, 25, "AsleepDeep", source=3),
        interval(4, 26, 27, "Awake", source=3),
    ]
    result = reconcile_sleep(reversed(rows), KOLKATA)
    assert reconcile_sleep(rows, KOLKATA) == result
    night, = result.episodes
    assert night.asleep_duration == timedelta(hours=6)
    assert night.duration_by_state == {
        SleepState.ASLEEP_UNSPECIFIED: timedelta(hours=3),
        SleepState.CORE: timedelta(hours=2),
        SleepState.ASLEEP_STAGE_CONFLICT: timedelta(hours=1),
        SleepState.AWAKE_ASLEEP_CONFLICT: timedelta(hours=1),
    }
    stage_conflict, awake_conflict = [part for part in result.segments if part.conflicting_labels]
    assert stage_conflict.source_ids == (1, 2, 3)
    assert stage_conflict.conflicting_labels == (
        SleepState.ASLEEP_UNSPECIFIED, SleepState.CORE, SleepState.DEEP,
    )
    assert awake_conflict.duration == timedelta(hours=1)
    assert sum((part.duration for part in result.segments), timedelta()) == timedelta(hours=7)


def test_explicit_source_priority_retains_conflict_and_falls_back_outside_overlap():
    rows = [
        interval(4, 22, 28, "AsleepCore", source=1),
        interval(4, 23, 24, "AsleepDeep", source=2),
        interval(4, 25, 26, "Awake", source=2),
    ]
    result = reconcile_sleep(rows, KOLKATA, source_priority=[2, 1])
    night, = result.episodes
    assert night.duration_by_state == {
        SleepState.CORE: timedelta(hours=4),
        SleepState.DEEP: timedelta(hours=1),
        SleepState.AWAKE: timedelta(hours=1),
    }
    assert night.asleep_duration == timedelta(hours=5)
    assert [part.conflicting_labels for part in result.segments if part.conflicting_labels] == [
        (SleepState.CORE, SleepState.DEEP),
        (SleepState.AWAKE, SleepState.CORE),
    ]
    preferred_generic, = reconcile_sleep([
        rows[0], interval(4, 22, 28, "Asleep", source=2),
    ], KOLKATA, source_priority=[2]).episodes
    assert preferred_generic.duration_by_state == {SleepState.ASLEEP_UNSPECIFIED: timedelta(hours=6)}


def test_naps_secondary_episodes_and_missing_days_stay_separate():
    result = reconcile_sleep([
        interval(4, 19, 20, "AsleepCore"),
        interval(4, 23, 27, "AsleepCore"),
        interval(5, 4, 6, "AsleepREM"),
        interval(5, 12, 13, "AsleepUnspecified"),
        interval(8, 9, 10, "AsleepCore"),
        interval(9, 22, 30, "AsleepCore"),
    ], KOLKATA)
    assert [(episode.wake_date, episode.kind) for episode in result.episodes] == [
        (date(2026, 12, 4), EpisodeKind.NIGHT),
        (date(2026, 12, 5), EpisodeKind.NIGHT),
        (date(2026, 12, 5), EpisodeKind.NAP),
        (date(2026, 12, 8), EpisodeKind.NAP),
        (date(2026, 12, 10), EpisodeKind.NIGHT),
    ]
    assert result.episodes[1].duration_by_state[SleepState.UNOBSERVED] == timedelta(hours=1)
    assert any(
        part.state == SleepState.UNOBSERVED and part.duration > timedelta(days=2)
        for part in result.segments
    )


def test_gap_threshold_and_primary_episode_tie_use_earlier_onset():
    result = reconcile_sleep([
        interval(4, 20, 21, "AsleepCore"),
        interval(4, 22.5, 23.5, "AsleepCore"),
        interval(5, 2, 4, "AsleepCore"),
    ], KOLKATA)
    early, late = result.episodes
    assert early.wake_date == date(2026, 12, 4)
    assert late.wake_date == date(2026, 12, 5)
    assert early.asleep_duration == late.asleep_duration == timedelta(hours=2)
    assert early.duration_by_state[SleepState.UNOBSERVED] == timedelta(minutes=90)

    result = reconcile_sleep([
        interval(5, 0, 2, "AsleepCore"),
        interval(5, 4, 6, "AsleepCore"),
    ], KOLKATA)
    assert [episode.kind for episode in result.episodes] == [
        EpisodeKind.NIGHT, EpisodeKind.OTHER_OVERNIGHT,
    ]


def test_efficiency_uses_explicit_in_bed_window_with_full_sleep_wake_coverage():
    result = reconcile_sleep([
        interval(4, 22, 26, "InBed"),
        interval(4, 26, 30, "InBed", source=2),
        interval(4, 22, 23, "Awake"),
        interval(4, 23, 26, "AsleepCore"),
        interval(4, 26, 27, "Awake"),
        interval(4, 27, 29, "AsleepREM"),
        interval(4, 29, 30, "Awake"),
    ], KOLKATA)
    night, = result.episodes
    assert night.in_bed_duration == timedelta(hours=8)
    assert night.asleep_duration == timedelta(hours=5)
    assert night.duration_by_state[SleepState.AWAKE] == timedelta(hours=1)
    assert night.efficiency == 0.625
    assert night.efficiency_null_reason is None


def test_efficiency_suppresses_incomplete_and_shared_in_bed_windows():
    first = interval(4, 23, 25, "AsleepCore")
    last = interval(4, 26, 29, "AsleepREM")
    result = reconcile_sleep([
        first, last, interval(4, 22, 30, "InBed"),
        interval(4, 25, 25.5, "FutureLabel"),
    ], KOLKATA)
    night, = result.episodes
    assert night.in_bed_duration == timedelta(hours=8)
    assert night.efficiency is None
    assert night.efficiency_null_reason == "incomplete_sleep_wake_coverage"
    assert night.duration_by_state[SleepState.UNKNOWN] == timedelta(minutes=30)
    assert night.duration_by_state[SleepState.IN_BED] == timedelta(minutes=30)

    result = reconcile_sleep([
        first, last, interval(4, 22, 24, "InBed"), interval(4, 25, 30, "InBed"),
    ], KOLKATA)
    night, = result.episodes
    assert night.in_bed_duration is None
    assert night.efficiency_null_reason == "missing_in_bed"

    result = reconcile_sleep([
        first, interval(4, 27, 30, "AsleepREM"), interval(4, 22, 30, "InBed"),
    ], KOLKATA)
    assert len(result.episodes) == 2
    assert {episode.efficiency_null_reason for episode in result.episodes} == {"shared_in_bed_window"}


def test_empty_zero_length_and_awake_only_inputs_do_not_create_nights():
    result = reconcile_sleep([], KOLKATA)
    assert result.segments == result.episodes == ()
    result = reconcile_sleep([
        interval(4, 21, 21, "AsleepCore"),
        interval(4, 22, 23, "Awake"),
    ], KOLKATA)
    assert result.episodes == ()
    segment, = result.segments
    assert segment.state == SleepState.AWAKE

    result = reconcile_sleep([
        interval(4, 22, 23, "Awake"),
        interval(4, 22, 23, "Asleep", source=2),
    ], KOLKATA)
    assert result.episodes == ()
    segment, = result.segments
    assert segment.state == SleepState.AWAKE_ASLEEP_CONFLICT


def test_rejects_reversed_and_naive_intervals():
    with pytest.raises(ValueError, match="end must follow"):
        reconcile_sleep([interval(4, 22, 21, "AsleepCore")], KOLKATA)
    with pytest.raises(ValueError, match="UTC offset"):
        reconcile_sleep([
            (datetime(2026, 12, 4, 22), datetime(2026, 12, 5, tzinfo=UTC), 1, PREFIX + "Asleep"),
        ], UTC_ZONE)


def test_rolling_sleep_trend_ignores_old_future_and_non_primary_episodes():
    result = reconcile_sleep([
        interval(1, 1, 8, "Asleep"),  # Outside the trailing seven days.
        interval(4, 23, 30, "Asleep"),
        interval(5, 12, 13, "Asleep"),  # A nap does not enter the trend.
        interval(5, 23, 25, "Asleep"),
        interval(5, 26, 30, "Asleep"),  # Unobserved hour suppresses this night's shortfall.
        interval(7, 24, 32, "Asleep"),
        interval(9, 24, 29, "Asleep"),  # Future relative to the selected day.
    ], KOLKATA)
    primary = {episode.wake_date: episode for episode in result.episodes if episode.kind == EpisodeKind.NIGHT}
    trend = sleep_trend(primary, date(2026, 12, 8), KOLKATA, target_minutes=480)
    assert trend.start_date == date(2026, 12, 2)
    assert trend.observed_nights == 3
    assert trend.shortfall_nights == 2
    assert trend.shortfall_seconds == 3600
    assert trend.onset_spread_seconds == pytest.approx(1697.05627)


def test_shortfall_distinguishes_zero_from_insufficient_coverage():
    result = reconcile_sleep([interval(4, 22, 30, "Asleep")], KOLKATA)
    night, = result.episodes
    assert sleep_trend({night.wake_date: night}, night.wake_date, KOLKATA, 480).shortfall_seconds == 0
    missing = sleep_trend({}, night.wake_date, KOLKATA, 480)
    assert missing.shortfall_seconds is None
    assert missing.shortfall_null_reason == "insufficient_coverage"
