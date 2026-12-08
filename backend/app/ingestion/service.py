"""Stage one validated export and keep the attempt outcome in PostgreSQL."""

from collections import Counter
from hashlib import sha256
from itertools import batched
from os import fstat
from pathlib import Path

from lxml import etree
from sqlalchemy import func, insert, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Connection, Engine

from backend.app.ingestion.input import ExportInputError, open_export_xml
from backend.app.ingestion.xml import TOP_LEVEL, staged_elements
from backend.app.models import ImportFile, ImportRun, StagedElement


BATCH_SIZE = 1_000


class IntakeError(ValueError):
    """A safe intake failure code and, when available, its attempt ID."""

    def __init__(self, code: str, run_id: int | None = None):
        super().__init__(code)
        self.run_id = run_id


class HashingReader:
    def __init__(self, source, size: int):
        self.source = source
        self.remaining = size
        self.digest = sha256()

    def read(self, size: int) -> bytes:
        chunk = self.source.read(min(size, self.remaining + 1))
        self.remaining -= len(chunk)
        if self.remaining < 0:
            raise ExportInputError("The primary XML grew during reading.")
        self.digest.update(chunk)
        return chunk


def _finish(connection: Connection, run_id: int, status: str, issues: dict) -> None:
    connection.execute(
        update(ImportRun).where(ImportRun.id == run_id, ImportRun.status == "running").values(
            status=status, finished_at=func.clock_timestamp(), issue_counts=issues,
        ),
    )


def _stage(connection: Connection, inbox: Path, folder: Path, digest: str, size: int, progress):
    counts = dict.fromkeys(sorted(TOP_LEVEL), 0)
    with connection.begin():
        connection.execute(
            pg_insert(ImportFile).values(sha256=digest, size_bytes=size)
            .on_conflict_do_nothing(index_elements=[ImportFile.sha256]),
        )
        file_id = connection.scalar(select(ImportFile.id).where(ImportFile.sha256 == digest))
        connection.execute(
            update(ImportRun).where(ImportRun.file_id == file_id, ImportRun.status == "running")
            .values(status="failed", finished_at=func.clock_timestamp(),
                    issue_counts={"interrupted": 1}),
        )
        succeeded = connection.scalar(
            select(ImportRun.id).where(ImportRun.file_id == file_id, ImportRun.status == "succeeded")
            .order_by(ImportRun.id.desc()).limit(1),
        )
        if succeeded is not None:
            counts.update(dict(connection.execute(
                select(StagedElement.kind, func.count()).where(
                    StagedElement.run_id == succeeded, StagedElement.parent_position.is_(None),
                ).group_by(StagedElement.kind),
            ).tuples().all()))
            return {"run_id": succeeded, "reused": True, "counts": counts}
        run_id = connection.scalar(
            insert(ImportRun).values(file_id=file_id).returning(ImportRun.id),
        )

    issues = Counter()
    try:
        if progress:
            progress("Staging XML bytes", 0, size)
        with connection.begin():
            with open_export_xml(inbox, folder) as source:
                reader = HashingReader(source, size)
                for batch in batched(staged_elements(reader, issues), BATCH_SIZE):
                    for row in batch:
                        row["run_id"] = run_id
                        if row["parent_position"] is None:
                            counts[row["kind"]] += 1
                    connection.execute(insert(StagedElement.__table__), batch)
                    if progress:
                        progress("Staging XML bytes", size - reader.remaining, size)
                if reader.remaining or reader.digest.hexdigest() != digest:
                    raise ExportInputError("The primary XML changed between hashing and staging.")
            if progress:
                progress("Staging XML bytes", size, size)
                progress("Committing staging run")
            _finish(connection, run_id, "succeeded", dict(issues))
    except (Exception, KeyboardInterrupt) as error:
        if isinstance(error, KeyboardInterrupt):
            code = "interrupted"
        elif isinstance(error, (etree.XMLSyntaxError, StopIteration, ValueError)) and not isinstance(
            error, ExportInputError,
        ):
            code = "invalid_xml"
        elif isinstance(error, (OSError, ExportInputError)):
            code = "input_unavailable_or_changed"
        else:
            code = "staging_failed"
        if not connection.invalidated:
            with connection.begin():
                _finish(connection, run_id, "failed", {code: 1})
        if isinstance(error, KeyboardInterrupt):
            raise
        raise IntakeError(code, run_id) from error
    return {"run_id": run_id, "reused": False, "counts": counts}


def stage_export(engine: Engine, inbox: Path, folder: Path, *, progress=None):
    try:
        with open_export_xml(inbox, folder) as source:
            size = fstat(source.fileno()).st_size
            reader = HashingReader(source, size)
            if progress:
                progress("Hashing XML bytes", 0, size)
            for _ in iter(lambda: reader.read(1024 * 1024), b""):
                if progress:
                    progress("Hashing XML bytes", size - reader.remaining, size)
            if reader.remaining:
                raise ExportInputError("The primary XML shrank during hashing.")
            digest = reader.digest.hexdigest()
    except (OSError, ExportInputError) as error:
        raise IntakeError("input_unavailable_or_changed") from error

    key = int.from_bytes(bytes.fromhex(digest[:16]), byteorder="big", signed=True)
    with engine.connect() as connection:
        if progress:
            progress("Waiting for staging lock")
        with connection.begin():
            connection.execute(text("SELECT pg_advisory_lock(:key)"), {"key": key})
        try:
            return _stage(connection, inbox, folder, digest, size, progress)
        finally:
            if not connection.invalidated:
                try:
                    with connection.begin():
                        connection.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": key})
                except BaseException:
                    connection.invalidate()
                    raise
