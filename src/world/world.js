// GameWorld: glues the open-world environment, the player controller, the
// follow camera, the HUD and input together, and persists the player's position.
import * as THREE from 'three';
import { nextFrame } from '../utils.js';
import { CharacterModel } from '../characters.js';
import { createWorldEnvironment, regionAt, REGIONS } from './worldEnv.js';
import { PlayerController } from './player.js';
import { FollowCamera } from './followCamera.js';
import { HUD } from './hud.js';
import { buildBaseMap } from './minimap.js';
import { deriveStats } from './stats.js';

export const SPAWN = { x: 0, z: 54, yaw: Math.PI }; // just inside the south gate, facing north
const OCCLUDER_HEIGHT = { building: 7.5, temple: 13, wall: 9.5, stall: 3.2, ruin: 9 };
const MOVE_KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Space', 'KeyQ', 'KeyE', 'PageUp', 'PageDown']);

export class GameWorld {
  constructor({ engine, audio, toast, settings, onSystem }) {
    this.engine = engine; this.audio = audio; this.settings = settings;
    this.env = null; this.player = null; this.model = null; this.char = null; this.roster = null;
    this.active = false;
    this.cam = new FollowCamera(engine.camera, engine.renderer.domElement);
    this.hud = new HUD({ audio, toast, onSystem });
    this.hud.onCommand = (args) => this.command(args);
    this._ray = new THREE.Raycaster();
    this._ndc = new THREE.Vector2();
    this._fps = { frames: 0, t: 0 };
    this._bind();
  }

  // ---------------------------------------------------------------- loading
  async ensureEnvironment(progress) {
    if (this.env) { progress(1, 'Ready'); return; }
    progress(0.1, 'Shaping the dunes and meadows');
    await nextFrame(); await nextFrame();
    const steps = ['terrain', 'water', 'walls', 'temple', 'bazaar', 'houses', 'caravanserai', 'oasis', 'roads', 'wilderness', 'atmosphere'];
    this.env = createWorldEnvironment(this.engine, (s) => { const i = steps.indexOf(s); if (i >= 0) progress(0.1 + 0.5 * (i / steps.length), `Building ${s}`); });
    this.env.regionAt = regionAt;
    progress(0.62, 'Drawing the province map');
    await nextFrame();
    this.base = buildBaseMap(this.env);
    this.hud.bindWorld(this.base, this.env.mapFeatures.labels);
    progress(0.7, 'Compiling world shaders');
    await nextFrame();
    await this.engine.precompile(this.env);
    progress(0.85, 'Waking the townsfolk');
  }

  /** Spawn the given character (roster entry) and take over the engine. */
  async enter(char, roster, progress = () => {}) {
    await this.ensureEnvironment(progress);
    this.char = char; this.roster = roster;
    this.model?.dispose();
    this.model = new CharacterModel(char);
    this.model.setReveal(1e9);
    this.env.scene.add(this.model.group);
    progress(0.92, 'Placing your character');
    await this.engine.precompile(this.env);

    if (!this.player) {
      this.player = new PlayerController({ model: this.model, env: this.env, camera: this.engine.camera, audio: this.audio });
    } else {
      this.player.model = this.model; this.player.obj = this.model.group;
      this.model.onStep = () => { if (this.player.grounded) this.audio.play(this.player.surfaceSound()); };
    }
    this.player.keys.clear();
    this.player.setMoveTarget(null);
    const w = char.world;
    const ok = w && Number.isFinite(w.x) && Number.isFinite(w.z);
    this.player.spawn(ok ? w.x : SPAWN.x, ok ? w.z : SPAWN.z, ok ? w.yaw ?? SPAWN.yaw : SPAWN.yaw);
    this.player.running = true;

    this.stats = deriveStats(char);
    this.hud.clearChat();
    this.hud.setCharacter(char, this.stats);
    this.hud.close(true);
    this.hud.system('Welcome to Jade Caravan Online — Dunhuang server (local prototype).');
    this.hud.system('Phase 1 build: exploration only. Monsters, combat and quests arrive in later phases.');
    this.hud.system('Press H for controls. Chat is local until the multiplayer server (Phase 5) is online.', 'notice');

    this.cam.sensitivity = this.settings.get('mouseSensitivity') ?? 1;
    this.cam.keys = this.player.keys;
    this.cam.heightAt = (x, z) => this.env.heightfield.sample(x, z);
    this.cam.occlude = (head, dir, d) => this._occlude(head, dir, d);
    this.cam.target.copy(this.player.pos).add(new THREE.Vector3(0, 1.55, 0));
    this.cam.distTarget = 8.5;
    this.cam.pitch = 0.3;
    this.cam.snap(this.cam.target, this.player.yaw);

    this.engine.setEnvironment(this.env);
    this.engine.controller = this.cam;
    this._updater = (dt, t) => this.update(dt, t);
    this.engine.updaters.add(this._updater);
    this.cam.attach();
    this.active = true;
    this._saveT = 0;
    this.env.setFocus(this.player.pos);
    progress(1, 'Ready');
    window.addEventListener('beforeunload', this._onUnload);
  }

  /** Persist and release the engine. */
  leave() {
    if (!this.active) return;
    this.save();
    this.active = false;
    this.cam.detach();
    this.engine.updaters.delete(this._updater);
    this.engine.controller = null;
    this.player.keys.clear();
    this.hud.close(true);
    if (this.model) { this.model.dispose(); this.model = null; }
    window.removeEventListener('beforeunload', this._onUnload);
  }

  _onUnload = () => this.save();

  save() {
    if (!this.char || !this.player) return;
    const p = this.player.pos;
    this.char.world = { x: +p.x.toFixed(2), z: +p.z.toFixed(2), yaw: +this.player.yaw.toFixed(3) };
    this.char.location = REGIONS[regionAt(p.x, p.z)].name;
    this.char.lastPlayed = Date.now();
    this.roster?.save();
  }

  // ---------------------------------------------------------------- frame
  update(dt, t) {
    if (!this.active) return;
    const p = this.player;
    p.enabled = !this.hud.typing;
    p.update(dt, this.cam.forwardYaw);
    this.cam.target.set(p.pos.x, p.pos.y + 1.55, p.pos.z);
    this.env.setFocus(p.pos);
    const region = REGIONS[regionAt(p.pos.x, p.pos.z)].name;
    this.hud.update(p.pos, p.yaw, this.cam.yaw + Math.PI, region, window.devicePixelRatio || 1);

    this._saveT += dt;
    if (this._saveT > 5) { this._saveT = 0; this.save(); }
    // perf readout
    const f = this._fps; f.frames++; f.t += dt;
    if (f.t >= 1) {
      const info = this.engine.renderer.info.render;
      this.hud.setPerf(`${Math.round(f.frames / f.t)} FPS · ${info.calls} draws · ${(info.triangles / 1000).toFixed(0)}k tris`);
      f.frames = 0; f.t = 0;
      const d = new Date();
      this.hud.setClock(`${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`);
    }
  }

  /** Pull the camera in front of buildings/walls between it and the player. */
  _occlude(head, dir, d) {
    const col = this.env.collision, hf = this.env.heightfield;
    for (let s = 0.9; s < d; s += 0.45) {
      const x = head.x + dir.x * s, y = head.y + dir.y * s, z = head.z + dir.z * s;
      for (const c of col.nearby(x, z)) {
        if (c.type !== 'b') continue;
        const ht = OCCLUDER_HEIGHT[c.tag]; if (!ht) continue;
        const dx = x - c.x, dz = z - c.z;
        const lx = dx * c.cos - dz * c.sin, lz = dx * c.sin + dz * c.cos;
        if (Math.abs(lx) < c.hx + 0.2 && Math.abs(lz) < c.hz + 0.2 && y < hf.sample(c.x, c.z) + ht) return Math.max(1.4, s - 0.35);
      }
    }
    return d;
  }

  /** Ray-march the heightfield under the cursor (precise and cheap). */
  pickGround(clientX, clientY) {
    const el = this.engine.renderer.domElement, r = el.getBoundingClientRect();
    this._ndc.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    this._ray.setFromCamera(this._ndc, this.engine.camera);
    const o = this._ray.ray.origin, d = this._ray.ray.direction, hf = this.env.heightfield;
    let prev = 0;
    for (let s = 0.5; s < 220; s += Math.max(0.25, s * 0.02)) {
      const y = o.y + d.y * s, g = hf.sample(o.x + d.x * s, o.z + d.z * s);
      if (y <= g) {
        let a = prev, b = s;
        for (let i = 0; i < 12; i++) { const m = (a + b) / 2; (o.y + d.y * m <= hf.sample(o.x + d.x * m, o.z + d.z * m)) ? (b = m) : (a = m); }
        const x = o.x + d.x * b, z = o.z + d.z * b;
        return new THREE.Vector3(x, hf.sample(x, z), z);
      }
      prev = s;
    }
    return null;
  }

  // ---------------------------------------------------------------- input
  _bind() {
    document.addEventListener('keydown', (e) => {
      if (!this.active || document.querySelector('.modal.open')) return;
      if (this.hud.typing) return;
      const k = e.code;
      if (MOVE_KEYS.has(k)) { e.preventDefault(); this.player.keys.add(k); }
      if (k === 'ShiftLeft' || k === 'ShiftRight') this.player.running = false;
      if (e.repeat) return;
      if (k === 'KeyR') { this.player.running = !this.player.running; this.hud.system(this.player.running ? 'Running.' : 'Walking.'); }
      else if (k === 'Enter') { e.preventDefault(); this.hud.focusChat(); }
      else if (k === 'KeyC') this.hud.toggle('character');
      else if (k === 'KeyM') this.hud.toggle('map');
      else if (k === 'KeyH' || k === 'F1') { e.preventDefault(); this.hud.toggle('help'); }
      else if (k === 'KeyI') this.hud.toggle('inventory');
      else if (k === 'KeyK') this.hud.toggle('skills');
      else if (k === 'KeyJ') this.hud.toggle('quests');
      else if (k === 'Escape') { if (!this.hud.close()) this.hud.toggle('system'); }
    });
    document.addEventListener('keyup', (e) => {
      if (!this.player) return;
      this.player.keys.delete(e.code);
      if (e.code === 'ShiftLeft' || e.code === 'ShiftRight') this.player.running = true;
    });
    window.addEventListener('blur', () => this.player?.keys.clear());
    const canvas = this.engine.renderer.domElement;
    let down = null;
    canvas.addEventListener('pointerdown', (e) => { if (this.active && e.button === 0 && !e.altKey) down = { x: e.clientX, y: e.clientY }; });
    canvas.addEventListener('pointerup', (e) => {
      if (!this.active || !down || e.button !== 0) return;
      const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y); down = null;
      if (moved > 6) return;
      this.hud.input.blur();
      const p = this.pickGround(e.clientX, e.clientY);
      if (p && p.distanceTo(this.player.pos) < 150) this.player.setMoveTarget(p);
    });
  }

  command([cmd, ...args]) {
    const p = this.player.pos;
    switch ((cmd || '').toLowerCase()) {
      case 'help': this.hud.system('Commands: /help, /loc, /stuck, /clear'); break;
      case 'loc': this.hud.system(`${REGIONS[regionAt(p.x, p.z)].name} — X ${p.x.toFixed(1)}, Y ${(-p.z).toFixed(1)}, height ${p.y.toFixed(1)}`); break;
      case 'stuck': this.player.spawn(SPAWN.x, SPAWN.z, SPAWN.yaw); this.cam.snap(this.cam.target.set(SPAWN.x, this.player.pos.y + 1.55, SPAWN.z), SPAWN.yaw); this.hud.system('You were returned to the south gate.', 'notice'); break;
      case 'clear': this.hud.log.replaceChildren(); break;
      default: this.hud.system(`Unknown command "/${cmd}". Type /help.`, 'error');
    }
  }
}

