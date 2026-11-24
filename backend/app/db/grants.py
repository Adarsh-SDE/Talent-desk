"""Grant the read-only tools role access to tables created by Alembic.

init.sql sets ALTER DEFAULT PRIVILEGES; this handles tables that already existed.
"""

from sqlalchemy import text

from app.db.session import engine


def main() -> None:
    statements = (
        "GRANT USAGE ON SCHEMA public TO talentdesk_ro",
        "GRANT SELECT ON ALL TABLES IN SCHEMA public TO talentdesk_ro",
        "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO talentdesk_ro",
    )
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


if __name__ == "__main__":
    main()
