// What is drawn, as far as it can be checked without a browser: models are given back, and everyone falls in a defeat of their own.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { release, shared } from '../src/view/release.js';
import { Fx } from '../src/view/fx.js';
import { Stage } from '../src/view/stage.js';
import { HeartJellyModel } from '../src/view/heartjelly.js';
import guardDef from '../src/champions/guardian/index.js';
import kitDef from '../src/champions/kit/index.js';

const count = (...things) => { const n = things.map(() => 0); things.forEach((t, i) => t.addEventListener('dispose', () => n[i]++)); return n; };
const model = () => { const map = new THREE.Texture(), normalMap = new THREE.Texture(), geo = new THREE.BoxGeometry(), mat = new THREE.MeshStandardMaterial({ map, normalMap, emissiveMap: map }), root = new THREE.Group(); root.add(new THREE.Mesh(geo, mat), new THREE.Mesh(geo, mat)); return { root, things: [geo, mat, map, normalMap] }; };

test('view: releasing a model frees its shapes, materials and every picture once, and leaves shared things alone', () => {
  const { root, things } = model(), n = count(...things), keep = shared(new THREE.BoxGeometry()), k = count(keep); root.add(new THREE.Mesh(keep, new THREE.MeshBasicMaterial())); release(root); assert.deepEqual(n, [1, 1, 1, 1]); assert.deepEqual(k, [0]);
  const a = new HeartJellyModel(), b = new HeartJellyModel(); assert.equal(a.mesh.geometry, b.mesh.geometry); const j = count(a.mesh.geometry, a.mesh.material, b.mesh.material); release(a.group); assert.deepEqual(j, [0, 1, 0], 'one jelly leaves, the other keeps its shape');
});

test('view: a unit taken off the stage is freed, at once or after the next ones were drawn', () => {
  const order = [], stage = Object.assign(Object.create(Stage.prototype), { scene: new THREE.Scene(), views: new Map(), spent: [], renderer: { setRenderTarget() {}, render: () => order.push('drawn') } });
  const put = u => { const m = model(); stage.scene.add(m.root); stage.views.set(u, { root: m.root }); m.things[0].addEventListener('dispose', () => order.push('freed ' + u)); return m.root; };
  put('a'); stage.removeUnit('a'); stage.removeUnit('a'); assert.deepEqual(order, ['freed a']); put('b'); stage.removeUnit('b', { later: true }); assert.equal(stage.scene.children.length, 0); assert.deepEqual(order, ['freed a'], 'not yet');
  const hidden = put('c'); hidden.visible = false; stage.sweep(); assert.deepEqual(order, ['freed a', 'drawn', 'freed b']); assert.equal(hidden.visible, false); stage.sweep(); assert.equal(order.length, 3, 'nothing left to do');
});

test('view: starting over ends every effect, also one that waits for the old world, but not what is kept for the whole visit', () => {
  const fx = new Fx(new THREE.Scene()); fx.glow = { busy: 0, lights: [] }; let done = 0; fx.shine(new THREE.Group(), 1e9).done = () => done++; fx.ring({ x: 0, z: 0 }, 1, 2, 0xffffff, 1); const kept = fx.add(new THREE.Group(), 1e9); kept.kept = true;
  fx.clear(); assert.deepEqual(fx.live, [kept]); assert.equal(fx.root.children.length, 1); assert.equal(fx.glow.busy, 0); assert.equal(done, 1);
});

test('view: the guardian falls in stone and dust, a champion without a defeat in the plain one, Borea in its own', () => {
  const fall = u => { const fx = new Fx(new THREE.Scene()), seen = []; fx.lane = { fallen: () => seen.push('plain'), chips: (x, y, z, n, v, s, colors) => { seen.push('chips'); for (const c of colors) { const { s: strong } = c.getHSL({}); assert.ok(strong < 0.3, 'stone, not feathers'); } }, dust: () => seen.push('dust') }; fx.glow = new Proxy({}, { get: () => { throw new Error('own light'); } }); try { fx.fallen({ pos: { x: 0, z: 0 }, height: 0, ...u }); for (let i = 0; i < 300; i++) fx.update(1 / 60); } catch (e) { seen.push(e.message); } assert.equal(fx.live.length, 0); return seen; };
  assert.deepEqual(fall({ def: guardDef }), ['chips', 'dust', 'chips', 'dust', 'dust']); assert.deepEqual(fall({ def: { id: 'new' } }), ['plain']); assert.deepEqual(fall({ def: kitDef, fall: { land: 0.5 } }), ['own light']);
});
