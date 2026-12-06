// In-game HUD: player frame, minimap, chat, hotbar, menu, windows.
import { $, $$, h, escapeHtml } from '../utils.js';
import { ARCHETYPES } from '../characters.js';
import { ITEMS } from '../logic/combat.js';
import * as THREE from 'three';
import { Minimap, WorldMap } from './minimap.js';

const LATER = { skills: 'The full skill tree arrives in Phase 3. Your class skill is on key 1.', quests: 'Quests arrive in Phase 3.' };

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
    this.slots = [];
    for (let i = 1; i <= 10; i++) {
      const el = h('div', { class: 'hot-slot empty', title: 'Empty slot' }, h('kbd', {}, String(i % 10)));
      el.addEventListener('click', () => this.onSlot?.(i % 10));
      bar.append(el); this.slots.push(el);
    }
    this.floats = []; this.plates = new Map();
    this.fxLayer = $('#fx-layer');
    this._p = new THREE.Vector3();
    $('#btn-resurrect').addEventListener('click', () => this.onResurrect?.());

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
    if (this.open === 'character' && this.char) this.renderCharacter();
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
    if (name === 'bag') this.renderBag();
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
        ...row('Hit Rate', s.hit), ...row('Parry', s.parry), ...row('Critical', `${Math.round(s.critChance * 100)}%`),
        ...row('Experience', `${s.exp} / ${s.expNext}`), ...row('Gold', (c.gold || 0).toLocaleString('en-US'))),
      h('ul', { class: 'equip-list' }, ...a.equipment.map(([slot, name]) => h('li', {}, h('span', {}, slot), h('span', {}, name)))),
    );
  }

  // ---------------------------------------------------------------- combat
  setTarget(m) {
    const el = $('#hud-target');
    if (!m) { el.hidden = true; this.target = null; return; }
    this.target = m;
    el.hidden = false;
    el.classList.toggle('elite', !!m.def.elite);
    $('#tg-level').textContent = m.level;
    const name = $('#tg-name'); name.textContent = m.def.name; name.classList.toggle('passive', !m.def.aggressive && !m.inCombat);
    $('#tg-tag').textContent = m.def.elite ? 'ELITE' : m.def.aggressive ? 'AGGRESSIVE' : '';
    this._targetHp(m);
  }
  _targetHp(m) {
    $('#tg-hp-fill').style.width = `${(m.hp / m.maxHp) * 100}%`;
    $('#tg-hp-text').textContent = `${Math.ceil(m.hp)} / ${m.maxHp}`;
  }

  setGold(g) { $('#hud-gold-text').textContent = g.toLocaleString('en-US'); if (this.open === 'bag') this.renderBag(); }

  setHotbar(st) {
    const key = JSON.stringify([st.skill.ready, Math.ceil(st.skill.cd * 10), st.hp.count, st.mp.count, Math.ceil(st.hp.cd * 10)]);
    if (key === this._hotKey) return;
    this._hotKey = key;
    const fill = (el, icon, title, { count, cd, max, dim }) => {
      el.className = `hot-slot filled${dim ? ' nomp' : ''}`; el.title = title;
      const p = cd > 0 ? (cd / max) * 100 : 0;
      el.replaceChildren(el.querySelector('kbd'), h('span', { class: 'ico' }, icon),
        ...(count !== undefined ? [h('span', { class: 'count' }, String(count))] : []),
        ...(cd > 0 ? [h('div', { class: 'cd', style: { '--p': `${p}%` } }), h('div', { class: 'cdt' }, cd >= 1 ? String(Math.ceil(cd)) : cd.toFixed(1))] : []));
    };
    fill(this.slots[0], st.skill.icon, `${st.skill.name} — ${st.skill.mp} MP, ${st.skill.cooldown}s cooldown. ${st.skill.desc}`, { cd: st.skill.cd, max: st.skill.cooldown, dim: !st.skill.ready && st.skill.cd <= 0 });
    fill(this.slots[8], st.hp.item.icon, `${st.hp.item.name} — ${st.hp.item.desc}`, { count: st.hp.count, cd: st.hp.cd, max: st.hp.max, dim: !st.hp.count });
    fill(this.slots[9], st.mp.item.icon, `${st.mp.item.name} — ${st.mp.item.desc}`, { count: st.mp.count, cd: st.mp.cd, max: st.mp.max, dim: !st.mp.count });
  }

  renderBag() {
    const c = this.char; if (!c) return;
    const entries = Object.entries(c.bag || {}).filter(([k, n]) => n > 0 && ITEMS[k]);
    const cells = entries.map(([k, n]) => {
      const it = ITEMS[k];
      const cell = h('div', { class: `bag-cell${it.kind === 'consumable' ? ' usable' : ''}`, title: `${it.name} — ${it.desc} (sells for ${it.value} gold)` }, it.icon, h('span', { class: 'count' }, String(n)));
      if (it.kind === 'consumable') cell.addEventListener('click', () => { this.onUseItem?.(k); this.renderBag(); });
      return cell;
    });
    while (cells.length < 24) cells.push(h('div', { class: 'bag-cell' }));
    $('#win-bag-body').replaceChildren(h('div', { class: 'bag-grid' }, ...cells), h('div', { class: 'bag-gold' }, `Gold: ${(c.gold || 0).toLocaleString('en-US')}`));
  }

  flashDamage() {
    const v = $('#damage-vignette'); v.classList.add('on');
    clearTimeout(this._vigT); this._vigT = setTimeout(() => v.classList.remove('on'), 120);
  }

  /** Floating combat text anchored to a world position. */
  floatText(pos, text, cls) {
    const el = h('div', { class: `ftext ${cls}` }, text);
    this.fxLayer.append(el);
    this.floats.push({ el, pos: pos.clone(), t: 0, life: cls === 'exp' ? 1.8 : 1.1, dx: (Math.random() - 0.5) * 40 });
  }

  showDeath(text) { $('#death-sub').textContent = text; $('#death-overlay').hidden = false; }
  hideDeath() { $('#death-overlay').hidden = true; }

  /** Project floating texts and monster health plates (called once per frame). */
  updateOverlay(dt, camera, monsters, player) {
    const W = this.fxLayer.clientWidth, H = this.fxLayer.clientHeight, p = this._p;
    for (let i = this.floats.length - 1; i >= 0; i--) {
      const f = this.floats[i]; f.t += dt;
      const k = f.t / f.life;
      if (k >= 1) { f.el.remove(); this.floats.splice(i, 1); continue; }
      p.copy(f.pos).project(camera);
      if (p.z > 1) { f.el.style.opacity = 0; continue; }
      const x = (p.x * 0.5 + 0.5) * W + f.dx * k, y = (-p.y * 0.5 + 0.5) * H - k * 60;
      f.el.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%) scale(${k < 0.12 ? 0.6 + k * 4 : 1.08 - k * 0.15})`;
      f.el.style.opacity = k > 0.7 ? (1 - k) / 0.3 : 1;
    }
    // plates: monsters fighting or recently hit, within 45 m
    const seen = new Set();
    if (monsters) for (const m of monsters.list) {
      if (m.state === 'dead' || !(m.inCombat || m.lastHitT < 8 || m === this.target)) continue;
      if (m.pos.distanceTo(player.pos) > 45) continue;
      p.copy(m.pos); p.y += m.model.height + 0.5; p.project(camera);
      if (p.z > 1 || Math.abs(p.x) > 1.1 || Math.abs(p.y) > 1.1) continue;
      seen.add(m.id);
      let el = this.plates.get(m.id);
      if (!el) { el = h('div', { class: 'plate' }, h('i'), h('b', {}, `${m.def.name} Lv${m.level}`)); this.fxLayer.append(el); this.plates.set(m.id, el); }
      el.firstChild.style.width = `${(m.hp / m.maxHp) * 100}%`;
      el.style.transform = `translate(${(p.x * 0.5 + 0.5) * W - 32}px, ${(-p.y * 0.5 + 0.5) * H}px)`;
    }
    for (const [id, el] of this.plates) if (!seen.has(id)) { el.remove(); this.plates.delete(id); }
    if (this.target) this._targetHp(this.target);
  }

  clearOverlay() {
    this.floats.forEach((f) => f.el.remove()); this.floats = [];
    this.plates.forEach((el) => el.remove()); this.plates.clear();
    this.setTarget(null); this.hideDeath();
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
