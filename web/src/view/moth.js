import * as THREE from 'three';

/** W, Updraft (one huge wingbeat) and Moth Dust (glittering clouds left on the ground by W and R). Cosmetic only. */
const GOLD = 0xffc04a, PINK = 0xff4fa8, GREEN = 0x1fe873, TEAL = 0x12b4ff, VIOLET = 0x7440ff, DUST = [GOLD, GOLD, 0xffe2a0, PINK, GREEN], TAU = Math.PI * 2;
const V = (x, y, z) => new THREE.Vector3(x, y, z), R = (a, b) => a + Math.random() * (b - a), out = k => 1 - (1 - k) ** 3, polar = (a, r, y = 0) => V(Math.sin(a) * r, y, Math.cos(a) * r);
const group = (...m) => { const g = new THREE.Group(); g.add(...m); return g; };
const loop = (glow, r, width, a) => glow.ribbon(Array.from({ length: 65 }, (_, i) => polar(i / 64 * TAU, r)), width, { a, shape: [0.001, 0.001], flat: true, closed: true });

/** The coil: the wings fill with light and the air is pulled in under them. */
export function charge(fx, u, T) {
  const { glow } = fx, { x, z } = u.pos, pull = Array.from({ length: 12 }, (_, i) => { const a = (i + 0.5) / 12 * TAU + R(-0.1, 0.1); return glow.ribbon(Array.from({ length: 17 }, (_, j) => { const t = j / 16; return polar(a + 0.9 * t * t, 260 - 200 * t, 8 + 60 * t * t); }), 16, { a: VIOLET, b: i % 2 ? TEAL : GREEN, shape: [0.6, 0.3] }); });
  const g = group(...pull); g.position.set(x, 6, z); fx.shine(g, T + 0.03, k => pull.forEach(m => m.show(Math.max(0, k * 1.5 - 0.55), Math.max(0.001, Math.min(1, k * 1.5)), 0.3 + 0.7 * k))); fx.wings(u, T + 0.02, k => 1.2 * k * k);
}
/** One shiver of the wings throws a sheet of glitter off both of them. It stays where it was shaken off while Kit flies on. */
function puff(fx, u, i) {
  const { glow } = fx, bits = glow.motes(Array.from({ length: 44 }, (_, j) => { const s = (j % 2 ? 1 : -1), far = R(50, 235), late = R(0, 0.12); return { p: V(s * far, R(190, 290) - 30 * i / 4, R(-70, 30)), v: V(s * R(10, 90), R(-250, -120), R(-120, -20)), size: R(18, 42), color: DUST[j % 5], from: late, to: R(0.65, 1) }; }), 1.2);
  const g = group(bits);
  g.position.set(u.pos.x, 0, u.pos.z); g.rotation.y = u.yaw; fx.shine(g, 0.85, k => bits.show(k));
}
/** The beat: gusts race out along the ground to the true edge of the push, a column of wind twists up under Kit, gold dust bursts off the wings. */
export function updraft(fx, u, radius) {
  const { glow } = fx, { x, z } = u.pos, T = 0.75;
  const gusts = Array.from({ length: 24 }, (_, i) => { const a = (i + 0.5) / 24 * TAU + R(-0.07, 0.07), far = radius * (i % 2 ? 1.3 : 1.05), bend = 0.16; return glow.ribbon([0, 0.25, 0.5, 0.75, 1].map(t => polar(a + bend * t, 60 + (far - 60) * t, 4 + 26 * t * t)), i % 2 ? 30 : 18, { a: [GREEN, TEAL, VIOLET][i % 3], b: [TEAL, VIOLET, PINK][i % 3], flat: true, shape: [0.4, 0.7], core: 0.5 }); });
  const wind = [0, 1, 2, 3].map(i => glow.ribbon(Array.from({ length: 30 }, (_, j) => { const t = j / 29; return polar(i / 4 * TAU + 4.6 * t, 125 - 70 * t, 8 + 270 * t); }), 24, { a: i % 2 ? TEAL : GREEN, b: VIOLET, shape: [0.6, 0.5] }));
  const shock = loop(glow, 1, 0.2, TEAL), second = loop(glow, 1, 0.1, GREEN), edge = loop(glow, radius, 14, VIOLET);
  const bits = glow.motes(Array.from({ length: 90 }, (_, i) => { const a = R(0, TAU), s = R(90, radius * 1.15); return { p: polar(a, R(20, 90), R(60, 170)), v: polar(a, s, R(-150, -30)), size: R(20, 46), color: DUST[i % 5], from: R(0, 0.12), to: R(0.6, 1) }; }));
  const g = group(...gusts, ...wind, shock, second, edge, bits), lamp = glow.light(GREEN); g.position.set(x, 6, z);
  fx.shine(g, T, k => {
    const left = (1 - k) ** 1.3, q = 50 + (radius - 50) * out(Math.min(1, k * 2.4)), s = 30 + (radius - 90) * out(Math.min(1, k * 1.7));
    gusts.forEach(m => m.show(Math.max(0, k * 1.6 - 0.45), Math.max(0.001, Math.min(1, 0.2 + k * 4.5)), left)); wind.forEach(m => m.show(Math.max(0, k * 1.7 - 0.6), Math.max(0.001, Math.min(1, k * 2.8)), left));
    shock.scale.set(q, 1, q); shock.show(-0.6, 1.01, left ** 1.4); second.scale.set(s, 1, s); second.show(-0.6, 1.01, left ** 1.8); edge.show(-0.6, 1.01, left * 0.7); bits.show(k); lamp(x, 80, z, 9 * (1 - k) ** 2);
  });
  fx.wings(u, 1.05, k => Math.max(1.3 * Math.max(0, 1 - k * 1.8) ** 1.4, k > 0.36 ? 0.55 * (1 - k) * (1 + Math.sin(k * 50)) : 0));   // bright on the beat, then flickering with the shiver
  let n = 0; fx.shine(new THREE.Group(), 0.9, k => { while (n < 5 && k * 0.9 >= 0.36 + n * 0.1) { if (u.clip?.name?.startsWith('updraft')) puff(fx, u, n); n++; } });   // a dive or an attack cuts the shake short
}
/** One cloud of dust, as wide as the area that slows. Glitter first falls from the wings, then keeps twinkling over the ground until the cloud thins out. */
export function patch(fx, f, stay) {
  const { glow } = fx, n = Math.round(f.r * f.r / 520) + 6, haze = glow.haze(f.r);
  const fall = Array.from({ length: Math.ceil(n * 0.6) }, (_, i) => ({ p: polar(R(0, TAU), f.r * Math.sqrt(Math.random()) * 0.9, R(90, 190)), v: V(R(-25, 25), R(-170, -80), R(-25, 25)), size: R(16, 34), color: DUST[i % 5], from: 0, to: R(0.25, 0.45) }));
  const twinkle = Array.from({ length: n }, (_, i) => { const at = R(0.08, 0.72); return { p: polar(R(0, TAU), f.r * Math.sqrt(Math.random()) * 0.95, R(4, 40)), v: V(R(-14, 14), R(4, 26), R(-14, 14)), size: R(16, 36), color: DUST[i % 5], from: at, to: at + R(0.2, 0.28) }; });
  const bits = glow.motes([...fall, ...twinkle], 2.8), g = group(haze, bits); g.position.set(f.pos.x, 4, f.pos.z);
  fx.shine(g, stay, k => { haze.show(Math.min(1, k * 9) * Math.min(1, (1 - k) * 5), k * stay); bits.show(k); });
}
/** Dust clinging to an enemy that stands in it. */
export function dusted(fx, target) {
  const { glow } = fx, bits = glow.motes(Array.from({ length: 9 }, (_, i) => ({ p: polar(R(0, TAU), R(20, target.radius + 14), R(60, 190)), v: V(0, R(-70, -25), 0), size: R(16, 32), color: DUST[i % 5], from: R(0, 0.3), to: R(0.7, 1) }))), g = group(bits);
  fx.shine(g, 0.7, k => { g.position.set(target.pos.x, target.height, target.pos.z); bits.show(k); });
}
