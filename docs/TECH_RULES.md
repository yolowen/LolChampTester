# TECH_RULES — Blender 5.2 on yolowen's PC, learned the hard way
Scripting goes through the Blender MCP connector; put results in `result`. Save with `bpy.ops.wm.save_mainfile()` after each step.
**Unreal is retired (2026-12-21).** The lines below about FBX, UE5 and the Unreal MCP are history. The game export is `scripts/export_web_glb.py` (docs/WEB.md); Hadal's is `scripts/export_hadal_glb.py`. Hadal's own Blender gotchas are in `docs/HADAL_MODEL.md`.

- Geometry-nodes inputs: set via `md.properties.inputs['Socket_N']['value']`, ALWAYS as Python floats (`2000.0`).
  An int silently deletes the `value` key and the input stops applying. Then call `obj.update_tag()`.
- `FeatherScatter*` sockets: Socket_2 density, Socket_3 size, Socket_4 flow, Socket_5 lift, Socket_6 seed;
  `*Masked` adds String `Mask` (vgroup name). In `FeatherScatterRadial*`, `Flow` is the radiation CENTRE (object-local).
- Vertex colour: CORNER-domain BYTE_COLOR `BodyColC` read by ShaderNodeAttribute. Point-domain FLOAT_COLOR gets
  corrupted on a mesh with a hair particle system. Feather cards use material `FeatherCard`, not `Feather`.
- Old particle `Fur` material renders red; use `Fur2`. Set `hair_length` explicitly per system, `factor_random` 0.
- Before `scene.ray_cast`: `bpy.context.view_layer.update()`. Parenting: set `matrix_parent_inverse` from a fresh
  `matrix_world`. Mirror a left-side part with negated euler y/z.
- NO Skin skeleton object remains in the file (2026-10-31). For shape changes use in-place, topology-preserving
  numpy deformation + a rollback point attribute (`pre_body`): keeps `BodyColC`, vgroups and scatters intact.
  Front-leg mesh axis ≈ (±0.49, −0.40); leg bones were re-seated onto it.
- Flattening the face buries the eyes unless the socket area is masked out. White flat cards on white skin read as
  bare skin at low lift — give face cards lift ≥0.05.
- ColorRamp elements re-sort by position: move transition stops together with the main stops or a dark band appears.
- `Matrix.Rotation` about world X/Y: verify tip coordinates before rendering — signs flip easily.
- Wings: radial rescaling can't remove deep scallops — rebuild the mesh. Wing UV = 0.3125·xy + (0, 0.5) in local
  space, so a rebuilt wing can be re-mapped exactly onto `WingTexB`.
- Wing pivots already carry ~36° dihedral; front-view surface comes from incidence about each wing's span axis.
- `kit.contact_sheet()` also writes `review/latest.png` even when `out=` is given. Executed code's `result` must be a dict.
- NaN vertex coords crash Blender: assert `not np.isnan(...)` before `foreach_set`; extrapolate past the ends of
  interpolated centrelines (clamping gives zero tangents → NaN).
- Moving connected bones one at a time double-moves joints: compute targets from stored originals, assign in two passes.
- `FeatherScatterGrad` (TailTuft): Socket_7 = Tip, Socket_8 = String `SizeMask` — `kit.set_scatter(tip=...)` (Socket_8)
  is WRONG for this group; set Tip on Socket_7 directly.
- `side` view preset crops the tail plume since the body grew 0.2 — widen distance if the tail matters.
- Masked scatters also land on EARLIER modifiers' realized cards (vgroup weights carry onto cards). Use
  `FeatherScatterMaskedBody` (skips `is_card`) for coat scatters; Mane/Ruff stay on the stacking group (ruff needs it).
- With Advanced hair on, particle hair length follows velocity, not `hair_length` — use curve strands (`TailPlume`).
- Render long batches ~3 views per script or the MCP bridge times out.
- Rig `tail_4` now follows the TailTuft axis (0,0.84,0.54) (fixed 2026-10-31 rig pass).
- Armature modifier deforms by vgroup NAME: a scatter-mask vgroup named like a bone (`head`, `spine`) becomes a deform
  weight and auto-weights overwrites it. Scatter masks on KitBody are now `fx_head`/`fx_spine`; never name a mask after a bone.
- Feather scatters re-distribute on the deformed mesh (evaluated vert count changes ~1% per pose) → cards pop/swim
  in the SOURCE. The game asset doesn't: `scripts/build_export.py` realizes cards once at rest and skins them (EXPORT).
- Wing R meshes are now TRUE X-MIRRORS of L (polish2): mesh x negated + faces reversed, UVs copied, R bones = S·L·S
  (head/tail x negated, roll negated), object Pinv/basis = S·M_L·S with S=diag(-1,1,1,1). Mirror a pose key L→R as
  loc (−x,y,z), quat (w,x,−y,−z). Edit the L side and re-mirror; never hand-tune R.
- `FeatherScatterMasked` (Mane/Ruff/Crown/antenna combs) did NOT tag `is_card`, so every later MaskedBody scatter
  (ChestCoat, Spine, ShoulderLow, WingRoot) stacked on Mane/Ruff cards ~9 cm off the body. TagCard added 2026-10-31.
- Realized scatter output is NOT "input mesh first, cards appended": find a scatter's cards by set-difference of
  evaluated verts with the modifier on/off (KD-tree), or by `tipamt`/`tip`/`is_card` attrs (a card block starts tip=0).
- Changing ANY earlier scatter mask/modifier reshuffles every later scatter's random layout (face indices shift) —
  re-run clearance checks after mask edits; whack-a-mole trimming of single cards does not converge.
- Wing curtain texture generator = `scripts/wingtexB_gen.py` (`make_tex(1024, WingVeins R)`; polar from root, forewing tip wraps to rows v<0.103);
  both wing sides share `WingTexB` via identical UVs. Curtain edges must be crisp (~2.5 cm edge in wing space) — gaussian
  profiles read as tie-dye. Wing washout at grazing angles came from Coat 0.15/rough 0.03 + Sheen 0.6, not the texture.
- Changing a folded plate's roof angle: rotate the bone matrix about a HORIZONTAL axis in the plate (normal × Z) through the
  ridge; a PCA axis of the inner-edge verts can come out parallel to the normal (hindwing) and the rotation does nothing.
- One MCP call evaluating KitBody (with cards) more than ~4 times times out; split metric runs.
- Fore/hindwing roots intersect each other and the body within ~0.48 of the hinge at rest. Exclude that root zone when
  testing intersections; use `BVHTree.overlap` on evaluated meshes (Solidify adds 0.06).
- Orthonormalise any frame built from PCA before turning it into a pose: a sheared 3×3 set as `matrix_basis`
  silently decomposes and the plate lands ~1 cm off.
- Rig L/R: `_L` bones sit at −X = the creature's anatomical RIGHT (it faces −Y). Names kept per arena contract.
- Inside-mesh test: build `BVHTree.FromPolygons` from base verts and use ray parity; `closest_point_on_mesh` normal test
  gives false OUTs. `BVHTree.FromObject(deform=False, cage=True)` errors in viewport mode.
- Re-parenting to a bone without moving anything: `Pinv = bone_world(tail).inverted() @ oldParent.matrix_world @ oldPinv`
  (keeps loc/rot/scale values, e.g. HeadA rot 5/0/−10).
- Big proportion changes: rebuild from the Skin skeleton (scripted), never stretch the frozen mesh. Small (<20%)
  changes: gaussian displacement is fine; keep a rollback point attribute (`pre_bruiser` on KitBody).
- Renders: EEVEE 1400×1050, camera tracks `CamTarget`, lights `LD_key/fill/rim`. Keep under ~15 s; wing Subd
  level 1 max. Avoid `modifier_move_to_index` (use `obj.modifiers.move()`); Subd level 2 + operators hang the bridge.
- Random Value node: use `outputs['Value']`. Vector maths: use `mathutils.Vector`, not tuples.
- Mystery card clumps: count evaluated faces per modifier inside a bounding box with each node modifier toggled.
- Antenna plumage = `antenna_L/R.Feathers`, not `HeadA.Crown`. Since the rig pass: `HeadA` bone-parented to `head`,
  antennae bone-parented to `crest_L/R` (children of `head`); eyes/lids/beak still under HeadA.
- Feather-card colour comes from the surface's `BodyColC` sampled at each card root (+ root→tip shade via card
  attr `tip`), so repainting the body recolours its cards. Lilac tip amount per scatter = Socket_8 `Tip` (float,
  stored as instance attr `tipamt`); `kit.set_scatter(..., tip=0.85)` works on Masked/RadialMasked groups only —
plain `FeatherScatter` has `Tip` on Socket_7, set it directly. The card mesh's own `Col` is no longer read.
- Tip hue = `au_ramp` driven by WORLD Y (−1.6 head … 3.2 tail) + noise, so moving the model along Y shifts the hues.
- Eye = `Eye` material radial ramp `snow_ramp` on object coords x,z (`ring_ramp` deleted in the export pass). Wing pattern =
  `WingTexB` only (`WingTex`, `WingTexA`, `WingTexB_old` deleted 2026-10-31; eyespot variant gone — backups have it).
- `Wing` material needs its Translucent BSDF mix (40%, fed by `WingTex`) or the unlit side of a wing renders near-black.
- Use `scripts/kit_lib.py` for renders, contact sheets, scatter settings and the SCENE.md dump instead of rewriting them.
- Scene fps is 30 (set 2026-10-31 for the wing-fold test; UE5 default). Author all clips at 30 fps.
- EXPORT (UE5): rebuild with `scripts/build_export.py` (bx.step_* one per MCP call), FBX with `scripts/export_fbx_bg.py` in a
  BACKGROUND Blender (`blender -b kit_champion.blend --python ...`); never hand-edit `EXP_*`. Collection `EXPORT` stays hidden.
- Scatter layout depends on the Subsurf level: viewport (1) and render (2) give DIFFERENT card layouts. The approved look is
  the RENDER layout, so realize cards with Subd at render_levels (`eval_mesh(render_levels=True)`), restore after.
- Realized cards = contiguous 21-vert blocks (FeatherCard verts, tip pattern 0,0,0,.12…1) → root = first 3 verts of a block.
- `new_from_object(preserve_all_data_layers=True)` keeps vertex groups; vgroups are NOT in `mesh.attributes`.
- Card shader → vertex colour: copy the FeatherCard nodes 1:1 into a GN tree (MapRange/Math/Mix/Noise/ColorRamp are shared
  node types), Attribute→Named Attribute, Geometry.Position→Position, store corner colour. Exact match, no noise re-coding.
- Particle hair is not scriptable: evaluated psys has no child cache (`co_hair` children = 0,
  `curves.convert_from_particle_system` → 0 curves). Blender's Alembic hair writer in RENDER mode does write render children
  → export emitter to a temp .abc, re-import, keep the Curves. KitBody `HeadFur`: interpolated children = 0 and all 3200
  parents sit on ONE point (−0.08, 2.76, 1.19) — stale mapping, effectively invisible. Artist decision.
- Alembic: `global_scale` scales the xform but NOT widths; bake ×100 into points+radius instead. Blender writes width =
  2×radius. Alembic can't carry `groom_color`. Imported .abc stays locked (WinError 32) until its CacheFile is removed
  (`bpy.data.batch_remove`; `cache_files` has no `.remove`).
- FBX for UE: scale ×100 in memory + `unit_settings.scale_length = 0.01` + apply_unit_scale → UnitScaleFactor 1, no node
  scale. `Armature` (bpy.types) has no `.transform()` → scale edit bones. Muted NLA tracks are skipped by the exporter.
- FBX re-import in background: a `scenes.new()` scene has no window → importer KeyErrors on pose bones; use
  `wm.read_homefile(use_empty=True)` as the scratch scene. `vertices[::n]` slicing is unsupported — use foreach_get.
- Wing material: WingTexA/WingTex nodes + `wmixAB`/`WingVariant` removed (WingVariant was 1); `wtexB` feeds Base Color directly.
- GAME pass 2 (lowpoly file): pose tests re-evaluate KitBody's scatter stack on every `view_layer.update()` (it is skinned to the rig) → a
  14-step bisection timed out the bridge. Set `KitBody.hide_viewport = True` around pose loops, restore after.
- `face_segments()` keeps the LARGEST component per label: separate shells (head → "neck", paws → leg labels) steal the vote and the body's
  neck/HR faces vanish. Run it on a body-only copy (`lowpoly2_uv.body_labels`).
- Weights interpolated from EXP_Body are NOT left/right symmetric (HR ≈ half of HL) → `mirror_weights()` copies −x onto +x with L/R names swapped.
- Random lock/tuft picking breaks symmetry: pick on the −x half and copy offsets through `mirror_map()`; the card envelope itself is asymmetric
  (average r(d) with r(mirror d)).
- `bmesh.ops.inset_region` copies the source verts' int layers onto the new verts: tag rim/inner loops by face adjacency afterwards, not by layer value.
- Flow map trick: bake NORMAL in TANGENT space with the card material's Normal = normalize(N + 0.6·fdir) (fdir = card root→tip, 21-vert blocks)
  → RG = feather direction in UV space. Pure tangent "normals" would be bent by Cycles' valid-reflection clamp, hence the +N.
- Numpy dilate/blur over several 2048² layers inside the MCP bridge exceeds its timeout (the script still finishes): wait for the files.

- GAME pass 2c: in-place reshaping can't un-box the front view — the foreleg tops (x 0.485 ± 0.12) set the lower width. The V comes from the
  scapular bulge + modelled lock shells over the upper foreleg (`scripts/lowpoly2c_lib.py`: `vtaper`, `default_specs`/`LOCKQ`, `build_locks`).
- Lock shells must be CONFORMED (each station snapped to the nearest body surface + small offset): straight/lifted locks float like teeth;
  almond width profiles read as gems — use a wide base tapering to a point (wprof 1.0/0.8/0.45), flat diamond section, tip curl for the silhouette.
- `uv.pack_islands(pin=True, pin_method="LOCKED", scale=False)` does NOT keep new islands off the locked ones (70% overlap). Use
  `pack_into_free()` (FFT placement into unused atlas space; old islands bit-identical). Locks only fit at 0.6x body texel density.
- `uv.unwrap` returns FINISHED but does nothing on PINNED loops, and when the OTHER islands are NOT pinned it repacks the WHOLE atlas (it
  wrecked every old island once; restored from the pass2b backup's loops). Pin old loops, unpin the target, unwrap, assert old UVs unchanged (`unwrap_locks`). Smart-project splits a diamond-tube lock into ~3 islands;
  a seam along the underside line + ANGLE_BASED gives 1 island per lock. GAME_Kit face attr `lock` (0 = not a lock; L 1..19, R 1001..1019).
- Albedo painting (`scripts/paint_feathers.py`): paint in 3D, not UV — rasterize GAME_Kit loop-tris into UV space (pos/normal/dP/du per texel), extend 6 px into gutters,
  then any pattern/blur defined on positions is seamless across islands. Low-pass colour with a 3D voxel grid (bincount splat + box blur + trilinear), not a UV blur.
  Blender's bundled Python has numpy only (no scipy/PIL): do PNG I/O through `bpy.data.images` in a `blender -b` run. Image pixels are bottom-up (row 0 = v 0), same as bake_*.npy.
- Contact sheets (scale 0.5) hide texture detail: judge painted texture on the full-size renders in renders/current/. Lock root end = the end nearer the lock-free body (BVH).
- Live GAME albedo = `T_Kit_Game_Albedo` on `M_Game_Body` (the `.001` orphans were deleted 2026-11-02).
- Card aurora = FeatherCard `au_ramp` (LINEAR stops 0 (.03,.78,.26) / .32 (0,.52,.58) / .62 (.32,.07,.78) / 1 (.92,.14,.45)), fac = clamp((Y+1.6)/4.8) + noise·0.35−0.175:
  on the mantle (Y −0.6…0.4) that is teal only. Violet starts at Y≈1.4, so "green→violet→pink" across the back needs a different mapping (brief call).
- Painted shapes are evaluated in each TEXEL's own flow frame, so big (40 cm) feathers bend on curved/faceted areas and their rims go wavy: for big
  shingles use a smooth designed flow field, not the baked card flow. Texture can't hide the faceting of the modelled locks and zigzag vertex tips from top-down.
- Mantle pass: `bmesh.ops.unsubdivide` (and `dissolve_verts` of a mirrored removal set) breaks exact L/R topology and makes 96-gons — for budget, DELETE body faces
  fully hidden under modelled shells instead (vertex ray along +n hits a shell face from below, mirror-AND), never decimate the symmetric skin.
- Taubin barely touches the modelled zigzag tips (they're mid-frequency); use plain Laplacian (30 it) + add back a Laplacian low-pass of the removed detail (no shrink).
- Conforming a stack of shells: snapping each vertex to the TOPMOST union surface crumples them at earlier shells' rims; use body-only snapping + a "lift" field
  (height of earlier shells above the body + clearance), dilated-smoothed over the shell grid (drape). Close lifted roots with a root skirt or you see inside.
- `uv.unwrap` on faces whose loops share UV coords with PINNED loops (fresh joined geometry = all UVs 0) collapses them; unwrap a temporary copy of only the target faces.
- Atlas free space is fragmented: big islands (≥0.06 UV) don't fit even at 0.5×; cut shells into strips (seam), collapse hidden skirt loops onto their rim UV, and let mirrored
  R shells SHARE the L islands (match R→L faces by mirrored centroid, then loop by vertex — vertex-only matching breaks the seam column).
- Re-painting after a geometry change: the Poisson seeds depend on the texel set, so the WHOLE feather layout reshuffles. Dump/reuse the seeds (`paint_feathers.py seeds=`)
  and merge with the previous albedo outside a 3D band around changed faces (`merge=`, face attr `mt_chg`).

- GAME export (lowpoly file): `scripts/export_game_fbx_bg.py` in a BACKGROUND Blender; the GUI file is never modified by it. UE 5.8 Interchange
  KEEPS Blender's armature null node as the skeleton root → name the armature OBJECT `root` (data `root_arm`, a same-named data block gave
  `Armature_001`) and add NO extra root bone; Blender re-import shows 32 bones/`hips`, UE shows 33/`root`.
- Bone-parented rigid plates (GAME wings) do not survive a UE skeletal import: bake matrix_world into the verts, skin 100% to the bone, flip the
  bone to deform (in memory). Blender 5 slotted actions: when pushing NLA strips on a renamed rig, check `action_slot` binds (`OBKitChampionRig`).
- Save textures for export from a COPY (`images.new` + `pixels.foreach_set` + `save()`): saving the original re-links its filepath.
- Mantle shingles (pass 2026-11-03) had 152 unweighted verts (`sh_s > 0`): any new conformed shell must get weights copied from the nearest skin vert;
  `check.json` `unweighted` must be 0 before import.
- Unreal MCP (`unreal-mcp` server, Tool Search mode): `call_tool` takes `toolset_name` (e.g. `editor_toolset.toolsets.scene.SceneTools`) + short
  `tool_name`; `CaptureViewport` requires the `annotations` object (zeros disable) and returns a ~3 MB base64 PNG that lands in a tool-results file —
  decode it with python to review/. Material textures: `ObjectTools.set_properties` on the TextureSample expression (`{"Texture": "<asset path>"}`),
  then `MaterialTools.recompile`. Interchange names anims `SK_<name>_Anim_<take>`. No save-level tool exists.
- FBX cm export, CONNECTED bones: `eb.head *= 100` in a loop double-scales children (parent tail drags the child head first) → rest skeleton has
  connected bones 100x out, invisible until a clip rotates them (explodes in UE). Scale edit bones from STORED originals and assert (fixed in both
  export scripts 2026-11-02). Verify any skeleton export with a round trip that applies a body clip and compares bone heads, not just the bbox.
- NLA strips default to HOLD extrapolation: with several tracks the top track's first frame leaks into every frame outside its range (bind pose,
  renders). Exporter sets `strip.extrapolation = "NOTHING"` and asserts the rig is at rest before writing.
- Animation (Blender 5.2 slotted actions): `act.slots.new(id_type='OBJECT', name=RIG)` → `layers.new` → `strips.new(type='KEYFRAME')` →
  `strip.channelbag(slot, ensure=True).fcurves.new(path, index=)`; world-frame deltas as `M^T R M` avoid guessing bone axes; the rest legs stand
  ~26°/19° ahead of shoulder/hip so any upper-leg swing needs a knee solve or the paws leave the ground (`scripts/anim_lib.py`).

- Anim pass 2 (2026-11-08): plant feet with `Anim.leg_ik/leg_ground` (sagittal 2-bone IK, hip point from `fk_point` of the parent chain) — use
  yz-PLANE bone lengths, not 3D (`leg_HL` has a 9 cm x-offset: 3D lengths put the rest toe 1.7 cm high and 14° off). A hips SCALE key inherits
  down the whole chain (legs too), so it lifts/sinks planted paws: key `P.S` only while every foot is airborne. Hips/spine/chest scale keys
  survive the FBX round trip (96 scale curves re-imported, values within interpolation of the keys) — UE import of scale tracks still to verify.
- Wing-plate intrusion metric (anim_preview_bg `wing_checks`): the forewing plate's ROOT vertex sits on the pivot inside the shoulder, so any
  mantled/forward/down wing pose flags "1 vert inside, 0.13–0.17 m" that is not visible clipping — the metric now skips verts < 0.30 m from the
  hinge; the hindwing root does the same at rest (never checked). Wing sweep = world-Z yaw on `wing_L/R` (`P.addm(..., (0, 0, -a))` sweeps BACK).
- Ability clips cut on a world-time phase machine in UE: author each end pose as the next clip's frame 1 (`climb` → `dive(0)`, `brace` → `dash(0)`,
  `slam` → `fly(0)`), loops keep frame N == frame 1 (period N-1), and a frame count N means (N-1)/30 s in UE.
- Anim pass 5 (2026-12-11, chained attacks): the FOLDED wing roof hangs from `chest` but lies over the abdomen/tail root (`hips`): chest yaw/roll
  against the hips sweeps its tips ~0.4 m sideways through the rump, and a nose-up body puts them in the ground (2.5 m lever). Counter-rotate
  `wing_L/R` to stay on the pelvis line and only ever pitch the roof UP (`anim_lib._overlap(level=True)`); a per-wing Y "lift" on the wing bone
  LOWERS the plate's inboard edge into the back (the pivot sits 0.36 m off the midline) - keep it <= 3 deg.
- Foreleg squash limit: the upper foreleg (0.39 m) hangs under the shoulder, so a shoulder joint below z ~0.45 with the paw planted ahead puts the
  elbow under the ground (ready stance is already 0.61). Squash with the hips / hind legs / neck, not the chest; `anim5_check_bg` reports
  `min_knee_joint_z` and names the bone of the lowest body vertex.
- `Anim.leg_ik3` (exact 3D leg solve) is singular when the ankle target is straight SIDEWAYS of the shoulder (a short, folded, far-out limb): the
  elbow flips ~90 deg in one frame. Cock a paw up-FORWARD-out, never straight out; watch `max_bone_step_deg`.
- A lifted heel pivots on the paw MESH's front-bottom edge (`PAW_PIVOT`, 3 cm ahead / 4.6 cm below the toe-bone tail): plant and measure slide
  there, not at the bone tail (which legitimately travels ~6 cm at 70 deg of heel lift).
- `pch` keys ease into every extremum, so a paw eased onto the ground lands soft: for an IMPACT put a key one frame before contact (f9 0.38 m up,
  f10 on the ground) - clips are sampled on whole frames, the paw then covers that distance in the last frame and stops dead.
- Anim pass 6 (2026-12-22): judge every clip from the GAME camera (behind, 56 deg down): `scripts/anim6_sheet_bg.py --views game,front6`. A wing raised past ~40 deg, or
  level on a nose-down body, turns edge-on and vanishes; pitch the wing bones back (-32 deg in `dive`). Claws only show if they pass outside or ahead of the head.
  `P.LS[leg]` stretches a limb uniformly about its shoulder (leg_ik3 solves for it); keep it at 1.0 on a paw that is taking weight. The supporting forepaw must
  follow its shoulder in a hard twist or its IK runs out of reach and pops. Run clips in parallel Blenders (about a minute for all nine).
- Bodies that choose their own clips (Hadal, 2026-12-24): crossfading two MOVING clips flips a hand or weapon that is about half a turn away, because the short way round is chosen anew every picture. Use `Melt` (`hadalmodel.js`): measure the difference once at the cut, fade it out along that path. Lay procedural bends (`hadalturn.js`) on top last and take them off first.
- Every clip of such a model needs the same tracks (sizes too), or a bone keeps a stretched value from the clip before. Export 120 keys a second with `--fps 120`, or they play at the wrong speed.
- A scene run by `game_shots.mjs` must fetch a module by the address the page really loaded (`performance.getEntriesByType('resource')`), not by its plain path: after an edit the plain path is a second copy.
- Ground discs under a floating body lie low (y 3 to 5) or they hide his hem.
