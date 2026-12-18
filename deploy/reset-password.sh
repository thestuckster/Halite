#!/bin/sh
# Sets a new random password for a player and prints it.
#   ./deploy/reset-password.sh USERNAME
set -e
cd "$(dirname "$0")/.."
USERNAME="$1"
case "$USERNAME" in
    ""|*[!A-Za-z0-9_-]*) echo "usage: $0 USERNAME" >&2; exit 1;;
esac

NEWPASS=$(openssl rand -base64 12 | tr -d '/+=' | cut -c1-14)
HASH=$(docker compose exec -T web php -r 'echo password_hash($argv[1], PASSWORD_DEFAULT);' "$NEWPASS")

ROWS=$(docker compose exec -T db sh -c 'mariadb -N -uroot -p"$MARIADB_ROOT_PASSWORD" Halite' <<SQL
INSERT INTO UserAuth (userID, passwordHash)
    SELECT userID, '$HASH' FROM User WHERE username = '$USERNAME'
    ON DUPLICATE KEY UPDATE passwordHash = VALUES(passwordHash);
SELECT ROW_COUNT();
SQL
)
if [ "$ROWS" = "0" ]; then
    echo "No player named $USERNAME" >&2
    exit 1
fi
echo "New password for $USERNAME: $NEWPASS"
