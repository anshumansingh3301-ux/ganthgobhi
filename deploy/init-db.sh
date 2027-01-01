#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password DB_PASSWORD
CREATE ROLE recmind LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'app_password';
ALTER SCHEMA public OWNER TO recmind;
GRANT CONNECT ON DATABASE recmind TO recmind;
SQL
