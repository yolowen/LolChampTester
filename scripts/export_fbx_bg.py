"""export_fbx_bg.py — write export/kit_champion.fbx from the EXPORT collection, then re-import it into a scratch scene
and check it. Runs in a BACKGROUND Blender on the saved file (never saves the .blend):

  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b "C:\\Champ Tester\\kit_champion.blend" ^
      --python "C:\\Champ Tester\\scripts\\export_fbx_bg.py" -- <check_json_path>

Units: everything (mesh data, bones, location keys) is scaled x100 IN MEMORY and the scene unit scale set to 0.01, so the
FBX is written in centimetres with UnitScaleFactor = 1 and no scale on any node -> UE imports 1:1 (no 100x root scale).
Axes: Blender defaults (-Z forward, Y up) -> UE shows Blender +X as +X, Blender +Y as UE -Y, Z up.
The armature object is named 'Armature' (UE drops that node); the skeleton root is the clean 'root' bone at the origin.
"""
import bpy, sys, os, json, time
from mathutils import Matrix

ROOT = r"C:\Champ Tester"
OUT = os.path.join(ROOT, "export", "kit_champion.fbx")
CLIPS = ["pose_wings_spread", "pose_wings_folded", "test_wing_fold"]
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CHECK = argv[0] if argv else None
rep = {}

sc = bpy.context.scene; vl = bpy.context.view_layer
col = bpy.data.collections["EXPORT"]; col.hide_render = False; col.hide_viewport = False
lc = vl.layer_collection.children["EXPORT"]; lc.exclude = False; lc.hide_viewport = False
arm = bpy.data.objects["Armature"]
meshes = [o for o in col.objects if o.type == "MESH"]
S = Matrix.Scale(100.0, 4)
for o in meshes:
    assert o.matrix_world == Matrix() and o.parent == arm
    o.data.transform(S)
for o in vl.objects: o.select_set(False)
arm.hide_set(False); arm.select_set(True); vl.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")          # Armature has no .transform(): scale edit bones (roll unchanged)
_orig = {eb.name: (eb.head.copy(), eb.tail.copy(), eb.roll) for eb in arm.data.edit_bones}   # connected bones: scale from originals
for eb in arm.data.edit_bones:
    h, t, r = _orig[eb.name]; eb.head = h * 100.0; eb.tail = t * 100.0; eb.roll = r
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
for tr in arm.animation_data.nla_tracks: tr.mute = False
arm.animation_data.action = None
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
    colors_type="SRGB", prioritize_active_color=True, use_custom_props=False,
    add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X",
    use_armature_deform_only=False, armature_nodetype="NULL",
    bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
    bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0,
    path_mode="RELATIVE", embed_textures=False)
rep["export_s"] = round(time.time() - t0, 1); rep["fbx_bytes"] = os.path.getsize(OUT)

# ---- re-import into a scratch scene, check, delete the scene ----
# (a scene created with scenes.new() has no window in background mode: the FBX importer then can't rebuild the pose
#  -> KeyError on pose bones. So the scratch scene is an empty factory file loaded in this throw-away process.)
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
    a = arms[0]; rep["armature"] = {"name": a.name, "bones": len(a.data.bones), "roots": [b.name for b in a.data.bones if not b.parent],
                                    "scale": [round(x, 4) for x in a.matrix_world.to_scale()]}
mx_inf, ms = 0, {}
for o in new:
    if o.type != "MESH": continue
    me = o.data; infl = [len(v.groups) for v in me.vertices]; m = max(infl) if infl else 0; mx_inf = max(mx_inf, m)
    zero = sum(1 for i in infl if i == 0)
    bb = [o.matrix_world @ v.co for v in (me.vertices[0],)] if len(me.vertices) else []
    ms[o.name] = {"verts": len(me.vertices), "polys": len(me.polygons), "vgroups": len(o.vertex_groups), "max_infl": m, "unweighted": zero,
                  "colors": [c.name for c in me.color_attributes], "uvs": [u.name for u in me.uv_layers],
                  "mats": [x.name for x in me.materials if x], "armature_mod": any(md.type == "ARMATURE" and md.object for md in o.modifiers)}
rep["meshes"] = ms; rep["max_influences"] = mx_inf
import numpy as np
pts = []
for o in new:
    if o.type != "MESH": continue
    c = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3)
    mw = np.array(o.matrix_world); pts.append(c @ mw[:3, :3].T + mw[:3, 3])
P = np.concatenate(pts); rep["reimport_bbox_m"] = [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]
rep["mesh_object_scale"] = {o.name: [round(x, 4) for x in o.matrix_world.to_scale()] for o in new if o.type == "MESH"}
acts = [bpy.data.actions[n] for n in set(bpy.data.actions.keys()) - before_act]
rep["actions"] = {x.name: [list(x.frame_range), sum(len(cb.fcurves) for l in x.layers for s in l.strips for cb in s.channelbags)] for x in acts}
rep["action_count"] = len(acts)
for o in new: bpy.data.objects.remove(o)
for x in acts: bpy.data.actions.remove(x)
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)   # drop the scratch scene; nothing is saved
rep["scratch_scene_deleted"] = "FBX_CHECK" not in bpy.data.scenes
if CHECK:
    with open(CHECK, "w", encoding="utf-8") as f: json.dump(rep, f, indent=1)
print("FBXCHECK", json.dumps(rep)[:4000])
