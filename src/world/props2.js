// Phase 4 props: western architecture, plazas, settlements, ruins, bridges,
// portals and interactive objects. Everything faces +z and stands on y = 0.
import * as THREE from 'three';
import * as T from '../textures.js';
import { mulberry32 } from '../utils.js';
import { createFireLight } from '../lighting.js';
import { createParticleField } from '../particles.js';
import { rockGeometry } from './props.js';

const sh = (m, cast = true, recv = true) => { m.castShadow = cast; m.receiveShadow = recv; return m; };
const box = (w, h, d, mat, x = 0, y = 0, z = 0, g) => { const m = sh(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat)); m.position.set(x, y, z); g?.add(m); return m; };
const cyl = (rt, rb, h, mat, x = 0, y = 0, z = 0, g, seg = 10) => { const m = sh(new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), mat)); m.position.set(x, y, z); g?.add(m); return m; };

let Q = null;
export function materials2() {
  if (Q) return Q;
  const white = T.stoneBlocks({ size: 256, base: [214, 206, 190], seed: 201 });
  const grey = T.stoneBlocks({ size: 256, base: [150, 146, 140], seed: 203 });
  const cob = T.stoneTiles({ size: 256, tiles: 4, base: [150, 140, 126], seed: 205, offsetRows: true });
  const mk = (o) => new THREE.MeshStandardMaterial(o);
  Q = {
    white: mk({ map: white.map, bumpMap: white.bump, bumpScale: 0.8, roughness: 0.9 }),
    grey: mk({ map: grey.map, bumpMap: grey.bump, bumpScale: 1, roughness: 0.95 }),
    cobble: mk({ map: cob.map, bumpMap: cob.bump, bumpScale: 1, roughness: 0.9 }),
    plaster: mk({ color: '#e8dcc2', roughness: 0.95 }),
    plasterB: mk({ color: '#d9c7a4', roughness: 0.95 }),
    timber: mk({ map: T.wood({ color: [70, 46, 30], seed: 207 }), roughness: 0.85 }),
    wood: mk({ map: T.wood({ color: [118, 84, 52], seed: 209 }), roughness: 0.85 }),
    logs: mk({ map: T.wood({ color: [96, 70, 46], seed: 211, repeat: [1, 4] }), roughness: 0.9 }),
    slate: mk({ map: T.roofTiles({ color: [58, 66, 82], seed: 213, repeat: [4, 4] }), roughness: 0.6, side: THREE.DoubleSide }),
    terracotta: mk({ map: T.roofTiles({ color: [150, 70, 44], seed: 215, repeat: [4, 4] }), roughness: 0.7, side: THREE.DoubleSide }),
    thatch: mk({ color: '#b89a5a', roughness: 1, side: THREE.DoubleSide }),
    canvas: mk({ color: '#d8cba8', roughness: 1, side: THREE.DoubleSide }),
    canvasR: mk({ color: '#8a3a2a', roughness: 1, side: THREE.DoubleSide }),
    iron: mk({ color: '#3c3c40', metalness: 0.8, roughness: 0.45 }),
    gold: mk({ color: '#d4a548', metalness: 1, roughness: 0.3 }),
    bronze: mk({ color: '#8a6a3a', metalness: 0.9, roughness: 0.4 }),
    marble: mk({ color: '#eeeae2', roughness: 0.35 }),
    water: mk({ color: '#3a7c8c', roughness: 0.05, metalness: 0.2, transparent: true, opacity: 0.85 }),
    hedge: mk({ color: '#3f6a2e', roughness: 0.95, flatShading: true }),
    flowerR: mk({ color: '#c8384a', roughness: 0.8 }), flowerY: mk({ color: '#e8c840', roughness: 0.8 }),
    glowWin: mk({ color: '#2a1a0c', emissive: '#ffb050', emissiveIntensity: 0.8 }),
    darkWin: mk({ color: '#1e1812', roughness: 0.6 }),
    rope: mk({ color: '#8a7650', roughness: 1 }),
    ember: mk({ color: '#ff7a2a', emissive: '#ff5a10', emissiveIntensity: 2.5 }),
    rockDark: mk({ color: '#5a544e', roughness: 1 }),
    sand: mk({ color: '#c8a874', roughness: 1, flatShading: true }),
    portalStone: mk({ color: '#3a3448', roughness: 0.5, metalness: 0.2 }),
    rune: mk({ color: '#6ad8ff', emissive: '#3ab8ff', emissiveIntensity: 2.2 }),
    herb: mk({ color: '#6ab04a', emissive: '#244a10', emissiveIntensity: 0.4, roughness: 0.8 }),
    ore: mk({ color: '#8a5a3a', metalness: 0.6, roughness: 0.5, flatShading: true }),
    oreGlint: mk({ color: '#e0a060', emissive: '#a05010', emissiveIntensity: 0.6, metalness: 0.9, roughness: 0.3 }),
    straw: mk({ color: '#c8b070', roughness: 1 }),
    banner: mk({ map: T.fabric({ color: [40, 60, 120], trim: '#e0c060', seed: 217 }), roughness: 0.9, side: THREE.DoubleSide }),
  };
  return Q;
}

/** Steep pitched roof (triangular prism) along local x. */
function gableRoof(w, d, h, mat) {
  const s = new THREE.Shape(); s.moveTo(-d / 2 - 0.4, 0); s.lineTo(0, h); s.lineTo(d / 2 + 0.4, 0); s.lineTo(-d / 2 - 0.4, 0);
  const g = new THREE.ExtrudeGeometry(s, { depth: w + 0.6, bevelEnabled: false });
  g.translate(0, 0, -(w + 0.6) / 2); g.rotateY(Math.PI / 2);
  return sh(new THREE.Mesh(g, mat));
}

/** Western stone-and-timber house with a steep roof. */
export function gabledHouse({ w = 7, d = 6, h = 4, floors = 2, seed = 1, roof = 'slate' } = {}) {
  const Q = materials2(), r = mulberry32(seed), g = new THREE.Group();
  box(w, h, d, Q.white, 0, h / 2, 0, g);
  if (floors > 1) {
    const up = box(w + 0.4, h * 0.8, d + 0.4, r() < 0.5 ? Q.plaster : Q.plasterB, 0, h + h * 0.4, 0, g);
    up.castShadow = true;
    // timber framing
    for (let i = 0; i <= Math.floor(w / 1.6); i++) box(0.18, h * 0.8, 0.12, Q.timber, -w / 2 - 0.2 + i * (w + 0.4) / Math.floor(w / 1.6), h + h * 0.4, d / 2 + 0.26, g);
    box(w + 0.6, 0.2, 0.16, Q.timber, 0, h + 0.05, d / 2 + 0.28, g);
  }
  const top = floors > 1 ? h * 1.8 : h;
  const rf = gableRoof(w, d + 0.4, d * 0.65, Q[roof] || Q.slate); rf.position.y = top; g.add(rf);
  if (r() < 0.6) box(0.7, 1.8, 0.7, Q.grey, w * 0.28, top + d * 0.4, -d * 0.1, g); // chimney
  box(1.2, 2.2, 0.15, Q.timber, (r() - 0.5) * (w - 2.5), 1.1, d / 2 + 0.05, g);
  const wm = r() < 0.45 ? Q.glowWin : Q.darkWin;
  for (let i = 0; i < 2; i++) {
    const wx = (i ? 1 : -1) * (w / 2 - 1.2);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 1.0), wm); win.position.set(wx, h * 0.6, d / 2 + 0.02); g.add(win);
    if (floors > 1) { const w2 = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 1.0), wm); w2.position.set(wx, h * 1.4, d / 2 + 0.24); g.add(w2); }
  }
  return g;
}

/** Round tower with a conical roof. */
export function conicalTower({ r = 3, h = 14, roof = 'slate' } = {}) {
  const Q = materials2(), g = new THREE.Group();
  cyl(r, r * 1.08, h, Q.white, 0, h / 2, 0, g, 18);
  cyl(r + 0.4, r + 0.4, 0.6, Q.grey, 0, h, 0, g, 18);
  const c = sh(new THREE.Mesh(new THREE.ConeGeometry(r + 0.8, r * 2.2, 18), Q[roof])); c.position.y = h + r * 1.1 + 0.3; g.add(c);
  const f = box(0.06, 1.6, 0.06, Q.iron, 0, h + r * 2.2 + 1, 0, g); f.castShadow = false;
  const flag = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 0.7), Q.banner); flag.position.set(0.62, h + r * 2.2 + 1.4, 0); g.add(flag);
  flag.userData.update = (t) => { flag.rotation.y = Math.sin(t * 2.3) * 0.25; };
  return g;
}

/** Tiered stone fountain with animated water. */
export function fountain({ r = 4, tiers = 2, marble = false } = {}) {
  const Q = materials2(), g = new THREE.Group();
  const stone = marble ? Q.marble : Q.white;
  const basin = sh(new THREE.Mesh(new THREE.CylinderGeometry(r, r + 0.2, 0.9, 32, 1, true), stone)); basin.position.y = 0.45; g.add(basin);
  const rim = sh(new THREE.Mesh(new THREE.TorusGeometry(r, 0.22, 8, 40), stone)); rim.rotation.x = Math.PI / 2; rim.position.y = 0.9; g.add(rim);
  const water = new THREE.Mesh(new THREE.CircleGeometry(r - 0.1, 32), Q.water); water.rotation.x = -Math.PI / 2; water.position.y = 0.7; g.add(water);
  let y = 0.9;
  for (let i = 1; i <= tiers; i++) {
    const rr = r * (0.45 / i);
    cyl(0.35, 0.5, 1.4, stone, 0, y + 0.7, 0, g);
    y += 1.4;
    const bowl = sh(new THREE.Mesh(new THREE.CylinderGeometry(rr, rr * 0.4, 0.5, 24), stone)); bowl.position.y = y + 0.25; g.add(bowl);
    y += 0.5;
  }
  const jet = createParticleField({ count: 90, box: [r * 0.9, y, r * 0.9], center: [0, y / 2 + 0.4, 0], color: '#d8f2ff', size: 0.12, speed: 0.9, wobble: 0.3, seed: 3, opacity: 0.55 });
  g.add(jet);
  return g;
}

/** Statue on a plinth: a robed figure (eastern) or an armoured knight (western). */
export function statue({ style = 'eastern', h = 4, mat } = {}) {
  const Q = materials2(), g = new THREE.Group(), m = mat || (style === 'eastern' ? Q.bronze : Q.marble);
  box(2.4, 1.4, 2.4, Q.grey, 0, 0.7, 0, g);
  box(2.0, 0.3, 2.0, Q.white, 0, 1.55, 0, g);
  const s = h / 4, b = 1.7;
  cyl(0.55 * s, 0.95 * s, 2.2 * s, m, 0, b + 1.1 * s, 0, g, 12);         // robe / legs
  cyl(0.62 * s, 0.5 * s, 1.0 * s, m, 0, b + 2.7 * s, 0, g, 12);          // chest
  const head = sh(new THREE.Mesh(new THREE.SphereGeometry(0.32 * s, 14, 10), m)); head.position.y = b + 3.5 * s; g.add(head);
  if (style === 'western') {
    const helm = sh(new THREE.Mesh(new THREE.CylinderGeometry(0.34 * s, 0.34 * s, 0.4 * s, 12), m)); helm.position.y = b + 3.62 * s; g.add(helm);
    box(0.12 * s, 2.6 * s, 0.12 * s, m, 0.7 * s, b + 2.2 * s, 0.3 * s, g); // sword
    box(0.6 * s, 0.1 * s, 0.1 * s, m, 0.7 * s, b + 3.0 * s, 0.3 * s, g);
  } else {
    const hat = sh(new THREE.Mesh(new THREE.ConeGeometry(0.45 * s, 0.4 * s, 12), m)); hat.position.y = b + 3.9 * s; g.add(hat);
    box(0.9 * s, 0.12 * s, 0.5 * s, m, 0, b + 2.4 * s, 0.4 * s, g); // folded hands
  }
  for (const sx of [-1, 1]) cyl(0.18 * s, 0.16 * s, 1.1 * s, m, sx * 0.72 * s, b + 2.4 * s, 0.05, g, 8);
  return g;
}

/** Large teleport portal: stone ring with runes, swirling core and light. */
export function portal({ style = 'eastern' } = {}) {
  const Q = materials2(), g = new THREE.Group();
  const base = sh(new THREE.Mesh(new THREE.CylinderGeometry(6, 6.6, 0.8, 40), Q.portalStone)); base.position.y = 0.4; g.add(base);
  const step = sh(new THREE.Mesh(new THREE.CylinderGeometry(7.4, 7.8, 0.4, 40), Q.grey)); step.position.y = 0.2; g.add(step);
  const ringG = new THREE.TorusGeometry(4.2, 0.55, 12, 48);
  const ring = sh(new THREE.Mesh(ringG, Q.portalStone)); ring.position.y = 5.0; g.add(ring);
  for (let i = 0; i < 12; i++) {
    const a = i / 12 * Math.PI * 2;
    const r = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.6, 0.2), Q.rune); r.position.set(Math.cos(a) * 4.2, 5 + Math.sin(a) * 4.2, 0.6); r.rotation.z = a; g.add(r);
  }
  for (const s of [-1, 1]) {
    const pil = cyl(0.8, 1.0, 9, style === 'eastern' ? Q.portalStone : Q.white, s * 5.6, 4.5, 0, g, 12);
    const cap = sh(new THREE.Mesh(new THREE.ConeGeometry(1.1, 1.6, style === 'eastern' ? 4 : 12), style === 'eastern' ? Q.gold : Q.slate)); cap.position.set(s * 5.6, 9.8, 0); g.add(cap);
    pil.userData.noBatch = false;
  }
  // swirling core (shader)
  const coreMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uPower: { value: 0.6 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `uniform float uTime, uPower; varying vec2 vUv;
      void main(){ vec2 p = vUv - 0.5; float r = length(p) * 2.0; float a = atan(p.y, p.x);
        float swirl = sin(a * 5.0 + r * 9.0 - uTime * 3.0) * 0.5 + 0.5;
        float glow = smoothstep(1.0, 0.0, r) * (0.35 + swirl * 0.65);
        vec3 c = mix(vec3(0.2, 0.55, 1.0), vec3(0.85, 0.95, 1.0), swirl * (1.0 - r));
        gl_FragColor = vec4(c * glow * (0.6 + uPower), glow * uPower); }`,
  });
  const core = new THREE.Mesh(new THREE.CircleGeometry(3.8, 48), coreMat); core.position.y = 5; g.add(core);
  const light = new THREE.PointLight('#6ac8ff', 30, 22, 2); light.position.set(0, 5, 2); g.add(light);
  const motes = createParticleField({ count: 140, box: [9, 9, 3], center: [0, 5, 0], color: '#9ad8ff', size: 0.12, speed: 0.6, wobble: 1.2, seed: 9, opacity: 0.8 });
  g.add(motes);
  g.userData.core = coreMat; g.userData.light = light;
  core.userData.update = (t) => { coreMat.uniforms.uTime.value = t; light.intensity = 24 + Math.sin(t * 2) * 6 + coreMat.uniforms.uPower.value * 40; };
  return g;
}

/** Bridge across a span along local z. kind 'stone' (arched) or 'wood'. */
export function bridge({ length = 20, width = 5, kind = 'stone', arch = 1.5, y0 = 0, y1 = 0 } = {}) {
  const Q = materials2(), g = new THREE.Group();
  const n = Math.max(6, Math.round(length / 1.2));
  const deckMat = kind === 'stone' ? Q.cobble : Q.wood, sideMat = kind === 'stone' ? Q.white : Q.timber;
  const yAt = (t) => y0 + (y1 - y0) * (t * 0.5 + 0.5) + arch * (1 - t * t);
  for (let i = 0; i < n; i++) {
    const t0 = -1 + (2 * i) / n, t1 = -1 + (2 * (i + 1)) / n, za = t0 * length / 2, zb = t1 * length / 2;
    const ya = yAt(t0), yb = yAt(t1), seg = Math.hypot(zb - za, yb - ya);
    const deck = box(width, kind === 'stone' ? 0.6 : 0.25, seg + 0.05, deckMat, 0, (ya + yb) / 2 - 0.25, (za + zb) / 2, g);
    deck.rotation.x = -Math.atan2(yb - ya, zb - za);
    for (const s of [-1, 1]) {
      if (kind === 'stone') { const p = box(0.4, 0.9, seg + 0.05, sideMat, s * (width / 2 + 0.1), (ya + yb) / 2 + 0.4, (za + zb) / 2, g); p.rotation.x = deck.rotation.x; }
      else if (i % 2 === 0) { box(0.14, 1.1, 0.14, sideMat, s * (width / 2 - 0.1), ya + 0.5, za, g); }
    }
  }
  if (kind === 'wood') for (const s of [-1, 1]) { // rope rails
    const pts = []; for (let i = 0; i <= n; i += 2) { const t = -1 + 2 * i / n; pts.push(new THREE.Vector3(s * (width / 2 - 0.1), yAt(t) + 1.0, t * length / 2)); }
    const tube = sh(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 24, 0.05, 5), Q.rope), true, false); g.add(tube);
  }
  // piers / arches under the deck
  const piers = kind === 'stone' ? Math.max(1, Math.floor(length / 12)) : Math.max(1, Math.floor(length / 6));
  for (let i = 1; i <= piers; i++) {
    const t = -1 + 2 * i / (piers + 1), z = t * length / 2, top = yAt(t) - 0.5;
    if (kind === 'stone') box(width * 0.9, 8, 1.6, Q.grey, 0, top - 4, z, g);
    else for (const s of [-1, 1]) cyl(0.18, 0.2, 7, Q.timber, s * (width / 2 - 0.4), top - 3.5, z, g, 6);
  }
  return g;
}

/** Tent (A-frame canvas). */
export function tent({ w = 3, d = 4, h = 2.4, red = false } = {}) {
  const Q = materials2(), g = new THREE.Group();
  const rf = gableRoof(d, w, h, red ? Q.canvasR : Q.canvas); g.add(rf);
  cyl(0.06, 0.06, h + 0.4, Q.timber, 0, h / 2, d / 2 + 0.2, g, 5); cyl(0.06, 0.06, h + 0.4, Q.timber, 0, h / 2, -d / 2 - 0.2, g, 5);
  return g;
}

/** Campfire with a flickering light and smoke. */
export function campfire() {
  const Q = materials2(), g = new THREE.Group();
  for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; const s = sh(new THREE.Mesh(rockGeometry(i + 1, 1, 0.25), Q.rockDark)); s.scale.setScalar(0.22); s.position.set(Math.cos(a) * 0.75, 0.12, Math.sin(a) * 0.75); g.add(s); }
  for (let i = 0; i < 4; i++) { const l = cyl(0.07, 0.08, 1.1, Q.logs, 0, 0.2, 0, g, 6); l.rotation.set(Math.PI / 2 - 0.3, i * Math.PI / 2, 0); }
  const fire = new THREE.Mesh(new THREE.ConeGeometry(0.35, 0.9, 7), Q.ember); fire.position.y = 0.5; g.add(fire);
  const light = createFireLight({ color: '#ff9a40', intensity: 9, distance: 12, position: [0, 1.2, 0], seed: 3 });
  g.add(light);
  g.add(createParticleField({ count: 40, box: [0.8, 3, 0.8], center: [0, 1.8, 0], color: '#ffb060', size: 0.08, speed: 0.8, wobble: 0.4, seed: 5, opacity: 0.9 }));
  fire.userData.update = (t) => { fire.scale.set(1 + Math.sin(t * 13) * 0.1, 1 + Math.sin(t * 9 + 1) * 0.18, 1 + Math.cos(t * 11) * 0.1); };
  return g;
}

/** Palisade wall segment of sharpened logs along local x. */
export function palisade(length) {
  const Q = materials2(), g = new THREE.Group();
  const n = Math.round(length / 0.42);
  for (let i = 0; i < n; i++) {
    const h = 2.6 + ((i * 37) % 7) * 0.08;
    cyl(0.2, 0.22, h, Q.logs, -length / 2 + i * 0.42, h / 2, 0, g, 6);
    const tip = sh(new THREE.Mesh(new THREE.ConeGeometry(0.2, 0.5, 6), Q.logs)); tip.position.set(-length / 2 + i * 0.42, h + 0.25, 0); g.add(tip);
  }
  return g;
}

/** Log cabin with a thatched roof. */
export function cabin({ w = 5, d = 4, h = 2.6, ruined = false } = {}) {
  const Q = materials2(), g = new THREE.Group();
  for (let y = 0; y < h; y += 0.36) {
    for (const s of [-1, 1]) { const a = cyl(0.18, 0.18, w + 0.5, Q.logs, 0, y + 0.18, s * d / 2, g, 6); a.rotation.z = Math.PI / 2; }
    for (const s of [-1, 1]) { const b = cyl(0.18, 0.18, d + 0.5, Q.logs, s * w / 2, y + 0.18, 0, g, 6); b.rotation.x = Math.PI / 2; }
    if (ruined && y > h * 0.5) break;
  }
  if (!ruined) { const rf = gableRoof(w, d, 1.8, Q.thatch); rf.position.y = h; g.add(rf); }
  box(1, 1.9, 0.12, Q.timber, 0.6, 0.95, d / 2 + 0.2, g);
  return g;
}

/** Watermill: house + rotating wheel on local +x side. */
export function watermill() {
  const Q = materials2(), g = gabledHouse({ w: 7, d: 6, h: 3.8, floors: 1, roof: 'thatch', seed: 3 });
  const wheel = new THREE.Group(); wheel.position.set(4.3, 2.4, 0); g.add(wheel);
  const rim = sh(new THREE.Mesh(new THREE.TorusGeometry(2.4, 0.12, 6, 24), Q.timber)); rim.rotation.y = Math.PI / 2; wheel.add(rim);
  for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2; const p = box(0.9, 0.08, 0.5, Q.wood, 0, Math.sin(a) * 2.3, Math.cos(a) * 2.3); p.rotation.x = -a; wheel.add(p); }
  const axle = cyl(0.15, 0.15, 1.2, Q.iron, 0, 0, 0, null, 8); axle.rotation.z = Math.PI / 2; wheel.add(axle);
  wheel.userData.update = (t) => { wheel.rotation.x = -t * 0.8; };
  return g;
}

/** Broken column / wall pieces for ruins. */
export function ruinColumn({ h = 5, broken = true, mat } = {}) {
  const Q = materials2(), g = new THREE.Group();
  const m = mat || Q.white;
  box(1.6, 0.5, 1.6, m, 0, 0.25, 0, g);
  const hh = broken ? h * (0.4 + Math.random() * 0.5) : h;
  cyl(0.55, 0.6, hh, m, 0, 0.5 + hh / 2, 0, g, 12);
  if (!broken) box(1.6, 0.5, 1.6, m, 0, h + 0.75, 0, g);
  return g;
}
export function ruinWall(length, { h = 3, mat, seed = 1 } = {}) {
  const Q = materials2(), g = new THREE.Group(), r = mulberry32(seed);
  const n = Math.max(2, Math.round(length / 2));
  for (let i = 0; i < n; i++) { const hh = h * (0.3 + r() * 0.7); box(length / n + 0.02, hh, 1.2, mat || Q.grey, -length / 2 + (i + 0.5) * length / n, hh / 2, 0, g); }
  return g;
}

/** Obelisk / giant monument. */
export function obelisk({ h = 12, mat } = {}) {
  const Q = materials2(), g = new THREE.Group(), m = mat || Q.white;
  box(3, 1, 3, Q.grey, 0, 0.5, 0, g);
  const o = sh(new THREE.Mesh(new THREE.CylinderGeometry(0.6, 1.1, h, 4), m)); o.position.y = 1 + h / 2; o.rotation.y = Math.PI / 4; g.add(o);
  const tip = sh(new THREE.Mesh(new THREE.ConeGeometry(0.85, 1.4, 4), Q.gold)); tip.position.y = 1 + h + 0.7; tip.rotation.y = Math.PI / 4; g.add(tip);
  return g;
}

/** Sign post with direction boards. */
export function signpost(labels = []) {
  const Q = materials2(), g = new THREE.Group();
  cyl(0.1, 0.12, 3, Q.timber, 0, 1.5, 0, g, 6);
  labels.slice(0, 3).forEach((l, i) => {
    const c = document.createElement('canvas'); c.width = 256; c.height = 48;
    const x = c.getContext('2d'); x.fillStyle = '#6a4a2c'; x.fillRect(0, 0, 256, 48); x.fillStyle = '#f2dfb0'; x.font = '600 26px serif'; x.textAlign = 'center'; x.fillText(l.text, 128, 33);
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
    const b = sh(new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.34, 0.06), [Q.timber, Q.timber, Q.timber, Q.timber, new THREE.MeshStandardMaterial({ map: tex }), new THREE.MeshStandardMaterial({ map: tex })]));
    b.position.set(0.6, 2.6 - i * 0.45, 0); b.rotation.y = -(l.yaw || 0);
    const piv = new THREE.Group(); piv.add(b); piv.rotation.y = l.yaw || 0; b.rotation.y = 0; b.position.set(0.85, 2.6 - i * 0.45, 0); g.add(piv);
    piv.userData.noBatch = true;
  });
  return g;
}

export function trainingDummy() {
  const Q = materials2(), g = new THREE.Group();
  cyl(0.1, 0.1, 2.2, Q.timber, 0, 1.1, 0, g, 6);
  cyl(0.35, 0.3, 0.9, Q.straw, 0, 1.6, 0, g, 8);
  const head = sh(new THREE.Mesh(new THREE.SphereGeometry(0.24, 8, 6), Q.straw)); head.position.y = 2.3; g.add(head);
  const arm = cyl(0.07, 0.07, 1.4, Q.timber, 0, 1.8, 0, g, 5); arm.rotation.z = Math.PI / 2;
  return g;
}

/** Blacksmith forge with glowing coals, chimney smoke and an anvil. */
export function forge() {
  const Q = materials2(), g = new THREE.Group();
  box(2.6, 1.1, 2, Q.grey, 0, 0.55, 0, g);
  const coals = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.1, 1.3), Q.ember); coals.position.y = 1.12; g.add(coals);
  box(1.2, 4.5, 1.2, Q.grey, 0, 3.3, -0.4, g);
  g.add(createFireLight({ color: '#ff7a2a', intensity: 7, distance: 9, position: [0, 1.6, 0.4], seed: 11 }));
  g.add(createParticleField({ count: 40, box: [1, 6, 1], center: [0, 8, -0.4], color: '#8a8a8a', size: 0.9, speed: 0.4, wobble: 0.8, seed: 13, opacity: 0.12, additive: false, twinkle: 0 }));
  const anvil = new THREE.Group(); anvil.position.set(2.2, 0, 0.6); g.add(anvil);
  box(0.4, 0.6, 0.4, Q.timber, 0, 0.3, 0, anvil); box(0.9, 0.3, 0.35, Q.iron, 0, 0.75, 0, anvil);
  for (let i = 0; i < 3; i++) { const w = box(0.08, 1.3, 0.04, Q.iron, -1.6 + i * 0.25, 0.75, -1.2, g); w.rotation.z = 0.15; }
  return g;
}

export function crates(seed = 1) {
  const Q = materials2(), g = new THREE.Group(), r = mulberry32(seed);
  for (let i = 0; i < 4; i++) {
    const barrel = r() < 0.5;
    const m = barrel ? cyl(0.38, 0.38, 0.95, Q.wood, (r() - 0.5) * 2.4, 0.48, (r() - 0.5) * 2, g, 10) : box(0.9, 0.9, 0.9, Q.wood, (r() - 0.5) * 2.4, 0.45, (r() - 0.5) * 2, g);
    m.rotation.y = r() * 3;
  }
  return g;
}

export function cart({ broken = false } = {}) {
  const Q = materials2(), g = new THREE.Group();
  box(2.2, 0.2, 1.4, Q.wood, 0, 0.8, 0, g);
  for (const s of [-1, 1]) box(2.2, 0.5, 0.08, Q.wood, 0, 1.1, s * 0.7, g);
  for (const s of [-1, 1]) { const w = sh(new THREE.Mesh(new THREE.TorusGeometry(0.5, 0.08, 6, 14), Q.timber)); w.position.set(0.2, 0.5, s * 0.8); if (broken && s > 0) { w.rotation.x = Math.PI / 2; w.position.set(1.2, 0.1, 1.2); } g.add(w); }
  const shaft = box(1.8, 0.08, 0.08, Q.timber, -1.9, 0.6, 0, g); shaft.rotation.z = broken ? 0.4 : 0.15;
  if (broken) g.rotation.z = 0.12;
  return g;
}

export function fence(length) {
  const Q = materials2(), g = new THREE.Group();
  const n = Math.max(2, Math.round(length / 2));
  for (let i = 0; i <= n; i++) box(0.12, 1.1, 0.12, Q.timber, -length / 2 + i * length / n, 0.55, 0, g);
  for (const y of [0.45, 0.9]) box(length, 0.08, 0.06, Q.wood, 0, y, 0, g);
  return g;
}

export function benchTable() {
  const Q = materials2(), g = new THREE.Group();
  box(2.2, 0.1, 1, Q.wood, 0, 0.8, 0, g);
  for (const s of [-1, 1]) { box(0.1, 0.8, 0.8, Q.timber, s * 0.9, 0.4, 0, g); box(2.2, 0.08, 0.35, Q.wood, 0, 0.45, s * 0.85, g); }
  const mug = cyl(0.08, 0.07, 0.18, Q.bronze, 0.3, 0.94, 0.1, g, 8); mug.castShadow = false;
  return g;
}

/** Mine / cave mouth: a rock arch with timber supports and a dark interior. */
export function caveMouth({ w = 5, h = 4.5, timber = true } = {}) {
  const Q = materials2(), g = new THREE.Group();
  for (let i = 0; i < 9; i++) {
    const a = Math.PI * i / 8, r = sh(new THREE.Mesh(rockGeometry(i % 5 + 2, 2), Q.rockDark)); r.scale.setScalar(1.6 + (i % 3) * 0.4);
    r.position.set(Math.cos(a) * w * 0.65, Math.sin(a) * h * 0.85, -0.5); g.add(r);
  }
  const dark = new THREE.Mesh(new THREE.CircleGeometry(w * 0.55, 20, 0, Math.PI), new THREE.MeshBasicMaterial({ color: '#050403' })); dark.position.set(0, 0.01, -0.3); g.add(dark);
  if (timber) { for (const s of [-1, 1]) box(0.3, h * 0.8, 0.3, Q.timber, s * w * 0.42, h * 0.4, 0.2, g); box(w * 0.95, 0.3, 0.3, Q.timber, 0, h * 0.8, 0.2, g); }
  return g;
}

/** Ancient inscribed stele (interactive). */
export function stele() {
  const Q = materials2(), g = new THREE.Group();
  box(1.6, 0.4, 0.9, Q.grey, 0, 0.2, 0, g);
  const s = box(1.2, 2.6, 0.35, Q.grey, 0, 1.7, 0, g);
  const glyph = new THREE.Mesh(new THREE.PlaneGeometry(0.8, 1.6), new THREE.MeshStandardMaterial({ color: '#d8c890', emissive: '#a08840', emissiveIntensity: 0.5, transparent: true, opacity: 0.8 }));
  glyph.position.set(0, 1.8, 0.18); g.add(glyph);
  s.userData.noBatch = false;
  return g;
}

/** Treasure chest (lid open/close via userData.open(t)). */
export function chest() {
  const Q = materials2(), g = new THREE.Group();
  box(1.1, 0.6, 0.7, Q.wood, 0, 0.3, 0, g);
  for (const x of [-0.45, 0.45]) box(0.08, 0.62, 0.72, Q.gold, x, 0.31, 0, g);
  const lid = new THREE.Group(); lid.position.set(0, 0.6, -0.35); g.add(lid);
  const top = sh(new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, 1.1, 10, 1, false, 0, Math.PI), Q.wood)); top.rotation.z = Math.PI / 2; top.position.z = 0.35; lid.add(top);
  g.userData.setOpen = (k) => { lid.rotation.x = -k * 1.6; };
  g.userData.noBatch = true;
  return g;
}

export function herbNode() {
  const Q = materials2(), g = new THREE.Group();
  for (let i = 0; i < 6; i++) { const a = i * 1.05; const l = sh(new THREE.Mesh(new THREE.ConeGeometry(0.08, 0.6, 4), Q.herb)); l.position.set(Math.cos(a) * 0.15, 0.3, Math.sin(a) * 0.15); l.rotation.set(Math.sin(a) * 0.5, 0, Math.cos(a) * 0.5); g.add(l); }
  const berry = new THREE.Mesh(new THREE.SphereGeometry(0.07, 6, 4), Q.flowerR); berry.position.y = 0.62; g.add(berry);
  g.userData.noBatch = true;
  return g;
}

export function oreNode() {
  const Q = materials2(), g = new THREE.Group();
  const r = sh(new THREE.Mesh(rockGeometry(3, 2), Q.rockDark)); r.position.y = 0.5; r.scale.set(1.08, 0.72, 0.9); g.add(r);
  for (let i = 0; i < 5; i++) { const c = sh(new THREE.Mesh(new THREE.OctahedronGeometry(0.18, 0), Q.oreGlint)); c.position.set(Math.cos(i * 1.3) * 0.7, 0.6 + (i % 2) * 0.3, Math.sin(i * 1.3) * 0.6); g.add(c); }
  g.userData.noBatch = true;
  return g;
}

export function pier(length = 10) {
  const Q = materials2(), g = new THREE.Group();
  box(2.2, 0.2, length, Q.wood, 0, 0.5, length / 2, g);
  for (let z = 0; z <= length; z += 2.5) for (const s of [-1, 1]) cyl(0.12, 0.14, 3, Q.timber, s * 1.0, -0.7, z, g, 6);
  return g;
}

export function boat() {
  const Q = materials2(), g = new THREE.Group();
  const hull = sh(new THREE.Mesh(new THREE.CylinderGeometry(0.9, 0.5, 4, 10, 1, true, 0, Math.PI), Q.wood)); hull.rotation.set(Math.PI / 2, 0, Math.PI); hull.position.y = 0.5; g.add(hull);
  return g;
}

/** Stepped temple / ziggurat for the endgame citadel. */
export function ziggurat({ base = 30, tiers = 4, mat } = {}) {
  const Q = materials2(), g = new THREE.Group(), m = mat || Q.white;
  for (let i = 0; i < tiers; i++) { const s = base * (1 - i * 0.2); box(s, 3, s, m, 0, 1.5 + i * 3, 0, g); }
  box(base * 0.18, 10, 3, Q.grey, 0, 5, base / 2, g); // stair ramp
  return g;
}
