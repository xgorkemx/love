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
};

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
    const W = this.layer.clientWidth, H = this.layer.clientHeight, p = this._v;
    for (const n of this.list) {
      const d = n.pos.distanceTo(player.pos);
      // turn to face a nearby player, otherwise drift back to the post
      const want = d < 7 ? Math.atan2(player.pos.x - n.pos.x, player.pos.z - n.pos.z) : n.def.yaw;
      let diff = want - n.yaw; diff = Math.atan2(Math.sin(diff), Math.cos(diff));
      n.yaw += diff * (1 - Math.exp(-4 * dt));
      n.model.group.rotation.y = n.yaw;
      n.model.group.visible = d < 110;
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
