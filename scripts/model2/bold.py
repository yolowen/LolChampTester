"""bold.py - three bold redesign concepts of Kit on today's skeleton: a = Storm Owl, b = Luna Drake, c = Silk Monarch.
Make a .glb for the game pictures (never saves a .blend):
  blender -b kit_champion_lowpoly.blend --python scripts/model2/bold.py --python scripts/export_web_glb.py -- --look a --model-only --out review/model2/bold/look_a.glb
Save the look into kit_model2_bold.blend: blender -b kit_champion_lowpoly.blend --python scripts/model2/bold.py -- --look a --save
From another script: import bold; bold.build("a") inside an open copy of kit_champion_lowpoly.blend."""
import bpy, sys, os, math, importlib, numpy as np
HERE = r"C:\Champ Tester\scripts\model2"; ROOT = r"C:\Champ Tester"
sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import bold_lib as L; importlib.reload(L)
from bold_lib import *

S = 2048; q_ = 3 / S
def SP(i, j): return (0.5 + j * .125 + q_, i * .25 + q_, 0.5 + (j + 1) * .125 - q_, (i + 1) * .25 - q_)
BODY = (0.004, 0.004, .496, .496); SKULL = (0.004, .504, .216, .716); FACE = (0.002, .722, .278, .998); EYE = (.284, .874, .408, .998); BEAK = (.284, .742, .344, .868); CLAW = (.350, .742, .410, .868); TOE = (.416, .742, .496, .868); ANT = (.416, .874, .496, .998)
XT = [(.224 + i * .092, .504, .224 + i * .092 + .086, .734) for i in range(3)]
FR, HR, TR = (0, .5, 1, 1), (0, .16, 1, .49), (0, 0, 1, .15)
WHITE, SNOW, SHADE = hexc("#f6f8ff"), hexc("#e9eefb"), hexc("#a9b2dc")

# ------------------------------------------------------------------ shared parts
def legs_down(P, N): f = np.tile(A(0, .8, -.45), (len(P), 1)); leg = P[:, 2] < .62; f[leg] = A(0, .15, -1); f[(P[:, 1] < -.55)] = A(0, .45, -.8); return f
def eye(bag, c, r, gaze, w, rect=EYE, bulge=.55):
    g = nz(A(*gaze)); X = nz(np.cross(g, A(0, 0, 1))); U = np.cross(X, g); V, UV, N, F = [A(*c) + g * r * bulge], [((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)], [g], []; n = 14; cx, cy = UV[0]; hx, hy = (rect[2] - rect[0]) / 2 * .97, (rect[3] - rect[1]) / 2 * .97
    for k, q in enumerate((.36, .72, 1.0)):
        for j in range(n): a = 2 * math.pi * j / n; o = X * math.cos(a) + U * math.sin(a); V.append(A(*c) + o * r * q + g * r * bulge * math.sqrt(max(0, 1 - q * q))); N.append(o * q * .8 + g); UV.append((cx + math.cos(a) * hx * q, cy + math.sin(a) * hy * q))
    for j in range(n):
        F.append((0, 1 + j, 1 + (j + 1) % n))
        for k in (0, 1): a = 1 + k * n; F.append((a + j, a + n + j, a + n + (j + 1) % n, a + (j + 1) % n))
    fn = np.cross(V[F[0][1]] - V[0], V[F[0][2]] - V[0])
    if fn @ g < 0: F = [f[::-1] for f in F]
    bag.add(V, F, UV, N, w, 0, True, "eyes")
class Face:
    """The owl face: a radial sheet over an outline; h(x, z) pushes it forward. at(x, z) gives the world place."""
    def __init__(s, c, tilt, outline, h, ext, w):
        t = math.radians(tilt); s.c = A(*c); s.X = A(1, 0, 0); s.F = A(0, -math.cos(t), math.sin(t)); s.U = A(0, math.sin(t), math.cos(t)); s.h, s.ext, s.w = h, ext, w; a = np.radians([o[0] for o in outline]); r = [o[1] for o in outline]; k = np.linspace(0, 1, 200); q = curve(np.stack([a, r], 1), k); s.oa, s.or_ = q[:, 0], q[:, 1]
    def R(s, a): a = np.abs((a + math.pi) % (2 * math.pi) - math.pi); return np.interp(a, s.oa, s.or_)
    def at(s, x, z, d=0): return s.c + s.X * x + s.U * z + s.F * (float(s.h(np.array(x), np.array(z))) + d)
    def uv(s, x, z): return (lerp(FACE[0], FACE[2], .5 + x / s.ext), lerp(FACE[1], FACE[3], .5 + z / s.ext))
    def build(s, bag, n=30, rad=(.16, .32, .47, .62, .76, .88, .96, 1.0), skirt=.16):
        V, UV = [s.at(0, 0)], [s.uv(0, 0)]; F = []
        for r in rad:
            for j in range(n): a = 2 * math.pi * j / n; q = s.R(a) * r; x, z = math.sin(a) * q, math.cos(a) * q; V.append(s.at(x, z)); UV.append(s.uv(x, z))
        for j in range(n): a = 2 * math.pi * j / n; q = s.R(a) * .97; x, z = math.sin(a) * q, math.cos(a) * q; V.append(s.at(x, z, -skirt)); UV.append(s.uv(x, z))
        for j in range(n): F.append((0, 1 + (j + 1) % n, 1 + j))
        for k in range(len(rad)):
            o = 1 + k * n
            for j in range(n): F.append((o + j, o + (j + 1) % n, o + n + (j + 1) % n, o + n + j))
        V = np.array(V); N = np.zeros_like(V)
        for f in F:
            m = np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]])
            for i in f: N[i] += m
        if N[0] @ s.F < 0: N = -N; F = [f[::-1] for f in F]
        bag.add(V, F, UV, N, s.w, tag="face")
    def paint(s, img, eyes, rim, glow1, glow2, er, base=WHITE, seed=1, ring=1.0):
        x0, y0, x1, y1 = [int(round(q * S)) for q in FACE]; h, w = y1 - y0, x1 - x0; z, x = np.meshgrid(((np.arange(h) + .5) / h - .5) * s.ext, ((np.arange(w) + .5) / w - .5) * s.ext, indexing="ij"); a = np.arctan2(x, z); rr = np.hypot(x, z) / s.R(a); ex, ez = eyes; d = np.hypot(np.abs(x) - ex, z - ez); ae = np.arctan2(np.abs(x) - ex, z - ez); c = np.ones((h, w, 3)) * base
        fan = np.sin(ae * 26 + 3 * np.sin(d * 14 + seed)) * .5 + np.sin(ae * 47 + d * 30) * .3; q = ss(er * 1.0, er * 2.2, d); c *= (1 - .09 * (fan > .1) * q)[..., None]
        c = lerp(c, glow1, (np.exp(-((d - er * 1.25) / (er * .55)) ** 2) * .50 * ss(-.5, .6, np.sin(ae) + .2))[..., None]); c = lerp(c, glow2, (np.exp(-((d - er * 1.3) / (er * .5)) ** 2) * .40 * ss(.2, -.8, np.cos(ae)))[..., None])
        for k, v in ((.70, .93),): c = c * np.where(np.abs(rr - k - .012 * np.sin(a * 24)) < .03, v, 1)[..., None]
        c = lerp(c, rim[0], (ss(.84, .90, rr + .03 * np.sin(a * 24)) * .8)[..., None]); c = lerp(c, rim[1], (ss(.95, .97, rr + .02 * np.sin(a * 24 + 1)) * .9)[..., None])
        m = (np.abs(x) < .055 + .10 * np.clip(z - ez + .02, 0, 1)) & (rr < .8); c = np.where(m[..., None], np.minimum(c * 1.0 + .06, 1), c); c = lerp(c, hexc("#2a2048"), (1 - ss(er * ring, er * (ring + .07), d))[..., None]); img[y0:y1, x0:x1] = np.clip(c, 0, 1)

def foot(bag, ankle, bone, toes, r, claw, up=.10, heel=None, hook=.6):
    """toes = [(angle from straight ahead, length)]; big curved claws."""
    w = bw(**{bone: 1}); c = A(*ankle)
    for a, ln in toes + ([(180, heel)] if heel else []):
        d = A(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0); q = r * (.85 if a == 180 else 1); z = lambda k: A(0, 0, k); b = A(c[0], c[1], 0); e = b + d * ln
        tube(bag, [b + z(up * .9) + d * .01, b + d * ln * .42 + z(up * 1.05), b + d * ln * .74 + z(q * 1.05), e + z(q * .95)], [q * 1.0, q * 1.12, q * 1.0, q * .82], TOE, w, 6, True, "feet")
        tube(bag, [e - d * q * .3 + z(q * 1.25), e + d * claw * .40 + z(q * 1.35 + claw * .10), e + d * claw * .78 + z(q * .85), e + d * claw * 1.0 + z(max(.0, q * .8 - claw * hook) - .01)], [q * .66, q * .56, q * .36, 0], CLAW, w, 5, True, "claws", side=(-d[1], d[0], 0))
def beak(bag, face, z0, ln, drop, wd, ht, w, z1=None):
    """Big hooked beak growing out of the face between the eyes."""
    b = face.at(0, z0, -.03); f, u = face.F, face.U; f = nz(f - A(0, 0, f[2] * .8))
    pts = [b, b + f * ln * .40 + u * ht * .02, b + f * ln * .74 - u * drop * .20, b + f * ln * .88 - u * drop * .52, b + f * ln * .84 - u * drop * .82, b + f * ln * .70 - u * drop * 1.04]
    tube(bag, pts, [(wd, ht), (wd * .92, ht * .95), (wd * .74, ht * .80), (wd * .50, ht * .56), (wd * .24, ht * .30), 0], BEAK, w, 8, False, "beak", cap=False, side=(1, 0, 0))
    tube(bag, [b - u * ht * .75, b + f * ln * .34 - u * ht * .95, b + f * ln * .60 - u * ht * 1.05], [(wd * .72, ht * .42), (wd * .52, ht * .34), 0], BEAK, w, 6, False, "beak", side=(1, 0, 0))
def antenna(bag, path, barb, wd, sp, W, n=15, rad=.02, out=(1, 0, 0), back=.75, shaft=ANT, droop=.25):
    """Feathered moth antenna: a rod with two combs of flat barbs; barb = longest barb length."""
    s = np.linspace(0, 1, 9); tube(bag, curve(path, s), [rad * lerp(1, .35, q) for q in s], shaft, W, 5, True, "antennae"); t = np.linspace(.10, .97, n); C = curve(path, t); T = nz(np.gradient(C, axis=0))
    for i in range(n):
        o = nz(A(*out) - T[i] * (A(*out) @ T[i])); up = nz(np.cross(o, T[i])); up = up if up[2] > 0 else -up; ln = barb * (math.sin(math.pi * min(1, t[i] * .92 + .10)) ** .6)
        for k in (-1, 1): d = nz(o * k + T[i] * back - up * droop); feather(bag, C[i], d, up, ln, wd, sp, W, .10, .10, "tuft", tag="antennae", inset=0)

def finish(look, bag, F, H, img, wing):
    """Puts the parts into the game objects and the painted pixels into the game's images."""
    k = bpy.data.objects["GAME_Kit"]; k.data = bag.mesh("GAME_Kit_" + look, ["M_Game_Body"]); bag.weights(k); k.data.update()
    for m in [m for m in k.modifiers if m.type != "ARMATURE"]: k.modifiers.remove(m)
    for n, b in (("GAME_wingF", F), ("GAME_wingH", H)): set_plate(n + "_L", b, False); set_plate(n + "_R", b, True)
    c = bpy.data.objects.get("GAME_Cards")
    if c: bpy.data.objects.remove(c)
    set_image("T_Kit_Game_Albedo", img); set_image("T_Kit_WingTexB", wing)
    t = bag.tris() + 2 * (F.tris() + H.tris()); print("LOOK", look, "triangles", t, bag.log, "F", F.log, "H", H.log); return t

def shawl(bag, lead, trail, z, w, tiers, mat=1):
    """White feathers fanning over the wing root so the folded wing grows out of the shoulder. tiers: (start, length, width, count, sprite), outer first."""
    for r0, ln, wd, nn, sp in tiers:
        for i in range(nn):
            t_ = i / (nn - 1); s_ = .10 + r0; p = lerp(curve(trail, s_)[0], curve(lead, s_)[0], t_); d = nz(p); feather(bag, (p[0], p[1], float(z(p[0], p[1], s_, t_)) + .055 - r0 * .15), (d[0], d[1], .04), (0, 0, 1), ln, wd, sp, w, .10, .14, "leaf", mat=mat, mirror=False, tag="shawl", inset=0)
# ------------------------------------------------------------------ wing painting
def veins(t, s, ts, w=.010):
    o = np.zeros_like(t)
    for k in ts: o = np.maximum(o, 1 - ss(w * .5, w * 1.2, np.abs(t - k - .02 * np.sin(s * 5 + k * 9))))
    return o
def curtains(s, t, ground, defs, ray=.16):
    """defs: (place, height, foot colour, middle colour, top colour, phase, strength, s from, s to). Crisp bright foot, fading upwards like an aurora."""
    c = np.ones(s.shape + (3,)) * ground
    for p, h, a, b, d, ph, g, s0, s1, *sl in defs:
        e = p + (sl[0] if sl else 0) * (s - .5) + .040 * np.sin(6.28 * (s * 1.15 + ph)) + .020 * np.sin(6.28 * (s * 2.7 + ph * 2.3)); q = (t - e) / h; k = ss(0, .05, q) * (1 - ss(.55, 1.0, q)) * ss(s0 - .06, s0 + .04, s) * (1 - ss(s1 - .05, s1 + .08, s)); r = 1 + ray * ss(-.2, .7, np.sin(s * 190 + 7 * np.sin(s * 23 + ph))) * ss(.1, .5, q)
        col = lerp(lerp(a, b, ss(.10, .42, q)[..., None]), d, ss(.45, .95, q)[..., None]); c = lerp(c, np.clip(col * r[..., None], 0, 1), (k * g)[..., None])
    return c

# ------------------------------------------------------------------ a: STORM OWL
def look_a():
    rng = np.random.default_rng(7); bag, F, H = Bag(), Bag(), Bag(); hw = bw(head=1)
    skin = Skin([el((0, -.40, 1.02), (.46, .52, .47), "chest"), el((0, -.72, .84), (.23, .30, .42), "chest", .14, 12), el((.34, -.30, 1.12), (.25, .38, .34), "chest", .10), rc((0, 0, 1.08), (0, .55, 1.02), .37, .23, "spine", .12), el((0, .86, .95), (.25, .42, .27), "hips", .10), rc((0, 1.1, .97), (0, 1.57, .94), .18, .12, "hips", .10),
        rc((0, 1.57, .94), (0, 2.1, 1.046), .12, .10, "tail_0", .06), rc((0, 2.1, 1.046), (0, 2.55, 1.02), .10, .09, "tail_1", .05), rc((0, 2.55, 1.02), (0, 2.78, 1.2), .09, .08, "tail_2", .05), rc((0, 2.78, 1.2), (0, 3.0, 1.26), .08, .05, "tail_3", .04),
        rc((0, -.55, 1.26), (0, -.76, 1.54), .37, .31, "neck", .14), rc((0, -.76, 1.54), (0, -.86, 1.66), .31, .29, "neck_1", .10), rc((0, -.86, 1.66), (0, -1.0, 1.78), .29, .29, "neck_2", .10),
        rc((.42, -.42, .92), (.48, -.38, .44), .23, .13, "leg_FR", .10), rc((.48, -.38, .40), (.494, -.53, .10), .085, .062, "leg_FR_knee", .04), rc((.26, .86, .86), (.43, .74, .42), .20, .095, "leg_HR", .10), rc((.45, .80, .38), (.5, .9, .11), .070, .052, "leg_HR_knee", .04)], 3600)
    skull = Skin([el((0, -1.20, 1.84), (.44, .36, .35), "head"), rc((0, -.98, 1.78), (0, -1.2, 1.80), .29, .33, "head", .1)], 420, .04); skin.unwrap(BODY); skull.unwrap(SKULL)
    # face: wide heart-shaped disc, eyes deep under a heavy brow
    ex, ez, er = .185, .055, .098
    def h(x, z): ax = np.abs(x); d = np.hypot(ax - ex, z - ez); return .07 - .52 * ax ** 2 - .30 * z ** 2 - .085 * np.exp(-(d / .13) ** 2) + .075 * np.exp(-(ax / .055) ** 2) * ss(-.32, .0, z) + .060 * np.exp(-((z - ez - .115 - ax * .30) / .05) ** 2) * ss(.44, .2, ax)
    face = Face((0, -1.60, 1.77), 25, [(0, .31), (22, .40), (48, .52), (80, .475), (115, .44), (150, .40), (180, .37)], h, 1.06, hw); face.build(bag)
    eye(bag, face.at(ex, ez, -.012), er, face.F * .93 + A(.22, 0, .05), hw, bulge=.62); beak(bag, face, .03, .30, .27, .092, .105, hw)
    skin.put(bag, "body"); skull.put(bag, "skull")
    # brow: long stiff feathers from the beak up and out past the disc, like a scowl
    for i, (x, z, ang, ln, wd) in enumerate([(.04, .15, 66, .34, .10), (.10, .19, 62, .44, .12), (.18, .245, 58, .52, .14), (.05, .24, 40, .38, .13)]):
        a = math.radians(ang); d = nz(face.X * math.sin(a) + face.U * math.cos(a) * .62 - face.F * (.30 + .12 * i)); feather(bag, face.at(x, z + .012, .008 + .010 * i), d, face.F * .75 + face.U * .6, ln, wd, SP(0, 1) if i < 3 else SP(0, 0), hw, .10, .10, "blade", tag="brow")
    # disc rim: short dark-tipped feathers flaring outwards
    for k in range(15):
        a = math.radians(34 + k * 10); r = float(face.R(a)); x, z = math.sin(a) * r * .97, math.cos(a) * r * .97; d = nz(face.X * math.sin(a) + face.U * math.cos(a) - face.F * .55); feather(bag, face.at(x, z, -.02), d, face.F * .8 + d * .5, .20, .125, SP(0, 2), hw, .25, .10, "lite", tag="rim")
    ax = [(0, -1.46, 1.84), (0, -1.18, 1.86), (0, -.92, 1.72), (0, -.70, 1.46), (0, -.40, 1.16), (0, -.05, 1.06), (0, .45, 1.00), (0, .95, .95), (0, 1.55, .94), (0, 2.1, 1.04), (0, 2.75, 1.17)]; n = len(ax) - 1
    rows(bag, skull, ax, [dict(t=q / n, n=k, a=(0, 118), L=.30, W=.19, sp=SP(0, 0), lift=.03, curl=.22, R=.9) for q, k in ((.75, 4), (1.1, 5), (1.5, 5))], rng, hw, "crown")
    rows(bag, skin, ax, [dict(t=q / n, n=k, a=(0, m), L=ln, W=wd, sp=sp, lift=lf, curl=.14, down=.5, R=r, prof=pr) for q, k, m, ln, wd, sp, lf, r, pr in (
        (2.0, 6, 175, .34, .22, SP(0, 3), .12, .7, "lite"), (2.45, 6, 175, .38, .25, SP(0, 3), .12, .75, "lite"), (2.95, 6, 165, .44, .29, SP(0, 0), .20, .85, "leaf"), (3.45, 7, 150, .52, .29, SP(1, 1), .20, 1.0, "leaf"), (3.95, 7, 135, .58, .32, SP(1, 2), .18, 1.0, "leaf"), (4.5, 6, 125, .60, .32, SP(1, 1), .16, 1.0, "leaf"),
        (5.15, 5, 110, .54, .30, SP(1, 0), .12, 1.0, "lite"), (5.8, 4, 95, .50, .27, SP(1, 1), .10, 1.0, "lite"), (6.6, 4, 95, .46, .24, SP(1, 0), .10, .8, "lite"), (7.3, 5, 150, .50, .28, SP(1, 1), .16, .6, "leaf"), (7.9, 5, 165, .50, .27, SP(1, 0), .20, .5, "leaf"), (8.4, 5, 165, .52, .27, SP(1, 1), .22, .5, "leaf"), (8.9, 5, 165, .54, .26, SP(1, 0), .22, .5, "leaf"), (9.35, 4, 160, .54, .25, SP(1, 1), .20, .5, "leaf"))], rng, tag="mantle")
    # keel: long hanging chest feathers
    for i, (y, z, m) in enumerate([(-1.02, 1.20, 5), (-1.02, .94, 4), (-.90, .72, 3)]):
        for j in range(m):
            h0 = skin.hit((.10 * j, y - .9, z), (0, 1, 0))
            if h0: p, nr, w = h0; feather(bag, p, nz(A(.16 * j, .22, -1) + nr * .10), nr, .30, .23, SP(0, 0) if i else SP(0, 3), w, .06, .12, "lite", mirror=j > 0, tag="keel")
    # feather trousers, scaly shins, talons
    for a, b, bone, rr in (((.45, -.44, .88), (.48, -.38, .40), "leg_FR", .30), ((.33, .86, .82), (.44, .78, .40), "leg_HR", .22)):
        for i, q in enumerate((.12, .45, .78)):
            for j in range(8):
                t = (j + .5 * (i % 2)) * math.pi / 4; c = lerp(A(*a), A(*b), q); D = A(math.sin(t), math.cos(t), 0); h0 = skin.hit(c + D * .6, -D)
                if h0: p, nr, w = h0; feather(bag, p, nz(A(D[0] * .12, D[1] * .12 + .12, -1)), nr, .31 - .06 * i, rr * (.70 - .06 * i), SP(0, 3) if i < 2 else SP(0, 2), bw(**{bone: 1}) if i else w, .02, .12, "lite", tag="trousers")
    foot(bag, (.494, -.55, 0), "leg_FR_paw", [(-26, .30), (3, .34), (32, .29)], .056, .20, heel=.17); foot(bag, (.505, .86, 0), "leg_HR_paw", [(-26, .23), (3, .26), (32, .22)], .046, .16, heel=.13)
    # antennae: short stiff combs under the brow line
    antenna(bag, [(.16, -1.46, 2.08), (.34, -1.36, 2.18), (.54, -1.12, 2.12), (.68, -.82, 1.94), (.76, -.56, 1.72)], .17, .05, SP(2, 3), bw(crest_R=1), 13, .022, (0, .3, 1))
    # tail: a barred fan
    for i in range(6):
        a = math.radians(i * 13.5 * (1 if i else 0)); d = nz(A(math.sin(a), math.cos(a), .20 - .02 * i)); feather(bag, (.035 * i, 2.62 - .03 * i, 1.13 - .012 * i), d, (0, -.2, 1), 1.22 - .05 * i, .29, SP(2, 0), bw(tail_3=.65, tail_4=.35), .03, .10, "round", mirror=i > 0, tag="tail")
    for i in range(3): a = math.radians(i * 20); feather(bag, (.04 * i, 2.45, 1.10), nz(A(math.sin(a), math.cos(a), .26)), (0, -.2, 1), .66, .28, SP(1, 1), bw(tail_2=.6, tail_3=.4), .05, .12, "leaf", mirror=i > 0, tag="tail")
    # ---- wings: feathered arm, six long finger feathers, storm-aurora sheet behind
    zF = lambda x, y, s=0, t=0: -.06 * x - .07 * y * y; lead = [(0, 0), (.30, .50), (.80, .98), (1.40, 1.26), (1.98, 1.30)]; trail = [(0, 0), (.42, -.03), (.95, .08), (1.50, .28), (2.02, .74)]; wf, wh = bw(wingF_L=1), bw(wingH_L=1)
    lobe(F, lead, trail, 12, 4, FR, lambda x, y, s, t: zF(x, y) - .02, wf)
    wr = A(1.55, 1.0);
    for i in range(6):
        a = math.radians(16 - 7.5 * i); d = A(math.cos(a), math.sin(a), -.06); p = A(1.70 - .05 * i, 1.22 - .10 * i, 0); p[2] = zF(p[0], p[1]) + .02 - .006 * i; feather(F, p, d, (0, 0, 1), 1.22 - .10 * i, .20, SP(2, 1), wf, .03, .08, "blade", side=-.12, mat=1, mirror=False, tag="fingers", inset=0)
    for k, (off, ln, wd, n, sp) in enumerate(((.27, .74, .24, 11, SP(2, 2)), (.14, .60, .23, 11, SP(1, 3)), (.01, .46, .19, 12, SP(0, 3)))):
        for i in range(n):
            s = lerp(.10, .97, i / (n - 1)); c = curve(lead, s)[0]; tg = nz(curve(lead, min(s + .02, 1))[0] - curve(lead, s - .02)[0]); inn = A(tg[1], -tg[0]); p = c + inn * off * min(1, s * 2.2); d = nz(tg * .80 + inn * (.60 - .10 * k)); feather(F, (p[0], p[1], zF(*p) + .025 + .022 * k), (d[0], d[1], .05), (0, 0, 1), ln * lerp(.7, 1, min(1, s * 2)), wd, sp, wf, .08, .08, "lite", mat=1, mirror=False, tag="coverts", inset=0)
    shawl(F, lead, trail, lambda x, y, s, t: zF(x, y) + .02, wf, ((.05, .34, .16, 5, SP(1, 3)), (-.03, .30, .13, 4, SP(0, 0))))
    leadH = [(0, 0), (.45, -.04), (.95, -.16), (1.40, -.44), (1.58, -.86), (1.50, -1.18)]; trailH = [(0, 0), (.08, -.38), (.30, -.82), (.70, -1.16), (1.18, -1.30), (1.50, -1.18)]
    lobe(H, leadH, trailH, 16, 4, HR, lambda x, y, s, t: -.03 - .05 * x, wh)
    # ---- paint
    img = np.ones((S, S, 3)) * .85; ink, teal, green, ind, vio = hexc("#2b2a5c"), hexc("#19b9b4"), hexc("#35e58c"), hexc("#231c56"), hexc("#7a4fe0"); bar = hexc("#7d88bd")
    sprite(img, SP(0, 0), WHITE, seed=1); sprite(img, SP(0, 1), WHITE, .70, ink, .80, seed=2); sprite(img, SP(0, 2), WHITE, .62, hexc("#7f92dc"), .72, seed=3); sprite(img, SP(0, 3), hexc("#dfe7fb"), .60, hexc("#7f92dc"), .74, seed=4)
    sprite(img, SP(1, 0), WHITE, .52, hexc("#8d9ee0"), .80, seed=5); sprite(img, SP(1, 1), WHITE, .50, teal, .60, ind, .86, seed=6); sprite(img, SP(1, 2), WHITE, .50, hexc("#4a6fd8"), .62, ind, .84, seed=7); sprite(img, SP(1, 3), WHITE, .55, hexc("#6f8be0"), .70, seed=8)
    sprite(img, SP(2, 0), WHITE, .50, teal, .80, ind, .90, bars=(hexc("#7a86c8"), 3, .09), seed=9); sprite(img, SP(2, 1), hexc("#dfe9fb"), .55, hexc("#1d8fb0"), .46, ind, .66, bars=(ind, 2, .07), seed=10, shaft=WHITE); sprite(img, SP(2, 2), WHITE, .50, teal, .50, hexc("#25358c"), .78, seed=11); sprite(img, SP(2, 3), green, .60, vio, .7, seed=12)
    eye_sprite(img, EYE); grad_sprite(img, BEAK, [(0, "#4a4f86"), (.35, "#2c2a58"), (1, "#120f2a")], ridge=.28); grad_sprite(img, CLAW, [(0, "#3a3768"), (.5, "#1c1938"), (1, "#0c0a1c")], ridge=.30); grad_sprite(img, TOE, [(0, "#5c639a"), (.6, "#474c86"), (1, "#343768")], side=.5); grad_sprite(img, ANT, [(0, "#e8f0ff"), (1, "#7a4fe0")])
    face.paint(img, (ex, ez), (hexc("#a9b8ee"), hexc("#4b55a8")), vio, green, er)
    def fn(P, N, W):
        n = len(P); shin = np.clip(W[:, BI["leg_FR_knee"]] + W[:, BI["leg_FL_knee"]] + W[:, BI["leg_HR_knee"]] + W[:, BI["leg_HL_knee"]] + sum(W[:, BI[f"leg_{q}_paw"]] for q in ("FL", "FR", "HL", "HR")), 0, 1); k = ss(.45, .6, shin)[:, None]; b = lerp(np.tile(WHITE, (n, 1)), hexc("#565c94"), k); b = b * lerp(.80, 1.0, ss(.35, 1.2, P[:, 2]))[:, None]
        return dict(base=b, tip=lerp(np.tile(hexc("#c2cdf0"), (n, 1)), hexc("#3a3e74"), k), amt=np.full((n, 1), .8), dk=np.full((n, 1), .88), sh=np.full((n, 1), .90))
    paint_skin(img, [skin, skull], fn, legs_down, lambda R: -R[:, 1] + R[:, 2], lambda R: np.where(R[:, 2] < .45, .09, .21), rng)
    wing = np.zeros((1024, 1024, 3)); ground = hexc("#150f48")
    for rect, k in ((FR, 0), (HR, 1), (TR, 0)):
        sl, s, t = region(rect, 1024); j = .05 * np.abs(((s * 5.5 + .3 * k) % 1) - .5) ; T = t + j
        c = curtains(s, T, ground, [(.02, .30, hexc("#7dffb0"), green * .85, teal * .7, .1, 1, .0, 1), (.36, .24, hexc("#58ffd0"), teal, hexc("#2b54c8"), .45, 1, .0, .95), (.64, .30, hexc("#6af0ff"), hexc("#2f6fe0"), vio * .8, .8, .95, .05, 1)]); c = lerp(c, ground * .8, veins(t, s, (.17, .34, .52, .72, .88))[..., None])
        ed = edge_dist(*((lead, trail) if rect is FR else (leadH, trailH)), s, t, "trail" if rect is FR else "all"); c = lerp(c, hexc("#8a3fd8"), ss(.0, .012, .085 + .035 * np.abs(np.sin(s * 22)) - ed)[..., None]); c = lerp(c, hexc("#ff8fe0"), (ss(.034, .024, ed) * .9)[..., None]); c = lerp(c, c * .55, ss(.22, 0, s)[..., None]); wing[sl] = c
    return finish("a", bag, F, H, img, wing)

# ------------------------------------------------------------------ b: LUNA DRAKE
def look_b():
    rng = np.random.default_rng(11); bag, F, H = Bag(), Bag(), Bag(); hw = bw(head=1); HC = A(0, -1.66, 2.26)
    ring = lambda y0, y1, m: None
    abd = [(0, .62, 1.00), (0, .90, .97), (0, 1.18, .94), (0, 1.46, .93), (0, 1.74, .96), (0, 2.00, 1.02), (0, 2.24, 1.03)]; ar = [.25, .28, .28, .265, .24, .21, .18]; ab = ["hips", "hips", "hips", "hips", "tail_0", "tail_0", "tail_1"]
    skin = Skin([el((0, -.36, 1.10), (.32, .44, .34), "chest"), el((0, -.62, 1.06), (.22, .28, .30), "chest", .10), el((.24, -.30, 1.10), (.17, .30, .26), "chest", .08), rc((0, 0, 1.08), (0, .45, 1.02), .24, .19, "spine", .08)] + [el(c, (r, .17, r), b, .025) for c, r, b in zip(abd, ar, ab)] +
        [rc((0, 2.3, 1.02), (0, 2.55, 1.02), .16, .13, "tail_1", .05), rc((0, 2.55, 1.02), (0, 2.78, 1.21), .13, .11, "tail_2", .05), rc((0, 2.78, 1.21), (0, 3.1, 1.28), .085, .07, "tail_3", .05), rc((0, 3.1, 1.28), (0, 3.478, 1.52), .07, .05, "tail_4", .05),
        rc((0, -.60, 1.16), (0, -.92, 1.40), .27, .20, "neck", .12), rc((0, -.92, 1.40), (0, -1.00, 1.68), .19, .15, "neck_1", .06), rc((0, -1.00, 1.68), (0, -.98, 1.96), .15, .135, "neck_2", .06), rc((0, -.98, 1.96), (0, -1.24, 2.25), .135, .15, "head", .06),
        rc((.30, -.40, .98), (.44, -.36, .46), .155, .078, "leg_FR", .08), rc((.47, -.37, .42), (.494, -.53, .09), .066, .045, "leg_FR_knee", .04), rc((.22, .84, .90), (.42, .72, .44), .165, .070, "leg_HR", .08), rc((.44, .78, .40), (.5, .9, .10), .058, .042, "leg_HR_knee", .04)], 4300, .024, .035)
    skull = Skin([el((0, -1.40, 2.28), (.21, .28, .19), "head"), rc((0, -1.24, 2.20), (0, -1.45, 2.26), .15, .17, "head", .08)], 400, .03); skin.unwrap(BODY); skull.unwrap(SKULL)
    ex, ez, er = .132, .030, .074
    def h(x, z): ax = np.abs(x); d = np.hypot(ax - ex, z - ez); return .12 - .80 * ax - .55 * z ** 2 + .20 * ax * ax - .035 * np.exp(-(d / .09) ** 2) + .035 * np.exp(-((z - ez - .085 - ax * .35) / .035) ** 2)
    face = Face(HC, 26, [(0, .19), (28, .24), (55, .315), (85, .285), (120, .215), (150, .20), (180, .255)], h, .68, hw); face.build(bag, 26, (.2, .4, .58, .75, .9, 1.0), .12)
    eye(bag, face.at(ex, ez, -.008), er, face.F * .90 + A(.42, 0, .08), hw, bulge=.6); beak(bag, face, -.01, .19, .17, .050, .058, hw); skin.put(bag, "body"); skull.put(bag, "skull")
    # crest: long ribbons of feathers flowing back from the brow
    for i, (x, z, sx, up, ln, wd, sp) in enumerate([(.05, .12, .14, .16, .70, .14, SP(0, 1)), (.13, .13, .26, .06, .88, .15, SP(0, 0)), (.20, .10, .40, -.04, .80, .14, SP(0, 1)), (.25, .02, .58, -.16, .58, .13, SP(0, 0)), (.22, -.08, .50, -.42, .46, .13, SP(0, 0)), (.0, .13, .0, .20, .80, .17, SP(0, 0))]):
        feather(bag, face.at(x, z, .0), nz(A(sx * .8, 1, up)), nz(A(x * 3, -.3, 1)) if z > 0 else nz(A(1, -.4, .1)), ln, wd, sp, hw, .20, .12, "lock", mirror=x > 0, tag="crest")
    for i, (x, z, ang, ln, wd) in enumerate([(.025, .080, 62, .30, .080), (.07, .115, 61, .40, .090), (.13, .165, 58, .46, .095)]):
        q = math.radians(ang); feather(bag, face.at(x, z + .014, .006 + .008 * i), nz(face.X * math.sin(q) + face.U * math.cos(q) * .55 - face.F * (.62 + .12 * i)), face.F * .6 + face.U * .75, ln, wd, SP(0, 1) if i else SP(0, 0), hw, .08, .10, "blade", tag="brow")
    antenna(bag, [(.06, -1.54, 2.48), (.17, -1.40, 2.49), (.32, -1.20, 2.34), (.44, -1.00, 2.10), (.52, -.80, 1.86)], .125, .062, SP(2, 3), bw(crest_R=1), 18, .016, (1, 0, .3))
    ax = [(0, -1.34, 2.27), (0, -1.05, 2.08), (0, -.99, 1.82), (0, -.96, 1.54), (0, -.68, 1.25), (0, -.30, 1.12), (0, .10, 1.07), (0, .5, 1.0)]; n = len(ax) - 1; up = (0, 1, .4)
    # neck: a narrow mane down the back, small collar where neck meets chest
    rows(bag, skin, ax, [dict(t=q / n, n=k, a=(0, m), L=ln, W=wd, sp=sp, lift=lf, curl=c, R=.55, U=u, prof="lock", down=d, sp2=SP(1, 0), short=.62) for q, k, m, ln, wd, sp, lf, c, u, d in (
        (.50, 5, 170, .36, .17, SP(0, 0), .16, .1, up, 0), (1.05, 5, 130, .46, .19, SP(0, 0), .24, .15, up, 0), (1.6, 6, 140, .60, .23, SP(0, 0), .28, .18, up, 0), (2.15, 6, 145, .66, .24, SP(0, 1), .28, .2, up, 0), (2.7, 6, 150, .66, .25, SP(0, 2), .26, .2, up, 0), (3.2, 5, 140, .54, .23, SP(0, 0), .26, .2, up, 0))], rng, tag="mane")
    rows(bag, skin, ax, [dict(t=q / n, n=k, a=(0, 178), L=ln, W=wd, sp=sp, lift=.34, curl=.24, R=.8, down=.5) for q, k, ln, wd, sp in ((3.75, 7, .34, .19, SP(1, 0)), (4.25, 7, .42, .22, SP(1, 1)), (4.75, 6, .46, .23, SP(1, 0)))], rng, tag="collar")
    rows(bag, skin, ax, [dict(t=q / n, n=k, a=(0, m), L=ln, W=wd, sp=sp, lift=.14, curl=.16, R=.8, down=.4) for q, k, m, ln, wd, sp in ((5.2, 6, 120, .50, .26, SP(1, 1)), (5.75, 5, 105, .50, .26, SP(1, 2)), (6.3, 4, 95, .48, .25, SP(1, 1)), (6.85, 4, 90, .44, .23, SP(1, 2)))], rng, tag="mantle")
    # legs: slim with one long feather fringe
    for a, b, bone, m in (((.42, -.34, .72), (.46, -.33, .30), "leg_FR", 4), ((.34, .82, .74), (.44, .82, .28), "leg_HR", 4)):
        for i in range(m): p = lerp(A(*a), A(*b), i / (m - 1)); g = skin.hit(p + A(.10, .5, 0), (-.2, -1, 0));
        for i in range(m):
            p = lerp(A(*a), A(*b), i / (m - 1)); g = skin.hit(p + A(0, .5, 0), (0, -1, 0))
            if g: feather(bag, g[0], nz(A(.12, .55, -.8)), nz(A(1, .3, .3)), .34 - .03 * i, .13, SP(0, 2) if i % 2 else SP(1, 0), bw(**{bone: 1}) if i < m - 1 else bw(**{bone: .5, bone + "_knee": .5}), .15, .1, "lock", tag="fringe")
    foot(bag, (.494, -.55, 0), "leg_FR_paw", [(-20, .19), (0, .22), (20, .19)], .037, .085, .075, heel=None); foot(bag, (.505, .87, 0), "leg_HR_paw", [(-20, .16), (0, .19), (20, .16)], .033, .075, .07)
    # tail: furred from the last ring on, growing into a long brush that ends in ribbons
    tx = [(0, 2.2, 1.03), (0, 2.55, 1.03), (0, 2.78, 1.20), (0, 3.1, 1.29), (0, 3.45, 1.50)]
    rows(bag, skin, tx, [dict(t=q, n=k, a=(0, 180), L=ln, W=wd, sp=sp, lift=lf, curl=.02, R=.4, prof="leaf", jit=.08) for q, k, ln, wd, sp, lf in ((.03, 5, .44, .25, SP(1, 0), .26), (.18, 5, .50, .27, SP(1, 0), .30), (.33, 5, .54, .28, SP(1, 1), .32), (.48, 5, .60, .29, SP(1, 0), .32), (.63, 5, .68, .29, SP(1, 1), .30), (.78, 4, .80, .29, SP(1, 3), .28), (.92, 4, 1.0, .28, SP(2, 0), .24))], rng, tag="tail")
    for x, d, ln, sd in ((.02, A(.03, .97, .12), 1.75, .10), (.05, A(.22, .95, .24), 1.50, -.16), (.05, A(.26, .95, -.08), 1.40, .18), (.06, A(.42, .90, .08), 1.10, -.2)): feather(bag, (x, 3.40, 1.48), nz(d), (0, -.1, 1), ln, .23, SP(2, 0), bw(tail_4=1), .10, .10, "blade", side=sd, tag="tail")
    # ---- wings: sickle forewing, small hindwing lobe with a very long streamer
    wf, wh = bw(wingF_L=1), bw(wingH_L=1); z = lambda x, y, s, t: -.03 * x - .06 * y * y + .015 * np.sin(t * 25)
    lead = [(0, 0), (.42, .52), (.95, 1.08), (1.60, 1.50), (2.30, 1.62), (2.72, 1.46)]; trail = [(0, 0), (.48, .10), (.98, .30), (1.42, .66), (1.92, 1.10), (2.72, 1.46)]
    lobe(F, lead, trail, 16, 6, FR, z, wf)
    shawl(F, lead, trail, z, wf, ((.05, .40, .13, 6, SP(1, 1)), (-.03, .34, .10, 5, SP(1, 0)), (-.075, .26, .07, 4, SP(1, 0))))
    ld = [(0, 0), (.45, -.02), (.92, -.18), (1.22, -.52), (1.28, -.95), (1.20, -1.42)]; tr = [(0, 0), (.02, -.36), (.16, -.76), (.46, -1.08), (.82, -1.22), (1.20, -1.42)]; zh = lambda x, y, s=0, t=0: -.03 - .03 * x
    lobe(H, ld, tr, 16, 5, HR, zh, wh); strip(H, [(1.06, -1.12), (1.14, -1.36), (1.30, -1.58), (1.58, -1.74), (1.94, -1.84), (2.30, -2.00), (2.62, -2.24), (3.02, -2.44)], [.26, .26, .21, .17, .15, .16, .20, .26, .28, .20, .01], TR, lambda x, y, s: zh(x, y) - .01 + .02 + .70 * s * s, wh, 24)
    # ---- paint
    img = np.ones((S, S, 3)) * .85; mint, teal, green, vio, pink, lil = hexc("#8ff2cf"), hexc("#28c8c0"), hexc("#3fe6a0"), hexc("#7d5be6"), hexc("#ff86d2"), hexc("#cdbcff")
    sprite(img, SP(0, 0), WHITE, .70, seed=1); sprite(img, SP(0, 1), WHITE, .62, mint, .45, teal, .78, seed=2); sprite(img, SP(0, 2), WHITE, .62, lil, .42, vio, .80, seed=3); sprite(img, SP(1, 0), WHITE, .72, hexc("#d6f6ec"), .74, seed=4); sprite(img, SP(1, 1), WHITE, .55, mint, .60, teal, .84, seed=5); sprite(img, SP(1, 2), WHITE, .55, lil, .58, vio, .84, seed=6)
    sprite(img, SP(1, 3), WHITE, .6, mint, .30, hexc("#b9a2ff"), .74, seed=9); sprite(img, SP(2, 0), WHITE, .62, mint, .28, pink, .66, seed=7, shaft=WHITE); sprite(img, SP(2, 3), pink, .8, hexc("#b45cf0"), .6, seed=12)
    eye_sprite(img, EYE); grad_sprite(img, BEAK, [(0, "#5a5690"), (.35, "#352f66"), (1, "#15112e")], ridge=.28); grad_sprite(img, CLAW, [(0, "#4a4680"), (1, "#15122c")], ridge=.25); grad_sprite(img, TOE, [(0, "#e4e8fb"), (.6, "#cfd4f2"), (1, "#a9aede")], side=.3); grad_sprite(img, ANT, [(0, "#ffe6fa"), (1, "#b45cf0")])
    face.paint(img, (ex, ez), (hexc("#c9f5ea"), lil), vio, green, er, ring=.80)
    yc = np.array([c[1] for c in abd])
    def fn(P, N, W):
        n = len(P); b = np.tile(WHITE, (n, 1)) * lerp(.84, 1, ss(.3, 1.1, P[:, 2]))[:, None]; hips = (P[:, 1] > .52) & (P[:, 1] < 2.34) & (P[:, 2] > .66) & (np.abs(P[:, 0]) < .30); g = (P[:, 1] - yc[0]) / .27; f = np.abs((g + .5) % 1 - .5) * 2; k = (hips * ss(.46, .52, f))[:, None]; b = lerp(b, lerp(hexc("#8f74ee"), teal, ss(.9, 2.2, P[:, 1])[:, None]), k); k2 = (hips * ss(.80, .86, f))[:, None]; b = lerp(b, hexc("#2f2678"), k2); k3 = (hips * (1 - ss(.10, .18, np.abs(f - .36))))[:, None]; b = lerp(b, hexc("#c9f5ea"), k3); lo = ss(.44, .12, P[:, 2])[:, None]; b = lerp(b, hexc("#a894f0"), lo * .75)
        return dict(skip=hips * (P[:, 1] > .60), base=b, tip=lerp(b, hexc("#c9d2f6"), .5 * (1 - k)), amt=np.full((n, 1), .7) * (1 - k), dk=np.full((n, 1), .90), sh=lerp(.93, .97, k))
    paint_skin(img, [skin, skull], fn, legs_down, lambda R: -R[:, 1] + R[:, 2], lambda R: np.where(R[:, 2] < .45, .11, .17), rng)
    wing = np.zeros((1024, 1024, 3))
    for rect, k in ((FR, 0), (HR, 1)):
        sl, s, t = region(rect, 1024); base = lerp(hexc("#0f6f86"), hexc("#12a898"), t[..., None]); c = curtains(s, t, base, [(.10, .34, hexc("#c8ffe0"), hexc("#5cf0b4"), hexc("#1fb7ae"), .2, 1, .0, 1), (.46, .30, hexc("#d0fff0"), hexc("#62ecc8"), hexc("#3a8fd8"), .6, 1, .0, 1)], .08); c = lerp(c, hexc("#eafff6"), (veins(t, s, (.16, .30, .45, .60, .74), .007) * .8)[..., None])
        if not k: c = lerp(c, hexc("#a03ad6"), ss(.80, .83, t)[..., None]); c = lerp(c, hexc("#ff7fd0"), ss(.90, .92, t)[..., None]); c = lerp(c, hexc("#b04be0"), ss(.90, .99, s + .02 * np.sin(t * 9))[..., None])
        ed = edge_dist(*((lead, trail) if not k else (ld, tr)), s, t, "trail" if not k else "all"); c = lerp(c, hexc("#5a35c0"), ss(.075, .062, ed + .012 * np.sin(s * 60))[..., None]); c = lerp(c, hexc("#ffc4ee"), ss(.030, .022, ed)[..., None]); wing[sl] = lerp(c, WHITE, (ss(.16, .02, s) * .7)[..., None])
    sl, s, t = region(TR, 1024); a = np.abs(t - .5) * 2; c = lerp(lerp(hexc("#5cf0b4"), hexc("#28c8c0"), ss(.0, .4, s)[..., None]), hexc("#a04be6"), ss(.40, .72, s)[..., None]); c = lerp(c, hexc("#ff7fd0"), ss(.74, .95, s)[..., None]); c = np.where((a > .66)[..., None], hexc("#5a35c0"), c); c = np.where((a > .84)[..., None], hexc("#ffc4ee"), c); c = np.where((a < .10)[..., None], np.minimum(c * 1.3 + .15, 1), c); wing[sl] = c
    return finish("b", bag, F, H, img, wing)

# ------------------------------------------------------------------ c: SILK MONARCH
def look_c():
    rng = np.random.default_rng(23); bag, F, H = Bag(), Bag(), Bag(); hw = bw(head=1)
    skin = Skin([el((0, -.36, 1.02), (.52, .52, .48), "chest"), el((.36, -.28, 1.10), (.26, .40, .36), "chest", .10), rc((0, 0, 1.08), (0, .55, 1.0), .42, .34, "spine", .12), el((0, .84, .93), (.33, .44, .31), "hips", .10), rc((0, 1.1, .95), (0, 1.57, .93), .27, .20, "hips", .10), rc((0, 1.57, .93), (0, 2.1, 1.046), .20, .15, "tail_0", .06), rc((0, 2.1, 1.046), (0, 2.55, 1.02), .15, .11, "tail_1", .05), rc((0, 2.55, 1.02), (0, 2.78, 1.21), .11, .10, "tail_2", .05), rc((0, 2.78, 1.21), (0, 3.1, 1.28), .10, .08, "tail_3", .05),
        rc((0, -.52, 1.26), (0, -.74, 1.58), .44, .38, "neck", .14), rc((0, -.74, 1.58), (0, -.84, 1.72), .36, .33, "neck_1", .10), rc((0, -.84, 1.72), (0, -.98, 1.86), .32, .30, "neck_2", .10),
        rc((.42, -.42, .92), (.48, -.38, .42), .25, .145, "leg_FR", .10), rc((.48, -.38, .42), (.494, -.53, .11), .135, .115, "leg_FR_knee", .06), rc((.27, .86, .85), (.44, .78, .42), .22, .12, "leg_HR", .10), rc((.45, .80, .40), (.5, .9, .11), .10, .085, "leg_HR_knee", .05)], 3300)
    skull = Skin([el((0, -1.10, 1.95), (.31, .28, .31), "head"), rc((0, -.95, 1.86), (0, -1.15, 1.94), .28, .28, "head", .1)], 380, .035); skin.unwrap(BODY); skull.unwrap(SKULL)
    ex, ez, er = .135, .030, .082
    def h(x, z): ax = np.abs(x); d = np.hypot(ax - ex, z - ez); return .06 - .70 * ax ** 2 - .50 * z ** 2 - .050 * np.exp(-(d / .11) ** 2) + .055 * np.exp(-(ax / .045) ** 2) * ss(-.26, .02, z) + .040 * np.exp(-((z - ez - .10 - ax * .10) / .042) ** 2)
    face = Face((0, -1.42, 1.94), 26, [(0, .26), (30, .33), (62, .355), (95, .335), (130, .315), (158, .33), (180, .37)], h, .80, hw); face.build(bag)
    eye(bag, face.at(ex, ez, -.010), er, face.F * .95 + A(.18, 0, .04), hw, bulge=.6); beak(bag, face, -.01, .22, .20, .066, .076, hw); skin.put(bag, "body"); skull.put(bag, "skull")
    for k in range(17):
        a = math.radians(-0 + k * 11.25); r = float(face.R(a)); x, z = math.sin(a) * r * .96, math.cos(a) * r * .96; d = nz(face.X * math.sin(a) + face.U * math.cos(a) - face.F * .75); feather(bag, face.at(x, z, -.02), d, face.F * .8 + d * .5, .17, .115, SP(0, 2), hw, .25, .10, "lite", mirror=0 < k < 16, tag="rim")
    # brow and crown: a low diadem of feathers
    for i, (x, z, ang, ln) in enumerate([(.03, .135, 66, .28), (.08, .155, 64, .36), (.15, .195, 62, .40), (.04, .20, 44, .32)]):
        a = math.radians(ang); feather(bag, face.at(x, z, .02), nz(face.X * math.sin(a) + face.U * math.cos(a) * .8 - face.F * .35), face.F * .7 + face.U * .6, ln, .11, SP(0, 0), hw, .10, .1, "blade", tag="brow")
    # antennae: broad layered combs laid over the crown and back round the head like a circlet
    antenna(bag, [(.07, -1.36, 2.22), (.24, -1.28, 2.30), (.46, -1.06, 2.28), (.64, -.76, 2.14), (.74, -.46, 1.94)], .25, .075, SP(2, 3), bw(crest_R=1), 17, .026, (.75, 0, .55), .9); antenna(bag, [(.06, -1.30, 2.24), (.16, -1.12, 2.31), (.26, -.88, 2.27), (.34, -.62, 2.14)], .15, .06, SP(2, 2), bw(crest_R=1), 11, .018, (.6, 0, .8), .9)
    ax = [(0, -1.28, 1.98), (0, -1.04, 1.88), (0, -.86, 1.70), (0, -.66, 1.46), (0, -.40, 1.20), (0, -.05, 1.08), (0, .45, 1.0), (0, .95, .95), (0, 1.5, .93)]; n = len(ax) - 1
    rows(bag, skull, ax, [dict(t=q / n, n=4, a=(0, 110), L=.24, W=.17, sp=SP(0, 0), lift=.18, curl=.1, R=.8) for q in (.5, .95)], rng, hw, "crown")
    # collar: tiers of thick silk fluff standing away from the neck
    rows(bag, skin, ax, [dict(t=q / n, n=k, a=(0, 178), L=ln, W=wd, sp=sp, lift=lf, curl=c, R=r, down=.35, prof="lock", camber=.22, jit=.16) for q, k, ln, wd, sp, lf, c, r in (
        (1.25, 9, .46, .22, SP(0, 0), 1.5, .50, .7), (1.60, 10, .58, .25, SP(0, 1), 1.35, .48, .75), (2.05, 10, .64, .28, SP(0, 0), 1.0, .44, .8), (2.55, 10, .64, .30, SP(0, 3), .70, .38, .9))], rng, tag="collar")
    # mantle: three tiers of broad cloak feathers over shoulders and back
    rows(bag, skin, ax, [dict(t=q / n, n=k, a=(0, m), L=ln, W=wd, sp=sp, lift=lf, curl=.20, R=1.1, down=.75, prof="round", camber=.16, jit=.05) for q, k, m, ln, wd, sp, lf in (
        (3.10, 8, 135, .64, .36, SP(1, 0), .42), (3.65, 7, 128, .68, .38, SP(1, 1), .32), (4.25, 7, 122, .72, .38, SP(1, 2), .24), (4.85, 6, 112, .74, .38, SP(1, 1), .18), (5.5, 5, 100, .66, .34, SP(1, 1), .12), (6.4, 4, 95, .58, .30, SP(1, 2), .10), (7.2, 3, 90, .50, .27, SP(1, 1), .10))], rng, tag="mantle")
    # sleeves: feathers falling over the paws
    for a, b, bone, rr in (((.45, -.44, .84), (.485, -.42, .28), "leg_FR", .30), ((.34, .86, .78), (.46, .82, .28), "leg_HR", .24)):
        for i, q in enumerate((.15, .55, .95)):
            for j in range(8):
                t = (j + .5 * (i % 2)) * math.pi / 4; c = lerp(A(*a), A(*b), q); D = A(math.sin(t), math.cos(t), 0); g = skin.hit(c + D * .6, -D)
                if g: p, nr, w = g; feather(bag, p, nz(A(D[0] * .22, D[1] * .22, -1)), nr, .32 - .04 * i, rr * .62, SP(0, 3) if i < 2 else SP(1, 3), w if not i else bw(**{bone: .4, bone + "_knee": .6}) if i == 1 else bw(**{bone + "_knee": 1}), .0, .14, "lite", tag="sleeves")
    foot(bag, (.494, -.56, 0), "leg_FR_paw", [(-27, .20), (-9, .235), (9, .235), (27, .20)], .056, .085, .10); foot(bag, (.505, .86, 0), "leg_HR_paw", [(-26, .16), (0, .19), (26, .16)], .048, .07, .09)
    # tail: a heavy train
    tx = [(0, 1.5, .93), (0, 2.1, 1.05), (0, 2.55, 1.03), (0, 2.78, 1.20), (0, 3.1, 1.29)]
    rows(bag, skin, tx, [dict(t=q, n=k, a=(0, 180), L=ln, W=wd, sp=sp, lift=.28, curl=.06, R=.5, prof="leaf", jit=.1) for q, k, ln, wd, sp in ((.02, 5, .52, .30, SP(0, 1)), (.20, 5, .56, .30, SP(0, 3)), (.38, 4, .60, .31, SP(0, 1)), (.56, 4, .66, .31, SP(0, 3)), (.74, 4, .80, .31, SP(1, 0)), (.92, 4, .98, .30, SP(1, 1)))], rng, tag="tail")
    # ---- wings: big, round, scalloped; the outer half bends down like a cape
    wf, wh = bw(wingF_L=1), bw(wingH_L=1); lead = [(0, 0), (.20, .50), (.58, 1.14), (1.14, 1.64), (1.74, 1.86), (2.22, 1.76), (2.44, 1.42)]; trail = [(0, 0), (.50, .00), (1.04, .08), (1.62, .30), (2.12, .66), (2.42, 1.06), (2.44, 1.42)]
    SC = lambda s, n: np.abs(np.sin(s * math.pi * n)); z = lambda x, y, s, t: -.20 * np.clip(y - .2, 0, 9) ** 1.6 - .035 * x + .022 * np.sin(t * 22) * s
    lobe(F, lead, trail, 22, 7, FR, z, wf)
    ld = [(0, 0), (.50, .02), (1.02, -.10), (1.46, -.42), (1.64, -.86), (1.50, -1.24)]; tr = [(0, 0), (.02, -.40), (.20, -.90), (.62, -1.30), (1.12, -1.44), (1.50, -1.24)]; lobe(H, ld, tr, 16, 6, HR, lambda x, y, s, t: -.04 - .10 * x * x * .5 + .02 * np.sin(t * 20) * s, wh)
    # white shawl of fluff over the wing roots
    shawl(F, lead, trail, z, wf, ((.17, .46, .24, 8, SP(0, 3)), (.08, .44, .204, 7, SP(0, 1)), (.0, .40, .172, 6, SP(0, 0))))
    # ---- paint
    img = np.ones((S, S, 3)) * .85; cream, lil, vio, mag, pink, green, deep = hexc("#fffaf4"), hexc("#d9c6ff"), hexc("#6b3fd0"), hexc("#c43fd0"), hexc("#ff8fd6"), hexc("#3fe69a"), hexc("#2c1766")
    sprite(img, SP(0, 0), cream, .66, seed=1); sprite(img, SP(0, 1), cream, .58, hexc("#efe2ff"), .5, lil, .80, seed=2); sprite(img, SP(0, 2), cream, .66, hexc("#b490f4"), .70, seed=3); sprite(img, SP(0, 3), cream, .55, lil, .62, hexc("#a47bf0"), .86, seed=4)
    sprite(img, SP(1, 0), cream, .50, hexc("#a47bf0"), .52, vio, .78, seed=5); sprite(img, SP(1, 1), cream, .48, vio, .40, mag, .80, seed=6); sprite(img, SP(1, 2), hexc("#8a63e6"), .55, deep, .45, green, .84, seed=7); sprite(img, SP(1, 3), cream, .6, pink, .72, seed=8)
    sprite(img, SP(2, 3), hexc("#7dffc4"), .85, hexc("#28b8c0"), .6, seed=12); sprite(img, SP(2, 2), hexc("#ffb0e6"), .8, mag, .6, seed=13)
    eye_sprite(img, EYE); grad_sprite(img, BEAK, [(0, "#5a4a8e"), (.35, "#38285f"), (1, "#170e2c")], ridge=.28); grad_sprite(img, CLAW, [(0, "#4b3a78"), (1, "#170e2c")], ridge=.25); grad_sprite(img, TOE, [(0, "#f2ecff"), (.6, "#ded2fa"), (1, "#b9a6e6")], side=.3); grad_sprite(img, ANT, [(0, "#ffffff"), (1, "#28b8c0")])
    face.paint(img, (ex, ez), (hexc("#dccbff"), hexc("#9a72ea")), hexc("#a24fe0"), green, er, cream)
    def fn(P, N, W): n = len(P); b = np.tile(cream, (n, 1)) * lerp(.82, 1, ss(.3, 1.1, P[:, 2]))[:, None]; return dict(base=b, tip=np.tile(lil, (n, 1)), amt=np.full((n, 1), .6), dk=np.full((n, 1), .88), sh=np.full((n, 1), .91))
    paint_skin(img, [skin, skull], fn, legs_down, lambda R: -R[:, 1] + R[:, 2], lambda R: np.full(len(R), .20), rng)
    wing = np.zeros((1024, 1024, 3))
    for rect, k in ((FR, 0), (HR, 1), (TR, 0)):
        sl, s, t = region(rect, 1024); g = lerp(hexc("#3a1a86"), hexc("#1d0f58"), s[..., None]); c = curtains(s, t, g, [(.60, .24, hexc("#8dfff0"), hexc("#25b8c8"), hexc("#5a50dc"), .85, 1, .10, .74, .16), (.42, .15, hexc("#ff9de6"), mag, vio, .5, 1, .30, .92, -.20), (.17, .32, hexc("#b4ffc8"), green * .92, hexc("#1c9fa8"), .15, 1, .05, .80, .10), (.30, .17, hexc("#9dffbe"), green * .85, hexc("#1c9fa8"), .62, 1, .62, .97, .05)]); c = lerp(c, deep * .8, veins(t, s, (.14, .30, .46, .62, .78), .008)[..., None])
        ed = edge_dist(*((lead, trail) if not k else (ld, tr)), s, t); w = .035 * np.abs(np.sin(s * 19)) * (.3 + s); c = lerp(c, vio * .9, ss(.0, .012, .17 + w - ed)[..., None]); c = lerp(c, mag, ss(0, .012, .105 + w - ed)[..., None]); c = lerp(c, hexc("#ffb8ea"), ss(0, .012, .045 + w * .5 - ed)[..., None]); wing[sl] = lerp(c, cream, ss(.20, .10, s)[..., None])
    return finish("c", bag, F, H, img, wing)

def build(look): return {"a": look_a, "b": look_b, "c": look_c}[look]()

if __name__ == "__main__":
    ARG = sys.argv[sys.argv.index("--") + 1:]; look = ARG[ARG.index("--look") + 1]; build(look)
    if "--save" in ARG: bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "kit_model2_bold.blend"), compress=True)
