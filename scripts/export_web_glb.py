"""export_web_glb.py - write web/public/champions/kit/kit.glb from the GAME collection of kit_champion_lowpoly.blend.

Runs in a BACKGROUND Blender on the saved file and never saves the .blend:
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b "C:\\Champ Tester\\kit_champion_lowpoly.blend" ^
      --python "C:\\Champ Tester\\scripts\\export_web_glb.py"

Same in-memory preparation as export_game_fbx_bg.py (wing plates baked, joined and skinned to their parent bones; one NLA
strip per clip with extrapolation NOTHING; rig proven at rest), but glTF is in METRES, so nothing is scaled.
Quick export of the model alone, for pictures with scripts/game_shots.mjs (seconds instead of minutes, any .blend, never touches the game):
  blender -b <file>.blend --python scripts/export_web_glb.py -- --model-only --out <file>.glb
With a few new clips for a preview: add --clips recall,idle (game_shots.mjs --glb then plays these and takes the rest from the game).
Full export to another place, to check it before it goes into the game: -- --out <file>.glb
Axes: glTF is Y up; Kit faces -Y in Blender = +Z in glTF / three.js.
Materials are rebuilt as plain Principled BSDF because glTF cannot store the wing's translucent mix or the card's math node.
"""
import bpy, os, sys, json, struct
from mathutils import Matrix

ROOT = r"C:\Champ Tester"
OUT = os.path.join(ROOT, "web", "public", "champions", "kit", "kit.glb")
CHECK = os.path.join(ROOT, "export", "web_glb_check.json")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; QUICK = "--model-only" in ARGS
if "--out" in ARGS: OUT = os.path.abspath(ARGS[ARGS.index("--out") + 1]); CHECK = OUT[:-4] + ".json"
if QUICK: assert "--out" in ARGS and "public" not in OUT, "a quick export has no clips: keep it out of the game"
CLIPS = ["idle", "idle2", "walk", "fly", "fly_move", "takeoff", "land", "halt", "recall", "spawn", "tailflip", "climb", "dive", "slam", "brace", "dash", "dash_end", "pounce", "pounce_air", "mantle", "mantle_air", "fan", "fan_air", "updraft", "updraft_air", "defeat", "defeat_air",
         "cast", "cast_air", "hit", "attack", "attack1", "attack2", "attack3", "attack_air1", "attack_air2", "stance",
         "pose_wings_spread", "pose_wings_folded", "test_wing_fold"]
if QUICK: CLIPS = ARGS[ARGS.index("--clips") + 1].split(",") if "--clips" in ARGS else ["pose_wings_spread"]
WINGS = ["GAME_wingF_L", "GAME_wingH_L", "GAME_wingF_R", "GAME_wingH_R"]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sc = bpy.context.scene; vl = bpy.context.view_layer

arm = bpy.data.objects["KitChampionRig"]; arm.animation_data_clear()
for o in vl.objects: o.select_set(False)
arm.hide_set(False); arm.data.pose_position = "POSE"
for pb in arm.pose.bones: pb.matrix_basis = Matrix()
vl.update()

plates = []
for n in WINGS:
    o = bpy.data.objects[n]; bone = o.parent_bone; assert o.parent == arm and o.parent_type == "BONE"
    arm.data.bones[bone].use_deform = True
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data.transform(mw); o.data.update()
    o.vertex_groups.clear(); vg = o.vertex_groups.new(name=bone); vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
    o.hide_set(False); plates.append(o)
for o in plates: o.select_set(True)
vl.objects.active = plates[0]; bpy.ops.object.join()
wings = plates[0]; wings.name = wings.data.name = "GAME_Wings"
wings.parent = arm; wings.matrix_parent_inverse = Matrix(); wings.matrix_world = Matrix()
wings.modifiers.new("Armature", "ARMATURE").object = arm
meshes = [bpy.data.objects["GAME_Kit"], wings] + [o for o in bpy.data.collections["GAME"].objects if o.type == "MESH" and o not in (bpy.data.objects["GAME_Kit"], wings)]
src_tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)

def plain(mat, image, rough, alpha=False):
    t = mat.node_tree; t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial"); b = t.nodes.new("ShaderNodeBsdfPrincipled"); im = t.nodes.new("ShaderNodeTexImage")
    im.image = bpy.data.images[image]; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = 0.0
    t.links.new(im.outputs["Color"], b.inputs["Base Color"]); t.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    if alpha: t.links.new(im.outputs["Alpha"], b.inputs["Alpha"])
    mat.use_backface_culling = False
plain(bpy.data.materials["M_Game_Body"], "T_Kit_Game_Albedo", 0.85)
plain(bpy.data.materials["M_Game_Wing"], "T_Kit_WingTexB", 0.6)
if "M_Game_Cards" in bpy.data.materials: plain(bpy.data.materials["M_Game_Cards"], "T_Kit_Game_Cards", 0.7, alpha=True)

ad = arm.animation_data_create(); f = 1; want = {}
for an in CLIPS:
    a = bpy.data.actions[an]; tr = ad.nla_tracks.new(); tr.name = an
    s = tr.strips.new(an, int(f), a)
    if s.action_slot is None and len(a.slots): s.action_slot = a.slots[0]
    s.extrapolation = "NOTHING"; f = s.frame_end + 10
    want[an] = round((s.frame_end - s.frame_start) / 30.0, 4)
ad.action = None
sc.render.fps = 30; sc.render.fps_base = 1.0
sc.frame_set(-20); vl.update()
dev = max(abs(x) for pb in arm.pose.bones for row in (pb.matrix_basis - Matrix()) for x in row)
assert dev < 1e-5, ("rig not at rest at export frame", dev)

for o in vl.objects: o.select_set(False)
for o in [arm] + meshes: o.hide_set(False); o.select_set(True)
vl.objects.active = arm
bpy.ops.export_scene.gltf(
    filepath=OUT, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
    export_image_format="WEBP", export_image_quality=88, export_skins=True, export_influence_nb=4, export_all_influences=False,
    export_rest_position_armature=True, export_def_bones=False, export_morph=False,
    export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_frame_step=1,
    export_anim_slide_to_zero=True, export_optimize_animation_size=True, export_optimize_animation_keep_anim_armature=True)

# ---- read the file back and check it ----
with open(OUT, "rb") as fh:
    fh.read(12); n, _ = struct.unpack("<I4s", fh.read(8)); g = json.loads(fh.read(n))
acc = g["accessors"]
got = {a["name"]: round(max(acc[s["input"]]["max"][0] for s in a["samplers"]), 4) for a in g["animations"]}
tris = sum(acc[p["indices"]]["count"] // 3 for m in g["meshes"] for p in m["primitives"])
rep = {"bytes": os.path.getsize(OUT), "tris": tris, "source_tris": src_tris, "joints": len(g["skins"][0]["joints"]), "clips": got,
       "missing": [c for c in CLIPS if c not in got],
       "length_mismatch": {c: [want[c], got[c]] for c in CLIPS if c in got and abs(want[c] - got[c]) > 0.002},
       "materials": [{k: m.get(k) for k in ("name", "alphaMode", "alphaCutoff", "doubleSided")} for m in g["materials"]],
       "images": [[i.get("name"), i.get("mimeType"), g["bufferViews"][i["bufferView"]]["byteLength"]] for i in g["images"]]}
with open(CHECK, "w", encoding="utf-8") as fh: json.dump(rep, fh, indent=1)
print("GLBCHECK", json.dumps(rep, indent=1))
assert not rep["missing"] and not rep["length_mismatch"] and tris == src_tris, "GLB check failed"
