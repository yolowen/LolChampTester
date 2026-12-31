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
/** The lane along z, from the middle to either end: two towers, the crystal that decides the match, the base. 100 units = 1 metre. */
export const LANE = { outer: 2650, inner: 4350, gate: 4880, crystal: 5520, base: 6150, end: 6480, half: 960 };
const BRUSH = [[-790, 1010, 150, 350], [-800, -900, 140, 320], [770, 560, 140, 200], [780, -1230, 145, 290], [1430, 780, 110, 140],   // x, z, half width, half length
  [-790, 1980, 130, 230], [790, -2050, 130, 230], [790, 3480, 140, 290], [-790, -3480, 140, 290], [-800, 3700, 120, 200], [800, -3700, 120, 200]];

/** Distances in units. Below 0 is inside the lane path, the river, the brush; `wall` is below 0 on open ground and above 0 inside the cliffs. */
export function field(x, z) {
  const n = (fbm(x / 260, z / 260) - 0.5) * 2, n2 = (noise(x / 70 + 40, z / 70) - 0.5) * 2, far = Math.abs(z); let r = 1e9;
  if (far < 1700) for (let i = 1; i < RIVER.length; i++) r = Math.min(r, band(x, z, ...RIVER[i - 1], ...RIVER[i])); else r = 900;
  r = Math.max(r + n * 60 + n2 * 14, FALL.z + 5 - z); const mid = Math.sin(z / 900) * 60, half = LANE.half - 200 * Math.exp(-(((far - LANE.gate) / 330) ** 2));   // the lane narrows to a gate before each base
  const open = Math.min(Math.max(Math.abs(x) - half, far - LANE.end), ...(far < 1700 ? [Math.max(r - 70, FALL.z - z), band(x, z, 860, 1090, 190, NOOK.x, NOOK.z, 200), Math.hypot(x - NOOK.x, z - NOOK.z) - NOOK.r] : [])) + n * 70 + n2 * 14;
  let b = 1e9; for (const [bx, bz, rx, rz] of BRUSH) if (Math.abs(z - bz) < rz + 400) b = Math.min(b, (Math.hypot((x - bx) / rx, (z - bz) / rz) - 1) * Math.min(rx, rz));
  return { lane: Math.min(Math.abs(x - mid) - 440, Math.hypot(x, far - 5680) - 700) + n * 90 + n2 * 26, wall: open, river: r, brush: b + n2 * 26 };
}
/** Which brush patch a point is in, or -1. A little smaller than it looks, so standing at the rim does not count. */
export const brushAt = (x, z) => BRUSH.findIndex(([bx, bz, rx, rz]) => ((x - bx) / (rx - 12)) ** 2 + ((z - bz) / (rz - 12)) ** 2 < 1);
/** Height of the cliffs and the forest floor. Lower where open ground lies just up-screen, so a cliff never hides who stands behind it. */
export function heightAt(x, z, w = field(x, z).wall) {
  if (w <= 0) return 0; const bed = Math.abs(x - FALL.x) < 175 && z < FALL.z ? smooth(175, 130, Math.abs(x - FALL.x)) * smooth(-1500, -1380, z) : 0, low = 0.35 + 0.65 * smooth(-20, 190, field(x, z - 190).wall), h = (smooth(0, 75, w) * 150 + smooth(40, 400, w) * 90 * fbm(x / 300 + 7, z / 300)) * low; return h + (smooth(0, 60, w) * (FALL.h - 14) - h) * bed;
}

const column = (kind, x, z, yaw = 0) => ({ kind, x, z, yaw, r: 44, h: kind === 'tall' ? 275 : 110 }), ARCH = { x: 960, z: 1040, yaw: -1.98, half: 172 }, both = l => l.flatMap(([kind, x, z, yaw = 0]) => [column(kind, x, z, yaw), column(kind, -x, -z, yaw + 0.3)]);
const props = [column('tall', -720, 235, 0.1), column('tall', -700, -225, -0.2), column('stump', -630, 50, 0.3), column('tall', 660, 900, 0.15), column('tall', 640, -1620, -0.1), column('stump', 690, -560, 0.4), column('tall', -680, -1420, 0.2), column('stump', -660, 1520, -0.4), column('stump', 1180, 1110, 0.2), column('tall', 1090, 700, 0.3),
  ...both([['tall', -700, 2420, 0.1], ['stump', 690, 2050, 0.4], ['stump', 640, 2950, 0.2], ['tall', -650, 3180, 0.3], ['tall', 660, 3950, 0.1], ['stump', -640, 4180, 0.5],
    ['tall', -470, 4760], ['tall', 470, 4760], ['tall', -470, 5060], ['tall', 470, 5060], ['tall', -800, 5650, 0.2], ['tall', 800, 5650, 0.2], ['stump', -620, 6130, 0.4], ['tall', 620, 6130, 0.1]])];   // the last rows: the colonnade to each base and the ring round its crystal
const side = (z, r, h, kind) => [{ x: 0, z, r, h, kind, team: 'ally' }, { x: 0, z: -z, r, h, kind, team: 'enemy' }], towers = [...side(LANE.outer, 205, 760, 'outer'), ...side(LANE.inner, 205, 760, 'inner'), ...side(LANE.crystal, 190, 620, 'crystal')];
export default {
  id: 'garden', name: 'Sunken Garden', look: 'garden', lane: LANE, spawn: { x: 0, z: 480 }, start: { x: 0, z: 2150 }, camp: { x: 0, z: 3050 }, base: { x: 0, z: LANE.base }, foeBase: { x: 0, z: -LANE.base }, bounds: { minX: -1100, maxX: 1700, minZ: -6620, maxZ: 6620 }, field, heightAt, brushAt, props, towers, arch: ARCH,
  obstacles: [...towers, ...props, ...[-1, 1].map(s => ({ x: ARCH.x + Math.cos(ARCH.yaw) * ARCH.half * s, z: ARCH.z - Math.sin(ARCH.yaw) * ARCH.half * s, r: 40, h: 250 }))],
  dummies: [{ x: 130, z: -130 }, { x: 0, z: -240 }, { x: -130, z: -130 }],
};
