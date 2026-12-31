import { dist } from './math.js';

/** The rules of a match, on top of the lane (engine/lane.js): start, gold and levels, purchases, victory. Every number is here.
 *  Experience, gold and level steps are League's. Both sides begin at level 3, with Q, W and E, so there is something to do from the first wave. */
export const MATCH = {
  firstWave: 15, startLevel: 3, maxLevel: 18, bonusAd: 12, startGold: 350, income: 2, share: 1500,
  xp: { melee: 60, caster: 30, siege: 93 }, gold: { melee: 21, caster: 14, siege: 75 }, step: level => 180 + 100 * level,
  kill: { xp: level => 90 + 50 * level, gold: 300, first: 100 }, tower: { gold: 250, xp: 200 }, away: level => 6 + 1.6 * level,   // seconds until a fallen champion is back
  walls: { outer: 0.7, inner: 0.8, crystal: 0.8 },   // share of the lane's tower health: a match should take 10 to 15 minutes
  shop: { radius: 700, most: 6, dearer: 50 },
};
/** What gold buys, at your own base or while waiting to come back. */
export const GOODS = [
  { id: 'power', name: 'Power', text: '+14 attack damage', price: 350, give: { ad: 14 } },
  { id: 'guard', name: 'Guard', text: '+130 health, +9 armor, +7 magic resist', price: 350, give: { hp: 130, armor: 9, mr: 7 } },
  { id: 'haste', name: 'Haste', text: '+14 % attack speed, +9 move speed', price: 300, give: { attackSpeed: 0.14, moveSpeed: 9 } },
];
const FOE = { blue: 'red', red: 'blue' };

export class Match {
  constructor(world, lane, champions) {
    Object.assign(this, { world, lane, champions, over: null, began: world.time, first: false, told: 0 }); lane.match = this; world.match = this; world.systems.push(this); lane.nextWave = world.time + MATCH.firstWave;
    for (const c of champions) {
      Object.assign(c, { match: this, gold: MATCH.startGold, xp: 0, kills: 0, deaths: 0, slain: 0, had: {}, baseBonusAd: MATCH.bonusAd, fullOnRecall: false, points: 0 });
      for (const s of Object.values(c.slots)) s.rank = s.key === 'R' ? 0 : 1; c.level = MATCH.startLevel; c.respawnTime = MATCH.away(c.level); c.refresh(); c.hp = c.maxHp;
    }
    for (const s of lane.structures) s.hp = s.maxHp = Math.round(s.maxHp * MATCH.walls[s.isCrystal ? 'crystal' : s.kind]);
    world.note('Destroy the enemy crystal');
  }
  foe(c) { return this.champions.find(o => o.team !== c.team); }
  // ---- gold and levels ---------------------------------------------------------------------------------------------
  pay(c, gold, xp = 0, at = null) {
    if (gold) { c.gold += gold; if (at) this.world.fx.gold(at, gold, c); } if (!xp || c.level >= MATCH.maxLevel) return; c.xp += xp;
    while (c.level < MATCH.maxLevel && c.xp >= MATCH.step(c.level)) { c.xp -= MATCH.step(c.level); c.level++; c.points++; c.respawnTime = MATCH.away(c.level); c.refresh(); this.world.log('level', { who: c.name, level: c.level }); this.world.fx.levelUp(c); }
  }
  /** A minion fell: whoever struck last gets the gold, enemies of it close by get the experience. */
  fell(m, by) { if (this.over) return; for (const c of this.champions) if (c.team !== m.team) this.pay(c, c === by ? MATCH.gold[m.kind] : 0, c.alive && dist(c.pos, m.pos) < MATCH.share ? MATCH.xp[m.kind] : 0, m); }
  slain(c, by) {
    if (this.over) return; c.deaths++; const o = this.foe(c); if (!o) return; const theirs = by === o || this.world.time - (c.struckBy ?? -99) < 10;   // a champion who fell to a tower or minions soon after a fight still counts
    if (theirs) { o.kills++; this.pay(o, MATCH.kill.gold + (this.first ? 0 : MATCH.kill.first), MATCH.kill.xp(c.level), c); } const first = theirs && !this.first; if (theirs) this.first = true;
    this.world.log('slain', { who: c.team, first }); this.world.note(c.team === 'blue' ? 'You have been slain' : first ? 'First blood' : 'You have slain an enemy');
  }
  lost(s) {
    if (this.over) return; for (const c of this.champions) if (c.team !== s.team) this.pay(c, s.isCrystal ? 0 : MATCH.tower.gold, s.isCrystal ? 0 : MATCH.tower.xp);
    if (s.isCrystal) { this.over = { winner: FOE[s.team], at: this.world.time }; for (const u of this.world.units) u.safe = true; for (const c of this.champions) if (c.alive) c.stop(); this.world.log('over', { winner: this.over.winner }); }
  }
  // ---- the shop -------------------------------------------------------------------------------------------------
  canShop(c) { return !this.over && (!c.alive || dist(c.pos, c.home) < MATCH.shop.radius); }
  price(c, g) { return g.price + MATCH.shop.dearer * (c.had[g.id] ?? 0); }
  buy(c, id) {
    const g = GOODS.find(x => x.id === id), n = c.had[id] ?? 0; if (!g || n >= MATCH.shop.most || !this.canShop(c) || c.gold < this.price(c, g)) return false;
    c.gold -= this.price(c, g); c.had[id] = n + 1; for (const [k, v] of Object.entries(g.give)) c.bought[k] = (c.bought[k] ?? 0) + v; c.refresh(); this.world.log('buy', { who: c.name, id }); return true;
  }
  update(dt) {
    if (this.over) return; const t = this.world.time - this.began;
    for (const [i, [at, text]] of [[MATCH.firstWave - 8, 'Minions in 8 seconds'], [MATCH.firstWave, 'The minions are on their way']].entries()) if (this.told === i && t >= at) { this.told++; this.world.note(text); }
    for (const c of this.champions) {
      if (t > MATCH.firstWave) c.gold += MATCH.income * dt; const f = this.foe(c); if (f && c.hitBy === f && c.lastHitAt > (c.struckBy ?? -99)) c.struckBy = c.lastHitAt;
      if (!c.alive && c.countedAt !== c.diedAt) { c.countedAt = c.diedAt; this.slain(c, c.killer); }
    }
  }
}
