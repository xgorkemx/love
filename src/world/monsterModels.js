// Procedural, rigged monster models with gait, attack, hit and death motion.
// Every model faces +z, stands on y=0 and exposes the same small interface:
//   { group, radius, height, update(dt, speed), attack(), hit(), die(), revive(), setFade(a), dispose() }
import * as THREE from 'three';
import { damp } from '../utils.js';

const shared = new Map();
function mat(key, opts) {
  if (!shared.has(key)) shared.set(key, new THREE.MeshStandardMaterial(opts));
  return shared.get(key);
}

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
  constructor() {
    super();
    this.radius = 0.6; this.height = 1.1;
    const fur = mat('jackalFur', { color: '#b88a52', roughness: 0.95 });
    const dark = mat('jackalDark', { color: '#5a3d22', roughness: 0.95 });
    const belly = mat('jackalBelly', { color: '#e2c79a', roughness: 0.95 });
    const eye = mat('eyeGlow', { color: '#200', emissive: '#ffb347', emissiveIntensity: 1.6 });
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
  constructor() {
    super();
    this.radius = 1.0; this.height = 1.3;
    const shell = mat('scorpShell', { color: '#5b3b1c', roughness: 0.45, metalness: 0.15 });
    const edge = mat('scorpEdge', { color: '#a06a2f', roughness: 0.5, metalness: 0.1 });
    const sting = mat('scorpSting', { color: '#2a1208', roughness: 0.3, emissive: '#7a2b06', emissiveIntensity: 0.6 });
    const eye = mat('eyeRed', { color: '#100', emissive: '#ff3a2a', emissiveIntensity: 2 });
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
  constructor(elite = false) {
    super();
    const k = elite ? 1.9 : 1;
    this.radius = 0.7 * k; this.height = 1.1 * k;
    const hide = elite ? mat('boarHideElite', { color: '#2f2620', roughness: 0.95 }) : mat('boarHide', { color: '#6b4a32', roughness: 0.95 });
    const bristle = mat('boarBristle', { color: '#2a1d14', roughness: 1 });
    const ivory = mat('ivory', { color: '#efe3c6', roughness: 0.4 });
    const snout = mat('boarSnout', { color: '#b77a6a', roughness: 0.8 });
    const eye = elite ? mat('eyeRed', { color: '#100', emissive: '#ff3a2a', emissiveIntensity: 2 }) : mat('eyeDark', { color: '#0b0705', roughness: 0.3 });
    this.root.scale.setScalar(k);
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

export function createMonsterModel(kind, { elite = false } = {}) {
  const m = kind === 'jackal' ? new Jackal() : kind === 'scorpion' ? new Scorpion() : new Boar(elite);
  m.group.name = `monster:${kind}`;
  return m;
}
