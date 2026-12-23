"""pose_ideas_render.py - night-scene stills of the Q / E inspiration poses. BACKGROUND Blender, never saves the .blend.
  blender.exe -b kit_champion_lowpoly.blend --python scripts/pose_ideas_render.py -- <pose,pose|all> <out dir> [percent] [game] [w]   (w = the W ideas in pose_ideas_w.py instead of Q / E)"""
import bpy, sys, os, math, random
import numpy as np
from mathutils import Vector, Matrix
R = r"C:\Champ Tester\scripts"
for f in ("kit_lib.py", "anim_lib.py", "pose_ideas_lib.py"): exec(open(os.path.join(R, f), encoding="utf-8").read())
av = sys.argv[sys.argv.index("--") + 1:]; names = list(POSES) if av[0] == "all" else [n for n in av[0].split(",")]; OUT = av[1]; PCT = int(av[2]) if len(av) > 2 else 50; GAME = "game" in av
os.makedirs(OUT, exist_ok=True); sc = bpy.context.scene; A = Anim(); read_rest(A)
for c in bpy.data.collections: c.hide_render = c.name not in ("GAME", "Collection")
for n in ("Ground", "LD_fill", "LD_key", "LD_rim"): bpy.data.objects[n].hide_render = True
GREEN, TEAL, VIOLET, PINK, GOLD = (0.10, 1.0, 0.38), (0.05, 0.75, 0.95), (0.42, 0.16, 1.0), (1.0, 0.18, 0.62), (1.0, 0.72, 0.30)
mix = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
FX = []; LT = []

def sky():
    W, H = 4096, 2048; az = np.linspace(0, 2 * np.pi, W, endpoint=False)[None, :]; el = np.linspace(-np.pi / 2, np.pi / 2, H)[:, None]; rng = np.random.default_rng(4)
    im = np.zeros((H, W, 3)); t = np.clip(el / 1.2, 0, 1); im += np.array([0.010, 0.014, 0.040]) * (1 - t)[..., None] + np.array([0.003, 0.003, 0.012]) * t[..., None]
    for k, (h0, a, L, lo, hi, st) in enumerate([(0.10, 0.07, 0.24, GREEN, VIOLET, 0.13), (0.26, 0.09, 0.30, TEAL, VIOLET, 0.09), (0.42, 0.08, 0.26, GREEN, PINK, 0.06)]):
        p = rng.uniform(0, 6.28, 9); h = h0 + a * (np.sin(2 * az + p[0]) + 0.5 * np.sin(5 * az + p[1]) + 0.25 * np.sin(11 * az + p[2]))
        ray = 0.55 + 0.25 * np.sin(37 * az + 3 * np.sin(4 * az) + p[3]) + 0.2 * np.sin(83 * az + 2 * np.sin(7 * az) + p[4]); big = np.clip(0.5 + 0.6 * np.sin(3 * az + p[5]), 0.1, 1)
        d = el - h; g = np.where(d > 0, np.exp(-d / L), np.exp(d / 0.03)) * ray * big * st; q = np.clip(d / 0.5, 0, 1)[..., None]
        im += g[..., None] * (np.array(lo) * (1 - q) + np.array(hi) * q)
    n = 2600; ys = rng.integers(H // 2, H, n); xs = rng.integers(0, W, n); im[ys, xs] += (rng.random(n) ** 5 * 0.9)[:, None]
    img = bpy.data.images.new("sky", W, H, float_buffer=True); img.pixels.foreach_set(np.dstack([im, np.ones((H, W))]).astype(np.float32).ravel()); img.update()
    w = bpy.data.worlds.new("night"); w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = img; bg = nt.nodes["Background"]; nt.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.6; return w

def ground():
    bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 0, 0)); o = bpy.context.object; m = bpy.data.materials.new("wet_rock"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.022, 0.026, 0.048, 1); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 26; n.inputs["Detail"].default_value = 8
    r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = 0.22; r.inputs["To Max"].default_value = 0.75; nt.links.new(n.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); o.data.materials.append(m); return o

def glow_mat():
    m = bpy.data.materials.new("glow"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "C"; e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = 1.7
    t = nt.nodes.new("ShaderNodeBsdfTransparent"); x = nt.nodes.new("ShaderNodeMixShader"); o = nt.nodes.new("ShaderNodeOutputMaterial"); L = nt.links.new
    L(a.outputs[0], e.inputs[0]); L(a.outputs[1], x.inputs[0]); L(t.outputs[0], x.inputs[1]); L(e.outputs[0], x.inputs[2]); L(x.outputs[0], o.inputs[0]); m.surface_render_method = "BLENDED"; m.use_backface_culling = False; return m

def mesh(v, f, c):
    me = bpy.data.meshes.new("fx"); me.from_pydata([tuple(p) for p in v], [], f); at = me.color_attributes.new("C", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.array(c, dtype=np.float32).ravel()); me.materials.append(GLOW)
    o = bpy.data.objects.new("fx", me); sc.collection.objects.link(o); o.visible_shadow = False; FX.append(o); return o

def ribbon(pts, width, c0, c1, alpha=1.0, up=None, soft=True, head=0.5):
    """tapered light ribbon through pts; bright core, transparent edges; `up` = width direction (default: faces the camera); head = where it is brightest"""
    n = len(pts); pts = [Vector(p) for p in pts]; V, F, C = [], [], []
    for i, p in enumerate(pts):
        u = i / (n - 1); t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); w = Vector(up) if up else t.cross((CAM - p).normalized()).normalized()
        k = (min(u / head, (1 - u) / (1 - head)) if 0 < head < 1 else (u if head >= 1 else 1 - u)); k = max(0.0, k) ** 0.7; col = mix(c0, c1, u); core = mix(col, (1, 1, 1), 0.38)
        for s, cc, a in ((-1, col, 0), (-0.35, col, 0.45), (0, core, 1), (0.35, col, 0.45), (1, col, 0)): V.append(p + w * s * width * k * 0.5); C.append((*cc, a * alpha * min(1, k * 1.6)))
        if i: b = 5 * (i - 1); F += [(b + j, b + j + 1, b + j + 6, b + j + 5) for j in range(4)]
    return mesh(V, F, C)

def motes(ps, size, cols, alpha=0.95, seed=1, moth=False):
    rnd = random.Random(seed); V, F, C = [], [], []
    for p in ps:
        p = Vector(p); d = (CAM - p).normalized(); x = d.cross(Vector((0, 0, 1))).normalized(); y = x.cross(d); r = rnd.uniform(0, 6.28); x, y = x * math.cos(r) + y * math.sin(r), y * math.cos(r) - x * math.sin(r)
        s = size * rnd.uniform(0.35, 1.5); c = mix(rnd.choice(cols), (1, 1, 1), 0.25); b = len(V)
        if moth: q = [(0, -.5), (-1.3, .9), (-1.0, -.3), (-.6, -1.0), (1.3, .9), (1.0, -.3), (.6, -1.0), (0, .4)]; fs = [(7, 1, 2, 0), (0, 2, 3), (7, 0, 5, 4), (0, 6, 5)]
        else: q = [(0, 1.5), (-.6, 0), (0, -1.5), (.6, 0)]; fs = [(0, 1, 2, 3)]
        V += [p + x * a * s + y * h * s for a, h in q]; F += [tuple(b + i for i in g) for g in fs]; C += [(*c, alpha)] * len(q)
    return mesh(V, F, C)

def orb(p, r, col):
    V, F, C = [Vector(p)], [], [(1, 1, 1, 1)]; d = (CAM - V[0]).normalized(); x = d.cross(Vector((0, 0, 1))).normalized(); y = x.cross(d); N = 48
    for q, a, w in ((0.35, 1, 0.8), (0.6, 0.55, 0.2), (1, 0, 0)):
        V += [V[0] + (x * math.cos(TAU * i / N) + y * math.sin(TAU * i / N)) * r * q for i in range(N)]; C += [(*mix(col, (1, 1, 1), w), a)] * N
    F = [(0, 1 + i, 1 + (i + 1) % N) for i in range(N)] + [(1 + k * N + i, 1 + (k + 1) * N + i, 1 + (k + 1) * N + (i + 1) % N, 1 + k * N + (i + 1) % N) for k in range(2) for i in range(N)]; return mesh(V, F, C)

def light(kind, p, col, e, size=1.5, aim=None):
    l = bpy.data.lights.new("l", kind); l.color = col; l.energy = e; l.specular_factor = 0.0 if kind == "AREA" else (0.0 if "w" in av else 0.6); o = bpy.data.objects.new("l", l); o.location = p; sc.collection.objects.link(o); LT.append(o)
    if kind == "AREA": l.size = size; o.rotation_euler = (Vector(aim or (0, 0, 1.2)) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    else: l.shadow_soft_size = 0.3
    return o

arc = lambda c, r, a0, a1, f, n=40: [Vector(c) + f(math.radians(a0 + (a1 - a0) * i / (n - 1))) * r for i in range(n)]
flat = lambda a: Vector((math.sin(a), -math.cos(a), 0)); face = lambda a: Vector((math.sin(a), 0, math.cos(a)))
B = lambda n, tail=True: (A.rig.matrix_world @ (A.rig.pose.bones[n].tail if tail else A.rig.pose.bones[n].head)).copy()
rnd = random.Random(7); U = rnd.uniform
burst = lambda n, c, lo, hi, up=0.4: [Vector(c) + Vector((math.sin(a) * r, -math.cos(a) * r, U(0, up) * r)) for a, r in ((U(0, TAU), U(lo, hi)) for _ in range(n))]

def fx_mantle():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(0, -1.12, 0.10)); o = bpy.context.object; o.scale = (0.62, 0.40, 0.22); FX.append(o); bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("prey"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.05, 0.05, 0.08, 1); o.data.materials.append(m)
    for s in (-1, 1):
        for k in range(3): x = s * (0.30 + 0.13 * k); ribbon([(x + s * 0.10 * t * t * (k + 1), -1.36 - 1.75 * t, 0.03) for t in np.linspace(0, 1, 14)], 0.15, GREEN, TEAL, 1.0, up=(1, 0, 0), head=0.12)
    ribbon(arc((0, -1.1, 0.03), 1.75, -150, 150, flat), 0.13, VIOLET, GREEN, 0.8, up=None); ribbon(arc((0, -1.1, 0.03), 2.5, -120, 120, flat), 0.07, GREEN, VIOLET, 0.5)
    motes(burst(90, (0, -1.1, 0.05), 0.7, 3.0, 0.5), 0.035, [GREEN, TEAL, VIOLET]); light("POINT", (0, -1.7, 0.45), GREEN, 95)

def fx_gale():
    for k, (y, h, a) in enumerate([(-1.55, 1.15, 0.95), (-2.75, 1.55, 0.80), (-4.15, 1.95, 0.60)]):
        for j, x in enumerate((-0.75, 0.0, 0.75)):
            c = [Vector((x * (1 + 0.35 * k), y + 0.35 * abs(j - 1) - 0.62 * h * (math.cos(t) - 0.55), 1.75 + h * math.sin(t))) for t in np.linspace(-1.25, 1.25, 40)]
            ribbon(c, 0.42 + 0.10 * k, (GREEN, TEAL, VIOLET)[k], (TEAL, VIOLET, PINK)[k], a * (1.0 if j == 1 else 0.45))
    for _ in range(30): x, z, y = U(-1.5, 1.5), U(0.5, 3.2), U(-3.6, -1.3); ribbon([(x * (1 + 0.12 * t), y - 1.5 * t, z) for t in np.linspace(0, 1, 8)], 0.035, TEAL, GREEN, 0.55, head=0.8)
    motes([(U(-2.0, 2.0), U(-5.5, -1), U(0.05, 3.6)) for _ in range(120)], 0.03, [GREEN, VIOLET, PINK]); ribbon(arc((0, -0.4, 0.03), 1.9, -80, 80, flat), 0.10, GREEN, TEAL, 0.6); light("POINT", (0, -2.2, 1.7), TEAL, 90)

def fx_comet():
    tip = B("tail_4") + (B("tail_4") - B("tail_4", False)).normalized() * 0.85
    path = [(tip.x, 3.9, 0.35), (tip.x, 4.1, 1.5), (tip.x, 3.6, 2.8), (tip.x, 2.4, 3.7), (tip.x, 1.15, 3.65), (tip.x, tip.y + 0.55, tip.z + 1.05), tuple(tip)]; key = [(i / 6, p) for i, p in enumerate(path)]
    P = [Vector([crom(t, [(k, p[a]) for k, p in key]) for a in range(3)]) for t in np.linspace(0, 1, 60)]
    ribbon(P, 0.48, VIOLET, PINK, 0.80, head=0.90); ribbon([p + Vector((0.16, 0.05, 0.16)) for p in P[8:]], 0.16, TEAL, GREEN, 0.9, head=0.9); ribbon([p + Vector((-0.18, 0, -0.14)) for p in P[14:]], 0.13, GREEN, VIOLET, 0.8, head=0.9)
    orb(tip, 0.42, PINK); motes([p + Vector((U(-.35, .35), U(-.35, .35), U(-.4, .3))) for p in P[6:] for _ in range(2)], 0.035, [PINK, VIOLET, TEAL])
    for r, a in ((1.0, 0.75), (1.7, 0.45)): ribbon(arc((-0.25, -2.2, 0.03), r, -165, 165, flat), 0.10, PINK, VIOLET, a)
    light("POINT", tip, PINK, 130); light("POINT", (0, 2.6, 2.6), VIOLET, 60)

def fx_flash():
    for r, a, w in ((2.55, 0.30, 0.22), (3.25, 0.55, 0.30), (4.1, 0.32, 0.22)):
        for s in (-1, 1): ribbon(arc((0, 0.5, 1.35), r, s * 14, s * 104, face), w, GREEN, PINK, a)
    for i in range(34): t = math.radians(-105 + 210 * i / 33 + U(-2, 2)); r0 = U(2.6, 3.3); ribbon([Vector((0, 0.6, 1.35)) + face(t) * (r0 + U(0.9, 1.0) * q * 2.4) for q in np.linspace(0, 1, 8)], 0.07, mix(GREEN, PINK, abs(t) / 1.9), VIOLET, 0.7, head=0.15)
    motes([q for q in [(U(-4.2, 4.2), U(-3.0, 0.2), abs(random.Random(i).gauss(1.4, 1.1)) + 0.05) for i in range(330)] if abs(q[0]) > 1.0 or q[2] > 2.6], 0.032, [GREEN, TEAL, PINK, GOLD]); light("POINT", (0, -2.4, 0.5), GREEN, 22); light("POINT", (0, 1.3, 1.6), VIOLET, 160)

def fx_feathers():
    c = Vector((0, -0.6, 1.75))
    for k, a in enumerate((-52, -26, 0, 26, 52)):
        d = (flat(math.radians(a)) + Vector((0, 0, -0.42))).normalized(); r = 2.0 + 0.25 * (2 - abs(k - 2)); p0 = c + d * r; col = (VIOLET, TEAL, GREEN, TEAL, PINK)[k]; w = d.cross(Vector((0, 0, 1))).normalized()
        ribbon([p0 + d * 1.15 * t for t in np.linspace(0, 1, 24)], 0.52, col, col, 0.95, head=0.42); ribbon([p0 + d * (1.5 * t - 0.25) for t in np.linspace(0, 1, 16)], 0.10, (1, 1, 1), col, 1.0, head=0.8)
        for s_ in (-1, 1):
            for q in np.linspace(0.12, 0.72, 7): b = p0 + d * 1.15 * q; ribbon([b + (w * s_ * 0.9 - d * 0.75) * 0.30 * (1 - abs(q - 0.4)) * t for t in np.linspace(0, 1, 6)], 0.07, (1, 1, 1), col, 0.8, head=0.25)
        ribbon([c + d * (0.7 + (r - 0.6) * t) + Vector((0, 0, 0.25 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 20)], 0.12, GREEN, col, 0.7, head=0.85)
        g = c + d * ((0.03 - c.z) / d.z); ribbon(arc((g.x, g.y, 0.03), 0.38, -178, 178, flat, 40), 0.06, col, col, 0.85)
    motes([c + (flat(math.radians(U(-62, 62))) + Vector((0, 0, U(-0.5, 0.15)))) * U(1.0, 4.2) for _ in range(150)], 0.032, [GREEN, TEAL, PINK]); light("POINT", (0, -2.3, 1.5), TEAL, 90)

def fx_lure():
    p = B("leg_FL_paw"); O = p + Vector((0.30, -0.95, 0.55)); orb(O, 0.62, GOLD); orb(O, 0.24, (1, 0.95, 0.8))
    for k in range(5):
        q0 = O; q3 = Vector((0.5 * math.sin(k * 2.1), 1.8 + 0.5 * k, 1.5 + 0.55 * k)); q1 = O + Vector((0.9 * math.cos(k * 1.7), 0.7, 0.9 * math.sin(k * 1.9))); q2 = Vector((1.5 * math.cos(k * 1.3 + 0.5), 0.4, 2.2 + 1.2 * math.sin(k * 1.3)))
        ribbon([q0 * (1 - t) ** 3 + q1 * 3 * t * (1 - t) ** 2 + q2 * 3 * t * t * (1 - t) + q3 * t ** 3 for t in np.linspace(0, 1, 46)], 0.12, GOLD, (GREEN, PINK, TEAL, VIOLET, GREEN)[k], 0.8, head=0.2)
    motes([O + Vector((U(-1, 1), U(-1, 1), U(-1, 1))).normalized() * U(0.7, 2.2) for _ in range(26)], 0.075, [GOLD, (1, 0.9, 0.7)], 0.95, 3, True); motes([O + Vector((U(-2, 2), U(-1.5, 5), U(-2.6, 1.6))) for _ in range(120)], 0.028, [GOLD, GREEN, PINK])
    light("POINT", O, GOLD, 190); ribbon(arc((0, 0.4, 0.03), 1.6, -170, 170, flat), 0.08, GOLD, VIOLET, 0.35)

#        azimuth, elevation, distance, target, lens
CAMS = {"mantle": (24, 6, 8.3, (0, -0.35, 0.95), 35), "gale": (48, 5, 10.2, (-0.1, -1.15, 1.80), 35), "comet": (62, 9, 10.0, (0, 0.65, 1.62), 35),
        "flash": (7, 3, 9.6, (0, 0, 1.55), 35), "feathers": (36, 5, 10.6, (0, -1.05, 1.55), 35), "lure": (58, -1, 11.0, (0, -0.55, 2.30), 35)}
GCAM = (180, 56, 17.0, (0, -0.4, 1.0), 45)
def lit_wings(k):
    """for these stills only: the aurora on the wings glows a little"""
    nt = bpy.data.materials["M_Game_Wing"].node_tree; img = next(n for n in nt.nodes if n.type == "TEX_IMAGE"); out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output); src = out.inputs[0].links[0].from_socket
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[1].default_value = k; a = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(img.outputs[0], e.inputs[0]); nt.links.new(src, a.inputs[0]); nt.links.new(e.outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], out.inputs[0])
lit_wings(0.42); GLOW = glow_mat(); GR = ground(); NIGHT = sky(); BLACKW = bpy.data.worlds.new("black"); BLACKW.use_nodes = True; BLACKW.node_tree.nodes["Background"].inputs[1].default_value = 0
BLK = bpy.data.materials.new("blk"); BLK.use_nodes = True; BLK.node_tree.nodes.clear(); _o = BLK.node_tree.nodes.new("ShaderNodeOutputMaterial"); _e = BLK.node_tree.nodes.new("ShaderNodeEmission"); _e.inputs[0].default_value = (0, 0, 0, 1); BLK.node_tree.links.new(_e.outputs[0], _o.inputs[0])
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1600, 1000, PCT; sc.eevee.taa_render_samples = 48 if PCT > 60 else 16; sc.render.image_settings.file_format = "PNG"
try: sc.eevee.use_raytracing = True
except Exception as x: print("RT", x)
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = 0.35; sc.camera.data.clip_end = 400

def load(p): im = bpy.data.images.load(p, check_existing=False); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def blur(a, s):   # padded, so light at one edge does not wrap round to the other
    m = int(3 * s) + 1; H0, W0 = a.shape[:2]; a = np.pad(a, ((m, m), (m, m), (0, 0))); h, w = a.shape[:2]; fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; g = np.exp(-2 * (np.pi * s) ** 2 * (fy ** 2 + fx ** 2)); return np.dstack([np.fft.irfft2(np.fft.rfft2(a[..., i]) * g, (h, w)) for i in range(3)])[m:m + H0, m:m + W0]
def shot(path):
    sc.world = NIGHT; sc.render.filepath = path; bpy.ops.render.render(write_still=True); a = load(path); tmp = path[:-4] + "_g.png"; keep = [(o, i, s.material) for o in list(bpy.data.collections["GAME"].objects) + [GR] + [x for x in FX if x.data.materials[0] != GLOW] for i, s in enumerate(o.material_slots)]
    sc.world = BLACKW; e = sc.view_settings.exposure
    for o, i, _ in keep: o.material_slots[i].material = BLK
    sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); g = load(tmp)[..., :3] ** 2.2; os.remove(tmp)
    for o, i, m in keep: o.material_slots[i].material = m
    k = a.shape[1] / 1600; gl = 0.55 * blur(g, 5 * k) + 0.75 * blur(g, 18 * k) + 0.95 * blur(g, 60 * k); b = 1 - (1 - a[..., :3] ** 2.2) * (1 - np.clip(gl, 0, 1))
    h, w = b.shape[:2]; yy, xx = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; b *= (1 - 0.30 * np.clip(xx ** 2 * 0.6 + yy ** 2 * 0.6, 0, 1) ** 1.5)[..., None]; a[..., :3] = np.clip(b, 0, 1) ** (1 / 2.2); a[..., 3] = 1
    im = bpy.data.images.new("o", w, h); im.pixels.foreach_set(a.astype(np.float32).ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)

if "w" in av: exec(open(os.path.join(R, "pose_ideas_w.py"), encoding="utf-8").read())
for n in names:
    for o in FX + LT: bpy.data.objects.remove(o)
    FX.clear(); LT.clear(); apply_pose(A, POSES[n](A)); kit.VIEWS["c"] = GCAM if GAME else CAMS[n]; kit.set_view("c"); bpy.context.view_layer.update(); CAM = sc.camera.matrix_world.translation.copy()
    v = CAM.normalized(); side = v.cross(Vector((0, 0, 1))).normalized()
    light("AREA", CAM * 0.55 + side * 4.0 + Vector((0, 0, 4.5)), (0.92, 0.95, 1.0), 470, 2.0); light("AREA", -v * 6 + side * 5 + Vector((0, 0, 4)), VIOLET, 900, 2.0); light("AREA", -v * 6 - side * 5 + Vector((0, 0, 3)), TEAL, 800, 2.0); light("AREA", CAM * 0.7 - side * 4 + Vector((0, 0, 1)), (0.45, 0.55, 1.0), 60, 4.0)
    globals()["fx_" + n]()
    if "w" in av and GAME: light("SUN", (0, 0, 9), (0.60, 0.72, 1.0), 1.1); LT[-1].rotation_euler = (0.5, 0.3, 0)
    "w" in av and n == "silent" and ghost(True); bpy.context.view_layer.update(); shot(os.path.join(OUT, n + ("_game" if GAME else "") + ".png")); print("DONE", n)
