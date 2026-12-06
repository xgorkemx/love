// Monster spawning and AI: idle → wander → (aggro) chase → attack → leash/return,
// death, corpse fade and respawn. Rules (damage, loot, exp) live in logic/combat.js;
// this module only moves monsters and reports events through callbacks.
import * as THREE from 'three';
import { MONSTERS, monsterStats, mulberry } from '../logic/combat.js';
import { createMonsterModel } from './monsterModels.js';
import { masks } from './terrain.js';

const ACTIVE_RANGE = 130;     // AI distance
const DRAW_RANGE = 95;        // rendering distance (the fog hides anything further)
const CORPSE_TIME = 6, RESPAWN = 30;

export class MonsterManager {
  constructor(env) {
    this.env = env;
    this.list = [];
    this.byId = new Map();
    this.onAttack = null;     // (monster) => void   — monster swings at the player
    this.onKilled = null;     // (monster) => void
    this._nextId = 1;
    this._v = new THREE.Vector3();
    this._spawnAll();
  }

  _spawnAll() {
    const rng = mulberry(4242), hf = this.env.heightfield;
    const ok = (x, z, want) => {
      if (Math.abs(x) < 74 && Math.abs(z) < 74) return false;              // never in or at the town
      if (Math.hypot(x, z) > 250) return false;
      const y = hf.sample(x, z);
      if (y < hf.waterLevel + 0.3) return false;
      const n = hf.normal(x, z); if (n.y < 0.86) return false;            // no cliffs
      const m = masks(x, z);
      if (m.oasisD < 34) return false;
      if (want === 'desert') return m.desert > 0.55;
      if (want === 'meadow') return m.meadow > 0.45 && m.mountain < 0.3;
      return true;
    };
    const pack = (key, n, cx, cz, spread, want, perPack = 3) => {
      let placed = 0, guard = 0;
      while (placed < n && guard++ < 2000) {
        const px = cx + (rng() - 0.5) * spread[0], pz = cz + (rng() - 0.5) * spread[1];
        if (!ok(px, pz, want)) continue;
        for (let i = 0; i < perPack && placed < n; i++) {
          const x = px + (rng() - 0.5) * 9, z = pz + (rng() - 0.5) * 9;
          if (!ok(x, z, want)) continue;
          this.add(key, x, z, rng); placed++;
        }
      }
    };
    pack('boar', 15, 160, 10, [130, 240], 'meadow', 3);
    pack('jackal', 15, -135, 10, [110, 220], 'desert', 3);
    pack('scorpion', 9, -205, 0, [60, 200], 'desert', 2);
    // the elite lives alone on a meadow ridge
    let ex = 196, ez = 96;
    for (let i = 0; i < 200 && !ok(ex, ez, 'meadow'); i++) { ex = 170 + rng() * 60; ez = 60 + rng() * 80; }
    this.add('oldTusk', ex, ez, rng);
  }

  add(key, x, z, rng = Math.random) {
    const def = MONSTERS[key];
    const level = def.levels[0] + Math.floor(rng() * (def.levels[1] - def.levels[0] + 1));
    const model = createMonsterModel(def.model, { elite: !!def.elite });
    const st = monsterStats(key, level);
    const m = {
      id: this._nextId++, key, model, ...st, def, defense: st.def, // `def` = template, `defense` = armour value
      hp: 0, home: new THREE.Vector3(x, 0, z), pos: new THREE.Vector3(x, 0, z), yaw: rng() * Math.PI * 2,
      state: 'idle', stateT: rng() * 4, cd: 0, speed: 0, wander: null, stun: 0, corpseT: 0, respawnT: 0,
      inCombat: false, lastHitT: 99, active: true,
    };
    m.hp = m.maxHp;
    m.pos.y = this.env.heightfield.sample(x, z);
    model.group.position.copy(m.pos);
    this.env.scene.add(model.group);
    this.list.push(m); this.byId.set(m.id, m);
    return m;
  }

  /** Nearest living monster hit by a ray (bounding-sphere test). */
  pick(ray) {
    let best = null, bestT = Infinity;
    const c = this._v;
    for (const m of this.list) {
      if (m.state === 'dead' || !m.model.group.visible) continue;
      c.copy(m.pos); c.y += m.model.height * 0.55;
      const r = Math.max(m.model.radius, m.model.height * 0.6) * 1.15;
      const oc = ray.origin.clone().sub(c);
      const b = oc.dot(ray.direction), cc = oc.lengthSq() - r * r, disc = b * b - cc;
      if (disc < 0) continue;
      const t = -b - Math.sqrt(disc);
      if (t > 0 && t < bestT) { bestT = t; best = m; }
    }
    return best;
  }

  /** Living monsters sorted by distance (for Tab targeting). */
  nearby(p, range = 30) {
    return this.list.filter((m) => m.state !== 'dead' && m.pos.distanceTo(p) < range).sort((a, b) => a.pos.distanceTo(p) - b.pos.distanceTo(p));
  }

  /** Apply damage from the player. Returns true if it died. */
  damage(m, amount, { stun = 0 } = {}) {
    if (m.state === 'dead') return false;
    m.hp = Math.max(0, m.hp - amount);
    m.lastHitT = 0;
    if (stun) m.stun = Math.max(m.stun, stun);
    m.model.hit();
    if (m.hp <= 0) {
      m.state = 'dead'; m.corpseT = CORPSE_TIME; m.respawnT = m.def.respawn || RESPAWN; m.speed = 0;
      m.model.die();
      this.onKilled?.(m);
      return true;
    }
    if (m.state !== 'chase' && m.state !== 'attack') { m.state = 'chase'; m.inCombat = true; } // anything you hit fights back
    return false;
  }

  update(dt, player) {
    const hf = this.env.heightfield, col = this.env.collision;
    const pp = player.pos, alive = !player.dead;
    for (const m of this.list) {
      const dist = m.pos.distanceTo(pp);
      const near = dist < ACTIVE_RANGE;
      m.model.group.visible = dist < DRAW_RANGE && (m.state !== 'dead' || m.corpseT > 0);
      if (m.state === 'dead') {
        if (m.corpseT > 0) { m.corpseT -= dt; m.model.setFade(Math.min(1, m.corpseT / 2)); if (near) m.model.update(dt, 0); }
        m.respawnT -= dt;
        if (m.respawnT <= 0 && dist > 25) this._respawn(m);
        continue;
      }
      if (!near && m.state !== 'return') { m.inCombat = false; continue; }
      m.lastHitT += dt; m.cd = Math.max(0, m.cd - dt);
      let want = null, speed = 0;
      if (m.stun > 0) { m.stun -= dt; m.model.update(dt, 0); this._place(m, hf); continue; }

      const leashD = Math.hypot(m.pos.x - m.home.x, m.pos.z - m.home.z);
      switch (m.state) {
        case 'idle':
          m.stateT -= dt;
          if (m.def.aggressive && alive && dist < m.def.aggroRange) { m.state = 'chase'; m.inCombat = true; break; }
          if (m.stateT <= 0) {
            const a = Math.random() * Math.PI * 2, r = 3 + Math.random() * 8;
            m.wander = new THREE.Vector3(m.home.x + Math.cos(a) * r, 0, m.home.z + Math.sin(a) * r);
            m.state = 'wander';
          }
          break;
        case 'wander':
          if (m.def.aggressive && alive && dist < m.def.aggroRange) { m.state = 'chase'; m.inCombat = true; break; }
          want = m.wander; speed = m.def.speed * 0.3;
          if (Math.hypot(m.pos.x - want.x, m.pos.z - want.z) < 0.6) { m.state = 'idle'; m.stateT = 2 + Math.random() * 5; want = null; }
          break;
        case 'chase':
          if (!alive || leashD > m.def.leash || dist > m.def.leash + 10) { m.state = 'return'; m.inCombat = false; break; }
          if (dist <= m.def.attackRange + player.radius) { m.state = 'attack'; break; }
          want = pp; speed = m.def.speed;
          break;
        case 'attack':
          if (!alive) { m.state = 'return'; m.inCombat = false; break; }
          if (dist > m.def.attackRange + player.radius + 0.6) { m.state = 'chase'; break; }
          this._face(m, pp, dt, 10);
          if (m.cd <= 0) {
            m.cd = m.def.attackCd; m.model.attack();
            // the bite lands a moment into the animation; distance is re-checked then
            m.pendingHit = 0.3;
          }
          break;
        case 'return':
          want = m.home; speed = m.def.speed * 1.3;
          m.hp = Math.min(m.maxHp, m.hp + m.maxHp * 0.25 * dt);  // reset while leashing
          if (leashD < 1) { m.state = 'idle'; m.stateT = 1 + Math.random() * 3; m.hp = m.maxHp; }
          break;
      }
      if (m.pendingHit !== undefined) {
        m.pendingHit -= dt;
        if (m.pendingHit <= 0) { delete m.pendingHit; if (alive && m.pos.distanceTo(pp) <= m.def.attackRange + player.radius + 0.9) this.onAttack?.(m); }
      }
      if (want) {
        const dx = want.x - m.pos.x, dz = want.z - m.pos.z, d = Math.hypot(dx, dz);
        const stop = m.state === 'chase' ? m.def.attackRange * 0.8 : 0.2;
        if (d > stop) {
          const step = Math.min(d - stop, speed * dt);
          const nx = m.pos.x + (dx / d) * step, nz = m.pos.z + (dz / d) * step;
          if (hf.sample(nx, nz) > hf.waterLevel + 0.1) { m.pos.x = nx; m.pos.z = nz; }
          col.resolve(m.pos, m.model.radius * 0.8);
          this._face(m, want, dt, 8);
        } else speed = 0;
      }
      m.speed = speed;
      this._place(m, hf);
      m.model.update(dt, speed);
    }
    this._separate();
  }

  _face(m, p, dt, rate) {
    const target = Math.atan2(p.x - m.pos.x, p.z - m.pos.z);
    let d = target - m.yaw; d = Math.atan2(Math.sin(d), Math.cos(d));
    m.yaw += d * (1 - Math.exp(-rate * dt));
  }

  _place(m, hf) {
    m.pos.y = hf.sample(m.pos.x, m.pos.z);
    const g = m.model.group;
    g.position.copy(m.pos); g.rotation.y = m.yaw;
  }

  /** Keep chasing monsters from stacking inside each other. */
  _separate() {
    const act = this.list.filter((m) => m.state === 'chase' || m.state === 'attack');
    for (let i = 0; i < act.length; i++) for (let j = i + 1; j < act.length; j++) {
      const a = act[i], b = act[j];
      const dx = b.pos.x - a.pos.x, dz = b.pos.z - a.pos.z, d = Math.hypot(dx, dz), min = (a.model.radius + b.model.radius) * 0.9;
      if (d < min && d > 1e-4) { const k = (min - d) / d * 0.5; a.pos.x -= dx * k; a.pos.z -= dz * k; b.pos.x += dx * k; b.pos.z += dz * k; }
    }
  }

  _respawn(m) {
    m.hp = m.maxHp; m.state = 'idle'; m.stateT = 1; m.inCombat = false; m.stun = 0; m.lastHitT = 99;
    m.pos.copy(m.home); m.pos.y = this.env.heightfield.sample(m.home.x, m.home.z);
    m.model.revive();
    this._place(m, this.env.heightfield);
  }

  dispose() { this.list.forEach((m) => m.model.dispose()); this.list = []; this.byId.clear(); }
}
