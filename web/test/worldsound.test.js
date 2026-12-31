// Which world sound plays when. Nothing is heard here: a stand-in for the player writes down what it is asked to play. Run: npm test
import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { World } from '../src/engine/world.js';
import { Arena } from '../src/engine/arena.js';
import { Lane, Minion } from '../src/engine/lane.js';
import { MATCH, Match } from '../src/engine/match.js';
import garden from '../src/maps/garden.js';
import kitDef from '../src/champions/kit/index.js';
import guardDef from '../src/champions/guardian/index.js';
import hadalDef from '../src/champions/hadal/index.js';
import { LOW, WORLD_SFX, WorldSound, foeSounds } from '../src/view/worldsound.js';

const arena = new Arena(garden);
function listen({ match = true, unlocked = true, gait, foeDef = guardDef } = {}) {
  const w = new World({ arena, random: () => 0.5 }), lane = new Lane(w, garden, { rebuild: false }), heard = [], stopped = [], audio = { on: unlocked, play(key, lead, rate, place) { if (!this.on) return undefined; heard.push({ key, lead, ...place, t: w.time }); return { stop: () => stopped.push(key) }; }, loop() { return undefined; } };
  const add = (def, team, home) => { const c = w.add(new def.Class(def, home, team)); c.home = { ...home }; return c; }, kit = add(kitDef, 'blue', garden.base), foe = add(foeDef, 'red', garden.foeBase); if (match) new Match(w, lane, [kit, foe]); else lane.nextWave = Infinity;
  const sound = new WorldSound(audio, { gait, random: () => 0.5 }); w.fx = new Proxy({}, { get: (_, k) => k === 'voice' ? (...a) => sound.voice(...a) : () => {} });
  const run = s => { for (let i = 0; i < Math.round(s * 60); i++) { w.advance(1 / 60); sound.update(w, kit); } }, of = k => heard.filter(h => h.key === k); return { w, lane, kit, foe, sound, audio, heard, stopped, run, of };
}
test('world sounds: every sound has its files', () => { for (const [set, dir] of [[WORLD_SFX, 'world/sfx/'], [guardDef.sfx, 'champions/guardian/sfx/']]) for (const [k, s] of Object.entries(set)) { assert.ok(s.takes.length && s.db < 0, k); for (const [f] of s.takes) assert.ok(existsSync(new URL(`../public/${dir}${f}`, import.meta.url)), f); } });
test('world sounds: the big call once per match, then a horn only for the waves with a siege minion, and not on top of another horn', () => {
  const a = listen(); a.run(MATCH.firstWave + 152); assert.equal(a.of('begin').length, 1); assert.ok(a.of('begin')[0].t < 1); assert.equal(a.lane.wave, 6); assert.deepEqual(a.of('horn').map(h => Math.round((h.t - MATCH.firstWave) / 30)), [2, 5]);
  const b = listen({ unlocked: false }); b.run(8); b.audio.on = true; b.run(MATCH.firstWave - 8 + 32); assert.equal(b.of('begin').length, 1, 'first click after the start: the first wave gets the big call'); assert.equal(b.of('horn').length, 0);
  const c = listen(); c.run(MATCH.firstWave + 55); c.w.damage(c.kit, c.foe, 1e6, 'true'); c.run(8); assert.equal(c.lane.wave, 3); assert.equal(c.of('slain').length, 1); assert.equal(c.of('horn').length, 0);
});
test('world sounds: gold, level, kill, tower and the end each sound once, and an unpaid kill does not', () => {
  const { w, lane, kit, foe, run, of } = listen(); run(1); const m = w.add(new Minion('melee', 'red', { ...kit.pos }, [{ ...kit.pos }], 1)); w.damage(kit, m, 1e6, 'true'); run(0.2); assert.equal(of('gold').length, 1); const n = w.add(new Minion('melee', 'red', { ...kit.pos }, [{ ...kit.pos }], 1)); w.damage(null, n, 1e6, 'true'); run(0.2); assert.equal(of('gold').length, 1);
  w.match.pay(kit, 0, MATCH.step(3)); run(0.2); assert.equal(of('level').length, 1); w.damage(kit, foe, 1e6, 'true'); run(0.2); assert.equal(of('slain').length, 1);
  w.damage(foe, lane.of('blue')[0], 1e6, 'true'); run(0.2); assert.equal(of('tower.lost').length, 1); for (const s of lane.of('red')) { w.damage(kit, s, 1e6, 'true'); run(0.2); } assert.equal(of('tower.won').length, 2); assert.equal(of('victory').length, 1); assert.equal(of('defeat').length, 0); run(3); assert.equal(of('victory').length, 1);
});
test('world sounds: an ability tells when it is back, the heart beats only when nearly dead', () => {
  const { w, kit, run, of } = listen(); run(0.5); kit.press('W'); run(1); assert.equal(of('ready').length, 0); run(kit.cooldownLeft('W') + 0.2); assert.equal(of('ready').length, 1);
  kit.hp = kit.maxHp * 0.5; run(2); assert.equal(of('low').length, 0); Object.assign(kit.pos, { x: 0, z: 2150 }); kit.hp = kit.maxHp * 0.1; const t = w.time; run(3.3); const beats = of('low').length; assert.ok(beats >= 3 && beats <= 4, `${beats} beats`); for (const [i, h] of of('low').entries()) if (i) assert.ok(h.t - of('low')[i - 1].t >= LOW.every - 0.01); assert.ok(of('low')[0].t - t < 0.1);
});
test('world sounds: the guardian is heard from where it stands, not from afar or from hiding, and a stopped blow is hushed', () => {
  const { w, kit, foe, run, of, stopped } = listen(); run(0.1); foe.cursor = { x: 0, z: 0 }; foe.press('Q'); run(0.2); assert.equal(of('stone.slam').length, 0, 'far away'); run(12);
  Object.assign(kit.pos, { x: 0, z: 200 }); Object.assign(foe.pos, { x: 300, z: -100 }); foe.cursor = { ...kit.pos }; foe.press('Q'); run(0.2); assert.equal(of('stone.slam').length, 1); assert.ok(of('stone.slam')[0].pan > 0.2 && of('stone.slam')[0].lead === 0.6); foe.stun(0.5); run(0.1); assert.ok(stopped.includes('stone.slam'));
  run(12); w.visible = () => false; foe.cursor = { ...kit.pos }; foe.press('Q'); run(0.2); assert.equal(of('stone.slam').length, 1, 'unseen');
});
test('world sounds: one footstep per paw, none in the air or standing', () => {
  let at = 0, on = true; const l = listen({ match: false, gait: u => u.team === 'blue' && on ? { at, falls: kitDef.footfalls } : null }); l.run(0.02); for (let i = 0; i < 402; i++) { at = (at + 1 / 80) % 1; l.sound.update(l.w, l.kit); } assert.equal(l.of('step.stone').length, 10); on = false; l.run(0.5); on = true; l.kit.height = 80; at = 0.2; l.sound.update(l.w, l.kit); at = 0.35; l.sound.update(l.w, l.kit); assert.equal(l.of('step.stone').length, 10);
});
test('pings: at most three in four seconds', () => { const { sound, w, run, of } = listen(); run(0.1); assert.deepEqual([1, 2, 3, 4].map(() => sound.ping('way', { x: 0, z: 0 })), [true, true, true, false]); run(4.2); assert.ok(sound.ping('danger', { x: 0, z: 0 })); assert.equal(of('ping.danger').length, 1); assert.ok(w); });
test('world sounds: Hadal as the opponent keeps his sounds apart from the player\'s and is heard from where he stands', () => {
  const own = foeSounds(hadalDef.sfx); assert.equal(Object.keys(own).length, Object.keys(hadalDef.sfx).length); assert.deepEqual(own['foe.hit'], hadalDef.sfx.hit); assert.ok(kitDef.sfx.strike && hadalDef.sfx.strike && !Object.keys(own).some(k => k in kitDef.sfx || k in hadalDef.sfx), 'no name is taken twice');
  const { w, kit, foe, sound, run, of, heard, stopped } = listen({ foeDef: hadalDef }), cast = k => { foe.cursor = { ...kit.pos }; foe.press(k); }; foe.outlet = sound.outlet(foe); run(0.1); cast('Q'); run(1); assert.equal(heard.filter(h => h.key.startsWith('foe.')).length, 0, 'far away'); run(12);
  Object.assign(kit.pos, { x: 0, z: 200 }); Object.assign(foe.pos, { x: 300, z: -100 }); Object.assign(foe.pet.pos, foe.pos); cast('Q'); run(0.1); assert.equal(of('foe.gather').length, 1); assert.ok(of('foe.gather')[0].pan > 0.2); foe.stun(0.3); run(0.1); assert.ok(stopped.includes('foe.gather')); assert.equal(of('gather').length, 0);
  run(12); w.visible = () => false; cast('Q'); run(0.5); assert.equal(of('foe.gather').length, 1, 'unseen'); run(5); foe.slots.R.rank = 1; cast('R'); run(2); assert.ok(of('foe.beat1').length === 1, 'the storm is in plain sight');
});
