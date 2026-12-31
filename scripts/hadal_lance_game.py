"""The Cup Lance as a game model: few triangles, the sculpt's colours, glow and fine shape baked into textures (docs/HADAL_MODEL.md).
Run (about 1 min): "<Blender 5.2>/blender.exe" -b --factory-startup --python scripts/hadal_lance_game.py -- [triangles] [out.glb]
In: review/hadal_weapon/lance.npz (made by hadal_coral_looks.py). Out: web/public/champions/hadal/lance.glb, in the same place and size as the trident, for the bone `trident`."""
import bpy, sys, numpy as np, time
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; TRIS = int(a[0]) if a else 3200; OUT = a[1] if len(a) > 1 else 'web/public/champions/hadal/lance.glb'; T0 = time.time()
z = np.load('review/hadal_weapon/lance.npz'); P, C, I = z['pos'], z['col'], z['idx']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mesh(name):
    me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], I.tolist()); me.update(); ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); return ob
hi, lo = mesh('hi'), mesh('lance')
for n, col in (('col', np.c_[C[:, :3], np.ones(len(C))]), ('glow', np.c_[C[:, 3:4] * [1.0, .045, .15], np.ones(len(C))])):
    at = hi.data.color_attributes.new(n, 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', col.astype(np.float32).ravel())
# keep more triangles round the cups, where the outline matters
vg = lo.vertex_groups.new(name='keep'); w = np.clip(C[:, 3] * 1.5, 0, 1); [vg.add(np.flatnonzero((w > k / 8) & (w <= (k + 1) / 8)).tolist(), (k + 1) / 8, 'REPLACE') for k in range(1, 8)]
bpy.context.view_layer.objects.active = lo; lo.select_set(True)
m = lo.modifiers.new('d', 'DECIMATE'); m.ratio = TRIS / len(I); m.use_collapse_triangulate = True; m.vertex_group = 'keep'; m.invert_vertex_group = True; m.vertex_group_factor = .4; bpy.ops.object.modifier_apply(modifier='d'); lo.vertex_groups.clear()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
print('LANCE triangles', len(lo.data.polygons), round(time.time() - T0), 's')
def image(n, data): im = bpy.data.images.new(n, 1024, 1024, alpha=False); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return im
ims = {'col': image('lance_col', 0), 'glow': image('lance_glow', 0), 'nrm': image('lance_nrm', 1)}
mh = bpy.data.materials.new('hi'); mh.use_nodes = True; nt = mh.node_tree; nt.nodes.clear(); vc = nt.nodes.new('ShaderNodeVertexColor'); em = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(vc.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o.inputs[0]); hi.data.materials.append(mh)
ml = bpy.data.materials.new('M_Hadal_Lance'); ml.use_nodes = True; nl = ml.node_tree; bs = next(n for n in nl.nodes if n.type == 'BSDF_PRINCIPLED'); bs.inputs['Roughness'].default_value = .5; tex = {}
for k, im in ims.items(): t = tex[k] = nl.nodes.new('ShaderNodeTexImage'); t.image = im
lo.data.materials.append(ml); sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'; b = sc.render.bake; b.use_selected_to_active = True; b.cage_extrusion = .012; b.max_ray_distance = .03; b.margin = 8
hi.select_set(True)
for k, kind in (('col', 'EMIT'), ('glow', 'EMIT'), ('nrm', 'NORMAL')):
    if kind == 'EMIT': vc.layer_name = k
    nl.nodes.active = tex[k]; bpy.ops.object.bake(type=kind); print('LANCE baked', k, round(time.time() - T0), 's')
nl.links.new(tex['col'].outputs[0], bs.inputs['Base Color']); nl.links.new(tex['glow'].outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1
nm = nl.nodes.new('ShaderNodeNormalMap'); nl.links.new(tex['nrm'].outputs[0], nm.inputs['Color']); nl.links.new(nm.outputs[0], bs.inputs['Normal'])
for im in ims.values(): im.pack()
hi.select_set(False); bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88, export_yup=True, export_apply=True); print('LANCE saved', OUT, round(time.time() - T0), 's')
