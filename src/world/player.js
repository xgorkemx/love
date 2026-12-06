// Player controller: keyboard (camera-relative WASD) and click-to-move,
// walk/run, jump with gravity, terrain following, slope and water limits,
// static collision, and animation driving.
import * as THREE from 'three';
import { clamp, damp } from '../utils.js';
import { WORLD } from './terrain.js';

const WALK = 3.4, RUN = 6.6, ACCEL = 14, GRAVITY = 22, JUMP_V = 7.2, RADIUS = 0.42, MAX_SLOPE = 0.78;

export class PlayerController {
  constructor({ model, env, camera, audio }) {
    this.model = model; this.env = env; this.camera = camera; this.audio = audio;
    this.obj = model.group;
    this.pos = new THREE.Vector3();
    this.vel = new THREE.Vector3();
    this.yaw = 0;               // facing (radians, 0 = +z)
    this.vy = 0; this.grounded = true;
    this.running = true;
    this.keys = new Set();
    this.moveTarget = null;     // click-to-move destination
    this.enabled = true;
    this.distance = 0;          // metres travelled (stats)
    this.radius = RADIUS;
    this.dead = false;
    this.inputMoving = false;   // true while movement keys are held (cancels auto-attack)
    this._tmp = new THREE.Vector3();
    this.marker = this._makeMarker();
    env.scene.add(this.marker);
    model.onStep = () => { if (this.grounded) audio.play(this.surfaceSound()); };
  }

  _makeMarker() {
    const g = new THREE.Group();
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.35, 0.5, 32), new THREE.MeshBasicMaterial({ color: '#ffd77a', transparent: true, opacity: 0.9, depthWrite: false }));
    ring.rotation.x = -Math.PI / 2; g.add(ring);
    const inner = new THREE.Mesh(new THREE.RingGeometry(0.08, 0.16, 24), ring.material); inner.rotation.x = -Math.PI / 2; g.add(inner);
    g.visible = false;
    g.userData.update = (t) => { const s = 1 + Math.sin(t * 6) * 0.12; ring.scale.set(s, s, s); };
    return g;
  }

  spawn(x, z, yaw = 0) {
    const y = this.env.heightfield.sample(x, z);
    this.pos.set(x, y, z); this.vel.set(0, 0, 0); this.vy = 0; this.grounded = true;
    this.yaw = yaw;
    this.env.collision.resolve(this.pos, RADIUS);
    this._apply();
  }

  /** Click-to-move destination (already projected on the ground). */
  setMoveTarget(p, { silent = false } = {}) {
    this.moveTarget = p ? p.clone() : null;
    this.marker.visible = !!p && !silent;
    if (p) this.marker.position.set(p.x, p.y + 0.06, p.z);
  }

  /** Turn to face a point (used while attacking). */
  faceTowards(p, dt) {
    const target = Math.atan2(p.x - this.pos.x, p.z - this.pos.z);
    let diff = target - this.yaw; diff = Math.atan2(Math.sin(diff), Math.cos(diff));
    this.yaw += diff * (1 - Math.exp(-16 * dt));
  }

  surfaceSound() {
    const surf = this.env.surfaceAt?.(this.pos.x, this.pos.z) || 'grass';
    return surf === 'sand' || surf === 'snow' ? 'stepSand' : surf === 'stone' ? 'stepStone' : 'stepGrass';
  }

  /** @param camYaw yaw of the camera, so WASD is camera-relative */
  update(dt, camYaw) {
    const k = this.keys;
    let ix = 0, iz = 0;
    if (this.enabled) {
      if (k.has('KeyW') || k.has('ArrowUp')) iz += 1;
      if (k.has('KeyS') || k.has('ArrowDown')) iz -= 1;
      if (k.has('KeyA') || k.has('ArrowLeft')) ix += 1;
      if (k.has('KeyD') || k.has('ArrowRight')) ix -= 1;
    }
    const wish = this._tmp.set(0, 0, 0);
    this.inputMoving = !!(ix || iz);
    if (ix || iz) {
      this.setMoveTarget(null); // keyboard cancels click-to-move
      const s = Math.sin(camYaw), c = Math.cos(camYaw);
      // forward = camera look direction projected on ground
      wish.set(s * iz + c * ix, 0, c * iz - s * ix).normalize();
    } else if (this.moveTarget && !this.dead) {
      wish.set(this.moveTarget.x - this.pos.x, 0, this.moveTarget.z - this.pos.z);
      const d = wish.length();
      if (d < 0.35) this.setMoveTarget(null), wish.set(0, 0, 0);
      else wish.divideScalar(d);
    }
    const speed = (this.running ? RUN : WALK) * (this.grounded ? 1 : 0.85) * (this.speedMul || 1);
    const tvx = wish.x * speed, tvz = wish.z * speed;
    const a = 1 - Math.exp(-ACCEL * dt);
    this.vel.x += (tvx - this.vel.x) * a;
    this.vel.z += (tvz - this.vel.z) * a;

    // facing follows movement
    if (wish.lengthSq() > 0) {
      const target = Math.atan2(wish.x, wish.z);
      let diff = target - this.yaw; diff = Math.atan2(Math.sin(diff), Math.cos(diff));
      this.yaw += diff * (1 - Math.exp(-14 * dt));
    }

    // horizontal move with slope limit
    const hf = this.env.heightfield;
    const prev = { x: this.pos.x, z: this.pos.z };
    const nx = this.pos.x + this.vel.x * dt, nz = this.pos.z + this.vel.z * dt;
    const h0 = hf.sample(this.pos.x, this.pos.z), h1 = hf.sample(nx, nz);
    const step = Math.hypot(nx - this.pos.x, nz - this.pos.z);
    const slope = step > 1e-5 ? (h1 - h0) / step : 0;
    const deepWater = hf.waterAt(nx, nz) - h1 > 0.9;   // wading is fine, swimming is not (bridges count as land)
    if ((slope > MAX_SLOPE && this.grounded) || deepWater) {
      // blocked: slide along the contour instead of climbing
      this.vel.multiplyScalar(0.2);
      if (this.moveTarget) this.setMoveTarget(null);
    } else { this.pos.x = nx; this.pos.z = nz; }
    // world bounds
    this.pos.x = clamp(this.pos.x, WORLD.x0 + 12, WORLD.x1 - 12);
    this.pos.z = clamp(this.pos.z, WORLD.z0 + 12, WORLD.z1 - 12);
    // static obstacles
    if (this.env.collision.resolve(this.pos, RADIUS) && this.moveTarget) {
      // if pushed away while auto-walking and making no progress, give up
      if (Math.hypot(this.pos.x - prev.x, this.pos.z - prev.z) < 0.004) this.setMoveTarget(null);
    }

    // vertical: jump + gravity + ground snap
    const ground = hf.sample(this.pos.x, this.pos.z);
    if (this.enabled && !this.dead && k.has('Space') && this.grounded) { this.vy = JUMP_V; this.grounded = false; this.audio.play('jump'); }
    if (!this.grounded) {
      this.vy -= GRAVITY * dt;
      this.pos.y += this.vy * dt;
      if (this.pos.y <= ground) { this.pos.y = ground; this.vy = 0; this.grounded = true; this.audio.play(this.surfaceSound()); }
    } else {
      // follow terrain smoothly downward, snap upward
      this.pos.y = ground > this.pos.y ? ground : damp(this.pos.y, ground, 30, dt);
      if (this.pos.y - ground > 0.6) this.grounded = false;
    }

    const hs = Math.hypot(this.vel.x, this.vel.z);
    this.distance += hs * dt;
    // animation
    const m = this.model;
    m.setAnimation(hs > 0.4 ? 'walk' : 'idle');
    m.animRate = clamp(hs / WALK, 0.6, 2.0);
    m.lean = damp(m.lean, clamp((hs - WALK) / (RUN - WALK), 0, 1), 6, dt);
    m.airborne = damp(m.airborne, this.grounded ? 0 : 1, 12, dt);
    m.update(dt);
    this._apply();
    return hs;
  }

  _apply() {
    this.obj.position.copy(this.pos);
    this.obj.rotation.y = this.yaw;
  }
}
