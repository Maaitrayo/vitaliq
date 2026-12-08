import runpy
import sys
from pathlib import Path

import pytest
import sqlalchemy
from sqlalchemy import insert, text

from backend.app import database
from backend.app.ingestion.promotion import promote_run
from backend.app.models import Base, ImportFile
from test_export_intake import staging_engine
from test_import_promotion import effort, stage, workout


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "reset-database.py"


def test_reset_requires_confirmation_and_preserves_schema(staging_engine, tmp_path, monkeypatch, capsys):
    engine = staging_engine
    run_id = stage(engine, tmp_path, "export", workout(effort(), '<WorkoutEvent type="pause"/>'),
                   '<ActivitySummary dateComponents="2026-12-08" activeEnergyBurned="25"/>')
    promote_run(engine, run_id)
    with engine.begin() as connection:
        revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
        connection.execute(text("CREATE TABLE unrelated (id integer PRIMARY KEY)"))
        connection.execute(text("INSERT INTO unrelated VALUES (1)"))

    monkeypatch.setattr(sqlalchemy, "create_engine", lambda *args, **kwargs: engine)
    monkeypatch.setattr(database, "database_url", lambda: engine.url)

    def invoke(*args):
        monkeypatch.setattr(sys, "argv", [str(SCRIPT), *args])
        return runpy.run_path(str(SCRIPT), run_name="__main__")

    script = invoke()
    assert "Preview only" in capsys.readouterr().out
    assert set(script["TABLES"]) == set(Base.metadata.tables)
    with pytest.raises(SystemExit, match="2"):
        invoke("--confirm", "wrong-database")
    with engine.connect() as connection:
        for table in Base.metadata.sorted_tables:
            assert connection.scalar(sqlalchemy.select(sqlalchemy.func.count()).select_from(table))
    capsys.readouterr()

    invoke("--confirm", engine.url.database)
    assert "Application data cleared." in capsys.readouterr().out
    with engine.begin() as connection:
        for table in Base.metadata.sorted_tables:
            assert connection.scalar(sqlalchemy.select(sqlalchemy.func.count()).select_from(table)) == 0
        assert connection.scalar(text("SELECT version_num FROM alembic_version")) == revision
        assert connection.scalar(text("SELECT id FROM unrelated")) == 1
        assert connection.scalar(insert(ImportFile).values(
            sha256="a" * 64, size_bytes=1,
        ).returning(ImportFile.id)) == 1
