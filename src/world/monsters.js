// Monster spawning and AI: idle → wander → (aggro) chase → attack → leash/return,
// death, corpse fade and respawn. Rules (damage, loot, exp) live in logic/combat.js;
// spawn slots and the 3-second respawn clock live in logic/spawns.js (SpawnDirector),
// which is pure so the Phase 5 game server can run the same code authoritatively.
//
// Every one of the ~400 spawn slots keeps a light logic record. 3D models are only
// built for monsters near the player and released when far away (model pooling),
// so the world can hold hundreds of monsters without hundreds of draw calls.
import * as THREE from 'three';
import { MONSTERS, monsterStats } from '../logic/combat.js';
import { buildSpawnTable, zoneLevelInfo, SpawnDirector } from '../logic/spawns.js';
import { cityAt, SETTLEMENTS } from '../logic/zones.js';
import { createMonsterModel } from './monsterModels.js';

const ACTIVE_RANGE = 130;          // AI distance
const MODEL_IN = 150, MODEL_OUT = 185;
const DRAW_RANGE = 140;
const CORPSE_TIME = 2.4;           // the corpse fades out well before the 3 s respawn
const BUILD_PER_FRAME = 3;
const BASE_SIZE = { boar: [0.7, 1.1], wolf: [0.6, 1.1], jackal: [0.6, 1.1], scorpion: [1.0, 1.3], spider: [0.8, 0.9], golem: [0.95, 2.4], humanoid: [0.5, 1.8] };

export class MonsterManager {
  constructor(env) {
    this.env = env;
    this.list = [];
    this.byId = new Map();
    this.onAttack = null;     // (monster) => void   — monster swings at the player
    this.onKilled = null;     // (monster) => void
    this.onRespawn = null;    // (monster) => void
    this.clock = 0;           // game clock driving the respawn director (seconds)
    this._v = new THREE.Vector3();
    this.projectiles = [];
    const hf = env.heightfield;
    const ok = (x, z) => {
      if (!hf.inBounds(x, z, 20)) return false;
      if (cityAt(x, z, 25)) return false;
      if (SETTLEMENTS.some((s) => Math.hypot(x - s.x, z - s.z) < (s.r || 26) + 6)) return false;
      if (hf.waterAt(x, z) > hf.ground(x, z) - 0.3) return false;
      if (hf.normal(x, z).y < 0.8) return false;
      if (env.collision.blocked?.(x, z, 1.2)) return false;
      return true;
    };
    this.slots = buildSpawnTable(ok);
    this.levelInfo = zoneLevelInfo(this.slots);
    this.director = new SpawnDirector(this.slots);
    for (const s of this.slots) this._add(s);
  }

  _add(slot) {
    const def = MONSTERS[slot.key];
    const st = monsterStats(slot.key, slot.level);
    const [r, h] = BASE_SIZE[def.model] || [0.7, 1.2];
    const m = {
      id: slot.id, slot: slot.id, zone: slot.zone, key: slot.key, model: null, ...st, def, defense: st.def,
      radius: r * def.scale, height: h * def.scale,
      hp: 0, home: new THREE.Vector3(slot.x, 0, slot.z), pos: new THREE.Vector3(slot.x, 0, slot.z), yaw: Math.random() * Math.PI * 2,
      state: 'idle', stateT: Math.random() * 4, cd: 0, speed: 0, wander: null, stun: 0, corpseT: 0,
      inCombat: false, lastHitT: 99, spawnFx: 0,
    };
    m.hp = m.maxHp;
    m.pos.y = this.env.heightfield.sample(slot.x, slot.z);
    this.list.push(m); this.byId.set(m.id, m);
  }

  _buildModel(m) {
    m.model = createMonsterModel(m.def.model, { pal: m.def.pal, scale: m.def.scale, elite: m.def.elite });
    m.model.group.position.copy(m.pos); m.model.group.rotation.y = m.yaw;
    if (m.state === 'dead') { m.model.die(); m.model.dead = 1; }
    this.env.scene.add(m.model.group);
  }
  _dropModel(m) { m.model?.dispose(); m.model = null; }

  /** Nearest living monster hit by a ray (bounding-sphere test). */
  pick(ray) {
    let best = null, bestT = Infinity;
    const c = this._v;
    for (const m of this.list) {
      if (m.state === 'dead' || !m.model?.group.visible) continue;
      c.copy(m.pos); c.y += m.height * 0.55;
      const r = Math.max(m.radius, m.height * 0.6) * 1.15;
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
    return this.list.filter((m) => m.state !== 'dead' && m.model && m.pos.distanceTo(p) < range).sort((a, b) => a.pos.distanceTo(p) - b.pos.distanceTo(p));
  }

  /** Apply damage from the player. Returns true if it died. */
  damage(m, amount, { stun = 0 } = {}) {
    if (m.state === 'dead') return false;
    m.hp = Math.max(0, m.hp - amount);
    m.lastHitT = 0;
    if (stun && !m.def.boss) m.stun = Math.max(m.stun, stun);
    m.model?.hit();
    if (m.hp <= 0) {
      // the director owns the slot: a dead slot cannot be killed twice or hold two monsters
      if (!this.director.kill(m.slot, this.clock)) return false;
      m.state = 'dead'; m.corpseT = CORPSE_TIME; m.speed = 0; m.inCombat = false;
      m.model?.die();
      this.onKilled?.(m);
      return true;
    }
    if (m.state !== 'chase' && m.state !== 'attack') { m.state = 'chase'; m.inCombat = true; } // anything you hit fights back
    return false;
  }

  /** Seconds until a dead monster's slot respawns (null if alive). */
  respawnIn(m) { const s = this.director.get(m.slot); return s.alive ? null : Math.max(0, s.respawnAt - this.clock); }

  update(dt, player) {
    this.clock += dt;
    const hf = this.env.heightfield, col = this.env.collision;
    const pp = player.pos, alive = !player.dead;
    // respawns: exactly RESPAWN_SECONDS after the kill, at the slot's home point
    for (const s of this.director.due(this.clock)) this._respawn(this.byId.get(s.id));
    let built = 0;
    for (const m of this.list) {
      const dx = m.pos.x - pp.x, dz = m.pos.z - pp.z;
      if (Math.abs(dx) > MODEL_OUT && Math.abs(dz) > MODEL_OUT && !m.model) continue;   // cheap reject
      const dist = Math.hypot(dx, dz);
      // model pooling
      if (!m.model && dist < MODEL_IN && built < BUILD_PER_FRAME && !(m.state === 'dead' && m.corpseT <= 0)) { this._buildModel(m); built++; }
      else if (m.model && dist > MODEL_OUT) this._dropModel(m);
      const near = dist < ACTIVE_RANGE;
      if (m.model) m.model.group.visible = dist < DRAW_RANGE && (m.state !== 'dead' || m.corpseT > 0);
      if (m.state === 'dead') {
        if (m.corpseT > 0) {
          m.corpseT -= dt;
          if (m.model) { m.model.setFade(Math.max(0, Math.min(1, m.corpseT / 1.2))); if (near) m.model.update(dt, 0); }
        }
        continue;
      }
      if (m.spawnFx > 0 && m.model) { m.spawnFx = Math.max(0, m.spawnFx - dt * 2); m.model.setFade(1 - m.spawnFx); }
      if (!near && m.state !== 'return') { m.inCombat = false; if (m.state === 'chase' || m.state === 'attack') m.state = 'return'; else continue; }
      m.lastHitT += dt; m.cd = Math.max(0, m.cd - dt);
      let want = null, speed = 0;
      if (m.stun > 0) { m.stun -= dt; m.model?.update(dt, 0); this._place(m, hf); continue; }

      const leashD = Math.hypot(m.pos.x - m.home.x, m.pos.z - m.home.z);
      const reach = m.def.attackRange + player.radius + m.radius * 0.5;
      switch (m.state) {
        case 'idle':
          m.stateT -= dt;
          if (m.def.aggressive && alive && dist < m.def.aggroRange && !this._safe(pp)) { m.state = 'chase'; m.inCombat = true; break; }
          if (m.stateT <= 0) {
            const a = Math.random() * Math.PI * 2, r = 3 + Math.random() * 8;
            m.wander = new THREE.Vector3(m.home.x + Math.cos(a) * r, 0, m.home.z + Math.sin(a) * r);
            m.state = 'wander';
          }
          break;
        case 'wander':
          if (m.def.aggressive && alive && dist < m.def.aggroRange && !this._safe(pp)) { m.state = 'chase'; m.inCombat = true; break; }
          want = m.wander; speed = m.def.speed * 0.3;
          m.stateT -= dt;
          if (Math.hypot(m.pos.x - want.x, m.pos.z - want.z) < 0.6 || m.stateT < -8) { m.state = 'idle'; m.stateT = 2 + Math.random() * 5; want = null; }
          break;
        case 'chase':
          if (!alive || leashD > m.def.leash || dist > m.def.leash + 10 || this._safe(pp)) { m.state = 'return'; m.inCombat = false; break; }
          if (dist <= reach) { m.state = 'attack'; break; }
          want = pp; speed = m.def.speed;
          break;
        case 'attack':
          if (!alive || this._safe(pp)) { m.state = 'return'; m.inCombat = false; break; }
          if (dist > reach + 0.6) { m.state = 'chase'; break; }
          this._face(m, pp, dt, 10);
          if (m.cd <= 0) {
            m.cd = m.def.attackCd; m.model?.attack();
            if (m.def.ranged) this._shoot(m, player);
            else m.pendingHit = 0.3 + (m.def.model === 'golem' ? 0.35 : 0);   // the blow lands a moment into the swing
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
        if (m.pendingHit <= 0) { delete m.pendingHit; if (alive && m.pos.distanceTo(pp) <= reach + 0.9) this.onAttack?.(m); }
      }
      if (want) {
        const ddx = want.x - m.pos.x, ddz = want.z - m.pos.z, d = Math.hypot(ddx, ddz);
        const stop = m.state === 'chase' ? reach * 0.8 : 0.2;
        if (d > stop) {
          const step = Math.min(d - stop, speed * dt);
          const nx = m.pos.x + (ddx / d) * step, nz = m.pos.z + (ddz / d) * step;
          // stay on land (bridges count as land) and out of towns
          if (hf.waterAt(nx, nz) < hf.sample(nx, nz) - 0.1 && !cityAt(nx, nz, 4)) { m.pos.x = nx; m.pos.z = nz; }
          else if (m.state === 'chase') { m.state = 'return'; m.inCombat = false; }
          col.resolve(m.pos, m.radius * 0.8);
          this._face(m, want, dt, 8);
        } else speed = 0;
      }
      m.speed = speed;
      this._place(m, hf);
      m.model?.update(dt, speed / Math.max(0.6, m.def.scale));
    }
    this._separate(pp);
    this._updateProjectiles(dt, player);
  }

  /** Inside a city wall monsters give up the chase. */
  _safe(p) { return !!cityAt(p.x, p.z, -2); }

  _shoot(m, player) {
    if (!m.model) { this.onAttack?.(m); return; }
    const from = m.pos.clone(); from.y += m.height * 0.75;
    const g = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.8, 4), new THREE.MeshBasicMaterial({ color: '#d8c8a0' }));
    g.rotation.order = 'YXZ';
    this.env.scene.add(g);
    this.projectiles.push({ m, obj: g, pos: from, t: 0.25, target: player });
  }
  _updateProjectiles(dt, player) {
    for (let i = this.projectiles.length - 1; i >= 0; i--) {
      const pr = this.projectiles[i];
      if (pr.t > 0) { pr.t -= dt; pr.obj.visible = false; continue; }   // wait for the bow draw
      pr.obj.visible = true;
      const to = this._v.copy(player.pos); to.y += 1.2;
      const d = to.clone().sub(pr.pos), len = d.length(), step = 38 * dt;
      if (len <= step || player.dead) {
        if (!player.dead && pr.m.state !== 'dead') this.onAttack?.(pr.m);
        pr.obj.removeFromParent(); pr.obj.geometry.dispose(); pr.obj.material.dispose();
        this.projectiles.splice(i, 1); continue;
      }
      pr.pos.addScaledVector(d, step / len);
      pr.obj.position.copy(pr.pos);
      pr.obj.rotation.set(Math.PI / 2, Math.atan2(d.x, d.z), 0);
    }
  }

  _face(m, p, dt, rate) {
    const target = Math.atan2(p.x - m.pos.x, p.z - m.pos.z);
    let d = target - m.yaw; d = Math.atan2(Math.sin(d), Math.cos(d));
    m.yaw += d * (1 - Math.exp(-rate * dt));
  }

  _place(m, hf) {
    m.pos.y = hf.sample(m.pos.x, m.pos.z);
    if (!m.model) return;
    const g = m.model.group;
    g.position.copy(m.pos); g.rotation.y = m.yaw;
  }

  /** Keep chasing monsters from stacking inside each other. */
  _separate(pp) {
    const act = this.list.filter((m) => (m.state === 'chase' || m.state === 'attack') && Math.abs(m.pos.x - pp.x) < 60 && Math.abs(m.pos.z - pp.z) < 60);
    for (let i = 0; i < act.length; i++) for (let j = i + 1; j < act.length; j++) {
      const a = act[i], b = act[j];
      const dx = b.pos.x - a.pos.x, dz = b.pos.z - a.pos.z, d = Math.hypot(dx, dz), min = (a.radius + b.radius) * 0.9;
      if (d < min && d > 1e-4) { const k = (min - d) / d * 0.5; a.pos.x -= dx * k; a.pos.z -= dz * k; b.pos.x += dx * k; b.pos.z += dz * k; }
    }
  }

  _respawn(m) {
    m.hp = m.maxHp; m.state = 'idle'; m.stateT = 1; m.inCombat = false; m.stun = 0; m.lastHitT = 99; m.corpseT = 0;
    delete m.pendingHit;
    m.pos.copy(m.home); m.pos.y = this.env.heightfield.sample(m.home.x, m.home.z);
    m.spawnFx = 1;
    if (m.model) { m.model.revive(); m.model.setFade(0.01); }
    this._place(m, this.env.heightfield);
    this.onRespawn?.(m);
  }

  dispose() {
    this.list.forEach((m) => this._dropModel(m));
    this.projectiles.forEach((p) => p.obj.removeFromParent());
    this.list = []; this.byId.clear(); this.projectiles = [];
  }
}
