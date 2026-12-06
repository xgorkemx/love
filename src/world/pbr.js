// Poly Haven (CC0) physically based materials for the open world.
//
// * loadPolyHaven(): fetches the WebP maps produced by tools/fetch_polyhaven.py
//   and the sky HDRI, and packs the eight terrain layers into two texture arrays.
// * splatTerrain(): turns the terrain material into an 8-layer PBR splat shader
//   (albedo, normal, roughness, AO; triplanar cliffs; anti-tiling; distance fade)
//   that keeps the zone tints baked into the vertex colours.
// * triplanar(): world-space triplanar PBR for buildings and props, so any mesh
//   gets correctly scaled stone, wood, plaster and roof tiles without UVs.
// If anything fails to load the world keeps its procedural materials.
import * as THREE from 'three';

const BASE = new URL('assets/environment/materials/polyhaven/', document.baseURI).href;
export const TERRAIN_LAYERS = ['grass', 'steppe', 'sand', 'rock', 'snow', 'mud', 'forest', 'redsoil'];

async function bitmap(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: ${res.status}`);
  // flipY so the image's bottom row is v = 0, as with Three's default image upload
  return createImageBitmap(await res.blob(), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
}

function pixels(bmp, size, ctx, w = size, h = size) {
  ctx.clearRect(0, 0, w, h);
  ctx.drawImage(bmp, 0, 0, w, h);
  return ctx.getImageData(0, 0, w, h).data;
}

const srgbToLinear = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);

function tex(bmp, srgb, anisotropy) {
  const t = new THREE.Texture(bmp);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.anisotropy = anisotropy;
  t.flipY = false; // already flipped when decoded
  t.needsUpdate = true;
  return t;
}

/**
 * Load every Poly Haven asset. `size` is the terrain layer resolution
 * (1024 at High/Ultra, 512 below). Resolves to null if anything is missing.
 */
export async function loadPolyHaven({ size = 1024, anisotropy = 8, onProgress = () => {} } = {}) {
  try {
    const credits = await (await fetch(BASE + 'credits.json')).json();
    const scales = credits.tileMetres || {};
    const ids = Object.keys(credits.materials);
    const total = ids.length * 3 + 1;
    let done = 0;
    const tick = () => onProgress(++done / total);
    const maps = {};
    await Promise.all(ids.map(async (id) => {
      const [diff, nor, arm] = await Promise.all(['diff', 'nor', 'arm'].map((k) => bitmap(`${BASE}${id}_${k}.webp`).then((b) => { tick(); return b; })));
      maps[id] = { diff, nor, arm, scale: scales[id] || 2 };
    }));

    // ---- terrain texture arrays (albedo; normal.xy + roughness + AO)
    const L = TERRAIN_LAYERS.length, px = size * size;
    const alb = new Uint8Array(px * 4 * L), nrm = new Uint8Array(px * 4 * L);
    const mean = new Float32Array(L * 3), scale = new Float32Array(L);
    const canvas = new OffscreenCanvas(size, size), ctx = canvas.getContext('2d', { willReadFrequently: true });
    TERRAIN_LAYERS.forEach((id, l) => {
      const m = maps[id], o = l * px * 4;
      const d = pixels(m.diff, size, ctx);
      alb.set(d, o);
      let r = 0, g = 0, b = 0;
      for (let i = 0; i < px * 4; i += 64) { r += srgbToLinear(d[i] / 255); g += srgbToLinear(d[i + 1] / 255); b += srgbToLinear(d[i + 2] / 255); }
      const n = px / 16; mean[l * 3] = r / n; mean[l * 3 + 1] = g / n; mean[l * 3 + 2] = b / n;
      const nn = pixels(m.nor, size, ctx).slice();
      const a = pixels(m.arm, size, ctx);
      for (let i = 0; i < px * 4; i += 4) { nrm[o + i] = nn[i]; nrm[o + i + 1] = nn[i + 1]; nrm[o + i + 2] = a[i + 1]; nrm[o + i + 3] = a[i]; }
      scale[l] = m.scale;
    });
    const arr = (data, srgb) => {
      const t = new THREE.DataArrayTexture(data, size, size, L);
      t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType;
      t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
      t.generateMipmaps = true; t.anisotropy = anisotropy;
      t.needsUpdate = true;
      return t;
    };
    const terrain = { albedo: arr(alb, true), normal: arr(nrm, false), mean, scale };

    // ---- surface materials (regular textures, shared)
    const sets = {};
    const small = new OffscreenCanvas(16, 16), sctx = small.getContext('2d', { willReadFrequently: true });
    for (const id of ids) {
      const m = maps[id];
      const d = pixels(m.diff, 16, sctx);
      const mean = new THREE.Vector3();
      for (let i = 0; i < d.length; i += 4) mean.x += srgbToLinear(d[i] / 255), mean.y += srgbToLinear(d[i + 1] / 255), mean.z += srgbToLinear(d[i + 2] / 255);
      mean.multiplyScalar(1 / 256);
      sets[id] = { map: tex(m.diff, true, anisotropy), normal: tex(m.nor, false, anisotropy), arm: tex(m.arm, false, anisotropy), scale: m.scale, mean };
    }

    // ---- sky HDRI for image-based lighting: stored as a log-encoded PNG
    // (see tools/fetch_polyhaven.py); decoded to float, sun clamped so it does not double the real sun
    const enc = credits.hdriEncoding || { file: 'sky.png', max: 4 };
    const sky = await bitmap(BASE + enc.file);
    const sw = sky.width, shh = sky.height;
    const sc = new OffscreenCanvas(sw, shh).getContext('2d', { willReadFrequently: true });
    const sp = pixels(sky, 0, sc, sw, shh);
    const hd = new Float32Array(sw * shh * 4), K = Math.log2(1 + enc.max);
    for (let i = 0; i < sw * shh; i++) {
      let r = 2 ** (sp[i * 4] / 255 * K) - 1, g = 2 ** (sp[i * 4 + 1] / 255 * K) - 1, b = 2 ** (sp[i * 4 + 2] / 255 * K) - 1;
      const m = Math.max(r, g, b); if (m > 2.5) { const k = 2.5 / m; r *= k; g *= k; b *= k; }
      hd[i * 4] = r; hd[i * 4 + 1] = g; hd[i * 4 + 2] = b; hd[i * 4 + 3] = 1;
    }
    const hdr = new THREE.DataTexture(hd, sw, shh, THREE.RGBAFormat, THREE.FloatType);
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    hdr.colorSpace = THREE.LinearSRGBColorSpace;
    hdr.magFilter = hdr.minFilter = THREE.LinearFilter;
    hdr.needsUpdate = true;
    tick();
    return { terrain, sets, hdr, credits };
  } catch (e) {
    console.warn('Poly Haven materials unavailable, using procedural materials.', e.message);
    return null;
  }
}

// ------------------------------------------------------------------ terrain splat
const SPLAT_PARS = /* glsl */`
uniform sampler2DArray tSplatAlb;
uniform sampler2DArray tSplatNrm;
uniform vec3 uSplatMean[8];
uniform float uSplatScale[8];
uniform float uSplatTint;
uniform float uSplatNormal;
varying vec4 vSplat0;
varying vec4 vSplat1;
varying vec3 vSplatPos;
vec3 spAlb; vec3 spNW; float spRough; float spAO;

void spAdd(float l, float w, vec3 nG, vec3 tw, float dist) {
  if (w < 0.004) return;
  int li = int(l);
  float s = 1.0 / uSplatScale[li];
  vec3 p = vSplatPos;
  vec3 a; vec4 n; vec3 wn;
  if (li == 3) {               // cliffs: triplanar so steep faces do not stretch
    vec3 ax = texture(tSplatAlb, vec3(p.zy * s, l)).rgb, ay = texture(tSplatAlb, vec3(p.xz * s, l)).rgb, az = texture(tSplatAlb, vec3(p.xy * s, l)).rgb;
    vec4 nx = texture(tSplatNrm, vec3(p.zy * s, l)), ny = texture(tSplatNrm, vec3(p.xz * s, l)), nz = texture(tSplatNrm, vec3(p.xy * s, l));
    a = ax * tw.x + ay * tw.y + az * tw.z;
    n = nx * tw.x + ny * tw.y + nz * tw.z;
    vec2 tx = (nx.rg * 2.0 - 1.0) * uSplatNormal, ty = (ny.rg * 2.0 - 1.0) * uSplatNormal, tz = (nz.rg * 2.0 - 1.0) * uSplatNormal;
    vec3 wx = vec3(tx + nG.zy, nG.x), wy = vec3(ty + nG.xz, nG.y), wz = vec3(tz + nG.xy, nG.z);
    wn = wx.zyx * tw.x + wy.xzy * tw.y + wz.xyz * tw.z;
  } else {
    vec2 uv = p.xz * s;
    a = texture(tSplatAlb, vec3(uv, l)).rgb;
    // anti-tiling: a rotated, larger second sample breaks up the repeat
    vec2 uv2 = mat2(0.8, -0.6, 0.6, 0.8) * p.xz * (s * 0.27) + 0.37;
    a = mix(a, texture(tSplatAlb, vec3(uv2, l)).rgb, 0.3);
    n = texture(tSplatNrm, vec3(uv, l));
    vec2 t = (n.rg * 2.0 - 1.0) * uSplatNormal;
    wn = vec3(t.x + nG.x, nG.y, t.y + nG.z);
  }
  spAlb += a * w; spNW += wn * w; spRough += n.b * w; spAO += n.a * w;
}

void spRun(vec3 nG, float dist) {
  spAlb = vec3(0.0); spNW = vec3(0.0); spRough = 0.0; spAO = 0.0;
  vec3 tw = pow(abs(nG), vec3(4.0)); tw /= (tw.x + tw.y + tw.z);
  spAdd(0.0, vSplat0.x, nG, tw, dist); spAdd(1.0, vSplat0.y, nG, tw, dist); spAdd(2.0, vSplat0.z, nG, tw, dist); spAdd(3.0, vSplat0.w, nG, tw, dist);
  spAdd(4.0, vSplat1.x, nG, tw, dist); spAdd(5.0, vSplat1.y, nG, tw, dist); spAdd(6.0, vSplat1.z, nG, tw, dist); spAdd(7.0, vSplat1.w, nG, tw, dist);
  float sum = dot(vSplat0, vec4(1.0)) + dot(vSplat1, vec4(1.0));
  float k = 1.0 / max(sum, 1e-3);
  spAlb *= k; spRough *= k; spAO *= k;
  spNW = normalize(spNW);
  // far away the textures fade into the zone colour (no visible tiling on distant hills)
  float far = smoothstep(140.0, 420.0, dist);
  spNW = normalize(mix(spNW, nG, far));
  spAO = mix(spAO, 1.0, far);
}
`;

export function splatTerrain(mat, terrain, { tint = 0.7, normal = 1.4 } = {}) {
  mat.map = null;
  mat.roughness = 1;
  mat.vertexColors = true;
  mat.customProgramCacheKey = () => 'splat8';
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, {
      tSplatAlb: { value: terrain.albedo }, tSplatNrm: { value: terrain.normal },
      uSplatMean: { value: Array.from({ length: 8 }, (_, i) => new THREE.Vector3(terrain.mean[i * 3], terrain.mean[i * 3 + 1], terrain.mean[i * 3 + 2])) },
      uSplatScale: { value: Array.from(terrain.scale) }, uSplatTint: { value: tint }, uSplatNormal: { value: normal },
    });
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec4 aSplat0;\nattribute vec4 aSplat1;\nvarying vec4 vSplat0;\nvarying vec4 vSplat1;\nvarying vec3 vSplatPos;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvSplat0 = aSplat0; vSplat1 = aSplat1;\nvSplatPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('void main() {', SPLAT_PARS + '\nvoid main() {')
      .replace('#include <map_fragment>', /* glsl */`
        vec3 spG = normalize((vec4(vNormal, 0.0) * viewMatrix).xyz);
        float spDist = length(vSplatPos - cameraPosition);
        spRun(spG, spDist);
        vec3 spMean = vec3(0.0);
        for (int i = 0; i < 4; i++) { spMean += uSplatMean[i] * vSplat0[i] + uSplatMean[i + 4] * vSplat1[i]; }
        spMean /= max(dot(vSplat0, vec4(1.0)) + dot(vSplat1, vec4(1.0)), 1e-3);
        vec3 spTint = clamp(vColor.rgb / max(spMean, vec3(0.02)), 0.3, 3.0);
        vec3 spCol = spAlb * mix(vec3(1.0), spTint, uSplatTint);
        spCol = mix(spCol, vColor.rgb * 0.92, smoothstep(140.0, 420.0, spDist) * 0.75);
        diffuseColor.rgb *= spCol * mix(1.0, spAO, 0.5);`)
      .replace('#include <color_fragment>', '')
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * mix(spRough, 0.95, smoothstep(140.0, 420.0, spDist));')
      .replace('#include <normal_fragment_maps>', 'normal = normalize((viewMatrix * vec4(spNW, 0.0)).xyz);')
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= spAO;');
  };
  mat.needsUpdate = true;
}

// ------------------------------------------------------------------ triplanar surfaces
const TRI_VERT_PARS = 'varying vec3 vTpPos;\n';
const TRI_VERT = /* glsl */`
vec4 tpWP = vec4(transformed, 1.0);
#ifdef USE_BATCHING
  tpWP = batchingMatrix * tpWP;
#endif
#ifdef USE_INSTANCING
  tpWP = instanceMatrix * tpWP;
#endif
vTpPos = (modelMatrix * tpWP).xyz;
`;
const TRI_FRAG_PARS = /* glsl */`
uniform sampler2D tpAlb; uniform sampler2D tpNor; uniform sampler2D tpArm;
uniform float tpScale; uniform float tpNS; uniform vec3 tpMean;
varying vec3 vTpPos;
vec3 tpW; vec3 tpG; vec4 tpA;
vec3 tpGeomNormal() {
#ifdef FLAT_SHADED
  return normalize(cross(dFdx(vTpPos), dFdy(vTpPos)));
#else
  return normalize((vec4(vNormal, 0.0) * viewMatrix).xyz);
#endif
}
`;
const TRI_MAP = /* glsl */`
tpG = tpGeomNormal();
tpW = pow(abs(tpG), vec3(4.0)); tpW /= (tpW.x + tpW.y + tpW.z);
vec3 tpP = vTpPos * tpScale;
vec4 tpC = vec4(0.0); tpA = vec4(0.0);
if (tpW.x > 0.01) { tpC += texture2D(tpAlb, tpP.zy) * tpW.x; tpA += texture2D(tpArm, tpP.zy) * tpW.x; }
if (tpW.y > 0.01) { tpC += texture2D(tpAlb, tpP.xz) * tpW.y; tpA += texture2D(tpArm, tpP.xz) * tpW.y; }
if (tpW.z > 0.01) { tpC += texture2D(tpAlb, tpP.xy) * tpW.z; tpA += texture2D(tpArm, tpP.xy) * tpW.z; }
tpC /= max(tpC.a, 1e-3); tpA /= max(dot(tpW, vec3(greaterThan(tpW, vec3(0.01)))), 1e-3);
#ifdef TP_NORMALIZE
diffuseColor.rgb *= clamp(tpC.rgb / max(tpMean, vec3(0.02)), 0.0, 2.6);
#else
diffuseColor.rgb *= tpC.rgb;
#endif
`;
const TRI_NORMAL = /* glsl */`
{
  vec3 nW = tpG * faceDirection;
  vec3 tP = vTpPos * tpScale;
  vec3 r = vec3(0.0);
  if (tpW.x > 0.01) { vec2 t = (texture2D(tpNor, tP.zy).rg * 2.0 - 1.0) * tpNS; r += vec3(t + nW.zy, nW.x).zyx * tpW.x; }
  if (tpW.y > 0.01) { vec2 t = (texture2D(tpNor, tP.xz).rg * 2.0 - 1.0) * tpNS; r += vec3(t + nW.xz, nW.y).xzy * tpW.y; }
  if (tpW.z > 0.01) { vec2 t = (texture2D(tpNor, tP.xy).rg * 2.0 - 1.0) * tpNS; r += vec3(t + nW.xy, nW.z) * tpW.z; }
  normal = normalize((viewMatrix * vec4(normalize(r), 0.0)).xyz);
}
`;

/**
 * Give a MeshStandardMaterial a world-space triplanar PBR surface from `set`
 * (albedo × the material's colour, normal, AO/roughness/metal). `tile` overrides
 * the metres per texture repeat.
 */
export function triplanar(mat, set, { color = '#ffffff', tile, normal = 1, roughness = 1, metalness, normalize = false } = {}) {
  if (!mat || !set || mat.userData.triplanar) return mat;
  mat.userData.triplanar = true;
  mat.map = null; mat.bumpMap = null; mat.roughnessMap = null;
  mat.color.set(color);
  mat.roughness = roughness;
  if (metalness !== undefined) mat.metalness = metalness;
  const scale = 1 / (tile || set.scale);
  const prev = mat.customProgramCacheKey?.bind(mat);
  mat.customProgramCacheKey = () => 'tri' + (normalize ? 'n' : '') + (prev ? prev() : '');
  // normalize: the texture only adds detail around its mean colour, so the
  // material / vertex colour decides the albedo (used for tinted model kits)
  if (normalize) mat.defines = { ...(mat.defines || {}), TP_NORMALIZE: '' };
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, { tpAlb: { value: set.map }, tpNor: { value: set.normal }, tpArm: { value: set.arm }, tpScale: { value: scale }, tpNS: { value: normal }, tpMean: { value: set.mean || new THREE.Vector3(0.5, 0.5, 0.5) } });
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\n' + TRI_VERT_PARS)
      .replace('#include <project_vertex>', '#include <project_vertex>\n' + TRI_VERT);
    sh.fragmentShader = sh.fragmentShader
      .replace('void main() {', TRI_FRAG_PARS + '\nvoid main() {')
      .replace('#include <map_fragment>', TRI_MAP)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = roughness * tpA.g;')
      .replace('#include <normal_fragment_maps>', TRI_NORMAL)
      .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= tpA.r; reflectedLight.indirectSpecular *= tpA.r;');
  };
  mat.needsUpdate = true;
  return mat;
}

/** Map the world's shared materials onto Poly Haven surfaces. */
export function applySurfaces(sets, { M, PM, Q, pave = {}, extra = [] }) {
  const T = (mat, id, o) => triplanar(mat, sets[id], o);
  if (M) {
    T(M.stone, 'paving', { color: '#d8d2c8' });
    T(M.block, 'sandstone', { color: '#f2e6d0' });
    T(M.darkStone, 'sandstone', { color: '#8c8478' });
    T(M.darkWood, 'darkplanks', { color: '#c8a888' });
    T(M.roof, 'rooftiles', { color: '#b8b8bc', roughness: 0.9 });
    T(M.roofGreen, 'rooftiles', { color: '#6e9c84', roughness: 0.85 });
  }
  if (PM) {
    T(PM.adobe, 'adobe', { color: '#f4e2c4' });
    T(PM.rammed, 'rammed', { color: '#f0dcc0', tile: 3 });
    T(PM.wood, 'planks', { color: '#e8d0b0' });
    T(PM.darkWood, 'darkplanks', { color: '#b89a80' });
    T(PM.rock, 'rock', { color: '#d8ccbc', tile: 3 });
    T(PM.palmTrunk, 'bark', { color: '#d8b890', tile: 1.2 });
  }
  if (Q) {
    T(Q.white, 'castle', { color: '#f0ece4' });
    T(Q.grey, 'castle', { color: '#a8a8a8' });
    T(Q.cobble, 'cobble', { color: '#e0dcd4' });
    T(Q.plaster, 'plaster', { color: '#fff4e0' });
    T(Q.plasterB, 'plaster', { color: '#ead4b0' });
    T(Q.timber, 'darkplanks', { color: '#a07c60' });
    T(Q.wood, 'planks', { color: '#f0d8b8' });
    T(Q.logs, 'bark', { color: '#c8a888', tile: 1.4 });
    T(Q.slate, 'slate', { color: '#a8b0c0', roughness: 0.8 });
    T(Q.terracotta, 'rooftiles', { color: '#e07850', roughness: 0.85 });
    T(Q.rockDark, 'rock', { color: '#8c8680', tile: 3 });
    T(Q.sand, 'sand', { color: '#f0dcb8' });
    T(Q.portalStone, 'castle', { color: '#6a6478', roughness: 0.7 });
  }
  if (pave.cobble) T(pave.cobble, 'cobble', { color: '#d8d4cc' });
  if (pave.stone) T(pave.stone, 'paving', { color: '#f0e4d4' });
  if (pave.garden) T(pave.garden, 'paving', { color: '#d8ccb8' });
  for (const [mat, id, o] of extra) T(mat, id, o);
}

// ------------------------------------------------------------------ vegetation
/**
 * Plants share one vertex-coloured instanced material. Trunks (aBark = 1) get the
 * bark texture; canopies keep their colour but take the leafy texture's light and
 * shade and its normal map, so blobs read as masses of leaves. World-space
 * triplanar, so it needs no UVs. Wraps any existing onBeforeCompile (wind sway).
 */
export function foliageSurface(mat, bark, leaf) {
  if (mat.userData.foliage) return;
  mat.userData.foliage = true;
  const prev = mat.onBeforeCompile;
  mat.customProgramCacheKey = () => 'foliage';
  const lum = (v) => v.x * 0.2126 + v.y * 0.7152 + v.z * 0.0722;
  mat.onBeforeCompile = (sh, r) => {
    prev?.call(mat, sh, r);
    Object.assign(sh.uniforms, {
      tBarkAlb: { value: bark.map }, tBarkNor: { value: bark.normal }, tLeafAlb: { value: leaf.map }, tLeafNor: { value: leaf.normal },
      uBarkMean: { value: bark.mean.clone() }, uLeafLum: { value: lum(leaf.mean) },
    });
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute float aBark;\nvarying float vBark;\n' + TRI_VERT_PARS)
      .replace('#include <project_vertex>', '#include <project_vertex>\nvBark = aBark;\n' + TRI_VERT);
    sh.fragmentShader = sh.fragmentShader
      .replace('void main() {', `
uniform sampler2D tBarkAlb; uniform sampler2D tBarkNor; uniform sampler2D tLeafAlb; uniform sampler2D tLeafNor;
uniform vec3 uBarkMean; uniform float uLeafLum;
varying float vBark; varying vec3 vTpPos;
vec3 fgW; vec3 fgG;
vec4 fgTri(sampler2D t, vec3 p) { return texture2D(t, p.zy) * fgW.x + texture2D(t, p.xz) * fgW.y + texture2D(t, p.xy) * fgW.z; }
void main() {`)
      .replace('#include <map_fragment>', `
fgG = normalize((vec4(vNormal, 0.0) * viewMatrix).xyz);
fgW = pow(abs(fgG), vec3(4.0)); fgW /= (fgW.x + fgW.y + fgW.z);
bool fgBark = vBark > 0.5;
vec3 fgP = vTpPos / (fgBark ? 1.1 : 1.3);
vec3 fgC = fgBark ? fgTri(tBarkAlb, fgP).rgb : fgTri(tLeafAlb, fgP).rgb;
if (fgBark) diffuseColor.rgb *= mix(vec3(1.0), fgC / max(uBarkMean, vec3(0.01)), 0.85);
else diffuseColor.rgb *= mix(1.0, dot(fgC, vec3(0.2126, 0.7152, 0.0722)) / max(uLeafLum, 0.01), 0.8);`)
      .replace('#include <normal_fragment_maps>', `
{
  vec3 nW = fgG * faceDirection, r = vec3(0.0);
  float ns = fgBark ? 1.2 : 1.5;
  vec2 tx, ty, tz;
  if (fgBark) { tx = texture2D(tBarkNor, fgP.zy).rg; ty = texture2D(tBarkNor, fgP.xz).rg; tz = texture2D(tBarkNor, fgP.xy).rg; }
  else { tx = texture2D(tLeafNor, fgP.zy).rg; ty = texture2D(tLeafNor, fgP.xz).rg; tz = texture2D(tLeafNor, fgP.xy).rg; }
  tx = (tx * 2.0 - 1.0) * ns; ty = (ty * 2.0 - 1.0) * ns; tz = (tz * 2.0 - 1.0) * ns;
  r = vec3(tx + nW.zy, nW.x).zyx * fgW.x + vec3(ty + nW.xz, nW.y).xzy * fgW.y + vec3(tz + nW.xy, nW.z) * fgW.z;
  normal = normalize((viewMatrix * vec4(normalize(r), 0.0)).xyz);
}`);
  };
  mat.needsUpdate = true;
}

/** Image-based lighting from the sky HDRI (prefiltered once). */
export function hdriEnvironment(engine, hdr) {
  const rt = engine.pmrem.fromEquirectangular(hdr);
  return rt.texture;
}
