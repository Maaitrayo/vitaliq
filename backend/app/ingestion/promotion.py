"""Publish one staged Apple Health run and retain its reconciliation report."""

from collections import Counter, defaultdict
from datetime import date

from sqlalchemy import (
    BigInteger, Boolean, Column, DateTime, MetaData, String, Table, func, insert, select, text,
    update,
)
from sqlalchemy.dialects.postgresql import JSONB, insert as pg_insert

from backend.app.ingestion.normalization import (
    SYNC_ID, SYNC_VERSION, RejectedRecord, _key, _timestamp, normalize_record, source_fields,
)
from backend.app.ingestion.service import BATCH_SIZE
from backend.app.models import (
    ActivitySummary, ImportRun, ImportRunMember, PromotionAttempt, Source,
    StagedElement, Workout, WorkoutChild,
)


# Two-integer advisory keys are separate from staging's file-hash lock space.
LOCK = "1448365129, 4"
EFFORT_TYPES = (
    "'HKQuantityTypeIdentifierEstimatedWorkoutEffortScore', "
    "'HKQuantityTypeIdentifierWorkoutEffortScore'"
)
WORKOUTS = Table(
    "promotion_workouts", MetaData(),
    Column("position", BigInteger, primary_key=True),
    Column("workout_id", BigInteger, nullable=False),
    prefixes=["TEMPORARY"], postgresql_on_commit="DROP",
)
RECORDS = Table(
    "promotion_records", MetaData(),
    Column("position", BigInteger, primary_key=True),
    Column("workout_id", BigInteger),
    Column("source_key", String, nullable=False),
    Column("source_name", String, nullable=False),
    Column("device", String),
    Column("source_id", BigInteger),
    Column("identity_key", String, nullable=False),
    Column("metric_type", String, nullable=False),
    Column("start_at", DateTime(timezone=True), nullable=False),
    Column("end_at", DateTime(timezone=True), nullable=False),
    Column("start_offset_minutes", BigInteger, nullable=False),
    Column("end_offset_minutes", BigInteger, nullable=False),
    Column("revision_number", BigInteger, nullable=False),
    Column("content_key", String, nullable=False),
    Column("value", String, nullable=False),
    Column("unit", String),
    Column("created_at", DateTime(timezone=True)),
    Column("created_offset_minutes", BigInteger),
    Column("source_version", String),
    Column("details", JSONB, nullable=False),
    Column("reason", String),
    Column("observation_id", BigInteger),
    Column("revision_id", BigInteger),
    Column("inserted_revision", Boolean, nullable=False, server_default=text("false")),
    prefixes=["TEMPORARY"], postgresql_on_commit="DROP",
)


class PromotionError(ValueError):
    def __init__(self, report):
        super().__init__(report["code"])
        self.report = report


def _pages(connection, run_id, kinds):
    position = 0
    while True:
        rows = connection.execute(
            select(StagedElement.__table__).where(
                StagedElement.run_id == run_id, StagedElement.position > position,
                StagedElement.kind.in_(kinds),
            ).order_by(StagedElement.position).limit(BATCH_SIZE),
        ).mappings().all()
        if not rows:
            return
        yield rows
        position = rows[-1]["position"]


def _source_id(connection, attributes, *, optional=False):
    if attributes.get("sourceName") is None and optional:
        return None
    source = source_fields(attributes)
    key = source["identity_key"]
    connection.execute(
        pg_insert(Source).values(**source)
        .on_conflict_do_nothing(index_elements=[Source.identity_key]),
    )
    return connection.scalar(select(Source.id).where(Source.identity_key == key))


def _workout_children(connection, run_id, position):
    descendants = connection.execute(text("""
        WITH RECURSIVE children AS (
            SELECT position, parent_position, kind, attributes FROM staged_element
            WHERE run_id = :run AND parent_position = :position AND kind <> 'Record'
            UNION ALL
            SELECT s.position, s.parent_position, s.kind, s.attributes
            FROM staged_element s JOIN children c ON s.parent_position = c.position
            WHERE s.run_id = :run
        )
        SELECT * FROM children ORDER BY position
    """), {"run": run_id, "position": position}).mappings()
    nodes = {}
    roots = defaultdict(list)
    for row in descendants:
        node = {"attributes": row["attributes"], "children": []}
        nodes[row["position"]] = node
        if row["parent_position"] == position:
            roots[row["kind"]].append(node)
        else:
            nodes[row["parent_position"]]["children"].append({"kind": row["kind"], **node})
    return {
        (kind, ordinal): node
        for kind, children in roots.items()
        for ordinal, node in enumerate(children, start=1)
    }


def _workout(connection, run_id, row):
    attributes = row["attributes"]
    start, start_offset = _timestamp(attributes.get("startDate"))
    end, end_offset = _timestamp(attributes.get("endDate"))
    if end < start:
        raise RejectedRecord("reversed_interval")
    activity = attributes.get("workoutActivityType")
    if not activity:
        raise RejectedRecord("missing_activity_type")
    source_id = _source_id(connection, attributes)
    key = _key("apple-health-workout-v1", activity, start.isoformat(), end.isoformat())
    values = {
        "source_id": source_id, "identity_key": key, "activity_type": activity,
        "start_at": start, "end_at": end, "start_offset_minutes": start_offset,
        "end_offset_minutes": end_offset, "duration": attributes.get("duration"),
        "duration_unit": attributes.get("durationUnit"),
    }
    children = _workout_children(connection, run_id, row["position"])
    existing = connection.execute(select(Workout.__table__).where(
        Workout.source_id == source_id, Workout.identity_key == key,
    )).mappings().one_or_none()
    if existing is None:
        workout_id = connection.scalar(insert(Workout).values(**values).returning(Workout.id))
    else:
        workout_id = existing["id"]
        if any(existing[field] != value for field, value in values.items()):
            raise RejectedRecord("conflicting_workout")
        previous_children = connection.execute(select(
            WorkoutChild.kind, WorkoutChild.position, WorkoutChild.details,
        ).where(WorkoutChild.workout_id == workout_id))
        for kind, ordinal, details in previous_children:
            if (kind, ordinal) in children and children.pop((kind, ordinal)) != details:
                raise RejectedRecord("conflicting_workout_child")
    if children:
        connection.execute(insert(WorkoutChild.__table__), [
            {"workout_id": workout_id, "kind": kind, "position": ordinal, "details": details}
            for (kind, ordinal), details in children.items()
        ])
    connection.execute(insert(WORKOUTS).values(position=row["position"], workout_id=workout_id))
    return "workout_id", workout_id, existing is None or bool(children)


def _activity_summary(connection, row):
    attributes = row["attributes"]
    try:
        day = date.fromisoformat(attributes.get("dateComponents", ""))
    except ValueError:
        raise RejectedRecord("invalid_summary_date") from None
    source_id = _source_id(connection, attributes, optional=True)
    measures = {key: value for key, value in attributes.items()
                if key not in ("dateComponents", "sourceName", "sourceVersion", "device")}
    existing = connection.execute(select(
        ActivitySummary.id, ActivitySummary.measures,
    ).where(ActivitySummary.local_date == day, ActivitySummary.source_id == source_id)).one_or_none()
    if existing is not None:
        if measures != existing.measures:
            raise RejectedRecord("conflicting_activity_summary")
        return "activity_summary_id", existing.id, False
    summary_id = connection.scalar(insert(ActivitySummary).values(
        local_date=day, source_id=source_id, measures=measures,
    ).returning(ActivitySummary.id))
    return "activity_summary_id", summary_id, True


def _publish_context(connection, run_id, counts, reasons, prepared):
    for page in _pages(connection, run_id, ("Workout", "ActivitySummary")):
        members = {"workout_id": set(), "activity_summary_id": set()}
        for row in page:
            counts["staged"] += 1
            try:
                field, entity_id, changed = (
                    _workout(connection, run_id, row) if row["kind"] == "Workout"
                    else _activity_summary(connection, row)
                )
            except RejectedRecord as error:
                reasons[str(error)] += 1
                continue
            counts["accepted" if changed else "duplicates"] += 1
            members[field].add(entity_id)
        for field, ids in members.items():
            if ids:
                connection.execute(pg_insert(ImportRunMember.__table__).on_conflict_do_nothing(),
                                   [{"run_id": run_id, field: entity_id} for entity_id in ids])
        prepared()


def _prepare_records(connection, run_id, counts, reasons, prepared):
    for page in _pages(connection, run_id, ("Record",)):
        counts["staged"] += len(page)
        metadata = defaultdict(list)
        entries = connection.execute(select(
            StagedElement.parent_position, StagedElement.attributes,
        ).where(
            StagedElement.run_id == run_id, StagedElement.kind == "MetadataEntry",
            StagedElement.parent_position.in_([row["position"] for row in page]),
            StagedElement.attributes["key"].as_string().in_((SYNC_ID, SYNC_VERSION)),
        ))
        for parent, attributes in entries:
            metadata[parent].append(attributes)
        parents = {row["parent_position"] for row in page} - {None}
        workouts = dict(connection.execute(select(
            WORKOUTS.c.position, WORKOUTS.c.workout_id,
        ).where(WORKOUTS.c.position.in_(parents))).tuples().all()) if parents else {}
        candidates = []
        for row in page:
            position, parent = row["position"], row["parent_position"]
            if parent is not None and parent not in workouts:
                reasons["rejected_workout_parent"] += 1
                continue
            try:
                candidate = normalize_record(row["attributes"], metadata.get(position, ()))
            except RejectedRecord as error:
                reasons[str(error)] += 1
                continue
            source, revision = candidate["source"], candidate["revision"]
            candidates.append({
                "position": position, "workout_id": workouts.get(parent),
                "source_key": source["identity_key"], "source_name": source["name"],
                "device": source["device"], **candidate["observation"], **revision,
                "revision_number": revision["details"]["sync_version"] or 1,
            })
        if candidates:
            connection.execute(insert(RECORDS), candidates)
        prepared()


def _flag_run_conflicts(connection):
    connection.execute(text("""
        WITH invalid_intervals AS (
            SELECT source_key, COALESCE(workout_id, 0) AS context, identity_key
            FROM promotion_records WHERE reason IS NULL
            GROUP BY source_key, COALESCE(workout_id, 0), identity_key
            HAVING count(DISTINCT (start_at, end_at, start_offset_minutes, end_offset_minutes)) > 1
        ), invalid_versions AS (
            SELECT source_key, COALESCE(workout_id, 0) AS context, identity_key, revision_number
            FROM promotion_records WHERE reason IS NULL
            GROUP BY source_key, COALESCE(workout_id, 0), identity_key, revision_number
            HAVING count(DISTINCT content_key) > 1
        ), invalid_positions AS (
            SELECT r.position FROM promotion_records r JOIN invalid_intervals i
              ON (r.source_key, COALESCE(r.workout_id, 0), r.identity_key)
               = (i.source_key, i.context, i.identity_key)
            UNION ALL
            SELECT r.position FROM promotion_records r JOIN invalid_versions v
              ON (r.source_key, COALESCE(r.workout_id, 0), r.identity_key, r.revision_number)
               = (v.source_key, v.context, v.identity_key, v.revision_number)
        )
        UPDATE promotion_records r SET reason = CASE WHEN r.details->>'sync_version' IS NULL
            THEN 'ambiguous_fingerprint' ELSE 'conflicting_sync_revision' END
        FROM invalid_positions i WHERE r.position = i.position AND r.reason IS NULL
    """))


def _resolve_effort_links(connection):
    connection.execute(text(f"""
        WITH candidates AS (
            SELECT DISTINCT source_id, identity_key, content_key, workout_id
            FROM promotion_records
            WHERE reason IS NULL AND metric_type IN ({EFFORT_TYPES})
        ), contexts AS (
            SELECT * FROM candidates WHERE workout_id IS NOT NULL
            UNION ALL
            SELECT c.source_id, c.identity_key, c.content_key, o.workout_id
            FROM candidates c JOIN observation o USING (source_id, identity_key)
            JOIN observation_revision v ON v.observation_id = o.id AND v.content_key = c.content_key
            WHERE o.workout_id IS NOT NULL
        ), matches AS (
            SELECT source_id, identity_key, content_key, min(workout_id) AS workout_id,
                   count(DISTINCT workout_id) AS workouts
            FROM contexts GROUP BY source_id, identity_key, content_key
        )
        UPDATE promotion_records r
        SET workout_id = CASE WHEN m.workouts = 1 THEN m.workout_id ELSE r.workout_id END,
            reason = CASE WHEN m.workouts > 1 THEN 'ambiguous_effort_link' END
        FROM matches m
        WHERE (r.source_id, r.identity_key, r.content_key)
            = (m.source_id, m.identity_key, m.content_key) AND r.reason IS NULL
    """))
    # If matching content was published stand-alone, retain its ID and lineage when linking it.
    connection.execute(text(f"""
        WITH targets AS (
            SELECT DISTINCT o.id, r.workout_id
            FROM promotion_records r JOIN observation o USING (source_id, identity_key)
            JOIN observation_revision v ON v.observation_id = o.id AND v.content_key = r.content_key
            WHERE r.reason IS NULL AND r.workout_id IS NOT NULL AND o.workout_id IS NULL
              AND r.metric_type IN ({EFFORT_TYPES})
        ), unique_targets AS (
            SELECT id, min(workout_id) AS workout_id FROM targets
            GROUP BY id HAVING count(*) = 1
        )
        UPDATE promotion_records r SET reason = 'ambiguous_effort_link'
        FROM targets t JOIN observation o ON o.id = t.id
        WHERE (r.source_id, r.identity_key, r.workout_id) = (o.source_id, o.identity_key, t.workout_id)
          AND r.reason IS NULL AND (
              NOT EXISTS (SELECT 1 FROM unique_targets u WHERE u.id = t.id)
              OR EXISTS (
                  SELECT 1 FROM observation other
                  WHERE (other.source_id, other.identity_key, other.workout_id)
                      = (o.source_id, o.identity_key, t.workout_id)
              )
          )
    """))


def _match_observations(connection):
    connection.execute(text(f"""
        UPDATE promotion_records r SET observation_id = o.id
        FROM observation o
        WHERE r.reason IS NULL AND (r.source_id, r.identity_key) = (o.source_id, o.identity_key)
          AND (
              (r.workout_id IS NULL AND o.workout_id IS NULL)
              OR r.workout_id = o.workout_id
              OR (
                  r.workout_id IS NOT NULL AND o.workout_id IS NULL
                  AND r.metric_type IN ({EFFORT_TYPES})
                  AND EXISTS (
                      SELECT 1 FROM observation_revision v
                      WHERE v.observation_id = o.id AND v.content_key = r.content_key
                  )
              )
          )
    """))
    connection.execute(text("""
        UPDATE promotion_records r SET reason = CASE WHEN r.details->>'sync_version' IS NULL
            THEN 'ambiguous_fingerprint' ELSE 'conflicting_sync_revision' END
        FROM observation o
        WHERE r.observation_id = o.id AND r.reason IS NULL AND (
            (r.start_at, r.end_at, r.start_offset_minutes, r.end_offset_minutes)
                <> (o.start_at, o.end_at, o.start_offset_minutes, o.end_offset_minutes)
            OR EXISTS (
                SELECT 1 FROM observation_revision v WHERE v.observation_id = o.id
                  AND v.revision_number = r.revision_number AND v.content_key <> r.content_key
            )
        )
    """))


def _publish_records(connection, run_id, counts, reasons):
    connection.execute(text("ANALYZE promotion_records"))
    _flag_run_conflicts(connection)
    connection.execute(text("""
        INSERT INTO source (identity_key, name, device)
        SELECT DISTINCT ON (source_key) source_key, source_name, device
        FROM promotion_records WHERE reason IS NULL ORDER BY source_key, position
        ON CONFLICT (identity_key) DO NOTHING
    """))
    connection.execute(text("""
        UPDATE promotion_records r SET source_id = s.id FROM source s
        WHERE r.reason IS NULL AND r.source_key = s.identity_key
    """))
    connection.execute(text("CREATE INDEX ON promotion_records (source_id, identity_key, workout_id)"))
    connection.execute(text("ANALYZE promotion_records"))
    _resolve_effort_links(connection)
    _flag_run_conflicts(connection)
    _match_observations(connection)
    counts["new_links"] = connection.execute(text("""
        UPDATE observation o SET workout_id = r.workout_id FROM promotion_records r
        WHERE o.id = r.observation_id AND r.reason IS NULL
          AND o.workout_id IS NULL AND r.workout_id IS NOT NULL
    """)).rowcount
    counts["new_observations"] = connection.execute(text("""
        INSERT INTO observation (source_id, workout_id, identity_key, metric_type, start_at, end_at,
                                 start_offset_minutes, end_offset_minutes)
        SELECT DISTINCT source_id, workout_id, identity_key, metric_type, start_at, end_at,
                        start_offset_minutes, end_offset_minutes
        FROM promotion_records WHERE reason IS NULL AND observation_id IS NULL
        ON CONFLICT (source_id, workout_id, identity_key) DO NOTHING
    """)).rowcount
    connection.execute(text("""
        UPDATE promotion_records r SET observation_id = o.id FROM observation o
        WHERE r.reason IS NULL AND r.observation_id IS NULL
          AND (r.source_id, r.identity_key) = (o.source_id, o.identity_key)
          AND r.workout_id IS NOT DISTINCT FROM o.workout_id
    """))
    connection.execute(text("""
        WITH inserted AS (
            INSERT INTO observation_revision (
                observation_id, revision_number, content_key, value, unit, created_at,
                created_offset_minutes, source_version, details
            )
            SELECT DISTINCT ON (observation_id, revision_number)
                observation_id, revision_number, content_key, value, unit, created_at,
                created_offset_minutes, source_version, details
            FROM promotion_records WHERE reason IS NULL
            ORDER BY observation_id, revision_number, position
            ON CONFLICT DO NOTHING
            RETURNING id, observation_id, revision_number
        ), first_positions AS (
            SELECT min(r.position) AS position FROM promotion_records r JOIN inserted i
              USING (observation_id, revision_number)
            WHERE r.reason IS NULL GROUP BY i.id
        )
        UPDATE promotion_records r SET inserted_revision = true
        FROM first_positions p WHERE r.position = p.position
    """))
    connection.execute(text("""
        UPDATE promotion_records r SET revision_id = v.id FROM observation_revision v
        WHERE r.reason IS NULL AND (r.observation_id, r.content_key)
            = (v.observation_id, v.content_key)
    """))
    connection.execute(text("""
        INSERT INTO import_run_member (run_id, observation_revision_id)
        SELECT DISTINCT :run, revision_id FROM promotion_records WHERE reason IS NULL
        ON CONFLICT DO NOTHING
    """), {"run": run_id})
    flags = connection.execute(text("""
        SELECT count(*) FILTER (WHERE inserted_revision) AS accepted,
               count(*) FILTER (WHERE NOT inserted_revision) AS duplicates,
               count(*) FILTER (WHERE workout_id IS NOT NULL) AS linked
        FROM promotion_records WHERE reason IS NULL
    """)).mappings().one()
    counts.update(flags)
    counts["new_revisions"] = flags["accepted"] - counts["new_observations"]
    reasons.update(dict(connection.execute(text("""
        SELECT reason, count(*) FROM promotion_records WHERE reason IS NOT NULL GROUP BY reason
    """)).tuples().all()))


def _publish(connection, run_id, progress=None):
    counts = Counter(dict.fromkeys((
        "staged", "accepted", "duplicates", "rejected", "linked",
        "new_links", "new_observations", "new_revisions",
    ), 0))
    reasons = Counter()
    total = None
    if progress:
        progress("Counting staged positions")
        total = connection.scalar(select(func.count()).select_from(StagedElement).where(
            StagedElement.run_id == run_id,
            StagedElement.kind.in_(("Workout", "ActivitySummary", "Record")),
        ))
        progress("Preparing staged positions", 0, total)

    def prepared():
        if progress:
            progress("Preparing staged positions", counts["staged"], total)

    WORKOUTS.create(connection)
    RECORDS.create(connection)
    _publish_context(connection, run_id, counts, reasons, prepared)
    _prepare_records(connection, run_id, counts, reasons, prepared)
    if progress:
        progress("Reconciling and publishing records")
    _publish_records(connection, run_id, counts, reasons)
    counts["rejected"] = sum(reasons.values())
    if counts["staged"] != counts["accepted"] + counts["duplicates"] + counts["rejected"]:
        raise RuntimeError("Promotion counts did not reconcile")
    return {"counts": dict(counts), "reasons": dict(reasons)}


def _finish(connection, attempt_id, status, report):
    connection.execute(update(PromotionAttempt).where(PromotionAttempt.id == attempt_id).values(
        status=status, finished_at=func.clock_timestamp(), report=report,
    ))


def _promote(connection, run_id, progress):
    with connection.begin():
        connection.execute(update(PromotionAttempt).where(PromotionAttempt.status == "running")
                           .values(status="failed", finished_at=func.clock_timestamp(),
                                   report={"code": "interrupted"}))
        existing = connection.execute(select(PromotionAttempt.id, PromotionAttempt.report).where(
            PromotionAttempt.run_id == run_id, PromotionAttempt.status == "succeeded",
        )).one_or_none()
        if existing is not None:
            return {"run_id": run_id, "attempt_id": existing.id, "status": "succeeded",
                    "reused": True, **existing.report}
        status = connection.scalar(select(ImportRun.status).where(ImportRun.id == run_id))
        if status != "succeeded":
            raise PromotionError({"run_id": run_id, "status": "failed", "code": "run_not_staged"})
        attempt_id = connection.scalar(insert(PromotionAttempt).values(run_id=run_id)
                                       .returning(PromotionAttempt.id))
    try:
        with connection.begin():
            report = _publish(connection, run_id, progress)
            _finish(connection, attempt_id, "succeeded", report)
            if progress:
                progress("Committing promotion")
    except (Exception, KeyboardInterrupt) as error:
        code = "interrupted" if isinstance(error, KeyboardInterrupt) else "promotion_failed"
        if not connection.invalidated:
            with connection.begin():
                _finish(connection, attempt_id, "failed", {"code": code})
        if isinstance(error, KeyboardInterrupt):
            raise
        raise PromotionError({"run_id": run_id, "attempt_id": attempt_id,
                              "status": "failed", "code": code}) from error
    return {"run_id": run_id, "attempt_id": attempt_id, "status": "succeeded",
            "reused": False, **report}


def promote_run(engine, run_id, *, progress=None):
    with engine.connect() as connection:
        if progress:
            progress("Waiting for promotion lock")
        with connection.begin():
            connection.execute(text(f"SELECT pg_advisory_lock({LOCK})"))
        try:
            return _promote(connection, run_id, progress)
        finally:
            if not connection.invalidated:
                try:
                    with connection.begin():
                        connection.execute(text(f"SELECT pg_advisory_unlock({LOCK})"))
                except BaseException:
                    connection.invalidate()
                    raise
