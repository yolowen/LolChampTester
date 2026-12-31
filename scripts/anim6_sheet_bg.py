"""anim6_sheet_bg.py - quick review sheet from the GAME camera (behind and above, 56 deg) and the side. BACKGROUND Blender, never saves the .blend.
  blender.exe -b kit_champion_lowpoly.blend --python scripts/anim6_sheet_bg.py -- --out <png> --shots attack1:1.5.8,climb:1.4 [--build] [--views game,side] [--res 24]
--build rebuilds the listed clips in memory first (dry run). One row per clip and view. Prints ANIM6 {metrics}: first/last frame gap against the
clip's neighbours, largest bone step per frame, lowest mesh point."""
import bpy, sys, os, json, math, time
import numpy as np
ROOT = r"C:\Champ Tester"
argv = sys.argv[sys.argv.index("--") + 1:]; opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
shots = [(c.split(":")[0], [int(x) for x in c.split(":")[1].split(".")]) for c in opt("--shots").split(",")]
exec(open(os.path.join(ROOT, "scripts", "kit_lib.py"), encoding="utf-8").read())
exec(open(os.path.join(ROOT, "scripts", "anim_lib.py"), encoding="utf-8").read())
A = Anim(); sc = bpy.context.scene; rig = A.rig; rep = {}; t0 = time.time()
if "--build" in argv:
    for c in list(dict.fromkeys([c for c, _ in shots] + [p for c, _ in shots for p in {"mantle": ["pounce"], "mantle_air": ["pounce_air"], "pounce": ["mantle"], "pounce_air": ["mantle_air"], "attack1": ["attack2"], "attack2": ["attack1"], "attack_air1": ["attack_air2"], "attack_air2": ["attack_air1"]}.get(c, [])])): A.build(c)
gk = bpy.data.objects["GAME_Kit"]
def snap(c, f):
    A.assign(c); sc.frame_set(f); return np.array([[*pb.matrix_basis.to_quaternion()] + [*pb.location] + [*pb.scale] for pb in rig.pose.bones])
def gap(a, b): return round(float(max(np.abs(np.abs((a[:, :4] * b[:, :4]).sum(1)) - 1).max(), np.abs(a[:, 4:] - b[:, 4:]).max())), 5)
NEXT = {"land": ("fly", 1, "idle", 1), "halt": ("halt", 1, "idle", 1), "takeoff": ("idle", 1, "fly", 1), "climb": ("fly", 1, "dive", 1), "slam": ("dive", 1, "fly", 1), "dive": ("dive", 1, "dive", 1), "brace": ("idle", 1, "dash", 1), "dash_end": ("dash", 1, "fly", 1),
        "pounce": ("idle", 1, "mantle", 1), "pounce_air": ("fly", 1, "mantle_air", 1), "mantle": ("pounce", 8, "idle", 1), "mantle_air": ("pounce_air", 8, "fly", 1), "fan": ("idle", 1, "idle", 1), "fan_air": ("fly", 1, "fly", 1), "defeat": ("idle", 1, "defeat", 66), "defeat_air": ("fly", 1, "defeat_air", 60), "updraft": ("idle", 1, "fly", 1), "updraft_air": ("fly", 1, "fly", 1),
        "attack1": ("attack2", 45, "attack2", 1), "attack2": ("attack1", 45, "attack1", 1), "attack3": ("attack3", 45, "attack3", 1), "attack_air1": ("attack_air2", 29, "attack_air2", 1), "attack_air2": ("attack_air1", 29, "attack_air1", 1), "stance": ("stance", 61, "stance", 1)}
for c, _ in shots:
    N = CLIPS[c]; prev = None; step = (0, "", 0); big = {}; low = (9, 0, "")
    for f in range(1, N + 1):
        s = snap(c, f); dg = bpy.context.evaluated_depsgraph_get(); ev = gk.evaluated_get(dg); n = len(ev.data.vertices); co = np.empty(n * 3); ev.data.vertices.foreach_get("co", co)
        M = np.array(ev.matrix_world); zz = (co.reshape(n, 3) @ M[:3, :3].T + M[:3, 3])[:, 2]; z = float(zz.min())
        if z < low[0]: vi = int(zz.argmin()); low = (round(z, 3), f, gk.vertex_groups[max(gk.data.vertices[vi].groups, key=lambda g: g.weight).group].name)
        if prev is not None:
            a = np.degrees(2 * np.arccos(np.abs((prev[:, :4] * s[:, :4]).sum(1)).clip(0, 1))); j = int(a.argmax())
            if a[j] > 45: big[f] = [rig.pose.bones[j].name, round(float(a[j]))]
            if a[j] > step[0]: step = (round(float(a[j]), 1), rig.pose.bones[j].name, f)
        prev = s
    nb = NEXT.get(c, (c, N, c, 1)); rep[c] = {"frames": N, "start_gap": gap(snap(c, 1), snap(nb[0], nb[1])), "end_gap": gap(snap(c, N), snap(nb[2], nb[3])), "max_step": step, "mesh_min_z": low, "steps_over_45": big}
kit.VIEWS["game"] = (180, 56, 13.5, (0, 0.3, 1.0), 45); kit.VIEWS["side6"] = (270, 8, 13.5, (0, 0.2, 1.5), 45); kit.VIEWS["front6"] = (25, 25, 12.5, (0, 0.2, 1.4), 45)
sc.render.resolution_percentage = int(opt("--res", "24")); sc.eevee.taa_render_samples = 8; os.makedirs(kit.RENDERS, exist_ok=True)
P = os.path.splitext(os.path.basename(opt("--out")))[0]; tags = []; cols = max(len(f) for _, f in shots)
for c, fr in shots:
    for v in opt("--views", "game,side6").split(","):
        A.assign(c); kit.set_view(v)
        for f in fr + [fr[-1]] * (cols - len(fr)):
            sc.frame_set(f); t = f"{c}_{v}_f{f:03d}"; tags.append(t); fp = os.path.join(kit.RENDERS, f"{P}_{t}.png"); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
kit.contact_sheet(P, views=tags, cols=cols, scale=1.0, out=opt("--out")); rep["s"] = round(time.time() - t0, 1)
print("ANIM6", json.dumps(rep))
