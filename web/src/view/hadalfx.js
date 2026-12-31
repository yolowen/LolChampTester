import * as THREE from 'three';
import * as above from './strands.js';
import { sand, rose, kinds } from './hadalw.js';
import * as b from './hadalb.js';
import * as q from './hadalq.js';
import * as e from './hadale.js';
import * as deep from './hadalr.js';
import * as last from './hadalfall.js';

/** Hadal's effects. Q, W, E and R are finished (hadalq.js, hadalw.js, hadale.js, hadalr.js); the others are still plain, one clear thing per ability, until they get the same language. No screen shake. */
const CRIMSON = 0xff2a5a, VIOLET = 0x6a35ff, TILT = -56 * Math.PI / 180, V = (x, y, z) => new THREE.Vector3(x, y, z), out = k => 1 - (1 - k) ** 3, R = (a, b) => a + Math.random() * (b - a);
/** The two halves (docs/HADAL_KIT5.md): his is ink and crimson, the jelly's is the warm light of a lamp in the deep, never water (yolowen, 2026-12-29: "The jelly's VFX should reflect its sacred duty"). DULL: its light is out. */
const LIGHT = 0xffd9a0, WHITE = 0xfff0d2, DULL = 0x8a90a0;
const chest = u => u.isMinion ? 75 : u.isChampion ? 135 : 95, head = u => u.isMinion ? 118 : u.isChampion ? 190 : 118;
const kept = {}, picture = (name, w, draw) => kept[name] ??= (() => { const e = document.createElement('canvas'); e.width = e.height = w; draw(e.getContext('2d'), w); const t = new THREE.CanvasTexture(e); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; })();
const spot = (g, x, y, r, stops) => { const e = g.createRadialGradient(x, y, 0, x, y, r); for (const [k, c] of stops) e.addColorStop(k, c); g.fillStyle = e; g.fillRect(x - r, y - r, 2 * r, 2 * r); };
const DARK = [[0, 'rgba(5,4,16,1)'], [0.66, 'rgba(6,5,20,.9)'], [0.86, 'rgba(20,10,44,.5)'], [1, 'rgba(24,12,50,0)']];
const blot = () => picture('blot', 128, (g, w) => spot(g, w / 2, w / 2, w / 2, DARK)), soft = () => picture('soft', 128, (g, w) => spot(g, w / 2, w / 2, w / 2, [[0, 'rgba(255,255,255,1)'], [0.35, 'rgba(255,255,255,.42)'], [1, 'rgba(255,255,255,0)']]));
const ground = (map, r, { color = 0xffffff, add = false, y = 9, opacity = 1 } = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map, color, transparent: true, opacity, depthWrite: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending })); m.position.y = y; return m; };
const toward = (map, r, { color = 0xffffff, add = false, opacity = 1 } = {}) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r), new THREE.MeshBasicMaterial({ map, color, transparent: true, opacity, depthWrite: false, depthTest: false, blending: add ? THREE.AdditiveBlending : THREE.NormalBlending })); m.rotation.x = TILT; return m; };

/** When he arrives: a few frames with the glow running, and one unseeable speck of every kind of effect (kept, so the graphics card does not forget them). Then the first spell does not stutter. */
let specks = null;
export function ready(fx, u) {
  if (!specks) { const all = [ground(blot(), 1), ground(soft(), 1, { add: true }), toward(blot(), 1), toward(soft(), 1, { add: true }), new THREE.Mesh(new THREE.PlaneGeometry(1, 1), fx.mat(VIOLET)), new THREE.Mesh(fx.dot, new THREE.MeshBasicMaterial({ color: 0xffb0c8 })), new THREE.Mesh(fx.dot, inky()), ...kinds(fx.glow?.px), ...q.kinds(fx.glow?.px), ...e.kinds(), ...deep.kinds(), ...b.kinds(fx.glow?.px), ...last.kinds(fx.glow?.px), new THREE.Mesh(new THREE.PlaneGeometry(1, 1), above.skin())]; specks = new THREE.Group(); for (const m of all) { m.scale.setScalar(0.01); m.frustumCulled = false; specks.add(m); } fx.add(specks, 1e9).kept = true; }
  specks.position.set(u.pos.x, 3, u.pos.z); specks.visible = true; const g = new THREE.Group(), T = 0.15, end = () => { specks.visible = false; }; if (fx.lit) fx.shine(g, T); fx.add(new THREE.Group(), 2 * T).done = end;   // first with the glow, then without it: the card learns the two separately
}
const inky = () => new THREE.MeshLambertMaterial({ color: 0x120a22, emissive: 0x0a0418 });
export function healed(fx, u, n) { fx.label(u, `+${Math.round(n)}`); const m = ground(soft(), 130, { color: LIGHT, add: true }); fx.add(m, 0.5, k => { m.position.set(u.pos.x, 10, u.pos.z); m.material.opacity = 0.7 * (1 - k); }); }

/** His defeat: hadalfall.js. */
export const fallen = (fx, u) => last.fallen(fx, u, thud);
/** W, his: black sand. */
export const ink = sand;
/** Ink clings to the feet of whoever has waded through it, for as long as they are slow. */
export function mired(fx, u) { const r = u.isMinion ? 48 : 92, m = ground(blot(), r, { y: 8 }), rim = ground(soft(), r * 0.8, { color: VIOLET, add: true, y: 8.5, opacity: 0.5 }), g = new THREE.Group(); g.add(m, rim); if (!u.isMinion) fx.label(u, 'Slowed'); let e, t = 0; e = fx.add(g, 12, k => { t = k * 12; const left = Math.min(1, (u.slowedUntil - u.now) / 0.3); g.position.set(u.pos.x, 0, u.pos.z); g.visible = u.world.visible(u, 'blue'); g.scale.setScalar(0.5 + 0.5 * out(Math.min(1, t * 5))); m.material.opacity = 0.85 * Math.max(0, left); rim.material.opacity = 0.3 * Math.max(0, left); if (e && (!u.alive || left <= 0)) e.life = 0; }); }
/** Ink over the eyes for as long as the blindness lasts; or glare, when it was the jelly. */
export function blinded(fx, u, T, glare = false) { const g = new THREE.Group(), r = u.isMinion ? 30 : 46; for (const [x, y, s] of [[0, 0, 1], [-0.55, 0.15, 0.7], [0.6, 0.05, 0.75], [0.2, -0.6, 0.5]]) { const m = glare ? toward(soft(), r * s * 1.3, { color: WHITE }) : toward(blot(), r * s); m.position.set(x * r, y * r, 0); m.renderOrder = 6; g.add(m); } if (!u.isMinion) fx.label(u, 'Blinded'); let e; e = fx.add(g, T, k => { g.position.set(u.pos.x, head(u) + u.height, u.pos.z + 8); g.visible = u.world.visible(u, 'blue'); for (const m of g.children) m.material.opacity = Math.min(1, (1 - k) * T / 0.25); if (e && (!u.alive || !u.blinded)) e.life = 0; }); }

// ---- the heart-jelly: its body (view/heartjelly.js), the thread, and what shows that it waits ----------------------------
const THREAD_V = 'attribute vec2 side; varying vec2 vS; void main() { vS = side; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const THREAD_F = `varying vec2 vS; uniform vec3 uColor; uniform float uTime, uTight, uFade, uCalm; void main() { float e = 1.0 - abs(vS.y), run = (1.0 - uCalm) * pow(0.5 + 0.5 * sin(vS.x * 26.0 - uTime * (7.0 + 9.0 * uTight)), 6.0), ends = smoothstep(0.0, 0.03 + 0.4 * uFade, vS.x) * smoothstep(1.0, 0.97 - 0.4 * uFade, vS.x), a = (smoothstep(0.0, 0.35, e) * 0.75 + smoothstep(0.35, 0.6, e) * 0.25) * ends * (1.0 - uFade * (1.0 - min(1.0, 0.35 + uTight))) * (1.0 - 0.58 * uCalm); gl_FragColor = vec4(mix(uColor * 0.22, mix(uColor, vec3(1.0), smoothstep(0.7, 1.0, e) * 0.35 + 0.35 * uTight * (1.0 - uFade)) * (1.1 + 0.7 * run + 0.7 * uTight), smoothstep(0.25, 0.55, e)), a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
/** A band of light through N + 1 points, set anew every picture. fade 1: soft ends, and as strong as `uTight` says. */
const strand = (N, color, fade) => {
  const pos = new Float32Array((N + 1) * 6), side = new Float32Array((N + 1) * 4), idx = []; for (let i = 0; i <= N; i++) { side.set([i / N, -1, i / N, 1], i * 4); if (i < N) idx.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage)); geo.setAttribute('side', new THREE.BufferAttribute(side, 2)); geo.setIndex(idx); const u = { uColor: { value: new THREE.Color(color) }, uTime: { value: 0 }, uTight: { value: 0 }, uFade: { value: fade }, uCalm: { value: 0 } };
  const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ uniforms: u, vertexShader: THREAD_V, fragmentShader: THREAD_F, transparent: true, depthWrite: false, side: THREE.DoubleSide })); m.frustumCulled = false; m.renderOrder = 3; return { m, u, N, put: at => { for (let i = 0; i <= N; i++) pos.set(at(i / N), i * 6); geo.attributes.position.needsUpdate = true; } };
};
const SHOULDER = new THREE.Vector3(), GRIP = new THREE.Vector3();   // his left hand, which takes the thread while he commands (hadalcall.js)
const PALE = 0xffe9e0;   // it swims back by itself
/** Small answers of the ground to his idle: the lance goes in, and the rings he listens to. */
const CUES = { plant: [[0.46, 'thud']], listen: [[2.0, 'hush'], [2.95, 'hush'], [6.72, 'thud']] };
function cues(fx, me, body, mark) {
  const a = body?.anim?.current, n = a?.name, t = a?.action.time ?? 0, was = mark.n === n && t >= mark.t ? mark.t : -1; mark.n = n; mark.t = t; if (!CUES[n] || !body.base || !me.alive) return;
  for (const [at, what] of CUES[n]) if (was >= 0 && was < at && t >= at) {
    const c = Math.cos(me.yaw), s = Math.sin(me.yaw), lx = what === 'thud' ? -48 : 29, lz = what === 'thud' ? 35 : 51, p = { x: me.pos.x + lx * c + lz * s, z: me.pos.z - lx * s + lz * c }; if (stageHides(fx, me)) return;
    if (what === 'hush') { fx.ring(p, 20, 250, 0xffb4c0, 1.3); continue; }
    thud(fx, p);
  }
}
/** Something goes into the sand, or out of it. */
function thud(fx, p, n = 6, big = 1) {
    fx.ring(p, 14 * big, 95 * big, 0xffe6c0, 0.45); for (let i = 0; i < n; i++) { const q = i / n * 6.283 + 0.3, m = toward(soft(), 26 * big, { color: 0xe6cc9c, opacity: 0 }); fx.add(m, 0.7, k => { const r = (12 + 58 * out(k)) * big; m.position.set(p.x + Math.sin(q) * r, 12 + 34 * Math.sin(Math.PI * k ** 0.7), p.z + Math.cos(q) * r); m.scale.setScalar(0.6 + 0.9 * k); m.material.opacity = 0.55 * (1 - k) ** 1.5; }); }
}
const stageHides = (fx, u) => fx.glow?.stage.views.get(u)?.root.visible === false;
/** The recall: ghostly tentacles come down and bring him home (strands.js). Here: what the ground does. The lance goes in and the call runs out over the ground in one wide ring, he is torn up and sand leaps after him, a ring stays behind; and a soft light on the ground under them, never darkness. */
export function strands(fx, u, T) {
  const pool = ground(soft(), 235, { color: 0xff5a7c, add: true, opacity: 0, y: 6 }), under = new THREE.Group(), hue = pool.material.color, pale = new THREE.Color(0xff5a7c), all = new THREE.Group(); under.renderOrder = -1; under.add(pool); all.add(under); fx.add(all, T + 0.7);
  const tell = (what, at) => { const f = u.viewYaw ?? u.yaw, tip = { x: at.x + Math.sin(f) * 48, z: at.z + Math.cos(f) * 48 }; if (what === 'plant') { thud(fx, tip, 11, 1.6); fx.ring(tip, 30, 320, 0xff6a88, 0.8); } else if (what === 'snap') { fx.ring(at, 40, 230, 0xff9ab0, 0.55); thud(fx, at, 13, 1.7); } else fx.ring(at, 120, 150, 0xffb4c0, 0.9); };
  above.strands(fx, u, T, { body: () => fx.glow?.stage.views.get(u)?.puppet, hidden: () => stageHides(fx, u), tell, lamp: (at, k, on, seen, dull) => { pool.position.x = at.x; pool.position.z = at.z; pool.material.opacity = k * on; pool.visible = seen; hue.copy(pale).lerp(GREY, 0.7 * dull); } });
}
export function home(fx, u) { above.letDown(fx, u, { body: () => fx.glow?.stage.views.get(u)?.puppet, hidden: () => stageHides(fx, u) }); let done = false; const at = { ...u.pos }; fx.add(new THREE.Group(), 0.6, k => { if (k * 0.6 >= 0.44 && !done) { done = true; if (!stageHides(fx, u)) fx.ring(at, 50, 210, 0xffb4c0, 0.6); } }); }
const GREY = new THREE.Color(0x6a6a80);
/** Which keys wait for their second press, as letters over the jelly: only his own player sees them. */
const letter = k => picture(`key${k}`, 96, (g, w) => { g.beginPath(); g.arc(w / 2, w / 2, w * 0.42, 0, 7); g.fillStyle = 'rgba(30,10,16,.84)'; g.fill(); g.lineWidth = 6; g.strokeStyle = '#ffdca4'; g.stroke(); g.fillStyle = '#fff'; g.font = `700 ${w * 0.52}px sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(k, w / 2, w * 0.53); });
export function companion(fx, j) {
  const stage = fx.glow?.stage; if (!stage) return; stage.addUnit(j); const me = j.owner, mine = me.team === 'blue', D = me.def.jelly, thread = strand(90, LIGHT, 0), base = new THREE.Color(LIGHT), pale = new THREE.Color(PALE);
  const pool = ground(soft(), 300, { color: 0xffbf80, add: true, opacity: 0, y: 5 }), g = new THREE.Group(), under = new THREE.Group(); under.renderOrder = -1; under.add(pool); g.add(thread.m, under); let last = 0, wake = 0, first = true, lit = 0, calls = 0, calm = 1, e; const mark = {};
  const reach = fx.flat(new THREE.RingGeometry(D.radius - 4, D.radius, 96), LIGHT, 0), hem = fx.flat(new THREE.RingGeometry(D.radius, D.radius + 5, 96), 0x6a1028, 0), keys = mine ? Object.fromEntries(['Q', 'W', 'E', 'R'].map(k => [k, toward(letter(k), 40)])) : {}; reach.position.y = 7; reach.add(hem); g.add(reach); for (const m of Object.values(keys)) { m.visible = false; m.renderOrder = 7; g.add(m); }   // reach: how far Bright Sand and Undertow reach from it, shown only while one of them waits; its crimson hem keeps warm light readable on the sunlit lane
  e = fx.add(g, 1e9, () => {
    if (!first && !stage.views.has(j)) { e.life = 0; return; } first = false; if (!me.world) return;
    const now = me.now, dt = Math.min(0.1, Math.max(0, now - last)), f = j.figure(), { tight } = f, waits = f.lit && me.alive ? me.waiting : []; last = now; lit += ((f.lit && !f.dim ? 1 : 0) - lit) * (1 - Math.exp(-(f.dim ? 40 : 6) * dt)); calls += ((waits.length ? 1 : 0) - calls) * (1 - Math.exp(-14 * dt));
    const own = stage.views.get(j); if (f.lit && me.alive && own?.root.visible && own.puppet?.fill) fx.glow.keep(own.puppet.fill);   // yolowen, 2026-12-30: "extend the light up effect to the full duration of when Hadal has a recast"; the glow would else end with the effect of the first press
    pool.position.set(j.pos.x, 5, j.pos.z); pool.material.opacity = (0.2 + 0.16 * calls) * lit; pool.visible = f.lit && own?.root.visible !== false; const seen = f.lit && me.alive && stage.views.get(me)?.root.visible !== false; thread.m.visible = seen && !(me.recallEnds && me.recallFor > 7.08); cues(fx, me, stage.views.get(me)?.puppet, mark);
    const near = mine && seen && (waits.includes('W') || waits.includes('E')); reach.material.opacity += ((near ? 0.5 : 0) - reach.material.opacity) * (1 - Math.exp(-14 * dt)); hem.material.opacity = 0.8 * reach.material.opacity; reach.visible = reach.material.opacity > 0.01; reach.position.set(j.pos.x, 7, j.pos.z);
    waits.forEach((k, i) => { const m = keys[k]; if (!m) return; const left = me.waits(k), pop = Math.max(0, 1 - ((k === 'R' ? 2 : 4) - left) / 0.18); m.position.set(j.pos.x + (i - (waits.length - 1) / 2) * 86, 375, j.pos.z); m.scale.setScalar(1 + 0.5 * Math.min(1, pop)); m.material.opacity = Math.min(1, left / 0.5); }); for (const k in keys) keys[k].visible = waits.includes(k);
    if (f.swims && !f.sent && now >= wake) { wake = now + 0.03; const m = toward(soft(), 50, { color: CRIMSON, add: true }); m.position.set(j.pos.x, 140, j.pos.z); fx.add(m, 0.4, q => { m.material.opacity = 0.42 * (1 - q); m.scale.setScalar(1 - 0.6 * q); }); }
    if (!seen) return; const body = stage.views.get(me)?.puppet; thread.u.uColor.value.copy(base).lerp(pale, tight); thread.u.uTime.value = now; thread.u.uTight.value = Math.max(tight, 0.35 * calls, body?.grip ?? 0); const rest = 1 - Math.min(1, Math.max(2 * tight, 0.6 * calls, body?.grip ?? 0)); calm += (rest - calm) * (1 - Math.exp(-(rest < calm ? 30 : 5) * dt)); thread.u.uCalm.value = calm;   // yolowen, 2026-12-29: "a little bit busy". While nothing happens the thread is thin and faint; it lights up only when he pulls, when it runs out, or when a second press waits
    const draw = () => { const held = body?.grip ?? 0, from = body?.leads ?? held, pull = body?.pull, pt = pull?.t ?? 9, fetch = pull?.does === 'fetch', whip = pull?.does === 'burst', coil = pull?.does === 'spin', taut = held * (whip ? 1 - soft01(WHIP[0], WHIP[1], pt) : coil ? 1 - 0.8 * soft01(COIL[2], COIL[2] + 0.12, pt) : fetch || pull?.does === 'swing' ? 1 : pull ? 0 : 0.9); if (from) body.hand(GRIP); if (pull && pull !== mark.pull && pull.does !== 'swing') hauled(fx, me, j, pull, body); mark.pull = pull; const ax = me.pos.x + (GRIP.x - me.pos.x) * from, az = me.pos.z + (GRIP.z - me.pos.z) * from, low = 112 + (GRIP.y - 112) * from, dx = j.pos.x - ax, dz = j.pos.z - az, l = Math.hypot(dx, dz) || 1, nx = -dz / l, nz = dx / l, slack = Math.max(0, 1 - f.stretch) * (1 - tight) * (1 - taut), wide = (11 - 4.5 * calm + 5 * tight + 7 * (pull ? held * (pull.does === 'swing' ? 0.6 : fetch ? 0.4 : 1) : 0)), crest = whip ? (pt - WHIP[0]) / (WHIP[1] - WHIP[0]) : coil ? (pt - COIL[2]) / 0.16 : fetch ? (pt - 0.24) / 0.2 : 9, high = fetch && crest > 0 && crest < 1 ? 60 * Math.sin(Math.PI * crest) ** 0.5 : whip && crest > 0 ? 190 * Math.exp(-Math.max(0, crest - 1) * 1.6) : coil && crest > 0 ? 34 * Math.exp(-crest * 1.1) : 0, wind = whip ? held * soft01(0.09, 0.20, pt) * (1 - soft01(WHIP[0], WHIP[0] + 0.05, pt)) : 0, turns = coil ? 2.4 * held * soft01(COIL[0], COIL[1], pt) * (1 - soft01(COIL[1], COIL[2], pt)) : 0, bit = turns / 2.4 * 0.62, big = 92, tx = -(az - j.pos.z) / l, tz = (ax - j.pos.x) / l;   // tx, tz: where the thread leaves the jelly while it is wound round it, seen from its middle; from there it runs on round it against the way it will turn
    const over = body?.over ?? 0, K = 0.09; if (over) body.shoulder(SHOULDER);   // over: from his hand up over the shoulder first, then back to the jelly
    const side = pull ? pull.lay ??= nz > 0 ? -1 : 1 : 1, broad = Math.min(0.2, Math.max(0.13, 62 / l)), room = whip ? soft01(70, 280, l) : 1; const path = q => {
      if (q > 1 - bit) { const u = (q - 1 + bit) / bit, a = Math.atan2(tx, tz) - u * turns * 2 * Math.PI, r = big * (1 - 0.16 * u); return [j.pos.x + Math.sin(a) * r, 108 + 74 * u, j.pos.z + Math.cos(a) * r]; }   // the part that is wound round the jelly
      const t = bit ? q / (1 - bit) : q, wrap = Math.min(1, turns / 0.5), arc = Math.sin(Math.PI * t), bend = Math.exp(-(((t - crest) / (whip ? broad : 0.13)) ** 2)) * Math.min(1, crest * 4) * Math.min(1, t * 8) * (whip ? Math.min(1, (1 - t) * 9) * room : 1), hump = high * (crest <= 1 ? bend : 0.5 * arc * Math.sin(9 * t + 20 * (crest - 1) * 0.13)), roll = whip && crest > 0 && crest <= 1 ? bend : 0;
      const off = side * 115 * roll + side * wind * 120 * Math.sin(Math.PI * Math.min(1, t * 1.6)) * (1 - t) + arc * slack * Math.min(46, l * 0.12) * Math.sin(t * 7 - now * 1.6), bow = over * (t < K ? t / K : (1 - t) / (1 - K)), throwBack = wind * 170 * t / 0.16 * Math.exp(1 - t / 0.16), on = t + Math.min(0.3, 62 / l) * roll;   // room: no loop where the jelly is right beside him, it would pile up on his body. roll: the loop leans forward and to one side, so that it is open from wherever the camera sees it
      return [ax + dx * on + tx * big * t * wrap + nx * off + bow * (SHOULDER.x - ax - dx * K), low + (150 - 42 * wrap - low) * t + throwBack + bow * (SHOULDER.y - low - (150 - low) * K) - arc * slack * Math.min(55, l * 0.15) + hump, az + dz * on + tz * big * t * wrap + nz * off + bow * (SHOULDER.z - az - dz * K)];
    };
    if (pull?.knot && whip && crest > 0 && crest < 1) pull.knot.position.fromArray(path(Math.min(0.9, crest))); const slim = coil ? 0.62 * held : pull ? 0.42 * held : 0; thread.put(q => { const e = 0.004, a = path(Math.max(0, q - e)), b = path(Math.min(1, q + e)), [x, y, z] = path(q), X = b[0] - a[0], Y = b[1] - a[1], Z = b[2] - a[2], sx = 0.559 * Y - 0.829 * Z, sy = -0.559 * X, sz = 0.829 * X, k = wide * (0.4 + 0.6 * room) * (1 - slim * Math.max(0, 1 - q / 0.35)) * (q > 1 - bit ? 0.5 : bit && q > 0.9 - bit ? 0.5 + 5 * (1 - bit - q) : 1) / (Math.hypot(sx, sy, sz) || 1); return [x - sx * k, y - sy * k, z - sz * k, x + sx * k, y + sy * k, z + sz * k]; }); };   // always as wide toward the camera, whichever way it runs; thinner at his hand, so that it does not hide him
    if (body) body.tether = draw; else draw();   // after he has moved, or the thread trails one picture behind his hand
  });
}
const COIL = [0.02, 0.145, 0.25];   // E, the ripcord: the thread winds itself round the jelly between the first two, he tears it off between the last two (`reel` in scripts/hadal_jelly.py), and the jelly spins
const WHIP = [0.27, 0.40], soft01 = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };   // from his hand to the jelly: it bursts when the whip arrives
/** He pulls on the thread with his whole body (hadalmodel.js, `PULLS`). W: a knot of light rides on the loop that runs down the whip to the jelly. E: nothing but the thread itself, wound round the jelly and torn off it: one thing to look at. */
function hauled(fx, me, j, pull, body) {
  const live = () => body.pull === pull; if (pull.does === 'fetch') return;   // no knot of light: it must not read as Bright Sand
  if (pull.does === 'burst') {
    const m = toward(soft(), 74, { color: WHITE, add: true, opacity: 0 }); pull.knot = m; fx.add(m, 0.42, () => { const q = (pull.t - WHIP[0]) / (WHIP[1] - WHIP[0]); m.visible = live() && q > 0 && q < 1; if (!m.visible) return; m.material.opacity = 0.95; m.scale.setScalar(0.8 + 0.6 * q); }); return;
  }
}
/** The thread pulls it along. */
export function snap(fx, j) { fx.ring(j.pos, 220, 70, PALE, 0.35); }
/** The dark breaks out of it, and what is left of its light runs home. */
export function putOut(fx, j) {
  const { x, z } = j.pos, me = j.owner; if (!me.alive) return; const b = toward(blot(), 150); b.position.set(x, 150, z); fx.add(b, 0.7, k => { b.scale.setScalar(0.4 + 0.8 * out(Math.min(1, k * 2))); b.material.opacity = 1 - k * k; }); fx.label(j, 'Light out');
  const m = toward(soft(), 40, { color: CRIMSON, add: true }); fx.add(m, 0.8, k => { const t = k * k * (3 - 2 * k); m.position.set(x + (me.pos.x - x) * t, 140, z + (me.pos.z - z) * t); m.material.opacity = 0.9 * (1 - k ** 4); });
}
// ---- the two halves ---------------------------------------------------------------------------------------------------
export const charge = q.charge, thrust = q.thrust, sent = q.sent;
export const swing = b.swing, struck = b.struck, half = b.half, both = b.both;
/** W, the jelly's: the light draws in from the rim of the circle into its heart (the ring goes with it if it swims), then the heart shines through its body. */
export function swell(fx, j, r, T) {
  const ring = fx.flat(new THREE.RingGeometry(0.94, 1, 96), LIGHT, 0), m = toward(soft(), 190, { color: 0xffc890, add: true, opacity: 0 }), g = new THREE.Group(); g.add(ring, m);
  fx.add(g, T, k => { const s = r - (r - 50) * k * k; ring.position.set(j.pos.x, 7, j.pos.z); ring.scale.set(s, 1, s); ring.material.opacity = 0.9 * Math.min(1, k * 8) * (1 - 0.5 * k); m.position.set(j.pos.x, 160, j.pos.z); m.scale.setScalar(1.1 - 0.75 * k * k); m.material.opacity = 0.9 * k * k; });
}
export const bright = rose;
export const riptide = e.riptide, undertow = e.undertow;
export const gather = deep.gather, blink = deep.blink, zone = deep.zone, implode = deep.implode, shield = deep.shield, relit = deep.relit;
