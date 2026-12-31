"""hadal_poses.py - poses of Hadal as clips: they prove the rig and dress the review pictures. The real animations come later.
Chains are posed by giving them the line they should lie on; arms by where the hand goes (two-bone reach). Each clip eases rest > pose > rest over 40 frames."""
import bpy, numpy as np, hadal_parts as H, hadal_sdf as S
from mathutils import Vector, Quaternion, Matrix
from hadal_sdf import unit, A
from hadal_parts import sm
TAU = 2 * np.pi; V3 = lambda a: Vector(tuple(map(float, a)))
class Pose:
    def __init__(s, rig): s.rig = rig; s.b = rig.data.bones; s.names = [b.name for b in s.b]; s.q = {}; s.loc = {}; s.M = {}; s.solve()
    def solve(s, only=None):
        for b in s.b:
            L = b.matrix_local if b.parent is None else b.parent.matrix_local.inverted() @ b.matrix_local; B = Matrix.LocRotScale(V3(s.loc.get(b.name, (0, 0, 0))), s.q.get(b.name, Quaternion()), None); s.M[b.name] = (L if b.parent is None else s.M[b.parent.name] @ L) @ B
    def base(s, n): b = s.b[n]; return s.M[b.parent.name] @ (b.parent.matrix_local.inverted() @ b.matrix_local) if b.parent else b.matrix_local.copy()
    def head(s, n): return s.M[n].translation.copy()
    def tail(s, n): return s.M[n] @ Vector((0, s.b[n].length, 0))
    def turn(s, n, axis, deg):
        """Turn a bone about a world axis, on top of what it has."""
        R = s.base(n).to_quaternion(); w = Quaternion(V3(axis).normalized(), np.radians(deg)); s.q[n] = R.inverted() @ w @ R @ s.q.get(n, Quaternion()); s.solve()
    def aim(s, n, d, up=None):
        """Point a bone along d with the shortest turn; up steers its local Z."""
        R = s.base(n).to_quaternion(); cur = R @ Vector((0, 1, 0)); d = V3(d).normalized(); q = cur.rotation_difference(d) @ R
        if up is not None: z = q @ Vector((0, 0, 1)); u = V3(up); u = (u - d * u.dot(d)).normalized(); z = (z - d * z.dot(d)).normalized(); q = Quaternion(d, np.arctan2(d.dot(z.cross(u)), z.dot(u))) @ q
        s.q[n] = R.inverted() @ q; s.solve()
    def line(s, names, pts, up=None):
        """Lay a chain along a curve: each joint sits at the bone's own length along it."""
        C = H.even(A(pts), 200); at = 0
        for j, n in enumerate(names):
            h, L = np.array(s.head(n)), s.b[n].length; d = np.linalg.norm(C[at:] - h, axis=1); k = np.nonzero(d >= L)[0]; t = at + (k[0] if len(k) else len(d) - 1); s.aim(n, C[t] - h if len(k) or d[-1] > .4 * L else C[-1] - C[-12], up[j] if isinstance(up, np.ndarray) and up.ndim == 2 else up); at = min(t, 190)
    def reach(s, side, hand, pole, palm=None, fingers=0., point=None):
        """Put the wrist at a point, elbow toward pole."""
        u, f, t, h = [x + side for x in ('upperarm_', 'forearm_', 'forearm_twist_', 'hand_')]; a = np.array(s.head(u)); w = A(hand); l1, l2 = s.b[u].length, s.b[f].length + s.b[t].length; d = w - a; D = min(np.linalg.norm(d), (l1 + l2) * .995); d = unit(d); w = a + d * D; x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); p = A(pole) - a; p = unit(p - d * (p @ d)); e = a + d * x + p * np.sqrt(max(l1 * l1 - x * x, 0)); s.aim(u, e - a); s.aim(f, w - e); s.aim(t, w - e)
        if point is not None:
            s.aim(h, point, palm); R = s.base(t).to_quaternion(); q = s.M[h].to_quaternion(); ax = V3(w - e).normalized(); loc = (s.M[t].to_quaternion() @ s.b[t].matrix_local.to_quaternion().inverted() @ s.b[h].matrix_local.to_quaternion()).inverted() @ q; tw = 2 * np.arctan2(loc.y, loc.w); tw = (tw + np.pi) % TAU - np.pi; s.turn(t, ax, np.degrees(tw) * .55); s.aim(h, point, palm)
        if fingers: s.fist(side, fingers)
    def fist(s, side, k):
        m = 1 if side == 'L' else -1; hd = s.M['hand_' + side] @ s.b['hand_' + side].matrix_local.inverted(); ax = hd.to_quaternion() @ V3(np.cross(S.HAND, np.array([.75, -.1, .5])) * A([1, m, m]) * 1.)
        for i in '123':
            for c, d in (('a', 78), ('b', 82)): s.turn(f'finger{i}_{c}_{side}', ax, d * k * m)
        s.turn(f'thumb_a_{side}', ax, 28 * k * m); s.turn(f'thumb_b_{side}', ax, 50 * k * m)
def tent(i, c): return [f'tent_{i}_{q}' for q in 'abcde'[:c]]
def around(a, r, z): return A([r * np.sin(a), -r * np.cos(a), z])
def cloak(p, F):
    """F(k) -> four points after the shoulder on his left side (k 0 middle, 1..3 outward), or a dict with every rib. The ribs also roll with the cloth, so it never turns inside out."""
    G = {}
    for n in H.ORDER: k = 0 if n == 'C' else int(n[1]); m = A([-1 if n[0] == 'R' else 1, 1, 1]); G[n] = H.even(np.array([np.array(p.head(f'cloak_{n}_a'))] + ([A(x) for x in F[n]] if isinstance(F, dict) else [A(x) * m for x in F(k)])), 5)
    up = H.inside({n: G[n].copy() for n in G})
    for n in H.ORDER: p.line([f'cloak_{n}_{q}' for q in 'abcd'], list(G[n]), up[n])
def trident(p, at, axis, face=(0, -1, 0)):
    """Shaft through a point, prongs toward axis."""
    p.aim('trident', axis, face); b = p.b['trident']; d = V3(at) - p.head('trident'); p.loc['trident'] = tuple(np.array(p.loc.get('trident', (0, 0, 0))) + np.array(b.matrix_local.to_quaternion().inverted() @ d)); p.solve()
def body(p, lean=0, side=0, twist=0, head=0):
    for n, k in (('spine_1', .3), ('spine_2', .35), ('chest', .35)): p.turn(n, (1, 0, 0), lean * k); p.turn(n, (0, 1, 0), side * k); p.turn(n, (0, 0, 1), twist * k)
    p.turn('neck', (1, 0, 0), head * .4); p.turn('head', (1, 0, 0), head * .6)
FLARE = {0: [(0, .32, 1.22), (0, .56, .95), (0, .80, .76), (0, 1.02, .66)], 1: [(.34, .34, 1.28), (.60, .56, 1.08), (.86, .74, .93), (1.08, .88, .86)], 2: [(.56, .26, 1.45), (.92, .38, 1.42), (1.25, .46, 1.43), (1.54, .50, 1.48)], 3: [(.60, .10, 1.68), (.95, .20, 1.90), (1.26, .28, 2.18), (1.42, .30, 2.56)]}
HALF = {0: [(0, .27, 1.20), (0, .46, .88), (0, .70, .70), (0, .93, .56)], 1: [(.26, .29, 1.22), (.46, .50, .95), (.66, .68, .74), (.88, .82, .62)], 2: [(.48, .22, 1.37), (.80, .30, 1.25), (1.08, .32, 1.15), (1.34, .28, 1.14)], 3: [(.57, .13, 1.66), (.88, .24, 1.84), (1.15, .30, 2.10), (1.28, .26, 2.46)]}
# closed: the two wings wrap over each other, the outer rib across the chest to the other shoulder, the next one down the middle; his left lies on top
FOLD = {0: [(0, .36, 1.19), (0, .52, .86), (0, .60, .52), (0, .66, .20)], 1: [(.50, .16, 1.33), (.68, -.10, 1.00), (.52, -.40, .68), (.26, -.62, .38)], 2: [(.56, -.10, 1.46), (.40, -.50, 1.08), (.08, -.62, .72), (-.12, -.68, .40)], 3: [(.42, -.13, 1.71), (.18, -.52, 1.49), (-.24, -.60, 1.22), (-.48, -.50, 1.00)]}
def wrap(): return {n: [A(x) * A([-1 if n[0] == 'R' else 1, .80 if n[0] == 'R' and x[1] < 0 else 1.07 if x[1] < 0 else 1, 1]) for x in FOLD[0 if n == 'C' else int(n[1])]] for n in H.ORDER}
def stand(p):
    body(p, 4, 0, 0, 6); p.aim('clavicle_L', (.9, -.05, .12)); p.reach('L', (.62, -.32, 1.12), (.95, .12, 1.1), (1, -.2, .5), .35, (.55, -.75, -.10)); trident(p, (-.52, -.30, 1.10), (-.06, .02, 1.)); grip(p, 'R', .02, (-.9, .4, .9)); cloak(p, lambda k: HALF[k])
def grip(p, side, t, pole, k=.80):
    """Close a hand round the shaft at t metres from its grip point."""
    M = p.M['trident']; y = M.to_quaternion() @ Vector((0, 1, 0)); c = np.array(M.translation + y * t); y = np.array(y); sh = np.array(p.head('upperarm_' + side)); d = c - sh; d = unit(d - y * (d @ y)); m = 1 if side == 'L' else -1; palm = -np.cross(y, d) * m; palm = palm if palm @ A([-m, 0, 0]) >= 0 else -palm; w = c - d * .075 - palm * .032; p.reach(side, w, pole, -palm, k, d)
def hang(p, wide, back):
    """Tentacles hang outside the drawn-in skirt; back sweeps everything behind him."""
    for i in range(8):
        a = np.radians(22.5 - 45 * i); h = np.array(p.head(f'tent_{i + 1}_a')); s = 1 if i % 2 else -1; e = around(a, 1, 0); t = around(a + np.pi / 2, 1, 0); q = [(.05, -.16, 0), (.16, -.28, .01), (.36, -.46, .04), (.54, -.68, .0), (.70, -.90, -.07), (.95, -1.02, -.02), (1.18, -1.02, .10), (1.34, -.92, .20)]
        p.line(tent(i + 1, 5), [h] + [h + e * r * wide + t * s * w + A([0, back * max(0, -z) ** 1.4, z * (1 - .12 * bool(back))]) for r, z, w in q], None); b = -np.radians(45 * i); g = np.array(p.head(f'skirt_{i + 1}_a')); p.line([f'skirt_{i + 1}_{c}' for c in 'abc'], [g] + [g + around(b, r * wide, z * (1 - .10 * bool(back))) + A([0, back * max(0, -z) ** 1.4, 0]) for r, z in ((.12, -.36), (.25, -.68), (.44, -.92))], None)
def flare(p):
    body(p, -10, 0, 0, -4); p.reach('L', (.70, -.28, 1.56), (.9, .1, 1.0), (0, .3, 1), 0, (.80, -.35, .45)); trident(p, (-.64, -.32, 1.50), (-.22, 0, 1.)); grip(p, 'R', 0, (-.9, .1, 1.0)); cloak(p, lambda k: FLARE[k])
    for s in 'LR': p.turn('crown_' + s, (0, 1, 0), 9 if s == 'L' else -9)
def fold(p):
    body(p, 12, 0, 0, 8); p.aim('clavicle_L', (.95, -.12, -.12)); p.aim('clavicle_R', (-.95, -.12, -.12)); p.reach('L', (.14, -.25, 1.10), (.30, .10, .5), (.2, -1, 0), .5, (-.7, -.35, .2)); trident(p, (-.12, -.22, 1.02), (.04, .02, 1)); grip(p, 'R', 0, (-.30, .10, .5)); hang(p, .62, 0); cloak(p, wrap())
def stab(p):
    p.loc['hips'] = (0, -.05, -.10); p.solve(); body(p, 20, 0, 18, -14); ax = unit([.10, -1, -.16]); trident(p, (-.20, -.42, 1.24), ax, (0, 0, 1)); grip(p, 'R', -.12, (-.9, -.25, .95)); grip(p, 'L', .32, (.8, -.1, .75)); cloak(p, lambda k: HALF[k])
def lift(p):
    p.loc['hips'] = (0, .35, 0); p.solve(); body(p, -6, 0, 0, 10)
    hang(p, 1.0, 0)
    p.reach('L', (.62, -.22, 1.32 + .3), (.8, .5, 1.3), (.6, 0, 1), .15, (.7, -.5, -.3)); trident(p, (-.58, -.24, 1.42), (-.05, 0, 1)); grip(p, 'R', 0, (-.9, .4, 1.1)); cloak(p, lambda k: [A(x) + A([0, 0, .30]) for x in HALF[k]])
def curl(p):
    stand(p); p.q = {k: v for k, v in p.q.items() if not k.startswith('cloak')}; p.solve(); cloak(p, lambda k: FLARE[k])
    for i in range(8):
        a = np.radians(22.5 - 45 * i); h = np.array(p.head(f'tent_{i + 1}_a')); sp = [(.05, -.17), (.26, -.40), (.56, -.52), (.88, -.44), (1.06, -.16), (.98, .10), (.78, .16), (.66, .06)]; k = 1 - .42 * sm(.2, -.6, np.cos(a)); t = around(a + np.pi / 2, 1, 0); w = .10 if i % 2 else -.08; p.line(tent(i + 1, 5), [h] + [h + around(a, r * k, z - .05 * (i % 3) - .42 * sm(.1, -.6, np.cos(a)) * min(1, j / 3)) + t * w * np.sin(j * .9) for j, (r, z) in enumerate(sp)], None)
def run(p):
    body(p, 24, 0, 0, -16); p.reach('L', (.44, -.10, 1.02), (.9, .1, 1.2), (1, 0, .3), .6, (.25, .1, -1)); trident(p, (-.42, -.16, 1.04), unit([-.05, -.86, .42]), (0, 0, 1)); grip(p, 'R', 0, (-.7, .6, 1.3))
    hang(p, .92, .62)
    cloak(p, lambda k: {0: [(0, .46, 1.31), (0, .80, 1.07), (0, 1.12, .82), (0, 1.40, .60)], 1: [(.24, .43, 1.32), (.40, .76, 1.09), (.52, 1.08, .86), (.60, 1.36, .66)], 2: [(.40, .34, 1.35), (.62, .62, 1.16), (.80, .90, .97), (.92, 1.16, .80)], 3: [(.52, .20, 1.44), (.80, .42, 1.34), (1.02, .68, 1.24), (1.18, .96, 1.18)]}[k])
def picture(p):
    """The swimming lunge of the picture, seen from the front: head to the upper left, his left arm reaching across, right fist low, everything trailing down to the right."""
    p.loc['hips'] = (0, 0, .25); p.solve(); p.turn('hips', (0, 1, 0), -38); p.turn('hips', (1, 0, 0), 16); body(p, 14, -6, -6, 0); p.turn('neck', (0, 1, 0), 14); p.turn('head', (0, 1, 0), 18); p.turn('head', (1, 0, 0), -16); p.turn('head', (0, 0, 1), 16)
    p.aim('clavicle_L', (.95, -.25, .10)); s = np.array(p.head('upperarm_L')); p.reach('L', s + A([.55, -.20, -.08]), s + A([.3, .2, .5]), (0, -.4, 1), .12, unit([.85, -.45, -.30])); s = np.array(p.head('upperarm_R')); p.reach('R', s + A([.10, -.30, -.42]), s + A([-.6, 0, -.3]), (-.6, -.8, .2), 1., unit([.25, -.6, -.75])); p.loc['trident'] = (0, 0, -9); p.solve()
    for i in range(8):
        h = np.array(p.head(f'tent_{i + 1}_a')); m = 1 if i % 2 else -1; e, y = [(-26, -.50), (-46, -.62), (-66, -.58), (-88, -.36), (-60, .25), (-20, .30), (12, -.05), (-8, -.36)][i]; e = np.radians(e); d = A([np.cos(e), 0, np.sin(e)]); n = A([-np.sin(e), 0, np.cos(e)]); q = lambda r, w, k: h + d * r + n * w * m + A([0, y * k, 0]); p.line(tent(i + 1, 5), [h, q(.10, .01, .15), q(.26, .05, .50), q(.54, .13, .90), q(.84, .04, 1.), q(1.12, -.09, .95), q(1.40, -.04, .85), q(1.58, .14, .75), q(1.52, .32, .70)], None)
        b = -np.radians(45 * i); g = np.array(p.head(f'skirt_{i + 1}_a')); k, f = np.sin(b), np.cos(b); w = A([.40 + .80 * k, -.16 * f + .06, -.56 + .50 * k]); p.line([f'skirt_{i + 1}_{q}' for q in 'abc'], [g, g + w * .36, g + w * .80 + A([0, -.05 * f, -.03]), g + w * 1.30 + A([0, 0, -.04])], None)
    c = np.array(p.head('chest')) + A([-.06, .05, .18]); W = {'C': [(.10, .32, -.08), (.22, .60, -.18), (.34, .85, -.28), (.46, 1.05, -.36)], 'L1': [(.34, .26, .05), (.62, .46, .06), (.88, .62, .05), (1.00, .75, .02)], 'L2': [(.52, .20, .20), (.88, .32, .34), (1.12, .42, .38), (1.30, .50, .34)], 'L3': [(.52, .12, .34), (.86, .22, .62), (1.20, .30, .78), (1.52, .32, 1.04)], 'R1': [(-.22, .28, -.02), (-.42, .48, -.12), (-.60, .64, -.22), (-.76, .78, -.32)], 'R2': [(-.44, .18, .10), (-.76, .28, .06), (-1.06, .36, 0), (-1.32, .40, -.08)], 'R3': [(-.48, .08, .26), (-.82, .14, .38), (-1.14, .18, .58), (-1.28, .16, .96)]}
    cloak(p, {n: [c + A(x) for x in q] for n, q in W.items()})
CLIPS = [('pose_stand', stand), ('pose_picture', picture), ('test_flare', flare), ('test_fold', fold), ('test_stab', stab), ('test_lift', lift), ('test_curl', curl), ('test_run', run)]
def make(rig, K):
    rig.animation_data_create()
    for name, f in CLIPS:
        p = Pose(rig); f(p); a = bpy.data.actions.new(name); a.use_fake_user = True; rig.animation_data.action = a
        for t, on in ((1, 0), (21, 1), (41, 0)):
            for b in rig.pose.bones:
                n = b.name; moved = n in p.q or n in p.loc
                if not moved: continue
                b.rotation_quaternion = p.q.get(n, Quaternion()) if on else Quaternion(); b.location = p.loc.get(n, (0, 0, 0)) if on else (0, 0, 0); b.keyframe_insert('rotation_quaternion', frame=t); b.keyframe_insert('location', frame=t)
        if not a.fcurves if hasattr(a, 'fcurves') else False: raise RuntimeError(name)
        for b in rig.pose.bones: b.matrix_basis.identity()
    rig.animation_data.action = None
