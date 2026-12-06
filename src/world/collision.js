// 2D (XZ) static collision: circles and oriented boxes, with a uniform grid
// broad-phase so lookups stay cheap as the world grows.
const CELL = 16;

export class CollisionWorld {
  constructor() { this.grid = new Map(); this.all = []; }

  _key(i, j) { return `${i},${j}`; }
  _insert(c) {
    this.all.push(c);
    const r = c.bound;
    for (let i = Math.floor((c.x - r) / CELL); i <= Math.floor((c.x + r) / CELL); i++)
      for (let j = Math.floor((c.z - r) / CELL); j <= Math.floor((c.z + r) / CELL); j++) {
        const k = this._key(i, j);
        if (!this.grid.has(k)) this.grid.set(k, []);
        this.grid.get(k).push(c);
      }
  }

  /** Circle obstacle (tree trunk, post, lantern). */
  addCircle(x, z, r, tag = '') { this._insert({ type: 'c', x, z, r, bound: r, tag }); }

  /** Oriented box obstacle: centre, half extents (hx along local x, hz along local z), yaw. */
  addBox(x, z, hx, hz, yaw = 0, tag = '') {
    this._insert({ type: 'b', x, z, hx, hz, cos: Math.cos(yaw), sin: Math.sin(yaw), bound: Math.hypot(hx, hz), tag });
  }

  nearby(x, z) {
    const out = new Set();
    const i0 = Math.floor(x / CELL), j0 = Math.floor(z / CELL);
    for (let i = i0 - 1; i <= i0 + 1; i++) for (let j = j0 - 1; j <= j0 + 1; j++) {
      const list = this.grid.get(this._key(i, j));
      if (list) list.forEach((c) => out.add(c));
    }
    return out;
  }

  /** Push a circle of radius r at (pos.x,pos.z) out of all obstacles. Mutates pos. */
  resolve(pos, r) {
    let hit = false;
    for (let iter = 0; iter < 3; iter++) {
      let moved = false;
      for (const c of this.nearby(pos.x, pos.z)) {
        if (c.type === 'c') {
          const dx = pos.x - c.x, dz = pos.z - c.z, d = Math.hypot(dx, dz), min = c.r + r;
          if (d < min && d > 1e-6) { pos.x = c.x + (dx / d) * min; pos.z = c.z + (dz / d) * min; moved = hit = true; }
        } else {
          // into box local space
          const dx = pos.x - c.x, dz = pos.z - c.z;
          const lx = dx * c.cos - dz * c.sin, lz = dx * c.sin + dz * c.cos;
          const cx = Math.max(-c.hx, Math.min(c.hx, lx)), cz = Math.max(-c.hz, Math.min(c.hz, lz));
          let px = lx - cx, pz = lz - cz, d = Math.hypot(px, pz);
          let nlx, nlz;
          if (d > 1e-6) {
            if (d >= r) continue;
            nlx = cx + (px / d) * r; nlz = cz + (pz / d) * r;
          } else { // centre inside the box: exit along the shallowest axis
            const ox = c.hx - Math.abs(lx), oz = c.hz - Math.abs(lz);
            if (ox < oz) { nlx = Math.sign(lx || 1) * (c.hx + r); nlz = lz; } else { nlx = lx; nlz = Math.sign(lz || 1) * (c.hz + r); }
          }
          // back to world
          pos.x = c.x + nlx * c.cos + nlz * c.sin;
          pos.z = c.z - nlx * c.sin + nlz * c.cos;
          moved = hit = true;
        }
      }
      if (!moved) break;
    }
    return hit;
  }
}
