#!/usr/bin/env bash
# Start the image the way the host does, sign in, restart it and sign in again.
# Usage: scripts/smoke.sh IMAGE
set -euo pipefail

image=$1
name=
work=$(mktemp -d)
password=smoke-$(openssl rand -hex 16)

finish() {
    status=$?
    if [ -n "$name" ]; then
        [ "$status" -eq 0 ] || docker logs "$name" 2>&1 | tail -30 || true
        docker rm --force --volumes "$name" >/dev/null 2>&1 || true
    fi
    rm -r "$work"
    exit "$status"
}
trap finish EXIT

fail() {
    echo "FAILED: $1" >&2
    exit 1
}

if docker run --rm "$image" >"$work/refused" 2>&1; then
    fail "the container started without a secret key"
fi
grep -q "LIVING_INK_SECRET_KEY is required" "$work/refused" ||
    fail "the container stopped for another reason: $(tail -1 "$work/refused")"

name=$(docker run --detach --publish 127.0.0.1::8000 \
    --env LIVING_INK_SECRET_KEY="$(openssl rand -hex 32)" \
    --env LIVING_INK_HOSTS=localhost \
    --env LIVING_INK_DATABASE=/data/living-ink.sqlite3 \
    "$image")

# The proxy header stands in for the host's HTTPS.
request() {
    curl --silent --show-error --max-time 10 --cookie "$work/cookies" \
        --cookie-jar "$work/cookies" --header "X-Forwarded-Proto: https" \
        --header "Origin: https://$address" "$@"
}

wait_until_ready() {
    address=localhost:$(docker port "$name" 8000/tcp | head -1 | sed 's/.*://')
    for _ in $(seq 60); do
        if request --fail --output "$work/login" "http://$address/login/" 2>/dev/null; then
            return
        fi
        sleep 0.5
    done
    fail "no answer from the container"
}

sign_in() {
    rm -f "$work/cookies"
    request --output "$work/login" "http://$address/login/"
    token=$(sed -n 's/.*csrfmiddlewaretoken" value="\([^"]*\)".*/\1/p' "$work/login" | head -1)
    request --output /dev/null --dump-header "$work/headers" "http://$address/login/" \
        --data-urlencode "csrfmiddlewaretoken=$token" \
        --data-urlencode "username=smoke" --data-urlencode "password=$password"
    grep -i "^set-cookie: sessionid=.*secure" "$work/headers" >/dev/null ||
        fail "signing in set no secure session cookie"
    request "http://$address/" | grep "<h1>Библиотека</h1>" >/dev/null ||
        fail "the home page does not show the library"
}

wait_until_ready
[ "$(request --output /dev/null --write-out '%{http_code}' "http://$address/")" = 302 ] ||
    fail "an anonymous visitor is not sent away from the home page"
echo "$password" | docker exec --interactive "$name" python manage.py create_reader smoke
sign_in
docker restart "$name" >/dev/null
wait_until_ready
sign_in
echo "The image works."
