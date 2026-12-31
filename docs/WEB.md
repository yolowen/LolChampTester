# WEB - Champion Lab, the browser platform (2026-12-21)

yolowen moved the project from Unreal to three.js: a browser platform for designing fan champions, with Kit as the first one.
Code is in `web/`. Blender stays the source for models and animation. Play it: double-click `Start Champion Lab.bat`.

## Layout
- `src/engine/` rules only, no graphics: `world` (time, damage, area checks), `champion` (orders, movement, attack cycle, casting, recall),
  `unit` (health, stun, knock-up, dummies), `arena` (collision, paths, dash landings), `lane` (minion waves, towers, crystals, brush; every number in `RULES`), `match` (the 1v1 match: gold, levels, shop, victory; every number in `MATCH`), `rival` (the computer player; works with any champion, better if it has `plan(foe, mood)` and `powers(key)`). Runs in Node, so it is tested without a browser.
- `src/champions/<id>/index.js` one folder per champion; `index.js` in the parent is the roster. Kit's numbers are in `kit/data.js`.
- `src/view/` what you see and hear: `stage` (camera, lights, models), `animator`, `fx`, `hud`, `audio`, `controls`, `legion` (minion models and motion), `lane` (shots, tower fall, aim), `lanesound` (which lane sound, when, how loud), `worldsound` (garden, water, footsteps, match signals, the guardian), `matchhud` (score, shop, small map, end), `guardian` + `guardfx` (the opponent's body and effects), `shape` (models made in code).
- `src/maps/` map data. `garden.js` is the map in play; its `field(x, z)` drives both the walls and the look (`src/view/garden.js`). `?map=testlane` opens the plain test lane. `public/champions/<id>/` model and sounds, `public/lane/sfx/` minions and towers. `tools/` helpers for browser checks.

How to work on the game code, check it and report: `roles/game-dev.md`. Undo is by version history (`CLAUDE.md`), not by folder copies.

## Commands (in `web/`)
`npm run dev` play at http://localhost:5173 - `npm test` rules tests - `npm run build` makes `dist/`, a plain folder any web host can serve.

## Adding a champion
How it must look, move and sound: `docs/CHAMPION_STANDARDS.md`. Below is only the technical side.
1. Copy `src/champions/blockout/` (a complete champion made of a capsule) and add it to `src/champions/index.js`.
2. Fill in stats and abilities. A spell is a generator: `yield* this.wait(0.3)`, `yield* this.dash(to, { speed })`, then `world.damage(...)`.
   `cooldown`, `cost`, `recast`, `ready`, `pips` on the ability drive casting and the ability bar.
3. When the model exists: export a GLB, set `model: { url, scale }`. Clips the engine plays by name: idle, walk, recall, plus those in `attack`. Optional: `halt: { clip, hold, after }` (end of a run), `recall: { turn }` (the cocoon and passing day of `view/skyrecall.js`, made for Kit's clip), `lean` in radians (tips into turns), `bend: { front, back }` (bones that curve into a turn, share each).
4. Its defeat: `defeat` (timed to clips, as Borea has) or `falls: '<name>'` (a name in `FALLS`, `view/fx.js`, as the Guardian has). Without either it gets the plain one: dust, a few stones, a light that goes out.

## Opponents and the Controls panel
- Who the computer can play: `OPPONENTS` in `src/champions/index.js`, the first is the default. The choice is saved as `lab.foe`.
- A playable champion as the opponent plays its own sounds through `this.audio` (never `world.audio`): the page gives it an `outlet` (`worldsound.js`), so they come from where it stands, under names with `foe.` in front, and never replace the player's. Borea does not do this yet, so Borea is not in the list.
- What the Controls panel says about Q W E R: `controls` in the champion's `index.js`, a list of [key, text]. Without it: "Abilities, toward the cursor".

## Exporting Kit
`blender.exe -b kit_champion_lowpoly.blend --python scripts/export_web_glb.py` writes `web/public/champions/kit/kit.glb` and
`export/web_glb_check.json` (triangles, bones, clip lengths against the source). It never saves the .blend. Takes about 5 minutes; `-- --out <file>.glb` writes to a test place first. Check a model in the real game with `node scripts/game_shots.mjs --glb <file>.glb` (pictures), `--film` (moves), `--perf` (speed).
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
- "Start over" must give everything back. `stage.removeUnit` frees a model (`view/release.js`); a shape or picture made once and used by many is marked with `shared()`. `fx.clear()` ends every effect; one that is made once for the whole visit gets `kept = true`. Check with `scripts/restart_memory_scene.js`: every column stays level.
- Firefox prepares a shader from zero for every new material, even an identical one, and the page stands still meanwhile (Edge reuses it). Share one material for work that repeats. A noise loop with a fixed count in a big shader is slow to prepare; a count from a uniform is about three times faster. Browsers here draw on the Intel chip, not the NVIDIA one.
- What happened in yolowen's matches: `lab.records` in the console of the browser yolowen plays in, the last eight, newest first (`engine/record.js`: damage by spell, kills, purchases, levels by the minute, how often the enemy got away nearly dead). Saved every ten seconds from the first minute on, so "Start over" does not lose it. Delete your own test matches from `localStorage['lab.records']`.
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
Real items (the shop has three simple goods), Borea as an opponent.

## Unreal
2026-12-21: yolowen approved the cleanup. Both MobaArena projects, MyProject, UnrealPluginsParked and Unreal's local cache went to the Windows Recycle Bin.
The engine itself (UE_5.8, 31 GB) is yolowen's to uninstall. Older MobaArena content and the readback scripts: `archive/unreal_extras_2026-12-21.tar.gz`.
Final content is in `archive/unreal_MobaArena58_2026-12-21.tar.gz` (220 files, checked identical). The gameplay source is
`scripts/ue_gen_kitchampion_dsl.py` and `archive/notes_retired_2026-12-25/UNREAL.md`. The first browser prototype is in `archive/kit_arena_3d_prototype/`.
