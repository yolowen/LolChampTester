// The stone guardian: the opponent of the 1v1 match, a champion-sized statue of the enemy temple. Three attacks that are easy to read: each shows on the ground where it will land before it does.
// Not in the champion picker, only among the opponents. Its body is drawn by view/guardian.js, its decisions are made by engine/rival.js.
import { Champion } from '../../engine/champion.js';
import { along, dist } from '../../engine/math.js';

export const DATA = {
  Q: { cooldown: [9, 8.5, 8, 7.5, 7], windup: 0.6, length: 620, width: 75, speed: 1500, damage: [75, 110, 145, 180, 215], ad: 0.6, slow: 0.3, slowFor: 1.5, rest: 0.5 },
  W: { cooldown: [16, 15, 14, 13, 12], shield: [90, 145, 200, 255, 310], lasts: 3 },
  E: { cooldown: [15, 14, 13, 12, 11], brace: 0.35, range: 560, speed: 950, width: 70, damage: [70, 105, 140, 175, 210], ad: 0.5, stun: 0.6, shove: 130, rest: 0.3 },
  R: { cooldown: [70, 60, 50], windup: 1, radius: 400, damage: [220, 330, 440], ad: 0.8, knockUp: 0.9, rest: 0.6 },
};
const D = DATA;

export class Guardian extends Champion {
  /** What the body is doing, for view/guardian.js. */
  act(name, T) { this.doing = { name, from: this.now, T }; }
  figure() {
    const d = this.doing, t = this.now - (d?.from ?? -99); if (!this.alive) return { name: 'die', t: this.now - this.diedAt, T: 1.4 }; if (d && t < d.T) return { name: d.name, t, T: d.T };
    if (this.stunned) return { name: 'stunned', t: 0, T: 1 }; return { name: this.moving ? 'walk' : 'idle', t: 0, T: 1 };
  }
  onSpawn() { this.act('spawn', 1); }
  /** Its sounds come from where it stands. One that announces a blow stops when the blow is stopped. */
  say(key, lead) { this.voiced = this.world.fx.voice(this, key, lead); }
  hush() { this.voiced?.stop?.(); this.voiced = null; }
  startAttack(o) { super.startAttack(o); const a = this.atk; this.act(a.last, a.endAt - a.start); this.say('stone.hit', a.hitAt - this.now); }
  cancelWindup() { super.cancelWindup(); this.doing = null; this.hush(); }
  onInterrupt() { this.doing = null; this.hush(); this.world.fx.warnOff(this); }
  onDeath() { super.onDeath(); this.hush(); this.world.fx.warnOff(this); this.say('stone.fall', 0.05); }
  onAttackHit(t) { this.world.fx.stoneHit(this, t); }

  // Q, Breaking Line: raise the fist, slam it down, and a crack runs forward.
  *breakingLine({ dir }) {
    const q = D.Q, w = this.world, from = { ...this.pos }, struck = new Set(); this.face(dir); this.act('slam', q.windup + q.rest); w.fx.warnLine(this, from, dir, q.length, q.width, q.windup); this.say('stone.slam', q.windup); yield* this.wait(q.windup);
    w.fx.crack(this, from, dir, q.length, q.width, q.length / q.speed); let gone = 0; const t0 = this.now;
    while (gone < q.length) {   // the crack is as fast as it looks
      const next = Math.min(q.length, (this.now - t0) * q.speed + 60); for (const t of w.onSegment(this, along(from, dir, gone), along(from, dir, next), q.width)) if (!struck.has(t)) { struck.add(t); w.damage(this, t, this.at('Q', q.damage) + q.ad * this.bonusAd, 'physical', 'Breaking Line'); t.slow(q.slow, q.slowFor); w.fx.label(t, 'Slowed'); } gone = next; if (gone < q.length) yield;
    }
    yield* this.wait(Math.max(0, q.rest - q.length / q.speed));
  }
  // W, Standing Stone: a short shield.
  standingStone() { this.addShield(this.at('W', D.W.shield) + 0.06 * this.maxHp, D.W.lasts); this.world.fx.stoneSkin(this, D.W.lasts); }
  // E, Charge: lean in, then run in a straight line; the first champion in the way is shoved and stunned. Walls stop it.
  *charge({ dir, dist: far }) {
    const e = D.E, w = this.world; this.face(dir); const length = w.arena.sweep(this.pos, dir, Math.max(260, Math.min(e.range, far + 120)), 55), T = length / e.speed; this.act('charge', e.brace + T); w.fx.warnLine(this, { ...this.pos }, dir, length, e.width, e.brace); this.say('stone.charge', e.brace); yield* this.wait(e.brace);
    const from = { ...this.pos }, t0 = this.now; let hit = null;
    for (;;) {
      const prev = { ...this.pos }, gone = Math.min(length, (this.now - t0) * e.speed); Object.assign(this.pos, along(from, dir, gone)); w.fx.chargeDust(this);
      hit = w.onSegment(this, prev, this.pos, e.width).filter(t => t.isChampion && t.height < 60)[0]; if (hit || gone >= length) break; yield;
    }
    if (hit) { w.damage(this, hit, this.at('E', e.damage) + e.ad * this.bonusAd, 'physical', 'Charge'); hit.push(dir, e.shove, 0.2); hit.stun(e.stun); w.fx.stoneHit(this, hit, true); }
    this.act('attack1', 0.35); yield* this.wait(e.rest);
  }
  // R, Quake: rise for a whole second, then come down on everyone around.
  *quake() {
    const r = D.R, w = this.world; this.act('quake', r.windup + r.rest); w.fx.warnCircle(this, r.radius, r.windup); this.say('stone.quake', r.windup); yield* this.wait(r.windup);
    w.fx.quake(this, r.radius); for (const t of w.inRadius(this, this.pos, r.radius)) { w.damage(this, t, this.at('R', r.damage) + r.ad * this.bonusAd, 'physical', 'Quake'); t.knockUp(r.knockUp); } yield* this.wait(r.rest);
  }
  /** Raw damage of one spell now, for the computer player's sums. */
  powers(k) { const d = D[k]; return d.damage ? this.at(k, d.damage) + d.ad * this.bonusAd : 0; }
  /** What the computer player should press now, if anything: { key, at }. `foe` is the enemy champion, `mood` how willing it is to fight (0 to 1). */
  plan(foe, mood) {
    const d = dist(this.pos, foe.pos), lead = s => ({ x: foe.pos.x + (foe.moving ? Math.sin(foe.yaw) * foe.moveSpeed * s : 0), z: foe.pos.z + (foe.moving ? Math.cos(foe.yaw) * foe.moveSpeed * s : 0) }), held = foe.stunned || foe.rooted || this.now < foe.slowedUntil;
    if (d < D.R.radius * (held ? 0.85 : 0.6) && mood > 0.5 && this.canCast('R')) return { key: 'R', at: foe.pos };
    if (d < D.E.range && d > 230 && mood > 0.55 && this.canCast('E')) return { key: 'E', at: lead(0.3) };
    if (d < D.Q.length - 60 && mood > 0.2 && this.canCast('Q')) return { key: 'Q', at: lead(0.45) };
    if (d < 420 && this.now - this.lastHitAt < 0.6 && this.canCast('W')) return { key: 'W', at: foe.pos }; return null;
  }
}

export default {
  id: 'guardian', name: 'Stone Guardian', title: 'keeper of the enemy temple', Class: Guardian, figure: 'guardian', falls: 'stone',
  stats: { hp: 760, armor: 42, mr: 38, ad: 86, attackSpeed: 0.72, moveSpeed: 335, attackRange: 185, radius: 65, hpRegen: 1.7, growth: { hp: 185, ad: 9, armor: 5, mr: 2.6, attackSpeed: 0.022 } },
  attack: { length: 0.9, hit: 0.342, clips: ['attack1', 'attack2'], fadeIn: 0.1, restFade: 0.2 },
  abilities: {
    Q: { name: 'Breaking Line', text: 'Slams the ground: a crack runs forward, hurts and slows.', cooldown: D.Q.cooldown, range: { r: D.Q.length }, cast(a) { return this.breakingLine(a); } },
    W: { name: 'Standing Stone', text: 'A short shield.', cooldown: D.W.cooldown, cast() { return this.standingStone(); } },
    E: { name: 'Charge', text: 'Runs in a straight line. The first champion hit is shoved and stunned.', cooldown: D.E.cooldown, range: { r: D.E.range }, cast(a) { return this.charge(a); } },
    R: { name: 'Quake', text: 'Rises for a second, then slams down on everyone around.', cooldown: D.R.cooldown, range: { r: D.R.radius }, cast() { return this.quake(); } },
  },
  sfx: {   // made by scripts/sfx_world.mjs, yolowen 2026-12-23; [file, loudest moment, peak], level in the game
    'stone.step': { takes: [1, 2, 3].map(i => [`Step_${i}.wav`, 0.03, -1]), db: -16 }, 'stone.hit': { takes: [1, 2].map(i => [`Hit_${i}.wav`, 0.1, -1]), db: -9 }, 'stone.slam': { takes: [['Slam.wav', 0.6, -1]], db: -5 },
    'stone.charge': { takes: [['Charge.wav', 0.35, -1]], db: -9 }, 'stone.quake': { takes: [['Quake.wav', 1, -1]], db: -2 }, 'stone.fall': { takes: [['Fall.wav', 0.05, -1]], db: -4 },
  },
};
