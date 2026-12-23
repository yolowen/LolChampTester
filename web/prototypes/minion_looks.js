// Three minion families to choose from (looks only, no rules). Sheet: review/minion_looks.jpg. Made in code; faces +z; sizes in game units (Kit stands about 150 high).
import * as THREE from 'three';
import { noise } from '../src/maps/garden.js';
import { C, M, Shape, V, lerpC } from '../src/view/shape.js';

const TEAM = { ally: { main: C(0x1f7fe0), light: C(0x7fd0ff), dark: C(0x123f86) }, enemy: { main: C(0xd01028), light: C(0xff5a5c), dark: C(0x5a0820) } };
const HALF = Math.PI / 2, ball = (d = 2) => new THREE.IcosahedronGeometry(1, d), cyl = (a, b, h, n = 10) => new THREE.CylinderGeometry(a, b, h, n), box = (x, y, z) => new THREE.BoxGeometry(x, y, z), cone = (r, h, n = 8) => new THREE.ConeGeometry(r, h, n), gem = () => new THREE.OctahedronGeometry(1);
/** Darker below, lighter above, with a little mottling: the painted look. */
const paint = (lo, hi, y0, y1, rough = 0.25) => { lo = C(lo); hi = C(hi); return v => lerpC(lo, hi, (v.y - y0) / (y1 - y0) + (noise(v.x / 7 + 40, v.y / 7 + v.z / 9 + 40) - 0.5) * rough * 2); };
const team = (t, y0, y1) => paint(t.dark, t.light, y0 - (y1 - y0) * 0.1, y1 + (y1 - y0) * 0.45, 0.08);
const both = f => [-1, 1].forEach(f), limb = (s, pts, r, c, o) => s.sweep(pts.map(p => V(...p)), r, c, { sides: 6, n: 6, ...o });
/** A cape, leaf or shell: a curved sheet from the shoulders down. */
const sheet = (s, w0, w1, h, y, z, back, c, folds = 0) => { const n = 8, m = 6, P = (i, j) => { const u = i / n * 2 - 1, v = j / m, w = w0 + (w1 - w0) * v; return V(u * w, y - h * v + Math.abs(u) * 4 * v, z - back * v * (1.2 - v * 0.2) + u * u * w * 0.55 + Math.sin(u * 9) * folds * v); }; for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = P(i, j), b = P(i + 1, j), d = P(i, j + 1), e = P(i + 1, j + 1); s.tri(a, d, b, c(a), c(d), c(b)); s.tri(b, d, e, c(b), c(d), c(e)); } };

const STONE = (y0, y1) => { const p = paint(0x6f6a5e, 0xe2dac4, y0, y1, 0.35), moss = C(0x5f8a3e); return (v, n) => lerpC(p(v), moss, n ? (n.y - 0.6) * 2 * (noise(v.x / 12 + 9, v.z / 12 + 9) > 0.55) : 0); }, GOLD = (y0, y1) => paint(0x8a5a18, 0xf2c860, y0, y1, 0.1);
export const LOOKS = {
  guard: { name: 'Temple Guard', build: {
    melee(s, t) {
      const st = STONE(0, 105); both(k => { s.add(box(17, 20, 24), st, M(k * 14, 10, 2)); s.add(cyl(9, 11, 20, 6), st, M(k * 13, 28, 0)); });
      s.add(cyl(27, 19, 38, 6), st, M(0, 55, 0, 1, 1, 0.8)); s.add(cyl(22, 22, 9, 6), GOLD(34, 48), M(0, 40, 0, 1, 1, 0.85)); s.add(box(18, 24, 5), team(t, 18, 42), M(0, 29, 17));
      both(k => { s.add(ball(1), st, M(k * 31, 72, 0, 15, 13, 15)); limb(s, [[k * 33, 68, 0], [k * 38, 54, 6], [k * 34, 46, 20]], [8, 7, 8], st); });
      s.add(cyl(17, 15, 24, 8), st, M(0, 88, 3)); s.add(new THREE.SphereGeometry(18, 10, 5, 0, 6.283, 0, HALF), GOLD(94, 112), M(0, 96, 3)); s.add(box(26, 6, 6), () => t.light.clone().multiplyScalar(1.25), M(0, 90, 18)); s.add(box(5, 22, 6), st, M(0, 84, 21));
      const crest = team(t, 98, 130); for (let i = 0; i < 6; i++) s.add(box(6, 22 - Math.abs(i - 2) * 2.5, 9), crest, M(0, 118 - i * i * 1.3, 17 - i * 9, 1, 1, 1, 0, -0.25 - i * 0.16));
      s.add(cyl(26, 26, 7, 12), st, M(-40, 52, 26, 1, 1, 1, 0, HALF, 0.25)); s.add(cyl(20, 20, 9, 12), team(t, 30, 74), M(-40, 52, 27, 1, 1, 1, 0, HALF, 0.25)); s.add(ball(1), GOLD(44, 60), M(-41, 52, 33, 7));
      limb(s, [[36, 34, 24], [36, 60, 22], [37, 96, 20]], [4, 4, 4], paint(0x4a3018, 0x8a6238, 30, 100)); s.add(box(20, 20, 36), st, M(37, 100, 20));
      sheet(s, 20, 28, 56, 76, -16, 12, team(t, 18, 80), 3);
    },
    caster(s, t) {
      const st = STONE(8, 112), robe = team(t, 6, 78); s.add(cyl(15, 32, 62, 10), robe, M(0, 40, 0)); s.add(cyl(33, 33, 6, 10), GOLD(4, 16), M(0, 10, 0)); s.add(cyl(23, 16, 18, 8), st, M(0, 76, 0));
      s.add(cone(25, 46, 8), robe, M(0, 104, -4, 1, 1, 1, 0, -0.2)); s.add(ball(1), paint(0x17202c, 0x2a3644, 80, 100), M(0, 90, 8, 15, 15, 12)); both(k => s.add(ball(0), () => t.light.clone().multiplyScalar(1.3), M(k * 6, 92, 19, 3.4)));
      both(k => { limb(s, [[k * 20, 78, 0], [k * 30, 64, 10], [k * 20, 60, 28]], [8, 7, 6], st); });
      limb(s, [[28, 14, 26], [28, 70, 26], [28, 124, 24]], [3.4, 3.4, 3.4], GOLD(10, 130)); s.add(gem(), () => t.light.clone().multiplyScalar(1.2), M(28, 142, 24, 10, 18, 10)); s.add(new THREE.TorusGeometry(15, 3, 5, 14, 4.4), GOLD(124, 160), M(28, 140, 24, 1, 1, 1, 0, 0, -0.63));
      for (let i = 0; i < 4; i++) { const a = i * 1.571 + 0.5; s.add(ball(0), st, M(Math.cos(a) * 42, 34 + (i % 2) * 12, Math.sin(a) * 42, 8)); }
    },
    siege(s, t) {
      const st = STONE(0, 130); both(k => both(q => { s.add(cyl(17, 20, 34, 7), st, M(k * 42, 18, q * 40)); s.add(ball(1), st, M(k * 40, 40, q * 36, 22, 20, 22)); }));
      s.add(new THREE.SphereGeometry(62, 9, 5, 0, 6.283, 0, HALF * 1.1), (v, n) => (n && Math.abs(Math.sin(Math.atan2(v.z, v.x) * 4.5)) < 0.3 ? STONE(20, 140)(v, n) : team(t, 40, 110)(v)), M(0, 44, -4, 1, 1.05, 1.15)); s.add(cyl(68, 64, 14, 9), GOLD(30, 60), M(0, 46, -4, 1, 1, 1.12));
      s.add(ball(1), st, M(0, 58, 84, 25, 23, 30)); both(k => s.add(ball(0), () => t.light.clone().multiplyScalar(1.3), M(k * 14, 66, 106, 5))); s.add(cone(9, 26, 5), GOLD(60, 100), M(0, 80, 104, 1, 1, 1, 0, 0.7));
      s.add(cyl(21, 28, 66, 9), st, M(0, 118, 14, 1, 1, 1, 0, 0.95)); s.add(cyl(27, 27, 12, 9), GOLD(120, 160), M(0, 136, 40, 1, 1, 1, 0, 0.95)); s.add(cyl(18, 18, 4, 9), () => t.light.clone().multiplyScalar(1.2), M(0, 140, 46, 1, 1, 1, 0, 0.95));
    } } },
  sprout: { name: 'Sproutlings', build: {
    melee(s, t) {
      const nut = paint(0x6b3f1a, 0xd99a4e, 14, 80, 0.12), bark = paint(0x3c2816, 0x7a5630, 0, 40), leaf = paint(0x2c6a2a, 0x9ad455, 10, 100, 0.15);
      both(k => { limb(s, [[k * 12, 30, 0], [k * 16, 16, 4], [k * 14, 3, 2]], [7, 5, 6], bark); s.add(ball(1), bark, M(k * 15, 5, 8, 9, 6, 14), true); });
      s.add(ball(3), nut, M(0, 54, 0, 30, 36, 27), true); const cap = team(t, 66, 108); s.add(new THREE.SphereGeometry(37, 14, 7, 0, 6.283, 0, HALF), (v, n) => cap(v).multiplyScalar(0.84 + 0.3 * (Math.sin(v.x * 0.55) * Math.sin(v.z * 0.55 + v.y * 0.4) > 0)), M(0, 70, 0, 1, 0.92, 0.95), true); s.add(cyl(37, 34, 8, 14), cap, M(0, 69, 0, 1, 1, 0.95)); limb(s, [[0, 102, 0], [3, 114, -3], [10, 124, -8]], [6, 4, 3], bark);
      both(k => { s.add(ball(1), () => C(0x1a120c), M(k * 11, 56, 24, 5.5, 8, 4), true); s.add(ball(0), () => C(0xffffff), M(k * 11 + 2, 60, 27.5, 2)); });
      both(k => limb(s, [[k * 27, 56, 2], [k * 38, 48, 10], [k * 36, 44, 24]], [5, 4.5, 6], bark));
      limb(s, [[36, 10, 26], [36, 60, 24], [37, 104, 22]], [3, 3, 3], bark); s.add(cone(9, 34, 4), paint(0xb8c890, 0xf6ffe0, 100, 136), M(37, 120, 21)); both(k => s.add(ball(1), leaf, M(37 + k * 9, 100, 22, 10, 3, 5, 0, 0, k * 0.5), true));
      s.add(new THREE.SphereGeometry(27, 10, 5, 0, 6.283, 0, 1.1), leaf, M(-39, 48, 20, 1.1, 1.2, 1, 0, 1.45, 0), true); s.add(ball(1), team(t, 40, 56), M(-39, 48, 46, 8, 8, 5), true);
      for (let i = 0; i < 5; i++) { const a = Math.PI * (1.1 + i * 0.2); limb(s, [[Math.cos(a) * 20, 70, Math.sin(a) * 18], [Math.cos(a) * 34, 48, Math.sin(a) * 32], [Math.cos(a) * 36, 22, Math.sin(a) * 38]], [6, 13, 2], leaf, { flat: 0.25 }); }
    },
    caster(s, t) {
      const stem = paint(0xb89a78, 0xfff2dc, 6, 80, 0.08), leaf = paint(0x24582a, 0x86c850, 4, 60, 0.15), cap = team(t, 78, 128);
      s.add(cyl(13, 20, 70, 12), stem, M(0, 40, 0), true); for (let i = 0; i < 9; i++) { const a = i * 0.698; limb(s, [[Math.cos(a) * 14, 56, Math.sin(a) * 14], [Math.cos(a) * 26, 32, Math.sin(a) * 26], [Math.cos(a) * 31, 5, Math.sin(a) * 31]], [5, 12, 2], leaf, { flat: 0.3 }); }
      s.add(new THREE.SphereGeometry(42, 18, 8, 0, 6.283, 0, HALF), cap, M(0, 82, -3, 1, 1.05, 1, 0, -0.16), true); s.add(new THREE.CylinderGeometry(41, 16, 12, 18), paint(0xc8a880, 0xfff0d8, 68, 86), M(0, 77, -3, 1, 1, 1, 0, -0.16)); for (const [a, e, r] of [[0.4, 0.5, 9], [1.7, 0.75, 7], [2.7, 0.35, 8], [3.9, 0.7, 10], [5.1, 0.45, 7], [5.9, 0.95, 6], [2.2, 1.15, 7]]) s.add(ball(1), () => C(0xfff6e4), M(Math.cos(a) * Math.cos(e) * 40, 82 + Math.sin(e) * 43 + Math.sin(a) * Math.cos(e) * 6, -3 + Math.sin(a) * Math.cos(e) * 40 - Math.sin(e) * 6, r, r * 0.5, r, 0, Math.sin(a) * (1.5 - e), -Math.cos(a) * (1.5 - e)), true);
      both(k => { s.add(ball(1), () => C(0x1a120c), M(k * 7, 62, 13, 4, 6, 4), true); limb(s, [[k * 14, 54, 2], [k * 26, 46, 14], [k * 22, 48, 27]], [5, 4, 5], stem); });
      limb(s, [[24, 6, 30], [25, 60, 30], [30, 112, 34], [46, 128, 36], [56, 112, 36], [46, 102, 36]], [3.5, 3.5, 3.2, 2.8, 2.4, 1.6], paint(0x3f6a2a, 0xa4d860, 0, 130), { n: 16 }); s.add(ball(1), () => t.light.clone().multiplyScalar(1.25), M(45, 113, 36, 9), true);
    },
    siege(s, t) {
      const gourd = paint(0x7a4412, 0xf0a840, 20, 120, 0.08), root = paint(0x3c2816, 0x86603a, 0, 50), leaf = paint(0x24582a, 0x8ed052, 60, 140, 0.15), pet = team(t, 90, 150);
      for (let i = 0; i < 6; i++) { const a = i * 1.047 + 0.52; limb(s, [[Math.cos(a) * 34, 44, Math.sin(a) * 34], [Math.cos(a) * 68, 40, Math.sin(a) * 68], [Math.cos(a) * 78, 4, Math.sin(a) * 78]], [15, 11, 7], root); }
      for (let i = 0; i < 9; i++) { const a = i * 0.698; s.add(ball(2), gourd, M(Math.cos(a) * 30, 68, Math.sin(a) * 30, 32, 44, 32), true); } both(k => { s.add(ball(1), () => C(0x1a120c), M(k * 24, 64, 57, 9, 11, 6), true); s.add(ball(0), () => C(0xffffff), M(k * 24 + 3, 69, 63, 3)); });
      limb(s, [[0, 100, -6], [0, 124, -2], [0, 142, 12], [0, 158, 28]], [18, 17, 18, 24], paint(0x2f6a2c, 0x9ad455, 96, 150), { sides: 9 }); for (let i = 0; i < 7; i++) { const a = i * 0.8976, c = Math.cos(a), q = Math.sin(a); const P = (r, d) => [c * r, 156 + q * r * 0.6 + d * 0.8, 26 - q * r * 0.8 + d * 0.6]; limb(s, [P(12, -4), P(36, 16), P(62, 14)], [11, 21, 3], v => lerpC(t.main, t.light, Math.hypot(v.x, v.y - 160, v.z - 30) / 75), { flat: 0.25 }); } s.add(ball(1), () => t.light.clone().multiplyScalar(1.2), M(0, 164, 33, 17, 13, 17), true);
      for (let i = 0; i < 5; i++) { const a = i * 1.257 + 0.9; limb(s, [[Math.cos(a) * 8, 108, Math.sin(a) * 8 - 6], [Math.cos(a) * 42, 116, Math.sin(a) * 42 - 6], [Math.cos(a) * 74, 86, Math.sin(a) * 74 - 6]], [6, 19, 2], leaf, { flat: 0.22 }); }
    } } },
  beetle: { name: 'Beetle Legion', build: {
    melee(s, t) {
      const skin = paint(0x1c1a2c, 0x565078, 0, 100, 0.08), br = GOLD(0, 120), shell = team(t, 14, 84);
      both(k => { limb(s, [[k * 11, 34, -2], [k * 22, 20, 6], [k * 17, 3, 2]], [7, 5.5, 5], skin); s.add(ball(1), br, M(k * 18, 5, 8, 8, 5, 13), true); limb(s, [[k * 16, 48, 6], [k * 30, 40, 14], [k * 24, 30, 24]], [4, 3.6, 3], skin); });
      s.add(ball(2), skin, M(0, 48, 0, 21, 27, 19), true); for (let i = 0; i < 3; i++) s.add(new THREE.TorusGeometry(17 - i * 1.5, 4, 6, 14, Math.PI), br, M(0, 58 - i * 12, 4, 1, 0.7, 1, 0, HALF), true);
      both(k => { s.add(new THREE.SphereGeometry(30, 12, 8, 0, 6.283, 0, HALF), shell, M(k * 13, 46, -10, 0.72, 0.62, 1.32, k * 0.12, -HALF, 0), true); });
      both(k => limb(s, [[k * 24, 68, 2], [k * 38, 58, 10], [k * 34, 52, 26]], [8, 6, 6], skin)); both(k => s.add(ball(2), shell, M(k * 25, 74, 0, 13, 10, 13), true));
      s.add(ball(2), skin, M(0, 88, 6, 18, 16, 17), true); s.add(new THREE.SphereGeometry(20, 12, 6, 0, 6.283, 0, HALF), shell, M(0, 90, 4, 1, 0.95, 1), true); limb(s, [[0, 100, 16], [0, 116, 32], [0, 138, 30], [0, 148, 20]], [8, 6.5, 4.5, 1.5], br, { n: 10 }); both(k => s.add(ball(1), () => C(0xffe28a).multiplyScalar(1.15), M(k * 10, 88, 20, 5, 5, 4), true));
      limb(s, [[34, 16, 34], [35, 60, 28], [36, 112, 20]], [3, 3, 3], paint(0x3a2a1c, 0x8a6a40, 10, 110)); s.add(cone(9, 36, 4), br, M(36, 128, 17.5, 1, 1, 1, 0, -0.15));
      s.add(new THREE.SphereGeometry(28, 12, 6, 0, 6.283, 0, 1), shell, M(-38, 46, 14, 1, 1.1, 1, -0.15, HALF, 0), true); s.add(ball(1), br, M(-41, 46, 42, 7, 7, 5), true);
    },
    caster(s, t) {
      const skin = paint(0x201c30, 0x6a5f8a, 30, 120, 0.08), shell = team(t, 60, 120), light = v => lerpC(t.main, t.light, (v.y - 20) / 40).multiplyScalar(1.25), wing = () => C(0xe8f4ff);
      s.add(ball(2), skin, M(0, 78, 0, 17, 19, 16), true); s.add(ball(2), light, M(0, 44, -10, 21, 29, 21, 0, 0.35), true); for (let i = 0; i < 3; i++) s.add(new THREE.TorusGeometry(20 - i * 2, 2.6, 5, 16), skin, M(0, 56 - i * 13, -6 - i * 4, 1, 1, 1, 0, HALF + 0.35));
      both(k => { for (const [r, l] of [[0.35, 74], [-0.25, 58]]) limb(s, [[k * 6, 86, -12], [k * l * 0.6, 92 + r * 60, -30], [k * l, 90 + r * 80, -38]], [3, 17, 6], wing, { flat: 0.08, sides: 8 }); s.add(ball(2), shell, M(k * 14, 90, -6, 14, 9, 16, 0, 0, -k * 0.4), true); });
      s.add(ball(2), skin, M(0, 104, 8, 18, 16, 16), true); s.add(new THREE.SphereGeometry(19, 12, 6, 0, 6.283, 0, 1.35), shell, M(0, 105, 5), true); both(k => { s.add(ball(1), () => C(0xffe28a).multiplyScalar(1.15), M(k * 11, 103, 20, 6, 7, 4), true); limb(s, [[k * 7, 118, 10], [k * 16, 138, 16], [k * 28, 140, 28]], [2.4, 2, 3.4], GOLD(110, 150)); limb(s, [[k * 15, 80, 6], [k * 26, 68, 16], [k * 10, 66, 32]], [4.5, 4, 3.4], skin); limb(s, [[k * 10, 64, 2], [k * 20, 48, 10], [k * 14, 34, 6]], [4, 3, 2], skin); });
      s.add(gem(), () => t.light.clone().multiplyScalar(1.25), M(0, 68, 40, 9, 13, 9));
    },
    siege(s, t) {
      const slug = paint(0x5a4a3a, 0xe0c89a, 0, 90, 0.08), br = GOLD(20, 170), shell = team(t, 30, 160);
      limb(s, [[0, 14, -96], [0, 20, -40], [0, 24, 30], [0, 44, 74], [0, 78, 88]], [6, 34, 38, 27, 20], slug, { sides: 10, n: 18, flat: 0.75 }); s.add(ball(2), slug, M(0, 88, 92, 23, 19, 23), true);
      both(k => { limb(s, [[k * 11, 98, 98], [k * 17, 118, 108], [k * 20, 132, 116]], [5, 4, 4], slug); s.add(ball(1), () => C(0xffe28a).multiplyScalar(1.15), M(k * 20, 138, 118, 9), true); s.add(ball(0), () => C(0x1a120c), M(k * 20, 139, 126, 4)); });
      const turns = 2.35, n = 44, spiral = [], rad = []; for (let i = 0; i <= n; i++) { const q = i / n, a = -0.5 + q * turns * 6.283, r = 46 * (1 - q) ** 0.8; const y = Math.sin(a) * r; spiral.push(V(q * 34 - 4 + y * 0.5, 84 + y * 0.92, -24 + Math.cos(a) * r)); rad.push(38 * (1 - q) ** 0.8 + 5); } s.sweep(spiral, rad, v => { const c = shell(v), band = Math.sin(Math.atan2(v.y - 86, v.z + 22) * 9) > 0.72; return band ? br(v) : c; }, { sides: 12, n: 90 });
      s.add(cyl(23, 30, 62, 12), br, M(0, 130, 34, 1, 1, 1, 0, 1.05)); s.add(cyl(30, 30, 11, 12), paint(0x4a2f10, 0xb88030, 120, 170), M(0, 144, 58, 1, 1, 1, 0, 1.05)); s.add(cyl(19, 19, 4, 12), () => t.light.clone().multiplyScalar(1.2), M(0, 147, 64, 1, 1, 1, 0, 1.05));
      s.add(cyl(44, 44, 9, 12), br, M(0, 42, -14, 1, 1, 1.5));
    } } },
};
const mat = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
export function minion(look, type, side) { const s = new Shape(); LOOKS[look].build[type](s, TEAM[side]); const m = new THREE.Mesh(s.geometry(), mat); m.castShadow = m.receiveShadow = true; return m; }
/** Two waves facing each other on the lane, as they would meet. Returns the group; `close` lines the three kinds up for a portrait instead. */
export function scene(look, close) {
  const g = new THREE.Group(), put = (type, side, x, z, yaw) => { const m = minion(look, type, side); m.scale.setScalar(1.15); m.position.set(x, 0, z); m.rotation.y = yaw; g.add(m); };
  if (close) { put('melee', 'ally', -190, 30, 0.45); put('caster', 'ally', -65, 0, 0.2); put('siege', 'ally', 95, -20, -0.55); put('melee', 'enemy', 250, 30, -0.45); return g; }
  for (const [side, k, yaw] of [['ally', 1, Math.PI], ['enemy', -1, 0]]) { [-150, 0, 150].forEach((x, i) => put('melee', side, x + k * 18, -170 + k * (75 + (i % 2) * 22), yaw + (i - 1) * -0.2 * k)); put('siege', side, k * 20, -170 + k * 270, yaw); [-140, 0, 140].forEach(x => put('caster', side, x - k * 12, -170 + k * (x ? 390 : 440), yaw)); } return g;
}
