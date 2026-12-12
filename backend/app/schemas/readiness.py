from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, computed_field


RecoveryMethod = Literal["sdnn", "resting_hr", "sleep_duration", "recorded_effort", "estimated_effort", "volume"]
RecoveryReason = Literal[
    "no_observations", "insufficient_history", "zero_baseline_spread",
    "incomplete_sleep_coverage", "incomplete_workout_coverage",
]


class RecoveryIndicator(BaseModel):
    method: RecoveryMethod
    current_start: date
    current_end: date
    reference_start: date
    value: Decimal | None = None
    baseline: Decimal | None = None
    direction: Literal["below", "above", "equal"] | None = None
    reason: RecoveryReason | None = None
    current_count: int = 0
    reference_count: int = 0

    @computed_field
    @property
    def evidence(self) -> Literal["sufficient", "limited", "unavailable"]:
        if self.reason is None:
            return "sufficient"
        return "unavailable" if self.reason == "no_observations" else "limited"


class HeartRecoveryIndicator(RecoveryIndicator):
    source_id: int | None = None
    local_hour: int | None = None


class TrainingRecoveryIndicator(RecoveryIndicator):
    workout_source: Literal["all", "watch", "iphone", "other"]
    recent_workouts: int
    prior_workouts: int
    prior_contributing_workouts: int
