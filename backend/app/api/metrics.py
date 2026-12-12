from datetime import date, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import AwareDatetime
from sqlalchemy import text

from backend.app.api.read_route import PrivateReadRoute
from backend.app.schemas.activity import ActivityReport, WorkoutHistory, WorkoutSource
from backend.app.schemas.metrics import (
    DateWindow, HeartReport, Metric, ObservationCursor, ObservationPage, Overview, Sample, SleepReport,
)
from backend.app.services import activity, metrics


Period = tuple[DateWindow, tuple[datetime, datetime]]


class MetricRoute(PrivateReadRoute):
    unavailable_detail = "Metric data unavailable"


router = APIRouter(prefix="/api/v1", tags=["metrics"], route_class=MetricRoute,
                   responses={503: {"description": "Metric data unavailable"}})


def bad_request(message):
    return HTTPException(422, message, headers={"Cache-Control": "no-store"})


def request_window(
    start_date: Annotated[date, Query(description="First local day, inclusive")],
    end_date: Annotated[date, Query(description="Last boundary, exclusive")],
    timezone: Annotated[str, Query(min_length=1, max_length=100, examples=["Asia/Kolkata"])],
) -> Period:
    window = DateWindow(start_date=start_date, end_date=end_date, timezone=timezone)
    try:
        return window, metrics.window_bounds(window)
    except ValueError as error:
        raise bad_request(str(error)) from None


@router.get("/metrics")
def catalog() -> list[Metric]:
    return list(metrics.METRICS.values())


@router.get("/metrics/{metric_id}/observations", responses={404: {"description": "Unknown metric"}},
            description="Pass the next_cursor start_at and id as after_start_at and after_id.")
def observations(
    request: Request,
    metric_id: Annotated[str, Path(examples=["HKQuantityTypeIdentifierHeartRate"])],
    period: Annotated[Period, Depends(request_window)],
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    after_start_at: AwareDatetime | None = None,
    after_id: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
) -> ObservationPage:
    metric = metrics.METRICS.get(metric_id)
    if metric is None:
        raise HTTPException(404, "Unknown metric", headers={"Cache-Control": "no-store"})
    window, bounds = period
    if (after_start_at is None) != (after_id is None):
        raise bad_request("Supply after_start_at and after_id together")
    cursor = None
    if after_start_at is not None:
        if not bounds[0] <= after_start_at < bounds[1]:
            raise bad_request("Cursor must fall within the requested window")
        cursor = after_start_at, after_id
    with request.app.state.sessions.begin() as session:
        rows = session.execute(metrics.observation_page(metric_id, bounds, cursor, limit))
        samples = [Sample.model_validate(row) for row in rows.mappings()]
    next_cursor = None
    if len(samples) > limit:
        last = samples[limit - 1]
        next_cursor = ObservationCursor(id=last.id, start_at=last.start_at)
    return ObservationPage(window=window, metric=metric, samples=samples[:limit],
                           next_cursor=next_cursor)


@router.get("/overview", description=(
    "Repeat metric_id for up to eight metrics. Each local day reports its sample count "
    "and the no_observations reason when empty."
))
def overview(
    request: Request,
    period: Annotated[Period, Depends(request_window)],
    metric_id: Annotated[list[str], Query(min_length=1, max_length=8,
                                          examples=[["HKQuantityTypeIdentifierHeartRate"]])],
) -> Overview:
    metric_ids = list(dict.fromkeys(metric_id))
    if any(key not in metrics.METRICS for key in metric_ids):
        raise bad_request("Unknown metric in overview request")
    window, bounds = period
    with request.app.state.sessions.begin() as session:
        rows = session.execute(metrics.daily_counts(metric_ids, bounds, window.timezone))
        coverage = metrics.coverage(metric_ids, window, rows)
    return Overview(window=window, metrics=coverage)


@router.get("/heart", description="Daily cardiovascular series and recorded workout coverage in Asia/Kolkata.")
def heart(request: Request, period: Annotated[Period, Depends(request_window)]) -> HeartReport:
    window, bounds = period
    if window.timezone != metrics.REPORT_TIME_ZONE:
        raise bad_request("Heart reporting uses Asia/Kolkata")
    with request.app.state.sessions.begin() as session:
        session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        return metrics.heart_report(session, window, bounds)


@router.get("/sleep", description="Nightly sleep totals and trends by wake date in Asia/Kolkata.")
def sleep(
    request: Request, period: Annotated[Period, Depends(request_window)], detail_date: date | None = None,
) -> SleepReport:
    window, _ = period
    if window.timezone != metrics.REPORT_TIME_ZONE:
        raise bad_request("Sleep reporting uses Asia/Kolkata")
    if detail_date is not None and not window.start_date <= detail_date < window.end_date:
        raise bad_request("Sleep detail date must fall within the requested window")
    with request.app.state.sessions.begin() as session:
        session.execute(text("SET LOCAL statement_timeout = '3500ms'"))
        return metrics.sleep_report(session, window, detail_date, request.app.state.sleep_target_minutes)


@router.get("/activity", description="Daily activity and optional period totals in Asia/Kolkata.")
def activity_view(
    request: Request, day: Annotated[date, Query(alias="date")], scope: Literal["day", "periods"] = "day",
    source: WorkoutSource = "all", include_recovery: bool = False,
) -> ActivityReport:
    try:
        with request.app.state.sessions.begin() as session:
            session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
            return activity.activity_report(session, day, scope, source, include_recovery)
    except OverflowError:
        raise bad_request("Date is outside the supported range") from None


@router.get("/workouts", description="Workout history by local start date, newest sessions first.")
def workouts(
    request: Request, period: Annotated[Period, Depends(request_window)], source: WorkoutSource = "all",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    after_start_at: AwareDatetime | None = None,
    after_id: Annotated[int | None, Query(ge=1, le=2**63 - 1)] = None,
) -> WorkoutHistory:
    window, bounds = period
    if window.timezone != metrics.REPORT_TIME_ZONE:
        raise bad_request("Workout reporting uses Asia/Kolkata")
    if (after_start_at is None) != (after_id is None):
        raise bad_request("Supply after_start_at and after_id together")
    cursor = None
    if after_start_at is not None:
        if not bounds[0] <= after_start_at < bounds[1]:
            raise bad_request("Cursor must fall within the requested window")
        cursor = after_start_at, after_id
    with request.app.state.sessions.begin() as session:
        session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        return activity.workout_history(session, bounds, source, cursor, limit)
