import * as THREE from 'three';

/** Basic attacks: light trails that follow the claws, and the cut where they land. Same colours and shapes as R, Q and E, but smaller and shorter, so spells stay the biggest thing on screen.
 *  Cosmetic only. With the glow switch off the same shapes are drawn without the glow. */
const TEAL = 0x12b4ff, GREEN = 0x1fe873, VIOLET = 0x7440ff, PINK = 0xff2aa6, HUES = [VIOLET, TEAL, GREEN, TEAL, PINK], TAU = Math.PI * 2, VIEW = new THREE.Vector3(0, Math.sin(56 * Math.PI / 180), Math.cos(56 * Math.PI / 180));
const V = (x, y, z) => new THREE.Vector3(x, y, z), R = (a, b) => a + Math.random() * (b - a), out = k => 1 - (1 - k) ** 3, clamp = k => Math.min(1, Math.max(0, k));
// one entry per clip: which side the claw comes from (-1 = Kit's right), sweep angles from straight ahead, height at the start and the end, colours
const SWINGS = {
  attack1: { s: -1, a: [1.75, -1.15], y: [150, 35], hue: [GREEN, TEAL] }, attack2: { s: 1, a: [1.75, -1.15], y: [25, 150], hue: [PINK, VIOLET] },
  attack_air1: { s: -1, a: [1.35, -0.8], y: [185, 5], hue: [GREEN, TEAL] }, attack_air2: { s: 1, a: [1.8, -1.3], y: [105, 70], hue: [PINK, VIOLET] },
};
const curve = (f, w, r, lift, n = 26) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, d = w.s * (w.a[0] + (w.a[1] - w.a[0]) * t), q = r * (1 + 0.2 * Math.max(0, Math.cos(d))); return V(Math.sin(f + d) * q, w.y[0] + (w.y[1] - w.y[0]) * t + lift, Math.cos(f + d) * q); });
// the heavy attack: both claws at once, from high and wide on each side, crossing in front
const CROSS = [{ s: -1, a: [1.55, -0.75], y: [215, 12], hue: [GREEN, TEAL] }, { s: 1, a: [1.55, -0.75], y: [215, 12], hue: [PINK, VIOLET] }];

/** Starts when the claw leaves its wind-up, `lead` seconds before the hit. The trail is halfway round when the hit lands. Gone at once if the attack is cancelled before that. */
export function swipe(fx, u, clip, lead) {
  const { glow } = fx, w = SWINGS[clip], f = u.yaw, start = u.atk.start, life = lead * 3.1; let ribbons;
  ribbons = (w ? [w] : CROSS).flatMap(q => [glow.ribbon(curve(f, q, 165, 0), w ? 105 : 90, { a: q.hue[0], b: q.hue[1], gain: 1.7, cover: 0.55, core: 0.08, shape: [0.9, 0.12] }), ...[126, 163, 200].map((r, i) => glow.ribbon(curve(f, q, r, (1 - i) * 9), [20, 30, 20][i], { a: q.hue[0], b: q.hue[1], core: 0.6, shape: [0.85, 0.1] }))]);
  const g = new THREE.Group(); g.add(...ribbons); const span = w ? 1.75 : 1.3;
  const e = fx.shine(g, life, k => {
    const t = k * life / lead; if (t < 1 && (u.atk.stage === 0 || u.atk.start !== start)) { g.visible = false; if (e) e.life = 0; return; }
    g.position.set(u.pos.x, u.hover ?? 0, u.pos.z); const h = clamp(t / span), tail = clamp((t - 0.75) / 2.1); ribbons.forEach((m, i) => { const late = (i % 4) * 0.02; m.show(Math.min(0.98, tail * (1 + late)), Math.max(0.001, h * h * (3 - 2 * h) * 0.5 + h * 0.5 - late * (1 - h)), clamp((3.1 - t) / 1.5) ** 1.2 * clamp(h * 5 - 0.3)); });
  });
  fx.wings(u, life, k => 0.7 * Math.sin(Math.PI * k));
}
/** The cut on the target: three slashes across it in the direction of the swing, flakes thrown the same way, one flash of light. Flying attacks add a violet ring for their magic damage. */
export function hit(fx, u, target, clip) {
  const { glow } = fx, w = SWINGS[clip], heavy = !w, air = /air/.test(clip), f = Math.atan2(target.pos.x - u.pos.x, target.pos.z - u.pos.z), left = V(Math.cos(f), 0, -Math.sin(f)), ahead = V(Math.sin(f), 0, Math.cos(f));
  const lines = (w ? [w] : CROSS).map(q => ({ hue: q.hue, d: left.clone().multiplyScalar(-q.s).add(V(0, w ? (w.y[1] - w.y[0]) / 150 : -0.95, 0)).addScaledVector(ahead, 0.15).normalize() })), dir = w ? lines[0].d : ahead.clone().add(V(0, 0.2, 0));
  const cuts = lines.flatMap(({ d, hue }) => { const side = V(0, 0, 0).crossVectors(d, VIEW).normalize(); return [-1, 0, 1].map(i => { const l = i === 0 ? 170 : 135, c = side.clone().multiplyScalar(i * (heavy ? 30 : 38)); return glow.ribbon([-1, -0.5, 0, 0.5, 1].map(t => c.clone().addScaledVector(d, t * l).addScaledVector(side, 24 * (1 - t * t))), i === 0 ? 38 : 26, { a: hue[0], b: hue[1], core: 0.7, gain: 2.5, shape: [0.5, 0.5] }); }); });
  const bits = glow.motes(Array.from({ length: heavy ? 38 : 24 }, (_, i) => { const p = R(150, 320); return { p: V(R(-20, 20), R(-20, 20), R(-20, 20)), v: V(dir.x * p + R(-75, 75), Math.max(-50, dir.y * p) + R(-10, 95), dir.z * p + R(-75, 75)), size: R(22, 50), color: HUES[i % 5], to: R(0.55, 1) }; }));
  const g = new THREE.Group(), y = 72 + (target.height ?? 0), floor = [], lamp = glow.light(w ? w.hue[0] : TEAL); g.add(...cuts, bits); g.position.set(target.pos.x, y, target.pos.z).addScaledVector(VIEW, 150);
  const loop = (r, width, a) => { const m = glow.ribbon(Array.from({ length: 41 }, (_, i) => V(Math.sin(i / 40 * TAU), 0, Math.cos(i / 40 * TAU))), width, { a, shape: [0.001, 0.001], flat: true, closed: true }); m.userData.r = r; floor.push(m); }; if (heavy) { loop(185, 0.2, TEAL); loop(125, 0.12, VIOLET); } else if (air) loop(125, 0.16, VIOLET);
  if (floor.length) { const h = new THREE.Group(); h.add(...floor); h.position.set(target.pos.x, 6, target.pos.z); fx.shine(h, 0.38, k => floor.forEach(m => { const r = 40 + (m.userData.r - 40) * out(k); m.scale.set(r, 1, r); m.show(-0.01, 1.01, (1 - k) ** 1.4); })); }
  const { x, z } = target.pos; fx.shine(g, 0.34, k => { const c = clamp(k * 3.4), q = clamp((k - 0.25) / 0.75); cuts.forEach(m => m.show(Math.min(0.98, q * 0.9), Math.max(0.001, out(c)), (1 - q) ** 1.3)); bits.show(k); lamp(x - Math.sin(f) * 60, y + 60, z - Math.cos(f) * 60, (heavy ? 5 : 3) * (1 - k) ** 2 * (k < 1 ? 1 : 0)); });
}
