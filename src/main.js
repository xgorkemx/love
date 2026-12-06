// Entry point.
import { Game } from './game.js';

function fatal(message) {
  const el = document.createElement('div');
  el.style.cssText = 'position:fixed;inset:0;display:grid;place-items:center;background:#0b0806;color:#eadcbc;font:18px Georgia,serif;text-align:center;padding:24px;z-index:99';
  el.innerHTML = `<div><div style="font-size:24px;letter-spacing:.2em;color:#e8c36a;margin-bottom:12px">CLIENT ERROR</div>${message}</div>`;
  document.body.append(el);
}

function hasWebGL() {
  try {
    const c = document.createElement('canvas');
    return !!(c.getContext('webgl2') || c.getContext('webgl'));
  } catch { return false; }
}

if (!hasWebGL()) {
  fatal('Your browser or graphics driver does not support WebGL.<br>Please enable hardware acceleration and try again.');
} else {
  const game = new Game();
  window.__game = game; // handy for debugging in the console
  game.boot().catch((err) => {
    console.error(err);
    fatal('The client failed to start. See the browser console for details.');
  });
}
