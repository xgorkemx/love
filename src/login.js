// Main-menu login: validation, simulated gateway authentication, remember-me.
// Passwords are only ever hashed in memory; they are never logged, stored or displayed.
import { $, sleep, store } from './utils.js';

// Mock account table: SHA-256("jc-gateway:<user>:<password>")
const ACCOUNTS = {
  demo: '186df21a8163b3c3cfcc59d7772bd3023c26766e274689fbc3c544c9a9f5cc3a',
  merchant: 'b5e0fca00f864fe716a4e80f4a9faa9be12d05daea90a2a2cedda056eb1d6a65',
};
const REMEMBER_KEY = 'jc.remember';
const MAX_ATTEMPTS = 5, LOCK_MS = 30000;

export class LoginController {
  constructor({ audio, onSuccess }) {
    this.audio = audio; this.onSuccess = onSuccess;
    this.form = $('#login-form');
    this.user = $('#login-user'); this.pass = $('#login-pass'); this.remember = $('#login-remember');
    this.msg = $('#login-message'); this.submit = $('#login-submit');
    this.attempts = 0; this.lockedUntil = 0; this.pending = false;

    const saved = store.get(REMEMBER_KEY, null);
    if (saved?.user) { this.user.value = saved.user; this.remember.checked = true; }

    this.form.addEventListener('submit', (e) => { e.preventDefault(); this.attempt(); });
    for (const el of [this.user, this.pass]) {
      el.addEventListener('input', () => { el.classList.remove('invalid'); this.setMessage(''); });
      el.addEventListener('keydown', () => this.audio.play('type'));
    }
    this.gateway = $('#gateway-status');
    this._pingTimer = setInterval(() => this.updateGateway(), 2500);
    this.updateGateway();
  }

  focus() { (this.user.value ? this.pass : this.user).focus(); }

  updateGateway() {
    const ping = 24 + Math.round(Math.random() * 30);
    this.gateway.querySelector('.gw-ping').textContent = `${ping} ms`;
  }

  setMessage(text, kind = '') {
    this.msg.textContent = text;
    this.msg.className = `form-message ${kind}`;
  }

  setLoading(on) {
    this.pending = on;
    this.submit.classList.toggle('loading', on);
    this.submit.querySelector('.btn-label').textContent = on ? 'Connecting…' : 'Login';
    this.user.disabled = on; this.pass.disabled = on;
  }

  async attempt() {
    if (this.pending) return;
    const username = this.user.value.trim();
    const password = this.pass.value;
    // ---- client-side validation
    let bad = null;
    if (!username) bad = this.user;
    if (!password) bad = bad || this.pass;
    if (bad) {
      [this.user, this.pass].forEach((el) => el.classList.toggle('invalid', !el.value.trim()));
      this.setMessage(!username && !password ? 'Please enter your account ID and password.' : !username ? 'Please enter your account ID.' : 'Please enter your password.');
      this.audio.play('error');
      bad.focus();
      return;
    }
    if (Date.now() < this.lockedUntil) {
      const s = Math.ceil((this.lockedUntil - Date.now()) / 1000);
      this.setMessage(`Too many failed attempts. Try again in ${s}s.`, 'warn');
      this.audio.play('error');
      return;
    }

    this.setLoading(true);
    this.setMessage('Contacting gateway server…', 'ok');
    // ---- simulated network round-trip
    const [hash] = await Promise.all([hashCredentials(username.toLowerCase(), password), sleep(900 + Math.random() * 600)]);
    this.setMessage('Verifying credentials…', 'ok');
    await sleep(450);
    const ok = ACCOUNTS[username.toLowerCase()] === hash;
    this.pass.value = ''; // never keep the password around
    this.setLoading(false);

    if (!ok) {
      this.attempts++;
      if (this.attempts >= MAX_ATTEMPTS) { this.lockedUntil = Date.now() + LOCK_MS; this.attempts = 0; }
      this.setMessage(this.lockedUntil > Date.now() ? 'Too many failed attempts. Login locked for 30 seconds.' : 'Invalid account ID or password.');
      this.pass.classList.add('invalid');
      this.audio.play('error');
      this.pass.focus();
      return;
    }
    this.attempts = 0;
    if (this.remember.checked) store.set(REMEMBER_KEY, { user: username });
    else store.remove(REMEMBER_KEY);
    this.setMessage('Authentication successful.', 'ok');
    this.audio.play('login');
    await sleep(500);
    this.setMessage('');
    this.onSuccess({ username: username.toLowerCase(), display: username });
  }
}

async function hashCredentials(user, password) {
  const text = `jc-gateway:${user}:${password}`;
  try {
    if (crypto?.subtle) {
      const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
      return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
    }
  } catch { /* insecure context → fallback */ }
  return sha256(text);
}

/** Minimal SHA-256 fallback for non-secure contexts (e.g. LAN http). */
function sha256(ascii) {
  const rr = (v, n) => (v >>> n) | (v << (32 - n));
  const K = [], H = [];
  let p = 0;
  for (let c = 2; p < 64; c++) {
    let prime = true;
    for (let d = 2; d * d <= c; d++) if (c % d === 0) { prime = false; break; }
    if (!prime) continue;
    if (p < 8) H[p] = (Math.pow(c, 1 / 2) * 2 ** 32) | 0;
    K[p++] = (Math.pow(c, 1 / 3) * 2 ** 32) | 0;
  }
  const bytes = [...new TextEncoder().encode(ascii)];
  const bitLen = bytes.length * 8;
  bytes.push(0x80);
  while (bytes.length % 64 !== 56) bytes.push(0);
  for (let i = 7; i >= 0; i--) bytes.push(i > 3 ? 0 : (bitLen >>> (i * 8)) & 255);
  for (let i = 0; i < bytes.length; i += 64) {
    const w = [];
    for (let j = 0; j < 16; j++) w[j] = (bytes[i + j * 4] << 24) | (bytes[i + j * 4 + 1] << 16) | (bytes[i + j * 4 + 2] << 8) | bytes[i + j * 4 + 3];
    for (let j = 16; j < 64; j++) {
      const s0 = rr(w[j - 15], 7) ^ rr(w[j - 15], 18) ^ (w[j - 15] >>> 3);
      const s1 = rr(w[j - 2], 17) ^ rr(w[j - 2], 19) ^ (w[j - 2] >>> 10);
      w[j] = (w[j - 16] + s0 + w[j - 7] + s1) | 0;
    }
    let [a, b, c, d, e, f, g, hh] = H;
    for (let j = 0; j < 64; j++) {
      const t1 = (hh + (rr(e, 6) ^ rr(e, 11) ^ rr(e, 25)) + ((e & f) ^ (~e & g)) + K[j] + w[j]) | 0;
      const t2 = ((rr(a, 2) ^ rr(a, 13) ^ rr(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      hh = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
    }
    H[0] = (H[0] + a) | 0; H[1] = (H[1] + b) | 0; H[2] = (H[2] + c) | 0; H[3] = (H[3] + d) | 0;
    H[4] = (H[4] + e) | 0; H[5] = (H[5] + f) | 0; H[6] = (H[6] + g) | 0; H[7] = (H[7] + hh) | 0;
  }
  return H.map((x) => (x >>> 0).toString(16).padStart(8, '0')).join('');
}
