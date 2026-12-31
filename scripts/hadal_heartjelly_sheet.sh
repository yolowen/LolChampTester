# Draws the heart-jelly sheet (needs the game running): bash scripts/hadal_heartjelly_sheet.sh [out.jpg] ["first line of settings"]
cd "$(dirname "$0")/.."; T=$(mktemp -d); I=review/hadal_ideas; { echo "$2"; sed '/^\/\/ ---- drawing/,$d' scripts/hadal_ideas_scene.js; cat scripts/hadal_heartjelly_scene.js; } > "$T/scene.js"
node scripts/game_shots.mjs --run "$(cygpath -m "$T/scene.js")" --extra $I/ideas.glb --extra2 $I/dive.bin --out ${1:-$I/heartjelly.jpg} 2>&1 | tail -8 | cut -c1-500; rm -r "$T"
