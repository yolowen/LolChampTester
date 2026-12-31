import { Unit } from './unit.js';
import { SILENT } from './world.js';
import { along, clamp, deg, dirTo, dist, fwd, spring, wrapPi, yawOf } from './math.js';

const CAST_BUFFER = 0.35, TURN_RATE = deg(1500), ACQUIRE = 600, RESPAWN = 6, RECALL = 8, ATTACK_CUT = 0.10, ATTACK_CHAIN = 0.03, SWING_AT = 0.6, RATE_CAP = 1.6;
export const SLOTS = ['Q', 'W', 'E', 'R'];

/**
 * Everything a League champion does that is not specific to one kit: orders, movement, the basic attack cycle, casting,
 * energy or mana, recall, and which body clip should be playing. A champion module subclasses this and adds its spells.
 *
 * Spells are generator functions: `yield* this.wait(0.3)`, `yield* this.dash(...)`. While one runs Kit is locked in it.
 */
export class Champion extends Unit {
  constructor(def, pos, team = 'blue') {
    const s = def.stats;
    super({ name: def.name, team, pos, radius: s.radius ?? 45, hp: s.hp, armor: s.armor, mr: s.mr, isChampion: true });
    this.def = def; this.anim = SILENT; this.level = 1; this.points = 0; this.bought = {}; this.respawnTime = RESPAWN; this.fullOnRecall = true; this.order = null; this.path = []; this.moving = false; this.action = null; this.actionName = '';
    this.cursor = { x: pos.x, z: pos.z - 100 }; this.yaw = Math.PI; this.wantYaw = this.yaw;
    this.maxResource = s.resource?.max ?? 0; this.resource = this.maxResource;
    this.slots = Object.fromEntries(SLOTS.filter(k => def.abilities[k]).map(k => [k, { key: k, def: def.abilities[k], rank: 1, readyAt: 0, cd: 1, bufferedUntil: -1 }]));
    this.atk = { stage: 0, start: -99, hitAt: 0, endAt: -99, nextAt: 0, alt: 0, last: null, queued: null, target: null };
    this.attackLockUntil = 0; this.faceUntil = 0; this.clip = { name: null, until: 0 }; this.idleSince = 0; this.recallEnds = 0; this.hover = 0; this.hoverTarget = 0; this.lean = this.bend = this.tailBend = 0; this.viewYaw = this.yaw; this.look = { x: this.yaw, v: 0 }; this.tip = { x: 0, v: 0 }; this.curl = { x: 0, v: 0 }; this.trail = { x: 0, v: 0 };
  }

  /** Where this champion's own sounds go. The page gives the opponent an outlet of its own, heard from where it stands (view/worldsound.js). */
  get audio() { return this.outlet ?? this.world.audio; }
  // ---- numbers a kit can override -------------------------------------------------------------------------------
  get ad() { return this.def.stats.ad + this.grown('ad') + this.bonusAd; }
  get bonusAd() { return (this.baseBonusAd ?? this.def.stats.bonusAd ?? 0) + (this.bought.ad ?? 0); }
  get attackSpeed() { return this.def.stats.attackSpeed * (1 + this.grown('attackSpeed') + (this.bought.attackSpeed ?? 0)); }
  get moveSpeed() { return this.def.stats.moveSpeed + (this.bought.moveSpeed ?? 0); }
  /** What levels have added to a number so far (League's curve: small steps first). Levels only move in a match (engine/match.js). */
  grown(stat) { const n = this.level - 1; return n ? (this.def.stats.growth?.[stat] ?? 0) * n * (0.7025 + 0.0175 * n) : 0; }
  /** After a level or a purchase: new health and resistances. Health gained is added at once. */
  refresh() { const s = this.def.stats, b = this.bought, hp = Math.round(s.hp + this.grown('hp') + (b.hp ?? 0)); this.hp = this.alive ? this.hp + hp - this.maxHp : 0; this.maxHp = hp; this.armor = s.armor + this.grown('armor') + (b.armor ?? 0); this.mr = s.mr + this.grown('mr') + (b.mr ?? 0); }
  /** May this ability take a point now? League's rule: rank at most half the level, the ultimate at 6, 11 and 16. */
  canLearn(key) { const s = this.slots[key]; return !!s && this.points > 0 && s.rank < (key === 'R' ? 3 : 5) && (key === 'R' ? this.level >= [6, 11, 16][s.rank] : s.rank < Math.ceil(this.level / 2)); }
  learn(key) { if (!this.canLearn(key)) return false; this.points--; this.slots[key].rank++; this.world.log('learn', { key, rank: this.slots[key].rank }); return true; }
  get attackRange() { return this.def.stats.attackRange; }
  attackSet() { return this.def.attack; }
  /** After a fight the body stays in its combat stance (`def.stance`) for a few seconds before it relaxes into idle. */
  baseClip() { const s = this.def.stance; return this.moving ? 'walk' : s && this.now < this.atk.endAt + s.hold ? s.clip : 'idle'; }
  /** Cross-fade between two looping clips, in seconds. */
  fadeBetween(from, to) { const s = this.def.stance; return s && from === s.clip && to === 'idle' ? s.relax : to === 'walk' ? 0.2 : 0.18; }
  onAttackSwing() {}
  onAttackHit() {}
  /** Someone fell to this champion. */
  onSlay() {}
  /** Back at base after a full recall. */
  onRecalled() {}
  onTick() {}
  at(slot, list) { return list[Math.min(list.length, this.slots[slot].rank) - 1]; }
  /** Attack range is centre to centre against a normal-sized (45) target. */
  reach(t) { return this.attackRange - 45 + t.radius; }

  // ---- orders from the player -----------------------------------------------------------------------------------
  orderMove(p) {
    this.interruptAttackForMove(); this.cancelRecall(); this.atk.queued = null;
    this.order = { type: 'move', to: p }; this.path = this.world.arena.findPath(this.pos, p);
  }
  orderAttack(target) { this.cancelRecall(); if (this.order?.target === target) return; if (this.atk.stage === 1) this.cancelWindup(); this.order = { type: 'attack', target }; this.path = []; }
  orderAttackMove(p) { this.orderMove(p); this.order.type = 'attackMove'; }
  /** Left click: swing toward the cursor now, or queue exactly one swing for when the attack timer is up. */
  orderSwing(p) { this.cancelRecall(); if (this.atk.stage !== 1) this.atk.queued = { dir: dirTo(this.pos, p) ?? fwd(this.yaw) }; }
  stop() { this.cancelRecall(); this.order = null; this.path = []; this.atk.queued = null; if (this.atk.stage === 1) this.cancelWindup(); }
  /** `line` { from, to }: for an ability drawn on the ground (`drawn` in its definition), where the key went down and where it came up. */
  press(key, line = null) { const s = this.slots[key]; if (s) { s.bufferedUntil = this.now + CAST_BUFFER; s.line = line; if (this.recallEnds) this.cancelRecall(); } }
  recall() {
    if (this.action || this.atk.stage === 1 || !this.canRecall()) return;
    this.stop(); this.recallEnds = this.now + RECALL; this.oneShot('recall', RECALL, { fade: 0.2, rest: 0.22 }); this.world.log('recall'); this.world.fx.recall(this, RECALL);
  }
  canRecall() { return true; }
  cancelRecall() { if (this.recallEnds) { this.recallEnds = 0; this.clip.until = 0; this.world.log('recallCancelled'); } }

  // ---- body clips ----------------------------------------------------------------------------------------------
  /** Play a clip once and keep it for `hold` seconds; then ease back to walk / idle / whatever baseClip says. With breakOnMove, walking cuts it short, but not in its first `breakAfter` seconds. */
  oneShot(name, hold, { fade = 0.12, rate = 1, rest = 0.12, breakOnMove = false, breakAfter = 0, moveFade = 0.12, loop = false } = {}) {
    this.anim.play(name, { fade, rate, loop }); this.clip = { name, until: this.now + hold, rest, breakOnMove, breakAt: this.now + breakAfter, moveFade, base: false };
  }
  updateClip() {
    const c = this.clip, want = this.baseClip(), broken = !c.base && c.breakOnMove && this.moving && this.now >= (c.breakAt ?? 0);
    if (!c.base && this.now < c.until && !broken) return;
    const h = this.def.halt;   // a run that ends by itself skids to a stop; short steps do not
    if (h && c.base && c.name === 'walk' && want === 'idle' && !this.order && this.now - c.since > h.after) { this.oneShot(h.clip, h.hold, { fade: 0.18, rest: 0.25, breakOnMove: true, moveFade: 0.2 }); return; }
    if (!c.base || c.name !== want) { this.anim.play(want, { fade: broken ? c.moveFade : c.base ? this.fadeBetween(c.name, want) : c.rest ?? 0.12, loop: true }); this.clip = { name: want, base: true, until: 0, since: this.now }; }
    if (want === 'walk') this.anim.setRate(this.moveSpeed / 345);
  }

  /** "No cooldowns" is for the player, not for the opponent. */
  get free() { return this.world.options.noCooldowns && this.team === 'blue'; }
  // ---- spells --------------------------------------------------------------------------------------------------
  cooldownLeft(key) { return this.free ? 0 : Math.max(0, this.slots[key].readyAt - this.now); }
  startCooldown(key, s) { const k = this.slots[key]; k.cd = s; k.readyAt = this.now + s; }
  /** What a key does right now: `form(champion)` in an ability may swap its name, text and range while some state lasts. The cooldown stays one. */
  ability(key) { const a = this.def.abilities[key]; return a?.form?.(this) ?? a; }
  cost(key) { return this.free ? 0 : this.slots[key].def.cost ?? 0; }
  canCast(key) {
    const s = this.slots[key], recast = !!s.def.recast?.(this);
    return s.rank > 0 && !this.action && !this.stunned && (recast || (this.cooldownLeft(key) <= 0 && this.resource >= this.cost(key))) && (s.def.ready?.(this) ?? true);
  }
  updateCasts() {
    for (const key of SLOTS) {
      const s = this.slots[key]; if (!s || s.bufferedUntil < this.now || !this.canCast(key)) continue;
      s.bufferedUntil = -1; const recast = !!s.def.recast?.(this);
      if (!recast) { this.resource -= this.cost(key); if (s.def.cooldown) this.startCooldown(key, this.at(key, s.def.cooldown)); }
      this.world.log('cast', { key, recast }); this.idleSince = this.now;
      const gen = s.def.cast.call(this, { ...this.aim(), line: s.line }, recast); s.line = null;
      if (gen?.next) this.run(gen, key);
      return;
    }
  }
  /** Direction and distance from the champion to the cursor. */
  aim() { const d = dirTo(this.pos, this.cursor); return { dir: d ?? fwd(this.yaw), dist: d ? dist(this.pos, this.cursor) : 0 }; }
  face(dir) { this.yaw = this.wantYaw = yawOf(dir); this.faceUntil = 0; }
  /** Turn to `dir` and stay turned that way for `s` seconds, even while walking somewhere else (a spell thrown on the move). */
  holdFace(dir, s) { this.face(dir); this.faceUntil = this.now + s; }
  /** Lock the champion into a spell until its generator finishes. Orders given meanwhile are carried out afterwards. */
  run(gen, name) {
    if (this.atk.stage === 1) this.atk.nextAt = this.now;
    this.atk.stage = 0; this.atk.queued = null; if (this.order?.type !== 'attack') { this.order = null; this.path = []; }
    this.moving = false; this.action = gen; this.actionName = name; this.stepAction(0);
  }
  stepAction(dt) { if (this.action?.next(dt).done) { this.action = null; this.actionName = ''; } }
  /** Stunned, thrown or shoved in the middle of something: the spell or swing is over. A dash across a wall ends beside it. */
  interrupt() {
    if (this.atk.stage === 1) this.cancelWindup(); if (!this.action) return; const was = this.actionName; this.action = null; this.actionName = ''; this.clip.until = 0; Object.assign(this.pos, this.world.arena.nearestOpen(this.pos)); this.onInterrupt(was); this.world.log('interrupted', { name: was });
  }
  onInterrupt() {}
  *wait(s) { const end = this.now + s; while (this.now + 1e-9 < end) yield; }
  /** Straight-line dash. `onStep(from, to)` sees every segment, so a fast dash cannot skip past anyone. */
  *dash(to, { speed, duration, onStep }) {
    const from = { ...this.pos }, len = dist(from, to), dir = dirTo(from, to), T = Math.max(duration ?? 0, speed ? len / speed : 0), t0 = this.now;
    for (;;) {
      const k = T > 0 ? clamp((this.now - t0) / T, 0, 1) : 1, prev = { ...this.pos };
      if (dir) Object.assign(this.pos, along(from, dir, len * k)); onStep?.(prev, this.pos);
      if (k >= 1) return; yield;
    }
  }

  // ---- basic attack: timer = windup + cooldown. Locked during the windup, free after the hit --------------------
  interruptAttackForMove() { if (this.atk.stage === 1) this.cancelWindup(); else if (this.atk.stage === 2) this.atk.stage = 0; }
  cancelWindup() { this.atk.stage = 0; this.atk.nextAt = this.now; this.clip.until = 0; this.clip.rest = 0.10; this.world.log('attackCancelled'); }
  startAttack({ target, dir }) {
    const a = this.atk, set = this.attackSet(), now = this.now, fresh = now - a.nextAt >= 3 || a.set !== set, chained = a.stage === 2;
    if (fresh) a.alt = 0;
    let clip = set.clips[a.alt % set.clips.length];
    if (!fresh && set.heavy && a.last !== set.heavy.clip && this.world.random() < set.heavy.chance) clip = set.heavy.clip; else a.alt++;
    const period = 1 / this.attackSpeed, rate = Math.min(RATE_CAP, set.length / period);
    // the clips of a set end where the next one begins, so those join almost without a fade; the heavy one starts from its own pose and is eased into
    const seam = chained && now >= a.endAt - 0.05 && clip !== set.heavy?.clip && a.last !== set.heavy?.clip;
    const fade = seam ? ATTACK_CHAIN : chained && now < a.endAt - 0.05 ? ATTACK_CUT : set.fadeIn;
    a.nextAt = (now - a.nextAt < 0.05 ? a.nextAt : now) + period;     // a chained attack counts from when it was due
    Object.assign(a, { stage: 1, start: now, swingAt: now + set.hit / rate * SWING_AT, hitAt: now + set.hit / rate, endAt: now + set.length / rate, last: clip, set, target, dir, queued: null });
    this.face(dir); this.moving = false;
    this.oneShot(clip, set.length / rate, { fade, rate, rest: set.restFade, breakOnMove: true, moveFade: 0.10 });
    this.world.log('attackStart', { clip, period, rate });
  }
  updateAttack(dt) {
    const a = this.atk;
    if (a.stage === 1 && a.swingAt && this.now >= a.swingAt) { a.swingAt = 0; this.onAttackSwing(a.last, a.hitAt - this.now); }   // the claw leaves its wind-up
    if (a.stage === 1 && this.now + dt / 2 >= a.hitAt) {
      a.stage = 2;
      const t = a.target ?? this.world.inCone(this, this.pos, this.yaw, this.attackRange, 90).sort((p, q) => dist(p.pos, this.pos) - dist(q.pos, this.pos))[0] ?? this.world.targets(this).find(u => u.isStructure && dist(u.pos, this.pos) <= this.reach(u) && Math.abs(wrapPi(yawOf(dirTo(this.pos, u.pos) ?? a.dir) - this.yaw)) < 0.9);
      this.world.log('attackHit', { clip: a.last, after: this.now - a.start, target: t?.alive ? t.name : null });
      if (t?.alive && this.blinded) { this.world.log('miss', { who: this.name }); this.world.fx.label(t, 'Miss'); }
      else if (t?.alive) { this.world.damage(this, t, this.ad, 'physical', 'Attack'); this.onAttackHit(t); this.def.attack.onHitFx?.(this, t); }
    }
    if (a.stage === 2 && this.now >= a.endAt && this.now > a.nextAt + 0.05) a.stage = 0;
    if (this.action || this.stunned || a.stage === 1 || this.now < this.attackLockUntil || this.recallEnds || this.now < a.nextAt) return;
    if (a.queued) return this.startAttack({ target: null, dir: a.queued.dir });
    const t = this.attackTarget();
    if (t && dist(this.pos, t.pos) <= this.reach(t)) this.startAttack({ target: t, dir: dirTo(this.pos, t.pos) ?? fwd(this.yaw) });
  }
  attackTarget() {
    const o = this.order; if (!o) return null;
    if (o.type === 'attack') { if (!o.target.alive || !this.world.visible(o.target, this.team)) { this.order = null; return null; } return o.target; }
    if (o.type === 'attackMove') return this.world.targets(this).filter(u => dist(u.pos, this.pos) - (u.isStructure ? u.radius : 0) <= ACQUIRE).sort((p, q) => dist(p.pos, this.pos) - p.radius - dist(q.pos, this.pos) + q.radius)[0] ?? null;
    return null;
  }

  // ---- walking: full speed on the frame of the command, the body turns while it goes -----------------------------
  updateMove(dt) {
    this.moving = false;
    const walkLocked = this.action || this.stunned || this.atk.stage === 1 || this.recallEnds || this.rooted;
    if (!walkLocked && this.order) {
      const t = this.attackTarget(); let to = null, stopAt = 0;
      if (t) {
        if (dist(this.pos, t.pos) > this.reach(t)) {   // in reach = stand still: even one small step here would cut the attack clip short
          if (this.world.arena.clearLine(this.pos, t.pos)) { to = t.pos; stopAt = this.reach(t) - 5; }
          else { if (!this.path.length || this.now > (this.repathAt ?? 0)) { this.path = this.world.arena.findPath(this.pos, t.pos); this.repathAt = this.now + 0.25; } to = this.path[0]; }
        }
      } else if (this.order) {
        if (!this.path.length && this.order.type === 'attackMove') this.path = this.world.arena.findPath(this.pos, this.order.to);
        to = this.path[0]; if (!to) this.order = null;
      }
      if (to) this.walkToward(to, stopAt, dt, t);
    }
    if (!this.action && this.atk.stage !== 1 && this.now >= this.faceUntil) { const d = wrapPi(this.wantYaw - this.yaw), m = TURN_RATE * dt; this.yaw = wrapPi(this.yaw + clamp(d, -m, m)); }
  }
  walkToward(to, stopAt, dt, chasing) {
    const d = dist(this.pos, to), step = Math.min(this.moveSpeed * this.pace * dt, d - stopAt), dir = this.flow(dirTo(this.pos, to), d, chasing);
    if (dir && step > 0) {
      this.wantYaw = yawOf(dir); const before = { ...this.pos };
      Object.assign(this.pos, along(this.pos, dir, step)); this.collide(dir, step * 1.6); this.moving = true;
      this.stuck = dist(before, this.pos) < step * 0.1 ? (this.stuck ?? 0) + dt : 0;
      if (this.stuck > 0.3 && !chasing) { this.order = null; this.path = []; this.moving = false; this.stuck = 0; }
    }
    if (!chasing && dist(this.pos, to) < 3) { this.path.shift(); if (!this.path.length) this.order = null; }
  }
  /** Bend the way round enemy minions that stand in it, on the side with fewer of them. Own minions step aside by themselves. */
  flow(dir, left, chasing) {
    if (!dir || this.now < (this.slipUntil ?? 0)) return dir; let side = 0, close = 0;
    for (const u of this.world.units) {
      if (!u.isMinion || !u.alive || u.team === this.team || u === chasing) continue; const x = u.pos.x - this.pos.x, z = u.pos.z - this.pos.z, ahead = x * dir.x + z * dir.z, off = x * dir.z - z * dir.x, room = this.room(u) + 12; if (ahead < -20 || ahead > Math.min(left, 260)) continue;
      side += off + (off < 0 ? -1 : 1) * 40; if (Math.abs(off) < room) close = Math.max(close, 1 - (Math.max(0, ahead) - room) / 120);
    }
    if (close <= 0) { this.round = 0; return dir; } if (!this.round || this.now > this.roundUntil) { this.round = side > 0 ? -1 : 1; this.roundUntil = this.now + 0.7; }
    const k = Math.min(1, close) * 2.2 * this.round, l = Math.hypot(1, k); return { x: (dir.x + dir.z * k) / l, z: (dir.z - dir.x * k) / l };
  }
  /** How close Kit's middle may come to someone. Minions leave a little more room than their health circle says. */
  room(u) { return u.isMinion ? 35 + u.radius * 0.75 : 45 + u.radius; }
  /** Until `slipUntil` (after a leap into a wave) minions do not block. Whoever still stands in one after that is eased out, `ease` per frame, instead of popping out. */
  collide(dir, ease = Infinity) {
    const slip = this.now < (this.slipUntil ?? 0), soft = this.now < (this.slipUntil ?? 0) + 0.5;
    for (const u of this.world.units) {
      if (u === this || !u.alive || u.basicOnly || (u.isMinion && (slip || u.team === this.team))) continue; const min = this.room(u), d = dist(this.pos, u.pos); if (d >= min) continue;
      const n = dirTo(u.pos, this.pos) ?? { x: 1, z: 0 }; Object.assign(this.pos, along(u.pos, n, u.isMinion && soft ? Math.min(min, d + ease) : min));
      if (dir && n.x * dir.x + n.z * dir.z < -0.98) { this.pos.x += dir.z * 1.5; this.pos.z -= dir.x * 1.5; }   // slip round a head-on block
    }
    this.world.arena.pushOut(this.pos, 45);
  }

  takeDamage(n, source) { this.cancelRecall(); super.takeDamage(n, source); }
  die(by) {
    super.die(by); this.action = null; this.actionName = ''; this.order = null; this.path = []; this.moving = false; this.atk.stage = 0; this.atk.queued = null; this.recallEnds = 0; this.shields = [];
    for (const s of Object.values(this.slots)) s.bufferedUntil = -1; this.respawnAt = this.now + this.respawnTime; this.onDeath(); this.world.fx.fallen(this);
  }
  /** A kit clears its own running states here. */
  onDeath() {
    const d = this.def.defeat; this.fall = null; if (!d) { this.anim.play('hit', { fade: 0.08 }); return; }
    this.fall = { ...(this.hover > 20 ? d.air : d.ground), from: this.hover }; this.anim.play(this.fall.clip, { fade: 0.08 });
  }
  respawn() {
    this.alive = true; this.order = null; this.path = []; this.hp = this.maxHp; this.resource = this.maxResource; Object.assign(this.pos, this.home); this.stunnedUntil = this.rootedUntil = this.slowedUntil = this.blindUntil = this.knockUntil = 0; this.hover = this.hoverTarget = 0;
    this.yaw = this.wantYaw = Math.PI; this.look = { x: this.yaw, v: 0 }; this.clip = { name: null, until: 0 }; this.idleSince = this.now; this.world.log('respawn'); this.onSpawn();
  }
  update(dt) {
    super.update(dt); const now = this.now;
    if (!this.alive) { if (now >= this.respawnAt) return this.respawn(); if (this.fall) { this.hover = this.hoverTarget = this.fall.from * (1 - Math.min(1, (now - this.diedAt) / this.fall.land) ** 2); this.updateLean(dt); } return; }
    this.hp = Math.min(this.maxHp, this.hp + (this.def.stats.hpRegen ?? 1.7) * dt);
    this.resource = Math.min(this.maxResource, this.resource + (this.def.stats.resource?.regen ?? 0) * dt);
    this.onTick(dt);
    if (this.stunned) this.interrupt(); if (this.action) this.stepAction(dt);
    this.updateCasts(); this.updateAttack(dt); this.updateMove(dt);
    if (this.recallEnds && this.def.recall && now >= this.recallEnds - RECALL + this.def.recall.turn) this.yaw = this.wantYaw = 0;   // the body turns to the camera (Kit: with the silk that winds round it, so the tail is inside before the cocoon closes)
    if (this.recallEnds && now >= this.recallEnds) { this.recallEnds = 0; Object.assign(this.pos, this.home); if (this.fullOnRecall) this.hp = this.maxHp; this.clip.until = 0; this.world.log('recalled'); this.onRecalled(); if (this.def.recall) { this.onSpawn(); this.world.fx.arrive(this); } }
    if (this.moving || this.action || this.atk.stage || this.recallEnds) this.idleSince = now;
    if (this.def.fidget && this.clip.base && this.clip.name === 'idle' && now - this.idleSince > 10) { this.idleSince = now; this.oneShot(this.def.fidget.clip, this.def.fidget.hold, { breakOnMove: true }); }
    this.updateClip();
    this.hover += (this.hoverTarget - this.hover) * Math.min(1, 10 * dt); this.updateLean(dt);
  }
  /**
   * How a turn looks (never what it does: `yaw` still snaps round at once, so aiming and hits stay exact). The drawn body eases to the heading, tips into the
   * turn by its turning speed, and `bend` curves it: the head is already looking where the feet are going, the tail comes last. Fights turn it quickly.
   */
  updateLean(dt) {
    const busy = this.action || this.atk.stage === 1 || this.now < this.faceUntil, max = this.leanMax(), b = this.look;
    b.x = this.yaw - wrapPi(this.yaw - b.x); spring(b, this.yaw, busy ? 60 : this.turnEase(), dt); this.viewYaw = wrapPi(b.x);
    const free = busy ? 0 : 1, soft = (v, m) => m * Math.tanh(v / (m || 1));
    spring(this.tip, free * (this.moving ? 1 : 0.35) * soft(b.v * 0.075, max), 16, dt); this.lean = this.tip.x;
    spring(this.curl, free * soft(b.v * 0.11, deg(38)), 18, dt); this.bend = this.curl.x; spring(this.trail, this.bend, 12, dt); this.tailBend = this.trail.x;
  }
  /** How fast the drawn body follows a new heading (1/s). */
  turnEase() { return 15; }
  leanMax() { return this.def.lean ?? 0; }
  onSpawn() { if (this.def.spawn) { this.oneShot(this.def.spawn.clip, this.def.spawn.hold, { fade: 0, breakOnMove: true }); } }
}
