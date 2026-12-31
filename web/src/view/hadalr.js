import * as THREE from 'three';
import { NOISE, END, PRE, clamp, soft, out, U, run, place, net, specks, chance } from './hadalw.js';
import { PV } from './hadalq.js';
import { line } from './hadale.js';
/** Hadal's R, both presses: the storm (yolowen, 2026-12-29: "I like 2 as well"). His: black sand stands up on the rim of the circle and turns round everyone inside; the middle stays clear, so the fight can be read and the map is not darkened, and the wall says by itself that nobody outside sees in. Every beat is one crimson line that runs to the middle, stronger each time. The jelly's: the wall burns to shafts of lamp light and slams together, and what is left of it goes up from the jelly as one pillar. */
const IV = 'vec3(1.0, 0.80, 0.50)', GLOW = 'vec3(0.74, 0.035, 0.055)';
/** The ground inside: sand near the rim, bare in the middle. uBeat: seconds since the last beat (0 to 1 of the time between two), uN: how strong. uShut: where the closing light is (1 the rim, 0 the middle). The rim itself is a line from the first moment until it strikes: the rule's circle. uGone: it blows away. */
const FLOOR_F = `uniform float uR, uIn, uBeat, uN, uShut, uGone, uT; varying vec2 vP; ${NOISE}
float fill(float d, float w) { return 1.0 - smoothstep(-w, w, d); }
void main() { vec2 p = vP / uR; float r = length(p); if (r > 1.0) discard; float g = h1(floor(vP * 0.30)), shut = step(uShut, 0.999), an = atan(p.x, p.y) + r * 1.6 - uT * 0.5, n = n2(vec2(r * 9.0, 4.0 + 3.0 * sin(an))) * 0.6 + n2(vP * 0.03) * 0.4, arms = 0.5 + 0.5 * sin(an * 3.0 + n * 3.0), d = smoothstep(0.30, 1.0, r + 0.16 * arms * r);
  float run_ = 1.0 - 0.92 * pow(uBeat, 1.4), beat = exp(-pow((r - run_) * uR / (4.0 + 5.0 * uN), 2.0)) * smoothstep(1.0, 0.7, uBeat) * (0.35 + 0.65 * uN) * step(0.01, uN) * (1.0 - shut), px = 1.0 / uR, rim = fill(abs(r - 1.0 + 4.0 * px) - 2.6 * px, 1.3 * px);
  float in_ = 1.0 - shut * smoothstep(uShut - 0.01, uShut, r), ring = shut * fill(abs(r - uShut) - 4.0 * px, 2.4 * px), band = shut * smoothstep(uShut - 0.02, uShut, r) * (1.0 - smoothstep(uShut, uShut + 0.22, r));
  vec3 c = mix(vec3(0.012, 0.007, 0.026), vec3(0.060, 0.030, 0.17), arms * 0.6 * g); float a = clamp(d * 1.25 - 0.55 * g * (1.0 - d), 0.0, 0.94) * in_ * smoothstep(0.0, 0.25, uIn * 1.25 - (1.0 - r)); a = max(a, beat * 0.8) * step(uGone * 1.02, g + 0.01);
  float edge = rim * (1.0 - uGone) * min(1.0, uIn * 6.0), li = band * band * 0.6 + ring + edge * shut * 0.8; gl_FragColor = vec4(c * a + vec3(2.3, 0.10, 0.38) * beat * (1.0 - uGone) + vec3(0.42, 0.20, 1.25) * edge * (1.0 - shut) + ${IV} * li * 2.0 + ${GLOW} * band * (1.0 - min(1.0, li)), max(max(a, edge), min(0.96, max(li, band * 0.8))));${END}`;
const floor = r => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ ...PRE, vertexShader: PV, fragmentShader: FLOOR_F, uniforms: U({ uR: r, uIn: 0, uBeat: 1, uN: 0, uShut: 1, uGone: 0, uT: 0 }) })); m.frustumCulled = false; return m; };
/** The wall: sand that stands on the rim and turns. uTorn: how much of it is holes. uLight: it burns through to light. */
const WALL_V = 'uniform float uR, uH; varying vec2 vQ; varying float vZ; void main() { float a = position.x * 3.14159265, y = position.y; vQ = vec2(position.x, y); vZ = cos(a); float r = uR * (1.0 - 0.03 * y); gl_Position = projectionMatrix * modelViewMatrix * vec4(sin(a) * r, y * uH, cos(a) * r, 1.0); }';
const WALL_F = `uniform float uT, uTorn, uLight; varying vec2 vQ; varying float vZ; ${NOISE}
void main() { float x = vQ.x * 0.5 + 0.5, y = vQ.y, sx = x * 40.0 - uT * 7.0 + y * 3.0, st = mix(n2(vec2(sx, y * 2.2)), n2(vec2(sx - 40.0, y * 2.2)), smoothstep(0.9, 1.0, x)) * 0.6 + n2(vec2(sx * 2.6, y * 6.0)) * 0.4, du = h1(floor(vec2(x * 520.0 - uT * 60.0, y * 34.0))), need = uTorn + 0.80 * y * y + 0.16 * smoothstep(0.2, 1.0, vZ), d = st * 0.7 + du * 0.3 - need; float ray = pow(0.5 + 0.5 * cos(x * 100.530965), 3.0), li = uLight * (0.16 + 0.95 * ray) * (1.0 - y) * (1.0 - 0.3 * y);
  if (d < 0.0 && li < 0.01) discard; float sand = step(0.0, d) * (1.0 - uLight); vec3 c = mix(vec3(0.010, 0.006, 0.022), vec3(0.15, 0.075, 0.46), 0.8 * smoothstep(0.22, 0.0, d) + 0.25 * st * y) + vec3(2.2, 0.10, 0.38) * step(0.975, du) * step(0.3, y); gl_FragColor = vec4((c * sand + ${IV} * li * 2.0 + ${GLOW} * uLight * 0.35 * (1.0 - y)), max(sand, li * 0.75));${END}`;
const HIGH = 185, wall = r => { const m = new THREE.Mesh(net(180, 10), new THREE.ShaderMaterial({ ...PRE, vertexShader: WALL_V, fragmentShader: WALL_F, uniforms: U({ uR: r, uH: HIGH, uT: 0, uTorn: 1, uLight: 0 }) })); m.frustumCulled = false; return m; };
const PILLAR_F = `uniform float uA, uW; varying vec2 vQ; void main() { float x = abs(vQ.x) / max(uW, 0.01), y = vQ.y, k = (1.0 - smoothstep(0.55, 1.0, x)) , core = 1.0 - smoothstep(0.0, 0.62, x), f = smoothstep(1.0, 0.45, y) * smoothstep(0.10, 0.36, y); gl_FragColor = vec4((${IV} * (core * 1.7 + k * 0.25) + vec3(0.9, 0.06, 0.10) * k * (1.0 - core) * 0.7) * f * uA, max(core, k * 0.6) * f * uA * 0.92);${END}`;
const pillar = () => { const m = new THREE.Mesh(net(2, 2), new THREE.ShaderMaterial({ ...PRE, vertexShader: 'varying vec2 vQ; void main() { vQ = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: PILLAR_F, uniforms: U({ uA: 0, uW: 1 }) })); m.scale.set(84, 1000, 1); m.frustumCulled = false; return m; };

/** How far the jelly has shut it, 0 to 1; 0 while it has not been told to, or if he falls first: then nothing strikes. */
const shutting = (z, swell) => z.shut === null || !z.owner.alive ? 0 : clamp(1 - (z.shut - z.owner.now) / swell);
/** The zone, for as long as the rule has it: it reads the beats, the closing and the end from there. Shut, it is gone at the strike; run out (or he fell), the sand comes down and blows away. */
export function zone(fx, z, lasts, tick, beats, swell) {
  const me = z.owner, FALL = 0.4, T = lasts + swell + FALL + 0.1, m = floor(z.r), u = m.material.uniforms, w = wall(z.r), v = w.material.uniforms; m.position.set(z.pos.x, 4, z.pos.z); w.position.set(z.pos.x, 0, z.pos.z); let e, e2;
  const over = () => clamp((me.now - z.until) / FALL), end = shut => me.now >= z.until && (shut >= 1 || over() >= 1);
  e = run(fx, m, T, t => { const shut = shutting(z, swell); u.uT.value = t; u.uIn.value = out(t / 0.3); u.uN.value = z.beats / beats; u.uBeat.value = z.beats ? clamp((me.now - z.from) / tick - z.beats) : 1; u.uShut.value = 1 - 0.97 * shut * shut; u.uGone.value = shut > 0 ? 0 : over(); if (end(shut) && e) { m.visible = false; e.life = 0; } }, 1);
  e2 = run(fx, w, T, t => { const shut = shutting(z, swell); v.uT.value = t; v.uTorn.value = 0.62 - 0.52 * out(t / 0.35) + (shut > 0 ? 0 : 0.9 * over()); v.uLight.value = soft(0, 0.35, shut); v.uR.value = z.r * (1 - 0.95 * shut * shut); v.uH.value = HIGH * (0.3 + 0.7 * out(t / 0.35)) * (1 + 1.6 * shut * shut) * (1 - 0.6 * (shut > 0 ? 0 : over() ** 2)); if (end(shut) && e2) { w.visible = false; e2.life = 0; } }, 3);
}
/** The jelly shuts it: its light swells with the closing wall, and at the strike the pillar goes up. If he falls before that, nothing strikes and nothing goes up. */
export function implode(fx, z, T) {
  const c = z.pos, me = z.owner, light = fx.lit ? fx.glow.light(0xffd2a0) : null, p = pillar(), u = p.material.uniforms, UP = 0.42; let off = false; p.position.set(c.x, 6, c.z + 6);
  run(fx, p, T + UP, t => { if (t < T && !me.alive) off = true; const q = t - T, k = clamp(q / UP), on = q >= 0 && !off; p.visible = on; u.uA.value = on ? 1 - soft(0.45, 1, k) : 0; u.uW.value = 0.35 + 0.65 * out(q / 0.08) - 0.75 * soft(0.25, 1, k); light?.(c.x, 170, c.z, off ? 0 : 7 * (soft(0, T, t) * 0.6 + (q > 0 ? 0.4 : 0)) * (1 - soft(0.2, 1, k))); }, 5);
}

// ---- his way there --------------------------------------------------------------------------------------------------------
/** A hole in the ground with sand running into it: he dives in, and comes up out of another. uOpen: 0 shut, 1 wide open. */
const POOL_F = `uniform float uR, uOpen, uT; varying vec2 vP; ${NOISE}
void main() { float r = length(vP) / uR, an = atan(vP.x, vP.y), s = n2(vec2(3.0 + 2.5 * sin(an + r * 3.0 - uT * 5.0), r * 5.0 + uT * 2.0)), g = h1(floor(vP * 0.40)), d = uOpen * (0.84 + 0.05 * sin(an * 3.0 + 1.0) + 0.14 * (n2(vec2(2.0 + 2.2 * sin(an), 5.0 + 2.2 * cos(an)) * 1.6) - 0.3)) - r - g * 0.20 * smoothstep(0.45, 1.0, r / max(uOpen, 0.01)); if (d < 0.0) discard;
  vec3 c = mix(vec3(0.13, 0.065, 0.40), vec3(0.010, 0.006, 0.022), smoothstep(0.02, 0.24, d)) + vec3(0.05, 0.024, 0.15) * smoothstep(0.55, 0.9, s) + vec3(2.2, 0.10, 0.38) * step(0.985, g) * smoothstep(0.4, 0.9, r); gl_FragColor = vec4(c, 1.0);${END}`;
const pool = r => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ ...PRE, vertexShader: PV, fragmentShader: POOL_F, uniforms: U({ uR: r, uOpen: 0, uT: 0 }) })); m.frustumCulled = false; return m; };
/** A thin line where the wall will stand, while he draws breath: whoever is inside has that long to leave. */
const MARK_F = `uniform float uR, uA; varying vec2 vP; void main() { float r = length(vP), w = 1.0 - smoothstep(2.0, 4.2, abs(r - uR + 4.0)), a = w * uA; if (a < 0.004) discard; gl_FragColor = vec4(vec3(0.42, 0.20, 1.25) * a, a);${END}`;
const mark = r => { const m = new THREE.Mesh(new THREE.RingGeometry(r * 0.96, r, 128).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ ...PRE, vertexShader: PV, fragmentShader: MARK_F, uniforms: U({ uR: r, uA: 0 }) })); m.frustumCulled = false; return m; };
/** T: seconds until he is gone. Broken off before that (stunned, fallen), it all closes again. */
export function gather(fx, u, T, r) {
  const { x, z } = u.pos, m = pool(165), v = m.material.uniforms, life = T + 0.45, t0 = T * 0.3; m.position.set(x, 5, z); let off = null; const broken = t => { if (off === null && (!u.alive || (t < T && u.stunned) || (t > T + 0.05 && !u.zone))) off = t; return off === null ? 0 : clamp((t - off) / 0.15); };
  run(fx, m, life, t => { v.uT.value = t; v.uOpen.value = out((t - t0) / 0.16) * (1 - soft(T + 0.06, life, t)) * (1 - broken(t)); }, 1);
  const k = mark(r), at = u.pet?.lit ? u.pet : u; run(fx, k, T + 0.03, t => { k.position.set(at.pos.x, 6, at.pos.z); k.material.uniforms.uA.value = 0.9 * soft(0, T * 0.6, t) * (1 - broken(t)); }, 1);
}
/** He is there: out of a second hole, with sand thrown up round him; on the ground a thin line of it where he went, which blows away. */
export function blink(fx, u, from, to) {
  const m = pool(150), v = m.material.uniforms, l = Math.hypot(to.x - from.x, to.z - from.z), T = 0.5; m.position.set(to.x, 6, to.z); run(fx, m, T, t => { v.uT.value = t; v.uOpen.value = (1 - soft(0.1, T, t)) * out((t + 0.05) / 0.08); }, 1);
  const p = specks(fx.glow?.px, 60, i => { const a = 6.2832 * chance(i), f = 60 + 90 * chance(i + 80); return [30 * Math.sin(a), 0, 30 * Math.cos(a), f * Math.sin(a), 70 + 130 * chance(i + 160), f * Math.cos(a), 0.34 + 0.24 * chance(i + 240), 0.03 * chance(i + 320), 2.6 + 4 * chance(i + 400) ** 3]; }); p.frustumCulled = false; p.position.set(to.x, 4, to.z); run(fx, p, 0.62, t => { p.material.uniforms.uT.value = t; });
  if (l < 60) return; const g = place(line(l, 26), from.x, from.z, { x: (to.x - from.x) / l, z: (to.z - from.z) / l }), q = g.material.uniforms; g.position.y = 5; run(fx, g, 0.5, t => { q.uHead.value = clamp(0.35 + t / 0.08); q.uGone.value = soft(0.06, 0.5, t); }, 1);
}
/** The shield: a shell of black sand, open where one looks at him, with one crimson line at its edge. */
const shell = () => { const m = new THREE.Mesh(new THREE.SphereGeometry(105, 40, 26), new THREE.ShaderMaterial({ uniforms: { uA: { value: 0 } }, ...PRE, side: THREE.FrontSide, vertexShader: 'varying vec3 n, v, o; void main() { vec4 q = modelViewMatrix * vec4(position, 1.0); o = position; n = normalize(normalMatrix * normal); v = normalize(q.xyz); gl_Position = projectionMatrix * q; }', fragmentShader: `varying vec3 n, v, o; uniform float uA; ${NOISE} void main() { float f = 1.0 - abs(dot(normalize(n), normalize(v))), an = atan(o.x, o.z), st = n2(vec2(an * 5.0 + o.y * 0.05, o.y * 0.05)) * 0.6 + n2(vec2(an * 16.0 + o.y * 0.14, o.y * 0.16)) * 0.4, d = f * 1.15 + st * 0.55 - 0.98, a = smoothstep(0.0, 0.05, d) * uA; vec3 c = mix(vec3(0.16, 0.075, 0.48), vec3(0.012, 0.007, 0.026), smoothstep(0.0, 0.22, d)) + vec3(2.2, 0.10, 0.38) * smoothstep(0.86, 0.93, f) * smoothstep(1.0, 0.95, f); gl_FragColor = vec4(c * a, a * 0.92);${END}` })); m.scale.y = 1.12; return m; };
export function shield(fx, u, T) {
  const m = shell(), v = m.material.uniforms; let gone = null, e; m.frustumCulled = false; e = run(fx, m, T + 0.2, t => { m.position.set(u.pos.x, 108 + u.height, u.pos.z); if (gone === null && !(u.alive && u.shield > 0.5)) gone = t; const k = gone === null ? 0 : clamp((t - gone) / 0.15); v.uA.value = 0.9 * clamp(t * 8) * (1 - k); m.scale.set(1 + 0.12 * k, 1.12 + 0.12 * k, 1 + 0.12 * k); if (k >= 1 && e) { m.visible = false; e.life = 0; } }, 3);
}
/** Its light is back: the lamp swells once. */
export function relit(fx, j) {
  const light = fx.lit ? fx.glow.light(0xffd2a0) : null, T = 0.7; if (!light) return; run(fx, new THREE.Group(), T, t => light(j.pos.x, 170, j.pos.z, 5 * soft(0, 0.12, t) * (1 - soft(0.15, T, t))));
}
/** One of each, for the graphics card to learn before the first spell (`ready` in hadalfx.js). */
export const kinds = () => [floor(1), wall(1), pillar(), pool(1), mark(1), shell()];
