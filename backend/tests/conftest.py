"""Test setup: real PostgreSQL + pgvector database, Alembic migrations, seeded demo data."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://talentdesk:talentdesk@localhost:5432/talentdesk_test",
)
TEST_TOOLS_DATABASE_URL = os.environ.get(
    "TEST_TOOLS_DATABASE_URL",
    "postgresql+psycopg://talentdesk_ro:ro_password@localhost:5432/talentdesk_test",
)
os.environ.setdefault("DATABASE_URL", TEST_DATABASE_URL)
os.environ["TOOLS_DATABASE_URL"] = TEST_TOOLS_DATABASE_URL
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("UPLOAD_DIR", "/tmp/talentdesk-test-uploads")
os.environ["ALEMBIC_DATABASE_URL"] = TEST_DATABASE_URL

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.db.grants import main as grant_tools_roles  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import RECRUITER_EMAIL, VIEWER_EMAIL  # noqa: E402
from app.seed import main as seed  # noqa: E402


def _create_test_database() -> None:
    url = make_url(TEST_DATABASE_URL)
    admin_url = url.set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
        )
        if exists:
            connection.execute(
                text(f'DROP DATABASE "{url.database}" WITH (FORCE)')
            )
        connection.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def database() -> Iterator[None]:
    _create_test_database()
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    command.upgrade(config, "head")
    grant_tools_roles()
    seed()
    yield


@pytest.fixture
def db() -> Iterator[Session]:
    with SessionLocal() as reset_session:
        reset_session.execute(
            text(
                "TRUNCATE TABLE chunks, documents, stage_events, candidates, jobs, users "
                "RESTART IDENTITY CASCADE"
            )
        )
        reset_session.commit()
    seed()
    with SessionLocal() as session:
        yield session
        session.rollback()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    from app.db.session import get_db

    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def auth_headers(user_id: int, role: str) -> dict[str, str]:
    token = create_access_token(str(user_id), role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def recruiter_headers(db: Session) -> dict[str, str]:
    from app.db.models import User

    user = db.scalar(select(User).where(User.email == RECRUITER_EMAIL))
    assert user is not None
    return auth_headers(user.id, user.role.value)


@pytest.fixture
def viewer_headers(db: Session) -> dict[str, str]:
    from app.db.models import User

    user = db.scalar(select(User).where(User.email == VIEWER_EMAIL))
    assert user is not None
    return auth_headers(user.id, user.role.value)
