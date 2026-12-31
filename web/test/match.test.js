// The 1v1 match: start, gold, levels, shop, locked towers, victory, the stone guardian and the computer player. Run: npm test
import test from 'node:test';
import assert from 'node:assert/strict';
import { World } from '../src/engine/world.js';
import { Arena } from '../src/engine/arena.js';
import { Lane, Minion } from '../src/engine/lane.js';
import { GOODS, MATCH, Match } from '../src/engine/match.js';
import { Rival } from '../src/engine/rival.js';
import garden from '../src/maps/garden.js';
import kitDef from '../src/champions/kit/index.js';
import guardDef, { DATA as G } from '../src/champions/guardian/index.js';

const arena = new Arena(garden);
function begin({ rival = false, waves = false, seed = 7 } = {}) {
  let s = seed; const random = () => (s = s * 16807 % 2147483647) / 2147483647, w = new World({ arena, random }), lane = new Lane(w, garden, { rebuild: false });
  const add = (def, team, home) => { const c = w.add(new def.Class(def, home, team)); c.home = { ...home }; return c; }, kit = add(kitDef, 'blue', garden.base), foe = add(guardDef, 'red', garden.foeBase), match = new Match(w, lane, [kit, foe]); if (!waves) lane.nextWave = Infinity; if (rival) new Rival(w, foe, 'fair');
  const run = t => { for (let i = 0; i < Math.round(t * 60); i++) w.advance(1 / 60); }, face = (gap = 300) => { Object.assign(kit.pos, { x: 0, z: 200 }); Object.assign(foe.pos, { x: 0, z: 200 - gap }); };
  const red = lane.of('red'); run(0.05); return { w, lane, kit, foe, match, run, face, red };
}
const hurts = (w, kit, n = 1e6) => u => w.damage(kit, u, n, 'true');

test('match: starts at level 3 with Q, W and E, R waits for level 6, first wave after 15 s', () => {
  const { kit, foe, w, lane, run } = begin({ waves: true }); for (const c of [kit, foe]) { assert.equal(c.level, 3); assert.deepEqual(['Q', 'W', 'E', 'R'].map(k => c.slots[k].rank), [1, 1, 1, 0]); assert.ok(!c.canCast('R')); assert.equal(c.gold >= MATCH.startGold, true); }
  run(14); assert.equal(w.units.filter(u => u.isMinion).length, 0); run(6); assert.equal(w.units.filter(u => u.isMinion).length, 12); assert.equal(lane.wave, 1);
});
test('match: a last hit pays gold, standing near pays experience, far away pays nothing', () => {
  const { w, kit, foe, match } = begin(), m = p => w.add(new Minion('melee', 'red', p, [p], 1)); Object.assign(kit.pos, { x: 0, z: 0 }); const g = kit.gold, own = m({ x: 100, z: 0 }); hurts(w, kit)(own); assert.equal(Math.round(kit.gold - g), MATCH.gold.melee); assert.equal(kit.xp, MATCH.xp.melee); assert.equal(kit.slain, 1);
  const stray = m({ x: 100, z: 0 }), g2 = kit.gold; w.damage(null, stray, 1e6, 'true'); assert.equal(kit.gold, g2); assert.equal(kit.xp, 2 * MATCH.xp.melee); const far = m({ x: 0, z: -3000 }); w.damage(null, far, 1e6, 'true'); assert.equal(kit.xp, 2 * MATCH.xp.melee); assert.equal(foe.xp, 0); assert.ok(match);
});
test('match: levels make a champion stronger and give a point; R can be learned from level 6', () => {
  const { kit, match } = begin(), hp = kit.maxHp, ad = kit.ad; match.pay(kit, 0, MATCH.step(3)); assert.equal(kit.level, 4); assert.equal(kit.points, 1); assert.ok(kit.maxHp > hp && kit.ad > ad); assert.ok(!kit.learn('R')); assert.ok(kit.learn('Q')); assert.equal(kit.slots.Q.rank, 2); assert.ok(!kit.learn('W'), 'no points left');
  match.pay(kit, 0, MATCH.step(4) + MATCH.step(5)); assert.equal(kit.level, 6); assert.ok(kit.learn('R')); assert.ok(kit.canCast('R'));
});
test('match: the shop sells only at the own base, takes the gold and gets dearer', () => {
  const { kit, match } = begin(), power = GOODS[0], ad = kit.ad; kit.gold = 1000; assert.ok(match.buy(kit, 'power')); assert.equal(kit.gold, 1000 - power.price); assert.equal(kit.ad, ad + power.give.ad); assert.equal(match.price(kit, power), power.price + MATCH.shop.dearer);
  Object.assign(kit.pos, { x: 0, z: 0 }); assert.ok(!match.buy(kit, 'power')); Object.assign(kit.pos, garden.base); kit.gold = 10; assert.ok(!match.buy(kit, 'power')); assert.equal(kit.gold, 10);
});
test('match: a tower cannot be hurt while the one in front stands; the crystal ends the match', () => {
  const { w, kit, foe, match, run, red } = begin(), [outer, inner, crystal] = red; assert.ok(!outer.locked && inner.locked && crystal.locked); hurts(w, kit)(inner); assert.ok(inner.alive && inner.hp === inner.maxHp);
  for (const s of [outer, inner]) { hurts(w, kit)(s); assert.ok(!s.alive); } assert.ok(!match.over && !crystal.locked); hurts(w, kit)(crystal); assert.equal(match.over.winner, 'blue'); const hp = foe.hp; assert.equal(w.damage(kit, foe, 100, 'true'), 0); assert.equal(foe.hp, hp); run(70); assert.ok(red.every(s => !s.alive), 'nothing is rebuilt in a match');
});
test('match: a kill pays, and the fallen champion comes back at its base', () => {
  const { w, kit, foe, match, run, face } = begin(); face(); const g = kit.gold; w.damage(kit, foe, 1e6, 'true'); assert.ok(!foe.alive); run(0.05); assert.equal(kit.kills, 1); assert.equal(foe.deaths, 1); assert.ok(kit.gold - g >= MATCH.kill.gold + MATCH.kill.first); run(MATCH.away(3) + 0.3); assert.ok(foe.alive); assert.ok(Math.hypot(foe.pos.x - garden.foeBase.x, foe.pos.z - garden.foeBase.z) < 200); assert.ok(!match.over);
});
test('guardian: every attack waits for its warning, then hurts who stands in it and misses who left', () => {
  for (const [key, wait] of [['Q', G.Q.windup], ['E', G.E.brace], ['R', G.R.windup]]) for (const stay of [true, false]) {
    const { kit, foe, run, face } = begin(); face(); foe.slots.R.rank = 1; foe.cursor = { ...kit.pos }; foe.press(key); run(wait - 0.05); assert.equal(kit.hp, kit.maxHp, `${key} hurt before its warning was over`); if (!stay) Object.assign(kit.pos, { x: 700, z: 900 }); run(1.2); assert.equal(kit.hp < kit.maxHp, stay, `${key} ${stay ? 'missed' : 'hit from afar'}`);
  }
});
test('a stun ends a spell that is still winding up, for either champion', () => {
  const a = begin(); a.face(); a.foe.cursor = { ...a.kit.pos }; a.foe.press('Q'); a.run(0.2); a.foe.stun(0.5); a.run(1.5); assert.equal(a.kit.hp, a.kit.maxHp); assert.ok(!a.foe.action);
  const b = begin(); b.face(700); b.kit.cursor = { x: 0, z: 0 }; b.kit.press('W'); b.run(0.05); b.kit.stun(0.6); b.run(0.1); assert.ok(!b.kit.action); b.run(1); b.kit.orderMove({ x: 0, z: 600 }); b.run(1); assert.ok(b.kit.pos.z > 350, 'Kit walks again');
});
test('computer player: walks to the lane, learns, takes last hits, and breaks the crystal of someone who never shows up', () => {
  const { w, kit, foe, match, run } = begin({ rival: true, waves: true }); run(90); assert.ok(foe.pos.z > -4500, `still at ${foe.pos.z}`); run(150); assert.ok(foe.slain >= 5, `${foe.slain} last hits`); assert.equal(foe.points, 0); while (!match.over && w.time < 1200) run(10); assert.equal(match.over?.winner, 'red'); assert.ok(match.over.at > 240, `after ${match.over.at} s`); assert.equal(kit.kills, 0);
});
