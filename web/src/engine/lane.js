import { Unit } from './unit.js';
import { along, clamp, dirTo, dist, wrapPi, yawOf } from './math.js';

/** The lane's rules: waves of minions, two towers and a crystal for each side. Numbers follow a League top lane at the start of a game; ranges are edge to edge.
 *  Minions walk slower than League's (325) on purpose: yolowen wants more time to get one's bearings. */
export const RULES = {
  firstWave: 2, every: 30, tougher: 0.012, siegeEvery: 3, gap: 0.5, corpse: 1.6,
  melee: { hp: 477, ad: 12, attackSpeed: 1.25, range: 60, speed: 250, radius: 48, windup: 0.32, toTower: 0.6, fromTower: 0.45 },
  caster: { hp: 296, ad: 23, attackSpeed: 0.667, range: 460, speed: 250, radius: 42, windup: 0.42, missile: 850, toTower: 0.6, fromTower: 0.7 },
  siege: { hp: 900, ad: 40, attackSpeed: 1, range: 290, speed: 250, radius: 66, windup: 0.5, missile: 1100, toTower: 1.5, fromTower: 0.14 },
  tower: { hp: 3000, armor: 40, mr: 40, ad: 152, attackSpeed: 0.833, range: 750, missile: 1200, warmUp: 0.4, maxWarm: 3, lock: 0.45, radius: 205, rebuild: 60 },
  crystal: { hp: 3200, armor: 20, mr: 20, radius: 190, rebuild: 60 }, help: { near: 500, hold: 2.2 },   // help: minions turn on a champion who strikes their champion this close by
  sight: { minion: 500, tower: 320, champion: 420, leash: 700 }, rest: { radius: 330, heal: 0.12 },
};
const edge = (a, b) => dist(a.pos, b.pos) - a.radius - b.radius, FOE = { blue: 'red', red: 'blue' };

/** One stone soldier. Walks its route, fights enemy minions first, then towers, then champions. */
export class Minion extends Unit {
  constructor(kind, team, pos, route, side, hp = 1) {
    const s = RULES[kind]; super({ name: `${team} ${kind}`, team, pos, radius: s.radius, hp: s.hp * hp });
    Object.assign(this, { kind, s, route, side, isMinion: true, target: null, thinkAt: 0, hitAt: 0, swungAt: -9, startedAt: -9, nextAt: 0, moving: false, walked: 0, barY: kind === 'siege' ? 215 : 160 }); this.yaw = team === 'blue' ? Math.PI : 0;
  }
  onSpawn() { this.bornAt = this.now; }
  think() {
    const w = this.world, { minion, tower, champion, leash } = RULES.sight, t = this.target, bully = this.now < (this.angryUntil ?? 0) ? this.bully : null;
    if (bully?.alive && w.visible(bully, this.team) && edge(this, bully) < RULES.help.near) { this.target = bully; return; } this.bully = null;
    if (t?.isChampion && !bully && this.angryUntil) { this.angryUntil = 0; this.target = null; }
    if (t && (!t.alive || !w.visible(t, this.team) || edge(this, t) > leash)) this.target = null;
    if (this.target?.isMinion) return;
    let best = null, score = Infinity;   // the nearest one straight ahead that few friends are on already, so a wave fights along a front and not in a knot
    for (const u of w.units) {
      if (u.team === this.team || !u.alive || u.locked || u.basicOnly || !w.visible(u, this.team)) continue; const d = edge(this, u);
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
    const w = this.world, t = this.target, s = this.s; this.hitAt = 0; this.swungAt = this.now; if (!t?.alive || this.blinded) return;
    const hit = () => { if (!t.alive) return; w.damage(this, t, s.ad * (t.isStructure ? s.toTower : 1), 'physical', 'Minion'); w.fx.laneHit(this.kind, t, this); };
    if (s.missile) w.missile({ owner: this, target: t, speed: s.missile, kind: this.kind, onHit: hit }); else if (edge(this, t) <= s.range + 60) hit();
  }
  waypoint() { const f = this.team === 'blue' ? -1 : 1; while (this.route.length && (this.pos.z - this.route[0].z) * f > -25) this.route.shift(); return this.route[0] ?? null; }
  walk(to, dt) {
    const d = to && dirTo(this.pos, to); if (!d) return; let x = d.x, z = d.z;
    for (const u of this.world.units) {   // flow round whoever is in the way
      if (u === this || !u.alive || u.basicOnly) continue; const ox = this.pos.x - u.pos.x, oz = this.pos.z - u.pos.z, l = Math.hypot(ox, oz) || 1, near = this.radius + u.radius + (u.isStructure ? 45 : 16); if (l >= near) continue;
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
    if (!this.rooted && !this.shove) for (const u of this.world.units) { if (!u.isChampion || u.team === this.team || !u.alive || u.moving || u.action) continue; const d = dist(u.pos, this.pos), min = u.room(this) - 4; if (d < min) Object.assign(this.pos, along(this.pos, dirTo(u.pos, this.pos) ?? { x: this.side, z: 0 }, Math.min(3, min - d))); }   // and slip out from under an enemy champion who landed on them
    this.world.arena.pushOut(this.pos, this.radius * 0.9);
  }
  /** An enemy champion struck our champion: go for them, for a moment. */
  help(bully) { if (this.alive && edge(this, bully) < RULES.help.near && this.now >= (this.angryUntil ?? 0)) { this.bully = bully; this.angryUntil = this.now + RULES.help.hold; if (!this.hitAt) this.think(); } }
  die(by) { super.die(by); this.world.lane?.fell(this, by); }
}

/** What towers and crystals share: it cannot be hurt while the one in front of it stands, and outside a match it rises again after a while. */
class Structure extends Unit {
  constructor(team, pos, s, name, extra) { super({ name: `${team} ${name}`, team, pos, radius: s.radius, hp: s.hp, armor: s.armor, mr: s.mr }); Object.assign(this, { isStructure: true, s, front: null, target: null, ...extra }); }
  get locked() { return !!this.front?.alive; }
  takeDamage(n, source) { if (!this.locked) super.takeDamage(n, source); }
  risen() { if (this.world.lane.rebuild && this.now - this.diedAt >= this.s.rebuild) { this.alive = true; this.hp = this.maxHp; this.risenAt = this.now; this.nextAt = this.now + 2; this.world.note(this.team === 'blue' ? `Your ${this.label} stands again` : `The enemy ${this.label} stands again`); } }
}
/** The heart of a base. It only stands there; losing it loses the match. */
export class Crystal extends Structure {
  constructor(team, pos) { super(team, pos, RULES.crystal, 'crystal', { isCrystal: true, label: 'crystal', barY: 690 }); }
  update(dt) { super.update(dt); if (!this.alive) this.risen(); }
  die(by) { super.die(by); this.world.fx.towerDown(this); this.world.lane.lost(this, by); }
}

/** A tower shoots minions first and Kit after. Each shot in a row on the same champion hurts more. A champion who strikes ours in its reach is shot at once. */
export class Tower extends Structure {
  constructor(team, pos, kind = 'outer') { super(team, pos, RULES.tower, kind === 'outer' ? 'tower' : `${kind} tower`, { kind, label: `${kind} tower`, nextAt: 0, warm: 0, shotAt: -9, lockedAt: -9, barY: 830 }); }
  inReach(u) { return u.alive && dist(this.pos, u.pos) <= this.s.range + u.radius && this.world.visible(u, this.team); }
  update(dt) {
    super.update(dt); const s = this.s, w = this.world;
    if (!this.alive) { this.target = null; this.risen(); return; }
    const bully = w.units.find(u => u.isChampion && u.team !== this.team && this.now - (u.struckChampionAt ?? -9) < 0.3 && this.inReach(u)); if (bully && bully !== this.target && !this.target?.isChampion) { this.target = bully; this.warm = 0; this.lockedAt = this.now; this.nextAt = Math.max(this.nextAt, this.now + s.lock); }
    if (!this.target || !this.inReach(this.target)) {
      const near = w.units.filter(u => u.team !== this.team && !u.isStructure && !u.basicOnly && this.inReach(u)).sort((a, b) => (b.isMinion ?? 0) - (a.isMinion ?? 0) || dist(a.pos, this.pos) - dist(b.pos, this.pos));
      const t = near[0] ?? null; if (t) { this.lockedAt = this.now; this.nextAt = Math.max(this.nextAt, this.now + s.lock); } this.target = t; this.warm = 0;
    }
    if (this.target && this.now >= this.nextAt) this.shoot(this.target);
  }
  shoot(t) {
    const s = this.s, w = this.world, heat = this.warm; this.nextAt = this.now + 1 / s.attackSpeed; this.shotAt = this.now; if (t.isChampion) this.warm = Math.min(s.maxWarm, this.warm + 1);
    w.log('towerShot', { target: t.name, heat }); w.missile({ owner: this, target: t, speed: s.missile, kind: 'tower', onHit: () => { if (!t.alive) return; if (t.isMinion) w.damage(this, t, t.maxHp * t.s.fromTower, 'true', 'Tower'); else w.damage(this, t, s.ad * (1 + s.warmUp * heat), 'physical', 'Tower'); w.fx.laneHit('tower', t, this); } });
  }
  die(by) { super.die(by); this.target = null; this.world.fx.towerDown(this); this.world.note(this.team === 'red' ? 'Enemy tower destroyed' : 'Your tower has fallen'); this.world.lane.lost(this, by); }
}

/** Runs the lane: sends the waves, clears the fallen, keeps track of who stands in brush, heals champions at their base. */
export class Lane {
  constructor(world, map, { firstWave = RULES.firstWave, rebuild = true } = {}) {
    Object.assign(this, { world, map, wave: 0, nextWave: firstWave, rebuild, queue: [], slain: 0, brushAt: 0, match: null }); world.lane = this; world.systems.push(this);
    this.structures = map.towers.map(t => { const team = t.team === 'ally' ? 'blue' : 'red', at = { x: t.x, z: t.z }; return Object.assign(world.add(t.kind === 'crystal' ? new Crystal(team, at) : new Tower(team, at, t.kind)), { spot: t }); });
    this.towers = this.structures.filter(s => !s.isCrystal); for (const team of ['blue', 'red']) { const own = this.of(team); own.forEach((s, i) => s.front = own[i - 1] ?? null); }
  }
  /** A side's outer tower, inner tower and crystal, in the order they can fall. */
  of(team) { return this.structures.filter(s => s.team === team); }
  lost(s, by) { this.match?.lost(s, by); }
  /** From beside the crystal through the colonnade, round the own towers, up the middle in rows, round the enemy towers, to the enemy crystal. */
  route(team, side, x) { const f = team === 'blue' ? 1 : -1; const s = 330 * side, { outer: o, inner: i, gate, crystal } = this.map.lane; return [[260 * side, gate], [s, i + 280], [s, i - 280], [x, i - 650], [x, o + 700], [s, o + 280], [s, o - 280], [x, o - 700], [x, 700 - o], [s, 280 - o], [s, -280 - o], [x, -700 - o], [x, 650 - i], [s, 280 - i], [s, -280 - i], [260 * side, -gate], [200 * side, 260 - crystal]].map(([px, z]) => ({ x: px, z: z * f })); }
  sendWave() {
    this.wave++; const kinds = ['melee', 'melee', 'melee', ...(this.wave % RULES.siegeEvery === 0 ? ['siege'] : []), 'caster', 'caster', 'caster'], row = { melee: 0, caster: 0, siege: 0 }, now = this.world.time;
    kinds.forEach((kind, i) => { const n = row[kind]++, side = i % 2 ? 1 : -1, x = kind === 'siege' ? 0 : [0, -150, 150][n % 3]; for (const team of ['blue', 'red']) this.queue.push({ at: now + i * RULES.gap, kind, team, side, x }); }); this.world.log('wave', { n: this.wave });
  }
  fell(m, by) { if (by?.isChampion) { by.slain = (by.slain ?? 0) + 1; m.lastHit = true; if (by.team === 'blue') this.slain++; } this.match?.fell(m, by); }
  update(dt) {
    const w = this.world, now = w.time; if (this.match?.over) this.queue = []; else if (now >= this.nextWave) { this.nextWave += RULES.every; this.sendWave(); }
    this.queue = this.queue.filter(q => { if (now < q.at) return true; w.add(new Minion(q.kind, q.team, { x: 260 * q.side, z: (this.map.lane.crystal - 250) * (q.team === 'blue' ? 1 : -1) }, this.route(q.team, q.side, q.x), q.side, 1 + RULES.tougher * (this.wave - 1))); return false; });
    if (now >= this.brushAt) { this.brushAt = now + 0.05; for (const u of w.units) u.brush = u.isStructure || !this.map.brushAt ? -1 : this.map.brushAt(u.pos.x, u.pos.z); }
    for (const u of w.units) { if (u.isMinion && u.alive && !u.route.length && !u.target) u.gone = true; if (u.isChampion && u.alive && u.home && dist(u.pos, u.home) < RULES.rest.radius) { u.heal(u.maxHp * RULES.rest.heal * dt); u.resource = Math.min(u.maxResource, u.resource + u.maxResource * RULES.rest.heal * dt); } }
    if (w.units.some(u => u.gone || (u.isMinion && !u.alive && now - u.diedAt > RULES.corpse))) w.units = w.units.filter(u => !(u.gone || (u.isMinion && !u.alive && now - u.diedAt > RULES.corpse)));
  }
}
