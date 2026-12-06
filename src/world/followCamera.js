// Third-person orbit camera: right-drag (or Q/E) to rotate, wheel to zoom,
// smooth follow, terrain + building occlusion avoidance.
import * as THREE from 'three';
import { clamp, damp } from '../utils.js';

export class FollowCamera {
  constructor(camera, canvas) {
    this.camera = camera; this.canvas = canvas;
    this.yaw = Math.PI;        // camera sits behind the player (player faces +z when yaw=0)
    this.pitch = 0.32;
    this.dist = 9; this.distTarget = 9;
    this.minDist = 2.5; this.maxDist = 26;
    this.target = new THREE.Vector3();
    this.smoothTarget = new THREE.Vector3();
    this.sensitivity = 1;
    this.dragging = false;
    this.occlude = null;       // (head, dir, dist) => clear distance (buildings, walls)
    this.heightAt = null;
    this.keys = null;
    this._dir = new THREE.Vector3();
    this._bind();
  }

  _bind() {
    const c = this.canvas;
    this._down = (e) => {
      if (e.button === 2 || (e.button === 0 && e.altKey)) { this.dragging = true; this.lx = e.clientX; this.ly = e.clientY; c.setPointerCapture(e.pointerId); }
    };
    this._move = (e) => {
      if (!this.dragging) return;
      const s = 0.005 * this.sensitivity;
      this.yaw -= (e.clientX - this.lx) * s;
      this.pitch = clamp(this.pitch + (e.clientY - this.ly) * s, -0.15, 1.35);
      this.lx = e.clientX; this.ly = e.clientY;
    };
    this._up = (e) => { if (this.dragging) { this.dragging = false; try { c.releasePointerCapture(e.pointerId); } catch { /* noop */ } } };
    this._wheel = (e) => { e.preventDefault(); this.distTarget = clamp(this.distTarget * (e.deltaY > 0 ? 1.12 : 0.89), this.minDist, this.maxDist); };
    this._ctx = (e) => e.preventDefault();
  }

  attach() {
    const c = this.canvas;
    c.addEventListener('pointerdown', this._down); c.addEventListener('pointermove', this._move);
    c.addEventListener('pointerup', this._up); c.addEventListener('pointercancel', this._up);
    c.addEventListener('wheel', this._wheel, { passive: false }); c.addEventListener('contextmenu', this._ctx);
  }
  detach() {
    const c = this.canvas;
    c.removeEventListener('pointerdown', this._down); c.removeEventListener('pointermove', this._move);
    c.removeEventListener('pointerup', this._up); c.removeEventListener('pointercancel', this._up);
    c.removeEventListener('wheel', this._wheel); c.removeEventListener('contextmenu', this._ctx);
    this.dragging = false;
  }

  snap(focus, facingYaw) {
    this.yaw = facingYaw + Math.PI;
    this.target.copy(focus); this.smoothTarget.copy(focus);
    this.dist = this.distTarget;
    this.update(0);
  }

  /** Yaw of the camera's forward direction on the ground plane (for WASD). */
  get forwardYaw() { return this.yaw + Math.PI; }

  update(dt) {
    if (this.keys) {
      const rot = 1.8 * dt * this.sensitivity;
      if (this.keys.has('KeyQ')) this.yaw += rot;
      if (this.keys.has('KeyE')) this.yaw -= rot;
      if (this.keys.has('PageUp')) this.pitch = clamp(this.pitch + rot * 0.5, -0.15, 1.35);
      if (this.keys.has('PageDown')) this.pitch = clamp(this.pitch - rot * 0.5, -0.15, 1.35);
    }
    const k = dt ? 1 - Math.exp(-12 * dt) : 1;
    this.smoothTarget.lerp(this.target, k);
    this.dist = dt ? damp(this.dist, this.distTarget, 10, dt) : this.distTarget;

    const head = this.smoothTarget;
    const cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
    const dir = this._dir.set(Math.sin(this.yaw) * cp, sp, Math.cos(this.yaw) * cp); // from target to camera
    let d = this.dist;
    // occlusion: pull in if a building is between head and camera
    if (this.occlude) d = this.occlude(head, dir, d);
    const cam = this.camera;
    cam.position.copy(head).addScaledVector(dir, d);
    // keep above terrain
    if (this.heightAt) {
      const g = this.heightAt(cam.position.x, cam.position.z) + 0.6;
      if (cam.position.y < g) cam.position.y = g;
    }
    cam.lookAt(head);
  }
}
