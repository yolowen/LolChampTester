"""anim5_check_bg.py — checks + review sheets for the chained basic attacks (pass 5). BACKGROUND Blender, never saves the .blend.

  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b "C:\\Champ Tester\\kit_champion_lowpoly.blend" ^
      --python "C:\\Champ Tester\\scripts\\anim5_check_bg.py" -- [--build] [--no-render] [--no-checks] [--clips attack1,attack2]
      [--pass anim5_pass] [--detail <dir>] [--res 40]

--build      rebuild the listed actions in memory first (dry run of anim_lib; the saved file is untouched)
--detail DIR also write one 4x4 sheet per clip (side rows then moba rows) into DIR for close inspection
Checks (review/<pass>.json): frame 1 vs last frame, frame 1 across clips, planted-paw height / contact slide, hips travel, hit-frame reach of the
striking paw relative to the stance, wing plate / body intersections (all four plates), head tilt (never up), lowest mesh point, largest
per-frame bone rotation step (limb-pop detector).
Sheets: review/<pass>.png = `side` view (camera on the striking limb's side: creature's right for attack1 / attack_air1, left otherwise,
distance widened so tail and lunge stay in frame) and review/anim5_moba.png = the standard `moba` preset for every clip.
"""
import bpy, sys, os, json, time, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT = r"C:\Champ Tester"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
BUILD = "--build" in argv; RENDER = "--no-render" not in argv; CHECKS = "--no-checks" not in argv
PASS = opt("--pass", "anim5_pass"); DETAIL = opt("--detail"); RES = int(opt("--res", "40"))
exec(open(os.path.join(ROOT, "scripts", "kit_lib.py")).read())
exec(open(os.path.join(ROOT, "scripts", "anim_lib.py")).read())
A = Anim(); sc = bpy.context.scene; rig = A.rig
GROUND = ["attack1", "attack2", "attack3"]; AIR = ["attack_air1", "attack_air2"]
clips = opt("--clips").split(",") if opt("--clips") else GROUND + AIR
FRAMES = {n: ([1, 5, 10, 13, 20, 28, 36, 45] if n in GROUND else [1, 4, 7, 10, 15, 20, 25, 29]) for n in GROUND + AIR}
STRIKE = {"attack1": ["FL"], "attack2": ["FR"], "attack3": ["FL", "FR"], "attack_air1": ["FL"], "attack_air2": ["FR"]}
rep = {"clips": clips}
if BUILD: rep["build"] = [A.build(n) for n in clips]; rep["ikstat"] = dict(A.ikstat)
gk = bpy.data.objects["GAME_Kit"]; plates = {p: bpy.data.objects["GAME_" + p] for p in PLATES}
REST = {b.name: b.matrix_local.to_3x3() for b in rig.data.bones}


def snap():
    return np.array([[*pb.matrix_basis.to_quaternion()] + [*pb.location] + [*pb.scale] for pb in rig.pose.bones])


def world_co(ob, dg):
    ev = ob.evaluated_get(dg); n = len(ev.data.vertices); co = np.empty(n * 3); ev.data.vertices.foreach_get("co", co)
    M = np.array(ev.matrix_world); return co.reshape(n, 3) @ M[:3, :3].T + M[:3, 3]


def check(name):
    A.assign(name); N = CLIPS[name]; hit = HIT.get(name, 1); PB = rig.pose.bones
    planted = [l for l in LEGS if l not in STRIKE[name]] if name in GROUND else []
    DIRS = (Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0)))
    o = {"frames": N, "hit_frame": hit}; first = last = prev = None; pz, slide, hips, zmin, up, yawd = [], 0.0, [], [], [], []
    ins = {"F": 0, "H": 0}; depth = 0.0; step = (0.0, "", 0); toe0 = {}; toes = {}; insf = {}; zwho = (9.0, "", 0); knee = {}; heads = []
    f_only = None if name in GROUND + AIR else 1               # baseline clips: frame 1 only
    for f in range(1, (f_only or N) + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); s = snap()
        if f == 1: first = s
        if f == N or f_only: last = s
        if prev is not None:                                   # largest rotation step of any bone between consecutive frames
            d = np.abs((prev[:, :4] * s[:, :4]).sum(axis=1)).clip(0, 1); ang = np.degrees(2 * np.arccos(d)); j = int(ang.argmax())
            if ang[j] > step[0]: step = (round(float(ang[j]), 1), PB[j].name, f)
        prev = s
        for l in planted:
            pb = PB[LEGS[l][2]]; pz.append(min(pb.tail.z, pb.head.z))
            piv = pb.tail + (pb.matrix.to_3x3() @ REST[pb.name].inverted()) @ PAW_PIVOT      # ground contact = front-bottom edge of the paw (a lifted heel pivots there)
            if f == 1: toe0[l] = piv.copy()
            slide = max(slide, (piv.xy - toe0[l].xy).length)
        for l in STRIKE.get(name, []): toes.setdefault(l, []).append(PB[LEGS[l][2]].tail.copy())
        hips.append([*PB["hips"].head]); heads.append(np.array([[*pb.head] + [*pb.tail] for pb in PB]))
        for l in LEGS: knee[l] = min(knee.get(l, 9.0), PB[LEGS[l][1]].head.z)
        D = PB["head"].matrix.to_3x3() @ REST["head"].inverted(); fw = D @ Vector((0, -1, 0))
        up.append(math.degrees(math.asin(max(-1, min(1, fw.z))))); yawd.append(math.degrees(math.atan2(fw.x, -fw.y)))
        bvh = BVHTree.FromObject(gk, dg); z = float(world_co(gk, dg)[:, 2].min())
        if z < zwho[0]:                                            # lowest body vertex: name its strongest bone
            vi = int(world_co(gk, dg)[:, 2].argmin()); gs = sorted(gk.data.vertices[vi].groups, key=lambda g_: -g_.weight)
            zwho = (round(z, 4), "GAME_Kit:" + (gk.vertex_groups[gs[0].group].name if gs else "?"), f)
        for p, pl in plates.items():
            co = world_co(pl, dg); zp = float(co[:, 2].min()); z = min(z, zp); root = PB[p].head
            if zp < zwho[0]: zwho = (round(zp, 4), p, f)
            for c in co:
                c = Vector(c)
                if (c - root).length < 0.30: continue          # plate root sits inside the shoulder by design (TECH_RULES)
                odd = 0
                for dvec in DIRS:
                    hits, og = 0, c.copy()
                    for _ in range(40):
                        loc, nrm, idx, dist = bvh.ray_cast(og, dvec, 20.0)
                        if loc is None: break
                        hits += 1; og = loc + dvec * 1e-3
                    odd += hits % 2
                if odd == 3:
                    near = bvh.find_nearest(c); dd = (c - near[0]).length if near[0] is not None else 0.0
                    if dd > 0.05: ins[p[4]] += 1; depth = max(depth, dd); insf[f] = insf.get(f, 0) + 1
        zmin.append(z)
    H = np.array(hips); r3 = lambda v: [round(float(x), 3) for x in v]
    o["first_last_maxdiff"] = float(np.abs(first - last).max())
    if planted: o["planted_paws"] = planted; o["min_planted_paw_z"] = round(min(pz), 4); o["planted_contact_slide_max_m"] = round(slide, 4)
    o["hips_range_vs_f1"] = {"x": r3([(H[:, 0] - H[0, 0]).min(), (H[:, 0] - H[0, 0]).max()]), "y": r3([(H[:, 1] - H[0, 1]).min(), (H[:, 1] - H[0, 1]).max()]),
                             "z": r3([(H[:, 2] - H[0, 2]).min(), (H[:, 2] - H[0, 2]).max()])}
    o["hips_f1_vs_rest"] = r3(H[0] - np.array(rig.data.bones["hips"].head_local))
    o["hit_reach_forward_m"] = {l: round(t[0].y - t[hit - 1].y, 3) for l, t in toes.items()}
    o["hit_toe_xyz"] = {l: r3(t[hit - 1]) for l, t in toes.items()}; o["f1_toe_xyz"] = {l: r3(t[0]) for l, t in toes.items()}
    o["strike_toe_z_max"] = {l: round(max(v.z for v in t), 3) for l, t in toes.items()}
    o["wing_plate_verts_inside_body"] = {"forewing": ins["F"], "hindwing": ins["H"], "max_depth": round(depth, 3)}
    o["head_tilt_up_max_deg"] = round(max(up), 2); o["head_tilt_range_deg"] = [round(min(up), 2), round(max(up), 2)]; o["head_yaw_range_deg"] = [round(min(yawd), 2), round(max(yawd), 2)]
    if not f_only:                                             # is the stance ALIVE in the last third? fastest bone end per frame, mm
        t0_ = 28 if name in GROUND else 20; mv = [float(np.abs(heads[i] - heads[i - 1]).reshape(-1, 3).__pow__(2).sum(axis=1).max() ** 0.5) * 1000 for i in range(t0_, N)]
        o["settle_motion_mm_per_frame"] = {"from_frame": t0_, "mean": round(sum(mv) / len(mv), 1), "min": round(min(mv), 1), "max": round(max(mv), 1)}
    o["min_knee_joint_z"] = {l: round(z_, 3) for l, z_ in knee.items()}; o["mesh_min_z"] = round(min(zmin), 4); o["mesh_min_z_who"] = list(zwho); o["max_bone_step_deg"] = list(step); o["inside_by_frame"] = insf
    return o, first


if CHECKS:
    f1 = {}
    for n in clips:
        t0 = time.time(); rep[n], f1[n] = check(n); rep[n]["check_s"] = round(time.time() - t0, 1)
    g = [n for n in GROUND if n in f1]; a = [n for n in AIR if n in f1]
    rep["ground_f1_maxdiff"] = max([float(np.abs(f1[x] - f1[g[0]]).max()) for x in g]) if g else None
    rep["air_f1_maxdiff"] = max([float(np.abs(f1[x] - f1[a[0]]).max()) for x in a]) if a else None
    rep["baseline_idle_f1_wing_inside"] = check("idle")[0]["wing_plate_verts_inside_body"]
    A.clear(); sc.frame_set(1); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    rep["rest_mesh_min_z"] = round(float(world_co(gk, dg)[:, 2].min()), 4)
    for ref in ("idle", "fly"):                                   # how far the stances sit from the relaxed loops (hips offset, head position)
        A.assign(ref); sc.frame_set(1); rep[ref + "_f1"] = {"hips": [round(x, 3) for x in rig.pose.bones["hips"].head], "head": [round(x, 3) for x in rig.pose.bones["head"].tail]}
    for n in (g[:1] + a[:1]):
        A.assign(n); sc.frame_set(1); rep[n + "_f1_pose"] = {"hips": [round(x, 3) for x in rig.pose.bones["hips"].head], "head": [round(x, 3) for x in rig.pose.bones["head"].tail]}

if RENDER:
    sc.render.resolution_percentage = RES; sc.eevee.taa_render_samples = 16; os.makedirs(kit.RENDERS, exist_ok=True); t0 = time.time(); tags = {"side": [], "moba": []}
    per = {}
    for n in clips:
        air = n in AIR; right = n in ("attack1", "attack_air1")
        kit.VIEWS["side5"] = (270 if right else 90, 10, 12.0 if air else 9.6, (0, 0.55, 1.6 if air else 0.95), 50)
        kit.VIEWS["moba5"] = kit.VIEWS["moba"] if not air else (45, 55, 13.0, (0, 0.3, 1.3), 45)       # wings spread: same angles, pulled back to fit the span
        A.assign(n)
        for view, key in (("side5", "side"), ("moba5", "moba")):
            kit.set_view(view)
            for f in FRAMES[n]:
                sc.frame_set(f); tag = f"{n}_{key}_f{f:03d}"; tags[key].append(tag); per.setdefault(n, []).append(tag)
                sc.render.filepath = os.path.join(kit.RENDERS, f"{PASS}_{tag}.png"); bpy.ops.render.render(write_still=True)
    rep["render_s"] = round(time.time() - t0, 1); rep["renders"] = len(tags["side"]) + len(tags["moba"])
    if DETAIL:
        os.makedirs(DETAIL, exist_ok=True)
        for n, tg in per.items(): kit.contact_sheet(PASS, views=tg, cols=4, scale=1.0, out=os.path.join(DETAIL, f"{PASS}_{n}.png"))
    rep["sheet_moba"] = kit.contact_sheet(PASS, views=tags["moba"], cols=8, scale=1.0, out=os.path.join(kit.REVIEW, "anim5_moba.png" if PASS == "anim5_pass" else PASS + "_moba.png"))
    rep["sheet_side"] = kit.contact_sheet(PASS, views=tags["side"], cols=8, scale=1.0)        # last: also becomes review/latest.png
A.clear(); sc.frame_set(1)
with open(os.path.join(ROOT, "review", PASS + ".json"), "w") as fh: json.dump(rep, fh, indent=1)
print("ANIMCHECK", json.dumps(rep))
