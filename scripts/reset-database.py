"""Preview or clear all VITALIQ application data."""

import argparse
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.database import database_url


TABLES = (
    "activity_summary", "import_file", "import_run", "import_run_member", "observation",
    "observation_revision", "promotion_attempt", "source", "staged_element", "workout",
    "workout_child",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm", metavar="DATABASE", help="Clear data in the named database.")
    args = parser.parse_args()

    try:
        url = database_url()
    except ValueError:
        parser.exit(1, "Invalid database settings.\n")
    if args.confirm is not None and args.confirm != url.database:
        parser.error("--confirm must match the configured database name")

    engine = create_engine(url, hide_parameters=True)
    try:
        with engine.begin() as connection:
            database, schema = connection.execute(
                text("SELECT current_database(), current_schema()"),
            ).one()
            if database != url.database or schema is None:
                parser.exit(1, "Could not verify the database and schema.\n")
            print(f"Target {url.host}:{url.port}/{database}, schema {schema}", flush=True)
            print("Application tables: " + ", ".join(TABLES), flush=True)
            if args.confirm is None:
                print("Preview only. Pass --confirm with the database name to clear these tables.")
                return
            quote = connection.dialect.identifier_preparer.quote_identifier
            tables = ", ".join(f"ONLY {quote(schema)}.{quote(table)}" for table in TABLES)
            connection.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY RESTRICT"))
    except SQLAlchemyError:
        parser.exit(1, "Database reset failed. Check connectivity, schema, and permissions.\n")
    finally:
        engine.dispose()

    print("Application data cleared.")


if __name__ == "__main__":
    main()
