// The rules, checked against docs/KIT.md and the numbers measured in Unreal on 2026-12-11. Run: npm test
import test from 'node:test';
import assert from 'node:assert/strict';
import { World } from '../src/engine/world.js';
import { Arena } from '../src/engine/arena.js';
import { Dummy } from '../src/engine/unit.js';
import { dist } from '../src/engine/math.js';
import { CHAMPIONS } from '../src/champions/index.js';
import lane from '../src/maps/testlane.js';
import garden from '../src/maps/garden.js';
import { Lane, Minion, RULES } from '../src/engine/lane.js';
import kitDef from '../src/champions/kit/index.js';
import { existsSync } from 'node:fs';
import { LaneSound, LANE_SFX, GAP } from '../src/view/lanesound.js';

const near = (a, b, tol, msg) => assert.ok(Math.abs(a - b) <= tol, `${msg ?? ''} expected ${b} +-${tol}, got ${a}`);
function setup({ fps = 60, dummies = [{ x: 0, z: -100 }], at = { x: 0, z: 0 }, random = () => 0.9 } = {}) {
  const w = new World({ arena: new Arena(lane), random }), kit = w.add(new kitDef.Class(kitDef, at));
  const d = dummies.map((p, i) => w.add(new Dummy({ name: `D${i}`, pos: p })));
  const run = s => { for (let i = 0; i < Math.round(s * fps); i++) w.advance(1 / fps); };
  const of = type => w.events.filter(e => e.type === type);
  run(0.1); return { w, kit, d, run, of, fps };
}

for (const fps of [30, 60, 144]) test(`ground attack chain keeps the 1.47 s timer and 0.30 s hit at ${fps} fps`, () => {
  const { kit, d, run, of } = setup({ fps }); kit.addStacks = () => {};
  kit.orderAttack(d[0]); run(9);
  const s = of('attackStart'), h = of('attackHit'); assert.ok(s.length >= 6);
  for (let i = 1; i < s.length; i++) near(s[i].t - s[i - 1].t, 1 / 0.68, 0.02, 'interval');
  for (const e of h) near(e.after, 0.300, 0.01, 'hit time');
  near(of('damage')[0].dealt, 87.14, 0.01, 'damage after 40 armor');
  assert.deepEqual(s.slice(0, 4).map(e => e.clip), ['attack1', 'attack2', 'attack1', 'attack2']);
});
test('between attacks Kit never drops to idle: clip to clip while fighting, combat stance after, then idle', () => {
  const { kit, d, run } = setup(); kit.addStacks = () => {}; const seen = []; kit.anim = { play: (n, o) => seen.push([n, o.fade]), setRate() {} };
  kit.orderAttack(d[0]); run(9); assert.ok(seen.length >= 6); assert.ok(seen.every(([n]) => /^attack[12]$/.test(n)), seen.join(' ')); assert.ok(seen.slice(1).every(([, f]) => f === 0.03));
  seen.length = 0; kit.stop(); run(2.2); assert.equal(seen.at(-1)[0], 'stance'); run(4); assert.equal(seen.at(-1)[0], 'idle');
});
test('walking up to a target: once in reach Kit stands still, so no step cuts the attack clip short', () => {
  for (const x of [0, 137]) { const { kit, d, run } = setup({ dummies: [{ x, z: -480 }] }); kit.addStacks = () => {}; const seen = []; kit.anim = { play: n => seen.push(n), setRate() {} };
    kit.orderAttack(d[0]); run(8); const fight = seen.slice(seen.findIndex(n => /^attack/.test(n))); assert.ok(fight.length >= 4 && fight.every(n => /^attack/.test(n)), seen.join(' ')); }
});
test('the claw light starts once per swing, before the hit, and not when the wind-up is cancelled first', () => {
  const { kit, d, run } = setup(), leads = []; kit.onAttackSwing = (c, lead) => leads.push(lead); kit.orderAttack(d[0]); run(1); assert.equal(leads.length, 1); near(leads[0], 0.12, 0.02, 'lead');
  run(0.55); kit.orderMove({ x: 0, z: 300 }); run(0.5); assert.equal(leads.length, 1);
});
test('heavy attack is mixed in but never twice in a row, and never opens', () => {
  const { kit, d, run, of } = setup({ random: () => 0.1 }); kit.addStacks = () => {}; d[0].maxHp = d[0].hp = 1e6; kit.orderAttack(d[0]); run(9);
  assert.deepEqual(of('attackStart').slice(0, 5).map(e => e.clip), ['attack1', 'attack3', 'attack2', 'attack3', 'attack1']);
});
test('fourth hit takes flight for 4 s; flying attacks are faster and add magic damage', () => {
  const { kit, d, run, of } = setup(); d[0].maxHp = d[0].hp = 1e6; kit.orderAttack(d[0]); run(11);
  const start = of('flightStart')[0], end = of('flightEnd')[0], hits = of('attackHit');
  near(start.t - hits[3].t, 0.01, 0.02, 'flight after 4th hit'); near(end.t - start.t, 4, 0.25, 'flight length');
  const air = of('attackStart').filter(e => e.t > start.t && e.t < end.t); assert.ok(air.length >= 3);
  for (let i = 1; i < air.length; i++) near(air[i].t - air[i - 1].t, 0.919, 0.02, 'air interval');
  assert.ok(of('damage').some(e => e.type === 'damage' && e.label === 'Flying'));
});
test('move during the windup cancels the attack; move after the hit is free and keeps the timer', () => {
  const { w, kit, d, run, of } = setup(); kit.orderAttack(d[0]); run(0.15); kit.orderMove({ x: 0, z: 400 }); run(0.5);
  assert.equal(of('attackHit').length, 0); assert.equal(d[0].hp, 1000);
  kit.orderAttack(d[0]); while (!of('attackHit').length) run(1 / 60);
  const z = kit.pos.z, first = of('attackStart').at(-1).t; kit.orderMove({ x: 0, z: 400 }); w.advance(1 / 60); near(kit.pos.z - z, 5.75, 0.05, 'moves on the next frame');
  run(0.3); kit.orderAttack(d[0]); run(1.4); near(of('attackStart').at(-1).t - first, 1.47, 0.03, 'stutter-step interval');
});
test('one left click queues exactly one swing', () => { const { kit, d, run, of } = setup(); kit.orderSwing(d[0].pos); run(0.6); kit.orderSwing(d[0].pos); run(0.1); kit.orderSwing(d[0].pos); run(4); assert.equal(of('attackHit').length, 2); });

test('movement is full speed on the first frame and arrives', () => {
  const { w, kit, run } = setup({ dummies: [] }); kit.orderMove({ x: 300, z: 0 }); w.advance(1 / 60); near(kit.pos.x, 5.75, 0.01); run(1); near(dist(kit.pos, { x: 300, z: 0 }), 0, 4); assert.equal(kit.moving, false);
});
test('walks around a wall instead of sticking to it', () => { const { kit, run, w } = setup({ dummies: [], at: { x: 600, z: 350 } }); kit.orderMove({ x: 600, z: 700 }); run(6); near(dist(kit.pos, { x: 600, z: 700 }), 0, 5); assert.ok(w.arena.isOpen(kit.pos, 44)); });

test('Q pins the first enemy touched for full damage; the wings hurt and slow the others', () => {
  const { kit, d, run, of } = setup({ dummies: [{ x: 0, z: -300 }, { x: 120, z: -300 }, { x: 0, z: -700 }] }); kit.cursor = { x: 0, z: -900 }; const t = kit.now; kit.press('Q'); run(0.3);
  near(kit.pos.z, -210, 0.5, 'stops at the first enemy'); const [pin, wing] = of('damage'); assert.equal(of('damage').length, 2); assert.equal(pin.target, 'D0'); near(pin.dealt, 118 / 1.4, 0.01); near(pin.t - t, 0.225, 0.03, 'impact'); assert.equal(wing.target, 'D1'); near(wing.dealt, 118 * 0.6 / 1.4, 0.01);
  assert.ok(d[0].rooted && !d[1].rooted); assert.equal(d[1].pace, 0.65); assert.equal(d[0].pace, 1); assert.equal(kit.stacks, 2); near(kit.cooldownLeft('Q'), 6.7, 0.05); run(0.5); assert.ok(!d[0].rooted); run(0.6); assert.equal(d[1].pace, 1);
});
test('Q without a pin: goes to the cursor, at most 250, wings still hit for one stack', () => {
  let s = setup({ dummies: [{ x: 150, z: -250 }] }); s.kit.cursor = { x: 0, z: -900 }; s.kit.press('Q'); s.run(0.6); near(s.kit.pos.z, -250, 0.5); assert.equal(s.of('root').length, 0); assert.equal(s.of('slow').length, 1); assert.equal(s.kit.stacks, 1);
  s = setup({ dummies: [] }); s.kit.cursor = { x: 0, z: -120 }; s.kit.press('Q'); s.run(0.6); near(s.kit.pos.z, -120, 0.5, 'short pounce'); assert.equal(s.kit.stacks, 0);
  s = setup({ dummies: [{ x: 0, z: 100 }] }); s.kit.cursor = { x: 0, z: -900 }; s.kit.press('Q'); s.run(0.3); assert.equal(s.of('root').length, 0, 'never pins someone behind');
});
test('flight earned by a pin starts after the pin is held', () => {
  const { kit, run, of } = setup(); kit.addStacks(2); kit.cursor = { x: 0, z: -100 }; kit.press('Q'); run(0.4); assert.equal(kit.flying, false); run(0.2); assert.ok(kit.flying); near(of('flightStart')[0].t - of('root')[0].t, 0.25, 0.03);
});
test('Q casts every time: idle, moving, in a windup, and buffered through a dive landing', () => {
  const { kit, d, run, of, w } = setup({ dummies: [{ x: 0, z: -100 }] }); w.options.noCooldowns = true; const casts = () => of('cast').filter(e => e.key === 'Q').length;
  kit.cursor = { x: 0, z: 300 }; kit.press('Q'); run(0.6); assert.equal(casts(), 1);
  kit.orderMove({ x: 0, z: 600 }); run(0.1); kit.press('Q'); run(0.6); assert.equal(casts(), 2);
  kit.orderSwing({ x: 0, z: 0 }); run(0.1); assert.equal(kit.atk.stage, 1); kit.press('Q'); run(0.6); assert.equal(casts(), 3);
  kit.press('W'); run(0.2); kit.press('Q'); run(0.55); assert.equal(kit.actionName, 'Q'); assert.equal(casts(), 4); kit.press('Q'); run(0.4); assert.equal(casts(), 5);
});
test('walls stop Mantle; Nosedive and R cross them and land on open ground', () => {
  const at = { x: 600, z: 610 }, up = { x: 600, z: 100 };
  let s = setup({ dummies: [], at }); s.kit.cursor = up; s.kit.press('Q'); s.run(0.5); assert.ok(s.kit.pos.z >= 599, `Q went to ${s.kit.pos.z}`);
  s = setup({ dummies: [], at }); s.kit.cursor = up; s.kit.press('W'); s.run(0.2); s.kit.press('Q'); s.run(1.2); near(s.kit.pos.z, 100, 1, 'Nosedive crosses');
  s = setup({ dummies: [], at }); s.kit.cursor = up; s.kit.press('R'); s.run(1); near(s.kit.pos.z, -140, 1, 'R crosses');
  s = setup({ dummies: [], at: { x: 600, z: 900 } }); s.kit.cursor = { x: 600, z: 500 }; s.kit.press('W'); s.run(0.2); s.kit.press('Q'); s.run(1.2); assert.ok(s.w.arena.isOpen(s.kit.pos, 44), 'never lands inside a wall');
});
test('W takes flight and nothing else; Q in the air is the Nosedive: up to 550, slam 122, 0.75 s knock-up, on the cooldown of Q', () => {
  const { kit, run, of } = setup({ dummies: [{ x: 0, z: -550 }] }); kit.cursor = { x: 0, z: -900 }; assert.equal(kit.ability('Q').name, 'Mantle'); kit.press('W'); run(0.3); assert.ok(kit.flying); assert.equal(kit.ability('Q').name, 'Nosedive'); assert.equal(kit.cooldownLeft('Q'), 0);
  const t = kit.now; kit.press('Q'); run(1); near(kit.pos.z, -550, 1); near(of('damage')[0].dealt, 122 / 1.4, 0.01); near(of('damage')[0].t - t, 0.32 + 550 / 1500, 0.03, 'dive time'); assert.equal(of('knockup')[0].s, 0.75); assert.equal(of('root').length, 0);
  near(kit.cooldownLeft('Q'), 6, 0.05); kit.press('Q'); kit.press('W'); run(0.5); assert.equal(of('cast').length, 2, 'one dive, and W has no second cast');
});
test('Updraft: after 0.2 s everyone within 260 takes 64 magic and is pushed 200 away; others are left alone', () => {
  const { kit, d, run, of } = setup({ dummies: [{ x: 0, z: -100 }, { x: 200, z: 0 }, { x: 0, z: 300 }] }), t = kit.now; kit.press('W'); run(0.15); assert.equal(of('push').length, 0); run(0.4);
  assert.equal(of('push').length, 2); near(of('push')[0].t - t, 0.2, 0.03); near(of('damage')[0].dealt, 64 / 1.32, 0.01); assert.equal(of('damage').length, 2); near(d[0].pos.z, -300, 1); near(d[1].pos.x, 400, 1); near(d[2].pos.z, 300, 0.01); assert.ok(kit.flying); near(dist(kit.pos, { x: 0, z: 0 }), 0, 0.01, 'Kit stays put');
});
test('Updraft has its own wingbeat, on the ground and in the air; the flight from attacks keeps the normal take-off', () => {
  const { kit, run, w } = setup({ dummies: [] }); w.options.noCooldowns = true; kit.press('W'); run(0.1); assert.equal(kit.clip.name, 'updraft'); run(1.6); assert.equal(kit.clip.name, 'fly'); kit.press('W'); run(0.1); assert.equal(kit.clip.name, 'updraft_air'); run(1.2); assert.equal(kit.clip.name, 'fly');
  const b = setup({ dummies: [] }); b.kit.addStacks(4); b.run(0.1); assert.equal(b.kit.clip.name, 'takeoff');
});
test('Updraft sounds: one beat on the push, then the dust with the shiver; a dive cuts the dust', () => {
  const listen = () => { const s = setup({ dummies: [] }), heard = []; let stopped = 0; s.w.options.noCooldowns = true; s.w.audio = { play: (key, lead = 0) => { heard.push([key, s.w.time + lead]); return { stop: () => stopped++ }; } }; return { ...s, heard, keys: () => heard.map(h => h[0]), stopped: () => stopped }; };
  const a = listen(), t = a.w.time; a.kit.press('W'); a.run(2); assert.deepEqual(a.keys(), ['updraft', 'dust']); near(a.heard[0][1] - t, 0.2, 0.02); near(a.heard[1][1] - t, 0.61, 0.04); assert.equal(a.stopped(), 0, 'the dust plays to its end');
  a.kit.press('W'); a.run(2); assert.deepEqual(a.keys(), ['updraft', 'dust', 'updraft', 'dust'], 'the same in the air');
  const b = listen(); b.kit.cursor = { x: 0, z: -400 }; b.kit.press('W'); b.run(0.3); b.kit.press('Q'); b.run(1); assert.ok(b.keys().includes('climb')); assert.ok(!b.keys().includes('dust'), 'dived before the shiver');
  const c = listen(); c.kit.cursor = { x: 0, z: -400 }; c.kit.press('W'); c.run(0.7); c.kit.press('Q'); c.run(1); assert.equal(c.keys().filter(k => k === 'dust').length, 1); assert.equal(c.stopped(), 1, 'dived during the shiver');
  assert.deepEqual([...a.keys(), ...c.keys()].filter(k => !kitDef.sfx[k]), []);
});
test('Updraft: walls stop the push, and pushed dummies walk back to their place', () => {
  const { kit, d, run, w } = setup({ at: { x: 600, z: 780 }, dummies: [{ x: 600, z: 660 }] }); w.options.noCooldowns = true; kit.press('W'); run(0.6); assert.ok(w.arena.isOpen(d[0].pos, 44), 'not inside the wall'); assert.ok(d[0].pos.z > 595 && d[0].pos.z < 610, `went to ${d[0].pos.z}`); run(6); near(d[0].pos.z, 660, 0.01, 'back');
});
test('Moth Dust: falls where Kit took off and along the flight, slows by 35 % while inside and 0.6 s after, gone 3 s later', () => {
  const { kit, d, run, of } = setup({ dummies: [{ x: 0, z: -600 }] }); kit.press('W'); run(0.3); assert.equal(kit.dust.length, 1); assert.equal(kit.dust[0].r, 260); assert.equal(d[0].pace, 1);
  kit.orderMove({ x: 0, z: -1100 }); run(1.9); assert.ok(kit.dust.length >= 6, `${kit.dust.length} patches`); near(d[0].pace, 0.65, 1e-6); assert.equal(of('dusted').length, 1, 'one slow, not one per frame'); kit.stop(); run(6); assert.equal(kit.dust.length, 0); assert.equal(d[0].pace, 1);
});
test('Moth Dust: only the flight from W sheds it, not the one from attacks', () => {
  const { kit, run } = setup({ dummies: [] }); kit.addStacks(4); run(0.3); assert.ok(kit.flying); kit.orderMove({ x: 0, z: -600 }); run(1.2); assert.equal(kit.dust.length, 0);
});
test('R leaves Moth Dust along its whole line, on the recast too', () => {
  const { kit, d, run, of } = setup({ dummies: [{ x: 60, z: -400 }] }); kit.cursor = { x: 0, z: -900 }; kit.press('R'); run(0.9); const n = kit.dust.length; assert.ok(n >= 10 && n <= 12, `${n} patches`); for (let z = 0; z >= -750; z -= 25) assert.ok(kit.dust.some(f => dist(f.pos, { x: 0, z }) <= f.r), `gap at ${z}`);
  assert.equal(d[0].pace, 0.65); kit.orderMove({ x: 300, z: -750 }); run(0.5); assert.equal(kit.dust.length, n, 'only the dash sheds it'); kit.cursor = { x: kit.pos.x, z: 900 }; kit.press('R'); run(0.7); assert.ok(kit.dust.length > n + 7);
});
test('W then Q at once: the wingbeat still goes off, then Kit dives', () => {
  const { kit, run, of } = setup({ dummies: [{ x: 0, z: -100 }] }); kit.cursor = { x: 0, z: -330 }; kit.press('W'); run(0.05); kit.press('Q'); run(1.2); assert.equal(of('push').length, 1); assert.equal(of('knockup').length, 1); near(kit.pos.z, -330, 1);
});
test('Mantle and Nosedive share one cooldown', () => {
  const { kit, run, of } = setup({ dummies: [] }); kit.cursor = { x: 0, z: -900 }; kit.press('Q'); run(0.6); kit.press('W'); run(0.5); kit.press('Q'); run(0.5); assert.equal(of('cast').filter(e => e.key === 'Q').length, 1);
});
test('R resets Q once: at once if it is on cooldown, else after the first Nosedive; the recast gives no more', () => {
  const casts = s => s.of('cast').filter(e => e.key === 'Q').length, dives = (s, n) => { for (let i = 0; i < n; i++) { s.kit.press('Q'); s.run(1); } };
  let s = setup({ dummies: [] }); s.kit.cursor = { x: 0, z: -900 }; s.kit.press('Q'); s.run(0.6); s.kit.press('R'); s.run(0.9); assert.equal(s.kit.cooldownLeft('Q'), 0); assert.equal(s.kit.qReset, false); dives(s, 3); assert.equal(casts(s), 2, 'Mantle, R, one Nosedive');
  s = setup({ dummies: [] }); s.kit.cursor = { x: 0, z: -900 }; s.kit.press('R'); s.run(0.9); assert.equal(s.kit.qReset, true); dives(s, 1); assert.equal(s.kit.cooldownLeft('Q'), 0); s.kit.press('R'); s.run(0.6); assert.equal(s.kit.qReset, false, 'recast'); dives(s, 2); assert.equal(casts(s), 2, 'two Nosedives');
  s = setup({ dummies: [] }); s.kit.cursor = { x: 0, z: -900 }; s.kit.press('R'); s.run(8); assert.equal(s.kit.flying, false); assert.equal(s.kit.qReset, false, 'an unused reset ends with the flight');
});
test('R: brace, 750 dash, 210 damage once, stun, flight and one recast', () => {
  const { kit, d, run, of } = setup({ dummies: [{ x: 60, z: -400 }] }); kit.cursor = { x: 0, z: -900 }; const t = kit.now; kit.press('R'); run(0.9);
  near(kit.pos.z, -750, 1); assert.equal(of('damage').length, 1); near(of('damage')[0].dealt, 210 / 1.4, 0.01); assert.equal(of('stun').length, 1); assert.ok(kit.flying);
  assert.ok(of('damage')[0].t - t > 0.3); kit.cursor = { x: 0, z: 900 }; kit.press('R'); run(0.6); near(kit.pos.z, 0, 1, 'recast'); kit.press('R'); run(0.6); near(kit.pos.z, 0, 1, 'no third dash');
});
test('E throws five feathers: full damage once per enemy, a fifth for each extra one, then they stay 6 s', () => {
  let s = setup({ dummies: [{ x: 0, z: -100 }] }); s.kit.cursor = { x: 0, z: -900 }; s.kit.press('E'); s.run(0.05); near(s.kit.resource, 150.5, 1); near(s.kit.cooldownLeft('E'), 4.95, 0.05); s.run(0.6);
  const hits = s.of('damage'); assert.equal(hits.length, 5, 'point blank takes all five'); near(hits[0].dealt, 88 / 1.32, 0.01); for (const h of hits.slice(1)) near(h.dealt, 88 * 0.2 / 1.32, 0.01);
  assert.equal(s.of('featherLands').length, 5); for (const f of s.kit.feathers) near(dist(f.pos, { x: 0, z: 0 }), 520, 1); s.run(5.3); assert.equal(s.kit.feathers.length, 5); s.run(0.6); assert.equal(s.kit.feathers.length, 0, 'fade'); assert.equal(s.of('collect').length, 0);
  s = setup({ dummies: [{ x: 0, z: -400 }, { x: 0, z: -500 }] }); s.kit.cursor = { x: 0, z: -900 }; s.kit.press('E'); s.run(0.6); assert.ok(s.of('damage').filter(e => e.target === 'D1').length <= 2, 'the middle feather stops hurting after its first enemy');
});
test('E on the move: walking never stops, but Kit faces the throw for 0.3 s before turning', () => {
  const { w, kit, run } = setup({ dummies: [] }); kit.orderMove({ x: 600, z: 0 }); run(0.3); const x = kit.pos.x; kit.cursor = { x: kit.pos.x, z: -900 }; kit.press('E'); run(0.25); near(Math.abs(kit.yaw), Math.PI, 0.05, 'faces up-screen'); near(kit.pos.x - x, 0.25 * 345, 7, 'keeps walking'); run(0.2); near(kit.yaw, Math.PI / 2, 0.05, 'turns back');
});
test('collecting a feather gives 10 energy, 0.5 s off E and a 15.6 shield for 3 s; walking and R both collect', () => {
  const s = setup({ dummies: [] }), { kit, run, of } = s; kit.cursor = { x: 0, z: -900 }; kit.press('E'); run(0.6); kit.feathers = [kit.feathers[2]]; const cd = kit.cooldownLeft('E'), en = kit.resource, t = kit.now; kit.orderMove({ x: 0, z: -600 }); while (!of('collect').length) run(1 / 60);
  const dt = kit.now - t; near(dist(kit.pos, { x: 0, z: -520 }), 110, 6); near(kit.cooldownLeft('E'), cd - dt - 0.5, 0.02); near(kit.resource, en + dt * 10 + 10, 0.3); near(kit.shield, 15.6, 0.01); run(3.1); assert.equal(kit.shield, 0);
  const r = setup({ dummies: [] }); r.kit.cursor = { x: 0, z: -900 }; r.kit.press('E'); r.run(0.6); r.kit.press('R'); r.run(1); assert.ok(r.of('collect').length >= 1, 'R passes over the middle one');
});
test('the combo: E through an enemy, Mantle onto them, all five feathers come back', () => {
  const { kit, run, of } = setup({ dummies: [{ x: 0, z: -520 }] }); kit.cursor = { x: 0, z: -900 }; kit.press('E'); run(0.6); kit.pos.z = -250; kit.press('Q'); run(0.3); near(kit.pos.z, -430, 0.5); assert.equal(of('root').length, 1); assert.equal(of('collect').length, 5); near(kit.shield, 78, 0.01);
});
test('sounds: the slam lands on the hit, and feathers picked up together climb the scale one after another', () => {
  const { kit, run, w } = setup({ dummies: [{ x: 0, z: -520 }] }), heard = []; w.audio = { play: (key, lead = 0, rate = 1) => heard.push([key, w.time + lead, rate]) };
  kit.cursor = { x: 0, z: -900 }; kit.press('E'); run(0.8); kit.pos.z = -250; kit.press('Q'); const cast = w.time; run(1);
  near(heard.find(h => h[0] === 'slam')[1], cast + 0.225, 0.02, 'slam'); const up = heard.filter(h => h[0] === 'pickup'); assert.ok(up.length === 5, `${up.length} pickups`);
  for (let i = 1; i < up.length; i++) { assert.ok(up[i][2] > up[i - 1][2]); assert.ok(up[i][1] - up[i - 1][1] >= 0.089); }
  assert.deepEqual([...new Set(heard.map(h => h[0]))].filter(k => !kitDef.sfx[k]), []);
});
test('sounds: every move is heard on its moment', () => {
  const { kit, run, w } = setup({ dummies: [{ x: 0, z: -300 }] }), heard = []; w.audio = { play: (key, lead = 0) => heard.push([key, w.time + lead]) }; const at = key => heard.find(h => h[0] === key)?.[1];
  kit.cursor = { x: 0, z: -900 }; let cast = w.time; kit.press('R'); run(1.2); near(at('charge'), cast + 0.3, 0.02, 'charge'); near(at('r'), cast + 0.3, 0.04, 'dash'); assert.equal(heard.filter(h => h[0] === 'strike').length, 1); assert.ok(at('stop') > at('strike'));
  heard.length = 0; cast = w.time; kit.press('Q'); run(1.2); assert.ok(at('climb') && at('w') && at('crash')); near(at('w'), at('crash'), 0.04, 'the scream ends in the crash');
  run(9); assert.ok(at('land')); assert.deepEqual([...new Set(heard.map(h => h[0]))].filter(k => !kitDef.sfx[k]), []);
});
test('sounds: a swing comes before its hit, and the heavy attack has its own', () => {
  const { kit, d, run, w } = setup({ random: () => 0 }), heard = []; w.audio = { play: (key, lead = 0) => heard.push([key, w.time + lead]) }; kit.orderAttack(d[0]); run(3.4);
  assert.deepEqual(heard.filter(h => ['swing', 'attack', 'heavySwing', 'heavy'].includes(h[0])).slice(0, 4).map(h => h[0]), ['swing', 'attack', 'heavySwing', 'heavy']); assert.ok(heard[0][1] < heard[1][1]);
});
test('Mantle collects the feathers around it and the shields add up', () => {
  const { kit, run, of } = setup({ dummies: [] }); kit.cursor = { x: 0, z: -900 }; kit.press('E'); run(0.6); kit.feathers.forEach((f, i) => { f.pos = { x: (i - 2) * 70, z: -380 }; }); kit.press('Q'); run(0.3); assert.equal(of('collect').length, 5); near(kit.shield, 78, 0.01);
});
test('a shield is used up before health, the one ending first goes first', () => {
  const { kit, run } = setup({ dummies: [] }); kit.addShield(30, 3); kit.addShield(20, 1); kit.takeDamage(25); assert.equal(kit.hp, kit.maxHp); assert.equal(kit.shield, 25); run(1.1); assert.equal(kit.shield, 25); kit.takeDamage(40); assert.equal(kit.hp, kit.maxHp - 15); assert.equal(kit.shield, 0);
});
test('root stops walking, slow shortens the step', () => {
  const { w, kit, run } = setup({ dummies: [] }); kit.root(0.5); kit.orderMove({ x: 0, z: -900 }); run(0.4); assert.equal(kit.pos.z, 0); run(0.2); assert.ok(kit.pos.z < 0); kit.slow(0.35, 1); const z = kit.pos.z; w.advance(1 / 60); near(z - kit.pos.z, 5.75 * 0.65, 0.05);
});
test('feathers always land where Kit can walk, and never more than ten', () => {
  const { w, kit, run } = setup({ dummies: [], at: { x: 700, z: 0 } }); w.options.noCooldowns = true; for (const c of [{ x: 2000, z: 0 }, { x: 700, z: 900 }, { x: -900, z: -300 }]) { kit.cursor = c; kit.press('E'); run(0.7); for (const f of kit.feathers) assert.ok(w.arena.isOpen(f.pos, 44)); assert.ok(kit.feathers.filter(f => f.state === 'stuck').length <= 10); }
});
test('stop, attack-move, recall', () => {
  const { kit, d, run, of } = setup({ dummies: [{ x: 0, z: -700 }] }); kit.orderAttackMove({ x: 0, z: -900 }); run(3); assert.ok(of('attackHit').length >= 1); kit.stop(); run(2); assert.equal(kit.moving, false);
  kit.orderMove({ x: 300, z: 300 }); run(4); kit.recall(); run(4); kit.orderMove({ x: 0, z: 300 }); assert.equal(kit.recallEnds, 0); run(1.5); kit.recall(); run(8.2); near(dist(kit.pos, kit.home), 0, 0.1);
});
test('dummy dies, respawns after 5 s and heals up when left alone', () => { const { kit, d, run, w } = setup(); w.damage(kit, d[0], 5000); assert.equal(d[0].alive, false); run(5.2); assert.equal(d[0].hp, 1000); w.damage(kit, d[0], 700); run(8); assert.ok(d[0].hp > 990); });

test('every champion in the roster loads and survives five seconds of every key', async () => {
  for (const [id, entry] of Object.entries(CHAMPIONS)) {
    const def = (await entry.load()).default, w = new World({ arena: new Arena(lane) }), c = w.add(new def.Class(def, lane.spawn)); w.add(new Dummy({ name: 'D', pos: { x: 0, z: 0 } })); w.options.noCooldowns = true;
    for (let i = 0; i < 300; i++) { if (i % 7 === 0) c.press('QWER'[i / 7 % 4]); if (i % 31 === 0) c.orderMove({ x: Math.sin(i) * 700, z: Math.cos(i) * 700 }); if (i % 47 === 0) c.orderAttack(w.units[1]); w.advance(1 / 60); assert.ok(Number.isFinite(c.pos.x + c.pos.z + c.yaw + c.hover), id); assert.ok(w.arena.isOpen(c.pos, 40) || c.action, `${id} in a wall`); }
  }
});

test('a run ends in a skid, a short step does not; flying has its own clip for moving and for hovering', () => {
  const { kit, run } = setup({ dummies: [], at: { x: 0, z: 0 } }), seen = c => { const l = []; for (let i = 0; i < c * 60; i++) { run(1 / 60); if (l.at(-1) !== kit.clip.name) l.push(kit.clip.name); } return l; };
  run(2); kit.orderMove({ x: 300, z: 0 }); assert.deepEqual(seen(2.5), ['walk', 'halt', 'idle']);
  kit.orderMove({ x: 330, z: 0 }); assert.ok(!seen(1).includes('halt'));
  kit.fly(4, 'test'); run(1.4); assert.equal(kit.clip.name, 'fly'); kit.orderMove({ x: 0, z: 0 }); run(0.3); assert.equal(kit.clip.name, 'fly_move');
});
test('Kit leans into turns, further when flying, and stands straight again; the look never delays the aim', () => {
  const { kit, run } = setup({ dummies: [], at: { x: 0, z: 0 } }), peak = (s, k = 'lean') => { let m = 0; for (let i = 0; i < s * 60; i++) { run(1 / 60); if (Math.abs(kit[k]) > Math.abs(m)) m = kit[k]; } return m; };
  run(2); kit.orderMove({ x: 600, z: 0 }); run(1.2); assert.ok(Math.abs(kit.lean) < 0.02); kit.orderMove({ x: kit.pos.x, z: 400 }); const a = peak(0.8); kit.orderMove({ x: 600, z: 400 }); const b = peak(1);
  assert.ok(Math.abs(a) > 0.1 && Math.abs(a) < 0.27 && a * b < 0, `lean ${a} ${b}`); kit.stop(); run(1); assert.ok(Math.abs(kit.lean) < 0.01 && Math.abs(kit.bend) < 0.01);
  kit.fly(4, 'test'); run(1.3); kit.orderMove({ x: 0, z: kit.pos.z }); run(0.9); kit.orderMove({ x: kit.pos.x, z: 0 }); assert.ok(Math.abs(peak(0.8)) > Math.abs(a));
});
test('a turn is smooth: no kink in the drawn heading, no overshoot, the same at 30 and 144 fps', () => {
  const turn = fps => { const { kit, run } = setup({ dummies: [], at: { x: 0, z: 0 }, fps }); kit.orderMove({ x: 600, z: 0 }); run(1.2); kit.orderMove({ x: kit.pos.x, z: 500 }); const y = []; for (let i = 0; i < 0.6 * fps; i++) { run(1 / fps); y.push(kit.viewYaw); } return { y, kit }; };
  const a = turn(60).y, step = a.map((v, i) => i ? Math.abs(v - a[i - 1]) : 0), kink = Math.max(...step.map((v, i) => i ? Math.abs(v - step[i - 1]) : 0)); assert.ok(kink < 0.06, `kink ${kink}`); const end = turn(60).kit.yaw; assert.ok(a.every(v => v > end - 0.02), 'overshoot'); near(a.at(-1), end, 0.02);
  near(turn(30).y.at(-1), turn(144).y.at(-1), 0.02);
});
test('attacks and spells turn the drawn body at once', () => { const { kit, d, run } = setup({ dummies: [{ x: 100, z: 0 }] }); kit.orderAttack(d[0]); run(0.15); near(kit.viewYaw, Math.PI / 2, 0.1); });

// ---- the Sunken Garden ----
const inGarden = (at, dummies = []) => { const w = new World({ arena: new Arena(garden), random: () => 0.9 }), kit = w.add(new kitDef.Class(kitDef, at)), d = dummies.map(p => w.add(new Dummy({ name: 'D', pos: p }))); w.options.noCooldowns = true; const run = s => { for (let i = 0; i < Math.round(s * 60); i++) w.advance(1 / 60); }; run(0.1); return { w, kit, d, run, a: w.arena }; };
test('garden: spawn, dummies, river pool and jungle nook are open; cliffs, towers and columns are not', () => {
  const a = new Arena(garden); for (const p of [garden.spawn, ...garden.dummies, { x: 700, z: -100 }, { x: 1180, z: -600 }, { x: 1270, z: 890 }, { x: 0, z: 2300 }, { x: 0, z: -2300 }]) assert.ok(a.isOpen(p, 45), JSON.stringify(p));
  for (const p of [{ x: -1000, z: 0 }, { x: 1300, z: 300 }, { x: 1230, z: -1050 }, { x: 0, z: -1950 }, garden.props[0]]) assert.ok(!a.isOpen(p, 45), JSON.stringify(p));
});
test('garden: Kit can walk everywhere from the spawn, never through a wall', () => {
  for (const to of [{ x: 0, z: -2350 }, { x: 0, z: 2350 }, { x: 1200, z: -780 }, { x: 1270, z: 890 }, { x: 1430, z: 780 }, { x: -700, z: -640 }]) { const { w, kit, run, a } = inGarden({ ...garden.spawn }); kit.orderMove(to); let worst = 0; for (let i = 0; i < 1300; i++) { w.advance(1 / 60); worst = Math.max(worst, a.wallAt(kit.pos.x, kit.pos.z) + 45); } assert.ok(dist(kit.pos, to) < 20, `${JSON.stringify(to)} ended at ${JSON.stringify(kit.pos)}`); assert.ok(worst < 2, `inside a wall by ${worst}`); }
});
test('garden: pressing against any wall slides along it and never gets stuck in it', () => {
  const a = new Arena(garden); let n = 0; for (let z = -2600; z <= 2600; z += 40) for (const x of [-960, -900, -840, 840, 900, 960]) { const q = a.pushOut({ x, z }, 45); assert.ok(a.wallAt(q.x, q.z) + 45 < 1.5, `${x} ${z}`); n++; } assert.ok(n > 700);
});
test('garden: a cliff stops Mantle, and R crosses from the river pool into the jungle nook', () => {
  const m = inGarden({ x: -780, z: 200 }); m.kit.cursor = { x: -1400, z: 200 }; m.kit.press('Q'); m.run(1); assert.ok(m.a.wallAt(m.kit.pos.x, m.kit.pos.z) + 45 < 7);
  const r = inGarden({ x: 1100, z: -30 }); r.kit.cursor = { x: 1230, z: 900 }; r.kit.press('R'); r.run(1.5); assert.ok(r.kit.pos.z > 500, JSON.stringify(r.kit.pos)); assert.ok(r.a.isOpen(r.kit.pos, 44));
});
test('garden: Updraft pushes a dummy up to the cliff, not into it', () => { const { kit, d, run, a } = inGarden({ x: -700, z: 330 }, [{ x: -790, z: 330 }]); kit.press('W'); run(1); assert.ok(a.wallAt(d[0].pos.x, d[0].pos.z) + d[0].radius < 8, JSON.stringify(d[0].pos)); });

// ---- minions, towers, brush ----
const inLane = (at = garden.base, { waves = true } = {}) => { const w = new World({ arena: new Arena(garden), random: () => 0.9 }), lane = new Lane(w, garden), kit = w.add(new kitDef.Class(kitDef, at)); kit.home = { ...garden.base }; if (!waves) lane.nextWave = Infinity; const run = s => { for (let i = 0; i < Math.round(s * 60); i++) w.advance(1 / 60); }; run(0.1); return { w, lane, kit, run, blue: lane.towers.find(t => t.team === 'blue'), red: lane.towers.find(t => t.team === 'red'), put: (kind, team, pos, route = [{ x: pos.x, z: team === 'blue' ? -2600 : 2600 }]) => w.add(new Minion(kind, team, pos, route, 1)) }; };
const minions = (w, team) => w.units.filter(u => u.isMinion && u.alive && (!team || u.team === team));
test('lane: waves of six come every 30 s, every third brings a siege minion, and they meet in the middle', () => {
  const { w, lane, run } = inLane(); run(6); assert.deepEqual(['blue', 'red'].map(t => minions(w, t).map(m => m.kind).sort().join()), Array(2).fill('caster,caster,caster,melee,melee,melee'));
  run(9); const hurt = w.units.filter(u => u.isMinion && u.hp < u.maxHp); assert.ok(hurt.length >= 2); for (const m of hurt) assert.ok(Math.abs(m.pos.z) < 700, `${m.name} at ${m.pos.z}`);
  run(57); assert.equal(lane.wave, 3); assert.equal(minions(w).filter(m => m.kind === 'siege').length, 2);
});
test('lane: five minutes without Kit stay even, nobody gets stuck, in a wall or lost', () => {
  const { w, lane, run } = inLane(); for (let i = 0; i < 60; i++) { run(5); assert.ok(minions(w).length <= 32, `${minions(w).length} minions`); for (const m of minions(w)) { assert.ok(w.arena.wallAt(m.pos.x, m.pos.z) + m.radius * 0.9 < 3, `${m.name} in a wall`); assert.ok(w.time - m.bornAt < 150, `${m.name} is ${w.time - m.bornAt} s old at ${JSON.stringify(m.pos)}`); } }
  for (const t of lane.towers) assert.ok(t.alive && t.hp > t.maxHp * 0.3, `${t.name} ${t.hp}`);
});
test('tower: shoots minions before Kit, warms up on Kit, and stops when Kit leaves', () => {
  const { w, kit, run, red, put } = inLane({ x: 0, z: 0 }, { waves: false }), m = put('melee', 'blue', { x: 250, z: -1500 }); Object.assign(kit.pos, { x: 0, z: -1400 }); m.stun(99); run(0.6); assert.equal(red.target, m);
  run(3); assert.ok(!m.alive); kit.hp = kit.maxHp; run(3.2); const shots = w.events.filter(e => e.type === 'damage' && e.target === 'Kit').map(e => e.dealt); assert.ok(shots.length >= 2); near(shots[0], 152 * 100 / 136, 0.1, 'first'); near(shots[1] / shots[0], 1.4, 0.01, 'second');
  Object.assign(kit.pos, { x: 0, z: -500 }); run(1.5); assert.equal(red.target, null);
});
test('tower: spells do nothing to it, claws do; it falls and stands again', () => {
  const { w, kit, run, red } = inLane({ x: 0, z: -1650 }, { waves: false }); kit.takeDamage = () => {}; w.options.noCooldowns = true; kit.cursor = { x: 0, z: -1950 }; kit.press('E'); run(1); kit.press('W'); run(1.5); assert.equal(red.hp, red.maxHp);
  kit.orderAttack(red); run(3); assert.ok(red.hp < red.maxHp - 80); red.hp = 1; run(3); assert.ok(!red.alive); assert.ok(w.events.some(e => e.type === 'note')); run(RULES.tower.rebuild + 1); assert.ok(red.alive && red.hp === red.maxHp);
});
test('brush: hides Kit from minions and towers until Kit strikes or they step in', () => {
  const { w, kit, run, put } = inLane({ x: -690, z: 760 }, { waves: false }), m = put('caster', 'red', { x: -330, z: 760 }, [{ x: -330, z: 2000 }]); m.s = { ...m.s, speed: 0 }; run(1); assert.equal(m.target, null); assert.ok(!w.visible(kit, 'red'));
  w.damage(kit, m, 1); assert.ok(w.visible(kit, 'red')); run(0.5); assert.equal(m.target, kit); kit.orderMove({ x: -690, z: 760 }); run(3); assert.equal(m.target, null); put('melee', 'red', { x: -690, z: 900 }); run(0.3); assert.ok(w.visible(kit, 'red'));
  const hid = put('melee', 'red', { x: 690, z: 440 }); hid.stun(99); run(0.2); assert.ok(!w.targets(kit).includes(hid));
});
test('Kit can die in any state, comes back at the base after 6 s with everything, and heals there', () => {
  const { w, kit, run } = inLane({ x: 0, z: 300 }, { waves: false }); w.options.noCooldowns = true; kit.cursor = { x: 0, z: -200 };
  for (const [key, t] of [['Q', 0.1], ['W', 0.5], ['R', 0.4], ['E', 0.1], ['Q', 0.5]]) { kit.press(key); run(t); w.damage(null, kit, 1e5, 'true'); assert.ok(!kit.alive); const at = { ...kit.pos }; kit.press('Q'); kit.orderMove({ x: 0, z: 0 }); run(3); assert.deepEqual({ ...kit.pos }, at); run(3.2); assert.ok(kit.alive && !kit.flying && !kit.action && kit.hp === kit.maxHp, key); assert.ok(dist(kit.pos, garden.base) < 1); run(1); Object.assign(kit.pos, { x: 0, z: 300 }); }
  Object.assign(kit.pos, garden.base); kit.hp = 100; run(3); assert.ok(kit.hp > 300);
});
test('last hits by Kit are counted, others are not', () => { const { w, lane, kit, put } = inLane({ x: 0, z: 0 }, { waves: false }), a = put('melee', 'red', { x: 100, z: 0 }), b = put('melee', 'red', { x: 200, z: 0 }), c = put('melee', 'blue', { x: 300, z: 0 }); w.damage(kit, a, 1e4); w.damage(c, b, 1e4); assert.equal(lane.slain, 1); });
test('Kit walks round enemy minions, through own ones, and reaches the caster behind the front', () => {
  const { w, kit, run } = inLane({ x: 0, z: 420 }); kit.takeDamage = () => {}; Object.assign(kit.pos, { x: 800, z: 1400 }); run(14); Object.assign(kit.pos, { x: 0, z: 420 }); const c = minions(w, 'red').find(m => m.kind === 'caster'); kit.orderAttack(c); let t = 0; while (c.hp === c.maxHp && t < 6) { run(0.1); t += 0.1; } assert.ok(t < 4.5, `took ${t} s, Kit at ${JSON.stringify(kit.pos)}`);
});
test('an order onto the spot where Kit stands is harmless', () => { const { kit, run } = inLane({ x: 0, z: 420 }, { waves: false }); kit.orderMove({ ...kit.pos }); kit.orderAttackMove({ x: kit.pos.x + 1e-9, z: kit.pos.z }); run(0.2); });

// ---- lane sounds ----
const inEar = (l, busy = () => false) => { const heard = [], sound = new LaneSound({ play: (key, lead, rate, place) => heard.push({ key, t: l.w.time + lead, rate, ...place }), busy }); l.w.fx = new Proxy({}, { get: (_, k) => k === 'laneHit' ? (kind, t) => sound.hit(kind, t) : k === 'towerDown' ? u => sound.towerDown(u) : () => {} }); const run = s => { for (let i = 0; i < Math.round(s * 60); i++) { l.w.advance(1 / 60); sound.update(l.w, l.kit); } }; run(0.02); return { heard, run, of: key => heard.filter(h => h.key === key) }; };
test('lane sounds: every sound has its files', () => { for (const [key, s] of Object.entries(LANE_SFX)) for (const [file] of s.takes) assert.ok(existsSync(new URL(`../public/lane/sfx/${file}`, import.meta.url)), `${key}: ${file}`); for (const key of Object.keys(GAP)) assert.ok(LANE_SFX[key], key); });
test('lane sounds: a clash plays hammers, monks and breaking stone, and equal ones keep their distance', () => {
  const l = inLane({ x: -260, z: 330 }); l.kit.takeDamage = () => {}; const { heard, run, of } = inEar(l); run(80);
  for (const key of ['hammer.hit', 'monk.cast', 'monk.hit', 'turtle.fire', 'turtle.hit', 'crumble.small']) assert.ok(of(key).length > 3, `${key}: ${of(key).length}`);
  for (const [key, gap] of Object.entries(GAP)) of(key).forEach((h, i, a) => assert.ok(!i || h.t - a[i - 1].t >= gap - 1e-6, `${key} after ${h.t - a[i - 1]?.t} s`));
  for (const h of heard) assert.ok(LANE_SFX[h.key] && h.db <= 3 && Math.abs(h.pan) <= 0.8 && Math.abs(h.rate - 1) <= 0.05 + 1e-9, JSON.stringify(h));
});
test('lane sounds: a last hit has its own crack, the turtle a bigger break, each once', () => {
  const l = inLane({ x: 0, z: 0 }, { waves: false }), { run, of } = inEar(l), a = l.put('melee', 'red', { x: 100, z: 0 }), b = l.put('melee', 'red', { x: -100, z: 0 }), c = l.put('siege', 'red', { x: 0, z: 200 }), d = l.put('melee', 'blue', { x: 0, z: -900 });
  l.w.damage(l.kit, a, 1e4); run(0.5); assert.deepEqual([of('crumble.last').length, of('crumble.small').length], [1, 0]); assert.ok(of('crumble.last')[0].pan > 0); l.w.damage(d, b, 1e4); run(0.5); assert.deepEqual([of('crumble.last').length, of('crumble.small').length], [1, 1]); l.w.damage(l.kit, c, 1e4); run(0.5); assert.deepEqual([of('crumble.last').length, of('crumble.big').length], [2, 1]);
});
test('lane sounds: the tower warns once when it picks Kit, before the shot, then hits; the fall is heard', () => {
  const l = inLane({ x: 0, z: 0 }, { waves: false }), { run, of } = inEar(l); l.kit.takeDamage = () => {}; Object.assign(l.kit.pos, { x: 0, z: -1400 }); run(3); assert.equal(of('tower.lock').length, 1); assert.equal(of('tower.lock')[0].db, 3); assert.ok(of('tower.shot').length >= 2 && of('tower.hit').length >= 1); assert.ok(of('tower.lock')[0].t < of('tower.shot')[0].t && of('tower.shot')[0].t < of('tower.hit')[0].t);
  Object.assign(l.kit.pos, { x: 0, z: -300 }); run(1); Object.assign(l.kit.pos, { x: 0, z: -1400 }); run(1); assert.equal(of('tower.lock').length, 2); l.w.damage(l.kit, l.red, 1e6, 'true'); run(1); assert.equal(of('tower.fall').length, 1);
});
test('lane sounds: far away is silent, half far is quieter, and minions step back for Kit but the tower does not', () => {
  const level = (z, busy) => { const l = inLane({ x: 0, z }, { waves: false }), { run, heard } = inEar(l, () => busy), m = l.put('melee', 'red', { x: 0, z: 1900 }); m.stun(99); l.w.damage(null, m, 1e4); run(0.1); return heard[0]?.db; };
  assert.equal(level(-600, false), undefined); near(level(1800, false), 0, 0.01); near(level(850, false), -10, 0.2); near(level(1800, true), -5, 0.01);
  const l = inLane({ x: 0, z: 0 }, { waves: false }), { run, of } = inEar(l, () => true); Object.assign(l.kit.pos, { x: 0, z: -1400 }); run(0.5); assert.equal(of('tower.lock')[0].db, 3);
});
