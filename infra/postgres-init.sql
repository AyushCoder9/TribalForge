-- TribalForge — Postgres init
-- Runs once on first container start.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Full-text search config that ignores common machine-spec stopwords mildly.
-- We use English by default; multilingual content stays searchable via trigram + vector.
ALTER DATABASE tribalforge SET default_text_search_config TO 'pg_catalog.english';
