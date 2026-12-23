"""anim9_build_bg.py - rebuild the basic attacks so they chain, and the combat stance (pass 9) into the .blend and SAVE it. Background Blender, Blender closed on the PC.
  blender.exe -b kit_champion_lowpoly.blend --python scripts/anim9_build_bg.py"""
import bpy, json
ROOT = r"C:\Champ Tester"
exec(open(ROOT + r"\scripts\kit_lib.py", encoding="utf-8").read()); exec(open(ROOT + r"\scripts\anim_lib.py", encoding="utf-8").read())
before = set(a.name for a in bpy.data.actions); A = Anim(); rep = [A.build(c) for c in ("attack1", "attack2", "attack3", "attack_air1", "attack_air2", "stance")]; A.clear()
after = set(a.name for a in bpy.data.actions); bpy.ops.wm.save_mainfile(); print("ANIM9", json.dumps({"new": sorted(after - before), "lost": sorted(before - after), "clips": rep}))
