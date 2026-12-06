// Water surfaces: flowing rivers (ribbons that follow the baked water profile),
// lakes, the Mirewood swamp, the Pine Falls waterfall with mist, and lava pools.
import * as THREE from 'three';
import { RIVER_DATA, SWAMP_LEVEL, fbm } from './terrain.js';
import { LAKES, ZONES } from '../logic/zones.js';
import { createParticleField } from '../particles.js';

const uTime = { value: 0 };

function rippleTexture() {
  const S = 128, c = document.createElement('canvas'); c.width = c.height = S;
  const g = c.getContext('2d'), img = g.createImageData(S, S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const a = x / S * Math.PI * 2, b = y / S * Math.PI * 2;
    const v = Math.sin(a * 3 + Math.sin(b * 2) * 1.5) * 0.5 + Math.sin(b * 5 + Math.cos(a * 2)) * 0.3 + Math.sin((a + b) * 7) * 0.2;
    const k = (y * S + x) * 4;
    img.data[k] = 128 + v * 40; img.data[k + 1] = 128 + Math.cos(a * 4 + b) * 40; img.data[k + 2] = 255; img.data[k + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/** Shared animated water material; `flow` scrolls the normal map along uv.y. */
export function waterMaterial({ color = '#2f6f86', opacity = 0.86, flow = 0, roughness = 0.12 } = {}) {
  const normal = rippleTexture();
  const m = new THREE.MeshStandardMaterial({ color, roughness, metalness: 0.15, transparent: true, opacity, normalMap: normal, normalScale: new THREE.Vector2(0.35, 0.35), depthWrite: false });
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = uTime;
    sh.uniforms.uFlow = { value: flow };
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nuniform float uTime; uniform float uFlow;')
      .replace('#include <uv_vertex>', '#include <uv_vertex>\n#ifdef USE_NORMALMAP\n vNormalMapUv += vec2(sin(uTime * 0.1) * 0.05, -uTime * uFlow);\n#endif');
  };
  return m;
}

export function buildWater(hf, scene) {
  const group = new THREE.Group(); group.name = 'water';
  const river = waterMaterial({ flow: 0.35, color: '#2c6a7e' });
  const brook = waterMaterial({ flow: 0.6, color: '#3a7f8a', opacity: 0.8 });
  // ---------------- rivers
  for (const r of RIVER_DATA) {
    const P = r.pts, verts = [], uvs = [], idx = [];
    let acc = 0;
    for (let i = 0; i < P.length; i++) {
      const [x, z] = P[i], a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)];
      let tx = b[0] - a[0], tz = b[1] - a[1]; const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
      if (i) acc += Math.hypot(x - P[i - 1][0], z - P[i - 1][1]);
      const hw = r.width / 2 + 3, y = r.levels[i];
      verts.push(x - tz * hw, y, z + tx * hw, x + tz * hw, y, z - tx * hw);
      uvs.push(0, acc / 12, r.width / 12, acc / 12);
      if (i < P.length - 1) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
    g.setIndex(idx); g.computeVertexNormals();
    // normals may point down depending on direction; force up
    const n = g.attributes.normal; for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, 1, 0);
    const m = new THREE.Mesh(g, r.width > 10 ? river : brook);
    m.receiveShadow = true; m.renderOrder = 1;
    group.add(m);
  }
  // ---------------- lakes
  const lake = waterMaterial({ color: '#2e6a82' });
  for (const l of LAKES) {
    const y = hf.waterAt(l.x, l.z);
    const m = new THREE.Mesh(new THREE.CircleGeometry(l.r + 7, 56), lake);
    m.rotation.x = -Math.PI / 2; m.position.set(l.x, y, l.z); m.renderOrder = 1;
    group.add(m);
  }
  // ---------------- swamp
  const sw = ZONES.find((z) => z.style === 'swamp');
  if (sw) {
    const m = new THREE.Mesh(new THREE.CircleGeometry(sw.r * 1.25, 64), waterMaterial({ color: '#3d4a2c', opacity: 0.9, roughness: 0.3 }));
    m.rotation.x = -Math.PI / 2; m.position.set(sw.x, SWAMP_LEVEL, sw.z); m.renderOrder = 1;
    group.add(m);
    group.add(createParticleField({ count: 160, box: [sw.r * 1.8, 6, sw.r * 1.8], center: [sw.x, 3, sw.z], color: '#b8ff9a', size: 0.12, speed: 0.15, wobble: 1.5, seed: 77, opacity: 0.7 }));
  }
  // ---------------- Pine Falls: a sheet of falling water from the plateau lip into the pool
  const falls = RIVER_DATA.find((r) => r.id === 'falls');
  if (falls) {
    // find the steepest drop along the profile
    let bi = 0, bd = 0;
    for (let i = 0; i < falls.levels.length - 1; i++) { const d = falls.levels[i] - falls.levels[i + 1]; if (d > bd) { bd = d; bi = i; } }
    const [x0, z0] = falls.pts[bi], [x1, z1] = falls.pts[bi + 1];
    const top = falls.levels[bi] + 0.2, bottom = falls.levels[bi + 1];
    const tex = fallTexture();
    const mat = new THREE.MeshStandardMaterial({ map: tex, color: '#dff4ff', transparent: true, opacity: 0.85, roughness: 0.2, side: THREE.DoubleSide, depthWrite: false, emissive: '#3a6070', emissiveIntensity: 0.3 });
    const h = Math.max(4, top - bottom);
    const sheet = new THREE.Mesh(new THREE.PlaneGeometry(falls.width + 1, h, 1, 8), mat);
    // slight outward bulge
    const pa = sheet.geometry.attributes.position;
    for (let i = 0; i < pa.count; i++) { const t = (pa.getY(i) + h / 2) / h; pa.setZ(i, Math.sin((1 - t) * Math.PI * 0.5) * 1.5); }
    sheet.position.set((x0 + x1) / 2, bottom + h / 2, (z0 + z1) / 2);
    sheet.lookAt(x1, bottom + h / 2, z1);
    sheet.renderOrder = 2;
    sheet.userData.update = (t) => { tex.offset.y = t * 1.4; };
    group.add(sheet);
    group.add(createParticleField({ count: 120, box: [falls.width + 6, 4, 8], center: [x1, bottom + 1.5, z1], color: '#ffffff', size: 0.5, speed: 0.6, wobble: 1.2, seed: 31, opacity: 0.25, additive: false }));
    group.userData.waterfall = { x: x1, z: z1, y: bottom };
  }
  // ---------------- lava pools in the Ember Basin
  const em = ZONES.find((z) => z.style === 'volcanic');
  if (em) {
    const lava = new THREE.MeshStandardMaterial({ color: '#ff5a1a', emissive: '#ff4a10', emissiveIntensity: 2.2, roughness: 0.6 });
    for (let i = 0; i < 9; i++) {
      const a = i * 2.4, d = 30 + (i * 37) % 90, x = em.x + Math.cos(a) * d, z = em.z + Math.sin(a) * d;
      const r = 4 + (i % 3) * 2.5;
      let lo = Infinity; for (let k = 0; k < 8; k++) lo = Math.min(lo, hf.ground(x + Math.cos(k) * r, z + Math.sin(k) * r));
      const m = new THREE.Mesh(new THREE.CircleGeometry(r, 20), lava);
      m.rotation.x = -Math.PI / 2; m.position.set(x, lo + 0.25, z);
      group.add(m);
    }
    group.add(createParticleField({ count: 200, box: [em.r * 2, 14, em.r * 2], center: [em.x, 6, em.z], color: '#ff8a3a', size: 0.08, speed: 0.4, wobble: 1, seed: 55, opacity: 0.8 }));
  }
  group.userData.update = (t) => { uTime.value = t; };
  scene.add(group);
  return group;
}

function fallTexture() {
  const c = document.createElement('canvas'); c.width = 64; c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#9fc8d8'; g.fillRect(0, 0, 64, 256);
  for (let i = 0; i < 90; i++) {
    const x = Math.random() * 64, y = Math.random() * 256, l = 20 + Math.random() * 60;
    g.strokeStyle = `rgba(255,255,255,${0.3 + Math.random() * 0.6})`; g.lineWidth = 1 + Math.random() * 2;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + (Math.random() - 0.5) * 3, y + l); g.stroke();
  }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
export { fbm };
