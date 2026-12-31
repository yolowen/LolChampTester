import * as THREE from 'three';

/** How Hadal turns: like a jellyfish. Head and chest look into the turn, the body banks, and skirt, cloak and tentacles are left behind by the water: every joint keeps its old heading
 *  a little longer than the one before, so a turn runs through him from the waist to the tips and swings past once. Laid over whatever clip is playing; looks only, the rules never see it.
 *  And how he carries his speed (yolowen: "If he's moving fast and comes to a quick stop, the skirt follows the speed"): every joint has weight and hangs on him as on a spring. When he stops, it still has his speed, so skirt, tentacles and cloak fly on the way he was going, farther the faster he was, swing past once and sink back. Works for any speed, whatever gave it to him. */
const D2R = Math.PI / 180, ZETA = 0.62, BANK = 30 * D2R, HIPS = 95, CURL = 32 * D2R;   // CURL: a curled tip may bend this far to stay in the stream, less and less the more it is curled back, or it flips over
const TWIST = { spine_1: 0.25, spine_2: 0.35, chest: 0.4, neck: -0.45, head: -0.45 }, STOOP = { spine_1: 0.3, spine_2: 0.35, chest: 0.35, neck: -0.4, head: -0.3 };   // how a command (hadalcall.js) turns and bends him: the chest acts, the head stays on the place it is about
const LOOK = { spine_1: 0.1, spine_2: 0.15, chest: 0.2, neck: 0.2, head: 0.35 };                       // share of the look into the turn
/** speed: how fast each joint follows a turn (1/s), root first. most: how far it may be left behind (degrees). heavy: how fast it swings back (1/s): the slower, the later and longer it flies on. far: how far it flies on when he stops out of PACE (about in radians for one that hangs down). */
const PARTS = [
  { chains: [1, 2, 3, 4, 5, 6, 7, 8].map(i => [...'abc'].map(q => `skirt_${i}_${q}`)), speed: [15, 11.5, 9.5], most: [16, 30, 42], heavy: [5.8, 5.1, 4.5], far: [0.30, 0.52, 0.60] },
  { chains: [1, 2, 3, 4, 5, 6, 7, 8].map(i => [...'abcde'].map(q => `tent_${i}_${q}`)), speed: [13, 10.5, 8.5, 7, 6], most: [20, 38, 54, 68, 80], heavy: [6.2, 5.5, 4.9, 4.5, 4.1], far: [0.45, 0.60, 0.70, 0.75, 0.80] },
  { chains: ['C', 'L1', 'L2', 'L3', 'R1', 'R2', 'R3'].map(n => [...'abcd'].map(q => `cloak_${n}_${q}`)), speed: [18, 14, 11.5, 10], most: [7, 16, 26, 36], heavy: [7.5, 6.6, 5.8, 5.2], far: [0.10, 0.22, 0.36, 0.48] },
  { chains: ['L', 'R'].map(n => [...'ab'].map(q => `filament_${n}_${q}`)), speed: [11, 7], most: [30, 60], heavy: [5.8, 4.6], far: [0.4, 0.8] },
];
const PACE = 335, QUICK = 24, SWAY = 0.42, DRIFT = 0.13, LEAP = 2600;   // his plain speed; how fast his body itself gives up speed (1/s); how much a joint swings past; seconds of speed his body drifts on; faster than this is a blink, not a movement
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), soft = (v, m) => m * Math.tanh(v / m), Y = new THREE.Vector3(0, 1, 0);
const spring = (s, to, w, dt, z = 1) => { for (let n = Math.max(1, Math.ceil(dt * 120)), h = dt / n; n--;) { s.v += (w * w * (to - s.x) - 2 * z * w * s.v) * h; s.x += s.v * h; } return s.x; };
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), A = V(), B = V(), C = V(), O = V(), H = V(), T = V(), R = Q(), R1 = Q(), R2 = Q(), NONE = Q(), P0 = Q(), P1 = Q(), W0 = Q(), E = new THREE.Euler(), M = new THREE.Matrix4();
/** World rotation without the sizes the clips animate (a stretched torso would falsify it). */
const heading = (b, q) => { q.identity(); for (let o = b; o; o = o.parent) q.premultiply(o.quaternion); return q; };

export class HadalTurn {
  constructor(group) {
    this.group = group; const get = n => group.getObjectByName(n), keep = b => ({ b, q: Q(), p: V() });
    this.look = Object.entries(LOOK).map(([n, share]) => ({ ...keep(get(n)), share, twist: TWIST[n], stoop: STOOP[n], nod: n === 'neck' || n === 'head' ? 0.5 : 0 })); this.parts = PARTS.map(p => ({ ...p, lag: p.speed.map(() => ({ x: 0, v: 0 })), pull: p.speed.map(() => ({ x: 0, v: 0 })), chains: p.chains.map(c => c.map(n => keep(get(n)))) }));
    this.spear = keep(get('trident')); this.hand = get('hand_R'); this.all = [...this.look, this.spear, ...this.parts.flatMap(p => p.chains.flat())]; this.on = false;
    this.x = null; this.want = null; this.bank = { x: 0, v: 0 }; this.rear = { x: 0, v: 0 }; this.lead = { x: 0, v: 0 }; this.might = 1; this.since = 9; this.pace = { x: 0, v: 0 }; this.body = { x: 0, v: 0 }; this.way = V(); this.was = null; this.hold = 1;
  }
  /** Before the clip moves on: his own pose back (the mixer skips bones whose value did not change). */
  undo() { if (!this.on) return; this.on = false; for (const k of this.all) { k.b.quaternion.copy(k.q); k.b.position.copy(k.p); } }
  /** True once when he is told to swim back the way he came: time for a jet of the bell. s.want is where he is told to go; s.yaw turns there over several frames and would never show it. */
  sharp(s) { const to = s.want ?? s.yaw, d = this.want === null ? 0 : Math.abs(wrap(to - this.want)); this.want = to; this.about = d; if (!s.glide || d < 100 * D2R || this.since < 0.45) return false; return true; }
  /** He throws himself round: rears back and shoots off (hadalmodel.js, `swing`). Not on every sharp turn: too busy. */
  rearUp() { this.since = 0; }
  /** What his speed does to every joint. Taken from the ground he really covers, so nothing has to tell it about haste, slows or dashes. Only gaining and losing speed counts; turns are the business of the lag above. */
  carry(dt, hold) {
    O.setFromMatrixPosition(this.group.parent.matrixWorld); if (!this.was) this.was = O.clone(); if (dt <= 0) return; A.subVectors(O, this.was).setY(0); this.was.copy(O); let v = A.length() / dt; if (v > LEAP) v = this.pace.x; else if (v > 30) this.way.copy(A).normalize();
    const p0 = this.pace.x; spring(this.pace, Math.min(v, 1100), QUICK, dt); const kick = (p0 - this.pace.x) / PACE; spring(this.body, this.pace.x, 8.5, dt); this.hold += (hold - this.hold) * (1 - Math.exp(-14 * dt)); for (const p of this.parts) p.pull.forEach((l, i) => { l.v += kick; spring(l, 0, p.heavy[i], dt, SWAY); });
  }
  /** s: { yaw, view (the drawn heading), glide }. face: how far he has turned away from where he is going, toward his jelly (hadalmodel.js); the cloth lags behind that too, but he does not bank. might: 0 to 1, how much of it a move leaves room for; hold: the same for the speed he carries. */
  apply(dt, s, might, hold = 1, call = null, face = 0) {
    this.group.parent.updateWorldMatrix(true, false); this.carry(dt, hold);
    const view = s.view + face, spun = face - (this.face ?? 0); this.face = face; if (this.x === null) { this.x = view; for (const p of this.parts) for (const l of p.lag) l.x = this.x; } const x0 = this.x; this.x += wrap(view - this.x); this.since += dt; const w = dt > 0 ? wrap(this.x - x0 - spun) / dt : 0; if (dt > 0) this.rate = w;
    this.might += (might - this.might) * (1 - Math.exp(-12 * dt)); const k = this.might, turn = this.rate ?? 0;
    spring(this.bank, k * soft(turn * 0.09, s.glide ? BANK : BANK * 0.3), 14, dt); spring(this.lead, k * soft(wrap(s.yaw + face - this.x) * 0.55 + turn * 0.06, 42 * D2R), 20, dt);
    spring(this.rear, k * (this.since < 0.13 ? -30 * D2R : this.since < 0.3 ? 9 * D2R : 0), 17, dt);
    for (const p of this.parts) p.lag.forEach((l, i) => spring(l, this.x, p.speed[i], dt, ZETA));
    // the whole body: banks and rears about his middle, not about the ground
    const g = this.group; g.quaternion.setFromEuler(E.set(this.rear.x, face, -this.bank.x, 'YXZ')); g.position.set(0, HIPS, 0).sub(A.set(0, HIPS, 0).applyQuaternion(g.quaternion));
    const on = this.hold * 50 * Math.tanh(Math.max(0, this.body.x - this.pace.x) * DRIFT / 50); if (on > 0.05) g.position.add(A.copy(this.way).multiplyScalar(on).applyQuaternion(heading(g.parent, P0).invert()));   // he does not stop dead: his body drifts on a little and comes back
    for (const q of this.all) { q.q.copy(q.b.quaternion); q.p.copy(q.b.position); } this.on = true; g.updateWorldMatrix(true, true); M.copy(this.hand.matrixWorld).invert().multiply(this.spear.b.matrixWorld);
    // head first
    for (const l of this.look) { heading(l.b.parent, P0); l.b.quaternion.premultiply(R.setFromAxisAngle(A.copy(Y).applyQuaternion(P0.invert()), this.lead.x * l.share + (call ? call.turn * l.twist + call.look * l.nod : 0))); if (call?.bend) { heading(l.b.parent, P0); l.b.quaternion.premultiply(R.setFromAxisAngle(A.set(Math.cos(view), 0, -Math.sin(view)).applyQuaternion(P0.invert()), call.bend * l.stoop)); } } g.updateWorldMatrix(false, true);
    // the trident stays in the hand
    const t = this.spear.b; M.premultiply(this.hand.matrixWorld); T.setFromMatrixPosition(M); t.parent.worldToLocal(T); t.position.copy(T); R.setFromAxisAngle(Y, this.lead.x * (LOOK.spine_1 + LOOK.spine_2 + LOOK.chest) + (call?.turn ?? 0)); heading(t.parent, P0); W0.copy(P0).multiply(this.spear.q).premultiply(R); t.quaternion.copy(P0.invert()).multiply(W0);
    // left behind by the water
    O.setFromMatrixPosition(g.parent.matrixWorld);
    for (const p of this.parts) { const back = p.lag.map((l, i) => k * soft(l.x - this.x, p.most[i] * D2R)), fly = p.pull.map((l, i) => { const d = l.x * p.heavy[i]; return this.hold * 1.6 * Math.tanh((d < 0 ? 0.7 : 2.6) * d * p.far[i] / 1.6); }); if (back.every(b => Math.abs(b) < 1e-3) && fly.every(b => Math.abs(b) < 2e-3)) continue; for (const c of p.chains) this.trail(c, back, fly); }
  }
  /** One chain: every joint is meant to be where it would lie had he not turned so far yet; lengths stay. fly: how far its speed carries it on. */
  trail(c, back, fly) {
    heading(c[0].b.parent, P0); P1.copy(P0); H.setFromMatrixPosition(c[0].b.matrixWorld); let len = 0;
    c.forEach(({ b, q }, i) => {
      A.setFromMatrixPosition(b.matrixWorld); W0.copy(P0).multiply(q); if (c[i + 1]) { B.setFromMatrixPosition(c[i + 1].b.matrixWorld); len = B.distanceTo(A); } else B.copy(A).add(C.set(0, len, 0).applyQuaternion(W0));
      R.setFromAxisAngle(Y, back[i]); C.copy(B).sub(A).normalize().applyQuaternion(R); T.copy(B).sub(O).applyQuaternion(R).add(O).sub(H).addScaledVector(C, len * 0.8).normalize(); R1.setFromUnitVectors(C, T); const far = C.angleTo(T), most = CURL * 1.6 * (1 - far / Math.PI); if (far > most) { R1.slerp(NONE, 1 - most / far); T.copy(C).applyQuaternion(R1); } R1.multiply(R); if (fly[i]) { C.crossVectors(T, this.way).add(B.crossVectors(this.way, Y).multiplyScalar(0.45)); const s = C.length(); if (s > 1e-3) { R2.setFromAxisAngle(C.divideScalar(s), Math.min(fly[i] * Math.min(1, s), 0.9 * Math.acos(Math.max(-1, Math.min(1, T.dot(this.way)))))); R1.premultiply(R2); } }   // what streams straight out behind him swings through underneath him (the 0.45). T stays where the turn puts it: the next joint aims from there, or it would take the flight back again. T: where it should point, C: where it would point turned as a whole
      R.copy(R1).multiply(W0); b.quaternion.copy(P1).invert().multiply(R); P1.copy(R); P0.copy(W0); H.addScaledVector(T, len);
    });
  }
}
