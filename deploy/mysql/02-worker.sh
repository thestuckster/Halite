#!/bin/bash
# Registers the compose worker. The manager API only accepts requests whose
# apiKey AND source IP match a row in Worker.
set -e
mariadb -u root -p"$MARIADB_ROOT_PASSWORD" "$MARIADB_DATABASE" <<SQL
INSERT INTO Worker (apiKey, ipAddress) VALUES (${WORKER_API_KEY}, '${WORKER_IP}');
SQL
