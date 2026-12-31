// recall_check_scene.js - the recall under test: every frame looked at for black pixels, cancelled at many moments, with glow off, after a champion switch. Prints the findings; the picture shows the cancels.
//   node scripts/game_shots.mjs --run scripts/recall_check_scene.js --out review/recall/check.jpg [--glb review/recall/try.glb]
const L = lab, st = L.stage, fx = L.world.fx, glow = st.glow, cv = st.renderer.domElement, step = 1 / 30, log = [], c = L.champion;
for (const u of [...L.world.units]) if (u.isMinion && u.alive) u.die(null);
const small = document.createElement('canvas'); small.width = 160; small.height = 90; const g = small.getContext('2d', { willReadFrequently: true });
const black = () => { g.drawImage(cv, 0, 0, 160, 90); const d = g.getImageData(0, 0, 160, 90).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] + d[i + 1] + d[i + 2] < 4) n++; return n; };
const place = () => { c.stop(); c.cancelRecall(); Object.assign(c.pos, { x: 0, z: 600 }); for (let i = 0; i < 60; i++) L.frame(step); }, clean = () => fx.live.filter(e => e.shine).length;
const sheet = document.createElement('canvas'); sheet.width = 6 * 420; sheet.height = 3 * 420; const s = sheet.getContext('2d'); s.font = 'bold 22px Arial'; let k = 0;
const snap = t => { const h = cv.height, w = Math.min(cv.width, h); s.drawImage(cv, (cv.width - w) / 2, 0, w, h, k % 6 * 420, (k / 6 | 0) * 420, 418, 418); s.fillStyle = '#fff'; s.fillText(t, k % 6 * 420 + 10, (k / 6 | 0) * 420 + 28); k++; };
place(); const idle = black(); let worst = 0, at = 0, slow = 0; c.recall(); for (let i = 0; i < 285; i++) { const t0 = performance.now(); L.frame(step); slow = Math.max(slow, performance.now() - t0); const b = black(); if (b > worst) { worst = b; at = i * step; } }
log.push(`black pixels: standing ${idle}, worst in the recall ${worst} at ${at.toFixed(2)} s; slowest frame on the processor ${slow.toFixed(0)} ms; home ${Math.hypot(c.pos.x - c.home.x, c.pos.z - c.home.z).toFixed(1)}; left over ${clean()}; busy ${glow.busy}`);
for (const [t, how] of [[0.5, 'move'], [1.3, 'move'], [3, 'move'], [5.9, 'hurt'], [6.6, 'move'], [7.8, 'hurt']]) {
  place(); c.recall(); for (let i = 0; i < t / step; i++) L.frame(step); if (how === 'move') c.orderMove({ x: 260, z: 700 }); else c.takeDamage(20, null);
  for (const [w, n] of [[3, 0.1], [6, 0.3]]) { for (let i = 0; i < w; i++) L.frame(step); snap(`${how} at ${t} s, +${n} s`); } for (let i = 0; i < 40; i++) L.frame(step); log.push(`${how} at ${t} s: recall ${c.recallEnds ? 'STILL ON' : 'off'}, clip ${c.clip.name}, left over ${clean()}, busy ${glow.busy}, lights ${glow.lights.map(l => l.intensity.toFixed(0))}`);
}
glow.set(false); place(); c.recall(); let b2 = 0; const want = [0.5, 1.4, 3.1, 5.9, 6.3, 7.1]; for (let i = 0; i < 285; i++) { L.frame(step); b2 = Math.max(b2, black()); if (want.length && i * step >= want[0]) snap(`glow off, ${want.shift()} s`); } log.push(`glow off: worst black ${b2}, left over ${clean()}, busy ${glow.busy}`); glow.set(true);
return { jpg: sheet.toDataURL('image/jpeg', 0.85), log };
