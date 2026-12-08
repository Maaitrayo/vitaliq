"""Stage or promote a local Apple Health export."""

import argparse
import json
import sys
from pathlib import Path
from time import monotonic

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

from backend.app.database import database_url
from backend.app.ingestion.promotion import PromotionError, promote_run
from backend.app.ingestion.service import IntakeError, stage_export


class TerminalProgress:
    def __init__(self, stream):
        self.stream = stream
        self.phase = None
        self.width = 0
        self.last_update = 0.0

    def __call__(self, phase, completed=None, total=None):
        now = monotonic()
        if phase == self.phase and completed != total and now - self.last_update < 0.1:
            return
        if phase != self.phase:
            self.finish()
        line = phase
        if total is not None:
            percent = min(100, 100 * completed // total) if total else 100
            filled = percent * 20 // 100
            bar = "#" * filled + "-" * (20 - filled)
            line = f"{phase} [{bar}] {percent:3d}% {completed:,}/{total:,}"
        self.stream.write("\r" + line.ljust(self.width))
        self.stream.flush()
        self.phase = phase
        self.width = len(line)
        self.last_update = now

    def finish(self):
        if self.width:
            self.stream.write("\n")
            self.stream.flush()
            self.width = 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?")
    parser.add_argument("--promote-run", type=int, metavar="RUN_ID")
    parser.add_argument("--serve", action="store_true", help="Start the loopback API after staging.")
    args = parser.parse_args()
    if args.promote_run is None and args.folder is None:
        parser.error("supply a staging folder or --promote-run RUN_ID")
    if args.promote_run is not None and (
        not 0 < args.promote_run <= 2**63 - 1 or args.folder is not None or args.serve
    ):
        parser.error("--promote-run requires a positive run ID and is a standalone command")

    progress = TerminalProgress(sys.stderr) if sys.stderr.isatty() else None
    try:
        engine = create_engine(database_url(), hide_parameters=True, poolclass=NullPool)
    except ValueError:
        parser.exit(1, "Intake failed (invalid_database_settings).\n")
    try:
        config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
        expected = set(ScriptDirectory.from_config(config).get_heads())
        with engine.connect() as connection:
            installed = set(MigrationContext.configure(connection).get_current_heads())
        if not expected or installed != expected:
            raise IntakeError("schema_revision_mismatch")
        try:
            if args.promote_run is None:
                result = stage_export(engine, Path("data/inbox/apple-health"), args.folder,
                                      progress=progress)
            else:
                result = promote_run(engine, args.promote_run, progress=progress)
        finally:
            if progress:
                progress.finish()
    except PromotionError as error:
        print(json.dumps(error.report), flush=True)
        parser.exit(1)
    except IntakeError as error:
        run = f", run {error.run_id}" if error.run_id is not None else ""
        parser.exit(1, f"Intake failed ({error}{run}).\n")
    except SQLAlchemyError:
        parser.exit(1, "Intake failed (database_unavailable).\n")
    except KeyboardInterrupt:
        parser.exit(130, "Intake interrupted.\n")
    finally:
        engine.dispose()

    print(json.dumps(result), flush=True)
    if args.serve:
        import uvicorn

        uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()
