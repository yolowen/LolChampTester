import { Unit } from '../../engine/unit.js';
import { along, clamp, dirTo, dist } from '../../engine/math.js';
import { DATA as D } from './data.js';

/** The heart-jelly: the light Hadal takes into the depths. It floats where it is, answers his spells with its own half (champions/hadal/index.js), and swims back to his side by itself when he is too far away.
 *  Only basic attacks can touch it (`basicOnly`), and it cannot die: after a few blows its light goes out and it hides with him until it shines again. */
export class HeartJelly extends Unit {
  constructor(owner) {
    super({ name: 'Heart-jelly', team: owner.team, pos: owner.pos, radius: 60, hp: D.jelly.blows }); Object.assign(this, { owner, basicOnly: true, barY: 300, def: { figure: 'heartjelly' }, swim: null, does: null, relightAt: 0, moveSpeed: 0 });
  }
  get lit() { return this.alive; }
  /** 0 to 1: how close the thread is to pulling it along. */
  get tight() { return this.alive && this.owner.alive && !this.swim && !this.owner.zone ? clamp((dist(this.pos, this.owner.pos) - D.jelly.warn) / (D.jelly.reach - D.jelly.warn), 0, 1) : 0; }
  /** The thread that pulls it home falls silent when it is sent elsewhere, its light goes out, or he falls. */
  hush() { this.voice?.stop?.(); this.voice = null; }
  /** What it does just now, for the eye only: lance, burst, spin, clench. */
  act(name) { this.does = { name, from: this.now }; }
  /** How it looks, for view/heartjelly.js. dim: 1 while the deep sea lies over it (his ultimate). waits: how many keys wait for their second press. */
  figure() { const o = this.owner; return { tight: this.tight, owner: o, lit: this.alive, dim: o.zone ? 1 : 0, waits: o.waiting?.length ?? 0, does: this.does?.name ?? null, since: this.now - (this.does?.from ?? -99), stretch: this.alive ? clamp(dist(o.pos, this.pos) / D.jelly.reach, 0, 1) : 0, swims: !!this.swim, sent: !!this.swim && !this.swim.own }; }
  /** Beside him at once: at the start, after a recall, after a defeat, and when its light comes back. */
  join() { const o = this.owner, at = this.world.arena.nearestOpen(along(o.pos, { x: Math.sin(o.yaw + 2.2), z: Math.cos(o.yaw + 2.2) }, D.jelly.beside)); Object.assign(this.pos, at); this.hush(); this.swim = null; this.alive = true; this.hp = this.maxHp; this.world.log('jelly', { does: 'shine' }); }
  /** Swim to a place. `onPass(from, to)` sees every bit of the way. */
  send(to, speed, onPass = null) { this.hush(); this.swim = { to: { ...to }, speed, onPass, own: false }; }
  putOut(s = D.jelly.dark) { if (!this.alive) return; this.hush(); this.world.fx.hadal('putOut', this); this.alive = false; this.swim = null; this.relightAt = this.now + s; this.diedAt = this.now; this.world.log('jelly', { does: 'dark' }); }
  /** Every blow of a champion counts one, however strong it is. */
  takeDamage(n, source) { this.lastHitAt = this.now; if (!source?.isChampion) return; this.hp--; if (this.hp <= 0) this.putOut(); }
  die() {}
  update(dt) {
    const o = this.owner; this.moveSpeed = 0; if (!o.alive) return;
    if (!this.alive) { Object.assign(this.pos, o.pos); if (this.now >= this.relightAt) { this.join(); this.world.fx.hadal('relit', this); } return; }
    if (!this.swim && this.now - this.lastHitAt > 5 && this.hp < this.maxHp) this.hp = this.maxHp;   // left alone, it recovers
    if (!this.swim && !o.zone && dist(this.pos, o.pos) >= D.jelly.reach) { this.swim = { own: true, speed: D.jelly.follow, from: this.now }; this.world.log('jelly', { does: 'follow' }); this.world.fx.hadal('snap', this); this.voice = this.world.audio.play('tug', 0.2); }
    const s = this.swim; if (!s) return; const to = s.own ? o.pos : s.to, left = dist(this.pos, to), stop = s.own ? D.jelly.beside : 0, step = Math.min(s.speed * dt, Math.max(0, left - stop)), dir = dirTo(this.pos, to), was = { ...this.pos };
    if (dir) Object.assign(this.pos, along(this.pos, dir, step)); this.moveSpeed = s.speed; s.onPass?.(was, this.pos); if (left - step <= stop + 0.5) { if (s.own) { this.voice = null; this.world.audio.play('beside'); } this.swim = null; this.world.log('jelly', { does: 'there' }); }
  }
}
