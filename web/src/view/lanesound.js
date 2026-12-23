/** What the lane sounds like: which sound, when, how loud and from where. It only decides, `audio` plays. Sounds made by scripts/sfx_lane.mjs, chosen by yolowen 2026-12-22.
 *  A clash makes about 17 minion sounds a second. Equal ones keep a distance (GAP), and all of them step back while the champion's own sounds start (DUCK). */
const n = (name, count, beat, db) => ({ takes: Array.from({ length: count }, (_, i) => [`${name}${count > 1 ? '_' + (i + 1) : ''}.wav`, beat, -1]), db });
export const LANE_SFX = {   // like a champion's `sfx`: [file, time of its loudest moment (s), peak level (dBFS)], then its level in the game
  'hammer.hit': n('Hammer_hit', 3, 0.02, -19), 'monk.cast': n('Monk_cast', 2, 0.05, -23), 'monk.hit': n('Monk_hit', 2, 0.02, -20), 'turtle.fire': n('Turtle_fire', 1, 0.02, -13), 'turtle.hit': n('Turtle_hit', 1, 0.02, -14),
  'crumble.small': n('Crumble_small', 3, 0.02, -18), 'crumble.last': n('Crumble_last', 2, 0.02, -10), 'crumble.big': n('Crumble_big', 1, 0.02, -10),
  'tower.lock': n('Tower_lock', 1, 0.28, -11), 'tower.shot': n('Tower_shot', 1, 0.03, -11), 'tower.hit': n('Tower_hit', 1, 0.02, -7), 'tower.fall': n('Tower_fall', 1, 0.02, -3),   // the crash is 1.28 s after the burst, as on screen
};
export const GAP = { 'hammer.hit': 0.2, 'monk.cast': 0.34, 'monk.hit': 0.24, 'turtle.fire': 0.5, 'turtle.hit': 0.5, 'crumble.small': 0.09 }, DUCK = { db: -5, from: -0.04, to: 0.3 };
const HIT = { melee: 'hammer.hit', caster: 'monk.hit', siege: 'turtle.hit', tower: 'tower.hit' }, SHOT = { caster: 'monk.cast', siege: 'turtle.fire', tower: 'tower.shot' };
/** Full level near the champion, 1 dB quieter every 70 units, silent beyond 2100. Left and right follow the screen. */
export const heard = (from, ear) => { const d = Math.hypot(from.x - ear.x, from.z - ear.z); return d > 2100 ? null : { db: -Math.max(0, d - 350) / 70, pan: Math.max(-0.8, Math.min(0.8, (from.x - ear.x) / 1100)) }; };

export class LaneSound {
  constructor(audio, random = Math.random) { this.audio = audio; this.random = random; this.clear(); }
  clear() { this.last = {}; this.aimed = false; this.ear = null; this.time = 0; }
  put(key, pos, { lead = 0, more = 0 } = {}) {
    const h = this.ear && heard(pos, this.ear), gap = GAP[key]; if (!h || this.time - (this.last[key] ?? -9) < (gap ?? 0)) return; this.last[key] = this.time;
    this.audio.play(key, lead, gap ? 0.95 + 0.1 * this.random() : 1, { db: h.db + more + (gap && this.audio.busy(DUCK.from, DUCK.to) ? DUCK.db : 0), pan: h.pan });
  }
  /** A blow or a shot lands. */
  hit(kind, target) { this.at(target); this.put(HIT[kind], target.pos, { more: kind === 'tower' && target.isChampion ? 3 : 0 }); }
  towerDown(u) { this.at(u); this.put('tower.fall', u.pos); }
  at(u) { this.time = u.now ?? this.time; }
  /** Once a frame: shots that left, soldiers that broke, a tower that has just picked the champion. */
  update(world, kit) {
    this.time = world.time; this.ear = kit.pos;
    for (const p of world.projectiles) if (SHOT[p.kind] && !p.heard) { p.heard = true; this.put(SHOT[p.kind], p.owner.pos); }
    for (const u of world.units) if (u.isMinion && !u.alive && !u.heard) { u.heard = true; if (u.lastHit) this.put('crumble.last', u.pos); if (u.kind === 'siege') this.put('crumble.big', u.pos); else if (!u.lastHit) this.put('crumble.small', u.pos); }
    const on = world.lane.towers.some(t => t.target === kit); if (on && !this.aimed) this.put('tower.lock', kit.pos, { lead: 0.28, more: 3 }); this.aimed = on;   // a warning for the player: always at full level
  }
}
