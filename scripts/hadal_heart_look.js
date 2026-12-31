// The heart-jelly from the game camera (56 degrees down, 2,250 away): beside Hadal, enlarged, and in what it does. One row a look (`globalThis.LOOKS`, names known to view/heartjelly.js of the copy that is looked at; default: only what is in the game).
// node scripts/game_shots.mjs --site http://localhost:5190 --run scripts/hadal_heart_look.js --out review/hadal_heart/now.jpg        globalThis.SHOTS = some of the names below; CLOSE = 1: camera near, to find faults
const L = lab, st = L.stage, sel = document.getElementById('champion'), R = st.renderer, F = 1 / 60, W = 1920, H = 1080, log = [];
if (L.champion.def.id !== 'hadal') { sel.value = 'hadal'; sel.onchange({ target: sel }); } for (let i = 0; i < 300 && L.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); L.manual = true;
const c = L.champion, w = L.world, foe = w.units.find(u => u.isChampion && u !== c); if (w.lane) { w.lane.nextWave = Infinity; w.lane.queue = []; } for (const u of [...w.units]) if (u.isMinion && u.alive) u.die(null); if (L.rival) L.rival.update = () => {};
L.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; }; for (let i = 0; i < 200 && !(st.views.get(c) && st.views.get(c.pet)); i++) await new Promise(f => setTimeout(f, 50)); for (const s of Object.values(c.slots)) s.rank ||= 1;
const j = c.pet, V = st.camera.position.constructor, O = { x: -60, z: 640 }; R.setPixelRatio(1); R.setSize(W, H, false); st.size = { w: W, h: H }; st.camera.aspect = W / H; st.camera.updateProjectionMatrix(); st.glow?.resize?.(st.size); st.zoom = st.zoomTarget = globalThis.CLOSE ? 1000 : 2250;
const draw = R.render.bind(R), glow = st.glow.render.bind(st.glow); let dry = false; R.render = (...a) => { if (!dry) draw(...a); }; st.glow.render = () => dry || glow();
const run = (T, hold) => { const n = Math.round(T / F); for (let i = 0; i < n; i++) { dry = i < n - 1; hold?.(); L.frame(F); } dry = false; };
const rest = (jx = 190, jz = 40, yaw = 0.7) => { if (!c.alive) { c.respawnAt = 0; L.frame(F); } c.stop(); c.quiet?.(); if (c.zone) c.zone.until = w.time; run(L.jellyFell ? 5 : 1.6, () => { Object.assign(c.pos, O); c.yaw = c.wantYaw = yaw; if (!j.alive) j.join(); Object.assign(j.pos, { x: O.x + jx, z: O.z + jz }); j.swim = null; Object.assign(foe.pos, { x: 0, z: -4000 }); foe.hp = foe.maxHp; }); for (const s of Object.values(c.slots)) s.readyAt = -9; L.jellyFell = false; };
// name: [what to do, how wide a piece of the 1920 picture is cut out, what stands in its middle]
const SHOTS = {
  'game distance': [() => rest(), 640, () => ({ x: O.x + 95, y: 90, z: O.z + 10 })],
  'enlarged': [() => rest(), 250, () => ({ ...j.pos, y: 130 })],
  'pulse': [() => { rest(); const m = st.views.get(j).puppet; for (let i = 0; i < 200 && m.phase % 1 > .1; i++) run(F); run(.2); }, 250, () => ({ ...j.pos, y: 130 })],
  'Q swims': [() => { rest(); c.cursor = { x: O.x + 300, z: O.z - 80 }; c.press('Q'); run(.6); c.cursor = { x: O.x + 800, z: O.z - 260 }; c.press('Q'); run(.22); }, 300, () => ({ ...j.pos, y: 130 })],
  'W bursts': [() => { rest(330, 20); c.cursor = { x: O.x + 400, z: O.z + 20 }; c.press('W'); run(1.0); c.press('W'); run(.47); }, 420, () => ({ ...j.pos, y: 110 })],
  'E spins': [() => { rest(330, 20); c.cursor = { x: O.x - 300, z: O.z + 20 }; c.press('E'); run(.9); c.press('E'); run(.24); }, 420, () => ({ ...j.pos, y: 110 })],
  'dim (R)': [() => { rest(120, 20); c.cursor = { x: O.x + 120, z: O.z }; c.press('R'); run(1.5); }, 420, () => ({ ...j.pos, y: 110 })],
  'waits': [() => { rest(330, 20); c.cursor = { x: O.x - 300, z: O.z + 20 }; c.press('Q'); run(.9); }, 300, () => ({ ...j.pos, y: 150 })],
  'hurt': [() => { rest(); j.takeDamage(1, foe); run(F * 2); }, 250, () => ({ ...j.pos, y: 130 })],
  'defeat 2.1': [() => { rest(); c.die(null); L.jellyFell = true; run(2.12); }, 420, () => ({ ...O, y: 90 })],
  'defeat 3.8': [() => { rest(); c.die(null); L.jellyFell = true; run(3.8); }, 420, () => ({ ...O, y: 60 })] };
const names = globalThis.SHOTS ?? ['game distance', 'enlarged', 'pulse', 'Q swims', 'W bursts', 'E spins', 'dim (R)', 'waits', 'hurt', 'defeat 2.1', 'defeat 3.8'], looks = globalThis.LOOKS ?? [null], per = globalThis.PER ?? 6, S = globalThis.SIZE ?? 460, rows = Math.ceil(names.length / per), o = document.createElement('canvas'), g = o.getContext('2d'); o.width = S * Math.min(per, names.length); o.height = S * rows * looks.length;
for (const [r, look] of looks.entries()) { if (look !== null) globalThis.setJellyLook(look);
  for (const [i, n] of names.entries()) { const [act, wide, mid] = SHOTS[n]; act(); if (globalThis.CLOSE) { } const m = mid(), p = new V(m.x, m.y + (st.views.get(c).lift ?? 0), m.z).project(st.camera), a = wide * (globalThis.CLOSE ? 2.25 : 1), x = (p.x + 1) / 2 * W - a / 2, y = (1 - p.y) / 2 * H - a / 2, X = (i % per) * S, Y = (r * rows + Math.floor(i / per)) * S;
    g.imageSmoothingQuality = 'high'; g.drawImage(R.domElement, x, y, a, a, X, Y, S - 4, S - 4); g.font = '600 20px sans-serif'; g.lineWidth = 5; g.strokeStyle = '#000'; g.fillStyle = '#fff'; const t = (look ? look + ': ' : '') + n; g.strokeText(t, X + 10, Y + 26); g.fillText(t, X + 10, Y + 26); } }
return { jpg: o.toDataURL('image/jpeg', .92), log };
