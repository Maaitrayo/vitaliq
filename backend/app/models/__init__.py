from datetime import date, datetime

from sqlalchemy import (
    BigInteger, CheckConstraint, DateTime, ForeignKey, ForeignKeyConstraint, Index, MetaData,
    String, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    })
    type_annotation_map = {datetime: DateTime(timezone=True), int: BigInteger}


class Source(Base):
    __tablename__ = "source"

    id: Mapped[int] = mapped_column(primary_key=True)
    identity_key: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str]
    device: Mapped[str | None]


class ImportFile(Base):
    __tablename__ = "import_file"
    __table_args__ = (
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256"),
        CheckConstraint("size_bytes >= 0", name="size"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sha256: Mapped[str] = mapped_column(String(64), unique=True)
    size_bytes: Mapped[int]


class ImportRun(Base):
    __tablename__ = "import_run"
    __table_args__ = (
        CheckConstraint(
            "(status = 'running' AND finished_at IS NULL) OR "
            "(status IN ('succeeded', 'failed') AND finished_at >= started_at "
            "AND finished_at IS NOT NULL)",
            name="status_and_finish",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    file_id: Mapped[int] = mapped_column(ForeignKey("import_file.id"), index=True)
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(server_default="running")
    issue_counts: Mapped[dict] = mapped_column(JSONB, server_default="{}")


class PromotionAttempt(Base):
    __tablename__ = "promotion_attempt"
    __table_args__ = (
        CheckConstraint(
            "(status = 'running' AND finished_at IS NULL) OR "
            "(status IN ('succeeded', 'failed') AND finished_at >= started_at "
            "AND finished_at IS NOT NULL)",
            name="status_and_finish",
        ),
        Index("uq_promotion_attempt_success", "run_id", unique=True,
              postgresql_where=text("status = 'succeeded'")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("import_run.id"), index=True)
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(server_default="running")
    report: Mapped[dict] = mapped_column(JSONB, server_default="{}")


class StagedElement(Base):
    __tablename__ = "staged_element"
    __table_args__ = (
        ForeignKeyConstraint(
            ("run_id", "parent_position"),
            ("staged_element.run_id", "staged_element.position"),
        ),
        Index("ix_staged_element_run_id_parent_position", "run_id", "parent_position"),
    )

    run_id: Mapped[int] = mapped_column(ForeignKey("import_run.id"), primary_key=True)
    position: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    parent_position: Mapped[int | None]
    kind: Mapped[str]
    attributes: Mapped[dict] = mapped_column(JSONB)


class SourceInterval:
    source_id: Mapped[int] = mapped_column(ForeignKey("source.id"))
    start_at: Mapped[datetime]
    end_at: Mapped[datetime]
    start_offset_minutes: Mapped[int]
    end_offset_minutes: Mapped[int]


class Workout(SourceInterval, Base):
    __tablename__ = "workout"
    __table_args__ = (
        UniqueConstraint("source_id", "identity_key"),
        CheckConstraint("end_at >= start_at", name="interval"),
        Index("ix_workout_activity_type_start_at", "activity_type", "start_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    identity_key: Mapped[str] = mapped_column(String(64))
    activity_type: Mapped[str]
    duration: Mapped[str | None]
    duration_unit: Mapped[str | None]


class WorkoutChild(Base):
    __tablename__ = "workout_child"
    __table_args__ = (UniqueConstraint("workout_id", "kind", "position"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_id: Mapped[int] = mapped_column(ForeignKey("workout.id"))
    kind: Mapped[str]
    position: Mapped[int]
    details: Mapped[dict] = mapped_column(JSONB)


class Observation(SourceInterval, Base):
    __tablename__ = "observation"
    __table_args__ = (
        UniqueConstraint(
            "source_id", "workout_id", "identity_key", postgresql_nulls_not_distinct=True,
        ),
        CheckConstraint("end_at >= start_at", name="interval"),
        Index("ix_observation_metric_type_start_at", "metric_type", "start_at"),
        Index("ix_observation_workout_id", "workout_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_id: Mapped[int | None] = mapped_column(ForeignKey("workout.id"))
    identity_key: Mapped[str] = mapped_column(String(64))
    metric_type: Mapped[str]


class ObservationRevision(Base):
    __tablename__ = "observation_revision"
    __table_args__ = (
        UniqueConstraint("observation_id", "revision_number"),
        UniqueConstraint("observation_id", "content_key"),
        CheckConstraint("revision_number > 0", name="positive_revision"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    observation_id: Mapped[int] = mapped_column(ForeignKey("observation.id"))
    revision_number: Mapped[int]
    content_key: Mapped[str] = mapped_column(String(64))
    value: Mapped[str]
    unit: Mapped[str | None]
    created_at: Mapped[datetime | None]
    created_offset_minutes: Mapped[int | None]
    source_version: Mapped[str | None]
    details: Mapped[dict] = mapped_column(JSONB, server_default="{}")


class ActivitySummary(Base):
    __tablename__ = "activity_summary"
    __table_args__ = (
        UniqueConstraint("local_date", "source_id", postgresql_nulls_not_distinct=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    local_date: Mapped[date]
    source_id: Mapped[int | None] = mapped_column(ForeignKey("source.id"))
    measures: Mapped[dict] = mapped_column(JSONB)


class ImportRunMember(Base):
    __tablename__ = "import_run_member"
    __table_args__ = (
        CheckConstraint(
            "num_nonnulls(observation_revision_id, workout_id, activity_summary_id) = 1",
            name="one_member",
        ),
        UniqueConstraint(
            "run_id", "observation_revision_id", "workout_id", "activity_summary_id",
            postgresql_nulls_not_distinct=True,
        ),
    )

    run_id: Mapped[int] = mapped_column(ForeignKey("import_run.id"))
    id: Mapped[int] = mapped_column(primary_key=True)
    observation_revision_id: Mapped[int | None] = mapped_column(
        ForeignKey("observation_revision.id"),
    )
    workout_id: Mapped[int | None] = mapped_column(ForeignKey("workout.id"))
    activity_summary_id: Mapped[int | None] = mapped_column(ForeignKey("activity_summary.id"))
