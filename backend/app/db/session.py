from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# The application engine is read/write. Chat tools use a separate SELECT-only login.
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal: sessionmaker[Session] = sessionmaker(
    bind=engine, autoflush=False, expire_on_commit=False
)

tools_engine = create_engine(settings.tools_database_url, pool_pre_ping=True)
ToolsSessionLocal: sessionmaker[Session] = sessionmaker(
    bind=tools_engine, autoflush=False, expire_on_commit=False
)


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def get_tools_db() -> Iterator[Session]:
    with ToolsSessionLocal() as session:
        yield session


@contextmanager
def tools_session() -> Iterator[Session]:
    """Open a transaction that cannot write, even if the login gains privileges."""

    with ToolsSessionLocal() as session:
        session.execute(text("SET TRANSACTION READ ONLY"))
        try:
            yield session
        finally:
            session.rollback()
