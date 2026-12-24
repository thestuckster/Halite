#!/bin/bash
# Usage: runGame.sh WIDTH HEIGHT NUMBOTS BOTDIR... BOTNAME...
# Runs one game with every bot in its own sandbox container (see sandbox.py).
# The worker parses the last lines of this script's output, so keep anything
# printed after the game to a minimum.

# Code (this script, sandbox.py) and the engine come from the read-only image;
# the current directory is the worker's scratch space.
CODE_DIR="$(cd "$(dirname "$0")" && pwd)"
ENVIRONMENT="${HALITE_BIN:-$CODE_DIR/../halite}"
RUNFILE="run.sh"
WORKINGPATH="workingPath"

WIDTH=$1
HEIGHT=$2
NUMBOTS=$3
BOTSTART=4

rm -rf $WORKINGPATH
mkdir $WORKINGPATH
cp "$ENVIRONMENT" $WORKINGPATH/halite
for BOT in "${@:$BOTSTART:$NUMBOTS}"; do
    mv "$BOT" $WORKINGPATH
done

cd $WORKINGPATH
ARGS=(-q -o -d "$WIDTH $HEIGHT")
for i in $(seq $BOTSTART $((BOTSTART + NUMBOTS - 1))); do
    BOT=${!i}
    NAMEINDEX=$((i + NUMBOTS))
    BOTNAME=${!NAMEINDEX}

    # The sandbox runs as an unprivileged user; let it read and write its own folder.
    chmod -R a+rwX "$PWD/$BOT"
    SANDBOX=$(python3 "$CODE_DIR/sandbox.py" game-cmd "$PWD/$BOT")
    ARGS+=("$SANDBOX sh $RUNFILE" "$BOTNAME")
done

chmod +x halite
echo "./halite ${ARGS[*]}"
./halite "${ARGS[@]}"

python3 "$CODE_DIR/sandbox.py" cleanup

mv *.hlt ../ 2>/dev/null
mv *.log ../ 2>/dev/null
cd ..
rm -rf $WORKINGPATH
