"""hadal_paint.py - paints Hadal's two 2048 textures. Every piece owns a rectangle; colour comes from its place, its normal and the light that reaches it.
Colours are written as they should look on screen (sRGB). Light is painted from above, as the game camera sees him."""
import numpy as np
import hadal_sdf as S, hadal_parts as H
from hadal_parts import sm, mix, TAU
from hadal_sdf import A, unit
SIZE = 2048; PAD = 5
# name: (atlas, x, y, w, h, turned)  turned = the piece's v runs along x
RECT = {'skirtA': ('body', 0, 0, 2048, 440, 0), 'cloak_out': ('body', 0, 440, 920, 520, 0), 'torso': ('body', 920, 440, 760, 520, 0), 'arm': ('body', 1680, 440, 368, 520, 0), 'head': ('body', 0, 960, 720, 480, 0), 'tent0': ('body', 720, 960, 1328, 160, 1), 'tent1': ('body', 720, 1120, 1328, 160, 1), 'haircap': ('body', 720, 1280, 500, 160, 0), 'collar': ('body', 1220, 1280, 828, 160, 0),
        'skirtB': ('body', 0, 1440, 1248, 320, 0), 'skirtC': ('body', 1248, 1440, 800, 320, 0), 'fin': ('body', 0, 1760, 420, 288, 0), 'rock': ('body', 420, 1760, 560, 288, 0), 'hair': ('body', 980, 1760, 320, 288, 0), 'finger': ('body', 1300, 1760, 260, 288, 0), 'frill': ('body', 1560, 1760, 160, 288, 0), 'fingerweb': ('body', 1720, 1760, 60, 288, 0), 'spine': ('body', 1780, 1760, 80, 288, 0), 'shell': ('body', 1860, 1760, 80, 288, 0), 'filament': ('body', 1940, 1760, 108, 288, 0),
        'cloak_in': ('glow', 0, 0, 2048, 1300, 0), 'web': ('glow', 0, 1300, 1260, 748, 0), 'eye': ('glow', 1260, 1300, 400, 240, 0), 'bladefin': ('glow', 1260, 1540, 400, 508, 0), 'seam': ('glow', 1660, 1300, 200, 748, 0)}
def uv(skin, u, v):
    """u, v in 0..1 -> texture coordinates."""
    _, x, y, w, h, t = RECT[skin]; a, b = (v, u) if t else (u, v); return (x + PAD + a * (w - 2 * PAD)) / SIZE, (y + PAD + b * (h - 2 * PAD)) / SIZE
def C(h): return A([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def ramp(t, *stops):
    x = [s[0] for s in stops]; c = A([C(s[1]) for s in stops]); return np.stack([np.interp(t, x, c[:, k]) for k in range(3)], -1)
def over(a, b, k): k = np.clip(np.asarray(k, float), 0, 1)[..., None]; return a * (1 - k) + (C(b) if isinstance(b, str) else b) * k
def glow(a, b, k): k = np.clip(k, 0, None)[..., None]; return 1 - (1 - a) * (1 - np.clip(C(b) * k, 0, 1))    # screen
def noise(u, v, fu, fv, seed=0, wrap=True):
    g = np.random.RandomState(seed).rand(fu, fv + 3); x = u * fu; y = v * fv; i, j = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - i, y - j; fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); a, b = i % fu, (i + 1) % fu; j = np.clip(j, 0, fv + 1)
    return (g[a, j] * (1 - fx) + g[b, j] * fx) * (1 - fy) + (g[a, j + 1] * (1 - fx) + g[b, j + 1] * fx) * fy
def fbm(u, v, fu, fv, seed=0, n=4): return sum(noise(u, v, fu << k, fv << k, seed + k) * .5 ** (k + 1) for k in range(n)) / (1 - .5 ** n)
def interp(P, u, v, wrap):
    """Smooth surface through the grid at pixel columns u and rows v."""
    n, m = P.shape[:2]; Q = np.concatenate([P[-2:-1], P, P[1:2]], 0) if wrap else P; a = H.catmull(np.swapaxes(Q, 0, 1).reshape(m, -1), v * (m - 1)).reshape(len(v), Q.shape[0], -1); a = np.swapaxes(a, 0, 1); return H.catmull(a.reshape(Q.shape[0], -1), u * (n - 1) + (1 if wrap else 0)).reshape(len(u), len(v), -1)
KEY = unit([-.38, -.42, .82])
LIGHTS = True      # the tiny cold points of light on tentacles and mantle: False takes them all out
def light(N, ao, sky=.48): return np.clip((sky * (.5 + .5 * N[..., 2]) + (1 - sky) * np.clip(N @ KEY, 0, 1) ** .85) * ao, 0, 1)
def shine(N, d, p): return np.clip(N @ unit(d), 0, 1) ** p

def reach(f, P, N, hs): return np.mean([np.clip(f(P + N * h) / h, 0, 1) for h in hs], 0)
def flesh(f, P, N, ao, seed=1, soft=.45):
    """Pale glass (yolowen's choice A, 2026-12-29): milky lilac-rose flesh, crimson-violet where it is deep or folded, cold violet light on top. Muscles come from the sculpt: dark soft lines in the creases, light on the crowns. The glow at the edges, the lights and the wet shine are added in the game (web/src/view/hadalskin.js)."""
    fine = soft + (1 - soft) * reach(f, P, N, (.008, .018)); mid = reach(f, P, N, (.03, .06)); fold = np.clip(1 - reach(f, P, N, (.006, .014, .026)), 0, 1); k = light(N, 1, .30) * (.52 + .48 * mid) * (.66 + .34 * fine) * (.66 + .34 * ao); n = fbm(P[..., 0] * 1.7 + .5 + P[..., 1], np.clip((P[..., 2] - .8) / 1.15, 0, 1), 5, 11, 200 + seed, 3); pore = noise(P[..., 0] * 1.9 + .5 + P[..., 1], np.clip((P[..., 2] - .8) / 1.15, 0, 1), 70, 150, 300 + seed)
    c = ramp(k * 1.34 + .04 * (pore - .5) + .09 * (n - .5), (0, '2c0a2a'), (.14, '561a46'), (.30, '84406f'), (.48, 'aa6a98'), (.70, 'c998bd'), (.88, 'dcbbd8'), (1, 'ecd9ee')); c = over(c, '7c3c78', .24 * sm(.54, .82, n)); c = over(c, '5c1c50', (.60 if soft < .5 else .15) * sm(.10, .75, fold))
    up = sm(.45, 1., N[..., 2]) * sm(.22, .7, k); c = over(c, 'b9acf0', .36 * up); side = shine(N, [1, .55, -.10], 2.5) + shine(N, [-1, .55, -.10], 2.5); c = over(c, 'a8285e', .15 * side * (.3 + .7 * fine) + .20 * sm(.2, .9, -N[..., 2]))
    return c, k, fine
def gills(c, P):
    """Three smooth slits at the side of the neck: a soft shadow, dark, a little red inside, a pale wet lip."""
    x, y, z = np.abs(P[..., 0]), P[..., 1] - .012, P[..., 2]; an = np.degrees(np.arctan2(x, -y)); near = sm(.096, .084, np.hypot(x, y))
    for k, z0 in enumerate((1.604, 1.6185, 1.633)): t = (an - 44 - 3 * k) / 40; zc = z0 + .010 * (t - .4) + .005 * np.sin(np.pi * np.clip(t, 0, 1)); half = .0029 * np.sqrt(np.clip(4 * t * (1 - t), 0, 1)); d = np.abs(z - zc) - half; on = near * sm(-.04, .10, t) * sm(1.04, .90, t); c = over(c, '2a0a1e', .45 * on * sm(.0085, .0, d)); c = over(c, 'c08aa8', .50 * on * np.exp(-((z - zc + half + .0032) / .0016) ** 2)); c = over(c, '14040e', .92 * on * sm(.0016, -.0016, d)); c = over(c, 'a01c40', .55 * on * sm(-.0014, -.0036, d))
    return c
def points(c, d, r, k=1.):
    """Tiny cold lights: d = distance to the nearest point, r = its size."""
    if not LIGHTS: return c
    c = glow(c, '3a3cff', .75 * k * np.exp(-(d / (r * 2.4)) ** 2)); return over(c, 'cfd6ff', k * sm(r, r * .55, d))
def night(N, k, fine=1.):
    """Violet-black wet skin."""
    c = ramp(k, (0, '140b28'), (.25, '291b50'), (.5, '46367f'), (.75, '6f5fb0'), (1, '9d90dc')); return glow(c, 'c2c6ff', (.25 * shine(N, [-.35, -.35, .87], 90) + .30 * shine(N, [.5, -.3, .81], 120) + .10 * shine(N, [-.35, -.35, .87], 14)) * fine)
def belly(P):
    """Where plum skin turns violet-black: from the place in space, so waist and tentacle roots agree."""
    x, y, z = np.moveaxis(P, -1, 0); n = fbm(np.arctan2(x, -y) / TAU + .5, z, 9, 9, 3); return 1 - sm(1.00, 1.16, z + .10 * (n - .5) - .30 * np.abs(x) * sm(1.3, 1.1, z))
def joint(P, ao):
    """Where chest and arm run into each other the pieces hide each other: there both get the same open light, so no border shows."""
    x, z = np.abs(P[..., 0]), P[..., 2]; k = sm(.06, .13, x) * sm(1.27, 1.34, z); return ao * (1 - k) + .92 * k
def torso(q):
    P, N, u, v = q['P'], q['N'], q['u'], q['v']; f = H.waist; c, k, fine = flesh(f, P, N, joint(P, q['ao'])); x, y, z = np.moveaxis(P, -1, 0); n = fbm(u, v, 9, 9, 3)
    
    d = belly(P); c = over(c, night(N, k * (.95 - .30 * sm(1.12, 1.00, z)), fine), d); c = over(c, night(N, k, fine), .25 * sm(.0, .10, y - .035 + .08 * (n - .5)) * sm(1.02, 1.25, z) * (1 - sm(.09, .17, np.abs(x)) * sm(1.30, 1.38, z)))
    c = over(c, '06030a', .85 * sm(.99, .93, z)); c = gills(c, q['PL'])
    return glow(c, 'e01848', .16 * sm(1.60, 1.68, z) + .0 * sm(.10, 0, np.hypot(x, z - 1.50)) * (y < 0))
def head(q):
    P, N = q['P'], q['N']; f = lambda p: S.body(p, False); c, k, fine = flesh(S.head, P, N, .7 + .3 * q['ao'], 1, .55); c = gills(np.clip(c * 1.04 + .01, 0, 1), q['PL']); x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; front = sm(-.022, -.050, y); zz = z - .16 * (x - .0312)
    e = np.hypot((x - .0312) / .0265, (zz - 1.7322) / .0112); c = over(c, '3c1450', .62 * np.exp(-(np.maximum(e - .9, 0) / .75) ** 2) * front); c = over(c, '0e040c', .90 * (1 - sm(.80, 1.22, e)) * front)                                                                                            # a thin dark line round the eye
    c = over(c, '241630', .94 * sm(.0056, .0026, np.abs(z - (1.7490 + .20 * (x - .009) - 2.6 * np.maximum(x - .036, 0) ** 1.5))) * sm(.007, .013, x) * sm(.056, .044, x) * front)                                                                       # brow
    c = over(c, '2c0e20', .75 * sm(.0019, .0006, np.abs(z - 1.6719 + .04 * x)) * sm(.0255, .021, x) * front); c = over(c, '8e3a6c', .60 * sm(.0085, .004, np.abs(z - 1.6722)) * sm(.024, .015, x) * front)         # firm mouth, lips
    c = over(c, 'f4e0f0', .55 * np.exp(-(x / .0050) ** 2) * sm(1.690, 1.700, z) * sm(1.745, 1.730, z) * front); c = over(c, '6a2c5c', .50 * np.exp(-((x - .0150) / .0050) ** 2) * sm(1.690, 1.698, z) * sm(1.722, 1.710, z) * front); c = over(c, 'e6bcd6', .45 * np.exp(-((z - 1.6655) / .0022) ** 2) * sm(.016, .004, x) * front)      # ridge and sides of the nose, light on the lower lip
    c = glow(c, 'f03060', .06 * np.exp(-((z - (1.7435 + .10 * x)) / .0045) ** 2) * sm(.012, .022, x) * sm(.062, .046, x) * front); c = over(c, 'a83a70', .42 * sm(.040, .064, x) * sm(-.055, -.008, y) * sm(1.760, 1.670, z)); c = glow(c, 'e8b0ff', .16 * np.exp(-(e / 1.7) ** 2) * front)       # red light at the jaw, faint light of the eyes
    x1 = (x - .046) / .016; c = over(c, 'f6e6f6', .40 * np.exp(-x1 ** 2 - ((z - 1.7165) / .0060) ** 2) * sm(-.02, -.05, y)); c = over(c, '8a4478', .22 * np.exp(-((x - .050) / .014) ** 2 - ((z - 1.688) / .014) ** 2) * sm(.01, -.03, y)); c = over(c, 'f2dcf0', .30 * np.exp(-(x / .030) ** 2 - ((z - 1.778) / .012) ** 2) * front)      # cheekbone, hollow under it, forehead
    return over(c, '2b2b36', sm(1.797, 1.812, z + .02 * sm(-.02, .06, y)) * .9)
def arm(q):
    """Pale shoulders and upper arms that turn violet from the elbow on, without a border."""
    P, N, v = q['P'], q['N'], q['s']; c, k, fine = flesh(H.waist, P, N, joint(P, q['ao'])); n = fbm(q['u'] + .06 * v, v, 4, 5, 9, 4); d = sm(.50, .84, v + .22 * (n - .5)); return over(c, night(N, k * (1.05 - .25 * d), fine), d)
def finger(q): k = light(q['N'], q['ao'], .5); a = q['u'] * TAU; c = ramp(k, (0, '140b28'), (.4, '30235c'), (.75, '5a4c98'), (1, '9284d2')); c = glow(c, 'b7a6ea', .8 * np.exp(-((np.sin(a - 1.0) - 1) / .05) ** 2) * (.4 + .6 * sm(.55, .9, q['v']))); return over(c, 'cfc6ea', .35 * sm(.90, 1, q['v']))
def fingerweb(q): u, v = q['u'], q['v']; k = light(q['N'], 1, .6); return over(ramp(.8 * k + .3 * v, (0, '21143c'), (.5, '4a3680'), (1, '8472c0')), 'a498e8', .35 * sm(.85, 1, v))
def tent(seed):
    """An octopus arm: near black-violet and wet, one crisp highlight along the top, a thin violet rim; pale with suckers only where it turns over."""
    X, R = [0, .05, .11, .20, .32, .48, .66, .84, .96, 1], [.034, .068, .088, .086, .073, .056, .038, .021, .010, .004]
    def f(q):
        a, v = q['u'] * TAU, q['v']; top = np.sin(a); n = fbm(q['u'], v, 5, 40, seed); k = np.clip(.5 + .5 * top, 0, 1) ** 1.5 + .12 * (n - .5); c = ramp(k, (0, '0e0719'), (.35, '1e1136'), (.65, '342159'), (.88, '4d357f'), (1, '654ca2')); c = over(c, '4a1638', .38 * sm(.54, .80, fbm(q['u'], v, 4, 22, seed + 3)) * sm(.1, .6, k))
        rad = np.interp(v, X, R); un = a - np.pi * 1.5; edge = .95 + .10 * np.sin(v * 60 + seed); over_ = sm(.36, .60, v); m = sm(edge, edge - .28, np.abs(un)) * sm(.12, .24, v) * (.16 + .84 * over_)
        c = over(c, '05020a', .75 * np.exp(-((np.abs(un) - edge) / .16) ** 2) * sm(.12, .24, v)); c = over(c, ramp(.5 + .5 * np.cos(un * 1.6) + .25 * (n - .5), (0, '42203e'), (.6, '7c4a6c'), (1, 'a47490')), m)
        g = np.linspace(0, 1, 3000); ph = np.cumsum(1.9 / 3000 / (.98 * np.interp(g, X, R))); w = np.interp(v, g, ph)
        for sd in (-1, 1): x = w + .25 * sd; d = np.hypot((x - np.floor(x) - .5) * .98, (un - sd * .43) * 1.0); c = over(c, '32142e', .55 * m * sm(.44, .36, d)); c = over(c, 'd8b4c6', .90 * m * sm(.37, .31, d)); c = over(c, '5a2c4a', m * sm(.235, .18, d)); c = over(c, '1a0a1a', m * sm(.13, .07, d))
        at = np.pi * .5 + .42 + .10 * np.sin(v * 17 + seed); br = sm(.36, .58, noise(q['u'] * 0, v, 1, 13, seed + 7)); wd = (.050 + .030 * np.sin(v * 31 + seed)) * (.35 + .65 * br); on = sm(.10, .30, v); c = glow(c, '9a86f0', .34 * np.exp(-((a - at) / .26) ** 2) * on * (.4 + .6 * br)); c = glow(c, 'e2e4ff', 1.05 * np.exp(-((a - at) / wd) ** 2) * br * on)      # the wet line, broken here and there
        for sd in (-1, 1): c = glow(c, '7a3ce0', .42 * np.exp(-((np.abs(np.angle(np.exp(1j * (a - np.pi * .5 - sd * 1.42))))) / .15) ** 2) * sm(.08, .2, v) * (1 - .6 * m))      # violet rim along both sides
        for sd in (-1, 1): x = v * 6.5 + .5 * (sd > 0); d = np.hypot((x - np.floor(x) - .5) / 6.5 * 1.9, (np.abs(np.angle(np.exp(1j * (a - np.pi * .5 - sd * 1.12))))) * rad); c = points(c, d, .0038 * (1.2 - .5 * v), sm(.22, .34, v) * sm(.97, .90, v))
        P, N = q['P'], q['N']; skin, kk, fine = flesh(H.waist, P, N, q['ao']); skin = over(skin, night(N, kk * (.95 - .30 * sm(1.12, 1.00, P[..., 2])), fine), belly(P)); join = sm(.05, .30, v)[..., None]; return skin * (1 - join) + c * join      # the root is the same skin as the waist
    return f
def threads(a, v, n, seed):
    """Fine veins running down the cloth, forking toward the hem."""
    o = 0
    for m, v0, w in ((n, .10, .046), (2 * n, .45, .064)): x = a / TAU * m + .22 * np.sin(v * 7 + a * 5 + seed) + .16 * np.sin(v * 15 + a * 11); d = np.abs(x - np.round(x)); o = np.maximum(o, np.exp(-(d / w) ** 2) * sm(v0, v0 + .14, v) * sm(1.0, .93, v))
    return o
def mantle(L, tone, dim=1.):
    """Living wet cloth: crimson-black in the valleys, crimson to magenta on the crests, violet-blue only at the last bit of the hem."""
    def f(q):
        a, v = q['u'] * TAU, q['v']; N = q['N']; l = H.LAYER[L]; p1, p2, p3, m1, m2, m3 = H.waves(L, a); s = l['s']; g1, g2, g3 = H.growth(v); h = (.45 * m1 * np.sin(p1) * sm(.05, .6, v) + .75 * m2 * np.sin(p2) * sm(.15, .8, v)) / 1.05 + .35 * m3 * H.lobe(p3) * g3      # height in the folds, about -1 to 1
        n = fbm(q['u'], v, 12, 4, int(s * 10)); pl = noise(q['u'] + .002 * np.sin(v * 11), v * .5, 230, 3, 2); gather = noise(q['u'], v * .4, 130, 2, 5) - .5; k = .06 + .34 * sm(-1.0, 1.0, h) + .50 * light(N, 1, .40) * (.55 + .45 * q['ao']) + .10 * (n - .5) + .06 * (pl - .5) + .22 * gather * sm(.55, .05, v) + tone - .05 - .10 * sm(.45, .0, v); k = np.clip(k * (.50 + .50 * q['ao']) * dim, 0, 1)
        c = ramp(k, (0, '0d0208'), (.16, '240512'), (.32, '4c0a22'), (.50, '7c1038'), (.68, 'a51c54'), (.85, 'b8346e'), (1, 'c85490')); hv = v + .022 * (n - .5) + .016 * H.lobe(p3); c = over(c, '7e2c94', .60 * sm(.86, .955, hv) * (.35 + .65 * sm(.1, .5, k))); c = over(c, ramp(k, (0, '2a1c6e'), (.5, '5a4ed0'), (1, '9a96ff')), .82 * sm(.955, 1.0, hv))
        th = threads(a, v, 40 if L == 'A' else 28, s); c = c * (1 - .34 * th[..., None]); c = glow(c, 'd070b8', .10 * th * sm(.4, .8, k)); c = glow(c, 'cfc4ff', (.26 * shine(N, [-.34, -.48, .81], 26) + .32 * shine(N, [.30, -.52, .80], 90)) * sm(.35, .62, n) * sm(-.4, .5, h))
        R = l['R'](a); x = p3 / TAU - .5; e = np.round(x); return points(c, np.where(e % 2 == 0, np.hypot((x - e) * TAU * R / l['n3'], (v - .90) * R * 1.1), 9.), .0042, .85)
    return f
def spread(P): return np.exp(-(np.linalg.norm((P - A([0, .16, 1.34])) * A([1, .9, 1.0]), axis=-1) / .80) ** 2.0)
def cx(q): return np.interp(q['u'] * (len(H.COLS) - 1), np.arange(len(H.COLS)), H.COLS)
def veins(x, v, seed):
    """A few faint branching veins."""
    o = 0
    for i in range(11): a = .35 + i * .53; o = np.maximum(o, np.exp(-((x - a - .10 * np.sin(v * 6 + i * 2.1) - .16 * (v ** 1.5) * (1 if i % 2 else -1)) / (.020 * (1.25 - .7 * v))) ** 2) * sm(.02, .2, v) * sm(1.0, .5, v))
    return o
def rim(q, x): return np.minimum(np.minimum(x, 6 - x) * .42, (1 - q['v']) * 1.4) + .05 * (fbm(q['u'], q['v'], 26, 14, 31, 3) - .5)
def cloak_in(q):
    u, v, P = q['u'], q['v'], q['P']; x = cx(q); g = spread(P); fo = H.drape(x, v); cl = fbm(u, v, 9, 5, 21, 4); st = noise(u + .01 * np.sin(v * 9), v * .4, 70, 3, 22); k = .10 + 1.02 * g * (1 + .7 * (cl - .5)) + (.10 + .16 * g) * fo + .07 * (st - .5) + .10 * (cl - .4) * (1 - g); k = k * (1 - .22 * veins(x, v, 1))
    c = ramp(k, (0, '0f040b'), (.14, '2e0616'), (.34, '6c0a32'), (.56, 'b20f49'), (.78, 'ee2468'), (1, 'ff7098')); return over(c, '0b040b', .97 * (1 - sm(.015, .085, rim(q, x))))
def cloak_out(q):
    u, v, P = q['u'], q['v'], q['P']; x = cx(q); g = spread(P + A([0, 0, .06])); fo = H.drape(x, v); cl = fbm(u, v, 9, 5, 27, 4); st = noise(u, v * .4, 80, 3, 28); ve = veins(x, v, 2)
    k = np.clip(.10 + light(q['N'], 1, .6) * .50 - .16 * fo + .16 * (st - .5) + .16 * (cl - .5), 0, 1); c = ramp(k, (0, '0a050e'), (.4, '170922'), (.8, '2a1342'), (1, '422664')); b = np.clip(1.18 * g ** 1.35 * (.42 + .80 * cl) - .20 * fo * g, 0, 1) * (1 - .22 * ve) * sm(.0, .12, v); c = over(c, ramp(b, (0, '26061a'), (.35, '620c33'), (.65, 'ac1748'), (1, 'f03a70')), sm(.05, .5, b)); c = over(c, '0a050e', .14 * ve); return over(c, '0a050c', .92 * (1 - sm(.012, .075, rim(q, x))))
def web(q):
    """Skin of the crown: light shines through near the cheeks, faint bands like a lionfish, violet and thin at the edge."""
    u, v = q['u'], q['v']; f = u * 8 % 1; s = np.abs(2 * f - 1); n = fbm(u, v, 9, 6, 61); st = noise(u, v * .35, 90, 3, 62); k = 1.06 - 1.02 * v ** .85 + .26 * (n - .5) + .16 * (st - .5) - .16 * s ** 3; c = ramp(k, (0, '2a1440'), (.16, '4a1c58'), (.34, '861c50'), (.56, 'cc2450'), (.78, 'fa4a78'), (1, 'ff9ab4')); band = np.sin(v * 26 + 1.2 * np.sin(u * 40) + 2 * n); c = over(c, '3a1030', .42 * sm(.25, .8, band) * sm(.22, .42, v)); return over(c, '8a80e0', .60 * sm(.88, 1, v))
def dark(edge, seed, red=0.):
    def f(q):
        a, v = q['u'] * TAU, q['v']; k = light(q['N'], .4 + .6 * q['ao'], .5); st = noise(q['u'], v * .5, 40, 4, seed); c = ramp(k + .28 * (st - .5), (0, '08040c'), (.35, '170d20'), (.7, '35234a'), (1, '64508a')); c = glow(c, edge, .55 * np.clip(np.cos(2 * a), 0, 1) ** 10 * sm(.05, .4, v)); c = glow(c, 'f0204e', red * sm(.30, 0, v)); return over(c, '9c8cc4', .35 * sm(.90, 1, v))
    return f
def blade(q):
    """The broad blades behind the head: crimson skin lit from below, a dark soft edge and fine dark rays."""
    u, v = q['u'], q['v']; s = np.abs(2 * u - 1); n = fbm(u, v, 5, 7, 65); st = noise(u, v * .3, 34, 3, 66); k = .84 - .52 * v + .30 * (n - .5) + .16 * (st - .5) - .18 * s ** 2; c = ramp(k, (0, '22081c'), (.2, '520c26'), (.45, '9c1636'), (.7, 'dc2c4e'), (1, 'ff6a86')); c = c * (1 - .35 * np.exp(-((u * 8 + .5 * np.sin(v * 5)) % 1 - .5) ** 2 / .006) * sm(.05, .4, v))[..., None]; c = over(c, '180a1c', .65 * np.exp(-(s / .045) ** 2) * sm(1, .6, v)); return over(c, '120714', .94 * np.maximum(sm(.74, .96, s + .10 * (n - .5)), sm(.84, .98, v)))
def fin(q):
    """Shoulder fin: thin dark flesh between rays, red light in it near the shoulder, a pale violet-blue edge."""
    u, v = q['u'], q['v']; f = u * 6 % 1; s = np.abs(2 * f - 1); k = light(q['N'], .5 + .5 * q['ao'], .5); st = noise(u + .01 * np.sin(v * 7), v * .4, 90, 3, 71); n = fbm(u, v, 7, 5, 73); c = ramp(k * .75 + .30 * (st - .5) + .25 * (n - .5) + .16 * v, (0, '0a0510'), (.3, '1a0c24'), (.6, '32183f'), (.85, '4c2f68'), (1, '6c5a9c')); c = glow(c, 'b81a40', .34 * sm(.75, .15, v) * (1 - s ** 2)); c = over(c, '14081c', .7 * np.exp(-((s - .86) / .05) ** 2)); c = over(c, '7a6cb8', .50 * sm(.93, .99, s) * sm(1.05, .4, v)); return over(c, '6a66c8', .50 * sm(.90, 1, v))
def frill(q):
    u, v = q['u'], q['v']; k = light(q['N'], 1, .55); st = noise(u, v * .4, 60, 3, 77); f = u * 5 % 1; c = ramp(v + .12 * (st - .5) + .25 * (k - .5), (0, '1a0a22'), (.3, '32163e'), (.6, '4e2c6c'), (.85, '5f4aa2'), (1, '8480d8')); c = over(c, '241030', .45 * sm(.20, .04, np.minimum(f, 1 - f)) * sm(1, .3, v)); return over(c, 'a8a8f4', .4 * sm(.93, 1, v))
def shell(q): u, v = q['u'], q['v']; k = light(q['N'], 1, .5); ring = np.sin(v * 34 + 3 * noise(u, v, 7, 4, 78)); return over(ramp(k + .16 * ring, (0, '3c3644'), (.4, '7d7484'), (.75, 'b8aeb4'), (1, 'e2dad8')), '4a5a62', .35 * sm(.5, .8, fbm(u, v, 6, 6, 79)))
def hair(q): u, v = q['u'], q['v']; st = noise(u + .04 * np.sin(v * 5), v * .35, 22, 2, 81) * .6 + noise(u, v * .5, 54, 3, 82) * .4; k = .04 + .66 * sm(-.05, .85, v) + .62 * (st - .5) + .20 * np.sin(u * TAU) + .14 * np.exp(-((v - .42) / .10) ** 2) * np.clip(np.sin(u * TAU), 0, 1); return ramp(k, (0, '3a3843'), (.22, '77777f'), (.45, 'b0b1ba'), (.7, 'dcdee4'), (1, 'ffffff'))
def haircap(q): st = noise(q['u'], q['v'] * .6, 90, 3, 84); k = .36 + .60 * (st - .5) + .16 * q['v']; return ramp(k, (0, '34323c'), (.4, '6c6c76'), (.8, 'a2a4ae'), (1, 'c8cad2'))
def collar(q): u, v = q['u'], q['v']; st = noise(u, v * .5, 130, 3, 91); k = .10 + .45 * v + .30 * (st - .5) + .42 * light(q['N'], 1, .5); c = ramp(k, (0, '1c0a30'), (.3, '43207a'), (.6, '6e46be'), (.85, '9078ea'), (1, 'c0b8ff')); return over(glow(c, 'c01c54', .25 * sm(.4, 0, v)), 'd0d0ff', .5 * sm(.93, .99, v))
def filament(q): return ramp(np.clip(.5 + .5 * np.sin(q['u'] * TAU), 0, 1) * (.6 + .4 * noise(q['u'] * 0, q['v'], 1, 14, 95)), (0, '140818'), (.5, '3a1636'), (1, '8a4a86'))
def rock(q):
    """Twelve pressed layers (every slab of the trident lies on one of them): thin beds of different greys inside, edges worn pale so the layers read from far away."""
    u, v = q['u'], q['v']; n = fbm(u, v, 7, 9, 101, 5); j = np.clip(np.floor(v * 12), 0, 11); f = v * 12 - j; tone = np.random.RandomState(4).rand(12)[j.astype(int)]; w = v + .006 * np.sin(u * TAU * 2 + 9 * n); th = noise(u, w, 6, 130, 106); f7 = np.abs((u * 7) % 1 - .5) * 2; e = np.minimum(f, 1 - f) + .05 * (n - .5); k = .14 + .20 * tone + .26 * (th - .3) + .40 * (n - .35) + .20 * sm(.80, 1, f7); c = ramp(k, (0, '383744'), (.28, '747386'), (.55, 'a4a5b8'), (.82, 'c8cad6'), (1, 'eceef4'))
    c = over(c, 'f2f3fa', .85 * sm(.17, .04, e) * sm(.30, .56, fbm(u, v, 9, 24, 109, 3))); c = over(c, '100e16', .45 * np.exp(-((e - .19) / .05) ** 2) * sm(.3, .6, fbm(u, v, 8, 20, 110, 3))); c = over(c, '3f6470', .30 * sm(.56, .74, fbm(u, v, 12, 14, 104))); return over(c, '6a5a98', .22 * sm(.55, .85, fbm(u, v, 16, 20, 107)))
def seam(q): s = np.abs(2 * q['u'] - 1); return ramp(1 - s + .25 * (noise(q['u'] * 0, q['v'], 1, 20, 111) - .5), (0, '3a0716'), (.35, 'a01438'), (.7, 'ff3a68'), (1, 'ffb0c0'))
def eye(q): s = np.maximum(np.abs(2 * q['u'] - 1) ** 2, np.abs(2 * q['v'] - 1) ** 2.4); return ramp(s, (0, 'ffffff'), (.55, 'fdf4ff'), (.85, 'e6b8f0'), (1, 'b060b8'))
PAINT = dict(torso=torso, head=head, arm=arm, finger=finger, tent0=tent(3), tent1=tent(11), skirtA=mantle('A', .05), skirtB=mantle('B', .0), skirtC=mantle('C', -.05), bladefin=blade, cloak_in=cloak_in, cloak_out=cloak_out, web=web, frill=frill, fingerweb=fingerweb, shell=shell, spine=dark('8478d8', 76, .8), fin=fin, hair=hair, haircap=haircap, collar=collar, filament=filament, rock=rock, seam=seam, eye=eye)
SCULPT = {'torso': H.waist, 'head': S.head, 'arm': lambda p: S.body(p)}
def straight(P, u, v):
    """Places on the flat faces of the mesh itself, for thin lines that must not bend from face to face."""
    n, m = P.shape[:2]; x, y = u * (n - 1), v * (m - 1); i, j = np.minimum(x.astype(int), n - 2), np.minimum(y.astype(int), m - 2); f, g = (x - i)[:, None, None], (y - j)[None, :, None]; a = P[i][:, j] * (1 - g) + P[i][:, j + 1] * g; b = P[i + 1][:, j] * (1 - g) + P[i + 1][:, j + 1] * g; return a * (1 - f) + b * f
def piece(p, skin):
    """One rectangle, (h, w, 3)."""
    _, _, _, w, h, t = RECT[skin]; nu, nv = (h, w) if t else (w, h); U = (np.arange(nu) + .5 - PAD) / (nu - 2 * PAD); V = (np.arange(nv) + .5 - PAD) / (nv - 2 * PAD); uc = U % 1 if p['wrap'] else np.clip(U, 0, 1); vc = np.clip(V, 0, 1); q = dict(u=np.broadcast_to(uc[:, None], (nu, nv)), v=np.broadcast_to(vc[None], (nu, nv)))
    vv = p.get('vv'); vc = vc if vv is None else np.interp(vc, vv, np.linspace(0, 1, len(vv))); P = interp(p['P'], uc, vc, p['wrap']); q['ao'] = np.clip(interp(p['ao'][..., None], uc, vc, p['wrap'])[..., 0], 0, 1)
    if skin in SCULPT: f = SCULPT[skin]; P = S.pull(f, P, 2, .01) if skin == 'head' else S.pull(f, P, 3, .065); N = np.concatenate([S.grad(f, a) for a in np.array_split(P, 8)], 0); q['s'] = interp((np.linspace(0, 1, p['P'].shape[1])[None] * np.ones((p['P'].shape[0], 1)))[..., None], uc, vc, p['wrap'])[..., 0]
    else:
        if skin.startswith('skirt'): P = H.sheet(skin[-1], q['u'] * TAU, q['v']); N = H.sheetN(skin[-1], q['u'] * TAU, q['v'])
        else: N = interp(p['n'], uc, vc, p['wrap'])
        N = N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9)
        if p.get('sheet'): N = N * (np.sign(N[..., 2].mean()) or 1)
    q['P'], q['N'] = P, N; q['PL'] = straight(p['P'], uc, vc); c = np.clip(PAINT[skin](q), 0, 1); return c if t else np.swapaxes(c, 0, 1)
