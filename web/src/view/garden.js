import * as THREE from 'three';
import { noise, FALL } from '../maps/garden.js';
import { C, M, Shape, V, clamp, lerpC, mix } from './shape.js';

/** How the Sunken Garden looks. All of it is made here in code from the map's `field`: painted ground, cliffs, trees, brush, water, ruins, towers.
 *  Kept fast by drawing plants in tiles (only tiles on screen are drawn) and by letting plain tree cores cast the shadows, not the leaves. */
const X0 = -2600, X1 = 3400, Z0 = -7900, Z1 = 7700, GX = 200, GZ = 500, TILE = 1500;           // the whole scene
const PX = -1300, PZ = -6750, PW = 3200, PH = 13500;                                          // the part Kit can see the ground of
const SHEETS = [[-6750, -4000, 2650, 0.7], [-4000, -1350, 2650, 0.75], [-1350, 1350, 3200, 0.8], [1350, 4000, 2650, 0.75], [4000, 6750, 2650, 0.7]], LAP = 40;   // its detailed ground pictures: from z, to z, width, dots per unit; each a little larger than what it covers, so no seam shows
const SUN = [new THREE.Color(0xfff0cf), 3.0], SKY = [0xdcefff, 0x5d7a4e, 1.55], BACK = 0x1c3a26;

let seed = 1; const rnd = () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }, R = (a, b) => a + rnd() * (b - a);
/* ---------- plants and rocks ---------- */
const TREES = [{ h: 330, w: 1.2, leaf: [0x143420, 0x2c662b, 0x76a842], size: 1.3 }, { h: 290, w: 1, leaf: [0x123830, 0x246c4f, 0x55a87a], size: 1.15 }];
/** A crown of lumps. Returns [plain core with trunk, leaves]: dark inside and below, light on top. */
function tree(kind, s, count = 72) {
  seed = 100 + s * 31; const core = new Shape(), leaves = new Shape(), cols = kind.leaf.map(C), bark = C(0x5b4633), bark2 = C(0x7d6448), H = kind.h, w = kind.w;
  core.sweep([V(0, -30, 0), V(R(-12, 12), H * 0.35, R(-12, 12)), V(R(-20, 20), H * 0.8, R(-20, 20))], [26 * w, 17 * w, 7 * w], v => lerpC(bark, bark2, noise(v.x / 9 + 50, v.y / 16 + 50)), { sides: 6, n: 5 });
  const lumps = [[0, H * 0.92, 0, 105, 80], ...Array.from({ length: 5 }, (_, i) => { const a = i / 5 * 6.28 + R(-0.4, 0.4); return [Math.cos(a) * 92, H * R(0.66, 0.84), Math.sin(a) * 92, R(72, 96), R(52, 70)]; })].map(l => [l[0] * w, l[1], l[2] * w, l[3] * w, l[4] * w]), lo = H * 0.45, hi = H * 1.1;
  const tone = k => k < 0.55 ? lerpC(cols[0], cols[1], k / 0.55) : lerpC(cols[1], cols[2], (k - 0.55) / 0.5);
  for (const [x, y, z, r, ry] of lumps) {
    core.add(new THREE.IcosahedronGeometry(0.8, 1), v => tone((v.y - lo) / (hi - lo) * 0.62), M(x, y, z, r, ry, r));
    for (let i = 0; i < count; i++) {
      const u = 1 - 0.98 * rnd() ** 1.15, a = R(0, 6.283), q = Math.sqrt(1 - u * u), o = V(Math.cos(a) * q, u, Math.sin(a) * q), c = V(x + o.x * r, y + o.y * ry, z + o.z * r), side = V(-Math.sin(a), R(-0.3, 0.3), Math.cos(a)).normalize(), out = o.clone().add(V(0, -0.35, 0)).normalize(), l = R(22, 37) * kind.size, hN = o.clone().add(V(0, 0.35, 0)).normalize(), col = tone((c.y - lo) / (hi - lo) + (o.y - 0.2) * 0.35 + R(-0.18, 0.18)), dark = col.clone().multiplyScalar(0.72);
      const at = (s1, s2) => c.clone().addScaledVector(side, s1 * l * 0.42).addScaledVector(out, s2 * l), b = at(0, -0.3), tip = at(0, 1); leaves.tri(b, at(1, 0.25), tip, dark, col, col, hN); leaves.tri(b, tip, at(-1, 0.25), dark, col, dark, hN);
   }
 }
  return [core.geometry(), leaves.geometry()];
}
function tuft(h, n, spread, a, b, wide) {
  const t = new Shape(), lo = C(a), hi = C(b), up = V(0, 1, 0);
  for (let i = 0; i < n; i++) { const q = R(0, 6.28), d = Math.sqrt(rnd()) * spread, x = Math.cos(q) * d, z = Math.sin(q) * d, lean = R(0.15, 0.55), H = h * R(0.65, 1.1), f = R(0, 3.14), ux = Math.cos(f) * wide, uz = Math.sin(f) * wide, k = R(0, 0.35), P = (e, y, w) => V(x + Math.cos(q) * H * e + ux * w, y, z + Math.sin(q) * H * e + uz * w), mid = lerpC(lo, hi, 0.5 + k), top = lerpC(lo, hi, 0.85 + k), m = lean * 0.35; t.tri(P(0, 0, -1), P(0, 0, 1), P(m, H * 0.58, 0.8), lo, lo, mid, up); t.tri(P(0, 0, -1), P(m, H * 0.58, 0.8), P(m, H * 0.58, -0.8), lo, mid, mid, up); t.tri(P(m, H * 0.58, -0.8), P(m, H * 0.58, 0.8), P(lean, H, 0), mid, mid, top, up); }
  return t.geometry();
}
function rock(s) {
  const g = new THREE.IcosahedronGeometry(1, 1), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = V().fromBufferAttribute(p, i); v.multiplyScalar(0.72 + 0.5 * mix(noise(v.x * 1.5 + s * 7 + 20, v.y * 1.5 + 20), noise(v.z * 1.5 + s * 3 + 40, v.y * 1.5 + 9), 0.5)); p.setXYZ(i, clamp(v.x, -0.78, 0.8), Math.min(v.y, 0.72), clamp(v.z, -0.8, 0.76)); }
  const a = C(0x5a5850), b = C(0x9a9484), moss = C(0x4a7238); return new Shape().add(g, (v, n) => lerpC(lerpC(a, b, v.y * 0.6 + 0.45 + 0.2 * noise(v.x * 4 + 9, v.z * 4 + 9)), moss, (n.y - 0.6) * 1.9 * (0.55 + 0.9 * noise(v.x * 3 + 60, v.z * 3 + 60)))).geometry();
}

/* ---------- stonework ---------- */
const STONE = [C(0x8f8772), C(0xd9d0b8), C(0x6a9448)], GOLD = C(0xd8a840);
const stone = (v, n) => lerpC(lerpC(STONE[0], STONE[1], 0.2 + v.y / 900 + 0.5 * mix(noise(v.x / 30 + 60, v.y / 30 + 60), noise(v.z / 30 + 30, v.y / 30 + 60), 0.5)), STONE[2], n && noise(v.x / 45 + 90, v.z / 45 + 90) > 0.5 ? (n.y - 0.5) * 1.3 : 0);
const flute = (r, h, top = 0.86, cuts = 12) => { const g = new THREE.CylinderGeometry(r * top, r, h, cuts * 2, 5), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), k = 1 - 0.09 * Math.max(0, Math.cos(Math.atan2(z, x) * cuts)); p.setXYZ(i, x * k, p.getY(i), z * k); } return g; };
const block = (w, h, d, r = 1) => { const g = new THREE.BoxGeometry(w, h, d, 2, 1, 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setXYZ(i, p.getX(i) + (rnd() - 0.5) * r, p.getY(i), p.getZ(i) + (rnd() - 0.5) * r); return g; };
const column = kind => { const t = new Shape().add(new THREE.BoxGeometry(100, 22, 100), stone, M(0, 11, 0)).add(new THREE.CylinderGeometry(42, 48, 14, 16), stone, M(0, 29, 0));
  if (kind === 'tall') return t.add(flute(37, 200), stone, M(0, 136, 0)).add(new THREE.CylinderGeometry(50, 34, 20, 16), stone, M(0, 246, 0)).add(new THREE.BoxGeometry(104, 18, 104), stone, M(0, 265, 0));
  const g = flute(37, 74, 0.95), p = g.attributes.position; for (let i = 0; i < p.count; i++) if (p.getY(i) > 30) p.setY(i, p.getY(i) + p.getX(i) * 0.45 + (noise(p.getX(i) / 9 + 30, p.getZ(i) / 9 + 30) - 0.5) * 26); return t.add(g, stone, M(0, 73, 0)); };
/** Tower in three pieces (steps, everything above them, and the stump that is left when it falls): stepped base, four gold-tipped buttresses, a fluted shaft, and a crown of stone feathers folded round the crystal. */
function tower(tint) {
  const base = new Shape(), t = new Shape(), ruin = new Shape(), glow = C(tint), lit = (v, n) => { const c = n && n.y > 0.8 && v.y > 445 ? C(0x343c46).lerp(glow, 0.13) : stone(v, n), d = Math.hypot(v.x, v.y - 560, v.z); return lerpC(c, glow, 0.3 * Math.exp(-((d / 125) ** 2))); };
  [[212, 26], [178, 26], [146, 24]].forEach(([r, h], i) => base.add(new THREE.CylinderGeometry(r * 0.96, r, h, 8), stone, M(0, 13 + i * 26, 0, 1, 1, 1, 0.3927)));
  for (let i = 0; i < 4; i++) { const q = (i + 0.5) / 4 * 6.2832, p = (r, y) => V(Math.cos(q) * r, y, Math.sin(q) * r); t.sweep([p(158, 50), p(150, 150), p(104, 235), p(70, 330)], [34, 27, 20, 9], stone, { sides: 4, n: 8 }); t.add(new THREE.OctahedronGeometry(20), GOLD, M(Math.cos(q) * 158, 176, Math.sin(q) * 158, 1, 1.5, 1)); }
  t.add(flute(80, 320, 0.76), stone, M(0, 238, 0)); for (const [r, y] of [[84, 104], [68, 372]]) t.add(new THREE.TorusGeometry(r, 7, 6, 24), GOLD, M(0, y, 0, 1, 1, 1, 0, 1.5708)); t.add(new THREE.CylinderGeometry(112, 62, 44, 8), lit, M(0, 412, 0, 1, 1, 1, 0.3927)); t.add(new THREE.CylinderGeometry(122, 118, 18, 8), lit, M(0, 443, 0, 1, 1, 1, 0.3927));
  for (let i = 0; i < 6; i++) { const q = i / 6 * 6.2832, p = (r, y, o = 0) => V(Math.cos(q + o) * r, y, Math.sin(q + o) * r); t.sweep([p(96, 440), p(136, 505, 0.05), p(128, 590, 0.12), p(84, 672, 0.22)], [30, 38, 26, 3], v => lerpC(lit(v), GOLD, (v.y - 610) / 30), { sides: 6, flat: 0.34, n: 9 }); }
  const stub = flute(84, 130, 0.92), sp = stub.attributes.position; for (let i = 0; i < sp.count; i++) if (sp.getY(i) > 40) sp.setY(i, sp.getY(i) + (noise(sp.getX(i) / 16 + 5, sp.getZ(i) / 16 + 5) - 0.5) * 150 - sp.getX(i) * 0.35); ruin.add(stub, stone, M(0, 130, 0));
  for (let i = 0; i < 4; i++) { const q = (i + 0.5) / 4 * 6.2832, p = (r, y) => V(Math.cos(q) * r, y, Math.sin(q) * r), h = [150, 95, 120, 185][i]; ruin.sweep([p(158, 50), p(154, 50 + h * 0.5), p(132, 50 + h)], [34, 29, 17], stone, { sides: 4, n: 5 }); }
  for (let i = 0; i < 16; i++) { const q = i * 2.4, r = 100 + (i * 37) % 95, k = 16 + (i * 13) % 26; ruin.add(new THREE.BoxGeometry(k * 1.7, k, k * 1.3), stone, M(Math.cos(q) * r, 78 + k * 0.4, Math.sin(q) * r, 1, 1, 1, i, i * 0.7, i * 0.4)); }
  for (let i = 0; i < 3; i++) { const q = 0.6 + i * 2.1, p = (r, y) => V(Math.cos(q) * r, y, Math.sin(q) * r); ruin.sweep([p(80, 92), p(120, 118), p(180, 100), p(222, 62)], [30, 36, 24, 4], v => lerpC(stone(v), GOLD, (Math.hypot(v.x, v.z) - 170) / 40), { sides: 6, flat: 0.36, n: 7 }); }
  return { base: base.geometry(), top: t.geometry(), ruin: ruin.geometry() };
}

/** The crystal of a base, in the same three pieces: a stepped dais and six tall stone feathers that open round a great floating crystal. */
function shrine(tint) {
  const base = new Shape(), t = new Shape(), ruin = new Shape(), glow = C(tint), lit = (v, n) => lerpC(stone(v, n), glow, 0.42 * Math.exp(-((Math.hypot(v.x, v.y - 270, v.z) / 150) ** 2))), ring = (i, n, o = 0) => (r, y, s = 0) => V(Math.cos((i + o) / n * 6.2832 + s) * r, y, Math.sin((i + o) / n * 6.2832 + s) * r);
  [[215, 24], [184, 24], [150, 22]].forEach(([r, h], i) => base.add(new THREE.CylinderGeometry(r * 0.96, r, h, 12), stone, M(0, 12 + i * 24, 0))); base.add(new THREE.TorusGeometry(150, 7, 6, 36), GOLD, M(0, 72, 0, 1, 1, 1, 0, 1.5708));
  t.add(new THREE.CylinderGeometry(74, 104, 46, 12), lit, M(0, 92, 0)); t.add(new THREE.TorusGeometry(76, 7, 6, 30), GOLD, M(0, 116, 0, 1, 1, 1, 0, 1.5708));
  for (let i = 0; i < 6; i++) { const p = ring(i, 6, 0.5), high = i % 2 ? 330 : 420; t.sweep([p(128, 60), p(182, 150, 0.03), p(178, high * 0.7, 0.08), p(120, high, 0.16)], [34, 40, 28, 3], v => lerpC(lit(v), GOLD, (v.y - high + 75) / 40), { sides: 6, flat: 0.32, n: 10 }); ruin.sweep([p(128, 60), p(172, 110 + (i * 37) % 50), p(186, 130 + (i * 53) % 60)], [34, 32, 18], stone, { sides: 5, flat: 0.4, n: 5 }); }
  for (let i = 0; i < 18; i++) { const q = i * 2.4, r = 40 + (i * 37) % 150, k = 14 + (i * 13) % 26; ruin.add(new THREE.BoxGeometry(k * 1.7, k, k * 1.3), stone, M(Math.cos(q) * r, 74 + k * 0.4, Math.sin(q) * r, 1, 1, 1, i, i * 0.7, i * 0.4)); }
  return { base: base.geometry(), top: t.geometry(), ruin: ruin.geometry() };
}

/* ---------- the ground, painted once by the graphics card and then used as a plain picture ---------- */
const NOISE = `float h1(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);} vec2 h2(vec2 p){return vec2(h1(p),h1(p+71.7));}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float s=0.,a=.5;for(int i=0;i<OCT;i++){s+=a*ns(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}`;
const GROUND = `precision highp float; varying vec2 vUv; uniform sampler2D uField; uniform vec2 uAt,uSize,uFrom,uSpan; uniform vec3 path1,path2,stone1,stone2,grass1,grass2,grass3,rock1,rock2,bed,shore,flower1,flower2,floor1; uniform int OCT;
${NOISE}
vec4 vor(vec2 p){vec2 i=floor(p),f=fract(p),id=vec2(0);float a=9.,b=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),o=h2(i+g)*.8+.1;float d=length(g+o-f);if(d<a){b=a;a=d;id=i+g;}else b=min(b,d);}return vec4(a,b-a,id);}
vec4 F(vec2 p){return texture2D(uField,(p-uAt)/uSize);}
float stones(vec2 p,vec4 f,out vec2 id){vec4 v=vor((p+(vec2(fb(p/90.),fb(p/90.+9.))-.5)*50.)/130.);id=v.zw;return smoothstep(.05,.2,v.y)*step(h1(id*3.7),.58*(1.-smoothstep(-260.,40.,f.x))+.05*step(f.x,30.)+.5*step(abs(f.z+30.),45.));}
float hgt(vec2 p,vec4 f){vec2 id;float s=stones(p,f,id),lane=smoothstep(20.,-30.,f.x),g=fb(vec2(p.x/9.,p.y/30.)+fb(p/120.)*3.)*.8+fb(p/60.)*.6,d=fb(p/38.)*.45+fb(p/9.)*.16;return mix(g+.35,d,lane)+s*(.42+.2*h1(id)+.1*fb(p/16.))*step(f.y,20.);}
void main(){vec2 p=uFrom+vUv*uSpan;vec4 f=F(p);vec2 id;float s=stones(p,f,id),lane=smoothstep(20.,-30.,f.x+(fb(p/22.)-.5)*70.),big=fb(p/420.),med=fb(p/110.+4.),fine=fb(p/14.);
 vec3 g=mix(grass1,grass2,smoothstep(.3,.7,med));g=mix(g,grass3,smoothstep(.52,.72,big)*.7);g*=.8+.4*fb(vec2(p.x/7.,p.y/26.)+med*4.);
 vec3 d=mix(path1,path2,smoothstep(.28,.72,fb(p/150.+2.)));d*=.86+.28*fine;d=mix(d,path1*.72,smoothstep(-150.,10.,f.x)*.45);
 vec4 pb=vor(p/26.);d=mix(d,mix(stone1,stone2,h1(pb.zw+3.)),step(.93,h1(pb.zw))*smoothstep(.3,.18,pb.x)*step(.45,fb(p/130.+50.))*.7);
 vec3 c=mix(g,d,lane),sc=mix(stone1,stone2,h1(id+1.3))*(.84+.32*fb(p/18.));sc=mix(sc,grass1,smoothstep(.55,.75,fb(p/34.+6.))*.5);c=mix(c*(1.-.35*step(.01,s)*(1.-s)),sc,s);
 vec4 fl=vor(p/34.);c=mix(c,mix(flower1,flower2,step(.5,h1(fl.zw+2.))),step(1.-.35*smoothstep(.45,.7,fb(p/200.+20.)),h1(fl.zw+8.))*smoothstep(.2,.12,fl.x)*(1.-lane)*step(20.,f.z));
 float e=2.5,h0=hgt(p,f);vec2 gr=vec2(hgt(p+vec2(e,0),F(p+vec2(e,0)))-h0,hgt(p+vec2(0,e),F(p+vec2(0,e)))-h0);c*=clamp(1.+dot(gr,vec2(.87,.49))*2.1,.5,1.6);
 c=mix(c,shore*(.8+.4*fine),smoothstep(70.,0.,f.z)*.75*(1.-s*.6));c=mix(c,mix(bed*1.35,bed*.75,smoothstep(0.,-130.,f.z))*(.75+.5*med+.25*s),smoothstep(6.,-24.,f.z));
 c*=1.-.45*smoothstep(-110.,0.,f.y)*step(f.y,0.);c=mix(c,mix(rock1,rock2,fb(p/40.))*(.7+.6*fb(p/12.)),smoothstep(-4.,8.,f.y));c=mix(c,floor1*(.7+.6*med),smoothstep(60.,95.,f.y));
 c*=1.-.4*smoothstep(20.,-40.,f.w);gl_FragColor=vec4(pow(c,vec3(1./2.2)),1.);}`;
const PAINT = { path1: 0x8f7a5a, path2: 0xa89270, stone1: 0xa39c8a, stone2: 0xbdb5a0, grass1: 0x3c6638, grass2: 0x55833f, grass3: 0x2f6a4c, rock1: 0x6d6a60, rock2: 0x8d8878, floor1: 0x24452c, bed: 0x2f8a86, shore: 0x8a7a58, flower1: 0xf4f0e0, flower2: 0xf0a8b8 };
const flatQuad = (uniforms, fragmentShader) => { const s = new THREE.Scene(), m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms, vertexShader: 'varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader, depthTest: false, toneMapped: false })); m.frustumCulled = false; s.add(m); return s; };
/** Paints all of SHEETS, one after the other, with one and the same shader. It is a big one, and Firefox prepares it from zero for every new material, so there is only one material for all of them.
 *  How often `fb` repeats (OCT) is handed over as a number instead of written into the shader: the driver then keeps the loops as loops and is done three times sooner, with the same picture. */
function paintGround(renderer, tex) {
  const u = { OCT: { value: 5 }, uField: { value: tex }, uAt: { value: new THREE.Vector2(PX, PZ) }, uSize: { value: new THREE.Vector2(PW, PH) }, uFrom: { value: new THREE.Vector2() }, uSpan: { value: new THREE.Vector2() } }; for (const [n, v] of Object.entries(PAINT)) u[n] = { value: C(v) };
  const s = flatQuad(u, GROUND), eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), pictures = SHEETS.map(([z0, z1, w, dots]) => {
    u.uFrom.value.set(PX - LAP, z0 - LAP); const span = u.uSpan.value.set(w + 2 * LAP, z1 - z0 + 2 * LAP), target = new THREE.WebGLRenderTarget(Math.round(span.x * dots), Math.round(span.y * dots), { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: false, anisotropy: 8 });
    renderer.setRenderTarget(target); renderer.render(s, eye); return target.texture;
  });
  renderer.setRenderTarget(null); s.children[0].geometry.dispose(); s.children[0].material.dispose(); return pictures;
}

/** `wind` bends plants; brush also leans away from anyone standing in it. */
function plantMaterial(shared, bend, part) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
  m.onBeforeCompile = k => {
    Object.assign(k.uniforms, shared); k.fragmentShader = k.fragmentShader.replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;');   // both sides of a leaf are lit alike
    k.vertexShader = 'uniform float uWind; uniform vec4 uFeet[4];\n' + k.vertexShader.replace('#include <project_vertex>', `vec4 mvPosition = instanceMatrix * vec4(transformed, 1.0); vec2 at = instanceMatrix[3].xz; float up = max(0.0, mvPosition.y - instanceMatrix[3].y);
      mvPosition.xz += vec2(sin(uWind * 1.7 + at.x * 0.006 + at.y * 0.004), cos(uWind * 1.3 + at.y * 0.007)) * up * ${bend.toFixed(3)};
      ${part ? 'for (int i = 0; i < 4; i++) { vec2 d = at - uFeet[i].xy; float l = length(d), q = uFeet[i].z * smoothstep(125.0, 35.0, l); mvPosition.xz += d / max(l, 1.0) * q * up * 0.85; mvPosition.y -= q * up * 0.5; }' : ''}
      mvPosition = modelViewMatrix * mvPosition; gl_Position = projectionMatrix * mvPosition;`);
 }; m.customProgramCacheKey = () => `plant${bend}${part}`; return m;
}
const halo = (() => { let t; return () => { if (t) return t; const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(0.25, 'rgba(255,255,255,.42)'); g.addColorStop(0.6, 'rgba(255,255,255,.1)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return t = new THREE.CanvasTexture(c); }; })();

export function buildGarden(stage, map) {
  const root = new THREE.Group(), tick = [], { field, heightAt } = map, shared = { uWind: { value: 0 }, uFeet: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) } };
  // what is where, as a picture for the shaders
  const fw = 256, fh = 1080, data = new Float32Array(fw * fh * 4); for (let j = 0; j < fh; j++) for (let i = 0; i < fw; i++) { const f = field(PX + (i + 0.5) / fw * PW, PZ + (j + 0.5) / fh * PH); data.set([f.lane, f.wall, f.river, f.brush], (j * fw + i) * 4); }
  const tex = new THREE.DataTexture(data, fw, fh, THREE.RGBAFormat, THREE.FloatType); tex.minFilter = tex.magFilter = THREE.LinearFilter; tex.needsUpdate = true;

  // ground and cliffs, in tiles
  const near = paintGround(stage.renderer, tex).map(map => { map.colorSpace = THREE.NoColorSpace; const m = new THREE.MeshLambertMaterial({ map }); m.onBeforeCompile = k => { k.fragmentShader = k.fragmentShader.replace('#include <map_fragment>', 'diffuseColor.rgb *= pow(texture2D(map, vMapUv).rgb, vec3(2.2));'); }; return m; }), far = new THREE.MeshLambertMaterial({ color: C(PAINT.floor1).multiplyScalar(0.8) });
  const gx = i => X0 + (X1 - X0) * i / GX, gz = j => Z0 + (Z1 - Z0) * j / GZ, H = new Float32Array((GX + 1) * (GZ + 1)); for (let j = 0; j <= GZ; j++) for (let i = 0; i <= GX; i++) H[j * (GX + 1) + i] = heightAt(gx(i), gz(j));
  const h = (i, j) => H[clamp(j, 0, GZ) * (GX + 1) + clamp(i, 0, GX)], sheetAt = (i, j) => { const z = (gz(j) + gz(j + 1)) / 2; return gx(i) < PX ? -1 : SHEETS.findIndex(s => z >= s[0] && z < s[1] && gx(i + 1) <= PX + s[2]); };
  for (let tj = 0; tj < GZ; tj += 50) for (let ti = 0; ti < GX; ti += 40) for (let n = -1; n < SHEETS.length; n++) {
    const [z0, z1, w] = SHEETS[n] ?? [0, 1, 1]; if (n >= 0 && (gz(tj) > z1 || gz(Math.min(GZ, tj + 50)) < z0)) continue;
    const pos = [], nor = [], uv = [], idx = [], known = new Map(), at = (i, j) => { const k = j * 1000 + i; if (!known.has(k)) { known.set(k, pos.length / 3); pos.push(gx(i), h(i, j), gz(j)); const n = V(h(i - 1, j) - h(i + 1, j), 2 * (X1 - X0) / GX, h(i, j - 1) - h(i, j + 1)).normalize(); nor.push(n.x, n.y, n.z); uv.push((gx(i) - PX + LAP) / (w + 2 * LAP), (gz(j) - z0 + LAP) / (z1 - z0 + 2 * LAP)); } return known.get(k); };
    for (let j = tj; j < Math.min(GZ, tj + 50); j++) for (let i = ti; i < Math.min(GX, ti + 40); i++) if (sheetAt(i, j) === n) { const a = at(i, j), b = at(i + 1, j), c = at(i, j + 1), d = at(i + 1, j + 1); idx.push(a, c, b, c, d, b); }
    if (!idx.length) continue; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); const m = new THREE.Mesh(g, near[n] ?? far); m.receiveShadow = true; root.add(m);
 }

  // everything that repeats is drawn as copies, grouped in tiles so that whatever is off screen costs nothing
  const hard = new THREE.MeshLambertMaterial({ vertexColors: true, flatShading: true }), leafy = plantMaterial(shared, 0.022, false), grassy = plantMaterial(shared, 0.09, false), brushy = plantMaterial(shared, 0.075, true), stiff = new THREE.MeshLambertMaterial({ vertexColors: true });
  const put = (parts, list, { tint = 0.12 } = {}) => { const tiles = new Map(); for (const q of list) { const k = `${Math.floor(q.elements[12] / TILE)},${Math.floor(q.elements[14] / TILE)}`; if (!tiles.has(k)) tiles.set(k, []); tiles.get(k).push([q, 1 + R(-tint, tint), R(0.97, 1.03)]); }
    const col = new THREE.Color(); for (const own of tiles.values()) for (const [geo, mat, cast] of parts) { const m = new THREE.InstancedMesh(geo, mat, own.length); own.forEach(([q, b, warm], i) => { m.setMatrixAt(i, q); m.setColorAt(i, col.setRGB(b * warm, b, b / warm)); }); m.castShadow = cast; m.receiveShadow = true; m.computeBoundingSphere(); m.boundingSphere.radius += 60; root.add(m); } };
  const spots = (step, test, [ax, az, bx, bz] = [PX, PZ, PX + PW, PZ + PH]) => { const out = []; for (let z = az; z < bz; z += step) for (let x = ax; x < bx; x += step) { const px = x + R(-0.45, 0.45) * step, pz = z + R(-0.45, 0.45) * step, f = field(px, pz); if (test(f, px, pz)) out.push([px, pz, f]); } return out; };
  const clear = (x, z, r) => map.obstacles.every(o => Math.hypot(o.x - x, o.z - z) > o.r + r), stream = (x, z) => Math.abs(x - FALL.x) < 185 && z < FALL.z + 60 && z > FALL.z - 390;
  seed = 11; const rocks = [[], [], []], stoneAt = (x, y, z, s, k = 1, tilt = 0) => rocks[Math.floor(rnd() * 3)].push(M(x, y, z, s, s * k, s, R(0, 6), R(-tilt, tilt), R(-tilt, tilt)));
  for (const [x, z, f] of spots(62, (f, x, z) => f.wall > -4 && f.wall < 88 && !stream(x, z))) { const s = R(48, 96); stoneAt(x, heightAt(x, z, f.wall) * 0.55 + 6, z, s, R(0.9, 1.45), 0.15); }
  for (const [x, z] of spots(170, (f, x, z) => f.wall > -150 && f.wall < -15 && f.brush > 30 && f.lane > 60 && f.river > 60 && clear(x, z, 40) && rnd() < 0.32)) { const s = R(11, 24); stoneAt(x, s * 0.2, z, s, 0.8); }
  for (const [x, z] of spots(110, f => Math.abs(f.river) < 45 && f.wall < -20 && rnd() < 0.42)) { const s = R(11, 24); stoneAt(x, s * 0.05, z, s, 0.6); }
  for (const [dx, dz, y, s] of [[-165, 10, 120, 105], [170, 5, 125, 110], [-190, 30, 40, 90], [195, 28, 45, 95], [-150, -70, 175, 70], [155, -80, 178, 74], [-60, 46, 0, 34], [40, 58, 0, 42], [110, 40, 0, 36]]) stoneAt(FALL.x + dx, y, FALL.z + dz, s, 1.1, 0.1);
  rocks.forEach((l, i) => put([[rock(i + 1), hard, true]], l));
  // Plants in the forest. The camera looks up-screen at 56 degrees, so something `top` high hides the ground for 0.67 x top behind it:
  // each spot gets the biggest plant that hides no open ground, and the forest steps down toward the clearings by itself.
  const SIGHT = 0.675, seen = (x, z, top, r) => { const far = top * SIGHT + r * 0.8 + 5; for (let d = 0; d < far + 60; d += 60) for (const e of [-0.75, 0, 0.75]) if (field(x + e * r, z - Math.min(d, Math.max(0, far))).wall < 0) return false; return true; };
  const trees = [[], []], low = [], bush = (x, z, k) => { const y = heightAt(x, z) - 12; if (seen(x, z, y + 75 * k, 60 * k)) low.push(M(x, y, z, k, k, k, R(0, 6.28))); };
  for (const [x, z, f] of spots(212, (f, x, z) => f.wall > 88 && !stream(x, z), [X0 + 80, Z0 + 80, X1 - 80, Z1 - 80])) {
    const y = heightAt(x, z, f.wall) - 8, k = noise(x / 520 + 30, z / 520 + 30) + R(-0.12, 0.12) > 0.56 ? 1 : 0, s = [R(1, 1.32), 0.82, 0.62, 0.46].find(q => seen(x, z, y + TREES[k].h * 1.12 * q, 185 * q));
    if (s) trees[k].push(M(x, y, z, s, s * R(0.92, 1.08), s, R(0, 6.28))); if (!s || s < 0.8) for (let i = 0; i < (s ? 3 : 6); i++) bush(x + R(-125, 125), z + R(-125, 125), R(0.6, 1.5));
  }
  for (const [x, z] of spots(118, (f, x, z) => f.wall > 52 && f.wall < 125 && !stream(x, z) && rnd() < 0.8)) bush(x, z, R(0.7, 1.15));
  for (const s of [-1, 1]) for (let i = 0; i < 9; i++) bush(FALL.x + s * R(168, 215), FALL.z - 60 - i * 44, R(0.8, 1.3));
  TREES.forEach((t, i) => { const [core, leaves] = tree(t, i + 1); put([[core, stiff, true], [leaves, leafy, false]], trees[i], { tint: 0.16 }); });
  const [bc, bl] = tree({ ...TREES[0], h: 62, w: 0.5, size: 0.85 }, 5, 30); put([[bc, stiff, true], [bl, leafy, false]], low, { tint: 0.16 });
  seed = 77; const meadow = f => f.lane > -15 && f.wall < -18 && f.river > 35 && f.brush > 0;
  put([[tuft(34, 9, 22, 0x2f5a2c, 0x86b850, 3.4), grassy, false]], spots(50, (f, x, z) => meadow(f) && clear(x, z, 0) && noise(x / 120 + 3, z / 120) + R(-0.2, 0.2) > 0.42).map(([x, z]) => M(x, 0, z, R(0.7, 1.2), R(0.7, 1.25), R(0.7, 1.2), R(0, 6))));
  put([[tuft(26, 14, 24, 0x2c5a2c, 0xf3a9c0, 3), grassy, false]], spots(70, (f, x, z) => meadow(f) && f.lane > 30 && clear(x, z, 0) && noise(x / 190 + 80, z / 190 + 80) > 0.62).map(([x, z]) => M(x, 0, z, 1, R(0.7, 1.1), 1, R(0, 6))));
  put([[tuft(128, 16, 32, 0x24502c, 0x8fcb55, 7), brushy, true]], spots(33, f => f.brush < -4 && f.wall < 10).map(([x, z]) => M(x, 0, z, 1, R(0.8, 1.12), 1, R(0, 6))), { tint: 0.1 });

  // ruins
  seed = 29; for (const kind of ['tall', 'stump']) put([[column(kind).geometry(), hard, true]], map.props.filter(p => p.kind === kind).map(p => M(p.x, 0, p.z, 1, 1, 1, p.yaw)), { tint: 0.05 });
  put([[new Shape().add(flute(34, 88, 1), stone, M(0, 28, 0, 1, 1, 1, 0, 0, 1.5708)).geometry(), hard, true]], [[-610, 140, 0.5], [560, 960, 2.2], [-570, -1520, 1.2], [640, -660, 0.3], [600, 2140, 1.9], [-560, 1610, 2.6], [1130, 1175, 0.4], [-590, 3270, 0.7], [560, 3030, 2.1], [590, -3270, 1.4], [-560, -2960, 0.2], [-560, 4290, 1.1], [560, -4290, 2.4], [-520, 6190, 0.6], [520, -6190, 1.7]].map(([x, z, y]) => M(x, 0, z, 1, 1, 1, y)));
  const arch = new Shape(), A = map.arch; for (const s of [-1, 1]) arch.add(new THREE.BoxGeometry(88, 24, 88), stone, M(s * A.half, 12, 0)).add(flute(36, 210, 0.9), stone, M(s * A.half, 128, 0)).add(new THREE.BoxGeometry(92, 20, 80), stone, M(s * A.half, 242, 0)); for (let i = 0; i < 9; i++) { const q = Math.PI * (i + 0.5) / 9; if (i === 6) continue; arch.add(block(66, 64, 62, 5), stone, M(Math.cos(q) * A.half, 250 + Math.sin(q) * 130, 0, 1, 1, 1, 0, 0, q - 1.5708)); }
  const one = (geo, mat, x, y, z, yaw = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.rotation.y = yaw; m.castShadow = m.receiveShadow = !mat.isMeshBasicMaterial; root.add(m); return m; }; one(arch.geometry(), hard, A.x, 0, A.z, A.yaw);
  // towers: the crystal stays below the brightness that sets off the spell glow, its shine is a soft picture instead
  const towers = []; for (const t of map.towers) { const tint = t.team === 'ally' ? 0x38c8ff : 0xff4a3c, big = t.kind === 'crystal', body = big ? shrine(tint) : tower(tint), Y = big ? 285 : 565, GEM = big ? [78, 165] : [42, 82], BIT = big ? 1.7 : 1, AURA = big ? 640 : 380, mood = { stand: 1, heat: 0 }; one(body.base, hard, t.x, 0, t.z); const top = one(body.top, hard, t.x, 0, t.z), ruin = one(body.ruin, hard, t.x, 0, t.z); ruin.visible = false; const mat = new THREE.MeshBasicMaterial({ vertexColors: true }), facets = [0, 1, 2, 3, 4, 5].reduce((g, i) => { const a = i * 1.0472, P = (q, y, r) => V(Math.cos(q) * r, y, Math.sin(q) * r), A = P(a, 0.22, 1), B = P(a + 1.0472, 0.22, 1), top = C(tint).lerp(C(0xffffff), [0.55, 0.2, 0.4, 0.1, 0.5, 0.25][i]), low = C(tint).multiplyScalar([0.75, 0.45, 0.62, 0.4, 0.7, 0.5][i]), tip = top.clone().lerp(C(0xffffff), 0.45); g.tri(A, V(0, 1, 0), B, top, tip, top); g.tri(A, B, V(0, -1, 0), low, low, C(tint)); return g; }, new Shape()).geometry(), gem = one(facets, mat, t.x, Y, t.z); gem.scale.set(GEM[0], GEM[1], GEM[0]);
    const bits = [0, 1, 2].map(() => { const b = one(facets, mat, t.x, 0, t.z); b.scale.set(9 * BIT, 17 * BIT, 9 * BIT); return b; }), shine = new THREE.Sprite(new THREE.SpriteMaterial({ map: halo(), color: C(tint), blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.45 })); shine.position.set(t.x, Y, t.z + 20); shine.scale.setScalar(AURA); root.add(shine);
    // stand 1 = whole, 0 = fallen; heat = the crystal flares up when it shoots
    towers.push({ spot: t, team: t.team, show(stand, heat, shaking = false, lit = stand >= 1) { Object.assign(mood, { stand, heat }); top.visible = stand > 0.02; ruin.visible = stand < 0.999; const d = 1 - stand, j = shaking && d > 0 ? 7 : 0; top.position.set(t.x + (Math.random() - 0.5) * j, -690 * d, t.z + (Math.random() - 0.5) * j); top.rotation.set(0.12 * d, 0, -0.2 * d); for (const o of [gem, shine, ...bits]) o.visible = lit && stand > 0.6; } });
    tick.push(s => { const y = Y + Math.sin(s * 1.1) * 8 * BIT - 690 * (1 - mood.stand), hot = mood.heat; gem.position.y = y; shine.position.y = y; gem.scale.set(GEM[0] + 9 * hot, GEM[1] + 14 * hot, GEM[0] + 9 * hot); shine.scale.setScalar(AURA + 190 * hot); gem.rotation.y = s * 0.6; shine.material.opacity = 0.42 + 0.08 * Math.sin(s * 2.1) + 0.35 * hot; bits.forEach((b, i) => { const q = s * 0.9 + i * 2.094; b.position.set(t.x + Math.cos(q) * 84 * BIT, y + Math.sin(s * 1.6 + i * 2) * 18 * BIT, t.z + Math.sin(q) * 84 * BIT); b.rotation.y = -q; }); }); }

  // water: the pool, the fall that feeds it, and the stream above
  const wet = { uField: { value: tex }, uAt: { value: new THREE.Vector2(PX, PZ) }, uSize: { value: new THREE.Vector2(PW, PH) }, t: { value: 0 }, a: { value: C(0x3fb8b0) }, b: { value: C(0x17707e) }, c: { value: C(0xffffff) }, fall: { value: new THREE.Vector2(FALL.x, FALL.z) } }; tick.push(s => wet.t.value = s);
  const END = '\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}', water = (geo, frag, order = 0) => { const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: wet, vertexShader: 'varying vec2 p, vUv; void main(){p=position.xz;vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `precision highp float; varying vec2 p, vUv; uniform sampler2D uField; uniform vec2 uAt,uSize,fall; uniform float t; uniform vec3 a,b,c;\n#define OCT 3\n${NOISE}\n${frag}${END}` })); m.renderOrder = order; root.add(m); };
  water(new THREE.PlaneGeometry(1500, 1350).rotateX(-Math.PI / 2).translate(900, 3, -340), `void main(){float d=texture2D(uField,(p-uAt)/uSize).z;if(d>4.)discard;vec2 q=p+vec2(t*30.,-t*22.);float w=fb(q/70.+fb(p/110.-t*.08)*1.6),l=smoothstep(.05,.0,abs(w-.45))*.3+smoothstep(.028,.0,abs(fb(q/38.+7.)-.46))*.1,dp=smoothstep(0.,-190.,d);vec3 k=mix(a,b,dp)+c*l*(.3+.25*dp);
    float foam=smoothstep(-34.,-4.,d+ns(p/16.+t*.5)*22.-8.)*smoothstep(.35,.6,ns(p/22.-t*.3)+.15)*step(fall.y+70.,p.y);vec2 e=(p-fall)*vec2(.62,1.);float r=length(e),spl=smoothstep(150.,30.,r+ns(p/20.+vec2(0.,-t*3.))*70.)+.5*smoothstep(.75,1.,sin(r*.09-t*5.))*smoothstep(330.,90.,r);k=mix(k,c,clamp(foam*.55+spl*.85,0.,1.));gl_FragColor=vec4(k,clamp(mix(.35,.8,dp)*smoothstep(4.,-10.,d)+foam*.3+spl*.6,0.,1.));`);
  const sheet = new THREE.PlaneGeometry(FALL.w, 1, 12, 14), sp = sheet.attributes.position, line = [[-420, 4], [-60, 2], [-18, -4], [6, -28], [18, -80], [24, -FALL.h + 2]]; for (let i = 0; i < sp.count; i++) { const v = 1 - sheet.attributes.uv.getY(i), u = sp.getX(i), f = v * 5, k = Math.min(4, Math.floor(f)), g = f - k, q = u / FALL.w * 2; sp.setXYZ(i, FALL.x + u * (1 + v * 0.12), FALL.h + mix(line[k][1], line[k + 1][1], g), FALL.z + mix(line[k][0], line[k + 1][0], g) + (1 - q * q) * 14 * v); }
  water(sheet, `void main(){float v=1.-vUv.y,x=vUv.x*${FALL.w}.,s=t*(v<.4?.9:2.6),n=ns(vec2(x/11.,v*7.-s*1.6))*.6+ns(vec2(x/5.,v*13.-s*2.6))*.4,f=smoothstep(.45,.75,n+.18*smoothstep(.45,1.,v));vec3 k=mix(mix(a,b,.45),c,f*(v<.4?.35:.9));k=mix(k,c,smoothstep(.86,1.,v)*.7);float e=smoothstep(0.,.07,min(vUv.x,1.-vUv.x)+(n-.5)*.05);gl_FragColor=vec4(k,e*smoothstep(0.,.1,v)*.94);`, 1);

  // drifting pollen, lit by the sun
  { seed = 5; const n = 460, p = new Float32Array(n * 3), base = Array.from({ length: n }, () => [R(-900, 1500), R(30, 320), R(-6500, 6500), R(0, 6)]), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); const m = new THREE.Points(g, new THREE.PointsMaterial({ size: 13, color: 0xfff3b0, transparent: true, depthWrite: false, map: halo(), blending: THREE.AdditiveBlending })); m.frustumCulled = false; root.add(m); tick.push(s => { base.forEach(([x, y, z, o], i) => { p[i * 3] = x + Math.sin(s * 0.3 + o) * 60; p[i * 3 + 1] = y + Math.sin(s * 0.5 + o * 2) * 30; p[i * 3 + 2] = z + Math.cos(s * 0.23 + o) * 60; }); g.attributes.position.needsUpdate = true; }); }

  const { hemi, sun } = stage; hemi.color.set(SKY[0]); hemi.groundColor.set(SKY[1]); hemi.intensity = SKY[2]; sun.color.copy(SUN[0]); sun.intensity = SUN[1]; stage.scene.background = C(BACK);
  let time = 0; return { root, heightAt, towers, update(dt, units) { time += dt; shared.uWind.value = time; for (const f of tick) f(time); shared.uFeet.value.forEach((v, i) => { const u = units?.[i]; v.set(u?.pos.x ?? 0, u?.pos.z ?? 0, u?.alive ? clamp(1 - ((u.hover ?? 0) + u.height) / 220) : 0, 0); }); } };
}
