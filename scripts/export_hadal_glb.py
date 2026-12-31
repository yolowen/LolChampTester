"""export_hadal_glb.py - writes Hadal's glb from hadal.blend. Never saves the .blend, never writes into web/ unless --out says so:
  blender -b hadal.blend --python scripts/export_hadal_glb.py -- --out review/hadal_model/hadal.glb [--clips name,name] [--fps 60]
One clip per action, 30 frames a second (or --fps, as the keys were laid), metres, textures as webp inside the file. Prints what it wrote and checks it."""
import bpy, os, sys, json, struct
A = sys.argv[sys.argv.index('--') + 1:]; OUT = os.path.abspath(A[A.index('--out') + 1]); rig = bpy.data.objects['HadalRig']; body = bpy.data.objects['Hadal']; sc = bpy.context.scene; sc.render.fps = int(A[A.index('--fps') + 1]) if '--fps' in A else 30
clips = A[A.index('--clips') + 1].split(',') if '--clips' in A else [a.name for a in bpy.data.actions]; ad = rig.animation_data_create(); ad.action = None
for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
f = 1
for n in clips:
    t = ad.nla_tracks.new(); t.name = n; s = t.strips.new(n, int(f), bpy.data.actions[n]); s.extrapolation = 'NOTHING'; f = s.frame_end + 10
    if s.action_slot is None and len(s.action.slots): s.action_slot = s.action.slots[0]
for b in rig.pose.bones: b.matrix_basis.identity()
for o in bpy.context.view_layer.objects: o.select_set(o in (rig, body))
bpy.context.view_layer.objects.active = rig; sc.frame_set(-20)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_image_format='WEBP', export_image_quality=90, export_yup=True, export_apply=False, export_skins=True, export_influence_nb=4, export_all_influences=False, export_def_bones=False, export_animations=bool(clips), export_animation_mode='NLA_TRACKS', export_anim_slide_to_zero=True, export_force_sampling=True, export_optimize_animation_size=True, export_normals=True, export_tangents=False, export_morph=False)
d = open(OUT, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); acc = j['accessors']; tri = sum(acc[p['indices']]['count'] // 3 for m in j['meshes'] for p in m['primitives'])
print('exported', OUT, f'{len(d) / 1e6:.2f} MB', 'triangles', tri, 'joints', len(j['skins'][0]['joints']), 'materials', [m['name'] for m in j['materials']], 'images', [(i['name'], i['mimeType']) for i in j.get('images', [])], 'clips', [a['name'] for a in j.get('animations', [])])
