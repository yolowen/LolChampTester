"""body.py - Kit model 2, "same Kit, better made": new GAME_Kit (body skin, feathers, legs, tail + tuft) and its hand-painted albedo.
Run on an untouched copy of kit_champion_lowpoly.blend and save it:
  blender -b kit_model2_body.blend --python scripts/model2/body.py            (build + paint + save, about 1 minute)
  options after "--": geo (geometry only, flat paint, no bake) | nosave | out=<file>.blend
Kept from the old mesh: head (1), eyes (2), beak (4), antenna stems (5), pads (6), paws (8), talons (9). Everything else is new:
  skin   = one lofted torso + abdomen (6 stepped segments with a scalloped rear edge) + tail, and four lofted legs
  feather= curved sheet (3 across, 6 rows, 18 triangles) that walks along the skin; tiers in TORSO_TIERS / LEG_TIERS / HEAD_TIERS / TUFT
Everything is built on the x < 0 half and mirrored (weights _L <-> _R); both halves share their texture space.
Face attributes: part (as before), lock (feather number, 0 = skin). Paint attributes live only while the script runs."""
import bpy, bmesh, math, os, sys, time, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = r"C:\Champ Tester"; OUTDIR = os.path.join(ROOT, "review", "model2", "body"); RES = 2048
T0 = time.time()
def say(*a): print(f"[{time.time() - T0:5.1f}s]", *a, flush=True)
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def nrm(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def rad(d): return np.radians(d)

# ------------------------------------------------------------------ body shape: stations along the back, head -> tail tip
# (top y, top z, bottom y, bottom z, half width, egg: + = wider above the middle)
ST = np.array([(-0.95, 2.00, -1.06, 1.66, .16, 0), (-0.80, 1.92, -1.02, 1.54, .20, 0), (-0.67, 1.81, -1.01, 1.38, .255, 0), (-0.53, 1.72, -0.97, 1.19, .33, .05),
    (-0.40, 1.66, -0.90, 1.00, .42, .10), (-0.27, 1.63, -0.79, 0.83, .535, .10), (-0.13, 1.61, -0.64, 0.70, .635, .12), (0.02, 1.58, -0.45, 0.63, .675, .13),
    (0.15, 1.53, -0.24, 0.62, .655, .13), (0.28, 1.45, -0.02, 0.65, .585, .11), (0.40, 1.36, 0.18, 0.70, .46, .08), (0.51, 1.29, 0.38, 0.74, .385, .03),
    (0.63, 1.285, 0.57, 0.69, .375, 0), (0.79, 1.31, 0.75, 0.60, .40, 0), (0.96, 1.31, 0.93, 0.565, .415, 0), (1.13, 1.275, 1.11, 0.575, .385, 0)])
CL = [(1.30, .905, .295, .33), (1.45, .915, .275, .30), (1.60, .93, .256, .272), (1.75, .955, .238, .247), (1.90, .985, .222, .225), (2.05, 1.01, .206, .208), (2.20, 1.032, .192, .192),
      (2.40, 1.055, .176, .176), (2.60, 1.095, .162, .162), (2.80, 1.165, .148, .148), (3.00, 1.252, .132, .132), (3.18, 1.337, .108, .108), (3.32, 1.405, .06, .06), (3.36, 1.425, .01, .01)]
_c = np.array(CL); _g = np.gradient(_c[:, 1], _c[:, 0]); _t = nrm(np.stack([np.ones(len(_c)), _g], 1)); _n = np.stack([-_t[:, 1], _t[:, 0]], 1)
ST = np.vstack([ST, np.c_[_c[:, 0:2] + _n * _c[:, 2:3], _c[:, 0:2] - _n * _c[:, 2:3], _c[:, 3], np.zeros(len(_c))]])
def stat(u):
    u = np.clip(np.asarray(u, float), 0, len(ST) - 1); i = np.minimum(np.floor(u).astype(int), len(ST) - 2); f = (u - i)[..., None]
    p = lambda k: ST[np.clip(i + k, 0, len(ST) - 1)]
    a, b, c, d = p(-1), p(0), p(1), p(2)
    return 0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
def S(u, a, scale=1.0):
    """Skin point at station u (0 head .. 29 tail tip) and angle a (0 = back, pi = belly) on the x < 0 half."""
    s = stat(u); a = np.asarray(a, float); C = (s[..., 0:2] + s[..., 2:4]) / 2; h = (s[..., 0:2] - s[..., 2:4]) / 2; ca, sa = np.cos(a), np.sin(a)
    return np.stack([-s[..., 4] * scale * sa * (1 + s[..., 5] * ca), C[..., 0] + h[..., 0] * ca * scale, C[..., 1] + h[..., 1] * ca * scale], -1)
_uy = np.linspace(0, len(ST) - 1, 1200); _yy = stat(_uy); _yy = np.maximum.accumulate((_yy[:, 0] + _yy[:, 2]) / 2)
def uy(y): return np.interp(y, _yy, _uy)
SEG = [0.84, 1.10, 1.35, 1.59, 1.82, 2.04]                      # rear edges of the abdomen segments (y of the ring centre)
# legs: (z, x, y, half width x, half depth y)
LEGF = np.array([(1.00, .36, -.36, .17, .24), (.88, .40, -.39, .185, .245), (.76, .435, -.41, .185, .232), (.64, .467, -.42, .168, .20), (.52, .474, -.41, .148, .168), (.41, .477, -.405, .125, .142), (.31, .481, -.435, .108, .12),
                 (.215, .487, -.485, .098, .107), (.14, .493, -.53, .103, .115), (.06, .497, -.565, .118, .13)])
LEGH = np.array([(1.00, .20, .95, .19, .30), (.88, .255, .945, .19, .295), (.76, .31, .93, .175, .26), (.64, .36, .90, .15, .21), (.52, .40, .862, .124, .162), (.41, .43, .842, .101, .124), (.31, .45, .85, .086, .102),
                 (.21, .468, .882, .077, .089), (.13, .482, .895, .083, .093), (.05, .495, .875, .098, .115)])
def Lg(T, v, p):
    v = np.clip(np.asarray(v, float), 0, len(T) - 1); r = np.stack([np.interp(v, np.arange(len(T)), T[:, k]) for k in range(5)], -1)
    return np.stack([-(r[..., 1] + r[..., 3] * np.cos(p)), r[..., 2] + r[..., 4] * np.sin(p), r[..., 0] + 0 * np.cos(p)], -1)      # p: 0 outside, 90 back, 180 inside, -90 front
def vz(T, z): return np.interp(-z, -T[:, 0], np.arange(len(T)))

# ------------------------------------------------------------------ surfaces to walk on
class Surf:
    def __init__(s, V, F):
        s.V = np.asarray(V, float); T = []
        for f in F:
            for k in range(1, len(f) - 1): T.append((f[0], f[k], f[k + 1]))
        s.T = np.array(T); s.bvh = BVHTree.FromPolygons(s.V.tolist(), s.T.tolist())
        fn = np.cross(s.V[s.T[:, 1]] - s.V[s.T[:, 0]], s.V[s.T[:, 2]] - s.V[s.T[:, 0]]); N = np.zeros_like(s.V)
        for k in range(3): np.add.at(N, s.T[:, k], fn)
        s.N = nrm(N)
    def bary(s, p):
        h, _, i, d = s.bvh.find_nearest(Vector(p)); t = s.T[i]; a, b, c = s.V[t]; h = np.array(h)
        v0, v1, v2 = b - a, c - a, h - a; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; dn = d00 * d11 - d01 * d01 + 1e-15
        v = np.clip((d11 * d20 - d01 * d21) / dn, 0, 1); w = np.clip((d00 * d21 - d01 * d20) / dn, 0, 1 - v); return h, t, np.array([1 - v - w, v, w])
    def near(s, p): h, t, b = s.bary(p); return h, nrm(b @ s.N[t])
    def attr(s, p, A): h, t, b = s.bary(p); return b @ A[t]

class Mesh:
    """Vertex / face lists with everything the paint needs. One 'island' = one rectangle (or one old UV island) in the texture."""
    def __init__(s): s.V, s.N, s.W, s.F, s.part, s.lock, s.isl, s.uv, s.st, s.kind, s.old = [], [], [], [], [], [], [], [], [], [], []; s.rect = []; s.meta = {}
    def add(s, V, N, W, F, part, lock, isl, uvs, st, kind):
        b = len(s.V); s.V += [tuple(v) for v in V]; s.N += [tuple(v) for v in N]; s.W += list(W); s.st += [tuple(x) for x in st]
        for f, uv in zip(F, uvs): s.F.append([b + i for i in f]); s.part.append(part); s.lock.append(lock); s.isl.append(isl); s.uv.append(uv); s.kind.append(kind)
        return b

KIND = dict(old=0, torso=1, leg=2, feather=3, tuft=4)
PROF = [(0, .50), (.22, .86), (.46, 1.0), (.69, .86), (.87, .50), (1, 0)]
PROF_BIG = [(0, .50), (.18, .82), (.37, 1.0), (.57, .95), (.75, .74), (.89, .43), (1, 0)]
PROF_LOCK = [(0, .45), (.20, .82), (.42, 1.0), (.66, .82), (.86, .46), (1, 0)]
PROF_LONG = [(0, .42), (.22, .80), (.45, 1.0), (.70, .84), (.89, .46), (1, 0)]

PROF_SOFT = [(0, .50), (.22, .85), (.48, 1.0), (.74, .88), (.92, .52), (1, 0)]
PROF_COV = [(0, .55), (.16, .80), (.38, .98), (.60, .97), (.78, .77), (.91, .43), (1, 0)]
PROF_ROUND = [(0, .45), (.15, .74), (.35, .95), (.57, 1.0), (.75, .94), (.885, .75), (.965, .43), (1, 0)]

def feather_path(sf, root, flow, L, stiff=.45, bend=0.0, n=15):
    p, N = sf.near(root); d = np.asarray(flow, float); d = nrm(d - N * (d @ N)); P, NN, D = [p.copy()], [N], [d]
    for _ in range(n):
        dt = nrm(d - N * (d @ N)); d = nrm(dt * (1 - stiff) + d * stiff); d = nrm(d + np.cross(N, d) * bend / n); p = p + d * L / n; h, N = sf.near(p); N = nrm(N * .4 + NN[-1] * .6)
        c = (p - h) @ N; p = h + N * max(c * (.85 if stiff < .8 else 1), 0) if c < .12 else p; P.append(p.copy()); NN.append(N); D.append(d)
    return np.array(P), np.array(NN), np.array(D)
def feather_sheet(P, NN, D, L, W, lift=(.008, .05, .0), camber=.10, prof=PROF, sf=None, nmix=.55, sym=False, rng=None):
    """Sheet from a centre path. Returns V, N, F, st. lift: (root, slope, curl)."""
    hug = .75 if lift[0] < .03 or W < .3 else .95; k = len(P) - 1; V, N, st = [], [], []; wob = np.ones((len(prof), 2)) if sym or rng is None else 1 + rng.uniform(-.06, .05, (len(prof), 2))
    at = lambda A, s: A[int(s * k)] * (1 - (s * k) % 1) + A[min(int(s * k) + 1, k)] * ((s * k) % 1)
    for ri, (s, w0) in enumerate(prof):
        w = w0
        c, n, d = at(P, s), nrm(at(NN, s)), nrm(at(D, s)); b = nrm(np.cross(n, d)); off = (-.022 if s == 0 else lift[0] if s > .3 else -.004) + lift[1] * s ** 1.4 + lift[2] * s ** 3; c = c + n * off; hw = W / 2 * w
        if s == 1: V.append(c); N.append(n); st.append((1, 0, 0)); break
        for t in (-1, 0, 1):
            hw = W / 2 * w0 * (wob[ri, 0 if t < 0 else 1]); q = c + b * t * hw + n * camber * W * (.55 * (1 - abs(t)) * w)
            if t and sf is not None:                                   # the edges follow the roundness of the body
                h, hn = sf.near(q); g = (q - h) @ n; drop = np.clip(g - off * hug - .004, 0, hw * .75) * (1 - .35 * s); q = q - n * drop
            V.append(q); N.append(nrm(n + b * t * .38)); st.append((s, t, hw))
    if len(lift) == 4: V = [sf.cloak(*sf.polar(v), lift[3] + (.006 if t == 0 and s < 1 else 0)) for v, (s, t, _) in zip(V, st)]      # shoulder coverts: all on one common cloak, each a fixed step higher than the next, so neighbours can not cut through each other
    V = np.array(V); F = []
    for r in range(len(prof) - 2):
        a = r * 3; F += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    a = (len(prof) - 2) * 3; F += [(a, a + 1, a + 3), (a + 1, a + 2, a + 3)]
    fn = np.cross(V[1] - V[0], V[3] - V[0])
    if fn @ NN[0] < 0: F = [f[::-1] for f in F]
    G = np.zeros_like(V)
    for f in F:
        q = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); G[list(f)] += q
    N = nrm(nrm(G) * (1 - nmix) + np.array(N) * nmix)
    if sym:
        for i, (s, t, _) in enumerate(st):
            if t == 0: V[i][0] = 0; N[i][0] = 0
    return V, nrm(N), F, st

# ------------------------------------------------------------------ feather tiers
# station u, angles (deg from the back), length, width, lift, curl, droop (extra pull down), tip colour strength, hue shift
# front half: ruff in clumps of three locks (their tips run together, lengths uneven), a few very large wing-covert feathers, small soft body feathers
RUFF = [   # name, station u, clump angles, half spread of a clump (deg), length, width, lift, droop, tip strength
    ("ruff1", 0.30, (14, 50, 88, 126, 164), 11.0, .60, .19, .065, .35, .10), ("ruff2", 1.9, (32, 70, 108, 146), 11.5, .78, .22, .075, .45, .12), ("ruff3", 3.3, (16, 52, 89, 126, 163), 10.0, .82, .25, .075, .45, .95)]
MANTLE = [   # shoulder coverts in two staggered rows: angle from the back (deg), root y, length, width, fan (deg turned outward), height step, tip strength, hue (.28 teal .5 blue .72 violet)
    (18, -.36, .41, .26, 22, .118, .80, .59), (42, -.40, .47, .30, 24, .104, .85, .58), (68, -.41, .45, .31, 18, .090, .85, .54), (95, -.44, .47, .31, 9, .076, .85, .42),
    (13, -.02, .37, .25, 24, .046, .80, .60), (32, -.07, .47, .29, 27, .035, .85, .59), (55, -.04, .45, .30, 22, .024, .85, .57), (80, -.10, .47, .31, 13, .012, .85, .52), (106, -.15, .45, .31, 3, .000, .85, .40)]
SMALL = [   # name, station u, angles, length, width, lift, tip strength, hue
    ("chest", 4.6, (120, 138, 156, 173), .36, .25, .022, .10, .30), ("chest", 6.0, (112, 131, 150, 169), .34, .25, .020, .06, .45), ("flank", 7.4, (130, 150), .36, .27, .020, .06, .5), ("flank", 8.9, (122, 142), .34, .27, .020, .08, .6), ("skirt", 10.2, (16, 44, 72, 98), .38, .30, .032, .35, .72)]
SPINE = [(1.6, .52, .28), (3.4, .56, .30), (5.2, .58, .31), (7.0, .54, .30), (8.7, .48, .28), (10.2, .40, .24)]
LEG_TIERS = [   # leg, height z, angles (0 outside, 90 back, 180 inside, -90 front), length, width, lift, tip
    ("F", .84, (-72, -36, -2, 32, 66, 100), .38, .21, .050, .40), ("F", .61, (-125, -80, -40, -4, 32, 66, 98, 130, 170), .28, .165, .045, .30),
    ("H", .77, (-50, -16, 18, 52, 86), .33, .19, .035, .18), ("H", .56, (-112, -66, -26, 12, 50, 88, 124, 164), .23, .145, .035, .16)]
HEAD_TIERS = [  # y behind the disc centre (head frame), angles round the head (0 = top), length, width, lift, tip
    ("rim", -.045, (0, 23, 46, 69, 92, 116, 140), .32, .175, .026, .9), ("crown", .10, (12, 36, 60, 84, 109, 134), .34, .20, .034, .85), ("back", .15, (0, 25, 50, 75, 100, 126), .56, .25, .055, .9)]
TAIL_TIERS = [(2.00, (0, 42, 84, 126, 168), .46, .21), (2.27, (21, 63, 105, 147), .46, .20), (2.53, (0, 42, 84, 126, 168), .46, .19), (2.77, (21, 63, 105, 147), .44, .18)]
TUFT = [(2.82, (18, 58, 98, 142), .52, .19, 17), (2.95, (0, 38, 78, 118, 160), .66, .20, 21), (3.05, (18, 56, 96, 138, 180), .80, .20, 19), (3.14, (0, 45, 92, 140), .92, .20, 14), (3.21, (24, 80, 140), 1.04, .19, 7)]

# ------------------------------------------------------------------ old mesh
HC = np.array([0, -1.12, 1.88]); _y = rad(10); HR = np.array([[math.cos(_y), -math.sin(_y), 0], [math.sin(_y), math.cos(_y), 0], [0, 0, 1.0]])   # head frame: rows = right, back, up
def toH(P): return (np.asarray(P) - HC) @ HR.T
def fromH(P): return np.asarray(P) @ HR + HC
def swap(n): return n[:-2] + "_R" if n.endswith("_L") else n[:-2] + "_L" if n.endswith("_R") else (n.replace("_FL", "_#").replace("_FR", "_FL").replace("_#", "_FR") if "_F" in n else n.replace("_HL", "_#").replace("_HR", "_HL").replace("_#", "_HR"))

def read_old(o):
    me = o.data; nv = len(me.vertices); g = {}
    V = np.empty(nv * 3); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); N = np.empty(nv * 3); me.vertex_normals.foreach_get("vector", N); N = N.reshape(-1, 3)
    names = [x.name for x in o.vertex_groups]; W = np.zeros((nv, len(names)))
    for v in me.vertices:
        for e in v.groups: W[v.index, e.group] = e.weight
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    part = np.empty(len(me.polygons), int); me.attributes["part"].data.foreach_get("value", part); lock = np.empty(len(me.polygons), int); me.attributes["lock"].data.foreach_get("value", lock)
    uv = np.empty(len(me.loops) * 2); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    F = [tuple(p.vertices) for p in me.polygons]; L = [list(p.loop_indices) for p in me.polygons]
    im = bpy.data.images["T_Kit_Game_Albedo"]; w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px)
    return dict(V=V, N=N, W=W, names=names, part=part, lock=lock, uv=uv, F=F, L=L, px=px.reshape(h, w, 4)[..., :3])

def tail_weights(P, names):
    """Smooth hand-over from tail bone to tail bone along the tail; returns (weights, how much they count)."""
    y = P[:, 1]; W = np.zeros((len(P), len(names))); J = [(1.57, .22), (2.10, .20), (2.52, .18), (2.80, .17), (3.08, .14)]; c = [ss(j - d, j + d, y) for j, d in J] + [np.zeros(len(y))]
    W[:, names.index("hips")] = 1 - c[0]
    for i in range(5): W[:, names.index(f"tail_{i}")] = c[i] - c[i + 1]
    return W, ss(1.55, 1.95, y)[:, None]

# ------------------------------------------------------------------ build the x < 0 half as chunks
def build_half(old):
    names = old["names"]; CH = []; keep = (old["part"] == 0) & (old["lock"] == 0); sk = Surf(old["V"], [old["F"][i] for i in np.flatnonzero(keep)])
    def chunk(**k): k.setdefault("mirror", True); k.setdefault("frame", None); k["V"] = np.asarray(k["V"], float); k["N"] = np.asarray(k["N"], float); CH.append(k); return k
    # --- torso + abdomen + tail ---
    A = np.linspace(0, math.pi, 13); R = [(u, 1, 0) for u in (0, 1.0, 2, 3, 4, 5, 6, 7, 8, 9, 10)] + [(uy(.56), 1, 0)]; e0 = .56; cut1 = len(R) - 1
    for j, e in enumerate(SEG):
        b = (e0 - .035) if j else .60; 
        if j: R.append((uy(b), .945, 0))
        R += [(uy(b + (e - b) * .55), 1.015, 0), (uy(e), 1.06, 1)]; e0 = e
    R.append((uy(e0 - .035), .94, 0)); cut2 = len(R) - 1; R += [(uy(y), 1, 0) for y in (2.24, 2.46, 2.70, 2.92, 3.12, 3.27)] + [(len(ST) - 1, 1, 0)]
    V, N, st = [], [], []
    for u, sc, lip in R:
        for j, a in enumerate(A):
            du = (.030 if j % 2 == 0 else -.012) / max(np.gradient(_yy, _uy)[min(int(u / (len(ST) - 1) * 1199), 1199)], .01) if lip else 0
            p = S(u + du, a, sc * (1.012 if lip and j % 2 == 0 else 1)); d1 = S(u + .05, a) - S(max(u - .05, 0), a); d2 = S(u, a + .02) - S(u, a - .02); n = nrm(np.cross(d1, d2)); c = S(u, 0) * .5 + S(u, math.pi) * .5
            n = n if n @ (S(u, a) - c) > 0 else -n
            if u >= len(ST) - 1.01: n = np.array([0, .9, .42])
            if j in (0, 12): p[0] = 0; n[0] = 0
            V.append(p); N.append(nrm(n)); st.append((u, a, 0))
    V = np.array(V); F, uvs, isl = [], [], []; rl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V.reshape(len(R), 13, 3)[:, 3:10].mean(1), axis=0), axis=1) + 1e-4)]
    parts = [(0, cut1, .42), (cut1, cut2, 1.0), (cut2, len(R) - 1, .5)]; rects = []
    girth = lambda r: np.linalg.norm(np.diff(V.reshape(len(R), 13, 3)[r], axis=0), axis=1).sum()
    for i0, i1, dn in parts: rects.append(((rl[i1] - rl[i0]) * dn, max(girth(r) for r in range(i0, i1 + 1)) * dn))
    for r in range(len(R) - 1):
        k = next(i for i, (a, b, _) in enumerate(parts) if a <= r < b); i0, i1, _ = parts[k]
        for j in range(12):
            q = (r * 13 + j, r * 13 + j + 1, (r + 1) * 13 + j + 1, (r + 1) * 13 + j); F.append(q)
            x0, x1 = (rl[r] - rl[i0]) / (rl[i1] - rl[i0]), (rl[r + 1] - rl[i0]) / (rl[i1] - rl[i0]); uvs.append([(x0, j / 12), (x0, (j + 1) / 12), (x1, (j + 1) / 12), (x1, j / 12)]); isl.append(k)
    f = F[60]; 
    if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ N[f[0]] < 0: F = [q[::-1] for q in F]; uvs = [q[::-1] for q in uvs]
    W = np.array([sk.attr(p, old["W"]) for p in V]); tw, k = tail_weights(V, names); W = W * (1 - k) + tw * k
    g = W.reshape(len(R), 13, -1)
    for _ in range(3):                                              # soft weights: no kinks between neighbouring rings
        q = np.concatenate([g[:, 1:2], g, g[:, -2:-1]], 1); g = .5 * g + .25 * (q[:, :-2] + q[:, 2:]); q = np.concatenate([g[:1], g, g[-1:]], 0); g = .5 * g + .25 * (q[:-2] + q[2:])
    W = g.reshape(len(V), -1); torso = chunk(V=V, N=N, W=W, F=F, uvs=uvs, isl=isl, rects=rects, st=st, kind=KIND["torso"], part=0, weld=True, name="torso")
    # --- legs ---
    legs = {}
    for nm, T in (("F", LEGF), ("H", LEGH)):
        m = 12; ph = np.linspace(0, 2 * math.pi, m + 1); V, N, st = [], [], []
        for r in range(len(T)):
            for p in ph[:m]:
                q = Lg(T, r, p); d1 = Lg(T, r, p + .02) - Lg(T, r, p - .02); d2 = Lg(T, r + .3, p) - Lg(T, r - .3, p); n = nrm(np.cross(d1, d2)); c = np.array([-T[r, 1], T[r, 2], T[r, 0]]); V.append(q); N.append(n if n @ (q - c) > 0 else -n); st.append((r, p, 0))
        V = np.array(V); N = np.array(N); rl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T[:, [1, 2, 0]], axis=0), axis=1))]; rl /= rl[-1]; F, uvs = [], []
        for r in range(len(T) - 1):
            for j in range(m):
                F.append((r * m + j, r * m + (j + 1) % m, (r + 1) * m + (j + 1) % m, (r + 1) * m + j)); uvs.append([(rl[r], j / m), (rl[r], (j + 1) / m), (rl[r + 1], (j + 1) / m), (rl[r + 1], j / m)])
        f = F[50]
        if np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) @ N[f[0]] < 0: F = [q[::-1] for q in F]; uvs = [q[::-1] for q in uvs]
        W = np.array([sk.attr(p, old["W"]) for p in V]); lb = [names.index(x) for x in ("leg_%sL" % nm, "leg_%sL_knee" % nm, "leg_%sL_paw" % nm)]
        g = W.reshape(len(T), m, -1)
        for _ in range(3): g = .5 * g + .25 * (np.roll(g, 1, 1) + np.roll(g, -1, 1)); q = np.concatenate([g[:1], g, g[-1:]], 0); g = .5 * g + .25 * (q[:-2] + q[2:])
        W = g.reshape(len(V), -1); legs[nm] = chunk(V=V, N=N, W=W, F=F, uvs=uvs, isl=[0] * len(F), rects=[(1.0, 2 * math.pi * T[3:, 3:5].mean() * 1.1)], st=st, kind=KIND["leg"], part=0, name="leg" + nm)
    # --- smooth supports the feathers walk on ---
    uu = np.linspace(0, len(ST) - 1, 90); gv = [S(u, a) for u in uu for a in np.linspace(0, math.pi, 19)]; gf = [(r * 19 + j, r * 19 + j + 1, (r + 1) * 19 + j + 1, (r + 1) * 19 + j) for r in range(89) for j in range(18)]
    def both(V, F, ref):                                            # half -> whole, outward normals
        V = np.asarray(V); f = F[len(F) // 2]; q = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]); o = V[list(f)].mean(0) - ref(V[list(f)].mean(0)); F = F if q @ o > 0 else [x[::-1] for x in F]
        return np.vstack([V, V * [-1, 1, 1]]), F + [tuple(i + len(V) for i in x[::-1]) for x in F]
    tv, tf = both(gv, gf, lambda p: np.array([0, p[1], 1.05])); lv, lf = both(legs["F"]["V"], legs["F"]["F"], lambda p: np.array([-.47, -.42, p[2]])); hv, hf = both(legs["H"]["V"], legs["H"]["F"], lambda p: np.array([-.4, .88, p[2]]))
    sT = Surf(np.vstack([tv, lv]), tf + [tuple(i + len(tv) for i in x) for x in lf]); sB = Surf(tv, tf); sL = {"F": Surf(lv, lf), "H": Surf(hv, hf)}
    # legs melt into the body: near the body their normals become the body's
    for nm in "FH":
        c = legs[nm]
        for i, p in enumerate(c["V"]): h, n = sB.near(p); w = ss(.10, .0, (p - h) @ n) * .85; c["N"][i] = nrm(c["N"][i] * (1 - w) + n * w)
    nW = np.vstack([torso["W"]] + [legs[k]["W"] for k in "FH"]); off = np.cumsum([0, len(torso["V"]), len(legs["F"]["V"])]); perm = [names.index(swap(n)) for n in names]
    nV = np.vstack([torso["V"], legs["F"]["V"], legs["H"]["V"]]); nF = [tuple(i + off[k] for i in f) for k, c in enumerate((torso, legs["F"], legs["H"])) for f in c["F"]]
    skin = Surf(nV, nF)
    def under(p): p = np.array(p); p[0] = min(p[0], 0); return skin.attr(p, nW)
    rng = np.random.default_rng(11); rng.uniform(size=604); rng2 = np.random.default_rng(5); meta = []; seeds = [32, 1000]      # 604 draws, 32 feathers: keeps the approved tail, legs, crown and tuft identical to round 1
    def feather(P, NN, D, L, W, lift, camber, prof, sf, mid, tip, tier, part=0, w=None, frame=None, nmix=.72, kind="feather", hue=0.0, mixw=(.15, .5), head=0.0, new=False):
        seeds[new] += 1; sd = seeds[new] - 1
        V, N, F, st = feather_sheet(P, NN, D, L, W, lift, camber, prof, sf, nmix, mid, rng2 if new else rng)
        if w is None:
            r = under(P[0]); 
            if mid: r = (r + r[perm]) / 2
            if tier == "mantle": r = 0; keepb = np.isin(names, ("chest", "spine", "hips")); rest = names.index("chest")
            w = np.array([r * (1 - mixw[0] - mixw[1] * s) + (lambda q: (q + q[perm]) / 2 if mid else q)(under(v)) * (mixw[0] + mixw[1] * s) for v, (s, t, _) in zip(V, st)])
            if tier == "mantle":            # coverts ride on the trunk only: neck and leg share goes to the chest, so nothing stands up when he bends
                w = np.array([under(v) for v in V]); w[:, rest] += w[:, ~keepb].sum(1); w[:, ~keepb] = 0
        else: w = np.tile(w, (len(V), 1))
        if head: w = w * (1 - head) + head * np.eye(len(names))[names.index("head")]
        meta.append(dict(L=L, W=W, tip=tip, tier=tier, hue=hue, seed=sd, new=new, c=P.mean(0) if frame is None else fromH(P.mean(0)))); 
        uvs = [[(.5 + st[i][1] * st[i][2] / (W * 1.12), st[i][0]) for i in f] for f in F]         # the outline keeps its real shape in the texture
        chunk(V=V, N=N, W=w, F=F, uvs=uvs, isl=[0] * len(F), rects=[(W * 1.12, L)], st=st, kind=KIND[kind], part=part, lock=len(meta), mirror=not mid, frame=frame, name=tier)
    J = lambda k=1.0: rng.uniform(-1, 1) * k
    # cloak: the skin seen from the body axis, but behind the shoulder it narrows only slowly, so the coverts stand off the waist like folded wings
    cz = 1.20; gy = np.linspace(-.9, .9, 73); ga = np.linspace(.05, 2.6, 60); gt = np.linspace(.1, 2.5, 60); us = np.linspace(1.5, 13, 140); Q = np.array([[S(u, a) for a in ga] for u in us]); rr = np.zeros((73, 60))
    for ia in range(60):
        th = gt[ia]; row = []
        for iu in range(140): q = Q[iu]; tq = np.arctan2(-q[:, 0], q[:, 2] - cz); o_ = np.argsort(tq); row.append((np.interp(th, tq[o_], q[o_, 1]), np.interp(th, tq[o_], np.hypot(q[o_, 0], q[o_, 2] - cz))))
        row = np.array(row); o_ = np.argsort(row[:, 0]); rr[:, ia] = np.interp(gy, row[o_, 0], row[o_, 1])
    for iy in range(1, 73): rr[iy] = np.maximum(rr[iy], rr[iy - 1] - (gy[1] - gy[0]) * .16)
    def polar(v): return np.arctan2(-v[0], v[2] - cz), v[1]
    def cloak(th, y, step):
        th = np.clip(th, .04, 2.5); fy = np.clip((y + .9) / 1.8 * 72, 0, 71.999); i0 = int(fy); r_ = np.interp(th, gt, rr[i0] * (1 - fy + i0) + rr[i0 + 1] * (fy - i0))
        r_ = r_ - .10 * (1 - np.clip((y + .50) / .32, 0, 1)) + .012 + step * np.interp(th, (.10, .60), (.45, 1)) + .155 * math.exp(-((y - .06) / .36) ** 2) * np.interp(th, (.30, .95), (0, 1))      # the last term is the heavy shoulder; it fades before the tips, so they lie flat
        return np.array([-math.sin(th) * r_, y, cz + math.cos(th) * r_])
    sT.polar = polar
    sT.cloak = cloak
    J2 = lambda k=1.0: rng2.uniform(-1, 1) * k
    for nm, u, cl, sp, L, W, lift, dr, tip in RUFF:
        for ci, ac in enumerate(cl):
            ac = ac + J2(2.0); Lc = L * (1 + J2(.10)) * (.92 if ac > 140 else 1) * ((.66 if ac < 40 else .72 if ac < 70 else .86 if ac < 100 else 1) if nm == "ruff3" else 1)
            for k, (o_, l_, w_) in enumerate(((-1, .80 + J2(.09), .95), (1, .70 + J2(.09), .90), (0, 1.0, 1.08))):          # two side locks, then the long one on top
                a = np.clip(ac + o_ * sp, 3, 177); a_ = rad(a); u_ = max(u + J2(.10) - (.25 if nm == "ruff1" and a > 110 else 0), 0); r = S(u_, a_); L_ = Lc * l_; ue = u_
                while ue < 14 and np.linalg.norm(S(ue, a_) - r) < L_: ue += .05
                fl = nrm(S(ue, rad(ac + .30 * o_ * sp)) - r) + np.array([-.06 * math.sin(a_), 0, -dr * math.sin(a_) * (a < 130)])
                P, NN, D = feather_path(sT, r, fl, L_, bend=J2(.10)); feather(P, NN, D, L_, W * w_, ((.024 if o_ == 0 else .008) + (.030 if nm == "ruff1" and a < 75 else 0), lift * (1 + J2(.15)), .03), .07, PROF_SOFT, sT, False, tip * (1 + J2(.12)) * (.55 if a > 115 else .9), nm, head=.45 if nm == "ruff1" else 0, hue={"ruff1": .03, "ruff2": .14, "ruff3": .26}[nm] + (.20 if nm == "ruff3" else .06) * (1 - a / 90) + J2(.04), new=True, nmix=.80)
    keep2, seed2 = rng2, seeds[1]; rng2 = np.random.default_rng(9); seeds[1] = 3000      # own random numbers: the ruff and the small feathers stay as approved
    for a, y0, L, W, fan, step, tip, hue in MANTLE:
        th, y = rad(a), y0; P, NN, D = [], [], []; n_ = 15; fan_ = rad(fan + J2(3))
        for k in range(n_):
            c0 = cloak(th, y, step); e1, e2 = cloak(th + .02, y, step) - c0, cloak(th, y + .02, step) - c0; e1, e2 = nrm(e1), nrm(e2); n = nrm(np.cross(e1, e2)); n = n if n @ (c0 - np.array([0, y, cz])) > 0 else -n
            P.append(c0); NN.append(n); D.append(nrm(math.cos(fan_) * e2 + math.sin(fan_) * e1)); q = c0 + D[-1] * L / (n_ - 1); th, y = polar(q)
        feather(np.array(P), np.array(NN), np.array(D), L, W, (.0, .0, .0, step), .0, PROF_COV, sT, False, tip, "mantle", hue=hue, new=True, nmix=.62)
    rng2 = keep2; rng2.uniform(size=85); seeds[1] = seed2 + 5
    for nm, u, angs, L, W, lift, tip, hue in SMALL:
        for ai, a in enumerate(angs):
            a_ = rad(a + J2(2)); u_ = u + J2(.15); r = S(u_, a_); L_ = L * (1 + J2(.12)); P, NN, D = feather_path(sT, r, S(u_ + .15, a_) - r, L_, bend=J2(.15)); feather(P, NN, D, L_, W, (.004 + .008 * (ai % 2), lift, .0), .05, PROF_SOFT, sT, False, tip, nm, hue=hue, new=True, nmix=.90)
    for u, L, W in SPINE:
        r = S(u, 0); P, NN, D = feather_path(sB, r, S(u + .15, 0) - r, L); P[:, 0] = NN[:, 0] = D[:, 0] = 0; feather(P, NN, D, L, W, (.035, .085, .04), .16, PROF_BIG, sB, True, .9, "spine")
    for nm, z, angs, L, W, lift, tip in LEG_TIERS:
        T = LEGF if nm == "F" else LEGH
        for a in angs:
            p = rad(a + J(4)); v = vz(T, z + J(.012)); r = Lg(T, v, p); fl = Lg(T, v + .2, p) - r; long = 1 + (.22 if nm == "F" else .15) * max(math.sin(p), 0); L_ = L * long * (1 + J(.06))
            P, NN, D = feather_path(sL[nm], r, fl, L_, stiff=.6 if math.sin(p) > .5 else .35, bend=J(.1)); feather(P, NN, D, L_, W, (.006, lift, .015 + .03 * max(math.sin(p), 0)), .08, PROF, sL[nm], False, tip, "leg" + nm)
    rng.uniform(size=36); seeds[0] += 3          # round 1 had wing-root tufts here; the new wings bring their own. Skipping their numbers keeps the tail as approved
    for y, angs, L, W in TAIL_TIERS:
        for a in angs:
            mid = a in (0, 180); u = uy(y); a_ = rad(a); r = S(u, a_); P, NN, D = feather_path(sB, r, S(min(u + .2, 28.8), a_) - r, L, stiff=.7); 
            if mid: P[:, 0] = NN[:, 0] = D[:, 0] = 0
            feather(P, NN, D, L, W, (.006, .075 + J(.02), .02), .12, PROF_LONG, sB, mid, .22 + .60 * ((y - 2) / .8) ** 1.5, "tail")
    t4 = np.eye(len(names))[names.index("tail_4")]; t34 = .3 * np.eye(len(names))[names.index("tail_3")] + .7 * t4
    for k, (y, angs, L, W, spread) in enumerate(TUFT):
        cz = np.interp(y, _c[:, 0], _c[:, 1]); ax = nrm(np.array([0, .90, .40])); up = np.array([0, -ax[2], ax[1]]); r0 = np.interp(y, _c[:, 0], _c[:, 2]) * .8
        for a in angs:
            mid = a in (0, 180); ph = rad(a); rd = up * math.cos(ph) + np.array([-1, 0, 0]) * math.sin(ph); p = np.array([0, y, cz]) + rd * r0; P, NN, D = [p], [], []; n = 15; L_ = L * (1 + (0 if mid else J(.10))) * (1.05 if a < 60 else .92 if a > 140 else 1); tw = 0 if mid else J(.35)
            for i in range(n + 1):
                th = rad(spread) * (.55 + 1.5 * math.sin(math.pi * min(i / n * 1.35, 1.25))); d = nrm(ax * math.cos(th) + rd * math.sin(th) + np.array([0, 0, .30 * (i / n) ** 1.5]) + np.cross(ax, rd) * tw * .5 * (i / n)); D.append(d); NN.append(nrm(rd - d * (rd @ d)))
                if i < n: P.append(P[-1] + d * L_ / n)
            P, NN, D = map(np.array, (P, NN, D)); feather(P, NN, D, L_, W, (0, .0, 0), .16, PROF_LOCK, None, mid, 1.0, f"tuft{k}", part=7, w=t34 if k == 0 else t4, kind="tuft", nmix=.85)
    # --- head feathers, in the head's own symmetric frame ---
    hd = np.flatnonzero(old["part"] == 1); sH = Surf(toH(old["V"]), [old["F"][i] for i in hd]); wh = np.eye(len(names))[names.index("head")]
    for nm, y, angs, L, W, lift, tip in HEAD_TIERS:
        for a in angs:
            mid = a == 0; a_ = rad(a + (0 if mid else J(2.5))); h = sH.bvh.ray_cast(Vector((-math.sin(a_) * 2, y, math.cos(a_) * 2)), Vector((math.sin(a_), 0, -math.cos(a_))))[0]; r = np.array(h)
            fl = np.array([0, 1.0, -(1.25 if nm == "back" else .55) * math.sin(a_)]); L_ = L * (1 + (0 if mid else J(.06))); P, NN, D = feather_path(sH, r, fl, L_, stiff=(.45 if a < 90 else .85) if nm == "back" else .35, bend=0 if mid else J(.1))
            if mid: P[:, 0] = NN[:, 0] = D[:, 0] = 0
            feather(P, NN, D, L_, W, (.006, lift, .01), .10, PROF, sH, mid, tip, "head_" + nm, w=wh, frame="head")
    return CH, meta, names, perm

def uv_islands(F, L, uv, sel):
    par = {i: i for i in sel}
    def fd(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    seen = {}
    for i in sel:
        for v, l in zip(F[i], L[i]):
            k = (v, round(uv[l][0], 5), round(uv[l][1], 5)); 
            if k in seen: par[fd(i)] = fd(seen[k])
            else: seen[k] = i
    return {i: fd(i) for i in sel}

def assemble(old, CH, perm):
    """Everything into one list of vertices and faces; mirrored halves point at the same texture rectangle."""
    M = dict(V=[], N=[], W=[], st=[], F=[], part=[], lock=[], isl=[], uv=[], ouv=[], kind=[], mir=[]); RECT = []; b = 0
    dens = {1: 1.25, 2: 2.0, 4: 1.1, 5: .7, 6: .6, 8: .75, 9: .7}; sel = np.flatnonzero(np.isin(old["part"], list(dens))); isl = uv_islands(old["F"], old["L"], old["uv"], sel); ids = {}; used = {}
    for r in set(isl.values()):
        fs = [i for i in sel if isl[i] == r]; q = np.vstack([old["uv"][old["L"][i]] for i in fs]); lo, hi = q.min(0), q.max(0); a2 = a3 = 0
        for i in fs:
            u = old["uv"][old["L"][i]]; p = old["V"][list(old["F"][i])]
            for k in range(1, len(u) - 1): a2 += .5 * abs((u[k][0] - u[0][0]) * (u[k + 1][1] - u[0][1]) - (u[k][1] - u[0][1]) * (u[k + 1][0] - u[0][0])); a3 += .5 * np.linalg.norm(np.cross(p[k] - p[0], p[k + 1] - p[0]))
        s = math.sqrt(a3 / max(a2, 1e-9)) * dens[int(old["part"][r])]; ids[r] = (len(RECT), lo, np.maximum(hi - lo, 1e-6)); RECT.append(tuple(np.maximum(hi - lo, 1e-6) * s))
    for i in sel:
        k, lo, sz = ids[isl[i]]; f = []
        for v in old["F"][i]:
            if v not in used: used[v] = len(M["V"]); M["V"].append(old["V"][v]); M["N"].append(old["N"][v]); M["W"].append(old["W"][v]); M["st"].append((0, 0, 0))
            f.append(used[v])
        q = old["uv"][old["L"][i]]; M["F"].append(tuple(f)); M["part"].append(int(old["part"][i])); M["lock"].append(0); M["isl"].append(k); M["uv"].append([tuple(x) for x in (q - lo) / sz]); M["ouv"].append([tuple(x) for x in q]); M["kind"].append(0); M["mir"].append(0)
    for c in CH:
        base = len(RECT); RECT += c["rects"]; n = len(c["V"])
        for side in ((0, 1) if c["mirror"] else (0,)):
            mv = np.array([-1, 1, 1.0]) if side else np.ones(3); V, N, W = c["V"] * mv, c["N"] * mv, c["W"][:, perm] if side else c["W"]
            if c["frame"] == "head": V = fromH(V); N = N @ HR
            idx = {}
            for j in range(n):
                if side and c.get("weld") and abs(c["V"][j][0]) < 1e-6: idx[j] = first[j]; continue
                idx[j] = len(M["V"]); M["V"].append(V[j]); M["N"].append(N[j]); M["W"].append(W[j]); M["st"].append(c["st"][j])
            if not side: first = idx
            for f, u, k in zip(c["F"], c["uvs"], c["isl"]):
                g = [idx[j] for j in f]; u = list(u)
                if side: g = g[::-1]; u = u[::-1]
                M["F"].append(tuple(g)); M["part"].append(c["part"]); M["lock"].append(c.get("lock", 0) + (1000 if side and c.get("lock") else 0)); M["isl"].append(base + k); M["uv"].append(u); M["ouv"].append([(0, 0)] * len(g)); M["kind"].append(c["kind"]); M["mir"].append(side)
    return M, RECT

def pack(RECT, res=RES, pad=4):
    """Shelf packing at the largest scale that fits. Returns per rectangle (x, y, w, h, turned) in pixels."""
    R = np.array(RECT)
    def tr(sc):
        wh = R * sc; turn = wh[:, 0] > wh[:, 1]; wh = np.where(turn[:, None], wh[:, ::-1], wh); wh = np.maximum(wh, 3)
        big = wh[:, 1] > 900; turn = turn ^ big; wh = np.where(big[:, None], wh[:, ::-1], wh); o = np.argsort(-wh[:, 1]); out = np.zeros((len(R), 5)); sh = []      # shelves: x, y, height ; small pieces drop into earlier shelves
        y = 0
        for i in o:
            w, h = wh[i] + 2 * pad
            for s in sh:
                if s[0] + w <= res and h <= s[2]: break
            else:
                if y + h > res or w > res: return None
                s = [0, y, h, []]; sh.append(s); y += h
            # stack inside a column when it fits twice
            for col in s[3]:
                if col[1] + h <= s[2] and w <= col[2]: out[i] = (col[0] + pad, s[1] + col[1] + pad, w - 2 * pad, h - 2 * pad, turn[i]); col[1] += h; break
            else: s[3].append([s[0], h, w]); out[i] = (s[0] + pad, s[1] + pad, w - 2 * pad, h - 2 * pad, turn[i]); s[0] += w
        return out
    lo, hi = 50, 2000
    for _ in range(18):
        m = (lo + hi) / 2
        if tr(m) is None: hi = m
        else: lo = m
    out = tr(lo); say(f"texture: {len(R)} pieces at {lo:.0f} pixels per metre, filled {(out[:, 2] * out[:, 3]).sum() / res ** 2:.2f}"); return out

def place_uv(M, PK):
    for i, (k, u) in enumerate(zip(M["isl"], M["uv"])):
        x, y, w, h, t = PK[k]; M["uv"][i] = [((x + (b if t else a) * w) / RES, (y + (a if t else b) * h) / RES) for a, b in u]

def write_mesh(o, M, names):
    me = bpy.data.meshes.new("GAME_Kit_new"); me.from_pydata([tuple(v) for v in M["V"]], [], M["F"]); assert len(me.polygons) == len(M["F"])
    uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([c for f in M["uv"] for c in f], np.float32).ravel())
    for k in ("part", "lock"): me.attributes.new(k, "INT", "FACE").data.foreach_set("value", np.array(M[k], np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool)); me.materials.append(bpy.data.materials["M_Game_Body"])
    N = nrm(np.array(M["N"])); me.normals_split_custom_set_from_vertices(N.tolist()); old = o.data; nm = old.name; old.name = nm + "_old"; o.data = me; me.name = nm
    if old.users == 0: bpy.data.meshes.remove(old)
    W = np.array(M["W"]); ix = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, ix, 1); w[w < .02] = 0; w /= w.sum(1, keepdims=True)
    o.vertex_groups.clear(); gs = [o.vertex_groups.new(name=n) for n in names]
    for i in range(len(W)):
        for j in range(4):
            if w[i, j] > 0: gs[ix[i, j]].add((i,), float(w[i, j]), "REPLACE")
    me.update(); return me
def drop_tail_cards():
    c = bpy.data.objects["GAME_Cards"]; g = c.vertex_groups["tail_4"].index if "tail_4" in c.vertex_groups else -1; bm = bmesh.new(); bm.from_mesh(c.data); d = bm.verts.layers.deform.active
    vs = [v for v in bm.verts if v[d].get(g, 0) > .5]; bmesh.ops.delete(bm, geom=vs, context="VERTS"); bm.to_mesh(c.data); bm.free(); say("tail cards removed, cards left", len(c.data.polygons))

def build(geo=False):
    o = bpy.data.objects["GAME_Kit"]; old = read_old(o); CH, meta, names, perm = build_half(old); M, RECT = assemble(old, CH, perm); PK = pack(RECT); place_uv(M, PK)
    me = write_mesh(o, M, names); drop_tail_cards(); tris = sum(len(f) - 2 for f in M["F"])
    from collections import Counter
    cnt = Counter()
    for f, k, l in zip(M["F"], M["kind"], M["part"]): cnt[(k, l)] += len(f) - 2
    say("triangles", tris, dict(cnt), "feathers", len(meta))
    assert tris <= 12500, "over budget"
    if not geo:
        import importlib.util
        p = importlib.util.spec_from_file_location("body_paint", os.path.join(ROOT, "scripts", "model2", "body_paint.py")); bp = importlib.util.module_from_spec(p); p.loader.exec_module(bp); bp.paint(o, M, meta, old)
    return M, meta

if __name__ == "__main__":
    ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    assert os.path.basename(bpy.data.filepath) != "kit_champion_lowpoly.blend", "work on a copy"
    assert len(bpy.data.objects["GAME_Kit"].data.polygons) and "mt_chg" in bpy.data.objects["GAME_Kit"].data.attributes, "start from an untouched copy of kit_champion_lowpoly.blend"
    build("geo" in ARGS); out = next((a[4:] for a in ARGS if a.startswith("out=")), bpy.data.filepath)
    if "nosave" not in ARGS: bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); say("saved", out)
