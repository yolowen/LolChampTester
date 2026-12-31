# Draws the diving bell sheet (needs the game running): bash scripts/hadal_bell_sheet.sh [out.jpg]
cd "$(dirname "$0")/.."; T=$(mktemp -d); I=review/hadal_ideas; { sed '/^\/\/ ---- drawing/,$d' scripts/hadal_ideas_scene.js; cat scripts/hadal_bell_scene.js; } > "$T/scene.js"
node scripts/game_shots.mjs --run "$(cygpath -m "$T/scene.js")" --extra $I/ideas.glb --extra2 $I/dive.bin --out ${1:-$I/bell.jpg} 2>&1 | grep -v "^const" | tail -8 | cut -c1-500; rm -r "$T"
