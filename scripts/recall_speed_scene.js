// recall_speed_scene.js - how long one 1080p picture takes at the heavy moments of the recall, against Kit just standing there.
//   node scripts/game_shots.mjs --run scripts/recall_speed_scene.js --out review/recall/speed.jpg
const L = lab, st = L.stage, Rr = st.renderer, gl = Rr.getContext(), px = new Uint8Array(4), W = 1920, H = 1080, c = L.champion, step = 1 / 60, log = [];
Rr.setPixelRatio(1); Rr.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow.resize(st.size);
for (const u of [...L.world.units]) if (u.isMinion && u.alive) u.die(null); c.stop(); Object.assign(c.pos, { x: 0, z: 600 }); for (let i = 0; i < 90; i++) L.frame(step);
const one = () => { const t = performance.now(); L.frame(step); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now() - t; };   // waits for the card after EVERY picture; skipping some would count them all in the next one
const sum = a => { const b = [...a].sort((x, y) => x - y); return `${b[b.length >> 1].toFixed(1)} ms, slowest ${b.at(-1).toFixed(1)}`; }; for (let i = 0; i < 30; i++) one(); log.push('standing ' + sum(Array.from({ length: 120 }, one)));
for (const round of ['first recall', 'second recall']) { c.recall(); const all = Array.from({ length: 560 }, one); log.push(`${round} ${sum(all)}; over 30 ms: ${all.map((v, i) => [v, i * step]).filter(q => q[0] > 30).map(q => `${q[0].toFixed(0)} at ${q[1].toFixed(2)} s`).join(', ') || 'none'}`); c.stop(); Object.assign(c.pos, { x: 0, z: 600 }); for (let i = 0; i < 60; i++) one(); }
const o = document.createElement('canvas'); o.width = 960; o.height = 540; o.getContext('2d').drawImage(Rr.domElement, 0, 0, 960, 540); return { jpg: o.toDataURL('image/jpeg', 0.8), log };
