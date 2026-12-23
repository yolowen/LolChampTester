import { Champion } from '../../engine/champion.js';
import { along, deg, dirTo, dist, fwd, yawOf } from '../../engine/math.js';
import { DATA as D } from './data.js';

const GROUND = { length: 1.4667, hit: 0.300, clips: ['attack1', 'attack2'], heavy: { clip: 'attack3', chance: 0.25 }, fadeIn: 0.12, restFade: 0.28 };
const AIR = { length: 0.9333, hit: 0.200, clips: ['attack_air1', 'attack_air2'], fadeIn: 0.09, restFade: 0.15 };
const SHAKE = 0.56, SHAKE_END = 0.98;   // W: the wings shiver the dust off between these moments after the cast (Anim._updraft)
const LAUNCH = 0.2;   // seconds into the takeoff clip when the crouch releases (Anim.LAUNCH in scripts/anim_lib.py)
const TOUCHDOWN = 0.23;   // seconds into the landing when the paws meet the ground
const CHIME = [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2, 9 / 4, 5 / 2], CHIME_GAP = 0.09;   // feathers picked up in a row climb this scale, one after another
const ROLL = 0.4;     // length of the dash clip: one full corkscrew roll

export class Kit extends Champion {
  constructor(def, pos) { super(def, pos); this.flying = false; this.flightUntil = 0; this.flightRequest = null; this.stacks = 0; this.qReset = false; this.rRecastUntil = 0; this.feathers = []; this.dust = []; this.dustUntil = 0; this.shedding = false; this.burstAt = 0; this.lastDust = null; this.shakeAt = this.shakeEnd = 0; this.shakeSound = null; }

  onDeath() {
    super.onDeath(); this.flying = this.shedding = this.beat = false; this.flightRequest = null; this.launchAt = this.burstAt = this.shakeAt = this.shakeEnd = this.dustUntil = this.rRecastUntil = this.stacks = this.hoverTarget = 0;
    this.qReset = false; for (const f of this.feathers) f.state = 'gone'; this.feathers = [];
  }

  // Passive: Flying
  get attackSpeed() { return super.attackSpeed * (this.flying ? D.passive.attackSpeed : 1); }
  get moveSpeed() { return super.moveSpeed * (this.flying ? D.passive.moveSpeed : 1); }
  get attackRange() { return super.attackRange + (this.flying ? D.passive.bonusRange : 0); }
  attackSet() { return this.flying ? AIR : GROUND; }
  baseClip() { return this.flying ? (this.moving ? 'fly_move' : 'fly') : super.baseClip(); }
  fadeBetween(from, to) { return this.flying ? 0.35 : super.fadeBetween(from, to); }
  leanMax() { return deg(this.flying ? 32 : 15); }
  turnEase() { return this.flying ? 10 : 15; }
  canRecall() { return !this.flying; }
  addStacks(n) { if (this.flying) return; this.stacks += n; if (this.stacks >= D.passive.stacksNeeded) { this.stacks = 0; this.fly(D.passive.duration, 'passive'); } }
  fly(seconds, source) { this.flightRequest = { seconds, source }; }
  onAttackSwing(clip, lead) { this.world.fx.swipe(this, clip, lead); this.world.audio.play(clip === 'attack3' ? 'heavySwing' : 'swing', lead - 0.12, this.flying ? 1.1 : 1); }
  onAttackHit(target) {
    this.resource = Math.min(this.maxResource, this.resource + (this.flying ? D.passive.energyOnHitFlying : D.passive.energyOnHit));
    this.world.audio.play(this.atk.last === 'attack3' ? 'heavy' : 'attack', 0, this.flying ? 1.1 : 1); this.world.fx.claw(this, target, this.atk.last); if (this.atk.last === 'attack3') this.world.fx.shake(4);
    if (this.flying) { this.world.damage(this, target, D.passive.magicOnHit, 'magic', 'Flying'); if (target.isChampion) this.flightUntil = Math.max(this.flightUntil, this.now + D.passive.duration); }
    else this.addStacks(1);
  }
  /** The body leaves the ground when the takeoff clip's crouch releases. Only the look waits: the flying bonuses start at once. */
  liftOff() { this.launchAt = 0; this.hoverTarget = D.passive.hover; if (!this.beat) { this.world.fx.launch(this); this.world.fx.dust(this.pos, 170); } }
  onTick(dt) {
    this.updateFeathers(dt); this.updateDust(); if (this.shakeEnd) this.updateShake(); const r = this.flightRequest;
    if (r && this.atk.stage !== 1 && this.actionName !== 'Q') {   // never change stance in the middle of a windup or a pin
      this.flightRequest = null;
      this.flightUntil = Math.max(this.flying ? this.flightUntil : 0, this.now + r.seconds);
      if (!this.flying) {
        this.flying = true; this.stacks = 0; this.atk.stage = 0; this.world.log('flightStart', { source: r.source });
        this.beat = r.source === 'W'; if (r.source === 'R') this.liftOff(); else { if (this.beat) this.oneShot('updraft', 1.26, { fade: 0.06, rest: 0.2 }); else { this.oneShot('takeoff', 1.15, { rest: 0.22 }); this.world.audio.play('takeoff', LAUNCH); } this.launchAt = this.now + LAUNCH; }
      }
    }
    if (this.launchAt && this.now >= this.launchAt) this.liftOff();
    if (this.flying && this.now >= this.flightUntil && !this.action && this.atk.stage !== 1) {
      this.flying = false; this.launchAt = 0; this.qReset = false; this.hoverTarget = 0; this.atk.stage = 0; this.attackLockUntil = this.now + 0.85;
      this.oneShot('land', 0.85); this.world.audio.play('land', TOUCHDOWN); this.world.log('flightEnd');
    }
  }

  // Q on the ground, Mantle: pounce, pin the first enemy touched, and slam the wings down on everyone else around.
  *mantle({ dir, dist: far }) {
    const q = D.Q, w = this.world; this.face(dir);
    let travel = w.arena.sweep(this.pos, dir, Math.min(q.reach, far), 45), prey = null;
    for (const t of w.enemies(this)) {   // where along the pounce does Kit touch them?
      const x = t.pos.x - this.pos.x, z = t.pos.z - this.pos.z, ahead = x * dir.x + z * dir.z, side = Math.abs(x * dir.z - z * dir.x), touch = 45 + t.radius;
      if (ahead <= 0 || side >= touch) continue; const at = Math.max(0, ahead - Math.sqrt(touch * touch - side * side)); if (at <= travel) { travel = at; prey = t; }
    }
    const to = along(this.pos, dir, travel);   // the leap is in the clip: 7 frames that end on the hit
    this.oneShot('pounce', q.impact + 0.02, { fade: 0.04, rate: 7 / 30 / q.impact }); w.audio.play('pounce', 0.16); w.audio.play('slam', q.impact); w.fx.pounce(this, { ...this.pos }, to, q.impact);
    yield* this.dash(to, { duration: q.impact });
    this.oneShot('mantle', 0.8, { fade: 0, breakOnMove: true, moveFade: 0.16 }); w.fx.mantle(this, q.radius); w.fx.dust(this.pos, q.radius); w.fx.shake(prey ? 11 : 6);
    const full = this.at('Q', q.damage) + q.ad * this.bonusAd, others = w.inRadius(this, this.pos, q.radius).filter(t => t !== prey);
    if (prey?.alive) { w.damage(this, prey, full, 'physical', 'Q pin'); prey.root(q.root); w.fx.pinned(prey, q.root); w.fx.label(prey, 'Pinned'); }
    for (const t of others) { w.damage(this, t, full * q.wing, 'physical', 'Q'); t.slow(q.slow, q.slowFor); w.fx.label(t, 'Slowed'); }
    for (const f of this.feathers) if (f.state === 'stuck' && dist(f.pos, this.pos) <= q.gather) this.collect(f);
    if (prey || others.length) this.addStacks(prey ? 2 : 1);   // flight earned here starts once the pin is held (see onTick)
    yield* this.wait(q.hold);
  }

  // W, Updraft: one huge wingbeat. It blasts everyone around away and lifts Kit off; Moth Dust falls where Kit took off and along the flight. In the air Q is the Nosedive.
  updraft() {
    if (this.atk.stage === 1) this.cancelWindup(); if (this.flying) this.oneShot('updraft_air', 1.0, { fade: 0.07, rest: 0.2 });
    this.fly(D.W.flight, 'W'); this.burstAt = this.now + LAUNCH; this.shakeAt = this.now + SHAKE; this.shakeEnd = this.now + SHAKE_END; this.world.audio.play('updraft', LAUNCH); this.world.fx.updraftCharge(this, LAUNCH);
  }
  /** The dust sound belongs to the shiver: a dive or an attack that cuts the clip cuts the sound too. */
  updateShake() {
    if (this.now >= this.shakeEnd) { this.shakeEnd = this.shakeAt = 0; this.shakeSound = null; return; }
    if (this.now < this.shakeAt) return; const on = this.clip.name?.startsWith('updraft');
    if (on && !this.shakeSound) this.shakeSound = this.world.audio.play('dust', 0.05) ?? {}; else if (!on) { this.shakeSound?.stop?.(); this.shakeEnd = 0; }
  }
  burst() {
    const d = D.W, w = this.world; this.burstAt = 0; this.dustUntil = this.now + d.flight; w.fx.updraft(this, d.radius); w.fx.dust(this.pos, d.radius); w.fx.shake(11); this.shed(D.dust.pool);
    for (const t of w.inRadius(this, this.pos, d.radius)) { w.damage(this, t, this.at('W', d.damage) + d.ad * this.bonusAd, 'magic', 'W'); t.push(dirTo(this.pos, t.pos) ?? fwd(this.yaw), d.push, d.pushFor); }
  }

  // Moth Dust: patches on the ground. An enemy in one is slowed, and for a moment after leaving it.
  shed(r) { if (!this.world.arena.isOpen(this.pos, 20)) return; const f = { pos: { ...this.pos }, r, until: this.now + D.dust.stay }; this.dust.push(f); this.lastDust = f.pos; this.world.fx.mothDust(f, D.dust.stay); }
  updateDust() {
    const d = D.dust, w = this.world; if (this.burstAt && this.now >= this.burstAt) this.burst();
    if ((this.shedding || this.now < this.dustUntil) && (!this.lastDust || dist(this.lastDust, this.pos) >= d.gap)) this.shed(d.trail);
    if (!this.dust.length) return; this.dust = this.dust.filter(f => this.now < f.until);
    for (const t of w.enemies(this)) {
      if (!this.dust.some(f => dist(f.pos, t.pos) <= f.r)) continue;
      const again = this.now < (t.dustedUntil ?? 0); t.dustedUntil = this.now + d.cling; t.slow(d.slow, d.cling, again); if (!again) { w.fx.label(t, 'Slowed'); w.log('dusted', { target: t.name }); }
      if (this.now >= (t.glitterAt ?? 0)) { t.glitterAt = this.now + 0.4; w.fx.dusted(t); }
    }
  }

  /** Each R resets Q once. If Q is ready anyway the reset is kept for the first Nosedive of that flight, so it is never wasted. */
  resetQ() { if (this.slots.Q.readyAt > this.now) this.slots.Q.readyAt = this.now; else this.qReset = true; }

  // Q in the air, Nosedive: climb, then dive on the cursor, across terrain, and slam. Same cooldown as Mantle.
  *dive({ dir, dist: far }) {
    const d = D.Q.dive, w = this.world; this.face(dir); if (this.qReset) { this.qReset = false; this.slots.Q.readyAt = this.now; }
    const to = w.arena.nearestOpen(along(this.pos, dir, Math.min(d.range, far)));
    const fall = Math.max(d.minFall, dist(this.pos, to) / d.speed);
    this.launchAt = 0; this.hoverTarget = 150; this.oneShot('climb', d.climb + 0.02); w.audio.play('climb', 0.23); w.audio.play('w', d.climb + fall); w.fx.landing(to, d.radius, d.climb + fall);
    yield* this.wait(d.climb);
    this.hoverTarget = 20; this.oneShot('dive', fall + 0.05, { loop: true });
    yield* this.dash(to, { duration: fall });
    this.hoverTarget = D.passive.hover; this.oneShot('slam', 0.45, { fade: 0.05 }); w.audio.play('crash'); w.fx.ring(this.pos, 40, d.radius, 0xffffff, 0.45); w.fx.dust(this.pos, d.radius); w.fx.shake(14);
    for (const t of w.inRadius(this, this.pos, d.radius)) { w.damage(this, t, this.at('Q', d.damage) + d.ad * this.bonusAd, 'physical', 'Q dive'); t.knockUp(d.knockUp); }
    yield* this.wait(d.lockout);
  }

  // E, Feather Fan: five feathers fly out, each cuts the first enemy it meets, then they stay on the ground to be collected.
  featherFan({ dir }) {
    const e = D.E, w = this.world, struck = new Set(), yaw = yawOf(dir); this.holdFace(dir, 0.3); w.audio.play('e', 0.075); w.fx.throwFan(this);
    if (this.flying) this.oneShot('fan_air', 0.66, { fade: 0.05 }); else this.oneShot('fan', 0.66, { fade: 0.05, breakOnMove: true, breakAfter: 0.36, moveFade: 0.16 });   // a leap, so it plays on while Kit keeps moving
    for (let i = 0; i < e.count; i++) {
      const to = w.arena.nearestOpen(along(this.pos, fwd(yaw + deg(e.cone) * (i / (e.count - 1) - 0.5)), e.range)), d = dirTo(this.pos, to) ?? dir;   // always lands where Kit can walk
      const f = { pos: { ...this.pos }, to, dir: d, state: 'fly', hit: false, struck, until: 0, i }; this.feathers.push(f); w.fx.feather(f, i, () => this.now);
    }
  }
  updateFeathers(dt) {
    const e = D.E, w = this.world;
    for (const f of this.feathers) {
      if (f.state === 'fly') {
        const prev = { ...f.pos }, left = dist(f.pos, f.to), step = Math.min(e.speed * dt, left); f.pos = along(f.pos, f.dir, step);
        const t = f.hit ? null : w.onSegment(this, prev, f.pos, e.width).sort((a, b) => dist(a.pos, prev) - dist(b.pos, prev))[0];
        if (t) { f.hit = true; const again = f.struck.has(t); f.struck.add(t); w.damage(this, t, (this.at('E', e.damage) + e.ad * this.bonusAd) * (again ? e.extra : 1), 'magic', 'E'); w.fx.spark(t, 0xbfe8ff, 6); }
        if (left - step < 0.5) { f.state = 'stuck'; f.until = this.now + e.stay; w.log('featherLands', { ...f.pos }); }
      } else if (f.state === 'stuck') { if (dist(f.pos, this.pos) <= e.collect) this.collect(f); else if (this.now >= f.until) f.state = 'gone'; }
    }
    const down = this.feathers.filter(f => f.state === 'stuck').sort((a, b) => a.until - b.until); while (down.length > e.max) down.shift().state = 'gone';
    this.feathers = this.feathers.filter(f => f.state !== 'gone');
  }
  chime() {
    this.chimes = this.now - (this.chimeAt ?? -9) > 1 ? 0 : this.chimes + 1; this.chimeAt = Math.max(this.now, (this.chimeAt ?? -9) + CHIME_GAP);
    this.world.audio.play('pickup', this.chimeAt - this.now + 0.06, CHIME[Math.min(this.chimes, CHIME.length - 1)]);
  }
  collect(f) {
    const e = D.E; f.state = 'gone'; this.resource = Math.min(this.maxResource, this.resource + e.energy); this.slots.E.readyAt -= e.refund;
    this.addShield(this.at('E', e.shield) + e.shieldAd * this.bonusAd, e.shieldFor); this.chime(); this.world.fx.collect(this, f.pos, f.i); this.world.log('collect', { shield: this.shield });
  }

  // R: brace, dash through everyone in line, stun, leave a lane of Moth Dust, take flight and reset Q. One free recast of the dash.
  *aerialAce({ dir }, recast) {
    const r = D.R, w = this.world, hit = new Set(); this.face(dir); let struckAt = -1;
    if (recast) this.rRecastUntil = 0; else { w.audio.play('charge', r.brace); this.oneShot('brace', r.brace + 0.02); w.fx.aceBrace(this, r.brace); yield* this.wait(r.brace); this.fly(r.flight, 'R'); this.resetQ(); this.rRecastUntil = this.now + r.recastWindow; }
    const from = { ...this.pos }, to = w.arena.nearestOpen(along(this.pos, dir, r.range)), T = dist(from, to) / r.speed;
    this.oneShot('dash', T, { loop: true, rate: ROLL / Math.max(T, 0.05), fade: 0.05 });   // exactly one roll per dash, however far it goes
    w.audio.play('r'); w.fx.aceDash(this, from, to, r.width, T); w.fx.dust(from, 150); w.fx.shake(7);
    this.shedding = true; this.lastDust = null;   // the whole line is left covered in Moth Dust
    yield* this.dash(to, { speed: r.speed, onStep: (a, b) => {
      for (const t of w.onSegment(this, a, b, r.width / 2)) { if (hit.has(t)) continue; hit.add(t); w.damage(this, t, this.at('R', r.damage) + r.ad * this.bonusAd, 'physical', 'R'); t.stun(r.stun); if (this.now - struckAt > 0.05) { struckAt = this.now; w.audio.play('strike'); } w.fx.aceHit(t, this.yaw); w.fx.shake(8); }
    } });
    this.shedding = false; this.oneShot('dash_end', 0.53, { fade: 0.05 }); w.audio.play('stop', 0.07); w.fx.aceEnd(this); w.fx.dust(this.pos, 150);   // the air-brake: only a look, Kit can act at once
  }
}

const NOSEDIVE = { name: 'Nosedive', text: 'Climb, then dive on the cursor, over walls too. The slam hurts and knocks up everyone it lands on.', range: { r: D.Q.dive.range } };   // Q while flying

export default {
  id: 'kit', name: 'Kit', title: 'the Moonlit Wing', Class: Kit,
  bend: { front: { spine: 0.12, chest: 0.2, neck: 0.2, neck_1: 0.2, head: 0.28 }, back: { tail_0: 0.25, tail_1: 0.3, tail_2: 0.35, tail_3: 0.35, tail_4: 0.3 } },   // share of a turn's curve each bone takes
  model: { url: 'champions/kit/kit.glb', scale: 60, alphaTest: 0.35, glow: 'M_Game_Wing' },   // metres to units, times the 0.6 size lock
  stats: { hp: 620, armor: 36, mr: 32, ad: 62, bonusAd: 60, attackSpeed: 0.68, moveSpeed: 345, attackRange: 150, radius: 65, resource: { name: 'Energy', max: 200, regen: 10, color: '#f2d15c' } },
  attack: GROUND, stance: { clip: 'stance', hold: 2.5, relax: 0.45 },
  spawn: { clip: 'spawn', hold: 1.3 }, fidget: { clip: 'idle2', hold: 2.35 }, halt: { clip: 'halt', hold: 0.7, after: 0.4 },
  passive: { name: 'Flying', text: '4 stacks from attacks and Q lift Kit off for 4 s: faster, longer-reaching attacks, and Q becomes Nosedive.', stacks: c => c.flying ? null : c.stacks, max: 4, timer: c => c.flying ? Math.max(0, c.flightUntil - c.now) : 0 },
  abilities: {
    Q: { name: 'Mantle', text: 'Pounce and pin the first enemy touched. The wings slam down, hurting and slowing everyone else around.', cooldown: D.Q.cooldown, range: { r: D.Q.reach }, cast(a) { return this.flying ? this.dive(a) : this.mantle(a); }, pips: c => c.flying && c.qReset ? 1 : 0,
      form: c => c.flying ? NOSEDIVE : null },
    W: { name: 'Updraft', text: 'One huge wingbeat blasts everyone around away and lifts Kit off for 3 s. Moth Dust falls along the flight and slows enemies in it.', cooldown: D.W.cooldown, range: { r: D.W.radius }, cast() { return this.updraft(); } },
    E: { name: 'Feather Fan', text: 'Throw five feathers that stay on the ground. Collect them for energy, a shorter cooldown and a shield. Mantle collects all around it.', cooldown: D.E.cooldown, cost: D.E.cost, range: { r: D.E.range }, ready: c => c.atk.stage !== 1 && c.now >= c.attackLockUntil, cast(a) { return this.featherFan(a); } },
    R: { name: 'Aerial Ace', text: 'Brace, then dash through everything in line and take flight. Leaves Moth Dust along the line. Resets Q once. One free recast.', cooldown: D.R.cooldown, range: { r: D.R.range }, recast: c => c.now < c.rRecastUntil, pips: c => c.now < c.rRecastUntil ? 1 : 0, cast(a, re) { return this.aerialAce(a, re); } },
  },
  sfx: {   // [file, time of its loudest moment (s), peak level (dBFS)], measured. `soft`: the lane does not step back for it. Made by scripts/sfx_synth.mjs (Q, E) and scripts/sfx_kit.mjs (the rest)
    pounce: { takes: [['Mantle_pounce.wav', 0.16, -1]], db: -6 }, slam: { takes: [['Mantle_slam.wav', 0.02, -1]] }, pickup: { takes: [['Feather_pickup.wav', 0.012, -1]], db: -12, soft: true },
    climb: { takes: [['Dive_climb.wav', 0.23, -1]], db: -9 }, w: { takes: [['Dive_fall.wav', 0.39, -1]], db: -7 }, crash: { takes: [['Dive_crash.wav', 0.02, -1]], db: -3 },
    e: { takes: [['Feather_throw.wav', 0.075, -1]] }, 
    charge: { takes: [['Ace_charge.wav', 0.3, -1]], db: -7 }, r: { takes: [['Ace_dash.wav', 0.035, -1]] }, strike: { takes: [['Ace_strike.wav', 0.01, -1]], db: -8 }, stop: { takes: [['Ace_stop.wav', 0.07, -1]], db: -8 },
    updraft: { takes: [['Updraft_beat.wav', 0.2, -1]], db: -3 }, dust: { takes: [['Updraft_dust.wav', 0.05, -1]], db: -12, soft: true },   // scripts/sfx_updraft.mjs
    takeoff: { takes: [['Takeoff_light.wav', 0.2, -1]], db: -3 }, land: { takes: [['Landing_light.wav', 0.23, -1]], db: -9 },
    swing: { takes: [1, 2, 3].map(i => [`Claw_swing_${i}.wav`, 0.09, -1]), db: -13, soft: true }, attack: { takes: [1, 2, 3].map(i => [`Claw_hit_${i}.wav`, 0.008, -1]), db: -9 },
    heavySwing: { takes: [['Heavy_swing.wav', 0.09, -1]], db: -11 }, heavy: { takes: [['Heavy_hit.wav', 0.01, -1]], db: -6 },
  },
};
