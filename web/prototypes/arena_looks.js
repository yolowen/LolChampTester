// arena_looks.js - three looks for the lane, to choose from. Not part of the game: nothing in src/ imports it.
// One layout (`field`) feeds everything: ground paint, cliffs, plants, water. Units as in the game: 100 = 1 m, up-screen is -z.
import * as THREE from 'three';

let seed = 1; const rnd = () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }, R = (a, b) => a + rnd() * (b - a);
const C = h => new THREE.Color(h), V = (x, y, z) => new THREE.Vector3(x, y, z), clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); }, mix = (a, b, t) => a + (b - a) * t;
const hash = (x, y, z = 0) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(z | 0, 2147483647 ^ 0x5bd1e995) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const noise = (x, y, z = 0) => { const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), f = t => t * t * (3 - 2 * t), u = f(x - X), v = f(y - Y), w = f(z - Z), q = k => mix(mix(hash(X, Y, k), hash(X + 1, Y, k), u), mix(hash(X, Y + 1, k), hash(X + 1, Y + 1, k), u), v); return z === 0 ? q(0) : mix(q(Z), q(Z + 1), w); };
const fbm = (x, y) => (noise(x, y) * 4 + noise(x * 2.1 + 9, y * 2.1) * 2 + noise(x * 4.3, y * 4.3 + 5)) / 7;

/* ---------- layout ---------- */
export const W = 4400, L = 5600;
const seg = (x, z, ax, az, bx, bz) => { const dx = bx - ax, dz = bz - az, t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)); return [Math.hypot(x - ax - dx * t, z - az - dz * t), t]; };
const RIVER = [[330, 10, 90], [620, -90, 230], [1000, -260, 300], [1500, -620, 330], [2500, -1300, 360]];
const river = (x, z) => { let d = 1e9; for (let i = 1; i < RIVER.length; i++) { const [a, b] = [RIVER[i - 1], RIVER[i]], [q, t] = seg(x, z, a[0], a[1], b[0], b[1]); d = Math.min(d, q - mix(a[2], b[2], t)); } return d; };
export const BRUSH = [[-690, 760, 150, 330], [-700, -640, 140, 300], [690, 560, 150, 190], [660, -1080, 150, 280]];
/** Distances in units, below 0 = inside: lane path, wall (above 0 = inside the wall), river, brush. */
export const field = (x, z) => {
  const n = (fbm(x / 260, z / 260) - 0.5) * 2, n2 = (noise(x / 70 + 40, z / 70) - 0.5) * 2, r = river(x, z) + n * 70 + n2 * 14, mid = Math.sin(z / 900) * 60;
  const open = Math.min(Math.abs(x) - 860, r - 90, seg(x, z, 800, 1420, 2400, 900)[0] - 210) + n * 110 + n2 * 22;
  let b = 1e9; for (const [bx, bz, rx, rz] of BRUSH) b = Math.min(b, (Math.hypot((x - bx) / rx, (z - bz) / rz) - 1) * Math.min(rx, rz));
  return { lane: Math.abs(x - mid) - 400 + n * 90 + n2 * 26, wall: open, river: r, brush: b + n2 * 26 };
};
export const heightAt = (x, z, w = field(x, z).wall) => w <= 0 ? 0 : smooth(0, 75, w) * 150 + smooth(40, 400, w) * 90 * fbm(x / 300 + 7, z / 300);

/* ---------- ground: painted once by the graphics card, then used as a plain picture ---------- */
const N_GLSL = `float h1(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);} vec2 h2(vec2 p){return vec2(h1(p),h1(p+71.7));}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){float s=0.,a=.5;for(int i=0;i<5;i++){s+=a*ns(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
vec4 vor(vec2 p){vec2 i=floor(p),f=fract(p),id=vec2(0);float a=9.,b=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y),o=h2(i+g)*.8+.1;float d=length(g+o-f);if(d<a){b=a;a=d;id=i+g;}else b=min(b,d);}return vec4(a,b-a,id);}`;
const GROUND = `precision highp float; varying vec2 vUv; uniform sampler2D uField; uniform vec2 uSize; uniform vec3 path1,path2,stone1,stone2,grass1,grass2,grass3,rock1,rock2,bed,shore,flower1,flower2,floor1; uniform float paved,stoneScale,flowers,litter; uniform vec3 litter1;
${N_GLSL}
vec4 F(vec2 p){return texture2D(uField,p/uSize+.5);}
vec4 st(vec2 p){vec2 q=p+(vec2(fb(p/90.),fb(p/90.+9.))-.5)*50.;return vor(q/stoneScale);}
float stones(vec2 p,vec4 f,out vec2 id){vec4 v=st(p);id=v.zw;float keep=step(h1(id*3.7),paved*(1.-smoothstep(-260.,40.,f.x))+.05*step(f.x,30.)+.55*step(abs(f.z+30.),45.));return smoothstep(.05,.2,v.y)*keep;}
float hgt(vec2 p,vec4 f){vec2 id;float s=stones(p,f,id),lane=smoothstep(20.,-30.,f.x);float g=fb(vec2(p.x/9.,p.y/30.)+fb(p/120.)*3.)*.8+fb(p/60.)*.6;float d=fb(p/38.)*.45+fb(p/9.)*.16;return mix(g+.35,d,lane)+s*(.42+.2*h1(id)+.1*fb(p/16.))*step(f.y,20.);}
void main(){vec2 p=(vUv-.5)*uSize;vec4 f=F(p);vec2 id;float s=stones(p,f,id);
 float lane=smoothstep(20.,-30.,f.x+(fb(p/22.)-.5)*70.);float big=fb(p/420.),med=fb(p/110.+4.),fine=fb(p/14.);
 vec3 g=mix(grass1,grass2,smoothstep(.3,.7,med));g=mix(g,grass3,smoothstep(.52,.72,big)*.7);g*=.8+.4*fb(vec2(p.x/7.,p.y/26.)+med*4.);
 vec3 d=mix(path1,path2,smoothstep(.28,.72,fb(p/150.+2.)));d*=.86+.28*fine;d=mix(d,path1*.72,smoothstep(-150.,10.,f.x)*.45);
 vec4 pb=vor(p/26.);float peb=step(.93,h1(pb.zw))*smoothstep(.3,.18,pb.x)*step(.45,fb(p/130.+50.));d=mix(d,mix(stone1,stone2,h1(pb.zw+3.)),peb*.7);
 vec3 c=mix(g,d,lane);
 vec3 sc=mix(stone1,stone2,h1(id+1.3))*(.84+.32*fb(p/18.));sc=mix(sc,grass1,smoothstep(.55,.75,fb(p/34.+6.))*.5);c=mix(c*(1.-.35*step(.01,s)*(1.-s)),sc,s);
 vec4 fl=vor(p/34.);float fk=step(1.-flowers*smoothstep(.45,.7,fb(p/200.+20.)),h1(fl.zw+8.))*smoothstep(.2,.12,fl.x)*(1.-lane)*step(f.z,1e4)*step(20.,f.z);c=mix(c,mix(flower1,flower2,step(.5,h1(fl.zw+2.))),fk);
 vec4 lf=vor(p/20.+7.);c=mix(c,mix(litter1,litter1*.6,h1(lf.zw+5.)),step(1.-litter*smoothstep(.35,.65,fb(p/170.+31.)),h1(lf.zw+4.))*smoothstep(.36,.26,lf.x));
 float e=2.5;float h0=hgt(p,f);vec2 gr=vec2(hgt(p+vec2(e,0),F(p+vec2(e,0)))-h0,hgt(p+vec2(0,e),F(p+vec2(0,e)))-h0);c*=clamp(1.+dot(gr,vec2(.87,.49))*2.1,.5,1.6);
 float wet=smoothstep(70.,0.,f.z);c=mix(c,shore*(.8+.4*fine),wet*.75*(1.-s*.6));float dp=smoothstep(0.,-130.,f.z);c=mix(c,mix(bed*1.35,bed*.75,dp)*(.75+.5*med+.25*s),smoothstep(6.,-24.,f.z));
 c*=1.-.45*smoothstep(-110.,0.,f.y)*step(f.y,0.);
 vec3 rk=mix(rock1,rock2,fb(vec2(p.x/40.,p.y/40.)))*(.7+.6*fb(p/12.));c=mix(c,rk,smoothstep(-4.,8.,f.y));c=mix(c,floor1*(.7+.6*med),smoothstep(60.,95.,f.y));c*=1.-.35*smoothstep(150.,900.,f.y);
 c*=1.-.4*smoothstep(20.,-40.,f.w);gl_FragColor=vec4(c,1.);}`;
function bakeGround(renderer, tex, look) {
  const target = new THREE.WebGLRenderTarget(3300, 4200, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, depthBuffer: false, anisotropy: 8 });
  const u = { uField: { value: tex }, uSize: { value: new THREE.Vector2(W, L) }, paved: { value: 0.3 }, stoneScale: { value: 110 }, flowers: { value: 0.2 }, litter: { value: 0 }, litter1: { value: C(0) } }; for (const [k, v] of Object.entries(look.ground)) u[k] = { value: typeof v === 'number' && /^(paved|stoneScale|flowers|litter)$/.test(k) ? v : C(v) };
  const s = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); s.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, vertexShader: 'varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: GROUND, depthTest: false, toneMapped: false }))); s.children[0].frustumCulled = false;
  renderer.setRenderTarget(target); renderer.render(s, cam); renderer.setRenderTarget(null); return target.texture;
}
function fieldTexture() {   // rows run along +z, so uv (x / W + 0.5, z / L + 0.5) finds a place
  const w = 440, h = 560, d = new Float32Array(w * h * 4); for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) { const f = field(((i + 0.5) / w - 0.5) * W, ((j + 0.5) / h - 0.5) * L); d.set([f.lane, f.wall, f.river, f.brush], (j * w + i) * 4); }
  const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.FloatType); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}
function terrain(map) {
  const nx = 220, nz = 280, pos = [], uv = [], idx = []; for (let j = 0; j <= nz; j++) for (let i = 0; i <= nx; i++) { const x = (i / nx - 0.5) * W, z = (j / nz - 0.5) * L; pos.push(x, heightAt(x, z), z); uv.push(i / nx, j / nz); }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + nx + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map, roughness: 1 })); m.receiveShadow = m.castShadow = true; return m;
}

/* ---------- shapes: all merged into one geometry with colours in the corners ---------- */
class Shape {
  constructor() { this.p = []; this.n = []; this.c = []; }
  tri(a, b, c, ca, cb = ca, cc = ca, na, nb = na, nc = na) { if (!na) na = nb = nc = V(0, 0, 0).subVectors(b, a).cross(V(0, 0, 0).subVectors(c, a)).normalize(); for (const [v, n, k] of [[a, na, ca], [b, nb, cb], [c, nc, cc]]) { this.p.push(v.x, v.y, v.z); this.n.push(n.x, n.y, n.z); this.c.push(k.r, k.g, k.b); } }
  /** Add a three.js shape; `color(position, normal)` paints it. */
  add(g, color, matrix) { if (matrix) g.applyMatrix4(matrix); g = g.index ? g.toNonIndexed() : g; g.computeVertexNormals(); const p = g.attributes.position, n = g.attributes.normal; for (let i = 0; i < p.count; i++) { const v = V(p.getX(i), p.getY(i), p.getZ(i)), m = V(n.getX(i), n.getY(i), n.getZ(i)), k = typeof color === 'function' ? color(v, m) : color; this.p.push(v.x, v.y, v.z); this.n.push(m.x, m.y, m.z); this.c.push(k.r, k.g, k.b); } return this; }
  /** A branch, horn or trunk: a tapering tube through points. */
  sweep(pts, radii, color, sides = 7) { const curve = new THREE.CatmullRomCurve3(pts), N = 12, rings = []; for (let i = 0; i <= N; i++) { const t = i / N, c = curve.getPoint(t), d = curve.getTangent(t), a = V(0, 0, 0).crossVectors(d, Math.abs(d.y) > 0.9 ? V(1, 0, 0) : V(0, 1, 0)).normalize(), b = V(0, 0, 0).crossVectors(d, a), f = t * (radii.length - 1), k = Math.min(radii.length - 2, Math.floor(f)), r = mix(radii[k], radii[k + 1], f - k); rings.push(Array.from({ length: sides }, (_, s) => { const q = s / sides * Math.PI * 2; return c.clone().addScaledVector(a, Math.cos(q) * r).addScaledVector(b, Math.sin(q) * r); })); }
    for (let i = 0; i < N; i++) for (let s = 0; s < sides; s++) { const [a, b, c, d] = [rings[i][s], rings[i][(s + 1) % sides], rings[i + 1][s], rings[i + 1][(s + 1) % sides]], k = v => typeof color === 'function' ? color(v) : color; this.tri(a, c, b, k(a), k(c), k(b)); this.tri(b, c, d, k(b), k(c), k(d)); } return this; }
  geometry() { const g = new THREE.BufferGeometry(); for (const [k, a] of [['position', this.p], ['normal', this.n], ['color', this.c]]) g.setAttribute(k, new THREE.Float32BufferAttribute(a, 3)); return g; }
}
const M = (x, y, z, sx = 1, sy = sx, sz = sx, ry = 0, rx = 0, rz = 0) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), V(sx, sy, sz)), lerpC = (a, b, t) => a.clone().lerp(b, clamp(t));
const rockShape = (look, s, tall = 1) => { const g = new THREE.IcosahedronGeometry(1, 2), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = V(p.getX(i), p.getY(i), p.getZ(i)), k = 0.72 + 0.5 * noise(v.x * 1.5 + s * 7 + 20, v.y * 1.5 + 20, v.z * 1.5 + 20 + s); v.multiplyScalar(k); v.x = clamp(v.x, -0.78, 0.8); v.z = clamp(v.z, -0.8, 0.76); v.y = Math.min(v.y, 0.74) * tall; p.setXYZ(i, v.x, v.y, v.z); }
  const a = C(look.rock[0]), b = C(look.rock[1]), top = C(look.rock[2]); return new Shape().add(g, (v, n) => lerpC(lerpC(a, b, v.y / tall * 0.6 + 0.45 + 0.2 * noise(v.x * 4 + 9, v.z * 4 + 9)), top, (n.y - 0.55) * 2.2)).geometry(); };
/** A tree crown: lumps covered in leaf shapes, dark inside and below, light on top. */
const treeShape = (look, kind, s) => { seed = 100 + s * 31; const t = new Shape(), cols = kind.leaf.map(C), bark = C(kind.bark[0]), bark2 = C(kind.bark[1]), H = kind.h; t.sweep([V(0, -30, 0), V(R(-12, 12), H * 0.35, R(-12, 12)), V(R(-20, 20), H * 0.8, R(-20, 20))], [26 * kind.w, 17 * kind.w, 7 * kind.w], v => lerpC(bark, bark2, noise(v.x / 9 + 50, v.y / 16 + 50)));
  const lumps = kind.cone ? Array.from({ length: 6 }, (_, i) => [0, H * (0.24 + i * 0.145), 0, 150 * kind.w * (1 - i * 0.155), 48]) : [[0, H * 0.92, 0, 105, 80], ...Array.from({ length: 5 }, (_, i) => { const a = i / 5 * 6.28 + R(-0.4, 0.4); return [Math.cos(a) * 92, H * R(0.66, 0.84), Math.sin(a) * 92, R(72, 96), R(52, 70)]; })].map(l => [l[0] * kind.w, l[1], l[2] * kind.w, l[3] * kind.w, l[4] * kind.w]);
  const lo = H * 0.45, hi = H * 1.1; for (const [x, y, z, r, ry] of lumps) { const g = new THREE.IcosahedronGeometry(0.84, 2); t.add(g, (v) => lerpC(cols[0], cols[1], (v.y - lo) / (hi - lo) * 0.8), M(x, y, z, r, ry, r)); const n = kind.leaves;
    for (let i = 0; i < n; i++) { const u = 1 - 1.25 * rnd() ** 1.25, a = R(0, 6.283), q = Math.sqrt(1 - u * u), o = V(Math.cos(a) * q, u, Math.sin(a) * q), c = V(x + o.x * r, y + o.y * ry, z + o.z * r), side = V(-Math.sin(a), R(-0.3, 0.3), Math.cos(a)).normalize(), out = o.clone().add(V(0, kind.cone ? -0.75 : -0.35, 0)).normalize(), l = R(20, 34) * kind.size, w = l * 0.42, hN = o.clone().add(V(0, 0.35, 0)).normalize(), k = (c.y - lo) / (hi - lo) + (o.y - 0.2) * 0.35 + R(-0.18, 0.18), col = k < 0.55 ? lerpC(cols[0], cols[1], k / 0.55) : lerpC(cols[1], cols[2], (k - 0.55) / 0.5), dark = col.clone().multiplyScalar(0.72);
      const b = c.clone().addScaledVector(out, -l * 0.3), tip = c.clone().addScaledVector(out, l), l1 = c.clone().addScaledVector(side, w).addScaledVector(out, l * 0.25), l2 = c.clone().addScaledVector(side, -w).addScaledVector(out, l * 0.25); t.tri(b, l1, tip, dark, col, col, hN); t.tri(b, tip, l2, dark, col, dark, hN); } } return t.geometry(); };
const grassShape = (h, n, spread, a, b, wide = 5) => { const t = new Shape(), lo = C(a), hi = C(b); for (let i = 0; i < n; i++) { const q = R(0, 6.28), d = Math.sqrt(rnd()) * spread, x = Math.cos(q) * d, z = Math.sin(q) * d, lean = R(0.15, 0.55), H = h * R(0.65, 1.1), f = R(0, 3.14), ux = Math.cos(f) * wide, uz = Math.sin(f) * wide, k = R(0, 0.35), up = V(0, 1, 0), m = V(x + Math.cos(q) * H * lean * 0.35, H * 0.58, z + Math.sin(q) * H * lean * 0.35), tip = V(x + Math.cos(q) * H * lean, H, z + Math.sin(q) * H * lean), mid = lerpC(lo, hi, 0.5 + k), top = lerpC(lo, hi, 0.85 + k); const A = V(x - ux, 0, z - uz), B = V(x + ux, 0, z + uz), D = V(m.x - ux * 0.8, m.y, m.z - uz * 0.8), E = V(m.x + ux * 0.8, m.y, m.z + uz * 0.8); t.tri(A, B, E, lo, lo, mid, up); t.tri(A, E, D, lo, mid, mid, up); t.tri(D, E, tip, mid, mid, top, up); } return t.geometry(); };

/* ---------- the three looks ---------- */
export const LOOKS = {
  moon: { name: 'Moonlit Mothwood', sky: 0x0a1226, hemi: [0xc4d2f2, 0x4a4a68, 1.75], sun: [0xe2eaff, 3.3], motes: [0x8ff7e0, 0xd9a8ff], glows: 1.7,
    ground: { path1: 0x34364c, path2: 0x474a62, stone1: 0x565b74, stone2: 0x6f748c, grass1: 0x17303a, grass2: 0x21464e, grass3: 0x2f3054, rock1: 0x2b2e44, rock2: 0x41455e, floor1: 0x0e1c28, bed: 0x1c4a66, shore: 0x323a5c, flower1: 0xb7c4ff, flower2: 0xd79bf0, paved: 0.42, stoneScale: 120, flowers: 0.35 },
    rock: [0x262a40, 0x4c5270, 0x26505a], water: [0x1b6f8e, 0x0c2f58, 0xa8e6ff], grass: [0x142a34, 0x3a6f70], brush: [0x12303a, 0x4f9c90],
    trees: [{ h: 330, w: 1.15, leaf: [0x0d1e2e, 0x1a4454, 0x427f88], bark: [0x5b5f86, 0x8d92b8], leaves: 125, size: 1.15 }, { h: 300, w: 0.95, leaf: [0x1c1936, 0x3d3568, 0x7a68a6], bark: [0x5b5f86, 0x8d92b8], leaves: 125, size: 1.05 }], extra: 'moon' },
  autumn: { name: 'Amber Highlands', sky: 0x2a1c1c, hemi: [0xe6e0ee, 0x6a5450, 1.6], sun: [0xffdcae, 3.0], motes: [0xffc46b, 0xff9350], glows: 1.1,
    ground: { path1: 0x5b5a63, path2: 0x77747a, stone1: 0x7f838e, stone2: 0x9a9a9e, grass1: 0x4a4230, grass2: 0x655739, grass3: 0x5c3a38, rock1: 0x4a4a55, rock2: 0x6d6b74, floor1: 0x4a2f22, bed: 0x2b5a62, shore: 0x4c4b50, flower1: 0x9a6bb0, flower2: 0xc987b8, paved: 0.3, stoneScale: 96, flowers: 0.4, litter: 0.16, litter1: 0xa86a34 },
    rock: [0x3f3f4b, 0x7b7a83, 0x6c6240], water: [0x3f8a94, 0x1a4656, 0xffe3bd], grass: [0x4a3b28, 0x94804c], brush: [0x4e3a26, 0xb99a58],
    trees: [{ h: 320, w: 1.05, leaf: [0x5a2c18, 0xa85a24, 0xdba048], bark: [0xd9d2c6, 0x5a504c], leaves: 125, size: 1.05 }, { h: 420, w: 0.9, cone: true, leaf: [0x1c2c2c, 0x2f4d44, 0x55775a], bark: [0x4a352b, 0x6a4c3b], leaves: 80, size: 1.1 }, { h: 290, w: 0.95, leaf: [0x4a1c1e, 0x8a3530, 0xc4604a], bark: [0xd9d2c6, 0x5a504c], leaves: 125, size: 1 }], extra: 'autumn' },
  ruins: { name: 'Sunken Garden', sky: 0x16302a, hemi: [0xdcefff, 0x5d7a4e, 1.55], sun: [0xfff0cf, 3.0], motes: [0xfff3b0, 0xffffff], glows: 1.1,
    ground: { path1: 0x8f7a5a, path2: 0xa89270, stone1: 0xa39c8a, stone2: 0xbdb5a0, grass1: 0x3c6638, grass2: 0x55833f, grass3: 0x2f6a4c, rock1: 0x6d6a60, rock2: 0x8d8878, floor1: 0x24452c, bed: 0x2f8a86, shore: 0x8a7a58, flower1: 0xf4f0e0, flower2: 0xf0a8b8, paved: 0.55, stoneScale: 130, flowers: 0.35 },
    rock: [0x5a5850, 0x9a9484, 0x5c8a44], water: [0x3fb8b0, 0x17707e, 0xffffff], grass: [0x2f5a2c, 0x86b850], brush: [0x24502c, 0x8fcb55],
    trees: [{ h: 330, w: 1.2, leaf: [0x173a22, 0x33702f, 0x86b84a], bark: [0x5b4633, 0x7d6448], leaves: 125, size: 1.15 }, { h: 290, w: 1, leaf: [0x163f36, 0x2a7a58, 0x6cc08a], bark: [0x5b4633, 0x7d6448], leaves: 125, size: 1 }], extra: 'ruins' },
};
const TOWER = { x: 60, z: -1500 }, TS = 1.4;

/* ---------- build ---------- */
export function build(stage, id) {
  const look = LOOKS[id], root = new THREE.Group(), tick = []; root.name = 'look'; stage.scene.getObjectByName('look')?.removeFromParent(); if (stage.map) stage.map.visible = false;
  const tex = fieldTexture(); root.add(terrain(bakeGround(stage.renderer, tex, look)));
  const solid = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, side: THREE.DoubleSide }); solid.onBeforeCompile = k => { k.fragmentShader = k.fragmentShader.replace('#include <normal_fragment_begin>', 'vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;'); };   // leaves are lit alike from both sides
  const flat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, flatShading: true });
  const put = (geo, mat, list, { cast = true, tint = 0.12 } = {}) => { if (!list.length) return; const m = new THREE.InstancedMesh(geo, mat, list.length), k = new THREE.Color(); list.forEach((q, i) => { m.setMatrixAt(i, q); const b = 1 + R(-tint, tint); m.setColorAt(i, k.setRGB(b * R(0.97, 1.03), b, b * R(0.97, 1.03))); }); m.castShadow = cast; m.receiveShadow = true; m.frustumCulled = false; root.add(m); return m; };
  const spots = (step, test) => { const out = []; for (let z = -L / 2 + 60; z < L / 2 - 60; z += step) for (let x = -W / 2 + 60; x < W / 2 - 60; x += step) { const px = x + R(-0.45, 0.45) * step, pz = z + R(-0.45, 0.45) * step, f = field(px, pz); if (test(f, px, pz)) out.push([px, pz, f]); } return out; };
  seed = 11;
  // rocks hug the foot and face of every cliff, big ones first
  const rocks = [[], [], []]; for (const [x, z, f] of spots(62, f => f.wall > -8 && f.wall < 88)) { const s = R(48, 98), y = heightAt(x, z, f.wall); rocks[Math.floor(rnd() * 3)].push(M(x, y * 0.55 + 6, z, s, s * R(0.9, 1.45), s, R(0, 6), R(-0.15, 0.15), R(-0.15, 0.15))); }
  for (const [x, z] of spots(170, (f, x) => f.wall > -200 && f.wall < -15 && f.brush > 30 && f.lane > 30 && rnd() < 0.3)) { const s = R(12, 34); rocks[Math.floor(rnd() * 3)].push(M(x, s * 0.2, z, s, s * 0.8, s, R(0, 6))); }
  for (const [x, z] of spots(120, f => Math.abs(f.river) < 45 && f.wall < -20 && rnd() < 0.45)) { const s = R(14, 36); rocks[Math.floor(rnd() * 3)].push(M(x, s * 0.1, z, s, s * 0.7, s, R(0, 6))); }
  rocks.forEach((l, i) => put(rockShape(look, i + 1), flat, l));
  const trees = look.trees.map(() => []); for (const [x, z, f] of spots(185, f => f.wall > 88)) { const patch = noise(x / 520 + 30, z / 520 + 30), k = look.trees.length === 1 ? 0 : Math.min(look.trees.length - 1, Math.floor(clamp(patch * 1.5 - 0.25 + R(-0.2, 0.2), 0, 0.999) * look.trees.length)), s = R(0.82, 1.2); trees[k].push(M(x, heightAt(x, z, f.wall) - 8, z, s, s * R(0.9, 1.15), s, R(0, 6.28))); }
  look.trees.forEach((k, i) => put(treeShape(look, k, i + 1), solid, trees[i], { tint: 0.16 })); seed = 77;
  // bushes soften the line between cliff and forest
  const bush = { ...look.trees[0], h: 60, w: 0.5, leaves: 45, size: 0.8 }, bushes = spots(120, f => f.wall > 55 && f.wall < 130 && rnd() < 0.7).map(([x, z, f]) => { const s = R(0.7, 1.15); return M(x, heightAt(x, z, f.wall) - 12, z, s, s, s, R(0, 6)); }); put(treeShape(look, bush, 5), solid, bushes);
  const lawn = (f, x, z) => f.lane > -15 && f.wall < -25 && f.river > 35 && f.brush > 0; put(grassShape(34, 9, 22, ...look.grass, 3.4), solid, spots(52, (f, x, z) => lawn(f, x, z) && rnd() < smooth(0.3, 0.7, fbm(x / 160 + 3, z / 160)) * 1.1).map(([x, z]) => M(x, 0, z, R(0.7, 1.2), R(0.7, 1.25), R(0.7, 1.2), R(0, 6))), { cast: false });
  put(grassShape(135, 16, 34, ...look.brush, 7), solid, spots(33, f => f.brush < -4).map(([x, z]) => M(x, 0, z, 1, R(0.8, 1.15), 1, R(0, 6))), { tint: 0.1 });
  const water = new THREE.Mesh(new THREE.PlaneGeometry(W, L).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uField: { value: tex }, uSize: { value: new THREE.Vector2(W, L) }, t: { value: 0 }, a: { value: C(look.water[0]) }, b: { value: C(look.water[1]) }, c: { value: C(look.water[2]) } }, vertexShader: 'varying vec2 p; void main(){p=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `precision highp float; varying vec2 p; uniform sampler2D uField; uniform vec2 uSize; uniform float t; uniform vec3 a,b,c; ${N_GLSL}
    void main(){float d=texture2D(uField,p/uSize+.5).z;if(d>4.)discard;vec2 q=p+vec2(-t*34.,t*20.);float w=fb(q/70.+fb(p/110.-t*.08)*1.6),l=smoothstep(.055,.0,abs(w-.5))*.3+smoothstep(.03,.0,abs(fb(q/38.+7.)-.52))*.1;float dp=smoothstep(0.,-190.,d);vec3 k=mix(a,b,dp)+c*l*(.3+.25*dp);float foam=smoothstep(-34.,-4.,d+ns(p/16.+t*.5)*22.-8.)*smoothstep(.35,.6,ns(p/22.-t*.3)+.15);k=mix(k,c,foam*.55);gl_FragColor=vec4(k,mix(.35,.8,dp)*smoothstep(4.,-10.,d)+foam*.3);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }` })); water.position.y = 3; water.renderOrder = 0; root.add(water); tick.push(s => water.material.uniforms.t.value = s);
  const glow = (color, k) => new THREE.MeshBasicMaterial({ color: C(color).multiplyScalar(k), toneMapped: true }), one = (shape, mat, x = 0, y = 0, z = 0, ry = 0, s = 1) => { const m = new THREE.Mesh(shape instanceof Shape ? shape.geometry() : shape, mat); m.position.set(x, y, z); m.rotation.y = ry; m.scale.setScalar(s); m.castShadow = m.receiveShadow = !(mat.isMeshBasicMaterial); root.add(m); return m; };
  EXTRA[look.extra]({ look, root, put, spots, one, glow, solid, flat, tick, light: (x, y, z, color, strength, far = 900) => { const l = new THREE.PointLight(color, strength * 1e4, far, 2); l.position.set(x, y, z); root.add(l); } });
  // drifting specks of light
  { seed = 5; const n = 260, p = new Float32Array(n * 3), c = new Float32Array(n * 3), base = []; for (let i = 0; i < n; i++) { base.push([R(-1500, 1500), R(30, 320), R(-2600, 1500), R(0, 6)]); const k = C(look.motes[i % 2]).multiplyScalar(look.glows); c.set([k.r, k.g, k.b], i * 3); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('color', new THREE.BufferAttribute(c, 3));
    const cv = document.createElement('canvas'); cv.width = cv.height = 32; const x = cv.getContext('2d'), q = x.createRadialGradient(16, 16, 0, 16, 16, 16); q.addColorStop(0, '#fff'); q.addColorStop(0.35, '#fffa'); q.addColorStop(1, '#fff0'); x.fillStyle = q; x.fillRect(0, 0, 32, 32); const m = new THREE.Points(g, new THREE.PointsMaterial({ size: 13, vertexColors: true, transparent: true, depthWrite: false, map: new THREE.CanvasTexture(cv), blending: THREE.AdditiveBlending })); m.frustumCulled = false; root.add(m);
    tick.push(s => { base.forEach(([x, y, z, o], i) => p.set([x + Math.sin(s * 0.3 + o) * 60, y + Math.sin(s * 0.5 + o * 2) * 30, z + Math.cos(s * 0.23 + o) * 60], i * 3)); g.attributes.position.needsUpdate = true; }); }
  const hemi = stage.scene.children.find(o => o.isHemisphereLight), sun = stage.sun; hemi.color.set(look.hemi[0]); hemi.groundColor.set(look.hemi[1]); hemi.intensity = look.hemi[2]; sun.color.set(look.sun[0]); sun.intensity = look.sun[1]; stage.scene.background = C(look.sky);
  stage.scene.add(root); root.tick = s => tick.forEach(f => f(s)); root.tick(0); return root;
}
const steps = (t, r, h, n, color, sides = 8) => { for (let i = 0; i < n; i++) t.add(new THREE.CylinderGeometry(r * (1 - i * 0.16) * 0.95, r * (1 - i * 0.16), h, sides), color, M(0, h * (i + 0.5), 0, 1, 1, 1, i * 0.2)); };
const EXTRA = {
  // pale stone horns, curved like a moth's antennae, hold a small moon
  moon({ look, put, spots, one, glow, solid, flat, tick, light }) {
    const a = C(0x6a7098), b = C(0xb9c0e4), stone = (v, n) => lerpC(a, b, v.y / 520 + 0.15 + 0.3 * noise(v.x / 30 + 60, v.y / 30 + 60)), t = new Shape(); steps(t, 190, 26, 3, stone); for (let i = 0; i < 3; i++) { const q = i / 3 * 6.283 + 0.5, p = (r, y, o = 0) => V(Math.cos(q + o) * r, y, Math.sin(q + o) * r); t.sweep([p(105, 40), p(135, 190, 0.1), p(120, 340, 0.25), p(62, 460, 0.5), p(70, 545, 0.8)], [34, 27, 19, 11, 3], stone, 6); t.sweep([p(110, 60), p(60, 150, 0.2), p(20, 230, 0.4)], [20, 13, 6], stone, 6); }
    one(t, flat, TOWER.x, 0, TOWER.z, 0, TS); const orb = one(new THREE.SphereGeometry(58, 24, 16), glow(0xcfe6ff, 1.7), TOWER.x, 330 * TS, TOWER.z, 0, TS); tick.push(s => orb.position.y = 330 * TS + Math.sin(s) * 8); light(TOWER.x, 330 * TS, TOWER.z + 120, 0x9fc4ff, 9, 1300);
    seed = 21; const cap = new Shape(), stem = new Shape(); for (const [x, z, s] of [[0, 0, 1], [26, 14, 0.62], [-20, 20, 0.5]]) { cap.add(new THREE.SphereGeometry(20 * s, 12, 6, 0, 6.3, 0, 1.5), v => lerpC(C(0x0f8f94), C(0x7df5e2), v.y / (62 * s) - 0.35).multiplyScalar(0.62), M(x, 40 * s, z, 1, 0.75, 1)); stem.add(new THREE.CylinderGeometry(4 * s, 6 * s, 42 * s, 6), C(0xb9bfe0), M(x, 20 * s, z)); }
    const at = [...spots(105, f => f.wall > -95 && f.wall < -22 && f.brush > 10 && f.river > 0 && rnd() < 0.5), ...spots(150, f => f.wall > 60 && f.wall < 120 && rnd() < 0.25)].map(([x, z, f]) => M(x, heightAt(x, z, f.wall), z, R(0.7, 1.5), R(0.8, 1.5), R(0.7, 1.5), R(0, 6))); put(cap.geometry(), new THREE.MeshBasicMaterial({ vertexColors: true }), at, { cast: false }); put(stem.geometry(), solid, at);
    // hanging lantern flowers beside the path
    const post = new Shape().sweep([V(0, 0, 0), V(-14, 120, 0), V(8, 205, 0), V(64, 215, 0), V(82, 176, 0)], [13, 10, 8, 6, 4], C(0x6d7398)), bell = new THREE.SphereGeometry(17, 12, 10); for (const [x, z, r] of [[-545, 330, 0], [540, 860, 3.1], [-560, -330, 0], [520, -700, 3.1], [-520, -1450, 0], [560, -1560, 3.1], [-540, 1230, 0]]) { one(post, solid, x, 0, z, r); const s = r ? -1 : 1, m = one(bell, glow(0xe7b5ff, 2), x + 82 * s, 160, z); m.scale.set(1, 1.25, 1); } for (const [x, z] of [[-463, 330], [458, 860], [438, -700]]) light(x, 170, z, 0xc79aff, 3.2, 620);
  },
  // a split standing stone with an ember caught between the halves, inside a ring of leaning stones
  autumn({ look, put, spots, one, glow, solid, flat, tick, light }) {
    const a = C(0x4b4a55), b = C(0x9a979c), moss = C(0x6c6240), col = (v, n) => lerpC(lerpC(a, b, 0.25 + 0.6 * noise(v.x / 26 + 60, v.y / 40 + 60, v.z / 26 + 60)), moss, n ? (n.y - 0.5) * 1.6 : 0), slab = (w, h, d, s) => { const g = new THREE.BoxGeometry(w, h, d, 3, 6, 3), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const v = V(p.getX(i), p.getY(i) + h / 2, p.getZ(i)), k = 1 - 0.3 * (v.y / h) ** 2; const j = q => (noise(v.x / 40 + s * 9 + 30, v.y / 60 + 30, v.z / 40 + q * 7 + 30) - 0.5) * w * 0.28; p.setXYZ(i, v.x * k + j(1), v.y + (v.y > h * 0.9 ? v.x * 0.35 : 0) + j(2), v.z * k + j(3)); } return g; };
    const t = new Shape(); steps(t, 185, 22, 2, col, 9); t.add(slab(95, 520, 120, 1), col, M(-72, 30, 0, 1, 1, 1, 0.1, 0, 0.03)); t.add(slab(95, 440, 120, 2), col, M(74, 30, 0, 1, 1, 1, 3.3, 0, 0.04)); for (let i = 0; i < 7; i++) { const q = i / 7 * 6.283 + 0.25; t.add(slab(58, R(120, 190), 38, i + 4), col, M(Math.cos(q) * 235, 0, Math.sin(q) * 235, 1, 1, 1, -q + 1.57, R(-0.14, 0.14), R(-0.1, 0.1))); }
    one(t, flat, TOWER.x, 0, TOWER.z, 0, TS); const g = one(new THREE.OctahedronGeometry(44, 0), glow(0xffa040, 2.4), TOWER.x, 330 * TS, TOWER.z + 10); g.scale.set(1.05, 2.4, 1.05); tick.push(s => { g.rotation.y = s * 0.7; g.position.y = 330 * TS + Math.sin(s) * 10; }); light(TOWER.x, 330 * TS, TOWER.z + 140, 0xff9a45, 9, 1300);
    seed = 23; const st = [1, 2].map(i => new Shape().add(slab(60, 210, 42, i + 20), col).geometry()), ring = [[-600, 180, 1.1], [-520, 90, 0.7], [610, 960, 1.2], [560, 850, 0.8], [-610, -1080, 1], [610, -640, 1.15], [530, -1500, 0.9], [-560, 1330, 1.1]]; st.forEach((geo, i) => put(geo, flat, ring.filter((_, k) => k % 2 === i).map(([x, z, s]) => M(x, -8, z, s, s, s, R(0, 6), R(-0.12, 0.12), R(-0.14, 0.14)))));
    const heather = grassShape(30, 16, 24, 0x4c2f4a, 0xc58ac8, 3.2); put(heather, solid, spots(64, (f, x, z) => f.lane > 20 && f.wall < -20 && f.river > 45 && f.brush > 5 && noise(x / 210 + 80, z / 210 + 80) > 0.56).map(([x, z]) => M(x, 0, z, R(0.8, 1.4), R(0.7, 1.2), R(0.8, 1.4), R(0, 6))), { cast: false });
    const leaf = new Shape(); leaf.tri(V(0, 0, -9), V(6, 1, 0), V(0, 0, 9), C(0xe08a30)); leaf.tri(V(0, 0, -9), V(0, 0, 9), V(-6, 1, 0), C(0xc05a24)); const n = 170, base = Array.from({ length: n }, () => [R(-1400, 1400), R(0, 420), R(-2600, 1500), R(0, 6)]), m = put(leaf.geometry(), solid, base.map(b => M(b[0], b[1], b[2])), { tint: 0.3 }); tick.push(s => { base.forEach(([x, y, z, o], i) => m.setMatrixAt(i, M(x + s * 40 + Math.sin(s + o) * 40, (y - s * 45 % 420 + 420) % 420 + 3, z + Math.cos(s * 0.8 + o) * 40, 1.25, 1.25, 1.25, o + s, s * 1.3 + o, s + o))); m.instanceMatrix.needsUpdate = true; });
  },
  // an old garden temple: fluted columns, broken arches, a crystal in a golden ring
  ruins({ look, put, spots, one, glow, solid, flat, tick, light }) {
    const a = C(0x8f8772), b = C(0xd9d0b8), moss = C(0x6a9448), gold = C(0xd8a840), col = (v, n) => lerpC(lerpC(a, b, 0.2 + v.y / 700 + 0.5 * noise(v.x / 30 + 60, v.y / 30 + 60, v.z / 30 + 60)), moss, n && noise(v.x / 45 + 90, v.z / 45 + 90) > 0.5 ? (n.y - 0.5) * 1.3 : 0);
    const flute = (r, h, top = 0.86) => { const g = new THREE.CylinderGeometry(r * top, r, h, 24, 5), p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), q = Math.atan2(z, x), k = 1 - 0.09 * Math.max(0, Math.cos(q * 12)); p.setXYZ(i, x * k, p.getY(i), z * k); } return g; };
    const t = new Shape(); for (let i = 0; i < 3; i++) t.add(new THREE.BoxGeometry(380 - i * 80, 28, 380 - i * 80), col, M(0, 14 + i * 28, 0, 1, 1, 1, 0.785)); t.add(flute(82, 290), col, M(0, 229, 0)); t.add(new THREE.CylinderGeometry(112, 78, 34, 8), col, M(0, 390, 0)); t.add(new THREE.BoxGeometry(190, 24, 190), col, M(0, 418, 0, 1, 1, 1, 0.785)); for (let i = 0; i < 4; i++) { const q = i / 4 * 6.283; t.sweep([V(Math.cos(q) * 105, 425, Math.sin(q) * 105), V(Math.cos(q) * 128, 480, Math.sin(q) * 128), V(Math.cos(q) * 92, 545, Math.sin(q) * 92)], [20, 14, 3], gold, 6); t.add(new THREE.CylinderGeometry(22, 28, 120, 10), col, M(Math.cos(q) * 190, 60, Math.sin(q) * 190)); t.add(new THREE.SphereGeometry(26, 10, 8), gold, M(Math.cos(q) * 190, 138, Math.sin(q) * 190)); } t.add(new THREE.TorusGeometry(86, 7, 6, 28), gold, M(0, 330, 0, 1.06, 1.06, 1.06, 0, 1.5708));
    one(t, flat, TOWER.x, 0, TOWER.z, 0, TS); const g = one(new THREE.OctahedronGeometry(46, 0), glow(0x6fe8ff, 1.9), TOWER.x, 510 * TS, TOWER.z); g.scale.set(1.1, 1.9, 1.1); tick.push(s => { g.rotation.y = s * 0.7; g.position.y = 510 * TS + Math.sin(s) * 10; }); light(TOWER.x, 500 * TS, TOWER.z + 60, 0x7fe4ff, 4, 900);
    seed = 29; const base = new Shape().add(new THREE.BoxGeometry(105, 22, 105), col, M(0, 11, 0)), tall = new Shape().add(base.geometry(), col).add(flute(36, 230), col, M(0, 137, 0)).add(new THREE.BoxGeometry(100, 26, 100), col, M(0, 262, 0)), stump = new Shape().add(new THREE.BoxGeometry(105, 22, 105), col, M(0, 11, 0)).add(flute(36, 90, 0.95), col, M(0, 66, 0, 1, 1, 1, 0, 0, 0.03)), drum = new Shape().add(flute(34, 92, 1), col, M(0, 32, 0, 1, 1, 1, 0, 0, 1.5708));
    put(tall.geometry(), flat, [[-640, 200], [-610, -190], [600, 880], [610, -640], [-560, -1330], [600, -1450]].map(([x, z]) => M(x, 0, z, 1, 1, 1, R(-0.2, 0.2)))); put(stump.geometry(), flat, [[-560, 40], [560, 1060], [-600, 1220], [520, -800], [580, -1700]].map(([x, z]) => M(x, 0, z, 1, 1, 1, R(-0.5, 0.5)))); put(drum.geometry(), flat, [[-480, 110], [480, 960], [-500, -1450], [470, -880]].map(([x, z]) => M(x, 0, z, 1, 1, 1, R(0, 3))));
    const arch = new Shape(); for (let i = 0; i <= 7; i++) { const q = Math.PI * (i + 0.5) / 9; arch.add(new THREE.BoxGeometry(56, 62, 60), col, M(Math.cos(q) * 150, 250 + Math.sin(q) * 130, 0, 1, 1, 1, 0, 0, q - 1.57)); } for (const s of [-1, 1]) arch.add(flute(32, 250), col, M(s * 150, 125, 0)); one(arch, flat, 940, 0, 1370, -1.2);
    const fern = grassShape(26, 14, 24, 0x2c5a2c, 0xf3a9c0, 3); put(fern, solid, spots(70, (f, x, z) => f.lane > 30 && f.wall < -20 && f.river > 45 && f.brush > 5 && noise(x / 190 + 80, z / 190 + 80) > 0.62).map(([x, z]) => M(x, 0, z, 1, R(0.7, 1.1), 1, R(0, 6))), { cast: false });
  },
};
