-- Runs once on an empty PostgreSQL data directory.
-- Extensions are also installed in template1 so freshly created test DBs inherit them.
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

\connect template1
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

\connect talentdesk

-- SELECT-only role used by chat tools via TOOLS_DATABASE_URL.
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'talentdesk_ro') THEN
    CREATE ROLE talentdesk_ro LOGIN PASSWORD 'ro_password';
  END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO talentdesk_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE talentdesk IN SCHEMA public
  GRANT SELECT ON TABLES TO talentdesk_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE talentdesk IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO talentdesk_ro;
