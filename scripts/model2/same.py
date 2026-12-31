"""same.py - Kit model 2, "same Kit, better made", complete: body.py build(), then wings.py build() on the same file.
  Since 2026-12-23 kit_champion_lowpoly.blend IS this model, so rebuild from the backup of the old one:
  blender -b kit_champion_lowpoly_pre_model2.blend --python scripts/model2/same.py                 -> kit_model2_same.blend (about 1 minute; the source file is never saved)
  option after "--": out=<file>.blend"""
import bpy, importlib.util, os, sys
ROOT = r"C:\Champ Tester"
def load(n):
    p = importlib.util.spec_from_file_location("kit2_" + n, os.path.join(ROOT, "scripts", "model2", n + ".py")); m = importlib.util.module_from_spec(p); p.loader.exec_module(m); return m
def build():
    load("body").build(); load("wings").build()
if __name__ == "__main__":
    ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []; out = next((a[4:] for a in ARGS if a.startswith("out=")), os.path.join(ROOT, "kit_model2_same.blend"))
    assert os.path.basename(out) != "kit_champion_lowpoly.blend"; build(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=True)
    t = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.collections["GAME"].objects if o.type == "MESH"}; print("SAME", sum(t.values()), t, "saved", out)
