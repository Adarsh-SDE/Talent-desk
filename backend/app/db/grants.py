"""Grant the read-only tools role access to tables created by Alembic.

init.sql sets ALTER DEFAULT PRIVILEGES; this handles tables that already existed.
"""

from sqlalchemy import text

from app.db.session import engine


def main() -> None:
    statements = (
        "ALTER ROLE talentdesk_ro NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT",
        "GRANT USAGE ON SCHEMA public TO talentdesk_ro",
        "REVOKE CREATE ON SCHEMA public FROM talentdesk_ro",
        "GRANT SELECT ON ALL TABLES IN SCHEMA public TO talentdesk_ro",
        "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO talentdesk_ro",
        "REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER "
        "ON ALL TABLES IN SCHEMA public FROM talentdesk_ro",
        "REVOKE ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public FROM talentdesk_ro",
        "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO talentdesk_ro",
    )
    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))


if __name__ == "__main__":
    main()
