// recall_film_scene.js - the whole recall as 120 small pictures (rows of 12, 12 a second, starting 0.5 s before B), for the sound page.
//   node scripts/game_shots.mjs --run scripts/recall_film_scene.js --out review/sounds_recall/film.jpg
const L = lab, st = L.stage, c = L.champion, R = st.renderer, S = 360, N = 12, step = n => { for (let i = 0; i < n; i++) L.frame(1 / 60); };
for (const u of [...L.world.units]) if (u.isMinion && u.alive) u.die(null); L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
R.setPixelRatio(1); R.setSize(S, S, false); st.size = { w: S, h: S }; st.camera.aspect = 1; st.camera.fov = 30; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size); st.zoom = st.zoomTarget = 1700;
c.stop(); Object.assign(c.pos, { x: -200, z: 600 }); step(300); const o = document.createElement('canvas'); o.width = S * N; o.height = S * 10; const g = o.getContext('2d'), log = []; let landed = 0;
for (let i = 0; i < 120; i++) { if (i === 6) c.recall(); step(5); g.drawImage(R.domElement, i % N * S, (i / N | 0) * S, S, S); if (!landed && i > 6 && c.pos.x === c.home.x && c.pos.z === c.home.z) landed = i; }
log.push(`home on picture ${landed} (expected about 101)`); return { jpg: o.toDataURL('image/jpeg', 0.82), log };
