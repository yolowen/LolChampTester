"""hadal_glb_slim.py - makes a glb with many clips small without changing what is seen:
  "C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" -I scripts/hadal_glb_slim.py in.glb out.glb [--thin stunned,die,...] [--rot .02] [--loc .0002]
1. A track (bone + rotation, place or size) that stands still at the bone's rest value in EVERY clip is dropped from every clip. One that moves in any clip stays in ALL clips (as one key where it stands still, added where it is missing):
   three.js leaves a bone at a wrong value when one clip has its track and the next has not.
2. Only in the clips named after --thin, keys that a straight line between their neighbours gives back (within --rot degrees, --loc metres or size) are left out. All other clips keep their moving keys to the bit.
Prints the size, and checks that all clips carry the same set of tracks."""
import sys, json, struct, numpy as np
a = sys.argv[1:]; opt = lambda n, d: a[a.index(n) + 1] if n in a else d; src, dst = a[:2]; thin = [x for x in opt('--thin', '').split(',') if x]; ROT, LOC = float(opt('--rot', .02)), float(opt('--loc', .0002))
d = open(src, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); B = d[28 + n:]; acc, view = j['accessors'], j['bufferViews']; W = dict(SCALAR=1, VEC3=3, VEC4=4)
def get(i):
    x = acc[i]; v = view[x['bufferView']]; assert x['componentType'] == 5126 and 'byteStride' not in v and 'sparse' not in x; w = W[x['type']]; return np.frombuffer(B, np.float32, x['count'] * w, v.get('byteOffset', 0) + x.get('byteOffset', 0)).reshape(-1, w)
rest = dict(rotation=(0, 0, 0, 1), translation=(0, 0, 0), scale=(1, 1, 1)); R = lambda k: np.array(j['nodes'][k[0]].get(k[1], rest[k[1]]), np.float32)
clips = {}; old = set()
for c in j['animations']:
    T = clips[c['name']] = {}
    for h in c['channels']: s = c['samplers'][h['sampler']]; assert s.get('interpolation', 'LINEAR') in ('LINEAR', 'STEP'); old |= {s['input'], s['output']}; T[h['target']['node'], h['target']['path']] = [get(s['input'])[:, 0], get(s['output'])]
eps = dict(rotation=2e-5, translation=2e-5, scale=2e-5); still = lambda v, k, r: (np.minimum(np.abs(v - r).max(1), np.abs(v + r).max(1)) if k[1] == 'rotation' else np.abs(v - r).max(1)).max() < eps[k[1]]
keys = sorted({k for T in clips.values() for k in T}); keep = [k for k in keys if not all(k not in T or still(T[k][1], k, R(k)) for T in clips.values())]
def between(t, v, i, m, rot):      # what the player makes of keys i and m, at all the keys between
    f = ((t[i + 1:m] - t[i]) / (t[m] - t[i]))[:, None]; p, q = v[i].astype(float), v[m].astype(float)
    if not rot: return np.abs(p + (q - p) * f - v[i + 1:m]).max()
    c = p @ q; q = -q if c < 0 else q; th = np.arccos(min(1, abs(c))); w = p + (q - p) * f if th < 1e-5 else (np.sin((1 - f) * th) * p + np.sin(f * th) * q) / np.sin(th); w /= np.linalg.norm(w, axis=1, keepdims=True); x = v[i + 1:m].astype(float); x /= np.linalg.norm(x, axis=1, keepdims=True)
    return np.degrees(2 * np.sqrt(np.maximum(0, 2 - 2 * np.abs((w * x).sum(1))))).max()
def lean(t, v, rot):
    out = [0]; i = 0; tol = ROT if rot else LOC; N = len(t)
    while i < N - 1:
        m = i + 1; st = 1
        while m < N - 1 and between(t, v, i, min(m + st, N - 1), rot) <= tol: m = min(m + st, N - 1); st = min(st * 2, 16)
        while st > 1:
            st //= 2
            if m + st <= N - 1 and between(t, v, i, m + st, rot) <= tol: m += st
        out.append(m); i = m
    return np.array(out)
gone = added = 0; data = {}
for c, T in clips.items():
    gone += sum(k not in keep for k in T); D = data[c] = {}
    for k in keep:
        if k not in T: D[k] = (np.zeros(1, np.float32), R(k)[None]); added += 1; continue
        t, v = T[k]
        if still(v, k, v[0]): D[k] = (t[:1], v[:1])
        elif c in thin: i = lean(t, v, k[1] == 'rotation'); D[k] = (t[i], v[i])
        else: D[k] = (t, v)
    if not any(len(t) > 1 and abs(t[-1] - max(x[0][-1] for x in T.values())) < 1e-6 for t, _ in D.values()): k = keep[0]; D[k] = (T[k][0][[0, -1]], T[k][1][[0, -1]])      # the clip keeps its length
# ---- the file again: everything but the old animation data, then the new
out = bytearray(); V, AC, mv, ma = [], [], {}, {}
def put(raw, v=None):
    while len(out) % 4: out.append(0)
    V.append({**(v or {}), 'buffer': 0, 'byteOffset': len(out), 'byteLength': len(raw)}); out.extend(raw); return len(V) - 1
used = {acc[i].get('bufferView') for i in range(len(acc)) if i not in old} | {i['bufferView'] for i in j.get('images', []) if 'bufferView' in i}
for i, v in enumerate(view):
    if i in used: mv[i] = put(B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']], v)
for i, x in enumerate(acc):
    if i not in old: ma[i] = len(AC); AC.append({**x, 'bufferView': mv[x['bufferView']]})
for m in j['meshes']:
    for p in m['primitives']: p['attributes'] = {k: ma[i] for k, i in p['attributes'].items()}; p['indices'] = ma[p['indices']]
for s in j['skins']: s['inverseBindMatrices'] = ma[s['inverseBindMatrices']]
for i in j.get('images', []): i['bufferView'] = mv[i['bufferView']]
seen = {}; pool = {'SCALAR': bytearray(), 'VEC3': bytearray(), 'VEC4': bytearray()}; late = []
def accessor(x):
    x = np.ascontiguousarray(x, np.float32); raw = x.tobytes(); ty = 'SCALAR' if x.ndim == 1 else f'VEC{x.shape[1]}'
    if (ty, raw) in seen: return seen[ty, raw]
    e = {'bufferView': ty, 'byteOffset': len(pool[ty]), 'componentType': 5126, 'count': len(x), 'type': ty}
    if ty == 'SCALAR': e.update(min=[float(x.min())], max=[float(x.max())])
    pool[ty] += raw; AC.append(e); late.append(e); seen[ty, raw] = len(AC) - 1; return len(AC) - 1
j['animations'] = [{'name': c, 'samplers': [{'input': accessor(t), 'output': accessor(v), 'interpolation': 'LINEAR'} for t, v in D.values()], 'channels': [{'sampler': i, 'target': {'node': k[0], 'path': k[1]}} for i, k in enumerate(D)]} for c, D in data.items()]
pv = {ty: put(bytes(p)) for ty, p in pool.items()}
for e in late: e['bufferView'] = pv[e['bufferView']]
while len(out) % 4: out.append(0)
j['accessors'], j['bufferViews'], j['buffers'] = AC, V, [{'byteLength': len(out)}]; J = json.dumps(j, separators=(',', ':')).encode(); J += b' ' * (-len(J) % 4)
open(dst, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(J) + len(out)) + struct.pack('<I4s', len(J), b'JSON') + J + struct.pack('<I4s', len(out), b'BIN\0') + out)
print(f'{len(d) / 1e6:.2f} MB -> {(28 + len(J) + len(out)) / 1e6:.2f} MB; {len(clips)} clips, {len(keep)} tracks in each of them, {len(keys) - len(keep)} kinds of track never move and are gone ({gone} tracks), {added} added at rest where they were missing')
print('same tracks in all clips:', len({tuple(sorted(D)) for D in data.values()}) == 1, '| size tracks', sum(k[1] == 'scale' for k in keep), '| place tracks', sum(k[1] == 'translation' for k in keep))
for c, D in data.items(): print(f'  {c:13s} {max(t[-1] for t, _ in D.values()):.3f} s  {sum(t.nbytes * 0 + v.nbytes for t, v in D.values()) / 1e6:.2f} MB', 'thinned' if c in thin else '')
