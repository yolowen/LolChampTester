"""anim_sheet_bg.py — contact sheet of chosen clip FRAMES from chosen views (default: the 56° MOBA camera + side). BACKGROUND Blender, never saves.

  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b "C:\\Champ Tester\\kit_champion_lowpoly.blend" ^
      --python "C:\\Champ Tester\\scripts\\anim_sheet_bg.py" -- --pass anim4_pass --shots tailflip:8,climb:10,dive:5 [--views moba,side] [--scale 0.5]

Renders renders/current/<pass>_<clip>_f<nn>_<view>.png at 50 % and tiles them: one row per view, one column per shot → review/<pass>.png (+ latest.png).
"""
import bpy, sys, os, time
ROOT = r"C:\Champ Tester"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PASS = argv[argv.index("--pass") + 1] if "--pass" in argv else "anim_sheet"
SHOTS = [(x.split(":")[0], int(x.split(":")[1])) for x in argv[argv.index("--shots") + 1].split(",")]
VIEWS = argv[argv.index("--views") + 1].split(",") if "--views" in argv else ["moba", "side"]
SCALE = float(argv[argv.index("--scale") + 1]) if "--scale" in argv else 0.5
exec(open(os.path.join(ROOT, "scripts", "kit_lib.py")).read())
exec(open(os.path.join(ROOT, "scripts", "anim_lib.py")).read())
A = Anim(); sc = bpy.context.scene
sc.render.resolution_percentage = 50; os.makedirs(kit.RENDERS, exist_ok=True); tags = []; t0 = time.time()
for view in VIEWS:
    kit.set_view(view)
    for clip, f in SHOTS:
        A.assign(clip); sc.frame_set(f); tag = f"{clip}_f{f:03d}_{view}"; tags.append(tag)
        sc.render.filepath = os.path.join(kit.RENDERS, f"{PASS}_{tag}.png"); bpy.ops.render.render(write_still=True)
A.clear(); sc.frame_set(1)
out = kit.contact_sheet(PASS, views=tags, cols=len(SHOTS), scale=SCALE)
print("SHEET", out, round(time.time() - t0, 1), "s")
