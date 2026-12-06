// Interior ancestral hall at night — character selection & creation stage.
import * as THREE from 'three';
import * as A from './architecture.js';
import * as T from '../textures.js';
import { createFireLight } from '../lighting.js';
import { createParticleField } from '../particles.js';
import { shot } from '../camera.js';

function flame(height = 1.1, width = 0.6, seed = 0) {
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uSeed: { value: seed } },
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: /* glsl */`
      varying vec2 vUv; uniform float uTime, uSeed;
      float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7))) * 43758.5453); }
      float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
        return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
      void main(){
        vec2 uv = vUv;
        float t = uTime * 2.2 + uSeed;
        float n = noise(vec2(uv.x * 4.0, uv.y * 3.0 - t)) * 0.6 + noise(vec2(uv.x * 9.0, uv.y * 7.0 - t * 1.7)) * 0.4;
        float w = (1.0 - uv.y) * 0.5 + 0.05;
        float d = abs(uv.x - 0.5 + (n - 0.5) * 0.25 * uv.y);
        float shape = smoothstep(w, w * 0.2, d) * smoothstep(1.0, 0.25, uv.y + n * 0.35) * smoothstep(0.0, 0.08, uv.y);
        vec3 col = mix(vec3(1.0, 0.35, 0.05), vec3(1.0, 0.85, 0.45), smoothstep(0.2, 0.9, shape));
        gl_FragColor = vec4(col * shape * 1.6, shape);
      }`,
  });
  const g = new THREE.Group();
  for (let i = 0; i < 3; i++) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(width, height), mat);
    p.rotation.y = (i * Math.PI) / 3; p.position.y = height / 2;
    g.add(p);
  }
  g.userData.update = (t) => { mat.uniforms.uTime.value = t; };
  return g;
}

function brazier(M, seed) {
  const g = new THREE.Group();
  const pts = [];
  for (let i = 0; i <= 10; i++) { const t = i / 10; pts.push(new THREE.Vector2(0.15 + Math.pow(t, 0.6) * 0.55, t * 0.5)); }
  const bowl = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), M.brass); bowl.position.y = 1.0; bowl.castShadow = true; g.add(bowl);
  const rim = new THREE.Mesh(new THREE.TorusGeometry(0.7, 0.05, 8, 24), M.gold); rim.rotation.x = Math.PI / 2; rim.position.y = 1.5; g.add(rim);
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2;
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.06, 1.25, 6), M.brass);
    leg.position.set(Math.cos(a) * 0.32, 0.55, Math.sin(a) * 0.32); leg.rotation.z = Math.cos(a) * 0.3; leg.rotation.x = -Math.sin(a) * 0.3;
    g.add(leg);
  }
  const coals = new THREE.Mesh(new THREE.CircleGeometry(0.62, 16), new THREE.MeshBasicMaterial({ color: '#ff6a1a' }));
  coals.rotation.x = -Math.PI / 2; coals.position.y = 1.42; g.add(coals);
  const f = flame(1.3, 0.9, seed); f.position.y = 1.4; g.add(f);
  const light = createFireLight({ color: '#ff8c3a', intensity: 16, distance: 13, position: [0, 2.2, 0], seed });
  g.add(light);
  const embers = createParticleField({ count: 90, box: [0.9, 4, 0.9], center: [0, 1.5, 0], color: '#ffa050', size: 0.07, speed: 1.1, wobble: 0.3, seed: 30 + seed, twinkle: 0.5 });
  g.add(embers);
  return g;
}

/** Ring of glowing glyphs on the dais. */
function runeRingTexture() {
  const s = 1024, c = document.createElement('canvas'); c.width = c.height = s;
  const g = c.getContext('2d'); const cx = s / 2;
  g.strokeStyle = 'rgba(255,214,140,0.9)'; g.fillStyle = 'rgba(255,214,140,0.95)';
  g.lineWidth = 6; g.beginPath(); g.arc(cx, cx, cx * 0.96, 0, Math.PI * 2); g.stroke();
  g.lineWidth = 2; g.beginPath(); g.arc(cx, cx, cx * 0.80, 0, Math.PI * 2); g.stroke();
  g.beginPath(); g.arc(cx, cx, cx * 0.55, 0, Math.PI * 2); g.stroke();
  const glyphs = '乾坤震巽坎離艮兌金木水火土風雲月';
  g.font = `${s * 0.07}px serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
  for (let i = 0; i < glyphs.length; i++) {
    const a = (i / glyphs.length) * Math.PI * 2;
    g.save(); g.translate(cx + Math.cos(a) * cx * 0.88, cx + Math.sin(a) * cx * 0.88); g.rotate(a + Math.PI / 2);
    g.fillText(glyphs[i], 0, 0); g.restore();
  }
  for (let i = 0; i < 8; i++) { // trigram bars
    const a = (i / 8) * Math.PI * 2;
    g.save(); g.translate(cx + Math.cos(a) * cx * 0.67, cx + Math.sin(a) * cx * 0.67); g.rotate(a + Math.PI / 2);
    for (let k = 0; k < 3; k++) { if ((i >> k) & 1) g.fillRect(-36, -18 + k * 14, 72, 7); else { g.fillRect(-36, -18 + k * 14, 30, 7); g.fillRect(6, -18 + k * 14, 30, 7); } }
    g.restore();
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function lightBeam(height = 9, radiusTop = 0.8, radiusBottom = 2.4) {
  const geo = new THREE.CylinderGeometry(radiusTop, radiusBottom, height, 32, 1, true);
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color('#ffe2b0') }, uStrength: { value: 0.22 } },
    vertexShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV;
      void main(){ vUv = uv; vec4 mv = modelViewMatrix * vec4(position,1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec2 vUv; varying vec3 vN; varying vec3 vV; uniform float uTime, uStrength; uniform vec3 uColor;
      void main(){
        float rim = pow(1.0 - abs(dot(vN, vV)), 1.5);
        float fall = smoothstep(0.0, 0.25, vUv.y) * (1.0 - smoothstep(0.85, 1.0, vUv.y));
        float streak = 0.75 + 0.25 * sin(vUv.x * 60.0 + uTime * 0.6) * sin(vUv.x * 23.0 - uTime * 0.4);
        float a = (1.0 - rim) * fall * streak * uStrength;
        gl_FragColor = vec4(uColor * a, a);
      }`,
  });
  const m = new THREE.Mesh(geo, mat);
  m.userData.update = (t) => { mat.uniforms.uTime.value = t; };
  return m;
}

export function createHallEnvironment(engine) {
  const scene = new THREE.Scene();
  const fogColor = new THREE.Color('#120c10');
  scene.fog = new THREE.Fog(fogColor, 14, 60);
  scene.background = fogColor;
  const M = A.createMaterials();

  {
    const envScene = new THREE.Scene();
    envScene.add(A.skyDome({ top: '#1a1010', horizon: '#8a4a22', bottom: '#2a1a10', sunDir: [0, 0.6, 0.8], sunColor: '#ffb070' }));
    scene.environment = engine.pmrem.fromScene(envScene, 0.05).texture;
    scene.environmentIntensity = 0.6;
  }

  // ---------- floor (polished, slightly reflective)
  const fl = T.stoneTiles({ size: 1024, tiles: 4, base: [92, 80, 70], seed: 19, repeat: [6, 9], polish: 0.15 });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(26, 44), new THREE.MeshStandardMaterial({ map: fl.map, bumpMap: fl.bump, bumpScale: 0.8, roughness: 0.28, metalness: 0.1, envMapIntensity: 1.2 }));
  floor.rotation.x = -Math.PI / 2; floor.position.z = -4; floor.receiveShadow = true; scene.add(floor);
  // red carpet runner
  const carpet = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 18), new THREE.MeshStandardMaterial({ map: T.fabric({ color: [110, 22, 20], trim: '#c9a14a', motif: 'clouds', repeat: [1, 6] }), roughness: 0.95 }));
  carpet.rotation.x = -Math.PI / 2; carpet.position.set(0, 0.012, 9); carpet.receiveShadow = true; scene.add(carpet);

  // ---------- dais
  const dais = new THREE.Group();
  const d1 = new THREE.Mesh(new THREE.CylinderGeometry(3.0, 3.2, 0.3, 48), M.block); d1.position.y = 0.15;
  const d2 = new THREE.Mesh(new THREE.CylinderGeometry(2.4, 2.6, 0.25, 48), new THREE.MeshStandardMaterial({ map: fl.map, roughness: 0.25, metalness: 0.15, color: '#b8a898' })); d2.position.y = 0.42;
  d1.receiveShadow = d2.receiveShadow = true; d1.castShadow = true;
  const ring = new THREE.Mesh(new THREE.TorusGeometry(2.5, 0.05, 8, 96), M.gold); ring.rotation.x = Math.PI / 2; ring.position.y = 0.55;
  const runeMat = new THREE.MeshBasicMaterial({ map: runeRingTexture(), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, color: '#ffcf80', opacity: 0.75 });
  const runes = new THREE.Mesh(new THREE.CircleGeometry(2.35, 64), runeMat);
  runes.rotation.x = -Math.PI / 2; runes.position.y = 0.552;
  runes.userData.update = (t) => { runes.rotation.z = t * 0.05; runeMat.opacity = 0.55 + Math.sin(t * 1.3) * 0.15; };
  dais.add(d1, d2, ring, runes);
  for (let i = 0; i < 3; i++) { const st = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.15, 0.4), M.block); st.position.set(0, 0.075 + i * 0.0, 3.2 + i * 0.0); st.receiveShadow = true; if (i === 0) dais.add(st); }
  scene.add(dais);
  const beam = lightBeam(9.5, 0.9, 2.5); beam.position.y = 0.55 + 9.5 / 2; scene.add(beam);

  // ---------- pillars + ceiling + walls
  const pillarZ = [-14, -9.5, -5, -0.5, 4, 8.5, 13];
  for (const z of pillarZ) for (const s of [-1, 1]) {
    const c = A.column(M, 8.2, 0.42); c.position.set(s * 6.5, 0, z); scene.add(c);
  }
  const ceil = new THREE.Mesh(new THREE.BoxGeometry(26, 0.5, 44), M.darkWood); ceil.position.set(0, 10.1, -4); scene.add(ceil);
  for (const z of pillarZ) { const b = new THREE.Mesh(new THREE.BoxGeometry(14, 0.55, 0.5), M.beam); b.position.set(0, 9.5, z); scene.add(b); }
  for (const s of [-1, 1]) { const b = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.55, 30), M.beam); b.position.set(s * 6.5, 9.5, -0.5); scene.add(b); }
  // coffered ceiling panels
  const coffer = new THREE.MeshStandardMaterial({ map: T.fabric({ color: [30, 70, 66], trim: '#c9a14a', motif: 'diamond' }), roughness: 0.7 });
  for (let i = 0; i < pillarZ.length - 1; i++) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(12.5, 4), coffer); p.rotation.x = Math.PI / 2; p.position.set(0, 9.82, pillarZ[i] + 2.25); scene.add(p);
  }
  const wallMat = new THREE.MeshStandardMaterial({ map: T.wood({ color: [58, 30, 20], seed: 44, repeat: [6, 1] }), roughness: 0.8 });
  for (const s of [-1, 1]) {
    const w = new THREE.Mesh(new THREE.BoxGeometry(0.5, 10.5, 44), wallMat); w.position.set(s * 10.5, 5, -4); w.receiveShadow = true; scene.add(w);
    // moonlit lattice windows
    const lat = new THREE.MeshStandardMaterial({ color: '#0d1420', emissive: '#4a6aa8', emissiveIntensity: 0.9 });
    for (const z of [-11.75, -2.75, 6.25]) {
      const win = new THREE.Mesh(new THREE.PlaneGeometry(2.6, 4), lat); win.position.set(s * 10.24, 4.6, z); win.rotation.y = -s * Math.PI / 2; scene.add(win);
      for (let k = -2; k <= 2; k++) {
        const bar = new THREE.Mesh(new THREE.BoxGeometry(0.06, 4, 0.08), M.darkWood); bar.position.set(s * 10.2, 4.6, z + k * 0.5); scene.add(bar);
        const bar2 = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.08, 2.6), M.darkWood); bar2.position.set(s * 10.2, 4.6 + k * 0.8, z); scene.add(bar2);
      }
    }
  }
  // back wall with moon gate opening
  const shape = new THREE.Shape();
  shape.moveTo(-13, 0); shape.lineTo(13, 0); shape.lineTo(13, 10.5); shape.lineTo(-13, 10.5); shape.lineTo(-13, 0);
  const hole = new THREE.Path(); hole.absarc(0, 4.6, 3.8, 0, Math.PI * 2, true); shape.holes.push(hole);
  const backGeo = new THREE.ExtrudeGeometry(shape, { depth: 0.8, bevelEnabled: false, curveSegments: 48 });
  const back = new THREE.Mesh(backGeo, wallMat); back.position.set(0, 0, -17.5); back.receiveShadow = true; scene.add(back);
  const moonRing = new THREE.Mesh(new THREE.TorusGeometry(3.85, 0.18, 12, 72), M.gold); moonRing.position.set(0, 4.6, -16.65); scene.add(moonRing);

  // vista seen through the moon gate
  const vista = new THREE.Group();
  vista.add(A.skyDome({ top: '#05060f', horizon: '#2a3358', bottom: '#0a0a12', sunDir: [0, 0.25, -1], sunColor: '#c8d8ff', stars: 1, radius: 400 }));
  const moon = new THREE.Mesh(new THREE.CircleGeometry(9, 48), new THREE.MeshBasicMaterial({ color: '#f4ecd6', fog: false }));
  moon.position.set(6, 34, -160); vista.add(moon);
  const halo = new THREE.Mesh(new THREE.CircleGeometry(22, 48), new THREE.MeshBasicMaterial({ color: '#8aa0d8', transparent: true, opacity: 0.12, fog: false, depthWrite: false }));
  halo.position.set(6, 34, -161); vista.add(halo);
  const mtn = A.mountainRing({ radius: 120, height: 34, color: '#1d2338', seed: 21, arc: Math.PI * 0.9, start: -Math.PI * 0.95, segments: 120 });
  mtn.material = new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, side: THREE.DoubleSide }); vista.add(mtn);
  const mtn2 = A.mountainRing({ radius: 190, height: 60, color: '#2c3552', seed: 5, arc: Math.PI * 0.9, start: -Math.PI * 0.95, segments: 120 });
  mtn2.material = new THREE.MeshBasicMaterial({ vertexColors: true, fog: false, side: THREE.DoubleSide }); vista.add(mtn2);
  scene.add(vista);

  // ---------- banners hanging between pillars
  const bannerColors = [['#7a1a14', '武'], ['#1a2a4a', '義'], ['#1d4a3a', '智'], ['#7a1a14', '勇']];
  [-9.5, -5, -0.5, 4].forEach((z, i) => {
    for (const s of [-1, 1]) {
      const [c, gl] = bannerColors[(i + (s > 0 ? 1 : 0)) % bannerColors.length];
      const b = new THREE.Mesh(new THREE.PlaneGeometry(1.3, 4.2, 1, 8), new THREE.MeshStandardMaterial({ map: T.banner({ color: c, glyph: gl }), side: THREE.DoubleSide, roughness: 0.8 }));
      b.position.set(s * 8.6, 6.6, z + 2.25); b.rotation.y = -s * Math.PI / 2; scene.add(b);
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.6, 6), M.gold); rod.rotation.x = Math.PI / 2; rod.rotation.z = Math.PI / 2;
      rod.position.set(s * 8.6, 8.75, z + 2.25); rod.rotation.set(0, 0, Math.PI / 2); rod.rotation.y = -s * Math.PI / 2; scene.add(rod);
    }
  });
  // hanging lanterns in the nave
  [-9, -3, 3, 9].forEach((z, i) => {
    for (const s of [-1, 1]) {
      const hl = A.hangingLantern(M, { seed: i * 2 + s, rope: 1.6, light: false });
      hl.position.set(s * 3.6, 9.8, z); scene.add(hl);
    }
  });

  // ---------- braziers & statues
  [[-3.8, 1.2], [3.8, 1.2], [-4.5, -6], [4.5, -6]].forEach(([x, z], i) => {
    const b = brazier(M, i * 1.7); b.position.set(x, 0, z);
    if (i > 1) b.children.forEach((c) => { if (c.isPointLight) c.userData.optional = true; });
    scene.add(b);
  });
  for (const s of [-1, 1]) { // guardian plinths with bronze vessels
    const pl = new THREE.Mesh(new THREE.BoxGeometry(1.4, 1.2, 1.4), M.block); pl.position.set(s * 4.2, 0.6, -13.5); pl.castShadow = true; scene.add(pl);
    const v = A.incenseBurner(M); v.scale.setScalar(0.7); v.position.set(s * 4.2, 1.2, -13.5); scene.add(v);
  }

  // ---------- key lighting
  scene.add(new THREE.HemisphereLight('#6a5a7a', '#2a1810', 0.55));
  const spot = new THREE.SpotLight('#ffe0b0', 75, 22, Math.PI / 7, 0.55, 1.6);
  spot.position.set(0, 9.8, 0.6); spot.target.position.set(0, 0, 0);
  spot.castShadow = true; spot.shadow.mapSize.set(2048, 2048); spot.shadow.bias = -0.0003; spot.shadow.normalBias = 0.02;
  spot.userData.isShadowCaster = true;
  scene.add(spot, spot.target);
  const rim = new THREE.DirectionalLight('#6f8fe0', 1.5); rim.position.set(-3, 6, -10); scene.add(rim);
  const rim2 = new THREE.DirectionalLight('#ffb070', 0.6); rim2.position.set(5, 3, -6); scene.add(rim2);
  const front = new THREE.PointLight('#ffd6a8', 3.5, 9, 2); front.position.set(0, 2.2, 4.5); scene.add(front);

  // ---------- atmosphere
  scene.add(createParticleField({ count: 380, box: [4.5, 9, 4.5], center: [0, 0.5, 0], color: '#ffe8c0', size: 0.05, speed: 0.08, wobble: 0.5, seed: 77, twinkle: 0.8 }));
  scene.add(createParticleField({ count: 400, box: [18, 9, 30], center: [0, 0.2, -3], color: '#ffd2a0', size: 0.045, speed: 0.06, wobble: 0.8, seed: 78, opacity: 0.5 }));

  // directional shadow helper for spot uses quality shadowSize too — handled by applyLightQuality via isShadowCaster (spot is not directional, so set here)
  const shots = {
    // the character stands on the dais, whose top is at y = 0.555
    entry:  shot([0, 5.0, 16], [0, 2.6, 0], 46, { drift: { amp: 0.05, speed: 0.1, orbit: 0 } }),
    select: shot([0, 2.05, 6.6], [0, 1.5, 0], 38, { drift: { amp: 0.05, speed: 0.15, orbit: 0 }, arc: 0.2 }),
    create: shot([0, 1.95, 4.5], [0, 1.45, 0], 36, { drift: { amp: 0.03, speed: 0.15, orbit: 0 }, arc: 0.1 }),
    face:   shot([0, 2.28, 1.6], [0, 2.17, 0], 32, { drift: { amp: 0.008, speed: 0.15, orbit: 0 }, arc: 0.0 }),
    start:  shot([0, 2.6, 2.4], [0, 2.2, -16], 50, { arc: 0.3 }),
  };

  return { name: 'hall', scene, shots, dais };
}
