// sfx_hadal_lib.mjs - what Hadal's sounds are made of, for every group of them (sfx_hadal.mjs: attacks, Q, little jelly; sfx_hadal_we.mjs: W and E). Black sand, coral, stone, pressure: noise only, no musical notes (yolowen, 2026-12-30: "NO MUSICAL NOTES!!!!!"). Keep filters broad (q 1 or below) and thumps short and falling.
// Add new materials at the end and leave the old ones as they are: the sounds yolowen picked are made of them. One script per group, because the random numbers run on from sound to sound.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { R, SR, TAU, Track, setSeed } from './sfx_lib.mjs';
export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

// ---- the materials --------------------------------------------------------------------------------------------------------
/** Black sand: a stream of dry grains with a dull hiss under it, loudest at `at`. */
export const sand = (t, { from = 0, at, to, amp = 1, f = 1, count = 260, pan = 0, hiss = 0.7 }) => {
  t.feathers({ from, to: at, count: Math.round(count * 0.35), f: [600 * f, 5200 * f], len: [0.001, 0.005], amp: [[from, 0.05 * amp], [at, 0.8 * amp, 1.8]], gather: 0.6 }); t.feathers({ from: at, to, count: Math.round(count * 0.65), f: [500 * f, 4600 * f], len: [0.001, 0.006], amp: [[at, 0.9 * amp], [at + (to - at) * 0.3, 0.4 * amp], [to, 0.02 * amp]], gather: 1.7 });
  t.air({ from, to, f: [[from, 700 * f], [at, 2100 * f], [to, 600 * f]], q: 0.8, amp: [[from, 0], [at, hiss * amp, 2], [at + (to - at) * 0.3, 0.3 * hiss * amp], [to, 0]], flutter: 0.6, rate: 37, pan, wide: 0.45 }); };
/** One dry clack of coral: a few thousandths of a second of noise, hollow because its middle is missing. */
export const clack = (t, { at, f = 900, amp = 1, len = 0.014, pan = 0 }) => { for (const [m, a, l] of [[1, 1, 1], [2.7, 0.8, 0.6], [5.6, 0.35, 0.35]]) t.air({ from: at, to: at + len * l * 2, f: [[at, f * m * 1.15], [at + len * l * 2, f * m * 0.8]], q: 1, amp: [[at, 0], [at + 0.0008, 3.2 * a * amp], [at + len * l * 0.5, 1.2 * a * amp], [at + len * l * 2, 0]], pan, wide: 0.08 }); };
/** Coral breaks: many clacks tumbling over each other, most of them at the start. */
export const crunch = (t, { from, to, count = 12, f = [500, 2600], amp = 1, gather = 1.8, wide = 0.6 }) => { for (let i = 0; i < count; i++) { const k = R(0, 1) ** gather, a = from + (to - from) * k; clack(t, { at: a, f: f[0] * (f[1] / f[0]) ** R(0, 1), amp: amp * R(0.35, 1) * (1 - 0.75 * k), len: R(0.005, 0.014), pan: R(-wide, wide) }); } };
/** Stone drags over stone: it sticks and slips, never evenly. */
export const grind = (t, { from, to, amp = 1, f = 320, grow = false }) => { for (let a = from; a < to - 0.01; a += R(0.009, 0.034)) { const k = (a - from) / (to - from), e = grow ? 0.15 + 0.85 * k ** 1.5 : (1 - k) ** 1.4, l = R(0.012, 0.03); t.air({ from: a, to: Math.min(to, a + l), f: [[a, f * R(0.8, 2.6)], [a + l, f * R(0.5, 1)]], q: 0.8, amp: [[a, 0], [a + 0.002, 1.9 * e * amp * R(0.5, 1)], [Math.min(to, a + l), 0]], pan: R(-0.4, 0.4), wide: 0.2 }); } };
/** Tiny snaps, like the crackle of a living reef at night. */
export const crackle = (t, { from, to, count = 60, amp = 1, f = [2600, 9500], gather = 1.5 }) => t.feathers({ from, to, count, f, len: [0.0005, 0.0018], amp: [[from, 1.5 * amp], [to, 0.25 * amp]], gather, wide: 0.9 });
/** Everything is sucked in, faster and faster, and cut off dead. */
export const suck = (t, { from = 0, to, amp = 1, f = [140, 2600] }) => t.air({ from, to: to + 0.008, f: [[from, f[0]], [to, f[1], 2]], q: 0.6, low: true, amp: [[from, 0.03 * amp], [to, 1.3 * amp, 2.4], [to + 0.008, 0]], flutter: 0.3, rate: 31, wide: 0.9 });
/** Pressure closes on something: a slab of dull noise and a short falling thump under it. */
export const crush = (t, { at = 0.006, amp = 1, f = 1, crack = 1, len = 0.16 }) => { t.thump({ at, f: [[0, 175 * f], [0.05, 74 * f], [0.3, 30 * f]], decay: 0.045 + len * 0.22, amp: 1.4 * amp, drive: 2 }); t.air({ from: at, to: at + len, f: [[at, 1500 * f], [at + 0.03, 520 * f], [at + len, 130 * f]], q: 0.6, low: true, amp: [[at, 0], [at + 0.003, 1.9 * amp], [at + 0.035, 0.9 * amp], [at + len, 0]], wide: 0.35 }); t.air({ from: at, to: at + 0.018, f: 3000 * f, q: 0.6, amp: [[at, 0], [at + 0.001, 1.7 * crack], [at + 0.018, 0]], wide: 0.25 }); };
/** The trench answers from far away: low rolling noise. */
export const rumble = (t, { from, at = from + 0.1, to, amp = 1, f = 170, rate = 7 }) => t.air({ from, to, f: [[from, f * 1.6], [at, f * 2], [to, f * 0.6]], q: 0.6, low: true, amp: [[from, 0], [at, 1.2 * amp], [to, 0]], flutter: 0.6, rate, wide: 0.9 });
/** One stroke of a bell of flesh: soft pressure, nothing wet. */
export const stroke = (t, at, amp = 1, f = 1) => t.air({ from: Math.max(0, at - 0.09), to: at + 0.2, f: [[Math.max(0, at - 0.09), 160 * f], [at, 620 * f], [at + 0.2, 150 * f]], q: 0.6, low: true, amp: [[Math.max(0, at - 0.09), 0], [at, 1.2 * amp, 1.8], [at + 0.2, 0]], wide: 0.5 });
/** Heard through the weight of the sea: everything above `hz` is swallowed. A curve [[time, hz], ...] opens or closes it. */
export const drown = (t, curve) => { const c = typeof curve === 'number' ? [[0, curve]] : curve, hz = x => { if (x <= c[0][0]) return c[0][1]; for (let i = 1; i < c.length; i++) if (x <= c[i][0]) { const k = (x - c[i - 1][0]) / (c[i][0] - c[i - 1][0]); return c[i - 1][1] * (c[i][1] / c[i - 1][1]) ** k; } return c.at(-1)[1]; }; for (const s of [t.L, t.R]) { let a = 0, b = 0; for (let i = 0; i < s.length; i++) { const k = 1 - Math.exp(-TAU * hz(i / SR) / SR); a += (s[i] - a) * k; b += (a - b) * k; s[i] = b; } } };
export const cave = (t, mix = 0.08, sec = 0.5) => t.room(mix, sec, 0.8, 0.014);
// ---- more materials, since W and E ------------------------------------------------------------------------------------------
/** Something goes round your head: noise that passes from side to side and is nearer in front than behind. way: 1 or -1. A curve `amp` as in air(). */
export const whirl = (t, { from = 0, to, turns = 1, f = 900, amp = 1, q = 0.7, low = false, way = 1, start = 0, near = 0.6, flutter = 0.4, rate = 31 }) => {
  const N = Math.max(8, Math.round(turns * 16)), pan = [], a = [], ff = [], v = (c, x) => { if (typeof c === 'number') return c; let i = 1; while (i < c.length - 1 && c[i][0] < x) i++; const [t0, p] = c[i - 1], [t1, r] = c[i]; return p + (r - p) * Math.min(1, Math.max(0, (x - t0) / (t1 - t0))); };
  for (let i = 0; i <= N; i++) { const x = from + (to - from) * i / N, w = start + way * TAU * turns * i / N, front = 0.5 + 0.5 * Math.cos(w); pan.push([x, 0.75 * Math.sin(w)]); a.push([x, v(amp, x) * (1 - near + near * front)]); ff.push([x, v(f, x) * (0.75 + 0.5 * front)]); }
  t.air({ from, to, f: ff, q, low, amp: a, pan, wide: 0.12, flutter, rate }); };
/** Knock after knock, faster and faster and never even: a crack that runs toward the blow. */
export const runup = (t, { from, to, count = 12, f = [700, 2600], amp = 1, len = 0.01 }) => { for (let i = 0; i < count; i++) { const k = (i + R(0, 0.8)) / count, a = from + (to - from) * (1 - (1 - k) ** 1.9); clack(t, { at: a, f: f[0] * (f[1] / f[0]) ** (0.6 * k + 0.4 * R(0, 1)), amp: amp * (0.15 + 0.85 * k ** 1.6) * R(0.6, 1), len: len * R(0.7, 1.2), pan: R(-0.5, 0.5) }); } };

// ---- write, make all takes of a sound equally loud, measure -------------------------------------------------------------------
/** How loud it seems: the loudest tenth of a second, lows and highs weighed roughly as an ear does (K-weighting), in dB. */
export const loud = (l, r) => { let best = 1e-12; const w = Math.round(SR * 0.1), e = new Float64Array(l.length); for (const c of [l, r]) { let x1 = 0, hp = 0, lp = 0; const a = Math.exp(-TAU * 70 / SR), k = 1 - Math.exp(-TAU * 1500 / SR); for (let i = 0; i < c.length; i++) { hp = a * (hp + c[i] - x1); x1 = c[i]; lp += (hp - lp) * k; const y = lp + (hp - lp) * 1.58; e[i] += y * y; } }
  let s = 0; for (let i = 0; i < e.length; i++) { s += e[i] - (i >= w ? e[i - w] : 0); best = Math.max(best, s / w); } return 10 * Math.log10(best); };
export const share = (l, r, hz) => { let lo1 = 0, lo2 = 0, a = 0, b = 0; const k = 1 - Math.exp(-TAU * hz / SR); for (let i = 0; i < l.length; i++) { const x = l[i] + r[i]; lo1 += (x - lo1) * k; lo2 += (lo1 - lo2) * k; a += x * x; b += lo2 * lo2; } return 100 * b / a; };
export const read = f => { const b = readFileSync(join(ROOT, f)), n = (b.length - 44) >> 2, l = new Float64Array(n), r = new Float64Array(n); for (let i = 0; i < n; i++) { l[i] = b.readInt16LE(44 + i * 4) / 32768; r[i] = b.readInt16LE(46 + i * 4) / 32768; } return [l, r]; }, game = db => db + 1;
/** Writes every take of every sound into `out`, all takes of one sound equally loud, with takes.json for the listening page, and says how loud each will be in the game. seed: a number of its own for every group. */
export const write = (MOVES, out, seed) => { const OUT = out;
  mkdirSync(OUT, { recursive: true }); const list = []; let s = seed;
  for (const [id, m] of Object.entries(MOVES)) {
    const made = m.takes.map(([name, text, make], i) => ({ name, text, files: Object.fromEntries(Object.entries(make).map(([part, fns]) => [part, [fns].flat().map((fn, n, all) => { setSeed(s += 97); const t = new Track(m.parts[part].sec); fn(t); return { t, file: `${id}_${i + 1}_${part}${all.length > 1 ? '_' + (n + 1) : ''}.wav`, loud: loud(t.L, t.R) }; })])) }));
    for (const [part, p] of Object.entries(m.parts)) { const all = made.flatMap(t => t.files[part]), least = Math.min(...all.map(x => x.loud)), line = made.map(t => t.files[part].map(x => { const g = 10 ** ((least - x.loud) / 20); let pk = 0, at = 0; for (let i = 0; i < x.t.n; i++) { x.t.L[i] *= g; x.t.R[i] *= g; const v = Math.abs(x.t.L[i]) + Math.abs(x.t.R[i]); if (v > pk) { pk = v; at = i / SR; } } writeFileSync(join(OUT, x.file), x.t.wav()); return `@${at.toFixed(3)} low ${share(x.t.L, x.t.R, 250).toFixed(0)}% cut ${(least - x.loud).toFixed(1)}`; })[0]);
      console.log(`${id}.${part}`.padEnd(13), `in game ${(least + game(p.db)).toFixed(1)}`.padEnd(16), `beat ${p.beat}`.padEnd(11), line.join(' | ')); }
    list.push({ id, title: m.title, text: m.text, parts: m.parts, demo: m.demo, takes: made.map(t => ({ ...t, files: Object.fromEntries(Object.entries(t.files).map(([k, v]) => [k, v.map(x => x.file)])) })) });
  }
  writeFileSync(join(OUT, 'takes.json'), JSON.stringify(list, null, 1)); };
export const borea = (names = [['Claw_swing_1', -13], ['Claw_hit_1', -9], ['Mantle_slam', -4], ['Feather_throw', -8], ['Ace_dash', -4], ['Updraft_dust', -12]]) => console.log('Borea in the game:', names.map(([f, db]) => { const w = read('web/public/champions/kit/sfx/' + f + '.wav'); return `${f} ${(loud(...w) + game(db)).toFixed(1)} low ${share(...w, 250).toFixed(0)}%`; }).join(', '));
