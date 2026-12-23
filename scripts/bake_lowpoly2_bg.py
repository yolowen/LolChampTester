"""Background bake for the GAME model, pass 2 (run: blender -b kit_champion_lowpoly.blend --python scripts/bake_lowpoly2_bg.py -- col nrm ...).
From the EXPORT high (EXP_*) onto GAME_Kit's atlas UVs, per part group (own cage extrusion / ray distance):
  col  DIFFUSE colour        nrm  world normal of the high     tip  card root->tip mask (EMIT)
  cav  short-range AO evaluated on the high (feather crevices = cavity)
  flow card root->tip direction in GAME_Kit TANGENT space (NORMAL bake; card shading normal = normalize(N + 0.6*dir))
  ao   low-poly self AO      part  face part id (EMIT on the low itself)
Writes lowpoly/bake_<pass>.npy (2048x2048x4 float, linear). Does NOT save the .blend."""
import bpy, bmesh, os, sys, time, numpy as np
ROOT = r"C:\Champ Tester"; OUT = os.path.join(ROOT, "lowpoly"); RES = 2048
PASSES = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["col", "nrm", "tip", "cav", "flow", "ao", "part"]
BODY = ["EXP_Body", "EXP_BodyCards"]
GROUPS = [  # (parts, sources, extrusion, max ray)
    ([0], BODY + ["EXP_TailTuft", "EXP_TailTuftCards"], 0.30, 0.60),
    ([7], ["EXP_TailTuft", "EXP_TailTuftCards"] + BODY, 0.30, 0.60),
    ([8], BODY, 0.18, 0.40),
    ([1], ["EXP_Head", "EXP_HeadCards", "EXP_Lids"], 0.10, 0.25),
    ([2], ["EXP_Eyes", "EXP_Lids"], 0.03, 0.08),
    ([4], ["EXP_Beak"], 0.04, 0.10),
    ([5], ["EXP_Antennae"], 0.03, 0.08)]
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; vl = bpy.context.view_layer
for lc in vl.layer_collection.children:
    if lc.name in ("EXPORT", "GAME"): lc.exclude = False; lc.hide_viewport = False
for n in ("EXPORT", "GAME"): bpy.data.collections[n].hide_render = False; bpy.data.collections[n].hide_viewport = False
src = bpy.data.objects["GAME_Kit"]; me0 = src.data
for m in list(src.modifiers): src.modifiers.remove(m)          # bake at rest, no armature eval
pa = np.zeros(len(me0.polygons), np.int32); me0.attributes["part"].data.foreach_get("value", pa)
img = bpy.data.images.new("_bake", RES, RES, alpha=True, float_buffer=True)
mat = bpy.data.materials["M_Game_Body"]; nt = mat.node_tree
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = img; nt.nodes.active = tn

def part_obj(parts):
    bm = bmesh.new(); bm.from_mesh(me0)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if pa[f.index] not in parts], context="FACES")
    me = bpy.data.meshes.new("_bk"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("_bk", me); bpy.data.collections["GAME"].objects.link(o); o.matrix_world = src.matrix_world
    me.materials.clear(); me.materials.append(mat); return o

def kit_mats():
    return [m for m in bpy.data.materials if m.use_nodes and m.name.startswith("M_Kit_") and m.node_tree.nodes.get("Principled BSDF")]

def emit_tip():
    for m in kit_mats():
        b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Strength"].default_value = 1.0; b.inputs["Emission Color"].default_value = (0, 0, 0, 1)
        if m.name == "M_Kit_Card":
            vc = [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeVertexColor"][0]
            m.node_tree.links.new(vc.outputs["Alpha"], b.inputs["Emission Color"])

def flow_setup():
    """fdir attr on realized card meshes (21-vert blocks, root = first 3, tip = last 3) + card shading normal."""
    for n in ("EXP_BodyCards", "EXP_HeadCards", "EXP_TailTuftCards"):
        me = bpy.data.objects[n].data; P = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 21, 3)
        d = P[:, 18:21].mean(1) - P[:, 0:3].mean(1); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        a = me.attributes.get("fdir") or me.attributes.new("fdir", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.repeat(d, 21, 0).ravel())
    m = bpy.data.materials["M_Kit_Card"]; t = m.node_tree; b = t.nodes["Principled BSDF"]
    at = t.nodes.new("ShaderNodeAttribute"); at.attribute_name = "fdir"; geo = t.nodes.new("ShaderNodeNewGeometry")
    s = t.nodes.new("ShaderNodeVectorMath"); s.operation = "SCALE"; s.inputs[3].default_value = 0.6
    ad = t.nodes.new("ShaderNodeVectorMath"); ad.operation = "ADD"; nz = t.nodes.new("ShaderNodeVectorMath"); nz.operation = "NORMALIZE"
    t.links.new(at.outputs["Vector"], s.inputs[0]); t.links.new(geo.outputs["Normal"], ad.inputs[0]); t.links.new(s.outputs[0], ad.inputs[1])
    t.links.new(ad.outputs[0], nz.inputs[0]); t.links.new(nz.outputs[0], b.inputs["Normal"])

def part_emit():
    t = nt; b = t.nodes["Principled BSDF"]; at = t.nodes.new("ShaderNodeAttribute"); at.attribute_name = "part"; at.attribute_type = "GEOMETRY"
    mt = t.nodes.new("ShaderNodeMath"); mt.operation = "DIVIDE"; mt.inputs[1].default_value = 10.0
    t.links.new(at.outputs["Fac"], mt.inputs[0]); t.links.new(mt.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0

def sel_bake(o, sources):
    for x in vl.objects: x.select_set(False)
    for n in sources:
        s = bpy.data.objects[n]; s.hide_set(False); s.hide_render = False; s.select_set(True)
    o.select_set(True); vl.objects.active = o

def solo_low():
    for o in sc.objects:
        if o.type in ("MESH", "CURVES") and o.name != "GAME_Kit": o.hide_render = True
    for x in vl.objects: x.select_set(False)
    src.hide_render = False; src.select_set(True); vl.objects.active = src

log = {}
for ps in PASSES:
    t0 = time.time(); px = np.zeros(RES * RES * 4, np.float32); img.pixels.foreach_set(px)
    if ps == "ao":
        solo_low(); sc.cycles.samples = 48; sc.world.light_settings.distance = 0.6
        bpy.ops.object.bake(type="AO", margin=12, margin_type="EXTEND", use_clear=False, target="IMAGE_TEXTURES")
    elif ps == "part":
        part_emit(); solo_low(); sc.cycles.samples = 1
        bpy.ops.object.bake(type="EMIT", margin=2, margin_type="EXTEND", use_clear=False, target="IMAGE_TEXTURES")
    else:
        if ps == "tip": emit_tip()
        if ps == "flow": flow_setup()
        if ps == "cav": sc.world.light_settings.distance = 0.05
        sc.cycles.samples = {"col": 4, "cav": 16}.get(ps, 1)
        for parts, sources, ext, mrd in GROUPS:
            o = part_obj(parts); sel_bake(o, sources)
            kw = dict(type={"col": "DIFFUSE", "nrm": "NORMAL", "tip": "EMIT", "cav": "AO", "flow": "NORMAL"}[ps], use_selected_to_active=True,
                      cage_extrusion=ext, max_ray_distance=mrd, margin=3, margin_type="EXTEND", use_clear=False, target="IMAGE_TEXTURES")
            if ps == "col": kw["pass_filter"] = {"COLOR"}
            if ps == "nrm": kw["normal_space"] = "OBJECT"
            if ps == "flow": kw["normal_space"] = "TANGENT"
            bpy.ops.object.bake(**kw); bpy.data.objects.remove(o)
    img.pixels.foreach_get(px); np.save(os.path.join(OUT, f"bake_{ps}.npy"), px.reshape(RES, RES, 4))
    log[ps] = round(time.time() - t0, 1); print("BAKED", ps, log[ps], flush=True)
print("BAKE_DONE", log, flush=True)
