"""wings.py - Kit model 2: sculpted wings + feathery antennae (agent `wings`, 2026-12-22).

  blender -b kit_champion_lowpoly.blend --python scripts/model2/wings.py -- --save kit_model2_wings.blend
From another script: import this file and call build() on an open copy of kit_champion_lowpoly.blend; it never saves by itself.

Replaces the meshes of GAME_wingF/H_L/R (names, bone parents, transforms kept), adds GAME_Antennae (skinned to crest_L/R, M_Game_Wing),
removes the old stems (GAME_Kit faces with part == 5) and the crest cards of GAME_Cards, and repaints image T_Kit_WingTexB (2048, packed; the PNG on disk is not touched).

Wing = fan of curved rays from the root: (u, t), u 0 = front rib .. 1 = rear edge, t 0 = root .. 1 = margin. Mesh and paint use the same map P(u, t), so sculpted
and painted veins always match. The underside is a second, simpler sheet with its own paint; its normals are those of the top on purpose:
light shines through the membrane, so it never goes black. Top faces point UP: the game's shadow offset follows the normals (facing down gave the speckled "grid").
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Matrix

N = 2048; PX = 478.0                                     # atlas size, pixels per wing-local unit
ROOT = r"C:\Champ Tester"
ss = lambda a, b, x: (lambda t: t*t*(3 - 2*t))(np.clip((np.asarray(x, float) - a)/(b - a), 0, 1))
mix = lambda a, b, k: a*(1 - k[..., None]) + b*k[..., None]
rgb = lambda *c: np.array(c, float)

def spline(pts, x, xs=None):
    """Catmull-Rom through pts (n x d) at parameters x in 0..1 (xs = knot positions, default even)."""
    p = np.asarray(pts, float); n = len(p); xs = np.linspace(0, 1, n) if xs is None else np.asarray(xs, float); x = np.asarray(x, float)
    i = np.clip(np.searchsorted(xs, x, "right") - 1, 0, n - 2); h = xs[i + 1] - xs[i]; f = ((x - xs[i])/h)[..., None]
    m = np.gradient(p, xs, axis=0); a, b, ma, mb = p[i], p[i + 1], m[i]*h[..., None], m[i + 1]*h[..., None]
    out = (2*f**3 - 3*f**2 + 1)*a + (f**3 - 2*f**2 + f)*ma + (-2*f**3 + 3*f**2)*b + (f**3 - f**2)*mb
    return np.where(f > 1, b + (f - 1)*mb, out)

class Wing:
    def __init__(s, **k): s.__dict__.update(k)
    def P(s, u, t):
        """wing-local xy of (u, t); t may run past 1 for paint padding."""
        u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float)); uc = np.clip(u, 0, 1)
        M = spline(s.margin, uc, s.mu); R = spline(s.root, uc); L = np.linalg.norm(M, axis=-1); a = np.arctan2(M[..., 1], M[..., 0]) + np.radians(np.interp(uc, *s.bow))
        C = R + 0.5*L[..., None]*np.stack([np.cos(a), np.sin(a)], -1); tt = t[..., None]
        out = np.where(tt <= 1, (1 - tt)**2*R + 2*tt*(1 - tt)*C + tt**2*M, M + 2*(tt - 1)*(M - C))
        d = (u - uc)[..., None]                                          # padding past the front and rear edges
        side = np.stack([-(M - R)[..., 1], (M - R)[..., 0]], -1)/L[..., None]
        return out - s.sgn*side*d*1.2*np.maximum(tt, 0.1)
    def z(s, xy, u, t):
        x, y = xy[..., 0], xy[..., 1]; b = s.zfit[0]*x + s.zfit[1]*y + s.zfit[2]*x*x + s.zfit[3]*x*y + s.zfit[4]*y*y + s.z0
        t1 = np.clip(t, 0, 1)
        return b + s.dome*np.sin(np.pi*t1**0.85) + s.chord*np.sin(np.pi*np.clip(u, 0, 1))*t1 - s.droop*t1**4
    def width(s, u, t, e=0.004): return np.linalg.norm(s.P(np.clip(u + e, 0, 1), t) - s.P(np.clip(u - e, 0, 1), t), axis=-1)/(np.clip(u + e, 0, 1) - np.clip(u - e, 0, 1))

FORE = Wing(name="F", sgn=1, veins=[0.13, 0.29, 0.46, 0.64, 0.82], root=[(-0.02, 0.055), (0.03, 0.0), (0.02, -0.055)],
    margin=[(1.93, 1.935), (2.075, 1.72), (2.19, 1.42), (2.20, 1.11), (2.075, 0.81), (1.83, 0.53), (1.47, 0.285), (1.08, 0.11)], mu=None,
    bow=([0, .15, .5, .85, 1], [2.5, 3, 4, 0, -5]), dome=0.13, chord=0.07, droop=0.03, z0=0.0, cup=0.15, st=[0, .13, .30, .50, .70, .88], ust=[0, .30, .62, .88],
    rib=(0.058, 0.014, 8), ridge=0.026, half=0.030, nicks={1: .55, 3: .42, 4: .6}, seed=5, rot=-28.5)
HIND = Wing(name="H", sgn=1, veins=[0.20, 0.42, 0.62, 0.82], root=[(0.03, 0.03), (0.03, -0.03), (-0.02, -0.06)],
    margin=[(1.45, -0.64), (1.56, -0.87), (1.575, -1.11), (1.48, -1.30), (1.27, -1.285), (0.95, -1.215), (0.62, -1.02), (0.31, -0.67)], mu=None,
    bow=([0, .3, .7, 1], [11, 5, -1, -4]), dome=0.07, chord=0.05, droop=0.0, z0=-0.03, cup=0.15, st=[0, .20, .44, .68, .88], ust=[0, .45, .88],
    rib=(0.036, 0.011, 6), ridge=0.022, half=0.027, nicks={2: .6, 3: .45}, seed=11, rot=43)

def fit_old(w, me):
    co = np.array([v.co for v in me.vertices]); x, y, z = co.T; z = z - (w.z0 if w.name == "H" else 0)
    w.zfit = np.linalg.lstsq(np.stack([x, y, x*x, x*y, y*y], 1), z, rcond=None)[0]

def margin_pts(w):
    """ragged outline: list of (u, inward cut): long at the veins, scalloped between them, a few nicks."""
    rng = np.random.default_rng(w.seed); k = [0.0] + w.veins + [1.0]; out = [(0.0, 0.0)]
    for i, (a, b) in enumerate(zip(k[:-1], k[1:])):
        d = 0.018 + 0.014*rng.random()
        cell = [(.2, -.1*d), (.5, d), (.82, .35*d)] if i % 2 else [(.17, .3*d), (.42, d), (.75, .7*d)]
        if i in w.nicks: q = w.nicks[i]; cell = [(.2, .2*d), (q - .10, .4*d), (q, 0.085), (q + .08, .3*d)]
        out += [(a + (b - a)*(f + .04*(rng.random() - .5)), c) for f, c in cell]
        out.append((b, -0.010 - 0.010*rng.random() if b < 1 else 0.0))
    us = np.array([o[0] for o in out]); cut = np.array([o[1] for o in out]); L = np.linalg.norm(w.P(us, 1.0), axis=-1)
    return us, 1 - cut/L*1.15

# ------------------------------------------------------------------ atlas
class Region:
    """maps wing-local xy to atlas pixels: rotate, move, optional shift."""
    def __init__(s, rot, off): a = np.radians(rot); s.R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); s.off = np.array(off, float)
    def px(s, xy): return (np.asarray(xy) @ s.R.T)*PX + s.off
    def inv(s, p): return ((np.asarray(p) - s.off)/PX) @ s.R

def layout():
    pad = 14; reg = {}; y = pad; rows = [[("F", 0)], [("F", 1)], [("H", 0), ("H", 1)]]
    for row in rows:
        x = pad; hmax = 0
        for n, side in row:
            w = FORE if n == "F" else HIND; U, T = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1.03, 20)); r = Region(w.rot, (0, 0)); q = r.px(w.P(U, T)).reshape(-1, 2)
            lo, hi = q.min(0), q.max(0); r.off = np.array([x, y]) - lo; r.box = (x, y, x + hi[0] - lo[0], y + hi[1] - lo[1]); reg[n, side] = r; x = r.box[2] + 2*pad; hmax = max(hmax, r.box[3])
            assert r.box[2] < N, (n, side, r.box)
        y = hmax + 2*pad
    reg["free"] = y; return reg
# bottom strips (pixel rows counted from y0 = reg['free']): antenna leaf, ribs, feather
LEAF = (20, 20, 900, 200)       # x, dy, length, full width
RIBS = {"F": (960, 20, 1060, 44), "H": (960, 80, 1060, 36), "S": (960, 134, 1060, 28)}
TUFT = (960, 176, 420, 150)

GREEN, HOT, TEAL, VIOLET = rgb(.13, .90, .42), rgb(.66, 1., .62), rgb(.10, .72, .70), rgb(.42, .26, .80)
INDIGO, DUSK, PLUM, PINK, RIM = rgb(.14, .10, .36), rgb(.31, .20, .57), rgb(.52, .18, .58), rgb(.90, .36, .72), rgb(.86, .78, .95)
SNOW, LILAC, CREAM = rgb(.82, .85, .89), rgb(.57, .57, .78), rgb(.92, .90, .82)

def noise1(x, seed, n=512):
    r = np.random.default_rng(seed).random(n); x = np.asarray(x) % n; i = np.floor(x).astype(int); f = x - i; f = f*f*(3 - 2*f); return r[i % n]*(1 - f) + r[(i + 1) % n]*f
def noise2(x, y, seed, n=256):
    r = np.random.default_rng(seed).random((n, n)); i = np.floor(x).astype(int); j = np.floor(y).astype(int); f = x - i; g = y - j; f = f*f*(3 - 2*f); g = g*g*(3 - 2*g)
    q = lambda a, b: r[a % n, b % n]
    return (q(i, j)*(1 - f) + q(i + 1, j)*f)*(1 - g) + (q(i, j + 1)*(1 - f) + q(i + 1, j + 1)*f)*g

# aurora curtains: hem as (u, t) knots, ray height in t, brightness. The hem is the crisp bright edge, rays run outward along the veins.
CURT = {"F": [([(-.05, .20), (.12, .24), (.28, .21), (.44, .25), (.60, .35), (.67, .47), (.61, .54), (.66, .60), (.82, .58), (1.05, .68)], .62, 1.0),
              ([(-.05, .50), (.08, .54), (.20, .63), (.31, .73), (.41, .755), (.52, .72), (.64, .755), (.80, .83), (1.05, .86)], .29, .95)],
        "H": [([(-.05, .25), (.14, .27), (.32, .24), (.48, .33), (.57, .45), (.52, .52), (.60, .57), (.78, .54), (1.05, .60)], .60, 1.0),
              ([(-.05, .64), (.12, .62), (.28, .70), (.42, .76), (.56, .82), (.75, .83), (1.05, .86)], .22, .9)]}

def splat(shape, off, q, vals):
    """nearest-pixel max splat of vals (n x c, first channel decides) at positions q."""
    h, w = shape; i = np.round(q - off).astype(int); ok = (i[:, 0] >= 0) & (i[:, 0] < w) & (i[:, 1] >= 0) & (i[:, 1] < h); i, vals = i[ok], vals[ok]
    o = np.argsort(vals[:, 0], kind="stable"); out = np.zeros((h*w, vals.shape[1])); out[i[o, 1]*w + i[o, 0]] = vals[o]; return out.reshape(h, w, -1)

def grow(a, m, n):
    """fill unset pixels from set neighbours, n steps."""
    a = a.copy(); m = m.copy()
    for _ in range(n):
        s = np.zeros_like(a); c = np.zeros(m.shape)
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)): r = np.roll(m, d, (0, 1)); s += np.roll(a, d, (0, 1))*r[..., None]; c += r
        k = ~m & (c > 0); a[k] = s[k]/c[k][:, None]; m |= k
    return a, m
def blur(a, n):
    for _ in range(n): a = (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1) + 2*a)/6
    return a

def paint_wing(w, reg, under):
    x0, y0, x1, y1 = [int(v) for v in reg.box]; p = 12; x0 -= p; y0 -= p; x1 += p; y1 += p; H, W = y1 - y0, x1 - x0; off = np.array([x0, y0])
    # (u, t) of every pixel, by dense forward sampling
    U, T = np.meshgrid(np.linspace(-.06, 1.06, 1500), np.linspace(0, 1.08, 2400)); q = reg.px(w.P(U, T)).reshape(-1, 2)
    m = splat((H, W), off, q, np.stack([np.ones(U.size), U.ravel(), T.ravel()], 1)); ut, ok = grow(m[..., 1:], m[..., 0] > 0, 40); ut = blur(ut, 2); u, t = ut[..., 0], ut[..., 1]
    gy, gx = np.mgrid[y0:y1, x0:x1]; xy = reg.inv(np.stack([gx, gy], -1).astype(float) + 0.5); r = np.linalg.norm(xy, axis=-1); phi = np.degrees(np.arctan2(xy[..., 1], xy[..., 0]))
    wid = w.width(np.clip(u, 0, 1), np.clip(t, 0, 1))
    # ground: indigo near the root and rear, dusky violet, plum then pink toward the margin, in broad painted steps
    n = noise2(u*7, t*5, w.seed) - .5; k = ss(.15, .75, t + .25*n); col = mix(np.broadcast_to(INDIGO, (H, W, 3)), DUSK, k)
    pk = ss(.76, .93, t + .13*n + .05*np.sin(u*19 + w.seed)); col = mix(col, PLUM, pk); pk2 = ss(.87, 1.0, t + .10*(noise1(u*17, w.seed + 3) - .5)); col = mix(col, PINK, .75*pk2)
    # curtains
    for c, (hem, ht, b) in enumerate(CURT[w.name]):
        S = np.linspace(0, 1, 5200); Q = np.linspace(0, 1, 620); h = spline(hem, S); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(h*[2.2, 1.6], axis=0), axis=1))])
        ray = .60*ss(.25, .75, noise1(arc*15, w.seed + 20 + c)) + .25*noise1(arc*44, w.seed + 30 + c) + .15*noise1(arc*5, w.seed + 40 + c); lng = .42 + .72*ss(.30, .62, noise1(arc*8.5, w.seed + 50 + c)) + .22*ray
        sg, qg = np.meshgrid(np.arange(len(S)), Q, indexing="ij"); hu, htt = h[sg, 0] - .05*qg*ht, h[sg, 1] + qg*ht*lng[sg]
        fall = (1 - ss(.45, 1.0, qg)); inten = b*fall*(.60 + .56*ray[sg]) + .35*np.exp(-qg*ht/.012)
        v = np.stack([inten + 1e-3, qg, ray[sg]], -1).reshape(-1, 3); pos = reg.px(w.P(hu, htt)).reshape(-1, 2); keep = (htt.ravel() < 1.05)
        a = splat((H, W), off, pos[keep], v[keep]); f, hit = grow(a, a[..., 0] > 0, 1); f = np.where(hit[..., None], f, 0); f = blur(f, 1)
        A = np.clip(f[..., 0], 0, 1); qq = f[..., 1]/np.maximum(blur(hit.astype(float), 1), 1e-3)
        cc = mix(np.broadcast_to(GREEN, (H, W, 3)), TEAL, ss(.30, .72, qq + .12*(f[..., 2] - .5))); cc = mix(cc, VIOLET, ss(.68, 1.0, qq)); hot = np.exp(-(qq*ht/.022)**2); cc = mix(cc, HOT, .75*hot)
        cc = mix(cc, PINK, .8*ss(.86, 1.0, t)); col = mix(col, cc, A*(1 - .5*ss(.93, 1.02, t)))
        # a soft dark fold just inside the hem sets the curtain off the ground
    # scale dust: short strokes along the rays, irregular (no grid)
    d = noise2(u*wid*95 + 3*noise2(xy[..., 0]*9, xy[..., 1]*9, 8), t*30 + 4*noise1(u*60, 4), w.seed + 9) - .5; col = col*(1 + .17*d)[..., None]
    # veins: dark groove each side, light crest; same lines as the sculpted ridges
    for uv in w.veins:
        dist = np.abs(u - uv)*wid; hw = w.half*(1 - .55*np.clip(t, 0, 1)); g = (1 - ss(hw*.55, hw*1.5, dist))*(1 - .5*ss(.8, 1, t)); col = mix(col, INDIGO*.85, .55*g)
        cr = 1 - ss(hw*.18, hw*.5, dist); col = mix(col, mix(np.broadcast_to(rgb(.62, .86, .86), (H, W, 3)), rgb(.80, .55, .88), ss(.45, .95, t)), .80*cr)
    # small side veins between the main ones near the margin
    kn = [0.0] + w.veins + [1.0]
    for a, b in zip(kn[:-1], kn[1:]):
        mid = (a + b)/2; dist = np.abs(u - mid)*wid; col = mix(col, INDIGO, .22*(1 - ss(.004, .011, dist))*ss(.42, .62, t))
    # front shade line behind the rib
    col = col*(1 - .35*(1 - ss(.03, .10, u*wid)))[..., None]
    # rim at the ragged margin
    mu, mt = margin_pts(w); poly = reg.px(w.P(mu, mt)); P_ = np.stack([gx, gy], -1).astype(float) + .5; dd = np.full((H, W), 1e9)
    for a, b in zip(poly[:-1], poly[1:]):
        ab = b - a; f = np.clip(((P_ - a) @ ab)/(ab @ ab), 0, 1); dd = np.minimum(dd, np.linalg.norm(P_ - a - f[..., None]*ab, axis=-1))
    dd /= PX; outside = t > np.interp(u, mu, mt); dd = np.where(outside, 0, dd); fr = noise1(u*70, 77)
    col = mix(col, INDIGO*.9, .65*(1 - ss(.028, .060, dd))); col = mix(col, RIM*(.86 + .14*fr)[..., None], 1 - ss(.009 + .010*fr, .019 + .010*fr, dd))
    # furred root: soft rounded tufts, snowy with lilac shadow between, teal only on the last tips; no drawn lines
    for i, (rr, amp, wd) in enumerate([(.53, .07, 15.), (.36, .06, 19.)]):
        q = phi/wd + i*.5 + .35*noise1(phi*.06 + 40, 60 + i); saw = np.abs((q % 1) - .5)*2; edge = rr*(.88 + .24*noise1(np.floor(q)*7.3 + 50, 70 + i)) + amp*(1 - 2*saw**2.6); sd = edge - r
        fc = mix(np.broadcast_to(SNOW, (H, W, 3)), LILAC, np.clip(.75*ss(.45, 1, saw) + .35*ss(.10, .26, sd), 0, 1)); fc = mix(fc, rgb(.30, .76, .76), (1 - ss(.0, .055, sd))*(.8 if i == 0 else .0))
        col = mix(col, INDIGO if i == 0 else LILAC*.86, .5*ss(-.05, 0, sd)*(sd < 0)); col = mix(col, fc, ss(-.010, .010, sd))
    if under: col = col*.80 + col.mean(-1, keepdims=True)*-.04 + rgb(.02, .0, .035)
    return (x0, y0, x1, y1), np.clip(col, 0, 1)

def paint_atlas(reg):
    A = np.zeros((N, N, 3)) + DUSK; y0 = int(reg["free"]); assert y0 + 330 <= N, y0
    for (n, side) in [k for k in reg if k != "free"]:
        (a, b, c, d), col = paint_wing(FORE if n == "F" else HIND, reg[n, side], side); a0, b0 = max(a, 0), max(b, 0); A[b0:d, a0:c] = col[b0 - b:, a0 - a:]
    # antenna leaf: s along, v across (-1..1)
    x, dy, L, W = LEAF; gy, gx = np.mgrid[0:W + 24, 0:L + 24]; s = (gx - 12)/L; v = (gy - 12)/W*2 - 1; av = np.abs(v)
    base = lambda s: mix(mix(np.broadcast_to(CREAM, s.shape + (3,)), rgb(.16, .74, .76), ss(.46, .68, s)), rgb(.56, .34, .86), ss(.70, .96, s))
    k = (s - av*ADV)*NT; f = np.abs((k % 1) - .5)*2; c = base(s - .05*av); c = mix(c, mix(np.broadcast_to(LILAC*.92, c.shape), INDIGO*.4 + TEAL*.6, ss(.45, .7, s)), .55*ss(.50, .95, f)*ss(.10, .40, av))
    c = mix(c, LILAC, .60*(1 - ss(.04, .34, av))*(1 - ss(.5, .7, s))); c = c*(.90 + .12*ss(.2, .9, av))[..., None]; A[y0 + dy - 12:y0 + dy + W + 12, x - 12:x + L + 12] = np.clip(c, 0, 1)
    for n, (x, dy, L, W) in RIBS.items():
        gy, gx = np.mgrid[0:W, 0:L]; s = gx/L; v = gy/W
        if n == "S": c = mix(mix(np.broadcast_to(SNOW*.95, (W, L, 3)), rgb(.60, .63, .78), ss(.08, .22, s)), rgb(.44, .36, .76), ss(.5, .9, s))
        else:
            c = mix(mix(np.broadcast_to(rgb(.86, .90, .92), (W, L, 3)), rgb(.40, .82, .74), ss(.14, .42, s + .05*np.sin(v*9))), rgb(.62, .40, .84), ss(.45, .85, s)); c = mix(c, RIM, ss(.9, 1, s))
            c = c*(.80 + .28*np.exp(-((v - .5)/.16)**2))[..., None]              # light along the top of the rib
        A[y0 + dy:y0 + dy + W, x:x + L] = np.clip(c, 0, 1)
    x, dy, L, W = TUFT; gy, gx = np.mgrid[0:W, 0:L]; s = gx/L; v = np.abs(gy/W*2 - 1); clump = noise1(gy/W*5 + .6*s, 21) - .5
    vv = gy/W*2 - 1; tier = 0                            # soft fur tiers: each row of rounded locks drops a lilac shadow on the next one
    for i, e in enumerate([.26, .44, .61, .77]): lock = np.abs(((vv*1.6 + i*.5 + .5*noise1(vv*2 + 9, 90 + i)) % 1) - .5)*2; sd = s - (e + .075*(1 - 2*lock**2) - .05*v*v); tier = np.maximum(tier, ss(-.012, .012, sd)*(1 - ss(.01, .15, sd)))
    c = mix(np.broadcast_to(SNOW*1.03, (W, L, 3)), LILAC, np.clip(.60*(1 - ss(.0, .34, s)) + .70*ss(.60, 1., v) + .20*clump + .62*tier, 0, 1)); c = mix(c, rgb(.22, .74, .75), .9*ss(.80, .95, s + .05*clump - .03*v)); A[y0 + dy:y0 + dy + W, x:x + L] = np.clip(c, 0, 1)
    return A
NT = 36                                                  # comb teeth per antenna side
ADV = .062                                               # how far a tooth tip leans toward the antenna tip

# ------------------------------------------------------------------ mesh
class MB:
    def __init__(s): s.v, s.f, s.uv, s.tag = [], [], [], []
    def add(s, co, uv): s.v.append(tuple(map(float, co))); s.uv.append((float(uv[0])/N, float(uv[1])/N)); return len(s.v) - 1
    def face(s, idx, tag=0):
        if len(set(idx)) >= 3: s.f.append(tuple(idx)); s.tag.append(tag)

def zipstrip(mb, a, b, ua, ub, tag, flip):
    """triangles between two vertex rows with different counts, ordered by their u values."""
    i = j = 0
    while i < len(a) - 1 or j < len(b) - 1:
        if j == len(b) - 1 or (i < len(a) - 1 and ua[i + 1] <= ub[j + 1] + 1e-9): t = (a[i], a[i + 1], b[j]); i += 1
        else: t = (a[i], b[j + 1], b[j]); j += 1
        mb.face(t[::-1] if flip else t, tag)

def tube(mb, c, up, rad, uvrow, reg0, sides, tag, flat=1.0, cap=True):
    c = np.asarray(c, float); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; side = np.cross(T, up); side /= np.linalg.norm(side, axis=1)[:, None]; upv = np.cross(side, T); x, dy, L, W = uvrow; rows = []
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); s /= s[-1]
    for i in range(len(c)):
        row = []
        for j in range(sides + 1):
            a = 2*np.pi*(j/sides) - np.pi/2 + (np.pi/4 if sides == 4 else 0); row.append(mb.add(c[i] + rad[i]*(np.cos(a)*side[i] + flat*np.sin(a)*upv[i]), (x + 4 + s[i]*(L - 8), reg0 + dy + 3 + (j/sides)*(W - 6))))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        for j in range(sides): mb.face((a[j], b[j], b[j + 1], a[j + 1]), tag)

def wing_mesh(w, reg):
    mb = MB(); k = [0.0] + w.veins + [1.0]; mids = [(a + b)/2 for a, b in zip(k[:-1], k[1:])]; mu, mt = margin_pts(w)
    def height(u, t, crest):
        xy = w.P(u, t); z = float(w.z(xy, u, t)); i = int(np.clip(np.searchsorted(k, u, "right") - 1, 0, len(k) - 2)); c = (u - k[i])/(k[i + 1] - k[i]); W = float(w.width((k[i] + k[i + 1])/2, t))*(k[i + 1] - k[i])
        return xy, z - w.cup*W*np.sin(np.pi*c)*min(t*2.5, 1) + (w.ridge*(1 - .5*t) if crest else 0)
    # top sheet
    rows = []; us = []
    for t in w.st[1:]:                                   # the strip next to the hinge lies under the root tufts (the underside sheet still closes it)
        row = []; ur = []
        for i in range(len(k)):
            if 0 < i < len(k) - 1:
                h = w.half*(1 - .55*t)/max(float(w.width(k[i], t)), .12)
                h = min(h, .32*min(k[i] - mids[i - 1], mids[i] - k[i]) if t > .0 else .02)
                L = [(k[i] - h, 0), (k[i], 1), (k[i] + h, 0)]
            else: L = [(k[i], 0)]
            if i < len(mids): L.append((mids[i], 0))
            for u, c in L: xy, z = height(u, t, c); row.append(mb.add((*xy, z), reg[w.name, 0].px(xy))); ur.append(u)
        rows.append(row); us.append(ur)
    for a, b in zip(rows[:-1], rows[1:]):
        for j in range(len(a) - 1): mb.face((a[j], a[j + 1], b[j + 1], b[j]), 1)
    def edge(side, dz):
        o = []
        for u, t in zip(mu, mt):
            crest = any(abs(u - q) < 1e-6 for q in w.veins); xy, z = height(u, min(t, 1), False); xy = w.P(u, t); o.append(mb.add((*xy, z + (.006 if crest else 0) + dz), reg[w.name, side].px(xy)))
        return o
    zipstrip(mb, rows[-1], edge(0, 0), us[-1], mu, 1, False)
    # underside: same outline, no ridges
    rows = []; ku = sorted(k + mids)
    for t in w.ust:
        row = []
        for u in ku: xy, z = height(u, t, False); row.append(mb.add((*xy, z - .016*(1 if t > .05 else .3)), reg[w.name, 1].px(xy)))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        for j in range(len(a) - 1): mb.face((a[j], b[j], b[j + 1], a[j + 1]), 2)
    zipstrip(mb, rows[-1], edge(1, -.002), ku, mu, 2, True)
    # front rib
    y0 = int(reg["free"]); r0, r1, n = w.rib; tt = np.linspace(0, 1, n + 1)**.9*1.012; xy = w.P(0.0, tt); c = np.column_stack([xy, w.z(xy, 0.0, tt)]); c[:, 2] += .004
    tube(mb, c, (0, 0, 1), (r0 + (r1 - r0)*tt**.8)*np.interp(tt, [0, .13], [.25, 1]), RIBS[w.name], y0, 4, 3, flat=.85)
    # root fur: rounded domed tufts in two tiers. The upper ones arch from the back, over the hinge and rib root, down onto the wing:
    # folded, the hinge floats 0.15 above the back; spread, it sits 0.2-0.3 inside the body. Rows: (r along the axis, half width, z centre, z left, z right)
    x, dy, L, W = TUFT
    def tuft(u, side, rows, s0, s1):
        d = w.P(u, .5) - w.P(u, .05); d /= np.linalg.norm(d); sd = np.array([-d[1], d[0]]); r0, r1 = rows[0][0], rows[-1][0]; prev = None
        for i, (rr, hw, zc, zl, zr) in enumerate(rows):
            q = d*rr + sd*side; f = np.clip(rr/.12, 0, 1); us = s0 + (s1 - s0)*(rr - r0)/(r1 - r0); row = []
            for b, zz in ([(1, zl), (0, zc), (-1, zr)] if hw > 0 else [(0, zc)]):
                a = q + sd*hw*b; tq = np.clip(np.linalg.norm(a)/2.4, 0, 1)*f; row.append(mb.add((*a, float(w.z(a, u, tq))*f + zz), (x + 6 + us*(L - 12), y0 + dy + W/2 + b*(W/2 - 6))))
            if prev:
                if len(prev) == 3 and len(row) == 3:
                    for j in (0, 1): mb.face((prev[j], prev[j + 1], row[j + 1], row[j]), 1)
                elif len(row) == 1: mb.face((prev[0], prev[1], row[0]), 1); mb.face((prev[1], prev[2], row[0]), 1)
            prev = row
    low = lambda r0, r1, hw: [(r0, hw*.75, .035, -.01, -.01), (r0 + .45*(r1 - r0), hw, .062, .004, .004), (r0 + .80*(r1 - r0), hw*.86, .064, .016, .016), (r0 + .95*(r1 - r0), hw*.50, .054, .030, .030), (r1, 0, .040, 0, 0)]
    if w.name == "F":
        for u, r0, r1, hw in [(.92, .16, .60, .090), (.24, .20, .76, .100), (.58, .18, .71, .105)]: tuft(u, 0, low(r0, r1, hw), .05, 1)
        tuft(.72, -.035, [(-.24, .045, -.23, -.25, -.26), (-.13, .115, -.08, -.14, -.19), (.0, .145, .050, -.03, -.12), (.18, .135, .078, .000, -.03), (.36, .110, .080, .005, .015), (.45, .055, .070, .030, .045), (.48, 0, .058, 0, 0)], 0, .90)
        tuft(.03, .035, [(-.24, .045, -.23, -.26, -.25), (-.13, .115, -.04, -.19, -.05), (.0, .145, .095, -.12, .075), (.18, .130, .122, -.05, .090), (.35, .105, .114, -.02, .080), (.44, .055, .100, .035, .075), (.475, 0, .085, 0, 0)], 0, .90)
    else:
        for u, r0, r1, hw in [(.80, .14, .58, .095), (.26, .16, .64, .105)]: tuft(u, 0, low(r0, r1, hw), .05, 1)
        tuft(.50, 0, [(-.20, .05, -.18, -.20, -.20), (-.06, .16, .02, -.12, -.12), (.14, .150, .075, -.01, -.01), (.32, .110, .082, .02, .02), (.40, .055, .070, .04, .04), (.43, 0, .055, 0, 0)], 0, .90)
    return mb

def antenna_mesh(reg):
    mb = MB(); y0 = int(reg["free"])                     # path: over the crown, out round the back of the head, then in again along the nape (a wreath, not a V)
    knots = [(-.135, -1.165, 2.085), (-.215, -1.07, 2.155), (-.325, -.93, 2.115), (-.395, -.76, 2.005), (-.405, -.57, 1.91), (-.375, -.44, 1.865), (-.325, -.33, 1.86)]
    S = np.linspace(0, 1, 400); C = spline(knots, S); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); at = lambda s: np.array([np.interp(np.clip(s, 0, 1)*arc[-1], arc, C[:, i]) for i in range(3)])
    def frame(s):
        T = at(s + .02) - at(s - .02); T /= np.linalg.norm(T); up = np.array([-.68, .0, .73]); side = np.cross(up, T); side /= np.linalg.norm(side); return T, side, np.cross(T, side)
    n = 7; ss_ = np.linspace(0, .95, n + 1)**.9; tube(mb, [at(s) for s in ss_], (0, 0, 1), .027 - .020*ss_, RIBS["S"], y0, 3, 3)
    x, dy, L, W = LEAF; s0 = .15; wmax = .118; prof = lambda q: wmax*np.clip(np.sin(np.pi*np.clip(.04 + .94*np.clip(q, 0, 1), 0, 1)), 0, 1)**.72
    def pt(q, v, tag):                                   # q along the leaf 0..1, v signed half width in metres
        s = s0 + (1 - s0)*q; T, sd, up = frame(s); a = abs(v); return at(s) + sd*v - up*a*.16 + up*(.012 - (.011 if tag == 2 else 0)), (x + np.clip(q, 0, 1)*L, y0 + dy + W/2 + v/wmax*W/2*.96)
    NW = 8
    for tag in (1, 2):
        for sg in (1, -1):
            put = lambda f: mb.face(f if (sg > 0) == (tag == 1) else f[::-1], tag)
            base = [mb.add(*pt(i/NW, 0, tag)) for i in range(NW + 1)]; web = [mb.add(*pt(i/NW, sg*prof(i/NW)*.26, tag)) for i in range(NW + 1)]
            for i in range(NW): put((base[i], base[i + 1], web[i + 1], web[i]))
            for i in range(NT):                          # slim tooth, back edge bowed so it curves toward the tip
                q = i/NT; h = prof(q + .5/NT); b0 = mb.add(*pt(q, sg*h*.22, tag)); b1 = mb.add(*pt(q + .74/NT, sg*h*.22, tag)); lean = ADV*(.5 + .5*h/wmax); m = mb.add(*pt(q + .30*lean, sg*h*.66, tag)); tip = mb.add(*pt(q + .5/NT + lean, sg*h, tag))
                put((b0, b1, tip)); put((b0, tip, m))
    return mb

def to_mesh(mb, name, mat, mirror=False):
    sx = -1 if mirror else 1; me = bpy.data.meshes.new(name); fs = [f[::-1] for f in mb.f] if mirror else mb.f; me.from_pydata([(sx*a, b, c) for a, b, c in mb.v], [], fs); uvl = me.uv_layers.new(name="UVMap")
    for l in me.loops: uvl.data[l.index].uv = mb.uv[l.vertex_index]
    me.polygons.foreach_set("use_smooth", [True]*len(me.polygons)); me.materials.append(mat); me.update()
    nor = np.array([c.vector[:] for c in me.corner_normals]); return me, nor

def set_normals(me, nor, mb, bend=None):
    """underside corners (tag 2) take the normal of the top: light through the sheet."""
    for p in me.polygons:
        if mb.tag[p.index] == 2:
            for l in p.loop_indices: nor[l] = -nor[l]
        if bend is not None:
            for l in p.loop_indices: v = nor[l]*.6 + bend; nor[l] = v/np.linalg.norm(v)
    me.normals_split_custom_set([tuple(v) for v in nor])

def swap(ob, me):
    old = ob.data; n = old.name; ob.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    me.name = n

def drop_faces(ob, test):
    bm = bmesh.new(); bm.from_mesh(ob.data); f = [q for q in bm.faces if test(bm, q)]; bmesh.ops.delete(bm, geom=f, context="FACES"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(ob.data); bm.free(); return len(f)

def build(preview=None):
    D = bpy.data.objects; mat = bpy.data.materials["M_Game_Wing"]; rig = D["KitChampionRig"]
    for w in (FORE, HIND):
        fit_old(w, D[f"GAME_wing{w.name}_L"].data)
    reg = layout(); A = paint_atlas(reg); px = np.ones((N, N, 4), np.float32); px[..., :3] = A
    im = bpy.data.images["T_Kit_WingTexB"]; new = bpy.data.images.new("T_Kit_WingTexB_m2", N, N, alpha=False); new.colorspace_settings.name = "sRGB"; new.pixels.foreach_set(px.ravel()); new.update()
    if preview: new.filepath_raw = preview; new.file_format = "PNG"; new.save()
    new.pack(); im.user_remap(new); bpy.data.images.remove(im); new.name = "T_Kit_WingTexB"
    rep = {}
    for w in (FORE, HIND):
        mb = wing_mesh(w, reg)
        for side in "LR":
            ob = D[f"GAME_wing{w.name}_{side}"]; me, nor = to_mesh(mb, "tmp", mat, side == "R"); set_normals(me, nor, mb); swap(ob, me); co = np.array(mb.v); rep[ob.name] = (sum(len(f) - 2 for f in mb.f), co.min(0).round(3).tolist(), co.max(0).round(3).tolist())
    # antennae
    kit = D["GAME_Kit"]; cards = D["GAME_Cards"]
    if "part" in kit.data.attributes: rep["stem faces removed"] = drop_faces(kit, lambda bm, f: f[bm.faces.layers.int["part"]] == 5)
    crest = {g.index for g in cards.vertex_groups if g.name.startswith("crest")}
    rep["crest cards removed"] = drop_faces(cards, lambda bm, f: all(set(v[bm.verts.layers.deform.verify()].keys()) & crest for v in f.verts))
    if "GAME_Antennae" in D: bpy.data.objects.remove(D["GAME_Antennae"])
    mb = antenna_mesh(reg); obs = []
    for side in "LR":
        me, nor = to_mesh(mb, "ant" + side, mat, side == "R"); set_normals(me, nor, mb, bend=np.array([(-.15 if side == "L" else .15), -.1, .5])); ob = bpy.data.objects.new("ant" + side, me); bpy.data.collections["GAME"].objects.link(ob); ob.vertex_groups.new(name="crest_" + side).add(list(range(len(me.vertices))), 1.0, "REPLACE"); obs.append(ob)
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); a = obs[0]; a.name = a.data.name = "GAME_Antennae"; a.parent = rig; a.matrix_parent_inverse = Matrix(); a.modifiers.new("Armature", "ARMATURE").object = rig
    rep["GAME_Antennae"] = sum(len(p.vertices) - 2 for p in a.data.polygons); rep["wings total"] = sum(v[0] for k, v in rep.items() if k.startswith("GAME_wing")); print("WINGS", rep); return rep

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    build(preview=os.path.join(ROOT, "review", "model2", "wings", "T_Kit_WingTexB.png"))
    if "--save" in a:
        out = os.path.abspath(a[a.index("--save") + 1]); assert os.path.basename(out) == "kit_model2_wings.blend"; bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
