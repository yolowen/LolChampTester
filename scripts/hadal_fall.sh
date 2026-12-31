#!/bin/bash
# hadal_fall.sh - storyboard of Hadal's defeat. poses (Blender in the background, several at once): bash scripts/hadal_fall.sh poses     then (needs the game running) the bare poses: ... look [out.jpg]     the storyboard: ... sheet [out.jpg]
cd "$(dirname "$0")/.."; BB="/c/Program Files/Blender Foundation/Blender 5.2"; O=review/hadal_ideas/fall; T=review/hadal_fall/tmp; mkdir -p $O $T; export OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1
if [ "$1" = poses ]; then
  for s in la lb lc ld wa wb wc da db dc; do "$BB/blender.exe" -b -t 2 hadal.blend --python-exit-code 3 --python scripts/hadal_fall_poses.py -- part $s < /dev/null 2>&1 | grep "Error\|line [0-9]" & done; wait
  "$BB/blender.exe" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_fall_poses.py -- save $O/fall.blend fall < /dev/null 2>&1 | grep "saved\|Error" | cut -c1-200
  "$BB/blender.exe" -b -t 8 $O/fall.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/full.glb --fps 30 < /dev/null 2>&1 | grep "Error" | cut -c1-300
  ls -l $O/full.glb; exit; fi
{ [ "$1" = sheet ] && echo "globalThis.SHEET = 1;"; cat scripts/hadal_fall_board.js; } > $T/run_$1.js
node scripts/game_shots.mjs --run $T/run_$1.js --extra $O/full.glb --out ${2:-$T/$1.jpg} < /dev/null 2>&1 | cut -c1-900
