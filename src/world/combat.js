// Player-side combat: targeting, auto-attack, the class skill, arrows,
// potions, regeneration, damage taken, death, EXP/levelling and loot bags.
// All numbers come from logic/combat.js so the rules can move server-side.
import * as THREE from 'three';
import { ATTACK_RANGE, rollDamage, expForKill, rollLoot, grantExp, deathPenalty, MONSTERS } from '../logic/combat.js';
import { ITEMS, ensureInventory, countItem, removeItem, addItem } from '../logic/items.js';
import { SKILL_TREES, ensureSkills, skillAt, describe } from '../logic/skills.js';
import { ensureQuests } from '../logic/quests.js';
import { levelRewards, LEVEL_CAP } from '../logic/config.js';
import { deriveStats } from './stats.js';

const SWING_INTERVAL = { eastern: 1.15, western: 1.3, archer: 1.35 };
const ARROW_SPEED = 42;
const POTION_KEYS = { 9: 'hpPotion', 0: 'mpPotion' };

export class CombatSystem {
  constructor({ env, player, monsters, hud, audio, char, onDeath, onChange }) {
    this.env = env; this.player = player; this.monsters = monsters; this.hud = hud; this.audio = audio;
    this.onDeath = onDeath; this.onChange = onChange;
    this.rng = Math.random;
    this.target = null; this.attacking = false;
    this.swingT = 0; this.skillCd = 0; this.potionCd = 0; this.combatT = 99;
    this.pendingHits = [];   // { t, monster, mult, crit... }
    this.arrows = [];
    this.bags = [];
    this.fx = [];
    this.lootTarget = null;
    this._v = new THREE.Vector3();
    this._buildMarkers();
    this.setCharacter(char);
    monsters.onAttack = (m) => this._monsterHits(m);
    monsters.onKilled = (m) => this._killed(m);
  }

  setCharacter(char) {
    this.char = char;
    ensureInventory(char); ensureSkills(char); ensureQuests(char);
    this.tree = SKILL_TREES[char.archetype];
    this.cds = {};           // skill key -> remaining cooldown
    this.buffs = [];         // { key, name, icon, t, buff }
    this.queued = null;      // skill waiting to be cast once in range
    this.range = ATTACK_RANGE[char.archetype];
    this.recalc(true);
  }

  /** Recompute derived stats; keep current HP/MP unless full heal. */
  recalc(full = false) {
    const prev = this.stats;
    const buffs = {};
    for (const b of this.buffs || []) for (const [k, v] of Object.entries(b.buff)) buffs[k] = (buffs[k] || 0) + v;
    this.stats = deriveStats(this.char, buffs);
    this.player.speedMul = 1 + (this.stats.speedBonus || 0);
    if (full || !prev) { this.hp = this.char.hp ?? this.stats.maxHP; this.mp = this.char.mp ?? this.stats.maxMP; }
    this.hp = Math.min(this.hp, this.stats.maxHP); this.mp = Math.min(this.mp, this.stats.maxMP);
    if (this.hp <= 0 && !this.player.dead) this.hp = Math.round(this.stats.maxHP * 0.5);
    this._pushStats();
  }

  _pushStats() {
    const s = { ...this.stats, hp: Math.ceil(this.hp), mp: Math.floor(this.mp), exp: this.char.exp || 0 };
    this.hud.setStats(s);
    this.char.hp = s.hp; this.char.mp = s.mp;
  }

  // ---------------------------------------------------------------- markers / fx
  _buildMarkers() {
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.85, 1, 48), new THREE.MeshBasicMaterial({ color: '#ff5a3c', transparent: true, opacity: 0.85, depthWrite: false, side: THREE.DoubleSide }));
    ring.rotation.x = -Math.PI / 2; ring.renderOrder = 2;
    this.ring = new THREE.Group(); this.ring.add(ring); this.ring.visible = false; this.ringMesh = ring;
    this.env.scene.add(this.ring);
    this.sparkTex = (() => {
      const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
      const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.3, 'rgba(255,220,150,0.8)'); gr.addColorStop(1, 'rgba(255,120,40,0)');
      g.fillStyle = gr; g.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
    })();
    this.bagGeo = new THREE.SphereGeometry(0.32, 12, 10);
    this.bagMat = new THREE.MeshStandardMaterial({ color: '#8a6235', roughness: 0.9 });
    this.tieMat = new THREE.MeshStandardMaterial({ color: '#e8c36a', metalness: 0.8, roughness: 0.3, emissive: '#6e4c1b', emissiveIntensity: 0.4 });
    this.arrowGeo = new THREE.CylinderGeometry(0.015, 0.015, 0.8, 5); this.arrowGeo.rotateX(Math.PI / 2);
    this.arrowMat = new THREE.MeshStandardMaterial({ color: '#d9c7a0', emissive: '#ffcf7a', emissiveIntensity: 0.6 });
  }

  _sparks(pos, color = '#ffd28a', n = 14, spread = 2.6, size = 0.35) {
    const geo = new THREE.BufferGeometry();
    const p = new Float32Array(n * 3), v = [];
    for (let i = 0; i < n; i++) {
      p.set([pos.x, pos.y, pos.z], i * 3);
      v.push(new THREE.Vector3((Math.random() - 0.5) * spread, Math.random() * spread * 0.8, (Math.random() - 0.5) * spread));
    }
    geo.setAttribute('position', new THREE.BufferAttribute(p, 3));
    const mat = new THREE.PointsMaterial({ map: this.sparkTex, color, size, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
    const pts = new THREE.Points(geo, mat); pts.frustumCulled = false;
    this.env.scene.add(pts);
    this.fx.push({ obj: pts, t: 0, life: 0.5, update: (f, dt) => {
      const a = geo.attributes.position;
      for (let i = 0; i < n; i++) { v[i].y -= 6 * dt; a.setXYZ(i, a.getX(i) + v[i].x * dt, a.getY(i) + v[i].y * dt, a.getZ(i) + v[i].z * dt); }
      a.needsUpdate = true; mat.opacity = 1 - f;
    } });
  }

  _pillar(pos, color = '#ffe08a', life = 2.2, radius = 1.1) {
    const g = new THREE.Group(); g.position.copy(pos);
    const beamMat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
    const beam = new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.6, radius, 9, 32, 1, true), beamMat); beam.position.y = 4.5; g.add(beam);
    const ringMat = beamMat.clone();
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.2, 0.5, 48), ringMat); ring.rotation.x = -Math.PI / 2; ring.position.y = 0.1; g.add(ring);
    this.env.scene.add(g);
    this.fx.push({ obj: g, t: 0, life, update: (f) => {
      beamMat.opacity = 0.65 * Math.sin(Math.PI * Math.min(1, f * 1.3)); beam.scale.set(1 - f * 0.5, 0.4 + f, 1 - f * 0.5);
      ring.scale.setScalar(1 + f * 6); ringMat.opacity = 0.8 * (1 - f);
    } });
  }

  _shockwave(pos, color = '#9fe3ff') {
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.6, 0.85, 48), mat); ring.rotation.x = -Math.PI / 2; ring.position.copy(pos); ring.position.y += 0.15;
    this.env.scene.add(ring);
    this.fx.push({ obj: ring, t: 0, life: 0.6, update: (f) => { ring.scale.setScalar(1 + f * 3.5); mat.opacity = 0.9 * (1 - f); } });
  }

  // ---------------------------------------------------------------- targeting
  select(m, { attack = false } = {}) {
    if (m && m.state === 'dead') m = null;
    if (m !== this.target) { this.target = m; this.queued = null; if (m) this.audio.play('target'); }
    this.attacking = !!(m && attack);
    this.lootTarget = null;
    this.hud.setTarget(m);
  }
  clearTarget() { if (!this.target) return false; this.select(null); return true; }
  cycleTarget() {
    const list = this.monsters.nearby(this.player.pos, 40);
    if (!list.length) { this.hud.system('No monsters nearby.'); return; }
    const i = list.indexOf(this.target);
    this.select(list[(i + 1) % list.length]);
  }
  attackTarget() {
    if (!this.target) { this.cycleTarget(); if (!this.target) return; }
    this.attacking = true;
  }

  // ---------------------------------------------------------------- skill / items
  /** Skill on hotbar slot n (1-based). */
  useSkill(n = 1) {
    if (this.player.dead) return;
    const base = this.tree[n - 1]; if (!base) return;
    const rank = this.char.skills[base.key] || 0;
    if (!rank) { this.audio.play('error'); this.hud.system(`${base.name} is not learned yet — open Skills (K).`, 'error'); return; }
    const s = skillAt(base, rank);
    if ((this.cds[s.key] || 0) > 0) { this.audio.play('error'); this.hud.system(`${s.name} is not ready.`, 'error'); return; }
    if (this.mp < s.mp) { this.audio.play('error'); this.hud.system('Not enough MP.', 'error'); return; }
    if (s.type === 'buff') { this._castBuff(s); return; }
    if (s.type === 'aoe' && s.center === 'self') { this._castAoe(s, this.player.pos); return; }
    if (!this.target) { this.cycleTarget(); if (!this.target) return; }
    this.attacking = true; this.queued = s;
  }

  _spend(s) { this.mp -= s.mp; this.cds[s.key] = s.cooldown; this.combatT = Math.min(this.combatT, 3); this.audio.play('skill'); }

  _castBuff(s) {
    this._spend(s);
    this.buffs = this.buffs.filter((b) => b.key !== s.key);
    this.buffs.push({ key: s.key, name: s.name, icon: s.icon, t: s.duration, buff: s.buff });
    this.player.model.playAction('skill');
    this._pillar(this.player.pos, this.char.archetype === 'archer' ? '#b6ff9a' : '#9fd1ff', 1.2, 0.9);
    this.hud.system(`${s.name} active for ${s.duration} s.`, 'notice');
    this.recalc(false);
  }

  _castAoe(s, center) {
    this._spend(s);
    const dur = this.player.model.playAction('skill');
    this._shockwave(center, '#ffd27a');
    const c = center.clone();
    this.pendingHits.push({ t: dur * 0.5, aoe: { center: c, radius: s.radius }, mult: s.mult, skill: s });
    if (this.char.archetype !== 'archer') this.audio.play('swing');
    else this.audio.play('bow');
  }

  useItem(key) {
    if (this.player.dead) return;
    const it = ITEMS[key];
    if (!countItem(this.char, key)) { this.audio.play('error'); this.hud.system(`No ${it.name} left.`, 'error'); return; }
    if (this.potionCd > 0) { this.audio.play('error'); return; }
    if (it.heal.hp && this.hp >= this.stats.maxHP) { this.hud.system('HP is already full.'); return; }
    if (it.heal.mp && this.mp >= this.stats.maxMP) { this.hud.system('MP is already full.'); return; }
    removeItem(this.char, key, 1);
    this.potionCd = it.cooldown;
    if (it.heal.hp) { const a = Math.round(this.stats.maxHP * it.heal.hp); this.hp = Math.min(this.stats.maxHP, this.hp + a); this.hud.floatText(this._head(), `+${a}`, 'heal'); }
    if (it.heal.mp) { const a = Math.round(this.stats.maxMP * it.heal.mp); this.mp = Math.min(this.stats.maxMP, this.mp + a); this.hud.floatText(this._head(), `+${a}`, 'mana'); }
    this.audio.play('potion');
    this._sparks(this._head(-0.6), it.heal.hp ? '#7dff9a' : '#8fc4ff', 18, 1.6, 0.3);
    this._pushStats(); this.onChange?.();
  }

  hotbarState() {
    const skills = this.tree.map((base) => {
      const rank = this.char.skills[base.key] || 0, v = skillAt(base, rank);
      const cd = this.cds[base.key] || 0;
      return { ...v, rank, cd, ready: rank > 0 && cd <= 0 && this.mp >= v.mp, text: describe(base, rank) };
    });
    return {
      skills,
      hp: { item: ITEMS.hpPotion, count: countItem(this.char, 'hpPotion'), cd: this.potionCd, max: ITEMS.hpPotion.cooldown },
      mp: { item: ITEMS.mpPotion, count: countItem(this.char, 'mpPotion'), cd: this.potionCd, max: ITEMS.mpPotion.cooldown },
    };
  }

  // ---------------------------------------------------------------- loot
  _dropBag(m, loot) {
    const g = new THREE.Group();
    const sack = new THREE.Mesh(this.bagGeo, this.bagMat); sack.scale.set(1, 0.85, 1); sack.position.y = 0.26; sack.castShadow = true; g.add(sack);
    const tie = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.035, 8, 16), this.tieMat); tie.rotation.x = Math.PI / 2; tie.position.y = 0.52; g.add(tie);
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: this.sparkTex, color: '#ffd77a', transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
    glow.scale.setScalar(1.3); glow.position.y = 0.6; g.add(glow);
    const a = Math.random() * Math.PI * 2;
    const x = m.pos.x + Math.cos(a) * 0.8, z = m.pos.z + Math.sin(a) * 0.8;
    g.position.set(x, this.env.heightfield.sample(x, z), z);
    g.userData.update = (t) => { glow.material.opacity = 0.55 + Math.sin(t * 4) * 0.3; tie.rotation.z = t; };
    this.env.scene.add(g);
    const bag = { obj: g, pos: g.position, loot, ttl: 90, from: m.def.name };
    this.bags.push(bag);
    return bag;
  }

  pickBag(ray) {
    let best = null, bt = Infinity;
    for (const b of this.bags) {
      const c = this._v.copy(b.pos); c.y += 0.3;
      const oc = ray.origin.clone().sub(c), bb = oc.dot(ray.direction), disc = bb * bb - (oc.lengthSq() - 0.8 * 0.8);
      if (disc < 0) continue; const t = -bb - Math.sqrt(disc);
      if (t > 0 && t < bt) { bt = t; best = b; }
    }
    return best;
  }

  goLoot(bag) { this.attacking = false; this.lootTarget = bag; this.player.setMoveTarget(bag.pos); }

  /** Pick up every bag within reach. */
  pickupNearby(reach = 3.2) {
    const near = this.bags.filter((b) => b.pos.distanceTo(this.player.pos) < reach);
    if (!near.length) { this.hud.system('There is nothing to pick up here.'); return 0; }
    near.forEach((b) => this._collect(b));
    return near.length;
  }

  _collect(b) {
    const { gold, items } = b.loot;
    this.char.gold += gold; b.loot.gold = 0;
    const parts = [], left = {};
    if (gold) parts.push(`${gold} gold`);
    for (const [k, n] of Object.entries(items)) {
      const rest = addItem(this.char, k, n);
      if (n - rest) parts.push(`${n - rest}× ${ITEMS[k].name}`);
      if (rest) left[k] = rest;
    }
    if (parts.length) this.hud.system(`Looted ${parts.join(', ')}.`, 'loot');
    this.audio.play(gold ? 'coins' : 'pickup');
    if (Object.keys(left).length) { b.loot.items = left; this.hud.system('Your bag is full — some loot was left on the ground.', 'error'); }
    else this._removeBag(b);
    this.onLoot?.();
    this.hud.setGold(this.char.gold);
    this.onChange?.();
  }

  _removeBag(b) {
    b.obj.removeFromParent();
    b.obj.traverse((o) => { if (o.isMesh && o.geometry !== this.bagGeo) o.geometry.dispose(); if (o.isSprite) o.material.dispose(); });
    this.bags.splice(this.bags.indexOf(b), 1);
    if (this.lootTarget === b) this.lootTarget = null;
  }

  // ---------------------------------------------------------------- damage
  _head(offset = 0) { return this._v.copy(this.player.pos).setY(this.player.pos.y + 2.0 + offset).clone(); }

  _playerAttack() {
    const m = this.target, s = this.queued;
    this.queued = null;
    const mult = s ? s.mult : 1;
    if (s) { this._spend(s); this._shockwave(this.player.pos, this.char.archetype === 'western' ? '#9fd1ff' : '#ffd27a'); }
    const archer = this.char.archetype === 'archer';
    const dur = this.player.model.playAction(s ? 'skill' : 'attack', s ? 1 : 1.1);
    this.combatT = 0;
    const aoe = s?.type === 'aoe' ? { center: m.pos.clone(), radius: s.radius } : null;
    if (archer) this.pendingHits.push({ t: dur * 0.68, monster: m, mult, skill: s, arrow: true, aoe });
    else { this.pendingHits.push({ t: dur * 0.5, monster: m, mult, skill: s, aoe }); this.audio.play('swing'); }
    this._pushStats();
  }

  _resolveAoe(h) {
    const hits = this.monsters.list.filter((m) => m.state !== 'dead' && Math.hypot(m.pos.x - h.aoe.center.x, m.pos.z - h.aoe.center.z) < h.aoe.radius + m.radius);
    this._shockwave(h.aoe.center, '#ffb070');
    if (!hits.length) { this.hud.floatText(h.aoe.center.clone().setY(h.aoe.center.y + 1.5), 'No targets', 'miss'); return; }
    for (const m of hits) this._resolveHit({ ...h, aoe: null, monster: m });
  }

  _resolveHit(h) {
    if (h.aoe) { this._resolveAoe(h); return; }
    const m = h.monster;
    if (!m || m.state === 'dead') return;
    const r = rollDamage({ atk: this.stats.atk, hit: this.stats.hit, level: this.stats.level, critChance: this.stats.critChance }, { def: m.defense, parry: m.parry, level: m.level }, this.rng, h.mult);
    const at = this._v.copy(m.pos).setY(m.pos.y + m.height * 0.9).clone();
    if (r.miss) { this.hud.floatText(at, 'Miss', 'miss'); this.audio.play('miss'); m.lastHitT = 0; if (m.state === 'idle' || m.state === 'wander') m.state = 'chase'; return; }
    this.hud.floatText(at, r.crit ? `${r.amount}!` : `${r.amount}`, r.crit ? 'crit' : 'dmg');
    this.audio.play(r.crit ? 'crit' : 'hit');
    this._sparks(at, r.crit ? '#fff0b0' : '#ffb070', r.crit ? 24 : 12);
    this.monsters.damage(m, r.amount, { stun: h.skill?.stun || 0 });
    if (h.skill?.stun && m.state !== 'dead') this.hud.floatText(at.clone().setY(at.y + 0.5), 'Stunned', 'miss');
    this.hud.setTarget(this.target);
  }

  _fireArrow(h) {
    const m = h.monster; if (!m || m.state === 'dead') return;
    if (h.aoe) { // arrow rain: volley lands on the area
      for (let i = 0; i < 6; i++) this._sparks(h.aoe.center.clone().add(new THREE.Vector3((Math.random() - 0.5) * h.aoe.radius * 1.5, 0.3, (Math.random() - 0.5) * h.aoe.radius * 1.5)), '#ffe3a0', 6, 1.5, 0.3);
      this.audio.play('bow');
      this._resolveAoe(h); return;
    }
    const a = new THREE.Mesh(this.arrowGeo, this.arrowMat);
    a.position.copy(this.player.pos).setY(this.player.pos.y + 1.45);
    if (h.skill) a.scale.setScalar(1.8);
    this.env.scene.add(a);
    this.arrows.push({ obj: a, h });
    this.audio.play('bow');
  }

  _monsterHits(m) {
    if (this.player.dead) return;
    const r = rollDamage({ atk: m.atk, hit: m.hit, level: m.level, critChance: 0.05 }, { def: this.stats.def, parry: this.stats.parry, level: this.stats.level }, this.rng);
    const at = this._head();
    this.combatT = 0;
    if (r.miss) { this.hud.floatText(at, 'Dodge', 'miss'); return; }
    this.hp -= r.amount;
    this.hud.floatText(at, `-${r.amount}`, 'taken');
    this.audio.play('hurt');
    this.player.model.playAction('hit');
    this.hud.flashDamage();
    // retaliate automatically if idle and nothing targeted
    if (!this.target) this.select(m);
    if (this.hp <= 0) this._die(m);
    this._pushStats();
  }

  _killed(m) {
    const exp = expForKill(m.def.exp, m.level, this.stats.level);
    const lvBefore = this.char.level;
    const gained = grantExp(this.char, exp);
    this.hud.system(`${m.def.name} (Lv ${m.level}) defeated. +${exp} EXP.`, 'notice');
    this.hud.floatText(this._v.copy(m.pos).setY(m.pos.y + m.height + 0.6).clone(), `+${exp} EXP`, 'exp');
    if (this.target === m) { this.target = null; this.attacking = false; this.hud.setTarget(null); }
    this._dropBag(m, rollLoot(m.key, this.rng));
    this.onKill?.(m);
    this.audio.play('kill');
    if (gained) this._levelUp(lvBefore);
    this.recalc(false);
    this.onChange?.();
  }

  _levelUp(from) {
    this.recalc(true);
    this.hp = this.stats.maxHP; this.mp = this.stats.maxMP;
    this._pillar(this.player.pos);
    this.audio.play('levelUp');
    this.hud.banner(`Level ${this.char.level}`, 'Your strength grows');
    this.hud.system(`Level up! ${from} → ${this.char.level}. HP and MP fully restored.`, 'levelup');
    // milestone rewards every 5 levels (configured in logic/config.js)
    for (let lv = from + 1; lv <= this.char.level; lv++) {
      const r = levelRewards(lv); if (!r) continue;
      this.char.gold += r.gold;
      const got = r.items.filter(([k, n]) => addItem(this.char, k, n) < n).map(([k, n]) => `${n}× ${ITEMS[k].name}`);
      this.hud.system(`Level ${lv} milestone reward: ${r.gold} gold${got.length ? `, ${got.join(', ')}` : ''}.`, 'loot');
      this.hud.setGold(this.char.gold);
    }
    if (this.char.level >= LEVEL_CAP) this.hud.system(`You have reached the level cap (${LEVEL_CAP}).`, 'notice');
    this._pushStats();
  }

  _die(killer) {
    this.hp = 0;
    this.player.dead = true; this.player.enabled = false; this.player.setMoveTarget(null);
    this.player.model.setDead(true);
    this.attacking = false; this.select(null);
    const lost = deathPenalty(this.char);
    this.audio.play('death');
    this.hud.system(`You were slain by ${killer.def.name}.${lost ? ` Lost ${lost} EXP.` : ''}`, 'error');
    this._pushStats();
    this.onDeath?.(killer, lost);
  }

  resurrect() {
    this.player.dead = false; this.player.enabled = true;
    this.player.model.setDead(false);
    this.hp = Math.round(this.stats.maxHP * 0.5); this.mp = Math.round(this.stats.maxMP * 0.5);
    this.combatT = 99;
    this._pillar(this.player.pos, '#bfe8ff', 1.6, 0.8);
    this._pushStats();
  }

  // ---------------------------------------------------------------- frame
  update(dt) {
    const p = this.player;
    this.swingT = Math.max(0, this.swingT - dt);
    for (const k in this.cds) this.cds[k] = Math.max(0, this.cds[k] - dt);
    if (this.buffs.length) {
      let expired = false;
      for (const b of this.buffs) { b.t -= dt; if (b.t <= 0) { expired = true; this.hud.system(`${b.name} has worn off.`); } }
      if (expired) { this.buffs = this.buffs.filter((b) => b.t > 0); this.recalc(false); }
    }
    this.potionCd = Math.max(0, this.potionCd - dt);
    this.combatT += dt;

    if (p.inputMoving) { this.attacking = false; this.queued = null; this.lootTarget = null; }
    if (this.target && this.target.state === 'dead') { this.target = null; this.attacking = false; this.hud.setTarget(null); }

    // auto-attack: approach, face, swing
    if (this.attacking && this.target && !p.dead) {
      const m = this.target, d = Math.hypot(m.pos.x - p.pos.x, m.pos.z - p.pos.z);
      const range = (this.queued ? this.queued.range : this.range) + m.radius;
      if (d > range) {
        if (!p.moveTarget || p.moveTarget.distanceTo(m.pos) > 1) p.setMoveTarget(m.pos, { silent: true });
        else p.moveTarget.copy(m.pos);
      } else {
        if (p.moveTarget) p.setMoveTarget(null);
        p.faceTowards(m.pos, dt);
        if (this.swingT <= 0 && !p.model.action) { this.swingT = SWING_INTERVAL[this.char.archetype]; this._playerAttack(); }
      }
    }
    // walking to a loot bag
    if (this.lootTarget) {
      if (!this.bags.includes(this.lootTarget)) this.lootTarget = null;
      else if (this.lootTarget.pos.distanceTo(p.pos) < 1.8) { p.setMoveTarget(null); this._collect(this.lootTarget); }
    }
    // pending hits
    for (let i = this.pendingHits.length - 1; i >= 0; i--) {
      const h = this.pendingHits[i]; h.t -= dt;
      if (h.t <= 0) { this.pendingHits.splice(i, 1); h.arrow ? this._fireArrow(h) : this._resolveHit(h); }
    }
    // arrows home in on their target
    for (let i = this.arrows.length - 1; i >= 0; i--) {
      const a = this.arrows[i], m = a.h.monster;
      const tgt = this._v.copy(m.pos).setY(m.pos.y + m.height * 0.6);
      const dir = tgt.sub(a.obj.position), d = dir.length();
      if (m.state === 'dead' || d < 0.5) { if (m.state !== 'dead') this._resolveHit(a.h); a.obj.removeFromParent(); this.arrows.splice(i, 1); continue; }
      dir.divideScalar(d);
      a.obj.position.addScaledVector(dir, Math.min(d, ARROW_SPEED * dt));
      a.obj.lookAt(a.obj.position.clone().add(dir));
    }
    // regeneration (faster out of combat)
    if (!p.dead) {
      const ooc = this.combatT > 6;
      const rest = this.restBonus > 0 && ooc ? 3 : 1;   // campfire rest
      if (this.restBonus > 0) this.restBonus -= dt;
      const before = [Math.ceil(this.hp), Math.floor(this.mp)];
      this.hp = Math.min(this.stats.maxHP, this.hp + this.stats.maxHP * (ooc ? 0.025 : 0.002) * rest * dt);
      this.mp = Math.min(this.stats.maxMP, this.mp + this.stats.maxMP * (ooc ? 0.03 : 0.006) * rest * dt);
      if (before[0] !== Math.ceil(this.hp) || before[1] !== Math.floor(this.mp)) this._pushStats();
    }
    // bags expire
    for (const b of this.bags.slice()) { b.ttl -= dt; if (b.ttl <= 0) this._removeBag(b); }
    // fx
    for (let i = this.fx.length - 1; i >= 0; i--) {
      const f = this.fx[i]; f.t += dt; const k = Math.min(1, f.t / f.life);
      f.update(k, dt);
      if (k >= 1) { f.obj.removeFromParent(); f.obj.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); }); this.fx.splice(i, 1); }
    }
    // target ring
    if (this.target) {
      const m = this.target;
      this.ring.visible = true;
      this.ring.position.set(m.pos.x, m.pos.y + 0.06, m.pos.z);
      this.ring.scale.setScalar(m.radius * 1.4 + 0.3);
      this.ringMesh.material.color.set(m.def.aggressive || m.inCombat ? '#ff5a3c' : '#ffd24a');
      this.ring.rotation.y += dt;
    } else this.ring.visible = false;
    this.hud.setHotbar(this.hotbarState());
  }

  /** Monsters currently fighting the player (for music / HUD). */
  get inCombat() { return this.combatT < 6; }

  dispose() {
    [...this.bags].forEach((b) => this._removeBag(b));
    this.arrows.forEach((a) => a.obj.removeFromParent()); this.arrows = [];
    this.fx.forEach((f) => f.obj.removeFromParent()); this.fx = [];
    this.ring.removeFromParent();
  }
}

export { MONSTERS };
