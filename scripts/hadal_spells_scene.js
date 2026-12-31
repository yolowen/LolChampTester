// Hadal's four spells in the real game, ten moments each, cut close round him. Run: node scripts/game_shots.mjs --run scripts/hadal_spells_scene.js --out review/hadal_spells/film.jpg  (globalThis.ONLY = 'QWER' picks rows)
const L = lab, st = L.stage, sel = document.getElementById('champion'); sel.value = 'hadal'; sel.onchange({ target: sel });
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('Hadal did not load'); L.manual = true;
const c = L.champion, w = L.world, j = c.pet, step = n => { for (let i = 0; i < n; i++) L.frame(1 / 60); }; w.options.noCooldowns = true; c.slots.R.rank = 1; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
const { Dummy } = await import('/src/engine/unit.js'), foes = []; for (let i = 0; i < 2; i++) { const d = w.add(new Dummy({ name: 'foe', pos: { x: 0, z: 400 } })); await st.addUnit(d); d.maxHp = d.hp = 1e6; foes.push(d); }
const R = st.renderer, W = 1280, H = 720, CW = 400, CH = 330, N = 10, o = document.createElement('canvas'); R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
const Z = 300, rows = [
  ['Q', [[430, 60]], [-300, 0], [400, 0], () => c.press('Q'), [0.03, 0.07, 0.12, 0.17, 0.22, 0.27, 0.32, 0.40, 0.52, 0.70]],
  ['W', [[330, 10], [520, -80]], [-140, -90], [400, 0], () => c.press('W'), [0.08, 0.15, 0.22, 0.27, 0.30, 0.34, 0.40, 0.50, 0.65, 0.85]],
  ['E', [[420, 10]], [-140, -90], [720, 0], () => c.press('E'), [0.04, 0.08, 0.12, 0.15, 0.20, 0.27, 0.35, 0.45, 0.55, 0.70]],
  ['R', [[640, -120], [560, 90]], [420, 0], [420, 0], () => c.press('R'), [0.08, 0.15, 0.22, 0.27, 0.33, 0.38, 0.43, 0.50, 0.68, 1.10]],
].filter(r => !globalThis.ONLY || ONLY.includes(r[0]));
o.width = CW * N; o.height = CH * rows.length; const g = o.getContext('2d'), log = [];
for (const [r, [name, at, jp, cur, act, times]] of rows.entries()) {
  c.stop(); step(90); if (c.zone) c.zone.until = w.time; step(20); Object.assign(c.pos, { x: -400, z: Z }); foes.forEach((d, i) => Object.assign(d.pos, at[i] ? { x: -400 + at[i][0], z: Z + at[i][1] } : { x: 0, z: 2600 })); if (!j.lit) { j.relightAt = 0; step(2); } Object.assign(j.pos, { x: -400 + jp[0], z: Z + jp[1] }); j.swim = null; j.hp = 4; c.yaw = c.wantYaw = Math.PI / 2; c.cursor = { x: -400 + cur[0], z: Z + cur[1] }; step(50); act(); let t = 0;
  for (const [i, s] of times.entries()) { while (t < s - 1e-6) { step(1); t += 1 / 60; } L.frame(0); const p = c.view?.group?.position?.clone?.() ?? { x: c.pos.x, y: 0, z: c.pos.z }; const v = (st.camera.position.clone()).set(c.pos.x, 60, c.pos.z).project(st.camera), px = (v.x + 1) / 2 * W, py = (1 - v.y) / 2 * H;
    g.drawImage(R.domElement, Math.max(0, Math.min(W - CW, px - CW * 0.45)), Math.max(0, Math.min(H - CH, py - CH * 0.55)), CW, CH, i * CW, r * CH, CW, CH); g.font = 'bold 18px sans-serif'; g.fillStyle = '#fff'; g.strokeStyle = '#000'; g.lineWidth = 4; const q = `${name} ${s.toFixed(2)}`; g.strokeText(q, i * CW + 8, r * CH + 22); g.fillText(q, i * CW + 8, r * CH + 22); }
}
return { jpg: o.toDataURL('image/jpeg', 0.9), log };
