# The clip for Lance Thrust (`stab`) from hadal_jelly.py into the game's file, on top of what scripts/hadal_joins.sh made; Blender in the background: bash scripts/hadal_twopart.sh [keep]
# keep: only bake (review/hadal_twopart/hadal8.glb), do not touch the game.
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.2"; O=review/hadal_twopart; mkdir -p $O; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3
"$B/blender.exe" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_jelly.py -- save $O/jelly8.blend stab review/hadal_joins/jelly7.blend 2>&1 < /dev/null | grep -E "^saved|Error|line [0-9]+, in" | cut -c1-160
"$B/blender.exe" -b -t 8 $O/jelly8.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/full.glb --fps 120 --clips idle,glide,stance,attack1,attack2,stab,sand,send,dive,rise,stunned,die,spawn,plant,watch,listen,curl,riptide,brake,riptide_go,strand,strand_in,pull_go,pull,drop,land 2>&1 < /dev/null | grep -E "Error|line [0-9]+, in"
"$B/5.2/python/bin/python.exe" -I scripts/hadal_glb_slim.py $O/full.glb $O/hadal8.glb --thin stunned,die,spawn,plant,watch,listen,curl,strand,strand_in,pull_go,pull,drop,land | head -2 && rm $O/full.glb && ls -l $O/hadal8.glb
[ "$1" = keep ] || cp $O/hadal8.glb web/public/champions/hadal/hadal.glb
