import os
from logging.config import fileConfig

from alembic import context
from app.core.config import settings
from app.db.base import Base
from app.db.models import (  # noqa: F401 - import models so metadata is populated
    Candidate,
    Chunk,
    Document,
    Job,
    StageEvent,
    User,
)
from sqlalchemy import create_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_online() -> None:
    database_url = os.environ.get("ALEMBIC_DATABASE_URL", settings.database_url)
    engine = create_engine(database_url, pool_pre_ping=True)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations_online()
