// Hadal, third kit, rough version: the rules checked against docs/HADAL_KIT5.md. Run: npm test
import { Record } from '../src/engine/record.js';
import test from 'node:test';
import assert from 'node:assert/strict';
import { World } from '../src/engine/world.js';
import { Arena } from '../src/engine/arena.js';
import { Dummy } from '../src/engine/unit.js';
import { dist } from '../src/engine/math.js';
import { Lane, Minion } from '../src/engine/lane.js';
import { Match } from '../src/engine/match.js';
import { Rival } from '../src/engine/rival.js';
import testlane from '../src/maps/testlane.js';
import garden from '../src/maps/garden.js';
import def from '../src/champions/hadal/index.js';
import { DATA as D } from '../src/champions/hadal/data.js';
import guardDef from '../src/champions/guardian/index.js';
import kitDef from '../src/champions/kit/index.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} expected ${b} +-${tol}, got ${a}`), soft = (n, armor = 40) => n * 100 / (100 + armor);
/** jelly: where it floats. Dummies have 40 armor and do not walk. */
function setup({ foes = [{ x: 0, z: -200 }], at = { x: 0, z: 0 }, jelly = { x: 0, z: 100 }, fps = 60 } = {}) {
  const w = new World({ arena: new Arena(testlane), random: () => 0.5 }), h = w.add(new def.Class(def, at)), d = foes.map((p, i) => { const u = w.add(new Dummy({ name: `D${i}`, pos: p })); u.maxHp = u.hp = 1e5; return u; }), j = h.pet;
  h.home = { x: 0, z: 1500 }; const run = s => { for (let i = 0; i < Math.round(s * fps); i++) w.advance(1 / fps); }, of = t => w.events.filter(e => e.type === t), cast = (k, p = { x: 0, z: -300 }) => { h.cursor = p; h.press(k); }, hits = l => of('damage').filter(e => e.label === l); run(0.1); Object.assign(j.pos, jelly); return { w, h, d, j, run, of, cast, hits };
}
const minion = (w, pos, team = 'red') => { const m = w.add(new Minion('melee', team, pos, [{ x: pos.x, z: pos.z }], 1)); m.update = () => {}; m.maxHp = m.hp = 1e5; return m; };

const both = lv => 25 + 8 * lv + 0.5 * 60, back = lv => 5 + 5 * lv + 0.35 * 60;

// ---- two halves ---------------------------------------------------------------------------------------------------------
test('every key: his half first, then the same key commands the jelly, once, within 4 s, and the cooldown runs from the first press', () => {
  for (const [k, wait, name, its] of [['Q', 0.45, 'Lance Thrust', 'Light Lance'], ['W', 0.9, 'Black Sand', 'Bright Sand'], ['E', 0.4, 'Riptide', 'Undertow']]) {
    const { h, run, cast, of } = setup({ foes: [] }); assert.equal(h.ability(k).name, name); assert.deepEqual(h.waiting, []); cast(k); run(0.02); assert.deepEqual(h.waiting, [k]); assert.equal(h.ability(k).name, its, 'the key shows what the jelly will do'); run(wait); const cd = h.cooldownLeft(k); cast(k); run(0.05); assert.deepEqual(of('cast').map(e => e.recast), [false, true]); near(h.cooldownLeft(k), cd - 0.05, 0.03, 'costs no time'); assert.ok(!h.action, 'he is not held'); assert.deepEqual(h.waiting, []); cast(k); run(0.4); assert.equal(of('cast').length, 2, 'only once'); assert.equal(h.ability(k).name, name);
    const late = setup({ foes: [] }); late.cast(k); late.run(4.1); assert.deepEqual(late.h.waiting, []); late.cast(k); late.run(0.3); assert.equal(late.of('command').length, 0, 'too late');
  }
});
test('two quick presses: the jelly answers as soon as he has done his part', () => { const { h, run, cast, of } = setup(); cast('Q'); run(0.1); h.press('Q'); run(0.5); assert.equal(of('command').length, 1); assert.equal(of('damage').length, 3, 'thrust, lance of light, both'); });
test('he can walk while the jelly answers', () => { const { h, run, cast } = setup({ foes: [] }); cast('W'); run(0.6); h.orderMove({ x: 500, z: 0 }); run(0.3); const x = h.pos.x; cast('W'); run(0.3); assert.ok(h.pos.x > x + 80); });
test('Both Halves: struck by his and by the jelly\'s, in either order, any keys: more damage, and he is healed', () => {
  const a = setup(); a.h.hp = 300; a.cast('Q'); a.run(0.5); assert.equal(a.hits('Both Halves').length, 0); a.cast('Q'); a.run(0.6); const [b] = a.hits('Both Halves'); near(b.dealt, both(a.h.level) * 100 / 120, 0.1, 'half of the 40 armor counts'); near(a.h.hp, 300 + back(a.h.level) + 1.7 * 1.1, 0.3);
  const c = setup({ foes: [{ x: 0, z: -400 }], jelly: { x: 0, z: 100 } }); c.cast('E', { x: 200, z: 0 }); c.run(0.4); Object.assign(c.j.pos, { x: 0, z: -300 }); c.cast('E'); c.run(0.5); assert.equal(c.hits('Undertow').length, 1); assert.equal(c.hits('Both Halves').length, 0, 'only light so far'); Object.assign(c.h.pos, { x: 0, z: -100 }); c.cast('Q', { x: 0, z: -500 }); c.run(0.4); assert.equal(c.hits('Both Halves').length, 1, 'the dark closes it');
});
test('Both Halves: twice as much on someone nearly dead, and armor does not lessen what he gets back', () => {
  const { h, d, hits } = setup(), t = d[0], pair = (hp, armor) => { t.hp = hp; t.armor = armor; h.hp = 200; h.strike(t, 0.001, 'a', 'dark'); h.strike(t, 0.001, 'a', 'light'); return { dealt: hits('Both Halves').at(-1).dealt, healed: h.hp - 200 }; };
  const whole = pair(1e5, 0), low = pair(1e3, 0), hard = pair(1e5, 200); near(low.dealt / whole.dealt, 1.99, 0.001); near(hard.dealt / whole.dealt, 0.5, 0.001, 'half of 200 armor'); near(hard.healed, whole.healed, 1e-6);
});
test('Both Halves: not twice for one pair, not from two of the same, not after 4 s, not on minions', () => {
  const { h, d, run, hits } = setup(), t = d[0]; h.strike(t, 10, 'a', 'dark'); h.strike(t, 10, 'a', 'dark'); assert.equal(hits('Both Halves').length, 0); h.strike(t, 10, 'a', 'light'); assert.equal(hits('Both Halves').length, 1); h.strike(t, 10, 'a', 'light'); assert.equal(hits('Both Halves').length, 1); run(4.1); h.strike(t, 10, 'a', 'dark'); assert.equal(hits('Both Halves').length, 1);
  const w = setup({ foes: [] }), m = minion(w.w, { x: 0, z: -150 }); w.h.strike(m, 10, 'a', 'dark'); w.h.strike(m, 10, 'b', 'light'); assert.equal(w.hits('Both Halves').length, 0); near(w.hits('b')[0].dealt / w.hits('a')[0].dealt, 1.3, 1e-6, 'the jelly clears waves');
});

// ---- Q ------------------------------------------------------------------------------------------------------------------
for (const fps of [30, 60, 144]) test(`Q: a stab along a line of 475, everyone on it once (${fps} fps)`, () => {
  const { h, run, cast, hits } = setup({ foes: [{ x: 0, z: -150 }, { x: 60, z: -400 }, { x: 0, z: -640 }, { x: 0, z: 200 }, { x: 260, z: -200 }], fps }); cast('Q'); run(0.15); assert.equal(hits('Lance Thrust').length, 0); run(0.3); assert.deepEqual(hits('Lance Thrust').map(e => e.target), ['D0', 'D1']); near(hits('Lance Thrust')[0].dealt, soft(55 + 0.9 * 60), 0.01); near(h.cooldownLeft('Q'), 6 - 0.45, 0.06); near(h.pos.z, 0, 0.01, 'he stays where he is'); assert.ok(!h.action);
});
test('Q again: the jelly shoots to the cursor, 800 from him at most, stings whoever it passes, and stays', () => {
  const { j, run, cast, hits } = setup({ foes: [{ x: 0, z: -600 }, { x: 300, z: -600 }] }); cast('Q'); run(0.5); cast('Q', { x: 0, z: -1400 }); run(0.2); assert.ok(j.pos.z < 60 && j.pos.z > -780, 'on its way'); run(1); near(j.pos.z, -800, 1); assert.deepEqual(hits('Light Lance').map(e => e.target), ['D0']); near(hits('Light Lance')[0].dealt, soft(30 + 0.4 * 60), 0.01); run(2); near(j.pos.z, -800, 1);
});
// ---- W ------------------------------------------------------------------------------------------------------------------
for (const fps of [30, 60, 144]) test(`W: ink runs 600, widens, hurts once, and slows (${fps} fps)`, () => {
  const { d, run, of, cast, hits } = setup({ foes: [{ x: 90, z: -80 }, { x: 138, z: -560 }, { x: 0, z: -720 }], fps }); d[0].radius = d[1].radius = 20; cast('W'); run(1); assert.deepEqual(of('damage').map(e => e.target), ['D1'], 'narrow at the start, wide at the end, not beyond 600'); near(hits('Black Sand')[0].dealt, soft(50 + 0.6 * 60), 0.01); assert.equal(of('blind').length, 0, 'the jelly blinds, he does not'); near(d[1].pace, 0.65, 1e-6); assert.equal(d[0].pace, 1); assert.equal(d[2].pace, 1);
  run(1.7); near(d[1].pace, 0.65, 1e-6, 'as long as the ink lies there'); run(1.3); assert.equal(d[1].pace, 1, 'and a second longer'); assert.equal(hits('Black Sand').length, 1); assert.equal(of('slow').length, 1);
});
test('W: whoever walks into the ink later is slowed, not hurt; it clings for a second after they left it', () => {
  const { d, run, cast, hits } = setup({ foes: [{ x: 600, z: -300 }] }); cast('W'); run(1.2); Object.assign(d[0].pos, { x: 0, z: -300 }); run(0.1); near(d[0].pace, 0.65, 1e-6); assert.equal(hits('Black Sand').length, 0); Object.assign(d[0].pos, { x: 600, z: -300 }); run(0.8); near(d[0].pace, 0.65, 1e-6); run(0.4); assert.equal(d[0].pace, 1);
});
test('a blinded champion misses, spells still work', () => {
  const { w, h, run, of } = setup({ foes: [] }), foe = w.add(new guardDef.Class(guardDef, { x: 0, z: -150 }, 'red')), hp = h.hp; foe.blind(5); foe.orderAttack(h); run(4); assert.ok(of('miss').length >= 2); assert.ok(h.hp >= hp, 'nothing landed'); run(3); assert.ok(h.hp < hp, 'sees again');
});
test('W again: the jelly swells for 0.4 s, then bursts where it is by then, 280 round it, and blinds', () => {
  const { j, run, cast, hits, of } = setup({ foes: [{ x: 700, z: 0 }, { x: 700, z: 240 }, { x: 700, z: 420 }], jelly: { x: 700, z: 0 } }); cast('W', { x: -300, z: 0 }); run(0.9); cast('W'); run(0.35); assert.equal(hits('Bright Sand').length, 0, 'swells first'); run(0.15); assert.deepEqual(hits('Bright Sand').map(e => e.target), ['D0', 'D1']); near(hits('Bright Sand')[0].dealt, soft(60 + 0.6 * 60), 0.01); near(of('blind')[0].s, 0.7, 0.001); near(j.pos.x, 700, 0.01);
});
// ---- E ------------------------------------------------------------------------------------------------------------------
for (const fps of [30, 60, 144]) test(`E: a dash of 350 that hits everyone on the way once (${fps} fps)`, () => {
  const { h, run, cast, hits, d } = setup({ foes: [{ x: 0, z: -150 }, { x: 80, z: -300 }, { x: 0, z: -600 }, { x: 0, z: 200 }], fps }); cast('E'); run(0.4); near(h.pos.z, -350, 1); assert.deepEqual(hits('Riptide').map(e => e.target), ['D0', 'D1']); near(hits('Riptide')[0].dealt, soft(45 + 0.6 * 60), 0.01); near(h.cooldownLeft('E'), 14 - 0.4, 0.06); assert.equal(d[2].hp, 1e5); assert.ok(!h.rush && !h.action);
});
test('E: stops at walls, passes through enemies, and he can walk on at once', () => { const { h, run, cast, w } = setup({ at: { x: testlane.bounds.maxX - 150, z: 0 }, foes: [] }); cast('E', { x: 9000, z: 0 }); run(0.4); assert.ok(h.pos.x <= testlane.bounds.maxX - 40 && w.arena.isOpen(h.pos, 39)); h.orderMove({ x: 0, z: 0 }); const x = h.pos.x; run(0.3); assert.ok(h.pos.x < x - 60); });
test('E again: the jelly drags everyone close 160 toward it, never past it', () => {
  const { d, run, cast, hits } = setup({ foes: [{ x: 700, z: 250 }, { x: 700, z: -90 }, { x: 700, z: 500 }], jelly: { x: 700, z: 0 } }); cast('E', { x: -300, z: 0 }); run(0.5); cast('E'); run(0.2); assert.equal(hits('Undertow').length, 0); run(0.5); near(d[0].pos.z, 90, 2); near(d[1].pos.z, 0, 2); near(d[2].pos.z, 500, 0.01); assert.equal(hits('Undertow').length, 2);
});
// ---- R ------------------------------------------------------------------------------------------------------------------
test('R: he is with the jelly at once, shield, dark, and every beat crushes harder', () => {
  const { w, h, d, j, run, cast, hits, of } = setup({ foes: [{ x: 0, z: -800 }, { x: 0, z: -1300 }], jelly: { x: 0, z: -780 } }); cast('R'); run(0.38); assert.ok(dist(h.pos, j.pos) <= D.jelly.beside + 2, 'with the jelly'); near(h.shield, 100 + 0.4 * 60, 0.01); assert.ok(h.pos.z < -600); assert.equal(w.shrouds.length, 1); assert.ok(d[0].pace < 1 && d[1].pace === 1);
  assert.ok(!w.visible(h, 'red') || dist(d[0].pos, h.pos) <= 250); run(3.2); const c = hits('Crush'); assert.equal(c.length, 6); assert.ok(c.every(e => e.target === 'D0')); for (let i = 1; i < 6; i++) assert.ok(c[i].dealt > c[i - 1].dealt, 'harder every time'); near(c.reduce((a, e) => a + e.dealt, 0), soft(180 + 0.8 * 60), 0.1); assert.equal(w.shrouds.length, 0); assert.ok(!h.zone && j.lit); assert.equal(of('blink').length, 1); near(h.shield, 0, 0.01);
});
test('R again: from the second beat on the jelly snaps it shut, for three quarters of what was left, and closes Both Halves', () => {
  const { w, h, run, cast, hits } = setup({ foes: [{ x: 0, z: 60 }] }); cast('R'); run(0.6); cast('R'); run(0.3); assert.deepEqual(h.waiting, [], 'too early to end it by accident'); assert.equal(hits('Implosion').length, 0); assert.ok(h.zone); run(0.6); assert.equal(hits('Crush').length, 2); assert.deepEqual(h.waiting, ['R']); assert.equal(h.ability('R').name, 'Implosion'); cast('R'); run(0.3); const [i] = hits('Implosion'); near(i.dealt, soft(228 * 18 / 21 * 0.75), 0.01); assert.equal(hits('Both Halves').length, 1); assert.ok(!h.zone); assert.equal(w.shrouds.length, 0); run(1); assert.equal(hits('Crush').length, 2); assert.ok(h.cooldownLeft('R') > 95);
});
test('R a third time while the sea snaps shut changes nothing', () => { const { h, run, cast, hits, of } = setup({ foes: [{ x: 0, z: 60 }] }); cast('R'); run(1.5); cast('R'); run(0.1); assert.deepEqual(h.waiting, []); cast('R'); run(0.13); assert.equal(hits('Implosion').length, 1); assert.equal(of('command').length, 1); });
test('R: everyone within 500 of the middle, nobody beyond (yolowen: 400 was cramped)', () => { const { run, cast, hits } = setup({ foes: [{ x: 0, z: -380 }, { x: 0, z: -430 }], jelly: { x: 0, z: 100 } }); cast('R'); run(1); assert.ok(hits('Crush').some(e => e.target === 'D0')); assert.ok(!hits('Crush').some(e => e.target === 'D1')); });
test('R without cooldowns: a press too early does not start a second one', () => { const { w, h, run, cast, of } = setup({ foes: [] }); w.options.noCooldowns = true; cast('R'); run(0.6); cast('R'); run(0.3); assert.equal(of('deep').length, 1); assert.ok(h.zone); });
test('emergency: back to a jelly far behind, for the price of the ultimate', () => { const { h, j, run, cast } = setup({ foes: [], jelly: { x: 0, z: 1150 } }); cast('R'); run(0.6); assert.ok(dist(h.pos, j.pos) <= D.jelly.beside + 2); assert.ok(h.cooldownLeft('R') > 95); });
test('R while the jelly is still swimming: he comes out where it is at that moment, and it stops', () => { const { h, j, run, cast } = setup({ foes: [] }); cast('Q'); run(0.45); cast('Q', { x: 0, z: -800 }); run(0.05); cast('R'); run(0.45); const z = j.pos.z; assert.ok(z < -100 && z > -800, `${z}`); assert.ok(dist(h.pos, j.pos) <= D.jelly.beside + 2); run(0.5); near(j.pos.z, z, 0.01); });
test('R cut short by a stun before he leaves: no blink, no dark', () => { const { w, h, run, cast } = setup({ foes: [], jelly: { x: 0, z: 900 } }); cast('R'); run(0.1); h.stun(0.5); run(0.6); near(h.pos.z, 0, 0.01); assert.equal(w.shrouds.length, 0); });
// ---- the jelly ----------------------------------------------------------------------------------------------------------
test('the jelly stays where it is, however he moves, and swims back to his side when he is 1200 away', () => {
  for (const s of [-1, 1]) { const { h, j, run } = setup({ foes: [], jelly: { x: 0, z: 0 } }); h.orderMove({ x: 0, z: 900 * s }); run(2.8); near(j.pos.z, 0, 0.01); assert.equal(j.tight, 0); h.pos.z = 1150 * s; h.stop(); run(0.1); assert.ok(j.tight > 0.7 && j.tight < 1, `warns: ${j.tight}`); near(j.pos.z, 0, 0.01); h.pos.z = 1205 * s; run(2); near(dist(j.pos, h.pos), D.jelly.beside, 2, 'at his side'); assert.equal(j.tight, 0); run(1); near(dist(j.pos, h.pos), D.jelly.beside, 2, 'and stays'); }
});
test('counterplay: four blows put the light out for 8 s; until then only his own halves, and R only where he stands', () => {
  const { w, h, j, run, cast, of } = setup({ foes: [], jelly: { x: 0, z: -900 } }), foe = w.add(new guardDef.Class(guardDef, { x: 0, z: -1050 }, 'red')); assert.ok(w.targets(foe).includes(j)); assert.ok(!w.enemies(foe).includes(j), 'spells pass through it'); foe.orderAttack(j); let t = 0; while (j.lit && t < 15) { run(0.1); t += 0.1; } assert.ok(!j.lit, 'out'); assert.equal(of('attackHit').length, 4); assert.ok(!w.targets(foe).includes(j)); foe.update = () => {};
  cast('Q', { x: 0, z: 300 }); run(0.5); assert.deepEqual(h.waiting, []); cast('Q'); run(0.4); assert.equal(of('command').length, 0); const at = { ...h.pos }; cast('R'); run(1.6); near(dist(at, h.pos), 0, 0.01); assert.equal(w.shrouds.length, 1); assert.deepEqual(h.waiting, [], 'nobody there to snap it shut'); near(def.passive.timer(h), 8 - 2.5, 0.2); run(5.8); assert.ok(j.lit); assert.ok(dist(j.pos, h.pos) < 200, 'shines again beside him');
});
test('counterplay: put out while it swells, nothing bursts', () => { const { h, j, run, cast, hits } = setup({ jelly: { x: 0, z: -150 } }); cast('W', { x: 500, z: 0 }); run(0.9); cast('W'); run(0.2); j.putOut(); run(1); assert.equal(hits('Bright Sand').length, 0); assert.ok(h.alive); });
test('counterplay: left alone for 5 s the jelly recovers, minions and towers leave it alone', () => {
  const { w, j, run, h } = setup({ foes: [] }), foe = w.add(new guardDef.Class(guardDef, { x: 0, z: -1400 }, 'red')); foe.update = () => {}; w.damage(foe, j, 50); w.damage(foe, j, 500); assert.equal(j.hp, 2, 'every blow counts one'); run(4); assert.equal(j.hp, 2); run(1.5); assert.equal(j.hp, 4); const m = w.add(new Minion('melee', 'red', { x: 0, z: 160 }, [{ x: 0, z: 100 }], 1)); Object.assign(h.pos, { x: 0, z: -900 }); run(3); assert.ok(m.target !== j && j.hp === 4);
});
test('nobody bumps into the jelly', () => { const { h, run } = setup({ foes: [], jelly: { x: 0, z: -200 } }); h.orderMove({ x: 0, z: -400 }); run(1.4); near(h.pos.z, -400, 5); near(h.pos.x, 0, 1); });
test('recall and defeat: the jelly comes along', () => {
  const { w, h, j, run, cast } = setup({ foes: [], jelly: { x: 0, z: -600 } }); h.recall(); run(8.2); assert.ok(dist(h.pos, h.home) < 1); assert.ok(dist(j.pos, h.pos) < 200 && j.lit); cast('R'); run(0.6); assert.equal(w.shrouds.length, 1); h.die(null); run(0.1); assert.ok(!j.lit && !w.shrouds.length && !h.zone); run(6.2); assert.ok(h.alive && j.lit && dist(j.pos, h.pos) < 200); assert.equal(w.units.filter(u => u.basicOnly).length, 1, 'still only one');
});

/** Two computer players on the real lane. */
export function duel(seed, blueDef, redDef, minutes = 25) {
  let s = seed; const random = () => (s = s * 16807 % 2147483647) / 2147483647, w = new World({ arena: new Arena(garden), random }), lane = new Lane(w, garden, { rebuild: false }), add = (d, team, home) => { const c = w.add(new d.Class(d, home, team)); c.home = { ...home }; return c; }, a = add(blueDef, 'blue', garden.base), b = add(redDef, 'red', garden.foeBase), m = new Match(w, lane, [a, b]); new Rival(w, a, 'fair'); new Rival(w, b, 'fair');
  const seen = { dark: 0, command: 0, both: 0, blink: 0, riptide: 0 }; let last = -1, t = 0; for (; t < minutes * 60 && !m.over; t += 1 / 30) { w.advance(1 / 30); for (const e of w.events) if (e.t > last) { if (e.type === 'jelly' && e.does === 'dark') seen.dark++; if (e.type in seen) seen[e.type]++; } last = w.time; } return { a, b, w, seen, over: m.over?.winner ?? 'none', at: t / 60 };
}
test('a whole match: the computer plays Hadal against the guardian without anything breaking', () => { const { a, w, seen } = duel(11, def, guardDef, 8); assert.ok(Number.isFinite(a.hp) && Number.isFinite(a.pos.x)); assert.ok(a.slain > 5, 'last hits'); assert.ok(seen.riptide > 1 && seen.command > 10 && seen.both > 3, JSON.stringify(seen)); assert.ok(w.units.length < 80); });
test('Borea can still fight Hadal', () => { const { a, b } = duel(5, kitDef, def, 5); assert.ok(Number.isFinite(a.hp) && Number.isFinite(b.hp)); });
test('attack: his body is told when the blow lands, so the weapon and the damage arrive together', () => {
  const { h, d, run, of } = setup({ foes: [{ x: 0, z: -180 }] }); h.orderAttack(d[0]); let told = null, began = 0; for (let i = 0; i < 200 && !of('damage').length; i++) { run(1 / 60); const f = h.figure(); if (f.name === 'attack' && told === null) { told = f.hit; began = h.now - f.t; } }
  assert.ok(told > 0.1, 'no hit moment'); near(h.now - began, told, 0.035, 'damage lands at the told moment');
});

// ---- the recall: The Strand. His own jelly has nothing to do with it ----------------------------------------------------
test('recall: the jelly stays exactly where it is, can be hit all the time, and is beside him once he is home', () => {
  for (const z of [100, 700, 1150]) { const { w, h, j, run } = setup({ foes: [], jelly: { x: 0, z } }), at = { ...j.pos }; h.recall(); for (const s of [0.2, 3, 4.5]) { run(s); assert.ok(dist(j.pos, at) < 1e-6 && !j.swim, `from ${z}`); assert.ok(w.targets({ team: 'red' }).includes(j)); } run(0.5); assert.ok(dist(h.pos, h.home) < 1); assert.ok(j.lit && dist(j.pos, h.pos) < 200); assert.equal(h.figure().name, 'land'); assert.equal(w.units.filter(u => u.basicOnly).length, 1); }
});
test('recall broken off, by walking or by a spell: the jelly has not moved, so a recall is no way to move it', () => {
  for (const at of [0.6, 4, 7.4]) { const { h, j, run } = setup({ foes: [], jelly: { x: 0, z: 900 } }); h.recall(); run(at); h.orderMove({ x: 0, z: -600 }); run(0.3); assert.equal(h.recallEnds, 0); assert.ok(h.moving, 'walks at once, nothing holds him back'); assert.ok(dist(j.pos, { x: 0, z: 900 }) < 1e-6); }
  const { h, j, run, cast } = setup({ foes: [], jelly: { x: 0, z: 400 } }); h.recall(); run(3); cast('Q'); run(0.5); cast('Q', { x: 0, z: -500 }); run(1.4); assert.equal(h.recallEnds, 0); assert.ok(dist(j.pos, { x: 0, z: -500 }) < 5, 'it can be sent as ever');
});
test('recall: the light may go out meanwhile, he gets home all the same, and it shines again in its own time', () => {
  const { w, h, j, run } = setup({ foes: [], jelly: { x: 0, z: 1100 } }), foe = w.add(new kitDef.Class(kitDef, { x: 300, z: 1100 }, 'red')); foe.update = () => {}; h.recall(); run(0.5); for (let i = 0; i < D.jelly.blows; i++) j.takeDamage(50, foe); assert.ok(!j.lit); assert.ok(h.recallEnds > 0); run(7.6); assert.ok(dist(h.pos, h.home) < 1); run(3); assert.ok(j.lit && dist(j.pos, h.pos) < 200);
});
// ---- the account of a match ---------------------------------------------------------------------------------------------
test('record: who hurt whom with what, and who got away nearly dead', () => {
  const { w, h, run } = setup({ foes: [] }), foe = w.add(new guardDef.Class(guardDef, { x: 0, z: -300 }, 'red')), r = new Record(w, h, foe); foe.stats = null; w.damage(h, foe, 100, 'physical', 'Attack'); w.damage(h, foe, 100, 'physical', 'Attack'); w.damage(foe, h, 50, 'physical', 'Charge'); foe.hp = foe.maxHp * 0.2; run(0.1); foe.hp = foe.maxHp; run(0.1); foe.hp = foe.maxHp * 0.2; w.damage(h, foe, 1, 'physical', 'Attack'); run(0.05); foe.die(h); run(0.1);
  const s = JSON.parse(JSON.stringify(r.sum())); assert.equal(s.dealt.Attack, Math.round(201 * 100 / (100 + foe.armor))); assert.ok(s.taken.Charge > 30); assert.equal(s.nearlyDead, 2); assert.equal(s.gotAway, 1); assert.equal(s.winner, null);
});

// ---- sounds ---------------------------------------------------------------------------------------------------------------
/** Writes down what is played: [key, when its loudest moment lands], and whether it was silenced. */
const listen = (w, h) => { const heard = []; w.audio = { play(key, lead = 0) { const s = { key, at: h.now + lead, cut: false, stop: () => { s.cut = true; } }; heard.push(s); return s; } }; return { heard, of: k => heard.filter(s => s.key === k) }; };
test('sounds: a swing and a hit for every attack; a cancelled, stunned or overruled wind-up falls silent', () => {
  const { w, h, d: [d], run } = setup({ foes: [{ x: 0, z: -150 }] }), s = listen(w, h), swings = () => s.heard.filter(x => ['sweep', 'thrust'].includes(x.key)), toSwing = () => { const n = swings().length; for (let i = 0; i < 300 && swings().length === n; i++) run(1 / 60); return swings().at(-1); };
  h.orderAttack(d); let a = toSwing(); near(a.at, h.atk.hitAt, 0.04, 'the rush peaks at the blow'); run(0.3); assert.equal(s.of('hit').length, 1); assert.equal(a.cut, false);
  a = toSwing(); h.orderMove({ x: 300, z: 0 }); assert.equal(a.cut, true, 'walked off'); run(0.5); assert.equal(s.of('hit').length, 1);
  h.orderMove({ x: 0, z: 0 }); run(2); h.orderAttack(d); a = toSwing(); h.stun(0.5); run(0.1); assert.equal(a.cut, true, 'stunned'); run(1);
  a = toSwing(); h.cursor = { x: 0, z: -300 }; h.press('Q'); run(0.05); assert.equal(a.cut, true, 'Q cuts in'); assert.equal(h.broken !== undefined, true);
});
test('sounds: Q gathers and strikes on time; a stun in the wind-up leaves silence; the ray cracks once for a wave and again for a champion', () => {
  const { w, h, run } = setup({ foes: [] }), s = listen(w, h); h.cursor = { x: 0, z: -300 }; minion(w, { x: 0, z: -200 }); minion(w, { x: 0, z: -260 }); h.press('Q'); run(0.6);
  near(s.of('gather')[0].at, s.of('strike')[0].at, 0.02, 'the gathering ends in the strike'); assert.equal(s.of('pierce').length, 1); assert.equal(s.of('gather')[0].cut, false); h.press('Q'); run(1); assert.equal(s.of('ray').length, 1); assert.equal(s.of('touch').length, 1);
  h.slots.Q.readyAt = 0; h.quiet(); h.press('Q'); run(0.1); h.stun(0.3); run(0.5); assert.equal(s.of('gather')[1].cut, true); assert.equal(s.of('strike').length, 1);
});
test('sounds: W and E land on their moments, both presses; a wave is heard once and a champion again', () => {
  const { w, h, run } = setup({ foes: [] }), s = listen(w, h), t0 = h.now, at = (k, t) => { assert.equal(s.of(k).length, 1, k); near(s.of(k)[0].at - t0, t, 0.02, k); assert.equal(s.of(k)[0].cut, false, k); }; h.cursor = { x: 0, z: -400 }; minion(w, { x: 0, z: -200 }); minion(w, { x: 20, z: -260 });
  Object.assign(h.pet.pos, { x: 60, z: -200 }); h.press('W'); run(1.2); at('scoop', 0.3); at('throw', 0.3); assert.equal(s.of('catch').length, 1, 'one for the whole wave'); h.press('W'); run(1); at('swell', 1.6); at('burst', 1.6);
  h.press('E'); run(0.8); at('dash', 2.2); assert.equal(s.of('pass').length, 1); h.press('E'); run(0.6); at('wind', 3.25); at('drag', 3.25);
});
test('sounds: W and E fall silent when a stun, his death or the light going out breaks them off', () => {
  const start = () => { const x = setup({ foes: [] }), s = listen(x.w, x.h); x.h.cursor = { x: 0, z: -400 }; return { ...x, s }; };
  for (const [key, lead, blow, wait] of [['W', 'scoop', 'throw', 0.1], ['E', 'dash', null, 0.1]]) for (const end of ['stun', 'die']) { const { h, s, run } = start(); h.press(key); run(wait); end === 'stun' ? h.stun(0.5) : h.die(null); run(1); assert.equal(s.of(lead)[0].cut, true, `${key} ${end}`); if (blow) assert.equal(s.of(blow).length, 0); }
  for (const [key, lead, blow] of [['W', 'swell', 'burst'], ['E', 'wind', 'drag']]) for (const end of ['dark', 'die', 'stun']) { const { h, s, run } = start(); h.press(key); run(1.2); h.press(key); run(0.1); end === 'dark' ? h.pet.putOut() : end === 'die' ? h.die(null) : h.stun(0.5); run(1); assert.equal(s.of(lead)[0].cut, end !== 'stun', `${key} ${end}`); assert.equal(s.of(blow).length, end === 'stun' ? 1 : 0, 'a stun on him does not stop the jelly'); }
});
test('sounds: R dives, rises and beats six times, each its own; the second press clenches and shuts it once, and no beat follows', () => {
  const start = () => { const x = setup({ foes: [] }), s = listen(x.w, x.h); x.h.cursor = { x: 0, z: -400 }; Object.assign(x.h.pet.pos, { x: 60, z: -200 }); return { ...x, s, t0: x.h.now }; }, beats = s => s.heard.filter(x => x.key.startsWith('beat'));
  let { h, s, run, t0 } = start(); h.press('R'); run(4); near(s.of('dive')[0].at - t0, 0.33, 0.02); near(s.of('rise')[0].at - t0, 0.35, 0.03); assert.deepEqual(beats(s).map(x => x.key), [1, 2, 3, 4, 5, 6].map(n => 'beat' + n)); beats(s).forEach((x, i) => near(x.at - t0, 0.85 + 0.5 * i, 0.03)); assert.equal(s.of('shut').length, 0); assert.equal(s.heard.some(x => x.cut), false);
  ({ h, s, run, t0 } = start()); h.press('R'); run(1.6); h.press('R'); run(3); assert.equal(beats(s).length, 2); assert.equal(s.of('clench').length, 1); assert.equal(s.of('shut').length, 1); near(s.of('clench')[0].at, s.of('shut')[0].at, 0.02); assert.equal(s.heard.some(x => x.cut), false);
  ({ h, s, run } = start()); h.press('R'); run(0.2); h.stun(0.5); run(1.5); assert.equal(s.of('dive')[0].cut, true, 'stunned in the wind-up'); assert.equal(s.of('rise').length + beats(s).length, 0);
  ({ h, s, run } = start()); h.press('R'); run(1.6); h.press('R'); run(0.05); h.die(null); run(2); assert.equal(s.of('clench')[0].cut, true, 'he falls'); assert.equal(s.of('shut').length, 0); assert.equal(beats(s).length, 2);
});
test('sounds: the recall sounds step by step and lands at home; broken off, it fades and the rest never starts', () => {
  const all = ['twirl', 'call', 'come', 'near', 'torn'], start = () => { const x = setup({ foes: [] }), s = listen(x.w, x.h); x.h.recall(); return { ...x, s, t0: x.h.now }; };
  let { h, s, run, t0 } = start(); run(9); [0.95, 1.5, 3.4, 6.7, 7.1].forEach((t, i) => { assert.equal(s.of(all[i]).length, 1, all[i]); near(s.of(all[i])[0].at - t0, t, 0.02, all[i]); }); near(s.of('land')[0].at - t0, 8.46, 0.03); assert.equal(s.heard.some(x => x.cut), false);
  for (const end of [h => h.orderMove({ x: 300, z: 0 }), h => h.press('W'), h => h.takeDamage(5, null), h => h.die(null)]) { ({ h, s, run } = start()); run(2.5); end(h); run(8); assert.deepEqual(s.heard.filter(x => all.includes(x.key)).map(x => [x.key, x.cut]), [['twirl', true], ['call', true], ['come', true]]); assert.equal(s.of('land').length, 0); }
  ({ h, s, run } = start()); run(2.5); h.recall(); run(9); assert.equal(s.of('call').length, 2, 'started anew'); assert.equal(s.of('call')[0].cut, true); assert.equal(s.of('call')[1].cut, false); assert.equal(s.of('land').length, 1);
});
test('sounds: the defeat sounds step by step on its moments, once each; if he returns early it fades and the rest never starts', () => {
  const moments = { lastPulse: 0.22, lastLance: 1.12, lastDown: 1.42, lastLight: 1.9, lastBeat1: 2.1, lastBeat2: 2.62, lastBeat3: 3.07, lastSand: 4.05 }, start = () => { const x = setup({ foes: [] }), s = listen(x.w, x.h); x.h.die(null); return { ...x, s, t0: x.h.now }; }, mine = s => s.heard.filter(x => x.key.startsWith('last'));
  let { h, s, run, t0 } = start(); run(5.9); assert.equal(h.alive, false); assert.deepEqual(mine(s).map(x => x.key), Object.keys(moments)); for (const x of mine(s)) near(x.at - t0, moments[x.key], 0.02, x.key); assert.equal(mine(s).some(x => x.cut), false);
  run(1); assert.equal(h.alive, true); h.die(null); run(0.5); assert.equal(s.of('lastPulse').length, 2, 'the second fall sounds again');
  ({ h, s, run } = start()); run(1.5); h.respawn(); run(4); assert.deepEqual(mine(s).map(x => [x.key, x.cut]), [['lastPulse', true], ['lastLance', true], ['lastDown', true], ['lastLight', true]]);
});
test('sounds: the thread tugs when the jelly is left behind; it arrives with a sound of its own, unless it is sent away or goes dark', () => {
  const start = () => { const x = setup({ foes: [] }), s = listen(x.w, x.h); Object.assign(x.h.pet.pos, { x: 0, z: -1300 }); x.run(0.1); return { ...x, s }; };
  let { h, s, run } = start(); assert.equal(s.of('tug').length, 1); run(3); assert.equal(s.of('beside').length, 1); assert.equal(s.of('tug').length, 1); assert.equal(s.of('tug')[0].cut, false);
  for (const end of [h => h.pet.send({ x: 0, z: -900 }, 900), h => h.pet.putOut(), h => h.die(null)]) { ({ h, s, run } = start()); end(h); assert.equal(s.of('tug')[0].cut, true); run(0.5); assert.equal(s.of('beside').length, 0); }
});
test('sounds: the little jelly settles once, wakes, comes home, and is silent if he falls on the way', () => {
  const { w, h, run } = setup({ foes: [] }), foe = w.add(new guardDef.Class(guardDef, { x: 0, z: -300 }, 'red')), s = listen(w, h); foe.update = () => {}; foe.maxHp = foe.hp = 1e5;
  h.strike(foe, 5, 'x', 'dark'); run(0.5); h.strike(foe, 5, 'x', 'dark'); assert.equal(s.of('perch').length, 1, 'struck again by the same half: it only stays'); h.strike(foe, 5, 'x', 'light'); assert.equal(s.of('wake').length, 1); near(s.of('home')[0].at - s.of('wake')[0].at, 0.83, 1e-6); run(0.3); h.die(foe); assert.equal(s.of('home')[0].cut, true);
});
