import { FALL } from '../maps/garden.js';
import { heard } from './lanesound.js';
import { RULES } from '../engine/lane.js';
/** What the world and the match sound like: the garden, the water, Kit's paws, horns, gold, levels, towers won and lost, the end, pings, and the stone guardian's voice.
 *  It only decides, `audio` plays. Made by scripts/sfx_world.mjs; yolowen took the first take of each group on 2026-12-23. Levels are those of the listening page,
 *  except footsteps and horns: yolowen found both too loud and too often in play, so steps are 6 dB down and half as many, horns 4 to 6 dB down, and only a wave with a siege minion gets one. */
const n = (name, count, beat, db) => ({ takes: Array.from({ length: count }, (_, i) => [`${name}${count > 1 ? '_' + (i + 1) : ''}.wav`, beat, -1]), db });
export const WORLD_SFX = {   // [file, time of its loudest moment (s), peak level], then its level in the game
  garden: n('Garden_bed', 1, 0, -25), water: n('Water_fall', 1, 0, -15), 'step.stone': n('Step_stone', 4, 0.035, -21), 'step.grass': n('Step_grass', 4, 0.035, -18),
  horn: n('Wave_horn', 1, 0.05, -19), begin: n('Match_begin', 1, 0.05, -13), gold: n('Gold', 3, 0.03, -11), level: n('Level_up', 1, 0.55, -11), ready: n('Ready', 1, 0.03, -15), slain: n('Slain', 1, 0.1, -13),
  'tower.won': n('Tower_won', 1, 0.1, -12), 'tower.lost': n('Tower_lost', 1, 0.1, -14), victory: n('Victory', 1, 0.1, -7), defeat: n('Defeat', 1, 0.1, -9), low: n('Low_health', 1, 0.03, -15), 'ping.way': n('Ping_way', 1, 0.03, -11), 'ping.danger': n('Ping_danger', 1, 0.03, -11),
};
const HORNS = ['begin', 'horn', 'slain', 'tower.won', 'tower.lost'], REST = 10;   // a wave's horn keeps quiet this long (s) after any other horn
export const LOW = { share: 0.25, every: 1.05 }, STONE_STEPS = [0, 0.5];
const HERE = { db: 0, pan: 0 }, KEYS = ['Q', 'W', 'E', 'R'];

const FOE = 'foe.';
/** An opponent's sounds under names of their own, so that they never replace the player's: Borea and Hadal both have a `strike` and a `land`. */
export const foeSounds = sfx => Object.fromEntries(Object.entries(sfx ?? {}).map(([k, s]) => [FOE + k, s]));

export class WorldSound {
  /** `gait(unit)`: where in its step a walking body is, { at: 0 to 1, falls: [when a foot lands] }, or null when it is not walking on the ground. `ground(x, z)`: 'stone' or 'grass'. */
  constructor(audio, { gait = () => null, ground = () => 'stone', random = Math.random } = {}) { Object.assign(this, { audio, gait, ground, random }); this.clear(); }
  clear() { this.ear = null; this.was = null; this.time = 0; this.phase = new Map(); this.beat = -9; this.pings = []; this.blown = -99; }
  /** Out in the world: quieter with distance, left and right as on screen. */
  put(key, pos, { lead = 0, more = 0, rate = 1 } = {}) { const h = this.ear && heard(pos, this.ear); return h ? this.audio.play(key, lead, rate, { db: h.db + more, pan: h.pan }) : undefined; }
  tell(key, lead = 0) { if (HORNS.includes(key)) this.blown = this.time; return this.audio.play(key, lead, 1, HERE); }
  /** A champion's own sound, only if the player can see it. Returns a handle that can stop it. */
  voice(u, key, lead = 0) { return u.world.visible(u, 'blue') ? this.put(key, u.pos, { lead }) : undefined; }
  /** For an opponent that is also a playable champion: takes the same calls as the player's own sounds, and plays them from where it stands. Only what the player can see is heard. */
  outlet(u) { return { play: (key, lead = 0, rate = 1) => { const at = u.heardAt ?? (u.world.visible(u, 'blue') ? u.pos : null); return at ? this.put(FOE + key, at, { lead, rate }) : undefined; } }; }
  ping(kind, pos) { const now = this.time; this.pings = this.pings.filter(t => now - t < 4); if (this.pings.length >= 3) return false; this.pings.push(now); this.tell('ping.' + kind); return true; }

  /** Once a frame. Compares the world with a frame ago, so the rules need not know about sounds. */
  update(world, me) {
    this.time = world.time; this.ear = me.pos; this.beds(me);
    for (const u of world.units) if (u.isChampion) this.steps(u, me);
    const m = world.match, L = world.lane, now = { wave: L?.wave ?? 0, slain: me.slain ?? 0, level: me.level, kills: m?.foe(me)?.deaths ?? 0, won: 0, lost: 0, over: !!m?.over, cool: KEYS.filter(k => me.slots[k]?.rank && me.cooldownLeft(k) > 0) }, was = this.was;
    for (const s of L?.structures ?? []) if (!s.alive && !s.isCrystal) now[s.team === me.team ? 'lost' : 'won']++; this.was = now; if (!was) { this.opened = false; return; }
    if (m && !this.opened && !m.over && now.wave < 2) { if (world.time - m.began < 4 ? this.tell('begin') : now.wave > was.wave && this.tell('begin')) { this.opened = true; was.wave = now.wave; } }   // the first click may come late: then the first wave gets the big call
    if (now.wave > was.wave && now.wave % RULES.siegeEvery === 0 && !now.over && world.time - this.blown > REST) this.tell('horn');
    if (m) {
      if (now.slain > was.slain) this.tell('gold', 0.09); if (now.level > was.level) this.tell('level', 0.55); if (now.kills > was.kills) this.tell('slain', 0.25);
      if (now.over && !was.over) this.tell(m.over.winner === me.team ? 'victory' : 'defeat', 1);
    }
    if (!now.over) { if (now.won > was.won) this.tell('tower.won', 0.45); if (now.lost > was.lost) this.tell('tower.lost', 0.45); }
    if (me.alive && !me.free && was.cool.some(k => !now.cool.includes(k))) this.tell('ready');
    if (me.alive && !now.over && me.hp < me.maxHp * LOW.share) { if (world.time - this.beat >= LOW.every) { this.beat = world.time; this.tell('low'); } } else this.beat = -9;
  }
  beds(me) { this.garden ??= this.audio.loop?.('garden'); this.water ??= this.audio.loop?.('water'); this.water?.set(heard(FALL, me.pos)); }
  steps(u, me) {
    const g = u.alive && u.height < 20 ? this.gait(u) : null, p = this.phase.get(u); if (!g) { this.phase.delete(u); return; } this.phase.set(u, g.at); if (p === undefined || g.at === p) return;
    const gone = (g.at - p + 1) % 1; if (gone > 0.5 || !g.falls.some(f => { const d = (f - p + 1) % 1; return d > 0 && d <= gone; })) return;
    if (u !== me) this.voice(u, 'stone.step'); else this.put('step.' + this.ground(u.pos.x, u.pos.z), u.pos, { rate: 0.96 + 0.08 * this.random() });
  }
}
