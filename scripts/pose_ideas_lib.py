"""pose_ideas_lib.py - still poses for the Q / E redesign (inspiration only, 2026-12-22). Needs kit_lib + anim_lib loaded first. Never saves the .blend.
Each function returns an anim_lib Pose. World frame: Kit faces -Y, _L is at -X, hips/chest pitch < 0 = rear up, wing yaw (z of wing_L) > 0 = forward."""
import math


def _tail(P, pitch, yaw=(0,) * 5):
    for tn, e, z in zip(TAIL, pitch, yaw): P[tn] = (e, 0, z)


def _crest(P, c, spread=0.0):
    P["crest_L"] = (c, 0, spread); P["crest_R"] = (c, 0, -spread)


def _wings(P, sweep, pitch, phiF, phiH, phiW=0.0, twist=0.0, fold=0.0, roll=0.0):
    P.W.update(fold=fold, phiF=phiF, phiH=phiH, phiW=phiW, twist=twist); P["wing_L"] = (pitch, roll, sweep); P["wing_R"] = mir(P["wing_L"])


def _aim(P, F, H):
    """aim the plates directly: (span direction, surface normal) in world axes for the _L forewing and hindwing; the _R side is mirrored"""
    P.W.update(fold=0.0, phiF=0.0, phiH=0.0, phiW=0.0, twist=0.0); P.aim = {"wingF_L": F, "wingH_L": H}


def pose_mantle(A):
    """Q1 MANTLE: an owl covering its kill. Prey pinned under both foreclaws, wings arched forward and down into a tent, stare over the top"""
    P = Pose(); P.hips = (0, -0.05, 0.10); P["hips"] = (16, 0, 0); P["spine"] = (6, 0, 0); P["chest"] = (-4, 0, 0)
    P["neck"] = (4, 0, 0); P["neck_1"] = (12, 0, 0); P.S = (1.05, 1.0, 0.97); A.aim_head(P, 16, 0, 9)
    A.paw_at(P, "FL", -0.40, -1.16, 0.10, 14, 10); A.paw_at(P, "FR", 0.40, -1.16, 0.10, 14, -10)
    A.paw_plant(P, "HL", -0.66, 0.85, -14); A.paw_plant(P, "HR", 0.66, 0.85, 14)
    _wings(P, 34, 30, -20, -10, -8, 12); P.aim = {"wingH_L": ((-0.80, 0.35, 0.50), (-0.05, -0.80, 0.60))}; _tail(P, (12, 14, 10, 6, 0), (6, 8, 10, 12, 12)); _crest(P, 14, 10)
    return P


def pose_gale(A):
    """Q2 GALE: reared to full height, both wings thrown forward in one beat"""
    P = Pose(); P.hips = (0, 0.10, 0.06); P["hips"] = (-44, 0, 0); P["spine"] = (-10, 0, 0); P["chest"] = (-6, 0, 0)
    P["neck"] = (14, 0, 0); P["neck_1"] = (14, 0, 0); P.S = (1.0, 0.97, 1.06); A.aim_head(P, 14, 0, 0)
    for l in ("FL", "FR"):
        m = 1.0 if l[1] == "L" else -1.0; bu, bk, bp = LEGS[l]; P[bu] = (-40, 44 * m, 0); P[bk] = (-34, 0, 0); P[bp] = (-18, 0, 0); P.LS[l] = 1.25
    A.paw_plant(P, "HL", -0.60, 0.72, -12); A.paw_plant(P, "HR", 0.60, 0.72, 12)
    _aim(P, ((-0.52, -0.40, 0.76), (0.25, -0.90, -0.30)), ((-0.86, 0.10, 0.36), (0.20, -0.95, 0.10))); _tail(P, (22, 12, 0, -8, -12)); _crest(P, 16, 12)
    return P


def pose_comet(A):
    """Q3 COMET TAIL: keeps today's tail strike but coils it like a scorpion: chest on the ground, rump high, tail arched over the back"""
    P = Pose(); P.hips = (0.0, 0.02, 0.22); P["hips"] = (24, 0, 8); P["spine"] = (6, 0, 8); P["chest"] = (-4, 0, 8)
    P["neck"] = (-4, 0, -4); P["neck_1"] = (-4, 0, -6); P.S = (1.03, 1.03, 0.98); A.aim_head(P, 8, 4, -8)
    A.paw_plant(P, "FL", -0.84, -1.02, -16); A.paw_plant(P, "FR", 0.74, -0.70, 20); A.paw_plant(P, "HL", -0.62, 0.80, -10); A.paw_plant(P, "HR", 0.66, 0.98, 16)
    _aim(P, ((-0.86, 0.10, 0.22), (0.10, -0.55, 0.83)), ((-0.62, 0.70, 0.10), (0.10, -0.30, 0.95)))
    _tail(P, (44, 34, 14, 30, 44), (-4, -2, 0, 0, 0)); _crest(P, -14)
    return P


def pose_flash(A):
    """E1 AURORA FLASH: a moth's startle display. Low wide stance, wings snapped fully open and upright, face-on"""
    P = Pose(); P.hips = (0, 0.02, -0.12); P["hips"] = (-6, 0, 0); P["spine"] = (-2, 0, 0); P["chest"] = (6, 0, 0)
    P["neck"] = (22, 0, 0); P["neck_1"] = (14, 0, 0); P.S = (1.06, 0.98, 0.97); A.aim_head(P, 12, 0, 0)
    A.paw_plant(P, "FL", -0.86, -0.92, -16); A.paw_plant(P, "FR", 0.86, -0.92, 16); A.paw_plant(P, "HL", -0.68, 0.72, -16); A.paw_plant(P, "HR", 0.68, 0.72, 16)
    _aim(P, ((-0.80, 0.10, 0.60), (0.05, -1.0, 0.10)), ((-0.98, 0.15, -0.12), (0.05, -1.0, 0.05))); _tail(P, (30, 26, 20, 12, 6)); _crest(P, 26, 16)
    return P


def pose_feathers(A):
    """E2 FEATHER FAN (yolowen's 2026-11-08 idea: five feathers that stick in the ground): off the ground, banked, wings flung forward at the end of the throw"""
    P = Pose(); P.hips = (0, 0.25, 0.75); P["hips"] = (-26, 16, 0); P["spine"] = (-6, 0, 0); P["chest"] = (-4, 0, 0)
    P["neck"] = (14, 0, 0); P["neck_1"] = (10, 0, 0); P.S = (1.0, 1.03, 1.0); A.aim_head(P, 12, 0, 10)
    for l in ("FL", "FR"):
        m = 1.0 if l[1] == "L" else -1.0; bu, bk, bp = LEGS[l]; P[bu] = (-30, 40 * m, 0); P[bk] = (-30, 0, 0); P[bp] = (-24, 0, 0); P.LS[l] = 1.20
    P["leg_HL"] = (46, 16, 0); P["leg_HL_knee"] = (34, 0, 0); P["leg_HL_paw"] = (56, 0, 0); P["leg_HR"] = (24, -12, 0); P["leg_HR_knee"] = (50, 0, 0); P["leg_HR_paw"] = (40, 0, 0)
    _aim(P, ((-0.86, -0.42, 0.34), (0.16, -0.78, -0.55)), ((-0.90, 0.10, -0.30), (0.10, -0.95, 0.10))); P.aimR = (0, 14, 0); _tail(P, (16, 14, 10, 4, 0), (-8, -14, -18, -18, -14)); _crest(P, 10, 10)
    return P


def pose_lure(A):
    """E3 MOTH TO THE FLAME: airborne, whole body strung out toward a light it has thrown"""
    P = Pose(); P.hips = (0, 0.30, 1.35); P["hips"] = (-34, 0, 0); P["spine"] = (-8, 0, 0); P["chest"] = (-6, 0, 0)
    P["neck"] = (-2, 0, 0); P["neck_1"] = (-2, 0, 0); P.S = (0.95, 1.10, 0.96); A.aim_head(P, -30, 0, 0)
    P.LS["FL"] = 1.45; P.LS["FR"] = 1.15; H = A.fk_point(P, CHAIN["F"], A.G["FL"]["H"])
    A.leg_ik3(P, "FL", (H.x + 0.05, H.y - 1.45, H.z + 0.95), -62, 0, 0); H = A.fk_point(P, CHAIN["F"], A.G["FR"]["H"])
    A.leg_ik3(P, "FR", (H.x + 0.20, H.y - 0.80, H.z - 0.10), -10, 0, 0)
    P["leg_HL"] = (62, 10, 0); P["leg_HL_knee"] = (18, 0, 0); P["leg_HL_paw"] = (64, 0, 0); P["leg_HR"] = (38, -6, 0); P["leg_HR_knee"] = (34, 0, 0); P["leg_HR_paw"] = (50, 0, 0)
    _aim(P, ((-0.62, 0.50, 0.62), (0.55, -0.35, 0.76)), ((-0.62, 0.76, -0.12), (0.35, 0.10, 0.93))); _tail(P, (10, 6, 6, 8, 8), (-4, -6, -8, -8, -6)); _crest(P, -16)
    return P


REST_WING = {}


def read_rest(A):
    """call once: remember where the wing meshes sit in the rest pose"""
    if A.rig.animation_data: A.rig.animation_data.action = None
    for pb in A.rig.pose.bones: pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    for n in PLATES: REST_WING[n] = bpy.data.objects["GAME_" + n].matrix_world.copy()


POSES = {"mantle": pose_mantle, "gale": pose_gale, "comet": pose_comet, "flash": pose_flash, "feathers": pose_feathers, "lure": pose_lure}


def _plate_frame(n):
    """rest-pose span direction (root to far end) and upward surface normal of a wing plate, from its mesh"""
    o = bpy.data.objects["GAME_" + n]
    rig = bpy.data.objects[RIG]; b = rig.data.bones[n]; root = np.array(b.head_local)
    co = np.array([(REST_WING[n] @ v.co)[:] for v in o.data.vertices]); d = co - root; r = np.linalg.norm(d, axis=1)
    span = Vector(d[r > 0.75 * r.max()].mean(0)); u, sv, vt = np.linalg.svd(co - co.mean(0), full_matrices=False); nr = Vector(vt[2])
    return span, (nr if nr.z > 0 else -nr)


def apply_pose(A, P):
    ad = A.rig.animation_data
    if ad: ad.action = None
    for b, (loc, q) in A.resolve(P).items():
        pb = A.rig.pose.bones[b]; pb.rotation_mode = "QUATERNION"; pb.location = loc; pb.rotation_quaternion = q; pb.scale = (1, 1, 1)
    A.rig.pose.bones["hips"].scale = P.S
    for leg, (bu, _, _) in LEGS.items(): A.rig.pose.bones[bu].scale = (P.LS[leg],) * 3
    bpy.context.view_layer.update()
    for b, (sp, nr) in getattr(P, "aim", {}).items():
        for side, k in (("_L", 1.0), ("_R", -1.0)):
            n = b[:-2] + side; pb = A.rig.pose.bones[n]; s0, n0 = _plate_frame(n)
            T = lambda a, c: Matrix((a.normalized(), (c - a * c.dot(a) / a.length_squared).normalized(), a.normalized().cross((c - a * c.dot(a) / a.length_squared).normalized()))).transposed()
            Rw = T(Vector((sp[0] * k, sp[1], sp[2])), Vector((nr[0] * k, nr[1], nr[2]))) @ T(s0, n0).transposed()
            pb.matrix = Matrix.Translation(pb.head) @ (Anim._rot(getattr(P, "aimR", (0, 0, 0))) @ Rw @ A.M[n]).to_4x4(); bpy.context.view_layer.update()
