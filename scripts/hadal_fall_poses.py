"""hadal_fall_poses.py - three directions for Hadal's defeat, still poses only (docs/HADAL_MOVES.md, "Defeat"). Same tool and words as hadal_idea_poses.py.
  all poses, their file for the game and the picture: bash scripts/hadal_fall.sh poses | look | sheet
Names: direction (l the last light, w the last watch, d the deep takes him back), then the moment a b c d. He faces -Y, x is his left."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
_v = sys.argv; sys.argv = [a for a in sys.argv if a != '--']      # the parent file must not run its own main
import hadal_strand_poses as Q
sys.argv = _v
from hadal_strand_poses import *
from hadal_strand_poses import I, rib, ten, flow, TA, RA, MM, SA, CA, bundle, post
old5 = set(I.POSE)
LIE = dict(axis=(-28, 0), tip=(-1.30, -1.05, .07))                                # the lance on the ground at his right side
LIMPH = dict(pointL=pol((.7, .3, -.2)), palmL=pol((0, -.2, .95)), poleL=pol((.4, .4, -.7)), fistL=(.22,))
tail = lambda b=0., w=1., lift=0.: [way(D(13 * w * s, -10 + lift), D(12 * w * s + b * .2, -3 + lift), D(10 * w * s + b * .5, 0), D(12 * w * s + b * .8, 0), D(20 * w * s + b * 1.2, 0)) for s in SA]      # all tentacles as one tail on the ground, ahead of him, curved to one side
fan = lambda k=.55, el=(6, -4, -6): [way(D(((a + 180) % 360 - 180) * k * (0 if abs(a) == 180 else 1), el[0]), D(((a + 180) % 360 - 180) * k * 1.1 * (0 if abs(a) == 180 else 1), el[1]), D(((a + 180) % 360 - 180) * k * 1.2 * (0 if abs(a) == 180 else 1), el[2]), n=3) for a in RA]      # the skirt spread flat over the tail
bed = lambda w=84: [way(D(180 - m * w, 0), D(180 - m * w, 0), D(180 - m * w, 0), D(180 - m * w, 0), n=4) for m in MM]      # the cloak open on the ground under him
# ================================================================ 1 the last light: the jelly comes and shines on him until it goes out
@pose
def la():      # one last pulse: torn open, thrown up and back, the lance leaves his hand
    return P(e=1.35, long=1.5, wing=1.3, hip=(0, .30, 1.45), hips=(-40, 6, -10), spine=(-34, 4, -8), look=(0, 48), crown=(20, 20), clavR=(-14, 14), clavL=(-14, 16), handR=pol((-.60, .16, .12)), handL=pol((.60, .02, .26)), pointL=pol((.8, 0, .5)), palmL=pol((0, -.8, .4)), poleL=pol((.4, .5, -.7)), fistL=(.04,), world=dict(axis=(-115, 34), tip=(-1.85, .15, 2.35)),
             ribs=(.94, rib((0, 14), (0, -6), (0, -30))), cape=None, cloth=(.94, [way(D(180 - m * 40, 26), D(180 - m * 46, 34), D(180 - m * 52, 24), D(180 - m * 58, 4), n=4) for m in MM]), tent=(.95, [way((.30 * s, -.55, -.80), (.22 * s, -.78, -.60), (.16 * s, -.94, -.28), (.20 * s + .1, -.97, .0), (.32 * s + .2, -.92, .2)) for s in SA]))
@pose
def lb():      # he sinks on his back, everything soft on him still floats above him
    return P(e=.6, long=1.4, wing=1.2, hip=(0, .20, .40), hips=(-76, 0, -10), spine=(-4, 0, -6), look=(0, 74), crown=(-16, 14), clavR=(6, 4), clavL=(6, 6), handR=pol((-.42, -.02, .44)), handL=pol((.36, -.10, .52)), pointL=pol((.3, -.2, .9)), palmL=pol((-.5, -.6, .1)), poleL=pol((.8, .4, -.2)), fistL=(.12,), world=dict(axis=(-60, -26), tip=(-1.75, -.55, .55)),
             ribs=(.92, bundle(RA, ((0, -.62, .50), (0, .5, .8), .60, 0), ((0, -.60, .72), (0, .4, .7), .46, 0), ((0, -.42, .88), (0, .4, .6), .36, 0))), cape=None, cloth=(.92, [way((m * .80, .50, .10), (m * .74, .46, .44), (m * .56, .36, .72), (m * .46, .30, .78), n=4) for m in MM]), tent=(.95, [way((.24 * s, -.86, .30), (.20 * s, -.70, .66), (.15 * s + .1, -.40, .90), (.16 * s + .2, -.16, .96), (.30 * s + .3, .10, .90)) for s in SA]))
def laid(**k): return P(**{**dict(e=.4, long=1.35, wing=1.35, hip=(0, .10, -.56), hips=(-84, 0, -8), spine=(2, 0, -6), look=(0, 76), crown=(-10, 26), clavR=(4, 0), clavL=(4, 8), handR=pol((-.58, .10, -.08)), world=LIE, sea=(1.2, 1.2, 1.2), ribs=(.95, fan()), cape=None, cloth=(1., bed()), raw=1, tent=(.97, tail(34))), **k})
@pose
def lc():      # he lies in its light and reaches up to it
    return laid(handL=pol((.14, -.16, .58)), pointL=pol((.1, -.1, 1)), palmL=pol((-.5, -.8, 0)), poleL=pol((.9, .3, .1)), fistL=(.10,), clavL=(4, 18))
@pose
def ld():      # the hand has sunk, the head has rolled aside
    return laid(look=(62, 30), handL=pol((.60, .02, -.08)), **LIMPH, crown=(-30, 14))
# ================================================================ 2 the last watch: he will not lie down
@pose
def wa():      # the blow; he drives the lance into the ground and holds on
    return P(e=1.2, long=1.35, wing=1.25, hip=(0, .46, .70), hips=(24, 0, 6), spine=(38, 0, 8), look=(0, -20), crown=(18, 10), clavR=(14, 0), clavL=(14, 0), world=post(-.34, -.60, -.04, -.62), arm=(1.3,), armL=(1.3,), ribs=(.94, rib((0, 16), (0, -4), (0, -26))), cape=None, cloth=(.95, [way(D(180 - m * 34, 40), D(180 - m * 40, 38), D(180 - m * 46, 22), D(180 - m * 54, 0), n=4) for m in MM]), tent=(.95, [way((.28 * s, .70, -.65), (.20 * s, .90, -.36), (.15 * s, .98, -.04), (.20 * s + .1, .96, .10), (.34 * s + .2, .90, .2)) for s in SA]))
@pose
def wb():      # he hangs on it and looks up: the jelly has settled on the lance
    return P(e=-.2, long=1.3, hip=(.04, .42, .02), hips=(0, 0, 6), spine=(8, 0, 6), look=(0, 44), crown=(-6, 10), clavR=(4, 22), clavL=(4, 26), world=post(-.50, -.76, -.04, -.62), arm=(1.3,), armL=(1.3,), sea=(1, 1, 1), ribs=(.9, rib((0, -20), (0, -44), (0, -20))), cape=None, cloth=(.9, [way(D(180 - m * 26, -60), D(180 - m * 26, -62), D(180 - m * 30, -30), D(180 - m * 34, -4), n=4) for m in MM]), tent=(.96, [way(D(180 + 34 * s, -44), D(180 + 22 * s, -12), D(180 + 14 * s + 10, 0), D(180 + 14 * s + 24, 0), D(180 + 24 * s + 46, 0)) for s in SA]))
@pose
def wc():      # he has slid down to its foot, bowed over his hands, the skirt a pool round him
    return P(e=1.0, long=1.2, wing=1.15, hip=(.02, .30, -.46), hips=(16, 0, 4), spine=(52, 0, 6), look=(0, -66), crown=(-26, 4), clavR=(10, -6), clavL=(10, -6), world=post(.02, -.18, -.04, -.62), arm=(1.2,), armL=(1.2,), sea=(1.2, 1.2, 1.2), ribs=(.95, rib((0, 4), (0, -10), (0, -10))), cape=None, cloth=(.95, [way(D(180 - m * 36, -20), D(180 - m * 40, -22), D(180 - m * 46, -10), D(180 - m * 52, -2), n=4) for m in MM]), tent=(.97, [way(D(180 + 40 * s, -24), D(180 + 24 * s, -4), D(180 + 14 * s + 10, 0), D(180 + 14 * s + 24, 0), D(180 + 24 * s + 46, 0)) for s in SA]))
# ================================================================ 3 the deep takes him back: the ground opens and his light goes with him
@pose
def da():      # he falls backwards, the ground is already open
    return P(e=1.3, long=1.45, wing=1.25, hip=(0, .20, .70), hips=(-34, -6, 8), spine=(-24, 0, 6), look=(0, 50), crown=(20, 18), clavR=(-10, 12), clavL=(-10, 14), handR=pol((-.56, -.06, .26)), handL=pol((.56, -.10, .28)), pointL=pol((.7, -.1, .7)), palmL=pol((0, -.8, .3)), poleL=pol((.5, .5, -.6)), fistL=(.05,), axis=(-100, 40), gripR=(-.1,),
             ribs=(.94, rib((0, 24), (0, 14), (0, -6))), cape=None, cloth=(.94, [way(D(180 - m * 42, 30), D(180 - m * 46, 44), D(180 - m * 52, 34), D(180 - m * 58, 14), n=4) for m in MM]), tent=(.95, [way((.24 * s, -.40, -.88), (.20 * s, -.55, -.80), (.16 * s, -.70, -.68), (.18 * s, -.80, -.55), (.28 * s, -.86, -.4)) for s in SA]))
def under(z, **k): return P(**{**dict(e=1.1, long=1.3, wing=1.15, hip=(0, .06, z), hips=(-14, 0, 6), spine=(-14, 0, 4), look=(0, 66), crown=(-20, 0), clavR=(-2, 20), clavL=(-2, 26), handR=pol((-.40, -.06, .50)), axis=(-140, 62), gripR=(-.1,), handL=pol((.26, -.16, .62)), pointL=pol((.1, -.2, 1)), palmL=pol((-.4, -.8, 0)), poleL=pol((.8, .4, -.2)), fistL=(.05,), armL=(1.15,),
             ribs=(.94, rib((0, 34), (0, 58), (0, 66))), cape=None, cloth=(.94, [way(D(180 - m * 44, 40), D(180 - m * 44, 62), D(180 - m * 44, 66), D(180 - m * 46, 50), n=4) for m in MM]), tent=(.94, ten((0, -80), (10, -80), (24, -80), (40, -80), (60, -80)))), **k})
@pose
def db(): return under(-.95)      # up to the hips in it; skirt and cloak stream up round him
@pose
def dc(): return under(-2.4, wing=.8, ribs=(.96, rib((0, -20), (0, -50), (0, -60))), cloth=(.95, [way(D(180 - m * 30, 50), D(180 - m * 26, 76), D(180 - m * 26, 78), D(180 - m * 30, 60), n=4) for m in MM]), arm=(1.9,), handL=pol((.10, -.12, 1.14)), armL=(1.9,), clavL=(-2, 34), handR=pol((-.30, .04, .89)))      # only the hand and the point of the lance are left
I.SETS['fall'] = [x for x in I.POSE if x not in old5]
# a pose is worked out once and kept, so several Blenders can share the work: ... -- part name,name
import hashlib, pickle, hadal_jelly as J
KEEP = r"C:\Champ Tester\review\hadal_ideas\fall"; build0 = I.build
def build(p, n):
    f = os.path.join(KEEP, f"{n}_{hashlib.md5(repr(sorted((k, np.asarray(v, dtype=object).tolist() if not isinstance(v, (float, int, bool, type(None), dict)) else v) for k, v in I.POSE[n]().items())).encode()).hexdigest()[:10]}.pkl")
    if os.path.exists(f): q, loc, sc = pickle.load(open(f, 'rb')); return {b: Quaternion(v) for b, v in q.items()}, loc, sc
    R = built(p, n); pickle.dump(({b: tuple(v) for b, v in R[0].items()}, R[1], R[2]), open(f, 'wb')); return R
I.build = build
cloth0 = J.cloth
def built(p, n):      # raw=1: the cloak lies exactly as told, the water does not lift it
    k = I.POSE[n](); raw = k.pop('raw', 0); f = I.POSE[n]; I.POSE[n] = lambda: dict(k)
    try:
        if raw: J.cloth = lambda st, *a, **q: [st.cloak[0]]
        return build0(p, n)
    finally: J.cloth = cloth0; I.POSE[n] = f
if '--' in sys.argv:
    a_ = sys.argv[sys.argv.index('--') + 1:]
    if a_[0] == 'part': p_0 = I.start(); [build(p_0, n) for n in a_[1].split(',')]
    else: I.main()
