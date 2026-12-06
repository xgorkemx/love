// Character roster persistence + character creation screen.
import { $, $$, h, store } from './utils.js';
import { ARCHETYPES, HAIRSTYLES, HAIR_COLORS, FACES } from './characters.js';

export const MAX_SLOTS = 4;
const RESERVED = ['admin', 'gm', 'gamemaster', 'moderator', 'system', 'lotusgate', 'support'];
// names already taken by "other players" on every server (simulated)
const TAKEN = ['Wanderer', 'Silkblade', 'Moonarcher', 'Ironwall', 'Jadefox', 'Dragonheart'];
const NAME_RE = /^[A-Za-z][A-Za-z0-9_]*$/;

// ------------------------------------------------------------------ roster
export class Roster {
  constructor(user, serverId) {
    this.key = `jc.chars.${user}.${serverId}`;
    let list = store.get(this.key, null);
    if (!Array.isArray(list)) { list = seedCharacters(); store.set(this.key, list); }
    this.list = list.filter((c) => c && ARCHETYPES[c.archetype]).slice(0, MAX_SLOTS);
  }
  save() { store.set(this.key, this.list); }
  add(c) { this.list.push(c); this.save(); }
  remove(id) { this.list = this.list.filter((c) => c.id !== id); this.save(); }
  touch(id) { const c = this.list.find((x) => x.id === id); if (c) { c.lastPlayed = Date.now(); this.save(); } }
  get full() { return this.list.length >= MAX_SLOTS; }
}

function seedCharacters() {
  const day = 86400000, now = Date.now();
  return [
    { id: 'c1', name: 'Wulan', archetype: 'eastern', gender: 'male', hair: 0, hairColor: 0, face: 0, level: 42, location: 'Dunhuang Gate', status: 'ready', lastPlayed: now - day * 1 },
    { id: 'c2', name: 'Aldric', archetype: 'western', gender: 'male', hair: 1, hairColor: 4, face: 3, level: 37, location: 'Caravanserai of Merv', status: 'resting', lastPlayed: now - day * 6 },
    { id: 'c3', name: 'Meixing', archetype: 'archer', gender: 'female', hair: 2, hairColor: 1, face: 2, level: 29, location: 'Singing Dunes', status: 'ready', lastPlayed: now - day * 2 },
  ];
}

export function validateName(name, roster) {
  const n = name.trim();
  const len = n.length >= 3 && n.length <= 16;
  const chars = n.length > 0 && NAME_RE.test(n);
  const lower = n.toLowerCase();
  const unique = n.length > 0 && !roster.list.some((c) => c.name.toLowerCase() === lower)
    && !TAKEN.some((t) => t.toLowerCase() === lower) && !RESERVED.some((r) => lower.includes(r));
  return { len, chars, unique, ok: len && chars && unique, name: n };
}

// ------------------------------------------------------------------ creation UI
export class CreationController {
  constructor({ audio, stage, onConfirm, onCancel, onZoom }) {
    this.audio = audio; this.stage = stage; this.onConfirm = onConfirm; this.onCancel = onCancel; this.onZoom = onZoom;
    this.nameInput = $('#create-name');
    this.msg = $('#create-message');
    this.app = { archetype: 'eastern', gender: 'male', hair: 0, hairColor: 0, face: 0 };
    this.roster = null;

    // archetype cards
    const grid = $('#archetype-grid');
    for (const a of Object.values(ARCHETYPES)) {
      const card = h('div', { class: 'archetype', 'data-arch': a.key, tabindex: '0', role: 'button', 'data-sfx': 'switch' },
        h('div', { class: `crest ${a.key}` }, h('span', {}, a.crest)),
        h('div', { class: 'a-name' }, a.name), h('div', { class: 'a-race' }, a.race));
      card.addEventListener('click', () => this.setArchetype(a.key));
      card.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); card.click(); } });
      grid.append(card);
    }
    // hair colours
    const sw = $('#hair-colors');
    HAIR_COLORS.forEach((c, i) => {
      const s = h('button', { type: 'button', class: 'swatch', style: { background: c }, title: `Hair colour ${i + 1}`, 'aria-label': `Hair colour ${i + 1}` });
      s.addEventListener('click', () => { this.app.hairColor = i; this.stage.model?.setHairColor(i); this.paint(); });
      sw.append(s);
    });
    // gender
    $$('#gender-seg button').forEach((b) => b.addEventListener('click', () => {
      if (b.disabled || this.app.gender === b.dataset.gender) return;
      this.app.gender = b.dataset.gender; this.rebuild();
    }));
    // steppers
    $$('#screen-create .stepper').forEach((st) => st.querySelectorAll('.step-btn').forEach((btn) => btn.addEventListener('click', () => {
      const dir = Number(btn.dataset.dir);
      if (st.dataset.step === 'hair') this.app.hair = (this.app.hair + dir + HAIRSTYLES.length) % HAIRSTYLES.length;
      else { this.app.face = (this.app.face + dir + FACES.length) % FACES.length; }
      this.rebuild();
    })));
    $('#btn-randomize').addEventListener('click', () => this.randomize());
    this.nameInput.addEventListener('input', () => { this.validate(); this.msg.textContent = ''; this.nameInput.classList.remove('invalid'); });
    this.nameInput.addEventListener('keydown', (e) => { this.audio.play('type'); if (e.key === 'Enter') { e.preventDefault(); this.confirm(); } });
    $('#btn-create-confirm').addEventListener('click', () => this.confirm());
    $('#btn-create-cancel').addEventListener('click', () => this.onCancel());
    // preview chips (animation + zoom)
    $$('#screen-create .chip[data-anim]').forEach((c) => c.addEventListener('click', () => {
      $$('#screen-create .chip[data-anim]').forEach((x) => x.classList.toggle('active', x === c));
      this.stage.setAnimation(c.dataset.anim);
    }));
    $$('#screen-create .chip[data-zoom]').forEach((c) => c.addEventListener('click', () => {
      $$('#screen-create .chip[data-zoom]').forEach((x) => x.classList.toggle('active', x === c));
      this.onZoom(c.dataset.zoom);
    }));
  }

  enter(roster) {
    this.roster = roster;
    this.app = { archetype: 'eastern', gender: 'male', hair: 0, hairColor: 0, face: 0 };
    this.nameInput.value = '';
    this.msg.textContent = '';
    this.nameInput.classList.remove('invalid');
    $$('#screen-create .chip[data-anim]').forEach((x) => x.classList.toggle('active', x.dataset.anim === 'idle'));
    $$('#screen-create .chip[data-zoom]').forEach((x) => x.classList.toggle('active', x.dataset.zoom === 'body'));
    this.stage.setAnimation('idle');
    this.stage.show(this.app, { mode: 'reveal' });
    this.paint(); this.validate();
    setTimeout(() => this.nameInput.focus(), 500);
  }

  setArchetype(key) {
    if (this.app.archetype === key) return;
    this.app.archetype = key;
    if (!ARCHETYPES[key].genders.includes(this.app.gender)) this.app.gender = ARCHETYPES[key].genders[0];
    this.stage.show(this.app, { mode: 'reveal', resetYaw: true });
    this.paint();
  }

  rebuild() {
    this.audio.play('step');
    this.stage.show(this.app, { mode: 'instant', resetYaw: false });
    this.paint();
  }

  randomize() {
    const keys = Object.keys(ARCHETYPES);
    const r = (n) => Math.floor(Math.random() * n);
    this.app = { archetype: keys[r(keys.length)], gender: Math.random() < 0.5 ? 'male' : 'female', hair: r(HAIRSTYLES.length), hairColor: r(HAIR_COLORS.length), face: r(FACES.length) };
    this.stage.show(this.app, { mode: 'reveal', resetYaw: false });
    this.paint();
  }

  paint() {
    const a = ARCHETYPES[this.app.archetype];
    $$('#archetype-grid .archetype').forEach((c) => c.classList.toggle('active', c.dataset.arch === a.key));
    $$('#gender-seg button').forEach((b) => {
      b.classList.toggle('active', b.dataset.gender === this.app.gender);
      b.disabled = !a.genders.includes(b.dataset.gender);
    });
    $('#hair-value').textContent = HAIRSTYLES[this.app.hair];
    $('#face-value').textContent = FACES[this.app.face].name + (FACES[this.app.face].beard ? (this.app.gender === 'male' ? ' (beard)' : ' (jewel)') : '');
    $$('#hair-colors .swatch').forEach((s, i) => s.classList.toggle('active', i === this.app.hairColor));
    const max = 20;
    $('#archetype-desc').replaceChildren(
      h('div', { class: 'ad-title' }, a.name), h('div', { class: 'ad-race' }, `${a.race} · ${a.faction}`), h('p', {}, a.desc),
      ...Object.entries(a.stats).map(([k, v]) => h('div', { class: 'stat' }, h('span', {}, k), h('div', { class: 'bar' }, h('i', { style: { width: `${(v / max) * 100}%` } })), h('em', {}, v))),
    );
  }

  validate() {
    const v = validateName(this.nameInput.value, this.roster);
    const empty = this.nameInput.value.trim() === '';
    for (const li of $$('#name-rules li')) {
      const ok = v[li.dataset.rule];
      li.className = empty ? '' : ok ? 'ok' : 'bad';
    }
    return v;
  }

  confirm() {
    const v = this.validate();
    if (this.roster.full) { this.fail('All character slots are in use.'); return; }
    if (!v.ok) {
      this.fail(!v.len ? 'Name must be 3–16 characters long.' : !v.chars ? 'Use letters, numbers or underscore, starting with a letter.' : 'That name is already taken.');
      return;
    }
    const c = {
      id: `c${Date.now().toString(36)}`, name: v.name, ...this.app, level: 1,
      location: ARCHETYPES[this.app.archetype].race === 'Western' ? 'Caravanserai of Merv' : 'Dunhuang Gate',
      status: 'ready', lastPlayed: Date.now(), created: Date.now(),
    };
    this.audio.play('gong');
    this.onConfirm(c);
  }

  fail(text) {
    this.msg.className = 'form-message';
    this.msg.textContent = text;
    this.nameInput.classList.remove('invalid'); void this.nameInput.offsetWidth; this.nameInput.classList.add('invalid');
    this.audio.play('error');
    this.nameInput.focus();
  }
}
