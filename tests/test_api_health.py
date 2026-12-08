from pathlib import Path

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import StaticPool

from backend.app import main


@pytest.mark.parametrize("revision", ["head", "stale", None])
def test_readiness_checks_database_revision(monkeypatch, revision):
    engine = create_engine("sqlite://", poolclass=StaticPool,
                           connect_args={"check_same_thread": False})
    if revision == "head":
        config = Config(str(Path(__file__).resolve().parents[1] / "backend" / "alembic.ini"))
        revision = ScriptDirectory.from_config(config).get_current_head()
    if revision is not None:
        with engine.begin() as connection:
            connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32))"))
            connection.execute(
                text("INSERT INTO alembic_version VALUES (:revision)"), {"revision": revision},
            )

    monkeypatch.setattr(main, "create_engine", lambda *args, **kwargs: engine)
    with TestClient(main.app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        response = client.get("/ready")
    if revision not in (None, "stale"):
        assert response.status_code == 200
        assert response.json() == {"status": "ready"}
    else:
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}


def test_database_errors_are_redacted_and_requests_roll_back(monkeypatch):
    engine = create_engine("sqlite://")
    rolled_back = []

    @event.listens_for(engine, "before_cursor_execute")
    def fail_select(*args):
        raise OperationalError(None, None, RuntimeError("private connection detail"))

    @event.listens_for(engine, "rollback")
    def record_rollback(connection):
        rolled_back.append(connection)

    monkeypatch.setattr(main, "create_engine", lambda *args, **kwargs: engine)
    with TestClient(main.app) as client:
        assert client.get("/health").status_code == 200
        assert not rolled_back
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}
        assert len(rolled_back) == 1


def test_connection_failure_preserves_liveness(monkeypatch):
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "do_connect")
    def fail_connection(*args):
        raise OperationalError(None, None, RuntimeError("private connection detail"))

    monkeypatch.setattr(main, "create_engine", lambda *args, **kwargs: engine)
    with TestClient(main.app) as client:
        assert client.get("/health").status_code == 200
        response = client.get("/ready")
        assert response.status_code == 503
        assert response.json() == {"status": "unavailable"}


def test_invalid_port_fails_startup_without_exposing_input(monkeypatch):
    monkeypatch.setenv("PGPORT", "private-invalid-value")
    with pytest.raises(ValidationError) as error, TestClient(main.app):
        pytest.fail("Startup accepted an invalid PostgreSQL port")
    assert "PGPORT" in str(error.value)
    assert "private-invalid-value" not in str(error.value)
