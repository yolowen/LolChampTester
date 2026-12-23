"""sculpt_test_lib — helpers for the procedural-sculpt TEST (kit_champion_sculpt_test.blend only).
exec after kit_lib:  exec(open(r"C:\\Champ Tester\\scripts\\sculpt_test_lib.py").read())"""
import bpy, numpy as np, os, math
from mathutils import kdtree, Vector
assert bpy.data.filepath.endswith("sculpt_test.blend"), "sculpt test helpers only run in the TEST file"
SC_DIR = r"C:/Temp/kit"
os.makedirs(SC_DIR, exist_ok=True)

def co(me):
    a = np.zeros(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def vnormals(me):
    a = np.zeros(len(me.vertices)*3, np.float32); me.vertex_normals.foreach_get("vector", a); return a.reshape(-1, 3)
def edges(me):
    e = np.zeros(len(me.edges)*2, np.int32); me.edges.foreach_get("vertices", e); return e.reshape(-1, 2)
def loops_v(me):
    a = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", a); return a
def weights(ob, names):
    """dict name -> per-vertex weight array (0 where unassigned)."""
    n = len(ob.data.vertices); idx = {ob.vertex_groups[g].index: g for g in names if g in ob.vertex_groups}
    out = {g: np.zeros(n, np.float32) for g in names}
    for v in ob.data.vertices:
        for ge in v.groups:
            g = idx.get(ge.group)
            if g: out[g][v.index] = ge.weight
    return out
def corner_to_point(me, name):
    """corner-domain colour attr -> per-vertex mean RGB."""
    a = me.attributes[name]; c = np.zeros(len(me.loops)*4, np.float32); a.data.foreach_get("color", c)
    c = c.reshape(-1, 4)[:, :3]; lv = loops_v(me); n = len(me.vertices)
    s = np.zeros((n, 3), np.float32); np.add.at(s, lv, c); k = np.bincount(lv, minlength=n).astype(np.float32)
    return s / np.maximum(k, 1)[:, None]
def kd_build(P):
    kd = kdtree.KDTree(len(P))
    for i, v in enumerate(P): kd.insert(v, i)
    kd.balance(); return kd
def kd_nearest(kd, Q):
    out = np.zeros(len(Q), np.int64)
    for i, q in enumerate(Q): out[i] = kd.find(q)[1]
    return out
def smooth_scalar(E, x, it=10, f=0.5):
    n = len(x); deg = np.bincount(E.ravel(), minlength=n).astype(np.float32); x = x.astype(np.float32).copy()
    for _ in range(it):
        s = np.zeros_like(x); np.add.at(s, E[:, 0], x[E[:, 1]]); np.add.at(s, E[:, 1], x[E[:, 0]])
        x = x*(1-f) + f*s/np.maximum(deg, 1)[(...,) + (None,)*(x.ndim-1)]
    return x
def save_np(name, **kw): np.savez(os.path.join(SC_DIR, name+".npz"), **kw)
def load_np(name): return dict(np.load(os.path.join(SC_DIR, name+".npz")))
def set_co(me, P):
    P = np.asarray(P, np.float32); assert not np.isnan(P).any(), "NaN in coords"
    me.vertices.foreach_set("co", P.ravel()); me.update()
def set_col(me, name, rgb):
    """write per-vertex RGB as CORNER BYTE_COLOR attr."""
    if name in me.attributes: me.attributes.remove(me.attributes[name])
    a = me.color_attributes.new(name, "BYTE_COLOR", "CORNER"); lv = loops_v(me)
    c = np.ones((len(lv), 4), np.float32); c[:, :3] = np.clip(rgb[lv], 0, 1); assert not np.isnan(c).any()
    a.data.foreach_set("color", c.ravel()); me.color_attributes.active_color = a; return a

def hash3(ix, iy, iz, seed=0):
    """integer cell coords -> 3 pseudo-random floats in [0,1)."""
    h = (ix.astype(np.int64)*73856093) ^ (iy.astype(np.int64)*19349663) ^ (iz.astype(np.int64)*83492791) ^ (seed*2654435761)
    h = h & 0x7fffffff
    out = []
    for k in range(3):
        h = (h * 1103515245 + 12345) & 0x7fffffff; out.append((h >> 8 & 0xffff).astype(np.float32)/65536.0)
    return out

def feather_field(P, F, N, s, elong=1.6, R=1.05, point=0.0, seed=0, chunk=60000, fd=None, ea=1.0):
    """Shingled feather plates. P points, F unit flow (tangent), N normals; s cell spacing.
    Visible plate at a point = covering plate whose centre is MOST UPSTREAM (min c.F).
    Returns t (along-plate coord -1 root .. +1 tip), u (lateral -1..1), cid (plate id hash), cover (bool)."""
    n = len(P); t = np.full(n, -1.0, np.float32); u = np.zeros(n, np.float32); cid = np.zeros(n, np.float32)
    cov = np.zeros(n, bool); offs = np.array([(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)])
    if fd is not None and ea != 1.0:   # anisotropic grid: cells ea x longer along the class's main flow fd
        fd = np.asarray(fd, np.float32); fd = fd/np.linalg.norm(fd); c = 1.0/ea - 1.0
        P = P + c*(P@fd)[:, None]*fd; F = F + c*(F@fd)[:, None]*fd
        N = N + (ea-1.0)*(N@fd)[:, None]*fd
    N = N/np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]
    F = F - (F*N).sum(1)[:, None]*N; F = F/np.maximum(np.linalg.norm(F, axis=1), 1e-6)[:, None]
    for a in range(0, n, chunk):
        p = P[a:a+chunk]/s; f = F[a:a+chunk]; nn = N[a:a+chunk]; base = np.floor(p).astype(np.int64)
        best = np.full(len(p), np.inf, np.float32); bt = np.full(len(p), -1.0, np.float32); bu = np.zeros(len(p), np.float32)
        bid = np.zeros(len(p), np.float32); bd = np.full(len(p), np.inf, np.float32); ft = bt.copy(); fu = bu.copy(); fid = bid.copy()
        for o in offs:
            c = base + o; r = hash3(c[:, 0], c[:, 1], c[:, 2], seed)
            cen = c + 0.15 + 0.7*np.stack(r, 1); d = p - cen
            dn = (d*nn).sum(1); d = d - dn[:, None]*nn          # footprint in the tangent plane (no slivers)
            al = (d*f).sum(1); perp = d - al[:, None]*f; pl = np.linalg.norm(perp, axis=1)
            tt = al/(R*elong); w = R*(1.0 - point*np.clip(tt, 0, 1)**1.5); uu = pl/np.maximum(w, 1e-4)
            inside = (tt*tt + uu*uu < 1.0) & (tt < 1.0) & (np.abs(dn) < 0.55)
            key = (cen*f).sum(1) + 0.15*(r[0]-0.5)
            m = inside & (key < best); best[m] = key[m]; bt[m] = tt[m]; bu[m] = uu[m]; bid[m] = r[1][m]
            dd = tt*tt + uu*uu + 4*dn*dn; m2 = dd < bd; bd[m2] = dd[m2]; ft[m2] = tt[m2]; fu[m2] = uu[m2]; fid[m2] = r[1][m2]
        ok = np.isfinite(best); bt[~ok] = ft[~ok]; bu[~ok] = fu[~ok]; bid[~ok] = fid[~ok]
        t[a:a+chunk] = bt; u[a:a+chunk] = bu; cid[a:a+chunk] = bid; cov[a:a+chunk] = ok
    return t, u, cid, cov

# ---------------- sculpt pattern config (world metres) ----------------
FLOW_B = {"bodycoat": (0, 1, -.6), "chestcoat_L": (-.55, .55, -.65), "chestcoat_R": (.55, .55, -.65), "mane": (0, 1, -.35),
          "ruff_a": (0, 1, -.25), "ruff_b": (0, 1, -.25), "fx_spine": (0, 1, -.25), "fx_crest": (0, 1, .35),
          "shoulder_low": (0, .35, -1), "wingroot": (0, .6, -1), "abdomen": (0, 1, -.35), "thigh": (0, .4, -1), "tail": (0, 1, .1)}
# class: (regions, spacing, elong, point, amp, kind)
CLS_B = {"coat":  (["bodycoat", "chestcoat_L", "chestcoat_R", "tail"], .045, 1.3, .3, .011, "plate"),
         "abd":   (["abdomen"], .028, 1.4, .25, .005, "plate"),
         "lockL": (["mane", "ruff_a", "ruff_b", "fx_spine", "fx_crest"], .075, 1.4, .7, .08, "lock"),
         "lockS": (["shoulder_low", "wingroot"], .055, 1.4, .65, .04, "lock"),
         "fur":   (["thigh", "_rest"], .012, 1.6, .85, .005, "lock")}
ANISO = {"coat": ((0, 1, -.5), 1.5), "abd": ((0, 1, -.35), 1.3), "lockL": ((0, 1, -.25), 2.2), "lockS": ((0, .5, -1), 2.0),
         "fur": ((0, .3, -1), 3.5), "crown": ((0, 1, -.3), 2.6), "fur_h": ((0, 1, -.3), 2.6)}
AMP_B = {"mane": .09, "ruff_a": .13, "ruff_b": .11, "fx_spine": .10, "fx_crest": .13, "shoulder_low": .055, "wingroot": .06}
SUPPRESS = {"coat": ["lockL", "lockS", "fur", "abd"], "fur": ["lockL", "lockS"], "abd": ["lockL", "lockS"]}
OFF_B = {"bodycoat": .010, "chestcoat_L": .008, "chestcoat_R": .008, "mane": .06, "ruff_a": .09, "ruff_b": .075, "fx_spine": .07,
         "fx_crest": .08, "shoulder_low": .03, "wingroot": .035, "abdomen": .008, "thigh": .006, "tail": .018}

def ramp01(t): return np.clip((t+1)*0.5, 0, 1)
def profile(kind, t, u, cid, el):
    r = ramp01(t); u = np.clip(u, 0, 1)
    if kind == "plate":
        return (0.2 + 0.8*r**1.5)*(1-u*u)**0.3*(0.85+0.3*cid)
    if kind == "fine":
        return (0.25 + 0.75*r)*(1-u*u)**0.7*(0.85+0.3*cid)
    h = (-0.15 + 1.15*r**1.5)*(1-u*u)**0.5*(0.7+0.6*cid)
    h += 0.06*np.exp(-(u/0.1)**2)*r                        # rachis
    return h

def tangent_flow(F, N):
    F = F - (F*N).sum(1)[:, None]*N; l = np.linalg.norm(F, axis=1)
    bad = l < 1e-3; F[bad] = np.cross(N[bad], [1.0, 0, 0]); l = np.linalg.norm(F, axis=1)
    return F/np.maximum(l, 1e-6)[:, None]

def tip_colour_field(d):
    """per base vertex: card colour weighted toward card tips (height above surface), diffused into card-free areas."""
    B, N, E, C, CC = d["B"], d["N"], d["E"], d["C"], d["CC"]
    kd = kd_build(B); idx = kd_nearest(kd, C); h = np.clip(((C-B[idx])*N[idx]).sum(1), 0, None)
    w = (h + 0.002)**1.5; n = len(B)
    acc = np.zeros((n, 3), np.float32); np.add.at(acc, idx, CC*w[:, None]); ws = np.bincount(idx, w, minlength=n).astype(np.float32)
    acc = smooth_scalar(E, acc, it=12, f=0.6); ws = smooth_scalar(E, ws, it=12, f=0.6)
    cnt = smooth_scalar(E, np.bincount(idx, minlength=n).astype(np.float32), it=12, f=0.6)
    cover = np.clip(cnt/np.percentile(cnt[cnt > 0.05], 40), 0, 1)
    return acc/np.maximum(ws, 1e-9)[:, None], cover

def cavity(E, H, it=6):
    return np.clip(smooth_scalar(E, H, it=it, f=0.6) - H, 0, None)

def ensure_mat():
    m = bpy.data.materials.get("SC_Sculpt")
    if m: return m
    m = bpy.data.materials.new("SC_Sculpt"); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF"); at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
    nt.links.new(at.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.62
    try: bsdf.inputs["Sheen Weight"].default_value = 0.15
    except Exception: pass
    return m

def build_shell(tag, L, vox, floor=0.0, eye_mask=False):
    """offset base along smoothed normals by max_r(w_r*L_r), voxel-remesh -> SC_<Tag>High; saves <tag>_shell."""
    col = bpy.data.collections["SCULPT_TEST"]; T = tag.capitalize()
    d = load_np(tag+"_base"); B, N, E = d["B"], d["N"], d["E"]
    off = np.full(len(B), floor, np.float32)
    for k, v in L.items(): off = np.maximum(off, d["w_"+k]*v)
    off = smooth_scalar(E, off, it=30, f=0.6)
    if eye_mask:
        for n in ("HeadA_eye_L", "HeadA_eye_R"):
            e = np.array(bpy.data.objects[n].matrix_world.translation, np.float32)
            off *= np.clip((np.linalg.norm(B-e, axis=1)-0.075)/0.04, 0, 1)
    Ns = smooth_scalar(E, N, it=8, f=0.5); Ns /= np.linalg.norm(Ns, axis=1, keepdims=True)+1e-8
    P = B + Ns*off[:, None]
    me = bpy.data.objects["SC_%sBase" % T].data.copy(); set_co(me, P)
    tmp = bpy.data.objects.new("SC_tmp", me); col.objects.link(tmp)
    rm = tmp.modifiers.new("Remesh", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = vox; rm.use_smooth_shade = True
    dg = bpy.context.evaluated_depsgraph_get(); sm = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(tmp); bpy.data.meshes.remove(me)
    hn = "SC_%sHigh" % T; old = bpy.data.objects.get(hn)
    if old: om = old.data; old.data = sm; bpy.data.meshes.remove(om); hob = old
    else: hob = bpy.data.objects.new(hn, sm); col.objects.link(hob)
    sm.name = hn; S = co(sm); idx = kd_nearest(kd_build(P), S)
    save_np(tag+"_shell", S0=S, idx=idx, off=off[idx]); return hob

def heights(S, N, W, F, CLS, AMP, seed0=3):
    """blend each pattern class by its max region weight. AMP: per-region amplitude override for lock classes."""
    n = len(S); ampL = np.zeros(n, np.float32); wsum = np.zeros(n, np.float32)
    for k, a in AMP.items(): ampL += W[k]*a; wsum += W[k]
    ampL = ampL/np.maximum(wsum, 1e-6)
    H = np.zeros(n, np.float32); R = np.zeros(n, np.float32); WS = np.zeros(n, np.float32)
    WC = {cn: np.max(np.stack([W[r] for r in v[0]]), 0) for cn, v in CLS.items()}
    for cn, sup in SUPPRESS.items():           # hero locks win over the coat underneath them
        if cn in WC: WC[cn] = WC[cn]*(1 - np.max(np.stack([np.clip(WC[x]*1.6, 0, 1) for x in sup if x in WC] + [np.zeros(n)]), 0))
    for ci, (cn, (regs, s, el, pt, amp, kind)) in enumerate(CLS.items()):
        wc = WC[cn]**3; m = wc > 0.002          # sharpened: one pattern dominates, narrow seams
        if not m.any(): continue
        fd, ea = ANISO.get(cn, (None, 1.0))
        t, u, cid, cov = feather_field(S[m], F[m], N[m], s, el, 1.05, pt, seed=ci*17+seed0, fd=fd, ea=ea)
        usesA = any(r in AMP for r in regs)
        a = np.where(wsum[m] > 0.05, ampL[m], amp) if usesA else amp
        H[m] += wc[m]*a*profile(kind, t, u, cid, el); R[m] += wc[m]*ramp01(t); WS[m] += wc[m]
    return H/np.maximum(WS, 1e-6), R/np.maximum(WS, 1e-6)

def shell_normals(me, it=4):
    E = edges(me); N = smooth_scalar(E, vnormals(me), it=it, f=0.5)
    return E, N/(np.linalg.norm(N, axis=1, keepdims=True)+1e-8)

def apply_sculpt(tag, H, R, N, base_col, cav_scale=0.002, cav_amt=0.6, aur=None):
    d = load_np(tag+"_base"); sh = load_np(tag+"_shell"); idx = sh["idx"]
    ob = bpy.data.objects["SC_%sHigh" % tag.capitalize()]; me = ob.data; E = edges(me)
    set_co(me, sh["S0"] + N*H[:, None])
    tipf, cover = tip_colour_field(d)
    lum = base_col.mean(1); base_col = np.where((lum < 0.45)[:, None], tipf, base_col)   # dark paint was hidden under cards
    k = (cover[idx]*np.clip(0.3 + 0.7*R**1.3, 0, 1)*(1.0 if aur is None else aur))[:, None]
    col = np.maximum(base_col[idx]*(1-k) + tipf[idx]*k, 0.35)
    dark = np.clip(cavity(E, H)/cav_scale, 0, 1)**0.8
    col = col*(1 - cav_amt*dark)[:, None]
    set_col(me, "Col", col); me.materials.clear(); me.materials.append(ensure_mat())
    for p in [me]: p.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob.hide_render = False; ob.hide_viewport = False; me.update(); return ob

# head (world metres; HeadA scale 0.29)
FLOW_H = {"fur": (0, 1, -.3), "crown": (0, 1, -.3)}     # head-local, rotated to world in the script
CLS_H = {"disc":  (["disc"], .010, 3.0, .5, .0035, "fine"),
         "rim":   (["disc_rim"], .015, 2.4, .5, .007, "lock"),
         "brow":  (["brow"], .012, 2.6, .5, .004, "fine"),
         "crown": (["crown"], .014, 1.6, .8, .007, "lock"),
         "fur_h": (["fur", "_rest"], .011, 1.6, .8, .0045, "lock")}
OFF_H = {"fur": .012, "crown": .03, "disc": .005, "disc_rim": .02, "brow": .004}

def disc_field(S, N, eyes, near, rho0=0.085, drho=0.014, width=0.010, seed=5):
    """radiating owl-disc feathers in polar rows around each eye. Returns t (root->tip, outward), u, cid."""
    t = np.zeros(len(S), np.float32); u = np.zeros(len(S), np.float32); cid = np.zeros(len(S), np.float32)
    up = np.array([0, 0, 1.0], np.float32)
    for ei, e in enumerate(eyes):
        m = near == ei; v = S[m] - e; dd = np.linalg.norm(v, axis=1)
        a = N[m][dd < 0.15].mean(0); a /= np.linalg.norm(a)
        e1 = np.cross(a, up); e1 /= np.linalg.norm(e1); e2 = np.cross(a, e1)
        th = np.arctan2(v@e2, v@e1); rho = np.linalg.norm(v - (v@a)[:, None]*a, axis=1)
        q = np.clip((rho-rho0)/drho, 0, None); k = np.floor(q)
        nth = np.maximum(8, np.round(2*np.pi*(rho0+(k+.5)*drho)/width))
        jit = hash3(k.astype(np.int64), np.zeros_like(k, np.int64), np.full_like(k, ei, np.int64), seed)[0]
        ph = th/(2*np.pi)*nth + 0.5*k + jit; fi = np.floor(ph)
        r = hash3(k.astype(np.int64), fi.astype(np.int64), np.full_like(k, ei, np.int64), seed+1)
        tt = (q - k)/(0.75 + 0.25*r[0])          # random feather length -> broken row edges
        t[m] = np.clip(tt, 0, 1)*2 - 1; u[m] = np.abs(ph - fi - 0.5)*2; cid[m] = r[1]
    return t, u, cid

def head_heights(S, N, W, F, eyes, near, dmin):
    H, R = heights(S, N, W, F, {k: CLS_H[k] for k in ("crown", "fur_h")}, {})
    wsum_hair = np.maximum(W["crown"], np.maximum(W["fur"], W["_rest"]))
    t, u, cid = disc_field(S, N, eyes, near, drho=0.02, width=0.0085)
    amp = np.where(W["disc_rim"] > W["disc"], .006, .0035) * (1 - .3*(W["brow"] > .5))
    hd = amp*profile("fine", t, u, cid, 1.0)
    wd = np.maximum(np.maximum(W["disc"], W["disc_rim"]*W["disc"]**.3), W["brow"])*np.clip((0.30-dmin)/0.08, 0, 1)
    wsum_hair = wsum_hair*(1-np.clip(wd*1.5, 0, 1))
    tot = np.maximum(wd + wsum_hair, 1e-6)
    H = (H*wsum_hair + hd*wd)/tot; R = (R*wsum_hair + ramp01(t)*wd)/tot
    fwd = np.array(bpy.data.objects["HeadA"].matrix_world.to_3x3().normalized() @ Vector((0, -1, 0)), np.float32)
    H += 0.009*np.exp(-((W["disc"]-0.45)/0.18)**2)*np.clip((N@fwd-0.35)/0.2, 0, 1)*np.clip((0.3-dmin)/0.05, 0, 1)  # crisp rim ridge, face side only
    H *= np.clip((dmin-0.082)/0.03, 0, 1)                         # clean eye sockets
    return H, R

def run_body():
    d = load_np("body_base"); sh = load_np("body_shell"); idx = sh["idx"]; S = sh["S0"]; N = load_np("body_h")["N"]
    W = {k: d["w_"+k][idx] for k in FLOW_B}
    allmax = np.max(np.stack(list(W.values())), 0); W["_rest"] = np.clip(1-allmax*1.5, 0, 1)
    F = np.tile(np.array([0, .2, -1.0], np.float32), (len(S), 1))*W["_rest"][:, None]
    for k, f in FLOW_B.items(): F += W[k][:, None]*np.array(f, np.float32)
    F = tangent_flow(F, N)
    H, R = heights(S, N, W, F, CLS_B, AMP_B); save_np("body_h", H=H, R=R, N=N)
    aur = np.full(len(S), 0.15, np.float32)
    for k, a in AUR_B.items(): aur = np.maximum(aur, W[k]*a)
    apply_sculpt("body", H, R, N, corner_to_point(bpy.data.objects["SC_BodyBase"].data, "BodyColC"), aur=aur)
    return H

def run_head():
    d = load_np("head_base"); sh = load_np("head_shell"); idx = sh["idx"]; S = sh["S0"]; N = load_np("head_h")["N"]
    W = {k: d["w_"+k][idx] for k in ["fur", "crown", "disc", "disc_rim", "brow"]}
    allmax = np.max(np.stack(list(W.values())), 0); W["_rest"] = np.clip(1-allmax*1.5, 0, 1)
    hm = bpy.data.objects["HeadA"].matrix_world.to_3x3().normalized()
    eyes = [np.array(bpy.data.objects[n].matrix_world.translation, np.float32) for n in ("HeadA_eye_L", "HeadA_eye_R")]
    de = np.stack([np.linalg.norm(S-e, axis=1) for e in eyes], 1); near = np.argmin(de, 1); dmin = de.min(1)
    F = tangent_flow(np.tile(np.array(hm @ Vector((0, 1, -.3)), np.float32), (len(S), 1)), N)
    H, R = head_heights(S, N, W, F, eyes, near, dmin); save_np("head_h", H=H, R=R, N=N)
    aur = np.full(len(S), 0.3, np.float32)
    for k, a in AUR_H.items(): aur = np.maximum(aur, W[k]*a)
    apply_sculpt("head", H, R, N, corner_to_point(bpy.data.objects["SC_HeadBase"].data, "BodyColC"), cav_scale=0.0012, aur=aur)
    return H

AUR_B = {"bodycoat": .3, "chestcoat_L": .35, "chestcoat_R": .35, "mane": 1, "ruff_a": 1, "ruff_b": 1, "fx_spine": .95, "fx_crest": 1,
         "shoulder_low": .9, "wingroot": .9, "abdomen": .3, "thigh": .2, "tail": .9}
AUR_H = {"crown": .75, "disc_rim": .55, "fur": .5, "disc": .3, "brow": .25}
