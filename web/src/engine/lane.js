import { Unit } from './unit.js';
import { clamp, dirTo, dist, wrapPi, yawOf } from './math.js';

/** The lane's rules: waves of minions, and a tower for each side. Numbers follow a League top lane at the start of a game; ranges are edge to edge. */
export const RULES = {
  firstWave: 2, every: 30, siegeEvery: 3, gap: 0.5, corpse: 1.6,
  melee: { hp: 477, ad: 12, attackSpeed: 1.25, range: 60, speed: 325, radius: 48, windup: 0.32, toTower: 0.6, fromTower: 0.45 },
  caster: { hp: 296, ad: 23, attackSpeed: 0.667, range: 460, speed: 325, radius: 42, windup: 0.42, missile: 850, toTower: 0.6, fromTower: 0.7 },
  siege: { hp: 900, ad: 40, attackSpeed: 1, range: 290, speed: 325, radius: 66, windup: 0.5, missile: 1100, toTower: 1.5, fromTower: 0.14 },
  tower: { hp: 3000, armor: 40, mr: 40, ad: 152, attackSpeed: 0.833, range: 750, missile: 1200, warmUp: 0.4, maxWarm: 3, lock: 0.45, radius: 205, rebuild: 60 },
  sight: { minion: 500, tower: 320, champion: 420, leash: 700 }, rest: { radius: 330, heal: 0.12 },
};
const edge = (a, b) => dist(a.pos, b.pos) - a.radius - b.radius, FOE = { blue: 'red', red: 'blue' };

/** One stone soldier. Walks its route, fights enemy minions first, then towers, then champions. */
export class Minion extends Unit {
  constructor(kind, team, pos, route, side) {
    const s = RULES[kind]; super({ name: `${team} ${kind}`, team, pos, radius: s.radius, hp: s.hp });
    Object.assign(this, { kind, s, route, side, isMinion: true, target: null, thinkAt: 0, hitAt: 0, swungAt: -9, startedAt: -9, nextAt: 0, moving: false, walked: 0, barY: kind === 'siege' ? 215 : 160 }); this.yaw = team === 'blue' ? Math.PI : 0;
  }
  onSpawn() { this.bornAt = this.now; }
  think() {
    const w = this.world, { minion, tower, champion, leash } = RULES.sight, t = this.target;
    if (t && (!t.alive || !w.visible(t, this.team) || edge(this, t) > leash)) this.target = null;
    if (this.target?.isMinion) return;
    let best = null, score = Infinity;   // the nearest one straight ahead that few friends are on already, so a wave fights along a front and not in a knot
    for (const u of w.units) {
      if (u.team === this.team || !u.alive || !w.visible(u, this.team)) continue; const d = edge(this, u);
      const far = u.isMinion ? minion : u.isStructure ? Math.max(tower, this.s.range) : u.isChampion ? champion : 0, k = d + (u.isMinion ? Math.abs(u.pos.x - this.pos.x) * 0.7 + 90 * w.units.reduce((n, o) => o !== this && o.isMinion && o.alive && o.target === u ? n + 1 : n, 0) : u.isStructure ? 1e4 : 2e4); if (d <= far && k < score) { best = u; score = k; }
    }
    this.target = best;
  }
  update(dt) {
    super.update(dt); this.moving = false; if (!this.alive) return; const now = this.now;
    if (this.stunned) { this.hitAt = 0; return; }
    if (now >= this.thinkAt) { this.thinkAt = now + 0.2; if (!this.hitAt) this.think(); }
    const t = this.target;
    if (this.hitAt) { if (now >= this.hitAt) this.strike(); }
    else if (t?.alive && edge(this, t) <= this.s.range) { this.turn(dirTo(this.pos, t.pos), dt); if (now >= this.nextAt) { this.nextAt = now + 1 / this.s.attackSpeed; this.startedAt = now; this.hitAt = now + this.s.windup; } }
    else if (!this.rooted) this.walk(t?.alive ? t.pos : this.waypoint(), dt);
    this.makeRoom();
  }
  strike() {
    const w = this.world, t = this.target, s = this.s; this.hitAt = 0; this.swungAt = this.now; if (!t?.alive) return;
    const hit = () => { if (!t.alive) return; w.damage(this, t, s.ad * (t.isStructure ? s.toTower : 1), 'physical', 'Minion'); w.fx.laneHit(this.kind, t, this); };
    if (s.missile) w.missile({ owner: this, target: t, speed: s.missile, kind: this.kind, onHit: hit }); else if (edge(this, t) <= s.range + 60) hit();
  }
  waypoint() { const f = this.team === 'blue' ? -1 : 1; while (this.route.length && (this.pos.z - this.route[0].z) * f > -25) this.route.shift(); return this.route[0] ?? null; }
  walk(to, dt) {
    const d = to && dirTo(this.pos, to); if (!d) return; let x = d.x, z = d.z;
    for (const u of this.world.units) {   // flow round whoever is in the way
      if (u === this || !u.alive) continue; const ox = this.pos.x - u.pos.x, oz = this.pos.z - u.pos.z, l = Math.hypot(ox, oz) || 1, near = this.radius + u.radius + (u.isStructure ? 45 : 16); if (l >= near) continue;
      const k = 1 - (l - this.radius - u.radius) / (near - this.radius - u.radius), ahead = -(ox * d.x + oz * d.z) / l; x += ox / l * k * 0.8; z += oz / l * k * 0.8;
      if (ahead > 0.3) { const s = Math.abs(ox * d.z - oz * d.x) > 4 ? Math.sign(ox * d.z - oz * d.x) : this.side; x += d.z * s * k * 1.2; z -= d.x * s * k * 1.2; }
    }
    const l = Math.hypot(x, z); if (l < 0.05) return; const step = Math.min(this.s.speed * this.pace * dt, dist(this.pos, to)) * Math.min(1, l), dir = { x: x / l, z: z / l };
    this.pos.x += dir.x * step; this.pos.z += dir.z * step; this.walked += step; this.moving = true; this.turn(dir, dt);
  }
  turn(dir, dt) { if (!dir) return; const d = wrapPi(yawOf(dir) - this.yaw), m = 9 * dt; this.yaw = wrapPi(this.yaw + clamp(d, -m, m)); }
  /** Bodies never stand inside each other. */
  makeRoom() {
    for (const u of this.world.units) { if (u === this || !u.isMinion || !u.alive) continue; const x = this.pos.x - u.pos.x, z = this.pos.z - u.pos.z, min = (this.radius + u.radius) * 0.95, q = x * x + z * z; if (q >= min * min) continue; const l = Math.sqrt(q), k = (min - l) * 0.25; if (l < 0.01) { this.pos.x += this.side; continue; } this.pos.x += x / l * k; this.pos.z += z / l * k; }
    for (const u of this.world.units) { if (!u.isChampion || u.team !== this.team || !u.alive || u.height > 60) continue; const x = this.pos.x - u.pos.x, z = this.pos.z - u.pos.z, l = Math.hypot(x, z) || 1, min = 40 + this.radius; if (l < min) { const k = Math.min(3, min - l); this.pos.x += x / l * k; this.pos.z += z / l * k; } }   // own minions step aside for their champion
    this.world.arena.pushOut(this.pos, this.radius * 0.9);
  }
  die(by) { super.die(by); this.world.lane?.fell(this, by); }
}

/** A tower shoots minions first and Kit after. Each shot in a row on the same champion hurts more. */
export class Tower extends Unit {
  constructor(team, pos) { const s = RULES.tower; super({ name: `${team} tower`, team, pos, radius: s.radius, hp: s.hp, armor: s.armor, mr: s.mr }); Object.assign(this, { isStructure: true, s, target: null, nextAt: 0, warm: 0, shotAt: -9, lockedAt: -9, barY: 830 }); }
  inReach(u) { return u.alive && dist(this.pos, u.pos) <= this.s.range + u.radius && this.world.visible(u, this.team); }
  update(dt) {
    super.update(dt); const s = this.s, w = this.world;
    if (!this.alive) { this.target = null; if (this.now - this.diedAt >= s.rebuild) { this.alive = true; this.hp = this.maxHp; this.risenAt = this.now; this.nextAt = this.now + 2; w.note(this.team === 'blue' ? 'Your tower stands again' : 'The enemy tower stands again'); } return; }
    if (!this.target || !this.inReach(this.target)) {
      const near = w.units.filter(u => u.team !== this.team && !u.isStructure && this.inReach(u)).sort((a, b) => (b.isMinion ?? 0) - (a.isMinion ?? 0) || dist(a.pos, this.pos) - dist(b.pos, this.pos));
      const t = near[0] ?? null; if (t) { this.lockedAt = this.now; this.nextAt = Math.max(this.nextAt, this.now + s.lock); } this.target = t; this.warm = 0;
    }
    if (this.target && this.now >= this.nextAt) this.shoot(this.target);
  }
  shoot(t) {
    const s = this.s, w = this.world, heat = this.warm; this.nextAt = this.now + 1 / s.attackSpeed; this.shotAt = this.now; if (t.isChampion) this.warm = Math.min(s.maxWarm, this.warm + 1);
    w.log('towerShot', { target: t.name, heat }); w.missile({ owner: this, target: t, speed: s.missile, kind: 'tower', onHit: () => { if (!t.alive) return; if (t.isMinion) w.damage(this, t, t.maxHp * t.s.fromTower, 'true', 'Tower'); else w.damage(this, t, s.ad * (1 + s.warmUp * heat), 'physical', 'Tower'); w.fx.laneHit('tower', t, this); } });
  }
  die(by) { super.die(by); this.target = null; this.world.fx.towerDown(this); this.world.note(this.team === 'red' ? 'Enemy tower destroyed' : 'Your tower has fallen'); }
}

/** Runs the lane: sends the waves, clears the fallen, keeps track of who stands in brush, heals champions at their base. */
export class Lane {
  constructor(world, map) {
    Object.assign(this, { world, map, wave: 0, nextWave: RULES.firstWave, queue: [], slain: 0, brushAt: 0 }); world.lane = this; world.systems.push(this);
    this.towers = map.towers.map(t => world.add(new Tower(t.team === 'ally' ? 'blue' : 'red', { x: t.x, z: t.z })));
  }
  /** Out of the gate, round the own tower, up the middle in rows, round the enemy tower, and off the map. */
  route(team, side, x) { const f = team === 'blue' ? 1 : -1; return [[330 * side, 1680], [x, 1250], [x, -1250], [330 * side, -1640], [330 * side, -2250], [200 * side, -2420]].map(([px, z]) => ({ x: px, z: z * f })); }
  sendWave() {
    this.wave++; const kinds = ['melee', 'melee', 'melee', ...(this.wave % RULES.siegeEvery === 0 ? ['siege'] : []), 'caster', 'caster', 'caster'], row = { melee: 0, caster: 0, siege: 0 }, now = this.world.time;
    kinds.forEach((kind, i) => { const n = row[kind]++, side = i % 2 ? 1 : -1, x = kind === 'siege' ? 0 : [0, -150, 150][n % 3]; for (const team of ['blue', 'red']) this.queue.push({ at: now + i * RULES.gap, kind, team, side, x }); }); this.world.log('wave', { n: this.wave });
  }
  fell(m, by) { if (by?.isChampion) { this.slain++; m.lastHit = true; } }
  update(dt) {
    const w = this.world, now = w.time; if (now >= this.nextWave) { this.nextWave += RULES.every; this.sendWave(); }
    this.queue = this.queue.filter(q => { if (now < q.at) return true; w.add(new Minion(q.kind, q.team, { x: 330 * q.side, z: q.team === 'blue' ? 2360 : -2360 }, this.route(q.team, q.side, q.x), q.side)); return false; });
    if (now >= this.brushAt) { this.brushAt = now + 0.05; for (const u of w.units) u.brush = u.isStructure || !this.map.brushAt ? -1 : this.map.brushAt(u.pos.x, u.pos.z); }
    for (const u of w.units) { if (u.isMinion && u.alive && !u.route.length && !u.target) u.gone = true; if (u.isChampion && u.alive && u.home && dist(u.pos, u.home) < RULES.rest.radius) { u.heal(u.maxHp * RULES.rest.heal * dt); u.resource = Math.min(u.maxResource, u.resource + u.maxResource * RULES.rest.heal * dt); } }
    if (w.units.some(u => u.gone || (u.isMinion && !u.alive && now - u.diedAt > RULES.corpse))) w.units = w.units.filter(u => !(u.gone || (u.isMinion && !u.alive && now - u.diedAt > RULES.corpse)));
  }
}
