#!/bin/bash
# hadal_ideas.sh - from the poses to review/hadal_ideas/ideas.blend and ideas.glb (or, with the word dive, dive.blend and dive.glb). Both are written under another name first and then exchanged, so nobody reads half a file.
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; O=review/hadal_ideas; N=${1:-ideas}; export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1
"$B" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_idea_poses.py -- save $O/_new_$N.blend $N 2>&1 | grep "saved\|Error"
"$B" -b -t 8 $O/_new_$N.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/_new_$N.glb --fps 30 2>&1 | grep "^exported\|Error" | cut -c1-600
[ -s $O/_new_$N.glb ] && mv -f $O/_new_$N.blend $O/$N.blend && mv -f $O/_new_$N.glb $O/$N.glb; ls -l $O
