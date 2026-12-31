"""hadal_jelly.py - Hadal as a jellyfish swimming through the air: idle, glide, stance, attack1, attack2, stab, rip shroud_in, shroud_idle, shroud_glide, flare, dark (approved, in jelly3.blend) and ink, stunned, die, spawn, recall, fidget1, fidget2. Opens hadal.blend, never saves it. The older clips (hadal_anim.py) stay as they are; body, arms and trident are placed by the same code.
  look:  blender -b hadal.blend --python scripts/hadal_jelly.py -- look out.png glide 0,.1,.2 "az,el,dist,height;..." [size]
  check: ... -- check [names]          heights, bell widths, jumps, hands on the shaft, crossings, closed loops
  save:  ... -- save review/hadal_moves/jelly4.blend [names] [jelly3.blend]     the clips of the last file that are not in names come over untouched; then: blender -b jelly4.blend --python scripts/export_hadal_glb.py -- --out full.glb --fps 120, and scripts/hadal_glb_slim.py
One thing drives him: the PULSE of the bell (class Pulse): fill, squeeze, coast. Its number e(t) runs from -1 (narrow, long, hem curled under) over 0 (the bell as modelled) to 1 (a wide dome). Every joint reads it a little later than the
one before it (LAG), so the wave runs waist > hem. The bell also hangs behind the turning hips and in the water that streams past. Tentacles and feelers have no goal at all: 22 beads on a string, dragged by the water (his own way through it,
the jet of the bell, slow eddies), held out by the bell. The cloak chases key shapes on springs. Bones are scaled: bell and tentacles evenly along the chain, torso and trident along the bone, the striking arm evenly (the hand lies across it and would be sheared), and taken back at the next one."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, os, re, time, hashlib, numpy as np, hadal_parts as H, hadal_poses as Q, hadal_story_poses as T, hadal_anim as M
from mathutils import Vector, Quaternion, Matrix
from hadal_sdf import unit, A
from hadal_parts import sm
from hadal_anim import spear, ch, pol, vec, wave, V3, TAU, SPEED, S0, place, frame, capsules, push, supple, fix, turnto, SK, CK, TN, FL
FPS, SUB = 60, 4; CH = {'skirt': SK, 'cloak': CK, 'tent': TN, 'fil': FL}; nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
# ================================================================ the body, with scale
class Body(M.Body):
    """As in hadal_anim, but bones have a size, and an arm that cannot reach its hand gets longer instead of letting go."""
    sc = {}; pre = {}; far = 1.; farL = 1.
    def one(s, n): B = Matrix.LocRotScale(Vector(s.loc.get(n, (0, 0, 0))), s.q.get(n, Quaternion()), Vector(s.sc[n]) if n in s.sc else None); p = s.par[n]; s.M[n] = (s.L[n] if p is None else s.M[p] @ s.L[n]) @ B
    def clear(s): s.q = {}; s.loc = {}; s.sc = dict(s.pre); s.solve()
    def reach(s, side, hand, pole, palm=None, fingers=0., point=None):
        u, h = 'upperarm_' + side, 'hand_' + side; [s.sc.pop(n, None) for n in (u, h)]; s.sub(u); l = s.b[u].length + s.b['forearm_' + side].length + s.b['forearm_twist_' + side].length; k = float(np.clip(np.linalg.norm(A(hand) - A(s.head(u))) / (l * .992), 1, s.far if side == 'R' else s.farL))
        if k <= 1.001: return super().reach(side, hand, pole, palm, fingers, point)
        s.sc[u] = (k,) * 3; s.sc[h] = (1 / k,) * 3; L0 = s.b; s.b = {**{n: b for n, b in L0.items()}, **{n + side: Long(L0[n + side], k) for n in ('upperarm_', 'forearm_', 'forearm_twist_')}}
        try: super().reach(side, hand, pole, palm, fingers, point)
        finally: s.b = L0
class Long:
    """A bone that says it is k times as long."""
    def __init__(s, b, k): s.length = b.length * k; s.matrix_local = b.matrix_local
def body(p, c, t):
    """Body, trident and hands of clip c at time t. tall: the torso's length, sharp: the trident's, arm: how far an arm may stretch."""
    k = float(c['tall'](t)[0]); w = k ** -.45; j = float(c['sharp'](t)[0]); p.pre = {'spine_1': (w, k, w), 'chest': (1 / w, 1 / k, 1 / w), 'trident': (1 + (j - 1) * .3, j, 1 + (j - 1) * .3)}; p.far = float(c['arm'](t)[0]); p.farL = float(c['armL'](t)[0]); anchored(p, c, t) if 'staff' in c else place(p, c, t); flung(p, c, t) if 'flung' in c else None; return whirled(p, c, t) if 'whirl' in c else p
def flung(p, c, t):
    """The lance has left his hand. flung(t): (how much, (degrees round, up) it points, where its grip is, roll); the empty right hand opens and points along pointR, its palm toward palmR."""
    k, ax, at, roll = c['flung'](t)
    if k <= 0: return p
    a0 = nrm(A(p.M['trident'].to_3x3() @ Vector((0, 1, 0)))); o0 = A(p.head('trident')); tR = float(c['gripR'](t)[0]); w, d, pl = p.shaft('R', tR, c['awayR'](t)); q = min(1., k * 1.5); [p.q.pop(n, None) for n in p.names if n.endswith('_R') and n.startswith(('finger', 'thumb'))]; p.sub('hand_R'); p.reach('R', w, w + vec(c['poleR'](t)), nrm(A(pl) * (1 - q) + nrm(A(c['palmR'](t))) * q), .80 * (1 - q) + float(c['fistR'](t)[0]) * q, nrm(A(d) * (1 - q) + nrm(A(c['pointR'](t))) * q))
    a = nrm(A(Quaternion().slerp(V3(a0).rotation_difference(V3(vec(ax))), k) @ V3(a0))); spear(p, o0 * (1 - k) + A(at, float) * k, a, float(c['roll'](t)[0]) * (1 - k) + roll * k); return p
def whirled(p, c, t):
    """The lance turns flat round his fist by whirl(t) degrees, while arm and hand stay as they are: it runs through his fingers, or the forearm would wind up like a rope. Begins and ends at whole turns."""
    w = np.radians(float(c['whirl'](t)[0]) % 360)
    if min(w, TAU - w) < 1e-4: return p
    ax = nrm(A(p.M['trident'].to_3x3() @ Vector((0, 1, 0)))); tR = float(c['gripR'](t)[0]); hold = A(p.head('trident')) + ax * tR; a = A([ax[0] * np.cos(w) - ax[1] * np.sin(w), ax[0] * np.sin(w) + ax[1] * np.cos(w), ax[2]]); spear(p, hold - a * tR, a, float(c['roll'](t)[0])); return p
def anchored(p, c, t):
    """The lance stands at a place in the world while he moves round it. staff(t): (how much, (degrees round, up) it points, where its point is); palm(t): (how much, where the left hand lies). Placed twice: first to see where his shoulders are."""
    k, ax, tip = c['staff'](t); kL, at = c['palm'](t) if 'palm' in c else (0, None); keep = dict(p.sgn), dict(p.tw); place(p, c, t)
    if k <= 0 and kL <= 0: return p
    d = {**c}; st = lambda v: (lambda t, v=A(v, float): v)
    if k > 0: g = lambda n: c[n](t); sR = A(p.head('upperarm_R')); a0 = vec(g('axis')[:2]); o0 = sR + vec(g('handR')) - a0 * g('gripR')[0]; a1 = vec(ax); a = nrm(A(Quaternion().slerp(V3(a0).rotation_difference(V3(a1)), k) @ V3(a0))); o = o0 * (1 - k) + (A(tip, float) - a1 * 1.5) * k; q = pol(a); d.update(axis=st(q[:2]), handR=st(pol(o + a * g('gripR')[0] - sR)))
    if kL > 0: sL = A(p.head('upperarm_L')); d['handL'] = st(pol(vec(c['handL'](t)) * (1 - kL) + (A(at, float) - sL) * kL))
    p.sgn, p.tw = keep; return place(p, d, t)
# ================================================================ THE PULSE
class Pulse:
    """e(t) of the bell. beats: (t0, strength, fill, squeeze): from t0 on the bell fills for `fill` seconds up to `strength`, then snaps shut in `squeeze` seconds and coasts. rest: what it comes back to while it coasts. T: length of a loop."""
    def __init__(s, *beats, rest=-.40, T=None, shut=1., extra=()):
        s.T, s.beats = T, beats; k = []
        for t0, st, fill, sq in beats: k += [(t0, rest, 'f'), (t0 + fill, st, 'f'), (t0 + fill + sq, -shut * min(1, st + .15), 'h'), *([] if extra else [(t0 + fill + sq + .10, -shut * min(1, st + .15), 'f')])]
        k += list(extra)
        if T: k = [(a + d, *b) for d in (-T, 0, T) for a, *b in k]
        s.k = sorted(k, key=lambda q: q[0]); s.f = ch(*s.k)
    def __call__(s, t): return float(s.f((t % s.T) if s.T else t)[0])
    def rate(s, t, h=.01): return (s(t + h) - s(t - h)) / (2 * h)
    def push(s, t, late=.03, soft=.10):
        """How hard the bell throws water back, 0..1, smoothed over `soft` seconds."""
        q = np.linspace(-1.5, 1.5, 9); w = np.exp(-q * q); return float(sum(a * max(0, -s.rate(t - late + x * soft / 1.5, .02)) for a, x in zip(w, q)) / w.sum()) * .12
LAG = A([0, .035, .075, .115])                            # seconds each joint of a rib is behind the waist
#            down the rib: a, b, c (degrees from the bell's axis outward); size of the chain
SHAPE = [(-1.0, (17, 13, -14), 1.10), (-.45, (27, 26, 14), 1.08), (0., (37, 50, 62), 1.0), (.55, (62, 58, 40), 1.12), (1.0, (84, 60, 14), 1.28), (1.35, (90, 68, 22), 1.36)]
_e = A([x[0] for x in SHAPE]); _a = A([x[1] for x in SHAPE]); _s = A([x[2] for x in SHAPE])
def rib(e): return A([np.interp(e[j], _e, _a[:, j]) for j in range(3)]), float(np.interp(e[1], _e, _s))
AZ = np.radians(A([0, -45, -90, -135, 180, 135, 90, 45], float)); RAD = np.stack([np.sin(AZ), -np.cos(AZ), 0 * AZ], 1); TAN = np.stack([np.cos(AZ), np.sin(AZ), 0 * AZ], 1)      # ribs round him, 0 = front, positive = his left
PULL = A([.045, .13, .26])                                # how far each piece of a rib is bent by a stream of 1 m/s
FLOOR = (.66, .58, .54)
DRY = A([0., 0., 0.])
def sea(c, t): return A(c['sea'](t), float) if 'sea' in c else DRY      # how far the cushion of water over the ground has gone down, for bell, tentacles, cloak: all the way when he goes through the ground, nearly when he lies on it
SPARE = (.13, .20, .27)      # how far the joints of a rib stay from the planted lance: the petals reach further than their bones
def spared(X, c, t):
    """The bell keeps off a lance that stands in the ground: on that side it is pressed in and hangs steeper, to the left and right of it it is free."""
    k, ax, tip = c['staff'](t) if 'staff' in c else (0, None, None)
    if k <= 0: return X
    k = min(1., 3 * k); a, tip = vec(ax), A(tip, float); C = X[:, 0].mean(0); Y = X.copy()
    for j in range(1, 4):
        q = tip + a * ((X[:, j, 2] - tip[2]) / a[2])[:, None]; u = q[:, :2] - C[:2]; d = np.linalg.norm(u, axis=1); u = u / d[:, None]; r = Y[:, j - 1, :2] + X[:, j, :2] - X[:, j - 1, :2] - C[:2]; al = (r * u).sum(1); la = r[:, 0] * u[:, 1] - r[:, 1] * u[:, 0]; o = al - (d - SPARE[j - 1] - c.get('spare', 0.) * j / 3 - .16 * np.clip((.95 - X[:, j, 2]) / .35, 0, 1) + c.get('beside', 1.3) * la * la); o = .5 * (o + np.sqrt(o * o + .0025)) * k
        h = C[:2] + r - u * o[:, None] - Y[:, j - 1, :2]; l = np.linalg.norm(X[:, j] - X[:, j - 1], axis=1); n = np.linalg.norm(h, axis=1); h = h * np.minimum(1, l * .999 / (n + 1e-9))[:, None]; up = X[:, j, 2] - X[:, j - 1, 2]; low = np.sqrt(np.maximum(l * l - (h ** 2).sum(1), 0)); z = np.where(o > .03, -low, np.where(up > 0, low, -low)); m = np.clip(o / .06, 0, 1); z = up * (1 - m) + z * m; Y[:, j] = np.concatenate([Y[:, j - 1, :2] + h, (Y[:, j - 1, 2] + z)[:, None]], 1)
    return Y
class Stage:
    """Everything of a clip that the loose parts need: the body in every frame, read at any time between."""
    def __init__(s, p, c):
        s.c = c; s.T = c['length']; s.loop = c['loop']; s.N = round(s.T * FPS); s.B = []; p.sgn = {}; p.tw = {}
        for i in range(s.N + 1):
            body(p, c, i / FPS); s.B.append(dict(hips=frame(p, 'hips'), chest=frame(p, 'chest'), caps=capsules(p), q=p.F('hips').to_quaternion(), qc=p.F('chest').to_quaternion(), **{g: A([A(p.head(x[0])) for x in q]) for g, q in CH.items()}))
        s.len = {g: A([[p.b[n].length for n in x] for x in q]) for g, q in CH.items()}; s.cloak = [s.shapes(p, i / FPS) for i in range(s.N + 1)]
    def shapes(s, p, t):
        """The cloak's goal at time t, from its keys on the resting body."""
        k = s.c['cloak']; i = max(0, min(len(k) - 2, int(np.searchsorted([x[0] for x in k], t, 'right')) - 1)); a, b = k[i], k[min(i + 1, len(k) - 1)]; f = 0. if a is b else float(np.clip((t - a[0]) / max(b[0] - a[0], 1e-6), 0, 1)); f = f * f * (3 - 2 * f); F = [s.B[round(t * FPS)][n] for n in ('hips', 'chest')]
        def at(v): w = float(sm(.9, 1.4, v[2])); return (F[0][0] @ v + F[0][1]) * (1 - w) + (F[1][0] @ v + F[1][1]) * w
        def lay(key):
            _, W, drag, swirl = key; out = np.zeros((7, 5, 3)); hx = F[1][0] @ A([0, 0, 1.3]) + F[1][1]
            for m, n in enumerate(H.ORDER):
                q = W.get(n) or W.get(n[-1] if n != 'C' else 'C'); g = A([-1 if n[0] == 'R' and n not in W else 1, 1, 1])
                for j, x in enumerate(q): u = ((j + 1) / 4) ** 1.6; y = (at(A(x) * g) if '@' not in W else A(x) * g + A([*(F[1][0] @ A([0, 0, 1.5]) + F[1][1])[:2], 0])) + A(drag) * u; an = np.radians(swirl) * u; d = y - hx; y = hx + A([d[0] * np.cos(an) - d[1] * np.sin(an), d[0] * np.sin(an) + d[1] * np.cos(an), d[2]]); out[m, j + 1] = y
            return out
        X = lay(a) * (1 - f) + lay(b) * f; X[:, 0] = s.B[round(t * FPS)]['cloak']; return X
    def idx(s, t):
        if s.loop: t = t % s.T
        x = min(max(t * FPS, 0), s.N); i = min(int(x), s.N - 1); return i, x - i
    def at(s, k, t):
        i, f = s.idx(t); a, b = s.B[i][k], s.B[i + 1][k]
        if k in ('hips', 'chest'): return a[0] * (1 - f) + b[0] * f, a[1] * (1 - f) + b[1] * f
        if k in ('q', 'qc'): return a.slerp(b, f)
        return a * (1 - f) + b * f
    def turn(s, t): return A(s.at('q', t).to_matrix())
    def speed(s, t, h=.02):
        """The water that streams past the bell, seen from him: the stream of the clip less his own way."""
        w = lambda t: s.at('hips', t)[0] @ A([0, 0, .7]) + s.at('hips', t)[1]
        if s.loop: v = (w(t + h) - w(t - h)) / (2 * h)
        else: a, b = max(t - 2 * h, 0), max(t, h); v = (w(b) - w(a)) / (b - a) * (1 if t > 0 else 0)
        return A(s.c['stream'](t)) - v
    def bell(s, t):
        """Joints of the eight ribs in the world at time t, and the size of the chains."""
        pu = s.c['pulse']; root = s.at('skirt', t); X = [root]; q = s.c.get('lag', 1.); LG = LAG * q; e = A([pu(t - x) for x in LG[1:]]); ang, size = rib(e); ang = ang + A(s.c['bud'](t)) if 'bud' in s.c else ang; sw = np.radians(s.c['swirl'](t)[0]); rip = s.c.get('ripple', .06); L = s.len['skirt']
        for j in range(3):
            R = s.turn(t - LG[j + 1] * 1.1); az = sw * (j + 1) / 3; rad = RAD * np.cos(az) + TAN * np.sin(az); v = np.stack([s.speed(t - LG[j + 1] * k) for k in (.4, .8, 1.2)]).mean(0); n = np.linalg.norm(v); v = v / (1 + n / 7)
            wob = 1 + rip * (j + 1) * np.cos(AZ * 4 + .6) * .5 + rip * (j + 1) * np.sin(AZ * 2 - TAU * t / s.T + 1) * .5; th = np.radians((ang[j] + (A(s.c['sag'](t))[:, j] if 'sag' in s.c else 0)) * wob * (1 - A(s.c.get('ease', (0,) * 8)) * max(0, pu(t - .04)) * (j < 2))); d = rad * np.sin(th)[:, None] - A([0, 0, 1.]) * np.cos(th)[:, None]; d = nrm(d @ R.T + v * PULL[j] * s.c.get('pull', 1.)); d = nrm(d * (1 - (dw := s.c['drape'](t)[0][j])) + s.c['drape'](t)[1][:, j] * dw) if 'drape' in s.c else d; l = L[:, j:j + 1] * size; low = FLOOR[j] - sea(s.c, t)[0] - X[-1][:, 2:3]; z = d[:, 2:3] * l; q = z - low; up = low + .5 * (q + np.sqrt(q * q + .006)); rw = rad @ R.T; hz = d[:, :2] + rw[:, :2] * np.minimum(1, (up - z) / l * 2.5) * s.c.get('splay', 1.); z = np.clip(up, -l * .999, l * s.c.get('steep', .8)); hz = nrm(hz) * np.sqrt(np.maximum(l * l - z * z, 1e-6)); X.append(X[-1] + (d * l if 'steep' in s.c and s.c['sea'](t)[0] > 1.9 else np.c_[hz, z]))      # a cushion of water over the ground bends it
        return spared(np.stack(X, 1), s.c, t), size
# ================================================================ tentacles and feelers: beads in the water
NB = 22; GROW = A([1.0, 1.14, 1.32, 1.48, 1.55]) * A([[1, .90, .76, .62, .52]] * 2 + [[1, .97, .92, .86, .80]] + [[1, 1, 1, 1, 1]] * 4 + [[1, .97, .92, .86, .80]]); GROWF = A([1., 1.])      # tentacles in the water are longer than on the resting model, most at the ends; the two in front short, so the bell covers them
def beads(st): Lt = (st.len['tent'] * GROW).sum(1); Lf = (st.len['fil'] * GROWF).sum(1); return np.r_[Lt * 1.24, Lf] * 1.02 / (NB - 1)
def rings(X):
    """The bell as rings: middle, axis and the eight radii at each joint."""
    C = X.mean(0); a = nrm(np.gradient(C, axis=0)); r = X - C[None]; r = r - (r * a[None]).sum(2, keepdims=True) * a[None]; return C, a, r
def hold(P, X, fat, only, cap=9.):
    """Beads inside the bell are pushed out through its wall."""
    C, a, r = rings(X); Y = P[only].reshape(-1, 3); best = np.full(len(Y), 1e9); out = np.zeros_like(Y)
    for j in range(3):
        ab = C[j + 1] - C[j]; u = (Y - C[j]) @ ab / (ab @ ab); ok = (u > (-.35 if j == 0 else -.02)) & (u < (1.0 if j == 2 else 1.02)); u = u.clip(0, 1); c = C[j] + u[:, None] * ab; ax = nrm(ab); d = Y - c; d = d - (d @ ax)[:, None] * ax; D = np.linalg.norm(d, axis=1); w = d / (D[:, None] + 1e-9)
        R = r[None, :, j] * (1 - u[:, None, None]) + r[None, :, j + 1] * u[:, None, None]; l = np.linalg.norm(R, axis=2); cs = (R * w[:, None]).sum(2) / (l + 1e-9); k = np.maximum(cs, 0) ** 6; rr = (k * l).sum(1) / (k.sum(1) + 1e-9) + fat; e = np.where(ok, np.maximum(rr - D, 0), 0); new = w * e[:, None]; take = ok & (e > 0) & (e < best); out[take] = new[take]; best[take] = e[take]
    out = out * np.minimum(1, cap / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9)); P[only] = P[only] + (out * .7).reshape(P[only].shape); return P
OWN = A([.1, .1, .6, .9, 1, 1, .9, .6])[:, None, None]      # the two in front may swing back under the bell: hanging before it they read as legs
def water(st, sub=SUB, X0=None, warm=None):
    """Plays the loose strings through the clip: returns for every frame the joints of tentacles and feelers."""
    c = st.c; pu = c['pulse']; l = beads(st)[:, None, None]; n = 10; dt = 1 / FPS / sub; steps = st.N * sub; warm = (steps * max(3, round(4 / st.T)) if st.loop else round(.9 / dt)) if warm is None else warm; u = np.linspace(0, 1, NB)[None, :, None]; out = []; T0 = st.T if st.loop else 1.1
    ph = A([0, 2.1, 4.0, 5.6, 1.2, 3.1, 4.9, .7, 2.6, 5.2]); fl = np.r_[np.zeros(8), np.ones(2)][:, None, None]; az = np.radians(A([22.5, -22.5, -67.5, -112.5, -157.5, 157.5, 112.5, 67.5, 130, -130])); rad = np.stack([np.sin(az), -np.cos(az), 0 * az], 1); P = V = None
    def root(t): return np.concatenate([st.at('tent', t), st.at('fil', t)])
    for k in range(-warm, steps + 1):
        t = k * dt if not st.loop else (k % steps) * dt; tt = max(t, 0) if not st.loop else t; r = root(tt); B, size = st.bell(tt); Ro = st.turn(tt); out1 = rad @ Ro.T; ax = Ro @ A([0, 0, -1.]); C, axr, _ = rings(B)
        if P is None: P = X0[0].copy() if X0 else r[:, None] + (out1[:, None] * .35 + ax * .9) * l * np.arange(NB)[None, :, None]; V = X0[1].copy() if X0 else 0 * P
        # what the water does at every bead
        U = np.zeros_like(P) + A(c['stream'](tt)); fw = np.clip(-out1[:8, 1] * 1.5, 0, 1)[:, None, None] if c.get('wound') else None      # wound round, other tentacles come to the front than when he looks ahead
        if fw is None: U[:2] += Ro @ A([0, 1., 0]) * c.get('front', .55) * np.minimum(u * 3, 1)
        else: U[:8] += A([0, 1., 0]) * c.get('front', .9) * fw * np.minimum(u * 3, 1)
        sw_ = A(c['strew'](tt))[:, None] if 'strew' in c else None; U[:8] += 0. if sw_ is None else sw_ * np.minimum(u * 3, 1) + np.cross(A([0, 0, 1.]), sw_) * A(c['coil'])[:, None, None] * u ** 2
        dry = sea(c, tt)[1]; U[..., 2] -= c.get('sink', .95) * (1 - .55 * fl[..., 0]); low = np.clip((c.get('cushion', .85) - dry - P[..., 2]) / .30, 0, 1); U[..., 2] += low * 1.12 * (np.abs(U[..., 2]) + .15); U[..., 1] += low * .15; J = pu.push(tt); e = pu(tt - .1); fill = max(0, pu.rate(tt - .06, .03)); d = P - C[3]; along = d @ axr[3]; side = d - along[..., None] * axr[3]; near = np.exp(-(np.maximum(-along, 0) / .9) ** 2 - (np.maximum(along - .2, 0) / 1.0) ** 2)
        U += ax * (J * c.get('jet', 2.6) * near)[..., None]; U += out1[:, None] * (min(fill, 3) * .16 * near * (1 - fl[..., 0]))[..., None]; U -= nrm(side) * (J * 2.0 * near * np.minimum(np.linalg.norm(side, axis=2) / .4, 1))[..., None]
        if 'spray' in c: a_, b_ = c['spray'](tt)[:2]; U += (nrm(side + ax * 1e-6) * a_ - ax * b_) * np.minimum(u * 3, 1) * (1 - .5 * fl)      # a burst throws them out (a) and up (b)
        # while the bell is shut they gather in one stream; then the slow eddies
        U -= nrm(side) * (c.get('gather', .35) * max(0, -e) * np.exp(-(np.minimum(along + 1.1, 0) / .5) ** 2) * np.minimum(np.linalg.norm(side, axis=2) / .5, 1))[..., None]; s = u * 7.0; ed = c.get('eddy', .34) * (.25 + u); sd = np.cross(out1, ax); U += sd[:, None] * ed * np.sin(TAU * t / T0 * c.get('rounds', 1) - s + ph[:, None, None]) + out1[:, None] * ed * .7 * np.sin(TAU * t / T0 * c.get('rounds', 1) - s * .8 + 1.7 * ph[:, None, None] + 1)
        tang = nrm(np.gradient(P, axis=1)); D = U - V; Dt = (D * tang).sum(2, keepdims=True) * tang; dr = c['drag'](tt)[0]; V = V + (D - Dt) * min(1, 13 * dt * dr) + Dt * min(1, 5 * dt * dr); Y = P + V * dt; Y[:, 0] = r
        ws = st.speed(tt); ws = ws / (1 + np.linalg.norm(ws) / 8); d0 = nrm(out1 * .55 + ax * .78 + ws * .14); Y[:, 1] = r + d0 * l[:, 0]
        for it in range(5):
            m = (Y[:, :-2] + Y[:, 2:]) / 2 - Y[:, 1:-1]; q = np.linalg.norm(m, axis=2, keepdims=True) / l; Y[:, 2:-1] += m[:, 1:] * np.clip(.02 + q[:, 1:] * .55, 0, .4) * (1 - u[:, 2:-1] * .3)      # smooth, never a knee
            Y = Y if c.get('inside') else hold(Y, B, .045, slice(0, 8), .012); g = Y[:8, :9] - r[:8, None]; o8 = out1[:8, None]; Y[:8, :9] += o8 * np.maximum(.02 * np.arange(9)[None, :, None] - (g * o8).sum(2, keepdims=True), 0) * .8 * (OWN if fw is None else 1 - .9 * fw) * c.get('own', lambda t: 1.)(tt) + ax * np.maximum(.03 * np.arange(9)[None, :, None] - (g @ ax)[..., None], 0) * .8; Y[:, :2, :] = np.stack([r, r + d0 * l[:, 0]], 1)
            g = Y[:8, None] - Y[None, :8]; dd = np.linalg.norm(g, axis=3, keepdims=True); eye = np.eye(8)[:, :, None, None]; Y[:8] += (g / (dd + 1e-9) * np.maximum(.13 * np.minimum(u[None] * 3, 1) - dd, 0) * (1 - eye) * .25).sum(1); Y[..., 2] = np.maximum(Y[..., 2], .26 - dry)
            tk = c['tuck'](tt) if 'tuck' in c else 0.
            if np.max(tk) > 0: tk = tk if np.ndim(tk) == 0 else A(tk)[:, None, None]; n_ = list(c.get('tucked', (0, 1))); h = C[0] * .5 + C[1] * .5 + (r[n_] - C[0]) * .5; q = h[:, None] + (nrm(ax + A([0, c.get('astern', 0.), 0])) + out1[n_, None] * c.get('fan', 0)) * (np.arange(NB - 2)[None, :, None] * l[n_]) + out1[n_, None] * .05; q[..., 2] = np.maximum(q[..., 2], .30 - dry) if c.get('inside') else q[..., 2]; Y[n_, 2:] += (q - Y[n_, 2:]) * .5 * tk      # the front pair kept up inside the bell
            if 'slow' in c: v = Y - P; q = np.linalg.norm(v, axis=2, keepdims=True); Y = P + v * np.minimum(1, c['slow'](tt) * dt / (q + 1e-9)); Y[:, 0] = r      # nothing whips round in a slow move
            if 'curls' in c:      # laid down one by one, each in its own curl: (weight, first direction, how far it turns, height)
                wc, a0, tr, hg = c['curls'](tt)
                if wc > 0: a = np.radians(A(a0)[:, None] + A(tr)[:, None] * u[0, 1:, 0] ** 1.3); q = r[:8, None] * [1, 1, 0] + np.cumsum(np.stack([np.sin(a), -np.cos(a), 0 * a], 2) * l[:8], 1); h_ = A(hg)[:, None]; q[..., 2] = np.maximum(h_, r[:8, 2:3] + (h_ - r[:8, 2:3]) * np.minimum(1, u[0, 1:, 0] * 2.2)); Y[:8, 1:] += (q - Y[:8, 1:]) * .5 * wc
            for j in range(1, NB): v = Y[:, j] - Y[:, j - 1]; L_ = np.linalg.norm(v, axis=1, keepdims=True) + 1e-9; Y[:, j] = Y[:, j - 1] + v / L_ * l[:, 0]
        V = (Y - P) / dt * .998; sp = np.linalg.norm(V, axis=2, keepdims=True); V = V * np.minimum(1, 20 / (sp + 1e-9)); P = Y
        if k >= 0 and k % sub == 0: out.append(P.copy())
    if st.loop:
        N = st.N; e = out[-1] - out[0]; out = [x - e * (i / N) for i, x in enumerate(out)]
    return out, (P, V)
def long(pu, t): e = pu(t - .10); return 1 + .16 * max(0, -e) + .16 * max(0, e)      # thrown out long by the squeeze, hanging long under the full bell
def string(X, L):
    """Joints along strings of beads: each the length of its bone after the last. X: (n, beads, 3), L: (n, bones)."""
    n, m, _ = X.shape; out = np.zeros((n, L.shape[1] + 1, 3)); out[:, 0] = X[:, 0]
    for i in range(n):
        F = np.stack([np.interp(np.linspace(0, m - 1, 160), np.arange(m), X[i, :, k]) for k in range(3)], 1); a = 0
        for j in range(L.shape[1]):
            c = out[i, j]; d = np.linalg.norm(F[a:] - c, axis=1); w = np.nonzero(d >= L[i, j])[0]
            if len(w): a = min(a + max(w[0], 1), len(F) - 1); q = F[a]
            else: q = c + unit(F[-1] - F[-14]) + unit(F[-1] - c + 1e-6) * min(1, np.linalg.norm(F[-1] - c) / L[i, j]); a = len(F) - 2
            out[i, j + 1] = c + unit(q - c) * L[i, j]
    return out
# ================================================================ the cloak: springs after key shapes, outside body and bell
HZ = A([0, 8, 5.4, 4.2, 3.4])
def cloth(st, sub=SUB, X0=None):
    L = st.len['cloak']; dt = 1 / FPS / sub; steps = st.N * sub; loop = st.loop; warm = steps * 2 if loop else 0; X = V = old = None; out = []; T0 = st.T if loop else 1.1; j = np.arange(5)[None, :, None]; am = st.c.get('flutter', .03)
    def goal(t):
        i, f = st.idx(t); G = st.cloak[i] * (1 - f) + st.cloak[i + 1] * f; up = st.at('chest', t)[0] @ A([0, 1., .25]); G = G + up * (st.c.get('lift', 0) * max(0, st.c['pulse'](t - .04)) * (j / 4) ** 1.2); n = np.cross(nrm(np.gradient(G, axis=1)), nrm(np.gradient(G, axis=0))); return G + n * am * (j / 4) ** 1.3 * np.sin(TAU * t / T0 * st.c.get('rounds', 1) - j * 1.3 + np.arange(7)[:, None, None] * .35)
    for k in range(-warm, steps + 1):
        t = ((k % steps) if loop else k) * dt; i, f = st.idx(t); G = goal(t); r = st.at('cloak', t); caps = st.B[i]['caps'] if f < .5 else st.B[i + 1]['caps']
        if X is None: X = fix(G if X0 is None else X0, L, r); V = 0 * X; old = G
        else:
            q = st.c['quick'](t)[0]; w = TAU * HZ[None, :, None] * q; vg = (G - old) / dt if k > -warm else 0 * G; old = G; V = V + (w * w * (G - X) - 2 * .5 * w * (V - .45 * vg)) * dt; Y = X + V * dt; Y[:, 0] = r; Y = push(Y, caps); B, _ = st.bell(t); cp = st.c.get('cape', .22); cp = cp(t) if callable(cp) else cp; Y = Y if cp is None else hold(Y, B, cp if np.ndim(cp) == 0 else np.repeat(cp, 5), slice(0, 7), .03)
            e = np.diff(Y, axis=0); d = np.linalg.norm(e, axis=2, keepdims=True); most = A([.3, .42, .55, .66, .76])[None, :, None] * st.c.get('gap', 1.); e = e * np.maximum(1 - most / np.maximum(d, 1e-6), 0) * .25; e[:, 0] = 0; Y[:-1] += e; Y[1:] -= e; Y[..., 2] = np.maximum(Y[..., 2], .08 - sea(st.c, t)[2]); Y = supple(fix(Y, L, r), L, st.c.get('bend', 60)); V = (Y - X) / dt * .999; X = Y
        if k >= 0 and k % sub == 0: out.append(X.copy())
    if loop: N = st.N; e = out[-1] - out[0]; out = [x - e * (i / N) for i, x in enumerate(out)]
    return out
# ================================================================ putting it together
def follow(p, n, d):
    """Turns a tentacle bone from the way its parent points, not from its own curl at rest: a tip that swings round never flips."""
    if n not in STRAIGHT: q = p.L[n].to_quaternion(); STRAIGHT[n] = q.inverted() @ (q @ Vector((0, 1, 0))).rotation_difference(Vector((0, 1, 0))) @ q
    R = p.base(n).to_quaternion(); R0 = R @ STRAIGHT[n]; p.q[n] = R.inverted() @ (R0 @ Vector((0, 1, 0))).rotation_difference(V3(d).normalized()) @ R0; p.sub(n)
STRAIGHT = {}
def dress(p, st, i, X, was):
    """Lays all chains in frame i."""
    t = i / FPS; size = X['size']
    for g, q in CH.items():
        for a, c5 in enumerate(q):
            gr = np.full(len(c5), size) if g == 'skirt' else GROW[a] * (1 + (X['long'] - 1) * np.arange(1, 6) / 3.6) if g == 'tent' else np.ones(len(c5)); last = 1.
            for n, k in zip(c5, gr): p.sc[n] = (k / last,) * 3; last = k
            p.sub(c5[0])
    up = H.inside({n: X['cloak'][a].copy() for a, n in enumerate(H.ORDER)}); up = {n: np.stack([unit(x) for x in up[n]]) for n in up}
    if was.get('up'): up = {n: nrm(.45 * was['up'][n] + .55 * up[n]) for n in up}
    was['up'] = up
    for g, q in CH.items():
        for a, c5 in enumerate(q):
            for j, n in enumerate(c5):
                d = X[g][a][j + 1] - A(p.head(n))
                if g == 'tent' and j: follow(p, n, d)
                else: p.aim(n, d, up[H.ORDER[a]][j] if g == 'cloak' else None)
    for s in 'LR': p.q['shoulderfin_' + s] = Quaternion(FIN[s]); p.sub('shoulderfin_' + s)
FIN = {}
def calm(X, Z, L, g):
    d1, d2 = [nrm(np.diff(q, axis=1)) for q in (X, Z)]; w = np.degrees(np.arccos((d1 * d2).sum(2).clip(-1, 1))); most = A([24, 28, 32, 34]) if g == 'cloak' else A([42, 44, 46]) if g == 'skirt' else A([30, 32, 34, 36, 38]); return turnto(X, Z, np.minimum(1, most[None] / np.maximum(w, 1e-3))[..., None], L, Z[:, 0])
def bent(X, o, L=None):
    """Chains X drawn towards given ways: o = (how much, for each chain and piece, and the ways), as in the stills (hadal_idea_poses.py)."""
    w, d = o; w = A(w, float); w = w[None, :, None] if w.ndim == 1 else w[..., None] if w.ndim == 2 else w
    if np.max(w) <= 0: return X
    e = np.diff(X, axis=1); L = np.linalg.norm(e, axis=2) if L is None else L; g = nrm(nrm(e) * (1 - w) + A(d) * w); return np.concatenate([X[:, :1], X[:, :1] + np.cumsum(g * L[..., None], 1)], 1)
def run(p, name):
    c = CL[name]; st = Stage(p, c); N = st.N; aim = c.get('aim', {})
    if 'cloak' in aim: st.cloak = [bent(X, aim['cloak'](i / FPS), st.len['cloak']) for i, X in enumerate(st.cloak)]
    Lt, Lf = st.len['tent'] * GROW, st.len['fil'] * GROWF; I = clipdata(p, c['start'])[round(c.get('since', 0) * FPS):] if c.get('start') else None; W, end = water(st, X0=(I[0][3]['beads'], (I[1][3]['beads'] - I[0][3]['beads']) * FPS) if I else None, warm=0 if I else None); K = cloth(st, X0=I[0][3]['cloak'] if I else None); fr = []
    for i in range(N + 1):
        B, size = st.bell(i / FPS); tl = long(c['pulse'], i / FPS) * (1 if c['loop'] else 1 - c.get('short', .16) * float(sm(0, .12, i / FPS))) * (float(c['stretch'](i / FPS)[0]) if 'stretch' in c else 1); fr.append(dict(beads=W[i], size=size, long=tl, skirt=B, cloak=K[i], tent=(lambda q: supple(string(W[i][:8], q), q, 62))(Lt * (1 + (tl - 1) * np.arange(1, 6) / 3.6)), fil=string(W[i][8:], Lf)))
    if 'laid' in c:      # the cloak lies on the ground exactly as told, the water does not fold it over him: (how much, ways)
        for i in range(N + 1): fr[i]['cloak'] = bent(fr[i]['cloak'], c['laid'](i / FPS), st.len['cloak'])
    for g in ('tent', 'fil'):
        if g in aim:
            for i in range(N + 1): fr[i][g] = bent(fr[i][g], aim[g](i / FPS))
    if I and 'since' in c:      # a way out begins in the middle of another clip: the loose parts let go of how they lay there
        o = I[0][3]; L = {'cloak': st.len['cloak'], 'tent': Lt, 'fil': Lf, 'skirt': st.len['skirt']}
        for i in range(N + 1):
            for g, D in dict(cloak=.16, tent=.20, fil=.20, skirt=.14).items():
                b = 1 - float(sm(0, D, i / FPS))
                if b <= 0: continue
                if g == 'skirt': fr[i]['size'] += (o['size'] - fr[i]['size']) * b
                if g == 'tent': fr[i]['long'] += (o['long'] - fr[i]['long']) * b
                fr[i][g] = turnto(fr[i][g], o[g] + (st.at(g, i / FPS) - o[g][:, 0])[:, None], b, L[g] * (fr[i]['size'] if g == 'skirt' else (1 + (fr[i]['long'] - 1) * np.arange(1, 6) / 3.6) if g == 'tent' else 1), st.at(g, i / FPS))
    for g in ('cloak', 'tent') + (() if c['loop'] else ('skirt',)):
        for turn in range(2 if c['loop'] else 1):
            for i in range(N + 1):
                b = fr[i - 1] if i else fr[N - 1] if turn else None
                if b: L_ = st.len['cloak'] if g == 'cloak' else np.linalg.norm(np.diff(fr[i][g], axis=1), axis=2); q = calm(b[g], fr[i][g], L_, g); fr[i][g] = M.ground(supple(q, L_, 70), L_, np.full(6, .27 - sea(c, i / FPS)[1])) if g == 'tent' else q
    if 'even' in c:      # the slow clips: a string that lies in a curl may jump over to its next turn from one picture to the next; shared out over `even` pictures each way
        for g in ('tent', 'fil'):
            Q = A([f[g] for f in fr]); L_ = np.linalg.norm(np.diff(Q, axis=2), axis=3); D_ = np.diff(Q, axis=2) / L_[..., None]; m = c['even']
            for i in range(1, N): h = min(m, i, N - i); w = np.cos(np.arange(-h, h + 1) / (h + 1) * np.pi / 2) ** 2; d = nrm((D_[i - h:i + h + 1] * w[:, None, None, None]).sum(0)); fr[i][g] = np.concatenate([Q[i][:, :1], Q[i][:, :1] + np.cumsum(d * L_[i][..., None], 1)], 1)
    if not c['loop'] and c['home']:      # the last part runs into the first pose of idle, or of the stance
        o = clipdata(p, c['home'])[0][3]; L = {'cloak': st.len['cloak'], 'tent': Lt, 'fil': Lf, 'skirt': st.len['skirt']}
        for i in range(N + 1):
            for g, D in dict(cloak=.20, tent=.24, fil=.24, skirt=.12).items():
                b = float(sm(st.T - D, st.T, i / FPS))
                if g == 'skirt': fr[i]['size'] += (o['size'] - fr[i]['size']) * b
                if g == 'tent': fr[i]['long'] += (o['long'] - fr[i]['long']) * b
                if b > 0: fr[i][g] = turnto(fr[i][g], o[g] + (st.at(g, i / FPS) - o[g][:, 0])[:, None], b, (Z_ := L[g] * (fr[i]['size'] if g == 'skirt' else (1 + (fr[i]['long'] - 1) * np.arange(1, 6) / 3.6) if g == 'tent' else 1)), st.at(g, i / FPS)); fr[i][g] = M.ground(fr[i][g], Z_, np.full(6, .27)) if g == 'tent' and b < 1 else fr[i][g]
        for i in range(N - 1, 0, -1):      # and back from there: no tip swings right round while it gets home
            L_ = np.linalg.norm(np.diff(fr[i]['tent'], axis=1), axis=2); fr[i]['tent'] = calm(fr[i + 1]['tent'], fr[i]['tent'], L_, 'tent')
    res = []; was = {}; prev = {}; p.sgn = {}; p.tw = {}
    if c['loop']: body(p, c, 0); dress(p, st, 0, fr[-2], was)
    if I and 'since' in c:      # his wrists are wound as far as they were there
        for i in range(round(c['since'] * FPS) + 1): body(p, CL[c['start']], i / FPS)
    for i in range(N + 1):
        body(p, c, i / FPS); dress(p, st, i, fr[i], was); q = {}; [(p.sc.__setitem__(n[0], (float(c['broad'](i / FPS)[0]),) * 3), p.sub(n[0])) for n in CK] if 'broad' in c else None
        for b in p.names:
            x = p.q.get(b, Quaternion()).copy(); x.normalize()
            if b in prev and prev[b].dot(x) < 0 or b not in prev and x.w < 0: x.negate()
            q[b] = prev[b] = x
        res.append((q, {n: tuple(p.loc.get(n, (0, 0, 0))) for n in ('hips', 'trident')}, {n: tuple(v) for n, v in p.sc.items()}, fr[i]))
    if I:      # the first picture is exactly the pose he comes from
        for n in res[0][0]: x = I[0][0][n].copy(); res[0][0][n] = x if x.dot(res[1][0][n]) >= 0 else -x
        res[0] = (res[0][0], *I[0][1:])
    if not c['loop']: tame(res, [n for q in TN + FL for n in q], c.get('tips', 33))
    if 'smooth' in c:      # corners of the cloak that would twist right round their own length: the twist against the first picture comes back to nought at half a turn, so it never winds
        for n in c['smooth']:
            q0 = res[0][0][n].copy()
            for r in res[1:]: q = q0.inverted() @ r[0][n]; a = 2 * np.arctan2(q.y, q.w); t = Quaternion((0, 1, 0), a); r[0][n] = q0 @ (q @ t.inverted()) @ Quaternion((0, 1, 0), np.sin(a))
    if 'wing' in c: tame(res, [n for q in CK for n in q], c['wing'])
    for q in c.get('soft', ()): tame(res, *q)      # (bones, degrees): a free arm that would whip shares its way out over more pictures
    if c['loop']: res[-1] = ({n: (res[0][0][n] if res[-1][0][n].dot(res[0][0][n]) > 0 else -res[0][0][n]) for n in res[0][0]}, *res[0][1:])
    return res
_D = {}
def tame(res, names, most):
    """No tip turns more than `most` degrees against its parent from key to key: what is too much is shared out among the keys before and after. First and last pose stay."""
    X = A([[tuple(r[0][n]) for n in names] for r in res]); N = len(X)
    for it in range(400):
        worst = 0
        for i in range(N - 1):
            a, b = X[i], X[i + 1]; d = (a * b).sum(1); b = np.where(d[:, None] < 0, -b, b); h = np.arccos(np.abs(d).clip(0, 1)); g = np.degrees(2 * h); worst = max(worst, g.max()); bad = g > most
            if not bad.any(): continue
            k = np.where(bad, (1 - (most - .5) / np.maximum(g, 1e-6)), 0); u, v = (0, k) if i == 0 else (k, 0 * k) if i == N - 2 else (k / 2, k / 2); sl = lambda x, y, f: (x * np.sin((1 - f) * h)[:, None] + y * np.sin(f * h)[:, None]) / np.maximum(np.sin(h), 1e-6)[:, None]
            na, nb = (a if i == 0 else sl(a, b, u)), (b if i == N - 2 else sl(b, a, v)); X[i][bad] = na[bad]; X[i + 1][bad] = nb[bad]
        if worst <= most: break
    for i, r in enumerate(res):
        for j, n in enumerate(names): q = Quaternion(X[i, j]); q.normalize(); r[0][n] = q if i == 0 or q.dot(res[i - 1][0][n]) >= 0 else -q
def leans(B, n, seen=()):
    """The clip and every clip it starts from, ends in or borrows from."""
    if n in seen: return seen
    seen = (*seen, n)
    for m in ['idle', *re.findall(r"(?:base|start|also)='(\w+)'", B[n])]: seen = leans(B, m, seen)
    return seen
def clipdata(p, name):
    """run(), kept on disk as long as this file, the older one and the model stay the same."""
    import pickle, tempfile
    if name in _D: return _D[name]
    q = open(__file__, encoding='utf8').read().split('\n#@ '); B = {x.split('\n')[0].strip(): x for x in q[1:]}; src = q[0] + ''.join(B[m] for m in sorted(set(leans(B, name)))); fn = os.path.join(tempfile.gettempdir(), f'hadal_jelly_{name}_' + hashlib.md5((src + str(os.path.getmtime(r"C:\Champ Tester\hadal.blend"))).encode()).hexdigest() + '.pkl')
    if os.path.exists(fn): R = [({n: Quaternion(v) for n, v in a.items()}, *b) for a, *b in pickle.load(open(fn, 'rb'))]
    else: t0 = time.time(); R = run(p, name); pickle.dump([({n: tuple(v) for n, v in a.items()}, *b) for a, *b in R], open(fn, 'wb')); print('clip', name, len(R), 'frames', f'{time.time() - t0:.1f} s', flush=True)
    _D[name] = R; return R
def off(p): m = p.M['trident']; return A(m.to_quaternion().inverted() @ (V3(p.F('hand_R') @ V3(H.GRIP)) - m.to_translation()))      # the hand as the trident sees it
def load(p, R, t):
    x = min(t * FPS, len(R) - 1); i = min(int(x), len(R) - 2); f = x - i; a, b = R[i], R[i + 1]; mix = lambda u, v: tuple(A(u) * (1 - f) + A(v) * f); p.q = {n: a[0][n].slerp(b[0][n], f) for n in a[0]}; p.loc = {n: mix(a[1][n], b[1][n]) for n in a[1]}; p.sc = {n: mix(a[2].get(n, (1, 1, 1)), b[2].get(n, (1, 1, 1))) for n in {*a[2], *b[2]}}; p.solve()
    if 0 < f < 1:      # between two keys arm and trident take different ways: the trident goes with the hand
        w = off(p); o = []
        for q in (a, b): p2 = (p.q, p.loc, p.sc); p.q, p.loc, p.sc = q[:3]; p.solve(); o.append(off(p)); p.q, p.loc, p.sc = p2
        p.solve(); m = p.M['trident'].to_quaternion(); d = m @ (V3(w) - V3(o[0]) * (1 - f) - V3(o[1]) * f); p.loc['trident'] = tuple(V3(p.loc['trident']) + p.b['trident'].matrix_local.to_quaternion().inverted() @ d); p.solve()
def put(p):
    for b in p.rig.pose.bones: b.rotation_quaternion = p.q.get(b.name, Quaternion()); b.location = p.loc.get(b.name, (0, 0, 0)); b.scale = p.sc.get(b.name, (1, 1, 1))
    bpy.context.view_layer.update()
def mesh(p): put(p); ev = p.o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); P = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', P); ev.to_mesh_clear(); return P.reshape(-1, 3)
Body.mesh = mesh
# ================================================================ the clips
EXTRA = dict(tall=(1,), sharp=(1,), arm=(1,), armL=(1,), swirl=(0,), quick=(1,), drag=(1,), stream=(0, 0, 0))
def clip(length, loop=False, base=None, **k):
    """Channels as in hadal_anim: a list of keys, a function of time or a steady value. What is not named stays as in `base` (idle's first pose)."""
    b = {**S0, **EXTRA, **(base or {})}; c = {}
    for n, v in b.items(): w = k.pop(n, v); c[n] = w if callable(w) else ch(*w) if isinstance(w, list) else ch((0, w))
    c.update(k, length=length, loop=loop); return c
class Clips(dict):
    def __missing__(s, n): s[n] = DEF[n](); return s[n]
CL, DEF = Clips(), {}
def narrow(W, k, up=0.): return {n: [(x * k, y + up * (j + 1) / 4, z) for j, (x, y, z) in enumerate(v)] for n, v in W.items()}
REST0 = narrow(T.SLIM, .95)
# the hover he comes back to: upright-ish, chin down, trident low and back
I0 = dict(hip=(0, .04, .98), hips=(9, 0, -8), spine=(15, 0, -12), look=(0, -8), clavR=(-10, -1), clavL=(4, 0), handR=pol((-.30, .06, -.46)), axis=(-160, -6), handL=pol((.26, -.18, -.44)), pointL=pol((.25, -.55, -.80)), palmL=pol((-.75, .1, -.5)), poleL=pol((.9, .5, .1)), fistL=(.22,))
#@ idle
TI, FI, QI = 2.2, 1.10, .22
def idle(still=False):
    pu = Pulse((0, 1.0, FI, QI), T=TI, rest=-.45); s = {k: A(v, float) for k, v in I0.items()}; loopch = lambda *k: (lambda f: lambda t: f(t % TI))(ch(*[(a + d, *b) for d in (-TI, 0, TI) for a, *b in k]))
    rise = loopch((FI - .02, 0, 'f'), (FI + QI + .16, 1, 'f')); arch = loopch((.05, 0, 'f'), (FI, 1, 'f'), (FI + QI, -.5, 'f')); w = lambda t, lag=0: wave(t - lag, TI)
    if still: arch = lambda t: A([0.]); w = lambda t, lag=0: 0.
    r0, a0 = rise(0)[0], arch(0)[0]; up = lambda t: float(arch(t)[0]) * (arch(t)[0] > 0)
    return clip(TI, True, I0, pulse=pu, stream=lambda t: A([0, .64, 0]), eddy=.55, gather=.20, sink=.72, cushion=.80, hip=lambda t: s['hip'] + A([.02 * w(t, .3), -.03 * (rise(t)[0] - r0), .17 * (rise(t)[0] - r0)]), hips=lambda t: s['hips'] + A([4.0 * arch(t - .02)[0], 1.2 * w(t), 1.5 * w(t, .2)]), spine=lambda t: s['spine'] + A([3.5 * arch(t)[0], -1.0 * w(t, .1), -1.5 * w(t, .3)]),
        clavR=lambda t: s['clavR'] + A([-2 * arch(t - .05)[0], 2.5 * arch(t - .05)[0]]), clavL=lambda t: s['clavL'] + A([2 * arch(t - .05)[0], 2.5 * arch(t - .05)[0]]), axis=lambda t: s['axis'] + A([2 * w(t, .5), 9 * arch(t - .04)[0]]), handL=lambda t: s['handL'] + A([5 * arch(t - .1)[0], 9 * arch(t - .1)[0], 0]), crown=lambda t: A([5 * arch(t - .1)[0], 0]), cloak=[(0, narrow(T.SLIM, .95), (0, .22, .10), 0), (TI, narrow(T.SLIM, .95), (0, .22, .10), 0)], flutter=.035, lift=.55, cape=.30, ease=(0, 0, .08, .20, .18, .18, .06, 0), handR=lambda t: s['handR'] + A([-7, 12, 0]) * up(t))
DEF['idle'] = idle
#@ pulse
DEF['pulse'] = lambda: idle(True)
#@ glide
TG, FG, QG = 1.0, .44, .17
def glide():
    pu = Pulse((0, .85, FG, QG), T=TG, rest=-.55); L = lambda *k: (lambda f: lambda t: f(t % TG)[0])(ch(*[(a + d, *b) for d in (-TG, 0, TG) for a, *b in k])); w = lambda t, lag=0: wave(t - lag, TG)
    go = L((FG, 0, 'f'), (FG + QG + .07, 1, 'f')); gather = L((.02, 0, 'f'), (FG, 1, 'f'), (FG + QG, -.6, 'f'))
    return clip(TG, True, I0, pulse=pu, lag=.8, stream=lambda t: A([0, SPEED, 0]), eddy=.85, sink=.55, jet=3.0, pull=1.35, lift=.42, hip=lambda t: A([.012 * w(t, .1), .14 - .30 * go(t), .69 + .07 * go(t - .03)]), hips=lambda t: A([60 - 5.5 * gather(t - .02), .8 * w(t), 1.6 * w(t, .1)]), spine=lambda t: A([-4 + 6 * gather(t), -.8 * w(t, .1), 1.5 - 2 * w(t)]), look=(0, -9), tall=lambda t: A([1 - .025 * gather(t)]),
        clavR=(-14, -4), clavL=lambda t: A([-14 - 3 * gather(t - .04), -4]), crown=lambda t: A([-14 + 4 * gather(t - .06), 14]), handR=lambda t: pol((-.30 - .18 * max(0, gather(t), gather(t - .05)), .20 + 0 * max(0, gather(t), gather(t - .05)), -.42 + .20 * max(0, gather(t), gather(t - .05)))), axis=lambda t: A([-170 + 1.0 * w(t, .1) + 26 * max(0, gather(t), gather(t - .05)), -13 + 20 * max(0, gather(t), gather(t - .05))]), gripR=(-.05,), awayR=(-.4, .1, -.4), poleR=pol((-.6, .1, .4)),
        handL=lambda t: pol((.22 + .06 * gather(t - .05), .36, -.34)), pointL=pol((.10, .85, -.45)), palmL=pol((-.75, .1, .45)), poleL=pol((.7, -.1, .6)), fistL=(.12,), cloak=[(0, STREAM, (0, .30, .22), 0), (TG, STREAM, (0, .30, .22), 0)], flutter=.05)
STREAM = narrow(T.SLIM, .80, .06)
DEF['glide'] = glide
# ---------------------------------------------------------------- one-shots: whole poses in time, from idle's first pose or `begin` back to idle's first pose
def home(base='idle'): c = CL[base]; return {n: A(c[n](0), float) for n in (*S0, *EXTRA) if n != 'stream'}
def mid(name, t):
    """All channels of a clip at time t: where a way out of it begins. Goes with start=name, since=t, so the loose parts begin there too."""
    return {n: A(CL[name][n](t), float) for n in (*S0, *EXTRA) if n != 'stream'}
def seq(length, *poses, begin=None, base='idle', off={}, end=None, **more):
    """end: a last pose of its own for a clip that does not come home."""
    c = {}; h = home(base); h = {**h, **{n: A(v, float) for n, v in (end or {}).items()}}; b = {**(home(base) if end else h), **(begin or {})}
    for n in h:
        k = [(0, A(b[n], float), 'g' if poses[0][2] == 'G' else 'f')]; turny = n in M.TURNS and n != 'look'
        for t, q, w in poses: v = A({**h, **q}[n], float); k.append((float(np.clip(t + off.get(n, 0), k[-1][0] + .008, length - .008)), M.near(v, k[-1][1]) if turny else v, 'a' if w == 'G' else w))
        k.append((length, M.near(h[n], k[-1][1]) if turny else h[n], 'f')); c[n] = ch(*k)
    c.update({n: ch(*v) if isinstance(v, list) else v for n, v in more.items() if n not in ('cloak',)}, length=length, loop=False, cloak=more['cloak'], home=None if end else base); return c
#@ stab
# Lance Thrust, second version (2026-12-29, for the Cup Lance). A pike thrust: he winds round to his right, the shaft drawn far back through his fist until it stands out behind him (0.12), the bell squeezes and he shoots off, the shaft running forward through the fist
# until he holds it by the end: one line from the tentacle tips to the point (hit 0.22, held to 0.29). The bell bursts open and stops him. Way out: one single arc that only gets slower: the lance sinks down his right side and back while the body rocks upright (yolowen's rule: no pause and second swing)
SC = dict(hip=(-.12, .52, .90), hips=(-10, -12, -46), spine=(-2, 8, -52), look=(0, -8), clavR=(-30, 12), clavL=(22, 6), crown=(-14, 14), axis=(-10, 2), handR=pol((-.50, .40, .06)), gripR=(.42,), poleR=pol((-.7, .4, .5)), awayR=(-.3, -.1, -.5), handL=pol((.14, -.66, .04)), pointL=pol((0, -1, .2)), palmL=pol((-.6, 0, -.7)), poleL=pol((.6, .2, -.6)), fistL=(.05,), tall=(.90,), sharp=(1.05,), arm=(1.7,), armL=(1.25,))
SH_ = dict(hip=(.10, -1.02, .52), hips=(56, 12, 28), spine=(14, -10, 34), look=(0, -4), clavR=(30, -2), clavL=(-26, 2), crown=(14, -8), axis=(0, -6), handR=pol((.10, -.88, -.12)), gripR=(-.62,), poleR=pol((-.7, .1, .3)), awayR=(0, -.1, -.6), handL=pol((.30, .52, .12)), pointL=pol((.3, .9, .15)), palmL=pol((-.4, .1, -.9)), poleL=pol((.5, .1, .7)), fistL=(.05,), tall=(1.18,), sharp=(1.42,), arm=(1.85,), armL=(1.2,))
SE = {**SH_, 'hip': (.12, -.94, .66), 'hips': (38, 14, 36), 'spine': (20, -12, 32), 'tall': (.96,), 'sharp': (1.32,)}
SB = {**M.ST, 'L1': [(.34, .34, 1.32), (.64, .56, 1.18), (.94, .72, 1.06), (1.24, .82, .98)], 'L2': [(.54, .18, 1.44), (.90, .26, 1.38), (1.26, .28, 1.30), (1.58, .22, 1.24)], 'L3': [(.60, .02, 1.64), (.96, -.08, 1.72), (1.28, -.24, 1.74), (1.54, -.48, 1.70)]}      # burst open flat, its face up, wider on his left
def stab():
    r1 = dict(hip=(.09, -.62, .88), hips=(20, 9, 34), spine=(16, -8, 26), look=(0, -6), clavR=(16, 0), clavL=(-14, 2), crown=(8, -2), axis=(-44, -14), handR=pol((-.18, -.62, -.24)), gripR=(-.40,), poleR=pol((-.7, .3, .2)), awayR=(-.1, -.1, -.6), handL=pol((.46, .20, -.04)), pointL=pol((.6, .5, -.2)), palmL=pol((-.5, .1, -.8)), poleL=pol((.4, .5, .7)), fistL=(.06,), tall=(.98,), sharp=(1.14,), arm=(1.35,))
    r2 = dict(hip=(.05, -.28, .98), hips=(11, 4, 16), spine=(14, -3, 6), look=(0, -8), clavR=(2, 2), clavL=(-4, 1), axis=(-100, -14), handR=pol((-.40, -.30, -.34)), gripR=(-.22,), poleR=pol((-.6, .5, .2)), handL=pol((.40, .02, -.28)), pointL=pol((.5, 0, -.7)), palmL=pol((-.6, .1, -.6)), poleL=pol((.65, .55, .4)), fistL=(.12,), sharp=(1.04,), arm=(1.1,))
    RUN = np.stack([np.stack([nrm(D(a, 0) * (.18 - .02 * j) + A([.03, .10 + .10 * j, -.80 + .06 * j])) for j in range(5)]) for a in TA]); run = held(.27, .36, .72, .98)      # the tentacles hang on under him in one bundle and trail back, never out over the bell like legs
    r3 = dict(hip=(.02, -.04, 1.0), hips=(8, 1, 1), spine=(14, 0, -7), axis=(-138, -9), handR=pol((-.38, -.06, -.43)), gripR=(-.08,))
    return seq(1.0, (.120, SC, 'f'), (.212, SH_, 'h'), (.285, SE, 'f'), (.43, r1, 'a'), (.62, r2, 'a'), (.80, r3, 'a'), off=dict(hip=-.004, hips=-.008, spine=-.003, axis=-.01, gripR=-.004, sharp=.003, arm=.0), start='idle', aim=dict(tent=lambda t: (np.full((8, 5), .80 * run(t)), RUN)), tuck=lambda t: .9 * float(sm(0, .11, t) * (1 - sm(.34, .5, t))), astern=1.5, fan=.2,
        pulse=Pulse((0, .80, .120, .085), rest=-.45, shut=.98, extra=((.245, -.98, 'f'), (.31, 1.35, 'h'), (.45, 1.05, 'f'), (.88, -.50, 'f'), (.98, -.45, 'f'), (1.3, -.45, 'f'))), lag=.32, own=lambda t: 1 - .8 * float(sm(.11, .15, t) * (1 - sm(.26, .62, t))), swirl=[(0, (0,), 'f'), (.120, (-38,), 'f'), (.212, (0,), 'a'), (.34, (60,), 'f'), (.60, (30,), 'f'), (.98, (0,), 'f')],
        stream=[(0, (0, .64, 0), 'f'), (.12, (0, .50, 0), 'f'), (.145, (0, 18, 2), 'f'), (.222, (0, 16, 2), 'f'), (.30, (0, 3, -1.0), 'f'), (.50, (0, 1.4, -.8), 'f'), (1.0, (0, .64, 0), 'f')], drag=[(0, (1,), 'f'), (.12, (1.2,), 'f'), (.145, (6,), 'f'), (.24, (5,), 'f'), (.38, (1.5,), 'f'), (1.0, (1.2,), 'f')], sink=.95, eddy=.5, quick=[(0, (1.6,)), (.25, (2.4,)), (.50, (1.5,)), (1.0, (1.2,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.115, narrow(T.SLIM, 1.3, .1), (0, -.1, .15), 40), (.20, STREAM, (0, .50, .35), 0), (.31, SB, (0, .15, .05), -18), (.46, SB, (0, .12, .02), -26), (1.0, REST0, (0, .22, .10), 0)])
DEF['stab'] = stab
#@ stab_go
# base='glide' start='stab'. Q > swimming on, from 0.36 of the stab: he never comes back upright. The bell that stopped him is full, it snaps shut and is his first stroke; the lance is drawn in along his side while he passes it
def stab_go():
    TRAIL = np.stack([np.stack([nrm(D(a, 0) * (.20 - .03 * j) + A([0, .55 + .10 * j, -.62 + .08 * j])) for j in range(5)]) for a in TA])
    b = mid('stab', .36); k1 = dict(hip=(.05, -.42, .82), hips=(44, 5, 20), spine=(8, -4, 14), look=(0, -6), clavR=(10, 0), clavL=(-8, 2), axis=(-74, -14), handR=pol((-.34, -.36, -.28)), gripR=(-.26,), poleR=pol((-.8, .4, .1)), awayR=(-.2, 0, -.5), handL=pol((.46, .10, -.10)), tall=(1.08,), arm=(1.2,))
    k2 = dict(hip=(.02, -.22, .78), hips=(62, 1, 6), spine=(-4, 0, 4), axis=(-134, -8), tall=(1.06,))
    return seq(.52, (.15, k1, 'G'), (.31, k2, 'a'), base='glide', begin=b, since=.36, wing=42, pulse=Pulse(rest=-.55, extra=((-.3, 1.2, 'f'), (0, 1.25, 'f'), (.03, 1.25, 'f'), (.21, -.95, 'f'), (.30, -.95, 'f'), (.52, -.55, 'f'), (.9, -.55, 'f'))), lag=.45, start='stab', stream=[(0, (0, 2.2, -.9), 'f'), (.12, (0, 2.6, 0), 'f'), (.28, (0, SPEED * 1.25, 0), 'f'), (.52, (0, SPEED, 0), 'f')], swirl=[(0, (56,), 'f'), (.33, (0,), 'f'), (.52, (0,), 'f')], drag=[(0, (1.6,)), (.2, (2.2,)), (.52, (1.,))], eddy=.6, sink=.6, jet=3., quick=[(0, (2.,)), (.52, (1.4,))], astern=1.4, aim=dict(tent=lambda t: (np.full((8, 5), .80 + .08 * float(sm(.0, .3, t))), TRAIL)),
        cloak=[(0, SB, (0, .14, .04), -22), (.18, narrow(T.SLIM, 1.25, .1), (0, .1, .2), -8), (.52, STREAM, (0, .30, .22), 0)])
DEF['stab_go'] = stab_go
#@ rip
# begins with the prongs in the enemy. The bell bursts open against the pull and throws him back and round; the still yolowen picked is passed at 0.1; tentacles whip past him toward the enemy, then follow
RH = dict(hip=(.08, -.70, .36), hips=(44, 6, 10), spine=(24, -4, 8), look=(0, -8), clavR=(18, -4), clavL=(10, 0), crown=(8, -4), axis=(-6, -16), roll=(0,), handR=pol((.0, -.74, -.24)), gripR=(-.42,), poleR=pol((-.7, .3, .2)), awayR=(-.1, -.1, -.6), handL=pol((.10, -.56, -.06)), pointL=pol((-.05, -1, .1)), palmL=pol((-.3, 0, -.9)), poleL=pol((.4, .1, -.9)), fistL=(.05,), tall=(1.12,), sharp=(1.2,), arm=(1.35,))
def rip():
    b = {n: v for n, v in M.still('B_rip').items() if n in S0}; d = dict(hip=(.06, .52, .74), hips=(-2, 16, -46), spine=(0, -12, -62), look=(0, -8), clavR=(-22, 8), clavL=(14, 2), crown=(14, -6), handL=pol((-.04, -.50, -.14)), awayR=(-.1, -.1, -.5), tall=(1.06,), sharp=(1.15,), arm=(1.3,)); p1 = {**b, **d}; h = A(p1['handR'], float); p1['handR'] = (h[0], h[1], h[2] * 1.25)
    p2 = {**p1, 'hip': (.05, .66, .80), 'hips': (-8, 17, -52), 'spine': (-6, -12, -66), 'axis': (-122, 16), 'handL': pol((-.06, -.52, -.18)), 'tall': (.94,), 'arm': (1.4,), 'sharp': (1.05,)}
    return seq(.55, (.095, p1, 'G'), (.135, {**p1, 'hip': (.055, .60, .78), 'hips': (-5, 16, -49), 'spine': (-3, -12, -64), 'axis': (-119, 16), 'tall': (.98,)}, 'a'), (.22, p2, 'a'), (.32, {**p2, 'axis': (-134, 8), 'hips': (0, 10, -36), 'spine': (6, -7, -44), 'hip': (.03, .48, .82), 'tall': (1.,), 'arm': (1.,), 'sharp': (1.,)}, 'a'), begin=RH, off=dict(hip=-.012, hips=-.006, clavR=.008, crown=.02, stern=.02, fistL=.02), 
        pulse=Pulse(rest=-.45, extra=((-.3, -.95, 'f'), (0, -.95, 'g'), (.095, 1.35, 'h'), (.23, 1.2, 'f'), (.50, -.50, 'f'), (.54, -.45, 'f'), (.7, -.45, 'f'))), lag=.38, swirl=[(0, (10,), 'g'), (.13, (-62,), 'f'), (.24, (-54,), 'f'), (.50, (0,), 'f'), (.55, (0,), 'f')], stream=[(-.6, (0, 5.5, 0), 'f'), (0, (0, 5.5, 0), 'f'), (.12, (0, .50, -2.4), 'f'), (.36, (0, .50, -1.4), 'f'), (.55, (0, .50, 0), 'f')], tuck=lambda t: .7 * float(1 - sm(.12, .26, t)), astern=1.3, fan=.3, sink=1.3, drag=[(0, (1.4,)), (.2, (1.5,)), (.3, (2.2,)), (.5, (1.5,)), (.55, (1,))], eddy=1.2, quick=[(0, (2.4,)), (.12, (2.2,)), (.3, (1.5,)), (.55, (1.4,))], cloak=[(0, STREAM, (0, .45, .30), 0), (.10, M.RI, (0, -.1, .10), -20), (.24, M.RI, (0, 0, .10), -26), (.55, narrow(T.SLIM, .95), (0, .22, .10), 0)])
DEF['rip'] = rip
#@ stance
# the coil both attacks start from and end in, held alive: low, wound to his right, the trident across and ready, small quick pulses
CO = dict(hip=(-.04, .14, .84), hips=(20, -4, -30), spine=(20, 2, -26), look=(0, -6), clavR=(-16, 2), clavL=(12, 0), crown=(-8, 8), axis=(-52, -6), handR=pol((-.36, .06, -.32)), gripR=(-.15,), poleR=pol((-.6, .6, .2)), awayR=(-.3, -.1, -.5), handL=pol((.12, -.50, -.22)), pointL=pol((.10, -.90, -.30)), palmL=pol((-.5, .1, -.8)), poleL=pol((.8, .3, -.2)), fistL=(.12,), tall=(.98,))
TC = .80
def stance():
    s = {k: A(v, float) for k, v in CO.items()}; L = lambda *k: (lambda f: lambda t: f(t % TC)[0])(ch(*[(a + d, *b) for d in (-TC, 0, TC) for a, *b in k])); g = L((0, 0, 'f'), (.42, 1, 'f'), (.58, -.3, 'f'))
    return clip(TC, True, {**I0, **CO}, pulse=Pulse((0, .35, .42, .14), T=TC, rest=-.35, shut=.8), wound=True, tucked=(0, 1, 7), astern=1.5, fan=.2, tuck=lambda t: .9, lag=.7, stream=lambda t: A([0, .64, 0]), eddy=.55, gather=.2, sink=.72, cushion=.80, hip=lambda t: s['hip'] + A([0, 0, -.035 * g(t)]), hips=lambda t: s['hips'] + A([2.0 * g(t), 0, -2.0 * g(t - .04)]), spine=lambda t: s['spine'] + A([1.5 * g(t - .03), 0, -2.0 * g(t - .06)]), axis=lambda t: s['axis'] + A([-2 * g(t - .08), 1.5 * g(t - .06)]), handL=lambda t: s['handL'] + A([2 * g(t - .06), 3 * g(t - .06), 0]),
        cloak=[(0, narrow(T.SLIM, .95), (0, .22, .10), 0), (TC, narrow(T.SLIM, .95), (0, .22, .10), 0)], flutter=.03, lift=.25)
DEF['stance'] = stance
REST = narrow(T.SLIM, .95)
#@ stance2
# base='stance' also='stance'. The other coil: wound to his LEFT, the lance across him with its point behind his left side. The thrust ends in it and the backhand sweep starts from it (yolowen, 2026-12-30: "I'd like to mix 1 and 2")
CL2 = dict(hip=(.05, .14, .84), hips=(18, 4, 32), spine=(18, 0, 34), look=(-4, -6), clavR=(20, 2), clavL=(-14, 2), crown=(-8, 8), axis=(124, 0), handR=pol((.50, -.30, -.12)), gripR=(-.40,), poleR=pol((-.2, -.7, .35)), awayR=(.3, -.3, -.5), arm=(1.4,), handL=pol((.44, .28, -.22)), pointL=pol((.45, .45, -.6)), palmL=pol((-.5, .1, -.8)), poleL=pol((.6, .5, .4)), fistL=(.10,), tall=(.98,))
def stance2():
    s = {k: A(v, float) for k, v in CL2.items()}; L = lambda *k: (lambda f: lambda t: f(t % TC)[0])(ch(*[(a + d, *b) for d in (-TC, 0, TC) for a, *b in k])); g = L((0, 0, 'f'), (.42, 1, 'f'), (.58, -.3, 'f'))
    return clip(TC, True, {**I0, **CL2}, pulse=Pulse((0, .35, .42, .14), T=TC, rest=-.35, shut=.8), wound=True, tucked=(0, 1, 7), astern=1.5, fan=.2, tuck=lambda t: .9, lag=.7, stream=lambda t: A([0, .64, 0]), eddy=.55, gather=.2, sink=.72, cushion=.80, hip=lambda t: s['hip'] + A([0, 0, -.035 * g(t)]), hips=lambda t: s['hips'] + A([2.0 * g(t), 0, 2.0 * g(t - .04)]), spine=lambda t: s['spine'] + A([1.5 * g(t - .03), 0, 2.0 * g(t - .06)]), axis=lambda t: s['axis'] + A([2 * g(t - .08), 1.5 * g(t - .06)]), handL=lambda t: s['handL'] + A([2 * g(t - .06), 3 * g(t - .06), 0]),
        cloak=[(0, narrow(T.SLIM, .95), (0, .22, .10), 0), (TC, narrow(T.SLIM, .95), (0, .22, .10), 0)], flutter=.03, lift=.25)
DEF['stance2'] = stance2
#@ attack1
# also='riptide' also='stance2' start='stance'. THE HARPOON, first blow of the mix (storyboard review/hadal_punch/phone_board.jpg). Pressed together like a spring (0.33), the bell snaps shut and he is ONE LINE from the tips of the tentacles to the point (hit 0.50), then he stops dead in the open bell (0.66) and everything behind him flies on.
# The lance does not come back: it runs on to his left and round him into the other coil, where the sweep begins. k: 1 the full blow, 0 the compact one for high attack speed (attack1q): same line at the hit, less way before and after it
# The game plays everything from 0.37 on at one speed, whatever the attack speed; only the wind-up gets shorter (hadalmodel.js, `PACED`)
def shapes():      # ways for bell, tentacles and cloak, from the stills yolowen saw (hadal_punch_poses.py)
    def along(b, e2, w, a, tw=0.): b = nrm(A(b, float)); e2 = A(e2, float); e2 = nrm(e2 - b * (e2 @ b)); e1 = np.cross(b, e2); e1 = e1 if e1[0] >= 0 else -e1; r = np.radians(a + tw); return nrm(b + (e1 * np.sin(r) + e2 * np.cos(r)) * w)
    bun = lambda an, *rows: np.stack([np.stack([along(b, e2, w, a, tw) for b, e2, w, tw in rows]) for a in an]); rb = lambda *r: np.stack([way(*[D(a + t, el) for t, el in r], n=3) for a in RA])
    return dict(shut=bun(RA, ((0, .86, -.28), (0, -.4, -.8), .40, 0), ((0, .96, -.10), (0, 0, -1), .22, 0), ((0, .98, 0), (0, 0, -1), .18, 0)), open=rb((0, 14), (0, -8), (0, -30)), pressed=rb((0, -20), (0, -52), (0, -84)),
        spin=lambda q, lo=0: np.stack([way(D(a + 14 * q, -8 + lo), D(a + 52 * q, -16 + lo), D(a + 92 * q, -14 + lo), n=3) for a in RA]), wrapped=lambda q: np.stack([way(D(a + 16 * q, -14), D(a + 44 * q, -46), D(a + 70 * q, -76), n=3) for a in RA]),
        tail=A([way((.154 * s, .95, -.20), (.112 * s, .98, -.08), (.084 * s, .99, .02), (.112 * s, .98, .05), (.21 * s, .94, .08)) for s in SA]), train=lambda az=180, turn=0., el=-34, fan=9, lift=6: A([way(D(az - turn * .1 + fan * 1.6 * s, el), D(az - turn * .3 + fan * s, el * .55), D(az - turn * .55 + fan * .7 * s, el * .2), D(az - turn * .8 + fan * .8 * s, lift * .5), D(az - turn + fan * 1.5 * s, lift)) for s in SA]),
        cape=A([way((m * .20, .92, .22), (m * .16, .97, .10), (m * .13, .98, .06), (m * .18, .97, .10), n=4) for m in MM]), flown=A([way(D(180 - m * 32, 30), D(180 - m * 36, 34), D(180 - m * 42, 24), D(180 - m * 50, 4), n=4) for m in MM]), wing=lambda az, el=10, w=26, k=0.: A([way(D(az - m * w, el), D(az + k * .5 - m * w, el + 4), D(az + k - m * w, el - 4), D(az + k * 1.4 - m * (w + 4), el - 12), n=4) for m in MM]))
def staged(n, *steps):
    """Ways that take over from each other: (from, to, how much, ways or a function of t; None lets go). n: pieces of a chain."""
    def f(t):
        w, X = np.zeros(n), None
        for a, b, much, S in steps:
            u = float(sm(a, b, t)); S = S(t) if callable(S) else S
            if X is None and S is not None: X = A(S)
            if u <= 0: continue
            if S is None: w = w * (1 - u); continue
            if w.max() < 1e-6: X = A(S)
            else: X = X * (1 - u) + A(S) * u
            w = w * (1 - u) + np.ones(n) * A(much, float) * u
        return w, X
    return f
def blend(a, b, k): return {n: (A(a[n], float) * k + A(b[n], float) * (1 - k) if n in b and n in a else A(a.get(n, b.get(n)), float)) for n in {*a, *b}}
def thrust(k, end):
    S = shapes(); co = {**{n: v for n, v in home('stance').items() if n in M.S0 or n in EXTRA}, **{n: A(v, float) for n, v in CO.items()}}; q = 1 - k; e = end
    w = dict(hip=(-.10, .60, .62), hips=(20, -10, -52), spine=(12, 6, -58), look=(0, -8), clavR=(-30, 12), clavL=(22, 6), crown=(-20, 6), handR=pol((-.60, .46, .04)), axis=(-10, 2), gripR=(.40,), poleR=pol((-.7, .4, .5)), awayR=(-.3, -.1, -.5), arm=(1.6,), armL=(1.2,), tall=(.88,), sharp=(1.,), handL=pol((.16, -.64, -.06)), pointL=pol((0, -1, .1)), palmL=pol((-.6, 0, -.7)), poleL=pol((.6, .2, -.6)), fistL=(.05,))
    if q: w = {**blend(w, co, .55), 'axis': (-14, 0), 'arm': (1.5,)}
    a = dict(hip=(.08, -.74 + .22 * q, .74), hips=(60 - 6 * q, 10, 26), spine=(8, -10, 34), look=(0, -4), clavR=(30, -2), clavL=(-26, 2), crown=(-20, -8), handR=pol((.06, -.78, -.06)), axis=(0, -11), gripR=(.28,), poleR=pol((-.7, .1, .3)), awayR=(0, -.1, -.6), arm=(1.7,), armL=(1.25,), tall=(1.18 - .06 * q,), sharp=(1.04,), handL=pol((.34, .60, .06)), pointL=pol((.3, .9, .1)), palmL=pol((-.4, .1, -.9)), poleL=pol((.5, .1, .7)), fistL=(.05,))
    b = {**a, 'hip': (.10, -.60 + .16 * q, .92 - .04 * q), 'hips': (26 + 8 * q, 12, 36), 'spine': (20, -8, 30), 'look': (0, -5), 'clavR': (26, -2), 'clavL': (-22, 8), 'crown': (16, 4), 'handR': pol((.10, -.80, -.12)), 'axis': (6, -8), 'gripR': (.12,), 'arm': (1.55,), 'tall': (1.0,), 'sharp': (1.08,), 'handL': pol((.62, .36, .16))}
    f = {**b, 'hip': (.10, -.30 + .06 * q, .92), 'hips': (18, 10, 42), 'spine': (15, -2, 42), 'look': (-4, -6), 'clavR': (26, 0), 'clavL': (-20, 6), 'crown': (6, 8), 'handR': pol((.40, -.62, -.08)), 'axis': (66, -5), 'gripR': (-.32,), 'poleR': pol((-.4, -.5, .35)), 'awayR': (.2, -.25, -.55), 'arm': (1.5,), 'sharp': (1.08,), 'handL': pol((.54, .36, -.02)), 'pointL': pol((.5, .7, -.3)), 'fistL': (.07,)}
    g = {**{n: A(v, float) for n, v in CL2.items()}, 'hip': (.06, .06, .87), 'hips': (18, 6, 38), 'spine': (18, 0, 40), 'axis': (118, 0), 'sharp': (1.02,)}
    t1, t2, t3 = (.66, .90, 1.18) if k else (.63, .80, .99); m = {**blend(a, w, .42), 'handR': pol((-.44, -.10, -.10)), 'axis': (-3, -6)}; hold_ = {**a, 'hip': (.08, -.80 + .22 * q, .76), 'tall': (1.12 - .04 * q,)}
    c = seq(e, (.32, w, 'f'), (.37, {**w, 'hip': A(w['hip']) + A([0, .04, -.02]) * k}, 'f'), (.447, m, 'a'), (.50, a, 'h'), (.56, hold_, 'f'), (t1, b, 'h' if k else 'a'), (t2, f, 'a'), (t3, g, 'a'), base='stance2', begin=home('stance'), start='stance', wound=True, tucked=(0, 1, 7), astern=1.5, fan=.2, tuck=lambda t: .9 * float(1 - sm(.10, .30, t) + sm(t3 - .16, t3 + .12, t)), off=dict(hip=-.004, hips=-.008, spine=-.003, axis=-.01, gripR=-.004),
        pulse=Pulse(rest=-.35, extra=((-.2, -.35, 'f'), (0, -.35, 'f'), (.33, .30, 'f'), (.38, .30, 'f'), (.48, -1., 'h'), (.56, -.98, 'f'), (t1 + .01, 1.35 - .35 * q, 'h'), (t2 - .04, 1.12 - .4 * q, 'f'), (t3 + .02, -.45, 'f'), (e, -.35, 'f'), (e + .3, -.35, 'f'))), lag=.32, own=lambda t: 1 - .8 * float(sm(.38, .42, t) * (1 - sm(t1, t2, t))), swirl=[(0, (0,), 'f'), (.37, (-24,), 'f'), (.50, (0,), 'a'), (t1 + .04, (40 - 14 * q,), 'f'), (t2, (30 - 12 * q,), 'f'), (t3 + .06, (0,), 'f')], stretch=[(0, (1.,), 'f'), (.40, (1.,), 'f'), (.50, (1.30 - .12 * q,), 'f'), (t1, (1.26 - .10 * q,), 'f'), (t3, (1.,), 'f')],
        drape=(lambda F: lambda t: F(t))(staged(3, (.14, .32, .6, S['pressed']), (.385, .455, .95, S['shut']), (.555, t1, .92 - .22 * q, S['open']), (t2 - .06, t3 + .02, 0, None))), aim=dict(tent=staged(5, (.40, .47, A([.7, .85, .93, .96, .96]), S['tail']), (.57, t1 + .05, .92, S['train'](176, 0, -30, 9, 10)), (t2 - .06, t3 + .10, .93, nrm(np.diff(clipdata(M.BODY[0], 'stance2')[0][3]['tent'], axis=1)))), cloak=staged(4, (.12, .32, .55, S['wing'](196, -6, 14)), (.385, .47, .92, S['cape']), (.56, t1 + .03, .85 - .3 * q, S['flown']), (t2 - .08, t3, 0, None))),
        stream=[(0, (0, .64, 0), 'f'), (.37, (0, .5, 0), 'f'), (.40, (0, 15, 1.6), 'f'), (.51, (0, 13, 1.5), 'f'), (.60, (0, 3.0, -.8), 'f'), (t2, (0, 2.0, -.4), 'f'), (t3, (0, 1.0, 0), 'f'), (e, (0, .64, 0), 'f')], drag=[(0, (1,), 'f'), (.37, (1.2,), 'f'), (.40, (6,), 'f'), (.53, (5,), 'f'), (.68, (1.5,), 'f'), (e, (1,), 'f')], sink=.9, eddy=.5, cushion=.8, quick=[(0, (1.4,)), (.40, (1.8,)), (.54, (2.4,)), (t2, (1.5,)), (e, (1.,))], wing=44,
        cloak=[(0, REST, (0, .22, .10), 0), (.34, narrow(T.SLIM, 1.25, .08), (0, -.05, .15), 34), (.47, STREAM, (0, .50, .32), 0), (t1 + .02, narrow(T.SLIM, 1.5, .2), (0, .20, .24), -16), (t3, REST, (0, .22, .10), 0), (e, REST, (0, .22, .10), 0)])
    return c
def attack1(): return thrust(1, 1.56)
DEF['attack1'] = attack1
#@ attack1q
# also='attack1'. The thrust, compact
def attack1q(): return thrust(0, 1.24)
DEF['attack1q'] = attack1q
#@ attack2
# also='riptide' also='attack1' also='stance2' start='stance2'. THE UNDERTOW, second blow of the mix: from the coil on his left a backhand through the enemy (hit 0.50) with the whole skirt flung out into a wheel; it never stops. Full (k = 1): he goes once right round with it, slower and slower, and is in the coil on his right again, where the thrust begins. Compact (k = 0, attack2q): only as far as that coil
def turned(p, d):
    """A whole pose turned round by d degrees (to his left positive)."""
    c, s = np.cos(np.radians(d)), np.sin(np.radians(d)); r = {n: A(v, float).copy() for n, v in p.items()}
    for n in ('axis', 'handR', 'handL', 'poleR', 'poleL', 'pointL', 'palmL', 'look'):
        if n in r: r[n][0] += d
    r['hips'][2] += d
    for n in ('hips', 'spine'):
        if n in r: x, y = r[n][1], -r[n][0]; r[n][1], r[n][0] = x * c - y * s, -(x * s + y * c)
    for n in ('hip', 'awayR', 'awayL'):
        if n in r: x, y = r[n][:2]; r[n][:2] = x * c - y * s, x * s + y * c
    return r
def sweep(k, end):
    S = shapes(); q = 1 - k; e = end; ro = {n: A(v, float) for n, v in CL2.items()}; co = {**{n: A(v, float) for n, v in I0.items()}, **{n: A(v, float) for n, v in CO.items()}, 'arm': A((1.,)), 'armL': A((1.,)), 'sharp': A((1.,))}
    w = dict(hip=(.10, .34, .82), hips=(14, 14, 62), spine=(12, 8, 62), look=(-8, -7), clavR=(30, 2), clavL=(-26, 4), crown=(-14, 12), handR=pol((.62, -.06, .06)), axis=(152, 8), gripR=(-.38,), poleR=pol((-.1, -.7, .4)), awayR=(.3, -.3, -.5), arm=(1.5,), armL=(1.2,), tall=(.92,), sharp=(1.,), handL=pol((.40, .46, -.10)), pointL=pol((.3, .9, .1)), palmL=pol((-.4, .1, -.9)), poleL=pol((.5, .1, .7)), fistL=(.05,))
    if q: w = {**blend(w, ro, .5), 'axis': (142, 5)}
    a = dict(hip=(-.12, -.10 + .04 * q, .96 - .04 * q), hips=(8, -16, -10), spine=(10, -8, -22), look=(4, -7), clavR=(-2, 10), clavL=(16, 6), crown=(8, 10), handR=pol((-.10, -.88, .02)), axis=(3, -17), gripR=(-.34,), poleR=pol((-.6, .1, -.6)), awayR=(-.1, -.3, -.5), arm=(1.65,), armL=(1.35,), tall=(1.06,), sharp=(1.12,), handL=pol((.70, .34, .10)), pointL=pol((.3, .9, .1)), palmL=pol((-.4, .1, -.9)), poleL=pol((.5, .1, .7)), fistL=(.05,))
    b = dict(hip=(-.12, .02, .94), hips=(12, -14, -50 + 8 * q), spine=(12, -6, -52 + 10 * q), look=(10, -7), clavR=(-22, 8), clavL=(20, 4), crown=(6, 10), handR=pol((-.80, -.02, .04)), axis=(-108 + 20 * q, -4), gripR=(-.44,), poleR=pol((-.2, .6, -.6)), awayR=(-.3, .2, -.5), arm=(1.5,), armL=(1.25,), tall=(1.,), sharp=(1.12,), handL=pol((.46, -.40, .06)), pointL=pol((.5, -.7, .1)), palmL=pol((-.6, .1, -.7)), poleL=pol((.6, .2, -.6)), fistL=(.05,))
    if k:
        b2 = {**b, 'hip': (-.06, .02, 1.00), 'hips': (3, -5, -50), 'spine': (5, -3, -46), 'look': (0, -7), 'handL': pol((.52, -.30, .10))}; m1, m2 = {**blend(b2, co, .7), 'hip': (-.05, .04, 1.0)}, {**blend(b2, co, .3), 'hip': (-.04, .08, .93)}
        P_ = [(.585, b, 'a'), (.70, turned(b2, -85), 'a'), (.84, turned(m1, -190), 'a'), (1.00, turned(m2, -290), 'a'), (1.22, turned({**co, 'hips': (20, -4, -34), 'axis': (-56, -6)}, -360), 'a')]; last = turned({n: v for n, v in CO.items()}, -360); r0, r1, tl = .60, .98, 1.24
    else: P_ = [(.585, b, 'a'), (.73, {**b, 'hips': (14, -10, -50), 'spine': (13, -4, -46), 'axis': (-112, -5), 'handR': pol((-.76, .06, -.02)), 'hip': (-.10, .07, .92), 'arm': (1.35,)}, 'f'), (.98, {**co, 'hips': (20, -5, -34), 'spine': (19, 1, -30), 'axis': (-60, -6)}, 'a')]; last = dict(CO); r0, r1, tl = .60, .84, 1.02
    c = {}; yaw = lambda t: float(c['hips'](t)[2]); HANG_, HANG2 = (nrm(np.diff(clipdata(M.BODY[0], n)[0][3]['tent'], axis=1)) for n in ('stance', 'stance2'))      # how the tentacles hang in the coils he ends and begins in: held and led there, or one of them swings right round
    c.update(seq(e, (.32, w, 'f'), (.38, {**w, 'hips': A(w['hips']) + A([0, 0, 4 * k]), 'axis': A(w['axis']) + A([5 * k, 0])}, 'f'), (.50, a, 'a'), *P_, begin=home('stance2'), end={**home('stance'), **last}, start='stance2', wound=True, tucked=(0, 1, 7), astern=1.5, fan=.2, tuck=lambda t: .9 * float(1 - sm(.10, .30, t) + sm(tl - .14, tl + .12, t)), off=dict(hip=-.02, hips=-.014, spine=-.007),
        pulse=Pulse(rest=-.35, extra=((-.2, -.35, 'f'), (0, -.35, 'f'), (.34, .40, 'f'), (.39, .40, 'f'), (.44, .1, 'f'), (.52, 1.15 - .25 * q, 'h'), (r1 - .06, .95 - .35 * q, 'f'), (tl + .04, -.45, 'f'), (e, -.35, 'f'), (e + .3, -.35, 'f'))), lag=.30, own=lambda t: 1 - .7 * float(sm(.40, .44, t) * (1 - sm(r1, tl, t))), swirl=[(0, (0,), 'f'), (.39, (-26,), 'f'), (.52, (30,), 'a'), (.62, (52 - 16 * q,), 'f'), (r1, (40 - 14 * q,), 'f'), (tl + .1, (0,), 'f')], stretch=[(0, (1.,), 'f'), (.41, (1.,), 'f'), (.52, (1.32 - .14 * q,), 'f'), (r1, (1.22 - .10 * q,), 'f'), (tl, (1.,), 'f')],
        drape=staged(3, (.12, .33, .7, S['wrapped'](-1)), (.40, .50, .93, S['spin'](1)), (.62, r1, .86, S['spin'](1, -12)), (r1, tl + .06, 0, None)), aim=dict(tent=staged(5, (-.2, -.1, .75, HANG2), (.40, .50, A([.75, .85, .93, .96, .96]), lambda t: S['train'](yaw(t) + 152 + 60 * float(sm(r1 - .10, tl, t)), -100 * (1 - float(sm(r1 - .10, tl, t))), -26, 8, 4)), (r1 - .04, tl + .10, .93, HANG_)), cloak=staged(4, (.12, .33, .55, lambda t: S['wing'](yaw(t) + 158, -10, 14, 40)), (.40, .50, .92, lambda t: S['wing'](yaw(t) + 170, 10, 17, 35)), (r1 - .04, tl + .02, 0, None))),
        stream=[(0, (0, .64, 0), 'f'), (.38, (0, .64, 0), 'f'), (.44, (0, 3.5, .4), 'f'), (.60, (0, 1.5, -.6), 'f'), (r1, (0, 1.2, -.3), 'f'), (e, (0, .64, 0), 'f')], drag=[(0, (1,), 'f'), (.38, (1.2,), 'f'), (.44, (3.5,), 'f'), (.60, (2.4,), 'f'), (r1, (1.5,), 'f'), (e, (1,), 'f')], sink=.9, eddy=.4, cushion=.8, quick=[(0, (1.4,)), (.40, (1.8,)), (.54, (2.4,)), (r1, (1.6,)), (e, (1.,))], wing=44,
        cloak=[(0, REST, (0, .22, .10), 0), (.34, narrow(T.SLIM, 1.25, .08), (0, .05, .15), -34), (.50, narrow(T.SLIM, 1.6, .2), (0, .30, .3), 30), (r1, narrow(T.SLIM, 1.5, .16), (0, .22, .22), 24), (tl + .08, REST, (0, .22, .10), 0), (e, REST, (0, .22, .10), 0)])); c['home'] = 'stance'; return c
def attack2(): return sweep(1, 1.56)
DEF['attack2'] = attack2
#@ attack2q
# also='attack2'. The sweep, compact: no turn right round
def attack2q(): return sweep(0, 1.24)
DEF['attack2q'] = attack2q
#@ shroud_idle
# W: cloak and bell shut into one drop. The trident hangs straight down inside it, prongs in the bell, both arms down along the body; his left wing over his right. It breathes with small quick pulses
SD = dict(hip=(0, .04, 1.12), hips=(5, 0, -5), spine=(20, 0, -5), look=(0, -20), clavR=(18, -8), clavL=(18, -8), crown=(-18, 18), axis=(140, -74), handR=pol((.04, .03, -.48)), gripR=(.05,), awayR=(-.4, -.1, -.3), poleR=pol((-.10, .7, -.05)), handL=pol((-.03, .03, -.50)), pointL=pol((-.05, -.10, -1)), palmL=pol((.5, -.8, 0)), poleL=pol((.10, .7, -.05)), fistL=(.5,), sharp=(.36,), tall=(.90,))
FOLDED = {'C': [(0, .31, 1.21), (0, .42, .88), (0, .52, .55), (0, .57, .22)], '1': [(.38, .20, 1.33), (.51, .10, .99), (.55, -.04, .66), (.50, -.14, .32)], '2': [(.44, -.14, 1.45), (.32, -.36, 1.17), (.08, -.46, .90), (-.14, -.47, .60)], '3': [(.10, -.22, 1.74), (-.26, -.30, 1.55), (-.40, -.30, 1.19), (-.36, -.34, .80)]}
def drop(k=1., low=0., open_=0., neck=1.):
    """The cloak shut all round: the front ribs cross the chest to the other shoulder, the next ones cross lower down in the middle, his left over his right. k: how wide below the chest, open_: how far the front ribs swing back out, neck: how close the collar lies."""
    return {(n if n == 'C' else m + n): [((-1 if m == 'R' else 1) * x * g + (-1 if m == 'R' else 1) * open_ * (j + 1) / 4 * (n in '23'), y * g * (neck + (1 - neck) * min(1, j / 2.) if n == '3' else 1) + (.04 if m == 'R' and n in '23' else 0), z + low * (j + 1) / 4) for j, (x, y, z) in enumerate(v) for g in (1 + (k - 1) * min(1, (j + .4) / 1.5) * (.25 if n == '3' and k > 1 else 1),)] for n, v in FOLDED.items() for m in ('L', 'R')}
IN = dict(inside=True, tucked=tuple(range(8)), fan=.12); TIN = A([.8, .8, .6, .4, .3, .3, .4, .6])      # in the shut drop all tentacles run down inside the bell and leave it as one stream
BUD = A([-8., -12., -20.])      # the shut bell is a bud: fuller at the waist, drawn together below
CAPE = A([.17, .18, .19, .19, .20, .21, .22])      # how far each rib lies off the bell, his right to his left: left wing on top
TS_ = 1.2
def shroud_idle():
    s = {k: A(v, float) for k, v in SD.items()}; L = lambda *k: (lambda f: lambda t: f(t % TS_)[0])(ch(*[(a + d, *b) for d in (-TS_, 0, TS_) for a, *b in k])); g = L((0, 0, 'f'), (.62, 1, 'f'), (.80, -.35, 'f'))
    return clip(TS_, True, {**I0, **SD}, pulse=Pulse((0, .02, .62, .16), T=TS_, rest=-.90, shut=6.), bud=lambda t: BUD, lag=.8, **IN, astern=.5, tuck=lambda t: TIN, stream=lambda t: A([0, .25, 0]), eddy=.18, gather=2.6, gap=1.6, sink=.95, cushion=.70, hip=lambda t: s['hip'] + A([0, 0, -.05 * g(t)]), hips=lambda t: s['hips'] + A([1.5 * g(t), 0, 0]), spine=lambda t: s['spine'] + A([1.5 * g(t - .03), 0, 0]),
        cloak=[(0, drop(), (0, .03, 0), 0), (.62, drop(1.3), (0, .03, .06), 0), (.80, drop(.95), (0, .03, 0), 0), (TS_, drop(), (0, .03, 0), 0)], cape=CAPE, bend=84, flutter=.012, lift=0, quick=(1.6,))
DEF['shroud_idle'] = shroud_idle
#@ shroud_glide
# the shut drop on its way, also='shroud_idle', the fastest he swims. Head first, narrow, short hard pulses, everything behind him one stream
TV_ = .60
SV = dict(SD, hip=(0, .12, .72), hips=(66, 0, 0), spine=(4, 0, 0), look=(0, -9), crown=(-22, 20), axis=(179, -13), handR=pol((.03, .44, -.24)), handL=pol((-.03, .44, -.24)), poleR=pol((-.2, .05, .7)), poleL=pol((.2, .05, .7)), pointL=pol((-.05, 1, -.4)), awayR=(-.4, 0, .1))
def shroud_glide():
    s = {k: A(v, float) for k, v in SV.items()}; L = lambda *k: (lambda f: lambda t: f(t % TV_)[0])(ch(*[(a + d, *b) for d in (-TV_, 0, TV_) for a, *b in k])); go = L((.25, 0, 'f'), (.42, 1, 'f')); g = L((0, 0, 'f'), (.25, 1, 'f'), (.36, -.5, 'f'))
    return clip(TV_, True, {**I0, **SV}, pulse=Pulse((0, .15, .25, .11), T=TV_, rest=-.85, shut=2.), bud=lambda t: BUD * A([3., 1.6, 1.]), lag=.7, stream=lambda t: A([0, SPEED * 1.2, 0]), eddy=.6, sink=.5, jet=3., gather=1.8, pull=2.2, gap=1.6, hip=lambda t: s['hip'] + A([0, -.20 * go(t), .05 * go(t - .03)]), hips=lambda t: s['hips'] + A([-4 * g(t - .02), 0, 0]), spine=lambda t: s['spine'] + A([4 * g(t), 0, 0]),
        cloak=[(0, drop(.88, neck=.8), (0, .10, .05), 0), (TV_, drop(.88, neck=.8), (0, .10, .05), 0)], cape=CAPE + .09, bend=84, flutter=.02, lift=0, quick=(2.,))
DEF['shroud_glide'] = shroud_glide
#@ shroud_in
# 0.2 s: the wings go up and over the shoulders and slam shut, the bell with them
def shroud_in():
    over = drop(1.35, .22, .75)
    return seq(.20, (.085, {**SD, 'hip': (0, .05, .84), 'hips': (12, 0, -8), 'spine': (20, 0, -10), 'axis': (-170, -60), 'sharp': (.55,)}, 'a'), begin=home('idle'), base='shroud_idle', start='idle', wing=44, off={}, pulse=Pulse(rest=-.80, extra=((-.2, -.45, 'f'), (0, -.45, 'g'), (.075, .75, 'f'), (.17, -.95, 'h'), (.20, -.85, 'f'), (.4, -.8, 'f'))), lag=.3, **IN, astern=.5, tuck=lambda t: TIN * float(sm(0, .1, t)), stream=[(0, (0, .64, 0)), (.2, (0, .40, 0))], drag=[(0, (1.5,)), (.1, (3,)), (.2, (2.5,))], gather=1.5, sink=.95, eddy=.4, cushion=.7, gap=1.6, quick=[(0, (2.7,))], cape=CAPE, bend=84,
        cloak=[(0, REST0, (0, .22, .10), 0), (.075, over, (0, .05, .05), 0), (.15, drop(), (0, .03, 0), 0), (.20, drop(), (0, .03, 0), 0)])
DEF['shroud_in'] = shroud_in
#@ flare
# out of the shut drop everything at once: bell, cloak, tentacles, arms. The picked still (Hunter) stands after a tenth of a second, held, his biggest shape
def flare():
    b = {n: v for n, v in M.still('A_burst').items() if n in S0}; b.update(hip=(0, -.10, .98), hips=(20, 0, 0), spine=(12, 0, 0), look=(0, -4), crown=(16, 8), clavR=(6, 8), clavL=(6, 8), tall=(.95,), sharp=(1.12,), arm=(1.3,)); h = A(b['handR'], float); b['handR'] = (h[0], h[1], .66)
    return seq(.50, (.075, b, 'G'), (.21, {**b, 'hip': (0, -.08, .92), 'hips': (17, 0, 0), 'spine': (15, 0, 0), 'tall': (.98,)}, 'a'), (.37, {'axis': (-134, 0), 'handR': pol((-.40, -.04, -.36)), 'hip': (0, .02, .94), 'palmL': pol((-.7, .3, .7))}, 'a'), begin=home('shroud_idle'), start='shroud_idle', wing=42, off=dict(hip=-.012, hips=-.008, axis=.02, handL=.012, palmL=.02, pointL=.015),
        pulse=Pulse(rest=-.45, extra=((-.2, -.80, 'f'), (0, -.80, 'g'), (.085, 1.40, 'h'), (.24, 1.25, 'f'), (.44, -.50, 'f'), (.49, -.45, 'f'), (.7, -.45, 'f'))), lag=.25, spray=[(0, (4., 1.)), (.04, (11., 3.)), (.12, (6., 2.)), (.24, (1., .4)), (.34, (0., 0.))], stream=[(0, (0, .64, 0)), (.5, (0, .64, 0))], drag=[(0, (3,)), (.12, (3,)), (.24, (1.3,)), (.36, (2.,)), (.5, (1.2,))], sink=.7, eddy=.5, cushion=.8, quick=[(0, (2.8,)), (.12, (3.,)), (.24, (1.5,)), (.5, (1.5,))], cape=lambda t: CAPE * (1 - sm(0, .06, t)) + .22 * sm(0, .06, t),
        cloak=[(0, drop(), (0, .03, 0), 0), (.06, T.TRAP, (0, 0, .15), 0), (.24, T.TRAP, (0, .04, .05), 0), (.50, REST0, (0, .22, .10), 0)])
DEF['flare'] = flare
#@ ink
# E, Undertow: the bell fills while he winds back, one squeeze lifts him, he turns over in the air and drives the trident down (0.30, the picked still); bell and tentacles are flung up above him, the cloak in one spiral
def ink():
    b = {n: v for n, v in M.still('B_ink').items() if n in S0}; h = A(b['handR'], float); b.update(hip=(.06, .10, .78), hips=(76, 16, 30), spine=(18, 8, 24), look=(0, -30), clavR=(16, 0), clavL=(-12, 4), crown=(14, -8), handR=(h[0] - 30, -24, .56), gripR=(-.40,), axis=(58, -50), awayR=(.10, 0, -.5), roll=(-60,), tall=(1.12,), sharp=(1.22,), arm=(1.7,))
    up = dict(hip=(-.06, .22, .82), hips=(-6, -10, -36), spine=(-4, -6, -38), look=(0, -8), clavR=(-18, 12), clavL=(20, 2), crown=(-12, 12), axis=(-160, 40), handR=pol((-.46, .10, .12)), gripR=(-.20,), poleR=pol((-.6, .6, -.3)), awayR=(-.1, .1, .3), handL=pol((.10, -.56, .04)), pointL=pol((.1, -1, .2)), tall=(.92,), arm=(1.4,))
    top = {**b, 'hip': (0, .06, 1.42), 'hips': (30, 4, 0), 'spine': (4, 2, -4), 'axis': (-20, 75), 'handR': pol((-.22, -.10, .56)), 'gripR': (-.25,), 'awayR': (-.2, .1, .2), 'poleR': pol((-.7, .2, .1)), 'handL': pol((.36, -.40, .10)), 'pointL': pol((.5, -.8, .2)), 'tall': (1.14,), 'sharp': (1.1,)}
    return seq(.75, (.125, up, 'f'), (.205, top, 'a'), (.295, b, 'h'), (.395, {**b, 'hip': (.06, .08, .82), 'tall': (1.,), 'hips': (72, 16, 32)}, 'f'), (.495, {'axis': (-120, 0), 'hip': (.02, .05, .98), 'hips': (30, 4, 4), 'arm': (1.3,), 'handL': pol((.46, .14, -.12)), 'poleL': pol((.5, .8, -.2)), 'pointL': pol((.9, .1, -.4)), 'palmL': pol((-.2, .2, -.95))}, 'a'), off=dict(hip=-.006, hips=-.008, handL=.035, poleL=.035, pointL=.035, palmL=.035), start='idle', wing=40, soft=((('upperarm_L', 'forearm_L', 'forearm_twist_L', 'hand_L'), 30),),
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.125, 1.15, 'f'), (.195, -.95, 'h'), (.245, -.9, 'f'), (.305, 1.35, 'h'), (.46, 1.2, 'f'), (.67, -.5, 'f'), (.72, -.45, 'f'), (.9, -.45, 'f'))), lag=.32, own=lambda t: 1 - .8 * float(sm(.13, .16, t) * (1 - sm(.40, .60, t))), swirl=[(0, (0,), 'f'), (.125, (-30,), 'f'), (.21, (0,), 'a'), (.35, (55,), 'f'), (.46, (50,), 'f'), (.70, (0,), 'f')], tuck=lambda t: .9 * float(sm(0, .1, t) * (1 - sm(.20, .28, t)) + sm(.5, .62, t) * (1 - sm(.66, .75, t))), tucked=(0, 1, 2, 7), astern=1.2, fan=.2,
        stream=[(0, (0, .64, 0), 'f'), (.13, (0, .64, 0), 'f'), (.16, (0, 3, -9), 'f'), (.21, (0, 5, -5), 'f'), (.25, (0, 5, 7), 'f'), (.31, (0, 4, 8), 'f'), (.44, (0, 1.5, 2), 'f'), (.62, (0, 1.2, -1), 'f'), (.75, (0, .64, 0), 'f')], drag=[(0, (1,), 'f'), (.13, (1.2,), 'f'), (.16, (4.5,), 'f'), (.32, (4,), 'f'), (.46, (1.4,), 'f'), (.6, (2,), 'f'), (.75, (1.2,), 'f')], sink=.9, eddy=.5, quick=[(0, (1.6,)), (.2, (2.2,)), (.36, (2.2,)), (.5, (1.5,)), (.75, (1.4,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.12, narrow(T.SLIM, 1.3, .1), (0, -.05, .15), 34), (.21, STREAM, (0, .30, .1), 0), (.30, INK, (-.15, .10, 0), 24), (.45, INK, (-.15, .15, -.10), 34), (.75, REST0, (0, .22, .10), 0)])
INK = {'C': [(.06, .38, 1.34), (.20, .70, 1.24), (.42, .98, 1.16), (.70, 1.20, 1.08)], 'L1': [(.36, .34, 1.36), (.60, .62, 1.28), (.80, .92, 1.20), (.94, 1.24, 1.12)], 'L2': [(.54, .18, 1.50), (.82, .38, 1.54), (1.04, .66, 1.56), (1.18, .98, 1.54)], 'L3': [(.60, .08, 1.70), (.90, .20, 1.92), (1.14, .42, 2.12), (1.26, .72, 2.26)], 'R1': [(-.20, .38, 1.30), (-.24, .72, 1.18), (-.14, 1.06, 1.08), (.08, 1.36, 1.0)], 'R2': [(-.40, .32, 1.38), (-.56, .62, 1.26), (-.56, .98, 1.14), (-.40, 1.32, 1.04)], 'R3': [(-.54, .22, 1.52), (-.82, .50, 1.44), (-.94, .88, 1.34), (-.88, 1.30, 1.26)]}
DEF['ink'] = ink
#@ dark
# R, Undertow: down into a huge full bell, one pulse carries him high, turning out of it with the trident over his head; at 0.40 everything bursts open (the picked still), he hangs there, then sinks with the bell as a parachute while the dark falls
def dark():
    b = {n: v for n, v in M.still('B_dark').items() if n in S0}; b.update(hip=(0, 0, 1.95), crown=(16, 4), clavR=(0, 16), clavL=(0, 16), look=(0, -16), tall=(1.08,), sharp=(1.12,), arm=(1.3,))
    low = dict(hip=(0, .08, .62), hips=(28, 6, -34), spine=(30, 4, -34), look=(0, -18), axis=(-150, -4), handR=pol((-.38, .0, -.40)), handL=pol((.02, -.52, -.26)), crown=(-14, 12), clavL=(16, 0), tall=(.90,))
    mid = {**b, 'hip': (0, .03, 1.45), 'hips': (6, -4, 0), 'spine': (0, 8, 10), 'axis': (-104, 14), 'handR': pol((-.26, -.30, .32)), 'gripR': (.06,), 'poleR': pol((-.7, .1, -.3)), 'onL': (0,), 'handL': pol((.12, -.42, .32)), 'pointL': pol((-.3, -.4, .8)), 'tall': (1.18,)}
    return seq(.85, (.155, low, 'f'), (.285, mid, 'a'), (.385, b, 'a'), (.55, {**b, 'hip': (0, 0, 1.90), 'tall': (1.,), 'hips': (-8, -11, 28), 'spine': (-14, 15, 43)}, 'f'), (.70, {'axis': (-136, 4), 'handR': pol((-.46, -.30, -.04)), 'awayR': (-.1, -.6, .05), 'poleR': pol((-.7, .3, -.2)), 'hip': (0, .03, 1.42), 'gripR': (.05,), 'handL': pol((.44, -.30, -.10))}, 'a'), off=dict(hip=-.008, hips=-.006), start='idle', wing=40,
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.155, 1.25, 'f'), (.235, -.98, 'h'), (.315, -.9, 'f'), (.39, 1.40, 'h'), (.565, 1.28, 'f'), (.74, -.5, 'f'), (.80, -.45, 'f'), (1., -.45, 'f'))), lag=.30, own=lambda t: 1 - .8 * float(sm(.16, .19, t) * (1 - sm(.36, .5, t))), swirl=[(0, (0,), 'f'), (.155, (-36,), 'f'), (.24, (0,), 'a'), (.43, (70,), 'f'), (.58, (64,), 'f'), (.80, (0,), 'f')], tuck=lambda t: A([.9, .9, .9, .7, .6, .6, .7, .9]) * float(sm(.52, .62, t) * (1 - sm(.79, .85, t))) + A([.9, .9, 0, 0, 0, 0, 0, 0]) * float(sm(0, .1, t) * (1 - sm(.32, .40, t))), tucked=tuple(range(8)), astern=2.4, fan=.2,
        spray=[(0, (0., 0.)), (.34, (0., 0.)), (.39, (7., 2.)), (.47, (4., 1.5)), (.60, (.8, 1.2)), (.72, (0., 0.))], stream=[(0, (0, .64, 0), 'f'), (.16, (0, .64, 0), 'f'), (.18, (0, 0, -11), 'f'), (.30, (0, 0, -7), 'f'), (.39, (0, 0, 0), 'f'), (.56, (0, .3, .8), 'f'), (.70, (0, .5, 2.0), 'f'), (.85, (0, .64, 0), 'f')], drag=[(0, (1,), 'f'), (.16, (1.2,), 'f'), (.19, (4,), 'f'), (.45, (2.5,), 'f'), (.60, (1.4,), 'f'), (.72, (2,), 'f'), (.85, (1.2,), 'f')], sink=.9, eddy=.5, quick=[(0, (1.5,)), (.2, (2.,)), (.42, (2.4,)), (.58, (1.4,)), (.85, (1.4,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.15, narrow(T.SLIM, 1.25, .08), (0, .05, .10), 34), (.25, STREAM, (0, .05, -.1), 0), (.385, DARK, (0, 0, .12), -14), (.54, DARK, (0, 0, .16), -24), (.63, narrow(DARK, .85, .55), (0, .05, .24), -8), (.74, narrow(T.SLIM, 1.5, .12), (0, .15, .20), 0), (.85, REST0, (0, .22, .10), 0)])
DARK = {'C': [(0, .38, 1.36), (.14, .72, 1.30), (.38, 1.0, 1.28), (.70, 1.20, 1.28)], 'L1': [(.34, .32, 1.40), (.70, .44, 1.38), (1.06, .44, 1.38), (1.38, .32, 1.40)], 'L2': [(.54, .10, 1.52), (.90, -.02, 1.54), (1.20, -.26, 1.56), (1.42, -.56, 1.60)], 'L3': [(.64, -.04, 1.62), (1.00, -.22, 1.64), (1.30, -.50, 1.66), (1.52, -.84, 1.68)], 'R1': [(-.28, .40, 1.34), (-.44, .76, 1.28), (-.44, 1.14, 1.26), (-.26, 1.48, 1.26)], 'R2': [(-.50, .28, 1.42), (-.80, .56, 1.38), (-.98, .90, 1.36), (-1.00, 1.26, 1.36)], 'R3': [(-.62, .12, 1.54), (-1.00, .30, 1.52), (-1.32, .60, 1.50), (-1.50, .98, 1.50)]}
DEF['dark'] = dark
#@ stunned
# the pulse fails: he hangs on his back in the water like something dead, head and arms fallen open, the bell limp under him. Every 2.4 s it tries once, weakly, and gives up
TD_ = 2.4
LIMP = {'C': [(0, .30, 1.24), (0, .40, .94), (0, .46, .62), (0, .48, .30)], '1': [(.34, .28, 1.28), (.52, .36, 1.00), (.62, .40, .70), (.66, .42, .38)], '2': [(.56, .16, 1.44), (.82, .22, 1.22), (.98, .26, .96), (1.06, .28, .66)], '3': [(.60, .06, 1.68), (.92, .12, 1.56), (1.18, .20, 1.36), (1.34, .28, 1.08)]}
def stunned():
    w = lambda t, lag=0, n=1: wave(t - lag, TD_ / n); g = (lambda f: lambda t: f(t % TD_)[0])(ch(*[(a + d, *b) for d in (-TD_, 0, TD_) for a, *b in ((.55, 0, 'f'), (.85, 1, 'a'), (1.7, 0, 'f'))]))
    return clip(TD_, True, I0, pulse=Pulse((.15, .10, .55, .22), T=TD_, rest=-.35, shut=2.2), lag=1.5, sag=lambda t: A([[8, 6, 0], [-6, -4, 0], [-10, 4, 10], [4, 8, 12], [14, 4, 0], [2, -6, -8], [12, 10, 6], [-4, 6, 4]]) * (1 + .3 * w(t)), stream=lambda t: A([.10 * w(t, .2), .10, -1.6]), pull=1.6, eddy=.45, sink=1.1, gather=.1, cushion=.75, inside=True, own=lambda t: 0., curls=lambda t: (.03, (12, -22, -40, -30, -10, 24, 52, 40), (95, 80, 120, 60, 110, 70, 130, 100), (.60, .66, .80, .92, .50, .56, .86, .74)), strew=lambda t: A([[.5, -.5, 0], [-.6, -.4, 0], [-1.0, -.6, 0], [-1.0, -1.0, 0], [-.3, -1.5, 0], [.4, -1.5, 0], [1.1, -.9, 0], [1.0, -.4, 0]]) * (1 + .25 * w(t, .4)), coil=(1.6, -2., 1.8, -1.6, 2.2, -2.2, 1.8, -1.6),
        hip=lambda t: A([.05 * w(t), -.16 + .03 * w(t, .5), .86 + .05 * w(t, .3) + .07 * g(t)]), hips=lambda t: A([-50 + 4 * w(t, .2) - 5 * g(t), 12 + 5 * w(t), 6 + 5 * w(t, .4)]), spine=lambda t: A([-26 + 3 * w(t, .1) - 6 * g(t - .05), 8 + 4 * w(t, .2), -4 + 4 * w(t, .5)]), look=lambda t: A([14 + 10 * w(t, .5), 62 + 5 * w(t, .3)]), crown=lambda t: A([-10 + 4 * w(t, .3), 14]), clavR=(-14, -6), clavL=(-14, -6),
        handR=lambda t: pol((-.52, .16 + .03 * w(t, .3), -.16)), axis=lambda t: A([-128 + 6 * w(t, .5), -46 + 4 * w(t, .7)]), gripR=(-.36,), poleR=pol((-.3, .6, -.7)), awayR=(-.2, -.4, .6), handL=lambda t: pol((.50, -.12 + .05 * w(t, .4), .20 + .06 * w(t, .6))), pointL=lambda t: pol((.85, .25, -.35 + .2 * w(t, .7))), palmL=pol((.2, -.3, .9)), poleL=pol((.2, .6, -.8)), fistL=(.18,), cloak=[(0, LIMP, (0, .05, -.25), 0), (TD_, LIMP, (0, .05, -.25), 0)], flutter=.05, cape=None, quick=(.8,))
DEF['stunned'] = stunned
#@ die
# start='idle'. "The last light" (yolowen, 2026-12-30: big, about 5 s; picked direction 1 of three; stills hadal_fall_poses.py la to ld). The blow shuts him, one last pulse tears him open and throws him up and back (0.26), the lance leaves his hand; he sinks on his back, all that is soft on him floats above him (0.98) and settles (1.7), the cloak open under him. His jelly has come (the game: hadalfall.js): he reaches up into its light (2.1) and holds it for three beats; at 3.3 it is out: the hand sinks, the head rolls aside (3.9). Then he is black sand (the game)
def fallways():
    f180 = lambda a, k: ((a + 180) % 360 - 180) * k * (0 if abs(a) == 180 else 1); rb = lambda *r: np.stack([way(*[D(a + t, el) for t, el in r], n=3) for a in RA])
    def up(rows):
        o = []
        for a in RA:
            q = []
            for b, e2, w in rows: b = nrm(A(b, float)); e2 = A(e2, float); e2 = nrm(e2 - b * (e2 @ b)); e1 = np.cross(b, e2); e1 = e1 if e1[0] >= 0 else -e1; r = np.radians(a); q.append(nrm(b + (e1 * np.sin(r) + e2 * np.cos(r)) * w))
            o.append(np.stack(q))
        return np.stack(o)
    return dict(ribs=[rb((0, 14), (0, -6), (0, -30)), up((((0, -.62, .50), (0, .5, .8), .60), ((0, -.60, .72), (0, .4, .7), .46), ((0, -.42, .88), (0, .4, .6), .36))), np.stack([way(D(f180(a, .55), 6), D(f180(a, .605), -4), D(f180(a, .66), -6), n=3) for a in RA])],
        cloak=[A([way(D(180 - m * 40, 26), D(180 - m * 46, 34), D(180 - m * 52, 24), D(180 - m * 58, 4), n=4) for m in MM]), A([way((m * .80, .50, .10), (m * .74, .46, .44), (m * .56, .36, .72), (m * .46, .30, .78), n=4) for m in MM]), A([way(D(180 - m * 84, 0), D(180 - m * 84, 0), D(180 - m * 84, 0), D(180 - m * 84, 0), n=4) for m in MM])],
        tent=[A([way((.30 * s, -.55, -.80), (.22 * s, -.78, -.60), (.16 * s, -.94, -.28), (.20 * s + .1, -.97, .0), (.32 * s + .2, -.92, .2)) for s in SA]), A([way((.24 * s, -.86, .30), (.20 * s, -.70, .66), (.15 * s + .1, -.40, .90), (.16 * s + .2, -.16, .96), (.30 * s + .3, .10, .90)) for s in SA]), A([way(D(13 * s, -10), D(12 * s + 6.8, -3), D(10 * s + 17, 0), D(12 * s + 27, 0), D(20 * s + 41, 0)) for s in SA])])
def die():
    W = fallways(); LAY = 1.42
    curl = dict(hip=(0, .10, .84), hips=(26, 0, -6), spine=(38, 0, -8), look=(0, -30), clavR=(18, 0), clavL=(18, 0), crown=(-20, -4), handR=pol((-.44, -.24, -.10)), axis=(-130, 6), handL=pol((.34, -.40, -.06)), pointL=pol((.1, -.8, .3)), palmL=pol((-.7, .3, 0)), poleL=pol((.7, .3, -.5)), fistL=(.3,), tall=(.90,))
    torn = dict(hip=(0, .30, 1.45), hips=(-40, 6, -10), spine=(-34, 4, -8), look=(0, 48), crown=(20, 20), clavR=(-14, 14), clavL=(-14, 16), handR=pol((-.60, .16, .12)), handL=pol((.60, .02, .26)), pointL=pol((.8, 0, .5)), palmL=pol((0, -.8, .4)), poleL=pol((.4, .5, -.7)), fistL=(.04,), tall=(1.12,), arm=(1.15,), armL=(1.15,))
    hang = {**torn, 'hip': (0, .36, 1.50), 'hips': (-52, 4, -10), 'spine': (-26, 2, -8), 'look': (0, 60), 'handR': pol((-.56, .10, .26)), 'handL': pol((.54, -.02, .38)), 'tall': (1.05,)}
    sink = dict(hip=(0, .24, .36), hips=(-76, 0, -10), spine=(-4, 0, -6), look=(0, 74), crown=(-16, 14), clavR=(6, 4), clavL=(6, 6), handR=pol((-.42, -.02, .44)), handL=pol((.36, -.10, .52)), pointL=pol((.3, -.2, .9)), palmL=pol((-.5, -.6, .1)), poleL=pol((.8, .4, -.2)), fistL=(.12,), tall=(1.02,))
    lain = dict(hip=(0, .10, -.56), hips=(-84, 0, -8), spine=(2, 0, -6), look=(0, 76), crown=(-10, 26), clavR=(4, 0), clavL=(4, 8), handR=pol((-.58, .10, -.08)), handL=pol((.48, -.04, .14)), pointL=pol((.6, .1, .5)), palmL=pol((-.2, -.6, .6)), poleL=pol((.6, .4, -.5)), fistL=(.16,), tall=(1.,))
    reach = {**lain, 'spine': (6, 0, -7), 'clavL': (4, 20), 'handL': pol((.14, -.16, .60)), 'pointL': pol((.1, -.1, 1)), 'palmL': pol((-.5, -.8, 0)), 'poleL': pol((.9, .3, .1)), 'fistL': (.08,), 'crown': (4, 24), 'armL': (1.12,)}
    faint = {**reach, 'spine': (4, 0, -7), 'clavL': (4, 14), 'handL': pol((.18, -.13, .55)), 'fistL': (.20,), 'pointL': pol((.24, -.18, .9)), 'crown': (-6, 22), 'armL': (1.05,)}
    gone = {**lain, 'look': (62, 30), 'crown': (-30, 14), 'handL': pol((.60, .02, -.08)), 'pointL': pol((.7, .3, -.2)), 'palmL': pol((0, -.2, .95)), 'poleL': pol((.4, .4, -.7)), 'fistL': (.22,)}
    grip = lambda ax, tip: (*ax, *(A(tip, float) - vec(ax) * 1.5)); LN = ch((0, grip((-115, 30), (-1.7, .1, 2.1)), 'f'), (.26, grip((-115, 34), (-1.85, .15, 2.35)), 'f'), (.50, grip((-100, 26), (-2.0, 0, 2.55)), 'f'), (.92, grip((-66, -26), (-1.85, -.50, .60)), 'f'), (1.10, grip((-50, -24), (-1.62, -.86, .06)), 'h'), (1.34, grip((-30, 0), (-1.32, -1.05, .07)), 'h'), (1.42, grip((-29, 2.5), (-1.31, -1.05, .10)), 'f'), (1.52, grip((-28, 0), (-1.30, -1.05, .07)), 'h'), (5., grip((-28, 0), (-1.30, -1.05, .07)), 'f'))
    def lies(t):      # from the moment he hangs in the water on, the cloak goes from floating beside him to lying open under him, the hem last; the springs alone would fold it over him
        u = np.stack([[float(sm(1.0 + .05 * j + .02 * abs(m), 1.46 + .09 * j + .04 * abs(m), t)) for j in range(4)] for m in MM])[..., None]; return np.full((7, 4), float(sm(.70, 1.0, t))), nrm(W['cloak'][1] * (1 - u) + W['cloak'][2] * u)
    return seq(5., (.08, curl, 'a'), (.26, torn, 'a'), (.46, hang, 'f'), (1.00, sink, 'f'), (LAY, lain, 'a'), (1.72, lain, 'f'), (2.12, reach, 'f'), (2.75, {**reach, 'spine': (7, 0, -7)}, 'f'), (3.22, faint, 'f'), (3.36, {**faint, 'handL': pol((.20, -.10, .54)), 'pointL': pol((.4, -.2, .8)), 'fistL': (.26,)}, 'f'), (3.74, {**gone, 'look': (30, 52)}, 'h'), (4.00, gone, 'a'), end=gone, start='idle', off=dict(hips=-.02, spine=-.01, crown=.03, clavL=-.03, look=.02),
        flung=lambda t: (float(sm(.07, .24, t)), LN(t)[:2], LN(t)[2:], 0.), pointR=[(0, (-.5, .1, .6), 'f'), (.5, (-.5, .1, .7), 'f'), (1.0, (-.2, -.2, .9), 'f'), (LAY, (-.8, .3, -.1), 'f'), (5., (-.8, .3, -.1), 'f')], palmR=[(0, (.1, -.8, .4), 'f'), (1.0, (.5, -.6, .1), 'f'), (LAY, (.1, -.2, .95), 'f'), (5., (.1, -.2, .95), 'f')], fistR=[(0, (.10,), 'f'), (1.0, (.16,), 'f'), (1.7, (.28,), 'f'), (5., (.28,), 'f')],
        sea=lambda t: A([1.2, 1.2, 1.2]) * float(sm(.55, 1.15, t)), inside=True, own=lambda t: 1 - .8 * float(sm(.1, .3, t)), cape=None, even=3, short=0, lag=.5, flutter=.02, wing=40, sink=.7, eddy=.25, cushion=.6,
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.09, -1., 'h'), (.24, 1.35, 'h'), (.46, 1.15, 'f'), (1.0, .60, 'f'), (1.6, .40, 'f'), (5., .40, 'f'), (5.3, .40, 'f'))),
        stretch=[(0, (1.,), 'f'), (.10, (1.,), 'f'), (.30, (1.45,), 'f'), (1.0, (1.36,), 'f'), (1.7, (1.32,), 'f'), (5., (1.32,), 'f')], broad=[(0, (1.,), 'f'), (.10, (1.,), 'f'), (.30, (1.24,), 'f'), (1.0, (1.20,), 'f'), (1.8, (1.32,), 'f'), (5., (1.32,), 'f')],
        drape=staged(3, (.10, .25, .94, W['ribs'][0]), (.42, .98, .92, W['ribs'][1]), (1.06, 1.74, .95, W['ribs'][2])), aim=dict(cloak=staged(4, (.10, .28, .92, W['cloak'][0]), (.42, 1.0, .92, W['cloak'][1]), (1.1, 1.6, .95, W['cloak'][2])), tent=staged(5, (.09, .30, A([.7, .85, .93, .95, .95]), W['tent'][0]), (.42, 1.06, .95, W['tent'][1]), (1.12, 1.90, .97, W['tent'][2]))), laid=lies,
        stream=[(0, (0, .64, 0), 'f'), (.08, (0, .3, 0), 'f'), (.16, (0, -1.5, -5), 'f'), (.34, (0, -.8, -1.5), 'f'), (.60, (0, 0, 1.0), 'f'), (1.0, (0, -.2, 1.4), 'f'), (1.5, (0, -.4, 0), 'f'), (2., (0, 0, 0), 'f'), (5., (0, 0, 0), 'f')], drag=[(0, (1.2,)), (.16, (3.,)), (.6, (1.4,)), (1.5, (2.,)), (5., (2.,))], quick=[(0, (1.6,)), (.25, (2.,)), (.7, (1.3,)), (1.5, (1.8,)), (5., (1.8,))], soft=(([n for q in SK for n in q], 30), (['hand_L', 'forearm_twist_L'], 24), (['hand_R', 'forearm_twist_R'], 30)),
        cloak=[(0, REST0, (0, .22, .10), 0), (.10, narrow(T.SLIM, 1.0, .05), (0, .1, .1), 0), (.30, narrow(T.SLIM, 1.4, .3), (0, .2, .3), 0), (5., narrow(T.SLIM, 1.4, .3), (0, .2, .3), 0)])
DEF['die'] = die
#@ spawn
# out of the deep: shut and narrow under the ground, one great pulse shoots him up (0.30), above it bell and cloak burst open (0.40), he hangs, and sinks into his hover under the open bell
def spawn():
    low = {**{k: A(v, float) for k, v in SD.items()}, 'hip': (0, .04, -2.38), 'tall': (1.12,)}; rise = {**SD, 'hip': (0, .02, 1.35), 'hips': (-4, 0, 0), 'spine': (4, 0, 0), 'look': (0, 10), 'tall': (1.16,), 'crown': (-16, 16)}
    b = {n: v for n, v in M.still('A_burst').items() if n in S0}; b.update(hip=(0, -.02, 1.72), hips=(8, 0, -4), spine=(-6, 0, -6), look=(0, 6), crown=(18, 8), clavR=(2, 10), clavL=(2, 10), tall=(1.02,), sharp=(1.12,), arm=(1.3,)); h = A(b['handR'], float); b['handR'] = (h[0], h[1], .66)
    return seq(.90, (.05, {**low, 'hip': (0, .04, -2.22)}, 'f'), (.29, rise, 'a'), (.385, b, 'a'), (.54, {**b, 'hip': (0, 0, 1.64), 'hips': (10, 0, -4), 'tall': (.98,)}, 'f'), (.74, {'axis': (-134, 0), 'handR': pol((-.40, -.04, -.36)), 'hip': (0, .03, 1.16), 'palmL': pol((-.7, .3, .7))}, 'a'), begin=low, also='shroud_idle', wing=42, off=dict(axis=.01), sea=lambda t: A([4., 4., 4.]) * float(1 - sm(.36, .62, t)), inside=True, tucked=tuple(range(8)), fan=.12, astern=.3, tuck=lambda t: TIN * float(1 - sm(.24, .34, t)), gap=1.6, bend=84,
        pulse=Pulse(rest=-.45, extra=((-.4, -.95, 'f'), (0, -.95, 'f'), (.29, -1., 'g'), (.395, 1.40, 'h'), (.57, 1.25, 'f'), (.80, -.50, 'f'), (.86, -.45, 'f'), (1.1, -.45, 'f'))), lag=.28, spray=[(0, (0., 0.)), (.28, (0., 0.)), (.34, (9., 1.)), (.46, (5., 1.5)), (.60, (1., .8)), (.72, (0., 0.))], stream=[(0, (0, .2, -2), 'f'), (.1, (0, 0, -7), 'f'), (.28, (0, 0, -6), 'f'), (.40, (0, 0, 0), 'f'), (.62, (0, .3, 1.2), 'f'), (.90, (0, .64, 0), 'f')], drag=[(0, (3,)), (.45, (2.5,)), (.62, (1.4,)), (.9, (1.4,))], sink=.8, eddy=.4, cushion=.8, quick=[(0, (3.,)), (.40, (3.,)), (.56, (1.5,)), (.9, (1.5,))], cape=lambda t: CAPE * (1 - sm(.28, .36, t)) + .22 * sm(.28, .36, t),
        cloak=[(0, drop(.8), (0, 0, -.05), 0), (.29, drop(.8), (0, 0, -.05), 0), (.375, T.TRAP, (0, 0, .05), 0), (.56, T.TRAP, (0, .04, .22), 0), (.74, narrow(T.SLIM, 1.4, .1), (0, .15, .15), 0), (.90, REST0, (0, .22, .10), 0)])
DEF['spawn'] = spawn
#@ recall
# 8 s, four slow pulses, each closes him further round the light: the first opens him wide while his hands gather it, the second takes it to the breastbone, tentacles risen round him, the third shuts the cloak; then one last breath, and he sinks, the tentacles after him. Under the ground from 7.1 s
LIT = dict(handL=pol((-.10, -.36, -.12)), pointL=pol((-.85, -.45, .25)), palmL=pol((.1, -.1, 1)), poleL=pol((.75, .1, -.65)), fistL=(.22,), clavL=(12, 0))
def recall():
    wide = dict(hip=(0, .04, .90), hips=(2, 0, -4), spine=(-4, 0, -6), look=(0, 8), clavR=(-8, 6), clavL=(-10, 8), crown=(16, 0), handR=pol((-.44, -.16, -.22)), axis=(-150, 10), handL=pol((.52, -.26, .02)), pointL=pol((.6, -.6, .5)), palmL=pol((-.3, -.1, .95)), poleL=pol((.5, .4, -.7)), fistL=(.08,))
    take = {**LIT, 'hip': (0, .03, 1.20), 'hips': (10, 0, -14), 'spine': (16, 0, -14), 'look': (4, -30), 'crown': (-6, 10), 'handR': pol((-.34, .02, -.44)), 'axis': (-150, -20), 'tall': (1.02,)}; keep_ = {**take, 'hip': (0, .04, 1.02), 'hips': (8, 0, 12), 'spine': (18, 0, 8), 'look': (-4, -36), 'tall': (1.,)}
    fold = {**SD, 'hip': (0, .04, 1.12), 'hips': (6, 0, 6), 'spine': (20, 0, 2), 'look': (0, -26)}; hush = {**fold, 'hip': (0, .04, .98), 'hips': (6, 0, -8), 'spine': (24, 0, -6), 'look': (0, -36)}; last = {**fold, 'hip': (0, .04, 1.34), 'hips': (0, 0, -2), 'spine': (10, 0, 0), 'look': (0, -6), 'tall': (.98,)}; gone = {**fold, 'hip': (0, .04, -2.95), 'look': (0, -40), 'tall': (1.,)}
    return seq(8., (.90, wide, 'f'), (1.35, take, 'f'), (2.60, keep_, 'f'), (3.05, {**keep_, 'hip': (0, .04, 1.16), 'hips': (8, 0, 4)}, 'f'), (3.75, fold, 'f'), (4.65, hush, 'f'), (5.75, last, 'f'), (5.95, {**last, 'hip': (0, .04, 1.36)}, 'f'), (7.10, gone, 'f'), end=gone, start='idle', also='shroud_idle', off=dict(handL=.05, pointL=.05), wing=20, smooth=tuple(n for q in CK for n in q[2:]), even=5, slow=lambda t: 4. + 6. * float(sm(5.7, 6.1, t)), sea=lambda t: A([4.5, 4.5, 4.5]) * float(sm(5.9, 6.7, t)), gap=1.6, bend=84, tucked=tuple(range(8)), fan=.12, astern=.4, inside=True, tuck=lambda t: TIN * float(sm(3.2, 4.8, t) ** 4 * (1 - sm(5.9, 6.2, t))), short=0,
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.95, 1.20, 'f'), (1.22, -.80, 'h'), (1.6, -.55, 'f'), (2.75, .66, 'f'), (3.02, -.75, 'h'), (3.5, -.75, 'f'), (4.55, .10, 'f'), (4.75, -.85, 'h'), (5.0, -.9, 'f'), (5.65, .25, 'f'), (5.88, -.95, 'h'), (8., -.95, 'f'), (8.3, -.95, 'f'))), lag=.9, bud=lambda t: BUD * float(sm(3.2, 3.9, t)), stream=[(0, (0, .64, 0), 'f'), (.9, (0, .3, 0), 'f'), (1.7, (0, .1, 1.9), 'f'), (2.6, (0, .1, 1.9), 'f'), (3.1, (0, .2, -.2), 'f'), (3.8, (0, .2, .15), 'f'), (5.9, (0, .2, .15), 'f'), (6.4, (0, 0, 1.0), 'f'), (7.0, (0, 0, -1.), 'f'), (8, (0, 0, -1.), 'f')], spray=[(0, (0., 0.)), (1.2, (0., 0.)), (1.7, (1.7, .5)), (2.7, (1.5, .5)), (3.1, (0., 0.))], front=0., sink=.75, eddy=.45, gather=.5, cushion=.8, quick=[(0, (1.,)), (3., (1.,)), (6., (1.4,)), (8, (1.4,))], cape=lambda t: (.24 + .14 * sm(1.6, 2.2, t)) * (1 - sm(3.0, 3.6, t)) + CAPE * sm(3.0, 3.6, t),
        cloak=[(0, REST0, (0, .22, .10), 0), (.95, narrow(T.TRAP, .85), (0, .05, .0), 0), (1.45, narrow(T.SLIM, 1.25, .05), (0, .15, .10), 0), (2.70, narrow(T.SLIM, 1.40, .12), (0, .26, .16), 0), (3.20, drop(1.3, .22, .75), (0, .05, .05), 0), (3.75, drop(1.05), (0, .03, 0), 0), (4.55, drop(1.25), (0, .03, .04), 0), (4.85, drop(), (0, .03, 0), 0), (5.65, drop(1.3), (0, .03, .06), 0), (5.95, drop(.9), (0, .03, 0), 0), (8., drop(.9), (0, .03, .1), 0)])
DEF['recall'] = recall
#@ fidget1
# the lights rise: he opens the bell and holds it, the tentacles float up round him, he lifts his open left hand among them and follows the lights with his eyes; then the hand shuts and everything falls back
def fidget1():
    lo = dict(hip=(0, .04, .90), hips=(16, 0, -12), spine=(24, 0, -18), look=(28, -36), crown=(-10, 8), handL=pol((.36, -.36, -.40)), pointL=pol((.6, -.7, -.3)), palmL=pol((-.1, -.1, 1)), poleL=pol((.8, .4, -.3)), fistL=(.10,)); hi = {**lo, 'hip': (0, .04, 1.06), 'hips': (2, 0, -2), 'spine': (-2, 2, 6), 'look': (30, 12), 'crown': (12, 0), 'handL': pol((.46, -.36, .08)), 'pointL': pol((.45, -.5, .75)), 'poleL': pol((.7, .2, -.7)), 'clavL': (4, 10), 'fistL': (.05,)}
    return seq(3.4, (.75, lo, 'f'), (1.75, hi, 'f'), (2.25, {**hi, 'hip': (0, .04, 1.08), 'look': (32, 22), 'handL': pol((.45, -.36, .14))}, 'f'), (2.55, {**hi, 'fistL': (.85,), 'hip': (0, .04, 1.16), 'look': (20, 0), 'hips': (6, 0, -4), 'spine': (8, 0, -4), 'handL': pol((.36, -.36, .0))}, 'f'), start='idle', off=dict(look=.08, crown=.12, fistL=-.04), pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.55, -.6, 'f'), (1.75, 1.15, 'f'), (2.30, 1.10, 'f'), (2.54, -.85, 'h'), (2.8, -.7, 'f'), (3.35, -.45, 'f'), (3.6, -.45, 'f'))),
        stream=[(0, (0, .64, 0), 'f'), (.6, (0, .3, 0), 'f'), (1.2, (0, 0, 1.5), 'f'), (2.2, (0, 0, 1.6), 'f'), (2.5, (0, .2, -1.5), 'f'), (2.9, (0, .64, 0), 'f'), (3.4, (0, .64, 0), 'f')], spray=[(0, (0., 0.)), (.7, (0., 0.)), (1.3, (1.1, .5)), (2.25, (.9, .6)), (2.45, (0., 0.))], sink=.85, eddy=.55, gather=.2, cushion=.8, quick=[(0, (1.,))], even=4, lift=.6, cape=.34, ease=(0, 0, .08, .24, .26, .24, .06, 0), drag=[(0, (1,)), (2.3, (1.,)), (2.5, (2.2,)), (3.4, (1.5,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.7, REST0, (0, .18, .08), 0), (1.75, narrow(T.SLIM, 1.35, .10), (0, .12, .20), 0), (2.3, narrow(T.SLIM, 1.35, .10), (0, .12, .24), 0), (2.7, narrow(T.SLIM, .85), (0, .20, .08), 0), (3.4, REST0, (0, .22, .10), 0)])
DEF['fidget1'] = fidget1
#@ fidget2
# one slow turn all the way round, the trident drawn out beside him; the bell opens like a skirt and trails behind the turn, closes, and he is where he was
def fidget2():
    a = dict(hip=(0, .06, .88), hips=(14, 0, -2), spine=(20, 0, -4), look=(16, -22), crown=(-10, 10), handL=pol((.10, -.40, -.36)), pointL=pol((-.2, -.7, -.6)))
    o = dict(hip=(0, .03, 1.16), hips=(4, -5, -8), spine=(4, -3, -14), look=(-26, -6), crown=(10, 0), handR=pol((-.50, .02, -.24)), axis=(-120, 4), handL=pol((.50, -.10, -.22)), pointL=pol((.85, -.3, -.3)), palmL=pol((-.3, .1, -.95)), poleL=pol((.5, .6, -.3)), fistL=(.08,)); yaw = ch((0, (0,)), (.55, (6,), 'f'), (1.60, (-190,)), (2.65, (-366,), 'f'), (3.0, (-360,), 'f'), (3.6, (-360,), 'f'))
    c = seq(3.6, (.60, a, 'f'), (1.20, o, 'a'), (2.10, {**o, 'hip': (0, .03, 1.18)}, 'f'), (2.65, {**o, 'hip': (0, .03, 1.0), 'hips': (8, 0, -8), 'look': (-14, -8)}, 'f'), start='idle', off=dict(look=-.06), pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.62, -.65, 'f'), (1.45, 1.10, 'f'), (2.05, 1.15, 'f'), (2.75, -.75, 'f'), (3.05, -.55, 'f'), (3.55, -.45, 'f'), (3.8, -.45, 'f'))), swirl=[(0, (0,), 'f'), (.6, (8,), 'f'), (1.3, (34,), 'f'), (2.0, (36,), 'f'), (2.75, (-10,), 'f'), (3.3, (0,), 'f')], stream=[(0, (0, .64, 0), 'f'), (.7, (0, .1, 0), 'f'), (2.6, (0, .1, 0), 'f'), (3.4, (0, .64, 0), 'f')], spray=[(0, (0., 0.)), (.8, (0., 0.)), (1.4, (1.2, .3)), (2.1, (1.0, .3)), (2.7, (0., 0.))], sink=.8, eddy=.4, gather=.2, cushion=.8, quick=[(0, (1.2,))], inside=True, even=5, lift=.5, cape=.32, ease=(0, 0, .08, .24, .26, .24, .06, 0),
        cloak=[(0, REST0, (0, .22, .10), 0), (.7, REST0, (0, .10, .05), 0), (1.45, narrow(T.SLIM, 1.35, .08), (0, 0, .10), 16), (2.05, narrow(T.SLIM, 1.35, .08), (0, 0, .10), 16), (2.75, narrow(T.SLIM, 1.05), (0, .10, .05), -4), (3.6, REST0, (0, .22, .10), 0)])
    def round_(n, f, turn):      # every direction of the pose turns with him
        def g(t):
            v = A(f(t), float).copy(); y = yaw(t)[0]
            if turn == 'xy': r = np.radians(y); v[:2] = v[0] * np.cos(r) - v[1] * np.sin(r), v[0] * np.sin(r) + v[1] * np.cos(r)
            else: v[turn] += y
            return v
        return g
    for n in c:
        k = 2 if n == 'hips' else 'xy' if n in ('hip', 'awayR', 'awayL') else 0 if n in ('look', 'axis', 'handR', 'handL', 'poleR', 'poleL', 'pointL', 'palmL') else None
        if k is not None: c[n] = round_(n, c[n], k)
    return c
DEF['fidget2'] = fidget2
#@ riptide
# ---------------------------------------------------------------- the spells of the heart-jelly kit (docs/HADAL_DEPTH.md), from the stills yolowen saw (hadal_idea_shots.py): ways are world directions, D(degrees from the front, his left positive; degrees up)
# Q: he goes at once. A blink of a squash, the bell snaps shut and he IS the lance, tentacles and cloak wound round him like a drill (the game rolls him once round his way, hadalmodel.js); 0.233 there: the bell bursts open as a brake, the lance runs on round him in a wide arc, everything that trailed flies past
D = lambda az, el=0.: vec((az, el)); TA = A([22.5, -22.5, -67.5, -112.5, -157.5, 157.5, 112.5, 67.5]); RA = A([0, -45, -90, -135, 180, 135, 90, 45], float); MM = np.arange(-3, 4); SA, CA = np.sin(np.radians(TA)), np.cos(np.radians(TA))
def way(*w, n=5): w = [A(x, float) for x in w]; q = np.linspace(0, len(w) - 1, n); return A([nrm(w[int(i)] * (1 - (i - int(i))) + w[min(int(i) + 1, len(w) - 1)] * (i - int(i))) for i in q])
def held(a, b, c_, d, k=1.): return lambda t: k * float(sm(a, b, t) * (1 - sm(c_, d, t)))      # comes between a and b, goes between c_ and d
def drill():
    tw = lambda an, k, w: nrm(A([np.sin(an + k) * w, 1., np.cos(an + k) * w - .02])); ph = np.radians(TA)
    return A([[tw(a, k, w) for k, w in ((.6, .55), (1.5, .30), (2.4, .28), (3.3, .30), (4.2, .50))] for a in ph]), A([[tw(np.radians(a), k, w) for k, w in ((.5, .50), (1.2, .22), (1.9, .42))] for a in RA]), A([[tw(np.radians(m * 40), np.radians(q), w) for q, w in ((0, .35), (24, .22), (50, .26), (80, .40))] for m in MM])
def riptide():
    T_, B_, C_ = drill(); on = held(.02, .07, .225, .275)
    q = dict(hip=(0, -.10, .98), hips=(84, 0, 20), spine=(4, 0, 22), look=(0, 2), clavR=(20, 10), clavL=(10, 4), crown=(-34, 10), handR=pol((.17, -.86, -.04)), axis=(0, 2), gripR=(-.10,), handL=pol((-.24, -.75, -.18)), pointL=pol((-.4, .01, -.92)), palmL=pol((.92, -.01, -.4)), poleR=pol((-.8, .3, -.4)), awayR=(0, -.8, -.2), onL=(1,), gripL=(-.52,), awayL=(0, -.6, -.4), poleL=pol((.8, .2, -.3)), tall=(1.18,), sharp=(1.22,), arm=(1.6,), armL=(1.6,))
    s = dict(hip=(0, .16, .92), hips=(34, -4, -16), spine=(30, 2, -20), look=(0, -4), clavR=(-14, 6), clavL=(12, 0), crown=(-20, 10), handR=pol((-.22, -.20, -.24)), axis=(-8, -4), gripR=(-.30,), onL=(.5,), gripL=(-.60,), tall=(.86,))
    b = dict(hip=(.06, -.34, 1.10), hips=(-16, -12, 34), spine=(6, -10, 44), look=(0, -10), clavR=(28, 6), clavL=(-26, 6), crown=(18, -6), handR=pol((.46, -.72, -.04)), axis=(84, 4), gripR=(-.42,), poleR=pol((-.5, -.3, .3)), awayR=(.2, -.6, -.2), handL=pol((.50, .30, .20)), pointL=pol((.8, .5, .3)), palmL=pol((-.2, -.6, -.7)), poleL=pol((.3, .7, -.3)), fistL=(.05,), tall=(.94,), sharp=(1.25,), arm=(1.6,), armL=(1.15,))
    # the way out (yolowen: "a little stiff and timed poorly"): no stop and no second swing. The lance runs on in the arc that braked him, up over his head and down behind him, slower and slower; the body rocks through under it, the bell lets the water go last
    up = {**b, 'hip': (.05, -.30, 1.09), 'hips': (-12, -10, 40), 'spine': (0, -6, 40), 'axis': (108, 40), 'handR': pol((.16, -.50, .42)), 'gripR': (-.34,), 'awayR': (0, -.5, .1), 'poleR': pol((-.7, .1, .3)), 'tall': (1.04,), 'sharp': (1.10,)}
    over = dict(hip=(.05, -.16, 1.07), hips=(-2, -6, 26), spine=(0, 4, 18), look=(0, -6), clavR=(4, 14), clavL=(-14, 4), crown=(12, 0), handR=pol((-.20, -.20, .66)), axis=(150, 62), gripR=(-.24,), poleR=pol((-.9, .1, .1)), awayR=(-.3, -.4, .2), handL=pol((.50, -.10, -.14)), pointL=pol((.7, -.1, -.4)), palmL=pol((-.1, -.4, -.9)), poleL=pol((.6, .7, -.1)), fistL=(.08,), arm=(1.3,), tall=(1.02,), sharp=(1.03,))
    late = dict(hip=(.02, .02, 1.01), hips=(9, 0, 2), spine=(12, 4, -8), look=(0, -10), clavR=(-8, 6), crown=(2, 0), handR=pol((-.52, .02, .10)), axis=(196, 26), gripR=(-.10,), poleR=pol((-.8, .5, 0)), awayR=(-.5, .1, -.1), arm=(1.1,))
    # the left hand has its own keys: it lets go on the way GO. Any other way his forearm winds right round once and has to unwind afterwards
    GO = dict(handL=pol((.72, .67, .90)), pointL=pol((.23, -.61, .76)), palmL=pol((-.45, .62, .64)), poleL=pol((-.26, -.15, 2.45))); TGO = .265; h0 = home('idle')
    def left(n):
        k = [(0, A(h0[n], float), 'f')]
        for t, x, w in ((.075, q, 'a'), (.226, q, 'g'), (TGO, GO, 'f'), (.285, b, 'h'), (.40, b, 'a'), (.55, over, 'a'), (.75, h0, 'a'), (1.05, h0, 'f')): k.append((t, M.near(A(x.get(n, h0[n]), float), k[-1][1]), w))
        return k
    go_ = lambda t: float(sm(.27, .33, t)); run = lambda t: go_(t) * (1 - float(sm(.62, .90, t)))      # his tentacles run on under him in one bundle, never spread like legs
    RUN = np.stack([np.stack([nrm(D(a, 0) * (.16 - .02 * j) + A([.05, -.80 + .12 * j, -.62 - .08 * j])) for j in range(5)]) for a in TA])
    return seq(1.05, (.035, s, 'a'), (.075, q, 'a'), (.226, {**q, 'hip': (0, -.16, .98)}, 'g'), (.285, b, 'h'), (.40, up, 'a'), (.54, over, 'a'), (.74, late, 'a'), start='idle', wing=44, **{n: left(n) for n in GO}, off=dict(handL=.012, hips=-.004),
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'g'), (.035, .55, 'f'), (.080, -1., 'h'), (.222, -1., 'g'), (.285, 1.40, 'h'), (.42, 1.15, 'f'), (.92, -.52, 'f'), (1.05, -.45, 'f'), (1.4, -.45, 'f'))), lag=.26, own=lambda t: 1 - on(t), inside=False, drape=lambda t: (np.full(3, .92 * on(t)), B_), aim=dict(tent=lambda t: (np.full((8, 5), .95 * on(t) + .72 * run(t)), T_ * (1 - go_(t)) + RUN * go_(t)), cloak=lambda t: (np.full((7, 4), .95 * on(t)), C_), fil=lambda t: (np.full((2, 2), .9 * on(t)), A([way(D(172, 6), D(176, 0), n=2), way(D(188, 6), D(184, 0), n=2)]))),
        swirl=[(0, (0,), 'f'), (.23, (0,), 'g'), (.36, (56,), 'f'), (.60, (34,), 'f'), (1.0, (0,), 'f')], stream=[(0, (0, .64, 0), 'f'), (.03, (0, 14, 0), 'f'), (.22, (0, 15, 0), 'f'), (.26, (0, -9, 0), 'f'), (.40, (0, -4.5, .4), 'f'), (.62, (0, -1.0, 0), 'f'), (1.05, (0, .64, 0), 'f')], drag=[(0, (3,), 'f'), (.22, (4,), 'f'), (.36, (3.,), 'f'), (.62, (1.5,), 'f'), (1.05, (1.2,), 'f')], sink=.9, eddy=.4, quick=[(0, (2.8,)), (.30, (2.6,)), (.52, (1.5,)), (1.05, (1.2,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.05, STREAM, (0, .5, .3), 0), (.23, STREAM, (0, .5, .3), 0), (.30, T.TRAP, (.1, -.25, .15), 34), (.46, T.TRAP, (.1, -.16, .10), 44), (.72, narrow(T.SLIM, 1.3, .08), (.06, .06, .10), 20), (1.05, REST0, (0, .22, .10), 0)])
DEF['riptide'] = riptide
#@ sand
# also='riptide' (its helpers). W: a golf swing. He winds up with the lance far behind him, sinks, rakes the coral head through the ground and rips it up and out (0.30, the ink flies); the still yolowen saw stands after it, held, everything loose follows in one spiral
def sand():
    dr = lambda a, el, w, az, up: nrm(D(a, el) * (1 - w) + D(az, up) * w); on = held(.27, .35, .47, .84)
    B_ = np.stack([way(dr(a - 20, -34, .45, 236, -40), dr(a - 50, -26, .6, 244, -24), dr(a - 80, -10, .75, 258, 2), n=3) for a in RA]); C_ = np.stack([way(D(196 - m * 14, 0), D(214 - m * 11, -10), D(238 - m * 9, -10), D(270 - m * 8, 6), n=4) for m in MM]); T_ = np.stack([way(D(222 + 16 * s, -44 + 6 * c), D(230 + 10 * s, -26 + 8 * c), D(246 + 8 * s, -8 + 8 * c), D(276 + 8 * s, 6 + 8 * c), D(318, 18)) for s, c in zip(SA, CA)])
    h = dict(hip=(-.14, .02, 1.10), hips=(4, 30, -28), spine=(-34, 6, 92), look=(4, 0), clavR=(34, 14), clavL=(-14, 20), crown=(-8, 14), handR=pol((.60, -.60, .06)), axis=(56, 40), gripR=(-.34,), poleR=pol((-.3, -.5, -.6)), awayR=(.4, -.3, .2), arm=(1.7,), onL=(1,), gripL=(-.54,), awayL=(0, -.4, -.4), poleL=pol((.6, .2, -.6)), tall=(1.14,), sharp=(1.35,), armL=(1.7,))
    w = dict(hip=(.12, .30, .86), hips=(10, -16, -44), spine=(18, -10, -66), look=(6, -8), clavR=(-28, 10), clavL=(26, 4), crown=(-14, 12), handR=pol((-.44, .34, -.02)), axis=(-164, 26), gripR=(-.30,), poleR=pol((-.6, .4, .3)), awayR=(-.3, .1, .3), arm=(1.5,), onL=(1,), gripL=(-.56,), awayL=(-.2, -.4, -.3), poleL=pol((.4, -.6, -.4)), tall=(.90,), armL=(1.5,))
    lo = dict(hip=(.04, .14, .30), hips=(44, 6, -34), spine=(30, 8, -10), look=(4, -14), clavR=(6, 4), clavL=(10, 6), crown=(-10, 8), handR=pol((-.20, -.34, -.44)), axis=(-60, -44), gripR=(-.34,), poleR=pol((-.8, .1, .2)), awayR=(-.2, -.2, -.5), arm=(1.6,), onL=(1,), gripL=(-.56,), awayL=(0, -.4, -.4), poleL=pol((.7, .1, .1)), tall=(1.06,), sharp=(1.2,), armL=(1.5,))
    # the way out: no second swing. The lance runs on over his head and sinks down behind him, slower and slower, while the sand rains down (as in riptide)
    over = dict(hip=(-.04, .02, 1.03), hips=(2, 10, 4), spine=(-6, 4, 34), look=(0, -6), clavR=(10, 14), clavL=(-10, 6), crown=(4, 2), handR=pol((-.10, -.26, .56)), axis=(136, 60), gripR=(-.26,), poleR=pol((-.9, .1, .1)), awayR=(-.3, -.4, .2), onL=(0,), arm=(1.3,), armL=(1.2,), tall=(1.02,), sharp=(1.03,))
    late = dict(hip=(.0, .04, .98), hips=(8, 2, 0), spine=(8, 4, -2), look=(0, -8), clavR=(-6, 6), crown=(2, 0), handR=pol((-.50, .0, .12)), axis=(190, 28), gripR=(-.12,), poleR=pol((-.8, .5, 0)), awayR=(-.5, .1, -.1), arm=(1.1,))
    return seq(1.15, (.135, w, 'f'), (.235, lo, 'a'), (.275, {**lo, 'hip': (-.04, -.02, .36), 'hips': (30, 18, -30), 'spine': (4, 8, 42), 'axis': (4, -44), 'handR': pol((.16, -.52, -.34)), 'sharp': (1.32,), 'tall': (1.12,)}, 'a'), (.335, h, 'h'), (.47, {**h, 'hip': (-.13, .04, 1.00), 'hips': (6, 26, -26), 'axis': (62, 44), 'tall': (1.,), 'sharp': (1.08,), 'arm': (1.3,)}, 'f'), (.66, over, 'a'), (.86, late, 'a'), start='idle', wing=42, off=dict(hip=-.008, hips=-.010, spine=-.004, axis=.0),
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.135, 1.25, 'f'), (.215, -.95, 'h'), (.27, -.85, 'f'), (.345, .75, 'h'), (.48, .6, 'f'), (.96, -.5, 'f'), (1.15, -.45, 'f'), (1.5, -.45, 'f'))), lag=.32, own=lambda t: 1 - on(t), drape=lambda t: (np.full(3, .9 * on(t)), B_), aim=dict(tent=lambda t: (A([.7, .9, .95, .97, .97]) * on(t), T_), cloak=lambda t: (np.full((7, 4), .95 * on(t)), C_)),
        swirl=[(0, (0,), 'f'), (.135, (-36,), 'f'), (.25, (0,), 'a'), (.38, (40,), 'f'), (.54, (34,), 'f'), (1.05, (0,), 'f')], tuck=lambda t: .9 * float(sm(0, .1, t) * (1 - sm(.22, .30, t))), astern=1.2, fan=.2, stream=[(0, (0, .64, 0), 'f'), (.14, (0, .64, 0), 'f'), (.17, (2, 5, 0), 'f'), (.27, (-5, 5, 1), 'f'), (.42, (-4, 2.4, -.2), 'f'), (.68, (0, 1.2, -.4), 'f'), (1.15, (0, .64, 0), 'f')], drag=[(0, (1,), 'f'), (.14, (1.3,), 'f'), (.18, (4,), 'f'), (.42, (3.,), 'f'), (.7, (1.6,), 'f'), (1.15, (1.2,), 'f')], sink=.9, eddy=.4, quick=[(0, (1.8,)), (.2, (2.4,)), (.42, (2.4,)), (.65, (1.5,)), (1.15, (1.2,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.13, narrow(T.SLIM, 1.35, .1), (0, -.05, .15), 40), (.24, STREAM, (0, .45, .25), 0), (.34, T.TRAP, (-.2, .1, .05), -30), (.52, T.TRAP, (-.2, .1, .0), -36), (.80, narrow(T.SLIM, 1.3, .08), (-.06, .08, .08), -14), (1.15, REST0, (0, .22, .10), 0)])
DEF['sand'] = sand
#@ send
# also='riptide'. E: like a falconer. The left hand takes the thread at his heart while he winds back; the bell snaps shut and the whole body goes into the throw (0.15): left arm long after the jelly, lance flung out behind as the counterweight, one line from the point of the lance to the open hand
def send():
    on = held(.10, .16, .30, .44); C_ = np.stack([way(D(196 - m * 9, 14), D(192 - m * 7, 8), D(188 - m * 6, 2), D(184 - m * 8, 10), n=4) for m in MM]); T_ = np.stack([way(D(176 - 14 * s, -40 + 8 * c), D(172 - 8 * s, -24 + 8 * c), D(170 + 6 * s, -10 + 5 * c), D(172 + 14 * s, 4)) for s, c in zip(SA, CA)])
    w = dict(hip=(.04, .26, .90), hips=(-6, 6, 36), spine=(6, 6, 50), look=(0, -4), clavR=(22, 2), clavL=(-26, 10), crown=(-12, 14), handR=pol((-.02, -.56, -.24)), axis=(-24, 10), gripR=(-.20,), poleR=pol((-.8, .0, -.2)), handL=pol((.10, -.02, -.18)), pointL=pol((-.5, -.6, .4)), palmL=pol((-.3, .4, .8)), poleL=pol((.7, .7, .1)), fistL=(.75,), tall=(.90,))
    h = dict(hip=(-.04, -.62, .86), hips=(40, -8, -30), spine=(6, -8, -54), look=(0, 0), clavR=(-34, 6), clavL=(34, 12), crown=(14, -10), handR=pol((-.42, .50, .02)), axis=(-158, -4), gripR=(-.36,), poleR=pol((-.4, .3, -.7)), awayR=(-.3, .2, .3), handL=pol((.02, -.92, .16)), pointL=pol((0, -1, .22)), palmL=pol((.1, .25, .95)), poleL=pol((.5, .1, -.6)), fistL=(.02,), tall=(1.16,), sharp=(1.2,), arm=(1.5,), armL=(1.65,))
    return seq(.65, (.080, w, 'f'), (.150, h, 'h'), (.30, {**h, 'hip': (-.04, -.52, .92), 'hips': (30, -8, -32), 'tall': (1.,), 'sharp': (1.05,), 'armL': (1.35,), 'arm': (1.3,)}, 'f'), (.46, {'hip': (0, -.12, .96), 'hips': (14, 0, -14), 'spine': (12, 0, -20), 'handL': pol((.22, -.48, -.16)), 'pointL': pol((.2, -1, -.2)), 'fistL': (.12,), 'axis': (-160, 0), 'armL': (1.1,)}, 'a'), start='idle', wing=44, off=dict(hip=-.006, hips=-.008, spine=-.003, handR=-.004),
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'g'), (.080, 1.15, 'f'), (.145, -1., 'h'), (.20, -.95, 'f'), (.29, 1.15, 'f'), (.36, 1.0, 'f'), (.56, -.5, 'f'), (.62, -.45, 'f'), (.9, -.45, 'f'))), lag=.28, own=lambda t: 1 - .8 * on(t), aim=dict(tent=lambda t: (A([.5, .8, .9, .9, .85]) * on(t), T_), cloak=lambda t: (np.full((7, 4), .9 * on(t)), C_)),
        swirl=[(0, (0,), 'f'), (.08, (26,), 'f'), (.15, (0,), 'a'), (.28, (-36,), 'f'), (.38, (-30,), 'f'), (.60, (0,), 'f')], stream=[(0, (0, .64, 0), 'f'), (.08, (0, .64, 0), 'f'), (.10, (0, 13, 1), 'f'), (.17, (0, 11, 1), 'f'), (.28, (0, 2, -.6), 'f'), (.65, (0, .64, 0), 'f')], drag=[(0, (1.2,), 'f'), (.09, (1.4,), 'f'), (.11, (5,), 'f'), (.2, (4,), 'f'), (.34, (1.5,), 'f'), (.65, (1.2,), 'f')], sink=.9, eddy=.4, quick=[(0, (2.2,)), (.2, (2.8,)), (.36, (1.7,)), (.65, (1.4,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.075, narrow(T.SLIM, 1.35, .1), (0, -.05, .15), -30), (.15, STREAM, (0, .50, .35), 0), (.30, STREAM, (0, .40, .25), 14), (.65, REST0, (0, .22, .10), 0)])
DEF['send'] = send
#@ haul
# also='riptide' start='idle'. He commands W: cracks the tether like a whip (yolowen, 2026-12-29: "W should be more like he's whipping the tether"). The game turns him so that the jelly is in front (hadalmodel.js). Catches the thread (0.08), winds back over his left shoulder, chest wide open, bell full (0.20), then the bell squeezes, he lunges
# and the arm comes over and forward and STOPS dead (0.29): that stop is what cracks a whip. The loop runs down the thread and the jelly bursts when it arrives (0.40, hadalfx.js `WHIP`); just then his own bell opens too. Low long line toward the jelly until 0.44, then one slope up
def haul():
    RUN = np.stack([np.stack([nrm(D(a, 0) * (.18 - .02 * j) + A([.02, .08 + .10 * j, -.80 + .06 * j])) for j in range(5)]) for a in TA]); run = held(.46, .60, .80, .98)
    on = held(.22, .28, .48, .72); C_ = np.stack([way(D(192 - m * 12, 10), D(194 - m * 16, 18), D(196 - m * 20, 24), D(198 - m * 23, 28), n=4) for m in MM]); T_ = np.stack([way(D(180 - 26 * s_, -40 + 10 * c), D(180 - 14 * s_, -22 + 8 * c), D(180 - 4 * s_, -8 + 6 * c), D(180 + 8 * s_, 2)) for s_, c in zip(SA, CA)])
    k = dict(hip=(.0, -.20, .90), hips=(26, 0, -22), spine=(10, 0, -30), look=(0, 0), clavR=(-20, 4), clavL=(28, 4), crown=(4, -4), handR=pol((-.48, .30, -.18)), axis=(-150, -4), gripR=(-.26,), poleR=pol((-.5, .4, -.5)), awayR=(-.4, .1, .2), handL=pol((.12, -.82, -.10)), pointL=pol((0, -1, -.1)), palmL=pol((-.4, .2, -.9)), poleL=pol((.8, .2, -.4)), fistL=(.30,), tall=(1.04,), arm=(1.3,), armL=(1.4,))
    c = dict(hip=(-.04, .36, 1.16), hips=(-20, 6, 30), spine=(-22, 6, 48), look=(0, 6), clavR=(26, 2), clavL=(-24, 22), crown=(20, 8), handR=pol((-.52, -.50, -.10)), axis=(-74, -14), gripR=(-.34,), poleR=pol((-.8, .1, -.4)), awayR=(-.3, -.3, -.1), handL=pol((.46, .62, .52)), pointL=pol((.1, .5, .9)), palmL=pol((-.6, -.6, .3)), poleL=pol((.8, .1, .7)), fistL=(.95,), tall=(1.10,), sharp=(1.12,), arm=(1.3,), armL=(1.55,))
    m = dict(c, hip=(-.02, .02, 1.12), hips=(8, 4, 4), spine=(-4, 4, 26), clavL=(4, 26), handR=pol((-.70, .02, -.06)), axis=(-116, -8), handL=pol((.62, -.10, .82)), pointL=pol((.2, -.5, .9)), palmL=pol((-.5, -.7, -.3)), poleL=pol((.9, .3, .2)), armL=(1.8,), arm=(1.5,))
    u = dict(hip=(.04, -.58, .78), hips=(48, -6, -28), spine=(26, -4, -44), look=(0, -6), clavR=(-34, 4), clavL=(36, 2), crown=(-16, -10), handR=pol((-.42, .86, .22)), axis=(-170, 12), gripR=(-.46,), poleR=pol((-.6, .1, .6)), awayR=(-.3, .4, .2), handL=pol((.02, -1.10, -.16)), pointL=pol((0, -1, -.35)), palmL=pol((-.3, .1, -.95)), poleL=pol((.8, .1, .3)), fistL=(.95,), tall=(1.20,), sharp=(1.40,), arm=(1.8,), armL=(1.9,))
    h = {**u, 'hip': (.04, -.52, .74), 'hips': (42, -6, -26), 'spine': (28, -4, -42), 'handL': pol((.06, -.96, -.26)), 'tall': (1.06,), 'sharp': (1.24,), 'armL': (1.65,), 'arm': (1.6,)}
    d = dict(hip=(.01, -.10, .92), hips=(18, 0, -6), spine=(16, 0, -14), look=(0, -4), clavL=(14, 4), crown=(4, 0), handR=pol((-.50, .22, -.28)), axis=(-146, -8), gripR=(-.20,), handL=pol((.38, -.50, -.30)), pointL=pol((.2, -.8, -.4)), palmL=pol((-.5, 0, -.8)), poleL=pol((.85, .4, -.1)), fistL=(.40,), arm=(1.1,), armL=(1.1,), sharp=(1.04,))
    return seq(1.0, (.08, k, 'f'), (.20, c, 'a'), (.245, m, 'g'), (.29, u, 'h'), (.44, h, 'f'), (.70, d, 'a'), start='idle', wing=46, off=dict(hip=-.012, hips=-.014, spine=-.008, handL=.004, handR=.0, axis=.008),
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'g'), (.20, 1.35, 'f'), (.285, -1., 'h'), (.33, -.92, 'f'), (.42, 1.30, 'h'), (.52, 1.10, 'f'), (.90, -.52, 'f'), (1.0, -.45, 'f'), (1.4, -.45, 'f'))), lag=.30, own=lambda t: 1 - .7 * on(t), aim=dict(tent=lambda t: (np.maximum(A([.5, .75, .88, .92, .92]) * on(t), .84 * run(t)), T_ * (1 - float(sm(.46, .58, t))) + RUN * float(sm(.46, .58, t))), cloak=lambda t: (np.full((7, 4), .88 * on(t)), C_)),
        swirl=[(0, (0,), 'f'), (.20, (40,), 'f'), (.30, (-34,), 'a'), (.44, (-30,), 'f'), (.95, (0,), 'f')], stream=[(0, (0, .64, 0), 'f'), (.10, (0, .64, 0), 'f'), (.15, (0, -2.0, 0), 'f'), (.215, (0, .6, 0), 'f'), (.25, (0, 11, 1), 'f'), (.32, (0, 8, 1), 'f'), (.46, (0, 1.2, 0), 'f'), (1.0, (0, .64, 0), 'f')], drag=[(0, (1.2,), 'f'), (.22, (1.6,), 'f'), (.25, (4.5,), 'f'), (.34, (3.2,), 'f'), (.52, (1.6,), 'f'), (1.0, (1.2,), 'f')], sink=.9, eddy=.4, quick=[(0, (2.2,)), (.24, (2.8,)), (.46, (2.0,)), (.7, (1.4,)), (1.0, (1.3,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.08, STREAM, (0, .30, .2), 0), (.19, T.TRAP, (0, .02, .05), 26), (.30, T.TRAP, (0, .20, .15), -22), (.46, T.TRAP, (0, .12, .10), -16), (1.0, REST0, (0, .22, .10), 0)])
DEF['haul'] = haul
#@ reel
# also='riptide' start='idle'. He commands E: starts the jelly like a motor with a ripcord (yolowen, 2026-12-29: "like he's pulling a ripcord, like starting a lawnmower ... or a beyblade"). The thread winds itself round the jelly (hadalfx.js `COIL`) while he takes hold low in front and braces, crouched over it, the lance arm drawn back (0.08 to 0.155); then
# one straight pull: left fist from the jelly past his flank to far behind him, elbow first, chest torn open, the lance arm thrown forward against it, the bell snaps shut and shoots him back (0.25, just when the current grips). Hangs in the long line while the jelly spins and draws everything in (to 0.42), one slope out. He no longer turns round himself: what spins is the jelly
def reel():
    RUN = np.stack([np.stack([nrm(D(a, 0) * (.18 - .02 * j) + A([.02, .08 + .10 * j, -.80 + .06 * j])) for j in range(5)]) for a in TA]); run = held(.46, .60, .82, 1.0)
    on = held(.18, .24, .44, .68)
    C_ = np.stack([way(D(180 - m * 26, 6), D(172 - m * 29, 20), D(164 - m * 32, 26), D(156 - m * 34, 28), n=4) for m in MM]); T_ = np.stack([way(D(30 * s_, -52 + 10 * c), D(18 * s_, -34 + 8 * c), D(8 * s_, -18 + 8 * c), D(-4 * s_, -6)) for s_, c in zip(SA, CA)])
    k = dict(hip=(.0, -.34, .72), hips=(46, 0, -24), spine=(20, 0, -36), look=(0, 4), clavR=(-22, 2), clavL=(34, 0), handR=pol((-.48, .24, -.14)), axis=(-142, -6), gripR=(-.30,), poleR=pol((-.5, .5, -.4)), awayR=(-.4, .1, .1), handL=pol((-.02, -.92, -.20)), pointL=pol((0, -1, -.1)), palmL=pol((-.6, .2, -.7)), poleL=pol((.8, .2, -.4)), fistL=(.30,), tall=(1.0,), arm=(1.2,), armL=(1.55,))
    r = dict(k, hip=(.0, -.26, .56), hips=(42, 0, -34), spine=(24, 0, -48), look=(0, 12), clavR=(-34, 4), clavL=(40, 0), crown=(-8, 6), handR=pol((-.42, .52, .02)), axis=(-150, 4), handL=pol((-.06, -1.02, -.10)), fistL=(.98,), tall=(.90,), sharp=(1.05,), arm=(1.3,), armL=(1.7,))
    m = dict(hip=(.0, .02, .74), hips=(12, 0, 6), spine=(4, 0, 4), look=(0, 6), clavR=(0, 4), clavL=(4, 10), crown=(4, 0), handR=pol((-.62, -.14, .0)), axis=(-104, 0), gripR=(-.34,), poleR=pol((-.7, .3, .2)), awayR=(-.5, 0, 0), handL=pol((.44, -.16, -.08)), pointL=pol((-.1, -1, .1)), palmL=pol((-.8, .1, .0)), poleL=pol((.5, 1.0, .25)), fistL=(.98,), tall=(1.06,), sharp=(1.2,), arm=(1.3,), armL=(1.1,))
    e = dict(hip=(.02, .56, 1.06), hips=(-26, 6, 38), spine=(-24, 6, 54), look=(0, 6), clavR=(36, 2), clavL=(-36, 12), crown=(24, 10), handR=pol((-.50, -.80, .02)), axis=(-58, 2), gripR=(-.44,), poleR=pol((-.8, .1, -.4)), awayR=(-.4, -.4, 0), handL=pol((.40, .92, .30)), pointL=pol((.1, .8, .5)), palmL=pol((-.8, -.3, .2)), poleL=pol((.7, .3, .7)), fistL=(.98,), tall=(1.20,), sharp=(1.38,), arm=(1.75,), armL=(1.85,))
    h = {**e, 'hip': (.02, .64, 1.02), 'hips': (-20, 6, 36), 'tall': (1.06,), 'sharp': (1.24,), 'armL': (1.6,), 'arm': (1.55,)}
    d = dict(hip=(.01, .20, .94), hips=(4, 3, 14), spine=(8, 2, 16), look=(0, -2), axis=(-128, -8), handR=pol((-.52, -.12, -.28)), gripR=(-.20,), handL=pol((.48, .10, -.32)), pointL=pol((.4, -.3, -.7)), palmL=pol((-.8, -.1, -.4)), poleL=pol((.7, .7, .2)), fistL=(.5,), sharp=(1.04,), arm=(1.1,), armL=(1.05,))
    return seq(1.0, (.08, k, 'f'), (.155, r, 'f'), (.205, m, 'g'), (.25, e, 'h'), (.42, h, 'f'), (.70, d, 'a'), start='idle', wing=46, off=dict(hip=-.008, hips=-.012, spine=-.006, handL=.0, axis=.008, handR=.004),
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'g'), (.155, 1.38, 'f'), (.245, -1., 'h'), (.42, -.88, 'f'), (.62, .45, 'f'), (.92, -.50, 'f'), (1.0, -.45, 'f'), (1.4, -.45, 'f'))), lag=.30, own=lambda t: 1 - .75 * on(t), aim=dict(tent=lambda t: (np.maximum(A([.5, .8, .9, .93, .93]) * on(t), .84 * run(t)), T_ * (1 - float(sm(.46, .58, t))) + RUN * float(sm(.46, .58, t))), cloak=lambda t: (np.full((7, 4), .80 * on(t)), C_)),
        swirl=[(0, (0,), 'f'), (.155, (-36,), 'f'), (.25, (44,), 'a'), (.42, (38,), 'f'), (.95, (0,), 'f')], stream=[(0, (0, .64, 0), 'f'), (.17, (0, .64, 0), 'f'), (.20, (0, -11, 0), 'f'), (.28, (0, -8, 0), 'f'), (.42, (0, -1.2, 0), 'f'), (.66, (0, .4, 0), 'f'), (1.0, (0, .64, 0), 'f')], drag=[(0, (1.4,), 'f'), (.17, (1.8,), 'f'), (.21, (4.2,), 'f'), (.32, (3.0,), 'f'), (.54, (1.6,), 'f'), (1.0, (1.2,), 'f')], sink=.9, eddy=.3, quick=[(0, (2.4,)), (.30, (2.8,)), (.46, (2.0,)), (.7, (1.4,)), (1.0, (1.3,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.08, STREAM, (0, .30, .2), 0), (.155, narrow(T.SLIM, 1.5, .12), (0, .05, .15), -24), (.25, T.TRAP, (0, .06, .0), 26), (.44, T.TRAP, (0, .06, .0), 20), (.72, narrow(T.SLIM, 1.35, .10), (0, .12, .10), 8), (1.0, REST0, (0, .22, .10), 0)])
DEF['reel'] = reel
#@ haul_go
# base='glide' also='riptide' start='haul'. Also the maker of `reel_go`. Told to swim on: out of the lunge (haul, from 0.46) or out of the pull (reel, from 0.46) straight into the first stroke
def leave(name, t0, k1, T0, e0, cl, ease='G', **low):      # ease: how he gets into k1; low: what else the second pose needs, on the way down into the glide
    TRAIL = np.stack([np.stack([nrm(D(a, 0) * (.20 - .03 * j) + A([0, .55 + .10 * j, -.62 + .08 * j])) for j in range(5)]) for a in TA]); b = mid(name, t0); k2 = {**dict(hip=(.02, -.20, .78), hips=(62, 1, 5), spine=(-5, 0, 3), tall=(1.06,)), **low}
    pu = ((-.3, e0, 'f'), (0, e0, 'f'), *((((.08, 1.15, 'f'),)) if e0 < 0 else ((.03, e0, 'f'),)), (.23, -.95, 'f'), (.32, -.95, 'f'), (T0, -.55, 'f'), (.95, -.55, 'f'))
    return seq(T0, (.17, k1, ease), (.34, k2, 'a'), base='glide', begin=b, since=t0, wing=42, pulse=Pulse(rest=-.55, extra=pu), lag=.45, start=name, stream=[(0, (0, .4, -.6), 'f'), (.12, (0, 2.2, 0), 'f'), (.30, (0, SPEED * 1.25, 0), 'f'), (T0, (0, SPEED, 0), 'f')], swirl=[(0, A(CL[name]['swirl'](t0), float), 'f'), (.35, (0,), 'f'), (T0, (0,), 'f')], drag=[(0, (1.6,)), (.2, (2.2,)), (T0, (1.,))], eddy=.6, sink=.6, jet=3., quick=[(0, (2.,)), (T0, (1.4,))], astern=1.4, aim=dict(tent=lambda t: (np.full((8, 5), .88 * float(sm(0, .30, t))), TRAIL)), cloak=[(0, cl, (0, .0, .1), -10), (.20, narrow(T.SLIM, 1.25, .1), (0, .1, .2), -4), (T0, STREAM, (0, .30, .22), 0)])
def haul_go(): return leave('haul', .46, dict(hip=(.02, -.14, 1.06), hips=(34, 3, 16), spine=(6, 2, 14), look=(0, -4), clavL=(4, 10), handR=pol((-.60, .18, -.20)), axis=(-146, -12), gripR=(-.24,), handL=pol((.66, -.26, .20)), pointL=pol((.6, -.6, .1)), palmL=pol((-.75, -.3, -.5)), poleL=pol((.6, .5, -.5)), arm=(1.2,), armL=(1.2,), tall=(1.06,)), .54, 1.2, T.TRAP)
DEF['haul_go'] = haul_go
#@ reel_go
# base='glide' also='haul_go' start='reel'
def reel_go(): return leave('reel', .46, dict(hip=(.03, -.20, .72), hips=(46, 4, 18), spine=(8, 2, 18), look=(0, -4), clavL=(-10, 0), handR=pol((-.50, .02, -.28)), axis=(-140, -8), gripR=(-.22,), handL=pol((.36, .0, -.44)), pointL=pol((.1, -.7, -.6)), poleL=pol((.85, .55, .1)), fistL=(.4,), arm=(1.2,), tall=(1.08,)), .54, -.9, narrow(T.SLIM, 1.5, .12))
DEF['reel_go'] = reel_go
#@ attack1_go
# base='glide' also='haul_go' start='attack1'. Told to swim on 0.1 s after the thrust: the bell that stopped him is full, it snaps shut and is his first stroke; the lance sinks along his right side while he passes it. The compact thrust uses it too
def attack1_go(): return leave('attack1', .656, dict(hip=(.05, -.42, .84), hips=(42, 5, 20), spine=(8, -4, 14), look=(0, -6), clavR=(10, 0), clavL=(-8, 2), axis=(-74, -14), handR=pol((-.34, -.36, -.28)), gripR=(-.20,), poleR=pol((-.8, .4, .1)), awayR=(-.2, 0, -.5), handL=pol((.46, .10, -.10)), pointL=pol((.4, .7, -.3)), tall=(1.08,), arm=(1.2,)), .52, 1.2, narrow(T.SLIM, 1.5, .2))
DEF['attack1_go'] = attack1_go
#@ attack2_go
# base='glide' also='haul_go' start='attack2'. Told to swim on out of the full sweep: he does not turn back, he goes on round and comes out of the turn swimming
def attack2_go():
    gl = home('glide'); gl['look'] = A((0, -6)); lo = {**gl, 'hip': A((.02, -.10, 1.0)), 'hips': A((26, 0, 0)), 'spine': A((8, 0, -8)), 'axis': A((-112, -8)), 'handR': pol((-.62, .06, -.14)), 'gripR': A((-.34,)), 'poleR': pol((-.5, .6, -.4)), 'arm': A((1.3,)), 'handL': pol((.56, .10, -.10)), 'tall': A((1.04,))}
    TRAIL = np.stack([np.stack([nrm(D(a, 0) * (.20 - .03 * j) + A([0, .55 + .10 * j, -.62 + .08 * j])) for j in range(5)]) for a in TA]); S = shapes(); c = {}; yaw = lambda t: float(c['hips'](t)[2])
    def tents(t):      # from the wheel into the stream behind him, both turning with him
        u = float(sm(.10, .44, t)); a = np.radians(yaw(t) + 360); R = A([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); return np.full((8, 5), .93 - .05 * u), S['train'](yaw(t) + 152, -100, -26, 8, 4) * (1 - u) + TRAIL @ R.T * u
    c.update(seq(.56, (.15, turned(lo, -190), 'a'), (.33, turned({**gl, 'hips': A((52, 0, 2)), 'axis': A((-146, -10))}, -310), 'a'), begin=mid('attack2', .656), end=turned(gl, -360), since=.656, wing=42, start='attack2', pulse=Pulse(rest=-.55, extra=((-.3, .95, 'f'), (0, .95, 'f'), (.06, .9, 'f'), (.30, -.95, 'f'), (.38, -.95, 'f'), (.56, -.55, 'f'), (.95, -.55, 'f'))), lag=.45,
        stream=[(0, (0, 1.2, -.4), 'f'), (.14, (0, 2.0, 0), 'f'), (.36, (0, SPEED * 1.2, 0), 'f'), (.56, (0, SPEED, 0), 'f')], swirl=[(0, A(CL['attack2']['swirl'](.656), float), 'f'), (.40, (0,), 'f'), (.56, (0,), 'f')], drag=[(0, (1.8,)), (.2, (2.2,)), (.56, (1.,))], eddy=.6, sink=.6, jet=3., quick=[(0, (2.,)), (.56, (1.4,))], astern=1.4, aim=dict(tent=tents), cloak=[(0, narrow(T.SLIM, 1.5, .16), (0, .22, .22), 24), (.28, narrow(T.SLIM, 1.25, .1), (0, .1, .2), 8), (.56, STREAM, (0, .30, .22), 0)])); c['home'] = 'glide'; return c
DEF['attack2_go'] = attack2_go
#@ attack2q_go
# base='glide' also='haul_go' start='attack2q'. The same out of the compact sweep: no turn right round
def attack2q_go(): return leave('attack2q', .656, dict(hip=(-.05, -.14, .98), hips=(34, -5, -22), spine=(8, -2, -18), look=(0, -6), clavR=(-14, 2), clavL=(8, 0), axis=(-124, -10), handR=pol((-.62, .12, -.16)), gripR=(-.32,), poleR=pol((-.5, .6, -.4)), awayR=(-.3, .1, -.5), handL=pol((.48, -.08, -.10)), pointL=pol((.5, .2, -.5)), tall=(1.05,), arm=(1.3,)), .52, .8, narrow(T.SLIM, 1.5, .16))
DEF['attack2q_go'] = attack2q_go
#@ sand_go
# also='reel' (leave). W > swimming on, from 0.50 of the throw: the bell he was torn up with snaps shut and is his first stroke, the lance goes on over his head and lies down along his side
def sand_go(): return leave('sand', .50, dict(hip=(-.02, -.12, 1.02), hips=(32, 0, 14), spine=(8, 0, 16), look=(0, -8), crown=(4, 4), clavR=(4, 12), handR=pol((-.34, -.30, .30)), axis=(150, 58), gripR=(-.20,), poleR=pol((-.9, .2, .2)), awayR=(-.3, -.3, .2), handL=pol((.46, -.02, -.24)), pointL=pol((.5, .3, -.6)), onL=(0,), arm=(1.2,), armL=(1.2,), tall=(1.05,)), .58, .6, T.TRAP, ease='f', handR=pol((-.52, .06, -.06)), axis=(188, 14), poleR=pol((-.8, .4, .1)), awayR=(-.4, .1, -.3))
DEF['sand_go'] = sand_go
#@ tug
# base='glide' start='idle'. The tether in his movement (storyboard scripts/hadal_lead_poses.py, yolowen: "All three"). Setting off: he catches the thread out at his side while the bell fills (0.07), one tug past his hip like a swimmer's arm, the bell snaps shut and he leaps (0.17), straight into the first stroke. Small and narrow, he does it often
def tug():
    TRAIL = np.stack([np.stack([nrm(D(a, 0) * (.20 - .03 * j) + A([0, .55 + .10 * j, -.62 + .08 * j])) for j in range(5)]) for a in TA])
    k = dict(hip=(0, .02, .86), hips=(26, 0, 8), spine=(16, 0, 14), look=(0, -4), clavL=(10, 8), handL=pol((.62, -.34, .06)), pointL=pol((.8, -.6, .1)), palmL=pol((.1, .1, -.9)), poleL=pol((.5, .6, -.6)), fistL=(.75,), armL=(1.20,), handR=pol((-.44, .20, -.28)), axis=(-162, -8), gripR=(-.12,))
    t = dict(hip=(.02, -.24, .84), hips=(58, 2, -16), spine=(0, 0, -20), look=(0, -6), crown=(-20, 8), clavL=(-20, 4), handL=pol((.70, .52, .04)), pointL=pol((.6, .8, .1)), palmL=pol((-.6, .1, -.7)), poleL=pol((.8, -.1, .5)), fistL=(.95,), armL=(1.32,), arm=(1.08,), tall=(1.07,), handR=pol((-.42, .28, -.24)), axis=(-168, -12), gripR=(-.14,))
    g = dict(hip=(.02, -.18, .78), hips=(62, 1, 4), spine=(-5, 0, 2), tall=(1.03,), handL=pol((.40, .42, -.24)), pointL=pol((.3, .85, -.3)), fistL=(.5,), armL=(1.08,))
    return seq(.56, (.07, k, 'f'), (.17, t, 'h'), (.36, g, 'a'), base='glide', begin=home('idle'), start='idle', wing=42, pulse=Pulse(rest=-.55, extra=((-.3, -.45, 'f'), (0, -.45, 'g'), (.075, .30, 'f'), (.18, -1., 'h'), (.28, -.95, 'f'), (.56, -.55, 'f'), (.95, -.55, 'f'))), lag=.45, stream=[(0, (0, .8, 0), 'f'), (.08, (0, 1.6, 0), 'f'), (.20, (0, SPEED * 1.3, 0), 'f'), (.56, (0, SPEED, 0), 'f')], drag=[(0, (1.4,)), (.2, (2.2,)), (.56, (1.,))], eddy=.6, sink=.6, jet=3.,
        quick=[(0, (2.2,)), (.56, (1.4,))], astern=1.4, aim=dict(tent=lambda t: (np.full((8, 5), .88 * float(sm(.04, .26, t))), TRAIL)), cloak=[(0, REST0, (0, .22, .10), 0), (.16, narrow(T.SLIM, 1.15, .1), (0, .2, .2), 0), (.56, STREAM, (0, .30, .22), 0)])
DEF['tug'] = tug
#@ swing
# base='glide' start='glide'. The sharp turn: he catches the thread out at his left (0.07), it goes tight and he hangs in it, arm and thread one line, all of him flung out on the other side (0.15 to 0.24), lance and tentacles farthest; then the bell snaps shut and lets him go into the new direction (0.36). Which way he faces is made in the game (hadalmodel.js, `swing`): his left side to the jelly while he hangs
def swing():
    on = held(.05, .14, .25, .42); back = held(.24, .36, .60, .90); OUT = np.stack([way((-.70, .30 + .3 * s, -.60), (-.88, .36 + .22 * s, -.34), (-.95, .40 + .16 * s, -.08), (-.92, .50 + .22 * s, .06), (-.80, .66 + .36 * s, .14)) for s in SA]); CO = np.stack([way((-.66, .50 + .3 * m, .20), (-.80, .52 + .34 * m, .10), (-.86, .52 + .36 * m, .0), (-.84, .56 + .4 * m, -.02), n=4) for m in MM])
    TRAIL = np.stack([np.stack([nrm(D(a, 0) * (.20 - .03 * j) + A([-.10, .75 + .06 * j, -.42 + .08 * j])) for j in range(5)]) for a in TA])
    k = dict(hip=(.02, .0, .86), hips=(42, 14, 12), spine=(4, 4, 14), look=(14, -2), clavL=(8, 12), handL=pol((.90, -.18, .14)), pointL=pol((1, -.2, .2)), palmL=pol((0, -.5, -.8)), poleL=pol((.1, .7, -.7)), fistL=(.8,), armL=(1.40,), handR=pol((-.52, .24, -.14)), axis=(-140, -10), gripR=(-.2,))
    h = dict(hip=(-.12, .0, 1.02), hips=(8, 50, 10), spine=(6, 22, 14), look=(24, 4), crown=(14, 6), clavL=(4, 34), clavR=(-6, 8), handL=pol((.94, -.10, .40)), pointL=pol((1, -.1, .3)), palmL=pol((0, -.6, -.8)), poleL=pol((.1, .8, -.6)), fistL=(.95,), armL=(1.6,), arm=(1.35,), handR=pol((-.66, .10, .06)), axis=(-92, -4), gripR=(-.4,), poleR=pol((-.5, .6, -.5)), tall=(1.10,), sharp=(1.12,))
    o = dict(hip=(.0, -.22, .86), hips=(58, 8, -10), spine=(-2, 4, -10), look=(0, -6), crown=(-20, 8), clavL=(-6, 6), clavR=(-12, -2), handL=pol((.62, .30, -.02)), pointL=pol((.7, .6, .1)), palmL=pol((-.4, .3, -.7)), poleL=pol((.8, -.1, .5)), fistL=(.3,), armL=(1.18,), arm=(1.1,), handR=pol((-.48, .24, -.20)), axis=(-158, -10), gripR=(-.2,), tall=(1.06,))
    return seq(.62, (.07, k, 'f'), (.15, h, 'a'), (.24, {**h, 'hip': (-.16, .02, 1.04), 'hips': (10, 54, 6)}, 'g'), (.36, o, 'a'), base='glide', begin=home('glide'), start='glide', wing=42, pulse=Pulse(rest=-.55, extra=((-.3, -.55, 'f'), (0, -.55, 'g'), (.12, 1.15, 'f'), (.24, 1.20, 'f'), (.345, -1., 'h'), (.44, -.95, 'f'), (.62, -.55, 'f'), (.95, -.55, 'f'))), lag=.40, own=lambda t: 1 - .7 * on(t), stream=[(0, (0, SPEED, 0), 'f'), (.10, (-4, 2.4, 0), 'f'), (.24, (-5, 1.6, 0), 'f'), (.38, (-.8, SPEED * 1.2, 0), 'f'), (.62, (0, SPEED, 0), 'f')], drag=[(0, (1.,)), (.12, (2.6,)), (.26, (2.4,)), (.62, (1.,))], eddy=.5, sink=.5, jet=3.,
        quick=[(0, (2.4,)), (.40, (2.,)), (.62, (1.4,))], astern=1.4, aim=dict(tent=lambda t: (np.maximum(A([.55, .8, .92, .94, .94]) * on(t), .85 * back(t)), OUT * (1 - float(sm(.25, .36, t))) + TRAIL * float(sm(.25, .36, t))), cloak=lambda t: (np.full((7, 4), .9 * on(t)), CO)), cloak=[(0, STREAM, (0, .30, .22), 0), (.14, T.TRAP, (-.2, .10, .1), 0), (.26, T.TRAP, (-.2, .10, .1), 0), (.40, narrow(T.SLIM, 1.2, .1), (0, .15, .2), 0), (.62, STREAM, (0, .30, .22), 0)])
DEF['swing'] = swing
#@ heave
# base='glide' start='glide'. The jelly left behind (yolowen, 2026-12-29: "yanks it from over the shoulder, similar to carrying a weight on a tether"). He never turns round: the hand is back over his left shoulder, the weight pulls him upright and the bell fills (0.12), then one yank down and forward past his chest, all of him folds after it and the bell snaps shut (0.25); he carries it on over the shoulder while it comes (to 0.60) and swims on
def heave():
    TRAIL = np.stack([np.stack([nrm(D(a, 0) * (.20 - .03 * j) + A([0, .70 + .08 * j, -.46 + .08 * j])) for j in range(5)]) for a in TA])
    b = dict(hip=(0, .30, .96), hips=(6, 2, -10), spine=(-14, 0, -20), look=(0, 4), crown=(12, 6), clavL=(-16, 28), clavR=(-8, 2), handL=pol((.16, .30, .40)), pointL=pol((-.1, .9, .35)), palmL=pol((-.8, 0, .5)), poleL=pol((.6, -.6, .6)), fistL=(.95,), armL=(1.35,), handR=pol((-.42, .10, -.30)), axis=(-164, -8), gripR=(-.12,), tall=(1.06,))
    m = {**b, 'hip': (0, -.04, .88), 'hips': (38, 0, 0), 'spine': (4, 0, 0), 'clavL': (4, 24), 'handL': pol((.24, -.14, .50)), 'pointL': pol((-.1, -.3, .95)), 'palmL': pol((-.7, -.6, -.1)), 'poleL': pol((.85, -.4, .1)), 'armL': (1.40,), 'crown': (-6, 8)}   # past his ear, not out to the side
    y = dict(hip=(0, -.52, .72), hips=(70, -2, 14), spine=(26, 0, 24), look=(0, -14), crown=(-24, 10), clavL=(26, -4), clavR=(-14, 0), handL=pol((-.06, -.66, -.30)), pointL=pol((-.3, -.8, -.5)), palmL=pol((-.5, .2, -.8)), poleL=pol((.9, -.1, -.1)), fistL=(.95,), armL=(1.50,), handR=pol((-.40, .34, -.26)), axis=(-170, -12), gripR=(-.12,), tall=(1.10,), sharp=(1.08,))
    c = dict(hip=(0, -.22, .76), hips=(64, 0, 6), spine=(12, 0, 10), look=(0, -8), crown=(-16, 10), clavL=(14, 6), handL=pol((.10, -.46, -.06)), pointL=pol((-.1, -.8, .3)), palmL=pol((-.7, .3, -.6)), poleL=pol((.9, -.2, -.4)), fistL=(.9,), armL=(1.25,), tall=(1.03,))
    e = dict(hip=(0, -.05, .72), hips=(61, 0, 2), handL=pol((.34, -.06, -.34)), pointL=pol((.6, .1, -.8)), palmL=pol((-.8, 0, -.4)), poleL=pol((.9, 0, .1)), fistL=(.3,), armL=(1.05,))   # lets go downward: straight from the front to the back the hand would flip
    return seq(1., (.12, b, 'f'), (.19, m, 'h'), (.26, y, 'a'), (.42, c, 'a'), (.60, c, 'g'), (.78, e, 'f'), base='glide', begin=home('glide'), start='glide', wing=42, pulse=Pulse(rest=-.55, extra=((-.3, -.55, 'f'), (0, -.55, 'g'), (.13, .45, 'f'), (.26, -1., 'h'), (.44, -.90, 'f'), (1., -.55, 'f'), (1.3, -.55, 'f'))), lag=.45, stream=[(0, (0, SPEED, 0), 'f'), (.12, (0, 1.2, 0), 'f'), (.28, (0, SPEED * 1.35, 0), 'f'), (.60, (0, SPEED, 0), 'f'), (1., (0, SPEED, 0), 'f')], drag=[(0, (1.,)), (.24, (2.2,)), (.60, (1.,)), (1., (1.,))], eddy=.6, sink=.55, jet=3.,
        quick=[(0, (2.2,)), (1., (1.4,))], astern=1.4, aim=dict(tent=lambda t: (np.full((8, 5), .85 * float(sm(.05, .28, t) * (1 - sm(.62, .96, t)))), TRAIL)), cloak=[(0, STREAM, (0, .30, .22), 0), (.12, narrow(T.SLIM, 1.1, .1), (0, .2, .12), 0), (.27, narrow(T.SLIM, .9, .12), (0, .34, .24), 0), (.60, STREAM, (0, .30, .22), 0), (1., STREAM, (0, .30, .22), 0)])
DEF['heave'] = heave
#@ dive
# also='riptide'. R, first half (0.35, then he is gone): the bell fills and throws him up, he turns over in the air, the lance straight down, and goes through the ground head first, long as an arrow, bell, tentacles and cloak a fountain upside down behind him
def dive():
    on = held(.17, .23, 2., 3.); B_ = np.stack([way(D(a, 66), D(a, 80), D(a, 70), n=3) for a in RA]); C_ = np.stack([way(D(180 - m * 34, 40), D(180 - m * 34, 66), D(180 - m * 34, 74), D(180 - m * 34, 60), n=4) for m in MM]); T_ = np.stack([way(D(a, 78), D(a, 82), D(a, 80), D(a, 66), D(a, 40)) for a in TA]); hz = dict(clavR=(16, 14), clavL=(16, 14), onL=(1,), awayL=(0, -.5, -.2), poleL=pol((.8, .1, .3)), gripL=(-.46,), armL=(1.4,))
    lo = dict(hip=(0, .06, .78), hips=(26, 4, -26), spine=(28, 4, -28), look=(0, -16), axis=(-150, 0), handR=pol((-.38, .0, -.36)), crown=(-14, 12), clavL=(14, 0), tall=(.86,))
    top = dict(hip=(0, .10, 1.62), hips=(34, 0, 0), spine=(10, 0, 0), look=(0, -40), crown=(-10, 0), handR=pol((-.12, -.36, .42)), axis=(-8, -30), gripR=(-.10,), poleR=pol((-.8, .1, .0)), awayR=(0, -.3, -.4), tall=(1.12,), sharp=(1.05,), arm=(1.3,), **hz)
    over = dict(hip=(0, .30, 1.72), hips=(146, 0, 0), spine=(20, 0, 0), look=(0, -50), crown=(-10, 0), handR=pol((.16, -.40, -.44)), axis=(0, -86), gripR=(-.10,), poleR=pol((-.8, .1, .3)), awayR=(0, -.4, -.4), tall=(1.16,), sharp=(1.2,), arm=(1.5,), **hz); under = {**over, 'hip': (0, .10, -3.9), 'hips': (172, 0, 0), 'spine': (6, 0, 0), 'tall': (1.40,), 'sharp': (1.3,)}
    return seq(.40, (.085, lo, 'f'), (.165, top, 'a'), (.225, over, 'a'), (.350, under, 'a'), start='idle', wing=46, end=under, off=dict(hips=-.006), sea=lambda t: A([4., 4., 4.]) * float(sm(.16, .24, t)), inside=True,
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.085, 1.2, 'f'), (.145, -.98, 'h'), (.20, .5, 'f'), (.27, -.7, 'f'), (.6, -1., 'f'))), lag=.28, own=lambda t: 1 - on(t), drape=lambda t: (np.full(3, .92 * on(t)), B_), aim=dict(tent=lambda t: (np.full(5, .95 * on(t)), T_), cloak=lambda t: (np.full((7, 4), .94 * on(t)), C_), fil=lambda t: (np.full((2, 2), .9 * on(t)), A([way(D(a, 80), D(a, 60), n=2) for a in (130, -130)]))),
        swirl=[(0, (0,), 'f'), (.085, (-30,), 'f'), (.17, (0,), 'f'), (.4, (0,), 'f')], stream=[(0, (0, .64, 0), 'f'), (.09, (0, .64, 0), 'f'), (.11, (0, 0, -12), 'f'), (.17, (0, 0, -4), 'f'), (.22, (0, 0, 12), 'f'), (.4, (0, 0, 16), 'f')], drag=[(0, (1.3,), 'f'), (.1, (4,), 'f'), (.4, (5,), 'f')], sink=.6, eddy=.3, quick=[(0, (2.2,)), (.2, (3.,)), (.4, (3.,))],
        cloak=[(0, REST0, (0, .22, .10), 0), (.085, narrow(T.SLIM, 1.3, .08), (0, .05, .10), 30), (.16, STREAM, (0, .05, -.1), 0), (.40, STREAM, (0, .05, -.1), 0)])
DEF['dive'] = dive
#@ rise
# also='riptide'. R, second half, at the jelly: out of the ground like a shot, lance first (up in 0.09), and there the biggest shape he has: bell, cloak and tentacles burst open, the lance stands against the sky, the left hand open over them; then it presses down, and the sea comes down with it (0.32); he hangs, and sinks into his hover
def rise():
    on = held(.10, .16, .44, .62); hang = held(.10, .16, .46, .66); e0, e1, e2, e3 = [(lambda q: lambda m: q[abs(m)])(q) for q in ([-18, -6, 20, 34], [-54, -32, 12, 30], [-74, -54, 0, 14], [-70, -60, -18, -16])]; z = lambda m, *q: 180 - np.sign(m) * q[abs(m)]
    B_ = np.stack([way(D(a, 0), D(a, -36), D(a, -72), n=3) for a in RA]); C_ = np.stack([way(D(z(m, 0, 24, 60, 86), e0(m) + 14), D(z(m, 0, 26, 68, 92), e1(m) + 24), D(z(m, 0, 26, 70, 90), e2(m) + 26), D(z(m, 0, 26, 64, 74), e3(m) + 18), n=4) for m in MM]); T_ = np.stack([way(D(a, -30), D(a + 4, -40), D(a + 12, -52), D(a + 30, -46), D(a + 60, -20)) for a in TA])
    top = dict(hip=(0, .02, 1.62), hips=(2, 0, 0), spine=(-10, 0, -6), look=(2, -30), clavR=(0, 30), clavL=(0, 24), crown=(6, 24), handR=pol((-.36, -.10, .50)), axis=(0, 88), gripR=(-.26,), poleR=pol((-.8, .1, -.5)), awayR=(-.4, 0, .5), arm=(1.4,), tall=(1.18,), sharp=(1.35,), handL=pol((.42, -.26, .42)), pointL=pol((.4, -.5, .8)), palmL=pol((0, -.9, -.4)), poleL=pol((.7, .3, -.3)), fistL=(.02,), armL=(1.3,))
    low = {**top, 'hip': (0, .02, -1.30), 'spine': (0, 0, 0), 'look': (0, 30), 'handL': pol((.10, -.10, -.50)), 'pointL': pol((0, -.1, -1)), 'palmL': pol((-1, 0, 0)), 'tall': (1.40,), 'clavL': (10, 0)}
    press = {**top, 'hip': (0, .0, 1.22), 'hips': (10, 0, 0), 'spine': (12, 0, -10), 'look': (2, -50), 'handL': pol((.36, -.46, -.26)), 'pointL': pol((.5, -.9, .25)), 'palmL': pol((0, -.1, -1)), 'poleL': pol((.7, .3, -.2)), 'clavL': (12, -6), 'tall': (.90,), 'sharp': (1.12,), 'armL': (1.35,)}
    return seq(.95, (.085, {**low, 'hip': (0, .02, 1.45)}, 'a'), (.150, top, 'h'), (.225, {**top, 'hip': (0, .02, 1.68), 'tall': (1.12,)}, 'f'), (.315, press, 'h'), (.46, {**press, 'hip': (0, .0, 1.30), 'tall': (1.08,)}, 'f'), (.72, {'hip': (0, .03, 1.10), 'axis': (-120, 20), 'handR': pol((-.46, -.12, -.16)), 'handL': pol((.40, -.30, -.30)), 'gripR': (-.10,)}, 'a'), begin=low, wing=44, off=dict(axis=.0), inside=True, sea=lambda t: A([4., 4., 4.]) * float(1 - sm(.08, .20, t)),
        pulse=Pulse(rest=-.45, extra=((-.4, -1., 'f'), (0, -1., 'f'), (.085, -1., 'g'), (.155, 1.40, 'h'), (.24, 1.1, 'f'), (.325, 1.35, 'f'), (.50, 1.2, 'f'), (.80, -.5, 'f'), (.86, -.45, 'f'), (1.2, -.45, 'f'))), lag=.26, own=lambda t: 1 - .8 * on(t), drape=lambda t: (np.full(3, .8 * on(t)), B_), aim=dict(tent=lambda t: (A([.9, .9, .85, .8, .7]) * hang(t), T_), cloak=lambda t: (np.full((7, 4), .96 * on(t)), C_)),
        spray=[(0, (0., 0.)), (.08, (0., 0.)), (.12, (10., 2.)), (.22, (3., 1.)), (.40, (.8, .6)), (.60, (0., 0.))], stream=[(0, (0, 0, -11), 'f'), (.09, (0, 0, -9), 'f'), (.16, (0, 0, 0), 'f'), (.34, (0, .2, 1.4), 'f'), (.60, (0, .4, 1.4), 'f'), (.95, (0, .64, 0), 'f')], drag=[(0, (5,)), (.14, (4.,)), (.35, (1.8,)), (.95, (1.3,))], sink=.85, eddy=.4, cushion=.8, quick=[(0, (3.,)), (.25, (2.6,)), (.5, (1.5,)), (.95, (1.4,))],
        cloak=[(0, STREAM, (0, .05, -.1), 0), (.085, STREAM, (0, .05, -.1), 0), (.15, T.TRAP, (0, 0, .10), 0), (.46, T.TRAP, (0, .04, .15), 0), (.72, narrow(T.SLIM, 1.4, .1), (0, .15, .15), 0), (.95, REST0, (0, .22, .10), 0)])
DEF['rise'] = rise
#@ watch
# also='riptide'. ---------------------------------------------------------------- the idle yolowen picked: The Watch, second version: he moves WITH the water. The lance stands in the sea floor, one hand on it; the swell carries him round behind it in a figure of eight, he lays himself into every sweep, and where it turns the bell blooms wide and throws him back the other way
TW = 5.6; STAFF = ((-160, -88.5), (-.60, -.44, -.10)); WQ = TAU / TW
def th(t): return WQ * t + .16 * (np.sin(2 * WQ * t - np.pi - 1.) + np.sin(1.))      # where he is on the eight: quick just after a turn, then he coasts
def bloom(t): return max(0., np.sin(th(t) - .15) ** 2) ** 3      # 1 where the swell turns, at both ends
SW = lambda t: (np.sin(th(t)), np.cos(th(t)))
def sway(t):
    """Body channels at time t of the swell. Third version (yolowen: "a little too much, the idea is right, tighten it up"): less than half as far, the head stays over the lance and watches. Fourth (yolowen: "why does his arm grow during his idle animation?"): lance nearer, hand higher, the shoulder reaches after it, so the arm keeps its own length."""
    s_, c_ = SW(t); s1, c1 = SW(t - .16); s2, c2 = SW(t - .32); b = bloom(t); b1 = bloom(t - .12)
    return dict(gripR=(-.70 - .06 * b,), clavR=(11 + 13 * s_, 2), hip=(-.035 + .125 * s_, .06 - .05 * s_ + .05 * np.sin(2 * th(t)), .90 + .09 * b), hips=(8 - 4 * b, 13 * c_, 12 + 9 * c_ + 9 * s_), spine=(12 - 8 * b1, 4 * c1 - 2 * s1, 8 + 6 * c1 + 9 * s1), look=(-14 * c1 + 6 * s2, -10 + 5 * b1), crown=(6 + 7 * b1, 10), handL=(58 + 10 * s1 - 9 * c2, -34 + 16 * b1, .56), pointL=(62 + 12 * s2 - 14 * c2, -34 + 18 * b1, 1.), clavL=(-3 * b1, 5 * b1), tall=(1.0 + .035 * b,))
WP = dict(awayR=(-.5, .3, .2), poleR=pol((-.8, .3, -.3)), onL=(0,), palmL=pol((-.1, -.3, -.95)), poleL=pol((.8, .5, -.1)), fistL=(.04,), arm=(1.12,), armL=(1.05,)); WP.update({k: tuple(np.ravel(v)) for k, v in sway(0).items()})
def streaming(t):
    """Bell, tentacles and cloak in the swell, (weight, ways) each: everything trails the way he came, later and later toward the tips, and swings through under him where the swell turns."""
    def d(lag, back, down, a, out, k=1.):      # one piece: behind his way by lag seconds
        s_, c_ = SW(t - lag); b = bloom(t - lag); r = D(a, 0); return nrm(A([-.62 * k * c_, back + .12 * np.sin(2 * th(t - lag)), -down * (1 - .22 * b)]) + r * (out + .30 * b))
    B = np.stack([np.stack([d(.05, .10, .75, a, .85, .5), d(.16, .14, .85, a, .50, .8), d(.28, .18, .75, a, .28, 1.)]) for a in RA])
    X = np.stack([np.stack([d(.10 + .13 * j, .25, .95 - .13 * j, a + 16 * j, .42 - .05 * j, .6 + .14 * j) for j in range(5)]) for a in TA])
    C = np.stack([np.stack([d(.10 + .12 * j, .75 - .06 * j, .85 - .20 * j, 180 - m * 26, .30 + .10 * j, .45 + .22 * j) for j in range(4)]) for m in MM])
    return (.45, B), (.62, X), (.70, C)
def watch():
    p = lambda k: lambda t: A(np.ravel(sway(t)[k]), float); X = lambda i, n: lambda t: (np.full(n, streaming(t)[i][0]), streaming(t)[i][1]); w = lambda t, lag=0.: SW(t - lag)[1]
    return clip(TW, True, {**I0, **WP}, pulse=Pulse((TW * .25 - 1.10, .50, 1.15, .32), (TW * .75 - 1.10, .50, 1.15, .32), T=TW, rest=-.40, shut=.7), staff=lambda t: (1., *STAFF), spare=.24, beside=.3, soft=((['tent_3_e', 'tent_4_e'], 32),), stream=lambda t: A([.45 * w(t, .5), .30, .05]), pull=1.1, eddy=.45, sink=.55, own=lambda t: .3, cushion=.8, inside=True, rounds=2, **{k: p(k) for k in sway(0)},
        drape=X(0, 3), aim=dict(tent=X(1, (8, 5)), cloak=X(2, (7, 4))), splay=.4, cape=None, cloak=[(q, narrow(T.SLIM, 1.35, .2), (-.16 * SW(q)[1], .25, .08 + .12 * bloom(q)), 0) for q in np.linspace(0, TW, 15)], flutter=.035, even=0)
DEF['watch'] = watch
#@ plant
# also='riptide' start='idle'. From the hover into the watch: the bell fills, the lance goes up, the point turns down and he drives it into the sea floor (0.46); the current takes him
def plant():
    up = dict(hip=(-.02, .06, 1.08), hips=(-6, 0, 6), spine=(-8, 0, -4), look=(-8, -20), crown=(14, 6), gripR=(-.42,), clavR=(6, 22), awayR=(-.5, .2, .3), poleR=pol((-.8, .2, .1)), handL=pol((.40, -.34, .18)), pointL=pol((.5, -.8, .3)), palmL=pol((-.1, -.4, -.9)), poleL=pol((.8, .2, -.3)), arm=(1.3,), armL=(1.05,), tall=(1.12,)); dn = {**WP, 'hip': (.10, .22, .50), 'hips': (18, -6, 4), 'spine': (26, 2, 0), 'look': (-14, -40), 'crown': (-14, 6), 'gripR': (-.56,), 'clavR': (4, 2), 'handL': pol((.44, .24, .22)), 'pointL': pol((.7, .5, .3)), 'palmL': pol((.2, -.4, -.9)), 'poleL': pol((.6, .5, -.4)), 'tall': (.86,)}
    side = {**up, 'hip': (.06, .12, 1.04), 'spine': (2, 0, -12), 'look': (-14, -14), 'handR': pol((-.52, -.20, -.06)), 'axis': (-104, -34), 'gripR': (-.10,), 'poleR': pol((-.7, .5, -.2)), 'handL': pol((.24, -.34, -.34))}
    st = ch((0, (0., .5), 'f'), (.14, (0., .5), 'f'), (.32, (1., .5), 'f'), (.46, (1., 0.), 'h'), (1.1, (1., 0.), 'f')); on = lambda t: float(sm(.44, .95, t))
    return seq(1.10, (.15, side, 'f'), (.32, up, 'f'), (.46, dn, 'h'), (.58, {**dn, 'hip': (.08, .19, .54), 'tall': (.96,)}, 'f'), base='watch', begin=home('idle'), start='idle', staff=lambda t: (float(st(t)[0]), STAFF[0], A(STAFF[1]) + A([.05, -.10, .72]) * float(st(t)[1])), spare=.06, soft=(([f'skirt_{i}_{j}' for i in range(1, 9) for j in 'bc'], 36),), pulse=Pulse(rest=-.40, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.28, -.70, 'f'), (.46, -.6, 'f'), (.68, -.2, 'f'), (.95, -.40, 'f'), (1.4, -.4, 'f'))), lag=.5, own=lambda t: 1 - .75 * on(t), inside=True, splay=0., cape=None, wing=40, stream=[(0, (0, .64, 0), 'f'), (.44, (0, .5, 0), 'f'), (.60, (.5, .4, 0), 'f'), (1.10, (.8, .25, .1), 'f')], pull=1.1, eddy=.45, sink=.7, quick=[(0, (1.4,)), (.46, (2.,)), (1.1, (1.3,))],
        drape=lambda t: (np.full(3, streaming(t)[0][0] * on(t)), streaming(t - 1.10)[0][1]), aim=dict(tent=lambda t: (np.full((8, 5), .62 * on(t)), streaming(t - 1.10)[1][1]), cloak=lambda t: (np.full((7, 4), .70 * on(t)), streaming(t - 1.10)[2][1])), cloak=[(0, REST0, (0, .22, .10), 0), (.30, narrow(T.SLIM, 1.35, .12), (0, .1, .15), 0), (.50, narrow(T.SLIM, 1.1, .05), (0, .2, .3), 0), (1.10, narrow(T.SLIM, 1.2, .1), (.4, .1, .1), 0)])
DEF['plant'] = plant
#@ listen
# also='riptide' start='watch'. Now and then: he sinks low beside the lance, one palm over the ground, and listens (1.9 to 3.7); something is out there: he snaps up, free hand out, the bell shut, dead still (4.05 to 5.8); nothing. One long breath, and he leans into the current again. The lance never leaves the ground (it cut through his skirt)
def listen():
    sit = {**WP, 'hip': (.10, .22, .62), 'hips': (10, 0, 0), 'spine': (36, 0, -6), 'look': (-6, -42), 'crown': (-22, 0), 'gripR': (-.56,), 'handL': pol((.22, -.27, -.46)), 'pointL': pol((.2, -.95, -.2)), 'palmL': pol((0, -.1, -1)), 'poleL': pol((.8, .3, .4)), 'fistL': (.02,), 'tall': (.98,)}
    hark = {**sit, 'spine': (26, 0, 8), 'look': (34, -8), 'crown': (22, 18), 'hip': (.10, .22, .66)}
    see = {**WP, 'hip': (-.04, .08, 1.02), 'hips': (4, 0, 16), 'spine': (6, 0, 22), 'clavR': (20, 2), 'look': (34, 4), 'crown': (28, 26), 'clavL': (-14, 10), 'arm': (1.12,), 'gripR': (-.80,), 'handL': pol((.46, -.33, -.06)), 'pointL': pol((.7, -.7, .15)), 'palmL': pol((.3, -.5, -.8)), 'poleL': pol((.7, .4, -.5)), 'fistL': (.0,), 'armL': (1.05,), 'tall': (1.07,)}
    sigh = {**WP, 'handL': pol((.38, -.30, -.24)), 'pointL': pol((.4, -.7, -.5)), 'hip': (.08, .06, .84), 'hips': (0, -10, 14), 'spine': (-2, 4, 12), 'clavR': (20, 2), 'look': (-10, 6), 'crown': (10, 8), 'gripR': (-.70,), 'tall': (1.06,)}; lean = {**sigh, 'hip': (.10, .06, .72), 'spine': (18, 4, 12), 'gripR': (-.62,), 'look': (-10, -28), 'crown': (-10, 8), 'tall': (.97,)}
    bump = lambda a, b, c_, d: lambda t: float(sm(a, b, t) * (1 - sm(c_, d, t))); W_, L_, S_, B_ = (lambda t: float(1 - sm(1.1, 1.7, t) + sm(7.5, 8.6, t))), bump(1.2, 1.9, 3.72, 3.95), bump(3.78, 4.08, 6.0, 6.6), bump(6.2, 6.9, 7.6, 8.6)
    one = lambda q, n: np.stack([way(*[D(a + t, el) for t, el in q], n=n) for a in RA]); sB, bB = one(((0, -42), (0, -62), (0, -78)), 3), one(((0, -44), (0, -62), (0, -76)), 3)
    lT = np.stack([way(D(a, -66), D(a + 14, -58), D(a + 30, -40), D(a + 50, -22), D(a + 74, -8)) for a in TA]); sT = np.stack([way(D(a, -70), D(236 + 20 * n, -46), D(242 + 18 * n, -14), D(240 + 22 * n, 4), D(230 + 34 * n, 24)) for a, n in zip(TA, SA)]); bT = np.stack([way(D(a, -60), D(a + 8, -80), D(100 + 30 * n, -62), D(92 + 20 * n, -30), D(80 + 30 * n, 6)) for a, n in zip(TA, SA)])
    lC = np.stack([way(D(180 - m * 34, -4), D(180 - m * 34, -30), D(180 - m * 34, -34), D(180 - m * 36, -10), n=4) for m in MM]); sC = np.stack([way(D(236 - m * 16, 12), D(240 - m * 14, 2), D(242 - m * 12, -10), D(240 - m * 14, 0), n=4) for m in MM])
    def mix(t, *q):      # (share, weight, ways) of the four moments
        a = sum(k for k, _, _ in q) + 1e-6; d = nrm(sum(k * x for k, _, x in q) + 1e-6); return sum(k * w for k, w, _ in q) / max(a, 1), d
    def ribs(t): w, d = mix(t, (W_(t), .45, streaming(t)[0][1]), (L_(t), .92, sB), (S_(t), 0., sB * [1, 1, 0] * .01 + [0, 0, -1]), (B_(t), .6, bB)); return np.full(3, w), d
    def tent(t): w, d = mix(t, (W_(t), .62, streaming(t)[1][1]), (L_(t), .94, lT), (S_(t), .88, sT), (B_(t), .75, bT)); return np.full((8, 5), w), d
    def cloak(t): w, d = mix(t, (W_(t), .70, streaming(t)[2][1]), (L_(t), .85, lC), (S_(t), .8, sC), (B_(t), .3, lC)); return np.full((7, 4), w), d
    return seq(8.8, (1.05, {**WP, 'hip': (.10, .07, .86), 'hips': (0, -20, 16), 'spine': (0, 6, 12), 'clavR': (22, 2), 'look': (-10, 4), 'tall': (1.08,)}, 'f'), (1.90, sit, 'f'), (3.30, {**sit, 'hip': (.10, .22, .64), 'look': (-10, -44)}, 'f'), (3.62, hark, 'f'), (3.80, {**hark, 'hip': (.10, .22, .58), 'tall': (.93,)}, 'f'), (4.06, see, 'h'), (4.9, {**see, 'hip': (-.04, .08, .98), 'tall': (1.03,), 'look': (46, 0)}, 'f'), (5.75, {**see, 'hip': (-.04, .08, .98), 'tall': (1.03,), 'look': (14, 0)}, 'f'), (6.75, sigh, 'f'), (7.45, lean, 'f'), base='watch', start='watch', staff=lambda t: (1., *STAFF), spare=.24, beside=.3, inside=True, splay=0., rounds=2, cape=None, even=4,
        pulse=Pulse(rest=-.40, extra=((-.3, -.40, 'f'), (0, -.40, 'f'), (1.05, .3, 'f'), (1.35, -.5, 'f'), (1.95, .0, 'f'), (3.60, -.05, 'f'), (3.80, .15, 'f'), (3.98, -1., 'h'), (5.8, -.85, 'f'), (6.75, .3, 'f'), (7.10, -.5, 'f'), (7.9, .35, 'f'), (8.4, -.4, 'f'), (9.1, -.4, 'f'))), lag=.6, own=lambda t: .25 + .5 * L_(t), stream=[(0, (.8, .25, .1), 'f'), (1.2, (.5, .3, .1), 'f'), (1.9, (0, .1, 0), 'f'), (3.8, (0, .1, 0), 'f'), (3.95, (-.6, 1., -5), 'f'), (4.3, (-1.6, .8, 0), 'f'), (6.0, (-1.2, .8, 0), 'f'), (6.9, (.6, .4, -.3), 'f'), (8.0, (.6, .3, .1), 'f'), (8.8, (.8, .25, .1), 'f')], pull=1.1, eddy=.40, sink=.7, drag=[(0, (1.,)), (3.8, (1.2,)), (3.95, (3.,)), (4.4, (1.4,)), (8.8, (1.,))], quick=[(0, (1.,)), (3.8, (1.4,)), (4.1, (2.4,)), (4.8, (1.2,)), (8.8, (1.,))],
        drape=ribs, aim=dict(tent=tent, cloak=cloak), cloak=[(0, narrow(T.SLIM, 1.2, .1), (.4, .1, .1), 0), (1.9, narrow(T.SLIM, 1.5, .3), (0, .1, .1), 0), (3.8, narrow(T.SLIM, 1.5, .3), (0, .1, .1), 0), (4.1, T.TRAP, (-.4, .2, .0), 0), (5.9, narrow(T.SLIM, 1.3, .15), (-.4, .2, .0), 0), (6.9, narrow(T.SLIM, 1.4, .15), (0, .1, .1), 0), (8.8, narrow(T.SLIM, 1.2, .1), (.4, .1, .1), 0)])
DEF['listen'] = lambda: {**listen(), 'soft': ((['hand_R'], 34),)}      # the wrist turns over as he springs up: shared out over a few pictures
#@ curl
# also='riptide'. The jelly's light is out: bell and tentacles close round him and the lance like an anemone, and he waits. Slow, shallow breaths; once in each round something inside him tries to glow and he shrinks round it
TK = 3.6; CP = dict(hip=(0, .06, .30), hips=(8, 0, 6), spine=(38, 0, 4), look=(8, -46), clavR=(30, 4), clavL=(30, 4), crown=(-52, -14), handR=pol((.17, -.30, .02)), axis=(0, 88), gripR=(-.56,), poleR=pol((-.12, -.1, -.9)), awayR=(0, -.5, 0), onL=(1,), gripL=(-.42,), awayL=(0, -.5, 0), poleL=pol((.12, -.1, -.9)))
def closed(o=0., z=0., k=1.):
    """Bell, tentacles, feelers and cloak shut round him, open a little by o (0..1); z: the tentacles slide on round him (degrees); k: how far the bell has folded up over him, 0 hanging down, on the way it stands wide open."""
    u = lambda a, b: a * (1 - k) + b * k; F = lambda a: max(0, np.cos(np.radians(a - 15))) ** 1.5; q = lambda a: a + 27 * np.sign(np.sin(np.radians(a - 15.01))) * F(a)
    return (np.stack([way(D(u(a, q(a)), u(-50, 46 - 14 * o)), D(u(a, q(a) + 10), u(-62, 100 + 14 * F(a) - 22 * o)), D(u(a, q(a) + 26), u(-66, 138 + 24 * F(a) - 30 * o)), n=3) for a in RA]), np.stack([way(D(a + 82, -24), D(a + 174 + z, 13), D(a + 234 + z, 21), D(a + 296 + 1.5 * z, 15 + 6 * o), D(a + 366 + 2 * z, 10 * o)) for a in TA]),
            np.stack([way(D(180 - m * 26, -40), D(180 - m * 26, -72), D(180 + m * 40, -34), D(180 + m * 62, 24), n=4) for m in MM]), np.stack([way(D(180, 72), D(180, -80), n=2) for a in (130, -130)]))
def beats(n, *k): return (lambda f: lambda t: f(t % n)[0])(ch(*[(a + d, *b) for d in (-n, 0, n) for a, *b in k]))
def curl():
    s = {k: A(v, float) for k, v in CP.items()}; g = beats(TK, (0, 0, 'f'), (1.7, 1, 'f'), (2.15, -.35, 'f'), (2.7, 0, 'f')); w = lambda t, lag=0.: wave(t - lag, TK); o = lambda t: .30 + .55 * g(t); X = lambda i: lambda t: closed(o(t), 20 * w(t, .5))[i]
    return clip(TK, True, {**I0, **CP}, pulse=Pulse((.1, -.70, 1.6, .4), T=TK, rest=-1., shut=1.), staff=lambda t: (0., (0, 88), (0, 0, 0)), hip=lambda t: s['hip'] + A([.20 * w(t), .09 * w(t, .9), .16 + .14 * g(t) + .06 * w(t, .4)]), hips=lambda t: s['hips'] + A([-5 * g(t) + 7 * w(t, 1.1), 17 * w(t, .25), 13 * w(t, .7)]), spine=lambda t: s['spine'] + A([-10 * g(t - .1), 7 * w(t, .5), 5 * w(t, 1.)]), look=lambda t: s['look'] + A([9 * w(t, .9), 9 * g(t - .15)]), crown=lambda t: s['crown'] + A([8 * g(t - .2), 0]), tall=lambda t: A([.96 + .05 * g(t)]), sea=lambda t: A([2., 2., 2.]), steep=.999, inside=True, cape=None, stream=lambda t: A([0, .1, 0]), eddy=.2, sink=.5, own=lambda t: 0.,
        drape=lambda t: (np.full(3, .97), X(0)(t)), aim=dict(tent=lambda t: (np.full((8, 5), .98), X(1)(t)), cloak=lambda t: (np.full((7, 4), .96), X(2)(t)), fil=lambda t: (np.full((2, 2), 1.), X(3)(t))), cloak=[(0, REST0, (0, .1, .05), 0), (TK, REST0, (0, .1, .05), 0)], flutter=.01)
DEF['curl'] = curl
#@ brake
# start='glide'. ================================================================ JOINS (yolowen's rule, docs/CHAMPION_STANDARDS.md "Transitions"): how one move runs into the next
# swimming > standing: a jellyfish brakes with an open bell. The body goes on over the hips for a moment while the bell swings forward and fills (0.17), the tentacles run on under him and past; then the water pushes him back and he sinks into his hover
FLOW = lambda *k: ch(*k)
def brake():
    # soft (yolowen: the first one "looks more like he's coming to a screeching halt"): he never leans back on his heels. He drifts on, rises like a pendulum while the bell swings on under him and fills late (0.42), hangs there for a moment and sinks into his hover.
    # Made for a slow stop: how far skirt, tentacles and cloak fly on, and how far he drifts, is added in the game from his real speed (hadalturn.js, `carry`)
    rise = dict(hip=(.01, -.30, .88), hips=(26, 0, 3), spine=(6, 0, 2), look=(0, -10), clavR=(-4, 0), clavL=(-8, 2), crown=(2, 10), handR=pol((-.52, .06, -.28)), axis=(-150, -14), gripR=(-.08,), poleR=pol((-.8, .3, .1)), handL=pol((.38, -.04, -.30)), pointL=pol((.45, .1, -.8)), palmL=pol((-.6, .1, -.5)), poleL=pol((.8, .1, 0)), fistL=(.08,), tall=(1.02,))
    hang = dict(hip=(.01, -.24, 1.05), hips=(-6, 0, 3), spine=(9, 0, 0), look=(0, -9), clavL=(-6, 5), crown=(12, 7), handR=pol((-.54, -.04, -.20)), axis=(-140, -13), gripR=(-.10,), poleR=pol((-.8, .4, 0)), arm=(1.08,), handL=pol((.48, -.24, -.18)), pointL=pol((.6, -.5, -.2)), palmL=pol((-.5, -.2, -.8)), poleL=pol((.8, .3, -.3)), fistL=(.05,), tall=(1.0,))
    back = dict(hip=(0, .03, 1.03), hips=(4, 0, -1), spine=(6, 0, -3), look=(0, -8), crown=(2, 3), axis=(-144, -12), handL=pol((.38, -.24, -.32)), tall=(1.01,))
    return seq(1.05, (.20, rise, 'a'), (.44, hang, 'f'), (.78, back, 'f'), begin=home('glide'), start='glide', off=dict(spine=.03, crown=.07, handL=.05, handR=.03, look=.02), wing=38, pulse=Pulse(rest=-.45, extra=((-.2, -.55, 'f'), (0, -.55, 'f'), (.10, -.45, 'f'), (.42, -.05, 'f'), (.58, -.12, 'f'), (.95, -.50, 'f'), (1.05, -.45, 'f'), (1.4, -.45, 'f'))), lag=.75,
        stream=[(0, (0, SPEED, 0), 'f'), (.20, (0, 1.5, 0), 'f'), (.40, (0, -.1, 0), 'f'), (.62, (0, .2, 0), 'f'), (1.05, (0, .64, 0), 'f')], drag=[(0, (1.3,)), (.40, (1.4,)), (1.05, (1.2,))], own=lambda t: 1 - .6 * float(sm(.05, .30, t) * (1 - sm(.60, .95, t))), eddy=.5, sink=.75, quick=[(0, (1.5,)), (.5, (1.3,)), (1.05, (1.2,))],
        cloak=[(0, STREAM, (0, .30, .22), 0), (.24, narrow(T.SLIM, 1.05, .08), (0, .08, .22), 0), (.48, narrow(T.SLIM, 1.25, .10), (0, -.06, .16), 0), (1.05, REST0, (0, .22, .10), 0)])
DEF['brake'] = brake
#@ riptide_go
# base='glide' start='riptide'. Q > swimming on, from 0.37 of the Q: the bell that braked him is full, so it snaps shut and is his first stroke; the lance drops from the arc into his side
def riptide_go():
    TRAIL = np.stack([np.stack([nrm(D(a, 0) * (.20 - .03 * j) + A([0, .55 + .10 * j, -.62 + .08 * j])) for j in range(5)]) for a in TA])
    b = mid('riptide', .37); kick = dict(hip=(.02, -.10, .92), hips=(34, -4, 16), spine=(10, -2, 14), look=(0, -8), crown=(4, 4), handR=pol((-.34, -.30, .30)), axis=(150, 58), gripR=(-.20,), poleR=pol((-.9, .2, .2)), awayR=(-.3, -.3, .2), handL=pol((.46, -.02, -.24)), pointL=pol((.5, .3, -.6)), arm=(1.2,), tall=(1.05,))
    long_ = dict(hip=(0, -.10, .76), hips=(62, 0, 2), spine=(-6, 0, 2), handR=pol((-.52, .06, -.06)), axis=(188, 14), poleR=pol((-.8, .4, .1)), awayR=(-.4, .1, -.3), tall=(1.04,))
    return seq(.55, (.17, kick, 'G'), (.34, long_, 'a'), base='glide', begin=b, since=.37, wing=42, pulse=Pulse(rest=-.55, extra=((-.3, 1.2, 'f'), (0, 1.25, 'f'), (.05, 1.25, 'f'), (.25, -.95, 'f'), (.33, -.95, 'f'), (.55, -.55, 'f'), (.9, -.55, 'f'))), lag=.45, start='riptide', stream=[(0, (0, -3, .3), 'f'), (.12, (0, 1.0, 0), 'f'), (.30, (0, SPEED * 1.2, 0), 'f'), (.55, (0, SPEED, 0), 'f')], swirl=[(0, (52,), 'f'), (.35, (0,), 'f'), (.55, (0,), 'f')], drag=[(0, (2.4,)), (.55, (1.,))], eddy=.6, sink=.6, jet=3., quick=[(0, (2.,)), (.55, (1.4,))], aim=dict(tent=lambda t: (np.full((8, 5), .88 * float(sm(.0, .34, t))), TRAIL)),
        cloak=[(0, T.TRAP, (.1, -.2, .12), 40), (.20, narrow(T.SLIM, 1.2, .1), (0, .1, .2), 16), (.55, STREAM, (0, .30, .22), 0)])
DEF['riptide_go'] = riptide_go
#@ strand
# also='riptide' start='idle'. The recall, fifth version: The Strand with the call (yolowen: "spun the spear for a sec, then a dramatic plunge into the ground, as if he's calling the jellyfish to him"): takes the lance up over his head and whirls it flat twice (0.42 to 1.12), the water and his bell turn along; catches it point down, throws himself up with it (1.38) and drives it in (1.50). From 2.8 on as before (yolowen: the same solemn stance, but ghostly red tentacles of the jelly's kind come down; "as he gets ready to return to base, he reaches for a tentacle that zips him up"). Bowed over his hands (2.8), still but for his breath (to 5.0). One tentacle comes nearer: he lifts his head (5.6) and opens his hand (6.05), it winds round his arm (6.55), he sinks and the lance comes free (7.0), the bell snaps shut and he is one long line (7.2). The game lifts him from 7.1 on (hadalmodel.js)
POST = ((-160, -89.5), (-.04, -.60, -.10)); HANG = dict(handL=pol((.06, -.06, .74)), pointL=pol((0, 0, 1)), palmL=pol((-.6, -.7, 0)), poleL=pol((.8, .3, .2)))
TWO = dict(awayR=(-.5, .2, .1), poleR=pol((-.8, .3, -.5)), onL=(1,), awayL=(.5, .2, .1), poleL=pol((.8, .3, -.5)), arm=(1.45,), armL=(1.45,), fistL=(.22,)); STILL = {**TWO, 'gripR': (-.56,), 'gripL': (-.75,)}
LIFT = {**TWO, 'hip': (0, .10, 1.06), 'hips': (4, 0, 0), 'spine': (6, 0, 0), 'look': (0, -20), 'crown': (10, 6), 'gripR': (-.06,), 'gripL': (-.26,), 'tall': (1.06,)}
DOWN = {**STILL, 'hip': (0, .14, .80), 'hips': (10, 0, 0), 'spine': (20, 0, 0), 'look': (0, -34), 'crown': (-8, 6), 'tall': (.94,)}
SIDE = {**TWO, 'onL': (0,), 'hip': (.03, .12, 1.04), 'spine': (4, 0, -14), 'look': (-14, -14), 'handR': pol((-.62, -.20, -.10)), 'axis': (-104, -34), 'gripR': (-.10,), 'poleR': pol((-.7, .5, -.2)), 'handL': pol((.24, -.34, -.34))}      # the lance comes round outside him, never through the bell
BOW = {**STILL, 'hip': (0, .06, .88), 'hips': (8, 0, 0), 'spine': (30, 0, 0), 'look': (0, -52), 'crown': (-26, 0), 'clavR': (20, -2), 'clavL': (20, -2), 'tall': (.98,)}
ZIP = {**HANG, 'hip': (0, .0, 1.30), 'hips': (-3, 0, 12), 'spine': (-6, 0, 10), 'look': (4, 42), 'crown': (-34, 0), 'clavL': (-8, 32), 'clavR': (4, -6), 'fistL': (.85,), 'armL': (1.5,), 'tall': (1.18,), 'sharp': (1.08,), 'handR': pol((-.50, .06, -.44)), 'axis': (-128, -66), 'gripR': (-.1,), 'poleR': pol((-.8, .4, -.2)), 'arm': (1.2,)}
QUIET = lambda t, a=.8, b=2.2: float(sm(a, b, t))
LOW = np.stack([np.stack([nrm(D(a + 5 * j * (1 if i % 2 else -1), 0) * (.34 - .02 * j) + A([0, 0, -1. + .17 * j])) for j in range(5)]) for i, a in enumerate(TA)]); FALL_C = np.stack([np.stack([nrm(D(180 - m * 30, 0) * .34 + A([0, 0, -1.])) for j in range(4)]) for m in MM]); DOWN_T = np.stack([np.stack([nrm(D(a + 14 * j, 0) * (.10 + .02 * j) + A([0, 0, -1.])) for j in range(5)]) for a in TA])
HEM = np.stack([np.stack([nrm(D(a, 0) * o + A([0, 0, -1.])) for o in A([.42, .30, .20]) * (1 - .65 * max(0, np.cos(np.radians(a))))]) for a in RA])
TAKE = dict(hip=(-.04, .10, .82), hips=(14, 0, -14), spine=(14, 0, -30), look=(8, -22), clavR=(-12, -4), clavL=(12, 0), crown=(-10, 4), handR=pol((-.56, .12, -.10)), axis=(-140, -4), gripR=(.02,), poleR=pol((-.7, .5, -.2)), handL=pol((.34, -.50, -.06)), pointL=pol((.3, -.9, .1)), palmL=pol((-.2, .1, -.95)), poleL=pol((.8, .3, -.3)), fistL=(.05,), tall=(.94,), arm=(1.2,))
OVER = dict(hip=(0, .02, 1.08), hips=(0, 0, 12), spine=(-6, 0, 16), look=(0, -16), clavR=(6, 30), clavL=(4, 0), crown=(12, 10), handR=pol((.02, -.10, .80)), axis=(-104, 5), gripR=(.10,), poleR=pol((-.9, .2, .1)), awayR=(-.1, .1, -.7), handL=pol((.46, -.36, -.14)), pointL=pol((.5, -.8, 0)), palmL=pol((-.2, -.1, -.95)), poleL=pol((.8, .3, -.3)), fistL=(.05,), tall=(1.05,), arm=(1.5,))
TOSS = {**LIFT, 'hip': (-.03, .04, 1.36), 'hips': (-4, 0, 0), 'spine': (9, 0, -4), 'look': (0, -28), 'crown': (14, 10), 'gripR': (.34,), 'gripL': (.12,), 'tall': (1.14,), 'sharp': (1.1,), 'arm': (1.75,), 'armL': (1.75,)}
DRIVE = {**DOWN, 'gripR': (.08,), 'gripL': (-.14,), 'hip': (0, .08, .74), 'hips': (18, 0, 0), 'spine': (34, 0, 0), 'look': (0, -50), 'crown': (-22, 8), 'tall': (.88,)}
CALL = ((.50, OVER, 'f'), (1.10, {**OVER, 'hip': (0, .0, 1.16), 'hips': (-2, 0, -8), 'spine': (-6, 0, -12), 'handR': pol((.04, -.14, .84))}, 'f'), (1.38, TOSS, 'f'), (1.50, DRIVE, 'h'), (1.66, {**DRIVE, 'hip': (0, .09, .76)}, 'f'))
WHIRL = [(0, (0.,), 'f'), (.40, (0.,), 'f'), (1.14, (720.,), 'f'), (2., (720.,), 'f')]; STIR = [(0, (0.,), 'f'), (.45, (0.,), 'f'), (1.12, (62.,), 'f'), (1.45, (24.,), 'f'), (2.1, (0.,), 'f')]
def lone(t): return float(sm(6.95, 7.12, t))      # one long line
def strand():
    breath = {**BOW, 'hip': (0, .055, .905), 'spine': (26, 0, 0), 'look': (0, -48), 'tall': (1.015,)}
    free = {**STILL, 'onL': (0,), 'clavR': (24, 0), 'gripR': (-.66,), 'hip': (0, -.02, .95), 'hips': (4, 0, 3), 'spine': (8, 0, 9), 'crown': (6, 8), 'clavL': (-4, 10), 'tall': (1.03,)}
    lifts = {**free, 'look': (10, 26), 'handL': pol((.40, -.40, -.10)), 'pointL': pol((.3, -.8, .1)), 'palmL': pol((-.3, .1, .95)), 'poleL': pol((.8, .1, -.6)), 'fistL': (.08,)}
    opens = {**free, 'spine': (2, 0, 13), 'look': (14, 40), 'clavL': (-6, 16), 'handL': pol((.36, -.38, .34)), 'pointL': pol((.2, -.6, .8)), 'palmL': pol((-.35, .35, .85)), 'poleL': pol((.8, .1, -.6)), 'fistL': (.03,), 'tall': (1.05,)}
    takes = {**free, **HANG, 'handL': pol((.22, -.24, .58)), 'spine': (0, 0, 14), 'look': (12, 46), 'clavL': (-8, 24), 'fistL': (.8,), 'armL': (1.3,), 'tall': (1.06,)}
    sinks = {**HANG, 'hip': (0, .05, .62), 'hips': (4, 0, 12), 'spine': (0, 0, 15), 'look': (10, 44), 'crown': (12, 8), 'clavL': (-8, 30), 'clavR': (8, -4), 'fistL': (.85,), 'armL': (1.6,), 'tall': (.93,), 'handR': pol((-.78, -.16, .02)), 'axis': (-112, -16), 'gripR': (-.2,), 'poleR': pol((-.7, .6, -.2)), 'arm': (1.45,)}
    frees = {**takes, 'hip': (0, .10, .84), 'handR': pol((-.66, -.36, .06)), 'axis': (-120, -50), 'gripR': (-.30,), 'poleR': pol((-.7, .6, -.2)), 'arm': (1.45,)}      # the lance comes out sideways, before the bell opens
    st = ch((0, (0., 1.), 'f'), (1.12, (0., 1.), 'f'), (1.37, (1., 1.02), 'f'), (1.50, (1., 0.), 'h'), (6.55, (1., 0.), 'f'), (6.68, (1., .22), 'f'), (6.82, (0., .5), 'f'), (8., (0., .5), 'f')); q_ = lambda t: QUIET(t, 1.6, 2.8) * (1 - float(sm(6.6, 6.9, t)))
    return seq(8., (.24, TAKE, 'f'), *CALL, (1.95, {**DOWN, 'clavR': (14, -2), 'clavL': (14, -2), 'hip': (0, .07, .87), 'spine': (17, 0, 0), 'tall': (1.,)}, 'f'), (2.80, BOW, 'f'), (3.50, breath, 'f'), (4.22, BOW, 'f'), (4.95, breath, 'f'), (5.55, lifts, 'f'), (6.05, opens, 'f'), (6.25, {**opens, 'look': (14, 42)}, 'f'), (6.55, takes, 'f'), (6.80, frees, 'f'), (7.00, sinks, 'f'), (7.18, ZIP, 'h'), (7.45, {**ZIP, 'tall': (1.10,)}, 'f'), end={**ZIP, 'tall': (1.06,)}, begin=home('idle'), start='idle', whirl=WHIRL, swirl=STIR, spare=.10, sea=lambda t: A([4., 4., 4.]) * float(sm(7.08, 7.22, t)),
        staff=lambda t: (float(st(t)[0]), POST[0], A(POST[1]) + (A([-.22, -.36, 1.]) if t < 3 else A([-.62, -.54, 1.])) * float(st(t)[1])), inside=True, own=lambda t: 1 - .7 * max(q_(t), lone(t)), cape=None, wing=30, even=3, short=0, splay=.4, cushion=.6, off=dict(hip=-.01, handL=.0),
        pulse=Pulse(rest=-.45, extra=((-.2, -.45, 'f'), (0, -.45, 'f'), (.24, -.80, 'f'), (.85, .72, 'f'), (1.06, .80, 'f'), (1.28, -.80, 'f'), (1.52, -.75, 'f'), (1.76, .0, 'f'), (2.05, -.45, 'f'), (2.8, -.55, 'f'), (3.50, -.40, 'f'), (4.22, -.55, 'f'), (4.95, -.40, 'f'), (6.05, -.25, 'f'), (6.55, -.40, 'f'), (6.80, -.55, 'f'), (7.00, 1.05, 'f'), (7.17, -1., 'h'), (8., -.9, 'f'), (8.3, -.9, 'f'))), lag=.6, stream=[(0, (0, .64, 0), 'f'), (.5, (0, .2, 0), 'f'), (1.14, (0, .1, 0), 'f'), (1.32, (0, 0, -2.5), 'f'), (1.46, (0, .2, .8), 'f'), (1.66, (0, .1, .3), 'f'), (2.6, (0, .04, 0), 'f'), (6.9, (0, .04, 0), 'f'), (7.08, (0, 0, -1), 'f'), (7.25, (0, 0, -8), 'f'), (8, (0, 0, -8), 'f')], sink=.6, eddy=.22, quick=[(0, (1.4,)), (1.2, (1.8,)), (1.5, (1.7,)), (2.3, (.9,)), (6.6, (.9,)), (7.0, (1.8,)), (8, (1.8,))],
        drape=lambda t: (np.full(3, .45 * q_(t)), HEM), aim=dict(tent=lambda t: (np.full((8, 5), .72 * q_(t) + .85 * lone(t)), LOW * (1 - lone(t)) + DOWN_T * lone(t)), cloak=lambda t: (np.full((7, 4), .55 * q_(t) + .75 * lone(t)), FALL_C)), flutter=.012, cloak=[(0, REST0, (0, .22, .10), 0), (.24, narrow(T.SLIM, 1.0, .05), (.05, .12, .1), 0), (.90, narrow(T.SLIM, 1.5, .16), (.10, .10, .22), 14), (1.14, narrow(T.SLIM, 1.5, .16), (.10, .06, .22), 18), (1.38, narrow(T.SLIM, 1.0, .05), (0, .08, -.10), 0), (1.54, narrow(T.SLIM, 1.25, .1), (0, .14, .34), 0), (2.8, narrow(T.SLIM, 1.15), (0, .06, 0), 0), (6.6, narrow(T.SLIM, 1.15), (0, .06, 0), 0), (7.0, narrow(T.SLIM, 1.4, .12), (0, .10, .10), 0), (7.2, narrow(T.SLIM, .8), (0, .03, -.25), 0), (8., narrow(T.SLIM, .8), (0, .03, -.2), 0)], soft=((['hand_L', 'forearm_twist_L'], 30),))
DEF['strand'] = strand
#@ strand_in
# start='glide' also='strand'. swimming > recall: he rises out of the swim as in the brake, and the same movement takes the lance up over his head; the call as in `strand`; ends as `strand` stands at 1.90
def strand_in():
    rise = dict(hip=(.0, -.30, .92), hips=(16, 0, -6), spine=(8, 0, -16), look=(0, -14), clavR=(-4, 6), clavL=(-2, 4), crown=(4, 10), handR=pol((-.66, -.02, .10)), axis=(-140, 0), gripR=(.0,), poleR=pol((-.8, .4, 0)), arm=(1.25,), handL=pol((.44, -.26, -.14)), pointL=pol((.5, -.6, -.2)), palmL=pol((-.4, -.1, -.85)), poleL=pol((.8, .3, -.3)), fistL=(.05,), tall=(1.0,))
    st = ch((0, (0., 1.), 'f'), (1.12, (0., 1.), 'f'), (1.37, (1., 1.02), 'f'), (1.50, (1., 0.), 'h'), (1.90, (1., 0.), 'f')); e = mid('strand', 1.90); q_ = lambda t: QUIET(t, 1.6, 2.8)
    return seq(1.90, (.24, rise, 'a'), *CALL, end=e, begin=home('glide'), start='glide', whirl=WHIRL, swirl=STIR, spare=.10, staff=lambda t: (float(st(t)[0]), POST[0], A(POST[1]) + (A([-.22, -.36, 1.]) if t < 3 else A([-.62, -.54, 1.])) * float(st(t)[1])), inside=True, own=lambda t: 1 - .6 * float(sm(.05, .30, t)), cape=None, wing=34, even=2, short=0, splay=.4, cushion=.6,
        pulse=Pulse(rest=-.45, extra=((-.2, -.55, 'f'), (0, -.55, 'f'), (.10, -.5, 'f'), (.62, .72, 'f'), (1.06, .80, 'f'), (1.28, -.80, 'f'), (1.52, -.75, 'f'), (1.76, .0, 'f'), (2.05, -.45, 'f'), (2.4, -.5, 'f'))), lag=.6, stream=[(0, (0, SPEED, 0), 'f'), (.20, (0, 1.5, 0), 'f'), (.40, (0, -1.2, 0), 'f'), (.70, (0, 0, 0), 'f'), (1.14, (0, .1, 0), 'f'), (1.32, (0, 0, -2.5), 'f'), (1.46, (0, .2, .8), 'f'), (1.66, (0, .1, .3), 'f'), (1.90, (0, .08, .4), 'f')], drag=[(0, (1.4,)), (1.90, (1.1,))], sink=.7, eddy=.3, quick=[(0, (1.5,)), (1.2, (1.8,)), (1.5, (1.7,)), (1.9, (1.2,))],
        drape=lambda t: (np.full(3, .45 * q_(t)), HEM), aim=dict(tent=lambda t: (np.full((8, 5), .72 * q_(t)), LOW), cloak=lambda t: (np.full((7, 4), .55 * q_(t)), FALL_C)), flutter=.02, soft=((['hand_L', 'forearm_twist_L'], 30),),
        cloak=[(0, STREAM, (0, .30, .22), 0), (.24, narrow(T.SLIM, 1.05, .08), (0, .08, .22), 0), (.90, narrow(T.SLIM, 1.5, .16), (.10, .10, .22), 14), (1.14, narrow(T.SLIM, 1.5, .16), (.10, .06, .22), 18), (1.38, narrow(T.SLIM, 1.0, .05), (0, .08, -.10), 0), (1.54, narrow(T.SLIM, 1.25, .1), (0, .14, .34), 0), (1.90, narrow(T.SLIM, 1.2, .06), (0, .11, .12), 0)])
DEF['strand_in'] = strand_in
#@ pull_go
# base='glide' start='strand'. broken off while he bows > swimming: both hands tear the lance out, and that pull is his first stroke
def pulling(go):
    b = mid('strand', 4.1); rip = dict(hip=(0, .06, .84), hips=(16, 0, -6), spine=(16, 0, -16), look=(0, -8), crown=(4, 8), handR=pol((-.74, -.34, .10)), axis=(-112, -26), gripR=(-.30,), poleR=pol((-.8, .4, 0)), awayR=(-.5, .1, .2), arm=(1.35,), handL=pol((.40, -.36, -.16)), pointL=pol((.4, -.8, -.2)), palmL=pol((-.2, -.5, -.8)), poleL=pol((.8, .4, -.3)), fistL=(.08,), tall=(1.06,))
    st = ch((0, (1., 0.), 'f'), (.08, (1., .30), 'f'), (.18, (0., .5), 'f'), (.7, (0., .5), 'f')); q_ = lambda t: 1 - float(sm(0, .22, t)); off_ = lambda t: (float(st(t)[0]), POST[0], A(POST[1]) + A([-.55, -.20, 1.]) * float(st(t)[1]))
    more = dict(begin=b, since=4.1, staff=off_, spare=.10, inside=True, splay=.4, cape=None, wing=42, short=0, own=lambda t: 1 - .7 * q_(t), drape=lambda t: (np.full(3, .45 * q_(t)), HEM), aim=dict(tent=lambda t: (np.full((8, 5), .72 * q_(t)), LOW), cloak=lambda t: (np.full((7, 4), .55 * q_(t)), FALL_C)), soft=((['hand_L', 'forearm_twist_L'], 34),))
    if go: return seq(.55, (.20, rip, 'f'), (.36, dict(hip=(0, -.10, .74), hips=(56, 0, -4), spine=(-4, 0, -6), handR=pol((-.62, .04, -.04)), axis=(-134, -14), arm=(1.2,), tall=(1.05,)), 'f'), base='glide', start='strand', pulse=Pulse(rest=-.55, extra=((-.2, -.55, 'f'), (0, -.55, 'f'), (.09, -.60, 'f'), (.22, .75, 'f'), (.34, -.95, 'f'), (.40, -.95, 'f'), (.55, -.55, 'f'), (.9, -.55, 'f'))), lag=.45, stream=[(0, (0, .1, 0), 'f'), (.12, (0, 1.5, 0), 'f'), (.30, (0, SPEED * 1.2, 0), 'f'), (.55, (0, SPEED, 0), 'f')], drag=[(0, (1.4,)), (.55, (1.,))], eddy=.6, sink=.6, jet=3., quick=[(0, (1.4,)), (.55, (1.4,))], cloak=[(0, narrow(T.SLIM, 1.15), (0, .06, 0), 0), (.20, narrow(T.SLIM, 1.25, .1), (0, .1, .12), 0), (.55, STREAM, (0, .30, .22), 0)], **more)
    return seq(.80, (.24, rip, 'f'), (.50, dict(hip=(0, .04, 1.03), hips=(10, 0, -10), spine=(12, 0, -15), handR=pol((-.50, .0, -.24)), axis=(-138, -20), arm=(1.1,), handL=pol((.34, -.26, -.36))), 'f'), start='strand', pulse=Pulse(rest=-.45, extra=((-.2, -.55, 'f'), (0, -.55, 'f'), (.28, .55, 'f'), (.50, -.60, 'f'), (.80, -.45, 'f'), (1.1, -.45, 'f'))), lag=.5, stream=[(0, (0, .1, 0), 'f'), (.80, (0, .64, 0), 'f')], eddy=.4, sink=.75, quick=[(0, (1.3,)), (.80, (1.2,))], cloak=[(0, narrow(T.SLIM, 1.15), (0, .06, 0), 0), (.28, narrow(T.SLIM, 1.25, .1), (0, .1, .12), 0), (.80, REST0, (0, .22, .10), 0)], **more)
DEF['pull_go'] = lambda: pulling(True)
#@ pull
# also='pull_go' start='strand'. the same, and he stays standing
DEF['pull'] = lambda: pulling(False)
#@ drop
# start='strand' also='spawn'. broken off while he holds on: the hand opens, he drops into his own bell (0.24), it gives, and he hovers. The game brings him down from however high he was
def chute(z, tall=1.): return dict(hip=(0, .05, z), hips=(7, 0, -6), spine=(12, 0, -8), look=(0, -20), crown=(20, 14), clavR=(4, 8), clavL=(-6, 18), handR=pol((-.58, -.14, .02)), axis=(-128, -18), gripR=(-.15,), poleR=pol((-.7, .5, -.3)), arm=(1.2,), handL=pol((.50, -.18, .30)), pointL=pol((.5, -.2, .8)), palmL=pol((.1, -.9, -.2)), poleL=pol((.8, .4, -.1)), fistL=(.03,), tall=(tall,))
def dropping(T0, w, since, fall):
    """T0: until then he still hangs; w: when the bell has caught him; fall: the water that comes up past him while he drops."""
    b = mid('strand', since); L_ = w + .75; k_ = lambda t: 1 - float(sm(T0, T0 + .16, t))
    hang = {**ZIP, 'tall': (1.08,)}; first = [(T0, hang, 'f')] if T0 > .05 else []
    return seq(L_, *first, (w, chute(1.22, 1.04), 'a'), (w + .17, {**chute(.80, .92), 'spine': (20, 0, -8)}, 'f'), (w + .42, dict(hip=(0, .04, 1.05), hips=(8, 0, -7), spine=(12, 0, -10), handR=pol((-.42, .02, -.30)), axis=(-146, -12), handL=pol((.40, -.24, -.24)), tall=(1.02,)), 'f'), begin=b, start='strand', since=since, inside=True, wing=42, sea=lambda t: A([4., 4., 4.]) * float(1 - sm(w - .10, w + .10, t)), short=0, gap=1.4, own=lambda t: 1 - .7 * k_(t),
        pulse=Pulse(rest=-.45, extra=((-.2, -.9, 'f'), (0, -.9, 'f'), *([(T0, -.95, 'f')] if T0 > .05 else []), (w, 1.35, 'f'), (w + .16, 1.25, 'f'), (w + .52, -.55, 'f'), (L_, -.45, 'f'), (L_ + .3, -.45, 'f'))), lag=.4, stream=[(0, (0, 0, -6), 'f'), (w * .45, (0, 0, fall * .5), 'f'), (w - .02, (0, 0, fall), 'f'), (w + .28, (0, .1, 0), 'f'), (L_, (0, .64, 0), 'f')], drag=[(0, (2.,)), (w, (1.8,)), (L_, (1.2,))], sink=.9, eddy=.35, cushion=.7, quick=[(0, (1.8,)), (w, (2.2,)), (w + .3, (1.4,)), (L_, (1.2,))], cape=None,
        aim=dict(tent=lambda t: (np.full((8, 5), .80 * k_(t) + .45 * float(sm(T0, w, t) * (1 - sm(w + .2, w + .5, t)))), DOWN_T), cloak=lambda t: (np.full((7, 4), .70 * k_(t)), FALL_C)), cloak=[(0, narrow(T.SLIM, .8), (0, .03, -.2), 0), (max(T0, .02), narrow(T.SLIM, .9), (0, .05, .0), 0), (w, narrow(T.SLIM, 1.7, .5), (0, .10, .35), 0), (w + .3, narrow(T.SLIM, 1.35, .15), (0, .12, .15), 0), (L_, REST0, (0, .22, .10), 0)], soft=((['hand_L', 'forearm_twist_L'], 34),))
DEF['drop'] = lambda: dropping(0., .24, 7.3, 5.)
#@ land
# start='strand' also='drop'. home: down on the tentacle (the game lowers him, 0.30), lets go, and the open bell catches him (0.46)
DEF['land'] = lambda: dropping(.28, .46, 7.5, 7.)
#@ end
# ================================================================ looking and measuring
def groups(o):
    N = [g.name for g in o.vertex_groups]; k = {}
    for v in o.data.vertices: n = max(v.groups, key=lambda g: g.weight).group; k.setdefault(N[n].split('_')[0], []).append(v.index)
    return {a: A(b, int) for a, b in k.items()}
def check(p, names):
    G = groups(p.o); nm = p.names; par = [nm.index(p.par[x]) if p.par[x] else 0 for x in nm]; pr = [('cloak', 'body'), ('cloak', 'skirt'), ('rock', 'body'), ('rock', 'skirt'), ('rock', 'tent'), ('skirt', 'tent'), ('tent', 'body')]
    for n in names:
        R = clipdata(p, n); c = CL[n]; P, W, lo, wd, cr, off = [], [], [], [], {}, {'R': [], 'L': []}; p.sc = {}
        for i in np.arange(0, (len(R) - 1) * 2 + 1) / 2:
            load(p, R, i / FPS); M_ = p.M['trident']; [off[s].append(float((V3(p.F('hand_' + s) @ V3(H.GRIP * A([1 if s == 'R' else -1, 1, 1]))) - M_.to_translation()).cross((M_.to_3x3() @ Vector((0, 1, 0))).normalized()).length)) for s in 'RL']
            if i % 1 == 0: P.append([p.tail(x) for x in nm]); W.append([tuple(p.M[x].to_quaternion()) for x in nm])
            if i % 3 == 0:
                X = p.mesh(); lo.append([X[G[g], 2].min() for g in ('tent', 'skirt', 'cloak', 'rock')] if 'rock' in G else [X[G[g], 2].min() for g in ('tent', 'skirt', 'cloak', 'trident')]); F = np.array(p.F('hips').inverted()); Y = X[G['skirt']] @ F[:3, :3].T + F[:3, 3]; wd.append((i / FPS, np.percentile(np.hypot(Y[:, 0], Y[:, 1] - .01), 97), -(Y[:, 2].min() - .9), c['pulse'](i / FPS)))
                T3 = {g: p.tree(g, P=X) for g in T.groups(p.o)}; [cr.setdefault(f'{x}/{y}', []).append(len(T3[x].overlap(T3[y]))) for x, y in pr]
        P, W = A(P), A(W); d = np.linalg.norm(np.diff(P, axis=0), axis=2); L = M.turned(np.stack([M.rel(W[:, i], W[:, par[i]]) for i in range(len(nm))], 1)); top = np.argsort(-L.max(0))[:7]; k = np.unravel_index(d.argmax(), d.shape); lo = A(lo)
        print(f'== {n}: {len(R)} frames, {c["length"]} s'); print('  lowest tentacles, bell, cloak, trident', lo.min(0).round(2), 'tentacles over time', lo[:, 0].round(2)); print('  bell: time, half width, length, e'); print('   ', ' | '.join(f'{a:.2f} {b:.2f} {l:.2f} {e:+.1f}' for a, b, l, e in wd[::max(1, len(wd) // 12)]))
        print('  farthest move in a frame', f'{d.max():.3f} m', nm[k[1]], f'at {k[0] / FPS:.3f}'); print('  most turn against its parent in a frame', ', '.join(f'{nm[i]} {L[:, i].max():.0f} at {L[:, i].argmax() / FPS:.2f}' for i in top)); dd = np.linalg.norm(np.diff(P, 2, axis=0), axis=2); sp = np.array([dd[i] / (np.median(dd[max(0, i - 4):i + 5], axis=0) + .012) for i in range(len(dd))]); q = np.argsort(-sp, axis=None)[:4]; print('  sharpest kinks', ', '.join(f'{nm[j]} x{sp[i, j]:.1f} ({dd[i, j]:.3f} m) at {(i + 1) / FPS:.3f}' for i, j in zip(*np.unravel_index(q, sp.shape))))
        h = A(off['R']); print('  right hand to shaft', f'{h[::2].min():.3f}..{h[::2].max():.3f} at {h[::2].argmax() / FPS:.3f}, between frames {h.max():.3f}; arm stretched to {max(r[2].get("upperarm_R", (1, 1, 1))[1] for r in R):.2f}', 'crossings most (mean)', {k: f'{max(v)} ({np.mean(v):.0f})' for k, v in cr.items() if max(v)}); print('  prongs reach', round(max(-(A(W[i][nm.index("trident")]) * 0).sum() - P[i, nm.index('trident_tip'), 1] for i in range(len(P))) * 80), 'units; first and last apart', f'{np.abs(P[0] - P[-1]).max():.4f} m; end against idle', f'{np.abs(P[-1] - track0(p)).max():.4f}; against stance {np.abs(P[-1] - track0(p, "stance")).max():.4f}')
def track0(p, n='idle'): load(p, clipdata(p, n), 0); return A([p.tail(x) for x in p.names])
def dense(p, n):
    """The clip with the frames between, so that the hand stays on the shaft in the fastest moves too: 120 keys to the second."""
    R = clipdata(p, n); out = []
    for i in range(2 * (len(R) - 1) + 1):
        load(p, R, i / 2 / FPS); q = {b: p.q[b].copy() for b in p.names if b in p.q}
        if out: [v.negate() for b, v in q.items() if v.dot(out[-1][0][b]) < 0]
        out.append((q, dict(p.loc), dict(p.sc)))
    return out
def soothe(rig, bone, k, done=()):
    """One tip that swings too far, in every clip alike: each key drawn towards the one mean attitude of all clips, so joins and loops stay as they were and all its movement is k as large."""
    C = {a.name: sorted([c for l in a.layers for s in l.strips for bag in s.channelbags for c in bag.fcurves if c.data_path == f'pose.bones["{bone}"].rotation_quaternion'], key=lambda c: c.array_index) for a in bpy.data.actions}; K = {}
    for n, cs in C.items(): q = np.stack([np.array([x.co[1] for x in c.keyframe_points]) for c in cs], 1); K[n] = q / np.linalg.norm(q, axis=1, keepdims=True)
    M_ = sum((q.T @ q) / len(q) for n, q in K.items() if not done or n in done); ref = np.linalg.eigh(M_)[1][:, -1]; worst = 0
    for n, q in K.items():
        if n in done: continue
        d = q @ ref; q = q * np.where(d < 0, -1, 1)[:, None]; th = np.arccos(np.clip(np.abs(d), 0, 1)); worst = max(worst, np.degrees(2 * th.max())); si = np.maximum(np.sin(th), 1e-6); w = np.where(th < 1e-4, k, np.sin(k * th) / si); v = np.where(th < 1e-4, 1 - k, np.sin((1 - k) * th) / si)
        q = ref * v[:, None] + q * w[:, None]; st = np.degrees(2 * np.arccos(np.clip(np.abs((q[2:] * q[:-2]).sum(1)), 0, 1))).max(); print(f'  {bone} {n}: at most {st:.1f} degrees in 1/60 s')
        for i, c in enumerate(C[n]): f = np.empty(2 * len(q), np.float32); c.keyframe_points.foreach_get('co', f); f[1::2] = q[:, i]; c.keyframe_points.foreach_set('co', f); c.update()
    print(bone, 'farthest from the mean', round(worst), 'degrees')
def save(p, out, names, keep=None):
    rig = p.rig; assert 'jelly' in os.path.basename(out), 'only jelly files'
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    ad = rig.animation_data_create(); bpy.context.scene.render.fps = FPS * 2; skip = ('root', 'elbow_L', 'elbow_R', 'trident_tip'); sized = sorted({b for n in names for r in clipdata(p, n) for b in r[2]})
    for n in names:
        R = dense(p, n); a = bpy.data.actions.new(n); a.use_fake_user = True; ad.action = a; fr = np.arange(len(R)) + 1.
        def curve(path, i, v, grp): f = a.fcurve_ensure_for_datablock(rig, path, index=i, group_name=grp); f.keyframe_points.add(len(v)); f.keyframe_points.foreach_set('co', np.stack([fr, v], 1).ravel()); f.keyframe_points.foreach_set('interpolation', [1] * len(v)); f.update()
        for b in p.names:
            if b in skip: continue
            q = A([tuple(r[0][b]) for r in R]); [curve(f'pose.bones["{b}"].rotation_quaternion', i, q[:, i], b) for i in range(4)]
        for b in ('hips', 'trident'): v = A([r[1][b] for r in R]); [curve(f'pose.bones["{b}"].location', i, v[:, i], b) for i in range(3)]
        for b in sized: v = A([r[2].get(b, (1, 1, 1)) for r in R]); [curve(f'pose.bones["{b}"].scale', i, v[:, i], b) for i in range(3)]
        ad.action = None
    if keep:      # approved clips come over untouched from the file they were approved in
        with bpy.data.libraries.load(keep) as (src, dst): dst.actions = [n for n in src.actions if n not in names]
        for a in dst.actions: a.use_fake_user = True
    soothe(rig, 'tent_2_e', .42, [a.name for a in bpy.data.actions if a.name not in names] if keep else ())      # what comes from `keep` was soothed when it was made
    for b in rig.pose.bones: b.matrix_basis.identity()
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, int(max(a.frame_range[1] for a in bpy.data.actions)); bpy.ops.wm.save_as_mainfile(filepath=out, copy=True, compress=True); print('saved', out, [a.name for a in bpy.data.actions], len(sized), 'bones with a size')
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; rig, o = bpy.data.objects['HadalRig'], bpy.data.objects['Hadal']; rig.animation_data_clear(); p = Body(rig, o); M.CL['idle']; M.keys(p, ['stand']); FIN.update(M.KEY['stand']['fin'])
    if a[0] == 'look':
        R = clipdata(p, a[2]); bpy.ops.mesh.primitive_plane_add(size=30); m = bpy.data.materials.new('ground'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.42, .36, .27, 1); bpy.context.object.data.materials.append(m)
        def pose(t): load(p, R, t); put(p)
        M.sheet(a[1], [(t, lambda t=t: pose(t)) for t in map(float, a[3].split(','))], [tuple(map(float, v.split(','))) for v in a[4].split(';')], int(a[5]) if len(a) > 5 else 300, lambda t: tuple(map(float, a[6].split(','))) if len(a) > 6 else (0, 0, 0))
    elif a[0] == 'check': check(p, a[1].split(',') if len(a) > 1 else REAL)
    elif a[0] == 'save': save(p, os.path.abspath(a[1]), a[2].split(',') if len(a) > 2 else REAL, os.path.abspath(a[3]) if len(a) > 3 else None)
REAL = ['idle', 'glide', 'stance', 'attack1', 'attack2', 'stab', 'rip']
if __name__ == '__main__' and '--' in sys.argv: main()
