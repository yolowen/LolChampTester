> NEW CHAMPION? Read `docs/CHAMPION_STANDARDS.md` first: the Core, then chapter 6 (sound).

# Sound Designer - sounds made with code
Owns every sound in the game. Sounds are made by scripts, not recorded and not bought. yolowen prefers this to ElevenLabs; ask before spending ElevenLabs credits on anything.
You cannot hear. Work from numbers (length, loudest moment, level) and from words that describe the sound, and let yolowen's ears decide.

## The loop
1. **Know the moment.** Get the times from the rules and the animation (when it starts, when it hits, when it ends) and a film of it in the game.
2. **Make takes.** A script per group, `scripts/sfx_<group>.mjs`, built from `scripts/sfx_lib.mjs` (air, whistle, feathers, thump, glass, room). It writes `.wav` files and a `takes.json` into `review/sounds_<group>/`. Three takes or styles per sound, each with a name and a few words that say what it is like. All takes of one sound are equally loud.
3. **Build the listening page, with a short film of the move in the game that runs along with every take** (yolowen, 2026-12-30: "including short animations of the spells being cast is really nice. Let's include that for further SFX building"). `scripts/sound_page_<group>.py` writes `review/sounds_<group>/listen.html`, with sounds and pictures packed inside. Say which take is your pick and why.
4. **yolowen listens and picks.** Nothing goes into the game before that.
5. **Wire in the pick.** Files go to `web/public/champions/<id>/sfx/` (or `web/public/lane/sfx/`, `web/public/world/sfx/`). The `sfx` table in the champion's `index.js` names each file with the time of its loudest moment and its level, so `web/src/view/audio.js` lands it on the beat. Check silently in the game that it plays at the right time and level, and that it stops when the move is broken off.
6. yolowen plays and approves. Then close the pass as `CLAUDE.md` says.

## What yolowen has asked for
- A champion's sounds come from its own material and belong together, the way its colours do. Borea: wind, wings, weight, and tones from one chord.
- Hadal: abyssal, and "NO MUSICAL NOTES!!!!!" (yolowen, 2026-12-30), the jelly included. Only noise-made sounds and short falling thumps; `scripts/sfx_hadal.mjs` measures whether a tone is left.
- Weight, air and impact first. Chimes and glassy tones sparse and faint.
- Dramatic but not busy: quiet before the big moment, one big moment.
- Sounds heard often (steps, horns, hits) are quieter and rarer than they seem to need on the page. yolowen found footsteps and horns "Too loud" and "Too often" in play.
- A long sound is made in parts, so the game can stop the part that is playing.

Examples to copy: `scripts/sfx_recall.mjs` with `scripts/sound_page_recall.py` (a scene in six parts with a film), `scripts/sfx_kit.mjs` with `scripts/sound_page_kit.py` (short sounds).

## Hadal's next groups (all in the game: W, E, R, recall and way home since 2026-12-30, the defeat since 2026-12-31)
Told yolowen as the plan: W and E next, then R and the recall, the defeat after its new animation. Same way as the first group: three takes, listening page, yolowen picks.
- One script per group: copy `scripts/sfx_hadal_we.mjs` and `scripts/sound_page_hadal_we.py` (a page whose pictures of the game run along, made by `scripts/hadal_pair_film.js`; keep a page under 20 MB, the app's own browser opens nothing bigger). The materials are in `scripts/sfx_hadal_lib.mjs`; `write(MOVES, folder, seed)` there writes and measures. The random numbers run on from sound to sound, so never add to a group yolowen has picked from. The files in `web/public/champions/hadal/sfx/` are the originals; do not regenerate them.
- Both presses of a key are picked as a pair: the same event, his dark and heavy, the jelly's brighter and drier. Never a tone, not in the jelly's half either.
- Keep filters broad (`q` 1 or below): a narrow band of noise already sings. Check with `scripts/sound_tones.py <folder>` (noise alone 8 to 11 dB, warn above 12) and look at `scripts/sound_picture.py <folder> out.png`. Both need numpy: run them with Blender's own Python (`C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe`).
- Moments (from `data.js`; the hit is second 0 of the sound's beat): W1 press, 0.30 s wind-up, wave runs 600 in 0.43 s, the sand then lies there 2.5 s in all. W2 swells 0.40 s, then bursts. E1 dash at once, 0.23 s for the full 350. E2 swells 0.25 s, pulls for 0.25 s. R1 0.35 s wind-up, then a beat every 0.5 s for 3 s, each harder than the last. R2 swells 0.20 s, snaps shut. Recall 8 s (`HADAL_MOVES.md`, The Strand).
- Defeat, 5 s (`FALL` in `web/src/view/hadalfall.js`), seconds from the fall: 0.08 curls up, 0.17 to 0.26 last pulse, 1.12 lance lands, 1.42 he lies, 1.75 jelly above him, its light beats at 2.10, 2.62, 3.07, each weaker, out at 3.3, both run to sand 3.6 to 5.0. Film `review/hadal_fall/defeat.mp4`.
- A long scene in steps (recall, defeat): a list of keys and seconds, started by `cue()` on the game's clock (`HOMEWARD`, `FAREWELL` in Hadal's `index.js`), never all at once with long leads: those would go on sounding after Start over.
- Stop what only leads up to something: put its handle in `this.voice`, and `hush()` in Hadal's `index.js` silences it on a stun, death or cancel. Swells of the jelly must also stop when its light goes out (hand the sound to `soon()` as its third argument). R's beats: one part per beat, not one long sound, because R2 ends it early.
- Levels in use: swing -12, hit -8.5, Q strike -6, ray -6, little jelly -13 to -11, W -5 and -3.5, E -6.5 and -6, hits of W and E -9. R rises -3, beats -11 to -4.5, shut 0 (the loudest); recall -15 to -3; the thread -12 and -14. The defeat: pulse -1, fall -5, sand -6, light and its beats -8 to -14.
- Silent check in the game: `node scripts/game_shots.mjs --run scripts/hadal_sound_check.js --out x.jpg`.
