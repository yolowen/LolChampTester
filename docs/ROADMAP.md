# ROADMAP — next up (PM keeps current). History lives in LOG.md.

## Done (2026-10-31)
- Colour + body LOCKED by yolowen (review/cleanup_pass.png). Restore point: kit_champion_pre_cleanup.blend.
- Rig + skin (review/rig_pass.png; backup kit_champion_pre_rig.blend): bones audited, `neck_1/2` added, head on
  `head` bone, Armature first on KitBody, weights cleaned; 5 test poses deform cleanly.

## Target change (yolowen 2026-10-31)
The champion's real home is a NEW playable arena yolowen is building in **Unreal Engine 5** (Kit Arena 3D artifact stays
as the three.js prototype). The 16 MB GLB limit and the three.js axis mapping no longer drive the model.

## Status 2026-10-31 (evening)
- Polish 2 DONE (mirrored R wings, 35° tented fold, crisp curtains, fluffy plume, weights, beak front).
- Export pass DONE: `export/` has kit_champion.fbx (52.8 MB, 14 meshes, 33 bones, 3 clips @30 fps), 2 Alembic grooms,
  textures, README_UE5.md. Cards realized at rest + skinned (no popping). Re-runnable: scripts/build_export.py +
  scripts/export_fbx_bg.py. NOT yet test-imported into UE5 — yolowen's step.
- Open: 1.74 M tris (head-disc cards 1.10 M = 63%) → needs Nanite skinned meshes or a card-reduction LOD pass;
  KitBody `HeadFur` particle system broken (all strands on one point — likely since the `head`→`fx_head` mask rename);
  groom colour not in Alembic (README gives material ramp).

## Geometry overhaul (yolowen 2026-11-01)
yolowen wants a large geometry reduction: feathers/fur carried by the surface instead of individual cards, same overall
shape. PM offered (a) bake current cards onto a low-poly shell + keep silhouette cards, or (b) procedural sculpt.
yolowen chose to SEE (b) first: a procedural-sculpt TEST in a separate file (`kit_champion_sculpt_test.blend`) — the main
file stays untouched. Judge it against the locked look; then decide (a) vs (b).
Result (review/sculpt_test.png): sculpt game 72k / baked low 27k vs current 1.55M. PM: body coat reads as cohesive
stylised plates (but scaly/armoured, and the body went mint instead of snowy white); hero locks survive; HEAD is a
regression (smooth "knitted helmet", fluffy outline lost, hard brow line); tail thinner. Proved the bake technique:
the 27k baked low keeps the face-disc detail.
DECISION (yolowen 2026-11-02): League-of-Legends budget (BRIEF "Performance budget"). Next pass = LOW-POLY GAME MODEL in a
separate file `kit_champion_lowpoly.blend`: hand-built ~12–15k tri mesh, feather zigzags modelled into the outline,
current look baked into one colour texture, low-poly wings, ≤~20 alpha cards, weights transferred to the existing rig.
Low-poly pass 1 DONE 2026-11-02 (review/lowpoly_pass.png): 10,602 tris total, 1 albedo 2048² + wing 1024² + cards
1024², 9 cards, deforms cleanly. PM: MOBA read nearly identical to the card model (the view that matters most).
Close-up NOT shippable: craggy boxy "helmet" head, lumpy/doughy body and legs from front/¾ (ray-cast push noise),
messy decimated triangle topology with no edge loops around the eyes, asymmetric body topology.
Proposed pass 2: rebuild head as clean hand-structured low-poly (eye/beak loops, soft tufted rim), relax body lumps
and make topology symmetric, albedo paint-over (seams, head sides, chest blotches), then export path for GAME.
GAME pass 2 DONE 2026-11-02 (review/lowpoly2_pass.png, lowpoly2_deform.png): 10,940 tris; clean head (yolowen-locked
shape), symmetric body, lean hind legs, real paws (4 toes, pads, carpal, talons), re-baked + Artist layers in lowpoly\.
PM accepted. 2c front fix DONE (V-taper + 38 modelled locks, ~11.7k total). Artist paint pass DONE 2026-11-02
(review/paint_pass.png; scripts/paint_feathers.py re-runnable from lowpoly\T_Kit_Game_Albedo_prepaint.png): painted
feathers by region, seams/blotches cleaned, body still white. Open: MOBA top-down mantle reads busy pale-teal (fewer,
bigger feathers + flatter colour on top would help); aurora tip ramp is the Artist's own, not `au_ramp`; unused
`M_Game_Body.001`/`T_Kit_Game_Albedo.001` in the file. NEXT candidates: paint iteration 3 (MOBA), then GAME export
path (FBX for UE, LOD question) and promote the GAME model to the main file.
Paint round 3 DONE 2026-11-03 (review/paint3_pass.png; rollback lowpoly\T_Kit_Game_Albedo_paint2.png). PM: back now
white with aurora rows, but the rims came out as wavy cyan squiggles (reads as scribbles, not shingles) and they
also land on the chest locks — PM leans to reverting to pass 2. Root cause of MOBA busyness is geometry (mantle lock
shells + zigzag facets seen top-down). YOLOWEN: KEEP pass 3 texture; SIMPLIFY mantle-top geometry (merge top-facing
locks into 3–4 bigger smoother shingles per side, soften top-visible zigzags; front/¾ locks stay), then light re-paint.
Mantle pass DONE 2026-11-03 (review/mantle_pass.png): 4 shingles/side + 4-piece spine crest, top zigzags softened,
GAME total 11,570 tris; re-painted in pass-3 style with straight aurora rims. PM: MOBA clearly calmer — accepted.
Leftovers: mane zigzags behind head busiest spot; shingles slightly pillowy from near side; mantle aurora teal-only
(au_ramp Y mapping); crest front piece touches head under yaw; delete `GAME_Kit_premantle` before export.
GAME EXPORT + UNREAL IMPORT DONE 2026-11-02 (review/ue_import_pass.png): `export/game/` (FBX 1.06 MB, 33 bones, 11,606 tris, 3 clips, 3 PNGs),
imported into MobaArena `/Game/KitChampion/` with hand-built materials, placed in the level at 1:1 (2.55 m tall). Export fixed 152
unweighted mantle-shingle verts in the source. README_UE5.md rewritten for the GAME model.
Team 2026-11-02: Unreal Agent role + `kit-unreal-pass` + `docs/UNREAL.md` added; Artist briefed for UE5 (yolowen's request before the Animator pass).
Locomotion clips DONE 2026-11-02 (idle/walk/fly/takeoff/land, review/anim_pass.png, verified in UE review/ue_anim_pass.png); exporter
connected-bone scaling bug fixed. PLAYABLE PROTOTYPE DONE 2026-11-03 (yolowen's call: play before more clips): BP_KitChampion + PC + GameMode + cube arena, right-click to move,
idle/walk from speed, MOBA camera (docs/UNREAL.md). League camera/lane/scale-trial DONE 2026-11-03 (see LOG). YOLOWEN 2026-11-03: 0.4 looks too small — scale Kit UP next session (try 0.5–0.6), but the
lane has no size references yet (minions/towers/brush would settle it). Session closed late; all UE assets + Blender saved by the PM.
SCALE LOCKED 0.6 + CAMERA SIGNED OFF 2026-11-08 (review/ue_pie_scale06.png, size refs in the lane; lane level is `/Game/KitArena/NewMap`,
`L_TestArena` is an empty template — rename or re-save). YOLOWEN REDIRECT 2026-11-08 (before clips): Q/W/E/R bound with placeholder gameplay + cooldowns (Q 8/W 14/E 10/R 90 s), League-style core HUD
(portrait, HP/mana, QWER cooldown slots, D/F/B placeholders), scroll-wheel zoom 1000–2250 smoothed — DONE 2026-11-08 (review/ue_hud_pass.png; HUD is an
AHUD draw, not UMG). YOLOWEN 2026-11-08: HUD "rough but fulfils its purpose" → refinement PARKED (dog-eared: font scale, icons, portrait, UMG later).
W (dash) and R (takeoff-hover-land) placeholder gameplay LIKED; Q (hop) and E (3-feather fan) judged shallow → redesign with yolowen before clips.
NEXT PASS = Animator: deeper locomotion (idle life, real run stride for 345 cm/s at scale 0.6), flying (beat/glide, anticipation, impact), attack
clips + `idle2` fidget, `recall`, `spawn` (yolowen's picks; hit-react/death deferred); squash-and-stretch for readability from the 56° camera (yolowen's note).
Q/E redesign decided (BRIEF): Q tail-sweep slow, E stick-and-recollect feathers — gameplay rebuild in UE after the clips. Then Unreal re-import of the
clips (anim-only import on the existing skeleton), run play-rate from the clip's nominal speed.
ANIM PASS 2 DONE + EXPORTED 2026-11-08 (review/anim2_pass.png; walk nominal 4.5 m/s @1.0, attack hit 0.30 s). Unreal re-import + hookups (spawn on
BeginPlay, left-click attack, idle2 fidget, B recall, walk play-rate) DONE 2026-11-08 (review/ue_anim2_pass.png). Rig flag: fore-leg rest pose limits strike
reach (Blender Agent, later). YOLOWEN PLAY-TEST 2026-11-08 (2 am, session closed): most hookups look good; animations still janky/not fluid; W and R NOT working
properly (regression — was liked before the rewrite). SESSION 2026-11-09: (0) W/R diagnosis — Unreal Agent IN PROGRESS; (1) YOLOWEN on the run: "too many steps
for how long it's moving… larger step cycle, give it some pop, more character" → `walk` rebuilt as a 30 f / 575 cm/s@1.0 bound (review/anim3_pass.png),
exported; W/R regression FIXED (shared bCasting gate; now one clip-owner flag per chain). Unreal walk swap + PlayRate speed/345 DONE; (2) UE clip-switch
blending (3–4 f) — needed for idle→walk hop; then Q tail-sweep + E
stick/recollect gameplay rebuild in UE (needs tailflip/feather clips or stand-ins), attack-cancel token, delete empty UI/WBP_KitHUD (yolowen's OK).
NEXT: (1) yolowen saves NewMap (Ctrl+S) and plays; walk clip now slides harder at 0.6 → Animator stride/play-rate; (2) plays (File > Save Current Level As > /Game/KitArena/L_KitArena)
and gives feedback on camera distance/angle, speed, scale and the clips in motion; (2) hook fly/takeoff/land to a key (Space) and tune blends;
(3) Animator pass 2: ability clips tailflip/climb/dive/slam/pounce/dash/attack/cc timed to SFX beats + walk polish (toe-off, stride) → re-export; (3) promote GAME as the shipping model in docs/SCENE; (4) Artist:
mantle aurora teal-only from MOBA, optional wing normal; (5) later: physics asset, LODs only if profiling asks.

## (Original plan) Next
1. EXPORT PREP for UE5 (technical, look unchanged):
   - Fix card popping: realize feather cards at REST pose and skin them (weights transferred from KitBody/HeadA)
     instead of re-scattering on the deformed mesh every frame.
   - Fur (HeadFur/Fur particle hair) + `TailPlume` curves → UE Groom (Alembic) or hair cards; decide per part.
   - Test export: skeletal mesh FBX (UE axes/units: Z-up, cm) + one test clip; yolowen imports into UE5 and reports.
   - Measure triangle counts per part; agree a budget with yolowen once his UE5 version/Nanite use is known.
2. Animation clip set (BRIEF clip list), timed to SFX beats — on the export-ready rig.
3. Texture bake (wing curtain irregularity polish), UE materials.
4. ElevenLabs: Mage orb hit, Bruiser sword hit, airborne wind loop (service was busy).

yolowen 2026-10-31: GO on export prep, and fix the flagged polish items below along the way. Wing fold rig in progress
first (BRIEF "Wings in play"). UE5 not found in C:\Program Files\Epic Games on this PC — export to standard UE FBX
settings and let yolowen test the import.

## Flagged polish (authorised for export prep)
Tail plume reads as a smooth paddle; spine feathers hidden by wings from MOBA; wing curtains a bit regular;
mane cards bulk up on the side the head turns to; card popping (see Next 1).

## Unreal setup (2026-11-02)
- UE 5.8 installed (C:\Program Files\Epic Games\UE_5.8). UE project: `C:\Users\you\OneDrive\Documents\Unreal
  Projects\MyProject` (Blueprint-only, no Source/; lives in OneDrive — sync can fight builds/DDC).
- Claude Code has Epic's `unreal-engine-skills-for-claude-code` plugin (unreal-mcp skill).
- WORKING PROJECT = `...\Unreal Projects\MobaArena` (yolowen 2026-11-02; Blueprint-only; Unreal MCP + EditorToolset +
  MCPClientToolset enabled). MyProject is a scratch project — no longer used.
  UE "Editor Tools" plugin = `EditorToolset` in 5.8 (README name is wrong).
- VibeUE: REMOVED from the project 2026-11-08 (unbuilt C++ source blocked the editor from opening). Folder parked at
  C:/Users/you/Documents/UnrealPluginsParked/VibeUE; "VibeUE": Enabled false pinned in MobaArena.uproject. Not needed for our work.
  Its 39 skills are served by the editor (ListSkills/GetSkills over Unreal MCP), not copied into .claude/skills.
  On-demand web tools inside it: deep_research (DuckDuckGo + r.jina.ai), terrain_data (OpenStreetMap), Fab.
- 2026-11-02: GenerateClientConfig ran → MobaArena\.mcp.json; same `unreal-mcp` entry copied to Champ Tester\.mcp.json
  (needs a new Claude session to load). VibeUE.GenerateAgentConfig did nothing (plugin not built).
- Unreal MCP server CONFIRMED UP 2026-11-02 (http://127.0.0.1:8000/mcp, Auto Start on + set as project default).
  Tool Search mode: 3 meta-tools (list_toolsets / describe_toolset / call_tool), 19 toolsets incl. AgentSkillToolset,
  SkeletalMeshTools, AssetTools, MaterialTools, SceneTools, ActorTools.
- Next (yolowen in editor): enable Unreal MCP + Editor Tools plugins, Auto Start Server, build/enable VibeUE,
  then `ModelContextProtocol.GenerateClientConfig ClaudeCode` (.mcp.json) and `VibeUE.GenerateAgentConfig ClaudeCode`.

- 2026-11-02 PM session with the `unreal-mcp` server loaded: `call_tool` needs `toolset_name` + short `tool_name`; CaptureViewport returns
  a ~3 MB base64 PNG (decode to review/ with python); `SkeletalMeshTools.import_file` + `TextureTools.import_file` + MaterialTools node
  building + `SceneTools.add_to_scene_from_asset` cover the whole import. No save-level tool: yolowen saves the level in the editor.

## Open questions for yolowen
- Whether Nanite skeletal meshes / Groom are in play (UE 5.8 confirmed).
- Keep the arena-contract bone names in UE5 (recommended: yes, they're fine) — note `_L` bones are on the
  creature's anatomical right (it faces −Y).

Housekeeping before export: delete `pre_bruiser` attr, `ruff_c` vgroup, unused `WingTex`/`WingTexA` images,
`ring_ramp`, `*_old` meshes; `Collar`, `KitBody_old`, HeadB/C collections stay hidden/excluded.

- 2026-11-09 (PM): KIT PORT GO (yolowen). Q/W/E/R in Unreal were placeholders (W dash / R anim showcase), not the Kit Arena kit; brief corrected,
  kit copied to docs/KIT.md. Unreal pass A: flight state machine (bFlying/FlightUntil/FlyStacks/WCharges, takeoff→fly→land on enter/leave, passive
  stacks on attack). Pass B: W fly-then-dive knock-up, R brace-dash-stun + recast, Q hop + cone sweetspot, E energy cone + heal. Pass C: hittable
  dummies with HP bars. Then clip-switch blending (one-node AnimBP + slot montages 0.12 s), Q sweep-slow / E stick-recollect layers, HUD polish.
- 2026-11-09 (PM): Kit port pass A+B DONE (flight state, W/R/Q/E per KIT.md, energy, HUD passive readout). Awaiting yolowen's test. Next: pass C hittable
  dummies (HP bars, knock-up/stun/damage/heal visible) → clip blending → Q sweep-slow / E stick-recollect layers.
- 2026-11-09 (PM): yolowen GO on pass C dummies + ability clips + dash wall collision. IN FLIGHT in parallel: Unreal Agent (dash sweep/stop at walls,
  BP_KitDummy ×3 with HP/armor/regen/knock-up/stun, real damage numbers from KIT.md rank 1, right-click attack target, HUD dummy bars + floaters);
  Animator pass 4 (tailflip 14 f impact f7, climb 10 f, dive loop 9 f, slam 15 f, brace 9 f, dash loop 12 f, cast 12 f, hit 9 f). Then PM export →
  Unreal pass D: import clips, hook to phases, clip blending (one-node AnimBP + slot montages 0.12 s). yolowen must Ctrl+S NewMap after dummies are placed.
- 2026-11-09 (PM): Passes C + D DONE (dummies, wall-stop dashes, real hits/targeting/HP bars; 9 ability clips imported + hooked; slot-montage blending
  0.12 s). yolowen to Ctrl+S NewMap and play-test. OPEN after test: dash terrain-crossing + lane clamp, Q as true flip (needs root-motion hop), fore-leg rest pose
  (Blender Agent), hit-react hookup, Q sweep-slow / E stick-recollect layers, rank/level scaling, HUD polish, rename NewMap → L_KitArena, delete UI/WBP_KitHUD,
  ABP TargetSkeleton (yolowen, editor), hips-scale tracks visual check (yolowen).

## Status 2026-12-08
Pass E DONE (Q reliability + buffer, W/R dash distance, League-style instant move + held right-click, yaw 1500 deg/s; see LOG). Working UE project = `MobaArena 5.8`.
NEXT: (1) yolowen play-tests pass E (real mouse hold, dummy right-click, turn look); (2) MAP LOOK pass toward Summoner's Rift top lane (ground textures, brush,
river edge, tower, lighting) — Unreal Agent + Artist; (3) E redesign when yolowen has it; (4) Animator polish as play-tests dictate (turn-lean overlay only if asked).

## Status 2026-12-11
Animation pass 5 + Unreal pass F DONE (five chained attack clips, League attack cycle with stutter-step and windup cancel; see LOG). Pass E play-tested by yolowen:
"feels significantly better".
NEXT: (1) yolowen play-tests the attacks; decisions: attack3 wing opening, attack1 vs attack2 readability; (2) Animator touch-up only if that test asks for it;
(3) MAP LOOK pass toward Summoner's Rift top lane - Unreal Agent + Artist; (4) E redesign when yolowen has it.

## Status 2026-12-21 - browser platform (replaces the Unreal plan)
DONE: steps 1-4 (Kit exported, camera and movement, attack chain, abilities with HUD and sound), plus a template champion.
NEXT: (5) yolowen plays it and decides; (6) original top-lane-style arena, Artist + Blender Agent; (7) ability effects, browser testing, publish a link.
LATER: minions and an enemy champion, levels and ranks, E redesign, second champion.
