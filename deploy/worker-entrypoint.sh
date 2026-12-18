#!/bin/sh
# The worker starts sandboxes on the HOST's Docker daemon and bind-mounts bot
# folders into them, so it must work in a folder whose path is identical on the
# host and in this container. docker-compose.yml mounts $HALITE_WORK_DIR that way.
set -e
: "${HALITE_WORK_DIR:?HALITE_WORK_DIR must be set}"

mkdir -p "$HALITE_WORK_DIR"
cp -r /opt/halite/worker/. "$HALITE_WORK_DIR/"
cp /opt/halite/halite "$HALITE_WORK_DIR/halite"

# worker.py and backend.py read ../halite.ini relative to the work dir.
if [ ! -f "$HALITE_WORK_DIR/../halite.ini" ]; then
    echo "Missing $HALITE_WORK_DIR/../halite.ini (mount halite.ini there)" >&2
    exit 1
fi

cd "$HALITE_WORK_DIR"
python3 sandbox.py cleanup
exec python3 -u worker.py
