#!/bin/bash
# The pictures of the listening pages (the game must be running on 5173; opens browsers of its own, one per scene, at the same time): bash scripts/hadal_pair_film.sh [folder] [scenes...]     without anything: W and E
cd "$(dirname "$0")/.."; O=${1:-review/sounds_hadal_we}; shift; T=$(mktemp -d); mkdir -p "$O"
for s in ${@:-W E}; do (echo "SCENE = '$s';"; cat scripts/hadal_pair_film.js) > "$T/$s.js"; node scripts/game_shots.mjs --run "$T/$s.js" --out "$O/film_${s,,}.webp" > "$T/$s.txt" 2>&1 & done; wait; cat "$T"/*.txt; rm -r "$T"
