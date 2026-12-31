import * as THREE from 'three';

/** The recall "The Strand" (yolowen): ghostly red tentacles, of the same kind as his heart-jelly, come down out of the dark above him. He does not look up. Then one comes nearer, he opens his hand, it winds round his arm and pulls him home.
 *  His own jelly has nothing to do with it and stays where it is; never a bell above him, or it reads as a second jelly. Looks only. Timed to the clips `strand`, `drop` and `land` (scripts/hadal_jelly.py). */
const TAU = Math.PI * 2, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), clamp = x => Math.min(1, Math.max(0, x)), step = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const HIGH = 560, CREW = [[-1.05, 0.35, 0], [-0.55, -1.05, 1.3], [0.45, -1.2, 2.4], [1.15, -0.35, 3.6], [0.85, 1.0, 4.4], [-0.85, 1.15, 5.5]];   // where the six hang round him, and each one's own sway
/** The moments of the recall. plant: the lance goes in; that is the call, and they answer it. down: the tips come out of the dark and reach their place; near: the one comes; touch; wound: it has him; snap: up. */
export const TIMES = { plant: 1.50, down: [1.62, 3.9], near: 4.9, touch: 6.12, wound: 6.72, snap: 7.10, gone: 7.62 };
const VERT = `attribute vec4 tint; attribute float lit; attribute float flat_; varying vec4 vC; varying vec3 vN, vV; varying float vL, vF;
void main() { vec4 q = modelViewMatrix * vec4(position, 1.0); vC = tint; vL = lit; vF = flat_; vN = normalMatrix * normal; vV = q.xyz; gl_Position = projectionMatrix * q; }`;
const FRAG = `varying vec4 vC; varying vec3 vN, vV; varying float vL, vF;
void main() { float n = abs(dot(normalize(vN), normalize(vV))), rim = 1.0 - n, a = vC.a * mix(0.26 + 0.74 * rim, 0.8, vF); vec3 c = vC.rgb * mix(0.55 + 0.75 * rim, 0.8, vF);   // a see-through skin, denser at its edges, with a thin light inside
  vec3 inside = mix(vec3(1.0, 0.36, 0.42), vC.rgb, 0.35) * pow(n, 14.0) * 0.55 * vL * (1.0 - vF); gl_FragColor = vec4(c * a + inside * min(1.0, vC.a * 1.6), a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;
const RED = new THREE.Color(0x5c0a20), ROSE = new THREE.Color(0xa81838), VIOLET = new THREE.Color(0x7d3fc0), GREY = new THREE.Color(0x8a86a0);
export const skin = () => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor });
/** One tentacle that is bent anew every picture: a round body, thickest in the middle, and two ruffled hems like the jelly's own arms. put(points, look): points from the top down to the tip. */
class Strand {
  constructor(n = 52) {
    const ring = 9, per = ring + 6, all = (n + 1) * per, g = this.g = new THREE.BufferGeometry(), ix = [], f = new Float32Array(all); Object.assign(this, { n, ring, per }); const at = (name, k) => { const a = new THREE.BufferAttribute(new Float32Array(all * k), k).setUsage(THREE.DynamicDrawUsage); g.setAttribute(name, a); return a.array; };
    this.p = at('position', 3); this.nn = at('normal', 3); this.c = at('tint', 4); this.l = at('lit', 1); for (let i = 0; i <= n; i++) for (let j = ring; j < per; j++) f[i * per + j] = 1; g.setAttribute('flat_', new THREE.BufferAttribute(f, 1));
    for (let i = 0; i < n; i++) { const a = i * per; for (let j = 0; j < ring - 1; j++) ix.push(a + j, a + j + 1, a + j + per, a + j + 1, a + j + per + 1, a + j + per); for (const s of [ring, ring + 3]) for (let j = 0; j < 2; j++) ix.push(a + s + j, a + s + j + 1, a + s + j + per, a + s + j + 1, a + s + j + per + 1, a + s + j + per); } g.setIndex(ix);
    this.m = new THREE.Mesh(g, skin()); this.m.frustumCulled = false; this.m.renderOrder = 4; this.P = Array.from({ length: n + 1 }, () => V()); this.col = new THREE.Color();
  }
  /** r: thickness, a: how solid, lit: the light inside, top: share of the length over which it comes out of the dark, dull: his jelly's light is out, time: for the hems. */
  put(points, { r = 8, a = 0.6, lit = 0.6, top = 0.3, dull = 0, time = 0, slim = 0 }) {
    this.m.visible = a > 0.004; if (!this.m.visible) return; const { n, ring, per, p, nn, c, l, P, col } = this, cur = new THREE.CatmullRomCurve3(points, false, 'centripetal'); for (let i = 0; i <= n; i++) cur.getPoint(i / n, P[i]);
    T.subVectors(P[1], P[0]).normalize(); X.set(1, 0, 0).addScaledVector(T, -T.x).normalize(); let len = 0;
    for (let i = 0; i <= n; i++) {
      T.subVectors(P[Math.min(n, i + 1)], P[Math.max(0, i - 1)]).normalize(); X.addScaledVector(T, -X.dot(T)).normalize(); Y.crossVectors(T, X); if (i) len += P[i].distanceTo(P[i - 1]); const t = i / n, w = r * (1 - 0.45 * slim * clamp((t - 0.45) / 0.15)) * (0.55 + 0.75 * Math.sin(Math.PI * Math.min(1, t * 0.9 + 0.1))) * Math.min(1, (1 - t) / 0.22 + 0.12), al = a * clamp(t / top) ** 1.5, q = i * per, o = P[i];
      if (t < 0.6) col.lerpColors(RED, ROSE, t / 0.6); else col.lerpColors(ROSE, VIOLET, (t - 0.6) / 0.4); if (dull) col.lerp(GREY, 0.65 * dull);
      for (let j = 0; j < ring; j++) { const b = j / (ring - 1) * TAU, u = Math.cos(b), v = Math.sin(b), k = q + j, x = X.x * u + Y.x * v, y = X.y * u + Y.y * v, z = X.z * u + Y.z * v; p[3 * k] = o.x + x * w; p[3 * k + 1] = o.y + y * w; p[3 * k + 2] = o.z + z * w; nn[3 * k] = x; nn[3 * k + 1] = y; nn[3 * k + 2] = z; c[4 * k] = col.r; c[4 * k + 1] = col.g; c[4 * k + 2] = col.b; c[4 * k + 3] = al; l[k] = lit * (1 - 0.6 * dull); }
      for (const [h, s] of [[0, 1], [3, -1]]) { const b = len * 0.035, u = Math.cos(b) * s, v = Math.sin(b) * s; for (let j = 0; j < 3; j++) { const e = j / 2, k = q + ring + h + j, out = w * (0.7 + 2.3 * e * (0.72 + 0.28 * Math.sin(len * 0.11 - time * 1.4 + 2 * s))), side = w * 1.1 * e * Math.sin(len * 0.115 - time * 3.2 + s); for (const [d, xx, yy] of [[0, X.x, Y.x], [1, X.y, Y.y], [2, X.z, Y.z]]) p[3 * k + d] = o.getComponent(d) + (xx * u + yy * v) * out + (yy * u - xx * v) * side; nn[3 * k + 1] = 1; c[4 * k] = col.r; c[4 * k + 1] = col.g; c[4 * k + 2] = col.b; c[4 * k + 3] = al * 0.62 * (1 - 0.6 * e); } }
    }
    for (const name of ['position', 'normal', 'tint', 'lit']) this.g.attributes[name].needsUpdate = true;
  }
}
const T = V(), X = V(), Y = V();
/** Hangs from (x, z) at `top` down to `end`, swaying. */
const hang = (x, z, top, end, sway, ph) => { const P = []; for (let i = 0; i <= 8; i++) { const t = i / 8, k = sway * Math.sin(t * 5.2 + ph) * Math.sin(Math.PI * Math.min(1, t * 1.05)); P.push(V(x + (end.x - x) * t ** 1.6 + k, top + (end.y - top) * t, z + (end.z - z) * t ** 1.6 + 0.6 * k * Math.cos(ph))); } return P; };
/** From `top` to his hand, and from there `wind` (0 to 1) of the way round his arm; the tip stays loose. taut: 0 slack, 1 straight as a rope. */
const held = (top, hand, elbow, wind, taut, time) => {
  const P = [top.clone()], d = elbow.clone().sub(hand); for (const t of [0.34, 0.66, 0.9]) { const k = (1 - taut) * Math.sin(Math.PI * t) * 34; P.push(top.clone().lerp(hand, t).add(V(Math.sin(t * 5 + time * 1.3) * k, 0, Math.cos(t * 4 + time) * k * 0.7))); } P.push(hand.clone());
  const last = 9 * wind, go = i => { const b = i / 9 * TAU * 1.6; return hand.clone().addScaledVector(d, i / 9 * 1.0).add(V(Math.cos(b) * 13, 0, Math.sin(b) * 13)); }; for (let i = 1; i < last; i++) P.push(go(i)); if (last > 0.05) P.push(go(last)); if (wind > 0.9) P.push(elbow.clone().add(V(19, -5, 9)), elbow.clone().add(V(27, -19 + 3 * Math.sin(time * 4), 16))); return P;
};

/** Everything above him from the start of the recall until the last one has drawn back up. tell(what, at): the answers of the ground (hadalfx.js). body(): his drawn body, for his hand. */
export function strands(fx, u, T_, { body, hidden, tell, lamp }) {
  const ends = u.recallEnds, at = { x: u.pos.x, z: u.pos.z }, g = new THREE.Group(), crew = CREW.map(() => new Strand()), one = new Strand(72), hand = V(at.x, 180, at.z), elbow = V(at.x, 140, at.z), away = V(1, 0, 0); g.add(...crew.map(s => s.m), one.m); const LIFE = T_ + 0.7; let e, t = 0, off = 0, let_ = 0, was = -1, seen = null, dull = 0;
  const told = (when, what) => { if (was < when && t >= when && !off) tell(what, at); };
  const pose = () => {   // his arm is known only after his body has moved, so the one he holds is bent last
    const b = body(); if (b && !off && t < TIMES.gone) { b.arm(hand, elbow); away.set(hand.x - at.x, 0, hand.z - at.z); if (away.lengthSq() < 1) away.set(1, 0, 0); away.normalize(); }
    const come = step(TIMES.near, TIMES.touch, t), wind = step(TIMES.touch, TIMES.wound, t) * (1 - step(0, 0.16, off)), taut = step(TIMES.wound, TIMES.snap - 0.04, t) * (1 - off), up = step(0, 0.6, off), far = V(hand.x + away.x * 60 * (1 - come), 0, hand.z + away.z * 60 * (1 - come)), high = Math.max(HIGH, hand.y + 340) + 60, tip = V(far.x + Math.sin(t * 1.7) * 9 * (1 - come), hand.y + (HIGH - 40 - hand.y) * (1 - come) ** 1.4 + 9 * (1 - step(TIMES.touch - 0.05, TIMES.touch + 0.1, t)) + 420 * up, far.z), top = V(at.x + (tip.x - at.x) * (0.55 + 0.45 * taut) + away.x * 26 * (1 - taut), high + 200 * up, at.z + (tip.z - at.z) * (0.55 + 0.45 * taut));
    const a = 0.95 * step(TIMES.near, TIMES.near + 0.7, t) * (1 - step(0.15, 0.6, off)) * (1 - step(TIMES.gone - 0.12, TIMES.gone + 0.08, t)); one.put(held(top, tip, off ? tip.clone().add(V(6, -30, 4)) : elbow, off ? 0.3 * (1 - up) : wind, taut, t), { r: 9.2, a, lit: 0.55 + 0.45 * taut, top: 0.24, dull, time: t, slim: wind });
  };
  const free = () => { if (seen && seen.after === pose) seen.after = null; };
  e = fx.add(g, LIFE, k => {
    was = t; t = k * LIFE; const dt = Math.max(0, t - was), here = u.recallEnds === ends || t > T_ - 0.05; if (!here || off) { off += dt; if (off > 0.65 && e) { e.life = 0; free(); return; } } g.visible = !hidden(); const b = body(); if (b && b !== seen) { free(); seen = b; b.after = pose; } dull += ((u.pet?.lit === false ? 1 : 0) - dull) * Math.min(1, 6 * dt);
    const rise = Math.max(step(0, 0.6, off), step(TIMES.snap, T_ + 0.35, t)), wide = 1.2 + 0.28 * step(TIMES.touch, TIMES.snap, t) + 0.4 * step(0, 0.5, off);
    CREW.forEach(([x, z, ph], i) => { const d = step(TIMES.down[0] + 0.12 * i, TIMES.down[1] - 0.12 * (5 - i), t), low = 74 + 34 * Math.sin(i * 1.7 + 1), y = HIGH + (low - HIGH) * d + (HIGH + 40 - low) * rise, ex = at.x + x * 80 * wide + 10 * Math.sin(ph + t * 0.9), ez = at.z + z * 80 * wide + 10 * Math.cos(ph + t * 0.7), aside = i === 4 ? 1 - 0.55 * step(TIMES.near, TIMES.touch, t) : 1;
      crew[i].put(hang(at.x + x * 66 * wide, at.z + z * 66 * wide, HIGH + 130 + 24 * Math.sin(i * 2), V(ex, y, ez), 34 + 14 * step(0, 0.3, off), ph + t * 0.95), { r: 7.6, a: 0.72 * aside * step(0, 0.35, d) * (1 - step(0.35, 1, rise)), lit: 0.42, top: 0.34, dull, time: t + ph }); });
    lamp(at, 0.30 * step(TIMES.down[0], TIMES.down[1], t) * (0.8 + 0.2 * Math.sin(t * 2.1)) + 0.14 * step(TIMES.near, TIMES.wound, t), 1 - Math.max(step(0, 0.4, off), step(TIMES.snap, T_, t)), g.visible, dull); if (!g.visible) return;
    told(TIMES.plant, 'plant'); told(TIMES.snap, 'snap'); told(TIMES.gone + 0.15, 'rest');
  }); e.done = free;
}
/** Home: it lets him down and draws back up while his open bell catches the fall (0.46). */
export function letDown(fx, u, { body, hidden }) {
  const s = new Strand(72), hand = V(), elbow = V(), at = u.pos; let t = 0, seen = null, last = null; const pose = () => { const b = body(); if (!b) return; if (t < 0.30 || !last) { b.arm(hand, elbow); last = hand.clone(); } const up = step(0.30, 0.95, t), tip = last.clone().add(V(0, 330 * up, 0)), top = V(at.x + (tip.x - at.x) * 0.8, Math.max(HIGH, tip.y + 300), at.z + (tip.z - at.z) * 0.8); s.put(held(top, tip, t < 0.3 ? elbow : tip.clone().add(V(6, -30, 4)), t < 0.3 ? 1 - step(0.18, 0.30, t) : 0.25 * (1 - up), 1 - step(0.3, 0.5, t), t), { r: 9.2, a: 0.85 * step(0, 0.05, t) * (1 - step(0.5, 0.95, t)), lit: 1.1, top: 0.24, dull: u.pet?.lit === false ? 1 : 0, time: t }); };
  const g = new THREE.Group(), free = () => { if (seen && seen.after === pose) seen.after = null; }; g.add(s.m); s.m.visible = false; fx.add(g, 1.0, k => { t = k; g.visible = !hidden(); const b = body(); if (b && b !== seen) { free(); seen = b; b.after = pose; } }).done = free;
}
