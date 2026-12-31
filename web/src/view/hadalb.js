import * as THREE from 'three';
import { NOISE, END, PRE, clamp, soft, out, U, V, run, specks, chance } from './hadalw.js';

/** Hadal's basic attacks and his passive, Both Halves.
 *  Attacks: the lance throws a sheet of black sand along its own way, after Borea's claw trails (claws.js). yolowen, 2026-12-29: "do we have followthrow effects during the auto attack animation? We included some for Boreal".
 *  Passive: a little jelly waits above the enemy, of black sand after his half, of dim lamp light after the jelly's. The other half wakes it and it swims home to him; that is the healing. yolowen, 2026-12-30, of three: "3, the little jelly".
 *  Cosmetic only: damage and healing happen at the hit, not when it arrives. */
const TILT = -56 * Math.PI / 180, IV = 'vec3(1.0, 0.80, 0.50)', SIZE = 74, chest = t => (t.isMinion ? 55 : t.isStructure ? 120 : t.def?.id === 'guardian' ? 130 : 105) + (t.height ?? 0), seen = t => t.world.visible(t, 'blue');
const mat = (v, f, u, more = {}) => new THREE.ShaderMaterial({ ...PRE, vertexShader: v, fragmentShader: f, uniforms: U(u), depthTest: false, ...more });

// ---- the attacks ----------------------------------------------------------------------------------------------------------
/** A sheet of black sand along the way of the lance. uBend 1: round him, from his left past the enemy to his right; 0: ahead, from his right hand into the line. It is pointed at both ends, wherever they are just then. */
const SHEET_V = `uniform float uBend, uHead, uTail; varying vec2 vQ; varying float vS; const float PI = 3.14159265;
void main() { float s = mix(uTail, uHead, position.y), x = position.x, body = pow(max(0.0, sin(PI * pow(position.y, 1.5))), 0.75); vQ = vec2(x, position.y); vS = s;
  float a = mix(1.95, -1.75, s), R = mix(206.0, 262.0, smoothstep(0.0, 0.9, s)), bow = (s - 0.55) / 0.5, w = 78.0 * body, r = R - w * (0.5 - 0.5 * x) + 6.0; vec3 round_ = vec3(sin(a) * r, 146.0 + 34.0 * min(1.0, bow * bow) + 6.0 * x, cos(a) * r);
  float bl = pow(max(0.0, sin(PI * pow(position.y, 1.9))), 0.8); vec3 ahead = vec3(mix(-24.0, 16.0, smoothstep(0.05, 0.45, s)) + x * 27.0 * bl, 112.0 + 12.0 * (1.0 - abs(x)), mix(30.0, 450.0, s)); gl_Position = projectionMatrix * modelViewMatrix * vec4(mix(ahead, round_, uBend), 1.0); }`;
const SHEET_F = `uniform float uTorn, uBend, uHot; varying vec2 vQ; varying float vS; ${NOISE}
void main() { float x = vQ.x, p = vQ.y, across = mix(abs(x), 0.5 - 0.5 * x, uBend), streak = n2(vec2(across * 8.0, vS * 7.0)) * 0.6 + n2(vec2(across * 21.0, vS * 16.0)) * 0.4, dust = h1(floor(vec2(x * 30.0, vS * 210.0))), d = 0.62 * streak + 0.38 * dust + 0.34 - uTorn * 1.25 - 0.62 * pow(1.0 - p, 1.6) - mix(0.55 * pow(across, 3.0), 0.75 * pow(across, 1.6), uBend); if (d < 0.0) discard;
  vec3 c = mix(vec3(0.010, 0.006, 0.022), vec3(0.075, 0.040, 0.24), smoothstep(0.35, 0.8, streak)); c = mix(c, vec3(0.20, 0.10, 0.58), smoothstep(0.14, 0.0, d) * 0.7);
  float e1 = across - 0.07, e2 = across - 0.36, hot = exp(-e1 * e1 * mix(420.0, 800.0, uBend)) + uBend * 0.16 * exp(-e2 * e2 * 1600.0); c += vec3(2.1, 0.10, 0.36) * hot * uHot * smoothstep(0.0, 0.55, p); gl_FragColor = vec4(c, 1.0);${END}`;
const sheet = bend => { const g = new THREE.PlaneGeometry(2, 1, 10, 64); g.translate(0, 0.5, 0); const m = new THREE.Mesh(g, mat(SHEET_V, SHEET_F, { uBend: bend, uHead: 0.001, uTail: 0, uTorn: 0, uHot: 1 }, { side: THREE.DoubleSide })); m.frustumCulled = false; m.renderOrder = 5; return m; };
/** Which clip the model really plays: it alternates by itself, so the rules' own name for the attack does not tell. */
const sweeps = (fx, u) => fx.glow?.stage.views.get(u)?.puppet?.sweeps ?? false;
/** Seconds from the hit, measured in the game (scripts/hadal_chain_scene.js, TIPS): where the point of the lance is. The strike plays at the same speed at every attack speed (`PACED` in hadalmodel.js). The sweep comes from his left, passes the enemy at the hit and is on his right 0.055 s later; the thrust is at its full length at the hit, and the sand runs on. */
const SWEEP = [[-0.054, 0], [-0.045, 0.09], [-0.037, 0.19], [-0.028, 0.29], [-0.020, 0.39], [-0.012, 0.475], [-0.003, 0.55], [0.013, 0.69], [0.030, 0.83], [0.047, 0.95], [0.10, 1], [0.40, 1]], THRUST = [[-0.052, 0.02], [-0.037, 0.18], [-0.028, 0.26], [-0.020, 0.35], [-0.012, 0.46], [-0.003, 0.56], [0.010, 0.65], [0.05, 0.86], [0.12, 0.97], [0.40, 1]];
const along = (T, t) => { let i = 1; while (i < T.length - 1 && T[i][0] < t) i++; const [a, x] = T[i - 1], [b, y] = T[i]; return x + (y - x) * clamp((t - a) / (b - a)); };
/** Starts when the lance leaves its wind-up, `lead` seconds before the hit. Gone at once if the attack is cancelled before that; after it the sand hangs where it was thrown, wherever he goes. Says whether it is the sweep. */
export function swing(fx, u, lead) {
  const start = u.atk.start, g = new THREE.Group(); let m = null, e;
  e = run(fx, g, lead + 0.36, t => {
    const s = t - lead; if (u.broken === start || (!u.alive && s < 0)) { g.visible = false; if (e) e.life = 0; return; } if (s < -0.06) return;
    if (!m) { m = sheet(sweeps(fx, u) ? 1 : 0); g.add(m); g.visible = seen(u); }
    if (s < 0.05) { g.position.set(u.pos.x, (u.hover ?? 0) + (u.height ?? 0), u.pos.z); if (s < 0.01) g.rotation.y = u.yaw; }
    const q = m.material.uniforms, bend = q.uBend.value; q.uHead.value = Math.max(bend ? 0.205 : 0.002, along(bend ? SWEEP : THRUST, s)); q.uTail.value = bend ? 0.20 + 0.50 * soft(-0.01, 0.26, s) : 0.72 * soft(0, 0.24, s); q.uTorn.value = 0.75 * soft(0.05, bend ? 0.34 : 0.28, s); q.uHot.value = 1 - soft(0.06, 0.22, s);
  }, 5); return sweeps(fx, u);
}
/** The hit: sand thrown on in the way of the blow, out of the enemy's far side; off a wall it flies back. */
export function struck(fx, u, t) {
  if (!seen(t)) return; const dx = t.pos.x - u.pos.x, dz = t.pos.z - u.pos.z, l = Math.hypot(dx, dz) || 1, ax = dx / l, az = dz / l, wall = !!t.isStructure, sweep = sweeps(fx, u), sx = wall ? -ax : sweep ? -az * 0.92 + ax * 0.38 : ax, sz = wall ? -az : sweep ? ax * 0.92 + az * 0.38 : az, near = wall ? (t.radius ?? 0) * 0.9 : 0;
  const p = specks(fx.glow?.px, t.isMinion ? 26 : 44, i => { const a = (chance(i + 11) - 0.5) * (wall ? 1.7 : sweep ? 1.0 : 0.75), c = Math.cos(a), s = Math.sin(a), f = (70 + 190 * chance(i + 77) ** 1.4) * (wall ? 0.6 : 1); return [(chance(i + 5) - 0.5) * 50, (chance(i + 6) - 0.5) * 60, (chance(i + 7) - 0.5) * 50, (sx * c - sz * s) * f, 50 * chance(i + 140) - 10, (sz * c + sx * s) * f, 0.20 + 0.24 * chance(i + 200), 0.02 * chance(i + 260), 3 + 6 * chance(i + 330) ** 2]; });
  p.frustumCulled = false; p.position.set(t.pos.x - ax * near, chest(t), t.pos.z - az * near); p.material.depthTest = false; run(fx, p, 0.5, k => { p.material.uniforms.uT.value = k; }, 6);
}

// ---- Both Halves -----------------------------------------------------------------------------------------------------------
const QV = 'varying vec2 vQ; void main() { vQ = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const TINY_F = `uniform float uLit, uA, uBeat, uTime, uGlow; varying vec2 vQ; ${NOISE} float fill(float d, float w) { return 1.0 - smoothstep(-w, w, d); }
void main() { vec2 p = vQ; float sq = 1.0 + 0.30 * uBeat; vec2 b = vec2(p.x * sq, (p.y - 0.22) / (1.0 + 0.25 * uBeat)); float hem = -0.07 + 0.045 * abs(sin(b.x * 15.0)), r = length(b * vec2(1.0, 0.92)), dome = max(r - 0.50, hem - b.y), bell = fill(dome, 0.012), rim = fill(abs(dome + 0.035) - 0.024, 0.010), ribs = pow(abs(cos(atan(b.x, b.y + 0.35) * 9.0)), 10.0) * smoothstep(0.50, 0.15, abs(r - 0.33) + 0.15);
  float arms = 0.0; for (int i = 0; i < 5; i++) { float k = float(i) - 2.0, y = 0.16 - p.y, sway = sin(y * 7.0 - uTime * 6.0 + k * 1.7) * 0.05 * y * 2.0; arms = max(arms, fill(abs(p.x * sq - k * 0.15 * (1.0 - 0.35 * uBeat * y) - sway) - 0.030 * (1.0 - y * 0.85), 0.012) * step(0.0, y) * step(y, 1.05 - 0.12 * abs(k))); }
  vec2 e = vec2(abs(abs(b.x) - 0.0) - 0.12, abs(b.y - 0.25) - 0.085); float eyes = fill(abs(length(e * vec2(1.0, 1.25)) - 0.052) - 0.018, 0.010) * bell, g = h1(floor(p * 34.0)), body = max(bell, arms), halo = pow(max(0.0, 1.0 - length(p - vec2(0.0, 0.2)) * 1.02), 2.0) * uGlow, wake = uLit * 2.6 - 1.1 + p.y - 0.35 * (n2(p * 9.0) - 0.5), lit = smoothstep(0.0, 0.10, wake), edge = exp(-wake * wake * 90.0) * step(0.001, uLit) * step(uLit, 0.999);
  vec3 sand = mix(vec3(0.010, 0.006, 0.022), vec3(0.10, 0.052, 0.30), g * 0.6 + 0.4 * smoothstep(0.0, 0.5, b.y)) + vec3(2.3, 0.10, 0.38) * max(rim, max(eyes, ribs * 0.25 * bell)) + vec3(0.9, 0.04, 0.16) * arms * (1.0 - bell), lamp = mix(vec3(0.74, 0.12, 0.07), ${IV} * 2.1, clamp(ribs * 0.7 + eyes + rim + arms * 0.9 + 0.10 + 0.5 * smoothstep(0.05, 0.5, b.y), 0.0, 1.0)) * mix(vec3(0.46, 0.34, 0.30), vec3(1.0), uGlow);
  vec3 c = (mix(sand, lamp, lit) + ${IV} * edge) * body + (${IV} * halo * 0.5 + vec3(0.35, 0.01, 0.03) * halo) * (1.0 - body); float a = max(body, min(0.85, halo * 1.2)); gl_FragColor = vec4(c * uA, a * uA);${END}`;
const tiny = r => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat(QV, TINY_F, { uLit: 0, uGlow: 0, uA: 0, uBeat: 0, uTime: 0 })); m.rotation.x = TILT; m.scale.setScalar(r); m.frustumCulled = false; return m; };
/** Above the health bar, which is drawn over everything. */
const perch = (t, s) => V(t.pos.x, (t.barY ?? 285) + (t.hover ?? 0) + (t.height ?? 0) + 116 + 5 * Math.sin(s * 3.4), t.pos.z), heart = u => V(u.pos.x, 120 + (u.hover ?? 0) + (u.height ?? 0), u.pos.z);
const waiting = new WeakMap();   // who has one above them: struck again by the same half, it only gives a beat

/** One half has struck: the little jelly waits. `still()` says whether it is still this one. */
export function half(fx, me, t, side, T, still) {
  const old = waiting.get(t), again = old?.side === side && me.now < old.until, m = tiny(SIZE), u = m.material.uniforms; let e; waiting.set(t, { side, until: me.now + T }); u.uLit.value = side === 'dark' ? 0 : 1;
  e = run(fx, m, T, s => {
    if (e && (!t.alive || !still())) { m.visible = false; e.life = 0; return; }
    m.visible = seen(t); m.position.copy(perch(t, me.now)); u.uTime.value = me.now; u.uBeat.value = Math.max(0.35 * Math.max(0, Math.sin(me.now * 3.4)) ** 3, again ? 0.9 * Math.sin(Math.PI * clamp(s / 0.3)) : 0);
    const go = soft(T - 0.6, T, s); u.uA.value = (again ? 1 : soft(0, 0.08, s)) * (1 - go); m.scale.setScalar(SIZE * (again ? 1 : 1 + 0.4 * (1 - out(s / 0.16))) * (1 - 0.35 * go));
  }, 7);
}
/** The other half strikes: the light goes through it, the sand falls off, and with two strokes it swims to him. */
const WAKE = 0.15, SWIM = 0.68;
export function both(fx, t, me) {
  const dark = waiting.get(t)?.side !== 'light', show = seen(t), light = fx.lit ? fx.glow.light(0xffd2a0) : null, m = tiny(SIZE), u = m.material.uniforms, a = perch(t, me.now); let gone = 0; waiting.delete(t);
  if (show) { const p = specks(fx.glow?.px, 30, i => { const w = chance(i + 3) * 6.283, f = 30 + 75 * chance(i + 50); return [Math.cos(w) * 30 * chance(i + 9), 24 + 26 * (chance(i + 21) - 0.5), 0, Math.cos(w) * f, -30 - 60 * chance(i + 90), Math.sin(w) * f * 0.6, 0.28 + 0.26 * chance(i + 130), 0.05 * chance(i + 170), 3 + 5 * chance(i + 210) ** 2]; }); p.position.copy(a); p.frustumCulled = false; p.material.depthTest = false; run(fx, p, 0.6, s => { p.material.uniforms.uT.value = s; }, 6); }
  const way = (b, i) => { const p = V(0, 0, 0).lerpVectors(a, b, i); p.y += 70 * Math.sin(Math.PI * i); return p; };
  run(fx, m, WAKE + SWIM + 0.22, s => {
    if (s < WAKE && t.alive) a.copy(perch(t, me.now)); if (!me.alive && !gone) gone = s || 1e-3; const k = clamp((s - WAKE) / SWIM), b = heart(me), q = clamp(k + 0.05 * Math.sin(k * 4 * Math.PI)), p = way(b, q), n = way(b, Math.min(1, q + 0.05)).sub(way(b, Math.max(0, q - 0.05))), left = gone ? 1 - soft(gone, gone + 0.15, s) : 1;
    u.uLit.value = dark ? soft(0, 0.13, s) : 1; u.uGlow.value = soft(0, 0.12, s); u.uTime.value = me.now + s; u.uBeat.value = Math.max(0, Math.sin((s - 0.04) * 2 * Math.PI / 0.36)); m.position.copy(p); m.rotation.set(TILT, 0, 0); if (k > 0) m.rotateZ(Math.atan2(-n.x, n.y * 0.559 - n.z * 0.829) * soft(0, 0.14, k));
    m.scale.setScalar(SIZE * (1 + 0.35 * soft(0, 0.07, s) * (1 - soft(0.07, 0.2, s))) * (1 - 0.55 * soft(0.75, 1, k))); u.uA.value = (1 - soft(0.92, 1, k)) * left; m.visible = show && k < 1 && left > 0;
    const home = soft(WAKE + SWIM - 0.05, WAKE + SWIM, s) * (1 - soft(WAKE + SWIM, WAKE + SWIM + 0.2, s)); if (k < 0.9) light?.(p.x, p.y, p.z + 40, show ? 3.2 * u.uGlow.value * left * (1 - 0.5 * k) : 0); else light?.(me.pos.x, 150, me.pos.z, 4 * home * left);
  }, 7);
}
export const kinds = px => [sheet(0), tiny(1), specks(px, 1, () => [0, 0, 0, 0, 0, 0, 1, 0, 1])];
