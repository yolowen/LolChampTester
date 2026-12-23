// lane_mix.mjs - plays two scenes with the game's real rules and writes down when each sound is due, how loud and how far left or right.
// Run: node scripts/lane_mix.mjs -> review/sounds_lane/scenes.json (used by sound_page_lane.py). No sound choice is stored here, so the page can play any take.
import { writeFileSync } from 'node:fs';
import { World } from '../web/src/engine/world.js'; import { Arena } from '../web/src/engine/arena.js'; import { Lane, Minion } from '../web/src/engine/lane.js'; import garden from '../web/src/maps/garden.js'; import kitDef from '../web/src/champions/kit/index.js';
import { LaneSound } from '../web/src/view/lanesound.js';   // the same rules the game uses: which sound, crowd gaps, stepping back, distance
const split = key => key === 'tower.fall' ? { group: 'fall', part: 'fall' } : { group: key.split('.')[0], part: key.split('.')[1] };
let dice = 5; const random = () => (dice = (dice * 16807) % 2147483647) / 2147483647;
function scene({ from, sec, waves = true, setup, act }) {
  const due = [], own = [], audio = { play: (key, lead = 0, rate = 1, place) => { const t = w.time - from + lead, e = place ? { ...split(key), t, db: +place.db.toFixed(1), pan: +place.pan.toFixed(2), rate: +rate.toFixed(3) } : { kit: key, t, rate }; due.push(e); if (!place && !kitDef.sfx[key].soft) own.push(t); return { stop: () => { e.cut = w.time - from; } }; }, busy: (a, b) => own.some(o => w.time - from - o > a && w.time - from - o < b) }, sound = new LaneSound(audio, random);
  const soft = new Proxy({}, { get: (_, k) => k === 'laneHit' ? (kind, t) => sound.hit(kind, t) : k === 'towerDown' ? u => sound.towerDown(u) : () => {} });
  const w = new World({ arena: new Arena(garden), fx: soft, random: () => 0.9, audio }), lane = new Lane(w, garden), kit = w.add(new kitDef.Class(kitDef, { x: 0, z: 1500 })); kit.home = { ...garden.base }; kit.takeDamage = () => {}; if (!waves) lane.nextWave = Infinity;
  const step = () => { w.advance(1 / 120); sound.update(w, kit); };
  while (w.time < from) step(); setup?.({ w, lane, kit }); const todo = [...act]; while (w.time < from + sec) { while (todo.length && w.time - from >= todo[0][0]) todo.shift()[1]({ w, lane, kit }); step(); }
  return { sec: sec + 1.5, due: due.filter(e => e.t >= 0 && e.t < sec).sort((a, b) => a.t - b.t).map(e => ({ ...e, t: +e.t.toFixed(3) })) };
}
const near = (w, kit, ok = () => true) => w.targets(kit).filter(u => u.isMinion && ok(u)).sort((a, b) => Math.hypot(a.pos.x - kit.pos.x, a.pos.z - kit.pos.z) - Math.hypot(b.pos.x - kit.pos.x, b.pos.z - kit.pos.z))[0];
const hit = ({ w, kit }) => { const m = near(w, kit); if (m) kit.orderAttack(m); }, cast = key => ({ w, kit }) => { const m = near(w, kit); if (m) kit.cursor = { ...m.pos }; kit.press(key); };
const scenes = {
  fight: scene({ from: 68.5, sec: 13, setup: ({ kit }) => Object.assign(kit.pos, { x: -260, z: 330 }), act: [[3, hit], [5, hit], [6.2, cast('Q')], [7.2, hit], [8.4, hit], [9.4, cast('E')], [10.4, hit], [11.4, hit]] }),
  tower: scene({ from: 1, sec: 11, waves: false, setup: ({ w, lane, kit }) => { const red = lane.towers.find(t => t.team === 'red'); red.hp = 175; Object.assign(kit.pos, { x: -40, z: red.pos.z + 1150 }); for (const x of [-120, 60]) { const m = w.add(new Minion('melee', 'blue', { x, z: red.pos.z + 880 }, [{ x, z: -2600 }], 1)); m.hp = 200; } }, act: [[1.6, ({ kit, lane }) => kit.orderAttack(lane.towers.find(t => t.team === 'red'))], [2.4, ({ kit, lane }) => kit.orderAttack(lane.towers.find(t => t.team === 'red'))]] }),
};
const used = new Set(Object.values(scenes).flatMap(s => s.due.map(e => e.kit).filter(Boolean))); writeFileSync(new URL('../review/sounds_lane/scenes.json', import.meta.url), JSON.stringify({ scenes, kit: Object.fromEntries([...used].map(k => [k, { takes: kitDef.sfx[k].takes, db: kitDef.sfx[k].db ?? -4 }])) }));
for (const [k, s] of Object.entries(scenes)) { const n = {}; for (const e of s.due) { const q = e.kit ? 'Kit ' + e.kit : `${e.group}.${e.part}`; (n[q] ??= []).push(e.t.toFixed(1) + (e.db < -6 ? '(far)' : '')); } console.log(k, s.sec, 's'); for (const [q, v] of Object.entries(n)) console.log('  ', q.padEnd(15), v.length, v.join(' ').slice(0, 150)); }
