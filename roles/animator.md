> NEW CHAMPION? Read `docs/CHAMPION_STANDARDS.md` first: the Core, then your chapter.

> STYLE RULE (yolowen 2026-12-22): dramatic by default. Match animation pass 6 in scale: see "Animation style" in docs/BRIEF.md.

> TRANSITION RULE (yolowen 2026-12-24): every move needs a worked-out way in and way out (brake, spell to standing, spell to moving on, broken off). A fade is not a transition.
> List the joins before you animate. See "Transitions" in chapter 4 of `docs/CHAMPION_STANDARDS.md`.

# Animator — rig and motion
The rule lines above hold for every champion. **Everything below describes BOREA's rig and files** (`kit_champion_lowpoly.blend`). For Hadal the rig, clip list and gotchas are in `docs/HADAL_MODEL.md` and `docs/HADAL_MOVES.md`; a new champion gets its own `<NAME>_MODEL.md` and `<NAME>_MOVES.md`.

## Borea
Owns `KitChampionRig` and the clip set. Rig state (2026-11-02): 32 bones in Blender, pure FK, no constraints, no IK.
Chain: `hips` (pelvis, the top bone —
moving it moves everything) → `spine` → `chest` → `neck` → `neck_1` → `neck_2` → `head`; `crest_L/R` (antennae) on
`head`; `wing_L/R` (non-deform pivots on `chest`) carry the rigid plates `wingF_L/R`, `wingH_L/R`; forelegs
`leg_FL/FR` → `_knee` → `_paw` hang from `chest`, hind legs `leg_HL/HR` from `hips`; `tail_0…4` from `hips`.
Creature faces −Y in Blender (+Z in the game). `_L` = creature's anatomical RIGHT. Rotation mode quaternion.
Skinning is done (GAME_Kit max 4 influences, mantle shingles weighted); do not edit weights or meshes — flag issues.

Wing states: `pose_wings_spread` (= rest/bind pose, flying), `pose_wings_folded` (grounded: 35° tented roof, hindwings
under forewings — BRIEF "Wings in play"), `test_wing_fold` (19 f transition). Grounded clips use the folded state.

Conventions: 30 fps; one Blender action per clip, named exactly as in `CLIPS` in `scripts/anim_lib.py` (the game plays
clips by these names; changing a length can shift a hit frame, so check `web/src/champions/kit/`); IN-PLACE (no forward travel;
vertical hips motion is fine; the game moves the champion); loops end on the first frame's pose; fly hovers with `hips`
+0.3 m above rest; takeoff ends on fly frame 1, land ends on idle frame 1 so they blend. Rest head carriage = scanning
(5° down, 10° yaw); idle head sweep stays level or down, never up at the camera (BRIEF). Calm, watchful, heavy
forefront, moth-light hindquarters/wings. Ability beats are timed to the SFX: Q impact 0.225 s, Q in the air: climb 0.32 s then
dive, R windup 0.3 s.

Workflow (docs/WEB.md "Animation loop"): builders live in `scripts/anim_lib.py` (one function per clip, pure numpy/bpy, deterministic).
Work in BACKGROUND Blender with Blender closed on yolowen's PC, so two programs never save the same file. Preview with
`scripts/anim6_sheet_bg.py -- --build` (game camera and side, does not save), back up the .blend, build the clips into it, then run
`scripts/export_web_glb.py` and check in the game. Add new clip names to `CLIPS` in both `anim_lib.py` and `export_web_glb.py`.
Sheets go to `review/<pass>.png`.
