import * as THREE from 'three';
import { deg } from '../engine/math.js';
import * as ace from './ace.js';
import * as claws from './claws.js';
import { defeat } from './defeat.js';
import * as guard from './guardfx.js';
import * as hadal from './hadalfx.js';
import * as hunt from './hunt.js';
import * as moth from './moth.js';
import * as sky from './skyrecall.js';

/** Defeats a champion can ask for by name in its definition (`falls`). Borea's comes with `def.defeat`; without either it is the plain one in lane.js. */
const FALLS = { stone: guard.fallen };

/** Short-lived visual effects. Everything here is cosmetic: hits are decided in the rules, never by these meshes. */
export class Fx {
  constructor(scene) { this.root = new THREE.Group(); scene.add(this.root); this.live = []; this.numbers = []; this.dot = new THREE.IcosahedronGeometry(1, 0); }
  add(mesh, life, update, y) { if (y !== undefined) mesh.position.y = y; mesh.renderOrder = 2; this.root.add(mesh); const e = { mesh, life, age: 0, update }; this.live.push(e); update?.(0, mesh); return e; }
  mat(color, opacity = 0.8) { return new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide }); }
  flat(geo, color, opacity) { const m = new THREE.Mesh(geo, this.mat(color, opacity)); geo.rotateX(-Math.PI / 2); return m; }
  update(dt) {
    for (const e of this.live) { e.age += dt; if (e.age < e.life) e.update?.(e.age / e.life, e.mesh); }
    this.live = this.live.filter(e => { if (e.age < e.life) return true; if (e.shine && !--this.glow.busy) for (const l of this.glow.lights) l.intensity = 0; e.done?.(); this.root.remove(e.mesh); e.mesh.traverse(o => { if (o.geometry && o.geometry !== this.dot) o.geometry.dispose(); o.material?.dispose(); }); return false; });
  }
  /** "Start over": whatever still lies about from the last round goes. A feather waits for its own world to tell it that it is gone, and that world has stopped. kept: made once for the whole visit. */
  clear() { for (const e of this.live) if (!e.kept) e.life = 0; this.update(0); }
  label(target, text) { this.numbers.push({ target, amount: text, type: 'status' }); }
  damageNumber(target, amount, type) { this.numbers.push({ target, amount, type }); }

  ring(at, r0, r1, color, life) {
    const m = this.flat(new THREE.RingGeometry(0.9, 1, 64), color, 0.9); m.position.set(at.x, 4, at.z);
    this.add(m, life, k => { const e = 1 - (1 - k) ** 3, r = r0 + (r1 - r0) * e; m.scale.set(r, 1, r); m.material.opacity = 0.9 * (1 - k); });
  }
  sector(r0, r1, angle, segments = 40) { return new THREE.RingGeometry(r0, r1, segments, 1, Math.PI * 1.5 - deg(angle / 2), deg(angle)); }   // faces +z once laid flat
  cone(at, yaw, range, angle, color, life, sweetFrom = 0) {
    const g = new THREE.Group(); g.position.set(at.x, 5, at.z); g.rotation.y = yaw;
    const inner = this.flat(this.sector(40, range * (sweetFrom || 1), angle), color, 0.35); g.add(inner); let outer;
    if (sweetFrom) { outer = this.flat(this.sector(range * sweetFrom, range, angle), 0xff5cb8, 0.6); g.add(outer); }
    this.add(g, life, k => { inner.material.opacity = 0.35 * (1 - k); if (outer) outer.material.opacity = 0.65 * (1 - k); });
  }
  spark(target, color, n = 9) {
    const g = new THREE.Group(); g.position.set(target.pos.x, 90 + target.height, target.pos.z);
    const v = Array.from({ length: n }, () => { const a = Math.random() * 6.28; return [Math.cos(a) * (60 + Math.random() * 90), Math.random() * 110, Math.sin(a) * (60 + Math.random() * 90), 4 + Math.random() * 6]; });
    for (let i = 0; i < n; i++) g.add(new THREE.Mesh(this.dot, this.mat(color, 1)));
    this.add(g, 0.35, k => g.children.forEach((c, i) => { const e = 1 - (1 - k) ** 2; c.position.set(v[i][0] * e, v[i][1] * e - 90 * k * k, v[i][2] * e); c.scale.setScalar(v[i][3] * (1 - k)); }));
  }
  dust(at, r) {
    const g = new THREE.Group(); g.position.set(at.x, 12, at.z); const n = 16; for (let i = 0; i < n; i++) g.add(new THREE.Mesh(this.dot, this.mat(0xd9ccb0, 0.6)));
    this.add(g, 0.6, k => g.children.forEach((c, i) => { const a = i / n * 6.283, d = r * (0.35 + 0.75 * (1 - (1 - k) ** 2)); c.position.set(Math.cos(a) * d, 30 * k, Math.sin(a) * d); c.scale.setScalar(12 + 20 * k); c.material.opacity = 0.6 * (1 - k); }));
  }
  landing(at, r, life) { const m = this.flat(new THREE.RingGeometry(r - 8, r, 64), 0xffffff, 0.5), d = this.flat(new THREE.CircleGeometry(r, 48), 0x9ff5d2, 0.12), g = new THREE.Group(); g.add(m, d); g.position.set(at.x, 4, at.z); this.add(g, life, k => { d.scale.set(k, 1, k); d.material.opacity = 0.12 + 0.2 * k; }); }
  streak(a, b, w, color) {
    const l = Math.hypot(b.x - a.x, b.z - a.z), m = this.flat(new THREE.PlaneGeometry(w, l), color, 0.5); m.position.set((a.x + b.x) / 2, 5, (a.z + b.z) / 2); m.rotation.y = Math.atan2(b.x - a.x, b.z - a.z);
    this.add(m, 0.6, k => { m.material.opacity = 0.5 * (1 - k); m.scale.x = 1 - 0.6 * k; });
  }
  /** Two ribbons wound round the line a to b, like wingtip trails. They draw on over `travel` seconds, then fade. */
  spiral(a, b, r, travel, colors, turns = 1) {
    const l = Math.hypot(b.x - a.x, b.z - a.z), n = 48, g = new THREE.Group(), life = travel + 0.4; g.position.set(a.x, 105, a.z); g.rotation.y = Math.atan2(b.x - a.x, b.z - a.z);
    colors.forEach((color, s) => {
      const v = [], idx = [];
      for (let i = 0; i <= n; i++) { const u = i / n, t = u * turns * 6.283 + s * Math.PI, w = 13 * Math.sin(Math.PI * Math.min(1, u * 1.15)) + 2; for (const q of [-w, w]) v.push(Math.cos(t) * (r + q), Math.sin(t) * (r + q) * 0.8, u * l + q); if (i < n) idx.push(2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 1, 2 * i + 3, 2 * i + 2); }
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); geo.setIndex(idx); const m = new THREE.Mesh(geo, this.mat(color, 0.85)); m.frustumCulled = false; g.add(m);
    });
    this.add(g, life, k => { const t = k * life; for (const m of g.children) { m.geometry.setDrawRange(0, 6 * Math.round(n * Math.min(1, t / travel))); m.material.opacity = 0.85 * Math.min(1, (life - t) / 0.4); } });
  }
  // Glowing effects. `shine` counts them so the glow drawing runs only while one is alive.
  get lit() { return !!this.glow?.on; }
  // the lane (lane.js): only there on maps with minions and towers
  laneHit(kind, target, from) { this.lane?.hit(kind, target, from); }
  towerDown(u) { this.lane?.towerDown(u); }
  fallen(u) { if (u.def?.figure === 'hadal') hadal.fallen(this, u); else if (u.fall && this.glow) defeat(this, u); else if (FALLS[u.def?.falls]) FALLS[u.def.falls](this, u); else if (this.lane) this.lane.fallen(u); else this.dust(u.pos, 150); }
  recall(u, T) { if (u.def.recall && this.glow) sky.recall(this, u, T); }
  arrive(u) { if (u.def.recall && this.glow) sky.arrive(this, u); }
  shine(mesh, life, update) { this.glow.busy++; const e = this.add(mesh, life, update); e.shine = true; return e; }
  wings(unit, life, f) { const id = unit.wingGlow = {}, set = v => { if (unit.wingGlow === id) this.glow.stage.shineWings(unit, v); }; this.shine(new THREE.Group(), life, k => set(f(k))).done = () => set(0); }

  // R, Aerial Ace: the glowing version (ace.js), or the plain one when the switch is off.
  aceBrace(u, T) { if (this.lit) ace.brace(this, u, T); else this.ring(u.pos, 230, 70, 0xc8f7ff, T); }
  aceDash(u, from, to, width, T) { if (this.lit) ace.dash(this, u, from, to, width, T); else { this.streak(from, to, width, 0xc8f7ff); this.spiral(from, to, width * 0.75, T, [0x63f08f, 0xd95cc8]); } }
  aceHit(target, yaw) { if (this.lit) ace.hit(this, target, yaw); else this.spark(target, 0xffffff); }
  aceEnd(u) { if (this.lit) ace.end(this, u); else this.ring(u.pos, 60, 230, 0xc8f7ff, 0.4); }
  // basic attacks (claws.js)
  swipe(u, clip, lead) { claws.swipe(this, u, clip, lead); }
  claw(u, target, clip) { claws.hit(this, u, target, clip); }
  // Q, Mantle and E, Feather Fan (hunt.js)
  pounce(u, from, to, T) { hunt.pounce(this, u, from, to, T); }
  mantle(u, radius) { hunt.mantle(this, u, radius); }
  throwFan(u) { hunt.throwFan(this, u); }
  launch(u) { hunt.launch(this, u); }
  soar(u) { hunt.soar(this, u); }
  pinned(target, seconds) { hunt.pinned(this, target, seconds); }
  feather(f, i, now) { hunt.feather(this, f, i, now); }
  collect(u, from, i) { hunt.collect(this, u, from, i); }
  // W, Updraft and Moth Dust (moth.js)
  updraftCharge(u, T) { moth.charge(this, u, T); }
  updraft(u, radius) { moth.updraft(this, u, radius); }
  mothDust(patch, stay) { moth.patch(this, patch, stay); }
  dusted(target) { moth.dusted(this, target); }
  // the stone guardian and the signals of a match (guardfx.js)
  warnLine(...a) { guard.warnLine(this, ...a); }
  warnCircle(...a) { guard.warnCircle(this, ...a); }
  warnOff(u) { guard.warnOff(u); }
  crack(...a) { guard.crack(this, ...a); }
  quake(...a) { guard.quake(this, ...a); }
  stoneHit(...a) { guard.stoneHit(this, ...a); }
  chargeDust(u) { guard.chargeDust(this, u); }
  stoneSkin(u, T) { guard.stoneSkin(this, u, T); }
  levelUp(c) { guard.levelUp(this, c); }
  dazed(u) { if (!(u.dazedFx?.life > 0) || u.dazedFx.age >= u.dazedFx.life) u.dazedFx = guard.dazed(this, u); }
  /** Hadal's rough effects (hadalfx.js), by name. */
  hadal(name, ...a) { return hadal[name](this, ...a); }
  /** A sound that belongs to a champion out in the world (worldsound.js). Returns a handle to stop it. */
  voice(u, key, lead) { return this.sound?.voice(u, key, lead); }
  ping(kind, at) { guard.ping(this, kind, at); }
  gold(target, n, c) { if (c.team === 'blue') this.numbers.push({ target, amount: `+${n}`, type: 'gold' }); }
  moveMarker(at, color = 0x7dffb0) { this.ring(at, 52, 10, color, 0.4); }
  orb(color, r) { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 12), new THREE.MeshBasicMaterial({ color })); const e = this.add(m, 1e9, null, 80); return p => { m.position.set(p.pos.x, 80, p.pos.z); if (p.dead) e.life = 0; }; }
}
