from contextlib import asynccontextmanager
from os import getenv
from pathlib import Path

from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from backend.app.api.imports import router as imports_router
from backend.app.api.metrics import router as metrics_router
from backend.app.database import database_url


def sleep_target_minutes() -> int | None:
    target = getenv("VITALIQ_SLEEP_TARGET_MINUTES", "").strip()
    if not target:
        return None
    if not target.isascii() or not target.isdecimal() or len(target) > 4 or not 1 <= int(target) <= 1440:
        raise ValueError("VITALIQ_SLEEP_TARGET_MINUTES must be a whole number from 1 to 1440")
    return int(target)


@asynccontextmanager
async def lifespan(app: FastAPI):
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    app.state.expected_heads = set(ScriptDirectory.from_config(config).get_heads())
    if not app.state.expected_heads:
        raise RuntimeError("No Alembic schema revisions are available")
    app.state.sleep_target_minutes = sleep_target_minutes()

    engine = create_engine(
        database_url(),
        connect_args={"connect_timeout": 2, "options": "-c statement_timeout=2000"},
        hide_parameters=True,
    )
    app.state.sessions = sessionmaker(engine)
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(imports_router)
app.include_router(metrics_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(request: Request):
    try:
        with request.app.state.sessions.begin() as session:
            session.execute(text("SELECT 1"))
            current_heads = set(
                MigrationContext.configure(session.connection()).get_current_heads(),
            )
        if current_heads == request.app.state.expected_heads:
            return {"status": "ready"}
    except SQLAlchemyError:
        pass
    return JSONResponse(status_code=503, content={"status": "unavailable"})
