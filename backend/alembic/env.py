from alembic import context
from sqlalchemy import create_engine

from backend.app.database import database_url
from backend.app.models import Base


def run_migrations(connection=None):
    context.configure(
        connection=connection,
        dialect_name="postgresql",
        target_metadata=Base.metadata,
    )
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    run_migrations()
elif (connection := context.config.attributes.get("connection")) is not None:
    run_migrations(connection)
else:
    with create_engine(database_url()).connect() as connection:
        run_migrations(connection)
