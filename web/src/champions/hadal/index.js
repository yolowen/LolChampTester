// Hadal, the Abyssal Guardian. Third kit, rough playable version (2026-12-25): you cast, then the jelly answers. Design: docs/HADAL_KIT5.md. Every second press rhymes with the first: the same motion, his in darkness, its in light.
import { Champion } from '../../engine/champion.js';
import { along, clamp, dirTo, dist } from '../../engine/math.js';
import { DATA as D } from './data.js';
import { HeartJelly } from './jelly.js';

const RECALL = 8, J = D.jelly, HIS = 'dark', ITS = 'light';
/** The recall's sounds and the second each one lands on (TIMES in view/strands.js): the lance whirls, goes into the ground, the strands come down, one winds round his arm, up. */
const HOMEWARD = [['twirl', 0.95], ['call', 1.5], ['come', 3.4], ['near', 6.7], ['torn', 7.1]];
/** The defeat's sounds, seconds from the fall (FALL in view/hadalfall.js): the last pulse, the lance lands, he lies, the jelly's light comes up over him and beats three times, both run to sand. */
const FAREWELL = [['lastPulse', 0.22], ['lastLance', 1.12], ['lastDown', 1.42], ['lastLight', 1.9], ['lastBeat1', 2.1], ['lastBeat2', 2.62], ['lastBeat3', 3.07], ['lastSand', 4.05]];

export class Hadal extends Champion {
  constructor(def, pos, team) { super(def, pos, team); this.barY = 285; this.pet = null; this.rush = null; this.zone = null; this.sip = 0; this.sipAt = 0; this.told = -9; this.calls = null; this.quiet(); }
  get fx() { return this.world.fx; }
  /** His storm is in plain sight even while it hides him: as an opponent he is heard from there (view/worldsound.js, `outlet`). */
  get heardAt() { return this.zone?.pos ?? null; }
  /** Raw damage of a half: his, or the jelly's. */
  power(key, half = HIS) { const a = half === ITS ? D[key].light : D[key]; return this.at(key, a.damage) + a.ad * this.bonusAd; }

  // ---- what the body is doing, for view/hadalmodel.js ------------------------------------------------------------------
  act(name, T, hit) { this.doing = { name, from: this.now, T, hit }; }
  figure() {
    const d = this.doing, t = this.now - (d?.from ?? -99), r = this.rush, more = { lights: this.zone ? 1 : this.waiting.length ? 0.45 : 0.1, closed: null, dark: !!this.pet && !this.pet.lit, spin: r ? clamp((this.now - r.from) / r.T, 0, 1) : 0, glide: this.moving || !!r, want: this.wantYaw, jelly: this.pet?.lit ? { x: this.pet.pos.x, z: this.pet.pos.z, far: this.pet.tight, home: this.pet.swim?.own ? this.now - this.pet.swim.from : null } : null, told: this.now - this.told, call: this.calls && this.pet ? { does: this.calls.does, t: this.now - this.told, ...(this.calls.to ?? { x: this.pet.pos.x, z: this.pet.pos.z }) } : null };
    if (!this.alive) return { name: 'die', t: this.now - this.diedAt, T: 5, ...more }; if (this.recallEnds) return { name: 'recall', t: this.recallFor, T: 8, ...more };
    return d && t < d.T && !(this.stunned && d.name === 'attack') ? { name: d.name, t, T: d.T, hit: d.hit, ...more } : { name: this.stunned ? 'stunned' : 'idle', t: 0, T: 1, ...more };
  }
  startAttack(o) { super.startAttack(o); const a = this.atk; this.act('attack', a.endAt - a.start, a.hitAt - a.start); }
  onAttackSwing(clip, lead) { const sweeps = this.fx.hadal('swing', this, lead); this.voice = sweeps ? this.audio.play('sweep', lead - 0.03) : this.audio.play('thrust', lead - 0.02); }
  onAttackHit(t) { this.voice = null; this.fx.hadal('struck', this, t); this.audio.play('hit'); }
  /** The swing never lands: its sand and its sound go with it. */
  breakSwing() { this.broken = this.atk.start; this.hush(); }
  cancelWindup() { this.breakSwing(); super.cancelWindup(); if (this.doing?.name === 'attack') this.doing = null; }
  run(gen, name) { if (this.atk.stage === 1) this.breakSwing(); super.run(gen, name); }   // a spell cuts into the wind-up
  onInterrupt() { this.doing = null; this.rush = null; this.hush(); }
  /** Silences what only leads up to something: the rush of a swing, the gathering before Lance Thrust, the lance going into the ground, the rush of a dash that is cut short. What has already struck rings out. */
  hush() { this.voice?.stop?.(); this.voice = null; }

  // ---- the heart-jelly -------------------------------------------------------------------------------------------------
  onSpawn() { if (!this.pet) { this.pet = new HeartJelly(this); this.world.add(this.pet); this.fx.hadal('companion', this.pet); } this.pet.join(); this.fx.hadal('ready', this); this.act('spawn', 0.9); }
  /** Seconds into the recall. */
  get recallFor() { return RECALL - (this.recallEnds - this.now); }
  /** The Strand: ghostly tentacles from above bring him home (view/strands.js). His own jelly keeps its place and goes on as ever; once he is home, it is beside him. */
  recall() { super.recall(); if (this.recallEnds) { this.fx.hadal('strands', this, RECALL); this.soundRecall(); this.homeward = { ends: this.recallEnds, next: 0, live: [] }; } }
  /** The recall's sounds start one by one on the game's clock. Broken off (he moves, casts, is hurt or falls), what is playing fades and the rest never starts. */
  soundRecall() {
    const r = this.homeward; if (!r) return; if (this.recallEnds !== r.ends) { for (const s of r.live) s?.stop?.(0.2); this.homeward = null; return; }
    this.cue(r, HOMEWARD, this.recallFor);
  }
  /** Starts every sound of a list whose run-up is due `t` seconds in. */
  cue(r, list, t) { for (let k; r.next < list.length && t >= list[r.next][1] - this.def.sfx[k = list[r.next][0]].takes[0][1]; r.next++) r.live.push(this.audio.play(k, list[r.next][1] - t)); }
  /** The defeat's sounds, on the game's clock as well. Should he return before the end, what is playing fades and the rest never starts. */
  soundFall() {
    const r = this.farewell; if (!r) return; if (this.alive) { for (const s of r.live) s?.stop?.(0.2); this.farewell = null; return; }
    this.cue(r, FAREWELL, this.now - this.diedAt);
  }
  update(dt) { super.update(dt); this.soundFall(); }
  onRecalled() { this.homeward = null; this.audio.play('land', 0.46); if (this.pet.lit) this.pet.join(); this.act('land', 1.2); this.fx.hadal('home', this); }

  // ---- two halves ------------------------------------------------------------------------------------------------------
  /** No key waits for its second press. */
  quiet() { this.until = { Q: -9, W: -9, E: -9 }; }
  /** His half is cast: for a while the same key commands the jelly. */
  open(key) { this.until[key] = this.now + D.window; }
  /** Seconds in which this key still commands the jelly. */
  waits(key) { return !this.alive || !this.pet?.lit ? 0 : key === 'R' ? this.zone && this.zone.shut === null && this.zone.beats >= D.R.light.after ? Math.max(0, this.zone.until - this.now) : 0 : Math.max(0, this.until[key] - this.now); }
  get waiting() { return ['Q', 'W', 'E', 'R'].filter(k => this.waits(k) > 0); }
  /** The jelly is told what to do; he does not stop for it. */
  command(key, does, to = null) { if (key !== 'R') this.until[key] = -9; this.told = this.now; this.calls = { does, to: to && { x: to.x, z: to.z } }; this.pet.act(does); this.world.log('command', { key }); }
  /** Something happens at the jelly in a moment, unless its light goes out before; then the sound that led up to it stops too. */
  soon(s, what, voice = null) { let left = s; const p = { pos: { ...this.pet.pos }, dead: false, update: dt => { if (!this.alive || !this.pet.lit) { p.dead = true; voice?.stop?.(); return; } left -= dt; if (left <= 1e-9) { p.dead = true; what(); } } }; this.world.projectiles.push(p); }
  /** Every spell hit goes through here. Both Halves: whoever is struck by one of his and one of the jelly's within a few seconds, takes more, and he is healed. The deep presses hardest on the wounded: the less health is left, the more it hurts. */
  strike(t, n, label, half) {
    const w = this.world, b = D.both; if (half === ITS && t.isMinion) n *= J.minion; const dealt = w.damage(this, t, n, 'physical', label); if (dealt <= 0 || t.isMinion || t.isStructure || t.basicOnly) return dealt;
    const h = this.struck.get(t) ?? { dark: -9, light: -9 }, other = half === ITS ? HIS : ITS; this.struck.set(t, h); if (!t.alive) return dealt;
    if (this.now - h[other] >= b.within) { if (this.now - h[half] >= b.within) this.audio.play('perch'); const at = h[half] = this.now; h[other] = -9; this.fx.hadal('half', this, t, half, b.within, () => this.struck.get(t) === h && h[half] === at && this.now - at < b.within); return dealt; }
    h.dark = h.light = -9; const full = (b.damage + b.level * this.level + b.ad * this.bonusAd) * (1 + b.finish * (1 - t.hp / t.maxHp)), more = w.damage(this, t, full * (100 + t.armor) / (100 + t.armor * (1 - b.pierce)), 'physical', 'Both Halves'), was = this.hp; this.heal(b.heal + b.healLevel * this.level + b.healAd * this.bonusAd); if (w.record?.me === this) w.record.healed += this.hp - was; this.sip += this.hp - was; w.log('both', { target: t.name }); this.fx.hadal('both', t, this); this.homing = [this.audio.play('wake'), this.audio.play('home', 0.83)]; return dealt + more;
  }
  struck = new Map();

  onTick() {
    if (this.sip && this.now >= this.sipAt) { if (this.sip >= 1) this.fx.hadal('healed', this, this.sip); this.sip = 0; this.sipAt = this.now + 0.3; }   // one number for everything healed in a moment
    this.soundRecall(); if (this.zone) this.crush();
  }
  onDeath() { super.onDeath(); this.hush(); this.soundRecall(); for (const s of this.zone?.sounds ?? []) s?.stop?.(0.3); for (const s of this.homing ?? []) s?.stop?.(0.15); this.homing = null; this.doing = null; this.rush = null; this.sip = 0; this.quiet(); this.struck.clear(); if (this.zone) { this.zone.until = this.now; this.zone = null; } this.pet.putOut(0); this.farewell = { next: 0, live: [] }; this.soundFall(); }

  // ---- Q, Thrust. Lance Thrust: he stabs along a line ------------------------------------------------------------------
  *lance({ dir }) {
    const q = D.Q, w = this.world; this.open('Q'); this.face(dir); this.act('stab', 0.94, q.windup); this.fx.hadal('charge', this, q.windup); this.voice = this.audio.play('gather', q.windup); yield* this.wait(q.windup); this.voice = null; this.audio.play('strike');
    const from = { ...this.pos }, to = along(from, dir, q.length), n = this.power('Q'); this.fx.hadal('thrust', from, to, q.width); const hit = w.onSegment(this, from, to, q.width); if (hit.length) this.audio.play('pierce'); for (const t of hit) this.strike(t, n, 'Lance Thrust', HIS); yield* this.wait(q.rest);
  }
  // Light Lance: the jelly shoots to the cursor like a thrown lance, and stays there. This is how it is moved.
  lightLance({ dir, dist: far }) {
    const q = D.Q.light, w = this.world, j = this.pet, to = w.arena.nearestOpen(along(this.pos, dir, Math.min(far, q.range))), n = this.power('Q', ITS), struck = new Set(), speed = Math.max(q.speed, dist(j.pos, to) / q.longest); this.command('Q', 'lance', to); this.fx.hadal('sent', j, to, q.width, speed); this.audio.play('ray');
    j.send(to, speed, (a, b) => { for (const t of w.onSegment(this, a, b, q.width)) if (!struck.has(t)) { if (!struck.size || t.isChampion) this.audio.play('touch'); struck.add(t); this.strike(t, n, 'Light Lance', ITS); } });   // one crack for a whole wave of minions
  }

  // ---- W, Burst. Black Sand: ink kicked out of the ground. It stays and slows ----------------------------------------------------------------
  *sand({ dir }) {
    const e = D.W, w = this.world; this.open('W'); this.face(dir); this.act('sand', 1.14); this.voice = this.audio.play('scoop', e.windup); yield* this.wait(e.windup); this.voice = null; this.audio.play('throw');
    const from = { ...this.pos }, n = this.power('W'), slow = this.at('W', e.slow), struck = new Set(), dries = this.now + e.stays, p = { pos: { ...from }, gone: 0, dead: false, update: dt => {   // the ink runs on by itself, then lies there
      const a = p.gone, b = p.gone = Math.min(e.length, a + e.speed * dt); p.pos = along(from, dir, b); p.dead = this.now >= dries - 1e-9;
      for (const t of w.enemies(this)) {
        const x = t.pos.x - from.x, z = t.pos.z - from.z, ahead = x * dir.x + z * dir.z, off = Math.abs(x * dir.z - z * dir.x), wide = e.width[0] + (e.width[1] - e.width[0]) * clamp(ahead / e.length, 0, 1);
        if (ahead < -t.radius || ahead > b + t.radius || off > wide + t.radius) continue;
        if (!struck.has(t) && a < e.length && ahead >= a - t.radius) { if (!struck.size || t.isChampion) this.audio.play('catch'); struck.add(t); this.strike(t, n, 'Black Sand', HIS); }   // only the wave itself hurts
        if (t.alive) { if (t.pace === 1) { this.world.log('slow', { target: t.name, by: slow, s: e.cling }); this.fx.hadal('mired', t); } t.slow(slow, e.cling, true); }
      }
    } };
    w.projectiles.push(p); this.fx.hadal('ink', from, dir, e, dries - this.now); yield* this.wait(e.rest);
  }
  // Bright Sand: the jelly swells, then bursts all round it.
  brightSand() {
    const e = D.W.light, j = this.pet; this.command('W', 'burst'); this.fx.hadal('swell', j, J.radius, e.swell); const voice = this.audio.play('swell', e.swell);
    this.soon(e.swell, () => { const blind = this.at('W', e.blind); this.fx.hadal('bright', j, J.radius); this.audio.play('burst'); for (const t of this.world.inRadius(this, j.pos, J.radius)) { this.strike(t, this.power('W', ITS), 'Bright Sand', ITS); if (t.alive) { t.blind(blind); this.fx.hadal('blinded', t, blind, true); } } }, voice);
  }

  // ---- E, Spin. Riptide: a short spiral dash ---------------------------------------------------------------------------
  *riptide({ dir }) {
    const q = D.E, w = this.world, from = { ...this.pos }, far = w.arena.sweep(from, dir, q.length, 45), to = along(from, dir, far), T = Math.max(0.12, far / q.speed), n = this.power('E'), struck = new Set();
    this.open('E'); this.face(dir); this.act('riptide', T + 0.81, T); this.rush = { from: this.now, T }; this.slipUntil = this.now + T + 0.1; w.log('riptide'); this.fx.hadal('riptide', this, from, to, T, q.width); this.voice = this.audio.play('dash');
    yield* this.dash(to, { duration: T, onStep: (a, b) => { for (const t of w.onSegment(this, a, b, q.width)) if (!struck.has(t)) { if (!struck.size || t.isChampion) this.audio.play('pass'); struck.add(t); this.strike(t, n, 'Riptide', HIS); } } });
    this.rush = null; this.voice = null;
  }
  // Undertow: the jelly spins, and the current drags everyone close toward it.
  undertow() {
    const e = D.E.light, j = this.pet; this.command('E', 'spin'); this.fx.hadal('undertow', j, J.radius, e.swell, e.pullFor, e.pull); const voice = this.audio.play('wind', e.swell);
    this.soon(e.swell, () => { this.audio.play('drag'); for (const t of this.world.inRadius(this, j.pos, J.radius)) { this.strike(t, this.power('E', ITS), 'Undertow', ITS); const d = dirTo(t.pos, j.pos); if (t.alive && d) t.push(d, Math.min(e.pull, dist(t.pos, j.pos)), e.pullFor); } }, voice);
  }

  // ---- R, Pressure. Crushing Depth: he is with the jelly at once, its light goes out, the deep sea comes down ------------
  *plunge() {
    const r = D.R, w = this.world, j = this.pet; this.act('dive', r.windup + 0.05); this.fx.hadal('gather', this, r.windup, r.radius); this.voice = this.audio.play('dive', r.windup - 0.02); yield* this.wait(r.windup); this.voice = null;
    const from = { ...this.pos }; let at = { ...this.pos };
    if (j.lit) { j.hush(); j.swim = null; at = { ...j.pos }; const back = dirTo(j.pos, from) ?? { x: 0, z: 1 }; Object.assign(this.pos, w.arena.nearestOpen(along(j.pos, back, Math.min(J.beside, dist(from, j.pos))))); this.face(dirTo(from, j.pos) ?? { x: 0, z: -1 }); this.look = { x: this.yaw, v: 0 }; this.slipUntil = this.now + 0.4; w.log('blink', { far: dist(from, this.pos) }); this.fx.hadal('blink', this, from, { ...this.pos }); }
    this.addShield(this.at('R', r.shield) + r.shieldAd * this.bonusAd, r.shieldFor); this.fx.hadal('shield', this, r.shieldFor); this.act('rise', 0.95);
    this.zone = { team: this.team, owner: this, pos: at, r: r.radius, sight: r.sight, from: this.now, until: this.now + r.lasts, next: this.now + r.tick, beats: 0, shut: null, sounds: [this.audio.play('rise')] }; w.shrouds.push(this.zone); w.log('deep'); this.fx.hadal('zone', this.zone, r.lasts, r.tick, Math.round(r.lasts / r.tick), r.light.swell); this.weigh(); yield* this.wait(r.rest);
  }
  weigh() { const r = D.R, z = this.zone; for (const t of this.world.inRadius(this, z.pos, z.r)) t.slow(r.slow, r.tick + 0.1, true); }
  /** All of it, for one who stays the whole time. */
  get crushing() { return this.at('R', D.R.crush) + D.R.ad * this.bonusAd; }
  /** Twice a second, and harder every time: the first beat is a sixth of the last. */
  crush() {
    const r = D.R, z = this.zone, n = Math.round(r.lasts / r.tick), beats = n * (n + 1) / 2;
    if (z.shut !== null) { if (this.now >= z.shut - 1e-9) { this.audio.play('shut'); let left = 0; for (let i = z.beats + 1; i <= n; i++) left += i; for (const t of this.world.inRadius(this, z.pos, z.r)) this.strike(t, this.crushing * left / beats * r.light.share, 'Implosion', ITS); z.until = this.now; } }
    else if (this.now >= z.next - 1e-9 && z.beats < n) { z.next += r.tick; z.beats++; z.sounds.push(this.audio.play('beat' + z.beats)); for (const t of this.world.inRadius(this, z.pos, z.r)) this.strike(t, this.crushing * z.beats / beats, 'Crush', HIS); if (z.beats < n) this.weigh(); }
    if (this.now >= z.until) { this.zone = null; if (this.pet.lit && z.shut === null) this.fx.hadal('relit', this.pet); }
  }
  // Implosion: the jelly clenches, and the same sea snaps shut.
  implode() { const z = this.zone; this.command('R', 'clench'); z.shut = this.now + D.R.light.swell; z.until = Math.max(z.until, z.shut); this.fx.hadal('implode', z, D.R.light.swell); z.sounds.push(this.audio.play('clench', D.R.light.swell)); }

  /** What the computer does with him: strike, send the light after it, let it answer when the foe is close to it. */
  plan(foe, mood) {
    const d = dist(this.pos, foe.pos), j = this.pet, by = dist(j.pos, foe.pos), can = k => this.canCast(k), again = k => this.waits(k) > 0 && can(k), first = k => !(this.waits(k) > 0) && can(k), near = by < J.radius - 20;
    const [key, need] = again('Q') && by > 60 ? ['Q', 0.15] : again('E') && near ? ['E', 0.15] : again('W') && near ? ['W', 0.15] : this.zone && again('R') && dist(foe.pos, this.zone.pos) < D.R.radius ? ['R', 0.15] : !this.zone && by < 200 && first('R') ? ['R', 0.65] : first('W') && d < 480 ? ['W', 0.3] : first('Q') && d < D.Q.length ? ['Q', 0.2] : first('E') && d < D.E.length && d > 60 ? ['E', 0.5] : [null, 9];
    return key && mood > need ? { key, at: foe.pos } : null;
  }
}

/** A key with two halves. On the second press it shows what the jelly will do (`form`). left: 1 to 0, how long it still waits. */
const pair = (key, his, its, cast, answer, range, more) => {
  const a = { ...his, ...more, cooldown: D[key].cooldown, range, recast: c => c.waits(key) > 0, ready: c => key !== 'R' || !c.zone || c.waits(key) > 0, left: c => c.waits(key) / (key === 'R' ? D.R.lasts : D.window), form: c => c.waits(key) > 0 ? b : a, cast(aim, again) { return again ? this[answer](aim) : this[cast](aim); } }, b = { ...a, short: undefined, ...its }; return a;
};
export default {
  id: 'hadal', name: 'Hadal', title: 'The Abyssal Guardian', Class: Hadal, figure: 'hadal', jelly: D.jelly,
  stats: { hp: 640, armor: 35, mr: 32, ad: 64, bonusAd: 60, attackSpeed: 0.64, moveSpeed: 335, attackRange: 200, radius: 65, growth: { hp: 108, ad: 3.5, armor: 4.6, mr: 2.05, attackSpeed: 0.022 } },
  attack: { length: 1.5625, hit: 0.32, clips: ['attack1', 'attack2'], fadeIn: 0.1, restFade: 0.2 },
  sfx: {   // scripts/sfx_hadal.mjs, no musical notes; yolowen, 2026-12-30, took the first of each: Half and half, Implosion, Shell and sand. [file, loudest moment, peak], level in the game
    sweep: { takes: [['Attack_sweep.wav', 0.1, -1]], db: -12, soft: true }, thrust: { takes: [['Attack_thrust.wav', 0.08, -1]], db: -12, soft: true }, hit: { takes: [1, 2, 3].map(i => [`Attack_hit_${i}.wav`, 0.01, -1]), db: -8.5 },
    gather: { takes: [['Lance_gather.wav', 0.19, -1]], db: -8 }, strike: { takes: [['Lance_strike.wav', 0.012, -1]], db: -6 }, pierce: { takes: [['Lance_pierce.wav', 0.01, -1]], db: -8.5 }, ray: { takes: [['Ray_shoot.wav', 0.04, -1]], db: -6 }, touch: { takes: [['Ray_touch.wav', 0.01, -1]], db: -8 },
    // scripts/sfx_hadal_we.mjs. yolowen, 2026-12-30: W's first press from Breaking ground, the jelly's from Landslide, E Whirling sand
    scoop: { takes: [['Sand_scoop.wav', 0.285, -1]], db: -10 }, throw: { takes: [['Sand_throw.wav', 0.012, -1]], db: -5 }, catch: { takes: [['Sand_catch.wav', 0.012, -1]], db: -9 }, swell: { takes: [['Window_swell.wav', 0.385, -1]], db: -8 }, burst: { takes: [['Window_burst.wav', 0.012, -1]], db: -3.5 },
    dash: { takes: [['Riptide_dash.wav', 0.05, -1]], db: -6.5 }, pass: { takes: [['Riptide_pass.wav', 0.012, -1]], db: -9.5 }, wind: { takes: [['Drag_wind.wav', 0.235, -1]], db: -10 }, drag: { takes: [['Drag_pull.wav', 0.012, -1]], db: -6 },
    // scripts/sfx_hadal_r.mjs. yolowen, 2026-12-30: R Sandstorm, the recall Out of the deep, the way home Taut thread. R is one sound per beat, each harder, so that the second press can cut in
    dive: { takes: [['Depth_dive.wav', 0.32, -1]], db: -9 }, rise: { takes: [['Depth_rise.wav', 0.02, -1]], db: -3 }, ...Object.fromEntries([-11, -10, -9, -8.5, -5.5, -4.5].map((db, i) => [`beat${i + 1}`, { takes: [[`Depth_beat_${i + 1}.wav`, 0.012, -1]], db }])), clench: { takes: [['Depth_clench.wav', 0.195, -1]], db: -8 }, shut: { takes: [['Depth_shut.wav', 0.012, -1]], db: 0 },
    twirl: { takes: [['Strand_twirl.wav', 0.7, -1]], db: -11 }, call: { takes: [['Strand_call.wav', 0.014, -1]], db: -4.5 }, come: { takes: [['Strand_come.wav', 1.6, -1]], db: -15, soft: true }, near: { takes: [['Strand_near.wav', 1.8, -1]], db: -11, soft: true }, torn: { takes: [['Strand_snap.wav', 0.014, -1]], db: -3 }, land: { takes: [['Strand_land.wav', 0.46, -1]], db: -5.5 },
    tug: { takes: [['Thread_tug.wav', 0.2, -1]], db: -12, soft: true }, beside: { takes: [['Thread_beside.wav', 0.06, -1]], db: -14, soft: true },
    // scripts/sfx_hadal_fall.mjs. yolowen, 2026-12-31: The lamp goes out. One big moment, then quieter and quieter
    lastPulse: { takes: [['Last_pulse.wav', 0.22, -1]], db: -1 }, lastLance: { takes: [['Last_lance.wav', 0.012, -1]], db: -10 }, lastDown: { takes: [['Last_down.wav', 0.02, -1]], db: -5 }, lastLight: { takes: [['Last_light.wav', 0.5, -1]], db: -11 }, ...Object.fromEntries([-8, -11, -14].map((db, i) => [`lastBeat${i + 1}`, { takes: [[`Last_beat_${i + 1}.wav`, 0.05, -1]], db }])), lastSand: { takes: [['Last_sand.wav', 0.75, -1]], db: -6 },
    perch: { takes: [['Little_perch.wav', 0.05, -1]], db: -13, soft: true }, wake: { takes: [['Little_wake.wav', 0.05, -1]], db: -12, soft: true }, home: { takes: [['Little_home.wav', 0.05, -1]], db: -11, soft: true },
  },
  controls: [['Q W E R', 'Hadal casts, toward the cursor'], ['Same key again', `Within ${D.window} s his heart-jelly answers from where it floats. Q sends it to the cursor, W blinds and E pulls in everyone close to it. R, after a second: the storm snaps shut`]],
  passive: { name: 'Both Halves', text: `Every key has two halves: press it and Hadal casts, press it again within ${D.window} s and his heart-jelly answers from where it floats. An enemy champion struck by one of his halves and one of the jelly's takes extra damage, more the less health they have left, and Hadal is healed. The jelly stays where it was sent and swims back when he is too far away. Four basic attacks from an enemy champion put out its light for ${J.dark} s; until then he has only his own halves.`,
    stacks: c => c.waiting.length, max: 4, timer: c => c.alive && c.pet && !c.pet.lit ? Math.max(0, c.pet.relightAt - c.now) : 0, say: c => c.waiting.length ? `Jelly waits: ${c.waiting.join(' ')}` : 'Both Halves' },
  abilities: {
    Q: pair('Q', { name: 'Lance Thrust', text: 'Stabs along a line. Again: the jelly shoots to the cursor like a lance, stings everyone on its way and stays there.' }, { name: 'Light Lance', text: 'The jelly shoots to the cursor like a lance, stings everyone on its way and stays there.', range: { r: D.Q.light.range } }, 'lance', 'lightLance', { r: D.Q.length }),
    W: pair('W', { name: 'Black Sand', text: 'Kicks black sand out of the ground. It hurts, stays there for a while and slows every enemy who wades through it. Again: the light of the jelly blinds everyone around it.' }, { name: 'Bright Sand', text: 'The jelly swells and bursts: it hurts and blinds everyone around it. Blinded: basic attacks miss.' }, 'sand', 'brightSand', { r: D.W.length }),
    E: pair('E', { name: 'Riptide', text: 'A short spiral dash through everyone in the way. Again: the jelly spins and drags everyone close toward it.' }, { name: 'Undertow', text: 'The jelly spins, and the current drags everyone close toward it.' }, 'riptide', 'undertow', { r: D.E.length }),
    R: pair('R', { name: 'Crushing Depth', text: 'Hadal appears at the jelly with a shield, and the deep sea comes down around it for 3 s. Enemies outside cannot see in. Enemies inside are slowed and crushed harder the longer they stay. While its light is out, this works only where he stands. Again, after a second: the jelly clenches and the sea snaps shut at once.' }, { name: 'Implosion', text: 'The jelly clenches and the sea snaps shut: most of the damage that was left, at once.' }, 'plunge', 'implode', { r: D.jelly.reach }, { swell: D.R.light.swell }),
  },
};
