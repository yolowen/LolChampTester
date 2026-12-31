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
  constructor(def, pos, team) { super(def, pos, team); this.flying = false; this.flightUntil = 0; this.flightRequest = null; this.stacks = 0; this.qReset = false; this.rRecastUntil = 0; this.feathers = []; this.dust = []; this.dustUntil = 0; this.shedding = false; this.burstAt = 0; this.lastDust = null; this.shakeAt = this.shakeEnd = 0; this.shakeSound = null; }

  onDeath() {
    super.onDeath(); this.hushRecall(); this.flying = this.shedding = this.beat = this.soaring = false; this.flightRequest = null; this.launchAt = this.burstAt = this.shakeAt = this.shakeEnd = this.dustUntil = this.rRecastUntil = this.stacks = this.hoverTarget = 0;
    this.qReset = false; for (const f of this.feathers) f.state = 'gone'; this.feathers = [];
    this.shakeSound?.stop?.(); this.shakeSound = null; const { audio } = this.world, { land } = this.fall; this.cry = audio.play('cry'); audio.play('down', land); audio.play('breath', this.def.defeat.drain[0]);
  }
  update(dt) { super.update(dt); this.playRecall(); if (this.cry && this.now - (this.diedAt ?? 0) >= (this.fall?.land ?? 0)) { this.cry.stop?.(0.09); this.cry = null; } }   // the body hits the ground and the cry breaks off

  // The recall's sounds start one by one on the game's clock, so an interruption silences what is playing and the rest never starts
  recall() { super.recall(); if (this.recallEnds) this.homeward = { from: this.now, next: 0, live: [] }; }
  /** Thrown out of a spell: stop shedding dust, and hang in the air only if still flying. */
  onInterrupt() { this.shedding = false; this.hoverTarget = this.flying ? D.passive.hover : 0; }
  cancelRecall() { if (this.recallEnds) this.hushRecall(); super.cancelRecall(); }
  hushRecall() { for (const s of this.homeward?.live ?? []) s?.stop?.(0.15); this.homeward = null; }
  playRecall() {
    const r = this.homeward; if (!r) return; const t = this.now - r.from, list = this.def.recall.sounds;
    while (r.next < list.length && t >= list[r.next][1]) { const [key, , peak] = list[r.next++]; r.live.push(this.world.audio.play(key, peak - t)); }
    if (r.next === list.length) this.homeward = null;   // the last one is the landing at home: nothing left to interrupt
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
    this.world.audio.play(this.atk.last === 'attack3' ? 'heavy' : 'attack', 0, this.flying ? 1.1 : 1); this.world.fx.claw(this, target, this.atk.last);
    if (this.flying) { this.world.damage(this, target, D.passive.magicOnHit, 'magic', 'Flying'); this.flightUntil = Math.max(this.flightUntil, this.now + D.passive.duration); }   // every hit, on anything, keeps Kit up
    else this.addStacks(1);
  }
  /** The body leaves the ground when the takeoff clip's crouch releases. Only the look waits: the flying bonuses start at once. */
  liftOff() { this.launchAt = 0; this.hoverTarget = D.passive.hover; if (this.soaring) { this.world.fx.soar(this); this.world.fx.dust(this.pos, 240); } else if (!this.beat) { this.world.fx.launch(this); this.world.fx.dust(this.pos, 170); } this.soaring = false; }
  onTick(dt) {
    this.updateFeathers(dt); this.updateDust(); if (this.shakeEnd) this.updateShake(); const r = this.flightRequest;
    if (r && this.atk.stage !== 1 && this.actionName !== 'Q') {   // never change stance in the middle of a windup or a pin
      this.flightRequest = null;
      this.flightUntil = Math.max(this.flying ? this.flightUntil : 0, this.now + r.seconds);
      if (!this.flying) {
        this.flying = true; this.stacks = 0; this.atk.stage = 0; this.world.log('flightStart', { source: r.source });
        this.beat = r.source === 'W'; if (r.source === 'R') this.liftOff(); else { if (this.beat) this.oneShot('updraft', 1.26, { fade: 0.06, rest: 0.2 }); else { this.soaring = true; this.oneShot('takeoff', 1.33, { rest: 0.22 }); this.world.audio.play('takeoff', LAUNCH); } this.launchAt = this.now + LAUNCH; }
      }
    }
    if (this.launchAt && this.now >= this.launchAt) this.liftOff();
    if (this.flying && this.now >= this.flightUntil && !this.action && this.atk.stage !== 1) {
      this.flying = false; this.launchAt = 0; this.qReset = false; this.hoverTarget = 0; this.atk.stage = 0; this.attackLockUntil = this.now + 0.85;
      this.oneShot('land', 0.85); this.world.audio.play('land', TOUCHDOWN); this.world.log('flightEnd');
    }
  }

  // Q on the ground, Mantle: pounce over the minions in the way, pin whoever Kit lands on, and slam the wings down on everyone else around. Only an enemy champion on the way stops the pounce: Kit lands on them.
  *mantle({ dir, dist: far }) {
    const q = D.Q, w = this.world; this.face(dir);
    let travel = w.arena.sweep(this.pos, dir, Math.min(q.reach, far), 45), prey = null;
    const from = { ...this.pos };
    for (const t of w.enemies(this)) {   // where along the pounce does Kit touch them?
      if (t.isMinion) continue;
      const x = t.pos.x - this.pos.x, z = t.pos.z - this.pos.z, ahead = x * dir.x + z * dir.z, side = Math.abs(x * dir.z - z * dir.x), touch = 45 + t.radius;
      if (ahead <= 0 || side >= touch) continue; const at = Math.max(0, ahead - Math.sqrt(touch * touch - side * side)); if (at <= travel) { travel = at; prey = t; }
    }
    const to = along(this.pos, dir, travel);   // the leap is in the clip: 7 frames that end on the hit
    this.oneShot('pounce', q.impact + 0.02, { fade: 0.04, rate: 7 / 30 / q.impact }); w.audio.play('pounce', 0.16); w.audio.play('slam', q.impact); w.fx.pounce(this, { ...this.pos }, to, q.impact);
    yield* this.dash(to, { duration: q.impact });
    this.slipUntil = this.now + q.hold + q.slip;   // minions stand closer together than Kit is wide: let Kit walk out of the wave again
    prey ??= w.enemies(this).filter(t => dist(t.pos, this.pos) < 45 + t.radius && (t.pos.x - from.x) * dir.x + (t.pos.z - from.z) * dir.z > 0).sort((a, b) => dist(a.pos, this.pos) - dist(b.pos, this.pos))[0] ?? null;
    this.oneShot('mantle', 0.8, { fade: 0, breakOnMove: true, moveFade: 0.16 }); w.fx.mantle(this, q.radius); w.fx.dust(this.pos, q.radius);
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
    const d = D.W, w = this.world; this.burstAt = 0; this.dustUntil = this.now + d.flight; w.fx.updraft(this, d.radius); w.fx.dust(this.pos, d.radius); this.shed(D.dust.pool);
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
    this.hoverTarget = D.passive.hover; this.oneShot('slam', 0.45, { fade: 0.05 }); w.audio.play('crash'); w.fx.ring(this.pos, 40, d.radius, 0xffffff, 0.45); w.fx.dust(this.pos, d.radius);
    for (const t of w.inRadius(this, this.pos, d.radius)) { w.damage(this, t, this.at('Q', d.damage) + d.ad * this.bonusAd, 'physical', 'Q dive'); t.knockUp(d.knockUp); }
    yield* this.wait(d.lockout);
  }

  // E, Feather Fan: five feathers rake along a line, cut everyone on it, and stay standing on it to be collected. Tapped, the line runs from Kit to the cursor; held and dragged, it is drawn anywhere near.
  /** Where the line would lie: { from, dir, spots, drawn }. The controls draw the same thing on the ground while the key is held. */
  featherLine(line, at = this.cursor) {
    const e = D.E, drawn = !!line && dist(line.from, line.to) >= e.drag, home = { x: this.pos.x, z: this.pos.z }, open = p => this.world.arena.nearestOpen(p); let from = home, dir, length;   // feathers always land where Kit can walk
    if (drawn) { const out = dirTo(home, line.from); from = out ? along(home, out, Math.min(e.start, dist(home, line.from))) : home; dir = dirTo(line.from, line.to); length = e.length; }
    else { const to = line?.from ?? at; dir = dirTo(home, to) ?? fwd(this.yaw); length = Math.min(e.tap[1], Math.max(e.tap[0], dist(home, to))); }
    return { from, dir, drawn, spots: Array.from({ length: e.count }, (_, i) => open(along(from, dir, length * (drawn ? i / (e.count - 1) : 0.25 + 0.75 * i / (e.count - 1))))) };
  }
  featherFan({ line }) {
    const e = D.E, w = this.world, struck = new Set(), l = this.featherLine(line), out = l.drawn ? dirTo(this.pos, l.spots[Math.floor(e.count / 2)]) ?? l.dir : l.dir; this.holdFace(out, 0.3); w.audio.play('e', 0.075); w.fx.throwFan(this);
    if (this.flying) this.oneShot('fan_air', 0.66, { fade: 0.05 }); else this.oneShot('fan', 0.66, { fade: 0.05, breakOnMove: true, breakAfter: 0.36, moveFade: 0.16 });   // a leap, so it plays on while Kit keeps moving
    l.spots.forEach((to, i) => {   // the farthest one leads, the others follow close behind
      const f = { pos: { ...this.pos }, home: { ...this.pos }, from: { ...l.from }, to, line: l.dir, dir: out, state: 'fly', leaves: this.now + e.gap * (e.count - 1 - i), hop: l.drawn && dist(this.pos, l.from) > 40 ? e.hop : 0, cut: new Set(), struck, until: 0, i }; if (!f.hop) f.pos = { ...f.from }; this.feathers.push(f); w.fx.feather(f, i, () => this.now);
    });
  }
  updateFeathers(dt) {
    const e = D.E, w = this.world;
    for (const f of this.feathers) {
      if (f.state === 'fly') {
        const t = this.now - f.leaves; if (t < 0) continue;
        if (t < f.hop) { const k = t / f.hop; f.high = 190 * Math.sin(Math.PI * k * 0.9); f.dir = dirTo(f.home, f.from) ?? f.dir; f.pos = along(f.home, f.dir, dist(f.home, f.from) * k); continue; }   // over everyone's heads to the start of a drawn line
        if (!f.down) { f.down = true; f.high = 0; f.pos = { ...f.from }; }
        const prev = { ...f.pos }, left = dist(f.pos, f.to), step = Math.min(e.speed * dt, left); f.dir = dirTo(f.pos, f.to) ?? f.line; f.pos = along(f.pos, f.dir, step);
        for (const t of w.onSegment(this, prev, f.pos, e.width)) { if (f.cut.has(t)) continue; f.cut.add(t); const again = f.struck.has(t); f.struck.add(t); w.damage(this, t, (this.at('E', e.damage) + e.ad * this.bonusAd) * (again ? e.extra : 1), 'magic', 'E'); if (!again) w.fx.spark(t, 0xbfe8ff, 6); }
        if (left - step < 0.5) { f.state = 'stuck'; f.pos = { ...f.to }; f.landed = this.now; f.until = this.now + e.stay; w.log('featherLands', { ...f.pos }); }
      } else if (f.state === 'stuck') { if (this.now - f.landed >= e.settle && dist(f.pos, this.pos) <= e.collect) this.collect(f); else if (this.now >= f.until) f.state = 'gone'; }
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
    w.audio.play('r'); w.fx.aceDash(this, from, to, r.width, T); w.fx.dust(from, 150);
    this.shedding = true; this.lastDust = null;   // the whole line is left covered in Moth Dust
    yield* this.dash(to, { speed: r.speed, onStep: (a, b) => {
      for (const t of w.onSegment(this, a, b, r.width / 2)) { if (hit.has(t)) continue; hit.add(t); w.damage(this, t, this.at('R', r.damage) + r.ad * this.bonusAd, 'physical', 'R'); t.stun(r.stun); if (this.now - struckAt > 0.05) { struckAt = this.now; w.audio.play('strike'); } w.fx.aceHit(t, this.yaw); }
    } });
    this.shedding = false; this.oneShot('dash_end', 0.53, { fade: 0.05 }); w.audio.play('stop', 0.07); w.fx.aceEnd(this); w.fx.dust(this.pos, 150);   // the air-brake: only a look, Kit can act at once
  }
}

const NOSEDIVE = { name: 'Nosedive', text: 'Climb, then dive on the cursor, over walls too. The slam hurts and knocks up everyone it lands on.', range: { r: D.Q.dive.range } };   // Q while flying

export default {
  id: 'kit', name: 'Borea', title: 'The Colors of the Sky',   // 'kit' was the working name: files and code keep it
  Class: Kit,
  bend: { front: { spine: 0.12, chest: 0.2, neck: 0.2, neck_1: 0.2, head: 0.28 }, back: { tail_0: 0.25, tail_1: 0.3, tail_2: 0.35, tail_3: 0.35, tail_4: 0.3 } },   // share of a turn's curve each bone takes
  model: { url: 'champions/kit/kit.glb', scale: 60, alphaTest: 0.35, glow: 'M_Game_Wing' },   // metres to units, times the 0.6 size lock
  footfalls: [0.29, 0.79],   // when the front paws catch the body in the running clip, for the footsteps (the hind paws at 0 and 0.5 stay silent: four a cycle was too often for yolowen)
  stats: { hp: 620, armor: 36, mr: 32, ad: 62, bonusAd: 60, attackSpeed: 0.68, moveSpeed: 345, attackRange: 150, radius: 65, growth: { hp: 104, ad: 3.4, armor: 4.5, mr: 2.05, attackSpeed: 0.025 }, resource: { name: 'Energy', max: 200, regen: 10, color: '#f2d15c' } },
  attack: GROUND, stance: { clip: 'stance', hold: 2.5, relax: 0.45 },
  // the body meets the ground `land` seconds in (Anim._defeat); then the colour drains and the body dissolves between these moments
  defeat: { ground: { clip: 'defeat', land: 0.8 }, air: { clip: 'defeat_air', land: 0.6 }, drain: [1.3, 3.1], gone: [3.7, 5] },
  recall: { turn: 1.15, sounds: [['recallWrap', 0, 1.7], ['recallInside', 1.5, 1.5], ['recallCrack', 5.39, 6.17], ['recallHatch', 6.07, 6.17], ['recallLeap', 7.57, 7.75], ['recallHome', 8, 8.37]] },   // [sound, when it starts, its loudest moment], in seconds after B
    // the cocoon and the passing day (view/skyrecall.js), timed to the recall clip
  spawn: { clip: 'spawn', hold: 1.3 }, fidget: { clip: 'idle2', hold: 2.35 }, halt: { clip: 'halt', hold: 0.7, after: 0.4 },
  passive: { name: 'Flying', text: '4 stacks from attacks and Q lift Borea off for 4 s: faster, longer-reaching attacks, and Q becomes Nosedive. Every attack that hits while flying starts the 4 s again.', stacks: c => c.flying ? null : c.stacks, max: 4, timer: c => c.flying ? Math.max(0, c.flightUntil - c.now) : 0 },
  controls: [['Q W E R', 'Abilities, toward the cursor. E: tap, or hold and drag to draw its line']],
  abilities: {
    Q: { name: 'Mantle', text: 'Pounce over minions and pin whoever Borea lands on. An enemy champion on the way is caught and pinned. The wings slam down, hurting and slowing everyone else around.', cooldown: D.Q.cooldown, range: { r: D.Q.reach }, cast(a) { return this.flying ? this.dive(a) : this.mantle(a); }, pips: c => c.flying && c.qReset ? 1 : 0,
      form: c => c.flying ? NOSEDIVE : null },
    W: { name: 'Updraft', text: 'One huge wingbeat blasts everyone around away and lifts Borea off for 3 s. Moth Dust falls along the flight and slows enemies in it.', cooldown: D.W.cooldown, range: { r: D.W.radius }, cast() { return this.updraft(); } },
    E: { name: 'Feather Fan', text: 'Five feathers rake along a line and cut everyone on it. Tap: from Borea to the cursor. Hold and drag: draw the line. They stay on the ground: collect them for energy, a shorter cooldown and a shield. Mantle collects all around it.', cooldown: D.E.cooldown, cost: D.E.cost, range: { r: D.E.start }, drawn(line) { return this.featherLine(line); }, ready: c => c.atk.stage !== 1 && c.now >= c.attackLockUntil, cast(a) { return this.featherFan(a); } },
    R: { name: 'Aerial Ace', text: 'Brace, then dash through everything in line and take flight. Leaves Moth Dust along the line. Resets Q once. One free recast.', cooldown: D.R.cooldown, range: { r: D.R.range }, recast: c => c.now < c.rRecastUntil, pips: c => c.now < c.rRecastUntil ? 1 : 0, cast(a, re) { return this.aerialAce(a, re); } },
  },
  sfx: {   // the defeat: scripts/sfx_defeat.mjs, `breath` starts at its beat and runs until the body is gone
    cry: { takes: [['Defeat_cry.wav', 0.012, -1]], db: -4 }, down: { takes: [['Defeat_crash.wav', 0.016, -1]], db: -1 }, breath: { takes: [['Defeat_breath.wav', 0, -1]], db: -12, soft: true },
    // [file, time of its loudest moment (s), peak level (dBFS)], measured. `soft`: the lane does not step back for it. Made by scripts/sfx_synth.mjs (Q, E) and scripts/sfx_kit.mjs (the rest)
    pounce: { takes: [['Mantle_pounce.wav', 0.16, -1]], db: -6 }, slam: { takes: [['Mantle_slam.wav', 0.02, -1]] }, pickup: { takes: [['Feather_pickup.wav', 0.012, -1]], db: -12, soft: true },
    climb: { takes: [['Dive_climb.wav', 0.23, -1]], db: -9 }, w: { takes: [['Dive_fall.wav', 0.39, -1]], db: -7 }, crash: { takes: [['Dive_crash.wav', 0.02, -1]], db: -3 },
    e: { takes: [['Feather_throw.wav', 0.075, -1]] }, 
    charge: { takes: [['Ace_charge.wav', 0.3, -1]], db: -7 }, r: { takes: [['Ace_dash.wav', 0.035, -1]] }, strike: { takes: [['Ace_strike.wav', 0.01, -1]], db: -8 }, stop: { takes: [['Ace_stop.wav', 0.07, -1]], db: -8 },
    recallWrap: { takes: [['Recall_wrap.wav', 1.7, -1]], db: -9 }, recallInside: { takes: [['Recall_inside.wav', 0, -1]], db: -14.5, soft: true }, recallCrack: { takes: [['Recall_crack.wav', 0.78, -1]], db: -8.5 },   // scripts/sfx_recall.mjs
    recallHatch: { takes: [['Recall_hatch.wav', 0.1, -1]], db: 0.5 }, recallLeap: { takes: [['Recall_leap.wav', 0.18, -1]], db: -9.5 }, recallHome: { takes: [['Recall_home.wav', 0.37, -1]], db: -1.5 },
    updraft: { takes: [['Updraft_beat.wav', 0.2, -1]], db: -3 }, dust: { takes: [['Updraft_dust.wav', 0.05, -1]], db: -12, soft: true },   // scripts/sfx_updraft.mjs
    takeoff: { takes: [['Takeoff_light.wav', 0.2, -1]], db: -3 }, land: { takes: [['Landing_light.wav', 0.23, -1]], db: -9 },
    swing: { takes: [1, 2, 3].map(i => [`Claw_swing_${i}.wav`, 0.09, -1]), db: -13, soft: true }, attack: { takes: [1, 2, 3].map(i => [`Claw_hit_${i}.wav`, 0.008, -1]), db: -9 },
    heavySwing: { takes: [['Heavy_swing.wav', 0.09, -1]], db: -11 }, heavy: { takes: [['Heavy_hit.wav', 0.01, -1]], db: -6 },
  },
};
