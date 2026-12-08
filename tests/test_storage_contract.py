from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, insert, select, text
from sqlalchemy.exc import IntegrityError

from backend.app.database import database_url
from backend.app.models import (
    ActivitySummary, ImportFile, ImportRun, ImportRunMember, Observation,
    ObservationRevision, Source, Workout, WorkoutChild,
)


@pytest.fixture
def migration_target():
    url = database_url(test=True)
    config = Config(str(Path(__file__).resolve().parents[1] / "backend" / "alembic.ini"))
    engine = create_engine(url)
    try:
        with engine.connect() as connection, connection.begin() as transaction:
            assert connection.scalar(text("SELECT current_database()")) == url.database
            schema = f"storage_test_{uuid4().hex}"
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'SET LOCAL search_path TO "{schema}"'))
            assert connection.scalar(text("SELECT current_schema()")) == schema
            config.attributes["connection"] = connection
            yield config, connection
            transaction.rollback()
    finally:
        engine.dispose()


def test_storage_contract(migration_target):
    config, connection = migration_target
    migration = MigrationContext.configure(connection)
    head = ScriptDirectory.from_config(config).get_current_head()
    assert head

    command.upgrade(config, "head")
    assert migration.get_current_revision() == head
    command.check(config)

    def add(model, **values):
        return connection.scalar(insert(model).values(**values).returning(model.id))

    def rejects(model, **values):
        with pytest.raises(IntegrityError), connection.begin_nested():
            add(model, **values)

    file_id = add(ImportFile, sha256="a" * 64, size_bytes=5)
    rejects(ImportFile, sha256="a" * 64, size_bytes=5)
    first_run = add(ImportRun, file_id=file_id)
    second_run = add(ImportRun, file_id=file_id)
    assert first_run != second_run

    first_source = add(Source, identity_key="b" * 64, name="Synthetic Watch")
    other_source = add(Source, identity_key="c" * 64, name="Synthetic Phone")
    interval = dict(
        start_at=datetime.fromisoformat("2026-01-01T06:00:00+05:30"),
        end_at=datetime.fromisoformat("2026-01-01T07:00:00+05:30"),
        start_offset_minutes=330, end_offset_minutes=330,
    )
    workout = add(
        Workout, source_id=first_source, identity_key="d" * 64,
        activity_type="SyntheticRunning", **interval,
    )
    child = dict(workout_id=workout, kind="statistic", position=0, details={"sum": "5"})
    add(WorkoutChild, **child)
    rejects(WorkoutChild, **child)
    summary = dict(local_date=date(2026, 1, 1), measures={"exercise_minutes": "10"})
    add(ActivitySummary, **summary)
    rejects(ActivitySummary, **summary)
    sample = dict(identity_key="e" * 64, metric_type="SyntheticEffort", **interval)
    add(Observation, source_id=first_source, **sample)
    rejects(Observation, source_id=first_source, **sample)
    add(Observation, source_id=other_source, **sample)
    effort = add(Observation, source_id=first_source, workout_id=workout, **sample)
    assert connection.scalar(select(Observation.workout_id).where(Observation.id == effort)) == workout
    rejects(Observation, source_id=first_source, workout_id=-1, **sample)

    revision = dict(observation_id=effort, revision_number=1, content_key="f" * 64, value="5")
    old = add(ObservationRevision, **revision)
    rejects(ObservationRevision, **(revision | {"content_key": "1" * 64}))
    new = add(
        ObservationRevision, observation_id=effort, revision_number=2,
        content_key="1" * 64, value="6",
    )
    add(ImportRunMember, run_id=first_run, observation_revision_id=old)
    add(ImportRunMember, run_id=second_run, observation_revision_id=old)
    add(ImportRunMember, run_id=second_run, observation_revision_id=new)
    rejects(ImportRunMember, run_id=second_run, observation_revision_id=new)
    rejects(ImportRunMember, run_id=second_run, observation_revision_id=new, workout_id=workout)
    assert connection.scalars(
        select(ObservationRevision.value).where(ObservationRevision.observation_id == effort)
        .order_by(ObservationRevision.revision_number)
    ).all() == ["5", "6"]

    command.downgrade(config, "base")
    assert migration.get_current_revision() is None
    command.upgrade(config, "head")
    assert migration.get_current_revision() == head
    assert connection.scalars(select(ObservationRevision.id)).all() == []
