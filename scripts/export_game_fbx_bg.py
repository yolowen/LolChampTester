"""export_game_fbx_bg.py — write export/game/kit_champion_game.fbx (+ textures + check.json) from the GAME collection of
kit_champion_lowpoly.blend, then re-import it into a scratch scene and check it. Runs in a BACKGROUND Blender on the
saved file (never saves the .blend):

  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b "C:\\Champ Tester\\kit_champion_lowpoly.blend" ^
      --python "C:\\Champ Tester\\scripts\\export_game_fbx_bg.py"

In memory only: the KitChampionRig OBJECT is renamed 'root' and its armature DATA 'root_arm' (UE 5.8's Interchange importer
KEEPS the armature null node as the skeleton's root bone, so the node itself IS the 'root' bone; a separate root bone would
give 34 bones, and a data block with the same name as the object produced a '_001' suffix). No extra bone is added, so
Blender's re-import shows 32 bones with root 'hips' while UE shows 33 with root 'root'; the 4 bone-parented wing plates are baked to world space, joined into GAME_Wings and skinned 100% to their
former parent bones (wingF_L/H_L/F_R/H_R made deform); the 3 clips are pushed as unmuted NLA strips (slotted actions).
Units: everything (mesh data, bones, location keys) is scaled x100 IN MEMORY and the scene unit scale set to 0.01, so the
FBX is written in centimetres with UnitScaleFactor = 1 and no scale on any node -> UE imports 1:1.
Axes: Blender defaults (-Z forward, Y up) -> UE shows Blender +X as +X, Blender +Y as UE -Y, Z up.
Textures are written from the IMAGE DATA (packed pixels), not from whatever PNG happens to be on disk.
"""
import bpy, os, json, time
import numpy as np
from mathutils import Matrix

ROOT = r"C:\Champ Tester"
OUTDIR = os.path.join(ROOT, "export", "game"); TEXDIR = os.path.join(OUTDIR, "textures")
OUT = os.path.join(OUTDIR, "kit_champion_game.fbx"); CHECK = os.path.join(OUTDIR, "check.json")
CLIPS = ["pose_wings_spread", "pose_wings_folded", "test_wing_fold", "idle", "idle2", "walk", "fly", "takeoff", "land", "attack", "recall", "spawn", "tailflip", "climb", "dive", "slam", "brace", "dash", "cast", "cast_air", "hit",
         "attack1", "attack2", "attack3", "attack_air1", "attack_air2"]   # chained basic attacks (anim pass 5); old `attack` kept
WINGS = ["GAME_wingF_L", "GAME_wingH_L", "GAME_wingF_R", "GAME_wingH_R"]
TEX = {"T_Kit_Game_Albedo": "T_Kit_Game_Albedo.png", "T_Kit_WingTexB": "T_Kit_WingTexB.png", "T_Kit_Game_Cards": "T_Kit_Game_Cards.png"}
os.makedirs(TEXDIR, exist_ok=True)
rep = {"source": bpy.data.filepath}
sc = bpy.context.scene; vl = bpy.context.view_layer
assert "GAME_Kit_premantle" not in bpy.data.meshes, "delete GAME_Kit_premantle in the GUI first"

# ---- textures from image data ----
tex = {}
for iname, fname in TEX.items():
    img = bpy.data.images[iname]; p = os.path.join(TEXDIR, fname)
    w, h = img.size; px = np.zeros(w * h * 4, np.float32); img.pixels.foreach_get(px)
    cp = bpy.data.images.new(iname + "_out", w, h, alpha=True); cp.colorspace_settings.name = img.colorspace_settings.name
    cp.pixels.foreach_set(px); cp.filepath_raw = p; cp.file_format = "PNG"; cp.save()
    chk = bpy.data.images.load(p); c2 = np.zeros(w * h * 4, np.float32); chk.pixels.foreach_get(c2)
    tex[fname] = {"size": [w, h], "bytes": os.path.getsize(p), "max_abs_diff": float(np.abs(c2 - px).max()),
                  "alpha_min": float(px[3::4].min()), "colorspace": img.colorspace_settings.name}
    bpy.data.images.remove(chk); bpy.data.images.remove(cp)
rep["textures"] = tex

# ---- rig: rename, root bone, deform flags ----
arm = bpy.data.objects["KitChampionRig"]; arm.name = "root"; arm.data.name = "root_arm"; arm.animation_data_clear()
assert arm.matrix_world == Matrix(), arm.matrix_world
for o in vl.objects: o.select_set(False)
arm.hide_set(False); arm.select_set(True); vl.objects.active = arm
arm.data.pose_position = "POSE"
rep["armature_node"] = {"object": arm.name, "data": arm.data.name, "bones": len(arm.data.bones)}
for pb in arm.pose.bones: pb.matrix_basis = Matrix()
vl.update()

# ---- wings: bake world matrix, skin to former parent bone, join ----
plates = []
for n in WINGS:
    o = bpy.data.objects[n]; bone = o.parent_bone; assert o.parent == arm and o.parent_type == "BONE"
    arm.data.bones[bone].use_deform = True
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data.transform(mw)
    o.data.update()
    o.vertex_groups.clear(); vg = o.vertex_groups.new(name=bone); vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    plates.append(o)
for o in vl.objects: o.select_set(False)
for o in plates: o.select_set(True)
vl.objects.active = plates[0]; bpy.ops.object.join()
wings = plates[0]; wings.name = "GAME_Wings"; wings.data.name = "GAME_Wings"
wings.parent = arm; wings.matrix_parent_inverse = Matrix(); wings.matrix_world = Matrix()
md = wings.modifiers.new("Armature", "ARMATURE"); md.object = arm
assert [m.name for m in wings.data.materials] == ["M_Game_Wing"], [m.name for m in wings.data.materials]

meshes = [bpy.data.objects["GAME_Kit"], wings, bpy.data.objects["GAME_Cards"]]
for o in meshes:
    assert o.parent == arm and o.matrix_world == Matrix(), (o.name, o.matrix_world)
    assert any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers), o.name
    co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", co)
    assert not np.isnan(co).any(), o.name
rep["source_tris"] = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes}
rep["source_tris_total"] = sum(rep["source_tris"].values())

# ---- NLA strips for the 3 clips (slotted actions) ----
ad = arm.animation_data_create(); f = 1; strips = []
for an in CLIPS:
    a = bpy.data.actions[an]; tr = ad.nla_tracks.new(); tr.name = an; tr.mute = False
    s = tr.strips.new(an, int(f), a)
    if hasattr(s, "action_slot") and s.action_slot is None and len(a.slots): s.action_slot = a.slots[0]
    s.extrapolation = "NOTHING"   # NLA default HOLD leaks the top track's first frame into every other frame -> bad bind pose
    strips.append((an, s.frame_start, s.frame_end, str(getattr(s, "action_slot", None))))
    f = s.frame_end + 10
ad.action = None
rep["nla"] = strips
# the FBX bind pose is the pose at the CURRENT frame: park it before any strip and prove the rig is at rest
sc.frame_set(-20); vl.update()
_dev = max(max(abs(x) for x in (pb.matrix_basis - Matrix()).to_translation()) + max(abs(x) for row in (pb.matrix_basis.to_3x3() - Matrix().to_3x3()) for x in row)
           for pb in arm.pose.bones)
assert _dev < 1e-5, ("rig not at rest at export frame (NLA leak?)", _dev)
rep["bind_pose_dev"] = _dev

# ---- x100 -> cm ----
S = Matrix.Scale(100.0, 4)
for o in meshes: o.data.transform(S)
for o in vl.objects: o.select_set(False)
arm.select_set(True); vl.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
# connected children move with their parent's tail: scale from STORED originals (TECH_RULES "double-moves joints"),
# otherwise every connected bone's head ends up x100 twice (x10000) and any clip that rotates it explodes in UE.
_orig = {b.name: (b.head.copy(), b.tail.copy(), b.roll) for b in arm.data.edit_bones}
for b in arm.data.edit_bones:
    h, t, r = _orig[b.name]; b.head = h * 100.0; b.tail = t * 100.0; b.roll = r
for b in arm.data.edit_bones:
    h, t, r = _orig[b.name]
    assert (b.head - h * 100.0).length < 1e-3 and (b.tail - t * 100.0).length < 1e-3, ("bone scale drift", b.name, b.head, h * 100.0)
bpy.ops.object.mode_set(mode="OBJECT")
for an in CLIPS:
    a = bpy.data.actions[an]
    for layer in a.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if fc.data_path.endswith(".location"):
                        for k in fc.keyframe_points:
                            k.co.y *= 100.0; k.handle_left.y *= 100.0; k.handle_right.y *= 100.0
sc.unit_settings.scale_length = 0.01
for pb in arm.pose.bones: pb.matrix_basis = Matrix()
sc.render.fps = 30; sc.render.fps_base = 1.0

for o in vl.objects: o.select_set(False)
for o in [arm] + meshes: o.hide_set(False); o.select_set(True)
vl.objects.active = arm
t0 = time.time()
bpy.ops.export_scene.fbx(
    filepath=OUT, use_selection=True, object_types={"ARMATURE", "MESH"},
    apply_unit_scale=True, global_scale=1.0, apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z", axis_up="Y", use_space_transform=True, bake_space_transform=False,
    use_mesh_modifiers=False, mesh_smooth_type="FACE", use_triangles=False, use_tspace=False,
    colors_type="NONE", use_custom_props=False,
    add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
    use_armature_deform_only=False, armature_nodetype="NULL",
    bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
    bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
    path_mode="RELATIVE", embed_textures=False)
rep["export_s"] = round(time.time() - t0, 1); rep["fbx_bytes"] = os.path.getsize(OUT)

# ---- re-import into a scratch scene, check, discard ----
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
scr = bpy.context.scene; scr.name = "FBX_CHECK"; scr.unit_settings.scale_length = 1.0
before = set(bpy.data.objects.keys()); before_act = set(bpy.data.actions.keys())
t0 = time.time()
bpy.ops.import_scene.fbx(filepath=OUT, use_anim=True, use_custom_props=False)
rep["import_s"] = round(time.time() - t0, 1)
new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
arms = [o for o in new if o.type == "ARMATURE"]
rep["imported_objects"] = sorted(o.name for o in new)
if arms:
    a = arms[0]
    rep["armature"] = {"name": a.name, "bones": len(a.data.bones), "roots": [b.name for b in a.data.bones if not b.parent],
                       "scale": [round(x, 4) for x in a.matrix_world.to_scale()],
                       "bone_names": [b.name for b in a.data.bones]}
mx_inf, ms, tot = 0, {}, 0
for o in new:
    if o.type != "MESH": continue
    me = o.data; infl = [len(v.groups) for v in me.vertices]; m = max(infl) if infl else 0; mx_inf = max(mx_inf, m)
    tris = sum(len(p.vertices) - 2 for p in me.polygons); tot += tris
    ms[o.name] = {"verts": len(me.vertices), "polys": len(me.polygons), "tris": tris, "vgroups": len(o.vertex_groups), "max_infl": m,
                  "unweighted": sum(1 for i in infl if i == 0), "uvs": [u.name for u in me.uv_layers],
                  "mats": [x.name for x in me.materials if x], "armature_mod": any(md.type == "ARMATURE" and md.object for md in o.modifiers),
                  "scale": [round(x, 4) for x in o.matrix_world.to_scale()]}
rep["meshes"] = ms; rep["max_influences"] = mx_inf; rep["reimport_tris_total"] = tot
pts = []
for o in new:
    if o.type != "MESH": continue
    c = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3)
    mw = np.array(o.matrix_world); pts.append(c @ mw[:3, :3].T + mw[:3, 3])
P = np.concatenate(pts); rep["reimport_bbox_m"] = [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]
acts = [bpy.data.actions[n] for n in set(bpy.data.actions.keys()) - before_act]
rep["actions"] = {x.name: [list(x.frame_range), sum(len(cb.fcurves) for l in x.layers for s in l.strips for cb in s.channelbags)] for x in acts}
rep["action_count"] = len(acts)
for o in new: bpy.data.objects.remove(o)
for x in acts: bpy.data.actions.remove(x)
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)   # nothing is saved
with open(CHECK, "w", encoding="utf-8") as fh: json.dump(rep, fh, indent=1)
print("FBXCHECK", json.dumps(rep)[:6000])
