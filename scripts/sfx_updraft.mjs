// sfx_updraft.mjs - W, Updraft: the wingbeat and the dust shake, made by code. Run: node scripts/sfx_updraft.mjs -> review/sounds_updraft/*.wav + takes.json, then python scripts/sound_page_updraft.py
// Two separate sounds, because a dive or an attack cuts the shake short while the beat always finishes.
// yolowen's rules: weight, wind and impact first; chimes sparse and faint. No beat has any notes; only the dust take "Gold dust" has a glint or two.
import { writeFileSync, mkdirSync } from 'node:fs'; import { dirname, join } from 'node:path'; import { fileURLToPath } from 'node:url';
import { A, R, Track, setSeed } from './sfx_lib.mjs';
const OUT = join(dirname(fileURLToPath(import.meta.url)), '..', 'review', 'sounds_updraft'), HIT = 0.2;
/** Long wind carries more energy than a short hit at the same peak, so it is turned down to sit level with the others. */
const soft = (t, k) => { for (const c of [t.L, t.R]) c.forEach((v, i) => { c[i] = v * k; }); };
/** The coil: air is pulled in under the wings, rising, then cut off just before the beat. */
const inhale = (t, { amp = 1, f = 300 } = {}) => {
  t.air({ to: HIT, f: [[0, f], [HIT, f * 3.2]], q: 1.6, amp: [[0, 0], [HIT - 0.025, 0.5 * amp, 2], [HIT, 0.05]], flutter: 0.3, rate: 30, wide: 0.9 });
  t.whistle({ to: HIT, f: [[0, f * 1.2], [HIT, f * 5]], amp: [[0, 0], [HIT - 0.03, 0.5 * amp, 2.2], [HIT, 0]], q: 10 });
};
/** The beat: a mass of air is thrown down and outward. Softer at the front and longer than Mantle's slam, because nothing hits the ground. */
const whoomph = (t, { sub = 1, gust = 1, f = 520, len = 0.7, crack = 0.4, flutter = 0.4, mass = gust } = {}) => {
  const h = HIT - 0.012, e = h + len;
  t.thump({ at: h, f: [[0, 125], [0.07, 66], [0.45, 34]], decay: 0.2, attack: 0.009, amp: 1.5 * sub, drive: 1.9 });
  t.thump({ at: h, f: [[0, 240], [0.05, 110], [0.25, 60]], decay: 0.09, attack: 0.005, amp: 0.7 * sub, drive: 1.5 });
  t.air({ from: h, to: h + 0.45, f: [[h, 1100], [h + 0.08, 420], [h + 0.45, 130]], q: 0.7, low: true, amp: [[h, 0], [h + 0.012, 1.5 * mass], [h + 0.12, 0.6 * mass], [h + 0.45, 0]], wide: 0.35 });
  for (const side of [-1, 1]) t.air({ from: h, to: e, f: [[h, f * 1.2], [h + 0.07, f * 2.5], [e, f * 0.5]], q: 1.1, amp: [[h, 0], [h + 0.03, 0.75 * gust], [h + 0.2, 0.42 * gust], [e, 0]], flutter, rate: 15, pan: [[h, side * 0.1], [h + 0.3, side * 0.95]], wide: 0.1 });   // rushes out to both sides
  t.whistle({ from: h, to: h + 0.4, f: [[h, f * 3.4], [h + 0.4, f * 0.9]], amp: [[h, 0], [h + 0.02, 0.75 * gust], [h + 0.12, 0.3 * gust], [h + 0.4, 0]], q: 11 });
  t.air({ from: h, to: h + 0.03, f: 3000, q: 0.6, amp: [[h, 1.5 * crack], [h + 0.012, 0.6 * crack], [h + 0.03, 0]] });
  t.feathers({ from: h, to: h + 0.4, count: 200, f: [1200, 7500], amp: [[h, 0.65], [h + 0.12, 0.3], [h + 0.4, 0.03]], gather: 1.7 });
};
/** Five shivers of the wings, 0.1 s apart: dry quills rattling against each other, left and right in turn, dying away. */
const shiver = (t, { count = 60, f = [2200, 9000], amp = 1, air = 0.4, len = [0.002, 0.008] } = {}) => { for (let i = 0; i < 5; i++) { const s = 0.02 + i * 0.1, a = amp * (1 - i * 0.13), p = i % 2 ? 0.5 : -0.5;
  t.feathers({ from: s, to: s + 0.085, count, f, len, amp: [[s, 0.2 * a], [s + 0.03, a], [s + 0.085, 0.1 * a]], wide: 0.9 }); t.air({ from: s, to: s + 0.095, f: [[s, 1500], [s + 0.03, 3400], [s + 0.095, 1300]], q: 1.3, amp: [[s, 0], [s + 0.03, air * a], [s + 0.095, 0]], pan: p, wide: 0.3 }); } };
const MOVES = {
  beat: { title: 'The wingbeat', text: 'Kit coils, then one enormous beat pushes everyone away and throws Kit into the air.', parts: { beat: { key: 'updraft', beat: 0.2, sec: 1.5, db: -3 } }, demo: [['beat', 0.2, 0]], takes: [
    ['Deep breath', 'air is sucked in, then one deep, soft-edged blast', { beat: t => { inhale(t, { amp: 1.7 }); whoomph(t, { sub: 1.35, gust: 1, f: 430, len: 0.75, crack: 0.25 }); t.room(0.15, 0.8); t.finish(2, 0.4); } }],
    ['Storm front', 'mostly wind: a wall of air that races outward', { beat: t => { inhale(t, { amp: 1, f: 420 }); whoomph(t, { sub: 0.3, mass: 0.45, gust: 1.8, f: 980, len: 1.15, crack: 0.5, flutter: 0.6 }); t.air({ from: HIT, to: 1.35, f: [[HIT, 1400], [0.32, 3800], [1.35, 900]], q: 1.4, amp: [[HIT, 0], [0.26, 0.6], [0.5, 0.32], [1.35, 0]], flutter: 0.7, rate: 9, wide: 1, steep: true }); t.room(0.17, 0.9); t.finish(1.9, 0.4); soft(t, 0.85); } }],
    ['Thunderclap', 'the wings crack like a whip over a heavy boom', { beat: t => { inhale(t, { amp: 0.7 }); whoomph(t, { sub: 1.25, gust: 0.85, f: 520, len: 0.55, crack: 2.6 }); t.air({ from: HIT + 0.02, to: HIT + 0.06, f: [[HIT + 0.02, 2600], [HIT + 0.06, 800]], q: 0.6, amp: [[HIT + 0.02, 0], [HIT + 0.024, 1.6], [HIT + 0.06, 0]], pan: 0.5, wide: 0.3 }); t.thump({ at: HIT + 0.03, f: [[0, 70], [0.6, 30]], decay: 0.26, attack: 0.03, amp: 0.55, drive: 1.8 }); t.room(0.17, 1); t.finish(1.75, 0.4); } }]] },
  dust: { title: 'Shaking off the dust', text: 'The wings shiver and the Moth Dust falls. Quiet, and it stops if Kit dives or attacks.', parts: { shake: { key: 'dust', beat: 0.05, sec: 1.15, db: -12 } }, demo: [['shake', 0.05, 0]], takes: [
    ['Dry rustle', 'only feathers rattling, no glitter', { shake: t => { shiver(t, { count: 75, f: [1500, 7500], air: 0.5 }); t.room(0.08, 0.35); t.finish(1.3, 0.25); } }],
    ['Gold dust', 'the rustle, then fine grains drifting down and a faint glint or two', { shake: t => { shiver(t, { count: 55, amp: 0.9, air: 0.35 }); t.feathers({ from: 0.05, to: 1.05, count: 420, f: [6000, 14000], len: [0.001, 0.004], amp: [[0.05, 0.1], [0.3, 0.42], [1.05, 0.02]], wide: 1 });
      [24, 30, 36, 27, 40].forEach((m, i) => t.glass({ at: 0.2 + i * 0.13 + R(0, 0.04), f: A * m, decay: 0.07, amp: 0.13, attack: 0.004, pan: R(-0.8, 0.8), parts: [[1, 1, 1], [2.37, 0.4, 0.6]] })); t.room(0.14, 0.6, 0.25); t.finish(1.2, 0.3); } }],
    ['Falling sand', 'a soft hiss that sinks and settles', { shake: t => { shiver(t, { count: 30, amp: 0.55, air: 0.5 }); t.air({ from: 0.04, to: 1.1, f: [[0.04, 7500], [1.1, 2600]], q: 1, amp: [[0.04, 0], [0.22, 0.5], [1.1, 0]], flutter: 0.45, rate: 10, wide: 1, steep: true }); t.feathers({ from: 0.05, to: 1.05, count: 300, f: [3500, 10000], len: [0.001, 0.004], amp: [[0.05, 0.1], [0.25, 0.35], [1.05, 0.02]], wide: 1 }); t.room(0.1, 0.5, 0.35); t.finish(1.2, 0.3); soft(t, 0.75); } }]] },
};
mkdirSync(OUT, { recursive: true }); const list = []; let s = 9000;
for (const [id, m] of Object.entries(MOVES)) list.push({ id, title: m.title, text: m.text, parts: m.parts, demo: m.demo, takes: m.takes.map(([name, text, make], i) => ({ name, text, files: Object.fromEntries(Object.entries(make).map(([part, fn]) => { setSeed(s += 97); const t = new Track(m.parts[part].sec); fn(t); const file = `${id}_${i + 1}.wav`; writeFileSync(join(OUT, file), t.wav()); return [part, [file]]; })) })) });
writeFileSync(join(OUT, 'takes.json'), JSON.stringify(list, null, 1)); console.log(list.map(m => `${m.id}: ${m.takes.map(t => t.name).join(', ')}`).join('\n'));
