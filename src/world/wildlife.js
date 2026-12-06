// Harmless wildlife around the player: deer and rabbits that graze, wander and
// flee, bird flocks circling over the land, fish in rivers, butterflies by day
// and fireflies at night. Spawned near the player and recycled when far away.
import * as THREE from 'three';
import { dominantStyle } from './terrain.js';

const mat = (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.9 });
function deerModel() {
  const g = new THREE.Group(), fur = mat('#8a5a34'), light = mat('#d8b890'), dark = mat('#3a2818');
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.28, 0.9, 4, 8), fur); body.rotation.x = Math.PI / 2; body.position.y = 1.05; g.add(body);
  const neck = new THREE.Group(); neck.position.set(0, 1.25, 0.5); g.add(neck);
  const n = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.14, 0.6, 6), fur); n.position.y = 0.25; n.rotation.x = 0.4; neck.add(n);
  const head = new THREE.Mesh(new THREE.ConeGeometry(0.13, 0.42, 6), fur); head.rotation.x = Math.PI / 2; head.position.set(0, 0.55, 0.22); neck.add(head);
  for (const s of [-1, 1]) { const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.03, 0.5, 4), dark); ant.position.set(s * 0.08, 0.8, 0.1); ant.rotation.z = s * 0.4; neck.add(ant); }
  const tail = new THREE.Mesh(new THREE.SphereGeometry(0.08, 6, 4), light); tail.position.set(0, 1.15, -0.6); g.add(tail);
  const legs = [];
  for (const [x, z] of [[-0.14, 0.42], [0.14, 0.42], [-0.14, -0.42], [0.14, -0.42]]) { const hip = new THREE.Group(); hip.position.set(x, 0.95, z); const l = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.03, 0.95, 5), fur); l.position.y = -0.47; hip.add(l); g.add(hip); legs.push(hip); }
  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  return { g, legs, neck, speed: 7 };
}
function rabbitModel() {
  const g = new THREE.Group(), fur = mat('#a89a88');
  const body = new THREE.Mesh(new THREE.SphereGeometry(0.16, 8, 6), fur); body.scale.set(1, 0.9, 1.4); body.position.y = 0.17; g.add(body);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.09, 8, 6), fur); head.position.set(0, 0.28, 0.18); g.add(head);
  for (const s of [-1, 1]) { const e = new THREE.Mesh(new THREE.CapsuleGeometry(0.025, 0.14, 2, 4), fur); e.position.set(s * 0.04, 0.4, 0.15); e.rotation.x = -0.3; g.add(e); }
  return { g, legs: [], neck: head, speed: 8, hop: true };
}

export function createWildlife(scene, hf, blocked) {
  const group = new THREE.Group(); group.name = 'wildlife'; scene.add(group);
  const animals = [];
  // birds: instanced V shapes
  const birdGeo = new THREE.BufferGeometry();
  birdGeo.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0.2, -0.6, 0.1, -0.1, 0, 0, -0.15, 0, 0, 0.2, 0.6, 0.1, -0.1, 0, 0, -0.15], 3));
  birdGeo.computeVertexNormals();
  const NB = 24, birds = new THREE.InstancedMesh(birdGeo, new THREE.MeshBasicMaterial({ color: '#2a2622', side: THREE.DoubleSide }), NB);
  birds.frustumCulled = false; group.add(birds);
  const flock = { x: 0, z: 0, y: 30, r: 26, t: 0, phase: Array.from({ length: NB }, () => Math.random() * 6.28) };
  // fish
  const fishGeo = new THREE.ConeGeometry(0.08, 0.45, 5); fishGeo.rotateX(Math.PI / 2);
  const NF = 10, fish = new THREE.InstancedMesh(fishGeo, mat('#4a5a5a'), NF); fish.frustumCulled = false; group.add(fish);
  const fishState = { home: null, ph: Array.from({ length: NF }, () => Math.random() * 6.28) };
  // butterflies (day) and fireflies (night)
  const pts = (color, size, n) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3)); const p = new THREE.Points(g, new THREE.PointsMaterial({ color, size, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); p.frustumCulled = false; group.add(p); return p; };
  const butter = pts('#ffd86a', 0.16, 30), flies = pts('#c8ff6a', 0.14, 60);
  const bseed = Array.from({ length: 60 }, () => [Math.random() * 40 - 20, Math.random() * 40 - 20, Math.random() * 6.28]);
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), v = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1);
  let spawnT = 0;
  const night = () => scene.userData.night || 0;

  const trySpawn = (p) => {
    for (let k = 0; k < 6; k++) {
      const a = Math.random() * Math.PI * 2, d = 45 + Math.random() * 45, x = p.x + Math.cos(a) * d, z = p.z + Math.sin(a) * d;
      if (!hf.inBounds(x, z, 60) || blocked(x, z)) continue;
      const st = dominantStyle(x, z);
      if (!['meadow', 'forest', 'steppe', 'mountain', 'swamp'].includes(st)) continue;
      if (hf.waterAt(x, z) > hf.ground(x, z) - 0.3) continue;
      const deer = st === 'forest' || st === 'mountain' ? Math.random() < 0.6 : Math.random() < 0.3;
      const m = deer ? deerModel() : rabbitModel();
      group.add(m.g);
      animals.push({ ...m, pos: new THREE.Vector3(x, hf.ground(x, z), z), yaw: Math.random() * 6.28, state: 'graze', t: 1 + Math.random() * 4, gait: 0, target: null, kind: deer ? 'deer' : 'rabbit' });
      return;
    }
  };

  return {
    group,
    update(dt, p, t) {
      if (!dt) return;
      // ---- ground animals
      spawnT -= dt;
      if (spawnT <= 0) { spawnT = 1.5; if (animals.length < 10) trySpawn(p); }
      for (let i = animals.length - 1; i >= 0; i--) {
        const a = animals[i];
        const d = a.pos.distanceTo(p);
        if (d > 130) { group.remove(a.g); a.g.traverse((o) => o.geometry?.dispose()); animals.splice(i, 1); continue; }
        a.t -= dt;
        if (d < (a.kind === 'deer' ? 14 : 8) && a.state !== 'flee') { a.state = 'flee'; a.t = 4; }
        let speed = 0;
        if (a.state === 'flee') {
          const want = Math.atan2(a.pos.x - p.x, a.pos.z - p.z); let df = want - a.yaw; df = Math.atan2(Math.sin(df), Math.cos(df)); a.yaw += df * Math.min(1, dt * 6);
          speed = a.speed; if (a.t <= 0) { a.state = 'graze'; a.t = 3; }
        } else if (a.state === 'walk') {
          speed = a.speed * 0.2; if (a.t <= 0) { a.state = 'graze'; a.t = 2 + Math.random() * 5; }
        } else if (a.t <= 0) { a.state = 'walk'; a.t = 2 + Math.random() * 3; a.yaw += (Math.random() - 0.5) * 2; }
        if (speed) {
          const nx = a.pos.x + Math.sin(a.yaw) * speed * dt, nz = a.pos.z + Math.cos(a.yaw) * speed * dt;
          if (hf.waterAt(nx, nz) < hf.ground(nx, nz) - 0.2 && hf.normal(nx, nz).y > 0.75 && !blocked(nx, nz)) { a.pos.x = nx; a.pos.z = nz; } else a.yaw += 1.2;
          a.gait += dt * speed * 2.2;
        }
        a.pos.y = hf.ground(a.pos.x, a.pos.z) + (a.hop && speed ? Math.abs(Math.sin(a.gait * 1.5)) * 0.25 : 0);
        a.g.position.copy(a.pos); a.g.rotation.y = a.yaw;
        a.legs.forEach((l, k) => { l.rotation.x = speed ? Math.sin(a.gait + (k % 2 ? Math.PI : 0) + (k > 1 ? 1 : 0)) * 0.6 : 0; });
        if (a.neck) a.neck.rotation.x = a.state === 'graze' ? 1.0 + Math.sin(t * 2 + i) * 0.1 : 0;
        a.g.visible = d < 110;
      }
      // ---- birds (by day, outside the snow peaks)
      const day = 1 - night();
      birds.visible = day > 0.3;
      if (birds.visible) {
        flock.t += dt;
        if (Math.hypot(flock.x - p.x, flock.z - p.z) > 120) { flock.x = p.x + (Math.random() - 0.5) * 80; flock.z = p.z + (Math.random() - 0.5) * 80; flock.y = hf.ground(flock.x, flock.z) + 25 + Math.random() * 15; }
        flock.x += Math.sin(flock.t * 0.05) * dt * 3; flock.z += Math.cos(flock.t * 0.04) * dt * 3;
        for (let i = 0; i < NB; i++) {
          const ph = flock.phase[i], ang = flock.t * 0.35 + ph, rr = flock.r * (0.6 + (i % 5) * 0.1);
          v.set(flock.x + Math.cos(ang) * rr, flock.y + Math.sin(flock.t * 0.8 + ph) * 2 + (i % 3), flock.z + Math.sin(ang) * rr);
          e.set(0, -ang, Math.sin(t * 9 + ph) * 0.5); q.setFromEuler(e);
          const flap = 0.6 + Math.abs(Math.sin(t * 9 + ph)) * 0.6;
          m4.compose(v, q, one.set(flap, 1, 1)); birds.setMatrixAt(i, m4);
        }
        birds.instanceMatrix.needsUpdate = true;
      }
      // ---- fish near the player if water is close
      if (!fishState.home || fishState.home.distanceTo(p) > 40) {
        fishState.home = null;
        for (let k = 0; k < 12; k++) {
          const a = k / 12 * Math.PI * 2, x = p.x + Math.cos(a) * 14, z = p.z + Math.sin(a) * 14;
          const w = hf.waterAt(x, z);
          if (w > hf.ground(x, z) + 1.2) { fishState.home = new THREE.Vector3(x, w - 0.5, z); break; }
        }
      }
      fish.visible = !!fishState.home;
      if (fish.visible) {
        for (let i = 0; i < NF; i++) {
          const ph = fishState.ph[i], ang = t * 0.5 + ph, rr = 2 + (i % 4);
          v.set(fishState.home.x + Math.cos(ang) * rr, fishState.home.y - (i % 3) * 0.2, fishState.home.z + Math.sin(ang) * rr);
          q.setFromEuler(e.set(0, -ang, 0)); m4.compose(v, q, one.set(1, 1, 1)); fish.setMatrixAt(i, m4);
        }
        fish.instanceMatrix.needsUpdate = true;
      }
      // ---- butterflies by day in green places, fireflies at night
      const st = dominantStyle(p.x, p.z), green = ['meadow', 'forest', 'swamp', 'steppe'].includes(st);
      butter.visible = green && day > 0.5; flies.visible = green && night() > 0.5;
      for (const [pp, n, amp] of [[butter, 30, 1], [flies, 60, 2]]) {
        if (!pp.visible) continue;
        const arr = pp.geometry.attributes.position.array;
        for (let i = 0; i < n; i++) {
          const [bx, bz, ph] = bseed[i];
          arr[i * 3] = p.x + bx + Math.sin(t * 0.7 + ph) * amp * 2; arr[i * 3 + 2] = p.z + bz + Math.cos(t * 0.5 + ph) * amp * 2;
          arr[i * 3 + 1] = hf.ground(arr[i * 3], arr[i * 3 + 2]) + 0.6 + Math.abs(Math.sin(t * 3 + ph)) * amp * 0.6;
        }
        pp.geometry.attributes.position.needsUpdate = true;
      }
    },
  };
}
