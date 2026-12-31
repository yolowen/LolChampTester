# Draws the sheet of the dive (second pass, shots 10 to 15; needs the game running): bash scripts/hadal_dive_sheet.sh [out.jpg] [shot,shot@az/el/dist/x/y/z]
cd "$(dirname "$0")/.."; T=$(mktemp -d); I=review/hadal_ideas; G=$I/dive.glb; [ -f $G ] || G=review/hadal_moves/jelly4.glb
[ -f $I/dive.bin ] && [ $I/dive.bin -nt $I/props/whale.npz ] || "/c/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" scripts/hadal_idea_props.py pack $I/dive.bin drawn struck held reef reef2 whale lance=review/hadal_weapon/lance.npz
{ echo "globalThis.SET = 'dive';"; [ -n "$2" ] && echo "globalThis.ONLY = '$2'.split(',');"; cat scripts/hadal_ideas_scene.js; } > "$T/scene.js"
node scripts/game_shots.mjs --run "$(cygpath -m "$T/scene.js")" --extra $G --extra2 $I/dive.bin --out ${1:-$I/dive.jpg} 2>&1 | grep -v "^const" | tail -5 | cut -c1-400; rm -r "$T"
