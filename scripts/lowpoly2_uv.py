"""lowpoly2_uv — atlas UVs for the rebuilt GAME_Kit (exec after lowpoly_lib, lowpoly2_lib, lowpoly2_head).
Body: seams at bone-segment borders + hidden cuts (belly midline, inner-back of legs, tail underside, throat).
Head: seam on the facial-disc rim loop (hidden by the ridge); eyes open caps. Small closed parts: smart project.
Islands scaled to per-face texel-density weights (face/forefront high), then packed into one 2048 atlas."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, kdtree


def body_labels(o):
    """face_segments on the body faces only (other shells would win the 'largest component' vote). Returns full-length labels."""
    pa = face_parts(o); t = bpy.data.objects.new("_seg", o.data.copy()); bpy.context.scene.collection.objects.link(t)
    for g in o.vertex_groups: t.vertex_groups.new(name=g.name)
    bm = bmesh.new(); bm.from_mesh(t.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if pa[f.index] != 0], context="FACES"); bm.to_mesh(t.data); bm.free()
    l0, keys = face_segments(t); lab = np.full(len(pa), keys.index("torso"), np.int32); lab[np.nonzero(pa == 0)[0]] = l0
    me = t.data; bpy.data.objects.remove(t); bpy.data.meshes.remove(me); return lab, keys

def vis_cost(N, kind, lat=None):
    if kind == "leg": v = np.clip(N @ lat, 0, 1) * 1.2 + np.clip(-N[:, 1], 0, 1) * 1.0 + np.clip(N[:, 2], 0, 1) * 0.5
    else: v = np.clip(N[:, 2], 0, 1) * 1.5 + 0.3 * np.abs(N[:, 0]) + 0.4 * np.clip(-N[:, 1], 0, 1)
    return 1.0 + 6.0 * v

def mark_seams(o):
    me = o.data; pa = face_parts(o); lab, keys = body_labels(o); P = co(me); N = vnorm(me)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    for e in bm.edges: e.seam = False
    vl = {}                                                     # vert -> set of body labels
    for f in bm.faces:
        if pa[f.index] == 0:
            for v in f.verts: vl.setdefault(v.index, set()).add(keys[lab[f.index]])
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) == 2 and pa[lf[0].index] == 0 and pa[lf[1].index] == 0 and lab[lf[0].index] != lab[lf[1].index]: e.seam = True
    border = lambda k: [i for i, s in vl.items() if k in s and len(s) > 1]
    allowed = lambda ks: np.array([bool(vl.get(i, set()) & set(ks)) for i in range(len(P))])
    paths = 0
    for k in ("FL", "FR", "HL", "HR", "tail", "neck"):
        own = [i for i, s in vl.items() if s == {k}]
        if not own: continue
        if k in ("FL", "FR", "HL", "HR"):
            tgt = [min(own, key=lambda i: P[i, 2])]; lat = np.array([np.sign(P[own, 0].mean()), 0, 0]); c = vis_cost(N, "leg", lat)
        elif k == "tail": tgt = [max(own, key=lambda i: P[i, 1])]; c = vis_cost(N, "body")
        else: tgt = [max(own, key=lambda i: P[i, 2])]; c = vis_cost(N, "body") * (1 + 2 * np.clip(N[:, 1], 0, 1))
        p = dijkstra(bm, border(k), tgt, c, allowed([k])); mark_path(bm, p); paths += bool(p)
    c = vis_cost(N, "body"); al = allowed(["torso"])
    mid = dijkstra(bm, border("neck"), border("tail"), c, al); mark_path(bm, mid); done = set(mid)
    for k in ("FL", "FR", "HL", "HR"):
        p = dijkstra(bm, border(k), list(done), c, al); mark_path(bm, p); done |= set(p); paths += bool(p)
    # head: rim loop from LP2_Head tags (matched by position)
    H = bpy.data.objects["LP2_Head"].data; hk = np.zeros(len(H.vertices), np.int32); H.attributes["hk"].data.foreach_get("value", hk)
    kd = kdtree.KDTree(len(H.vertices)); HP = co(H)
    for i, p in enumerate(HP): kd.insert(p, i)
    kd.balance(); rim = set()
    for f in bm.faces:
        if pa[f.index] == 1:
            for v in f.verts:
                _, j, d = kd.find(v.co)
                if d < 1e-5 and hk[j] == 1: rim.add(v.index)
    for e in bm.edges:
        if e.verts[0].index in rim and e.verts[1].index in rim: e.seam = True
    bm.to_mesh(me); bm.free(); return {"paths": paths, "mid": len(mid), "rim": len(rim)}

def face_density(o):
    me = o.data; pa = face_parts(o); lab, keys = body_labels(o); n = len(me.polygons)
    C = np.zeros(n * 3, np.float32); me.polygons.foreach_get("center", C); C = C.reshape(-1, 3)
    Nf = np.zeros(n * 3, np.float32); me.polygons.foreach_get("normal", Nf); Nf = Nf.reshape(-1, 3)
    base = {0: 1.0, 1: 1.4, 2: 2.4, 4: 1.8, 5: 0.9, 6: 0.6, 7: 0.9, 8: 1.0, 9: 0.8}
    d = np.array([base.get(int(p), 1.0) for p in pa])
    segd = {"neck": 1.35, "FL": 1.25, "FR": 1.25, "torso": 1.0, "tail": 0.9, "HL": 0.9, "HR": 0.9}
    for i in np.nonzero(pa == 0)[0]:
        d[i] = segd[keys[lab[i]]] * (1.2 if keys[lab[i]] == "torso" and C[i, 1] < 0 else 1.0) * (0.75 if Nf[i, 2] < -0.5 else 1.0)
    R, O = head_frame()
    for i in np.nonzero(pa == 1)[0]:
        dl = (C[i] - O) @ R - HC
        if in_disc(Vector(dl).normalized()): d[i] = 2.2
    return d

def unwrap_all(o):
    pa = face_parts(o); ctx = view3d_ctx(o)
    with bpy.context.temp_override(**ctx):
        kit_sel(o, np.isin(pa, [0, 1, 2]))
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
        kit_sel(o, np.isin(pa, [4, 5, 6, 7, 8, 9]))
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    n = scale_islands(o, face_density(o))
    with bpy.context.temp_override(**ctx):
        kit_sel(o, np.ones(len(pa), bool)); bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
        bpy.ops.object.mode_set(mode="OBJECT")
    return n
