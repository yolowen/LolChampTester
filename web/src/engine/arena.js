import { along, dirTo, dist } from './math.js';

const CELL = 50, WALK_R = 45, STEP = 25, TIGHT = 6;   // TIGHT: a dash may brush this far into a curved wall before it counts as blocked

/** Turns a map's `field(x, z).wall` into true distances to the nearest wall (above 0 inside it), on a grid. Built once per map. */
const GRIDS = new WeakMap();
function wallGrid(def) {
  if (GRIDS.has(def)) return GRIDS.get(def); const b = def.bounds, x0 = b.minX - 200, z0 = b.minZ - 200, nx = Math.ceil((b.maxX - x0 + 200) / STEP) + 1, nz = Math.ceil((b.maxZ - z0 + 200) / STEP) + 1, v = new Float32Array(nx * nz), edge = [];
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) v[j * nx + i] = def.field(x0 + i * STEP, z0 + j * STEP).wall;
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = v[j * nx + i]; for (const [k, di, dj] of [[i + 1 < nx, 1, 0], [j + 1 < nz, 0, 1]]) { if (!k) continue; const c = v[(j + dj) * nx + i + di]; if (a <= 0 !== c <= 0) { const t = a / (a - c); edge.push(i + di * t, j + dj * t); } } }
  // nearest edge point: look in rows of edges close by first, and stop once a farther row cannot hold a nearer one
  const rows = Array.from({ length: nz + 1 }, () => []); for (let k = 0; k < edge.length; k += 2) rows[Math.floor(edge[k + 1])].push(edge[k], edge[k + 1]);
  const d = new Float32Array(v.length); for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { let m = 1e9; for (let o = 0; o <= nz && (o < 2 || (o - 1) * (o - 1) < m); o++) for (const row of o ? [rows[j - o], rows[j + o]] : [rows[j]]) if (row) for (let k = 0; k < row.length; k += 2) { const dx = row[k] - i, dz = row[k + 1] - j, q = dx * dx + dz * dz; if (q < m) m = q; } d[j * nx + i] = Math.sqrt(m) * STEP * (v[j * nx + i] > 0 ? 1 : -1); }
  const at = (x, z) => { const u = Math.min(nx - 1.001, Math.max(0, (x - x0) / STEP)), w = Math.min(nz - 1.001, Math.max(0, (z - z0) / STEP)), i = Math.floor(u), j = Math.floor(w), f = u - i, g = w - j, k = j * nx + i; return (d[k] * (1 - f) + d[k + 1] * f) * (1 - g) + (d[k + nx] * (1 - f) + d[k + nx + 1] * f) * g; };
  GRIDS.set(def, at); return at;
}

/** Map collision: a rectangle of open ground plus box and circle obstacles, and free-form walls when the map has a `field`. Owns walking paths and dash landings. */
export class Arena {
  constructor(def) {
    this.def = def; this.bounds = def.bounds; this.obstacles = def.obstacles; this.spawn = def.spawn; this.wallAt = def.field ? wallGrid(def) : null;
    const b = this.bounds;
    this.cols = Math.ceil((b.maxX - b.minX) / CELL); this.rows = Math.ceil((b.maxZ - b.minZ) / CELL);
    this.open = new Uint8Array(this.cols * this.rows);
    for (let i = 0; i < this.open.length; i++) this.open[i] = this.isOpen(this.cellPos(i), WALK_R) ? 1 : 0;
  }
  cellPos(i) { return { x: this.bounds.minX + (i % this.cols + 0.5) * CELL, z: this.bounds.minZ + (Math.floor(i / this.cols) + 0.5) * CELL }; }
  cellAt(p) {
    const c = Math.floor((p.x - this.bounds.minX) / CELL), r = Math.floor((p.z - this.bounds.minZ) / CELL);
    return Math.min(this.rows - 1, Math.max(0, r)) * this.cols + Math.min(this.cols - 1, Math.max(0, c));
  }

  /** Move p out of walls and obstacles, in place, so walking slides along them. */
  pushOut(p, r) {
    for (let pass = 0; pass < 3; pass++) for (const o of this.obstacles) {
      if (o.r) {
        const d = Math.hypot(p.x - o.x, p.z - o.z), min = o.r + r;
        if (d < min) { const n = d > 1e-6 ? { x: (p.x - o.x) / d, z: (p.z - o.z) / d } : { x: 1, z: 0 }; p.x = o.x + n.x * min; p.z = o.z + n.z * min; }
      } else {
        const hx = o.w / 2, hz = o.d / 2, lx = p.x - o.x, lz = p.z - o.z;
        const cx = Math.max(-hx, Math.min(hx, lx)), cz = Math.max(-hz, Math.min(hz, lz));
        const dx = lx - cx, dz = lz - cz, d = Math.hypot(dx, dz);
        if (d >= r) continue;
        if (d > 1e-6) { p.x = o.x + cx + dx / d * r; p.z = o.z + cz + dz / d * r; }
        else if (hx - Math.abs(lx) < hz - Math.abs(lz)) p.x = o.x + (lx < 0 ? -1 : 1) * (hx + r);
        else p.z = o.z + (lz < 0 ? -1 : 1) * (hz + r);
      }
    }
    if (this.wallAt) for (let pass = 0; pass < 6; pass++) {
      const d = this.wallAt(p.x, p.z) + r; if (d <= 0.005) break; const e = 8, gx = this.wallAt(p.x + e, p.z) - this.wallAt(p.x - e, p.z), gz = this.wallAt(p.x, p.z + e) - this.wallAt(p.x, p.z - e), l = Math.hypot(gx, gz) || 1; p.x -= gx / l * (d + 0.01); p.z -= gz / l * (d + 0.01);
    }
    const b = this.bounds;
    p.x = Math.min(b.maxX - r, Math.max(b.minX + r, p.x)); p.z = Math.min(b.maxZ - r, Math.max(b.minZ + r, p.z));
    return p;
  }
  isOpen(p, r) { const q = this.pushOut({ x: p.x, z: p.z }, r); return Math.hypot(q.x - p.x, q.z - p.z) < 0.01; }
  clearLine(a, b, r = WALK_R) {
    const l = dist(a, b), n = Math.ceil(l / 15), d = dirTo(a, b); if (!d) return true;
    for (let i = 1; i <= n; i++) if (!this.isOpen(along(a, d, Math.min(l, i * 15)), r - 1)) return false;
    return true;
  }
  /** How far a body can travel along dir before a wall stops it (Q hop, any dash that does not cross terrain). */
  sweep(from, dir, length, r) {
    let ok = 0; if (this.wallAt) r -= TIGHT;
    for (let l = Math.min(5, length); ; l = Math.min(length, l + 5)) { if (!this.isOpen(along(from, dir, l), r)) return ok; ok = l; if (l >= length) return ok; }
  }
  /** Nearest open ground to p, for dashes that cross terrain. */
  nearestOpen(p, r = WALK_R) {
    if (this.isOpen(p, r)) return { x: p.x, z: p.z };
    for (let ring = 10; ring < 4000; ring += 10) {
      const n = Math.max(12, Math.ceil(ring * 0.4));
      for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, q = { x: p.x + Math.cos(a) * ring, z: p.z + Math.sin(a) * ring }; if (this.isOpen(q, r)) return q; }
    }
    return { ...this.spawn };
  }
  /** Waypoints from a to b around obstacles (A* on a 50-unit grid, then straightened). */
  findPath(a, b) {
    const goal = this.nearestOpen(b);
    if (this.clearLine(a, goal)) return [goal];
    const start = this.cellAt(a), end = this.nearestCell(goal), { cols, rows, open } = this;
    const g = new Float32Array(open.length).fill(Infinity), from = new Int32Array(open.length).fill(-1), done = new Uint8Array(open.length);
    const h = i => Math.hypot(i % cols - end % cols, Math.floor(i / cols) - Math.floor(end / cols));
    const heap = [[h(start), start]]; g[start] = 0;
    const push = e => { let i = heap.push(e) - 1; while (i) { const p = (i - 1) >> 1; if (heap[p][0] <= heap[i][0]) break; [heap[p], heap[i]] = [heap[i], heap[p]]; i = p; } };
    const pop = () => { const top = heap[0], last = heap.pop(); if (heap.length) { heap[0] = last; let i = 0; for (;;) { let m = i; for (const c of [2 * i + 1, 2 * i + 2]) if (c < heap.length && heap[c][0] < heap[m][0]) m = c; if (m === i) break; [heap[m], heap[i]] = [heap[i], heap[m]]; i = m; } } return top; };
    while (heap.length) {
      const cur = pop()[1]; if (cur === end) break; if (done[cur]) continue; done[cur] = 1;
      const cx = cur % cols, cz = Math.floor(cur / cols);
      for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) {
        const nx = cx + dx, nz = cz + dz; if ((!dx && !dz) || nx < 0 || nz < 0 || nx >= cols || nz >= rows) continue;
        const n = nz * cols + nx; if (!open[n] || (dx && dz && (!open[cz * cols + nx] || !open[nz * cols + cx]))) continue;
        const c = g[cur] + (dx && dz ? Math.SQRT2 : 1); if (c < g[n]) { g[n] = c; from[n] = cur; push([c + h(n), n]); }
      }
    }
    if (from[end] < 0) return [goal];
    const cells = []; for (let i = end; i !== start && i >= 0; i = from[i]) cells.unshift(this.cellPos(i));
    const pts = [...cells, goal], out = []; let at = a;
    for (let i = 0; i < pts.length;) { let far = i; for (let j = pts.length - 1; j > i; j--) if (this.clearLine(at, pts[j])) { far = j; break; } out.push(pts[far]); at = pts[far]; i = far + 1; }
    return out;
  }
  nearestCell(p) {
    const i = this.cellAt(p); if (this.open[i]) return i;
    let best = i, bd = Infinity; for (let k = 0; k < this.open.length; k++) if (this.open[k]) { const d = dist(this.cellPos(k), p); if (d < bd) { bd = d; best = k; } } return best;
  }
}
