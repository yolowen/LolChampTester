"""hadal_parts.py - every piece of Hadal as a regular grid of points: easy loops, simple UVs, weights by rule. Angles round him: 0 = front, positive = his left.
A piece: name, mat ('body' or 'glow'), P[u, v, 3], wrap (u closes), skin (which painted rectangle), W (list of (bone, weight grid)), N (normals or None), flat."""
import numpy as np
import hadal_sdf as S
from hadal_sdf import unit, A
TAU = 2 * np.pi; R0 = np.random.RandomState
def sm(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mix(a, b, t): return a + (b - a) * t
def catmull(P, t):
    """Points P (n, 3) at parameters t in 0..n-1."""
    P = np.asarray(P, float); n = len(P); t = np.clip(t, 0, n - 1); i = np.minimum(np.floor(t).astype(int), n - 2); f = (t - i)[..., None]; q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
def even(P, n, m=400):
    D = catmull(P, np.linspace(0, len(P) - 1, m)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]; s = np.linspace(0, L[-1], n); return np.stack([np.interp(s, L, D[:, k]) for k in range(3)], 1)
def frames(P, up):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; X = np.zeros_like(P); x = np.cross(up, T[0]); x = x if np.linalg.norm(x) > 1e-3 else np.cross([1, 0, .1], T[0])
    for i, t in enumerate(T): x = x - t * (x @ t); x /= np.linalg.norm(x); X[i] = x
    return T, X, np.cross(T, X)
def tube(P, r, sides, up=(0, 0, 1), flat=1., phase=0., shape=None, top=None):
    """Grid (sides + 1, n): rings of radius r along P. flat squeezes the second axis; shape(angle, i) scales a ring."""
    P = np.asarray(P, float); T, X, Y = frames(P, np.asarray(up, float))
    if top is not None: Y = top - T * (top * T).sum(1, keepdims=True); Y /= np.linalg.norm(Y, axis=1, keepdims=True); X = np.cross(Y, T)
    r = np.broadcast_to(r, len(P)); fl = np.broadcast_to(flat, len(P)); a = phase + np.arange(sides + 1) / sides * TAU; k = np.ones((sides + 1, len(P))) if shape is None else shape(a[:, None], np.arange(len(P))[None])
    return P[None] + (np.cos(a)[:, None] * r * k)[..., None] * X[None] + (np.sin(a)[:, None] * r * fl * k)[..., None] * Y[None]
def chain(x, names, joints=None, soft=.5):
    """Weights along a chain. x in bone units (0..n) unless joints are given; `soft` = how much of a bone each blend covers."""
    x = np.asarray(x, float); n = len(names); out = []; edge = [sm(k - soft / 2, k + soft / 2, x) if joints is None else sm(joints[k][0] - joints[k][1], joints[k][0] + joints[k][1], x) for k in range(1, n)] if joints is None else [sm(j - w, j + w, x) for j, w in joints]
    for i, b in enumerate(names): out.append((b, (edge[i - 1] if i else 1.) * (1 - edge[i] if i < n - 1 else 1.) * np.ones_like(x)))
    return out
def times(W, k): return [(b, w * k) for b, w in W]
def solid(bone, shape): return [(bone, np.ones(shape))]
class Kit:
    def __init__(s): s.parts = []; s.bones = {}
    def add(s, name, mat, P, skin, W, wrap=False, N=None, flat=False, flip=False, **k): s.parts.append(dict(name=name, mat=mat, P=np.asarray(P, float), skin=skin, W=W, wrap=wrap, N=N, flat=flat, flip=flip, **k)); return s.parts[-1]
    def bone(s, name, head, tail, parent): s.bones[name] = (np.asarray(head, float), np.asarray(tail, float), parent)
    def line(s, names, pts, parent):
        for i, n in enumerate(names): s.bone(n, pts[i], pts[i + 1], parent if i == 0 else names[i - 1])
MX = A([-1., 1., 1.]); SIDE = (('L', 1.), ('R', -1.))

# ---------------------------------------------------------------- the man
def roots(p):
    """The upper ends of the eight tentacles as strands lying on the hips."""
    d = np.full(p.shape[:-1], 9.); m = p[..., 2] < 1.20
    if not m.any(): return d
    q = p[m]; e = np.full(len(q), 9.)
    for c, rad in paths():
        k = np.nonzero(c[:, 2] > .70)[0]; k = k[:np.argmax(np.diff(np.r_[k, 999]) > 1) + 1]; c2, r2 = c[k][::4], rad[k][::4]
        for a, b, ra, rb in zip(c2[:-1], c2[1:], r2[:-1], r2[1:]): e = np.minimum(e, S.cap(q, a, b, ra, rb)) if False else S.su(e, S.cap(q, a, b, ra, rb), .012)
    d[m] = e; return d
def hipped(d, p): return S.su(d, roots(p), .045)
def waist(p): return hipped(S.body(p), p)
def man(K):
    J = A([[0, .01, .92], [0, .01, 1.02], [0, .012, 1.14], [0, .02, 1.27], [0, .03, 1.52], [0, .012, 1.635], [0, .0, 1.86]])
    K.bone('root', (0, 0, 0), (0, .25, 0), None); K.bone('hips', J[0], J[1], 'root'); K.line(['spine_1', 'spine_2', 'chest', 'neck', 'head'], J[1:], 'hips')
    trunk = lambda z: chain(z, ['hips', 'spine_1', 'spine_2', 'chest', 'neck', 'head'], [(1.02, .05), (1.14, .05), (1.27, .06), (1.535, .035), (1.635, .02)])
    ua = unit(S.EL - S.SH)
    def shoulder(p):
        """One weight field for everything round the shoulder joint (rest points of his left side): chest skin, arm, frills and fin root turn together, so no step opens between them. Returns shares of (trunk, clavicle, upper arm)."""
        x, z, q = p[..., 0], p[..., 2], p - S.SH; l = q @ ua; far = np.linalg.norm(q - l[..., None] * ua, axis=-1); up = sm(-.085, .085, l) * (1 - sm(.118, .188, far)); cl = sm(.07, .20, x) * sm(1.34, 1.45, z) * (1 - sm(1.52, 1.56, z) * (1 - sm(.16, .24, x))) * .85; return (1 - up) * (1 - cl), (1 - up) * cl, up
    def joined(p, W, s, u):
        """Arm-like weights W whose shoulder end follows the shared field; below the joint they are the arm's own."""
        t, c, a = shoulder(p); k = sm(.085, .13, (p - S.SH) @ u); own = dict(W); return times(trunk(p[..., 2]), t * (1 - k)) + [('clavicle_' + s, c * (1 - k)), ('upperarm_' + s, a * (1 - k))] + [(b, w * k) for b, w in own.items()]
    # torso and neck, wrapped onto the sculpt
    nu = 40; a = np.arange(nu + 1) / nu * TAU; hor = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); O, D = [], []
    for z in (.88, .915, .95, .99, 1.03, 1.075, 1.12, 1.172, 1.205, 1.236, 1.268, 1.302, 1.322, 1.345, 1.372): O.append(np.tile([0, .015, z], (nu + 1, 1))); D.append(hor)
    for e in (6, 14, 22, 30, 39, 49, 59, 68): O.append(np.tile([0, .015, 1.385], (nu + 1, 1))); e = np.radians(e); D.append(hor * np.cos(e) + A([0, 0, np.sin(e)]))
    for z in (1.622, 1.645, 1.67): O.append(np.tile([0, .016, z], (nu + 1, 1))); D.append(hor)
    f = lambda p: hipped(S.su(S.torso(p), S.neck(p), .03), p); O, D = np.stack(O, 1), np.stack(D, 1); P = S.march(f, O, D, .5); z68 = P[:, 22, 2]; o = np.tile([0, .016, 0.], (nu + 1, 1)); o[:, 2] = np.maximum(1.594, z68 + .35 * (1.622 - z68)); P = np.insert(P, 23, S.march(f, o, hor, .5), 1); U = waist; d = U(P); P = np.where((np.abs(d) < .045)[..., None], S.pull(U, P, 6, .012), P)
    on = (roots(P) < U(P) + .018) & (P[..., 2] < 1.07); P = P - .011 * on[..., None] * S.grad(U, P); P[..., :2] *= 1 - .50 * sm(1.02, .92, P[..., 2:3])      # under a tentacle's root the skin steps back
    t, cl, up = shoulder(np.concatenate([np.abs(P[..., :1]), P[..., 1:]], -1)); W = times(trunk(P[..., 2]), t)
    for s, m in SIDE: h = P[..., 0] * m > 0; W += [('clavicle_' + s, cl * h), ('upperarm_' + s, up * h)]
    N0 = S.grad(U, P); P = P - np.maximum(.020 * sm(.30, .75, up), .013 * sm(.232, .258, np.abs(P[..., 0])))[..., None] * N0      # under the arm's skin the chest steps back, so its coarse edge never shows when the arm swings
    step = np.linalg.norm(np.diff(P, axis=1), axis=-1).mean(0) + .008; step[-3:] *= 2; vv = np.r_[0, np.cumsum(step)]; K.add('torso', 'body', P, 'torso', W, True, N=N0, vv=vv / vv[-1])      # rows share the texture by their length; the neck gets twice its share for the gills
    # head: dense at the face
    w = np.linspace(-1, 1, 31); az = np.pi * (np.sign(w) * (.36 * np.abs(w) + .64 * np.abs(w) ** 2.6)); el = np.radians([-78, -64, -55, -48.5, -42.5, -37, -31.5, -26, -20, -14, -8, -2, 4, 9, 14, 19, 25, 33, 44, 58, 74, 90]); d = np.stack([np.sin(az)[:, None] * np.cos(el), -np.cos(az)[:, None] * np.cos(el), np.broadcast_to(np.sin(el), (31, len(el)))], -1)
    H = lambda p: S.body(p, False); P = S.march(S.head, np.broadcast_to(S.HC, d.shape), d, .3, 90); K.add('head', 'body', P, 'head', chain(P[..., 2] - .25 * P[..., 1], ['neck', 'head'], [(1.632, .022)]), True, N=S.grad(H, P, 8e-4))
    # arms down to the knuckles
    SH, EL, WR = S.SH, S.EL, S.WR; u, fo, ha = unit(EL - SH), unit(WR - EL), S.HAND; la, lf = np.linalg.norm(EL - SH), np.linalg.norm(WR - EL)
    K1 = WR + ha * .105
    for s, m in SIDE:
        q = A([m, 1, 1]); n = 18; b = np.arange(n + 1) / n * TAU; mid = unit(u + fo); st = [(A([.160, .010, 1.436]), unit([1, 0, -.05])), (A([.212, .011, 1.446]), unit([.96, 0, -.28])), (A([.256, .012, 1.455]), unit([.84, .01, -.54]))] + [(SH + u * t, u) for t in (.022, .065, .11, .16, .21)] + [(SH + u * (la - .045), unit(u * .8 + mid * .2)), (EL - mid * .012, mid), (EL + fo * .04, unit(fo * .8 + mid * .2))] + [(EL + fo * t, fo) for t in (.09, .145, .20, .25)]
        rows = []; X = None
        for c, t in st:
            X = unit(np.cross([0, 1, 0], t)) if X is None else unit(X - t * (X @ t)); Y = np.cross(t, X); dr = np.cos(b)[:, None] * X + np.sin(b)[:, None] * Y; k = len(rows); G = S.march((lambda p: S.body(p)) if k < 5 else S.arm, np.tile(c, (n + 1, 1)), dr, .20, 60); far = np.linalg.norm(G - c, axis=1); rows.append(c + dr * np.minimum(far, (.078, .096, .122, .142, .146)[k] * (1 - (.30, .26, .14, .0, .0)[k] * sm(.1, .8, -dr[:, 2])) * (1 - (.0, .10, .26, .40, .34)[k] * sm(.05, .75, -dr[:, 0])) + (.030 * sm(.3, .8, dr[:, 2]) if k == 1 else 0))[:, None] if k < 5 else G)   # the first rings run inside the chest
        for t, ww, th in ((.0, .030, .027), (.035, .043, .026), (.075, .052, .023), (.105, .048, .018), (.118, .032, .010)): c = WR + ha * t; X = unit(X - ha * (X @ ha)); Y = unit(np.cross(ha, X)); side = unit(np.cross(ha, [.75, -.1, .5])); nor = np.cross(ha, side); ca = np.cos(b)[:, None]; dr = np.cos(b)[:, None] * X + np.sin(b)[:, None] * Y; rows.append(c + (dr @ side)[:, None] * ww * side + (dr @ nor)[:, None] * th * nor)
        P = np.stack(rows, 1); L = np.r_[[(c - SH) @ u for c, t in st[:8]], la - .045, la - .012, la + .04, la + A([.09, .145, .20, .25]), la + lf + A([0, .035, .075, .105, .118])]
        Nn = np.stack([S.grad(S.arm, P[:, j]) if j < 15 else None for j in range(15)], 1); U2 = lambda p: S.body(p); dd = U2(P[:, :8]); P[:, :8] = np.where((np.abs(dd) < .030)[..., None], S.pull(U2, P[:, :8], 5, .012), P[:, :8]); Nn[:, :8] = S.grad(U2, P[:, :8]); P[:, :3] -= Nn[:, :3] * A([.046, .024, .007])[None, :, None]      # the arm starts under the skin of the chest: no step
        g = np.broadcast_to(L, P.shape[:2]); W = chain(g, ['clavicle_' + s, 'upperarm_' + s, 'elbow_' + s, 'forearm_' + s, 'forearm_twist_' + s, 'hand_' + s], [(.012, .055), (la - .032, .036), (la + .032, .036), (la + lf * .56, .07), (la + lf, .03)]); W = joined(P, W, s, u)
        inner = sm(-.02, .02, (P - SH) @ unit([1, 0, .4])); K.add('arm_' + s, 'body', P * q, 'arm', W, True, flip=m < 0, N=None if Nn is None else ('part', Nn * q))
        K.bone('clavicle_' + s, A([.03, .01, 1.47]) * q, SH * q, 'chest'); K.bone('upperarm_' + s, SH * q, EL * q, 'clavicle_' + s); K.bone('forearm_' + s, EL * q, mix(EL, WR, .5) * q, 'upperarm_' + s); K.bone('elbow_' + s, EL * q, (EL + fo * .06) * q, 'upperarm_' + s); K.bone('forearm_twist_' + s, mix(EL, WR, .5) * q, WR * q, 'forearm_' + s); K.bone('hand_' + s, WR * q, K1 * q, 'forearm_twist_' + s)
        # fingers: long, pointed, a little bent. side runs across the hand toward the thumb
        side = unit(np.cross(ha, [.75, -.1, .5])); side = side if side[1] < 0 else -side; palm = unit(np.cross(side, ha)); palm = palm if palm[0] < 0 else -palm
        for i, (off, ln, spread) in enumerate(((.034, .160, .16), (.002, .180, 0), (-.031, .150, -.20))):
            d0 = unit(ha + side * spread); d1 = unit(d0 + palm * .55); a0 = WR + ha * .092 + side * off; a1 = a0 + d0 * ln * .46; a2 = a1 + d1 * ln * .60; P = even([a0, mix(a0, a1, .5), a1, mix(a1, a2, .5) + palm * -.004, a2], 7); finger(K, s, q, f'finger{i + 1}', P, a0, a1, a2, side)
        d0 = unit(ha * .55 + side * .85 + palm * .25); d1 = unit(ha * .95 + side * .3 + palm * .25); a0 = WR + ha * .030 + side * .022; a1 = a0 + d0 * .068; a2 = a1 + d1 * .10; finger(K, s, q, 'thumb', even([a0, mix(a0, a1, .5), a1, mix(a1, a2, .5), a2], 7), a0, a1, a2, side)
        # skin between the roots of the fingers
        r0 = [WR + ha * .092 + side * o for o in (.034, .002, -.031)]; ds = [unit(ha + side * x) for x in (.16, 0, -.20)]; r0 = [WR + ha * .034 + side * .024] + r0; ds = [unit(ha * .55 + side * .85 + palm * .25)] + ds; ln = (.055, .062, .070, .060)
        for i in range(3):
            t = A([0, .5, 1])[None, :, None]; u3 = np.linspace(0, 1, 4)[:, None, None]; e0, e1 = r0[i][None, None] + ds[i][None, None] * t * ln[i], r0[i + 1][None, None] + ds[i + 1][None, None] * t * ln[i + 1]; P = e0 * (1 - u3) + e1 * u3 - ha[None, None] * (.034 * np.sin(np.pi * u3) * t ** 2); wf = .85 * np.broadcast_to(t[..., 0], (4, 3)); wu = np.broadcast_to(u3[..., 0], (4, 3)); nm = ['thumb', 'finger1', 'finger2', 'finger3']; K.add(f'fingerweb{i}_' + s, 'body', P * q, 'fingerweb', [('hand_' + s, 1 - wf), (f'{nm[i]}_a_{s}', wf * (1 - wu)), (f'{nm[i + 1]}_a_{s}', wf * wu)], flip=m < 0)
        # the big shoulder fin: a fish's fin on the shoulder cap. Rays fan up, out and back from a broad root, thin flesh between them, a soft uneven edge
        big = .74 if m > 0 else .56; rt = catmull([(.212, .056, 1.530), (.250, .058, 1.546), (.292, .058, 1.542), (.330, .056, 1.508)], np.linspace(0, 3, 7)); rays = [((.16, .92, .62), .17), ((.30, .94, .62), .25), ((.46, .96, .54), .32), ((.62, .95, .40), .35), ((.76, .88, .22), .31), ((.86, .74, .02), .24), ((.90, .56, -.20), .16)]; Gs = []; vv = A([0, .30, .58, .82, 1.])
        for i, ((dx, dy, dz), ln) in enumerate(rays): d = unit([dx, dy, dz]); b = rt[i]; L = ln * big; Gs.append(catmull([b - d * .030, b + d * L * .34 + A([0, -.012, .012]), b + d * L * .70 + A([0, .010, .004]), b + d * L + A([.01, .055, -.035])], vv * 3))
        Gs = A(Gs); U = np.linspace(0, 6, 19); P = np.zeros((19, 5, 3))
        for c3, x3 in enumerate(U):
            i = min(int(x3 + 1e-9), 5); f = x3 - i; h = np.sin(np.pi * np.clip(f, 0, 1)); cut = 1 - (.13 + .06 * np.sin(i * 2.3)) * h; e = [catmull(Gs[k], vv * cut * 4) for k in (i, i + 1)]; P[c3] = e[0] * (1 - f) + e[1] * f + unit([-.2, .85, -.35]) * (.024 * h * vv ** 1.3)[:, None]
        K.bone('shoulderfin_' + s, (SH + A([-.02, .02, .05])) * q, Gs[2, 4] * q, 'clavicle_' + s); t, c, a = shoulder(P); k = sm(.3, 3.3, np.broadcast_to(vv * 9, P.shape[:2])); K.add('shoulderfin_' + s, 'body', P * q, 'fin', times(trunk(P[..., 2]), t * (1 - k)) + [('clavicle_' + s, c * (1 - k)), ('upperarm_' + s, a * (1 - k)), ('shoulderfin_' + s, k)], flip=m < 0)
        # soft frills in rows, as on a sea slug or a cuttlefish: down the outer upper arm, down the flank below the ribs, and one round the root of the fin
        rnd = R0(5)
        for i, (an, t0, t1, w) in enumerate(((-.22, .000, .175, .076), (.24, .015, .190, .082))):
            t = np.linspace(t0, t1, 36); an = an + .10 * np.sin(np.linspace(0, 5, 36)); O = unit([.8, .02, .6]) * np.cos(an)[:, None] + A([0, 1, 0]) * np.sin(an)[:, None]; O = np.stack([unit(o) for o in O]); B = S.march(S.arm, SH + u * t[:, None], O, .20, 40); P = ribbon(B, O, unit(u + A([0, .2, 0])), w, 5, rnd); K.add(f'frill{i}_' + s, 'body', P * q, 'frill', joined(np.broadcast_to(P[:, :1], P.shape), chain(np.maximum((P - SH) @ u, 0), ['clavicle_' + s, 'upperarm_' + s, 'elbow_' + s, 'forearm_' + s], [(.012, .055), (la - .032, .036), (la + .032, .036)]), s, u), flip=m < 0)
        for i, (a0, a1, z0, z1, w) in enumerate(((72, 52, 1.325, 1.055, .080), (98, 78, 1.345, 1.040, .086))):
            z = np.linspace(z0, z1, 36); an = np.radians(np.linspace(a0, a1, 36)); O = np.stack([np.sin(an), -np.cos(an), 0 * an], -1); B = S.march(lambda p: hipped(S.torso(p), p), np.stack([0 * z, 0 * z + .015, z], -1), O, .5); P = ribbon(B, O, A([0, .35, -.93]), w, 5, rnd); K.add(f'rib{i}_' + s, 'body', P * q, 'frill', trunk(np.broadcast_to(z[:, None], P.shape[:2])), flip=m < 0)
def ribbon(B, O, d, w, lobes, rnd):
    """A strip of soft flesh along the points B: rounded lobes, each one lying over the next, small at both ends."""
    n = len(B); x = np.linspace(0, 1, n); f = x * lobes + .0; k = np.floor(np.minimum(f, lobes - 1e-6)).astype(int); r = rnd.uniform(.82, 1.18, lobes); h = np.abs(np.sin(np.pi * f)) ** .6; size = w * (.55 + .45 * np.sin(np.pi * np.clip(x * .92 + .06, 0, 1))) * r[k]; T = np.gradient(B, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); t = A([0, .55, 1.])[None, :, None]; frac = (f - k)[:, None, None]
    C = np.cross(T, O); C *= np.sign(C[:, 1:2].mean() or 1) * np.where(True, 1, 1); e = O * .42 + C * .90; out = e[:, None] * (size * (.62 + .38 * h))[:, None, None] * t + O[:, None] * (.010 * np.sin(np.pi * t * .8)); slip = T[:, None] * (size * (.10 + .55 * h))[:, None, None] * t ** 1.4; fold = O[:, None] * (size * .30 * np.sin(TAU * f))[:, None, None] * t ** 1.5; return B[:, None] - O[:, None] * .006 + out + slip + fold
def finger(K, s, q, name, P, a0, a1, a2, up):
    r = A([.0172, .0166, .0146, .0152, .0128, .0092, .0010]); G = tube(P, r, 6, up=up, flat=.9); L = np.linalg.norm(a1 - a0); t = np.linspace(0, 1, 7) * (L + np.linalg.norm(a2 - a1)); n = [f'{name}_{k}_{s}' for k in 'ab']
    K.add(f'{name}_{s}', 'body', G * q, 'finger', chain(np.broadcast_to(t, G.shape[:2]), ['hand_' + s] + n, [(.004, .012), (L, .016)]), True, flip=q[0] < 0); K.line(n, [a0 * q, a1 * q, a2 * q], 'hand_' + s)

# ---------------------------------------------------------------- head dress
def lock(b, n0, go, ln, lift, w, k):
    """One soft lock of hair lying along the skull: a flat strand, thickest in the middle, its tip bending up a little."""
    pts = [b - n0 * .010 - unit(go) * .010]; p = b.copy(); d = unit(go); n = 6
    for i in range(1, n + 1):
        t = i / n; p = p + d * ln / n; g = S.grad(S.head, p[None])[0]; dist = S.head(p[None])[0]; want = .005 + lift * np.sin(np.pi * min(t * .80, 1)) ** .7; p = p + g * (want - dist) * .9; d = unit(d - g * (d @ g) * .8 + A([0, .02, -.03]) + np.cross(g, d) * .10 * np.sin(k * 1.7)); pts.append(p.copy())
    c = even(pts, 6); return tube(c, A([.60, .98, 1.06, .96, .62, .03]) * w, 5, up=np.cross(go, n0), flat=A([.66, .62, .58, .52, .46, .4]))
def crown(K):
    K.bone('hair', (0, .0, 1.845), (0, .13, 1.90), 'head'); rnd = R0(11)
    # hair: a cap that carries painted strands, and a few large soft locks swept up and back
    f = lambda p: S.head(p) - .009; C = A([0, .018, 1.765]); u2 = np.linspace(0, 1, 21); a2 = u2 * TAU; hl = np.radians(8 + 34 * np.maximum(0, np.cos(a2)) ** 1.5 - 42 * np.maximum(0, -np.cos(a2)) ** .8); e2 = hl[:, None] + (np.pi / 2 - hl[:, None]) * np.linspace(0, 1, 7)[None]
    d = np.stack([np.sin(a2)[:, None] * np.cos(e2), -np.cos(a2)[:, None] * np.cos(e2), np.sin(e2)], -1); P = S.march(f, np.broadcast_to(C, d.shape), d, .3, 60); K.add('haircap', 'body', P, 'haircap', chain(np.broadcast_to(np.linspace(0, 1, 7), P.shape[:2]) * 0 + .2, ['head', 'hair'], [(.5, .1)]), True)
    spec = []      # x, y, length, height, width, lean: three rows from the hairline back, every lock with its own length and width
    for row, (y, xs, ln, lift, w) in enumerate(((-.074, (-.056, -.046, -.036, -.027, -.018, -.009, .0, .009, .018, .027, .037, .047, .056), .140, .017, .0086), (-.034, (-.066, -.053, -.040, -.027, -.014, -.001, .012, .025, .038, .051, .065), .155, .021, .0098), (.020, (-.062, -.044, -.027, -.009, .009, .027, .045, .062), .125, .014, .0118))):
        for x in xs: k = 1 - (x / .075) ** 2; spec.append((x + rnd.uniform(-.004, .004), y + (.018 if row == 0 else .010) * (1 - k) + rnd.uniform(-.007, .007), ln * rnd.uniform(.70, 1.32), lift * (.45 + .55 * k) * rnd.uniform(.65, 1.35), w * rnd.uniform(.66, 1.32), x * 4.2 + rnd.uniform(-.16, .20)))
    for i, (x, y, ln, lift, w, lean) in enumerate(spec):
        b = S.march(S.head, A([[x * .4, y * .4 + .01, 1.772]]), unit([x, y, .052 if y < -.05 else .085 if y < .05 else .020])[None], .22, 60)[0]; n0 = S.grad(S.head, b[None])[0]; go = unit(A([lean * .55, 1., .24 if y < -.05 else .0])); go = unit(go - n0 * (go @ n0) * .80 + n0 * (.16 if y < -.05 else .06)); G = lock(b, n0, go, ln, lift, w * 1.2, i); K.add(f'hair{i}', 'body', G, 'hair', chain(np.broadcast_to(np.linspace(0, 2.2, 6), G.shape[:2]), ['head', 'hair'], [(1.1, 1.0)]), True)
    for s, m in SIDE:
        q = A([m, 1, 1]); K.bone('crown_' + s, A([.045, .03, 1.665]) * q, A([.20, .10, 1.92]) * q, 'head'); cw = lambda t: chain(t, ['head', 'crown_' + s], [(.12, .12)])
        # a fish's fin from the jaw to behind the ear: many thin rays that bend back, thin skin right up to their tips, sagging, uneven, torn here and there. Low: it follows the jaw, it is no halo
        long = ((41, .46, .47), (57, .57, .32), (72, .40, .36)) if m > 0 else ((43, .52, .43), (60, .43, .42), (74, .50, .28))      # elevation, length, how much of it carries skin: thin, bending back, uneven
        rays = [((.046, -.026, 1.640), -34, .135), ((.052, -.018, 1.651), -20, .180), ((.056, -.008, 1.664), -7, .225), ((.058, .003, 1.678), 5, .255), ((.060, .014, 1.692), 16, .238), ((.060, .025, 1.706), 27, .262), ((.059, .035, 1.722), *long[0]), ((.056, .044, 1.738), *long[1]), ((.050, .052, 1.752), *long[2])]; nr = len(rays); lines = []
        for i, (b, e, ln, *sk) in enumerate(rays):
            e = np.radians(e); d = unit([np.cos(e), .50 + .05 * i, np.sin(e)]); b = A(b); droop = A([.10, .75, -.62]) if not sk else A([.10, 1.0, -.08]); n = 13 if sk else 8; c = even([b - d * .014, b + d * ln * .36, b + d * ln * .72 + droop * ln * .06, b + d * ln * .98 + droop * ln * .26] if not sk else [b - d * .014, b + d * ln * .30, b + d * ln * .62 + droop * ln * .08, b + d * ln * .86 + droop * ln * .24, b + d * ln * 1.02 + droop * ln * .50], n)
            lines.append(c if not sk else catmull(c, np.linspace(0, sk[0] * (n - 1), 8))); t = np.linspace(0, 1, n); G = tube(c, (.0100 if sk else .0056) * (1 - t) ** (.85 if sk else .5) + .0004, 3, up=(0, 1, 0)); K.add(f'spine{i}_' + s, 'body', G * q, 'spine', cw(np.broadcast_to(np.minimum(t * ln / .26, 1), G.shape[:2])), True, flip=m < 0)
        k = 3; U = np.linspace(0, nr - 1, (nr - 1) * k + 1); v = np.linspace(0, 1, 6); G = np.zeros((len(U), 6, 3)); sag = [.10, .06, .16, .07, .24, .08, .13, .09]
        for j, x in enumerate(U):
            i = min(int(x + 1e-9), nr - 2); f = x - i; h = np.sin(np.pi * np.clip(f, 0, 1)); reach = .93 - sag[i] * h * (1.25 if f > .5 else .9); L0, L1 = catmull(lines[i], v * reach * 7), catmull(lines[i + 1], v * reach * 7); G[j] = L0 * (1 - f) + L1 * f; G[j] += A([-.1, 1, -.25])[None] * (.016 * h * v ** 1.1)[:, None]
        K.add('web_' + s, 'glow', G * q, 'web', cw(np.broadcast_to(v, G.shape[:2])), flip=m < 0)
        # broad crimson blades standing behind the head, soft as a fish's back fin: dark edges, a dark middle rib, bending back
        for i, (x, z, e, ln, w, tw) in enumerate(((.046, 1.735, 52, .37, .062, .10), (.014, 1.765, 78, .30, .046, -.1)) if m > 0 else ((.044, 1.735, 57, .31, .056, .10),)):
            e = np.radians(e); d = unit([np.cos(e), .62, np.sin(e)]); b = A([x, .094, z]); back = A([.10, 1., -.42]); c = even([b - d * .02, b + d * ln * .34, b + d * ln * .70 + back * ln * .10, b + d * ln * .98 + back * ln * .38], 9); t = np.linspace(0, 1, 9); T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); wd = unit([np.sin(e), .0 + tw, -np.cos(e)]); X = wd[None] - T * (T @ wd)[:, None]; X /= np.linalg.norm(X, axis=1, keepdims=True); Z = np.cross(T, X); Z *= np.sign(Z[:, 1:2]); half = w * (np.sin(np.pi * np.clip(t * .86 + .10, 0, 1) ** .85) ** .8) * (1 + .10 * np.sin(t * 17 + i)); half[-1] = .0015
            r5 = np.linspace(-1, 1, 5); G = np.stack([c + X * (half * a)[:, None] + Z * (.020 * abs(a) ** 1.5 * np.sin(np.pi * np.clip(t * .9 + .1, 0, 1)) + .006 * np.sin(t * 11 + 2 * a) * abs(a))[:, None] for a in r5]); K.add(f'blade{i}_' + s, 'glow', G * q, 'bladefin', cw(np.broadcast_to(np.minimum(t * ln / .26, 1), G.shape[:2])), flip=m < 0)
    # violet frill low round the neck, open at the throat: soft ripples
    n = 60; a = np.radians(np.linspace(44, 316, n + 1)); v = np.linspace(0, 1, 4); G = []; O = np.stack([np.sin(a), -np.cos(a), 0 * a], -1); zz = np.linspace(1.50, 1.618, 90); B = A([0, .016, 0]) + O * .080; ins = lambda q: S.su(S.torso(q), S.neck(q), .03) < 0
    hz = A([max([z for z, k in zip(zz, ins(np.c_[np.tile(b[:2], (90, 1)), zz])) if k] or [1.55]) for b in B]); w = np.exp(-(np.arange(-9, 10) / 4.5) ** 2); hz = np.convolve(np.pad(hz, 9, mode='edge'), w / w.sum(), 'valid') - .008      # lies on neck and shoulders without a step
    for i, x in enumerate(a):
        ph = i * TAU / 6.5 + 1.2 * np.sin(x * 3); o = O[i]; wv = np.sin(ph) * (.8 + .3 * np.sin(2 * x + 1)); en = .30 + .70 * np.sin(np.pi * np.clip(i / n * .94 + .03, 0, 1)) ** .5; tx = A([np.cos(x), np.sin(x), 0]); b = B[i] + A([0, 0, hz[i]]); G.append([b + o * (.034 * t + .012 * t * t + .015 * wv * t * t) * en + A([0, 0, 1]) * en * (.030 * t - .006 * t * t - .008 * wv * t * t) - tx * .006 * np.cos(ph) * t * t for t in v])
    K.add('collar', 'body', A(G), 'collar', chain(np.full((n + 1, 4), 1.55), ['chest', 'neck'], [(1.55, .03)]))
    for s, m in SIDE:   # eyes: white almonds lying in the sockets
        w, h = .0190, .0074; u = np.linspace(-1, 1, 7); G = []
        for x in u:
            top, bot = h * (1 - x * x) ** .75 * .62 + .0014 * x, -h * (1 - x * x) ** .6 * .62 + .0014 * x; col = []
            for k in (0, .5, 1):
                p = A([.0308 + x * w * .92, -.16, 1.7318 + mix(bot, top, k)])
                for _ in range(40): p = p + A([0, .85, 0]) * S.head(p[None])[0]
                col.append(p + A([.0, -.0014 - .0012 * (1 - x * x), 0]))
            G.append(col)
        K.add('eye_' + s, 'glow', A(G) * A([m, 1, 1]), 'eye', solid('head', (7, 3)), flip=m < 0)

# ---------------------------------------------------------------- cloak: a fan of seven ribs, inside and outside
CLOAK = {'C': [(0, .130, 1.515), (0, .29, 1.20), (0, .50, .88), (0, .76, .66), (0, 1.00, .53)], 'L1': [(.110, .122, 1.520), (.27, .31, 1.23), (.47, .52, .95), (.68, .72, .74), (.91, .88, .61)], 'L2': [(.210, .100, 1.525), (.49, .27, 1.36), (.80, .40, 1.18), (1.02, .51, .95), (1.20, .60, .76)], 'L3': [(.285, .055, 1.530), (.62, .17, 1.60), (1.02, .32, 1.63), (1.38, .42, 1.76), (1.65, .40, 2.16)]}
COLS = np.r_[np.linspace(0, 1, 10)[:-1] ** 1.35, 1 + np.arange(20) / 5, 6 - np.linspace(0, 1, 10)[::-1] ** 1.35]
def drape(x, v):
    """The soft folds of the wet cloth, running out from the shoulders: about -1 to 1."""
    y = x - 3; return (.75 * np.sin(TAU * (.92 * y + .12 * np.sin(2.1 * y)) + .9 * v * np.sign(y) + .6) + .35 * np.sin(TAU * 1.9 * y + 1.3 + 1.4 * v)) * sm(0, .35, v) * (.45 + .55 * v)
ORDER = ['R3', 'R2', 'R1', 'C', 'L1', 'L2', 'L3']
def inside(ribs):
    """For every rib and joint the direction the glowing inside faces, from the ribs beside it. ribs: name -> (5, 3)."""
    out = {}
    for i, n in enumerate(ORDER):
        a, b = ribs[ORDER[max(i - 1, 0)]], ribs[ORDER[min(i + 1, 6)]]; w = b - a; w[0] = w[1]; al = np.gradient(ribs[n], axis=0); m = np.cross(w, al); m = m / (np.linalg.norm(m, axis=1, keepdims=True) + 1e-9); out[n] = .5 * (m[:-1] + m[1:])
    return out
def cloak(K):
    ribs = {}
    for k, p in CLOAK.items():
        for s, m in ((('', 1.),) if k == 'C' else SIDE): n = 'C' if k == 'C' else s + k[1]; e = even(A(p) * A([m, 1, 1]), 5); ribs[n] = e; K.line([f'cloak_{n}_{c}' for c in 'abcd'], e, 'chest')
    order = ORDER; K.rolls = {f'cloak_{n}_{c}': r for n, m in inside({n: A(ribs[n]) for n in ORDER}).items() for c, r in zip('abcd', m)}; cols = COLS; nu = len(cols) - 1; nv = 12; v = np.linspace(0, 1, nv); Q = np.stack([catmull(ribs[n], v * 4) for n in order]); G = np.zeros((nu + 1, nv, 3)); T = np.zeros((nu + 1, nv)); X = np.zeros((nu + 1, nv))
    for i in range(nu + 1):
        x = cols[i]; fr = min(x, 6 - x); reach = -.075 * np.exp(-((fr - 1.0) / .38) ** 2) + 1 + .030 * np.sin(2.3 * (x - 3) + .9) + .018 * np.sin(6.1 * (x - 3)) if fr >= 1 else 1 - .11 * np.sin(np.pi * (1 - fr) ** 1.15) + .05 * (1 - fr) ** 3 + (.030 * np.sin(2.3 * (x - 3) + .9) + .018 * np.sin(6.1 * (x - 3))) * fr; T[i] = v * reach * 4; X[i] = x
        R = np.stack([catmull(ribs[n], np.minimum(T[i], 4)) + np.maximum(T[i] - 4, 0)[:, None] * (ribs[n][4] - ribs[n][3]) for n in order]); G[i] = [catmull(R[:, j], np.float64(x)) for j in range(nv)]
    E = G[:, -1].copy()
    for _ in range(14): E[4:-4] = .25 * E[3:-5] + .5 * E[4:-4] + .25 * E[5:-3]      # one long smooth hem, no corners
    G = G + (E - G[:, -1])[:, None] * (v ** 2)[None, :, None]
    def out(G): du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1); N = np.cross(dv, du); return N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9)
    N = out(G); G = G + N * (.055 * drape(X, v[None]) * np.minimum(np.minimum(X, 6 - X) * 1.5, 1))[..., None]; N = out(G)      # N looks to his front
    W = []; i0 = np.minimum(np.floor(X).astype(int), 5); f = sm(0, 1, X - i0)
    for c, n in enumerate(order): k = np.where(i0 == c, 1 - f, 0) + np.where(i0 + 1 == c, f, 0); W += times(chain(T, [f'cloak_{n}_{q}' for q in 'abcd'], soft=.9), k)
    hold = 1 - sm(0, .5, T); W = times(W, 1 - .6 * hold) + [('chest', .6 * hold * (np.abs(X - 3) < 1.6)), ('clavicle_L', .6 * hold * (X - 3 >= 1.6)), ('clavicle_R', .6 * hold * (X - 3 <= -1.6))]
    e = np.minimum(np.arange(nu + 1), nu - np.arange(nu + 1)); thick = (.0055 * np.minimum(e[:, None] / 1.5, 1) * np.minimum((11 - np.arange(12)) / 1.5, 1) + .0016)[..., None]
    K.add('cloak_in', 'glow', G + N * thick, 'cloak_in', W, toward=N); K.add('cloak_out', 'body', G - N * thick, 'cloak_out', W, toward=-N)
    for s, m in SIDE:   # filaments trail from under the cloak
        p = even(A([(.10, .13, 1.02), (.42, .55, .80), (.86, .80, .74), (1.25, .92, .50), (1.60, 1.16, .52)]) * A([m, 1, 1]), 3); K.line([f'filament_{s}_a', f'filament_{s}_b'], p, 'hips')
        for j in range(2):
            c = even(A([(.08 + .03 * j, .13, 1.03 - .05 * j), (.38, .60 - .1 * j, .84 - .12 * j), (.80 + .12 * j, .92 - .2 * j, .80 - .1 * j), (1.12 + .16 * j, 1.0 + .1 * j, .46 + .18 * j), (1.36 + .1 * j, 1.30 - .42 * j, .30 + .32 * j)]) * A([m, 1, 1]), 11)
            for _ in range(5): c[1:-1] = .25 * c[:-2] + .5 * c[1:-1] + .25 * c[2:]
            G2 = tube(c, np.linspace(.0100, .0035, 11), 3); K.add(f'filament{j}_{s}', 'body', G2, 'filament', chain(np.broadcast_to(np.linspace(0, 2, 11), G2.shape[:2]), ['hips', f'filament_{s}_a', f'filament_{s}_b'], [(.08, .08), (1, .5)]), True)

# ---------------------------------------------------------------- mantle: three continuous sheets with a rippling hem, like the skirt of a Spanish dancer sea slug
def back(a): return .5 - .5 * np.cos(a)
def wob(a, *t): return sum(k * np.sin(n * a + p) for n, k, p in t)
RIN = .12
LAYER = {   # hem radius, lift over the ground curve; big folds, lobes and ruffles as (count round him, height); how far the lobes reach out, how far the cloth meanders sideways, where the hem rolls over (angle, width)
    'A': dict(R=lambda a: .97 + .09 * back(a) + wob(a, (3, .05, .8), (5, .035, 2.1), (2, .025, 4.)), up=.0, n1=5, A1=.060, n2=15, A2=.070, n3=27, A3=.030, lo=.074, ov=.012, roll=((-.62, .30), (3.75, .30)), s=.3),
    'B': dict(R=lambda a: .67 + .09 * back(a) + wob(a, (2, .07, 2.4), (3, .05, .3), (5, .025, 1.)), up=.085, n1=4, A1=.045, n2=12, A2=.054, n3=21, A3=.025, lo=.060, ov=.010, roll=((4.9, .32),), s=1.7),
    'C': dict(R=lambda a: .42 + .04 * back(a) + wob(a, (3, .035, 1.9), (4, .025, .2)), up=.125, n1=3, A1=.018, n2=9, A2=.034, n3=14, A3=.017, lo=.044, ov=.006, roll=(), s=3.1)}
def ground(r): return .150 + .730 * (1 - np.clip((r - RIN) / .95, 0, 1) ** .87) ** 1.7
def waves(L, a):
    """Three wave lengths added together, phases and local strengths uneven, always closed round him: big folds, lobes on them, small ruffles."""
    q = LAYER[L]; s = q['s']; p1 = q['n1'] * a + .8 * np.sin(2 * a + s) + .5 * np.sin(3 * a + 2 * s); p2 = q['n2'] * a + 1.1 * np.sin(2 * a + 1.3 * s) + .50 * np.sin(5 * a + s) + .22 * np.sin(7 * a + 3 * s); p3 = q['n3'] * a + 1.4 * np.sin(3 * a + s) + .55 * np.sin(8 * a + 2 * s)
    return p1, p2, p3, 1 + wob(a, (2, .25, s), (5, .2, 2 * s)), np.clip(.95 + wob(a, (3, .30, 2 * s), (4, .24, s), (7, .16, 1.)), .45, 1.5), np.clip(.9 + wob(a, (4, .4, s), (9, .3, 2 * s)), .25, 1.6)
def shell(p): return np.sin(p) + .16 * np.cos(2 * p)      # outline of the lobes: broad round crests, round narrower valleys
def lobe(p): return (np.sqrt(np.sin(p / 2) ** 2 + .05) - .2236) / .4005 - 1      # -1..1: a round dome, then a soft narrow valley, like the rim of a shell
def growth(v): return v ** 2.2, sm(.22, 1, v) ** 1.35, sm(.62, 1.04, v) ** 1.3      # nothing near the waist, all of it at the hem
def rise(L, a, v):
    """How far the cloth stands above (+) or below (-) its middle surface."""
    q = LAYER[L]; p1, p2, p3, m1, m2, m3 = waves(L, a); g1, g2, g3 = growth(v); return q['A1'] * m1 * np.sin(p1) * g1 + q['A2'] * m2 * np.sin(p2) * g2 + q['A3'] * m3 * lobe(p3) * g3
def sheet(L, a, v):
    a, v = np.broadcast_arrays(np.asarray(a, float), np.asarray(v, float)); q = LAYER[L]; p1, p2, p3, m1, m2, m3 = waves(L, a); g1, g2, g3 = growth(v); R = q['R'](a); r0 = RIN + (R - RIN) * v ** 1.12; e = 1e-3; sl = (ground(r0 + e) - ground(r0 - e)) / (2 * e); nr = -sl / np.sqrt(1 + sl * sl); nz = 1 / np.sqrt(1 + sl * sl); z0 = ground(r0) + q['up'] * sm(0, .45, v) + .05 * v + .030 * g3
    D = rise(L, a, v); side = -q['ov'] * m2 * np.sin(2 * p2 + .3) * g2 ; r = r0 + nr * D + q['lo'] * (m2 * shell(p2 + .7) * g2 ** 1.8 + .40 * m1 * np.sin(p1 + .4) * g1 ** 1.3) + 1.25 * q['A3'] * m3 * lobe(p3) * g3; z = z0 + nz * D      # out as well as up and down
    for at, w in q['roll']: d = np.angle(np.exp(1j * (a - at))); k = np.exp(-(d / w) ** 2 * 1.4); t = np.clip((v - .60) / .40, 0, 1); th = 2.5 * k * t ** 1.3; r = r - .13 * k * (th - np.sin(th)) * 1.1; z = z + .13 * k * (1 - np.cos(th))      # rolls over like a scroll
    b = a + side / np.maximum(r0, .28); z = .014 + .03 * np.logaddexp(0, (z - .014) / .03); return np.stack([r * np.sin(b), -r * np.cos(b), z], -1)
def sheetN(L, a, v, h=1.5e-3):
    a, v = np.broadcast_arrays(np.asarray(a, float), np.asarray(v, float)); du = sheet(L, a + h, v) - sheet(L, a - h, v); dv = sheet(L, a, np.minimum(v + h, 1)) - sheet(L, a, np.maximum(v - h, 0)); N = np.cross(du, dv); N = N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-12); return N * (np.sign(N[..., 2].mean()) or 1)
def skirtW(a, t):
    a, t = np.broadcast_arrays(a, t); x = (-np.degrees(a) / 45) % 8; i = np.floor(x).astype(int) % 8; f = sm(0, 1, x - np.floor(x)); W = []
    for c in range(8): k = np.where(i == c, 1 - f, 0) + np.where((i + 1) % 8 == c, f, 0); W += times(chain(t, [f'skirt_{c + 1}_{q}' for q in 'abc'], soft=.8), k)
    h = .75 * (1 - sm(0, .7, t)); return times(W, 1 - h) + [('hips', h)]
def skirtT(P, a): r = np.hypot(P[..., 0], P[..., 1]); return 3 * np.clip((r - RIN) / (LAYER['A']['R'](a) - RIN), 0, 1) ** (1 / 1.12)
def mean(L, a, v, w=.24): return np.mean([sheet(L, a + d, v) for d in np.linspace(-w, w, 9)], 0)
ROWS = {'A': (40, (0, .28, .48), 6, (.48, .62, .74, .84, .92, .97, 1.)), 'B': (40, (0, .24, .44), 5, (.44, .62, .79, .92, 1.)), 'C': (25, (0, .24, .45), 4, (.45, .68, .87, 1.))}      # columns inside, rows inside, how many times more columns outside, rows outside
def skirt(K):
    for i in range(8):
        a = -np.radians(45 * i); p = A([mean('A', np.float64(a), np.float64(v)) for v in (0, 1 / 3, 2 / 3, 1)]); K.line([f'skirt_{i + 1}_{q}' for q in 'abc'], p, 'hips')
    for L, (n, vi, k, vo) in ROWS.items():
        name = 'skirt' + L; m = n * k; a = np.arange(m + 1) / m * TAU; v = np.linspace(0, 1, 11); P = sheet(L, a[:, None], v[None]); K.add(name, 'body', P, name, [('hips', np.ones(P.shape[:2]))], True, N=sheetN(L, a[:, None], v[None]), sheet=1, draw=False)      # whole sheet, only for light and paint
        for part, c, vv in (('in', n, A(vi)), ('out', m, A(vo))):
            b = np.arange(c + 1) / c * TAU; P = sheet(L, b[:, None], vv[None]); N = sheetN(L, b[:, None], vv[None])
            if part == 'out':      # its first row lies on the straight edges of the coarser part: no cracks
                j = np.arange(c + 1); lo = j // k * k; hi = np.minimum(lo + k, c); f = ((j - lo) / k)[:, None]; P[:, 0] = P[lo, 0] * (1 - f) + P[hi, 0] * f; N[:, 0] = N[lo, 0] * (1 - f) + N[hi, 0] * f
            T = 3 * np.broadcast_to(vv[None], P.shape[:2]) if L == 'A' else skirtT(sheet(L, b[:, None], vv[None]) if part == 'in' else P, b[:, None]); K.add(f'{name}_{part}', 'body', P, name, skirtW(b[:, None], T), True, N=N, sheet=1, vv=vv)

# ---------------------------------------------------------------- arms of an octopus: thick muscle at the root, over the mantle, curling at the tip
_T = []
def topz(x, y):
    """Highest cloth at a place: from a table in rings round him."""
    if not _T:
        G = np.zeros((360, 72)); a = np.linspace(0, TAU, 1080, endpoint=False)[:, None]; v = np.linspace(0, 1, 140)[None]
        for L in LAYER: P = sheet(L, a, v); np.maximum.at(G, (np.round(np.degrees(np.arctan2(P[..., 0], -P[..., 1]))).astype(int) % 360, np.minimum((np.hypot(P[..., 0], P[..., 1]) / .02).astype(int), 71)), P[..., 2])
        G = np.maximum.reduce([np.roll(G, k, 0) for k in (-2, -1, 0, 1, 2)]); _T.append(np.maximum(G, np.maximum(np.pad(G, ((0, 0), (1, 0)))[:, :-1], np.pad(G, ((0, 0), (0, 1)))[:, 1:])))
    r = np.hypot(x, y); return float(_T[0][int(round(np.degrees(np.arctan2(x, -y)))) % 360, min(int(r / .02), 71)])
# each one: where it leaves the hip, then (degrees sideways from there, distance from the middle), then the curl at the tip: turns (its sign says which way) and size
TENT = [(22.5, [(0, .25), (5, .42), (15, .62), (16, .84), (4, 1.04)], (-0.92, .125)),
        (-22.5, [(0, .25), (-5, .42), (-4, .62), (7, .80), (9, .98), (-2, 1.13)], (-0.80, .105)),
        (-67.5, [(0, .25), (8, .42), (17, .60), (12, .82), (-5, .98)], (1.00, .13)),
        (-112.5, [(0, .25), (-8, .42), (-14, .62), (-6, .84), (9, .98)], (-0.88, .12)),
        (-157.5, [(0, .25), (6, .42), (11, .62), (5, .84), (-3, 1.03)], (0.84, .115)),
        (157.5, [(0, .25), (-6, .42), (-11, .64), (-3, .82), (5, 1.00)], (-0.88, .12)),
        (112.5, [(0, .25), (-5, .42), (-12, .60), (-9, .78), (5, .95)], (0.96, .125)),
        (67.5, [(0, .25), (6, .42), (13, .60), (10, .80), (-4, .97)], (-0.96, .12))]
_P = []
def paths():
    """Middle line (dense) and radius of every arm: down from inside the waist, out over the mantle, over each other where they cross."""
    if _P: return _P
    n = 220; laid = []
    for i, (a0, pts, (turns, size)) in enumerate(TENT):
        a0 = np.radians(a0); q = [(a0, .062, 1.11), (a0, .084, 1.02), (a0, .118, .935), (a0, .172, .862)] + [(a0 + np.radians(d), x, None) for d, x in pts]; C = A([[x * np.sin(a), .012 - x * np.cos(a), 0 if z is None else z] for a, x, z in q]); m = len(C); C = catmull(C, np.linspace(0, m - 1, 900)); C[:, 2] = np.where(np.arange(900) / 899 * (m - 1) < 3, C[:, 2], .80)
        h = np.arctan2(*(C[-1, :2] - C[-20, :2])[::-1]); t = np.linspace(0, 1, 160); th = h + np.sign(turns) * TAU * abs(turns) * t ** 1.25; sp = size * TAU * abs(turns) * .62 / 160 * (1.35 - .95 * t); C = np.concatenate([C, np.c_[C[-1, :2] + np.cumsum(np.c_[np.cos(th), np.sin(th)] * sp[:, None], 0), np.full(160, .80)]])
        xy = even(C, n, 1200); s = np.linspace(0, 1, n); gx = np.exp(-(np.arange(-24, 25) / 8.) ** 2); gx /= gx.sum(); kx = (sm(.12, .20, s) * sm(1, .93, s))[:, None]; xy = xy * (1 - kx) + kx * np.stack([np.convolve(np.pad(xy[:, m], 24, mode='edge'), gx, 'valid') for m in range(3)], 1)
        rad = np.interp(s, [0, .05, .11, .20, .32, .48, .66, .84, .96, 1], [.034, .068, .088, .086, .073, .056, .038, .021, .010, .002]); rr = np.hypot(xy[:, 0], xy[:, 1]); z = np.zeros(n)
        for k in range(n): z[k] = topz(*xy[k, :2]) + rad[k] * .86 + .012 if rr[k] > .17 else 0
        free = np.interp(rr, [.06, .084, .118, .172, .25, .36], [1.11, 1.02, .935, .862, .775, .0]); z = np.maximum(z, np.where(rr < .37, free, 0))
        for c2, r2 in laid + [(np.c_[xy[:, :2], z], rad)]:     # climb over what already lies there, itself included
            own = len(c2) == n and np.allclose(c2[:, :2], xy[:, :2])
            for k in range(int(.22 * n), n):
                m = np.arange(n) < k - int(.22 * n) if own else np.arange(n) > int(.16 * n); d = np.hypot(c2[m, 0] - xy[k, 0], c2[m, 1] - xy[k, 1]); R = (r2[m] + rad[k]) * .92; h = d < R
                if h.any(): z[k] = max(z[k], (c2[m, 2][h] + np.sqrt(R[h] ** 2 - d[h] ** 2)).max())
        g = np.exp(-(np.arange(-48, 49) / 21.) ** 2); g /= g.sum(); zs = np.convolve(np.pad(z, 48, mode='edge'), g, 'valid'); keep = sm(.10, .20, s); z = np.maximum(zs * keep + z * (1 - keep), rad * .9); z += .10 * sm(.84, 1, s) ** 1.5; laid.append((np.c_[xy[:, :2], z], rad))
    _P.extend(laid); return _P
JOINTS = (0, .26, .49, .69, .86, 1.)      # shorter bones toward the tip, so it can curl
def tentacles(K):
    for i, (c, rad) in enumerate(paths()):
        ring = 40; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t0 = np.gradient(c, L, axis=0); t0 /= np.linalg.norm(t0, axis=1, keepdims=True); bend = np.linalg.norm(np.gradient(t0, L, axis=0), axis=1); bend = np.convolve(np.pad(bend, 6, mode='edge'), np.ones(13) / 13, 'valid'); jt = A(JOINTS) * L[-1]; cd = np.cumsum(1 + .16 * np.minimum(bend, 14) + .8 * np.exp(-((L[:, None] - jt[None, 1:-1]) / .085) ** 2).sum(1)); cd = (cd - cd[0]) / (cd[-1] - cd[0]); g = np.interp(np.linspace(0, 1, ring), cd, L)
        C = np.stack([np.interp(g, L, c[:, k]) for k in range(3)], 1); rr = np.interp(g, L, rad); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); a = np.radians(TENT[i][0]); out = A([np.sin(a), -np.cos(a), 0]); top = A([0, 0, 1.])[None] + out[None] * np.clip(-T[:, 2:3], 0, 1) * 1.6
        s = g / L[-1]; ro = np.radians(112) * np.sign(TENT[i][2][0]) * sm(.42, .74, s) + np.radians(20) * np.sin(s * 9 + i) * sm(.2, .4, s) * (1 - sm(.6, .75, s)); top = top - T * (top * T).sum(1, keepdims=True); top /= np.linalg.norm(top, axis=1, keepdims=True); top = top * np.cos(ro)[:, None] - np.cross(T, top) * np.sin(ro)[:, None]      # the arm rolls over toward the tip: the suckers look inward and up
        G = tube(C, rr, 8, flat=.94, top=top, shape=lambda a, j: 1 - .16 * np.clip(-np.sin(a), 0, 1) ** 2 * sm(4, 9, j)); names = [f'tent_{i + 1}_{q}' for q in 'abcde']; K.line(names, np.stack([np.interp(jt, L, c[:, k]) for k in range(3)], 1), 'hips'); hi = int((C[:, 2] > .80).sum()); d = waist(G[:, 2:hi + 3]); G[:, 2:hi + 3] = np.where((np.abs(d) < .05)[..., None] & (G[:, 2:hi + 3, 2:3] > .80), S.pull(waist, G[:, 2:hi + 3], 5, .014), G[:, 2:hi + 3])
        K.add(f'tent{i + 1}', 'body', G, f'tent{i % 2}', (lambda x: times(chain(x, names, soft=.95), sm(.30, 1.0, x)) + [('hips', 1 - sm(.30, 1.0, x))])(np.broadcast_to(np.interp(s, JOINTS, np.arange(6)), G.shape[:2])), True, hip=hi, vv=s)

# ---------------------------------------------------------------- trident: pressed deep-sea rock
GRIP = (S.WR + S.HAND * .075 + A([-.02, -.028, 0])) * MX
def trident(K):
    x, y = GRIP[:2]; z0, z1 = .02, 2.34; head = z1 - .62; rnd = R0(21); W = lambda G: solid('trident', G.shape[:2]); K.bone('trident', (x, y, GRIP[2]), (x, y, GRIP[2] + .5), 'root'); K.bone('trident_tip', (x, y, z1), (x, y, z1 + .12), 'trident')
    beds = [None]
    def slabs(c, r, seed, n, sides=7, fl=1., tilt=.12):
        """Layers pressed on each other: every slab keeps its width, then a step to the next."""
        q = R0(seed); c = even(c, 60); r = np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(r)), r); e = np.sort(np.r_[0, (np.arange(1, n) + q.uniform(-.28, .28, n - 1)) / n, 1]); pc, pr, k = [], [], []
        base = 1 + q.uniform(-.13, .13, sides + 1)
        for i in range(n):
            f = q.uniform(.84, 1.16); ch = base * (1 + q.uniform(-.09, .09, sides + 1)); ch[-1] = ch[0]
            for t in (e[i] + .004, e[i + 1] - .004): j = t * 59; pc.append([np.interp(j, np.arange(60), c[:, m]) for m in range(3)]); pr.append(np.interp(j, np.arange(60), r) * f); k.append(ch)
        pc, pr = A(pc), A(pr); beds[0] = np.clip(np.ravel([[(i + b0) / 12 + .006, (i + 1 + b0) / 12 - .006] for b0 in [min(seed % 5, 12 - n)] for i in range(n)]), 0, 1); return tube(pc, pr, sides, up=(0, 1, 0), flat=fl, shape=lambda a, i: A(k).T)
    P = lambda *q: A([[x + a, y + b, head + c] for a, b, c in q]); zz = np.linspace(z0, head + .02, 13); c = np.stack([x + .008 * np.sin(zz * 5), y + .007 * np.sin(zz * 7 + 1), zz], 1); G = slabs(c, A([.006, .021, .025, .022, .020, .022, .020, .021, .020, .024, .023, .028, .040]), 1, 11, 6); K.add('shaft', 'body', G, 'rock', W(G), True, flat=True, vv=beds[0])
    for n, c, r, sd, ns, fl in [('cross', P((-.225, 0, .10), (-.11, 0, .02), (0, 0, -.02), (.11, 0, .02), (.215, 0, .11)), [.034, .060, .078, .060, .034], 2, 7, .74), ('mid', P((0, 0, -.06), (.006, 0, .12), (-.006, 0, .30), (.008, 0, .60)), [.066, .072, .064, .050, .016], 3, 9, .70), ('left', P((-.190, 0, .05), (-.238, 0, .19), (-.224, 0, .34), (-.180, 0, .50)), [.052, .060, .050, .014], 4, 7, .72), ('right', P((.185, 0, .06), (.234, 0, .18), (.226, 0, .27), (.212, 0, .36)), [.052, .060, .052, .030], 5, 5, .72), ('knot', P((0, 0, -.16), (0, 0, -.09), (0, 0, .0)), [.036, .072, .064], 8, 3, .9)]: G = slabs(c, A(r), sd, ns, 7, fl); K.add('rock_' + n, 'body', G, 'rock', W(G), True, flat=True, vv=beds[0])
    q = R0(4)      # tube worms in clumps and a few limpets
    for i, (a, b, c0, n) in enumerate(((-.205, -.045, .13, 3), (.150, -.040, .045, 3), (.020, -.055, -.10, 2), (.245, .030, .20, 2))):
        for k in range(n): o = A([x + a + q.uniform(-.022, .022), y + b, head + c0 + q.uniform(-.02, .02)]); d = unit([q.uniform(-.5, .5), np.sign(b) * .9, q.uniform(.3, 1.1)]); h = q.uniform(.045, .085); G = tube(A([o - d * .02, o + d * h * .55, o + d * h + A([0, 0, .012])]), A([.0085, .0090, .0115]), 5); K.add(f'worm{i}{k}', 'body', G, 'shell', W(G), True)
    for i, (a, b, c0, r) in enumerate(((-.03, -.052, .20, .024), (.235, -.040, .115, .021), (-.235, -.040, .27, .019), (.012, -.032, -.24, .018))): o = A([x + a, y + b, head + c0]); d = A([0, -1., .25]); G = tube(A([o + A([0, .012, 0]), o + d * r * .35, o + d * r * .95]), A([1.15, .85, .08]) * r, 7); K.add(f'limpet{i}', 'body', G, 'shell', W(G), True)
    zig = A([0, .014, -.012, .013, -.008, .005, 0]); h = np.linspace(-.06, .47, 7); w = A([.005, .010, .011, .010, .008, .006, .001])
    for sg in (-1, 1): G = np.stack([np.stack([x + zig + k * w, np.full(7, y) + sg * A([.064, .066, .064, .062, .056, .047, .033]), head + h], 1) for k in (-1, 0, 1)]); G[1, :, 1] += sg * .003; K.add(f'seam{sg}', 'glow', G, 'seam', solid('trident', (3, 7)), flip=sg > 0)
def build(only=None):
    K = Kit()
    for f in (man, crown, cloak, skirt, tentacles, trident): f(K)
    return K
def normals(p):
    """Smooth normals of a grid, facing out of tubes; `toward` or the up side for sheets."""
    P = p['P']; Q = P
    if p['wrap']: Q = np.concatenate([P[-2:-1], P, P[1:2]], 0)
    du = np.gradient(Q, axis=0); dv = np.gradient(Q, axis=1)
    if p['wrap']: du, dv = du[1:-1], dv[1:-1]
    N = np.cross(du, dv); l = np.linalg.norm(N, axis=-1, keepdims=True); bad = l[..., 0] < 1e-10; N = N / np.maximum(l, 1e-10)
    if p['wrap'] and not p.get('sheet'): c = P[:-1].mean(0, keepdims=True); s = np.sign(((P - c) * N).sum(-1).mean()); N = N * (s or 1)
    elif p.get('sheet'): N = N * (np.sign(N[..., 2].mean()) or 1)
    elif p.get('toward') is not None: N = N * np.sign((N * p['toward']).sum(-1).mean())
    if p.get('hip'): h = p['hip'] + 3; k = np.clip((P[:, :h, 2:3] - .80) / .08, 0, 1); M = N[:, :h] * (1 - k) + S.grad(waist, P[:, :h]) * k; N[:, :h] = M / (np.linalg.norm(M, axis=-1, keepdims=True) + 1e-9)
    if bad.any(): N[bad] = np.roll(N, 1, 1)[bad]
    return N
def faces(p):
    """Quads as (u, v) corners, dropping collapsed ones, turned to agree with the normals."""
    P, N = p['P'], p['n']; n, m = P.shape[:2]; out = []
    for i in range(n - 1):
        for j in range(m - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; c = [P[a] for a in q]; g = np.cross(c[2] - c[0], c[3] - c[1])
            if np.linalg.norm(g) < 1e-9: continue
            back = g @ sum(N[a] for a in q) < 0
            if p.get('toward') is not None: out += [t[::-1] if back else t for t in ([q[0], q[1], q[2]], [q[0], q[2], q[3]])]   # both cloak skins split along the same diagonal
            else: out.append(q[::-1] if back else q)
    return out
