# UNREAL — MobaArena (UE 5.8) tool map, conventions and gotchas (Unreal Agent + Artist read this first)
Written 2026-11-02 from the first import session. Keep it to one page; new gotchas go at the bottom, one line each.

## The project
- `C:\Users\you\OneDrive\Documents\Unreal Projects\MobaArena` — UE 5.8, Blueprint-only (no Source/), plugins Unreal MCP +
  EditorToolset enabled. VibeUE is disabled and parked outside the project (2026-11-08): an unbuilt source plugin in Plugins/ stops the editor opening. It lives in OneDrive: a locked file or a failed save is reported to the PM, not retried blindly.
- Champion content: `/Game/KitChampion/` (`SK_KitChampion`, `SK_KitChampion_Skeleton`, `SK_KitChampion_Anim_<take>`,
  `Textures/T_Kit_*`, `Materials/M_Kit_*`). Nothing else of ours is in the project yet. Levels: yolowen's; the first import was
  placed in an unsaved `/Temp/Untitled_1` — there is NO save-level tool, yolowen saves levels (Ctrl+S).
- Source of truth for the model is Blender (`kit_champion_lowpoly.blend` → `scripts/export_game_fbx_bg.py` → `export/game/`).
  Unreal never edits geometry or textures; it imports them. Full import notes: `export/README_UE5.md`.
- Scale 1:1, Kit is 2.55 m tall, 6.5 m wingspan, faces **+Y** (rotate the mesh −90° yaw in a Character BP to face +X).
  `_L` bones = creature's anatomical right. 33 bones, root `root`.

## Talking to the editor (unreal-mcp server, Tool Search mode)
- Three meta-tools: `list_toolsets` (19 toolsets), `describe_toolset(<id>)` (returns every tool schema, 5–20 KB each — only
  for toolsets the brief touches), `call_tool(toolset_name=<full id>, tool_name=<short name>, arguments={...})`.
  The full id is the toolset name exactly as `list_toolsets` prints it (two spellings exist: `editor_toolset.toolsets.scene.SceneTools`
  and `EditorToolset.EditorAppToolset`). Object arguments are `{"refPath": "/Game/Path/Asset.Asset"}`; sub-objects such as
  material expressions are `/Game/.../M_X.M_X:MaterialExpressionTextureSample_0`.
- Return values: `{"returnValue": ...}`; `null` = success for void tools; `false` = failure; errors come back as text.
- Project skills live in the editor: `ToolsetRegistry.AgentSkillToolset.ListSkills` / `GetSkills([path])` — currently Epic's
  `material_basics`, `blueprint_basics`, `default_outdoor_lighting`, `unreal_skill_best_practices`. Load `material_basics`
  before material work and `blueprint_basics` before any Blueprint work; they outrank our defaults.
- Batching: `ProgrammaticToolset.get_execution_environment` once, then `execute_tool_script` with a `run()` that calls
  `execute_tool("<full.tool.name>", json)`; only json/math/datetime/copy/re/time importable. Use it for loops (many actors,
  many slots), not for single calls.

## Toolsets we use (short tool names)
| Toolset id | Tools that matter |
|---|---|
| `editor_toolset.toolsets.skeletal_mesh.SkeletalMeshTools` | `import_file(folder_path, asset_name, source_file, skeleton?, import_materials, import_textures, import_animations, create_physics_asset)`, `get_bone_names`, `get_bone_parent/children`, `get_material_slots`, `set_material(mesh, slot_name, material)`, `get_vertex_count`, `get_section_count`, `get_lod_count`, `get_bounds`, `add_socket/set_socket_transform`, `assign_physics_asset`, `get_skeleton` |
| `editor_toolset.toolsets.texture.TextureTools` | `import_file(folder_path, asset_name, source_file)` (same name = reimport in place), `get_size` |
| `editor_toolset.toolsets.material.MaterialTools` | `create_material`, `add_expression(material, expression_class, x, y)`, `connect_expressions(from, out, to, in)`, `connect_to_output(expr, out, MP_BaseColor/MP_Roughness/MP_OpacityMask/MP_SubsurfaceColor…)`, `get_expressions`, `get_property_input`, `list_expression_classes(material, search)`, `recompile` (raises on shader error), `layout_expressions`, `delete_unused_expressions` |
| `editor_toolset.toolsets.material_instance.MaterialInstanceTools` | `create(folder, name, parent)`, `list_parameters`, `set_scalar/vector/texture_parameter`, `set_static_switch_parameter`, `set_parameter_override` |
| `editor_toolset.toolsets.object.ObjectTools` | `get_properties(instance, [names])`, `set_properties(instance, '<json>')` — how you set a TextureSample's `Texture`, a Constant's `R`, a material's `TwoSided` / `ShadingModel` (`MSM_DefaultLit`, `MSM_TwoSidedFoliage`) / `BlendMode` (`BLEND_Opaque`, `BLEND_Masked`) / `OpacityMaskClipValue` / `bUsedWithSkeletalMesh`; `list_properties`, `search_subclasses` |
| `editor_toolset.toolsets.asset.AssetTools` | `find_assets(folder, name)`, `exists`, `create_folder`, `list_folders`, `move`, `duplicate`, `delete`, `save_assets([paths])`, `is_dirty`, `get_dependencies/referencers`, `read_file/write_file` (text, under /Game, plugin Content or Saved) |
| `editor_toolset.toolsets.scene.SceneTools` | `get_current_level`, `load_level`, `add_to_scene_from_asset(asset_path, name, xform, snap_to_ground)`, `add_to_scene_from_class`, `find_actors(name, tag, collision_channels=[])`, `remove_from_scene`, `set_actor_folder`, `trace_world` |
| `editor_toolset.toolsets.actor.ActorTools` | `get/set_actor_transform`, `look_at`, `get_actor_bounds`, `get_components`, `add/remove_component`, `set_parent_component`, `set_label`, tags |
| `EditorToolset.EditorAppToolset` | `CaptureViewport(captureTransform?, annotations, bShowUI)`, `CaptureAssetImage(assetPath)` (thumbnail), `CaptureEditorImage`, `SetCameraTransform`, `GetCameraTransform`, `FocusOnActors`, `OpenEditorForAsset`, `SelectActors/Assets`, `SetContentBrowserPath`, `IsPIERunning`, `StartPIE/StopPIE`, `SearchCVars` |
| `EditorToolset.LogsToolset` | `GetLogEntries(category, pattern, maxEntries)` — read import/shader warnings; `GetLogCategories` |
| `editor_toolset.toolsets.blueprint.BlueprintTools`, `ObjectTools` | Character BP / AnimBP work (not started; load `blueprint_basics` first) |

## Standard review views (Kit at the origin facing +Y; pass as `captureTransform`, FOV is the viewport's 90°)
| View | location (cm) | rotation (pitch, yaw, roll) |
|---|---|---|
| `moba` (55° overhead, the one that matters) | (0, −840, 1100) | (−55, 90, 0) |
| `hero34` (wide ¾ front) | (−620, 620, 330) | (−13, −49, 0) |
| `front34` (close ¾ front) | (−450, 350, 260) | (−11.5, −45, 0) |
| `face` | (−200, 330, 230) | (−7.5, −49, 0) |
| `side` | (−800, −150, 150) | (−2, 0, 0) |
| `rear34` | (450, −600, 300) | (−16, 135, 0) |
Capture → tool-results file → `python scripts/ue_capture_decode.py <file> review/<pass>_<view>.png` → `scripts/ue_sheet.py` (see skill).
`SetCameraTransform` with the same pose leaves yolowen's viewport on the view you captured.

## Conventions
- Assets: `SK_`, `T_`, `M_` master, `MI_` instance, `ABP_`, `BP_`, `A_` (anims, UE names imports `SK_<mesh>_Anim_<take>`), folders
  `/Game/KitChampion/{Textures,Materials,Animations,Blueprints}`. Material slots stay `M_Game_Body/Wing/Cards` (from Blender).
- Import: `import_materials=False`, `import_textures=False`, textures imported separately, materials hand-built (see
  `export/README_UE5.md` §3). Reimport in place for texture changes; for mesh changes delete SK + skeleton + anims and import again,
  then re-assign the 3 slot materials (`set_material`) and `save_assets`.
- Performance posture (League budget): 1 LOD, 3 sections, no Nanite on skeletal meshes, no translucency (cards are Masked), one
  texture sample per material, instances for variants. Report tris (from Blender `check.json`, UE has no tri query), render verts,
  sections, bones.
- Save after each asset-changing step: `AssetTools.save_assets([...])` (empty list = all dirty assets; avoid while a level is dirty,
  it may prompt in the editor). Stop PIE before editing assets.

## Playable prototype (2026-11-03) — `/Game/KitArena/`
- LEVELS (2026-11-08): the lane arena lives in `/Game/KitArena/NewMap` (yolowen's save; GameMode override set). `L_TestArena` is an EMPTY template
  level (grid floor, no override) — do not build in it. Size refs in NewMap: outliner folder `Arena/SizeRefs` (3 minion 1.1 m, champion 1.8 m,
  tower Ø3×8 m cylinders/cubes with M_Arena_Wall). Lane path top z=32, floor top z=30, lane along X, y ±500, jungle walls y ±900.
- SCALE LOCKED 2026-11-08: mesh RelativeScale3D 0.6, z −77, capsule r45 h77 (SK origin at the feet, 255 cm tall at 1.0 → 153 cm at 0.6). Camera signed off (BRIEF).
- `BP_KitChampion` (Character): Mesh = SK_KitChampion at (0,0,−125) yaw −90 (faces +X), capsule r70 h125, `CharMoveComp` MaxWalkSpeed 500,
  OrientRotationToMovement, RotationRate yaw 540; `CameraBoom` (SpringArm, absolute rotation pitch −56, arm 2000, no collision test, lag 10)
  → `MobaCamera` (FOV 55). Mesh AnimationMode = AnimationSingleNode; clips are swapped from the event graph with `PlayAnimation`.
  Event graph (written with the Blueprint DSL): Tick → if right mouse held: hit under cursor → `MoveTarget`/`HasTarget`; steer with
  `AddMovementInput` in XY until within 80 cm; speed > 20 → walk clip, else idle (`Walking` flag). Variables `MoveTarget`, `bHasTarget`, `bWalking`.
- `BP_KitPlayerController` (ShowMouseCursor, click events), `BP_KitGameMode` (DefaultPawn = BP_KitChampion_C, PC = BP_KitPlayerController_C).
  Level: World Settings → GameMode Override = BP_KitGameMode_C; PlayerStart at (−200, 0, 140).
- Test arena: StaticMeshActors with `/Engine/BasicShapes/Cube` — floor 60×60 m (top at z≈0.6), 4 walls 3 m high at ±30 m, 6 pillars 2×2×4 m.
  Built in the editor's Untitled level; yolowen saves it under `/Game/KitArena/` (no save-level tool).
- Controls: hold/press RIGHT MOUSE on the ground to move (League-style, hold to steer). Nothing else bound yet.
- LEAGUE CAMERA (yolowen 2026-11-03, reference: Summoner's Rift gameplay): spring arm pitch −56°, length 2250 (League max zoom), absolute rotation,
  no lag, camera FOV 66° horizontal (≈40° vertical at 16:9, the community figure for League), yaw 0 = screen-up is +X. MaxWalkSpeed 345 (Rumble's
  base MS, League units ≈ cm), RotationRate 720. CHAMPION SCALE TRIAL: mesh RelativeScale3D 0.4 (≈1 m tall, 2.6 m wingspan), capsule r30 h50,
  mesh z −50 — at 1.0 Kit filled a third of the lane. Lane: dirt path 10 m wide (League lane ≈ 1000 units) between 2 m jungle walls 6 m thick.
  Arena materials `/Game/KitArena/Materials/M_Arena_Ground` (grass), `M_Arena_Wall` (rock), `M_Arena_Path` (dirt): flat Constant3Vector colours.

## Gotchas (append here)
- Blueprint DSL: bool variables lose their `b` prefix in node ids (`bWalking` → `Variables|Default|GetWalking/SetWalking`); `find_node_types`
  REQUIRES `context_pins: []`; `get_node_type_pins` creates no lasting nodes; `(bind (a b) (PureNode …))` of a PURE node re-instantiates it per
  use (two cursor traces per tick — harmless); multi-output structs bind positionally (`BreakHitResult` → 5th = Location); events are
  `EventBeginPlay`, `EventTick (DeltaSeconds)`; Key struct pins take the key name as a string (`:Key "RightMouseButton"`).
- `ActorTools.add_component(owner=<Blueprint asset>)` adds an SCS component (`…BP_X_C:Name_GEN_VARIABLE`); set its defaults with
  `ObjectTools.set_properties` on that path; inherited components live on the CDO (`Default__BP_X_C:CharacterMesh0 / CollisionCylinder / CharMoveComp`).
- Game-mode override: `set_properties` on `<Level>:PersistentLevel.WorldSettings` `{"DefaultGameMode": "<BP path>_C"}`.
- `StartPIE` can return "PIE ended before warmup completed" while PIE is in fact running (check `IsPIERunning` + log "PIE: Server logged in");
  `CaptureViewport` during PIE needs `captureTransform` (overrides the game camera) → use `CaptureEditorImage` to see the play session.
- `load_level` refuses while the current level is dirty and MCP cannot save an Untitled level: build in the current level and ask yolowen to Save As.
- `AssetTools.duplicate("/Engine/Maps/Templates/Template_Default", "/Game/.../L_X")` is the only way to make a new level over MCP.
- UE 5.8 Interchange keeps Blender's armature null as the root bone → the exporter names the node `root`; a same-named data block
  produced `Armature_001`. Expect 33 bones; 34 means the FBX was written with the old naming.
- `CaptureViewport` REQUIRES the `annotations` object (zeros + `classFilter` `/Script/Engine.Actor` disables overlays) and returns a
  ~3 MB base64 PNG that Claude Code parks in a tool-results file — never try to read it inline; decode it.
- `call_tool` without `toolset_name`, or with the full dotted tool name as `tool_name`, returns "Tool not found".
- TextureSample textures are set with `ObjectTools.set_properties(expr, '{"Texture": "<asset path>"}')`, then `MaterialTools.recompile`
  (compiles silently; a shader error raises). Constants: `{"R": 0.9}`.
- `SceneTools.add_to_scene_from_asset` on a SkeletalMesh spawns a `SkeletalMeshActor`; its refPath contains the level name
  (`/Temp/Untitled_1.Untitled_1:PersistentLevel.SkeletalMeshActor_UAID_…`) and changes when the level is saved under a real name.
- Deleting an SK that an actor references: remove the actor first (`remove_from_scene`), then delete anims → SK → skeleton.
- System Python on this PC has no Pillow; use Blender's bundled Python (`blender.exe -b --python`) for image work.
- Posing a clip for a capture (verified): `ObjectTools.set_properties` on the actor's `…SkeletalMeshComponent0` with
  `{"AnimationMode":"AnimationSingleNode","AnimationData":{"animToPlay":"<anim asset path>","bSavedLooping":true,"bSavedPlaying":false,
  "savedPosition":<seconds>,"savedPlayRate":1}}`, then `CaptureViewport`. `bUpdateAnimationInEditor` cannot be set over MCP (not needed).
  AnimSequence props readable: `SequenceLength`, `NumberOfSampledKeys`, `RateScale`, `bEnableRootMotion` (30 fps: 19 keys = 0.6 s).
- A clip that "explodes" the mesh in UE while static poses look fine = wrong REST skeleton in the FBX (bones far from their parents), not a UE
  setting; round-trip the FBX in Blender with a body clip applied before blaming the importer (fixed 2026-11-02, connected-bone scaling).
- Verified clip recipe: idle 3.97 s, walk 0.97 s, fly 0.77 s (hips +30 cm, hover), takeoff 1.17 s, land 0.97 s; all in place, root static.
- `ActorTools.set_actor_transform` with a PARTIAL xform (location only) RESETS the unspecified rotation and scale to identity despite the schema's
  "don't change" wording — always pass location + rotation + scale. Spawn-time scale on `add_to_scene_from_class` does apply.
- Editing the editor world or a CDO while PIE runs does not touch the running PIE world: StopPIE → edit → StartPIE to see it.
- The template level's ground is a Landscape (not a StaticMeshActor); put arena floors ≥ 20 cm above z=0 or it shows through.
- Param names (2026-11-08): `ObjectTools.get_properties(instance, properties=[...])`, `set_properties(instance, values='<json>')`,
  `AssetTools.find_assets(folder_path, name)`; `StaticMeshComponent0` material: `set_properties(..., '{"OverrideMaterials": ["<mat path>"]}')`.
- `add_to_scene_from_asset('/Engine/BasicShapes/Cube' | 'Cylinder', …)` spawns a StaticMeshActor; its UAID refPath contains the level name.
- Editing editor-world actors while PIE runs is allowed (it persists for the next PIE); `StartPIE` → "PIE ended before warmup" again = running.
- Blueprint DSL (2026-11-08): `write_graph_dsl` APPENDS and a failed write leaves partial nodes — clear the graph first (`find_nodes` title "" → `delete_node` each) and
  send the whole graph again. HUD draw event id is `EventReceiveDrawHUD (SizeX SizeY)`; functions with out-params bind positionally in output order
  (`(bind (hit ok) (Game|Player|GetHitResultUnderCursorByChannel pc "TraceTypeQuery1" false))`, HitResult first); `(bind (_a _b _c _d loc) (Collision|BreakHitResult hit))`.
  Another BP's variables: `Class|BPKitChampion|GetHP :self champ` after `(bind champ (Utilities|Casting|CastToBP_KitChampion :Object x) (:then …) (:CastFailed))`.
  Don't name a BP variable `Level` — `GetLevel` collides with Actor::GetLevel. Keys without Input settings: `WasInputKeyJustPressed pc "Q"` / `"MouseScrollUp"` on Tick.
- `BlueprintTools.create(asset_type=/Script/UMG.UserWidget)` makes a real WidgetBlueprint but there is NO widget-tree tool over MCP (the asset stays empty) →
  HUDs are AHUD Blueprints (`BP_KitHUD`, DrawRect/DrawText; default Font pin = engine medium font, tiny at 1080p — use Scale ≥ 1.2); set
  `HUDClass` on the GameMode CDO, then COMPILE + save the GameMode or PIE still spawns the base `HUD_0`.
- `ObjectTools.set_properties` on a PIE-world actor (`/Game/KitArena/UEDPIE_0_NewMap.…`) refuses BP variables ("could not be set") — reads work, writes don't.
- Spawned-at-runtime projectile recipe: `BP_KitProjectile` = StaticMeshComponent (Cube 0.15, Movable, BodyInstance.CollisionEnabled NoCollision) + ProjectileMovementComponent
  (InitialSpeed/MaxSpeed 1600, gravity 0) + CDO InitialLifeSpan 1.5; spawn with `Game|SpawnActorfromClass :Class "<BP>_C" :SpawnTransform (MakeTransform …) :CollisionHandlingOverride "AlwaysSpawn"`.
- Re-importing clips (2026-11-08): `SkeletalMeshTools.import_file` REFUSES an existing asset name ("already exists") — import into a temp folder
  (`/Game/KitChampion/Import2`, same asset_name, `skeleton=` the existing skeleton), `AssetTools.delete` the old `_Anim_*`, `move` the new ones up,
  delete the temp SK + folder. Deleting an anim NULLS every `PlayAnimation` pin that referenced it (read-back shows `0`) → rewrite the graph after.
- Blueprint DSL WRITE ids for bool vars are `Variables|Default|SetWalking` / `GetWalking` (no `b`) even though read-back prints `(|SetbWalking …)`;
  SpawnActor reads back as `Game|SpawnActorBPKitProjectile` but must be WRITTEN as `Game|SpawnActorfromClass :Class … :SpawnTransform … :CollisionHandlingOverride "AlwaysSpawn"`.
  A failing `write_graph_dsl` inside `execute_tool_script` aborts the whole script (no Python except); re-run clear+write. `(bind x …)` inside an `(if …)` body is fine.
- The importer path is the legacy FbxFactory (log `LogFbx: … Recreating bind pose succeeded` is normal); animation scale tracks: no MCP way to read
  curve data, so hips-scale squash is UNVERIFIED in UE — judge it by eye in PIE (takeoff crouch / spawn fall).
- `Development|PrintString :Duration 0.0` every tick = a steady on-screen status line (used for "Recalling").
- W/R regression 2026-11-08 (fixed): a cast gate shared with the left-click attack (`bCasting` held 0.67 s per click) swallowed W/R presses, and ungated
  Q/E fired mid-dash/mid-hover. Rule now: ONE clip-owner flag per chain (`bCasting` for W/R/spawn/fidget, `bAttacking` for the attack, `bRecalling`),
  Tick locomotion switch gated on all three; W/R cancel the attack (`SetAttacking false`) and its RetriggerableDelay tail checks `bAttacking` before
  playing idle; Q/E/attack gated on `busy` = casting|recalling|attacking. Never gate a higher-priority cast on a lower-priority one's flag.
- Kit port 2026-11-09: timed sequences in Tick are driven by WORLD-TIME variables, not Delay nodes — `Phase`/`PhaseUntil` (1 W-climb, 2 R-brace, 10 dash, 20 lockout),
  `NextClip`/`ClipUntil` (1 fly loop, 2 idle) and `FlightReq` (processed at the top of the next Tick) — so casts can interrupt each other and never leave a
  pending Delay. Dashes = per-tick `SetActorLocation(teleport)` toward `DashTarget` at `DashSpeed` (no VInterpConstantTo node exists in the DSL catalogue).
  Hover = mesh `SetRelativeLocation` z FInterpTo `MeshZ` (−77 ground, −17 hover, +73 climb). Debug shapes: `Rendering|Debug|DrawDebugSphere/Line/Cone`
  (cone angles in RADIANS). `Class|CharacterMovementComponent|Get/SetMaxWalkSpeed :self cm`. No Int Max node — use `(select (< a 1) 1 a)`.
  Avoid `/` by a value that can be 0 (K2 logs a divide-by-zero warning) — divide by `(Max x 1.0)`.
- HUD DrawHUD must wrap every draw in the cast's `(:then …)` continuation; read-back flattens it to inline casts that do NOT write back.
- Dummies/collision 2026-11-09: `BlueprintTools.create(asset_type /Script/Engine.Actor)`; SCS components via `ActorTools.add_component(owner=<BP asset>)` → `BP_X_C:Name_GEN_VARIABLE`;
  promote a component to root with `set_parent_component(component=BP_X_C:DefaultSceneRoot_GEN_VARIABLE, parent=<new root>)`; `get_components` does NOT accept a BP asset.
  Collision profile over MCP: `set_properties(cap, '{"BodyInstance":{"CollisionProfileName":"Pawn"}}')`; mesh `{"BodyInstance":{"CollisionEnabled":"NoCollision"}}`.
- BP functions: `add_function_graph` + `add_function_param(graph, name, "float"/"bool", input_param=true)` then `write_graph_dsl(graph=<fn graph>, "(fn Name (Params) …)")`.
  Call from another BP: `(Class|BPKitDummy|TakeHit :self dd :Amount …)` / `Class|BPKitDummy|Get<Var>` / `Set<Var> :self dd :<Var> v` (the function id is NOT visible from inside the
  owning BP's own graphs). Exec cast inside a `(for …)` body with `(:then …)` works and the flow continues after the loop (verified).
- Material tint: `MaterialTools.create_material` + `add_expression(MaterialExpressionVectorParameter)` + `set_properties(expr, '{"ParameterName":"Tint","DefaultValue":{…}}')` +
  `connect_to_output(expr,"",MP_BaseColor)` + `recompile`; drive it at runtime with `Rendering|Material|SetVectorParameterValueonMaterials :self <mesh> :ParameterName "Tint" :ParameterValue col`
  (no DMI needed; `Rendering|Material|SetVectorParameterValue` is the ParameterCollection version).
- DSL assertion errors from `write_graph_dsl` are NOT catchable with try/except inside `execute_tool_script` (the whole script aborts); a failed write on a NEW function graph
  deletes that graph. `Math|Trig|Sin(Degrees)` (not Math|Float); `Camera|ProjectWorldtoScreen` (pure: ScreenPosition, ReturnValue); `Math|Vector2D|BreakVector2D`;
  `Collision|SphereTraceByChannel` → `(bind (hit ok) …)`, `Collision|SetCollisionResponsetoChannel :Channel "ECC_Pawn" :NewResponse "ECR_Ignore"`.
- Dash collision recipe: pre-clamp with a sphere sweep on Camera (TraceTypeQuery2 — dummies' Pawn profile ignores it, walls block it), then per-tick `SetActorLocation(..., sweep=true)`
  and compare the reached location to the intended step (>2 cm short = blocked → arrival); champion capsule ignores Pawn during Phase 10 so dashes pass through dummies.
- AnimBP over MCP (2026-11-09): `BlueprintTools.create(folder, "ABP_X", asset_type "/Script/Engine.AnimInstance")` makes a REAL AnimBlueprint (AnimGraph + EventGraph);
  `TargetSkeleton` cannot be set over MCP (read/write both refused) — it still runs on the mesh (montages use the mesh's skeleton). AnimGraph nodes: `create_node(graph=<ABP>:AnimGraph,
  type_id "Animation|Montage|Slot'DefaultSlot'")` → pins Source/Pose; wire `Pose` → `AnimGraphNode_Root_0.Result` with `connect_pins`. Mesh CDO: `{"AnimationMode":"AnimationBlueprint",
  "AnimClass":"<ABP path>_C"}`. Clips then play as `Animation|Montage|PlaySlotAnimationasDynamicMontage :self (Components|SkeletalMesh|GetAnimInstance mesh) :Asset … :SlotNodeName
  "DefaultSlot" :BlendInTime 0.12 :BlendOutTime 0.12 :InPlayRate 1.0 :LoopCount 9999|1 :BlendOutTriggerTime (- 1.0) :InTimeToStartMontageAt 0.0` (returns the montage → keep it in a var for
  `Animation|Montage|MontageSetPlayRate :self ai :Montage m :NewPlayRate r`). `Components|Animation|SetPlayRate` does nothing under an AnimBP. A one-shot montage that ends with nothing
  queued leaves the slot EMPTY (reference pose) — always re-arm the loop (idle/walk/fly) via `NextClip` ~0.1 s before the clip ends. LoopCount: use 9999 for "infinite" (negative untested).
- PROJECT PATH (2026-12-07): the live project is `Unreal Projects/MobaArena 5.8` (copy made by Unreal's version prompt); `MobaArena` is a frozen backup.
- AnimBlueprints made over MCP have TargetSkeleton = None: they run in the session that created them and FAIL TO COMPILE after an editor restart
  (character stuck in bind pose). MCP cannot set it; run `scripts/ue_fix_abp_skeleton.py` in the editor console (`py "<path>"`, yolowen pastes it) —
  the same route (editor Python via the console) works for any property `ObjectTools.set_properties` refuses. Always set it right after creating an ABP.
- Never call `AssetTools.get_asset_tags` on a Blueprint: it returns the multi-KB FiBData search blob. Use it on non-Blueprint assets only.
- The editor opens on `/Temp/Untitled_1`, not the lane: `load_level("/Game/KitArena/NewMap")` at every kickoff.

- BP_KitChampion graph SOURCE (2026-12-07): `scripts/ue_gen_kitchampion_dsl.py` generates `scripts/bp_kitchampion_dec07.dsl.txt`; edit the generator, never the read-back (read-back is lossy and
  reorders). Landing it: StopPIE → delete nodes in batches of ≤400 per call (`delete_node` ≈ 0.25 s each) → `write_graph_dsl` → `compile_blueprint(warnings_as_errors=true)`. The 65 KB write blocks the
  game thread for >5 min and the MCP call times out at 300 s while the write still completes — poll with `find_nodes(entry_points_only=true)`, then compile. Dry-run on a duplicate BP first.
- Big text to/from the editor without passing it through the model: `AssetTools.write_file/read_file` take absolute paths under `<project>/Saved/` (we use `Saved/KitDsl/`), callable from `execute_tool_script`.
- PURE NODES ARE RE-EVALUATED by every exec node that reads them (`GetActorLocation`, cursor trace, any `(bind x <pure expr>)`): a value computed "before" a `SetActorLocation` and compared "after" is
  recomputed from the new position. That was the one-tick dash bug (every W/R/Q dash ended on its first frame). Latch anything that must stay stable into a BP variable, or use an impure node's outputs.
- An exec cast `(bind x (Utilities|Casting|CastTo… ) (:then …) (:CastFailed …))` ENDS the flow: statements after the enclosing `if` only run on its false branch (the held-right-mouse bug: nothing else
  ticked while the button was down). To continue regardless: `(Utilities|FlowControl|Sequence (:then_0 <cast stuff>) (:then_1 <rest of the tick>))`.
- No Delay/RetriggerableDelay tails in BP_KitChampion any more (spawn, attack, fidget are world-time: `Phase 20`, `AtkStage/AtkUntil`, `NextClip 3`); a cancel is just a flag write. Cast gates: Q/W/R need
  `Phase == 0` (not `bCasting`); Q press is buffered 0.35 s in `QBufUntil`; inputs and cursor are latched once per tick into `bInQ/W/E/R/Lmb/Rmb`, `bCurOK`, `CurLoc`.
- Dashes (2026-12-07): the cast pre-clamps with a sphere trace (r 40, Camera channel, capsule-centre height) → `DashTravel`/`DashTarget` (stops with the capsule 46 cm from a wall face), then Phase 10 moves
  in a straight line with NO sweep (a sweeping move also stops on the 2 cm lane lip and when hugging a wall). W range = BP variable `WDiveRange` (CDO default 550); `DashMinUntil` enforces minimum fall/flip time.
- Movement feel: CharMoveComp CDO MaxAcceleration 100000, BrakingDecelerationWalking 100000, GroundFriction 100, RotationRate yaw 1500, `bTickBeforeOwner=false` + BeginPlay
  `Components|Tick|AddTickPrerequisiteActor(CharMoveComp, self)` so input added in Tick moves Kit in the SAME frame (default order is CMC first = one frame late). Proof trick: set
  `Utilities|Time|SetGlobalTimeDilation 0.5` on the command tick; next tick's displacement / speed equals the dt of whichever frame the movement component used.
- SELF-TEST: set `DebugScript` (int, CDO default 0) to 1 via `set_properties` on `Default__BP_KitChampion_C`, StartPIE, wait 15 s, read `LogBlueprintUserMessages` lines starting `DBG` (move, hold, Q idle, Q in
  attack windup, W + dive 500, buffered Q in landing lockout, R, dive into the end wall), then set it back to 0 and compile. It drives the same latches as the keys (`bDbgQ/W/R/Lmb/Hold`, `DbgCursor`).
- PIE TIMING IS GARBAGE WHILE THE EDITOR IS IN THE BACKGROUND: 3 fps, dt clamped to 0.333 s. For timing tests set `/Script/UnrealEd.Default__EditorPerformanceSettings` `bThrottleCPUWhenNotForeground` false
  with `ObjectTools.set_properties`, and set it back to true afterwards.
- DSL write ids differ from the ids `get_node_infos`/read-back print: `Game|Player|GetHitResultUnderCursorbyChannel`, `Collision|SetCollisionResponsetoChannel`, `Math|Rotator|FindLookatRotation`,
  `Utilities|Time|GetGameTimeinSeconds`, `Animation|Montage|MontageSetPlayRate`, `Animation|Montage|PlaySlotAnimationasDynamicMontage`; self node for `create_node` is `Variables|Getareferencetoself`.
  `find_nodes` matches the DISPLAY title (AddTickPrerequisiteActor is found by "Prerequisite", not by the function name). A typed `GetAllActorsOfClass` array needs no cast inside `(for d dummies …)`.
- BP variable defaults: `ObjectTools.set_properties` on `Default__BP_X_C` works and survives compile. Compiling/duplicating BP_KitChampion leaves BP_KitHUD and BP_KitDummy dirty with identical graphs — save them too.
- `AssetTools.duplicate` of a Blueprint adds its class to node search results (`Class|BPKitChampionPreDec07|…`); harmless. Rollback point for this pass: `/Game/KitArena/Backup/BP_KitChampion_pre_dec07`.
- ATTACK CYCLE (2026-12-11, anim pass 5): all numbers live in the BASIC ATTACK TABLE at the top of `scripts/ue_gen_kitchampion_dsl.py`. `AtkStage` 1 = windup (locked, `bAttacking`), 2 = settle (clip still
  playing, Kit free), 0 = none; `NextAttackTime` is the attack timer for auto AND manual attacks; `AtkSpeedMul` (1.0 at BeginPlay) divides both periods. Rollback: `/Game/KitArena/Backup/BP_KitChampion_pre_anim5`.
- A BP's own function graphs ARE callable from its graphs: id `CallFunction|<Name>` (`find_node_types` shows it once the function exists). The self-tests now live in function graphs (`DbgScript1`,
  `DbgAtkTest`, helper `DbgLine(Label, V1..V8)` → `DBG <label> [names] | t=.. | v1 | ..`): the EventGraph is ~1840 forms (write ≈ 285 s) and a test changes without touching it.
- Rewriting a function graph: delete every node EXCEPT the entry (`find_nodes(entry_points_only=true)`) and `write_graph_dsl` again. `remove_function_graph` + `add_function_graph` with the same name in one
  session returns `<Name>_0` (and the write fails with "AddEvent|<Name> does not exist"). `write_graph_dsl` compiles the whole BP at the end: a broken OTHER graph makes it report failure although the nodes landed.
- Holding a one-shot's last frame: `PlaySlotAnimationasDynamicMontage … :BlendOutTriggerTime 0.0 :BlendOutTime 30.0` — after the clip ends the slot weight stays 1.0 (measured) until the next montage takes the
  slot with ITS blend-in, so no "re-arm 0.1 s before the end" and no reference-pose pop when chaining. Used by the attack clips only.
- Montage ground truth for self-tests: `Animation|Montage|MontageIsActive :self ai :Montage m` (false as soon as m blends out; with no Montage pin = "any montage active"), `MontageGetPosition`,
  `GetSlotLocalWeight :SlotNodeName "DefaultSlot"` (clamped to 1), `Utilities|GetObjectName (GetCurrentActiveMontage ai)` → `AnimMontage_N` (dynamic montages carry no clip name). Pose numbers:
  `Transformation|GetSocketLocation :self mesh :InSocketName "leg_FL_paw"` (bone names work; the value is last frame's pose).
- Pure nodes again: `Math|Random|RandomFloat` is pure — latch it into a variable (`AtkRoll`) before branching on it. `TargetDummy` is Actor-typed: dummy getters need a BP_KitDummy-typed variable (`DbgDummy`).
- Timed checks fire one frame late if written `now >= due`; the attack hit uses the nearest tick `(>= (+ now (* 0.5 DeltaSeconds)) due)` → measured 0.300 / 0.200 s at 60 fps.
- Captures at a known moment: the self-test freezes itself (`SetGlobalTimeDilation 0.001`, released on `GetRealTimeSeconds` 30 s later) and logs `CAP1 hold begin`; poll `GetLogEntries`, then `CaptureEditorImage`.
  `CaptureViewport` during PIE renders the EDITOR world from the given transform (no pawn, no PIE actors) — useless for gameplay. If a floating editor window covers the viewport, start PIE with
  `playMode: PlayMode_InEditorFloating` (the play window opens on top) and zoom the game camera from the script (`SetZoomTarget 650`).
- `SkeletalMeshTools.import_file` pops a floating "Message Log" window (FBX Import: texture name clash) that stays over the viewport and that MCP cannot close — yolowen closes it.
- AssetTools parameter names: `exists(path)`, `duplicate(path, new_path)`, `move(path, new_path)`, `delete(path)` (also deletes an empty folder), `is_dirty(asset_path)`, `save_assets(asset_paths)`,
  `read_file(file_path)` / `write_file(file_path, content)` (extensions .txt .json .md .csv .html .py only). `GetLogEntries(category, pattern, maxEntries)`: an unknown category raises and aborts an
  `execute_tool_script` (not catchable); `category ""` searches every category. A tool called with a wrong argument name answers with its full input schema (cheaper than `describe_toolset`).
- `delete_node` speed varies 20× (0.29 s/node on the compiled EventGraph, 0.015 s/node in a function graph or while the BP is in a failed-compile state); budget 10 min for an EventGraph clear.
- SELF-TEST 2 (attack cycle): CDO `DebugScript` = 2 → PIE ≈ 125 s real (63 s game + two 30 s capture freezes) → `DBG` lines (`ATK start / hit / clip played out`, steps A0…H1, `S2 script done`) → back to 0,
  compile, save. It pokes debug-only state (`bDbgNoFly`, `DbgRoll`, `AtkAlt`, `AtkSpeedMul`, `FlightReq`, `ZoomTarget`); parsed reference run: `review/ue_attack_chain_selftest_log.txt`. `DebugScript` = 1 is the Dec-08 test.
- `find_nodes(entry_points_only=true)` logs one `LogBlueprint: Warning: No then pin found on node …` per pure node (≈900 lines for a test function graph): tool noise, not a compile warning.
