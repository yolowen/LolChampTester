"""mantle_prepaint_bg.py - mantle pass: refresh lowpoly/T_Kit_Game_Albedo_prepaint.png ONLY on the changed faces (shingles + softened
top patch, face attr mt_chg > 2 mm) from the re-baked bake_*.npy, using the pass-2 composite (albedo_params.json). Other texels keep
their bytes. Run: blender -b kit_champion_lowpoly.blend --python scripts/mantle_prepaint_bg.py -- check|write"""
import bpy, os, sys, json, shutil, numpy as np
ROOT = r"C:\Champ Tester"
for s in ("kit_lib", "lowpoly_lib", "lowpoly2_lib", "lowpoly2c_lib"): exec(open(os.path.join(ROOT, "scripts", s + ".py")).read())
mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "check"
PRE = os.path.join(LP_DIR, "T_Kit_Game_Albedo_prepaint.png"); RES = 2048
def load(path):
    im = bpy.data.images.load(path, check_existing=False); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    w, h = im.size; bpy.data.images.remove(im); return a.reshape(h, w, 4)[..., :3]
p = json.load(open(os.path.join(LP_DIR, "albedo_params.json")))
alb, pm, part = build_albedo(p); new = lin2srgb(alb); old = load(PRE)
if mode == "check":
    d = np.abs(new - old)[pm]; print("CHECK mean", float(d.mean()), "p99", float(np.percentile(d, 99)), "max", float(d.max()), flush=True)
else:
    gk = bpy.data.objects["GAME_Kit"]; me = gk.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
    tl = np.zeros(n * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tp = np.zeros(n, np.int32); me.loop_triangles.foreach_get("polygon_index", tp)
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    chg = np.zeros(len(me.polygons), np.float32); me.attributes["mt_chg"].data.foreach_get("value", chg)
    M = dil(raster_tris(uv[tl[chg[tp] > 0.002]] * RES, RES), 6)
    bk = os.path.join(LP_DIR, "T_Kit_Game_Albedo_prepaint_premantle.png")
    if not os.path.exists(bk): shutil.copy(PRE, bk)
    out = old.copy(); out[M] = new[M]; save_png(out, PRE); print("WROTE", int(M.sum()), "texels", flush=True)
