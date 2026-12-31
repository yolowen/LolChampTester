"""hadal_strand_poses.py - the moments of the storyboard for yolowen's recall, "The Strand" (docs/HADAL_MOVES.md). Same tool and words as hadal_board_poses.py: look / save.
  look: blender -b hadal.blend --python scripts/hadal_strand_poses.py -- look OUTDIR name,name [size]        save: ... -- save review/hadal_ideas/strand.blend strand"""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
_v = sys.argv; sys.argv = [a for a in sys.argv if a != '--']      # the parent file must not run its own main
import hadal_board_poses as B
sys.argv = _v
from hadal_board_poses import *
from hadal_board_poses import I, rib, ten, flow, TA, RA, MM, SA, CA, bundle
old2 = set(I.POSE)
def post(r=-.42, l=-.62, x=-.04, y=-.60, both=True): d = dict(axis=(0, -89), tip=(x, y, -.10), holdR=(r, (-.5, .2, .1), (-.8, .3, -.5))); return {**d, 'holdL': (l, (.5, .2, .1), (.8, .3, -.5))} if both else d
calm = lambda k=1.: [way(D(a, -66), D(a + 5 * s, -78), D(a + 10 * s, -74), D(a + 16 * s, -58), D(a + 24 * s, -34)) for a, s in zip(TA, SA)]
mantle = lambda w=.34: [way(D(180 - m * 30, -60), D(180 - m * 28, -74), D(180 - m * 26, -80), D(180 - m * 26, -72), n=4) for m in MM]
UP = dict(handL=pol((.10, -.14, .66)), pointL=pol((0, 0, 1)), palmL=pol((-.6, -.7, 0)), poleL=pol((.8, .3, .2)))
@pose
def s1():      # the lance goes in; bell shut, all the weight on it
    return P(e=-.35, long=1.15, hip=(0, .12, .82), hips=(10, 0, 0), spine=(20, 0, 0), look=(0, -34), crown=(-8, 6), world=post(), arm=(1.3,), armL=(1.3,), tall=(.95,), ribs=(.7, rib((0, -44), (0, -64), (0, -60))), cape=None, cloth=(.8, mantle()), tent=(.85, calm()))
@pose
def s2():      # the vigil: bowed over his hands, still
    return P(e=-.5, long=1.15, hip=(0, .18, .88), hips=(8, 0, 0), spine=(30, 0, 0), look=(0, -52), crown=(-26, 0), clavR=(4, -4), clavL=(4, -4), world=post(), arm=(1.3,), armL=(1.3,), ribs=(.75, rib((0, -52), (0, -70), (0, -68))), cape=None, cloth=(.85, mantle()), tent=(.85, calm()))
@pose
def s4():      # he lifts his head; the left hand leaves the lance and opens
    return P(e=-.2, long=1.15, hip=(0, .12, .96), hips=(4, 0, 4), spine=(4, 0, 12), look=(14, 40), crown=(6, 8), clavL=(-6, 14), world=post(both=False), arm=(1.3,), handL=pol((.40, -.42, .26)), pointL=pol((.25, -.65, .7)), palmL=pol((-.35, .35, .85)), poleL=pol((.8, .1, -.6)), fistL=(.04,), ribs=(.7, rib((0, -42), (0, -62), (0, -60))), cape=None, cloth=(.8, mantle()), tent=(.85, calm()))
@pose
def s5():      # he takes it, it winds round his arm; the lance comes out of the ground in the same pull
    return P(e=.9, long=1.2, wing=1.05, hip=(0, .04, .66), hips=(2, 0, 12), spine=(-2, 0, 16), look=(10, 46), crown=(12, 10), clavL=(-8, 28), clavR=(8, -4), **UP, fistL=(.8,), armL=(1.25,), tall=(.94,), handR=pol((-.50, -.10, -.34)), axis=(-150, -34), gripR=(-.2,), ribs=(.85, rib((0, -6), (0, -34), (0, -58))), cape=None, cloth=(.8, mantle()), tent=(.92, [way(D(a, -70), D(a + 8, -84), D(a + 30, -78), D(a + 70, -56), D(a + 120, -20)) for a in TA]))
def zip_(z):      # one pull, all of him one long line
    return P(e=-1., long=1.55, hip=(0, .0, z), hips=(-2, 0, 14), spine=(-6, 0, 12), look=(4, 44), crown=(-34, 0), clavL=(-8, 32), sea=(3., 3., 3.), inside=True, **{**UP, 'handL': pol((.04, -.04, .78))}, fistL=(.85,), armL=(1.5,), tall=(1.16,), handR=pol((-.30, .04, -.52)), axis=(-170, -80), gripR=(-.1,), cape=None,
             ribs=(.95, rib((0, -72), (14, -86), (28, -84))), cloth=(.95, [way(D(180 - m * 30, -70), D(180 - m * 30, -84), D(180 - m * 30, -87), D(180 - m * 30, -82), n=4) for m in MM]), tent=(.97, ten((0, -86), (14, -87), (28, -86), (56, -84), (84, -74))))
@pose
def s7(): return zip_(2.7)
@pose
def j1():      # the brake: the bell thrown open against the way he came, the tentacles run on under him and past
    return P(e=1.25, long=1.3, wing=1.15, hip=(0, .10, 1.0), hips=(-24, 0, 8), spine=(18, 0, 10), look=(0, -8), crown=(16, 14), clavR=(6, 6), clavL=(-10, 8), handR=pol((-.40, -.44, .10)), axis=(-30, 62), gripR=(-.3,), poleR=pol((-.8, .1, -.4)), arm=(1.2,), handL=pol((.62, -.22, .02)), pointL=pol((.7, -.6, .3)), palmL=pol((0, -.9, .2)), poleL=pol((.4, .5, -.7)), fistL=(.05,),
             ribs=(.9, rib((0, 6), (0, -14), (0, -34))), cape=None, cloth=(.9, [way(D(180 - m * 20, 30), D(180 - m * 26, 22), D(180 - m * 32, 4), D(180 - m * 38, -14), n=4) for m in MM]), tent=(.94, [way((.34 * s, -.30, -.85), (.30 * s, -.70, -.62), (.24 * s, -.94, -.22), (.30 * s, -.95, .06), (.46 * s, -.80, .34)) for s in SA]))
@pose
def j2():      # broken off early: the lance is out and is already his first stroke
    return P(e=-.7, long=1.4, hip=(0, .0, .98), hips=(48, 0, -16), spine=(2, 0, -14), look=(0, 4), crown=(-28, 4), clavR=(-10, 6), handR=pol((-.46, .26, -.18)), axis=(-166, -14), gripR=(-.2,), handL=pol((.26, -.56, -.08)), pointL=pol((.1, -1, 0)), palmL=pol((-.2, -.1, -1)), poleL=pol((.8, .1, -.4)), fistL=(.05,), stream=(0, 3., 0),
             ribs=(.9, bundle(RA, ((0, .80, -.40), (0, -.4, -.8), .44, 0), ((0, .95, -.20), (0, 0, -1), .26, 0), ((0, .98, -.05), (0, 0, -1), .22, 0))), cape=None, cloth=(.9, [way((m * .20, .92, .16), (m * .18, .97, .02), (m * .16, .98, -.04), (m * .22, .96, .02), n=4) for m in MM]), tent=(.94, [way((.24 * s, .92, -.24), (.18 * s, .97, -.12), (.14 * s, .98, 0), (.22 * s, .96, .06), (.40 * s, .90, .10)) for s in SA]))
def chute(z, look, left):      # the bell full of water under him, a parachute; tentacles still up from the fall
    return P(e=1.3, long=1.2, wing=1.2, hip=(0, .06, z), hips=(6, 0, -8), spine=(12, 0, -10), look=look, crown=(20, 16), clavR=(4, 10), clavL=(-6, 22), handR=pol((-.56, -.18, .04)), axis=(-64, -18), gripR=(-.2,), poleR=pol((-.6, .5, -.5)), **left, sea=(2., 2., 2.), cape=None,
             ribs=(.92, rib((0, 16), (0, -10), (0, -44))), cloth=(.92, [way(D(180 - m * 30, 44), D(180 - m * 32, 58), D(180 - m * 34, 40), D(180 - m * 38, 10), n=4) for m in MM]), tent=(.94, [way(D(a, -70), D(a + 6, -86), D(a + 24, -80), D(a + 60, -58), D(a + 110, -14)) for a in TA]))
@pose
def j3(): return chute(1.55, (0, -24), dict(handL=pol((.44, -.16, .50)), pointL=pol((.3, -.1, 1)), palmL=pol((-.3, -.9, .1)), poleL=pol((.8, .4, -.1)), fistL=(.02,)))
@pose
def j4(): return chute(1.15, (0, -34), dict(handL=pol((.40, -.20, .46)), pointL=pol((.3, -.1, 1)), palmL=pol((-.3, -.9, .1)), poleL=pol((.8, .4, -.1)), fistL=(.04,)))
I.SETS['strand'] = [x for x in I.POSE if x not in old2]
if '--' in sys.argv: I.main()
