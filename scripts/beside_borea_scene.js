// A champion's idle gesture and recall beside Borea's, same camera, same scale, same moments (docs/CHAMPION_STANDARDS.md: hold it against Borea before showing it).
// Run: node scripts/game_shots.mjs --run scripts/beside_borea_scene.js --out review/beside.jpg        put `globalThis.WHO = ['kit']` in front for a part
const L = lab, st = L.stage, sel = document.getElementById('champion'), I = 400, Iy = 300, N = 9, W = 960, H = 720, WHO = globalThis.WHO ?? ['kit', 'hadal'], k = document.createElement('canvas'); k.width = I * N; k.height = Iy * 2 * WHO.length; const q = k.getContext('2d'), log = [];
for (const [r, who] of WHO.entries()) {
  const old = L.champion; sel.value = who; sel.onchange({ target: sel }); for (let i = 0; i < 200 && (!L.champion || L.champion === old || L.champion.def.id !== who); i++) await new Promise(f => setTimeout(f, 100)); if (L.champion.def.id !== who) throw new Error(who + ' did not load'); L.manual = true;
  const c = L.champion, w = L.world; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
  L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
  const R = st.renderer; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
  for (let i = 0; i < 200 && !st.views.get(c); i++) await new Promise(f => setTimeout(f, 50)); const model = st.views.get(c).puppet ?? st.views.get(c);
  const home = { x: -140, z: 640 };
  [['idle', 1500, [1.2, 1.9, 2.6, 3.3, 4.0, 4.7, 5.4, 6.1, 6.8]], ['recall', 2250, [.6, 1.4, 2.4, 3.6, 4.8, 6.0, 6.8, 7.2, 7.6]]].forEach(([what, zoom, at], m) => {
    c.stop(); for (let i = 0; i < 40; i++) { Object.assign(c.pos, home); c.yaw = c.wantYaw = 0.3; if (c.pet) Object.assign(c.pet.pos, { x: 60, z: 700 }); L.frame(1 / 60); } st.zoom = st.zoomTarget = zoom; if (what === 'recall') c.recall(); let t = 0;
    at.forEach((x, n) => { while (t < x) { L.frame(1 / 60); t += 1 / 60; } const X = n * I, Y = (m * WHO.length + r) * Iy; q.drawImage(R.domElement, 0, 0, W, H, X, Y, I, Iy); q.font = '600 16px sans-serif'; q.fillStyle = '#fff'; q.strokeStyle = '#000'; q.lineWidth = 4; const s = `${n ? '' : c.def.name + ', ' + what + '  '}${t.toFixed(1)} ${(model?.anim?.current?.name ?? model?.anim?.name) ?? ''}`; q.strokeText(s, X + 8, Y + 20); q.fillText(s, X + 8, Y + 20); }); for (let i = 0; i < 90; i++) L.frame(1 / 60); log.push(`${who} ${what}: done`); });
}
return { jpg: k.toDataURL('image/jpeg', .88), log };
