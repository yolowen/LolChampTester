import * as THREE from 'three';
import { shared } from './release.js';

/** The heart-jelly in the game: "the night window" (yolowen, 2026-12-30, of three: "Let's go with B, and when it has a cast ready, it can light up. Visual clarity for when the Jelly is ready to receive a command is crucial."; docs/HADAL_MODEL.md). A bell of dark wine glass, eight leaves drawn on it in thin lines of light, the four rings of its heart in the crown: the pattern its W throws on the ground (hadalw.js).
 *  uFill is the signal: while a second press waits its leaves are full of light, else they are dark. Only its own casts and his defeat light them too; nothing else may.
 *  Everything is one mesh with one shader; it pulses, leans into its swim and trails behind. Looks only: the rules are in champions/hadal/jelly.js. */
const SIZE = 88, HIGH = 158, TAU = Math.PI * 2, UP = new THREE.Vector3(0, 1, 0);
const VERT = `attribute float kind; attribute float along; uniform float uTime, uBeat, uTrail, uOpen, uFlare, uTwist; uniform vec2 uDrift; varying vec3 vN, vV, vP, vO; varying float vKind, vAlong;
void main() { vO = (inverse(modelMatrix) * vec4(cameraPosition, 1.0)).xyz; vP = position; vKind = kind; vAlong = along; vec3 p = position; float r = length(p.xz);
  if (kind < 0.5) { p.xz *= 1.0 - uBeat * 0.16 * smoothstep(0.3, 1.05, r); p.y += uBeat * 0.10 * (1.0 - smoothstep(0.0, 1.0, r)); float hem = smoothstep(0.35, 1.05, r); p.y += uOpen * 0.55 * hem * hem; p.y -= max(uOpen, 0.0) * 0.18 * (1.0 - hem); }
  else { p.xz *= 1.0 - uBeat * 0.12 * (1.0 - along); p.x += 0.10 * along * sin(uTime * 2.6 - along * 5.0 + position.x * 4.0); p.z += 0.10 * along * cos(uTime * 2.2 - along * 4.4 + position.z * 4.0); p.y *= 1.0 + 0.5 * uTrail; float far = pow(along, 0.8); p.xz *= 1.0 + uFlare * far; p.y *= 1.0 - 0.45 * clamp(uFlare, 0.0, 1.5) / 1.5 * far; float tw = uTwist * along, cs = cos(tw), sn = sin(tw); p.xz = vec2(p.x * cs + p.z * sn, p.z * cs - p.x * sn); p.xz -= uDrift * along * along; }
  vec4 q = modelViewMatrix * vec4(p, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(q.xyz); gl_Position = projectionMatrix * q; }`;
// The bell is drawn along its skin from the crown (vAlong 0) to the hem (1), so that every leaf keeps its length. d: how close the eye's ray comes to the heart inside the bell, that is where the light sits. fill: how much light is in the leaves; it runs out from the heart to their tips.
const FRAG = `uniform float uLit, uBeat, uHurt, uDull, uGone, uFill, uFlash; varying vec3 vN, vV, vP, vO; varying float vKind, vAlong;
const vec3 WINE = vec3(0.105, 0.002, 0.022), RED = vec3(0.62, 0.010, 0.035), RUBY = vec3(1.05, 0.030, 0.070), AMBER = vec3(1.45, 0.42, 0.10), IVORY = vec3(1.9, 1.35, 0.80);
float full(float d, float w) { return 1.0 - smoothstep(-w, w, d); }
vec2 fold(vec2 p, float o) { float s = 0.7853982, a = mod(atan(p.x, p.y) + o + s * 0.5, s) - s * 0.5; return length(p) * vec2(sin(a), cos(a)); }
float leaf(vec2 q, float mid, float half_, float wide) { float y = (q.y - mid) / half_; return max(abs(q.x) - wide * (1.0 - y * y) * (1.0 + 0.3 * y), abs(q.y - mid) - half_); }
void main() { vec3 N = normalize(vN); if (!gl_FrontFacing) N = -N; float f = clamp(1.0 - abs(dot(N, normalize(vV))), 0.0, 1.0), s = clamp(vAlong, 0.0, 1.0), live = uLit * (0.86 + 0.34 * uBeat); vec3 c;
  if (vKind < 0.5) {
    vec3 ray = normalize(vP - vO), to = vec3(0.0, 0.30, 0.0) - vO; float d = length(to - ray * dot(to, ray)), an = atan(vP.x, vP.z), w = 0.006 + 0.7 * fwidth(s); vec2 p = s * vec2(sin(an), cos(an)), x = abs(mat2(0.7071068, -0.7071068, 0.7071068, 0.7071068) * p); if (x.x > x.y) x = x.yx;
    float l = length(vec2(x.x / 0.082, (x.y - 0.178) / 0.118)), big = leaf(fold(p, 0.0), 0.605, 0.265, 0.142), small = leaf(fold(p, 0.3926991), 0.690, 0.230, 0.098), lamp = (0.38 + 0.85 * exp(-d * d * 1.7)) * live, run = full(s - mix(0.30, 1.0, uFill), 0.05) * smoothstep(0.0, 0.12, uFill), hot = (0.80 + 0.35 * exp(-d * d * 1.7)) * (max(live, 0.95) + 0.9 * uFlash);
    vec3 warm = mix(IVORY * 1.22, AMBER, smoothstep(0.36, 0.86, s)), full_ = mix(IVORY * 1.14, mix(IVORY, AMBER, 0.55), smoothstep(0.40, 0.90, s)) * hot; c = mix(WINE, RED, 0.50 * exp(-d * d * 2.6) * live) * 0.9;
    c = mix(c, mix(RED * 0.8 * lamp, full_, run), full(big, w)); c = mix(c, mix(WINE * 0.8, RUBY * 1.15 * hot, run), full(small, w)); c = mix(c, warm * 0.95 * mix(lamp, hot, run), full(abs(big + 0.012) - 0.013, w)); c = mix(c, vec3(1.35, 0.11, 0.10) * 0.8 * lamp, full(abs(small + 0.010) - 0.007, w) * (1.0 - run));
    c = mix(c, mix(RED, AMBER, 0.42) * (0.3 + 0.9 * live), 0.92 * (1.0 - smoothstep(0.86, 1.0, l))); c = mix(c, IVORY * (0.18 + 0.95 * live), min(1.0, full(abs(l - 0.90) - 0.11, 0.08))); c += vec3(1.3, 0.62, 0.26) * smoothstep(0.955, 0.985, s) * 0.5 * live; c += vec3(0.7, 0.10, 0.09) * f * f * f * 0.35 * (0.4 + 0.6 * uLit);
    if (!gl_FrontFacing) c = mix(RED, AMBER, 0.35) * live; else c += pow(max(dot(N, normalize(vec3(-0.35, 0.85, 0.5))), 0.0), 90.0) * vec3(0.42, 0.36, 0.34); }
  else if (vKind < 1.5) c = mix(mix(AMBER * 0.9, vec3(0.72, 0.035, 0.06), smoothstep(0.0, 0.45, s)), vec3(0.15, 0.006, 0.055), smoothstep(0.45, 1.0, s)) * (0.35 + 0.65 * live);
  else c = mix(vec3(1.0, 0.34, 0.14), vec3(0.26, 0.012, 0.07), pow(s, 0.7)) * (0.4 + 0.6 * live);
  c = mix(c, vec3(1.0, 0.62, 0.55), uHurt * 0.55); if (uDull > 0.0) { vec3 q = floor(vP * 26.0); float g = fract(sin(dot(q, vec3(127.1, 311.7, 74.7))) * 43758.5453); if (g * 0.6 + 0.4 * clamp(0.6 + 0.6 * vP.y, 0.0, 1.0) < uGone * 1.02) discard; c = mix(c, vec3(0.010, 0.006, 0.022) + 0.05 * f * vec3(0.4, 0.25, 1.0) + step(0.86, g) * vec3(0.030, 0.015, 0.085), uDull); }   // his defeat (hadalfall.js): it turns to black sand with him
  gl_FragColor = vec4(c, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** Seconds after the word until each of its casts has struck: so long its leaves stay full, then they go dark at once, unless another key waits. */
const SPENT = { lance: 0.1, burst: 0.52, spin: 0.52, clench: 0.34 };

let shape = null;
function build() {
  if (shape) return shape; const P = [], K = [], A = [], ix = [], put = (x, y, z, k, a) => { P.push(x, y, z); K.push(k); A.push(a); return P.length / 3 - 1; };
  const line = new THREE.SplineCurve([[.001, .78], [.34, .74], [.68, .56], [.92, .27], [1.03, 0], [1.05, -.14], [.99, -.21]].map(q => new THREE.Vector2(...q))).getPoints(20), M = 64, far = [0]; for (let j = 1; j < line.length; j++) far.push(far[j - 1] + line[j].distanceTo(line[j - 1]));
  line.forEach(({ x: r, y }, j) => { for (let i = 0; i <= M; i++) { const a = i / M * TAU, e = THREE.MathUtils.smoothstep(r, .55, 1.05), w = r * (1 + .035 * Math.cos(a * 8) * e), n = put(Math.sin(a) * w, y - .13 * Math.abs(Math.cos(a * 4)) * e * (y < .1 ? 1 : 0), Math.cos(a) * w, 0, far[j] / far[20]); if (j && i) ix.push(n, n - M - 1, n - 1, n - 1, n - M - 1, n - M - 2); } });
  const strip = (kind, at, wide, n) => { for (let j = 0; j <= n; j++) { const t = j / n, [x, y, z, tw] = at(t), w = wide(t); for (const s of [-1, 1]) { const k = put(x + Math.cos(tw) * w * s, y, z - Math.sin(tw) * w * s, kind, t); if (j && s > 0) ix.push(k - 3, k - 2, k - 1, k - 2, k, k - 1); } } };
  for (let i = 0; i < 4; i++) { const a = i / 4 * TAU + .4, L = 1.35 + .25 * (i % 2); strip(1, t => [Math.sin(a) * (.24 + .16 * Math.sin(t * 3)), .1 - L * t, Math.cos(a) * (.24 + .16 * Math.sin(t * 3)), a + t * 3.2 + .35 * Math.sin(t * 40)], t => .21 * (1 - t) ** .6 + .01, 22); }
  for (let i = 0; i < 16; i++) { const a = (i + .5) / 16 * TAU, L = 1.0 + .5 * ((i * 7 % 16) / 16); strip(2, t => [Math.sin(a) * .97 * (1 - .15 * t), -.16 - L * t, Math.cos(a) * .97 * (1 - .15 * t), 0], t => .026 * (1 - t * .7), 14); }
  const g = shape = shared(new THREE.BufferGeometry()); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('kind', new THREE.Float32BufferAttribute(K, 1)); g.setAttribute('along', new THREE.Float32BufferAttribute(A, 1)); g.setIndex(ix); g.computeVertexNormals(); return g;
}

export class HeartJellyModel {
  constructor() {
    this.group = new THREE.Group(); this.u = { uTime: { value: 0 }, uBeat: { value: 0 }, uLit: { value: 1 }, uTrail: { value: 0 }, uHurt: { value: 0 }, uDrift: { value: new THREE.Vector2() }, uOpen: { value: 0 }, uFlare: { value: 0 }, uTwist: { value: 0 }, uDull: { value: 0 }, uGone: { value: 0 }, uFill: { value: 0 }, uFlash: { value: 0 } };
    this.mesh = new THREE.Mesh(build(), new THREE.ShaderMaterial({ side: THREE.DoubleSide, transparent: true, uniforms: this.u, vertexShader: VERT, fragmentShader: FRAG })); this.mesh.castShadow = true; this.mesh.frustumCulled = false; this.mesh.scale.setScalar(SIZE); this.group.add(this.mesh);
    this.time = 0; this.phase = 0; this.lit = 1; this.was = null; this.there = 9; this.gone = false; this.fill = 0; this.flash = 0; this.seen = 0; this.v = new THREE.Vector3(); this.swing = new THREE.Vector3(); this.swingV = new THREE.Vector3(); this.up = new THREE.Vector3(0, 1, 0);
  }
  /** Its four answers: his half of the pair again, the same silhouettes in the same order (docs/HADAL_KIT5.md, scripts/hadal_jelly.py). t: seconds after the word; there: seconds since it arrived where it was sent.
   *  lance (his thrust): one short squeeze, a long thin line, and where it arrives the bell bursts open and stops it while arms and threads fly on past it.
   *  burst (his Black Sand): sinks and gathers, small and brighter and brighter, then leaps up and throws itself wide open (0.40).
   *  spin (his Riptide): the thread winds itself round it (hadalfx.js, `COIL`), it turns back a little and holds its breath, and he starts it like a top with one pull (0.16): arms and threads fly out, then it draws them in, and everything near with them (0.25 to 0.50); running down it wobbles.
   *  burst: see also `WHIP` in hadalfx.js, it bursts when the loop arrives.
   *  clench (his Crushing Depth): opens as wide as it can, shuts to a fist (0.20), and springs back.
   *  After the blow everything goes home on one slope that only gets slower. */
  answer(does, t, sent) {
    const k = { long: 1, wide: 1, turn: 0, more: 0, lift: 0, open: 0, flare: 0, twist: 0 }, home = (a, T) => Math.max(0, 1 - Math.max(0, t - a) / T) ** 2, to = (a, b) => { const u = Math.min(1, Math.max(0, (t - a) / (b - a))); return u * u * (3 - 2 * u); }, hit = (a, b) => 1 - (1 - Math.min(1, Math.max(0, (t - a) / (b - a)))) ** 3;
    if (does === 'lance') {
      if (sent) { const pull = hit(0.0, 0.05) * (1 - to(0.04, 0.10)), line = hit(0.04, 0.12); return { ...k, long: 1 - 0.3 * pull + 0.95 * line, wide: 1 + 0.25 * pull - 0.46 * line, flare: -0.5 * line, more: 0.9 * line }; }
      const u = this.there, up = 1 - (1 - Math.min(1, u / 0.07)) ** 3, back = Math.max(0, 1 - Math.max(0, u - 0.09) / 0.6) ** 2, q = up * back; return u > 0.8 ? k : { ...k, long: 1 + 0.95 * (1 - up) - 0.34 * q, wide: 1 - 0.46 * (1 - up) + 0.42 * q, open: 0.9 * q, flare: -0.5 * (1 - up) + 0.35 * q, lift: 26 * q, more: 0.9 * (1 - up) + 0.7 * q };
    }
    if (does === 'burst') { const low = to(0, 0.24) * (1 - hit(0.38, 0.44)), q = hit(0.385, 0.45) * home(0.47, 0.62), hum = low * Math.sin(t * 70) * 0.02 * Math.min(1, t / 0.4); return { ...k, long: 1 - 0.12 * low - 0.36 * q, wide: 1 - 0.30 * low + hum + 0.62 * q, lift: -58 * low + 88 * q, open: -0.35 * low + 1.15 * q, flare: -0.55 * low + 1.5 * q, twist: -0.8 * low, more: 1.9 * low * (t / 0.4) + 1.7 * q }; }
    if (does === 'spin') { const wound = to(0.02, 0.14) * (1 - hit(0.16, 0.22)), out = hit(0.16, 0.26) * (1 - to(0.30, 0.50)), inn = to(0.30, 0.50) * home(0.52, 0.45), run = Math.min(1, Math.max(0, t - 0.16) / 0.88); return t > 1.04 ? k : { ...k, long: 1 + 0.16 * wound - 0.32 * out + 0.22 * inn, wide: 1 - 0.16 * wound + 0.42 * out - 0.24 * inn, open: 0.55 * out - 0.3 * inn - 0.25 * wound, flare: 1.1 * out - 0.45 * inn - 0.3 * wound, twist: 0.9 * wound - 1.8 * out - 1.0 * inn, turn: -0.6 * to(0.02, 0.14) + (4 * Math.PI + 0.6) * (1 - (1 - run) ** 2.3), lean: 0.12 * wound + 0.62 * hit(0.16, 0.23) * (1 - to(0.30, 0.55)), wobble: 0.20 * to(0.40, 0.55) * (1 - to(0.62, 1.04)), lift: 18 * out - 10 * wound, more: 0.5 * wound + 0.8 * out + 0.9 * inn }; }
    if (does === 'clench') { const wide = hit(0, 0.09) * (1 - to(0.10, 0.19)), fist = to(0.10, 0.19) * (1 - hit(0.21, 0.28)), q = hit(0.21, 0.28) * home(0.31, 0.6); return { ...k, long: 1 - 0.25 * wide + 0.28 * fist - 0.22 * q, wide: 1 + 0.40 * wide - 0.52 * fist + 0.38 * q, open: 0.8 * wide - 0.5 * fist + 0.7 * q, flare: 0.9 * wide - 0.8 * fist + 0.9 * q, twist: 1.6 * fist, lift: 34 * wide - 20 * fist + 24 * q, more: 0.5 * wide + 1.6 * fist + 1.7 * q }; } return k;
  }
  /** s: figure() of champions/hadal/jelly.js, plus `hurt` from the stage. */
  update(dt, s) {
    this.time += dt; const at = this.group.getWorldPosition(new THREE.Vector3()), go = new THREE.Vector3(); if (this.was && dt > 0) go.subVectors(at, this.was).setY(0).divideScalar(dt); this.was = at; if (go.length() > 4000) go.set(0, 0, 0); this.v.lerp(go, 1 - Math.exp(-10 * dt));
    const fast = Math.min(1, this.v.length() / 900); this.phase += dt * (0.55 + 1.5 * fast); const k = this.phase % 1, beat = k < 0.25 ? Math.sin(k / 0.25 * Math.PI / 2) : Math.cos((k - 0.25) / 0.75 * Math.PI / 2) ** 2;   // shuts quickly, opens slowly
    if (s.sent) { this.gone = true; this.there = 0; } else { if (this.gone) this.gone = false; this.there += dt; } const w = this.answer(s.does, s.since ?? 99, s.sent), call = s.waits ? 0.30 + 0.12 * Math.sin(this.time * 6) : 0; this.lit += ((s.dim ? 0.12 + 0.5 * Math.min(1, w.more) : 1 + call + w.more) - this.lit) * (1 - Math.exp(-9 * dt)); const u = this.u, now = s.owner?.now ?? 0; if (Math.abs(now - this.seen) > 0.3) this.fill = this.flash = 0; this.seen = now; if (s.waits && this.fill <= 0.05) this.flash = 1; this.flash *= Math.exp(-7 * dt); this.fill = Math.min(1, Math.max(0, this.fill + dt * (s.waits || (this.casts = s.sent || (s.since ?? 99) < (SPENT[s.does] ?? 0)) ? 1 / 0.16 : -1 / 0.12))); u.uFill.value = this.fill; u.uFlash.value = this.flash; u.uTime.value = this.time; u.uBeat.value = beat * (0.7 + 0.6 * fast); u.uLit.value = this.lit; u.uTrail.value = fast; u.uHurt.value = s.hurt ?? 0; for (let n = Math.max(1, Math.ceil(dt * 120)), h = dt / n; n--;) { this.swingV.addScaledVector(go.clone().sub(this.swing), 130 * h).multiplyScalar(Math.exp(-9 * h)); this.swing.addScaledVector(this.swingV, h); } u.uDrift.value.set(this.swing.x, this.swing.z).multiplyScalar(0.0003); u.uOpen.value = w.open; u.uFlare.value = w.flare; u.uTwist.value = w.twist;   // arms and threads hang on it as on a spring: when it stops they fly on past it once
    this.up.set(this.v.x / 900, 1, this.v.z / 900).normalize(); if (s.does === 'spin' && w.lean && s.owner) { const o = s.owner.pos, dx = o.x - at.x, dz = o.z - at.z, l = Math.hypot(dx, dz) || 1; this.up.set(this.up.x + dx / l * w.lean, this.up.y, this.up.z + dz / l * w.lean).normalize(); } if (w.wobble) { const a = 15 * (s.since ?? 0); this.up.x += w.wobble * Math.sin(a); this.up.z += w.wobble * Math.cos(a); this.up.normalize(); } if (s.does === 'lance' && s.sent) this.up.set(this.v.x, 420, this.v.z).normalize(); this.mesh.quaternion.setFromUnitVectors(UP, this.up); if (w.turn) this.mesh.rotateY(w.turn); this.mesh.position.y = HIGH + 7 * Math.sin(this.time * 1.7) + 10 * beat + w.lift; const q = 0.22 * fast * beat; this.mesh.scale.set(SIZE * (1 - q * 0.6) * w.wide, SIZE * (1 + q) * w.long, SIZE * (1 - q * 0.6) * w.wide);
  }
}
