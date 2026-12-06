// Library of the environment models in public/assets/environment/: CC0 kits
// (Kenney, KayKit, Poly Haven) converted by tools/blender/process_models.py and
// the project's own Blender architecture (tools/blender/architecture.py).
//
// Every GLB carries "<id>_lod0" and "<id>_lod1". Surfaces named after a PBR
// class (stone, plaster, roof, ...) are replaced by shared world-space
// triplanar Poly Haven materials tinted by the model's vertex colours; Poly
// Haven photogrammetry props keep their own textures.
//
// Placement is instanced: one InstancedMesh per (model, part, LOD). Every
// half second the instances are re-sorted by distance to the player into the
// LOD0 or LOD1 mesh (or dropped beyond the far range), so repeats cost one draw
// call per part however many there are.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { triplanar } from './pbr.js';

const BASE = new URL('assets/environment/', document.baseURI).href;

// PBR class -> Poly Haven set + shading
const CLASS = {
  stone: { set: 'castle', tile: 3 },
  block: { set: 'sandstone' },
  plaster: { set: 'plaster' },
  adobe: { set: 'adobe' },
  wood: { set: 'planks' },
  paint: { set: 'planks' },
  darkwood: { set: 'darkplanks' },
  roof: { set: 'rooftiles', roughness: 0.9 },
  tile: { set: 'rooftiles', roughness: 0.85 },
  slate: { set: 'slate', roughness: 0.8 },
  paving: { set: 'paving' },
  metal: { metalness: 0.85, roughness: 0.45 },
  gold: { metalness: 1, roughness: 0.32 },
  cloth: { roughness: 0.95 },
  foliage: { roughness: 0.9 },
  water: { metalness: 0.2, roughness: 0.06 },
};

/** Load the manifest and every model in it. Resolves to null if the manifest is missing. */
export async function loadModelLibrary({ pbr = null, anisotropy = 4, onProgress = () => {} } = {}) {
  let manifest;
  try {
    const r = await fetch(BASE + 'manifest.json');
    if (!r.ok) return null;
    manifest = await r.json();
  } catch { return null; }
  const loader = new GLTFLoader();
  const mats = new Map();
  const classMat = (name) => {
    if (mats.has(name)) return mats.get(name);
    const c = CLASS[name] || {};
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: c.roughness ?? 0.88, metalness: c.metalness ?? 0, name: 'lib-' + name });
    if (name === 'water') m.envMapIntensity = 1.6;
    if (pbr && c.set && pbr.sets[c.set]) triplanar(m, pbr.sets[c.set], { tile: c.tile, roughness: c.roughness ?? 1, normalize: true });
    mats.set(name, m);
    return m;
  };
  const entries = Object.values(manifest.models).filter((e) => e.runtime !== false);
  const models = new Map();
  let done = 0;
  await Promise.all(entries.map(async (e) => {
    try {
      const gltf = await loader.loadAsync(BASE + e.file);
      const lods = [[], []];
      gltf.scene.updateMatrixWorld(true);
      gltf.scene.traverse((o) => {
        if (!o.isMesh) return;
        let n = o;
        while (n && !/_lod[01]$/.test(n.name)) n = n.parent;
        const lod = n && n.name.endsWith('_lod1') ? 1 : 0;
        const g = o.geometry.clone();
        g.applyMatrix4(o.matrixWorld);
        let mat = o.material;
        if (CLASS[mat.name]) mat = classMat(mat.name);
        else if (mat.map) { mat.map.anisotropy = anisotropy; if (mat.normalMap) mat.normalMap.anisotropy = anisotropy; }
        if (!g.attributes.normal) g.computeVertexNormals();
        lods[lod].push({ geometry: g, material: mat });
      });
      if (!lods[1].length) lods[1] = lods[0];
      models.set(e.id, { ...e, lods });
    } catch (err) {
      console.warn('[models] failed to load', e.file, err?.message || err);
    }
    onProgress(++done / entries.length);
  }));
  return new ModelLibrary(models, manifest);
}

export class ModelLibrary {
  constructor(models, manifest) {
    this.models = models;
    this.manifest = manifest;
    this.instances = new Map(); // id -> [{ m: Matrix4, x, z, r }]
    this.group = new THREE.Group(); this.group.name = 'model-library';
    this.meshes = [];
    this._t = 0;
  }

  has(id) { return this.models.has(id); }
  info(id) { return this.models.get(id); }

  /** Footprint (half extents) of a model at `scale`. */
  half(id, scale = 1) { const s = this.models.get(id).size; return [s[0] / 2 * scale, s[2] / 2 * scale]; }

  /**
   * Add one instance. `y` is the world height of the model origin. Returns the
   * colliders in world space ([x, z, hx, hz, yaw]) so the caller can register them.
   */
  add(id, x, y, z, yaw = 0, scale = 1) {
    const e = this.models.get(id);
    if (!e) return null;
    const m = new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), new THREE.Vector3(scale, scale, scale));
    if (!this.instances.has(id)) this.instances.set(id, []);
    const r = Math.hypot(e.size[0], e.size[2], e.size[1]) * 0.5 * scale;
    this.instances.get(id).push({ m, x, z, r });
    const c = Math.cos(yaw), s = Math.sin(yaw);
    const list = e.colliders?.length ? e.colliders : [[0, 0, e.size[0] / 2, e.size[2] / 2, 0]];
    return list.map(([cx, cz, hx, hz, cy]) => [x + (cx * c + cz * s) * scale, z + (-cx * s + cz * c) * scale, hx * scale, hz * scale, yaw + cy]);
  }

  /** Build the instanced meshes once every instance is placed. */
  build() {
    for (const [id, list] of this.instances) {
      const e = this.models.get(id);
      const big = e.category !== 'props' || e.size[1] > 3;
      const rec = { id, list, near: [], far: [], lod0: [], lod1: [], far0: big ? 700 : 260, lodDist: Math.max(70, e.size[1] * 4 + Math.max(e.size[0], e.size[2]) * 2) };
      for (const L of [0, 1]) {
        for (const part of e.lods[L]) {
          const im = new THREE.InstancedMesh(part.geometry, part.material, list.length);
          im.castShadow = L === 0 || big;
          im.receiveShadow = true;
          im.count = 0;
          im.name = `${id}:lod${L}`;
          im.userData.noBatch = true;
          rec[L ? 'lod1' : 'lod0'].push(im);
          this.group.add(im);
        }
      }
      this.meshes.push(rec);
    }
  }

  /** Re-sort instances into LOD0 / LOD1 around the player. */
  update(p, dt = 1, force = false) {
    if (!force && (this._t -= dt) > 0) return;
    this._t = 0.5;
    for (const rec of this.meshes) {
      let n0 = 0, n1 = 0;
      for (const it of rec.list) {
        const d = Math.hypot(it.x - p.x, it.z - p.z) - it.r;
        if (d > rec.far0) continue;
        if (d < rec.lodDist) { for (const im of rec.lod0) im.setMatrixAt(n0, it.m); n0++; }
        else { for (const im of rec.lod1) im.setMatrixAt(n1, it.m); n1++; }
      }
      for (const [arr, n] of [[rec.lod0, n0], [rec.lod1, n1]]) for (const im of arr) {
        if (im.count === 0 && n === 0) continue;
        im.count = n;
        im.instanceMatrix.needsUpdate = true;
        if (n) im.computeBoundingSphere();
        im.visible = n > 0;
      }
    }
  }

  stats() {
    let draws = 0, inst = 0, tris = 0;
    for (const rec of this.meshes) for (const im of [...rec.lod0, ...rec.lod1]) if (im.visible && im.count) {
      draws++; inst += im.count;
      tris += im.count * (im.geometry.index ? im.geometry.index.count : im.geometry.attributes.position.count) / 3;
    }
    return { draws, inst, tris: Math.round(tris), models: this.meshes.length };
  }
}
