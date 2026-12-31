# Lance Thrust for the Cup Lance (`stab`) and its way into swimming (`stab_go`) from hadal_jelly.py into the game's file, on top of what scripts/hadal_twopart.sh made; Blender in the background: bash scripts/hadal_lance.sh [keep]
# keep: only bake (review/hadal_lance/hadal9.glb), do not touch the game.
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.2"; O=review/hadal_lance; mkdir -p $O; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3
"$B/blender.exe" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_jelly.py -- save $O/jelly9.blend stab,stab_go review/hadal_twopart/jelly8.blend 2>&1 < /dev/null | grep -E "^saved|Error|line [0-9]+, in" | cut -c1-160
"$B/blender.exe" -b -t 8 $O/jelly9.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/full.glb --fps 120 --clips idle,glide,stance,attack1,attack2,stab,stab_go,sand,send,dive,rise,stunned,die,spawn,plant,watch,listen,curl,riptide,brake,riptide_go,strand,strand_in,pull_go,pull,drop,land 2>&1 < /dev/null | grep -E "Error|line [0-9]+, in"
"$B/5.2/python/bin/python.exe" -I scripts/hadal_glb_slim.py $O/full.glb $O/hadal9.glb --thin stunned,die,spawn,plant,watch,listen,curl,strand,strand_in,pull_go,pull,drop,land | head -2 && rm $O/full.glb && ls -l $O/hadal9.glb
[ "$1" = keep ] || cp $O/hadal9.glb web/public/champions/hadal/hadal.glb
