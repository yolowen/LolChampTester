/** A short account of the match, kept while it runs: who hurt whom with what, and how often the enemy got away nearly dead. The page keeps the last ones (`lab.records`), so a match can be read afterwards. It changes nothing in the game. */
const LOW = 0.25, SAFE = 0.6, NEAR = 900;
export class Record {
  constructor(world, me, foe) { Object.assign(this, { world, me, foe, low: null, nextAt: 0, dealt: {}, taken: {}, healed: 0, nearlyDead: 0, gotAway: 0, levels: [] }); world.record = this; world.systems.push(this); }
  add(source, target, n, label) { const to = source === this.me && target === this.foe ? this.dealt : source === this.foe && target === this.me ? this.taken : null; if (to) to[label] = (to[label] ?? 0) + n; }
  update() {
    const { me, foe, world: w } = this, share = foe.hp / foe.maxHp;
    if (this.low === null && foe.alive && share < LOW && w.time - foe.lastHitAt < 1 && Math.hypot(me.pos.x - foe.pos.x, me.pos.z - foe.pos.z) < NEAR) { this.low = w.time; this.nearlyDead++; } else if (this.low !== null && !foe.alive) this.low = null; else if (this.low !== null && share > SAFE) { this.low = null; this.gotAway++; }
    if (w.time >= this.nextAt) { this.nextAt = w.time + 60; this.levels.push([me.level, foe.level, me.kills, foe.kills]); }
  }
  /** Plain numbers, to be stored. `levels`: once a minute, both levels and both kills. */
  sum() { const { me, foe, world: w } = this, round = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, Math.round(v)])); return { who: me.name, foe: foe.name, minutes: +(w.time / 60).toFixed(1), winner: w.match?.over?.winner ?? null, kills: me.kills, deaths: foe.kills, nearlyDead: this.nearlyDead, gotAway: this.gotAway, healed: Math.round(this.healed), dealt: round(this.dealt), taken: round(this.taken), bought: [{ ...me.had }, { ...foe.had }], levels: this.levels }; }
}
