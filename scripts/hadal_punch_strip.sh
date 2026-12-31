#!/bin/bash
# Clips frame by frame from the game camera: bash scripts/hadal_punch_strip.sh clips.glb out.jpg "attack1:.3,.4,.5 attack2:.4,.5" [cut] [site]
cd "$(dirname "$0")/.."; J=$(mktemp --suffix=.js); { echo "globalThis.SHEET = 1; globalThis.CUT = ${4:-640}; globalThis.STRIP = '$3'.split(' ').map(r => { const [n, t] = r.split(':'); return [n, t.split(',').map(Number)]; });"; cat scripts/hadal_punch_board.js scripts/hadal_punch_strip.js; } > "$J"
timeout 70 node scripts/game_shots.mjs --site ${5:-http://localhost:5173} --run "$(cygpath -m "$J")" --extra "$1" --out "$2" < /dev/null 2>&1 | cut -c1-600; rm -f "$J"
