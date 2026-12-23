import * as THREE from 'three';

/** R, Aerial Ace, with glow and light. Each function has a plain twin in fx.js that draws when the glow switch is off. Cosmetic only. */
const GREEN = 0x1fe873, TEAL = 0x12b4ff, VIOLET = 0x7440ff, PINK = 0xff2aa6, INKY = 0x06041c, HUES = [GREEN, TEAL, VIOLET, PINK], V = (x, y, z) => new THREE.Vector3(x, y, z), R = (a, b) => a + Math.random() * (b - a), out = k => 1 - (1 - k) ** 3, TAU = Math.PI * 2;
const circle = (n = 72) => Array.from({ length: n + 1 }, (_, i) => V(Math.cos(i / n * TAU), 0, Math.sin(i / n * TAU)));
const group = (...m) => { const g = new THREE.Group(); g.add(...m); return g; };

function ring(fx, at, r0, r1, a, life, width = 0.16) {
  const m = fx.glow.ribbon(circle(), width, { a, shape: [0.001, 0.001], flat: true, closed: true }); m.position.set(at.x, 6, at.z);
  fx.shine(m, life, k => { const r = r0 + (r1 - r0) * out(k); m.scale.set(r, 1, r); m.show(-0.01, 1.01, r1 > r0 ? 1 - k : 0.25 + 0.75 * k); });
}

export function brace(fx, u, T) {   // light is pulled in from all round and the wings catch fire
  const { glow } = fx, x = u.pos.x, z = u.pos.z, arms = [], bits = [];
  for (let i = 0; i < 9; i++) { const a0 = i / 9 * TAU; arms.push(glow.ribbon(Array.from({ length: 26 }, (_, j) => { const t = j / 25, r = 330 * (1 - t) ** 1.25 + 34, a = a0 + 1.5 * t; return V(Math.cos(a) * r, 14 + 100 * t * t, Math.sin(a) * r); }), 30, { a: HUES[i % 4], b: HUES[(i + 1) % 4] })); }
  for (let i = 0; i < 46; i++) { const a = R(0, TAU), r = R(170, 370), y = R(10, 150); bits.push({ p: V(Math.cos(a) * r, y, Math.sin(a) * r), v: V(-Math.cos(a) * r * 0.85, 110 - y, -Math.sin(a) * r * 0.85), size: R(21, 46), color: HUES[i % 4], from: R(0, 0.35), to: 1 }); }
  const motes = glow.motes(bits), g = group(...arms, motes), lamp = glow.light(TEAL); g.position.set(x, 0, z);
  fx.shine(g, T + 0.04, k => { arms.forEach((m, i) => { const h = Math.min(1, k * 1.25 + (i % 3) * 0.06); m.show(h - 0.62, h, Math.min(1, (1 - k) * 5)); }); motes.show(k); lamp(x, 190, z, 2.6 * k * k * (k < 1 ? 1 : 0)); });
  ring(fx, u.pos, 260, 60, TEAL, T); fx.wings(u, T + 0.05, k => 0.9 * k * k);
}

export function dash(fx, u, from, to, width, T) {
  const { glow } = fx, l = Math.max(1, Math.hypot(to.x - from.x, to.z - from.z)), yaw = Math.atan2(to.x - from.x, to.z - from.z), r = width * 0.75, life = T + 0.5, g = new THREE.Group();
  // The camera-facing side is worked out in world space, so points are placed there directly.
  const dx = (to.x - from.x) / l, dz = (to.z - from.z) / l, at = (side, y, d) => V(from.x + dx * d + dz * side, y, from.z + dz * d - dx * side), line = (n, f) => Array.from({ length: n + 1 }, (_, i) => f(i / n));
  const shade = glow.ribbon(line(12, t => at(0, 5, t * l)), width * 1.9, { a: INKY, gain: 0.5, core: 0, cover: 0.62, shape: [0.8, 0.3], flat: true });
  const trail = glow.ribbon(line(20, t => at(0, 88, t * l)), width * 0.72, { a: VIOLET, b: TEAL, gain: 1.7, core: 0.12, cover: 0.75, shape: [0.9, 0.35] });
  const wind = [[GREEN, TEAL], [PINK, VIOLET]].map(([a, b], s) => glow.ribbon(line(72, t => { const q = t * TAU * 1.25 + s * Math.PI; return at(Math.cos(q) * r, 100 + Math.sin(q) * r * 0.8, t * l); }), 62, { a, b, shape: [0.55, 0.16] }));
  const lines = Array.from({ length: 10 }, (_, i) => { const s = (i % 2 ? 1 : -1) * R(0.35, 1.15) * width, y = R(12, 170), d = R(-40, l * 0.45); return glow.ribbon([at(s, y, d), at(s, y, d + l * 0.25), at(s, y, d + l * 0.5)], R(5, 11), { a: HUES[i % 4], shape: [0.8, 0.4] }); });
  const edges = [-1, 1].map(s => glow.ribbon(line(12, t => at(s * width / 2, 7, t * l)), 16, { a: s < 0 ? GREEN : PINK, b: TEAL, shape: [0.5, 0.1], flat: true }));   // the true width of the hit area
  const booms = [0.12, 0.42, 0.74].map((d, i) => { const m = glow.ribbon(line(30, t => { const a = (t * 1.24 - 0.12) * Math.PI; return V(Math.cos(a) * dz, Math.sin(a), -Math.cos(a) * dx); }), 0.5, { a: [TEAL, VIOLET, PINK][i], shape: [0.7, 0.7] }); m.position.set(from.x + dx * l * d, 60, from.z + dz * l * d); m.at = d; return m; });
  const motes = glow.motes(Array.from({ length: 90 }, (_, i) => { const d = Math.random(), s = R(-1, 1) * width * 0.6, y = R(20, 170), t = d * T / life; return { p: at(s, y, d * l), v: V(dz * s * 1.3 + dx * 90, R(-30, 60), -dx * s * 1.3 + dz * 90), size: R(21, 52), color: HUES[i % 4], from: t, to: Math.min(1, t + R(0.35, 0.6)) }; }));
  const lamp = glow.light(TEAL), wake = glow.light(PINK); g.add(shade, trail, ...wind, ...lines, ...edges, ...booms, motes);
  fx.shine(g, life, k => {
    const t = k * life, head = Math.min(1, t / T), gone = Math.max(0, (t - T) / (life - T)), left = 1 - gone, tail = Math.max(head - 0.95, gone * 0.8);
    shade.show(0, Math.max(head * 1.12, 0.001), left); trail.show(tail, Math.max(0.001, head - 150 / l), left ** 1.5); wind.forEach(m => m.show(tail, Math.max(head, 0.001), left ** 1.2)); edges.forEach(m => m.show(0, Math.max(head * 1.05, 0.001), left ** 2));
    lines.forEach((m, i) => { const h = Math.min(1.4, t / T * 1.5 - (i % 5) * 0.09); m.show(h - 0.6, Math.max(h, 0.001), left); });
    for (const m of booms) { const q = Math.min(1, Math.max(0, (t - m.at * T) / 0.36)); m.visible = q > 0 && q < 1; m.scale.setScalar(70 + 170 * out(q)); m.show(0, 1, (1 - q) ** 1.3); }
    motes.show(k); const e = left * left; lamp(u.pos.x, 170 + u.height, u.pos.z, 2.2 * e); wake(from.x + dx * l * head * 0.45, 120, from.z + dz * l * head * 0.45, 4 * e);
  });
  fx.wings(u, life + 0.25, k => k < 0.4 ? 1 : ((1 - k) / 0.6) ** 1.5);
  ring(fx, from, 50, 250, VIOLET, 0.4, 0.12);
}

export function hit(fx, target, yaw) {   // a white cut across the target, thrown sparks and a pulse of light
  const { glow } = fx, x = target.pos.x, z = target.pos.z, y = 95 + target.height, a = yaw + 0.9;
  const cuts = [[a, 300, 34, TEAL], [a + 1.9, 190, 22, PINK]].map(([q, len, w, c]) => glow.ribbon([-1, 0, 1].map(s => V(Math.sin(q) * len / 2 * s, 26 * s, Math.cos(q) * len / 2 * s)), w, { a: c, gain: 3, core: 0.8, shape: [0.8, 0.8] }));
  const bits = glow.motes(Array.from({ length: 30 }, (_, i) => { const q = yaw + R(-1.15, 1.15), d = R(90, 290); return { p: V(0, 0, 0), v: V(Math.sin(q) * d, R(-60, 110), Math.cos(q) * d), size: R(21, 50), color: HUES[i % 4], to: R(0.6, 1) }; }), 4.5), g = group(...cuts, bits), lamp = glow.light(0xe6f6ff); g.position.set(x, y, z);
  fx.shine(g, 0.42, k => { const c = Math.min(1, k * 2.4); cuts.forEach(m => m.show(0.5 - 0.5 * out(c), 0.5 + 0.5 * out(c), 1 - c)); bits.show(k); lamp(x, y + 70, z, 6 * (1 - k) ** 3); });
}

export function end(fx, u) {   // the air-brake: a shell of light thrown forward and a ring on the ground
  const { glow } = fx, { x, z } = u.pos, f = u.yaw, y = 95 + u.height;
  const fans = [0, 1].map(i => glow.ribbon(Array.from({ length: 31 }, (_, j) => { const a = f + (j / 30 - 0.5) * 2.5; return V(Math.sin(a), 0, Math.cos(a)); }), 0.26, { a: [GREEN, PINK][i], b: [TEAL, VIOLET][i], shape: [0.7, 0.7], flat: true }));
  const bits = glow.motes(Array.from({ length: 40 }, (_, i) => { const a = f + R(-1.6, 1.6), d = R(110, 320); return { p: V(Math.sin(a) * 40, 0, Math.cos(a) * 40), v: V(Math.sin(a) * d, R(-70, 80), Math.cos(a) * d), size: R(21, 46), color: HUES[i % 4], to: R(0.6, 1) }; })), g = group(...fans, bits); g.position.set(x, y, z);
  fx.shine(g, 0.6, k => { fans.forEach((m, i) => { const q = Math.min(1, Math.max(0, k * 1.5 - i * 0.18)); m.scale.set(60 + 190 * out(q), 1, 60 + 190 * out(q)); m.show(0, 1, q > 0 ? (1 - q) ** 1.2 : 0); }); bits.show(k); });
  ring(fx, u.pos, 60, 260, TEAL, 0.45);
}
