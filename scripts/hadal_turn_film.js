// A real film (mp4) of Hadal turning (hadalturn.js), then attacking, played in the game with the model of --extra. yolowen's camera, first near, then at the real distance. SHEET = true gives still frames instead.
// Run: node scripts/game_shots.mjs --run scripts/hadal_turn_film.js --extra review/hadal_moves/jelly2.glb --out review/hadal_moves/turn_film.mp4
const SHEET = false;
const { HadalModel } = await import(performance.getEntriesByType('resource').map(r => r.name).findLast(n => n.includes('/view/hadalmodel.js'))), load = HadalModel.load; HadalModel.load = p => load.call(HadalModel, p, EXTRA);
const L = lab, st = L.stage, sel = document.getElementById('champion'); sel.value = 'hadal'; sel.onchange({ target: sel });
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('Hadal did not load'); L.manual = true;
const c = L.champion, w = L.world, step = n => { for (let i = 0; i < n; i++) L.frame(1 / 60); }; w.options.noCooldowns = true; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
const { Dummy } = await import('/src/engine/unit.js'), foe = w.add(new Dummy({ name: 'foe', pos: { x: 0, z: 400 } })); await st.addUnit(foe); foe.maxHp = foe.hp = 1e6;
const W = 1280, H = 720, R = st.renderer; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
const o = document.createElement('canvas'); o.width = W; o.height = H; const g = o.getContext('2d'), model = st.views.get(c).puppet, log = ['clips ' + model.anim.names.join(' ')];
const go = (x, z) => () => c.orderMove({ x, z }), aim = () => { c.cursor = { x: foe.pos.x, z: foe.pos.z }; }, Q = () => { aim(); c.press('Q'); };
const acts = [[0, 'Turning', go(300, 560)], [1.5, 'Turning', go(300, 900)], [2.3, 'Turning', go(-300, 900)], [3.6, 'Turning', go(-300, 480)], [4.7, 'Turning', go(200, 480)], [5.9, 'Straight back', go(-350, 480)], [7.1, 'Straight back', go(300, 480)], [8.3, 'Quick zigzag', go(-100, 760)], [8.65, 'Quick zigzag', go(200, 800)], [9.0, 'Quick zigzag', go(-200, 860)], [9.35, 'Quick zigzag', go(200, 900)], [9.7, 'Quick zigzag', go(-100, 960)], [10.7, 'Stab, rip, attacks', () => { Object.assign(foe.pos, { x: c.pos.x + 230, z: c.pos.z }); Q(); }], [11.7, 'Stab, rip, attacks', Q], [12.5, 'Stab, rip, attacks', () => { aim(); c.orderAttack(foe); }]], LEN = 16.5;
let rec, track, bits = []; const type = ['video/mp4;codecs=avc1.640028', 'video/mp4', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t));
if (!SHEET) { const s = o.captureStream(0); track = s.getVideoTracks()[0]; rec = new MediaRecorder(s, { mimeType: type, videoBitsPerSecond: 5e6 }); rec.ondataavailable = e => bits.push(e.data); rec.start(); }
const shots = [], times = SHEET ? [.6, 1.1, 1.5, 4.8, 5.3, 5.5, 5.7, 6.0, 6.7, 6.8, 6.9, 7.1, 8.8, 9.6, 9.8, 10.72, 10.8, 10.85, 10.9, 11.1, 11.75, 11.85, 12.0, 12.2] : []; let slow = 0, clock = performance.now();
for (const [part, zoom] of (SHEET ? [1250] : [1250, 2250]).entries()) {
  c.stop(); step(120); Object.assign(c.pos, { x: -160, z: 640 }); Object.assign(foe.pos, { x: 0, z: -3000 }); c.yaw = c.wantYaw = Math.PI / 2; c.hp = c.maxHp; st.zoom = st.zoomTarget = zoom; step(40); const list = [...acts]; let name = '', n = 0;
  for (let f = 0; f < LEN * 60; f++) {
    const t = f / 60; while (list.length && t >= list[0][0]) { const a = list.shift(); name = a[1]; a[2](); } const t0 = performance.now(); L.frame(1 / 60); g.drawImage(R.domElement, 0, 0);
    g.font = '600 24px sans-serif'; g.fillStyle = '#fff'; g.strokeStyle = 'rgba(0,0,0,.7)'; g.lineWidth = 5; const s = `${name}   (${part ? 'normal game distance' : 'zoomed in'})`; g.strokeText(s, 28, 44); g.fillText(s, 28, 44); slow = Math.max(slow, performance.now() - t0);
    if (SHEET) { if (n < times.length && t >= times[n]) { const k = document.createElement('canvas'); k.width = 480; k.height = 400; k.getContext('2d').drawImage(o, W / 2 - 288, H / 2 - 240, 576, 480, 0, 0, 480, 400); shots.push([k, `${t.toFixed(2)} ${model.anim.current?.name}`]); n++; } continue; }
    track.requestFrame(); clock = Math.max(clock + 1000 / 60, performance.now() - 40); const d = clock - performance.now(); if (d > 0) await new Promise(r => setTimeout(r, d));
  }
}
log.push(`slowest picture ${slow.toFixed(0)} ms`, type);
if (SHEET) { const N = 6, k = document.createElement('canvas'); k.width = 480 * N; k.height = 400 * Math.ceil(shots.length / N); const q = k.getContext('2d'); shots.forEach(([p, s], i) => { const x = i % N * 480, y = Math.floor(i / N) * 400; q.drawImage(p, x, y); q.font = '600 20px sans-serif'; q.fillStyle = '#fff'; q.fillText(s, x + 10, y + 390); }); return { jpg: k.toDataURL('image/jpeg', .88), log }; }
await new Promise(r => { rec.onstop = r; rec.stop(); }); const url = await new Promise(r => { const f = new FileReader(); f.onload = () => r(f.result); f.readAsDataURL(new Blob(bits, { type: 'video/mp4' })); }); return { jpg: url, log };
