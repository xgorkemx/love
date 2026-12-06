// Outdoor temple courtyard at golden hour — backdrop for the main menu and server list.
import * as THREE from 'three';
import * as A from './architecture.js';
import * as T from '../textures.js';
import { createSun, createFireLight } from '../lighting.js';
import { createParticleField, createPetals } from '../particles.js';
import { shot } from '../camera.js';

export function createTempleEnvironment(engine) {
  const scene = new THREE.Scene();
  const fogColor = new THREE.Color('#c98a64');
  scene.fog = new THREE.FogExp2(fogColor, 0.0055);
  scene.background = fogColor;
  const M = A.createMaterials();

  // ---------- sky + environment lighting
  const sunDir = new THREE.Vector3(-0.92, 0.16, -0.36).normalize();
  const sky = A.skyDome({ top: '#26244a', horizon: '#e39a62', bottom: '#5a3a30', sunDir: sunDir.toArray(), sunColor: '#ffd59a' });
  scene.add(sky);
  {
    const envScene = new THREE.Scene();
    envScene.add(A.skyDome({ top: '#4a4a7a', horizon: '#f0b07a', bottom: '#4a3428', sunDir: sunDir.toArray() }));
    scene.environment = engine.pmrem.fromScene(envScene, 0.04).texture;
    scene.environmentIntensity = 0.55;
  }

  const sun = createSun({ color: '#ffc88a', intensity: 3.2, position: sunDir.clone().multiplyScalar(60).toArray(), area: 34 });
  scene.add(sun, sun.target);
  scene.add(new THREE.HemisphereLight('#9fb0d8', '#5a3a26', 0.9));
  const fill = new THREE.DirectionalLight('#7f8fc8', 0.5); fill.position.set(20, 15, 30); scene.add(fill);

  // ---------- ground
  scene.add(A.terrain({ size: 700, color: '#5d5340', far: '#5c4a48', flat: 34 }));
  const plazaTex = T.stoneTiles({ size: 512, tiles: 4, base: [150, 140, 124], seed: 8, repeat: [10, 12] });
  const plaza = new THREE.Mesh(new THREE.PlaneGeometry(46, 56), new THREE.MeshStandardMaterial({ map: plazaTex.map, bumpMap: plazaTex.bump, bumpScale: 1.5, roughness: 0.78 }));
  plaza.rotation.x = -Math.PI / 2; plaza.position.set(0, 0.01, -6); plaza.receiveShadow = true;
  scene.add(plaza);
  const pathTex = T.stoneTiles({ size: 512, tiles: 2, base: [110, 102, 92], seed: 12, repeat: [1, 10] });
  const path = new THREE.Mesh(new THREE.PlaneGeometry(5, 50), new THREE.MeshStandardMaterial({ map: pathTex.map, bumpMap: pathTex.bump, bumpScale: 2, roughness: 0.7 }));
  path.rotation.x = -Math.PI / 2; path.position.set(0, 0.02, -4); path.receiveShadow = true;
  scene.add(path);
  // low perimeter wall
  for (const [x, z, w, d] of [[-23, -6, 0.8, 56], [23, -6, 0.8, 56]]) {
    const wall = new THREE.Mesh(new THREE.BoxGeometry(w, 1.6, d), M.block); wall.position.set(x, 0.8, z);
    wall.castShadow = wall.receiveShadow = true; scene.add(wall);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(w + 0.6, 0.25, d), M.roof); cap.position.set(x, 1.72, z); scene.add(cap);
  }

  // ---------- buildings
  const hall = A.templeHall(M, { w: 16, d: 10, colH: 4.4, roofH: 3.4, tiers: 2 });
  hall.position.set(0, 0, -26); scene.add(hall);
  for (const s of [-1, 1]) {
    const side = A.templeHall(M, { w: 10, d: 7, colH: 3.6, roofH: 2.6, tiers: 1, roofMat: M.roofGreen });
    side.position.set(s * 17, 0, -10); side.rotation.y = -s * Math.PI / 2; scene.add(side);
  }
  const gate = A.gateway(M, { w: 12, h: 7 });
  gate.position.set(0, 0, 8); scene.add(gate);
  const pag = A.pagoda(M, { tiers: 7, base: 5.5 });
  pag.position.set(34, 0, -58); scene.add(pag);
  const pag2 = A.pagoda(M, { tiers: 5, base: 4.2, roofMat: M.roof });
  pag2.position.set(-46, 0, -80); scene.add(pag2);

  const burner = A.incenseBurner(M); burner.position.set(0, 0, -10); scene.add(burner);
  const steleMat = new THREE.MeshStandardMaterial({ map: T.stele({}), roughness: 0.9 });
  for (const s of [-1, 1]) {
    const st = new THREE.Mesh(new THREE.BoxGeometry(1.4, 3, 0.4), [M.block, M.block, M.block, M.block, steleMat, steleMat]);
    st.position.set(s * 8.5, 1.9, -16); st.castShadow = true; scene.add(st);
    const turtle = new THREE.Mesh(new THREE.BoxGeometry(2, 0.5, 1.2), M.block); turtle.position.set(s * 8.5, 0.25, -16); scene.add(turtle);
  }

  // ---------- lanterns, banners
  let seed = 0;
  for (const z of [4, -2, -8, -14, -20]) {
    for (const s of [-1, 1]) {
      const l = A.stoneLantern(M, { light: z === -2 || z === -14, seed: seed++ });
      l.position.set(s * 4, 0, z); scene.add(l);
    }
  }
  for (const x of [-4.5, -1.6, 1.6, 4.5]) {
    const hl = A.hangingLantern(M, { seed: x, rope: 0.6, light: Math.abs(x) < 2 });
    hl.position.set(x, 7.55, 8.3); scene.add(hl);
  }
  for (const x of [-6.5, -2.2, 2.2, 6.5]) {
    const hl = A.hangingLantern(M, { seed: x * 3, rope: 0.5 });
    hl.position.set(x, 6.6, -20.6); scene.add(hl);
  }
  [[-10, -2, '#8e1f16', '商'], [10, -2, '#1f4e7a', '路'], [-10, -18, '#1f5e48', '玉'], [10, -18, '#8e1f16', '旅']].forEach(([x, z, c, gl], i) => {
    const b = A.bannerPole(M, { color: c, glyph: gl, height: 7.5, seed: i * 2.1, side: x > 0 ? -1 : 1 });
    b.position.set(x, 0, z); scene.add(b);
  });
  const fire = createFireLight({ color: '#ff8a3a', intensity: 14, distance: 12, position: [0, 2.6, -10], seed: 3 });
  scene.add(fire);

  // ---------- vegetation + scenery
  const pines = [], blossoms = [];
  for (let i = 0; i < 46; i++) {
    const a = (i / 46) * Math.PI * 2, r = 36 + (i % 5) * 6;
    pines.push([Math.cos(a) * r, 0, Math.sin(a) * r - 10]);
  }
  for (const [x, z] of [[-13, 2], [13, 2], [-12, -21], [12, -21], [-20, -30], [20, -30], [-28, 0], [28, 0]]) blossoms.push([x, 0, z]);
  scene.add(A.trees(pines, { kind: 'pine', seed: 4 }));
  scene.add(A.trees(blossoms, { kind: 'blossom', seed: 9 }));
  scene.add(A.mountainRing({ radius: 170, height: 32, color: '#3e3040', seed: 3, segments: 220 }));
  scene.add(A.mountainRing({ radius: 290, height: 70, color: '#4e4258', seed: 8, segments: 220 }));
  scene.add(A.mountainRing({ radius: 420, height: 120, color: '#5e5470', seed: 13, segments: 220 }));

  // ---------- particles
  scene.add(createParticleField({ count: 500, box: [50, 14, 50], center: [0, 0, -8], color: '#ffd8a0', size: 0.09, speed: 0.18, wobble: 0.6, seed: 2 }));
  scene.add(createParticleField({ count: 160, box: [3, 6, 3], center: [0, 1.9, -10], color: '#ff9b4a', size: 0.12, speed: 0.9, wobble: 0.25, seed: 5, twinkle: 0.4 }));
  scene.add(createParticleField({ count: 60, box: [2, 7, 2], center: [0, 2.2, -10], color: '#b9a898', size: 0.9, speed: 0.35, wobble: 0.7, seed: 6, opacity: 0.08, additive: false, twinkle: 0 }));
  scene.add(createPetals({ count: 180, area: [50, 14, 40], center: [0, 0, -6] }));

  const shots = {
    intro:   shot([0, 15, 44], [0, 6, -26], 50, { drift: { amp: 0.2, speed: 0.1, orbit: 0 } }),
    login:   shot([0, 3.2, 3], [0, 7.2, -26], 50, { drift: { amp: 0.25, speed: 0.12, orbit: 0 } }),
    loginB:  shot([-9, 4.2, 0], [3, 6.8, -26], 48),
    loginC:  shot([8, 2.6, -3], [-2, 8, -26], 50),
    servers: shot([10, 6, 4], [30, 14, -58], 48, { drift: { amp: 0.3, speed: 0.1, orbit: 0 } }),
  };

  return {
    name: 'temple',
    scene,
    shots,
    cinematic: ['login', 'loginB', 'loginC'],
  };
}
