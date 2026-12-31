"""Side by side with yolowen's picture: the model in pose_picture, lit like the picture (cool light from above, red glow from the cloak), under the reference.
  blender -b hadal.blend --python scripts/hadal_compare.py -- review/hadal_model/compare.jpg   (never saves the .blend)"""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, numpy as np, math, os, tempfile, hadal_poses as Q, hadal_view as V
from mathutils import Quaternion, Vector
out = sys.argv[-1]; W, H = 1600, 800; rig = bpy.data.objects['HadalRig']; rig.animation_data_clear(); p = Q.Pose(rig); Q.picture(p)
for b in rig.pose.bones: b.rotation_quaternion = p.q.get(b.name, Quaternion()); b.location = p.loc.get(b.name, (0, 0, 0))
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.view_settings.view_transform = 'Standard'; sc.eevee.taa_render_samples = 64
m = bpy.data.materials['M_Hadal_Glow'].node_tree; im = next(n for n in m.nodes if n.type == 'TEX_IMAGE'); b = m.nodes['Principled BSDF']; m.links.new(im.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.0
w = sc.world = bpy.data.worlds.new('sea'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.0035, .013, .021, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.
def lamp(kind, loc, at, e, c, size=1.): l = bpy.data.lights.new('l', kind); l.energy = e; l.color = c; o = bpy.data.objects.new('l', l); o.location = loc; o.rotation_euler = (Vector(loc) - Vector(at)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(o); (setattr(l, 'size', size) if kind == 'AREA' else None)
c = Vector(p.head('chest')); lamp('SUN', (-1.0, -.9, 3.2), (0, 0, 1), 1.0, (.55, .66, 1.)); lamp('AREA', (-1.5, -4.5, 3.0), (0, 0, 1), 62, (.90, .66, .86), 3)      # weak cool light from the surface
for x, y, z, e in ((.55, .28, .35, 16), (-.45, .28, .10, 14), (.15, .35, -.35, 14)): l = bpy.data.lights.new('r', 'POINT'); l.energy = e; l.color = (1, .10, .26); l.shadow_soft_size = .25; o = bpy.data.objects.new('r', l); o.location = c + Vector((x, y, z)); sc.collection.objects.link(o)      # the cloak shines on him from behind
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.angle = math.radians(48); at = Vector((.36, 0, 1.12)); cam.location = at + Vector((0, -4.7, .15)); cam.rotation_euler = (cam.location - at).to_track_quat('Z', 'Y').to_euler()
t = os.path.join(tempfile.gettempdir(), f'cmp{os.getpid()}.png'); sc.render.filepath = t; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
def px(f): i = bpy.data.images.load(f, check_existing=False); i.scale(W, H); a = np.empty(W * H * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(H, W, 4)
V.save(out, np.concatenate([px(t), px(r"C:\Champ Tester\refs\champion2\yolowen_reference.webp")], 0)); os.remove(t)
