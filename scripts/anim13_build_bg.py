"""anim13_build_bg.py - build Kit's defeat (ground and air) into the .blend and SAVE it. Background Blender, Blender closed on the PC.
  blender.exe -b kit_champion_lowpoly.blend --python scripts/anim13_build_bg.py"""
import bpy, json
ROOT = r"C:\Champ Tester"
exec(open(ROOT + r"\scripts\kit_lib.py", encoding="utf-8").read()); exec(open(ROOT + r"\scripts\anim_lib.py", encoding="utf-8").read())
before = set(a.name for a in bpy.data.actions); A = Anim(); rep = [A.build(c) for c in ("defeat", "defeat_air")]; A.clear()
after = set(a.name for a in bpy.data.actions); bpy.ops.wm.save_mainfile(); print("ANIM13", json.dumps({"new": sorted(after - before), "lost": sorted(before - after), "clips": rep}))
