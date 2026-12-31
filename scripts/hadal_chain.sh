#!/bin/bash
# Hadal's basic attacks as they really run: bash scripts/hadal_chain.sh out.jpg "SPEED = 1.42; BLOWS = 2; ..." [site]     what can be set: top of hadal_chain_scene.js
cd "$(dirname "$0")/.."; J=$(mktemp --suffix=.js); { echo "$2" | tr ';' '\n' | sed 's/^ *\([A-Z]\)/globalThis.\1/'; cat scripts/hadal_chain_scene.js; } > "$J"
timeout 75 node scripts/game_shots.mjs --site ${3:-http://localhost:5173} --run "$(cygpath -m "$J")" --out "$1" < /dev/null 2>&1 | cut -c1-1200; rm -f "$J"
