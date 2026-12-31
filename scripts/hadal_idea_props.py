"""hadal_idea_props.py - enemies and coral for the spell idea stills of Hadal (scripts/hadal_ideas_scene.js), sculpted with the tools of hadal_coral_looks.py. Background Blender, saves nothing but the .npz:
  blender -b --factory-startup --python scripts/hadal_idea_props.py -- drawn review/hadal_ideas/props/drawn.npz      (drawn, pressed, struck, held, reef, reef2, ink)
Pack with the lance: python scripts/hadal_idea_props.py pack review/hadal_ideas/props.bin drawn pressed struck held reef reef2 ink lance=review/hadal_weapon/lance.npz
Metres, standing on z = 0, facing -Y (the lance stays in the rest pose of the model)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, hadal_coral_looks as L
from hadal_coral_looks import A, unit, sm, ramp, over, noise, cells, antler
TAU = 2 * np.pi
def man(s, pelvis, chest, head, hands, elbows, feet, knees, look=(0, -1, 0)):
    """A stand-in enemy: a hooded fighter in plain armour. hands, elbows, feet, knees: (his left, his right)."""
    p, c, h = A(pelvis, float), A(chest, float), A(head, float); up = unit(c - p); f = unit(look); side = unit(np.cross(f, [0, 0, 1])); k = s.add
    k([p - up * .10, p, p + up * .16, c - up * .04, c + up * .10, c + up * .16], [.115, .150, .125, .185, .165, .08], 'cloth'); k([c + up * .12, h - f * -.01], [.075, .070], 'skin'); k([h - f * .05 + [0, 0, -.03], h + [0, 0, .03], h + f * .02 + [0, 0, .02]], [.105, .130, .118], 'hood'); k([h + [0, 0, .06] - f * .10, h - f * .22 + [0, 0, .02]], [.09, .02], 'hood')
    for i, sg in enumerate((-1, 1)):
        sh = c + side * sg * .21 * 1 + up * .07; hp = p + side * sg * .095 - up * .05; e, d, n, ft = A(elbows[i], float), A(hands[i], float), A(knees[i], float), A(feet[i], float)
        k([sh, (sh + e) / 2, e], [.075, .066, .052], 'cloth'); k([e, (e + d) / 2, d], [.056, .052, .036], 'plate'); k([d, d + unit(d - e) * .09], [.040, .030], 'skin'); k([sh + up * .05 - side * sg * .03, sh + side * sg * .07 + up * .01, sh + side * sg * .12 - up * .07], [.075, .098, .05], 'plate')
        k([hp, (hp + n) / 2, n], [.105, .092, .070], 'cloth'); k([n, (n * .6 + ft * .4), ft + [0, 0, .07]], [.074, .072, .050], 'plate'); k([ft + [0, 0, .05], ft + f * .18 + [0, 0, .035]], [.058, .045], 'plate')
    for a in (-.9, -.3, .3, .9): d = unit(-f * np.cos(a) + side * np.sin(a)); k([p + up * .10 + d * .13, p + d * .20 - up * .12, p + d * .25 - [0, 0, .34]], [.045, .060, .035], 'hood')
    s.heart = c - up * .02 + f * .17
def drawn(s): man(s, (0, 0, .97), (0, -.12, 1.36), (0, -.24, 1.66), [(.10, -.78, 1.52), (-.40, -.12, .92)], [(.27, -.46, 1.30), (-.36, .04, 1.14)], [(.11, -.40, 0), (-.13, .44, .05)], [(.13, -.30, .50), (-.12, .06, .50)], (0, -1, .1))
def pressed(s): man(s, (0, .20, .52), (0, -.16, .74), (0, -.42, .80), [(.34, -.50, .05), (-.36, -.42, .05)], [(.45, -.26, .42), (-.46, -.20, .40)], [(.20, .30, 0), (-.18, .66, .03)], [(.26, -.14, .44), (-.20, .12, .10)], (0, -1, -.4))
def struck(s): man(s, (0, .02, .92), (.02, .22, 1.28), (.03, .36, 1.56), [(-.10, -.02, 1.72), (-.72, .22, 1.06)], [(.30, -.06, 1.50), (-.44, .30, 1.20)], [(.20, -.40, .06), (-.16, .40, 0)], [(.20, -.26, .52), (-.18, .20, .48)], (0, -1, .5))
def held(s): man(s, (0, .02, 1.06), (.02, .06, 1.46), (.03, .10, 1.76), [(.30, -.30, 1.98), (-.44, -.16, 1.80)], [(.40, -.06, 1.62), (-.42, .0, 1.46)], [(.14, -.10, .24), (-.12, .28, .16)], [(.16, -.26, .66), (-.13, -.02, .60)], (0, -1, .9))
def reef(s):
    for k in range(7): x = -.72 + .24 * k; antler(s, (x, s.r.uniform(-.10, .10), -.06), (s.r.uniform(-.35, .35), s.r.uniform(-.25, .10), 1), .42 - .10 * abs(x) + s.r.uniform(-.05, .08), .085 - .02 * abs(x), 2, up=.35, wander=.28, fork=.5)
    s.add([(-.85, 0, -.02), (-.4, .04, .03), (.1, -.04, .04), (.85, .02, -.02)], [.08, .16, .17, .08], 'stem')
    for k in range(11): x = s.r.uniform(-.75, .75); P, q = s.grow((x, -.05, s.r.uniform(.05, .35)), (s.r.uniform(-.6, .6), -1 if k % 3 else .9, s.r.uniform(.4, 1.1)), s.r.uniform(.14, .26), .045, .05, .3, .3, 0, 'cupstalk'); s.cups.append((P[-1] - q * .015, q, s.r.uniform(.07, .11)))
def reef2(s):
    s.add([(0, 0, -.05), (.03, 0, .45), (-.03, .02, .90)], [.15, .11, .07], 'stem')
    for k in range(9): a = k * 2.4; h = .10 + .09 * k; P, q = s.grow((np.cos(a) * .06, np.sin(a) * .06, h), (np.cos(a), np.sin(a), .5 + .09 * k), .26 - .012 * k, .055, .07, .5, .3, 0, 'cupstalk'); s.cups.append((P[-1] - q * .015, q, .135 - .006 * k))
    antler(s, (-.02, .02, .85), (.1, 0, 1), .22, .06, 1, up=.3)
def ink(s):
    """Ink kicked up like sand: from the scar at the origin a fan of jets flies forward (-Y) and up, breaking into drops."""
    s.add([(-.12, .80, -.03), (0, .35, .0), (0, 0, .03), (0, -.30, .0)], [.02, .07, .12, .06], 'jet')
    for k in range(46):      # a sheet of thin jets, steep near him and flat far out, each breaking into beads
        a = s.r.normal(0, .36); el = np.clip(s.r.normal(.78, .26), .2, 1.35); v = s.r.uniform(2.2, 4.1); d = A([np.sin(a) * np.cos(el), -np.cos(a) * np.cos(el), np.sin(el)]); T = s.r.uniform(.45, .85); g = 1.9; o = A([s.r.normal(0, .07), s.r.uniform(-.30, .55), .0]); path = lambda q: o + d * v * q - A([0, 0, g * q * q]); r = s.r.uniform(.014, .048); t = np.linspace(0, T * .8, 7); P = [path(q) for q in t]; P = [p if p[2] > .01 else A([p[0], p[1], .01]) for p in P]; s.add(P, r * A([2.6, 1.9, 1.3, .95, .75, .85, 1.25]), 'jet'); q = T * .8
        while q < T * 1.5:
            q += s.r.uniform(.035, .09); p = path(q) + s.r.normal(0, .055, 3); w = max(.014, r * s.r.uniform(.4, 1.5)); e = unit(d * v - A([0, 0, 2 * g * q]))
            if p[2] > .02: s.add([p, p + e * w * s.r.uniform(.3, 1.4)], [w, w * .8], 'drop', n=6)
    for k in range(9): a = s.r.normal(0, .5); L_ = s.r.uniform(.6, 1.6); s.add([(0, -.2, 0), (np.sin(a) * L_ * .5, -.2 - np.cos(a) * L_ * .5, .0), (np.sin(a) * L_, -.2 - np.cos(a) * L_, -.01)], [.07, .05, .02], 'jet')      # what runs along the ground
def paint(name, X, N, ao, near):
    kind, tip = near['kind'], near['tip']; n = noise(X, 22, 1) * .6 + noise(X, 60, 2) * .4; k = .10 + .66 * np.clip(ao, 0, 1) + .30 * (n - .5); g = np.zeros(len(X))
    if name == 'ink': c = ramp(.30 + .5 * np.clip(ao, 0, 1) + .5 * (noise(X, 9, 3) - .5) + .05 * (kind == 'drop'), (0, '06030f'), (.5, '170b38'), (.8, '34187a'), (1, '6a3fd0')); return c, g
    if name.startswith('reef'):
        k = k + .30 * (tip - .4); c = ramp(k, (0, '2a1030'), (.25, '7c3560'), (.5, 'd48a94'), (.75, 'f8dcc8'), (1, 'fffaf0')); u = near['cup']; star = .5 + .5 * np.cos(near['spoke'] * 12); c = over(c, '8c1c4a', sm(.05, .45, u)); c = over(c, '2a0618', .7 * sm(.55, .95, u)); return np.clip(c, 0, 1), .7 * sm(.08, .5, u) * (.35 + .65 * star ** 2)
    c = ramp(k, (0, '10161f'), (.4, '33424f'), (.75, '64788a'), (1, '9fb2c2')); c = np.where((kind == 'hood')[:, None], ramp(k, (0, '0c1a24'), (.4, '1f4452'), (.8, '3f7a86'), (1, '7fb4b8')), c); c = np.where((kind == 'plate')[:, None], ramp(k, (0, '262a30'), (.4, '6d7680'), (.75, 'b0b8bd'), (1, 'eef0ea')), c); c = np.where((kind == 'skin')[:, None], ramp(k, (0, '3a2420'), (.5, '9a6a56'), (1, 'd8a88c')), c); return np.clip(c, 0, 1), g
if __name__ == '__main__':
    if sys.argv[1:2] == ['pack']:
        import json; h, body = [], b''; y = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1).astype('<f4')
        for n in sys.argv[3:]:
            n, f = n.split('=') if '=' in n else (n, f'review/hadal_ideas/props/{n}.npz'); q = np.load(f); off = 0 if n in ('lance', 'whale') else L.GRIP; h.append(dict(name=n, count=len(q['pos']), index=len(q['idx']) * 3, at=len(body))); body += y(q['pos'] - off).tobytes() + y(q['nrm']).tobytes() + q['col'].astype('<f4').tobytes() + q['idx'].astype('<u4').tobytes()
        j = json.dumps(h).encode(); j += b' ' * (-(len(j) + 4) % 4); open(sys.argv[2], 'wb').write(len(j).to_bytes(4, 'little') + j + body); print('packed', len(body) // 1000, 'kB')
    else:
        a = sys.argv[sys.argv.index('--') + 1:]; L.paint = paint
        for i, f in enumerate((drawn, pressed, struck, held, reef, reef2, ink)): L.SHAPES[f.__name__] = (f, 20 + i); L.VOX[f.__name__] = .0095 if f is ink else .012 if f.__name__.startswith('reef') else .011
        L.build(a[0], a[1])
