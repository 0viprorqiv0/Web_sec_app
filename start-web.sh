#!/bin/sh
# Run from the Linux checkout. Keep the quick-start database separate from other labs.
set -eu
cd "$(dirname "$0")/implement"
case "$(stat -f -c %T .)" in
    ext2/ext3|ext4) ;;
    *) echo "Run this script from an ext4 checkout in WSL 2." >&2; exit 1 ;;
esac

for tool in docker openssl curl; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
docker compose version >/dev/null
docker info >/dev/null

export MODE=portal
export CAMPUS_HTTP_PORT=14080 CAMPUS_HTTPS_PORT=14443
export PORTAL_ORIGIN="https://localhost:$CAMPUS_HTTPS_PORT"
compose() {
    docker compose -p campusquick -f infra/compose.yaml "$@"
}

if [ ! -e secrets ]; then
    sh web/certs.sh
fi
for file in postgres-password web/cert.pem web/key.pem \
    db/ca.pem db/cert.pem db/key.pem portal_a/ca.pem portal_a/cert.pem \
    portal_a/key.pem portal_b/ca.pem portal_b/cert.pem portal_b/key.pem; do
    if [ ! -s "secrets/$file" ]; then
        echo "Incomplete secrets/$file. Restore the existing lab files before starting." >&2
        exit 1
    fi
done

compose up -d --build --wait --wait-timeout 120

# HAProxy starts with both upstreams down until their readiness checks pass.
fetch() {
    curl -q --noproxy localhost --cacert secrets/web/cert.pem --max-time 5 \
        --fail --silent --show-error "$PORTAL_ORIGIN/$1"
}

attempt=0
until page=$(fetch login 2>/dev/null) && printf '%s' "$page" | grep -q 'name="password"'; do
    attempt=$((attempt + 1))
    if [ "$attempt" -ge 30 ]; then
        compose ps
        echo "Login page unavailable. Check campusquick services and certificate." >&2
        fetch login >/dev/null
        exit 1
    fi
    sleep 2
done
fetch static/style.css >/dev/null
fetch static/app.js >/dev/null
printf 'Student Portal: %s/login\n' "$PORTAL_ORIGIN"
