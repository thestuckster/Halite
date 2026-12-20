#!/bin/bash
# Registers the compose workers (worker and worker2). The manager API only accepts requests whose
# apiKey AND source IP match a row in Worker.
set -e
mariadb -u root -p"$MARIADB_ROOT_PASSWORD" "$MARIADB_DATABASE" <<SQL
INSERT INTO Worker (apiKey, ipAddress) VALUES (${WORKER_API_KEY}, '${WORKER_IP}');
INSERT INTO Worker (apiKey, ipAddress) VALUES (${WORKER_API_KEY}, '${WORKER2_IP}');
SQL
