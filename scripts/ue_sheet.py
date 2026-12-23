"""ue_sheet.py — contact sheet from Unreal capture PNGs, built with Blender's bundled Python (system Python has no Pillow).

    "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" -b --python scripts/ue_sheet.py -- <pass> <png> [<png> ...]

Writes review/<pass>.png and review/latest.png (tiles 1000 px wide, left to right, in the order given). Paths may be
relative to the project root. Nothing in any .blend is touched (factory empty session).
"""
import bpy, sys, os
import numpy as np

ROOT = r"C:\Champ Tester"
argv = sys.argv[sys.argv.index("--") + 1:]
name, files = argv[0], argv[1:]
W = 1000
tiles = []
for f in files:
    p = f if os.path.isabs(f) else os.path.join(ROOT, f)
    im = bpy.data.images.load(p); w, h = im.size
    a = np.zeros(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1]
    H = int(h * W / w); ys = (np.arange(H) * h / H).astype(int); xs = (np.arange(W) * w / W).astype(int)
    tiles.append(a[ys][:, xs])
H = max(t.shape[0] for t in tiles)
sheet = np.zeros((H, W * len(tiles), 4), np.float32); sheet[..., 3] = 1
for i, t in enumerate(tiles):
    sheet[:t.shape[0], i * W:(i + 1) * W] = t
out = bpy.data.images.new("sheet", W * len(tiles), H, alpha=True)
out.pixels.foreach_set(sheet[::-1].ravel())
for n in (name + ".png", "latest.png"):
    out.filepath_raw = os.path.join(ROOT, "review", n); out.file_format = "PNG"; out.save()
print("SHEET", os.path.join(ROOT, "review", name + ".png"), W * len(tiles), H)
