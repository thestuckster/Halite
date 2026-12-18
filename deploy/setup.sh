#!/bin/sh
# One-time setup: writes .env and halite.ini with fresh secrets.
#
#   SITE_URL=https://halite.example.com \
#   GITHUB_CLIENT_ID=... GITHUB_CLIENT_SECRET=... \
#   ./deploy/setup.sh
#
# Use SITE_URL=http://<server-ip> to try it without a domain (plain HTTP).
set -e
cd "$(dirname "$0")/.."

: "${SITE_URL:?Set SITE_URL, e.g. https://halite.example.com}"
: "${GITHUB_CLIENT_ID:?Set GITHUB_CLIENT_ID (create an OAuth app at https://github.com/settings/developers)}"
: "${GITHUB_CLIENT_SECRET:?Set GITHUB_CLIENT_SECRET}"
HALITE_ROOT="${HALITE_ROOT:-/srv/halite}"

if [ -e .env ] || [ -e halite.ini ]; then
    echo ".env or halite.ini already exists; refusing to overwrite secrets." >&2
    exit 1
fi

rand() { openssl rand -hex "$1"; }
DB_PASSWORD=$(rand 16)
DB_ROOT_PASSWORD=$(rand 16)
S3_ACCESS_KEY=halite$(rand 4)
S3_SECRET_KEY=$(rand 20)
SECRET_FOLDER=$(rand 8)
# 1..16777215 (MEDIUMINT UNSIGNED)
WORKER_API_KEY=$(( $(od -An -N3 -tu4 /dev/urandom | tr -d ' ') % 16777214 + 1 ))

# Caddy: a domain gets automatic HTTPS; an http:// URL is served on plain :80.
case "$SITE_URL" in
    http://*) SITE_ADDRESS=":80" ;;
    *)        SITE_ADDRESS=$(echo "$SITE_URL" | sed -E 's#^https?://##; s#/.*$##') ;;
esac

umask 077
cat > .env <<EOF
SITE_ADDRESS=$SITE_ADDRESS
HALITE_ROOT=$HALITE_ROOT
DB_PASSWORD=$DB_PASSWORD
DB_ROOT_PASSWORD=$DB_ROOT_PASSWORD
S3_ACCESS_KEY=$S3_ACCESS_KEY
S3_SECRET_KEY=$S3_SECRET_KEY
WORKER_API_KEY=$WORKER_API_KEY
# "bridge" lets install.sh / go modules download dependencies at compile time.
HALITE_COMPILE_NETWORK=none
EOF

sed -e "s#__SITE_URL__#$SITE_URL#" \
    -e "s#__DB_PASSWORD__#$DB_PASSWORD#" \
    -e "s#__S3_ACCESS_KEY__#$S3_ACCESS_KEY#" \
    -e "s#__S3_SECRET_KEY__#$S3_SECRET_KEY#" \
    -e "s#__GITHUB_CLIENT_ID__#$GITHUB_CLIENT_ID#" \
    -e "s#__GITHUB_CLIENT_SECRET__#$GITHUB_CLIENT_SECRET#" \
    -e "s#__WORKER_API_KEY__#$WORKER_API_KEY#" \
    -e "s#__SECRET_FOLDER__#$SECRET_FOLDER#" \
    deploy/halite.ini.template > halite.ini
# The web container's www-data user must be able to read it.
chmod 644 halite.ini

mkdir -p "$HALITE_ROOT/worker"

echo "Wrote .env and halite.ini. Next: docker compose up -d --build"
echo "GitHub OAuth callback URL: ${SITE_URL%/}/api/web/user?githubCallback=1"
