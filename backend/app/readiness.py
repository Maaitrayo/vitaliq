from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal
from statistics import median

from backend.app.analytics.heart import BASELINE_DAYS, MIN_BASELINE_DAYS, SDNN, HeartDay
from backend.app.analytics.sleep import CLASSIFIED, SleepEpisode
from backend.app.schemas.activity import TrainingLoad
from backend.app.schemas.readiness import (
    HeartRecoveryIndicator, RecoveryIndicator, RecoveryMethod, RecoveryReason, TrainingRecoveryIndicator,
)


RESTING_HEART_RATE = "HKQuantityTypeIdentifierRestingHeartRate"


def _reference_start(day: date) -> date:
    return date.fromordinal(max(1, day.toordinal() - BASELINE_DAYS))


def _direction(value: Decimal | None, baseline: Decimal | None):
    if value is None or baseline is None:
        return None
    if value == baseline:
        return "equal"
    return "above" if value > baseline else "below"


def heart_indicators(series: Mapping[str, Sequence[HeartDay]], day: date) -> list[HeartRecoveryIndicator]:
    metrics: tuple[tuple[str, RecoveryMethod], ...] = ((SDNN, "sdnn"), (RESTING_HEART_RATE, "resting_hr"))
    indicators = []
    for metric, method in metrics:
        points = [point for point in series[metric] if point.date == day and point.value is not None]
        start, end = _reference_start(day), day + timedelta(days=1)
        if not points:
            indicators.append(HeartRecoveryIndicator(
                method=method, current_start=day, current_end=end, reference_start=start, reason="no_observations",
            ))
        for point in points:
            reason = point.deviation_null_reason
            indicators.append(HeartRecoveryIndicator(
                method=method, current_start=day, current_end=end, reference_start=point.baseline_start,
                value=point.value, baseline=point.baseline_median, current_count=point.sample_count,
                reference_count=point.baseline_days, source_id=point.source_id, local_hour=point.local_hour,
                direction=_direction(point.value, point.baseline_median) if reason is None else None,
                reason=reason,
            ))
    return indicators


def sleep_indicator(primary: Mapping[date, SleepEpisode], day: date) -> RecoveryIndicator:
    start = _reference_start(day)
    eligible = {
        wake_date: Decimal(str(episode.asleep_duration.total_seconds())) / 60
        for wake_date, episode in primary.items()
        if start <= wake_date <= day and episode.duration_by_state.keys() <= CLASSIFIED
    }
    value = eligible.pop(day, None)
    history = list(eligible.values())
    baseline = median(history) if len(history) >= MIN_BASELINE_DAYS else None
    reason: RecoveryReason | None = None
    if value is None:
        reason = "incomplete_sleep_coverage" if day in primary else "no_observations"
    elif baseline is None:
        reason = "insufficient_history"
    elif median(abs(minutes - baseline) for minutes in history) == 0:
        reason = "zero_baseline_spread"
    return RecoveryIndicator(
        method="sleep_duration", current_start=day, current_end=day + timedelta(days=1),
        reference_start=start, value=value, baseline=baseline, current_count=int(value is not None),
        reference_count=len(history), direction=_direction(value, baseline) if reason is None else None,
        reason=reason,
    )


def load_indicator(report: TrainingLoad) -> TrainingRecoveryIndicator:
    method: RecoveryMethod = "volume"
    series = report.volume
    for effort_method, effort in (("recorded_effort", report.recorded_effort),
                                  ("estimated_effort", report.estimated_effort)):
        if (effort.recent.totals and effort.prior_weekly and effort.recent.sessions == report.recent_workouts
                and effort.prior.sessions == report.prior_workouts):
            method, series = effort_method, effort
            break

    value = series.recent.totals[0] if series.recent.totals else None
    baseline = series.prior_weekly[0] if series.prior_weekly and series.prior.sessions == report.prior_workouts else None
    reason: RecoveryReason | None = None
    if not report.recent_workouts:
        reason = "no_observations"
    elif series.recent.sessions != report.recent_workouts or series.prior.sessions != report.prior_workouts:
        reason = "incomplete_workout_coverage"
    elif baseline is None:
        reason = "insufficient_history"
    return TrainingRecoveryIndicator(
        method=method, current_start=report.recent_start, current_end=report.end_date, reference_start=report.prior_start,
        value=value, baseline=baseline, current_count=series.recent.sessions, reference_count=series.prior.weeks,
        workout_source=report.source, recent_workouts=report.recent_workouts, prior_workouts=report.prior_workouts,
        prior_contributing_workouts=series.prior.sessions, direction=_direction(value, baseline) if reason is None else None,
        reason=reason,
    )
