"""Recreate, migrate, seed, and grant the isolated PostgreSQL test database.

Shared by pytest and the eval harness so both always see the same schema,
permissions, and demo data.
"""

import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TEST_DATABASE_URL = (
    "postgresql+psycopg://talentdesk:talentdesk@localhost:5432/talentdesk_test"
)


def test_database_url() -> str:
    return os.environ.get("TEST_DATABASE_URL", DEFAULT_TEST_DATABASE_URL)


def create_test_database(url: str) -> None:
    """Drop and recreate the test database; the main database is never touched."""
    parsed = make_url(url)
    admin_url = parsed.set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": parsed.database}
        )
        if exists:
            connection.execute(text(f'DROP DATABASE "{parsed.database}" WITH (FORCE)'))
        connection.execute(text(f'CREATE DATABASE "{parsed.database}"'))
    admin_engine.dispose()


def migrate_and_seed(url: str) -> None:
    """Apply migrations, refresh tool grants, and seed demo data in the test DB."""
    os.environ["DATABASE_URL"] = url
    os.environ["ALEMBIC_DATABASE_URL"] = url

    from app.db.grants import main as grant_tools_roles
    from app.seed import main as seed

    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "alembic"))
    command.upgrade(config, "head")
    grant_tools_roles()
    seed()


def main() -> None:
    url = test_database_url()
    create_test_database(url)
    migrate_and_seed(url)


if __name__ == "__main__":
    main()
