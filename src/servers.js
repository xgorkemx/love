// Server selection: live-updating list with status, population and ping.
import { $, h, sleep, clamp } from './utils.js';

export const SERVERS = [
  { id: 'dunhuang', name: 'Dunhuang', region: 'Eastern Frontier', status: 'online', pop: 0.42, ping: 38, type: 'PvE · Trade', created: '2024', desc: 'The gateway oasis. Calm roads and a bustling caravan market — ideal for new travellers.' },
  { id: 'samarkand', name: 'Samarkand', region: 'Central Steppe', status: 'busy', pop: 0.86, ping: 64, type: 'PvP · Trade', created: '2023', desc: 'The great crossroads. Expect queues at peak hours and fierce guild rivalry.' },
  { id: 'constantinople', name: 'Constantinople', region: 'Western Reach', status: 'full', pop: 1.0, ping: 112, type: 'PvP · Hardcore', created: '2022', desc: 'Oldest realm of the western kingdom. Character creation is currently closed.' },
  { id: 'kashgar', name: 'Kashgar', region: 'Tarim Basin', status: 'offline', pop: 0, ping: 0, type: 'PvE · Roleplay', created: '2025', desc: 'Scheduled maintenance in progress. The gates will reopen shortly.' },
  { id: 'merv', name: 'Merv', region: 'Southern Oasis', status: 'online', pop: 0.18, ping: 52, type: 'PvE · New realm', created: '2026', desc: 'A freshly opened realm. Bonus experience for the first caravans to arrive.' },
];

const STATUS_LABEL = { online: 'Online', busy: 'Busy', full: 'Full', offline: 'Offline' };
const popLabel = (p, s) => (s === 'offline' ? '—' : s === 'full' || p >= 0.98 ? 'Full' : p > 0.75 ? 'High' : p > 0.4 ? 'Medium' : 'Low');
const popColor = (p) => (p > 0.9 ? 'linear-gradient(90deg,#7a1e16,#d24b3a)' : p > 0.7 ? 'linear-gradient(90deg,#7a4a10,#e8a33c)' : 'linear-gradient(90deg,#1e5a44,#5fd1a6)');

export class ServerController {
  constructor({ audio, onConnect, onBack }) {
    this.audio = audio; this.onConnect = onConnect; this.onBack = onBack;
    this.list = $('#server-list'); this.detail = $('#server-detail'); this.msg = $('#server-message');
    this.connectBtn = $('#btn-server-select');
    this.servers = SERVERS.map((s) => ({ ...s }));
    this.selected = this.servers.find((s) => s.status === 'online')?.id;
    this.rows = new Map();
    this.connecting = false;
    this.connectBtn.addEventListener('click', () => this.connect());
    $('#btn-server-back').addEventListener('click', () => !this.connecting && this.onBack());
    this.list.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); this.move(e.key === 'ArrowDown' ? 1 : -1); }
      if (e.key === 'Enter') this.connect();
    });
  }

  enter() {
    this.render();
    this.msg.textContent = '';
    clearInterval(this.timer);
    this.timer = setInterval(() => this.fluctuate(), 3000);
    setTimeout(() => this.rows.get(this.selected)?.focus(), 400);
  }
  leave() { clearInterval(this.timer); }

  render() {
    this.list.replaceChildren();
    this.rows.clear();
    this.servers.forEach((s, i) => {
      const row = h('li', { class: 'server-row', role: 'option', tabindex: '0', style: { animationDelay: `${i * 70}ms` } });
      row.addEventListener('click', () => this.select(s.id));
      row.addEventListener('dblclick', () => { this.select(s.id); this.connect(); });
      this.rows.set(s.id, row);
      this.list.append(row);
      this.paintRow(s);
    });
    this.select(this.selected, { silent: true });
  }

  paintRow(s) {
    const row = this.rows.get(s.id);
    if (!row) return;
    const bars = s.status === 'offline' ? 0 : s.ping < 50 ? 4 : s.ping < 80 ? 3 : s.ping < 120 ? 2 : 1;
    const q = s.ping < 60 ? 'good' : s.ping < 100 ? 'mid' : 'bad';
    row.className = `server-row${s.id === this.selected ? ' selected' : ''}${s.status === 'full' || s.status === 'offline' ? ' unavailable' : ''}`;
    row.replaceChildren(
      h('div', { class: 'server-name' }, s.name, h('small', {}, s.region)),
      h('div', { class: `server-status status-${s.status}` }, h('span', { class: `dot ${s.status === 'online' ? '' : s.status}` }), STATUS_LABEL[s.status]),
      h('div', { class: 'pop' },
        h('div', { class: 'pop-bar' }, h('div', { class: 'pop-fill', style: { width: `${Math.round(s.pop * 100)}%`, background: popColor(s.pop) } })),
        h('span', { class: 'pop-label' }, popLabel(s.pop, s.status))),
      h('div', { class: 'pop' },
        h('div', { class: `ping ${q}` }, ...[1, 2, 3, 4].map((k) => h('i', { class: k <= bars ? 'on' : '' }))),
        h('span', { class: 'ping-ms' }, s.status === 'offline' ? '—' : `${s.ping}ms`)),
    );
  }

  select(id, { silent = false } = {}) {
    const s = this.servers.find((x) => x.id === id);
    if (!s) return;
    const changed = this.selected !== id;
    this.selected = id;
    this.rows.forEach((row, rid) => row.classList.toggle('selected', rid === id));
    if (changed && !silent) this.audio.play('server');
    this.msg.textContent = '';
    this.detail.replaceChildren(h('div', { class: 'sd-inner' },
      h('div', { class: 'sd-item' }, h('span', {}, 'Ruleset'), h('b', {}, s.type)),
      h('div', { class: 'sd-item' }, h('span', {}, 'Region'), h('b', {}, s.region)),
      h('div', { class: 'sd-item' }, h('span', {}, 'Opened'), h('b', {}, s.created)),
      h('div', { class: 'sd-desc' }, s.desc)));
    this.connectBtn.disabled = s.status === 'offline';
  }

  move(dir) {
    const i = this.servers.findIndex((s) => s.id === this.selected);
    const next = this.servers[(i + dir + this.servers.length) % this.servers.length];
    this.select(next.id);
    this.rows.get(next.id)?.focus();
  }

  fluctuate() {
    for (const s of this.servers) {
      if (s.status === 'offline') continue;
      if (s.status !== 'full') s.pop = clamp(s.pop + (Math.random() - 0.5) * 0.05, 0.05, 0.97);
      s.ping = clamp(Math.round(s.ping + (Math.random() - 0.5) * 10), 18, 180);
      this.paintRow(s);
    }
  }

  async connect() {
    if (this.connecting) return;
    const s = this.servers.find((x) => x.id === this.selected);
    if (!s) return;
    if (s.status === 'offline') { this.fail(`${s.name} is offline for maintenance.`); return; }
    if (s.status === 'full') { this.fail(`${s.name} is full. Please choose another server.`); return; }
    this.connecting = true;
    this.connectBtn.classList.add('loading');
    this.audio.play('serverSelect');
    try {
      if (s.status === 'busy') {
        for (let pos = 3; pos >= 1; pos--) { this.msg.className = 'form-message warn'; this.msg.textContent = `Server busy — queue position ${pos}…`; await sleep(700); }
      }
      this.msg.className = 'form-message ok';
      this.msg.textContent = `Connecting to ${s.name}…`;
      await sleep(900);
      this.msg.textContent = '';
      await this.onConnect(s);
    } finally {
      this.connecting = false;
      this.connectBtn.classList.remove('loading');
    }
  }

  fail(text) {
    this.msg.className = 'form-message';
    this.msg.textContent = text;
    this.audio.play('error');
    const row = this.rows.get(this.selected);
    row?.animate([{ transform: 'translateX(-6px)' }, { transform: 'translateX(5px)' }, { transform: 'none' }], { duration: 300 });
  }
}
