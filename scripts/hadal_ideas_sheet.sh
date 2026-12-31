# Draws the sheet of spell ideas again (needs the game running): bash scripts/hadal_ideas_sheet.sh
cd "$(dirname "$0")/.."; "/c/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" scripts/hadal_idea_props.py pack review/hadal_ideas/props.bin drawn pressed struck held reef reef2 ink lance=review/hadal_weapon/lance.npz
node scripts/game_shots.mjs --run scripts/hadal_ideas_scene.js --extra review/hadal_ideas/ideas.glb --extra2 review/hadal_ideas/props.bin --out ${1:-review/hadal_ideas/sheet.jpg} 2>&1 | grep -v "^const" | tail -4 | cut -c1-300
