"""anim14_build_bg.py - build Kit's cocoon recall into the .blend. Background Blender, Blender closed on the PC.
  try it:  blender.exe -b kit_champion_lowpoly.blend --python scripts/anim14_build_bg.py -- --glb review/recall/try.glb      (one clip for scripts/game_shots.mjs, the .blend stays as it is)
  keep it: blender.exe -b kit_champion_lowpoly.blend --python scripts/anim14_build_bg.py                                     (saves the .blend; then run export_web_glb.py)"""
import bpy, json, sys, os
ROOT = r"C:\Champ Tester"; av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
exec(open(ROOT + r"\scripts\kit_lib.py", encoding="utf-8").read()); exec(open(ROOT + r"\scripts\anim_lib.py", encoding="utf-8").read())
before = set(a.name for a in bpy.data.actions); A = Anim(); rep = [A.build("recall")]
if av:      # how big Kit is at each moment, in game units (60 per metre): x half width, y front / back, z low / high
    A.assign("recall"); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    for f in (1, 13, 28, 40, 44, 47, 50, 60, 90, 97, 130, 166, 172, 180, 183, 186, 200):
        sc.frame_set(f); dg.update(); lo = [9e9] * 3; hi = [-9e9] * 3
        for o in bpy.data.collections["GAME"].objects:
            if o.type != "MESH" or not len(o.data.vertices): continue
            e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices); co = np.empty(n * 3); me.vertices.foreach_get("co", co); w = np.array(o.matrix_world if o.name in ("GAME_Kit",) else e.matrix_world); p = co.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]; e.to_mesh_clear()
            lo = [min(a, b) for a, b in zip(lo, p.min(0))]; hi = [max(a, b) for a, b in zip(hi, p.max(0))]
        print("BOX", f, "x", round(max(-lo[0], hi[0]) * 60), "y", round(lo[1] * 60), round(hi[1] * 60), "z", round(lo[2] * 60), round(hi[2] * 60))
A.clear(); after = set(a.name for a in bpy.data.actions); print("ANIM14", json.dumps({"new": sorted(after - before), "lost": sorted(before - after), "clips": rep}))
if av: sys.argv = [sys.argv[0], "--", "--model-only", "--clips", "recall", "--out", os.path.join(ROOT, av[1])]; exec(open(ROOT + r"\scripts\export_web_glb.py", encoding="utf-8").read())
else: bpy.ops.wm.save_mainfile()
