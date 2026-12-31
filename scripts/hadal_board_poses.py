"""hadal_board_poses.py - the moments of the idle and recall storyboards (docs/HADAL_MOVES.md). Same tool, same words as hadal_idea_poses.py: look / view / check / save.
  look: blender -b hadal.blend --python scripts/hadal_board_poses.py -- look OUTDIR name,name [size]        save: ... -- save review/hadal_ideas/board.blend board
Letters: g the gatherer, d the depths, w the watch (idle); v the dive, u the ascent, b the diving bell (recall)."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import hadal_idea_poses as I
from hadal_idea_poses import *
from hadal_idea_poses import MM, SA, CA, bundle
old = set(I.POSE)
rib = lambda *r: np.stack([way(*[D(a + t, el) for t, el in r], n=3) for a in RA])                       # every rib alike: (turned, up) for its three pieces
ten = lambda *r: [way(*[D(a + t, el) for t, el in r]) for a in TA]                                       # every tentacle alike, five pieces
flow = lambda az, el, w, k=.5: [way(D(az + (a - az + 180) % 360 * w - 180 * w, el - 34), D(az + s * 26, el - 16 + 8 * c), D(az + s * 16, el + 6 * c), D(az + s * 24 * k, el + 6), D(az + s * 40 * k, el + 16)) for a, s, c in zip(TA, SA, CA)]      # all swept to one side, fanned a little
LOW = dict(handR=pol((-.42, .10, -.36)), axis=(-152, -8), gripR=(-.1,))                                 # lance low behind him, at rest
# ---------------------------------------------------------------- idle 1: the gatherer
@pose
def g1():      # he drifts low over the sand, the tentacles trailing through it like a net
    return P(e=.45, long=1.5, hip=(0, .0, .42), hips=(34, 0, -8), spine=(22, 0, -10), look=(16, -34), crown=(-8, 6), handR=pol((-.42, .20, -.10)), axis=(-164, 4), gripR=(-.1,), handL=pol((.28, -.36, -.26)), pointL=pol((.2, -.9, -.3)), palmL=pol((0, -.2, -1)), poleL=pol((.8, .3, -.4)), fistL=(.06,),
             ribs=(.8, bundle(RA, ((0, .62, -.60), (0, -.5, -.6), .62, 0), ((0, .80, -.42), (0, -.4, -.8), .42, 0), ((0, .92, -.16), (0, 0, -1), .34, 0))), tent=(.94, [way((.34 * s, .62, -.66), (.30 * s, .80, -.44), (.22 * s, .97, -.05), (.30 * s + .1, .95, .0), (.55 * s + .25, .80, -.03)) for s in SA]))
@pose
def g2():      # one of them has found something and brings it to his hand
    T = [way((.34 * s, .66, -.62), (.30 * s, .82, -.40), (.22 * s, .97, -.04), (.34 * s + .1, .94, .0), (.6 * s + .25, .75, .02)) for s in SA]; T[0] = way((.95, .10, -.40), (.86, -.45, .10), (.30, -.90, .42), (-.35, -.80, .50), (-.80, -.35, .30))
    return P(e=.15, long=1.5, hip=(0, .0, .62), hips=(24, 0, 6), spine=(24, 0, 12), look=(24, -30), crown=(6, 10), handR=pol((-.42, .20, -.16)), axis=(-160, 0), gripR=(-.1,), handL=pol((.24, -.38, -.22)), pointL=pol((.2, -.95, -.1)), palmL=pol((-.1, -.2, 1)), poleL=pol((.8, .3, -.5)), fistL=(.14,),
             ribs=(.8, bundle(RA, ((0, .50, -.72), (0, -.6, -.5), .56, 0), ((0, .70, -.56), (0, -.4, -.8), .36, 0), ((0, .84, -.34), (0, 0, -1), .30, 0))), tent=(.95, T))
@pose
def g3():      # he holds it up to his eyes
    return P(e=-.15, long=1.25, hip=(0, .06, 1.20), hips=(-4, 0, 8), spine=(-8, 4, 10), look=(8, 2), crown=(14, 14), clavL=(-4, 14), handR=pol((-.44, .04, -.30)), axis=(-140, -14), gripR=(-.1,), handL=pol((.06, -.36, .16)), pointL=pol((-.1, -.7, .7)), palmL=pol((-.2, -.1, 1)), poleL=pol((.8, .2, -.6)), fistL=(.20,),
             tent=(.9, [way(D(a, -76), D(180 + 40 * s, -72), D(180 + 60 * s, -54), D(180 + 100 * s, -20), D(180 + 150 * s, 20)) for a, s in zip(TA, SA)]))
@pose
def g4():      # under the bell it goes, to the others
    return P(e=.55, long=1.2, hip=(0, .06, 1.02), hips=(8, 0, -10), spine=(26, -6, -10), look=(24, -44), crown=(-14, 0), **LOW, handL=pol((.16, -.24, -.52)), pointL=pol((-.1, -.35, -.95)), palmL=pol((-1, .2, 0)), poleL=pol((.9, .3, -.1)), fistL=(.35,), ribs=(.7, rib((0, -30), (0, -58), (0, -66))),
             tent=(.9, [way(D(a, -70), D(a + 20, -80), D(a + 60, -62), D(a + 120, -30), D(a + 170, 10)) for a in TA]))
# ---------------------------------------------------------------- idle 2: the depths
@pose
def d1():      # in its light: open, at ease, one hand out to it
    return P(e=1.1, long=1.2, wing=1.15, hip=(0, .06, 1.22), hips=(-6, 6, 6), spine=(-10, 6, 8), look=(34, 14), crown=(8, 16), clavL=(-6, 10), handR=pol((-.40, .06, -.34)), axis=(-128, -20), gripR=(-.1,), handL=pol((.60, -.26, .16)), pointL=pol((.8, -.4, .3)), palmL=pol((0, -.3, .95)), poleL=pol((.3, .4, -.8)), fistL=(.05,),
             ribs=(.85, rib((0, 0), (0, -26), (0, -52))), cloth=(.7, [way(D(180 - m * 24, -8), D(180 - m * 22, -30), D(180 - m * 20, -34), D(180 - m * 26, -10), n=4) for m in MM]), tent=(.85, [way(D(a, -62), D(a + 6, -80), D(a + 20, -70), D(a + 50, -44), D(a + 100, -4)) for a in TA]))
@pose
def d2():      # twilight: moving off, but he looks back along the thread
    return P(e=.1, long=1.3, hip=(0, .04, 1.02), hips=(12, 0, -26), spine=(14, 0, -40), look=(-66, -2), crown=(0, 8), clavR=(-8, 0), handR=pol((-.30, -.30, -.30)), axis=(-12, 8), gripR=(-.3,), arm=(1.1,), handL=pol((.34, .12, -.30)), pointL=pol((.4, .6, -.6)), palmL=pol((-.2, .6, -.6)), poleL=pol((.9, .2, -.1)), fistL=(.15,), stream=(0, 1.6, 0),
             ribs=(.65, rib((0, -44), (0, -60), (0, -52))), tent=(.85, flow(180, -30, .4)))
@pose
def d3():      # the abyss: shut, low, long, nothing glows but the lance
    return P(e=-.95, long=1.5, hip=(0, .30, .62), hips=(58, 0, 14), spine=(-2, 0, 20), look=(-8, 8), clavR=(-16, 6), clavL=(14, -6), crown=(-34, 4), handR=pol((-.42, .14, .10)), axis=(4, -4), gripR=(-.42,), poleR=pol((-.6, .6, .3)), awayR=(-.5, .2, .4), arm=(1.2,), inside=True, sea=(.2, .2, 0.),
             handL=pol((.22, -.60, -.14)), pointL=pol((-.1, -1, .0)), palmL=pol((-.3, 0, -1)), poleL=pol((.8, .1, -.3)), fistL=(.05,), ribs=(.93, bundle(RA, ((0, .92, -.10), (0, 0, -1), .34, 0), ((0, .98, -.02), (0, 0, -1), .16, 0), ((0, .98, .02), (0, 0, -1), .12, 0))), cape=None,
             cloth=(.92, [way((m * .20, .90, .30), (m * .16, .97, .10), (m * .12, .98, .0), (m * .16, .97, .04), n=4) for m in MM]), tent=(.95, [way((.24 * s, .96, -.12), (.18 * s, .98, -.06), (.10 * s, .99, 0), (.10 + .10 * s, .97, .02), (.34 + .2 * s, .92, .06)) for s in SA]))
@pose
def d4():      # its light is out: he closes round the lance and waits for it
    k = I.POSE['crush'](); k.update(e=-.6, long=1.15, hip=(0, .06, .30), spine=(38, 0, 4), look=(8, -46), wing=.8); return k
# ---------------------------------------------------------------- idle 3: the watch
def pole(x=-.30, y=-.36): return dict(axis=(0, -88), tip=(x, y, -.10))      # point down in the sea floor, the butt over his head
@pose
def w1():      # the lance stands in the sea floor and he hangs from it, streaming in the current
    return P(e=.15, long=1.45, hip=(.26, .22, .62), hips=(4, -34, 10), spine=(6, 10, 4), look=(-12, -8), crown=(6, 10), world=dict(**pole(), holdR=(-.62, (-.5, .3, .2), (-.8, .3, -.3)), holdL=(-.30, (.5, .1, -.2), (.6, .2, -.6))),
             ribs=(.8, np.stack([way(D(60 + .35 * ((a - 60 + 180) % 360 - 180), -46), D(70, -30), D(76, -12), n=3) for a in RA])), cloth=(.9, [way(D(128 - m * 18, -26), D(116 - m * 12, -20), D(100 - m * 9, -8), D(92 - m * 8, 6), n=4) for m in MM]), tent=(.94, flow(84, -12, .25)))
@pose
def w2():      # he settles on the sea floor like a jellyfish at rest, the tentacles coiled under the open bell, one hand on the ground: he listens
    return P(e=1.35, long=1.25, wing=1.2, hip=(.06, .14, -.10), hips=(8, 0, 0), spine=(44, 0, -6), look=(-6, -40), crown=(-22, 0), world=dict(**pole(-.42, -.40), holdR=(-.10, (-.5, .3, .2), (-.8, .3, -.3)), L=((.34, -.66, .50), (.2, -.95, -.2), (0, -.1, -1), (.8, .3, .4), .02)),
             ribs=(.95, rib((0, 2), (0, -18), (0, -44))), cloth=(.9, [way(D(180 - m * 34, -4), D(180 - m * 34, -30), D(180 - m * 34, -34), D(180 - m * 36, -10), n=4) for m in MM]), tent=(.97, [way(D(a, -40), D(a + 60, -18), D(a + 116, -2), D(a + 176, 0), D(a + 236, 0)) for a in TA]))
@pose
def w3():      # something is there: lance out of the ground, crown up, everything else still
    return P(e=-.8, long=1.25, hip=(0, .10, 1.12), hips=(6, 0, 24), spine=(8, 0, 40), look=(26, 0), crown=(26, 26), clavR=(8, 6), clavL=(-20, 8), handR=pol((.12, -.44, -.06)), axis=(66, 4), gripR=(-.30,), poleR=pol((-.6, -.1, -.6)), awayR=(-.2, -.4, .4), arm=(1.2,), onL=(1,), gripL=(-.62,), awayL=(0, .3, -.5), poleL=pol((.6, .5, -.3)),
             cloth=(.8, [way(D(236 - m * 16, 12), D(240 - m * 14, 2), D(242 - m * 12, -10), D(240 - m * 14, 0), n=4) for m in MM]), tent=(.93, [way(D(a, -70), D(236 + 20 * s, -46), D(242 + 18 * s, -14), D(240 + 22 * s, 4), D(230 + 34 * s, 24)) for a, s in zip(TA, SA)]))
@pose
def w4():      # nothing. One long breath, and he leans on the lance again
    return P(e=1.0, long=1.3, wing=1.15, hip=(.20, .16, .74), hips=(2, -10, 6), spine=(16, 4, 2), look=(-10, -26), crown=(-10, 8), world=dict(**pole(), holdR=(-.66, (-.5, .3, .2), (-.8, .3, -.3)), holdL=(-.40, (.5, .1, -.2), (.6, .2, -.6))),
             ribs=(.88, rib((0, -4), (0, -34), (0, -62))), tent=(.88, [way(D(a, -60), D(a + 8, -80), D(100 + 30 * s, -62), D(92 + 20 * s, -30), D(80 + 30 * s, 6)) for a, s in zip(TA, SA)]))
# ---------------------------------------------------------------- recall 1: the dive
down = dict(axis=(0, -87))
@pose
def v1():      # he sets the point of the lance on the ground and it turns to black water
    return P(e=.9, long=1.1, wing=1.2, hip=(0, .26, 1.34), hips=(12, 0, 0), spine=(24, 0, 0), look=(0, -44), crown=(8, 16), world=dict(axis=(0, -86), tip=(0, -.32, .05), holdR=(-.52, (-.5, -.2, .4), (-.9, .2, -.1)), holdL=(-.80, (.5, -.2, .4), (.9, .2, -.1))),
             ribs=(.85, rib((0, -6), (0, -34), (0, -60))), cloth=(.92, [way(D(180 - m * 27, 26), D(180 - m * 30, 14), D(180 - m * 33, -8), D(180 - m * 36, -20), n=4) for m in MM]), tent=(.88, [way(D(a, -58), D(a, -74), D(a + 16, -64), D(a + 40, -30), D(a + 80, 10)) for a in TA]))
@pose
def v2():      # it goes first. He leans out over the edge and lets the thread run through his hand
    return P(e=.0, long=1.2, hip=(0, .62, 1.10), hips=(34, 0, 0), spine=(34, 0, 0), look=(0, -34), crown=(-4, 8), clavL=(20, 0), handR=pol((-.42, .10, -.30)), axis=(-140, 4), gripR=(-.1,), handL=pol((.02, -.50, -.36)), pointL=pol((0, -.7, -.7)), palmL=pol((-.2, .6, -.7)), poleL=pol((.8, .1, -.4)), fistL=(.45,),
             ribs=(.7, rib((0, -30), (0, -50), (0, -46))), tent=(.88, [way(D(180 + 60 * s, -50), D(180 + 44 * s, -40), D(180 + 30 * s, -20), D(180 + 40 * s, 0), D(180 + 70 * s, 14)) for s in SA]))
def plunge(z, w):
    return P(e=-1., long=1.45, hip=(0, .0, z), hips=(172, 0, 0), spine=(2, 0, 0), look=(0, 14), clavR=(10, 14), clavL=(10, 14), crown=(-30, 0), sea=(3., 3., 3.), inside=True, cape=None, arm=(1.25,), world=dict(axis=(0, -89), tip=(0, -.08, z - 2.36), holdR=(-.30, (-.6, 0, 0), (-1, .1, .1)), holdL=(-.62, (.6, 0, 0), (1, .1, .1))),
             ribs=(.96, rib((0, 90 - 24 * w), (10, 90 - 10 * w), (24, 90 - 26 * w))), cloth=(.95, [way(D(180 - m * 40, 90 - 20 * w), D(180 - m * 40, 90 - 8 * w), D(180 - m * 36, 90 - 14 * w), D(180 - m * 40, 90 - 40 * w), n=4) for m in MM]), tent=(.97, ten((0, 90 - 10 * w), (20, 90 - 14 * w), (50, 90 - 20 * w), (90, 90 - 34 * w), (140, 90 - 70 * w))), fil=(.95, [way(D(a, 80), D(a, 70), n=2) for a in (130, -130)]))
@pose
def v3(): return plunge(.62, 1.)      # and he after it, point first
@pose
def v4(): return plunge(-1.15, 1.25)      # the last of him
# ---------------------------------------------------------------- recall 2: the ascent
@pose
def u1():      # he calls it: one hand up, everything drawn long toward it
    return P(e=-.5, long=1.2, hip=(0, .06, 1.16), hips=(-10, 0, 8), spine=(-16, 0, 10), look=(8, 52), crown=(16, 6), clavL=(-10, 26), **{**LOW, 'axis': (-150, -26)}, handL=pol((.16, -.20, .62)), pointL=pol((.0, -.2, 1)), palmL=pol((-.3, -.9, .1)), poleL=pol((.8, .4, .1)), fistL=(.08,), tall=(1.05,), arm=(1.12,),
             tent=(.88, [way(D(a, -78), D(a, -86), D(a + 40, -70), D(a + 90, -34), D(a + 140, 6)) for a in TA]))
def hang(z, e, w, tw):      # he hangs on its arms by one hand, all of him streaming down
    return P(e=e, long=1.5, hip=(0, .06, z), hips=(-6, 0, 10), spine=(-10, 0, 8), look=(4, 40), crown=(-20, 0), clavL=(-8, 28), sea=(3., 3., 3.), inside=True, handR=pol((-.44, .02, -.32)), axis=(-128, -26), gripR=(-.1,), handL=pol((.08, -.06, .66)), pointL=pol((0, 0, 1)), palmL=pol((-.6, -.7, 0)), poleL=pol((.8, .3, .2)), fistL=(.75,), tall=(1.08,), arm=(1.15,), cape=None,
             ribs=(.93, rib((0, -90 + 40 * w), (tw, -90 + 16 * w), (2 * tw, -90 + 20 * w))), cloth=(.92, [way(D(180 - m * 30, -46), D(180 - m * 30, -74), D(180 - m * 30, -84), D(180 - m * 30, -76), n=4) for m in MM]), tent=(.96, ten((0, -86), (tw, -86), (2 * tw, -84), (4 * tw, -80), (6 * tw, -64))))
@pose
def u2(): return hang(1.62, .9, 1.9, 0)      # it has him: its bell fills, his opens
@pose
def u3(): return hang(2.5, -.8, .55, 14)      # one great beat, and both shut
@pose
def u4(): return hang(4.6, -1., .35, 20)
# ---------------------------------------------------------------- recall 3: the diving bell
@pose
def b1():      # he folds his arms round the lance and looks up into it
    return P(e=.3, long=1.1, hip=(0, .06, .90), hips=(4, 0, 0), spine=(4, 0, 0), look=(0, 48), crown=(6, 10), clavR=(20, 0), clavL=(20, 0), world=dict(axis=(-90, 89), tip=(0, -.40, 3.42), holdR=(.12, (-.5, -.2, .1), (-.8, .3, -.5)), holdL=(-.14, (.5, -.2, .1), (.8, .3, -.5))),
             ribs=(.7, rib((0, -40), (0, -62), (0, -50))), tent=(.92, [way(D(a, -56), D(a + 60, -24), D(a + 120, -4), D(a + 170, 2), D(a + 230, 0)) for a in TA]))
@pose
def b2():      # inside, curled up
    k = I.POSE['crush'](); k.update(hip=(0, .06, .34), look=(6, -30), wing=.6, gripR=(.16,), gripL=(.30,)); return k
I.SETS['board'] = [x for x in I.POSE if x not in old]
if '--' in sys.argv: I.main()
