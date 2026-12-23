import { SLOTS } from '../engine/champion.js';
const el = (tag, cls, parent, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; parent?.append(e); return e; };

/** Health fill with the shield drawn after it; when both do not fit, the bar stands for their sum. */
const guard = (f, g, u) => { const s = u.shield, all = Math.max(u.maxHp, u.hp + s); f.style.transform = `scaleX(${u.hp / all})`; g.style.transform = `translateX(${100 * u.hp / all}%) scaleX(${s / all})`; };

export class Hud {
  constructor(root) { this.root = root; this.over = el('div', 'over', root); this.bar = el('div', 'bar', root); this.bars = new Map(); this.floaters = []; }
  setChampion(c) {
    this.c = c; this.bar.replaceChildren(); this.slots = {}; const d = c.def, p = el('div', 'passive', this.bar); p.title = d.passive ? `${d.passive.name}: ${d.passive.text}` : '';
    el('div', 'who', p, d.name); this.pips = el('div', 'pips', p); for (let i = 0; i < (d.passive?.max ?? 0); i++) el('i', '', this.pips); this.passiveText = el('div', 'ptext', p, d.passive?.name ?? '');
    const mid = el('div', 'mid', this.bar), row = el('div', 'slots', mid);
    for (const k of SLOTS) { const a = d.abilities[k], b = el('div', `slot${a ? '' : ' empty'}`, row); if (a) b.title = `${a.name}: ${a.text}`; const s = this.slots[k] = { b, shade: el('div', 'shade', b), name: el('div', 'nm', b, a?.name ?? ''), cd: el('div', 'cd', b), key: el('div', 'key', b, k), pip: el('div', 'pip', b), a }; b.dataset.key = k; s.last = {}; }
    const mk = cls => { const o = el('div', `meter ${cls}`, mid), f = el('div', 'fill', o), g = el('div', 'guard', o), t = el('span', '', o); return { f, g, t }; }; this.hp = mk('hp'); this.res = mk('res'); this.res.f.style.background = d.stats.resource?.color ?? '#777';
    this.recall = el('div', 'recall', this.root); this.recall.hidden = true; this.top = el('div', 'lane', this.root); this.top.hidden = true; this.call = el('div', 'call', this.root); this.call.hidden = true; this.hid = el('div', 'hid', this.root, 'Hidden'); this.hid.hidden = true;
  }
  update(dt, world, stage, fx) {
    const c = this.c; if (!c) return; const set = (o, k, v, f) => { if (o[k] !== v) { o[k] = v; f(v); } };
    guard(this.hp.f, this.hp.g, c); this.hp.t.textContent = `${Math.round(c.hp)} / ${c.maxHp}${c.shield ? `  +${Math.round(c.shield)}` : ''}`; this.res.f.style.transform = `scaleX(${c.maxResource ? c.resource / c.maxResource : 0})`; this.res.t.textContent = c.maxResource ? `${Math.floor(c.resource)} / ${c.maxResource}` : '';
    for (const k of SLOTS) {
      const s = this.slots[k]; if (!s.a) continue; const left = c.cooldownLeft(k), re = !!s.a.recast?.(c), poor = c.resource < c.cost(k), n = s.a.pips?.(c) ?? 0, now = c.ability(k), other = now !== s.a;
      set(s.last, 'now', now, a => { s.name.textContent = a.name; s.b.title = `${a.name}: ${a.text}`; });
      s.shade.style.transform = `scaleY(${re ? 0 : left / c.slots[k].cd})`; set(s.last, 'cd', re || left <= 0 ? '' : left < 1 ? left.toFixed(1) : String(Math.ceil(left)), v => s.cd.textContent = v); set(s.last, 'cls', `slot${re ? ' again' : ''}${other ? ' form' : ''}${poor ? ' poor' : ''}${!re && left > 0 ? ' down' : ''}`, v => s.b.className = v); set(s.last, 'n', n, v => s.pip.textContent = v ? '●'.repeat(v) : '');
    }
    const p = c.def.passive; if (p) { const t = p.timer(c), n = t ? p.max : p.stacks(c); [...this.pips.children].forEach((i, x) => i.className = x < n ? t ? 'air' : 'on' : ''); this.passiveText.textContent = t ? `${p.name} ${t.toFixed(1)}` : p.name; }
    const L = world.lane, note = world.notes.at(-1); this.top.hidden = !L; if (L) set(this.top, 'said', `Last hits ${L.slain}   ·   Next wave ${Math.max(0, Math.ceil(L.nextWave - world.time))}`, v => this.top.textContent = v);
    const fresh = note && world.time - note.at < 3; this.call.hidden = !fresh; if (fresh) { set(this.call, 'said', note.text, v => this.call.textContent = v); this.call.style.opacity = Math.min(1, (3 - world.time + note.at) * 2); }
    this.hid.hidden = !(L && c.alive && c.brush >= 0 && !world.visible(c, 'red')); if (!this.hid.hidden) { const s = stage.project(c.pos.x, 330 + c.height + c.hover, c.pos.z); this.hid.style.transform = `translate(${s.x}px,${s.y}px) translate(-50%,-100%)`; }
    this.recall.hidden = !c.recallEnds && c.alive; if (!c.alive) this.recall.textContent = `Back in ${Math.max(0, c.respawnAt - world.time).toFixed(1)}`; else if (c.recallEnds) this.recall.textContent = `Recalling ${(c.recallEnds - world.time).toFixed(1)}`;
    for (const u of world.units) { let b = this.bars.get(u); if (!b) { const o = el('div', `ubar ${u.team}${u.isMinion ? ` minion${u.kind === 'siege' ? ' big' : ''}` : u.isStructure ? ' tower' : ''}`, this.over); this.bars.set(u, b = { o, f: el('div', 'fill', o), g: el('div', 'guard', o) }); } const show = u.alive && world.visible(u, c.team); if (b.on !== show) b.o.hidden = !(b.on = show); if (!show) continue; const s = stage.project(u.pos.x, (u.barY ?? (u.def ? 285 : 215)) + (u.hover ?? 0) + u.height, u.pos.z); b.o.style.transform = `translate(${s.x}px,${s.y}px) translate(-50%,-100%)`; guard(b.f, b.g, u); }
    for (const [u, b] of this.bars) if (!world.units.includes(u)) { b.o.remove(); this.bars.delete(u); }
    for (const n of fx.numbers.splice(0)) this.floaters.push({ e: el('div', `dmg ${n.type}`, this.over, typeof n.amount === 'string' ? n.amount : Math.round(n.amount)), x: n.target.pos.x + (Math.random() - 0.5) * 70, y: (n.type === 'status' ? 260 : 190) + n.target.height, z: n.target.pos.z, t: 0 });
    this.floaters = this.floaters.filter(f => { f.t += dt; if (f.t > 0.8) { f.e.remove(); return false; } const s = stage.project(f.x, f.y + 110 * f.t, f.z); f.e.style.transform = `translate(${s.x}px,${s.y}px) translate(-50%,-50%) scale(${1.25 - 0.35 * Math.min(1, f.t * 5)})`; f.e.style.opacity = f.t > 0.5 ? (0.8 - f.t) / 0.3 : 1; return true; });
  }
  reset() { for (const b of this.bars.values()) b.o.remove(); this.bars.clear(); for (const e of [this.recall, this.top, this.call, this.hid]) e?.remove(); for (const f of this.floaters) f.e.remove(); this.floaters = []; }
}
