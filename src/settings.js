// Settings model (localStorage) + settings modal UI with live preview.
import { $, $$, h, store, Emitter } from './utils.js';
import { QUALITY } from './lighting.js';

const KEY = 'jc.settings.v1';
export const DEFAULTS = Object.freeze({
  quality: 'high',
  displayMode: 'windowed',
  resolution: 'native',
  master: 0.8, music: 0.6, sfx: 0.8,
  musicMuted: false, sfxMuted: false,
  mouseSensitivity: 1.0,
});
const RESOLUTIONS = [['native', 'Native'], ['1920x1080', '1920 × 1080'], ['1600x900', '1600 × 900'], ['1280x720', '1280 × 720']];

export class Settings extends Emitter {
  constructor() {
    super();
    const saved = store.get(KEY, {});
    this.values = { ...DEFAULTS, ...(saved && typeof saved === 'object' ? saved : {}) };
    if (!QUALITY[this.values.quality]) this.values.quality = DEFAULTS.quality;
    this.values.displayMode = 'windowed'; // fullscreen needs a user gesture; never restore it automatically
  }
  get(k) { return this.values[k]; }
  /** Set + broadcast (used for live preview). */
  set(k, v) { this.values[k] = v; this.emit('change', k, v, this.values); }
  setAll(obj) { for (const [k, v] of Object.entries(obj)) this.set(k, v); }
  save() { const { displayMode, ...rest } = this.values; store.set(KEY, rest); }
}

/** Fullscreen helpers (with vendor fallback). */
export const fullscreen = {
  get active() { return !!(document.fullscreenElement || document.webkitFullscreenElement); },
  async enter() {
    const el = document.documentElement;
    try { await (el.requestFullscreen?.() || el.webkitRequestFullscreen?.()); return true; } catch { return false; }
  },
  async exit() {
    try { if (this.active) await (document.exitFullscreen?.() || document.webkitExitFullscreen?.()); } catch { /* ignore */ }
  },
};

export class SettingsPanel {
  constructor(settings, audio) {
    this.settings = settings; this.audio = audio;
    this.modal = $('#modal-settings');
    this.body = $('#settings-body');
    this.tab = 'graphics';
    this.snapshot = null;
    $$('#settings-tabs .tab').forEach((t) => t.addEventListener('click', () => { this.tab = t.dataset.tab; this.render(); }));
    $('#settings-cancel').addEventListener('click', () => this.close(false));
    $('#settings-save').addEventListener('click', () => this.close(true));
    $('#settings-defaults').addEventListener('click', () => {
      const { displayMode, ...d } = DEFAULTS;
      this.settings.setAll(d); this.render();
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && this.isOpen) { e.preventDefault(); this.close(false); } });
    document.addEventListener('fullscreenchange', () => {
      this.settings.set('displayMode', fullscreen.active ? 'fullscreen' : 'windowed');
      if (this.isOpen && this.tab === 'display') this.render();
    });
  }

  get isOpen() { return this.modal.classList.contains('open'); }

  open(tab) {
    this.snapshot = { ...this.settings.values };
    if (tab) this.tab = tab;
    this.render();
    this.modal.classList.add('open');
    this.audio.play('panel');
  }

  close(apply) {
    if (!this.isOpen) return;
    if (apply) { this.settings.save(); this.audio.play('confirm'); }
    else {
      const { displayMode, ...prev } = this.snapshot; // display mode is applied instantly by the browser
      this.settings.setAll(prev);
      this.audio.play('back');
    }
    this.modal.classList.remove('open');
  }

  render() {
    $$('#settings-tabs .tab').forEach((t) => t.classList.toggle('active', t.dataset.tab === this.tab));
    const v = this.settings.values;
    const rows = [];
    if (this.tab === 'graphics') {
      rows.push(this.segRow('Quality preset', 'quality', Object.entries(QUALITY).map(([k, q]) => [k, q.label])));
      const q = QUALITY[v.quality];
      rows.push(h('div', { class: 'setting-row' }, h('span', { class: 'label' }, 'Shadows'), h('span', {}, q.shadows ? `On · ${q.shadowSize}px` : 'Off'), h('span')));
      rows.push(h('div', { class: 'setting-row' }, h('span', { class: 'label' }, 'Bloom & glow'), h('span', {}, q.bloom ? 'On' : 'Off'), h('span')));
      rows.push(h('div', { class: 'setting-row' }, h('span', { class: 'label' }, 'Particles'), h('span', {}, `${Math.round(q.particles * 100)}%`), h('span')));
      rows.push(h('div', { class: 'setting-row' }, h('span', { class: 'label' }, 'Render scale'), h('span', {}, `up to ${q.pixelRatio}×`), h('span')));
    } else if (this.tab === 'display') {
      const seg = this.segRow('Display mode', 'displayMode', [['windowed', 'Windowed'], ['fullscreen', 'Fullscreen']], async (val) => {
        if (val === 'fullscreen') { if (!(await fullscreen.enter())) this.settings.set('displayMode', 'windowed'); }
        else await fullscreen.exit();
        this.render();
      });
      rows.push(seg);
      rows.push(this.segRow('Resolution', 'resolution', RESOLUTIONS));
      rows.push(h('div', { class: 'setting-row' }, h('span', { class: 'label' }, 'Shortcut'), h('span', {}, 'Alt + Enter toggles fullscreen'), h('span')));
    } else if (this.tab === 'audio') {
      rows.push(this.sliderRow('Master volume', 'master', 0, 1, 0.01, (x) => `${Math.round(x * 100)}`));
      rows.push(this.sliderRow('Music volume', 'music', 0, 1, 0.01, (x) => `${Math.round(x * 100)}`));
      rows.push(this.sliderRow('Effects volume', 'sfx', 0, 1, 0.01, (x) => `${Math.round(x * 100)}`));
      rows.push(this.checkRow('Mute music', 'musicMuted'));
      rows.push(this.checkRow('Mute effects', 'sfxMuted'));
    } else {
      rows.push(this.sliderRow('Mouse sensitivity', 'mouseSensitivity', 0.2, 2, 0.05, (x) => x.toFixed(2)));
      for (const [k, d] of [['Drag', 'Rotate character'], ['Wheel', 'Zoom character view'], ['↑ / ↓', 'Switch character'], ['Enter', 'Confirm / start'], ['Esc', 'Close window / back']]) {
        rows.push(h('div', { class: 'setting-row' }, h('span', { class: 'label' }, k), h('span', {}, d), h('span')));
      }
    }
    this.body.replaceChildren(...rows);
  }

  segRow(label, key, options, onPick) {
    const seg = h('div', { class: 'segmented' });
    for (const [val, text] of options) {
      const b = h('button', { type: 'button', class: this.settings.get(key) === val ? 'active' : '' }, text);
      b.addEventListener('click', async () => {
        this.settings.set(key, val);
        if (onPick) await onPick(val); else this.render();
      });
      seg.append(b);
    }
    return h('div', { class: 'setting-row' }, h('span', { class: 'label' }, label), seg, h('span'));
  }

  sliderRow(label, key, min, max, step, fmt) {
    const val = this.settings.get(key);
    const out = h('span', { class: 'value' }, fmt(val));
    const input = h('input', { type: 'range', min, max, step, value: val });
    const paint = (x) => input.style.setProperty('--p', `${((x - min) / (max - min)) * 100}%`);
    paint(val);
    input.addEventListener('input', () => {
      const x = parseFloat(input.value);
      this.settings.set(key, x); out.textContent = fmt(x); paint(x);
    });
    input.addEventListener('change', () => key !== 'mouseSensitivity' && this.audio.play('click'));
    return h('div', { class: 'setting-row' }, h('span', { class: 'label' }, label), input, out);
  }

  checkRow(label, key) {
    const input = h('input', { type: 'checkbox' });
    input.checked = !!this.settings.get(key);
    input.addEventListener('change', () => this.settings.set(key, input.checked));
    return h('div', { class: 'setting-row' }, h('span', { class: 'label' }, label),
      h('label', { class: 'checkbox' }, input, h('span', { class: 'box' }), h('span', {}, 'Muted')), h('span'));
  }
}
