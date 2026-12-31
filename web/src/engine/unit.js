import { along, dirTo, dist } from './math.js';

/** Anything on the map with health. */
export class Unit {
  constructor({ name, team, pos, radius = 45, hp = 1000, armor = 0, mr = 0, isChampion = false }) {
    Object.assign(this, { name, team, radius, armor, mr, isChampion }); this.pos = { ...pos }; this.home = { ...pos };
    this.maxHp = this.hp = hp; this.yaw = 0; this.alive = true; this.height = 0; this.lastHitAt = -99;
    this.stunnedUntil = 0; this.rootedUntil = 0; this.slowedUntil = 0; this.slowBy = 0; this.blindUntil = 0; this.shields = []; this.knockFrom = 0; this.knockUntil = 0; this.shove = null;
  }
  get now() { return this.world.time; }
  get airborne() { return this.now < this.knockUntil; }
  get stunned() { return this.now < this.stunnedUntil || this.airborne || !!this.shove; }
  get rooted() { return this.now < this.rootedUntil; }
  /** Share of move speed left: 1 when not slowed. */
  get pace() { return this.now < this.slowedUntil ? 1 - this.slowBy : 1; }
  get shield() { return this.shields.reduce((n, s) => n + (this.now < s.until ? s.amount : 0), 0); }
  root(s) { this.rootedUntil = Math.max(this.rootedUntil, this.now + s); this.world.log('root', { target: this.name, s }); }
  slow(by, s, quiet = false) { this.slowBy = this.now < this.slowedUntil ? Math.max(this.slowBy, by) : by; this.slowedUntil = Math.max(this.slowedUntil, this.now + s); if (!quiet) this.world.log('slow', { target: this.name, by, s }); }
  /** Blinded: basic attacks miss, spells still work. */
  get blinded() { return this.now < this.blindUntil; }
  blind(s) { this.blindUntil = Math.max(this.blindUntil, this.now + s); this.world.log('blind', { target: this.name, s }); }
  addShield(amount, s) { this.shields.push({ amount, until: this.now + s }); }
  stun(s) { this.stunnedUntil = Math.max(this.stunnedUntil, this.now + s); this.world.log('stun', { target: this.name, s }); }
  knockUp(s) { this.knockFrom = this.now; this.knockUntil = this.now + s; this.world.log('knockup', { target: this.name, s }); }
  /** Slide `far` units along `dir` in `s` seconds, fast at first; walls stop it. The unit cannot act meanwhile. */
  push(dir, far, s) { this.shove = { from: { ...this.pos }, dir, far: this.world.arena.sweep(this.pos, dir, far, this.radius), t0: this.now, s }; this.world.log('push', { target: this.name, far: this.shove.far }); }
  takeDamage(n, source) {
    this.shields = this.shields.filter(s => this.now < s.until && s.amount > 0).sort((a, b) => a.until - b.until);   // the one that ends first is used first
    for (const s of this.shields) { const cut = Math.min(n, s.amount); s.amount -= cut; n -= cut; }
    this.hp = Math.max(0, this.hp - n); this.lastHitAt = this.now; this.hitBy = source; if (this.hp <= 0) this.die(source); }
  heal(n) { this.hp = Math.min(this.maxHp, this.hp + n); }
  die(by) { this.alive = false; this.shove = null; this.killer = by; this.diedAt = this.now; this.world.log('death', { target: this.name }); by?.onSlay?.(this); }
  update() {
    if (this.shove) { const p = this.shove, k = Math.min(1, (this.now - p.t0) / p.s); Object.assign(this.pos, along(p.from, p.dir, p.far * (1 - (1 - k) ** 2))); if (k >= 1) { this.shove = null; this.pushedAt = this.now; } }
    const t = (this.now - this.knockFrom) / (this.knockUntil - this.knockFrom); this.height = this.airborne ? 600 * t * (1 - t) : 0; }
}

/** Practice target: resets its health 5 s after the last hit, comes back 5 s after dying, walks back to its place half a second after a push. */
export class Dummy extends Unit {
  constructor(o) { super({ hp: 1000, armor: 40, mr: 32, team: 'red', ...o }); }
  update(dt) {
    super.update(dt);
    if (!this.alive) { if (this.now - this.diedAt >= 5) { this.alive = true; this.hp = this.maxHp; } return; }
    if (this.pushedAt !== undefined && !this.stunned && !this.rooted && this.now - this.pushedAt > 0.5) {
      const d = dirTo(this.pos, this.home), l = dist(this.pos, this.home), step = 325 * this.pace * dt; if (!d || l <= step) { Object.assign(this.pos, this.home); this.pushedAt = undefined; } else Object.assign(this.pos, along(this.pos, d, step));
    }
    if (this.now - this.lastHitAt > 5) this.heal(this.maxHp * 0.25 * dt);
  }
}
