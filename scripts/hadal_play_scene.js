// Hadal's spells played for real in the game, seen by the game's camera (kit of docs/HADAL_DEPTH.md). Run: node scripts/game_shots.mjs --run scripts/hadal_play_scene.js --out review/hadal_rough/film.jpg
const L = lab, st = L.stage, sel = document.getElementById('champion'); sel.value = 'hadal'; sel.onchange({ target: sel });
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('Hadal did not load'); L.manual = true;
const c = L.champion, w = L.world, j = c.pet, step = n => { for (let i = 0; i < n; i++) L.frame(1 / 60); }; w.options.noCooldowns = true; c.slots.R.rank = 1; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
const { Dummy } = await import('/src/engine/unit.js'), foes = []; for (let i = 0; i < 2; i++) { const d = w.add(new Dummy({ name: 'foe', pos: { x: 0, z: 400 } })); await st.addUnit(d); d.maxHp = d.hp = 1e6; foes.push(d); }
const R = st.renderer, W = 720, H = 405, N = globalThis.COLS ?? 5, o = document.createElement('canvas'), log = []; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
// name, foes, jelly, cursor, what happens, moments
const Z = 300, rows = globalThis.ROWS ?? [
  ['Zones: Sunlight, Twilight, Abyss, thread tight', [[500, 0]], [0, -760], [300, 0], () => { }, [0.4, 1.0, 1.6, 2.2, 2.9], { 0.45: () => c.pos.z = Z - 60, 1.05: () => c.pos.z = Z + 330, 1.65: () => c.pos.z = Z + 700, 2.25: () => c.pos.z = Z + 745 }],
  ['Q away from the jelly: Abyss', [[160, 20], [300, -40]], [-860, 0], [400, 0], () => c.press('Q'), [0.04, 0.12, 0.2, 0.28, 0.45]],
  ['Q toward the jelly: Sunlight', [[160, 20], [300, -40]], [760, 0], [400, 0], () => { c.hp = 200; c.press('Q'); }, [0.04, 0.12, 0.2, 0.28, 0.45]],
  ['W Black Sand', [[260, 10], [520, -80]], [-140, -90], [400, 0], () => c.press('W'), [0.2, 0.36, 0.5, 0.65, 1.0]],
  ['E send the jelly', [[420, 10], [700, 200]], [-140, -90], [720, 0], () => c.press('E'), [0.14, 0.35, 0.55, 0.75, 1.3]],
  ['R to the jelly', [[640, -120], [900, 60]], [760, 0], [760, 0], () => c.press('R'), [0.25, 0.37, 0.55, 2.6, 3.7]],
  ['Its light is put out', [[900, 60]], [500, 0], [760, 0], () => { }, [0.05, 0.2, 0.4, 0.9, 3], { 0.1: () => { for (let i = 0; i < 4; i++) w.damage({ isChampion: true, team: 'red' }, j, 50); }, 1: () => { j.relightAt = w.time + 1.7; } }],
];
o.width = W * N; o.height = H * rows.length; const g = o.getContext('2d');
for (const [r, [name, at, jp, cur, act, times, then = {}]] of rows.entries()) {
  c.stop(); step(90); Object.assign(c.pos, { x: -400, z: Z - (r ? 0 : 500) }); foes.forEach((d, i) => Object.assign(d.pos, at[i] ? { x: -400 + at[i][0], z: Z + at[i][1] } : { x: 0, z: 2600 })); if (!j.lit) { j.relightAt = 0; step(2); } Object.assign(j.pos, { x: -400 + jp[0], z: Z + jp[1] }); j.swim = null; j.hp = 4; c.yaw = c.wantYaw = Math.PI / 2; c.cursor = { x: -400 + cur[0], z: Z + cur[1] }; step(40); act(); let t = 0;
  for (const [i, s] of times.entries()) { while (t < s - 1e-6) { step(1); t += 1 / 60; for (const k of Object.keys(then)) if (t >= +k) { const f = then[k]; delete then[k]; f(); } } L.frame(0); g.drawImage(R.domElement, i * W, r * H, W, H); g.font = 'bold 20px sans-serif'; g.fillStyle = '#fff'; g.strokeStyle = '#000'; g.lineWidth = 4; const q = `${i ? '' : name + '  '}${s} s`; g.strokeText(q, i * W + 10, r * H + 26); g.fillText(q, i * W + 10, r * H + 26); }
  if (c.zone) { c.zone.until = w.time; } step(40);
}
const gl = R.getContext(), px = new Uint8Array(4), time = n => { const a = []; for (let i = 0; i < n; i++) { const t = performance.now(); L.frame(1 / 60); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); a.push(performance.now() - t); } a.sort((x, y) => x - y); return `median ${a[n >> 1].toFixed(1)} ms, worst ${a.at(-1).toFixed(1)} ms`; };
R.setSize(1920, 1080, false); st.size = { w: 1920, h: 1080 }; st.camera.aspect = 16 / 9; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size); step(60); log.push('standing: ' + time(150)); c.press('R'); step(20); log.push('in the dark: ' + time(150)); return { jpg: o.toDataURL('image/jpeg', 0.88), log };
