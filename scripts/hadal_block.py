"""Quick look at the shapes without paint: blender -b --python hadal_block.py -- out.png view,view,..."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import time; t = time.time(); import bpy, numpy as np, hadal_parts as H, hadal_view as V
V.clear(); COL = dict(torso=(.33, .08, .13), head=(.38, .10, .15), arm=(.28, .07, .12), finger=(.03, .02, .04), spike=(.04, .025, .05), fin=(.05, .03, .07), spine=(.05, .03, .06), hair=(.6, .62, .68), haircap=(.35, .36, .4), collar=(.35, .12, .6), web=(.9, .05, .1), bladefin=(.75, .05, .1), eye=(1, 1, 1), cloak_in=(.85, .04, .09), cloak_out=(.09, .03, .06), filament=(.12, .05, .15), skirtA=(.45, .03, .17), skirtB=(.38, .02, .10), petal0=(.50, .12, .55), petal1=(.42, .14, .65), petal2=(.60, .10, .45), tent0=(.09, .04, .15), tent1=(.10, .04, .16), rock=(.08, .08, .11), seam=(1, .05, .1)); COL.update(tent0=(.10,.05,.16), tent1=(.11,.05,.16), skirtC=(.30, .02, .12), frill=(.20, .08, .28), shell=(.45, .40, .42))
K = H.build(); print('parts', time.time() - t); tri = {}; mats = {}
for p in K.parts:
    if p.get('draw') is False: continue
    p['n'] = H.normals(p); f = H.faces(p); m = p['P'].shape[1]; k = p['skin']; c = COL.get(k, (.12, .06, .16))
    tri_ = 0
    if k not in mats: mats[k] = bpy.data.materials.new(k); mats[k].diffuse_color = (*c, 1); mats[k].use_nodes = True; b = mats[k].node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .5; mats[k].use_backface_culling = False
    n = sum(1 if False else 2 for q in f); tri[k] = tri.get(k, 0) + n; o = V.mesh(p['name'], p['P'].reshape(-1, 3), [[a * m + b for a, b in q] for q in f], mats[k], not p['flat'])
print('triangles about', sum(tri.values()), tri, 'bones', len(K.bones)); a = sys.argv[sys.argv.index('--') + 1:]
V.shots(a[0], a[1].split(','), int(a[2]) if len(a) > 2 else 560, 'BLENDER_EEVEE' if len(a) < 4 else a[3]); print('done', time.time() - t)
