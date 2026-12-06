// Phase 3 windows: inventory + equipment, skills, quest journal and tracker,
// NPC dialogue and shops. All state changes go through logic/*.js rules.
import { $, $$, h } from '../utils.js';
import { ITEMS, SLOTS, SLOT_NAMES, RARITY, statLines, canUseClass, equipFromSlot, unequip, addItem, sellValue, freeSlots } from '../logic/items.js';
import { SKILL_TREES, MAX_RANK, freePoints, canLearn, learn, describe } from '../logic/skills.js';
import { QUESTS, questState, progress, accept, abandon, turnIn, onTalk, turnInNpc } from '../logic/quests.js';
import { NPCS } from './npcs.js';
import { destinations } from '../logic/travel.js';
import { CITIES } from '../logic/zones.js';

export const STORAGE_SLOTS = 60;

const OWN = ['inv', 'skills', 'quests', 'npc', 'shop', 'portal', 'storage'];

export class Panels {
  constructor({ hud, audio }) {
    this.hud = hud; this.audio = audio;
    this.openSet = [];
    this.selQuest = null;
    this.npc = null;
    this.tip = $('#item-tip');
    for (const name of OWN) $(`#win-${name} .win-close`)?.addEventListener('click', (e) => { e.stopPropagation(); this.close(name); });
    document.addEventListener('mousemove', (e) => { if (!this.tip.hidden) this._placeTip(e.clientX, e.clientY); });
  }

  /** world: { char, combat, save } */
  bind(world) { this.world = world; }
  get char() { return this.world.char; }
  get combat() { return this.world.combat; }

  handles(name) { return OWN.includes(name); }
  isOpen(name) { return this.openSet.includes(name); }

  toggle(name) { this.isOpen(name) ? this.close(name) : this.open(name); }

  open(name) {
    if (!this.isOpen(name)) this.openSet.push(name);
    $(`#win-${name}`).hidden = false;
    this.audio.play('panel');
    $$('#hud-menu .menu-btn').forEach((b) => { if (b.dataset.panel === name) b.classList.add('active'); });
    this.render(name);
  }

  close(name) {
    if (!this.isOpen(name)) return;
    this.openSet = this.openSet.filter((n) => n !== name);
    $(`#win-${name}`).hidden = true;
    $$('#hud-menu .menu-btn').forEach((b) => { if (b.dataset.panel === name) b.classList.remove('active'); });
    if (name === 'npc') { this.close('shop'); this.npc = null; }
    if (name === 'shop' || name === 'storage') $('#inv-hint').textContent = 'Click: equip / use · Click equipped item: unequip';
    this.hideTip();
  }

  /** Esc: close the most recently opened window. */
  closeTop() {
    const top = this.openSet[this.openSet.length - 1];
    if (!top) return false;
    this.close(top); this.audio.play('back');
    return true;
  }

  closeAll() { [...this.openSet].forEach((n) => this.close(n)); }

  render(name) {
    if (!this.world?.char) return;
    if (name === 'inv') this.renderInv();
    else if (name === 'skills') this.renderSkills();
    else if (name === 'quests') this.renderQuests();
    else if (name === 'shop') this.renderShop();
    else if (name === 'portal') this.renderPortal();
    else if (name === 'storage') this.renderStorage();
  }

  /** Re-render whatever is open (after loot, level-up, purchase…). */
  refresh() { this.openSet.forEach((n) => n !== 'npc' && this.render(n)); this.renderTracker(); }

  _changed({ stats = false } = {}) {
    if (stats) this.combat.recalc(false);
    this.combat._pushStats();
    this.hud.setGold(this.char.gold);
    this.world.markDirty();
    this.refresh();
  }

  // ================================================================ tooltips
  showTip(k, e, extra = '') {
    const it = ITEMS[k]; if (!it) return;
    const c = this.char, rows = [];
    rows.push(h('div', { class: 't', style: { color: RARITY[it.rarity] || 'var(--gold-1)' } }, it.name));
    rows.push(h('div', { class: 'k' }, it.kind === 'equip' ? `${SLOT_NAMES[it.slot]} · Level ${it.level}${it.cls ? ` · ${it.cls.map((x) => ({ eastern: 'Warden', western: 'Knight', archer: 'Archer' }[x])).join('/')}` : ''}` : it.kind[0].toUpperCase() + it.kind.slice(1)));
    for (const l of statLines(it)) rows.push(h('div', { class: 's' }, l));
    if (it.kind === 'equip') {
      if (!canUseClass(it, c.archetype)) rows.push(h('div', { class: 'r' }, 'Your class cannot use this.'));
      else if ((c.level || 1) < it.level) rows.push(h('div', { class: 'r' }, `Requires level ${it.level}.`));
      const cur = c.equip[it.slot];
      if (cur && cur !== k && extra !== 'equipped') rows.push(h('div', { class: 'cmp' }, `Equipped: ${ITEMS[cur].name} (${statLines(ITEMS[cur]).join(', ') || '—'})`));
    }
    if (it.desc) rows.push(h('div', { class: 'd' }, it.desc));
    rows.push(h('div', { class: 'v' }, extra === 'buy' ? `Price: ${it.price} gold` : `Sells for ${sellValue(k)} gold`));
    this.tip.replaceChildren(...rows);
    this.tip.hidden = false;
    this._placeTip(e.clientX, e.clientY);
  }
  _placeTip(x, y) {
    const r = this.tip.getBoundingClientRect();
    this.tip.style.left = `${Math.min(innerWidth - r.width - 8, x + 16)}px`;
    this.tip.style.top = `${Math.min(innerHeight - r.height - 8, y + 12)}px`;
  }
  hideTip() { this.tip.hidden = true; }

  // ================================================================ inventory
  renderInv() {
    const c = this.char;
    const doll = SLOTS.map((slot) => {
      const k = c.equip[slot], it = k && ITEMS[k];
      const el = h('div', { class: `eq-slot${it ? '' : ' empty'}`, 'data-slot': slot }, h('span', { class: 'lbl' }, SLOT_NAMES[slot].toUpperCase()), it ? it.icon : '');
      if (it) {
        el.append(h('span', { class: 'rar', style: { '--rc': RARITY[it.rarity] } }));
        el.addEventListener('mouseenter', (e) => this.showTip(k, e, 'equipped'));
        el.addEventListener('mouseleave', () => this.hideTip());
        el.addEventListener('click', () => this.doUnequip(slot));
        el.addEventListener('contextmenu', (e) => { e.preventDefault(); this.doUnequip(slot); });
      }
      return el;
    });
    $('#equip-doll').replaceChildren(...doll);
    const cells = c.inv.map((e, i) => {
      if (!e) return h('div', { class: 'bag-cell empty-cell', 'data-idx': i });
      const it = ITEMS[e.k];
      const bad = it.kind === 'equip' && (!canUseClass(it, c.archetype) || (c.level || 1) < it.level);
      const el = h('div', { class: `bag-cell${bad ? ' bad' : ''}`, 'data-idx': i, 'data-item': e.k }, it.icon,
        ...(e.n > 1 ? [h('span', { class: 'count' }, String(e.n))] : []),
        ...(it.rarity ? [h('span', { class: 'rar', style: { '--rc': RARITY[it.rarity] } })] : []));
      el.addEventListener('mouseenter', (ev) => this.showTip(e.k, ev));
      el.addEventListener('mouseleave', () => this.hideTip());
      el.addEventListener('contextmenu', (ev) => { ev.preventDefault(); this.itemAction(i); });
      el.addEventListener('click', () => this.itemAction(i));
      return el;
    });
    $('#inv-grid').replaceChildren(...cells);
    $('#inv-gold').textContent = `Gold: ${(c.gold || 0).toLocaleString('en-US')} · ${freeSlots(c)} free slots`;
  }

  /** Default action for an inventory slot: sell (shop open), equip, or use. */
  itemAction(i) {
    const c = this.char, e = c.inv[i]; if (!e) return;
    const it = ITEMS[e.k];
    this.hideTip();
    if (this.isOpen('storage')) { this.deposit(i); return; }
    if (this.isOpen('shop')) {
      if (it.kind === 'trophy' && Object.keys(QUESTS).some((id) => questState(c, id) === 'active' && QUESTS[id].objectives.some((o) => o.item === e.k))) {
        this.audio.play('error'); this.hud.system('You need that for a quest.', 'error'); return;
      }
      const gold = sellValue(e.k) * e.n;
      c.inv[i] = null; c.gold += gold;
      this.audio.play('coins');
      this.hud.system(`Sold ${e.n}× ${it.name} for ${gold} gold.`, 'loot');
      this._changed();
      return;
    }
    if (it.kind === 'equip') {
      const r = equipFromSlot(c, i);
      this.audio.play(r.ok ? 'pickup' : 'error');
      this.hud.system(r.msg, r.ok ? 'notice' : 'error');
      if (r.ok) this._changed({ stats: true });
    } else if (it.kind === 'consumable') {
      this.combat.useItem(e.k);
      this.refresh();
    } else {
      this.hud.system(`${it.name}: ${it.desc} Sell it to a merchant.`);
    }
  }

  doUnequip(slot) {
    const r = unequip(this.char, slot);
    this.hideTip();
    if (r.msg) this.hud.system(r.msg, r.ok ? 'notice' : 'error');
    this.audio.play(r.ok ? 'pickup' : 'error');
    if (r.ok) this._changed({ stats: true });
  }

  // ================================================================ skills
  renderSkills() {
    const c = this.char, tree = SKILL_TREES[c.archetype];
    $('#skill-points').textContent = `Skill points: ${freePoints(c)}`;
    const rows = tree.map((s, i) => {
      const rank = c.skills[s.key] || 0, can = canLearn(c, s);
      const btn = h('button', { class: 'btn btn-small', disabled: !can.ok }, h('span', { class: 'btn-label' }, rank ? 'Rank up' : 'Learn'));
      btn.addEventListener('click', () => {
        const r = learn(c, s);
        this.audio.play(r.ok ? 'confirm' : 'error');
        this.hud.system(r.msg, r.ok ? 'notice' : 'error');
        if (r.ok) this._changed();
      });
      return h('div', { class: `skill-row${rank ? '' : ' locked'}` },
        h('div', { class: 'ic', title: `Hotbar key ${i + 1}` }, s.icon),
        h('div', {},
          h('div', { class: 'n' }, s.name, h('small', {}, `Key ${i + 1} · Rank ${rank}/${MAX_RANK}`)),
          h('div', { class: 'dsc' }, describe(s, Math.max(1, rank))),
          ...(can.ok || rank >= MAX_RANK ? [] : [h('div', { class: 'req' }, can.msg)])),
        rank >= MAX_RANK ? h('span', { class: 'dsc' }, 'Max') : btn);
    });
    $('#skill-list').replaceChildren(...rows);
  }

  // ================================================================ quests
  rewardText(id) {
    const q = QUESTS[id], r = q.reward, parts = [];
    if (r.exp) parts.push(`${r.exp} EXP`);
    if (r.gold) parts.push(`${r.gold} gold`);
    for (const [k, n] of r.items || []) parts.push(`${n > 1 ? `${n}× ` : ''}${ITEMS[k].name}`);
    if (r.classItem) parts.push(ITEMS[`${this.char.archetype}_${r.classItem}`].name);
    return parts.join(' · ');
  }

  renderQuests() {
    const c = this.char;
    const ids = Object.keys(QUESTS);
    const active = ids.filter((id) => ['active', 'complete'].includes(questState(c, id)));
    const avail = ids.filter((id) => questState(c, id) === 'available');
    const done = ids.filter((id) => questState(c, id) === 'done');
    if (!this.selQuest || ![...active, ...avail, ...done].includes(this.selQuest)) this.selQuest = active[0] || avail[0] || done[0] || null;
    const li = (id, st) => {
      const el = h('li', { class: id === this.selQuest ? 'sel' : '' }, QUESTS[id].title, h('span', { class: 'st' }, st));
      el.addEventListener('click', () => { this.selQuest = id; this.renderQuests(); });
      return el;
    };
    const list = [];
    list.push(h('li', { class: 'hdr' }, `ACTIVE (${active.length})`), ...active.map((id) => li(id, questState(c, id) === 'complete' ? 'Ready' : '')));
    if (avail.length) list.push(h('li', { class: 'hdr' }, 'AVAILABLE'), ...avail.map((id) => li(id, `from ${NPCS[QUESTS[id].giver].name}`)));
    if (done.length) list.push(h('li', { class: 'hdr' }, 'COMPLETED'), ...done.map((id) => li(id, '✓')));
    $('#quest-list').replaceChildren(...list);
    const det = $('#quest-detail');
    if (!this.selQuest) { det.replaceChildren(h('p', {}, 'No quests yet. Look for NPCs with a golden ! above their heads.')); return; }
    const id = this.selQuest, q = QUESTS[id], st = questState(c, id);
    const kids = [h('h3', {}, q.title), h('p', {}, q.text)];
    if (st !== 'done') for (const o of progress(c, id)) kids.push(h('div', { class: `obj${o.done ? ' ok' : ''}` }, `${o.done ? '✓' : '•'} ${o.label}: ${o.have}/${o.count}`));
    kids.push(h('div', { class: 'rw' }, `Reward: ${this.rewardText(id)}`));
    if (st === 'available') kids.push(h('p', { style: { color: 'var(--text-dim)', marginTop: '8px' } }, `Speak to ${NPCS[q.giver].name} (${NPCS[q.giver].title}) to accept.`));
    if (st === 'complete') kids.push(h('p', { style: { color: 'var(--jade)', marginTop: '8px' } }, `Return to ${NPCS[turnInNpc(id)].name}.`));
    if (st === 'active' || st === 'complete') {
      const b = h('button', { class: 'btn btn-small', style: { marginTop: '10px' } }, h('span', { class: 'btn-label' }, 'Abandon'));
      b.addEventListener('click', () => { const r = abandon(c, id); if (r.ok) { this.hud.system(r.msg); this.audio.play('back'); this._changed(); } });
      kids.push(b);
    }
    det.replaceChildren(...kids);
  }

  renderTracker() {
    const c = this.char, el = $('#quest-tracker');
    if (!c?.quests) { el.replaceChildren(); return; }
    const rows = [];
    for (const id of Object.keys(QUESTS)) {
      const st = questState(c, id);
      if (st !== 'active' && st !== 'complete') continue;
      rows.push(h('div', { class: 'qt' }, QUESTS[id].title + (st === 'complete' ? ' — Ready' : '')));
      if (st === 'complete') rows.push(h('div', { class: 'qo ok' }, `Return to ${NPCS[turnInNpc(id)].name}`));
      else for (const o of progress(c, id)) rows.push(h('div', { class: `qo${o.done ? ' ok' : ''}` }, `${o.label}: ${o.have}/${o.count}`));
    }
    el.replaceChildren(...rows);
  }

  // ================================================================ NPC dialogue
  talkTo(npcKey) {
    const c = this.char;
    const changed = onTalk(c, npcKey);
    if (changed.length) { this.hud.system(`Objective complete: speak with ${NPCS[npcKey].name}.`, 'notice'); this.world.markDirty(); }
    this.npc = npcKey;
    this.open('npc');
    this.showNpcHome();
    this.renderTracker();
  }

  _npcView(text, options) {
    const d = NPCS[this.npc];
    $('#npc-name').textContent = d.name;
    $('#npc-title').textContent = d.title;
    $('#npc-text').textContent = text;
    $('#npc-options').replaceChildren(...options.map(([label, fn, mark]) => {
      const b = h('button', { class: 'npc-opt' }, ...(mark ? [h('span', { class: 'q' }, mark)] : []), label);
      b.addEventListener('click', () => { this.audio.play('click'); fn(); });
      return b;
    }));
  }

  showNpcHome() {
    const c = this.char, key = this.npc, d = NPCS[key];
    const opts = [];
    for (const id of Object.keys(QUESTS)) {
      const st = questState(c, id), q = QUESTS[id];
      if (st === 'complete' && turnInNpc(id) === key) opts.push([q.title, () => this.showQuestTurnIn(id), '?']);
      else if (st === 'available' && q.giver === key) opts.push([q.title, () => this.showQuestOffer(id), '!']);
      else if (st === 'active' && turnInNpc(id) === key) opts.push([`${q.title} (in progress)`, () => this.showQuestProgress(id), '…']);
    }
    if (d.shop) opts.push(['Show me your wares.', () => this.openShop()]);
    if (d.storage) opts.push(['Open my storage.', () => this.openStorage()]);
    if (d.portal) opts.push(['I want to use the portal.', () => { this.close('npc'); this.openPortal(d.portal); }]);
    opts.push(['Farewell.', () => this.close('npc')]);
    this._npcView(d.greet, opts);
  }

  showQuestOffer(id) {
    const q = QUESTS[id];
    this._npcView(`${q.text}\n\nReward: ${this.rewardText(id)}`, [
      ['Accept', () => {
        const r = accept(this.char, id);
        this.audio.play(r.ok ? 'confirm' : 'error');
        this.hud.system(r.msg, r.ok ? 'notice' : 'error');
        if (r.ok) { this.hud.banner('Quest Accepted', q.title); this._changed(); }
        this.showNpcHome();
      }],
      ['Not now.', () => this.showNpcHome()],
    ]);
  }

  showQuestProgress(id) {
    const lines = progress(this.char, id).map((o) => `• ${o.label}: ${o.have}/${o.count}`).join('\n');
    this._npcView(`You have not finished yet.\n\n${lines}`, [['I will return.', () => this.showNpcHome()]]);
  }

  showQuestTurnIn(id) {
    const q = QUESTS[id];
    this._npcView(`${q.done}\n\nReward: ${this.rewardText(id)}`, [
      ['Complete quest', () => {
        const before = this.char.level;
        const r = turnIn(this.char, id);
        if (!r.ok) { this.audio.play('error'); this.hud.system(r.msg, 'error'); return; }
        this.audio.play('levelUp');
        this.hud.system(`${r.msg} +${q.reward.exp} EXP, +${q.reward.gold} gold.`, 'levelup');
        this.hud.banner('Quest Complete', q.title);
        if (r.levels) this.combat._levelUp(before);
        this._changed({ stats: true });
        this.showNpcHome();
      }],
      ['Later.', () => this.showNpcHome()],
    ]);
  }

  // ================================================================ shop
  shopStock() {
    const d = NPCS[this.npc]?.shop; if (!d) return [];
    if (d.sells) return d.sells;
    const cls = this.char.archetype, out = [];
    for (const t of d.gear) {
      out.push(`${cls}_weapon_${t}`, `${cls}_chest_${t}`);
      if (cls !== 'archer') out.push(`shield_${t}`);
      out.push(`boots_${t}`, `ring_${t}`);
    }
    return out;
  }

  openShop() {
    this.open('shop');
    this.open('inv');
    $('#inv-hint').textContent = 'Shop open: click an item in your bag to sell it.';
  }

  renderShop() {
    const d = NPCS[this.npc]?.shop; if (!d) { this.close('shop'); return; }
    $('#shop-name').textContent = d.name;
    const rows = this.shopStock().map((k) => {
      const it = ITEMS[k];
      const bad = it.kind === 'equip' && (this.char.level || 1) < it.level;
      const buy = h('button', { class: 'btn btn-small', disabled: (this.char.gold || 0) < it.price }, h('span', { class: 'btn-label' }, 'Buy'));
      buy.addEventListener('click', () => this.buy(k));
      const row = h('div', { class: 'shop-row' }, h('div', { class: 'ic' }, it.icon),
        h('div', { class: 'nm', style: { color: RARITY[it.rarity] || 'var(--text)' } }, it.name, h('small', { style: { color: bad ? '#ff8b78' : '' } }, it.kind === 'equip' ? `Lv ${it.level} · ${statLines(it).join(', ')}` : it.desc)),
        h('div', { class: 'pr' }, `${it.price} g`), buy);
      row.addEventListener('mouseenter', (e) => this.showTip(k, e, 'buy'));
      row.addEventListener('mouseleave', () => this.hideTip());
      return row;
    });
    $('#shop-list').replaceChildren(...rows);
  }

  buy(k) {
    const c = this.char, it = ITEMS[k];
    if ((c.gold || 0) < it.price) { this.audio.play('error'); this.hud.system('Not enough gold.', 'error'); return; }
    if (addItem(c, k, 1)) { this.audio.play('error'); this.hud.system('Your bag is full.', 'error'); return; }
    c.gold -= it.price;
    this.audio.play('coins');
    this.hud.system(`Bought ${it.name} for ${it.price} gold.`, 'loot');
    this._changed();
  }

  // ================================================================ storage (shared by every storage keeper)
  ensureStorage() { const c = this.char; c.storage = c.storage || []; while (c.storage.length < STORAGE_SLOTS) c.storage.push(null); return c.storage; }
  openStorage() {
    this.ensureStorage();
    this.open('storage'); this.open('inv');
    $('#inv-hint').textContent = 'Storage open: click an item in your bag to deposit it.';
  }
  renderStorage() {
    const st = this.ensureStorage();
    const cells = st.map((e, i) => {
      if (!e) return h('div', { class: 'bag-cell empty-cell' });
      const it = ITEMS[e.k];
      const el = h('div', { class: 'bag-cell', 'data-item': e.k }, it.icon, ...(e.n > 1 ? [h('span', { class: 'count' }, String(e.n))] : []), ...(it.rarity ? [h('span', { class: 'rar', style: { '--rc': RARITY[it.rarity] } })] : []));
      el.addEventListener('mouseenter', (ev) => this.showTip(e.k, ev));
      el.addEventListener('mouseleave', () => this.hideTip());
      el.addEventListener('click', () => this.withdraw(i));
      return el;
    });
    $('#storage-grid').replaceChildren(...cells);
    $('#storage-info').textContent = `${st.filter(Boolean).length} / ${STORAGE_SLOTS} slots used · click to withdraw`;
  }
  deposit(i) {
    const c = this.char, e = c.inv[i]; if (!e) return;
    const st = this.ensureStorage(), it = ITEMS[e.k], max = it.kind === 'equip' ? 1 : 999;
    let n = e.n;
    for (const s of st) if (n > 0 && s && s.k === e.k && s.n < max) { const a = Math.min(n, max - s.n); s.n += a; n -= a; }
    for (let j = 0; j < st.length && n > 0; j++) if (!st[j]) { const a = Math.min(n, max); st[j] = { k: e.k, n: a }; n -= a; }
    if (n === e.n) { this.audio.play('error'); this.hud.system('Your storage is full.', 'error'); return; }
    const moved = e.n - n;
    if (n > 0) e.n = n; else c.inv[i] = null;
    this.hideTip(); this.audio.play('pickup');
    this.hud.system(`Stored ${moved}× ${it.name}.`);
    this._changed();
  }
  withdraw(i) {
    const st = this.ensureStorage(), e = st[i]; if (!e) return;
    const rest = addItem(this.char, e.k, e.n);
    if (rest === e.n) { this.audio.play('error'); this.hud.system('Your bag is full.', 'error'); return; }
    const it = ITEMS[e.k], moved = e.n - rest;
    if (rest > 0) e.n = rest; else st[i] = null;
    this.hideTip(); this.audio.play('pickup');
    this.hud.system(`Withdrew ${moved}× ${it.name}.`);
    this._changed();
  }

  // ================================================================ portal
  openPortal(from) {
    this.portalFrom = from;
    const list = destinations(this.char, from);
    this.portalSel = list.find((d) => d.unlocked)?.id || list[0]?.id || null;
    this.open('portal');
    this.audio.play('portalOpen');
  }
  renderPortal() {
    const from = this.portalFrom; if (!from) return;
    $('#portal-from').textContent = `Departing from ${CITIES[from].name}`;
    const list = destinations(this.char, from);
    const cards = list.map((d) => {
      const img = this.world.previews?.[d.id];
      const el = h('button', { class: `portal-card${d.id === this.portalSel ? ' sel' : ''}${d.unlocked ? '' : ' locked'}`, 'data-dest': d.id },
        img ? h('img', { src: img, alt: d.name }) : h('div', { class: 'ph' }),
        h('div', { class: 'pn' }, d.name), h('div', { class: 'pd' }, d.unlocked ? d.desc : 'Not yet attuned — travel there on foot first.'));
      el.addEventListener('click', () => { this.portalSel = d.id; this.audio.play('click'); this.renderPortal(); });
      return el;
    });
    $('#portal-list').replaceChildren(...cards);
    const sel = list.find((d) => d.id === this.portalSel);
    const go = $('#portal-go');
    go.disabled = !sel?.unlocked;
    go.onclick = () => { if (sel?.unlocked) this.world.teleport(from, sel.id); };
  }
}
