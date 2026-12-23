"""paint_feathers.py - hand-painted feather pass on T_Kit_Game_Albedo (GAME_Kit). TEXTURE ONLY, re-runnable.
Run (background, never saves the .blend):
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b kit_champion_lowpoly.blend --python scripts/paint_feathers.py
MANTLE PASS re-run (keeps pass-3 everywhere else): append  -- seeds=lowpoly/paint_seeds_pass3.npz merge=lowpoly/T_Kit_Game_Albedo_paint3.png tag=mantle_tex
  (seeds = the pass-3 Poisson layout, so unchanged areas repaint identically; merge = pass-3 texels kept outside a 3D band around mt_chg faces).
Source = lowpoly/T_Kit_Game_Albedo_prepaint.png (+ bake_*.npy). Writes lowpoly/T_Kit_Game_Albedo.png and lowpoly/paint_dbg_*.png.
Method: every texel gets its rest-pose 3D position/normal (own UV rasterizer), so the pattern + colour clean-up are defined in 3D and are
seamless across UV islands. Base = prepaint albedo low-passed in a 3D voxel grid (kills card blotches/speckles/seams). Feathers = Poisson
seeds on the surface per scale level; each texel shows the most-upstream feather covering it (flow = baked card flow + designed back/down
field); soft cool shadow under each tip edge, warm highlight inside the tip edge, aurora on hero tips. Locks: one bold feather each."""
import bpy, numpy as np, os, time, math
from mathutils.bvhtree import BVHTree
ROOT = r"C:\Champ Tester"; LP = os.path.join(ROOT, "lowpoly"); RES = 2048; T0 = time.time()
import sys
ARGS = dict(x.split("=", 1) for x in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))   # dump=, seeds=, out=, merge=
OUTP = ARGS.get("out", os.path.join(LP, "T_Kit_Game_Albedo.png"))
# level: (feather length L m, half width W m, spacing m, pointiness, amplitude)
LEVELS = {"big": (0.19, 0.09, 0.105, 0.6, 1.0), "med": (0.12, 0.06, 0.07, 0.3, 0.85),
          "small": (0.065, 0.035, 0.039, 0.15, 0.55), "fur": (0.045, 0.011, 0.014, 0.9, 0.4)}
P_ = dict(shadow=0.75, grad=0.12, hl=0.8, tip=0.8, desat=0.45, vox=0.02, vox_pass=3, disc=0.07, seed=7)
SHADOW = np.array([0.62, 0.57, 0.80]); WARM = np.array([1.0, 0.93, 0.80])          # linear multipliers / target
# FeatherCard `au_ramp` (LINEAR colours, linear interp), fac = clamp((Y+1.6)/4.8) + au_noise*0.35-0.175  (pass 3: exact card stops)
AUR = np.array([(0.03, 0.78, 0.26), (0.0, 0.52, 0.58), (0.32, 0.07, 0.78), (0.92, 0.14, 0.45)])
AUR_T = np.array([0.0, 0.32, 0.62, 1.0])
KEY = np.array([-0.5, -0.655, 0.566]) / np.linalg.norm([-0.5, -0.655, 0.566])     # LD_key light direction (towards the light)
P3 = dict(top_desat=0.92, top_tip=0.95, shL=0.42, shW=0.20, crL=0.26, crW=0.075, lock_comp=(0.7, 1.45), lock_val=0.86)
log = []
def say(*a): s = f"[{time.time()-T0:6.1f}s] " + " ".join(str(x) for x in a); print(s); log.append(s)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def s2l(x): x = np.clip(x, 0, 1); return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def l2s(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)
def nrm(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def lum(c): return c @ np.array([0.2126, 0.7152, 0.0722])

def load_png(path):
    im = bpy.data.images.load(path, check_existing=False); w, h = im.size; a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def save_png(arr, path):
    h, w = arr.shape[:2]; a = np.ones((h, w, 4), np.float32); a[..., :3] = arr[..., :3]
    im = bpy.data.images.new("_out", w, h, alpha=True); im.pixels.foreach_set(np.clip(a, 0, 1).ravel())
    im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
def dilate(rgb, m, it):
    rgb = rgb.copy(); m = m.astype(np.float32).copy()
    for _ in range(it):
        s = np.zeros_like(rgb); k = np.zeros_like(m)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): s += np.roll(rgb * m[..., None], d, (0, 1)); k += np.roll(m, d, (0, 1))
        fill = (m == 0) & (k > 0)
        if not fill.any(): break
        rgb[fill] = s[fill] / k[fill][:, None]; m[fill] = 1.0
    return rgb, m > 0
def down(a, f):
    h, w = a.shape[:2]; return a[:h // f * f, :w // f * f].reshape(h // f, f, w // f, f, -1).mean((1, 3))

# ---------------- 1. rasterize GAME_Kit rest mesh into UV space ----------------
gk = bpy.data.objects["GAME_Kit"]; me = gk.data; me.calc_loop_triangles()
nv = len(me.vertices); V = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
VN = np.empty(nv * 3, np.float32); me.vertex_normals.foreach_get("vector", VN); VN = VN.reshape(-1, 3)
nl = len(me.loops); UV = np.empty(nl * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", UV); UV = UV.reshape(-1, 2)
nt = len(me.loop_triangles); TV = np.empty(nt * 3, np.int32); TL = np.empty(nt * 3, np.int32); TP = np.empty(nt, np.int32)
me.loop_triangles.foreach_get("vertices", TV); me.loop_triangles.foreach_get("loops", TL); me.loop_triangles.foreach_get("polygon_index", TP)
TV = TV.reshape(-1, 3); TL = TL.reshape(-1, 3)
fpart = np.empty(len(me.polygons), np.int32); me.attributes["part"].data.foreach_get("value", fpart)
flock = np.empty(len(me.polygons), np.int32); me.attributes["lock"].data.foreach_get("value", flock)
TRI = -np.ones((RES, RES), np.int32); B1 = np.zeros((RES, RES), np.float32); B2 = np.zeros((RES, RES), np.float32)
Q = UV[TL] * RES
for i in range(nt):
    q = Q[i]; x0, y0 = np.floor(q.min(0)).astype(int); x1, y1 = np.ceil(q.max(0)).astype(int)
    xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1 + 1, RES)) + 0.5, np.arange(max(y0, 0), min(y1 + 1, RES)) + 0.5)
    if xs.size == 0: continue
    (ax, ay), (bx, by), (cx, cy) = q; d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-12: continue
    l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d; l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d
    m = (l1 >= -0.01) & (l2 >= -0.01) & (1 - l1 - l2 >= -0.01)
    yi, xi = ys[m].astype(int), xs[m].astype(int); TRI[yi, xi] = i; B1[yi, xi] = l1[m]; B2[yi, xi] = l2[m]
cov = TRI >= 0; t = TRI[cov]; b1 = B1[cov][:, None]; b2 = B2[cov][:, None]; b3 = 1 - b1 - b2
def interp(A): return A[TV[t, 0]] * b1 + A[TV[t, 1]] * b2 + A[TV[t, 2]] * b3
G = np.zeros((RES, RES, 14), np.float32)
def pattr(nm, dom="POINT"):
    a = np.zeros(nv if dom == "POINT" else len(me.polygons), np.float32)
    if nm in me.attributes: me.attributes[nm].data.foreach_get("value", a)
    return a
SHS, SHT, FCHG = pattr("sh_s"), pattr("sh_t"), pattr("mt_chg", "FACE")          # mantle pass: shingle (s, t) params, changed faces
G[cov, 0:3] = interp(V); G[cov, 3:6] = interp(VN)
E1 = V[TV[:, 1]] - V[TV[:, 0]]; E2 = V[TV[:, 2]] - V[TV[:, 0]]; D1 = Q[:, 1] - Q[:, 0]; D2 = Q[:, 2] - Q[:, 0]
det = D1[:, 0] * D2[:, 1] - D2[:, 0] * D1[:, 1]; det = np.where(np.abs(det) < 1e-9, 1e-9, det)
PU = (E1 * D2[:, 1:2] - E2 * D1[:, 1:2]) / det[:, None]; PV = (E2 * D1[:, 0:1] - E1 * D2[:, 0:1]) / det[:, None]
G[cov, 6:9] = PU[t]; G[cov, 9:12] = PV[t]; G[cov, 12] = interp(SHS[:, None])[:, 0]; G[cov, 13] = interp(SHT[:, None])[:, 0]
PART = np.full((RES, RES), -1, np.int32); PART[cov] = fpart[TP[t]]; LOCK = np.zeros((RES, RES), np.int32); LOCK[cov] = flock[TP[t]]
CHG = np.zeros((RES, RES), np.float32); CHG[cov] = FCHG[TP[t]] > 0.002
say("raster", int(cov.sum()), "texels; tris", nt)

# ---------------- 2. gutter extension (6 px) so 3D fields bleed consistently across island borders ----------------
G, Wm = dilate(G, cov, 6)
for _ in range(6):
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        f = (PART < 0) & (np.roll(PART, d, (0, 1)) >= 0); PART[f] = np.roll(PART, d, (0, 1))[f]; LOCK[f] = np.roll(LOCK, d, (0, 1))[f]; CHG[f] = np.roll(CHG, d, (0, 1))[f]
Wm &= PART >= 0; iw = np.flatnonzero(Wm.ravel()); n = len(iw)
Pw = G.reshape(-1, 14)[iw, 0:3]; Nw = nrm(G.reshape(-1, 14)[iw, 3:6]); prt = PART.ravel()[iw]; lck = LOCK.ravel()[iw]; chg = CHG.ravel()[iw]
SHs_ = G.reshape(-1, 14)[iw, 12]; SHt_ = G.reshape(-1, 14)[iw, 13]
X, Y, Z = Pw[:, 0], Pw[:, 1], Pw[:, 2]; AX = np.abs(X); NXo, NY, NZ = Nw[:, 0] * np.sign(X + 1e-9), Nw[:, 1], Nw[:, 2]
def is_sh(l): return ((l >= 101) & (l <= 199)) | (l >= 1101)                       # mantle pass: geometric shingles / crest
BODY = (prt == 0) & (lck == 0); SH = (prt == 0) & is_sh(lck); LOCKS = (prt == 0) & (lck > 0) & ~SH; HEAD = prt == 1; PAW = prt == 8
EDIT = BODY | LOCKS | SH | HEAD | PAW
pre_s = load_png(os.path.join(LP, "T_Kit_Game_Albedo_prepaint.png"))[..., :3]; pre = s2l(pre_s).reshape(-1, 3)[iw]

def vox(Pp, vals, w, cell, passes, Pq=None):
    mn = Pp.min(0) - 3 * cell; ijk = np.floor((Pp - mn) / cell).astype(np.int64); dims = ijk.max(0) + 4; nc = int(np.prod(dims))
    flat = np.ravel_multi_index(ijk.T, dims); C = vals.shape[1]
    g = np.stack([np.bincount(flat, vals[:, c] * w, nc) for c in range(C)] + [np.bincount(flat, w, nc)]).astype(np.float32)
    g = g.reshape((C + 1,) + tuple(dims))
    for _ in range(passes):
        for ax in (1, 2, 3): g = (np.roll(g, 1, ax) + g + np.roll(g, -1, ax)) / 3
    Pq = Pp if Pq is None else Pq; f = (Pq - mn) / cell - 0.5; i0 = np.floor(f).astype(np.int64); fr = (f - i0).astype(np.float32)
    acc = np.zeros((C + 1, len(Pq)), np.float32)
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                wt = (fr[:, 0] if dx else 1 - fr[:, 0]) * (fr[:, 1] if dy else 1 - fr[:, 1]) * (fr[:, 2] if dz else 1 - fr[:, 2])
                ii = [np.clip(i0[:, k] + o, 0, dims[k] - 1) for k, o in enumerate((dx, dy, dz))]
                acc += g[:, ii[0], ii[1], ii[2]] * wt
    return (acc[:C] / np.maximum(acc[C], 1e-6)).T

# ---------------- 3. flow field (3D, tangent): baked card flow blended with designed back/down field ----------------
fl = np.load(os.path.join(LP, "bake_flow.npy")).reshape(-1, 4)[iw]; f2 = fl[:, :2] * 2 - 1; mag = np.linalg.norm(f2, axis=1)
conf = np.clip(mag / 0.45, 0, 1) * ((fl[:, 3] > 0.5) & (mag > 0.12)) * (BODY | LOCKS)
PU_ = G.reshape(-1, 14)[iw, 6:9]; PV_ = G.reshape(-1, 14)[iw, 9:12]
def tang(v, N_=None):
    N_ = Nw if N_ is None else N_; return nrm(v - N_ * (v * N_).sum(1, keepdims=True))
fb = nrm(f2[:, :1] * tang(PU_) + f2[:, 1:2] * tang(PV_))
gd = np.tile(np.array([0, 1.0, -0.7], np.float32), (n, 1))
leg = ss(0.68, 0.5, Z) * ss(0.2, 0.32, AX); gd = gd * (1 - leg[:, None]) + np.array([0, 0.15, -1.0]) * leg[:, None]
gd[PAW] = (0, -0.5, -1.0); gd[HEAD] = (0, 1.0, -0.4)
fd = tang(gd); bad = np.linalg.norm(gd - Nw * (gd * Nw).sum(1, keepdims=True), axis=1) < 0.25
fd[bad] = tang(np.tile(np.array([0, 0.3, -1.0], np.float32), (n, 1)))[bad]
F = nrm(conf[:, None] * 0.6 * fb + (1 - conf[:, None] * 0.6) * fd)
sm = BODY | LOCKS; F[sm] = tang(vox(Pw[sm], F[sm], np.ones(int(sm.sum())), 0.03, 2), Nw[sm])
F = tang(F); Bv = nrm(np.cross(Nw, F)); say("flow ok, mean conf", float(conf[sm].mean()))

# ---------------- 4. regions (3D, model faces -Y) ----------------
fdn = Nw @ (np.array([0, -0.8, -0.6]) / 1.0)
zn = ss(-0.15, -0.35, Y) * ss(1.0, 1.15, Z)                                    # neck
mane = zn * (1 - ss(0.2, 0.55, fdn))
ruff = np.maximum(zn * ss(0.2, 0.55, fdn), ss(0.12, -0.1, Y) * ss(0.82, 0.98, Z) * ss(1.8, 1.55, Z) * ss(0.25, 0.55, -NY))
dfl = np.hypot(AX - 0.485, Y + 0.44)
mantle = np.maximum(ss(0.12, 0.28, AX) * ss(-0.78, -0.6, Y) * ss(0.45, 0.3, Y) * ss(0.85, 1.0, Z) * ss(-0.25, 0.15, NZ),
                    ss(0.3, 0.18, dfl) * ss(0.55, 0.68, Z) * ss(0.0, 0.3, NXo))      # + lower shoulder over the upper foreleg
spine = ss(0.24, 0.1, AX) * ss(-0.5, -0.35, Y) * ss(1.0, 0.8, Y) * ss(0.3, 0.6, NZ)
wB = np.clip(np.maximum.reduce([mane, ruff, mantle, spine]), 0, 1) * BODY
wM = ss(-0.88, -0.72, Y) * ss(0.85, 0.62, Y) * ss(0.42, 0.58, Z) * (1 - ss(-0.3, -0.6, NZ) * ss(-0.35, -0.15, Y)) * BODY * (1 - wB)
wS = np.clip(1 - wB - wM, 0, 1) * BODY
eyes = np.unique(np.concatenate([me.polygons[i].vertices[:] for i in np.flatnonzero(fpart == 2)])); EV = V[eyes]
ECEN = [EV[EV[:, 0] < 0].mean(0), EV[EV[:, 0] > 0].mean(0)]; ERAD = float(np.linalg.norm(EV[EV[:, 0] < 0] - ECEN[0], axis=1).max())
disc = ss(-0.2, -0.5, NY) * HEAD
wS = wS + HEAD * (1 - disc) * 0.6
W_ = {"big": wB, "med": wM, "small": wS, "fur": PAW.astype(np.float32)}
H = wB.copy()
say("regions: big", int((wB > .5).sum()), "med", int((wM > .5).sum()), "small", int((wS > .5).sum()), "eye r", round(ERAD, 3))

# ---------------- 5. feathers per level: mirrored Poisson seeds + upstream-wins splat ----------------
rng = np.random.default_rng(P_["seed"])
def poisson(cand, sp):
    grid = {}; out = []
    for p in cand:
        k = tuple(np.floor(p / sp).astype(int)); ok = True
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for q in grid.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        if (p[0]-q[0])**2 + (p[1]-q[1])**2 + (p[2]-q[2])**2 < sp * sp: ok = False; break
                    if not ok: break
                if not ok: break
            if not ok: break
        if ok: grid.setdefault(k, []).append(p); out.append(p)
    return np.array(out)

def splat(S, seeds, jit, L, Wd, kpt, FS):
    """Upstream-wins feather splat on texel subset S -> (bkey, s, t, g, seed id, min outside-tip distance of upstream feathers)."""
    R = 1.45 * L; cell = R / 2; PS = Pw[S]; mn = PS.min(0) - 3 * cell
    ijk = np.floor((PS - mn) / cell).astype(np.int64); dims = ijk.max(0) + 6
    key = (ijk[:, 0] * dims[1] + ijk[:, 1]) * dims[2] + ijk[:, 2]; order = np.argsort(key); ks = key[order]
    offs = [(a, b, c) for a in range(-2, 3) for b in range(-2, 3) for c in range(-2, 3)
            if math.sqrt(sum(max(abs(v) - 1, 0) ** 2 for v in (a, b, c))) * cell <= R]
    offs = np.array(offs, np.int64)
    BS = nrm(np.cross(Nw[S], FS)); NS = Nw[S]
    bkey = np.full(len(S), np.inf, np.float32); bs = np.zeros(len(S), np.float32); bt = np.zeros(len(S), np.float32)
    bg = np.full(len(S), 9.0, np.float32); bid = -np.ones(len(S), np.int64); emin = np.full(len(S), np.inf, np.float32)
    def gather(r):
        c = np.floor((r - mn) / cell).astype(np.int64) + offs; kk = (c[:, 0] * dims[1] + c[:, 1]) * dims[2] + c[:, 2]
        lo = np.searchsorted(ks, kk, "left"); hi = np.searchsorted(ks, kk, "right")
        return order[np.concatenate([np.arange(a, b) for a, b in zip(lo, hi) if b > a] or [np.zeros(0, np.int64)])]
    def shape(i, idx):
        dx = PS[idx] - seeds[i]; f = FS[idx]; s = (dx * f).sum(1) / L; t = (dx * BS[idx]).sum(1) / Wd
        dn = np.abs((dx * NS[idx]).sum(1)); at = np.abs(t)
        g = np.where(s >= 0, np.sqrt(s * s + (at * (1 + kpt * np.clip(s, 0, 1))) ** 2), at)
        ok = (dn < 0.5 * L) & (s > -0.45) & (s < 1.5)
        k = (seeds[i] * f).sum(1) + jit[i] * 0.12 * L
        j = np.argmin((dx * dx).sum(1)); ok &= (NS[idx] @ NS[idx[j]]) > 0.2   # same sheet as the seed
        return s, t, g, ok, k
    for i in range(len(seeds)):
        idx = gather(seeds[i])
        if len(idx) == 0: continue
        s, t, g, ok, k = shape(i, idx)
        u = ok & (g < 1) & (k < bkey[idx]); iu = idx[u]
        bkey[iu] = k[u]; bs[iu] = s[u]; bt[iu] = t[u]; bg[iu] = g[u]; bid[iu] = i
    for i in range(len(seeds)):
        idx = gather(seeds[i])
        if len(idx) == 0: continue
        s, t, g, ok, k = shape(i, idx)
        u = ok & (g >= 1) & (s > 0.15) & (k < bkey[idx] - 1e-6); e = g - 1; iu = idx[u]
        np.minimum.at(emin, iu, e[u])
    return bkey, bs, bt, bg, bid, emin

def au_noise(pts):
    """Per-feather stand-in for FeatherCard au_noise (Noise Texture scale 1.4 -> factor ~0..1) -> offset noise*0.35-0.175."""
    from mathutils import noise, Vector
    return np.array([(0.5 + 0.5 * noise.noise(Vector(tuple(p * 1.4)), noise_basis="PERLIN_ORIGINAL")) * 0.35 - 0.175 for p in pts], np.float32)

FIELDS = {}; SEEDS = {}
for name, (L, Wd, sp, kpt, amp) in LEVELS.items():
    w = W_[name]; S = np.flatnonzero(w > 0.02)
    if len(S) == 0: continue
    if "seeds" in ARGS:                                   # mantle pass: reuse the pass-3 seed layout so unchanged areas repaint identically
        z = np.load(ARGS["seeds"]); seeds, jit, rv = z[name + "_s"], z[name + "_j"], z[name + "_r"]
    else:
        half = S[X[S] <= 0.0]; ci = rng.permutation(half)[:200000]
        sd = poisson(Pw[ci].astype(np.float64), sp)
        mir = sd[sd[:, 0] < -0.3 * sp] * np.array([-1, 1, 1]); seeds = np.vstack([sd, mir])
        jit = rng.uniform(-1, 1, len(sd)); jit = np.concatenate([jit, jit[sd[:, 0] < -0.3 * sp]])
        rv = rng.uniform(-1, 1, len(sd)); rv = np.concatenate([rv, rv[sd[:, 0] < -0.3 * sp]])
    SEEDS[name + "_s"], SEEDS[name + "_j"], SEEDS[name + "_r"] = seeds, jit, rv
    ra = au_noise(seeds)
    bkey, bs, bt, bg, bid, emin = splat(S, seeds, jit, L, Wd, kpt, F[S])
    covd = bid >= 0; sh = ss(0.34, 0.0, emin)
    grad = ss(-0.3, 0.95, bs); hl = ss(0.62, 0.88, bg) * ss(1.0, 0.9, bg) * ss(0.15, 0.55, bs)
    rach = (1 - ss(0.03, 0.09, np.abs(bt))) * ss(0.05, 0.2, bs) * ss(0.9, 0.6, bs) * (name == "big")
    dp = amp * (P_["shadow"] * sh + P_["grad"] * (1 - grad) + 0.035 * np.where(covd, rv[np.maximum(bid, 0)], 0))
    dp = np.where(covd, dp, amp * 0.3)
    FIELDS[name] = (S, dp, amp * P_["hl"] * (hl + 0.5 * rach) * covd, ss(0.45, 0.95, bs) * covd * (bg < 1),
                    np.where(covd, ra[np.maximum(bid, 0)], 0))
    say(f"level {name}: {len(seeds)} seeds, {len(S)} texels, covered {covd.mean():.3f}, mean dp {float(dp.mean()):.3f}")

if "dump" in ARGS: np.savez(ARGS["dump"], **SEEDS); say("seeds dumped", ARGS["dump"])
# ---------------- 6. locks: one bold feather per lock shell (root->tip from geometry) ----------------
npoly = len(me.polygons); ls_ = np.empty(npoly, np.int32); lt_ = np.empty(npoly, np.int32)
me.polygons.foreach_get("loop_start", ls_); me.polygons.foreach_get("loop_total", lt_)
CV = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", CV)
polys = [CV[a:a + b] for a, b in zip(ls_, lt_)]
bodyp = [polys[i].tolist() for i in np.flatnonzero((fpart == 0) & (flock == 0))]
bvh = BVHTree.FromPolygons([tuple(v) for v in V.tolist()], bodyp)
LS = np.zeros(n, np.float32); LT = np.zeros(n, np.float32); LR = np.zeros(n, np.float32); LN0 = np.zeros((n, 3), np.float32)
for lid in np.unique(flock[(flock > 0) & ~is_sh(flock)]):
    vs = np.unique(np.concatenate([polys[i] for i in np.flatnonzero(flock == lid)])); P = V[vs]; c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c, full_matrices=False); a1, a2 = vt[0], vt[1]; pr = (P - c) @ a1
    lo, hi = pr < np.quantile(pr, 0.15), pr > np.quantile(pr, 0.85)
    dist = lambda m: np.mean([bvh.find_nearest(tuple(p))[3] or 0 for p in P[m]])
    if dist(lo) > dist(hi): a1 = -a1; pr = -pr
    smin, smax = pr.min(), pr.max(); ps = (pr - smin) / (smax - smin); lat = np.abs((P - c) @ a2)
    bins = np.linspace(0, 1, 9); hw = np.array([lat[(ps >= bins[k] - 0.07) & (ps <= bins[k + 1] + 0.07)].max(initial=0) for k in range(8)])
    hw = np.maximum(hw, 0.25 * hw.max()); m = lck == lid; q = Pw[m] - c
    s = ((q @ a1) - smin) / (smax - smin); LS[m] = s; LT[m] = (q @ a2) / np.interp(s, (bins[:-1] + bins[1:]) / 2, hw)
    LR[m] = au_noise([c * np.array([-1, 1, 1]) if c[0] > 0 else c])[0]                  # mirrored locks share the hue
    hit = bvh.find_nearest(tuple(c)); LN0[m] = np.array(c - np.array(hit[0])) / max(np.linalg.norm(c - np.array(hit[0])), 1e-6)
at = np.abs(LT); s = LS
chev = (s - 0.45 * at) * 3.2; chev = chev - np.floor(chev)
lk_dp = 0.18 * (1 - ss(0.0, 0.35, s)) + 0.12 * ss(0.6, 1.0, at) + 0.06 * (LT < 0) + \
        0.08 * ss(0.84, 0.96, chev) * ss(0.15, 0.3, s) * ss(0.85, 0.7, s) * ss(0.1, 0.22, at)
lk_dp += 0.22 * ss(0.08, 0.11, at) * ss(0.18, 0.12, at) * ss(0.08, 0.25, s) * ss(0.97, 0.8, s)   # dark flank lines: crisp quill
lk_hl = 0.95 * (1 - ss(0.05, 0.10, at)) * ss(0.08, 0.25, s) * ss(0.97, 0.8, s) + 0.35 * ss(0.62, 0.85, s) * ss(0.45, 0.7, at) * ss(1.0, 0.85, at)
lk_tip = ss(0.5, 0.92, s)
say("locks", len(np.unique(flock[(flock > 0) & ~is_sh(flock)])))

# ---------------- 6b. MOBA top-down (mantle pass): one painted feather per GEOMETRIC shingle / crest piece; designed rows only behind them ----------------
def snap(xy):
    out = []
    for x, y in xy:
        h = bvh.ray_cast((x, y, 3.0), (0, 0, -1.0))
        if h[0] is not None: out.append(tuple(h[0]))
    return np.array(out)
def splat_planar(S, seeds, fvec, L, Wd, kpt):
    """Like splat(), but each feather is evaluated in ONE planar frame (seed normal / flow): outlines stay clean curves (no per-texel wobble)."""
    PS = Pw[S]; NS = Nw[S]; m = len(S); fr = []
    bkey = np.full(m, np.inf, np.float32); bs = np.zeros(m, np.float32); bt = np.zeros(m, np.float32); bg = np.full(m, 9.0, np.float32)
    bid = -np.ones(m, np.int64); emin = np.full(m, np.inf, np.float32)
    for i, sd in enumerate(seeds):
        near = np.linalg.norm(PS - sd, axis=1) < 0.06; nn = nrm(NS[near].mean(0)) if near.any() else np.array([0, 0, 1.0])
        f = np.asarray(fvec[i], np.float64); f = nrm(f - nn * (f @ nn)); fr.append((nn, f, np.cross(nn, f)))
    def shape(i):
        nn, f, bb = fr[i]; dx = PS - seeds[i]; s_ = dx @ f / L; t_ = dx @ bb / Wd; at_ = np.abs(t_)
        g = np.where(s_ >= 0, np.sqrt(s_ * s_ + (at_ * (1 + kpt * np.clip(s_, 0, 1))) ** 2), at_)
        ok = (np.abs(dx @ nn) < 0.5 * L) & (s_ > -0.45) & (s_ < 1.5) & ((NS @ nn) > 0.2); return s_, t_, g, ok, float(seeds[i] @ f)
    for i in range(len(seeds)):
        s_, t_, g, ok, k = shape(i); u = ok & (g < 1) & (k < bkey); bkey[u] = k; bs[u] = s_[u]; bt[u] = t_[u]; bg[u] = g[u]; bid[u] = i
    for i in range(len(seeds)):
        s_, t_, g, ok, k = shape(i); u = ok & (g >= 1) & (s_ > 0.15) & (k < bkey - 1e-6); emin[u] = np.minimum(emin[u], (g - 1)[u])
    return bkey, bs, bt, bg, bid, emin
wT = BODY * ss(0.25, 0.5, NZ) * ss(-0.74, -0.6, Y) * ss(1.05, 0.9, Y) * ss(0.85, 1.0, Z)
rows = [(0.50, (0.12, 0.42)), (0.78, (0.27,))]                                   # behind the geometric shingles only
half = [(-x, y) for y, xs in rows for x in xs]; sdT = snap(half + [(-hx, hy) for hx, hy in half])
ST = np.flatnonzero((wT > 0.02) & (Y > 0.3)); fT = [(0.55 * np.clip(p[0] / 0.15, -1, 1), 1.0, -0.2) for p in sdT]
kb, sT, tT, gT, idT, eT = splat_planar(ST, sdT, fT, P3["shL"], P3["shW"], 0.35)
cvT = idT >= 0; raT = au_noise(sdT)
DPT = np.where(cvT, 0.9 * ss(0.14, 0.0, eT) + 0.12 * (1 - ss(0.0, 0.55, sT)), 0.4)
HLT = (ss(0.84, 0.94, gT) * ss(1.0, 0.965, gT) * ss(0.35, 0.6, sT) + 0.25 * (1 - ss(0.02, 0.05, np.abs(tT))) * ss(0.1, 0.3, sT) * ss(0.85, 0.6, sT)) * cvT
TIPT = np.maximum(ss(0.58, 0.74, sT), ss(0.6, 0.8, gT) * ss(0.2, 0.45, sT)) * cvT * (gT < 1)   # aurora rims the trailing outline
sdC = snap([(0.0, y) for y in np.arange(0.52, 1.0, 0.14)])                      # painted crest continues behind the geometric crest
wCd = BODY * ss(0.17, 0.1, AX) * ss(0.2, 0.4, NZ) * ss(0.35, 0.5, Y) * ss(1.1, 0.95, Y); SC = np.flatnonzero(wCd > 0.02)
kc, sC, tC, gC, idC, eC = splat_planar(SC, sdC, [(0, 1.0, -0.1)] * len(sdC), P3["crL"], P3["crW"], 0.9)
cvC = (idC >= 0) & (gC < 1); raC = au_noise(sdC)
DPC = 0.7 * ss(0.12, 0.0, eC) + 0.1 * (1 - ss(0.0, 0.5, sC)) + 0.3 * ss(0.8, 0.97, gC) * (sC < 0.55)
HLC = ss(0.84, 0.95, gC) * ss(1.0, 0.97, gC) * (sC > 0.5) + 0.6 * (1 - ss(0.04, 0.1, np.abs(tC))) * ss(0.1, 0.3, sC) * ss(0.85, 0.6, sC)
TIPC = ss(0.55, 0.75, sC)
# geometric shingles: pattern straight from the modelled (s, t) params -> rims follow the modelled edge exactly
sS, aT = SHs_, np.abs(SHt_); crest = (lck >= 151) & (lck <= 199)
chev = (sS - 0.35 * aT) * 5.0; chev = chev - np.floor(chev)
DPS = 0.12 * (1 - ss(0.0, 0.5, sS)) + 0.07 * ss(0.85, 0.97, chev) * ss(0.15, 0.3, sS) * ss(0.8, 0.6, sS) * ss(0.12, 0.22, aT) \
      + 0.26 * ss(0.045, 0.07, aT) * ss(0.10, 0.07, aT) * ss(0.1, 0.25, sS) * ss(0.92, 0.75, sS)                    # crisp quill flank
HLS = ss(0.80, 0.92, aT) * ss(1.0, 0.965, aT) * ss(0.3, 0.6, sS) + 0.75 * (1 - ss(0.018, 0.04, aT)) * ss(0.08, 0.25, sS) * ss(0.92, 0.72, sS)
TIPS = np.where(crest, np.maximum(ss(0.55, 0.75, sS), ss(0.72, 0.88, aT) * ss(0.2, 0.5, sS)),
                np.maximum(ss(0.58, 0.8, sS), ss(0.66, 0.84, aT) * ss(0.2, 0.45, sS)))                       # aurora on the trailing edge + tip
fl_sh = np.unique(flock[is_sh(flock)]); SHHUE = {}
for k in fl_sh[fl_sh < 1000]:
    vs = np.unique(np.concatenate([polys[i] for i in np.flatnonzero(flock == k)])); c = V[vs].mean(0); SHHUE[int(k)] = au_noise([c])[0]
RAS = np.array([SHHUE.get(int(k) - 1000 if k > 1000 else int(k), 0.0) for k in lck[SH]], np.float32)
# crisp cool drop-shadow under every shingle rim that lies ABOVE the texel (rims are smooth modelled curves)
from mathutils import kdtree
rp, rid = [], []; SHB = pattr("sh_b")
for k in fl_sh:
    vs = np.unique(np.concatenate([polys[i] for i in np.flatnonzero(flock == k)]))
    for side in (-1, 1):
        r = vs[(np.abs(SHT[vs] - side) < 1e-3) | (SHS[vs] > 0.999)]; r = r[np.argsort(SHS[r])]
        r = r[SHB[r] < 0.5]
        for a_, b_ in zip(r[:-1], r[1:]):
            for u in np.linspace(0, 1, max(2, int(np.linalg.norm(V[b_] - V[a_]) / 0.01)), endpoint=False): rp.append(V[a_] * (1 - u) + V[b_] * u); rid.append(k)
rp = np.array(rp); rid = np.array(rid); kd = kdtree.KDTree(len(rp))
for i, q in enumerate(rp): kd.insert(q, i)
kd.balance(); SHAD = np.zeros(n, np.float32); own = np.where(lck > 1000, lck - 1000, lck)
for j in np.flatnonzero((SH | BODY) & (Z > 1.0) & (Y > -1.1) & (Y < 0.9)):
    if kd.find(Pw[j])[2] > 0.07: continue
    for q, i, d in kd.find_range(Pw[j], 0.07):
        k = rid[i]; k = k - 1000 if k > 1000 else k
        if k != own[j] and (np.asarray(q) - Pw[j]) @ Nw[j] > 0.006: SHAD[j] = max(SHAD[j], ss(0.07, 0.012, d))
say(f"mantle: {len(fl_sh)} geometric shingles/crest on {int(SH.sum())} texels, rim pts {len(rp)}, shadowed {int((SHAD > 0.1).sum())}; rows {len(sdT)}, crest {len(sdC)}")

# ---------------- 7. face disc: fine radiating strokes around each eye (very subtle, keeps the clean white disc) ----------------
ec = np.where((X < 0)[:, None], ECEN[0], ECEN[1]); dxz = Pw[:, [0, 2]] - ec[:, [0, 2]]; r = np.linalg.norm(dxz, axis=1)
th = np.arctan2(dxz[:, 1], dxz[:, 0]) * np.sign(X + 1e-9)
strokes = ss(0.55, 0.95, np.cos(th * 38 + 2.5 * np.sin(r * 45))) * ss(ERAD + 0.015, ERAD + 0.05, r) * ss(0.34, 0.22, r)
disc_dp = P_["disc"] * strokes * disc

# ---------------- 8. composite ----------------
DP = np.zeros(n, np.float32); HL = np.zeros(n, np.float32); TIP = np.zeros(n, np.float32); RA = np.zeros(n, np.float32); wsum = np.zeros(n, np.float32)
for name, (S, dp, hl, tp, ra) in FIELDS.items():
    w = W_[name][S]; DP[S] += w * dp; HL[S] += w * hl; TIP[S] += w * tp; wsum[S] += w
    dom = w > 0.5; RA[S[dom]] = ra[dom]
DP[LOCKS] = lk_dp[LOCKS]; HL[LOCKS] = lk_hl[LOCKS]; TIP[LOCKS] = lk_tip[LOCKS]; RA[LOCKS] = LR[LOCKS]; H[LOCKS] = 1.0
DP += disc_dp
w = wT[ST] * cvT; DP[ST] = (1 - w) * DP[ST] + w * DPT; HL[ST] = (1 - w) * HL[ST] + w * HLT; TIP[ST] = (1 - w) * TIP[ST] + w * TIPT
RA[ST[w > 0.5]] = np.where(cvT, raT[np.maximum(idT, 0)], 0)[w > 0.5]
w = (wCd[SC] * cvC); DP[SC] = (1 - w) * DP[SC] + w * DPC; HL[SC] = (1 - w) * HL[SC] + w * HLC; TIP[SC] = (1 - w) * TIP[SC] + w * TIPC
RA[SC[w > 0.5]] = raC[np.maximum(idC, 0)][w > 0.5]
wTop = wT * 1.0; wTop[ST] *= cvT; wTop[SC] = np.maximum(wTop[SC], w); H = np.maximum(H, wTop)
DP[SH] = DPS[SH]; HL[SH] = HLS[SH]; TIP[SH] = TIPS[SH]; RA[SH] = RAS; H[SH] = 1.0; wTop[SH] = 1.0
DP = np.maximum(DP, 0.85 * SHAD)
# base: prepaint albedo low-passed in 3D (body + locks), dark outliers dropped (two stages)
bm = BODY | LOCKS | SH; Pb = Pw[bm]; cb = pre[bm]; l0 = lum(cb)
m1 = vox(Pb, np.c_[l0], np.ones(len(Pb)), P_["vox"], P_["vox_pass"])[:, 0]
wt = ss(0.55, 0.8, l0 / np.maximum(m1, 1e-3)) + 1e-4
base = pre.copy(); base[bm] = vox(Pb, cb, wt, P_["vox"], P_["vox_pass"])
ao = np.load(os.path.join(LP, "bake_ao.npy")).reshape(-1, 4)[iw]; aov = np.where(ao[:, 3] > 0.5, ao[:, 0], 1.0)
aov[bm] = vox(Pb, np.c_[aov[bm]], np.ones(len(Pb)), 0.02, 2)[:, 0]
aofac = 0.5 + 0.5 * ss(0.35, 1.0, aov)                 # painted shadow weaker where baked AO already darkens (no muddy double-dark)
a = np.clip(np.clip((Y + 1.6) / 4.8, 0, 1) + RA, 0, 1)
aur = np.stack([np.interp(a, AUR_T, AUR[:, c]) for c in range(3)], 1)
dz = np.clip(np.maximum(P_["desat"] * H, P3["top_desat"] * wTop), 0, 1)[:, None] * bm[:, None]; lb = lum(base)[:, None]
base = base * (1 - dz) + lb * np.array([0.98, 0.98, 1.0]) * dz      # whiter hero base: aurora lives on the tips
col = base.copy(); L0 = lum(col)[:, None]
amt = np.clip(H * TIP * (P_["tip"] + (P3["top_tip"] - P_["tip"]) * wTop), 0, 1)[:, None]
col = col * (1 - amt) + aur * np.clip(L0 / 0.8, 0.4, 1.15) * amt
k = np.clip(DP * aofac, 0, 1)[:, None]; col = col * (1 - k + k * SHADOW)
h = np.clip(HL, 0, 1)[:, None] * 0.6; col = col + (WARM * np.maximum(L0, 0.75) - col) * h
lam = lambda nn: 0.45 + 0.55 * np.clip(nn @ KEY, 0, 1)          # counter-shade lock facets towards a smooth feather (LD_key)
comp = np.clip(lam(LN0[LOCKS]) / lam(Nw[LOCKS]), *P3["lock_comp"]); col[LOCKS] *= (P3["lock_val"] * comp)[:, None]
gain = np.clip(lum(pre[BODY]).mean() / max(lum(col[BODY]).mean(), 1e-6), 1.0, 1.08); col[bm] *= gain   # keep the body as bright as before
OUTl = pre.copy(); OUTl[EDIT] = col[EDIT]; say('gain', float(gain))
say("lum body pre", float(lum(pre[BODY]).mean()), "post", float(lum(OUTl[BODY]).mean()), "sat post", float((OUTl[BODY].max(1) - OUTl[BODY].min(1)).mean()))

# ---------------- 9. write: untouched parts keep prepaint bytes; gutters dilated 40 px ----------------
out = pre_s.reshape(-1, 3).copy(); out[iw[EDIT]] = l2s(OUTl[EDIT])
out = out.reshape(RES, RES, 3); out, _ = dilate(out, Wm, 40)
if "merge" in ARGS:            # mantle pass: keep the pass-3 texels away from the changed geometry (3D blend band), new paint on/near it
    cm = (chg > 0.5) | SH; wv = np.clip(vox(Pw, np.c_[cm.astype(np.float32)], np.ones(n), 0.03, 3)[:, 0] * 3.0, 0, 1); wv[cm] = 1.0
    Wf = np.zeros((RES * RES, 1), np.float32); Wf[iw, 0] = wv; Wf, _ = dilate(Wf.reshape(RES, RES, 1), Wm, 40)
    old3 = load_png(ARGS["merge"])[..., :3]; out = old3 * (1 - Wf) + out * Wf; say("merged; new-weight texels", int((Wf > 0.01).sum()))
save_png(out, OUTP)
pat = np.ones((RES * RES, 3), np.float32); pat[iw] = (1 - np.clip(DP, 0, 1) + np.clip(HL, 0, 1) * 0.3)[:, None]
pat = pat.reshape(RES, RES, 3); save_png(down(pat, 4), os.path.join(LP, "paint_dbg_pattern.png"))
save_png(down(out, 4), os.path.join(LP, "paint_dbg_q25.png"))
# sheet tiles (1400x1050, texture 1024 centred): prepaint | painted
ref2 = os.path.join(LP, "T_Kit_Game_Albedo_paint2.png")
for nm, img in (("texA", load_png(ref2)[..., :3] if os.path.exists(ref2) else pre_s), ("texB", out)):
    cv = np.full((1050, 1400, 3), 0.12, np.float32); t = down(img, 2); cv[13:1037, 188:1212] = t
    save_png(cv, os.path.join(ROOT, "renders", "current", f"{ARGS.get('tag', 'paint3_pass')}_{nm}.png"))
open(os.path.join(LP, "paint_log.txt"), "w").write("\n".join(log)); say("done")
