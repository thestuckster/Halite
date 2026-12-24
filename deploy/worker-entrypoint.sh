#!/bin/sh
# The worker's code runs straight from the image (/opt/halite), on a read-only
# root filesystem, so nothing a bot does can change the code the worker runs.
#
# $HALITE_WORK_DIR is scratch space only. It has to be mounted at the same path
# on the host and in this container, because the worker starts sandboxes on the
# HOST's Docker daemon and bind-mounts bot folders from here into them.
set -e
: "${HALITE_WORK_DIR:?HALITE_WORK_DIR must be set}"

mkdir -p "$HALITE_WORK_DIR"
# Start from an empty scratch folder every time: clears anything a bot managed to
# leave behind, and leftovers from interrupted tasks.
find "$HALITE_WORK_DIR" -mindepth 1 -delete

# worker.py and backend.py read ../halite.ini relative to the scratch folder.
if [ ! -f "$HALITE_WORK_DIR/../halite.ini" ]; then
    echo "Missing $HALITE_WORK_DIR/../halite.ini (mount halite.ini there)" >&2
    exit 1
fi

cd "$HALITE_WORK_DIR"
python3 /opt/halite/worker/sandbox.py cleanup
exec python3 -u /opt/halite/worker/worker.py
