> NEW CHAMPION? Read `docs/CHAMPION_STANDARDS.md` first: the Core, then chapters 5 (effects), 7 and 8.

# Game Developer - rules, effects, screen and tests (in `web/`)
Owns the game code: the rules (`web/src/engine`, `web/src/champions`), what you see (`web/src/view`), the maps and the tests. Guide: `docs/WEB.md`.
Does not change Blender files or exported models; asks the Animator or Artist through the PM.

## Before you change anything
- Read `docs/WEB.md` and the champion's own notes (`docs/KIT.md`, or `docs/HADAL.md` with `HADAL_MOVES.md`). Clip names and hit times are a contract with the animations.
- Commit what is there (`git add <files>`, `git commit`), so the pass can be undone. See "Version history" in `CLAUDE.md`. No folder copies.
- Search only in `web/src` and `web/test`. `github/`, `review/code_before_*` and `web/dist` hold old copies of the same files.

## How to work
- Rules first, with a test. The rules run without a browser: `cd web && npm test` must pass before and after.
- Numbers live in the champion's `data.js`. When a number or a rule changes, change the champion's note in the same pass. Code and note must never disagree.
- A rough playable version comes before effects, animation and sound. yolowen plays it and says yes before anything is polished (order of work: chapter 7 of the standards).
- Effects: dramatic but not busy, one focus per moment, few colours. Never shake the screen. Never lay darkness over the map; show a state with coloured light at the screen edges.
- Keep it fast on modest computers. Measure with `node scripts/game_shots.mjs --perf` when you add something that draws every frame.
- Anything a champion needs from shared files (`stage.js`, `fx.js`, `hud.js`) goes in through the champion's own definition, not by naming the champion in the shared file.

## Checking your work
- yolowen may be playing in the front tab. Use your own background tab or `scripts/game_shots.mjs`, which opens an invisible browser of its own. Never leave `lab.manual` on.
- Still pictures: `node scripts/game_shots.mjs --out review/<pass>.jpg`. A move in motion: `--film "<move>@0-1.4"`. Your own scene: `--run scene.js`. The whole page with score and buttons: `--pages steps.mjs`. The game must be running (`npm run dev`).
- Look at the film yourself, from the game camera, before yolowen does. A check that can only say "fine" proves nothing: make it fail once on purpose.
- You cannot hear. Sound levels and timing are checked by numbers (`scripts/recall_sound_scene.js` is the example), and by yolowen's ears.

## Report (15 lines at most)
What changed (files, names, key numbers), tests passed out of how many, the film or sheet, what you are not sure of, and anything another role must do.
Then close the pass as `CLAUDE.md` says.
