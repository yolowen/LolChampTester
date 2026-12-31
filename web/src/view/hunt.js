import * as THREE from 'three';

/** Q Mantle, E Feather Fan and the take-off ring, timed to the pass 8 clips. Cosmetic only.
 *  They use the glowing shapes from glow.js; with the glow switch off the same shapes are drawn without the glow. */
const HUES = [0x7440ff, 0x12b4ff, 0x1fe873, 0x12b4ff, 0xff2aa6], TEAL = 0x12b4ff, GREEN = 0x1fe873, VIOLET = 0x7440ff, PINK = 0xff2aa6, TAU = Math.PI * 2;
const V = (x, y, z) => new THREE.Vector3(x, y, z), R = (a, b) => a + Math.random() * (b - a), out = k => 1 - (1 - k) ** 3;
const arc = (from, to, r = 1, n = 40) => Array.from({ length: n + 1 }, (_, i) => { const a = from + (to - from) * i / n; return V(Math.sin(a) * r, 0, Math.cos(a) * r); });
const group = (...m) => { const g = new THREE.Group(); g.add(...m); return g; };
const loop = (glow, r, width, a) => glow.ribbon(arc(0, TAU, r, 48), width, { a, shape: [0.001, 0.001], flat: true, closed: true });

export function pounce(fx, u, from, to, T) {
  const { glow } = fx, d = V(to.x - from.x, 0, to.z - from.z), trails = [-1, 1].map((s, i) => { const side = V(d.z, 0, -d.x).normalize().multiplyScalar(s * 55); return glow.ribbon(Array.from({ length: 17 }, (_, j) => { const t = j / 16; return V(from.x, 30 + 110 * Math.sin(Math.PI * t), from.z).addScaledVector(d, t).add(side); }), 34, { a: [GREEN, PINK][i], b: TEAL }); });
  fx.wings(u, T + 0.02, k => 0.9 * k * k);
  if (d.length() > 20) fx.shine(group(...trails), T + 0.25, k => { const t = k * (T + 0.25) / T; trails.forEach(m => m.show(Math.max(0, t - 0.8), Math.min(1, Math.max(t, 0.001)), Math.min(1, (1 - k) * 2.5))); });
}
/** The wings whip forward: one broad arc from each side, meeting where the feathers leave. They travel with Kit. */
export function throwFan(fx, u) {
  const { glow } = fx, f = u.yaw, arms = [-1, 1].map((s, i) => glow.ribbon(arc(f + s * 2.0, f + s * 0.3, 185), 58, { a: [GREEN, PINK][i], b: VIOLET, flat: true, shape: [0.85, 0.15] })), inner = [-1, 1].map((s, i) => glow.ribbon(arc(f + s * 1.8, f + s * 0.4, 135), 20, { a: TEAL, flat: true, shape: [0.85, 0.2], core: 0.6 }));
  const bits = glow.motes(Array.from({ length: 26 }, (_, i) => { const a = f + R(-0.6, 0.6), r = R(60, 150), s = R(160, 330); return { p: V(Math.sin(a) * r, R(-20, 40), Math.cos(a) * r), v: V(Math.sin(a) * s, R(-50, 50), Math.cos(a) * s), size: R(18, 40), color: HUES[i % 5], from: 0.12, to: R(0.6, 1) }; }));
  const g = group(...arms, ...inner, bits), lamp = glow.light(TEAL);
  fx.shine(g, 0.42, k => { g.position.set(u.pos.x, 80 + (u.hover ?? 0), u.pos.z); const h = Math.min(1, Math.max(0.001, (k - 0.08) * 3.4)), left = (1 - k) ** 1.2; [...arms, ...inner].forEach(m => m.show(Math.max(0, k * 1.5 - 0.5), h, left)); bits.show(k); lamp(u.pos.x + Math.sin(f) * 90, 130, u.pos.z + Math.cos(f) * 90, 3.2 * Math.sin(Math.PI * Math.min(1, k * 1.6 + 0.1)) * (k < 0.56 ? 1 : 0)); });
  fx.wings(u, 0.45, k => 1.1 * (1 - k) ** 1.2);
}
/** Take-off: the down-stroke throws a ring of light outward and streaks fly up. */
export function launch(fx, u) {
  const { glow } = fx, ring = loop(glow, 1, 0.17, TEAL), second = loop(glow, 1, 0.08, GREEN), up = Array.from({ length: 9 }, (_, i) => { const a = i / 9 * TAU + R(-0.2, 0.2), r = R(60, 120); return glow.ribbon([0, 0.5, 1].map(t => V(Math.sin(a) * r * (1 + 0.3 * t), 190 * t, Math.cos(a) * r * (1 + 0.3 * t))), 13, { a: HUES[i % 5], shape: [0.7, 0.5] }); });
  const g = group(ring, second, ...up), lamp = glow.light(TEAL), { x, z } = u.pos; g.position.set(x, 6, z);
  fx.shine(g, 0.6, k => { const e = out(k), r = 60 + 210 * e, s = 40 + 150 * e; ring.scale.set(r, 1, r); second.scale.set(s, 1, s); ring.show(-1, 1.01, (1 - k) ** 1.2); second.show(-1, 1.01, (1 - k) ** 1.6); up.forEach(m => m.show(Math.max(0, k * 1.7 - 0.6), Math.max(0.001, Math.min(1, k * 2.4)), 1 - k)); lamp(x, 90, z, 3 * (1 - k) ** 2); });
  fx.wings(u, 0.5, k => 0.8 * (1 - k) ** 1.4);
}
/** Breaking free (the passive's take-off, timed to Anim._soar): the ground lets go in one wide ring and wind winds up after Kit; at the top, `SNAP` later, two great wings of light open behind its own and drift apart. */
const SNAP = 0.26;
export function soar(fx, u) {
  const { glow } = fx, { x, z } = u.pos, T = 0.55, shock = loop(glow, 1, 0.16, TEAL), rays = Array.from({ length: 10 }, (_, i) => { const a = (i + 0.5) / 10 * TAU + R(-0.1, 0.1), l = i % 2 ? 320 : 250; return glow.ribbon([0, 0.5, 1].map(t => V(Math.sin(a) * (60 + (l - 60) * t), 3, Math.cos(a) * (60 + (l - 60) * t))), i % 2 ? 30 : 18, { a: TEAL, flat: true, shape: [0.3, 0.75], core: 0.5 }); });
  const wind = [0, 1, 2].map(i => glow.ribbon(Array.from({ length: 40 }, (_, j) => { const t = j / 39; return V(Math.sin(i / 3 * TAU + 6.5 * t) * (150 - 90 * t), 10 + 330 * t, Math.cos(i / 3 * TAU + 6.5 * t) * (150 - 90 * t)); }), 34, { a: [GREEN, TEAL, VIOLET][i], b: TEAL, shape: [0.6, 0.4] }));
  const g = group(shock, ...rays, ...wind), lamp = glow.light(TEAL); g.position.set(x, 6, z);
  fx.shine(g, T, k => { const e = out(Math.min(1, k * 1.5)), r = 50 + 290 * e, left = (1 - k) ** 1.3; shock.scale.set(r, 1, r); shock.show(-1, 1.01, left); rays.forEach(m => m.show(Math.max(0, k * 1.6 - 0.4), Math.max(0.001, Math.min(1, 0.2 + k * 4)), left)); wind.forEach(m => m.show(Math.max(0, k * 1.9 - 0.55), Math.max(0.001, Math.min(1, k * 2.6)), Math.min(1, left * 1.4))); lamp(x, 110, z, 7 * (1 - k) ** 2); });
  fx.wings(u, 1.25, k => { const t = k * 1.25; return t < SNAP ? 0.9 * t / SNAP : 1.4 * Math.max(0, 1 - (t - SNAP) / 0.95) ** 1.4; });
  // the wings of light: four long feathers a side, opening like a fan from the shoulders
  const plumes = [-1, 1].flatMap(s => [0, 1, 2, 3].map(i => { const a = 1.05 - 0.4 * i, l = [270, 350, 340, 250][i]; return { s, i, m: glow.ribbon(Array.from({ length: 21 }, (_, j) => { const t = j / 20, b = a - 0.25 + 0.6 * t * t; return V(s * Math.cos(b) * l * t, 50 * Math.sin(Math.PI * t * 0.7) + 40 * t, Math.sin(b) * l * t); }), [120, 140, 130, 105][i], { a: GREEN, b: [VIOLET, 0xb04cff, 0xd23cd0, 0xd23cd0][i], flat: true, shape: [0.75, 0.3], core: 0.1, gain: 1.5, cover: 0.75 }) }; }));
  const bits = glow.motes(Array.from({ length: 16 }, (_, i) => { const s = i % 2 ? 1 : -1, d = R(80, 300); return { p: V(s * d, R(20, 70), R(-60, 160)), v: V(s * R(20, 90), R(-190, -90), R(-30, 50)), size: R(20, 40), color: HUES[i % 5], from: R(0, 0.15), to: R(0.65, 1) }; }), 1.6), fan = group(...plumes.map(p => p.m), bits), life = SNAP + 0.75;
  fx.shine(fan, life, k => { const t = k * life - SNAP; fan.visible = t >= 0 && u.alive; if (t < 0) return; const q = t / 0.75, open = out(Math.min(1, t / 0.13)), left = (1 - q) ** 1.5; fan.position.set(u.pos.x, 150 + (u.hover ?? 0) + 60 * (1 - q), u.pos.z); fan.rotation.y = (u.viewYaw ?? u.yaw) + Math.PI;
    for (const { s, i, m } of plumes) { m.rotation.y = s * (1 - open) * (0.9 + 0.25 * i); m.scale.setScalar(0.35 + 0.65 * open + 0.12 * q); m.show(Math.max(0, q * 1.3 - 0.45), Math.max(0.001, open * 1.01), left); } bits.show(q); });
}
export function mantle(fx, u, radius) {   // the wings close like a tent: two arcs sweep forward and meet, at the true size of the hit area
  const { glow } = fx, f = u.yaw, arms = [-1, 1].map((s, i) => glow.ribbon(arc(f + s * 2.9, f, radius - 20), 66, { a: [GREEN, PINK][i], b: TEAL, flat: true, shape: [0.8, 0.12] }));
  // light rakes out from under the wings in every direction and runs past their tips
  const rakes = Array.from({ length: 20 }, (_, i) => { const a = f + (i + 0.5) / 20 * TAU + R(-0.06, 0.06), l = i % 2 ? 1 : 0.8; return glow.ribbon([0, 0.5, 1].map(t => V(Math.sin(a) * (70 + (radius * 1.22 * l - 70) * t), 3, Math.cos(a) * (70 + (radius * 1.22 * l - 70) * t))), i % 2 ? 26 : 16, { a: HUES[i % 5], flat: true, shape: [0.35, 0.75], core: 0.55 }); }), shock = loop(glow, 1, 0.2, VIOLET);
  const edge = loop(glow, radius, 15, TEAL), bits = glow.motes(Array.from({ length: 46 }, (_, i) => { const a = R(0, TAU), r = R(30, 90); return { p: V(Math.sin(a) * r, 15, Math.cos(a) * r), v: V(Math.sin(a) * R(130, 270), R(20, 150), Math.cos(a) * R(130, 270)), size: R(22, 50), color: HUES[i % 5], to: R(0.6, 1) }; }));
  const g = group(...arms, ...rakes, shock, edge, bits), lamp = glow.light(TEAL), { x, z } = u.pos; g.position.set(x, 6, z);
  fx.shine(g, 0.6, k => { const h = Math.min(1, 0.35 + k * 5), left = (1 - k) ** 1.3; arms.forEach(m => m.show(Math.max(0, k * 1.2 - 0.25), Math.max(h, 0.001), left)); rakes.forEach(m => m.show(Math.max(0, k * 1.3 - 0.35), Math.max(0.001, Math.min(1, 0.3 + k * 5)), left)); const q = 60 + (radius - 40) * out(Math.min(1, k * 1.8)); shock.scale.set(q, 1, q); shock.show(-1, 1.01, left ** 1.6); edge.show(-1, 1.01, left * 0.8); bits.show(k); lamp(x, 70, z, 8 * (1 - k) ** 2); });
  fx.wings(u, 0.55, k => (1 - k) ** 1.5);
}
export function pinned(fx, target, seconds) {
  const { glow } = fx, ring = loop(glow, target.radius + 26, 13, PINK), spikes = [0, 1, 2, 3].map(i => { const a = i / 4 * TAU + 0.78, r = target.radius + 40; return glow.ribbon([V(Math.sin(a) * r, 95, Math.cos(a) * r), V(Math.sin(a) * r * 0.8, 40, Math.cos(a) * r * 0.8), V(Math.sin(a) * r * 0.55, 0, Math.cos(a) * r * 0.55)], 22, { a: PINK, core: 0.6, shape: [0.6, 0.4] }); }), g = group(ring, ...spikes);
  fx.shine(g, seconds, k => { g.position.set(target.pos.x, 7, target.pos.z); const e = k > 0.8 ? (1 - k) / 0.2 : 1; ring.show(-1, 1.01, e); spikes.forEach(m => m.show(0, Math.max(0.001, Math.min(1, k * 7)), e)); });
}

/** One feather, from the throw until it is collected or fades. `f` is the rules object: pos, dir, state ('fly', 'stuck', 'gone'), until. */
export function feather(fx, f, i, now) {
  const { glow } = fx, a = HUES[i % 5], dart = glow.ribbon([V(0, 0, -75), V(0, 0, 0), V(0, 0, 60)], 50, { a, flat: true, shape: [0.7, 0.45], core: 0.7 }), tail = glow.ribbon([V(0, 0, -230), V(0, 0, -130), V(0, 0, -40)], 20, { a, flat: true, shape: [1, 0.3] });
  const lean = V(-f.line.x * 55, 0, -f.line.z * 55), quill = glow.ribbon(Array.from({ length: 13 }, (_, j) => { const t = j / 12; return lean.clone().multiplyScalar(t * t).add(V(0, 165 * t, 0)); }), 54, { a, shape: [0.55, 0.4], core: 0.75, gain: 2.5 }), ring = loop(glow, 44, 9, a), pop = loop(glow, 1, 0.16, a);
  const fly = group(dart, tail), stuck = group(quill, ring, pop), g = group(fly, stuck); stuck.position.y = 5; let landed = 0;
  const e = fx.shine(g, 1e9, () => {
    if (f.state === 'gone') { e.life = 0; return; } const t = now(); g.position.set(f.pos.x, 0, f.pos.z); fly.visible = f.state === 'fly' && t >= f.leaves; stuck.visible = f.state === 'stuck'; if (f.state === 'fly') { fly.rotation.y = Math.atan2(f.dir.x, f.dir.z); fly.position.y = 75 + (f.high ?? 0); return; } landed ||= t;
    const age = t - landed, left = f.until - t, blink = left < 1.2 ? 0.45 + 0.55 * Math.abs(Math.cos(left * 9)) : 1, grow = Math.min(1, age * 9); quill.scale.setScalar(0.3 + 0.7 * out(grow)); quill.show(0, 1, blink); ring.show(-1, 1.01, blink * (0.65 + 0.2 * Math.sin(age * 4)));
    const q = Math.min(1, age / 0.35); pop.visible = q < 1; pop.scale.set(30 + 90 * out(q), 1, 30 + 90 * out(q)); pop.show(-1, 1.01, 1 - q);
  });
}
export function collect(fx, u, from, i) {   // the feather turns into light and flies to Kit
  const { glow } = fx, color = HUES[i % 5], bits = glow.motes(Array.from({ length: 9 }, () => ({ p: V(R(-26, 26), R(-26, 26), R(-26, 26)), v: V(0, 0, 0), size: R(26, 50), color, from: -0.3, to: 1.25 }))), ring = loop(glow, 1, 0.14, color), g = group(bits), h = group(ring), start = { ...from };
  fx.shine(g, 0.2, k => { const e = k * k; g.position.set(start.x + (u.pos.x - start.x) * e, 90 + (u.hover ?? 0) * e, start.z + (u.pos.z - start.z) * e); bits.show(k); });
  fx.shine(h, 0.5, k => { const q = Math.max(0, (k - 0.35) / 0.65); h.position.set(u.pos.x, 60 + (u.hover ?? 0), u.pos.z); ring.visible = q > 0; ring.scale.setScalar(110 - 40 * out(q)); ring.show(-1, 1.01, 1 - q); });
}
