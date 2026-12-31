"""Measures the rig in every pose: triangle pairs that cross between groups (rest pose is the yardstick), stretched edges, joints that lose volume.
  blender -b hadal.blend --python scripts/hadal_check.py"""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, numpy as np, hadal_poses as Q, hadal_paint as X
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree
rig, o = bpy.data.objects['HadalRig'], bpy.data.objects['Hadal']; rig.animation_data_clear(); me = o.data; F = [tuple(p.vertices) for p in me.polygons]; uv = me.uv_layers[0].data; sk = []
for p in me.polygons:
    c = np.mean([uv[l].uv for l in p.loop_indices], 0) * 2048; at = 'glow' if p.material_index else 'body'; sk.append(next(k for k, (a, x, y, w, h, _) in X.RECT.items() if a == at and x <= c[0] <= x + w and y <= c[1] <= y + h))
sk = np.array(sk); G = {'cloak': ['cloak_out'], 'body': ['torso', 'arm', 'head', 'finger', 'fingerweb', 'frill'], 'tentacles': ['tent0', 'tent1'], 'skirt': ['skirtA', 'skirtB', 'skirtC']}; ids = {g: np.nonzero(np.isin(sk, k))[0] for g, k in G.items()}
E = np.array([e.vertices[:] for e in me.edges]); grp = {g.index: g.name for g in o.vertex_groups}
def ring(bone): return [v.index for v in me.vertices if any(grp[g.group] == bone and g.weight > .3 for g in v.groups)]
EL = {s: ring('elbow_' + s) for s in 'LR'}; base = None
for n, f in [('rest', None)] + Q.CLIPS:
    p = Q.Pose(rig)
    if f: f(p)
    for b in rig.pose.bones: b.rotation_quaternion = p.q.get(b.name, Quaternion()); b.location = p.loc.get(b.name, (0, 0, 0))
    bpy.context.view_layer.update(); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = np.empty(len(ev.vertices) * 3); ev.vertices.foreach_get('co', P); P = P.reshape(-1, 3); V = [Vector(x) for x in P]; T = {g: BVHTree.FromPolygons(V, [F[i] for i in ids[g]]) for g in ids}
    x = {f'{a}/{b}': len(T[a].overlap(T[b])) for a, b in (('cloak', 'body'), ('cloak', 'tentacles'), ('skirt', 'tentacles'))}; L = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); el = {s: np.sqrt(np.linalg.eigvalsh(np.cov(P[EL[s]].T))[1]) for s in 'LR'}
    if 'where' in sys.argv and n == 'test_fold':
        for i, j in T['cloak'].overlap(T['body']): q = ids['body'][j]; print('X', sk[q], P[list(F[q])].mean(0).round(2), 'side', 'cloak u', np.round(uv[me.polygons[int(ids['cloak'][i])].loop_indices[0]].uv[0] * 2048 / 920, 2))
    if base is None: base = L, el
    r = L / np.maximum(base[0], .004); print(f'{n:13s}', x, 'edges stretched over 2x:', int((r > 2).sum()), 'worst', r.max().round(1), 'elbow thickness against rest', {s: round(float(el[s] / base[1][s]), 2) for s in el})
