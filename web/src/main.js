import { World } from './engine/world.js';
import { Arena } from './engine/arena.js';
import { Dummy } from './engine/unit.js';
import { CHAMPIONS, OPPONENTS, abilityHelp, opponent } from './champions/index.js';
import garden from './maps/garden.js';
import testlane from './maps/testlane.js';
import { Lane } from './engine/lane.js';
import { GOODS, Match } from './engine/match.js';
import { Rival, SKILL } from './engine/rival.js';
import { Record } from './engine/record.js';
import { Stage } from './view/stage.js';
import { LaneView } from './view/lane.js';
import { LaneSound, LANE_SFX } from './view/lanesound.js';
import { Fx } from './view/fx.js';
import { Glow } from './view/glow.js';
import { warm as warmRecall } from './view/skyrecall.js';
import { WorldSound, WORLD_SFX, STONE_STEPS, foeSounds } from './view/worldsound.js';
import { Audio } from './view/audio.js';
import { Hud } from './view/hud.js';
import { MatchHud } from './view/matchhud.js';
import { Controls } from './view/controls.js';

const $ = id => document.getElementById(id), fail = (what, e) => { console.error(what, e); $('loading').hidden = false; $('loading').textContent = `${what} failed: ${e?.message ?? e}`; };
const stage = new Stage($('game')), fx = new Fx(stage.scene), audio = new Audio(), hud = new Hud($('hud')), controls = new Controls($('game'), stage, fx);
const lab = globalThis.lab = { stage, fx, audio, hud, controls, world: null, champion: null, fps: 0 };   // open the console and type `lab` to inspect anything
const lane = new URLSearchParams(location.search).get('map') === 'testlane' ? testlane : garden;   // ?map=testlane opens the old plain lane
stage.buildMap(lane); const war = lane.towers ? lab.war = new LaneView(stage, fx, new LaneSound(audio)) : null, asked = new URLSearchParams(location.search).get('scenario') ?? localStorage.getItem('lab.scenario'), scenario = () => war ? $('scenario').value : 'dummies'; $('scenario').value = ['match', 'lane', 'dummies'].includes(asked) ? asked : 'match'; $('skill').value = SKILL[localStorage.getItem('lab.skill')] ? localStorage.getItem('lab.skill') : 'fair'; $('scenario').parentElement.hidden = !war; if (war) audio.load(LANE_SFX, 'lane/sfx/', 'lane');
if (war) audio.load(WORLD_SFX, 'world/sfx/', 'world');
const sounds = lab.sounds = fx.sound = war && new WorldSound(audio, { ground: (x, z) => lane.field(x, z).lane < 0 ? 'stone' : 'grass', gait: u => {   // the drawn body says when a foot lands
  if (!u.moving || u.action) return null; const p = stage.views.get(u)?.puppet; if (p) return p.step === undefined ? null : { at: p.step, falls: STONE_STEPS }; const c = u.anim?.current; return c?.name === 'walk' && u.def.footfalls ? { at: c.action.time / c.action.getClip().duration % 1, falls: u.def.footfalls } : null; } });
const glow = fx.glow = new Glow(stage); glow.set(localStorage.getItem('lab.glow') !== 'off'); $('glow').checked = glow.on;

const again = () => pick($('champion').value), board = lab.board = new MatchHud(hud, {
  buy: id => lab.world?.match?.buy(lab.champion, id), again, practice: () => { $('scenario').value = 'lane'; $('scenario').onchange({ target: $('scenario') }); },
  look: (u, v) => { const b = lane.bounds; stage.locked = false; stage.focus.set(b.minX + u * (b.maxX - b.minX), 0, b.minZ + v * (b.maxZ - b.minZ)); },
}); controls.buy = i => lab.world?.match?.buy(lab.champion, GOODS[i].id);
controls.ping = (kind, at) => { if (sounds && !sounds.ping(kind, at)) return; fx.ping(kind, at); board.ping(kind, at); };

/** The last matches in short, newest first (engine/record.js). Kept in this browser only, saved every ten seconds, so a match can still be read after "Start over". */
const RECORDS = 'lab.records', read = () => { try { return JSON.parse(localStorage.getItem(RECORDS)) ?? []; } catch { return []; } }; Object.defineProperty(lab, 'records', { get: read });
setInterval(() => { const r = lab.world?.record; if (!r || r.world.time < 60 || r.closed) return; r.id ??= new Date().toISOString(); r.closed = !!r.world.match.over; localStorage.setItem(RECORDS, JSON.stringify([{ at: r.id, ...r.sum() }, ...read().filter(x => x.at !== r.id)].slice(0, 8))); }, 10000);

let turn = 0;
async function start(id) {
  const mine = ++turn, box = $('loading'); box.hidden = false; box.textContent = 'Loading…'; const def = (await CHAMPIONS[id].load()).default;
  const old = lab.world; lab.world = lab.champion = null; controls.setChampion(null); if (old) { for (const u of old.units) stage.removeUnit(u, { later: true }); fx.clear(); hud.reset(); board.hide(); war?.clear(); sounds?.clear(); } const mode = scenario(); $('foerow').hidden = $('skillrow').hidden = mode !== 'match'; stage.locked = true;
  const world = new World({ arena: new Arena(lane), fx, audio }); world.options.noCooldowns = $('nocd').checked; const c = new def.Class(def, { match: lane.base, lane: lane.start }[mode] ?? lane.spawn);
  audio.load(def.sfx, `champions/${id}/sfx/`); await stage.addUnit(c, e => { if (e.total) { box.replaceChildren(def.name, Object.assign(document.createElement('small'), { textContent: def.title ?? '' }), `Loading ${Math.round(e.loaded / e.total * 100)} %`); } });
  let foe = null; if (mode === 'match') { const rival = opponent($('foe').value), other = (await OPPONENTS[rival].load()).default; foe = new other.Class(other, lane.foeBase, 'red'); foe.guise = localStorage.getItem('lab.guardian') ?? 'gate'; foe.yaw = foe.wantYaw = foe.viewYaw = 0; foe.outlet = sounds.outlet(foe); audio.load(CHAMPIONS[rival] ? foeSounds(other.sfx) : other.sfx, `champions/${rival}/sfx/`, 'foe'); await stage.addUnit(foe); }
  if (mine !== turn) { stage.removeUnit(c); if (foe) stage.removeUnit(foe); return; }
  world.add(c); if (mode === 'match') { const field = new Lane(world, lane, { rebuild: false }); world.add(foe); c.home = { ...lane.base }; foe.home = { ...lane.foeBase }; new Match(world, field, [c, foe]); new Record(world, c, foe); lab.rival = new Rival(world, foe, $('skill').value); } else if (mode === 'lane') { new Lane(world, lane); c.home = { ...lane.camp }; } else for (const [i, p] of lane.dummies.entries()) { const d = world.add(new Dummy({ name: `Dummy ${i + 1}`, pos: p })); await stage.addUnit(d); }
  glow.warm(); if (def.recall) warmRecall(glow); stage.sweep(); lab.world = world; lab.champion = c; hud.setChampion(c); controls.setChampion(c); box.hidden = true; history.replaceState(null, '', `?champion=${id}${lane === testlane ? '&map=testlane' : ''}`); $('champion').value = id; help(def);
}
/** The ability lines of the Controls panel follow the champion. */
function help(def) { for (const e of document.querySelectorAll('.casts')) e.remove(); $('aftercasts').before(...abilityHelp(def).flatMap(pair => pair.map((textContent, i) => Object.assign(document.createElement(i ? 'dd' : 'dt'), { className: 'casts', textContent })))); }

for (const [id, c] of Object.entries(CHAMPIONS)) $('champion').add(new Option(c.name, id));
for (const [id, c] of Object.entries(OPPONENTS)) $('foe').add(new Option(c.name, id)); $('foe').value = opponent(localStorage.getItem('lab.foe'));
const pick = id => start(id).catch(e => fail('Loading the champion', e));
$('champion').onchange = e => { e.target.blur(); pick(e.target.value); };
$('nocd').onchange = e => { e.target.blur(); if (lab.world) lab.world.options.noCooldowns = e.target.checked; };
for (const k of ['scenario', 'foe', 'skill']) $(k).onchange = e => { e.target.blur(); localStorage.setItem('lab.' + k, e.target.value); again(); };
$('again').onclick = e => { e.target.blur(); again(); };
$('glow').onchange = e => { e.target.blur(); glow.set(e.target.checked); localStorage.setItem('lab.glow', glow.on ? 'on' : 'off'); glow.warm(); };
$('sound').oninput = e => audio.setVolume(+e.target.value); $('sound').onchange = e => e.target.blur();
$('hud').addEventListener('pointerover', e => controls.showRange = e.target.closest?.('.slot')?.dataset.key ?? null); $('hud').addEventListener('pointerleave', () => controls.showRange = null);
const wanted = new URLSearchParams(location.search).get('champion'); pick(CHAMPIONS[wanted] ? wanted : 'kit');

function frame(dt) {
  const { world, champion } = lab;
  if (world) { controls.update(dt); world.advance(dt); for (const u of world.units) if (u.isChampion && u.alive && world.time < u.stunnedUntil && world.visible(u, 'blue')) fx.dazed(u); if (war) { war.update(dt, world, champion, controls.hovered); stage.feet = world.lane ? [champion, ...world.units.filter(u => u.isMinion && u.brush >= 0 && world.visible(u, 'blue')).slice(0, 3)] : null; } } fx.update(dt); stage.render(dt, champion); if (world) { sounds?.update(world, champion); hud.update(dt, world, stage, fx); board.update(world, champion, stage); }
}
lab.frame = frame; lab.manual = false;   // set lab.manual = true and call lab.frame(1 / 60) to step the game by hand
let last = performance.now(), frames = 0, since = last;
stage.renderer.setAnimationLoop(now => {
  const dt = Math.min(0.1, Math.max(0, (now - last) / 1000)); last = now; if (lab.manual) return;
  try { frame(dt); } catch (e) { stage.renderer.setAnimationLoop(null); fail('The game loop', e); }
  frames++; if (now - since > 500) { lab.fps = frames * 1000 / (now - since); $('fps').textContent = `${Math.round(lab.fps)} fps`; frames = 0; since = now; }
});
