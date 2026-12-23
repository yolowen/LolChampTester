// The Sunken Garden: an original top-lane-style map. Up-screen is -z; Kit's side is the bottom, the enemy's the top.
// Everything comes from `field`: what you see (ground paint, cliffs, plants, water) and what stops you (engine/arena.js reads `wall`).
const hash = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
export const noise = (x, y) => { const X = Math.floor(x), Y = Math.floor(y), u = x - X, v = y - Y, f = u * u * (3 - 2 * u), g = v * v * (3 - 2 * v), a = hash(X, Y), b = hash(X, Y + 1); return (a + (hash(X + 1, Y) - a) * f) * (1 - g) + (b + (hash(X + 1, Y + 1) - b) * f) * g; };
export const fbm = (x, y) => (noise(x, y) * 4 + noise(x * 2.1 + 9, y * 2.1) * 2 + noise(x * 4.3, y * 4.3 + 5)) / 7;
const smooth = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };   // also runs backwards when a > b
/** Distance to a line whose half width runs from ra to rb. */
const band = (x, z, ax, az, ra, bx, bz, rb) => { const dx = bx - ax, dz = bz - az, t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))); return Math.hypot(x - ax - dx * t, z - az - dz * t) - ra - (rb - ra) * t; };

const RIVER = [[330, 10, 90], [620, -90, 230], [980, -250, 300], [1180, -540, 300], [1230, -840, 260]];
export const FALL = { x: 1230, z: -935, w: 270, h: 185 };                       // the waterfall that feeds the pool
export const NOOK = { x: 1270, z: 890, r: 320 };                                // small clearing in the jungle, behind the arch
const BRUSH = [[-690, 760, 150, 330], [-700, -640, 140, 300], [690, 440, 140, 190], [690, -880, 145, 270], [1430, 780, 110, 140]];   // x, z, half width, half length

/** Distances in units. Below 0 is inside the lane path, the river, the brush; `wall` is below 0 on open ground and above 0 inside the cliffs. */
export function field(x, z) {
  const n = (fbm(x / 260, z / 260) - 0.5) * 2, n2 = (noise(x / 70 + 40, z / 70) - 0.5) * 2; let r = 1e9;
  for (let i = 1; i < RIVER.length; i++) r = Math.min(r, band(x, z, ...RIVER[i - 1], ...RIVER[i]));
  r = Math.max(r + n * 60 + n2 * 14, FALL.z + 5 - z); const mid = Math.sin(z / 900) * 60;
  const open = Math.min(Math.max(Math.abs(x) - 860, Math.abs(z) - 2560), Math.max(r - 70, FALL.z - z), band(x, z, 800, 1110, 190, NOOK.x, NOOK.z, 200), Math.hypot(x - NOOK.x, z - NOOK.z) - NOOK.r) + n * 70 + n2 * 14;
  let b = 1e9; for (const [bx, bz, rx, rz] of BRUSH) b = Math.min(b, (Math.hypot((x - bx) / rx, (z - bz) / rz) - 1) * Math.min(rx, rz));
  return { lane: Math.abs(x - mid) - 400 + n * 90 + n2 * 26, wall: open, river: r, brush: b + n2 * 26 };
}
/** Which brush patch a point is in, or -1. A little smaller than it looks, so standing at the rim does not count. */
export const brushAt = (x, z) => BRUSH.findIndex(([bx, bz, rx, rz]) => ((x - bx) / (rx - 12)) ** 2 + ((z - bz) / (rz - 12)) ** 2 < 1);
/** Height of the cliffs and the forest floor. Lower where open ground lies just up-screen, so a cliff never hides who stands behind it. */
export function heightAt(x, z, w = field(x, z).wall) {
  if (w <= 0) return 0; const bed = Math.abs(x - FALL.x) < 175 && z < FALL.z ? smooth(175, 130, Math.abs(x - FALL.x)) * smooth(-1500, -1380, z) : 0, low = 0.35 + 0.65 * smooth(-20, 190, field(x, z - 190).wall), h = (smooth(0, 75, w) * 150 + smooth(40, 400, w) * 90 * fbm(x / 300 + 7, z / 300)) * low; return h + (smooth(0, 60, w) * (FALL.h - 14) - h) * bed;
}

const column = (kind, x, z, yaw = 0) => ({ kind, x, z, yaw, r: 44, h: kind === 'tall' ? 275 : 110 }), ARCH = { x: 860, z: 1078, yaw: -1.98, half: 172 };
const props = [column('tall', -640, 215, 0.1), column('tall', -625, -205, -0.2), column('stump', -560, 45, 0.3), column('tall', 590, 800, 0.15), column('tall', 560, -1290, -0.1), column('stump', 600, -470, 0.4), column('tall', -600, -1230, 0.2), column('stump', -590, 1330, -0.4), column('tall', -640, 1560, 0),
  column('stump', 620, 1620, 0.2), column('tall', 640, -1720, 0.1), column('stump', -640, -1720, 0.5), column('stump', 1180, 1110, 0.2), column('tall', 1090, 700, 0.3)];
const towers = [{ x: 0, z: 1950, r: 205, h: 760, team: 'ally' }, { x: 0, z: -1950, r: 205, h: 760, team: 'enemy' }];
export default {
  id: 'garden', name: 'Sunken Garden', look: 'garden', spawn: { x: 0, z: 480 }, start: { x: 0, z: 1520 }, base: { x: 0, z: 2270 }, bounds: { minX: -1000, maxX: 1700, minZ: -2700, maxZ: 2700 }, field, heightAt, brushAt, props, towers, arch: ARCH,
  obstacles: [...towers, ...props, ...[-1, 1].map(s => ({ x: ARCH.x + Math.cos(ARCH.yaw) * ARCH.half * s, z: ARCH.z - Math.sin(ARCH.yaw) * ARCH.half * s, r: 40, h: 250 }))],
  dummies: [{ x: 130, z: -130 }, { x: 0, z: -240 }, { x: -130, z: -130 }],
};
