"""anim_lib.py — deterministic builders for the Kit Champion locomotion clips on `KitChampionRig` (kit_champion_lowpoly.blend).

    exec(open(r"C:\\Champ Tester\\scripts\\anim_lib.py").read()); A = Anim(); A.build("idle")   # one clip per MCP call
    A.build_all()                                                                                     # background only

Clips (30 fps, in place): idle 120 f loop, walk 30 f loop, fly 24 f loop, takeoff 36 f (ends on fly f1), land 30 f (ends on idle f1).
Design: every pose is a dict of WORLD-frame Euler deltas (deg) per bone + a hips world offset (m) + wing parameters
{fold 0..1, phiW, phiF, phiH, twist}. `resolve()` turns that into bone-local quaternions/locations using each bone's rest
matrix (R_local = M^T R_world M), so no bone-axis guessing. Wing plates = slerp(spread, folded)(fold) from the hand-tuned
`pose_wings_folded` action, then a flap about the hinge (world Y, sign auto-verified per side) and a twist about the span.
Loops use t = (f-1)/(N-1) so the last frame equals the first. Keys on every frame, LINEAR, written straight into a slotted
action (slot OBKitChampionRig). Nothing but actions is touched; the rig is left with no active action and identity pose.
"""
import bpy, math
import numpy as np
from mathutils import Matrix, Euler, Quaternion, Vector

RIG = "KitChampionRig"
CLIPS = {"idle": 120, "walk": 30, "fly": 24, "takeoff": 36, "land": 30}
LOOPS = {"idle", "walk", "fly"}
WINGS = ["wing_L", "wing_R"]
PLATES = ["wingF_L", "wingH_L", "wingF_R", "wingH_R"]
LEGS = {"FL": ("leg_FL", "leg_FL_knee", "leg_FL_paw"), "FR": ("leg_FR", "leg_FR_knee", "leg_FR_paw"),
        "HL": ("leg_HL", "leg_HL_knee", "leg_HL_paw"), "HR": ("leg_HR", "leg_HR_knee", "leg_HR_paw")}
TAIL = ["tail_0", "tail_1", "tail_2", "tail_3", "tail_4"]
TAU = 2 * math.pi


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


def mir(e):
    """world euler for the mirrored bone: pitch same, roll/yaw negated"""
    return (e[0], -e[1], -e[2])


class Pose(dict):
    """bone -> (ex, ey, ez) world-frame degrees; plus .hips (world offset m) and .W (wing params)"""
    def __init__(self):
        super().__init__(); self.hips = (0.0, 0.0, 0.0)
        self.W = {"fold": 0.0, "phiW": 0.0, "phiF": 0.0, "phiH": 0.0, "twist": 0.0}

    def add(self, bone, ex=0.0, ey=0.0, ez=0.0):
        a = self.get(bone, (0.0, 0.0, 0.0)); self[bone] = (a[0] + ex, a[1] + ey, a[2] + ez)

    def addm(self, boneL, boneR, e):           # mirrored pair
        self.add(boneL, *e); self.add(boneR, *mir(e))


def blend(pa, pb, w):
    p = Pose()
    for b in set(pa) | set(pb):
        a = pa.get(b, (0, 0, 0)); c = pb.get(b, (0, 0, 0)); p[b] = tuple(a[i] + (c[i] - a[i]) * w for i in range(3))
    p.hips = tuple(pa.hips[i] + (pb.hips[i] - pa.hips[i]) * w for i in range(3))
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

    # ---------- legs: analytic FK + ground solve (world-X deltas, deg) ----------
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

    FLY_LEGS = {"F": (72.0, 45.0, 63.0), "H": (70.0, 30.0, 75.0)}   # trailing legs in flight (upper, knee, paw world-X deltas): straight back along the belly, paws pointing back

    # ---------- clip poses (t in 0..1 for loops, f = frame for one-shots) ----------
    def idle(self, t):
        P = Pose(); P.W["fold"] = 1.0
        b = math.sin(TAU * 2 * t)
        P.add("spine", 0.6 * b); P.add("chest", -1.0 * b)
        P.add("hips", 0, 1.0 * math.sin(TAU * t), 0); P.hips = (0.01 * math.sin(TAU * t), 0, 0)
        yaw = keyinterp(t, [(0, 0), (0.15, 12), (0.42, 12), (0.6, -12), (0.88, -12), (1, 0)])
        pd = 2.0 * (1 - math.cos(TAU * t))                      # 0..4 deg nose-down, never up
        for bn, w in (("neck_1", 0.3), ("neck_2", 0.3), ("head", 0.4)): P.add(bn, w * pd, 0, w * yaw)
        for i, tb in enumerate(TAIL):
            P.add(tb, 1.0 * math.sin(TAU * t + 0.4 * i), 0, (3 + 0.5 * i) * math.sin(TAU * t - 0.5 * i))
        P.add("crest_L", 2.0 * math.sin(TAU * t)); P.add("crest_R", 2.0 * math.sin(TAU * t + math.pi / 2))
        P.W["phiW"] = 0.5 * math.sin(TAU * 2 * t)
        return P

    def walk(self, t):
        P = Pose(); P.W["fold"] = 1.0
        tb = t - 0.05
        P.hips = (0, 0, -0.015 * math.cos(2 * TAU * tb) + 0.005 * math.cos(TAU * tb))
        target = 0.02 - P.hips[2]
        for leg, off in (("HL", 0.0), ("FL", 0.25), ("HR", 0.5), ("FR", 0.75)):
            a_f, a_b = (3.0, 28.0) if leg[0] == "F" else (3.0, 22.0)
            p = (t - off) % 1.0
            if p < 0.6:
                u = p / 0.6; up = -a_f + (a_f + a_b) * u
                th = self.solve_flex(leg, up, target, th_lo=-6.0); th = -6.0 if th is None else th
                self.set_leg(P, leg, up, th)
            else:
                u = (p - 0.6) / 0.4; up = a_b - (a_f + a_b) * ease(u)
                th_end = self.solve_flex(leg, a_b, target, th_lo=-6.0); th_end = -6.0 if th_end is None else th_end
                th = th_end * (1 - ease(u)) + 28 * math.sin(math.pi * u)
                self.set_leg(P, leg, up, th, pw_extra=-6 * math.sin(math.pi * u), flat=0.6)
        P.add("hips", 0, 2.0 * math.sin(TAU * t), -2.0 * math.sin(TAU * t))
        P.add("spine", 0, -0.5 * math.sin(TAU * t), 0.5 * math.sin(TAU * t))
        P.add("chest", 0, -2.0 * math.sin(TAU * t), 2.0 * math.sin(TAU * t))
        P.add("neck_2", 0, 1.0 * math.sin(TAU * t), -0.5 * math.sin(TAU * t)); P.add("head", 0, 1.0 * math.sin(TAU * t), -0.5 * math.sin(TAU * t))
        for i, tn in enumerate(TAIL):
            P.add(tn, 1.5 * math.cos(2 * TAU * t - 0.4 * i), 0, 6.0 * (i + 1) / 5 * math.sin(TAU * t - 0.6 * i - math.pi / 2))
        P.add("crest_L", 1.5 * math.sin(2 * TAU * t)); P.add("crest_R", 1.5 * math.sin(2 * TAU * t))
        P.W["phiW"] = 1.0 * math.sin(2 * TAU * t)
        return P

    @staticmethod
    def flap(t):
        t %= 1.0
        return 35 - 71 * ease(t / 0.4) if t < 0.4 else -36 + 71 * ease((t - 0.4) / 0.6)

    def flapset(self, W, tau):
        W["phiF"] = self.flap(tau); W["phiH"] = 5 + 0.7 * (self.flap(tau - 2 / 24) - 5)
        d = (self.flap(tau + 0.01) - self.flap(tau - 0.01)) / 0.02
        W["twist"] = -6.0 * d / 267.0

    def fly(self, t):
        P = Pose(); P.W["fold"] = 0.0; self.flapset(P.W, t)
        bob = math.sin(TAU * (t - 0.15))
        P.hips = (0, 0, 0.30 + 0.04 * bob)
        P.add("spine", -4); P.add("chest", -4 + 1.5 * bob); P.add("neck_2", 2); P.add("head", 3)
        for leg in LEGS:
            u, k, w = self.FLY_LEGS[leg[0]]; bu, bk, bp = LEGS[leg]; P[bu] = (u, 0, 0); P[bk] = (k, 0, 0); P[bp] = (w, 0, 0)
        for i, tn in enumerate(TAIL): P.add(tn, 3 + 2 * math.sin(TAU * t - 0.8 * i))
        P.add("crest_L", -10); P.add("crest_R", -10)
        return P

    def takeoff(self, f):
        Pi, Pf = self.idle(0.0), self.fly(0.0)
        if f >= 36: return Pf
        P = blend(Pi, Pf, seg(f, 10, 30))
        if f <= 10: z = -0.12 * seg(f, 1, 10)
        elif f <= 24: u = seg(f, 10, 24); z = -0.12 + 0.42 * (1 - (1 - u) ** 2)
        else: z = 0.30 + (Pf.hips[2] - 0.30) * seg(f, 24, 36)
        P.hips = (P.hips[0], P.hips[1], z)
        crouch = seg(f, 1, 10); w2 = seg(f, 16, 30); target = 0.02 - z
        for leg in LEGS:
            fore = leg[0] == "F"; up = (6.0 if fore else -6.0) * crouch
            th = self.solve_flex(leg, up, target, th_lo=-3.0)
            if th is not None:
                self.set_leg(P, leg, up, th)
            else:                                   # airborne: straight leg -> fly tuck
                bu, bk, bp = LEGS[leg]; s_ = self.flex_sign(leg); fu, fk, fp = self.FLY_LEGS[leg[0]]
                kn0 = s_ * -3.0; pw0 = -(up + kn0)
                P[bu] = (up + (fu - up) * w2, 0, 0); P[bk] = (kn0 + (fk - kn0) * w2, 0, 0); P[bp] = (pw0 + (fp - pw0) * w2, 0, 0)
        P.add("neck_2", 2 * crouch); P.add("head", 3 * crouch)
        P.W["fold"] = 1 - seg(f, 8, 20); P.W["phiW"] = 8 * (seg(f, 2, 10) - seg(f, 12, 20))
        if f <= 20:
            r = seg(f, 14, 20); Wf = dict(P.W); self.flapset(Wf, 0.0)
            P.W["phiF"] = Wf["phiF"] * r; P.W["phiH"] = Wf["phiH"] * seg(f, 16, 22); P.W["twist"] = Wf["twist"] * r
        else:
            tau = 0.4 * (f - 20) / 8 if f <= 28 else 0.4 + 0.6 * (f - 28) / 8
            self.flapset(P.W, tau)
        c = -10 * seg(f, 12, 22); P["crest_L"] = (c, 0, 0); P["crest_R"] = (c, 0, 0)
        return P

    def land(self, f):
        Pf, Pi = self.fly(0.0), self.idle(0.0)
        if f >= 30: return Pi
        P = blend(Pf, Pi, seg(f, 16, 30))
        z0 = Pf.hips[2]
        if f <= 10: z = z0 + (0.15 - z0) * seg(f, 1, 10)
        elif f <= 18: u = seg(f, 10, 18); z = 0.15 + (-0.08 - 0.15) * (u * u)
        else: z = -0.08 * (1 - seg(f, 18, 30))
        P.hips = (P.hips[0], P.hips[1], z)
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
        d = bump(f, 12, 18, 26); P.add("neck_2", 2 * d); P.add("head", 4 * d)
        wh = bump(f, 8, 14, 22)
        for tn in TAIL[1:]: P.add(tn, 4 * wh)
        P.W["fold"] = seg(f, 16, 30)
        Wf = dict(Pf.W)
        if f <= 6: r = seg(f, 1, 6); phiF = Wf["phiF"] + (45 - Wf["phiF"]) * r; phiH = Wf["phiH"] + (38 - Wf["phiH"]) * r
        else: r = seg(f, 10, 18); phiF = 45 * (1 - r); phiH = 38 * (1 - r)
        P.W["phiF"], P.W["phiH"] = phiF, phiH
        P.W["twist"] = Wf["twist"] * (1 - seg(f, 1, 4)) + 12 * bump(f, 2, 8, 18)
        P.W["phiW"] = 0.0
        return P

    # ---------- keyframe writing ----------
    def frames(self, name):
        N = CLIPS[name]; fn = getattr(self, name)
        if name in LOOPS: return [fn((f - 1) / (N - 1)) for f in range(1, N + 1)]
        return [fn(f) for f in range(1, N + 1)]

    def build(self, name):
        N = CLIPS[name]; poses = [self.resolve(P) for P in self.frames(name)]
        loc_bones = ["hips"] + WINGS + PLATES
        Q = {b: np.array([[*poses[i][b][1]] for i in range(N)], dtype=np.float64) for b in self.bones}
        L = {b: np.array([[*poses[i][b][0]] for i in range(N)], dtype=np.float64) for b in loc_bones}
        for b in self.bones:                                        # quaternion sign continuity
            for i in range(1, N):
                if np.dot(Q[b][i], Q[b][i - 1]) < 0: Q[b][i] *= -1
        for arr in list(Q.values()) + list(L.values()): assert np.isfinite(arr).all(), name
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
        act.use_frame_range = True; act.frame_start = 1; act.frame_end = N; act.use_cyclic = name in LOOPS
        act.use_fake_user = True
        self.clear()
        return {"action": name, "frames": N, "fcurves": len(cb.fcurves), "slot": slot.identifier,
                "hips_z_range": [round(float(L["hips"][:, i].min()), 3) for i in range(3)]}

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
