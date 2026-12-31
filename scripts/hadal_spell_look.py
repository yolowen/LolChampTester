"""hadal_spell_look.py - Hadal's spell clips (hadal_jelly.py) as strips, with the Cup Lance in his hand: above from yolowen's camera, below from the side.
  <Blender 5.2>/blender.exe -b -t 6 hadal.blend --python scripts/hadal_spell_look.py -- out.jpg clip 0,.1,.2 [size] [gx,gy: he turns round his way by this many turns until 0.233, as the game does in Q]"""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, numpy as np, time, hadal_idea_poses as I, hadal_jelly as J, hadal_view as V
from mathutils import Matrix, Vector
import os
a = sys.argv[sys.argv.index("--") + 1:]; out, name, ts, z = os.path.abspath(a[0]), a[1], list(map(float, a[2].split(','))), int(a[3]) if len(a) > 3 else 300; p = I.start(); w = I.lance(p); t0 = time.time(); R = J.clipdata(p, name); rows = [[], [], []]; rig = p.rig
for t in ts:
    J.load(p, R, t); rig.matrix_world = Matrix.Identity(4); J.put(p)
    if name == 'riptide': k = min(1, t / .233); c = Vector((0, 0, 1.9)); rig.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(-2 * np.pi * k, 4, 'Y') @ Matrix.Translation(-c)
    bpy.context.view_layer.update(); I.lay(p, w)
    rows[0].append(I.shoot(z, 180, 56, 28, 1., (0, 0), 14)); rows[1].append(I.shoot(z, 90, 6, 12, 1.2, (0, 0), 26)); rows[2].append(I.shoot(z, -35, 14, 12, 1.2, (0, 0), 26))
V.save(out, np.concatenate([np.concatenate(r, 1) for r in rows[::-1]], 0)); s, o, y = I.numbers(p, name); print('LOOK', name, round(time.time() - t0, 1), 's', s)
