import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Animator } from './animator.js';
import { buildGarden } from './garden.js';
import { mortal } from './defeat.js';
import { Guardian } from './guardian.js';
import { HadalModel } from './hadalmodel.js';
import { HeartJellyModel } from './heartjelly.js';
import { TEAM } from './legion.js';
import { release } from './release.js';

// League camera, signed off in Unreal on 2026-11-08: 56 degrees down, 2250 away, 66 degrees wide on a 16:9 screen, no lag.
const PITCH = 56 * Math.PI / 180, FAR = 2250, NEAR = 1000, VFOV = 2 * Math.atan(Math.tan(33 * Math.PI / 180) * 9 / 16) * 180 / Math.PI;

export class Stage {
  constructor(canvas) {
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 1;
    this.scene = new THREE.Scene(); this.scene.background = new THREE.Color(0x15211c);
    this.camera = new THREE.PerspectiveCamera(VFOV, 1, 50, 9000); this.zoom = this.zoomTarget = FAR; this.focus = new THREE.Vector3(); this.locked = true; this.views = new Map(); this.spent = []; this.ray = new THREE.Raycaster();
    this.scene.add(this.hemi = new THREE.HemisphereLight(0xdcecff, 0x6d7a52, 1.7));
    const sun = this.sun = new THREE.DirectionalLight(0xfff0d6, 2.6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 2;
    Object.assign(sun.shadow.camera, { left: -1900, right: 1900, top: 1500, bottom: -1500, near: 100, far: 5000 }); this.scene.add(sun, sun.target);
    new ResizeObserver(() => this.resize()).observe(canvas.parentElement); this.resize();
  }
  resize() { const p = this.renderer.domElement.parentElement, w = Math.max(1, p.clientWidth), h = Math.max(1, p.clientHeight); this.renderer.setSize(w, h, false); this.camera.aspect = w / h; this.camera.updateProjectionMatrix(); this.size = { w, h }; this.glow?.resize(this.size); }
  scroll(dir) { this.zoomTarget = Math.min(FAR, Math.max(NEAR, this.zoomTarget + dir * 125)); }

  buildMap(map) {
    if (map.look === 'garden') { this.scenery = buildGarden(this, map); this.map = this.scenery.root; this.scene.add(this.map); return; }
    if (this.map) this.scene.remove(this.map); const g = this.map = new THREE.Group(), b = map.bounds, L = b.maxZ - b.minZ;
    const std = (color, o) => new THREE.MeshStandardMaterial({ color, roughness: 1, ...o }), box = (w, h, d, x, y, z, m) => { const k = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); k.position.set(x, y, z); k.castShadow = k.receiveShadow = true; g.add(k); return k; };
    const plane = (w, d, y, m) => { const k = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), m); k.position.y = y; k.receiveShadow = true; g.add(k); };
    const speckle = (base, a, c) => { const cv = document.createElement('canvas'); cv.width = cv.height = 256; const x = cv.getContext('2d'); x.fillStyle = base; x.fillRect(0, 0, 256, 256); let s = 7; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647; for (let i = 0; i < 900; i++) { x.fillStyle = i % 2 ? a : c; x.globalAlpha = 0.25 + rnd() * 0.3; const r = 1 + rnd() * 5; x.beginPath(); x.ellipse(rnd() * 256, rnd() * 256, r, r * 0.6, rnd() * 3, 0, 7); x.fill(); } const t = new THREE.CanvasTexture(cv); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
    const grass = speckle('#5f7d43', '#6f9150', '#4f6b3a'), dirt = speckle('#b39a70', '#c3ab80', '#9d8560'); grass.repeat.set(9, 26); dirt.repeat.set(3, 18);
    plane(b.maxX - b.minX, L, 0, std(0xffffff, { map: grass })); plane(map.pathWidth, L, 1.5, std(0xffffff, { map: dirt }));
    const wall = std(0x3d5a44), rock = std(0x8f9488), T = 3000; for (const s of [-1, 1]) { box(T, 200, L + 2 * T, s * (b.maxX + T / 2), 100, 0, wall); box(b.maxX * 2, 200, T, 0, 100, s * (b.maxZ + T / 2), wall); }
    for (const o of map.obstacles) if (o.r) { const k = new THREE.Mesh(new THREE.CylinderGeometry(o.r * 0.7, o.r, o.h, 20), std(0xa9adb3)); k.position.set(o.x, o.h / 2, o.z); k.castShadow = k.receiveShadow = true; g.add(k); } else box(o.w, o.h, o.d, o.x, o.h / 2, o.z, rock);
    this.scene.add(g);
  }

  async addUnit(unit, onProgress) {
    const m = unit.def?.model, root = new THREE.Group(), body = new THREE.Group(); root.add(body); body.rotation.order = 'YXZ'; let anim = null, curve = null, tint = []; const shiny = [], end = unit.def?.defeat && { drain: { value: 0 }, gone: { value: 0 }, casts: [] };
    let puppet = null; if (unit.def?.figure) { puppet = unit.def.figure === 'heartjelly' ? new HeartJellyModel() : unit.def.figure === 'hadal' ? await HadalModel.load(onProgress) : new Guardian(unit.guise ?? 'gate', { hue: TEAM[unit.team] }); body.add(puppet.group); }   // a body that is told what its unit is doing
    else if (m?.url) {
      const gltf = await new GLTFLoader().loadAsync(m.url, onProgress); const obj = gltf.scene; obj.scale.setScalar(m.scale);
      obj.traverse(o => { if (!o.isMesh) return; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; const k = o.material; if (end) { mortal(k, end); end.casts.push(o); } if (k.map) k.map.anisotropy = 8; if (m.glow && k.name === m.glow && !shiny.includes(k)) { k.emissiveMap = k.map; k.emissive.set(0xffffff); k.emissiveIntensity = 0; shiny.push(k); } if (k.transparent && m.alphaTest) { k.transparent = false; k.alphaTest = m.alphaTest; k.depthWrite = true; } });
      body.add(obj); anim = new Animator(obj, gltf.animations); unit.anim = anim; if (unit.def.bend) curve = new Curve(body, unit.def.bend);
    } else {
      const h = m?.height ?? 170, r = m?.radius ?? unit.radius, mat = new THREE.MeshStandardMaterial({ color: m?.color ?? 0xe9e4d8, roughness: 0.8 });
      const c = new THREE.Mesh(m ? new THREE.CapsuleGeometry(r, h - 2 * r, 6, 20) : pawn(r, h), mat); if (m) c.position.y = h / 2; c.castShadow = c.receiveShadow = true; body.add(c); tint = [mat];
      if (m) { const nose = new THREE.Mesh(new THREE.ConeGeometry(12, 40, 12).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x40352a })); nose.position.set(0, h * 0.7, r + 10); body.add(nose); }
    }
    const pick = new THREE.Mesh(new THREE.CylinderGeometry(unit.radius + 18, unit.radius + 18, 200), new THREE.MeshBasicMaterial()); pick.position.y = 100; pick.visible = false; root.add(pick);
    this.scene.add(root); this.views.set(unit, { root, body, anim, curve, pick, tint, shiny, end, puppet, base: tint.map(t => t.color.clone()) }); this.sync(unit); return anim;
  }
  shineWings(unit, amount) { for (const k of this.views.get(unit)?.shiny ?? []) k.emissiveIntensity = 2 * amount; }
  /** Takes a unit off the map and frees its model. later: only at the next `sweep()`. */
  removeUnit(unit, { later = false } = {}) { const v = this.views.get(unit); if (!v) return; this.scene.remove(v.root); this.views.delete(unit); if (later) this.spent.push(v.root); else release(v.root); }
  /** Frees what was removed for later. A shader is thrown away with its last user, so everyone new is drawn once first, with and without glow, also who still stands in the fog: they take over the shaders of the old ones and nothing stutters in the fight. */
  sweep() {
    if (!this.spent.length) return; const roots = [...this.views.values()].map(v => v.root), seen = roots.map(r => r.visible); for (const r of roots) r.visible = true;
    if (this.glow?.on) { this.glow.busy++; this.glow.render(); this.glow.busy--; } this.renderer.setRenderTarget(null); this.renderer.render(this.scene, this.camera); roots.forEach((r, i) => { r.visible = seen[i]; }); for (const r of this.spent) release(r); this.spent = [];
  }
  sync(u) {
    const v = this.views.get(u); if (!v || !u.world) return; v.root.visible = u.alive ? u.team === 'blue' || u.world.visible(u, 'blue') : u.isChampion && u.now - u.diedAt < (v.end ? u.def.defeat.gone[1] : v.puppet ? v.puppet.lasts ?? 4 : 0.3);
    if (v.end) { const t = u.alive ? -1 : u.now - u.diedAt, { drain, gone } = u.def.defeat, k = ([a, b]) => Math.min(1, Math.max(0, (t - a) / (b - a))); v.end.drain.value = k(drain); v.end.gone.value = k(gone); for (const o of v.end.casts) o.castShadow = v.end.gone.value < 0.5; }
    v.root.position.set(u.pos.x, 0, u.pos.z); v.body.position.y = (u.hover ?? 0) + u.height + (v.lift ?? 0); v.body.rotation.y = u.viewYaw ?? u.yaw; v.body.rotation.z = -(u.lean ?? 0);
    v.tint.forEach((t, i) => t.color.copy(v.base[i]).lerp(u.now - u.lastHitAt < 0.09 ? RED : u.stunned ? GOLD : v.base[i], 0.6));
  }
  render(dt, champion) {
    for (const [u, v] of this.views) { if (this.scenery) v.lift = (v.lift ?? 0) + (this.scenery.heightAt(u.pos.x, u.pos.z) - (v.lift ?? 0)) * Math.min(1, 14 * dt); this.sync(u); if (v.puppet && v.root.visible && u.world) v.puppet.update(dt, { ...u.figure(), speed: u.moveSpeed * u.pace, yaw: u.yaw, view: u.viewYaw ?? u.yaw, hurt: Math.max(0, 1 - (u.now - u.lastHitAt) / 0.18) }); v.curve?.undo(); v.anim?.update(dt); v.curve?.apply(u.bend ?? 0, u.tailBend ?? 0); }
    if (this.locked && champion) this.focus.set(champion.pos.x, 0, champion.pos.z);
    this.zoom += (this.zoomTarget - this.zoom) * Math.min(1, 8 * dt); const c = this.camera;   // no screen shake, on purpose (yolowen: "a little jarring")
    c.position.set(this.focus.x, Math.sin(PITCH) * this.zoom, this.focus.z + Math.cos(PITCH) * this.zoom); c.rotation.set(-PITCH, 0, 0); c.updateMatrixWorld();
    this.scenery?.update(dt, this.feet ?? [...this.views.keys()]);
    const f = SUN_AT.copy(this.focus), px = 3800 / 2048; for (const a of SUN_AXES) f.addScaledVector(a, Math.round(f.dot(a) / px) * px - f.dot(a));   // the shadow picture moves in whole pixels, so shadow edges do not crawl
    this.sun.target.position.copy(f); this.sun.position.set(f.x - 900, f.y + 2100, f.z - 500); if (!this.glow?.render()) this.renderer.render(this.scene, c);
  }
  project(x, y, z) { const v = TMP.set(x, y, z).project(this.camera); return { x: (v.x + 1) / 2 * this.size.w, y: (1 - v.y) / 2 * this.size.h }; }
  /** Ground point and enemy under a screen position. */
  pick(px, py, units) {
    this.ray.setFromCamera({ x: px / this.size.w * 2 - 1, y: 1 - py / this.size.h * 2 }, this.camera); const o = this.ray.ray, t = -o.origin.y / o.direction.y, ground = { x: o.origin.x + o.direction.x * t, z: o.origin.z + o.direction.z * t };
    let unit = null, best = Infinity; for (const u of units) { const h = this.ray.intersectObject(this.views.get(u)?.pick ?? reach(u), false)[0]; if (h && h.distance < best) { best = h.distance; unit = u; } } return { ground, unit };
  }
}
/** What the mouse can hit on units without a model of their own (minions, towers): one invisible drum, moved to whoever is asked about. */
const DRUM = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 12), new THREE.MeshBasicMaterial()), reach = u => { const r = u.isStructure ? 130 : u.radius + 24, h = u.isStructure ? 700 : u.kind === 'siege' ? 190 : 150; DRUM.position.set(u.pos.x, h / 2 + u.height, u.pos.z); DRUM.scale.set(r, h, r); DRUM.updateMatrixWorld(); return DRUM; };
/** Curves the skeleton sideways on top of whatever clip is playing. `undo` puts the clip's own pose back first: the mixer skips bones whose clip value did not change. */
class Curve {
  constructor(body, def) {
    this.body = body; const add = (set, tail) => Object.entries(set ?? {}).map(([n, share]) => ({ bone: body.getObjectByName(n), share, tail, base: new THREE.Quaternion(), on: false })).filter(b => b.bone);
    this.bones = [...add(def.front, false), ...add(def.back, true)];
  }
  undo() { for (const b of this.bones) if (b.on) { b.bone.quaternion.copy(b.base); b.on = false; } }
  apply(front, back) {
    if (Math.abs(front) < 1e-3 && Math.abs(back) < 1e-3) return; this.body.updateWorldMatrix(true, true); UP.set(0, 1, 0).applyQuaternion(this.body.getWorldQuaternion(QA));
    for (const b of this.bones) b.axis = (b.axis ?? new THREE.Vector3()).copy(UP).applyQuaternion(b.bone.parent.getWorldQuaternion(QA).invert());   // the body's up, seen from the bone's parent
    for (const b of this.bones) { b.base.copy(b.bone.quaternion); b.on = true; b.bone.quaternion.premultiply(QA.setFromAxisAngle(b.axis, (b.tail ? -back : front) * b.share)); }
  }
}
/** Training dummy: a turned stone figure with a round head, like a chess pawn. */
const pawn = (r, h) => new THREE.LatheGeometry([[0, 0], [1.05, 0], [1.05, 0.07], [0.86, 0.11], [0.9, 0.16], [0.6, 0.24], [0.46, 0.46], [0.44, 0.6], [0.7, 0.64], [0.7, 0.68], [0.42, 0.71], [0.56, 0.78], [0.6, 0.86], [0.5, 0.94], [0.28, 0.99], [0, 1]].map(([x, y]) => new THREE.Vector2(x * r, y * h)), 24);
const SUN_AT = new THREE.Vector3(), SUN_AXES = (() => { const d = new THREE.Vector3(900, -2100, 500).normalize(), x = new THREE.Vector3(0, 1, 0).cross(d).normalize(); return [x, d.clone().cross(x)]; })();
const UP = new THREE.Vector3(), QA = new THREE.Quaternion(), RED = new THREE.Color(0xff6a5c), GOLD = new THREE.Color(0xf2d15c), TMP = new THREE.Vector3();
