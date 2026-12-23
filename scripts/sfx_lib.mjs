// sfx_lib.mjs - building blocks for sounds made by code (used by sfx_synth.mjs for Q and E, and sfx_kit.mjs for the rest of Kit).
// Layers: air (moving noise), whistle (thin gliding swoop), feathers (tiny puffs), thump (falling low tone), glass (glowing tones), room (echo).
// All tones come from one chord (A major pentatonic), so the whole kit belongs together the way its colours do.
export const SR = 48000, TAU = Math.PI * 2;
let seed = 1; export const setSeed = n => { seed = n; }; export const rnd = () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }, R = (a, b) => a + rnd() * (b - a);
/** Value of a curve [[time, value, bend?], ...]; frequencies glide evenly by ear with `log`. */
const at = (c, t, log) => { if (typeof c === 'number') return c; if (t <= c[0][0]) return c[0][1]; for (let i = 1; i < c.length; i++) if (t <= c[i][0]) { const [t0, a] = c[i - 1], [t1, b, bend = 1] = c[i], k = ((t - t0) / (t1 - t0)) ** bend; return log ? a * (b / a) ** k : a + (b - a) * k; } return c.at(-1)[1]; };
export class Track {
  constructor(sec) { this.n = Math.ceil(sec * SR); this.L = new Float64Array(this.n); this.R = new Float64Array(this.n); }
  put(i, v, pan) { if (i < 0 || i >= this.n) return; const p = (pan + 1) * Math.PI / 4; this.L[i] += v * Math.cos(p) * 1.414; this.R[i] += v * Math.sin(p) * 1.414; }
  /** Moving air: noise through a band that glides. Two different noises left and right make it wide. */
  air({ from = 0, to, f, q = 1.2, amp, pan = 0, wide = 0.6, flutter = 0, rate = 24, low = false, steep = false }) {
    for (const side of [-1, 1]) { let s1 = 0, s2 = 0, u1 = 0, u2 = 0, b0 = 0, b1 = 0, b2 = 0, ph = R(0, TAU), drift = 0;
      for (let i = Math.floor(from * SR); i < Math.min(this.n, to * SR); i++) { const t = i / SR, w = R(-1, 1); b0 = 0.997 * b0 + 0.029 * w; b1 = 0.985 * b1 + 0.032 * w; b2 = 0.95 * b2 + 0.048 * w; const x = (b0 + b1 + b2 + w * 0.05) * 5;
        const g = Math.tan(Math.PI * Math.min(20000, at(f, t, true)) / SR), k = 1 / at(q, t), a1 = 1 / (1 + g * (g + k)), v1 = a1 * (s1 + g * (x - s2)), v2 = s2 + g * v1; s1 = 2 * v1 - s1; s2 = 2 * v2 - s2;
        let out = low ? v2 : v1 * k; if (steep) { const y1 = a1 * (u1 + g * (out - u2)), y2 = u2 + g * y1; u1 = 2 * y1 - u1; u2 = 2 * y2 - u2; out = y1 * k * Math.sqrt(1 / k) * 1.5; }
        drift += (R(-1, 1) - drift) * 0.0008; ph += TAU * rate * (1 + drift * 6) / SR; const fl = 1 - flutter * (0.5 + 0.5 * Math.sin(ph)); this.put(i, out * at(amp, t) * fl, Math.max(-1, Math.min(1, at(pan, t) + side * wide))); } }
  }
  /** Whistle: air squeezed into a thin gliding band with two overtones, the swoop you hear when a wing cuts the air. */
  whistle({ from = 0, to, f, amp, q = 14, pan = 0, wide = 0.35, flutter = 0.15 }) { const scale = (c, m) => typeof c === 'number' ? c * m : c.map(([t, v, b]) => [t, v * m, b]); [[1, 1], [1.5, 0.45], [2.02, 0.35]].forEach(([m, a]) => this.air({ from, to, f: scale(f, m), q, amp: scale(amp, a), pan, wide, flutter, rate: 23, steep: true })); }
  /** Feathers: many tiny puffs of noise, each with its own pitch, length and place. */
  feathers({ from = 0, to, count, f = [1200, 6000], len = [0.003, 0.012], amp, wide = 0.8, gather = 1 }) {
    for (let j = 0; j < count; j++) { const t0 = from + (to - from) * rnd() ** gather, l = R(...len), fc = f[0] * (f[1] / f[0]) ** rnd(), a = at(amp, t0) * R(0.3, 1), pan = R(-wide, wide); let s1 = 0, s2 = 0; const g = Math.tan(Math.PI * fc / SR), k = 1 / 2.2, a1 = 1 / (1 + g * (g + k));
      for (let i = 0, n = l * SR * 2; i < n; i++) { const v1 = a1 * (s1 + g * (R(-1, 1) - s2)), v2 = s2 + g * v1; s1 = 2 * v1 - s1; s2 = 2 * v2 - s2; const e = i / n; this.put(Math.floor(t0 * SR) + i, v1 * a * Math.sin(Math.PI * Math.sqrt(e)) ** 2, pan); } }
  }
  /** Weight: a low tone that falls in pitch, like something heavy meeting the ground. */
  thump({ at: t0, f, decay, amp, attack = 0.002, pan = 0, drive = 1 }) { let ph = 0; for (let i = Math.floor(t0 * SR); i < this.n; i++) { const t = i / SR - t0, e = Math.min(1, t / attack) * Math.exp(-t / decay); if (t > decay * 9) break; ph += TAU * at(f, t, true) / SR; this.put(i, Math.tanh(Math.sin(ph) * drive) * e * amp, pan); } }
  /** Light: glassy tones. Upper parts are slightly out of tune with each other and fade sooner, as in struck glass. */
  glass({ at: t0, f, decay, amp, attack = 0.002, parts = [[1, 1, 1], [2.003, 0.5, 0.66], [3.01, 0.28, 0.45], [4.17, 0.24, 0.32], [5.43, 0.17, 0.22], [6.79, 0.1, 0.15]], pan = 0, beat = 1.4, glide = 0 }) {
    for (const [m, a, d] of parts) for (const s of [-1, 1]) { let ph = R(0, TAU); const ff = f * m + s * beat * R(0.5, 1); if (ff > 19000) continue; for (let i = Math.floor(t0 * SR); i < this.n; i++) { const t = i / SR - t0; if (t > decay * d * 8) break; ph += TAU * ff * (1 + glide * Math.exp(-t / 0.02)) / SR; this.put(i, Math.sin(ph) * a * 0.5 * amp * (1 - Math.exp(-t / attack)) * Math.exp(-t / (decay * d)), Math.max(-1, Math.min(1, pan + s * 0.35))); } }
  }
  /** Room: eight crossed echoes that lose their highs, so a sound sits in open air instead of inside your head. */
  room(mix, sec, damp = 0.45, pre = 0.008) {
    const len = [1423, 1777, 2137, 2503, 2903, 3301, 3691, 4057], b = len.map(l => new Float64Array(l)), lp = new Float64Array(8), g = len.map(l => 10 ** (-3 * l / SR / sec)), p = Math.floor(pre * SR), dl = this.L.slice(), dr = this.R.slice();
    for (let i = 0; i < this.n; i++) { const xl = i >= p ? dl[i - p] : 0, xr = i >= p ? dr[i - p] : 0, o = b.map((q, j) => (lp[j] += (q[i % len[j]] - lp[j]) * (1 - damp))); let sum = 0; for (const v of o) sum += v; for (let j = 0; j < 8; j++) b[j][i % len[j]] = (o[j] - sum / 4) * g[j] + (j % 2 ? xr : xl) * 0.5; this.L[i] += mix * (o[0] + o[2] - o[4] + o[6]); this.R[i] += mix * (o[1] - o[3] + o[5] + o[7]); }
  }
  /** Finish: cut rumble below hearing, press the loud parts together, fade the end, set the level. */
  finish(drive = 1.4, fade = 0.12) {
    let peak = 0; for (const c of [this.L, this.R]) { let x1 = 0, y = 0; for (let i = 0; i < this.n; i++) { y = 0.9965 * (y + c[i] - x1); x1 = c[i]; c[i] = y; peak = Math.max(peak, Math.abs(y)); } }
    let m = 0; for (const c of [this.L, this.R]) for (let i = 0; i < this.n; i++) { const e = Math.min(1, i / 48, (this.n - i) / (fade * SR)); c[i] = Math.tanh(c[i] / peak * drive) * e; m = Math.max(m, Math.abs(c[i])); } for (const c of [this.L, this.R]) for (let i = 0; i < this.n; i++) c[i] *= 0.89 / m; return this;
  }
  wav() { const b = Buffer.alloc(44 + this.n * 4); b.write('RIFF', 0); b.writeUInt32LE(36 + this.n * 4, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(SR, 24); b.writeUInt32LE(SR * 4, 28); b.writeUInt16LE(4, 32); b.writeUInt16LE(16, 34); b.write('data', 36); b.writeUInt32LE(this.n * 4, 40); for (let i = 0; i < this.n; i++) { b.writeInt16LE(Math.round(this.L[i] * 32767), 44 + i * 4); b.writeInt16LE(Math.round(this.R[i] * 32767), 46 + i * 4); } return b; }
}
export const A = 110;   // the root note; 9/8, 5/4, 3/2, 5/3 above it are the rest of the scale
export const rush = (t, { low = 1, high = 1, feather = 1, flutter = 0.55, swoop = 1, f = 760 } = {}) => {   // one huge wingbeat, loudest at 0.16 s, dying away before the slam's tail
  t.air({ to: 0.5, f: [[0, 130], [0.16, 430], [0.45, 150]], q: 1.4, amp: [[0, 0], [0.16, 0.8 * low, 2.2], [0.27, 0.22], [0.48, 0]], flutter: flutter * 0.7, rate: 26 });
  t.air({ to: 0.42, f: [[0, 700], [0.15, 3000], [0.4, 900]], q: 2, amp: [[0, 0], [0.15, 0.42 * high, 2.6], [0.23, 0.13], [0.4, 0]], flutter, rate: 31, wide: 0.9, steep: true });
  t.whistle({ to: 0.5, f: [[0, f * 0.42], [0.15, f * 1.55, 1.3], [0.24, f * 1.25], [0.48, f * 0.45]], amp: [[0, 0], [0.15, 1.15 * swoop, 1.8], [0.26, 0.42 * swoop], [0.48, 0]], pan: [[0, -0.35], [0.3, 0.35]] });
  t.feathers({ from: 0.02, to: 0.36, count: 170 * feather, f: [1400, 7000], amp: [[0.02, 0.05], [0.15, 0.5], [0.36, 0.04]] });
};
export const fall = (t, t0, { sub = 1, body = 1, burst = 1, feather = 1, snap = 0.5 } = {}) => {   // wings and body meet the ground at t0
  t.thump({ at: t0, f: [[0, 150], [0.05, 62], [0.4, 38]], decay: 0.17, amp: 1.5 * sub, drive: 1.6 }); t.thump({ at: t0, f: [[0, 320], [0.03, 120], [0.2, 80]], decay: 0.06, amp: 0.9 * body, drive: 1.4 });
  t.air({ from: t0, to: t0 + 0.3, f: [[t0, 900], [t0 + 0.06, 300], [t0 + 0.3, 120]], q: 0.7, low: true, amp: [[t0, 0], [t0 + 0.004, 1.5 * body], [t0 + 0.07, 0.5], [t0 + 0.3, 0]], wide: 0.4 });
  t.air({ from: t0, to: t0 + 0.6, f: [[t0, 700], [t0 + 0.09, 1500], [t0 + 0.6, 350]], q: 0.8, amp: [[t0, 0], [t0 + 0.035, 0.95 * burst], [t0 + 0.18, 0.36], [t0 + 0.6, 0]], flutter: 0.35, rate: 19, wide: 0.95 });
  t.feathers({ from: t0, to: t0 + 0.55, count: 260 * feather, f: [900, 6500], amp: [[t0, 0.7], [t0 + 0.12, 0.35], [t0 + 0.55, 0.03]], gather: 1.8 }); t.air({ from: t0, to: t0 + 0.03, f: 3200, q: 0.6, amp: [[t0, 1.6 * snap], [t0 + 0.012, 0.5 * snap], [t0 + 0.03, 0]] });
};
export const cuts = (t, { gap = 0.03, top = 5200, body = 1, ring = 0, q = 9, tail = 0.13 } = {}) => {   // five blades leave one after another, left to right, each a little higher than the last
  for (let i = 0; i < 5; i++) { const s = 0.008 + i * gap, p = -0.85 + i * 0.425, hi = top * [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3][i], a = [0.75, 0.85, 1.1, 0.8, 0.65][i];
    t.whistle({ from: s, to: s + tail + 0.03, f: [[s, hi * 0.5], [s + 0.02, hi], [s + tail, hi * 0.42]], q, amp: [[s, 0], [s + 0.016, 1.2 * a, 1.5], [s + 0.045, 0.45 * a], [s + tail, 0]], pan: [[s, p * 0.4], [s + tail, p]], wide: 0.1, flutter: 0 });
    t.air({ from: s, to: s + 0.03, f: 9000, q: 0.9, amp: [[s, 0], [s + 0.012, 0.5 * a], [s + 0.03, 0]], pan: p * 0.6, wide: 0.1, steep: true });
    if (ring) t.glass({ at: s + 0.012, f: A * 16 * [1, 9 / 8, 5 / 4, 3 / 2, 5 / 3][i], decay: 0.2, amp: ring, attack: 0.006, pan: p, parts: [[1, 1, 1], [1.51, 0.6, 0.8], [2.37, 0.45, 0.6], [3.16, 0.3, 0.4]], beat: 5 }); }
  t.air({ to: 0.3, f: [[0, 260], [0.07, 720], [0.3, 200]], q: 1.4, amp: [[0, 0], [0.065, 0.55 * body, 1.6], [0.14, 0.16 * body], [0.3, 0]], flutter: 0.4, rate: 28 }); t.feathers({ from: 0.02, to: 0.3, count: 90, f: [2500, 9000], amp: [[0.02, 0.08], [0.07, 0.3], [0.3, 0.03]] });
};
export const chord = (t, t0, amp, decay, attack = 0.012) => [8, 10, 12, 16, 20].forEach((m, i) => t.glass({ at: t0 + i * 0.013, f: A * m / 2, decay: decay * (1 - i * 0.08), amp: amp * (1 - i * 0.12), attack, pan: [-0.5, 0.4, -0.1, 0.6, -0.6][i], beat: 2.5 }));
