from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.app.analytics.heart import HeartDay
from backend.app.analytics.sleep import EpisodeKind, SleepState, SleepTrend
from backend.app.schemas.readiness import HeartRecoveryIndicator, RecoveryIndicator


HEART_RATE_EXAMPLE = {
    "id": "HKQuantityTypeIdentifierHeartRate", "value_kind": "decimal", "unit": "count/min",
}
WINDOW_EXAMPLE = {
    "start_date": "2026-01-01", "end_date": "2026-01-02", "timezone": "Asia/Kolkata",
}


class Metric(BaseModel):
    id: str
    value_kind: Literal["decimal", "category"]
    unit: str | None


class DateWindow(BaseModel):
    start_date: date
    end_date: date
    timezone: str


class ObservationCursor(BaseModel):
    start_at: datetime
    id: int


class Sample(ObservationCursor):
    end_at: datetime
    source_id: int
    value: str


class ObservationPage(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "window": WINDOW_EXAMPLE, "metric": HEART_RATE_EXAMPLE, "samples": [], "next_cursor": None,
    }]})

    window: DateWindow
    metric: Metric
    samples: list[Sample]
    next_cursor: ObservationCursor | None


class DailyCoverage(BaseModel):
    date: date
    sample_count: int
    null_reason: Literal["no_observations"] | None


class MetricCoverage(BaseModel):
    metric: Metric
    days: list[DailyCoverage]


class Overview(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "window": WINDOW_EXAMPLE,
        "metrics": [{"metric": HEART_RATE_EXAMPLE, "days": [
            {"date": "2026-01-01", "sample_count": 0, "null_reason": "no_observations"},
        ]}],
    }]})

    window: DateWindow
    metrics: list[MetricCoverage]


class HeartSeries(BaseModel):
    metric: Metric
    days: list[HeartDay]


class WorkoutHeartRate(BaseModel):
    source_id: int
    value: Decimal
    sample_count: int


class HeartZone(BaseModel):
    minimum: Decimal | None
    maximum: Decimal | None
    seconds: Decimal


class HeartZoneGroup(BaseModel):
    activity_position: int | None
    zones: list[HeartZone]
    covered_seconds: Decimal | None = None
    scope_seconds: Decimal | None = None
    reason: Literal["invalid_zone_definition", "insufficient_interval_coverage"] | None = None


class WorkoutHeartCoverage(BaseModel):
    id: int
    date: date
    activity_type: str
    running_heart_rate: list[WorkoutHeartRate]
    zone_groups: list[HeartZoneGroup]


class HeartReport(BaseModel):
    window: DateWindow
    metrics: list[HeartSeries]
    workouts: list[WorkoutHeartCoverage]
    recovery: list[HeartRecoveryIndicator]


class SleepEpisodeSummary(BaseModel):
    kind: EpisodeKind
    sleep_start_at: datetime
    wake_at: datetime
    seconds_by_state: dict[SleepState, float]
    asleep_seconds: float
    in_bed_seconds: float | None
    efficiency: float | None
    efficiency_null_reason: str | None


class SleepDay(BaseModel):
    date: date
    primary: SleepEpisodeSummary | None
    other_episodes: list[SleepEpisodeSummary]
    trend: SleepTrend


class SleepTimelineSegment(BaseModel):
    start_at: datetime
    end_at: datetime
    state: SleepState
    has_conflict: bool


class SleepReport(BaseModel):
    window: DateWindow
    days: list[SleepDay]
    detail_date: date | None
    timeline: list[SleepTimelineSegment]
    target_minutes: int | None
    recovery: RecoveryIndicator
