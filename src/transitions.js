// Screen switching, fade-to-black transitions, toasts and modal dialogs.
import { $, $$, h, sleep } from './utils.js';

export class Transitions {
  constructor() {
    this.fadeEl = $('#fade');
    this.current = null;
    this.busy = false;
  }

  show(id) {
    this.current = id;
    $$('.screen').forEach((s) => s.classList.toggle('active', s.id === id));
  }

  async fadeOut(ms = 650) { this.fadeEl.style.transitionDuration = `${ms}ms`; this.fadeEl.classList.add('on'); await sleep(ms); }
  async fadeIn(ms = 650) { this.fadeEl.style.transitionDuration = `${ms}ms`; this.fadeEl.classList.remove('on'); await sleep(ms); }

  /** Run fn while the screen is black; guards against double navigation. */
  async through(fn, { out = 600, inn = 700 } = {}) {
    if (this.busy) return false;
    this.busy = true;
    try {
      await this.fadeOut(out);
      await fn();
      await this.fadeIn(inn);
    } finally { this.busy = false; }
    return true;
  }
}

// ---------------------------------------------------------------- toast
let toastTimer = 0;
export function toast(msg, ms = 2600) {
  const el = $('#toast');
  el.textContent = msg;
  el.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove('show'), ms);
}

// ---------------------------------------------------------------- dialog
/**
 * Modal dialog. buttons: [{label, value, primary, disabled?}] ; input: {label, placeholder, match}
 * Resolves with the clicked button value (or null on Esc).
 */
export function dialog({ title, body, buttons = [{ label: 'OK', value: true, primary: true }], input = null, audio = null }) {
  const modal = $('#modal-dialog');
  $('#dialog-title').textContent = title;
  const bodyEl = $('#dialog-body');
  bodyEl.replaceChildren(typeof body === 'string' ? h('div', {}, body) : body);
  let inputEl = null;
  if (input) {
    inputEl = h('input', { type: 'text', placeholder: input.placeholder || '', maxlength: 24, spellcheck: 'false', autocomplete: 'off' });
    bodyEl.append(h('label', { class: 'field' }, h('span', { class: 'field-label' }, input.label || ''), inputEl));
  }
  const actions = $('#dialog-actions');
  actions.replaceChildren();
  audio?.play('panel');
  return new Promise((resolve) => {
    const close = (v) => {
      modal.classList.remove('open');
      document.removeEventListener('keydown', onKey, true);
      resolve(v);
    };
    const btnEls = buttons.map((b) => {
      const el = h('button', { class: `btn${b.primary ? ' btn-primary' : ''}`, type: 'button', 'data-sfx': b.sfx || (b.primary ? 'confirm' : 'click') }, h('span', { class: 'btn-label' }, b.label));
      el.addEventListener('click', () => close(b.value));
      if (b.requiresInput && input) el.disabled = true;
      el._b = b;
      actions.append(el);
      return el;
    });
    if (inputEl) {
      inputEl.addEventListener('input', () => {
        const ok = input.match ? inputEl.value === input.match : inputEl.value.length > 0;
        btnEls.forEach((el) => { if (el._b.requiresInput) el.disabled = !ok; });
      });
    }
    const onKey = (e) => {
      if (e.key === 'Escape') { e.stopPropagation(); audio?.play('back'); close(null); }
      if (e.key === 'Enter') {
        const prim = btnEls.find((el) => el._b.primary && !el.disabled);
        if (prim) { e.preventDefault(); e.stopPropagation(); prim.click(); }
      }
    };
    document.addEventListener('keydown', onKey, true);
    modal.classList.add('open');
    setTimeout(() => (inputEl || btnEls.find((b) => b._b.primary) || btnEls[0])?.focus(), 60);
  });
}

/** Global hover/click sounds for every interactive control (delegated). */
export function bindUISounds(audio) {
  const sel = '.btn, .chip, .tab, .server-row, .char-slot, .archetype, .swatch, .step-btn, .segmented button, .checkbox';
  document.addEventListener('mouseover', (e) => {
    const el = e.target.closest(sel);
    if (!el || el.disabled || (e.relatedTarget && el.contains(e.relatedTarget))) return;
    audio.play('hover');
  });
  document.addEventListener('click', (e) => {
    const el = e.target.closest(sel);
    if (!el || el.disabled) return;
    const sfx = el.dataset.sfx;
    if (sfx === 'none' || sfx === 'confirm') { if (sfx === 'confirm' && el.type !== 'submit') audio.play('confirm'); return; }
    audio.play(sfx || 'click');
    el.classList.add('pressed'); setTimeout(() => el.classList.remove('pressed'), 120);
  });
}
