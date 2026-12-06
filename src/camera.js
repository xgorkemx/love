// Cinematic camera rig: eased flights between shots, idle drift, mouse parallax.
import * as THREE from 'three';
import { clamp, damp, easeInOutCubic, lerp } from './utils.js';

export class CameraRig {
  constructor(camera) {
    this.camera = camera;
    this.pos = new THREE.Vector3(0, 2, 8);
    this.target = new THREE.Vector3(0, 1, 0);
    this.fov = camera.fov;
    this.flight = null;
    this.drift = { amp: 0.15, speed: 0.12, orbit: 0 }; // orbit = radians/sec slow orbit around target
    this.parallax = new THREE.Vector2();
    this.mouse = new THREE.Vector2();
    this.sensitivity = 1;
    this.parallaxStrength = 0.25;
    this.zoom = 0; // -1..1 user zoom offset (character screens)
    this.zoomTarget = 0;
    this._tmp = new THREE.Vector3();
    this._t = 0;
    window.addEventListener('pointermove', (e) => {
      this.mouse.set((e.clientX / window.innerWidth) * 2 - 1, (e.clientY / window.innerHeight) * 2 - 1);
    });
  }

  /** Jump instantly to a shot. */
  cut(shot) {
    this.flight?.resolve();
    this.flight = null;
    this.pos.copy(shot.pos); this.target.copy(shot.target);
    if (shot.fov) this.fov = shot.fov;
    if (shot.drift) Object.assign(this.drift, shot.drift);
  }

  /** Smoothly fly to a shot; resolves when done. */
  flyTo(shot, duration = 2.0) {
    this.flight?.resolve(); // a superseded flight resolves immediately
    return new Promise((resolve) => {
      this.flight = {
        fromPos: this.pos.clone(), fromTarget: this.target.clone(), fromFov: this.fov,
        toPos: shot.pos.clone(), toTarget: shot.target.clone(), toFov: shot.fov ?? this.fov,
        t: 0, duration: Math.max(0.01, duration), resolve, arc: shot.arc ?? 0.4,
      };
      if (shot.drift) Object.assign(this.drift, shot.drift);
    });
  }

  update(dt) {
    this._t += dt;
    const f = this.flight;
    if (f) {
      f.t = Math.min(1, f.t + dt / f.duration);
      const k = easeInOutCubic(f.t);
      this.pos.lerpVectors(f.fromPos, f.toPos, k);
      this.pos.y += Math.sin(k * Math.PI) * f.arc; // gentle crane arc
      this.target.lerpVectors(f.fromTarget, f.toTarget, k);
      this.fov = lerp(f.fromFov, f.toFov, k);
      if (f.t >= 1) { this.flight = null; f.resolve(); }
    } else if (this.drift.orbit) {
      // slow orbit around target (login screen showcase)
      const off = this._tmp.subVectors(this.pos, this.target);
      off.applyAxisAngle(THREE.Object3D.DEFAULT_UP, this.drift.orbit * dt);
      this.pos.copy(this.target).add(off);
    }

    // parallax follows mouse with smoothing
    const s = this.parallaxStrength * this.sensitivity;
    this.parallax.x = damp(this.parallax.x, this.mouse.x * s, 2.5, dt);
    this.parallax.y = damp(this.parallax.y, this.mouse.y * s, 2.5, dt);
    this.zoom = damp(this.zoom, this.zoomTarget, 6, dt);

    const t = this._t * this.drift.speed;
    const a = this.drift.amp;
    const cam = this.camera;
    // zoom moves camera along view direction
    const dir = this._tmp.subVectors(this.target, this.pos);
    const dist = dir.length();
    dir.normalize();
    cam.position.copy(this.pos).addScaledVector(dir, this.zoom * dist * 0.45);
    // build right vector for parallax
    const right = new THREE.Vector3().crossVectors(dir, THREE.Object3D.DEFAULT_UP).normalize();
    cam.position.addScaledVector(right, this.parallax.x + Math.sin(t * 2.1) * a);
    cam.position.y += -this.parallax.y * 0.6 + Math.sin(t * 1.7 + 1.3) * a * 0.6;
    cam.lookAt(this.target.x + Math.sin(t * 1.3) * a * 0.3, this.target.y + Math.cos(t) * a * 0.2, this.target.z);
    if (Math.abs(cam.fov - this.fov) > 0.01) { cam.fov = this.fov; cam.updateProjectionMatrix(); }
  }

  setZoom(z) { this.zoomTarget = clamp(z, -0.6, 0.7); }
}

export const shot = (pos, target, fov = 45, extra = {}) => ({
  pos: new THREE.Vector3(...pos), target: new THREE.Vector3(...target), fov, ...extra,
});
