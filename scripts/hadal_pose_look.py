"""Quick look at poses: blender -b hadal.blend --python scripts/hadal_pose_look.py -- out.png pose,pose az,el,dist,height[;...] [size]   (never saves)"""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, numpy as np, hadal_poses as Q, hadal_view as V
from mathutils import Quaternion
a = sys.argv[sys.argv.index('--') + 1:]; rig = bpy.data.objects['HadalRig']; f = dict(Q.CLIPS); size = int(a[3]) if len(a) > 3 else 480; pics = []; views = [tuple(map(float, v.split(','))) for v in a[2].split(';')]
rig.animation_data_clear()
for n in a[1].split(','):
    p = Q.Pose(rig); f[n](p)
    for b in rig.pose.bones: b.rotation_quaternion = p.q.get(b.name, Quaternion()); b.location = p.loc.get(b.name, (0, 0, 0))
    bpy.context.view_layer.update(); V.shots(a[0], views, size, 'BLENDER_EEVEE', cols=len(views)); im = bpy.data.images.load(a[0], check_existing=False); w, h = im.size; x = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(x); pics.append(x.reshape(h, w, 4)); bpy.data.images.remove(im)
V.save(a[0], np.concatenate(pics[::-1], 0))
