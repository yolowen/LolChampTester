"""hadal_anim.py - Hadal's real animations, first batch: idle, glide, stab, rip. Opens hadal.blend, never saves it.
  body:  blender -b hadal.blend --python scripts/hadal_anim.py -- body out.png stab 0,.06,.12 "az,el,dist,height;..." [size]     body, arms, trident only (quick)
  look:  ... -- look out.png stab 0,.06,.12 "views" [size]      the finished clip, cloth and all
  check: ... -- check [names]      jumps, hands on the shaft, crossings, sliding feet, closed loops
  save:  ... -- save review/hadal_moves/anim.blend     then: blender -b anim.blend --python scripts/export_hadal_glb.py -- --out review/hadal_moves/anim.glb --fps 60
How it works: every clip has channels (numbers over time, each with its own keys, so hips, chest, shoulder and trident can go off one after another). They place body, trident and hands anew in every frame, so the hands
never leave the shaft. Cloak, mantle, tentacles and filaments have key shapes (made with the helpers of the stills) and chase them on damped springs, root first, tip last, with bones of fixed length, ground and body in the way.
Baked at 60 keys a second: at 30 the stab's arc would be three straight cuts and the hands would leave the shaft between keys. He faces -Y, x is his left, metres of the model (game scale 0.8: 80 units = 1 m)."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, os, time, hashlib, numpy as np, hadal_parts as H, hadal_poses as Q, hadal_story_poses as T
from mathutils import Vector, Quaternion, Matrix
from hadal_sdf import unit, A
from hadal_parts import sm
V3, around, TAU, FPS = Q.V3, Q.around, 2 * np.pi, 60; SPEED = 335 / 80      # metres of the model a second
X3, Y3, Z3 = (1, 0, 0), (0, 1, 0), (0, 0, 1)
# ---------------------------------------------------------------- channels
def ch(*keys, loop=None):
    """Numbers over time. key = (time, value, how): 'a' passes through, 'f' rests, 'h' hits (arrives at full speed, stops dead), 'g' goes off at full speed from rest. loop = length of a loop."""
    t = A([k[0] for k in keys], float); v = np.stack([np.atleast_1d(A(k[1], float)) for k in keys]); how = [k[2] if len(k) > 2 else 'a' for k in keys]; n = len(t); s = np.diff(v, axis=0) / np.diff(t)[:, None] if n > 1 else None; mi, mo = np.zeros_like(v), np.zeros_like(v)
    for i in range(n):
        if n == 1 or how[i] == 'f': continue
        if how[i] == 'h': mi[i] = s[i - 1] * 1.7
        elif how[i] == 'g': mo[i] = s[i] * 2.0
        elif 0 < i < n - 1: mi[i] = mo[i] = np.where(s[i - 1] * s[i] > 0, (v[i + 1] - v[i - 1]) / (t[i + 1] - t[i - 1]), 0)
    def f(x):
        if n == 1: return v[0]
        x = min(max(x, t[0]), t[-1]); i = min(np.searchsorted(t, x, 'right') - 1, n - 2); d = t[i + 1] - t[i]; u = (x - t[i]) / d; return v[i] * (2 * u ** 3 - 3 * u * u + 1) + mo[i] * d * (u ** 3 - 2 * u * u + u) + v[i + 1] * (3 * u * u - 2 * u ** 3) + mi[i + 1] * d * (u ** 3 - u * u)
    return f
def pol(v): v = A(v, float); r = np.linalg.norm(v); return A([np.degrees(np.arctan2(v[0], -v[1])), np.degrees(np.arcsin(v[2] / r)), r])      # direction as (degrees from the front, up, length), his left positive
def vec(p): a, e = np.radians(p[0]), np.radians(p[1]); return A([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)]) * (p[2] if len(p) > 2 else 1)
def wave(t, T0, ph=0): return np.sin(TAU * (t / T0 + ph))
# ---------------------------------------------------------------- the body
class Body(T.Story):
    """Story with quick turns: only the turned bone and what hangs on it is worked out again."""
    def __init__(s, rig, o):
        s.kids = {}; s.L = {}
        for b in rig.data.bones: s.L[b.name] = b.matrix_local.copy() if b.parent is None else b.parent.matrix_local.inverted() @ b.matrix_local; s.kids[b.name] = [c.name for c in b.children_recursive]
        s.par = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}; s.sgn = {}; s.tw = {}; super().__init__(rig, o); BODY[:] = [s]
    def one(s, n): B = Matrix.LocRotScale(Vector(s.loc.get(n, (0, 0, 0))), s.q.get(n, Quaternion()), None); p = s.par[n]; s.M[n] = (s.L[n] if p is None else s.M[p] @ s.L[n]) @ B
    def sub(s, n):
        s.one(n)
        for c in s.kids[n]: s.one(c)
    def solve(s, only=None): [s.one(n) for n in s.names]
    def base(s, n): return s.M[s.par[n]] @ s.L[n] if s.par[n] else s.L[n].copy()
    def turn(s, n, axis, deg): R = s.base(n).to_quaternion(); w = Quaternion(Vector(tuple(map(float, axis))).normalized(), np.radians(deg)); s.q[n] = R.inverted() @ w @ R @ s.q.get(n, Quaternion()); s.sub(n)
    def aim(s, n, d, up=None):
        R = s.base(n).to_quaternion(); cur = R @ Vector((0, 1, 0)); d = V3(d).normalized(); q = cur.rotation_difference(d) @ R
        if up is not None: z = q @ Vector((0, 0, 1)); u = V3(up); u = (u - d * u.dot(d)).normalized(); z = (z - d * z.dot(d)).normalized(); q = Quaternion(d, np.arctan2(d.dot(z.cross(u)), z.dot(u))) @ q
        s.q[n] = R.inverted() @ q; s.sub(n)
    def reach(s, side, hand, pole, palm=None, fingers=0., point=None):
        """As in hadal_poses, but the forearm remembers how far it is turned, so it never snaps round."""
        u, f, t, h = [x + side for x in ('upperarm_', 'forearm_', 'forearm_twist_', 'hand_')]; a = A(s.head(u)); w = A(hand); l1, l2 = s.b[u].length, s.b[f].length + s.b[t].length; d = w - a; D = min(np.linalg.norm(d), (l1 + l2) * .995); d = unit(d); w = a + d * D; x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); q = A(pole) - a; q = unit(q - d * (q @ d)); e = a + d * x + q * np.sqrt(max(l1 * l1 - x * x, 0)); s.aim(u, e - a); s.aim(f, w - e); s.aim(t, w - e)
        s.aim(h, point, palm); g = s.M[h].to_quaternion(); ax = V3(w - e).normalized(); loc = (s.M[t].to_quaternion() @ s.b[t].matrix_local.to_quaternion().inverted() @ s.b[h].matrix_local.to_quaternion()).inverted() @ g; tw = np.degrees(2 * np.arctan2(loc.y, loc.w)); old = s.tw.get(side, 0); tw += 360 * np.round((old - tw) / 360); s.tw[side] = tw; s.turn(t, ax, tw * .55); s.aim(h, point, palm); s.fist(side, fingers)
    def clear(s): s.q = {}; s.loc = {}; s.solve()
    def shaft(s, side, t, away):
        """Where wrist, hand and palm go to hold the shaft at t (metres from its grip point). away: rough direction of the hand; the palm keeps its side from frame to frame."""
        M = s.M['trident']; y = A(M.to_quaternion() @ Vector((0, 1, 0))); c = A(M.translation) + y * t; d = c - A(s.head('upperarm_' + side)) + A(away); d = unit(d - y * (d @ y)); m = 1 if side == 'L' else -1; palm = -np.cross(y, d) * m; old = s.sgn.get(side)
        if side == 'R': pass      # thumb toward the prongs, always
        elif old is None: palm = palm if palm @ A([1, 0, 0]) <= 0 else -palm      # the forearm is hardly twisted
        else: palm = palm if palm @ old >= 0 else -palm
        s.sgn[side] = palm; return c - d * .075 - palm * .032, d, -palm
def twist(q, y=(0, 1, 0)):
    """Angle of a rotation about an axis, between -180 and 180 degrees."""
    a = np.degrees(2 * np.arctan2(q.x * y[0] + q.y * y[1] + q.z * y[2], q.w)); return (a + 180) % 360 - 180
def wrist(p, a, b, k):
    """Between two positions of the left hand on its forearm: twist and bend apart, and the twist through the middle, as a wrist does it."""
    C = p.b['hand_L'].matrix_local.to_quaternion().inverted() @ p.b['forearm_L'].matrix_local.to_quaternion(); a, b = C @ a, C @ b; ta, tb = twist(a), twist(b); tq = lambda d: Quaternion((0, 1, 0), np.radians(d)); sa, sb = a @ tq(-ta), b @ tq(-tb); return C.inverted() @ (sa.slerp(sb, k) @ tq(ta + (tb - ta) * k))
def spear(p, at, axis, roll):
    y = unit(axis); up = A([0, 0, 1.]) - y * y[2]; up = unit(up); side = np.cross(y, up); r = np.radians(roll); p.aim('trident', y, up * np.cos(r) + side * np.sin(r)); b = p.b['trident']; d = V3(at) - p.head('trident'); p.loc['trident'] = tuple(A(p.loc.get('trident', (0, 0, 0))) + A(b.matrix_local.to_quaternion().inverted() @ d)); p.sub('trident')
CHEST = ((.05, -.27, 1.47), A([-.67, -.42, .45]), A([-.38, .89, -.1]), A([.55, -.05, -.85]))      # the free hand closed in front of the breastbone, where the light arrives: place on the chest, way of the hand, palm, elbow (all as the chest stands at rest)
def place(p, c, t):
    """Body, trident and hands of clip c at time t."""
    g = lambda n: c[n](t); p.clear(); hp = g('hip') - A([0, 0, 1.]) * g('floor')[0]; p.loc['hips'] = tuple(p.b['hips'].matrix_local.to_quaternion().inverted() @ V3(hp)); p.sub('hips'); r = g('hips'); p.bend('hips', *r); sp = g('spine'); lag = 0 if c.get('loop') else .012 * sm(0, .05, t) * (1 - sm(c['length'] - .12, c['length'], t))
    for n, k, j in (('spine_1', .3, 0), ('spine_2', .35, 1), ('chest', .35, 2)): p.bend(n, *(c['spine'](t - lag * j) * k if not c.get('loop') else sp * k))
    p.look(vec(g('look')), 88); hd = g('head')
    if abs(hd).max() > .01: p.bend('head', *hd)
    for s, m in (('R', 1), ('L', -1)): f, u = g('clav' + s); p.turn('clavicle_' + s, Z3, f * m); p.turn('clavicle_' + s, tuple(p.F('chest').to_3x3() @ Vector((0, 1, 0))), u * m)
    cr = g('crown'); [p.turn('crown_' + s, tuple(p.F('head').to_3x3() @ Vector((0, 1, 0))), cr[0] * m) for s, m in (('L', 1), ('R', -1))]; [p.turn('crown_' + s, tuple(p.F('head').to_3x3() @ Vector((1, 0, 0))), -cr[1]) for s in 'LR']
    sR = A(p.head('upperarm_R')); ax = vec(g('axis')); tR = g('gripR')[0]; hold = sR + vec(g('handR')); spear(p, hold - ax * tR, ax, g('roll')[0]); w, d, pl = p.shaft('R', tR, g('awayR')); p.reach('R', w, w + vec(g('poleR')), pl, .80, d)
    sL = A(p.head('upperarm_L')); k = g('onL')[0]; st = g('stern')[0]; w = sL + vec(g('handL')); d = vec(g('pointL')); pl = vec(g('palmL'))
    pole = vec(g('poleL')); fL = float(g('fistL')[0])
    def toward(w, d, pl, pole, w2, d2, p2, pole2, k):
        """Left hand on its way from one hold to another: the wrist turns the short way, seen from the forearm."""
        if k >= 1: return w2, d2, p2, pole2
        rel3 = lambda w, d, pl, pole: (p.reach('L', w, w + pole, pl, 0, d), p.M['forearm_L'].to_quaternion().inverted() @ p.M['hand_L'].to_quaternion())[1]
        tw = p.tw.get('L', 0); a, b = rel3(w, d, pl, pole), rel3(w2, d2, p2, pole2); w = w * (1 - k) + w2 * k; pole = pole * (1 - k) + pole2 * k; rel3(w, d, pl, pole); B = (p.M['forearm_L'].to_quaternion() @ wrist(p, a, b, k)).to_matrix(); d, pl = A(B.col[1]), A(B.col[2]); p.tw['L'] = tw; [p.q.pop(n, None) for n in p.names if n.endswith('_L') and n.startswith(('finger', 'thumb'))]; p.sub('hand_L'); return w, d, pl, pole
    if st > 0: w, d, pl, pole = toward(w, d, pl, pole, p.at(CHEST[0]), *[A(p.F('chest').to_3x3() @ V3(x)) for x in CHEST[1:]], st)
    if k > 0: w, d, pl, pole = toward(w, d, pl, pole, *p.shaft('L', g('gripL')[0], g('awayL')), pole, k)
    else: p.sgn.pop('L', None)
    p.reach('L', w, w + pole, pl, fL * (1 - k) + .8 * k, d); p.short = {s: float(np.linalg.norm(A(p.head('hand_' + s)) - x)) for s, x in (('L', w),)}
    return p
# the Hunter's low stance: first pose of idle, start and end of every one-shot
S0 = dict(hip=(0, .06, -.30), hips=(26, 0, -8), spine=(24, 0, -14), look=(0, -3), head=(0, 0, 0), clavR=(-10, -1), clavL=(6, 0), crown=(0, 0), handR=pol((-.30, .04, -.46)), axis=(-160, 4), roll=(0,), gripR=(-.05,), awayR=(-.4, -.1, -.4), poleR=pol((-.5, .5, .3)),
          handL=pol((.14, -.40, -.32)), pointL=pol((.10, -.85, -.42)), palmL=pol((-.45, .1, -.9)), poleL=pol((.9, .3, .1)), fistL=(.22,), gripL=(-.60,), awayL=(0, -.2, -.2), onL=(0,), stern=(0,), floor=(0,))
def still(name):
    """Channel values of a picked still (hadal_story_poses.py), read from its own code: what yolowen chose is what the clip hits."""
    if name in STILL: return STILL[name]
    p = BODY[0]; p.clear(); p.tw = {}; p.sgn = {}; d = dict(clavR=(0, 0), clavL=(0, 0), crown=(0, 0), head=(0, 0, 0), awayR=(0, 0, 0), awayL=(0, 0, 0), stern=(0,), onL=(0,), floor=(0,)); keep = {}; g0 = Q.grip
    for n in ('arm8', 'skirt', 'cloth', 'feel'): setattr(p, n, lambda *a, **k: None)
    mv, bd, sp, lk, hd, se = [getattr(T.Story, n) for n in ('move', 'bend', 'spine', 'look', 'hand', 'spear')]
    def move(x, y, z): d['hip'] = (x, y, z); mv(p, x, y, z)
    def bend(n, lean=0, side=0, twist=0): d.update(hips=(lean, side, twist)) if n == 'hips' else None; bd(p, n, lean, side, twist)
    def spine(lean=0, side=0, twist=0): d['spine'] = (lean, side, twist); sp(p, lean, side, twist)
    def look(v, most=70): v = pol(v); d['look'] = (v[0], v[1]); lk(p, vec(v), most)
    def spear(at, axis, face=(0, -1, 0)):
        y = unit(A(axis)); up = unit(A([0, 0, 1.]) - y * y[2]); sd = np.cross(y, up); f = A(face); keep['at'] = A(at); keep['ax'] = y; q = pol(y); d['axis'] = (q[0], q[1]); d['roll'] = (float(np.degrees(np.arctan2(f @ sd, f @ up))),); se(p, at, axis, face)
    def grip(q, side, t, pole, k=.80):
        c = keep['at'] + keep['ax'] * t; h = c - A(p.head('upperarm_' + side))
        if side == 'R': d.update(gripR=(t,), handR=pol(h), poleR=pol(A(pole) - c))
        else: d.update(onL=(1,), gripL=(t,), poleL=pol(A(pole) - c))
    def hand(side, at, pole, point, palm=(0, 0, 1), k=.2): d.update({'hand' + side: pol(A(at) - A(p.head('upperarm_' + side))), 'pole' + side: pol(A(pole) - A(at)), 'point' + side: pol(A(point)), 'palm' + side: pol(A(palm)), 'fist' + side: (k,)})
    for n, x in dict(move=move, bend=bend, spine=spine, look=look, spear=spear, hand=hand).items(): setattr(p, n, x)
    Q.grip = grip
    try: getattr(T, name)(p)
    finally:
        Q.grip = g0
        for n in ('arm8', 'skirt', 'cloth', 'feel', 'move', 'bend', 'spine', 'look', 'spear', 'hand'): delattr(p, n)
    p.clear(); STILL[name] = {**S0, **d}; return STILL[name]
STILL = {}; BODY = []
def near(v, w):
    """Directions as angles: the way round that is nearest to the value before."""
    v = A(v, float).copy(); v[0] += 360 * np.round((w[0] - v[0]) / 360); return v
TURNS = ('axis', 'handR', 'handL', 'poleR', 'poleL', 'pointL', 'palmL', 'look')
def seq(length, *poses, begin=None, end=None, off={}, loop=False, **more):
    """A clip from whole poses: (time, pose or changes to the stance, how). off: channel -> seconds earlier (-) or later (+), so hips, chest, shoulder and trident go off one after another."""
    c = {}; b = {**S0, **(begin or {})}; e = {**S0, **(end or {})}; full = [{**S0, **q} for _, q, _ in poses]
    for n in S0:
        k = [(0, A(b[n], float), 'g' if poses and poses[0][2] == 'G' else 'f')]
        for (t, _, h), q in zip(poses, full): v = A(q[n], float); k.append((float(np.clip(t + off.get(n, 0), k[-1][0] + .008, length - .008)), near(v, k[-1][1]) if n in TURNS and n != 'look' else v, {'G': 'a'}.get(h, h)))
        v = A(e[n], float); k.append((length, near(v, k[-1][1]) if n in TURNS and n != 'look' else v, 'f')); c[n] = ch(*k)
    c.update(more, length=length, loop=loop, begin=begin, end=end); return c
def clip(length, loop=False, **k):
    """Channels of a clip: a list of keys (time, value, how), or one steady value; what is not named stays in the stance. One-shots begin and end in the stance by themselves."""
    c = {}
    for n, v in S0.items():
        w = k.pop(n, None)
        if w is None: c[n] = ch((0, v))
        elif callable(w): c[n] = w
        elif loop: c[n] = ch(*w) if isinstance(w, list) else ch((0, w))
        else:
            how = 'f'
            if w[0] == 'go': how = 'g'; w = w[1:]
            end = length
            if isinstance(w[-1], (int, float)): end = w[-1]; w = w[:-1]
            c[n] = ch((0, v, how), *w, (end, v, 'f'))
    c.update(k, length=length, loop=loop); return c
class Clips(dict):
    """Clips are made when they are first asked for (the stills are read off the skeleton)."""
    def __missing__(s, n): s[n] = DEF[n](); return s[n]
CL, DEF, KEYS, KEY, GOAL = Clips(), {}, {}, {}, {}
# ---------------------------------------------------------------- key shapes of cloak, mantle and arms, made with the helpers of the stills
CK = [[f'cloak_{n}_{q}' for q in 'abcd'] for n in H.ORDER]; SK = [[f'skirt_{i}_{q}' for q in 'abc'] for i in range(1, 9)]; TN = [Q.tent(i, 5) for i in range(1, 9)]; FL = [[f'filament_{s}_{q}' for q in 'ab'] for s in 'LR']; GR = {'cloak': (CK, 'chest'), 'skirt': (SK, 'hips'), 'tent': (TN, None), 'fil': (FL, 'hips')}
def joints(p, ch): return A([[A(p.head(n)) for n in c] + [A(p.tail(c[-1]))] for c in ch])
def frame(p, n): M = np.array(p.F(n)) if n else np.eye(4); return M[:3, :3], M[:3, 3]
def keys(p, want):
    """Makes the key shapes that are wanted, or reads them back if nothing they hang on has changed."""
    import inspect, pickle, tempfile
    for k in want:
        if k in KEY: continue
        if k[0] == '@': first(p, k[1:]); continue
        c, t, f = KEYS[k]; place(p, CL[c], t); p.laid = []; p.sk = None; src = repr([(n, [round(x, 5) for x in q]) for n, q in sorted(p.q.items())]) + repr(p.loc) + (inspect.getsource(f) if inspect.isfunction(f) else repr(f)) + ''.join(repr(globals()[n]) for n in ('ST', 'RI', 'SETTLE') if n in inspect.getsource(f)) + (inspect.getsource(getattr(T, f.still)) if hasattr(f, 'still') else '') + (inspect.getsource(trail) if 'trail' in inspect.getsource(f) else '') + str(os.path.getmtime(bpy.data.filepath)) + (repr(KEY['stand']['tent'].round(4)) if "KEY['stand']" in inspect.getsource(f) else ''); fn = os.path.join(tempfile.gettempdir(), 'hadal_key_' + hashlib.md5(src.encode()).hexdigest() + '.pkl')
        if os.path.exists(fn): KEY[k] = pickle.load(open(fn, 'rb')); continue
        t0 = time.time(); q0 = dict(p.q); f(p); d = {}
        for g, (chs, fr) in GR.items(): R, o = frame(p, fr); d[g] = (joints(p, chs) - o) @ R
        roll = []
        for i in range(8):      # how far the tip is rolled about its own length
            n = f'tent_{i + 1}_e'; have = p.M[n].to_quaternion(); v = p.tail(n) - p.head(n); q = p.q.pop(n); p.aim(n, v); e = have @ p.M[n].to_quaternion().inverted(); a = np.degrees(2 * np.arctan2(V3(A(v)).normalized().dot(Vector((e.x, e.y, e.z))), e.w)); roll.append((a + 180) % 360 - 180); p.q[n] = q; p.sub(n)
        d['roll'] = A(roll); d['fin'] = {s: p.q.get('shoulderfin_' + s, Quaternion()).copy() for s in 'LR'}; d['fin'] = {s: tuple(q) for s, q in d['fin'].items()}; print('key', k, f'{time.time() - t0:.1f} s', 'cost', round(p.cost()[0], 1), flush=True); KEY[k] = d; pickle.dump(d, open(fn, 'wb'))
# ---------------------------------------------------------------- follow-through
HZ = {'cloak': (9, 6.2, 4.8, 3.9), 'skirt': (9, 6.5, 5), 'tent': (13, 10, 8, 6.5, 6), 'fil': (4.5, 3.2)}; ZETA = {'cloak': .52, 'skirt': .55, 'tent': .70, 'fil': .55}; LAG = {'cloak': .012, 'skirt': .014, 'tent': .010, 'fil': .02}; FLOOR = {'cloak': [.05, .05, .07, .09, .13], 'skirt': [.08] * 4, 'tent': [.1, .1, .075, .055, .035, .03], 'fil': [.03] * 3}
def as_still(name):
    """Key shape: cloth, mantle, arms and feelers exactly as the picked still lays them, on the body as the clip has it."""
    def f(p):
        g0 = Q.grip; no = lambda *a, **k: None
        for n in ('move', 'bend', 'spine', 'look', 'spear', 'hand'): setattr(p, n, no)
        Q.grip = no
        try: getattr(T, name)(p)
        finally:
            Q.grip = g0; [delattr(p, n) for n in ('move', 'bend', 'spine', 'look', 'spear', 'hand')]
    f.still = name; return f
def lengths(p): return {g: A([[p.b[n].length for n in c] for c in chs]) for g, (chs, _) in GR.items()}
def fix(X, L, root, pin=None, n=14):
    """Brings chains back to their true lengths: first joint at the root, pinned joints (weight 1) where they are."""
    X = X.copy(); X[:, 0] = root; m = X.shape[1]; w = np.ones(X.shape[:2]); w[:, 0] = 0
    if pin is not None: w *= 1 - pin
    for _ in range(n if pin is not None else 0):
        for j in range(m - 1): d = X[:, j + 1] - X[:, j]; l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; s = w[:, j:j + 1] + w[:, j + 1:j + 2] + 1e-6; e = d / l * (l - L[:, j:j + 1]) / s; X[:, j] += w[:, j:j + 1] * e; X[:, j + 1] -= w[:, j + 1:j + 2] * e
        for j in range(m - 2, -1, -1): d = X[:, j + 1] - X[:, j]; l = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; s = w[:, j:j + 1] + w[:, j + 1:j + 2] + 1e-6; e = d / l * (l - L[:, j:j + 1]) / s; X[:, j] += w[:, j:j + 1] * e; X[:, j + 1] -= w[:, j + 1:j + 2] * e
    for j in range(m - 1): d = X[:, j + 1] - X[:, j]; X[:, j + 1] = X[:, j] + d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9) * L[:, j:j + 1]
    return X
BEND = {'cloak': 70, 'skirt': 60, 'tent': 75, 'fil': 80}
def supple(X, L, most, hold=None):
    """No joint bends further than `most` degrees: cloth and arms never fold back on themselves."""
    X = X.copy(); c = np.cos(np.radians(most)); q = np.sin(np.radians(most))
    for j in range(1, X.shape[1] - 1):
        a = X[:, j] - X[:, j - 1]; a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; d = X[:, j + 1] - X[:, j]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; k = (a * d).sum(1, keepdims=True); n = d - a * k; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; d = np.where(k < c, a * c + n * q, d); n = X[:, j] + d * L[:, j:j + 1]; X[:, j + 1] = n if hold is None else n + (X[:, j + 1] - n) * hold[:, None]
    return X
def soften(X, L, most, upto, n=60):
    """Spreads a sharp bend over the joints beside it (joints 1..upto are free, the ends stay): an arm has no knee."""
    X = X.copy()
    for _ in range(n):
        d = np.diff(X, axis=0); u = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9); a = np.degrees(np.arccos((u[1:] * u[:-1]).sum(1).clip(-1, 1))); q = np.zeros_like(X)
        if a[:upto].max() < most + .5: break
        for j in range(1, upto + 1):
            e = max(a[j - 1] - most, 0) / 90
            if e: m = (X[j - 1] + X[j + 1]) / 2 - X[j]; q[j] += m * e * .5; q[j - 1] -= m * e * .25 * (j > 1); q[j + 1] -= m * e * .25 * (j < upto)
        X += q
        for _ in range(4):
            for j in range(upto + 1): v = X[j + 1] - X[j]; l = np.linalg.norm(v) + 1e-9; w0, w1 = float(j > 0), float(j < upto); e = v / l * (l - L[j]) / (w0 + w1 + 1e-9); X[j] += e * w0; X[j + 1] -= e * w1
        X[1:upto + 1, 2] = np.maximum(X[1:upto + 1, 2], .075)
    return X
def turnto(X, Z, k, L, root):
    """From shape X toward shape Z by turning every bone, k = 0..1: nothing folds on the way."""
    d1, d2 = [np.diff(q, axis=1) for q in (X, Z)]; d1, d2 = [d / (np.linalg.norm(d, axis=2, keepdims=True) + 1e-9) for d in (d1, d2)]; w = np.arccos((d1 * d2).sum(2, keepdims=True).clip(-.9995, 1)); s = np.sin(w); d = np.where(s < 1e-3, d1 * (1 - k) + d2 * k, (np.sin((1 - k) * w) * d1 + np.sin(k * w) * d2) / np.maximum(s, 1e-3)); d /= np.linalg.norm(d, axis=2, keepdims=True) + 1e-9
    return np.concatenate([root[:, None], root[:, None] + np.cumsum(d * L[:, :, None], 1)], 1)
def ground(X, L, floor):
    """Bones that would dip under the ground lie along it instead, at their true length."""
    X = X.copy()
    for j in range(X.shape[1] - 1):
        d = X[:, j + 1] - X[:, j]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; l = L[:, j]; dz = d[:, 2] * l; lo = np.maximum(dz, np.minimum(floor[j + 1] - X[:, j, 2], l * .98)); h = d[:, :2] / (np.linalg.norm(d[:, :2], axis=1, keepdims=True) + 1e-9) * np.sqrt(np.maximum(l * l - lo * lo, 0))[:, None]; n = np.c_[X[:, j, :2] + h, X[:, j, 2] + lo]; low = (lo > dz + 1e-6)[:, None]; X[:, j + 1] = np.where(low, n, X[:, j] + d * l[:, None])
    return X
MOST = (30, 34, 38, 42, 46)      # degrees a bone of an arm may turn in one frame
def calm(X, Z, L):
    """The next frame Z of the arms, no bone turning faster than MOST from frame X."""
    d1, d2 = [np.diff(q, axis=1) for q in (X, Z)]; d1, d2 = [d / (np.linalg.norm(d, axis=2, keepdims=True) + 1e-9) for d in (d1, d2)]; w = np.degrees(np.arccos((d1 * d2).sum(2).clip(-1, 1))); return turnto(X, Z, np.minimum(1, A(MOST)[None] / np.maximum(w, 1e-3))[..., None], L, Z[:, 0])
def capsules(p):
    F = lambda q, b='chest': A(p.F(b) @ V3(q)); h = lambda n: A(p.head(n)); C = [(F((0, .01, .95), 'hips'), F((0, .02, 1.40)), .165), (F((-.17, .02, 1.45)), F((.17, .02, 1.45)), .115), (F((0, .02, 1.72), 'head'), F((0, .02, 1.80), 'head'), .13)]
    for s in 'LR': C += [(h('upperarm_' + s) * .7 + h('forearm_' + s) * .3, h('forearm_' + s), .085), (h('forearm_' + s), h('hand_' + s), .07), (h('hand_' + s), A(p.tail('hand_' + s)), .075)]
    return C
def push(X, caps):
    """Cloth stays outside the body: joints and the middles of the bones are pushed out of the capsules."""
    n, m = X.shape[:2]; L = 0.
    for j in range(1, m):
        for u in (.5, 1.):
            if j == 1 and u < 1: continue
            q = X[:, j - 1] * (1 - u) + X[:, j] * u; tot = np.zeros_like(q)
            for a, b, r in caps:
                ab = b - a; t = np.clip(((q - a) @ ab) / (ab @ ab), 0, 1); v = q - a - t[:, None] * ab; d = np.linalg.norm(v, axis=1); e = np.maximum(r + .02 - d, 0) * (.5 if j == 1 else 1); tot += v / (d[:, None] + 1e-9) * e[:, None]
            X[:, j] += tot * (1 if u == 1 else .8); X[:, j - 1] += tot * (0 if u == 1 or j == 1 else .5)
    return X
def run(p, name, sub=4):
    """Plays a clip and returns every frame as (rotations, places) of all bones."""
    c = CL[name]; D, loop = c['length'], c['loop']; N = round(D * FPS); L = lengths(p); G0 = GOAL[name]; keys(p, ['stand'] + G0.want); p.sgn = {}; p.tw = {}; world = getattr(G0, 'world', False); quick = c.get('quick', lambda t: 1.); settle = c.get('settle', .24)
    K1 = KEY[G0.end] if not loop and G0.end else None; goal, pins, roll, fin = G0(p, KEY[G0.start], L); S = {}; out = []; dt = 1 / FPS / sub; steps = N * sub; warm = steps * 2 if loop else 0; body = []
    for k in range(steps + 1):      # the body first: roots, frames and capsules at every small step
        place(p, c, k * dt); body.append(({g: A([A(p.head(ch[0])) for ch in chs]) for g, (chs, _) in GR.items()}, {fr: frame(p, fr) for fr in ('chest', 'hips', None)}, capsules(p) if c['floor'](k * dt)[0] < .35 else [], c['floor'](k * dt)[0]))
    X, V, old = {}, {}, {}
    for k in range(-warm, steps + 1):
        kk = k % steps if loop else k; t = kk * dt; root, fr, caps, sunk = body[kk]; ramp = 1. if loop else float((1 if c.get('begin') else sm(0, .07, t)) * (1 - sm(D - .2, D - .02, t))); low = {g: A(x) - ((9 if sunk > .01 else 0) if world else sunk) + (A([0, .02, .08, .13]) * max(.25, c.get('hem', 0 if loop else 1) * ramp) if g == 'skirt' else 0) for g, x in FLOOR.items()}      # the mantle tips with the hips: its hem rides higher then
        for g, (chs, f) in GR.items():
            R, o = fr[f]; G = goal(g, t, fr, root[g]) if world else goal(g, t) @ R.T + o; pn, P = pins(g, t)
            if sunk > 0 and g == 'tent' and not world: G = G - A([0, 0, sunk]); P = None if P is None else P - A([0, 0, sunk])
            if g == 'tent' and loop: X[g] = fix(P if P is not None else G, L[g], root[g], pn); continue
            if g not in X: X[g] = fix(G, L[g], root[g]); V[g] = np.zeros_like(G); old[g] = G; continue
            w = TAU * quick(t) * A((0,) + HZ[g])[None, :, None]; vg = (G - old[g]) / dt if k > -warm else 0 * G; old[g] = G; a = w * w * (G - X[g]) - 2 * ZETA[g] * w * (V[g] - .45 * vg); v = V[g] + a * dt; Y = X[g] + v * dt
            if pn is not None: Y = Y * (1 - pn[..., None]) + P * pn[..., None]
            if g == 'cloak': Y = push(Y, caps); d = np.linalg.norm(np.diff(Y, axis=0), axis=2, keepdims=True); most = A([.3, .42, .55, .66, .76])[None, :, None]; e = np.diff(Y, axis=0) * np.maximum(1 - most / np.maximum(d, 1e-6), 0) * .25; e[:, 0] = 0; Y[:-1] += e; Y[1:] -= e
            Y[..., 2] = np.maximum(Y[..., 2], low[g][None]); Y = fix(Y, L[g], root[g], pn); Y = supple(Y, L[g], BEND[g], None if pn is None else pn.max(1)); Y = ground(Y, L[g], low[g])
            V[g] = (Y - X[g]) / dt * .999; X[g] = Y
        if k >= 0 and k % sub == 0:
            b = 0 if loop or K1 is None else sm(D - settle, D, t); O = {g: x.copy() for g, x in X.items()}
            if b > 0:
                for g, x in X.items(): pn = pins(g, t)[0]; O[g] = turnto(x, K1[g] @ fr[GR[g][1]][0].T + fr[GR[g][1]][1], b, L[g], root[g]); O[g] = O[g] if pn is None or b >= 1 else fix(O[g], L[g], root[g], pn)
            O['tent'] = O['tent'] if loop or not out or sunk > .01 else calm(out[-1]['tent'], O['tent'], L['tent']); O = O if loop else {g: ground(x, L[g], low[g]) for g, x in O.items()}
            out.append(O)      # the last quarter second runs into the stance
    if loop:
        for g in out[0]:
            e = out[-1][g] - out[0][g]; e[:, 0] = 0
            for i in range(N + 1): out[i][g] = out[i][g] - e * (i / N)
    res = []; was = {} if loop else {'on': 1}; p.sgn = {}; p.tw = {}; prev = {}
    for i in range(N + 1):
        place(p, c, i / FPS); dress(p, out[i], roll(i / FPS), fin(i / FPS), was); q = {}; goal_roll = goal_roll if loop and i else {n: p.M[n].to_quaternion() for c5 in TN for n in c5}
        if not loop or c.get('carried'): carry(p, was, 0 if loop else 14)
        for b in p.names:
            x = p.q.get(b, Quaternion()).copy(); x.normalize()
            if b in prev and prev[b].dot(x) < 0: x.negate()
            elif b not in prev and x.w < 0: x.negate()
            q[b] = prev[b] = x
        res.append((q, {n: tuple(p.loc.get(n, (0, 0, 0))) for n in ('hips', 'trident')}, out[i]))
    if not loop or c.get('carried'):      # whatever roll the arms have picked up on the way is let go little by little, so that they end as they began
        p.clear(); W = []
        for q, l, _ in res: p.q = {n: x.copy() for n, x in q.items()}; p.loc = dict(l); p.solve(); W.append({n: p.M[n].to_quaternion() for c5 in TN for n in c5})
        end = {n: twist(W[-1][n].inverted() @ goal_roll[n]) for n in W[0]}
        for i, (q, l, _) in enumerate(res):
            k = i / N if loop else float(sm(0, 1, i / N)); p.q = {n: x.copy() for n, x in q.items()}; p.loc = dict(l); p.solve(); Y = {n: W[i][n] @ Quaternion((0, 1, 0), np.radians(end[n] * k)) for n in end}
            for c5 in TN:
                for n in c5: x = p.base(n).to_quaternion().inverted() @ Y[n]; x = -x if i and res[i - 1][0][n].dot(x) < 0 else x; p.q[n] = x; p.sub(n); q[n] = x.copy()
    for n in [c5[-1] for c5 in TN] if loop and name != 'idle' else []:      # loops: each tip gets the roll about its own length that keeps it nearest to its curl in the stance, for the same reason
        near = [g[0][n] for g in clipdata(p, 'idle')[:1] + (clipdata(p, 'glide')[::12] if name == 'stunned' else [])]; best = min(range(-180, 180, 10), key=lambda a: (max(1 - abs(o.dot(q[n] @ Quaternion((0, 1, 0), np.radians(a)))) for o in near for q, _, _ in res[::4]), abs(a))); r = Quaternion((0, 1, 0), np.radians(best))
        for i, (q, _, _) in enumerate(res): x = q[n] @ r; q[n] = -x if i and res[i - 1][0][n].dot(x) < 0 else x
    for n in [c5[-1] for c5 in TN] if not loop and name != 'die' else []:      # one-shots: the tips stay near their curl in the stance, so a blend into another clip does not meet them turned the opposite way
        o = clipdata(p, 'idle')[0][0][n]; far = max(np.degrees(2 * np.arccos(min(1., abs(o.dot(g[0][n]))))) for g in clipdata(p, 'glide') + clipdata(p, 'shroud_glide')); part = float(np.clip((165 - far) / 57.3, .1, 1))      # the further the glide holds this tip from the stance, the less it may stray
        for i, (q, _, _) in enumerate(res):
            x = q[n] if o.dot(q[n]) >= 0 else -q[n]; a = np.degrees(2 * np.arccos(min(1., o.dot(x)))); b = part * np.degrees(np.sin(np.radians(a))); x = o.slerp(x, b / a) if a > 1e-3 else x; q[n] = -x if i and res[i - 1][0][n].dot(x) < 0 else x
    return res
def carry(p, was, ease=14):
    """One-shots: every bone of an arm takes the roll of the frame before, turns as far as its direction does and eases (14 degrees a frame) into the roll the loops have, so that a blend into one never spins a tip."""
    if 'arms' in was:
        own = {n: p.M[n].to_quaternion() for c5 in TN for n in c5}; way = {n: q @ Vector((0, 1, 0)) for n, q in own.items()}      # all directions first: turning a bone swings the ones after it
        for c5 in TN:
            for n in c5: R = p.base(n).to_quaternion(); y = way[n]; o = was['arms'][n]; w = (o @ Vector((0, 1, 0))).rotation_difference(y) @ o; w = w @ Quaternion((0, 1, 0), np.radians(np.clip(twist(w.inverted() @ own[n]), -ease, ease))); p.q[n] = R.inverted() @ w; p.sub(n)
    was['arms'] = {n: p.M[n].to_quaternion() for c5 in TN for n in c5}
def first(p, n='idle'):
    """The first pose of a loop as a key shape '@name': one-shots start and end in it."""
    k = '@' + n
    if k not in KEY: x = clipdata(p, n)[0][2]; keys(p, ['stand'] + GOAL[n].want); fin = GOAL[n](p, KEY['stand'], lengths(p))[3](0); place(p, CL[n], 0); KEY[k] = {**{g: (x[g] - frame(p, f)[1]) @ frame(p, f)[0] for g, (_, f) in GR.items()}, 'roll': KEY['stand']['roll'], 'fin': fin}
    return KEY[k]
def finmix(*ks):
    al = lambda q: A(q) * (1 if q[0] >= 0 else -1); f = {s: ch(*[(t, al(K['fin'][s]), h) for t, K, h in ks]) for s in 'LR'}; return lambda t: {s: f[s](t) for s in 'LR'}
def shapes(g, *ks): v = ch(*[(t, K[g].ravel(), h) for t, K, h in ks]); sh = ks[0][1][g].shape; m = sh[1]; return lambda t: np.stack([v(t - LAG[g] * max(j - 1, 0)).reshape(sh)[:, j] for j in range(m)], 1)
def shot(keyed, tent, hold, lead=0, start='@idle', end='@idle'):
    """Goal of a one-shot: keys (time, key shape, how) for the cloth and for the arms. hold(i, t): how firmly arm i holds the ground where it stands. lead: the front arms go ahead by so much."""
    def g(p, K0, L):
        kk = lambda ks: [(t, KEY[n], h) for t, n, h in ks]; F = {g: shapes(g, *kk(tent if g == 'tent' else keyed)) for g in GR}; T0, T1 = K0['tent'], KEY[end or start]['tent']; half = tent[-1][0] / 2
        def pins(g, t):
            if g != 'tent': return None, None
            w = np.zeros((8, 6))
            for i in range(8): w[i, 4:] = hold(i, t)
            return w, T0 if t < half else T1
        front = A([1, 1, 1, 0, 0, 0, 0, 1])[:, None, None]; return (lambda g, t: F[g](t) if g != 'tent' or not lead else F[g](t) * (1 - front) + F[g](min(t + lead, 9)) * front), pins, lambda t: KEY['stand']['roll'], finmix(*kk(keyed))
    g.want = sorted({n for _, n, _ in [*keyed, *tent]} | {start} | ({end} if end else set())); g.start, g.end = start, end; return g
def drift(key, T0, n, amp, arms, arm=.10, lag=.8, pulse=0.):
    """Goal of a loop that floats in place: cloth waves of n rounds a loop running from root to edge; arms: phase of each; pulse: the mantle opens and closes like a bell."""
    def g(p, K0, L):
        K = KEY[key]
        def goal(g, t):
            X = K[g].copy(); m, j = X.shape[0], np.arange(X.shape[1])
            if g == 'tent': return X
            a = amp[g][None]; ph = TAU * n * t / T0 - j[None] * lag + np.arange(m)[:, None] * .55; out = X - X.mean(0, keepdims=True) * [1, 1, 0]; out[..., 2] = .15; out = out / (np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9)
            return X + out * (a * (np.sin(ph) + (pulse * 3 * np.sin(TAU * n * t / TAU * TAU / T0 - j[None] * .5) if g == 'skirt' else 0)))[..., None]
        def pins(g, t):
            if g != 'tent': return None, None
            P = K['tent'].copy(); j = np.arange(6); a = np.linspace(0, 1, 6) ** 1.3
            for i in range(8): r = unit((P[i, 4] - P[i, 0]) * [1, 1, 0]); sd = np.cross([0, 0, 1], r); q = TAU * n * t / T0 - j * 1.05 + arms[i]; P[i] += sd * (arm * a * np.sin(q))[:, None]; P[i, :, 2] = np.maximum(P[i, :, 2] + arm * .5 * a * (np.cos(q) + 1), FLOOR['tent'])
            return np.zeros((8, 6)), P
        return goal, pins, lambda t: KEY['stand']['roll'], lambda t: K['fin']
    g.want = [key]; g.start, g.end = 'stand', None; return g
def loopgoal(f, *want):
    f.want = list(want); f.start, f.end = 'stand', None; return f
def water(G, root, L, surf=None):
    """Chains of a body that has sunk through the ground as through the face of deep water: what is long enough still floats on it, drawn in toward the place where he went down, the rest follows him straight down."""
    X = G.copy(); l = np.c_[np.zeros(len(L)), np.cumsum(L, 1)]
    for i in range(len(G)):
        r = G[i, :, :2] - G[i, 0, :2]; H0 = np.linalg.norm(r, axis=1); e = r[-1] / (H0[-1] + 1e-9)
        for j in range(1, G.shape[1]):
            z = G[i, j, 2] if surf is None else surf; dz = z - root[i, 2]; h = np.sqrt(max(l[i, j] ** 2 - dz * dz, 0)); w = r[j] / (H0[j] + 1e-9); X[i, j, :2] = root[i, :2] + w * min(H0[j], h); X[i, j, 2] = z if l[i, j] > abs(dz) else root[i, 2] + np.sign(dz) * l[i, j]
    X[:, 0] = root; return X
_D = {}
def sources(name):
    """The part of this file a clip hangs on: everything outside the clip blocks, its own block, and those of the loops it starts from or runs into."""
    q = open(__file__, encoding='utf8').read().split('\n#@ '); B = {x.split('\n')[0].strip(): x for x in q[1:]}; need = {name} | ({'idle'} if name in ('idle', 'glide', 'shroud_idle', 'shroud_glide') else {'idle', 'glide', 'shroud_idle', 'shroud_glide'}); need |= {x for x in B if f"'@{x}'" in B[name]} | ({'shroud_idle'} if 'SH' in B[name] else set()) | ({'die'} if 'sinking(' in B[name] else set())
    return q[0].split('# ---------------------------------------------------------------- checks and saving')[0] + ''.join(B[x] for x in sorted(need))
def clipdata(p, name):
    """run(), kept on disk as long as this file and the model stay the same."""
    import pickle, tempfile
    if name in _D: return _D[name]
    fn = os.path.join(tempfile.gettempdir(), f'hadal_clip_{name}_' + hashlib.md5(sources(name).encode() + str(os.path.getmtime(r"C:\Champ Tester\hadal.blend")).encode()).hexdigest() + '.pkl')
    if os.path.exists(fn): R = [({n: Quaternion(v) for n, v in q.items()}, l, x) for q, l, x in pickle.load(open(fn, 'rb'))]
    else: t0 = time.time(); R = run(p, name); pickle.dump([({n: tuple(v) for n, v in q.items()}, l, x) for q, l, x in R], open(fn, 'wb')); print('clip', name, len(R), 'frames', f'{time.time() - t0:.1f} s', flush=True)
    keys(p, ['stand']); _D[name] = R; return R
def load(p, R, t):
    """Pose the skeleton as the clip has it at time t, between keys the way the game mixes them."""
    x = min(t * FPS, len(R) - 1); i = min(int(x), len(R) - 2); f = x - i; p.q = {n: R[i][0][n].slerp(R[i + 1][0][n], f) for n in R[i][0]}; p.loc = {n: tuple(A(R[i][1][n]) * (1 - f) + A(R[i + 1][1][n]) * f) for n in R[i][1]}; p.solve()
# ---------------------------------------------------------------- checks and saving
def track(p, R, ts=None):
    """Joint places and bone directions over the clip: (frames, bones, 3), and world rotations."""
    P, W = [], []
    for t in (ts if ts is not None else np.arange(len(R)) / FPS): load(p, R, t); P.append([p.tail(n) for n in p.names]); W.append([p.M[n].to_quaternion() for n in p.names])
    return A(P), np.array([[tuple(q) for q in w] for w in W])
def turned(W): d = np.abs((W[1:] * W[:-1]).sum(-1)).clip(0, 1); return np.degrees(2 * np.arccos(d))
def check(p, names):
    pr = [('cloak', 'body'), ('cloak', 'tent'), ('cloak', 'skirt'), ('cloak', 'rock'), ('rock', 'body'), ('rock', 'tent'), ('rock', 'skirt'), ('skirt', 'tent'), ('cloak', 'crown')]; N0 = None
    for n in names:
        R = clipdata(p, n); c = CL[n]; P, W = track(p, R); d = np.linalg.norm(np.diff(P, axis=0), axis=2); a = turned(W); dd = np.linalg.norm(np.diff(P, 2, axis=0), axis=2); nm = p.names; print(f'== {n}: {len(R)} frames, {c["length"]} s')
        k = np.unravel_index(d.argmax(), d.shape); print('  farthest move of a joint in a frame', f'{d.max():.3f} m', nm[k[1]], f'at {k[0] / FPS:.3f}'); par = [nm.index(p.par[x]) if p.par[x] else 0 for x in nm]
        L = turned(np.stack([rel(W[:, i], W[:, par[i]]) for i in range(len(nm))], 1)); top = np.argsort(-L.max(0))[:7]; print('  most turn against its parent in a frame', ', '.join(f'{nm[i]} {L[:, i].max():.0f} deg at {L[:, i].argmax() / FPS:.3f}' for i in top))
        sp = np.array([dd[i] / (np.median(dd[max(0, i - 4):i + 5], axis=0) + .010) for i in range(len(dd))]); q = np.argsort(-sp, axis=None)[:5]; print('  sharpest kinks', ', '.join(f'{nm[j]} x{sp[i, j]:.1f} ({dd[i, j]:.3f} m) at {(i + 1) / FPS:.3f}' for i, j in zip(*np.unravel_index(q, sp.shape))))
        off = {'R': [], 'L': []}; low, cr, slide = [], {}, []
        for i in np.arange(0, (len(R) - 1) * 2 + 1) / 2:      # half frames too: that is where a baked hand leaves the shaft
            load(p, R, i / FPS); M = p.M['trident']; [off[s].append(float((V3(p.F('hand_' + s) @ V3(H.GRIP * A([1 if s == 'R' else -1, 1, 1]))) - M.to_translation()).cross((M.to_3x3() @ Vector((0, 1, 0))).normalized()).length)) for s in 'RL']
            if i % (4 if c['loop'] else 2) == 0: X = p.mesh(); T3 = {g: p.tree(g, P=X) for g in T.groups(p.o)}; [cr.setdefault(f'{x}/{y}', []).append(len(T3[x].overlap(T3[y]))) for x, y in pr]; low.append([min(X[v][2] for f in T.groups(p.o)[g] for v in f) for g in ('cloak', 'skirt', 'tent', 'rock')])
        l = A(off['L']); held = [i / 2 / FPS for i in range(len(l)) if l[i] < .12]; print('  right hand to shaft', f'{min(off["R"]):.3f}..{max(off["R"]):.3f}', '| left hand holds', f'{held[0]:.2f}..{held[-1]:.2f}' if held else 'no'); print('  crossings most (mean)', {k: f'{max(v)} ({np.mean(v):.0f})' for k, v in cr.items() if max(v)}); print('  lowest cloak, mantle, arms, trident', A(low).min(0).round(3), 'mantle over time', A(low)[::3, 1].round(2) if not c['loop'] else '')
        if n == 'rip': print('  front arms hold the ground, tips move at most', [round(float(np.linalg.norm(P[:, nm.index(f'tent_{i}_d')] - P[0, nm.index(f'tent_{i}_d')], axis=1).max()), 3) for i in (1, 2, 8, 3)])
        if n == 'glide':
            for i in PULL:
                j = nm.index(f'tent_{i + 1}_d'); h = [t for t in range(len(R) - 1) if gait(i, t / FPS)[2] and gait(i, (t + 1) / FPS)[2]]; v = (P[1:, j] - P[:-1, j])[h] * FPS; j2 = nm.index(f'tent_{i + 1}_e'); v2 = (P[1:, j2] - P[:-1, j2])[h] * FPS; print(f'  arm {i + 1} on the ground: slides by', f'{np.abs(v - [0, SPEED, 0]).max():.3f} m/s, tip {np.abs(v2 - [0, SPEED, 0]).max():.3f}')
        e = [track(p, R, [0])[0], track(p, R, [(len(R) - 1) / FPS])[0]]; print('  first and last pose apart', f'{np.abs(e[0] - e[1]).max():.4f} m', *([] if c['loop'] else [f'{w} from {k[1:]} {np.abs(x - track(p, clipdata(p, k[1:]), [0])[0]).max():.4f} m' for w, k, x in (('start', GOAL[n].start, e[0]), ('end', GOAL[n].end, e[1])) if k]))
def rel(a, b):
    """Rotation a as seen from b, arrays of quaternions."""
    b = b * [1, -1, -1, -1]; w = b[:, 0] * a[:, 0] - (b[:, 1:] * a[:, 1:]).sum(1); v = b[:, :1] * a[:, 1:] + a[:, :1] * b[:, 1:] + np.cross(b[:, 1:], a[:, 1:]); return np.c_[w, v]
def save(p, out):
    rig = p.rig; assert os.path.basename(out) == 'anim.blend', 'only anim.blend'
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    ad = rig.animation_data_create(); bpy.context.scene.render.fps = FPS; skip = ('root', 'elbow_L', 'elbow_R', 'trident_tip')
    for n in DEF:
        R = clipdata(p, n); a = bpy.data.actions.new(n); a.use_fake_user = True; ad.action = a; fr = np.arange(len(R)) + 1.
        def curve(path, i, v, grp): f = a.fcurve_ensure_for_datablock(rig, path, index=i, group_name=grp); f.keyframe_points.add(len(v)); f.keyframe_points.foreach_set('co', np.stack([fr, v], 1).ravel()); f.keyframe_points.foreach_set('interpolation', [1] * len(v)); f.update()
        for b in p.names:
            if b in skip: continue
            q = A([tuple(r[0][b]) for r in R]); [curve(f'pose.bones["{b}"].rotation_quaternion', i, q[:, i], b) for i in range(4)]
        for b in ('hips', 'trident'): v = A([r[1][b] for r in R]); [curve(f'pose.bones["{b}"].location', i, v[:, i], b) for i in range(3)]
        ad.action = None
    for b in rig.pose.bones: b.matrix_basis.identity()
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, max(round(CL[n]['length'] * FPS) + 1 for n in DEF); bpy.ops.wm.save_as_mainfile(filepath=out, copy=True, compress=True); print('saved', out, [a.name for a in bpy.data.actions])
# ---------------------------------------------------------------- pictures
def sheet(out, frames, views, size, at=lambda t: (0, 0, 0), sun=True):
    """frames: list of (time, function that poses the rig). One row per view."""
    import hadal_view as V; rows = [[] for _ in views]; tmp = out + '.tmp.png'
    for t, pose in frames:
        pose()
        for r, v in enumerate(views): V.shots(tmp, [v], size, 'BLENDER_EEVEE', cols=1, at=at(t)); im = bpy.data.images.load(tmp, check_existing=False); q = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(q); rows[r].append(q.reshape(size, size, 4)); bpy.data.images.remove(im)
    os.remove(tmp); V.save(out, np.concatenate([np.concatenate(r, 1) for r in rows[::-1]], 0))
def put(p):
    for b in p.rig.pose.bones: b.rotation_quaternion = p.q.get(b.name, Quaternion()); b.location = p.loc.get(b.name, (0, 0, 0))
    bpy.context.view_layer.update()
def dress(p, X, roll, fin, was=None):
    """Lays the chains along their joints: X = group -> (chains, joints, 3) in the world."""
    up = H.inside({n: X['cloak'][i].copy() for i, n in enumerate(H.ORDER)})
    if was: up = {n: np.stack([unit(.45 * was['up'][n][j] + .55 * unit(up[n][j])) for j in range(4)]) for n in up} if 'up' in was else {n: np.stack([unit(x) for x in up[n]]) for n in up}; was['up'] = up
    for g, (chs, _) in GR.items():
        for i, c in enumerate(chs):
            for j, n in enumerate(c): p.aim(n, X[g][i][j + 1] - A(p.head(n)), up[H.ORDER[i]][j] if g == 'cloak' else None)
            if g == 'tent' and abs(roll[i]) > .5: p.turn(c[-1], tuple(p.tail(c[-1]) - p.head(c[-1])), roll[i])
    for s in 'LR': p.q['shoulderfin_' + s] = Quaternion(fin[s]); p.sub('shoulderfin_' + s)
def rigid(p, K): dress(p, {g: K[g] @ frame(p, fr)[0].T + frame(p, fr)[1] for g, (_, fr) in GR.items()}, K['roll'], K['fin'])
# ================================================================ the clips. Each block: the moves of the body, the key shapes, what cloth and arms chase
#@ idle
# a hunter who has seen you: low, coiled, the trident behind him. 4.5 s, two breaths. Once he looks slowly to his left and back, the cloak's edge comes after; then one arm feels its way out and curls home
TI = 4.5
def glance(t): return ch((0, 0), (.55, 0, 'f'), (1.15, 1, 'f'), (1.95, 1, 'f'), (2.6, 0, 'f'), (TI, 0))(t)[0]
def idle():
    s = {k: A(v, float) for k, v in S0.items()}; b = lambda t, lag=0: wave(t - lag, TI / 2) - wave(-lag, TI / 2); w = lambda t, lag=0: wave(t - lag, TI) - wave(-lag, TI); tap = ch((0, 0), (2.9, 0, 'f'), (3.15, 1, 'f'), (3.45, .1, 'f'), (3.6, .6, 'f'), (4.2, 0, 'f'), (TI, 0)); G = lambda t: glance(max(t, 0))
    return clip(TI, True, carried=True, hip=lambda t: s['hip'] + A([.045 * w(t), .02 * w(t, .4), .018 * b(t)]), hips=lambda t: s['hips'] + A([1.0 * b(t, .1), 1.8 * w(t), 2.0 * w(t, .2) + 4 * G(t - .10)]), spine=lambda t: s['spine'] + A([-3.4 * b(t, .15) - 5 * G(t - .06), -2.0 * w(t, .1), -2.0 * w(t, .3) + 19 * G(t - .06)]), clavR=lambda t: s['clavR'] + A([-1.5 * b(t, .2), 2.6 * b(t, .2)]), clavL=lambda t: s['clavL'] + A([1.5 * b(t, .2), 2.6 * b(t, .2)]), look=lambda t: s['look'] + A([52 * G(t), 1.5 * G(t)]), head=lambda t: A([0, 7, 0]) * G(t - .05), crown=lambda t: A([2.2 * b(t, .3) + 6 * G(t - .1), 0]),
        axis=lambda t: s['axis'] + A([2.0 * w(t, .5) + 5 * G(t - .15), 2.0 * b(t, .45)]), handR=lambda t: s['handR'] + A([0, 1.2 * b(t, .3), 0]), handL=lambda t: s['handL'] + A([3 * w(t, .3) + 9 * G(t - .1), 4.0 * b(t, .35) + 7 * tap(t)[0], 0]), fistL=lambda t: s['fistL'] + .06 * b(t, .5) + .22 * tap(t - .06)[0], pointL=lambda t: s['pointL'] + A([0, 3 * b(t, .45), 0]))
DEF['idle'] = idle
SETTLE = {'C': [(0, .29, 1.23), (0, .46, .95), (0, .62, .68), (0, .74, .42)], '1': [(.26, .29, 1.24), (.43, .44, .97), (.56, .55, .70), (.66, .62, .44)], '2': [(.46, .19, 1.33), (.68, .25, 1.08), (.82, .25, .82), (.89, .20, .56)], '3': [(.54, .08, 1.50), (.77, .08, 1.32), (.93, .02, 1.08), (1.00, -.08, .82)]}      # half open, hanging, the front ribs held off the arms
def k_stand(p):
    p.skirt(.62, .07, (0, .05), 20, .04)      # drawn in and slightly wound: a wide mantle is a flat disc from yolowen's camera
    for i, q, c in ((1, [(18, .54, .30), (31, .76, .07), (14, .98, .05)], (-.35, .08, 'floor')), (2, [(-24, .54, .30), (-10, .78, .07), (-30, 1.0, .05)], (.35, .08, 'floor')), (8, [(66, .54, .28), (56, .88, .07), (72, 1.16, .05)], (.40, .09, 'floor')), (3, [(-68, .54, .28), (-80, .88, .07), (-62, 1.14, .05)], (-.40, .09, 'floor')), (7, [(112, .52, .28), (121, .88, .07), (106, 1.18, .05)], (-.35, .10, 'floor')), (4, [(-112, .52, .28), (-103, .88, .07), (-119, 1.18, .05)], (.35, .10, 'floor')), (6, [(156, .52, .28), (149, .90, .07), (162, 1.22, .05)], (.35, .09, 'floor')), (5, [(-158, .52, .28), (-167, .90, .07), (-152, 1.22, .05)], (-.35, .09, 'floor'))): p.arm8(i, q, c)
    p.cloth(SETTLE, (0, .0, -.10)); p.feel([(.40, .68, -.12), (.85, 1.2, -.3)], [(-.40, .68, -.12), (-.85, 1.2, -.3)])
REACH = [(17, .60, .30), (13, 1.00, .09), (15, 1.40, .10), (17, 1.62, .24), (19, 1.66, .42)]      # arm 1, front left: far out along the ground, the tip up
def g_idle(p, K, L):
    n = {'cloak': A([0, .008, .022, .042, .066]), 'skirt': A([0, .006, .016, .028]), 'fil': A([0, .05, .10])}
    def goal(g, t):
        X = K[g].copy()
        if g == 'tent': return X
        m, j = X.shape[0], np.arange(X.shape[1]); ph = TAU * 2 * t / TI - j[None] * .8 + np.arange(m)[:, None] * .55; out = X - X.mean(0, keepdims=True) * [1, 1, 0]; out[..., 2] = .15; out = out / (np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9)
        if g == 'cloak': v = A([(glance(max(t - .10 * i, 0)) - glance(max(t - .10 * i - .12, 0))) for i in j]); X = X + np.cross([0, 0, 1], X * [1, 1, 0]) * (-.9 * v * A([0, .2, .5, .8, 1.1]))[None, :, None] + out * (np.abs(v) * A([0, .05, .15, .3, .5]))[None, :, None]      # the edge stays behind the turn, swells, and falls back
        return X + out * (n[g][None] * np.sin(ph))[..., None] + A([0, 0, 1]) * (n[g][None] * .4 * np.sin(TAU * t / TI - j[None] * .5 + np.arange(m)[:, None]))[..., None]
    T0 = K['tent']; env = {7: ch((0, 0, 'f'), (.7, 0, 'f'), (1.15, 1, 'f'), (1.8, 0, 'f'), (TI, 0, 'f')), 3: ch((0, 0, 'f'), (3.5, 0, 'f'), (3.85, .7, 'f'), (4.35, 0, 'f'), (TI, 0, 'f'))}; go = ch((0, 0), (2.35, 0, 'f'), (3.05, 1, 'f'), (3.35, 1, 'f'), (4.25, 0, 'f'), (TI, 0)); hx, hy = p.head('hips')[:2]; far = A([T0[0, 0], *[A([S0['hip'][0], S0['hip'][1], 0]) + around(np.radians(a), r, z) for a, r, z in REACH]])
    def pins(g, t):
        if g != 'tent': return None, None
        P = T0.copy(); s = lambda n, a: np.sin(TAU * n * t / TI + a) - np.sin(a)
        for i in range(8):
            rad = unit((P[i, 4] - P[i, 0]) * [1, 1, 0]); sd = np.cross([0, 0, 1], rad); a = .30 * s(1, i * 1.7) + .16 * s(2, i * 2.9); d = P[i, 5] - P[i, 4]; P[i, 5] = P[i, 4] + d * np.cos(a) + np.cross([0, 0, 1], d) * np.sin(a)
            for j, k in ((1, .008), (2, .020), (3, .016)): P[i, j] += A([0, 0, 1]) * k * s(2, i * .8 - j * .7) + sd * k * s(1, i * 1.3 - j)
            if i in env: e = env[i](t)[0]; e2 = env[i](max(t - .10, 0))[0]; P[i, 3] += A([0, 0, .10]) * e; P[i, 4] += A([0, 0, .15]) * e + rad * .05 * e; P[i, 5] += A([0, 0, .24]) * e2 + rad * .05 * e + sd * .10 * np.sin(np.pi * e2) * (1 if i != 7 else -1)
        X = T0[:1]; Z = fix(far[None], L['tent'][:1], T0[:1, 0])      # the reaching arm unrolls from the root to the tip and rolls up again from the tip
        k = A([go(min(max(t - .09 * j, 0), TI))[0] for j in range(5)])[None, :, None]; Y = turnto(P[:1], Z, k, L['tent'][:1], T0[:1, 0]); Y[..., 2] = np.maximum(Y[..., 2], FLOOR['tent']); P[0] = Y[0]; w = np.zeros(P.shape[:2]); w[:, 4:] = 1; return w, P
    return goal, pins, lambda t: K['roll'], lambda t: K['fin']
KEYS['stand'] = ('idle', 0, k_stand); GOAL['idle'] = loopgoal(g_idle)
#@ glide
# glide: the cloak folded, the trident back along the body, everything steady but the arms under him. 1.4 s = two rounds of the pulling arms
TG = 1.4
def glide():
    w = lambda t, ph=0, n=2: wave(t, TG / n, ph)
    return clip(TG, True, hip=lambda t: A([.010 * w(t, 0), .06 + .018 * w(t, .1, 4), -.24 + .006 * w(t, .3, 4)]), hips=lambda t: A([34, 1.2 * w(t, .2), 2.5 * w(t)]), spine=lambda t: A([22 + .6 * w(t, .1, 4), -1.0 * w(t, .2), 2 - 3.2 * w(t)]), look=(0, -6), clavR=lambda t: A([-14 - 2 * w(t), -3]), clavL=lambda t: A([4 + 2 * w(t), -3]), crown=lambda t: A([-13 + 1.0 * w(t, .3), 14]),
        handR=lambda t: pol((-.30, .04, -.46)) + A([0, 1.0 * w(t, .2), 0]), axis=lambda t: A([-166 + 1.2 * w(t, .1), 3 + .8 * w(t, .3)]), gripR=(-.05,), awayR=(-.4, -.1, -.4), poleR=pol((-.5, .5, .3)), handL=lambda t: pol((.10, -.42, -.30)) + A([2.5 * w(t, .5), 2 * w(t, .3), 0]), pointL=pol((-.05, -.80, -.55)), palmL=pol((-.5, .1, -.85)), poleL=pol((.9, .3, .3)), fistL=(.30,))
DEF['glide'] = glide
def k_glide(p):
    p.skirt(.60, .20, (0, .60)); trail(p); p.cloth(T.SLIM, (0, .50, .10)); p.feel([(.30, .8, -.1), (.42, 1.6, -.25)], [(-.30, .8, -.1), (-.36, 1.6, -.25)])
def trail(p):
    for i, q, c in ((1, [(14, .55, .30), (8, .95, .08), (2, 1.25, .05)], (-.5, .08, 'floor')), (2, [(-40, .50, .32), (-52, .72, .10), (-70, .86, .05)], (.5, .09, 'floor')), (8, [(80, .42, .40), (130, .62, .16), (152, 1.1, .06)], None), (3, [(-95, .42, .40), (-138, .66, .16), (-160, 1.05, .06)], None), (7, [(130, .5, .36), (156, .9, .16), (166, 1.4, .10)], None), (4, [(-128, .5, .36), (-150, .9, .16), (-168, 1.45, .12)], None), (6, [(158, .5, .42), (172, .95, .24), (176, 1.5, .22)], None), (5, [(-160, .5, .42), (-172, .95, .24), (-178, 1.5, .16)], None)): p.arm8(i, q, c)
STEP, DUTY = TG / 2, .27; PULL = {0: (0., -1.24, .20, .13), 2: (.25, -.86, .52, .40), 1: (.5, -1.24, .20, .13), 7: (.75, -.86, .52, .40)}      # arm: phase, where it takes hold, lane on the ground, lane in the air
def gait(i, t):
    """Joints 4 and 5 of a pulling arm: they hold the ground for DUTY of a round and go back with it at his speed, then swing forward through the water."""
    ph, y0, xo, xi = PULL[i]; m = 1 if i in (0, 7) else -1; u = (t / STEP + ph) % 1; S1 = SPEED * STEP * DUTY; hold = u < DUTY
    if hold: k = u / DUTY; y = y0 + S1 * k; z = .058; x = xo
    else: k = (u - DUTY) / (1 - DUTY); v = SPEED * STEP * (1 - DUTY) * .55; y = (y0 + S1) * (2 * k ** 3 - 3 * k * k + 1) + v * (k ** 3 - 2 * k * k + k) + y0 * (3 * k * k - 2 * k ** 3) + v * (k ** 3 - k * k); b = 16 * k * k * (1 - k) ** 2; z = .058 + .13 * b; x = xo + (xi - xo) * b
    p4 = A([x * m, y, z]); el = 0. if hold else np.radians(100 * np.sin(np.pi * k ** .8) ** 2 * (1 - .35 * k)); d = A([.22 * m * np.cos(el), -np.cos(el), np.sin(el)]); return p4, unit(d), hold      # letting go, the tip curls up and back; it unrolls again onto the ground ahead
def slack(i, t):
    """Where the belly of a pulling arm goes: low, out and behind while it is drawn through, swinging out past the root as the arm goes forward again."""
    ph = PULL[i][0]; u = (t / STEP + ph) % 1; m = 1 if i in (0, 7) else -1; a = TAU * (u - DUTY * .5); back = .55 + .45 * np.cos(a - .5); return unit(A([(.75 if i in (0, 1) else .9) * m, .95 * back - .25, -.30 + .28 * (1 - back)]))
def g_glide(p, K, L):
    amp = {'cloak': A([0, .008, .022, .036, .050]), 'skirt': A([0, .010, .022, .034]), 'fil': A([0, .06, .13])}
    def goal(g, t):
        X = K[g].copy()
        if g == 'tent': return X
        j = np.arange(X.shape[1]); m = X.shape[0]; ph = TAU * t / STEP - j[None] * 1.25 + np.arange(m)[:, None] * (.35 if g != 'skirt' else .9); return X + (amp[g][None] * np.sin(ph))[..., None] * (A([0, .35, .9]) if g == 'cloak' else A([.6, 0, .8])) + (amp[g][None] * .5 * np.sin(TAU * t / TG - j[None] * .8))[..., None] * A([1, 0, 0])
    def pins(g, t):
        if g != 'tent': return None, None
        P = K['tent'].copy(); w = np.zeros(P.shape[:2]); a = np.linspace(0, 1, 6) ** 1.25
        for i in (6, 3, 5, 4):
            ph = {6: 0, 3: .5, 5: .3, 4: .8}[i] * TAU; j = np.arange(6); q = TAU * t / STEP - j * 1.05 + ph; P[i, :, 0] += .11 * a * np.sin(q) + .03 * a * np.sin(TAU * t / TG + ph); P[i, :, 2] += .05 * a * np.cos(q) + .075 * a; P[i, :, 2] = np.maximum(P[i, :, 2], .09)
        for i in PULL:
            root = P[i, 0]; p4, d, hold = gait(i, t); l = L['tent'][i]; way = slack(i, t); u = np.linspace(0, 1, 60)[:, None]; lo, hi = 0., 3.0; out = unit((root - P[:, 0].mean(0)) * [1, 1, 0])
            def bow(h):      # leaves the body downward and outward, comes in to the ground flat from behind
                a, b = root + out * .10 + A([0, 0, -.22]) + way * h, p4 - d * [1, 1, 0] * .28 + way * h * .75; c = root * (1 - u) ** 3 + 3 * a * u * (1 - u) ** 2 + 3 * b * u * u * (1 - u) + p4 * u ** 3; f = .058 + .06 * np.sin(np.pi * u[:, 0]); c[:, 2] = f + np.logaddexp(0, (c[:, 2] - f) / .05) * .05; c[-1] = p4; return c
            for _ in range(22): h = (lo + hi) / 2; lo, hi = (h, hi) if np.linalg.norm(np.diff(bow(h), axis=0), axis=1).sum() < l[:4].sum() * 1.03 else (lo, h)
            B = bow(lo); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]; at = np.r_[0, np.cumsum(l[:4])]; at = at / at[-1] * s[-1]; P[i, :5] = np.stack([np.interp(at, s, B[:, q]) for q in range(3)], 1); P[i, 5] = p4 + d * l[4]; P[i] = soften(P[i], l, 66, 3); w[i, 4:] = 1
        return w, P
    return goal, pins, lambda t: K['roll'], lambda t: KEY['glide']['fin']
KEYS['glide'] = ('glide', 0, k_glide); GOAL['glide'] = loopgoal(lambda p, K, L: g_glide(p, {**KEY['glide'], 'roll': KEY['stand']['roll']}, L), 'glide')
#@ stab
# stab: coil 0.12, hit 0.22, held to about 0.32, back by 0.6
DEF['stab'] = lambda: clip(.60, hem=2.0,      # from the stance the trident goes a little further back, then all the way round his right side
    hip=[(.085, (-.05, .24, -.38), 'f'), (.195, (.10, -1.64, -.31), 'h'), (.32, (.11, -1.72, -.33), 'a')], hips=[(.095, (20, -8, -34), 'f'), (.20, (34, 14, 30), 'h'), (.33, (35, 16, 33), 'a')], spine=[(.112, (16, 4, -40), 'f'), (.21, (26, -10, 14), 'h'), (.34, (27, -12, 17), 'a')],
    clavR=[(.10, (-22, 4), 'f'), (.216, (24, -2), 'h'), (.35, (24, -2), 'a')], clavL=[(.12, (20, 0), 'f'), (.216, (34, 0), 'h'), (.35, (34, 0), 'a')], look=[(.1, (0, -3)), (.3, (0, -4))], crown=[(.12, (-8, 10), 'f'), (.24, (10, -4), 'h'), (.36, (8, -2), 'a')],
    axis=[(.092, (-168, 9), 'f'), (.22, (0, -7), 'h'), (.36, (1, -7), 'a')], handR=[(.10, pol((-.44, .18, -.26)), 'f'), (.22, pol((.14, -.56, -.20)), 'h'), (.35, pol((.14, -.55, -.21)), 'a')], gripR=[(.10, (-.10,), 'f'), (.22, (-.46,), 'h'), (.36, (-.46,), 'a')], poleR=[(.10, pol((-.4, .7, .3))), (.22, pol((-.7, .1, .3))), (.36, pol((-.7, .1, .3)))], awayR=[(.10, (-.3, -.1, -.5)), (.22, (.0, -.1, -.6)), (.36, (0, -.1, -.6))],
    onL=[(.055, (0,), 'f'), (.205, (1,), 'f'), (.33, (1,), 'f'), (.47, (0,), 'f')], handL=[(.10, pol((.10, -.52, -.12)), 'f'), (.35, pol((.10, -.52, -.12)), 'f')], gripL=[(.12, (-.70,), 'f'), (.21, (-.86,), 'h'), (.36, (-.86,), 'a')], poleL=[(.12, pol((.7, .1, -.5))), (.22, pol((.7, .5, -.2))), (.36, pol((.7, .5, -.2)))], awayL=[(.12, (0, -.2, -.5)), (.22, (0, -.1, -.6)), (.36, (0, -.1, -.6))])
ST = {'C': [(0, .34, 1.24), (.06, .60, 1.0), (.18, .86, .80), (.36, 1.10, .64)], 'L1': [(.34, .30, 1.30), (.64, .44, 1.14), (.94, .52, 1.0), (1.24, .52, .90)], 'L2': [(.54, .12, 1.46), (.90, .08, 1.44), (1.24, -.04, 1.42), (1.52, -.24, 1.40)], 'L3': [(.60, -.06, 1.70), (.92, -.30, 1.86), (1.18, -.62, 1.96), (1.32, -1.00, 2.00)], 'R1': [(-.26, .36, 1.24), (-.40, .64, 1.02), (-.42, .96, .84), (-.30, 1.26, .68)], 'R2': [(-.46, .30, 1.36), (-.68, .58, 1.20), (-.78, .92, 1.04), (-.72, 1.26, .90)], 'R3': [(-.56, .20, 1.56), (-.84, .48, 1.52), (-1.02, .84, 1.44), (-1.04, 1.24, 1.36)]}
def k_stab(p):      # the hit: everything still streams behind him
    p.skirt(.85, .16, (.1, .45), 40)
    for i, q in ((1, [(16, .60, .32), (10, 1.0, .08), (4, 1.45, .05), (0, 1.6, .05)]), (2, [(-34, .60, .32), (-30, 1.0, .08), (-20, 1.45, .05), (-16, 1.6, .05)]), (8, [(80, .55, .36), (96, .95, .14), (118, 1.4, .06), (126, 1.55, .06)]), (3, [(-76, .55, .36), (-96, .95, .16), (-122, 1.4, .08), (-132, 1.55, .08)]), (7, [(122, .5, .46), (146, 1.0, .28), (166, 1.5, .16), (172, 1.62, .14)]), (4, [(-118, .5, .46), (-142, 1.0, .30), (-160, 1.5, .20), (-168, 1.62, .18)]), (6, [(160, .5, .54), (176, 1.0, .46), (-174, 1.55, .40), (-170, 1.65, .40)]), (5, [(-160, .5, .50), (-172, 1.0, .36), (178, 1.55, .26), (176, 1.65, .26)])): p.arm8(i, q)
    p.cloth(ST, (0, .35, 0), swirl=-10); p.feel([(.5, .8, .1), (.6, 1.6, .1)], [(-.4, .85, 0), (-.3, 1.7, .1)])
def k_stab2(p):     # the cloth has arrived: one spiral round him
    p.skirt(1.0, .12, (.1, -.10), 80); T.swirl8(p, 78, lambda i: (1.25 if i in (3, 4, 5) else 1.0, .10 if i in (5, 6) else .02, .20 if i in (6, 7) else 0, 0))
    p.cloth(ST, (0, -.05, 0), swirl=-46); p.feel([(.9, .1, .1), (1.6, -.5, .2)], [(-.5, .8, 0), (-.2, 1.7, .1)])
KEYS.update(stab=('stab', .22, k_stab), stab2=('stab', .33, k_stab2))
GOAL['stab'] = shot([(0, '@idle', 'f'), (.09, '@idle', 'f'), (.21, 'stab', 'a'), (.35, 'stab2', 'f'), (.60, '@idle', 'f')], [(0, '@idle', 'f'), (.11, '@idle', 'f'), (.22, 'stab', 'a'), (.37, 'stab2', 'f'), (.60, '@idle', 'f')], lambda i, t: (1 - sm(.075, .125, t) if i in (0, 1, 7, 2) else 1 - sm(.115, .16, t)) + sm(.54, .60, t), .035)
#@ rip
# begins with the prongs hooked into the enemy in front of him; one long haul back past the picked still (0.1), held to 0.2, and on into the stance, where the trident is behind him anyway
HOOK = dict(hip=(.05, -.34, -.34), hips=(34, 4, 6), spine=(28, -2, 0), look=(0, -8), clavR=(16, -4), clavL=(14, 0), axis=(-8, -22), roll=(0,), handR=pol((-.04, -.52, -.30)), gripR=(-.40,), poleR=pol((-.7, .3, .2)), awayR=(-.1, -.1, -.6), handL=pol((.10, -.58, -.06)), pointL=pol((-.05, -1, .1)), palmL=pol((-.3, 0, -.9)), poleL=pol((.4, .1, -.9)), fistL=(.05,))
def rip():
    b = still('B_rip'); d = dict(hip=(.04, .30, -.24), hips=(6, 16, -46), spine=(4, -12, -62), look=(0, -8), clavR=(-22, 8), clavL=(14, 2), crown=(14, -6), handL=pol((.02, -.54, .02)), poleL=pol((.1, -.2, -.95)), fistL=(.5,), awayR=(-.1, -.1, -.5))
    p1 = {**b, **d}; p2 = {**p1, 'hip': (.03, .37, -.26), 'hips': (2, 17, -50), 'spine': (0, -12, -66), 'axis': (-122, 16), 'handL': pol((-.44, .16, -.05)), 'stern': (1,), 'fistL': (.8,)}      # the free hand comes round in front of the chest, not through the shoulder
    return seq(.55, (.095, p1, 'G'), (.135, {**p1, 'hip': (.035, .335, -.25), 'hips': (4, 16, -48), 'spine': (2, -12, -64), 'axis': (-119, 16), 'handL': pol((-.36, -.26, -.08)), 'fistL': (.65,)}, 'a'), (.22, p2, 'a'), (.31, {**p2, 'axis': (-134, 12), 'hips': (10, 10, -36), 'spine': (10, -7, -46), 'hip': (.02, .26, -.29)}, 'a'), begin=HOOK, off=dict(hip=-.012, hips=-.006, clavR=.008, crown=.02, stern=.02, fistL=.02), quick=lambda t: 1 + .9 * (1 - sm(.08, .22, t)))
DEF['rip'] = rip
RI = {'C': [(0, .36, 1.26), (-.06, .66, 1.08), (-.20, .94, .94), (-.42, 1.18, .84)], 'L1': [(.32, .36, 1.32), (.48, .66, 1.20), (.52, 1.00, 1.08), (.42, 1.34, .98)], 'L2': [(.52, .22, 1.48), (.82, .44, 1.48), (1.02, .74, 1.46), (1.10, 1.08, 1.42)], 'L3': [(.62, .06, 1.72), (.96, .16, 1.94), (1.26, .36, 2.12), (1.48, .66, 2.24)], 'R1': [(-.34, .30, 1.26), (-.66, .44, 1.08), (-.98, .48, .94), (-1.28, .40, .84)], 'R2': [(-.52, .12, 1.38), (-.86, .06, 1.26), (-1.16, -.12, 1.14), (-1.38, -.38, 1.04)], 'R3': [(-.62, -.04, 1.56), (-.96, -.26, 1.50), (-1.20, -.58, 1.40), (-1.30, -.98, 1.30)]}
def k_rip(p):       # arms in front hold the ground where they were, the others are dragged round behind him
    p.skirt(1.05, .12, (0, -.15), -65); keep = KEY['stand']['tent']
    for i in (1, 2, 8, 3): p.arm8(i, [tuple(x) for x in keep[i - 1][2:]], None, True)
    for i, q in ((7, [(100, .5, .40), (84, .95, .12), (62, 1.35, .05), (52, 1.5, .05)]), (6, [(146, .5, .40), (122, .95, .14), (98, 1.4, .06), (88, 1.55, .06)]), (5, [(-164, .5, .40), (172, .95, .14), (146, 1.4, .06), (134, 1.55, .06)]), (4, [(-118, .5, .40), (-134, .95, .14), (-160, 1.4, .06), (-172, 1.55, .06)])): p.arm8(i, q)
    p.cloth(RI, swirl=-20); p.feel([(.8, -.4, .1), (1.0, -1.3, .3)], [(-.6, .7, 0), (-1.4, .9, .1)])
KEYS['rip'] = ('rip', .12, k_rip)
GOAL['rip'] = shot([(0, '@idle', 'g'), (.10, 'rip', 'a'), (.24, 'rip', 'f'), (.55, '@idle', 'f')], [(0, '@idle', 'f'), (.03, '@idle', 'f'), (.17, 'rip', 'a'), (.27, 'rip', 'f'), (.55, '@idle', 'f')], lambda i, t: 1 if i in (0, 1, 7, 2) else 1 - sm(.02, .10, t) + sm(.49, .55, t))
#@ attack1
# a short straight thrust. The swing to the front is over early; he waits coiled, dead still, then the point is simply there (0.50)
COIL1 = dict(hip=(-.02, .20, -.38), hips=(22, -4, -30), spine=(20, 2, -30), look=(0, -4), clavR=(-22, 2), clavL=(14, 0), axis=(-4, -3), handR=pol((-.24, .12, -.30)), gripR=(-.12,), poleR=pol((-.5, .7, .1)), awayR=(-.2, -.1, -.5), handL=pol((.06, -.56, -.16)), onL=(0,), gripL=(-.5,), crown=(-10, 10))
HIT1 = dict(hip=(.06, -.50, -.36), hips=(34, 8, 16), spine=(26, -6, 16), look=(0, -5), clavR=(24, -2), clavL=(-10, 0), axis=(0, -7), handR=pol((.03, -.50, -.18)), gripR=(-.50,), poleR=pol((-.7, .1, .2)), awayR=(0, -.1, -.6), handL=pol((.34, .10, -.44)), pointL=pol((.4, .5, -.7)), palmL=pol((-.5, .3, -.6)), poleL=pol((.7, .5, .3)), crown=(8, -4))
DEF['attack1'] = lambda: seq(1.56, (.24, COIL1, 'f'), (.435, {**COIL1, 'hip': (-.02, .23, -.39), 'spine': (20, 2, -32)}, 'f'), (.495, HIT1, 'h'), (.62, {**HIT1, 'hip': (.06, -.53, -.37)}, 'f'), (1.02, {'axis': (-150, 2), 'hip': (0, .08, -.31)}, 'a'), off=dict(hip=-.012, hips=-.006, handR=.004, axis=.0), hem=1.6, settle=.5)
def k_att1(p):
    p.skirt(.80, .12, (.05, .30), 14); keep = KEY['stand']['tent']
    for i, q, c in ((1, [(16, .56, .30), (12, .96, .08), (6, 1.36, .05)], (-.35, .08, 'floor')), (2, [(-28, .56, .30), (-24, .96, .08), (-16, 1.36, .05)], (.35, .08, 'floor')), (8, [(78, .52, .32), (92, .90, .10), (108, 1.24, .05)], (.35, .09, 'floor')), (3, [(-76, .52, .32), (-92, .90, .10), (-110, 1.24, .05)], (-.35, .09, 'floor')), (7, [(120, .5, .36), (138, .92, .16), (154, 1.35, .08)], None), (4, [(-118, .5, .36), (-136, .92, .16), (-150, 1.35, .08)], None), (6, [(160, .5, .42), (172, .92, .22), (180, 1.4, .12)], None), (5, [(-160, .5, .42), (-170, .92, .22), (-178, 1.4, .12)], None)): p.arm8(i, q, c)
    p.cloth(SETTLE, (0, .34, .22)); p.feel([(.45, .8, 0), (.7, 1.6, 0)], [(-.45, .8, 0), (-.7, 1.6, 0)])
KEYS['att1'] = ('attack1', .52, k_att1)
front4 = lambda i: i in (0, 1, 7, 2)
GOAL['attack1'] = shot([(0, '@idle', 'f'), (.42, '@idle', 'f'), (.52, 'att1', 'a'), (.68, 'att1', 'f'), (1.15, '@idle', 'f'), (1.56, '@idle', 'f')], [(0, '@idle', 'f'), (.42, '@idle', 'f'), (.52, 'att1', 'a'), (.70, 'att1', 'f'), (1.1, '@idle', 'f'), (1.56, '@idle', 'f')], lambda i, t: 1 - sm(.42, .47, t) + sm(1.05, 1.15, t))
#@ attack2
# a low sweep from behind: he only turns further away and waits, then the trident passes at knee height from his right to his left; the prongs are in front of him at 0.50
COIL2 = dict(hip=(-.05, .16, -.42), hips=(26, -6, -34), spine=(24, 4, -38), look=(0, -4), clavR=(-24, 0), clavL=(18, 0), axis=(-176, 4), handR=pol((-.34, .24, -.34)), gripR=(-.10,), poleR=pol((-.5, .5, .4)), handL=pol((.02, -.56, -.20)), crown=(-10, 10))
HIT2 = dict(hip=(.03, -.22, -.44), hips=(32, 4, 14), spine=(28, 4, 16), look=(0, -8), clavR=(18, -2), clavL=(-6, 0), axis=(-6, -7), handR=pol((.02, -.54, -.27)), gripR=(-.34,), poleR=pol((-.7, .1, .4)), awayR=(-.1, -.1, -.6), handL=pol((.40, .00, -.36)), pointL=pol((.6, .3, -.6)), palmL=pol((-.5, .2, -.8)), poleL=pol((.7, .5, .3)))
END2 = {**HIT2, 'hip': (.06, -.20, -.43), 'hips': (30, 6, 34), 'spine': (26, 6, 34), 'axis': (62, -4), 'handR': pol((.26, -.48, -.25)), 'handL': pol((.36, .20, -.36))}
DEF['attack2'] = lambda: seq(1.56, (.26, COIL2, 'f'), (.415, {**COIL2, 'hips': (26, -6, -36)}, 'f'), (.50, HIT2, 'a'), (.575, END2, 'h'), (.68, {**END2, 'axis': (66, -4)}, 'f'), (1.06, {'axis': (-146, 1), 'hip': (0, .07, -.31)}, 'a'), off=dict(hip=-.02, hips=-.012, spine=-.006), hem=1.8, settle=.5)
def k_att2(p):
    p.skirt(.86, .12, (0, .08), 62); T.swirl8(p, 58, lambda i: (1.12 if i in (3, 4, 5) else .98, .06 if i in (5, 6) else .02, 0, 0))
    p.cloth(SETTLE, (0, .12, .16), swirl=-40); p.feel([(.8, .2, 0), (1.4, -.4, 0)], [(-.3, .8, 0), (.2, 1.6, 0)])
KEYS['att2'] = ('attack2', .58, k_att2)
GOAL['attack2'] = shot([(0, '@idle', 'f'), (.42, '@idle', 'f'), (.60, 'att2', 'a'), (.72, 'att2', 'f'), (1.2, '@idle', 'f'), (1.56, '@idle', 'f')], [(0, '@idle', 'f'), (.42, '@idle', 'f'), (.60, 'att2', 'a'), (.72, 'att2', 'f'), (1.15, '@idle', 'f'), (1.56, '@idle', 'f')], lambda i, t: 1 if i in (0, 1) else 1 - sm(.43, .50, t) + sm(1.1, 1.2, t))
#@ shroud_idle
# closed: a bell that breathes. The trident lies along his back under the cloak, the free hand on the light
SH = dict(hip=(0, .04, -.14), hips=(12, 0, -4), spine=(16, 0, -6), look=(0, -8), head=(6, 0, 0), clavR=(16, -3), clavL=(18, -3), axis=(-168, -13), handR=pol((-.06, -.02, -.56)), gripR=(-.52,), poleR=pol((-.2, .6, .3)), awayR=(-.3, -.1, -.5), stern=(1,), fistL=(.8,), crown=(-10, 12))
TS = 2.4
def shroud_idle():
    b = lambda t, lag=0, n=1: wave(t - lag, TS / n) - wave(-lag, TS / n); s = {k: A(v, float) for k, v in SH.items()}
    return clip(TS, True, carried=True, **{**{k: tuple(v) for k, v in SH.items()}, 'hip': lambda t: s['hip'] + A([0, 0, .03 * b(t)]), 'hips': lambda t: s['hips'] + A([.8 * b(t, .1), 0, 1.5 * b(t, .3)]), 'spine': lambda t: s['spine'] + A([-2.5 * b(t, .15), 0, -1.5 * b(t, .3)])})
DEF['shroud_idle'] = shroud_idle
CLOSED = {'C': [(0, .32, 1.19), (0, .43, .88), (0, .50, .56), (0, .56, .26)], 'L1': [(.40, .20, 1.33), (.50, .10, 1.00), (.48, -.08, .68), (.42, -.24, .38)], 'L2': [(.46, -.12, 1.46), (.38, -.42, 1.10), (.20, -.54, .76), (.04, -.60, .44)], 'L3': [(.38, -.16, 1.71), (.18, -.46, 1.47), (-.12, -.56, 1.18), (-.32, -.54, .90)],
          'R1': [(-.40, .20, 1.33), (-.50, .10, 1.00), (-.48, -.08, .68), (-.42, -.22, .38)], 'R2': [(-.46, -.10, 1.46), (-.40, -.34, 1.10), (-.24, -.44, .76), (-.08, -.50, .44)], 'R3': [(-.38, -.13, 1.71), (-.20, -.38, 1.47), (.08, -.47, 1.18), (.26, -.46, .90)]}
def k_shroud(p):
    p.skirt(.58, .10, (0, .06), 0, .03)
    for i, a, m in ((1, 22, 1), (2, -22, -1), (8, 64, 1), (3, -66, -1), (7, 110, 1), (4, -110, -1), (6, 156, 1), (5, -156, -1)): p.arm8(i, [(a, .46, .32), (a + 10 * m, .66, .08), (a + 34 * m, .84, .05)], (.55 * m, .10, 'floor'))
    p.cloth(CLOSED, (0, .06, 0)); p.feel([(.35, .75, -.15), (.6, 1.4, -.35)], [(-.35, .75, -.15), (-.6, 1.4, -.35)])
KEYS['shroud'] = ('shroud_idle', 0, k_shroud); GOAL['shroud_idle'] = drift('shroud', TS, 1, {'cloak': A([0, .006, .016, .028, .040]), 'skirt': A([0, .012, .030, .050]), 'fil': A([0, .05, .10])}, [0, 1.6, 3.1, 4.7, .8, 2.4, 3.9, 5.5], .05, pulse=.25)
#@ shroud_glide
# the closed bell on its way: narrower than the glide, all arms drawn out behind him in one quick wave
TV = .8
def shroud_glide():
    w = lambda t, ph=0, n=1: wave(t, TV / n, ph)
    return clip(TV, True, carried=True, **{**{k: tuple(v) for k, v in SH.items()}, 'hip': lambda t: A([.010 * w(t), .10, -.24 + .010 * w(t, .1, 2)]), 'hips': lambda t: A([36, 0, 1.5 * w(t)]), 'spine': lambda t: A([22 + .8 * w(t, .2, 2), 0, -2 - 2 * w(t)]), 'look': (0, -6), 'head': (0, 0, 0), 'axis': lambda t: A([-168 + w(t, .1), 1]), 'crown': (-14, 14)})
DEF['shroud_glide'] = shroud_glide
def k_shroudg(p):
    p.skirt(.46, .24, (0, .62))
    for i, q in ((1, [(74, .34, .52), (138, .50, .30), (164, .95, .16)]), (2, [(-74, .34, .52), (-138, .50, .30), (-164, .95, .16)]), (8, [(96, .36, .48), (146, .58, .24), (166, 1.1, .12)]), (3, [(-96, .36, .48), (-146, .58, .24), (-166, 1.1, .12)]), (7, [(134, .44, .46), (160, .85, .24), (170, 1.35, .14)]), (4, [(-134, .44, .46), (-160, .85, .24), (-170, 1.35, .14)]), (6, [(164, .5, .50), (174, .95, .32), (177, 1.5, .24)]), (5, [(-164, .5, .50), (-175, .95, .30), (-179, 1.5, .20)])): p.arm8(i, q)
    p.cloth(CLOSED, (0, .42, .10)); p.feel([(.26, .8, -.1), (.36, 1.6, -.2)], [(-.26, .8, -.1), (-.34, 1.6, -.2)])
KEYS['shroudg'] = ('shroud_glide', 0, k_shroudg); GOAL['shroud_glide'] = drift('shroudg', TV, 1, {'cloak': A([0, .006, .018, .034, .052]), 'skirt': A([0, .012, .030, .050]), 'fil': A([0, .06, .13])}, [0, 3.14, .7, 3.84, 1.4, 4.5, 2.1, 5.2], .13, lag=1.2)
#@ shroud_in
# 0.2 s: the wings go over the shoulders and shut
DEF['shroud_in'] = lambda: seq(.20, (.10, {**SH, 'hip': (0, .05, -.28), 'stern': (.6,), 'spine': (26, 0, -10)}, 'a'), end=SH, quick=lambda t: 2.6, settle=.10, hem=.3)
def k_over(p):
    p.skirt(.74, .09, (0, .05), 0, .04); keep = KEY['stand']['tent']
    for i in range(1, 9): p.arm8(i, [tuple(x) for x in keep[i - 1][2:]], None, True)
    p.cloth({'C': [(0, .34, 1.22), (0, .50, .92), (0, .60, .62), (0, .68, .34)], '1': [(.42, .24, 1.36), (.62, .24, 1.06), (.70, .14, .76), (.68, .02, .48)], '2': [(.56, .00, 1.52), (.66, -.30, 1.26), (.56, -.56, .98), (.40, -.76, .72)], '3': [(.52, -.12, 1.78), (.50, -.48, 1.68), (.30, -.76, 1.44), (.10, -.90, 1.16)]}); p.feel([(.38, .72, -.12), (.75, 1.3, -.3)], [(-.38, .72, -.12), (-.75, 1.3, -.3)])
KEYS['over'] = ('shroud_in', .09, k_over)
GOAL['shroud_in'] = shot([(0, '@idle', 'g'), (.075, 'over', 'a'), (.16, '@shroud_idle', 'f'), (.20, '@shroud_idle', 'f')], [(0, '@idle', 'f'), (.18, '@shroud_idle', 'f'), (.20, '@shroud_idle', 'f')], lambda i, t: 0, end='@shroud_idle')
#@ flare
# from the closed bell everything at once: the picked still stands after a tenth of a second
def flare():
    b = {**still('A_burst'), 'crown': (14, 8), 'clavR': (4, 6), 'clavL': (4, 6)}
    return seq(.50, (.075, b, 'G'), (.20, {**b, 'hip': (0, -.06, -.36), 'spine': (12, 0, 0)}, 'a'), (.36, {'axis': (-140, 6), 'handR': pol((-.36, -.04, -.40)), 'hip': (0, .03, -.31)}, 'a'), begin={**SH, 'hip': (0, .04, -.24)}, quick=lambda t: 1 + 2.6 * (1 - sm(.09, .22, t)), off=dict(hip=-.02, hips=-.015), hem=.6)
DEF['flare'] = flare
KEYS['burst'] = ('flare', .10, as_still('A_burst'))
GOAL['flare'] = shot([(0, '@shroud_idle', 'g'), (.055, 'burst', 'a'), (.20, 'burst', 'f'), (.50, '@idle', 'f')], [(0, '@shroud_idle', 'g'), (.075, 'burst', 'a'), (.20, 'burst', 'f'), (.50, '@idle', 'f')], lambda i, t: sm(.44, .5, t), start='@shroud_idle')
#@ ink
# the trident swings up behind him and comes over in one arc into the ground (0.3); the cloak winds after it
def ink():
    b = {**still('B_ink'), 'awayR': (.10, 0, -.50), 'clavR': (14, 0), 'clavL': (-8, 0), 'crown': (10, -4)}; up = dict(hip=(-.05, .22, -.20), hips=(6, -10, -26), spine=(2, -6, -34), look=(4, -4), clavR=(-16, 14), clavL=(20, 0), axis=(-160, 44), handR=pol((-.44, .10, .10)), gripR=(-.20,), poleR=pol((-.6, .6, -.3)), awayR=(-.1, .1, .3), handL=pol((.14, -.56, .06)), pointL=pol((.1, -1, .2)), crown=(-8, 10))
    return seq(.75, (.155, up, 'f'), (.235, {**b, 'axis': (-46, 24), 'handR': pol((-.10, -.46, .20)), 'hip': (.03, -.06, -.18), 'hips': (14, 10, 6), 'spine': (14, 6, 6), 'awayR': (.05, -.3, .0)}, 'a'), (.295, b, 'h'), (.43, {**b, 'hip': (.10, .00, -.30)}, 'f'), (.60, {'axis': (-120, 0), 'hip': (.02, .05, -.30)}, 'a'), off=dict(hip=-.01, hips=-.01), hem=1.4, quick=lambda t: 1 + .8 * sm(.16, .22, t) * (1 - sm(.34, .44, t)))
DEF['ink'] = ink
def k_loose(p):      # the mantle is wound one way by the blow and the other way in the stance: it has to open wide in between, or the hem flips over
    p.skirt(1.0, .16, (0, .05), -12, .04); keep = KEY['stand']['tent']
    for i in range(1, 9): p.arm8(i, [tuple(x) for x in keep[i - 1][2:]], None, True)
    p.cloth({'C': [(0, .36, 1.28), (0, .68, 1.08), (0, .98, .88), (0, 1.22, .68)], '1': [(.30, .32, 1.30), (.50, .60, 1.15), (.65, .90, 1.0), (.70, 1.15, .80)], '2': [(.52, .20, 1.46), (.86, .38, 1.36), (1.08, .56, 1.20), (1.2, .65, .98)], '3': [(.62, .08, 1.68), (1.0, .14, 1.64), (1.28, .18, 1.52), (1.46, .10, 1.32)]}); p.feel([(.40, .68, -.12), (.85, 1.2, -.3)], [(-.40, .68, -.12), (-.85, 1.2, -.3)])
KEYS['ink'] = ('ink', .32, as_still('B_ink')); KEYS['loose'] = ('ink', .59, k_loose)
GOAL['ink'] = shot([(0, '@idle', 'f'), (.13, '@idle', 'f'), (.275, 'ink', 'a'), (.43, 'ink', 'f'), (.58, 'loose', 'a'), (.75, '@idle', 'f')], [(0, '@idle', 'f'), (.13, '@idle', 'f'), (.32, 'ink', 'a'), (.46, 'ink', 'f'), (.75, '@idle', 'f')], lambda i, t: 1 - sm(.12, .2, t) + sm(.68, .75, t))
#@ dark
# he goes down into his mantle, then rises and turns out of it, the trident going round over his head; at 0.4 he stands full height and the dark falls
def dark():
    b = {**still('B_dark'), 'crown': (16, 4), 'clavR': (0, 16), 'clavL': (0, 16)}; low = dict(hip=(0, .06, -.41), hips=(34, 6, -26), spine=(32, 4, -30), look=(0, -20), axis=(-150, -4), handR=pol((-.36, -.02, -.44)), handL=pol((.02, -.50, -.30)), crown=(-12, 12), clavL=(16, 0))
    return seq(.85, (.15, low, 'f'), (.29, {**b, 'hip': (0, .02, -.08), 'hips': (8, -4, 4), 'spine': (4, 8, 12), 'axis': (-96, 10), 'handR': pol((-.24, -.34, .26)), 'gripR': (.04,), 'poleR': pol((-.7, .1, -.3)), 'onL': (0,), 'handL': pol((.10, -.44, .30)), 'pointL': pol((-.3, -.4, .8))}, 'a'), (.395, b, 'h'), (.54, {**b, 'hip': (0, 0, .12)}, 'f'), (.655, {'axis': (-134, 5), 'handR': pol((-.44, -.34, -.02)), 'awayR': (-.1, -.6, .05), 'poleR': pol((-.7, .3, -.2)), 'hip': (0, .04, -.10), 'gripR': (.05,)}, 'a'), (.76, {'axis': (-148, 4), 'hip': (0, .05, -.27)}, 'a'), off=dict(hip=-.012, hips=-.006), hem=.6, quick=lambda t: 1 + .7 * sm(.22, .3, t) * (1 - sm(.44, .54, t)))
DEF['dark'] = dark
KEYS['dark'] = ('dark', .42, as_still('B_dark'))
GOAL['dark'] = shot([(0, '@idle', 'f'), (.14, '@idle', 'f'), (.375, 'dark', 'a'), (.56, 'dark', 'f'), (.85, '@idle', 'f')], [(0, '@idle', 'f'), (.14, '@idle', 'f'), (.41, 'dark', 'a'), (.56, 'dark', 'f'), (.85, '@idle', 'f')], lambda i, t: 1 - sm(.14, .24, t) + sm(.78, .85, t))
#@ stunned
# heavy and adrift: the head hangs, the trident sags behind him, everything sways a beat behind the body
TD = 2.6
def stunned():
    w = lambda t, ph=0, n=1: wave(t, TD / n, ph)
    return clip(TD, True, carried=True, hip=lambda t: A([.07 * w(t), .06 + .05 * w(t, .25), -.34 + .02 * w(t, .1, 2)]), hips=lambda t: A([22 + 4 * w(t, .15), 7 * w(t, -.05), 5 * w(t, .1)]), spine=lambda t: A([30 + 5 * w(t, .05), 9 * w(t, -.15), -8 + 7 * w(t)]), look=lambda t: A([6 + 16 * w(t, -.22), -46 + 7 * w(t, -.45)]), head=lambda t: A([0, 14 * w(t, -.22), 0]), clavR=(4, -10), clavL=(4, -10), crown=lambda t: A([-14 + 2 * w(t), 10]),
        axis=lambda t: A([-150 + 7 * w(t, -.18), -11 + 2 * w(t, -.3)]), handR=lambda t: pol((-.20, .02, -.58)) + A([5 * w(t, -.15), 2 * w(t), 0]), gripR=(-.02,), poleR=pol((-.6, .6, .1)), handL=lambda t: pol((.12, -.20, -.60)) + A([12 * w(t, -.2), 3 * w(t, -.1), 0]), pointL=pol((-.05, -.25, -1)), palmL=pol((-.9, .3, -.1)), poleL=pol((.7, .7, .1)), fistL=(.30,), hem=.8)
DEF['stunned'] = stunned
LIMP = {'C': [(0, .27, 1.22), (0, .38, .92), (0, .48, .62), (0, .56, .34)], '1': [(.25, .28, 1.22), (.37, .40, .92), (.46, .49, .62), (.54, .56, .36)], '2': [(.46, .20, 1.32), (.62, .27, 1.04), (.74, .29, .78), (.82, .28, .54)], '3': [(.55, .08, 1.48), (.74, .07, 1.26), (.87, .03, 1.02), (.94, -.04, .78)]}
def k_stun(p):
    p.skirt(.90, .07, (0, .04), 0, .05)
    for i, q, c in ((1, [(20, .56, .28), (32, .92, .07), (26, 1.32, .05)], (.30, .10, 'floor')), (2, [(-22, .56, .28), (-14, .92, .07), (-26, 1.32, .05)], (-.30, .10, 'floor')), (8, [(68, .56, .28), (58, .95, .07), (66, 1.38, .05)], None), (3, [(-66, .56, .28), (-78, .95, .07), (-70, 1.38, .05)], None), (7, [(112, .54, .28), (122, .95, .07), (114, 1.40, .05)], None), (4, [(-114, .54, .28), (-104, .95, .07), (-112, 1.40, .05)], None), (6, [(156, .54, .28), (148, .95, .07), (156, 1.42, .05)], None), (5, [(-158, .54, .28), (-168, .95, .07), (-160, 1.42, .05)], None)): p.arm8(i, q, c)
    p.cloth(LIMP, (0, 0, -.08)); p.feel([(.35, .5, -.35), (.7, .9, -.8)], [(-.35, .5, -.35), (-.7, .9, -.8)])
KEYS['stun'] = ('stunned', 0, k_stun); GOAL['stunned'] = drift('stun', TD, 1, {'cloak': A([0, .012, .030, .055, .085]), 'skirt': A([0, .008, .020, .034]), 'fil': A([0, .06, .13])}, [0, .8, 1.6, 2.4, 3.1, 3.9, 4.7, 5.5], .09, lag=1.0)
#@ die
# he goes down into his own mantle as into deep water. The ground is the face of the water: what has gone under is under the ground, the cloak floats out round the place and closes over it last
def die():
    jolt = dict(hip=(0, .16, -.20), hips=(-2, 6, -10), spine=(-20, 4, -10), look=(0, 24), head=(0, 8, 0), clavR=(-14, 14), clavL=(-14, 14), axis=(-150, -8), handR=pol((-.40, -.02, -.40)), handL=pol((.42, -.30, .06)), pointL=pol((.4, -.6, .6)), palmL=pol((0, .6, .7)), fistL=(.05,), crown=(16, 0))
    down = dict(hip=(0, .06, -.30), hips=(4, 0, -4), spine=(8, 0, -6), look=(0, 12), clavR=(0, -6), clavL=(4, 24), axis=(-155, 6), handR=pol((-.20, -.04, -.55)), handL=pol((.10, -.26, .52)), pointL=pol((-.1, -.2, 1)), palmL=pol((0, 1, .1)), fistL=(.12,), crown=(-6, 8))
    gone = dict(down, spine=(30, 0, -6), hips=(8, 0, -4), look=(0, -60), handL=pol((.05, -.30, -.30)), pointL=pol((-.2, -.3, .8)), fistL=(.5,), clavL=(4, 0), axis=(-155, 0)); f = ch((0, 0), (.20, 0, 'f'), (.62, .62), (1.22, 1.78, 'f'), (1.6, 1.80, 'f'))
    return seq(1.6, (.15, jolt, 'f'), (.62, down, 'a'), (.95, down, 'f'), (1.30, gone, 'f'), end=gone, floor=f, hem=.5)
DEF['die'] = die
RIB = {'C': 180, 'L1': 126, 'L2': 72, 'L3': 6, 'R1': -126, 'R2': -72, 'R3': -6}
def lily(root, L, turn=0., rim=.07):
    """The cloak afloat: ribs spread all round the place where he sinks; as the shoulders go under it is drawn to the middle and shuts."""
    n = H.ORDER; c = root[:, :2].mean(0); X = np.zeros((len(n), 5, 3)); X[:, 0] = root
    for i, x in enumerate(n):
        zr = root[i, 2]; r0 = np.linalg.norm(root[i, :2] - c); l = np.r_[0, np.cumsum(L[i])]; k = float(sm(-.05, .45, zr))
        for j in range(1, 5):
            a = np.radians(RIB[x] + turn * (j / 4) ** 1.3); e = A([np.sin(a), -np.cos(a)]); z = rim + .012 * ((i * 3) % 7) / 7 * j
            d = max(zr - z, 0); up = A([*(c + e * (r0 + np.sqrt(max(l[j] ** 2 - (d * (j / 4)) ** 2, .01)))), zr - d * (j / 4) ** .8]); need = max(z - zr, 0)
            lo = A([*(c + e * (.03 + l[j] - need)), z]) if l[j] > need else A([*(root[i, :2] + (c + e * .03 - root[i, :2]) * l[j] / (need + 1e-9)), zr + l[j]]); X[i, j] = up * k + lo * (1 - k)
    return X
def sinking(cloak, tent_down=lambda t: 0., keys_=(), start='@idle', end=None):
    """World goal of a clip that goes through the ground: mantle, arms and feelers by water(), the cloak by its own function (t, fr, root, L) -> world."""
    def g(p, K0, L):
        place(p, CL['idle'], 0); R0, o0 = frame(p, 'hips'); z0 = o0[2]; p.clear(); mix = lambda g, t: K0[g] if not end else K0[g] * (1 - sm(.35, .8, t)) + KEY[end][g] * sm(.35, .8, t)
        def goal(g, t, fr, root):
            if g == 'cloak': return cloak(t, fr, root, L['cloak'])
            R, o = fr[GR[g][1]]
            if g == 'fil': return mix(g, t) @ R.T + o
            G = (mix(g, t) @ R0.T + A([o[0], o[1], z0])) if g == 'skirt' else mix(g, t).copy(); G[..., 2] -= tent_down(t); return water(G, root, L[g])
        pins = lambda g, t: (None, None); return goal, pins, lambda t: KEY['stand']['roll'], lambda t: K0['fin']
    g.want = sorted({start, *keys_} | ({end} if end else set())); g.start, g.end, g.world = start, end, True; return g
def die_cloak(t, fr, root, L):
    R, o = fr['chest']; k = float(sm(.12, .50, t)); G = (KEY['@idle']['cloak'] * (1 - k) + KEY['aloft']['cloak'] * k) @ R.T + o; w = float(sm(.80, 1.20, t)); G[..., 2] = np.maximum(G[..., 2], .24); return G * (1 - w) + lily(root, L, 60 * float(sm(.8, 1.5, t)), .07 + .16 * (1 - float(sm(1.0, 1.4, t)))) * w      # first it stays up where he was, then it comes down over the place from all sides
def k_aloft(p):
    p.skirt(.90, .10, (0, .05)); keep = KEY['stand']['tent']
    for i in range(1, 9): p.arm8(i, [tuple(x) for x in keep[i - 1][2:]], None, True)
    p.cloth({'C': [(0, .36, 1.44), (0, .66, 1.56), (0, .94, 1.60), (0, 1.20, 1.56)], '1': [(.34, .34, 1.46), (.64, .56, 1.58), (.88, .76, 1.62), (1.08, .94, 1.58)], '2': [(.54, .14, 1.58), (.88, .16, 1.70), (1.18, .16, 1.76), (1.44, .14, 1.72)], '3': [(.62, -.04, 1.76), (.94, -.20, 1.92), (1.20, -.42, 1.98), (1.40, -.70, 1.94)]}); p.feel([(.5, .7, .1), (1.0, 1.2, .2)], [(-.5, .7, .1), (-1.0, 1.2, .2)])
KEYS['aloft'] = ('die', .55, k_aloft)
GOAL['die'] = sinking(die_cloak, lambda t: 1.2 * float(sm(.90, 1.35, t)), ('aloft',))
#@ recall
# 8 s: the cloak shuts round the light he carries and he sinks with it, slowly; from 7.2 on he is under the ground
def recall():
    a = {**SH, 'spine': (22, 0, -6), 'look': (0, -34), 'head': (0, 0, 0)}; f = ch((0, 0), (1.3, 0, 'f'), (4.4, .45), (6.0, 1.05), (7.15, 2.15, 'f'), (8, 2.2, 'f')); w = lambda t: float(sm(1, 2, t)) * wave(t, 2.6)
    c = seq(8., (.55, {**a, 'hip': (0, .04, -.10), 'spine': (12, 0, -6), 'look': (0, -14), 'stern': (1,)}, 'a'), (1.4, a, 'f'), end=a, floor=lambda t: f(t) + A([.015 * w(t)]), hem=0); return c
DEF['recall'] = recall
def bell_cloak(t, fr, root, L): R, o = fr['chest']; k = float(sm(.25, 1.15, t)); m = float(np.sin(np.pi * sm(.0, 1.1, t))); return (KEY['@idle']['cloak'] * (1 - k) + KEY['shroud']['cloak'] * k + unit3(KEY['shroud']['cloak']) * (.20 * m * A([0, .2, .5, .8, 1]))[None, :, None]) @ R.T + o
def unit3(X): v = (X - X[:, :1].mean(0)) * [1, 1, 0]; return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-6)
GOAL['recall'] = sinking(bell_cloak, lambda t: 1.0 * float(sm(6.4, 7.15, t)), ('shroud',))
#@ spawn
# up out of the ground as a closed bell; near the top it opens and he is there
def spawn():
    f = ch((0, 2.35), (.03, 2.30), (.50, -.10, 'a'), (.60, -.10, 'f'), (.90, 0, 'f')); a = {**SH, 'spine': (14, 0, -6), 'look': (0, -20)}
    return seq(.90, (.42, a, 'a'), (.60, {'spine': (8, 0, -10), 'hips': (12, 0, -8), 'look': (0, 4), 'crown': (14, 0), 'handL': pol((.40, -.36, -.20)), 'hip': (0, .04, -.24)}, 'a'), begin=SH, floor=lambda t: np.maximum(f(t), 0), hem=.3, quick=lambda t: 1.5, settle=.2)
DEF['spawn'] = spawn
def k_open(p):
    p.skirt(.90, .16, (0, .05), 0, .06); keep = KEY['stand']['tent']
    for i in range(1, 9): p.arm8(i, [tuple(x) for x in keep[i - 1][2:]], None, True)
    p.cloth(T.TRAP, (0, 0, .05)); p.feel([(.6, .7, .1), (1.2, 1.2, .1)], [(-.6, .7, .1), (-1.2, 1.2, .1)])
KEYS['open'] = ('spawn', .60, k_open)
GOAL['spawn'] = shot([(0, '@shroud_idle', 'f'), (.40, '@shroud_idle', 'f'), (.60, 'open', 'f'), (.90, '@idle', 'f')], [(0, '@shroud_idle', 'f'), (.42, '@shroud_idle', 'f'), (.80, '@idle', 'f'), (.90, '@idle', 'f')], lambda i, t: sm(.82, .9, t), start='@shroud_idle')
#@ fidget1
# the light he carries: the hand goes to the breastbone, brings it out, he looks at it, and shuts it away
def fidget1():
    o = dict(handL=pol((-.04, -.60, -.02)), pointL=pol((-.25, -.95, .20)), palmL=pol((-.35, .25, .9)), poleL=pol((.7, .1, -.6)), clavL=(14, 0)); up = dict(hip=(0, .08, -.22), hips=(16, 0, -4), spine=(20, 0, 4), look=(-4, -30), crown=(6, 0))
    return seq(3.4, (.60, {**up, **o, 'stern': (1,), 'fistL': (.75,), 'look': (0, -26)}, 'f'), (.90, {**up, **o, 'stern': (1,), 'fistL': (.75,), 'look': (0, -26)}, 'f'), (1.45, {**up, **o, 'fistL': (.18,)}, 'f'), (2.15, {**up, **o, 'fistL': (.10,), 'hip': (0, .08, -.20), 'crown': (12, 0)}, 'f'), (2.60, {**up, **o, 'stern': (1,), 'fistL': (.85,), 'look': (0, -20)}, 'f'), off=dict(look=.05, fistL=.06), hem=.2, settle=.7)
DEF['fidget1'] = fidget1
def k_round(p):
    p.skirt(.80, .09, (0, .04), 0, .05); keep = KEY['stand']['tent']
    for i in range(1, 9): p.arm8(i, [tuple(x) for x in keep[i - 1][2:]], None, True)
    p.cloth({'C': [(0, .32, 1.22), (0, .50, .95), (0, .66, .72), (0, .82, .52)], '1': [(.32, .30, 1.28), (.54, .40, 1.02), (.70, .46, .78), (.84, .50, .58)], '2': [(.52, .10, 1.42), (.76, .04, 1.20), (.92, -.08, .98), (1.02, -.24, .80)], '3': [(.56, -.06, 1.66), (.78, -.30, 1.56), (.86, -.60, 1.40), (.82, -.88, 1.22)]}); p.feel([(.5, .7, 0), (1.0, 1.3, -.1)], [(-.5, .7, 0), (-1.0, 1.3, -.1)])
KEYS['round'] = ('fidget1', 1.8, k_round)
def curls(i, t): return 1.
GOAL['fidget1'] = shot([(0, '@idle', 'f'), (.35, '@idle', 'f'), (1.45, 'round', 'f'), (2.15, 'round', 'f'), (3.05, '@idle', 'f'), (3.4, '@idle', 'f')], [(0, '@idle', 'f'), (3.4, '@idle', 'f')], curls)
#@ fidget2
# one slow beat of a bell: he rises, the cloak fills and opens wide, hangs, and comes down round him with its edge last
def fidget2():
    lo = dict(hip=(0, .06, -.38), hips=(28, 0, -8), spine=(30, 0, -12), look=(0, -12), crown=(-8, 8)); hi = dict(hip=(0, .02, .02), hips=(6, 0, -6), spine=(-6, 0, -8), look=(0, 10), clavR=(-14, 10), clavL=(-14, 14), handL=pol((.46, -.22, -.14)), pointL=pol((.6, -.6, .1)), palmL=pol((-.2, .1, -1)), poleL=pol((.5, .5, -.5)), handR=pol((-.42, .04, -.36)), axis=(-140, 10), crown=(16, 0))
    return seq(3.6, (.55, lo, 'f'), (1.45, hi, 'f'), (1.85, {**hi, 'hip': (0, .02, -.02)}, 'f'), (2.75, {'hip': (0, .06, -.35), 'spine': (28, 0, -14)}, 'f'), off=dict(hip=-.06, hips=-.03, handL=.08, handR=.05, crown=.08), hem=.8, settle=.8)
DEF['fidget2'] = fidget2
def k_fill(p):
    p.skirt(1.0, .22, (0, 0), 0, .05); T.swirl8(p, 40, lambda i: (1.10, .10, .06, 0))
    p.cloth({'C': [(0, .38, 1.36), (0, .72, 1.28), (0, 1.02, 1.12), (0, 1.26, .92)], '1': [(.34, .36, 1.40), (.68, .60, 1.32), (.94, .78, 1.14), (1.12, .90, .92)], '2': [(.54, .16, 1.54), (.92, .16, 1.52), (1.22, .10, 1.38), (1.42, .02, 1.16)], '3': [(.62, -.04, 1.72), (.98, -.24, 1.80), (1.26, -.50, 1.74), (1.42, -.80, 1.58)]}); p.feel([(.8, .5, .1), (1.6, .8, .1)], [(-.8, .5, .1), (-1.6, .8, .1)])
KEYS['fill'] = ('fidget2', 1.6, k_fill)
GOAL['fidget2'] = shot([(0, '@idle', 'f'), (.55, '@idle', 'f'), (1.40, 'fill', 'f'), (1.95, 'fill', 'f'), (2.95, '@idle', 'f'), (3.6, '@idle', 'f')], [(0, '@idle', 'f'), (.7, '@idle', 'f'), (1.60, 'fill', 'f'), (1.95, 'fill', 'f'), (2.9, '@idle', 'f'), (3.6, '@idle', 'f')], lambda i, t: 1 - sm(.6, .9, t) + sm(2.9, 3.2, t))
#@ end
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; rig, o = bpy.data.objects['HadalRig'], bpy.data.objects['Hadal']; rig.animation_data_clear(); T0 = time.time()
    if a[0] == 'body':
        p = Body(rig, o); c = CL[a[2]]; views = [tuple(map(float, v.split(','))) for v in a[4].split(';')]; g = o.vertex_groups.new(name='solid'); nm = [x.name for x in o.vertex_groups]
        g.add([v.index for v in o.data.vertices if not any(nm[w.group].startswith(('cloak', 'skirt', 'filament')) and w.weight > .02 for w in v.groups)], 1, 'REPLACE'); m = o.modifiers.new('m', 'MASK'); m.vertex_group = 'solid'; fr = []
        def pose(t):
            place(p, c, t); Q.hang(p, 1, 0); put(p); f = {q: round(float(np.linalg.norm(np.cross(A(p.F('hand_' + q) @ V3(H.GRIP * A([1 if q == 'R' else -1, 1, 1]))) - A(p.head('trident')), A(p.M['trident'].to_3x3() @ Vector((0, 1, 0)))))), 3) for q in 'RL'}; print(f'{t:.3f}', 'hand to shaft', f, 'left short by', round(p.short['L'], 3), 'tip', (A(p.tip()) * 80).round(), 'butt', (A(p.M['trident'] @ Vector((0, -.93, 0)))).round(2), 'chest', A(p.head('chest')).round(2))
        sheet(a[1], [(t, lambda t=t: pose(t)) for t in map(float, a[3].split(','))], views, int(a[5]) if len(a) > 5 else 300, lambda t: tuple(map(float, a[6].split(','))) if len(a) > 6 else (0, 0, 0))
    elif a[0] == 'look':
        p = Body(rig, o); R = clipdata(p, a[2])
        if a[2] in ('die', 'recall', 'spawn'): bpy.ops.mesh.primitive_plane_add(size=30); m = bpy.data.materials.new('ground'); m.diffuse_color = (.35, .33, .28, 1); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.35, .33, .28, 1); bpy.context.object.data.materials.append(m)
        views = [tuple(map(float, v.split(','))) for v in a[4].split(';')]
        def pose(t): load(p, R, t); put(p)
        sheet(a[1], [(t, lambda t=t: pose(t)) for t in map(float, a[3].split(','))], views, int(a[5]) if len(a) > 5 else 300, lambda t: tuple(map(float, a[6].split(','))) if len(a) > 6 else (0, 0, 0))
    elif a[0] == 'check': check(Body(rig, o), a[1].split(',') if len(a) > 1 else list(DEF))
    elif a[0] == 'save': save(Body(rig, o), os.path.abspath(a[1]))
    elif a[0] == 'key':
        p = Body(rig, o); views = [tuple(map(float, v.split(','))) for v in a[3].split(';')]; fr = []
        def pose(k): keys(p, ['stand', k]); place(p, CL[KEYS[k][0]], KEYS[k][1]); rigid(p, KEY[k]); put(p)
        sheet(a[1], [(KEYS[k][1], lambda k=k: pose(k)) for k in a[2].split(',')], views, int(a[4]) if len(a) > 4 else 300, lambda t: tuple(map(float, a[5].split(','))) if len(a) > 5 else (0, 0, 0))
if __name__ == '__main__' and '--' in sys.argv: main()
