import * as THREE from 'three';

/** The stone guardian's effects: where an attack will land (shown on the ground first, filling up until it does), and what it does to the ground. Also the small signals of a match: gold, a new level.
 *  One idea per moment and no screen shake, as everywhere in the game. */
const WARN = 0xff5a3c, HOT = 0xff8a3c, R = (a, b) => a + Math.random() * (b - a), out = k => 1 - (1 - k) ** 3;
const flat = (fx, geo, color, opacity) => { const m = new THREE.Mesh(geo, fx.mat(color, opacity)); m.renderOrder = 2; return m; };
const quad = (w, l) => new THREE.PlaneGeometry(w, l).rotateX(-Math.PI / 2).translate(0, 0, l / 2);
/** A jagged split in the ground from 0 to `l` along +z, widest near its start. */
function split(l, w, n = 14) {
  const p = [], idx = []; let x = 0; for (let i = 0; i <= n; i++) { const t = i / n, half = w * (1 - t) ** 0.6 * R(0.6, 1.2) * Math.min(1, t * 8 + 0.3); x += R(-1, 1) * w * 0.9; p.push(x - half, 0, t * l, x + half, 0, t * l); if (i < n) idx.push(2 * i, 2 * i + 2, 2 * i + 1, 2 * i + 1, 2 * i + 2, 2 * i + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(idx); return g;
}
const place = (o, at, dir, y = 6) => { o.position.set(at.x, y, at.z); if (dir) o.rotation.y = Math.atan2(dir.x, dir.z); return o; };
const warn = (fx, u, g, T, step) => { const e = fx.add(g, T + 0.12, k => step(Math.min(1, k * (T + 0.12) / T), k)); (u.warnings ??= new Set()).add(e); e.done = () => u.warnings.delete(e); return e; };

export function warnLine(fx, u, from, dir, length, width, T) {
  const g = place(new THREE.Group(), from, dir), rim = [-1, 1].map(s => { const m = flat(fx, quad(7, length), WARN, 0.8); m.position.x = s * width; g.add(m); return m; }), back = flat(fx, quad(width * 2, length), WARN, 0.12), fill = flat(fx, quad(width * 2, length), WARN, 0.26); back.position.y = -1; g.add(back, fill);
  warn(fx, u, g, T, k => { fill.scale.z = Math.max(0.01, k); fill.material.opacity = 0.16 + 0.24 * k; for (const m of rim) m.material.opacity = 0.45 + 0.45 * k; });
}
export function warnCircle(fx, u, r, T) {
  const g = place(new THREE.Group(), u.pos), rim = flat(fx, new THREE.RingGeometry(r - 9, r, 72).rotateX(-Math.PI / 2), WARN, 0.8), back = flat(fx, new THREE.CircleGeometry(r, 64).rotateX(-Math.PI / 2), WARN, 0.12), fill = flat(fx, new THREE.CircleGeometry(r, 64).rotateX(-Math.PI / 2), WARN, 0.28); back.position.y = -1; g.add(rim, back, fill);
  warn(fx, u, g, T, k => { fill.scale.set(Math.max(0.01, k), 1, Math.max(0.01, k)); fill.material.opacity = 0.16 + 0.26 * k; rim.material.opacity = 0.45 + 0.5 * k; });
}
export function warnOff(u) { for (const e of u.warnings ?? []) e.life = 0; }

/** Two layers of the same split: dark earth that stays a while, and heat that fades at once. */
function wound(fx, g, l, w, turn, grow, life) {
  const geo = split(l, w), dark = flat(fx, geo, 0x2a2018, 0.85), hot = flat(fx, geo, HOT, 0.9), n = geo.index.count; dark.rotation.y = hot.rotation.y = turn; hot.scale.x = 0.55; hot.position.y = 1; g.add(dark, hot);
  return t => { const k = Math.min(1, t / grow); geo.setDrawRange(0, Math.ceil(n / 6 * k) * 6); dark.material.opacity = 0.85 * Math.min(1, (life - t) / 0.6); hot.material.opacity = 0.9 * Math.max(0, 1 - Math.max(0, t - grow * 0.6) / 0.45); };
}
export function crack(fx, u, from, dir, length, width, T) {
  const g = place(new THREE.Group(), from, dir, 5), life = T + 1.3, run = wound(fx, g, length, width * 0.4, 0, T, life), side = [0.3, 0.55, 0.8].map((t, i) => { const h = new THREE.Group(); h.position.z = t * length; g.add(h); return [t * T, wound(fx, h, width * 1.15, 12, (i % 2 ? 1 : -1) * 0.95, 0.1, life - t * T)]; }); let next = 0; const L = fx.lane;
  fx.add(g, life, k => { const t = k * life; run(t); for (const [t0, f] of side) f(Math.max(0, t - t0)); while (next <= 1 && t >= next * T) { const d = next * length, x = from.x + dir.x * d, z = from.z + dir.z * d; L?.chips(x, 14, z, 5, 300, 13); L?.dust(x, z, width * 1.3, 4, 10, 26, 0.8); next += 0.125; } });
  L?.lights.flash(from.x + dir.x * 90, 40, from.z + dir.z * 90, 190, new THREE.Color(HOT), 0.9, 0.3, 1.5); L?.dust(from.x + dir.x * 80, from.z + dir.z * 80, 170, 10, 12, 34, 0.9);
}
export function quake(fx, u, r) {
  const g = place(new THREE.Group(), u.pos, null, 5), life = 1.9, arms = Array.from({ length: 7 }, (_, i) => wound(fx, g, r * R(0.75, 0.98), 24, i / 7 * 6.283 + R(-0.2, 0.2), 0.16, life)), { x, z } = u.pos, L = fx.lane; fx.add(g, life, k => arms.forEach(f => f(k * life)));
  fx.ring(u.pos, 60, r * 1.05, 0xffd9a0, 0.55); if (!L) return; L.lights.flash(x, 50, z, 420, new THREE.Color(HOT), 1, 0.4, 1.4); L.dust(x, z, r * 1.1, 26, 14, 58, 1.2); for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; L.chips(x + Math.sin(a) * r * 0.5, 16, z + Math.cos(a) * r * 0.5, 3, 420, 18); }
}
export function stoneHit(fx, u, t, big) { const L = fx.lane, dx = t.pos.x - u.pos.x, dz = t.pos.z - u.pos.z, l = Math.hypot(dx, dz) || 1, x = t.pos.x - dx / l * 40, z = t.pos.z - dz / l * 40, y = 85 + t.height; if (!L) return fx.spark(t, 0xffd9a0); L.chips(x, y, z, big ? 14 : 7, big ? 320 : 230, big ? 11 : 8, undefined, Math.atan2(dx, dz)); L.lights.flash(x, y, z, big ? 170 : 110, new THREE.Color(HOT), 0.9, 0.2, 1.5); L.dust(t.pos.x, t.pos.z, big ? 130 : 60, big ? 10 : 4, 8, big ? 30 : 18, 0.7); }
export function chargeDust(fx, u) { if (u.now < (u.dustAt ?? 0)) return; u.dustAt = u.now + 0.05; fx.lane?.dust(u.pos.x, u.pos.z, 70, 3, 8, 30, 0.7); fx.lane?.chips(u.pos.x, 10, u.pos.z, 1, 190, 8); }
/** Its defeat, over the body that breaks into its stones (`shatter` in guardian.js): splinters where the joints give, one heavy cloud when the stones hit the ground, and a last breath of dust when they are gone. No light, no feathers: it goes out, it does not burst. */
const DUSK = [0x4b4453, 0x7b7080, 0xa1969b, 0xc8bcb6].map(c => new THREE.Color(c)), FALL = { down: 0.5, gone: 3.9 };
export function fallen(fx, u) {
  const L = fx.lane, { x, z } = u.pos; if (!L) return fx.dust(u.pos, 220); const steps = [
    [0, () => { L.chips(x, 170, z, 12, 230, 9, DUSK); L.dust(x, z, 90, 6, 120, 26, 0.7); }],
    [FALL.down, () => { L.chips(x, 24, z, 22, 380, 13, DUSK); L.dust(x, z, 300, 30, 12, 52, 1.5); }],
    [FALL.gone, () => L.dust(x, z, 190, 22, 14, 46, 1.2)]]; const T = FALL.gone + 0.1;
  fx.add(new THREE.Group(), T, k => { while (steps.length && k * T >= steps[0][0]) steps.shift()[1](); });
}
/** The shield: a pane of pale light in six pieces that turns slowly round the statue. */
export function stoneSkin(fx, u, T) {
  const g = new THREE.Group(), m = fx.mat(0xffd9a0, 0.3); for (let i = 0; i < 6; i++) { const h = new THREE.Group(), p = new THREE.Mesh(new THREE.PlaneGeometry(78, 120), m); p.position.set(0, 78, 105); h.rotation.y = i / 6 * 6.283; h.add(p); g.add(h); }
  fx.add(g, T, k => { g.position.set(u.pos.x, u.height, u.pos.z); g.rotation.y = k * T * 0.9; const on = u.alive && u.shield > 0 ? 1 : 0; m.opacity = 0.3 * on * Math.min(1, k * T / 0.15, (1 - k) * T / 0.3); });
}
/** A signal on the ground: a blue arrow for "on my way", a yellow warning for "danger". */
export function ping(fx, kind, at) {
  const way = kind === 'way', m = fx.mat(way ? 0x7cc6ff : 0xffcf4a, 1), g = place(new THREE.Group(), at), sign = new THREE.Group(); g.add(sign);
  if (way) sign.add(new THREE.Mesh(new THREE.ConeGeometry(34, 74, 4).rotateX(Math.PI), m)); else sign.add(new THREE.Mesh(new THREE.ConeGeometry(17, 74, 6).rotateX(Math.PI).translate(0, 26, 0), m), new THREE.Mesh(new THREE.OctahedronGeometry(15).translate(0, -34, 0), m));
  fx.ring(at, 30, 150, way ? 0x7cc6ff : 0xffcf4a, 0.7); fx.add(g, 1.8, k => { sign.position.y = 90 + 60 * (1 - out(Math.min(1, k * 5))) + 8 * Math.sin(k * 14); if (way) sign.rotation.y = k * 5; m.opacity = Math.min(1, (1 - k) * 4); });
}
/** Three small stars that circle over a stunned champion's head for as long as it lasts. */
export function dazed(fx, u) {
  const g = new THREE.Group(), m = fx.mat(0xffe08a, 0.95), geo = new THREE.OctahedronGeometry(17, 0), top = (u.def.stats.radius ?? 65) + 150; for (let i = 0; i < 3; i++) { const s = new THREE.Mesh(geo, m), a = i / 3 * 6.283; s.position.set(Math.sin(a) * 70, 0, Math.cos(a) * 70); s.scale.y = 1.5; g.add(s); }
  let e; e = fx.add(g, 4, k => { g.position.set(u.pos.x, top + u.height, u.pos.z); g.rotation.y = k * 26; if (e && (!u.alive || u.now >= u.stunnedUntil)) e.life = 0; }); return e;
}
export function levelUp(fx, c) {
  if (c.team !== 'blue' && !c.world.visible(c, 'blue')) return; const g = new THREE.Group(), m = fx.mat(c.team === 'blue' ? 0xbff6ff : 0xffc9a0, 0.5), beam = new THREE.Mesh(new THREE.CylinderGeometry(92, 92, 330, 40, 1, true).translate(0, 165, 0), m); g.add(beam);
  m.onBeforeCompile = k => { k.vertexShader = k.vertexShader.replace('void main() {', 'varying float vUp; void main() { vUp = position.y / 330.0;'); k.fragmentShader = k.fragmentShader.replace('void main() {', 'varying float vUp; void main() {').replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.a *= pow(max(0.0, 1.0 - vUp), 1.6);'); };
  fx.add(g, 0.9, k => { g.position.set(c.pos.x, 4, c.pos.z); beam.scale.set(0.8 + 0.35 * out(k), 0.3 + 0.7 * out(k), 0.8 + 0.35 * out(k)); m.opacity = 0.55 * (1 - k) ** 1.3; }); fx.ring(c.pos, 40, 210, c.team === 'blue' ? 0xbff6ff : 0xffc9a0, 0.6); fx.label(c, `Level ${c.level}`);
}
