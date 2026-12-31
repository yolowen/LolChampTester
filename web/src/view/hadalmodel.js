import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Animator } from './animator.js';
import { flesh, sandy } from './hadalskin.js';
import { FALL, dull, gone, glimmer } from './hadalfall.js';
import { HadalTurn } from './hadalturn.js';
import { HadalCall } from './hadalcall.js';

/** Hadal's real body: the model and its clips (docs/HADAL_MODEL.md, docs/HADAL_MOVES.md). Looks only: it is told what he is doing (`figure()` in champions/hadal) and picks the clip.
 *  Clips are made in metres; 80 units a metre keeps him as tall as the other champions. */
const SCALE = 80, FILE = 'champions/hadal/hadal.glb', LANCE = 'champions/hadal/lance.glb', PACE = 335, SHUT = 0.2, CALM = 0.8, BORED = 9, READY = 2.5, FILLED = 0.36;   // CALM: standing still this long he plants the lance (The Watch), after BORED seconds more he listens. READY: seconds in the fighting stance after a blow.  FILLED: where in `glide` the bell is nearly full
/** One-shot moves. hit: when the blow lands in the clip, so faster attacks land on time. free: from this moment on (attacks: this long after the blow) walking takes over. told: from here on a command to the jelly may take over, if not AFTER the blow. */
const MOVES = {
  attack: { clips: ['attack1'], hit: 0.5, free: 0.1, fade: 0.1 }, stab: { clips: ['stab'], hit: 0.212, free: 0.15, fade: 0.05 }, rip: { clips: ['rip'], free: 0.24, fade: 0.04 }, ink: { clips: ['ink'], free: 0.45, fade: 0.06 }, dark: { clips: ['dark'], free: 0.55, fade: 0.07 },
  riptide: { clips: ['riptide'], hit: 0.233, free: 0.14, fade: 0.04 }, sand: { clips: ['sand'], free: 0.5, told: 0.44, fade: 0.05 }, send: { clips: ['send'], free: 0.36, fade: 0.05 }, dive: { clips: ['dive'], fade: 0.05 }, rise: { clips: ['rise'], free: 0.48, fade: 0 },   // riptide: hit is when the dash ends, so the bell bursts open exactly where he stops; free counts from there
  flare: { clips: ['flare'], free: 0.26, fade: 0.03 }, spawn: { clips: ['spawn'], free: 0.5, fade: 0 }, land: { clips: ['land'], free: 0.66, fade: 0 }, die: { clips: ['die'], fade: 0.12 }, recall: { clips: ['strand'], fade: 0.25 },
};
/** Basic attacks (docs/HADAL_MOVES.md): the thrust ends in the coil on his left (`stance2`), where the sweep begins, and that ends in the one on his right (`stance`), where the thrust begins. yolowen, 2026-12-30: "my concern is that such dramatic attacks will look strange at high attack speed": so only the winding up, `from` seconds of the clip,
 *  gets shorter with more attack speed; the strike and all that follows always play at the speed `pace`. brief: blows that land sooner than this come so fast that the full ones have no time to end: the compact clips (`q`). That is from 1.02 blows a second on, where the rules' wind-up is as short as it gets. */
const PACED = { from: 0.37, pace: 1.5625, brief: 0.205 };
/** Joins (yolowen's rule: every move has a worked-out way in and out, never only a blend). free: from here on he may already swim off; until then he does what has to be done first. */
const JOINS = { attack1_go: { fade: 0.07 }, attack2_go: { fade: 0.07 }, attack2q_go: { fade: 0.07 }, brake: { fade: 0.1 }, riptide: { fade: 0.18, free: 0 }, riptide_go: { fade: 0.07 }, stab_go: { fade: 0.06 }, sand_go: { fade: 0.06 }, haul: { fade: 0.11, free: 0.46, go: 'haul_go' }, reel: { fade: 0.10, free: 0.46, go: 'reel_go' }, haul_go: { fade: 0.10 }, reel_go: { fade: 0.10 }, tug: { fade: 0.09 }, heave: { fade: 0.12 }, swing: { fade: 0.07 }, strand_in: { fade: 0.12 }, pull: { fade: 0.14, free: 0 }, pull_go: { fade: 0.14 }, drop: { fade: 0.12, free: 0.36 } };
/** Moves with a way of their own into swimming on. until: later than this (seconds into the move) the way out to standing has gone too far for it and he simply swims off. since: both ways run side by side from here on, so it may also be entered later, at most `last` seconds into it. */
const GO = { riptide: { join: 'riptide_go', until: 9 }, stab: { join: 'stab_go', until: 0.46 }, sand: { join: 'sand_go', until: 9, since: 0.5, last: 0.34 } }, PLANTED = new Set(['plant', 'watch', 'listen', 'curl']);
/** Commands he gives with his whole body: he turns to the jelly and pulls on its thread (yolowen: "I love the idea of him pulling on the tether"). He has no feet on the ground, so he can turn any way while he swims on; it never stops him. While his arms are busy with something else, only the gesture of hadalcall.js is left.
 *  W cracks the thread like a whip, E tears it back like a ripcord (yolowen, 2026-12-29). home: from here on he turns back to where he was going. */
const PULLS = { burst: { clip: 'haul', home: 0.52 }, spin: { clip: 'reel', home: 0.52 }, fetch: { clip: 'heave', home: 0.60 } }, AFTER = 0.08, LATE = 0.16, HANDS = new Set(['haul', 'reel']);
/** The tether in his movement (yolowen: "incorporate them into movement"; storyboard review/hadal_lead/board.jpg). At moments, never on every stroke, or W and E lose their weight: `tug` when he sets off after he has stood, `swing` when he is sent back the way he came (SWINGS.about: turned at least this far, .rest: not again for so many seconds, .near: the jelly is at least this far off, .swum: he has been swimming this long without a sharp turn, so that dodging to and fro never sets it off, .peace: so long since he last struck, commanded or was hurt; yolowen, 2026-12-29: "a little bit busy"), `heave` (PULLS.fetch) when the jelly was left too far behind and swims home: over the shoulder like a weight, he never turns round (yolowen, 2026-12-29: "he just yanks it from over the shoulder ... can maintain his orientation"). In between the thread only trails from his hand.
 *  round: from when to when he turns his left side to the jelly; out: from when to when he turns into the new direction. Looks only: where he is and how fast he turns is not touched. */
const STOOD = 0.8, SWINGS = { about: 2.2, rest: 6, near: 110, swum: 1.2, peace: 3, round: [0, 0.17], out: [0.20, 0.44] }, ON = new Set(['tug', 'swing', 'heave']);
const SWUM = 0.4, SET = [1.42, 6.7], UP = [0.35, 0.42], ZIP = [7.08, 0.55, 900], CAUGHT = 0.24, DOWN = 0.3;   // SWUM: this long he must have been swimming to need a brake. SET: when in the recall the lance stands in the ground. UP: from when on it is over his head, and where in `riptide` it is there too: broken off in the whirl, he lets it run out the same way. ZIP: when he is torn up, in how many seconds, how high. CAUGHT: when his own bell catches him after a recall broken off that late. DOWN: how long he is let down at home
/** How much of the turning (hadalturn.js) shows during a move. */
const SWING = { attack: 0.45, stab: 0.35, rip: 0.35, ink: 0.4, dark: 0.5, flare: 0.4, riptide: 0, sand: 0.3, send: 0.35, dive: 0, rise: 0.3, spawn: 0, land: 0.2, die: 0, recall: 0, stunned: 0.5 };
/** How much of the speed he carries (hadalturn.js) shows during a move. */
const CARRY = { attack: 0.6, stab: 0.4, sand: 0.5, send: 0.6, riptide: 0, dive: 0, rise: 0, spawn: 0, land: 0, die: 0.6 };
/** Moves in which his lights and the cups of the lance blaze up. */
const BLAZE = { flare: 1.4, stab: 1.0, riptide: 1.1, sand: 1.2, send: 1.0, dive: 0.6, rise: 1.8, land: 0.9 };
/** Into which looping pose he melts how slowly, and which are played once. The Watch: `plant`, `watch`, `listen`; `curl` while the light is out. */
const FADE = { shroud_in: 0.05, idle: 0.2, plant: 0.18, watch: 0.1, listen: 0.1, curl: 0.45 }, ONCE = new Set(['shroud_in', 'plant', 'listen']);
const clamp01 = x => Math.min(1, Math.max(0, x)), soft01 = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

const P2 = new THREE.Vector3(), P3 = new THREE.Vector3();
export class HadalModel {
  static async load(onProgress, url = FILE) { const get = new GLTFLoader(), [body, lance] = await Promise.all([get.loadAsync(url, onProgress), get.loadAsync(LANCE)]); arm(body.scene, lance.scene); return new HadalModel(body); }
  constructor(gltf) {
    this.group = new THREE.Group(); const o = gltf.scene; o.scale.setScalar(SCALE); this.group.add(o); this.glow = []; this.skin = []; this.end = { dull: { value: 0 }, gone: { value: 0 } }; this.solid = new Set(); this.casts = true; this.lasts = FALL.gone;   // lasts: so long he can be seen after his defeat (stage.js)
   
    o.traverse(m => { if (!m.isMesh) return; m.castShadow = m.receiveShadow = true; this.solid.add(m); m.frustumCulled = false; const k = m.material; if (k.name === 'M_Hadal_Lance') { this.cups = k; for (const t of [k.map, k.normalMap]) if (t) t.anisotropy = 8; return; } if (k.map) k.map.anisotropy = 8; const shines = k.name === 'M_Hadal_Glow', list = shines ? this.glow : this.skin; if (list.includes(k)) return; list.push(k); if (shines) { k.emissiveMap = k.map; k.emissive.set(0xffffff); } else this.under = flesh(k); }); const all = new Set(); o.traverse(m => { if (m.isMesh) all.add(m.material); }); for (const k of all) sandy(k, this.end);
    this.anim = new Animator(o, gltf.animations); this.has = n => this.anim.names.includes(n); this.name = null; this.at = 0; this.busy = null; this.base = null; this.turn = 0; this.coil = 'R'; this.sweeps = false; this.shut = 0; this.still = 0; this.watched = 0; this.light = 0.8; this.fight = 0; this.swum = 0; this.way = null; this.fall = null; this.after = null; this.face = 0; this.said = 9e9; this.pull = null; this.swung = 9; this.peace = 9; this.straight = 0; this.lead = 0; this.home = null; this.swim = new HadalTurn(this.group); this.call = new HadalCall(this.group); this.melt = new Melt(this.group);
  }
  /** Starts a clip at once; the pose he was in melts into it (see Melt). fade 0: no melting. */
  play(name, { fade = 0.12, ...how }) { this.call.undo(); this.swim.undo(); if (this.anim.current && fade > 0) this.melt.from(fade); else this.melt.end(); this.anim.play(name, { ...how, fade: 0 }); }
  /** A join: a short clip of its own between two moves. Any command cuts it off. */
  join(name, at = 0, rate = 1, fade = JOINS[name]?.fade) { if (!this.has(name)) return false; const j = JOINS[name]; this.play(name, { fade, rate }); if (at) this.anim.current.action.time = at; this.way = { name, t: at, T: this.anim.current.action.getClip().duration, free: j.free ?? Infinity }; this.base = null; return true; }
  /** Told to pull: as soon as whatever he was doing has landed. While he swims, `busy` ends long before the rules have finished with the spell (`s.name`): then his arms are free too. Told a little too early, it is tried again until LATE seconds into the command; after that it stays a gesture. */
  tug(s, call = s.call) {
    const p = PULLS[call.does], b = this.busy; if (!p || !this.has(p.clip) || s.dark || s.name !== 'idle' && !(MOVES[s.name] && (!b || s.t >= (MOVES[s.name].hit && s.hit ? s.hit + AFTER : MOVES[s.name].told ?? b.free)))) return false;
    if (!this.join(p.clip, call.t, 1, b || this.pull ? 0.17 : undefined)) return false; this.busy = null; this.fight = 0; this.pull = { ...p, does: call.does, t: call.t, born: call.t, from: Math.atan2(Math.sin(this.face), Math.cos(this.face)), rel: null, had: call.does === 'fetch' ? this.out ?? 0 : 0 }; return true;
  }
  /** Where he is on the map. Not `group.parent.position`: that is his height inside his own root, always 0, 0. */
  place() { return P2.setFromMatrixPosition(this.group.parent.matrixWorld); }
  /** The jelly is behind him, so that he can pull it over the shoulder. */
  behind(s) { const j = s.jelly, g = this.place(); return !!j && Math.cos(Math.atan2(j.x - g.x, j.z - g.z) - s.view) < 0.2; }
  /** The sharp turn: he hangs in the thread, his left side to the jelly, and is let go into the new direction. */
  swingRound(s) {
    const j = s.jelly, g = this.place(); if (!j || s.dark || this.swung < SWINGS.rest || this.swim.about < SWINGS.about || this.straight < SWINGS.swum || this.peace < SWINGS.peace || Math.hypot(j.x - g.x, j.z - g.z) < SWINGS.near || !this.join('swing')) return false;
    this.swung = 0; this.swim.rearUp(); this.pull = { does: 'swing', t: 0, home: 0.30, from: s.view + this.face, side: null, end: null }; return true;
  }
  /** Which way he is turned, away from his own way, and how much he holds the thread. */
  facing(dt, s) {
    const p = this.pull, on = p && this.way && HANDS.has(this.way.name), f0 = this.face; if (p) p.t += dt; if (!(dt > 0)) return;
    if (p?.does === 'swing' && this.way?.name === 'swing') {
      this.back = null; const g = this.place(), near = (a, b) => b + Math.atan2(Math.sin(a - b), Math.cos(a - b)), by = a => { const d = near(a, 0); return d < -1.2 ? d + 2 * Math.PI : d; }, { round: a, out: b } = SWINGS, j = s.jelly; if (j && p.t < b[0] || p.side === null) { const to = j ? Math.atan2(j.x - g.x, j.z - g.z) - Math.PI / 2 : s.view; p.side = p.side === null ? p.from - by(p.from - to) : near(to, p.side); } p.end = near(s.view, p.t < b[0] ? p.side + by((s.want ?? s.yaw) - p.side) : p.end);   // both turns go by way of the jelly, like somebody who swings round a pole: the thread stays in front of him
      const at = p.from + (p.side - p.from) * soft01(a[0], a[1], p.t), to = at + (p.end - at) * soft01(b[0], b[1], p.t); this.face = near(to - s.view, f0); this.whirl = (this.face - f0) / dt; this.held = soft01(0.02, 0.08, p.t) * (1 - soft01(p.home, p.home + 0.14, p.t)); return;
    }
    if (on && p.t < p.home) { this.back = null; const aim = s.call ?? p.at; p.at = aim; const g = this.place(), to = Math.atan2(aim.x - g.x, aim.z - g.z) - s.view, near = Math.atan2(Math.sin(to - (p.rel ?? p.from)), Math.cos(to - (p.rel ?? p.from))); p.rel = (p.rel ?? p.from) + near; this.face = p.from + (p.rel - p.from) * soft01(p.born, Math.max(0.18, p.born + 0.14), p.t); this.whirl = p.t > p.born + dt * 1.5 ? (this.face - f0) / dt : 0; }
    else { const T = this.busy ? 0.2 : 0.4; if (this.back?.T !== T) { const v = Math.max(-18, Math.min(18, this.whirl ?? 0)); this.back = { from: this.face - 2 * Math.PI * Math.round((this.face + 0.08 * v) / (2 * Math.PI)), v, t: 0, T }; }
      this.back.t += dt; const u = Math.min(1, this.back.t / T), was = this.face; this.face = this.back.from * (2 * u ** 3 - 3 * u * u + 1) + this.back.v * T * (u ** 3 - 2 * u * u + u); this.whirl = this.back.t > dt * 1.5 ? (this.face - was) / dt : this.back.v; if (p && (!on && !this.way?.name.endsWith('_go') && this.way?.name !== 'heave' || p.t > 1.1)) this.pull = null; }
    this.held = this.pull ? Math.max(this.pull.had, soft01(0.03, 0.10, this.pull.t)) * (1 - soft01(this.pull.home + 0.04, this.pull.home + 0.30, this.pull.t)) : this.way?.name === 'tug' ? this.held : 0;
  }
  /** Told to swim on after a blow: right after the hit he takes the way out made for it; before it he only lets the coil go, later the lance has gone too far and he simply swims off. */
  offBlow() { const n = this.anim.current?.name, t = this.anim.current?.action.time ?? 9; return n?.startsWith('attack') && t > 0.58 && t < 0.76 ? { join: n === 'attack1q' ? 'attack1_go' : n + '_go', until: 9, since: null } : null; }
  /** Which blow comes next: out of the coil on his left the sweep, else the thrust. One that was broken off before it landed is struck again. */
  blow(s) { if (this.fight <= 0) this.coil = 'R'; this.sweeps = this.coil === 'L'; return (this.sweeps ? 'attack2' : 'attack1') + (s.hit < PACED.brief ? 'q' : ''); }
  /** Where in the clip of a blow he is, `t` seconds into it. */
  paced(t, hit) { const { from, pace } = PACED, go = hit - (MOVES.attack.hit - from) / pace; return t < go ? from * t / go : from + (t - go) * pace; }
  begin(move, s) {
    const pulled = !!this.pull; this.pull = null; this.mute = pulled && s.name === 'die'; this.way = null; if (s.name === 'recall' && this.swum > 0.2 && this.join('strand_in')) { this.busy = { free: Infinity }; this.fight = 0; return; }   // out of the swim: the brake and the lance going in are one movement; it ends as `strand` stands just then
    const blow = s.name === 'attack' && s.hit, n = blow ? this.blow(s) : move.clips[this.turn++ % move.clips.length], clip = this.has(n) ? n : null; if (!clip) return; const rate = blow ? 1 : move.hit && s.hit ? move.hit / s.hit : 1;
    this.fight = s.name === 'attack' ? READY : 0; this.busy = { free: move.hit && s.hit ? s.hit + move.free : move.free ?? Infinity }; this.base = null; this.play(clip, { fade: Math.max(pulled ? 0.13 : 0, Math.min(move.fade, (s.hit ?? 1) * 0.4)), rate });
  }
  loop(want, s) {
    if (want === 'idle' && this.fight > 0 && this.has('stance')) want = this.coil === 'L' && this.has('stance2') ? 'stance2' : 'stance'; if (!this.has(want)) want = s.glide ? 'glide' : 'idle';
    const fill = want === 'glide' && this.full; this.full = false; if (want !== this.base) { const calm = !this.base ? 0.16 : FADE[want] ?? 0.14; this.play(want, { fade: calm, loop: !ONCE.has(want) }); this.base = want; }
    if (fill) this.anim.current.action.time = FILLED; if (want === 'glide' || want === 'shroud_glide') this.anim.setRate(Math.max(0.5, (s.speed ?? PACE) / PACE));
  }
  /** s: { name, t, T, hit, lights (0 to 1), closed (0 to 1 while W holds the cloak shut, else null), glide, speed, hurt } */
  update(dt, s) {
    const closed = s.closed !== null && s.closed !== undefined, move = MOVES[s.name], fresh = move && (s.name !== this.name || s.t < this.at - 1e-4), left = this.name, leftAt = this.at; this.name = s.name; this.at = s.t; this.shut = closed ? this.shut + dt : 0;
    if (fresh) this.begin(move, s); else if (this.busy && (!move || s.glide && s.t >= this.busy.free)) { this.busy = null; const go = left === 'attack' ? this.offBlow() : GO[s.name]; if (go && s.glide && s.t < go.until) this.join(go.join, go.since ? Math.min(go.last, Math.max(dt, s.t - go.since)) : dt); }
    const told = s.call && s.call.t < this.said; this.said = s.call?.t ?? 9e9; if (told) this.asked = true; if (this.asked && (!s.call || s.call.t > LATE || this.tug(s))) this.asked = false; const home = s.jelly?.home ?? null, stood = this.still, was = this.base; if (home !== null && this.home === null && home < 0.2 && !this.pull && s.glide && this.behind(s)) this.tug(s, { does: 'fetch', t: 0 }); this.home = home; this.swung += dt; this.peace = this.busy || move || told || s.hurt > 0 ? 0 : this.peace + dt;
    if (left === 'recall' && s.name !== 'recall' && s.name !== 'land') this.brokenOff(leftAt, s, move); if (s.glide) this.went = s.speed ?? PACE;
    if (this.busy && s.name === 'attack' && s.hit) { if (s.t >= s.hit - 1e-3) this.coil = this.sweeps ? 'R' : 'L'; const a = this.anim.current.action; a.time = Math.max(0, this.paced(s.t, s.hit) - dt); }
    this.follow(dt, s, closed); const now = this.anim.current; if (this.busy && s.name === 'attack' && this.has('stance') && now.action.time >= now.action.getClip().duration - 0.02) this.busy = null;   // the blow is over: ready for the next, not frozen
    this.fight = this.busy ? this.fight : Math.max(0, this.fight - dt); const jet = this.swim.sharp(s);
    if (!this.busy && !this.way) {
      if (told && PLANTED.has(this.base) && !s.glide && !s.dark) { this.loop('idle', s); this.still = -0.9; }   // a command wakes him: the lance comes out of the ground, chest and arm are free; when it is done he plants it again
      this.still = s.name === 'idle' && !s.glide && !closed ? this.still + dt : 0; const over = this.anim.current?.action.time >= (this.anim.current?.action.getClip().duration ?? 0) - 0.02;
      if (s.name === 'stunned') this.loop('stunned', s); else if (closed) this.loop(this.shut < SHUT ? 'shroud_in' : s.glide ? 'shroud_glide' : 'shroud_idle', s); else if (s.glide) { if (stood <= STOOD || !s.jelly || s.dark || was !== 'idle' && !PLANTED.has(was) || !this.join('tug')) this.loop('glide', s); }
      else if (s.dark && this.still > 0.3 && this.has('curl')) { this.loop('curl', s); this.fight = 0; this.still = CALM * 0.6; if (this.still <= 0.3) this.still = 0.31; }   // the jelly's light is out: he closes round the lance and waits
      else if (this.base === 'curl' && this.still < CALM) this.loop('idle', s);
      else if (this.fight > 0 || !this.has('watch')) { this.still = 0; this.loop('idle', s); }
      else if (this.base === 'plant' || this.base === 'listen') { if (over) { this.watched = 0; this.loop('watch', s); } }
      else if (this.base === 'watch') { this.watched += dt; if (this.watched > BORED && this.anim.current.action.time < 0.05) this.loop('listen', s); }
      else this.loop(this.still > CALM ? 'plant' : 'idle', s);
    } else this.still = 0; this.swum = s.glide && !this.busy ? this.swum + dt : 0; const air = this.air(dt, s);
    if (jet && this.base === 'glide') this.swingRound(s); this.straight = s.glide && !this.busy && !jet ? this.straight + dt : 0;   // no pulse of the bell on every sharp turn: too busy when he dodges to and fro
    this.call.undo(); this.swim.undo(); this.melt.undo(); this.anim.update(dt); this.melt.apply(dt); this.facing(dt, s); this.call.update(dt, this.reach(dt, s), PLANTED.has(this.base) && !s.glide ? 0.3 : 1); this.swim.apply(dt, s, closed ? 0.8 : this.way?.name === 'swing' ? 0.25 : this.pull ? 0.8 : SWING[s.name] ?? 1, this.pull ? 0.6 : CARRY[s.name] ?? 1, this.call, this.face); this.call.apply(); this.rolled = s.spin || (s.name === 'die' && this.rolled ? Math.min(1, this.rolled + 5 * dt) % 1 : 0); if (this.rolled) this.roll(this.rolled); this.group.scale.set(Math.max(0.001, 1 - 0.97 * air.thin), Math.max(0.001, (1 + 0.6 * air.thin) * (air.thin > 0.99 ? 0 : 1)), Math.max(0.001, 1 - 0.97 * air.thin)); this.group.position.y += air.y; this.ending(s);
    const want = s.name === 'die' ? glimmer(s.t) : s.dark ? 0.22 + 0.16 * Math.max(0, Math.sin(this.at0 = (this.at0 ?? 0) + dt * 1.75)) ** 8 : 0.75 + 0.7 * (s.lights ?? 0) + (closed ? 0.5 * s.closed : 0) + (BLAZE[s.name] ?? 0) * Math.max(0, 1 - s.t / 0.55) + 1.3 * Math.max(0, 1 - (s.told ?? 9) / 0.45) + (s.name === 'recall' ? 0.9 * soft01(6.1, 7, s.t) + 1.3 * soft01(0.35, 1.1, s.t) * (1 - soft01(1.55, 2.6, s.t)) : 0); if (this.under) this.under.value += dt; this.light += (want - this.light) * (1 - Math.exp(-14 * dt));
    for (const k of this.glow) k.emissiveIntensity = this.light; if (this.cups) this.cups.emissiveIntensity = 1.5 * this.light; for (const k of this.skin) k.emissive.setRGB(0.5, 0.2, 0.25).multiplyScalar(0.8 * (s.hurt ?? 0)); this.after?.(); this.tether?.();
  }
  /** His defeat: how far he has turned to black sand (hadalfall.js). Alive he is whole again at once. */
  ending(s) { const t = s.name === 'die' ? s.t : -1; this.end.dull.value = t < 0 ? 0 : dull(t); this.end.gone.value = t < 0 ? 0 : gone(t); const casts = this.end.gone.value < 0.4; if (casts !== this.casts) { this.casts = casts; this.group.traverse(m => { if (m.isMesh && this.solid.has(m)) m.castShadow = casts; }); } }
  /** What his left arm does over the clip: a command, or the thread that runs out, held over the shoulder. And how much the thread trails from his hand. */
  reach(dt, s) {
    const j = s.jelly, trail = j && !s.dark && !this.busy && s.glide ? 1 : 0; this.lead += (trail - this.lead) * (1 - Math.exp(-9 * dt)); if (this.lead < 1e-3) this.lead = 0;
    const p = this.pull, home = j?.home ?? null; if (p || this.mute && s.name === 'die') { this.out = 0; return { ...s, call: null, hold: null }; }   // mute: he falls while he pulls; the gesture must not take over from it
    const want = home === null && j && s.name === 'idle' && s.glide && !this.way ? j.far : 0; this.out = (this.out ?? 0) + (want - (this.out ?? 0)) * (1 - Math.exp(-(want ? 16 : 9) * dt)); if (j) this.jelly = { x: j.x, z: j.z };
    return this.out > 0.01 && this.jelly ? { ...s, hold: { does: 'drag', k: this.out, ...this.jelly } } : { ...s, hold: null };
  }
  /** Where a join goes on, or gives way. */
  follow(dt, s, closed) {
    if (this.busy) { if (this.way?.name === 'strand_in' && s.t >= this.way.T - 0.02) { this.way = null; this.play('strand', { fade: 0 }); this.anim.current.action.time = s.t; } return; }
    if (!this.way) { if (s.name === 'idle' && !s.glide && !closed && this.base === 'glide' && this.swum >= SWUM) this.brake(); return; }
    const w = this.way; w.t += dt * this.anim.current.action.timeScale; const go = w.name.endsWith('_go') || ON.has(w.name); if (w.name === 'tug') this.held = 0.8 * soft01(0.01, 0.06, w.t) * (1 - soft01(0.24, 0.40, w.t));
    if (s.name === 'stunned' || closed || w.t >= w.T - 0.02) this.way = null; else if (go && !s.glide) { this.way = null; if (w.t > 0.25) this.brake(); }
    else if (s.glide && w.name === 'pull' && w.t < 0.16) this.join('pull_go', w.t); else if (s.glide && JOINS[w.name].go && w.t >= w.free) { const late = w.t - w.free; if (late < 0.2) this.join(JOINS[w.name].go, Math.min(late, 0.05), 1, late > 0.05 ? 0.16 : undefined); else this.way = null; }
    else if (s.glide && !go && w.t >= w.free || s.glide && w.name === 'brake') { this.way = null; this.full = w.name === 'brake' && w.t > 0.2 && w.t < 0.68; }   // told to go on while he brakes: the bell is full, so it shuts and is his first stroke
  }
  /** Out of a fast swim it takes him longer to come to rest than out of a slow one; how far everything flies on is up to hadalturn.js. */
  brake(at = 0) { this.join('brake', at, Math.min(1.2, Math.max(0.94, (PACE / (this.went || PACE)) ** 0.4))); }
  /** The recall is broken off: early, he tears the lance out; late, his hand opens and he drops into his own bell. */
  brokenOff(t, s, move) {
    const y = this.height(t); if (y.y > 1) this.fall = { ...y, t: 0 }; const swam = this.way?.name === 'strand_in'; this.way = null; if (move || s.name === 'stunned') return;
    if (t >= SET[1]) this.join('drop'); else if (t > SET[0]) this.join(s.glide ? 'pull_go' : 'pull'); else if (t > UP[0]) s.glide ? this.join('riptide_go') : this.join('riptide', UP[1]); else if (swam && !s.glide) this.brake(t);
  }
  /** How high the tentacle has pulled him, t seconds into the recall, and how thin the speed has drawn him. */
  height(t) { const u = clamp01((t - ZIP[0]) / ZIP[1]); return { y: ZIP[2] * u ** 2.2, thin: soft01(0.5, 1, u) }; }
  air(dt, s) {
    if (s.name === 'recall') { this.fall = null; return this.height(s.t); } if (s.name === 'land' && s.t < DOWN) { const u = s.t / DOWN; return { y: 620 * (1 - u) ** 1.7, thin: 1 - soft01(0, 0.45, u) }; }
    const f = this.fall; if (!f) return { y: 0, thin: 0 }; f.t += dt; const u = clamp01(f.t / CAUGHT); if (u >= 1) this.fall = null; return { y: f.y * (1 - u * u), thin: f.thin * (1 - soft01(0, 0.4, u)) };
  }
  /** How much the thread is in his hand (0 to 1), and where that is. */
  get grip() { return Math.max(this.held ?? 0, this.call.w); }
  hand(out) { this.call.hand.updateWorldMatrix(true, false); return this.call.grip(out); }
  /** While he hauls the jelly home: how much the thread lies over his left shoulder, and where that is. */
  get over() { return this.pull?.does === 'fetch' ? this.held ?? 0 : 0; }
  shoulder(out) { out.setFromMatrixPosition(this.call.up.matrixWorld); out.y += 20; return out; }
  /** The same, and also while the thread only trails from his hand as he swims: where it starts, not how tight it is. */
  get leads() { const j = this.jelly; if (!j || !this.lead) return this.grip; const g = this.place(), h = this.call.grip(P3), d = Math.hypot(j.x - g.x, j.z - g.z) || 1, on = ((h.x - g.x) * (j.x - g.x) + (h.z - g.z) * (j.z - g.z)) / d; return Math.max(this.lead * soft01(-25, 15, on), this.grip); }   // his hand on the far side of him: the thread starts at his waist, it never runs across his body
  /** His left hand and elbow in the world, for the tentacle that winds round it. */
  arm(hand, elbow) { this.left ??= ['hand_L', 'forearm_L'].map(n => this.group.getObjectByName(n)); this.group.updateWorldMatrix(true, true); hand.setFromMatrixPosition(this.left[0].matrixWorld); elbow.setFromMatrixPosition(this.left[1].matrixWorld); }
  /** Q: he drills once round his way while the clip holds him level (1.9 m up). k: 0 to 1. */
  /** Rolls him round his own long axis (the dash); if he falls in the middle of it, the turn runs out. */
  roll(k) { const g = this.group; R1.setFromEuler(E1.set(0, 0, 2 * Math.PI * k, 'ZXY')); P1.set(0, 152, 0); g.position.sub(P1).applyQuaternion(R1).add(P1); g.quaternion.premultiply(R1); }
  dispose() { this.group.removeFromParent(); this.group.traverse(o => { o.geometry?.dispose(); o.material?.map?.dispose(); o.material?.dispose(); }); }
}
/** The Cup Lance (scripts/hadal_lance_game.py) takes the place of the trident that is still part of his body file: the trident's triangles go, the lance hangs on the same bone, so every move fits. */
function arm(body, lance) {
  let bone, inv; body.traverse(m => {
    if (!m.isSkinnedMesh) return; const i = m.skeleton.bones.findIndex(b => b.name === 'trident'), g = m.geometry, si = g.attributes.skinIndex, sw = g.attributes.skinWeight; if (i < 0) return; bone = m.skeleton.bones[i]; inv = m.skeleton.boneInverses[i];
    const on = v => { for (let k = 0; k < 4; k++) if (si.getComponent(v, k) === i && sw.getComponent(v, k) > 0.5) return true; return false; }, a = g.index.array, rest = []; for (let k = 0; k < a.length; k += 3) if (!on(a[k])) rest.push(a[k], a[k + 1], a[k + 2]); g.setIndex(rest);
  });
  if (!bone) return; lance.updateMatrixWorld(true); const all = []; lance.traverse(m => { if (m.isMesh) all.push(m); }); for (const m of all) { m.matrixAutoUpdate = false; m.matrix.makeScale(THICK, THICK, THICK).multiply(inv).multiply(m.matrixWorld); bone.add(m); }
}
/** From one move into another without a flip. Blending two moving clips takes the short way round in every picture anew: when a hand or the trident is about half a turn away, that way changes sides and it
 *  flips over. Here the difference between the old pose and the new clip is measured once, at the cut, and fades away along that one path. */
class Melt {
  constructor(group) { this.list = []; group.traverse(b => { if (b.isBone) this.list.push({ b, q: new THREE.Quaternion(), p: new THREE.Vector3(), s: new THREE.Vector3(), dq: new THREE.Quaternion(), dp: new THREE.Vector3(), ds: new THREE.Vector3() }); }); this.t = 1; this.fade = 1; this.on = this.fresh = false; }
  /** Remembers how he stands now. */
  from(fade) { for (const k of this.list) { k.dq.copy(k.b.quaternion); k.dp.copy(k.b.position); k.ds.copy(k.b.scale); } this.undo(); this.fresh = true; this.t = 0; this.fade = fade; }
  end() { this.undo(); this.fresh = false; this.t = this.fade; }
  /** The clip's own pose back, before it moves on. */
  undo() { if (!this.on) return; this.on = false; for (const k of this.list) { k.b.quaternion.copy(k.q); k.b.position.copy(k.p); k.b.scale.copy(k.s); } }
  apply(dt) {
    if (this.fresh) { this.fresh = false; let far = 0; for (const k of this.list) { k.dq.multiply(INV.copy(k.b.quaternion).invert()).normalize(); if (k.dq.w < 0) k.dq.set(-k.dq.x, -k.dq.y, -k.dq.z, -k.dq.w); k.dp.sub(k.b.position); k.ds.sub(k.b.scale); far = Math.max(far, 2 * Math.acos(Math.min(1, k.dq.w))); } this.fade = Math.max(this.fade, 0.13 * far / Math.PI); }   // a long way takes a moment longer
    if (this.t >= this.fade) return; this.t += dt; const u = clamp01(this.t / this.fade), w = 1 - u * u * (3 - 2 * u); this.on = true;
    for (const k of this.list) { const { b } = k; k.q.copy(b.quaternion); k.p.copy(b.position); k.s.copy(b.scale); b.quaternion.premultiply(INV.identity().slerp(k.dq, w)); b.position.addScaledVector(k.dp, w); b.scale.addScaledVector(k.ds, w); }
  }
}
/** The lance a little bigger with his bigger hands (`lance` in SIZE, scripts/hadal_body_swap.py). */
const THICK = 1.1;
const INV = new THREE.Quaternion(), R1 = new THREE.Quaternion(), E1 = new THREE.Euler(), P1 = new THREE.Vector3();
