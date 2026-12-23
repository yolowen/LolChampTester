"""lowpoly2_lib — GAME model geometry pass 2 (kit_champion_lowpoly.blend ONLY). exec after kit_lib + lowpoly_lib.
Body: symmetric (half + mirror), Taubin-relaxed skin + smoothed coat offset + locks only in mane/ruff/mantle/crest.
Work objects LP2_* live in GAME until assembly into GAME_Kit."""
import bpy, bmesh, os, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
MASKS = ["mane", "ruff_a", "ruff_b", "shoulder_low", "wingroot", "fx_crest", "fx_spine", "tail", "abdomen", "thigh",
         "chestcoat_L", "chestcoat_R", "bodycoat", "fx_head"]
LEGS = {"FL": ("leg_FL", "leg_FL_knee", "leg_FL_paw"), "FR": ("leg_FR", "leg_FR_knee", "leg_FR_paw"),
        "HL": ("leg_HL", "leg_HL_knee", "leg_HL_paw"), "HR": ("leg_HR", "leg_HR_knee", "leg_HR_paw")}

def fattr(me, name, vals=None):
    a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
    if vals is None:
        x = np.zeros(len(me.vertices), np.float32); a.data.foreach_get("value", x); return x
    a.data.foreach_set("value", np.asarray(vals, np.float32))

def mirror_half(o, keep_neg=True, weld=1e-4):
    """Bisect at x=0, keep the -x half, mirror it to +x and weld the seam -> exactly symmetric topology."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_outer=keep_neg, clear_inner=not keep_neg)
    for v in bm.verts:
        if abs(v.co.x) < 1e-5: v.co.x = 0.0
    if not keep_neg:
        for v in bm.verts: v.co.x = -v.co.x
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    d = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
    nv = [g for g in d["geom"] if isinstance(g, bmesh.types.BMVert)]; nf = [g for g in d["geom"] if isinstance(g, bmesh.types.BMFace)]
    for v in nv: v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=nf)
    ctr = [v for v in bm.verts if abs(v.co.x) < 1e-5]
    bmesh.ops.remove_doubles(bm, verts=ctr, dist=weld)
    bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update()
    return len(o.data.vertices)

def sym_check(P, tol=1e-4):
    from mathutils import kdtree
    kd = kdtree.KDTree(len(P))
    for i, p in enumerate(P): kd.insert(p, i)
    kd.balance(); bad = 0
    for p in P:
        q = Vector((-p[0], p[1], p[2])); _, j, dd = kd.find(q)
        if dd > tol: bad += 1
    return bad

def taubin(E, P, w, it=20, lam=0.5, mu=-0.53):
    """Volume-preserving Laplacian relax; w (0..1) per-vertex strength."""
    n = len(P); deg = np.bincount(E.ravel(), minlength=n).astype(np.float32); deg = np.maximum(deg, 1)[:, None]; P = P.copy(); w = w[:, None]
    for k in range(it * 2):
        s = np.zeros_like(P); np.add.at(s, E[:, 0], P[E[:, 1]]); np.add.at(s, E[:, 1], P[E[:, 0]])
        P = P + (lam if k % 2 == 0 else mu) * w * (s / deg - P)
    return P

def seg_closest(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return a + t[:, None] * ab, t

def chain_param(P, pts):
    """Closest point on a polyline (pts) -> (axis point, global t 0..1 by length, distance)."""
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; best = np.full(len(P), 1e9); ax = np.zeros_like(P); tt = np.zeros(len(P))
    for k in range(len(pts) - 1):
        c, t = seg_closest(P, pts[k], pts[k + 1]); d = np.linalg.norm(P - c, axis=1); m = d < best
        best[m] = d[m]; ax[m] = c[m]; tt[m] = (L[k] + t[m] * (L[k + 1] - L[k])) / L[-1]
    return ax, tt, best

def bone_pts(rig, names):
    b = rig.data.bones; return np.array([b[names[0]].head_local] + [b[n].tail_local for n in names], np.float64)

LOCKS = {"mane": ((0, 0.75, -0.65), 0.2), "ruff_a": ((0, 0.55, -0.85), 0.18), "ruff_b": ((0, 0.55, -0.85), 0.18),
         "shoulder_low": ((0, 0.45, -0.9), 0.15), "wingroot": ((0, 0.8, -0.6), 0.14), "fx_crest": ((0, 0.9, 0.3), 0.13)}

def leg_fields(o, rig):
    """Per-vertex leg membership (sum of the 3 leg bones' EXP_Body weights), stored as attrs lw_<leg>."""
    me = o.data; P = co(me); names = [b for k in LEGS for b in LEGS[k]]
    Wl, _ = interp_weights(P, bpy.data.objects["EXP_Body"], names)
    for k, (a, b, c) in LEGS.items():
        fattr(me, "lw_" + k, Wl[:, names.index(a)] + Wl[:, names.index(b)] + Wl[:, names.index(c)])

def body_shape(o, rig, p):
    """Rebuild positions from the stored skin P0 (attr-free: obj 'LP2_Body0' positions) -> relaxed + coat + locks."""
    me = o.data; E = edges(me); P0 = co(bpy.data.objects["LP2_Body0"].data).astype(np.float64)
    m = {n: fattr(me, "m_" + n) for n in MASKS}; base = fattr(me, "base"); mx = fattr(me, "mx")
    lw = {k: fattr(me, "lw_" + k) for k in LEGS}; hind = np.maximum(lw["HL"], lw["HR"]); fore = np.maximum(lw["FL"], lw["FR"])
    w = np.ones(len(P0)); w -= (1 - p["w_abd"]) * np.clip(m["abdomen"] * 1.5, 0, 1)
    lockw = np.clip(np.max([m[n] for n in LOCKS], 0) * 1.5, 0, 1); w -= (1 - p["w_lock"]) * lockw
    P = taubin(E, P0, np.clip(w, 0.05, 1), p["it"])
    P = leg_design(P, lw, rig, p)
    P = taubin(E, P, np.clip(np.maximum(hind, fore) * 1.5, 0, 1) * 0.6, 4)
    lm = np.maximum(hind, fore); jw = np.clip(1 - np.abs(lm - 0.5) / 0.35, 0, 1)     # leg/body junction band
    P = taubin(E, P, jw * p.get("junction", 0.0), p.get("junction_it", 10))
    set_co(me, P); N = vnorm(me).astype(np.float64)
    lw2 = np.clip(np.maximum(lockw, m["tail"] * 1.5), 0, 1)
    b = smooth(E, base, p["bit"], 0.5) * (1 - lw2) + np.minimum(smooth(E, np.maximum(base, p["mxk"] * mx), p["lit"], 0.5), p["lmax"]) * lw2
    b *= 1 - np.clip(np.maximum(hind, fore) * 1.5, 0, 1) * (1 - p["hind_coat"]); b = np.minimum(b, p["bmax"])
    P = P + N * b[:, None]; set_co(me, P)
    n = sym_locks(o, P, N, {x: m[x] for x in LOCKS}, LOCKS, amp=p["lock_amp"], seed=p.get("seed", 3))
    return n

def mirror_map(P, tol=1e-4):
    from mathutils import kdtree
    kd = kdtree.KDTree(len(P))
    for i, p in enumerate(P): kd.insert(p, i)
    kd.balance(); mm = np.zeros(len(P), np.int64)
    for i, p in enumerate(P):
        _, j, d = kd.find(Vector((-p[0], p[1], p[2]))); assert d < tol, ("no mirror partner", i, d); mm[i] = j
    return mm

def symmetrize(o, ref_P):
    """Copy the -x half onto +x through the topology mirror map (from symmetric reference positions)."""
    mm = mirror_map(ref_P); P = co(o.data).copy(); R = ref_P
    pos = R[:, 0] > 1e-6; P[pos] = P[mm[pos]] * np.array([-1, 1, 1], np.float32); P[np.abs(R[:, 0]) <= 1e-6, 0] = 0
    set_co(o.data, P); return int(pos.sum())

def ell(a, b, c, s_):
    return a * b / np.sqrt((b * c) ** 2 + (a * s_) ** 2 + 1e-12)

def leg_design(P, lw, rig, p):
    """Replace leg cross-sections by a designed smooth elliptical profile along the bone chain (no lumps).
    p['F'/'H'] = (t knots, lateral radius, front-back radius, front offset(-y), back offset(+y)) ; blend in from the body."""
    P = P.copy()
    for k in LEGS:
        T, RA, RB, OF = p[k[0]]; pts = bone_pts(rig, LEGS[k]); ax, t, d = chain_param(P, pts)
        s = np.clip(lw[k] * 1.6 - 0.3, 0, 1) * np.clip((t - p["t_in"][0]) / (p["t_in"][1] - p["t_in"][0]), 0, 1)
        r = P - ax; seg = np.zeros_like(P)
        for i in range(len(pts) - 1):   # bone direction per vertex (segment of the closest point)
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))] / np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
            m = (t >= L[i] - 1e-9) & (t <= L[i + 1] + 1e-9); seg[m] = (pts[i + 1] - pts[i]) / np.linalg.norm(pts[i + 1] - pts[i])
        r = r - seg * (r * seg).sum(1)[:, None]; rn = r / (np.linalg.norm(r, axis=1)[:, None] + 1e-9)
        lat = np.array([1.0, 0, 0]) * np.sign(pts[0][0]); fw = np.cross(seg, lat); fw /= np.linalg.norm(fw, axis=1)[:, None] + 1e-9
        fw *= np.sign(-fw[:, 1:2] + 1e-9)          # forward = -Y
        c = (rn * lat).sum(1); s_ = (rn * fw).sum(1)
        a = np.interp(t, T, RA); b = np.interp(t, T, RB); R = ell(a, b, c, s_)
        off = np.interp(t, T, OF)                  # + pushes front (-Y) side out, - pushes back side out
        R = R + np.where(s_ > 0, np.maximum(off, 0), np.maximum(-off, 0)) * np.abs(s_) ** 2
        P = P + ((ax + rn * R[:, None]) - P) * s[:, None]
    return P

def sym_locks(o, P, N, M, regions, amp=1.0, seed=3, ring=0.35, spacing=0.85, soft=2):
    """Feather-lock tips modelled into the outline, picked on the -x half and mirrored (symmetric).
    Tip: out along the normal 0.3*size, back along the region flow 0.5*size; 1-ring lifted."""
    me = o.data; E = edges(me); n = len(P); mm = mirror_map(co(bpy.data.objects["LP2_Body0"].data))
    score = np.zeros(n); size = np.full(n, 0.1); flow = np.zeros((n, 3))
    for g, (fl, sz) in regions.items():
        w = M[g]; bt = w > score; score[bt] = w[bt]; size[bt] = sz; flow[bt] = fl
    half = P[:, 0] <= 1e-6
    tips = pick_spaced(P.astype(np.float32), np.where((score > 0.3) & half, score, 0), spacing * size, seed)
    nbr = [[] for _ in range(n)]
    for a, b in E: nbr[a].append(b); nbr[b].append(a)
    off = np.zeros((n, 3))
    for i in tips:
        f = flow[i] - N[i] * (flow[i] @ N[i]); f /= np.linalg.norm(f) + 1e-9
        a = 0.42 * size[i] * score[i] * amp; b = 0.6 * size[i] * score[i] * amp
        off[i] += N[i] * a + f * b
        r1 = set(nbr[i]); r2 = {k for j in r1 for k in nbr[j]} - r1 - {i}
        for j in r1: off[j] += N[j] * a * 0.6 + f * b * 0.45
        for j in r2: off[j] += N[j] * a * 0.2 + f * b * 0.12
    S = np.array([-1, 1, 1.0]); pos = P[:, 0] > 1e-6
    off = smooth(E, off, soft, 0.3); off[pos] = off[mm[pos]] * S
    P2 = P + off; set_co(me, P2); return len(tips)

# ---------------- paws ----------------
def bm_ellipsoid(bm, M, segs, rings, part, flat_z=None, layer=None):
    """UV ellipsoid (unit sphere transformed by 4x4 M); optional world floor clamp; tags faces with part."""
    r = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=M)
    vs = r["verts"]
    if flat_z is not None:
        for v in vs: v.co.z = max(v.co.z, flat_z)
    fs = {f for v in vs for f in v.link_faces}
    for f in fs: f[layer] = part
    return vs, fs

def frame(c, f, s, z=(0, 0, 1)):
    M = Matrix.Identity(4); M.col[0][:3] = s; M.col[1][:3] = f; M.col[2][:3] = z; M.translation = c; return M

def bm_talon(bm, base, d, down, L, r0, part, layer, sides=4, segs=3):
    """Hooked claw: rings along a curve bending toward `down`, tapering to a point."""
    d = Vector(d).normalized(); down = Vector(down).normalized(); side = d.cross(down).normalized(); rings = []
    for k in range(segs):
        u = k / segs; c = Vector(base) + d * (L * u) + down * (L * 0.55 * u * u); t = (d + down * (1.1 * u)).normalized()
        a = side; b = t.cross(a).normalized(); r = r0 * (1 - u * 0.8)
        rings.append([bm.verts.new(c + (a * math.cos(2 * math.pi * j / sides) + b * math.sin(2 * math.pi * j / sides)) * r) for j in range(sides)])
    tip = bm.verts.new(Vector(base) + d * L + down * (L * 0.62)); fs = []
    for k in range(segs - 1):
        for j in range(sides):
            j2 = (j + 1) % sides; fs.append(bm.faces.new((rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j])))
    for j in range(sides): fs.append(bm.faces.new((rings[-1][j], rings[-1][(j + 1) % sides], tip)))
    fs.append(bm.faces.new(list(reversed(rings[0]))))
    for f in fs: f[layer] = part
    return fs

def build_paw(bm, layer, J, T, side_sign, q):
    """One paw at bone joint J (paw head) toward T (paw tail). q = dict of sizes. Parts: 8 paw, 9 pads, 6 talons."""
    J = Vector(J); T = Vector(T); f = Vector((T.x - J.x, T.y - J.y, 0)).normalized(); s = f.cross(Vector((0, 0, 1))).normalized()
    if s.x * side_sign < 0: s = -s                                     # s = lateral outward
    g = Vector((J.x, J.y, 0.0)) + f * q["shift"]; z0 = q["floor"]; out = {}
    M = frame(g + f * 0.0 + Vector((0, 0, q["palm"][2] * 0.9 + z0)), f * q["palm"][1], s * q["palm"][0], Vector((0, 0, q["palm"][2])))
    pv, _ = bm_ellipsoid(bm, M, 8, 5, 8, z0, layer); pc = M.translation.copy()
    for v in pv:                                                        # taper the palm top into the wrist (no cuff)
        h = max((v.co.z - pc.z) / q["palm"][2], 0.0); d = v.co - pc; d.z = 0; v.co -= d * (q.get("taper", 0.0) * h)
    for i, (ls, fb, ang) in enumerate(q["toes"]):
        dirv = (f * math.cos(ang) + s * math.sin(ang)).normalized(); side = dirv.cross(Vector((0, 0, 1))).normalized()
        c = g + s * ls + f * fb + dirv * q["toe"][1] * 0.6 + Vector((0, 0, q["toe"][2] * 0.85 + z0))
        vs, _ = bm_ellipsoid(bm, frame(c, dirv * q["toe"][1], side * q["toe"][0], Vector((0, 0, q["toe"][2]))), 6, 4, 8, z0, layer)
        for v in vs:                                                    # knuckle bump: raise the top, back half of the toe
            rel = v.co - c; u = rel.dot(dirv) / q["toe"][1]; h = rel.z / q["toe"][2]
            if h > 0.3: v.co.z += q["knuckle"] * math.exp(-((u + 0.15) / 0.45) ** 2) * h
        pc = c + dirv * q["toe"][1] * 0.25 + Vector((0, 0, -q["toe"][2] * 0.55))
        bm_ellipsoid(bm, frame(pc, dirv * q["pad"][1], side * q["pad"][0], Vector((0, 0, q["pad"][2]))), 5, 3, 9, z0 - 0.004, layer)
        tb = c + dirv * q["toe"][1] * 0.82 + Vector((0, 0, q["toe"][2] * 0.05))
        bm_talon(bm, tb, dirv, Vector((0, 0, -1)), q["claw"][0], q["claw"][1], 6, layer)
    mc = g + f * q["mpad"][3] + Vector((0, 0, z0 + q["mpad"][2] * 0.4))
    bm_ellipsoid(bm, frame(mc, f * q["mpad"][1], s * q["mpad"][0], Vector((0, 0, q["mpad"][2]))), 6, 3, 9, z0 - 0.004, layer)
    if q.get("carpal"):
        cp = Vector(J) + f * q["carpal"][3] + Vector((0, 0, q["carpal"][4]))
        bm_ellipsoid(bm, frame(cp, f * q["carpal"][1], s * q["carpal"][0], Vector((0, 0, q["carpal"][2]))), 5, 3, 9, None, layer)
    return g, f, s

def build_paws(rig, qF, qH):
    bm = bmesh.new(); layer = bm.faces.layers.int.new("part"); frames = {}
    for k in ("FL", "HL"):
        b = rig.data.bones[LEGS[k][2]]; q = qF if k[0] == "F" else qH
        frames[k] = build_paw(bm, layer, b.head_local, b.tail_local, -1, q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    d = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
    for v in [g for g in d["geom"] if isinstance(g, bmesh.types.BMVert)]: v.co.x = -v.co.x
    bmesh.ops.reverse_faces(bm, faces=[g for g in d["geom"] if isinstance(g, bmesh.types.BMFace)])
    me = bpy.data.meshes.new("LP2_Paws"); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = new_obj("LP2_Paws", me); return o, frames

def cut_feet(o, rig, zc, rad=0.32):
    """Delete body faces below zc around each paw joint and cap the leg ends (caps sit inside the new palms)."""
    bm = bmesh.new(); bm.from_mesh(o.data); J = [Vector(rig.data.bones[LEGS[k][2]].head_local) for k in LEGS]
    def near(v): return any((Vector((v.co.x - j.x, v.co.y - j.y)).length < rad) for j in J)
    dl = [f for f in bm.faces if all(v.co.z < zc and near(v) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dl, context="FACES")
    bnd = [e for e in bm.edges if e.is_boundary]; r = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
    bmesh.ops.triangulate(bm, faces=r["faces"])
    bm.to_mesh(o.data); bm.free(); o.data.update(); return len(dl), len(r["faces"])

# ---------------- assembly + weights ----------------
def clean_piece(o, part=None):
    me = o.data
    for a in [a.name for a in me.attributes if not a.name.startswith(".") and a.name not in ("position", "sharp_face", "part")]:
        me.attributes.remove(me.attributes[a])
    if part is not None:
        if "part" in me.attributes: me.attributes.remove(me.attributes["part"])
        me.attributes.new("part", "INT", "FACE").data.foreach_set("value", np.full(len(me.polygons), part, np.int32))
    me.materials.clear(); me.materials.append(bpy.data.materials["M_Game_Body"])
    for p in me.polygons: p.use_smooth = True

def body_weights(P, names, it=2):
    W, _ = interp_weights(P, bpy.data.objects["EXP_Body"], names); return W

def paw_weights(P, rig, names):
    W = np.zeros((len(P), len(names)), np.float32); J = {k: np.array(rig.data.bones[LEGS[k][2]].head_local) for k in LEGS}
    for i, p in enumerate(P):
        k = min(J, key=lambda kk: np.linalg.norm((p - J[kk])[:2])); hi = np.clip((p[2] - (J[k][2] + 0.02)) / 0.06, 0, 1)
        W[i, names.index(LEGS[k][2])] = 1 - 0.6 * hi; W[i, names.index(LEGS[k][1])] = 0.6 * hi
    return W

def assemble(rig, keep_old_parts=(5, 7)):
    gk = bpy.data.objects["GAME_Kit"]; names = [g.name for g in gk.vertex_groups]
    old = bpy.data.objects.new("LP2_Old", gk.data.copy()); gcol().objects.link(old)
    for g in gk.vertex_groups: old.vertex_groups.new(name=g.name)
    pa = face_parts(old); bm = bmesh.new(); bm.from_mesh(old.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if pa[f.index] not in keep_old_parts], context="FACES"); bm.to_mesh(old.data); bm.free()
    pieces = [("LP2_BodyCut", 0), ("LP2_Head", 1), ("LP2_Eyes", 2), ("LP2_Beak", 4), ("LP2_Paws", None)]
    objs = []
    for nm, part in pieces:
        src = bpy.data.objects[nm]; o = bpy.data.objects.new(nm + "_j", src.data.copy()); gcol().objects.link(o); clean_piece(o, part)
        P = co(o.data)
        if part == 0: W = body_weights(P, names); W = smooth(edges(o.data), W, 2, 0.3)
        elif part is None: W = paw_weights(P, rig, names)
        else: W = np.zeros((len(P), len(names)), np.float32); W[:, names.index("head")] = 1
        write_weights(o, W, names, max_inf=4); objs.append(o)
    clean_piece(old); Wo, _ = read_weights(old, names); write_weights(old, Wo, names, max_inf=4); objs.append(old)
    for o in objs: o.hide_set(False); o.hide_viewport = False
    with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_editable_objects=objs, selected_objects=objs):
        bpy.ops.object.join()
    j = objs[0]; Wj, _ = read_weights(j, names); newme = j.data
    oldme = gk.data; gk.data = newme; newme.name = "GAME_Kit"; write_weights(gk, Wj, names)
    bpy.data.objects.remove(j)
    if oldme.users == 0: bpy.data.meshes.remove(oldme)
    return ntris(gk), len(newme.vertices)

def pose_crouch_planted(rig, drop=0.14):
    """Lower the whole body (root/hips world translate) and bend each leg (upper +a, knee -2a, paw +a about world X,
    sign per fore/hind) until its paw tail is back on its rest height -> paws planted."""
    pose_rest(rig); pb = rig.pose.bones; root = [b for b in pb if b.parent is None]
    for b in root:
        M = b.matrix.copy(); M.translation.z -= drop; b.matrix = M
    bpy.context.view_layer.update(); out = {}
    for k in LEGS:
        up, kn, pw = LEGS[k]; z0 = rig.data.bones[pw].tail_local.z; s = 1 if k[0] == "F" else -1
        base = {n: pb[n].matrix_basis.copy() for n in (up, kn, pw)}
        def tipz(a):
            for n in (up, kn, pw): pb[n].matrix_basis = base[n]
            bpy.context.view_layer.update()
            for n, f in ((up, 1), (kn, -2), (pw, 1)): rot_world(rig, n, "X", s * f * a)
            return (rig.matrix_world @ pb[pw].tail).z
        lo, hi = 0.0, 70.0
        for _ in range(14):
            mid = 0.5 * (lo + hi)
            if tipz(mid) < z0: lo = mid
            else: hi = mid
        out[k] = round(lo, 1); tipz(lo)
    return out

def swap_lr(n):
    for a, b in (("_FL", "_FR"), ("_HL", "_HR"), ("_L", "_R")):
        if a in n: return n.replace(a, b)
        if b in n: return n.replace(b, a)
    return n

def mirror_weights(o, parts=(0,), src_neg=True):
    """Copy -x side weights onto +x through the vertex mirror map (bone names L<->R swapped) for the given parts."""
    W, names = read_weights(o); pa = face_parts(o); P = co(o.data)
    fv = np.unique(np.concatenate([list(o.data.polygons[i].vertices) for i in np.nonzero(np.isin(pa, parts))[0]]))
    mm = mirror_map(P[fv], 2e-4); perm = [names.index(swap_lr(n)) for n in names]
    tgt = P[fv, 0] > 1e-5 if src_neg else P[fv, 0] < -1e-5
    W2 = W.copy(); W2[fv[tgt]] = W[fv[mm[tgt]]][:, perm]
    ctr = np.abs(P[fv, 0]) <= 1e-5; Wc = W[fv[ctr]]; W2[fv[ctr]] = 0.5 * (Wc + Wc[:, perm])
    write_weights(o, W2, names, max_inf=4); return int(tgt.sum())

# ---------------- albedo composite + Artist layers ----------------
FILL = {6: (0.10, 0.09, 0.12), 9: (0.30, 0.21, 0.29)}       # talons: dark slate; pads: dusky mauve (linear)

def save_png(arr, path):
    h, w = arr.shape[:2]; a = np.ones((h, w, 4), np.float32); a[..., :arr.shape[2]] = arr if arr.ndim == 3 else arr[..., None]
    if arr.ndim == 3 and arr.shape[2] == 1: a[..., 1] = a[..., 2] = a[..., 0]
    im = bpy.data.images.new("_png", w, h, alpha=True); im.pixels.foreach_set(np.clip(a, 0, 1).ravel())
    im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im); return path

def blur(x, m, it=3):
    x = x * m[..., None]; w = m.astype(np.float32)
    for _ in range(it):
        s = x.copy(); k = w.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): s += np.roll(x, (dy, dx), (0, 1)); k += np.roll(w, (dy, dx), (0, 1))
        x = s / np.maximum(k, 1e-6)[..., None] * (k > 0)[..., None]; w = (k > 0).astype(np.float32)
    return x

def build_albedo(p):
    out, m = composite_albedo(p)
    part = np.rint(np.load(os.path.join(LP_DIR, "bake_part.npy"))[..., 0] * 10).astype(np.int32)
    pm = np.load(os.path.join(LP_DIR, "bake_part.npy"))[..., 3] > 0.5
    ao = np.load(os.path.join(LP_DIR, "bake_ao.npy")); ao = np.where(ao[..., 3] > 0.5, ao[..., 0], 1.0)
    for k, c in FILL.items():
        s = pm & (part == k); out[s] = np.array(c) * (0.55 + 0.45 * ao[s])[:, None] * p["gain"]
    return dilate(np.clip(out, 0, 1), pm, 40), pm, part

def write_layers(p):
    """Albedo -> T_Kit_Game_Albedo (+repack); Artist layers -> lowpoly/layer_*.png."""
    alb, pm, part = build_albedo(p); L = {}
    L["albedo"] = save_png(lin2srgb(alb), os.path.join(LP_DIR, "T_Kit_Game_Albedo.png"))
    col = np.load(os.path.join(LP_DIR, "bake_col.npy")); cm = col[..., 3] > 0.5
    L["colour"] = save_png(lin2srgb(dilate(col[..., :3], cm, 40)), os.path.join(LP_DIR, "layer_colour.png"))
    ao = np.load(os.path.join(LP_DIR, "bake_ao.npy")); L["ao"] = save_png(dilate(ao[..., :1].repeat(3, 2), ao[..., 3] > 0.5, 40), os.path.join(LP_DIR, "layer_ao.png"))
    cv = np.load(os.path.join(LP_DIR, "bake_cav.npy")); vm = cv[..., 3] > 0.5; c = cv[..., 0]; lo, hi = np.percentile(c[vm], [3, 97])
    c = np.clip((c - lo) / max(hi - lo, 1e-6), 0, 1); L["cavity"] = save_png(dilate(np.repeat(c[..., None], 3, 2), vm, 40), os.path.join(LP_DIR, "layer_cavity.png"))
    tp = np.load(os.path.join(LP_DIR, "bake_tip.npy")); L["tipmask"] = save_png(dilate(tp[..., :1].repeat(3, 2), tp[..., 3] > 0.5, 40), os.path.join(LP_DIR, "layer_tipmask.png"))
    fl = np.load(os.path.join(LP_DIR, "bake_flow.npy")); fm = fl[..., 3] > 0.5; t = fl[..., :3] * 2 - 1; f2 = t[..., :2]; mag = np.linalg.norm(f2, axis=-1)
    ok = fm & (mag > 0.12); d = np.where(ok[..., None], f2 / (mag[..., None] + 1e-9), 0); d = blur(d, ok, 3)
    dn = d / (np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9); conf = np.clip(mag / 0.45, 0, 1) * ok
    fo = np.dstack([dn * 0.5 + 0.5, conf]); fo[~ok] = (0.5, 0.5, 0.0)
    L["flow"] = save_png(dilate(fo, ok, 24), os.path.join(LP_DIR, "layer_flow.png"))
    pal = np.array([(0.8, 0.8, 0.8), (0.9, 0.5, 0.5), (1, 1, 0), (0, 0, 0), (0.3, 0.3, 1), (0, 1, 1), (1, 0, 1), (0.5, 1, 0.5), (1, 0.6, 0.2), (0.6, 0.2, 0.8)])
    L["parts"] = save_png(np.where(pm[..., None], pal[np.clip(part, 0, 9)], 0), os.path.join(LP_DIR, "layer_parts.png"))
    im = bpy.data.images["T_Kit_Game_Albedo"]
    if im.packed_file: im.unpack(method="REMOVE")
    im.filepath = "//lowpoly/T_Kit_Game_Albedo.png"; im.reload(); im.pack()
    return L

# ---------------- review renders ----------------
VIEWS2 = {"pawH": (90, 8, 2.2, (0.5, 0.8, 0.25), 50), "pawF": (14, 10, 1.8, (0.49, -0.62, 0.13), 50)}

def render_game(prefix, views):
    for k, v in VIEWS2.items(): kit.VIEWS[k] = v
    for n in [o.name for o in gcol().objects if o.name.startswith("LP2_")]: bpy.data.objects[n].hide_render = True
    hide_source(True)
    try: return kit.render_views(prefix, views)
    finally: hide_source(False); gcol().hide_render = False

def render_wire(prefix, views, thick=0.0022):
    gk = bpy.data.objects["GAME_Kit"]; keep = gk.data.materials[0]; gk.data.materials[0] = bpy.data.materials["LP2_Clay"]
    w = bpy.data.objects.new("WIRE_tmp", gk.data); gcol().objects.link(w); w.matrix_world = gk.matrix_world.copy()
    md = w.modifiers.new("W", "WIREFRAME"); md.thickness = thick; md.use_replace = True; md.use_even_offset = True; md.material_offset = 1
    wm = bpy.data.materials.get("LP2_WireMat") or bpy.data.materials.new("LP2_WireMat"); wm.use_nodes = True
    wm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.02, 0.02, 0.03, 1)
    if len(gk.data.materials) < 2: gk.data.materials.append(wm)
    try: return render_game(prefix, views)
    finally:
        bpy.data.objects.remove(w); gk.data.materials.pop(index=1); gk.data.materials[0] = keep

# ---------------- pass 2b: torso rounding in place (topology/UVs kept) ----------------
def round_torso(o, rig, q):
    """Pull the boxy torso cross-sections toward per-slice ellipses (low-frequency delta, so locks keep their offsets),
    taper the lower chest toward the sternum/belly, add hock angle by shape. Symmetrized through the mirror map."""
    me = o.data; pa = face_parts(o); P = co(me).astype(np.float64)
    bv = np.unique(np.concatenate([list(me.polygons[i].vertices) for i in np.nonzero(pa == 0)[0]]))
    sub = np.zeros(len(P), bool); sub[bv] = True
    W, names = read_weights(o); g = lambda ks: sum(W[:, names.index(k)] for k in ks if k in names)
    legs = g([b for k in LEGS for b in LEGS[k]]); neckw = g(["neck_1", "neck_2", "head"]); tailw = g(["tail_1", "tail_2", "tail_3", "tail_4"])
    w = np.clip(1 - q.get("legk", 1.6) * legs, 0, 1) * np.clip(1 - 1.5 * neckw, 0, 1) * np.clip(1 - 1.5 * tailw, 0, 1) * sub
    core = sub & (w > 0.6) & (legs < 0.15); D = np.zeros_like(P)
    for y0 in np.arange(P[core, 1].min(), P[core, 1].max() + 1e-6, 0.05):
        sl = core & (np.abs(P[:, 1] - y0) < 0.06)
        if sl.sum() < 12: continue
        zmin, zmax = np.percentile(P[sl, 2], [1, 99]); cz = 0.5 * (zmin + zmax); a = np.percentile(np.abs(P[sl, 0]), 98); b = 0.5 * (zmax - zmin)
        tv = sub & (np.abs(P[:, 1] - y0) < 0.025)
        dx, dz = P[tv, 0], P[tv, 2] - cz; r = np.hypot(dx, dz) + 1e-9; c, s = dx / r, dz / r
        low = np.clip(-dz / b, 0, 1); front = np.clip((q["taper_y"] - y0) / 0.4, 0, 1)
        ae = a * (1 - q["taper"] * low ** 1.3 * front); re = 1 / np.sqrt((c / ae) ** 2 + (s / b) ** 2)
        k = np.where(r > re, q["pull"], q["push"]); rt = r + (re - r) * k
        D[tv, 0] = c * rt - dx; D[tv, 2] = s * rt - dz
    D = smooth(edges(me), D * w[:, None], q["soft"], 0.5) * sub[:, None]
    P2 = P + D
    for kk in ("HL", "HR"):                                            # hock: knee forward, heel back (shape only)
        lw = g(list(LEGS[kk])) * sub; ax, t, d = chain_param(P2, bone_pts(rig, LEGS[kk])); r = P2 - ax
        back = np.clip(r[:, 1] / (np.linalg.norm(r, axis=1) + 1e-9), -1, 1)
        P2[:, 1] += np.clip(lw * 1.6 - 0.3, 0, 1) * (-q["knee"] * np.exp(-((t - 0.40) / 0.09) ** 2) + q["heel"] * np.exp(-((t - 0.70) / 0.06) ** 2) * np.clip(back, 0, 1))
    mm = mirror_map(P[bv].astype(np.float32), 2e-4); Q = P2[bv]; pos = P[bv, 0] > 1e-5
    Q[pos] = Q[mm[pos]] * np.array([-1, 1, 1.0]); Q[np.abs(P[bv, 0]) <= 1e-5, 0] = 0; P2[bv] = Q
    set_co(me, P2); return float(np.linalg.norm(D, axis=1).max())
