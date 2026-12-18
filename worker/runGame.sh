#!/bin/bash
# Usage: runGame.sh WIDTH HEIGHT NUMBOTS BOTDIR... BOTNAME...
# Runs one game with every bot in its own sandbox container (see sandbox.py).
# The worker parses the last lines of this script's output, so keep anything
# printed after the game to a minimum.

ENVIRONMENT="halite"
RUNFILE="run.sh"
WORKINGPATH="workingPath"

if [ ! -f $ENVIRONMENT ]; then
    echo "NO ENVIRONMENT!!"
    make -C ../environment clean >/dev/null
    make -C ../environment >/dev/null
    mv ../environment/halite .
fi

WIDTH=$1
HEIGHT=$2
NUMBOTS=$3
BOTSTART=4

rm -rf $WORKINGPATH
mkdir $WORKINGPATH
cp $ENVIRONMENT $WORKINGPATH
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
    SANDBOX=$(python3 ../sandbox.py game-cmd "$PWD/$BOT")
    ARGS+=("$SANDBOX sh $RUNFILE" "$BOTNAME")
done

chmod +x $ENVIRONMENT
echo "./$ENVIRONMENT ${ARGS[*]}"
./$ENVIRONMENT "${ARGS[@]}"

python3 ../sandbox.py cleanup

mv *.hlt ../ 2>/dev/null
mv *.log ../ 2>/dev/null
cd ..
rm -rf $WORKINGPATH
