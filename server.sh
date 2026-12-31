#!/bin/sh
# Run from the server checkout. Only this Compose project is managed.
set -eu
cd "$(dirname "$0")"
umask 077
project=jda-anketa
unset BOT_TOKEN GEMINI_API_KEY GEMINI_MODEL COMPOSE_PROFILES COMPOSE_FILE
compose() {
    docker compose --env-file .env.server -p "$project" -f compose.yaml "$@"
}
fail() {
    echo "$1" >&2
    exit 1
}
docker compose version >/dev/null
docker info >/dev/null
[ -f .env.server ] || fail 'Create .env.server from deploy/server.env.example first.'
compose config -q
ids=$(docker ps -aq --filter "label=com.docker.compose.project=$project")
for id in $ids; do
    origin=$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$id")
    [ "$origin" = "$(pwd -P)" ] || fail "Project name in use outside this checkout. Stopping."
done

case "${1:-status}" in
    install)
        [ -z "$ids" ] || fail 'Existing containers found. No changes made.'
        vols=$(docker volume ls -q)
        nets=$(docker network ls --format '{{.Name}}')
        images=$(docker image ls --format '{{.Repository}}')
        if printf '%s\n' "$vols" "$nets" "$images" | grep -Eq "^(${project}_(pgdata|socket|default)|${project}-(bot|db))$"; then
            fail 'A matching Docker resource already exists. Inspect it before proceeding.'
        fi
        compose build db
        compose build bot
        compose up -d --no-build --wait --wait-timeout 90 db
        compose run --rm --no-deps -T bot python -c 'from storage import Store; s=Store(); s.migrate(); print("PostgreSQL ready")'
        compose up -d --no-build bot
        compose ps
        ;;
    status) compose ps -a ;;
    logs) compose logs --tail 40 bot db ;;
    stop) compose stop bot && compose stop db ;;
    start) compose start db && compose up -d --no-build --wait db && compose start bot ;;
    backup)
        mkdir -p backups
        out="backups/jda-$(date -u +%Y%m%d-%H%M%S).dump"
        compose exec -T -u postgres db pg_dump -p 55432 -Fc jda_bot > "$out.partial"
        compose exec -T -u postgres db pg_restore --list < "$out.partial" >/dev/null
        mv "$out.partial" "$out"
        echo "$out"
        ;;
    *) fail 'Usage: sh server.sh install|status|logs|stop|start|backup' ;;
esac
