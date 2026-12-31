"""anim15_build_bg.py - build Kit's take-off (breaking free) into the .blend. Background Blender, Blender closed on the PC.
  try it:  blender.exe -b kit_champion_lowpoly.blend --python scripts/anim15_build_bg.py -- --glb review/takeoff/try.glb      (one clip for scripts/game_shots.mjs, the .blend stays as it is)
  keep it: blender.exe -b kit_champion_lowpoly.blend --python scripts/anim15_build_bg.py                                     (saves the .blend; then run export_web_glb.py)"""
import bpy, json, sys, os
ROOT = r"C:\Champ Tester"; av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
exec(open(ROOT + r"\scripts\kit_lib.py", encoding="utf-8").read()); exec(open(ROOT + r"\scripts\anim_lib.py", encoding="utf-8").read())
before = set(a.name for a in bpy.data.actions); A = Anim(); rep = [A.build("takeoff")]
A.clear(); after = set(a.name for a in bpy.data.actions); print("ANIM15", json.dumps({"new": sorted(after - before), "lost": sorted(before - after), "clips": rep}))
if av: sys.argv = [sys.argv[0], "--", "--model-only", "--clips", "takeoff", "--out", os.path.join(ROOT, av[1])]; exec(open(ROOT + r"\scripts\export_web_glb.py", encoding="utf-8").read())
else: bpy.ops.wm.save_mainfile()
