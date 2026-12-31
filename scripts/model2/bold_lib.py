"""bold_lib.py - tools for the three bold Kit concepts (scripts/model2/bold.py). numpy + Blender only.
Smooth bodies come from blended round shapes (signed distance -> openvdb -> decimate), feathers are real little leaf meshes laid on that body,
everything is painted straight into the game's own textures. Right side = +x = bones ending in R; mirror() makes the other half."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

RIG = "KitChampionRig"
BONES = [b.name for b in bpy.data.objects[RIG].data.bones]; BI = {n: i for i, n in enumerate(BONES)}
def swapname(n):
    if n.startswith("leg_") : return n[:5] + {"L": "R", "R": "L"}[n[5]] + n[6:]
    return n[:-1] + {"L": "R", "R": "L"}[n[-1]] if n[-2:] in ("_L", "_R") else n
SWAP = np.array([BI[swapname(n)] for n in BONES])
A = lambda *a: np.array(a, float)
def nz(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def lerp(a, b, t): return a + (b - a) * t
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def hexc(h): h = h.lstrip("#"); return A(*[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def curve(pts, t):
    """Catmull-Rom through pts, t in 0..1 (array)."""
    p = np.asarray(pts, float); n = len(p) - 1; t = np.clip(np.atleast_1d(np.asarray(t, float)), 0, 1) * n; i = np.minimum(t.astype(int), n - 1); f = (t - i)[:, None]
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
def bw(**k):
    w = np.zeros(len(BONES))
    for n, v in k.items(): w[BI[n]] = v
    return w / w.sum()

# ------------------------------------------------------------------ mesh collector
class Bag:
    def __init__(s): s.V, s.N, s.UV, s.W, s.F, s.M, s.n, s.log = [], [], [], [], [], [], 0, {}
    def add(s, V, F, UV, N, W, mat=0, mirror=False, tag="x"):
        V = np.asarray(V, float); W = np.asarray(W, float); W = np.tile(W, (len(V), 1)) if W.ndim == 1 else W
        N = nz(N); UV = np.asarray(UV, float)
        s.V.append(V); s.N.append(N); s.UV.append(UV); s.W.append(W); s.F += [tuple(int(i) + s.n for i in f) for f in F]; s.M += [mat] * len(F); s.n += len(V)
        s.log[tag] = s.log.get(tag, 0) + sum(len(f) - 2 for f in F)
        if mirror: s.add(V * A(-1, 1, 1), [f[::-1] for f in F], UV, N * A(-1, 1, 1), W[:, SWAP], mat, False, tag)
    def mesh(s, name, mats):
        me = bpy.data.meshes.new(name); V = np.vstack(s.V); me.from_pydata(V.tolist(), [], s.F); me.update()
        for m in mats: me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set("material_index", s.M); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        uv = np.vstack(s.UV); li = np.zeros(len(me.loops), int); me.loops.foreach_get("vertex_index", li); l = me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", uv[li].ravel().astype(np.float32))
        me.normals_split_custom_set_from_vertices(np.vstack(s.N).tolist()); return me
    def weights(s, o):
        W = np.vstack(s.W).copy(); o.vertex_groups.clear(); k = np.argsort(-W, axis=1)[:, 4:]; np.put_along_axis(W, k, 0, 1); W[W < 0.02] = 0; W /= W.sum(1, keepdims=True)
        for j, n in enumerate(BONES):
            v = np.nonzero(W[:, j])[0]
            if len(v):
                g = o.vertex_groups.new(name=n)
                for i in v: g.add([int(i)], float(W[i, j]), "REPLACE")
    def tris(s): return sum(len(f) - 2 for f in s.F)

# ------------------------------------------------------------------ smooth bodies
def rc(a, b, ra, rb, bone, k=0.08): return ("c", A(*a), A(*b), ra, rb, bone, k)
def el(c, r, bone, k=0.08, pitch=0.0): return ("e", A(*c), A(*r), math.radians(pitch), None, bone, k)
def sym(prims):
    out = []
    for p in prims:
        out.append(p); q = list(p); m = A(-1, 1, 1)
        if abs(p[1][0]) < 1e-6 and (p[0] == "e" or abs(p[2][0]) < 1e-6): continue
        q[1] = p[1] * m
        if p[0] == "c": q[2] = p[2] * m
        q[5] = swapname(p[5]); out.append(tuple(q))
    return out
def pdist(p, P):
    if p[0] == "c":
        _, a, b, ra, rb, _, _ = p; d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[:, None] * d, axis=1) - lerp(ra, rb, t)
    _, c, r, pt, _, _, _ = p; q = P - c; y = q[:, 1] * math.cos(pt) + q[:, 2] * math.sin(pt); z = -q[:, 1] * math.sin(pt) + q[:, 2] * math.cos(pt); q = np.stack([q[:, 0], y, z], 1)
    k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def sdf(prims, P):
    d = None
    for p in prims:
        e = pdist(p, P); k = p[6]
        if d is None: d = e; continue
        h = np.clip(0.5 + 0.5 * (d - e) / k, 0, 1); d = lerp(d, e, h) - k * h * (1 - h)
    return d

class Skin:
    """Body surface: V, F (triangles), N, W (per vertex), bvh; after unwrap() also uv per corner."""
    def __init__(s, prims, tris, voxel=0.028, tau=0.045, post=None, smooth=2):
        import openvdb
        prims = sym(prims); lo = np.min([np.minimum(p[1], p[2] if p[0] == "c" else p[1]) - (max(p[3], p[4]) if p[0] == "c" else p[2].max()) for p in prims], 0) - 0.12; hi = np.max([np.maximum(p[1], p[2] if p[0] == "c" else p[1]) + (max(p[3], p[4]) if p[0] == "c" else p[2].max()) for p in prims], 0) + 0.12
        lo[0] = -max(-lo[0], hi[0]); hi[0] = -lo[0]; n = np.ceil((hi - lo) / voxel).astype(int); g = [lo[i] + np.arange(n[i]) * voxel for i in range(3)]; P = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3)
        d = np.concatenate([sdf(prims, q) for q in np.array_split(P, 8)]);
        if post: d = post(P, d)
        gr = openvdb.FloatGrid(background=1.0); gr.copyFromArray(d.reshape(n).astype(np.float32)); pts, quads = gr.convertToQuads(isovalue=0.0); V = lo + np.asarray(pts, float) * voxel
        me = bpy.data.meshes.new("tmp"); me.from_pydata(V.tolist(), [], np.asarray(quads).tolist()); me.update(); o = bpy.data.objects.new("tmp", me); bpy.context.scene.collection.objects.link(o)
        if smooth: m = o.modifiers.new("s", "SMOOTH"); m.iterations = smooth; m.factor = 0.5
        m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, tris / (2 * len(quads))); o.modifiers.new("t", "TRIANGULATE")
        e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); s.V = np.array([v.co for v in e.vertices]); s.F = np.array([p.vertices[:] for p in e.polygons])
        bpy.data.objects.remove(o); t = s.V[s.F]; vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()
        if vol < 0: s.F = s.F[:, ::-1]
        fn = np.cross(s.V[s.F[:, 1]] - s.V[s.F[:, 0]], s.V[s.F[:, 2]] - s.V[s.F[:, 0]]); s.N = np.zeros_like(s.V)
        for i in range(3): np.add.at(s.N, s.F[:, i], fn)
        s.N = nz(s.N); s.bvh = BVHTree.FromPolygons(s.V.tolist(), s.F.tolist())
        W = np.zeros((len(s.V), len(BONES)))
        for p in prims: W[:, BI[p[5]]] += np.exp(-np.maximum(pdist(p, s.V) + 0.02, -0.1) / tau)
        W /= np.maximum(W.sum(1, keepdims=True), 1e-12); E = np.vstack([s.F[:, [0, 1]], s.F[:, [1, 2]], s.F[:, [2, 0]]])
        for _ in range(3):
            acc = W.copy(); cnt = np.ones(len(W)); np.add.at(acc, E[:, 0], W[E[:, 1]]); np.add.at(cnt, E[:, 0], 1); W = acc / cnt[:, None]
        s.W = W
    def unwrap(s, rect):
        me = bpy.data.meshes.new("uv"); me.from_pydata(s.V.tolist(), [], s.F.tolist()); me.update(); o = bpy.data.objects.new("uv", me); bpy.context.scene.collection.objects.link(o)
        for q in bpy.context.view_layer.objects: q.select_set(False)
        o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=0.006, area_weight=0.6); bpy.ops.object.mode_set(mode="OBJECT")
        uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2); bpy.data.objects.remove(o)
        x0, y0, x1, y1 = rect; lo = uv.reshape(-1, 2).min(0); hi = uv.reshape(-1, 2).max(0); s.uv = (uv - lo) / (hi - lo) * A(x1 - x0, y1 - y0) + A(x0, y0)
    def put(s, bag, tag="skin"):
        key = np.round(np.hstack([s.F.reshape(-1, 1), s.uv.reshape(-1, 2) * 8192]), 1); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = s.F.reshape(-1)[first]
        bag.add(s.V[vi], inv.reshape(-1, 3), s.uv.reshape(-1, 2)[first], s.N[vi], s.W[vi], tag=tag)
    def hit(s, o, d):
        h = s.bvh.ray_cast(Vector(o), Vector(d)); return s._at(h)
    def near(s, p): return s._at(s.bvh.find_nearest(Vector(p)))
    def _at(s, h):
        if h[0] is None: return None
        f = s.F[h[2]]; p = np.array(h[0]); w = 1 / (np.linalg.norm(s.V[f] - p, axis=1) + 1e-3); w /= w.sum(); return p, nz(w @ s.N[f]), w @ s.W[f]

# ------------------------------------------------------------------ feathers, tubes
PROF = {"leaf": ([0, .28, .58, .84, 1], [.5, 1, .95, .55, 0]), "round": ([0, .3, .62, .88, 1], [.55, .95, 1, .72, 0]), "blade": ([0, .3, .65, .88, 1], [.55, .9, 1, .7, 0]), "lite": ([0, .45, .8, 1], [.6, 1, .66, 0]), "tuft": ([0, .4, 1], [.7, 1, 0]), "lock": ([0, .22, .5, .78, 1], [.7, 1, .8, .42, 0])}
def feather(bag, root, d, n, L, W, sp, w, curl=0.12, camber=0.14, prof="lite", side=0.0, mat=0, mirror=True, tag="feathers", inset=0.015, soft=0.55, flat=None):
    """sp = uv rectangle of the painted feather. side bends the feather sideways (+ = towards its own right)."""
    d = nz(d); n = nz(np.asarray(n, float) - d * (np.asarray(n, float) @ d)); r = np.cross(d, n); vs, ws = PROF[prof]; V, UV, N = [], [], []; x0, y0, x1, y1 = sp; root = np.asarray(root, float) - n * inset
    for v, wd in zip(vs, ws):
        c = root + d * L * v - n * curl * L * v * v + r * side * L * v * v; h = wd * W / 2; dn = nz(n + d * 1.3 * curl * v)
        if wd == 0: V.append(c); UV.append(((x0 + x1) / 2, y1)); N.append(dn); continue
        for q in (-1, 0, 1): V.append(c + r * q * h - n * (camber * W * wd * abs(q))); UV.append((lerp(x0, x1, (q + 1) / 2), lerp(y0, y1, v))); N.append(dn + r * q * soft)
    F = []; m = len(vs) - 1
    for i in range(m - 1):
        a = 3 * i
        for q in (0, 1): F.append((a + q, a + q + 1, a + q + 4, a + q + 3))
    a = 3 * (m - 1); F += [(a, a + 1, a + 3), (a + 1, a + 2, a + 3)]
    fn = np.cross(V[F[0][1]] - V[F[0][0]], V[F[0][3]] - V[F[0][0]]) if len(F[0]) == 4 else n
    if fn @ n < 0: F = [f[::-1] for f in F]
    if flat is not None: N = [lerp(nz(q), flat, 0.5) for q in N]
    bag.add(V, F, UV, N, w, mat, mirror, tag)

def tube(bag, pts, rad, sp, w, seg=6, mirror=False, tag="tubes", up=(0, 0, 1), cap=True, mat=0, side=None):
    """Round bar through pts; rad = radius or (side, up) pairs; the painted rectangle wraps once around it."""
    pts = np.asarray(pts, float); n = len(pts); t = nz(np.gradient(pts, axis=0)); V, N, UV = [], [], []; x0, y0, x1, y1 = sp
    for i in range(n):
        a = nz(np.cross(t[i], np.asarray(up, float))) if side is None else np.asarray(side, float); b = np.cross(a, t[i]); r = rad[i]; r = (r, r) if np.isscalar(r) else r
        for j in range(seg + 1):
            q = 2 * math.pi * j / seg - math.pi / 2; o = a * math.cos(q) * r[0] + b * math.sin(q) * r[1]; V.append(pts[i] + o); N.append(a * math.cos(q) * r[1] + b * math.sin(q) * r[0]); UV.append((lerp(x0, x1, j / seg), lerp(y0, y1, i / (n - 1))))
    F = [(i * (seg + 1) + j, i * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j + 1, (i + 1) * (seg + 1) + j) for i in range(n - 1) for j in range(seg)]
    if np.isscalar(rad[-1]) and rad[-1] < 1e-4 or not np.isscalar(rad[-1]) and max(rad[-1]) < 1e-4: F = F[:-seg] + [f[:3] for f in F[-seg:]]
    elif cap: V.append(pts[-1] + t[-1] * (np.max(rad[-1]) * 0.5)); N.append(t[-1]); UV.append(((x0 + x1) / 2, y1)); a = (n - 1) * (seg + 1); F += [(a + j, a + j + 1, len(V) - 1) for j in range(seg)]
    f = F[0]; fn = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
    if fn @ (N[f[0]] + N[f[1]]) < 0: F = [g[::-1] for g in F]
    w = np.asarray(w, float); w = np.vstack([np.repeat(w, seg + 1, 0), w[-1:]])[:len(V)] if w.ndim == 2 else w
    bag.add(V, F, UV, N, w, mat, mirror, tag)

def rows(bag, skin, axis, specs, rng, W=None, tag="feathers", R=1.6, side0=(1, 0, 0)):
    """Rings of overlapping feathers around an axis curve. Angles from the top (0) to the belly (180), one side, mirrored.
    spec: t (place on the axis), n (feathers per side), a (from, to), L, W, lift, curl, sp (rectangle or list), prof, down (pull towards the ground), mid (a feather on the middle line), sp2 (another picture for the front and belly half), short (length factor there)."""
    X = A(*side0)
    for k, s in enumerate(specs):
        c, c2, c0 = curve(axis, s["t"])[0], curve(axis, s["t"] + 0.01)[0], curve(axis, s["t"] - 0.01)[0]; T = nz(c2 - c0); U = nz(np.cross(X, T)); U = U if U[2] > -0.2 and (abs(U[2]) > 0.2 or U[1] < 0) else -U
        if s.get("U") is not None: U = nz(A(*s["U"])); U = nz(U - T * (U @ T))
        a0, a1 = s["a"]; n = s["n"]; st = (a1 - a0) / max(n - (0.5 if s.get("mid", k % 2) else 0), 1); first = a0 if s.get("mid", k % 2) and a0 == 0 else a0 + st * 0.5
        for i in range(n):
            a = math.radians(first + i * st); D = U * math.cos(a) + X * math.sin(a); h = skin.hit(c + D * R, -D)
            if h is None: continue
            p, nr, w = h; mid = abs(a) < 1e-3; f = T + A(0, 0, -1) * s.get("down", 0) * abs(math.sin(a)) + D * s.get("out", 0); f = nz(f - nr * (f @ nr)); j = 0 if mid else rng.uniform(-1, 1); f = nz(f + np.cross(f, nr) * j * s.get("jit", 0.10)); lf = s.get("lift", 0.15); d = nz(f + nr * lf)
            q = i / max(n - 1, 1); g = lambda x: lerp(x[0], x[1], q) if isinstance(x, tuple) else x; sp = s["sp"]; sp = sp[int(rng.integers(len(sp)))] if isinstance(sp, list) else sp
            if s.get("sp2") and abs(a) > 1.6: sp = s["sp2"]
            if mid: p = p * A(0, 1, 1); d = nz(d * A(0, 1, 1)); nr = nz(nr * A(0, 1, 1))
            feather(bag, p, d, nz(nr + d * -lf), g(s["L"]) * (1 + 0.10 * j) * (s.get("short", 1) if abs(a) > 1.6 else 1), g(s["W"]), sp, W if W is not None else w, s.get("curl", 0.12), s.get("camber", 0.14), s.get("prof", "lite"), mirror=not mid, tag=s.get("tag", tag), soft=s.get("soft", 0.5))

# ------------------------------------------------------------------ painting
def raster(uv, attrs, W, H):
    """uv (n,3,2) in 0..1; attrs list of (n,3,k). Returns flat pixel ids, values."""
    ids, out = [], [[] for _ in attrs]; P = uv * A(W, H) - 0.5
    for t in range(len(P)):
        a, b, c = P[t]; x0, y0 = np.floor(P[t].min(0)).astype(int); x1, y1 = np.ceil(P[t].max(0)).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); X = X.ravel(); Y = Y.ravel(); D = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(D) < 1e-9: continue
        u = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / D; v = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / D; m = 0.75 / max(1.0, math.sqrt(abs(D))) + 0.02; k = (u >= -m) & (v >= -m) & (u + v <= 1 + m)
        if not k.any(): continue
        u, v = np.clip(u[k], 0, 1), np.clip(v[k], 0, 1); B = np.stack([1 - u - v, u, v], 1); ids.append(Y[k] * W + X[k])
        for i, at in enumerate(attrs): out[i].append(B @ at[t])
    ids = np.concatenate(ids); _, first = np.unique(ids, return_index=True); return ids[first], [np.concatenate(o)[first] for o in out]
def gutter(img, mask, n=8):
    for _ in range(n):
        acc = np.zeros_like(img); cnt = np.zeros(mask.shape)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)): r = np.roll(mask, (dy, dx), (0, 1)); acc += np.roll(img, (dy, dx), (0, 1)) * r[..., None]; cnt += r
        new = ~mask & (cnt > 0); img[new] = acc[new] / cnt[new][:, None]; mask = mask | new
    return img
def noise3(P, f, seed=0):
    r = np.random.default_rng(seed); o = np.zeros(len(P))
    for i in range(5): k = r.normal(size=3) * f; o += np.sin(P @ k + r.uniform(0, 6.28))
    return o / 5
def paint_skin(img, skins, fn, flow, order, size, rng, spacing=0.075, S=2048):
    """Lays painted feathers on the body skin, rear ones first. fn(p, n, W) -> dict(base, tip, amt); size(p) -> feather length."""
    for sk in skins:
        tri = sk.V[sk.F]; ids, (P, N, W) = raster(sk.uv, [tri, sk.N[sk.F], sk.W[sk.F]], S, S); N = nz(N); base = fn(P, N, W); col = base["base"] * np.where(base["skip"] > .5, 1, .86)[:, None] if "skip" in base else base["base"] * 0.86
        ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1); n = int(ar.sum() / 2 / spacing ** 2 * 6); f = rng.choice(len(tri), n, p=ar / ar.sum()); b = rng.dirichlet((1, 1, 1), n); R = np.einsum("ij,ijk->ik", b, tri[f]); RN = nz(np.einsum("ij,ijk->ik", b, sk.N[sk.F[f]])); RW = np.einsum("ij,ijk->ik", b, sk.W[sk.F[f]]); keep = []; cells = {}; LN = size(R)
        for i in range(n):
            sp = spacing * LN[i] / 0.15; c = tuple((R[i] / 0.05).astype(int)); q = int(sp / 0.05) + 1; ok = True
            for dx in range(-q, q + 1):
                for dy in range(-q, q + 1):
                    for dz in range(-q, q + 1):
                        for j in cells.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                            if ((R[i] - R[j]) ** 2).sum() < sp * sp: ok = False
            if ok: keep.append(i); cells.setdefault(c, []).append(i)
        keep = np.array(keep); R, RN, RW, LN = R[keep], RN[keep], RW[keep], LN[keep]; fl = flow(R, RN); fl = nz(fl - RN * np.einsum("ij,ij->i", fl, RN)[:, None]); st = fn(R, RN, RW)
        cs = 0.12; ck = np.floor(P / cs).astype(int); ck -= ck.min(0) - 1; dim = ck.max(0) + 2; key = ck[:, 0] * dim[1] * dim[2] + ck[:, 1] * dim[2] + ck[:, 2]; so = np.argsort(key); sk_ = key[so]; mn = np.floor(P / cs).astype(int).min(0) - 1
        for i in np.argsort(order(R)):
            L, r, f_, nn = LN[i], R[i], fl[i], RN[i]; s_ = np.cross(nn, f_); q = np.floor((r + f_ * L * 0.5) / cs).astype(int) - mn; g = []; m = int(L / cs) + 1
            for dx in range(-m, m + 1):
                for dy in range(-m, m + 1):
                    a = (q[0] + dx) * dim[1] * dim[2] + (q[1] + dy) * dim[2] + q[2]; lo, hi = np.searchsorted(sk_, (a - m, a + m + 1)); g.append(so[lo:hi])
            g = np.concatenate(g)
            if not len(g): continue
            if "skip" in st and st["skip"][i] > .5: continue
            d = P[g] - r; k = (N[g] @ nn > 0.25) & (np.abs(d @ nn) < L * 0.6); g, d = g[k], d[k]; u = (d @ f_) / L; v = (d @ s_) / (L * 0.36); wd = np.sqrt(np.clip(u + 0.05, 0, 1)) * np.sqrt(np.clip(1.0 - u ** 3, 0, 1)) * 1.12; e = np.abs(v) / np.maximum(wd, 1e-3); ins = (u > 0) & (u < 1) & (e < 1)
            sh = (u > 0.1) & (u < 1.14) & ~ins & (e < 1.25); sc = st["sh"][i]; col[g[sh]] *= sc
            gi, ui, vi, ei = g[ins], u[ins][:, None], v[ins][:, None], e[ins][:, None]; c = lerp(st["base"][i] * st["dk"][i], st["base"][i], ss(0.05, 0.75, ui)); tp = ss(0.52, 0.72, ui + 0.10 * ei * ei) * st["amt"][i]; c = lerp(c, st["tip"][i], tp); c = c * (1 - 0.07 * (vi > 0)) ; edge = ss(0.80, 0.9, np.maximum(ei, ui ** 1.5)); c = lerp(c, np.minimum(c * 1.04 + 0.03, 1), edge * 0.8); shaft = (np.abs(vi) < 0.05) & (ui < 0.85); c = np.where(shaft, c * 0.94, c); col[gi] = c
        out = np.zeros((S * S, 3)); mk = np.zeros(S * S, bool); out[ids] = np.clip(col, 0, 1); mk[ids] = True; out = gutter(out.reshape(S, S, 3), mk.reshape(S, S)); m2 = out.sum(-1) > 0; img[m2] = out[m2]

def sprite(img, rect, base, root=0.62, tip=None, at=0.6, tip2=None, at2=0.85, bars=None, seed=0, rim=0.10, dark=0.5, shaft=None, S=2048, vee=0.12, streak=0.05):
    """One feather painted into rect (0..1). v runs from the root to the tip."""
    x0, y0, x1, y1 = [int(round(q * S)) for q in rect]; h, w = y1 - y0, x1 - x0; v, u = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w * 2 - 1, indexing="ij"); a = np.abs(u); r = np.random.default_rng(seed); c = np.ones((h, w, 3)) * base
    jag = 0.02 * np.sin((v * 0 + u) * 17 + seed) + 0.014 * np.sin(u * 41 + seed * 2)
    if bars is not None:
        bc, n, bwid = bars
        for i in range(n): p = 0.30 + 0.62 * i / n; b = v + vee * 1.1 * (1 - a) + jag; c = np.where(((b > p + 0.03) & (b < p + 0.03 + bwid))[..., None], bc, c)
    if tip is not None: c = lerp(c, tip, ss(at, at + 0.10, v - vee * (1 - a) + vee + jag * 1.5 - 0.0)[..., None])
    if tip2 is not None: c = lerp(c, tip2, ss(at2, at2 + 0.05, v - vee * (1 - a) + vee + jag)[..., None])
    c = c * lerp(root, 1.0, ss(0.02, 0.62, v))[..., None]; st = np.sin((v * 34 + a * 9) * 1.0 + 1.5 * np.sin(v * 7 + seed)) * 0.5 + np.sin(v * 71 + a * 19) * 0.3; c = c * (1 + streak * st)[..., None]; c = c * np.where(u > 0.0, 0.93, 1.0)[..., None]
    e = ss(0.80, 0.90, a) ; c = lerp(c, np.minimum(c * 1.12 + rim, 1), e[..., None]); q = a < 0.045 * (1.25 - v); c = np.where(q[..., None], (shaft if shaft is not None else np.minimum(c * 1.15 + 0.10, 1)), c); q = (u > 0.05) & (u < 0.11); c = np.where((q & (v < 0.9))[..., None], c * 0.86, c)
    img[y0:y1, x0:x1] = np.clip(c, 0, 1)
def eye_sprite(img, rect, S=2048, pupil=0.47, iris="#ffe02a", iris2="#ffa400"):
    x0, y0, x1, y1 = [int(round(q * S)) for q in rect]; h, w = y1 - y0, x1 - x0; v, u = np.meshgrid((np.arange(h) + 0.5) / h * 2 - 1, (np.arange(w) + 0.5) / w * 2 - 1, indexing="ij"); r = np.hypot(u, v); c = np.ones((h, w, 3)) * hexc("#120c22")
    ir = lerp(hexc(iris2), hexc(iris), ss(-0.6, 0.35, -v)[..., None]); ir = lerp(ir, hexc("#fff27a"), (ss(0.52, 0.72, r) * ss(0.1, -0.5, v) * 0.7)[..., None]); c = lerp(c, ir, (1 - ss(0.91, 0.95, r))[..., None]); c = lerp(c, hexc("#0a0714"), (1 - ss(pupil, pupil + 0.04, r))[..., None])
    g = np.hypot(u + 0.26, v - 0.34); c = lerp(c, A(1, 1, 1), (1 - ss(0.13, 0.17, g))[..., None]); img[y0:y1, x0:x1] = c
def grad_sprite(img, rect, stops, S=2048, ridge=0.0, side=0.0):
    """colour stops along v; ridge = lighter line on the top (u = 0.5)."""
    x0, y0, x1, y1 = [int(round(q * S)) for q in rect]; h, w = y1 - y0, x1 - x0; v, u = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w, indexing="ij"); t = [s[0] for s in stops]; c = np.stack([np.interp(v, t, [hexc(s[1])[k] for s in stops]) for k in range(3)], -1)
    c = np.clip(c * (1 + side * (0.5 - np.abs(u - 0.5) * 2))[..., None] + ridge * np.exp(-((u - 0.5) / 0.13) ** 2)[..., None], 0, 1); img[y0:y1, x0:x1] = c

# ------------------------------------------------------------------ wings
def lobe(bag, lead, trail, ns, nt, rect, z, W, mat=0, tag="wing", flip=False, t0=0.0, t1=1.0, spow=1.0, tag2=None):
    """Sheet between a trailing and a leading curve in wing space. Returns per-corner data for the painter: uv, (s, t), (x, y)."""
    S = np.sin(np.linspace(0, 1, ns + 1) * math.pi / 2) if spow == 1 else np.linspace(0, 1, ns + 1); Lc, Tc = curve(lead, S), curve(trail, S); t = np.linspace(t0, t1, nt + 1); P = Tc[:, None] + (Lc - Tc)[:, None] * t[None, :, None]; ST = np.stack(np.meshgrid(S, t, indexing="ij"), -1); Z = z(P[..., 0], P[..., 1], ST[..., 0], ST[..., 1]); V = np.concatenate([P, Z[..., None]], -1); x0, y0, x1, y1 = rect; UV = np.stack([lerp(x0, x1, ST[..., 0]), lerp(y0, y1, ST[..., 1])], -1)
    N = np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1)); N = np.where((np.linalg.norm(N, axis=-1) < 1e-9)[..., None], A(0, 0, 1), N); N = nz(N); N = np.where(N[..., 2:] < 0, -N, N); q = nt + 1; F = []
    for i in range(ns):
        for j in range(nt):
            a = i * q + j; f = [a, a + q, a + q + 1, a + 1]
            if np.linalg.norm(V.reshape(-1, 3)[a] - V.reshape(-1, 3)[a + 1]) < 1e-6: f = [a, a + q, a + q + 1]
            elif np.linalg.norm(V.reshape(-1, 3)[a + q] - V.reshape(-1, 3)[a + q + 1]) < 1e-6: f = [a, a + q, a + 1]
            F.append(tuple(f))
    V = V.reshape(-1, 3); f = F[len(F) // 2]
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] < 0: F = [g[::-1] for g in F]
    bag.add(V, F, UV.reshape(-1, 2), N.reshape(-1, 3), W, mat, False, tag); return dict(uv=UV, ST=ST, P=P)
def strip(bag, path, width, rect, z, W, n=14, mat=0, tag="streamer"):
    s = np.linspace(0, 1, n + 1); C = curve(path, s); T = nz(np.gradient(C, axis=0)); R = np.stack([T[:, 1], -T[:, 0]], 1); w = np.interp(s, np.linspace(0, 1, len(width)), width); x0, y0, x1, y1 = rect; V, UV, N = [], [], []
    for i in range(n + 1):
        for q in (-1, 0, 1): p = C[i] + R[i] * q * w[i] / 2; V.append((p[0], p[1], z(p[0], p[1], s[i]) - abs(q) * 0.12 * w[i])); UV.append((lerp(x0, x1, s[i]), lerp(y0, y1, (q + 1) / 2))); N.append(nz(A(R[i][0] * q * .4, R[i][1] * q * .4, 1)))
    F = [(3 * i + q, 3 * i + 3 + q, 3 * i + 4 + q, 3 * i + 1 + q) for i in range(n) for q in (0, 1)]; f = F[0]; V = np.array(V)
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])[2] < 0: F = [g[::-1] for g in F]
    bag.add(V, F, UV, N, W, mat, False, tag)
def edge_dist(lead, trail, s, t, which="all"):
    """Distance in wing space from every texel to the outline (all, or only the trailing side)."""
    a, b = s[::8, ::8], t[::8, ::8]; q = np.linspace(0, 1, 160); C = [curve(trail, q)] + ([curve(lead, q)] if which == "all" else []); C = np.concatenate(C)[:, :2]; T, Ld = curve(trail, a.ravel()), curve(lead, a.ravel()); P = T + (Ld - T) * b.ravel()[:, None]; d = np.full(len(P), 9.0)
    for c in np.array_split(C, 10): d = np.minimum(d, np.sqrt(((P[:, None] - c[None]) ** 2).sum(-1)).min(1))
    d = d.reshape(a.shape); y = np.stack([np.interp(t[:, 0], b[:, 0], d[:, k]) for k in range(d.shape[1])], 1); return np.stack([np.interp(s[0], a[0], y[k]) for k in range(len(y))], 0)
def region(rect, S):
    x0, y0, x1, y1 = [int(round(q * S)) for q in rect]; h, w = y1 - y0, x1 - x0; t, s = np.meshgrid((np.arange(h) + 0.5) / h, (np.arange(w) + 0.5) / w, indexing="ij"); return (slice(y0, y1), slice(x0, x1)), s, t

def set_image(name, img):
    im = bpy.data.images[name]; h, w = img.shape[:2]
    if tuple(im.size) != (w, h): im.scale(w, h)
    px = np.ones((h, w, 4), np.float32); px[..., :img.shape[2]] = img; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
def set_plate(name, bag, mirrored):
    o = bpy.data.objects[name]; b = Bag(); W = np.vstack(bag.W); m = A(-1, 1, 1) if mirrored else A(1, 1, 1); V, N = np.vstack(bag.V) * m, np.vstack(bag.N) * m
    b.V, b.N, b.UV, b.W, b.F, b.M, b.n = [V], [N], bag.UV, [W], [f[::-1] for f in bag.F] if mirrored else bag.F, bag.M, bag.n; o.data = b.mesh(name, ["M_Game_Wing", "M_Game_Body"]); o.modifiers.clear()
