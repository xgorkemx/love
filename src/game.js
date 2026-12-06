// Game orchestrator: boot/loading sequence, screen flow, character selection UI.
import { Engine } from './scene.js';
import { AudioManager } from './audio.js';
import { Settings, SettingsPanel, fullscreen } from './settings.js';
import { Transitions, toast, dialog, bindUISounds } from './transitions.js';
import { LoginController } from './login.js';
import { ServerController } from './servers.js';
import { CharacterStage, CharacterModel, ARCHETYPES } from './characters.js';
import { Roster, CreationController, MAX_SLOTS } from './characterCreation.js';
import { createTempleEnvironment } from './environments/temple.js';
import { createHallEnvironment } from './environments/hall.js';
import { $, $$, h, sleep, nextFrame, clamp } from './utils.js';
import { GameWorld } from './world/world.js';

const TIPS = [
  'Caravans that travel together share the profit — and the danger.',
  'Merchant guild seals raise the price your goods fetch in distant markets.',
  'Wind Archers gain accuracy when standing still for a moment before loosing.',
  'Iron Knights recover stamina faster while their shield is raised.',
  'Blade Wardens can parry a blow and counter in a single motion.',
  'Rest at a caravanserai to earn bonus experience for your next journey.',
  'Desert storms hide bandits. Check the sky before crossing the dunes.',
];

export class Game {
  constructor() {
    this.state = 'boot';
    this.settings = new Settings();
    this.audio = new AudioManager();
    this.transitions = new Transitions();
    this.engine = new Engine($('#gl'));
    this.session = null;   // { username, display }
    this.server = null;
    this.roster = null;
    this.selectedId = null;
    this._cineToken = 0;
  }

  // ================================================================ boot
  async boot() {
    bindUISounds(this.audio);
    this.applyAllSettings();
    this.settings.on('change', (k, v) => this.applySetting(k, v));
    this.settingsPanel = new SettingsPanel(this.settings, this.audio);
    this.bindGlobalKeys();

    // ---- publisher splash
    this.transitions.show('screen-publisher');
    await sleep(300);
    $('.publisher').classList.add('show');
    await sleep(2800);
    $('.publisher').classList.remove('show');
    await sleep(1100);

    // ---- loading screen with real work
    this.transitions.show('screen-loading');
    const stopParticles = startLoadingParticles($('#loading-particles'));
    setTimeout(() => $('#screen-loading .game-logo').classList.add('show'), 200);
    const tipEl = $('#loading-tip');
    let tipIndex = Math.floor(Math.random() * TIPS.length);
    const showTip = () => { tipEl.style.opacity = 0; setTimeout(() => { tipEl.innerHTML = `<b>TIP</b>${TIPS[tipIndex++ % TIPS.length]}`; tipEl.style.opacity = 1; }, 400); };
    showTip();
    const tipTimer = setInterval(showTip, 4200);

    const bar = new ProgressBar();
    const tasks = [
      ['Reading client configuration', 4, async () => { await sleep(250); }],
      ['Loading asset manifest', 6, async () => { await this.loadManifest(); }],
      ['Initializing renderer', 6, async () => { this.engine.resize(); await sleep(200); }],
      ['Raising the temple courtyard', 18, async () => { this.temple = createTempleEnvironment(this.engine); }],
      ['Compiling courtyard shaders', 14, async () => { this.engine.rig.cut(this.temple.shots.intro); await this.engine.precompile(this.temple); }],
      ['Lighting the ancestral hall', 16, async () => { this.hall = createHallEnvironment(this.engine); }],
      ['Compiling hall shaders', 12, async () => { await this.engine.precompile(this.hall); }],
      ['Forging armour and weapons', 14, async () => { await this.warmCharacters(); }],
      ['Connecting to gateway server', 10, async () => { await sleep(500); }],
    ];
    for (const [label, weight, fn] of tasks) {
      bar.setLabel(label);
      await bar.animateBy(weight * 0.35, 220); // visible progress before the heavy work
      await nextFrame();
      try { await fn(); } catch (err) { console.error(`[loader] ${label} failed`, err); }
      await bar.animateBy(weight * 0.65, 180);
    }
    bar.set(100); bar.setLabel('Ready');
    clearInterval(tipTimer);

    // controllers need built environments
    this.stage = new CharacterStage(this.engine, this.hall, this.audio);
    this.stage.sensitivity = this.settings.get('mouseSensitivity');
    this.login = new LoginController({ audio: this.audio, onSuccess: (s) => this.onLogin(s) });
    this.servers = new ServerController({ audio: this.audio, onConnect: (s) => this.enterCharacterSelect(s), onBack: () => this.logout() });
    this.creation = new CreationController({
      audio: this.audio, stage: this.stage,
      onConfirm: (c) => this.finishCreation(c), onCancel: () => this.cancelCreation(),
      onZoom: (z) => this.engine.rig.flyTo(z === 'face' ? this.hall.shots.face : this.hall.shots.create, 1.2),
    });
    this.bindSelectScreen();
    $('#btn-settings-login').addEventListener('click', () => this.settingsPanel.open());
    $('#btn-settings-select').addEventListener('click', () => this.settingsPanel.open());
    $('#btn-exit').addEventListener('click', () => this.exitGame());

    // ---- wait for the player (also unlocks audio per browser policy)
    $('#press-start').classList.add('show');
    await new Promise((resolve) => {
      const go = (e) => {
        if (e.type === 'keydown' && ['Shift', 'Control', 'Alt', 'Meta', 'Tab'].includes(e.key)) return;
        window.removeEventListener('pointerdown', go); window.removeEventListener('keydown', go);
        resolve();
      };
      window.addEventListener('pointerdown', go); window.addEventListener('keydown', go);
    });
    this.audio.unlock();
    this.applyAudioSettings();
    this.audio.play('gong');
    this.audio.playMusic('menu', 3);

    await this.transitions.fadeOut(700);
    stopParticles();
    this.engine.setEnvironment(this.temple);
    this.engine.rig.cut(this.temple.shots.intro);
    this.engine.start();
    this.state = 'login';
    this.transitions.show('screen-login');
    await this.transitions.fadeIn(1200);
    this.login.focus();
    await this.engine.rig.flyTo(this.temple.shots.login, 4.5);
    this.startLoginCinematic();
  }

  async loadManifest() {
    try {
      const res = await fetch('assets/manifest.json', { cache: 'no-cache' });
      if (res.ok) { this.manifest = await res.json(); this.audio.setManifest(this.manifest); }
    } catch { this.manifest = {}; /* missing manifest → fully procedural */ }
  }

  /** Build each archetype once so geometry/shader programs are warm before selection. */
  async warmCharacters() {
    this.engine.renderer.localClippingEnabled = true;
    for (const key of Object.keys(ARCHETYPES)) {
      const m = new CharacterModel({ archetype: key, gender: 'male' });
      this.hall.scene.add(m.group);
      await this.engine.precompile(this.hall);
      m.dispose();
      await nextFrame();
    }
  }

  // ================================================================ settings
  applyAllSettings() { for (const [k, v] of Object.entries(this.settings.values)) this.applySetting(k, v); }
  applyAudioSettings() {
    const v = this.settings.values;
    this.audio.setVolume('master', v.master); this.audio.setVolume('music', v.music); this.audio.setVolume('sfx', v.sfx);
    this.audio.setMuted('music', v.musicMuted); this.audio.setMuted('sfx', v.sfxMuted);
  }
  applySetting(k, v) {
    switch (k) {
      case 'quality': this.engine.setQuality(v); break;
      case 'resolution': this.engine.setResolution(v); break;
      case 'master': case 'music': case 'sfx': this.audio.setVolume(k, v); break;
      case 'musicMuted': this.audio.setMuted('music', v); break;
      case 'sfxMuted': this.audio.setMuted('sfx', v); break;
      case 'mouseSensitivity': this.engine.rig.sensitivity = v; if (this.stage) this.stage.sensitivity = v; if (this.world) this.world.cam.sensitivity = v; break;
      default: break;
    }
  }

  bindGlobalKeys() {
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && e.altKey) {
        e.preventDefault();
        fullscreen.active ? fullscreen.exit() : fullscreen.enter();
        return;
      }
      const typing = ['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName);
      const modalOpen = !!document.querySelector('.modal.open');
      if (modalOpen || this.transitions.busy) return;
      if (this.state === 'select' && !typing) {
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); this.cycleCharacter(e.key === 'ArrowDown' ? 1 : -1); }
        else if (e.key === 'Enter') { e.preventDefault(); this.startGame(); }
        else if (e.key === 'Escape') { this.leaveCharacterSelect(); }
      } else if (this.state === 'create' && e.key === 'Escape') {
        this.cancelCreation();
      } else if (this.state === 'servers' && e.key === 'Escape') {
        this.logout();
      }
    });
  }

  // ================================================================ login → servers
  async startLoginCinematic() {
    const token = ++this._cineToken;
    const order = this.temple.cinematic;
    let i = 1;
    while (this.state === 'login' && token === this._cineToken) {
      await this.engine.rig.flyTo(this.temple.shots[order[i % order.length]], 16);
      i++;
    }
  }

  async onLogin(session) {
    this.session = session;
    this.state = 'servers';
    this._cineToken++;
    this.transitions.show('screen-servers');
    this.servers.enter();
    this.audio.play('panel');
    await this.engine.rig.flyTo(this.temple.shots.servers, 3.2);
  }

  async logout() {
    if (this.transitions.busy) return;
    this.servers.leave();
    this.session = null;
    this.state = 'login';
    this.audio.play('back');
    this.transitions.show('screen-login');
    this.login.setMessage('You have been logged out.', 'ok');
    setTimeout(() => this.login.setMessage(''), 2500);
    this.login.focus();
    await this.engine.rig.flyTo(this.temple.shots.login, 3);
    this.startLoginCinematic();
  }

  // ================================================================ character select
  async enterCharacterSelect(server) {
    this.server = server;
    this.roster = new Roster(this.session.username, server.id);
    const last = this.roster.list.slice().sort((a, b) => (b.lastPlayed || 0) - (a.lastPlayed || 0))[0];
    this.selectedId = last?.id || null;
    await this.transitions.through(async () => {
      this.servers.leave();
      this.state = 'select';
      this.audio.playMusic('hall', 2.5);
      this.engine.setEnvironment(this.hall);
      this.engine.rig.cut(this.hall.shots.entry);
      $('#select-server-name').textContent = `${server.name} · ${server.region}`;
      $('#create-server-name').textContent = `${server.name} · ${server.region}`;
      this.renderCharacterList();
      this.renderInfo();
      this.transitions.show('screen-select');
      this.stage.setEnabled(true);
      this.stage.show(this.currentChar(), { mode: 'reveal' });
    }, { out: 700, inn: 900 });
    await this.engine.rig.flyTo(this.hall.shots.select, 2.6);
  }

  async leaveCharacterSelect() {
    if (this.state !== 'select') return;
    this.audio.play('back');
    await this.transitions.through(async () => {
      this.stage.setEnabled(false);
      this.stage.show(null);
      this.state = 'servers';
      this.audio.playMusic('menu', 2.5);
      this.engine.setEnvironment(this.temple);
      this.engine.rig.cut(this.temple.shots.servers);
      this.transitions.show('screen-servers');
      this.servers.enter();
    });
  }

  currentChar() { return this.roster?.list.find((c) => c.id === this.selectedId) || null; }

  bindSelectScreen() {
    $('#btn-select-back').addEventListener('click', () => this.leaveCharacterSelect());
    $('#btn-create').addEventListener('click', () => this.openCreation());
    $('#btn-delete').addEventListener('click', () => this.deleteCharacter());
    $('#btn-start').addEventListener('click', () => this.startGame());
    $$('#screen-select .chip[data-anim]').forEach((c) => c.addEventListener('click', () => {
      $$('#screen-select .chip[data-anim]').forEach((x) => x.classList.toggle('active', x === c));
      this.stage.setAnimation(c.dataset.anim);
    }));
  }

  renderCharacterList() {
    const ul = $('#char-list');
    ul.replaceChildren();
    const list = this.roster.list;
    for (let i = 0; i < MAX_SLOTS; i++) {
      const c = list[i];
      let li;
      if (c) {
        const a = ARCHETYPES[c.archetype];
        li = h('li', { class: `char-slot${c.id === this.selectedId ? ' selected' : ''}`, tabindex: '0', style: { animationDelay: `${i * 80}ms` }, 'data-sfx': 'none' },
          h('div', { class: `crest ${a.key}` }, h('span', {}, a.crest)),
          h('div', {},
            h('div', { class: 'slot-name' }, c.name),
            h('div', { class: 'slot-sub' }, `${a.name} · `, h('span', { class: 'slot-status' }, h('span', { class: `dot ${c.status === 'resting' ? 'busy' : ''}` }), c.status === 'resting' ? 'Resting' : 'Ready'))),
          h('div', { class: 'slot-level' }, 'LV', h('b', {}, c.level)));
        li.addEventListener('click', () => this.selectCharacter(c.id));
        li.addEventListener('dblclick', () => { this.selectCharacter(c.id); this.startGame(); });
      } else {
        li = h('li', { class: 'char-slot empty', tabindex: '0', style: { animationDelay: `${i * 80}ms` } },
          h('div', { class: 'crest' }, h('span', {}, '+')), h('div', {}, 'Empty slot — create a character'));
        li.addEventListener('click', () => this.openCreation());
      }
      li.addEventListener('keydown', (e) => { if (e.key === ' ') { e.preventDefault(); li.click(); } });
      ul.append(li);
    }
    $('#slot-count').textContent = `${list.length} / ${MAX_SLOTS} slots used`;
    $('#btn-delete').disabled = !this.currentChar();
    $('#btn-start').disabled = !this.currentChar();
    $('#btn-create').disabled = this.roster.full;
  }

  renderInfo() {
    const panel = $('#char-info');
    const c = this.currentChar();
    if (!c) {
      panel.replaceChildren(h('div', { class: 'panel-title' }, 'Character'), h('div', { class: 'info-empty' }, 'No character selected.', h('br'), 'Create a new hero to begin your journey.'));
      return;
    }
    const a = ARCHETYPES[c.archetype];
    panel.replaceChildren(
      h('div', { class: 'panel-title' }, 'Character'),
      h('div', { class: 'info-inner' },
        h('div', { class: 'info-name' }, c.name),
        h('div', { class: 'info-class' }, `${a.name}`),
        h('div', { class: 'info-grid' },
          h('div', {}, h('span', {}, 'Race'), h('b', {}, `${a.race}`)),
          h('div', {}, h('span', {}, 'Level'), h('b', {}, c.level)),
          h('div', {}, h('span', {}, 'Faction'), h('b', {}, a.faction)),
          h('div', {}, h('span', {}, 'Gender'), h('b', {}, c.gender === 'female' ? 'Female' : 'Male')),
          h('div', {}, h('span', {}, 'Location'), h('b', {}, c.location)),
          h('div', {}, h('span', {}, 'Last played'), h('b', {}, timeAgo(c.lastPlayed)))),
        h('div', { class: 'info-section' }, 'Equipment'),
        h('ul', { class: 'equip-list' }, ...a.equipment.map(([slot, item, rarity]) => h('li', {}, h('span', {}, slot), h('b', { class: `rarity-${rarity}` }, item)))),
        h('div', { class: 'info-desc' }, a.desc)),
    );
  }

  selectCharacter(id, { force = false } = {}) {
    if (!force && id === this.selectedId) return;
    this.selectedId = id;
    this.audio.play('switch');
    $$('#char-list .char-slot').forEach((el, i) => el.classList.toggle('selected', this.roster.list[i]?.id === id));
    this.renderInfo();
    this.stage.show(this.currentChar(), { mode: 'reveal' });
  }

  cycleCharacter(dir) {
    const list = this.roster.list;
    if (!list.length) return;
    const i = list.findIndex((c) => c.id === this.selectedId);
    this.selectCharacter(list[(i + dir + list.length) % list.length].id);
    $$('#char-list .char-slot')[list.findIndex((c) => c.id === this.selectedId)]?.focus();
  }

  async deleteCharacter() {
    const c = this.currentChar();
    if (!c) return;
    const res = await dialog({
      title: 'Delete Character',
      body: h('div', {}, 'This will permanently delete ', h('b', { style: { color: 'var(--gold-1)' } }, c.name), ` (Lv ${c.level}).`, h('br'), 'Type the character name to confirm.'),
      input: { label: 'Character name', placeholder: c.name, match: c.name },
      buttons: [{ label: 'Cancel', value: false, sfx: 'back' }, { label: 'Delete', value: true, primary: true, requiresInput: true, sfx: 'none' }],
      audio: this.audio,
    });
    if (!res) return;
    this.audio.play('delete');
    this.roster.remove(c.id);
    this.selectedId = this.roster.list[0]?.id || null;
    this.renderCharacterList(); this.renderInfo();
    this.stage.show(this.currentChar(), { mode: 'reveal' });
    toast(`${c.name} has departed the caravan roads.`);
  }

  // ================================================================ creation
  async openCreation() {
    if (this.state !== 'select') return;
    if (this.roster.full) { toast('All character slots are in use. Delete a character first.'); this.audio.play('error'); return; }
    this.state = 'create';
    this.audio.play('panel');
    this.transitions.show('screen-create');
    this.stage.setEnabled(true, { zoom: false });
    this.creation.enter(this.roster);
    await this.engine.rig.flyTo(this.hall.shots.create, 1.6);
  }

  async cancelCreation() {
    if (this.state !== 'create') return;
    this.audio.play('back');
    this.backToSelect();
  }

  finishCreation(c) {
    this.roster.add(c);
    this.selectedId = c.id;
    toast(`${c.name} joins the caravan!`);
    this.backToSelect({ keepModel: false });
  }

  async backToSelect() {
    this.state = 'select';
    this.transitions.show('screen-select');
    this.stage.setEnabled(true);
    this.stage.setAnimation($('#screen-select .chip[data-anim].active')?.dataset.anim || 'idle');
    this.renderCharacterList(); this.renderInfo();
    this.stage.show(this.currentChar(), { mode: 'reveal' });
    await this.engine.rig.flyTo(this.hall.shots.select, 1.6);
  }

  // ================================================================ start / exit
  async startGame() {
    const c = this.currentChar();
    if (this.state !== 'select' || !c || this.transitions.busy) { if (!c) this.audio.play('error'); return; }
    this.state = 'starting';
    this.audio.play('gong');
    this.stage.setEnabled(false);
    this.roster.touch(c.id);
    $('#screen-select').classList.remove('active');
    this.engine.rig.flyTo(this.hall.shots.start, 2.4);
    await sleep(1400);
    this.audio.stopMusic(1.5);
    await this.transitions.fadeOut(800);
    await this.enterWorld(c);
  }

  /** Load (once) and enter the open world with the given character. */
  async enterWorld(c) {
    this.transitions.busy = true;
    const overlay = $('#world-loading'), fill = $('#wl-fill'), text = $('#wl-text');
    if (!this.world) {
      this.world = new GameWorld({
        engine: this.engine, audio: this.audio, toast, settings: this.settings,
        onSystem: (a) => this.worldSystem(a),
      });
    }
    $('#wl-title').textContent = c.world ? (c.location || 'Dunhuang Gate') : 'Dunhuang Gate';
    fill.style.width = '0%'; text.textContent = 'Preparing…';
    this.transitions.show('screen-world');
    overlay.classList.add('show');
    this.stage.show(null);
    await this.transitions.fadeIn(400);
    try {
      await this.world.enter(c, this.roster, (k, label) => { fill.style.width = `${Math.round(k * 100)}%`; text.textContent = `${label}…`; });
    } catch (err) {
      console.error('[world] failed to enter', err);
      overlay.classList.remove('show');
      this.transitions.busy = false;
      await dialog({ title: 'World Unavailable', body: 'The world failed to load. Please try again.', buttons: [{ label: 'OK', value: true, primary: true }], audio: this.audio });
      this.state = 'starting';
      await this.returnToSelect();
      return;
    }
    this.state = 'world';
    this.audio.playMusic('world', 3);
    this.audio.play('enterWorld');
    await sleep(350);
    overlay.classList.remove('show');
    this.transitions.busy = false;
  }

  async worldSystem(action) {
    if (action === 'settings') { this.settingsPanel.open(); return; }
    if (action === 'exit') { this.world.save(); this.exitGame(); return; }
    if (action === 'select') { await this.returnToSelect(); return; }
    if (action === 'logout') {
      await this.returnToSelect({ silent: true });
      this.state = 'select';
      await this.transitions.through(async () => {
        this.stage.setEnabled(false); this.stage.show(null);
        this.engine.setEnvironment(this.temple);
        this.engine.rig.cut(this.temple.shots.login);
        this.audio.playMusic('menu', 2);
        this.state = 'servers';
      });
      this.logout();
    }
  }

  /** Leave the world (saving position) and go back to character selection. */
  async returnToSelect({ silent = false } = {}) {
    if (!['world', 'starting'].includes(this.state)) return;
    await this.transitions.through(async () => {
      this.world?.leave();
      this.state = 'select';
      if (!silent) this.audio.playMusic('hall', 2);
      this.engine.setEnvironment(this.hall);
      this.engine.rig.cut(this.hall.shots.select);
      this.transitions.show('screen-select');
      this.stage.setEnabled(true);
      this.renderCharacterList(); this.renderInfo();
      this.stage.show(this.currentChar(), { mode: 'instant' });
    }, { out: 700, inn: 800 });
  }

  async exitGame() {
    const ok = await dialog({
      title: 'Exit Game',
      body: 'Do you really want to leave the caravan roads?',
      buttons: [{ label: 'Stay', value: false, sfx: 'back' }, { label: 'Exit', value: true, primary: true }],
      audio: this.audio,
    });
    if (!ok) return;
    this.state = 'exit';
    this._cineToken++;
    this.audio.stopMusic(1.2);
    await this.transitions.fadeOut(1000);
    this.engine.stop();
    await fullscreen.exit();
    const fade = $('#fade');
    fade.replaceChildren(h('div', { style: { position: 'absolute', inset: 0, display: 'grid', placeItems: 'center', textAlign: 'center' } },
      h('div', {},
        h('div', { style: { fontFamily: 'var(--font-display)', fontSize: '28px', letterSpacing: '.3em', color: 'var(--gold-2)' } }, 'FAREWELL, TRAVELLER'),
        h('p', { style: { color: 'var(--text-dim)', fontSize: '18px' } }, 'You may now close this window.'),
        h('button', { class: 'btn btn-primary', onclick: () => location.reload() }, h('span', { class: 'btn-label' }, 'Relaunch')))));
    try { window.close(); } catch { /* browsers only allow closing script-opened windows */ }
  }
}

// ================================================================ loading helpers
class ProgressBar {
  constructor() { this.value = 0; this.fill = $('#loading-fill'); this.glint = $('#loading-glint'); this.pct = $('#loading-pct'); this.text = $('#loading-text'); }
  set(v) {
    this.value = clamp(v, 0, 100);
    const p = `${this.value.toFixed(1)}%`;
    this.fill.style.width = p; this.glint.style.left = p;
    this.pct.textContent = `${Math.floor(this.value)}%`;
  }
  setLabel(t) { this.text.textContent = `${t}…`; }
  async animateBy(delta, ms) {
    const from = this.value, to = Math.min(100, from + delta), start = performance.now();
    while (true) {
      const k = Math.min(1, (performance.now() - start) / ms);
      this.set(from + (to - from) * k);
      if (k >= 1) break;
      await nextFrame();
    }
  }
}

function startLoadingParticles(canvas) {
  const ctx = canvas.getContext('2d');
  let w, h2, raf = 0, running = true;
  const resize = () => { w = canvas.width = canvas.clientWidth * Math.min(2, devicePixelRatio); h2 = canvas.height = canvas.clientHeight * Math.min(2, devicePixelRatio); };
  resize(); window.addEventListener('resize', resize);
  const P = Array.from({ length: 90 }, () => spawn(true));
  function spawn(any) {
    return { x: Math.random(), y: any ? Math.random() : 1.05, r: 0.6 + Math.random() * 2.2, v: 0.0004 + Math.random() * 0.0012, ph: Math.random() * 6.28, a: 0.3 + Math.random() * 0.7 };
  }
  const draw = (t) => {
    if (!running) return;
    raf = requestAnimationFrame(draw);
    ctx.clearRect(0, 0, w, h2);
    ctx.globalCompositeOperation = 'lighter';
    for (const p of P) {
      p.y -= p.v; p.x += Math.sin(t * 0.001 + p.ph) * 0.0003;
      if (p.y < -0.05) Object.assign(p, spawn(false));
      const x = p.x * w, y = p.y * h2, r = p.r * (w / 1200) * 2;
      const fl = p.a * (0.6 + 0.4 * Math.sin(t * 0.004 + p.ph * 3)) * Math.min(1, (1 - p.y) * 3);
      const g = ctx.createRadialGradient(x, y, 0, x, y, r * 4);
      g.addColorStop(0, `rgba(255,214,140,${fl})`); g.addColorStop(1, 'rgba(255,140,60,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r * 4, 0, Math.PI * 2); ctx.fill();
    }
  };
  raf = requestAnimationFrame(draw);
  return () => { running = false; cancelAnimationFrame(raf); window.removeEventListener('resize', resize); };
}

function timeAgo(ts) {
  if (!ts) return '—';
  const d = Math.floor((Date.now() - ts) / 86400000);
  if (d <= 0) return 'Today';
  if (d === 1) return 'Yesterday';
  return `${d} days ago`;
}
