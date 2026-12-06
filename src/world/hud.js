// In-game HUD: player frame, minimap, chat, hotbar, menu, windows.
import { $, $$, h, escapeHtml } from '../utils.js';
import { ARCHETYPES } from '../characters.js';
import { Minimap, WorldMap } from './minimap.js';

const LATER = { inventory: 'Inventory & equipment arrive in Phase 3.', skills: 'Skills arrive in Phase 3.', quests: 'Quests arrive in Phase 3.' };

export class HUD {
  constructor({ audio, toast, onSystem }) {
    this.audio = audio; this.toast = toast; this.onSystem = onSystem;
    this.root = $('#screen-world');
    this.log = $('#chat-log');
    this.input = $('#chat-input');
    this.open = null;
    this.minimap = null; this.worldMap = null;
    this._lastRegion = null;

    // hotbar: 10 honest empty slots (skills/items arrive in later phases)
    const bar = $('#hud-hotbar');
    for (let i = 1; i <= 10; i++) bar.append(h('div', { class: 'hot-slot empty', title: 'Empty slot' }, h('kbd', {}, String(i % 10))));

    $$('#hud-menu .menu-btn').forEach((b) => {
      if (LATER[b.dataset.panel]) b.classList.add('later');
      b.addEventListener('click', () => this.toggle(b.dataset.panel));
    });
    $$('#screen-world .win-close').forEach((b) => b.addEventListener('click', () => this.close()));
    $$('#win-system [data-sys]').forEach((b) => b.addEventListener('click', () => { const a = b.dataset.sys; if (a === 'resume') this.close(); else this.onSystem(a); }));
    $('#mm-zoom-in').addEventListener('click', () => this.minimap?.setZoom(this.minimap.zoom * 1.4));
    $('#mm-zoom-out').addEventListener('click', () => this.minimap?.setZoom(this.minimap.zoom / 1.4));
    $$('.chat-tab').forEach((t) => t.addEventListener('click', () => {
      $$('.chat-tab').forEach((x) => x.classList.toggle('active', x === t));
      this.log.classList.toggle('filter-system', t.dataset.tab === 'system');
    }));
    $('#chat-form').addEventListener('submit', (e) => { e.preventDefault(); this.submitChat(); });
    this.input.addEventListener('keydown', (e) => {
      e.stopPropagation(); // typing never moves the character
      if (e.key === 'Escape') { this.input.value = ''; this.input.blur(); }
    });
  }

  bindWorld(base, labels) {
    this.minimap = new Minimap($('#minimap'), base);
    this.worldMap = new WorldMap($('#worldmap'), base, labels);
  }

  setCharacter(c, stats) {
    this.char = c;
    const a = ARCHETYPES[c.archetype];
    $('#hud-name').textContent = c.name;
    $('#hud-crest').textContent = a.crest;
    this.setStats(stats);
    if (this.open === 'character') this.renderCharacter();
  }

  setStats(s) {
    this.stats = s;
    $('#hud-level').textContent = s.level;
    $('#hud-hp-fill').style.width = `${(s.hp / s.maxHP) * 100}%`;
    $('#hud-mp-fill').style.width = `${(s.mp / s.maxMP) * 100}%`;
    $('#hud-hp-text').textContent = `${s.hp} / ${s.maxHP}`;
    $('#hud-mp-text').textContent = `${s.mp} / ${s.maxMP}`;
    const pct = Math.min(100, (s.exp / s.expNext) * 100);
    $('#hud-exp-fill').style.width = `${pct}%`;
    $('#hud-exp-text').textContent = `EXP ${pct.toFixed(2)}%`;
  }

  /** Called every frame from the world loop. */
  update(p, yaw, camYaw, regionName, dpr) {
    this.minimap?.draw(p.x, p.z, yaw, camYaw, Math.min(2, dpr));
    $('#hud-coords').textContent = `${Math.round(p.x)}, ${Math.round(-p.z)}`;
    if (regionName !== this._lastRegion) {
      const first = this._lastRegion === null;
      this._lastRegion = regionName;
      $('#hud-region').textContent = regionName;
      this.banner(regionName, first ? 'Welcome, traveller' : '');
      if (!first) this.system(`You entered ${regionName}.`, 'notice');
    }
    if (this.open === 'map') this.worldMap?.draw(p.x, p.z, yaw, Math.min(2, dpr));
  }

  setClock(text) { $('#hud-clock').textContent = text; }
  setPerf(text) { $('#hud-perf').textContent = text; }

  banner(title, sub = '') {
    const el = $('#hud-zone-banner');
    el.innerHTML = `${escapeHtml(title)}${sub ? `<small>${escapeHtml(sub)}</small>` : ''}`;
    el.classList.add('show');
    clearTimeout(this._bannerT);
    this._bannerT = setTimeout(() => el.classList.remove('show'), 3200);
  }

  // ---------------------------------------------------------------- windows
  toggle(name) {
    if (LATER[name]) { this.audio.play('error'); this.toast(LATER[name]); return; }
    if (this.open === name) { this.close(); return; }
    this.close(true);
    const win = $(`#win-${name}`);
    if (!win) return;
    this.open = name;
    win.hidden = false;
    this.audio.play(name === 'map' ? 'map' : 'panel');
    $$('#hud-menu .menu-btn').forEach((b) => b.classList.toggle('active', b.dataset.panel === name));
    if (name === 'character') this.renderCharacter();
  }

  close(silent = false) {
    if (!this.open) return false;
    $(`#win-${this.open}`).hidden = true;
    this.open = null;
    $$('#hud-menu .menu-btn').forEach((b) => b.classList.remove('active'));
    if (!silent) this.audio.play('back');
    return true;
  }

  renderCharacter() {
    const c = this.char, s = this.stats, a = ARCHETYPES[c.archetype];
    const body = $('#win-character-body');
    const row = (k, v) => [h('dt', {}, k), h('dd', {}, String(v))];
    body.replaceChildren(
      h('div', { class: 'char-head' }, h('span', { class: 'n' }, c.name), h('span', { class: 'c' }, `Lv ${s.level} ${a.name} · ${a.faction}`)),
      h('dl', { class: 'stat-grid' },
        ...row('HP', `${s.hp} / ${s.maxHP}`), ...row('MP', `${s.mp} / ${s.maxMP}`),
        ...row('Strength', s.STR), ...row('Intellect', s.INT), ...row('Dexterity', s.DEX), ...row('Vitality', s.VIT),
        ...row('Phy. Attack', s.phyAtk), ...row('Mag. Attack', s.magAtk), ...row('Phy. Defence', s.phyDef), ...row('Mag. Defence', s.magDef),
        ...row('Hit Rate', s.hit), ...row('Parry', s.parry), ...row('Experience', `${s.exp} / ${s.expNext}`)),
      h('ul', { class: 'equip-list' }, ...a.equipment.map(([slot, name]) => h('li', {}, h('span', {}, slot), h('span', {}, name)))),
    );
  }

  // ---------------------------------------------------------------- chat
  msg(html, cls = '') {
    const el = h('div', { class: `msg ${cls}` });
    el.innerHTML = html;
    this.log.append(el);
    while (this.log.children.length > 150) this.log.firstChild.remove();
    this.log.scrollTop = this.log.scrollHeight;
  }
  system(text, cls = 'system') { this.msg(escapeHtml(text), cls); }
  clearChat() { this.log.replaceChildren(); this._lastRegion = null; }

  focusChat() { this.input.focus(); }
  get typing() { return document.activeElement === this.input; }

  submitChat() {
    const text = this.input.value.trim();
    this.input.value = '';
    this.input.blur();
    if (!text) return;
    if (text.startsWith('/')) { this.onCommand?.(text.slice(1).split(/\s+/)); return; }
    this.msg(`<span class="who">${escapeHtml(this.char?.name || 'You')}:</span> ${escapeHtml(text)}`);
  }
}
