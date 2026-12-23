"""anim_preview_bg.py — review strips + metrics for the locomotion clips. BACKGROUND Blender, never saves the .blend.

  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b "C:\\Champ Tester\\kit_champion_lowpoly.blend" ^
      --python "C:\\Champ Tester\\scripts\\anim_preview_bg.py" -- [--build] [--no-render] [--pass anim_pass] [--clips idle,walk]

--build     rebuild the actions in memory first (dry run of anim_lib without touching the saved file)
--no-render metrics only (min paw z, hips z range, first/last frame equality)
Renders 6 `side` + 3 `body34` frames per clip at 50% into renders/current/<pass>_<clip>_<view>_f<nn>.png and tiles them
into review/<pass>.png (one row per clip). Metrics JSON is printed after the ANIMCHECK tag and written to review/<pass>.json.
"""
import bpy, sys, os, json, time
import numpy as np

ROOT = r"C:\Champ Tester"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
BUILD = "--build" in argv; RENDER = "--no-render" not in argv
PASS = argv[argv.index("--pass") + 1] if "--pass" in argv else "anim_pass"
N_SIDE = int(argv[argv.index("--side") + 1]) if "--side" in argv else 6
N_B34 = int(argv[argv.index("--b34") + 1]) if "--b34" in argv else 3
COLS = int(argv[argv.index("--cols") + 1]) if "--cols" in argv else 9
exec(open(os.path.join(ROOT, "scripts", "kit_lib.py")).read())
exec(open(os.path.join(ROOT, "scripts", "anim_lib.py")).read())
A = Anim()
clips = argv[argv.index("--clips") + 1].split(",") if "--clips" in argv else list(CLIPS)
rep = {}
if BUILD:
    rep["build"] = [A.build(n) for n in clips]
sc = bpy.context.scene; rig = A.rig
PAWS = [LEGS[k][2] for k in LEGS]
rest_hz = A.rest_hips_z


def frames_for(name, n):
    N = CLIPS[name]
    if name in LOOPS: return [1 + round(i * N / n) for i in range(n)]
    return [1 + round(i * (N - 1) / (n - 1)) for i in range(n)]


def sample(name):
    A.assign(name); N = CLIPS[name]; pz, hz, first = [], [], None; toes = {p: [] for p in PAWS}
    for f in range(1, N + 1):
        sc.frame_set(f)
        pz.append(min(min(rig.pose.bones[p].tail.z, rig.pose.bones[p].head.z) for p in PAWS))
        hz.append(rig.pose.bones["hips"].head.z - rest_hz)
        for p in PAWS: toes[p].append((rig.pose.bones[p].tail.y, rig.pose.bones[p].tail.z))
        snap = np.array([[*rig.pose.bones[b].matrix_basis.to_quaternion()] + [*rig.pose.bones[b].location] for b in A.bones])
        if f == 1: first = snap
        if f == N: last = snap
    out = {"frames": N, "min_paw_z": round(min(pz), 3), "max_paw_z_grounded": round(max(pz), 3),
           "hips_dz": [round(min(hz), 3), round(max(hz), 3)], "first_last_maxdiff": round(float(np.abs(first - last).max()), 5)}
    if name in NOMINAL:                                   # foot slide: during contact the toe must move +Y at exactly v per frame
        v = NOMINAL[name] / 30.0; slide, contact = 0.0, 0
        for p in PAWS:
            ty = toes[p]
            for i in range(1, len(ty)):
                if ty[i][1] < 0.035 and ty[i - 1][1] < 0.035:
                    slide = max(slide, abs((ty[i][0] - ty[i - 1][0]) - v)); contact += 1
        out["slide_max_m_per_frame"] = round(slide, 4); out["contact_frames"] = contact; out["nominal_m_s"] = NOMINAL[name]
    return out


for n in clips:
    rep[n] = sample(n)


def wing_checks(name, step=1):
    """forewing tip Y/Z travel, tip-vs-head, plate-inside-body (ray parity on the evaluated GAME_Kit), paws vs belly line"""
    from mathutils.bvhtree import BVHTree
    A.assign(name); N = CLIPS[name]; gk = bpy.data.objects["GAME_Kit"]
    plates = {s: bpy.data.objects["GAME_wingF_" + s] for s in ("L", "R")}
    rest = np.array([v.co for v in gk.data.vertices]); mid = rest[np.abs(rest[:, 0]) < 0.2]
    def belly_rest(y):
        sel = mid[(mid[:, 1] >= y - 0.05) & (mid[:, 1] < y + 0.05)]; return float(sel[:, 2].min()) if len(sel) else None
    sc.frame_set(1); dg0 = bpy.context.evaluated_depsgraph_get(); ev0 = plates["L"].evaluated_get(dg0)
    r0 = rig.pose.bones["wingF_L"].head
    tipL = int(np.argmax([((ev0.matrix_world @ v.co) - r0).length for v in ev0.data.vertices]))   # farthest vertex from the root, world space
    DIRS = (Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)))
    ty, tz, dz, inside, depth, head_fail, below = [], [], [], 0, 0.0, 0, 0.0
    for f in range(1, N + 1, step):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        bvh = BVHTree.FromObject(gk, dg)
        head_y = rig.pose.bones["head"].tail.y; root = rig.pose.bones["wingF_L"].head
        for s, pl in plates.items():
            ev = pl.evaluated_get(dg); W = ev.matrix_world; cos = [W @ v.co for v in ev.data.vertices]
            if s == "L":
                tip = cos[tipL]; ty.append(tip.y); tz.append(tip.z); dz.append(tip.z - root.z)
                if min(c.y for c in cos) < head_y - 0.2: head_fail += 1
            for c in cos:                                   # inside = odd ray parity in all three axis directions
                if (c - root).length < 0.30: continue      # skip the plate root zone (pivot vertex sits inside the shoulder by design, TECH_RULES)
                odd = 0
                for d in DIRS:
                    hits, o = 0, c.copy()
                    for _ in range(40):
                        loc, nrm, idx, dist = bvh.ray_cast(o, d, 20.0)
                        if loc is None: break
                        hits += 1; o = loc + d * 1e-3
                    odd += hits % 2
                if odd == 3:
                    near = bvh.find_nearest(c); dd = (c - near[0]).length if near[0] is not None else 0.0
                    if dd > 0.05: inside += 1; depth = max(depth, dd)
        ev = gk.evaluated_get(dg); Wg = ev.matrix_world; evco = np.array([Wg @ v.co for v in ev.data.vertices]); evmid = evco[np.abs(evco[:, 0]) < 0.2]
        for leg in (LEGS if name == "fly" else ()):
            toe = rig.pose.bones[LEGS[leg][2]].tail
            sel = evmid[(evmid[:, 1] >= toe.y - 0.08) & (evmid[:, 1] < toe.y + 0.08)]
            if len(sel): below = max(below, float(sel[:, 2].min()) - toe.z)
    return {"tip_y": [round(min(ty), 3), round(max(ty), 3)], "tip_z": [round(min(tz), 3), round(max(tz), 3)], "tip_minus_root_z": [round(min(dz), 3), round(max(dz), 3)],
            "forewing_in_front_of_head_frames": head_fail, "plate_verts_inside_body_gt5cm": inside, "max_inside_depth": round(depth, 3),
            "max_toe_below_belly": round(below, 3)}


WING_STEP = {"fly": 1, "takeoff": 1, "land": 1, "idle2": 1, "attack": 1, "spawn": 1, "recall": 6, "walk": 1,
             "tailflip": 1, "climb": 1, "dive": 1, "slam": 1, "brace": 1, "dash": 1, "cast": 1, "cast_air": 1, "hit": 1}
for n in [c for c in clips if c in WING_STEP]:
    rep[n]["wing"] = wing_checks(n, WING_STEP[n])
# continuity between clips
A.assign("takeoff"); sc.frame_set(CLIPS["takeoff"]); t_end = {b: ([*rig.pose.bones[b].matrix_basis.to_quaternion()], [*rig.pose.bones[b].location]) for b in A.bones}
A.assign("fly"); sc.frame_set(1); f1 = {b: ([*rig.pose.bones[b].matrix_basis.to_quaternion()], [*rig.pose.bones[b].location]) for b in A.bones}
A.assign("land"); sc.frame_set(CLIPS["land"]); l_end = {b: ([*rig.pose.bones[b].matrix_basis.to_quaternion()], [*rig.pose.bones[b].location]) for b in A.bones}
A.assign("idle"); sc.frame_set(1); i1 = {b: ([*rig.pose.bones[b].matrix_basis.to_quaternion()], [*rig.pose.bones[b].location]) for b in A.bones}
dd = lambda a, b: max(max(abs(x - y) for x, y in zip(a[k][0] + a[k][1], b[k][0] + b[k][1])) for k in a)
rep["takeoff_end_vs_fly_f1"] = round(dd(t_end, f1), 5); rep["land_end_vs_idle_f1"] = round(dd(l_end, i1), 5)
def snap_at(name, f):
    A.assign(name); sc.frame_set(f); return {b: ([*rig.pose.bones[b].matrix_basis.to_quaternion()], [*rig.pose.bones[b].location]) for b in A.bones}
for n in ("idle2", "attack", "spawn"):
    if n in CLIPS and n in clips:
        rep[n + "_f1_vs_idle_f1"] = round(dd(snap_at(n, 1), i1), 5); rep[n + "_end_vs_idle_f1"] = round(dd(snap_at(n, CLIPS[n]), i1), 5)
CONT = [("tailflip", 1, "idle", 1), ("tailflip", -1, "idle", 1), ("climb", 1, "fly", 1), ("climb", -1, "dive", 1), ("slam", 1, "dive", 1),
        ("slam", -1, "fly", 1), ("brace", 1, "idle", 1), ("brace", -1, "dash", 1), ("cast", 1, "idle", 1), ("cast", -1, "idle", 1),
        ("cast_air", 1, "fly", 1), ("cast_air", -1, "fly", 1), ("hit", 1, "idle", 1), ("hit", -1, "idle", 1)]
for ca, fa, cb, fb in CONT:
    if ca in clips and ca in CLIPS and cb in bpy.data.actions:
        fa2 = CLIPS[ca] if fa == -1 else fa
        rep[f"{ca}_f{fa2}_vs_{cb}_f{fb}"] = round(dd(snap_at(ca, fa2), snap_at(cb, fb)), 5)
if "recall" in clips: rep["recall_f1_vs_idle_f1"] = round(dd(snap_at("recall", 1), i1), 5); rep["recall_hold_loop_f60_vs_f240"] = round(dd(snap_at("recall", 60), snap_at("recall", 240)), 5) if CLIPS["recall"] == 240 else None

if RENDER:
    sc.render.resolution_percentage = 50; sc.render.filepath = ""
    os.makedirs(kit.RENDERS, exist_ok=True); views = []; t0 = time.time()
    for n in clips:
        A.assign(n)
        for view, nf in (("side", N_SIDE), ("body34", N_B34)):
            kit.set_view(view)
            for f in frames_for(n, nf):
                sc.frame_set(f); tag = f"{n}_{view}_f{f:03d}"; views.append(tag)
                sc.render.filepath = os.path.join(kit.RENDERS, f"{PASS}_{tag}.png"); bpy.ops.render.render(write_still=True)
    rep["render_s"] = round(time.time() - t0, 1)
    rep["sheet"] = kit.contact_sheet(PASS, views=views, cols=COLS, scale=0.35)
A.clear(); sc.frame_set(1)
with open(os.path.join(ROOT, "review", PASS + ".json"), "w") as fh: json.dump(rep, fh, indent=1)
print("ANIMCHECK", json.dumps(rep))
