"""hadal_idea_poses.py - eight dynamic stills of Hadal with the Cup Lance, to find new spells (docs/HADAL_SPELL_IDEAS.md). Opens hadal.blend, never saves it; uses the jelly system (hadal_jelly.py) and changes nothing in it.
  look:  blender -b hadal.blend --python scripts/hadal_idea_poses.py -- look OUTDIR name,name [size]      one sheet per pose: black shape and colour from yolowen's camera, three quarters, side; prints hands, elbows, lance against body
  view:  ... -- view out.png name "az,el,dist,height;..." [size]
  check: ... -- check - name,name                         the numbers only
  save:  ... -- save review/hadal_ideas/ideas.blend [dive]      or: scripts/hadal_ideas.sh [dive] does save, export and the exchange of the file in one go
A pose = the channels of the body as in the clips (steady), the bell (`e`: -1 shut .. 1.35 full dome, or `ribs`: the way every piece of every rib points), and streams for tentacles, feelers and cloak: the water of the clips first,
then `tent`, `fil`, `cloth` say which way each piece should point and how much of that counts. Ways are world directions; D(az, el): degrees from the front, his left positive, and degrees up. He faces -Y, x is his left, metres."""
import sys; sys.path.insert(0, r"C:\Champ Tester\scripts")
import bpy, os, time, numpy as np, hadal_jelly as J, hadal_anim as M, hadal_story_poses as T, hadal_parts as H
from mathutils import Vector, Quaternion, Matrix
from hadal_jelly import pol, vec, A, nrm, SK, CK, TN, FL, Pulse, narrow, REST0
D = lambda az, el=0.: vec((az, el)); TA = A([22.5, -22.5, -67.5, -112.5, -157.5, 157.5, 112.5, 67.5]); RA = A([0, -45, -90, -135, 180, 135, 90, 45], float); LEN = .1
def way(*w, n=5):
    """n directions along a chain from a few given ones, turning evenly."""
    w = [A(x, float) for x in w]; q = np.linspace(0, len(w) - 1, n); return A([nrm(w[int(i)] * (1 - (i - int(i))) + w[min(int(i) + 1, len(w) - 1)] * (i - int(i))) for i in q])
def curl(w, axis, deg, start=2):
    """The end of a chain rolled up: every piece from `start` on turns `deg` degrees more about the axis."""
    w = A(w).copy(); axis = nrm(A(axis, float))
    for j in range(start, len(w)): w[j:] = A([A(Quaternion(Vector(axis), np.radians(deg)) @ Vector(x)) for x in w[j:]])
    return w
POSE = {}
def pose(f): POSE[f.__name__] = f; return f
def P(**k): return k
SETS = {}
for S_, f_ in (('ideas', 'hadal_idea_shots.py'), ('dive', 'hadal_dive_shots.py')):      # round 1, and the six moments of the dive
    n_ = set(POSE); exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f_), encoding='utf8').read()); SETS[S_] = [x for x in POSE if x not in n_]
# ================================================================ from words to joints
def world(p, x):
    """Hands and lance put at places in the world. tip + axis: where the point of the lance is and which way it points; hold: the right hand grips the shaft there (metres from the grip point); R, L = (wrist, fingers point, palm looks, elbow toward, fist)."""
    if 'tip' in x: ax = vec(x['axis']); M.spear(p, A(x['tip'], float) - ax * 1.5, ax, x.get('roll', 0))
    for s in 'RL':
        if 'hold' + s in x: t, away, pole = x['hold' + s]; w, d, pl = p.shaft(s, t, A(away, float)); p.reach(s, w, w + A(pole, float), pl, .80, d)
        elif s in x:
            w, d, pl, pole, k = x[s]; [p.q.pop(n, None) for n in p.names if n.endswith('_' + s) and n.startswith(('finger', 'thumb'))]; p.sub('hand_' + s); w = A(w, float); p.reach(s, w, w + A(pole, float), A(pl, float), k, nrm(A(d, float)))
def build(p, name):
    """Joints and turns of one still: (q, loc, size)."""
    k = POSE[name](); e = k.pop('e', 0.); put = k.pop('world', {}); own = {n: k.pop(n, None) for n in ('ribs', 'tent', 'fil', 'cloth')}; settle = k.pop('settle', 2.); fat = k.pop('long', 1.); wing = k.pop('wing', 1.)
    k.setdefault('cloak', [(0, REST0, (0, .1, .05), 0), (LEN, REST0, (0, .1, .05), 0)]); dry = A(k.pop('sea', (0, 0, 0)), float); k.setdefault('cape', .20); c = J.clip(LEN, False, J.I0, pulse=Pulse(extra=((0, e, 'f'), (9, e, 'f'))), home=None, **k)
    if dry.any(): c['sea'] = lambda t: dry
    if own['ribs'] is not None: w, d = own['ribs']; w = np.full(3, w) if np.ndim(w) == 0 else A(w); c['drape'] = lambda t, w=w, d=A(d): (w, d)
    st = J.Stage(p, c); N = st.N; L = st.len['cloak'] * wing
    if own['cloth'] is not None:
        w, d = own['cloth']; d = A(d); r = st.B[0]['cloak']; G = st.cloak[0]; o = nrm(np.diff(G, axis=1)); g = nrm(o * (1 - w) + d * w); X = np.concatenate([r[:, None], r[:, None] + np.cumsum(g * L[..., None], 1)], 1); st.cloak = [X] * (N + 1)
    st.len = {**st.len, 'cloak': L}; W, _ = J.water(st, warm=round(settle * 240)); n_ = 24; st.N = n_ * 4; B0 = st.B; st.B = [B0[0]] * (st.N + 1); st.cloak = [st.cloak[0]] * (st.N + 1); K = J.cloth(st)[-1]; st.B = B0; st.N = N
    B, size = st.bell(LEN); Lt = st.len['tent'] * J.GROW * fat; X = W[-1]; lg = 1 + (J.long(c['pulse'], LEN) - 1) * np.arange(1, 6) / 3.6; tl = Lt * lg; t = J.supple(J.string(X[:8], tl), tl, 62); Lf = st.len['fil'] * J.GROWF; f = J.string(X[8:], Lf)
    def mix(X, L, o):
        if o is None: return X
        w, d = o; w = A(w, float); w = w[None, :, None] if w.ndim == 1 else w[..., None] if w.ndim == 2 else w; g = nrm(nrm(np.diff(X, axis=1)) * (1 - w) + A(d) * w); return np.concatenate([X[:, :1], X[:, :1] + np.cumsum(g * L[..., None], 1)], 1)
    t = mix(t, tl, own['tent']); f = mix(f, Lf, own['fil']); fr = dict(beads=X, size=size, long=1., skirt=B, cloak=K, tent=t, fil=f); g0 = J.GROW; J.GROW = g0 * fat * lg
    try: J.body(p, c, LEN); world(p, put); J.dress(p, st, N, fr, {})
    finally: J.GROW = g0
    if wing != 1:
        for q in CK: p.sc[q[0]] = (wing,) * 3; p.sub(q[0])
    q = {}
    for b in p.names: x = p.q.get(b, Quaternion()).copy(); x.normalize(); q[b] = x if x.w >= 0 else -x
    return q, {n: tuple(p.loc.get(n, (0, 0, 0))) for n in ('hips', 'trident')}, {n: tuple(v) for n, v in p.sc.items()}
def start():
    rig, o = bpy.data.objects['HadalRig'], bpy.data.objects['Hadal']; rig.animation_data_clear(); p = J.Body(rig, o); M.CL['idle']; M.keys(p, ['stand']); J.FIN.update(M.KEY['stand']['fin']); return p
def wear(p, R): p.q, p.loc, p.sc = {n: q.copy() for n, q in R[0].items()}, dict(R[1]), dict(R[2]); p.solve(); J.put(p)
# ================================================================ pictures and numbers
def lance(p):
    """The Cup Lance in place of the trident, for the pictures only."""
    z = np.load(r"C:\Champ Tester\review\hadal_weapon\lance.npz"); m = bpy.data.meshes.new('lance'); m.from_pydata(z['pos'].tolist(), [], z['idx'].tolist()); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons)); a = m.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', z['col'].astype(np.float32).ravel()); o = bpy.data.objects.new('lance', m); bpy.context.scene.collection.objects.link(o)
    k = bpy.data.materials.new('lance'); k.use_nodes = True; n = k.node_tree; b = n.nodes['Principled BSDF']; v = n.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'c'; n.links.new(v.outputs[0], b.inputs['Base Color']); b.inputs['Emission Color'].default_value = (1, .05, .16, 1); n.links.new(v.outputs[1], b.inputs['Emission Strength']); m.materials.append(k)
    h = p.o; g = h.vertex_groups['trident'].index; vg = h.vertex_groups.new(name='_hide'); vg.add([x.index for x in h.data.vertices if any(q.group == g and q.weight > .5 for q in x.groups)], 1, 'ADD'); d = h.modifiers.new('hide', 'MASK'); d.vertex_group = '_hide'; d.invert_vertex_group = True; return o
def prop(name):
    """What the PM built for a shot, grey, to see that he fits it: only in the pictures."""
    f = {'giant': 'whale'}.get(name); f = f and rf"C:\Champ Tester\review\hadal_ideas\props\{f}.npz"; [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.name.startswith('prop_')]
    if f and os.path.exists(f): z = np.load(f); m = bpy.data.meshes.new('prop'); m.from_pydata(z['pos'].tolist(), [], z['idx'].reshape(-1, 3).tolist()); bpy.context.scene.collection.objects.link(bpy.data.objects.new('prop_' + name, m)); q = z['pos']; k = q[np.linalg.norm(q[:, :2] - A(p_[0]), axis=1) < .12]; print('   prop under his left palm: z', round(float(k[:, 2].max()), 2) if len(k) else None)
p_ = [(.45, -.75)]
def lay(p, o): o.matrix_world = p.rig.matrix_world @ p.M['trident'] @ p.b['trident'].matrix_local.inverted()
def shoot(size, az, el, d, h, at=(0, 0), fov=30., black=False):
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = size; sc.view_settings.view_transform = 'Standard'; sc.eevee.taa_render_samples = 4 if black else 12; cam = bpy.data.objects.get('ICam')
    if not cam:
        cam = bpy.data.objects.new('ICam', bpy.data.cameras.new('ICam')); sc.collection.objects.link(cam); w = sc.world = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.55, .62, .6, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
        l = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); l.data.energy = 3.2; l.data.color = (1, .94, .84); l.rotation_euler = Vector((.9, -.5, 2.1)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(l)
        bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; g.name = 'ground'; m = bpy.data.materials.new('ground'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.42, .36, .27, 1); g.data.materials.append(m)
    bpy.data.objects['ground'].hide_render = black; sc.render.film_transparent = black; sc.render.image_settings.color_mode = 'RGBA'; cam.data.angle = np.radians(fov); cam.data.clip_start = .05; cam.data.clip_end = 200; sc.camera = cam; a, e = np.radians(az), np.radians(el); c = Vector((*at, h)); cam.location = c + Vector((np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e))) * d; cam.rotation_euler = (cam.location - c).to_track_quat('Z', 'Y').to_euler()
    tmp = os.path.join(bpy.app.tempdir, 'shot.png'); sc.render.filepath = tmp; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(tmp, check_existing=False); q = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im); q = q.reshape(size, size, 4)
    if black: q[..., :3] = .9 * (1 - q[..., 3:]); q[..., 3] = 1
    return q
def numbers(p, name):
    """Hands on the shaft, how straight the elbows are, wrists, and what comes too near to the coral head."""
    m = p.M['trident']; y = A(m.to_quaternion() @ Vector((0, 1, 0))); o = A(m.translation); X = J.Body.mesh(p) if not any(x.type == 'MASK' for x in p.o.modifiers) else None; out = []
    for s in 'RL':
        g = A(p.F('hand_' + s) @ Vector(H.GRIP if s == 'R' else [-H.GRIP[0], *H.GRIP[1:]])); d = g - o; t = d @ y; a, b, c, h = [A(p.head(n + s)) for n in ('upperarm_', 'forearm_', 'hand_', 'hand_')]; h = A(p.tail('hand_' + s)); ang = lambda u, v: np.degrees(np.arccos(np.clip(nrm(u) @ nrm(v), -1, 1))); out.append(f'{s}: off shaft {np.linalg.norm(d - y * t):.3f} at {t:+.2f}, elbow bent {ang(b - a, c - b):.0f}, wrist {ang(c - b, h - c):.0f}')
    return '; '.join(out) + f''' lance point {np.round(o + y * 1.5, 2)}, butt z {(o - y * .92)[2]:.2f}; hips {np.round(A(p.head("hips")), 2)} head {np.round(A(p.head("head")), 2)} wrists R {np.round(A(p.head("hand_R")), 2)} L {np.round(A(p.head("hand_L")), 2)}''', o, y
def near(p, o, y):
    ms = [x for x in p.o.modifiers if x.type == 'MASK']; [setattr(x, 'show_viewport', False) for x in ms]; X = J.Body.mesh(p); [setattr(x, 'show_viewport', True) for x in ms]; G = J.groups(p.o) if hasattr(J, 'groups') else {}; r = []
    for g, v in G.items():
        if g == 'trident': continue
        q = X[v] - o; t = q @ y; d = np.linalg.norm(q - t[:, None] * y, axis=1); rad = np.where((t > .38) & (t < .97), .27, np.where((t >= .97) & (t < 1.5), .07, 0)); n = int((d < rad).sum())
        if n: r.append(f'{g} {n}')
    s = []; k = X[np.linalg.norm(X[:, :2], axis=1) < .25]
    for g, v in G.items():
        if g in ('trident', 'hand', 'finger', 'thumb'): continue
        q = X[v] - o; t = q @ y; d = np.linalg.norm(q - t[:, None] * y, axis=1); n = int(((d < .022) & (t > -.92) & (t < .4)).sum())
        if n: s.append(f'{g} {n}')
    r.append('| through the shaft: ' + (', '.join(s) or 'nothing')); r = [' '.join(r[:-1]) or 'nothing', r[-1], f'| free over the origin up to {k[:, 2].min() if len(k) else 9:.2f}']
    return 'in the coral: ' + ' '.join(r) + f'; lowest {X[:, 2].min():.2f}, highest {X[:, 2].max():.2f}'
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; p = start()
    if a[0] in ('look', 'view', 'check'):
        import hadal_view as V; w = lance(p)
        for n in (a[1:2] if a[0] == 'rig' else a[2].split(',')):
            t0 = time.time(); R = build(p, n); wear(p, R); lay(p, w); s, o, y = numbers(p, n); print(f'== {n} ({time.time() - t0:.1f} s) {s}\n   {near(p, o, y)}', flush=True); z = int(a[-1]) if a[-1].isdigit() else 460; mid = A(p.head('hips')); h = float(np.clip(mid[2], .8, 2.2))
            if a[0] == 'check': continue
            p_[0] = A(p.tail('hand_L'))[:2]; prop(n)
            if a[0] == 'view': S = [shoot(z, *map(float, v.split(','))) for v in a[3].split(';')]
            else: S = [shoot(z, 180, 56, 28, h, mid[:2], 16, True), shoot(z, 180, 56, 28, h, mid[:2], 16), shoot(z, -35, 14, 10, h, mid[:2]), shoot(z, 90, 6, 10, h, mid[:2])]
            V.save(a[1] if a[0] == 'view' else os.path.join(a[1], n + '.png'), np.concatenate(S, 1))
    elif a[0] == 'save':
        out = os.path.abspath(a[1]); assert 'hadal_ideas' in out; names = SETS.get(a[2]) or a[2].split(',') if len(a) > 2 else SETS['ideas']; R = {n: build(p, n) for n in names}; rig = p.rig
        for x in list(bpy.data.actions): bpy.data.actions.remove(x)
        ad = rig.animation_data_create(); bpy.context.scene.render.fps = 30; f = A([1., 4., 7.]); bones = [b for b in p.names if b != 'root']; sized = sorted({b for r in R.values() for b in r[2]} | {'trident'})
        for n in names:
            x = bpy.data.actions.new(n); x.use_fake_user = True; ad.action = x; q, loc, sc = R[n]
            def curve(path, i, v, g): c = x.fcurve_ensure_for_datablock(rig, path, index=i, group_name=g); c.keyframe_points.add(3); c.keyframe_points.foreach_set('co', np.stack([f, np.full(3, v)], 1).ravel()); c.keyframe_points.foreach_set('interpolation', [1] * 3); c.update()
            for b in bones: [curve(f'pose.bones["{b}"].rotation_quaternion', i, q[b][i], b) for i in range(4)]
            for b in ('hips', 'trident'): [curve(f'pose.bones["{b}"].location', i, loc[b][i], b) for i in range(3)]
            for b in sized: [curve(f'pose.bones["{b}"].scale', i, sc.get(b, (1, 1, 1))[i], b) for i in range(3)]
            ad.action = None
        for b in rig.pose.bones: b.matrix_basis.identity()
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 7; bpy.ops.wm.save_as_mainfile(filepath=out, copy=True, compress=True); print('saved', out, names, len(sized), 'bones with a size')
if __name__ == '__main__' and '--' in sys.argv: main()
