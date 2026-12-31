"""hadal_lead_poses.py - the moments of the storyboard "the tether in his movement" (docs/HADAL_MOVES.md, "Commanding the jelly"). Same tool and words as hadal_board_poses.py: look / save.
  look: blender -b hadal.blend --python scripts/hadal_lead_poses.py -- look OUTDIR name,name [size]        save: ... -- save review/hadal_ideas/lead.blend lead
Letters: a setting off, t the sharp turn, l the jelly left behind. He faces -Y, x is his left. Where the jelly is, stands in hadal_lead_scene.js."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
_v = sys.argv; sys.argv = [a for a in sys.argv if a != '--']      # the parent file must not run its own main
import hadal_board_poses as B
sys.argv = _v
from hadal_board_poses import *
from hadal_board_poses import I, rib, ten, flow, TA, RA, MM, SA, CA, bundle
old3 = set(I.POSE)
BACK = dict(handR=pol((-.46, .26, -.18)), axis=(-166, -14), gripR=(-.2,))                                 # lance along his side, point behind him
SHUT = lambda: bundle(RA, ((0, .80, -.40), (0, -.4, -.8), .44, 0), ((0, .95, -.20), (0, 0, -1), .26, 0), ((0, .98, -.05), (0, 0, -1), .22, 0))
TRAIL = lambda x=0.: [way((.24 * s + x * .3, .92, -.24), (.18 * s + x * .6, .97, -.12), (.14 * s + x * .8, .98, 0), (.22 * s + x, .96, .06), (.40 * s + x, .90, .10)) for s in SA]
CAPE = lambda x=0.: [way((m * .20 + x * .4, .92, .16), (m * .18 + x * .7, .97, .02), (m * .16 + x, .98, -.04), (m * .22 + x, .96, .02), n=4) for m in MM]
HOLD = dict(handL=pol((.74, .34, -.02)), pointL=pol((.7, .7, .0)), palmL=pol((-.6, .1, -.7)), poleL=pol((.8, -.1, .5)), fistL=(.75,))      # the hand that leads it, trailing at his side
def swim(e=-.6, z=1.0, yaw=-8, tilt=0, x=0., left=HOLD, look=(0, 4), **k):      # his swim, head first, one long line
    return P(**{**dict(e=e, long=1.35, hip=(0, .0, z), hips=(50, tilt, yaw), spine=(2, 0, yaw), look=look, crown=(-24, 4), clavR=(-10, 4), clavL=(-8, 0), stream=(0, 3., 0), ribs=(.9, SHUT()), cape=None, cloth=(.9, CAPE(x)), tent=(.94, TRAIL(x))), **BACK, **left, **k})
# ---------------------------------------------------------------- setting off
@pose
def a1():      # he reaches out along the thread and closes his hand; the bell fills
    return P(e=1.15, long=1.25, wing=1.05, hip=(0, .10, .84), hips=(16, 0, 14), spine=(14, 0, 24), look=(-20, 4), crown=(6, 8), clavL=(16, 10), handR=pol((-.48, .20, -.22)), axis=(-158, -8), gripR=(-.2,), handL=pol((.60, -.58, .10)), pointL=pol((.7, -.7, .1)), palmL=pol((.3, .1, -.9)), poleL=pol((.6, .5, -.6)), fistL=(.8,), armL=(1.25,),
             ribs=(.8, rib((0, -8), (0, -30), (0, -52))), cape=None, cloth=(.75, [way(D(180 - m * 26, -30), D(180 - m * 26, -50), D(180 - m * 26, -52), D(180 - m * 28, -34), n=4) for m in MM]), tent=(.92, [way((.20 * s, .30, -.90), (.16 * s, .46, -.84), (.12 * s, .66, -.70), (.18 * s, .84, -.46), (.34 * s, .92, -.14)) for s in SA]))
@pose
def a2():      # the tug: fist past his hip like a swimmer's arm, the bell snaps shut, he leaps
    return swim(e=-1., z=.94, yaw=-22, long=1.45, tall=(1.10,), arm=(1.2,), armL=(1.35,), left={**HOLD, 'handL': pol((.78, .66, .06)), 'pointL': pol((.5, .9, .1)), 'fistL': (.95,)})
@pose
def a3(): return swim()      # on his way, the thread runs out of his hand
# ---------------------------------------------------------------- the sharp turn
@pose
def t1():      # still going the old way: the hand shoots out to the side and catches the thread
    return swim(e=.7, z=.98, yaw=12, look=(30, 6), long=1.3, ribs=(.85, rib((0, -20), (0, -40), (0, -50))), clavL=(10, 12), left=dict(handL=pol((.92, -.16, .16)), pointL=pol((1, -.2, .2)), palmL=pol((0, -.5, -.8)), poleL=pol((.1, .7, -.7)), fistL=(.95,), armL=(1.45,)))
OUT = lambda k=1.: [way((-.70 * k, .30 + .3 * s, -.60), (-.88 * k, .36 + .22 * s, -.34), (-.95 * k, .40 + .16 * s, -.08), (-.92 * k, .50 + .22 * s, .06), (-.80 * k, .66 + .36 * s, .14)) for s in SA]
@pose
def t2():      # he hangs in it: arm and thread one line, all of him flung out on the other side
    return P(e=1.0, long=1.45, wing=1.1, hip=(-.10, .0, 1.02), hips=(8, 50, 10), spine=(6, 22, 14), look=(28, 6), crown=(14, 6), clavL=(4, 34), clavR=(-6, 8), handL=pol((.94, -.10, .40)), pointL=pol((1, -.1, .3)), palmL=pol((0, -.6, -.8)), poleL=pol((.1, .8, -.6)), fistL=(.95,), armL=(1.6,), arm=(1.35,), handR=pol((-.66, .10, .06)), axis=(-92, -4), gripR=(-.4,), poleR=pol((-.5, .6, -.5)), tall=(1.10,),
             ribs=(.85, [way((-.62 + .5 * np.sin(np.radians(a)), .10 - .55 * np.cos(np.radians(a)), -.50), (-.86 + .3 * np.sin(np.radians(a)), .20 - .40 * np.cos(np.radians(a)), -.36), (-.94, .26 - .30 * np.cos(np.radians(a)), -.30), n=3) for a in RA]), cape=None, cloth=(.9, [way((-.66, .50 + .3 * m, .20), (-.80, .52 + .34 * m, .10), (-.86, .52 + .36 * m, .0), (-.84, .56 + .4 * m, -.02), n=4) for m in MM]), tent=(.94, OUT()))
@pose
def t3():      # and is let go in the new direction: shut, long, the tentacles still swinging in behind him
    return swim(e=-1., z=.98, yaw=-14, tilt=-10, x=-.34, long=1.5, tall=(1.12,), left=dict(handL=pol((.52, .16, .04)), pointL=pol((.8, .5, .2)), palmL=pol((-.2, .6, -.7)), poleL=pol((.7, -.2, .6)), fistL=(.15,)))
# ---------------------------------------------------------------- the jelly left behind
@pose
def l1():      # the thread is out: it drags his arm back, and he looks round
    return swim(e=-.2, z=1.0, yaw=16, look=(62, 6), long=1.3, clavL=(-24, 14), left=dict(handL=pol((.78, .84, .22)), pointL=pol((.6, .8, .2)), palmL=pol((-.8, .1, -.5)), poleL=pol((.9, .1, .4)), fistL=(.95,), armL=(1.55,)))
@pose
def l2():      # `haul` at 0.21: coiled over it
    return P(e=1.3, long=1.3, wing=1.1, hip=(.05, .16, .50), hips=(30, 8, 18), spine=(38, 2, 24), look=(0, 16), clavR=(-14, 6), clavL=(-6, -6), crown=(-16, 12), handR=pol((-.52, .34, -.16)), axis=(-146, -10), gripR=(-.30,), poleR=pol((-.6, .4, -.4)), awayR=(-.3, .1, .1), handL=pol((.22, -.46, -.44)), pointL=pol((.1, -.8, .2)), palmL=pol((-.7, .1, -.3)), poleL=pol((.9, .3, .1)), fistL=(.95,), tall=(.84,), arm=(1.3,), cape=None,
             cloth=(.8, [way(D(180 - m * 30, -10), D(180 - m * 30, -30), D(180 - m * 30, -40), D(180 - m * 30, -30), n=4) for m in MM]), tent=(.92, [way(D(a, -72), D(a + 10, -80), D(a + 60, -50), D(a + 130, -20), D(a + 190, 10)) for a in TA]))
@pose
def l3():      # `haul` at 0.31: the whole body goes up and back with the thread
    return P(e=-.95, long=1.45, wing=1.15, hip=(-.06, .34, 1.52), hips=(-30, 10, 34), spine=(-36, 8, 46), look=(0, 22), clavR=(-20, -4), clavL=(10, 34), crown=(22, -14), handR=pol((-.80, .34, -.10)), axis=(-122, -20), gripR=(-.42,), poleR=pol((-.4, .7, -.4)), awayR=(-.5, .1, .2), handL=pol((.26, -.06, 1.0)), pointL=pol((.1, .3, 1)), palmL=pol((-.9, .3, -.1)), poleL=pol((.95, .1, .1)), fistL=(.95,), tall=(1.20,), sharp=(1.38,), arm=(1.95,), armL=(1.85,), cape=None,
             cloth=(.9, [way(D(180 - m * 30, 34), D(180 - m * 32, 44), D(180 - m * 34, 30), D(180 - m * 38, 6), n=4) for m in MM]), tent=(.94, [way(D(176 - 14 * s, -62 + 8 * c), D(172 - 8 * s, -44 + 8 * c), D(170 + 6 * s, -26 + 6 * c), D(172 + 14 * s, -8), D(174 + 20 * s, 6)) for s, c in zip(SA, CA)]))
@pose
def l4():      # already swimming on, one open hand out for it
    return swim(e=-.3, z=1.0, yaw=10, look=(34, 10), left=dict(handL=pol((.78, .10, .20)), pointL=pol((.9, .3, .4)), palmL=pol((.1, .3, .9)), poleL=pol((.3, .3, -.9)), fistL=(.10,), armL=(1.2,)))
I.SETS['lead'] = [x for x in I.POSE if x not in old3]
if '--' in sys.argv: I.main()
