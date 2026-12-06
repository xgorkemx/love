// Static batching: merges every non-animated mesh of a subtree into one mesh per
// (material, spatial cell). Thousands of city meshes become a few dozen draw calls
// while frustum culling still works per cell.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export function batchStatic(root, { cell = 96 } = {}) {
  root.updateMatrixWorld(true);
  const buckets = new Map(), victims = [];
  const visit = (o) => {
    if (o.userData.update || o.isLight || o.userData.noBatch || o.isPoints || o.isSprite || o.isInstancedMesh || o.isSkinnedMesh) return;
    if (o.isMesh && !Array.isArray(o.material) && o.geometry.attributes.position) {
      const g = o.geometry;
      if (!g.boundingSphere) g.computeBoundingSphere();
      const c = g.boundingSphere.center.clone().applyMatrix4(o.matrixWorld);
      const key = `${o.material.uuid}|${Math.floor(c.x / cell)},${Math.floor(c.z / cell)}`;
      if (!buckets.has(key)) buckets.set(key, { mat: o.material, list: [], cast: false, recv: false });
      const b = buckets.get(key);
      b.list.push(o); b.cast ||= o.castShadow; b.recv ||= o.receiveShadow;
      victims.push(o);
    }
    for (const ch of [...o.children]) visit(ch);
  };
  visit(root);
  const out = new THREE.Group(); out.name = 'batched';
  for (const b of buckets.values()) {
    const geos = b.list.map((o) => normalise(o.geometry, o.matrixWorld, !!b.mat.vertexColors));
    const merged = geos.length === 1 ? geos[0] : mergeGeometries(geos, false);
    geos.forEach((g) => { if (g !== merged) g.dispose(); });
    if (!merged) continue;
    merged.computeBoundingSphere();
    const m = new THREE.Mesh(merged, b.mat);
    m.castShadow = b.cast; m.receiveShadow = b.recv;
    out.add(m);
  }
  for (const v of victims) v.removeFromParent();
  return out;
}

function normalise(src, matrix, colors) {
  let g = src.index ? src.toNonIndexed() : src.clone();
  if (g === src) g = src.clone();
  const keep = ['position', 'normal', 'uv'].concat(colors ? ['color'] : []);
  for (const name of Object.keys(g.attributes)) if (!keep.includes(name)) g.deleteAttribute(name);
  const n = g.attributes.position.count;
  if (!g.attributes.normal) g.computeVertexNormals();
  if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  if (colors && !g.attributes.color) g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
  for (const name of keep) {
    const a = g.attributes[name];
    if (a && (a.isInterleavedBufferAttribute || !(a.array instanceof Float32Array))) {
      const arr = new Float32Array(a.count * a.itemSize);
      for (let i = 0; i < a.count; i++) for (let k = 0; k < a.itemSize; k++) arr[i * a.itemSize + k] = a.getComponent(i, k);
      g.setAttribute(name, new THREE.BufferAttribute(arr, a.itemSize));
    }
  }
  g.clearGroups();
  g.applyMatrix4(matrix);
  return g;
}
