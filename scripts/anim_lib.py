"""anim_lib.py — deterministic builders for the Kit Champion clips on `KitChampionRig` (kit_champion_lowpoly.blend). PASS 2 (2026-11-08).

    exec(open(r"C:\\Champ Tester\\scripts\\anim_lib.py").read()); A = Anim(); A.build("idle")   # one clip per MCP call
    A.build_all()                                                                                     # background only

Clips (30 fps, in place, root static):
  idle 120 f loop | idle2 75 f fidget (starts/ends on idle f1) | walk 31 f loop = LEAPING BOUND (1 bound/s, 5.75 m) authored for NOMINAL["walk"] m/s
  (UE play-rate = speed / nominal) | fly 30 f loop (beat 0..0.7 + glide) | takeoff 36 f (ends on fly f1) | land 30 f (ends on idle f1)
  attack 21 f (hit f10 = 0.30 s, ends on idle f1) | recall 240 f (f60..240 loopable hold, 180 f) | spawn 40 f (3 m drop, ends on idle f1)
Design: every pose is a dict of WORLD-frame Euler deltas (deg) per bone + a hips world offset (m) + optional hips scale `P.S`
+ wing parameters {fold 0..1, phiW, phiF, phiH, twist}. `resolve()` turns that into bone-local quaternions/locations using each
bone's rest matrix (R_local = M^T R_world M). Legs: `leg_ik()` plants a toe at a world (y, z) with a heel-lift angle (2-bone IK in
the sagittal plane, hip point from a tiny FK of the parent chain) — that is what keeps feet from sliding; `solve_flex()` (pass 1)
is kept for the crouch/landing solves. Squash & stretch = hips drop/rise, neck extension, leg splay + a modest hips SCALE (inherits
down the chain; proven to survive the FBX round trip 2026-11-08). Keys on every frame, LINEAR, slotted action (slot OBKitChampionRig).

PASS 5 (2026-12-08) — chained basic attacks, CLAWS ONLY. Every ground attack starts AND ends on `Anim.ready()` (the combat-ready stance), every
air attack on `Anim.fly_ready()`, so any attack chains into any other with no pop and the champion never drops back to idle between hits:
  attack1 45 f right foreclaw chop (high-outside -> low-inside) | attack2 45 f left foreclaw rising cross | attack3 45 f rear-up two-claw pounce
  (all three: HIT f10 = 0.300 s, 44 intervals = 1.467 s = the attack timer) | attack_air1 / attack_air2 29 f right / left fore-talon rake
  (HIT f7 = 0.200 s, 28 intervals = 0.933 s, one fly-loop wing beat per clip, down-stroke drives the strike).
Built from per-clip CHANNEL TABLES (offsets from the stance, keys eased by `pch`), exact 3D leg IK (`leg_ik3` / `paw_plant`: planted paws stay
put and level under any hips/spine/chest rotation), a world-locked head (`aim_head`) and damped-spring followers for tail/antennae/wings.
"""
import bpy, math
import numpy as np
from mathutils import Matrix, Euler, Quaternion, Vector

RIG = "KitChampionRig"
CLIPS = {"idle": 120, "idle2": 75, "walk": 41, "fly": 49, "fly_move": 37, "takeoff": 41, "land": 30, "halt": 23, "attack": 21, "recall": 240, "spawn": 40,
         # ability clips (pass 4): UE sequence length = (N-1)/30 s; loops close on frame 1
         "tailflip": 15, "climb": 11, "dive": 10, "slam": 16, "brace": 10, "dash": 13, "dash_end": 17, "cast": 13, "cast_air": 13, "hit": 10,
         # Q Mantle and E Feather Fan (pass 8): pounce ends on mantle f1 (the hit), *_air versions start / end on fly f1
         "pounce": 8, "pounce_air": 8, "mantle": 25, "mantle_air": 22, "fan": 21, "fan_air": 21,
         # W Updraft (pass 12): the push lands on f7 = 0.20 s; from idle f1 or fly f1, both end on fly f1
         "updraft": 40, "updraft_air": 32,
         # Kit's defeat (pass 13): the body meets the ground on f25 = 0.80 s (defeat) or f19 = 0.60 s (defeat_air); both end lying still in the same pose
         "defeat": 66, "defeat_air": 60,
         # chained basic attacks (pass 5): start/end on ready() / fly_ready(); HIT frame = HIT[name]
         "attack1": 45, "attack2": 45, "attack3": 45, "attack_air1": 29, "attack_air2": 29, "stance": 61}
HIT = {"attack": 10, "attack1": 10, "attack2": 10, "attack3": 10, "attack_air1": 7, "attack_air2": 7}
LOOPS = {"idle", "walk", "fly", "fly_move", "dive", "dash"}      # stance loops too, but is written frame by frame like the attacks it belongs to
NOMINAL = {"walk": 5.75}         # m/s at Blender scale 1.0 (= 345 cm/s in game at mesh scale 0.6 -> UE play-rate 1.0); stride = NOMINAL * (N-1)/30 = 5.75 m
WINGS = ["wing_L", "wing_R"]
PLATES = ["wingF_L", "wingH_L", "wingF_R", "wingH_R"]
LEGS = {"FL": ("leg_FL", "leg_FL_knee", "leg_FL_paw"), "FR": ("leg_FR", "leg_FR_knee", "leg_FR_paw"),
        "HL": ("leg_HL", "leg_HL_knee", "leg_HL_paw"), "HR": ("leg_HR", "leg_HR_knee", "leg_HR_paw")}
CHAIN = {"F": ("hips", "spine", "chest"), "H": ("hips",)}
TAIL = ["tail_0", "tail_1", "tail_2", "tail_3", "tail_4"]
TAU = 2 * math.pi
PLANT_Z = 0.0205                               # planted toe-bone height (rest 0.02 + margin: the "paw z >= 0.02" check can never round under)
PAW_PIVOT = Vector((0.0, -0.03, -0.046))       # front-bottom of the paw MESH relative to the toe-bone tail: a lifted heel pivots there, not on the bone
READY_FEET = {"FL": (-0.60, -0.82, -6.0), "FR": (0.60, -0.82, 6.0), "HL": (-0.52, 0.68, 0.0), "HR": (0.52, 0.68, 0.0)}   # stance toe x, y, toe-out yaw


def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def seg(f, f0, f1):
    """eased 0->1 as frame f goes f0->f1"""
    return ease((f - f0) / float(f1 - f0))


def bump(f, f0, f1, f2):
    """eased 0->1->0 over f0..f1..f2"""
    return seg(f, f0, f1) if f <= f1 else 1 - seg(f, f1, f2)


def keyinterp(t, keys):
    """smoothstep between (t, value) keys"""
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1: return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0))
    return keys[-1][1]


def crom(t, keys, cyclic=False):
    """Catmull-Rom (finite-difference tangents) through sorted (t, v) keys; cyclic: period 1, keys in [0, 1)"""
    ks = list(keys)
    if cyclic:
        t %= 1.0; ext = [(k[0] - 1.0, k[1]) for k in ks[-2:]] + ks + [(k[0] + 1.0, k[1]) for k in ks[:2]]
    else:
        ext = [ks[0]] + ks + [ks[-1]]
    for i in range(1, len(ext) - 2):
        (t1, v1), (t2, v2) = ext[i], ext[i + 1]
        if t1 <= t <= t2:
            (t0, v0), (t3, v3) = ext[i - 1], ext[i + 2]; u = (t - t1) / (t2 - t1) if t2 > t1 else 0.0
            m1 = (v2 - v0) / (t2 - t0) * (t2 - t1) if t2 > t0 else 0.0; m2 = (v3 - v1) / (t3 - t1) * (t2 - t1) if t3 > t1 else 0.0
            return (2 * u ** 3 - 3 * u ** 2 + 1) * v1 + (u ** 3 - 2 * u ** 2 + u) * m1 + (-2 * u ** 3 + 3 * u ** 2) * v2 + (u ** 3 - u ** 2) * m2
    return ks[-1][1] if t > ks[-1][0] else ks[0][1]


def pch(t, keys):
    """monotone cubic Hermite through sorted (t, v) keys (Fritsch-Carlson = 'auto-clamped' handles): eases into every extremum, exactly flat
    between equal keys, zero slope at both ends, never overshoots a key — overshoot / settle is AUTHORED as keys, not a spline accident"""
    if t <= keys[0][0]: return float(keys[0][1])
    if t >= keys[-1][0]: return float(keys[-1][1])
    n = len(keys); i = 0
    while t > keys[i + 1][0]: i += 1

    def tang(j):
        if j == 0 or j == n - 1: return 0.0
        h0 = keys[j][0] - keys[j - 1][0]; h1 = keys[j + 1][0] - keys[j][0]
        d0 = (keys[j][1] - keys[j - 1][1]) / h0; d1 = (keys[j + 1][1] - keys[j][1]) / h1
        if d0 * d1 <= 0.0: return 0.0
        return 3.0 * (h0 + h1) / ((2 * h1 + h0) / d0 + (h1 + 2 * h0) / d1)
    (t0, v0), (t1, v1) = keys[i], keys[i + 1]; h = t1 - t0; u = (t - t0) / h; m0, m1 = tang(i) * h, tang(i + 1) * h
    return (2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (-2 * u ** 3 + 3 * u ** 2) * v1 + (u ** 3 - u ** 2) * m1


def K(tab, ch, f, N):
    """channel value at frame f from a clip table {channel: [(frame, value), ...]}: an OFFSET from the stance pose, with an implied 0 at frame 1
    and frame N (so a clip starts and ends exactly on the stance); a tuple of channels sums them"""
    if isinstance(ch, tuple): return sum(K(tab, c, f, N) for c in ch)
    k = tab.get(ch)
    if not k: return 0.0
    k = list(k); return pch(f, ([] if k[0][0] <= 1 else [(1, 0.0)]) + k + ([] if k[-1][0] >= N else [(N, 0.0)]))      # a table may state its own first / last value (pass 9)


def chained(tab, start, end, N, cut, arrive):
    """pass 9: an attack table that does not go through neutral. It begins on the offsets `start` (the coil the last swing left behind), keeps its own keys up to
    frame `cut` (wind-up, hit, overshoot), then swings on into the offsets `end` = the coil for the NEXT claw, reached at `arrive` and held, breathing, to N"""
    out = {}
    for ch in sorted(set(tab) | set(start) | set(end)):
        a, b, src = start.get(ch, 0.0), end.get(ch, 0.0), list(tab.get(ch, []))
        if not b: ks = [(1, a)] + (src or [(6, 0.0)])
        else: ks = [(1, a)] + ([x for x in src if x[0] <= cut] or ([(6, 0.0)] if a else []) + [(cut, 0.0)]) + [(arrive, 1.12 * b), (arrive + (N - arrive) * 0.55, 0.92 * b), (N, b)]
        out[ch] = ks if ks[-1][0] >= N else ks + [(N, b)]
    return out


def spring(u, T, zeta, sub=8):
    """under-damped follower of a per-frame driver list u (period T frames, damping zeta): starts at rest on u[0]; x - u is the overlap/drag"""
    w = TAU / T; x = float(u[0]); v = 0.0; out = [x]; dt = 1.0 / sub
    for i in range(1, len(u)):
        for s_ in range(sub):
            ui = u[i - 1] + (u[i] - u[i - 1]) * (s_ + 1) / sub
            v += (w * w * (ui - x) - 2 * zeta * w * v) * dt; x += v * dt
        out.append(x)
    return out


def mir(e):
    """world euler for the mirrored bone: pitch same, roll/yaw negated"""
    return (e[0], -e[1], -e[2])


class Pose(dict):
    """bone -> (ex, ey, ez) world-frame degrees; plus .hips (world offset m), .S (hips scale) and .W (wing params)"""
    def __init__(self):
        super().__init__(); self.hips = (0.0, 0.0, 0.0); self.S = (1.0, 1.0, 1.0); self.LS = {l: 1.0 for l in LEGS}; self.WS = 1.0; self.sq = False     # sq: planted paws allow for the body's squash (pass 10); LS: limb stretch on a strike (pass 6); WS: wing stretch (pass 8)
        self.W = {"fold": 0.0, "phiW": 0.0, "phiF": 0.0, "phiH": 0.0, "twist": 0.0}

    def add(self, bone, ex=0.0, ey=0.0, ez=0.0):
        a = self.get(bone, (0.0, 0.0, 0.0)); self[bone] = (a[0] + ex, a[1] + ey, a[2] + ez)

    def addm(self, boneL, boneR, e):           # mirrored pair
        self.add(boneL, *e); self.add(boneR, *mir(e))

    def copy(self):
        return blend(self, self, 0.0)


def blend(pa, pb, w):
    p = Pose()
    for b in set(pa) | set(pb):
        a = pa.get(b, (0, 0, 0)); c = pb.get(b, (0, 0, 0)); p[b] = tuple(a[i] + (c[i] - a[i]) * w for i in range(3))
    p.hips = tuple(pa.hips[i] + (pb.hips[i] - pa.hips[i]) * w for i in range(3))
    p.sq = pa.sq; p.S = tuple(pa.S[i] + (pb.S[i] - pa.S[i]) * w for i in range(3)); p.LS = {l: pa.LS[l] + (pb.LS[l] - pa.LS[l]) * w for l in LEGS}; p.WS = pa.WS + (pb.WS - pa.WS) * w
    p.W = {k: pa.W[k] + (pb.W[k] - pa.W[k]) * w for k in pa.W}
    return p


class Anim:
    def __init__(self):
        self.rig = bpy.data.objects[RIG]
        self.bones = [b.name for b in self.rig.data.bones]
        self.M = {b.name: b.matrix_local.to_3x3() for b in self.rig.data.bones}
        self.rest_hips_z = self.rig.data.bones["hips"].head_local.z
        self.folded = self._read_pose("pose_wings_folded")
        self.flap_sign = {}
        for w in WINGS:                       # +phi must RAISE the tip, per side
            b = self.rig.data.bones[w]; d = b.tail_local - b.head_local
            q = self.lq(w, 0, 10, 0); d2 = self.M[w] @ (q.to_matrix() @ (self.M[w].transposed() @ d))
            self.flap_sign[w[-1]] = 1.0 if d2.z > d.z else -1.0
        self.G = self._leg_geom()
        self._sh0 = {}                        # shoulder joints in the ready stance (pass 6)
        self._lagc = {}                       # per-clip spring-follower cache (pass 5)
        self.ikstat = {"swing_max_deg": 0.0, "short": 0}     # leg_ik3 diagnostics: largest shoulder/hip swing, calls that fell short of the target

    # ---------- maths ----------
    def _read_pose(self, name):
        a = bpy.data.actions[name]; out = {}
        for l in a.layers:
            for s in l.strips:
                for cb in s.channelbags:
                    for fc in cb.fcurves:
                        bn = fc.data_path.split('"')[1]; prop = fc.data_path.split(".")[-1]
                        out.setdefault(bn, {"location": [0.0] * 3, "rotation_quaternion": [1.0, 0, 0, 0]})
                        out[bn][prop][fc.array_index] = float(fc.keyframe_points[0].co.y)
        return {b: (Vector(v["location"]), Quaternion(v["rotation_quaternion"])) for b, v in out.items()}

    def lq(self, bone, ex, ey, ez):
        M = self.M[bone]; R = Euler((math.radians(ex), math.radians(ey), math.radians(ez)), "XYZ").to_matrix()
        return (M.transposed() @ R @ M).to_quaternion()

    def ll(self, bone, v):
        return self.M[bone].transposed() @ Vector(v)

    @staticmethod
    def _rot(e):
        return Euler((math.radians(e[0]), math.radians(e[1]), math.radians(e[2])), "XYZ").to_matrix()

    def hinge_quat(self, bone, phi, P):
        """rotation of `bone` by phi about WORLD Y through its head, expressed in the frame the posed chest hands down"""
        Rc = Matrix.Identity(3)
        for anc in ("hips", "spine", "chest"):
            Rc = Rc @ self._rot(P.get(anc, (0.0, 0.0, 0.0)))
        Rw = Rc.transposed() @ Matrix.Rotation(math.radians(phi), 3, "Y") @ Rc
        M = self.M[bone]
        return (M.transposed() @ Rw @ M).to_quaternion()

    def resolve(self, P):
        """Pose -> {bone: (loc Vector local, quat)} for every bone"""
        out = {}
        for b in self.bones:
            e = P.get(b, (0.0, 0.0, 0.0)); out[b] = (Vector((0, 0, 0)), self.lq(b, *e))
        out["hips"] = (self.ll("hips", P.hips), out["hips"][1])
        W = P.W; k = min(1.0, max(0.0, W["fold"]))
        for w in WINGS:
            s = self.flap_sign[w[-1]]; e = P.get(w, (0.0, 0.0, 0.0))
            out[w] = (Vector((0, 0, 0)), self.hinge_quat(w, s * W["phiW"], P) @ self.lq(w, *e))
        for p in PLATES:
            s = self.flap_sign[p[-1]]; fl, fq = self.folded[p]
            base_q = Quaternion((1, 0, 0, 0)).slerp(fq, k); base_l = fl * k
            phi = W["phiF"] if p.startswith("wingF") else W["phiH"]
            q = self.hinge_quat(p, s * phi, P) @ base_q @ Quaternion((0, 1, 0), math.radians(s * W["twist"]))
            out[p] = (base_l, q)
        return out

    # ---------- legs ----------
    @staticmethod
    def flex_sign(leg):
        """direction the middle joint bends to shorten the leg: fore = elbow (shank swings forward), hind = hock (back)"""
        return -1.0 if leg[0] == "F" else 1.0

    def foot_z(self, leg, up, kn, pw):
        B = self.rig.data.bones; bu, bk, bp = LEGS[leg]
        hu, hk, hp, tp = B[bu].head_local, B[bk].head_local, B[bp].head_local, B[bp].tail_local
        Ru = Matrix.Rotation(math.radians(up), 3, "X"); Rk = Ru @ Matrix.Rotation(math.radians(kn), 3, "X")
        Rp = Rk @ Matrix.Rotation(math.radians(pw), 3, "X")
        heel = hu + Ru @ (hk - hu) + Rk @ (hp - hk); toe = heel + Rp @ (tp - hp)
        return min(heel.z, toe.z)

    def solve_flex(self, leg, up, target_z, th_lo=0.0, th_hi=80.0):
        """knee flex theta (>=th_lo) so the flat foot touches target_z; None if the leg cannot reach that low"""
        s = self.flex_sign(leg)
        f = lambda th: self.foot_z(leg, up, s * th, -(up + s * th)) - target_z
        if f(th_lo) > 0: return None
        if f(th_hi) < 0: return th_hi
        lo, hi = th_lo, th_hi
        for _ in range(26):
            m = 0.5 * (lo + hi)
            if f(m) < 0: lo = m
            else: hi = m
        return 0.5 * (lo + hi)

    def set_leg(self, P, leg, up, theta, pw_extra=0.0, flat=1.0):
        bu, bk, bp = LEGS[leg]; kn = self.flex_sign(leg) * theta
        P[bu] = (up, 0.0, 0.0); P[bk] = (kn, 0.0, 0.0); P[bp] = (-(up + kn) * flat + pw_extra, 0.0, 0.0)

    FLY_LEGS = {"F": (72.0, 45.0, 63.0), "H": (70.0, 30.0, 75.0)}   # trailing legs in flight (upper, knee, paw world-X deltas)

    def _leg_geom(self):
        B = self.rig.data.bones; g = {}
        for leg, (bu, bk, bp) in LEGS.items():
            H, K, A, T = B[bu].head_local, B[bk].head_local, B[bp].head_local, B[bp].tail_local
            d = dict(H=H.copy(), L1=math.hypot(K.y - H.y, K.z - H.z), L2=math.hypot(A.y - K.y, A.z - K.z), paw=(T - A).copy(), toe=T.copy(),   # yz-plane lengths: rotations are about X
                     phi1=math.atan2(K.z - H.z, K.y - H.y), phi2=math.atan2(A.z - K.z, A.y - K.y), phi3=math.atan2(T.z - A.z, T.y - A.y))
            D = math.hypot(A.y - H.y, A.z - H.z); phiHA = math.atan2(A.z - H.z, A.y - H.y)
            a = math.acos(max(-1.0, min(1.0, (d["L1"] ** 2 + D ** 2 - d["L2"] ** 2) / (2 * d["L1"] * D))))
            best = None
            for s in (1.0, -1.0):
                phi1 = phiHA + s * a; K2 = Vector((H.x, H.y + d["L1"] * math.cos(phi1), H.z + d["L1"] * math.sin(phi1)))
                err = (K2 - K).length
                if best is None or err < best[0]: best = (err, s)
            d["s"] = best[1]; d["ax0"] = A.x - H.x; g[leg] = d
        return g

    def fk_point(self, P, chain, point):
        """world position of a rest-space point carried by the last bone of `chain` under pose P (X/Y/Z world deltas + hips offset)"""
        R = Matrix.Identity(3); t = Vector(P.hips)
        for b in chain:
            h = self.rig.data.bones[b].head_local; Rb = self._rot(P.get(b, (0.0, 0.0, 0.0)))
            t = R @ (h - Rb @ h) + t; R = R @ Rb
        return R @ Vector(point) + t

    def leg_ik(self, P, leg, toe_y, toe_z, beta=0.0):
        """plant the toe at world (toe_y, toe_z) with heel lift `beta` deg (0 = flat foot); returns True if reachable"""
        g = self.G[leg]; chain = CHAIN[leg[0]]
        Hp = self.fk_point(P, chain, g["H"]); pc = sum(P.get(b, (0.0, 0.0, 0.0))[0] for b in chain)
        b = math.radians(beta); py, pz = g["paw"].y, g["paw"].z
        Ay = toe_y - (py * math.cos(b) - pz * math.sin(b)); Az = toe_z - (py * math.sin(b) + pz * math.cos(b))
        dy, dz = Ay - Hp.y, Az - Hp.z; D = math.hypot(dy, dz); Lmax = g["L1"] + g["L2"] - 1e-4
        reach = D <= Lmax; D = max(min(D, Lmax), abs(g["L1"] - g["L2"]) + 1e-4)
        a = math.acos(max(-1.0, min(1.0, (g["L1"] ** 2 + D ** 2 - g["L2"] ** 2) / (2 * g["L1"] * D))))
        phiHA = math.atan2(dz, dy); phi1 = phiHA + g["s"] * a
        Ky, Kz = Hp.y + g["L1"] * math.cos(phi1), Hp.z + g["L1"] * math.sin(phi1)
        Ay2, Az2 = Hp.y + D * math.cos(phiHA), Hp.z + D * math.sin(phiHA)
        phi2 = math.atan2(Az2 - Kz, Ay2 - Ky)
        up = math.degrees(phi1 - g["phi1"]) - pc; kn = math.degrees(phi2 - g["phi2"]) - pc - up
        pw = beta - pc - up - kn
        bu, bk, bp = LEGS[leg]; P[bu] = (up, 0.0, 0.0); P[bk] = (kn, 0.0, 0.0); P[bp] = (pw, 0.0, 0.0)
        return reach

    def leg_ground(self, P, leg, toe_y, beta_min=0.0, beta_max=70.0, toe_z=None):
        """plant the toe on the ground; lifts the heel (up to beta_max) when the flat foot cannot reach. Returns the heel lift used."""
        toe_z = self.G[leg]["toe"].z if toe_z is None else toe_z
        if self.leg_ik(P, leg, toe_y, toe_z, beta_min): return beta_min
        lo, hi = beta_min, beta_max
        if not self.leg_ik(P, leg, toe_y, toe_z, hi): return hi
        for _ in range(16):
            m = 0.5 * (lo + hi)
            if self.leg_ik(P, leg, toe_y, toe_z, m): hi = m
            else: lo = m
        self.leg_ik(P, leg, toe_y, toe_z, hi); return hi

    def plant_rest(self, P, legs=LEGS):
        """keep the listed paws where they stand at rest (world), whatever the hips/spine do"""
        for leg in legs: self.leg_ground(P, leg, self.G[leg]["toe"].y)

    def fly_legs(self, P, w=1.0, tuck=0.0):
        for leg in LEGS:
            u, k, pw = self.FLY_LEGS[leg[0]]; bu, bk, bp = LEGS[leg]
            P[bu] = (u * w, 0, 0); P[bk] = ((k + tuck) * w, 0, 0); P[bp] = (pw * w, 0, 0)

    # ---------- clip poses (t in 0..1 for loops, f = frame for one-shots) ----------
    def _idle1(self, t):
        P = Pose(); P.W["fold"] = 1.0
        b = math.sin(TAU * 2 * t)                               # breathing, 2 breaths per loop
        P.add("spine", 0.6 * b); P.add("chest", -1.2 * b); P.add("neck_1", 0.4 * b)
        P.add("hips", 0, 2.0 * math.sin(TAU * t), 0.8 * math.sin(TAU * t))             # weight shift roll/yaw
        P.hips = (0.02 * math.sin(TAU * t), 0.0, 0.006 * b)
        yaw = keyinterp(t, [(0, 0), (0.15, 12), (0.42, 12), (0.6, -12), (0.88, -12), (1, 0)])
        pd = 2.0 * (1 - math.cos(TAU * t))                      # 0..4 deg nose-down, never up
        for bn, w in (("neck_1", 0.3), ("neck_2", 0.3), ("head", 0.4)): P.add(bn, w * pd, 0, w * yaw)
        P.add("head", 0, 3.0 * math.sin(TAU * t + 0.6), 0)      # slight head roll with the scan
        for i, tb in enumerate(TAIL):
            P.add(tb, 1.0 * math.sin(TAU * t + 0.4 * i), 0, (3 + 0.5 * i) * math.sin(TAU * t - 0.5 * i))
        P.add("crest_L", 2.0 * math.sin(TAU * t)); P.add("crest_R", 2.0 * math.sin(TAU * t + math.pi / 2))
        r = bump(t, 0.50, 0.55, 0.66)                           # one wing settle per loop
        P.W["phiW"] = 0.5 * b + 7.0 * r; P.W["twist"] = 9.0 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.50) / 0.16))) * (t >= 0.5)
        P.W["phiF"] = 4.0 * r; P.W["phiH"] = 2.0 * r
        return P

    def _idle2_old(self, f):
        """fidget: head shake -> wing stretch (half unfurl, back arch) -> preen toward the L shoulder; starts/ends on idle f1"""
        P = self.idle(0.0)
        s = math.sin(TAU * 2.5 * (f - 1) / 13.0) * (1 - seg(f, 8, 14)) * (f <= 14)
        P.add("head", 3.0 * bump(f, 1, 6, 14), 0, 14 * s); P.add("neck_2", 0, 0, 5 * s)
        w = bump(f, 14, 30, 48)
        P.W["fold"] = 1 - 0.5 * w; P.W["phiW"] = 14 * w; P.W["phiF"] = 18 * w; P.W["phiH"] = 10 * w; P.W["twist"] = 6 * w
        P.hips = (0, 0.02 * w, 0.05 * w)
        P.add("spine", -3 * w); P.add("chest", -2 * w); P.add("neck_1", -3 * w); P.add("neck_2", -3 * w); P.add("head", 4 * w)
        v = bump(f, 48, 60, 75)
        P.add("head", 25 * v, 0, -35 * v); P.add("neck_2", 8 * v, 0, -15 * v); P.add("neck_1", 8 * v, 0, -6 * v); P.add("crest_L", 10 * v)
        P.add("chest", 1.5 * v, 0, -4 * v)
        self.plant_rest(P)
        return P

    # ---- leaping bound (pass 3): 31 f action = 30 f period = 1.0 s, stride 5.75 m, one bound per cycle ----
    WALK_ORIGIN = 0.73       # frame 1 = fore toe-off (hips near rest, wings folded) - the closest frame to idle f1 for UE's hard clip switch
    W_Z = [(0.0, -0.18), (0.05, -0.20), (0.11, 0.00), (0.36, 0.40), (0.60, 0.02), (0.68, -0.12), (0.74, -0.02), (0.90, -0.10)]   # hips z (m)
    W_PITCH = [(0.0, -4), (0.08, -10), (0.30, -2), (0.50, 6), (0.66, 8), (0.80, 2)]        # whole-body pitch (+ nose down)
    W_CURL = [(0.0, 8), (0.10, -2), (0.36, -9), (0.62, 0), (0.70, 5), (0.85, 9)]           # spine curl (+ rounded back)
    W_WIN = [(0.0, 0), (0.14, 0), (0.36, 1), (0.58, 0), (0.80, 0)]                          # extended suspension (apex) window
    W_SQ = [(0.0, 0), (0.10, 0), (0.76, 0), (0.88, 1), (0.98, 0)]                           # gathered suspension window
    W_GAIT = {"HL": (0.00, 0.105), "HR": (0.02, 0.105), "FL": (0.62, 0.113), "FR": (0.64, 0.113)}   # (stance start, duty) in cycle phase
    W_REACH = {"H": (0.27, 0.33), "F": (0.15, 0.50)}                                        # toe ahead / behind its rest spot in stance
    W_SWING = {"H": ([(0, 0.33), (0.3, 0.57), (0.72, 0.07), (1.0, -0.27)], [(0, 0.02), (0.3, 0.45), (0.72, 0.42), (1.0, 0.02)], [(0, 55), (0.3, 60), (0.72, 20), (1.0, 0)]),
               "F": ([(0, 0.50), (0.3, 0.05), (0.7, -0.15), (1.0, -0.15)], [(0, 0.02), (0.3, 0.40), (0.7, 0.45), (1.0, 0.02)], [(0, 55), (0.3, 30), (0.7, 10), (1.0, 0)])}

    def _walk3(self, t):
        """leaping bound: hind push (tp 0-0.105) -> extended suspension, wings half-spread at the apex -> fore catch + squash (0.62-0.733)
        -> gathered suspension (curl) -> hind touchdown. Head counter-rotates with a 3.5 f lag (level/down only), tail/crest lag by velocity."""
        P = Pose(); P.W["fold"] = 1.0
        tp = (t + self.WALK_ORIGIN) % 1.0
        zf = lambda x: crom(x, self.W_Z, True); z = zf(tp)
        vz = lambda x: (zf(x + 0.01) - zf(x - 0.01)) / 0.02          # m per cycle = m/s (1 s period)
        pitch = crom(tp, self.W_PITCH, True); curl = crom(tp, self.W_CURL, True)
        P.hips = (0.0, 0.0, z)
        P.add("hips", pitch, 1.5 * math.sin(TAU * tp), -1.0 * math.sin(TAU * tp)); P.add("spine", 0.5 * curl); P.add("chest", 0.5 * curl)
        lag = tp - 3.5 / 30.0; cum_now = pitch + curl; cum_lag = crom(lag, self.W_PITCH, True) + crom(lag, self.W_CURL, True)
        lead = 4.0 * max(0.0, -vz(tp))                                # nose dips when the arc turns down; never up at the camera
        want = max(-1.0, cum_now - cum_lag) + lead + 2.0; d = want - cum_now
        P.add("neck_1", 0.3 * d); P.add("neck_2", 0.3 * d); P.add("head", 0.4 * d)
        for i, tn in enumerate(TAIL):
            v = max(-3.0, min(3.0, vz(tp - (6 + 0.6 * i) / 30.0)))
            P.add(tn, 3 - 8.0 * v, 0, 2.0 * math.sin(TAU * tp - 0.5 * i))
        c = -5.0 * max(-2.5, min(2.5, vz(tp - 0.1))); P.add("crest_L", c); P.add("crest_R", c)
        win = max(0.0, crom(tp, self.W_WIN, True)); sq = max(0.0, crom(tp, self.W_SQ, True))
        P.W["fold"] = 1 - 0.5 * win; P.W["phiW"] = 12 * win; P.W["phiH"] = 20 * win; P.W["twist"] = 6 * win
        P.W["phiF"] = (30 - 8 * math.sin(math.pi * min(1.0, max(0.0, (tp - 0.22) / 0.30)))) * win   # glide beat
        P.S = (1 - 0.03 * win + 0.03 * sq, 1 + 0.08 * win - 0.06 * sq, 1 + 0.02 * win + 0.03 * sq)      # both windows are airborne
        for leg, (t0, duty) in self.W_GAIT.items():
            g = self.G[leg]; ty0, tz0 = g["toe"].y, g["toe"].z; rf, rb = self.W_REACH[leg[0]]; yf, yb = ty0 - rf, ty0 + rb
            p = (tp - t0) % 1.0
            if p < duty:                                              # stance: toe moves +Y at exactly the ground speed, heel lifts for toe-off
                u = p / duty; beta = 0.0 if u < 0.55 else 55.0 * ease((u - 0.55) / 0.45)
                self.leg_ground(P, leg, yf + (yb - yf) * u, beta_min=beta)
            else:                                                     # swing: tuck / trail, then reach for the next plant
                u = (p - duty) / (1 - duty); ky, kz, kb = self.W_SWING[leg[0]]
                self.leg_ik(P, leg, ty0 + crom(u, ky), tz0 + crom(u, kz) - 0.02, crom(u, kb))
        return P

    @staticmethod
    def flap(t):
        t %= 1.0
        return 35 - 61 * ease(t / 0.4) if t < 0.4 else -26 + 61 * ease((t - 0.4) / 0.6)     # down-stroke capped at -26: tips stay above the paw line

    def flapset(self, W, tau):
        W["phiF"] = self.flap(tau); W["phiH"] = 5 + 0.7 * (self.flap(tau - 2 / 24) - 5)
        d = (self.flap(tau + 0.01) - self.flap(tau - 0.01)) / 0.02
        W["twist"] = -6.0 * d / 229.0

    def _fly5(self, t):
        """one beat (t 0..0.7) then a short glide; body squashes on the down-stroke, stretches on the up-stroke"""
        P = Pose(); P.W["fold"] = 0.0
        if t < 0.7:
            self.flapset(P.W, t / 0.7)
        else:                                                   # glide: sag from the beat's start/end values so the loop closes
            g = (t - 0.7) / 0.3; self.flapset(P.W, 0.0); sg = math.sin(math.pi * g)
            P.W["phiF"] -= 7 * sg; P.W["phiH"] -= 5 * sg; P.W["twist"] -= 3 * sg
        down = math.sin(math.pi * min(1.0, t / 0.28)) if t < 0.28 else 0.0           # down-stroke pulse
        up = math.sin(math.pi * (t - 0.28) / 0.42) if 0.28 <= t < 0.7 else 0.0       # up-stroke / recovery
        bob = math.sin(TAU * (t - 0.15))
        P.hips = (0, 0, 0.30 + 0.05 * bob + 0.03 * down); P.S = (1 + 0.04 * down, 1 - 0.03 * down + 0.03 * up, 1 - 0.03 * down + 0.02 * up)
        P.add("spine", -4 + 2 * bob); P.add("chest", -4 + 2.5 * bob - 2 * down)
        P.add("neck_1", -2 * up + 1.5 * down); P.add("neck_2", 2 - 1.5 * up); P.add("head", 3 + 1.5 * down)
        self.fly_legs(P, 1.0, tuck=4 * down)
        for i, tn in enumerate(TAIL): P.add(tn, 3 + 5 * math.sin(TAU * t - 0.8 * i), 0, 1.5 * math.sin(TAU * t - 0.6 * i))
        P.add("crest_L", -10 - 4 * down); P.add("crest_R", -10 - 4 * down)
        return P

    LAUNCH = 7                # takeoff: last frame of the crouch = 0.20 s; the game starts its own hover rise and the dust burst there

    def _takeoff6(self, f):
        """pass 6: f1-7 slams into a deep crouch while the wings snap open and up overhead; f7-12 explodes upward on ONE huge down-stroke, body reared,
        stretched; f12-20 hangs above hover height with wings and claws thrown wide; second beat f20-27, settles onto fly f1 by f36"""
        Pi, Pf = self.idle(0.0), self._fly5(0.0); N = CLIPS["takeoff"]
        if f >= N: return Pf
        if f <= 1: return Pi
        zf = Pf.hips[2]; P = blend(Pi, Pf, seg(f, 7, 14)); T = lambda *keys: pch(f, [(1, 0.0)] + list(keys))
        P.hips = (0.0, T((6, 0.12), (7, 0.12), (12, -0.10), (20, 0.0)), T((6, -0.15), (7, -0.15), (9, 0.09), (12, 0.80), (17, 1.12), (20, 1.08), (27, 0.52), (N, zf)))
        st = T((7, 0.0), (10, 1.0), (15, 0.15), (20, 0.0)); P.S = (1 - 0.06 * st, 1 - 0.05 * st, 1 + 0.14 * st)     # paws are leaving the ground by then
        P.add("hips", T((6, 5), (7, 4), (12, -34), (18, -30), (27, 3), (32, 0)))
        P.add("spine", T((6, 5), (12, -5), (18, -4), (27, 0))); P.add("chest", T((6, 5), (12, -9), (18, -8), (27, 0)))
        P.add("neck", T((6, 14), (12, -4), (18, 6), (28, 0)))
        a = 1 - seg(f, 24, N); q0 = {b: P.get(b, (0.0, 0.0, 0.0)) for b in ("neck_2", "head")}                       # eyes stay on the fight, then hand over to fly
        self.aim_head(P, T((6, 10), (12, 4), (18, 12), (28, 4)))
        for b, e in q0.items(): P[b] = tuple(e[i] + (P[b][i] - e[i]) * a * seg(f, 1, 4) for i in range(3))
        air = seg(f, 9, 14); tuck = seg(f, 19, 31)
        for leg in LEGS:
            bu, bk, bp = LEGS[leg]; ty0 = self.G[leg]["toe"].y; fore = leg[0] == "F"
            self.leg_ground(P, leg, ty0, beta_min=40.0 * seg(f, 7, 10), beta_max=65.0)                               # past its reach the leg stays stretched at the ground
            m = 1.0 if leg[1] == "L" else -1.0; fly = self.FLY_LEGS[leg[0]]
            hang = ((-46.0, 26.0 * m, 0.0), (-34.0, 0.0, 0.0), (-22.0, 0.0, 0.0)) if fore else ((52.0, 6.0 * m, 0.0), (8.0, 0.0, 0.0), (58.0, 0.0, 0.0))
            for b, h, fl in zip((bu, bk, bp), hang, fly):
                tgt = tuple(h[i] + ((fl if i == 0 else 0.0) - h[i]) * tuck for i in range(3)); P[b] = tuple(P[b][i] + (tgt[i] - P[b][i]) * air for i in range(3))
            if fore: P.LS[leg] = 1.0 + 0.22 * bump(f, 9, 14, 26)
        for i, tn in enumerate(TAIL): P.add(tn, (1 + 0.25 * i) * T((6, -7), (11, 13), (18, -3), (26, 4), (33, 0)))
        end = dict(Pf.W); W = P.W; W["fold"] = 1 - seg(f, 2, 7)
        W["phiF"] = pch(f, [(1, 0), (6, 40), (7, 41), (12, -34), (13, -34), (17, 8), (22, 34), (27, -26), (N, end["phiF"])])
        W["phiH"] = pch(f, [(1, 0), (6, 26), (8, 28), (13, -24), (14, -24), (18, 4), (23, 24), (28, -15), (N, end["phiH"])])
        W["phiW"] = T((6, 8), (12, -6), (18, 2), (26, 0)); W["twist"] = pch(f, [(1, 0), (6, -6), (9, 16), (12, 4), (16, -10), (22, 12), (27, -4), (N, end["twist"])])
        sw = T((6, 4), (12, -14), (18, 6), (26, -4), (32, 0)); P.addm("wing_L", "wing_R", (0, 0, sw))                 # reach forward overhead, then haul back through the stroke
        c = -10 * seg(f, 7, 14) - 8 * bump(f, 6, 11, 18); P["crest_L"] = (c, 0, 0); P["crest_R"] = (c, 0, 0)
        return P

    def _land3(self, f):
        Pf, Pi = self._fly5(0.0), self.idle(0.0)
        if f >= 30: return Pi
        P = blend(Pf, Pi, seg(f, 16, 30))
        z0 = Pf.hips[2]
        if f <= 10: z = z0 + (0.15 - z0) * seg(f, 1, 10)
        elif f <= 17: u = seg(f, 10, 17); z = 0.15 + (-0.14 - 0.15) * (u * u)
        elif f <= 24: z = -0.14 + 0.17 * seg(f, 17, 24)
        else: z = 0.03 * (1 - seg(f, 24, 30))
        P.hips = (P.hips[0], P.hips[1], z)
        fade = 1 - seg(f, 24, 30)
        brake = seg(f, 1, 8) - seg(f, 12, 20)
        P.add("spine", -7 * brake); P.add("chest", -8 * brake)
        reach = seg(f, 2, 10); settle = seg(f, 18, 30); target = 0.02 - z
        for leg in LEGS:
            fu, fk, fp = self.FLY_LEGS[leg[0]]; s_ = self.flex_sign(leg)
            up_r = -10.0 * (1 - settle); th_r = 10.0 * (1 - settle)
            th = self.solve_flex(leg, up_r, target, th_lo=th_r) if f >= 8 else None
            if th is not None:
                self.set_leg(P, leg, up_r, th)
            else:                                   # still airborne: fly tuck -> reaching pose
                kn_r = s_ * th_r; pw_r = -(up_r + kn_r)
                bu, bk, bp = LEGS[leg]
                P[bu] = (fu + (up_r - fu) * reach, 0, 0); P[bk] = (fk + (kn_r - fk) * reach, 0, 0); P[bp] = (fp + (pw_r - fp) * reach, 0, 0)
        sp = bump(f, 10, 16, 26) * fade
        P.addm("leg_FL", "leg_FR", (0, 9 * sp, 0)); P.addm("leg_HL", "leg_HR", (0, 7 * sp, 0))
        d = bump(f, 12, 18, 26) * fade; P.add("neck_1", 2 * d); P.add("neck_2", 4 * d); P.add("head", 6 * d)
        wh = bump(f, 8, 15, 24) * fade
        for i, tn in enumerate(TAIL[1:]): P.add(tn, (6 + 2 * i) * wh)
        P.W["fold"] = seg(f, 16, 30)
        Wf = dict(Pf.W)
        if f <= 6: r = seg(f, 1, 6); phiF = Wf["phiF"] + (50 - Wf["phiF"]) * r; phiH = Wf["phiH"] + (32 - Wf["phiH"]) * r
        else: r = seg(f, 12, 20); phiF = 50 * (1 - r); phiH = 32 * (1 - r)
        P.W["phiF"], P.W["phiH"] = phiF, phiH
        P.W["twist"] = Wf["twist"] * (1 - seg(f, 1, 4)) + 12 * bump(f, 2, 8, 18)
        P.W["phiW"] = 6 * bump(f, 10, 15, 24) * fade
        return P

    def attack(self, f):
        """basic attack: anticipation f1-5 (weight back, right fore raised) -> whole-body LUNGE 0.35 m + slash, HIT f10 -> back to idle f1 by f21"""
        P = self.idle(0.0)
        wa = seg(f, 1, 5) - seg(f, 5, 10); ws = seg(f, 5, 10) * (1 - seg(f, 11, 21))
        P.hips = (0, 0.06 * wa - 0.35 * ws, -0.05 * wa - 0.06 * ws)                     # lunge toward -Y, net in place
        P.add("hips", -2 * wa + 3 * ws, 0, 5 * wa - 6 * ws); P.add("chest", -3 * wa + 2 * ws, 0, 4 * wa - 5 * ws)
        P.add("neck_1", 3 * wa - 6 * ws); P.add("neck_2", 3 * wa - 4 * ws); P.add("head", 4 * wa + 14 * ws, 0, 6 * wa)   # neck stretches, beak jabs down
        g = self.G["FL"]; ty0, tz0 = g["toe"].y, g["toe"].z                      # strike paw: lift back-up, slash forward-down through the air
        ty = ty0 + 0.08 * wa - 0.17 * ws; tz = tz0 + 0.42 * wa + 0.12 * ws; beta = -25 * wa + 35 * ws
        self.leg_ik(P, "FL", ty, tz, beta); P.add("leg_FL", 0, 12 * wa - 4 * ws, 0)
        for i, tn in enumerate(TAIL): P.add(tn, 5 * wa - 4 * ws, 0, 3 * wa)
        fl = bump(f, 7, 10, 13)                                                            # half-flare at the hit: top-down silhouette pops
        P.W["fold"] = 1 - 0.5 * fl; P.W["phiW"] = 3 * wa + 10 * fl; P.W["phiF"] = 40 * fl; P.W["phiH"] = 25 * fl; P.W["twist"] = 8 * fl
        P.add("crest_L", -4 * wa - 8 * ws); P.add("crest_R", -4 * wa - 8 * ws)
        self.plant_rest(P, ("FR", "HL", "HR"))
        return P

    def _recall_old(self, f):
        """8 s channel: wings unfurl (f10-50), rise to +0.5 m (f24-60), hover hold f60-240 (loopable 180 f, periods 60/90 f)"""
        P = self.idle(0.0)
        u1 = seg(f, 10, 50); u2 = seg(f, 24, 60); u3 = seg(f, 28, 60)
        P.W["fold"] = 1 - u1; P.W["phiW"] = 15 * u1
        P.hips = (0, 0, 0.5 * u2)
        self.fly_legs(P, u3)
        P.add("spine", -3 * u2); P.add("chest", -2 * u2); P.add("neck_1", -2 * u2); P.add("head", 3 * u2)
        P.add("crest_L", -8 * u1); P.add("crest_R", -8 * u1)
        h = max(0.0, f - 60) / 60.0; hh = max(0.0, f - 60) / 90.0; a = seg(f, 44, 60)
        P.W["phiF"] = 12 * math.sin(TAU * h) * a + 4 * u1; P.W["phiH"] = 0.7 * P.W["phiF"]; P.W["twist"] = -3 * math.cos(TAU * h) * a
        P.hips = (0, 0, P.hips[2] + 0.04 * math.sin(TAU * h - 0.5) * a + 0.02 * a)
        P.add("head", 0, 0, 10 * math.sin(TAU * hh) * a); P.add("neck_2", 0, 0, 4 * math.sin(TAU * hh) * a)
        for i, tn in enumerate(TAIL): P.add(tn, 3 * u2 + 4 * math.sin(TAU * h - 0.5 * i) * a, 0, 2 * math.sin(TAU * hh - 0.4 * i) * a)
        if u2 < 1e-6: self.plant_rest(P)
        return P

    def _spawn_old(self, f):
        """drop from +3 m (f1-12, wings flared, legs reaching) into the land impact (f13-34 = land f9-30) and a settle bounce (f35-40)"""
        if f <= 12:
            u = (f - 1) / 11.0; P = self._land3(8); zl = self._land3(9).hips[2]
            P.hips = (P.hips[0], P.hips[1], zl + (3.0 - zl) * (1 - u * u))
            dv = 1 - u; P.add("spine", 4 * dv); P.add("chest", 3 * dv); P.add("head", 6 * dv); P.S = (1 - 0.03 * dv, 1 - 0.03 * dv, 1 + 0.06 * dv)
            P.W["phiF"] = 50 + 10 * dv; P.W["phiH"] = 32 + 6 * dv
            return P
        if f <= 34:
            lf = f - 4; P = self._land3(lf); z = P.hips[2]
            if z < 0:                                   # deeper impact than land: re-plant the feet, keep land's splay
                P.hips = (P.hips[0], P.hips[1], z * 1.4); self.plant_rest(P)
                sp = bump(lf, 10, 16, 26) * (1 - seg(lf, 24, 30))
                P.addm("leg_FL", "leg_FR", (0, 9 * sp, 0)); P.addm("leg_HL", "leg_HR", (0, 7 * sp, 0))
            return P
        P = self.idle(0.0); u = (f - 34) / 6.0; b = math.sin(math.pi * u) * (1 - u)
        P.hips = (0, 0, 0.03 * b); P.add("head", 0, 0, 6 * math.sin(TAU * u) * (1 - u))
        self.plant_rest(P)
        return P

    # ---------- ability clips (pass 4, docs/KIT.md) — IN PLACE, Unreal moves the actor ----------
    def _spin_center(self, P, yaw_deg, center=(0.0, 0.1)):
        """hips yaw rotates the body about the hips HEAD (y 0.8); shift the hips so the spin happens about `center` (x, y)"""
        h = self.rig.data.bones["hips"].head_local; a = math.radians(yaw_deg)
        dx, dy = center[0] - h.x, center[1] - h.y
        rx, ry = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
        P.hips = (P.hips[0] + dx - rx, P.hips[1] + dy - ry, P.hips[2])

    def tailflip(self, f):
        """Q: crouch f1-3 -> spring f4-7 (stretch) -> TAIL IMPACT f8 (0.233 s): 360 spin, tail lashes low across the front, head spots
        then whips, wings flick -> land f10-12 -> idle f1 by f15"""
        P = self.idle(0.0); N = CLIPS["tailflip"]
        if f >= N: return P
        cr = seg(f, 1, 3) * (1 - seg(f, 3, 5)); air = seg(f, 4, 6) * (1 - seg(f, 9, 12)); z = -0.14 * cr + 0.26 * air - 0.05 * bump(f, 10, 12, 15)
        yaw = 360.0 * ease(seg(f, 3, 13)) if f < 13 else 360.0
        P.hips = (0.0, 0.0, z); P.add("hips", 0, 0, yaw); self._spin_center(P, yaw)
        st = bump(f, 4, 6, 8); sq = bump(f, 6, 8, 10)
        P.S = (1 - 0.03 * st + 0.07 * sq, 1 - 0.03 * st + 0.07 * sq, 1 + 0.10 * st - 0.09 * sq) if 4 <= f <= 10 else (1.0, 1.0, 1.0)
        P.add("spine", 6 * cr - 4 * st + 5 * sq); P.add("chest", 5 * cr - 4 * st + 3 * sq)
        spot = -yaw * (1 - seg(f, 5, 9)) if f < 9 else -(yaw - 360.0) * (1 - seg(f, 9, 12))      # head spots forward, then whips round
        spot = max(-70.0, min(70.0, spot)); P.add("neck_2", 4 * cr, 0, 0.35 * spot); P.add("head", 6 * cr + 4 * sq, 0, 0.65 * spot)
        lash = bump(f, 4, 8, 12)
        ldir = 1 - 1.4 * seg(f, 8, 11)                                         # lash leads to the impact, then trails
        for i, tn in enumerate(TAIL): P.add(tn, -6 * lash + 3 * cr, 0, -(18 + 6 * i) * lash * ldir)
        wf = bump(f, 4, 7, 11); P.W["fold"] = 1 - 0.35 * wf; P.W["phiW"] = 16 * wf; P.W["phiF"] = 14 * wf; P.W["phiH"] = 8 * wf; P.W["twist"] = 8 * wf
        P.add("crest_L", -8 * air); P.add("crest_R", -8 * air)
        if air < 0.15: self.plant_rest(P)                                   # near the ground: paws planted (crouch, landing)
        else:
            tuck = air
            for leg in LEGS:
                fu, fk, fp = (-35.0, -45.0, 10.0) if leg[0] == "F" else (40.0, 35.0, -10.0)
                bu, bk, bp = LEGS[leg]; P[bu] = (fu * tuck, 0, 0); P[bk] = (fk * tuck, 0, 0); P[bp] = (fp * tuck, 0, 0)
        return P

    def dive(self, t):
        """W beat 2 LOOP (pass 6): a steep stoop: body 34 deg nose-down behind both outstretched, oversized talons, wings pinned back in a blade, tail streaming"""
        P = Pose(); P.W["fold"] = 0.4
        P.hips = (0, 0, 0.30); P.S = (1 - 0.04, 1 + 0.09, 1 - 0.04)
        P.add("hips", 26); P.add("spine", 3); P.add("chest", 5); P.add("neck", 6); P.add("neck_1", 2); self.aim_head(P, 24.0)            # eyes on the landing spot
        fl = math.sin(TAU * 2 * t)
        P.addm("wing_L", "wing_R", (-32.0, 0, -46.0)); P.W["phiW"] = 2 + 1.5 * fl; P.W["phiF"] = 2 + 4 * fl; P.W["phiH"] = 2 + 3 * fl; P.W["twist"] = -10 + 3 * fl
        for leg in LEGS:
            bu, bk, bp = LEGS[leg]; m = 1.0 if leg[1] == "L" else -1.0
            if leg[0] == "F": P[bu] = (-66, 9 * m, 0); P[bk] = (-10, 0, 0); P[bp] = (-24 + 3 * fl, 0, 0); P.LS[leg] = 1.30              # talons first
            else: P[bu] = (74, 0, 0); P[bk] = (14, 0, 0); P[bp] = (72, 0, 0)                                                            # trailing, stretched
        for i, tn in enumerate(TAIL): P.add(tn, -5 + 2.0 * math.sin(TAU * 2 * t - 0.7 * i), 0, 1.5 * math.sin(TAU * 2 * t - 0.5 * i))
        P.add("crest_L", -18); P.add("crest_R", -18)
        return P

    def climb(self, f):
        """W beat 1 (pass 6): f1-4 one hard down-stroke; f4-8 rears up over the target: chest out, wings thrown up and wide, both foreclaws cocked
        and spread, head locked DOWN on the target; f8-11 snaps over into the stoop (dive f1)"""
        Pf, Pd = self._fly5(0.0), self.dive(0.0); N = CLIPS["climb"]
        if f >= N: return Pd
        if f <= 1: return Pf
        k = seg(f, 8, N); w = seg(f, 1, 5); P = blend(Pf, Pd, k); T = lambda a, b, *keys: pch(f, [(1, a)] + list(keys) + [(N, b)])
        P.hips = (0, T(0, 0, (6, 0.16), (8, 0.12)), T(Pf.hips[2], Pd.hips[2], (3, 0.26), (6, 0.62), (8, 0.66)))
        P.S = tuple(T(Pf.S[i], Pd.S[i], (4, (0.96, 0.96, 1.09)[i]), (8, 1.0)) for i in range(3))
        P["hips"] = (T(0, 26, (6, -42), (8, -38)), 0, 0); P["spine"] = (T(Pf["spine"][0], 3, (6, -7), (8, -7)), 0, 0); P["chest"] = (T(Pf["chest"][0], 5, (6, -11), (8, -10)), 0, 0)
        P["neck"] = (T(0, 6, (6, 14), (8, 14)), 0, 0); P["neck_1"] = (T(Pf.get("neck_1", (0, 0, 0))[0], 2, (6, 8), (8, 8)), 0, 0)
        self.aim_head(P, T(3, 24, (6, 20), (8, 22)))
        for leg in LEGS:
            bu, bk, bp = LEGS[leg]; m = 1.0 if leg[1] == "L" else -1.0; fore = leg[0] == "F"
            rear = ((-58.0, 38.0 * m, 0.0), (-46.0, 0.0, 0.0), (-38.0, 0.0, 0.0)) if fore else ((40.0, 12.0 * m, 0.0), (24.0, 0.0, 0.0), (40.0, 0.0, 0.0))
            for b, r in zip((bu, bk, bp), rear):
                P[b] = tuple((Pf[b][i] + (r[i] - Pf[b][i]) * w) * (1 - k) + Pd[b][i] * k for i in range(3))
            if fore: P.LS[leg] = T(1.0, 1.30, (6, 1.34), (8, 1.34))
        W = P.W; D = Pd.W
        W["fold"] = D["fold"] * k * k                                                            # tent the plates late, after the sweep has cleared the back
        W["phiF"] = T(Pf.W["phiF"], D["phiF"], (4, -32), (7, 24), (8, 28)); W["phiH"] = T(Pf.W["phiH"], D["phiH"], (4, -20), (8, 20))
        W["phiW"] = T(0, D["phiW"], (4, -5), (8, 4)); W["twist"] = T(Pf.W["twist"], D["twist"], (3, 12), (6, -10), (8, -4))
        P["wing_L"] = (T(0, -32, (8, 0)), 0, T(0, -46, (4, -12), (8, 2))); P["wing_R"] = mir(P["wing_L"])
        for i, tn in enumerate(TAIL): P[tn] = (T(Pf[tn][0], Pd[tn][0], (4, 10 + 3 * i), (8, 6 + 2 * i)), 0, 0)
        c = T(Pf["crest_L"][0], -18, (6, 6), (8, 4)); P["crest_L"] = (c, 0, 0); P["crest_R"] = (c, 0, 0)
        return P

    def slam(self, f):
        """W beat 3: landing crunch — squash f1-4 (hips -0.3 m, wings mantle forward/down, legs brace), hold f5-7, spring back to fly f1 by f16"""
        Pd, Pf = self.dive(0.0), self._fly5(0.0); N = CLIPS["slam"]
        if f >= N: return Pf
        sqz = seg(f, 1, 4); hold = 1 - seg(f, 7, 13); w = sqz * hold; back = seg(f, 7, N)
        P = blend(Pd, Pf, back)
        P.hips = (0, 0, Pd.hips[2] - 0.30 * w + (Pf.hips[2] - Pd.hips[2]) * back)
        P.S = tuple(P.S[i] * (1 - w) + (1.09, 1.06, 0.88)[i] * w for i in range(3))
        P.add("hips", -28 * w); P.add("spine", -3 * w); P.add("chest", -6 * w); P.add("neck_1", -2 * w); P.add("head", -4 * w)   # body levels, neck recoils
        P.addm("wing_L", "wing_R", (32.0 * w, 0, 66.0 * w))                                             # swept back -46 (from dive) -> mantled +20 forward
        P.W["fold"] = Pd.W["fold"] * (1 - back) * (1 - w) + 0.3 * w; P.W["phiW"] = Pd.W["phiW"] * (1 - w) * (1 - back) - 24 * w
        P.W["phiF"] = Pd.W["phiF"] * (1 - w) * (1 - back) - 15 * w + Pf.W["phiF"] * back; P.W["phiH"] = Pd.W["phiH"] * (1 - w) * (1 - back) - 10 * w + Pf.W["phiH"] * back
        P.W["twist"] = Pd.W["twist"] * (1 - w) * (1 - back) + 14 * w + Pf.W["twist"] * back
        for leg in LEGS:
            bu, bk, bp = LEGS[leg]; fore = leg[0] == "F"
            brace_pose = (-12, 32, -8) if fore else (-8, 30, -14)                           # legs stamp down, splayed
            for b, v in zip((bu, bk, bp), brace_pose): P[b] = (P[b][0] * (1 - w) + v * w, P[b][1] * (1 - w), 0)
            P.add(bu, 0, (10 if leg[1] == "L" else -10) * w, 0)
        wh = bump(f, 1, 4, 10)
        for i, tn in enumerate(TAIL): P.add(tn, (14 + 3 * i) * wh)
        return P

    def dash(self, t):
        """R beat 2 LOOP (pass 7): a living drill: arrow-long body behind both outstretched, oversized claws, wings swept into a delta blade, ONE full
        corkscrew roll per loop (the game plays exactly one loop per dash), tail streaming"""
        P = Pose(); P.W["fold"] = 0.25; v = math.sin(TAU * 3 * t); roll = 360.0 * (0.65 * t + 0.35 * ease(t))
        P.hips = (0, 0, 0.42); P.S = (1 - 0.06, 1 + 0.14, 1 - 0.06)
        P.add("hips", 6, roll); P.add("spine", -2); P.add("chest", -3); P.add("neck", 6); P.add("neck_1", -4); P.add("neck_2", -4); P.add("head", 6 + 0.5 * v)
        P.addm("wing_L", "wing_R", (-14.0, 0, -40.0)); P.W["phiW"] = 2 + 1.5 * v; P.W["phiF"] = 4 + 3 * v; P.W["phiH"] = 2 + 2 * v; P.W["twist"] = -10 + 2 * v
        for leg in LEGS:
            bu, bk, bp = LEGS[leg]; m = 1.0 if leg[1] == "L" else -1.0
            if leg[0] == "F": P[bu] = (-74, 26 * m, 0); P[bk] = (-8, 0, 0); P[bp] = (-16 + 2 * v, 0, 0); P.LS[leg] = 1.45
            else: P[bu] = (84, 0, 0); P[bk] = (10, 0, 0); P[bp] = (76 + 1.5 * v, 0, 0)
        for i, tn in enumerate(TAIL): P.add(tn, -3 + 1.2 * v * (1 + 0.3 * i), 0, 4.0 * math.sin(TAU * t - 0.6 * i) - 4.0 * math.sin(-0.6 * i))
        P.add("crest_L", -18); P.add("crest_R", -18)
        return P

    def brace(self, f):
        """R beat 1 (pass 7): f1-4 slams low and wide while the wings snap open to full span; f4-7 is hauled BACK like a drawn bow, wings reaching forward,
        rump high, tail cocked, eyes on the target; f7-10 lets go: wings whip back into the blade, claws shoot out (dash f1)"""
        Pi, Pd = self.idle(0.0), self.dash(0.0); N = CLIPS["brace"]
        if f >= N: return Pd
        if f <= 1: return Pi
        k = seg(f, 7, N); w = seg(f, 1, 4); P = blend(Pi, Pd, k); T = lambda a, b, *keys: pch(f, [(1, a)] + list(keys) + [(N, b)])
        P.hips = (0, T(0, 0, (4, 0.22), (7, 0.44)), T(0, Pd.hips[2], (4, -0.17), (7, -0.19)))
        P.S = tuple(T(1.0, Pd.S[i], (4, (1.05, 1.02, 0.93)[i]), (7, (1.07, 0.92, 0.95)[i])) for i in range(3))
        P["hips"] = (T(0, Pd["hips"][0], (4, 8), (7, 9)), 0, 0); P["spine"] = (T(Pi.get("spine", (0, 0, 0))[0], -2, (4, 3), (7, 4)), 0, 0)
        P["chest"] = (T(Pi.get("chest", (0, 0, 0))[0], -3, (4, 1), (7, 0)), 0, 0)
        for b in ("neck", "neck_1"): P[b] = (T(Pi.get(b, (0, 0, 0))[0], Pd[b][0], (4, 4), (7, -4)), 0, 0)
        q0 = {b: P.get(b, (0.0, 0.0, 0.0)) for b in ("neck_2", "head")}; self.aim_head(P, 8.0); a = seg(f, 1, 4) * (1 - k)            # stare locks on, then hands over
        for b, e in q0.items(): P[b] = tuple(e[i] + (P[b][i] - e[i]) * a for i in range(3))
        for leg in LEGS:
            m = 1.0 if self.G[leg]["toe"].x > 0 else -1.0; t0 = self.G[leg]["toe"]; fore = leg[0] == "F"
            Q = P.copy(); self.paw_plant(Q, leg, t0.x + 0.16 * m * w, t0.y + (0.50 * P.hips[1] - 0.05 * w if fore else 0.45 * P.hips[1] + 0.05 * w), 10.0 * m * w)      # the paws are dragged back, claws dug in
            for b in LEGS[leg]: P[b] = tuple((Pi.get(b, (0, 0, 0))[i] * (1 - w) + Q[b][i] * w) * (1 - k) + Pd[b][i] * k for i in range(3))
            if fore: P.LS[leg] = T(1.0, Pd.LS[leg], (7, 1.0))
        W = P.W; D = Pd.W; W["fold"] = (1 - seg(f, 1, 4)) + D["fold"] * k
        W["phiF"] = T(Pi.W["phiF"], D["phiF"], (3, 10), (7, 5)); W["phiH"] = T(Pi.W["phiH"], D["phiH"], (3, 6), (7, 2)); W["phiW"] = T(Pi.W["phiW"], D["phiW"], (3, 7), (7, 4))
        W["twist"] = T(Pi.W["twist"], D["twist"], (3, -8), (7, 8))
        P["wing_L"] = (T(0, -14, (4, -34), (7, -40)), 0, T(0, -40, (4, 10), (7, 28))); P["wing_R"] = mir(P["wing_L"])                 # haul them forward, then release
        for i, tn in enumerate(TAIL): P[tn] = (T(Pi.get(tn, (0, 0, 0))[0], Pd[tn][0], (4, 5 + 2 * i), (7, 8 + 4 * i)), 0, 0)
        c = T(Pi.get("crest_L", (0, 0, 0))[0], -18, (4, -6), (7, -14)); P["crest_L"] = (c, 0, 0); P["crest_R"] = (c, 0, 0)
        return P

    def dash_end(self, f):
        """R beat 3 (pass 7, new clip): comes out of the roll and air-brakes: f1-4 wings burst open against the wind, body rears, both claws rip out and
        apart; f4-7 hangs there skidding; one beat, back on fly f1 by f17. Cosmetic only: the game never waits for it"""
        Pd, Pf = self.dash(0.0), self._fly5(0.0); N = CLIPS["dash_end"]
        if f >= N: return Pf
        if f <= 1: return Pd
        k = seg(f, 7, N); w = seg(f, 1, 4); P = blend(Pd, Pf, k); T = lambda a, b, *keys: pch(f, [(1, a)] + list(keys) + [(N, b)])
        P.hips = (0, T(0, 0, (4, -0.30), (7, -0.22)), T(Pd.hips[2], Pf.hips[2], (4, 0.66), (7, 0.70)))
        P.S = tuple(T(Pd.S[i], Pf.S[i], (4, (1.04, 0.95, 1.06)[i]), (8, 1.0)) for i in range(3))
        P["hips"] = (T(6, 0, (4, -40), (7, -36)), 0, 0); P["spine"] = (T(-2, Pf["spine"][0], (4, -8), (7, -7)), 0, 0); P["chest"] = (T(-3, Pf["chest"][0], (4, -12), (7, -10)), 0, 0)
        q0 = {b: P.get(b, (0.0, 0.0, 0.0)) for b in ("neck_2", "head")}; P["neck"] = (T(6, 0, (4, 12), (7, 12)), 0, 0); self.aim_head(P, 12.0); a = w * (1 - k)
        for b, e in q0.items(): P[b] = tuple(e[i] + (P[b][i] - e[i]) * a for i in range(3))
        for leg in LEGS:
            bu, bk, bp = LEGS[leg]; m = 1.0 if leg[1] == "L" else -1.0; fore = leg[0] == "F"
            rip = ((-52.0, 56.0 * m, 0.0), (-20.0, 0.0, 0.0), (-10.0, 0.0, 0.0)) if fore else ((36.0, 14.0 * m, 0.0), (20.0, 0.0, 0.0), (34.0, 0.0, 0.0))
            for b, r in zip((bu, bk, bp), rip): P[b] = tuple((Pd[b][i] + (r[i] - Pd[b][i]) * w) * (1 - k) + Pf[b][i] * k for i in range(3))
            if fore: P.LS[leg] = T(Pd.LS[leg], 1.0, (4, 1.50), (7, 1.35))
        W = P.W; W["fold"] = Pd.W["fold"] * (1 - w); W["phiW"] = T(Pd.W["phiW"], 0, (4, 6), (7, 4)); W["twist"] = T(Pd.W["twist"], Pf.W["twist"], (4, 14), (7, 6))
        W["phiF"] = T(Pd.W["phiF"], Pf.W["phiF"], (4, 26), (7, 20), (12, -24)); W["phiH"] = T(Pd.W["phiH"], Pf.W["phiH"], (4, 18), (7, 14), (13, -14))
        P["wing_L"] = (T(-14, 0, (4, 0)), 0, T(-40, 0, (4, 10), (7, 6))); P["wing_R"] = mir(P["wing_L"])
        for i, tn in enumerate(TAIL): P[tn] = (T(Pd[tn][0], Pf[tn][0], (4, 14 + 3 * i), (8, 4)), 0, Pd[tn][2] * (1 - w) + Pf[tn][2] * k)
        c = T(-18, Pf["crest_L"][0], (4, 8), (8, 2)); P["crest_L"] = (c, 0, 0); P["crest_R"] = (c, 0, 0)
        return P

    def _cast_layer(self, P, f, N):
        """E: both wings snap forward and down (release f4-5), head tracks forward, chest pushes; torso + wings + head only"""
        snap = seg(f, 1, 4) * (1 - seg(f, 5, 12)); pre = bump(f, 1, 3, 5)
        P.W["fold"] = P.W["fold"] * (1 - snap) + 0.25 * snap
        P.addm("wing_L", "wing_R", (0, 0, 30.0 * snap - 8.0 * pre))
        P.W["phiW"] += 10 * pre - 18 * snap; P.W["phiF"] += 12 * pre - 20 * snap; P.W["phiH"] += 6 * pre - 12 * snap; P.W["twist"] += 16 * snap
        P.add("chest", -3 * pre + 5 * snap); P.add("neck_1", -3 * snap); P.add("neck_2", -2 * snap); P.add("head", -4 * pre + 9 * snap)
        P.add("crest_L", 6 * pre - 10 * snap); P.add("crest_R", 6 * pre - 10 * snap)
        for i, tn in enumerate(TAIL): P.add(tn, 5 * pre - 6 * snap * (1 + 0.2 * i))
        return P

    def cast(self, f):
        """E from the ground (idle base, legs untouched, no hips translation); ends on idle f1"""
        P = self.idle(0.0); N = CLIPS["cast"]
        if f >= N: return P
        return self._cast_layer(P, f, N)

    def cast_air(self, f):
        """E from the fly-loop pose (hover base, legs tucked); ends on fly f1"""
        P = self._fly5(0.0); N = CLIPS["cast_air"]
        if f >= N: return P
        return self._cast_layer(P, f, N)

    def hit(self, f):
        """flinch: recoil back and down, head jerks aside/down, wings flick; back to idle f1 by f10"""
        P = self.idle(0.0); N = CLIPS["hit"]
        if f >= N: return P
        k = seg(f, 1, 3) * (1 - seg(f, 4, N))
        P.hips = (0, 0.07 * k, -0.04 * k)
        P.add("hips", -3 * k); P.add("spine", 4 * k); P.add("chest", -5 * k, 0, -6 * k); P.add("neck_2", 4 * k, 0, 14 * k); P.add("head", 6 * k, 8 * k, 16 * k)
        P.W["phiW"] = 12 * k; P.W["twist"] = 10 * k; P.W["phiF"] = 8 * k
        for i, tn in enumerate(TAIL): P.add(tn, 6 * k, 0, 4 * k)
        P.add("crest_L", 10 * k); P.add("crest_R", 10 * k)
        self.plant_rest(P)
        return P

    # ================= pass 5 (2026-12-08): combat-ready stance + chained basic attacks, CLAWS ONLY =================
    def chain_rot(self, P, chain):
        R = Matrix.Identity(3)
        for b in chain: R = R @ self._rot(P.get(b, (0.0, 0.0, 0.0)))
        return R

    @staticmethod
    def _deg(R):
        e = R.to_euler("XYZ"); return (math.degrees(e.x), math.degrees(e.y), math.degrees(e.z))

    def leg_ik3(self, P, leg, toe, beta=0.0, yaw=0.0, roll=0.0, stretch=0.985):
        """exact 3D leg solve: toe-bone tail at WORLD `toe`, paw WORLD orientation = Rz(yaw) Ry(roll) Rx(beta) relative to rest (0 = flat, pointing -Y;
        beta + = heel up / claws down), under ANY hips/spine/chest pose. Sagittal 2-bone IK (yz-plane lengths, as leg_ik) swung onto the target by
        the shortest arc at the shoulder/hip (abduction when the limb hangs, horizontal adduction when it reaches forward). Never straighter than
        `stretch` x full length (the rest forelegs are already at 95 %): past that the toe falls short and False is returned."""
        toe = self.unsquash(P, toe) if P.sq else toe
        g = self.G[leg]; chain = CHAIN[leg[0]]; bu, bk, bp = LEGS[leg]
        Rc = self.chain_rot(P, chain); Hp = self.fk_point(P, chain, g["H"]); Dp = self._rot((beta, roll, yaw))
        a = Rc.transposed() @ ((Vector(toe) - Hp) / P.LS[leg] - Dp @ g["paw"])             # ankle target in the chain's rest-oriented frame, from the joint
        ax0, L1, L2 = g["ax0"], g["L1"], g["L2"]; Lmax = (L1 + L2) * stretch; Lmin = abs(L1 - L2) + 0.02
        D = math.sqrt(max(a.length_squared - ax0 * ax0, 1e-10)); reach = D <= Lmax; Dc = max(min(D, Lmax), Lmin)
        if Dc != D: a = a.normalized() * math.sqrt(Dc * Dc + ax0 * ax0)
        h = math.hypot(a.y, a.z); dy, dz = (a.y * Dc / h, a.z * Dc / h) if h > 1e-6 else (0.0, -Dc)
        qs = Vector((ax0, dy, dz)).rotation_difference(a); Rs = qs.to_matrix()
        self.ikstat["swing_max_deg"] = max(self.ikstat["swing_max_deg"], math.degrees(qs.angle)); self.ikstat["short"] += 0 if reach else 1
        al = math.acos(max(-1.0, min(1.0, (L1 * L1 + Dc * Dc - L2 * L2) / (2 * L1 * Dc))))
        phi1 = math.atan2(dz, dy) + g["s"] * al; Ky, Kz = L1 * math.cos(phi1), L1 * math.sin(phi1); phi2 = math.atan2(dz - Kz, dy - Ky)
        up = phi1 - g["phi1"]; kn = (phi2 - g["phi2"] - up + math.pi) % TAU - math.pi
        Rup = Rs @ Matrix.Rotation(up, 3, "X"); Rlow = Rup @ Matrix.Rotation(kn, 3, "X")
        P[bu] = self._deg(Rup); P[bk] = (math.degrees(kn), 0.0, 0.0); P[bp] = self._deg((Rc @ Rlow).transposed() @ Dp)
        return reach

    def unsquash(self, P, toe):
        """the hips scale moves every child, planted paws too: aim the leg at the spot that lands on `toe` once the squash is applied"""
        H = self.fk_point(P, (), self.rig.data.bones["hips"].head_local); R = self._rot(P.get("hips", (0.0, 0.0, 0.0))) @ self.rig.data.bones["hips"].matrix_local.to_3x3()
        return H + R @ Matrix.Diagonal([1.0 / x for x in P.S]) @ R.transposed() @ (Vector(toe) - H)

    def paw_at(self, P, leg, x, y, dz=0.0, beta=0.0, yaw=0.0, roll=0.0, beta_max=70.0):
        """put the FRONT-BOTTOM EDGE of a paw (PAW_PIVOT: where a lifted heel pivots) at world (x, y), dz above the ground, sole pitched `beta`
        (0 = level whatever the body does). If the leg cannot reach, the heel lifts further (up to beta_max) just as far as it needs — one rule for
        planted and airborne paws, so touch-down and lift-off never pop. Returns the pitch used (deg)."""
        def go(b):
            c = PAW_PIVOT - self._rot((b, roll, yaw)) @ PAW_PIVOT
            return self.leg_ik3(P, leg, (x + c.x, y + c.y, PLANT_Z + dz + max(0.0, c.z)), b, yaw, roll, stretch=0.99)
        if go(beta): return beta
        if beta >= beta_max or not go(beta_max): return beta_max
        lo, hi = beta, beta_max
        for _ in range(18):
            m = 0.5 * (lo + hi)
            if go(m): hi = m
            else: lo = m
        go(hi); return hi

    def paw_plant(self, P, leg, x, y, yaw=0.0):
        """plant a paw flat on the ground at world (x, y); see paw_at"""
        return self.paw_at(P, leg, x, y, 0.0, 0.0, yaw)

    def aim_head(self, P, pitch=0.0, yaw=0.0, roll=0.0, share=0.42):
        """owl head-lock: the head's WORLD orientation = rest carriage + (pitch + = nose DOWN, yaw, roll) whatever hips/spine/chest/neck do; the
        residual is split between neck_2 and head. With pitch >= 0 the head can never tilt up at the camera."""
        R = self.chain_rot(P, ("hips", "spine", "chest", "neck", "neck_1"))
        q = (R.transposed() @ self._rot((pitch, roll, yaw))).to_quaternion()
        if q.w < 0: q.negate()
        ax, ang = q.to_axis_angle()
        P["neck_2"] = self._deg(Quaternion(ax, ang * share).to_matrix()); P["head"] = self._deg(Quaternion(ax, ang * (1 - share)).to_matrix())

    READY_HEAD = 3.0          # head pitch in the stance: 3 deg further nose-down than the rest carriage (level, locked forward, never up)

    def _ready_body(self):
        """COMBAT-READY torso: weight low and forward over the forelegs, withers high, neck reaching forward-low, wings mantled a few degrees off the
        back, tail raised and tense, antennae flat. Feet and head-lock are added by ready() / the attack assembler."""
        P = Pose(); P.W["fold"] = 1.0
        P.hips = (0.0, -0.07, -0.10); P.add("hips", 3.0); P.add("spine", 2.0); P.add("chest", -7.0)
        P.add("neck", 20.0); P.add("neck_1", 10.0)
        for j, tn in enumerate(TAIL): P.add(tn, 3.0 + 1.0 * j)
        P.add("crest_L", -10.0); P.add("crest_R", -10.0)
        P.W["phiW"] = 6.0; P.W["phiF"] = 4.0; P.W["phiH"] = 2.0; P.W["twist"] = 4.0
        return P

    def ready(self):
        """the combat-ready stance: frame 1 AND last frame of attack1/2/3"""
        P = self._ready_body(); self.aim_head(P, self.READY_HEAD)
        for leg, (x, y, yaw) in READY_FEET.items(): self.paw_plant(P, leg, x, y, yaw)
        return P

    def _lags(self, name, tab, N):
        """damped-spring followers of the body drivers (cached per clip): lag = follower - driver, faded out over the last 8 frames so the clip
        closes exactly on its stance. Tail bones get longer periods toward the tip, the two antennae slightly different ones."""
        c = self._lagc.get(name)
        if c is None:
            c = {}

            def add(key, ch, T, z):
                u = [K(tab, ch, f, N) for f in range(1, N + 1)]; x = spring(u, T, z)
                c[key] = [(x[i] - u[i]) * (1 - seg(i + 1, N - 8, N)) for i in range(N)]
            for j in range(5):
                T = 9.0 + 2.0 * j
                add("tp%d" % j, "hp", T, 0.4); add("tw%d" % j, ("hw", "sw"), T, 0.4); add("ty%d" % j, "hy", T, 0.4); add("tz%d" % j, "hz", T, 0.4)
            add("cyL", "hy", 6.5, 0.3); add("cyR", "hy", 8.0, 0.3); add("czL", "hz", 6.5, 0.3); add("czR", "hz", 8.0, 0.3)
            add("wz", "hz", 10.0, 0.45); add("wr", "hr", 9.0, 0.45); add("ww", "hw", 9.0, 0.45)
            add("ar", ("hr", "cr"), 9.0, 0.45); add("aw", ("hw", "sw", "cw"), 9.0, 0.45)                     # air: whole-body bank / heading
            self._lagc[name] = c
        return c

    TAIL_GAIN = (0.2, 0.5, 1.0, 1.3, 1.5)

    def _overlap(self, P, L, i, k, level=True):
        """tail / antennae / wing follow-through shared by the ground and air attacks (L = _lags table, i = frame index, k = channel reader).
        level: the FOLDED wing roof holds its world pitch when the body rears nose-up (rigid, its tips would hit the ground 2.5 m behind the hinge);
        it is only ever pitched AWAY from the back, never into it."""
        for j, tn in enumerate(TAIL):                      # the tail ROOT (tail_0/1) lives under the folded hindwings: the whip is carried by tail_2..4
            g = self.TAIL_GAIN[j]
            P.add(tn, g * (k("tl") + 0.25 * L["tp%d" % j][i] - 14.0 * L["ty%d" % j][i] + 30.0 * L["tz%d" % j][i]), 0, g * (k("tlw") + 0.3 * L["tw%d" % j][i]))
        if level:
            t = k("hp") + k("sp") + k("cp"); c = k("cr"); lv = 0.5 * (math.sqrt(t * t + 4.0) - t) - 1.0 + 0.8 * (math.sqrt(c * c + 1.0) - 1.0)
            P.add("wing_L", lv); P.add("wing_R", lv)          # ... and its rear lifts clear of the rump while the chest rolls under it
        for s_ in "LR":
            P.add("crest_" + s_, max(-16.0, min(12.0, -70.0 * L["cy" + s_][i] + 50.0 * L["cz" + s_][i])))
        W = P.W; W["fold"] = min(1.0, W["fold"] + k("fold"))
        W["phiW"] += k("wW") + 55.0 * max(-0.05, L["wz"][i]); W["phiF"] += k("wF"); W["phiH"] += k("wH"); W["twist"] += k("wT")
        sw = k("wS"); sL, sR = self.flap_sign["L"], self.flap_sign["R"]
        if level:      # folded: the roof hangs from the CHEST but lies over the abdomen and tail root (hips): it stays lined up with the pelvis when
            # the chest twists / rolls (else its tips cut 0.4 m sideways through the rump), and only ever lags UP and OUT of that line
            rl = 0.6 * L["wr"][i]; yw = 0.5 * L["ww"][i]; cy = -0.9 * (k("cw") + 0.5 * k("sw")); cr = -0.8 * k("cr")
            P.add("wing_L", 0, cr + sL * (max(0.0, sL * rl) + k("wL")), cy + max(0.0, yw) + sw)
            P.add("wing_R", 0, cr + sR * (max(0.0, sR * rl) + k("wR")), cy + min(0.0, yw) - sw)
        else:          # spread: the wing pair holds its bank and heading for a few frames while the body rolls / yaws under it
            rl = 0.6 * L["ar"][i]; yw = 0.5 * L["aw"][i]
            P.add("wing_L", 0, rl + sL * k("wL"), yw + sw); P.add("wing_R", 0, rl + sR * k("wR"), yw - sw)

    def _atk_ground(self, name, f, strike):
        """assemble one ground attack frame: stance + channel offsets (table Anim.<NAME>) + breathing + overlap, head-lock, planted / striking paws.
        strike = {leg: channel prefix}: paw offset (x, y, z m) from its stance spot + sole pitch b / yaw w / roll r; while its z and b channels
        are 0 it is simply PLANTED there (so it can land and later step home); every other paw stays planted on its stance spot all clip long."""
        N = CLIPS[name]; tab = self.table(name)
        k = lambda ch: K(tab, ch, f, N); L = self._lags(name, tab, N); i = f - 1
        P = self._ready_body(); u = (f - 1) / (N - 1.0); late = 1.0 if name == "stance" else seg(f, 20, 32)
        br = math.sin(TAU * u) * (0.4 + 0.6 * seg(f, 14, 30))               # one breath per clip: continuous through a chain of attacks
        P.hips = (P.hips[0] + k("hx"), P.hips[1] + k("hy"), P.hips[2] + k("hz") + 0.006 * br)
        P.add("hips", k("hp"), k("hr"), k("hw")); P.add("spine", k("sp") + 0.6 * br, 0, k("sw")); P.add("chest", k("cp") - 1.2 * br, k("cr"), k("cw"))
        nk = k("nk"); P.add("neck", 0.6 * nk, 0, k("nw")); P.add("neck_1", 0.4 * nk + 0.4 * br)
        self.aim_head(P, self.READY_HEAD + k("hdp"), k("hdw"), k("hdr"))
        self._overlap(P, L, i, k)
        for j, tn in enumerate(TAIL): P.add(tn, 0, 0, 2.2 * self.TAIL_GAIN[j] * math.sin(TAU * u) * late)   # slow tail swish while it waits
        P.add("crest_L", 1.5 * br); P.add("crest_R", 1.2 * math.sin(2 * TAU * u) * late); P.W["phiW"] += 0.6 * br
        for leg, (x, y, yaw) in READY_FEET.items():
            if leg[0] == "H": self.paw_plant(P, leg, x, y, yaw); continue
            # a forepaw skids along under its shoulder (else a hard twist runs it out of reach and it pops); the striking one lets go of that during its swing
            p = strike.get(leg, "o"); t0 = 22 if p == "b" else 17; g = max(1 - seg(f, 1, 5), seg(f, t0, t0 + 9)) if leg in strike else 1.0
            if leg not in self._sh0: self._sh0[leg] = self.fk_point(self._ready_body(), CHAIN["F"], self.G[leg]["H"])
            d = self.fk_point(P, CHAIN["F"], self.G[leg]["H"]) - self._sh0[leg]; lu = ease((-k("hy") - 0.03) / 0.42)
            P.LS[leg] = 1.0 + k(p + "s")
            self.paw_at(P, leg, x + 0.8 * g * d.x + k(p + "x"), y + 0.8 * g * d.y + k(p + "y"), max(0.0, k(p + "z")), 18.0 * lu * g + k(p + "b"), yaw + 0.5 * g * (k("hw") + k("sw") + k("cw")) + k(p + "w"), k(p + "r"))
        return P

    # channel tables: offsets from ready(); + pitch = nose down, + roll = creature's RIGHT (-X, the _L bones) side up, + yaw = right shoulder forward
    # pass 6 (2026-12-22, yolowen: "bigger, more expressive, a ferocious swipe"): the whole body swings (hips yaw carries the wing roof, which is what
    # reads from the game camera), the claw sweeps a WIDE arc well outside the body outline and the limb stretches up to 1.45x through the hit
    ATTACK1 = {   # RIGHT foreclaw (leg_FL): hauled back high and wide, hooks across the front to the far left; body drops and wrings left behind it
        "hy": [(5, 0.17), (7, 0.08), (10, -0.48), (12, -0.55), (16, -0.50), (24, -0.14), (30, 0.025), (37, 0.0)],
        "hz": [(5, 0.05), (10, -0.03), (12, -0.05), (16, -0.05), (24, -0.015), (30, 0.0)],
        "hx": [(5, -0.09), (10, 0.08), (13, 0.13), (17, 0.11), (26, 0.0)],
        "hp": [(5, -6), (10, 4), (12, 5), (17, 4), (26, 0)], "hr": [(5, 5), (10, -5), (13, -7), (17, -6), (26, 0)],
        "hw": [(5, -15), (7, -10), (10, 11), (13, 18), (17, 15), (25, 3), (31, -1.5), (38, 0)],
        "sp": [(5, -4), (10, 3), (12, 4), (17, 3), (25, 0)], "sw": [(5, -8), (10, 7), (13, 10), (17, 8), (25, 1), (32, 0)],
        "cp": [(5, -8), (10, 4), (12, 6), (17, 5), (25, 0)], "cr": [(5, 16), (10, -5), (13, -8), (17, -7), (25, -1), (31, 1), (38, 0)],
        "cw": [(5, -16), (7, -10), (10, 14), (13, 21), (17, 18), (25, 3), (31, -1.5), (38, 0)],
        "nk": [(5, -14), (10, -10), (13, -6), (17, 2), (26, 0)], "hdp": [(5, 2), (10, 9), (13, 11), (18, 8), (28, 0)], "hdr": [(5, 7), (10, -8), (13, -11), (18, -7), (27, 0)],
        "tx": [(5, -0.50), (7, -0.62), (9, -0.25), (10, 0.30), (12, 1.20), (14, 1.50), (17, 1.40), (23, 0.45), (28, 0)],
        "ty": [(5, 0.10), (7, -0.35), (9, -1.30), (10, -1.62), (12, -1.45), (14, -1.10), (17, -0.85), (23, -0.25), (28, 0)],
        "tz": [(3, 0.55), (5, 1.25), (7, 1.40), (9, 1.20), (10, 0.95), (12, 0.60), (14, 0.42), (17, 0.32), (23, 0.18), (28, 0)],
        "tb": [(5, -55), (7, -40), (10, 25), (13, 50), (17, 40), (24, 8), (28, 0)],
        "tw": [(5, -30), (8, -15), (10, 25), (13, 55), (17, 48), (24, 8), (28, 0)],
        "ts": [(5, 0.18), (8, 0.50), (10, 0.75), (12, 0.65), (15, 0.35), (20, 0.08), (25, 0)],
        "fold": [(5, -0.05), (10, -0.12), (13, -0.15), (18, -0.08), (27, 0)],
        "wW": [(5, 5), (9, 3), (13, 4), (18, 4), (26, 3), (33, 0)], "wF": [(5, 5), (9, 4), (13, 7), (19, 5), (26, 3), (34, 0)],
        "wH": [(6, 2), (14, 8), (21, 2), (27, 2), (35, 0)], "wT": [(6, 4), (10, -3), (15, 7), (23, 0), (33, 3), (40, 0)],
        "wL": [(5, 2), (10, 0), (16, 0)],
        "tl": [(5, -3), (12, 5), (20, 0), (30, 0), (34, 2.0), (39, 0)], "tlw": [(5, 10), (11, -14), (17, -8), (25, 3), (32, 0)]}

    ATTACK2 = {   # LEFT foreclaw (leg_FR): crouches and loads low and wide, then rips forward, across and UP to the far right; the body rises and unwinds
        "hy": [(5, 0.13), (7, 0.05), (10, -0.46), (13, -0.50), (17, -0.44), (25, -0.12), (31, 0.02), (38, 0.0)],
        "hz": [(5, -0.065), (7, -0.055), (10, 0.03), (13, 0.11), (17, 0.09), (25, -0.02), (32, 0.006), (38, 0.0)],
        "hx": [(5, 0.08), (10, -0.08), (13, -0.12), (17, -0.10), (26, 0.0)],
        "hp": [(5, 4), (10, -4), (13, -9), (17, -8), (25, 0.5), (33, 0)], "hr": [(5, -4), (10, 5), (13, 7), (17, 5), (26, 0)],
        "hw": [(5, 15), (7, 10), (10, -11), (13, -18), (17, -15), (25, -3), (31, 1.5), (38, 0)],
        "sp": [(5, 3), (10, -3), (13, -5), (17, -4), (26, 0)], "sw": [(5, 8), (10, -7), (13, -10), (17, -8), (25, -1), (32, 0)],
        "cp": [(5, 4), (10, -4), (13, -8), (17, -6), (26, 0.5), (34, 0)], "cr": [(5, 6), (10, -8), (13, -13), (17, -11), (25, -1), (31, 1), (38, 0)],
        "cw": [(5, 16), (7, 10), (10, -14), (13, -21), (17, -18), (25, -3), (31, 1.5), (38, 0)],
        "nk": [(5, 6), (10, -8), (13, -13), (18, -9), (28, 0)], "hdp": [(5, 9), (10, 5), (13, 3), (20, 2), (30, 0)], "hdr": [(5, -7), (10, 7), (13, 10), (18, 7), (27, 0)],
        "tx": [(5, 0.55), (7, 0.62), (9, 0.25), (10, -0.30), (12, -1.20), (14, -1.50), (18, -1.30), (23, -0.45), (28, 0)],
        "ty": [(5, 0.28), (7, -0.05), (9, -1.20), (10, -1.58), (12, -1.42), (14, -1.18), (18, -0.95), (23, -0.50), (28, 0)],
        "tz": [(5, 0.26), (7, 0.24), (9, 0.55), (10, 0.88), (12, 1.45), (14, 1.60), (18, 1.10), (23, 0.38), (28, 0)],
        "tb": [(5, 20), (7, 10), (10, -15), (13, -45), (18, -30), (24, -5), (28, 0)],
        "tw": [(5, 28), (8, 10), (10, -25), (13, -52), (18, -42), (24, -6), (28, 0)],
        "ts": [(5, 0.10), (8, 0.48), (10, 0.75), (12, 0.68), (15, 0.40), (20, 0.10), (25, 0)],
        "fold": [(6, 0), (10, -0.10), (14, -0.16), (19, -0.08), (28, 0)],
        "wW": [(5, -2), (10, 5), (14, 10), (19, 5), (27, 3), (34, 0)], "wF": [(6, 0), (10, 6), (14, 15), (20, 6), (27, 3), (35, 0)],
        "wH": [(8, 0), (15, 8), (22, 2), (28, 2), (36, 0)], "wT": [(8, -3), (15, 7), (23, 0), (34, 3), (41, 0)],
        "wL": [(8, 0), (13, 3), (22, 0.5), (30, 0)],
        "tl": [(5, 3), (13, -3), (21, 1), (31, 0), (35, 2.0), (40, 0)], "tlw": [(5, -10), (11, 14), (17, 8), (25, -3), (32, 0)]}

    ATTACK3 = {   # the heavy one: rears right up onto the hind legs with both foreclaws spread high, crashes down on both far ahead, deep squash,
        # then walks the paws home one at a time (right f16-24, left f21-29)
        "hy": [(6, 0.22), (7, 0.18), (10, -0.52), (13, -0.62), (17, -0.58), (26, -0.20), (33, 0.02), (39, 0.0)],
        "hz": [(3, -0.05), (6, 0.08), (8, 0.06), (10, -0.05), (13, -0.075), (17, -0.07), (25, -0.03), (32, 0.01), (38, 0.0)],
        "hp": [(3, -9), (6, -36), (7, -34), (10, 1), (13, 0), (17, 0), (26, 0), (33, 0.3), (39, 0)],
        "hw": [(6, 2), (13, -1.5), (25, 0.5), (34, 0)],
        "sp": [(6, -6), (10, 2), (13, 4), (18, 3), (27, 0.5), (34, 0)], "cp": [(6, -9), (10, 2), (13, 3), (18, 2), (27, 0.3), (34, 0)],
        "nk": [(6, 20), (10, -8), (13, -17), (18, -11), (27, -1), (34, 0)], "hdp": [(6, 8), (10, 10), (13, 14), (20, 5), (30, 0)],
        "ax": [(6, -0.22), (8, -0.10), (10, 0.05), (16, 0.05), (24, 0)], "ay": [(6, -0.12), (8, -0.55), (10, -0.92), (16, -0.92), (24, 0)],
        "az": [(3, 0.45), (6, 1.50), (7, 1.50), (9, 0.60), (10, 0), (16, 0), (20, 0.16), (24, 0)],
        "ab": [(4, -35), (6, -55), (8, -20), (9, 5), (10, 0), (16, 0), (20, 10), (24, 0)], "as": [(6, 0.25), (9, 0.35), (10, 0.18), (13, 0.0), (21, 0)],
        "bx": [(6, 0.22), (8, 0.10), (10, -0.05), (21, -0.05), (29, 0)], "by": [(6, -0.12), (8, -0.55), (10, -0.92), (21, -0.92), (29, 0)],
        "bz": [(3, 0.45), (6, 1.50), (7, 1.50), (9, 0.60), (10, 0), (21, 0), (25, 0.16), (29, 0)],
        "bb": [(4, -35), (6, -55), (8, -20), (9, 5), (10, 0), (21, 0), (25, 10), (29, 0)], "bs": [(6, 0.25), (9, 0.35), (10, 0.18), (13, 0.0), (25, 0)],
        "fold": [(4, 0), (7, -0.24), (10, -0.22), (13, -0.16), (20, -0.05), (28, -0.01), (34, 0)],
        "wW": [(6, 10), (9, 12), (12, 3), (16, 7), (24, 2), (30, 3), (37, 0)], "wF": [(7, 24), (10, 12), (13, 5), (17, 10), (25, 2), (31, 3), (38, 0)],
        "wH": [(7, 14), (10, 8), (13, 3), (18, 6), (26, 2), (32, 2.5), (39, 0)], "wT": [(7, 9), (12, -4), (18, 5), (28, 0), (35, 2), (41, 0)],
        "tl": [(6, 6), (10, -4), (14, 9), (22, 1), (32, 0), (35, 2), (40, 0)]}

    # pass 9 (2026-12-22, yolowen: "the champion still defaults to its idle animation between autoattacks"): no swing goes home. Each one follows through into the
    # coil for the other claw: LOAD2 = where attack1 ends and attack2 begins (body still wrung left, left claw cocked), LOAD1 the other way round, LOW = the
    # squared-up crouch before / after the heavy one and in `stance`. Wings ride half open in all three, so it never looks like the folded idle.
    _OPEN = {"fold": -0.34, "wW": 9.0, "wF": 7.0, "wH": 4.0, "wT": 4.0}
    LOAD2 = dict(_OPEN, hy=0.05, hz=-0.06, hx=0.05, hp=3.0, hw=13.0, sw=7.0, cw=14.0, cr=4.0, cp=2.0, nk=6.0, hdp=6.0, hdr=-6.0, tlw=-9.0)
    PAW2 = dict(x=0.34, y=-0.18, z=0.46, b=-22.0, w=20.0, s=0.16)          # left claw (leg_FR)
    LOAD1 = dict(_OPEN, hy=0.08, hz=0.0, hx=-0.05, hp=-3.0, hr=3.0, hw=-13.0, sw=-7.0, cw=-14.0, cr=10.0, cp=-4.0, nk=-6.0, hdp=5.0, hdr=5.0, tlw=9.0)
    PAW1 = dict(x=-0.36, y=-0.16, z=0.72, b=-36.0, w=-22.0, s=0.16)        # right claw (leg_FL)
    LOW = dict(_OPEN, hy=0.04, hz=-0.09, hp=3.0, cp=-3.0, nk=4.0, hdp=5.0, tl=4.0)
    AIR_LOAD2 = dict(hy=0.05, hz=0.04, hx=0.05, hp=-5.0, hw=9.0, hr=-8.0, cw=8.0, cr=-5.0, cp=-3.0, nk=-3.0, wS=4.0)
    AIR_PAW2 = dict(x=0.28, y=0.08, z=0.30, b=-18.0, w=16.0, s=0.12)
    AIR_LOAD1 = dict(hy=0.06, hz=0.05, hp=-7.0, hw=-8.0, hr=6.0, cw=-8.0, cr=6.0, cp=-4.0, nk=-4.0, wS=5.0)
    AIR_PAW1 = dict(x=-0.22, y=0.10, z=0.42, b=-26.0, w=-12.0, s=0.12)

    def table(self, name):
        """channel table of an attack, chained: starts on its own load, ends on the load of whatever swing comes next"""
        c = self.__dict__.setdefault("_tables", {})
        if name not in c:
            j = lambda body, paw, p: dict(body, **{p + a: v for a, v in paw.items()}); N = CLIPS[name]
            c[name] = {"attack1": lambda: chained(self.ATTACK1, j(self.LOAD1, self.PAW1, "t"), j(self.LOAD2, self.PAW2, "o"), N, 17, 28),
                       "attack2": lambda: chained(self.ATTACK2, j(self.LOAD2, self.PAW2, "t"), j(self.LOAD1, self.PAW1, "o"), N, 17, 28),
                       "attack3": lambda: chained(self.ATTACK3, self.LOW, self.LOW, N, 18, 31),
                       "attack_air1": lambda: chained(self.ATTACK_AIR1, j(self.AIR_LOAD1, self.AIR_PAW1, "t"), j(self.AIR_LOAD2, self.AIR_PAW2, "o"), N, 12, 21),
                       "attack_air2": lambda: chained(self.ATTACK_AIR2, j(self.AIR_LOAD2, self.AIR_PAW2, "t"), j(self.AIR_LOAD1, self.AIR_PAW1, "o"), N, 12, 21),
                       "stance": lambda: {ch: [(1, v), (N, v)] for ch, v in self.LOW.items()}}[name]()
        return c[name]

    def stance(self, f):
        """combat stance LOOP (pass 9): the low, wings-half-open crouch held for a few seconds after a fight; breathes, sways its weight, tail lashing slowly"""
        P = self._atk_ground("stance", f, {}); a = math.sin(TAU * (f - 1) / 60.0); b = math.sin(2 * TAU * (f - 1) / 60.0)
        P.add("hips", 0, 1.6 * a, 1.8 * a); P.W["phiW"] += 2.0 * b; P.W["phiF"] += 2.0 * math.sin(2 * TAU * (f - 1) / 60.0 - 0.6) + 2.0 * math.sin(0.6)
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, 1.5 * (1 + i) * (math.sin(TAU * (f - 1) / 60.0 - 0.5 * i) + math.sin(0.5 * i)))
        for leg, (x, y, yaw) in READY_FEET.items(): self.paw_plant(P, leg, x, y, yaw)
        return P

    def attack1(self, f):
        """basic attack 1 — RIGHT foreclaw chop, high-outside to low-inside. f1-5 coil back/up, f6-10 lunge + slash (HIT f10), f10-13 overshoot,
        f13-28 follow-through / recoil / paw home, f28-45 alive in the ready stance"""
        return self._atk_ground("attack1", f, {"FL": "t"})

    def attack2(self, f):
        """basic attack 2 — LEFT foreclaw rising cross (not a mirror of attack1): crouch and load low-outside, scoop forward and up across the
        front (HIT f10), body rises and twists the other way, neck retracts clear of the claw; the 'two' of a one-two"""
        return self._atk_ground("attack2", f, {"FR": "t"})

    def attack3(self, f):
        """basic attack 3 — the heavy two-claw pounce: rear up f1-6 (head stays locked on the target), slam both foreclaws down f6-10 (HIT f10),
        deep squash to f13-16, slow recovery walking the paws home, back in ready by f34 and alive to f45"""
        return self._atk_ground("attack3", f, {"FL": "a", "FR": "b"})

    # ---- air attacks: the fly loop keeps beating (one beat per clip, down-stroke bottoms out 2 frames after the hit) ----
    FLY_HEAD = 5.0                                  # head pitch in fly_ready (nose down: looking at the target below), never up
    FLY_TALON = (0.03, -0.56, -0.50, -12.0, -4.0)   # cocked fore talon: toe offset from its shoulder joint (x inward, y, z world axes), paw pitch, yaw

    def _fly_base(self, u):
        P = self._fly5(u); P.S = (1.0, 1.0, 1.0); P.add("hips", -8.0)       # nose-up about the hips: talons come forward under the chest
        return P

    def _talon(self, P, leg, dx=0.0, dy=0.0, dz=0.0, b=0.0, w=0.0):
        m = 1.0 if leg == "FL" else -1.0; ox, oy, oz, ob, ow = self.FLY_TALON
        Hp = self.fk_point(P, CHAIN["F"], self.G[leg]["H"])
        self.leg_ik3(P, leg, (Hp.x + m * ox + dx, Hp.y + oy + dy, Hp.z + oz + dz), ob + b, m * ow + w)

    def fly_ready(self):
        """airborne combat stance: fly-loop frame 1 (top of the stroke, hover height) pitched nose-up, head locked down on the target, fore talons
        cocked forward instead of trailing; frame 1 AND last frame of attack_air1/2"""
        P = self._fly_base(0.0); self.aim_head(P, self.FLY_HEAD)
        for leg in ("FL", "FR"): self._talon(P, leg)
        return P

    def _atk_air(self, name, f, strike):
        """assemble one air attack frame: the fly loop at phase (f-1)/(N-1) (wings, bob, tail wave, trailing hind legs) + channel offsets + overlap;
        the striking talon follows channels t* (toe offset in world axes from the cocked spot, which rides on the shoulder), the other one o*"""
        N = CLIPS[name]; tab = self.table(name)
        k = lambda ch: K(tab, ch, f, N); L = self._lags(name, tab, N); i = f - 1
        P = self._fly_base((f - 1) / (N - 1.0))
        P.hips = (P.hips[0] + k("hx"), P.hips[1] + k("hy"), P.hips[2] + k("hz"))
        P.add("hips", k("hp"), k("hr"), k("hw")); P.add("spine", k("sp"), 0, k("sw")); P.add("chest", k("cp"), k("cr"), k("cw"))
        nk = k("nk"); P.add("neck", 0.6 * nk); P.add("neck_1", 0.4 * nk)
        self.aim_head(P, self.FLY_HEAD + k("hdp"), k("hdw"), k("hdr"))
        self._overlap(P, L, i, k, level=False)
        for leg in ("HL", "HR"):                                              # trailing hind legs swing with the body's pitch and lunge
            P.add(LEGS[leg][0], 0.6 * L["tp1"][i] - 40.0 * L["ty1"][i]); P.add(LEGS[leg][2], 0.5 * L["tp3"][i] - 30.0 * L["ty3"][i])
        for leg in ("FL", "FR"):
            p = strike.get(leg, "o"); P.LS[leg] = 1.0 + k(p + "s")
            self._talon(P, leg, k(p + "x"), k(p + "y"), k(p + "z"), k(p + "b"), k(p + "w"))
        return P

    ATTACK_AIR1 = {   # RIGHT fore talon (leg_FL): body rears and twists, then swoops nose-down behind a long overhand rake
        "hy": [(3, 0.12), (7, -0.36), (9, -0.42), (12, -0.36), (18, -0.08), (23, 0.015), (26, 0.0)],
        "hz": [(3, 0.12), (7, -0.12), (9, -0.18), (12, -0.15), (18, -0.02), (23, 0.02), (26, 0.0)],
        "hp": [(3, -13), (7, 17), (9, 21), (12, 18), (18, 4), (23, -1.5), (26, 0)],
        "hw": [(3, -11), (7, 10), (9, 14), (12, 12), (19, 2), (24, 0)], "hr": [(3, 9), (7, -10), (9, -14), (12, -12), (19, -2), (24, 0)],
        "cp": [(3, -7), (7, 7), (9, 9), (13, 6), (20, 0)], "cw": [(3, -13), (7, 13), (9, 17), (12, 14), (19, 2), (24, 0)],
        "cr": [(3, 9), (7, -9), (9, -11), (13, -8), (20, -1), (24, 0)],
        "nk": [(3, -8), (7, 8), (9, 10), (13, 7), (20, 0)], "hdp": [(3, 2), (7, 9), (10, 11), (18, 3), (25, 0)],
        "tx": [(3, -0.34), (5, -0.30), (7, 0.18), (9, 0.55), (12, 0.60), (17, 0.22), (22, 0)],
        "ty": [(3, 0.22), (5, -0.30), (7, -0.90), (9, -0.70), (12, -0.20), (17, 0.08), (22, 0)],
        "tz": [(3, 0.75), (5, 1.05), (7, 0.80), (9, 0.15), (12, -0.30), (17, -0.16), (22, 0)],
        "tb": [(3, -45), (5, -25), (7, 35), (9, 60), (14, 30), (22, 0)], "tw": [(3, -20), (7, 20), (9, 38), (14, 20), (22, 0)],
        "ts": [(3, 0.20), (5, 0.50), (7, 0.75), (9, 0.60), (14, 0.12), (20, 0)],
        "wS": [(3, 8), (7, -8), (10, -12), (16, -2), (22, 0)],
        "oy": [(4, 0.10), (7, 0.24), (10, 0.26), (17, 0.06), (23, 0)], "oz": [(7, 0.12), (10, 0.14), (17, 0.03), (23, 0)],
        "ob": [(7, 15), (10, 18), (18, 4), (24, 0)]}

    ATTACK_AIR2 = {   # LEFT fore talon (leg_FR) cross rake: banks out to the left, then rolls hard through a flat slash to the far right
        "hy": [(3, 0.09), (7, -0.30), (9, -0.36), (12, -0.30), (18, -0.07), (23, 0.012), (26, 0.0)],
        "hz": [(3, 0.08), (7, -0.06), (9, -0.10), (12, -0.08), (18, -0.01), (23, 0.015), (26, 0.0)],
        "hx": [(3, 0.09), (7, -0.12), (9, -0.18), (12, -0.15), (19, -0.02), (24, 0.0)],
        "hp": [(3, -8), (7, 9), (9, 11), (12, 9), (18, 2), (23, -1), (26, 0)],
        "hw": [(3, 14), (7, -14), (9, -20), (12, -17), (19, -3), (24, 0)], "hr": [(3, -13), (7, 15), (9, 21), (12, 18), (19, 3), (24, 0)],
        "cp": [(3, -4), (7, 4), (9, 5), (13, 3), (20, 0)], "cw": [(3, 13), (7, -14), (9, -18), (12, -15), (19, -2), (24, 0)],
        "cr": [(3, -8), (7, 10), (9, 13), (13, 9), (20, 1), (24, 0)],
        "nk": [(3, -5), (7, 6), (9, 7), (13, 5), (20, 0)], "hdp": [(3, 2), (7, 7), (10, 9), (18, 3), (25, 0)],
        "tx": [(3, 0.46), (5, 0.40), (7, -0.28), (9, -0.72), (12, -0.76), (17, -0.28), (22, 0)],
        "ty": [(3, 0.18), (5, -0.30), (7, -0.88), (9, -0.72), (12, -0.25), (17, 0.05), (22, 0)],
        "tz": [(3, 0.50), (5, 0.65), (7, 0.62), (9, 0.45), (12, 0.15), (17, -0.02), (22, 0)],
        "tb": [(3, -30), (7, 25), (9, 40), (14, 20), (22, 0)], "tw": [(3, 28), (7, -32), (9, -52), (14, -26), (22, 0)],
        "ts": [(3, 0.20), (5, 0.50), (7, 0.75), (9, 0.60), (14, 0.12), (20, 0)],
        "wS": [(3, 6), (7, -5), (10, -8), (16, -1), (22, 0)],
        "oy": [(4, 0.10), (7, 0.22), (10, 0.24), (17, 0.06), (23, 0)], "oz": [(7, 0.10), (10, 0.12), (17, 0.03), (23, 0)],
        "ob": [(7, 12), (10, 15), (18, 4), (24, 0)]}

    def attack_air1(self, f):
        """flying attack 1 — RIGHT fore talon rake, down and forward: cock up/back f1-3, rake on the down-stroke (HIT f7), carry through under the
        chest f7-14, recover with the up-stroke, glide back into fly_ready"""
        return self._atk_air("attack_air1", f, {"FL": "t"})

    def attack_air2(self, f):
        """flying attack 2 — LEFT fore talon CROSS rake: cocked out to the left, slashes diagonally across to the right (HIT f7) with a banked,
        yawing body; a different arc from attack_air1"""
        return self._atk_air("attack_air2", f, {"FR": "t"})

    # ================= pass 8 (2026-12-22): Q MANTLE and E FEATHER FAN, built pose to pose =================
    @staticmethod
    def through(f, keys):
        """pose at frame f through [(frame, Pose)], every channel eased by pch (flat at extremes, no overshoot)"""
        P = Pose(); val = lambda get: pch(f, [(k, get(q)) for k, q in keys]); z = (0.0, 0.0, 0.0)
        for b in set().union(*[set(q) for _, q in keys]): P[b] = tuple(val(lambda q: q.get(b, z)[i]) for i in range(3))
        P.hips = tuple(val(lambda q: q.hips[i]) for i in range(3)); P.S = tuple(val(lambda q: q.S[i]) for i in range(3)); P.WS = val(lambda q: q.WS)
        P.LS = {l: val(lambda q: q.LS[l]) for l in LEGS}; P.W = {k: val(lambda q: q.W[k]) for k in P.W}
        return P

    def _body(self, hips, pitch, S=(1, 1, 1), roll=0.0, spine=0.0, chest=0.0, neck=0.0, neck1=0.0, head=8.0, headroll=0.0, tail=(0,) * 5, tailyaw=(0,) * 5, crest=0.0,
              wing=(0, 0, 0), phi=(0, 0, 0), twist=0.0, fold=0.0, ws=1.0):
        """a key pose without legs. wing = (pitch, roll, sweep) of wing_L, sweep + = forward; phi = (whole wing, forewing, hindwing) tip lift"""
        P = Pose(); P.hips = hips; P.S = S; P["hips"] = (pitch, roll, 0); P["spine"] = (spine, 0, 0); P["chest"] = (chest, 0, 0); P["neck"] = (neck, 0, 0); P["neck_1"] = (neck1, 0, 0)
        self.aim_head(P, head, 0, headroll); P["wing_L"] = wing; P["wing_R"] = mir(wing); P.WS = ws
        P.W.update(fold=fold, phiW=phi[0], phiF=phi[1], phiH=phi[2], twist=twist)
        for tn, e, z in zip(TAIL, tail, tailyaw): P[tn] = (e, 0, z)
        P["crest_L"] = (crest, 0, 0); P["crest_R"] = (crest, 0, 0)
        return P

    def _limbs(self, P, fore, hind, stretch=1.0):
        """free limbs: (upper, knee, paw) world deltas for the _L side, mirrored to the other"""
        for leg, bs in LEGS.items():
            for b, e in zip(bs, fore if leg[0] == "F" else hind): P[b] = e if leg[1] == "L" else mir(e)
            if leg[0] == "F": P.LS[leg] = stretch
        return P

    GRIP = {"FL": (-0.74, -1.42, 24.0), "FR": (0.74, -1.42, -24.0), "HL": (-0.68, 0.86, -14.0), "HR": (0.68, 0.86, 14.0)}     # claws clamp the prey from both sides (it stands 1.5 m ahead)

    def _grip(self, P, w=1.0, lift=0.0):
        """all four paws on the ground: w 1 = clamped on the prey, 0 = the idle stance; lift = step height on the way"""
        for leg, (x, y, yaw) in self.GRIP.items():
            t = self.G[leg]["toe"]; self.paw_at(P, leg, t.x + (x - t.x) * w, t.y + (y - t.y) * w, lift if leg[0] == "F" else 0.5 * lift, 10.0 * w if leg[0] == "F" else 0.0, yaw * w)
        return P

    def _tent(self, k):
        """the owl over its kill. k 0 = the frame of the hit, 1 = driven all the way down, 2 = held, wings pressing"""
        # wing pitch about -46: the faces turn up to the game camera (behind and above). Pitched forward like a real mantling owl they go edge-on and vanish
        P = self._body((0, (-0.16, -0.20, -0.16)[k], (0.26, 0.10, 0.15)[k]), (12, 9, 11)[k], ((1.0, 1.05, 1.0), (1.10, 1.03, 0.92), (1.05, 1.01, 0.97))[k], spine=5, chest=(-2, 2, -2)[k], neck=(0, 8, 4)[k], neck1=(6, 14, 12)[k],
                       head=(20, 26, 18)[k], headroll=(0, 0, 9)[k], tail=((4, 6, 8, 8, 6), (16, 20, 18, 12, 6), (12, 14, 10, 6, 0))[k], tailyaw=((0,) * 5, (0,) * 5, (5, 7, 9, 10, 10))[k], crest=(-14, 10, 16)[k],
                       wing=((-38, 0, 10), (-46, 0, 22), (-44, 0, 30))[k], phi=((-2, -10, -4), (-5, -32, -18), (-4, -26, -14))[k], twist=(6, 0, 0)[k], ws=(1.42, 1.46, 1.36)[k])
        for l in ("FL", "FR"): P.LS[l] = (1.40, 1.36, 1.34)[k]
        return self._grip(P)

    def _pounce(self, f, P0, air):
        """Q beat 1, 7 intervals = the 0.225 s to the hit. f2 coil (ground) or fold-up (air), f4-5 over the prey: reared, wings hauled up and back to full span,
        both oversized claws cocked; f6-8 everything comes down at once"""
        N = CLIPS["pounce"]
        if f <= 1: return P0
        if f >= N: return self._tent(0)
        coil = self._body((0, 0.16, 0.22 if air else -0.16), 2 if air else 10, (1.06, 0.94, 0.94), neck=-4, head=8, tail=(8, 10, 12, 12, 10), crest=-14, wing=(-22, 0, -8), phi=(6, 16, 8), twist=-8, fold=0.0 if air else 0.35, ws=1.06)
        top = self._body((0, 0.10, 0.95), -46, (0.95, 0.98, 1.10), spine=-8, chest=-12, neck=16, neck1=10, head=20, tail=(-6, 2, 10, 16, 18), crest=8, wing=(-6, 0, -16), phi=(8, 26, 14), twist=-10, ws=1.32)
        self._limbs(top, ((-62, 46, 0), (-40, 0, 0), (-30, 0, 0)), ((46, 14, 0), (26, 0, 0), (44, 0, 0)), 1.60)
        fall = self._body((0, -0.10, 0.62), -10, (0.96, 1.08, 1.0), spine=0, chest=-4, neck=8, neck1=6, head=24, tail=(2, 6, 10, 14, 14), crest=-12, wing=(-20, 0, 2), phi=(4, 14, 8), twist=8, ws=1.40)
        self._limbs(fall, ((-58, 26, 0), (-14, 0, 0), (-12, 0, 0)), ((40, 10, 0), (20, 0, 0), (30, 0, 0)), 1.60)
        if air: self._limbs(coil, ((20, 10, 0), (20, 0, 0), (20, 0, 0)), ((56, 0, 0), (30, 0, 0), (60, 0, 0)))
        else: self._grip(coil, 0.0)
        return self.through(f, [(1, P0), (2, coil), (4.6, top), (6.4, fall), (N, self._tent(0))])

    def pounce(self, f): return self._pounce(f, self.idle(0.0), False)
    def pounce_air(self, f): return self._pounce(f, self._fly5(0.0), True)

    def mantle(self, f):
        """Q beat 2, ground: f1 the hit, f3 driven down, f4-12 the tent holds (0.25 s of it is the rules' pin), f12-25 one shake and back to idle"""
        N = CLIPS["mantle"]; Pi = self.idle(0.0)
        if f >= N: return Pi
        rise = self._body((0, 0.02, 0.05), 2, (0.98, 1.0, 1.03), chest=-6, neck=4, neck1=2, head=6, tail=(10, 10, 8, 6, 4), crest=6, wing=(-4, 0, -4), phi=(8, 16, 8), twist=-6, fold=0.35, ws=1.08); self._grip(rise, 0.25)
        P = self.through(f, [(1, self._tent(0)), (3, self._tent(1)), (6, self._tent(2)), (12, self._tent(2)), (17, rise), (N, Pi)])
        w = 1 - seg(f, 12, 20); return self._grip(P, w, 0.16 * bump(f, 12, 16, 20))

    def mantle_air(self, f):
        """Q beat 2 while flying: the same hit and hold, then a full wing beat throws Kit back into the air (fly f1)"""
        N = CLIPS["mantle_air"]; Pf = self._fly5(0.0)
        if f >= N: return Pf
        up = self._body((0, 0.06, 0.02), -12, (1.03, 0.98, 0.98), spine=-4, chest=-8, neck=8, neck1=6, head=10, tail=(12, 12, 10, 6, 2), crest=6, wing=(-6, 0, -6), phi=(8, 30, 16), twist=-10, ws=1.22); self._grip(up, 0.6)
        beat = self._body((0, 0, 0.62), -16, (0.97, 1.0, 1.08), spine=-5, chest=-6, neck=6, neck1=2, head=8, tail=(-6, -4, 0, 6, 10), crest=-14, wing=(4, 0, 4), phi=(-4, -34, -20), twist=12, ws=1.14)
        self._limbs(beat, ((30, 8, 0), (30, 0, 0), (40, 0, 0)), ((56, 0, 0), (22, 0, 0), (60, 0, 0)))
        P = self.through(f, [(1, self._tent(0)), (3, self._tent(1)), (5, self._tent(2)), (8, self._tent(2)), (11, up), (15, beat), (N, Pf)])
        return self._grip(P) if f <= 8 else P

    def _fan(self, f, P0, air):
        """E: the feathers leave on frame 1, so there is no slow wind-up: f3 springs up with the wings hauled back wide, f5 both wings whip forward (the tips pass
        as the feathers do), f6-9 hangs there banked, then down (ground) or one beat (air) back to where it began"""
        N = CLIPS["fan"]
        if f <= 1 or f >= N: return P0
        haul = self._body((0, 0.14, 0.60 if air else 0.34), -30, (0.98, 0.97, 1.07), roll=-8, spine=-8, chest=-10, neck=14, neck1=8, head=8, tail=(-4, 0, 6, 10, 12), crest=8, wing=(-8, 0, -24), phi=(8, 22, 12), twist=-12, ws=1.22)
        self._limbs(haul, ((-30, 34, 0), (-30, 0, 0), (-24, 0, 0)), ((40, 8, 0), (30, 0, 0), (44, 0, 0)), 1.15)
        whip = self._body((0, -0.24, 0.92 if air else 0.74), 2, (1.02, 1.07, 0.95), roll=14, spine=4, chest=8, neck=4, neck1=6, head=12, headroll=8, tail=(16, 14, 10, 4, 0), tailyaw=(-8, -14, -18, -18, -14), crest=-16, wing=(18, 0, 54), phi=(2, 4, 2), twist=16, ws=1.38)
        self._limbs(whip, ((-34, 40, 0), (-26, 0, 0), (-20, 0, 0)), ((58, 12, 0), (28, 0, 0), (56, 0, 0)), 1.30)
        hang = self._body((0, -0.16, 0.98 if air else 0.78), -6, (1.0, 1.02, 1.0), roll=12, chest=2, neck=8, neck1=6, head=12, headroll=9, tail=(10, 12, 12, 8, 4), tailyaw=(-6, -10, -14, -16, -14), crest=2, wing=(12, 0, 46), phi=(0, -2, -4), twist=10, ws=1.30)
        self._limbs(hang, ((-30, 38, 0), (-30, 0, 0), (-24, 0, 0)), ((50, 10, 0), (34, 0, 0), (50, 0, 0)), 1.22)
        if air:
            beat = self._body((0, 0, 0.52), -6, (0.98, 1.0, 1.04), chest=-4, neck=2, head=6, tail=(-2, 0, 4, 6, 6), crest=-12, wing=(2, 0, 6), phi=(-2, -28, -16), twist=10, ws=1.10); self.fly_legs(beat, 0.9)
            return self.through(f, [(1, P0), (3, haul), (5, whip), (9, hang), (14, beat), (N, P0)])
        land = self._body((0, 0.0, -0.12), 4, (1.05, 1.02, 0.94), chest=2, neck=6, neck1=4, head=8, tail=(12, 12, 8, 4, 0), crest=8, wing=(-4, 0, 2), phi=(6, 10, 6), twist=0, fold=0.35, ws=1.08); self._grip(land, 0.0)
        P = self.through(f, [(1, P0), (3, haul), (5, whip), (8, hang), (13, land), (N, P0)])
        return self._grip(P, 0.0) if f >= 13 else P

    def fan(self, f): return self._fan(f, self.idle(0.0), False)
    def fan_air(self, f): return self._fan(f, self._fly5(0.0), True)

    # ================= pass 10 (2026-12-22): MOVEMENT. walk, hover (fly), forward flight (fly_move), land, halt =================
    @staticmethod
    def around(t, keys):
        """pose at phase t of a loop through [(phase, Pose)], smooth through every key (Catmull-Rom), closes on itself"""
        P = Pose(); z = (0.0, 0.0, 0.0); val = lambda get: crom(t, [(k, get(q)) for k, q in keys], True)
        for b in set().union(*[set(q) for _, q in keys]): P[b] = tuple(val(lambda q: q.get(b, z)[i]) for i in range(3))
        P.hips = tuple(val(lambda q: q.hips[i]) for i in range(3)); P.S = tuple(val(lambda q: q.S[i]) for i in range(3)); P.WS = val(lambda q: q.WS)
        P.LS = {l: val(lambda q: q.LS[l]) for l in LEGS}; P.W = {k: val(lambda q: q.W[k]) for k in P.W}
        return P

    CALM = 0.25               # pass 11 (yolowen: the stretching read "goofy and unserious"): share of the drawn squash/stretch that is kept. The weight is in the POSE
    def _grave(self, *a, **k):
        """_body for movement: same pose, the body all but keeps its size, wings grow half as much"""
        P = self._body(*a, **k); P.S = tuple(1.0 + (x - 1.0) * self.CALM for x in P.S); P.WS = 1.0 + (P.WS - 1.0) * 0.5
        return P

    def reach_paw(self, P, leg, x, y, dz=0.0, beta=0.0, yaw=0.0, most=1.30):
        """paw_at, but a leg that is too short stretches (up to `most`) before the heel comes up: squash and stretch, and no popping heels"""
        base = P.LS[leg]
        def ok(k):
            P.LS[leg] = k; c = PAW_PIVOT - self._rot((beta, 0.0, yaw)) @ PAW_PIVOT
            return self.leg_ik3(P, leg, (x + c.x, y + c.y, PLANT_Z + dz + max(0.0, c.z)), beta, yaw, 0.0, stretch=0.99)
        if dz > 0.0:                                        # airborne: never fold the leg past 54 % of its length, or it flips over at the joint
            g = self.G[leg]; H = self.fk_point(P, CHAIN[leg[0]], g["H"]); need = 0.54 * (g["L1"] + g["L2"]) * base; flat = abs(y - H.y)
            dz = max(0.0, min(dz, H.z - PLANT_Z - math.sqrt(max(need * need - flat * flat, 0.0))))
        if ok(base): return
        lo, hi = base, max(base, most)
        if ok(hi):
            for _ in range(14):
                m = 0.5 * (lo + hi)
                if ok(m): hi = m
                else: lo = m
        ok(hi)

    def leg_mix(self, P, leg, free, w):
        """blend one leg from the pose in `free` (w 0) to the one already in P (w 1)"""
        for b in LEGS[leg]:
            qa, qb = (self._rot(q.get(b, (0.0, 0.0, 0.0))).to_quaternion() for q in (free, P)); P[b] = self._deg(qa.slerp(qb, w).to_matrix())
        P.LS[leg] = free.LS[leg] + (P.LS[leg] - free.LS[leg]) * w

    # one bound = 20 f = 0.667 s = 3.83 m at NOMINAL speed; the loop is two bounds, swinging to one side and then the other
    STRIDE = 5.75 * 20 / 30.0
    G_START = {"HL": (0.0, 0.545), "HR": (0.045, 0.5), "FL": (0.31, 0.79), "FR": (0.29, 0.81)}     # touch-downs in the two-bound loop; the leading paw changes sides
    G_REACH = {"H": (0.30, 0.30), "F": (0.18, 0.47)}                                                   # paw ahead of / behind its rest spot while planted
    G_SWING = {"H": ([(0, 0.30), (0.22, 0.78), (0.5, 0.50), (0.8, -0.22), (1.0, -0.30)], [(0, 0.0), (0.22, 0.26), (0.5, 0.34), (0.8, 0.20), (1.0, 0.0)], [(0, 58), (0.22, 82), (0.5, 50), (0.8, 4), (1.0, 0)]),
               "F": ([(0, 0.47), (0.22, 0.42), (0.5, -0.10), (0.78, -0.62), (1.0, -0.18)], [(0, 0.0), (0.22, 0.28), (0.5, 0.36), (0.78, 0.30), (1.0, 0.0)], [(0, 58), (0.22, 62), (0.5, 20), (0.78, -14), (1.0, 0)])}

    def walk(self, t):
        """low, heavy lope: gather, drive off the hind legs, reach, catch, roll through. The spine and shoulders do the work; the body keeps its size and the
        wings stay folded, only lifting a little off the back as Kit floats, so the profile stays narrow"""
        b = self._grave
        bound = [(0.03, b((0, 0.05, -0.12), -4, (1.08, 0.88, 0.97), spine=8, chest=5, neck=12, neck1=6, head=9, tail=(5, 7, 7, 5, 3), crest=-6, wing=(-2, 0, 0), phi=(1, 1, 1), fold=0.98)),
                 (0.20, b((0, -0.07, 0.02), -9, (0.94, 1.12, 0.97), spine=-4, chest=-5, neck=16, neck1=8, head=9, tail=(-4, -3, -1, 1, 3), crest=-14, wing=(-2, 0, -3), phi=(0, -1, 0), fold=1.0)),
                 (0.42, b((0, -0.06, 0.18), -2, (0.96, 1.08, 1.0), spine=-4, chest=-4, neck=14, neck1=6, head=10, tail=(-6, -5, -3, 0, 2), crest=-12, wing=(-5, 0, 0), phi=(4, 5, 3), fold=0.93)),
                 (0.60, b((0, 0.0, 0.06), 6, spine=1, chest=1, neck=7, neck1=4, head=10, tail=(1, 3, 5, 5, 4), crest=-4, wing=(-4, 0, 0), phi=(4, 6, 3), fold=0.94)),
                 (0.72, b((0, 0.03, -0.03), 5, (1.08, 0.92, 0.95), spine=5, chest=3, neck=8, neck1=5, head=11, tail=(7, 9, 8, 5, 3), crest=0, wing=(-2, 0, 0), phi=(1, 0, 0), fold=0.98)),
                 (0.88, b((0, 0.05, 0.0), 0, (1.03, 0.94, 1.0), spine=11, chest=7, neck=7, neck1=4, head=9, tail=(7, 9, 8, 6, 3), crest=-3, wing=(-1, 0, 0), phi=(0, 0, 0), fold=1.0))]
        P = self.around((2 * t) % 1.0, bound); P.sq = True; a = math.sin(TAU * t); c = math.cos(TAU * t)
        P.hips = (0.04 * a, P.hips[1], P.hips[2]); P.add("hips", 0, 3.5 * a, 3.0 * c); P.add("spine", 0, 0, -2.0 * c); P.add("chest", 0, -1.5 * a, -2.5 * c)
        self.aim_head(P, 9.0)
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, (3 + 1.6 * i) * math.sin(TAU * t - 0.9 - 0.65 * i))
        z = P.hips[2]
        for leg, starts in self.G_START.items():
            g = self.G[leg]; x0, y0 = g["toe"].x * 0.94, g["toe"].y; rf, rb = self.G_REACH[leg[0]]; duty = (rf + rb) / (2 * self.STRIDE)
            since, st = min(((t - q) % 1.0, q) for q in starts); nxt = min((q - st - 1e-9) % 1.0 for q in starts if q != st)
            if since < duty:
                u = since / duty; self.reach_paw(P, leg, x0, y0 - rf + (rf + rb) * u, 0.0, 0.0 if u < 0.5 else 58.0 * ease((u - 0.5) / 0.5), most=1.16)
            else:
                u = (since - duty) / (nxt - duty); ky, kz, kb = self.G_SWING[leg[0]]; k = math.sin(math.pi * u)
                self.reach_paw(P, leg, x0 + P.hips[0] * k, y0 + crom(u, ky), max(0.0, crom(u, kz) * min(1.0, 0.55 + 1.1 * max(0.0, z + 0.2)) + max(0.0, z) * 0.9 * k), crom(u, kb), most=1.16)
        return P

    def _air_legs(self, P, fore, hind, lag=0.0):
        """hanging limbs in the air; `lag` swings them like loose weight, the two sides a little apart"""
        self._limbs(P, fore, hind, 1.03)
        for leg, (u, k, p) in LEGS.items(): m = 1.0 if leg[1] == "L" else 0.6; P.add(u, lag * m); P.add(k, 0.5 * lag * m)
        return P

    def fly(self, t):
        """HOVER, 2 beats of 0.8 s: chest up, talons hanging. The down-stroke scoops forward and throws the body up tall and thin; between beats it sinks, short and wide.
        Wing faces stay pitched toward the camera (about -40), or they go edge-on and vanish"""
        b = self._grave; q = (2 * t) % 1.0
        beat = [(0.00, b((0, 0.02, 0.33), -20, (1.06, 0.97, 0.94), spine=2, chest=-2, neck=12, neck1=8, head=10, tail=(4, 8, 12, 12, 8), crest=-4, wing=(-30, 0, -8), phi=(6, 30, 18), twist=-6, ws=1.16)),
                (0.16, b((0, -0.02, 0.34), -23, (1.02, 1.0, 1.0), spine=-2, chest=-4, neck=14, neck1=8, head=12, tail=(0, 4, 8, 10, 10), crest=-10, wing=(-40, 0, 6), phi=(2, 6, 10), twist=10, ws=1.24)),
                (0.34, b((0, -0.05, 0.47), -27, (0.92, 1.06, 1.10), spine=-5, chest=-7, neck=16, neck1=10, head=14, tail=(-10, -6, 0, 6, 8), crest=-16, wing=(-44, 0, 26), phi=(-3, -26, -14), twist=8, ws=1.26)),
                (0.50, b((0, -0.04, 0.52), -25, (0.95, 1.03, 1.06), spine=-3, chest=-5, neck=14, neck1=9, head=13, tail=(-10, -10, -6, 0, 4), crest=-8, wing=(-34, 0, 16), phi=(-2, -18, -20), twist=-8, ws=1.10)),
                (0.76, b((0, 0.0, 0.42), -21, (1.0, 1.0, 0.99), spine=0, chest=-3, neck=12, neck1=8, head=11, tail=(0, 0, 0, 2, 4), crest=2, wing=(-24, 0, -6), phi=(4, 16, 2), twist=-14, ws=1.06))]
        P = self.around(q, beat); a = math.sin(TAU * t); P.hips = (0.07 * a, P.hips[1], P.hips[2]); P.add("hips", 0, 5.0 * a, 3.0 * a); P.add("chest", 0, -2.5 * a, 0); self.aim_head(P, 11.0, 7.0 * math.sin(TAU * t - 0.6), 0)
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, (4 + 2.5 * i) * math.sin(TAU * t - 0.5 - 0.6 * i))
        return self._air_legs(P, ((-8, 14, 0), (-34, 0, 0), (20, 0, 0)), ((34, 8, 0), (22, 0, 0), (44, 0, 0)), 8.0 * math.sin(TAU * (q - 0.52)))

    def fly_move(self, t):
        """FORWARD FLIGHT, 1.2 s: two hauling beats that surge the whole body ahead, then a long glide, stretched thin with the wings thrown wide"""
        b = self._grave
        P = self.around(t, [
            (0.00, b((0, 0.10, 0.34), -3, (1.07, 0.92, 1.0), spine=5, chest=0, neck=6, neck1=4, head=8, tail=(6, 8, 8, 6, 4), crest=-6, wing=(-40, 0, 6), phi=(4, 22, 14), twist=-4, ws=1.22)),
            (0.15, b((0, -0.14, 0.50), 6, (0.93, 1.13, 0.97), spine=-3, chest=-4, neck=8, neck1=4, head=9, tail=(-6, -2, 2, 6, 6), crest=-18, wing=(-30, 0, 12), phi=(-3, -26, -12), twist=12, ws=1.28)),
            (0.24, b((0, -0.10, 0.52), 4, (0.95, 1.10, 0.98), spine=-2, chest=-3, neck=6, neck1=4, head=9, tail=(-8, -6, -2, 2, 4), crest=-14, wing=(-18, 0, -22), phi=(0, -14, -16), twist=-6, ws=1.06)),
            (0.36, b((0, 0.08, 0.38), -2, (1.06, 0.94, 1.0), spine=4, chest=0, neck=6, neck1=4, head=8, tail=(4, 4, 4, 4, 4), crest=-8, wing=(-40, 0, 4), phi=(4, 20, 12), twist=-6, ws=1.20)),
            (0.51, b((0, -0.18, 0.56), 7, (0.91, 1.17, 0.96), spine=-4, chest=-4, neck=8, neck1=4, head=9, tail=(-8, -4, 0, 4, 6), crest=-20, wing=(-32, 0, 10), phi=(-3, -26, -14), twist=12, ws=1.32)),
            (0.66, b((0, -0.16, 0.58), 5, (0.92, 1.17, 0.96), spine=-4, chest=-4, neck=6, neck1=4, head=9, tail=(-8, -8, -4, 0, 2), crest=-18, wing=(-34, 0, -4), phi=(2, 2, -2), twist=0, ws=1.34)),
            (0.84, b((0, -0.06, 0.46), 2, (0.96, 1.10, 0.98), spine=-2, chest=-3, neck=6, neck1=4, head=9, tail=(-4, -4, -2, 0, 2), crest=-14, wing=(-34, 0, -2), phi=(4, 8, 4), twist=0, ws=1.32))])
        a = math.sin(TAU * t); P.add("hips", 0, 7.0 * math.sin(TAU * (t - 0.42)), 0)                          # tips into the glide
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, (4 + 2.0 * i) * math.sin(TAU * t - 0.6 * i))
        self.aim_head(P, 9.0)
        return self._air_legs(P, ((60, 10, 0), (50, 0, 0), (56, 0, 0)), ((74, 8, 0), (18, 0, 0), (74, 0, 0)), 5.0 * a)

    def land(self, f):
        """f1-5 rears back behind both wings, thrown forward as a brake, talons out; hind paws meet the ground at f8, forepaws at f10; f12 the whole body flattens under
        the wings; f17 springs up tall; f22 a shake settles the feathers; idle f1 at f30"""
        N = CLIPS["land"]; Pi = self.idle(0.0); b = self._grave
        if f >= N: return Pi
        air = self.fly(0.0)
        flare = b((0, 0.16, 0.38), -34, (0.95, 1.0, 1.10), spine=-6, chest=-10, neck=20, neck1=12, head=14, tail=(16, 18, 14, 8, 2), crest=14, wing=(-46, 0, 34), phi=(6, 14, 14), twist=-10, ws=1.38)
        self._limbs(flare, ((-54, 22, 0), (-14, 0, 0), (-16, 0, 0)), ((8, 10, 0), (4, 0, 0), (-8, 0, 0)), 1.04)
        touch = b((0, 0.10, 0.02), -20, (1.02, 0.98, 1.02), spine=-2, chest=-6, neck=16, neck1=10, head=14, tail=(18, 18, 12, 6, 0), crest=12, wing=(-42, 0, 28), phi=(4, 20, 14), twist=-6, ws=1.30)
        flat = b((0, -0.03, -0.10), 1, (1.18, 0.95, 0.82), spine=5, chest=3, neck=12, neck1=8, head=16, tail=(-6, 4, 14, 18, 16), crest=20, wing=(-38, 0, 16), phi=(-4, -26, -14), twist=4, fold=0.10, ws=1.30)
        tall = b((0, 0.02, 0.07), -4, (0.95, 0.98, 1.09), spine=-3, chest=-4, neck=0, neck1=2, head=6, tail=(14, 10, 4, -2, -6), crest=-10, wing=(-20, 0, -4), phi=(8, 18, 10), twist=0, fold=0.45, ws=1.08)
        settle = b((0, 0.0, -0.04), 1, (1.03, 1.0, 0.98), spine=1, chest=0, neck=2, neck1=2, head=6, tail=(4, 6, 6, 4, 2), crest=4, wing=(-4, 0, 0), phi=(3, 4, 2), fold=0.88)
        P = self.through(f, [(1, air), (5, flare), (8, touch), (12, flat), (17, tall), (22, settle), (N, Pi)]); P.sq = True
        w = 0.5 * bump(f, 15, 20, 27) * math.sin(TAU * (f - 15) / 4.5)                                                  # feathers shaken into place
        P.add("hips", 0, 3.5 * w, 0); P.add("chest", 0, -5.0 * w, 0); P.add("wing_L", 0, 7 * w, 0); P.add("wing_R", 0, 7 * w, 0); P.add("tail_3", 0, 0, 14 * w); P.add("tail_4", 0, 0, 18 * w)
        for leg in LEGS:
            t0 = 8 if leg[0] == "H" else 10; w = ease((f - (t0 - 5)) / 5.0) if f < t0 else 1.0
            if f > t0 - 5:
                free = P.copy(); x, y = self.G[leg]["toe"].x, self.G[leg]["toe"].y; k = 1 - seg(f, 18, 26); s = 1.0 if x > 0 else -1.0
                self.reach_paw(P, leg, x + 0.12 * s * k, y + (-0.20 if leg[0] == "F" else 0.10) * k, 0.0, 0.0, (10 if leg[1] == "L" else -10) * k * (1 if leg[0] == "H" else -1))
                if w < 1.0: self.leg_mix(P, leg, free, w)
        return P

    def halt(self, f):
        """end of a run: the paws dig in, the weight rolls forward over them, settles back; wings lift off the back as a brake, then close. Idle f1"""
        N = CLIPS["halt"]; Pi = self.idle(0.0); b = self._grave
        if f >= N: return Pi
        dig = b((0, 0.10, -0.08), -5, (1.05, 0.92, 0.98), spine=5, chest=-2, neck=11, neck1=6, head=9, tail=(8, 12, 12, 8, 4), crest=6, wing=(-16, 0, 6), phi=(5, 10, 6), fold=0.87, ws=1.04)
        over = b((0, -0.11, -0.07), 5, spine=2, chest=3, neck=5, neck1=4, head=11, tail=(13, 13, 10, 5, -1), crest=3, wing=(-14, 0, 5), phi=(4, 5, 3), fold=0.87, ws=1.03)
        back = b((0, 0.025, 0.0), -1, spine=0, chest=-1, neck=2, neck1=2, head=6, tail=(1, 3, 5, 5, 4), crest=-2, wing=(-3, 0, 0), phi=(2, 3, 2), fold=0.94)
        P = self.through(f, [(1, dig), (3, dig), (9, over), (16, back), (N, Pi)]); P.sq = True
        for leg in LEGS:
            x, y = self.G[leg]["toe"].x, self.G[leg]["toe"].y; first = leg in ("FL", "HR"); k = 1 - (seg(f, 9, 15) if first else seg(f, 13, 19))
            self.reach_paw(P, leg, x * (1 + 0.10 * k), y + (-0.18 if leg[0] == "F" else -0.08) * k, 0.07 * (bump(f, 9, 12, 15) if first else bump(f, 13, 16, 19)), 0.0, most=1.16)
        return P

    # ---- standing, arriving, leaving. idle f1 is unchanged on purpose: every approved ground clip starts or ends on it ----
    def idle(self, t):
        """4 s: the whole body swells and settles with each breath; the head snaps round like an owl's, holds, tilts; one shiver runs through the wings"""
        P = self._idle1(t)
        if t <= 0.0 or t >= 1.0: return self._idle1(0.0)
        b = math.sin(TAU * 2 * t); e = min(1.0, t / 0.06, (1.0 - t) / 0.06); key = lambda *k: pch(t, [(0, 0.0)] + list(k) + [(1, 0.0)])
        P.S = (1 + 0.012 * b, 1.0, 1 + 0.010 * b); P.hips = (0.055 * math.sin(TAU * t), 0.0, 0.016 * b - 0.02 * e); P.add("chest", -2.0 * b); P.sq = True
        q = Pose(); yaw = key((0.10, 0), (0.135, 34), (0.40, 34), (0.44, -30), (0.72, -30), (0.755, 0)); roll = key((0.22, 0), (0.255, 20), (0.37, 20), (0.43, 0), (0.56, 0), (0.59, -14), (0.70, -14), (0.75, 0))
        a = {x: P[x] for x in ("neck_2", "head")}; self.aim_head(P, 4.0, yaw, roll)
        for x, v in a.items(): P[x] = tuple(v[i] + (P[x][i] - v[i]) * e for i in range(3))
        P.add("neck", 0, 0, 0.25 * yaw)
        o = key((0.46, 0), (0.54, 1), (0.64, 1), (0.74, 0)); sh = o * math.sin(TAU * 20 * t)
        P.W["fold"] = 1 - 0.34 * o; P.W["phiW"] += 7 * o + 1.6 * sh; P.W["phiF"] += 6 * o + 3.0 * sh; P["wing_L"] = (-16 * o, 0, 3 * o); P["wing_R"] = mir(P["wing_L"])
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, (2 + 1.6 * i) * math.sin(TAU * t) * math.cos(0.6 * i))
        tw = 14 * (bump(t, 0.13, 0.16, 0.22) + bump(t, 0.44, 0.47, 0.53)); P.add("crest_L", tw); P.add("crest_R", 0.5 * tw)
        for leg in LEGS:
            g = self.G[leg]["toe"]; self.reach_paw(P, leg, g.x, g.y); self.leg_mix(P, leg, q, e)
        return P

    def idle2(self, f):
        """fidget after 10 s: a long bow over the forepaws, tail high; then up tall with the wings thrown open and shivering; a shake from head to tail; idle f1"""
        N = CLIPS["idle2"]; Pi = self.idle(0.0); b = self._body
        if f <= 1 or f >= N: return Pi
        bow = b((0, 0.30, -0.04), 12, (1.0, 1.12, 0.92), spine=2, chest=6, neck=-16, neck1=-8, head=-2, tail=(22, 22, 16, 8, 0), crest=-12, wing=(-18, 0, -6), phi=(4, 8, 4), fold=0.55, ws=1.05)
        up = b((0, -0.05, 0.05), -8, (0.94, 0.98, 1.10), spine=-5, chest=-6, neck=2, neck1=0, head=4, tail=(-4, 2, 8, 10, 8), crest=10, wing=(-46, 0, 26), phi=(6, 12, 10), twist=-4, ws=1.32)
        hold = b((0, -0.03, 0.03), -6, (0.97, 0.99, 1.06), spine=-4, chest=-5, neck=4, neck1=2, head=5, tail=(-2, 4, 8, 8, 6), crest=6, wing=(-45, 0, 18), phi=(4, 4, 4), ws=1.28)
        low = b((0, 0.0, -0.07), 1, (1.07, 1.0, 0.94), spine=2, chest=1, neck=6, neck1=4, head=8, tail=(6, 8, 8, 6, 4), crest=8, wing=(-14, 0, 0), phi=(6, 10, 6), fold=0.72, ws=1.04)
        P = self.through(f, [(1, Pi), (11, bow), (19, bow), (29, up), (43, hold), (52, low), (62, low), (N, Pi)]); P.sq = True
        sh = bump(f, 26, 33, 45) * math.sin(TAU * f / 3.6); P.W["phiF"] += 5 * sh; P.W["phiH"] += 4 * sh
        w = bump(f, 48, 55, 66); c = math.sin(TAU * (f - 48) / 5.0); d = math.sin(TAU * (f - 49.5) / 5.0)
        P.add("hips", 0, 5 * w * c, 0); P.add("chest", 0, -9 * w * d, 0); P.add("head", 0, 16 * w * c, 6 * w * c); P.add("wing_L", 0, 9 * w * d, 0); P.add("wing_R", 0, 9 * w * d, 0)
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, (4 + 4 * i) * w * math.sin(TAU * (f - 50 - i) / 5.0))
        k = seg(f, 2, 11) * (1 - seg(f, 21, 29)); e = min(1.0, (f - 1) / 5.0, (N - f) / 5.0); q = Pose()
        for leg in LEGS:
            g = self.G[leg]["toe"]; self.reach_paw(P, leg, g.x * (1 + 0.1 * k), g.y - (0.26 * k if leg[0] == "F" else 0.0)); self.leg_mix(P, leg, q, e)
        return P

    def spawn(self, f):
        """falls out of the sky in a stoop (f1-7), throws the wings open (f9) and hits the ground with the new landing (its f8-30 = f12-34)"""
        if f >= 12: return self.land(min(CLIPS["land"], f - 4))
        b = self._grave
        stoop = b((0, 0.5, 3.4), 40, (0.84, 1.24, 0.90), spine=2, chest=4, neck=-4, neck1=0, head=26, tail=(-6, -4, 0, 2, 4), crest=-20, wing=(-30, 0, -44), phi=(2, 2, 2), twist=-10, fold=0.35, ws=1.16)
        self._limbs(stoop, ((-50, 10, 0), (-16, 0, 0), (-22, 0, 0)), ((72, 0, 0), (14, 0, 0), (70, 0, 0)), 1.06)
        flare = b((0, 0.22, 0.75), -34, (0.95, 0.98, 1.12), spine=-6, chest=-10, neck=20, neck1=12, head=16, tail=(18, 20, 14, 8, 2), crest=16, wing=(-46, 0, 36), phi=(6, 16, 14), twist=-10, ws=1.44)
        self._limbs(flare, ((-54, 22, 0), (-14, 0, 0), (-16, 0, 0)), ((8, 10, 0), (4, 0, 0), (-8, 0, 0)), 1.04)
        s6 = stoop.copy(); s6.hips = (0, 0.36, 1.5)
        return self.through(f, [(1, stoop), (6, s6), (9, flare), (12, self.land(8))])

    def recall(self, f):
        """8 s (pass 14, yolowen: a cocoon and the day-night cycle in one). f13 opens its wings to the dawn; f28 crouches; f40 wrapped; f50 curled into a ball (the game closes the
        cocoon round it at 1.5 s, so the wings may shrink); f50-172 hangs inside, breathes, pushes three times against the shell; f179 pulls itself together; f186 = 6.17 s BURSTS out,
        wings at full span; two slow royal beats; f231 gathers, f240 shoots up (the game moves Kit home on that frame)"""
        Pi = self.idle(0.0); b = self._grave
        if f <= 1: return Pi
        L = lambda P, k: self._limbs(P, ((-30 * k, 16 * k, 0), (-44 * k, 0, 0), (10 * k, 0, 0)), ((48 * k, 8 * k, 0), (26 * k, 0, 0), (52 * k, 0, 0)), 1.0 + 0.03 * k)
        T = lambda P: self._limbs(P, ((-52, 10, 0), (-78, 0, 0), (-10, 0, 0)), ((-34, 6, 0), (44, 0, 0), (10, 0, 0)), 1.0)          # legs drawn up against the belly
        greet = b((0, 0.10, 0.06), -9, spine=-4, chest=-9, neck=-2, neck1=-2, head=-16, tail=(8, 10, 10, 6, 2), crest=-14, wing=(-40, 0, 4), phi=(6, 14, 8), twist=-6, ws=1.50)
        crouch = b((0, 0.04, -0.10), 0, (1.08, 0.94, 0.92), spine=6, chest=4, neck=10, neck1=8, head=20, tail=(-4, 4, 12, 16, 16), crest=12, wing=(-42, 0, 40), phi=(0, 6, 4), ws=1.10)
        wrap = b((0, 0.06, -0.06), -4, (1.04, 0.94, 0.98), spine=9, chest=7, neck=16, neck1=12, head=34, tail=(-16, -14, -4, 0, 6), tailyaw=(10, 18, 22, 22, 18), crest=16, wing=(-38, 0, 74), phi=(-8, -44, -34), ws=0.50)
        ball = lambda z, k=0.0, r=0.0: T(b((0, -0.22, z + 0.12), -26 - 6 * k, roll=r, spine=14 - 12 * k, chest=12 - 10 * k, neck=18 - 9 * k, neck1=16 - 6 * k, head=40 - 14 * k, headroll=1.5 * r, tail=(2, 6, 10, 10, 8), tailyaw=(30, 38, 44, 44, 40), crest=18,
                                           wing=(-34 + 6 * k, 0, 78 - 26 * k), phi=(-10 + 14 * k, -46 + 26 * k, -38 + 20 * k), ws=0.02 + 0.06 * k))
        tight = T(b((0, -0.20, 0.52), -18, (1.10, 0.96, 0.88), spine=18, chest=16, neck=22, neck1=20, head=46, tail=(2, 6, 10, 10, 8), tailyaw=(34, 42, 46, 46, 42), crest=22, wing=(-34, 0, 84), phi=(-10, -50, -42), ws=0.02))
        burst = self._limbs(b((0, 0.04, 1.10), -46, (0.92, 1.0, 1.14), spine=-10, chest=-16, neck=6, neck1=2, head=-8, tail=(-14, -10, 0, 8, 12), crest=-22, wing=(-66, 0, -6), phi=(4, 8, 4), twist=0, ws=2.02), ((-58, 34, 0), (-20, 0, 0), (-18, 0, 0)), ((44, 14, 0), (14, 0, 0), (56, 0, 0)), 1.08)
        hang = L(b((0, 0.10, 1.02), -42, spine=-6, chest=-8, neck=16, neck1=11, head=10, tail=(-6, -2, 4, 6, 6), crest=-8, wing=(-74, 0, -2), phi=(2, -2, -4), ws=1.86), 1)
        high = L(b((0, 0.08, 1.36), -42, spine=-6, chest=-8, neck=16, neck1=11, head=6, tail=(-6, -2, 4, 6, 6), crest=-10, wing=(-74, 0, 0), phi=(2, -2, -4), ws=1.90), 1)
        gather = L(b((0, 0.06, 1.02), -10, (1.12, 0.94, 0.86), spine=9, chest=7, neck=10, neck1=8, head=12, tail=(8, 14, 16, 14, 10), crest=10, wing=(-38, 0, 26), phi=(10, 34, 20), ws=1.60), 1)
        gone = L(b((0, 0, 5.4), -66, (0.60, 0.70, 1.50), spine=-4, chest=-6, neck=2, neck1=0, head=-10, tail=(-8, -4, 0, 2, 2), crest=-24, wing=(-16, 0, -46), phi=(0, -14, -10), fold=0.4, ws=1.0), 1)
        P = self.through(f, [(1, Pi), (13, greet), (18, greet), (27, crouch), (38, wrap), (46, ball(0.14)), (90, ball(0.44)), (97, ball(0.47, 1.0, 5)), (106, ball(0.46)), (124, ball(0.48)), (130, ball(0.50, 1.2, -7)), (138, ball(0.47)),
                             (150, ball(0.48)), (155, ball(0.52, 1.4, 6)), (161, ball(0.48)), (166, ball(0.54, 1.5, -6)), (172, ball(0.48)), (183, tight), (188, burst), (199, hang), (222, high), (231, gather), (233, gather), (240, gone)])
        a = seg(f, 50, 66) * (1 - seg(f, 168, 180)); y = math.sin(TAU * f / 58.0); P.hips = (P.hips[0], P.hips[1], P.hips[2] + 0.035 * a * y); P.add("chest", -2.5 * a * y); P.add("hips", 0, 2.5 * a * math.sin(TAU * f / 83.0))          # breathing, a slow swing on its thread
        t = seg(f, 168, 178) * (1 - seg(f, 182, 186)) * math.sin(TAU * f / 3.3); P.add("hips", 0, 4 * t, 0); P.add("head", 0, 0, 4 * t)                                                                      # the strain before it breaks
        a = seg(f, 188, 199) * (1 - seg(f, 220, 230)); ph = TAU * (f - 191) / 19.0; c = math.cos(ph); s_ = math.sin(ph)
        P.W["phiF"] += 17 * a * c; P.W["phiH"] += 11 * a * math.cos(ph - 0.7); P.W["twist"] += 7 * a * s_; P.add("wing_L", 0, 0, 9 * a * s_); P.add("wing_R", 0, 0, -9 * a * s_); P.hips = (P.hips[0], P.hips[1], P.hips[2] - 0.10 * a * math.cos(ph - 0.6))
        for i, tn in enumerate(TAIL): P.add(tn, 6 * a * math.sin(ph - 0.8 - 0.6 * i), 0, 5 * a * math.sin(0.5 * ph - 0.6 * i))
        if f < 48:
            P.sq = True; e = min(1.0, (f - 1) / 5.0); free = P.copy(); w = 1 - seg(f, 38, 48); q = Pose()
            for leg in LEGS:
                g = self.G[leg]["toe"]; self.reach_paw(P, leg, g.x, g.y); self.leg_mix(P, leg, q, e) if f < 7 else None
                if w < 1: self.leg_mix(P, leg, free, w)
        return P

    # ================= pass 15 (2026-12-23): TAKEOFF, breaking free of the ground =================
    def _soar(self, f):
        """f1-6 coils flat to the ground with the wings pulled tight over the back; f7 lets go (LAUNCH); f7-12 shoots straight up like an arrow, body long, wings swept down;
        f15 at the top the wings SNAP wide open, chest out, limbs thrown apart, and it hangs there to f22; then one heavy down-beat catches it at hover height"""
        N = CLIPS["takeoff"]; b = self._body; P0, Pf = self.idle(0.0), self.fly(0.0)
        if f <= 1: return P0
        if f >= N: return Pf
        coil = b((0, 0.10, -0.20), 6, (1.08, 1.05, 0.88), spine=6, chest=6, neck=14, neck1=8, head=12, tail=(8, 10, 8, 4, 0), crest=14, wing=(-6, 0, -6), phi=(2, 4, 2), fold=0.75, ws=1.05)
        shot = b((0, 0.10, 1.30), -62, (0.90, 0.92, 1.18), spine=-4, chest=-4, neck=10, neck1=6, head=6, tail=(14, 16, 14, 10, 6), crest=-24, wing=(-20, 0, -30), phi=(-24, -50, -34), twist=14, ws=1.30)
        snap = b((0, 0.24, 2.02), -44, (1.05, 1.0, 1.0), spine=-10, chest=-12, neck=20, neck1=14, head=18, tail=(-12, -12, -8, -2, 4), crest=6, wing=(-40, 0, 16), phi=(4, 16, 12), twist=-4, ws=1.62)
        hang = b((0, 0.22, 1.98), -38, (1, 1, 1), spine=-8, chest=-9, neck=18, neck1=12, head=17, tail=(-8, -10, -8, -4, 0), crest=2, wing=(-38, 0, 12), phi=(6, 22, 16), twist=-6, ws=1.52)
        beat = b((0, 0.04, 0.80), -28, (0.97, 0.99, 1.05), spine=-4, chest=-6, neck=15, neck1=9, head=13, tail=(8, 8, 6, 4, 2), crest=-14, wing=(-42, 0, 2), phi=(-6, -30, -18), twist=10, ws=1.32)
        self._grip(coil, 0.0)
        self._limbs(shot, ((-6, 10, 0), (-10, 0, 0), (6, 0, 0)), ((58, 4, 0), (-6, 0, 0), (62, 0, 0)), 1.10)
        self._limbs(snap, ((-44, 40, 0), (-30, 0, 0), (-14, 0, 0)), ((40, 24, 0), (16, 0, 0), (50, 0, 0)), 1.10)
        self._limbs(hang, ((-36, 34, 0), (-38, 0, 0), (0, 0, 0)), ((42, 18, 0), (20, 0, 0), (50, 0, 0)), 1.06)
        self.fly_legs(beat, 0.9)
        P = self.through(f, [(1, P0), (6, coil), (11, shot), (15, snap), (22, hang), (30, beat), (N, Pf)])
        return self._grip(P, 0.0) if f <= 7 else P

    def takeoff(self, f): return self._soar(f)

    # ================= pass 12 (2026-12-22): W UPDRAFT, one enormous wingbeat, then the wings shake the Moth Dust off =================
    def _updraft(self, f, P0, air):
        """f5 coiled low under both wings thrown high; the down-stroke crosses the body on f7 (the push) and bottoms on f9; f12 the body has shot up out of it, upright, chest
        out, wings hauled low and wide (the approved W1 pose); f12-17 hangs there; then the wings snap up and shiver, shedding dust, one lighter beat, and it hovers"""
        N = CLIPS["updraft_air" if air else "updraft"]; b = self._body; Pf = self.fly(0.0)
        if f <= 1: return P0
        if f >= N: return Pf
        k = (N - 17) / 23.0; F = lambda g: 17 + (g - 17) * k                       # the air version recovers faster
        coil = b((0, 0.12, 0.10 if air else -0.13), 10 if air else 3, (1.03, 1.0, 0.97), spine=8 if air else 3, chest=6 if air else 2, neck=10, neck1=8, head=16, tail=(-8, -4, 4, 10, 12), crest=12, wing=(-26, 0, 14), phi=(16, 46, 30), twist=-10, ws=1.26)
        slam = b((0, -0.04, 0.62 if air else 0.42), -26, (0.97, 0.98, 1.07), spine=-6, chest=-8, neck=14, neck1=10, head=20, tail=(10, 14, 14, 10, 4), crest=-18, wing=(-44, 0, 6), phi=(-8, -34, -22), twist=16, ws=1.46)
        peak = b((0, 0.22, 1.28), -50, (0.97, 0.98, 1.05), spine=-8, chest=-6, neck=18, neck1=14, head=18, tail=(-10, -6, 0, 6, 8), crest=-10, wing=(-34, 0, -10), phi=(-10, -38, -26), twist=8, ws=1.44)
        hang = b((0, 0.20, 1.34), -46, (1, 1, 1), spine=-8, chest=-8, neck=18, neck1=14, head=18, headroll=5, tail=(-12, -10, -4, 2, 6), crest=-4, wing=(-30, 0, -4), phi=(-6, -28, -22), twist=2, ws=1.38)
        shake = b((0, 0.10, 1.12), -32, (1, 1, 1), spine=-6, chest=-6, neck=14, neck1=10, head=14, tail=(6, 8, 8, 6, 4), crest=12, wing=(-34, 0, 10), phi=(8, 30, 20), twist=-12, ws=1.34)
        beat = b((0, 0.0, 0.62), -26, (1, 1, 1), spine=-4, chest=-6, neck=15, neck1=9, head=13, tail=(-6, -4, 0, 4, 6), crest=-12, wing=(-42, 0, 18), phi=(-2, -24, -14), twist=8, ws=1.22)
        self._limbs(slam, ((-16, 30, 0), (-20, 0, 0), (10, 0, 0)), ((26, 4, 0), (-4, 0, 0), (52, 0, 0)), 1.06)
        self._limbs(peak, ((-28, 32, 0), (-56, 0, 0), (12, 0, 0)), ((56, 14, 0), (10, 0, 0), (58, 0, 0)), 1.08)
        self._limbs(hang, ((-22, 30, 0), (-50, 0, 0), (16, 0, 0)), ((48, 12, 0), (18, 0, 0), (52, 0, 0)), 1.06)
        self._limbs(shake, ((-14, 22, 0), (-44, 0, 0), (18, 0, 0)), ((42, 10, 0), (24, 0, 0), (48, 0, 0)), 1.04)
        self.fly_legs(beat, 0.9)
        if air: self.fly_legs(coil, 0.6)
        else: self._grip(coil, 0.0)
        P = self.through(f, [(1, P0), (5, coil), (9, slam), (12, peak), (17, hang), (F(23), shake), (F(31), beat), (N, Pf)])
        w = bump(f, F(17), F(23), F(31)) * math.sin(TAU * (f - 17) / 4.0)          # the shiver that sheds the dust: hips, chest and wings against each other
        P.add("hips", 0, 5.0 * w, 0); P.add("chest", 0, -8.0 * w, 0); P.add("wing_L", 0, 11 * w, 0); P.add("wing_R", 0, 11 * w, 0)
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, (4 + 4 * i) * bump(f, F(17), F(23), F(33)) * math.sin(TAU * (f - 17) / 4.0 - 0.5 * i))
        return self._grip(P, 0.0) if not air and f <= 7 else P

    def updraft(self, f): return self._updraft(f, self.idle(0.0), False)
    def updraft_air(self, f): return self._updraft(f, self.fly(0.0), True)

    # ================= pass 13 (2026-12-22): KIT'S DEFEAT. The one clip that ends on the ground and stays there =================
    LIE = {"FL": (-0.62, -1.42, 0.0, 14.0), "FR": (0.98, -0.98, 0.0, -48.0), "HL": (-0.80, 0.70, 0.0, 24.0), "HR": (0.98, 1.02, 0.0, -52.0)}     # where the paws end up: x, y, heel, yaw

    def _lie(self, z, roll, neck, head, headroll, wl, wr, phi, tail, tailyaw=(4, 8, 12, 14, 12), pitch=3.0, x=0.0, crest=20.0, ws=1.30):
        """Kit on its belly, tipped over to one side. wl / wr = (pitch, tip lift, sweep forward) of the wing on the _L / _R side, each on its own: matching wings would look asleep, not beaten"""
        P = self._body((x, -0.10, z), pitch, roll=roll, spine=2, chest=3, neck=neck, neck1=0.55 * neck, head=head, headroll=headroll, tail=tail, tailyaw=tailyaw, crest=crest, phi=phi, ws=ws)
        self.aim_head(P, head, 1.15 * headroll, headroll)
        for side, (pt, up, sw) in (("L", wl), ("R", wr)): self._drape(P, side, pt, up, sw)
        return P

    def _drape(self, P, side, pitch, up, sweep):
        """lay one wing on the ground whatever the body does: the world tilt that brings its lowest point down to the floor, plus `up` degrees of lift"""
        w = "wing_" + side; m = 1.0 if side == "L" else -1.0; chain = ("hips", "spine", "chest"); h = self.rig.data.bones[w].head_local; H = self.fk_point(P, chain, h)
        if w not in self._wv:
            vs = [o.matrix_world @ v.co - h for o in (bpy.data.objects["GAME_wingF_" + side], bpy.data.objects["GAME_wingH_" + side]) for v in o.data.vertices]; self._wv[w] = np.array(vs)
        rot = lambda a: self._rot((pitch, m * self.lift * a, m * sweep)); low = lambda a: H.z + P.WS * float((self._wv[w] @ np.array(rot(a)).T)[:, 2].min())
        lo, hi = -75.0, 10.0
        for _ in range(16):
            q = 0.5 * (lo + hi); lo, hi = (lo, q) if low(q) > 0.03 else (q, hi)
        P[w] = self._deg(self.chain_rot(P, chain).transposed() @ rot(hi + up))

    def _down(self, P, w=1.0):
        """the paws slide out from under the body to where they stay"""
        free = P.copy()
        for leg, (x, y, b, yaw) in self.LIE.items():
            t = self.G[leg]["toe"]; self.reach_paw(P, leg, t.x + (x - t.x) * w, t.y + (y - t.y) * w, 0.0, b, yaw * w, most=1.12)
        return P

    def _defeat(self, f, P0, air):
        """f4 the blow lifts Kit off its feet, wings torn open; f10 reared up at full span; f15 one last beat that does not carry; f19 a wing gives way; f25 (air f19) the whole
        body slams down, wings a moment later (f28); a heavy bounce; the head goes down last (f42); one breath (f50), and still"""
        N = CLIPS["defeat_air" if air else "defeat"]; b = self._body; self.lift = self.flap_sign["L"]; self._wv = getattr(self, "_wv", {})
        blow = b((0.04, 0.20, 0.44 if air else 0.10), -26, roll=-6, spine=-8, chest=-14, neck=-8, neck1=-6, head=2, headroll=20, tail=(20, 24, 20, 12, 4), tailyaw=(-4, -8, -10, -10, -8), crest=22, wing=(-40, 0, 30), phi=(8, 26, 18), twist=-10, ws=1.40)
        top = b((0.02, 0.14, 0.52 if air else 0.36), -50, roll=5, spine=-8, chest=-12, neck=10, neck1=8, head=8, headroll=-16, tail=(26, 24, 16, 12, 6), crest=-12, wing=(-30, 0, -12), phi=(14, 44, 28), twist=-12, ws=1.46)
        beat = b((-0.02, 0.06, 0.46 if air else 0.40), -44, roll=-4, spine=-4, chest=-6, neck=14, neck1=10, head=16, headroll=8, tail=(20, 24, 18, 10, 2), crest=-6, wing=(-42, 0, 14), phi=(-4, -22, -14), twist=10, ws=1.42)
        fail = b((0.02, -0.02, 0.18), -20, roll=10, spine=2, chest=2, neck=20, neck1=12, head=24, headroll=16, tail=(10, 14, 14, 10, 6), crest=14, phi=(4, 10, 4), ws=1.36)
        fail["wing_L"] = (-26, self.lift * 34, -10); fail["wing_R"] = (-34, self.lift * 18, 14)
        self._limbs(blow, ((-46, 30, 0), (-34, 0, 0), (-10, 0, 0)), ((30, 6, 0), (16, 0, 0), (34, 0, 0)), 1.04); self._limbs(top, ((-34, 36, 0), (-58, 0, 0), (14, 0, 0)), ((40, 8, 0), (12, 0, 0), (40, 0, 0)), 1.04)
        self._limbs(beat, ((-22, 26, 0), (-52, 0, 0), (20, 0, 0)), ((34, 8, 0), (18, 0, 0), (40, 0, 0)), 1.03); self._limbs(fail, ((-30, 26, 0), (-30, 0, 0), (0, 0, 0)), ((26, 14, 0), (10, 0, 0), (20, 0, 0)), 1.02)
        flat = (-24, 20, -42, 32, -16)                                # the tail's own S-curve taken out: it lies along the ground
        slam = self._down(self._lie(-0.44, 7, 26, 24, 14, (-14, 40, -4), (-20, 34, 14), (0, 10, 6), (4, 24, -20, 24, 0), pitch=6))
        hit = self._down(self._lie(-0.52, 9, 52, 32, 18, (0, 0, -8), (0, 0, 22), (0, 0, 0), (-26, 14, -40, 26, -18)))
        hop = self._down(self._lie(-0.45, 11, 28, 22, 10, (-6, 15, -12), (-8, 11, 25), (0, 5, 4), (-14, 24, -34, 34, -8), pitch=1))
        lay = self._down(self._lie(-0.52, 13, 68, 30, 36, (0, 1, -16), (0, 0, 28), (0, 0, 0), flat))
        breath = self._down(self._lie(-0.50, 12, 64, 27, 34, (-2, 4, -16), (-2, 3, 27), (0, 1, 1), flat, crest=14))
        still = self._down(self._lie(-0.53, 14, 72, 32, 40, (0, 0, -19), (0, 0, 31), (0, 0, 0), flat, crest=26))
        if air: keys = [(1, P0), (4, blow), (8, top), (13, fail), (19, slam), (22, hit), (27, hop), (34, lay), (44, breath), (56, still), (N, still)]
        else: keys = [(1, P0), (4.5, blow), (10, top), (15, beat), (19.5, fail), (25, slam), (28, hit), (33, hop), (40, lay), (50, breath), (62, still), (N, still)]
        P = self.through(f, keys); land = 19 if air else 25
        w = bump(f, 4, 9, 15) * math.sin(TAU * f / 3.4); P.add("wing_L", 0, 4 * w, 0); P.add("wing_R", 0, 4 * w, 0); P.add("head", 0, 5 * w, 0)               # strain: everything trembles while it fights to stay up
        for i, tn in enumerate(TAIL): P.add(tn, 0, 0, 5 * w * (i + 1) / 5)
        if f >= land - 3:
            free = P.copy(); self._down(P)
            if f < land: k = (f - (land - 3)) / 3.0; [self.leg_mix(P, leg, free, ease(k)) for leg in LEGS]
        elif not air and f <= 6:                                    # the hind paws are the last to leave the ground
            free = P.copy(); k = 1 - seg(f, 3, 6)
            for leg in LEGS:
                g = self.G[leg]["toe"]; w = k if leg[0] == "H" else 1 - seg(f, 1, 3); self.reach_paw(P, leg, g.x, g.y); self.leg_mix(P, leg, free, w)
        return P

    def defeat(self, f): return self._defeat(f, self.idle(0.0), False)
    def defeat_air(self, f): return self._defeat(f, self.fly(0.0), True)

    # ---------- keyframe writing ----------
    def frames(self, name):
        N = CLIPS[name]; fn = getattr(self, name)
        if name in LOOPS: return [fn((f - 1) / (N - 1)) for f in range(1, N + 1)]
        return [fn(f) for f in range(1, N + 1)]

    def build(self, name):
        N = CLIPS[name]; Ps = self.frames(name); poses = [self.resolve(P) for P in Ps]
        loc_bones = ["hips"] + WINGS + PLATES
        Q = {b: np.array([[*poses[i][b][1]] for i in range(N)], dtype=np.float64) for b in self.bones}
        L = {b: np.array([[*poses[i][b][0]] for i in range(N)], dtype=np.float64) for b in loc_bones}
        Sc = np.array([list(P.S) for P in Ps], dtype=np.float64)
        for b in self.bones:                                        # quaternion sign continuity
            for i in range(1, N):
                if np.dot(Q[b][i], Q[b][i - 1]) < 0: Q[b][i] *= -1
        for arr in list(Q.values()) + list(L.values()) + [Sc]: assert np.isfinite(arr).all(), name
        old = bpy.data.actions.get(name)
        if old: bpy.data.actions.remove(old)
        act = bpy.data.actions.new(name); slot = act.slots.new(id_type="OBJECT", name=RIG)
        layer = act.layers.new("Layer"); strip = layer.strips.new(type="KEYFRAME"); cb = strip.channelbag(slot, ensure=True)
        fr = np.arange(1, N + 1, dtype=np.float64)

        def put(path, idx, vals):
            fc = cb.fcurves.new(path, index=idx); fc.keyframe_points.add(N)
            co = np.empty(N * 2); co[0::2] = fr; co[1::2] = vals; fc.keyframe_points.foreach_set("co", co)
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
            fc.update()
        for b in self.bones:
            for i in range(4): put(f'pose.bones["{b}"].rotation_quaternion', i, Q[b][:, i])
        for b in loc_bones:
            for i in range(3): put(f'pose.bones["{b}"].location', i, L[b][:, i])
        if np.abs(Sc - 1.0).max() > 1e-6:                            # hips scale = whole-body squash (children inherit)
            for i in range(3): put('pose.bones["hips"].scale', i, Sc[:, i])
        for leg, (bu, _, _) in LEGS.items():                          # limb stretch: uniform, so the children inherit it without shear
            ls = np.array([P.LS[leg] for P in Ps])
            if np.abs(ls - 1.0).max() > 1e-6:
                for i in range(3): put(f'pose.bones["{bu}"].scale', i, ls)
        ws = np.array([P.WS for P in Ps])
        if np.abs(ws - 1.0).max() > 1e-6:                             # wing stretch: uniform on the wing pivots, the plates inherit it
            for b in WINGS:
                for i in range(3): put(f'pose.bones["{b}"].scale', i, ws)
        act.use_frame_range = True; act.frame_start = 1; act.frame_end = N; act.use_cyclic = name in LOOPS
        act.use_fake_user = True
        self.clear()
        return {"action": name, "frames": N, "fcurves": len(cb.fcurves), "slot": slot.identifier,
                "hips_z_range": [round(float(L["hips"][:, 2].min()), 3), round(float(L["hips"][:, 2].max()), 3)],
                "hips_scale_range": [round(float(Sc.min()), 3), round(float(Sc.max()), 3)]}

    def clear(self):
        ad = self.rig.animation_data
        if ad: ad.action = None
        for pb in self.rig.pose.bones: pb.matrix_basis = Matrix()

    def build_all(self):
        return [self.build(n) for n in CLIPS]

    def assign(self, name):
        """for previews: make the clip the rig's active action"""
        ad = self.rig.animation_data or self.rig.animation_data_create()
        act = bpy.data.actions[name]; ad.action = act; ad.action_slot = act.slots[0]
        return act
