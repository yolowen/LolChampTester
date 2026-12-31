import * as THREE from 'three';

/** A champion's defeat, timed to its `def.defeat` clips: the blow, the crash, the colour running out from the wingtips inward, and the body coming apart into light.
 *  The body itself (grey, dissolving) is done by the stage from the world clock; everything here is light, feathers and dust around it. Cosmetic only. */
const HUES = [0x1fe873, 0x12b4ff, 0xff2aa6, 0x7440ff, 0x12b4ff], TEAL = 0x12b4ff, VIOLET = 0x7440ff, TAU = Math.PI * 2;
const V = (x, y, z) => new THREE.Vector3(x, y, z), R = (a, b) => a + Math.random() * (b - a), out = k => 1 - (1 - k) ** 3, part = (t, a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
/** Where the wings lie once Kit is down (x to its left, z ahead), for the light that leaves them. */
const WINGS = [[139, 134], [167, -67], [-250, -33], [-97, -150]];

export function defeat(fx, u) {
  const { glow } = fx, { land } = u.fall, { drain, gone } = u.def.defeat, life = gone[1] + 0.5, { x, z } = u.pos, h0 = u.hover + u.height, s = Math.sin(u.viewYaw), c = Math.cos(u.viewYaw), at = (lx, y, lz) => V(lx * c + lz * s, y, lz * c - lx * s);
  const cut = (a, b) => ({ from: a / life, to: b / life }), wing = () => { const w = WINGS[Math.random() * 4 | 0], q = R(0.25, 1); return [w[0] * q + R(-26, 26), w[1] * q + R(-26, 26), q]; };
  // the blow tears light out of the wings; the crash knocks the rest loose; the colour lifts off tip first; the body follows it up
  const blow = Array.from({ length: 46 }, (_, i) => { const a = R(0, TAU), r = R(20, 150), v = R(120, 320), t = R(0, 0.12); return { p: at(Math.sin(a) * r, h0 + R(60, 190), Math.cos(a) * r), v: at(Math.sin(a) * v, R(20, 190), Math.cos(a) * v), size: R(20, 46), color: HUES[i % 5], ...cut(t, t + R(0.35, 0.8)) }; });
  const crash = Array.from({ length: 60 }, (_, i) => { const [a, b] = wing(), l = Math.hypot(a, b) || 1, v = R(60, 240); return { p: at(a, 14, b), v: at(a / l * v, R(40, 210), b / l * v), size: R(20, 48), color: HUES[i % 5], ...cut(land, land + R(0.4, 1)) }; });
  const leave = Array.from({ length: 120 }, (_, i) => { const [a, b, q] = wing(), t = drain[0] + (drain[1] - drain[0]) * (1 - q) + R(-0.1, 0.3); return { p: at(a, 18, b), v: at(R(-30, 30), R(110, 300), R(-30, 30)), size: R(16, 38), color: HUES[i % 5], ...cut(t, t + R(0.8, 1.5)) }; });
  const rise = Array.from({ length: 110 }, (_, i) => { const w = wing(), body = i % 2, a = body ? R(-45, 45) : w[0], b = body ? R(-150, 90) : w[1], t = gone[0] + R(0, 0.75) * (gone[1] - gone[0]); return { p: at(a, R(10, 60), b), v: at(-a * 0.35, R(190, 460), -b * 0.35), size: R(18, 44), color: i % 7 ? HUES[i % 5] : 0xffffff, ...cut(t, t + R(0.6, 1.1)) }; });
  const bits = glow.motes([...blow, ...crash, ...leave, ...rise].map(m => ({ ...m, to: Math.min(1, m.to) })));
  const circle = Array.from({ length: 49 }, (_, i) => V(Math.sin(i / 48 * TAU), 0, Math.cos(i / 48 * TAU))), ring = (w, a) => glow.ribbon(circle, w, { a, shape: [0.001, 0.001], flat: true, closed: true }), hit = ring(0.16, 0xdff4ff), shock = ring(0.2, TEAL), after = ring(0.1, VIOLET); [hit, shock, after].forEach(m => m.position.y = 6);
  const rakes = Array.from({ length: 16 }, (_, i) => { const a = (i + R(0.2, 0.8)) / 16 * TAU, r = R(230, 340); return glow.ribbon([0, 0.5, 1].map(t => at(Math.sin(a) * (60 + (r - 60) * t), 7, Math.cos(a) * (60 + (r - 60) * t))), i % 2 ? 26 : 15, { a: HUES[i % 5], flat: true, shape: [0.35, 0.75], core: 0.5 }); });
  const drop = [-1, 1].map((q, i) => glow.ribbon(Array.from({ length: 13 }, (_, j) => { const t = j / 12; return at(q * (150 + 70 * Math.sin(Math.PI * t)), (1 - t * t) * (240 + h0) + 12, -60 + 90 * t); }), 40, { a: [0x1fe873, 0xff2aa6][i], b: VIOLET }));   // the wingtips draw two lines down as they fall
  const soul = [0, 1, 2].map(i => glow.ribbon(Array.from({ length: 26 }, (_, j) => { const t = j / 25, a = i / 3 * TAU + 4.4 * t, r = 95 * (1 - t) ** 0.8 + 8; return V(Math.sin(a) * r, 12 + 420 * t, Math.cos(a) * r); }), 24, { a: HUES[i], b: VIOLET, shape: [0.7, 0.5] }));
  const g = new THREE.Group(), lamp = glow.light(TEAL); g.add(bits, hit, shock, after, ...rakes, ...drop, ...soul); g.position.set(x, 0, z); let down = false;
  fx.wings(u, land + 0.3, k => 1.3 * (1 - k) * (0.55 + 0.45 * Math.sin(k * 41) * Math.sin(k * 23)));   // the wings gutter like a lamp and go out at the crash
  fx.shine(g, life, k => {
    const t = k * life, a = t / 0.4, b = (t - land) / 0.7, d = part(t, gone[0], life - 0.1); bits.show(k);
    const wave = (m, q, r0, r1, p) => { m.visible = q > 0 && q < 1; if (m.visible) { const r = r0 + (r1 - r0) * out(q); m.scale.set(r, 1, r); m.show(-1, 1.01, (1 - q) ** p); } };
    wave(hit, a, 40, 210, 1.6); wave(shock, b, 60, 400, 1.3); wave(after, b * 0.8, 40, 270, 1.4);
    rakes.forEach(m => { m.visible = b > 0 && b < 1; if (m.visible) m.show(Math.max(0, b * 1.4 - 0.4), Math.max(0.001, Math.min(1, 0.3 + b * 5)), (1 - b) ** 1.3); });
    const f = part(t, land - 0.3, land), e = part(t, land, land + 0.3); drop.forEach(m => { m.visible = f > 0 && e < 1; m.show(Math.max(0, f * 1.2 - 0.6), Math.max(0.001, f), 1 - e); });
    soul.forEach(m => { m.visible = d > 0 && d < 1; if (m.visible) m.show(Math.max(0, d * 1.5 - 0.5), Math.max(0.001, Math.min(1, d * 1.5)), Math.sin(Math.PI * d) ** 0.6); });
    if (t < land) lamp(x, 130 + h0, z, 7 * (1 - part(t, 0, land)) ** 1.5); else if (t < land + 0.5) lamp(x, 150, z, 7 * (1 - part(t, land, land + 0.5)) ** 2); else if (d > 0) lamp(x, 90 + 260 * d, z, 6 * Math.sin(Math.PI * d)); else lamp(x, 70, z, 0);
    if (!down && t >= land) { down = true; if (fx.lane) fx.lane.dust(x, z, 340, 15, 5, 24, 0.75); else fx.dust(u.pos, 240); }
  });
  feathers(fx, V(x, 0, z), at, h0, land, life);
}

/** Loose feathers: thrown out by the blow and by the crash, they rock down through the air and stay lying round the body until it is gone. */
function feathers(fx, home, at, h0, land, life) {
  const n = 34, shape = new THREE.Shape(); shape.moveTo(0, -1); shape.quadraticCurveTo(0.34, -0.2, 0.2, 0.55); shape.quadraticCurveTo(0.1, 0.95, 0, 1); shape.quadraticCurveTo(-0.26, 0.6, -0.27, 0.1); shape.quadraticCurveTo(-0.24, -0.5, 0, -1);
  const mesh = new THREE.InstancedMesh(new THREE.ShapeGeometry(shape, 5).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.9, emissive: 0x2a3036 }), n), tint = [0xffffff, 0xf3f7ff, 0xe4f1f4, 0x7fd9a8, 0xffffff, 0xd9a4dd]; mesh.castShadow = true; mesh.frustumCulled = false; mesh.position.copy(home);
  const list = Array.from({ length: n }, (_, i) => { const first = i < 14, a = R(0, TAU), r = R(20, 130), v = first ? R(140, 420) : R(160, 520); mesh.setColorAt(i, new THREE.Color(tint[i % 6])); return { t0: first ? R(0, 0.1) : land + R(0, 0.04), p: at(Math.sin(a) * r, first ? h0 + R(70, 160) : R(16, 40), Math.cos(a) * r), v: at(Math.sin(a) * v, first ? R(120, 330) : R(190, 430), Math.cos(a) * v), size: R(13, 25), turn: R(0, TAU), rock: R(2.6, 4.2), ph: R(0, TAU), fall: R(62, 105), y: R(3, 6), end: R(0.82, 0.99) }; });
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = V(), S = V();
  fx.add(mesh, life, k => {
    list.forEach((f, i) => {
      const t = k * life - f.t0, drag = 2.6, go = t > 0 ? (1 - Math.exp(-drag * t)) / drag : 0, y = f.p.y + (f.v.y + f.fall) * go - f.fall * Math.max(0, t), air = Math.min(1, Math.max(0, (y - f.y) / 40)), sway = Math.sin(t * f.rock + f.ph) * air;
      P.set(f.p.x + f.v.x * go + Math.cos(f.turn) * 22 * sway, Math.max(f.y, y), f.p.z + f.v.z * go - Math.sin(f.turn) * 22 * sway); E.set(0.7 * Math.cos(t * f.rock + f.ph) * air, f.turn + 0.5 * sway, 0.8 * sway);
      M.compose(P, Q.setFromEuler(E), S.setScalar(t <= 0 ? 0 : f.size * Math.min(1, t * 12) * (1 - part(k, f.end - 0.08, f.end)))); mesh.setMatrixAt(i, M);
    }); mesh.instanceMatrix.needsUpdate = true;
  });
}

/** Lets a champion's own materials lose their colour (`drain` 0 to 1, wingtips first, a line of light on the edge) and dissolve (`gone` 0 to 1). */
export function mortal(material, state) {
  if (material.userData.mortal) return; material.userData.mortal = true;
  material.onBeforeCompile = sh => {
    sh.uniforms.uDrain = state.drain; sh.uniforms.uGone = state.gone;
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRest;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vRest; uniform float uDrain, uGone;
      float h3(vec3 p) { p = fract(p * vec3(.1031, .11369, .13787)); p += dot(p, p.yzx + 19.19); return fract((p.x + p.y) * p.z); }
      float n3(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
      if (uDrain > 0.) {
        float ragged = n3(vRest * 5.), far = clamp(length(vRest.xz) / 3.3, 0., 1.), line = uDrain * 1.5 - (1. - far) - .25 * ragged, off = smoothstep(0., .22, line), rim = off * (1. - off) * 4. * step(uDrain, .999);
        vec3 was = diffuseColor.rgb; float grey = dot(was, vec3(.3, .59, .11));
        diffuseColor.rgb = mix(was, (grey * .72 + .03) * vec3(.88, .94, 1.04), off); totalEmissiveRadiance = totalEmissiveRadiance * (1. - off) + was * rim * 1.6;
      }
      if (uGone > 0.) { float eat = n3(vRest * 9.) * .7 + n3(vRest * 23.) * .3, q = uGone * 1.15 - .08; if (eat < q) discard; totalEmissiveRadiance += vec3(.35, 1.3, 1.9) * smoothstep(.09, 0., eat - q) * 1.5; }`);
  };
  material.customProgramCacheKey = () => 'mortal'; material.needsUpdate = true;
}
