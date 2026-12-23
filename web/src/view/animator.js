import * as THREE from 'three';

/** Plays named clips with cross-fades whose weights always add up to 1, even when a fade is interrupted. */
export class Animator {
  constructor(root, clips) {
    this.mixer = new THREE.AnimationMixer(root); this.layers = []; this.current = null; this.names = clips.map(c => c.name);
    // two copies of each clip, so a clip can fade into a fresh start of itself
    this.pairs = Object.fromEntries(clips.map(c => [c.name, [c, Object.assign(c.clone(), { name: c.name + '#2' })].map(k => this.mixer.clipAction(k))])); this.turn = {};
  }
  play(name, { fade = 0.12, rate = 1, loop = false } = {}) {
    const pair = this.pairs[name]; if (!pair) return;
    const i = this.turn[name] = 1 - (this.turn[name] ?? 1); let action = pair[i];
    if (this.layers.some(l => l.action === action) && !this.layers.some(l => l.action === pair[1 - i])) action = pair[1 - i];
    this.layers = this.layers.filter(l => l.action !== action);
    for (const l of this.layers) { l.from = l.weight; l.to = 0; }
    const sum = this.layers.reduce((a, l) => a + l.from, 0); if (sum > 0) for (const l of this.layers) l.from /= sum;
    action.reset().setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); action.clampWhenFinished = true; action.timeScale = rate;
    const first = !this.layers.length || fade <= 0; action.setEffectiveWeight(first ? 1 : 0).play();
    this.current = { name, action, weight: first ? 1 : 0, from: 0, to: 1 }; this.layers.push(this.current); this.t = first ? 1 : 0; this.fade = Math.max(fade, 1e-3);
  }
  setRate(r) { if (this.current) this.current.action.timeScale = r; }
  update(dt) {
    this.t = Math.min(1, (this.t ?? 1) + dt / (this.fade ?? 1)); const k = this.t * this.t * (3 - 2 * this.t);
    for (const l of this.layers) { l.weight = l === this.current ? k : l.from * (1 - k); l.action.setEffectiveWeight(l.weight); }
    if (this.t >= 1) this.layers = this.layers.filter(l => l === this.current || (l.action.stop(), false));
    this.mixer.update(dt);
  }
}
