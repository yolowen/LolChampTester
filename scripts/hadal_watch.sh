# The idle (plant, watch, listen, curl) and the recall (bell) from hadal_jelly.py into the game's file; Blender in the background: bash scripts/hadal_watch.sh (after it: scripts/hadal_joins.sh)
# Every other clip comes over untouched from jelly5.blend (scripts/hadal_spells.sh). The old recall and the two fidgets stay in the .blend but are left out of the game's file.
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.2"; O=review/hadal_watch; mkdir -p $O; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3
# plays the water once for each clip and keeps it on disk; the watch first, the next two start from it
cook() { "$B/blender.exe" -b -t 3 hadal.blend --python-exit-code 3 --python scripts/hadal_jelly.py -- check $1 2>&1 | grep -E "^==|farthest|kinks|most turn|right hand|lowest|Error|line [0-9]+, in" | cut -c1-330 > $O/check_$1.txt; }
cook curl & cook bell & { cook watch; cook plant & cook listen & wait; } & wait; cat $O/check_*.txt
"$B/blender.exe" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_jelly.py -- save $O/jelly6.blend plant,watch,listen,curl,bell review/hadal_spells/jelly5.blend 2>&1 | grep -E "^saved|Error|line [0-9]+, in" | cut -c1-120
"$B/blender.exe" -b -t 8 $O/jelly6.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/full.glb --fps 120 --clips idle,glide,stance,attack1,attack2,riptide,sand,send,dive,rise,stunned,die,spawn,plant,watch,listen,curl,bell 2>&1 | grep -E "Error|line [0-9]+, in"
"$B/5.2/python/bin/python.exe" -I scripts/hadal_glb_slim.py $O/full.glb $O/hadal6.glb --thin stunned,die,spawn,plant,watch,listen,curl,bell | head -2 && cp $O/hadal6.glb web/public/champions/hadal/hadal.glb && rm $O/full.glb && ls -l web/public/champions/hadal/hadal.glb
