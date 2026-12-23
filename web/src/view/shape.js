import * as THREE from 'three';

/** Small helpers for models made in code. */
export const C = h => new THREE.Color(h), V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, lerpC = (a, b, t) => a.clone().lerp(b, clamp(t));
export const M = (x, y, z, sx = 1, sy = sx, sz = sx, ry = 0, rx = 0, rz = 0) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), V(sx, sy, sz));

/** Shapes merged into one geometry, colours in the corners. */
export class Shape {
  constructor() { this.p = []; this.n = []; this.c = []; }
  corner(v, n, k) { this.p.push(v.x, v.y, v.z); this.n.push(n.x, n.y, n.z); this.c.push(k.r, k.g, k.b); }
  tri(a, b, c, ca, cb, cc, n) { n ??= b.clone().sub(a).cross(c.clone().sub(a)).normalize(); this.corner(a, n, ca); this.corner(b, n, cb ?? ca); this.corner(c, n, cc ?? ca); }
  add(g, color, matrix, smooth = false) { if (matrix) g.applyMatrix4(matrix); if (g.index) g = g.toNonIndexed(); if (!smooth) g.computeVertexNormals(); const p = g.attributes.position, n = g.attributes.normal; for (let i = 0; i < p.count; i++) { const v = V().fromBufferAttribute(p, i), m = V().fromBufferAttribute(n, i); this.corner(v, m, typeof color === 'function' ? color(v, m) : color); } return this; }
  /** A tapering, optionally flattened tube through points: branches, buttresses, stone feathers. */
  sweep(pts, radii, color, { sides = 7, flat = 1, n: N = 12 } = {}) {
    const curve = new THREE.CatmullRomCurve3(pts), rings = [];
    for (let i = 0; i <= N; i++) { const t = i / N, c = curve.getPoint(t), d = curve.getTangent(t), a = V(-c.z, 0, c.x); if (a.lengthSq() < 1) a.set(1, 0, 0); a.addScaledVector(d, -a.dot(d)).normalize(); const b = d.clone().cross(a), f = t * (radii.length - 1), k = Math.min(radii.length - 2, Math.floor(f)), r = mix(radii[k], radii[k + 1], f - k); rings.push(Array.from({ length: sides }, (_, s) => { const q = (s + 0.5) / sides * 6.2832; return c.clone().addScaledVector(a, Math.cos(q) * r).addScaledVector(b, Math.sin(q) * r * flat); })); }
    for (let i = 0; i < N; i++) for (let s = 0; s < sides; s++) { const a = rings[i][s], b = rings[i][(s + 1) % sides], c = rings[i + 1][s], d = rings[i + 1][(s + 1) % sides], k = v => typeof color === 'function' ? color(v) : color; this.tri(a, b, c, k(a), k(b), k(c)); this.tri(b, d, c, k(b), k(d), k(c)); } return this;
 }
  geometry() { const g = new THREE.BufferGeometry(); for (const [k, a] of [['position', this.p], ['normal', this.n], ['color', this.c]]) g.setAttribute(k, new THREE.Float32BufferAttribute(a, 3)); return g; }
}
