from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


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
