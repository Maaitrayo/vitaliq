import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import URL


class DatabaseSettings(BaseModel):
    model_config = ConfigDict(hide_input_in_errors=True)

    PGHOST: str = Field(default="127.0.0.1", min_length=1)
    PGPORT: int = Field(default=5432, ge=1, le=65535)
    PGUSER: str = Field(default="vitaliq", min_length=1)
    PGDATABASE: str = Field(default="vitaliq", min_length=1)
    PGPASSWORD: SecretStr | None = None
    VITALIQ_TEST_DATABASE: str = "vitaliq_test"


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
    config = DatabaseSettings.model_validate(settings)
    database = config.PGDATABASE
    if test:
        test_database = config.VITALIQ_TEST_DATABASE
        if test_database == database or not test_database.endswith("_test"):
            raise ValueError("The test database must be distinct and end in _test")
        database = test_database

    return URL.create(
        "postgresql+psycopg",
        username=config.PGUSER,
        password=config.PGPASSWORD.get_secret_value() if config.PGPASSWORD else None,
        host=config.PGHOST,
        port=config.PGPORT,
        database=database,
    )
