import * as THREE from 'three';
import { NOISE, END, PRE, clamp, soft, out, U, chance, run, place, net, specks } from './hadalw.js';
import { PV, flat } from './hadalq.js';
/** Hadal's E, both presses (yolowen, 2026-12-29: "let's go for the mix. That looks really cool and gives a clear outline of the AOE on E2"). His: one ribbon of black sand, wound round his way as he turns. The jelly's: two lighthouse beams go round once inside a clear outline, then the outline closes and brings everyone with it. Both turn; that is the pair. */

const RIBBON_V = 'uniform float uL, uR, uHead; varying vec2 vQ; varying float vLit; void main() { float s = position.y * uHead, a = s * 12.5663706 + 2.4, r = uR * (0.55 + 0.45 * sin(3.14159 * min(1.0, s * 1.05 + 0.08))); vQ = vec2(position.x, s); vLit = 0.5 + 0.5 * sin(a); gl_Position = projectionMatrix * modelViewMatrix * vec4(cos(a) * r, 92.0 + sin(a) * r * 0.95, s * uL + position.x * 24.0 * smoothstep(0.0, 0.25, s), 1.0); }';
const RIBBON_F = `uniform float uTail, uTorn, uL; varying vec2 vQ; varying float vLit; ${NOISE}
void main() { float x = abs(vQ.x), s = vQ.y, st = n2(vec2(vQ.x * 3.0, s * uL * 0.016)) * 0.6 + n2(vec2(vQ.x * 9.0, s * uL * 0.045)) * 0.4, dust = h1(floor(vec2(vQ.x * 16.0, s * uL * 0.24))), d = st * 0.65 + dust * 0.35 - uTorn - 0.5 * pow(x, 3.0) - 0.9 * smoothstep(uTail, uTail - 0.3, s); if (d < 0.0) discard;
  vec3 c = mix(vec3(0.010, 0.006, 0.022), vec3(0.13, 0.065, 0.40), 0.6 * vLit * st) + vec3(0.12, 0.06, 0.36) * smoothstep(0.22, 0.0, d) + vec3(2.4, 0.11, 0.40) * smoothstep(0.62, 0.80, vQ.x) * smoothstep(1.0, 0.86, vQ.x); gl_FragColor = vec4(c, 1.0);${END}`;
const ribbon = (l, r) => new THREE.Mesh(net(10, 110), new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: RIBBON_V, fragmentShader: RIBBON_F, uniforms: U({ uL: l, uR: r, uHead: 0, uTail: -1, uTorn: 0 }) }));
/** The line it leaves on the ground, as wide as the hit; it does not fade, it blows away (uGone). */
const LINE_F = `uniform float uL, uW, uGone, uHead; varying vec2 vP; ${NOISE}
void main() { float s = vP.y / uL; if (s > uHead || s < 0.0) discard; float w = uW * (0.25 + 0.75 * smoothstep(0.0, 0.4, s)) * sqrt(1.0 - pow(clamp((s - 0.78) / 0.22, 0.0, 1.0), 2.0)) * sqrt(clamp((uHead - s) / 0.14, 0.0, 1.0)), n = n2(vP * 0.10) * 0.5 + h1(floor(vP * 0.45)) * 0.5, d = w - abs(vP.x) - n * w * (0.45 + 1.9 * uGone); if (d < 0.0) discard; gl_FragColor = vec4(mix(vec3(0.05, 0.026, 0.14), vec3(0.012, 0.008, 0.026), smoothstep(0.0, 18.0, d)), 1.0);${END}`;
export const line = (l, w) => new THREE.Mesh(flat(w, 0, l), new THREE.ShaderMaterial({ ...PRE, vertexShader: PV, fragmentShader: LINE_F, uniforms: U({ uL: l, uW: w, uGone: 0, uHead: 0 }) }));
/** It follows him: broken off half way, it ends where he stopped. */
export function riptide(fx, u, from, to, T, w) {
  const l = Math.hypot(to.x - from.x, to.z - from.z); if (l < 20) return; const dir = { x: (to.x - from.x) / l, z: (to.z - from.z) / l }, L = l * 1.08; let s = 0; const way = t => { if (t <= T + 0.03) s = Math.max(s, clamp(((u.pos.x - from.x) * dir.x + (u.pos.z - from.z) * dir.z) / l)); return s; };
  const g = place(line(L, w), from.x, from.z, dir), v = g.material.uniforms, G = T + 0.36; g.position.y = 6; run(fx, g, G, t => { v.uHead.value = way(t); v.uGone.value = soft(T * 0.8, G, t); }, 1);
  const m = place(ribbon(L, w), from.x, from.z, dir), q = m.material.uniforms, E = T + 0.30; run(fx, m, E, t => { q.uHead.value = way(t); q.uTail.value = -0.35 + 1.7 * soft(T * 0.5, E, t); q.uTorn.value = 0.02 + 0.4 * soft(T, E, t); });
  const p = place(specks(fx.glow?.px, 70, i => { const f = 0.1 + 0.9 * chance(i), x = chance(i + 400) > 0.5 ? 1 : -1; return [0, 20, l * f, x * w * (0.4 + 0.6 * chance(i + 220)), 20 + 60 * chance(i + 90), 10 + 40 * chance(i + 300), 0.26 + 0.24 * chance(i + 70), T * f, 2.4 + 3.6 * chance(i + 500) ** 3]; }), from.x, from.z, dir); run(fx, p, T + 0.5, t => { p.material.uniforms.uT.value = t; });
}

/** uEdge: how far the light reaches now. First the outline (the rule's circle) and the beams in it, then (uShut) the outline with a soft band of light behind it, running inward. */
const LAMP_F = `uniform float uR, uEdge, uShut, uA, uTurn; varying vec2 vP; float fill(float d, float w) { return 1.0 - smoothstep(-w, w, d); }
void main() { float r = length(vP); if (r > uEdge) discard; float s = mod(uTurn - atan(vP.x, vP.y), 3.14159265), beam = smoothstep(-0.01, 0.05, s) * (1.0 - smoothstep(0.12, 0.75, s)) * step(s, uTurn) * (1.0 - uShut), core = exp(-pow((s - 0.17) / 0.13, 2.0)), band = smoothstep(uEdge - 58.0, uEdge, r) * uShut, rim = fill(abs(r - uEdge + 5.0) - 3.4, 1.2);
  float ivory = min(1.2, beam * (0.35 + 0.75 * core) + band * band * 0.75 + rim), glass = max(beam, band) * (1.0 - min(1.0, ivory)), dark = 0.84 * max(max(beam, band), fill(abs(r - uEdge + 6.0) - 6.0, 1.0)), a = max(dark, min(0.97, ivory)); gl_FragColor = vec4((vec3(1.0, 0.80, 0.50) * ivory * 1.9 + vec3(0.74, 0.035, 0.055) * glass * 0.85 + vec3(0.030, 0.004, 0.012) * dark) * uA, a * uA);${END}`;
const lamp = r => new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ ...PRE, vertexShader: PV, fragmentShader: LAMP_F, uniforms: U({ uR: r, uEdge: r, uShut: 0, uA: 0, uTurn: 0 }) }));
/** r: the circle. It strikes after `swell` seconds, then drags for `pull` seconds over `far`: the outline runs with the same ease as the people in it (`push` in engine/unit.js). Until it strikes it goes where the jelly goes, and if the light goes out first there is no pull and this stops too. */
export function undertow(fx, j, r, swell, pull, far) {
  const T = swell + pull + 0.22, m = lamp(r), u = m.material.uniforms, light = fx.lit ? fx.glow.light(0xffd2a0) : null; let off = null; m.frustumCulled = false; m.position.set(j.pos.x, 9, j.pos.z);
  run(fx, m, T, t => { if (t < swell) { m.position.set(j.pos.x, 9, j.pos.z); if (off === null && (!j.lit || !j.owner.alive)) off = t; } const p = clamp((t - swell) / pull), after = soft(swell + pull, T, t), a = soft(0, 0.05, t) * (1 - after) * (off === null ? 1 : 1 - clamp((t - off) / 0.1));
    u.uEdge.value = r - far * (1 - (1 - p) ** 2) - 50 * after; u.uShut.value = soft(swell - 0.03, swell + 0.07, t); u.uTurn.value = 3.3 * Math.min(1, t / swell) ** 1.3 + 0.6 * p; u.uA.value = a; light?.(m.position.x, 150, m.position.z, 5 * a); }, 1);
}
/** One of each, for the graphics card to learn before the first spell (`ready` in hadalfx.js). */
export const kinds = () => [ribbon(1, 1), line(1, 1), lamp(1)];
