"""hadal_build.py - builds Hadal from nothing: shapes, painted textures, skeleton, weights, poses > hadal.blend. Background Blender, no hand work:
  blender -b --factory-startup --python scripts/hadal_build.py -- [--paint all|name,name|none] [--look out.png view,view] [--size 620]
Textures land in review/hadal_model/T_Hadal_Body.png and T_Hadal_Glow.png; --paint with names repaints only those pieces. --dir review/hadal_skin and --save review/hadal_skin/body.blend put textures and file elsewhere."""
import sys, os, time; ROOT = r"C:\Champ Tester"; sys.path.insert(0, os.path.join(ROOT, 'scripts')); T0 = time.time()
import bpy, numpy as np, hadal_parts as H, hadal_paint as X, hadal_rig as R, hadal_view as V
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from concurrent.futures import ThreadPoolExecutor
ARG = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; opt = lambda k, d=None: ARG[ARG.index(k) + 1] if k in ARG else d; TEX = os.path.join(ROOT, *opt('--dir', 'review/hadal_model').split('/')); os.makedirs(TEX, exist_ok=True); say = lambda *a: print(*a, f'({time.time() - T0:.1f} s)', flush=True)
V.clear(); K = H.build(); PT = K.parts
for p in PT:
    g = H.normals(p); N = p['N']
    if isinstance(N, tuple): n = N[1]; g[:, :n.shape[1]] = n
    elif N is not None: g = N * 1.; bad = np.linalg.norm(g, axis=-1) < .5; g[bad] = [0, 0, 1]
    p['n'] = g; p['f'] = H.faces(p); p['ao'] = np.ones(p['P'].shape[:2])
def shade(names, hits, far, k=1., rays=28, off=.007):
    """How much open sky each point sees among the listed pieces."""
    pick = lambda q: [p for p in PT if p['skin'].startswith(q)]; vs, fs = [], []
    for p in pick(hits):
        if p.get('draw') is False: continue
        b = len(vs); m = p['P'].shape[1]; vs += [Vector(x) for x in p['P'].reshape(-1, 3)]; fs += [[b + i * m + j for i, j in q] for q in p['f']]
    tree = BVHTree.FromPolygons(vs, fs); i = np.arange(rays) + .5; z = 1 - 2 * i / rays; a = i * 2.39996; D = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
    for p in pick(names):
        if p.get('sheet') and p.get('draw') is not False: continue
        P, N = p['P'].reshape(-1, 3), p['n'].reshape(-1, 3); o = np.ones(len(P))
        for j in range(len(P)):
            d = D[D @ N[j] > .12]; w = d @ N[j]; s = Vector(P[j] + N[j] * off); t = [tree.ray_cast(s, Vector(x), far)[3] for x in d]; o[j] = 1 - (w * [0 if q is None else 1 - (q / far) ** .5 for q in t]).sum() / w.sum()
        p['ao'] = (1 - k + k * o).reshape(p['P'].shape[:2])
PAINT = opt('--paint', 'all')
if PAINT != 'none':
    shade(('torso', 'arm', 'head', 'haircap', 'hair', 'collar', 'fin', 'spine', 'finger', 'frill'), ('torso', 'arm', 'head', 'hair', 'collar', 'finger', 'frill'), .16); shade(('skirt',), ('skirt',), .28, off=.02); say('light')
    todo = list(X.RECT) if PAINT == 'all' else PAINT.split(','); first = {}
    for p in PT: first.setdefault(p['skin'], p)
    with ThreadPoolExecutor(5) as ex: done = dict(zip(todo, ex.map(lambda s: X.piece(first[s], s), todo)))
    say('painted')
    for at in ('body', 'glow'):
        f = os.path.join(TEX, f'T_Hadal_{at.title()}.npy'); a = np.load(f) if os.path.exists(f) and PAINT != 'all' else np.zeros((2048, 2048, 3), np.float16) + .05
        for s in todo:
            if X.RECT[s][0] == at: _, x, y, w, h, _ = X.RECT[s]; a[y:y + h, x:x + w] = done[s]
        np.save(f, a); V.save(f[:-4] + '.png', np.dstack([a.astype(np.float32), np.ones((2048, 2048), np.float32)]))
    say('textures')
def material(name, img, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(img); i.location = (-400, 200); t.links.new(i.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0; m.use_backface_culling = False; return m
MAT = [material('M_Hadal_Body', os.path.join(TEX, 'T_Hadal_Body.png'), .62), material('M_Hadal_Glow', os.path.join(TEX, 'T_Hadal_Glow.png'), .7)]
# one mesh
vs, vn, fs, uvs, nor, mi, sm_, wt = [], [], [], [], [], [], [], []
for p in PT:
    if p.get('draw') is False: continue
    P, N, (n, m) = p['P'], p['n'], p['P'].shape[:2]; c = n - 1 if p['wrap'] else n; b = len(vs); vs += list(P[:c].reshape(-1, 3)); W = [(q, np.broadcast_to(w, (n, m))[:c].reshape(-1)) for q, w in p['W']]; tot = {}
    for q, w in W: tot[q] = tot.get(q, 0) + w
    names = list(tot); M = np.stack([tot[q] for q in names], 1); o = np.argsort(-M, 1)[:, :4]
    for j in range(c * m): k = [(names[i], M[j, i]) for i in o[j] if M[j, i] > .012]; s = sum(w for _, w in k); assert s > 0, p['name']; wt.append([(q, w / s) for q, w in k])
    for q in p['f']:
        fs.append([b + (i % c) * m + j for i, j in q]); mi.append(p['mat'] == 'glow'); sm_.append(not p['flat']); g = np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]]); g = g / (np.linalg.norm(g) + 1e-12)
        for i, j in q: uvs.append(X.uv(p['skin'], i / (n - 1), j / (m - 1) if p.get('vv') is None else p['vv'][j])); nor.append(g if p['flat'] else N[i, j])
o = V.mesh('Hadal', vs, fs, None); me = o.data; [me.materials.append(m) for m in MAT]; assert len(me.loops) == len(uvs)
me.polygons.foreach_set('material_index', np.array(mi, np.int32)); me.polygons.foreach_set('use_smooth', np.array(sm_, bool)); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', np.array(uvs, np.float32).ravel()); me.normals_split_custom_set([tuple(map(float, x)) for x in nor]); me.update()
rig = R.make(K); o.parent = rig; a = o.modifiers.new('Armature', 'ARMATURE'); a.object = rig; vg = {n: o.vertex_groups.new(name=n) for n in K.bones}
for i, w in enumerate(wt):
    for n, x in w: vg[n].add([i], float(x), 'REPLACE')
tri = sum(len(f) - 2 for f in fs); say('triangles', tri, 'vertices', len(vs), 'bones', len(K.bones), 'corners without weight', sum(1 for v in me.vertices if not v.groups), 'most weights', max(len(v.groups) for v in me.vertices)); P = np.array(vs); say('box', P.min(0).round(2), P.max(0).round(2))
if '--poses' in ARG:
    import hadal_poses; hadal_poses.make(rig, K); say('poses')
if '--look' in ARG: i = ARG.index('--look'); V.shots(ARG[i + 1], ARG[i + 2].split(','), int(opt('--size', 620)), 'BLENDER_EEVEE'); say('look')
if '--nosave' not in ARG:
    for im in bpy.data.images:
        if im.filepath: im.pack()
    bpy.context.scene.render.fps = 30; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, *opt('--save', 'hadal.blend').split('/')), compress=True); say('saved')
