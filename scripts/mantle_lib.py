"""mantle_lib — GAME mantle-top simplification (kit_champion_lowpoly.blend ONLY). exec after kit_lib, lowpoly_lib, lowpoly2_lib, lowpoly2c_lib.
Top-facing mantle locks (2c ids 6,7 + mirrors) removed, top-visible zigzag tips softened (masked Laplacian + low-freq detail back, keep 20%
as a gentle undulation), big conformed feather SHINGLES (4/side fan from the collar, mirrored, draped over each other, buried skirts) + a
midline spine crest (4 pieces); body faces fully hidden under shingles deleted (budget). rebuild(gk) re-runs everything from the stored
mesh GAME_Kit_premantle. Face attr mt_chg = moved distance (shingles 1) for the partial re-bake/re-paint.
Shingle faces: attr lock = 101.. (L) / 1101.. (R), crest 151..; point attrs sh_s (0 root .. 1 tip), sh_t (-1..1 across), for painting.
Rollback: kit_champion_lowpoly_prementle.blend + lowpoly/T_Kit_Game_Albedo_paint3.png."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def ssn(a, b, x):
    t = np.clip((np.asarray(x, np.float64) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def top_mask(P, N, q):
    """Per-vertex weight of the top-visible mantle patch (shoulder tops, mantle top, back beside the neck)."""
    y, z = P[:, 1], P[:, 2]
    return ssn(q["nz0"], q["nz1"], N[:, 2]) * ssn(q["y0"], q["y0"] + 0.15, y) * ssn(q["y1"], q["y1"] - 0.2, y) * ssn(q["z0"], q["z0"] + 0.15, z) *         (1 - ssn(q["fy0"], q["fy1"], -N[:, 1]) * ssn(-0.5, -0.7, y))          # front-facing ruff stays

def soften(o, q):
    """Masked Laplacian smoothing of the body (part 0, lock 0) top patch: zigzag tips -> gentle undulations (keep q['keep'])."""
    me = o.data; P0 = co(me).astype(np.float64); N = vnorm(me).astype(np.float64); bv = body_verts_nolock(o)
    w = np.zeros(len(P0)); w[bv] = top_mask(P0[bv], N[bv], q)
    E = edges(me); E = E[(w[E[:, 0]] > 0) | (w[E[:, 1]] > 0)]; P = P0.copy(); deg = np.bincount(E.ravel(), minlength=len(P)).astype(np.float64)
    def lap(X, it, w):
        for _ in range(it):
            sm = np.zeros_like(X); np.add.at(sm, E[:, 0], X[E[:, 1]]); np.add.at(sm, E[:, 1], X[E[:, 0]])
            X = X + 0.5 * w[:, None] * (sm / np.maximum(deg, 1)[:, None] - X) * (deg > 0)[:, None]
        return X
    Ps = lap(P0, q["it"], w); D = lap(P0 - Ps, q["it2"], w)           # zigzag-free surface + the low-frequency part of the removed detail (no shrink)
    P = Ps + D
    P = P0 + (1 - q["keep"]) * (P - P0)
    mm = mirror_map(P0[bv].astype(np.float32), 2e-4); Q = P[bv]; pos = P0[bv, 0] > 1e-5
    Q[pos] = Q[mm[pos]] * np.array([-1, 1, 1.0]); Q[np.abs(P0[bv, 0]) <= 1e-5, 0] = 0; P[bv] = Q
    set_co(me, P); return w, float(np.linalg.norm(P - P0, axis=1).max())

def body_verts_nolock(o):
    me = o.data; pa = face_parts(o); lk = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lk)
    return np.unique(np.concatenate([list(me.polygons[i].vertices) for i in np.nonzero((pa == 0) & (lk == 0))[0]]))

def remove_lock_ids(o, ids):
    me = o.data; lk = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lk)
    vs = set()
    for i in np.nonzero(np.isin(lk, ids))[0]: vs.update(me.polygons[i].vertices)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in sorted(vs)], context="VERTS"); bm.to_mesh(me); bm.free(); me.update(); return len(vs)

# ---------------- shingles ----------------
SH_U = (0.0, 0.18, 0.38, 0.58, 0.76, 0.9, 1.0)
SH_W = (0.80, 0.95, 1.0, 0.92, 0.72, 0.42, 0.0)        # half-width profile -> feather point (iteration 2: was rounded lobe)
CR_U = (0.0, 0.22, 0.46, 0.7, 0.88, 1.0)
CR_W = (0.85, 1.0, 0.95, 0.75, 0.45, 0.0)

class Union:
    """Body (part 0, lock 0) + already built shingle top surfaces; 'top(p, n)' = topmost hit along -n from above."""
    def __init__(s, o):
        me = o.data; pa = face_parts(o); lk = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lk)
        s.P = co(me).astype(np.float64).tolist(); s.F = [list(me.polygons[i].vertices) for i in np.nonzero((pa == 0) & (lk == 0))[0]]
        s.body = BVHTree.FromPolygons(s.P, s.F); s.extra_P = []; s.extra_F = []; s.u = s.body
        s.VN = vnorm(me).astype(np.float64)
    def add(s, P, F):
        b = len(s.P) + len(s.extra_P); s.extra_P += [tuple(p) for p in P]; s.extra_F += [[b + i for i in f] for f in F]
        s.u = BVHTree.FromPolygons(s.P + s.extra_P, s.F + s.extra_F); s.x = BVHTree.FromPolygons(s.extra_P, [[i - len(s.P) for i in f] for f in s.extra_F])
    def snorm(s, loc, fi):
        from mathutils.interpolate import poly_3d_calc
        vs = s.F[fi]; w = poly_3d_calc([Vector(s.P[i]) for i in vs], loc); n = sum(wi * s.VN[i] for wi, i in zip(w, vs)); return n / np.linalg.norm(n)
    def nearest(s, p, n=None):
        """Body point under p: ray along -n from above (follows the surface, no valley trapping), else nearest. Smooth normal."""
        h = (None,)
        if n is not None: h = s.body.ray_cast(Vector(p) + Vector(n) * 0.12, -Vector(n), 0.3)
        if h[0] is None: h = s.body.find_nearest(Vector(p))
        return np.array(h[0]), s.snorm(h[0], h[2])
    def top(s, p, n):
        n = Vector(n); h = s.u.ray_cast(Vector(p) + n * 0.15, -n, 0.3)
        if h[0] is None: h = s.body.find_nearest(Vector(p))
        return np.array(h[0])
    def lift(s, b, n, clear):
        """Height of the topmost earlier shingle above body point b (along n) + clearance, 0 if none."""
        if not s.extra_P: return 0.0
        n = Vector(n); h = s.x.ray_cast(Vector(b) + n * 0.2, -n, 0.22)
        return 0.0 if h[0] is None else max(float((h[0] - Vector(b)).dot(n)) + clear, 0.0)

def shingle(U_, root, flow, L, W, q, UW=SH_U, WP=SH_W, ncol=5, mid=False):
    """Conformed shingle grid. Returns (top verts [rows][cols] + tip, skirt bottoms, s/t params). Path marched on the body surface."""
    h = U_.body.ray_cast(Vector((root[0], root[1], 4.0)), Vector((0, 0, -1.0)), 6.0); c, n = np.array(h[0]), U_.snorm(h[0], h[2]); f = np.array(flow, np.float64)
    us = np.linspace(0, 1, 25); pts = [c]; nrm_ = [n]
    for k in range(1, len(us)):
        d = f - nrm_[-1] * (f @ nrm_[-1]); d /= np.linalg.norm(d)
        p, nn = U_.nearest(pts[-1] + d * L / 24, nrm_[-1]); pts.append(p); nrm_.append(nn)
    pts = np.array(pts); nrm_ = np.array(nrm_)
    G = []
    for k, u in enumerate(UW):
        i = int(round(u * 24)); cc = pts[i]; nn = nrm_[i]; tg = pts[min(i + 1, 24)] - pts[max(i - 1, 0)]; tg -= nn * (tg @ nn); tg /= np.linalg.norm(tg)
        sd = np.cross(tg, nn); sd /= np.linalg.norm(sd); hw = 0.5 * W * WP[k]
        h = -q["sink"] + (q["htip"] + q["sink"]) * u ** q["hpow"]; row = []
        for v in (np.linspace(-1, 1, ncol) if WP[k] > 0 else [0.0]):
            b, bn = U_.nearest(cc + sd * hw * v, nn)
            if mid and abs(v) < 1e-9: b[0] = 0.0; bn[0] = 0.0; bn /= np.linalg.norm(bn)
            row.append([b, bn, h + q["dome"] * (1 - v * v) * math.sin(math.pi * min(u * 1.2, 1.0)), U_.lift(b, bn, q["clear"]), u, v])
        G.append(row)
    Lf = np.array([[r[3] for r in row] if len(row) > 1 else [row[0][3]] * ncol for row in G])     # drape: dilated smoothing of the lift field
    for _ in range(q.get("drape", 3)):
        S = Lf.copy(); S[1:] += Lf[:-1]; S[:-1] += Lf[1:]; S[:, 1:] += Lf[:, :-1]; S[:, :-1] += Lf[:, 1:]
        cnt = np.ones_like(Lf); cnt[1:] += 1; cnt[:-1] += 1; cnt[:, 1:] += 1; cnt[:, :-1] += 1; Lf = np.maximum(Lf, S / cnt)
    rows = []
    for k, row in enumerate(G):
        rows.append([(b + bn * (hv + Lf[k, j if len(row) > 1 else ncol // 2]), b + bn * (Lf[k, j if len(row) > 1 else ncol // 2] - q["skirt"]), u, v)
                     for j, (b, bn, hv, lf, u, v) in enumerate(row)])
    return rows

def add_shingle(bm, rows, lay, lid):
    """Top grid + tip fan + buried skirt along the outline (root edge open/buried). Returns new top-surface tris for the Union."""
    part, lock, ss_, st_, sb_ = lay; V = []; B = []
    for row in rows:
        V.append([bm.verts.new(p) for p, b, u, v in row]); B.append([bm.verts.new(b) for p, b, u, v in row])
        for vt, vb, (p, b, u, v) in zip(V[-1], B[-1], row):
            vt[ss_] = u; vt[st_] = v; vb[ss_] = u; vb[st_] = v; vb[sb_] = 1.0           # skirt bottom: same (s,t) as its rim vertex, sh_b = 1
    nc = len(V[0]); top = []; sk = {0: [], 1: []}
    for k in range(len(V) - 1):
        if len(V[k + 1]) == 1: top += [(V[k][j], V[k][j + 1], V[k + 1][0]) for j in range(nc - 1)]
        else: top += [(V[k][j], V[k][j + 1], V[k + 1][j + 1], V[k + 1][j]) for j in range(nc - 1)]
        for side, (j, jn) in enumerate(((0, 0), (nc - 1, len(V[k + 1]) - 1))): sk[side].append((V[k][j], V[k + 1][jn], B[k + 1][jn], B[k][j]))
    A = lambda v: np.array(v.co)
    def nrm_of(f): return np.cross(A(f[1]) - A(f[0]), A(f[-1]) - A(f[0]))
    km = len(V) // 2; up = np.array(rows[km][nc // 2][0]) - np.array(rows[km][nc // 2][1])
    flip = np.dot(nrm_of(top[(km - 1) * (nc - 1) + nc // 2]), up) < 0
    top = [bm.faces.new(f[::-1] if flip else f) for f in top]; skirt = []
    for side in (0, 1):
        f0 = sk[side][1]; out = A(f0[0]) - A(V[1][nc // 2]); fl = np.dot(nrm_of(f0), out) < 0
        skirt += [bm.faces.new(f[::-1] if fl else f) for f in sk[side]]
    rs = [(V[0][j], V[0][j + 1], B[0][j + 1], B[0][j]) for j in range(nc - 1)]          # root skirt (closes a root lifted over an earlier shingle)
    fl = np.dot(nrm_of(rs[nc // 2 - 1]), A(V[0][nc // 2]) - A(V[1][nc // 2])) < 0
    skirt += [bm.faces.new(f[::-1] if fl else f) for f in rs]
    for f in top + skirt: f[part] = 0; f[lock] = lid; f.smooth = True
    return [[tuple(v.co) for v in f.verts] for f in top]

def build_mantle(gk, specs, crest, q, qc):
    """specs: [(name, root, flow, L, W)] -x side in build order (posterior first). crest: [(root_y, L, W)] midline, posterior first.
    Builds object 'MT_Shingles' (L shingles + exact mirror + crest)."""
    U_ = Union(gk); bm = bmesh.new()
    lay = (bm.faces.layers.int.new("part"), bm.faces.layers.int.new("lock"), bm.verts.layers.float.new("sh_s"), bm.verts.layers.float.new("sh_t"), bm.verts.layers.float.new("sh_b"))
    for k, (nm, root, flow, L, W) in enumerate(specs):
        rows = shingle(U_, root, flow, L, W, q); tf = add_shingle(bm, rows, lay, 101 + k)
        pts = [p for f in tf for p in f]; fs = []; o = 0
        for f in tf: fs.append(list(range(o, o + len(f)))); o += len(f)
        U_.add(pts, fs)
    d = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
    for v in [g for g in d["geom"] if isinstance(g, bmesh.types.BMVert)]: v.co.x = -v.co.x
    nf = [g for g in d["geom"] if isinstance(g, bmesh.types.BMFace)]; bmesh.ops.reverse_faces(bm, faces=nf)
    for fc in nf: fc[lay[1]] += 1000
    pts = [tuple(v.co) for f in nf for v in f.verts]; fs = []; o = 0
    for f in nf: fs.append(list(range(o, o + len(f.verts)))); o += len(f.verts)
    U_.add(pts, fs)
    for k, (y, L, W, nc_) in enumerate(crest):
        rows = shingle(U_, (0.0, y, 4.0), (0, 1.0, -0.1), L, W, qc, UW=CR_U, WP=CR_W, ncol=nc_, mid=True)
        for r in rows:                                    # exact midline symmetry
            for j in range(len(r) // 2):
                (pl, bl, u, v) = r[j]; r[-1 - j] = (pl * np.array([-1, 1, 1]), bl * np.array([-1, 1, 1]), u, -v)
            r[len(r) // 2] = tuple([r[len(r) // 2][0] * np.array([0, 1, 1]), r[len(r) // 2][1] * np.array([0, 1, 1])] + list(r[len(r) // 2][2:]))
        tf = add_shingle(bm, rows, lay, 151 + k); pts = [p for f in tf for p in f]; fs = []; o = 0
        for f in tf: fs.append(list(range(o, o + len(f)))); o += len(f)
        U_.add(pts, fs)
    me = bpy.data.meshes.new("MT_Shingles"); bm.to_mesh(me); bm.free()
    return new_obj("MT_Shingles", me)

SCR = r"C:/Temp/kit"
DBGV = {"top": (0.01, 89.9, 5.0, (0, -0.1, 1.0), 45), "mobaclose": (45, 55, 5.2, (0, -0.25, 1.15), 45), "front": (0, 8, 7.5, (0, 0.2, 0.9), 50),
        "body34": (40, 18, 8.5, (0, 0.2, 0.9), 50), "frontclose": (0, 8, 4.5, (0, -0.2, 1.2), 50), "side": (90, 10, 6.0, (0, 0.0, 1.0), 50)}
def dbg_render(prefix, views, test=True, wings=True):
    """Scratch renders; test=True swaps GAME_Kit for MT_test+MT_Shingles."""
    gk = bpy.data.objects["GAME_Kit"]; old = kit.RENDERS; kit.RENDERS = SCR; kit.VIEWS.update(DBGV)
    W = ("GAME_wingF_L", "GAME_wingH_L", "GAME_wingF_R", "GAME_wingH_R", "GAME_Cards")
    if test: gk.hide_render = True
    if not wings:
        for n in W: bpy.data.objects[n].hide_render = True
    try: return render_game(prefix, views)
    finally:
        kit.RENDERS = old; gk.hide_render = False
        for n in W: bpy.data.objects[n].hide_render = False

def hidden_body_faces(o, sh, erode=1):
    """Body faces (part 0, lock 0) completely under shingle tops (vertex ray along +n hits a shingle face from below), eroded, mirror-ANDed."""
    me = o.data; P = co(me).astype(np.float64); N = vnorm(me).astype(np.float64); bv = body_verts_nolock(o)
    sm = sh.data; SP = co(sm).tolist(); SF = [list(p.vertices) for p in sm.polygons]; T = BVHTree.FromPolygons(SP, SF)
    hid = np.zeros(len(P), bool)
    for i in bv:
        n = Vector(N[i]); h = T.ray_cast(Vector(P[i]) + n * 0.002, n, 0.25)
        if h[0] is not None and h[1].dot(n) > 0: hid[i] = True
    mm = mirror_map(P[bv].astype(np.float32), 2e-4); hb = hid[bv]; hid[bv] = hb & hb[mm]
    E = edges(me)
    for _ in range(erode):
        bad = ~hid; nb = np.zeros(len(P), bool); np.logical_or.at(nb, E[:, 0], bad[E[:, 1]]); np.logical_or.at(nb, E[:, 1], bad[E[:, 0]]); hid &= ~nb
    pa = face_parts(o); lk = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lk)
    return [i for i in np.nonzero((pa == 0) & (lk == 0))[0] if hid[list(me.polygons[i].vertices)].all()]

def delete_faces(o, fids):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in fids], context="FACES_ONLY")
    lv = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=lv, context="VERTS"); bm.to_mesh(o.data); bm.free(); o.data.update()

# ---------------- commit into GAME_Kit ----------------
QS = dict(nz0=-0.05, nz1=0.25, y0=-1.08, y1=0.65, z0=1.05, fy0=0.35, fy1=0.65, it=30, it2=30, keep=0.2)
SPECS = [("S1", (-0.42, -0.56), (-1, 0.3, -0.45), 0.62, 0.38), ("S2", (-0.33, -0.48), (-0.9, 0.5, -0.4), 0.64, 0.40),
         ("S3", (-0.25, -0.36), (-0.45, 1, -0.25), 0.76, 0.40), ("S4", (-0.17, -0.22), (-0.18, 1, -0.2), 0.70, 0.34)]
CREST = [(0.10, 0.40, 0.17, 3), (-0.22, 0.40, 0.20, 3), (-0.52, 0.40, 0.28, 5), (-0.76, 0.34, 0.32, 5)]
QSH = dict(sink=0.02, htip=0.05, hpow=0.8, dome=0.008, skirt=0.025, clear=0.012); QCR = dict(QSH, dome=0.03)

def sh_mask(o):
    lk = np.zeros(len(o.data.polygons), np.int32); o.data.attributes["lock"].data.foreach_get("value", lk); return ((lk >= 101) & (lk <= 199)) | (lk >= 1101)

def commit_geometry(gk):
    """locks 6/7 out, soften, shingles, hidden body faces deleted, shingles joined (part 0, lock 101+). Returns tri counts."""
    n0 = ntris(gk); remove_lock_ids(gk, [6, 7, 1006, 1007]); soften(gk, QS)
    sh = build_mantle(gk, SPECS, CREST, QSH, QCR); hf = hidden_body_faces(gk, sh, erode=0); delete_faces(gk, hf)
    for x in bpy.context.view_layer.objects: x.select_set(False)
    gk.select_set(True); sh.select_set(True); bpy.context.view_layer.objects.active = gk
    with bpy.context.temp_override(active_object=gk, object=gk, selected_objects=[gk, sh], selected_editable_objects=[gk, sh]):
        bpy.ops.object.join()
    return dict(before=n0, after=ntris(gk), hidden=len(hf))

def shingle_weights(gk, it=4):
    """Shingle verts: barycentric nearest-skin weights from the body (part 0, lock 0), smoothed along the shingle, exact L/R mirror."""
    from mathutils.interpolate import poly_3d_calc
    me = gk.data; W, names = read_weights(gk); P = co(me); pa = face_parts(gk)
    lk = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lk)
    bf = [list(me.polygons[i].vertices) for i in np.nonzero((pa == 0) & (lk == 0))[0]]; T = BVHTree.FromPolygons(P.tolist(), bf)
    sv = np.unique(np.concatenate([list(me.polygons[i].vertices) for i in np.nonzero(sh_mask(gk))[0]]))
    for v in sv:
        loc, nor, fi, d = T.find_nearest(Vector(P[v])); vs = bf[fi]; b = poly_3d_calc([Vector(P[j]) for j in vs], loc)
        W[v] = sum(bi * W[j] for bi, j in zip(b, vs))
    E = edges(me); E = E[np.isin(E[:, 0], sv) & np.isin(E[:, 1], sv)]; deg = np.bincount(E.ravel(), minlength=len(P))
    for _ in range(it):
        s = np.zeros_like(W); np.add.at(s, E[:, 0], W[E[:, 1]]); np.add.at(s, E[:, 1], W[E[:, 0]])
        W[sv] = 0.5 * W[sv] + 0.5 * s[sv] / np.maximum(deg[sv], 1)[:, None]
    perm = [names.index(swap_lr(n)) for n in names]; mm = mirror_map(P[sv], 2e-4); Q = W[sv]
    pos = P[sv, 0] > 1e-5; ctr = np.abs(P[sv, 0]) <= 1e-5
    Q[pos] = Q[mm[pos]][:, perm]; Q[ctr] = 0.5 * (Q[ctr] + Q[ctr][:, perm]); W[sv] = Q
    write_weights(gk, W, names, max_inf=4); return int(len(sv))

def unwrap_shingles(gk, dens=1.0):
    """L shingle/crest TOP faces: seam down the centre column (2 strips each), ANGLE_BASED unwrap, packed into free atlas space.
    Skirt loops take their rim vertex's UV (rim colour on the edge). R shingles SHARE the mirrored L islands (symmetric paint)."""
    me = gk.data; lk = np.zeros(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", lk)
    A = {k: fattr(me, k) for k in ("sh_s", "sh_t", "sh_b")}; nP = len(me.polygons)
    lt = np.zeros(nP, np.int32); me.polygons.foreach_get("loop_total", lt); CV = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", CV)
    shf = sh_mask(gk); skirt = np.array([shf[i] and A["sh_b"][list(me.polygons[i].vertices)].max() > 0.5 for i in range(nP)])
    lsel = (lk >= 101) & (lk <= 199); rsel = lk >= 1101; top = lsel & ~skirt
    bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv["UVMap"]; bm.faces.ensure_lookup_table()
    for e in bm.edges:
        if all(shf[f.index] for f in e.link_faces) and all(abs(A["sh_t"][v.index]) < 1e-5 and A["sh_b"][v.index] < 0.5 for v in e.verts): e.seam = True
    bm.to_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not top[f.index]], context="FACES"); tm = bpy.data.meshes.new("_uvtmp"); bm.to_mesh(tm); bm.free()
    to = bpy.data.objects.new("_uvtmp", tm); bpy.context.scene.collection.objects.link(to)     # unwrap a top-only copy: no pins, no atlas repack
    for x in bpy.context.view_layer.objects: x.select_set(False)
    bpy.context.view_layer.objects.active = to; to.select_set(True)
    with bpy.context.temp_override(**view3d_ctx(to)):
        kit_sel(to, np.ones(len(tm.polygons), bool)); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
        bpy.ops.object.mode_set(mode="OBJECT")
    tu = np.zeros(len(tm.loops) * 2, np.float32); tm.uv_layers["UVMap"].data.foreach_get("uv", tu); bpy.data.objects.remove(to); bpy.data.meshes.remove(tm)
    ll = np.repeat(top, lt); lsh = np.repeat(shf, lt); assert ll.sum() * 2 == len(tu)
    u_new = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", u_new); u_new = u_new.reshape(-1, 2); u_new[ll] = tu.reshape(-1, 2)
    me.uv_layers["UVMap"].data.foreach_set("uv", u_new.ravel())
    pa = face_parts(gk); db = uv_density(gk, np.nonzero((pa == 0) & (lk == 0))[0])[0]; dl = uv_density(gk, np.nonzero(top)[0])[0]
    uv = u_new; uv[ll] *= dens * db / dl; uv[lsh & ~ll] = 0.0; me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel())
    res = pack_into_free(gk, np.nonzero(top)[0], R=1024, margin=3)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    vuv = {int(CV[l]): uv[l].copy() for l in np.nonzero(ll)[0]}
    for i in np.nonzero(lsel & skirt)[0]:
        vs = list(me.polygons[i].vertices); tops = [v for v in vs if A["sh_b"][v] < 0.5]
        for l in me.polygons[i].loop_indices:
            v = CV[l]; src = v if A["sh_b"][v] < 0.5 else min(tops, key=lambda t_: abs(A["sh_s"][t_] - A["sh_s"][v]) + abs(A["sh_t"][t_] - A["sh_t"][v]))
            uv[l] = vuv[src]
    me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel()); mirror_uvs(gk, lsel, rsel); return res

def mirror_uvs(gk, lsel, rsel):
    """Copy L shingle loop UVs onto the mirrored R loops: mirrored face by centroid, then loop by mirrored vertex (seam-safe)."""
    from mathutils import kdtree
    me = gk.data; P = co(me); CV = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", CV)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    lf = np.nonzero(lsel)[0]; cen = lambda i: P[list(me.polygons[i].vertices)].mean(0)
    kd = kdtree.KDTree(len(lf))
    for k, i in enumerate(lf): kd.insert(Vector(cen(i)), k)
    kd.balance(); worst = 0.0
    for i in np.nonzero(rsel)[0]:
        _, k, d = kd.find(Vector(cen(i) * np.array([-1, 1, 1]))); j = lf[k]; worst = max(worst, d)
        Lls = list(me.polygons[j].loop_indices); LP = P[CV[Lls]] * np.array([-1, 1, 1])
        for l in me.polygons[i].loop_indices:
            m = int(np.argmin(np.linalg.norm(LP - P[CV[l]], axis=1))); uv[l] = uv[Lls[m]]
    me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel()); return worst

def eval_P(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); m = oe.to_mesh()
    P = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", P); P = P.reshape(-1, 3) @ np.array(o.matrix_world)[:3, :3].T + np.array(o.matrix_world)[:3, 3]
    oe.to_mesh_clear(); return P

def pose_check(gk, rig, name, hinge=(-0.36, 0.16, 1.21)):
    """Pose -> shingle overlaps with wings (root zone r<0.48 from the hinge excluded) and head, shingle edge stretch."""
    pose_test(rig, name); me = gk.data; P = eval_P(gk); P0 = co(me); sel = sh_mask(gk); pa = face_parts(gk)
    SF = [list(me.polygons[i].vertices) for i in np.nonzero(sel)[0]]; T = BVHTree.FromPolygons(P.tolist(), SF)
    out = {}
    for wn in ("GAME_wingF_L", "GAME_wingH_L", "GAME_wingF_R", "GAME_wingH_R"):
        w = bpy.data.objects[wn]; WP = eval_P(w); WF = [list(p.vertices) for p in w.data.polygons]
        hits = T.overlap(BVHTree.FromPolygons(WP.tolist(), WF)); hg = np.array(hinge) * np.array([1 if wn.endswith("L") else -1, 1, 1])
        far = [h for h in hits if np.linalg.norm(P[SF[h[0]]].mean(0) - hg) > 0.48]; out[wn] = len(far)
    HF = [list(me.polygons[i].vertices) for i in np.nonzero(pa == 1)[0]]; out["head"] = len(T.overlap(BVHTree.FromPolygons(P.tolist(), HF)))
    E = edges(me); sv = np.zeros(len(P0), bool); sv[np.unique(np.concatenate(SF))] = True; E = E[sv[E[:, 0]] & sv[E[:, 1]]]
    r = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1) / np.maximum(np.linalg.norm(P0[E[:, 0]] - P0[E[:, 1]], axis=1), 1e-6)
    out["stretch"] = [round(float(r.min()), 2), round(float(r.max()), 2)]; return out

def rebuild(gk, dens=0.5):
    """Full re-run from the stored pre-mantle mesh (GAME_Kit_premantle): geometry, weights, UVs."""
    old = gk.data; new = bpy.data.meshes["GAME_Kit_premantle"].copy(); new.use_fake_user = False; gk.data = new
    bpy.data.meshes.remove(old); new.name = "GAME_Kit"; r = commit_geometry(gk); me = gk.data
    me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    while len(me.materials) > 1: me.materials.pop(index=1)
    me.update(); r["nsv"] = shingle_weights(gk); r["uv"] = unwrap_shingles(gk, dens=dens); return r

SHEETV = {"1moba": (45, 55, 9.0, (0, 0.3, 0.9), 45), "2mobaclose": (45, 55, 5.2, (0, -0.25, 1.15), 45), "3body34": (40, 18, 8.5, (0, 0.2, 0.9), 50),
          "4front": (0, 8, 7.5, (0, 0.2, 0.9), 50), "5wiremoba": (45, 55, 5.2, (0, -0.25, 1.15), 45)}
def sheet_views(tag):
    for k, v in SHEETV.items(): kit.VIEWS[f"{k}_{tag}"] = v
    return [f"{k}_{tag}" for k in SHEETV]
def sheet_order():
    return [f"{k}_{t}" for k in SHEETV for t in ("a", "b")]

def mark_changed(gk):
    """Face attr mt_chg: max vertex move vs GAME_Kit_premantle (faces matched by identical UVs); shingles = 1."""
    from mathutils import kdtree
    me = gk.data; pre = bpy.data.meshes["GAME_Kit_premantle"]
    def fl(m):
        uv = np.zeros(len(m.loops) * 2, np.float32); m.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); P = co(m)
        return [(uv[list(p.loop_indices)], P[list(p.vertices)]) for p in m.polygons]
    A = fl(pre); B = fl(me); sel = sh_mask(gk); kd = kdtree.KDTree(len(A))
    for i, (a, _) in enumerate(A): kd.insert(Vector((*a.mean(0), len(a) * 10.0)), i)
    kd.balance(); chg = np.ones(len(B), np.float32)
    for i, (b, pb) in enumerate(B):
        if not sel[i]: _, j, d = kd.find(Vector((*b.mean(0), len(b) * 10.0))); chg[i] = float(np.linalg.norm(A[j][1] - pb, axis=1).max())
    a = me.attributes.get("mt_chg") or me.attributes.new("mt_chg", "FLOAT", "FACE"); a.data.foreach_set("value", chg); return int((chg > 0.002).sum())
