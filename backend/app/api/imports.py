from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import aliased

from backend.app.ingestion.xml import TOP_LEVEL
from backend.app.models import ImportRun, PromotionAttempt, StagedElement
from backend.app.schemas.imports import (
    Attempt, ImportDetail, ImportHistory, ImportRunSummary, LatestAttempt, Publication,
    StagedCounts,
)


MAX_ID = 2**63 - 1
STAGING_ISSUES = (
    "excluded_element", "unsupported_element", "interrupted", "invalid_xml",
    "input_unavailable_or_changed", "staging_failed",
)
PROMOTION_COUNTS = (
    "staged", "accepted", "duplicates", "rejected", "linked", "new_links",
    "new_observations", "new_revisions",
)
PROMOTION_REJECTIONS = (
    "ambiguous_effort_link", "ambiguous_fingerprint", "conflicting_activity_summary",
    "conflicting_sync_metadata", "conflicting_sync_revision", "conflicting_workout",
    "conflicting_workout_child", "invalid_number", "invalid_percentage",
    "invalid_summary_date", "invalid_timestamp", "missing_activity_type", "missing_source",
    "missing_value", "rejected_workout_parent", "reversed_interval", "unsupported_type",
    "unsupported_unit",
)


class ImportRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                response = await handler(request)
            except RequestValidationError as error:
                response = JSONResponse(status_code=422, content={"detail": [
                    {key: item[key] for key in ("loc", "msg", "type")}
                    for item in error.errors()
                ]})
            except SQLAlchemyError:
                response = JSONResponse(status_code=503, content={"detail": "Import data unavailable"})
            response.headers["Cache-Control"] = "no-store"
            return response

        return handle


router = APIRouter(prefix="/imports", tags=["imports"], route_class=ImportRoute,
                   responses={503: {"description": "Import data unavailable"}})


def _counts(values, allowed):
    if not isinstance(values, dict):
        return {}
    return {key: values[key] for key in allowed
            if type(values.get(key)) is int and values[key] >= 0}


def _runs():
    attempt = aliased(PromotionAttempt)
    latest = (select(attempt.id).where(attempt.run_id == ImportRun.id)
              .order_by(attempt.id.desc()).limit(1).scalar_subquery())
    return select(ImportRun, PromotionAttempt).outerjoin(
        PromotionAttempt, PromotionAttempt.id == latest,
    )


def _summary(run, promotion):
    return ImportRunSummary(staging=Attempt.model_validate(run),
                            promotion=Attempt.model_validate(promotion) if promotion else None)


@router.get("", description=(
    "List runs by descending ID. Pass next_before_id as before_id for the next page. "
    "The latest attempt and latest successful publication are global across pages. "
    "Use the publication's finished_at to assess freshness."
))
def import_history(
    request: Request,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    before_id: Annotated[int | None, Query(ge=1, le=MAX_ID)] = None,
) -> ImportHistory:
    page = _runs().order_by(ImportRun.id.desc()).limit(limit + 1)
    if before_id is not None:
        page = page.where(ImportRun.id < before_id)
    with request.app.state.sessions.begin() as session:
        session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        rows = session.execute(page).all()
        staging = session.scalar(select(ImportRun).order_by(
            ImportRun.started_at.desc(), ImportRun.id.desc(),
        ).limit(1))
        promotion = session.scalar(select(PromotionAttempt).order_by(
            PromotionAttempt.started_at.desc(), PromotionAttempt.id.desc(),
        ).limit(1))
        published = session.scalar(select(PromotionAttempt).where(
            PromotionAttempt.status == "succeeded",
        ).order_by(PromotionAttempt.finished_at.desc(), PromotionAttempt.id.desc()).limit(1))

        latest = None
        if promotion and (staging is None or promotion.started_at >= staging.started_at):
            latest = LatestAttempt(run_id=promotion.run_id, phase="promotion",
                                   attempt=Attempt.model_validate(promotion))
        elif staging:
            latest = LatestAttempt(run_id=staging.id, phase="staging",
                                   attempt=Attempt.model_validate(staging))
        return ImportHistory(
            runs=[_summary(*row) for row in rows[:limit]],
            next_before_id=rows[limit - 1][0].id if len(rows) > limit else None,
            latest_attempt=latest,
            latest_successful_import=Publication.model_validate(published) if published else None,
        )


@router.get("/{run_id}", responses={404: {"description": "Import run not found"}}, description=(
    "Return top-level staged category counts and aggregate promotion results. "
    "Staged counts are null until staging succeeds. The unsupported_type rejection count "
    "reports unsupported measurements without exposing raw type identifiers."
))
def import_detail(request: Request, run_id: Annotated[int, Path(ge=1, le=MAX_ID)]) -> ImportDetail:
    with request.app.state.sessions.begin() as session:
        row = session.execute(_runs().where(ImportRun.id == run_id)).one_or_none()
        if row is None:
            raise HTTPException(404, "Import run not found", headers={"Cache-Control": "no-store"})
        run, promotion = row
        staged_counts = None
        if run.status == "succeeded":
            # shortcut: exact counts scan staged rows, persist counts if full exports exceed this budget.
            session.execute(text("SET LOCAL statement_timeout = '10s'"))
            counts = dict(session.execute(select(StagedElement.kind, func.count()).where(
                StagedElement.run_id == run_id, StagedElement.parent_position.is_(None),
                StagedElement.kind.in_(TOP_LEVEL),
            ).group_by(StagedElement.kind)).tuples().all())
            staged_counts = StagedCounts(records=counts.get("Record", 0),
                                         workouts=counts.get("Workout", 0),
                                         activity_summaries=counts.get("ActivitySummary", 0))
        report = promotion.report if promotion and isinstance(promotion.report, dict) else {}
        error = report.get("code")
        return ImportDetail(
            **_summary(run, promotion).model_dump(),
            staged_counts=staged_counts,
            staging_issues=_counts(run.issue_counts, STAGING_ISSUES),
            promotion_counts=_counts(report.get("counts"), PROMOTION_COUNTS),
            promotion_rejections=_counts(report.get("reasons"), PROMOTION_REJECTIONS),
            promotion_error=error if error in ("interrupted", "promotion_failed") else None,
        )
