import * as THREE from 'three';
import { HeartJellyModel } from './heartjelly.js';
import { NOISE, END, PRE, U, soft, clamp, out, chance, specks, run } from './hadalw.js';

/** Hadal's defeat, "The last light" (yolowen, 2026-12-30: "Big, about 5 s", direction 1 of three; storyboard scripts/hadal_fall_board.js, notes in docs/HADAL_MOVES.md). One last pulse throws him up, he sinks on his back; his jelly comes, shines on him, its light fails in three beats, and he turns to black sand.
 *  The body's own part is the clip `die` (scripts/hadal_jelly.py) and hadalmodel.js, which asks here how bright the light is and how far he has turned to sand. Looks only: for the rules the jelly is gone the moment he falls (champions/hadal/jelly.js), what is seen here is a picture of it. */
export const FALL = { T: 5, gone: 5.0, here: 1.75, out: 3.3, lance: 1.12, down: 1.42 };
/** The jelly's light on him: it comes up as the jelly arrives, then three beats, each weaker than the last. */
const BEATS = [[1.10, 0], [1.90, 1], [2.10, 1.35], [2.46, 0.70], [2.62, 1.08], [2.94, 0.36], [3.07, 0.62], [FALL.out, 0]];
export const lamp = t => { const i = BEATS.findIndex(b => t < b[0]); if (i < 1) return 0; const [a, p] = BEATS[i - 1], [b, q] = BEATS[i]; return p + (q - p) * soft(a, b, t); };
/** 0 to 1: how far he has turned to black sand, and how much of it has blown away. */
export const dull = t => clamp((t - FALL.out - 0.15) / 0.8), gone = t => clamp((t - 3.95) / (FALL.gone - 3.95));
/** His own lights: they flare with the last pulse, then live on what the jelly gives him. */
export const glimmer = t => Math.max(1.7 * soft(0.05, 0.2, t) * (1 - soft(0.35, 1.2, t)), (0.16 + 0.6 * lamp(t)) * (1 - soft(FALL.out, FALL.out + 0.35, t)));

const FLAT = 'varying vec2 vP; void main() { vP = position.xz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const disc = (r, body, u) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(2 * r, 2 * r).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ ...PRE, vertexShader: FLAT, fragmentShader: `uniform float uR, uA; varying vec2 vP; ${NOISE}\n${body}${END}`, uniforms: U({ uR: r, uA: 0, ...u }) })); m.frustumCulled = false; return m; };
/** Lamp light on the ground, wine-red under it so that it shows on sunlit sand; no rim, or it reads as the edge of a spell. */
const pool = () => disc(270, 'void main() { float r = length(vP) / uR; if (r > 1.0 || uA <= 0.0) discard; float f = pow(1.0 - r, 1.6), wine = smoothstep(1.0, 0.25, r) * min(1.0, uA); gl_FragColor = vec4(vec3(1.0, 0.62, 0.28) * f * uA * 0.95 + vec3(0.24, 0.012, 0.03) * wine * 0.8, wine * 0.72);');
/** The sand that is left of him. uA: how much lies there. */
const heap = () => disc(125, 'void main() { float r = length(vP) / uR, an = atan(vP.x, vP.y), g = h1(floor(vP * 0.42)), n = n2(vec2(2.0 + 2.6 * sin(an), 5.0 + 2.6 * cos(an)) * 1.7), d = uA * (0.80 + 0.45 * (n - 0.45)) - r - g * 0.42 * r - 0.35 * (1.0 - uA) * g; if (d < 0.0) discard; vec3 c = mix(vec3(0.10, 0.05, 0.28), vec3(0.014, 0.008, 0.028), smoothstep(0.0, 0.30, d)) + vec3(0.05, 0.024, 0.15) * step(0.8, g) + vec3(1.6, 0.08, 0.28) * step(0.988, g); gl_FragColor = vec4(c, 1.0);');
/** Grains that leave him while he falls apart, all drifting off one way. */
const drift = (px, at) => specks(px, 260, i => { const q = chance(i + 40), [x, z] = at((chance(i) - 0.5) * 90 * (1.2 - q), 95 - 230 * q); return [x, 6 + 26 * chance(i + 300), z, 70 + 90 * chance(i + 500), 45 + 70 * chance(i + 90), -30 - 50 * chance(i + 700), 0.8 + 0.6 * chance(i + 200), 3.85 + 1.0 * chance(i + 800), 2 + 3.6 * chance(i + 120) ** 2]; });
/** One of each, so that the graphics card knows them before he falls. */
export const kinds = px => [pool(), heap(), drift(px, (a, b) => [a, b])];

export function fallen(fx, u, thud) {
  const j = u.pet, view = fx.glow?.stage.views.get(u), { x, z } = u.pos, yaw = u.viewYaw ?? u.yaw, s = Math.sin(yaw), c = Math.cos(yaw), at = (left, ahead) => [left * c + ahead * s, ahead * c - left * s], life = 5.7;
  const g = new THREE.Group(), jelly = new HeartJellyModel(), sheen = pool(), sand = heap(), dust = drift(fx.glow?.px, at), light = fx.lit ? fx.glow.light(0xffd2a0) : null, [cx, cz] = at(6, -44), was = !!j && j.diedAt === u.now, from = was ? [j.pos.x - x, j.pos.z - z] : [cx, cz], begins = was ? 0.25 : 0.95, side = [cx + (from[0] < cx ? -190 : 190), cz - 110], way = (i, q) => (was ? (1 - q) ** 2 * from[i] + 2 * q * (1 - q) * side[i] + q * q * [cx, cz][i] : [cx, cz][i]);   // was: it was shining until he fell; else it lay dark in his cloak and comes out of there. side: it swims round him on the far side, never between him and the camera
  sheen.position.set(cx, 6, cz); sheen.renderOrder = 1; sand.position.set(...(([a, b]) => [a, 5, b])(at(0, -15))); sand.renderOrder = 1; dust.frustumCulled = false; g.position.set(x, view?.lift ?? 0, z); g.add(sheen, sand, dust, jelly.group); jelly.group.position.set(from[0], 0, from[1]); let last = 0; const done = new Set(), once = (t, when, what) => { if (t >= when && !done.has(when)) { done.add(when); if (g.visible) what(); } };
  run(fx, g, life, t => {
    g.visible = u.alive || view?.root.visible !== false || t > FALL.gone - 0.2; const dt = Math.min(0.1, Math.max(0, t - last)), k = lamp(t), dead = dull(t), q = soft(begins, FALL.here, t), fell = clamp((t - FALL.out - 0.05) / 0.85) ** 1.6; last = t;
    const m = jelly.group, uj = jelly.u; m.position.set(way(0, q) + 24 * fell, 92 * q - 175 * fell, way(1, q) - 34 * fell); jelly.update(dt, { lit: true, dim: 0, waits: 0, does: null, since: 99, sent: false });
    const beat = t < FALL.here ? 0 : clamp(k), size = (1 - 0.14 * q) * (was ? 1 : soft(begins, begins + 0.5, t)); jelly.mesh.scale.multiplyScalar(Math.max(0.001, size * (1 - 0.42 * fell))); uj.uLit.value = t < FALL.here ? (was ? 1 : 0.35 + 0.65 * q) : t < FALL.out ? 0.25 + 1.15 * k : 0.25 * (1 - soft(FALL.out, FALL.out + 0.25, t)); if (t > FALL.here) { const a = soft(FALL.here, FALL.here + 0.3, t); uj.uBeat.value += (0.75 * beat * (1 - dead) - uj.uBeat.value) * a; uj.uFlare.value = -0.2 * a - 0.45 * fell; uj.uOpen.value = 0.25 * (1 - k) * a * (1 - fell) - 0.3 * fell; }
    uj.uFill.value = t < FALL.here ? soft(FALL.here - 0.3, FALL.here, t) : clamp(1.1 * k) * (1 - dead); uj.uFlash.value = 0; uj.uDull.value = soft(FALL.out - 0.05, FALL.out + 0.4, t); uj.uGone.value = clamp((t - 3.62) / 0.6); jelly.mesh.visible = uj.uGone.value < 1; if (fell) { jelly.mesh.rotateX(-0.45 * fell); jelly.mesh.rotateZ(0.6 * fell); jelly.mesh.position.y -= 7 * Math.sin(jelly.time * 1.7) * fell; }
    sheen.material.uniforms.uA.value = k; sheen.visible = k > 0.005; sheen.scale.setScalar(0.72 + 0.28 * Math.min(1, k)); light?.(x + cx, 210, z + cz + 20, 5.5 * k);
    sand.material.uniforms.uA.value = soft(3.9, 4.7, t) * (1 - soft(4.85, life, t)); sand.visible = t > 3.9; dust.material.uniforms.uT.value = t; dust.visible = t > 3.8;
    once(t, 0.17, () => fx.ring({ x, z }, 40, 205, 0xff6a88, 0.45)); once(t, FALL.lance, () => { const [a, b] = at(-122, 72); thud(fx, { x: x + a, z: z + b }, 7, 1); }); once(t, FALL.down, () => { const [a, b] = at(0, -30); thud(fx, { x: x + a, z: z + b }, 0, 1.7); });
  });
}
