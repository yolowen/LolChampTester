"""hadal_story_poses.py - 18 still poses: six moments (glide, stab, rip, burst, ink, dark) in three directions (A patient hunter, B undertow, C deep king). See docs/HADAL_MOVES.md. Opens hadal.blend, never saves it.
  look:   blender -b hadal.blend --python scripts/hadal_story_poses.py -- look out.png A_stab,B_stab "az,el,dist,height;..." [size]
  check:  ... -- check [names]      crossings, ground, reach of the prongs
  save:   ... -- save review/hadal_moves/story.blend      then export_hadal_glb.py on that file
In the poses: he faces -Y, x is his left, z up, metres of the model (the game shows him at 0.8). Angles round him: 0 = front, positive = his left."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, os, numpy as np, hadal_parts as H, hadal_poses as Q, hadal_paint as X
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from hadal_sdf import unit, A
from hadal_parts import sm
V3, around = Q.V3, Q.around; TAU = 2 * np.pi
ROOT = [22.5 - 45 * i for i in range(8)]; LEN = 1.72
RAD = lambda s: np.interp(s, [0, .05, .11, .20, .32, .48, .66, .84, .96, 1], [.034, .068, .088, .086, .073, .056, .038, .021, .010, .004])
_G, _W = {}, {}
def groups(o):
    """Which faces belong to which part, by where they lie on the texture."""
    if _G: return _G
    me = o.data; uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * 2048; sk = []
    for p in me.polygons: c = uv[list(p.loop_indices)].mean(0); at = 'glow' if p.material_index else 'body'; sk.append(next(k for k, (a, x, y, w, h, _) in X.RECT.items() if a == at and x <= c[0] <= x + w and y <= c[1] <= y + h))
    sk = np.array(sk); F = [tuple(p.vertices) for p in me.polygons]
    for g, k in dict(cloak=['cloak_out'], body=['torso', 'arm', 'head', 'frill'], tent=['tent0', 'tent1'], skirt=['skirtA', 'skirtB', 'skirtC'], rock=['rock', 'seam', 'shell'], crown=['web', 'bladefin', 'spine', 'fin']).items(): _G[g] = [F[i] for i in np.nonzero(np.isin(sk, k))[0]]
    return _G
class Story(Q.Pose):
    def __init__(s, rig, o): s.o = o; super().__init__(rig); s.laid = []; s.sk = None
    def F(s, n): return s.M[n] @ s.b[n].matrix_local.inverted()
    def at(s, q, lo=1.0, hi=1.34):
        """A place given on the resting body, carried along by hips and chest."""
        k = float(sm(lo, hi, q[2])); v = V3(q); return np.array(s.F('hips') @ v) * (1 - k) + np.array(s.F('chest') @ v) * k
    def move(s, x, y, z): s.loc['hips'] = tuple(s.b['hips'].matrix_local.to_quaternion().inverted() @ Vector((x, y, z))); s.solve()
    def bend(s, n, lean=0, side=0, twist=0):
        """lean forward, side toward his left, twist turns him to his left."""
        for ax, d in (((0, 0, 1), twist), ((0, 1, 0), side), ((1, 0, 0), lean)):
            if d: s.turn(n, ax, d)
    def spine(s, lean=0, side=0, twist=0):
        for n, k in (('spine_1', .3), ('spine_2', .35), ('chest', .35)): s.bend(n, lean * k, side * k, twist * k)
    def look(s, d, most=70):
        for n, k in (('neck', .45), ('head', 1.)):
            f = s.F('head').to_quaternion() @ Vector((0, -1, 0)); q = f.rotation_difference(V3(unit(A(d)))); ang = min(np.degrees(q.angle), most) * k
            if ang > .5: s.turn(n, q.axis, ang)
    def mesh(s):
        for b in s.rig.pose.bones: b.rotation_quaternion = s.q.get(b.name, Quaternion()); b.location = s.loc.get(b.name, (0, 0, 0))
        bpy.context.view_layer.update(); ev = s.o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); P = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', P); ev.to_mesh_clear(); return P.reshape(-1, 3)
    def tree(s, *g, P=None): P = s.mesh() if P is None else P; G = groups(s.o); return BVHTree.FromPolygons([Vector(x) for x in P], [f for k in g for f in G[k]])
    def skirt(s, R=.95, z=.10, drag=(0, 0), swirl=0, wave=.05, mod=None):
        """The mantle: hem radius and height, drag of the water on the hem, swirl round him in degrees. mod(angle) -> (factor for the radius, extra height)."""
        hx, hy, _ = s.F('hips') @ Vector((0, 0, .9)); V = sorted({i for f in groups(s.o)['skirt'] for i in f}); up8 = np.zeros(8); N = [g.name for g in s.o.vertex_groups]; rib = np.array([max(((g.weight, int(N[g.group].split('_')[1]) - 1) for g in s.o.data.vertices[v].groups if N[g.group].startswith('skirt')), default=(0, -1))[1] for v in V])
        for it in range(4):
            if it:
                P = s.mesh()[V]; low = 0
                for i in range(8): q = rib == i; lo = P[q, 2].min() if q.any() else 1; low = min(low, lo); up8[i] += max(0, .012 - lo) * 1.1
                if low > -.005: break
            s._skirt(R, z, drag, swirl, wave, mod, hx, hy, up8)
        s.sk = s.tree('skirt')
    def _skirt(s, R, z, drag, swirl, wave, mod, hx, hy, up8):
        for i in range(8):
            b = -45 * i; g = np.array(s.head(f'skirt_{i + 1}_a')); r0 = np.hypot(g[0] - hx, g[1] - hy); a0 = np.arctan2(g[0] - hx, -(g[1] - hy)); m, up = mod(b) if mod else (1, 0); up += wave * np.sin(i * 2.4 + 1) + up8[i]; pts = [g]
            da = np.angle(np.exp(1j * (np.radians(b) - a0)))
            for t in (.3, .62, 1., 1.25): a = a0 + da * t + np.radians(swirl) * t ** 1.4; pts.append(A([hx, hy, 0]) + around(a, r0 + (R * m - r0) * t ** .9, max(.07, g[2] + (z + up - g[2]) * min(t, 1.05) ** .75)) + A([drag[0], drag[1], 0]) * t ** 1.7)
            s.line([f'skirt_{i + 1}_{c}' for c in 'abc'], pts)
    def arm8(s, i, pts, curl=None, world=False):
        """Tentacle i (1..8): (degrees round him, distance from the hips, height) of the places it goes through; curl = (turns, size, 'floor'|'up'). It is pushed out of the mantle, off the ground and off the ones before it."""
        F = s.F('hips'); a0 = np.radians(ROOT[i - 1]); hx, hy, _ = F @ Vector((0, 0, .9)); C = [np.array(s.head(f'tent_{i}_a'))] + [np.array(F @ V3(around(a0, r, z))) for r, z in ((.172, .862), (.245, .75))] + [(A(q) if world else A([hx, hy, 0]) + around(np.radians(q[0]), q[1], q[2])) for q in pts]
        if curl:
            t, size, how = curl; d = unit(C[-1] - C[-2]); n = A([0, 0, 1.]) if how == 'floor' else unit(np.cross(d, [0, 0, 1])); d = unit(d - n * (d @ n)); e = np.cross(n, d); c = C[-1]; th = 0
            for k in range(12): th += t * TAU / 12 * (.6 + .07 * k); c = c + (d * np.cos(th) + e * np.sin(th)) * size * TAU * abs(t) / 12 * (1.3 - .07 * k); C.append(c)
        have = np.linalg.norm(np.diff(A(C), axis=0), axis=1).sum(); d = C[-1] - C[-2]; th = np.arctan2(d[1], d[0]); m = 1 if i % 2 else -1; end = C[-1][2]
        while have < LEN + .22: th += .22 * m; C.append(C[-1] + A([np.cos(th) * .1, np.sin(th) * .1, (max(end * .8, .04) - C[-1][2]) * .3])); have += .1      # never shorter than the arm itself
        D = np.linalg.norm(np.diff(A(C), axis=0), axis=1).sum(); c = H.even(A(C), 160); L = np.linspace(0, D, 160); keep = L <= LEN + .15; c, L = c[keep], L[keep]; c = H.even(c, 120); L = np.linspace(0, L[-1], 120); r = RAD(L / LEN); free = np.maximum(sm(.28, .42, L), 0)[:, None]; g = np.exp(-(np.arange(-7, 8) / 3.) ** 2); g /= g.sum()
        for it in range(8):
            m = np.zeros_like(c)
            for k in range(18, 120):
                if s.sk:      # seen from outside and above, the arm always lies on top of the mantle
                    v = c[k] - A([hx, hy, 0]); v[2] = 0; d = unit(unit(v) * .55 + A([0, 0, .85])); hit = s.sk.ray_cast(Vector(c[k] + d * 1.1), Vector(-d), 1.1 + r[k])[0]
                    if hit is not None: m[k] += d * min(max(0, (np.array(hit) - c[k]) @ d + r[k] * .9 + .012 + .04 * sm(.45, .7, L[k])), .5)
                for c2, r2 in s.laid:
                    v = c[k] - c2; dd = np.linalg.norm(v, axis=1); j = np.argmin(dd - r2); gap = (r[k] + r2[j]) * .95 - dd[j]
                    if gap > 0 and L[k] > .5: m[k] += unit(v[j] + A([0, 0, .03])) * gap
            c = c + m * free; w = np.stack([np.convolve(np.pad(c[:, q], 7, mode='edge'), g, 'valid') for q in range(3)], 1); c = c * (1 - free) + w * free; c[:, 2] = np.maximum(c[:, 2], r * .9 + .035 * sm(.8, 1.3, L))
        s.laid.append((c, r)); s.line(Q.tent(i, 5), list(c)); n = f'tent_{i}_e'; g = s.o.vertex_groups[n].index      # the tip has a curl of its own: roll it until it lies on the ground, not in it
        T = [v.co.copy() for v in s.o.data.vertices for w in v.groups if w.group == g and w.weight > .5]; low = lambda: min((s.F(n) @ v)[2] for v in T)
        if low() < .004:
            keep = s.q.get(n); best = -9, None
            for d in (30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180):
                s.turn(n, tuple(s.tail(n) - s.head(n)), d); z = min(low(), .004) - abs(d) * 1e-5
                if z > best[0]: best = z, s.q[n].copy()
                if keep is None: s.q.pop(n, None)
                else: s.q[n] = keep
                s.solve()
            s.q[n] = best[1]; s.solve()
    def cloth(s, W, drag=(0, 0, 0), p=1.6, lo=.9, hi=1.40, swirl=0):
        """Cloak. W: rib -> four places after the shoulder on the RESTING body ('1','2','3' = both sides). The whole follows hips and chest; drag is the water pulling at the ends, swirl turns them round him."""
        out = {}
        for n in H.ORDER:
            q = W.get(n) or W.get(n[-1] if n != 'C' else 'C'); m = A([-1 if n[0] == 'R' and n not in W else 1, 1, 1]); r = []
            for j, x in enumerate(q):
                t = ((j + 1) / 4) ** p; y = s.at(A(x) * m, lo, hi) + A(drag) * t
                if swirl: hx, hy, _ = s.F('chest') @ Vector((0, 0, 1.3)); a = np.radians(swirl) * t; dx, dy = y[0] - hx, y[1] - hy; y = A([hx + dx * np.cos(a) - dy * np.sin(a), hy + dx * np.sin(a) + dy * np.cos(a), y[2]])
                y[2] = max(y[2], .05); r.append(y)
            out[n] = r
        Q.cloak(s, out); s.free(out); s.fins()
    def cost(s): P = s.mesh(); c = s.tree('cloak', P=P); T = {g: c.overlap(s.tree(g, P=P)) for g in ('body', 'tent', 'skirt', 'rock')}; return len(T['body']) + len(T['tent']) + len(T['rock']) + .4 * len(T['skirt']) + 200 * max(0, .02 - P[_W['cv'], 2].min()), T
    def free(s, out, most=.22):
        """Moves the ribs of the cloak in small steps as long as that frees it from arms, tentacles, mantle, trident and ground."""
        W8 = s.weights(); G = groups(s.o); start = {n: A(v) for n, v in out.items()}; best, T = s.cost(); step = .05
        for it in range(14):
            if best < 6: break
            hit = {}
            for ov in T.values():
                for i, _ in ov:
                    for v in G['cloak'][i]:
                        for b, w in W8[v]: hit[b] = hit.get(b, 0) + w
            if not hit: hit = {f'cloak_{n}_d': 1 for n in out if A(out[n])[3][2] < .3}
            was = best
            for b in sorted(hit, key=hit.get, reverse=True)[:5]:
                _, n, c = b.split('_'); j = 'abcd'.index(c); z = np.array(s.M[b].to_3x3() @ Vector((0, 0, 1)))
                for d in (-z, z, A([0, 0, 1.]), A([0, 0, -1.])):
                    old = [x.copy() for x in out[n]]
                    for q, m in ((j - 1, .5), (j, 1.), (j + 1, .7)):
                        if 0 <= q < 4: new = out[n][q] + d * step * m; v = new - start[n][q]; out[n][q] = start[n][q] + v * min(1, most / max(np.linalg.norm(v), 1e-6))
                    Q.cloak(s, out); c2, T2 = s.cost()
                    if c2 < best: best, T = c2, T2; break
                    out[n] = old; Q.cloak(s, out)
            if best > was * .97: step *= .5
            if step < .015: break
    def fins(s):
        """Lays the fins on the shoulders so that they do not poke through the cloak."""
        for q in 'LR':
            n = 'shoulderfin_' + q; f = lambda: len(s.tree('cloak', P=(P := s.mesh())).overlap(s.tree('crown', P=P))); keep = s.q.get(n); best = f(), None
            for ax in ((1, 0, 0), (0, 1, 0), (0, 0, 1)):
                for d in (-30, -15, 15, 30):
                    s.turn(n, tuple(s.F('chest').to_3x3() @ Vector(ax)), d); c = f() + abs(d) * .35
                    if c < best[0]: best = c, s.q[n].copy()
                    if keep is None: s.q.pop(n, None)
                    else: s.q[n] = keep
                    s.solve()
            if best[1] is not None: s.q[n] = best[1]; s.solve()
    def weights(s):
        if 'w' not in _W: names = [g.name for g in s.o.vertex_groups]; _W['w'] = [[(names[g.group], g.weight) for g in v.groups if names[g.group].startswith('cloak_')] for v in s.o.data.vertices]
        if 'cv' not in _W: _W['cv'] = sorted({i for f in groups(s.o)['cloak'] for i in f})
        return _W['w']
    def spear(s, at, axis, face=(0, -1, 0)): Q.trident(s, at, axis, face)
    def feel(s, L, R):
        for n, q in (('L', L), ('R', R)): h = np.array(s.head(f'filament_{n}_a')); s.line([f'filament_{n}_a', f'filament_{n}_b'], [h] + [h + A(x) for x in q])
    def hand(s, side, at, pole, point, palm=(0, 0, 1), k=.2): s.reach(side, at, pole, palm, k, point)
    def tip(s): return s.M['trident'] @ Vector((0, 1.39, 0))
# ---------------------------------------------------------------- shapes of the cloak on the resting body
SLIM = {'C': [(0, .32, 1.20), (0, .46, .88), (0, .58, .56), (0, .70, .26)], '1': [(.17, .30, 1.20), (.20, .44, .88), (.19, .58, .56), (.15, .72, .26)], '2': [(.31, .23, 1.22), (.33, .34, .90), (.30, .48, .58), (.24, .64, .28)], '3': [(.41, .10, 1.20), (.42, .18, .86), (.37, .34, .54), (.29, .54, .24)]}      # both wings folded back along the body, arms free
HALF = {('C' if k == 0 else str(k)): v for k, v in Q.HALF.items()}; FLARE = {('C' if k == 0 else str(k)): v for k, v in Q.FLARE.items()}
WRAP = {n: [tuple(x) for x in v] for n, v in Q.wrap().items()}
TRAP = {'C': [(0, .34, 1.30), (0, .64, 1.14), (0, .95, 1.02), (0, 1.26, .94)], '1': [(.32, .36, 1.36), (.60, .62, 1.30), (.90, .84, 1.24), (1.20, 1.02, 1.18)], '2': [(.52, .20, 1.50), (.86, .28, 1.54), (1.20, .30, 1.56), (1.54, .28, 1.54)], '3': [(.62, .00, 1.68), (.98, -.14, 1.86), (1.32, -.36, 2.00), (1.60, -.66, 2.06)]}
# ---------------------------------------------------------------- A: the patient hunter
def A_glide(p):
    p.move(0, .10, -.20); p.bend('hips', 34); p.spine(24, 0, 4); p.look((0, -1, -.12)); p.skirt(.62, .10, (0, .55))
    for i, q, c in ((1, [(14, .55, .30), (8, .95, .08), (2, 1.25, .05)], (-.5, .08, 'floor')), (2, [(-40, .50, .32), (-52, .72, .10), (-70, .86, .05)], (.5, .09, 'floor')), (8, [(80, .42, .40), (130, .62, .16), (152, 1.1, .06)], None), (3, [(-95, .42, .40), (-138, .66, .16), (-160, 1.05, .06)], None), (7, [(130, .5, .36), (156, .9, .16), (166, 1.4, .10)], None), (4, [(-128, .5, .36), (-150, .9, .16), (-168, 1.45, .12)], None), (6, [(158, .5, .42), (172, .95, .24), (176, 1.5, .22)], None), (5, [(-160, .5, .42), (-172, .95, .24), (-178, 1.5, .16)], None)): p.arm8(i, q, c)
    h = p.at((-.56, -.06, 1.00)); p.spear(h + A([-.02, 0, 0]), (-.24, .96, .02), (0, 0, 1)); Q.grip(p, 'R', -.05, h + A([-.4, .5, .3])); p.hand('L', p.at((.30, -.50, 1.05)), p.at((.8, .1, 1.1)), (-.1, -.9, -.35), (.2, 0, 1), .25)
    p.cloth(SLIM, (0, .45, .10)); p.feel([(.30, .8, -.1), (.42, 1.6, -.25)], [(-.30, .8, -.1), (-.36, 1.6, -.25)])
def A_stab(p):
    p.move(0, -.55, -.14); p.bend('hips', 46, 0, 8); p.spine(20, 0, 26); p.look((0, -1, -.10)); p.skirt(.62, .22, (0, .75))
    for i, q, c in ((1, [(48, .48, .40), (110, .55, .16), (150, .95, .05)], None), (2, [(-62, .46, .40), (-125, .55, .14), (-150, 1.0, .05)], (.3, .08, 'floor')), (8, [(92, .45, .42), (142, .75, .20), (157, 1.25, .10)], None), (3, [(-105, .45, .42), (-146, .85, .22), (-160, 1.35, .14)], None), (7, [(132, .5, .46), (160, 1.0, .34), (165, 1.55, .32)], None), (4, [(-138, .5, .46), (-165, 1.0, .32), (-171, 1.6, .22)], None), (6, [(160, .5, .56), (174, 1.0, .52), (177, 1.6, .62)], None), (5, [(-160, .5, .52), (-176, 1.0, .44), (-178, 1.6, .42)], None)): p.arm8(i, q, c)
    c = np.array(p.head('upperarm_R')); h = c + A([.10, -.50, -.16]); ax = unit(A([.02, -1, -.17])); p.spear(h + ax * .62, ax, (0, 0, 1)); Q.grip(p, 'R', -.62, h + A([-.5, .3, .3])); p.hand('L', np.array(p.head('upperarm_L')) + A([.26, .46, .06]), p.at((.9, .3, 1.5)), (.35, .9, .1), (0, 0, 1), .3)
    p.cloth({'C': [(0, .36, 1.28), (0, .64, 1.06), (0, .94, .88), (0, 1.26, .74)], '1': [(.24, .36, 1.32), (.42, .64, 1.12), (.58, .92, .94), (.72, 1.20, .78)], '2': [(.48, .26, 1.44), (.74, .48, 1.32), (.98, .72, 1.18), (1.20, .98, 1.04)], '3': [(.58, .14, 1.62), (.92, .30, 1.66), (1.24, .54, 1.66), (1.52, .84, 1.64)]}, (0, .30, .12)); p.feel([(.30, .85, .1), (.40, 1.7, .1)], [(-.30, .85, .1), (-.36, 1.7, .05)])
def A_rip(p):
    p.move(0, .62, -.30); p.bend('hips', -26, 0, -12); p.spine(-24, -6, -40); p.look((0, -1, -.15), 85); p.skirt(.92, .08, (0, -.60))
    for i, q, c in ((1, [(20, .62, .32), (12, 1.05, .09), (5, 1.62, .05)], None), (2, [(-24, .62, .32), (-18, 1.08, .09), (-13, 1.6, .05)], (.2, .07, 'floor')), (8, [(56, .60, .32), (40, 1.0, .10), (31, 1.5, .05)], (.3, .08, 'floor')), (3, [(-60, .60, .32), (-46, 1.0, .10), (-36, 1.5, .05)], (-.3, .08, 'floor')), (7, [(100, .60, .30), (84, .95, .09), (66, 1.25, .05)], (-.5, .09, 'floor')), (4, [(-108, .60, .30), (-92, .95, .09), (-74, 1.25, .05)], (.5, .09, 'floor')), (6, [(160, .50, .30), (150, .72, .08), (138, .95, .05)], (-.6, .10, 'floor')), (5, [(-160, .50, .30), (-150, .72, .08), (-136, .95, .05)], (.6, .10, 'floor'))): p.arm8(i, q, c)
    c = np.array(p.head('upperarm_R')); h = c + A([-.34, .0, .22]); ax = unit(A([-.16, .84, .52])); p.spear(h + ax * .10, ax, (0, .5, .85)); Q.grip(p, 'R', -.10, h + A([-.5, .2, -.6])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.10, -.56, -.12]), c + A([.6, .1, -.5]), (.1, -.9, -.1), (0, 0, 1), .45)
    p.cloth({'C': [(0, .36, 1.36), (0, .66, 1.24), (0, .90, 1.10), (0, 1.02, .92)], 'L1': [(.32, .34, 1.38), (.62, .50, 1.28), (.90, .52, 1.16), (1.10, .34, 1.04)], 'L2': [(.54, .16, 1.46), (.90, .02, 1.42), (1.14, -.26, 1.36), (1.24, -.64, 1.32)], 'L3': [(.64, -.02, 1.64), (.98, -.28, 1.72), (1.18, -.66, 1.76), (1.20, -1.10, 1.78)], 'R1': [(-.34, .32, 1.32), (-.64, .42, 1.16), (-.92, .36, 1.02), (-1.12, .14, .92)], 'R2': [(-.54, .12, 1.38), (-.88, -.04, 1.26), (-1.12, -.32, 1.16), (-1.22, -.70, 1.12)], 'R3': [(-.62, -.10, 1.48), (-.88, -.40, 1.42), (-1.00, -.78, 1.38), (-.96, -1.18, 1.40)]}, (0, -.35, .0)); p.feel([(.45, -.7, -.1), (.6, -1.5, .1)], [(-.45, -.7, -.1), (-.6, -1.5, .1)])
def A_burst(p):
    p.move(0, -.05, -.32); p.bend('hips', 22); p.spine(16); p.look((0, -1, 0)); p.skirt(1.10, .10, (0, 0), 0, .09)
    for i, q, c in ((1, [(20, .62, .30), (12, 1.05, .10), (16, 1.55, .16)], None), (2, [(-26, .62, .30), (-36, 1.1, .09), (-30, 1.6, .05)], None), (8, [(66, .62, .30), (74, 1.1, .12), (66, 1.6, .22)], None), (3, [(-70, .62, .30), (-62, 1.1, .12), (-72, 1.6, .06)], None), (7, [(110, .60, .30), (102, 1.1, .12), (112, 1.6, .06)], None), (4, [(-114, .60, .30), (-122, 1.1, .16), (-112, 1.6, .30)], None), (6, [(160, .60, .30), (152, 1.05, .10), (162, 1.55, .05)], None), (5, [(-158, .60, .30), (-168, 1.05, .10), (-156, 1.55, .05)], None)): p.arm8(i, q, c)
    c = np.array(p.head('upperarm_R')); h = c + A([-.46, -.28, -.10]); p.spear(h, unit(A([-.92, -.34, .18])), (0, 0, 1)); Q.grip(p, 'R', 0, h + A([.1, .6, .4])); p.hand('L', np.array(p.head('upperarm_L')) + A([.44, -.30, -.10]), p.at((.9, .4, 1.4)), (.55, -.8, -.1), (0, 0, 1), .15)
    p.cloth(TRAP, (0, 0, .1)); p.feel([(.8, .4, 0), (1.7, .5, .1)], [(-.8, .4, 0), (-1.7, .5, .1)])
def A_ink(p):
    p.move(0, -.15, -.26); p.bend('hips', 50); p.spine(24, 0, 10); p.look((0, -1, -.35)); p.skirt(.80, .16, (0, .35))
    for i, q, c in ((1, [(40, .60, .30), (46, .95, .08), (30, 1.3, .05)], (-.4, .09, 'floor')), (2, [(-46, .60, .30), (-56, .95, .08), (-42, 1.3, .05)], (.4, .09, 'floor')), (8, [(84, .60, .30), (92, 1.0, .08), (78, 1.35, .05)], (-.4, .09, 'floor')), (3, [(-88, .60, .30), (-98, 1.0, .08), (-84, 1.35, .05)], (.4, .09, 'floor')), (7, [(128, .55, .50), (140, .85, .60), (146, 1.1, .92)], (.35, .10, 'up')), (4, [(-130, .55, .50), (-146, .85, .62), (-150, 1.05, 1.0)], (.35, .10, 'up')), (6, [(162, .5, .64), (168, .82, .92), (166, .95, 1.34)], (-.35, .11, 'up')), (5, [(-162, .5, .62), (-170, .85, .84), (-172, 1.05, 1.20)], (-.35, .11, 'up'))): p.arm8(i, q, c)
    ax = unit(A([0, -.80, -.50])); c = .5 * (np.array(p.head('upperarm_R')) + np.array(p.head('upperarm_L'))); tip = c + A([-.35, -1.45, 0]); tip[2] = -.2; g = tip - ax * 1.39; p.spear(g, ax, (0, .6, -.8)); Q.grip(p, 'R', -.34, g + A([-.8, .3, .5])); Q.grip(p, 'L', -.15, g + A([.8, .3, .5]))
    p.cloth({'C': [(0, .40, 1.40), (0, .72, 1.34), (0, 1.04, 1.24), (0, 1.36, 1.10)], '1': [(.24, .40, 1.42), (.44, .70, 1.40), (.62, 1.00, 1.32), (.76, 1.32, 1.18)], '2': [(.46, .30, 1.50), (.70, .54, 1.56), (.92, .80, 1.54), (1.10, 1.08, 1.46)], '3': [(.58, .16, 1.66), (.88, .34, 1.88), (1.10, .58, 2.12), (1.24, .84, 2.36)]}, (0, 0, .15)); p.feel([(.4, .8, .3), (.5, 1.6, .7)], [(-.4, .8, .3), (-.5, 1.6, .6)])
def A_dark(p):
    p.move(0, 0, -.36); p.bend('hips', 34); p.spine(30); p.look((0, -1, .05)); p.skirt(1.10, .07, (0, 0), 0, .04)
    for i, q, c in ((1, [(18, .62, .28), (22, 1.05, .07), (10, 1.50, .05)], (-.4, .08, 'floor')), (2, [(-24, .62, .28), (-16, 1.05, .07), (-28, 1.55, .05)], None), (8, [(66, .62, .28), (58, 1.1, .07), (70, 1.6, .05)], None), (3, [(-68, .62, .28), (-78, 1.1, .07), (-66, 1.6, .05)], None), (7, [(112, .60, .28), (120, 1.1, .07), (108, 1.6, .05)], None), (4, [(-112, .60, .28), (-104, 1.1, .07), (-118, 1.6, .05)], None), (6, [(156, .60, .28), (150, 1.1, .07), (160, 1.6, .05)], None), (5, [(-158, .60, .28), (-166, 1.1, .07), (-154, 1.6, .05)], None)): p.arm8(i, q, c)
    c = np.array(p.head('upperarm_R')); h = c + A([-.02, -.46, -.34]); p.spear(h + A([0, .0, 0]), unit(A([.10, -.98, .02])), (0, 0, 1)); Q.grip(p, 'R', -.10, h + A([-.6, .4, .4])); p.hand('L', np.array(p.head('upperarm_L')) + A([.10, -.44, -.42]), p.at((.9, .1, 1.4)), (.05, -.85, -.5), (0, 0, 1), .15)
    p.cloth({'C': [(0, .46, 1.46), (0, .84, 1.40), (0, 1.14, 1.24), (0, 1.36, 1.02)], '1': [(.36, .40, 1.48), (.70, .62, 1.42), (.96, .76, 1.22), (1.12, .84, .94)], '2': [(.54, .16, 1.60), (.90, .12, 1.54), (1.14, .04, 1.36), (1.26, -.04, 1.08)], '3': [(.60, -.06, 1.80), (.90, -.32, 1.96), (1.10, -.62, 1.98), (1.20, -.96, 1.92)]}, (0, 0, -.12)); p.feel([(.8, .5, -.2), (1.6, .8, -.3)], [(-.8, .5, -.2), (-1.6, .8, -.3)])
# ---------------------------------------------------------------- B: the undertow
def swirl8(p, turn, spec):
    """All arms sweep the same way round him: spec i -> (reach, height at half way, height at the end, extra turn)."""
    for i in (1, 2, 8, 3, 7, 4, 6, 5): R, z1, z2, ex = spec(i); a = ROOT[i - 1]; t = turn + ex; p.arm8(i, [(a + t * .18, .46, .42 + z1 * .3), (a + t * .50, .46 + (R - .46) * .5, .12 + z1), (a + t * .85, R, .06 + z2), (a + t * 1.15, R * 1.06, .05 + z2 * 1.3)], None)
def B_glide(p):
    p.move(-.05, .05, -.04); p.bend('hips', 12, 24, 16); p.spine(12, -8, -40); p.look((0, -1, -.05), 80); p.skirt(.62, .10, (-.50, .36), 45)
    for i, q in ((1, [(6, .46, .40), (-20, .72, .14), (-44, 1.0, .05), (-64, 1.2, .05)]), (2, [(-40, .46, .42), (-66, .76, .18), (-92, 1.1, .06), (-112, 1.35, .05)]), (8, [(56, .46, .38), (34, .66, .12), (2, .82, .05), (-24, .92, .05)]), (3, [(-82, .46, .42), (-106, .84, .20), (-122, 1.25, .08), (-134, 1.55, .12)]), (7, [(104, .46, .38), (130, .64, .14), (160, .90, .06), (178, 1.15, .05)]), (4, [(-120, .46, .42), (-134, .92, .24), (-142, 1.4, .16), (-150, 1.6, .28)]), (6, [(162, .46, .40), (-178, .84, .20), (-166, 1.25, .10), (-168, 1.55, .08)]), (5, [(-160, .46, .44), (-156, .92, .28), (-154, 1.4, .24), (-160, 1.6, .38)])): p.arm8(i, q)
    c = np.array(p.head('upperarm_R')); h = c + A([.04, -.40, -.30]); ax = unit(A([.86, -.44, -.10])); p.spear(h + ax * .16, ax, (0, 0, 1)); Q.grip(p, 'R', -.16, h + A([-.7, .2, .2])); Q.grip(p, 'L', .22, h + A([1.1, .2, .3]))
    p.cloth({'C': [(-.02, .32, 1.20), (-.06, .44, .88), (-.14, .54, .56), (-.26, .64, .26)], 'L1': [(.18, .30, 1.20), (.18, .42, .88), (.08, .54, .56), (-.06, .68, .26)], 'L2': [(.32, .24, 1.24), (.36, .36, .94), (.28, .52, .64), (.12, .72, .32)], 'L3': [(.42, .12, 1.22), (.46, .24, .86), (.38, .48, .54), (.22, .78, .24)], 'R1': [(-.20, .30, 1.20), (-.28, .40, .88), (-.38, .48, .56), (-.50, .54, .26)], 'R2': [(-.34, .22, 1.24), (-.44, .28, .94), (-.56, .30, .64), (-.70, .34, .34)], 'R3': [(-.46, .06, 1.24), (-.58, .04, .92), (-.72, .04, .62), (-.88, .08, .32)]}, (-.35, .40, .06)); p.feel([(.1, .9, -.1), (-.7, 1.5, -.2)], [(-.6, .6, -.1), (-1.3, 1.0, -.2)])
def B_stab(p):
    p.move(.12, -.30, -.14); p.bend('hips', 16, 22, 40); p.spine(16, -26, 34); p.look((0, -1, -.05)); p.skirt(.95, .12, (.2, .25), 55); swirl8(p, 95, lambda i: (1.25 if i in (3, 4, 5) else .95, .10 if i in (5, 6) else .02, .24 if i in (6, 7) else 0, 0))
    c = np.array(p.head('upperarm_R')); ax = unit(A([.20, -1, -.20])); h = c + A([.05, -.44, -.22]); p.spear(h + ax * .30, ax, (.8, 0, .6)); Q.grip(p, 'R', -.30, h + A([-.6, .2, .4])); Q.grip(p, 'L', -.62, h + A([.9, .4, -.2]))
    p.cloth({'C': [(0, .34, 1.24), (.06, .60, 1.0), (.18, .86, .80), (.36, 1.10, .64)], 'L1': [(.34, .30, 1.30), (.64, .44, 1.14), (.94, .52, 1.0), (1.24, .52, .90)], 'L2': [(.54, .12, 1.46), (.90, .08, 1.44), (1.24, -.04, 1.42), (1.52, -.24, 1.40)], 'L3': [(.60, -.06, 1.70), (.92, -.30, 1.86), (1.18, -.62, 1.96), (1.32, -1.00, 2.00)], 'R1': [(-.26, .36, 1.24), (-.40, .64, 1.02), (-.42, .96, .84), (-.30, 1.26, .68)], 'R2': [(-.46, .30, 1.36), (-.68, .58, 1.20), (-.78, .92, 1.04), (-.72, 1.26, .90)], 'R3': [(-.56, .20, 1.56), (-.84, .48, 1.52), (-1.02, .84, 1.44), (-1.04, 1.24, 1.36)]}, (0, .1, 0), swirl=-38); p.feel([(.9, .1, .1), (1.6, -.5, .2)], [(-.5, .8, 0), (-.2, 1.7, .1)])
def B_rip(p):
    p.move(.10, .10, -.12); p.bend('hips', 4, 20, -40); p.spine(8, -10, -62); p.look((0, -1, -.1), 95); p.skirt(1.05, .12, (0, 0), -70); swirl8(p, -115, lambda i: (1.35 if i in (1, 8, 7) else 1.0, .14 if i in (8, 1) else .02, .40 if i in (1, 2) else .02, 0))
    c = np.array(p.head('upperarm_R')); ax = unit(A([-.88, .40, .26])); h = c + A([-.42, -.04, -.12]); p.spear(h + ax * .60, ax, (0, .5, .8)); Q.grip(p, 'R', -.58, h + A([-.1, .6, .5])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.32, -.46, .06]), c + A([.6, .3, -.3]), (.5, -.85, .15), (0, 0, -1), .35)
    p.cloth({'C': [(0, .36, 1.26), (-.06, .66, 1.08), (-.20, .94, .94), (-.42, 1.18, .84)], 'L1': [(.32, .36, 1.32), (.48, .66, 1.20), (.52, 1.00, 1.08), (.42, 1.34, .98)], 'L2': [(.52, .22, 1.48), (.82, .44, 1.48), (1.02, .74, 1.46), (1.10, 1.08, 1.42)], 'L3': [(.62, .06, 1.72), (.96, .16, 1.94), (1.26, .36, 2.12), (1.48, .66, 2.24)], 'R1': [(-.34, .30, 1.26), (-.66, .44, 1.08), (-.98, .48, .94), (-1.28, .40, .84)], 'R2': [(-.52, .12, 1.38), (-.86, .06, 1.26), (-1.16, -.12, 1.14), (-1.38, -.38, 1.04)], 'R3': [(-.62, -.04, 1.56), (-.96, -.26, 1.50), (-1.20, -.58, 1.40), (-1.30, -.98, 1.30)]}, swirl=-20); p.feel([(.8, -.4, .1), (1.0, -1.3, .3)], [(-.6, .7, 0), (-1.4, .9, .1)])
def B_burst(p):
    p.move(0, 0, .06); p.bend('hips', 2, 16, -20); p.spine(-6, -22, -30); p.look((0, -1, -.05), 90); p.skirt(1.12, .26, (0, 0), 60, .10); swirl8(p, 90, lambda i: (1.45, .22 if i % 2 else .08, .55 if i in (1, 4, 7) else .20 if i in (3, 6) else 0, 0))
    c = np.array(p.head('upperarm_R')); h = c + A([-.42, .12, .20]); ax = unit(A([-.72, .50, .48])); p.spear(h + ax * .50, ax, (0, .5, .8)); Q.grip(p, 'R', -.50, h + A([.1, .6, -.3])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.36, -.40, -.16]), c + A([.5, .3, .3]), (.6, -.75, -.1), (0, 0, 1), .1)
    p.cloth({'C': [(.02, .40, 1.36), (.04, .76, 1.26), (.04, 1.12, 1.22), (.0, 1.48, 1.24)], 'L1': [(.34, .36, 1.40), (.68, .62, 1.30), (1.00, .84, 1.20), (1.30, 1.02, 1.14)], 'L2': [(.54, .16, 1.50), (.94, .22, 1.44), (1.32, .22, 1.34), (1.68, .16, 1.24)], 'L3': [(.62, -.02, 1.66), (1.00, -.18, 1.68), (1.36, -.42, 1.62), (1.66, -.76, 1.54)], 'R1': [(-.32, .38, 1.42), (-.64, .68, 1.40), (-.94, .94, 1.44), (-1.22, 1.16, 1.54)], 'R2': [(-.54, .18, 1.54), (-.92, .26, 1.62), (-1.28, .30, 1.74), (-1.62, .28, 1.92)], 'R3': [(-.62, -.02, 1.72), (-.98, -.14, 1.92), (-1.30, -.34, 2.12), (-1.54, -.62, 2.36)]}, swirl=34); p.feel([(.9, -.2, .2), (1.4, -1., .4)], [(-.9, .3, 0), (-1.4, 1., 0)])
def B_ink(p):
    p.move(.10, .02, -.26); p.bend('hips', 20, 20, 30); p.spine(28, 14, 38); p.look((0, -1, -.2), 85); p.skirt(1.0, .10, (-.25, .2), -55); swirl8(p, -85, lambda i: (1.40 if i in (4, 5, 6) else 1.0, .24 if i in (4, 5) else .02, .60 if i in (4, 5) else .05 if i == 6 else 0, 0))
    c = np.array(p.head('neck')); g = c + A([.2, -.50, -.22]); tip = g + A([.52, -1.0, 0]); tip[2] = -.26; ax = unit(tip - g); d = -.26 - (g + ax * 1.39)[2]; g = g + A([0, 0, max(0, d)]); p.spear(g, ax, (.3, .3, .9)); Q.grip(p, 'R', -.25, g + A([-.8, .1, .2])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.34, .34, .06]), c + A([.5, .2, -.5]), (.6, .7, .2), (0, 0, -1), .2)
    p.cloth({'C': [(.06, .38, 1.34), (.20, .70, 1.24), (.42, .98, 1.16), (.70, 1.20, 1.08)], 'L1': [(.36, .34, 1.40), (.70, .52, 1.42), (1.04, .60, 1.44), (1.38, .58, 1.44)], 'L2': [(.54, .16, 1.58), (.88, .16, 1.76), (1.20, .10, 1.92), (1.50, -.04, 2.04)], 'L3': [(.58, .02, 1.80), (.80, -.10, 2.14), (.98, -.28, 2.48), (1.08, -.50, 2.80)], 'R1': [(-.20, .38, 1.30), (-.24, .72, 1.18), (-.14, 1.06, 1.08), (.08, 1.36, 1.0)], 'R2': [(-.40, .32, 1.38), (-.56, .62, 1.26), (-.56, .98, 1.14), (-.40, 1.32, 1.04)], 'R3': [(-.54, .22, 1.52), (-.82, .50, 1.44), (-.94, .88, 1.34), (-.88, 1.30, 1.26)]}, swirl=-40); p.feel([(.9, .3, .3), (1.7, .1, .7)], [(.2, .9, .2), (.9, 1.5, .4)])
def B_dark(p):
    p.move(0, 0, .16); p.bend('hips', -10, -12, 24); p.spine(-16, 16, 40); p.look((0, -1, -.25), 85); p.skirt(1.15, .34, (0, 0), 75, .06); swirl8(p, 120, lambda i: (1.10, .26, .50 + .16 * (i % 3), 0))
    c = np.array(p.head('neck')); g = c + A([.0, -.17, .46]); p.spear(g, unit(A([-.80, .56, .12])), (0, 0, 1)); Q.grip(p, 'R', .22, g + A([-.8, .3, -.3])); Q.grip(p, 'L', -.12, g + A([.8, -.2, -.3]))
    p.cloth({'C': [(0, .38, 1.36), (.14, .72, 1.30), (.38, 1.0, 1.28), (.70, 1.20, 1.28)], 'L1': [(.34, .32, 1.40), (.70, .44, 1.38), (1.06, .44, 1.38), (1.38, .32, 1.40)], 'L2': [(.54, .10, 1.52), (.90, -.02, 1.54), (1.20, -.26, 1.56), (1.42, -.56, 1.60)], 'L3': [(.60, -.08, 1.62), (.90, -.38, 1.64), (1.06, -.78, 1.66), (1.06, -1.20, 1.70)], 'R1': [(-.28, .40, 1.34), (-.44, .76, 1.28), (-.44, 1.14, 1.26), (-.26, 1.48, 1.26)], 'R2': [(-.50, .28, 1.42), (-.80, .56, 1.38), (-.98, .90, 1.36), (-1.00, 1.26, 1.36)], 'R3': [(-.62, .12, 1.54), (-1.00, .30, 1.52), (-1.32, .60, 1.50), (-1.50, .98, 1.50)]}); p.feel([(.8, .5, .2), (.7, 1.5, .5)], [(-.8, -.2, .2), (-1.5, .5, .5)])
# ---------------------------------------------------------------- C: the deep king
def pillars(p, R, but=(), curl=.45, walk=0.):
    """Standing high: arms straight down over the drawn-in mantle, only the ends lie on the ground."""
    for i in (1, 8, 2, 7, 3, 6, 4, 5):
        if i in but: continue
        a = ROOT[i - 1]; m = 1 if i % 2 else -1; k = 1 + .14 * np.sin(i * 2.1); w = walk * np.sin(i * 1.9); p.arm8(i, [(a - 3 * m, .40, .80), (a + 7 * m, R * .74 * k, .42), (a + 4 * m + w, R * k, .10), (a - 14 * m + w, R * 1.28 * k, .05)], (curl * m, .11, 'floor'))
def C_glide(p):
    p.move(0, 0, .30); p.bend('hips', 3); p.spine(3, 0, 10); p.look((0, -1, -.28)); p.skirt(.56, .28, (0, .16)); pillars(p, .62, walk=14)
    c = np.array(p.head('upperarm_R')); g = c + A([-.34, -.26, -.20]); p.spear(g, unit(A([-.10, .03, 1])), (0, -1, 0)); Q.grip(p, 'R', .05, g + A([-.6, .3, -.4])); p.hand('L', p.at((.10, -.24, 1.14)), p.at((.55, -.05, .8)), (-.9, -.1, .1), (0, 1, 0), .5)
    p.cloth({'C': [(0, .30, 1.20), (0, .42, .88), (0, .50, .55), (0, .60, .24)], 'L1': [(.36, .22, 1.24), (.50, .16, .92), (.54, .14, .58), (.54, .18, .26)], 'L2': [(.54, .02, 1.40), (.56, -.26, 1.10), (.48, -.40, .78), (.44, -.46, .44)], 'L3': [(.42, -.22, 1.64), (.12, -.46, 1.42), (-.06, -.54, 1.06), (-.06, -.58, .68)], 'R1': [(-.20, .30, 1.20), (-.27, .40, .88), (-.30, .48, .56), (-.28, .60, .24)], 'R2': [(-.34, .24, 1.24), (-.44, .30, .92), (-.46, .38, .60), (-.42, .50, .30)], 'R3': [(-.46, .12, 1.20), (-.56, .16, .84), (-.58, .22, .50), (-.52, .34, .20)]}, (0, .14, 0)); p.feel([(.35, .6, -.4), (.5, 1.4, -.8)], [(-.35, .6, -.4), (-.5, 1.4, -.8)])
def C_stab(p):
    p.move(0, 0, .26); p.bend('hips', 2, 0, 8); p.spine(2, 0, 26); p.look((0, -1, -.35)); p.skirt(.72, .24, (0, .05))
    p.arm8(1, [(18, .55, .80), (10, .95, .74), (6, 1.35, .56), (4, 1.65, .44)]); p.arm8(2, [(-26, .52, .70), (-20, .92, .50), (-13, 1.32, .34), (-9, 1.62, .26)]); pillars(p, .74, but=(1, 2))
    c = np.array(p.head('upperarm_R')); ax = unit(A([.10, -1, -.16])); h = c + A([-.20, -.42, -.22]); p.spear(h + ax * .34, ax, (0, 0, 1)); Q.grip(p, 'R', -.34, h + A([-1., .2, .15])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.26, .10, -.46]), c + A([.5, .5, -.2]), (.3, -.3, -.9), (1, 0, 0), .3)
    p.cloth(HALF, (0, .05, 0)); p.feel([(.6, .6, -.3), (1.2, 1.1, -.6)], [(-.6, .6, -.3), (-1.2, 1.1, -.6)])
def C_rip(p):
    p.move(0, .08, .30); p.bend('hips', -6, 0, -6); p.spine(-6, 0, -14); p.look((0, -1, -.45)); p.skirt(.74, .24, (0, -.10))
    p.arm8(1, [(24, .58, .84), (20, 1.02, .84), (12, 1.30, 1.10)], (.5, .13, 'up')); p.arm8(8, [(60, .58, .82), (56, 1.02, .74), (44, 1.36, .92)], (.5, .13, 'up')); p.arm8(2, [(-26, .58, .84), (-32, 1.02, .80), (-24, 1.34, 1.00)], (.5, .13, 'up')); pillars(p, .74, but=(1, 2, 8))
    c = np.array(p.head('upperarm_R')); g = c + A([-.44, -.14, -.16]); p.spear(g, unit(A([-.04, .06, 1])), (0, -1, 0)); Q.grip(p, 'R', 0, g + A([-.4, .7, -.2])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.16, -.26, .34]), c + A([.6, .1, -.2]), (-.10, .10, 1), (0, 1, 0), .62)
    p.cloth({'C': [(0, .28, 1.20), (0, .42, .90), (0, .56, .60), (0, .66, .30)], '1': [(.28, .28, 1.22), (.46, .42, .94), (.60, .50, .66), (.70, .50, .38)], '2': [(.50, .20, 1.38), (.80, .22, 1.22), (1.02, .14, 1.02), (1.14, -.04, .80)], '3': [(.60, .08, 1.62), (.94, .06, 1.72), (1.22, -.10, 1.84), (1.40, -.40, 1.94)]}, (0, -.1, 0)); p.feel([(.6, .4, -.2), (1.2, .4, -.4)], [(-.6, .4, -.2), (-1.2, .4, -.4)])
def C_burst(p):
    p.move(0, 0, .44); p.bend('hips', -5); p.spine(-10); p.look((0, -1, -.4)); p.skirt(.95, .34, (0, 0), 0, .08)
    p.arm8(7, [(110, .60, .92), (106, 1.0, 1.00), (112, 1.28, 1.34), (118, 1.24, 1.70)]); p.arm8(4, [(-112, .60, .90), (-106, 1.02, .94), (-100, 1.34, 1.22), (-106, 1.40, 1.55)]); p.arm8(8, [(66, .62, .84), (70, 1.05, .74), (62, 1.45, .92), (56, 1.55, 1.20)]); p.arm8(3, [(-68, .62, .84), (-62, 1.05, .70), (-70, 1.45, .80), (-78, 1.60, 1.05)]); pillars(p, .84, but=(3, 4, 7, 8))
    c = np.array(p.head('upperarm_R')); g = c + A([-.48, -.18, .02]); p.spear(g, unit(A([-.20, -.06, 1])), (0, -1, 0)); Q.grip(p, 'R', 0, g + A([-.2, .6, -.5])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.48, -.20, -.06]), c + A([.3, .6, -.4]), (.8, -.45, .3), (0, .2, 1), .08)
    p.cloth({'C': [(0, .36, 1.24), (0, .70, 1.04), (0, 1.02, .88), (0, 1.32, .76)], 'L1': [(.36, .36, 1.28), (.70, .62, 1.10), (1.04, .84, .98), (1.36, 1.02, .90)], 'L2': [(.56, .20, 1.50), (.96, .30, 1.50), (1.34, .36, 1.54), (1.72, .38, 1.64)], 'L3': [(.60, .04, 1.72), (.94, .00, 1.98), (1.24, -.10, 2.26), (1.50, -.28, 2.58)], 'R1': [(-.34, .38, 1.26), (-.64, .70, 1.06), (-.92, 1.00, .92), (-1.20, 1.28, .82)], 'R2': [(-.56, .22, 1.44), (-.96, .38, 1.34), (-1.34, .52, 1.26), (-1.72, .62, 1.22)], 'R3': [(-.64, .04, 1.62), (-1.04, .02, 1.66), (-1.44, -.08, 1.72), (-1.82, -.26, 1.82)]}); p.feel([(.8, .5, .1), (1.7, .7, .3)], [(-.8, .5, .1), (-1.7, .7, .3)])
def C_ink(p):
    p.move(0, 0, .16); p.bend('hips', 6, 0, 10); p.spine(10, 0, 30); p.look((0, -1, -.5)); p.skirt(.84, .18, (0, .12), mod=lambda b: (.76, 0) if b == 0 else (.86, 0) if b == -315 else (1, 0))
    for i, q, c in ((1, [(20, .62, .56), (15, 1.05, .22), (11, 1.50, .05)], None), (2, [(-24, .62, .56), (-26, 1.05, .22), (-24, 1.5, .05)], None), (8, [(58, .62, .54), (48, 1.05, .20), (42, 1.5, .05)], None), (3, [(-62, .62, .54), (-56, 1.05, .20), (-52, 1.5, .05)], None)): p.arm8(i, q, c)
    pillars(p, .78, but=(1, 2, 3, 8)); c = np.array(p.head('neck')); ax = unit(A([.10, -.30, -1])); g = c + A([.10, -.56, .06]); g[2] = 1.39 * -ax[2] - .20; p.spear(g, ax, (0, -1, 0)); Q.grip(p, 'R', -.22, g + A([-.7, .1, .2])); c = np.array(p.head('upperarm_L')); p.hand('L', c + A([.34, -.22, -.34]), c + A([.5, .5, -.1]), (.5, -.5, -.7), (0, -.6, .8), .1)
    p.cloth({'C': HALF['C'], '1': [(.32, .32, 1.28), (.58, .52, 1.08), (.84, .70, .92), (1.10, .84, .80)], '2': [(.52, .22, 1.44), (.88, .30, 1.38), (1.20, .32, 1.34), (1.50, .30, 1.32)], '3': [(.60, .10, 1.66), (.94, .20, 1.82), (1.26, .24, 2.02), (1.52, .20, 2.26)]}); p.feel([(.7, .5, -.1), (1.5, .8, -.2)], [(-.7, .5, -.1), (-1.5, .8, -.2)])
def C_dark(p):
    p.move(0, 0, .50); p.bend('hips', 2); p.spine(-2); p.look((0, -1, -.5)); p.skirt(1.00, .26, (0, 0), 0, .03); pillars(p, 1.0, curl=.55)
    c = np.array(p.head('upperarm_R')); g = c + A([-.22, -.20, .38]); p.spear(g, unit(A([-.10, -.02, 1])), (0, -1, 0)); Q.grip(p, 'R', -.02, g + A([-.7, .3, -.5])); p.hand('L', p.at((.12, -.22, 1.20)), p.at((.55, -.1, .9)), (-.9, -.1, .1), (0, 1, 0), .5)
    p.cloth({'C': [(0, .34, 1.20), (0, .50, .88), (0, .66, .58), (0, .84, .30)], 'L1': [(.32, .30, 1.22), (.48, .44, .90), (.58, .56, .58), (.66, .70, .28)], 'L2': [(.54, .10, 1.36), (.70, .10, 1.02), (.80, .12, .68), (.90, .14, .34)], 'L3': [(.54, -.08, 1.50), (.66, -.22, 1.16), (.74, -.32, .80), (.82, -.40, .42)], 'R1': [(-.32, .32, 1.22), (-.52, .46, .90), (-.66, .56, .58), (-.80, .66, .30)], 'R2': [(-.56, .08, 1.38), (-.78, .00, 1.06), (-.88, -.08, .72), (-.94, -.18, .40)], 'R3': [(-.48, -.18, 1.56), (-.46, -.44, 1.26), (-.38, -.62, .92), (-.28, -.76, .56)]}); p.feel([(.7, .6, -.4), (1.5, 1., -.9)], [(-.7, .6, -.4), (-1.5, 1., -.9)])
MOMENTS = ['glide', 'stab', 'rip', 'burst', 'ink', 'dark']; CLIPS = {f'{d}_{m}': globals()[f'{d}_{m}'] for d in 'ABC' for m in MOMENTS}
def make(rig, o):
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    rig.animation_data_clear(); rig.animation_data_create()
    for n, f in CLIPS.items():
        p = Story(rig, o); f(p); a = bpy.data.actions.new(n); a.use_fake_user = True; rig.animation_data.action = a
        for t in (1, 21, 41):      # a still: the same pose all the way, the scene looks at the middle
            for b in rig.pose.bones: b.rotation_quaternion = p.q.get(b.name, Quaternion()); b.location = p.loc.get(b.name, (0, 0, 0)); b.keyframe_insert('rotation_quaternion', frame=t); b.keyframe_insert('location', frame=t)
        rig.animation_data.action = None
    for b in rig.pose.bones: b.matrix_basis.identity()
def check(rig, o, names):
    for n in names:
        p = Story(rig, o); CLIPS[n](p); P = p.mesh(); T = {g: p.tree(g, P=P) for g in groups(o)}; pr = [('cloak', 'body'), ('cloak', 'tent'), ('cloak', 'skirt'), ('cloak', 'rock'), ('rock', 'body'), ('rock', 'tent'), ('rock', 'skirt'), ('skirt', 'tent'), ('cloak', 'crown'), ('rock', 'crown')]
        x = {f'{a}/{b}': len(T[a].overlap(T[b])) for a, b in pr}; z = {g: round(min(P[i][2] for f in groups(o)[g] for i in f), 2) for g in ('cloak', 'skirt', 'tent')}; t = p.tip(); M = p.M['trident']; far = {q: round(float((((p.M['hand_' + q] @ p.b['hand_' + q].matrix_local.inverted()) @ V3(H.GRIP * A([1 if q == 'R' else -1, 1, 1])) - M.to_translation()).cross((M.to_3x3() @ Vector((0, 1, 0))).normalized())).length), 2) for q in 'RL'}; print(f'{n:8s}', 'hand to shaft', far, {k: v for k, v in x.items() if v}, 'lowest', z, 'prong tip in game units', [round(80 * v) for v in t], 'top', round(P[:, 2].max(), 2))
if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]; rig, o = bpy.data.objects['HadalRig'], bpy.data.objects['Hadal']; rig.animation_data_clear()
    if a[0] == 'look':
        import hadal_view as V
        views = [tuple(map(float, v.split(','))) for v in a[3].split(';')]; size = int(a[4]) if len(a) > 4 else 400; rows = []
        for n in a[2].split(','):
            p = Story(rig, o); CLIPS[n](p); p.mesh(); V.shots(a[1], views, size, 'BLENDER_EEVEE', cols=len(views)); im = bpy.data.images.load(a[1], check_existing=False); w, h = im.size; q = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(q); rows.append(q.reshape(h, w, 4)); bpy.data.images.remove(im)
        k = int(a[5]) if len(a) > 5 else 1; V.save(a[1], np.concatenate([np.concatenate(rows[i:i + k], 1) for i in range(0, len(rows), k)][::-1], 0))
    elif a[0] == 'check': check(rig, o, a[1].split(',') if len(a) > 1 else list(CLIPS))
    elif a[0] == 'save':
        out = os.path.abspath(a[1]); assert os.path.basename(out) == 'story.blend', 'only story.blend'; make(rig, o); bpy.ops.wm.save_as_mainfile(filepath=out, copy=True); print('saved', out, len(bpy.data.actions), 'actions')
