"""Stage a local Apple Health export, optionally before starting the API."""

import argparse
import json
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.pool import NullPool

from backend.app.database import database_url
from backend.app.ingestion.service import IntakeError, stage_export


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--serve", action="store_true", help="Start the loopback API after staging.")
    args = parser.parse_args()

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
        result = stage_export(engine, Path("data/inbox/apple-health"), args.folder)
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
