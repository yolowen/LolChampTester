"""hadal_coral_looks.py - looks for Hadal's new weapon of deep-sea coral, sculpted from branches (background Blender, never opens or saves hadal.blend):
  blender -b --factory-startup --python scripts/hadal_coral_looks.py -- spear review/hadal_weapon/spear.npz      (spear, club, lance, blade)
  python scripts/hadal_coral_looks.py pack review/hadal_weapon/looks.bin spear club lance blade                     (one file for scripts/hadal_weapon_scene.js)
Metres in the rest pose of the model; z = 0 is the grip, the point is at about 1.4, the butt at -0.92. Colours are painted per corner; alpha = how much the place glows."""
import sys, json
import numpy as np
A = np.array; TAU = 2 * np.pi; GRIP = A([-.631, -.134, .947])
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def hexc(h): return A([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def ramp(k, *st): x = [s[0] for s in st]; c = A([hexc(s[1]) for s in st]); return np.stack([np.interp(k, x, c[:, i]) for i in range(3)], -1)
def over(c, h, a): a = np.clip(a, 0, 1)[..., None]; return c * (1 - a) + hexc(h) * a
def noise(p, f, seed=0):
    q = p * f + seed * 17.3; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); r = 0
    def h(v): n = (v[:, 0] * 374761393 + v[:, 1] * 668265263 + v[:, 2] * 2147483647 + seed * 1274126177) & 0x7fffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + h(i + A([a, b, c])) * np.where(a, t[:, 0], 1 - t[:, 0]) * np.where(b, t[:, 1], 1 - t[:, 1]) * np.where(c, t[:, 2], 1 - t[:, 2])
    return r
def cells(p, f, seed=0):
    """Distance to the nearest of many scattered points: 0 in the middle of a bump, about 1 between them."""
    q = p * f; i = np.floor(q).astype(int); best = np.full(len(p), 9.)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                k = i + A([a, b, c]); o = [(np.sin(k @ A(w) + seed) * 43758.5453) % 1 for w in ((127.1, 311.7, 74.7), (269.5, 183.3, 246.1), (113.5, 271.9, 124.6))]; best = np.minimum(best, np.linalg.norm(q - k - np.stack(o, 1), axis=1))
    return np.clip(best, 0, 1)
class Coral:
    def __init__(s, seed): s.r = np.random.RandomState(seed); s.br = []; s.cups = []
    def add(s, pts, rad, kind='stem', n=None, **k):
        """A branch: a curve through the points with a changing thickness."""
        pts = A(pts, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; n = n or max(4, int(d[-1] / .012)); t = np.linspace(0, 1, n); x = d / d[-1]
        if len(pts) > 2:      # smooth through the points
            m = np.gradient(pts, x, axis=0); j = np.clip(np.searchsorted(x, t, side='right') - 1, 0, len(x) - 2); h = (x[j + 1] - x[j])[:, None]; f = (t[:, None] - x[j][:, None]) / h; P = (2 * f ** 3 - 3 * f ** 2 + 1) * pts[j] + (f ** 3 - 2 * f ** 2 + f) * h * m[j] + (3 * f ** 2 - 2 * f ** 3) * pts[j + 1] + (f ** 3 - f ** 2) * h * m[j + 1]
        else: P = pts[0] + t[:, None] * (pts[1] - pts[0])
        s.br.append(dict(P=P, r=np.interp(t, np.linspace(0, 1, len(rad)), rad), t=t, kind=kind, **k)); return P
    def grow(s, o, d, length, r0, r1, up=.5, wander=.25, bulb=0., kind='branch', target=(0, 0, 1)):
        """A side branch that leaves along d and bends toward the light."""
        p, d, P = A(o, float), unit(d), [A(o, float)]
        for i in range(6): d = unit(d + up / 6 * 2 * A(target) + s.r.normal(0, wander / 3, 3)); p = p + d * length / 6; P.append(p)
        r = np.linspace(r0, r1, 7); 
        if bulb: r[-1] = bulb; r[-2] = (bulb + r1) / 2
        return s.add(P, r, kind), d
def antler(s, o, d, L, r, depth, kind='branch', flat=None, up=.5, wander=.2, fork=.55):
    """Coral that forks: each branch ends in two, thinner and shorter, all with round tips."""
    P, e = s.grow(o, d, L, r, r * .78, up, wander, r * .86 if depth == 0 else 0, kind)
    if depth:
        n = flat if flat is not None else unit(np.cross(e, s.r.normal(size=3))); q = np.cross(e, n)
        for sg in (-1, 1): antler(s, P[-1] - e * r * .3, unit(e + sg * fork * q), L * s.r.uniform(.62, .85), r * .74, depth - 1, kind, flat, up * .6, wander, fork)
def spear(s):
    z = np.linspace(-.92, .60, 9); s.add(np.stack([.014 * np.sin(z * 4), .010 * np.sin(z * 5 + 1), z], 1), [.012, .022, .023, .022, .023, .025, .030, .038, .050], 'bamboo', n=220)
    s.add([(0, 0, .45), (0, 0, .9), (0, 0, 1.48)], [.050, .046, .004], 'point')
    for k in range(3):
        t = np.linspace(0, 1, 14); a = k * TAU / 3 + t * TAU * 1.0; q = .056 * (1 - t) ** .8 * sm(-.1, .12, t); s.add(np.stack([np.cos(a) * q, np.sin(a) * q, .44 + 1.03 * t], 1), .044 * (1 - t) ** .75 + .004, 'point')
    for k in range(7):      # a thicket of forked branches that spreads below the point
        a = k * 2.4 + .2; antler(s, (np.cos(a) * .02, np.sin(a) * .02, .34 + .058 * k), (np.cos(a), .85 * np.sin(a), .30 + .04 * k), .185 - .011 * k, .034 - .0014 * k, 2 if k < 5 else 1, up=.42, wander=.22, fork=.62)
    for k in range(3): a = k * 2.1; antler(s, (0, 0, -.84), (np.cos(a), np.sin(a), -.5), .05, .014, 0, up=-.3)
def club(s):
    z = [-.92, -.5, 0, .3, .55, .8, 1.05, 1.2]; s.add([(.03 * np.sin(q * 3), .018 * np.sin(q * 4 + 1), q) for q in z], [.036, .023, .025, .036, .070, .115, .125, .085], 'stem', n=200)
    for k in range(3): a = k * TAU / 3 + .5; s.grow((0, 0, -.88), (np.cos(a), np.sin(a), -.3), .07, .022, .018, -.4, .2, .024)
    for k in range(15):
        u = (k + .5) / 15; h = .40 + .74 * u; a = k * 2.39996; big = np.sin(np.pi * np.clip((h - .20) / 1.15, 0, 1)); antler(s, (np.cos(a) * .05, np.sin(a) * .05, h), (np.cos(a), np.sin(a), .35 + .5 * u), .085 + .095 * big, .040 + .016 * big, 1 if k % 3 or k < 3 else 0, up=.35, wander=.3, fork=.75)
    for k in range(4): a = k * TAU / 4 + .3; antler(s, (np.cos(a) * .04, np.sin(a) * .04, 1.16), (np.cos(a) * .7, np.sin(a) * .7, 1), .12, .054, 1, up=.3, fork=.6)
def lance(s):
    z = np.linspace(-.92, .55, 8); s.add(np.stack([.014 * np.sin(z * 5), .012 * np.sin(z * 4 + 2), z], 1), [.014, .024, .022, .023, .024, .030, .044, .070], 'dark', n=200)
    s.add([(0, 0, .45), (.016, 0, .78), (-.010, 0, 1.08), (.004, 0, 1.50)], [.085, .090, .062, .005], 'point')
    for k in range(5): a = k * TAU / 5 + .4; s.grow((.05 * np.cos(a), .05 * np.sin(a), .78), (np.cos(a) * .42, np.sin(a) * .42, 1), .24 + .10 * (k % 2), .040, .010, .5, .12, 0, 'point')
    n = 17
    for k in range(n):
        u = (k + .5) / n; a = k * 2.39996 + s.r.uniform(-.2, .2); h = .40 + .44 * u; d = unit([np.cos(a), np.sin(a), -.15 + 1.0 * u + s.r.uniform(-.15, .15)]); R = s.r.uniform(.050, .082) * (1.05 - .35 * u); L = s.r.uniform(.09, .19) * (1.1 - .4 * u); P, q = s.grow((np.cos(a) * .04, np.sin(a) * .04, h), d, L, .036, R * .55, .35, .45, 0, 'cupstalk'); s.cups.append((P[-1] - q * .015, q, R))
        if k % 3 == 0: d2 = unit(q + s.r.normal(0, .6, 3)); P2, q2 = s.grow(P[len(P) // 2], d2, .09, .022, .018, .3, .3, 0, 'cupstalk'); s.cups.append((P2[-1] - q2 * .01, q2, R * .62))
    for k, h in enumerate((-.60, -.34, .22, .33)): a = k * 2.4; P, q = s.grow((0, 0, h), (np.cos(a), np.sin(a), .6), .035, .018, .014, .1, .1, 0, 'cupstalk'); s.cups.append((P[-1], q, .026))
def blade(s):
    z = np.linspace(-.92, .55, 8); s.add(np.stack([.018 * np.sin(z * 4), .010 * np.sin(z * 5 + 2), z], 1), [.030, .022, .023, .023, .025, .031, .044, .060], 'stem', n=200)
    bow = lambda x, h: .50 * x * x + .05 * np.sin((h - .45) * 2.6); at = lambda x, h: A([x, bow(x, h), h])
    # a solid plate like an elk's antler, longer on one side, with thick blunt fingers along its edge
    for q in np.linspace(-1, 1, 15):
        top = 1.10 - .38 * abs(q) ** 1.6 + .10 * q; w = .30 * q; s.add([at(w * k ** .75, .42 + (top - .42) * k) for k in (.001, .25, .5, .75, 1.)], [.040, .040, .037, .033, .030], 'rib')
    for a, L, r in ((-1.62, .19, .036), (-1.12, .15, .034), (-.74, .21, .040), (-.36, .17, .036), (.02, .33, .046), (.42, .19, .037), (.80, .25, .041), (1.22, .17, .035), (1.66, .24, .037)):
        q = np.clip(a / 1.35, -1, 1); top = 1.06 - .38 * abs(q) ** 1.6 + .10 * q; x = .285 * q; o = at(x, top); d = unit(A([np.sin(a), 0, np.cos(a)]) + A([0, 0, .12])); P, e = s.grow(o - d * .06, d, L + .06, r, r * .62, .30, .16, r * .66, 'rib')
        if L > .18 and a: s.grow(P[len(P) // 2], unit(e + A([.8 * np.sign(a), 0, .1])), .09, r * .72, r * .5, .3, .15, r * .54, 'rib')
    for h, sg in ((.50, -1), (.60, 1)): P, e = s.grow((sg * .03, 0, h - .06), (sg, .1, .1), .24, .036, .022, .75, .12, .025, 'rib')
    for k in range(3): a = k * TAU / 3 + .5; s.grow((0, 0, -.88), (np.cos(a), np.sin(a), -.3), .06, .020, .016, -.4, .2, .021)
SHAPES = dict(spear=(spear, 11), club=(club, 5), lance=(lance, 8), blade=(blade, 3)); VOX = dict(spear=.0054, club=.0066, lance=.0050, blade=.0060)
def paint(name, X, N, ao, near):
    """Colours, glow. near: for every corner the nearest branch point: kind, place along it, its thickness, distance."""
    kind, t, tip = near['kind'], near['t'], near['tip']; n = noise(X, 22, 1) * .6 + noise(X, 60, 2) * .4; big = noise(X, 6, 3); c = np.zeros((len(X), 3)); g = np.zeros(len(X)); z = X[:, 2]; shade = np.clip(ao, 0, 1); k = .12 + .62 * shade + .30 * (n - .5) + .14 * tip
    ivory = lambda k: ramp(k, (0, '54304e'), (.25, '9a6f86'), (.5, 'd9bfc0'), (.75, 'f3e8dc'), (1, 'fffdf6'))
    if name == 'spear':
        c = ivory(k); gap = .205; f = np.abs(((z + .92) / gap) % 1 - .5) * 2; node = (kind == 'bamboo') * sm(.80, .90, f); c = over(c, '1f1230', .95 * node); c = over(c, '7a5aa8', .5 * (kind == 'bamboo') * np.exp(-((f - .78) / .05) ** 2)); c = over(c, 'fffdf6', .5 * (kind == 'point') * sm(.5, 1., t)); c = over(c, '8a4a86', .35 * (kind == 'point') * sm(.75, .3, shade)); c = over(c, 'e58ab0', .55 * (kind == 'branch') * sm(.55, 1, tip))
    elif name == 'club':
        k = .02 + .74 * shade + .34 * (tip - .4) + .22 * (n - .5); c = ramp(k, (0, '2c0a2a'), (.22, '7a1e4e'), (.42, 'c4506e'), (.62, 'f0a49a'), (.82, 'ffe3cf'), (1, 'fffaf0')); d = cells(X, 34, 1); c = over(c, 'fffaf0', .55 * sm(.40, .15, d) * sm(.45, .9, tip)); c = over(c, '4a1640', .60 * sm(.35, -.3, z) * sm(.25, .6, big))
    elif name == 'lance':
        c = ivory(k + .04); dk = (kind == 'dark'); c = np.where(dk[:, None], ramp(k, (0, '120c1e'), (.35, '2c2240'), (.7, '57487a'), (1, '9a8cc0')), c); c = over(c, 'd8c8d8', .7 * dk * sm(.62, .75, noise(X, 14, 6)) * (z > .1)); c = over(c, '6a3a6a', .55 * (kind == 'cupstalk') * sm(.75, .25, shade)); u = near['cup']; c = over(c, '8c1c4a', sm(.05, .45, u)); c = over(c, '2a0618', .75 * sm(.55, .95, u)); star = .5 + .5 * np.cos(near['spoke'] * 12); c = over(c, 'ffc2cc', .8 * star ** 3 * sm(.02, .25, u) * sm(.85, .5, u)); g = .55 * sm(.10, .5, u) * (.35 + .65 * star ** 2)
    else:
        e = near['edge']; ray = np.sin(np.arctan2(X[:, 0], X[:, 2] - .30) * 26 + 3 * noise(X, 6, 8)); k = .10 + .42 * shade + .75 * (e - .48) + .22 * (n - .5) + .07 * ray * sm(.45, .6, z); c = ramp(k, (0, '1a0c2e'), (.22, '43286e'), (.42, '7a5cae'), (.60, 'bda6dc'), (.80, 'f1e4f2'), (1, 'fffaf4')); c = over(c, 'fffaf4', .5 * sm(.38, .12, cells(X, 46, 1)) * sm(.35, .8, e)); c = over(c, '1a0c2e', .5 * sm(.1, -.5, z) * sm(.3, .6, big))
    return np.clip(c, 0, 1), np.clip(g, 0, 1)
def build(name, out):
    import bpy, bmesh; from mathutils.bvhtree import BVHTree; from mathutils.kdtree import KDTree; from mathutils import Vector
    f, seed = SHAPES[name]; s = Coral(seed); f(s); V, F = [], []; M = 14
    def rings(P, T, r, close=True, profile=None):
        up = A([.31, .87, .12]); b0 = len(V); u = unit(np.cross(T[0], up)); m = len(P)
        for i in range(m): u = unit(u - T[i] * (u @ T[i])); v = np.cross(T[i], u); a = np.arange(M) / M * TAU; V.extend((P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v)).tolist())
        for i in range(m - 1):
            for j in range(M): q = b0 + i * M; F.append((q + j, q + (j + 1) % M, q + M + (j + 1) % M, q + M + j))
        F.append(tuple(b0 + j for j in range(M))[::-1]); F.append(tuple(b0 + (m - 1) * M + j for j in range(M)))
    for b in s.br:
        P, r = b['P'], b['r']; T = unit(np.gradient(P, axis=0)); e = np.sin(np.linspace(0, np.pi / 2, 5)[1:]); w = np.cos(np.linspace(0, np.pi / 2, 5)[1:]); w[-1] = .05      # round ends
        rings(np.r_[P[0] - T[0] * r[0] * e[::-1, None], P, P[-1] + T[-1] * r[-1] * e[:, None]], np.r_[np.tile(T[0], (4, 1)), T, np.tile(T[-1], (4, 1))], np.r_[r[0] * w[::-1], r, r[-1] * w])
    for c, d, R in s.cups: h = A([-.5, 0, .6, 1.05, 1.32, 1.36, 1.22, .85, .45, .25]) * R; q = A([.38, .50, .66, .88, 1.0, .90, .72, .52, .34, .05]) * R; rings(c + h[:, None] * d, np.tile(d, (10, 1)), q)
    m = bpy.data.meshes.new(name); m.from_pydata(V, [], F); o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); m.remesh_voxel_size = VOX[name]; m.remesh_voxel_adaptivity = 0; bpy.ops.object.voxel_remesh(); m = o.data
    mod = o.modifiers.new('s', 'SMOOTH'); mod.factor = .5; mod.iterations = dict(lance=3, blade=14).get(name, 5); bpy.ops.object.modifier_apply(modifier='s'); m = o.data; n = len(m.vertices); get = lambda k: (lambda b: (m.vertices.foreach_get(k, b), b.reshape(-1, 3).astype(float))[1])(np.empty(n * 3, np.float32)); X, N = get('co'), get('normal')
    P = np.concatenate([b['P'] for b in s.br]); rr = np.concatenate([b['r'] for b in s.br]); kd = np.concatenate([[b['kind']] * len(b['P']) for b in s.br]); tt = np.concatenate([b['t'] for b in s.br]); T = np.concatenate([unit(np.gradient(b['P'], axis=0)) for b in s.br]); idx = np.empty(n, int)
    for q in np.array_split(np.arange(n), max(1, n // 1500)): D = np.linalg.norm(X[q][:, None] - P[None], axis=2) / (rr[None] + .004); idx[q] = D.argmin(1)
    near = dict(kind=kd[idx], t=tt[idx], tip=np.where(np.isin(kd[idx], ['branch', 'rib', 'cupstalk']), tt[idx], .4), edge=np.clip(np.linalg.norm((X - [0, 0, .40]) / [.46, 1, 1.02], axis=1), 0, 1), cup=np.zeros(n), spoke=np.zeros(n))
    for c, d, R in s.cups:      # cup: 0 at the rim, 1 at the bottom of the hollow
        q = X - c; h = q @ d; p = q - h[:, None] * d; w = np.linalg.norm(p, axis=1); inn = (w < .95 * R) * (h > .15 * R) * (h < 1.45 * R) * ((np.einsum('ij,ij->i', N, -p) / (w + 1e-9) > .15) | (N @ d > .55) & (w < .55 * R)); u = np.where(inn, np.clip(1 - w / R, 0, 1), 0) ** .8; u1 = unit(np.cross(d, [.3, .8, .1])); new = u > near['cup']; near['spoke'] = np.where(new, np.arctan2(p @ np.cross(d, u1), p @ u1), near['spoke']); near['cup'] = np.maximum(near['cup'], u)
    # fine relief: flutes along the stem, bumps, polyps
    a = np.arctan2(X[:, 1], X[:, 0]); d = .0035 * (noise(X, 30, 4) - .5)
    if name == 'spear': d += (near['kind'] == 'bamboo') * .0016 * np.sin(a * 9); f = np.abs(((X[:, 2] + .92) / .205) % 1 - .5) * 2; d += (near['kind'] == 'bamboo') * (.0065 * sm(.70, .84, f) - .0095 * sm(.85, .93, f)); d += (near['kind'] == 'point') * .0022 * np.sin(a * 4 + X[:, 2] * 26)
    if name == 'club': d += .0045 * sm(.45, .12, cells(X, 34, 1)) + .016 * (noise(X, 9, 5) - .5)
    if name == 'lance': d += (near['kind'] == 'point') * .0030 * np.sin(a * 7) + (near['kind'] == 'dark') * .008 * (noise(X, 18, 7) - .5); d *= 1 - np.clip(3 * near['cup'], 0, 1); near_w = sm(.0, .15, near['cup']); d += .0035 * near_w * np.cos(near['spoke'] * 12)
    if name == 'blade': d += .0022 * sm(.42, .12, cells(X, 46, 1)) + .020 * (noise(X, 8, 5) - .5) + .0030 * np.sin(np.arctan2(X[:, 0], X[:, 2] - .30) * 26 + 3 * noise(X, 6, 8)) * sm(.45, .6, X[:, 2])
    X = X + N * d[:, None]; m.vertices.foreach_set('co', X.astype(np.float32).ravel()); m.update(); N = get('normal'); m.calc_loop_triangles(); I = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get('vertices', I); I = I.reshape(-1, 3)
    bvh = BVHTree.FromPolygons(X.tolist(), I.tolist()); q = np.random.RandomState(1).normal(size=(18, 3)); q = unit(q); ao = np.zeros(n)      # shade in the hollows
    for i in range(n):
        o_, m_ = Vector(X[i] + N[i] * .003), N[i]; hit = 0
        for e in q:
            v = e if e @ m_ > 0 else -e; r = bvh.ray_cast(o_, Vector(v), .12); hit += 0 if r[0] is None else 1 - r[3] / .14
        ao[i] = 1 - hit / 18
    e = I[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2); L = np.zeros((n, 3)); cnt = np.zeros(n)
    for a_, b_ in ((0, 1), (1, 0)): np.add.at(L, e[:, a_], X[e[:, b_]]); np.add.at(cnt, e[:, a_], 1)
    curve = np.einsum('ij,ij->i', X - L / cnt[:, None], N) / VOX[name]; ao = np.clip(ao ** 1.4 + .55 * np.clip(curve, -.5, .5), 0, 1.1); C, g = paint(name, X, N, ao, near); lin = np.where(C <= .04045, C / 12.92, ((C + .055) / 1.055) ** 2.4)
    np.savez(out, pos=X + GRIP, nrm=N, col=np.c_[lin, g], idx=I); print('LOOK', name, n, 'corners', len(I), 'triangles, z', X[:, 2].min().round(2), X[:, 2].max().round(2), 'half width', np.abs(X[:, 0]).max().round(2), np.abs(X[:, 1]).max().round(2))
def pack(out, names):
    import os; h, body, at = [], b'', 0; d = os.path.dirname(out)
    for n in names:
        q = np.load(f'{d}/{n}.npz'); y = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype('<f4'); e = dict(name=n, count=len(q['pos']), index=len(q['idx']) * 3, at=len(body)); body += y(q['pos']).tobytes() + y(q['nrm']).tobytes() + q['col'].astype('<f4').tobytes() + q['idx'].astype('<u4').tobytes(); h.append(e)
    j = json.dumps(h).encode(); j += b' ' * (-(len(j) + 4) % 4); open(out, 'wb').write(len(j).to_bytes(4, 'little') + j + body); print('packed', out, len(body) // 1000, 'kB')
if __name__ == '__main__':
    if sys.argv[1:2] == ['pack']: pack(sys.argv[2], sys.argv[3:])
    else: a = sys.argv[sys.argv.index('--') + 1:]; build(a[0], a[1])
