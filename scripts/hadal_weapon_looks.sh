# All four coral looks, sculpted at the same time, then photographed in the game (needs the game running): bash scripts/hadal_weapon_looks.sh [out.jpg] [names]
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.2"; D=review/hadal_weapon; OUT=${1:-$D/look.jpg}; shift; N=${@:-spear club lance blade}
for n in $N; do "$B/blender.exe" -b --factory-startup --python scripts/hadal_coral_looks.py -- $n $D/$n.npz 2>&1 | grep -E "LOOK|Error|line [0-9]" & done; wait
"$B/5.2/python/bin/python.exe" scripts/hadal_coral_looks.py pack $D/looks.bin $N && node scripts/game_shots.mjs --run scripts/hadal_weapon_scene.js --extra $D/looks.bin --out $OUT 2>&1 | grep -v "^const" | tail -5 | cut -c1-500
