# LOG — one entry per pass, newest first. 3–5 lines each. Renders of the latest pass are in renders/current/.

## 2026-12-22 - Lane sounds are in the game (signed off by yolowen 2026-12-22: "Feels right")
yolowen: "Use your picks" (Stone on stone, Soft flame, Mortar, Rockfall, Angry crystal, Slow collapse). Files: `web/public/lane/sfx/`. Rules, levels and hooks: `web/src/view/lanesound.js` (`LANE_SFX`, `GAP`, `DUCK`, `heard`). It only decides, `audio.js` plays.
`audio.js`: two sound sets (champion, lane), so changing champion keeps the lane's; `play(key, lead, rate, { db, pan })` for sounds out in the world. `soft: true` in a champion's `sfx` = the lane does not step back for it (Kit: swing, pickup, dust).
`scripts/lane_mix.mjs` now uses the game's own `LaneSound`: 151 of 151 sounds as in the approved scenes, 2 of them 5 dB louder (they start just before Kit's sound is known).
Checked in the browser: about 10 lane sounds a second in a clash, loudest moment 0.66 of 1 (no clipping), none failed to play, no errors. 66 tests. Rollback: `review/code_before_lane_sounds/`.
Lesson: yolowen may already be playing in the preview tab. Test in a tab of your own (`tabs_create`), never in theirs.

## 2026-12-22 - Sounds for minions and towers, made by code (yolowen took the PM's picks, built above)
yolowen: "Lane sounds". Three styles each for hammer soldiers, monks, cannon turtle, falling apart, tower (warning, shot, hit) and the tower's fall. Page: `review/sounds_lane/listen.html`. No chimes: a last hit by Kit is a louder, sharper crack instead.
PM's picks: Stone on stone, Soft flame, Mortar, Rockfall, Angry crystal, Slow collapse. Made by `scripts/sfx_lane.mjs <group>` (all takes of one part equally loud), `scripts/lane_mix.mjs` (two scenes from the real rules), `scripts/sound_page_lane.py`.
Crowd rules (now in `web/src/view/lanesound.js`): a raw clash makes about 17 minion sounds a second, so equal sounds keep a gap (`GAP`), pitch varies 5 %, minions drop 5 dB while Kit's own sounds start (`DUCK`), level falls with distance (`heard`), the tower's warning is always at full level.
Still silent, not part of this set: a tower standing up again, wave start, Kit's defeat, footsteps, water and birds.

## 2026-12-22 - Minions, towers and brush are playable (in the game, signed off by yolowen 2026-12-22: "Feels right")
yolowen chose "Temple Guard". Rules: `web/src/engine/lane.js` (all numbers in `RULES`). Bodies and motion: `web/src/view/legion.js`. Shots, dust, tower fall, aim: `web/src/view/lane.js`. Sheet: `review/minions_towers.jpg`.
Waves: 3 melee + 3 casters per side every 30 s, a cannon turtle in every third. They target minions first, then towers, then Kit. Left alone, a 15-minute war stays even. Panel switch "Minions and towers"; off = the old practice lane with three dummies.
Tower: 3000 health, shoots minions first, each shot in a row on Kit hurts 40 % more. Near it a range ring shows; red ring + beam + spinning mark = it aims at Kit. Only basic attacks hurt it, spells do not. Falls, stands again after 60 s (practice map). Knock-ups, dust and stuns work on minions only.
Brush hides whoever stands in it until an enemy steps into the same patch, or for 1 s after they hurt someone. Kit gets a "Hidden" tag. Kit can die now: back at the base (behind the blue tower) after 6 s; the base heals; recall leads there. Last hits are counted at the top.
Motion: march, hammer wind-up and smash, staff cast, cannon recoil, death = the stones burst apart from the last pose and sink. All poses go to the graphics card as one small picture: one draw per kind of minion.
Movement: own minions step aside for Kit, enemy ones are walked around (`flow` in champion.js). Fixed on the way: an order onto Kit's own spot stopped the game (`Arena.clearLine`). A random player ran one hour of game time without errors. 61 tests.
Stand-ins: Kit's defeat is only light and the old flinch clip, no real death animation yet. Tower damage numbers and Kit's health are first guesses. Rollback: `review/code_before_minions/`.

## 2026-12-22 - Minions: three families to choose from (yolowen chose Temple Guard, built above)
yolowen: "Minions and towers". Looks first, then rules. `web/prototypes/minion_looks.js` (made in code, no downloads): Temple Guard, Sproutlings, Beetle Legion, each with melee, caster and siege in blue and red. Sheet: `review/minion_looks.jpg`, real map, real Kit.
PM's pick: Temple Guard (belongs to the ruins and towers, serious enough next to Kit). Beetle fireflies have wings, so they can be confused with Kit in a crowd.
Size 1.15 on the raw models. Triangles per minion: about 700 to 1000 (Guard), 2000 to 3300 (the others). Lesson: a light orange-red turns brown on the path, the enemy red must be crimson.
For the build, after the choice: moving parts and walk, attack, death motion; waves (3 melee, 3 casters, a siege minion now and then); towers that shoot, warn and break; brush that hides. `src/view/shape.js` is the model helper, shared with view/garden.js.

## 2026-12-22 - Sunken Garden is the playable map (in the game, signed off by yolowen 2026-12-22: "Feels right")
yolowen chose "Sunken Garden". Now real: `web/src/maps/garden.js` (layout, `field`, heights, obstacles) and `web/src/view/garden.js` (everything you see, made in code). Sheet: `review/garden_map.jpg`.
Walls: `engine/arena.js` turns a map's `field(x, z).wall` into true distances on a 25-unit grid, so walking, path finding and dash stops work on any shape. Boxes and circles still work. `?map=testlane` opens the old lane (the tests still use it).
Layout: closed lane, river pool with waterfall (right, up-screen), jungle nook behind a broken arch (right, down-screen); R crosses the wall between them. Two towers (ally blue at the bottom, enemy red at the top), five brush patches, columns that block.
Checked in the game: Mantle stops at the cliff, R goes pool to nook, Kit walks round towers, brush bends away from whoever stands in it. 52 tests.
SIGHT RULE: the camera looks up-screen, so something h high hides the ground for 0.67 h behind it. Every tree and bush is tested against that (`seen` in view/garden.js), and cliffs are lower below open ground. Before it, Kit vanished in half the nook. Of 694 open spots 13 now hide Kit's head, all right behind a tower or a column.
Speed at 1600x900 on yolowen's PC, hidden tab, picture read back each frame: 13 to 15 ms (old lane 8, same scene before slimming 21). 0.9 to 1.2 million triangles (the look mock-up had 2.6). What helped: matte shading, tiles off screen skipped, leaves only on the upper half, coarser rocks. Map build 0.3 s. In yolowen's visible tab (853x1404 pixels, Intel graphics, standing still): 4.5 ms a frame, slowest 11. A second busy tab drags it down to 16 fps, so close test tabs before judging speed.
Not done: towers do not shoot and cannot be hit, brush does not hide anyone, no minions, no water or bird sounds. Rollback: `review/code_before_garden/`.

## 2026-12-22 - Arena: three looks to choose from (yolowen chose Sunken Garden, built above)
yolowen: "Start the arena". `web/prototypes/arena_looks.js` draws the lane in code (no downloads): Moonlit Mothwood, Amber Highlands, Sunken Garden. Sheet: `review/arena_looks.jpg`, game camera, real Kit and W. PM's pick: Mothwood.
Shared layout in `field(x, z)`: lane, four brush patches, river mouth on the right edge of the lane, second jungle opening, tower. Ground is painted once by a shader into one picture.
Looks only: walls, brush and tower do nothing yet. For the real build: collision from the same `field` (arena.js knows only boxes and circles), brush rules, two towers or one, and speed (2.6 million triangles, 12 to 14 ms a frame at 1600x900; aim for a third: skip what is off screen, fewer leaves).
Lessons: the ground must be darker and greyer than Kit; leaves need the same light on both sides or half go black; the river opens onto the lane, it does not cross it.
Checked from a second server with its own cache (`--config`, port 5174, no hot reload) so yolowen's tab never reloads.

## 2026-12-22 - Updraft's own sounds, made by code
yolowen on pass 12: "Yes, do the sounds". `scripts/sfx_updraft.mjs` + `scripts/sound_page_updraft.py` -> `review/sounds_updraft/listen.html`: wingbeat (Deep breath, Storm front, Thunderclap) and dust shake
(Dry rustle, Gold dust, Falling sand). PM's picks: Deep breath + Gold dust. No notes in any beat. Levels kept below the Nosedive crash.
yolowen: "Use your picks", so Deep breath (`Updraft_beat.wav`) and Gold dust (`Updraft_dust.wav`) are in the game. `updraft` replaces `takeoff` + `slam` for W only; `dust` starts 0.56 s after W while the clip
is still `updraft*`. `Audio.play` now returns a handle with `stop()` (short fade), so a dive or an attack cuts the dust. In the running game: beat on the push, dust 0.40 s later, mix peak 0.68 (Nosedive crash 0.74),
no console errors. 47 tests. Hidden browser tabs run at 1 fps: drive frames from the audio clock when timing sound there. Signed off by yolowen 2026-12-22 ("W is done"). Rollback: `review/code_before_updraft_sounds/`.

## 2026-12-22 - Animation pass 12: Updraft gets its own wingbeat
yolowen on the first playable W: "Good, animate it". Two clips in `Anim._updraft`: `updraft` (40 f, idle -> fly) and `updraft_air` (32 f, fly -> fly): coil f5, push f7, upright f12 (the W1 idea pose),
hang to f17, then the wings shiver and shed the dust, one light beat, hover. Passive flight keeps `takeoff`, Nosedive keeps `climb`. Effects follow the clip: wings charge in the coil, five puffs of
glitter with the shiver (`charge`, `puff` in `moth.js`; an attack or a dive cuts them short). First crouch put a foreleg joint through the floor; the front is higher now.
46 tests, GLB check clean, no console errors. Longest W frame 30 ms (one dropped frame on the burst). Sheet: `review/web_anim12_updraft.png`. Sound is still the stand-in. Approved by yolowen 2026-12-22 ("Yes, do the sounds").
Rollback: `kit_champion_lowpoly_pre_anim12.blend`, `review/code_before_anim12/`.

## 2026-12-22 - New W: Updraft + Moth Dust, and dust on R (first playable version)
yolowen: "Let's combine updraft with moth dust. It would be a cool synergy if moth dust is also applied when dashing with R."
Rules in docs/KIT.md, numbers are starting points. Engine: `Unit.push` (slides, walls stop it); pushed dummies walk back at 325 u/s, so slows can be seen. Effects: `web/src/view/moth.js`, `Glow.haze`.
45 tests. 21 patches on screen: 5.8 ms a frame against 3.8 idle on yolowen's PC. Sheet: `review/web_updraft.png`. Animation is still the old take-off (climb in the air), sound is a stand-in. Waiting for yolowen.
First haze was neon paint with bands; fixed with fine noise and low cover. Rollback: `review/code_before_updraft/`.

## 2026-12-22 - Pose ideas for a new W (inspiration stills; no game, clip or model change)
With the dive on Q, W only takes flight. yolowen: "Show me W ideas". Rule for all six: W still takes flight, because Nosedive needs it; the takeoff gets a job the kit lacks.
`review/pose_ideas_w.png` (full size in `review/pose_ideas/w*.png`): W1 Updraft (knock away), W2 Barrel Roll (dodge), W3 Silent Flight (vanish, only the shadow shows), W4 Moth Dust (slowing trail), W5 Hunter's Mark (one prey), W6 Aurora Curtain (wall of light).
Re-render: `pose_ideas_render.py ... w` (poses in `scripts/pose_ideas_w.py`). PM's pick: Updraft, second Barrel Roll. yolowen chose W1 + W4, see above.

## 2026-12-22 - Kit rework: Q has two forms
yolowen: "when grounded - not flying - it is the mantle pounce. When flying however, it turns into the nosedive. We should carry the W logic over as well - the Q cooldown gets reset once per R cast."
Q in the air = the old W dive, numbers unchanged, now on Q's cooldown and rank. Dive charges are gone. R resets Q once; PM's reading: if Q is ready at that moment the reset is kept for the first dive, so R is still worth two dives.
W = take flight for 3 s, nothing else. Engine: `form` on an ability and `champion.ability(key)`; the spell bar changes name, text, range and colour. 39 tests.
No longer played: pounce_air, mantle_air (still in the GLB). Balance to watch: dive every 7 s instead of 16; W has little left. Waiting for yolowen.
Rollback: `review/code_before_q_two_forms/`.

## 2026-12-22 - Animation pass 11: calmer movement, folded wings, smooth turns
yolowen on pass 10: squash and stretch "reads more as goofy and unserious"; fidget "looks really good" (idle2 approved, unchanged); wings opening every step make "the profile way too large"; turning "looks really cool", "do another pass to make it smoother".
Body scale in all movement clips cut to a quarter (`_grave`, `CALM`), legs stretch at most 1.16, less bounce and sway. Run = low lope, wings folded: span 3.2 m mean / 3.9 max (was 7.4 / 9.6), hips bounce 0.29 m (was 0.57). Stop: span 5.2 m max (was 8.1).
Turn: `yaw` still snaps (aim and hits exact), the drawn body follows `viewYaw` on a critically damped spring; `lean` and `bend` come from its turning speed; `Curve` in stage.js bends spine/neck/head into the turn, tail trails. Shares per bone in the kit's `bend`. Attacks and spells turn it at once.
Fades: walk 0.20, stop 0.18 in / 0.25 out, hover <-> forward flight 0.35. Largest one-frame joint step at the stop 34 -> 17 deg, into the run 29 -> 22. 37 tests, 2.8 ms a frame of script time.
Lesson: judge squash and stretch in motion, not on stills. With the scale gone, deep crouches push the elbows through the floor: raise the hips. Approved by yolowen in play 2026-12-22 ("Feels right").
Rollback: `kit_champion_lowpoly_pre_anim11.blend`, `scripts/anim_lib_pre_anim11.py`, `export/kit_pre_anim11.glb`, `review/code_before_anim11/`.

## 2026-12-22 - Animation pass 10: movement, standing, arriving, leaving
yolowen: count what is left from Unreal, make new ones, "Walking, flying", squash and stretch like the attacks, "characteristic and dramatic so it reads unique from the camera angle".
Count: 7 clips the game still played were Unreal-era (idle, idle2, walk, fly, land, recall, spawn). Idle's first pose is kept, the approved ground clips start and end on it. Forward flight had no clip of its own. All replaced; two new: `fly_move`, `halt`.
Unused leftovers still in the GLB, never played: tailflip, cast, cast_air, hit, attack, pose_*, test_wing_fold.
Walk = lope, 2 bounds per 41 f loop (coil, spring with wings a blade, wings thrown open, catch). Hover = 0.8 s beats, talons hanging. fly_move = two beats + glide. Land/spawn = brake, slam, shake. Recall = cocoon, burst, launch.
Tools in anim_lib.py: `around` (looping key poses), `reach_paw` (leg stretches before the heel lifts), `unsquash` (planted paws stay put under hips scale; set `P.sq`), `leg_mix`. Old `fly` = `_fly5`, still the anchor of the approved air clips; the game fades 0.22-0.25 s into the new loops.
Game: `Kit.baseClip` picks fly/fly_move, `def.halt` (skid after a run over 0.3 s), `updateLean` (18 deg ground, 34 deg air). Built by `scripts/anim10_build_bg.py`. 35 tests, no jump above the approved takeoff's.
Sheet: `review/web_anim10_movement.png`. NOT yet judged by yolowen in motion.
Rollback: `kit_champion_lowpoly_pre_anim10.blend`, `scripts/anim_lib_pre_anim10.py`, `export/kit_pre_anim10.glb`, `review/code_before_anim10/`.

## 2026-12-22 - Quieter chimes
yolowen on the full set: "Sounds okay. I think we should tone down the chime motifs, especially for Q and W takeoff."
Notes now sit behind the impact: softer starts, shorter, much quieter in Mantle slam, takeoff (three low notes, no bells), landing, claw hits, heavy hit and all of R. Feather pickup 3.5 dB quieter. Impacts and timing unchanged.
Measured as ring after the hit above the same sound without notes: slam 8.2 -> 0.9 dB, takeoff 2.3 -> 0.2, dash 6.9 -> 1.9, brake 8.0 -> 2.1. Chime level approved by yolowen 2026-12-22 ("That's right").
Lesson: one glowing chord is special, a chime on every move is a motif that wears out. Keep notes for moments that need a signal.
Rollback: `review/sounds_before_quieter_chimes/` (all 21 .wav files as they were).

## 2026-12-22 - Sounds for attacks, takeoff, landing, W and R, made by code
yolowen: Q and E sounds "way better than what I had ElevenLabs running originally", redo the rest. Three styles per move on `review/sounds_kit/listen.html`; yolowen: "Use your picks".
In the game: Claws of light (3 swings, 3 hits in turn, own heavy pair; 1.1x pitch in the air), Rising light (takeoff), Fading light (landing), Meteor (W: climb, fall, crash), Aurora (R: charge, dash, strike, stop).
Bug fixed in `audio.js`: sounds without a lead started up to 0.05 s late. Real-time run in the game: every part on its moment, scream ends on the crash, mix peak 0.74, no console errors. 33 tests.
Lesson: claws need bright energy (5 kHz and up) or they sound like thuds; keep W crash above the Mantle slam in total energy. Measure at the browser sample rate (96 kHz here), not 48 kHz.
Rollback: old .mp3 files in `web/public/champions/kit/sfx/`, no longer loaded.

## 2026-12-22 - Sounds for Mantle (Q) and Feather Fan (E), made by code
ElevenLabs was down, so yolowen asked for code-made sounds. `scripts/sfx_synth.mjs`: layered noise bands, gliding whistles, feather grains, falling low tones, glassy tones from one A major pentatonic scale.
yolowen chose "Use your picks": pounce Heavy, slam Burst of light, throw Blades, pickup Glass. New in the game: pickup sound, up to 8 rising steps, 0.09 s apart, back to the first after 1 s of quiet.
`audio.js`: .wav files and a play rate. Checked in the real game: slam peak 0.225 s after the cast, five separate chimes, mix peak 0.68, no console errors. 31 tests.
Lesson: plain noise bursts look (and sound) like static; a thin gliding whistle gives the swoop of the approved dive sound. The PM cannot hear: check spectrograms, let yolowen judge. Approved by yolowen in play 2026-12-22 ("Sounds great").
Rollback: the old files are still in `sfx/` (Q_tailflip_1-4, E_icicle_feathers_1), no longer loaded.

## 2026-12-22 - Animation pass 9: basic attacks chain, claw light
yolowen: VFX on the autoattacks in the same visual language, smoother transitions, "the champion still defaults to its idle animation between autoattacks".
Two causes. (1) Rule bug: the attack started at full reach, then Kit walked the last 5 units after the hit, and any step cuts the attack clip -> walk -> idle. Now in reach = stand still
(`updateMove`). (2) Every attack clip began and ended in ready(). Now each ends in the coil the next claw starts from (`chained`, LOAD1/LOAD2/LOW and AIR_* in anim_lib.py), wings half open.
New loop clip `stance`: low combat crouch held 2.5 s after the last swing, then a 0.45 s ease into idle (`def.stance`). Built by `scripts/anim9_build_bg.py`; 36 actions.
Light: `web/src/view/claws.js`. `swipe` follows the claw from 0.6 of the wind-up (engine hook `onAttackSwing`), `hit` = three slashes + flakes + flash; heavy = both claws crossing in an X with
a ground ring; flying adds a violet ring. Damage, range, hit times and attack timer unchanged. 30 tests. 2560x1600: 13 ms between hits, 17 ms (90 %: 19) while a slash is lit.
Lesson: vertical arcs straight ahead of Kit foreshorten to little bars from the game camera; sweep from the sides. Lift cuts 150 units toward the camera or the target hides them.
Sheet: review/web_anim9_attacks.png. Approved by yolowen 2026-12-22 ("Look fantastic, well done"). Pass 8 (Q, E) approved by yolowen as well.
Rollback: kit_champion_lowpoly_pre_anim9.blend, scripts/anim_lib_pre_anim9.py, export/kit_pre_anim9.glb.

## 2026-12-22 - Animation pass 8: Mantle (Q) and Feather Fan (E)
yolowen played the rough version: "Good, animate them". Six new clips in `scripts/anim_lib.py`, saved into the .blend by `scripts/anim8_build_bg.py` (35 actions now):
pounce / pounce_air 8 f (ends exactly on the 0.225 s hit), mantle 25 f, mantle_air 22 f, fan / fan_air 21 f. Built pose to pose (`Anim.through`), new `Pose.WS` = wing stretch, 1.46 at the slam.
Lesson: the mantling owl as drawn in the still (wings pitched forward) goes edge-on and shrinks from the game camera; pitched back about 46 deg the faces turn up and it reads huge.
Game: slam light now runs past the wing tips, wings and light sweep with the throw, take-off ring restyled to match R. Kit faces the throw for 0.3 s while walking on
(`holdFace`), and the leap is not cut short by walking (`breakAfter`). Damage, ranges, cooldowns and hit times unchanged. 27 tests pass, every seam 0.0, old clips same lengths.
Sheet: review/web_anim8_q_e.png. Not signed off: yolowen's eyes at full speed; Q and E still have their old sounds.
Rollback: kit_champion_lowpoly_pre_anim8.blend, scripts/anim_lib_pre_anim8.py, export/kit_pre_anim8.glb.

## 2026-12-22 — Q Mantle and E Feather Fan, rough playable version (waiting for yolowen)
yolowen picked "Mantle + Feathers", then "Build it" on the draft in docs/DESIGN_Q_E.md. Rules in `web/src/champions/kit/`, effects in
`web/src/view/hunt.js`. New engine features any champion can use: root, slow, shield. Stand-in clips: dive, slam, cast. Old Q / E sounds
still play. Feather gathering widened from 200 to 240 so the main combo returns all five. 26 tests pass, trial build fine, nothing left behind
after use. Frame time at 2560x1600 with yolowen's tab also open: 13-14 ms idle, about 16 (up to 20) with feathers lit; recheck with one tab.
Sheet: review/q_e_rough_playable.png. Not signed off: feel, numbers, all looks. Next: yolowen plays, then animations.

## 2026-12-22 - Glow and spell light test on R only (switch in the game panel, on by default)
yolowen asked whether effects like the pose stills could run in the game, and chose a test on R. Sheet: `review/web_glow_test_r.png`. APPROVED by yolowen ("Keep it"): this is the effects style for R and the base for the new Q and E.
`web/src/view/glow.js` = glow drawing, a pool of 3 spell lights, `ribbon` and `motes` shapes, usable by any spell. `web/src/view/ace.js` = R's effects. The `ace*` functions in `fx.js` pick glowing or plain. Wings light up through `model.glow` (the wing material's name).
Rules, timings, damage, clips and kit.glb unchanged. Switch off = the previous R effects. The glow drawing runs only while a glowing effect is alive.
Three's stock bloom cost ~23 ms a frame at 2560x1600 on the laptop's Intel graphics (the browser does not use the RTX 5080), so glow.js has its own: ~13 ms during R, ~7.5 ms with the switch off. Limit for 60 fps is 16.7 ms.
Look rules learned: on bright sand use deep colours, a thin white core and high `cover`, or everything turns pastel; keep the trail behind Kit so the silhouette reads.

## 2026-12-22 - Pose ideas for a Q and E redesign (inspiration stills; no game, clip or model change)
yolowen approved pass 7 ("The new R animation and VFX look really cool") and says passive, flying W and R fit the theme, but Q and E feel tacked on; asked for dramatic poses as inspiration.
Six stills on the real model, `review/pose_ideas_q_e.png` (full size in `review/pose_ideas/`): Q1 Mantle, Q2 Gale, Q3 Comet Tail, E1 Aurora Flash, E2 Feather Fan (yolowen's 2026-11-08 idea), E3 Moth to the Flame.
Re-render: `scripts/pose_ideas_render.py` (poses in `scripts/pose_ideas_lib.py`; background Blender, never saves). `P.aim` points a wing exactly where wanted. A wrapped-wing cocoon was tried and dropped: stiff wing plates cannot wrap.
From the game camera Flash and Gale read best, Mantle is smallest. NOTHING CHOSEN YET: yolowen picks the direction; Q and E stay as they are until then.

## 2026-12-22 - Prompts updated for Claude Opus 5.6 (role briefs, skills, README; no game or model change)
yolowen confirmed one behaviour from Anthropic's guide: visuals come out too plain. Visual briefs now ask for a polished result, the PM sends back plain
work, and the Blender pass keeps improving instead of stopping after two rounds. yolowen reported none of the guide's other behaviours, so that wording is untouched.
Also approved: briefs moved from Unreal to the browser game, Artist palette matched to BRIEF (no eye-mask, no eyespots), Unreal role and skill marked retired.
Originals: `archive/prompts_2026-12-22/`.

## 2026-12-22 - Animation pass 7: Aerial Ace (R)
yolowen approved pass 6 ("so much better and impactful"), made dramatic animation the standing rule (BRIEF.md, roles/animator.md) and asked for the same on R.
brace (10 f, unchanged length): slams low, wings snap to full span, hauled back 0.44 m like a drawn bow, release. dash (13 f loop): one full corkscrew roll behind
outstretched claws (limb stretch 1.45). NEW clip `dash_end` (17 f): wings burst open, body rears, both claws rip apart, settles on fly. 29 actions in the .blend now.
Game: `ROLL` 0.4 s clip rate-matched so every dash is exactly one roll; wingtip ribbons (`fx.spiral`), closing ring on the wind-up, dust and ring at launch and brake.
Damage, range, speed, stun and lockout untouched; dash_end never blocks input. Checked: 18 rules tests, all seams 0.0, `review/web_anim7_aerial_ace.png`.
Known: elbows dip about 0.13 m (8 units in game) into the ground at the bottom of the crouch. UNVERIFIED: yolowen's eyes; no new sound made for the brake.
Rollback: `kit_champion_lowpoly_pre_anim7.blend`, `scripts/anim_lib_pre_anim7.py`, `export/kit_pre_anim7.glb`.

## 2026-12-22 - Animation pass 6: bigger, fiercer attacks, takeoff and dive (PM working from the Animator brief)
yolowen, after playing the browser version: better, now go further: ferocious swipe, dramatic takeoff, more aggressive posture when the dive begins.
Rebuilt 9 clips in `scripts/anim_lib.py`, lengths and hit frames unchanged. attack1/2: whole body wrings about 45 deg each way, lunge 0.5 m, claw sweeps outside the body
outline, striking limb stretches to 1.75x at the hit (new `Pose.LS`). attack3 rears 50 deg then crashes down. Air rakes bank hard. takeoff: 0.2 s crouch with wings thrown
up, launch on one down-stroke, hang with wings spread. climb: rears up with claws bared, then tips into a steeper `dive`; `slam` re-matched to it. Every seam 0.0.
Game: Kit leaves the ground (hover, ring, dust, sound peak) when the crouch releases, `LAUNCH` 0.2 s; flying bonuses still start at once.
Checked: 18 rules tests, GLB check, in-game sheets `review/web_anim6_attacks.png`, `review/web_anim6_fly.png`. Elbows dip up to 0.1 m (6 units in game) into the ground at full lunge.
UNVERIFIED: yolowen's eyes. Rollback: `kit_champion_lowpoly_pre_anim6.blend`, `scripts/anim_lib_pre_anim6.py`, `export/kit_pre_anim6.glb`.

## 2026-12-21 - Moved to the browser: Champion Lab, first playable (PM)
yolowen: rework the project into a web platform for designing fan champions; drop Unreal; lose nothing; name roadbumps early. Built `web/` (three.js 0.188, Vite 8):
rules engine, Kit with Q/W/E/R/passive and the League attack chain, template champion `blockout`, test lane, HUD, the 11 approved sounds. Kit exported by
`scripts/export_web_glb.py`: 2.19 MB, 11,606 tris, 32 joints, 26 clips at source length. 18 rules tests pass (attack interval and hit time at 30/60/144 fps, damage,
Q/W/E/R per KIT.md, stutter-step, walls). Browser checks with real clicks and keys: attack chain, all spells, recast, held right-click, attack-move, stop, recall,
zoom, champion switching; no console errors. FIXED on the way: damage event name overwritten by its own field; crash when switching to a champion without a model.
UNVERIFIED: feel at full frame rate with a real hand on the mouse, how the sounds line up by ear, browsers other than the built-in one.
Unreal content archived and checked identical. Later the same day yolowen approved the cleanup: the project folders and caches went to the Recycle Bin. Differences from the Unreal version: docs/WEB.md.

## 2026-12-11 - Animation pass 5 + Unreal pass F: League-style attack chain (Animator, Unreal Agent; PM verified)
yolowen: attacks look stiff because each one snaps back to the default pose; wants variants that chain and a ready stance held between attacks, as in modern League.
yolowen's calls: ground variants CLAWS ONLY (right swipe, left swipe, heavy two-claw pounce), plus two flying attacks.
ANIM 5: `attack1/2/3` 45 f (1.4667 s), hit f10 (0.300 s), all start/end on one shared `ready` stance (frame diff 0.0); `attack_air1/2` 29 f (0.9333 s), hit f7
(0.200 s), start/end on `fly_ready`. Builders + HIT table in `scripts/anim_lib.py`; sheets `review/anim5_pass.png` (side), `review/anim5_moba.png` (overhead).
Export 26 actions, bind_dev 0.0 (`export/game/check.json`); old FBX kept as `kit_champion_game_pre_anim5.fbx`, blend backup `kit_champion_lowpoly_pre_anim5.blend`.
UNREAL F: 5 clips imported (26 anims; old `attack` unused). Generator `scripts/ue_gen_kitchampion_dsl.py` has ONE "BASIC ATTACK TABLE" with every number. Clip spans
the attack timer P (1.47 ground / 0.92 flying; rate = len / P, cap 1.6); AtkStage 1 windup (locked) -> hit -> 2 settle (free) -> 0. Ground alternates 1<->2 with a
25 % attack3 roll (never twice), air alternates; >= 3 s gap restarts on attack1/air1. Blends: first 0.12 (air 0.09), chain 0.03, clip end -> idle 0.28 (fly 0.15).
Move in windup = cancel, no damage, timer reset; move after hit = free (stutter-step), timer keeps running; one left click queues during cooldown. Attack montages
HOLD their last frame (blend-out trigger 0, blend-out 30 s) so chaining never shows an empty slot. Self-test `DebugScript`=2 (125 s real): 34 attacks, intervals
1.463-1.483 s ground / 0.917-0.933 flying, hit at 0.300 / 0.200 s, cancel and stutter-step measured (`review/ue_attack_chain_selftest_log.txt`).
PM re-checked: 26 anim assets, BP_KitChampion/BP_KitDummy/BP_KitHUD/NewMap not dirty, CDO DebugScript 0 (AtkSpeedMul and DbgRoll are set at BeginPlay, CDO 0 is
fine), last PIE in the editor log clean (Spawn, fidget every 10 s, no errors), backup `/Game/KitArena/Backup/BP_KitChampion_pre_anim5` exists.
NOT asked for but added by the agent: self-tests moved to BP functions (DbgScript1, DbgAtkTest, DbgLine; generator also writes `bp_kitchampion_fn_*.dsl.txt`),
`AtkSpeedMul` hook, spell cancelling a windup resets the timer, E/recall usable during the settle. UNVERIFIED (yolowen's eyes): blend smoothness, whether attack1 and
attack2 read as different from the game camera, attack3's wing opening (reads wide from above in `review/ue_attack_chain_1.png`; yolowen said claws only, so this is
yolowen's call; `ATTACK3["fold"]` in anim_lib.py), takeoff cutting the 4th attack's follow-through, real mouse clicks, low frame rates.
Rollback: BP backup above + `scripts/ue_gen_kitchampion_dsl_pre_anim5.py`. yolowen by hand: close the floating "Message Log" window the FBX import opened.

## 2026-12-08 — Unreal pass E: Q reliability, W/R dash distance, League move feel (Unreal Agent; PM verified)
yolowen's play-test: Q 'works half the time', W dash 'barely moves', movement stiff (turn before moving), held right-click only moves on release.
ROOT CAUSES: (Q) gate dropped presses while bAttacking (0.67 s of each 1.47 s attack cycle) / bCasting (0.85 s after flight end, 2.35 s per fidget), no buffer,
and any tick with RMB down skipped spells; (W/R/Q hop) 'blocked' test compared two pure nodes after the move → always true → Phase 11 on the first dash frame;
(move) no input until RMB released (dummy-cast branch dead-ended the tick), accel 4000 / brake 4000 / friction 8, CMC ticked before the actor, 80 cm deadzone.
FIX: EventGraph regenerated from `scripts/ue_gen_kitchampion_dsl.py` (→ `scripts/bp_kitchampion_dec07.dsl.txt`, now the source of truth): Q casts at Phase 0 off
cooldown, cancels an attack windup, 0.35 s press buffer; attack/fidget/spawn on world time, not Delay; dashes pre-clamp by sphere trace then move straight,
`WDiveRange` 550; RMB press OR held re-issues the move every tick; CMC accel/brake 100000, friction 100, yaw 1500 deg/s, same-frame input. SELF-TEST `DebugScript`
(CDO int, 0 = off): move 5.75 cm on the command frame at 345 cm/s; Q hop 120 cm idle / in attack windup / buffered through landing lockout; W dive 500.0 cm
(climb 0.333 + fall 0.317 s); R 750.0 cm; wall dive stops 46 cm short, no clipping. PM re-checked: asset saved, DebugScript 0, CDO values, DBG lines in the editor
log, clean PIE (review/ue_pie_dec08_fixes.png). UNVERIFIED: real-mouse hold, right-click on a dummy, turn look at 1500 deg/s, attacks now face the target.
Rollback: /Game/KitArena/Backup/BP_KitChampion_pre_dec07. One stall mid-pass (PC slept 00:13–04:30); resumed via SendMessage, nothing lost.

## 2026-12-07 — Session 3 kickoff: project copy + AnimBP skeleton repair (PM)
Editor now runs `Unreal Projects/MobaArena 5.8` — a copy Unreal made on open (original uproject EngineAssociation was a GUID that no longer resolved;
copy has "5.8"; content identical to 2026-11-09). WORKING PROJECT = `MobaArena 5.8`; old `MobaArena` kept untouched as backup. After the restart
ABP_KitChampion failed to compile ("skeleton asset ... is missing": TargetSkeleton was never set, MCP cannot set it) → Kit frozen in bind pose in PIE.
Fix: `scripts/ue_fix_abp_skeleton.py` run by yolowen in the editor console (`py "<path>"`): target_skeleton set, ABP + BP_KitChampion compiled + saved.
PIE verified: idle plays, dummies + HUD present (review/ue_pie_dec07_fixed.png). yolowen's play-test of passes A–D still pending.

## 2026-11-09 — Unreal pass D: 9 ability clips imported + hooked, clip-switch blending live (Unreal Agent)
Imported via temp-folder recipe (existing 12 untouched; 21 anims in /Game/KitChampion/): tailflip 0.467 s, climb 0.333, dive 0.3, slam 0.5, brace 0.3, dash 0.4,
cast 0.4, cast_air 0.4, hit 0.3. Blending: /Game/KitChampion/ABP_KitChampion (AnimGraph = Slot 'DefaultSlot' → Output) set as the mesh AnimClass; all 30 clip
calls are PlaySlotAnimationAsDynamicMontage(.., 'DefaultSlot', blend 0.12/0.12, LoopCount 9999 loops / 1 one-shots); 0 PlayAnimation left. Walk rate via
Montage_SetPlayRate(WalkMontage, speed/345). NextClip 3 = 'rest' (fly/walk/idle by state) re-arms after every one-shot. Keys: Q tailflip; W dive climb → dive loop
→ slam → fly; R brace → dash loop → fly (recast = dash only); E cast / cast_air non-rooting; attack, takeoff/land unchanged; hit imported only. ABP TargetSkeleton
not settable over MCP (runs fine; yolowen sets it if a warning appears). All assets saved; only NewMap dirty (yolowen Ctrl+S). PIE clean, review/ue_clips4.png.
Blend/hits/dash-stop not verifiable without keys → YOLOWEN TEST. Gotchas → UNREAL.md.

## 2026-11-09 — Unreal pass C: dash wall-stop, hittable dummies, real hits, targeting, dummy HP bars (Unreal Agent)
yolowen: 'model keeps trying to clip into a wall if you W/R into it'. Dashes now pre-clamp DashTarget with a 45 cm sphere sweep (Camera channel, −50 cm) and move
with SetActorLocation sweep=true; a short step = arrival (Phase 11: W slam / Q cone / reset). Capsule ignores Pawn during a dash (passes dummies, stops at walls).
Limit: stop-at-walls only, no terrain crossing / open-ground search, no lane clamp. BP_KitDummy (Actor, capsule r45 h90, cylinder + M_Dummy tint grey/yellow stun/
white flash): HP 1000, Armor 40, MR 32, regen 25 %/s after 5 s, knock-up parabola +150 over 0.75 s, dead → hidden 5 s → respawn; TakeHit(Amount,bMagic,Knockup,Stun).
Dummy_1/2/3 at (450,130)/(560,0)/(450,−130) z 122 replace Ref_Minion_1-3 (LEVEL UNSAVED → yolowen Ctrl+S). Hits (KIT.md rank 1, AD 122): attack 150/250 cm 90° →
122 phys (+14 magic flying); Q 118 / 177 sweetspot, stacks only on hit; W slam r200 → 122 + knock-up; R per-tick capsule contact once per DashId → 210 + stun 0.25;
E 88 magic each + heal 20 %. Flying attack delays ÷1.6. Right-click dummy = TargetDummy auto-attack every 1.47 s (0.92 flying). HUD: dummy HP bars + rising damage
numbers (orange phys / violet magic). PIE clean (review/ue_dummies.png). Not verifiable over MCP: hits, knock-up, stun, dash stop. Gotchas → UNREAL.md.

## 2026-11-09 — Animation pass 4: ability clips (Animator) + GAME export (PM)
9 clips on KitChampionRig, in place, timed to the BP phase machine: tailflip 15 f (impact f8 = 0.233 s, 360° body spin + tail arc, squash/stretch), climb 11 f
(two hard beats, ends on dive f1), dive 10 f LOOP (wings swept 52°, nose down), slam 16 f (hips −0.30 m squash, wings mantle, hold f5–7, back to fly), brace 10 f
(crouch, wings back, hop into dash), dash 13 f LOOP (arrow: +10 % stretch, wings pinned 62°), cast 13 f + cast_air 13 f (release f4–5, wings snap forward),
hit 10 f. Continuity 0.0 at every seam, paws ≥ 0.02 on grounded frames. Sheet review/anim4_pass.png (+json). PM review: slam/dash/cast read clearly from 56°;
Q reads as a pirouette (Animator: a true front-flip needs root motion — revisit when the UE hop carries it). Rig flags: fore legs near-straight at rest limit
talons-forward/crouch; slam mantle sinks one forewing vertex 17 cm into the shoulder shingles (hidden); hindwing root inside shoulder in every pose (pre-existing).
Backup kit_champion_lowpoly_pre_anim4.blend. EXPORT: CLIPS += 9, export/game/kit_champion_game.fbx 5.6 MB, 21 actions, 32 bones, bind dev 0.0, 11,606 tris;
previous FBX kept as kit_champion_game_pre_anim4.fbx. NEXT: Unreal pass D (import 9 clips, hook to phases, clip blending) after pass C dummies lands.

## 2026-11-09 — Kit port pass A+B: flight state machine + real W/R/Q/E in BP_KitChampion (Unreal Agent)
Per docs/KIT.md. Passive: attacks (+1 at 0.3 s, not while flying) → 4 FlyStacks → flight 4 s (takeoff → fly loop, MaxWalkSpeed ×1.1, mesh hover +60 cm interp);
flight end → land → idle, WCharges 0. W: first cast CD 14 → flight 3 s + 1 charge, no move; recast with charge → dive: cursor ≤550 cm, 0.32 s climb (+150), dash
min(1500, d/0.28), slam DebugSphere r200 + text, 0.2 s lockout. R: CD 90, 0.3 s brace (takeoff if grounded) → 750 cm line dash at 1900 (DebugLine 140), grants
flight 6 s + 2 charges + 6 s recast (same dash, no CD). Q: CD 7, 120 cm hop over 0.225 s → DebugCone 80°/325 + 1 stack. E: 50 energy, 0.6 s lockout, DebugCone
50°/520, castable flying. Resource = Energy 200, +10/s, +10/+20 per attack. Timed phases use world time (vars Phase/PhaseUntil/DashKind/DashTarget/DashSpeed/
NextClip/ClipUntil/FlightReq/MeshZ/BaseSpeed). HUD: gold Energy bar, passive readout 'Stacks n/4' / 'FLYING n s', E greys <50. PM read back the whole graph:
gates/phases consistent. NOT yet: damage/knock-up/stun/heal/AS+range bonus (no targets), dive ground search, R lane clamp, Q vertical arc. PIE clean, All Saved,
review/ue_kit_port.png. Gotchas → UNREAL.md. NEXT: yolowen test → pass C hittable dummies with HP bars → clip blending.

## 2026-11-09 — Kit audit: Unreal spells were placeholders, real kit restored as the target (PM)
yolowen: 'kit-text-to-gameplay is still bugged'. Read BP_KitChampion EventGraph: W = LaunchCharacter 1400 toward cursor 0.5 s on fly clip; R = takeoff/fly 2 s/land in
place, no movement; Q = vertical hop; E = 3 BP_KitProjectile fan; no passive. Original kit (Kit Arena 3D artifact EwuiJvjJDVZaCWGfDd8PCP): passive Flying stacks, Q hop +
cone sweetspot, W fly-then-dive knock-up, E energy cone + heal, R brace + line dash + stun + recast. Cause: 'Placeholder gameplay' option + kit text never in docs/ +
PM locked 'liked W/R' into BRIEF. Fixed docs: docs/KIT.md (full kit + porting order), BRIEF corrected, ROADMAP. yolowen: 'full speed ahead' → Unreal pass A (flight state).

## 2026-11-09 — Run rebuilt as a leaping bound (Animator) + export (PM)
yolowen: bound took too many steps for the distance → `walk` rebuilt: 30 f period (1.0 s), NOMINAL 575 cm/s at scale 1.0 (1.0× in UE at 345 / mesh 0.6), stride 5.75 m,
one bound per cycle, airborne 74 %, hips −0.20 gather → +0.40 apex → −0.12 catch, hips scale +8 %/−3 % at apex, wings half-spread at the apex, head counter-rotates
3.5 f ahead, tail lags 6–8 f, Catmull-Rom curves, IK-planted feet (slide ≤ 1.7 mm/f). Backup `kit_champion_lowpoly_pre_anim3.blend`; sheet review/anim3_pass.png.
PM accepted; re-exported export/game/kit_champion_game.fbx (3.83 MB, 12 actions, bind dev 0). Open: frame 1 has hind legs ~0.4 m up → idle→walk hop without a
UE blend; fore legs tuck tight under the chest (may read cramped top-down). UNREAL SWAP DONE: new SK_KitChampion_Anim_walk (1.0 s) via Import2 temp folder, walk
PlayAnimation pin re-set, PlayRate = speed/345; PIE clean (review/ue_run_swap.png). Blend plan (Unreal Agent): one-node AnimBP (DefaultSlot → Output) + replace
PlayAnimation with PlaySlotAnimationAsDynamicMontage(blend 0.12 s) — next UE pass after yolowen's test.

## 2026-11-09 — W/R regression fixed in BP_KitChampion (Unreal Agent)
Root cause: left-click attack set the shared `bCasting` for 0.67 s and W/R were gated on it → constant clicking swallowed W/R presses; the attack's trailing idle
PlayAnimation could land after a cast started; Q/E had no cast gate and fired mid-W/R. Fix: `bAttacking` owns the attack clip, `bCasting` owns spawn/W/R/fidget,
`busy` = casting|recalling|attacking gates Tick idle/walk, Q, E, attack, recall, fidget; W/R cancel an attack on fire and set PlayRate 1; attack delays are
RetriggerableDelay with a bAttacking check before unlocking. Compiled, saved; PIE clean (review/ue_wr_fix.png). yolowen to confirm W/R by hand. Gotcha → UNREAL.md.

## 2026-11-08 — Unreal: clip set 2 re-imported + spawn/attack/fidget/recall hookups (Unreal Agent)
`import_file` refuses an existing name → imported to /Game/KitChampion/Import2/ on the existing skeleton, old 8 anims deleted, 12 new `SK_KitChampion_Anim_*` moved
into /Game/KitChampion/, temp SK deleted (33 bones, slots intact, lengths match check.json, legacy FbxFactory). Hips SCALE tracks: unverifiable over MCP — yolowen judges
takeoff/spawn squash by eye. `BP_KitChampion` graph rewritten (deleted anims nulled PlayAnimation pins): walk PlayRate = speed/270, spawn clip on BeginPlay (1.3 s lock),
LMB attack facing the cursor (0.3 s lock, 0.67 s), idle2 after 10 s idle, B recall 8 s → teleport to (−200,0,140), cancels on input. PIE: Spawn + Fidget logged, no script
errors (review/ue_anim2_pass.png). YOLOWEN'S TEST: hookups mostly good, animations janky, W + R broken (regression) → first item next session. Open: Q/E don't
cancel an in-flight attack, empty UI/WBP_KitHUD. Session closed 2 am; UE assets + NewMap + Blender file all saved, PIE stopped.

## 2026-11-08 — Animation pass 2: deeper locomotion/flight + attack, recall, spawn, idle2 (Animator)
Backup `kit_champion_lowpoly_pre_anim2.blend`; builders `scripts/anim_lib.py` (pass 1 kept as `anim_lib_pass1.py`). Clips @30 fps in place: idle 120 f (breath/scan/
wing settle), idle2 75 f NEW (head shake → wing stretch → preen), walk 15 f = flutter-bound, IK-planted, NOMINAL 4.5 m/s at scale 1.0 (UE play-rate = speed/4.5),
fly 30 f (beat + glide, body squash), takeoff 36 f (crouch −0.20 → overshoot +0.44), land 30 f (impact −0.14, splay, flare), attack 21 f NEW (hit f10 = 0.30 s),
recall 240 f NEW (unfurl, rise +0.5 m, loopable hold f60–240), spawn 40 f NEW (3 m drop). Squash/stretch = translation/rotation + hips-only scale ≤ ±7 % while
airborne; FBX scale round-trip PASSED in Blender (UE import of scale tracks unverified). Sheet review/anim2_pass.png. PM: bound/takeoff/land/recall read well;
attack too shallow → FIXED (hips lunge −0.35 m, beak jab, wing half-flare f7–13, hit f10 kept); fly down-stroke capped −26° (tips 0.21 m above paws).
PM ACCEPTED. GAME EXPORT run by the PM: export/game/kit_champion_game.fbx 3.79 MB, 12 actions, 33 UE bones, 11,606 tris, bind-pose dev 0, textures unchanged.

## 2026-11-08 — Q/W/E/R placeholder spells + League-style HUD + scroll zoom (Unreal Agent)
`BP_KitChampion` event graph rewritten: vars HP/MaxHP 650, Mana/MaxMana 400 (+6/s), Level, CdQ/W/E/R, ZoomTarget; keys read with WasInputKeyJustPressed on Tick
(no Input settings). Q hop z450 (8 s/50), W 1400 cm/s dash to cursor on the fly clip 0.5 s (14 s/70), E 3× `BP_KitProjectile` fan ±20° (10 s/60), R takeoff→fly 2 s→land
(90 s/100); scroll ±125 on ZoomTarget 1000–2250, FInterpTo 8. HUD = `BP_KitHUD` (AHUD DrawRect/DrawText; MCP has no widget-tree tools, empty `UI/WBP_KitHUD` left behind)
set on BP_KitGameMode: portrait, HP/mana bars + numbers, QWER slots with cooldown shade/seconds, D/F/B. PIE: HUD draws live 650/400, no script errors (review/ue_hud_pass.png).
NOT verified over MCP (needs yolowen's keys): spells, cooldown overlay, zoom. Open: HUD text tiny, flat colours; rename NewMap → L_KitArena; delete empty WBP_KitHUD.

## 2026-11-08 — Champion scale LOCKED 0.6 + size references in the lane + camera signed off (PM as Unreal Agent)
The lane arena was saved as `/Game/KitArena/NewMap` (game-mode override set, 13 arena cubes); `L_TestArena` is an EMPTY template level — work in NewMap
until yolowen renames it. `BP_KitChampion` CDO: CharacterMesh0 RelativeScale3D 0.4 → 0.5 (≈1.27 m tall), RelativeLocation z −64, CollisionCylinder r30/h70 →
r38/h64 (SK origin is at the feet, bounds z −2.6…252.8); BP saved. Size refs (StaticMeshActors, outliner folder Arena/SizeRefs, M_Arena_Wall): Ref_Minion_1-3
0.6×0.6×1.1 m at x 450–560, Ref_Champion 0.8×0.8×1.8 m at (250,−300), Ref_Tower cylinder Ø3 m × 8 m at (950,250); lane top z=32. Screens review/ue_pie_scale05.png.
YOLOWEN: 0.5 too close to minion height → LOCKED 0.6 (≈1.53 m; scale 0.6, z −77, capsule r45 h77; review/ue_pie_scale06.png) and the League camera
SIGNED OFF as is (BRIEF). Level NOT saved (no MCP save) — yolowen Ctrl+S in NewMap; tower height (8 m) is a guess, not League-measured.

## 2026-11-03 — League camera + lane arena + champion scale trial (PM)
yolowen: demo must feel like Summoner's Rift (ref: Rumble top gameplay). Camera → pitch −56°, 2250 units, FOV 66° h (≈40° v), locked, no lag; walk
speed 345; turn 720. Arena → 10 m dirt lane between 6 m-thick 2 m jungle walls + brush blocks, grass ground, flat-colour materials. Kit at 1.0 filled a
third of the lane → TRIAL mesh scale 0.4 (capsule r30 h50); reads as a large League champion. Gotchas: location-only set_actor_transform resets scale
(floor + path collapsed to 1 m cubes once), PIE world needs restart after edits. Screens review/ue_pie_league_cam3.png. Open: yolowen to confirm scale
(0.4 vs ~0.5) and camera; walk cycle now slides at 345 cm/s with 0.4 scale (Animator: stride/play-rate); level still unsaved.

## 2026-11-03 — Playable prototype in MobaArena (PM as Unreal Agent)
`/Game/KitArena/`: `BP_KitChampion` (Character: SK mesh, capsule, CharacterMovement 500 cm/s orient-to-movement, SpringArm pitch −56 / 2000 cm absolute
+ camera FOV 55; event graph via Blueprint DSL: right-mouse-held → cursor hit → steer with AddMovementInput, speed-driven idle/walk PlayAnimation),
`BP_KitPlayerController` (cursor on), `BP_KitGameMode` (pawn + PC), World Settings override, 60×60 m cube arena (4 walls, 6 pillars) built in the
editor's Untitled level (MCP cannot save it → yolowen Save As). PIE verified: spawns, camera, idle, no script errors (review/ue_pie_editor.png).
Blueprint-DSL gotchas → docs/UNREAL.md. Not done: fly/takeoff/land hookup (no input yet), ability clips, level saved by yolowen.

## 2026-11-02 — Locomotion clip set + Unreal verification (Animator + PM)
Actions `idle` 120 f, `walk` 30 f, `fly` 24 f (hips +0.30 m, legs trailing), `takeoff` 36 f, `land` 30 f on `KitChampionRig` (30 fps, in place,
loops close, takeoff f36 == fly f1, land f30 == idle f1); builders `scripts/anim_lib.py`, preview `scripts/anim_preview_bg.py` → review/anim_pass.png
(+ .json metrics). PM round 1: flap axis swept forward through the ruff + legs dangling → fixed (hinge = world Y through the root, per-frame
body-intersection check 0, tips below the back line). EXPORTER BUG FOUND + FIXED (both export scripts): connected bones were scaled x100 twice
(parent tail moves child head) → every clip rotating body bones exploded in UE; now scaled from stored originals + assert. Re-imported into
MobaArena: 8 clips (`SK_KitChampion_Anim_<name>`), fly/walk verified in the viewport (review/ue_anim_pass.png). Walk is procedural (no toe-off,
short stride) — polish later. Open: shoulder-shingle stretch in fly (Blender Agent), champion scale, level unsaved.

## 2026-11-02 — Team registry: Unreal Agent role + kit-unreal-pass skill, Artist trained for UE5 (PM)
New `roles/unreal-agent.md` (UE5 technical artist / integration inside MobaArena), `docs/UNREAL.md` (toolset map, call_tool convention,
standard review camera poses, conventions, gotchas), skill `kit-unreal-pass` (.claude/skills + skills/ Cowork copy), helpers
`scripts/ue_capture_decode.py` + `scripts/ue_sheet.py` (self-tested). `roles/artist.md` gained a "Working in Unreal" section (texture
round-trip, material-instance tuning, judge from the MOBA capture). Registered in roles/pm.md, kit-champion-pm skill, HANDOFF §2, README.

## 2026-11-02 — GAME export + first Unreal import (PM + Blender Agent)
`scripts/export_game_fbx_bg.py` (background, re-runnable) → `export/game/kit_champion_game.fbx` 1.06 MB cm, 33 bones (armature node = `root`;
UE 5.8 Interchange keeps the null), 3 skinned meshes (wing plates baked + skinned to wingF/H bones), 3 NLA clips @30 fps, 3 PNGs from packed
pixels, `check.json`. Source fixes: `GAME_Kit_premantle` mesh deleted; 152 mantle-shingle verts had NO weights → copied from nearest skin (L/R symmetric).
Imported over Unreal MCP into MobaArena `/Game/KitChampion/` (SK_KitChampion 11,606 tris / 8,864 verts, skeleton, 3 anims, 3 textures, hand-built
M_Kit_Body/Wing/Cards), placed in the open level, 2.55 m tall. Sheet review/ue_import_pass.png (UE ¾, close ¾, MOBA). Level is unsaved (`/Temp/Untitled_1`).

## 2026-11-03 — GAME mantle-top simplification: geometric shingles (Blender Agent)
Backup `kit_champion_lowpoly_prementle.blend` (+ in-file mesh `GAME_Kit_premantle`), `lowpoly/T_Kit_Game_Albedo_paint3.png`, `..._prepaint_premantle.png`. `scripts/mantle_lib.py` (`rebuild(gk)`):
top locks 6/7 (+mirrors) removed, top zigzags softened (masked Laplacian, 20% kept), 4 conformed draped feather shingles/side fanning from the collar + 4-piece spine crest
(face lock 101–104 / 1101–1104 / 151–154, attrs sh_s/sh_t/sh_b), hidden body faces under them deleted; weights = nearest skin, smoothed, mirrored. GAME_Kit 11,208 tris (was 11,302).
UVs: L+crest strips packed at 0.5× density, R shares mirrored L islands. Re-bake + `mantle_prepaint_bg.py` (changed faces only) + paint 6b = one feather per shingle from (s,t), merged
into pass 3 (`lowpoly/paint_seeds_pass3.npz`). Yaw/crouch/folded clear of wings. Sheet review/mantle_pass.png.

## 2026-11-02 — GAME painted feathers round 3: MOBA top-down (Artist)
Rollback `lowpoly/T_Kit_Game_Albedo_paint2.png`. `scripts/paint_feathers.py` section 6b: up-facing back/mantle (NZ>0.25, Y −0.74…1.05) gets 20 designed mirrored
shingles (L 42 cm, 6 rows × 2 staggered per side, ray-snapped) + 12-feather spine crest; crisp lilac shadow bands, base desaturated to white, aurora rims the
trailing outlines. Aurora everywhere now uses the FeatherCard `au_ramp` stops/mapping (per-feather 3D noise stands in for au_noise). Locks: counter-shaded vs LD_key
(lock normal = outward from body), crisp quill, fewer chevrons/edge darks. Deleted orphan `T_Kit_Game_Albedo.001` (M_Game_Body.001 already purged). Sheet review/paint3_pass.png.

## 2026-11-02 — GAME painted feathers, texture only (Artist)
Backups `kit_champion_lowpoly_prepaint.blend`, `lowpoly/T_Kit_Game_Albedo_prepaint.png`. `scripts/paint_feathers.py` (background Blender, ~1 min, re-runnable from the
prepaint PNG) repaints `T_Kit_Game_Albedo` (2048², packed + lowpoly/T_Kit_Game_Albedo.png). Pattern is defined in 3D (own UV rasterizer → per-texel rest pos/normal), so it is
seamless: mirrored Poisson feather seeds, upstream feather wins, cool lilac shadow under tip edges, warm tip highlight, aurora tips on hero zones. Scales: big 19 cm
mane/ruff/mantle/lower shoulder/spine; med 12 cm chest/lower chest/flanks; small 6.5 cm belly/legs/abdomen/head-back; fur strokes on paws; 38 locks = one bold feather each.
Base = prepaint low-passed in a 3D voxel grid (blotches/speckles/seams gone), hero base desaturated so aurora sits on tips; body mean value kept. Face/eyes/beak/pads/talons/antennae/tuft unchanged. Sheet review/paint_pass.png.

## 2026-11-02 — GAME pass 2c: front silhouette (V-taper + modelled feather locks) (Blender Agent)
Backup `kit_champion_lowpoly_pass2b.blend`. Torso V-tapered in place (`scripts/lowpoly2c_lib.py` `vtaper`, params text `lp2c_params`, rollback
`lowpoly/kit_pre_2c.npy`): scapular bulge, lower chest narrowed to a keel, armpit arches lifted, elbow bulges/outer contour pulled in (0.77 top → 0.59).
38 conformed feather-lock shells (19/side mirrored, face attr `lock`): 5+2 mantle, 5 lower-shoulder/elbow, 5 ruff, 2 flank; 20 tris each, part 0,
weights = ½ nearest skin + ½ root, exact L/R. GAME_Kit 11,302 tris (total ≈11.7k). Old UVs bit-identical, lock islands placed in free atlas space
(0.6× density); full re-bake + Artist layers. Crouch/yaw/folded OK, rest restored. Sheet review/lowpoly2c_pass.png.

## 2026-11-02 — GAME geometry pass 2: head, symmetric body, legs, paws, re-bake (Blender Agent)
Backup `kit_champion_lowpoly_pass1.blend`. `GAME_Kit` rebuilt from work objects (collection `GAME_WORK`, hidden): head = 12x12 equal-angle cube-sphere
with eye-socket/lid/cere loops + facial-disc rim loop (`scripts/lowpoly2_head.py`; shape LOCKED by yolowen, refs/yolowen_liked_face_shape_2026-11-02.png),
loft beak, eyeball caps; body = half+mirror (exactly symmetric topology + weights), Taubin-relaxed skin, designed elliptical legs (hock/heel), mirrored
bold locks only on mane/ruff/mantle/crest (`scripts/lowpoly2_lib.py`); 4 built paws (toes, knuckles, toe/metacarpal/carpal pads, talons from toe tips).
10,542 tris (+wings/cards = 10,940). New UVs, re-bake `scripts/bake_lowpoly2_bg.py` + Artist layers `lowpoly/layer_*.png`. Sheets review/lowpoly2_pass.png, lowpoly2_deform.png.
2b (PM): torso rounded in place (per-slice ellipse pull + lower-chest taper + front profile 0.60→0.74, `round_torso`, params text `lp2b_params`,
rollback `lowpoly/kit_pre_2b.npy`), hock +2 cm knee/heel by shape; UVs kept, re-baked albedo + layers. Sheet review/lowpoly2b_pass.png.

## 2026-11-02 — LoL-budget GAME model, separate file (Blender Agent)
NEW FILE `kit_champion_lowpoly.blend` (main file untouched). Collection `GAME`: `GAME_Kit` (body QuadriFlow + forefront subdiv, envelope-displaced
over the card volume, feather-lock zigzags as vertex tips; decimated head/eyes/lids/beak/stems/tuft; talons) 10.2k tris, one atlas
`T_Kit_Game_Albedo` 2048² baked from EXPORT (colour x AO x top light x root-tip, `scripts/bake_lowpoly_bg.py`); 4 polar wing plates 380 tris
(`WingTexB` UVs); `GAME_Cards` 9 alpha impostor cards (plume, antennae, `T_Kit_Game_Cards` 1024²). Total 10.6k vs 1.74 M. Skinned to
`KitChampionRig` (crest_L/R now deform), max 4 inf. Helpers `scripts/lowpoly_lib.py`; sources hidden in this file. Sheet review/lowpoly_pass.png.

## 2026-11-01 — procedural sculpt TEST, separate file (Blender Agent)
TEST ONLY in `kit_champion_sculpt_test.blend` (main file untouched). Collection `SCULPT_TEST`: voxel shells offset per vgroup, feather
plates / hero locks / polar owl-disc rows displaced by numpy (`scripts/sculpt_test_lib.py`), card colours → vertex `Col` + cavity.
`SC_*High` 1.48 M tris, `SC_*Game` (decimate) 72 k, `SC_*Low` 27 k + baked normal/colour maps (packed). Static, unskinned, at rest;
sculpt objects hidden (eye + render off) for inspection. vs cards 1.55 M (head+body+cards). Sheet review/sculpt_test.png.

## 2026-10-31 — UE5 export pass (Technical Artist)
Backup `kit_champion_pre_export.blend`. New re-runnable `scripts/build_export.py` builds collection `EXPORT` (hidden): rig copy `Armature`
(+`root` bone), 14 skinned `EXP_*` meshes, cards realized ONCE at rest (render-level surface = approved layout) and skinned by root weights →
no popping (body cards 13,134 in every pose vs source 13,134→13,098). Colour baked to vertex colour `Col`; grooms `export/*.abc`; FBX via
`scripts/export_fbx_bg.py` (background Blender, cm, re-import + anim check OK). 1.74 M tris (head cards 1.1 M). Housekeeping: rollback attrs,
`ruff_c`, `*_old` meshes/curves, WingTex/WingTexA/WingTexB_old, ring_ramp, Collar, KitBody_old, HeadB/C removed. Sheet review/export_pass.png.

## 2026-10-31 — polish 2: wing mirror, plume, crest, curtains, weights, beak (Blender Agent)
Backup `kit_champion_pre_polish2.blend`. R wings rebuilt as true X-mirrors of L (old meshes `wing*_R_moth_old`, bones in text
`pre_polish2_wingR`); R fold keys = mirrored L; folded roof flattened (fore 22°, hind 27° from horizontal, front +0.08) so MOBA
shows two bands (old actions `*_old`). `WingTexB` regenerated (irregular curtains; old `WingTexB_old`). TailPlume re-groomed in
clumps (`TailPlume_old`), pinker ramp. New `SpineCrest` scatter (vgroup `fx_crest`). `FeatherScatterMasked` now tags `is_card`.
Neck/shoulder/elbow weights reworked (orig in text `pre_polish2_weights`). Beak base/tip widened (`pre_polish2`).
Follow-up (yolowen): roof now fore 35° / hind 40°, forewing +0.04 z; `WingTexB` re-made crisp on dark violet/indigo ground
(`scripts/wingtexB_gen.py`); `Wing` mat translucency 0.28, sheen 0.25, coat 0.05 (old values in mat props `pre_polish2b/c`).
0 plate/body/card intersections, crest 15 cm clear. Sheet review/polish2_pass.png.

## 2026-10-31 — wing fold rig (Animator)
Backup `kit_champion_pre_wingfold.blend`. New plate bones `wingF_L/R`, `wingH_L/R` (children of `wing_L/R`, non-deform);
wing fans re-parented with no movement (rest is pixel-identical). Actions (fake user): `pose_wings_spread`, `pose_wings_folded`,
`test_wing_fold` (frames 1→19, scene fps now 30); fold params in text `wing_fold_params`. Folded = tented roof, 0 plate/body
intersections outside the embedded roots. Sheet review/wingfold_pass.png. Open: from MOBA the far forewing reads edge-on.

## 2026-10-31 — target moves to Unreal Engine 5 (yolowen)
PM reviewed rig_pass: deforms cleanly in all 5 poses. yolowen: the champion will ship into a new UE5 arena he is building;
the GLB/three.js limits are retired (BRIEF updated, ROADMAP rewritten). Next: export prep — rest-pose cards (no popping),
fur/plume as UE grooms or cards, test FBX into UE5.

## 2026-10-31 — rig + skin pass (Animator)
Backup `kit_champion_pre_rig.blend`; old rest pose in text `pre_rig_bones`. Re-seated hips/spine/chest (body centre), hind
legs (were fully outside the mesh), tail chain (tail_4 now runs into TailTuft); new `neck_1`/`neck_2` (S-curve), head bone
moved up to skull base. HeadA, wings, TailTuft, talons bone-parented; antennae on `crest_L/R`. KitBody: Armature mod first,
auto weights + masked cleanup; vgroups `head`/`spine` renamed `fx_head`/`fx_spine`. Rest = pixel-identical. Sheet review/rig_pass.png.

## 2026-10-31 — BODY LOCKED (yolowen)
yolowen locked body + colour as of review/cleanup_pass.png. Deferred polish: plume paddle, spine line under wings, wing
curtain regularity. Next: Animator — neck bones, skinning (new raptor beak, lids, TailPlume, antennae), clip re-check.

## 2026-10-31 — cleanup + feather emphasis + raptor beak (Blender Agent)
Backup `kit_champion_pre_cleanup.blend`. 6 abdomen ring bands in `BodyColC` (orig `pre_cleanup_col`) + 0.018 constrictions
(`pre_cleanup`). Plume = curve strands `TailPlume` (`Fur2_Plume` intercept ramp), cards only at base. Belly fleck/shoulder
clump: stray + stacked cards (scatters land on earlier cards) → `FeatherScatterMaskedBody` (skips cards). New `Spine`,
`ShoulderLow`, `WingRoot` scatters; ThighFeathers quieted. Beak mesh `HeadA_beak_raptor` (old `HeadA_beak_hook` kept).
PM: raptor beak reads in ¾/side; shoulder mantle + wing-root collar read; hindquarters lean; rings read from MOBA.
Open: plume reads as a smooth paddle/brush (not fluffy); spine line hidden by wings from MOBA; shoulder clump unverified.

## 2026-10-31 — finish + body side-profile rebuild (Blender Agent)
Plume: new node group `FeatherScatterGrad` (size × vgroup `plume_size`), tip lengthened; antennae re-profiled into a low
back-swept arc (rollback `pre_finish`). Body: backup `kit_champion_pre_rebuild.blend`, rollback `pre_rebuild` (+stages
`rb_stage1..3`); thorax +0.2 rear stretch +0.15 upper extension, waist pinch at y≈0.48, hips/thigh narrowed; rig, wings
(+0.204), hind talons/TailTuft (+0.2) moved. Sheets: review/finish_pass.png, review/rebuild_pass.png.
PM: waist + longer thorax now read in side view, hip lump much reduced — accepted. Antennae read as insect feelers
(no longer ears) — accepted. Plume tip still an onion/bud. Abdomen rings faint; dark card clump at shoulder crease.

## 2026-10-31 — polish 2d round 2 (Blender Agent)
Brow overhang −30%; new `brow` vgroup + `Brow` radial masked scatter (5000/0.08/0.015) — unibrow gone, face signed off
by PM. Antennae raised to z≈2.29: still read as small upright ear tufts from the front. Plume 0.78 long, tapered, but
tip still bulbs (uniform 0.24 cards overshoot the thin tip) — needs a size/mask gradient toward the tip.

## 2026-10-31 — polish pass 2d (Blender Agent)
Backup `kit_champion_pre_polish.blend`; rollback `pre_polish` (HeadA, wings), `pre_polish_col` (brow BodyColC),
`pre_polish_mw`. Visor band → `disc` cards; lids rebuilt level/calm; new beak `HeadA_beak_hook` (`BeakHorn`/`BeakTip`,
old `HeadA_beak_old`); antennae laid back over crown; wings +18°/12° incidence + dome camber (front read OK); plume
1.7× wider. PM: face finally reads as a snowy owl. Open: grey spiky band above lids, antennae now too hidden,
plume tip bulbs into a rosebud.

## 2026-10-31 — wings + tail pass 2c (Blender Agent)
Backup `kit_champion_pre_wings.blend`; old meshes `wing*_old`, `TailTuft_old` (fake user). Wings rebuilt as moth fans
(`wingF/H_L/R_moth`): falcate-tip forewing, round overlapping hindwing, soft wave margin, camber; planar UV re-applied
so `WingTexB` holds. Tail tuft = spindle plume `TailTuft_plume` (0.60 long, back+up). PM: moth outline reads well
from MOBA/¾; still slivers from the front (needs dihedral); plume too thin/ragged, reads as a tail extension.

## 2026-10-31 — head pass 2b, 2 rounds (Blender Agent)
Backup `kit_champion_pre_head.blend`; rollback attr `pre_head` on HeadA, `pre_head_mw` on eyes/beak/antennae. Disc
flattened 35%, brow shelf, chin −0.09; eyes 0.88 deeper/forward; new lids `HeadA_lid_L/R`,`HeadA_lidlow_L/R`; beak 0.85
tucked; `Disc` cards cover whole face (4200/0.15/0.06); pupil ~48% of iris; antennae rebuilt `antenna_L/R_comb`
(`CombA/B`, old kept as `antenna_*_old`). PM: much closer to snowy owl; still a bald "visor" band above the brow, stern
lid/brow slant, flat wedge beak from front, antennae read as bunny ears from front. Not signed off.

## 2026-10-31 — body pass 2a (Blender Agent)
Backup `kit_champion_pre_body.blend`; rollback attr `pre_body` on KitBody. In-place deform (topology kept, colour/vgroups
intact): lower forequarter V-taper ~19% narrower, belly tucked 0.10–0.16, waist pinch 10%; forelegs taper 0.75× at
wrist, elbow point, carpal pad. leg_FL/FR bones re-seated on the joints. PM: front no longer a sphere (now broad
shoulders, gorilla-ish); side still a slab + thigh lump — moth plan only partly there. Belly-midline dark fleck (Artist).

## 2026-10-31 — colour pass 3: aurora wings (Artist)
yolowen picked wing B. `WingTexB` rebuilt procedurally (polar from root): ~3 green/teal curtains per wing on dusky
violet→indigo ground, magenta fringe, pink rims (stronger on hindwings), white root, veins 12%. `WingVariant`=1 default.
PM: reads as aurora from MOBA; curtains too regular (pinwheel spokes) — loosen at texture-bake stage.

## 2026-10-31 — colour pass 2: aurora + snowy eyes (Artist)
yolowen redirect: snowy-owl eyes, no eye-mask, aurora theme. Eye `snow_ramp` (yellow iris, black pupil, lid rim, sheen
cut). `BodyColC`: white head/body, aurora stream face→mane→chest. Card tips `au_ramp` green(head)→pink(tail), Tip 1.0
on Ruff/Mane/TailTuft/antennae. Wings A (`WingTexA`, 1–2 eyespots) / B (`WingTexB`, bands+veins), switch `WingVariant`.
PM: colour now reads; eyes cartoonish (flat discs, needs lid/brow shape); A's eyespots read as googly eyes.

## 2026-10-31 — first colour pass (Artist)
`BodyColC` repainted: cream back/flanks → near-white underside; eye-mask band + chin horseshoe dark (0.17/0.14/0.18);
disc rim grey-lilac. Cards inherit body colour; new `Tip` socket (Socket_8) → lilac tips on Ruff_a/b 0.85, Mane 0.7.
Far-wing black fixed (Wing: 40% Translucent BSDF). Eye sclera darkened (rollback `pre_colour_sclera` on `Eye`) —
taste call NOT yet approved by yolowen. PM: colour too timid to read; torso/forequarter still plush — silhouette problem.

## 2026-10-30 — scanning head pose + disc rim
HeadA rotation (+5° pitch, −10° yaw), antennae re-parented to HeadA. New `disc_rim` vgroup + `DiscRim` modifier
(radial masked, density 4500, size 0.143). Brow shelf +0.035. Renders: bruiser_pass_moba/body34. yolowen: head must
read as scanning, never posed to camera.

## 2026-10-30 — stance + chest
Forelegs inward 0.06 (+0.02 at paw), `leg_FL/FR` bone chains moved to match. Sternum keel +0.03, pectoral concavity,
chest coat split into `ChestCoat_L/R` (diverging flow). Added MOBA 55° camera render; face nearly invisible from it.

## 2026-10-30 — bruiser forefront (two rounds)
First round overshot (pinecone ruff, bear forelegs) — rejected by PM. Final: forelegs ×1.12/1.08, scapular mass,
pectoral shelf 0.04, open-front ruff `Ruff_a/b` (sizes 0.18/0.22), mane lift 0.25, antenna plumes fixed
(`antenna.Feathers` flow along shaft), Crown 0.4. Sternum fold removed. Rollback attr `pre_bruiser` on KitBody.

## 2026-10-30 — facial disc pass
`disc` vgroup, fur restricted to behind the disc, `HeadA.Disc` radial masked cards (density 6500, size 0.11,
narrow 55%, size gradient), cere mound, beak sunk 0.03. Eye-mask horseshoe kept bare for paint (yolowen).
BodyCoat densified 900 / size 0.075 / lift 0.02; MaskEdge clamp added to masked scatter groups.

## 2026-10-29 and earlier
Lookdev → moth direction → feather/fur blend → face A/B/C → real mesh + wings → neck rebuild (S-curve, 1.5×) →
sculpted Head A chosen and fitted. Archive renders in renders/archive/<pass>/.
