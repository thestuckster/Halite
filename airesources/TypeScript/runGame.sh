#!/bin/bash
# Requires: npm install (once), and the halite binary in this folder.
npx tsc -p . && ./halite -d "30 30" "node MyBot.js" "node RandomBot.js"
