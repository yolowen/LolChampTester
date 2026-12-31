/** Hadal's jellyfish flesh (yolowen, 2026-12-29: "A", pale glass; before it was "flat and plasticky"). The colour is painted (scripts/hadal_paint.py); this adds what paint cannot do: light that comes through thin edges, faint vessels and tiny lights under the skin, and a small, broken, wet shine instead of a broad plastic one.
 *  Which part a point belongs to is read from its place in the texture (RECT in hadal_paint.py). The patterns are taken from its place on the resting body, so they run on over every seam. */
const PARTS = { chest: [920, 440, 760, 520], arm: [1680, 440, 368, 520], head: [0, 960, 720, 480], finger: [1300, 1760, 320, 288], tent: [720, 960, 1328, 320], bellA: [0, 0, 2048, 440], bellB: [0, 1440, 2048, 320] };
const HEAD = `varying vec3 vRest; uniform float uTime;
float h3(vec3 p) { p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
float n3(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y), mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
float part(vec2 a, vec4 r) { vec2 s = step(r.xy, a) * step(a, r.xy + r.zw); return s.x * s.y; }
float specks(vec3 p, float r) { vec3 i = floor(p), f = fract(p) - .5; vec3 o = (vec3(h3(i), h3(i + 3.), h3(i + 5.)) - .5) * .5; return step(.62, h3(i + 7.)) * smoothstep(r, r * .35, length(f - o)); }
`;
const rect = n => `part(q, vec4(${PARTS[n].join('., ')}.))`;
const FLESH = `#include <emissivemap_fragment>
{ vec2 q = vec2(vMapUv.x, 1. - vMapUv.y) * 2048.; float chest = ${rect('chest')}, arm = ${rect('arm')}, head = ${rect('head')}, finger = ${rect('finger')}, tent = ${rect('tent')}, bell = max(${rect('bellA')}, ${rect('bellB')});
  vec3 c = diffuseColor.rgb, N = normalize(normal), V = normalize(vViewPosition); float rim = pow(1. - clamp(dot(N, V), 0., 1.), 2.2), far = smoothstep(.0009, .004, length(fwidth(vRest)));   // far: from the game camera the fine grain would only flicker
  float grain = n3(vRest * 34.) + .5 * n3(vRest * 71.), blot = smoothstep(.45, .75, n3(vRest * 16.) * .6 + n3(vRest * 38.) * .4); vec3 rough = vec3(dFdx(grain), dFdy(grain), 0.) * (1. - far);
  float up = smoothstep(1.02, 1.17, vRest.y), on = chest > .5 ? up : 1.;   // at the waist chest and tentacles must be one skin
  if (chest + arm + head + finger > .5) {
    float cold = clamp(arm * smoothstep(1.36, 1.10, vRest.y) + finger + chest * smoothstep(1.20, 1.04, vRest.y), 0., 1.), vessel = abs(n3(vRest * vec3(13., 7., 13.) + n3(vRest * 9. + 3.) * 1.5) - .5);
    vessel = smoothstep(.045, .0, vessel) * smoothstep(.25, .6, n3(vRest * 6. + 11.)) * (arm + finger) * smoothstep(1.40, 1.24, vRest.y); float beat = .55 + .45 * sin(vRest.y * 9. + uTime * 1.6);
    totalEmissiveRadiance += on * (c * mix(.13, .30, rim) + mix(vec3(1., .42, .72), vec3(.50, .40, 1.), cold) * rim * .22 + mix(vec3(1., .16, .38), vec3(.45, .50, 1.), cold) * (vessel * .22 * beat + specks(vRest * 27., .20) * .5 * (1. - head)));
    diffuseColor.rgb = mix(c, c * vec3(.86, .62, .84), .40 * blot * on); roughnessFactor = mix(.24, .55, blot); normal = normalize(normal - rough * .8); }
  if (bell > .5) { totalEmissiveRadiance += c * (.08 + .50 * rim) + vec3(.55, .30, 1.) * rim * .09; diffuseColor.rgb = c * mix(1.12, .84, blot); roughnessFactor = mix(.46, .72, blot); normal = normalize(normal - rough * .6); }
  if (tent > .5) { totalEmissiveRadiance += vec3(.50, .24, .95) * rim * .26 * (1. - up); roughnessFactor = mix(.32, .24, up); } }`;
/** Turns the body's material into flesh; returns the clock that lets the light under the skin wander. */
export function flesh(m) {
  const time = { value: 0 }; m.onBeforeCompile = k => { k.uniforms.uTime = time; k.vertexShader = k.vertexShader.replace('void main() {', 'varying vec3 vRest; void main() { vRest = position;'); k.fragmentShader = k.fragmentShader.replace('void main() {', `${HEAD} void main() {`).replace('#include <emissivemap_fragment>', FLESH); };
  m.customProgramCacheKey = () => 'hadal-flesh'; m.needsUpdate = true; return time;
}
/** His defeat (hadalfall.js): any of his materials turns to black sand (`dull` 0 to 1) and blows away grain by grain (`gone` 0 to 1). On top of what the material already does. */
export function sandy(m, state) {
  const before = m.onBeforeCompile, key = m.customProgramCacheKey?.call(m) === 'hadal-flesh' ? 'hadal-flesh-sand' : 'hadal-sand';
  m.onBeforeCompile = (k, r) => {
    before?.call(m, k, r); k.uniforms.uDull = state.dull; k.uniforms.uGone = state.gone; k.vertexShader = k.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vFall;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvFall = position;');
    k.fragmentShader = k.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 vFall; uniform float uDull, uGone;
float fh3(vec3 p) { p = fract(p * vec3(.1031, .11369, .13787)); p += dot(p, p.yzx + 19.19); return fract((p.x + p.y) * p.z); }
float fn3(vec3 p) { vec3 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mix(fh3(i), fh3(i + vec3(1,0,0)), f.x), mix(fh3(i + vec3(0,1,0)), fh3(i + vec3(1,1,0)), f.x), f.y), mix(mix(fh3(i + vec3(0,0,1)), fh3(i + vec3(1,0,1)), f.x), mix(fh3(i + vec3(0,1,1)), fh3(i + vec3(1,1,1)), f.x), f.y), f.z); }`).replace('#include <lights_physical_fragment>', `if (uDull > 0.) {
  float far = clamp(length(vFall - vec3(0., 1.35, 0.)) / 1.5, 0., 1.), gr = fh3(floor(vFall * 90.)), off = smoothstep(0., .35, uDull * 1.35 - fn3(vFall * 4.) * .6 - .4 * (1. - far)), eat = (1. - far) * .45 + fn3(vFall * 9.) * .35 + gr * .20,   /* hem and tentacle tips go first, face and chest last */ q = uGone * 1.05; if (uGone > 0. && eat < q) discard;
  float lum = dot(diffuseColor.rgb, vec3(.3, .59, .11)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.006, .004, .013) + lum * vec3(.05, .035, .10) + .05 * vec3(.5, .3, 1.) * step(.8, gr), off); totalEmissiveRadiance *= 1. - off; roughnessFactor = mix(roughnessFactor, 1., off); metalnessFactor *= 1. - off;
  if (uGone > 0.) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.10, .05, .30), smoothstep(.10, 0., eat - q)); }
#include <lights_physical_fragment>`);
  };
  m.customProgramCacheKey = () => key; m.needsUpdate = true;
}
