// Ground plane: x = screen right, z = screen DOWN (up-screen is -z). 1 unit = 1 League unit = 1 cm. yaw 0 faces +z.
export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
export const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
export const dirTo = (a, b) => { const dx = b.x - a.x, dz = b.z - a.z, l = Math.hypot(dx, dz); return l > 1e-6 ? { x: dx / l, z: dz / l } : null; };
export const yawOf = d => Math.atan2(d.x, d.z);
export const fwd = yaw => ({ x: Math.sin(yaw), z: Math.cos(yaw) });
export const along = (p, d, l) => ({ x: p.x + d.x * l, z: p.z + d.z * l });
export const wrapPi = a => { a = (a + Math.PI) % (2 * Math.PI); return (a < 0 ? a + 2 * Math.PI : a) - Math.PI; };
/** Critically damped spring: s = { x, v } eases to `to` without overshoot, the same at any frame rate. `rate` = 1/s, settled after about 5 / rate. */
export function spring(s, to, rate, dt) { const d = s.x - to, k = (s.v + rate * d) * dt, e = Math.exp(-rate * dt); s.x = to + (d + k) * e; s.v = (s.v - rate * k) * e; }
export const deg = d => d * Math.PI / 180;
/** Distance from point p to segment a-b. */
export function segDist(p, a, b) {
  const dx = b.x - a.x, dz = b.z - a.z, l2 = dx * dx + dz * dz;
  const t = l2 ? clamp(((p.x - a.x) * dx + (p.z - a.z) * dz) / l2, 0, 1) : 0;
  return Math.hypot(p.x - a.x - dx * t, p.z - a.z - dz * t);
}
