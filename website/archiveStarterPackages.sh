#!/bin/sh
# Zips the starter kits in ../airesources into downloads/starterpackages/.
set -e
cd "$(dirname "$0")"
OUT="$PWD/downloads/starterpackages"
mkdir -p "$OUT"
rm -f "$OUT"/*-Starter-Package.zip

cd ../airesources
for LANG in Python JavaScript TypeScript Go; do
    PKG="Halite-$LANG-Starter-Package"
    rm -rf "$PKG"
    mkdir "$PKG"
    cp -r "$LANG"/. "$PKG"/
    zip -qr "$OUT/$PKG.zip" "$PKG"
    rm -rf "$PKG"
done
