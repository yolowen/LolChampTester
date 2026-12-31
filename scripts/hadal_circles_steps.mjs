// The lines between Hadal's zones, whole screen. Run: node scripts/game_shots.mjs --pages scripts/hadal_circles_steps.mjs --query "&scenario=lane" --cols 2 --out review/hadal_circles/film.jpg
const at = (x, z, jx, jz) => `const { c, j, go } = T; c.stop(); Object.assign(c.pos, { x: ${x}, z: ${z} }); Object.assign(j.pos, { x: ${jx}, z: ${jz} }); j.swim = null; go(1.2);`, step = (name, code) => [name, new Function('lab', `return (async () => { ${code}; return { zone: T.c.depth, far: Math.round(Math.hypot(T.c.pos.x - T.j.pos.x, T.c.pos.z - T.j.pos.z)) }; })()`)];
export default [
  step('Sunlight, far from a line: faint', `const s = document.getElementById('champion'); s.value = 'hadal'; s.onchange({ target: s }); for (let i = 0; i < 200 && lab.champion?.def.id !== 'hadal'; i++) await new Promise(r => setTimeout(r, 100)); lab.manual = true; const c0 = lab.champion, w = lab.world; w.options.noCooldowns = true; c0.slots.R.rank = 1; globalThis.T = { c: c0, w, j: c0.pet, go: n => { for (let i = 0; i < Math.round(n * 60); i++) lab.frame(1 / 60); } }; lab.controls.look = function () { this.hovered = null; return { ground: this.c.cursor, unit: null }; }; T.go(3); { ${at(0, 500, 60, 640)} }`),
  step('Sunlight, about to leave', at(0, 500, 60, 930)),
  step('just crossed into Twilight', `${at(0, 510, 60, 990)} c.orderMove({ x: 0, z: 200 }); go(0.16)`),
  step('Twilight, middle', at(0, 500, 60, 1250)),
  step('Twilight, about to enter the Abyss', at(0, 500, 60, 1450)),
  step('the Abyss, thread nearly tight', at(0, 500, 60, 1880)),
  step('E: on its way', `${at(0, 500, 60, 640)} c.cursor = { x: 420, z: 60 }; c.press('E'); go(0.4)`),
  step('E: drawing anew', 'T.go(0.62)'),
  step('E: settled', 'T.go(0.8)'),
  step('Q with glow', `T.c.cursor = { x: -500, z: 500 }; T.c.press('Q'); T.go(0.15)`),
];
