"""lowpoly2_head — hand-structured low-poly owl head for the GAME model (exec after lowpoly2_lib).
Head-local frame = HeadA rotation (no scale), origin HeadA: x lateral, -y face, z up. Built as an equal-angle cube-sphere
(12x12 per face) whose front grid is snapped so the eyes/beak sit on grid vertices, then: concentric (squircle) warp
around eyes + beak, facial-disc rim inset loop, eye-socket holes (lid-rim loop on the eyeball, tucked inner ring, fan),
cere hole; shaped to the card head's smoothed envelope + rim ridge, brow hood and a few soft swept-back tufts."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix, kdtree
from mathutils.bvhtree import BVHTree
HC = np.array([0.0, 0.03, -0.02]); NG = 12
EYE_C = np.array([-0.116, -0.1392, 0.0261]); EYE_R = 0.0718
EYE_UV = (4, 2); BEAK_UV = (0, -2)
HX = ([-1, -4 / 6, 0, 4 / 6, 1], [-1, -0.765, 0, 0.765, 1]); HZ = ([-1, -2 / 6, 2 / 6, 1], [-1, -0.300, 0.338, 1])
ENV_NPZ = os.path.join(LP_DIR, "head2_env.npz")

def head_frame():
    h = bpy.data.objects["HeadA"]; M = np.array(h.matrix_world); return M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0), M[:3, 3]

def eq(a, kn=None):
    if kn is not None: a = np.interp(a, kn[0], kn[1])
    return math.tan(math.pi / 4 * a)

def cube_pt(U, V):
    """Unfolded front/side index coords (U,V) -> cube point (front face y=-1, sides x=+-1)."""
    if abs(U) <= NG / 2: return Vector((eq(U / (NG / 2), HX), -1.0, eq(V / (NG / 2), HZ)))
    return Vector((math.copysign(1.0, U), eq(-1 + (abs(U) - NG / 2) / (NG / 2)), eq(V / (NG / 2), HZ)))

def sample_env(n=2500):
    """Card-head envelope radius from HC along n Fibonacci dirs (5 tilted rays, 60th pct) + skull radius. Cached."""
    if os.path.exists(ENV_NPZ): z = np.load(ENV_NPZ); return z["D"], z["r_env"], z["r_base"]
    R, O = head_frame(); trees = []
    for nm in ("EXP_Head", "EXP_HeadCards"):
        me = bpy.data.objects[nm].data; trees.append(BVHTree.FromPolygons(co(me).tolist(), tris(me).tolist()))
    i = np.arange(n) + 0.5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** 0.5) * i
    D = np.c_[np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)]; re = np.zeros(n); rb = np.zeros(n)
    for k, d in enumerate(D):
        hs = []
        for dd in tilt_dirs(d, 6.0):
            dd = np.array(dd); best = None
            for t in trees:
                h = t.ray_cast(Vector(O + R @ (HC + dd * 0.8)), Vector(R @ -dd), 0.8)
                if h[0] is not None and (best is None or h[3] < best): best = h[3]
            hs.append(0.8 - best if best is not None else 0.0)
        re[k] = np.percentile(hs, 60)
        h = trees[0].ray_cast(Vector(O + R @ (HC + d * 0.8)), Vector(R @ -d), 0.8); rb[k] = 0.8 - h[3] if h[0] is not None else 0.0
    np.savez(ENV_NPZ, D=D, r_env=re, r_base=rb); return D, re, rb

def interp_dir(D, vals, Q, k=6):
    kd = kdtree.KDTree(len(D))
    for i, d in enumerate(D): kd.insert(d, i)
    kd.balance(); out = np.zeros(len(Q))
    for i, q in enumerate(Q):
        nn = kd.find_n(q, k); w = np.array([1 / (x[2] + 1e-3) for x in nn]); out[i] = (w * vals[[x[1] for x in nn]]).sum() / w.sum()
    return out

def uv_of(c):
    """Cube point (before remap: plain grid) -> unfolded (U,V) or None."""
    if abs(c.y + 1) < 1e-5: return (round(c.x * NG / 2), round(c.z * NG / 2))
    if abs(abs(c.x) - 1) < 1e-5 and c.y < 0.5: return (round(math.copysign(NG / 2 + (c.y + 1) * NG / 2, c.x)), round(c.z * NG / 2))
    return None

def cheb(uv, c): return max(abs(uv[0] - c[0]), abs(uv[1] - c[1]))

def warp(U, V, c, r_in, r_out, rad):
    """Squircle warp around c: Chebyshev rings -> circles of radius rad(ring) inside r_in, fading to identity at r_out."""
    du, dv = U - c[0], V - c[1]; ch = max(abs(du), abs(dv)); eu = math.hypot(du, dv)
    if ch == 0 or ch >= r_out: return U, V
    w = 1.0 if ch <= r_in else (r_out - ch) / (r_out - r_in); s = 1 + w * (rad(ch) / eu - 1)
    return c[0] + du * s, c[1] + dv * s

A_EYE, A_BEAK = math.radians(37), math.radians(31)
BEAK_D = Vector((0, -0.23, -0.055)).normalized()
def eye_dirs(): return [Vector(EYE_C - HC).normalized(), Vector(EYE_C * np.array([-1, 1, 1]) - HC).normalized()]
def in_disc(d):
    e = eye_dirs(); return min(d.angle(e[0]), d.angle(e[1])) < A_EYE or d.angle(BEAK_D) < A_BEAK

def build_head_topo():
    """Returns bmesh (unit-sphere positions) with int vertex layer 'hk' tags:
    1 rim loop, 2 inner rim loop, 10/11 lid rim L/R, 12/13 socket L/R, 14/15 eye inner L/R, 16/17 eye fan centre,
    20 cere loop, 21 cere inner, 22 beak fan centre."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=NG - 1, use_grid_fill=True)
    hk = bm.verts.layers.int.new("hk"); eyes = [(-EYE_UV[0], EYE_UV[1]), (EYE_UV[0], EYE_UV[1])]; uv = {}
    for v in bm.verts:
        c = v.co.copy(); q = uv_of(c)
        if q is not None:
            uv[v] = q; U, V = q
            for e in eyes: U, V = warp(U, V, e, 2, 4, lambda ch: ch)
            U, V = warp(U, V, BEAK_UV, 1, 2.6, lambda ch: 1.25 * ch)
            p = cube_pt(U, V)
        else: p = Vector((eq(c.x, HX), eq(c.y), eq(c.z, HZ)))
        v.co = p.normalized()
    # facial disc rim: region by centroid direction, boundary relaxed along itself, one inset -> rim loop + inner loop
    disc = [f for f in bm.faces if in_disc(f.calc_center_median().normalized())]
    ds = set(disc); bv = {v for f in disc for v in f.verts if any(g not in ds for g in v.link_faces)}
    for _ in range(4):
        new = {}
        for v in bv:
            nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in bv]
            if len(nb) == 2: new[v] = (v.co * 0.5 + (nb[0].co + nb[1].co) * 0.25).normalized()
        for v, p in new.items(): v.co = p
    for v in bv: v[hk] = 1
    r = bmesh.ops.inset_region(bm, faces=disc, thickness=0.03, depth=0.0, use_even_offset=True)
    band = set(r["faces"]); inner = set(disc) - band
    for f in band:
        for v in f.verts:
            v[hk] = 1 if any((g not in band and g not in inner) for g in v.link_faces) else 2
    def hole(center, rr, ring_tag, inner_tag, fan_tag, sock_tag=None):
        dl = [f for f in bm.faces if all(v in uv and cheb(uv[v], center) <= rr for v in f.verts)]
        bmesh.ops.delete(bm, geom=dl, context="FACES")
        ring = [v for v in uv if v.is_valid and cheb(uv[v], center) == rr]
        for v in ring: v[hk] = ring_tag
        if sock_tag is not None:
            for v in uv:
                if v.is_valid and cheb(uv[v], center) == rr + 1 and v[hk] == 0: v[hk] = sock_tag
        le = [e for e in bm.edges if e.is_boundary and all(v[hk] == ring_tag for v in e.verts)]
        ex = bmesh.ops.extrude_edge_only(bm, edges=le)
        nv = [g for g in ex["geom"] if isinstance(g, bmesh.types.BMVert)]
        for v in nv: v[hk] = inner_tag
        ne = [e for e in bm.edges if e.is_boundary and all(v[hk] == inner_tag for v in e.verts)]
        hf = bmesh.ops.holes_fill(bm, edges=ne, sides=0); pk = bmesh.ops.poke(bm, faces=hf["faces"])
        for v in pk["verts"]: v[hk] = fan_tag
    hole(eyes[0], 2, 10, 14, 16, 12); hole(eyes[1], 2, 11, 15, 17, 13); hole(BEAK_UV, 1, 20, 21, 22)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm

def eye_frame(side):
    """side 0 = L (x<0). Returns centre, forward (blend of radial and face-forward), lateral(out), up."""
    s = np.array([1, 1, 1.0]) if side == 0 else np.array([-1, 1, 1.0]); C = EYE_C * s
    rad = (C - HC) / np.linalg.norm(C - HC); f = 0.45 * rad + 0.55 * np.array([0, -1, 0.06]); f /= np.linalg.norm(f)
    lat = np.cross(f, [0, 0, 1.0]); lat /= np.linalg.norm(lat)
    if lat[0] * C[0] < 0: lat = -lat
    up = np.cross(lat, f); up *= np.sign(up[2]); return C, f, lat, up

def shape_head(o, q):
    """Positions from the unit-sphere topology (attr 'dir0' holds the directions) -> head-local shape, then world."""
    me = o.data; n = len(me.vertices); hk = np.zeros(n, np.int32); me.attributes["hk"].data.foreach_get("value", hk)
    d0 = np.zeros(n * 3, np.float32); me.attributes["dir0"].data.foreach_get("vector", d0); Dv = d0.reshape(-1, 3).astype(np.float64)
    Dn = Dv / np.linalg.norm(Dv, axis=1)[:, None]; E = edges(me)
    D, re, rb = sample_env(); Mx = Dn * np.array([-1, 1, 1.0])
    r = 0.5 * (interp_dir(D, re, Dn) + interp_dir(D, re, Mx))
    wd = np.array([1.0 if in_disc(Vector(d)) else 0.0 for d in Dn]); wd = smooth(E, wd, 2, 0.5)
    r = np.maximum(r, 0.5 * (interp_dir(D, rb, Dn) + interp_dir(D, rb, Mx)) + q["min_coat"])
    for _ in range(q["smooth"]):                                    # region-weighted relax of the radius field
        s = np.zeros(n); c = np.zeros(n); np.add.at(s, E[:, 0], r[E[:, 1]]); np.add.at(s, E[:, 1], r[E[:, 0]])
        np.add.at(c, E[:, 0], 1); np.add.at(c, E[:, 1], 1); lam = 0.5 * (1 - 0.85 * wd); r = r + lam * (s / np.maximum(c, 1) - r)
    X = Dn * r[:, None]; A = X ** 2; abc = np.linalg.lstsq(A, np.ones(n), rcond=None)[0]   # soften toward a fitted ellipsoid
    r_ell = 1 / np.sqrt(np.maximum((Dn ** 2) @ np.maximum(abc, 1e-6), 1e-9)); r = r * (1 - q["ell"]) + r_ell * q["ell"]
    ang = np.degrees(np.arccos(np.clip(Dn @ np.array(BEAK_D), -1, 1)))                   # beak emerges from a recessed cere
    r = r - q["recess"] * np.clip(1 - ang / q["recess_ang"], 0, 1) ** 2
    r = r * q["scale"]; P = HC + Dn * r[:, None]
    P[hk == 1] += Dn[hk == 1] * q["rim"]; P[hk == 2] -= Dn[hk == 2] * q["dish"]
    for side in (0, 1):
        C, f, lat, up = eye_frame(side)
        for tag, rr, dth in ((10 + side, 1.02, 0.0), (14 + side, 0.86, -8.0)):
            idx = np.nonzero(hk == tag)[0]; rel = P[idx] - C; ph = np.arctan2(rel @ up, rel @ lat)
            th = np.radians(q["lid0"] - q["lid_up"] * np.sin(ph) + dth)
            P[idx] = C + EYE_R * rr * (np.cos(th)[:, None] * f + np.sin(th)[:, None] * (np.cos(ph)[:, None] * lat + np.sin(ph)[:, None] * up))
        P[hk == 16 + side] = C - f * EYE_R * 0.3
        idx = np.nonzero(hk == 12 + side)[0]; rel = P[idx] - C; sp = np.clip((rel @ up) / (np.linalg.norm(rel, axis=1) + 1e-9), 0, 1)
        P[idx] += (Dn[idx] * q["brow"] + f * q["brow"] * 0.6) * (sp ** 1.5)[:, None] + Dn[idx] * q.get("sock", 0.0)
    P[hk == 20] += Dn[hk == 20] * q["cere"]
    i21 = hk == 21; P[i21] = HC + (Dn[i21] * 0.6 + np.array(BEAK_D) * 0.4) * (r[i21] - 0.03)[:, None]
    P[hk == 22] = HC + np.array(BEAK_D) * (r[hk == 22].mean() - 0.07)
    P = tufts(o, P, Dn, hk, wd, q)
    return P

def tufts(o, P, Dn, hk, wd, q):
    me = o.data; E = edges(me); n = len(P); N = Dn
    side = np.clip((np.degrees(np.arccos(np.clip(-Dn[:, 1], -1, 1))) - q["tuft_ang"]) / 25, 0, 1)
    score = side * (Dn[:, 2] > q["tuft_zmin"]) * (1 - wd) * (hk == 0)
    half = P[:, 0] <= 1e-6; tips = pick_spaced(P.astype(np.float32), np.where(half, score, 0), q["tuft_sp"], q.get("seed", 5))
    nbr = [[] for _ in range(n)]
    for a, b in E: nbr[a].append(b); nbr[b].append(a)
    off = np.zeros((n, 3)); fl = np.array(q["tuft_flow"], float)
    for i in tips:
        f = fl - N[i] * (fl @ N[i]); f /= np.linalg.norm(f) + 1e-9; a = q["tuft_out"] * score[i]; b = q["tuft_back"] * score[i]
        off[i] += N[i] * a + f * b; r1 = set(nbr[i])
        for j in r1: off[j] += N[j] * a * 0.5 + f * b * 0.4
    off = smooth(E, off, 1, 0.25)
    mm = mirror_map(np.where(np.abs(Dn) < 1e-7, 0, Dn), 1e-4); pos = P[:, 0] > 1e-6
    off[pos] = off[mm[pos]] * np.array([-1, 1, 1.0]); q["_ntufts"] = len(tips)
    return P + off

def to_world(P):
    R, O = head_frame(); return O + np.asarray(P) @ R.T

def make_head(q):
    bm = build_head_topo(); me = bpy.data.meshes.new("LP2_Head"); bm.to_mesh(me); bm.free()
    a = me.attributes.new("dir0", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", co(me).ravel())
    o = new_obj("LP2_Head", me)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(bpy.data.materials["LP2_Clay"]); P = shape_head(o, q); set_co(me, to_world(P)); return o, P

def make_eyes(segs=10, rings=8, max_deg=100):
    bm = bmesh.new()
    for side in (0, 1):
        C, f, lat, up = eye_frame(side)
        M = Matrix.Identity(4); M.col[0][:3] = lat * EYE_R; M.col[1][:3] = up * EYE_R; M.col[2][:3] = f * EYE_R; M.translation = C
        if side == 1: M.col[0][:3] = -lat * EYE_R                      # keep the frame right-handed
        r = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=M)
        fs = {g for v in r["verts"] for g in v.link_faces}
        dl = [g for g in fs if math.degrees(Vector(np.array(g.calc_center_median()) - C).angle(Vector(f))) > max_deg]
        bmesh.ops.delete(bm, geom=dl, context="FACES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for v in bm.verts: v.co = Vector(to_world(np.array(v.co)))
    me = bpy.data.meshes.new("LP2_Eyes"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = new_obj("LP2_Eyes", me); me.materials.append(bpy.data.materials["LP2_Clay"]); return o

BEAK_SPINE = [(0, -0.12, -0.075), (0, -0.165, -0.075), (0, -0.205, -0.08), (0, -0.238, -0.092), (0, -0.262, -0.115), (0, -0.276, -0.145)]
BEAK_TIP = (0, -0.284, -0.18)
def make_beak(sides=8, wide=1.15):
    """Clean loft of EXP_Beak: sections along a hooked spine, ring radii by in-plane ray casts from the spine."""
    R, O = head_frame(); src = bpy.data.objects["EXP_Beak"]; Mw = np.array(src.matrix_world)
    BP = ((co(src.data) @ Mw[:3, :3].T + Mw[:3, 3]) - O) @ R; bvh = BVHTree.FromPolygons(BP.tolist(), tris(src.data).tolist())
    S = np.array(BEAK_SPINE + [BEAK_TIP], float); bm = bmesh.new(); rings = []; prev = None
    for k in range(len(S) - 1):
        t = S[min(k + 1, len(S) - 1)] - S[max(k - 1, 0)]; t /= np.linalg.norm(t); x = np.array([1.0, 0, 0]); up = np.cross(t, x); up /= np.linalg.norm(up)
        ring = []
        for j in range(sides):
            a = math.pi / 2 - 2 * math.pi * j / sides; dvec = math.cos(a) * x + math.sin(a) * up
            h = bvh.ray_cast(Vector(S[k]), Vector(dvec), 0.2)
            rr = h[3] if h[0] is not None else (prev[j] * 0.8 if prev else 0.01)
            ring.append(rr)
        prev = ring; rings.append([bm.verts.new(S[k] + (math.cos(math.pi / 2 - 2 * math.pi * j / sides) * x + math.sin(math.pi / 2 - 2 * math.pi * j / sides) * up) * ring[j]) for j in range(sides)])
    tip = bm.verts.new(S[-1])
    for k in range(len(rings) - 1):
        for j in range(sides): bm.faces.new((rings[k][j], rings[k][(j + 1) % sides], rings[k + 1][(j + 1) % sides], rings[k + 1][j]))
    for j in range(sides): bm.faces.new((rings[-1][j], rings[-1][(j + 1) % sides], tip))
    bm.faces.new(rings[0]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for v in bm.verts: v.co.x *= wide; v.co = Vector(to_world(np.array(v.co)))
    me = bpy.data.meshes.new("LP2_Beak"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = new_obj("LP2_Beak", me); me.materials.append(bpy.data.materials["LP2_Clay"]); return o
