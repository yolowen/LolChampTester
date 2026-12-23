"""lowpoly_lib — helpers for the LoL-budget GAME model (kit_champion_lowpoly.blend ONLY).
exec after kit_lib:  exec(open(r"C:\\Champ Tester\\scripts\\lowpoly_lib.py").read())
Bake/reference source = the EXPORT collection (EXP_* meshes: world space, rest pose, colour in corner attr 'Col')."""
import bpy, bmesh, os, math, heapq, numpy as np
from mathutils import Vector, Matrix, kdtree
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
assert bpy.data.filepath.endswith("kit_champion_lowpoly.blend"), "lowpoly helpers only run in kit_champion_lowpoly.blend"
LP_DIR = os.path.join(r"C:\Champ Tester", "lowpoly"); os.makedirs(LP_DIR, exist_ok=True)
GAME, RIG = "GAME", "KitChampionRig"

def gcol():
    c = bpy.data.collections.get(GAME)
    if not c: c = bpy.data.collections.new(GAME); bpy.context.scene.collection.children.link(c)
    return c
def co(me):
    a = np.zeros(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def set_co(me, P):
    P = np.asarray(P, np.float32); assert not np.isnan(P).any(), "NaN in coords"; me.vertices.foreach_set("co", P.ravel()); me.update()
def vnorm(me):
    a = np.zeros(len(me.vertices)*3, np.float32); me.vertex_normals.foreach_get("vector", a); return a.reshape(-1, 3)
def edges(me):
    e = np.zeros(len(me.edges)*2, np.int32); me.edges.foreach_get("vertices", e); return e.reshape(-1, 2)
def tris(me):
    me.calc_loop_triangles(); t = np.zeros(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get("vertices", t); return t.reshape(-1, 3)
def ntris(o):
    lt = np.zeros(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("loop_total", lt); return int((lt-2).sum())
def remove(name):
    o = bpy.data.objects.get(name)
    if o:
        d = o.data; bpy.data.objects.remove(o)
        if isinstance(d, bpy.types.Mesh) and d.users == 0: bpy.data.meshes.remove(d)
def new_obj(name, me):
    remove(name); me.name = name; o = bpy.data.objects.new(name, me); gcol().objects.link(o); return o
def copy_obj(src, name, world=True):
    """Mesh copy of src base data (no modifiers), baked to world space, vgroups kept."""
    s = bpy.data.objects[src]; me = s.data.copy()
    if world: me.transform(s.matrix_world)
    o = new_obj(name, me)
    for g in s.vertex_groups:
        if g.name not in o.vertex_groups: o.vertex_groups.new(name=g.name)
    return o
def apply_mod(o, md):
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=md.name)
def decimate(o, ratio, sym=True):
    md = o.modifiers.new("Dec", "DECIMATE"); md.ratio = ratio; md.use_symmetry = sym; md.symmetry_axis = "X"; apply_mod(o, md); return ntris(o)
def smooth(E, x, it=10, f=0.5):
    n = len(x); deg = np.bincount(E.ravel(), minlength=n).astype(np.float32); x = np.asarray(x, np.float32).copy()
    for _ in range(it):
        s = np.zeros_like(x); np.add.at(s, E[:, 0], x[E[:, 1]]); np.add.at(s, E[:, 1], x[E[:, 0]])
        x = x*(1-f) + f*s/np.maximum(deg, 1)[(...,) + (None,)*(x.ndim-1)]
    return x
def read_weights(o, names=None):
    names = names or [g.name for g in o.vertex_groups]; idx = {o.vertex_groups[n].index: j for j, n in enumerate(names) if n in o.vertex_groups}
    W = np.zeros((len(o.data.vertices), len(names)), np.float32)
    for v in o.data.vertices:
        for g in v.groups:
            j = idx.get(g.group)
            if j is not None: W[v.index, j] = g.weight
    return W, names
def write_weights(o, W, names, max_inf=None, clear=True):
    W = W.copy()
    if max_inf:
        order = np.argsort(-W, axis=1); W[np.arange(len(W))[:, None], order[:, max_inf:]] = 0
        W[W < 0.01] = 0; s = W.sum(1, keepdims=True); s[s == 0] = 1; W /= s
    if clear:
        for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    for j, n in enumerate(names):
        vg = o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
        for i in np.nonzero(W[:, j] > 0)[0]: vg.add([int(i)], float(W[i, j]), "REPLACE")
def bvh_of(o):
    me = o.data; return BVHTree.FromPolygons(co(me).tolist(), tris(me).tolist()), co(me), tris(me)
def interp_weights(P, src, names=None):
    """Nearest-face barycentric interpolation of src vgroup weights at world points P (src mesh in world = identity)."""
    W, names = read_weights(src, names); M = np.array(src.matrix_world)
    sco = co(src.data) @ M[:3, :3].T + M[:3, 3]; T = tris(src.data); bvh = BVHTree.FromPolygons(sco.tolist(), T.tolist())
    out = np.zeros((len(P), len(names)), np.float32)
    for i, p in enumerate(P):
        loc, nor, fi, d = bvh.find_nearest(Vector(p)); t = T[fi]
        b = poly_3d_calc([Vector(sco[j]) for j in t], loc); out[i] = b[0]*W[t[0]] + b[1]*W[t[1]] + b[2]*W[t[2]]
    return out, names
def tilt_dirs(n, deg=14.0):
    n = Vector(n); t = n.orthogonal().normalized(); b = n.cross(t); s = math.sin(math.radians(deg)); c = math.cos(math.radians(deg))
    return [n] + [(n*c + (t*math.cos(a) + b*math.sin(a))*s).normalized() for a in (0, 1.571, 3.142, 4.712)]
def envelope(P, N, trees, probe=0.35):
    """Height of the outermost high surface above each low vertex, along its normal (5 rays from outside, inward).
    Returns (p60, max) per vertex. trees = list of BVHTree."""
    p60 = np.zeros(len(P), np.float32); mx = np.zeros(len(P), np.float32)
    for i in range(len(P)):
        p = Vector(P[i]); n = Vector(N[i]); hs = []
        for d in tilt_dirs(n):
            best = None
            for tr in trees:
                h = tr.ray_cast(p + d*probe, -d, probe + 0.08)
                if h[0] is not None and (best is None or h[3] < best[3]): best = h
            hs.append((best[0] - p).dot(n) if best else 0.0)
        hs = np.clip(hs, -0.03, probe); p60[i] = np.percentile(hs, 60); mx[i] = hs.max()
    return p60, mx
def pick_spaced(P, score, radius, seed=1):
    """Greedy blue-noise pick of vertex ids with score>0, highest score*rand first, min distance radius (array or float)."""
    rng = np.random.default_rng(seed); cand = np.nonzero(score > 0)[0]
    order = cand[np.argsort(-(score[cand] * rng.uniform(0.6, 1.0, len(cand))))]
    rad = np.broadcast_to(np.asarray(radius, np.float32), (len(P),)); picked = []; PP = np.zeros((0, 3), np.float32)
    for i in order:
        if len(PP) and (((PP - P[i])**2).sum(1) < rad[i]**2).any(): continue
        picked.append(i); PP = np.vstack([PP, P[i][None]])
    return np.array(picked, np.int64)
def apply_locks(o, P0, N, base, mx, regions, W, names, seed=1, ring=0.3, amp=1.0):
    """Base envelope displacement + feather-lock tips modelled into the outline (no extra triangles):
    spaced tip vertices pushed out along the normal and back along the region flow; 1-ring lifted a little.
    regions: {vgroup: (flow xyz, lock size)}. Returns number of locks."""
    me = o.data; E = edges(me); n = len(P0)
    score = np.zeros(n, np.float32); size = np.full(n, 0.1, np.float32); flow = np.zeros((n, 3), np.float32)
    for g, (fl, sz) in regions.items():
        w = W[:, names.index(g)]; better = w > score
        score[better] = w[better]; size[better] = sz; flow[better] = fl
    P = P0 + N * base[:, None]
    tips = pick_spaced(P, np.where(score > 0.3, score, 0), 0.55 * size, seed)
    nbr = [[] for _ in range(n)]
    for a, b in E: nbr[a].append(b); nbr[b].append(a)
    off = np.zeros((n, 3), np.float32)
    for i in tips:
        f = flow[i] - N[i] * (flow[i] @ N[i]); f /= (np.linalg.norm(f) + 1e-9)
        a = (max(mx[i] - base[i], 0) * 0.8 + 0.25 * size[i]) * score[i] * amp; b = 0.45 * size[i] * score[i] * amp
        off[i] += N[i] * a + f * b
        for j in nbr[i]: off[j] += N[j] * a * ring
    P = P + off; assert not np.isnan(P).any(); set_co(me, P); return len(tips)
def build_wing(src_name, n_ang=20, rings=(0.36, 0.7, 1.0)):
    """Low-poly polar rebuild of a wing plate in the source's LOCAL space: outline = farthest boundary hit per angle
    from the hinge (origin), camber z and UVs projected from the source mesh (so WingTexB maps exactly)."""
    s = bpy.data.objects[src_name]; sm = s.data; bm = bmesh.new(); bm.from_mesh(sm)
    seg = np.array([[e.verts[0].co[:2], e.verts[1].co[:2]] for e in bm.edges if e.is_boundary]); bm.free()
    SP = co(sm); ang = np.arctan2(SP[:, 1], SP[:, 0]); r = np.hypot(SP[:, 0], SP[:, 1])
    far = r > 0.25 * r.max(); a0, a1 = ang[far].min(), ang[far].max()
    def R_at(t):
        d = np.array([math.cos(t), math.sin(t)]); best = 0.0
        for p, q in seg:
            e = q - p; den = d[0] * (-e[1]) + d[1] * e[0]
            if abs(den) < 1e-12: continue
            s_ = (p[0] * (-e[1]) + p[1] * e[0]) / den; u = (d[0] * p[1] - d[1] * p[0]) / den
            if -1e-6 <= u <= 1 + 1e-6 and s_ > best: best = s_
        return best
    th = np.linspace(a0 + 1e-4, a1 - 1e-4, n_ang); RR = np.array([R_at(t) for t in th]) * 0.999
    V = [(0.0, 0.0)]; F = []
    for k, t in enumerate(rings):
        for j in range(n_ang): V.append((RR[j] * t * math.cos(th[j]), RR[j] * t * math.sin(th[j])))
    idx = lambda k, j: 1 + k * n_ang + j
    for j in range(n_ang - 1):
        F.append((0, idx(0, j), idx(0, j + 1)))
        for k in range(len(rings) - 1): F.append((idx(k, j), idx(k + 1, j), idx(k + 1, j + 1), idx(k, j + 1)))
    T = tris(sm); bvh = BVHTree.FromPolygons(SP.tolist(), T.tolist())
    uvs = np.zeros(len(sm.loops) * 2, np.float32); sm.uv_layers[0].data.foreach_get("uv", uvs); uvs = uvs.reshape(-1, 2)
    lvi = np.zeros(len(sm.loops), np.int32); sm.loops.foreach_get("vertex_index", lvi)
    vuv = np.zeros((len(SP), 2), np.float32); vuv[lvi] = uvs            # wing UVs have no seams (single island)
    P3, UV = [], []
    for (x, y) in V:
        h = bvh.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1)), 5.0)
        if h[0] is None: h = bvh.find_nearest(Vector((x, y, 0.0)))
        loc, fi = h[0], h[2]; t3 = T[fi]; b = poly_3d_calc([Vector(SP[j]) for j in t3], loc)
        P3.append((x, y, loc.z)); UV.append(b[0] * vuv[t3[0]] + b[1] * vuv[t3[1]] + b[2] * vuv[t3[2]])
    me = bpy.data.meshes.new("tmp"); me.from_pydata(P3, [], F); me.update()
    snz = np.zeros(len(sm.polygons) * 3, np.float32); sm.polygons.foreach_get("normal", snz)
    nz = np.zeros(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", nz)
    if np.sign(snz.reshape(-1, 3)[:, 2].mean()) != np.sign(nz.reshape(-1, 3)[:, 2].mean()): me.flip_normals()
    l2 = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", l2)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(UV, np.float32)[l2].ravel())
    for p in me.polygons: p.use_smooth = True
    remove("GAME_" + src_name); o = s.copy(); o.data = me; o.name = "GAME_" + src_name; me.name = o.name
    for m in list(o.modifiers): o.modifiers.remove(m)
    for c in list(o.users_collection): c.objects.unlink(o)
    gcol().objects.link(o); o.animation_data_clear()
    for g in list(o.vertex_groups): o.vertex_groups.remove(g)
    return o
def imp_frame(c, up, view, H, res):
    """Ortho impostor frame: camera at c+view looking -view, image up = up. Returns (right, up, back, W)."""
    b = np.asarray(view, float); b /= np.linalg.norm(b); u = np.asarray(up, float); u -= b * (u @ b); u /= np.linalg.norm(u)
    r = np.cross(u, b); return r, u, b, H * res[0] / res[1]
def render_impostor(target, c, up, view, H, res, path):
    """Transparent ortho render of `target` only (scene lights kept) -> PNG at path."""
    sc = bpy.context.scene; r, u, b, W = imp_frame(c, up, view, H, res)
    cam = bpy.data.objects.get("LP_ImpCam")
    if not cam: cam = bpy.data.objects.new("LP_ImpCam", bpy.data.cameras.new("LP_ImpCam")); sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = H; cam.data.clip_end = 20
    M = Matrix(np.column_stack([r, u, b]).tolist()).to_4x4(); M.translation = Vector(np.asarray(c) + b * 5.0); cam.matrix_world = M
    keep = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.film_transparent, sc.render.filepath)
    hid = [o for o in sc.objects if o.type in ("MESH", "CURVES", "CURVE") and not o.hide_render and o.name != target]
    for o in hid: o.hide_render = True
    try:
        sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
        sc.render.film_transparent = True; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    finally:
        for o in hid: o.hide_render = False
        sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.render.film_transparent, sc.render.filepath = keep
    return W
def card_quads(c, r, u, W, H, slot, rot_axis=None, angles=(0.0,), mirror_x=False, segs=1):
    """Card planes (verts, faces, uvs) for an impostor; slot = (x0, x1) in 0..1 atlas u. Crossed copies about rot_axis."""
    V, F, UV = [], [], []
    for a in angles:
        rr = np.asarray(r, float)
        if a: rr = np.array(Matrix.Rotation(a, 3, Vector(rot_axis)) @ Vector(rr))
        for k in range(segs + 1):
            y = -H / 2 + H * k / segs
            for sx in (-0.5, 0.5):
                p = np.asarray(c) + rr * W * sx + np.asarray(u) * y
                if mirror_x: p = p * np.array([-1, 1, 1])
                V.append(p); UV.append((slot[0] + (sx + 0.5) * (slot[1] - slot[0]), k / segs))
        b0 = len(V) - 2 * (segs + 1)
        for k in range(segs):
            f = (b0 + 2*k, b0 + 2*k + 1, b0 + 2*k + 3, b0 + 2*k + 2); F.append(f[::-1] if mirror_x else f)
    return V, F, UV
# ---------- UV seams: bone segments + hidden-side cuts ----------
SEG = {"neck": ["neck", "neck_1", "neck_2", "head"], "torso": ["chest", "spine", "hips"], "tail": ["tail_0", "tail_1", "tail_2", "tail_3", "tail_4"],
       "FL": ["leg_FL", "leg_FL_knee", "leg_FL_paw"], "FR": ["leg_FR", "leg_FR_knee", "leg_FR_paw"],
       "HL": ["leg_HL", "leg_HL_knee", "leg_HL_paw"], "HR": ["leg_HR", "leg_HR_knee", "leg_HR_paw"]}
def face_segments(o, it=6):
    """Face label per SEG group: group weight fields smoothed on the mesh, argmax per face, small fragments merged."""
    me = o.data; W, names = read_weights(o); E = edges(me); keys = list(SEG)
    G = np.stack([sum(W[:, names.index(b)] for b in SEG[k] if b in names) for k in keys], 1)
    G = smooth(E, G, it, 0.5); lab = np.zeros(len(me.polygons), np.int32)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    for f in bm.faces: lab[f.index] = int(np.argmax(G[[v.index for v in f.verts]].mean(0)))
    for _ in range(3):   # keep the largest component per label; others join their most common neighbour label
        seen = np.zeros(len(lab), bool)
        comps = []
        for f in bm.faces:
            if seen[f.index]: continue
            st = [f]; seen[f.index] = True; comp = []
            while st:
                g = st.pop(); comp.append(g.index)
                for e in g.edges:
                    for h in e.link_faces:
                        if not seen[h.index] and lab[h.index] == lab[f.index]: seen[h.index] = True; st.append(h)
            comps.append((lab[f.index], comp))
        big = {}
        for l, c in comps:
            if len(c) > len(big.get(l, [])): big[l] = c
        for l, c in comps:
            if c is big[l]: continue
            nb = [lab[h.index] for i in c for e in bm.faces[i].edges for h in e.link_faces if lab[h.index] != l]
            if nb: lab[c] = np.bincount(nb).argmax()
    bm.free(); return lab, keys
def dijkstra(bm, sources, targets, cost_v, allowed):
    """Shortest edge path (verts) from any source to any target; edge cost = length * mean vertex cost; allowed vert mask."""
    dist = {s: 0.0 for s in sources}; prev = {}; pq = [(0.0, s) for s in sources]; heapq.heapify(pq); tg = set(targets)
    while pq:
        d, i = heapq.heappop(pq)
        if d > dist.get(i, 1e18): continue
        if i in tg:
            path = [i]
            while path[-1] in prev: path.append(prev[path[-1]])
            return path
        v = bm.verts[i]
        for e in v.link_edges:
            j = e.other_vert(v).index
            if not allowed[j]: continue
            nd = d + e.calc_length() * 0.5 * (cost_v[i] + cost_v[j])
            if nd < dist.get(j, 1e18): dist[j] = nd; prev[j] = i; heapq.heappush(pq, (nd, j))
    return []
def mark_path(bm, path):
    for a, b in zip(path[:-1], path[1:]):
        e = bm.edges.get((bm.verts[a], bm.verts[b]))
        if e: e.seam = True
def uv_islands(bm):
    """Face island ids from UV connectivity (shared edge with matching UVs at both ends)."""
    uv = bm.loops.layers.uv.active; parent = list(range(len(bm.faces)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for e in bm.edges:
        if len(e.link_loops) != 2: continue
        l1, l2 = e.link_loops   # l2 runs opposite: l1.vert == l2.next.vert
        if (l1[uv].uv - l2.link_loop_next[uv].uv).length < 1e-5 and (l1.link_loop_next[uv].uv - l2[uv].uv).length < 1e-5:
            a, b = find(l1.face.index), find(l2.face.index)
            if a != b: parent[a] = b
    return np.array([find(i) for i in range(len(bm.faces))])
def scale_islands(o, dens_face):
    """Scale every UV island so its texel density = dens (mean of its faces) x global; islands stay in place (pack after)."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); uv = bm.loops.layers.uv.active
    isl = uv_islands(bm); out = {}
    for k in np.unique(isl):
        fs = [bm.faces[i] for i in np.nonzero(isl == k)[0]]
        a3 = sum(f.calc_area() for f in fs); auv = 0.0; cen = Vector((0, 0))
        for f in fs:
            p = [l[uv].uv for l in f.loops]
            for j in range(1, len(p) - 1): auv += abs((p[j] - p[0]).cross(p[j + 1] - p[0])) * 0.5
            cen += sum(p, Vector((0, 0))) / len(p)
        cen /= len(fs); s = math.sqrt(a3 / max(auv, 1e-12)) * float(np.mean(dens_face[[f.index for f in fs]]))
        for f in fs:
            for l in f.loops: l[uv].uv = cen + (l[uv].uv - cen) * s
        out[int(k)] = len(fs)
    bm.to_mesh(o.data); bm.free(); return len(out)
def kit_sel(o, mask):
    me = o.data; bpy.ops.object.mode_set(mode="OBJECT"); mask = np.asarray(mask, bool); me.polygons.foreach_set("select", mask)
    lv = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt)
    v = np.zeros(len(me.vertices), bool); v[lv[np.repeat(mask, lt)]] = True; me.vertices.foreach_set("select", v)
    e = edges(me); me.edges.foreach_set("select", v[e[:, 0]] & v[e[:, 1]]); me.update(); bpy.ops.object.mode_set(mode="EDIT")
def view3d_ctx(o):
    area = [a for a in bpy.context.window.screen.areas if a.type == "VIEW_3D"][0]
    return dict(area=area, region=[r for r in area.regions if r.type == "WINDOW"][0], active_object=o, object=o, edit_object=o)
def face_parts(o):
    pa = np.zeros(len(o.data.polygons), np.int32); o.data.attributes["part"].data.foreach_get("value", pa); return pa
def stretch_report(o, groups):
    """Per-face (uv area / 3d area) normalised by its group's median -> p10/p90 per group (1.0 = uniform density)."""
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); uv = bm.loops.layers.uv.active
    r = np.zeros(len(bm.faces))
    for f in bm.faces:
        p = [l[uv].uv for l in f.loops]; a = sum(abs((p[j] - p[0]).cross(p[j + 1] - p[0])) * 0.5 for j in range(1, len(p) - 1))
        r[f.index] = a / max(f.calc_area(), 1e-12)
    bm.free(); out = {}
    for g in np.unique(groups):
        x = r[groups == g]; x = x / np.median(x); out[str(g)] = np.percentile(x, [10, 90]).round(2).tolist()
    return out, r
def dilate(rgb, m, it=32):
    rgb = rgb.copy(); m = m.astype(np.float32).copy()
    for _ in range(it):
        s = np.zeros_like(rgb); k = np.zeros_like(m)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            s += np.roll(rgb * m[..., None], (dy, dx), (0, 1)); k += np.roll(m, (dy, dx), (0, 1))
        fill = (m == 0) & (k > 0)
        if not fill.any(): break
        rgb[fill] = s[fill] / k[fill][:, None]; m[fill] = 1.0
    return rgb
def lin2srgb(x):
    x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)
def composite_albedo(p):
    """Hand-painted albedo = baked colour x soft AO x top-down light (high normals) x feather root->tip value + tip rim."""
    B = {k: np.load(os.path.join(LP_DIR, f"bake_{k}.npy")) for k in ("col", "nrm", "tip", "ao")}
    col = B["col"][..., :3]; m = B["col"][..., 3] > 0.5
    n = B["nrm"][..., :3] * 2 - 1; n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
    L = np.array(p["light"]); L = L / np.linalg.norm(L)
    lam = np.clip((n * L).sum(-1), 0, 1); top = np.clip(n[..., 2] * 0.5 + 0.5, 0, 1)
    ao = B["ao"][..., 0]; ao = np.where(B["ao"][..., 3] > 0.5, ao, 1.0); tip = B["tip"][..., 0]
    sh = (1 - p["ao"] + p["ao"] * ao) * (1 - p["lam"] + p["lam"] * lam) * (1 - p["top"] + p["top"] * top)
    sh = sh * (1 - p["root"] + p["root"] * np.clip(tip * 1.5, 0, 1)) * p["gain"]
    out = col * sh[..., None] + (tip ** 2 * p["rim"])[..., None] * np.array(p["rim_col"])
    out = dilate(np.clip(out, 0, 1), m, 40)
    return out, m
def rot_world(rig, bone, axis, deg):
    pb = rig.pose.bones[bone]; M = pb.matrix.copy(); piv = M.translation.copy()
    pb.matrix = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-piv) @ M
    bpy.context.view_layer.update()
def pose_rest(rig):
    if rig.animation_data: rig.animation_data.action = None
    for pb in rig.pose.bones: pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
def pose_test(rig, name):
    pose_rest(rig)
    if name == "yaw":
        for b, ax, d in (("neck", "X", -12), ("neck_1", "Z", 12), ("neck_2", "Z", 12), ("head", "Z", 20), ("head", "X", -10)): rot_world(rig, b, ax, d)
    elif name == "crouch":
        for s in "LR":
            for b, d in (("leg_F%s" % s, 25), ("leg_F%s_knee" % s, -50), ("leg_F%s_paw" % s, 25), ("leg_H%s" % s, -25), ("leg_H%s_knee" % s, 45), ("leg_H%s_paw" % s, -20)):
                rot_world(rig, b, "X", d)
    elif name == "folded":
        ad = rig.animation_data or rig.animation_data_create(); a = bpy.data.actions["pose_wings_folded"]; ad.action = a
        if hasattr(ad, "action_slot") and len(a.slots): ad.action_slot = a.slots[0]
        bpy.context.scene.frame_set(bpy.context.scene.frame_current)
def hide_source(on=True):
    """GAME-only renders: hide every non-GAME renderable except the ground (on) / restore (off)."""
    g = gcol()
    if on:
        hid = [o.name for o in bpy.context.scene.objects if o.type in ("MESH", "CURVES", "CURVE") and not o.hide_render
               and g not in o.users_collection and o.name != "Ground"]
        for n in hid: bpy.data.objects[n].hide_render = True
        g.hide_render = False; bpy.data.texts.get("lp_hidden") or bpy.data.texts.new("lp_hidden")
        bpy.data.texts["lp_hidden"].from_string("\n".join(hid)); return len(hid)
    for n in bpy.data.texts["lp_hidden"].as_string().split("\n"):
        if n in bpy.data.objects: bpy.data.objects[n].hide_render = False
    g.hide_render = True; return 0
