// restart_memory_scene.js - does "Start over" give everything back? Starts over six times in the middle of a fight and counts shapes, pictures, shaders and running effects after each: every column must stay level.
//   node scripts/game_shots.mjs --run scripts/restart_memory_scene.js --out review/restart.jpg   (WHO: 'kit' or 'hadal'; MODE: 'match', 'lane' or 'dummies'; FOE: 'guardian' or 'hadal')
const WHO = globalThis.WHO ?? 'kit', MODE = globalThis.MODE ?? 'match', log = [], pick = document.getElementById('champion'), sc = document.getElementById('scenario'), R = lab.stage.renderer, draw = R.render, nothing = () => {};
const next = async go => { const was = lab.world; go(); for (let i = 0; i < 600 && (!lab.world || lab.world === was); i++) await new Promise(r => setTimeout(r, 100)); if (!lab.world || lab.world === was) throw new Error('did not start'); };
const step = n => { for (let i = 0; i < n; i++) { R.render = i === n - 1 ? draw : nothing; lab.frame(1 / 60); } R.render = draw; };
lab.manual = true; sc.value = MODE; document.getElementById('foe').value = globalThis.FOE ?? 'guardian'; await next(() => { pick.value = WHO; pick.onchange({ target: pick }); });
for (let i = 0; i <= 6; i++) {
  if (i) await next(() => document.getElementById('again').click()); step(20); const m = R.info.memory; log.push([m.geometries, m.textures, R.info.programs.length, lab.fx.live.length, lab.fx.glow.busy, lab.stage.views.size].join(' '));
  const c = lab.champion; for (const s of Object.values(c.slots)) s.rank ||= 1; c.cursor = { x: c.pos.x, z: c.pos.z - 400 }; for (const k of ['E', 'W', 'Q']) { c.press(k); step(40); }   // leave something lying about: feathers, dust, sand
}
log.unshift('shapes pictures shaders effects glowing bodies'); return { jpg: R.domElement.toDataURL('image/jpeg', 0.8), log };
