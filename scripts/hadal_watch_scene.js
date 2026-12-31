// Hadal's idle (The Watch, light out) and his recall (The Diving Bell), played for real in the game from yolowen's camera, with the rules checked on the way.
// Run: node scripts/game_shots.mjs --run scripts/hadal_watch_scene.js --out review/hadal_watch/film.jpg        ROWS below: which rows; put `globalThis.ONLY = [0, 1]` in front for a part
const L = lab, st = L.stage, sel = document.getElementById('champion'); sel.value = 'hadal'; sel.onchange({ target: sel });
for (let i = 0; i < 200 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); if (L.champion.def.id !== 'hadal') throw new Error('Hadal did not load'); L.manual = true;
const c = L.champion, w = L.world; for (const u of w.units) if (u.isChampion && u !== c) { u.update = () => {}; Object.assign(u.pos, { x: 0, z: -4000 }); } if (w.lane) w.lane.nextWave = Infinity; for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null);
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; };
const W = 960, H = 720, R = st.renderer; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size);
const model = st.views.get(c).puppet, j = c.pet, log = [], home = { x: -140, z: 640 }, bones = []; model.group.traverse(b => { if (b.isBone) bones.push(b); });
const near = () => Object.assign(j.pos, { x: 20, z: 700 }), side = yaw => () => { Object.assign(j.pos, { x: -330, z: 520 }); c.yaw = c.wantYaw = yaw; }, far = () => Object.assign(j.pos, { x: 560, z: 260 }), I = 400, Iy = 300, N = 9;
const all = [
 ['he stops: plants, watches', 1050, side(0.3), [.5, 1.15, 1.4, 2.4, 3.2, 3.9, 4.7, 5.5, 6.2]],
 ['after a while: listens', 1050, side(0.3), [13.0, 14.2, 15.2, 16.5, 17.0, 17.3, 18.6, 19.9, 21.5], {}, 1],
 ['light out: curls up', 1050, () => { side(0.3)(); j.putOut(); }, [.2, .5, .9, 1.5, 2.4, 3.2, 12.1, 12.8, 14.6]],
 ['recall, jelly far away', 2250, () => { far(); c.recall(); }, [.05, .5, 1.0, 1.5, 1.9, 2.4, 2.9, 3.4, 3.75]],
 ['its heartbeat, home', 2250, null, [4.55, 5.25, 5.6, 6.35, 7.08, 7.5, 7.7, 7.9, 8.4]],
 ['close to it', 1200, () => { near(); c.recall(); }, [.45, 1.4, 2.4, 3.4, 5.0, 6.2, 6.9, 7.4, 7.7]],
 ['broken off by walking', 1700, () => { far(); c.recall(); }, [1.0, 2.2, 3.4, 3.55, 3.7, 3.9, 4.2, 4.6, 5.2], { 3.45: () => c.orderMove({ x: -340, z: 700 }) }],
 ['The Watch, seen from other sides', 1050, side(-1.3), [2.4, 3.0, 3.5, 4.1, 4.6, 5.1, 5.7, 6.2, 6.8], { 4.3: side(2.6) }],
 ['light put out on the way', 1700, () => { far(); c.recall(); }, [.6, .85, 1.3, 1.9, 2.9, 3.75, 5.3, 7.5, 8.5], { .8: () => j.putOut() }]], rows = (globalThis.ONLY ?? all.map((_, i) => i)).map(i => all[i]);
const k = document.createElement('canvas'); k.width = I * N; k.height = Iy * rows.length; const q = k.getContext('2d'), tops = []; let t = 0, last = null;
rows.forEach(([name, zoom, act, at, then = {}, skip], r) => { then = { ...then };
  if (act) { if (!j.alive) j.join(); c.stop(); c.hp = c.maxHp; Object.assign(c.pos, home); c.yaw = c.wantYaw = 0.3; for (let i = 0; i < 40; i++) { Object.assign(c.pos, home); j.join(); L.frame(1 / 60); } st.zoom = st.zoomTarget = zoom; model.still = 0; model.base = null; act(); t = 0; last = null; } let n = 0, was = j.pos, most = 0;
  while (n < N) { L.frame(skip && t < 9 ? 1 / 20 : 1 / 60); t += skip && t < 9 ? 1 / 20 : 1 / 60; for (const x of Object.keys(then)) if (t >= +x) { then[x](); delete then[x]; }
    const now = bones.map(b => b.quaternion.clone()); if (last && t > 9 * (skip ?? 0)) now.forEach((a, i) => { const d = a.angleTo(last[i]) * 180 / Math.PI; if (d > 50) tops.push(`${name} ${t.toFixed(2)} ${bones[i].name} ${d.toFixed(0)}`); }); last = now;
    if (t >= at[n] - 1e-3) { q.drawImage(R.domElement, 0, 0, W, H, n * I, r * Iy, I, Iy); q.font = '600 16px sans-serif'; q.fillStyle = '#fff'; q.strokeStyle = '#000'; q.lineWidth = 4; const s = `${n ? '' : name + '  '}${t.toFixed(2)} ${model.anim.current?.name}`; q.strokeText(s, n * I + 8, r * Iy + 20); q.fillText(s, n * I + 8, r * Iy + 20); n++; } }
  const jellies = [...st.views].filter(([u, v]) => u.def?.figure === 'heartjelly' && v.root.visible).length; log.push(`${name}: jellies on screen ${jellies}, jelly at ${Math.round(j.pos.x)} ${Math.round(j.pos.z)}, lit ${j.lit}, locked ${j.locked}`); });
log.push('over 50 degrees in one picture: ' + (tops.slice(0, 30).join(' | ') || 'none')); return { jpg: k.toDataURL('image/jpeg', .88), log };
