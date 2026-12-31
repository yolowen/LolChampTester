// How Hadal turns, from yolowen's camera: each turn first without, then with web/src/view/hadalturn.js. Seconds count from the click.
// Run: node scripts/game_shots.mjs --run scripts/hadal_turn_scene.js --extra review/hadal_moves/jelly2.glb --out review/hadal_moves/turn.jpg

const { HadalModel } = await import(performance.getEntriesByType('resource').map(r => r.name).findLast(n => n.includes('/view/hadalmodel.js'))), load = HadalModel.load; HadalModel.load = p => load.call(HadalModel, p, EXTRA);
const L = lab, st = L.stage, sel = document.getElementById('champion'); sel.value = 'hadal'; sel.onchange({ target: sel });
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('Hadal did not load'); L.manual = true;
const c = L.champion, w = L.world, step = n => { for (let i = 0; i < n; i++) L.frame(1 / 60); }; w.options.noCooldowns = true; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
const { Dummy } = await import('/src/engine/unit.js'), foe = w.add(new Dummy({ name: 'foe', pos: { x: 0, z: 400 } })); await st.addUnit(foe); foe.maxHp = foe.hp = 1e6;
const W = 1280, H = 720, R = st.renderer; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
const o = document.createElement('canvas'); o.width = W; o.height = H; const g = o.getContext('2d'), model = st.views.get(c).puppet, log = [];

const swim = model.swim, real = swim.apply, sharp = swim.sharp, at = [-0.05, 0.05, 0.1, 0.15, 0.2, 0.27, 0.35, 0.45, 0.6, 0.8], I = 380, turns = [['a quarter turn', 0, -400], ['straight back', -600, 0], ['away from you, then left', -420, -420]];
Object.assign(foe.pos, { x: 0, z: -3000 }); const k = document.createElement('canvas'); k.width = I * at.length; k.height = I * turns.length * 2; const q = k.getContext('2d'); let bad = 0, jump = 0, spear = 0; const bones = swim.all.map(b => b.b), u = c.pos.constructor;
turns.forEach(([name, dx, dz], r) => [0, 1].forEach(on => {
  swim.apply = on ? real : () => {}; swim.sharp = on ? sharp : () => false; if (!on) { swim.undo(); model.group.position.set(0, 0, 0); model.group.rotation.set(0, 0, 0); }
  c.stop(); step(60); Object.assign(c.pos, { x: -260, z: 660 }); c.orderMove({ x: 260, z: 660 }); st.zoom = st.zoomTarget = 1150; step(63); let n = 0, last = null; const y = r * 2 * I + on * I;
  for (let f = 0; f < 52; f++) { if (f === 3) c.orderMove({ x: c.pos.x + dx, z: c.pos.z + dz }); L.frame(1 / 60); const t = (f - 3) / 60;
    const now = bones.map(b => b.quaternion.clone()); if (on && last) now.forEach((a, i) => { const d = a.angleTo(last[i]) * 180 / Math.PI; if (d > jump) { jump = d; log.jump = `${bones[i].name} ${name} ${t.toFixed(2)}`; } if (!Number.isFinite(d)) bad++; }); last = now;
    if (n < at.length && t >= at[n] - 1e-3) { q.drawImage(R.domElement, W / 2 - 235, H / 2 - 260, 470, 470, n * I, y, I, I); q.font = '600 19px sans-serif'; q.fillStyle = '#fff'; q.strokeStyle = '#000'; q.lineWidth = 4; const s = `${n ? '' : name + (on ? ', NEW ' : ', before ')}${at[n].toFixed(2)}`; q.strokeText(s, n * I + 8, y + 24); q.fillText(s, n * I + 8, y + 24); n++; } } }));
swim.apply = real; const t0 = performance.now(); for (let i = 0; i < 300; i++) { swim.undo(); swim.x -= 0.01; real.call(swim, 1 / 60, { yaw: 1, view: 1, glide: true }, 1); } log.push(`broken values ${bad}`, `largest one-frame turn of a joint ${jump.toFixed(0)} degrees: ${log.jump}`, `cost ${((performance.now() - t0) / 300).toFixed(2)} ms a picture`); return { jpg: k.toDataURL('image/jpeg', .88), log: [...log] };
