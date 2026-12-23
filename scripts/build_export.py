"""build_export.py — (re)build the UE5 EXPORT collection from the procedural Kit source. NON-DESTRUCTIVE:
the source objects (scatters, particle hair, TailPlume curves) are only read; every source toggle is restored.

Use inside Blender (GUI, via MCP) one step per call (bridge timeout), after loading kit_lib:
    exec(open(r"C:\\Champ Tester\\scripts\\build_export.py").read())
    bx.step_rig(); bx.step_textures(); bx.step_materials(); bx.step_body(); bx.step_body_cards()
    bx.step_head(); bx.step_parts(); bx.step_wings(); bx.step_plume_cards(); bx.step_grooms(); bx.finish()
`bx.build_all()` runs everything (fine in a background Blender, may time out over MCP).
FBX: run scripts/export_fbx_bg.py in a background Blender on the saved file (it bakes the x100 cm scale in memory).

Outputs: EXPORT/{Armature, EXP_Body, EXP_BodyCards, EXP_Head, EXP_HeadCards, EXP_Antennae, EXP_AntennaCards, EXP_TailTuft,
EXP_TailTuftCards, EXP_Eyes, EXP_Lids, EXP_Beak, EXP_Talons, EXP_Wings, EXP_PlumeCards, EXP_Groom_*}, export/textures/*.png,
export/kit_groom_headfur.abc, export/kit_groom_tailplume.abc. Body/head skin = Subd viewport level 1 (game mesh); cards,
beak and lids = render level (cards then land exactly where the approved renders have them).

Rules baked in here (see docs/TECH_RULES.md):
- Everything is evaluated with the source rig in REST pose; card meshes are realized ONCE at rest and skinned, so the
  card layout never re-distributes when the rig moves (fixes card popping).
- Body cards take the bone weights of their ROOT (barycentric on the nearest EXP_Body triangle) -> rigid per card.
- Card colour = the FeatherCard shader rebuilt as a geometry-nodes graph (same nodes, same settings) evaluated per
  vertex in world space at rest, stored as corner BYTE colour 'Col' (alpha = root->tip 0..1, NOT opacity).
- One colour attribute ('Col') per mesh, one material slot per material type, max 4 bone influences.
"""
import bpy, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc

ROOT = r"C:\Champ Tester"
EXPDIR = os.path.join(ROOT, "export"); TEXDIR = os.path.join(EXPDIR, "textures")
COL, RIG_SRC, RIG = "EXPORT", "KitChampionRig", "Armature"
CLIPS = ["pose_wings_spread", "pose_wings_folded", "test_wing_fold"]
EXTRA_DEFORM = ["crest_L", "crest_R", "wingF_L", "wingH_L", "wingF_R", "wingH_R"]
MAX_INF = 4
_KEY = {"FLOAT": ("value", 1, np.float32), "INT": ("value", 1, np.int32), "BOOLEAN": ("value", 1, bool),
        "INT8": ("value", 1, np.int32), "FLOAT_VECTOR": ("vector", 3, np.float32), "FLOAT2": ("vector", 2, np.float32),
        "FLOAT_COLOR": ("color", 4, np.float32), "BYTE_COLOR": ("color", 4, np.float32)}


def _rd(attr):
    k, w, dt = _KEY[attr.data_type]; b = np.zeros(len(attr.data) * w, dt); attr.data.foreach_get(k, b)
    return b.reshape(len(attr.data), w) if w > 1 else b


def _co(me):
    c = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); return c.reshape(-1, 3)


def _lin2srgb(x):
    x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def _ramp(stops, f):
    """Linear ColorRamp: stops = [(pos, (r,g,b)), ...] -> colours for factors f (clamped like Blender)."""
    p = np.array([s[0] for s in stops]); c = np.array([s[1][:3] for s in stops])
    return np.stack([np.interp(f, p, c[:, i]) for i in range(3)], -1)


class _BX:
    # ---------- infrastructure ----------
    def col(self):
        c = bpy.data.collections.get(COL)
        if not c:
            c = bpy.data.collections.new(COL); bpy.context.scene.collection.children.link(c)
        return c

    def show(self, on=True):
        """EXPORT visible (renders/build) or hidden (default, so source renders are unaffected)."""
        c = self.col(); c.hide_render = not on
        lc = bpy.context.view_layer.layer_collection.children.get(COL)
        if lc: lc.exclude = False; lc.hide_viewport = not on

    def remove(self, name):
        o = bpy.data.objects.get(name)
        if not o: return
        d = o.data; bpy.data.objects.remove(o)
        if d is not None and d.users == 0:
            for coll in (bpy.data.meshes, bpy.data.hair_curves, bpy.data.armatures):
                if d.name in coll and coll[d.name] == d: coll.remove(d); break

    def rest(self, on=True):
        r = bpy.data.objects[RIG_SRC]
        if on: self._pp = r.data.pose_position; r.data.pose_position = "REST"
        else: r.data.pose_position = getattr(self, "_pp", "POSE")
        bpy.context.view_layer.update()

    def eval_mesh(self, obj, keep=None, world=True, render_levels=False):
        """Evaluated mesh copy with only modifiers named in keep enabled (None = stack as is); source toggles restored.
        render_levels: Subsurf at its RENDER level (scatters then distribute exactly as in the approved renders)."""
        saved = [(m, m.show_viewport) for m in obj.modifiers]
        lv = [(m, m.levels) for m in obj.modifiers if m.type == "SUBSURF"]
        try:
            if render_levels:
                for m, _ in lv: m.levels = m.render_levels
            if keep is not None:
                for m in obj.modifiers: m.show_viewport = m.name in keep
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
            me = bpy.data.meshes.new_from_object(obj.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        finally:
            for m, v in saved: m.show_viewport = v
            for m, l in lv: m.levels = l
        if world:
            me.transform(obj.matrix_world)
            if obj.matrix_world.determinant() < 0: me.flip_normals()
        return me

    def sub_mesh(self, me, mat_names, name):
        """New mesh with only the faces whose material is in mat_names; point/corner/face attributes carried."""
        mats = [m.name if m else "" for m in me.materials]; ids = [i for i, n in enumerate(mats) if n in mat_names]
        nf = len(me.polygons); mi, ls, lt = (np.zeros(nf, np.int32) for _ in range(3))
        me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_start", ls)
        me.polygons.foreach_get("loop_total", lt)
        sel = np.isin(mi, ids); lens = lt[sel]; off = np.zeros(len(lens), np.int64); off[1:] = np.cumsum(lens)[:-1]
        li = np.repeat(ls[sel] - off, lens) + np.arange(lens.sum())
        lv = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
        vu, inv = np.unique(lv[li], return_inverse=True); co = _co(me)[vu]
        assert not np.isnan(co).any()
        nm = bpy.data.meshes.new(name); nm.vertices.add(len(vu)); nm.vertices.foreach_set("co", co.ravel())
        nm.loops.add(len(li)); nm.loops.foreach_set("vertex_index", inv.astype(np.int32).ravel())
        nm.polygons.add(int(sel.sum())); nm.polygons.foreach_set("loop_start", off.astype(np.int32))
        nm.update(calc_edges=True)
        idx = {"POINT": vu, "CORNER": li, "FACE": np.where(sel)[0]}
        for a in me.attributes:
            if a.name.startswith(".") or a.name in ("position", "material_index") or a.domain not in idx \
                    or a.data_type not in _KEY: continue
            na = nm.attributes.new(a.name, a.data_type, a.domain); na.data.foreach_set(_KEY[a.data_type][0], _rd(a)[idx[a.domain]].ravel())
        nmi = np.searchsorted(ids, mi[sel]).astype(np.int32); nm.polygons.foreach_set("material_index", nmi)
        return nm, [mats[i] for i in ids]

    def new_obj(self, name, me, mats, mat_index=None):
        self.remove(name); me.name = name
        o = bpy.data.objects.new(name, me); self.col().objects.link(o)
        me.materials.clear()
        for m in mats: me.materials.append(bpy.data.materials[m])
        if mat_index is not None: me.polygons.foreach_set("material_index", np.asarray(mat_index, np.int32))
        rig = bpy.data.objects[RIG]; o.parent = rig; o.matrix_parent_inverse = Matrix(); o.matrix_world = Matrix()
        md = o.modifiers.new("Armature", "ARMATURE"); md.object = rig
        return o

    def keep_attrs(self, me, keep):
        for a in list(me.attributes):
            if a.name.startswith(".") or a.name in ("position", "material_index", "sharp_face") or a.name in keep: continue
            try: me.attributes.remove(me.attributes[a.name])
            except Exception: pass

    def set_col(self, me, rgba_corner):
        """Write the single export colour attribute 'Col' (corner BYTE_COLOR, linear floats in)."""
        if "Col" in me.attributes: me.attributes.remove(me.attributes["Col"])
        a = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        assert not np.isnan(rgba_corner).any(); a.data.foreach_set("color", np.asarray(rgba_corner, np.float32).ravel())
        me.color_attributes.active_color_name = "Col"; me.color_attributes.default_color_name = "Col"

    def col_from(self, me, name="BodyColC"):
        c = _rd(me.attributes[name]).copy(); c[:, 3] = 1.0; return c

    def col_by_material(self, me, rgb_per_slot):
        mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi)
        lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
        c = np.array([list(rgb_per_slot[i][:3]) + [1.0] for i in range(len(rgb_per_slot))], np.float32)
        return c[np.repeat(mi, lt)]

    def rigid(self, o, bone):
        for g in list(o.vertex_groups): o.vertex_groups.remove(g)
        o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1.0, "REPLACE")

    def join(self, name, objs, mats):
        """Join EXPORT objects (vgroups merge by name) into objs[0] renamed `name`; slots rebuilt from `mats`."""
        base = objs[0]
        with bpy.context.temp_override(active_object=base, object=base, selected_objects=objs, selected_editable_objects=objs):
            bpy.ops.object.join()
        self.remove(name); base.name = name; base.data.name = name
        return base

    # ---------- textures + materials ----------
    def save_png(self, name, rgba_srgb, colorspace="sRGB"):
        os.makedirs(TEXDIR, exist_ok=True); h, w = rgba_srgb.shape[:2]; p = os.path.join(TEXDIR, name + ".png")
        im = bpy.data.images.get(name)
        if im: bpy.data.images.remove(im)
        im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False); im.colorspace_settings.name = colorspace
        im.pixels.foreach_set(np.clip(rgba_srgb, 0, 1).astype(np.float32).ravel())
        im.filepath_raw = p; im.file_format = "PNG"; im.save(); im.filepath = p; im.reload()
        return im

    def step_textures(self):
        out = {}
        src = bpy.data.images["WingTexB"]; w, h = src.size
        px = np.zeros(w * h * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        srgb = px.copy()
        if src.is_float: srgb[..., :3] = _lin2srgb(px[..., :3])          # float buffers hold scene-linear
        im = self.save_png("T_Kit_WingTexB", srgb); out["wing"] = (im.filepath, src.is_float, src.colorspace_settings.name)
        v = bpy.data.images.get("WingVeins")
        if v:
            vw, vh = v.size; vp = np.zeros(vw * vh * 4, np.float32); v.pixels.foreach_get(vp); vp = vp.reshape(vh, vw, 4)
            if v.is_float and v.colorspace_settings.name != "Non-Color": vp[..., :3] = _lin2srgb(vp[..., :3])
            out["veins"] = self.save_png("T_Kit_WingVeins_height", vp, "Non-Color").filepath
        # eye: Eye material = snow_ramp(length(objcoord * (1,0,1))) -> planar texture over local x,z in [-R, R]
        ramp = bpy.data.materials["Eye"].node_tree.nodes["snow_ramp"].color_ramp
        stops = [(e.position, tuple(e.color)) for e in ramp.elements]
        R = self.eye_R(); N = 256; g = (np.arange(N) + 0.5) / N * 2 * R - R; X, Z = np.meshgrid(g, g)
        rgb = _ramp(stops, np.clip(np.sqrt(X * X + Z * Z), 0, 1)); eye = np.ones((N, N, 4), np.float32); eye[..., :3] = _lin2srgb(rgb)
        out["eye"] = self.save_png("T_Kit_Eye", eye).filepath
        # plume card strands: white strands in alpha, tips fray (v = 0 root .. 1 tip)
        rng = np.random.default_rng(7); W, H = 128, 512; a = np.zeros((H, W), np.float32); yy = np.arange(H) / (H - 1)
        for _ in range(46):
            x0 = rng.uniform(4, W - 4); drift = rng.uniform(-6, 6); end = rng.uniform(0.62, 1.0); wd = rng.uniform(1.0, 2.2)
            xc = x0 + drift * yy ** 2; d = np.abs(np.arange(W)[None, :] - xc[:, None])
            prof = np.exp(-(d / wd) ** 2) * (yy[:, None] < end) * np.clip((end - yy[:, None]) / 0.12, 0, 1)
            a = np.maximum(a, prof)
        pl = np.ones((H, W, 4), np.float32); pl[..., 3] = np.clip(a * 1.3, 0, 1)
        out["plume"] = self.save_png("T_Kit_PlumeCard", pl).filepath
        return out

    def eye_R(self):
        co = _co(bpy.data.objects["HeadA_eye_L"].data); return float(np.abs(co[:, [0, 2]]).max()) * 1.001

    def _mat(self, name, base=None, img=None, rough=0.6, sheen=0.0, sheen_tint=None, coat=0.0, alpha_img=False, uv=None):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs[0], out.inputs["Surface"])
        b.inputs["Roughness"].default_value = rough; b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Coat Weight"].default_value = coat
        if sheen_tint: b.inputs["Sheen Tint"].default_value = sheen_tint
        vc = None
        if base == "vcol":
            vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"; nt.links.new(vc.outputs["Color"], b.inputs["Base Color"])
        if img:
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images[img]
            if uv: u = nt.nodes.new("ShaderNodeUVMap"); u.uv_map = uv; nt.links.new(u.outputs[0], t.inputs[0])
            if vc:  # vertex colour x texture
                mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
                sk = lambda socks, ident: next(s for s in socks if s.identifier == ident)
                nt.links.new(vc.outputs["Color"], sk(mx.inputs, "A_Color")); nt.links.new(t.outputs["Color"], sk(mx.inputs, "B_Color"))
                nt.links.new(sk(mx.outputs, "Result_Color"), b.inputs["Base Color"])
            else: nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
            if alpha_img: nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        m.use_backface_culling = False
        return m

    def step_materials(self):
        self._mat("M_Kit_Body", "vcol", rough=0.9, sheen=1.0)
        self._mat("M_Kit_Card", "vcol", rough=0.55, sheen=1.0, sheen_tint=(0.9, 0.85, 1.0, 1.0))
        self._mat("M_Kit_Keratin", "vcol", rough=0.5)
        self._mat("M_Kit_Eye", img="T_Kit_Eye", rough=0.3, coat=0.25, uv="UVMap")
        self._mat("M_Kit_PlumeCard", "vcol", img="T_Kit_PlumeCard", rough=0.6, sheen=0.5, alpha_img=True, uv="UVMap")
        # wing: copy of the source Wing look (translucent mix + vein bump), base colour straight from the exported PNG
        m = bpy.data.materials.get("M_Kit_Wing")
        if m: bpy.data.materials.remove(m)
        m = bpy.data.materials["Wing"].copy(); m.name = "M_Kit_Wing"; nt = m.node_tree
        for n in list(nt.nodes):
            if n.bl_idname == "ShaderNodeTexImage" and n.image and n.image.name in ("WingTexB",): n.image = bpy.data.images["T_Kit_WingTexB"]
        return [x.name for x in bpy.data.materials if x.name.startswith("M_Kit_")]

    # ---------- rig ----------
    def step_rig(self):
        src = bpy.data.objects[RIG_SRC]; self.remove(RIG); self.show(True)
        o = src.copy(); o.data = src.data.copy(); o.data.name = "EXP_KitSkeleton"; o.name = RIG
        o.animation_data_clear(); o.parent = None; self.col().objects.link(o)
        for c in list(o.users_collection):
            if c != self.col(): c.objects.unlink(o)
        o.data.pose_position = "POSE"
        vl = bpy.context.view_layer; prev = vl.objects.active; vl.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        eb = o.data.edit_bones; r = eb.new("root"); r.head = (0, 0, 0); r.tail = (0, 0.3, 0); r.roll = 0
        eb["hips"].parent = r; eb["hips"].use_connect = False
        bpy.ops.object.mode_set(mode="OBJECT"); vl.objects.active = prev
        for n in EXTRA_DEFORM: o.data.bones[n].use_deform = True
        o.data.bones["root"].use_deform = False
        for pb in o.pose.bones: pb.matrix_basis = Matrix()
        ad = o.animation_data_create(); f = 1
        for an in CLIPS:
            a = bpy.data.actions[an]; tr = ad.nla_tracks.new(); tr.name = an
            s = tr.strips.new(an, int(f), a)
            if hasattr(s, "action_slot") and s.action_slot is None and len(a.slots): s.action_slot = a.slots[0]
            tr.mute = True  # muted in the file so EXPORT stays in rest; export_fbx_bg.py unmutes them
            f = s.frame_end + 10
        ad.action = None
        return {"bones": len(o.data.bones), "strips": [(t.name, t.strips[0].frame_start, t.strips[0].frame_end) for t in ad.nla_tracks]}

    # ---------- body ----------
    def bone_names(self):
        return {b.name for b in bpy.data.objects[RIG].data.bones if b.use_deform}

    def read_weights(self, o):
        names = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(names)), np.float32)
        for v in o.data.vertices:
            for g in v.groups: W[v.index, g.group] = g.weight
        return W, names

    def write_weights(self, o, W, names, block=1):
        """Top-MAX_INF + normalise, then rewrite vgroups. block>1: rows are per block of `block` verts (cards)."""
        W = W.copy(); order = np.argsort(-W, axis=1); W[np.arange(len(W))[:, None], order[:, MAX_INF:]] = 0
        W[W < 0.01] = 0; s = W.sum(1, keepdims=True); zero = int((s[:, 0] == 0).sum()); s[s == 0] = 1; W /= s
        for g in list(o.vertex_groups): o.vertex_groups.remove(g)
        for j, n in enumerate(names):
            nz = np.nonzero(W[:, j])[0]
            if not len(nz): continue
            vg = o.vertex_groups.new(name=n)
            for i in nz: vg.add(list(range(int(i) * block, int(i) * block + block)), float(W[i, j]), "REPLACE")
        return zero

    def step_body(self):
        self.rest(True)
        try: me = self.eval_mesh(bpy.data.objects["KitBody"], keep=["Smooth", "Subd"])
        finally: self.rest(False)
        self.keep_attrs(me, ["BodyColC"]); c = self.col_from(me); me.attributes.remove(me.attributes["BodyColC"]); self.set_col(me, c)
        o = self.new_obj("EXP_Body", me, ["M_Kit_Body"], np.zeros(len(me.polygons)))
        W, names = self.read_weights(o); bones = self.bone_names(); keep = [i for i, n in enumerate(names) if n in bones]
        zero = self.write_weights(o, W[:, keep], [names[i] for i in keep])
        return {"verts": len(me.vertices), "vgroups": len(o.vertex_groups), "unweighted": zero}

    # ---------- cards ----------
    def card_colour_group(self):
        """FeatherCard shader rebuilt node-for-node in geometry nodes -> corner colour 'CardCol'."""
        ng = bpy.data.node_groups.get("EXP_CardColourBake")
        if ng: bpy.data.node_groups.remove(ng)
        ng = bpy.data.node_groups.new("EXP_CardColourBake", "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N, L = ng.nodes, ng.links; gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
        st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT_COLOR"; st.domain = "CORNER"
        st.inputs["Name"].default_value = "CardCol"; L.new(gi.outputs[0], st.inputs[0]); L.new(st.outputs[0], go.inputs[0])
        mt = bpy.data.materials["FeatherCard"].node_tree; m = {}
        copy = {"ShaderNodeMapRange", "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeValToRGB"}
        for n in mt.nodes:
            if n.bl_idname in copy:
                g = N.new(n.bl_idname); g.name = n.name
                for p in ("data_type", "operation", "blend_type", "clamp", "use_clamp", "interpolation_type", "noise_dimensions",
                          "noise_type", "normalize", "clamp_factor", "clamp_result", "factor_mode"):
                    if hasattr(n, p):
                        try: setattr(g, p, getattr(n, p))
                        except Exception: pass
                for s in n.inputs:
                    gs = next((x for x in g.inputs if x.identifier == s.identifier), None)
                    if gs is not None and hasattr(s, "default_value"):
                        try: gs.default_value = s.default_value
                        except Exception: pass
                if n.bl_idname == "ShaderNodeValToRGB":
                    cr, gr = n.color_ramp, g.color_ramp; gr.interpolation = cr.interpolation; gr.color_mode = cr.color_mode
                    while len(gr.elements) > 1: gr.elements.remove(gr.elements[-1])
                    gr.elements[0].position = cr.elements[0].position; gr.elements[0].color = cr.elements[0].color
                    for e in cr.elements[1:]: ne = gr.elements.new(e.position); ne.color = e.color
                m[n.name] = (g, None)
            elif n.bl_idname == "ShaderNodeAttribute":
                g = N.new("GeometryNodeInputNamedAttribute"); g.data_type = "FLOAT_COLOR" if n.attribute_name == "BodyColC" else "FLOAT"
                g.inputs["Name"].default_value = n.attribute_name; m[n.name] = (g, "Attribute")
            elif n.bl_idname == "ShaderNodeNewGeometry":
                m[n.name] = (N.new("GeometryNodeInputPosition"), "Position")
        for l in mt.links:
            a = m.get(l.from_node.name)
            if not a: continue
            fs = a[0].outputs[a[1]] if a[1] else next(x for x in a[0].outputs if x.identifier == l.from_socket.identifier)
            if l.to_node.bl_idname == "ShaderNodeBsdfPrincipled" and l.to_socket.name == "Base Color": L.new(fs, st.inputs["Value"]); continue
            b = m.get(l.to_node.name)
            if b: L.new(fs, next(x for x in b[0].inputs if x.identifier == l.to_socket.identifier))
        return ng

    def bake_card_colour(self, o):
        me = o.data; md = o.modifiers.new("ColBake", "NODES"); md.node_group = self.card_colour_group()
        md.show_viewport = True; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        ev = o.evaluated_get(dg); em = ev.to_mesh(); c = _rd(em.attributes["CardCol"]).copy(); ev.to_mesh_clear()
        o.modifiers.remove(md)
        lv = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
        tip = _rd(me.attributes["tip"]) if "tip" in me.attributes else np.zeros(len(me.vertices))
        c[:, 3] = tip[lv]
        self.keep_attrs(me, []); self.set_col(me, c)
        return c

    def realize_cards(self, src, name, mats_out="M_Kit_Card"):
        me = self.eval_mesh(src, render_levels=True); nm, _ = self.sub_mesh(me, ["FeatherCard"], name); bpy.data.meshes.remove(me)
        o = self.new_obj(name, nm, [mats_out], np.zeros(len(nm.polygons)))
        K = len(bpy.data.objects["FeatherCard"].data.vertices); t = _rd(nm.attributes["tip"])
        pat = _rd(bpy.data.objects["FeatherCard"].data.attributes["tip"])
        ok = len(t) % K == 0 and np.allclose(t.reshape(-1, K), pat[None, :], atol=1e-4)
        return o, K, ok

    def skin_cards(self, o, surf, K):
        """Each card (block of K verts) gets the interpolated weights at its ROOT (tip==0 verts) on surf."""
        co = _co(o.data).reshape(-1, K, 3); t = _rd(o.data.attributes["tip"]).reshape(-1, K) if "tip" in o.data.attributes else None
        m = (t == 0); root = (co * m[..., None]).sum(1) / m.sum(1)[:, None]
        sm = surf.data; sm.calc_loop_triangles(); tris = np.zeros(len(sm.loop_triangles) * 3, np.int32)
        sm.loop_triangles.foreach_get("vertices", tris); tris = tris.reshape(-1, 3); sco = _co(sm)
        bvh = BVHTree.FromPolygons(sco.tolist(), tris.tolist()); W, names = self.read_weights(surf)
        CW = np.zeros((len(root), len(names)), np.float32); dist = np.zeros(len(root), np.float32)
        for i, r in enumerate(root):
            loc, nor, fi, d = bvh.find_nearest(Vector(r)); tri = tris[fi]; dist[i] = d
            b = poly_3d_calc([Vector(sco[j]) for j in tri], loc); CW[i] = b[0] * W[tri[0]] + b[1] * W[tri[1]] + b[2] * W[tri[2]]
        zero = self.write_weights(o, CW, names, block=K)
        return {"cards": len(root), "root_dist_p50": float(np.median(dist)), "root_dist_max": float(dist.max()), "unweighted": zero}

    def step_body_cards(self):
        self.rest(True)
        try: o, K, ok = self.realize_cards(bpy.data.objects["KitBody"], "EXP_BodyCards")
        finally: self.rest(False)
        assert ok, "card blocks are not contiguous FeatherCard copies"
        r = self.skin_cards(o, bpy.data.objects["EXP_Body"], K); self.bake_card_colour(o)
        r["verts"] = len(o.data.vertices); return r

    # ---------- head (rigid on 'head') ----------
    def step_head(self):
        src = bpy.data.objects["HeadA"]; self.rest(True)
        try:
            me = self.eval_mesh(src, keep=["Subd"])
            o, K, ok = self.realize_cards(src, "EXP_HeadCards")
        finally: self.rest(False)
        self.keep_attrs(me, ["BodyColC"]); c = self.col_from(me); me.attributes.remove(me.attributes["BodyColC"]); self.set_col(me, c)
        h = self.new_obj("EXP_Head", me, ["M_Kit_Body"], np.zeros(len(me.polygons))); self.rigid(h, "head")
        self.rigid(o, "head"); self.bake_card_colour(o)
        return {"head_verts": len(me.vertices), "card_verts": len(o.data.vertices), "cards": len(o.data.vertices) // K, "blocks_ok": ok}

    # ---------- antennae, tail tuft, eyes, lids, beak, talons ----------
    def step_parts(self):
        out = {}; self.rest(True)
        try:
            stems, cards = [], []
            for side in "LR":
                src = bpy.data.objects["antenna_" + side]; me = self.eval_mesh(src)
                st, _ = self.sub_mesh(me, ["Feather"], "tmp"); cd, _ = self.sub_mesh(me, ["FeatherCard"], "tmp"); bpy.data.meshes.remove(me)
                self.keep_attrs(st, ["BodyColC"]); self.set_col(st, self.col_from(st)); st.attributes.remove(st.attributes["BodyColC"])
                a = self.new_obj("EXP_tmp_stem_" + side, st, ["M_Kit_Body"], np.zeros(len(st.polygons))); self.rigid(a, "crest_" + side)
                b = self.new_obj("EXP_tmp_comb_" + side, cd, ["M_Kit_Card"], np.zeros(len(cd.polygons))); self.rigid(b, "crest_" + side)
                self.bake_card_colour(b); stems.append(a); cards.append(b)
            self.join("EXP_Antennae", stems, None); self.join("EXP_AntennaCards", cards, None)
            src = bpy.data.objects["TailTuft"]; me = self.eval_mesh(src)
            base, bm = self.sub_mesh(me, ["Feather", "Fur2_Plume"], "tmp"); cd, _ = self.sub_mesh(me, ["FeatherCard"], "tmp"); bpy.data.meshes.remove(me)
            self.keep_attrs(base, ["BodyColC"]); self.set_col(base, self.col_from(base)); base.attributes.remove(base.attributes["BodyColC"])
            t = self.new_obj("EXP_TailTuft", base, ["M_Kit_Body"], np.zeros(len(base.polygons))); self.rigid(t, "tail_4")
            tc = self.new_obj("EXP_TailTuftCards", cd, ["M_Kit_Card"], np.zeros(len(cd.polygons))); self.rigid(tc, "tail_4"); self.bake_card_colour(tc)
            out["tuft_base_mats"] = bm
            # eyes: planar UV over local x,z (matches the Eye shader's object-space radial ramp)
            R = self.eye_R(); eyes = []
            for side in "LR":
                src = bpy.data.objects["HeadA_eye_" + side]; me = self.eval_mesh(src, world=False); self.keep_attrs(me, [])
                lv = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); co = _co(me)[lv]
                uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", (co[:, [0, 2]] / (2 * R) + 0.5).ravel())
                me.transform(src.matrix_world); me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
                self.set_col(me, np.ones((len(me.loops), 4)))
                e = self.new_obj("EXP_tmp_eye_" + side, me, ["M_Kit_Eye"], np.zeros(len(me.polygons))); self.rigid(e, "head"); eyes.append(e)
            self.join("EXP_Eyes", eyes, None)
            lids = []
            for n in ["HeadA_lid_L", "HeadA_lidlow_L", "HeadA_lid_R", "HeadA_lidlow_R"]:
                me = self.eval_mesh(bpy.data.objects[n], render_levels=True); self.keep_attrs(me, ["BodyColC"]); c = self.col_from(me)
                me.attributes.remove(me.attributes["BodyColC"]); self.set_col(me, c)
                l = self.new_obj("EXP_tmp_" + n, me, ["M_Kit_Body"], np.zeros(len(me.polygons))); self.rigid(l, "head"); lids.append(l)
            self.join("EXP_Lids", lids, None)
            src = bpy.data.objects["HeadA_beak"]; me = self.eval_mesh(src, render_levels=True); self.keep_attrs(me, [])
            cols = [list(bpy.data.materials[m.name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value) for m in me.materials]
            self.set_col(me, self.col_by_material(me, cols))
            k = self.new_obj("EXP_Beak", me, ["M_Kit_Keratin"], np.zeros(len(me.polygons))); self.rigid(k, "head")
            tal = []
            for o in [x for x in bpy.data.objects if x.name.startswith("talon_")]:
                if o.type == "MESH" and not o.hide_render:
                    me = self.eval_mesh(o); self.keep_attrs(me, [])
                    cols = [list(m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value) for m in me.materials]
                    self.set_col(me, self.col_by_material(me, cols))
                    x = self.new_obj("EXP_tmp_" + o.name, me, ["M_Kit_Keratin"], np.zeros(len(me.polygons))); self.rigid(x, o.parent_bone); tal.append(x)
            self.join("EXP_Talons", tal, None); out["talons"] = len(tal)
        finally: self.rest(False)
        return out

    def step_wings(self):
        self.rest(True); ws = []
        try:
            for n in ["wingF_L", "wingH_L", "wingF_R", "wingH_R"]:
                src = bpy.data.objects[n]; me = self.eval_mesh(src); self.keep_attrs(me, ["UVMap"])
                me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); self.set_col(me, np.ones((len(me.loops), 4)))
                w = self.new_obj("EXP_tmp_" + n, me, ["M_Kit_Wing"], np.zeros(len(me.polygons))); self.rigid(w, src.parent_bone); ws.append(w)
        finally: self.rest(False)
        o = self.join("EXP_Wings", ws, None)
        return {"verts": len(o.data.vertices), "uv": [u.name for u in o.data.uv_layers], "vgroups": [g.name for g in o.vertex_groups]}

    # ---------- tail plume: hair-card fallback + grooms ----------
    def plume_world(self):
        tp = bpy.data.objects["TailPlume"]; d = tp.data; P = _rd(d.attributes["position"]); Rr = _rd(d.attributes["radius"])
        mw = np.array(tp.matrix_world); P = P @ mw[:3, :3].T + mw[:3, 3]
        off = np.array([c.first_point_index for c in d.curves] + [len(d.points)], np.int32); n = np.diff(off)
        return P, Rr, off, n

    def step_plume_cards(self, K=120, seed=3):
        P, Rr, off, n = self.plume_world(); assert (n == n[0]).all(), "plume curves differ in point count"
        S = n[0]; C = P.reshape(-1, S, 3); feat = np.concatenate([C[:, 0], C[:, -1] * 0.5], 1)
        rng = np.random.default_rng(seed); cen = feat[rng.choice(len(feat), K, replace=False)]
        for _ in range(12):
            lab = np.argmin(((feat[:, None] - cen[None]) ** 2).sum(-1), 1)
            cen = np.array([feat[lab == k].mean(0) if (lab == k).any() else cen[k] for k in range(K)])
        axis_c = C[:, 0].mean(0); verts, faces, uvs, vs = [], [], [], []
        for k in range(K):
            mem = C[lab == k]
            if len(mem) < 3: continue
            M = mem.mean(0); spread = np.sqrt(((mem - M[None]) ** 2).sum(-1).mean(0))
            wdt = np.clip(2.8 * spread, 0.015, 0.14); wdt[0] = max(wdt[0], 0.02)
            T = np.gradient(M, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
            rad = M.mean(0) - axis_c; rad /= np.linalg.norm(rad) + 1e-9
            s1 = np.cross(T, rad); s1 /= np.linalg.norm(s1, axis=1, keepdims=True) + 1e-9
            s2 = np.cross(T, s1); s2 /= np.linalg.norm(s2, axis=1, keepdims=True) + 1e-9
            u0 = rng.uniform(0, 0.5)
            for s in (s1, s2):
                b = len(verts)
                for i in range(S):
                    for side in (-0.5, 0.5):
                        verts.append(M[i] + s[i] * wdt[i] * side); vs.append(i / (S - 1))
                for i in range(S - 1):
                    faces.append((b + 2 * i, b + 2 * i + 1, b + 2 * i + 3, b + 2 * i + 2))
                    for (sd, ii) in ((0, i), (1, i), (1, i + 1), (0, i + 1)): uvs.append((u0 + sd * 0.5, ii / (S - 1)))
        V = np.array(verts, np.float32); assert not np.isnan(V).any()
        me = bpy.data.meshes.new("EXP_PlumeCards"); me.from_pydata(V.tolist(), [], faces); me.update()
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uvs, np.float32).ravel())
        ramp = bpy.data.materials["Fur2_Plume"].node_tree.nodes["plume_ramp"].color_ramp
        stops = [(e.position, tuple(e.color)) for e in ramp.elements]
        lv = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); vv = np.array(vs)[lv]
        c = np.ones((len(lv), 4), np.float32); c[:, :3] = _ramp(stops, vv); c[:, 3] = vv; self.set_col(me, c)
        for p in me.polygons: p.use_smooth = True
        o = self.new_obj("EXP_PlumeCards", me, ["M_Kit_PlumeCard"], np.zeros(len(me.polygons))); self.rigid(o, "tail_4")
        return {"clumps": int(len(faces) / (2 * (S - 1))), "tris": 2 * len(faces)}

    def _groom_from_particles(self, emitter, psys_name, name, scale):
        """Particle hair -> Curves exactly as RENDERED (render children/steps). Script-side particle access has no
        child cache (curves.convert_from_particle_system returns 0 curves here), so go through Blender's own Alembic
        hair writer in RENDER mode, re-import, keep the curves, bake world space, add a tapered radius."""
        st = emitter.particle_systems[psys_name].settings
        tmp = os.path.join(bpy.app.tempdir or EXPDIR, "_tmp_" + name + ".abc")
        for x in bpy.context.view_layer.objects: x.select_set(False)
        emitter.select_set(True); bpy.context.view_layer.objects.active = emitter
        hidden = [p for p in emitter.modifiers if p.type == "PARTICLE_SYSTEM" and p.particle_system.name != psys_name and p.show_render]
        for p in hidden: p.show_render = False
        try:
            f = bpy.context.scene.frame_current
            bpy.ops.wm.alembic_export(filepath=tmp, selected=True, start=f, end=f, flatten=True, export_hair=True,
                                      export_particles=False, uvs=False, vcolors=False, evaluation_mode="RENDER")
        finally:
            for p in hidden: p.show_render = True
        before = set(bpy.data.objects.keys()); bpy.ops.wm.alembic_import(filepath=tmp)
        new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]; o = None
        for x in new:
            if x.type == "CURVES" and o is None: o = x
            else:
                d = x.data; bpy.data.objects.remove(x)
                if d is not None and d.users == 0 and isinstance(d, bpy.types.Mesh): bpy.data.meshes.remove(d)
        for m in list(o.modifiers): o.modifiers.remove(m)          # drop the MeshSequenceCache link to the temp file
        cfs = [c for c in bpy.data.cache_files if c.users == 0]
        if cfs: bpy.data.batch_remove(cfs)   # CacheFile keeps the .abc open (WinError 32) until removed
        try: os.remove(tmp)
        except OSError: pass
        d = o.data; P = _rd(d.attributes["position"]); mw = np.array(o.matrix_world); P = P @ mw[:3, :3].T + mw[:3, 3]
        d.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel()); o.matrix_world = Matrix()
        off = np.zeros(len(d.curves) + 1, np.int32); off[:-1] = [c.first_point_index for c in d.curves]; off[-1] = len(d.points)
        t = np.concatenate([np.linspace(0, 1, k) for k in np.diff(off)])
        r = st.radius_scale * scale * (st.root_radius * (1 - t) + st.tip_radius * t)
        a = d.attributes.get("radius") or d.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", r.astype(np.float32))
        self.remove(name); o.name = name; d.name = name
        for c in list(o.users_collection): c.objects.unlink(o)
        self.col().objects.link(o); d.materials.clear(); d.materials.append(bpy.data.materials["Fur2"])
        return o

    def step_grooms(self, export=True):
        self.rest(True)
        try:
            kb, ha = bpy.data.objects["KitBody"], bpy.data.objects["HeadA"]
            g1 = self._groom_from_particles(kb, "HeadFur", "EXP_Groom_HeadFur", 1.0)
            g2 = self._groom_from_particles(ha, "Fur", "EXP_Groom_HeadAFur", ha.matrix_world.to_scale()[0])
        finally: self.rest(False)
        tp = bpy.data.objects["TailPlume"]; self.remove("EXP_Groom_TailPlume")
        o = bpy.data.objects.new("EXP_Groom_TailPlume", tp.data.copy()); o.data.name = "EXP_Groom_TailPlume"; self.col().objects.link(o)
        P, Rr, off, n = self.plume_world(); o.data.attributes["position"].data.foreach_set("vector", P.astype(np.float32).ravel())
        o.matrix_world = Matrix()
        out = {g.name: (len(g.data.curves), len(g.data.points)) for g in (g1, g2, o)}
        # KitBody 'HeadFur' parents all sit on ONE point (stale hair mapping after body rebuilds, 2026-10-31):
        # a degenerate clump is not exported as a groom; flag it instead of faking a groom.
        roots = _rd(g1.data.attributes["position"])[[c.first_point_index for c in g1.data.curves]]
        self.degenerate = []
        if np.ptp(roots, axis=0).max() < 0.01:
            self.degenerate.append("HeadFur"); out["HeadFur_degenerate_at"] = roots.mean(0).round(3).tolist(); self.remove(g1.name)
        if export: out["abc"] = self.export_grooms()
        return out

    def export_grooms(self):
        """Alembic, rest pose, world space x100 (cm), Y-up (Blender default) - UE Groom default conversion applies."""
        res = {}; self.show(True)
        for fn, objs in (("kit_groom_headfur.abc", ["EXP_Groom_HeadFur", "EXP_Groom_HeadAFur"]), ("kit_groom_tailplume.abc", ["EXP_Groom_TailPlume"])):
            objs = [n for n in objs if n in bpy.data.objects]
            for o in bpy.context.view_layer.objects: o.select_set(False)
            for n in objs: bpy.data.objects[n].select_set(True)
            bpy.context.view_layer.objects.active = bpy.data.objects[objs[0]]
            p = os.path.join(EXPDIR, fn); f = bpy.context.scene.frame_current
            # Alembic global_scale only scales the xform, not widths -> bake x100 into points AND radius instead,
            # export with identity xforms, then undo. Blender writes widths = 2 x radius (diameter, as UE expects).
            for n in objs:
                for k in ("position", "radius"):
                    at = bpy.data.objects[n].data.attributes[k]; at.data.foreach_set(_KEY[at.data_type][0], (_rd(at) * 100.0).ravel())
            try:
                bpy.ops.wm.alembic_export(filepath=p, selected=True, start=f, end=f, flatten=True, global_scale=1.0,
                                          export_hair=True, export_particles=False, uvs=False, evaluation_mode="RENDER")
            finally:
                for n in objs:
                    for k in ("position", "radius"):
                        at = bpy.data.objects[n].data.attributes[k]; at.data.foreach_set(_KEY[at.data_type][0], (_rd(at) / 100.0).ravel())
            res[fn] = os.path.getsize(p)
        return res

    # ---------- finish / report ----------
    def report(self):
        out = {}
        for o in self.col().objects:
            if o.type != "MESH": continue
            lt = np.zeros(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("loop_total", lt)
            out[o.name] = {"tris": int((lt - 2).sum()), "verts": len(o.data.vertices), "mats": [m.name for m in o.data.materials],
                           "cols": [a.name for a in o.data.color_attributes], "uv": [u.name for u in o.data.uv_layers]}
        return out

    def finish(self):
        r = bpy.data.objects[RIG]
        for pb in r.pose.bones: pb.matrix_basis = Matrix()
        if r.animation_data: r.animation_data.action = None
        self.show(False); return self.report()

    def build_all(self):
        for s in (self.step_rig, self.step_textures, self.step_materials, self.step_body, self.step_body_cards, self.step_head,
                  self.step_parts, self.step_wings, self.step_plume_cards, self.step_grooms):
            s()
        return self.finish()


bx = _BX()
