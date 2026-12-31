"""hadal_body_swap.py - puts a new body (mesh, weights, textures) on Hadal's finished animations. Both files must have the same skeleton at rest (checked):
  "C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -I scripts/hadal_body_swap.py body.glb clips.glb out.glb
body.glb: from review/hadal_skin/body.blend with export_hadal_glb.py --clips pose_stand; clips.glb: what hadal_glb_slim.py wrote (e.g. review/hadal_whip/clips14.glb). The .blend files with the animations still hold the OLD body: run this after every new bake."""
import sys, json, struct, numpy as np
def read(f): d = open(f, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; return json.loads(d[20:20 + n]), d[28 + n:]
(a, A), (c, C) = read(sys.argv[1]), read(sys.argv[2]); W = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16); S = {5121: 1, 5123: 2, 5125: 4, 5126: 4}
def raw(j, B, i): x = j['accessors'][i]; v = j['bufferViews'][x['bufferView']]; o = v.get('byteOffset', 0) + x.get('byteOffset', 0); assert 'byteStride' not in v; return B[o:o + x['count'] * W[x['type']] * S[x['componentType']]]
sa, sc = a['skins'][0], c['skins'][0]; na, nc = [[j['nodes'][k]['name'] for k in s['joints']] for j, s in ((a, sa), (c, sc))]; Ma, Mc = [np.frombuffer(raw(j, B, s['inverseBindMatrices']), np.float32).reshape(-1, 16) for j, B, s in ((a, A, sa), (c, C, sc))]
assert set(na) == set(nc), 'other bones'; off = max(np.abs(Ma[na.index(n)] - Mc[nc.index(n)]).max() for n in na); assert off < 1e-5, ('the skeletons differ', off); turn = np.array([nc.index(n) for n in na], np.uint8)

# ---- build 1 (yolowen, 2026-12-29): bigger hands, head and shoulder fins, built into mesh and rest pose, so no clip and no game code knows of it. The hands grow round the place where they hold the lance, so it stays in the fist.
SIZE = {'hand': 1.30, 'head': 1.18, 'fin': 1.25, 'lance': 1.10}      # the lance itself is scaled in arm() of web/src/view/hadalmodel.js: same number
SH = np.array([.288, .012, 1.476]); U = lambda *v: np.array(v) / np.linalg.norm(v); GRIP = SH + .305 * U(.62, .02, -.785) + .285 * U(.50, -.34, -.80) + .075 * U(.42, -.36, -.83) + [-.02, -.028, 0]      # hadal_sdf.py, hadal_parts.GRIP
bind = {n: np.linalg.inv(Ma[i].reshape(4, 4).T) for i, n in enumerate(na)}; at = lambda n: bind[n][:3, 3].copy(); moved = {n: at(n) for n in na}; groups = []
for s, m in (('L', 1), ('R', -1)): f = [n for n in na if n.startswith(('finger', 'thumb')) and n.endswith('_' + s)]; groups += [(SIZE['hand'], np.array([GRIP[0] * m, GRIP[2], -GRIP[1]]), ['hand_' + s] + f, f), (SIZE['fin'], at('shoulderfin_' + s), ['shoulderfin_' + s], [])]
groups.append((SIZE['head'], at('head'), ['head', 'hair', 'crown_L', 'crown_R'], ['hair', 'crown_L', 'crown_R'])); groups.append((SIZE['lance'], at('trident'), [], ['trident_tip']))
for k, p, _, js in groups:
    for n in js: moved[n] = p + k * (moved[n] - p)
def grown(p):
    v = np.frombuffer(raw(a, A, p['attributes']['POSITION']), np.float32).reshape(-1, 3).astype(float); J = np.frombuffer(raw(a, A, p['attributes']['JOINTS_0']), np.uint8).reshape(-1, 4); w = np.frombuffer(raw(a, A, p['attributes']['WEIGHTS_0']), np.float32).reshape(-1, 4); o = v.copy()
    for k, c0, ns, _ in groups: x = (w * np.isin(J, [na.index(n) for n in ns])).sum(1)[:, None]; o += x * (k - 1) * (v - c0)
    return o.astype(np.float32)
node = {n['name']: (i, n) for i, n in enumerate(c['nodes']) if 'name' in n}; up = {j: n['name'] for n in c['nodes'] for j in n.get('children', []) if 'name' in n}; new_bind = {n: bind[n].copy() for n in na}; clipped = {(h['target']['node'], h['target']['path']) for q in c['animations'] for h in q['channels']}
for n in na: new_bind[n][:3, 3] = moved[n]
for n in na:
    if np.abs(moved[n] - at(n)).max() > 1e-6: i, q = node[n]; assert (i, 'translation') not in clipped, n; q['translation'] = [float(x) for x in (np.linalg.inv(new_bind[up[i]]) @ new_bind[n])[:3, 3]]
IBM = np.stack([np.linalg.inv(new_bind[n]).T.reshape(16) for n in nc]).astype(np.float32)
old = {i for m in c['meshes'] for p in m['primitives'] for i in [*p['attributes'].values(), p['indices']]}; pics = {i['bufferView'] for i in c['images']}; out = bytearray(); V, AC, mv, ma = [], [], {}, {}
def put(b, v=None):
    while len(out) % 4: out.append(0)
    V.append({**({k: x for k, x in (v or {}).items() if k in ('target',)}), 'buffer': 0, 'byteOffset': len(out), 'byteLength': len(b)}); out.extend(b); return len(V) - 1
keep = {x['bufferView'] for i, x in enumerate(c['accessors']) if i not in old}
for i, v in enumerate(c['bufferViews']):
    if i in keep: o = v.get('byteOffset', 0); mv[i] = put(C[o:o + v['byteLength']], v)
for i, x in enumerate(c['accessors']):
    if i not in old: ma[i] = len(AC); AC.append({**x, 'bufferView': mv[x['bufferView']]})
def bring(i, joints=False):
    x = a['accessors'][i]; b = raw(a, A, i)
    if joints: assert x['componentType'] == 5121; b = turn[np.frombuffer(b, np.uint8)].tobytes()
    AC.append({**{k: q for k, q in x.items() if k != 'byteOffset'}, 'bufferView': put(b)}); return len(AC) - 1
mats = {m['name']: i for i, m in enumerate(c['materials'])}; prims = []
def place(p): v = grown(p); AC.append({**{k: q for k, q in a['accessors'][p['attributes']['POSITION']].items() if k != 'byteOffset'}, 'bufferView': put(v.tobytes()), 'min': v.min(0).tolist(), 'max': v.max(0).tolist()}); return len(AC) - 1
for p in a['meshes'][0]['primitives']: prims.append({'attributes': {k: place(p) if k == 'POSITION' else bring(i, k == 'JOINTS_0') for k, i in p['attributes'].items()}, 'indices': bring(p['indices']), 'material': mats[a['materials'][p['material']]['name']]})
c['meshes'][0]['primitives'] = prims; new = {i['name']: i for i in a['images']}
for i in c['images']: v = a['bufferViews'][new[i['name']]['bufferView']]; o = v.get('byteOffset', 0); i['bufferView'] = put(A[o:o + v['byteLength']])
AC.append({'bufferView': put(IBM.tobytes()), 'componentType': 5126, 'count': len(nc), 'type': 'MAT4'})
for s in c['skins']: s['inverseBindMatrices'] = len(AC) - 1
for n in c['animations']:
    for s in n['samplers']: s['input'], s['output'] = ma[s['input']], ma[s['output']]
c['accessors'], c['bufferViews'] = AC, V
while len(out) % 4: out.append(0)
c['buffers'] = [{'byteLength': len(out)}]; J = json.dumps(c, separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4)
open(sys.argv[3], 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(J) + len(out)) + struct.pack('<II', len(J), 0x4E4F534A) + J + struct.pack('<II', len(out), 0x004E4942) + out)
print('new body on', len(c['animations']), 'clips,', sum(AC[p['indices']]['count'] // 3 for p in prims), 'triangles,', f'{len(out) / 1e6:.1f} MB, skeleton differs by', float(off))
