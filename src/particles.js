// GPU particle fields (dust, embers, fireflies) and falling petals.
import * as THREE from 'three';
import { glowSprite } from './textures.js';
import { mulberry32 } from './utils.js';

let sprite = null;
const getSprite = () => {
  if (!sprite) { sprite = glowSprite(64); sprite.userData.shared = true; }
  return sprite;
};

/**
 * Floating particles animated fully in the vertex shader (no CPU work per frame).
 * opts: count, box [w,h,d], center, color, size, speed (rise), wobble, additive, twinkle
 */
export function createParticleField(opts = {}) {
  const {
    count = 400, box = [20, 8, 20], center = [0, 4, 0], color = '#ffd28a', size = 0.08,
    speed = 0.25, wobble = 0.4, opacity = 0.85, twinkle = 1.0, seed = 7, additive = true,
  } = opts;
  const rnd = mulberry32(seed);
  const geo = new THREE.BufferGeometry();
  const pos = new Float32Array(count * 3), rand = new Float32Array(count * 4);
  for (let i = 0; i < count; i++) {
    pos[i * 3] = (rnd() - 0.5) * box[0];
    pos[i * 3 + 1] = rnd() * box[1];
    pos[i * 3 + 2] = (rnd() - 0.5) * box[2];
    rand[i * 4] = rnd(); rand[i * 4 + 1] = rnd(); rand[i * 4 + 2] = rnd(); rand[i * 4 + 3] = 0.4 + rnd() * 0.9;
  }
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('aRand', new THREE.BufferAttribute(rand, 4));
  geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, box[1] / 2, 0), Math.hypot(...box));

  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false,
    blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
    uniforms: {
      uTime: { value: 0 }, uMap: { value: getSprite() }, uColor: { value: new THREE.Color(color) },
      uSize: { value: size }, uHeight: { value: box[1] }, uSpeed: { value: speed }, uWobble: { value: wobble },
      uOpacity: { value: opacity }, uTwinkle: { value: twinkle }, uPixelRatio: { value: 1 },
    },
    vertexShader: /* glsl */`
      attribute vec4 aRand;
      uniform float uTime, uSize, uHeight, uSpeed, uWobble, uPixelRatio, uTwinkle;
      varying float vAlpha;
      void main() {
        vec3 p = position;
        float t = uTime * uSpeed * aRand.w;
        p.y = mod(p.y + t, uHeight);
        p.x += sin(uTime * 0.5 * aRand.w + aRand.x * 6.283) * uWobble;
        p.z += cos(uTime * 0.4 * aRand.w + aRand.y * 6.283) * uWobble;
        float edge = smoothstep(0.0, 0.12, p.y / uHeight) * (1.0 - smoothstep(0.8, 1.0, p.y / uHeight));
        float tw = mix(1.0, 0.5 + 0.5 * sin(uTime * (1.5 + aRand.z * 3.0) + aRand.x * 30.0), uTwinkle);
        vAlpha = edge * tw;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_PointSize = uSize * (0.6 + aRand.z) * uPixelRatio * (300.0 / -mv.z);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */`
      uniform sampler2D uMap; uniform vec3 uColor; uniform float uOpacity;
      varying float vAlpha;
      void main() {
        vec4 s = texture2D(uMap, gl_PointCoord);
        gl_FragColor = vec4(uColor, s.a * vAlpha * uOpacity);
        if (gl_FragColor.a < 0.003) discard;
      }`,
  });
  const points = new THREE.Points(geo, mat);
  points.position.set(...center);
  points.frustumCulled = false;
  points.userData.update = (t, pr) => { mat.uniforms.uTime.value = t; mat.uniforms.uPixelRatio.value = pr; };
  points.userData.baseCount = count;
  return points;
}

/** Scale how many particles are drawn (quality presets) without rebuilding buffers. */
export function setParticleDensity(points, density) {
  const n = Math.max(1, Math.floor(points.userData.baseCount * density));
  points.geometry.setDrawRange(0, n);
}

/** Falling blossom petals: instanced quads animated on the CPU. */
export function createPetals({ count = 140, area = [40, 14, 30], center = [0, 0, 0], color = '#f4b6c8', seed = 13 } = {}) {
  const rnd = mulberry32(seed);
  const geo = new THREE.PlaneGeometry(0.09, 0.06);
  const mat = new THREE.MeshStandardMaterial({ color, side: THREE.DoubleSide, roughness: 0.7, emissive: color, emissiveIntensity: 0.15 });
  const mesh = new THREE.InstancedMesh(geo, mat, count);
  mesh.position.set(...center);
  const state = [];
  for (let i = 0; i < count; i++) {
    state.push({
      x: (rnd() - 0.5) * area[0], y: rnd() * area[1], z: (rnd() - 0.5) * area[2],
      vy: 0.3 + rnd() * 0.5, ph: rnd() * 10, spin: 0.5 + rnd() * 2, drift: 0.3 + rnd() * 0.6,
    });
  }
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3(1, 1, 1), p = new THREE.Vector3();
  mesh.frustumCulled = false;
  mesh.userData.update = (t, _pr, dt = 0.016) => {
    for (let i = 0; i < count; i++) {
      const st = state[i];
      st.y -= st.vy * dt;
      st.x += Math.sin(t * 0.7 + st.ph) * st.drift * dt + 0.25 * dt;
      if (st.y < 0) { st.y = area[1]; st.x = (rnd() - 0.5) * area[0]; }
      if (st.x > area[0] / 2) st.x -= area[0];
      e.set(t * st.spin + st.ph, t * st.spin * 0.7, st.ph);
      q.setFromEuler(e); p.set(st.x, st.y, st.z);
      m.compose(p, q, s); mesh.setMatrixAt(i, m);
    }
    mesh.instanceMatrix.needsUpdate = true;
  };
  mesh.userData.baseCount = count;
  return mesh;
}
