CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
DO $$ BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'talentdesk_ro') THEN
        CREATE ROLE talentdesk_ro LOGIN PASSWORD 'readonly';
    END IF;
END $$;
GRANT CONNECT ON DATABASE talentdesk TO talentdesk_ro;
GRANT USAGE ON SCHEMA public TO talentdesk_ro;
ALTER DEFAULT PRIVILEGES FOR ROLE talentdesk IN SCHEMA public GRANT SELECT ON TABLES TO talentdesk_ro;

