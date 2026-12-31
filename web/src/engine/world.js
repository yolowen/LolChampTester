import { dist, fwd, segDist, along, deg } from './math.js';

/** Presentation calls (fx, sound, animation) go to this when there is no screen, so the rules run in plain Node tests. */
export const SILENT = new Proxy({}, { get: () => () => {} });
const MAX_STEP = 1 / 120;

export class World {
  constructor({ arena, fx = SILENT, audio = SILENT, random = Math.random }) {
    Object.assign(this, { arena, fx, audio, random });
    this.time = 0; this.units = []; this.projectiles = []; this.events = []; this.systems = []; this.notes = []; this.shrouds = []; this.options = { noCooldowns: false };
  }
  add(unit) { unit.world = this; this.units.push(unit); unit.onSpawn?.(); return unit; }
  log(type, data = {}) { this.events.push({ t: this.time, type, ...data }); if (this.events.length > 400) this.events.shift(); }

  /** Advance by one rendered frame, in small steps so timings do not depend on the frame rate. */
  advance(frameDt) {
    const dt = Math.min(frameDt, 0.1), n = Math.max(1, Math.ceil(dt / MAX_STEP - 1e-6));
    for (let i = 0; i < n; i++) this.step(dt / n);
  }
  step(dt) {
    this.time += dt;
    for (const s of this.systems) s.update(dt);
    for (const u of this.units) u.update(dt);
    for (const p of this.projectiles) p.update(dt);
    this.projectiles = this.projectiles.filter(p => !p.dead); if (this.shrouds.length) this.shrouds = this.shrouds.filter(z => this.time < z.until);
  }

  /** Everyone spells can hit. Towers and `basicOnly` units (Hadal's jelly) only take basic attacks, so they are left out here and found in `targets`. */
  enemies(of) { return this.units.filter(u => u.team !== of.team && u.alive && !u.isStructure && !u.basicOnly); }
  targets(of) { return this.units.filter(u => u.team !== of.team && u.alive && !u.locked && this.visible(u, of.team)); }
  /** Brush hides whoever stands in it until an enemy steps into the same patch, or for a second after they hurt someone. */
  visible(u, team) { return u.team === team || (!this.shrouded(u, team) && this.uncovered(u, team)); }
  /** A zone of darkness { team, pos, r, sight, until } hides its owner's side: nobody outside sees in, and inside only what is within `sight`. Hurting someone does not give them away. */
  shrouded(u, team) { return this.shrouds.some(z => z.team === u.team && dist(u.pos, z.pos) <= z.r && !this.units.some(o => o.team === team && o.alive && dist(o.pos, z.pos) <= z.r && dist(o.pos, u.pos) <= z.sight)); }
  uncovered(u, team) { return !(u.brush >= 0) || this.time < (u.revealedUntil ?? 0) || this.units.some(o => o.team === team && o.alive && o.brush === u.brush); }
  /** A line for the player, shown in the middle of the screen for a moment. */
  note(text) { this.notes.push({ text, at: this.time }); this.log('note', { text }); }
  inRadius(of, at, r) { return this.enemies(of).filter(u => dist(u.pos, at) <= r); }
  inCone(of, at, yaw, range, angle) {
    const f = fwd(yaw), c = Math.cos(deg(angle / 2));
    return this.enemies(of).filter(u => { const d = dist(u.pos, at); return d <= range && (d < 1 || ((u.pos.x - at.x) * f.x + (u.pos.z - at.z) * f.z) / d >= c); });
  }
  onSegment(of, a, b, halfWidth) { return this.enemies(of).filter(u => segDist(u.pos, a, b) <= halfWidth + u.radius); }

  /** League mitigation: damage x 100 / (100 + resist). Returns the damage dealt. */
  damage(source, target, amount, type = 'physical', label = '') {
    if (!target.alive || target.safe) return 0;
    const resist = type === 'physical' ? target.armor : type === 'magic' ? target.mr : 0;
    const dealt = amount * 100 / (100 + resist);
    if (source) source.revealedUntil = this.time + 1; if (source?.isChampion && target.isChampion) { source.struckChampionAt = this.time; for (const u of this.units) if (u.isMinion && u.team === target.team) u.help(source); } target.takeDamage(dealt, source); if (!source || source.isChampion || target.isChampion) this.fx.damageNumber(target, dealt, type);
    this.record?.add(source, target, dealt, label); this.log('damage', { target: target.name, dealt, kind: type, label, hp: target.hp });
    return dealt;
  }
  /** A shot that follows its target. The view reads `share` (0 at the muzzle, 1 at the target). */
  missile({ owner, target, speed, kind, onHit }) {
    const p = { pos: { ...owner.pos }, from: { ...owner.pos }, owner, target, kind, share: 0, dead: false, update: dt => {
      const left = dist(p.pos, target.pos), step = speed * dt; if (!target.alive && !target.isStructure && this.time - (target.diedAt ?? 0) > 0.6) { p.dead = true; return; }
      if (left <= step + 1) { p.pos = { ...target.pos }; p.share = 1; p.dead = true; onHit(); return; }
      const k = step / left; p.pos = { x: p.pos.x + (target.pos.x - p.pos.x) * k, z: p.pos.z + (target.pos.z - p.pos.z) * k }; p.share += (1 - p.share) * k;
    } }; this.projectiles.push(p); return p;
  }
  projectile({ owner, dir, speed, range, radius, onHit, view }) {
    const p = {
      pos: { ...owner.pos }, dir, travelled: 0, dead: false, update: dt => {
        const prev = { ...p.pos }, l = Math.min(speed * dt, range - p.travelled); p.pos = along(p.pos, dir, l); p.travelled += l;
        const hit = this.onSegment(owner, prev, p.pos, radius).sort((a, b) => dist(a.pos, prev) - dist(b.pos, prev))[0];
        if (hit) { onHit(hit); p.dead = true; } else if (p.travelled >= range) p.dead = true;
        view?.(p);
      },
    };
    this.projectiles.push(p); return p;
  }
}
