"""hadal_punch_poses.py - three directions for Hadal's two basic attacks, still poses only (docs/HADAL_MOVES.md, "Basic attacks and defeat again"). Same tool and words as hadal_idea_poses.py.
  look: blender -b hadal.blend --python scripts/hadal_punch_poses.py -- look OUTDIR name,name [size]        save: bash scripts/hadal_punch.sh poses
Names: direction (h the harpoon, o the undertow, k the breaker), blow (1, 2), moment (a wound up, b the hit, c after it). He faces -Y, x is his left."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
_v = sys.argv; sys.argv = [a for a in sys.argv if a != '--']      # the parent file must not run its own main
import hadal_board_poses as B
sys.argv = _v
from hadal_board_poses import *
from hadal_board_poses import I, rib, ten, flow, TA, RA, MM, SA, CA, bundle
old4 = set(I.POSE)
SHUT = lambda x=0.: bundle(RA, ((x * .4, .86, -.28), (0, -.4, -.8), .40, 0), ((x * .7, .96, -.10), (0, 0, -1), .22, 0), ((x, .98, .0), (0, 0, -1), .18, 0))      # the bell snapped shut behind him
TAIL = lambda x=0., w=1.: [way((.22 * s * w + x * .3, .95, -.20), (.16 * s * w + x * .6, .98, -.08), (.12 * s * w + x * .8, .99, .02), (.16 * s * w + x, .98, .05), (.30 * s * w + x, .94, .08)) for s in SA]      # all tentacles in one long line behind him
CAPE = lambda x=0., up=0.: [way((m * .20 + x * .4, .92, .16 + up), (m * .16 + x * .7, .97, .04 + up), (m * .13 + x, .98, up), (m * .18 + x, .97, .04 + up), n=4) for m in MM]
OPEN = lambda k=1., lo=-4: rib((0, lo + 14), (0, lo - 8), (0, lo - 34 * k))                                    # burst open like a parachute
SPIN = lambda q, lo=0: np.stack([way(D(a + 14 * q, -8 + lo), D(a + 52 * q, -16 + lo), D(a + 92 * q, -14 + lo), n=3) for a in RA])          # the skirt flung out by the turn, wound one way (q = 1 or -1)
ARMS = lambda q, up=2: [way(D(a + 6 * q, -34), D(a + 30 * q, -8), D(a + 62 * q, up), D(a + 98 * q, up + 3), D(a + 136 * q, up + 6)) for a in TA]      # and the tentacles further out in the same spiral
COILED = lambda q=1: [way(D(a, -66), D(a + 40 * q, -54), D(a + 100 * q, -24), D(a + 165 * q, 0), D(a + 225 * q, 14)) for a in TA]
WING = lambda az, el=10, w=26, k=0.: [way(D(az - m * w, el), D(az + k * .5 - m * w, el + 4), D(az + k - m * w, el - 4), D(az + k * 1.4 - m * (w + 4), el - 12), n=4) for m in MM]                    # the cloak spread out towards az
TRAIN = lambda az=180, turn=0., el=-34, fan=9, lift=6: [way(D(az - turn * .1 + fan * 1.6 * s, el), D(az - turn * .3 + fan * s, el * .55), D(az - turn * .55 + fan * .7 * s, el * .2), D(az - turn * .8 + fan * .8 * s, lift * .5), D(az - turn + fan * 1.5 * s, lift)) for s in SA]      # all tentacles as one tail towards az, bent by `turn` when he spins: never spread like legs
FREE = dict(pointL=pol((.3, .9, .1)), palmL=pol((-.4, .1, -.9)), poleL=pol((.5, .1, .7)), fistL=(.05,))
# ================================================================ 1 the harpoon: two straight lines, from his right and from his left
@pose
def h1a():      # pressed together like a spring, the lance drawn all the way back past his hip
    return P(e=.3, long=1.15, hip=(-.10, .60, .62), hips=(20, -10, -52), spine=(12, 6, -58), look=(0, -8), clavR=(-30, 12), clavL=(22, 6), crown=(-20, 6), handR=pol((-.60, .46, .04)), axis=(-10, 2), gripR=(.40,), poleR=pol((-.7, .4, .5)), awayR=(-.3, -.1, -.5), arm=(1.6,), armL=(1.2,), tall=(.88,),
             handL=pol((.16, -.64, -.06)), pointL=pol((0, -1, .1)), palmL=pol((-.6, 0, -.7)), poleL=pol((.6, .2, -.6)), fistL=(.05,), ribs=(.8, rib((0, -20), (0, -52), (0, -84))), cape=None, cloth=(.85, WING(196, -6, 14)), tent=(.92, COILED()))
@pose
def h1b():      # one line from the tips of the tentacles to the point of the lance
    return P(e=-1., long=1.6, hip=(.08, -.74, .74), hips=(60, 10, 26), spine=(8, -10, 34), look=(0, -4), clavR=(30, -2), clavL=(-26, 2), crown=(-20, -8), handR=pol((.06, -.78, -.06)), axis=(0, -11), gripR=(-.10,), poleR=pol((-.7, .1, .3)), awayR=(0, -.1, -.6), arm=(1.7,), armL=(1.25,), tall=(1.18,), sharp=(1.10,), handL=pol((.34, .60, .06)), **FREE,
             ribs=(.95, SHUT()), cape=None, cloth=(.94, CAPE(0, .06)), tent=(.96, TAIL(0, .7)))
@pose
def h1c():      # he stops dead in the open bell; everything behind him flies on
    return P(e=1.35, long=1.35, wing=1.25, hip=(.10, -.60, .92), hips=(26, 12, 36), spine=(20, -8, 30), look=(0, -5), clavR=(26, -2), clavL=(-22, 8), crown=(16, 4), handR=pol((.06, -.80, -.14)), axis=(2, -8), gripR=(-.10,), poleR=pol((-.7, .1, .3)), awayR=(0, -.1, -.6), arm=(1.55,), armL=(1.2,), sharp=(1.15,), handL=pol((.62, .36, .16)), **FREE,
             ribs=(.95, OPEN(.8, 0)), cape=None, cloth=(.95, [way(D(180 - m * 32, 30), D(180 - m * 36, 34), D(180 - m * 42, 24), D(180 - m * 50, 4), n=4) for m in MM]), tent=(.96, TRAIN(176, 0, -30, 9, 10)))
@pose
def h2a():      # the other way round: both hands on the shaft at his left hip, his back almost to the enemy
    return P(e=.3, long=1.15, hip=(.12, .58, .66), hips=(18, 10, 50), spine=(12, -6, 58), look=(0, -8), clavR=(26, 6), clavL=(-26, 8), crown=(-20, 6), handR=pol((.52, .02, -.16)), axis=(8, 2), gripR=(.12,), poleR=pol((-.2, -.6, .5)), awayR=(.2, -.3, .5), arm=(1.4,), armL=(1.3,), tall=(.88,), onL=(1,), gripL=(-.42,), awayL=(.3, .2, .5), poleL=pol((.6, .4, .3)),
             ribs=(.8, rib((0, -20), (0, -52), (0, -84))), cape=None, cloth=(.85, WING(164, -6, 14)), tent=(.92, COILED(-1)))
@pose
def h2b():
    return P(e=-1., long=1.6, hip=(-.10, -.70, .92), hips=(56, -12, -22), spine=(6, 10, -34), look=(0, -4), clavR=(-6, 4), clavL=(28, 0), crown=(-20, -8), handR=pol((.12, -.62, .02)), axis=(-1, -14), gripR=(-.34,), poleR=pol((-.7, .3, .1)), awayR=(-.2, .1, .6), arm=(1.5,), armL=(1.4,), tall=(1.16,), sharp=(1.08,), onL=(1,), gripL=(.04,), awayL=(.2, -.1, .6), poleL=pol((.7, .1, .1)),
             ribs=(.95, SHUT(-.10)), cape=None, cloth=(.94, CAPE(-.18, .10)), tent=(.96, TAIL(-.16, .7)))
@pose
def h2c():
    return P(e=1.35, long=1.35, wing=1.25, hip=(-.10, -.56, 1.02), hips=(22, -12, -30), spine=(18, 8, -34), look=(0, -5), clavR=(-4, 4), clavL=(24, 4), crown=(16, 4), handR=pol((.10, -.62, -.06)), axis=(-2, -12), gripR=(-.34,), poleR=pol((-.7, .3, .1)), awayR=(-.2, .1, .6), arm=(1.4,), armL=(1.35,), sharp=(1.15,), onL=(1,), gripL=(.04,), awayL=(.2, -.1, .6), poleL=pol((.7, .1, .1)),
             ribs=(.95, OPEN(.8, 0)), cape=None, cloth=(.95, [way(D(184 - m * 32, 30), D(184 - m * 36, 34), D(184 - m * 42, 24), D(184 - m * 50, 4), n=4) for m in MM]), tent=(.96, TRAIN(188, 0, -30, 9, 10)))
# ================================================================ 2 the undertow: he turns with the whole skirt, one blow winds up the next
@pose
def o1a():      # wound up to his right as far as he goes, the lance flat behind him, the skirt wrapped tight round him
    return P(e=.4, long=1.05, hip=(-.10, .34, .84), hips=(14, -14, -62), spine=(12, -8, -62), look=(10, -7), clavR=(-28, 6), clavL=(20, 2), crown=(-14, 12), handR=pol((-.58, .34, .02)), axis=(-158, 4), gripR=(-.34,), poleR=pol((-.4, .5, -.6)), awayR=(-.3, -.1, -.5), arm=(1.4,), armL=(1.2,), tall=(.92,),
             handL=pol((.04, -.62, -.04)), pointL=pol((-.2, -1, .05)), palmL=pol((-.6, .1, -.7)), poleL=pol((.6, .2, -.6)), fistL=(.05,), ribs=(.85, np.stack([way(D(a + 16, -14), D(a + 44, -46), D(a + 70, -76), n=3) for a in RA])), cape=None, cloth=(.9, WING(150, -10, 14, -40)), tent=(.93, COILED(1)))
@pose
def o1b():      # the hit: the lance out at full length, he hangs back against it, the skirt a wheel
    return P(e=1.1, long=1.6, wing=1.05, hip=(.14, .02, .92), hips=(4, 18, 14), spine=(8, 10, 26), look=(-4, -7), clavR=(28, 0), clavL=(-22, 10), crown=(8, 10), handR=pol((-.02, -.88, -.10)), axis=(-1, -17), gripR=(-.30,), poleR=pol((-.7, .1, .2)), awayR=(-.1, -.1, -.6), arm=(1.65,), armL=(1.35,), tall=(1.06,), sharp=(1.12,), handL=pol((.72, .30, .10)), **FREE,
             ribs=(.95, SPIN(-1)), cape=None, cloth=(.95, WING(206, 10, 17, -34)), tent=(.96, TRAIN(226, 104, -26, 8, 4)))
@pose
def o1c():      # it does not stop: past the enemy, round to his left and behind him; that is the next coil
    return P(e=.8, long=1.5, wing=1.05, hip=(.12, .10, .88), hips=(12, 14, 58), spine=(12, 6, 62), look=(-14, -7), clavR=(30, 0), clavL=(-26, 6), crown=(4, 10), handR=pol((.62, -.40, .02)), axis=(118, 2), gripR=(-.46,), poleR=pol((-.2, -.7, .3)), awayR=(.3, -.3, -.5), arm=(1.55,), armL=(1.25,), sharp=(1.12,), handL=pol((.36, .60, .04)), **FREE,
             ribs=(.93, SPIN(-1, -14)), cape=None, cloth=(.95, WING(236, 8, 17, -36)), tent=(.96, TRAIN(262, 112, -26, 8, 4)))
@pose
def o2a():      # wound up to his left, the lance behind his left shoulder
    return P(e=.4, long=1.05, hip=(.10, .32, .84), hips=(14, 14, 64), spine=(12, 8, 66), look=(-12, -7), clavR=(30, 2), clavL=(-26, 4), crown=(-14, 12), handR=pol((.62, -.06, .06)), axis=(152, 8), gripR=(-.38,), poleR=pol((-.1, -.7, .4)), awayR=(.3, -.3, -.5), arm=(1.5,), armL=(1.2,), tall=(.92,), handL=pol((.40, .46, -.10)), **FREE,
             ribs=(.85, np.stack([way(D(a - 16, -14), D(a - 44, -46), D(a - 70, -76), n=3) for a in RA])), cape=None, cloth=(.9, WING(210, -10, 14, 40)), tent=(.93, COILED(-1)))
@pose
def o2b():      # the backhand
    return P(e=1.1, long=1.6, wing=1.05, hip=(-.12, .02, .96), hips=(4, -18, -10), spine=(8, -10, -22), look=(4, -7), clavR=(-2, 10), clavL=(16, 6), crown=(8, 10), handR=pol((-.10, -.88, .02)), axis=(3, -17), gripR=(-.34,), poleR=pol((-.6, .1, -.6)), awayR=(-.4, -.1, .5), arm=(1.65,), armL=(1.35,), tall=(1.06,), sharp=(1.12,), handL=pol((.70, .34, .10)), **FREE,
             ribs=(.95, SPIN(1)), cape=None, cloth=(.95, WING(154, 10, 17, 34)), tent=(.96, TRAIN(134, -104, -26, 8, 4)))
@pose
def o2c():
    return P(e=.8, long=1.5, wing=1.05, hip=(-.12, .12, .90), hips=(12, -14, -54), spine=(12, -6, -58), look=(12, -7), clavR=(-26, 8), clavL=(20, 4), crown=(4, 10), handR=pol((-.78, .04, .04)), axis=(-116, 2), gripR=(-.46,), poleR=pol((-.2, .6, -.6)), awayR=(-.3, .2, -.5), arm=(1.45,), armL=(1.25,), sharp=(1.12,), handL=pol((.10, -.66, .02)), pointL=pol((-.2, -1, .1)), palmL=pol((-.6, .1, -.7)), poleL=pol((.6, .2, -.6)), fistL=(.05,),
             ribs=(.93, SPIN(1, -14)), cape=None, cloth=(.95, WING(124, 8, 17, 36)), tent=(.96, TRAIN(98, -112, -26, 8, 4)))
# ================================================================ 3 the breaker: down with all his weight, and up again
@pose
def k1a():      # high up on the open bell, bent back, the lance over his head in both hands
    return P(e=1.2, long=1.15, wing=1.1, hip=(0, .34, 1.52), hips=(-24, 0, -8), spine=(-30, 0, -12), look=(0, 14), clavR=(-6, 26), clavL=(-2, 26), crown=(16, 10), handR=pol((.10, .10, .62)), axis=(-170, 34), gripR=(-.52,), poleR=pol((-.7, -.4, .3)), awayR=(-.3, -.6, .4), arm=(1.3,), armL=(1.3,), tall=(1.08,), sharp=(1.05,), onL=(1,), gripL=(-.80,), awayL=(.3, -.6, .4), poleL=pol((.7, -.4, .3)),
             ribs=(.9, OPEN(1., -6)), cape=None, cloth=(.9, WING(180, -26, 20)), tent=(.93, [way(D(a, -64), D(a, -78), D(180 + 30 * s, -72), D(180 + 40 * s, -50), D(180 + 60 * s, -20)) for a, s in zip(TA, SA)]))
@pose
def k1b():      # the hit: folded over the blow, bell and tentacles thrown up behind him
    return P(e=.9, long=1.6, wing=1.25, hip=(0, -.30, .86), hips=(58, 0, 4), spine=(44, 0, 6), look=(0, 12), clavR=(24, -8), clavL=(24, -8), crown=(24, -6), handR=pol((.18, -.60, -.42)), axis=(0, -20), gripR=(-.26,), poleR=pol((-.8, .2, .2)), awayR=(-.4, .3, .5), arm=(1.55,), armL=(1.55,), tall=(1.12,), sharp=(1.12,), onL=(1,), gripL=(-.66,), awayL=(.4, .3, .5), poleL=pol((.8, .2, .2)),
             ribs=(.95, np.stack([way(D(180 + .55 * ((a + 360) % 360 - 180), 14), D(180 + .62 * ((a + 360) % 360 - 180), 26), D(180 + .7 * ((a + 360) % 360 - 180), 22), n=3) for a in RA])), cape=None, cloth=(.95, [way(D(180 - m * 26, 54), D(180 - m * 32, 50), D(180 - m * 38, 32), D(180 - m * 44, 8), n=4) for m in MM]), tent=(.96, [way((.26 * s, .82, .22), (.18 * s, .84, .44), (.12 * s, .78, .60), (.12 * s, .72, .66), (.22 * s, .74, .58)) for s in SA]))
@pose
def k1c():      # he comes down on it, the skirt falls over the blow; the lance stays low: the next coil
    return P(e=1.3, long=1.3, wing=1.2, hip=(-.02, -.30, .58), hips=(40, 0, -14), spine=(40, 0, -16), look=(0, 0), clavR=(10, -8), clavL=(20, -8), crown=(-6, 0), handR=pol((.02, -.42, -.56)), axis=(-22, -16), gripR=(-.46,), poleR=pol((-.8, .3, .2)), awayR=(-.4, .3, .5), arm=(1.35,), armL=(1.5,), onL=(1,), gripL=(-.80,), awayL=(.4, .3, .5), poleL=pol((.8, .2, .2)),
             ribs=(.95, OPEN(.6, 2)), cape=None, cloth=(.93, WING(180, 14, 30)), tent=(.96, TRAIN(178, 0, -20, 10, 8)))
@pose
def k2a():      # low, the lance dragged behind him, point near the ground
    return P(e=.5, long=1.25, hip=(-.12, .42, .52), hips=(28, -10, -56), spine=(26, -8, -52), look=(0, 0), clavR=(-22, -6), clavL=(22, 0), crown=(-18, 8), handR=pol((-.40, .30, -.40)), axis=(-156, -8), gripR=(-.40,), poleR=pol((-.5, .5, .3)), awayR=(-.3, -.1, -.5), arm=(1.35,), armL=(1.4,), tall=(.88,), onL=(1,), gripL=(-.72,), awayL=(.2, -.5, .3), poleL=pol((.4, -.7, .2)),
             ribs=(.88, rib((0, -8), (0, -40), (0, -72))), cape=None, cloth=(.9, WING(160, -14, 16)), tent=(.93, COILED()))
@pose
def k2b():      # torn up through the enemy: all of him goes up with it
    return P(e=-.95, long=1.7, wing=1.15, hip=(.04, -.34, 1.40), hips=(-6, 10, 24), spine=(-16, 6, 30), look=(0, 10), clavR=(24, 18), clavL=(4, 20), crown=(-10, 8), handR=pol((.16, -.72, .30)), axis=(6, 24), gripR=(-.34,), poleR=pol((-.8, .1, -.3)), awayR=(-.3, .3, -.5), arm=(1.6,), armL=(1.6,), tall=(1.2,), sharp=(1.24,), onL=(1,), gripL=(-.70,), awayL=(.4, .3, -.4), poleL=pol((.8, .2, -.3)),
             ribs=(.94, bundle(RA, ((0, .34, -.94), (0, -.8, -.3), .40, 0), ((0, .44, -.90), (0, -.8, -.3), .22, 0), ((0, .50, -.86), (0, -.8, -.3), .18, 0))), cape=None, cloth=(.93, [way((m * .20, .55, -.50), (m * .20, .62, -.60), (m * .20, .66, -.62), (m * .26, .72, -.50), n=4) for m in MM]), tent=(.96, [way((.18 * s, .50, -.84), (.14 * s, .58, -.78), (.12 * s, .68, -.70), (.18 * s, .80, -.54), (.36 * s, .88, -.24)) for s in SA]))
@pose
def k2c():      # and over his head, the bell opens under him: the next blow is ready
    k = I.POSE['k1a'](); k.update(e=1.35, hip=(.02, .02, 1.66), hips=(-14, 4, 10), spine=(-20, 0, 12), axis=(150, 56), look=(0, 6), handR=pol((.20, -.10, .64)), cloth=(.95, WING(180, 14, 32)), long=1.2, tent=(.95, [way((.20 * s, .30, -.92), (.14 * s, .34, -.93), (.12 * s, .44, -.88), (.16 * s, .62, -.76), (.28 * s, .80, -.50)) for s in SA])); return k
I.SETS['punch'] = [x for x in I.POSE if x not in old4]
# a pose is worked out once and kept (review/hadal_ideas/punch), so several Blenders can share the work: ... -- part name,name
import hashlib, pickle
KEEP = r"C:\Champ Tester\review\hadal_ideas\punch"; build0 = I.build
def build(p, n):
    f = os.path.join(KEEP, f"{n}_{hashlib.md5(repr(sorted((k, np.asarray(v, dtype=object).tolist() if not isinstance(v, (float, int, bool, type(None), dict)) else v) for k, v in I.POSE[n]().items())).encode()).hexdigest()[:10]}.pkl")
    if os.path.exists(f): q, loc, sc = pickle.load(open(f, 'rb')); return {b: Quaternion(v) for b, v in q.items()}, loc, sc
    R = build0(p, n); pickle.dump(({b: tuple(v) for b, v in R[0].items()}, R[1], R[2]), open(f, 'wb')); return R
I.build = build
if '--' in sys.argv:
    a_ = sys.argv[sys.argv.index('--') + 1:]
    if a_[0] == 'part': p_0 = I.start(); [build(p_0, n) for n in a_[1].split(',')]
    else: I.main()
