// The sea south of the continent: one large animated surface that follows the
// player. Vertices near the camera carry four Gerstner waves (damped in shallow
// water); the fragment shader reads a sea-bed depth texture baked from the
// heightfield for depth colour, transparency and shoreline foam, scrolls two
// normal maps for small ripples, and lets the standard PBR lighting add sun
// glints and HDRI reflections. Under the surface the fog turns deep blue.
import * as THREE from 'three';
import { WORLD } from './terrain.js';
import { SEA_LEVEL } from '../logic/geography.js';

const uTime = { value: 0 };

function noiseNormalMap(size = 256, seed = 1) {
  // tileable height from a sum of periodic waves, then a normal map from its gradient
  const hgt = new Float32Array(size * size), TAU = Math.PI * 2;
  const waves = [];
  let s = seed;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  for (let i = 0; i < 28; i++) {
    const kx = Math.round((rnd() - 0.5) * 2 * (2 + i * 0.7)), kz = Math.round((rnd() - 0.5) * 2 * (2 + i * 0.7));
    if (!kx && !kz) continue;
    waves.push([kx, kz, rnd() * TAU, 1 / (1 + Math.hypot(kx, kz) * 0.6)]);
  }
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let v = 0;
    for (const [kx, kz, ph, a] of waves) v += Math.sin((kx * x + kz * y) / size * TAU + ph) * a;
    hgt[y * size + x] = v;
  }
  const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const l = hgt[y * size + ((x + size - 1) % size)], r = hgt[y * size + ((x + 1) % size)];
    const u = hgt[((y + size - 1) % size) * size + x], d = hgt[((y + 1) % size) * size + x];
    const nx = (l - r) * 1.6, ny = (u - d) * 1.6, nz = 1, L = Math.hypot(nx, ny, nz);
    const k = (y * size + x) * 4;
    data[k] = (nx / L * 0.5 + 0.5) * 255; data[k + 1] = (ny / L * 0.5 + 0.5) * 255; data[k + 2] = (nz / L * 0.5 + 0.5) * 255; data[k + 3] = 255;
  }
  const t = new THREE.DataTexture(data, size, size);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
  t.needsUpdate = true;
  return t;
}

/** Sea-bed depth (R, metres × 6) and sea mask (G) over the world at 5 m. */
function bedTexture(hf) {
  const cell = 5, nx = Math.ceil(WORLD.sizeX / cell), nz = Math.ceil(WORLD.sizeZ / cell);
  const data = new Uint8Array(nx * nz * 4);
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x = WORLD.x0 + i * cell, z = WORLD.z0 + j * cell;
    const g = hf.ground(x, z), sea = z > 420 && hf.waterAt(x, z) === SEA_LEVEL;
    const k = (j * nx + i) * 4;
    data[k] = Math.max(0, Math.min(255, (SEA_LEVEL - g + 2) * 6));
    data[k + 1] = sea ? 255 : 0;
    data[k + 2] = 0; data[k + 3] = 255;
  }
  const t = new THREE.DataTexture(data, nx, nz);
  t.magFilter = t.minFilter = THREE.LinearFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  t.needsUpdate = true;
  return t;
}

/** Non-uniform grid: dense under the player, coarse towards the horizon. */
function oceanGeometry(N = 200, R = 7000, p = 3) {
  const g = new THREE.BufferGeometry(), pos = new Float32Array((N + 1) * (N + 1) * 3), idx = [];
  const map = (u) => Math.sign(u) * R * Math.abs(u) ** p;
  for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) {
    const k = (j * (N + 1) + i) * 3;
    pos[k] = map(i / N * 2 - 1); pos[k + 1] = 0; pos[k + 2] = map(j / N * 2 - 1);
  }
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { const a = j * (N + 1) + i, b = a + N + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(pos.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  g.setIndex(idx);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), R * 1.5);
  return g;
}

const WAVES = /* glsl */`
uniform float uTime; uniform sampler2D tBed; uniform vec4 uBedRect; uniform vec3 uCam;
// Gerstner waves: direction (xy), steepness, wavelength
const vec4 W0 = vec4(0.94, 0.34, 0.22, 34.0);
const vec4 W1 = vec4(0.62, 0.78, 0.18, 21.0);
const vec4 W2 = vec4(0.99, -0.12, 0.14, 13.0);
const vec4 W3 = vec4(0.30, 0.95, 0.10, 7.5);
vec3 gerstner(vec4 w, vec2 p, float amp, inout vec3 tang, inout vec3 bin) {
  float k = 6.28318 / w.w, c = sqrt(9.8 / k), f = k * (dot(w.xy, p) - c * uTime * 0.55);
  float a = w.z / k * amp;
  tang += vec3(-w.x * w.x * w.z * amp * sin(f), w.x * w.z * amp * cos(f), -w.x * w.y * w.z * amp * sin(f));
  bin += vec3(-w.x * w.y * w.z * amp * sin(f), w.y * w.z * amp * cos(f), -w.y * w.y * w.z * amp * sin(f));
  return vec3(w.x * a * cos(f), a * sin(f), w.y * a * cos(f));
}
vec2 bedAt(vec2 p) {
  vec2 uv = (p - uBedRect.xy) / uBedRect.zw;
  if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return vec2(40.0, p.y > 1150.0 ? 1.0 : 0.0);
  vec4 b = texture2D(tBed, uv);
  return vec2(b.r * 255.0 / 6.0 - 2.0, b.g);
}
`;

export function createOcean(hf, scene, camera) {
  const bed = bedTexture(hf), n1 = noiseNormalMap(256, 7), n2 = noiseNormalMap(256, 31);
  const mat = new THREE.MeshStandardMaterial({ color: '#1d5d78', roughness: 0.06, metalness: 0.0, transparent: true, envMapIntensity: 1.1 });
  mat.name = 'ocean';
  const uni = {
    uTime, tBed: { value: bed }, uBedRect: { value: new THREE.Vector4(WORLD.x0, WORLD.z0, Math.ceil(WORLD.sizeX / 5) * 5, Math.ceil(WORLD.sizeZ / 5) * 5) },
    uCam: { value: new THREE.Vector3() }, tN1: { value: n1 }, tN2: { value: n2 },
    uShallow: { value: new THREE.Color('#3fa5a2') }, uDeep: { value: new THREE.Color('#0c3550') }, uFoam: { value: new THREE.Color('#f4fbff') },
  };
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uni);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\n' + WAVES + '\nvarying vec3 vOcW; varying float vOcCrest;')
      .replace('#include <begin_vertex>', /* glsl */`
        vec3 transformed = vec3(position);
        vec4 ocW = modelMatrix * vec4(position, 1.0);
        float ocD = length(ocW.xz - uCam.xz);
        vec2 ocBed = bedAt(ocW.xz);
        float ocAmp = smoothstep(380.0, 60.0, ocD) * mix(0.25, 1.0, smoothstep(0.5, 9.0, ocBed.x)) * mix(0.15, 1.0, ocBed.y);
        vec3 ocT = vec3(1.0, 0.0, 0.0), ocB = vec3(0.0, 0.0, 1.0);
        vec3 ocP = gerstner(W0, ocW.xz, ocAmp, ocT, ocB) + gerstner(W1, ocW.xz, ocAmp, ocT, ocB) + gerstner(W2, ocW.xz, ocAmp, ocT, ocB) + gerstner(W3, ocW.xz, ocAmp, ocT, ocB);
        transformed += ocP;
        vOcCrest = ocP.y;
        vOcW = (modelMatrix * vec4(transformed, 1.0)).xyz;`)
      .replace('#include <beginnormal_vertex>', /* glsl */`
        vec3 objectNormal = vec3(0.0, 1.0, 0.0);
        {
          vec4 ocW0 = modelMatrix * vec4(position, 1.0);
          float ocD0 = length(ocW0.xz - uCam.xz);
          vec2 ocBed0 = bedAt(ocW0.xz);
          float ocA0 = smoothstep(380.0, 60.0, ocD0) * mix(0.25, 1.0, smoothstep(0.5, 9.0, ocBed0.x)) * mix(0.15, 1.0, ocBed0.y);
          vec3 t0 = vec3(1.0, 0.0, 0.0), b0 = vec3(0.0, 0.0, 1.0);
          gerstner(W0, ocW0.xz, ocA0, t0, b0); gerstner(W1, ocW0.xz, ocA0, t0, b0); gerstner(W2, ocW0.xz, ocA0, t0, b0); gerstner(W3, ocW0.xz, ocA0, t0, b0);
          objectNormal = normalize(cross(b0, t0));
        }
        #ifdef USE_TANGENT
        vec3 objectTangent = vec3(1.0, 0.0, 0.0);
        #endif`);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uTime; uniform sampler2D tBed; uniform vec4 uBedRect; uniform sampler2D tN1; uniform sampler2D tN2; uniform vec3 uShallow; uniform vec3 uDeep; uniform vec3 uFoam;\nvarying vec3 vOcW; varying float vOcCrest;\n' + `
        vec2 bedAtF(vec2 p) {
          vec2 uv = (p - uBedRect.xy) / uBedRect.zw;
          if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) return vec2(40.0, p.y > 1150.0 ? 1.0 : 0.0);
          vec4 b = texture2D(tBed, uv);
          return vec2(b.r * 255.0 / 6.0 - 2.0, b.g);
        }`)
      .replace('#include <map_fragment>', /* glsl */`
        vec2 ocBed = bedAtF(vOcW.xz);
        if (ocBed.y < 0.5) discard;              // not the sea (inland lakes keep their own water)
        float ocDepth = max(0.0, ocBed.x + vOcCrest);
        float ocDist = length(vOcW - cameraPosition);
        vec3 ocCol = mix(uShallow, uDeep, smoothstep(0.0, 14.0, ocDepth));
        // shoreline foam: bands that run up the beach, broken by the ripple texture
        float ocN = texture2D(tN2, vOcW.xz * 0.045 + vec2(uTime * 0.01, 0.0)).r;
        float ocBand = 0.5 + 0.5 * sin(ocDepth * 5.0 - uTime * 1.6 + ocN * 6.0);
        float ocFoam = smoothstep(1.6, 0.0, ocDepth) * (0.35 + 0.65 * ocBand) * smoothstep(0.42, 0.6, ocN + ocBand * 0.2);
        ocFoam = max(ocFoam, smoothstep(0.55, 0.95, vOcCrest) * smoothstep(0.45, 0.7, ocN) * 0.7);
        ocFoam *= smoothstep(600.0, 150.0, ocDist);
        diffuseColor.rgb = mix(ocCol, uFoam, ocFoam);
        diffuseColor.a = mix(clamp(0.5 + ocDepth * 0.12, 0.5, 0.97), 1.0, ocFoam) * smoothstep(-0.05, 0.25, ocDepth + 0.25);`)
      .replace('#include <normal_fragment_maps>', /* glsl */`
        {
          vec3 n1 = texture2D(tN1, vOcW.xz * 0.06 + vec2(uTime * 0.018, uTime * 0.011)).xyz * 2.0 - 1.0;
          vec3 n2 = texture2D(tN2, vOcW.xz * 0.021 - vec2(uTime * 0.009, -uTime * 0.014)).xyz * 2.0 - 1.0;
          vec3 nm = normalize(vec3((n1.xy + n2.xy) * 0.35 * mix(1.0, 0.35, smoothstep(80.0, 700.0, ocDist)), 1.0));
          vec3 wn = normalize((vec4(normal, 0.0) * viewMatrix).xyz);            // world-space geometric normal
          vec3 wt = normalize(cross(vec3(0.0, 0.0, 1.0), wn)), wb = cross(wn, wt);
          vec3 w = normalize(wt * nm.x + wb * nm.y + wn * nm.z);
          normal = normalize((viewMatrix * vec4(w, 0.0)).xyz);
        }`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(roughness, 0.6, ocFoam);');
  };
  mat.customProgramCacheKey = () => 'ocean1';
  const mesh = new THREE.Mesh(oceanGeometry(), mat);
  mesh.name = 'ocean';
  mesh.position.y = SEA_LEVEL;
  mesh.renderOrder = 1;
  mesh.receiveShadow = true;
  mesh.frustumCulled = false;
  mesh.userData.noBatch = true;
  scene.add(mesh);

  const underwater = { on: false, color: new THREE.Color('#0e4a5e') };
  return {
    mesh, bed,
    /** Follow the camera; returns true while the camera is under the sea. */
    update(t) {
      uTime.value = t;
      const c = camera.position;
      mesh.position.x = Math.round(c.x / 8) * 8; mesh.position.z = Math.round(c.z / 8) * 8;
      uni.uCam.value.copy(c);
      const inSea = c.z > 1150 || (c.z > 420 && hf.inBounds(c.x, c.z) && hf.waterAt(c.x, c.z) === SEA_LEVEL);
      underwater.on = inSea && c.y < SEA_LEVEL - 0.15;
      return underwater.on;
    },
    /** Push the underwater look onto the scene fog (call after the sky has set it). */
    applyFog(fog) {
      if (!underwater.on || !fog) return;
      fog.color.copy(underwater.color);
      if (fog.density !== undefined) fog.density = 0.045;
    },
  };
}
