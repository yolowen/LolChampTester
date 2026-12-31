"""hadal_view.py - quick pictures in background Blender: several views side by side in one PNG."""
import bpy, numpy as np, os, math, tempfile
from mathutils import Vector
def clear(): bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name, v, f, mat=None, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(int(i) for i in q) for q in f]); m.update(); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    if smooth: m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    if mat: m.materials.append(mat)
    return o
VIEWS = {   # azimuth from the front (his left is positive), elevation, distance, middle height
    'game': (0, 56, 6.6, .75), 'gameback': (180, 56, 6.6, .75), 'front': (0, 8, 6.4, 1.1), 'back': (180, 8, 6.4, 1.1), 'side': (90, 8, 6.4, 1.1), 'q': (35, 14, 5.6, 1.1), 'top': (0, 89, 7, .5),
    'chest': (0, 5, 2.4, 1.35), 'chestq': (40, 8, 2.4, 1.35), 'chestback': (180, 8, 2.6, 1.3), 'chestside': (90, 5, 2.4, 1.35), 'face': (0, 2, .82, 1.71), 'faceq': (38, 6, .82, 1.71), 'faceside': (90, 0, .82, 1.71), 'facegame': (0, 50, 1.4, 1.72), 'skirt': (20, 35, 4.2, .4), 'hand': (60, 10, 1.1, .85), 'hip': (15, 12, 1.7, .95), 'shoulder': (35, 20, 1.3, 1.45), 'hem': (15, 38, 1.9, .25)}
def shots(out, views, size=520, engine='BLENDER_WORKBENCH', cols=4, light=True, samples=8, fov=30, at=None):
    sc = bpy.context.scene; sc.render.engine = engine; sc.render.resolution_x = sc.render.resolution_y = size; sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.get('ViewCam')
    if not cam: cam = bpy.data.objects.new('ViewCam', bpy.data.cameras.new('ViewCam')); sc.collection.objects.link(cam)
    cam.data.angle = math.radians(fov); cam.data.clip_start = .02; sc.camera = cam
    if engine == 'BLENDER_WORKBENCH': s = sc.display.shading; s.light = 'STUDIO'; s.color_type = 'TEXTURE' if not light else 'MATERIAL'; s.show_cavity = True; s.cavity_type = 'BOTH'; s.show_shadows = False
    elif not sc.world:
        w = sc.world = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .62, .6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
        l = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); l.data.energy = 3.2; l.data.color = (1, .94, .84); l.rotation_euler = Vector((.9, -.5, 2.1)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(l)
    if engine != 'BLENDER_WORKBENCH':
        try: sc.eevee.taa_render_samples = samples
        except Exception: pass
    pics = []; tmp = os.path.join(tempfile.gettempdir(), f'hv_{os.getpid()}.png'); sc.render.filepath = tmp; sc.render.image_settings.file_format = 'PNG'
    for v in views:
        az, el, d, h = VIEWS[v] if isinstance(v, str) else v[:4]; c = Vector(at if at else (0, 0, h)); c.z = h; a, e = math.radians(az), math.radians(el)
        cam.location = c + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * d; cam.rotation_euler = (cam.location - c).to_track_quat('Z', 'Y').to_euler(); bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False); px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im); pics.append(px.reshape(size, size, 4))
    save(out, grid(pics, cols)); os.remove(tmp)
def grid(pics, cols):
    s = pics[0].shape[0]; rows = math.ceil(len(pics) / cols); o = np.ones((rows * s, cols * s, 4), np.float32) * .1; o[..., 3] = 1
    for i, p in enumerate(pics): r, c = divmod(i, cols); y = (rows - 1 - r) * s; o[y:y + s, c * s:c * s + s] = p
    return o
def save(out, a, q=90):
    h, w = a.shape[:2]; im = bpy.data.images.new('sheet', w, h); im.pixels.foreach_set(np.ascontiguousarray(a, np.float32).ravel()); im.filepath_raw = out; im.file_format = 'JPEG' if out.endswith('jpg') else 'PNG'; im.save(quality=q) if out.endswith('jpg') else im.save(); bpy.data.images.remove(im)
