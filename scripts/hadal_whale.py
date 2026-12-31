"""hadal_whale.py - the Silent Giant for the dive stills of Hadal (scripts/hadal_ideas_scene.js, set "dive"). Needs only numpy, a few seconds:
  python scripts/hadal_whale.py review/hadal_ideas/props/whale.npz
Metres, ground z 0, swims toward -Y, the crown of its head under the origin; the lower half is in the ground, the tail comes up again far behind. Colours per corner, alpha = cold light. Prints where the eyes are."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from hadal_coral_looks import A, unit, sm, ramp, over, noise, cells
TAU = 2 * np.pi; rs = np.random.RandomState(5); POS, NRM, COL, IDX = [], [], [], []; base = 0
ip = lambda y, *k: np.interp(y, [a for a, _ in k], [b for _, b in k])
def smooth(y, *k):      # a soft curve through the points
    x = A([a for a, _ in k], float); v = A([b for _, b in k], float); m = np.gradient(v, x); j = np.clip(np.searchsorted(x, y, side='right') - 1, 0, len(x) - 2); h = x[j + 1] - x[j]; f = np.clip((y - x[j]) / h, 0, 1); return (2*f**3-3*f**2+1)*v[j] + (f**3-2*f**2+f)*h*m[j] + (3*f**2-2*f**3)*v[j+1] + (f**3-f**2)*h*m[j+1]
def grid(X, closed):
    n, m = X.shape[:2]; du = np.gradient(X, axis=0); dv = (np.roll(X, -1, 1) - np.roll(X, 1, 1)) if closed else np.gradient(X, axis=1); N = unit(np.cross(du, dv)); i = np.arange(n - 1)[:, None]; j = np.arange(m if closed else m - 1)[None]; a = i * m + j; b = i * m + (j + 1) % m; return N, np.stack([np.stack([a, b, b + m], -1), np.stack([a, b + m, a + m], -1)], 2).reshape(-1, 3)[:, ::-1]
def put(X, N, C, g, I):
    global base; lin = np.where(C <= .04045, C / 12.92, ((C + .055) / 1.055) ** 2.4); n = X.shape[0] * X.shape[1]; POS.append(X.reshape(-1, 3)); NRM.append(N.reshape(-1, 3)); COL.append(np.c_[lin.reshape(-1, 3), g.reshape(-1)]); IDX.append(I + base); base += n
def skin(P, N, up):
    p = P.reshape(-1, 3); n = noise(p, 1.6, 1) * .5 + noise(p, 5, 2) * .3 + noise(p, 17, 3) * .2; k = .20 + .42 * up.ravel() + .55 * (n - .5); return ramp(k, (0, '050a14'), (.3, '10202f'), (.6, '27425a'), (.85, '4c6f86'), (1, '86a5b4')), n
# ---- body
y = np.r_[np.linspace(-4.3, -3.6, 90), np.linspace(-3.6, 9.5, 900)[1:]]; a = np.linspace(0, TAU, 420, endpoint=False)
top = smooth(y, (-4.3, -.10), (-3.9, .42), (-3.2, .74), (-2.4, .95), (-1.2, 1.16), (0, 1.25), (1.5, 1.24), (3, 1.17), (4.5, 1.02), (6, .74), (7.5, .30), (9.5, -.35)); wid = smooth(y, (-4.3, .10), (-3.9, .85), (-3.2, 1.38), (-2.4, 1.76), (-1.2, 2.10), (0, 2.28), (1.5, 2.36), (3, 2.22), (4.5, 1.90), (6, 1.48), (7.5, 1.05), (9.5, .55)); cz = smooth(y, (-4.3, -.25), (-2, -.42), (2, -.62), (6, -.75), (9.5, -.85))
c, s = np.cos(a), np.sin(a); X = np.stack([wid[:, None] * np.sign(c) * np.abs(c) ** .86, np.repeat(y[:, None], len(a), 1), cz[:, None] + np.where(s > 0, (top - cz)[:, None], 1.1) * np.sign(s) * np.abs(s) ** .92], -1); N, I = grid(X, True); Y, Z, XX = X[..., 1], X[..., 2], X[..., 0]; p = X.reshape(-1, 3)
d = .055 * (noise(p, 1.3, 7) - .5) + .016 * (noise(p, 6, 8) - .5) + .005 * (noise(p, 30, 9) - .5); d = d.reshape(Y.shape)
ridge = np.exp(-(XX / .22) ** 2) * sm(-3.9, -3.0, Y) * sm(.6, -.6, Y) * .055; d += ridge      # keel of the upper jaw up to the blowholes
for sx in (-1, 1): bx, by = sx * .13, .05; d += -.09 * np.exp(-((XX - bx - sx * .10 * (Y - by)) / .035) ** 2 - ((Y - by) / .20) ** 2) + .05 * np.exp(-((XX - bx * 1.0) / .20) ** 2 - ((Y - by) / .32) ** 2)
mouth = smooth(y, (-4.3, -.22), (-3.6, .02), (-2.6, .18), (-1.6, .16), (-.9, -.08), (9.5, -9))[:, None]; m_ = np.exp(-((Z - mouth) / .030) ** 2) * (Y < -.7); d -= .075 * m_; lip = np.exp(-((Z - mouth - .09) / .06) ** 2) * (Y < -.8); d += .03 * lip
groove = (Z < mouth - .06) * (Y < 3.2) * sm(-4.2, -3.4, Y); d += .022 * groove * np.cos(np.arctan2(Z - cz[:, None], np.abs(XX)) * 64)
EYE = []; ey, ez = -1.02, .30; ea = None
for sx in (-1, 1):
    k = np.argmin(((Y - ey) ** 2 + (Z - ez) ** 2 + (np.sign(XX) != sx) * 99).ravel()); q = p[k]; r = np.linalg.norm(X - q, axis=-1); d += .085 * np.exp(-(r / .24) ** 2) - .105 * np.exp(-(r / .105) ** 2) + .020 * np.exp(-((r - .19) / .022) ** 2) + .014 * np.exp(-((r - .27) / .02) ** 2); EYE.append((q, N.reshape(-1, 3)[k])); ea = r if ea is None else np.minimum(ea, r)
knobs = [(rs.uniform(-1.25, 1.25), rs.uniform(-3.7, -1.5)) for _ in range(46)] + [(sx * (.55 + .28 * k ** .5), -3.6 + .32 * k) for k in range(8) for sx in (-1, 1)]; kn = np.zeros(Y.shape)
for bx, by in knobs: kn = np.maximum(kn, np.exp(-(((XX - bx) ** 2 + (Y - by) ** 2) / .062 ** 2)) * (Z > .2))
d += .060 * kn; X = X + N * d[..., None]; N, I = grid(X, True); up = np.clip(.5 + .5 * N[..., 2], 0, 1); C, n = skin(X, N, up); C = C.reshape(*Y.shape, 3); n = n.reshape(Y.shape); g = np.zeros(Y.shape); p = X.reshape(-1, 3)
C = over(C, '7f98a6', .45 * kn); C = over(C, '03060c', .85 * m_); C = over(C, '03060c', .5 * groove * (np.cos(np.arctan2(Z - cz[:, None], np.abs(XX)) * 64) < -.2)); C = over(C, '9fb6c0', .35 * groove * (np.cos(np.arctan2(Z - cz[:, None], np.abs(XX)) * 64) > .5))
bar = sm(.55, .75, noise(p, 1.1, 21).reshape(Y.shape)) * sm(-3.4, -2.6, Y); dots = sm(.36, .16, cells(p, 13, 3)).reshape(Y.shape); C = over(C, 'a9bcc0', .62 * bar * dots); C = over(C, '03060c', .8 * np.exp(-(ea / .105) ** 4)); C = over(C, '8fa8b4', .30 * np.exp(-((ea - .19) / .03) ** 2))
for k in range(34):      # old scars: long pale scratches, two giants beside the crown
    x0, y0 = rs.uniform(-1.7, 1.7), rs.uniform(-3, 7); L = rs.uniform(.5, 1.5); an = rs.uniform(-.7, .7); w = rs.uniform(.008, .018)
    if k < 4: x0, y0, L, an, w = -1.15 + .20 * k, 1.1 + .15 * k, 2.6, .42, .030
    ux, uy = np.sin(an), np.cos(an); u = (XX - x0) * ux + (Y - y0) * uy; v = (XX - x0) * uy - (Y - y0) * ux + .10 * (u / L) ** 2 * L; C = over(C, 'b9cdd4', .8 * np.exp(-(v / w) ** 2) * sm(L / 2, L / 3, np.abs(u)) * (Z > -.1) * sm(.30, .5, n))
def lamp(cx, cy, r, k=1.):
    global g, C; q = ((XX - cx) ** 2 + (Y - cy) ** 2) * (1 + 0 * Z) + 9 * (Z < 0); e = np.exp(-(q / r ** 2)); g = np.maximum(g, k * e); C = over(C, 'bff2ff', .8 * e)
for row, (o, sp, r) in enumerate(((.86, .40, .050), (.68, .46, .036), (.40, .52, .026))):      # rows of small cold lights follow the body
    for q in np.arange(-.6 + .2 * row, 7.2, sp): w = np.interp(q, y, wid); [lamp(sx * w * o, q, r * (1.1 - .07 * max(q, 0)), .95 - .2 * row) for sx in (-1, 1)]
put(X, N, C, g, I)
# ---- fins: wide blades lying on the ground's surface, and the tail that comes up again
def blade(path, chord, thick, n=220, m=90, seed=0):
    P = A(path, float); t = np.linspace(0, 1, n); x = np.linspace(0, 1, len(P)); Q = np.stack([smooth(t, *zip(x, P[:, i])) for i in range(3)], 1); T = unit(np.gradient(Q, axis=0)); w = smooth(t, *zip(np.linspace(0, 1, len(chord)), chord)); th = np.interp(t, np.linspace(0, 1, len(thick)), thick); side = unit(np.cross(T, [0, 0, 1])); upv = np.cross(side, T); b = np.linspace(0, TAU, m, endpoint=False)
    edge = 1 + .07 * np.sin(t * 46 + seed) * sm(.1, .3, t); X = Q[:, None] + (np.cos(b)[None] * (w * edge)[:, None] * .5)[..., None] * side[:, None] + (np.sin(b)[None] * th[:, None] * .5)[..., None] * upv[:, None]; N, I = grid(X, True)
    if (N[n // 2] * (X[n // 2] - Q[n // 2])).sum() < 0: N = -N; I = I[:, ::-1]
    C, nn = skin(X, N, np.clip(.5 + .5 * N[..., 2], 0, 1)); C = C.reshape(n, m, 3); C = over(C, '8aa4b0', .35 * np.abs(np.cos(b))[None] ** 12 * np.ones((n, 1))); g = np.zeros((n, m))
    for q in np.linspace(.12, .9, 11): e = np.exp(-(((t[:, None] - q) / .012) ** 2 + ((np.cos(b)[None] * .5 + .18) / .07) ** 2)) * (np.sin(b)[None] > 0); g = np.maximum(g, .8 * e); C = over(C, 'bff2ff', .8 * e)
    put(X, N, C, g, I)
for sx in (-1, 1):
    blade([(sx * 1.7, .9, -.05), (sx * 3.1, 1.7, .34), (sx * 4.4, 3.1, .36), (sx * 5.3, 4.9, .10)], [1.15, 1.35, 1.0, .10], [.42, .26, .16, .03], seed=sx)
    blade([(sx * .05, 11.4, .95), (sx * .95, 11.2, 1.35), (sx * 1.9, 11.8, 1.45), (sx * 2.7, 13.0, 1.20)], [.95, 1.25, .85, .05], [.30, .22, .13, .02], seed=2 + sx)
blade([(0, 9.6, -.9), (0, 10.3, -.05), (0, 10.9, .60), (0, 11.5, 1.0)], [.95, .72, .55, .60], [.80, .62, .46, .26], seed=9)
np.savez(sys.argv[1], pos=np.concatenate(POS), nrm=np.concatenate(NRM), col=np.concatenate(COL), idx=np.concatenate(IDX)); P = np.concatenate(POS); print('WHALE', len(P), 'corners', len(np.concatenate(IDX)), 'triangles, box', P.min(0).round(2), P.max(0).round(2)); [print('eye', q.round(3).tolist(), 'normal', n_.round(2).tolist()) for q, n_ in EYE]
