#!/bin/bash
# hadal_punch.sh - storyboard of the new basic attacks. poses (Blender in the background, about 40 s): bash scripts/hadal_punch.sh poses     then the picture (needs the game running): bash scripts/hadal_punch.sh sheet [out.jpg]
cd "$(dirname "$0")/.."; BB="/c/Program Files/Blender Foundation/Blender 5.2"; O=review/hadal_ideas/punch; mkdir -p $O review/hadal_punch; export OPENBLAS_NUM_THREADS=3 OMP_NUM_THREADS=3 PYTHONDONTWRITEBYTECODE=1
if [ "$1" = poses ]; then
  for s in h1a,h1b,h1c h2a,h2b,h2c o1a,o1b,o1c o2a,o2b,o2c k1a,k1b,k1c k2a,k2b,k2c; do "$BB/blender.exe" -b -t 3 hadal.blend --python-exit-code 3 --python scripts/hadal_punch_poses.py -- part $s < /dev/null 2>&1 | grep "Error\|line [0-9]" & done; wait
  "$BB/blender.exe" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_punch_poses.py -- save $O/punch.blend punch < /dev/null 2>&1 | grep "saved\|Error" | cut -c1-200
  "$BB/blender.exe" -b -t 8 $O/punch.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/full.glb --fps 30 < /dev/null 2>&1 | grep "Error" | cut -c1-300
  ls -l $O/full.glb; exit; fi
T=review/hadal_punch/tmp; mkdir -p $T; [ "$1" = sheet ] && { echo "globalThis.SHEET = 1;"; cat scripts/hadal_punch_board.js scripts/hadal_punch_sheet.js; } > $T/run_$1.js || { echo "globalThis.ONLY = '$3'.split(',').filter(Boolean); if (!ONLY.length) ONLY = undefined;"; cat scripts/hadal_punch_board.js; } > $T/run_$1.js      # look: only the poses, all or those named
node scripts/game_shots.mjs --run $T/run_$1.js --extra $O/full.glb --out ${2:-review/hadal_punch/board.jpg} < /dev/null 2>&1 | cut -c1-900
