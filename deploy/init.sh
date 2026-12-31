#!/bin/bash
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname postgres <<'SQL'
CREATE ROLE jda_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE jda_bot OWNER jda_app;
SQL
# The application runs as UID 65534 (nobody in the DB container).
printf '%s\n' 'jdabot nobody jda_app' > "$PGDATA/pg_ident.conf"
printf '%s\n' 'local jda_bot jda_app peer map=jdabot' 'local all postgres peer' 'local all all reject' > "$PGDATA/pg_hba.conf"
