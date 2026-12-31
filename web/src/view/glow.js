import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';

/** Glow (bloom), spell lights and glowing shapes. Only the brightest things glow: effects are drawn brighter than sunlit white (about 1.4), so snow and grass stay as they are.
 *  The extra drawing runs only while a glowing effect is alive; the rest of the time, and with the switch off, the game draws exactly as it did before. */
const LIGHTS = 3, SOFT = 360, LEVELS = 5, STRENGTH = 2.4, VIEW = new THREE.Vector3(0, Math.sin(56 * Math.PI / 180), Math.cos(56 * Math.PI / 180)), UP = new THREE.Vector3(0, 1, 0);   // VIEW: toward the fixed game camera

export class Glow {
  constructor(stage) {
    this.stage = stage; this.on = true; this.busy = 0; this.held = 0; this.px = { value: 1 };
    this.lights = Array.from({ length: LIGHTS }, () => { const l = new THREE.PointLight(0xffffff, 0, 1100, 2); l.until = 0; stage.scene.add(l); return l; }); stage.glow = this;
  }
  /** One full-size picture, then a small soft copy of its brightest parts (halved LEVELS times and added back up), then both put on screen in one step.
   *  Written for speed on laptop graphics: three's own bloom pass redraws the full-size picture several times. */
  build() {
    const rt = (o = {}) => new THREE.WebGLRenderTarget(4, 4, { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat, depthBuffer: false, ...o }), mat = (fragmentShader, uniforms, o = {}) => new THREE.ShaderMaterial({ vertexShader: QUAD_V, fragmentShader, uniforms, depthTest: false, depthWrite: false, toneMapped: false, ...o }), tex = () => ({ value: null });
    this.full = rt({ depthBuffer: true, samples: 4 }); this.soft = Array.from({ length: LEVELS }, () => rt()); this.quad = new FullScreenQuad();
    this.pick = mat(PICK, { t: tex() }); this.down = mat(DOWN, { t: tex(), px: { value: new THREE.Vector2() } }); this.up = mat(UP_F, { t: tex(), px: { value: new THREE.Vector2() } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor }); this.mix = mat(MIX, { t: tex(), glow: tex(), amount: { value: STRENGTH / LEVELS } }, { toneMapped: true });
    this.resize(this.stage.size);
  }
  resize({ w, h }) {
    const r = this.stage.renderer.getPixelRatio(); this.px.value = h * r / 2 / Math.tan(this.stage.camera.fov * Math.PI / 360); if (!this.full) return;
    this.full.setSize(Math.floor(w * r), Math.floor(h * r)); this.soft.forEach((t, i) => t.setSize(Math.max(1, Math.round(w / h * SOFT / 2 ** i)), Math.max(1, Math.round(SOFT / 2 ** i))));
  }
  pass(material, from, to) { const { renderer } = this.stage; material.uniforms.t.value = from.texture; material.uniforms.px?.value.set(1 / from.width, 1 / from.height); this.quad.material = material; renderer.setRenderTarget(to); this.quad.render(renderer); }
  draw() {
    const { renderer, scene, camera } = this.stage, s = this.soft, auto = renderer.autoClear; renderer.setRenderTarget(this.full); renderer.render(scene, camera); renderer.autoClear = false;
    this.pass(this.pick, this.full, s[0]); for (let i = 1; i < LEVELS; i++) this.pass(this.down, s[i - 1], s[i]); for (let i = LEVELS - 1; i > 0; i--) this.pass(this.up, s[i], s[i - 1]);
    this.mix.uniforms.glow.value = s[0].texture; this.pass(this.mix, this.full, null); renderer.autoClear = auto;
  }
  set(on) { this.on = on; for (const l of this.lights) { l.visible = on; l.intensity = 0; } }
  /** Draws the frame with glow and returns true, or returns false when there is nothing to glow. */
  render() { const k = this.busy ? 1 : this.held; this.held = 0; if (!this.on || !k) return false; if (!this.full) this.build(); this.mix.uniforms.amount.value = STRENGTH / LEVELS * k; this.draw(); return true; }
  /** Something that is no effect wants to glow in this picture, this much (0 to 1). Ask again for every picture; unlike an effect it can fade in and out. */
  keep(k) { this.held = Math.max(this.held, k); }
  /** Prepare everything once behind the loading box, so the first R does not stutter. The two shapes are kept so their shaders stay ready. */
  warm() {
    if (!this.on || this.kept) return; this.kept = [this.ribbon([V(0, -50, 0), V(1, -50, 0), V(2, -50, 0)], 1), this.motes([{ p: V(0, -50, 0), v: V(0, 0, 0), size: 1, color: 0xffffff }]), this.haze(1)]; this.kept[2].position.y = -50;
    this.stage.scene.add(...this.kept); this.busy++; this.render(); this.busy--; this.stage.scene.remove(...this.kept);
  }
  /** Borrow a light. Strength is what a white surface 100 units away receives (the sun gives 2.6). */
  light(color) { const l = this.lights.reduce((a, b) => a.until <= b.until ? a : b); l.until = performance.now(); const mine = l.until; l.color.set(color); const put = (x, y, z, strength) => { if (l.until !== mine) return; l.position.set(x, y, z); l.intensity = strength * 1e4; }; put.tint = c => { if (l.until === mine) l.color.copy(c); }; return put; }

  /** A glowing band through points: white-hot core, coloured edge. `uSpan` (tail, head) says which part shows, `uShape` how it tapers at the tail and the head. */
  ribbon(points, width, { a = 0x63f08f, b = a, gain = 2.3, cover = 0.92, core = 0.3, shape = [0.7, 0.14], flat = false, closed = false } = {}) {
    const n = points.length, pos = new Float32Array(n * 6), uv = new Float32Array(n * 4), idx = [], t = new THREE.Vector3(), s = new THREE.Vector3(), last = new THREE.Vector3(1, 0, 0);
    for (let i = 0; i < n; i++) {
      const p = points[i]; t.subVectors(points[closed ? (i + 1) % (n - 1) : Math.min(n - 1, i + 1)], points[closed ? (i + n - 2) % (n - 1) : Math.max(0, i - 1)]); s.crossVectors(t, flat ? UP : VIEW); if (s.lengthSq() < 1e-6 * t.lengthSq()) s.copy(last); s.normalize(); if (!closed && s.dot(last) < -0.5) s.negate(); last.copy(s);
      for (const [j, q] of [[0, -1], [1, 1]]) { pos.set([p.x + s.x * q * width / 2, p.y + s.y * q * width / 2, p.z + s.z * q * width / 2], i * 6 + j * 3); uv.set([i / (n - 1), q], i * 4 + j * 2); }
      if (i < n - 1) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...SHARED, vertexShader: RIBBON_V, fragmentShader: RIBBON_F, uniforms: { uA: { value: new THREE.Color(a) }, uB: { value: new THREE.Color(b) }, uGain: { value: gain }, uCover: { value: cover }, uCore: { value: core }, uFade: { value: 1 }, uSpan: { value: new THREE.Vector2(0, 1) }, uShape: { value: new THREE.Vector2(...shape) } } }));
    m.frustumCulled = false; m.renderOrder = 3; m.show = (tail, head, fade = 1) => { m.material.uniforms.uSpan.value.set(tail, head); m.material.uniforms.uFade.value = Math.max(0, fade); }; return m;
  }
  /** A soft cloud lying on the ground, exactly `r` wide. It is not bright enough to glow, so many can overlap. */
  haze(r, { a = 0xffb0c8, b = 0x9a62e8, gain = 0.62, cover = 0.62 } = {}) {
    const g = new THREE.PlaneGeometry(2 * r, 2 * r); g.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ ...SHARED, vertexShader: HAZE_V, fragmentShader: HAZE_F, uniforms: { uA: { value: new THREE.Color(a) }, uB: { value: new THREE.Color(b) }, uGain: { value: gain }, uCover: { value: cover }, uFade: { value: 0 }, uTime: { value: 0 } } }));
    m.frustumCulled = false; m.renderOrder = 1; m.show = (fade, t) => { m.material.uniforms.uFade.value = Math.max(0, fade) * (this.on ? 1 : 0.4); m.material.uniforms.uTime.value = t; }; return m;
  }
  /** Diamond flakes. Each has a start, a travel over its life, a size and a colour; `from`/`to` is the part of the effect it lives through. */
  motes(list, gain = 3.5) {
    const g = new THREE.BufferGeometry(), put = (name, k, f) => g.setAttribute(name, new THREE.Float32BufferAttribute(list.flatMap(f), k)), c = new THREE.Color();
    put('position', 3, q => [q.p.x, q.p.y, q.p.z]); put('aMove', 3, q => [q.v.x, q.v.y, q.v.z]); put('aColor', 3, q => c.set(q.color).toArray()); put('aData', 4, q => [q.size, q.from ?? 0, q.to ?? 1, Math.random() * 6.28]);
    const m = new THREE.Points(g, new THREE.ShaderMaterial({ ...SHARED, vertexShader: MOTE_V, fragmentShader: MOTE_F, uniforms: { uK: { value: 0 }, uGain: { value: gain }, uPx: this.px } })); m.frustumCulled = false; m.renderOrder = 4; m.show = k => { m.material.uniforms.uK.value = k; }; return m;
  }
}

const V = (x, y, z) => new THREE.Vector3(x, y, z);
// Colour is added on top while `cover` hides some of the ground behind it, so the colours stay strong on bright grass.
const SHARED = { transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor };
const END = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}';
// What glows: only light brighter than sunlit white. The hue is kept and the amount is capped, so green, violet and pink glow equally and never wash out to white.
const QUAD_V = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }', HEAD = 'uniform sampler2D t; uniform vec2 px; varying vec2 vUv; vec3 at(float x, float y) { return texture2D(t, vUv + px * vec2(x, y)).rgb; }\n';
// One invalid pixel (NaN) would be smeared into a big black square by the soft copies, so it is dropped here.
const PICK = `uniform sampler2D t; varying vec2 vUv; vec3 lit(vec2 o) { vec3 c = texture2D(t, vUv + o).rgb; float m = max(c.r, max(c.g, c.b)); if (isnan(c.r + c.g + c.b) || isinf(m)) return vec3(0.0); vec3 h = c / max(m, 1e-3); return h * h * min(max(m - 1.5, 0.0) * 1.4, 1.3); }
void main() { vec2 d = vec2(dFdx(vUv.x), dFdy(vUv.y)) * 0.25; gl_FragColor = vec4((lit(d) + lit(-d) + lit(vec2(d.x, -d.y)) + lit(vec2(-d.x, d.y))) * 0.25, 1.0); }`;
const DOWN = HEAD + 'void main() { gl_FragColor = vec4(at(0., 0.) * 0.5 + (at(-1., -1.) + at(1., -1.) + at(-1., 1.) + at(1., 1.)) * 0.125, 1.0); }';
const UP_F = HEAD + 'void main() { gl_FragColor = vec4(at(0., 0.) * 0.25 + (at(-1., 0.) + at(1., 0.) + at(0., -1.) + at(0., 1.)) * 0.125 + (at(-1., -1.) + at(1., -1.) + at(-1., 1.) + at(1., 1.)) * 0.0625, 1.0); }';
const MIX = 'uniform sampler2D t, glow; uniform float amount; varying vec2 vUv; void main() { gl_FragColor = vec4(texture2D(t, vUv).rgb + texture2D(glow, vUv).rgb * amount, 1.0);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}';
const RIBBON_V = 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }';
const RIBBON_F = `varying vec2 vUv; uniform vec3 uA, uB; uniform float uGain, uCover, uCore, uFade; uniform vec2 uSpan, uShape;
void main() {
  float t = (vUv.x - uSpan.x) / max(uSpan.y - uSpan.x, 1e-4); if (t <= 0.0 || t >= 1.0) discard;
  float top = uShape.x / (uShape.x + uShape.y), w = pow(t / top, uShape.x) * pow((1.0 - t) / (1.0 - top), uShape.y), s = abs(vUv.y) / max(w, 1e-3); if (s >= 1.0) discard;
  float edge = pow(1.0 - s, 1.5), hot = exp(-s * s * 40.0) * uCore, a = edge * uFade * smoothstep(0.0, 0.35, t + uShape.y);
  gl_FragColor = vec4((mix(uA, uB, vUv.x) * edge + vec3(hot)) * uGain * uFade * smoothstep(0.0, 0.35, t + uShape.y), clamp(a * 1.6, 0.0, 1.0) * uCover);${END}`;
const HAZE_V = 'varying vec2 vUv, vAt; void main() { vUv = uv * 2.0 - 1.0; vec4 w = modelMatrix * vec4(position, 1.0); vAt = w.xz; gl_Position = projectionMatrix * viewMatrix * w; }';
const HAZE_F = `varying vec2 vUv, vAt; uniform vec3 uA, uB; uniform float uGain, uCover, uFade, uTime;
float grain(vec2 i) { return fract(sin(dot(i, vec2(127.1, 311.7))) * 43758.5453); }
float cloud(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(grain(i), grain(i + vec2(1.0, 0.0)), f.x), mix(grain(i + vec2(0.0, 1.0)), grain(i + vec2(1.0, 1.0)), f.x), f.y); }
void main() {   // the pattern is fixed to the ground, so neighbouring clouds join without a seam
  vec2 p = vAt * 0.016 + vec2(uTime * 0.12, -uTime * 0.08); float n = 0.5 * cloud(p) + 0.3 * cloud(p * 2.3 + 7.0) + 0.2 * cloud(p * 5.1 - 3.0), d = length(vUv) + (n - 0.5) * 0.10, a = smoothstep(1.0, 0.80, d) * (0.10 + 0.62 * smoothstep(0.25, 0.75, n)) * uFade; if (a <= 0.002) discard;
  gl_FragColor = vec4(mix(uB, uA, n) * uGain * a, a * uCover);${END}`;
const MOTE_V = `attribute vec3 aMove, aColor; attribute vec4 aData; uniform float uK, uPx; varying vec3 vColor; varying float vTurn, vA;
void main() {
  float k = (uK - aData.y) / (aData.z - aData.y), e = 1.0 - pow(1.0 - clamp(k, 0.0, 1.0), 2.0); vA = k <= 0.0 || k >= 1.0 ? 0.0 : min(1.0, k * 8.0) * (1.0 - k); vColor = aColor; vTurn = aData.w + k * 5.0;
  vec4 p = modelViewMatrix * vec4(position + aMove * e, 1.0); gl_Position = projectionMatrix * p; gl_PointSize = vA > 0.0 ? aData.x * uPx / -p.z : 0.0;
}`;
const MOTE_F = `uniform float uGain; varying vec3 vColor; varying float vTurn, vA;
void main() {
  vec2 p = gl_PointCoord * 2.0 - 1.0; float c = cos(vTurn), s = sin(vTurn); p = mat2(c, -s, s, c) * p; float d = abs(p.x) * 1.9 + abs(p.y); if (d >= 1.0 || vA <= 0.0) discard;
  float a = smoothstep(1.0, 0.7, d) * min(1.0, vA * 2.0); gl_FragColor = vec4((vColor + 0.1) * uGain * a, a);${END}`;
