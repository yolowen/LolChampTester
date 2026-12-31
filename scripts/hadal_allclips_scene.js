// Every clip of Hadal's real body in the game's own light, close up, MOMENTS pictures each: for finding what pokes through after the body or the lance has changed. globalThis.PICK = ['stab', ...] picks clips, YAW and PITCH turn the camera, FROM/TO cut the list, SIZE and MOMENTS.
// Run: node scripts/game_shots.mjs --run scripts/hadal_allclips_scene.js --out review/hadal_skin/clips.jpg
const L = lab, st = L.stage, res = performance.getEntriesByType('resource').map(r => r.name), THREE = await import(res.find(n => /deps\/three\.js/.test(n))), { HadalModel } = await import('/src/view/hadalmodel.js'), b = await HadalModel.load();
const c = L.champion; c.stop(); L.manual = true; for (const u of [...L.world.units]) if (u.isMinion) u.gone = true; if (L.world.lane) { L.world.lane.nextWave = Infinity; L.world.lane.queue = []; } for (let i = 0; i < 30; i++) L.frame(1 / 30);
const cam = st.camera, R = st.renderer, S = globalThis.SIZE ?? 260, M = globalThis.MOMENTS ?? 3, at = { x: 20, z: 620 }, face = 0.5, all = globalThis.PICK ?? b.anim.names.slice(globalThis.FROM ?? 0, globalThis.TO ?? 99), across = Math.max(M, Math.floor(12 / M) * M);
st.views.get(c).root.visible = false; const root = new THREE.Group(); root.position.set(at.x, 0, at.z); root.rotation.y = face; root.add(b.group); st.scene.add(root); R.setPixelRatio(1); R.setSize(S, S, false); st.size = { w: S, h: S }; st.glow?.resize?.(st.size);
const o = document.createElement('canvas'), g = o.getContext('2d'); o.width = across * S; o.height = Math.ceil(all.length * M / across) * S; g.font = 'bold 15px sans-serif';
const hips = b.group.getObjectByName('hips'), chest = b.group.getObjectByName('chest') ?? hips, h = new THREE.Vector3(), p = new THREE.Vector3(), yaw = face + (globalThis.YAW ?? 0.25), pitch = globalThis.PITCH ?? 0.35; let n = 0;
for (const name of all) {
  b.anim.play(name, { fade: 0 }); const a = b.anim.current.action, T = a.getClip().duration;
  for (let i = 0; i < M; i++) {
    a.time = T * (M === 1 ? 0.5 : 0.12 + 0.72 * i / (M - 1)); b.anim.update(0); b.group.updateWorldMatrix(true, true); hips.getWorldPosition(h); chest.getWorldPosition(p); h.lerp(p, 0.4);
    cam.fov = 30; cam.aspect = 1; const far = globalThis.FAR ?? 560; cam.position.set(h.x + Math.sin(yaw) * Math.cos(pitch) * far, h.y + Math.sin(pitch) * far, h.z + Math.cos(yaw) * Math.cos(pitch) * far); cam.lookAt(h); cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
    if (!st.glow?.render()) R.render(st.scene, cam); const x = n % across * S, y = Math.floor(n / across) * S; g.drawImage(R.domElement, x, y, S, S); g.lineWidth = 3; g.strokeStyle = '#000'; g.fillStyle = '#fff'; g.strokeText(`${name} ${a.time.toFixed(2)}`, x + 6, y + 18); g.fillText(`${name} ${a.time.toFixed(2)}`, x + 6, y + 18); n++;
  }
}
return { jpg: o.toDataURL('image/jpeg', 0.9), log: [String(all.length)] };
