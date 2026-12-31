# The eight poses of hadal_idea_poses.py. TA / RA: where tentacles / ribs of the bell sit round him (degrees from the front, his left positive). Cloak ribs from his right to his left: m = -3 .. 3.
MM = np.arange(-3, 4); SA = np.sin(np.radians(TA)); CA = np.cos(np.radians(TA))     # SA: +1 at his left, CA: +1 in front
@pose
def harpoon():      # the bow just before the throw
    return P(e=-.85, long=1.3, hip=(.10, -.10, .86), hips=(30, -14, -18), spine=(-52, 8, -26), look=(6, 2), clavR=(-26, 26), clavL=(26, -20), crown=(-14, 12), handR=pol((-.42, .46, .46)), axis=(6, -5), gripR=(-.58,), poleR=pol((-.5, .5, -.5)), awayR=(-.5, .2, .4), arm=(1.3,),
             handL=pol((.26, -.62, -.20)), pointL=pol((.02, -1, .02)), palmL=pol((-.6, 0, -.7)), poleL=pol((.6, .1, -.5)), fistL=(.06,), stream=(2., 4.2, -1.2), drag=(3,), eddy=.3, sink=.5, pull=.9,
             cloth=(.95, [way(D(160 - m * 9, 10), D(154 - m * 5, 2), D(150 - m * 2, -6), D(146 - m * 5, 4), n=4) for m in MM]), tent=([.3, .7, .85, .85, .8], [way(D(164 - 10 * s, -52 + 8 * c), D(158 - 4 * s, -30 + 6 * c), D(158 + 6 * s, -8), D(166 + 10 * s, 6)) for s, c in zip(SA, CA)]))
@pose
def lure():      # an anglerfish: still, low, the light held out before the prey, the tentacles one coil under him
    w = [way(D(184, -74 + 8 * c), D(158 - 6 * s, -46 + 8 * c), D(112 - 10 * s, -18 + 8 * c), D(58 - 12 * s, 2 + 6 * c), D(-10 - 20 * s, 16), n=5) for s, c in zip(SA, CA)]
    return P(e=-.9, long=1.4, hip=(0, .16, 1.06), hips=(22, 4, 12), spine=(56, 4, 10), look=(-6, -2), clavR=(20, 6), clavL=(-6, 0), crown=(-18, -6), handR=pol((-.10, -.54, -.04)), axis=(-18, 24), gripR=(-.56,), poleR=pol((-.7, .2, -.5)), awayR=(-.5, -.5, -.6), arm=(1.1,),
             handL=pol((.02, -.34, -.24)), pointL=pol((-.3, -.8, .5)), palmL=pol((-.3, -.1, .9)), poleL=pol((.7, .2, -.5)), fistL=(.35,), stream=(0, .3, 0), eddy=.3,
             ribs=(.75, np.stack([way(D(180 - 60 * np.sin(np.radians(a)), -62 - 10 * np.cos(np.radians(a))), D(172, -60), D(158, -40), n=3) for a in RA])),
             cloth=(.9, [way(D(180 - m * 30, -4), D(180 - m * 26, -44), D(180 - m * 12, -60), D(180 + m * 4, -50), n=4) for m in MM]), tent=([.6, .95, 1, 1, 1], w), fil=(.9, [way(D(180 + s * 14, -30), D(150, -8), n=2) for s in (1, -1)]))
@pose
def engulf():      # the bell as a parachute over the prey
    return P(e=1.35, long=1.15, hip=(0, .06, 1.50), hips=(14, 0, -6), spine=(52, -12, -14), look=(4, -60), clavR=(-16, 26), clavL=(4, 26), crown=(-20, 18), handR=pol((-.34, .02, .50)), axis=(-114, 28), gripR=(-.36,), poleR=pol((-.6, .4, -.3)), awayR=(-.4, 0, .5),
             handL=pol((-.10, -.10, .34)), poleL=pol((.7, -.5, .3)), onL=(1,), gripL=(-.72,), awayL=(.3, -.4, .5),
             ribs=(.94, np.stack([way(D(a, 5), D(a, -11), D(a, -76), n=3) for a in RA])), cloth=(.92, [way(D(160 - m * 34, 46), D(150 - m * 30, 66), D(140 - m * 28, 70), D(130 - m * 40, 40), n=4) for m in MM]),
             tent=([.85, .95, .95, .95, .95], [way(D(a, -46), D(a + 14, -62), D(a + 40, -80), D(a + 130, -76), D(a + 160, -34)) for a in TA]))
@pose
def black_sand():      # the end of a scooping golf swing: one slash from the tips of the tentacles to the point of the lance
    dr = lambda a, el, w, az, up: nrm(D(a, el) * (1 - w) + D(az, up) * w)
    return P(e=.2, long=1.35, hip=(-.14, .10, .74), hips=(8, 30, -28), spine=(-34, 6, 92), look=(4, 0), clavR=(34, 14), clavL=(-14, 20), crown=(-8, 14), handR=pol((.46, -.44, -.04)), axis=(56, 38), gripR=(-.34,), poleR=pol((-.3, -.5, -.6)), awayR=(.4, -.3, .2), arm=(1.2,),
             onL=(1,), gripL=(-.54,), awayL=(0, -.4, -.4), poleL=pol((.6, .2, -.6)), stream=(-3, 2.4, -.4), drag=(2.5,), pull=.6,
             ribs=(.9, np.stack([way(dr(a - 20, -34, .45, 236, -40), dr(a - 50, -26, .6, 244, -24), dr(a - 80, -10, .75, 258, 2), n=3) for a in RA])),
             cloth=(.95, [way(D(196 - m * 14, 0), D(214 - m * 11, -10), D(238 - m * 9, -10), D(270 - m * 8, 6), n=4) for m in MM]), tent=([.7, .9, .95, .97, .97], [way(D(222 + 16 * s, -44 + 6 * c), D(230 + 10 * s, -26 + 8 * c), D(246 + 8 * s, -8 + 8 * c), D(276 + 8 * s, 6 + 8 * c), D(318, 18)) for s, c in zip(SA, CA)]))
@pose
def medusa():      # from above a star that turns
    return P(e=1.0, long=1.75, hip=(0, .02, .86), hips=(22, -20, 20), spine=(-4, -12, 34), look=(70, -10), clavR=(-10, 14), clavL=(-24, 0), crown=(0, 20), handR=pol((-.58, .10, .02)), axis=(-84, 10), gripR=(-.42,), poleR=pol((.0, .7, -.4)), awayR=(-.6, .3, -.5), arm=(1.2,), tall=(1.06,),
             handL=pol((-.24, -.36, -.06)), pointL=pol((-1, -.1, .1)), palmL=pol((0, .9, -.2)), poleL=pol((.7, -.5, -.1)), fistL=(.1,),
             ribs=(.95, np.stack([way(D(a - 16, -14), D(a - 56, -26), D(a - 98, -26), n=3) for a in RA])), cloth=(.95, [way(D(150 - m * 24, 12), D(108 - m * 20, 4), D(68 - m * 15, 0), D(26 - m * 10, 8), n=4) for m in MM]),
             tent=(.97, [way(D(a + 14, -50), D(a + 6, -14), D(a - 16, 0), D(a - 48, 3), D(a - 96, 8)) for a in TA]), fil=(.9, [way(D(a, -10), D(a - 40, 0), n=2) for a in (130, -130)]))
@pose
def bloom():      # he lets his lights go
    return P(e=.1, long=1.2, wing=1.3, hip=(0, .0, 1.36), hips=(-8, 0, 0), spine=(-32, 0, 0), look=(4, 26), clavR=(-30, 16), clavL=(-30, 16), crown=(6, 6), handR=pol((-.56, -.02, .06)), axis=(-100, -26), gripR=(-.30,), poleR=pol((-.1, .5, -.6)), awayR=(-.5, .1, .2),
             handL=pol((.56, .00, .22)), pointL=pol((.8, .1, .6)), palmL=pol((0, -.5, .85)), poleL=pol((.1, .5, -.6)), fistL=(.04,), ribs=(.75, np.stack([way(D(a, -44), D(a, -72), D(a, -50), n=3) for a in RA])),
             cloth=(.97, [way(D(180 - m * 27, 40 + abs(m) * 2), D(180 - m * 31, 50 - abs(m) * 5), D(180 - m * 34, 50 - abs(m) * 8), D(180 - m * 38, 28), n=4) for m in MM]),
             tent=(.85, [way(D(a, -66), D(180, -84), D(180, -78), D(180 - 10 * s, -62), D(180 - 30 * s, -34)) for a, s in zip(TA, SA)]), fil=(.8, [way(D(180, -70), D(180, -60), n=2)] * 2))
@pose
def reef():      # a fountain upside down
    return P(e=-1., long=1.3, hip=(0, .30, 1.34), hips=(146, 0, 0), spine=(20, 0, 0), look=(0, -40), clavR=(16, 14), clavL=(16, 14), crown=(-10, 0), handR=pol((.20, -.44, -.38)), axis=(0, -86), gripR=(.14,), poleR=pol((-.8, .1, .3)), awayR=(0, -.4, -.4),
             onL=(1,), gripL=(-.20,), awayL=(0, -.5, -.2), poleL=pol((.8, .1, .3)), inside=True,
             ribs=(.95, np.stack([way(D(a, 70), D(a, 82), D(a, 56), n=3) for a in RA])), cloth=(.94, [way(D(180 - m * 34, 40), D(180 - m * 34, 66), D(180 - m * 34, 70), D(180 - m * 34, 30), n=4) for m in MM]),
             tent=(.97, [way(D(a, 78), D(a, 80), D(a, 60), D(a, 20), D(a, -30)) for a in TA]), fil=(.95, [way(D(a, 80), D(a, 50), n=2) for a in (130, -130)]))
@pose
def weight():      # the judge under the sea
    k = lambda q: lambda m: q[abs(m)]; e0, e1, e2, e3 = map(k, ([-18, -6, 20, 34], [-54, -32, 12, 30], [-74, -54, 0, 14], [-70, -60, -18, -16])); z = lambda m, *q: 180 - np.sign(m) * q[abs(m)]
    return P(e=1.2, long=1.05, wing=1.58, hip=(0, .02, 1.40), hips=(2, 0, 0), spine=(-4, 0, -4), look=(2, -54), clavR=(0, 30), clavL=(4, -4), crown=(0, 24), handR=pol((-.42, -.10, .44)), axis=(0, 88), gripR=(-.26,), poleR=pol((-.8, .1, -.5)), awayR=(-.4, 0, .5), arm=(1.12,), tall=(1.12,), inside=True,
             handL=pol((.44, -.34, -.16)), pointL=pol((.6, -.8, .2)), palmL=pol((0, -.1, -1)), poleL=pol((.6, .3, -.4)), fistL=(.04,),
             ribs=(.92, np.stack([way(D(a, 0), D(a, -36), D(a, -72), n=3) for a in RA])), cloth=(.98, [way(D(z(m, 0, 24, 60, 86), e0(m)), D(z(m, 0, 26, 68, 92), e1(m)), D(z(m, 0, 26, 70, 90), e2(m)), D(z(m, 0, 26, 64, 74), e3(m)), n=4) for m in MM]),
             tent=(.95, [way(D(a, -56), D(a + 4, -72), D(a + 12, -80), D(a + 30, -66), D(a + 60, -30)) for a in TA]))
@pose
def current():      # the ninth: he shuts the bell and becomes the lance, a drill through the water
    ph = np.radians(TA); tw = lambda k, w: [nrm(A([np.sin(a + k) * w, 1., np.cos(a + k) * w - .04])) for a in ph]; T_ = [tw(.6, .55), tw(1.5, .30), tw(2.4, .28), tw(3.3, .30), tw(4.2, .50)]
    rp = np.radians(RA); rb = [[nrm(A([np.sin(a + k) * w, 1., np.cos(a + k) * w])) for k, w in ((.5, .50), (1.2, .22), (1.9, .42))] for a in rp]
    return P(e=-1., long=1.45, hip=(0, .30, .72), hips=(80, 0, 24), spine=(6, 0, 26), look=(0, 2), clavR=(20, 10), clavL=(10, 4), crown=(-34, 10), handR=pol((.20, -.58, -.06)), axis=(0, 2), gripR=(.02,), poleR=pol((-.8, .3, -.4)), awayR=(0, -.8, -.2), arm=(1.3,), tall=(1.12,), inside=True,
             onL=(1,), gripL=(-.42,), awayL=(0, -.6, -.4), poleL=pol((.8, .2, -.3)), ribs=(.96, np.stack(rb)), cloth=(.96, [way(*[nrm(A([np.sin(np.radians(m * 40 + q)) * w, 1., np.cos(np.radians(m * 40 + q)) * w])) for q, w in ((0, .35), (24, .22), (50, .26), (80, .40))], n=4) for m in MM]),
             tent=(.97, [[T_[j][i] for j in range(5)] for i in range(8)]), fil=(.95, [way(D(172, 6), D(176, 0), n=2), way(D(188, 6), D(184, 0), n=2)]))
