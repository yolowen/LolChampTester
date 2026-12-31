import { along, clamp, dirTo, dist } from './math.js';

/** The computer player. It gives a champion the same orders a person can (move, attack, press a key at a point), so any champion can be the opponent.
 *  It farms last hits behind its own minions, trades when that looks good, goes home when low or rich, dives when the foe is nearly dead, and takes towers behind a wave.
 *  A champion may bring its own `plan(foe, mood)`: which key to press now. */
export const SKILL = {
  gentle: { name: 'Gentle', react: 0.5, slip: 0.4, nerve: -0.18, gap: 2.6, trade: 1.8, rest: 7 },
  fair: { name: 'Fair', react: 0.28, slip: 0.18, nerve: 0, gap: 1.1, trade: 2.8, rest: 4.5 },
  fierce: { name: 'Fierce', react: 0.16, slip: 0.05, nerve: 0.12, gap: 0.4, trade: 4, rest: 2.5 },
};
const SEES = 1500, BUYS = ['power', 'guard', 'haste'], softened = (n, armor) => n * 100 / (100 + armor);

export class Rival {
  constructor(world, me, skill = 'fair') { Object.assign(this, { world, me, s: SKILL[skill], f: me.team === 'red' ? 1 : -1, next: 0, state: 'farm', side: 1, swayAt: 0, castAt: 0, tradeUntil: 0, restUntil: 0, buys: 0, hitGuess: 1 }); world.systems.push(this); }
  get match() { return this.world.match; }
  /** How far up the lane something is, seen from this side: 0 in the middle, larger toward the foe. */
  up(u) { return (u.pos ?? u).z * this.f; }
  at(up, x) { return { x, z: up * this.f }; }
  go(p, near = 110) { const o = this.me.order; if (dist(this.me.pos, p) < 40) { if (o) this.me.stop(); return; } if (o?.type === 'move' && dist(o.to, p) < near) return; this.me.orderMove(p); }
  hit(u) { if (this.me.order?.target !== u) this.me.orderAttack(u); }

  update() {
    const { world: w, me, s } = this, m = this.match, now = w.time; if (!m || m.over || now < this.next) return; this.next = now + s.react * (0.75 + 0.5 * w.random());
    for (const k of ['R', 'Q', 'E', 'W']) me.learn(k); this.shop(); if (!me.alive) { this.state = 'farm'; return; }
    if (me.action || me.stunned || me.atk.stage === 1) return;   // busy: decide when it is over
    const foe = m.foe(me), seen = foe?.alive && w.visible(foe, me.team) && dist(me.pos, foe.pos) < SEES ? foe : null, view = this.look(seen); this.view = view;
    if (this.home(view, seen)) return; if (this.fight(view, seen)) return; if (this.farm(view, seen, true)) return; if (this.pester(view, foe)) return; if (this.siege(view, seen)) return; if (this.farm(view, seen)) return; this.hold(view, seen);
  }
  shop() { const m = this.match; for (let i = 0; i < 3; i++) if (m.canShop(this.me)) for (let k = 0; k < 3; k++) if (m.buy(this.me, BUYS[(this.buys + k) % 3])) { this.buys++; break; } }

  /** Everything the decisions need, once per thought. */
  look(foe) {
    const { world: w, me } = this, lane = w.lane, own = [], theirs = []; for (const u of w.units) if (u.isMinion && u.alive) (u.team === me.team ? own : theirs).push(u);
    const wall = lane.of(me.team === 'red' ? 'blue' : 'red').find(t => t.alive), keep = lane.of(me.team).find(t => t.alive && !t.isCrystal) ?? lane.of(me.team).at(-1), front = own.reduce((a, u) => this.up(u) > a ? this.up(u) : a, -1e9);
    const reach = wall && !wall.isCrystal ? wall.s.range + me.radius + 60 : 0, tanks = wall ? own.filter(u => dist(u.pos, wall.pos) < wall.s?.range + 40).length : 0, share = me.hp / me.maxHp;
    let mood = 0; if (foe) {
      const hurt = (a, b) => (a.ad * a.attackSpeed * 0.8) * 100 / (100 + b.armor) + 25 + 6 * a.level, last = (a, b) => (a.hp + a.shield) / hurt(b, a), near = l => l.filter(u => dist(u.pos, foe.pos) < 550).length;
      mood = 0.5 + 0.45 * Math.log2(last(me, foe) / last(foe, me)) + 0.05 * (near(own) - near(theirs)) + this.s.nerve - 0.35 * Math.max(0, 0.45 - share); if (dist(foe.pos, keep.pos) < 800) mood += 0.25;
    }
    return { own, theirs, wall, keep, front, reach, tanks, share, mood, guarded: p => reach && dist(p, wall.pos) < reach };
  }
  /** What the spells that are ready and three blows would do to the foe. */
  burst(foe) { const { me } = this, spell = k => me.slots[k]?.rank && me.canCast(k) && me.powers ? me.powers(k) : 0; return softened(spell('Q') + spell('E') + spell('R') + 2.4 * me.ad, foe.armor); }

  /** What the foe could do at once: its blows and, roughly, its spells. */
  danger(foe) { return softened(3 * foe.ad + 70 + 32 * foe.level, this.me.armor) - this.me.shield; }

  // Low, or rich with nothing to do: walk out of danger, recall, buy, come back whole.
  home(v, foe) {
    const { me, world: w } = this, low = v.share < 0.28 + (foe && v.mood < 0.3 ? 0.1 : 0) || (foe && foe.hp > me.hp && dist(me.pos, foe.pos) < 900 && me.hp < this.danger(foe) * (0.95 - this.s.slip)), rich = !foe && ((me.gold > 900 && v.share < 0.7) || me.gold > 1500);
    if (this.state !== 'home') { if (!(low || rich) || (foe && this.burst(foe) > foe.hp * 1.1 && dist(me.pos, foe.pos) < 500 && !v.guarded(foe.pos))) return false; this.state = 'home'; }
    const there = dist(me.pos, me.home) < 500; if (there && v.share > 0.95) { this.state = 'farm'; return false; } if (there) { this.go(me.home); return true; }
    const chased = (foe && dist(foe.pos, me.pos) < 1150) || w.time - me.lastHitAt < 1.2 || v.theirs.some(u => dist(u.pos, me.pos) < 650); if (me.recallEnds) return true;
    if (!chased && this.up(me) < this.up(v.keep) + 200) { me.recall(); if (me.recallEnds) return true; }
    if (foe && dist(foe.pos, me.pos) < 340 && !v.guarded(me.pos) && foe.moveSpeed * foe.pace >= me.moveSpeed * me.pace * 0.98 && dist(me.pos, v.keep.pos) > 750) { if (!this.spell(foe, 1)) this.hit(foe); return true; }   // caught by someone faster: turn and fight
    if (foe && dist(foe.pos, me.pos) < 450 && w.time > this.castAt && me.canCast('E')) { this.cast('E', me.home); return true; } this.go(me.home, 500); return true;
  }
  cast(key, at) { this.me.cursor = { x: at.x, z: at.z }; this.me.press(key); this.castAt = this.world.time + this.s.gap; }

  fight(v, foe) {
    const { me, world: w, s } = this, now = w.time; if (!foe) return false; const d = dist(me.pos, foe.pos), kill = this.burst(foe) > foe.hp + foe.shield, dive = v.guarded(foe.pos);
    if (dive && !(kill && v.share > 0.5 && (v.wall.target?.isMinion || v.share > 0.7))) { if (d < 520) this.spell(foe, v.mood - 0.3); return false; }
    const keen = kill ? 1 : v.mood; if (d < 300 && now - (me.struckBy ?? -9) < 1 && keen > 0.38 && now > this.tradeUntil) this.tradeUntil = now + 1.2;   // struck up close: strike back
    if (now > this.tradeUntil && !(keen > 0.8) && now < this.restUntil) { this.spell(foe, v.mood - 0.2); return false; }
    if (now > this.tradeUntil) { if (keen < 0.52 || d > (kill ? 900 : 650)) { if (d < 560) this.spell(foe, v.mood); return false; } this.tradeUntil = now + s.trade; this.restUntil = this.tradeUntil + s.rest; w.log('rival', { does: kill ? dive ? 'dive' : 'finish' : 'trade' }); }
    if (d > 1000 || (keen < 0.3 && !kill)) { this.tradeUntil = 0; return false; } if (!this.spell(foe, kill ? 1 : v.mood + 0.15)) this.hit(foe); return true;
  }
  /** A companion the foe has left within reach (Hadal's jelly): strike it, unless the foe itself is close or a tower watches. */
  pester(v, foe) { const { me, world: w } = this, p = foe?.pet; if (!p?.alive || !w.visible(p, me.team) || dist(me.pos, p.pos) > 420 || v.guarded(p.pos) || v.share < 0.4 || (foe.alive && dist(me.pos, foe.pos) < 350)) return false; this.hit(p); return true; }
  spell(foe, mood) {
    const { me, world: w } = this; if (w.time < this.castAt) return false; let p = me.plan?.(foe, mood);
    if (!me.plan && mood > 0.3) for (const k of ['R', 'Q', 'W', 'E']) { const r = me.ability(k)?.range?.r ?? 0; if (dist(me.pos, foe.pos) < r * 0.9 && me.canCast(k)) { p = { key: k, at: foe.pos }; break; } }
    if (!p) return false; this.cast(p.key, p.at); return true;
  }

  // Last hits: strike when the blow will land on what is left after our own minions have done theirs.
  farm(v, foe, sure = false) {   // sure: only what dies to this blow
    const { me, world: w, s } = this, near = v.theirs.filter(u => dist(u.pos, me.pos) < 850 && (!v.guarded(u.pos) || v.tanks >= 2)); if (!near.length) return false; const wind = me.def.attack.hit / Math.min(1.6, me.def.attack.length * me.attackSpeed);
    const push = !foe && v.own.length >= v.theirs.length; let best = null, soon = null;
    for (const u of near) {
      const walk = Math.max(0, dist(u.pos, me.pos) - me.reach(u)) / me.moveSpeed, t = walk + wind + Math.max(0, me.atk.nextAt - w.time), bite = v.own.reduce((n, o) => o.target === u ? n + o.s.ad * o.s.attackSpeed : n, 0), left = u.hp - bite * t;
      if (left <= 0) continue; if (left <= me.ad * this.hitGuess && (!best || u.hp < best.hp)) best = u; else if (left < me.ad * 1.5 + bite * 1.6 && (!soon || u.hp < soon.hp)) soon = u;
    }
    if (best) { this.hit(best); this.hitGuess = 1 + s.slip * (w.random() * 1.7 - 0.7); return true; } if (sure) return false;
    if (push) { const u = near.sort((a, b) => a.hp - b.hp)[0]; if (this.spellAtWave(near)) return true; this.hit(u); return true; }
    if (soon && !(foe && v.mood < 0.25 && dist(foe.pos, soon.pos) < 350)) { const d = dirTo(soon.pos, me.pos) ?? { x: 0, z: -this.f }; if (dist(soon.pos, me.pos) > me.reach(soon) - 10) this.go(along(soon.pos, d, me.reach(soon) - 25), 60); else if (me.order) me.stop(); return true; }
    return false;
  }
  spellAtWave(near) { const { me, world: w } = this, r = me.ability('Q')?.range?.r ?? 0; if (w.time < this.castAt || near.length < 3 || !me.canCast('Q')) return false; const u = near.find(n => dist(n.pos, me.pos) < r * 0.6); if (!u) return false; this.cast('Q', u.pos); return true; }

  /** Behind a wave: take the tower, or the crystal. Late in a match and unwatched it takes a few shots itself. */
  siege(v, foe) { const { me } = this, t = v.wall; if (!t || (foe && v.mood < 0.45)) return false; if (!t.isCrystal && (t.target === me ? v.share < 0.55 || foe : v.tanks < 1 && (foe || v.share < 0.8 || me.maxHp < 1500))) return false; if (dist(me.pos, t.pos) > 1500 || (t.isCrystal && v.own.length < 1 && foe)) return false; this.hit(t); return true; }

  /** Nothing to do: stand behind the front of the own wave, a little to the side, never still for long, never in reach of a tower that would shoot. */
  hold(v, foe) {
    const { me, world: w } = this, now = w.time; if (now > this.swayAt) { this.swayAt = now + 1.2 + 1.8 * w.random(); this.side = clamp(this.side + (w.random() - 0.5) * 1.6, -1, 1); }
    const post = this.up(v.keep) + 180; let up = v.front > post - 600 ? v.front - 240 : post; if (foe) up = Math.min(up, this.up(foe) - (v.mood > 0.45 ? 330 : 620)); if (v.reach && v.tanks < 2) up = Math.min(up, this.up(v.wall) - v.reach - 60);
    if (v.wall?.target === me) up = this.up(me) - 400; this.go(this.at(Math.max(up, this.up(v.keep) - 350), this.side * 260), 90);
  }
}
