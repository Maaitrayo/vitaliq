from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from backend.app.schemas.metrics import ObservationCursor
from backend.app.schemas.readiness import TrainingRecoveryIndicator


DeviceFamily = Literal["watch", "iphone", "other"]
WorkoutSource = Literal["all", "watch", "iphone", "other"]


class RingComparison(BaseModel):
    values: tuple[Decimal, ...]
    status: str
    difference: Decimal | None


class DailyActivityMeasure(BaseModel):
    unit: str
    value: Decimal | None
    accepted_count: int
    observed_seconds: float | None
    flags: tuple[str, ...]
    ring_check: RingComparison | None


class ActivityPeriodMeasure(BaseModel):
    unit: str
    value: Decimal | None
    observed_days: int
    flagged_days: int


class ActivityPeriod(BaseModel):
    start_date: date
    end_date: date
    workout_count: int
    measures: dict[str, ActivityPeriodMeasure]


class ActivityGoal(BaseModel):
    kind: Literal["move", "exercise", "stand"]
    unit: str
    value: Decimal | None
    goal: Decimal | None


class ActivityTrendDay(BaseModel):
    date: date
    steps: Decimal | None
    exercise_minutes: Decimal | None
    workout_count: int


class LoadWindow(BaseModel):
    totals: list[Decimal]
    sessions: int
    days: int
    weeks: int
    devices: list[DeviceFamily]


class LoadSeries(BaseModel):
    recent: LoadWindow
    prior: LoadWindow
    prior_weekly: list[Decimal]


class ZoneExposure(LoadSeries):
    bounds: tuple[tuple[Decimal | None, Decimal | None], ...]


class TrainingLoad(BaseModel):
    method_version: Literal["workout-load-v1"] = "workout-load-v1"
    source: WorkoutSource
    recent_start: date
    prior_start: date
    end_date: date
    recent_workouts: int
    prior_workouts: int
    volume: LoadSeries
    recorded_effort: LoadSeries
    estimated_effort: LoadSeries
    zones: list[ZoneExposure]


class ActivityReport(BaseModel):
    date: date
    timezone: str
    measures: dict[str, DailyActivityMeasure]
    workout_count: int
    week: ActivityPeriod | None
    month: ActivityPeriod | None
    goals: list[ActivityGoal]
    trend: list[ActivityTrendDay]
    training_load: TrainingLoad | None = None
    recovery: TrainingRecoveryIndicator | None = None


class WorkoutStatistic(BaseModel):
    activity_position: int | None
    type: str
    unit: str
    values: dict[str, Decimal]


class WorkoutEffort(BaseModel):
    kind: Literal["recorded", "estimated"]
    value: Decimal
    devices: list[DeviceFamily]


class WorkoutSession(BaseModel):
    id: int
    activity_type: str
    start_at: datetime
    end_at: datetime
    device: DeviceFamily
    duration: Decimal | None
    duration_unit: str | None
    elapsed_seconds: float
    statistics: list[WorkoutStatistic]
    efforts: list[WorkoutEffort]


class WorkoutHistory(BaseModel):
    workouts: list[WorkoutSession]
    next_cursor: ObservationCursor | None
