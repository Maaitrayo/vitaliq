from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert
from sqlalchemy.exc import OperationalError

from backend.app import main
from backend.app.models import ImportFile, ImportRun, PromotionAttempt, StagedElement
from test_export_intake import staging_engine


@pytest.fixture
def client(staging_engine, monkeypatch):
    monkeypatch.setattr(main, "create_engine", lambda *args, **kwargs: staging_engine)
    with TestClient(main.app) as client:
        yield client


def test_empty_history_bounds_and_openapi(client):
    response = client.get("/imports")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    assert response.json() == {
        "runs": [], "next_before_id": None, "latest_attempt": None,
        "latest_successful_import": None,
    }
    assert client.get("/imports/1").status_code == 404
    for url in ("/imports?limit=0", "/imports?limit=101", "/imports?before_id=0",
                "/imports/9223372036854775808", "/imports/private-selection"):
        invalid = client.get(url)
        assert invalid.status_code == 422
        assert "private-selection" not in invalid.text
        assert "input" not in invalid.json()["detail"][0]
    schemas = client.get("/openapi.json").json()["components"]["schemas"]
    assert schemas["ImportHistory"]["examples"][0]["runs"] == []
    assert schemas["ImportDetail"]["examples"][0]["promotion_rejections"] == {
        "unsupported_type": 1,
    }


def test_latest_attempt_and_publication_across_pages(client, staging_engine):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    with staging_engine.begin() as connection:
        file_id = connection.scalar(insert(ImportFile).values(
            sha256="a" * 64, size_bytes=10,
        ).returning(ImportFile.id))
        connection.execute(insert(ImportRun), [
            {"id": 1, "file_id": file_id, "started_at": start, "finished_at": start,
             "status": "succeeded", "issue_counts": {"unsupported_element": 2, "private": 1}},
            {"id": 2, "file_id": file_id, "started_at": start + timedelta(minutes=2),
             "finished_at": start + timedelta(minutes=2), "status": "succeeded", "issue_counts": {}},
        ])
        connection.execute(insert(PromotionAttempt), [
            {"run_id": 1, "started_at": start + timedelta(minutes=1),
             "finished_at": start + timedelta(minutes=1), "status": "succeeded",
             "report": {"counts": {"accepted": 1, "private": 10},
                        "reasons": {"unsupported_type": 1, "invalid_number": "private"}}},
            {"run_id": 2, "started_at": start + timedelta(minutes=3),
             "finished_at": start + timedelta(minutes=3), "status": "failed",
             "report": {"code": "promotion_failed", "message": "private"}},
        ])
        connection.execute(insert(StagedElement), [
            {"run_id": 1, "position": position, "parent_position": parent, "kind": kind,
             "attributes": {"type": "private"}}
            for position, parent, kind in [
                (1, None, "Record"), (2, None, "Workout"), (3, 2, "Record"),
            ]
        ])

    first = client.get("/imports?limit=1").json()
    assert first["runs"][0]["staging"]["id"] == first["next_before_id"] == 2
    assert first["latest_attempt"]["phase"] == "promotion"
    assert first["latest_attempt"]["attempt"]["status"] == "failed"
    assert first["latest_successful_import"]["run_id"] == 1
    second = client.get("/imports?limit=1&before_id=2").json()
    assert second["runs"][0]["staging"]["id"] == 1
    assert second["next_before_id"] is None
    assert second["latest_attempt"] == first["latest_attempt"]
    assert second["latest_successful_import"] == first["latest_successful_import"]

    response = client.get("/imports/1")
    assert "private" not in response.text
    detail = response.json()
    assert detail["staged_counts"] == {"records": 1, "workouts": 1, "activity_summaries": 0}
    assert detail["staging_issues"] == {"unsupported_element": 2}
    assert detail["promotion_counts"] == {"accepted": 1}
    assert detail["promotion_rejections"] == {"unsupported_type": 1}
    assert client.get("/imports/2").json()["promotion_error"] == "promotion_failed"

    with staging_engine.begin() as connection:
        connection.execute(insert(ImportRun).values(
            id=3, file_id=file_id, started_at=start + timedelta(minutes=4),
        ))
    history = client.get("/imports").json()
    assert history["latest_attempt"]["phase"] == "staging"
    assert history["latest_attempt"]["attempt"]["status"] == "running"
    assert history["latest_successful_import"] == first["latest_successful_import"]
    assert client.get("/imports/3").json()["staged_counts"] is None


def test_database_failure_is_sanitized(client, monkeypatch):
    class Unavailable:
        def begin(self):
            raise OperationalError(None, None, RuntimeError("private connection detail"))

    monkeypatch.setattr(main.app.state, "sessions", Unavailable())
    for path in ("/imports", "/imports/1"):
        response = client.get(path)
        assert response.status_code == 503
        assert response.json() == {"detail": "Import data unavailable"}
