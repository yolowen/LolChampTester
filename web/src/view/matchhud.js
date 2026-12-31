import { GOODS, MATCH } from '../engine/match.js';
import { SLOTS } from '../engine/champion.js';
const el = (tag, cls, parent, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; parent?.append(e); return e; };
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`, HUE = { blue: '#4fb2ff', red: '#ff5d4a' };

/** What a match adds to the screen: the score at the top, gold, level and shop beside the ability bar, ability points, and the end. The small map is there on every lane. */
export class MatchHud {
  constructor(hud, act) {
    this.hud = hud; this.act = act; const r = hud.root;
    this.score = el('div', 'score', r); this.shop = el('div', 'shop', r); el('div', 'shophead', this.shop, 'Your base: spend gold'); this.goods = GOODS.map((g, i) => { const b = el('button', 'good', this.shop); el('kbd', '', b, String(i + 1)); const t = el('span', 'gname', b, g.name); el('span', 'gtext', b, g.text); const p = el('span', 'gprice', b); b.onclick = () => { act.buy(g.id); b.blur(); }; return { g, b, t, p }; });
    this.end = el('div', 'end', r); this.map = el('canvas', 'mini', r); this.map.title = 'Click to look there'; this.map.width = 172; this.map.height = 620; this.mapAt = 0; this.last = {}; this.map.onpointerdown = e => { e.stopPropagation(); const b = this.map.getBoundingClientRect(); act.look((e.clientX - b.left) / b.width, (e.clientY - b.top) / b.height); }; this.hide();
  }
  hide() { for (const e of [this.score, this.shop, this.end, this.map]) e.hidden = true; this.shown = null; this.last = {}; }
  set(k, v, f) { if (this.last[k] !== v) { this.last[k] = v; f(v); } }
  update(world, c, stage) {
    const m = world.match, L = world.lane; this.map.hidden = !L; if (L && performance.now() > this.mapAt) { this.mapAt = performance.now() + 100; this.draw(world, c, stage); }
    this.score.hidden = !m; if (!m) { this.shop.hidden = this.end.hidden = true; return; } const foe = m.foe(c), t = (m.over?.at ?? world.time) - m.began;
    this.set('score', `${clock(t)}|${c.kills}|${foe.kills}|${c.slain}|${foe.slain}|${foe.level}`, () => { this.score.replaceChildren(); el('span', 'blue', this.score, `You  ${c.kills}`); el('span', 'time', this.score, clock(t)); el('span', 'red', this.score, `${foe.kills}  ${foe.def.name}`); el('small', '', this.score, `${c.slain} last hits`); el('small', 'time', this.score, `wave ${L.wave}`); el('small', '', this.score, `${foe.slain} last hits, level ${foe.level}`); });
    const open = m.canShop(c); this.shop.hidden = !open; if (open) for (const x of this.goods) { const n = c.had[x.g.id] ?? 0, price = m.price(c, x.g), full = n >= MATCH.shop.most; this.set('p' + x.g.id, `${full ? 'full' : price}|${n}`, () => { x.p.textContent = full ? 'full' : String(price); x.t.textContent = n ? `${x.g.name} ${n}` : x.g.name; }); this.set('d' + x.g.id, full || c.gold < price, v => x.b.disabled = v); }
    this.hud.setMatch(c); this.end.hidden = !m.over || world.time - m.over.at < 2.2; if (!this.end.hidden && this.shown !== m) this.finish(m, c, foe, t);
  }
  finish(m, c, foe, t) {
    this.shown = m; const won = m.over.winner === c.team, e = this.end; e.replaceChildren(); e.className = `end ${won ? 'won' : 'lost'}`; el('h2', '', e, won ? 'Victory' : 'Defeat'); el('p', '', e, won ? 'The enemy crystal is broken.' : 'Your crystal is broken.');
    const g = el('div', 'tally', e); for (const [k, a, b] of [['', 'You', foe.def.name], ['Kills', c.kills, foe.kills], ['Last hits', c.slain, foe.slain], ['Level', c.level, foe.level]]) { el('span', 'k', g, String(k)); el('b', 'blue', g, String(a)); el('b', 'red', g, String(b)); } el('p', '', e, `Match time ${clock(t)}`);
    const row = el('div', 'row', e), again = el('button', 'main', row, 'Play again'); again.onclick = () => this.act.again(); el('button', '', row, 'Free practice').onclick = () => this.act.practice(); again.focus({ preventScroll: true });
  }
  ping(kind, at) { (this.pings ??= []).push({ kind, at: { ...at }, t: performance.now() }); }
  /** The lane from above: ground once, then who is where ten times a second. */
  draw(world, c, stage) {
    const cv = this.map, x = cv.getContext('2d'), map = world.lane.map, b = map.bounds, W = cv.width, H = cv.height, X = v => (v - b.minX) / (b.maxX - b.minX) * W, Z = v => (v - b.minZ) / (b.maxZ - b.minZ) * H;
    if (!this.ground) { const g = this.ground = document.createElement('canvas'); g.width = W; g.height = H; const q = g.getContext('2d'), im = q.createImageData(W, H); for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) { const f = map.field(b.minX + (i + 0.5) / W * (b.maxX - b.minX), b.minZ + (j + 0.5) / H * (b.maxZ - b.minZ)), k = f.wall > 0 ? [16, 30, 24] : f.river < 0 ? [38, 104, 112] : f.brush < 0 ? [76, 122, 52] : f.lane < 0 ? [118, 104, 78] : [52, 82, 48]; im.data.set([...k, 255], (j * W + i) * 4); } q.putImageData(im, 0, 0); }
    x.drawImage(this.ground, 0, 0); const dot = (u, r, fill, edge = '#0b1211') => { x.beginPath(); x.arc(X(u.pos.x), Z(u.pos.z), r, 0, 7); x.fillStyle = fill; x.fill(); x.lineWidth = 2; x.strokeStyle = edge; x.stroke(); };
    for (const s of world.lane.structures) { if (!s.alive) continue; const r = s.isCrystal ? 13 : 10; x.save(); x.translate(X(s.pos.x), Z(s.pos.z)); x.rotate(Math.PI / 4); x.fillStyle = HUE[s.team]; x.strokeStyle = '#0b1211'; x.lineWidth = 3; x.beginPath(); x.rect(-r * 0.75, -r * 0.75, r * 1.5, r * 1.5); x.fill(); x.stroke(); x.restore(); }
    for (const u of world.units) if (u.isMinion && u.alive && world.visible(u, c.team)) dot(u, 4.5, HUE[u.team]); for (const u of world.units) if (u.basicOnly && u.alive && world.visible(u, c.team)) dot(u, 5, '#ff3a52', HUE[u.team]); for (const u of world.units) if (u.isChampion && u.alive && world.visible(u, c.team)) dot(u, 10, u === c ? '#ffffff' : '#ff3322', HUE[u.team]);
    this.pings = (this.pings ?? []).filter(p => performance.now() - p.t < 2500); for (const p of this.pings) { const k = (performance.now() - p.t) / 2500; x.beginPath(); x.arc(X(p.at.x), Z(p.at.z), 8 + 18 * (k * 3 % 1), 0, 7); x.lineWidth = 4; x.strokeStyle = p.kind === 'way' ? '#7cc6ff' : '#ffcf4a'; x.stroke(); }
    const f = stage.focus, w = stage.zoom * 0.62, h = stage.zoom * 0.42; x.strokeStyle = 'rgba(255,255,255,.75)'; x.lineWidth = 2; x.strokeRect(X(f.x - w), Z(f.z - h * 1.15), X(f.x + w) - X(f.x - w), Z(f.z + h) - Z(f.z - h * 1.15));
  }
}
export const learnable = c => SLOTS.filter(k => c.canLearn?.(k));
