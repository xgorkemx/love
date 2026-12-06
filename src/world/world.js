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
import { MonsterManager } from './monsters.js';
import { CombatSystem } from './combat.js';
import { NpcManager, TALK_RANGE } from './npcs.js';
import { Panels } from './panels.js';
import { onKill as questKill, QUESTS } from '../logic/quests.js';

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
    this.panels = new Panels({ hud: this.hud, audio });
    this.hud.panels = this.panels;
    this.panels.bind(this);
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
    progress(0.78, 'Releasing the beasts of the wilds');
    await nextFrame();
    this.monsters = new MonsterManager(this.env);
    this.npcs = new NpcManager(this.env, this.hud.fxLayer);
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
    const ok = w && Number.isFinite(w.x) && Number.isFinite(w.z) && !(char.hp <= 0);
    this.player.spawn(ok ? w.x : SPAWN.x, ok ? w.z : SPAWN.z, ok ? w.yaw ?? SPAWN.yaw : SPAWN.yaw);
    this.player.running = true;
    this.player.dead = false; this.player.enabled = true;

    this.hud.clearChat();
    this.hud.clearOverlay();
    this.combat?.dispose();
    this.hud.char = char;
    this.combat = new CombatSystem({
      env: this.env, player: this.player, monsters: this.monsters, hud: this.hud, audio: this.audio, char,
      onDeath: (killer, lost) => this.hud.showDeath(`Slain by ${killer.def.name} (Lv ${killer.level}).${lost ? ` You lost ${lost} EXP.` : ''}`),
      onChange: () => { this._dirty = true; this.panels.refresh(); },
    });
    this.combat.onKill = (m) => {
      for (const id of new Set(questKill(char, m.key))) {
        const o = char.quests[id];
        const q = QUESTS[id], i = q.objectives.findIndex((x) => x.monster === m.key);
        this.hud.system(`${q.title}: ${q.objectives[i].label} ${Math.min(o.progress[i], q.objectives[i].count)}/${q.objectives[i].count}`, 'notice');
      }
      this.panels.refresh();
    };
    this.combat.onLoot = () => this.panels.refresh();
    this.npcs.attach();
    this.panels.closeAll();
    this.panels.renderTracker();
    this.talkTarget = null;
    this.hud.setCharacter(char, this.combat.stats);
    this.combat._pushStats();
    this.hud.setGold(char.gold);
    this.hud.onSlot = (n) => { if (n >= 1 && n <= 4) this.combat.useSkill(n); else if (n === 9) this.combat.useItem('hpPotion'); else if (n === 0) this.combat.useItem('mpPotion'); };
    this.hud.onUseItem = (k) => this.combat.useItem(k);
    this.hud.onResurrect = () => this.resurrect();
    this.hud.close(true);
    this.hud.system('Welcome to Jade Caravan Online — Dunhuang server (local prototype).');
    this.hud.system('Beasts roam beyond the walls: boars in the Jade Meadows (east), jackals and scorpions in the Singing Dunes (west).');
    this.hud.system('Talk to the townsfolk marked with ! for quests. Click a monster to attack · 1–4 skills · 9/0 potions · G loot · I inventory · K skills · J quests · H help.', 'notice');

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
    this.hud.clearOverlay();
    this.panels.closeAll();
    this.npcs.detach();
    this.combat?.dispose(); this.combat = null;
    if (this.model) { this.model.dispose(); this.model = null; }
    window.removeEventListener('beforeunload', this._onUnload);
  }

  _onUnload = () => this.save();
  markDirty() { this._dirty = true; }

  save() {
    if (!this.char || !this.player) return;
    const p = this.player.pos;
    this.char.world = { x: +p.x.toFixed(2), z: +p.z.toFixed(2), yaw: +this.player.yaw.toFixed(3) };
    this.char.location = REGIONS[regionAt(p.x, p.z)].name;
    this.char.lastPlayed = Date.now();
    if (this.combat) { this.char.hp = Math.ceil(this.combat.hp); this.char.mp = Math.floor(this.combat.mp); }
    this.roster?.save();
  }

  resurrect() {
    this.hud.hideDeath();
    this.player.spawn(SPAWN.x, SPAWN.z, SPAWN.yaw);
    this.cam.snap(this.cam.target.set(SPAWN.x, this.player.pos.y + 1.55, SPAWN.z), SPAWN.yaw);
    this.combat.resurrect();
    this.audio.play('enterWorld');
    this.hud.system('You were resurrected at Dunhuang Gate.', 'notice');
    this.save();
  }

  // ---------------------------------------------------------------- frame
  update(dt, t) {
    if (!this.active) return;
    const p = this.player;
    p.enabled = !this.hud.typing && !p.dead;
    p.update(dt, this.cam.forwardYaw);
    this.monsters.update(dt, p);
    this.combat.update(dt);
    this.npcs.update(dt, p, this.engine.camera, this.char);
    if (this.talkTarget) {
      if (p.inputMoving) this.talkTarget = null;
      else if (this.talkTarget.pos.distanceTo(p.pos) < TALK_RANGE) { p.setMoveTarget(null); const k = this.talkTarget.key; this.talkTarget = null; this.panels.talkTo(k); }
    }
    if (this.panels.npc && (this.panels.isOpen('npc') || this.panels.isOpen('shop'))) {
      const n = this.npcs.list.find((x) => x.key === this.panels.npc);
      if (n && n.pos.distanceTo(p.pos) > TALK_RANGE + 3) { this.panels.close('npc'); this.panels.close('shop'); }
    }
    this.hud.updateOverlay(dt, this.engine.camera, this.monsters, p);
    if (this.hud.minimap) this.hud.minimap.markers = this._markers();
    this.cam.target.set(p.pos.x, p.pos.y + 1.55, p.pos.z);
    this.env.setFocus(p.pos);
    const region = REGIONS[regionAt(p.pos.x, p.pos.z)].name;
    this.hud.update(p.pos, p.yaw, this.cam.yaw + Math.PI, region, window.devicePixelRatio || 1);

    this._saveT += dt;
    if (this._saveT > 5 || (this._dirty && this._saveT > 1)) { this._dirty = false; this._saveT = 0; this.save(); }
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

  _markers() {
    const out = [], p = this.player.pos;
    for (const m of this.monsters.list) {
      if (m.state === 'dead' || Math.abs(m.pos.x - p.x) > 70 || Math.abs(m.pos.z - p.z) > 70) continue;
      out.push({ x: m.pos.x, z: m.pos.z, color: m.def.elite ? '#ff9a2a' : m.def.aggressive || m.inCombat ? '#ff4a3a' : '#ffd24a' });
    }
    for (const b of this.combat.bags) out.push({ x: b.pos.x, z: b.pos.z, color: '#ffffff' });
    for (const n of this.npcs.list) out.push({ x: n.pos.x, z: n.pos.z, color: n.marker === '!' || n.marker === '?' ? '#ffe14a' : '#7ff0b0' });
    return out;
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

  _rayFrom(clientX, clientY) {
    const el = this.engine.renderer.domElement, r = el.getBoundingClientRect();
    this._ndc.set(((clientX - r.left) / r.width) * 2 - 1, -((clientY - r.top) / r.height) * 2 + 1);
    this._ray.setFromCamera(this._ndc, this.engine.camera);
    return this._ray.ray;
  }

  /** Ray-march the heightfield under the cursor (precise and cheap). */
  pickGround(clientX, clientY) {
    this._rayFrom(clientX, clientY);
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
      else if (k === 'Tab') { e.preventDefault(); this.combat.cycleTarget(); }
      else if (k === 'KeyF') { const n = this.npcs.nearest(this.player.pos); if (n && !this.combat.target) this.panels.talkTo(n.key); else this.combat.attackTarget(); }
      else if (k === 'Digit1' || k === 'Digit2' || k === 'Digit3' || k === 'Digit4') this.combat.useSkill(Number(k.slice(5)));
      else if (k === 'Digit9') this.combat.useItem('hpPotion');
      else if (k === 'Digit0') this.combat.useItem('mpPotion');
      else if (k === 'KeyG') this.combat.pickupNearby();
      else if (k === 'KeyC') this.hud.toggle('character');
      else if (k === 'KeyM') this.hud.toggle('map');
      else if (k === 'KeyH' || k === 'F1') { e.preventDefault(); this.hud.toggle('help'); }
      else if (k === 'KeyI') this.hud.toggle('inv');
      else if (k === 'KeyK') this.hud.toggle('skills');
      else if (k === 'KeyJ') this.hud.toggle('quests');
      else if (k === 'Escape') { if (!this.panels.closeTop() && !this.hud.close() && !this.combat.clearTarget()) this.hud.toggle('system'); }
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
    let hoverT = 0;
    canvas.addEventListener('pointermove', (e) => {
      if (!this.active || performance.now() - hoverT < 80) return;
      hoverT = performance.now();
      const ray = this._rayFrom(e.clientX, e.clientY);
      canvas.style.cursor = this.monsters.pick(ray) ? 'crosshair' : this.combat?.pickBag(ray) || this.npcs.pick(ray) ? 'pointer' : '';
    });
    canvas.addEventListener('pointerup', (e) => {
      if (!this.active || !down || e.button !== 0) return;
      const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y); down = null;
      if (moved > 6) return;
      this.hud.input.blur();
      if (this.player.dead) return;
      const ray = this._rayFrom(e.clientX, e.clientY);
      const mon = this.monsters.pick(ray);
      if (mon) { this.talkTarget = null; this.combat.select(mon, { attack: true }); return; }
      const npc = this.npcs.pick(ray);
      if (npc) {
        this.combat.attacking = false;
        if (npc.pos.distanceTo(this.player.pos) < TALK_RANGE) this.panels.talkTo(npc.key);
        else { this.talkTarget = npc; this.player.setMoveTarget(npc.pos); }
        return;
      }
      const bag = this.combat.pickBag(ray);
      if (bag) { this.combat.goLoot(bag); return; }
      this.combat.attacking = false; this.talkTarget = null;
      const p = this.pickGround(e.clientX, e.clientY);
      if (p && p.distanceTo(this.player.pos) < 150) this.player.setMoveTarget(p);
    });
  }

  command([cmd, ...args]) {
    const p = this.player.pos;
    switch ((cmd || '').toLowerCase()) {
      case 'help': this.hud.system('Commands: /help, /loc, /stuck, /clear, /exp'); break;
      case 'exp': { const s = this.combat.stats; this.hud.system(`Level ${s.level} — ${this.char.exp || 0} / ${s.expNext} EXP (${(((this.char.exp || 0) / s.expNext) * 100).toFixed(2)}%)`); break; }
      case 'loc': this.hud.system(`${REGIONS[regionAt(p.x, p.z)].name} — X ${p.x.toFixed(1)}, Y ${(-p.z).toFixed(1)}, height ${p.y.toFixed(1)}`); break;
      case 'stuck': if (this.player.dead) break; this.player.spawn(SPAWN.x, SPAWN.z, SPAWN.yaw); this.cam.snap(this.cam.target.set(SPAWN.x, this.player.pos.y + 1.55, SPAWN.z), SPAWN.yaw); this.hud.system('You were returned to the south gate.', 'notice'); break;
      case 'clear': this.hud.log.replaceChildren(); break;
      default: this.hud.system(`Unknown command "/${cmd}". Type /help.`, 'error');
    }
  }
}

