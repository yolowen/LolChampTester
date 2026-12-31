import * as THREE from 'three';

/** How Hadal commands his jelly: left arm, chest and head only, laid over whatever he is doing, so it never stops him. He acts toward the place where it happens, wherever that is, and each gesture is his own half of the pair in small,
 *  with the blow at the same moment as the jelly's (docs/HADAL_KIT5.md): lance = a stab with the open hand, burst = he cracks the thread like a whip, spin = he tears it back like a ripcord, clench = he reaches out and tears it to his heart.
 *  Looks only. s.call: { does, t, x, z } from champions/hadal; turning the chest is done by hadalturn.js (it keeps the lance in his hand), the arm is done here. */
const D2R = Math.PI / 180, SHY = [-55 * D2R, 160 * D2R], STRETCH = 0.32;   // SHY: how far to his right (across the chest) and to his left the arm may point. STRETCH: how much longer the arm gets at full reach, to be seen from the game camera
/** Keys: seconds, where the upper arm and the forearm point (toward it, up, to his left), chest turned to his left (degrees), chest bent forward (degrees). The last key is where it lets go; from there it fades in OUT seconds. */
const MOVES = {
  lance: [[0.05, [-0.7, -0.35, 0.7], [0.8, 0.3, 0.1], 30, -8], [0.12, [1, 0.10, 0.12], [1, 0.16, 0], -52, 22], [0.30, [1, 0.14, 0.16], [1, 0.22, 0.04], -44, 16]],
  burst: [[0.07, [0.8, -0.1, 0.5], [1, 0.1, 0], -20, 10], [0.20, [-0.6, 0.45, 0.75], [-0.5, 0.8, 0.2], 40, -18], [0.29, [1, 0.12, 0.12], [1, -0.1, 0], -54, 26], [0.48, [1, -0.05, 0.2], [1, -0.2, 0], -46, 20]],
  spin: [[0.08, [1, -0.1, 0.1], [1, 0, 0], -46, 20], [0.155, [1, -0.06, 0.05], [1, 0.02, 0], -52, 24], [0.25, [-0.8, 0.1, 0.7], [-0.9, 0.4, 0.3], 52, -18], [0.46, [-0.75, 0.05, 0.75], [-0.85, 0.35, 0.35], 46, -14]],
  clench: [[0.08, [0.9, 0.45, 0.2], [1, 0.45, 0], -46, 14], [0.17, [0.95, 0.5, 0.2], [1, 0.5, 0], -50, 16], [0.25, [-0.55, -0.25, 0.85], [0.75, 0.3, -0.75], 34, -10], [0.46, [-0.5, -0.4, 0.8], [0.75, 0.2, -0.75], 26, 4]],
};
/** The same arm, but for as long as it lasts (s.hold): drag = the thread runs out: he has it over the shoulder and leans into it, as `heave` begins. */
const HOLDS = { drag: [[-0.2, 0.8, 0.55], [0.85, 0.5, -0.05], 12, 0] };
const TURN = [38, 15];   // how fast upper arm and forearm may turn (radians a second): while he strikes, while he lets go
const IN = 0.085, OUT = 0.34, NO = new Set(['riptide', 'dive', 'rise', 'recall', 'land', 'spawn', 'die', 'stunned']);   // moves in which his arms are not his own
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion(), A = V(), B = V(), U = V(), F = V(), G = V(), N = V(), D = V(), SIDE = V(), R = Q(), P = Q(), NONE = Q(), UP = new THREE.Vector3(0, 1, 0);
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), soft = x => { const t = Math.min(1, Math.max(0, x)); return t * t * (3 - 2 * t); }, heading = (b, q) => { q.identity(); for (let o = b; o; o = o.parent) q.premultiply(o.quaternion); return q; };

export class HadalCall {
  constructor(group) {
    this.group = group; const get = n => group.getObjectByName(n); this.up = get('upperarm_L'); this.fore = get('forearm_L'); this.hand = get('hand_L');
    this.open = ['hand', 'finger1_a', 'finger1_b', 'finger2_a', 'finger2_b', 'finger3_a', 'finger3_b', 'thumb_a', 'thumb_b'].map(n => get(n + '_L')).filter(Boolean).map(b => ({ b, rest: b.quaternion.clone() }));
    this.all = [this.up, this.fore, ...this.open.map(o => o.b)].map(b => ({ b, q: Q(), s: V() })); this.on = false; this.w = 0; this.left = false; this.fresh = true; this.was = 9e9; this.dir = [V(), V()]; this.room = 1; this.turn = this.bend = this.look = 0;
  }
  undo() { if (!this.on) return; this.on = false; for (const k of this.all) { k.b.quaternion.copy(k.q); k.b.scale.copy(k.s); } }
  /** What the chest does (radians): turn and look to his left, bend forward. Before hadalturn.js. free: 0 to 1, how much of the turning his stance allows. */
  update(dt, s, free = 1) {
    const held = !s.call && s.hold && HOLDS[s.hold.does], c = held ? { ...s.hold, t: 9 } : s.call, m = held ? [[0, ...held]] : c && MOVES[c.does]; this.dt = dt; this.view = s.view; this.room += ((NO.has(s.name) ? 0 : 1) - this.room) * (1 - Math.exp(-22 * dt)); this.w = 0; this.turn = this.bend = this.look = 0; if (!m) return; const last = m[m.length - 1][0]; if (c.t < this.was || c.does !== this.does) this.aimed = false; const first = !this.aimed; this.was = c.t; this.does = c.does; if (!held && c.t >= last + OUT) return;
    this.w = held ? this.room * soft(s.hold.k) : this.room * soft(c.t / IN) * (1 - soft((c.t - last) / OUT)); this.going = held ? true : c.t > last; if (this.w < 1e-3) { this.w = 0; return; }
    this.aimed = true; A.setFromMatrixPosition(this.group.parent.matrixWorld); let rel = wrap(Math.atan2(c.x - A.x, c.z - A.z) - s.view); if (Math.hypot(c.x - A.x, c.z - A.z) < 40) rel = first ? 0 : this.rel; else if (first) { if (rel < -120 * D2R) rel += 2 * Math.PI; } else rel = this.rel + wrap(rel - this.rel); this.rel = rel;   // behind him on his right: over the left shoulder, for the arm would have to go through him. Decided once, in the first picture in which the arm shows (told in the middle of the dash, that is later than the command): it does not change sides when he swims past
    const to = Math.min(SHY[1], Math.max(SHY[0], rel)); this.to = first ? to : this.to + (to - this.to) * (1 - Math.exp(-18 * dt)); this.yaw = s.view + this.to;
    let i = m.findIndex(k => k[0] > c.t); if (i < 0) i = m.length; const a = m[Math.max(0, i - 1)], b = m[Math.min(i, m.length - 1)], u = a === b ? 1 : soft((c.t - a[0]) / (b[0] - a[0])), mix = n => a[n] + (b[n] - a[n]) * u;
    U.fromArray(a[1]).normalize().lerp(B.fromArray(b[1]).normalize(), u); F.fromArray(a[2]).normalize().lerp(B.fromArray(b[2]).normalize(), u); for (const v of [U, F]) this.world(v);
    this.turn = this.w * free * (mix(3) * D2R + 0.4 * Math.max(-1, Math.min(1.2, this.to))); this.bend = this.w * mix(4) * D2R; this.look = this.w * 0.55 * Math.max(-1.1, Math.min(1.1, this.to));
  }
  /** (toward it, up, to his left) as a direction in the world. */
  world(v) { const f = v.x, u = v.y, l = v.z, s = Math.sin(this.yaw), c = Math.cos(this.yaw); return v.set(s * f + c * l, u, c * f - s * l).normalize(); }
  /** Turns a bone toward `want`, as far as the gesture is in. Round his left side, never through his body; and never faster than an arm can go (TURN), so that it cannot flip over when the two directions are about opposite. */
  aim(b, tip, want, k) {
    this.group.updateWorldMatrix(true, true); G.setFromMatrixPosition(b.matrixWorld); N.setFromMatrixPosition(tip.matrixWorld).sub(G).normalize(); const w = this.w, far = (1 - N.dot(want)) / 2; D.copy(N).multiplyScalar(1 - w).addScaledVector(want, w).addScaledVector(SIDE.set(Math.cos(this.view), 0.15, -Math.sin(this.view)), 2.4 * w * (1 - w) * far).normalize();
    const old = this.dir[k].applyAxisAngle(UP, this.view), most = TURN[this.going || !w ? 1 : 0] * this.dt, off = old.angleTo(D); if (this.fresh) old.copy(N); const now = this.fresh ? old.angleTo(D) : off; if (now > most) { P.setFromUnitVectors(old, D); D.copy(old).applyQuaternion(R.identity().slerp(P, most / now)); } old.copy(D).applyAxisAngle(UP, -this.view); const rest = D.angleTo(N);
    P.setFromUnitVectors(N, D); heading(b.parent, R); b.quaternion.premultiply(P.premultiply(NONE.copy(R).invert()).multiply(R)); return rest;
  }
  /** The arm, after everything else. */
  apply() {
    if (!this.w && !this.left) return; for (const k of this.all) { k.q.copy(k.b.quaternion); k.s.copy(k.b.scale); } this.on = true; this.up.scale.multiplyScalar(1 + STRETCH * this.w); const l = this.aim(this.up, this.fore, U, 0) + this.aim(this.fore, this.hand, F, 1); this.fresh = false; this.left = this.w > 0 || l > 0.02; if (!this.left) this.fresh = true; for (const o of this.open) o.b.quaternion.slerp(o.rest, this.w); this.group.updateWorldMatrix(true, true);
  }
  /** Where the thread starts while he holds it. */
  grip(out) { return out.setFromMatrixPosition(this.hand.matrixWorld); }
}
