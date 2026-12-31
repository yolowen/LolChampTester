// Hadal standing, stunned, recalling, arriving and dying, played for real in the game with the model of --extra, yolowen's camera, with every joint that turns more than 50 degrees in one picture.
// Run: node scripts/game_shots.mjs --run scripts/hadal_life_scene.js --extra review/hadal_moves/jelly3.glb --out review/hadal_moves/life.jpg

const { HadalModel } = await import(performance.getEntriesByType('resource').map(r => r.name).findLast(n => n.includes('/view/hadalmodel.js'))), load = HadalModel.load; HadalModel.load = p => load.call(HadalModel, p, EXTRA);
const L = lab, st = L.stage, sel = document.getElementById('champion'); sel.value = 'hadal'; sel.onchange({ target: sel });
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('Hadal did not load'); L.manual = true;
const c = L.champion, w = L.world, step = n => { for (let i = 0; i < n; i++) L.frame(1 / 60); }; w.options.noCooldowns = true; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
const { Dummy } = await import('/src/engine/unit.js'), foe = w.add(new Dummy({ name: 'foe', pos: { x: 0, z: 400 } })); await st.addUnit(foe); foe.maxHp = foe.hp = 1e6;
const W = 1280, H = 720, R = st.renderer; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
const o = document.createElement('canvas'); o.width = W; o.height = H; const g = o.getContext('2d'), model = st.views.get(c).puppet, log = [];


const I = 400, N = 10, Z = 1150, rows = [
 ['standing, fidget 1', Z, () => { model.turn = 0; }, [1, 9.4, 9.9, 10.3, 10.8, 11.2, 11.6, 12.2, 12.8, 13.4]],
 ['fidget 2, then walk off', Z, () => { model.turn = 1; }, [9.5, 10.0, 10.4, 10.7, 10.8, 10.85, 10.9, 10.95, 11.1, 11.4], { 10.72: () => go(300, 500)() }],
 ['stunned in mid swim', Z, () => go(300, 640)(), [.5, .55, .6, .7, .9, 1.3, 1.6, 2.0, 2.1, 2.3], { .5: () => { c.stun(1.5); } }],
 ['recall', Z, () => c.recall(), [.3, .9, 1.7, 2.6, 3.4, 4.5, 5.6, 6.3, 6.7, 7.6]],
 ['arrives at home', Z, null, [8.02, 8.12, 8.2, 8.28, 8.36, 8.42, 8.5, 8.7, 8.9, 9.2]],
 ['basic attacks', Z, () => c.orderAttack(foe), [.1, .3, .5, .7, 1.2, 1.5, 1.8, 2.0, 2.2, 2.8]],
 ['dies in mid swim', Z, () => go(300, 640)(), [.5, .6, .9, 1.3, 1.8, 2.4, 3.2, 3.6, 4.0, 4.5], { .5: () => c.die(null) }],
 ['comes back', Z, () => { c.respawnAt = w.time; }, [.05, .15, .25, .35, .45, .55, .7, .9, 1.1, 1.6]]];
const go = (x, z) => () => c.orderMove({ x, z }), aim = () => { c.cursor = { x: foe.pos.x, z: foe.pos.z }; }, k = document.createElement('canvas'); k.width = I * N; k.height = I * rows.length; const q = k.getContext('2d'); c.slots.R.rank = 1; let t = 0; const bones = []; model.group.traverse(b => { if (b.isBone) bones.push(b); });
let last = null; const tops = []; rows.forEach(([name, zoom, act, at, then = {}], r) => { then = { ...then };
  if (name === 'comes back') { act(); t = 0; last = null; } else if (act) { if (c.zone) c.zone.until = w.time; c.stop(); step(150); Object.assign(c.pos, { x: -140, z: 640 }); Object.assign(foe.pos, r === 5 ? { x: 60, z: 640 } : { x: 0, z: -3000 }); c.yaw = c.wantYaw = Math.PI / 2; st.zoom = st.zoomTarget = zoom; step(20); model.still = 0; act(); t = 0; last = null; } let n = 0;
  while (n < N) { L.frame(1 / 60); t += 1 / 60; for (const x of Object.keys(then)) if (t >= +x) { then[x](); delete then[x]; } const now = bones.map(b => b.quaternion.clone()); if (last) now.forEach((a, i) => { const d = a.angleTo(last[i]) * 180 / Math.PI; if (d > 50) tops.push(`${name} ${t.toFixed(2)} ${bones[i].name} ${d.toFixed(0)}`); }); last = now;
    if (t >= at[n] - 1e-3) { q.drawImage(R.domElement, W / 2 - 240, H / 2 - 260, 480, 480, n * I, r * I, I, I); q.font = '600 19px sans-serif'; q.fillStyle = '#fff'; q.strokeStyle = '#000'; q.lineWidth = 4; const s = `${n ? '' : name + '  '}${t.toFixed(2)} ${model.anim.current?.name}`; q.strokeText(s, n * I + 8, r * I + 24); q.fillText(s, n * I + 8, r * I + 24); n++; } } });
log.push('over 50 degrees in one picture: ' + (tops.slice(0, 40).join(' | ') || 'none')); return { jpg: k.toDataURL('image/jpeg', .88), log: [...log] };