# Kit Champion — PM handoff (written 2026-10-31 by the outgoing PM session)

Paste this into the first message of the new chat. It covers what the project folder does not.
Folder: `C:\Champ Tester` (connect it to the chat). Read its `README.md` first, then
`docs/BRIEF.md`, `docs/ROADMAP.md`, the top of `docs/LOG.md`, and look at `review/latest.png`. That is the kickoff.

## 0h. State 2026-12-21 - READ FIRST, supersedes every Unreal instruction below
The project is now a browser platform for fan champions: read `docs/WEB.md`. Blender remains the model and animation source; Unreal is retired (archive in
`archive/`). yolowen played the browser version (2026-12-22: "looks good") and asked for bigger animations: pass 6 is in and approved; pass 7 (R, Aerial Ace) is in and approved. Now: Q and E redesign, yolowen chose Mantle (Q) + Feather Fan (E); design in `docs/DESIGN_Q_E.md`. Rough playable version built 2026-12-22 and approved for animation; pass 8 (Q and E clips + light, `web/src/view/hunt.js`) is in and waits for yolowen. Pass 9 (basic attacks chain + claw light, `web/src/view/claws.js`) is in and approved 2026-12-22 ("Look fantastic"). Pass 8 (Q and E) approved too ("Q and E animations look good"). Q and E sounds are in the game (2026-12-22): yolowen took the PM's picks Heavy, Burst of light, Blades, Glass. They are made by code: `node scripts/sfx_synth.mjs` writes takes to `review/sounds_q_e/`, `python scripts/sound_page.py` packs the listening page; copy a chosen .wav to `web/public/champions/kit/sfx/` and list it in `sfx` in `kit/index.js`. yolowen approved them in play ("way better than what I had ElevenLabs running originally") and asked for the rest of the kit the same way; code is now the default for sounds. No ElevenLabs credits were spent; prompts wait unrun in flow `89g8fn8mAUx5aXxZJiT7`, ask before spending. The rest of the kit's sounds are in as well (2026-12-22, yolowen: "Use your picks" = Claws of light, Rising light, Fading light, Meteor, Aurora), made by `scripts/sfx_kit.mjs` (blocks in `scripts/sfx_lib.mjs`), listening page `scripts/sound_page_kit.py` -> `review/sounds_kit/listen.html`. No ElevenLabs sound is loaded any more; the 11 old .mp3 files stay in `sfx/` as rollback. Still silent: recall, spawn, footsteps, being hit. yolowen: "Sounds okay", asked to tone down the chimes, especially Q and W takeoff; done and approved the same day ("That's right"). The sound pass is finished. NEXT (yolowen chooses): the arena, or the silent moments. R's glow and spell lights (`web/src/view/glow.js`, `ace.js`) are approved; build the new Q and E effects with them. Also open: where the off-computer backup should live.
Then: original top-lane-style map (not a copy of Summoner's Rift), E redesign when yolowen has it, the second champion.

**Animation pass 10 (2026-12-22):** all Unreal-era clips replaced, new forward flight and skid, leaning into turns. yolowen: stretching goofy, wings too wide while running, turns should be smoother; fidget approved. Pass 11 (same day) answers that; approved by yolowen ("Feels right"). Details and rollback: top of docs/LOG.md.

**Kit rework (2026-12-22, yolowen's idea):** Q is Mantle on the ground and Nosedive while flying, one cooldown; each R resets Q once. W is now Updraft (push + flight) and sheds Moth Dust (slow), R leaves the dust too: rules approved ("Good, animate it"), own animation is in and approved (pass 12); its own sounds are in (yolowen: "Use your picks"). W is complete and signed off by yolowen 2026-12-22 ("W is done").

**Arena (2026-12-22):** yolowen chose "Sunken Garden" from three looks (`review/arena_looks.jpg`). It is the playable map now (`web/src/maps/garden.js`, `web/src/view/garden.js`), sheet `review/garden_map.jpg`; signed off by yolowen ("Feels right"). Minions (yolowen chose "Temple Guard"), shooting towers and hiding brush are in the game since 2026-12-22 (`web/src/engine/lane.js`, `web/src/view/legion.js`, `web/src/view/lane.js`), sheet `review/minions_towers.jpg`; signed off by yolowen ("Feels right"). Their sounds are in since 2026-12-22 (`web/src/view/lanesound.js`, yolowen took the PM's picks), signed off by yolowen in play ("Feels right"). Open: a death animation for Kit. Notes: top of docs/LOG.md.

## 0g. State 2026-12-11 - READ FIRST (with §0f, §0e, §0d)
Attack chain landed (LOG top): 5 new clips (`attack1/2/3`, `attack_air1/2`), League attack cycle in BP_KitChampion, all numbers in the "BASIC ATTACK TABLE" at
the top of `scripts/ue_gen_kitchampion_dsl.py` (still the only way to edit the graph). Self-tests: CDO `DebugScript` 1 = movement/spells (15 s), 2 = attack cycle
(125 s real); always back to 0, compile, save. Waiting on yolowen: play-test of the attack look. Open calls for yolowen: keep or remove attack3's wing opening (claws
only was the brief); do attack1 and attack2 read as different enough from the game camera (forelegs are short; fix would be bigger body motion, not longer arms).
Then: MAP LOOK pass toward Summoner's Rift top lane, E redesign when yolowen has it. Blender file has 28 actions; UE has 26 anim assets.

## 0f. State 2026-12-08 — READ FIRST (with §0e, §0d)
Pass E landed (LOG top): BP_KitChampion's EventGraph is GENERATED — edit `scripts/ue_gen_kitchampion_dsl.py`, regenerate `scripts/bp_kitchampion_dec07.dsl.txt`,
write it; do not hand-patch the graph. Self-test: CDO `DebugScript`=1 → PIE 15 s → `DBG` lines in LogBlueprintUserMessages → set back to 0 (UNREAL.md).
Waiting on yolowen: play-test of Q / W dive / instant move / held right-click / right-click a dummy / fast turn look. Then: MAP LOOK pass (lane texture, brush,
river edge, tower; yolowen's ref = high-elo KR Aatrox vs Vayne top lane, youtube y9-cXgtdNL0 — agents cannot watch video), E redesign (yolowen designing), turn-lean
overlay only if the 1500 deg/s turn still looks jarring. PC sleep kills background agents mid-pass: ask yolowen to enable "Keep computer awake" for long passes.

## 0e. State 2026-12-07 (with §0d)
WORKING UE PROJECT IS NOW `C:\Users\you\OneDrive\Documents\Unreal Projects\MobaArena 5.8` (Unreal's "open a copy"; the old `MobaArena` folder is a
frozen backup of 2026-11-09 — do not edit it). Level = `/Game/KitArena/NewMap` (the editor opens on Untitled: `SceneTools.load_level`). ABP_KitChampion's
TargetSkeleton is now set and saved (was the cause of a bind-pose Kit after restart). Editor-side Python works when yolowen pastes `py "<script path>"` in the
console — use it for anything MCP's property tools refuse. yolowen's play-test of the 2026-11-09 passes (kit, dummies, clips, blending) is still pending.

## 0c. UPDATE 2026-11-08 (newest; read with §0b and §0)
Lane level is `/Game/KitArena/NewMap` (saved by yolowen; `L_TestArena` is an EMPTY template). Scale LOCKED 0.6 + League camera signed off (BRIEF). Size-ref
blocks in the lane. Q/W/E/R placeholder spells, scroll zoom 1000–2250, AHUD-drawn League bar (`BP_KitHUD`; HUD polish PARKED). Animator pass 2 shipped
12 clips (idle, idle2, walk=bound 4.5 m/s nominal, fly, takeoff, land, attack hit 0.30 s, recall, spawn) → exported → re-imported; BP hooks: spawn, LMB attack,
fidget, B recall, walk play-rate speed/270. YOLOWEN'S PLAY-TEST (end of session): animations "fluid-less/janky" → next Animator pass = polish (easing, overlap,
blend times in UE); **W and R "aren't working properly"** (regression from the graph rewrite — they were liked before; diagnose first thing in UE: W dash +
fly clip, R takeoff→fly→land chain, interplay with bNoMove/bCasting/attack). Kit redesign decided: Q tail-sweep slow, E stick-and-recollect feathers (BRIEF).
Known gaps: Q/E don't cancel an attack; empty `UI/WBP_KitHUD`; hips scale tracks in UE unverified. Everything saved (UE assets, NewMap, Blender file).
Blender MCP needs Blender open with `kit_champion_lowpoly.blend`; Unreal MCP needs the editor open on MobaArena.

## 0b. UPDATE 2026-11-03 (newest; read with §0)
Unreal MCP works (Claude Code `unreal-mcp`, `docs/UNREAL.md` = tool map + gotchas; new role `roles/unreal-agent.md`, skill `kit-unreal-pass`).
GAME model imported into MobaArena `/Game/KitChampion/` (SK + 8 clips incl. idle/walk/fly/takeoff/land from the Animator pass). PLAYABLE
PROTOTYPE in `/Game/KitArena/`: BP_KitChampion (League camera 56°/2250/FOV 66, right-click to move, idle/walk by speed), PC, GameMode,
lane arena saved by yolowen as `/Game/KitArena/L_TestArena` (2026-11-03 end of session). Open it with `SceneTools.load_level`. Open decisions: champion scale (0.4 trial felt too
small → try 0.5–0.6 with size references), camera sign-off, then flight on a key, ability clips, walk stride.

## 0. UPDATE 2026-11-02 (read this first; it supersedes §3 and §5 below)
Target moved to **Unreal Engine 5.8** (project `C:\Users\you\OneDrive\Documents\Unreal Projects\MobaArena`); the
GLB/three.js arena is only the prototype. Body + colour LOCKED. Shipping model = the League-budget low-poly GAME
collection in `kit_champion_lowpoly.blend` (11,570 tris, one 2048 albedo + 1024 wing + cards texture; mantle pass
accepted). The 1.74M-tri card model in `export/` is superseded. Full status: `docs/ROADMAP.md` ("Geometry overhaul"
and "Unreal setup"). Unreal MCP server runs at `http://127.0.0.1:8000/mcp` (Auto Start on); `.mcp.json` in Champ
Tester points at it as `unreal-mcp`. VibeUE plugin was removed from MobaArena 2026-11-08 (parked in Documents/UnrealPluginsParked; disabled in the .uproject) — it blocked the editor. Next: build the
GAME export path (FBX cm, 30 fps, delete `GAME_Kit_premantle`), import into MobaArena, rebuild materials per
`export/README_UE5.md` §3 (albedo texture instead of vertex colour for the GAME model), update that README.

## 0d. State 2026-11-09 (end of session 2) — READ FIRST
Kit gameplay is the REAL kit now (docs/KIT.md is the source of truth; the 2026-11-08 'placeholder' spells and the 'W/R liked as is' note are void).
BP_KitChampion: world-time phase machine (Phase/PhaseUntil/DashKind/DashTarget/NextClip), passive Flying stacks, W fly-then-dive slam, R brace-dash-stun +
recast, Q hop + cone sweetspot, E energy cone + heal; dashes sweep and stop at walls. BP_KitDummy ×3 in NewMap (HP/armor/regen/knock-up/stun/respawn),
right-click targeting, HUD dummy bars + damage floaters. 21 clips in /Game/KitChampion/; ABP_KitChampion one-slot AnimBP + dynamic montages (0.12 s blend) —
no PlayAnimation anywhere. Blender: kit_champion_lowpoly.blend has all 21 actions (pre_anim4 backup); export/game/kit_champion_game.fbx current.
Agents: Animator a17a8216261c82aec, Unreal Agent af297ab90c55c9ee1 (continue via SendMessage). yolowen's pending: Ctrl+S NewMap, play-test passes A–D.

## 1. The project in one paragraph
yolowen is prototyping his own League of Legends-style champion: an owl-moth bruiser with large eyespot wings. It lives
in two places. (a) **Kit Arena 3D**, a three.js browser sandbox published as a Claude artifact, where the champion's
kit (Q Tailflip, W Dogfight dive, E Icicle Feathers, R Aerial Ace, passive take-off/flight) is playable with
ElevenLabs sound effects already wired in. (b) **Blender 5.2** on yolowen's PC, driven by script through the official
Blender MCP connector, where a higher-fidelity model is being built in `kit_champion.blend` to eventually export as
GLB (< 16 MB) into the arena. yolowen has never used Blender; everything in it is done by Claude via script.

## 2. The team and how yolowen wants it run
yolowen asked for four roles. **Project Manager** = you (main session): senior games-industry PM and *critic*. yolowen's
single contact; brief the specialists, review every render before he sees it, unify his vision with their work, and
don't be afraid to vet him for information to pass along. **Blender Agent** (veteran games modeller/sculptor, owns
mesh + feather/fur systems), **Artist** (colour/texture/surfacing in Blender), **Animator** (rig + game animation,
timed to the SFX). Role briefs are in `roles/`. Spawn specialists as `fork` agents with their role file + task; keep
the same agent alive with SendMessage for follow-up notes. One agent in Blender at a time.
Working agreement established with yolowen: unambiguous bugs → fix immediately; taste/vision calls → ask yolowen first
(AskUserQuestion); show him one contact sheet per pass with an honest verdict and say what you are not signing off.
Skills: `kit-champion-pm` (kickoff/review loop), `kit-blender-pass` (Blender agent procedure), `kit-unreal-pass` (Unreal agent
procedure). 2026-11-02: a fifth role, **Unreal Agent** (`roles/unreal-agent.md`, UE5 technical artist / integration inside MobaArena),
and the Artist now also works in UE5 (`roles/artist.md` Unreal section). Unreal tool map + gotchas: `docs/UNREAL.md`.

## 3. Where the model stands (end of 2026-10-30)
Body rebuilt from a Skin-modifier skeleton with a 1.5× S-curve neck; sculpted **Head A** fitted (facial-disc cards,
cere-fused beak, open eyes, bare eye-mask ring kept for paint); real wing geometry with painted eyespot texture;
ringed abdomen, furred tail with tuft, antennae with plumes; feather-card coat everywhere with fur only at
collar/mane/back of head. Yesterday's passes: facial disc, "bruiser forefront" (shoulders, forelegs ×1.12/1.08,
open-front ruff; first attempt overshot into bear and was rejected), stance narrowed (x≈0.50, leg bones moved),
sternum keel + parted chest coat, scanning head pose (5° down, 10° yaw) + stronger disc rim. Still white-on-white,
unrigged beyond the base 26-bone armature (neck joints have no bones yet), no UVs/textures beyond the wings.

## 4. Decisions yolowen has made (never relitigate silently — full list in docs/BRIEF.md)
Moth over bear (Volibear is the anti-reference); bruiser durability lives in the forefront only; neck 1.5× S-curve
with Aurorus-like bearing; calm/watchful rather than menacing (he changed his mind from "menacing" after the Aurorus
reference); Head A chosen over B/C; subtle disc edge; eyes large/expressive, not cute, fully open (no lid ridge);
short tucked hooked beak; keep antennae; eye-mask ring stays bare for paint; cream-to-white underside; thick furred
tail with tuft; clearly visible abdomen rings; head is never tilted toward the camera — rest pose reads as scanning
the environment (this is a League prototype; players don't lock eyes with it).

## 5. Open items (your first conversation)
- yolowen chose "one more modelling round" before locking the body but has not said what still bothers him. Ask.
- PM + Blender Agent recommend a first **colour pass before** more silhouette tuning (white-on-white exaggerates
  bulk; the dark eye-mask and lilac tips will change how heavy the forequarters read). yolowen hasn't answered yet.
- Queued geometry: foreleg articulation (elbow/wrist definition, carpal pads) — legs still read as tubes.
- `scripts/kit_lib.py` was written without Blender open — smoke-test it (`exec(open(...).read()); kit.scene_dump()`)
  before the first real pass, and fix anything that breaks; it generates `docs/SCENE.md`.
- Then: rig neck bones + skinning, animation clip set, UV/texture bake, GLB export, arena integration.

## 6. Kit Arena 3D + sound (not in the folder)
Artifact "Kit Arena 3D" (id starts 70f17383…, Version 10) with a Web Audio SFX system: `SFX` table of
`[file, peak, dB]` takes, `playSfx(key, lead, forceTake)`, cycle/random/take modes, a Sound tab. Wired: Q×4 takes,
W×2, E, R, take-off, claw attack, landing; hooks at Q impact 0.225 s, W climb 0.32 s then dive, R windup 0.3 s.
Files in the artifact's `sfx/` and in yolowen's chat downloads. ElevenLabs flow "Kit Arena – Spell SFX"
(`<voice id>`), model `eleven_text_to_sound_v2`, 50 credits/take. Still ungenerated: Mage orb hit,
Bruiser sword hit, airborne wind loop (service was busy). yolowen approves sounds before they're implemented.

## 7. Things that will bite a new session
- Context bloat was the reason this handoff exists: don't read individual renders (use `review/` contact sheets),
  don't read `renders/archive/`, keep agent reports ≤15 lines, and let agents use `kit_lib.py` instead of rewriting
  scripts. Close every pass by updating `docs/LOG.md` / `ROADMAP.md` / `TECH_RULES.md`.
- Blender gotchas are in `docs/TECH_RULES.md`; the big ones: geometry-node inputs must be Python floats + `update_tag()`;
  corner BYTE_COLOR `BodyColC` for vertex colour; `view_layer.update()` before ray casts; renders under ~15 s or the
  bridge hangs; never stretch the frozen mesh for big proportion changes.
- Three.js (x,y,z) → Blender (x,−z,y). Rig bone names must match the arena pivots (listed in BRIEF).
- The `Claude outputs` folder is app-managed; leave it alone.
