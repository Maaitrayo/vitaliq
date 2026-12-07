import os
from pathlib import Path

from sqlalchemy import URL


def database_url(*, test: bool = False) -> URL:
    path = Path(__file__).resolve().parents[2] / ".env"
    settings = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                key, separator, value = line.partition("=")
                if separator:
                    settings[key.strip()] = value.strip()

    settings.update(os.environ)
    database = settings.get("PGDATABASE", "vitaliq")
    if test:
        test_database = settings.get("VITALIQ_TEST_DATABASE", "vitaliq_test")
        if test_database == database or not test_database.endswith("_test"):
            raise ValueError("The test database must be distinct and end in _test")
        database = test_database

    return URL.create(
        "postgresql+psycopg",
        username=settings.get("PGUSER", "vitaliq"),
        password=settings.get("PGPASSWORD"),
        host=settings.get("PGHOST", "127.0.0.1"),
        port=int(settings.get("PGPORT", "5432")),
        database=database,
    )
