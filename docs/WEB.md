# WEB - Champion Lab, the browser platform (2026-12-21)

yolowen moved the project from Unreal to three.js: a browser platform for designing fan champions, with Kit as the first one.
Code is in `web/`. Blender stays the source for models and animation. Play it: double-click `Start Champion Lab.bat`.

## Layout
- `src/engine/` rules only, no graphics: `world` (time, damage, area checks), `champion` (orders, movement, attack cycle, casting, recall),
  `unit` (health, stun, knock-up, dummies), `arena` (collision, paths, dash landings), `lane` (minion waves, towers, brush; every number in `RULES`). Runs in Node, so it is tested without a browser.
- `src/champions/<id>/index.js` one folder per champion; `index.js` in the parent is the roster. Kit's numbers are in `kit/data.js`.
- `src/view/` what you see and hear: `stage` (camera, lights, models), `animator`, `fx`, `hud`, `audio`, `controls`, `legion` (minion models and motion), `lane` (shots, tower fall, aim), `lanesound` (which lane sound, when, how loud), `shape` (models made in code).
- `src/maps/` map data. `garden.js` is the map in play; its `field(x, z)` drives both the walls and the look (`src/view/garden.js`). `?map=testlane` opens the plain test lane. `public/champions/<id>/` model and sounds, `public/lane/sfx/` minions and towers. `tools/` helpers for browser checks.

## Commands (in `web/`)
`npm run dev` play at http://localhost:5173 - `npm test` rules tests - `npm run build` makes `dist/`, a plain folder any web host can serve.

## Adding a champion
1. Copy `src/champions/blockout/` (a complete champion made of a capsule) and add it to `src/champions/index.js`.
2. Fill in stats and abilities. A spell is a generator: `yield* this.wait(0.3)`, `yield* this.dash(to, { speed })`, then `world.damage(...)`.
   `cooldown`, `cost`, `recast`, `ready`, `pips` on the ability drive casting and the ability bar.
3. When the model exists: export a GLB, set `model: { url, scale }`. Clips the engine plays by name: idle, walk, recall, plus those in `attack`. Optional: `halt: { clip, hold, after }` (end of a run), `lean` in radians (tips into turns), `bend: { front, back }` (bones that curve into a turn, share each).

## Exporting Kit
`blender.exe -b kit_champion_lowpoly.blend --python scripts/export_web_glb.py` writes `web/public/champions/kit/kit.glb` and
`export/web_glb_check.json` (triangles, bones, clip lengths against the source). It never saves the .blend.
glTF cannot store the wing's translucent shader or the cards' math node; the script rebuilds all three materials as plain ones.

## Animation loop
Edit `scripts/anim_lib.py`, preview with `scripts/anim6_sheet_bg.py -- --build` (does not save), build into the .blend, run `export_web_glb.py`, reload the page.
Works in background Blender: Blender must be CLOSED so two programs do not save the same file. `web/tools/shot-server.mjs` saves in-game sheets to `review/`.

yolowen may be playing in the front Browser tab: run checks in your own background tab, and never leave `lab.manual` on (it freezes the game).

## Facts worth keeping
- 1 unit = 1 League unit = 1 cm. x = screen right, z = screen DOWN. The model faces +z at yaw 0. Unreal (x, y) = here (z = -x, x = y).
- Camera: 56 degrees down, 2250 away, vertical field of view fixed at 40.1 degrees (= 66 wide on 16:9). Size lock 0.6 = `model.scale` 60.
- The rules advance in steps of at most 1/120 s, so timings hold at any frame rate. Tested at 30, 60 and 144.
- Clip fades keep weights adding up to 1 even when interrupted; otherwise the bind pose leaks in.
- A hidden browser tab or covered window is throttled to a few fps. That is not the game: set `lab.manual = true` and step with `lab.frame(1/60)`.
- Spells look for targets in `world.enemies` (no towers); basic attacks and the mouse use `world.targets` (towers too, and only what the team can see).
- Attack range is centre to centre (150 on the ground, 250 flying), as yolowen played it in Unreal, not League's edge to edge.

## Changed on purpose from the Unreal version
- Nosedive (Q in the air) and R cross walls and land on the nearest open ground (Unreal stopped at walls). Mantle (Q on the ground) is stopped.
- An ability may have `form(champion)`: other name, text and range on the same key and cooldown while some state lasts. Read it with `champion.ability(key)`.
- W and R cooldowns are KIT.md's 16 s and 110 s (Unreal had 14 and 90). HP 620 (Unreal had 650).
- A basic attack hits one target. Unreal hit every dummy in front. Energy and stacks only come from attacks that land.
- Every spell has the 0.35 s press buffer that only Q had. New: walking around obstacles, attack-move, stop, camera unlock.

## Not built yet
Enemy champions, levels and ranks (the tables are there, rank 1 is used), gold and items, footsteps and ambience, a death animation for Kit.

## Unreal
2026-12-21: yolowen approved the cleanup. Both MobaArena projects, MyProject, UnrealPluginsParked and Unreal's local cache went to the Windows Recycle Bin.
The engine itself (UE_5.8, 31 GB) is yolowen's to uninstall. Older MobaArena content and the readback scripts: `archive/unreal_extras_2026-12-21.tar.gz`.
Final content is in `archive/unreal_MobaArena58_2026-12-21.tar.gz` (220 files, checked identical). The gameplay source is
`scripts/ue_gen_kitchampion_dsl.py` and `docs/UNREAL.md`. The first browser prototype is in `archive/kit_arena_3d_prototype/`.
