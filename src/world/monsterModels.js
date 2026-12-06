// Procedural, rigged monster models with gait, attack, hit and death motion.
// Every model faces +z, stands on y=0 and exposes the same small interface:
//   { group, radius, height, update(dt, speed), attack(), hit(), die(), revive(), setFade(a), dispose() }
import * as THREE from 'three';
import { damp } from '../utils.js';
import { CharacterModel } from '../characters.js';

const shared = new Map();
function mat(key, opts) {
  if (!shared.has(key)) shared.set(key, new THREE.MeshStandardMaterial(opts));
  return shared.get(key);
}

// Colour palettes per bestiary `pal` key: a = main, b = dark, c = light, e = eye glow,
// g = optional emissive accent (cracks, embers, frost).
export const PALETTES = {
  boar: { a: '#6b4a32', b: '#2a1d14', c: '#b77a6a', e: '#0b0705' },
  elite: { a: '#2f2620', b: '#150e0a', c: '#8a5a50', e: '#ff3a2a' },
  marsh: { a: '#4a5234', b: '#22261a', c: '#8a7a5a', e: '#0b0705' },
  highland: { a: '#7a6a5a', b: '#3a2e24', c: '#c8b09a', e: '#ffb347' },
  fox: { a: '#c8682a', b: '#3a2014', c: '#f4e6d0', e: '#ffcf6a' },
  jackal: { a: '#b88a52', b: '#5a3d22', c: '#e2c79a', e: '#ffb347' },
  grey: { a: '#7a7a78', b: '#3a3a3a', c: '#c8c4bc', e: '#ffd86a' },
  moon: { a: '#d8dcec', b: '#7a80a0', c: '#ffffff', e: '#7ad8ff', g: '#5aa8ff' },
  shadow: { a: '#2a2630', b: '#121016', c: '#4a4450', e: '#c040ff', g: '#6a20a0' },
  leopard: { a: '#d8d0c0', b: '#5a5450', c: '#f4f0ea', e: '#8ad8ff' },
  reed: { a: '#6a7040', b: '#2e3220', c: '#b0a878', e: '#d8ff6a' },
  dire: { a: '#3a3028', b: '#18120e', c: '#7a6a5a', e: '#ff3a2a' },
  frost: { a: '#c8dcec', b: '#6a8aa8', c: '#ffffff', e: '#6ad8ff', g: '#4ab0ff' },
  sand: { a: '#c8a46a', b: '#7a5a30', c: '#e8d0a0', e: '#ff6a2a' },
  forest: { a: '#3a4a2a', b: '#1a2212', c: '#8a9a5a', e: '#ff3a2a' },
  ash: { a: '#4a4440', b: '#1a1614', c: '#a09890', e: '#ff5a1a', g: '#ff4a10' },
  cave: { a: '#3a3440', b: '#16121a', c: '#7a6a8a', e: '#6aff8a' },
  mire: { a: '#3a4a3a', b: '#141a14', c: '#6a8a5a', e: '#c8ff3a', g: '#6aa020' },
  scorpion: { a: '#5b3b1c', b: '#2a1208', c: '#a06a2f', e: '#ff3a2a', g: '#7a2b06' },
  magma: { a: '#2a1a14', b: '#120806', c: '#7a2a10', e: '#ffd23a', g: '#ff5a10' },
  sandstone: { a: '#c49a64', b: '#7a5a38', c: '#e0c08a', e: '#ffb347', g: '#ff9a2a' },
  granite: { a: '#7a7672', b: '#45423f', c: '#a8a49e', e: '#6ad8ff', g: '#3aa0ff' },
  rubble: { a: '#6a6258', b: '#3a342e', c: '#948a7c', e: '#ffd86a', g: '#c89a3a' },
  bog: { a: '#3a4230', b: '#1a2014', c: '#5a6a40', e: '#c8ff3a', g: '#7ab020' },
  ice: { a: '#a8c8e0', b: '#5a7a98', c: '#e8f4ff', e: '#ffffff', g: '#6ad8ff' },
  flame: { a: '#3a2a22', b: '#1a100c', c: '#6a3a22', e: '#ffd23a', g: '#ff6a10' },
  sun: { a: '#d8c08a', b: '#8a6a30', c: '#fff0c0', e: '#fff4a0', g: '#ffc83a' },
  // humanoid outfits (tints over the hero model's textures)
  bandit: { a: '#8a6a4a', b: '#3a2a20', c: '#c8a070', e: '#000', arch: 'eastern', hair: 1 },
  banditArcher: { a: '#7a6a4a', b: '#3a3020', c: '#b0a070', e: '#000', arch: 'archer', hair: 2 },
  cultist: { a: '#5a2a2a', b: '#1a1010', c: '#8a5a50', e: '#000', arch: 'archer', hair: 0 },
  miner: { a: '#a87a4a', b: '#4a3020', c: '#d8a878', e: '#000', arch: 'western', hair: 1 },
  bone: { a: '#d8d0b8', b: '#6a6050', c: '#f4f0e0', e: '#000', arch: 'western', hair: 5, skin: '#c8c0a8' },
  // the south: Great Ravine, coast and islands
  redstone: { a: '#a4583a', b: '#4a2214', c: '#d8a070', e: '#ffcf6a' },
  hyena: { a: '#a8906a', b: '#4a3a2a', c: '#d8c8a0', e: '#ffb347' },
  redrock: { a: '#9a5038', b: '#4a2418', c: '#c8805a', e: '#ffb347', g: '#ff7a2a' },
  ravine: { a: '#6a3a2a', b: '#2a1410', c: '#b07050', e: '#ff3a2a' },
  crab: { a: '#c8502a', b: '#5a1e10', c: '#f0a070', e: '#000000', g: '#a83a1a' },
  panther: { a: '#2a2a30', b: '#101014', c: '#5a5a66', e: '#7aff6a' },
  moss: { a: '#5a6a3a', b: '#2a3420', c: '#8aa060', e: '#c8ff6a', g: '#7ab03a' },
  marauder: { a: '#8a3a2a', b: '#3a1610', c: '#c89060', e: '#000', arch: 'eastern', hair: 2 },
  drowned: { a: '#3a5a5a', b: '#16262a', c: '#8aa8a0', e: '#000', arch: 'western', hair: 5, skin: '#8aa098' },
  corsair: { a: '#2a3a6a', b: '#141a30', c: '#d8c8a0', e: '#000', arch: 'archer', hair: 1 },
};
const palMat = (pal, part, extra = {}) => {
  const P = PALETTES[pal] || PALETTES.boar;
  const key = `${pal}:${part}`;
  if (part === 'eye') return mat(key, { color: '#100', emissive: P.e, emissiveIntensity: 1.8 });
  if (part === 'glow') return mat(key, { color: P.b, emissive: P.g || P.e, emissiveIntensity: 1.4, roughness: 0.6 });
  return mat(key, { color: P[part], roughness: 0.9, ...extra });
};

function mesh(geo, m, parent, pos = [0, 0, 0], rot = [0, 0, 0], scl) {
  const o = new THREE.Mesh(geo, m);
  o.position.set(...pos); o.rotation.set(...rot); if (scl) o.scale.set(...scl);
  o.castShadow = true; o.receiveShadow = true; parent.add(o);
  return o;
}

class Base {
  constructor() {
    this.group = new THREE.Group();
    this.root = new THREE.Group(); this.group.add(this.root);
    this.t = Math.random() * 10; this.gait = 0; this.move = 0;
    this.atk = 0; this.hitT = 0; this.dead = 0; this.isDead = false;
    this.fadeMats = null;
  }
  attack() { this.atk = 1; }
  hit() { this.hitT = 1; }
  die() { this.isDead = true; }
  revive() { this.isDead = false; this.dead = 0; this.setFade(1); }
  /** Fade out (corpse) by cloning materials once so shared ones stay opaque. */
  setFade(a) {
    if (a >= 1 && !this.fadeMats) return;
    if (!this.fadeMats) {
      this.fadeMats = [];
      this.group.traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; this.fadeMats.push(o.material); } });
    }
    this.fadeMats.forEach((m) => { m.opacity = a; m.depthWrite = a > 0.6; });
    this.group.traverse((o) => { if (o.isMesh) o.castShadow = a > 0.5; });
  }
  _common(dt, speed) {
    this.t += dt;
    this.move = damp(this.move, Math.min(1, speed / 2), 8, dt);
    this.gait += dt * (1.5 + speed * 2.2);
    this.atk = Math.max(0, this.atk - dt * 1.8);
    this.hitT = Math.max(0, this.hitT - dt * 4);
    this.dead = damp(this.dead, this.isDead ? 1 : 0, 5, dt);
  }
  dispose() {
    this.group.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); if (this.fadeMats?.includes(o.material)) o.material.dispose(); } });
    this.group.removeFromParent();
  }
}

// ------------------------------------------------------------------ jackal
class Jackal extends Base {
  constructor(pal = 'jackal') {
    super();
    this.radius = 0.6; this.height = 1.1;
    const fur = palMat(pal, 'a'), dark = palMat(pal, 'b'), belly = palMat(pal, 'c'), eye = palMat(pal, 'eye');
    const r = this.root;
    this.body = new THREE.Group(); this.body.position.y = 0.62; r.add(this.body);
    mesh(new THREE.CapsuleGeometry(0.2, 0.62, 6, 12), fur, this.body, [0, 0, 0], [Math.PI / 2, 0, 0]);
    mesh(new THREE.CapsuleGeometry(0.16, 0.4, 6, 10), belly, this.body, [0, -0.07, 0.02], [Math.PI / 2, 0, 0]);
    // head
    this.neck = new THREE.Group(); this.neck.position.set(0, 0.1, 0.42); this.body.add(this.neck);
    mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.3, 10), fur, this.neck, [0, 0.08, 0.06], [0.9, 0, 0]);
    this.head = new THREE.Group(); this.head.position.set(0, 0.2, 0.18); this.neck.add(this.head);
    mesh(new THREE.SphereGeometry(0.14, 14, 10), fur, this.head, [0, 0, 0], [0, 0, 0], [1, 0.9, 1.1]);
    mesh(new THREE.ConeGeometry(0.075, 0.28, 10), fur, this.head, [0, -0.03, 0.2], [Math.PI / 2, 0, 0]);
    mesh(new THREE.SphereGeometry(0.03, 8, 6), dark, this.head, [0, -0.03, 0.34]);
    this.jaw = mesh(new THREE.ConeGeometry(0.05, 0.2, 8), belly, this.head, [0, -0.08, 0.14], [Math.PI / 2, 0, 0]);
    for (const s of [-1, 1]) {
      mesh(new THREE.ConeGeometry(0.055, 0.2, 6), dark, this.head, [s * 0.08, 0.14, -0.02], [-0.2, 0, s * 0.25]);
      mesh(new THREE.SphereGeometry(0.022, 8, 6), eye, this.head, [s * 0.07, 0.03, 0.11]);
    }
    // tail
    this.tail = new THREE.Group(); this.tail.position.set(0, 0.06, -0.48); this.body.add(this.tail);
    mesh(new THREE.ConeGeometry(0.07, 0.48, 8), fur, this.tail, [0, -0.04, -0.22], [-Math.PI / 2 - 0.5, 0, 0]);
    mesh(new THREE.ConeGeometry(0.05, 0.12, 8), dark, this.tail, [0, -0.17, -0.42], [-Math.PI / 2 - 0.5, 0, 0]);
    // legs
    this.legs = [];
    for (const [x, z, o] of [[-0.13, 0.33, 0], [0.13, 0.33, Math.PI], [-0.13, -0.34, Math.PI], [0.13, -0.34, 0]]) {
      const hip = new THREE.Group(); hip.position.set(x, -0.05, z); this.body.add(hip);
      mesh(new THREE.CylinderGeometry(0.06, 0.045, 0.32, 8), fur, hip, [0, -0.16, 0]);
      const knee = new THREE.Group(); knee.position.y = -0.3; hip.add(knee);
      mesh(new THREE.CylinderGeometry(0.035, 0.03, 0.3, 8), dark, knee, [0, -0.14, 0]);
      mesh(new THREE.SphereGeometry(0.04, 8, 6), dark, knee, [0, -0.29, 0.02]);
      this.legs.push({ hip, knee, o, front: z > 0 });
    }
  }
  update(dt, speed) {
    this._common(dt, speed);
    const w = this.move, g = this.gait * 2.2, t = this.t;
    this.legs.forEach((l) => {
      l.hip.rotation.x = Math.sin(g + l.o) * 0.6 * w;
      l.knee.rotation.x = (l.front ? -1 : 1) * Math.max(0, Math.sin(g + l.o + 1.2)) * 0.6 * w;
    });
    this.body.position.y = 0.62 + Math.abs(Math.sin(g)) * 0.04 * w + Math.sin(t * 2) * 0.006;
    const lunge = Math.sin(Math.min(1, (1 - this.atk) * 1.2) * Math.PI) * (this.atk > 0 ? 1 : 0);
    this.body.position.z = lunge * 0.35;
    this.neck.rotation.x = -0.1 + lunge * 0.5 + Math.sin(t * 1.3) * 0.04 * (1 - w);
    this.jaw.rotation.x = Math.PI / 2 + lunge * 0.5;
    this.tail.rotation.y = Math.sin(t * 3 + g) * 0.3;
    this.tail.rotation.x = -0.2 + w * 0.3;
    this.body.rotation.x = -this.hitT * 0.25;
    this.root.rotation.z = this.dead * 1.5; this.root.position.y = this.dead * 0.05;
  }
}

// ------------------------------------------------------------------ scorpion
class Scorpion extends Base {
  constructor(pal = 'scorpion') {
    super();
    this.radius = 1.0; this.height = 1.3;
    const shell = palMat(pal, 'a', { roughness: 0.45, metalness: 0.15 });
    const edge = palMat(pal, 'c', { roughness: 0.5, metalness: 0.1 });
    const sting = palMat(pal, 'glow'), eye = palMat(pal, 'eye');
    this.body = new THREE.Group(); this.body.position.y = 0.42; this.root.add(this.body);
    for (let i = 0; i < 4; i++) {
      const s = 1 - i * 0.12;
      mesh(new THREE.SphereGeometry(0.34 * s, 14, 10), i % 2 ? edge : shell, this.body, [0, 0, 0.36 - i * 0.26], [0, 0, 0], [1.25, 0.45, 0.85]);
    }
    for (const s of [-1, 1]) mesh(new THREE.SphereGeometry(0.035, 8, 6), eye, this.body, [s * 0.1, 0.14, 0.6]);
    // pincers
    this.claws = [];
    for (const s of [-1, 1]) {
      const arm = new THREE.Group(); arm.position.set(s * 0.28, 0, 0.5); this.body.add(arm);
      mesh(new THREE.CylinderGeometry(0.05, 0.06, 0.45, 8), shell, arm, [s * 0.1, 0, 0.18], [Math.PI / 2, 0, -s * 0.5]);
      const fore = new THREE.Group(); fore.position.set(s * 0.2, 0, 0.36); arm.add(fore);
      mesh(new THREE.SphereGeometry(0.13, 12, 8), edge, fore, [0, 0, 0.14], [0, 0, 0], [0.8, 0.6, 1.3]);
      const pinch = new THREE.Group(); pinch.position.set(s * 0.05, 0, 0.26); fore.add(pinch);
      mesh(new THREE.ConeGeometry(0.05, 0.26, 6), shell, pinch, [0, 0, 0.1], [Math.PI / 2, 0, 0]);
      mesh(new THREE.ConeGeometry(0.04, 0.22, 6), shell, fore, [-s * 0.07, 0, 0.36], [Math.PI / 2, 0, 0]);
      this.claws.push({ arm, fore, pinch, s });
    }
    // tail: chain of segments curling over the back
    this.tailSegs = [];
    let parent = new THREE.Group(); parent.position.set(0, 0.05, -0.5); this.body.add(parent);
    for (let i = 0; i < 6; i++) {
      const seg = new THREE.Group(); parent.add(seg);
      mesh(new THREE.SphereGeometry(0.12 - i * 0.01, 10, 8), i % 2 ? edge : shell, seg, [0, 0, -0.09], [0, 0, 0], [1, 1, 1.4]);
      const next = new THREE.Group(); next.position.z = -0.2; seg.add(next);
      this.tailSegs.push(seg); parent = next;
    }
    this.stinger = mesh(new THREE.ConeGeometry(0.06, 0.3, 8), sting, parent, [0, -0.05, -0.12], [-Math.PI / 2 - 0.6, 0, 0]);
    // 8 legs
    this.legs = [];
    for (let i = 0; i < 4; i++) for (const s of [-1, 1]) {
      const hip = new THREE.Group(); hip.position.set(s * 0.3, 0, 0.3 - i * 0.22); this.body.add(hip);
      hip.rotation.y = s * (0.3 - i * 0.25);
      mesh(new THREE.CylinderGeometry(0.03, 0.035, 0.4, 6), shell, hip, [s * 0.18, 0.1, 0], [0, 0, s * 1.1]);
      const knee = new THREE.Group(); knee.position.set(s * 0.36, 0.2, 0); hip.add(knee);
      mesh(new THREE.CylinderGeometry(0.025, 0.012, 0.6, 6), edge, knee, [s * 0.12, -0.27, 0], [0, 0, -s * 0.4]);
      this.legs.push({ hip, phase: i * 1.3 + (s > 0 ? Math.PI : 0), s });
    }
  }
  update(dt, speed) {
    this._common(dt, speed);
    const w = this.move, g = this.gait * 2.6, t = this.t;
    this.legs.forEach((l) => { l.hip.rotation.x = Math.sin(g + l.phase) * 0.35 * w; l.hip.rotation.z = Math.max(0, Math.sin(g + l.phase + 1.5)) * 0.25 * w * l.s; });
    this.body.position.y = 0.42 + Math.sin(g * 2) * 0.02 * w;
    const strike = this.atk > 0 ? Math.sin(Math.min(1, (1 - this.atk) * 1.25) * Math.PI) : 0;
    this.tailSegs.forEach((s, i) => { s.rotation.x = 0.55 + Math.sin(t * 1.4 - i * 0.4) * 0.05 + strike * (i < 3 ? -0.15 : 0.35); });
    this.claws.forEach((c, i) => {
      c.arm.rotation.y = c.s * (0.15 + Math.sin(t * 1.1 + i) * 0.08) - c.s * strike * 0.3;
      c.pinch.rotation.y = c.s * (0.25 + Math.abs(Math.sin(t * 3 + i)) * 0.25);
    });
    this.body.rotation.x = -this.hitT * 0.15;
    this.root.rotation.z = this.dead * Math.PI * 0.95; this.root.position.y = this.dead * 0.55;
  }
}

// ------------------------------------------------------------------ boar
class Boar extends Base {
  constructor(pal = 'boar') {
    super();
    this.radius = 0.7; this.height = 1.1;
    const hide = palMat(pal, 'a', { roughness: 0.95 }), bristle = palMat(pal, 'b', { roughness: 1 });
    const ivory = mat('ivory', { color: '#efe3c6', roughness: 0.4 });
    const snout = palMat(pal, 'c', { roughness: 0.8 });
    const eye = palMat(pal, 'eye');
    this.body = new THREE.Group(); this.body.position.y = 0.56; this.root.add(this.body);
    mesh(new THREE.SphereGeometry(0.4, 16, 12), hide, this.body, [0, 0.02, 0], [0, 0, 0], [0.85, 0.82, 1.35]);
    mesh(new THREE.SphereGeometry(0.36, 14, 10), hide, this.body, [0, 0.08, 0.28], [0, 0, 0], [0.95, 0.95, 0.9]);
    for (let i = 0; i < 9; i++) mesh(new THREE.ConeGeometry(0.04, 0.16, 5), bristle, this.body, [0, 0.36 - i * 0.012, 0.36 - i * 0.09], [-0.3, 0, 0]);
    this.head = new THREE.Group(); this.head.position.set(0, 0.05, 0.56); this.body.add(this.head);
    mesh(new THREE.ConeGeometry(0.2, 0.42, 12), hide, this.head, [0, -0.02, 0.15], [Math.PI / 2, 0, 0]);
    mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.06, 12), snout, this.head, [0, -0.04, 0.37], [Math.PI / 2, 0, 0]);
    for (const s of [-1, 1]) {
      mesh(new THREE.ConeGeometry(0.03, 0.22, 6), ivory, this.head, [s * 0.1, 0.0, 0.3], [-0.6, 0, s * 0.5]);
      mesh(new THREE.SphereGeometry(0.03, 8, 6), eye, this.head, [s * 0.11, 0.09, 0.12]);
      mesh(new THREE.ConeGeometry(0.06, 0.14, 6), hide, this.head, [s * 0.13, 0.18, -0.02], [-0.4, 0, s * 0.5]);
    }
    this.legs = [];
    for (const [x, z, o] of [[-0.18, 0.32, 0], [0.18, 0.32, Math.PI], [-0.18, -0.3, Math.PI], [0.18, -0.3, 0]]) {
      const hip = new THREE.Group(); hip.position.set(x, -0.15, z); this.body.add(hip);
      mesh(new THREE.CylinderGeometry(0.08, 0.05, 0.38, 8), hide, hip, [0, -0.18, 0]);
      mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.06, 8), bristle, hip, [0, -0.38, 0]);
      this.legs.push({ hip, o });
    }
    this.tail = mesh(new THREE.CylinderGeometry(0.015, 0.01, 0.2, 5), bristle, this.body, [0, 0.12, -0.55], [-2.4, 0, 0]);
  }
  update(dt, speed) {
    this._common(dt, speed);
    const w = this.move, g = this.gait * 2.4, t = this.t;
    this.legs.forEach((l) => { l.hip.rotation.x = Math.sin(g + l.o) * 0.55 * w; });
    this.body.position.y = 0.56 + Math.abs(Math.sin(g)) * 0.05 * w;
    const gore = this.atk > 0 ? Math.sin(Math.min(1, (1 - this.atk) * 1.25) * Math.PI) : 0;
    this.head.rotation.x = 0.15 - gore * 0.7 + Math.sin(t * 1.7) * 0.05 * (1 - w);
    this.body.position.z = gore * 0.3;
    this.body.rotation.x = -this.hitT * 0.2 + (1 - w) * Math.sin(t * 1.2) * 0.01;
    this.tail.rotation.z = Math.sin(t * 8) * 0.4;
    this.root.rotation.z = this.dead * 1.5; this.root.position.y = this.dead * 0.1;
  }
}

// ------------------------------------------------------------------ spider
class Spider extends Base {
  constructor(pal = 'forest') {
    super();
    this.radius = 0.8; this.height = 0.9;
    const a = palMat(pal, 'a', { roughness: 0.6 }), b = palMat(pal, 'b', { roughness: 0.7 }), c = palMat(pal, 'c'), eye = palMat(pal, 'eye');
    this.body = new THREE.Group(); this.body.position.y = 0.55; this.root.add(this.body);
    this.abdomen = mesh(new THREE.SphereGeometry(0.42, 16, 12), a, this.body, [0, 0.12, -0.45], [0, 0, 0], [1, 0.85, 1.25]);
    mesh(new THREE.SphereGeometry(0.2, 10, 8), c, this.body, [0, 0.34, -0.5], [0, 0, 0], [1.2, 0.4, 1.6]);
    mesh(new THREE.SphereGeometry(0.26, 14, 10), b, this.body, [0, 0, 0.05], [0, 0, 0], [1, 0.8, 1.1]);
    this.head = new THREE.Group(); this.head.position.set(0, 0.02, 0.3); this.body.add(this.head);
    mesh(new THREE.SphereGeometry(0.16, 12, 10), a, this.head, [0, 0, 0.04]);
    for (let i = 0; i < 4; i++) mesh(new THREE.SphereGeometry(0.028, 8, 6), eye, this.head, [(i - 1.5) * 0.05, 0.08 + (i % 2) * 0.03, 0.16]);
    this.fangs = [];
    for (const s of [-1, 1]) this.fangs.push(mesh(new THREE.ConeGeometry(0.03, 0.16, 6), c, this.head, [s * 0.05, -0.08, 0.16], [Math.PI * 0.85, 0, 0]));
    this.legs = [];
    for (let i = 0; i < 4; i++) for (const s of [-1, 1]) {
      const hip = new THREE.Group(); hip.position.set(s * 0.18, 0.02, 0.18 - i * 0.12); hip.rotation.y = s * (Math.PI / 2) + (i - 1.5) * -0.35 * s; this.body.add(hip);
      const up = new THREE.Group(); up.rotation.z = 0; hip.add(up);
      const g1 = new THREE.CylinderGeometry(0.035, 0.03, 0.55, 6); g1.translate(0, 0.275, 0);
      const seg1 = mesh(g1, b, up); seg1.rotation.x = 0; up.rotation.x = 0;
      const k = new THREE.Group(); k.position.y = 0.55; up.add(k);
      const g2 = new THREE.CylinderGeometry(0.03, 0.012, 0.75, 6); g2.translate(0, 0.375, 0); mesh(g2, a, k);
      up.rotation.order = 'YXZ';
      this.legs.push({ up, k, phase: i * 1.6 + (s > 0 ? Math.PI : 0) });
    }
  }
  update(dt, speed) {
    this._common(dt, speed);
    const w = this.move, g = this.gait * 3, t = this.t;
    this.legs.forEach((l) => {
      l.up.rotation.x = 0.75 - Math.max(0, Math.sin(g + l.phase)) * 0.3 * w;   // lift
      l.up.rotation.y = Math.sin(g + l.phase + 1.4) * 0.3 * w;                   // swing
      l.k.rotation.x = 1.75;
    });
    this.body.position.y = 0.55 + Math.sin(g * 2) * 0.02 * w + Math.sin(t * 1.5) * 0.01;
    this.abdomen.rotation.x = Math.sin(t * 1.2) * 0.05;
    const bite = this.atk > 0 ? Math.sin(Math.min(1, (1 - this.atk) * 1.25) * Math.PI) : 0;
    this.body.rotation.x = -bite * 0.35 - this.hitT * 0.2;
    this.body.position.z = bite * 0.25;
    this.fangs.forEach((f, i) => { f.rotation.z = (i ? 1 : -1) * bite * 0.6; });
    this.root.rotation.z = this.dead * Math.PI; this.root.position.y = this.dead * 0.6;
  }
}

// ------------------------------------------------------------------ golem (stone / ice / magma)
class Golem extends Base {
  constructor(pal = 'granite') {
    super();
    this.radius = 0.95; this.height = 2.4;
    const a = palMat(pal, 'a', { roughness: 0.95, flatShading: true }), b = palMat(pal, 'b', { roughness: 1, flatShading: true });
    const c = palMat(pal, 'c', { roughness: 0.9, flatShading: true }), glow = palMat(pal, 'glow'), eye = palMat(pal, 'eye');
    const rock = (r, d = 0) => new THREE.DodecahedronGeometry(r, d);
    this.hips = new THREE.Group(); this.hips.position.y = 1.05; this.root.add(this.hips);
    mesh(rock(0.38), b, this.hips, [0, 0, 0], [0.3, 0.5, 0], [1.3, 0.8, 1]);
    this.torso = new THREE.Group(); this.torso.position.y = 0.3; this.hips.add(this.torso);
    mesh(rock(0.6, 1), a, this.torso, [0, 0.45, 0], [0.2, 0.3, 0.1], [1.25, 1.05, 0.9]);
    mesh(new THREE.OctahedronGeometry(0.16), glow, this.torso, [0, 0.45, 0.48]);
    for (const s of [-1, 1]) mesh(rock(0.32), c, this.torso, [s * 0.62, 0.85, 0], [s, 0.4, 0.2]);
    this.head = new THREE.Group(); this.head.position.set(0, 1.05, 0.12); this.torso.add(this.head);
    mesh(rock(0.24), a, this.head, [0, 0.08, 0], [0.4, 0.2, 0], [1.1, 0.85, 1]);
    for (const s of [-1, 1]) mesh(new THREE.SphereGeometry(0.04, 8, 6), eye, this.head, [s * 0.09, 0.1, 0.2]);
    // crystals on the back
    for (let i = 0; i < 4; i++) mesh(new THREE.ConeGeometry(0.08, 0.4 + i * 0.05, 5), glow, this.torso, [(i - 1.5) * 0.22, 0.95, -0.35], [-0.5, 0, (i - 1.5) * 0.3]);
    this.arms = [];
    for (const s of [-1, 1]) {
      const sh = new THREE.Group(); sh.position.set(s * 0.78, 0.75, 0); this.torso.add(sh);
      mesh(rock(0.22), b, sh, [0, -0.28, 0], [0.3, 0, 0], [0.9, 1.4, 0.9]);
      const el = new THREE.Group(); el.position.y = -0.6; sh.add(el);
      mesh(rock(0.2), a, el, [0, -0.28, 0.02], [0, 0.4, 0], [0.9, 1.4, 0.9]);
      mesh(rock(0.3), c, el, [0, -0.66, 0.05], [0.5, 0.2, 0]);
      this.arms.push({ sh, el, s });
    }
    this.legs = [];
    for (const s of [-1, 1]) {
      const hip = new THREE.Group(); hip.position.set(s * 0.34, -0.1, 0); this.hips.add(hip);
      mesh(rock(0.24), b, hip, [0, -0.38, 0], [0, 0.3, 0], [1, 1.5, 1]);
      mesh(rock(0.24), a, hip, [0, -0.85, 0.06], [0.3, 0, 0], [1.1, 0.7, 1.3]);
      this.legs.push({ hip, s });
    }
  }
  update(dt, speed) {
    this._common(dt, speed);
    const w = this.move, g = this.gait * 1.5, t = this.t;
    this.legs.forEach((l) => { l.hip.rotation.x = Math.sin(g + (l.s > 0 ? Math.PI : 0)) * 0.45 * w; });
    this.hips.position.y = 1.05 + Math.abs(Math.sin(g)) * 0.06 * w;
    this.torso.rotation.y = Math.sin(g) * 0.12 * w;
    const k = this.atk > 0 ? 1 - this.atk : 0, raise = k < 0.45 ? k / 0.45 : 1, slam = k < 0.45 ? 0 : Math.min(1, (k - 0.45) / 0.2);
    const env = this.atk > 0 ? Math.sin(Math.PI * Math.min(1, k * 1.1)) : 0;
    this.arms.forEach((a) => {
      a.sh.rotation.x = Math.sin(g + (a.s > 0 ? 0 : Math.PI)) * 0.35 * w + Math.sin(t * 0.9) * 0.03 + env * (-2.6 * raise + slam * 2.4);
      a.sh.rotation.z = a.s * 0.12;
      a.el.rotation.x = -0.35 - env * 0.4;
    });
    this.torso.rotation.x = env * slam * 0.35 - this.hitT * 0.15 + Math.sin(t * 0.8) * 0.02;
    this.root.rotation.x = -this.dead * 1.35; this.root.position.y = this.dead * 0.35;
  }
}

// ------------------------------------------------------------------ humanoid (bandits, cultists, soldiers)
/** Wraps the hero CharacterModel with tinted outfit materials and the monster interface. */
class Humanoid {
  constructor(pal = 'bandit') {
    const P = PALETTES[pal] || PALETTES.bandit;
    this.model = new CharacterModel({ archetype: P.arch || 'eastern', gender: 'male', hair: P.hair ?? 1, hairColor: 1, face: pal === 'bone' ? 0 : 1 });
    this.model.setReveal(1e9);
    const M = this.model.M;
    for (const k of ['torso', 'sleeve', 'robe', 'cloth', 'shoulder', 'skirt']) M[k]?.color?.set(P.a);
    for (const k of ['leg', 'forearm', 'hand', 'boot']) M[k]?.color?.set(P.c);
    if (P.skin) M.skin.color.set(P.skin);
    if (M.steel && pal !== 'miner') M.steel.color.set(P.c);
    this.group = new THREE.Group(); this.group.add(this.model.group);
    this.radius = 0.5; this.height = 1.8; this.fade = 1;
  }
  update(dt, speed) { this.model.setAnimation(speed > 0.4 ? 'walk' : 'idle'); this.model.animRate = Math.max(1, speed / 2.2); this.model.update(dt); }
  attack() { this.model.playAction('attack'); }
  hit() { this.model.playAction('hit'); }
  die() { this.model.setDead(true); }
  revive() { this.model.setDead(false); this.model.deadBlend = 0; this.setFade(1); }
  setFade(a) {
    if (a === this.fade) return; this.fade = a;
    this.model.materials.forEach((m) => { m.transparent = a < 1; m.opacity = a; m.depthWrite = a > 0.6; });
  }
  dispose() { this.model.dispose(); this.group.removeFromParent(); }
}

/**
 * Build a monster model for a bestiary entry.
 * @param {string} kind  boar | wolf | jackal | spider | scorpion | golem | humanoid
 * @param {{pal?: string, scale?: number, elite?: boolean}} opts
 */
export function createMonsterModel(kind, { pal, scale = 1, elite = false } = {}) {
  let m;
  switch (kind) {
    case 'wolf': case 'jackal': m = new Jackal(pal || 'jackal'); break;
    case 'scorpion': m = new Scorpion(pal || 'scorpion'); break;
    case 'spider': m = new Spider(pal || 'forest'); break;
    case 'golem': m = new Golem(pal || 'granite'); break;
    case 'humanoid': m = new Humanoid(pal || 'bandit'); break;
    default: m = new Boar(pal || (elite ? 'elite' : 'boar'));
  }
  if (scale !== 1) { m.group.scale.setScalar(scale); m.radius *= scale; m.height *= scale; }
  m.group.name = `monster:${kind}`;
  return m;
}
