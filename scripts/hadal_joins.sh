# The recall "The Strand", the brake, Q's ways out and all the other joins from hadal_jelly.py into the game's file; Blender in the background: bash scripts/hadal_joins.sh [keep]
# keep: only bake (review/hadal_joins/hadal7.glb), do not touch the game. Every other clip comes over untouched from jelly6.blend (scripts/hadal_watch.sh). The recall before this one (`bell`) stays in the .blend but is left out of the game's file.
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.2"; O=review/hadal_joins; mkdir -p $O; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3
NEW=riptide,brake,riptide_go,strand,strand_in,pull_go,pull,drop,land
"$B/blender.exe" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_jelly.py -- save $O/jelly7.blend $NEW review/hadal_watch/jelly6.blend 2>&1 < /dev/null | grep -E "^saved|Error|line [0-9]+, in" | cut -c1-160
"$B/blender.exe" -b -t 8 $O/jelly7.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/full.glb --fps 120 --clips idle,glide,stance,attack1,attack2,sand,send,dive,rise,stunned,die,spawn,plant,watch,listen,curl,$NEW 2>&1 < /dev/null | grep -E "Error|line [0-9]+, in"
"$B/5.2/python/bin/python.exe" -I scripts/hadal_glb_slim.py $O/full.glb $O/hadal7.glb --thin stunned,die,spawn,plant,watch,listen,curl,strand,strand_in,pull_go,pull,drop,land | head -2 && rm $O/full.glb && ls -l $O/hadal7.glb
[ "$1" = keep ] || cp $O/hadal7.glb web/public/champions/hadal/hadal.glb
