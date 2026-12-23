import { World } from './engine/world.js';
import { Arena } from './engine/arena.js';
import { Dummy } from './engine/unit.js';
import { CHAMPIONS } from './champions/index.js';
import garden from './maps/garden.js';
import testlane from './maps/testlane.js';
import { Lane } from './engine/lane.js';
import { Stage } from './view/stage.js';
import { LaneView } from './view/lane.js';
import { LaneSound, LANE_SFX } from './view/lanesound.js';
import { Fx } from './view/fx.js';
import { Glow } from './view/glow.js';
import { Audio } from './view/audio.js';
import { Hud } from './view/hud.js';
import { Controls } from './view/controls.js';

const $ = id => document.getElementById(id), fail = (what, e) => { console.error(what, e); $('loading').hidden = false; $('loading').textContent = `${what} failed: ${e?.message ?? e}`; };
const stage = new Stage($('game')), fx = new Fx(stage.scene), audio = new Audio(), hud = new Hud($('hud')), controls = new Controls($('game'), stage, fx);
const lab = globalThis.lab = { stage, fx, audio, hud, controls, world: null, champion: null, fps: 0 };   // open the console and type `lab` to inspect anything
const lane = new URLSearchParams(location.search).get('map') === 'testlane' ? testlane : garden;   // ?map=testlane opens the old plain lane
stage.buildMap(lane); const war = lane.towers ? lab.war = new LaneView(stage, fx, new LaneSound(audio)) : null, fighting = () => !!war && $('lane').checked; $('lane').checked = localStorage.getItem('lab.lane') !== 'off'; $('lane').parentElement.hidden = !war; if (war) audio.load(LANE_SFX, 'lane/sfx/', 'lane');
const glow = fx.glow = new Glow(stage); glow.set(localStorage.getItem('lab.glow') !== 'off'); $('glow').checked = glow.on;

let turn = 0;
async function start(id) {
  const mine = ++turn, box = $('loading'); box.hidden = false; box.textContent = 'Loading…'; const def = (await CHAMPIONS[id].load()).default;
  const old = lab.world; lab.world = lab.champion = null; controls.setChampion(null); if (old) { for (const u of old.units) stage.removeUnit(u); hud.reset(); war?.clear(); }
  const world = new World({ arena: new Arena(lane), fx, audio }); world.options.noCooldowns = $('nocd').checked; const c = new def.Class(def, fighting() ? lane.start : lane.spawn);
  audio.load(def.sfx, `champions/${id}/sfx/`); await stage.addUnit(c, e => { if (e.total) box.textContent = `Loading ${def.name} ${Math.round(e.loaded / e.total * 100)} %`; });
  if (mine !== turn) { stage.removeUnit(c); return; }
  world.add(c); if (fighting()) { new Lane(world, lane); c.home = { ...lane.base }; } else for (const [i, p] of lane.dummies.entries()) { const d = world.add(new Dummy({ name: `Dummy ${i + 1}`, pos: p })); await stage.addUnit(d); }
  glow.warm(); lab.world = world; lab.champion = c; hud.setChampion(c); controls.setChampion(c); box.hidden = true; history.replaceState(null, '', `?champion=${id}${lane === testlane ? '&map=testlane' : ''}`); $('champion').value = id;
}

for (const [id, c] of Object.entries(CHAMPIONS)) $('champion').add(new Option(c.name, id));
const pick = id => start(id).catch(e => fail('Loading the champion', e));
$('champion').onchange = e => { e.target.blur(); pick(e.target.value); };
$('nocd').onchange = e => { e.target.blur(); if (lab.world) lab.world.options.noCooldowns = e.target.checked; };
$('lane').onchange = e => { e.target.blur(); localStorage.setItem('lab.lane', e.target.checked ? 'on' : 'off'); pick($('champion').value); };
$('glow').onchange = e => { e.target.blur(); glow.set(e.target.checked); localStorage.setItem('lab.glow', glow.on ? 'on' : 'off'); glow.warm(); };
$('sound').oninput = e => audio.setVolume(+e.target.value); $('sound').onchange = e => e.target.blur();
$('hud').addEventListener('pointerover', e => controls.showRange = e.target.closest?.('.slot')?.dataset.key ?? null); $('hud').addEventListener('pointerleave', () => controls.showRange = null);
const wanted = new URLSearchParams(location.search).get('champion'); pick(CHAMPIONS[wanted] ? wanted : 'kit');

function frame(dt) {
  const { world, champion } = lab;
  if (world) { controls.update(dt); world.advance(dt); if (war) { war.update(dt, world, champion, controls.hovered); stage.feet = world.lane ? [champion, ...world.units.filter(u => u.isMinion && u.brush >= 0 && world.visible(u, 'blue')).slice(0, 3)] : null; } } fx.update(dt); stage.render(dt, champion, fx.shakeAmount); if (world) hud.update(dt, world, stage, fx);
}
lab.frame = frame; lab.manual = false;   // set lab.manual = true and call lab.frame(1 / 60) to step the game by hand
let last = performance.now(), frames = 0, since = last;
stage.renderer.setAnimationLoop(now => {
  const dt = Math.min(0.1, Math.max(0, (now - last) / 1000)); last = now; if (lab.manual) return;
  try { frame(dt); } catch (e) { stage.renderer.setAnimationLoop(null); fail('The game loop', e); }
  frames++; if (now - since > 500) { lab.fps = frames * 1000 / (now - since); $('fps').textContent = `${Math.round(lab.fps)} fps`; frames = 0; since = now; }
});
