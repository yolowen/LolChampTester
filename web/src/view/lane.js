import * as THREE from 'three';
import { RULES } from '../engine/lane.js';
import { Legion } from './legion.js';
import { C, V, clamp } from './shape.js';

/** Everything the lane shows besides the bodies: shots, hits, dust, falling towers, the tower's range and its aim. Cosmetic only.
 *  Stones, dust and lights are three pools, each a single draw, so a full fight stays cheap. */
const R = (a, b) => a + Math.random() * (b - a), TAU = Math.PI * 2, HUE = { blue: C(0x3cb4ff), red: C(0xff4636) }, PALE = { blue: C(0xbfeaff), red: C(0xffc9a8) }, FIRE = C(0xffa040), STONES = [C(0xb8ae98), C(0x8d8574), C(0xd8cfb8), C(0x6f6a5e)], DUST = C(0xe6dbc0), out = k => 1 - (1 - clamp(k)) ** 3;
const MX = new THREE.Matrix4(), QX = new THREE.Quaternion(), SX = new THREE.Vector3(), PX = new THREE.Vector3(), WHITE = C(0xffffff);

/** Little stones that fly, bounce and shrink, or soft puffs that swell and vanish. */
class Bits {
  constructor(scene, max, material, geometry, puff) { this.max = max; this.puff = puff; this.live = []; const m = this.mesh = new THREE.InstancedMesh(geometry, material, max); m.setColorAt(0, WHITE); m.frustumCulled = false; m.count = 0; m.castShadow = !puff; if (puff) m.renderOrder = 2; scene.add(m); }
  add(b) { if (this.live.length < this.max) this.live.push(Object.assign({ age: 0, vx: 0, vy: 0, vz: 0, g: 900, spin: R(3, 12), axis: V(R(-1, 1), R(-1, 1), R(-1, 1)).normalize(), color: STONES[0] }, b)); }
  update(dt) {
    this.live = this.live.filter(b => (b.age += dt) < b.life); this.mesh.count = this.live.length; this.mesh.visible = this.live.length > 0;
    this.live.forEach((b, i) => { b.vy -= b.g * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt; const k = b.age / b.life; if (this.puff) { b.vx *= 1 - 2.5 * dt; b.vz *= 1 - 2.5 * dt; } else if (b.y < b.size * 0.5) { b.y = b.size * 0.5; b.vy = Math.abs(b.vy) * 0.3; b.vx *= 0.6; b.vz *= 0.6; b.spin *= 0.5; }
      const s = b.size * (this.puff ? (0.5 + 0.9 * out(k * 1.5)) * Math.min(1, (1 - k) * 1.6) : Math.min(1, (1 - k) * 4)); this.mesh.setMatrixAt(i, MX.compose(PX.set(b.x, b.y, b.z), QX.setFromAxisAngle(b.axis, b.spin * b.age), SX.setScalar(Math.max(0.01, s)))); this.mesh.setColorAt(i, b.color); });
    if (this.live.length) { this.mesh.instanceMatrix.needsUpdate = true; this.mesh.instanceColor.needsUpdate = true; }
  }
}
/** Soft lights that always face the camera: shot cores, trails, flashes. */
class Lights {
  constructor(scene, max = 420) {
    this.max = max; this.live = []; this.n = 0; const g = this.geo = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
    this.at = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); this.tone = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4); g.setAttribute('at', this.at); g.setAttribute('tone', this.tone); g.instanceCount = 0;
    const m = this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'attribute vec4 at, tone; varying vec2 q; varying vec4 k; void main(){ q = position.xy; k = tone; vec4 p = viewMatrix * vec4(at.xyz, 1.); p.xy += position.xy * at.w; gl_Position = projectionMatrix * p; }', fragmentShader: 'varying vec2 q; varying vec4 k; void main(){ float r = length(q), f = max(0., 1. - r); gl_FragColor = vec4(k.rgb * k.a * (f * f * .7 + smoothstep(.42, .1, r) * .9), 1.); \n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' })); m.frustumCulled = false; m.renderOrder = 3; scene.add(m);
  }
  put(x, y, z, size, color, a) { const i = this.n; if (i >= this.max || a <= 0) return; this.at.setXYZW(i, x, y, z, size); this.tone.setXYZW(i, color.r, color.g, color.b, a); this.n++; }
  /** A light that fades by itself. */
  flash(x, y, z, size, color, a, life, grow = 1) { if (this.live.length < this.max) this.live.push({ x, y, z, size, color, a, life, grow, age: 0 }); }
  update(dt) { this.live = this.live.filter(f => (f.age += dt) < f.life); for (const f of this.live) { const k = f.age / f.life; this.put(f.x, f.y, f.z, f.size * (1 + (f.grow - 1) * out(k)), f.color, f.a * (1 - k)); } this.geo.instanceCount = this.n; this.mesh.visible = this.n > 0; this.at.needsUpdate = this.tone.needsUpdate = true; this.n = 0; }
}

const chest = u => u.isStructure ? 330 : (u.kind === 'siege' ? 75 : u.isMinion ? 68 : 100) + u.height + (u.hover ?? 0);
const muzzle = { caster: { f: 48, r: 32, y: 176 }, siege: { f: 74, r: 0, y: 176 }, tower: { f: 0, r: 0, y: 565 } };

export class LaneView {
  constructor(stage, fx, sound) {
    this.stage = stage; this.fx = fx; this.sound = sound; fx.lane = this; const s = this.root = new THREE.Group(); stage.scene.add(s); this.legion = new Legion(s); this.shots = new Set();
    this.stones = new Bits(s, 260, new THREE.MeshLambertMaterial({ flatShading: true }), new THREE.IcosahedronGeometry(1, 0), false); this.puffs = new Bits(s, 160, new THREE.MeshLambertMaterial({ transparent: true, opacity: 0.4, depthWrite: false, emissive: 0x3a3426 }), new THREE.SphereGeometry(1, 12, 8), true); this.lights = new Lights(s);
    this.balls = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 1), new THREE.MeshLambertMaterial({ color: 0x4a4540, flatShading: true }), 24); this.balls.frustumCulled = false; this.balls.castShadow = true; s.add(this.balls);
    this.shards = new THREE.InstancedMesh(new THREE.OctahedronGeometry(1), new THREE.MeshBasicMaterial(), 12); this.shards.frustumCulled = false; this.shards.setColorAt(0, WHITE); s.add(this.shards);
    const line = () => new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false });
    this.range = new THREE.Mesh(new THREE.RingGeometry(0.988, 1, 128).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })); this.range.position.y = 5; this.range.renderOrder = 1; s.add(this.range); this.beam = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 6, 1, true).translate(0, 0.5, 0), line()); s.add(this.beam); this.beam.frustumCulled = false;
    this.mark = new THREE.Mesh(new THREE.RingGeometry(0.82, 1, 4, 1, 0, TAU).rotateX(-Math.PI / 2), line()); s.add(this.mark); this.time = 0; this.heat = 0;
  }
  clear() { this.sound.clear(); this.shots.clear(); this.stones.live = []; this.puffs.live = []; this.lights.live = []; this.update(0, null); for (const t of this.stage.scenery?.towers ?? []) t.show(1, 0); }
  dust(x, z, r, n, y = 8, size = 22, life = 0.8) { for (let i = 0; i < n; i++) { const a = R(0, TAU), f = R(0.3, 1) * r; this.puffs.add({ x: x + Math.sin(a) * f * 0.3, y: y + R(0, 14), z: z + Math.cos(a) * f * 0.3, vx: Math.sin(a) * f * 1.6, vy: R(10, 60), vz: Math.cos(a) * f * 1.6, g: 0, size: size * R(0.7, 1.3), life: life * R(0.7, 1.2), color: DUST }); } }
  chips(x, y, z, n, speed, size, colors = STONES, dir = null) { for (let i = 0; i < n; i++) { const a = dir === null ? R(0, TAU) : dir + R(-0.8, 0.8), f = speed * R(0.4, 1); this.stones.add({ x, y, z, vx: Math.sin(a) * f, vy: speed * R(0.5, 1.3), vz: Math.cos(a) * f, size: size * R(0.6, 1.3), life: R(0.6, 1.1), color: colors[i % colors.length] }); } }

  /** A blow or a shot lands. */
  hit(kind, t, from) {
    this.sound.hit(kind, t);
    const x0 = t.pos.x - from.pos.x, z0 = t.pos.z - from.pos.z, l = Math.hypot(x0, z0) || 1, dir = Math.atan2(x0, z0), k = t.isStructure ? t.radius * 0.72 : t.radius * 0.6, x = t.pos.x - x0 / l * k, z = t.pos.z - z0 / l * k, y = t.isStructure ? (kind === 'melee' ? 70 : 230) : chest(t), hue = HUE[from.team], pale = PALE[from.team];
    if (kind === 'melee') { this.chips(x, y, z, 4, 170, 6, STONES, dir + Math.PI); this.lights.flash(x, y, z, 50, FIRE, 0.7, 0.14, 1.5); this.dust(t.pos.x, t.pos.z, 34, 3, 6, 14, 0.5); }
    if (kind === 'caster') { this.lights.flash(x, y, z, 62, hue, 1, 0.22, 1.7); for (let i = 0; i < 5; i++) { const a = R(0, TAU); this.lights.flash(x + Math.sin(a) * R(15, 45), y + R(-25, 40), z + Math.cos(a) * R(15, 45), R(8, 16), pale, 1.1, R(0.18, 0.36), 0.3); } }
    if (kind === 'siege') { this.lights.flash(x, y, z, 130, FIRE, 1.1, 0.26, 1.6); this.lights.flash(x, y, z, 60, WHITE, 0.9, 0.12, 1.4); this.chips(x, y, z, 9, 260, 9); this.dust(t.pos.x, t.pos.z, 90, 9, 8, 26, 0.8); }
    if (kind === 'tower') {
      this.lights.flash(x, y, z, 210, hue, 1.3, 0.34, 1.5); this.lights.flash(x, y, z, 90, WHITE, 1.2, 0.16, 1.6); this.chips(x, y, z, 12, 340, 10, [...STONES.slice(0, 2), hue, pale]); this.dust(t.pos.x, t.pos.z, 110, 10, 8, 26, 0.8); this.fx.ring(t.pos, 30, 135, hue.getHex(), 0.4); for (let i = 0; i < 9; i++) { const a = i / 9 * TAU; this.lights.flash(x + Math.sin(a) * 60, y + R(-30, 50), z + Math.cos(a) * 60, R(14, 26), pale, 1.2, R(0.25, 0.5), 0.2); }
      if (this.fx.lit && t.isChampion) { const lamp = this.fx.glow.light(hue); this.fx.shine(new THREE.Group(), 0.35, q => lamp(x, 120, z, 8 * (1 - q) ** 2)); }
    }
  }
  /** A tower breaks: the crystal bursts, the crown and shaft crash down through their own dust, stones roll into the lane. */
  towerDown(u) {
    this.sound.towerDown(u);
    const { x, z } = u.pos, hue = HUE[u.team], pale = PALE[u.team], fx = this.fx, Y = u.isCrystal ? 285 : 565; this.lights.flash(x, Y, z, u.isCrystal ? 900 : 620, hue, 1.6, 0.7, 1.3); this.lights.flash(x, Y, z, 260, WHITE, 1.5, 0.35, 1.8); this.chips(x, Y, z, 26, 520, 15, [hue, pale, pale, WHITE]);
    for (let i = 0; i < 26; i++) { const a = R(0, TAU), r = R(60, 330); this.lights.flash(x + Math.sin(a) * r, Y + R(-180, 180), z + Math.cos(a) * r, R(20, 46), pale, 1.4, R(0.4, 1.1), 0.2); }
    fx.ring(u.pos, 60, 520, hue.getHex(), 0.7); if (fx.lit) { const lamp = fx.glow.light(hue); fx.shine(new THREE.Group(), 0.8, q => lamp(x, 420, z + 60, 22 * (1 - q) ** 2)); } (this.falls ??= []).push({ u, next: 0.15, thud: false });
  }
  collapse() {
    this.falls = (this.falls ?? []).filter(f => { const { u } = f, t = u.now - u.diedAt, { x, z } = u.pos; if (u.alive || t > 1.9) return false;
      if (t >= f.next) { f.next = t + 0.09; const a = R(0, TAU), h = Math.max(60, 460 * (1 - t / 1.3)); this.chips(x + Math.sin(a) * 90, h, z + Math.cos(a) * 90, 4, 260, 24); this.dust(x, z, 230, 7, 20, 60, 1.3); }
      if (!f.thud && t > 1.28) { f.thud = true; this.chips(x, 90, z, 34, 520, 26); this.dust(x, z, 460, 34, 16, 78, 1.7); this.fx.ring(u.pos, 120, 620, 0xe8dcc0, 0.7); } return true; });
  }
  fallen(u) {   // Kit goes down: the wings come apart into light and feathers
    const { x, z } = u.pos, y = 90 + u.height + (u.hover ?? 0), dyes = [C(0x1fe873), C(0x12b4ff), C(0xff4fa8), C(0x7440ff), WHITE]; for (let i = 0; i < 34; i++) this.stones.add({ x: x + R(-60, 60), y: y + R(-40, 60), z: z + R(-60, 60), vx: R(-150, 150), vy: R(80, 330), vz: R(-150, 150), g: 260, size: R(5, 12), life: R(0.9, 1.7), color: i % 3 ? WHITE : dyes[i % 5] });
    for (let i = 0; i < 40; i++) { const a = R(0, TAU), r = R(10, 170); this.lights.flash(x + Math.sin(a) * r, y + R(-60, 200), z + Math.cos(a) * r, R(16, 40), dyes[i % 5], 1.3, R(0.4, 1.3), 0.2); } this.lights.flash(x, y, z, 300, dyes[1], 1.1, 0.5, 1.5); this.lights.flash(x, y, z, 150, WHITE, 1.1, 0.25, 1.6); this.fx.ring(u.pos, 40, 300, 0x9fe8ff, 0.6);
    if (!this.fx.lit) return; const { glow } = this.fx, lamp = glow.light(0x5ad0ff), g = new THREE.Group(), p = (a, r, h) => V(Math.sin(a) * r, h, Math.cos(a) * r), dye = [0x1fe873, 0x12b4ff, 0xff4fa8, 0x7440ff, 0xffffff];
    const soul = [0, 1, 2, 3].map(i => glow.ribbon(Array.from({ length: 30 }, (_, j) => { const t = j / 29; return p(i / 4 * TAU + 5.2 * t, 95 - 75 * t, 10 + 430 * t); }), 30, { a: dye[i], b: 0x7440ff, shape: [0.6, 0.5] })), dust = glow.motes(Array.from({ length: 120 }, (_, i) => { const a = R(0, TAU), r = R(10, 110), late = R(0, 0.25); return { p: p(a, r, R(20, 180)), v: p(a, R(20, 130), R(120, 420)), size: R(20, 52), color: dye[i % 5], from: late, to: R(0.6, 1) }; }));
    g.add(...soul, dust); g.position.set(x, 0, z); this.fx.shine(g, 1.3, q => { soul.forEach(m => m.show(Math.max(0, q * 1.6 - 0.6), Math.max(0.001, Math.min(1, q * 2.2)), (1 - q) ** 0.8)); dust.show(q); lamp(x, y, z, 14 * (1 - q) ** 2); });
  }

  drawShots(world, dt) {
    let balls = 0, shards = 0; for (const p of world.projectiles) {
      const g = muzzle[p.kind]; if (!g) continue; const o = p.owner, hue = HUE[o.team], pale = PALE[o.team]; if (!p.muzzle) { const s = Math.sin(o.yaw), c = Math.cos(o.yaw); p.muzzle = { x: s * g.f + c * g.r, z: c * g.f - s * g.r }; const x = p.from.x + p.muzzle.x, z = p.from.z + p.muzzle.z; if (p.kind === 'siege') { this.lights.flash(x, g.y, z, 110, FIRE, 1.2, 0.18, 1.5); for (let i = 0; i < 6; i++) this.puffs.add({ x, y: g.y, z, vx: s * R(80, 260) + R(-50, 50), vy: R(0, 60), vz: c * R(80, 260) + R(-50, 50), g: 0, size: R(14, 26), life: R(0.4, 0.8), color: DUST }); } else this.lights.flash(x, g.y, z, p.kind === 'tower' ? 330 : 60, hue, 1.1, p.kind === 'tower' ? 0.35 : 0.18, 1.4); }
      const k = p.share, y1 = p.target.isStructure ? 260 : chest(p.target), x = p.pos.x + p.muzzle.x * (1 - k), z = p.pos.z + p.muzzle.z * (1 - k), y = g.y + (y1 - g.y) * k + (p.kind === 'siege' ? 260 * k * (1 - k) : 0), beat = 1 + 0.12 * Math.sin(this.time * 40);
      if (p.kind === 'caster') { this.lights.put(x, y, z, 42 * beat, hue, 0.95); this.lights.put(x, y, z, 17, pale, 1.2); if (dt) this.lights.flash(x, y, z, 24, hue, 0.55, 0.22, 0.3); }
      if (p.kind === 'siege') { if (balls < 24) this.balls.setMatrixAt(balls++, MX.compose(PX.set(x, y, z), QX.setFromAxisAngle(V(1, 0, 0), this.time * 9), SX.setScalar(15))); this.lights.put(x, y, z, 46 * beat, FIRE, 0.75); if (dt) this.lights.flash(x, y, z, 30, FIRE, 0.6, 0.26, 0.4); }
      if (p.kind === 'tower') { if (shards < 12) { const d = V(p.target.pos.x - p.from.x, y1 - g.y, p.target.pos.z - p.from.z).normalize(); QX.setFromUnitVectors(V(0, 1, 0), d); this.shards.setMatrixAt(shards, MX.compose(PX.set(x, y, z), QX, SX.set(17, 44, 17))); this.shards.setColorAt(shards++, pale); } this.lights.put(x, y, z, 120 * beat, hue, 1.1); this.lights.put(x, y, z, 46, WHITE, 0.9); if (dt) { this.lights.flash(x, y, z, 64, hue, 0.8, 0.34, 0.25); this.lights.flash(x + R(-16, 16), y + R(-16, 16), z + R(-16, 16), R(9, 18), pale, 1.2, 0.45, 0.2); } }
    }
    for (const [m, n] of [[this.balls, balls], [this.shards, shards]]) { m.count = n; m.visible = n > 0; m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
  }
  /** Close to the enemy tower its reach shows on the ground; when it aims at Kit the ring turns red and a beam and a spinning mark show who is in trouble. */
  aim(world, kit) {
    const from = u => Math.hypot(kit.pos.x - u.pos.x, kit.pos.z - u.pos.z), t = world.lane?.towers.filter(u => u.team !== kit.team && u.alive).sort((a, b) => from(a) - from(b))[0], d = t && kit.alive ? Math.hypot(kit.pos.x - t.pos.x, kit.pos.z - t.pos.z) : 1e9, reach = RULES.tower.range + kit.radius, on = t?.target === kit; this.heat += ((on ? 1 : 0) - this.heat) * 0.2; const near = clamp((reach + 330 - d) / 280), m = this.range.material;
    this.range.visible = near > 0.01; if (this.range.visible) { this.range.position.set(t.pos.x, 5, t.pos.z); this.range.scale.set(reach, 1, reach); m.color.setHex(0xffd9a0).lerp(HUE.red, 0.25 + 0.75 * this.heat); m.opacity = near * (0.42 + 0.5 * this.heat); }
    this.beam.visible = this.mark.visible = on || this.heat > 0.05; if (this.beam.visible) { const a = PX.set(t?.pos.x ?? 0, 565, t?.pos.z ?? 0).clone(), b = V(kit.pos.x, chest(kit), kit.pos.z), l = a.distanceTo(b), w = 2.2 + 1.2 * Math.sin(this.time * 24); this.beam.position.copy(a); this.beam.quaternion.setFromUnitVectors(V(0, 1, 0), b.sub(a).normalize()); this.beam.scale.set(w, l, w); this.beam.material.color.copy(HUE.red); this.beam.material.opacity = 0.75 * this.heat;
      this.mark.position.set(kit.pos.x, 8, kit.pos.z); this.mark.rotation.y = this.time * 2.4; this.mark.scale.setScalar(96 + 8 * Math.sin(this.time * 10)); this.mark.material.color.copy(HUE.red); this.mark.material.opacity = 0.9 * this.heat; }
  }
  update(dt, world, kit, hovered) {
    this.time += dt; const on = !!world?.lane; this.root.visible = true;
    if (on) { this.sound.update(world, kit); this.legion.update(dt, world, this.stage.scenery?.heightAt, hovered); this.drawShots(world, dt); this.aim(world, kit); this.collapse();
      for (const u of world.units) if (u.isMinion && !u.alive && !u.dusted) { u.dusted = true; this.dust(u.pos.x, u.pos.z, u.radius * 2, u.kind === 'siege' ? 12 : 5, 8, u.kind === 'siege' ? 30 : 18, 0.8); this.chips(u.pos.x, 60, u.pos.z, u.kind === 'siege' ? 12 : 5, 230, u.kind === 'siege' ? 11 : 7); this.lights.flash(u.pos.x, 80, u.pos.z, u.lastHit ? 130 : 80, u.lastHit ? C(0xffd060) : HUE[u.team], 0.9, 0.3, 1.5); }
      for (const u of world.lane.structures) { const t = this.stage.scenery?.towers?.find(q => q.spot === u.spot); if (!t) continue; const since = u.alive ? 9 : u.now - u.diedAt, rise = u.risenAt ? clamp((u.now - u.risenAt) / 1.7) : 1, stand = u.alive ? out(rise) : 1 - clamp((since - 0.18) / 1.12) ** 2; t.show(stand, Math.max(0, 1 - (u.now - (u.shotAt ?? -9)) / 0.5) + (u.target ? 0.25 : 0), since < 1.4 || rise < 1, u.alive); if (u.alive && rise < 1 && Math.random() < dt * 30) this.dust(u.pos.x, u.pos.z, 260, 3, 12, 46, 1); }
    } else { for (const k of Object.values(this.legion.kinds)) k.mesh.visible = false; this.balls.visible = this.shards.visible = this.range.visible = this.beam.visible = this.mark.visible = false; }
    this.stones.update(dt); this.puffs.update(dt); this.lights.update(dt);
  }
}
