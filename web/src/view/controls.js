import * as THREE from 'three';

/** League controls. Clicks are read from the live camera each frame, so a held right button keeps steering while the view moves. */
export class Controls {
  constructor(canvas, stage, fx) {
    Object.assign(this, { canvas, stage, fx }); this.mouse = { x: canvas.clientWidth / 2, y: canvas.clientHeight / 2, inside: false }; this.held = false; this.keys = new Set(); this.armed = false; this.showRange = null;
    const at = e => { const r = canvas.getBoundingClientRect(); this.mouse.x = e.clientX - r.left; this.mouse.y = e.clientY - r.top; this.mouse.inside = true; };
    canvas.addEventListener('contextmenu', e => e.preventDefault());
    canvas.addEventListener('pointerdown', e => { at(e); try { canvas.setPointerCapture(e.pointerId); } catch {} if (e.button === 2) this.right(); if (e.button === 0) this.left(); });
    addEventListener('pointermove', at); addEventListener('pointerup', e => { if (e.button === 2) this.held = false; }); addEventListener('mouseup', e => { if (e.button === 2) this.held = false; });
    canvas.addEventListener('wheel', e => { e.preventDefault(); stage.scroll(Math.sign(e.deltaY)); }, { passive: false });
    addEventListener('keydown', e => { if (e.ctrlKey || e.metaKey || e.altKey || /INPUT|SELECT/.test(e.target.tagName)) return; const k = e.code; if (k === 'Space') e.preventDefault(); if (e.repeat) return; this.keys.add(k); this.key(k); });
    addEventListener('keyup', e => this.keys.delete(e.code)); addEventListener('blur', () => { this.held = false; this.keys.clear(); });
    this.rangeRing = new THREE.Mesh(new THREE.RingGeometry(0.985, 1, 96).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x9ff5d2, transparent: true, opacity: 0.6, depthWrite: false })); this.rangeRing.visible = false; stage.scene.add(this.rangeRing);
  }
  setChampion(c) { this.c = c; this.hovered = null; this.armed = this.held = false; }
  look() { const p = this.stage.pick(this.mouse.x, this.mouse.y, this.c.world.targets(this.c)); this.c.cursor = p.ground; this.hovered = p.unit; return p; }
  right() { this.armed = false; const p = this.look(); if (p.unit) { this.c.orderAttack(p.unit); this.fx.moveMarker(p.unit.pos, 0xff7a6b); } else { this.held = true; this.c.orderMove(p.ground); this.fx.moveMarker(p.ground); } }
  left() { const p = this.look(); if (this.armed) { this.armed = false; if (p.unit) this.c.orderAttack(p.unit); else this.c.orderAttackMove(p.ground); this.fx.moveMarker(p.ground, 0xff7a6b); } else this.c.orderSwing(p.unit?.pos ?? p.ground); }
  key(k) {
    const c = this.c; if (!c) return; this.look();
    if (/^Key[QWER]$/.test(k)) { c.press(k[3]); this.armed = false; } else if (k === 'KeyA') this.armed = true; else if (k === 'KeyS') { this.armed = false; c.stop(); } else if (k === 'KeyB') c.recall(); else if (k === 'KeyY') this.stage.locked = !this.stage.locked; else if (k === 'Escape') this.armed = false;
  }
  update(dt) {
    const c = this.c, s = this.stage; if (!c) return; const p = this.look();
    if (this.held && !(c.order?.type === 'move' && Math.hypot(c.order.to.x - p.ground.x, c.order.to.z - p.ground.z) < 5)) c.orderMove(p.ground);
    if (this.keys.has('Space')) s.focus.set(c.pos.x, 0, c.pos.z);
    else if (!s.locked && this.mouse.inside) { const m = this.mouse, e = 14, v = 2200 * dt; if (m.x < e) s.focus.x -= v; if (m.x > s.size.w - e) s.focus.x += v; if (m.y < e) s.focus.z -= v; if (m.y > s.size.h - e) s.focus.z += v; const b = c.world.arena.bounds; s.focus.x = Math.min(b.maxX, Math.max(b.minX, s.focus.x)); s.focus.z = Math.min(b.maxZ, Math.max(b.minZ, s.focus.z)); }
    const r = this.armed ? c.attackRange : this.showRange ? c.ability(this.showRange)?.range?.r ?? 0 : 0; this.rangeRing.visible = !!r; if (r) { this.rangeRing.scale.set(r, 1, r); this.rangeRing.position.set(c.pos.x, 6, c.pos.z); }
    this.canvas.style.cursor = this.armed ? 'crosshair' : p.unit ? 'pointer' : 'default';
  }
}
