// Rendering engine: renderer, post-processing, render loop and environment switching.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';

// Replaces NaN/Inf pixels before bloom: a single invalid pixel (driver precision
// edge cases) would otherwise be blurred by the bloom mips across the whole screen.
const SanitizeShader = {
  uniforms: { tDiffuse: { value: null } },
  vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv;
    bool bad(float v) { return !(v == v) || abs(v) > 6.0e4; }
    void main() {
      vec4 c = texture2D(tDiffuse, vUv);
      if (bad(c.r) || bad(c.g) || bad(c.b) || bad(c.a)) {
        // borrow a valid neighbour so the hole is invisible
        vec2 px = vec2(dFdx(vUv.x), dFdy(vUv.y));
        vec4 n = texture2D(tDiffuse, vUv + vec2(px.x, 0.0));
        c = (bad(n.r) || bad(n.g) || bad(n.b)) ? vec4(0.0, 0.0, 0.0, 1.0) : n;
      }
      gl_FragColor = c;
    }`,
};
import { CameraRig } from './camera.js';
import { QUALITY, applyLightQuality } from './lighting.js';
import { setMaxAnisotropy } from './textures.js';
import { setParticleDensity } from './particles.js';

export class Engine {
  constructor(canvas) {
    this.canvas = canvas;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance', stencil: false });
    this.renderer.info.autoReset = false; // reset once per frame so multi-pass stats add up
    const r = this.renderer;
    r.outputColorSpace = THREE.SRGBColorSpace;
    r.toneMapping = THREE.ACESFilmicToneMapping;
    r.toneMappingExposure = 1.0;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFShadowMap;
    setMaxAnisotropy(Math.min(8, r.capabilities.getMaxAnisotropy()));

    this.camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 1500);
    this.rig = new CameraRig(this.camera);
    this.pmrem = new THREE.PMREMGenerator(r);

    this.env = null;             // active environment
    this.running = false;        // render loop only runs while a 3D screen is visible
    this.quality = QUALITY.high;
    this.resolution = 'native';
    this.time = 0;
    this._last = 0;
    this._raf = 0;
    this.updaters = new Set();   // extra per-frame callbacks (characters, UI sync)

    this.composer = new EffectComposer(r);
    this.renderPass = new RenderPass(new THREE.Scene(), this.camera);
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.32, 0.5, 0.9);
    this.composer.addPass(this.renderPass);
    this.composer.addPass(new ShaderPass(SanitizeShader));
    this.composer.addPass(this.bloom);
    this.composer.addPass(new OutputPass());

    this._onResize = () => this.resize();
    window.addEventListener('resize', this._onResize);
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) cancelAnimationFrame(this._raf);
      else if (this.running) this._loop();
    });
    canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.stop(); });
    canvas.addEventListener('webglcontextrestored', () => this.start());
    this.resize();
  }

  /** Swap the visible environment (envs are cached by the caller and reused). */
  setEnvironment(env) {
    if (this.env === env) return;
    this.env?.onHide?.();
    this.env = env;
    this.renderPass.scene = env.scene;
    applyLightQuality(env.scene, this.quality);
    this._applyParticleDensity(env.scene);
    env.onShow?.();
  }

  /** Compile shaders + upload textures ahead of time so the first frame does not hitch. */
  async precompile(env) {
    applyLightQuality(env.scene, this.quality);
    if (this.renderer.compileAsync) await this.renderer.compileAsync(env.scene, this.camera);
    else this.renderer.compile(env.scene, this.camera);
  }

  setQuality(key) {
    this.quality = QUALITY[key] || QUALITY.high;
    this.renderer.shadowMap.enabled = this.quality.shadows;
    if (this.env) { applyLightQuality(this.env.scene, this.quality); this._applyParticleDensity(this.env.scene); }
    this.renderer.shadowMap.needsUpdate = true;
    this.resize();
  }

  setResolution(res) { this.resolution = res || 'native'; this.resize(); }

  _applyParticleDensity(scene) {
    scene.traverse((o) => {
      if (o.isPoints && o.userData.baseCount) setParticleDensity(o, this.quality.particles);
      if (o.isInstancedMesh && o.userData.baseCount) o.count = Math.max(1, Math.floor(o.userData.baseCount * this.quality.particles));
    });
  }

  resize() {
    const w = window.innerWidth, h = window.innerHeight;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    let pr, rw = w, rh = h;
    if (this.resolution !== 'native') {
      const [, ry] = this.resolution.split('x').map(Number);
      rh = Math.min(ry, h * 2); rw = Math.round(rh * (w / h));
      pr = 1;
    } else {
      pr = Math.min(window.devicePixelRatio || 1, this.quality.pixelRatio);
    }
    this.renderer.setPixelRatio(pr);
    this.renderer.setSize(rw, rh, false);
    this.composer.setPixelRatio(pr);
    this.composer.setSize(rw, rh);
    this.pixelRatio = pr * (rh / h);
  }

  start() {
    if (this.running) return;
    this.running = true;
    this._last = performance.now();
    this._loop();
  }

  stop() { this.running = false; cancelAnimationFrame(this._raf); }

  _loop = () => {
    if (!this.running || document.hidden) return;
    this._raf = requestAnimationFrame(this._loop);
    const now = performance.now();
    const dt = Math.min(0.05, (now - this._last) / 1000);
    this._last = now;
    this.time += dt;
    this.frame(dt);
  };

  frame(dt) {
    const t = this.time;
    if (!this.env) return;
    this.env.update?.(dt, t);
    this.updaters.forEach((fn) => fn(dt, t));
    const pr = this.pixelRatio || 1;
    this.env.scene.traverseVisible((o) => { if (o.userData.update) o.userData.update(t, pr, dt); });
    (this.controller || this.rig).update(dt);
    this.renderer.info.reset();
    if (this.quality.bloom) this.composer.render(dt);
    else this.renderer.render(this.env.scene, this.camera);
  }
}

/** Dispose geometries, materials and (non-shared) textures under an object. */
export function disposeObject(root) {
  root.traverse((o) => {
    o.geometry?.dispose();
    const mats = Array.isArray(o.material) ? o.material : o.material ? [o.material] : [];
    for (const m of mats) {
      for (const v of Object.values(m)) if (v?.isTexture && !v.userData?.shared) v.dispose();
      if (m.uniforms) for (const u of Object.values(m.uniforms)) if (u.value?.isTexture && !u.value.userData?.shared) u.value.dispose();
      m.dispose();
    }
  });
  root.removeFromParent();
}
