import * as THREE from 'three';

/** Kit's recall: a pool of sky opens on the ground and a whole day passes over it. Kit greets the dawn, spins a cocoon, changes inside while the sun crosses, hatches into the night sky
 *  and leaves as a star. The time of day shows how long the recall has left. Timed to the `recall` clip (Anim.recall, pass 14). Cosmetic only; stops cleanly at any moment.
 *  A middle ground (yolowen: first "less visually busy", then "a little TOO muted"): one star per moment, first the pool, then the cocoon, then Kit. Quiet while Kit hangs inside; rich at dawn, at sunset and above all at the hatch. */
const GREEN = 0x1fe873, TEAL = 0x12b4ff, PINK = 0xff2aa6, VIOLET = 0x7440ff, GOLD = 0xffb030, WHITE = 0xffffff, NIGHT = [TEAL, VIOLET, GREEN, PINK, TEAL], TAU = Math.PI * 2;
const V = (x, y, z) => new THREE.Vector3(x, y, z), R = (a, b) => a + Math.random() * (b - a), part = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a))), ease = k => k * k * (3 - 2 * k), out = k => 1 - (1 - k) ** 3;
const PITCH = 56 * Math.PI / 180, VIEW = V(0, Math.sin(PITCH), Math.cos(PITCH)), UPS = V(0, Math.cos(PITCH), -Math.sin(PITCH)), onScreen = (x, y, near = 0) => V(x, 0, 0).addScaledVector(UPS, y).addScaledVector(VIEW, near);
/** The moments, in seconds: the cocoon is woven, night falls, cracks, the hatch, the leap. */
export const AT = { weave: [0.98, 1.72], sun: [0.15, 5.35], night: [5.2, 6.0], crack: [5.45, 6.17], hatch: 6.17, leap: 7.72 };
const RADIUS = 265, AFTER = 0.95, SHELL = { x: 114, y: 122, z: 126 }, PUSH = [[3.2, 0.95, 0.15], [4.3, -0.95, 0.3], [5.13, 0.7, 0.75], [5.5, -0.8, 0.6]];   // when Kit pushes against the shell, and where (x, z)
//            time  left      middle    right    clouds stars
const DAY = [[0.0, 0xffa866, 0xf0789c, 0x5a52b8, 0.3, 0.5], [1.2, 0xffdf9c, 0xffa0b4, 0x8c98f0, 0.55, 0], [2.2, 0x9ad6ff, 0x58b2fa, 0x3c92ee, 0.9, 0], [3.4, 0x5cb8fa, 0x46a4f6, 0x5cb8fa, 1, 0], [4.2, 0x4f86dc, 0xe6a89c, 0xffcc68, 0.9, 0],
  [4.9, 0x4a2a8c, 0xe0447a, 0xffa030, 0.6, 0], [5.4, 0x1c1a5c, 0x6e2a90, 0xe4506a, 0.3, 0.5], [6.0, 0x080c30, 0x14124c, 0x201460, 0, 1], [9, 0x080c30, 0x14124c, 0x201460, 0, 1]].map(([t, l, m, r, c, s]) => ({ t, l: new THREE.Color(l), m: new THREE.Color(m), r: new THREE.Color(r), c, s }));

const NOISE = `float h2(vec2 p) { vec3 q = fract(p.xyx * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float n2(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { return .5 * n2(p) + .25 * n2(p * 2.1 + 3.) + .15 * n2(p * 4.3 - 7.) + .1 * n2(p * 8.7 + 1.); }`;
const END = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}', MADE = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor };
const UV = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';

/** The sky lying on the ground. */
const POOL = `varying vec2 vUv; uniform vec3 uL, uM, uR; uniform float uClouds, uStars, uOpen, uFade, uTime, uShade; ${NOISE}
void main() {
  vec2 p = (vUv * 2. - 1.); p.y = -p.y; float ang = atan(p.y, p.x), r = length(p) / max(uOpen, 1e-3) + .035 * (n2(vec2(ang * 3., uTime * .7)) - .5); if (r >= 1.) discard;
  float s = clamp(dot(p, vec2(.92, .3)) * .56 + .5, 0., 1.); vec3 c = s < .5 ? mix(uL, uM, smoothstep(0., 1., s * 2.)) : mix(uM, uR, smoothstep(0., 1., s * 2. - 1.));
  vec2 cp = mat2(.94, .34, -.34, .94) * p + .22 * vec2(n2(p * 2.6 + 5.), n2(p * 2.6 + 11.)); float cl = .6 * n2(cp * vec2(1.7, 2.8) + vec2(uTime * .16, 3.)) + .28 * n2(cp * vec2(3.6, 6.) + vec2(uTime * .2, 9.)) + .12 * n2(cp * vec2(8., 12.) + uTime * .2), k = smoothstep(.46, .72, cl) * uClouds * .85; c = mix(c, mix(vec3(1.), s < .5 ? uL : uR, .28), k * .85);
  if (uStars > 0.) {
    float mk = (p.x * .55 + p.y * .85 + .12 * fbm(p * 3.)) * 3.4, milk = exp(-mk * mk); c += uStars * milk * fbm(p * 5. + 2.) * vec3(.3, .2, .66);
    for (int i = 0; i < 2; i++) { vec2 q = p * (i == 0 ? 11. : 23.) + float(i) * 7., g = floor(q), f = fract(q) - vec2(h2(g), h2(g + 9.)) * .6 - .2; float m = h2(g + 4.); if (m > .5) c += uStars * (.75 + .25 * sin(uTime * 2. + m * 40.)) * smoothstep(.06 + .09 * m, 0., length(f)) * (i == 0 ? 1.9 : .8) * mix(vec3(1., .88, .7), vec3(.72, .86, 1.), h2(g + 2.)); }
  }
  c *= 1. - .5 * uShade * smoothstep(.5, .05, length(p - vec2(.05, .02)));
  float rim = smoothstep(.93, .985, r) * smoothstep(1., .99, r), a = smoothstep(1., .95, r) * uFade; c = c * 1.12 + rim * mix(uM, vec3(1.), .5) * 1.15;
  gl_FragColor = vec4(c * a, a * .95);${END}`;
/** The sun: a disc in a soft halo with a few broad, slow rays. */
const SUN = `varying vec2 vUv; uniform vec3 uCol; uniform float uFade, uTime;
void main() { vec2 p = vUv * 2. - 1.; float r = length(p), ray = pow(.5 + .5 * sin(atan(p.y, p.x) * 8. + uTime * .4), 2.) * smoothstep(.5, .16, r) * .45, core = smoothstep(.17, .15, r), halo = pow(max(0., 1. - r), 3.) * .75 + ray;
  gl_FragColor = vec4((mix(uCol, vec3(1.), .5) * core * 2.1 + uCol * halo) * uFade, clamp(core + halo * .35, 0., 1.) * uFade);${END}`;
/** The cocoon: silk threads in the colours of the hour, bulging where Kit pushes, then lit cracks. */
const SHELL_V = `varying vec2 vUv; varying vec3 vN, vE; uniform vec4 uPush; void main() { vUv = uv; vec3 n = normalize(position), q = position + normal * uPush.w * pow(max(0., dot(n, normalize(uPush.xyz))), 9.); vN = normalize(normalMatrix * normal); vec4 e = modelViewMatrix * vec4(q, 1.); vE = -normalize(e.xyz); gl_Position = projectionMatrix * e; }`;
const SHELL_F = `varying vec2 vUv; varying vec3 vN, vE; uniform vec3 uL, uM, uR; uniform float uWeave, uCrack, uFade, uTime, uStars; ${NOISE}
void main() {
  float u = vUv.x, y = vUv.y, top = y + .16 * (n2(vec2(u * 14., 2.)) - .5) + .05 * sin(u * 6.283 * 3. + uTime * 5.); if (top > uWeave * 1.2) discard; float lip = smoothstep(.07, 0., uWeave * 1.2 - top) * step(uWeave, .999);
  // silk: broad bands wound one way, narrower ones laid across them, fine threads in both
  float turn = u * 6.283, w = .16 * sin(turn * 2. + y * 9.) + .1 * sin(turn * 3. - y * 14.), a1 = u * 2. + y * 8. + w, a2 = -u * 3. + y * 6. + w * 1.4, b1 = fract(a1), b2 = fract(a2), over = smoothstep(.0, .03, b2) * smoothstep(.46, .43, b2);
  float h1 = sqrt(max(0., sin(3.1416 * b1))), hh2 = sqrt(max(0., sin(3.1416 * clamp(b2 / .46, 0., 1.)))), fine = mix(.5 + .5 * sin(a1 * 50.), .5 + .5 * sin(a2 * 88.), over), high = mix(h1 * .75, .55 + .5 * hh2, over) * (1. - .45 * (1. - over) * smoothstep(.56, .46, b2));
  vec3 N = normalize(vN); float face = clamp(dot(N, normalize(vE)), 0., 1.), rim = pow(1. - face, 2.2), light = .5 + .5 * dot(N, normalize(vec3(-.45, .8, .4)));
  float s = clamp(.5 + .42 * sin(turn + 1.2) + .3 * (y - .5), 0., 1.); vec3 c = s < .5 ? mix(uL, uM, s * 2.) : mix(uM, uR, s * 2. - 1.), silk = mix(mix(c, vec3(1.), .34) * 1.3, c * 1.9 + vec3(.08, .08, .3), uStars);
  float beat = .5 + .5 * sin(uTime * 3.2); vec3 o = silk * (.42 + .74 * light) * (.4 + .72 * high) * (.92 + .12 * fine) + mix(c, vec3(1.), .35) * (rim * (.35 + .6 * uStars) + pow(face, 4.) * (.12 + .2 * beat) * (1.2 - high));
  float ln = 1. - abs(2. * n2(vec2(u * 7., y * 4.5) + .25 * n2(vec2(u * 40., y * 26.))) - 1.), old = n2(vec2(u * 5. + 3., y * 3.)), open = smoothstep(old * .85, old * .85 + .22, uCrack), crack = smoothstep(1. - .075 * open - .001, 1. - .02 * open, ln) * open; vec3 aurora = mix(vec3(.12, 1., .5), mix(vec3(.1, .75, 1.), vec3(.9, .25, .9), n2(vec2(u * 4., 1.))), smoothstep(.2, .8, y));
  o += lip * vec3(1., .95, .85) * 2.2 + crack * (aurora * 2.6 + .9) + uCrack * uCrack * aurora * .35; float a = clamp(.86 + .14 * high + crack, 0., 1.) * uFade; gl_FragColor = vec4(o * a, a);${END}`;
/** A curtain of northern light standing on the ground. */
const CURTAIN_V = `varying vec2 vUv; uniform float uTime, uGrow, uPhase; void main() { vUv = uv; vec3 p = position; p.y *= uGrow; p.x += (9. + 16. * uv.y) * sin(uv.x * 9. + uTime * 1.7 + uPhase); p.z += (7. + 12. * uv.y) * sin(uv.x * 7. - uTime * 1.3 + uPhase); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }`;
const CURTAIN_F = `varying vec2 vUv; uniform vec3 uA, uB; uniform float uTime, uFade, uPhase; ${NOISE}
void main() { float x = clamp(vUv.x, 0., 1.), y = clamp(vUv.y, 0., 1.), ray = .35 + .65 * n2(vec2(x * 15. + uTime * .6, uPhase)) * (.5 + n2(vec2(x * 9. - uTime * .6, uPhase + 4.))), foot = smoothstep(0., .07, y), a = foot * pow(max(0., 1. - y), 1.25) * ray * smoothstep(0., .12, x) * smoothstep(1., .88, x) * uFade; vec3 c = mix(uA, uB, smoothstep(.12, .75, y));
  gl_FragColor = vec4(c * a * (2.1 + 1.6 * exp(-y * 16.)), clamp(a * .8, 0., 1.));${END}`;

const shader = (vertexShader, fragmentShader, values, o = {}) => new THREE.ShaderMaterial({ ...MADE, vertexShader, fragmentShader, uniforms: Object.fromEntries(Object.entries(values).map(([k, value]) => [k, { value }])), ...o });
const mesh = (geo, mat, order) => { const m = new THREE.Mesh(geo, mat); m.renderOrder = order; m.frustumCulled = false; return m; };
const circle = Array.from({ length: 65 }, (_, i) => V(Math.sin(i / 64 * TAU), 0, Math.cos(i / 64 * TAU))), loop = (glow, w, a) => glow.ribbon(circle, w, { a, shape: [0.001, 0.001], flat: true, closed: true });
function shellShape() {   // a drop: round below, drawn to a point where it hangs from its thread
  const p = Array.from({ length: 29 }, (_, i) => { const a = i / 28 * Math.PI, y = -Math.cos(a), r = Math.sin(a) ** 0.86 * (y > 0 ? 1 - 0.42 * y ** 2 : 1); return new THREE.Vector2(Math.max(r, 1e-3), y > 0 ? y * (1 + 0.8 * y ** 3) : y); }); return new THREE.LatheGeometry(p, 56).rotateY(Math.PI).scale(SHELL.x, SHELL.y, SHELL.z);
}
function curtain(points, h, a, b, phase) {
  const n = 64, line = new THREE.CatmullRomCurve3(points).getPoints(n - 1), pos = [], uv = [], ix = []; line.forEach((p, i) => { for (let j = 0; j < 5; j++) { pos.push(p.x, h * j / 4, p.z); uv.push(i / (n - 1), j / 4); if (i < n - 1 && j < 4) { const q = i * 5 + j; ix.push(q, q + 5, q + 1, q + 1, q + 5, q + 6); } } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(ix);
  return mesh(g, shader(CURTAIN_V, CURTAIN_F, { uA: new THREE.Color(a), uB: new THREE.Color(b), uTime: 0, uGrow: 0, uFade: 0, uPhase: phase }, { side: THREE.DoubleSide }), 2);
}
const bow = (r, a0, a1, wobble) => Array.from({ length: 9 }, (_, i) => { const a = a0 + (a1 - a0) * i / 8, q = r + wobble * Math.sin(i * 1.9); return V(Math.sin(a) * q, 0, Math.cos(a) * q); });
/** How high the cocoon hangs, following the clip's own rise. */
const hang = t => 131 + 18 * ease(part(t, 1.6, 3)) + 2 * Math.sin(t * 30 / 58 * TAU);

function build(glow, LIFE) {
  const day = () => ({ uL: new THREE.Color(), uM: new THREE.Color(), uR: new THREE.Color(), uTime: 0, uFade: 1, uStars: 0 }), cut = (a, b) => ({ from: Math.max(0, a / LIFE), to: Math.min(1, b / LIFE) }), rnd = r => { const a = R(0, TAU), q = r * Math.sqrt(Math.random()); return [Math.sin(a) * q, Math.cos(a) * q]; };
  const pool = mesh(new THREE.PlaneGeometry(2 * RADIUS, 2 * RADIUS).rotateX(-Math.PI / 2), shader(UV, POOL, { ...day(), uClouds: 0, uOpen: 0, uShade: 0 }), 0); pool.position.y = 8;
  const sun = mesh(new THREE.PlaneGeometry(330, 330).rotateX(-PITCH), shader(UV, SUN, { uCol: new THREE.Color(), uFade: 0, uTime: 0 }), 1), shell = mesh(shellShape(), shader(SHELL_V, SHELL_F, { ...day(), uWeave: 0, uCrack: 0, uPush: new THREE.Vector4(1, 0, 0, 0) }), 3);
  const threads = Array.from({ length: 5 }, (_, i) => glow.ribbon(Array.from({ length: 44 }, (_, j) => { const t = j / 43, a = i / 5 * TAU + t * 5.2, y = 10 + 235 * t ** 1.15, wide = Math.sqrt(Math.max(0.03, 1 - ((y - 131) / 138) ** 2)) * 129; return V(Math.sin(a) * (wide + (RADIUS * 0.95 - wide) * (1 - Math.min(1, t * 2.2)) ** 1.6), y, Math.cos(a) * (wide + (RADIUS * 0.95 - wide) * (1 - Math.min(1, t * 2.2)) ** 1.6)); }), 13, { a: [GOLD, 0xffe2c0, 0xff8fa8, 0xffe2c0, 0xb79cff][i], b: WHITE, shape: [0.8, 0.12], gain: 1.9 }));
  const line = glow.ribbon([0, 0.5, 1].map(t => V(0, 338 + 620 * t, 0)), 9, { a: WHITE, b: TEAL, shape: [0.05, 0.9], gain: 1.7 });
  const curtains = [curtain(bow(RADIUS - 10, 1.62, 4.66, 16), 330, 0x22f098, 0x7a55ff, 0), curtain(bow(208, 2.1, 4.2, 14), 380, 0x19b8ff, 0xff3fb0, 3)]; curtains[1].userData.dim = 0.6;
  const rays = Array.from({ length: 20 }, (_, i) => { const a = (i + 0.5 + R(-0.18, 0.18)) / 20 * TAU, far = i % 2 ? 460 : 320; return glow.ribbon([0.2, 0.5, 0.78, 1].map(t => onScreen(Math.sin(a) * far * t, Math.cos(a) * far * t - 34 * t * t, 60)), i % 2 ? 30 : 20, { a: [TEAL, VIOLET, GREEN, PINK][(i >> 1) % 4], b: i % 2 ? WHITE : TEAL, shape: [0.8, 0.2] }); });
  const breaks = Array.from({ length: 7 }, (_, i) => { const a = (i + 0.3) / 7 * TAU, far = i % 2 ? 270 : 220; return glow.ribbon([0.46, 0.75, 1].map(t => onScreen(Math.sin(a) * far * t, Math.cos(a) * far * t, 70)), 22, { a: WHITE, b: i % 2 ? TEAL : VIOLET, shape: [0.25, 0.95] }); });
  const waves = [loop(glow, 0.14, TEAL), loop(glow, 0.08, PINK)], leap = [[-15, GREEN], [0, WHITE], [15, PINK]].map(([x, a]) => glow.ribbon(Array.from({ length: 14 }, (_, i) => V(x * (1 - i / 13), 40 + 1100 * (i / 13), -30)), x ? 22 : 46, { a, b: WHITE, shape: [0.8, 0.12] }));
  const list = [], put = (n, f) => { for (let i = 0; i < n; i++) list.push(f(i)); };
  put(12, i => { const [x, z] = rnd(RADIUS - 30), t = R(0.2, 1.1); return { p: V(x, 10, z), v: V(0, R(80, 200), 0), size: R(14, 26), color: i % 2 ? GOLD : 0xffb0a0, ...cut(t, t + R(0.7, 1.1)) }; });   // dawn
  put(20, i => { const [x, z] = rnd(RADIUS - 30), t = R(4.3, 5.2); return { p: V(x, 12, z), v: V(R(-40, 0), R(90, 220), 0), size: R(14, 26), color: i % 3 ? GOLD : 0xff6a7a, ...cut(t, t + R(0.7, 1.1)) }; });   // the last embers of the sun
  put(36, i => { const [x, z] = rnd(RADIUS - 30), t = R(6.1, 7.7); return { p: V(x, 12, z), v: V(0, R(160, 420), 0), size: R(13, 26), color: i % 5 ? NIGHT[i % 5] : WHITE, ...cut(t, t + R(0.9, 1.4)) }; });   // stars rise with Kit
  put(52, i => { const a = (i + R(0, 1)) / 52 * TAU, far = R(260, 520); return { p: V(0, 150, 0).addScaledVector(VIEW, 40), v: V(Math.sin(a) * far, 0, 0).addScaledVector(UPS, Math.cos(a) * far), size: R(20, 40), color: i % 4 ? NIGHT[i % 5] : WHITE, ...cut(AT.hatch, AT.hatch + R(0.5, 1.1)) }; });
  put(26, i => { const t = AT.leap + R(0.1, 0.3); return { p: V(R(-22, 22), 120 + R(0, 650), -30), v: V(R(-60, 60), R(-110, 10), 0), size: R(14, 30), color: i % 2 ? WHITE : NIGHT[i % 5], ...cut(t, t + R(0.4, 0.75)) }; });
  const bits = glow.motes(list); bits.position.y = 0;
  const n = 46, shards = new THREE.InstancedMesh(new THREE.CircleGeometry(1, 5), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), n); shards.frustumCulled = false; shards.visible = false;
  const flying = Array.from({ length: n }, (_, i) => { const y = R(-0.92, 0.92), a = R(0, TAU), r = Math.sqrt(1 - y * y), d = V(Math.sin(a) * r, y, Math.cos(a) * r); shards.setColorAt(i, new THREE.Color(NIGHT[i % 5]).lerp(new THREE.Color(0x6a5fc8), R(0.4, 0.85)).multiplyScalar(i % 6 ? 1.2 : 1.8)); return { p: V(d.x * SHELL.x, d.y * SHELL.y, d.z * SHELL.z), v: d.clone().multiplyScalar(R(190, 560)).add(V(0, R(60, 230), 0)), size: R(8, 21), e: new THREE.Euler(R(0, 6), R(0, 6), R(0, 6)), w: R(-9, 9) }; });
  const g = new THREE.Group(); g.add(pool, sun, shell, ...threads, line, ...curtains, ...rays, ...breaks, ...waves, ...leap, bits, shards); return { g, pool, sun, shell, threads, line, curtains, rays, breaks, waves, leap, bits, shards, flying };
}

const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = V(), S = V(), SUNS = [[0, new THREE.Color(0xff9a50)], [0.25, new THREE.Color(0xffd070)], [0.5, new THREE.Color(0xfff0b8)], [0.75, new THREE.Color(0xffb84a)], [1, new THREE.Color(0xff4a28)]];
const along = (keys, x, c) => { let i = 0; while (i < keys.length - 2 && x > keys[i + 1][0]) i++; return c.copy(keys[i][1]).lerp(keys[i + 1][1], part(x, keys[i][0], keys[i + 1][0])); };
function hour(t, ...targets) { let i = 0; while (i < DAY.length - 2 && t > DAY[i + 1].t) i++; const a = DAY[i], b = DAY[i + 1], k = ease(part(t, a.t, b.t)); for (const u of targets) { u.uL.value.copy(a.l).lerp(b.l, k); u.uM.value.copy(a.m).lerp(b.m, k); u.uR.value.copy(a.r).lerp(b.r, k); u.uStars.value = a.s + (b.s - a.s) * k; if (u.uClouds) u.uClouds.value = a.c + (b.c - a.c) * k; u.uTime.value = t; } }
function scatter(s, t, power, y) { s.shards.visible = t > 0 && t < 1.25; if (!s.shards.visible) return; const go = (1 - Math.exp(-2.4 * t)) / 2.4 * power; s.flying.forEach((f, i) => { P.copy(f.p).addScaledVector(f.v, go); P.y = Math.max(9, P.y + y - 250 * t * t); E.set(f.e.x + f.w * t, f.e.y + f.w * 0.7 * t, f.e.z); M.compose(P, Q.setFromEuler(E), S.setScalar(f.size * (1 - part(t, 0.45, 1.2)))); s.shards.setMatrixAt(i, M); }); s.shards.instanceMatrix.needsUpdate = true; }

export function recall(fx, u, T) {
  const { glow } = fx, LIFE = T + AFTER, s = build(glow, LIFE), lamp = glow.light(GOLD), ends = u.recallEnds, view = glow.stage.views.get(u), { x, z } = u.pos, sunCol = new THREE.Color(), lampCol = new THREE.Color(); let broke = -1, e = null, base = view?.lift ?? 0;
  s.g.position.set(x, base, z); const fade = () => broke < 0 ? 1 : 1 - part(e.age, broke, broke + 0.4), shine = {}; u.wingGlow = shine; const wings = v => { if (u.wingGlow === shine) glow.stage.shineWings(u, v); };
  e = fx.shine(s.g, LIFE, () => {
    const t = e?.age ?? 0; if (e && broke < 0 && t < T - 0.1 && (u.recallEnds !== ends || !glow.stage.views.has(u))) { broke = t; e.life = Math.min(LIFE, t + 0.95); }   // interrupted: the day fades, the shell falls apart
    const F = fade(), over = 1 - part(t, T - 0.2, T + 0.6), open = out(part(t, 0, 0.75)) * (0.12 + 0.88 * ease(over)), pu = s.pool.material.uniforms, su = s.shell.material.uniforms; hour(t, pu, su);
    const woven = part(t, ...AT.weave), closed = part(t, AT.weave[1] - 0.25, AT.weave[1]), night = ease(part(t, ...AT.night)), y = hang(t);
    pu.uOpen.value = open * (0.6 + 0.4 * F); pu.uFade.value = Math.min(1, t * 5) * F * Math.min(1, over * 2.2); pu.uShade.value = t < AT.hatch ? 0.35 + 0.65 * closed : 1 - 0.75 * part(t, AT.hatch, AT.hatch + 0.4);
    // the sun crosses from rim to rim, high over the cocoon at noon
    const d = part(t, ...AT.sun), a = Math.PI * d; s.sun.visible = d > 0 && d < 1; if (s.sun.visible) { s.sun.position.set(-Math.cos(a) * (RADIUS - 25), 12 + 305 * Math.sin(a), 20 - 150 * Math.sin(a)); along(SUNS, d, sunCol); s.sun.material.uniforms.uCol.value.copy(sunCol); s.sun.material.uniforms.uFade.value = Math.min(1, d * 14, (1 - d) * 14) * F; s.sun.material.uniforms.uTime.value = t; s.sun.scale.setScalar(0.85 + 0.3 * Math.abs(d - 0.5) * 2); }
    // the cocoon: woven from below, bulging as Kit pushes, then trembling and cracking
    const held = broke < 0 ? t : Math.min(t, broke), strain = part(held, 5.6, AT.hatch) * F; s.shell.visible = woven > 0 && t < AT.hatch && broke < 0; if (s.shell.visible) {
      su.uWeave.value = woven; su.uCrack.value = ease(part(t, ...AT.crack)); let push = PUSH[0], w = 0; for (const p of PUSH) { const k = Math.max(0, 1 - Math.abs(t - p[0]) / 0.28); if (k > w) { w = k; push = p; } } su.uPush.value.set(push[1], 0.15, push[2], 40 * ease(w)); su.uFade.value = 1;
      s.shell.position.set(2.6 * strain * Math.sin(t * 71), y, 0); s.shell.rotation.set(0, 0.16 * t, 0.045 * Math.sin(t * 2.3) * closed + 0.03 * strain * Math.sin(t * 57)); const swell = 1 + 0.018 * Math.sin(t * 3.2) + 0.05 * strain * strain; s.shell.scale.setScalar(swell); }
    s.threads.forEach((m, i) => { const q = part(t, 0.4 + i * 0.07, 1.55 + i * 0.07); m.visible = q > 0 && q < 1; if (m.visible) m.show(Math.max(0, q * 1.75 - 0.75), Math.max(0.001, Math.min(1, q * 1.45)), F * Math.min(1, (1 - q) * 4)); });
    const li = part(t, 1.3, 1.8) * (1 - part(t, AT.hatch - 0.05, AT.hatch + 0.15)); s.line.visible = li > 0; if (s.line.visible) { s.line.position.y = y - 131; s.line.show(-0.05, Math.max(0.01, li), F * (0.55 + 0.25 * Math.sin(t * 5))); }
    s.breaks.forEach((m, i) => { const q = t > AT.hatch + 0.06 ? 0 : part(held, 5.8 + (i * 3 % 7) * 0.04, AT.hatch + 0.06); m.visible = q > 0 && q < 1; if (m.visible) { m.position.y = y; m.show(0, 0.3 + 0.7 * q, F * q * 0.85); } });
    // the hatch
    const h = broke >= 0 && broke < AT.hatch ? -1 : t - AT.hatch;
    if (broke < 0) scatter(s, h, 1, y); else if (broke > AT.weave[0] + 0.35 && broke < AT.hatch) scatter(s, e.age - broke, 0.4, y);
    s.rays.forEach((m, i) => { const q = h / (0.62 + (i % 3) * 0.12); m.visible = q > 0 && q < 1; if (m.visible) { m.position.y = 150; m.show(Math.max(0, q * 1.5 - 0.5), Math.max(0.001, Math.min(1, 0.25 + q * 3.4)), F * (1 - q) ** 1.2); } });
    s.waves.forEach((m, i) => { const q = (h - i * 0.09) / (0.75 + 0.15 * i); m.visible = q > 0 && q < 1; if (m.visible) { const r = 50 + (430 - 70 * i) * out(q); m.scale.set(r, 1, r); m.position.y = 12; m.show(-0.6, 1.01, F * (1 - q) ** 1.4); } });
    s.curtains.forEach((m, i) => { const q = part(t, 5.55 + i * 0.12, 7.1), c = m.material.uniforms; m.visible = q > 0 && over > 0; if (m.visible) { c.uTime.value = t; c.uGrow.value = 0.25 + 0.5 * ease(q) + 0.35 * out(part(h, 0, 0.6)); c.uFade.value = (m.userData.dim ?? 1) * F * (0.45 * ease(q) + 0.55 * part(h, -0.05, 0.25)) * Math.min(1, over * 1.6); } });
    // the leap: Kit is the star
    const l = broke >= 0 && broke < AT.leap + 0.1 ? 0 : part(t, AT.leap + 0.1, T + 0.5); s.leap.forEach((m, i) => { m.visible = l > 0 && l < 1; if (m.visible) m.show(Math.max(0, l * 1.9 - 0.9), Math.max(0.001, Math.min(1, l * 3.4)), F * (1 - l) ** 0.8); });
    s.bits.show((broke >= 0 && broke < AT.hatch ? Math.min(t, AT.hatch) : t) / LIFE); s.bits.material.uniforms.uGain.value = 3.5 * F;
    lampCol.copy(night > 0 ? sunCol.lerp(new THREE.Color(h > 0 ? 0x59f0b0 : 0x6a7cff), night) : sunCol); if (h > 0) lamp(x, base + 260, z - 90, F * (6 + 16 * Math.exp(-h * 5)) * over); else if (night > 0.5) lamp(x, base + y, z + 60, F * (3 + 7 * strain)); else lamp(x + s.sun.position.x * 0.9, base + 60 + s.sun.position.y, z + 90, F * 7 * Math.min(1, t * 2));
    lamp.tint(lampCol);
    wings((t < 1.5 ? 0.45 * Math.sin(Math.PI * part(t, 0.1, 1.5)) : t < AT.hatch ? 0.55 + 0.35 * Math.sin(t * 3.2) + 0.6 * strain : 0.55 + 0.9 * Math.exp(-h * 2.2) + 0.7 * part(t, 7.5, T)) * F * (t < T ? 1 : 0));
  });
  e.done = () => wings(0);
}

/** Home again: the star comes down, and Kit lands out of it (the `spawn` clip touches down after 0.4 s). */
export function arrive(fx, u) {
  const { glow } = fx, { x, z } = u.pos, land = 0.37, LIFE = 1.4, base = glow.stage.views.get(u)?.lift ?? 0, tail = [[-13, TEAL], [0, WHITE], [13, PINK]].map(([q, a]) => glow.ribbon(Array.from({ length: 12 }, (_, i) => V(q * (1 - i / 11), 950 * (1 - i / 11) + 30, -260 * (1 - i / 11))), q ? 20 : 40, { a, b: WHITE, shape: [0.8, 0.12] })), waves = [loop(glow, 0.14, TEAL), loop(glow, 0.08, VIOLET)];
  const bits = glow.motes(Array.from({ length: 40 }, (_, i) => { const a = R(0, TAU), far = R(110, 320), t = land + R(0, 0.1); return { p: V(Math.sin(a) * 30, 24, Math.cos(a) * 30), v: V(Math.sin(a) * far, R(20, 200), Math.cos(a) * far), size: R(16, 38), color: i % 5 ? NIGHT[i % 5] : WHITE, from: t / LIFE, to: Math.min(1, (t + R(0.4, 0.95)) / LIFE) }; })), g = new THREE.Group(), lamp = glow.light(TEAL); g.add(...tail, ...waves, bits); g.position.set(x, base, z);
  fx.shine(g, LIFE, k => { const t = k * LIFE, f = t / land, q = part(t, land, land + 0.35); tail.forEach(m => { m.visible = q < 1; m.show(Math.max(0, f * 1.1 - 0.75), Math.max(0.001, Math.min(1, f)), 1 - q); }); waves.forEach((m, i) => { const w = (t - land - i * 0.08) / 0.7; m.visible = w > 0 && w < 1; if (m.visible) { const r = 40 + (300 - 80 * i) * out(w); m.scale.set(r, 1, r); m.position.y = 10; m.show(-0.6, 1.01, (1 - w) ** 1.4); } }); bits.show(k); lamp(x, base + 90, z, t < land ? 3 : 10 * (1 - part(t, land, land + 0.6)) ** 2); });
  fx.wings(u, 1.1, k => 1.3 * (1 - k) ** 1.5);
}

/** Draw everything once behind the loading box (out of sight, but really drawn: the graphics card finishes a shader only when it is first used), so the first B does not stutter. */
export function warm(glow) {
  if (glow.keptRecall) return; const { renderer, scene, camera } = glow.stage, s = glow.keptRecall = build(glow, 9), gl = renderer.getContext(); s.shards.visible = true; s.g.position.y = -4000; scene.add(s.g);
  glow.busy++; glow.render(); glow.busy--; renderer.setRenderTarget(null); renderer.render(scene, camera); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); scene.remove(s.g);
}
