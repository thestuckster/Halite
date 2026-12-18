#!/bin/sh
# Zips the game engine source into downloads/environment/.
set -e
cd "$(dirname "$0")"
OUT="$PWD/downloads/environment"
mkdir -p "$OUT"
rm -f "$OUT/HaliteEnvironment-Source.zip"
cd ../environment
zip -qr "$OUT/HaliteEnvironment-Source.zip" . -x 'halite' '*.o'
