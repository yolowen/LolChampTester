# The six moments of the dive (docs/HADAL_SPELL_IDEAS.md, second pass), read by hadal_idea_poses.py after hadal_idea_shots.py.
def along(b, e2, w, a, tw=0.):
    """One way for the piece of a rib or tentacle that sits at angle a round the bundle: the bundle runs along b, opened by w; e2 is where its front looks; tw turns it round the bundle."""
    b = nrm(A(b, float)); e2 = A(e2, float); e2 = nrm(e2 - b * (e2 @ b)); e1 = np.cross(b, e2); e1 = e1 if e1[0] >= 0 else -e1; q = np.radians(a + tw); return nrm(b + (e1 * np.sin(q) + e2 * np.cos(q)) * w)
def bundle(an, *rows):
    """rows: (b, e2, w, tw) for every piece; gives (chains, pieces, 3)."""
    return np.stack([np.stack([along(b, e2, w, a, tw) for b, e2, w, tw in rows]) for a in an])
@pose
def fall():      # he lets go of the last light: hips first through the black water, his face turned up to it
    return P(e=-.5, long=.80, wing=1.2, hip=(0, -.12, -.60), hips=(-54, 0, 0), spine=(16, 0, 0), look=(24, 72), clavR=(-14, 0), clavL=(-18, 0), crown=(10, 0), sea=(3., 3., 3.), inside=True, cape=None,
             world=dict(axis=(-108, -18), tip=(-2.58, .78, .74), R=((-.72, .16, 1.22), (-.95, .12, -.05), (.05, .2, 1.), (-.2, .5, -.8), .16), L=((.62, .62, .64), (.55, .82, .10), (-.10, -.05, 1.), (.5, -.2, -.8), .14)),
             ribs=(.95, bundle(RA, ((0, -.99, -.10), (0, .2, .9), .40, 0), ((0, -.96, .22), (0, .4, .8), .30, 0), ((0, -.80, .56), (0, .7, .5), .30, 0))),
             cloth=(.97, [way(D(180 - m * 30, -58), D(180 - m * 34, -30), D(180 - m * 34, 9 - 4 * abs(m)), D(180 - m * 33, 5), n=4) for m in MM]),
             tent=(.97, bundle(TA, ((0, -.95, .14), (0, .5, .8), .22, 0), ((0, -.70, .68), (0, .9, .4), .30, 0), ((0, -.42, .88), (0, 1, 0), .40, 10), ((0, -.30, .90), (0, 1, 0), .50, 20), ((0, -.15, .8), (0, 1, 0), .80, 40))), fil=(.95, [way((s * .3, -.8, .5), (s * .35, -.3, .9), n=2) for s in (1, -1)]))
@pose
def trench():      # the floor ends here, and he cuts it open
    return P(e=-1., long=1.5, hip=(0, .05, .16), hips=(74, 0, -14), spine=(-40, 0, -34), look=(10, 8), clavR=(-30, 0), clavL=(26, 4), crown=(-24, 8), sea=(.4, .4, .2), cape=None, inside=True, arm=(1.25,),
             world=dict(axis=(190, -25), tip=(-.80, 1.55, .02), holdR=(-.10, (-.7, .3, .3), (-.5, 0, .5)), L=((.40, -1.06, 1.26), (.15, -1, .05), (.2, 0, -1), (.7, .2, .1), .08)),
             ribs=(.98, bundle(RA, ((.34, .92, -.02), (0, 0, -1), .20, 0), ((.50, .86, .0), (0, 0, -1), .06, 0), ((.60, .80, .02), (0, 0, -1), .03, 0))),
             cloth=(.96, [way((m * .15 + .12, .95, .24), (m * .06 + .36, .93, .08), (m * .04 + .50, .86, .0), (m * .05 + .52, .85, .04), n=4) for m in MM]),
             tent=(.98, bundle(TA, ((.40, .90, 0), (0, 0, -1), .14, 0), ((.54, .84, .0), (0, 0, -1), .05, 0), ((.56, .83, .0), (0, 0, -1), .04, 0), ((.40, .92, .02), (0, 0, -1), .06, 0), ((.12, .98, .06), (0, 0, -1), .16, 0))), fil=(.95, [way((.45 + s * .06, .88, .06), (.5, .86, .04), n=2) for s in (1, -1)]))
@pose
def crush():      # deeper than anything can bear: he closes, and bears it
    F = lambda a: max(0, np.cos(np.radians(a - 15))) ** 1.5; lean = lambda a: 27 * np.sign(np.sin(np.radians(a - 15.01))) * F(a)      # in front they step aside and bow lower: there he is
    return P(e=-1., long=1.08, wing=.50, hip=(0, .06, .02), hips=(8, 0, 6), spine=(34, 0, 6), look=(18, -37), clavR=(30, 4), clavL=(30, 4), crown=(-52, -14), handR=pol((.17, -.30, .02)), axis=(0, 88), gripR=(-.56,), poleR=pol((-.12, -.1, -.9)), awayR=(0, -.5, 0), sea=(2., 2., 2.), cape=None, inside=True,
             onL=(1,), gripL=(-.42,), awayL=(0, -.5, 0), poleL=pol((.12, -.1, -.9)),
             ribs=(.97, np.stack([way(D(a + lean(a), 46), D(a + lean(a) + 10, 100 + 14 * F(a)), D(a + lean(a) + 26, 138 + 24 * F(a)), n=3) for a in RA])),
             cloth=(.96, [way(D(180 - m * 26, -40), D(180 - m * 26, -80), D(180 - m * 26, -88), D(180 - m * 20, -100), n=4) for m in MM]),
             tent=(.98, [way(D(a + 82, -24), D(a + 174, 13), D(a + 234, 21), D(a + 296, 15), D(a + 366, 0)) for a in TA]), fil=(1., [way(D(180, 72), D(180, -80), n=2) for a in (130, -130)]))
@pose
def giant():      # he meets what lives down there, and it knows him
    return P(e=.1, long=1.35, hip=(.02, .20, .69), hips=(70, 0, 12), spine=(4, 0, -4), look=(12, -26), clavR=(-14, 0), clavL=(24, -8), crown=(-16, 8), cape=None, inside=True, sea=(.2, -.6, 0.),
             world=dict(axis=(-146, -6), tip=(-1.45, 1.50, 1.30), holdR=(-.10, (-.5, .1, .7), (-.6, .3, .3)), L=((.45, -.64, 1.255), (0, -1, -.06), (0, -.2, -1), (.8, .1, .2), .02)),
             ribs=(.92, bundle(RA, ((-.10, .92, .14), (0, 0, -1), .60, 0), ((.10, .95, .03), (0, 0, -1), .34, 0), ((.26, .96, .0), (0, 0, -1), .10, 0))),
             cloth=(.95, [way((m * .26, .84, .50), (m * .22, .95, .22), (m * .18 + .1, .97, .02), (m * .16 + .2, .97, .08), n=4) for m in MM]),
             tent=(.96, bundle(TA, ((.02, .98, -.10), (0, 0, -1), .34, 0), ((.22, .97, -.06), (0, 0, -1), .14, 0), ((.30, .95, .0), (0, 0, -1), .12, 0), ((.05, .99, .05), (0, 0, -1), .16, 0), ((-.30, .94, .10), (0, 0, -1), .30, 0))), fil=(.95, [way((s * .2, .97, .1), (s * .2 + .2, .97, 0), n=2) for s in (1, -1)]))
@pose
def find():      # one living light in the mud
    T = [way(D(180 - 34 * s, -58), D(176 - 30 * s, -34), D(160 - 20 * s, -8), D(130 - 20 * s, 6), D(96, 14)) for s in SA]; T[3], T[4] = way(D(206, -36), D(204, 6), D(200, 58), D(240, 60), D(300, 0)), way(D(196, -40), D(186, 0), D(168, 52), D(130, 62), D(60, 0))
    return P(e=-.2, long=1.2, hip=(0, .20, .36), hips=(26, 0, 0), spine=(56, 0, 0), look=(0, -36), clavR=(26, 0), clavL=(26, 0), crown=(-10, 6), cape=None, inside=True, sea=(.2, .2, 0.),
             world=dict(axis=(-86, 8), tip=(-1.45, 1.55, 1.92), R=((-.12, -.60, 1.02), (.42, -.75, .30), (.35, .1, .95), (-.7, .2, -.5), .22), L=((.12, -.60, 1.02), (-.42, -.75, .30), (-.35, .1, .95), (.7, .2, -.5), .22)),
             cloth=(.95, [way(D(180 - m * 34, 34 - 8 * abs(m)), D(180 - m * 32, 6 - 4 * abs(m)), D(180 - m * 40, -30), D(180 - m * 48, -44), n=4) for m in MM]), tent=(.96, T), fil=(.9, [way(D(180 + s * 30, -40), D(180 + s * 40, -10), n=2) for s in (1, -1)]))
@pose
def lifeline():      # the way home: torn between the line and the catch
    return P(e=-.8, long=1.3, hip=(.06, .70, .30), hips=(-34, 0, 34), spine=(-14, 0, 48), look=(8, -8), clavR=(20, 0), clavL=(-26, 10), crown=(-10, 10), cape=None, inside=True, sea=(.3, .3, 0.), arm=(1.25,),
             world=dict(axis=(-7, -9), tip=(-.02, -1.56, 1.25), holdR=(-.36, (.5, .3, .6), (-.4, .2, -.7)), L=((.10, 1.95, 1.72), (0, 1, -.15), (-.2, 0, -1), (.6, 0, -.6), 1.)),
             ribs=(.95, bundle(RA, ((.34, -.72, -.55), (.9, 0, 0), .46, 0), ((.38, -.86, -.32), (.9, 0, 0), .24, 0), ((.30, -.94, -.08), (.9, 0, 0), .30, 0))),
             cloth=(.96, [way((-.52, -.55 + .10 * m, .16 * -m), (-.30, -.95, .14 * -m), (-.14, -.98, .12 * -m), (-.05, -.98, .16 * -m), n=4) for m in MM]),
             tent=(.97, bundle(TA, ((.36, -.80, -.42), (.9, 0, 0), .20, 0), ((.34, -.92, -.18), (.9, 0, 0), .12, 0), ((.22, -.97, .0), (.9, 0, 0), .10, 0), ((.06, -.99, .10), (.9, 0, 0), .16, 0), ((-.05, -.96, .2), (.9, 0, 0), .34, 20))), fil=(.95, [way((.55, -.80, -.3 + s * .1), (.5, -.85, s * .15), n=2) for s in (1, -1)]))
