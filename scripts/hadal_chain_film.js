// A real film (mp4) of Hadal's basic attacks in a chain at three attack speeds, from the game camera (56 degrees down, 2,250 away), then the same picture enlarged. Each part ends with him swimming off.
// node scripts/game_shots.mjs --run scripts/hadal_chain_film.js --out review/hadal_punch/attacks.mp4
const L = lab, st = L.stage, sel = document.getElementById('champion'), R = st.renderer, F = 1 / 60, log = [];
if (L.champion.def.id !== 'hadal') { sel.value = 'hadal'; sel.onchange({ target: sel }); } for (let i = 0; i < 300 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); L.manual = true;
const c = L.champion, w = L.world, foe = w.units.find(u => u.isChampion && u !== c); foe.update = () => {}; if (w.lane) { w.lane.nextWave = Infinity; w.lane.queue = []; } for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null); L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; }; for (let i = 0; i < 200 && !(st.views.get(c) && st.views.get(c.pet)); i++) await new Promise(f => setTimeout(f, 50));
const W = 1280, H = 720, V = st.camera.position.constructor; R.setPixelRatio(1); R.setSize(1920, 1080, false); st.size = { w: 1920, h: 1080 }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size); st.zoom = st.zoomTarget = 2250;
const o = document.createElement('canvas'); o.width = W; o.height = H; const g = o.getContext('2d'), base = { ...c.bought }, HOME = { x: -60, z: 640 }, D = 195, YAW = 1.75;
const type = ['video/mp4;codecs=avc1.640028', 'video/mp4', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t)), bits = [], s = o.captureStream(0), track = s.getVideoTracks()[0], rec = new MediaRecorder(s, { mimeType: type, videoBitsPerSecond: 8e6 }); rec.ondataavailable = e => bits.push(e.data); rec.start();
let clock = performance.now(), slow = 0; const text = (t, y, px) => { g.font = `600 ${px}px sans-serif`; g.fillStyle = '#fff'; g.strokeStyle = 'rgba(0,0,0,.75)'; g.lineWidth = 6; g.strokeText(t, 26, y); g.fillText(t, 26, y); };
for (const near of [false, true]) for (const [speed, name] of [[.64, 'Level 1: 0.64 attacks a second'], [.94, 'Level 11 with some items: 0.94 a second'], [1.417, 'Level 18, fastest possible: 1.42 a second']]) {
  let held = true; const put = () => { if (held) { Object.assign(c.pos, HOME); Object.assign(foe.pos, { x: HOME.x + Math.sin(YAW) * D, z: HOME.z + Math.cos(YAW) * D }); foe.yaw = foe.wantYaw = YAW + Math.PI; } foe.hp = foe.maxHp; foe.shove = null; Object.assign(c.pet.pos, { x: -560, z: 760 }); c.pet.swim = null; };
  c.bought = { ...base, attackSpeed: speed / c.def.stats.attackSpeed - 1 - c.grown('attackSpeed') }; c.stop(); c.yaw = c.wantYaw = YAW; for (let i = 0; i < 90; i++) { put(); L.frame(F); }
  const blows = near ? 4 : 4, leave = .35 + blows / speed - .55 / speed, len = leave + 1.1; log.push(`${name}: ${c.attackSpeed.toFixed(3)}, ${len.toFixed(1)} s`);
  for (let f = 0; f < len * 60; f++) {
    const t = f / 60, t0 = performance.now(); if (f === 20) c.orderAttack(foe); if (held && t >= leave) { held = false; c.orderMove({ x: HOME.x - 420, z: HOME.z + 40 }); } put(); L.frame(F);
    if (near) { const m = new V(HOME.x + 60, 80, HOME.z).project(st.camera), cw = 1920 / 2.5, ch = 1080 / 2.5, x = (m.x + 1) / 2 * 1920 - cw / 2, y = (1 - m.y) / 2 * 1080 - ch / 2; g.drawImage(R.domElement, x, y, cw, ch, 0, 0, W, H); } else g.drawImage(R.domElement, 0, 0, W, H);
    text(name, 48, 30); text(near ? 'enlarged' : 'normal game distance', 84, 22); slow = Math.max(slow, performance.now() - t0);
    track.requestFrame(); clock = Math.max(clock + 1000 / 60, performance.now() - 40); const d = clock - performance.now(); if (d > 0) await new Promise(r => setTimeout(r, d));
  }
}
log.push(`slowest picture ${slow.toFixed(0)} ms`, type); await new Promise(r => { rec.onstop = r; rec.stop(); }); const url = await new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(new Blob(bits, { type: 'video/mp4' })); }); return { jpg: url, log };
