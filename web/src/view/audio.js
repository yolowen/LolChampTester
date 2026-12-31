const PREROLL = 0.06, TARGET_DB = -4;

/** Plays the champion's and the lane's sounds so the loudest moment of the clip lands on the beat, `lead` seconds after the cast. */
export class Audio {
  constructor() {
    this.volume = 0.7; this.on = true; this.files = {}; this.buffers = {}; this.next = {}; this.sfx = {}; this.sets = {}; this.played = []; this.beats = [];
    globalThis.document?.addEventListener('visibilitychange', () => { if (document.hidden) this.ctx?.suspend(); else this.ctx?.resume(); });   // the garden must not go on in a tab nobody sees
    const unlock = () => this.unlock(); addEventListener('pointerdown', unlock, true); addEventListener('keydown', unlock, true);
  }
  /** One set per kind: loading another champion replaces the champion's sounds and leaves the lane's alone. */
  load(sfx = {}, base, set = 'champion') {
    this.sets[set] = Object.fromEntries(Object.entries(sfx).map(([k, s]) => [k, { ...s, own: set === 'champion' && !s.soft, takes: s.takes.map(([f, ...rest]) => [`${base}${f.includes('.') ? f : f + '.mp3'}`, ...rest]) }])); this.sfx = Object.assign({}, ...Object.values(this.sets)); this.next = {}; this.beats = [];
    for (const s of Object.values(this.sets[set])) for (const [f] of s.takes) this.files[f] ??= fetch(f).then(r => { if (!r.ok) throw new Error(`${f}: HTTP ${r.status}`); return r.arrayBuffer(); }).catch(e => console.error('sound', e));
    if (this.ctx) this.decode();
  }
  unlock() {   // browsers only allow sound after the first click or key press
    if (!this.ctx) { this.ctx = new AudioContext({ sampleRate: 48000 });   // the rate of the loops, so their seams stay silent
      this.master = this.ctx.createGain(); this.master.connect(this.ctx.destination); this.setVolume(this.volume); this.decode(); }
    if (this.ctx.state === 'suspended') this.ctx.resume();
  }
  decode() { for (const [f, p] of Object.entries(this.files)) if (!this.buffers[f]) p.then(b => b && this.ctx.decodeAudioData(b.slice(0))).then(b => { if (b) this.buffers[f] = b; }).catch(e => console.error('sound', f, e)); }
  setVolume(v) { this.volume = v; if (this.master) this.master.gain.value = this.on ? v : 0; }
  toggle(on) { this.on = on; this.setVolume(this.volume); }
  /** Is one of the champion's own sounds starting now? `from` and `to` are seconds around its loudest moment. */
  busy(from, to) { const t = this.ctx?.currentTime ?? 0; return this.beats.some(b => t - b > from && t - b < to); }
  /** Play a sound over and over, from now until the page closes. Nothing yet if it is not loaded or sound is still locked: ask again. set({ db, pan }) moves it, set(null) silences it. */
  loop(key) {
    const s = this.sfx[key], [file, , db] = s?.takes[0] ?? [], buf = this.buffers[file]; if (!buf || this.ctx?.state !== 'running') return undefined;
    const src = this.ctx.createBufferSource(), g = this.ctx.createGain(), p = this.ctx.createStereoPanner(), full = 10 ** ((s.db - db) / 20); src.buffer = buf; src.loop = true; g.gain.value = 0; src.connect(g).connect(p).connect(this.master); src.start();
    const set = at => { const t = this.ctx.currentTime; g.gain.setTargetAtTime(at ? full * 10 ** (at.db / 20) : 0, t, 0.25); if (at) p.pan.setTargetAtTime(at.pan, t, 0.15); }; set({ db: 0, pan: 0 }); return { set };
  }
  /** `rate` 1.5 plays it a fifth higher (and shorter). `place` is for sounds out in the world: { db: louder or quieter, pan: -1 left to 1 right }. Returns a handle: stop() fades the sound out quickly. */
  play(key, lead = 0, rate = 1, place = null) {
    const s = this.sfx[key]; if (!s || !this.ctx || (place && this.ctx.state !== 'running')) return;
    const i = this.next[key] = ((this.next[key] ?? -1) + 1) % s.takes.length, [file, peak, db] = s.takes[i], buf = this.buffers[file]; if (!buf) return;
    const src = this.ctx.createBufferSource(), g = this.ctx.createGain(); src.buffer = buf; src.playbackRate.value = rate; g.gain.value = Math.min(4, 10 ** (((s.db ?? TARGET_DB) - db + (place?.db ?? 0)) / 20)); src.connect(g);
    if (place) { const p = this.ctx.createStereoPanner(); p.pan.value = place.pan; g.connect(p).connect(this.master); } else g.connect(this.master);
    const p = peak / rate, L = Math.max(Math.min(PREROLL, p), lead);   // without a lead: at once, skipping any long run-up
    src.start(this.ctx.currentTime + Math.max(0, L - p), Math.max(0, Math.min(buf.duration - 0.05, (p - L) * rate)));
    if (s.own) { this.beats.push(this.ctx.currentTime + L); if (this.beats.length > 12) this.beats.shift(); }
    this.played.push(file); if (this.played.length > 50) this.played.shift();
    return { stop: (fade = 0.08) => { const t = this.ctx.currentTime; g.gain.setTargetAtTime(0, t, fade / 3); src.stop(t + fade * 2); } };
  }
}
