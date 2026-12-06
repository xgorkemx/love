// Town NPCs: models, idle behaviour, quest markers, name plates and picking.
import * as THREE from 'three';
import { h } from '../utils.js';
import { CharacterModel } from '../characters.js';
import { QUESTS, questState, turnInNpc } from '../logic/quests.js';

export const NPCS = {
  rustam: {
    name: 'Rustam', title: 'Caravan Master', x: 37, z: 9, yaw: -Math.PI / 2,
    look: { archetype: 'western', gender: 'male', hair: 3, hairColor: 5, face: 3 },
    greet: 'The road to the west is long, and the sands remember every caravan they swallowed. What do you need, friend?',
  },
  meilan: {
    name: 'Mei Lan', title: 'Apothecary', x: -8, z: 24, yaw: Math.PI / 2,
    look: { archetype: 'archer', gender: 'female', hair: 3, hairColor: 0, face: 2 },
    greet: 'Herbs from the oasis, teas from the eastern hills. Sit, rest — and buy something, please.',
    shop: { name: "Mei Lan's Remedies", sells: ['hpPotion', 'mpPotion'], buys: true },
  },
  bao: {
    name: 'Old Bao', title: 'Blacksmith', x: 8, z: 40, yaw: -Math.PI / 2,
    look: { archetype: 'western', gender: 'male', hair: 1, hairColor: 6, face: 3 },
    greet: 'Steel for the road. Show me your coin and I will show you an edge.',
    shop: { name: "Bao's Forge", gear: [1, 2, 3], buys: true },
  },
  han: {
    name: 'Captain Han', title: 'Gate Garrison', x: 6.5, z: 57, yaw: -Math.PI / 2,
    look: { archetype: 'eastern', gender: 'male', hair: 0, hairColor: 0, face: 1 },
    greet: 'Keep your blade sharp. The wilds beyond this gate have teeth.',
  },
  // ---- Dunhuang Gate outer districts (Phase 4)
  wen: {
    name: 'Keeper Wen', title: 'Storage Keeper', x: -135, z: 118, yaw: Math.PI,
    look: { archetype: 'eastern', gender: 'male', hair: 1, hairColor: 5, face: 3 },
    greet: 'Every crate in this quarter is numbered and every number is in my ledger. Leave what you cannot carry.',
    storage: true,
  },
  yue: {
    name: 'Yue the Gatekeeper', title: 'Portal Attendant', x: 104, z: 72, yaw: Math.PI / 2,
    look: { archetype: 'archer', gender: 'female', hair: 3, hairColor: 7, face: 2 },
    greet: 'The jade portal answers to those who have walked the road. Step onto the dais and choose your destination.',
    portal: 'dunhuang',
  },
  lin: {
    name: 'Mother Lin', title: 'Innkeeper', x: 128, z: 140, yaw: Math.PI / 2,
    look: { archetype: 'archer', gender: 'female', hair: 2, hairColor: 5, face: 3 },
    greet: 'Nine bells, nine rooms, and the best noodles on the Silk Road. Rest by any campfire in the wilds and you will heal twice as fast.',
    shop: { name: 'Inn of the Nine Bells', sells: ['hpPotion', 'mpPotion'], buys: true },
  },
  tieshan: {
    name: 'Tie Shan', title: 'Armorsmith', x: -150, z: -142, yaw: Math.PI / 2,
    look: { archetype: 'western', gender: 'male', hair: 0, hairColor: 1, face: 1 },
    greet: 'Bao makes fine starter steel. I make steel for people who intend to survive the Qilian Pass.',
    shop: { name: "Tie Shan's Forge", gear: [2, 3, 4], buys: true },
  },
  xiaohe: {
    name: 'Xiao He', title: 'Herbalist', x: -98, z: 4, yaw: Math.PI / 2,
    look: { archetype: 'archer', gender: 'female', hair: 1, hairColor: 2, face: 2 },
    greet: 'Herbs grow wild in every meadow and forest outside the walls — bring me some and I will pay well.',
    shop: { name: "Xiao He's Herbs", sells: ['hpPotion', 'mpPotion'], buys: true },
  },
  ayla: {
    name: 'Ayla', title: 'Caravan Scout', x: 166, z: -9, yaw: -Math.PI / 2,
    look: { archetype: 'archer', gender: 'female', hair: 2, hairColor: 3, face: 1 },
    greet: 'I have walked every road out of this city. East to Aurelion, north to the pines, west into the dunes. Ask me anything.',
  },
  // ---- Aurelion
  aldric: {
    name: 'Captain Aldric', title: 'Aurelion Guard', x: 1462, z: 74, yaw: -Math.PI / 2,
    look: { archetype: 'western', gender: 'male', hair: 1, hairColor: 4, face: 0 },
    greet: 'Welcome to Aurelion. Keep the peace inside these walls, and you will find the road beyond them has work for a blade.',
  },
  osric: {
    name: 'Osric', title: 'Banker of Aurelion', x: 1380, z: 70, yaw: Math.PI,
    look: { archetype: 'western', gender: 'male', hair: 1, hairColor: 5, face: 2 },
    greet: 'The Bank keeps the same ledgers as the storehouses of Dunhuang. Your goods are safe with us — and reachable from either city.',
    storage: true,
  },
  brenna: {
    name: 'Brenna', title: 'Master Smith', x: 1372, z: -50, yaw: Math.PI,
    look: { archetype: 'western', gender: 'female', hair: 2, hairColor: 6, face: 1 },
    greet: 'Frost steel, ember steel, sun steel. Bring coin and a strong arm.',
    shop: { name: "Brenna's Smithy", gear: [4, 5, 6], buys: true },
  },
  elise: {
    name: 'Elise', title: 'Alchemist', x: 1510, z: 70, yaw: Math.PI,
    look: { archetype: 'archer', gender: 'female', hair: 3, hairColor: 4, face: 2 },
    greet: 'Tinctures, salves and draughts. Mind the green one, it bites.',
    shop: { name: "Elise's Alchemy", sells: ['hpPotion', 'mpPotion'], buys: true },
  },
  maelis: {
    name: 'Scholar Maelis', title: 'Cathedral Archivist', x: 1464, z: -56, yaw: 0,
    look: { archetype: 'eastern', gender: 'female', hair: 3, hairColor: 0, face: 0 },
    greet: 'The archive holds records of every age of this land. The peaks, the basin, the citadel of the sun — all of it has a story.',
  },
  vesna: {
    name: 'Vesna', title: 'Portal Attendant', x: 1436, z: 52, yaw: Math.PI / 2,
    look: { archetype: 'western', gender: 'female', hair: 3, hairColor: 7, face: 2 },
    greet: 'The portal stands ready. Choose where it should carry you.',
    portal: 'aurelion',
  },
};

// Ambient townsfolk walk back and forth along city avenues; guards stand at the gates.
const WALK_SEGMENTS = [
  [[0, 82], [0, 176]], [[82, 0], [176, 0]], [[-82, 0], [-176, 0]], [[0, -82], [0, -176]], [[96, 70], [140, 70]], [[-150, 112], [-118, 112]], [[30, 100], [30, 175]], [[-40, 100], [-40, 170]],
  [[1450, 16], [1450, 140]], [[1450, -18], [1450, -50]], [[1312, 0], [1438, 0]], [[1462, 0], [1590, 0]], [[1508, -30], [1560, -30]], [[1390, 40], [1430, 40]],
];
function townsfolkLook(i) {
  const r = (k) => Math.abs(Math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1;
  return { archetype: ['eastern', 'western', 'archer'][Math.floor(r(1) * 3)], gender: r(2) < 0.5 ? 'male' : 'female', hair: Math.floor(r(3) * 4), hairColor: Math.floor(r(4) * 8), face: Math.floor(r(5) * 4) };
}
const EXTRA_MODELS = 18, EXTRA_IN = 70, EXTRA_OUT = 90;

export const TALK_RANGE = 3.6;

export class NpcManager {
  constructor(env, layer) {
    this.env = env; this.layer = layer;
    this.list = [];
    this._v = new THREE.Vector3();
    for (const [key, d] of Object.entries(NPCS)) {
      const model = new CharacterModel(d.look);
      model.setReveal(1e9);
      const y = env.heightfield.sample(d.x, d.z);
      model.group.position.set(d.x, y, d.z);
      model.group.rotation.y = d.yaw;
      env.scene.add(model.group);
      env.collision.addCircle(d.x, d.z, 0.55, 'npc');
      const plate = h('div', { class: 'npc-plate' }, h('div', { class: 'mk' }), h('div', { class: 'nm' }, d.name), h('div', { class: 'tt' }, `<${d.title}>`));
      this.list.push({ key, def: d, model, pos: new THREE.Vector3(d.x, y, d.z), yaw: d.yaw, plate, marker: '' });
    }
    this.env.mapFeatures.npcs = this.list.map((n) => ({ x: n.pos.x, z: n.pos.z, name: n.def.name }));
    // guards + walkers: logic records for all, models only for the nearest few
    this.extras = [];
    for (const g of env.guards || []) this.extras.push({ kind: 'guard', pos: new THREE.Vector3(g.x, env.heightfield.sample(g.x, g.z), g.z), yaw: g.yaw, look: { archetype: g.western ? 'western' : 'eastern', gender: 'male', hair: 0, hairColor: 0, face: 1 }, model: null });
    WALK_SEGMENTS.forEach((seg, si) => {
      for (let k = 0; k < 2; k++) {
        const i = si * 2 + k, off = (k ? 2.6 : -2.6);
        const horiz = seg[0][1] === seg[1][1], a = new THREE.Vector3(seg[0][0] + (horiz ? 0 : off), 0, seg[0][1] + (horiz ? off : 0)), b = new THREE.Vector3(seg[1][0] + (horiz ? 0 : off), 0, seg[1][1] + (horiz ? off : 0));
        const t0 = (i * 0.37) % 1;
        this.extras.push({ kind: 'walker', a, b, dir: k ? 1 : -1, wait: 0, pos: a.clone().lerp(b, t0), yaw: 0, look: townsfolkLook(i + 3), speed: 1.2 + (i % 5) * 0.08, model: null });
      }
    });
  }

  _updateExtras(dt, p) {
    const hf = this.env.heightfield;
    let live = this.extras.filter((e) => e.model).length;
    for (const e of this.extras) {
      if (e.kind === 'walker') {
        if (e.wait > 0) e.wait -= dt;
        else {
          const tgt = e.dir > 0 ? e.b : e.a, dx = tgt.x - e.pos.x, dz = tgt.z - e.pos.z, d = Math.hypot(dx, dz);
          if (d < 0.5) { e.dir = -e.dir; e.wait = 2 + Math.random() * 6; }
          else { const st = Math.min(d, e.speed * dt); e.pos.x += dx / d * st; e.pos.z += dz / d * st; e.yaw = Math.atan2(dx, dz); }
        }
      }
      const dist = Math.hypot(e.pos.x - p.x, e.pos.z - p.z);
      if (!e.model && dist < EXTRA_IN && live < EXTRA_MODELS) { e.model = new CharacterModel(e.look); e.model.setReveal(1e9); this.env.scene.add(e.model.group); live++; }
      else if (e.model && dist > EXTRA_OUT) { e.model.dispose(); e.model.group.removeFromParent(); e.model = null; live--; }
      if (!e.model) continue;
      e.pos.y = hf.sample(e.pos.x, e.pos.z);
      e.model.group.position.copy(e.pos); e.model.group.rotation.y = e.yaw;
      e.model.setAnimation(e.kind === 'walker' && e.wait <= 0 ? 'walk' : 'idle');
      e.model.group.visible = dist < 80;
      if (e.model.group.visible) e.model.update(dt);
    }
  }

  attach() { this.list.forEach((n) => this.layer.append(n.plate)); }
  detach() { this.list.forEach((n) => n.plate.remove()); }

  /** Quest marker for an NPC: '!' available, '?' ready to hand in, '?grey' in progress. */
  markerFor(char, key) {
    let mark = '';
    for (const id of Object.keys(QUESTS)) {
      const st = questState(char, id), q = QUESTS[id];
      if (st === 'complete' && turnInNpc(id) === key) return '?';
      if (st === 'available' && q.giver === key) mark = '!';
      if (!mark && st === 'active' && turnInNpc(id) === key) mark = '?grey';
    }
    return mark;
  }

  pick(ray) {
    let best = null, bt = Infinity;
    for (const n of this.list) {
      const c = this._v.copy(n.pos); c.y += 1;
      const oc = ray.origin.clone().sub(c), b = oc.dot(ray.direction), disc = b * b - (oc.lengthSq() - 0.8 * 0.8);
      if (disc < 0) continue; const t = -b - Math.sqrt(disc);
      if (t > 0 && t < bt) { bt = t; best = n; }
    }
    return best;
  }

  nearest(p, range = TALK_RANGE) {
    let best = null, bd = range;
    for (const n of this.list) { const d = n.pos.distanceTo(p); if (d < bd) { bd = d; best = n; } }
    return best;
  }

  update(dt, player, camera, char) {
    this._updateExtras(dt, player.pos);
    const W = this.layer.clientWidth, H = this.layer.clientHeight, p = this._v;
    for (const n of this.list) {
      const d = n.pos.distanceTo(player.pos);
      // turn to face a nearby player, otherwise drift back to the post
      const want = d < 7 ? Math.atan2(player.pos.x - n.pos.x, player.pos.z - n.pos.z) : n.def.yaw;
      let diff = want - n.yaw; diff = Math.atan2(Math.sin(diff), Math.cos(diff));
      n.yaw += diff * (1 - Math.exp(-4 * dt));
      n.model.group.rotation.y = n.yaw;
      n.model.group.visible = d < 90;
      if (n.model.group.visible) n.model.update(dt);
      // plate + marker
      const m = this.markerFor(char, n.key);
      if (m !== n.marker) {
        n.marker = m;
        const mk = n.plate.firstChild;
        mk.textContent = m ? m[0] : ''; mk.classList.toggle('grey', m === '?grey');
      }
      if (d > 45) { n.plate.style.display = 'none'; continue; }
      p.copy(n.pos); p.y += 2.35; p.project(camera);
      if (p.z > 1) { n.plate.style.display = 'none'; continue; }
      n.plate.style.display = '';
      n.plate.style.transform = `translate(${(p.x * 0.5 + 0.5) * W}px, ${(-p.y * 0.5 + 0.5) * H}px) translate(-50%, -100%)`;
      n.plate.style.opacity = d > 30 ? String(1 - (d - 30) / 15) : '1';
    }
  }
}
