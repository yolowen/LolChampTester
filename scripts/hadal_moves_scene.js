// Hadal's abilities played for real in the game with the model of --extra, yolowen's camera, with every joint that turns more than 50 degrees in one picture.
// Run: node scripts/game_shots.mjs --run scripts/hadal_moves_scene.js --extra review/hadal_moves/jelly3.glb --out review/hadal_moves/moves.jpg

const { HadalModel } = await import(performance.getEntriesByType('resource').map(r => r.name).findLast(n => n.includes('/view/hadalmodel.js'))), load = HadalModel.load; HadalModel.load = p => load.call(HadalModel, p, EXTRA);
const L = lab, st = L.stage, sel = document.getElementById('champion'); sel.value = 'hadal'; sel.onchange({ target: sel });
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('Hadal did not load'); L.manual = true;
const c = L.champion, w = L.world, step = n => { for (let i = 0; i < n; i++) L.frame(1 / 60); }; w.options.noCooldowns = true; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
const { Dummy } = await import('/src/engine/unit.js'), foe = w.add(new Dummy({ name: 'foe', pos: { x: 0, z: 400 } })); await st.addUnit(foe); foe.maxHp = foe.hp = 1e6;
const W = 1280, H = 720, R = st.renderer; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
const o = document.createElement('canvas'); o.width = W; o.height = H; const g = o.getContext('2d'), model = st.views.get(c).puppet, log = [];


const I = 400, N = 10, rows = [
 ['E ink', 1150, () => { aim(); c.press('E'); }, [.05,.15,.25,.3,.35,.42,.5,.6,.75,.95]],
 ['R dark', 1150, () => c.press('R'), [.05,.15,.25,.35,.4,.45,.55,.7,.85,1.2]],
 ['W shroud, swim, turn, burst', 1150, () => { go(300, 640)(); c.press('W'); }, [.05,.15,.25,.5,.9,1.1,1.3,1.7,2.3,2.45], { 1.0: () => go(-300, 700)() }],
 ['burst', 1150, null, [2.5,2.53,2.57,2.62,2.67,2.74,2.82,2.9,3.05,3.3]],
 ['W standing', 1150, () => c.press('W'), [.1,.2,.4,.6,.8,1.0,1.2,1.5,2.0,2.4]],
 ['ink, then walk off', 1150, () => { aim(); c.press('E'); }, [.2,.3,.4,.47,.5,.55,.6,.7,.85,1.1], { .32: () => go(-300, 500)() }]];
const go = (x, z) => () => c.orderMove({ x, z }), aim = () => { c.cursor = { x: foe.pos.x, z: foe.pos.z }; }, k = document.createElement('canvas'); k.width = I * N; k.height = I * rows.length; const q = k.getContext('2d'); c.slots.R.rank = 1; let t = 0; const bones = []; model.group.traverse(b => { if (b.isBone) bones.push(b); });
let last = null; const tops = []; rows.forEach(([name, zoom, act, at, then = {}], r) => { then = { ...then };
  if (act) { if (c.zone) c.zone.until = w.time; c.stop(); step(150); Object.assign(c.pos, { x: -140, z: 640 }); Object.assign(foe.pos, r === 2 || r === 4 ? { x: 0, z: -3000 } : { x: 160, z: 640 }); c.yaw = c.wantYaw = Math.PI / 2; st.zoom = st.zoomTarget = zoom; step(20); act(); t = 0; last = null; } let n = 0;
  while (n < N) { L.frame(1 / 60); t += 1 / 60; for (const x of Object.keys(then)) if (t >= +x) { then[x](); delete then[x]; } const now = bones.map(b => b.quaternion.clone()); if (last) now.forEach((a, i) => { const d = a.angleTo(last[i]) * 180 / Math.PI; if (d > 50) tops.push(`${name} ${t.toFixed(2)} ${bones[i].name} ${d.toFixed(0)}`); }); last = now;
    if (t >= at[n] - 1e-3) { q.drawImage(R.domElement, W / 2 - 240, H / 2 - 260, 480, 480, n * I, r * I, I, I); q.font = '600 19px sans-serif'; q.fillStyle = '#fff'; q.strokeStyle = '#000'; q.lineWidth = 4; const s = `${n ? '' : name + '  '}${t.toFixed(2)} ${model.anim.current?.name}`; q.strokeText(s, n * I + 8, r * I + 24); q.fillText(s, n * I + 8, r * I + 24); n++; } } });
log.push('over 50 degrees in one picture: ' + (tops.slice(0, 40).join(' | ') || 'none')); return { jpg: k.toDataURL('image/jpeg', .88), log: [...log] };