// Minimap + world map. A base image is rendered once from the real terrain
// vertex colours (with hill shading), roads, water, buildings and walls, so the
// map always matches the 3D world it describes.
import * as THREE from 'three';
import { WORLD } from './terrain.js';

const MAP_PX = 1024; // base image resolution for the whole 640 m world

export function buildBaseMap(env) {
  const hf = env.heightfield;
  const { res, half, size } = hf;
  const W = res + 1;
  // 1) terrain colours from the ground mesh (same grid as the heightfield)
  const small = document.createElement('canvas'); small.width = small.height = W;
  const sctx = small.getContext('2d');
  const img = sctx.createImageData(W, W);
  const col = env.ground.geometry.attributes.color;
  const c = new THREE.Color(), n = new THREE.Vector3(), light = new THREE.Vector3(-0.6, 0.7, -0.4).normalize();
  for (let j = 0; j < W; j++) for (let i = 0; i < W; i++) {
    const k = j * W + i;
    const x = -half + i * hf.cell, z = -half + j * hf.cell;
    c.setRGB(col.getX(k), col.getY(k), col.getZ(k), THREE.LinearSRGBColorSpace);
    hf.normal(x, z, n);
    const shade = 0.72 + 0.45 * Math.max(0, n.dot(light));
    const [r, g, b] = [c.r, c.g, c.b].map((v) => Math.min(255, Math.round(linToSrgb(v) * shade * 255)));
    img.data[k * 4] = r; img.data[k * 4 + 1] = g; img.data[k * 4 + 2] = b; img.data[k * 4 + 3] = 255;
  }
  sctx.putImageData(img, 0, 0);

  const cv = document.createElement('canvas'); cv.width = cv.height = MAP_PX;
  const ctx = cv.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.drawImage(small, 0, 0, MAP_PX, MAP_PX);
  const s = MAP_PX / size;
  const X = (x) => (x + half) * s, Z = (z) => (z + half) * s;

  // 2) water
  const f = env.mapFeatures;
  if (f.water) {
    // trace the actual shoreline from the heightfield
    ctx.fillStyle = 'rgba(52,120,150,0.92)';
    const step = 2;
    for (let z = f.water.z - 40; z < f.water.z + 40; z += step) for (let x = f.water.x - 40; x < f.water.x + 40; x += step) {
      if (hf.sample(x, z) < f.water.level) ctx.fillRect(X(x - step / 2), Z(z - step / 2), step * s + 0.6, step * s + 0.6);
    }
  }
  // 3) roads
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  for (const pts of f.roads) {
    ctx.beginPath(); pts.forEach(([x, z], i) => (i ? ctx.lineTo(X(x), Z(z)) : ctx.moveTo(X(x), Z(z))));
    ctx.strokeStyle = 'rgba(70,52,30,0.55)'; ctx.lineWidth = 4.6 * s + 2; ctx.stroke();
    ctx.strokeStyle = 'rgba(214,190,140,0.9)'; ctx.lineWidth = 4.6 * s; ctx.stroke();
  }
  ctx.fillStyle = '#b9a98c';
  for (const r of f.paved || []) ctx.fillRect(X(r.x0), Z(r.z0), (r.x1 - r.x0) * s, (r.z1 - r.z0) * s);
  // 4) buildings, walls, towers
  for (const b of f.boxes) {
    ctx.save(); ctx.translate(X(b.x), Z(b.z)); ctx.rotate(-b.yaw);
    ctx.fillStyle = b.kind === 'wall' ? '#6b5640' : b.kind === 'temple' ? '#7a3328' : b.kind === 'ruin' ? '#7b6e5c' : '#a7855c';
    ctx.strokeStyle = 'rgba(30,20,10,0.75)'; ctx.lineWidth = 1;
    ctx.fillRect(-b.hx * s, -b.hz * s, b.hx * 2 * s, b.hz * 2 * s);
    ctx.strokeRect(-b.hx * s, -b.hz * s, b.hx * 2 * s, b.hz * 2 * s);
    ctx.restore();
  }
  for (const ci of f.circles) {
    ctx.beginPath(); ctx.arc(X(ci.x), Z(ci.z), Math.max(1.2, ci.r * s), 0, Math.PI * 2);
    ctx.fillStyle = ci.kind === 'rock' ? '#6d655d' : '#5a4632'; ctx.fill();
  }
  // vignette edge of the world
  const g = ctx.createRadialGradient(MAP_PX / 2, MAP_PX / 2, WORLD.bound * s * 0.96, MAP_PX / 2, MAP_PX / 2, MAP_PX * 0.72);
  g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(10,6,2,0.85)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, MAP_PX, MAP_PX);
  return { canvas: cv, scale: s, half, X, Z };
}

function linToSrgb(v) { return v <= 0.0031308 ? v * 12.92 : 1.055 * Math.pow(v, 1 / 2.4) - 0.055; }

function drawArrow(ctx, x, y, yaw, size, fill = '#ffe7a3') {
  ctx.save(); ctx.translate(x, y); ctx.rotate(Math.PI - yaw); // yaw 0 faces +z (down on the map)
  ctx.beginPath(); ctx.moveTo(0, -size); ctx.lineTo(size * 0.65, size * 0.8); ctx.lineTo(0, size * 0.4); ctx.lineTo(-size * 0.65, size * 0.8); ctx.closePath();
  ctx.fillStyle = fill; ctx.strokeStyle = '#2a1a08'; ctx.lineWidth = 1.5; ctx.fill(); ctx.stroke();
  ctx.restore();
}

export class Minimap {
  constructor(canvas, base) {
    this.canvas = canvas; this.ctx = canvas.getContext('2d'); this.base = base;
    this.zoom = 1;   // 1 = 120 m across
    this.markers = []; // {x,z,color,label}
  }
  setZoom(z) { this.zoom = Math.min(3, Math.max(0.5, z)); }

  draw(px, pz, yaw, camYaw, dpr = 1) {
    const cv = this.canvas, size = cv.clientWidth * dpr;
    if (cv.width !== size) { cv.width = cv.height = size; }
    const ctx = this.ctx, b = this.base;
    const metres = 120 / this.zoom;
    const srcSize = metres * b.scale;
    ctx.clearRect(0, 0, size, size);
    ctx.save();
    ctx.beginPath(); ctx.arc(size / 2, size / 2, size / 2, 0, Math.PI * 2); ctx.clip();
    ctx.fillStyle = '#1a120a'; ctx.fillRect(0, 0, size, size);
    ctx.drawImage(b.canvas, b.X(px) - srcSize / 2, b.Z(pz) - srcSize / 2, srcSize, srcSize, 0, 0, size, size);
    const k = size / metres;
    for (const m of this.markers) {
      const mx = size / 2 + (m.x - px) * k, my = size / 2 + (m.z - pz) * k;
      ctx.beginPath(); ctx.arc(mx, my, 3.5 * dpr, 0, Math.PI * 2); ctx.fillStyle = m.color; ctx.fill();
    }
    // camera view cone
    ctx.save(); ctx.translate(size / 2, size / 2); ctx.rotate(Math.PI - camYaw);
    const cone = ctx.createRadialGradient(0, 0, 0, 0, 0, size * 0.42);
    cone.addColorStop(0, 'rgba(255,240,200,0.28)'); cone.addColorStop(1, 'rgba(255,240,200,0)');
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, size * 0.42, -Math.PI / 2 - 0.5, -Math.PI / 2 + 0.5); ctx.closePath();
    ctx.fillStyle = cone; ctx.fill(); ctx.restore();
    drawArrow(ctx, size / 2, size / 2, yaw, 8 * dpr);
    ctx.restore();
    // north marker on the ring
    ctx.fillStyle = '#e8c36a'; ctx.font = `${11 * dpr}px Cinzel, serif`; ctx.textAlign = 'center';
    ctx.fillText('N', size / 2, 12 * dpr);
  }
}

export class WorldMap {
  constructor(canvas, base, labels) { this.canvas = canvas; this.ctx = canvas.getContext('2d'); this.base = base; this.labels = labels; }
  draw(px, pz, yaw, dpr = 1) {
    const cv = this.canvas, size = Math.round(cv.clientWidth * dpr);
    if (cv.width !== size) cv.width = cv.height = size;
    const ctx = this.ctx, b = this.base, k = size / b.canvas.width;
    ctx.drawImage(b.canvas, 0, 0, size, size);
    ctx.textAlign = 'center'; ctx.font = `600 ${13 * dpr}px Cinzel, serif`;
    for (const l of this.labels) {
      const x = b.X(l.x) * k, y = b.Z(l.z) * k;
      ctx.lineWidth = 3 * dpr; ctx.strokeStyle = 'rgba(20,12,4,0.85)'; ctx.strokeText(l.text, x, y);
      ctx.fillStyle = '#f3dfae'; ctx.fillText(l.text, x, y);
    }
    drawArrow(ctx, b.X(px) * k, b.Z(pz) * k, yaw, 10 * dpr, '#ff6a3d');
  }
  /** Map canvas pixel → world xz (for future waypoints). */
  toWorld(u, v) { const b = this.base; return { x: u * b.canvas.width / this.canvas.clientWidth / b.scale - b.half, z: v * b.canvas.width / this.canvas.clientWidth / b.scale - b.half }; }
}
