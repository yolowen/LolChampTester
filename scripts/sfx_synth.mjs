// sfx_synth.mjs - spell sounds made by code, no recordings and no service. Run: node scripts/sfx_synth.mjs  -> review/sounds_q_e/<key>_<n>.wav + takes.json
// Each sound is layered: air (filtered noise whose pitch moves), feathers (hundreds of tiny noise grains), weight (falling low tones), light (glassy tones).
// All tones come from one chord (A major pentatonic), so Q, E and the pickup belong together the way their colours do.
import { writeFileSync, mkdirSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { A, Track, chord, cuts, fall, rush, setSeed } from './sfx_lib.mjs';
const OUT = join(dirname(fileURLToPath(import.meta.url)), '..', 'review', 'sounds_q_e');
const SOUNDS = {
  pounce: { beat: 0.16, takes: [['Feathery', 'light and quick', 0.62, t => { rush(t, { feather: 2, low: 0.7, f: 900 }); t.room(0.1, 0.35); t.finish(1.5); }],
    ['Heavy', 'more weight under the wings', 0.66, t => { rush(t, { low: 1.6, high: 0.6, flutter: 0.7, f: 480, swoop: 1.2 }); t.thump({ at: 0.03, f: [[0, 62], [0.13, 105], [0.4, 48]], decay: 0.13, attack: 0.09, amp: 1.1, drive: 1.5 }); t.room(0.1, 0.4); t.finish(1.8); }],
    ['With light', 'a glow rises inside the rush', 0.75, t => { rush(t, {}); [8, 12, 16, 20].forEach((m, i) => t.glass({ at: 0.03 + i * 0.03, f: A * m / 2, decay: 0.13, amp: 0.16, attack: 0.03, pan: i % 2 ? 0.5 : -0.5, glide: -0.12, beat: 4 })); t.room(0.16, 0.5); t.finish(1.4); }]] },
  slam: { beat: 0.02, takes: [['Deep', 'mostly weight and wind', 1.1, t => { fall(t, 0.015, { sub: 1.25 }); t.room(0.13, 0.7); t.finish(2.1, 0.3); }],
    ['Two wings', 'left then right, with a hard clap', 1.0, t => { fall(t, 0.015, { sub: 0.8, snap: 1, body: 1.2 }); t.thump({ at: 0.05, f: [[0, 170], [0.05, 70], [0.3, 42]], decay: 0.13, amp: 1.1, pan: 0.45, drive: 1.6 }); t.air({ from: 0.05, to: 0.12, f: [[0.05, 2600], [0.12, 700]], q: 0.6, amp: [[0.05, 0], [0.053, 1.3], [0.12, 0]], pan: 0.6, wide: 0.2 }); t.room(0.11, 0.5); t.finish(2.3, 0.25); }],
    ['Burst of light', 'the thump with a faint glow behind it', 1.7, t => { fall(t, 0.015, { sub: 1.1, burst: 1.1 }); chord(t, 0.05, 0.13, 0.3, 0.05); t.air({ from: 0.02, to: 0.9, f: [[0.02, 3000], [0.2, 7500], [0.9, 4000]], q: 1.6, amp: [[0.02, 0], [0.09, 0.2], [0.9, 0]], flutter: 0.7, rate: 14, wide: 1 }); t.room(0.2, 1.1, 0.3); t.finish(1.9, 0.5); }]] },
  throw: { beat: 0.075, takes: [['Crisp', 'five clean cuts, left to right', 0.6, t => { cuts(t, {}); t.room(0.09, 0.35); t.finish(1.5); }],
    ['Blades', 'sharper, with a metal ring', 0.85, t => { cuts(t, { gap: 0.034, top: 6200, q: 13, ring: 0.12, body: 0.7, tail: 0.15 }); t.room(0.13, 0.6, 0.3); t.finish(1.5, 0.2); }],
    ['Feather light', 'softer air and a glassy shimmer', 0.95, t => { cuts(t, { top: 3400, q: 6, body: 1.2, tail: 0.18 }); [16, 18, 20, 24, 80 / 3].forEach((m, i) => t.glass({ at: 0.05 + i * 0.022, f: A * m / 2, decay: 0.2, amp: 0.15, attack: 0.004, pan: -0.8 + i * 0.4 })); t.room(0.2, 0.8, 0.3); t.finish(1.4, 0.25); }]] },
  pickup: { beat: 0.012, takes: [['Glass', 'one clear bright note', 0.75, t => { t.glass({ at: 0.004, f: A * 8, decay: 0.2, amp: 1 }); t.feathers({ to: 0.12, count: 30, f: [3000, 9000], amp: 0.12 }); t.room(0.2, 0.7, 0.25); t.finish(1.2, 0.3); }],
    ['Soft pluck', 'rounder, like a small harp', 0.7, t => { t.glass({ at: 0.004, f: A * 8, decay: 0.17, amp: 1, attack: 0.004, parts: [[1, 1, 1], [2, 0.5, 0.5], [3, 0.16, 0.3], [4, 0.08, 0.2]], beat: 0.8 }); t.glass({ at: 0.004, f: A * 4, decay: 0.12, amp: 0.45, attack: 0.004, parts: [[1, 1, 1], [2, 0.2, 0.5]] }); t.feathers({ to: 0.2, count: 60, f: [1800, 6000], amp: [[0, 0.22], [0.2, 0.03]] }); t.room(0.17, 0.6); t.finish(1.2, 0.3); }],
    ['Sparkle', 'two quick notes going up', 0.85, t => { t.glass({ at: 0.004, f: A * 8, decay: 0.09, amp: 0.8 }); t.glass({ at: 0.06, f: A * 12, decay: 0.2, amp: 0.9, pan: 0.2 }); t.feathers({ to: 0.16, count: 40, f: [4000, 11000], amp: 0.13 }); t.room(0.24, 0.8, 0.2); t.finish(1.2, 0.35); }]] },
};
mkdirSync(OUT, { recursive: true }); const list = {}; let s = 11;
for (const [key, { beat, takes }] of Object.entries(SOUNDS)) list[key] = takes.map(([name, text, sec, make], i) => { setSeed(s += 97); const t = new Track(sec); make(t); const file = `${key}_${i + 1}.wav`; writeFileSync(join(OUT, file), t.wav()); return { file, name, text, beat }; });
writeFileSync(join(OUT, 'takes.json'), JSON.stringify(list, null, 1)); console.log(Object.entries(list).map(([k, v]) => `${k}: ${v.map(t => t.name).join(', ')}`).join('\n'));
