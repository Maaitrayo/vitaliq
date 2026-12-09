from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Attempt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    finished_at: datetime | None
    status: Literal["running", "succeeded", "failed"]


class ImportRunSummary(BaseModel):
    staging: Attempt
    promotion: Attempt | None


class Publication(Attempt):
    run_id: int


class LatestAttempt(BaseModel):
    run_id: int
    phase: Literal["staging", "promotion"]
    attempt: Attempt


class ImportHistory(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "runs": [], "next_before_id": None, "latest_attempt": None,
        "latest_successful_import": None,
    }]})

    runs: list[ImportRunSummary]
    next_before_id: int | None
    latest_attempt: LatestAttempt | None
    latest_successful_import: Publication | None


class StagedCounts(BaseModel):
    records: int
    workouts: int
    activity_summaries: int


class ImportDetail(ImportRunSummary):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "staging": {
            "id": 10, "started_at": "2026-01-01T08:00:00Z",
            "finished_at": "2026-01-01T08:01:00Z", "status": "succeeded",
        },
        "promotion": {
            "id": 20, "started_at": "2026-01-01T08:01:00Z",
            "finished_at": "2026-01-01T08:02:00Z", "status": "succeeded",
        },
        "staged_counts": {"records": 3, "workouts": 1, "activity_summaries": 0},
        "staging_issues": {"unsupported_element": 2},
        "promotion_counts": {"staged": 4, "accepted": 3, "rejected": 1},
        "promotion_rejections": {"unsupported_type": 1},
        "promotion_error": None,
    }]})

    staged_counts: StagedCounts | None
    staging_issues: dict[str, int]
    promotion_counts: dict[str, int]
    promotion_rejections: dict[str, int]
    promotion_error: Literal["interrupted", "promotion_failed"] | None
