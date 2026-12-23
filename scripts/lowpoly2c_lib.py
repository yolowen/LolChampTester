"""lowpoly2c_lib — GAME pass 2c: front silhouette. exec after kit_lib, lowpoly_lib, lowpoly2_lib (kit_champion_lowpoly.blend ONLY).
vtaper(): in-place V-taper of the forefront torso (front-view field: lower chest narrowed to a keel, armpit arches lifted,
elbow bulges pulled in, shoulder corners rounded). build_locks(): modelled feather-lock shells (diamond cross-section,
pointed, part 0) placed on the -x half by ray/nearest on the body and mirrored to +x. Rollback: lowpoly/kit_pre_2c.npy."""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

def sstep(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def body_verts(o):
    me = o.data; pa = face_parts(o)
    return np.unique(np.concatenate([list(me.polygons[i].vertices) for i in np.nonzero(pa == 0)[0]]))

def vtaper(o, rig, q):
    me = o.data; P0 = co(me).astype(np.float64); P = P0.copy(); bv = body_verts(o); sub = np.zeros(len(P), bool); sub[bv] = True
    W, names = read_weights(o); g = lambda ks: sum(W[:, names.index(k)] for k in ks)
    legF = g(["leg_FL", "leg_FL_knee", "leg_FR", "leg_FR_knee"]); neck = g(["neck_1", "neck_2", "head"])
    x, y, z = P0[:, 0], P0[:, 1], P0[:, 2]; ax = np.abs(x)
    fy = (1 - sstep(q["y0"], q["y1"], y)) * sub
    # 1. lateral V-taper of the torso below the scapulae (leg verts keep their place)
    wt = fy * np.clip(1 - q["legk"] * legF, 0, 1) * np.clip(1 - 1.5 * neck, 0, 1)
    low = sstep(q["zs"], q["zb"], z)
    P[:, 0] *= 1 - q["taper"] * low ** q["tpow"] * wt
    # 2. rounded shoulder corner (top-lateral) pulled in a little
    top = sstep(q["zr"], q["zr"] + 0.3, z) * sstep(0.45, 0.7, ax)
    P[:, 0] *= 1 - q["round"] * top * fy * np.clip(1 - 1.5 * neck, 0, 1)
    # 3. armpit arches: chest-bottom verts between keel and inner leg lifted (keel at x=0 stays low)
    bump = np.exp(-((ax - q["ax"]) / q["aw"]) ** 2)
    hz = np.where(z > q["zl"], np.clip((q["zt"] - z) / (q["zt"] - q["zl"]), 0, 1), np.clip((z - q["zf"]) / (q["zl"] - q["zf"]), 0, 1))
    P[:, 2] += q["lift"] * bump * hz * fy * sstep(q["ly1"], q["ly0"], y)
    # 4. elbow bulge: outer upper-foreleg verts pulled toward the leg axis
    e = np.exp(-((z - q["ez"]) / q["ew"]) ** 2); dx = ax - 0.485
    P[:, 0] -= np.sign(x) * q["elbow"] * e * np.clip(legF * 1.5, 0, 1) * np.clip(dx / 0.15, 0, 1) * sub
    # 5. scapular mass: upper-lateral bulge (rounded shoulder) ; 6. soft clamp of the front-view outer contour (V)
    sc = np.exp(-((z - q["sz"]) / q["sw"]) ** 2) * sstep(0.35, 0.6, ax) * fy * np.clip(1 - 1.5 * neck, 0, 1)
    P[:, 0] *= 1 + q["scap"] * sc
    xm = np.interp(z, q["cz"], q["cx"]); a2 = np.abs(P[:, 0]); over = np.maximum(a2 - xm, 0)
    cw = fy * sstep(q["cz"][0] - 0.1, q["cz"][0] + 0.05, z)
    P[:, 0] -= np.sign(x) * over * (1 - q["ck"]) * cw
    D = smooth(edges(me), (P - P0) * sub[:, None], q["soft"], 0.5) * sub[:, None]; P2 = P0 + D
    mm = mirror_map(P0[bv].astype(np.float32), 2e-4); Q = P2[bv]; pos = P0[bv, 0] > 1e-5
    Q[pos] = Q[mm[pos]] * np.array([-1, 1, 1.0]); Q[np.abs(P0[bv, 0]) <= 1e-5, 0] = 0; P2[bv] = Q
    set_co(me, P2); return float(np.linalg.norm(D, axis=1).max())

# ---------------- feather locks ----------------
def body_bvh(o):
    me = o.data; pa = face_parts(o); T = tris(me); P = co(me)
    me.calc_loop_triangles(); tp = np.zeros(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("polygon_index", tp)
    T = T[pa[tp] == 0]; return BVHTree.FromPolygons(P.tolist(), T.tolist()), P, T

def surf(bvh, p, ray=None):
    """Surface point + normal: ray (origin, dir) or nearest to p."""
    if ray is not None:
        h = bvh.ray_cast(Vector(ray[0]), Vector(ray[1]).normalized(), 5.0)
        if h[0] is not None: return h[0], h[1]
    h = bvh.find_nearest(Vector(p)); return h[0], h[1]

def lock(bm, root, n, flow, L, Wd, lift, curl, th, sink, bvh, layer, wprof=(1.0, 0.8, 0.45)):
    """One pointed feather lock CONFORMED to the body: centre line laid out in the root tangent plane, each station
    snapped to the nearest body surface + offset (root sunk `sink`, tip lifted L*tan(lift)*u^2, curl adds u^3 lift).
    Flat diamond cross-section (3 stations + tip, root ring open/buried). Returns faces."""
    n = Vector(n).normalized(); f = Vector(flow); f = (f - n * f.dot(n)).normalized(); tl = math.tan(math.radians(lift))
    U = (0.0, 0.38, 0.72, 1.0); C = []; NN = []
    for u in U:
        p0 = Vector(root) + f * (L * u); hp, hn = bvh.find_nearest(p0)[:2]; hn = hn.normalized()
        off = -sink if u == 0 else th * 0.8 + L * tl * u * u + curl * L * u ** 3
        C.append(hp + hn * off); NN.append(hn)
    rings = []
    for k, wp in enumerate(wprof):
        fd = (C[k + 1] - C[max(k - 1, 0)]).normalized(); nn = (NN[k] - fd * NN[k].dot(fd)).normalized(); s = fd.cross(nn).normalized()
        cc = C[k]; w = 0.5 * Wd * wp; t = th * (1 - 0.5 * U[k])
        rings.append([bm.verts.new(cc - s * w - nn * t * 0.1), bm.verts.new(cc + nn * t * 0.7), bm.verts.new(cc + s * w - nn * t * 0.1), bm.verts.new(cc - nn * t * 0.5)])
    tip = bm.verts.new(C[3]); fs = []
    for a in range(2):
        for j in range(4):
            j2 = (j + 1) % 4; fs.append(bm.faces.new((rings[a][j], rings[a + 1][j], rings[a + 1][j2], rings[a][j2])))
    for j in range(4): fs.append(bm.faces.new((rings[2][j], tip, rings[2][(j + 1) % 4])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    for fc in fs: fc[layer] = 0
    return fs

def lock_specs(bvh, Q):
    """Q: list of (group, seed point or None, ray origin/dir or None, flow, L, W, lift, curl, th) on the -x side."""
    out = []
    for grp, p, ray, flow, L, Wd, lift, curl, th in Q:
        hp, hn = surf(bvh, p, ray); out.append((grp, tuple(hp), tuple(hn), flow, L, Wd, lift, curl, th))
    return out

def build_locks(specs, bvh, sink=0.03):
    """Build -x locks + exact mirror; returns bmesh-built mesh 'LP2c_Locks' (part attr 0, smooth) and per-face lock ids."""
    bm = bmesh.new(); layer = bm.faces.layers.int.new("part"); lid = bm.faces.layers.int.new("lock")
    for k, (grp, hp, hn, flow, L, Wd, lift, curl, th) in enumerate(specs):
        for fc in lock(bm, hp, hn, flow, L, Wd, lift, curl, th, sink, bvh, layer): fc[lid] = k + 1
    d = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
    for v in [g for g in d["geom"] if isinstance(g, bmesh.types.BMVert)]: v.co.x = -v.co.x
    nf = [g for g in d["geom"] if isinstance(g, bmesh.types.BMFace)]; bmesh.ops.reverse_faces(bm, faces=nf)
    for fc in nf: fc[lid] = fc[lid] + 1000
    me = bpy.data.meshes.new("LP2c_Locks"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    return new_obj("LP2c_Locks", me)

def default_specs(bvh, q):
    """Placement table (-x side). q scales: mantle/ruff/flank (L, W, lift, curl). Ray hits on the body only (part 0)."""
    Q = []; mL, mW, mLift, mCurl = q["mantle"]; uL, uW = q["mantle_up"]; rL, rW, rLift, rCurl = q["ruff"]; fL, fW, fLift, fCurl = q["flank"]
    for k, (y, z) in enumerate(q["mantle_lo"]):       # lower mantle row: spills over the upper foreleg
        Q.append(("mantle", None, ((-1.6, y, z), (1, 0, 0)), (0, 0.55, -0.83), mL * (1 - 0.06 * abs(k - 2)), mW, mLift, mCurl, q["th"]))
    for y, z in q["mantle_hi"]:                         # upper row, staggered between the lower roots
        Q.append(("mantle", None, ((-1.6, y, z), (1, 0, 0)), (0, 0.5, -0.86), uL, uW, mLift, mCurl, q["th"]))
    for x, z in q["ruff_pts"]:                          # chest ruff fringe, V-shaped bib
        Q.append(("ruff", None, ((x, -2.6, z), (0, 1, 0)), (0, -0.15, -1), rL, rW, rLift, rCurl, q["th"]))
    eL, eW, eLift, eCurl = q["elbow"]
    for y, z in q["elbow_pts"]:                         # lower-shoulder locks over the upper foreleg (front-view edge)
        Q.append(("elbow", None, ((-1.6, y, z), (1, 0, 0)), (0, 0.35, -0.94), eL, eW, eLift, eCurl, q["th"]))
    for y, z in q["flank_pts"]:
        Q.append(("flank", None, ((-1.6, y, z), (1, 0, 0)), (0, 0.6, -0.8), fL, fW, fLift, fCurl, q["th"] * 0.8))
    return lock_specs(bvh, Q)

LOCKQ = dict(th=0.02, mantle=(0.52, 0.27, 6.0, 0.18), mantle_up=(0.40, 0.24), ruff=(0.36, 0.26, 8.0, 0.10), flank=(0.30, 0.21, 6.0, 0.14),
             mantle_lo=[(-0.62, 1.15), (-0.47, 1.18), (-0.32, 1.19), (-0.17, 1.18), (-0.02, 1.15)],
             mantle_hi=[(-0.50, 1.39), (-0.28, 1.40)],
             ruff_pts=[(-0.08, 1.32), (-0.22, 1.36), (-0.36, 1.42), (-0.15, 1.52), (-0.30, 1.56)],
             flank_pts=[(0.10, 0.95), (0.24, 1.12)], elbow=(0.36, 0.25, 8.0, 0.2), elbow_pts=[(-0.52, 0.93), (-0.37, 0.96), (-0.22, 0.94), (-0.46, 0.74), (-0.31, 0.76)])

def uv_density(o, faces):
    """sqrt(uv area / 3d area) over the given face ids."""
    me = o.data; uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    a3 = a2 = 0.0
    for i in faces:
        p = me.polygons[i]; ls = list(p.loop_indices); q = uv[ls]; a3 += p.area
        a2 += 0.5 * abs(sum(q[j, 0] * q[(j + 1) % len(q), 1] - q[(j + 1) % len(q), 0] * q[j, 1] for j in range(len(q))))
    return math.sqrt(a2 / max(a3, 1e-12)), a2, a3

def lock_weights(lo, gk):
    """Lock weights = 0.5 nearest-skin (barycentric, GAME body part 0) + 0.5 the lock root's skin weights; exact L/R mirror."""
    Wb, names = read_weights(gk); bvh, PB, T = body_bvh(gk); P = co(lo.data); me = lo.data
    lid = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lid)
    vl = np.zeros(len(P), np.int32)
    for p in me.polygons:
        for v in p.vertices: vl[v] = lid[p.index]
    from mathutils.interpolate import poly_3d_calc
    def wat(x):
        loc, nor, fi, d = bvh.find_nearest(Vector(x)); t = T[fi]; b = poly_3d_calc([Vector(PB[j]) for j in t], loc)
        return b[0] * Wb[t[0]] + b[1] * Wb[t[1]] + b[2] * Wb[t[2]]
    W = np.array([wat(x) for x in P], np.float32); R = {}
    for k in np.unique(vl):
        idx = np.nonzero(vl == k)[0]; R[k] = W[idx[:4]].mean(0)        # first ring = root (sunk in the skin)
    W = 0.5 * W + 0.5 * np.array([R[k] for k in vl])
    mm = mirror_map(P, 2e-4); perm = [names.index(swap_lr(n)) for n in names]; pos = P[:, 0] > 1e-5
    W[pos] = W[mm[pos]][:, perm]
    o_names = names; write_weights(lo, W, o_names, max_inf=4); return names

def raster_tris(Q, R, out=None, val=1):
    """Rasterize UV triangles Q (n,3,2) in pixel units into an R x R int mask (pixel centres)."""
    M = np.zeros((R, R), np.int32) if out is None else out
    for q in Q:
        x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
        xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, R)) + 0.5, np.arange(max(y0, 0), min(y1, R)) + 0.5)
        if xs.size == 0: continue
        (ax, ay), (bx, by), (cx, cy) = q; d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-12: continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d; l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
        m = (l1 >= -0.02) & (l2 >= -0.02) & (1 - l1 - l2 >= -0.02); M[ys[m].astype(int), xs[m].astype(int)] = val
    return M

def dil(M, k):
    M = M > 0
    for _ in range(k): M = M | np.roll(M, 1, 0) | np.roll(M, -1, 0) | np.roll(M, 1, 1) | np.roll(M, -1, 1)
    return M

def pack_into_free(o, sel_faces, R=1024, margin=4):
    """Place the UV islands of sel_faces into atlas space not used by the other faces (FFT correlation, rot 0/90).
    Existing islands are untouched. Returns (placed, failed)."""
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
    tl = np.zeros(n * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tp = np.zeros(n, np.int32); me.loop_triangles.foreach_get("polygon_index", tp)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    sel = np.zeros(len(me.polygons), bool); sel[sel_faces] = True
    occ = dil(raster_tris(uv[tl[~sel[tp]]] * R, R), margin).astype(np.float32)
    bm = bmesh.new(); bm.from_mesh(me); isl = uv_islands(bm); bm.free()
    ids = np.unique(isl[sel]); info = []
    for k in ids:
        fs = np.nonzero((isl == k) & sel)[0]; ts = np.nonzero(np.isin(tp, fs))[0]
        lp = np.unique(tl[ts]); info.append((k, ts, lp, np.ptp(uv[lp], 0).prod()))
    info.sort(key=lambda t: -t[3]); F_occ = np.fft.rfft2(occ); placed = failed = 0
    for k, ts, lp, _ in info:
        best = None
        for rot in (0, 1):
            q = uv[lp] - uv[lp].mean(0)
            if rot: q = q[:, ::-1] * np.array([1, -1])
            q = (q - q.min(0)) * R + margin; h, w = (np.ceil(q.max(0)) + margin).astype(int)[::-1]
            if h >= R or w >= R: continue
            loc = {j: i for i, j in enumerate(lp)}; Q = q[np.vectorize(loc.get)(tl[ts])]
            m = dil(raster_tris(Q, R), margin).astype(np.float32)
            c = np.fft.irfft2(F_occ * np.conj(np.fft.rfft2(m)), s=(R, R))
            ok = c[:R - h, :R - w] < 0.5
            if not ok.any(): continue
            yy, xx = np.nonzero(ok); j = np.argmin(yy * R + xx)
            if best is None or yy[j] * R + xx[j] < best[0]: best = (yy[j] * R + xx[j], rot, q, yy[j], xx[j], m)
        if best is None: failed += 1; continue
        _, rot, q, y0, x0, m = best; uv[lp] = (q + np.array([x0, y0])) / R
        occ = np.maximum(occ, np.roll(np.roll(m, y0, 0), x0, 1)); F_occ = np.fft.rfft2(occ); placed += 1
    me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel()); return placed, failed

def strip_locks(o, nv0):
    """Remove lock faces/verts (attr lock>0) -> mesh back to the pre-lock topology (first nv0 verts)."""
    me = o.data; lid = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lid)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in range(nv0, len(bm.verts))], context="VERTS"); bm.to_mesh(me); bm.free(); me.update()
    return len(me.vertices)

def unwrap_locks(gk, nv0, dens=0.6):
    """Seam along each lock's underside, ANGLE_BASED unwrap of the lock faces only, scale to dens x body texel density, place in free space."""
    me = gk.data; lid = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lid); sel = lid > 0
    nlock = (len(me.vertices) - nv0) // 13; assert nv0 + 13 * nlock == len(me.vertices)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    for k in range(nlock):
        b = nv0 + 13 * k
        for a, c in ((3, 7), (7, 11), (11, 12)):
            e = bm.edges.get((bm.verts[b + a], bm.verts[b + c]))
            if e: e.seam = True
    uvl = bm.loops.layers.uv["UVMap"]; bm.faces.ensure_lookup_table()
    for f in bm.faces:
        for l in f.loops: l[uvl].pin_uv = not bool(sel[f.index])        # pin the old islands: unwrap repacks EVERYTHING otherwise
    bm.to_mesh(me); bm.free()
    u_old = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", u_old)
    for x in bpy.context.view_layer.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = gk; gk.select_set(True)
    with bpy.context.temp_override(**view3d_ctx(gk)):
        kit_sel(gk, sel); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
        bpy.ops.object.mode_set(mode="OBJECT")
    lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); ll = np.repeat(sel, lt)
    u_new = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", u_new)
    assert np.abs((u_new - u_old).reshape(-1, 2)[~ll]).max() < 1e-6, "unwrap moved old islands"
    me.uv_layers["UVMap"].pin.foreach_set("value", np.zeros(len(me.loops), bool))
    pa = face_parts(gk); db = uv_density(gk, np.nonzero((pa == 0) & ~sel)[0])[0]; dl = uv_density(gk, np.nonzero(sel)[0])[0]
    lt = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); ll = np.repeat(sel, lt)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    uv[ll] *= dens * db / dl; me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel())
    return pack_into_free(gk, np.nonzero(sel)[0], R=1024, margin=3)
