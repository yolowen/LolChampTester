"""pose_ideas_w.py - six still poses for the W redesign (inspiration only, 2026-12-22). Loaded by pose_ideas_render.py when "w" is among its arguments.
Every idea still takes flight, because Nosedive (Q in the air) needs it. Kit faces -Y, _L is at -X. Never saves the .blend."""


def _air_legs(P, fore=((-34, 40), (-34, 40)), knee=(-40, -40), hind=((46, 14), (34, 10)), hknee=(40, 46), hpaw=(52, 44), ls=1.0):
    for l, (a, b), k in zip(("FL", "FR"), fore, knee): m = 1.0 if l[1] == "L" else -1.0; bu, bk, bp = LEGS[l]; P[bu] = (a, b * m, 0); P[bk] = (k, 0, 0); P[bp] = (-20, 0, 0); P.LS[l] = ls
    for l, (a, b), k, w in zip(("HL", "HR"), hind, hknee, hpaw): m = 1.0 if l[1] == "L" else -1.0; P["leg_" + l] = (a, b * m, 0); P["leg_" + l + "_knee"] = (k, 0, 0); P["leg_" + l + "_paw"] = (w, 0, 0)


def pose_updraft(A):
    """W1: the end of one enormous downbeat, body shooting straight up out of it"""
    P = Pose(); P.hips = (0, 0.25, 1.30); P["hips"] = (-50, 0, 0); P["spine"] = (-8, 0, 0); P["chest"] = (-6, 0, 0); P["neck"] = (18, 0, 0); P["neck_1"] = (14, 0, 0); A.aim_head(P, 18, 0, 6)
    _air_legs(P, ((-30, 30), (-22, 34)), (-60, -52), ((66, 12), (14, 16)), (8, 72), (62, 40), 1.08)
    _aim(P, ((-0.86, -0.34, -0.38), (-0.30, -0.45, 0.84)), ((-0.84, 0.16, -0.52), (-0.42, -0.35, 0.84))); _tail(P, (-10, -6, 0, 6, 8), (4, 6, 8, 8, 6)); _crest(P, -10); return P


def pose_roll(A):
    """W2: on its side in the middle of a corkscrew, one wing to the sky and one to the ground"""
    P = Pose(); P.hips = (0, 0.20, 1.75); P["hips"] = (-6, 62, 0); P["spine"] = (-4, 10, 0); P["chest"] = (-4, 10, 0); P["neck"] = (8, 0, 0); P["neck_1"] = (8, 0, 0); A.aim_head(P, 8, 26, 8)
    _air_legs(P, ((-46, 20), (-30, 26)), (-64, -50), ((62, 6), (50, 6)), (30, 44), (58, 52))
    _aim(P, ((-0.93, 0.10, 0.34), (0.30, -0.30, 0.90)), ((-0.80, 0.56, 0.16), (0.14, -0.20, 0.97))); P.aimR = (0, 72, 0); _tail(P, (8, 8, 6, 4, 0), (-10, -14, -16, -14, -10)); _crest(P, -14); return P


def pose_silent(A):
    """W3: a long, low, soundless glide, eyes on the prey, the back half already gone"""
    P = Pose(); P.hips = (0, 0.35, 1.10); P["hips"] = (4, 0, 0); P["spine"] = (-2, 0, 0); P["chest"] = (-2, 0, 0); P["neck"] = (4, 0, 0); P["neck_1"] = (6, 0, 0); A.aim_head(P, 6, 0, 8)
    _air_legs(P, ((-62, 12), (-50, 14)), (-30, -44), ((74, 6), (66, 6)), (14, 24), (62, 58), 1.05)
    _aim(P, ((-0.96, -0.10, 0.26), (0.24, -0.34, 0.91)), ((-0.84, 0.52, 0.10), (0.10, -0.22, 0.97))); _tail(P, (-4, -2, 0, 2, 4), (4, 6, 8, 8, 8)); _crest(P, -18); return P


def pose_dust(A):
    """W4: climbing away over its shoulder, wings thrown up, shaking the glittering dust off them"""
    P = Pose(); P.hips = (0, 0.20, 1.45); P["hips"] = (-22, -18, 0); P["spine"] = (-6, 0, -6); P["chest"] = (-6, 0, -6); P["neck"] = (12, 0, -6); P["neck_1"] = (10, 0, -6); A.aim_head(P, 12, -6, -10)
    _air_legs(P, ((-44, 22), (-26, 30)), (-54, -60), ((60, 8), (40, 10)), (18, 44), (60, 46))
    _aim(P, ((-0.74, 0.02, 0.68), (0.20, -0.95, 0.24)), ((-0.93, 0.32, 0.18), (0.10, -0.62, 0.78))); P.aimR = (0, -16, 0); _tail(P, (10, 10, 8, 6, 4), (10, 14, 16, 16, 12)); _crest(P, 12, 10); return P


def pose_lock(A):
    """W5: hanging dead still above the prey, claws open, about to fall on it"""
    P = Pose(); P.hips = (0, 0.70, 2.10); P["hips"] = (-30, 0, 0); P["spine"] = (4, 0, 0); P["chest"] = (8, 0, 0); P["neck"] = (22, 0, 0); P["neck_1"] = (20, 0, 0); A.aim_head(P, 42, 0, 0)
    _air_legs(P, ((-64, 34), (-64, 34)), (-14, -14), ((10, 20), (10, 20)), (50, 50), (20, 20), 1.22)
    _aim(P, ((-0.66, 0.16, 0.73), (0.30, -0.90, 0.30)), ((-0.96, 0.22, 0.16), (0.10, -0.80, 0.58))); _tail(P, (20, 16, 10, 4, 0)); _crest(P, 22, 14); return P


def pose_curtain(A):
    """W6: banking hard round a bend with the aurora pouring off the wings behind it"""
    P = Pose(); P.hips = (0, 0.0, 1.50); P["hips"] = (-10, 34, 0); P["spine"] = (-4, 4, 8); P["chest"] = (-4, 4, 8); P["neck"] = (8, 0, 8); P["neck_1"] = (8, 0, 8); A.aim_head(P, 8, 10, 22)
    _air_legs(P, ((-50, 20), (-40, 24)), (-46, -56), ((64, 8), (52, 8)), (20, 36), (60, 54))
    _aim(P, ((-0.92, -0.12, 0.36), (0.32, -0.36, 0.88)), ((-0.84, 0.46, 0.26), (0.24, -0.30, 0.92))); P.aimR = (0, 36, 0); _tail(P, (4, 4, 4, 4, 4), (-12, -16, -18, -18, -14)); _crest(P, -12); return P


POSES.clear(); POSES.update(updraft=pose_updraft, roll=pose_roll, silent=pose_silent, dust=pose_dust, lock=pose_lock, curtain=pose_curtain)
names = list(POSES) if av[0] == "all" else av[0].split(","); names.sort(key=lambda n: n == "silent")   # last: its fade stays on the materials
DARK = bpy.data.materials.new("foe"); DARK.use_nodes = True; DARK.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.17, 0.15, 0.24, 1); DARK.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5


def foe(p, tilt=(0, 0, 0), s=1.0):
    """a plain training figure, so it is clear what the spell does to an enemy"""
    import mathutils
    R = Matrix.Translation(Vector(p)) @ mathutils.Euler([math.radians(a) for a in tilt]).to_matrix().to_4x4()
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.42 * s, radius2=0.20 * s, depth=1.25 * s); a = bpy.context.object; a.matrix_world = R @ Matrix.Translation((0, 0, 0.62 * s))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=0.29 * s); b = bpy.context.object; b.matrix_world = R @ Matrix.Translation((0, 0, 1.42 * s))
    for o in (a, b): bpy.context.view_layer.objects.active = o; o.data.materials.append(DARK); FX.append(o); [setattr(q, "use_smooth", True) for q in o.data.polygons]


def disc(c, r, col, alpha=0.5, squash=1.0):
    """soft pool of light on the ground"""
    N = 48; V = [Vector((c[0], c[1], 0.025))]; C = [(*mix(col, (1, 1, 1), 0.2), alpha)]
    for q, a in ((0.55, alpha * 0.55), (1.0, 0.0)): V += [Vector((c[0] + r * q * math.sin(TAU * i / N), c[1] + r * q * squash * math.cos(TAU * i / N), 0.025)) for i in range(N)]; C += [(*col, a)] * N
    return mesh(V, [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)] + [(1 + i, 1 + N + i, 1 + N + (i + 1) % N, 1 + (i + 1) % N) for i in range(N)], C)


def curtain(pts, h, lo, hi, alpha=0.8, seed=2, fade=0.25):
    """a hanging sheet of aurora along pts: bright foot, rays that thin out upwards"""
    n = len(pts); K = 10; V, C, F = [], [], []; r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 4)
    for i, p in enumerate(pts):
        u = i / (n - 1); ray = 0.50 + 0.28 * math.sin(41 * u + 2 * math.sin(9 * u) + ph[0]) + 0.22 * math.sin(97 * u + ph[1]); end = min(1, u / fade, (1 - u) / 0.04 if u < 1 else 0); hh = h * (0.72 + 0.28 * ray)
        for k in range(K + 1):
            t = k / K; a = (min(1, t / 0.06) if t < 0.06 else (1 - t) ** 1.35) * (0.35 + 0.85 * ray) * max(0, end); V.append(Vector(p) + Vector((0.10 * math.sin(14 * u + 3 * t), 0.10 * math.cos(11 * u + 2 * t), t * hh))); C.append((*mix(mix(lo, hi, t ** 0.8), (1, 1, 1), 0.10 * (1 - t) ** 3), min(1, a * alpha)))
        if i: b = (K + 1) * (i - 1); F += [(b + k, b + k + 1, b + K + 2 + k, b + K + 1 + k) for k in range(K)]
    return mesh(V, F, C)


def tips():
    """world position of the far end of each forewing"""
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for n in ("wingF_L", "wingF_R"):
        o = bpy.data.objects["GAME_" + n].evaluated_get(dg); root = A.rig.matrix_world @ A.rig.pose.bones[n].head; out.append(max((o.matrix_world @ v.co for v in o.data.vertices), key=lambda q: (q - root).length))
    return out


def fx_updraft():
    for r, a, w, c0, c1 in ((1.25, 1.0, 0.16, (1, 1, 1), GREEN), (2.25, 0.95, 0.26, GREEN, TEAL), (3.35, 0.6, 0.18, TEAL, VIOLET)): ribbon(arc((0, 0, 0.03), r, -179, 179, flat, 90), w, c0, c1, a, up=None, head=0.5); ribbon(arc((0, 0, 0.03), r, 1, 359, flat, 90), w, c1, c0, a, head=0.5)
    for i in range(44): t = TAU * i / 44 + U(-0.05, 0.05); r0 = U(1.2, 2.0); L = U(0.9, 2.0); d = flat(t); ribbon([d * (r0 + L * q) + Vector((0, 0, 0.05 + 0.35 * q * q)) for q in np.linspace(0, 1, 9)], 0.10, GREEN, (TEAL, VIOLET)[i % 2], 0.85, head=0.25)
    for k in range(4): ribbon([Vector(((0.55 + 0.75 * (1 - q)) * math.sin(k * 1.57 + 4.4 * q), 0.15 + (0.55 + 0.75 * (1 - q)) * math.cos(k * 1.57 + 4.4 * q), 0.05 + 2.3 * q)) for q in np.linspace(0, 1, 40)], 0.17, (GREEN, TEAL)[k % 2], VIOLET, 0.75, head=0.2)
    for p, t in (((-2.35, -1.35, 0.55), (28, -38, 0)), ((2.45, -0.95, 0.50), (20, 40, 0)), ((0.55, -3.1, 0.62), (44, 6, 0))): foe(p, t)
    disc((0, 0), 2.0, GREEN, 0.30); motes(burst(150, (0, 0, 0.1), 0.8, 4.0, 0.7), 0.036, [GREEN, TEAL, VIOLET]); light("POINT", (0, -0.6, 0.5), GREEN, 130); light("POINT", (0, 1.4, 0.8), TEAL, 80)


def fx_roll():
    ax = lambda t: Vector((0.0, 5.2 - 6.2 * t, 1.95 + 0.10 * math.sin(3 * t)))
    for k, (c0, c1) in enumerate(((TEAL, GREEN), (VIOLET, PINK))):
        for dr, w, a in ((0.0, 0.30, 0.9), (-0.26, 0.09, 0.7)): ribbon([ax(t) + Vector((math.cos(math.pi * k + 1.25 + (t - 0.80) * 10.5), 0, math.sin(math.pi * k + 1.25 + (t - 0.80) * 10.5))) * ((1.95 + dr) * (0.60 + 0.40 * t)) for t in np.linspace(0, 0.92, 100)], w, c0, c1, a, head=0.90)
    for (x, z, y) in ((-1.05, 1.15, -2.6), (0.95, 2.85, -2.0), (1.35, 0.95, -3.3)):   # shots that go wide
        d = Vector((0.05, 1.0, 0.0)); p = Vector((x, y, z)); ribbon([p + d * q for q in np.linspace(-1.5, 0.35, 24)], 0.22, GOLD, (1, 0.45, 0.2), 1.0, head=0.88); orb(p + d * 0.15, 0.20, GOLD)
    motes([ax(U(0, 1)) + Vector((math.cos(a), 0, math.sin(a))) * U(0.7, 1.9) for a in (U(0, TAU) for _ in range(130))], 0.032, [GREEN, TEAL, PINK]); ribbon([(0.25 * math.sin(3 * q), 4.0 - 5.0 * q, 0.03) for q in np.linspace(0, 1, 30)], 0.30, VIOLET, TEAL, 0.5, up=(1, 0, 0), head=0.85); light("POINT", (0.3, -1.6, 1.6), TEAL, 60); light("POINT", (0, 1.7, 2.0), VIOLET, 90)


def fx_silent():
    for s in (-1, 1):
        for k in range(3): ribbon([(s * (1.9 - 0.45 * k) + 0.10 * math.sin(4 * q + k), 0.5 + 0.35 * k + 3.4 * q, 1.35 - 0.12 * k + 0.12 * math.sin(3 * q)) for q in np.linspace(0, 1, 30)], 0.055, TEAL, VIOLET, 0.55, head=0.1)
    motes([(U(-1.7, 1.7) * (1 - 0.12 * y), y, 1.25 + U(-0.55, 0.65)) for y in (0.5 + abs(random.Random(i).gauss(0, 1.35)) for i in range(230))], 0.034, [TEAL, VIOLET, (0.7, 0.85, 1.0)], 0.9); foe((-0.75, -3.9, 0), (0, 0, 0), 0.95)
    light("SPOT", (0.0, 0.4, 9.5), (0.62, 0.80, 1.0), 5200); LT[-1].data.spot_size = math.radians(46); LT[-1].data.spot_blend = 0.65; LT[-1].data.shadow_soft_size = 0.05


def fx_dust():
    T = tips(); g = random.Random(5); cols = [GOLD, (1.0, 0.85, 0.55), PINK, GREEN]
    P = []
    for i in range(1300): q = g.random() ** 0.8; s = T[i % 2].lerp(Vector((0, 0.5, 1.9)), g.random()); P.append((s.x * (1 + 0.15 * q) + g.gauss(0, 0.16 + 0.35 * q), s.y + 3.6 * q + g.gauss(0, 0.12), max(0.04, s.z - 2.3 * q ** 1.3 + g.gauss(0, 0.18))))
    motes(P, 0.026, cols, 0.95, 4); motes([(g.gauss(0, 1.2), 1.0 + 3.6 * g.random(), 0.04 + 0.5 * g.random()) for _ in range(260)], 0.036, cols, 0.9, 8)
    for k, t in enumerate(T):
        for j in range(3): s = t.lerp(Vector((0, 0.5, 1.9)), 0.22 * j); ribbon([(s.x * (1 + 0.12 * q) + 0.08 * math.sin(5 * q + j), s.y + 3.4 * q, max(0.06, s.z - 2.1 * q ** 1.4)) for q in np.linspace(0, 1, 34)], 0.16 - 0.03 * j, GOLD, PINK, 0.28, head=0.12)
    for p, r, a in (((-0.5, 1.5), 1.25, 0.45), ((0.6, 2.7), 1.5, 0.5), ((-0.2, 4.0), 1.35, 0.4)): disc(p, r, PINK if r > 1.3 else VIOLET, a * 0.55)
    foe((0.85, 3.0, 0), (0, 0, 0), 0.95); foe((-1.2, 3.9, 0), (0, 0, 0), 0.95); light("POINT", (0, 2.4, 1.1), (1.0, 0.45, 0.55), 85); light("POINT", (0, -1.4, 1.5), (1, 0.8, 0.5), 35)


def fx_lock():
    c = Vector((0, -4.0, 0.03)); foe((c.x, c.y, 0)); red = (1.0, 0.10, 0.30)
    for r, L, w, a in ((1.15, 0.62, 0.15, 1.0), (1.62, 0.34, 0.08, 0.7)):   # corner brackets closing in; no rings round a centre, that would read as an eye
        for k in range(4):
            a0 = math.radians(90 * k); f, h = flat(a0), flat(a0 + math.pi / 2); tip = c + f * r
            for e in (-1, 1): d = (h * e - f).normalized(); ribbon([tip + d * L * 1.15 * q for q in np.linspace(0, 1, 12)], w, (1, 0.75, 0.85), red, a, up=d.cross(Vector((0, 0, 1))), head=0.08)
    for n in ("leg_FL_paw", "leg_FR_paw"):
        p = B(n); m = (p + c) * 0.5 + Vector((0, -0.55, 0.55)); ribbon([p * (1 - t) ** 2 + m * 2 * t * (1 - t) + (c + Vector((0, 0, 1.3))) * t * t for t in np.linspace(0.05, 1, 34)], 0.06, PINK, red, 0.6, head=0.7)
    for k in range(9): t = 0.12 + 0.085 * k; q = B("chest").lerp(c + Vector((0, 0, 0.4)), t); s = 0.30 * (1 - 0.5 * t); [ribbon([q + Vector((e * s, 0.16, 0.16)) * (1 - u) for u in np.linspace(0, 1, 8)], 0.045, PINK, VIOLET, 0.75, head=0.6) for e in (-1, 1)]
    for s in (-1, 1): ribbon(arc((0, 1.0, 2.35), 2.6, s * 22, s * 118, face), 0.07, PINK, VIOLET, 0.35)
    disc((c.x, c.y), 1.5, red, 0.22); motes(burst(90, c, 0.8, 2.6, 1.0), 0.032, [PINK, VIOLET, red]); light("POINT", (0, -3.6, 2.1), PINK, 70); light("POINT", (0, -1.2, 1.4), red, 45)


def fx_curtain():
    R_ = 4.0; pt = lambda a: Vector((R_ - R_ * math.cos(a), 0.9 + R_ * math.sin(a), 0.0))   # the bend it has just flown, seen from behind the turn
    main = [pt(math.radians(q)) for q in np.linspace(126, 12, 150)]; curtain(main, 3.4, GREEN, VIOLET, 0.36, 2); curtain([p + (p - Vector((R_, 0.9, 0))).normalized() * 0.32 for p in main], 2.8, TEAL, PINK, 0.15, 6)
    ribbon([p + Vector((0, 0, 0.04)) for p in main], 0.20, TEAL, GREEN, 1.0, head=0.8)
    foe((2.6, 2.0, 0), (0, 0, 0), 0.95); foe((-0.4, 5.6, 0), (0, 0, 0), 0.95); motes([p + Vector((U(-.4, .4), U(-.4, .4), U(0, 2.8))) for p in main for _ in range(2)], 0.030, [GREEN, TEAL, PINK]); light("POINT", (1.2, 2.6, 1.3), GREEN, 150); light("POINT", (4.2, 4.6, 1.5), VIOLET, 130)


CAMS.update(updraft=(28, 5, 11.6, (0, -0.4, 1.62), 35), roll=(52, 5, 14.2, (0, 0.55, 2.15), 35), silent=(56, 15, 12.0, (0, 0.25, 0.95), 35), dust=(58, 9, 14.0, (0, 0.95, 1.95), 35), lock=(66, 7, 14.2, (0, -1.15, 2.15), 35), curtain=(42, 11, 15.5, (1.5, 1.7, 1.55), 35))
GCAM = (180, 56, 19.0, (0, 0.0, 0.8), 45)


def ghost(on):
    """silent flight only: the body dissolves from the hips back"""
    for m in {s.material for o in bpy.data.collections["GAME"].objects for s in getattr(o, "material_slots", []) if s.material}:
        nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output); src = out.inputs[0].links[0].from_socket
        g = nt.nodes.new("ShaderNodeNewGeometry"); x = nt.nodes.new("ShaderNodeSeparateXYZ"); z = nt.nodes.new("ShaderNodeTexNoise"); z.inputs["Scale"].default_value = 9; ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 1.1
        r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0.55; r.inputs["From Max"].default_value = 1.75; r.inputs["To Max"].default_value = 0.93; t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); L = nt.links.new
        L(g.outputs["Position"], x.inputs[0]); L(g.outputs["Position"], z.inputs["Vector"]); L(z.outputs[0], ad.inputs[0]); L(x.outputs[1], ad.inputs[2]); L(ad.outputs[0], r.inputs[0]); L(r.outputs[0], mx.inputs[0]); L(src, mx.inputs[1]); L(t.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0]); m.surface_render_method = "DITHERED"
