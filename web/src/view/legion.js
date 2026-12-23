import * as THREE from 'three';
import { noise } from '../maps/garden.js';
import { C, M, Shape, V, clamp, lerpC } from './shape.js';

/** The Temple Guard: how the minions look and move. Each body is cut into parts (legs, torso, arm, head...). Every frame the pose of all parts of all minions
 *  goes to the graphics card as one small picture, so a whole army is one draw per kind. Looks only: hits are decided in engine/lane.js. */
export const TEAM = { blue: { main: C(0x1f7fe0), light: C(0x7fd0ff), dark: C(0x123f86) }, red: { main: C(0xd01028), light: C(0xff5a5c), dark: C(0x5a0820) } };
const SCALE = 1.15, MAX = 40, HALF = Math.PI / 2, TAU = Math.PI * 2;
const ball = (d = 2) => new THREE.IcosahedronGeometry(1, d), cyl = (a, b, h, n = 10) => new THREE.CylinderGeometry(a, b, h, n), box = (x, y, z) => new THREE.BoxGeometry(x, y, z), cone = (r, h, n = 8) => new THREE.ConeGeometry(r, h, n), dome = (r, n, m, a = HALF) => new THREE.SphereGeometry(r, n, m, 0, TAU, 0, a);
const paint = (lo, hi, y0, y1, rough = 0.25) => { lo = C(lo); hi = C(hi); return v => lerpC(lo, hi, (v.y - y0) / (y1 - y0) + (noise(v.x / 7 + 40, v.y / 7 + v.z / 9 + 40) - 0.5) * rough * 2); };   // darker below, lighter above
const team = (t, y0, y1) => paint(t.dark, t.light, y0 - (y1 - y0) * 0.1, y1 + (y1 - y0) * 0.45, 0.08), lamp = (t, k) => () => t.light.clone().multiplyScalar(k);
const STONE = (y0, y1) => { const p = paint(0x6f6a5e, 0xe2dac4, y0, y1, 0.35), moss = C(0x5f8a3e); return (v, n) => lerpC(p(v), moss, n ? (n.y - 0.6) * 2 * (noise(v.x / 12 + 9, v.z / 12 + 9) > 0.55) : 0); }, GOLD = (y0, y1) => paint(0x8a5a18, 0xf2c860, y0, y1, 0.1);
const both = f => [-1, 1].forEach(f), limb = (s, pts, r, c) => s.sweep(pts.map(p => V(...p)), r, c, { sides: 6, n: 6 });
const cape = (s, w0, w1, h, y, z, back, c, folds) => { const n = 8, m = 6, P = (i, j) => { const u = i / n * 2 - 1, v = j / m, w = w0 + (w1 - w0) * v; return V(u * w, y - h * v + Math.abs(u) * 4 * v, z - back * v * (1.2 - v * 0.2) + u * u * w * 0.55 + Math.sin(u * 9) * folds * v); }; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = P(i, j), b = P(i + 1, j), d = P(i, j + 1), e = P(i + 1, j + 1); s.tri(a, d, b, c(a), c(d), c(b)); s.tri(b, d, e, c(b), c(d), c(e)); } };

/* ---------- the models, in parts. All face +z; sizes before SCALE ---------- */
const BUILD = {
  melee(p, t) {
    const st = STONE(0, 105); both(k => p(k < 0 ? 'legR' : 'legL').add(box(17, 20, 24), st, M(k * 14, 10, 2)).add(cyl(9, 11, 20, 6), st, M(k * 13, 28, 0)));
    const b = p('body'); b.add(cyl(27, 19, 38, 6), st, M(0, 55, 0, 1, 1, 0.8)).add(cyl(22, 22, 9, 6), GOLD(34, 48), M(0, 40, 0, 1, 1, 0.85)).add(box(18, 24, 5), team(t, 18, 42), M(0, 29, 17)); cape(p('cape'), 20, 28, 56, 76, -16, 12, team(t, 18, 80), 3);
    both(k => { const a = p(k < 0 ? 'shield' : 'arm'); a.add(ball(1), st, M(k * 31, 72, 0, 15, 13, 15)); limb(a, [[k * 33, 68, 0], [k * 38, 54, 6], [k * 34, 46, 20]], [8, 7, 8], st); });
    const h = p('head'); h.add(cyl(17, 15, 24, 8), st, M(0, 88, 3)).add(dome(18, 10, 5), GOLD(94, 112), M(0, 96, 3)).add(box(26, 6, 6), lamp(t, 1.25), M(0, 90, 18)).add(box(5, 22, 6), st, M(0, 84, 21)); const crest = team(t, 98, 130); for (let i = 0; i < 6; i++) h.add(box(6, 22 - Math.abs(i - 2) * 2.5, 9), crest, M(0, 118 - i * i * 1.3, 17 - i * 9, 1, 1, 1, 0, -0.25 - i * 0.16));
    p('shield').add(cyl(26, 26, 7, 12), st, M(-40, 52, 26, 1, 1, 1, 0, HALF, 0.25)).add(cyl(20, 20, 9, 12), team(t, 30, 74), M(-40, 52, 27, 1, 1, 1, 0, HALF, 0.25)).add(ball(1), GOLD(44, 60), M(-41, 52, 33, 7));
    limb(p('arm'), [[36, 34, 24], [36, 60, 22], [37, 96, 20]], [4, 4, 4], paint(0x4a3018, 0x8a6238, 30, 100)); p('arm').add(box(22, 22, 40), st, M(37, 102, 20));
  },
  caster(p, t) {
    const st = STONE(8, 112), robe = team(t, 6, 78), b = p('body'); b.add(cyl(15, 32, 62, 10), robe, M(0, 40, 0)).add(cyl(33, 33, 6, 10), GOLD(4, 16), M(0, 10, 0)).add(cyl(23, 16, 18, 8), st, M(0, 76, 0));
    p('head').add(cone(25, 46, 8), robe, M(0, 104, -4, 1, 1, 1, 0, -0.2)).add(ball(1), paint(0x17202c, 0x2a3644, 80, 100), M(0, 90, 8, 15, 15, 12)); both(k => p('head').add(ball(0), lamp(t, 1.3), M(k * 6, 92, 19, 3.4)));
    both(k => limb(p(k < 0 ? 'hand' : 'arm'), [[k * 20, 78, 0], [k * 30, 64, 10], [k * 20, 60, 28]], [8, 7, 6], st));
    limb(p('arm'), [[28, 14, 26], [28, 70, 26], [28, 124, 24]], [3.4, 3.4, 3.4], GOLD(10, 130)); p('arm').add(new THREE.TorusGeometry(15, 3, 5, 14, 4.4), GOLD(124, 160), M(28, 140, 24, 1, 1, 1, 0, 0, -0.63)); p('gem').add(new THREE.OctahedronGeometry(1), lamp(t, 1.2), M(28, 142, 24, 10, 18, 10));
    for (let i = 0; i < 4; i++) { const a = i * HALF + 0.5; p('stones').add(ball(0), st, M(Math.cos(a) * 42, 34 + (i % 2) * 12, Math.sin(a) * 42, 8)); }
  },
  siege(p, t) {
    const st = STONE(0, 130); [['legFR', -1, 1], ['legFL', 1, 1], ['legBR', -1, -1], ['legBL', 1, -1]].forEach(([n, k, q]) => p(n).add(cyl(17, 20, 34, 7), st, M(k * 42, 18, q * 40)).add(ball(1), st, M(k * 40, 40, q * 36, 22, 20, 22)));
    p('body').add(dome(62, 9, 5, HALF * 1.1), (v, n) => (n && Math.abs(Math.sin(Math.atan2(v.z, v.x) * 4.5)) < 0.3 ? STONE(20, 140)(v, n) : team(t, 40, 110)(v)), M(0, 44, -4, 1, 1.05, 1.15)).add(cyl(68, 64, 14, 9), GOLD(30, 60), M(0, 46, -4, 1, 1, 1.12));
    const h = p('head'); h.add(ball(1), st, M(0, 58, 84, 25, 23, 30)).add(cone(9, 26, 5), GOLD(60, 100), M(0, 80, 104, 1, 1, 1, 0, 0.7)); both(k => h.add(ball(0), lamp(t, 1.3), M(k * 14, 66, 106, 5)));
    p('gun').add(cyl(21, 28, 66, 9), st, M(0, 118, 14, 1, 1, 1, 0, 0.95)).add(cyl(27, 27, 12, 9), GOLD(120, 160), M(0, 136, 40, 1, 1, 1, 0, 0.95)).add(cyl(18, 18, 4, 9), lamp(t, 1.2), M(0, 140, 46, 1, 1, 1, 0, 0.95));
  },
};

/* ---------- how they move ---------- */
const MA = new THREE.Matrix4(), MB = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P1 = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), S1 = new THREE.Vector3();
/** Turn a part about its joint (x, y, z), then shift it. `out` = parent x this. */
const joint = (out, parent, x, y, z, rx = 0, ry = 0, rz = 0, dx = 0, dy = 0, dz = 0, s = 1) => { MA.compose(P1.set(x + dx, y + dy, z + dz), Q.setFromEuler(E.set(rx, ry, rz)), S1.setScalar(s)); MB.makeTranslation(-x, -y, -z); out.multiplyMatrices(parent, MA).multiply(MB); return out; };
const ease = k => { k = clamp(k); return k * k * (3 - 2 * k); }, span = (t, a, b) => clamp((t - a) / (b - a)), snap = k => 1 - (1 - clamp(k)) ** 3;
/** Follow keys [time, value]: eases between them. */
const keys = (t, list) => { if (t <= list[0][0]) return list[0][1]; for (let i = 1; i < list.length; i++) if (t < list[i][0]) { const [a, x] = list[i - 1], [b, y, hit] = list[i], k = (t - a) / (b - a); return x + (y - x) * (hit ? k * k : ease(k)); } return list.at(-1)[1]; };

const POSE = {   // m = the part matrices, R = the root, w = how much it walks (0-1), ph = step phase, a = seconds since the attack began (large = none), s = time
  melee(m, R, { w, ph, a, s, hit, spin }) {
    const back = keys(a, [[0, 0], [0.2, 1], [0.24, 1], [hit, 0, 1]]), blow = keys(a, [[0.22, 0], [hit, 1, 1], [hit + 0.14, 0.92], [0.78, 0]]), step = Math.sin(ph), bob = Math.abs(Math.cos(ph)) * 5 * w, br = Math.sin(s * 1.9) * (1 - w);
    joint(m.body, R, 0, 40, 0, 0.13 * w - 0.32 * back + 0.62 * blow, 0.1 * step * w - 0.75 * back + 0.55 * blow, 0.05 * step * w, 0, bob - 5 * blow, -9 * back + 20 * blow);
    joint(m.legL, R, 13, 38, 0, -0.62 * step * w - 0.55 * blow - 0.1 * back, 0, 0, 0, Math.max(0, Math.cos(ph)) * 7 * w, 16 * blow); joint(m.legR, R, -13, 38, 0, 0.62 * step * w + 0.5 * blow, 0, 0, 0, Math.max(0, -Math.cos(ph)) * 7 * w, -4 * blow);
    joint(m.head, m.body, 0, 80, 0, -0.08 * w + 0.22 * back - 0.4 * blow + 0.02 * br, 0.55 * back - 0.4 * blow - 0.08 * step * w, 0); joint(m.cape, m.body, 0, 76, -14, 0.1 * br * 0.4 + (0.3 + 0.12 * Math.sin(ph * 2)) * w + 0.35 * blow - 0.1 * back, 0, 0.06 * Math.sin(ph) * w);
    joint(m.arm, m.body, 33, 70, 0, -0.16 * step * w - 1.75 * back + 1.25 * blow + 0.03 * br, 0, -0.35 * back + 0.35 * blow, 0, 8 * back, -6 * back + 12 * blow); joint(m.shield, m.body, -33, 70, 0, 0.14 * step * w - 0.3 * back + 0.5 * blow, 0.25 * back - 0.5 * blow, 0, 0, 0, 0);
  },
  caster(m, R, { w, ph, a, s, hit, spin }) {
    const back = keys(a, [[0, 0], [hit * 0.75, 1], [hit * 0.85, 1], [hit, 0, 1]]), cast = keys(a, [[hit * 0.8, 0], [hit, 1, 1], [hit + 0.12, 0.85], [1.05, 0]]), fl = Math.sin(s * 2.3 + spin) * 3.5 + 6 + 3 * w;
    joint(m.body, R, 0, 12, 0, 0.2 * w - 0.2 * back + 0.34 * cast, 0.35 * back - 0.3 * cast, 0.05 * Math.sin(ph * 0.5) * w, 0, fl + 12 * back - 4 * cast, -6 * back + 14 * cast);
    joint(m.head, m.body, 0, 84, 0, -0.1 * w + 0.12 * Math.sin(s * 1.4 + spin) * (1 - w) * 0.4 - 0.18 * back + 0.1 * cast, -0.25 * back + 0.2 * cast, 0); joint(m.hand, m.body, -20, 78, 0, -0.9 * back - 1.1 * cast, 0.2 * back, -0.5 * back);
    joint(m.arm, m.body, 24, 74, 4, -0.38 * back + 0.85 * cast + 0.05 * Math.sin(ph * 0.5) * w, 0, 0, 0, 26 * back + 4 * cast, -4 * back + 12 * cast); joint(m.gem, m.arm, 28, 142, 24, 0, s * 1.5 + spin, 0, 0, 0, 0, 1 + 0.9 * back + 0.25 * cast);
    joint(m.stones, R, 0, 40, 0, 0.12 * Math.sin(s + spin), s * 0.9 + spin + 5 * ease(span(a, 0, hit)) + 1.5 * snap(span(a, hit, hit + 0.5)), 0, 0, fl + 26 * back, 0, 1 - 0.32 * back + 0.5 * cast);
  },
  siege(m, R, { w, ph, a, s, hit }) {
    const back = keys(a, [[0, 0], [hit * 0.8, 1], [hit, 1]]) * (a < hit ? 1 : 0), kick = keys(a, [[hit - 1e-3, 0], [hit + 0.04, 1], [hit + 0.12, 0.9], [0.95, 0]]) * (a >= hit ? 1 : 0), br = Math.sin(s * 1.5) * (1 - w), st = Math.sin(ph), ct = Math.cos(ph);
    joint(m.body, R, 0, 34, 0, 0.12 * back - 0.24 * kick + 0.02 * Math.sin(ph * 2) * w, 0, 0.075 * st * w, 0, Math.abs(ct) * 4 * w - 8 * back + 4 * kick + br, 8 * back - 22 * kick);
    const leg = (o, x, z, k, up) => joint(o, R, x, 44, z, -0.42 * k * w + 0.22 * kick, 0, 0, 0, Math.max(0, up) * 10 * w, -6 * kick); leg(m.legFL, 41, 38, st, ct); leg(m.legBR, -41, -38, st, ct); leg(m.legFR, -41, 38, -st, -ct); leg(m.legBL, 41, -38, -st, -ct);
    joint(m.head, m.body, 0, 58, 60, 0.05 * Math.sin(ph * 2 + 1) * w + 0.04 * br + 0.35 * back - 0.45 * kick, 0.1 * Math.sin(s * 0.7) * (1 - w), 0, 0, 0, -10 * back); joint(m.gun, m.body, 0, 100, -6, 0.26 * back - 0.5 * kick, 0, 0, 0, -10 * kick, -5 * back - 26 * kick);
  },
};
const STRIDE = { melee: 46, caster: 60, siege: 62 };   // units walked per half circle of the step

const PRE = 'attribute vec3 color2; attribute float part; attribute vec4 look; uniform highp sampler2D uPose; varying vec4 vLook; mat4 pose() { int k = int(part + 0.5) * 4, r = gl_InstanceID; return mat4(texelFetch(uPose, ivec2(k, r), 0), texelFetch(uPose, ivec2(k + 1, r), 0), texelFetch(uPose, ivec2(k + 2, r), 0), texelFetch(uPose, ivec2(k + 3, r), 0)); }\n';
const wire = (m, tex, plain) => { m.onBeforeCompile = k => { k.uniforms.uPose = { value: tex }; k.vertexShader = PRE + k.vertexShader.replace('#include <begin_vertex>', 'vec3 transformed = (pose() * vec4(position, 1.0)).xyz; vLook = look;'); if (plain) return;
  k.vertexShader = k.vertexShader.replace('#include <beginnormal_vertex>', 'vec3 objectNormal = mat3(pose()) * normal;').replace('#include <color_vertex>', 'vColor = vec4(mix(color, color2, look.x), 1.0);');
  k.fragmentShader = 'varying vec4 vLook;\n' + k.fragmentShader.replace('#include <color_fragment>', 'diffuseColor.rgb *= vColor.rgb; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0, 0.92, 0.85), vLook.y); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0, 0.16, 0.12), vLook.z);'); }; m.customProgramCacheKey = () => `legion${plain}`; return m; };

class Kind {
  constructor(name) {
    this.name = name; this.parts = []; const make = t => { const list = new Map(); BUILD[name](n => { if (!list.has(n)) list.set(n, new Shape()); return list.get(n); }, t); return list; }, a = make(TEAM.blue), b = make(TEAM.red);
    const pos = [], nor = [], col = [], col2 = [], part = []; let i = 0; for (const [n, s] of a) { const t = b.get(n), c = V(0, 0, 0); for (let k = 0; k < s.p.length; k += 3) c.add(P1.set(s.p[k], s.p[k + 1], s.p[k + 2])); this.parts.push({ name: n, centre: c.multiplyScalar(3 / s.p.length) }); pos.push(...s.p); nor.push(...s.n); col.push(...s.c); col2.push(...t.c); for (let k = 0; k < s.p.length / 3; k++) part.push(i); i++; }
    const g = this.geometry = new THREE.InstancedBufferGeometry(), set = (n, v, k) => g.setAttribute(n, new THREE.Float32BufferAttribute(v, k)); set('position', pos, 3); set('normal', nor, 3); set('color', col, 3); set('color2', col2, 3); set('part', part, 1); this.look = new THREE.InstancedBufferAttribute(new Float32Array(MAX * 4), 4); this.look.setUsage(THREE.DynamicDrawUsage); g.setAttribute('look', this.look); g.instanceCount = 0;
    this.data = new Float32Array(this.parts.length * 16 * MAX); this.tex = new THREE.DataTexture(this.data, this.parts.length * 4, MAX, THREE.RGBAFormat, THREE.FloatType); this.tex.needsUpdate = true;
    const m = this.mesh = new THREE.Mesh(g, wire(new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }), this.tex, false)); m.customDepthMaterial = wire(new THREE.MeshDepthMaterial({ side: THREE.DoubleSide }), this.tex, true); m.castShadow = m.receiveShadow = true; m.frustumCulled = false;
    this.m = Object.fromEntries(this.parts.map(p => [p.name, new THREE.Matrix4()]));
  }
}

export class Legion {
  constructor(scene) { this.kinds = Object.fromEntries(Object.keys(BUILD).map(n => [n, new Kind(n)])); this.root = new THREE.Group(); for (const k of Object.values(this.kinds)) this.root.add(k.mesh); scene.add(this.root); this.state = new WeakMap(); this.time = 0; }
  update(dt, world, heightAt, hovered) {
    this.time += dt; const n = { melee: 0, caster: 0, siege: 0 };
    for (const u of world.units) { if (!u.isMinion || (u.alive && !world.visible(u, 'blue')) || n[u.kind] >= MAX) continue; this.draw(u, this.kinds[u.kind], n[u.kind]++, dt, heightAt, u === hovered); }
    for (const k of Object.values(this.kinds)) { const c = k.geometry.instanceCount = n[k.name]; k.mesh.visible = c > 0; if (c) { k.look.needsUpdate = true; k.tex.needsUpdate = true; } }
  }
  draw(u, k, row, dt, heightAt, hot) {
    let v = this.state.get(u); if (!v) this.state.set(u, v = { w: 0, spin: Math.random() * TAU, seen: 0, yaw: u.yaw }); const s = this.time, now = u.now;
    if (u.alive) {
      v.w += ((u.moving ? 1 : 0) - v.w) * Math.min(1, 10 * dt); const rise = snap((now - u.bornAt) / 0.45), lift = heightAt ? heightAt(u.pos.x, u.pos.z) : 0, reel = u.airborne ? Math.sin((now - u.knockFrom) * 9) * 0.5 : 0, dizzy = u.stunned && !u.airborne ? Math.sin(s * 9) * 0.09 : 0, flinch = Math.max(0, 1 - (now - u.lastHitAt) / 0.16) * (u.hitBy?.isChampion ? 0.24 : 0.07);
      const R = MR.compose(P2.set(u.pos.x, u.height + lift, u.pos.z), Q.setFromEuler(E.set(-flinch + reel * 0.6, u.yaw, dizzy + reel, 'YXZ')), S1.setScalar(SCALE * (0.35 + 0.65 * rise))); E.order = 'XYZ';
      POSE[u.kind](k.m, R, { w: v.w, ph: u.walked / STRIDE[u.kind] * Math.PI + v.spin, a: u.startedAt < 0 ? 99 : now - u.startedAt, s, hit: u.s.windup, spin: v.spin });
    } else this.crumble(u, v, k, now - u.diedAt);
    const w = k.parts.length * 16; k.parts.forEach((p, i) => k.m[p.name].toArray(k.data, row * w + i * 16)); if (u.alive) (v.last ??= new Float32Array(w)).set(k.data.subarray(row * w, row * w + w));   // a minion falls apart from exactly how it stood
    const flash = u.alive && now - u.lastHitAt < 0.08 ? (u.hitBy?.isChampion ? 0.5 : 0.14) : !u.alive ? Math.max(0, 0.7 - (now - u.diedAt) * 6) : 0; k.look.setXYZW(row, u.team === 'red' ? 1 : 0, flash, hot && u.alive ? 0.22 + 0.06 * Math.sin(s * 8) : 0, 0);
  }
  /** Death: the magic lets go and the stones burst apart, bounce once, lie still and sink into the path. */
  crumble(u, v, k, t) {
    if (!v.fall) { const d = u.killer ? Math.atan2(u.pos.x - u.killer.pos.x, u.pos.z - u.killer.pos.z) : Math.random() * TAU, force = u.lastHit ? 1.7 : 1; v.fall = k.parts.map((p, i) => { const m = new THREE.Matrix4(); if (v.last) m.fromArray(v.last, i * 16); else m.makeTranslation(u.pos.x, 0, u.pos.z); const c = p.centre.clone().applyMatrix4(m), a = d + (Math.random() - 0.5) * 2.2, f = (70 + Math.random() * 130) * force; return { m, c, v: V(Math.sin(a) * f, (130 + Math.random() * 190) * Math.sqrt(force), Math.cos(a) * f), axis: V(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).normalize(), w: 5 + Math.random() * 7, rest: 9 + Math.random() * 5 }; }); }
    k.parts.forEach((p, i) => { const f = v.fall[i], G = 1150, y0 = f.c.y - f.rest, land = (f.v.y + Math.sqrt(f.v.y ** 2 + 2 * G * Math.max(0, y0))) / G, b = t - land, vb = (G * land - f.v.y) * 0.24, up = 2 * vb / G; let y = f.c.y + f.v.y * t - G * t * t / 2, go = Math.min(t, land) + 0.45 * clamp(b, 0, up);
      if (b > 0) y = f.rest + (b < up ? vb * b - G * b * b / 2 : 0); y -= 42 * ease(span(t, 0.95, 1.6)); MA.makeRotationAxis(f.axis, f.w * go); const s = 1 - 0.25 * span(t, 1, 1.6); MA.scale(S1.setScalar(s)); MA.setPosition(f.c.x + f.v.x * go, y, f.c.z + f.v.z * go); k.m[p.name].multiplyMatrices(MA, MB.makeTranslation(-f.c.x, -f.c.y, -f.c.z)).multiply(f.m); });
  }
}
const MR = new THREE.Matrix4(), P2 = new THREE.Vector3();
