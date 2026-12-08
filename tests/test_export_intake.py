import ctypes
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import pytest
import uvicorn
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, func, insert, select, text
from sqlalchemy.pool import NullPool

from backend.app.database import database_url
from backend.app.ingestion import service
from backend.app.ingestion import __main__ as intake_cli
from backend.app.models import ImportFile, ImportRun, StagedElement


@pytest.fixture
def staging_engine():
    url = database_url(test=True)
    schema = f"intake_test_{uuid4().hex}"
    admin = create_engine(url, hide_parameters=True, poolclass=NullPool)
    engine = create_engine(
        url, connect_args={"options": f"-c search_path={schema}"},
        hide_parameters=True, poolclass=NullPool,
    )
    with admin.begin() as connection:
        assert connection.scalar(text("SELECT current_database()")) == url.database
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    try:
        config = Config(str(Path(__file__).resolve().parents[1] / "backend/alembic.ini"))
        with engine.begin() as connection:
            assert connection.scalar(text("SELECT current_schema()")) == schema
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


@pytest.fixture
def export_folder(tmp_path):
    folder = tmp_path / "inbox" / "dated-export"
    folder.mkdir(parents=True)
    return folder


def test_stages_parent_links_and_excludes_private_sidecars(staging_engine, export_folder):
    (export_folder / "export.xml").write_text(
        '<!DOCTYPE HealthData [<!ELEMENT HealthData ANY>]>'
        '<HealthData><Me private="profile"/><Record type="direct"/>'
        '<Workout><Record type="effort"/><WorkoutRoute><FileReference path="private"/>'
        '</WorkoutRoute><WorkoutZoneGroup><WorkoutZone/></WorkoutZoneGroup></Workout>'
        '<ActivitySummary/><Unknown><Record type="excluded"/></Unknown></HealthData>',
        encoding="utf-8",
    )
    (export_folder / "export_cda.xml").write_text("ignored", encoding="utf-8")
    result = service.stage_export(staging_engine, export_folder.parent, export_folder)
    assert result["counts"] == {"Record": 1, "Workout": 1, "ActivitySummary": 1}
    with staging_engine.connect() as connection:
        staged = connection.execute(
            select(StagedElement.kind, StagedElement.parent_position).order_by(StagedElement.position),
        ).all()
        assert staged == [
            ("Record", None), ("Workout", None), ("Record", 2),
            ("WorkoutZoneGroup", 2), ("WorkoutZone", 4), ("ActivitySummary", None),
        ]
        assert connection.execute(select(ImportRun.status, ImportRun.issue_counts)).one() == (
            "succeeded", {"excluded_element": 2, "unsupported_element": 1},
        )


def test_malformed_xml_rolls_back_already_inserted_batch(staging_engine, export_folder, monkeypatch):
    (export_folder / "export.xml").write_bytes(b"<HealthData>" + b"<Record/>" * 10_000)
    monkeypatch.setattr(service, "BATCH_SIZE", 1_000)
    with pytest.raises(service.IntakeError, match="invalid_xml") as failure:
        service.stage_export(staging_engine, export_folder.parent, export_folder)
    with staging_engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(StagedElement)) == 0
        assert connection.execute(select(ImportRun.id, ImportRun.status)).one() == (
            failure.value.run_id, "failed",
        )


def test_recovers_interrupted_attempt_and_reuses_success(staging_engine, export_folder):
    data = b"<HealthData><Record/></HealthData>"
    (export_folder / "export.xml").write_bytes(data)
    with staging_engine.begin() as connection:
        file_id = connection.scalar(
            insert(ImportFile).values(sha256=hashlib.sha256(data).hexdigest(), size_bytes=len(data))
            .returning(ImportFile.id),
        )
        connection.execute(insert(ImportRun).values(file_id=file_id))

    with ThreadPoolExecutor(max_workers=2) as workers:
        first, second = [
            workers.submit(service.stage_export, staging_engine, export_folder.parent, export_folder)
            for _ in range(2)
        ]
        results = [first.result(timeout=30), second.result(timeout=30)]
    assert sorted(result["reused"] for result in results) == [False, True]
    assert results[0]["run_id"] == results[1]["run_id"]
    assert results[0]["counts"] == results[1]["counts"]
    with staging_engine.connect() as connection:
        assert connection.execute(
            select(ImportRun.status, ImportRun.issue_counts).order_by(ImportRun.id),
        ).all() == [("failed", {"interrupted": 1}), ("succeeded", {})]
        assert connection.scalar(select(func.count()).select_from(StagedElement)) == 1


def test_ignores_external_dtd(staging_engine, export_folder):
    external = export_folder / "external.dtd"
    external.write_text("invalid DTD", encoding="utf-8")
    (export_folder / "export.xml").write_text(
        f'<!DOCTYPE HealthData SYSTEM "{external.as_uri()}"><HealthData><Record/></HealthData>',
        encoding="utf-8",
    )
    assert service.stage_export(staging_engine, export_folder.parent, export_folder)["counts"]["Record"] == 1


def test_rejects_entity_declarations(staging_engine, export_folder):
    (export_folder / "export.xml").write_text(
        '<!DOCTYPE HealthData [<!ENTITY secret SYSTEM "private.txt">]>'
        '<HealthData><Record>&secret;</Record></HealthData>',
        encoding="utf-8",
    )
    with pytest.raises(service.IntakeError, match="invalid_xml"):
        service.stage_export(staging_engine, export_folder.parent, export_folder)


def test_serve_launches_only_after_success(staging_engine, tmp_path, monkeypatch, capsys):
    folder = tmp_path / "data/inbox/apple-health/export"
    folder.mkdir(parents=True)
    primary = folder / "export.xml"
    primary.write_bytes(b"<HealthData>")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["intake", str(folder), "--serve"])
    monkeypatch.setattr(intake_cli, "create_engine", lambda *args, **kwargs: staging_engine)
    launches = []
    monkeypatch.setattr(uvicorn, "run", lambda *args, **kwargs: launches.append((args, kwargs)))

    with pytest.raises(SystemExit, match="1"):
        intake_cli.main()
    assert not launches
    assert "invalid_xml, run" in capsys.readouterr().err

    primary.write_bytes(b"<HealthData><Record/></HealthData>")
    monkeypatch.setattr(sys.stderr, "isatty", lambda: True)
    intake_cli.main()
    assert launches == [(("backend.app.main:app",), {"host": "127.0.0.1", "port": 8000})]
    output = capsys.readouterr()
    assert json.loads(output.out)["counts"]["Record"] == 1
    assert "Hashing XML bytes" in output.err
    assert "Staging XML bytes" in output.err
    assert "100%" in output.err
    assert output.err.endswith("Committing staging run\n")


@pytest.mark.skipif(
    os.name != "nt" or not os.environ.get("VITALIQ_BENCHMARK_EXPORT"),
    reason="Opt-in benchmark for the December 8 export on Windows",
)
def test_full_export_benchmark(staging_engine):
    folder = Path(os.environ["VITALIQ_BENCHMARK_EXPORT"])
    with staging_engine.connect() as connection:
        size_before = connection.scalar(text("SELECT pg_total_relation_size('staged_element')"))
    start = perf_counter()
    result = service.stage_export(staging_engine, Path("data/inbox/apple-health"), folder)
    elapsed = perf_counter() - start
    with staging_engine.connect() as connection:
        size_after = connection.scalar(text("SELECT pg_total_relation_size('staged_element')"))

    class ProcessMemoryCounters(ctypes.Structure):
        _fields_ = [
            ("size", ctypes.c_ulong), ("page_faults", ctypes.c_ulong),
            ("peak_working_set", ctypes.c_size_t), ("other_counters", ctypes.c_size_t * 7),
        ]

    counters = ProcessMemoryCounters()
    counters.size = ctypes.sizeof(counters)
    kernel = ctypes.windll.kernel32
    kernel.GetCurrentProcess.restype = ctypes.c_void_p
    assert ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.c_void_p(kernel.GetCurrentProcess()), ctypes.byref(counters), counters.size,
    )
    print(
        f"Intake: {elapsed:.2f} s, {counters.peak_working_set:,} bytes peak working set, "
        f"{size_after - size_before:,} bytes staging relation growth."
    )
    assert result["counts"] == {"Record": 1_283_178, "Workout": 1_346, "ActivitySummary": 777}
    assert counters.peak_working_set < 1024**3
