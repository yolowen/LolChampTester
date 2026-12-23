"""Background bake for the GAME model (run: blender -b kit_champion_lowpoly.blend --python scripts/bake_lowpoly_bg.py).
Bakes, per part group (own cage extrusion / ray distance), from the EXPORT high (EXP_*) onto GAME_Kit's atlas UVs:
  col (DIFFUSE colour), nrm (world normal of the high), tip (card root->tip mask, EMIT); plus low-poly AO.
Writes lowpoly/bake_<pass>.npy (2048x2048x4 float, linear). Does NOT save the .blend."""
import bpy, bmesh, os, sys, time, numpy as np
ROOT = r"C:\Champ Tester"; OUT = os.path.join(ROOT, "lowpoly"); RES = 2048
PASSES = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["col", "nrm", "tip", "ao"]
GROUPS = [  # (parts, sources, extrusion, max ray)
    ([0, 7], ["EXP_Body", "EXP_BodyCards", "EXP_TailTuft", "EXP_TailTuftCards"], 0.30, 0.60),
    ([1], ["EXP_Head", "EXP_HeadCards"], 0.08, 0.20),
    ([2, 3, 4], ["EXP_Eyes", "EXP_Lids", "EXP_Beak"], 0.03, 0.08),
    ([5], ["EXP_Antennae"], 0.03, 0.08),
    ([6], ["EXP_Talons"], 0.02, 0.05)]
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"
vl = bpy.context.view_layer
for lc in vl.layer_collection.children:
    if lc.name in ("EXPORT", "GAME"): lc.exclude = False; lc.hide_viewport = False
for n in ("EXPORT", "GAME"): bpy.data.collections[n].hide_render = False; bpy.data.collections[n].hide_viewport = False
src = bpy.data.objects["GAME_Kit"]; me0 = src.data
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
def emit_tip(on):
    """M_Kit_Card emits vertex-colour alpha (root->tip); every other source emits black."""
    for m in bpy.data.materials:
        if not m.use_nodes or not m.name.startswith("M_Kit_"): continue
        b = m.node_tree.nodes.get("Principled BSDF")
        if not b: continue
        if on:
            b.inputs["Emission Strength"].default_value = 1.0; b.inputs["Emission Color"].default_value = (0, 0, 0, 1)
            if m.name == "M_Kit_Card":
                vc = [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeVertexColor"][0]
                m.node_tree.links.new(vc.outputs["Alpha"], b.inputs["Emission Color"])
def sel_bake(o, sources):
    for x in vl.objects: x.select_set(False)
    for n in sources:
        s = bpy.data.objects[n]; s.hide_set(False); s.hide_render = False; s.select_set(True)
    o.select_set(True); vl.objects.active = o
log = {}
for ps in PASSES:
    t0 = time.time(); px = np.zeros(RES * RES * 4, np.float32); img.pixels.foreach_set(px)
    if ps == "tip": emit_tip(True)
    if ps == "ao":
        for o in sc.objects:
            if o.type in ("MESH", "CURVES") and o.name not in ("GAME_Kit",): o.hide_render = True
        sc.cycles.samples = 48; sc.world.light_settings.distance = 0.6
        for x in vl.objects: x.select_set(False)
        src.hide_render = False; src.select_set(True); vl.objects.active = src
        bpy.ops.object.bake(type="AO", margin=12, margin_type="EXTEND", use_clear=False, target="IMAGE_TEXTURES")
    else:
        sc.cycles.samples = 4 if ps == "col" else 1
        for parts, sources, ext, mrd in GROUPS:
            o = part_obj(parts); sel_bake(o, sources)
            kw = dict(type={"col": "DIFFUSE", "nrm": "NORMAL", "tip": "EMIT"}[ps], use_selected_to_active=True, cage_extrusion=ext,
                      max_ray_distance=mrd, margin=3, margin_type="EXTEND", use_clear=False, target="IMAGE_TEXTURES")
            if ps == "col": kw["pass_filter"] = {"COLOR"}
            if ps == "nrm": kw["normal_space"] = "OBJECT"   # GAME_Kit has identity matrix -> object = world
            bpy.ops.object.bake(**kw)
            bpy.data.objects.remove(o)
    img.pixels.foreach_get(px); np.save(os.path.join(OUT, f"bake_{ps}.npy"), px.reshape(RES, RES, 4))
    log[ps] = round(time.time() - t0, 1); print("BAKED", ps, log[ps], flush=True)
print("BAKE_DONE", log, flush=True)
