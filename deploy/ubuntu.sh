#!/usr/bin/env bash
# Run as deploy, never as root. Does not alter PostgreSQL configuration.
set -euo pipefail
cd /srv/jda-tg-bot
fail() { printf '%s\n' "$1" >&2; exit 1; }
[[ "$(id -un)" == deploy && "$PWD" == "$(pwd -P)" ]] || fail "Run as deploy in /srv/jda-tg-bot."
[[ -f bot.py && -f deploy/jda-tg-bot.service ]] || fail "Wrong checkout."
[[ ! -e .env ]] || fail 'Use /etc/jda-tg-bot.env only. A checkout .env was found.'
[[ -S /var/run/postgresql/.s.PGSQL.5432 ]] || fail 'PostgreSQL socket unavailable.'
systemctl is-active --quiet postgresql@17-main.service || fail '17/main is not running.'
admin_sql() {
    sudo -u postgres psql -X -w -h /var/run/postgresql -p 5432 -d postgres -v ON_ERROR_STOP=1 -At "$@"
}
app_sql() {
    sudo -u jda_app psql -X -w -h /var/run/postgresql -p 5432 -d jda_bot -v ON_ERROR_STOP=1 -At "$@"
}
new_only() {
    if getent passwd jda_app >/dev/null || getent group jda_app >/dev/null ||
       systemctl cat jda-tg-bot.service >/dev/null 2>&1 ||
       sudo test -e /etc/jda-tg-bot.env; then
        fail 'Existing account, group, service or environment file. No overwrite.'
    fi
    local check
    check=$(admin_sql -c "SELECT current_setting('server_version_num')::int / 10000 = 17
        AND NOT EXISTS(SELECT FROM pg_roles WHERE rolname='jda_app')
        AND NOT EXISTS(SELECT FROM pg_database WHERE datname='jda_bot')
        AND NOT EXISTS(SELECT FROM pg_hba_file_rules WHERE error IS NOT NULL)
        AND EXISTS(SELECT FROM pg_hba_file_rules WHERE type='local' AND auth_method='peer'
          AND 'all'=ANY(database) AND 'all'=ANY(user_name))")
    [[ "$check" == t ]] || fail 'Check database/role name conflicts, PG version and local peer rules. No change to PostgreSQL.'
}
case "${1:-check}" in
check)
    new_only
    python3 -c 'import venv, ensurepip' || fail 'python3.12-venv is required.'
    echo 'Preflight OK'
    ;;
prepare)
    new_only
    [[ ! -e .venv ]] || fail 'Existing .venv. Inspect before proceeding.'
    python3 -m venv .venv
    .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
    .venv/bin/python -B -m unittest -q test_bot
    sudo useradd --system --user-group --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin jda_app
    sudo -u jda_app .venv/bin/python -B -c 'import bot, alembic, psycopg2'
    admin_sql <<'SQL'
CREATE ROLE jda_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION CONNECTION LIMIT 4;
CREATE DATABASE jda_bot OWNER jda_app;
REVOKE ALL ON DATABASE jda_bot FROM PUBLIC;
SQL
    app_sql -c 'SELECT current_database(),current_user;'
    sudo install -m 600 -o root -g root deploy/server.env.example /etc/jda-tg-bot.env
    echo 'Next: sudo nano /etc/jda-tg-bot.env'
    ;;
start)
    if systemctl cat jda-tg-bot.service >/dev/null 2>&1; then
        fail 'Service already exists. Use systemctl status jda-tg-bot.'
    fi
    sudo grep -qE '^BOT_TOKEN=[0-9]+:[^[:space:]]+$' /etc/jda-tg-bot.env || fail 'Check BOT_TOKEN'
    sudo grep -qE '^GEMINI_API_KEY=[^[:space:]]+$' /etc/jda-tg-bot.env || fail 'Check GEMINI_API_KEY'
    [[ "$(app_sql -c "SELECT current_user='jda_app' AND current_database()='jda_bot' AND pg_get_userbyid(datdba)=current_user FROM pg_database WHERE datname=current_database()")" == t ]] || fail 'Unexpected DB owner.'
    sudo -u jda_app env DB_PATH=/var/run/postgresql JDA_PG_PORT=5432 .venv/bin/python -B -c 'from storage import Store; Store().migrate()'
    sudo systemd-analyze verify deploy/jda-tg-bot.service
    sudo install -m 644 -o root -g root deploy/jda-tg-bot.service /etc/systemd/system/jda-tg-bot.service
    sudo systemctl daemon-reload
    sudo systemctl enable --now jda-tg-bot.service
    sleep 4
    sudo systemctl status jda-tg-bot.service --no-pager --lines=5
    ;;
*) fail 'Usage: bash deploy/ubuntu.sh check|prepare|start' ;;
esac
