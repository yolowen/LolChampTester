// The four pairs of Hadal's kit from the game's own camera: every key pressed, and pressed again. One row a key: his half, then the jelly's (docs/HADAL_KIT5.md).
// Run: node scripts/game_shots.mjs --run scripts/hadal_twopart_scene.js --out review/hadal_twopart/pairs.jpg        `globalThis.ONLY = ['Q']` in front for some rows, `globalThis.ZOOM = 1500`
const L = lab, st = L.stage, sel = document.getElementById('champion'); if (L.champion.def.id !== 'hadal') { sel.value = 'hadal'; sel.onchange({ target: sel }); }
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('hadal did not load'); L.manual = true;
const c = L.champion, w = L.world; if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; }; for (let i = 0; i < 200 && !st.views.get(c); i++) await new Promise(f => setTimeout(f, 50));
for (const s of Object.values(c.slots)) s.rank ||= 1; if (L.rival) L.rival.update = () => {};
const W = 960, H = 600, R = st.renderer; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
const foes = w.units.filter(u => u !== c && u !== c.pet && u.team !== c.team && !u.isStructure && u.alive), O = { x: -140, z: 640 }, F = 1 / 60, at = (x, z) => ({ x: O.x + x, z: O.z + z });
const ROWS = { // key, where the jelly is, where the enemies stand, where he aims, when the second press comes and where it aims, the moments
  Q: [[-250, 60], [[430, -115], [560, -330]], [420, -100], .75, [620, -380], [.08, .2, .26, .36, .55, .72, .82, .92, 1.05, 1.3]],
  W: [[440, -120], [[330, -40], [560, -190]], [420, -110], 1.0, [0, 0], [.15, .3, .42, .6, .85, 1.1, 1.36, 1.44, 1.52, 1.75]],
  E: [[440, -120], [[230, -40], [590, -260]], [420, -110], .8, [0, 0], [.06, .14, .24, .45, .7, .88, 1.02, 1.12, 1.25, 1.5]],
  R: [[300, -120], [[230, -260], [470, -40]], [300, -100], 1.5, [0, 0], [.2, .45, .7, 1.0, 1.45, 1.57, 1.64, 1.69, 1.75, 1.9]] };
const rows = globalThis.ONLY ?? Object.keys(ROWS), N = 10, I = 480, Iy = 300, k = document.createElement('canvas'); k.width = I * 5; k.height = Iy * 2 * rows.length; const q = k.getContext('2d'), log = [];
for (const [r, key] of rows.entries()) {
  const [j, f, aim, second, aim2, T] = ROWS[key]; c.stop(); c.quiet?.(); c.zone = null; w.shrouds.length = 0; for (const s of Object.values(c.slots)) s.readyAt = -9; c.hp = c.maxHp;
  for (let i = 0; i < 110; i++) { Object.assign(c.pos, O); c.yaw = c.wantYaw = Math.atan2(aim[0], aim[1]); Object.assign(c.pet.pos, at(...j)); c.pet.swim = null; foes.forEach((u, n) => { u.update === undefined || (u.maxHp = u.hp = 5000); Object.assign(u.pos, f[n] ? at(...f[n]) : { x: 0, z: -4000 + 150 * n }); }); L.frame(F); }
  for (const s of Object.values(c.slots)) s.readyAt = -9; w.options.noCooldowns = false; const n0 = w.events.length; st.zoom = st.zoomTarget = globalThis.ZOOM ?? 1700; const eye = at(180, -60); let t = 0, again = false; c.cursor = at(...aim); c.press(key);
  T.forEach((x, n) => { while (t < x) { if (!again && t >= second) { again = true; c.cursor = at(...aim2); c.press(key); } L.frame(F); t += F; } const X = (n % 5) * I, Y = (2 * r + Math.floor(n / 5)) * Iy; q.drawImage(R.domElement, 0, 0, W, H, X, Y, I, Iy); q.font = '600 18px sans-serif'; q.fillStyle = '#fff'; q.strokeStyle = '#000'; q.lineWidth = 4; const s = `${key}${again ? ' again' : ''}  ${t.toFixed(2)}`; q.strokeText(s, X + 8, Y + 22); q.fillText(s, X + 8, Y + 22); });
  log.push([key, w.events.slice(n0).filter(e => e.type === 'damage').map(e => `${e.label}>${e.target} ${Math.round(e.dealt)}`).join(', ')]);
}
return { jpg: k.toDataURL('image/jpeg', 0.9), log };
