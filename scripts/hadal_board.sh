#!/bin/bash
# hadal_board.sh - storyboards of the idle and the recall. poses: bash scripts/hadal_board.sh poses     sheets (needs the game running): bash scripts/hadal_board.sh idle|recall [out.jpg] [frame,frame]
cd "$(dirname "$0")/.."; B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; O=review/hadal_ideas; export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1
if [ "$1" = poses ]; then
  "$B" -b -t 8 hadal.blend --python-exit-code 3 --python scripts/hadal_board_poses.py -- save $O/_new_board.blend board 2>&1 | grep "saved\|Error"
  "$B" -b -t 8 $O/_new_board.blend --python-exit-code 3 --python scripts/export_hadal_glb.py -- --out $O/_new_board.glb --fps 30 2>&1 | grep "^exported\|Error" | cut -c1-300
  [ -s $O/_new_board.glb ] && mv -f $O/_new_board.blend $O/board.blend && mv -f $O/_new_board.glb $O/board.glb; ls -l $O | grep board; exit; fi
T=$(mktemp -d); mkdir -p review/hadal_boards; { echo "globalThis.BOARD = '$1'; globalThis.ONLY = '$3'.split(',').filter(Boolean);"; sed '/^\/\/ ---- drawing/,$d' scripts/hadal_ideas_scene.js; sed '/^const o = cv/,$d' scripts/hadal_heartjelly_scene.js; cat scripts/hadal_board_scene.js; } > "$T/scene.js"
node scripts/game_shots.mjs --run "$(cygpath -m "$T/scene.js")" --extra $O/board.glb --extra2 $O/dive.bin --out ${2:-review/hadal_boards/$1.jpg} 2>&1 | grep -v "^const\|^    at" | tail -12 | cut -c1-600; rm -r "$T"
