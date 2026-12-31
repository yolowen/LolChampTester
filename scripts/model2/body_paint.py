"""body_paint.py - hand-painted albedo for the Kit model 2 body; called by body.py (paint()), never run alone.
Every texel knows its place on the model (rest position, normal, feather number, s = root..tip, t = left..right), so all patterns are painted
in 3D or along the feather itself and no seam can show. Order: shape paint -> aurora -> strokes -> baked shadow between the tiers -> light from above."""
import bpy, numpy as np, os, math, time
from mathutils.bvhtree import BVHTree
ROOT = r"C:\Champ Tester"; OUTDIR = os.path.join(ROOT, "review", "model2", "body"); RES = 2048
HC = np.array([0, -1.12, 1.88]); _y = math.radians(10); HR = np.array([[math.cos(_y), -math.sin(_y), 0], [math.sin(_y), math.cos(_y), 0], [0, 0, 1.0]])
C = lambda *a: np.array(a, np.float32)
WHITE, LILAC, DEEP = C(.975, .985, 1.0), C(.83, .85, .965), C(.58, .60, .85)
AUR = np.array([(.22, .84, .58), (.10, .72, .74), (.28, .50, .90), (.54, .34, .90), (.93, .38, .76)], np.float32); AT = np.array([0, .28, .5, .72, 1.0])      # green teal blue purple pink
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, k): k = np.asarray(k); k = k[..., None] if k.ndim == 1 else k; return a * (1 - k) + b * k
def aur(h): h = np.clip(h, 0, 1); return np.stack([np.interp(h, AT, AUR[:, c]) for c in range(3)], -1).astype(np.float32)
def h1(i): i = i.astype(np.int64); x = (i * 374761393 + 668265263) & 0xffffffff; x = ((x ^ (x >> 13)) * 1274126177) & 0xffffffff; return ((x ^ (x >> 16)) & 0xffff) / 65535.0
def noise(*c):
    """Smooth value noise 0..1 in 1, 2 or 3 dimensions."""
    I = [np.floor(x).astype(np.int64) for x in c]; f = [x - i for x, i in zip(c, I)]; f = [t * t * (3 - 2 * t) for t in f]; r = 0
    for m in range(2 ** len(c)):
        w = 1.0; k = np.zeros(len(c[0]), np.int64)
        for d in range(len(c)): b = (m >> d) & 1; w = w * (f[d] if b else 1 - f[d]); k = k * 92821 + (I[d] + b) * (7919 + 104729 * d)
        r = r + w * h1(k)
    return r

def raster(M):
    TRI = -np.ones((RES, RES), np.int32); B = np.zeros((RES, RES, 3), np.float32); T = []
    for i, f in enumerate(M["F"]):
        if M["mir"][i]: continue
        for k in range(1, len(f) - 1): T.append((i, 0, k, k + 1))
    for ti, (i, a, b, c) in enumerate(T):
        q = np.array([M["uv"][i][j] for j in (a, b, c)]) * RES; x0, y0 = np.floor(q.min(0)).astype(int) - 1; x1, y1 = np.ceil(q.max(0)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, RES), min(y1, RES)
        xs, ys = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); (ax, ay), (bx, by), (cx, cy) = q; d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9 or xs.size == 0: continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / d; l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / d; l3 = 1 - l1 - l2; m = (l1 >= -.02) & (l2 >= -.02) & (l3 >= -.02)
        yi, xi = ys[m].astype(int), xs[m].astype(int); TRI[yi, xi] = ti; B[yi, xi] = np.stack([l1[m], l2[m], l3[m]], -1)
    return TRI, B, T

def bake_ao(o, M, dist, spp):
    """Shadow between the layers, baked with Cycles; the mirrored half is moved out of the picture."""
    sc = bpy.context.scene; me = o.data.copy(); b = bpy.data.objects.new("ao_tmp", me); sc.collection.objects.link(b); uv = np.array([c for f in M["uv"] for c in f], np.float32); mir = np.repeat(np.array(M["mir"]), [len(f) for f in M["F"]]); uv[mir > 0, 0] += 3
    me.uv_layers["UVMap"].data.foreach_set("uv", uv.ravel()); mat = bpy.data.materials.new("ao_tmp"); mat.use_nodes = True; im = bpy.data.images.new("ao_tmp", RES, RES, float_buffer=True); im.colorspace_settings.name = "Non-Color"
    n = mat.node_tree.nodes.new("ShaderNodeTexImage"); n.image = im; mat.node_tree.nodes.active = n; me.materials.clear(); me.materials.append(mat); hid = {x: x.hide_render for x in bpy.data.objects}
    for x in bpy.data.objects: x.hide_render = x != b
    for x in bpy.context.view_layer.objects: x.select_set(False)
    b.select_set(True); bpy.context.view_layer.objects.active = b; eng = sc.render.engine; sc.render.engine = "CYCLES"; sc.cycles.samples = spp; sc.cycles.use_denoising = False; w = sc.world or bpy.data.worlds.new("w"); sc.world = w; keep = w.light_settings.distance; w.light_settings.distance = dist
    bpy.ops.object.bake(type="AO", margin=6, use_clear=True); a = np.empty(RES * RES * 4, np.float32); im.pixels.foreach_get(a); w.light_settings.distance = keep; sc.render.engine = eng
    for x, h in hid.items(): x.hide_render = h
    bpy.data.objects.remove(b); bpy.data.meshes.remove(me); bpy.data.images.remove(im); bpy.data.materials.remove(mat); a = a.reshape(RES, RES, 4)[..., 0]
    return a
def blur(a, m, k=1):
    m = m.astype(np.float32); s = a * m
    for _ in range(k):
        for ax in (0, 1): s = (np.roll(s, 1, ax) + 2 * s + np.roll(s, -1, ax)) / 4; m = (np.roll(m, 1, ax) + 2 * m + np.roll(m, -1, ax)) / 4
    return s / np.maximum(m, 1e-4)
def dilate(rgb, m, it):
    rgb = rgb.copy(); m = m.astype(np.float32)
    for _ in range(it):
        s = np.zeros_like(rgb); k = np.zeros_like(m)
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): s += np.roll(rgb * m[..., None], d, (0, 1)); k += np.roll(m, d, (0, 1))
        f = (m == 0) & (k > 0)
        if not f.any(): break
        rgb[f] = s[f] / k[f][:, None]; m[f] = 1
    return rgb

def paint(o, M, meta, old):
    t0 = time.time(); say = lambda *a: print(f"[paint {time.time() - t0:5.1f}s]", *a, flush=True)
    TRI, B, T = raster(M); cov = TRI >= 0; ti = TRI[cov]; b = B[cov]; n = len(ti); T = np.array(T); V, N, STt = np.array(M["V"]), np.array(M["N"]), np.array(M["st"], float)
    fi = T[ti, 0]; vi = np.array([[M["F"][i][j] for j in (a, k, c)] for i, a, k, c in T])[ti]; I = lambda A: (A[vi] * b[..., None]).sum(1)
    P, Nn, st = I(V), I(N), None; Nn /= np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-9
    stf = np.array([[STt[M["F"][i][j]] for j in (a, k, c)] for i, a, k, c in T]); kind, part, lock = (np.array(M[k])[fi] for k in ("kind", "part", "lock"))
    legk = np.array(M["kind"])[T[:, 0]] == 2                                          # leg tubes: the angle wraps round at 360
    w = legk & (np.ptp(stf[..., 1], axis=1) > math.pi); q = stf[w]; q[..., 1] = np.where(q[..., 1] < .01, 2 * math.pi, q[..., 1]); stf[w] = q
    st = (stf[ti] * b[..., None]).sum(1); ouv = (np.array([[M["ouv"][i][j] for j in (a, k, c)] for i, a, k, c in T])[ti] * b[..., None]).sum(1); say("raster", n, "texels")
    a1 = blur(bake_ao(o, M, .10, 24), cov, 5)[cov]; a2 = blur(bake_ao(o, M, .45, 24), cov, 10)[cov]; say("shadows baked")
    col = np.tile(WHITE, (n, 1)); s, t = st[:, 0], st[:, 1]; X, Y, Z = P.T; h = (P - HC) @ HR.T; sh = np.zeros(n)               # sh: extra painted shade 0..1
    # ---------------------------------------------------------------- feathers
    f = kind >= 3; lk = lock[f] - 1; s_, t_ = s[f], t[f]; A = lambda k: np.array([m[k] for m in meta])[lk]; L, W, tip, hj = A("L"), A("W"), A("tip"), A("hue"); cen = np.array([m["c"] for m in meta]); nw = A("new"); sk = A("seed"); tier = np.array([m["tier"] for m in meta])[lk]; big = tier == "mantle"; big_m = big; tuft = kind[f] == 4
    hw = np.maximum(st[f][:, 2], 1e-4); at = np.minimum(np.abs(t_), 1); x = at * hw; y = s_ * L; sd = sk * 7 + (t_ > 0) * 3; r1 = h1(sk + 5); r2 = h1(sk + 977)
    q = (y - .75 * x); fine = .6 * noise(q / .0065 + sd * 57.0) + .4 * noise(q / .015 + sd * 9.0) - .5; clump = noise(q / .05 + sd * 31.7) - .5; edge = np.minimum(hw - x, (1 - s_) * L * .45)          # metres to the outline
    fur = nw & ~big; sx = np.where(t_ > 0, x, -x) + 7; fine[fur] = (noise(sx / .0075 + sk * 17.0, y / .16 + sk * 3.1) - .5)[fur]; clump[fur] = (noise(sx / .028 + sk * 11.0, y / .28 + sk * 5.3) - .5)[fur]; clump[big] *= .6; fine[big] *= .7      # soft hair on ruff and body feathers
    c = np.tile(WHITE, (len(s_), 1)); shade = .30 * (1 - ss(.05, .50, s_)) + .10 * (t_ < 0) * ss(0, .3, at) + (.20 * -fine + .20 * -clump) * ss(.05, .4, at) * ss(.1, .4, s_) + (r1 - .5) * .10
    split = ss(.36, .30, noise(q / .045 + sd * 13.1)) * ss(.035, .008, edge) * ss(.25, .5, s_) * ss(1.0, .93, s_); shade = shade + .22 * split
    c = mix(c, LILAC, np.clip(shade * 1.25, 0, 1)); c = mix(c, DEEP, np.clip(shade - .55, 0, 1) * .6)
    # coverts: rows of small soft feathers like the wing-root tufts, each row drops a lilac shadow on the next
    xs = t_ * hw; row = np.zeros(len(s_))
    for i in range(5):
        jx = noise(xs / .05 + 9 + i * 13.1 + sk * 2.7); lo = np.abs(((xs / .115 + i * .5 + sk * .37 + .45 * jx) % 1) - .5) * 2; ln = h1(np.floor(xs / .115 + i * .5 + sk * .37 + .45 * jx) + i * 7 + sk); sd_ = y - (-.010 + i * .088 + .050 * (ln - .5) + .034 * (1 - 2 * lo ** 1.7)); on = ss(-.004, .004, sd_); row = np.maximum(row * (1 - on * .7), on * (1 - ss(.0, .060, sd_)))
    cs = mix(np.tile(C(.93, .945, .985), (len(s_), 1)), C(.70, .71, .90), np.clip(.50 * row * ss(.86, .66, s_) + .25 * ss(.65, 1, at) * (1 - s_) - .35 * clump - .25 * fine, 0, 1)); c = np.where(big[:, None], cs, c)
    cy = cen[lk]; back = ss(-.5, 1.0, cy[:, 1]); pf = P[f]; ty = (pf[:, 1] - 2.95) * .9 + (pf[:, 2] - 1.25) * .4; tv = np.clip(ty / 1.05 + .10 * (r2 - .5) + .10 * clump, 0, 1.1); hue = np.where(tuft, .62 + .40 * ss(.15, .85, tv), np.interp(cy[:, 1], (-1.3, -.8, -.2, .5, 2.0, 3.0), (.04, .10, .30, .56, .68, .74)) + (r2 - .5) * .20 + .10 * (s_ - .7))
    hd = np.char.startswith(tier, "head"); hue = np.where(hd, np.clip(.70 - .75 * ss(.0, .30, 1.88 + .33 - cy[:, 2]), .02, .8), hue); sp = tier == 'spine'; hue = np.where(sp, np.interp(cy[:, 1], (-.8, 1.0), (.70, .60)) + (r2 - .5) * .12, hue); hue = hue - ~tuft * .16 * ss(.9, .5, s_)      # purple crown -> green cheeks
    col_a = aur(hue); col_a = np.where(tuft[:, None], col_a * .74 + .26, col_a); start = np.where(big, .60, np.where(nw, .70 + .06 * (r1 - .5), np.where(hd, .42, .75 - .16 * tip))); hue = np.where(nw, hj + (r2 - .5) * .05 + .10 * (s_ - .8), hue); col_a = np.where(nw[:, None], aur(hue) * np.where(big, .66, .92)[:, None] + np.where(big, .34, .08)[:, None], col_a); k = np.where(tuft, .15 + .85 * ss(-.02, .38, tv), 0) + ~tuft * ss(start + (r2 - .5) * .12, np.where(big, .92, np.where(nw, 1.04, .97)), s_ + .16 * at * ss(.3, .7, s_) + .13 * clump + .10 * fine) * np.clip(tip * 1.02, 0, 1); k0 = ss(.25, .85, s_) * tip * .16 * ~tuft * np.where(nw, .5, 1); c = mix(c, col_a, k0); c = mix(c, col_a, k * np.where(tuft, .88, .86))
    c = mix(c, col_a * .70 + .05, k * ss(.55, 1, at) * .22 + .30 * k * split + .5 * k * np.maximum(-fine - .1, 0)); c = mix(c, col_a * .5 + .5, .9 * k * np.maximum(fine - .1, 0)); c = mix(c, np.clip(col_a * .45 + .62, 0, 1), k * ss(.016, .007, edge) * np.where(tuft, .35, np.where(nw, .35, .7)))                               # pale rim round the tip
    c = mix(c, C(1, 1, 1), (1 - k) * ss(.018, .008, edge) * ss(.35, .6, s_) * .8)
    sw = .0060 * (1 - .65 * s_); xx = t_ * hw; quill = np.where(nw, 0, 1) * ss(sw, sw * .5, np.abs(xx)) * ss(.04, .15, s_) * ss(.85, .55, s_); c = mix(c, LILAC * .86 * (1 - k[:, None] * .3), ss(sw * 2.4, sw * 1.2, np.abs(xx - sw * 1.5)) * np.where(nw, 0, 1) * .16 * ss(.05, .2, s_) * ss(.85, .55, s_)); c = mix(c, C(1, 1, 1), quill * .7)
    col[f] = c
    # ---------------------------------------------------------------- body skin: quiet fur, abdomen rings
    f = kind == 1; u, a = s[f], t[f]; p = P[f]; al = p[:, 1] * .95 - p[:, 2] * .3; ar = a * .42; g = noise(al / .085 + 40 * h1(np.floor(ar / .02)), ar / .013) - .5; g2 = noise(al / .22 + 9, ar / .09 + 3) - .5
    SEG = [.30, .56, .84, 1.10, 1.35, 1.59, 1.82, 2.04, 2.3]; yy = p[:, 1] + .02 * np.cos(a * 12) * 0; i = np.clip(np.searchsorted(SEG, yy) - 1, 0, len(SEG) - 2); S0 = np.array(SEG)[i]; S1 = np.array(SEG)[i + 1]; v = np.clip((yy - S0) / (S1 - S0), 0, 1)
    abd = ss(.5, .6, yy) * ss(2.12, 2.04, yy); topm = ss(2.2, .9, a); c = np.tile(WHITE, (len(u), 1)); shade = np.clip(.16 + .30 * -g + .25 * -g2, 0, 1) * (1 - .3 * abd); shade = shade + abd * (.70 * (1 - ss(.0, .45, v)))
    c = mix(c, LILAC, np.clip(shade, 0, 1)); c = mix(c, DEEP, np.clip(abd * (1 - ss(0, .14, v)) * .30, 0, 1)); band = abd * ss(.62, .92, v + .10 * g + .05 * g2) * ss(1.02, .97, v); c = mix(c, aur(.50 + .22 * ss(.6, 2.0, yy)), band * (.14 + .26 * topm)); c = mix(c, C(1, 1, 1), abd * ss(.93, .985, v) * .85)
    dors = ss(.45, .0, a) * ss(.5, .7, yy) * ss(2.1, 1.9, yy) * ss(.25, .7, v); c = mix(c, aur(.60 + .14 * ss(.5, 2.0, yy)), dors * .42); thr = ss(-.45, -.70, yy); c = mix(c, LILAC, ss(.45, .2, yy) * .6 * (1 - thr) + ss(2.05, 2.15, yy) * .6); rw = p[:, 2] / .115; cc = a / .20 + .5 * (np.floor(rw) % 2); sc = (rw + .45 * np.cos(2 * np.pi * cc)) % 1; c = mix(c, C(1, 1, 1), thr * .55); c = mix(c, LILAC, thr * np.clip(.50 * ss(.62, 1, sc) + .35 * -g, 0, 1)); col[f] = c      # throat: soft painted feather rows, white with lilac between
    # ---------------------------------------------------------------- legs, paws, pads, talons
    f = kind == 2; p = P[f]; a = t[f]; g = noise(p[:, 2] / .07 + 40 * h1(np.floor(a / .16)), a / .11) - .5; c = np.tile(WHITE, (len(a), 1)); c = mix(c, LILAC, np.clip(.12 + .35 * -g + .35 * ss(.35, .6, p[:, 2]) + .25 * ss(.0, 1, np.sin(a)) + .25 * ss(.2, -1, np.cos(a)), 0, 1)); col[f] = c
    f = part == 8; p = P[f]; g = noise(p[:, 0] / .012, p[:, 1] / .05, p[:, 2] / .012) - .5; col[f] = mix(np.tile(WHITE, (len(p), 1)), LILAC, np.clip(.05 + .25 * -g + .5 * ss(.05, -.01, p[:, 2]), 0, 1))
    f = part == 6; p = P[f]; g = noise(*(p.T / .02)) - .5; col[f] = C(.55, .43, .55) * (1 + .15 * g[:, None])
    f = part == 9; col[f] = mix(np.tile(C(.17, .15, .27), (f.sum(), 1)), C(.50, .50, .66), ss(.35, .9, Nn[f][:, 2]) * .7)
    f = part == 5; o_ = ouv[f]; col[f] = old["px"][np.clip((o_[:, 1] * RES).astype(int), 0, RES - 1), np.clip((o_[:, 0] * RES).astype(int), 0, RES - 1)]
    # ---------------------------------------------------------------- head: white disc, aurora round its rim, dark lid line
    f = part == 1; p = h[f]; ax = np.abs(p[:, 0]); th = np.arctan2(ax, p[:, 2]); ec = np.array([.126, -.177, .016]); r = np.hypot(p[:, 0], p[:, 2]); nh = Nn[f] @ HR.T
    fur = noise(th * 26 + 3 * noise(p[:, 1] / .06), p[:, 1] / .05 + 7) - .5; fur2 = noise(th * 60, r / .045) - .5; big = noise(th * 9 + 2, p[:, 1] / .12) - .5
    c = np.tile(WHITE, (len(p), 1)); dep = p[:, 1] + .055 * fur + .04 * big; rim = ss(-.150, -.055, dep); re = np.hypot(ax - ec[0], p[:, 2] - ec[2]); str_ = noise(np.arctan2(p[:, 2] - ec[2], ax - ec[0]) * 11, re / .09) - .5
    c = mix(c, LILAC, np.clip((.20 * -str_ + .14 * -fur2) + .30 * ss(.125, .07, re) + .10, 0, 1) * (1 - rim)); hue = np.clip(.76 - .78 * ss(.35, 1.45, th) + .28 * ss(2.0, 2.9, th) + .20 * big, 0, 1); ac = aur(hue)
    c = mix(c, ac, rim * (.46 + .6 * fur)); c = mix(c, ac * .8, rim * ss(.05, .35, -fur) * .35); c = mix(c, np.clip(ac * .4 + .62, 0, 1), rim * ss(.15, .4, fur) * .7)
    brow = ss(.55, .25, th) * ss(.10, .22, p[:, 2]) * (1 - rim); c = mix(c, aur(np.full(len(p), .70)), brow * (.26 + .3 * fur)); cheek = ss(.17, .26, r) * (1 - rim) * ss(.7, 1.3, th); c = mix(c, ac, cheek * (.20 + .35 * np.maximum(fur2, 0)))
    ev = np.flatnonzero(old["part"] == 2); eb = BVHTree.FromPolygons(((old["V"] - HC) @ HR.T).tolist(), [old["F"][i] for i in ev]); de = np.full(len(p), 9.0); nr = np.flatnonzero(re < .13); de[nr] = [eb.find_nearest(tuple(p[i]))[3] for i in nr]
    c = mix(c, C(.62, .60, .84), ss(.040, .012, de) * .55); above = ss(.005, .035, p[:, 2] - ec[2]); c = mix(c, C(.55, .54, .78), above * ss(.060, .010, de) * .75); c = mix(c, C(.16, .13, .25), ss(.0085, .0050, de) * (.65 + .35 * above)); col[f] = c
    f = part == 4; p = h[f]; g = noise(p[:, 0] / .01, p[:, 2] / .05) - .5; c = np.tile(C(.15, .14, .27), (len(p), 1)); c = mix(c, C(.42, .43, .64), ss(.022, .004, np.abs(p[:, 0])) * ss(.2, -.6, Nn[f] @ HR[1]) * .75 + .15 * g); c = mix(c, C(.52, .52, .72), ss(-.055, -.01, p[:, 2]) * .35); col[f] = c
    f = part == 2; p = h[f]; sg = np.sign(p[:, 0]); d = p - np.stack([sg * .134, np.full(len(p), -.194), np.full(len(p), .015)], 1); r = np.linalg.norm(d * [1, .8, 1], axis=1); an = np.arctan2(d[:, 2], d[:, 0]); ray = noise(an * 7 + 20, r / .05) - .5
    c = mix(np.tile(C(1.0, .86, .16), (len(p), 1)), C(.96, .62, .03), ss(.044, .058, r + .005 * ray)); c = mix(c, C(1, .94, .42), ss(.0, -.045, d[:, 2]) * .50); c = mix(c, C(.20, .12, .10), ss(-.006, .036, d[:, 2]) * .93); c = mix(c, C(.60, .34, .02), ss(.0480, .0420, r) * .6)
    c = mix(c, C(.025, .02, .05), ss(.0440, .0410, r)); c = mix(c, C(.10, .07, .13), ss(.0575, .0625, r)); hx, hz = d[:, 0] + .014, d[:, 2] - .013; c = mix(c, C(1, 1, 1), ss(.0088, .0062, np.hypot(hx, hz))); c = mix(c, C(.45, .55, .80), ss(.0060, .0030, np.hypot(d[:, 0] - .015, d[:, 2] + .017)) * .5); col[f] = c
    # ---------------------------------------------------------------- shadow between the tiers and light from above
    kf = np.ones(n); f = kind >= 3; kf[f] = (1 - .85 * ss(.12, .50, s_)) * np.where(np.char.startswith(tier, 'ruff') & (P[f][:, 1] < -.70), .12, 1)          # tips are never buried: only the roots take the tier shadow
    kf[f] = np.where(big_m, np.where(cen[lk][:, 1] < .0, .22, .70) * (1 - .5 * ss(.6, 1, s_)), kf[f])          # the big coverts keep a crisp shadow line under each other
    lit = ~np.isin(part, (2,)); strong = np.where(np.isin(part, (4, 5, 6, 9)), .4, np.where(part == 1, .75, 1.0)) * lit
    k1 = (1 - ss(.15, .92, a1)) * strong * kf * np.where((kind == 1) & (Y < .5), np.where(Y < -.6, 0, .25), np.where(kind == 4, .4, np.where(kind == 2, .45, 1))); k2 = (1 - ss(.10, .85, a2)) * strong * (.35 + .65 * kf) * np.where(kind == 2, .5, np.where((kind == 1) & (Y < -.6), .25, 1)); f = kind >= 3; k2[f] *= np.where(np.char.startswith(tier, 'ruff') & (P[f][:, 1] < -.70), .25, 1); f = part == 8; k1[f] *= 1 - .6 * ss(.07, .11, Z[f]); col = col * mix(np.ones((n, 3)), C(.76, .77, .93), np.clip(k1 * .95, 0, 1)); col = col * mix(np.ones((n, 3)), C(.82, .83, .95), np.clip(k2 * .8, 0, 1))
    top = ss(-.75, .45, Nn[:, 2]) * ss(-.3, 1.0, Z); col = col * mix(np.tile(C(.86, .87, .97), (n, 1)), C(1, 1, 1), np.where(lit, top, 1))
    img = np.ones((RES, RES, 3), np.float32) * WHITE; img[cov] = np.clip(col, 0, 1); img = dilate(img, cov, 10); px = np.ones((RES, RES, 4), np.float32); px[..., :3] = img
    im = bpy.data.images["T_Kit_Game_Albedo"]; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); r = bpy.data.images.new("rec", RES, RES, alpha=False); r.pixels.foreach_set(px.ravel()); r.filepath_raw = os.path.join(OUTDIR, "T_Kit_Game_Albedo.png"); r.file_format = "PNG"; r.save(); bpy.data.images.remove(r); say("painted")
