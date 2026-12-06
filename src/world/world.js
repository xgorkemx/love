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
import { ensureTravel, validateTeleport, discover, PORTAL_RANGE } from '../logic/travel.js';
import { CITIES, ZONES, zoneAt, cityAt } from '../logic/zones.js';
import { addItem, ITEMS } from '../logic/items.js';
import { grantExp } from '../logic/combat.js';
import { Ambience } from './ambience.js';
import { loadPolyHaven } from './pbr.js';
import { loadModelLibrary } from './modelLib.js';
import { WEATHER_NAMES, DAY_SECONDS } from './sky.js';

export const SPAWN = { x: 0, z: 54, yaw: Math.PI }; // just inside the south gate, facing north
// where the dead are revived: the nearest city
const REVIVE = { dunhuang: SPAWN, aurelion: { x: 1450, z: 100, yaw: Math.PI } };
const GATHER = {
  herb: { verb: 'Gather herbs', time: 2.2, sfx: 'gather', item: 'herb', n: [1, 3], respawn: 90, exp: 4 },
  ore: { verb: 'Mine ore', time: 2.8, sfx: 'mine', item: 'ore', n: [1, 2], respawn: 120, exp: 6 },
  fish: { verb: 'Fish', time: 4, sfx: 'splash', item: 'fish', n: [1, 1], respawn: 20, exp: 5 },
};
const INTERACT_RANGE = 3.2;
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
    // Poly Haven (CC0) PBR materials + sky HDRI; the world falls back to procedural materials without them
    if (this.pbr === undefined) {
      const q = this.engine.quality, big = q.shadowSize >= 2048;
      const aniso = Math.min(8, this.engine.renderer.capabilities.getMaxAnisotropy());
      this.pbr = location.search.includes('nopbr') ? null : await loadPolyHaven({ size: big ? 1024 : 512, anisotropy: aniso, onProgress: (f) => progress(0.02 + f * 0.08, 'Loading Poly Haven materials') });
    }
    // environment model library (CC0 kits + project Blender architecture)
    if (this.models === undefined) {
      const aniso = Math.min(8, this.engine.renderer.capabilities.getMaxAnisotropy());
      this.models = location.search.includes('nomodels') ? null : await loadModelLibrary({ pbr: this.pbr, anisotropy: aniso, onProgress: (f) => progress(0.1 + f * 0.05, 'Loading city architecture') });
    }
    const steps = ['terrain', 'town', 'walls', 'temple', 'district', 'houses', 'oasis', 'districts', 'aurelion', 'roads', 'water', 'settlements', 'forests', 'batching'];
    this.env = createWorldEnvironment(this.engine, (s) => { const i = steps.indexOf(s); if (i >= 0) progress(0.1 + 0.5 * (i / steps.length), `Building ${s}`); }, this.pbr, this.models);
    this.env.regionAt = regionAt;
    progress(0.62, 'Drawing the province map');
    await nextFrame();
    this.base = buildBaseMap(this.env);
    progress(0.7, 'Compiling world shaders');
    await nextFrame();
    await this.engine.precompile(this.env);
    progress(0.78, 'Releasing the beasts of the wilds');
    await nextFrame();
    this.monsters = new MonsterManager(this.env);
    this.npcs = new NpcManager(this.env, this.hud.fxLayer);
    this.hud.bindWorld(this.base, this.env.mapFeatures, this.monsters.levelInfo);
    await this.engine.precompile(this.env);
    progress(0.83, 'Painting the portal visions');
    await nextFrame();
    this.previews = location.search.includes('nopreview') ? {} : this._cityPreviews();
    this.ambience = new Ambience(this.audio);
    this.ambience.fallsNear = (p) => this.env.fallsNear(p);
    this.env.sky.onThunder = () => { if (this.active) this.ambience.thunder(); };
    this.gathered = new Map();   // interactable id → respawn time (session)
    progress(0.86, 'Waking the townsfolk');
  }

  /** Spawn the given character (roster entry) and take over the engine. */
  async enter(char, roster, progress = () => {}) {
    await this.ensureEnvironment(progress);
    this.char = char; this.roster = roster;
    ensureTravel(char);
    char.explore = char.explore || { zones: [], chests: [], steles: [] };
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
    const inWorld = ok && this.env.heightfield.inBounds(w.x, w.z, 15);
    this.player.spawn(inWorld ? w.x : SPAWN.x, inWorld ? w.z : SPAWN.z, inWorld ? w.yaw ?? SPAWN.yaw : SPAWN.yaw);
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
    this.hud.system('The world has grown: Dunhuang Gate is surrounded by hunting grounds for Lv 1–20 (open the map with M — every zone shows its level range), and the caravan road leads east to Aurelion and the Lv 21–60 lands. The jade portal in each city links them.');
    this.hud.system('Gather herbs, ore and fish with F, rest at campfires, look for chests and old inscriptions. Talk to the townsfolk marked with ! for quests. Click a monster to attack · 1–4 skills · 9/0 potions · G loot · I inventory · K skills · J quests · H help.', 'notice');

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
    this.ambience?.stop();
    this._cancelChannel();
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

  /** Nearest city to a point (for revival and /stuck). */
  nearestCity(p) {
    let best = 'dunhuang', bd = Infinity;
    for (const [id, c] of Object.entries(CITIES)) { const d = Math.hypot(p.x - c.x, p.z - c.z); if (d < bd) { bd = d; best = id; } }
    return best;
  }

  _placeAt(x, z, yaw) {
    this.player.spawn(x, z, yaw);
    this.player.setMoveTarget(null);
    this.cam.snap(this.cam.target.set(x, this.player.pos.y + 1.55, z), yaw);
    this.env.setFocus(this.player.pos, 0, 0);
  }

  resurrect() {
    this.hud.hideDeath();
    const id = this.nearestCity(this.player.pos), sp = REVIVE[id];
    this._placeAt(sp.x, sp.z, sp.yaw);
    this.combat.resurrect();
    this.audio.play('enterWorld');
    this.hud.system(`You were resurrected at ${CITIES[id].name}.`, 'notice');
    this.save();
  }

  // ---------------------------------------------------------------- portals
  nearPortal(p = this.player.pos) {
    for (const [id, c] of Object.entries(CITIES)) if (Math.hypot(p.x - c.portal.x, p.z - c.portal.z) < PORTAL_RANGE) return id;
    return null;
  }

  /** Teleport request: validated by logic/travel.js (the Phase 5 server will run the same check). */
  teleport(from, to) {
    const r = validateTeleport({ char: this.char, from, to, pos: this.player.pos, dead: this.player.dead, inCombat: this.combat.inCombat || false });
    if (!r.ok) { this.audio.play('error'); this.hud.system(r.msg, 'error'); return false; }
    if (this._teleporting) return false;
    this._teleporting = true;
    this.panels.close('portal');
    this.combat.select(null);
    this.player.enabled = false;
    this.audio.play('teleport');
    const portal = this.env.portals.find((q) => q.id === from);
    if (portal?.obj.userData.core) portal.obj.userData.boost = 1;
    const fade = document.getElementById('teleport-fade');
    fade.classList.add('on');
    setTimeout(() => {
      this._placeAt(r.arrive.x, r.arrive.z, r.arrive.yaw);
      this.hud.system(`The portal carries you to ${CITIES[to].name}.`, 'notice');
      this.save();
      setTimeout(() => { fade.classList.remove('on'); this._teleporting = false; }, 350);
    }, 900);
    return true;
  }

  // ---------------------------------------------------------------- interactables
  nearestInteractable(p = this.player.pos) {
    let best = null, bd = INTERACT_RANGE;
    for (const it of this.env.interactables) {
      const dx = it.x - p.x, dz = it.z - p.z; if (Math.abs(dx) > 6 || Math.abs(dz) > 6) continue;
      const d = Math.hypot(dx, dz) - (it.kind === 'fish' ? 3 : 0);
      if (d < bd && this._available(it)) { bd = d; best = it; }
    }
    return best;
  }
  _available(it) {
    const ex = this.char.explore;
    if (it.kind === 'chest') return !ex.chests.includes(it.id);
    if (GATHER[it.kind]) return !(this.gathered.get(it.id) > this.monsters.clock);
    return true;
  }
  _promptFor(it) {
    if (GATHER[it.kind]) return `F — ${GATHER[it.kind].verb}`;
    return { chest: 'F — Open the chest', stele: `F — Read: ${it.title || 'Inscription'}`, campfire: 'F — Rest by the fire' }[it.kind] || 'F — Interact';
  }

  interact(it) {
    const c = this.char, ex = c.explore;
    if (GATHER[it.kind]) { this._startChannel(it); return; }
    if (it.kind === 'chest') {
      if (ex.chests.includes(it.id)) return;
      const items = it.items || [['hpPotion', 2]], gold = it.gold || 50;
      const got = items.filter(([k, n]) => addItem(c, k, n) < n);
      ex.chests.push(it.id); c.gold += gold;
      it.obj.userData.setOpen?.(true);
      this.audio.play('chest');
      this.hud.system(`You open the chest: ${gold} gold${got.length ? `, ${got.map(([k, n]) => `${n}× ${ITEMS[k].name}`).join(', ')}` : ''}.`, 'loot');
      this.hud.setGold(c.gold); this._expBonus(Math.round(40 + this.combat.stats.level * 12), 'Treasure found');
      this.markDirty(); this.panels.refresh();
    } else if (it.kind === 'stele') {
      this.hud.banner(it.title || 'Inscription', '');
      this.hud.system(`“${it.lore || 'The words have worn away.'}”`, 'notice');
      if (!ex.steles.includes(it.id)) { ex.steles.push(it.id); this._expBonus(Math.round(30 + this.combat.stats.level * 10), 'Lore discovered'); this.markDirty(); }
      this.audio.play('discover');
    } else if (it.kind === 'campfire') {
      this.combat.restBonus = 30;
      this.hud.system('You rest by the fire. Health and mana recover much faster for 30 seconds.', 'notice');
      this.audio.play('potion');
    }
  }

  _expBonus(exp, why) {
    const before = this.char.level;
    const gained = grantExp(this.char, exp);
    this.hud.system(`${why}: +${exp} EXP.`, 'notice');
    if (gained) this.combat._levelUp(before);
    this.combat._pushStats();
  }

  _startChannel(it) {
    const g = GATHER[it.kind];
    if (this.combat.inCombat) { this.audio.play('error'); this.hud.system('You cannot do that while in combat.', 'error'); return; }
    this.player.setMoveTarget(null);
    this.channel = { it, g, t: 0, sfxT: 0 };
    document.getElementById('channel-bar').hidden = false;
    document.getElementById('channel-text').textContent = `${g.verb}…`;
  }
  _cancelChannel(msg) {
    if (!this.channel) return;
    this.channel = null;
    const el = document.getElementById('channel-bar'); if (el) el.hidden = true;
    if (msg) this.hud.system(msg);
  }
  _updateChannel(dt) {
    const ch = this.channel; if (!ch) return;
    if (this.player.inputMoving || this.player.moveTarget || this.player.dead || this.combat.inCombat) { this._cancelChannel('Interrupted.'); return; }
    ch.t += dt; ch.sfxT -= dt;
    if (ch.sfxT <= 0) { ch.sfxT = 0.7; this.audio.play(ch.g.sfx); this.player.model.playAction(ch.it.kind === 'ore' ? 'attack' : 'hit', 0.8); }
    document.getElementById('channel-fill').style.width = `${Math.min(100, ch.t / ch.g.time * 100)}%`;
    if (ch.t >= ch.g.time) {
      const { it, g } = ch; this._cancelChannel();
      const n = g.n[0] + Math.floor(Math.random() * (g.n[1] - g.n[0] + 1));
      if (addItem(this.char, g.item, n) === n) { this.audio.play('error'); this.hud.system('Your bag is full.', 'error'); return; }
      this.gathered.set(it.id, this.monsters.clock + g.respawn);
      if (it.obj && it.kind !== 'fish') it.obj.visible = false;
      this.audio.play('pickup');
      this.hud.system(`You gathered ${n}× ${ITEMS[g.item].name}.`, 'loot');
      this._expBonus(g.exp + this.combat.stats.level, 'Gathering');
      this.markDirty(); this.panels.refresh();
    }
  }

  /** Small rendered views of each city's portal court for the portal window. */
  _cityPreviews() {
    const out = {};
    try {
      const r = this.engine.renderer, W = 384, H = 216;
      const rt = new THREE.WebGLRenderTarget(W, H, { samples: 4 });
      const cam = new THREE.PerspectiveCamera(55, W / H, 0.5, 1600);
      const buf = new Uint8Array(W * H * 4), cv = document.createElement('canvas'); cv.width = W; cv.height = H;
      const g = cv.getContext('2d'), img = g.createImageData(W, H);
      const views = { dunhuang: [[60, 46, 230], [0, 8, 0]], aurelion: [[1450, 50, 230], [1450, 6, -10]] };
      // snapshot at a clear midday, whatever the real clock says
      const sky = this.env.sky, saved = [sky.timeOffset, sky.forced];
      const tod = ((Date.now() / 1000) / DAY_SECONDS + 0.3) % 1;
      sky.timeOffset = (0.44 - tod) * DAY_SECONDS; sky.forced = 'clear';
      for (const [id, [eye, at]] of Object.entries(views)) {
        const p = new THREE.Vector3(at[0], 0, at[2]);
        this.env.setFocus(p, 1, 0); sky.update(500, p, 0);
        cam.position.set(eye[0], this.env.heightfield.sample(eye[0], eye[2]) + eye[1], eye[2]);
        cam.lookAt(at[0], this.env.heightfield.sample(at[0], at[2]) + at[1], at[2]);
        r.setRenderTarget(rt); r.render(this.env.scene, cam); r.setRenderTarget(null);
        r.readRenderTargetPixels(rt, 0, 0, W, H, buf);
        for (let y = 0; y < H; y++) img.data.set(buf.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
        g.putImageData(img, 0, 0);
        out[id] = cv.toDataURL('image/jpeg', 0.82);
      }
      rt.dispose();
      [sky.timeOffset, sky.forced] = saved; sky.update(500, new THREE.Vector3(SPAWN.x, 0, SPAWN.z), 0);
    } catch (e) { console.warn('portal previews unavailable', e); }
    return out;
  }

  // ---------------------------------------------------------------- frame
  update(dt, t) {
    if (!this.active) return;
    const p = this.player;
    p.enabled = !this.hud.typing && !p.dead;
    p.update(dt, this.cam.forwardYaw);
    this.monsters.update(dt, p);
    this.combat.update(dt);
    this._updateChannel(dt);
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
    this.env.setFocus(p.pos, dt, t);
    this.ambience.update(dt, p.pos, this.env.sky, this.env.heightfield);
    this._exploration(p);
    // prompt for the nearest portal / interactable
    const portalId = this.nearPortal(), it = portalId ? null : this.nearestInteractable();
    const promptText = this.channel ? '' : portalId ? 'F — Use the Jade Portal' : it ? this._promptFor(it) : '';
    if (promptText !== this._prompt) { this._prompt = promptText; const el = document.getElementById('interact-prompt'); el.hidden = !promptText; el.textContent = promptText; }
    // gathered nodes grow back
    for (const [id, until] of this.gathered) if (until <= this.monsters.clock) { this.gathered.delete(id); const node = this.env.interactables.find((q) => q.id === id); if (node?.obj) node.obj.visible = true; }
    const rid = regionAt(p.pos.x, p.pos.z), reg = REGIONS[rid];
    const li = reg.zone && this.monsters.levelInfo[reg.zone.id];
    const region = reg.name + (li?.min ? ` [LV ${li.min === li.max ? li.min : `${li.min}–${li.max}`}]` : '');
    this.hud.update(p.pos, p.yaw, this.cam.yaw + Math.PI, region, window.devicePixelRatio || 1);

    this._saveT += dt;
    if (this._saveT > 5 || (this._dirty && this._saveT > 1)) { this._dirty = false; this._saveT = 0; this.save(); }
    // perf readout
    const f = this._fps; f.frames++;
    const now = performance.now(); f.last ??= now; f.t = (now - f.last) / 1000;   // wall-clock, not capped game time
    if (f.t >= 1) {
      f.last = now;
      const info = this.engine.renderer.info.render;
      this.hud.setPerf(`${Math.round(f.frames / f.t)} FPS · ${info.calls} draws · ${(info.triangles / 1000).toFixed(0)}k tris`);
      f.frames = 0; f.t = 0;
      const sky = this.env.sky;
      this.hud.setClock(`${sky.night > 0.5 ? '☾' : '☀'} ${sky.clock()}`);
      this.hud.setWeather(WEATHER_NAMES[sky.weather] || '');
    }
  }

  /** Zone discovery (+EXP), city attunement and level-gated regions. */
  _exploration(p) {
    const ex = this.char.explore, pos = p.pos;
    const zn = zoneAt(pos.x, pos.z);
    if (zn && !ex.zones.includes(zn.id) && Math.hypot(pos.x - zn.x, pos.z - zn.z) < zn.r * (zn.hidden ? 0.8 : 0.6)) {
      ex.zones.push(zn.id);
      this.audio.play('discover');
      this.hud.banner(zn.hidden ? 'Hidden place discovered' : 'Region discovered', zn.name);
      this._expBonus(Math.round((zn.hidden ? 120 : 60) + this.combat.stats.level * (zn.hidden ? 30 : 15)), `Discovered ${zn.name}`);
      this.markDirty();
    }
    const city = cityAt(pos.x, pos.z);
    if (city && discover(this.char, city)) { this.hud.system(`The portal of ${CITIES[city].name} is now attuned to you.`, 'notice'); this.markDirty(); }
    // level-gated zones push under-levelled players back to the edge
    for (const z of ZONES) {
      if (!z.minLevel || (this.char.level || 1) >= z.minLevel) continue;
      const d = Math.hypot(pos.x - z.x, pos.z - z.z);
      if (d < z.r) {
        const k = (z.r + 0.5) / Math.max(0.01, d);
        pos.x = z.x + (pos.x - z.x) * k; pos.z = z.z + (pos.z - z.z) * k;
        p.setMoveTarget(null);
        if (!this._gateMsgT || performance.now() - this._gateMsgT > 4000) { this._gateMsgT = performance.now(); this.audio.play('error'); this.hud.system(`A searing light holds you back: ${z.name} is for level ${z.minLevel}+ adventurers.`, 'error'); }
      }
    }
  }

  _markers() {
    const out = [], p = this.player.pos;
    for (const m of this.monsters.list) {
      if (m.state === 'dead' || Math.abs(m.pos.x - p.x) > 180 || Math.abs(m.pos.z - p.z) > 180) continue;
      out.push({ x: m.pos.x, z: m.pos.z, big: m.def.elite, color: m.def.boss ? '#ff3aff' : m.def.elite ? '#ff9a2a' : m.def.aggressive || m.inCombat ? '#ff4a3a' : '#ffd24a' });
    }
    for (const q of this.env.portals) out.push({ x: q.x, z: q.z, big: true, color: '#7ae8ff' });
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
    for (let s = 0.5; s < 320; s += Math.max(0.25, s * 0.02)) {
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
      else if (k === 'KeyF') {
        if (this.player.dead) return;
        const n = this.npcs.nearest(this.player.pos), portal = this.nearPortal(), it = this.nearestInteractable();
        if (n && !this.combat.target) this.panels.talkTo(n.key);
        else if (portal && !this.combat.target) this.panels.openPortal(portal);
        else if (it && !this.combat.target) this.interact(it);
        else this.combat.attackTarget();
      }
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
      if (p && p.distanceTo(this.player.pos) < 260) this.player.setMoveTarget(p);
    });
  }

  command([cmd, ...args]) {
    const p = this.player.pos;
    switch ((cmd || '').toLowerCase()) {
      case 'help': this.hud.system('Commands: /help, /loc, /stuck, /clear, /exp, /time, /respawn'); break;
      case 'time': this.hud.system(`Time ${this.env.sky.clock()} · ${WEATHER_NAMES[this.env.sky.weather]} (${this.env.sky.climate} climate).`); break;
      case 'respawn': { const m = this.combat.target; if (!m) { this.hud.system(`Spawn slots: ${this.monsters.director.aliveCount()} / ${this.monsters.slots.length} alive. Respawn time ${this.monsters.director.respawn} s.`); break; } this.hud.system(`${m.def.name}: slot #${m.slot}, zone ${m.zone}.`); break; }
      case 'exp': { const s = this.combat.stats; this.hud.system(`Level ${s.level} — ${this.char.exp || 0} / ${s.expNext} EXP (${(((this.char.exp || 0) / s.expNext) * 100).toFixed(2)}%)`); break; }
      case 'loc': this.hud.system(`${REGIONS[regionAt(p.x, p.z)].name} — X ${p.x.toFixed(1)}, Y ${(-p.z).toFixed(1)}, height ${p.y.toFixed(1)}`); break;
      case 'stuck': { if (this.player.dead) break; const id = this.nearestCity(p), sp = REVIVE[id]; this._placeAt(sp.x, sp.z, sp.yaw); this.hud.system(`You were returned to ${CITIES[id].name}.`, 'notice'); break; }
      case 'clear': this.hud.log.replaceChildren(); break;
      default: this.hud.system(`Unknown command "/${cmd}". Type /help.`, 'error');
    }
  }
}

