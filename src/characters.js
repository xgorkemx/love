// Procedural character models (rigged with nested groups), animation, and the
// character stage that shows them on the hall dais with a materialize effect.
import * as THREE from 'three';
import * as T from './textures.js';
import { clamp, damp, easeOutCubic, Emitter } from './utils.js';
import { disposeObject } from './scene.js';

// ============================================================ data
export const ARCHETYPES = {
  eastern: {
    key: 'eastern', name: 'Blade Warden', race: 'Eastern', faction: 'Eastern Empire', crest: '刀', genders: ['male', 'female'],
    desc: 'Disciplined guardians of the caravan roads. Wardens pair a straight jian with a lacquered round shield and fight with patient, flowing footwork.',
    stats: { STR: 16, INT: 9, DEX: 12, VIT: 15 },
    equipment: [
      ['Weapon', 'Jade-Tassel Jian', 'rare'], ['Shield', 'Cloudspiral Round Shield', 'fine'], ['Chest', 'Crimson Lamellar Cuirass', 'rare'],
      ['Shoulder', 'Lacquered Pauldrons', 'fine'], ['Legs', 'Ink Silk Trousers', 'common'], ['Feet', 'Black Ox Boots', 'common'],
    ],
  },
  western: {
    key: 'western', name: 'Iron Knight', race: 'Western', faction: 'Western Kingdom', crest: '✦', genders: ['male', 'female'],
    desc: 'Heavily armoured knights sworn to escort merchant guilds across the steppe. Slow to tire, and nearly impossible to move once their kite shield is set.',
    stats: { STR: 17, INT: 8, DEX: 9, VIT: 18 },
    equipment: [
      ['Weapon', 'Greyfell Longsword', 'rare'], ['Shield', 'Azure Chevron Kite Shield', 'rare'], ['Chest', 'Tempered Plate Cuirass', 'epic'],
      ['Shoulder', 'Twin-Layer Pauldrons', 'fine'], ['Back', 'Cobalt Wool Cape', 'common'], ['Feet', 'Steel Sabatons', 'fine'],
    ],
  },
  archer: {
    key: 'archer', name: 'Wind Archer', race: 'Eastern', faction: 'Eastern Empire', crest: '弓', genders: ['male', 'female'],
    desc: 'Scouts of the dune passes. Archers wear light leather over a wind robe, strike from range with a willow recurve and vanish before the dust settles.',
    stats: { STR: 10, INT: 11, DEX: 19, VIT: 11 },
    equipment: [
      ['Weapon', 'Willow Recurve Bow', 'rare'], ['Back', 'Quiver of Swift Arrows', 'fine'], ['Chest', 'Hardened Leather Vest', 'fine'],
      ['Robe', 'Jade Wind Robe', 'rare'], ['Hands', 'Wrapped Bracers', 'common'], ['Feet', 'Trail Boots', 'common'],
    ],
  },
};

export const HAIRSTYLES = ['Topknot', 'Short Crop', 'Ponytail', 'Long Flowing'];
export const HAIR_COLORS = ['#17110e', '#3b2416', '#6b4423', '#a8783f', '#d9c28d', '#8c8c8c', '#7a231c', '#25324f'];
export const FACES = [
  { name: 'Stoic', skin: '#e2b48e', brow: 0.0 },
  { name: 'Fierce', skin: '#c8946a', brow: -0.28, scar: true },
  { name: 'Gentle', skin: '#f2cdaa', brow: 0.18 },
  { name: 'Veteran', skin: '#b27c55', brow: -0.1, beard: true },
];

export function defaultAppearance(archetype = 'eastern') {
  return { archetype, gender: 'male', hair: 0, hairColor: 0, face: 0 };
}

// ============================================================ shared textures (built once)
let TX = null;
function textures() {
  if (TX) return TX;
  const share = (t) => { t.userData.shared = true; return t; };
  const lam = T.lamellar({ plate: [150, 38, 28], lace: '#d9b45a', repeat: [2, 2] });
  const steel = T.metal({ color: [176, 180, 188], seed: 52 });
  TX = {
    lamMap: share(lam.map), lamBump: share(lam.bump),
    steelMap: share(steel.map), steelRough: share(steel.rough),
    redSilk: share(T.fabric({ color: [130, 26, 22], trim: '#d6ae5c', motif: 'clouds' })),
    inkSilk: share(T.fabric({ color: [30, 30, 42], seed: 33 })),
    blueWool: share(T.fabric({ color: [28, 46, 96], trim: '#c9a14a', seed: 35 })),
    chain: share(T.fabric({ color: [110, 112, 118], trim: '#55575c', motif: 'diamond', seed: 37 })),
    greenRobe: share(T.fabric({ color: [34, 98, 78], trim: '#d6ae5c', motif: 'clouds', seed: 39 })),
    beige: share(T.fabric({ color: [150, 130, 100], seed: 40 })),
    leather: share(T.leather({ color: [96, 60, 34] })),
    darkLeather: share(T.leather({ color: [40, 28, 22], seed: 62 })),
    shieldE: share(T.shieldEastern({})),
    shieldW: share(T.shieldWestern({})),
    hair: share(T.hairTexture({})),
  };
  return TX;
}

// ============================================================ model
const SHIELD_POSE = { shoulderX: -0.15, elbowX: -0.5, shoulderZ: 0.24 };

const BODY = {
  male:   { scale: 1.0, shoulder: 1.0, hip: 1.0, chest: 1.0, waist: 1.0 },
  female: { scale: 0.94, shoulder: 0.86, hip: 1.08, chest: 1.04, waist: 0.86 },
};

export class CharacterModel {
  constructor(appearance) {
    this.app = { ...defaultAppearance(), ...appearance };
    this.arch = ARCHETYPES[this.app.archetype] || ARCHETYPES.eastern;
    if (!this.arch.genders.includes(this.app.gender)) this.app.gender = this.arch.genders[0];
    this.clip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 10); // reveal plane (keeps y < constant)
    this.materials = [];
    this.group = new THREE.Group();
    this.group.name = 'character';
    this.anim = 'idle';
    this.walkBlend = 0;
    this.time = Math.random() * 10;
    this.walkTime = 0;      // gait phase clock (advances with animRate)
    this.animRate = 1;      // 1 = walk cadence; >1 for running
    this.lean = 0;          // forward lean (running)
    this.airborne = 0;      // 0..1 jump pose blend
    this.onStep = null;     // callback(footSide) when a foot plants
    this.action = null;     // one-shot overlay: { name, t, dur }
    this.deadBlend = 0; this.dead = false;
    this._lastStepSign = 1;
    this._build();
  }

  // ---------- material helper: every material is registered for clipping & disposal
  mat(params, kind = 'standard') {
    const m = kind === 'basic' ? new THREE.MeshBasicMaterial(params) : new THREE.MeshStandardMaterial(params);
    m.clippingPlanes = [this.clip];
    m.clipShadows = true;
    this.materials.push(m);
    return m;
  }

  mesh(geo, mat, parent, pos = [0, 0, 0], rot = [0, 0, 0], scale) {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(...pos); m.rotation.set(...rot);
    if (scale) Array.isArray(scale) ? m.scale.set(...scale) : m.scale.setScalar(scale);
    m.castShadow = true; m.receiveShadow = true;
    parent.add(m);
    return m;
  }

  /** Cylinder segment hanging downward from its parent's origin. */
  limb(parent, rTop, rBot, len, mat, seg = 12) {
    const g = new THREE.CylinderGeometry(rTop, rBot, len, seg);
    g.translate(0, -len / 2, 0);
    return this.mesh(g, mat, parent);
  }

  _build() {
    const tx = textures();
    const a = this.app, B = BODY[a.gender];
    const face = FACES[a.face % FACES.length];
    const hairColor = HAIR_COLORS[a.hairColor % HAIR_COLORS.length];

    // ---- palettes per archetype
    const M = {};
    M.skin = this.mat({ color: face.skin, roughness: 0.62 });
    M.hair = this.mat({ color: hairColor, map: tx.hair, roughness: 0.55, metalness: 0.05 });
    M.eyeW = this.mat({ color: '#f4efe6', roughness: 0.3 });
    M.iris = this.mat({ color: '#2a1a10', roughness: 0.2 });
    M.lip = this.mat({ color: '#9a4a40', roughness: 0.6 });
    M.gold = this.mat({ color: '#c99a45', metalness: 1, roughness: 0.38 });
    M.darkLeather = this.mat({ map: tx.darkLeather, roughness: 0.7 });
    M.leather = this.mat({ map: tx.leather, roughness: 0.72 });
    if (a.archetype === 'eastern') {
      M.torso = this.mat({ map: tx.lamMap, bumpMap: tx.lamBump, bumpScale: 2, roughness: 0.45, metalness: 0.25 });
      M.sleeve = this.mat({ map: tx.redSilk, roughness: 0.8 });
      M.forearm = this.mat({ color: '#b08440', metalness: 0.9, roughness: 0.35 });
      M.leg = this.mat({ map: tx.inkSilk, roughness: 0.85 });
      M.boot = M.darkLeather; M.hand = this.mat({ map: tx.darkLeather, roughness: 0.6 });
      M.skirt = M.torso;
      M.shoulder = this.mat({ color: '#7a1a12', map: tx.lamMap, roughness: 0.4, metalness: 0.35 });
    } else if (a.archetype === 'western') {
      M.steel = this.mat({ map: tx.steelMap, roughnessMap: tx.steelRough, metalness: 0.9, roughness: 0.5 });
      M.torso = M.steel; M.sleeve = this.mat({ map: tx.chain, roughness: 0.5, metalness: 0.6 });
      M.forearm = M.steel; M.leg = M.sleeve; M.boot = M.steel; M.hand = M.steel; M.shoulder = M.steel;
      M.cloth = this.mat({ map: tx.blueWool, roughness: 0.9, side: THREE.DoubleSide });
    } else {
      M.torso = this.mat({ map: tx.leather, roughness: 0.65 });
      M.robe = this.mat({ map: tx.greenRobe, roughness: 0.85, side: THREE.DoubleSide });
      M.sleeve = M.robe; M.forearm = this.mat({ map: tx.darkLeather, roughness: 0.7 });
      M.leg = this.mat({ map: tx.beige, roughness: 0.9 }); M.boot = M.leather; M.hand = this.mat({ map: tx.leather, roughness: 0.7 });
      M.skirt = M.robe; M.shoulder = M.torso;
    }
    this.M = M;

    // ---- skeleton
    const root = new THREE.Group(); this.group.add(root); root.scale.setScalar(B.scale);
    const hips = new THREE.Group(); hips.position.y = 0.98; root.add(hips);
    const spine = new THREE.Group(); spine.position.y = 0.06; hips.add(spine);
    const chest = new THREE.Group(); chest.position.y = 0.26; spine.add(chest);
    const neck = new THREE.Group(); neck.position.y = 0.27; chest.add(neck);
    const head = new THREE.Group(); head.position.y = 0.08; neck.add(head);
    const R = this.rig = { root, hips, spine, chest, neck, head };

    // pelvis + torso
    this.mesh(new THREE.SphereGeometry(0.16, 20, 14), M.leg, hips, [0, 0, 0], [0, 0, 0], [1.0 * B.hip, 0.75, 0.72]);
    const tprof = [[0.13, -0.02], [0.145 * B.waist, 0.08], [0.15 * B.waist, 0.17], [0.17 * B.chest, 0.28], [0.195 * B.chest, 0.38], [0.2, 0.45], [0.16, 0.52], [0.06, 0.56]]
      .map(([r, y]) => new THREE.Vector2(r, y));
    const torso = this.mesh(new THREE.LatheGeometry(tprof, 28), M.torso, spine, [0, -0.04, 0], [0, 0, 0], [1.12 * B.shoulder, 1, 0.7]);
    torso.name = 'torso';
    if (a.gender === 'female') {
      for (const s of [-1, 1]) this.mesh(new THREE.SphereGeometry(0.058, 16, 12), M.torso, spine, [s * 0.062, 0.33, 0.085], [0, 0, 0], [1, 0.85, 0.55]);
    }
    // belt
    this.mesh(new THREE.TorusGeometry(0.155, 0.025, 8, 28), a.archetype === 'archer' ? M.robe : M.darkLeather, hips, [0, 0.07, 0], [Math.PI / 2, 0, 0], [1.05 * B.hip, 0.72, 1]);
    this.mesh(new THREE.BoxGeometry(0.07, 0.06, 0.03), M.gold, hips, [0, 0.07, 0.115]);

    // neck + head
    this.limb(neck, 0.05, 0.055, 0.1, M.skin).position.y = 0.09;
    this._buildHead(head, face, M);
    this._buildHair(head, a.hair % HAIRSTYLES.length, M);

    // arms
    R.arm = {};
    for (const side of ['L', 'R']) {
      const s = side === 'L' ? 1 : -1; // character's left is +x (they face +z)
      const shoulder = new THREE.Group(); shoulder.position.set(s * 0.215 * B.shoulder, 0.44, 0); spine.add(shoulder);
      this.mesh(new THREE.SphereGeometry(0.065, 14, 10), M.sleeve, shoulder);
      this.limb(shoulder, 0.058, 0.048, 0.29, M.sleeve);
      const elbow = new THREE.Group(); elbow.position.y = -0.29; shoulder.add(elbow);
      this.mesh(new THREE.SphereGeometry(0.047, 12, 8), M.sleeve, elbow);
      this.limb(elbow, 0.048, 0.038, 0.26, M.forearm);
      const hand = new THREE.Group(); hand.position.y = -0.27; elbow.add(hand);
      this.mesh(new THREE.BoxGeometry(0.06, 0.09, 0.04), M.hand, hand, [0, -0.035, 0.005]);
      R.arm[side] = { shoulder, elbow, hand, s };
    }

    // legs
    R.leg = {};
    for (const side of ['L', 'R']) {
      const s = side === 'L' ? 1 : -1;
      const hip = new THREE.Group(); hip.position.set(s * 0.09 * B.hip, -0.02, 0); hips.add(hip);
      this.limb(hip, 0.085, 0.062, 0.46, M.leg);
      const knee = new THREE.Group(); knee.position.y = -0.46; hip.add(knee);
      this.mesh(new THREE.SphereGeometry(0.06, 12, 8), M.leg, knee);
      this.limb(knee, 0.062, 0.045, 0.44, M.boot);
      const foot = new THREE.Group(); foot.position.y = -0.45; knee.add(foot);
      this.mesh(new THREE.BoxGeometry(0.09, 0.07, 0.22), M.boot, foot, [0, -0.025, 0.05]);
      R.leg[side] = { hip, knee, foot, s };
    }

    this.extras = [];
    if (a.archetype === 'eastern') this._outfitEastern(M, B);
    else if (a.archetype === 'western') this._outfitWestern(M, B);
    else this._outfitArcher(M, B);

    // resting pose offsets
    this.pose = {
      armZ: a.archetype === 'western' ? 0.2 : 0.14,
      armX: a.archetype === 'archer' ? 0.05 : -0.18,
      elbowX: a.archetype === 'archer' ? -0.25 : -0.55,
    };
  }

  _buildHead(head, face, M) {
    const hm = this.mesh(new THREE.SphereGeometry(0.108, 28, 20), M.skin, head, [0, 0.11, 0], [0, 0, 0], [0.9, 1.1, 0.98]);
    hm.name = 'head';
    this.mesh(new THREE.SphereGeometry(0.07, 18, 12), M.skin, head, [0, 0.055, 0.022], [0, 0, 0], [0.95, 0.8, 1]); // jaw
    for (const s of [-1, 1]) {
      this.mesh(new THREE.SphereGeometry(0.022, 10, 8), M.skin, head, [s * 0.097, 0.11, 0.0], [0, 0, 0], [0.5, 1, 0.8]);
      const eye = this.mesh(new THREE.SphereGeometry(0.016, 12, 8), M.eyeW, head, [s * 0.037, 0.122, 0.088], [0, 0, 0], [1.2, 0.7, 0.6]);
      eye.castShadow = false;
      this.mesh(new THREE.SphereGeometry(0.0085, 10, 8), M.iris, head, [s * 0.037, 0.122, 0.097]).castShadow = false;
      const brow = this.mesh(new THREE.BoxGeometry(0.04, 0.009, 0.012), M.hair, head, [s * 0.038, 0.148, 0.097], [0, 0, s * face.brow + (face.brow < 0 ? 0 : 0)]);
      brow.rotation.z = -s * face.brow; brow.castShadow = false;
    }
    this.mesh(new THREE.ConeGeometry(0.013, 0.04, 8), M.skin, head, [0, 0.1, 0.108], [Math.PI / 2.4, 0, 0]);
    this.mesh(new THREE.BoxGeometry(0.034, 0.007, 0.01), M.lip, head, [0, 0.066, 0.094]).castShadow = false;
    if (face.scar) this.mesh(new THREE.BoxGeometry(0.006, 0.05, 0.006), this.mat({ color: '#8a4a3a', roughness: 0.8 }), head, [-0.058, 0.11, 0.079], [0, -0.5, 0.35]);
    if (face.beard) {
      if (this.app.gender === 'male') {
        this.mesh(new THREE.SphereGeometry(0.068, 16, 12, 0, Math.PI * 2, Math.PI * 0.45, Math.PI * 0.55), M.hair, head, [0, 0.07, 0.03], [0.25, 0, 0], [1, 1.25, 1]);
        this.mesh(new THREE.BoxGeometry(0.05, 0.01, 0.014), M.hair, head, [0, 0.078, 0.096]);
      } else {
        this.mesh(new THREE.OctahedronGeometry(0.012), this.mat({ color: '#c0182a', emissive: '#801020', emissiveIntensity: 0.6, roughness: 0.2, metalness: 0.3 }), head, [0, 0.165, 0.1]);
      }
    }
  }

  _buildHair(head, style, M) {
    const capGeo = new THREE.SphereGeometry(0.118, 28, 18, 0, Math.PI * 2, 0, Math.PI * (style === 1 ? 0.5 : 0.56));
    const cap = this.mesh(capGeo, M.hair, head, [0, 0.118, -0.006], [-0.32, 0, 0], [0.92, 1.12, 1.02]);
    cap.name = 'hairCap';
    this.hairParts = [];
    if (style === 0) { // topknot
      this.mesh(new THREE.SphereGeometry(0.045, 14, 10), M.hair, head, [0, 0.245, -0.03]);
      this.mesh(new THREE.TorusGeometry(0.03, 0.009, 6, 16), this.M.gold, head, [0, 0.225, -0.03], [Math.PI / 2, 0, 0]);
      this.mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.14, 6), this.M.gold, head, [0, 0.255, -0.03], [0, 0, Math.PI / 2]);
    } else if (style === 1) { // short crop with tufts
      for (let i = 0; i < 9; i++) {
        const ang = -0.9 + i * 0.22;
        this.mesh(new THREE.ConeGeometry(0.03, 0.06, 6), M.hair, head, [Math.sin(ang) * 0.08, 0.2, Math.cos(ang) * 0.055 + 0.01], [0.5 + Math.cos(ang) * 0.4, 0, -Math.sin(ang) * 0.6]);
      }
    } else if (style === 2) { // ponytail chain
      const tail = new THREE.Group(); tail.position.set(0, 0.17, -0.1); head.add(tail);
      this.mesh(new THREE.TorusGeometry(0.022, 0.008, 6, 12), this.M.gold, tail, [0, 0, 0], [0.3, 0, 0]);
      let parent = tail;
      for (let i = 0; i < 6; i++) {
        const seg = new THREE.Group(); seg.position.set(0, i === 0 ? 0 : -0.055, i === 0 ? -0.02 : -0.006); parent.add(seg);
        this.mesh(new THREE.SphereGeometry(0.034 - i * 0.004, 10, 8), M.hair, seg, [0, -0.02, 0], [0, 0, 0], [1, 1.6, 1]);
        this.hairParts.push(seg); parent = seg;
      }
    } else { // long flowing
      const back = new THREE.Group(); back.position.set(0, 0.16, -0.07); head.add(back);
      const g = new THREE.SphereGeometry(0.11, 20, 14, 0, Math.PI * 2, Math.PI * 0.3, Math.PI * 0.7);
      this.mesh(g, M.hair, back, [0, -0.17, -0.02], [0, 0, 0], [1.0, 2.3, 0.45]);
      this.hairParts.push(back);
      for (const s of [-1, 1]) this.mesh(new THREE.CapsuleGeometry(0.022, 0.16, 4, 8), M.hair, head, [s * 0.092, 0.03, 0.035], [0.1, 0, s * 0.08]);
    }
  }

  // ---------------------------------------------------------- outfits
  _skirtPanels(mat, { len = 0.42, width = 0.17, count = 4, flare = 0.14 } = {}) {
    const panels = [];
    const geo = new THREE.BoxGeometry(width, len, 0.025); geo.translate(0, -len / 2, 0);
    const spots = count === 4
      ? [[0.085, 0.11, 'L'], [-0.085, 0.11, 'R'], [0.085, -0.1, 'L'], [-0.085, -0.1, 'R']]
      : [[0.085, 0.11, 'L'], [-0.085, 0.11, 'R'], [0.085, -0.1, 'L'], [-0.085, -0.1, 'R'], [0.15, 0, 'L'], [-0.15, 0, 'R']];
    for (const [x, z, side] of spots) {
      const pivot = new THREE.Group(); pivot.position.set(x, 0.05, z); this.rig.hips.add(pivot);
      const m = this.mesh(geo, mat, pivot);
      if (Math.abs(z) < 0.01) { m.rotation.y = Math.PI / 2; }
      pivot.userData = { side, front: z > 0.01 ? 1 : z < -0.01 ? -1 : 0, baseX: z > 0 ? -flare : z < 0 ? flare : 0, baseZ: Math.abs(z) < 0.01 ? Math.sign(x) * flare : 0 };
      pivot.rotation.x = pivot.userData.baseX; pivot.rotation.z = pivot.userData.baseZ;
      panels.push(pivot);
    }
    this.panels = panels;
  }

  _pauldron(mat, trim, side, scale = 1, layers = 1) {
    const arm = this.rig.arm[side];
    const g = new THREE.Group(); g.position.set(arm.s * 0.02, 0.03, 0); arm.shoulder.add(g);
    for (let i = 0; i < layers; i++) {
      const r = 0.1 * scale - i * 0.012;
      const layer = new THREE.Group();
      layer.position.set(arm.s * (0.01 + i * 0.012), -i * 0.04, 0);
      layer.rotation.z = -arm.s * (0.35 + i * 0.18);
      g.add(layer);
      this.mesh(new THREE.SphereGeometry(r, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.5), mat, layer, [0, 0, 0], [0, 0, 0], [1.1, 0.8, 1.15]);
      this.mesh(new THREE.TorusGeometry(r, 0.008, 6, 28), trim, layer, [0, 0, 0], [Math.PI / 2, 0, 0], [1.1, 1.15, 1]);
    }
    return g;
  }

  _outfitEastern(M) {
    this._skirtPanels(M.skirt, { len: 0.44, count: 6 });
    this._pauldron(M.shoulder, M.gold, 'L', 1.05);
    this._pauldron(M.shoulder, M.gold, 'R', 1.05);
    // high collar + chest mirror plate
    this.mesh(new THREE.CylinderGeometry(0.075, 0.09, 0.07, 18, 1, true), M.sleeve, this.rig.spine, [0, 0.52, 0]);
    this.mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.012, 24), M.gold, this.rig.spine, [0, 0.3, 0.14], [Math.PI / 2, 0, 0]);
    // headband with flowing ties
    this.mesh(new THREE.TorusGeometry(0.104, 0.012, 6, 28), this.mat({ color: '#9a1c14', roughness: 0.7 }), this.rig.head, [0, 0.16, 0.0], [Math.PI / 2 - 0.25, 0, 0], [0.95, 1.05, 1]);
    // jian in right hand
    const sword = new THREE.Group(); this.rig.arm.R.hand.add(sword);
    sword.position.set(0, -0.05, 0.01); sword.rotation.set(2.55, 0, 0);
    this._sword(sword, { blade: 0.78, width: 0.034, steel: this.mat({ color: '#d8dde4', metalness: 1, roughness: 0.18 }), guard: M.gold, grip: this.mat({ color: '#2a0e08', roughness: 0.8 }), tassel: this.mat({ color: '#1f9a6e', roughness: 0.7 }) });
    // round shield on left forearm
    const sh = this._shieldMount();
    const rim = this.mat({ color: '#6a1a10', roughness: 0.5 });
    const face = this.mat({ map: textures().shieldE, roughness: 0.45, metalness: 0.15 });
    const discGeo = new THREE.CylinderGeometry(0.3, 0.3, 0.035, 40); discGeo.rotateX(Math.PI / 2);
    const disc = this.mesh(discGeo, [rim, face, rim], sh);
    disc.name = 'shield';
    this.mesh(new THREE.TorusGeometry(0.3, 0.018, 8, 48), M.gold, sh, [0, 0, 0.012]);
    const boss = new THREE.SphereGeometry(0.05, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2); boss.rotateX(Math.PI / 2);
    this.mesh(boss, M.gold, sh, [0, 0, 0.015]);
  }

  _outfitWestern(M) {
    // breastplate ridge & faulds
    this.mesh(new THREE.BoxGeometry(0.02, 0.32, 0.03), M.steel, this.rig.spine, [0, 0.28, 0.145]);
    for (let i = 0; i < 3; i++) this.mesh(new THREE.CylinderGeometry(0.175 + i * 0.012, 0.185 + i * 0.012, 0.06, 24, 1, true), M.steel, this.rig.hips, [0, 0.04 - i * 0.05, 0], [0, 0, 0], [1.05, 1, 0.78]);
    this._pauldron(M.steel, this.mat({ color: '#caa154', metalness: 1, roughness: 0.3 }), 'L', 1.15, 3);
    this._pauldron(M.steel, this.mat({ color: '#caa154', metalness: 1, roughness: 0.3 }), 'R', 1.15, 3);
    this.mesh(new THREE.CylinderGeometry(0.07, 0.1, 0.08, 18), M.steel, this.rig.spine, [0, 0.52, 0]); // gorget
    // knee cops
    for (const s of ['L', 'R']) this.mesh(new THREE.SphereGeometry(0.07, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), M.steel, this.rig.leg[s].knee, [0, 0, 0.02], [Math.PI / 2, 0, 0], [1, 1, 0.8]);
    // tabard front/back
    const tab = new THREE.PlaneGeometry(0.28, 0.62, 1, 6); tab.translate(0, -0.31, 0);
    const tabMat = this.mat({ map: textures().shieldW, roughness: 0.9, side: THREE.DoubleSide });
    const front = new THREE.Group(); front.position.set(0, 0.06, 0.15); this.rig.hips.add(front); this.mesh(tab, tabMat, front);
    const backT = new THREE.Group(); backT.position.set(0, 0.06, -0.14); this.rig.hips.add(backT); this.mesh(tab, M.cloth, backT);
    this.tabards = [front, backT];
    // cape
    const capeGeo = new THREE.PlaneGeometry(0.62, 1.22, 6, 12); capeGeo.translate(0, -0.61, 0);
    const cape = this.mesh(capeGeo, M.cloth, this.rig.spine, [0, 0.5, -0.15]);
    cape.castShadow = true;
    this.cape = { mesh: cape, base: capeGeo.attributes.position.array.slice() };
    // longsword
    const sword = new THREE.Group(); this.rig.arm.R.hand.add(sword);
    sword.position.set(0, -0.05, 0.01); sword.rotation.set(2.5, 0, 0);
    this._sword(sword, { blade: 0.92, width: 0.05, steel: this.mat({ color: '#e2e6ec', metalness: 1, roughness: 0.2 }), guard: M.steel, grip: M.darkLeather, cross: 0.24 });
    // kite shield
    const sh = this._shieldMount();
    const shape = new THREE.Shape();
    shape.moveTo(-0.22, 0.24); shape.quadraticCurveTo(0, 0.3, 0.22, 0.24); shape.lineTo(0.2, 0.02);
    shape.quadraticCurveTo(0.14, -0.3, 0, -0.5); shape.quadraticCurveTo(-0.14, -0.3, -0.2, 0.02); shape.closePath();
    const geo = new THREE.ExtrudeGeometry(shape, { depth: 0.03, bevelEnabled: true, bevelSize: 0.012, bevelThickness: 0.012, bevelSegments: 2, curveSegments: 16 });
    // planar UVs for the face
    const pos = geo.attributes.position, uv = geo.attributes.uv;
    for (let i = 0; i < pos.count; i++) uv.setXY(i, (pos.getX(i) + 0.24) / 0.48, (pos.getY(i) + 0.52) / 0.84);
    geo.translate(0, 0.02, -0.015);
    const kite = this.mesh(geo, this.mat({ map: textures().shieldW, roughness: 0.5, metalness: 0.2 }), sh);
    kite.name = 'shield';
  }

  _outfitArcher(M) {
    this._skirtPanels(M.robe, { len: 0.62, width: 0.19, count: 6, flare: 0.1 });
    // leather vest straps
    this.mesh(new THREE.BoxGeometry(0.035, 0.5, 0.02), M.darkLeather, this.rig.spine, [0.02, 0.27, 0.142], [0, 0, 0.55]);
    this.mesh(new THREE.BoxGeometry(0.035, 0.5, 0.02), M.darkLeather, this.rig.spine, [0.02, 0.27, -0.142], [0, 0, 0.55]);
    this._pauldron(M.torso, M.gold, 'L', 0.95);
    // sash
    this.mesh(new THREE.BoxGeometry(0.06, 0.32, 0.01), M.robe, this.rig.hips, [0.1, -0.08, 0.135], [0, 0, 0.1]);
    // quiver
    const q = new THREE.Group(); q.position.set(0.07, 0.3, -0.17); q.rotation.set(-0.12, 0, 0.45); this.rig.spine.add(q);
    this.mesh(new THREE.CylinderGeometry(0.055, 0.045, 0.5, 14), M.leather, q);
    this.mesh(new THREE.TorusGeometry(0.056, 0.01, 6, 16), M.gold, q, [0, 0.24, 0], [Math.PI / 2, 0, 0]);
    const shaft = this.mat({ color: '#8a6a3a', roughness: 0.8 }), fletch = this.mat({ color: '#e8e2d4', roughness: 0.9, side: THREE.DoubleSide });
    for (let i = 0; i < 7; i++) {
      const ax = (i % 3 - 1) * 0.022, az = (Math.floor(i / 3) - 1) * 0.02;
      this.mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.2, 5), shaft, q, [ax, 0.32, az]);
      this.mesh(new THREE.PlaneGeometry(0.02, 0.07), fletch, q, [ax, 0.39, az], [0, i, 0]);
    }
    // recurve bow in left hand
    const bow = new THREE.Group(); bow.position.set(0, -0.05, 0.02); bow.rotation.set(0.1, 0.0, 0.0); this.rig.arm.L.hand.add(bow);
    const pts = [];
    for (let i = 0; i <= 24; i++) { const s = -1 + (i / 24) * 2; pts.push(new THREE.Vector3(0, s * 0.66, -0.13 * (1 - s * s) + 0.06 * Math.pow(s, 4))); }
    const curve = new THREE.CatmullRomCurve3(pts);
    const wood = this.mat({ color: '#5a3418', roughness: 0.5, metalness: 0.1 });
    this.mesh(new THREE.TubeGeometry(curve, 48, 0.014, 6), wood, bow);
    this.mesh(new THREE.CylinderGeometry(0.022, 0.022, 0.13, 8), M.darkLeather, bow, [0, 0, -0.13]);
    for (const s of [-1, 1]) this.mesh(new THREE.SphereGeometry(0.016, 8, 6), M.gold, bow, [0, s * 0.66, 0.06]);
    const string = this.mesh(new THREE.CylinderGeometry(0.0025, 0.0025, 1.32, 4), this.mat({ color: '#efe6cc', roughness: 0.6 }), bow, [0, 0, 0.06]);
    string.castShadow = false;
    // headband & hair ribbon
    this.mesh(new THREE.TorusGeometry(0.104, 0.009, 6, 28), this.mat({ color: '#1f7a5c', roughness: 0.7 }), this.rig.head, [0, 0.165, 0.0], [Math.PI / 2 - 0.25, 0, 0], [0.95, 1.05, 1]);
    // arrow held loosely in the right hand
    const arrow = new THREE.Group(); arrow.position.set(0, -0.06, 0.02); arrow.rotation.set(2.9, 0, 0.2); this.rig.arm.R.hand.add(arrow);
    this.mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.62, 5), shaft, arrow, [0, 0.2, 0]);
    this.mesh(new THREE.ConeGeometry(0.012, 0.05, 6), this.mat({ color: '#c8ccd2', metalness: 1, roughness: 0.3 }), arrow, [0, 0.53, 0]);
    this.mesh(new THREE.PlaneGeometry(0.02, 0.07), fletch, arrow, [0, -0.07, 0]);
  }

  /**
   * Shield carrier on the left forearm. Shield geometry faces +z; this orients it so that,
   * in the resting pose, it faces forward-outward with its top pointing up.
   */
  _shieldMount() {
    const a = -(SHIELD_POSE.shoulderX + SHIELD_POSE.elbowX); // undo forearm pitch
    const rot = (v) => new THREE.Vector3(v.x, v.y * Math.cos(a) - v.z * Math.sin(a), v.y * Math.sin(a) + v.z * Math.cos(a));
    const z = rot(new THREE.Vector3(0.5, 0, 0.86)).normalize();
    const up = rot(new THREE.Vector3(0, 1, 0));
    const x = new THREE.Vector3().crossVectors(up, z).normalize();
    const y = new THREE.Vector3().crossVectors(z, x);
    const g = new THREE.Group();
    g.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z));
    g.position.set(0.075, -0.15, 0.0);
    this.rig.arm.L.elbow.add(g);
    return g;
  }

  _sword(g, { blade, width, steel, guard, grip, tassel, cross = 0.14 }) {
    this.mesh(new THREE.CylinderGeometry(0.016, 0.018, 0.17, 8), grip, g, [0, 0.0, 0]);
    this.mesh(new THREE.SphereGeometry(0.026, 10, 8), guard, g, [0, -0.1, 0]);
    this.mesh(new THREE.BoxGeometry(cross, 0.03, 0.045), guard, g, [0, 0.1, 0]);
    const bladeGeo = new THREE.BoxGeometry(width, blade, 0.009); bladeGeo.translate(0, blade / 2 + 0.115, 0);
    this.mesh(bladeGeo, steel, g);
    const tip = new THREE.ConeGeometry(width / 2, 0.08, 4); tip.rotateY(Math.PI / 4); tip.scale(1, 1, 0.25);
    this.mesh(tip, steel, g, [0, blade + 0.115 + 0.04, 0]);
    this.mesh(new THREE.BoxGeometry(0.004, blade * 0.9, 0.011), this.mat({ color: '#9aa2ad', metalness: 1, roughness: 0.35 }), g, [0, blade * 0.5 + 0.12, 0]);
    if (tassel) {
      const t = new THREE.Group(); t.position.y = -0.12; g.add(t);
      this.mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.08, 4), tassel, t, [0, -0.04, 0]);
      this.mesh(new THREE.ConeGeometry(0.02, 0.09, 8), tassel, t, [0, -0.12, 0], [Math.PI, 0, 0]);
      this.tassel = t;
    }
  }

  // ---------------------------------------------------------- appearance tweaks (no rebuild)
  setHairColor(index) {
    this.app.hairColor = index;
    this.M.hair.color.set(HAIR_COLORS[index % HAIR_COLORS.length]);
  }

  setAnimation(name) { this.anim = name === 'walk' ? 'walk' : 'idle'; }

  /** One-shot combat overlays: 'attack' | 'skill' | 'hit'. Returns the duration in seconds. */
  playAction(name, speed = 1) {
    const dur = ({ attack: 0.55, skill: 0.8, hit: 0.3 }[name] || 0.5) / speed;
    if (name === 'hit' && this.action && this.action.name !== 'hit') return dur; // never interrupt a swing
    this.action = { name, t: 0, dur };
    return dur;
  }
  setDead(d) { this.dead = d; if (d) this.action = null; }

  // ---------------------------------------------------------- animation
  update(dt) {
    this.time += dt;
    const t = this.time, R = this.rig, P = this.pose;
    this.walkBlend = damp(this.walkBlend, this.anim === 'walk' ? 1 : 0, 8, dt);
    const w = this.walkBlend, i = 1 - w;
    this.walkTime += dt * this.animRate;
    const ph = this.walkTime * 5.4;
    if (w > 0.5 && this.onStep) {
      const sgn = Math.sin(ph) >= 0 ? 1 : -1;
      if (sgn !== this._lastStepSign) { this._lastStepSign = sgn; this.onStep(sgn); }
    }
    const br = Math.sin(t * 1.7);

    // hips / spine
    R.hips.position.y = 0.98 - w * (0.03 - Math.abs(Math.cos(ph)) * 0.045) + i * br * 0.003;
    R.hips.position.x = i * Math.sin(t * 0.55) * 0.012;
    R.hips.rotation.y = w * Math.sin(ph) * 0.12;
    R.hips.rotation.z = i * Math.sin(t * 0.55) * 0.02;
    R.hips.rotation.x = 0; // base pose: overlays (death fall) blend from here every frame
    R.spine.rotation.y = -w * Math.sin(ph) * 0.18;
    R.spine.rotation.x = i * (0.015 * br) + w * 0.08;
    R.chest.scale.set(1, 1 + i * 0.006 * br, 1);
    R.head.rotation.y = i * Math.sin(t * 0.37) * 0.18;
    R.head.rotation.x = i * (Math.sin(t * 0.29) * 0.05 - 0.02) - w * 0.06;
    R.neck.rotation.z = i * Math.sin(t * 0.55) * -0.02;

    // legs
    for (const side of ['L', 'R']) {
      const L = R.leg[side];
      const o = side === 'L' ? 0 : Math.PI;
      const swing = Math.sin(ph + o);
      const idleStance = side === 'L' ? 0.04 : -0.03;
      L.hip.rotation.x = w * swing * 0.55 + i * idleStance;
      L.hip.rotation.z = i * L.s * 0.05;
      L.knee.rotation.x = w * Math.max(0, Math.sin(ph + o + 1.6)) * 0.95 + i * 0.03;
      L.foot.rotation.x = w * (Math.max(0, -swing) * -0.3 + 0.1) - L.knee.rotation.x * 0.2 * i;
    }
    // arms
    for (const side of ['L', 'R']) {
      const A = R.arm[side];
      const o = side === 'L' ? Math.PI : 0;
      const swing = Math.sin(ph + o);
      const holdsShield = side === 'L' && this.app.archetype !== 'archer';
      if (holdsShield) {
        A.shoulder.rotation.z = A.s * (SHIELD_POSE.shoulderZ + i * br * 0.01);
        A.shoulder.rotation.x = SHIELD_POSE.shoulderX + w * swing * 0.15 + i * Math.sin(t * 0.8) * 0.015;
        A.elbow.rotation.x = SHIELD_POSE.elbowX - w * 0.1;
      } else {
        A.shoulder.rotation.z = A.s * (P.armZ + i * br * 0.012);
        A.shoulder.rotation.x = P.armX + w * swing * 0.45 + i * Math.sin(t * 0.8 + o) * 0.02;
        A.elbow.rotation.x = P.elbowX + w * (Math.max(0, swing) * -0.35);
      }
      A.hand.rotation.x = 0.1;
    }
    // secondary motion
    if (this.panels) for (const p of this.panels) {
      const leg = R.leg[p.userData.side].hip.rotation.x;
      p.rotation.x = p.userData.baseX + (p.userData.front >= 0 ? Math.min(0, leg) : Math.max(0, leg)) * 0.85 + Math.sin(t * 2 + p.position.x * 10) * 0.015;
      p.rotation.z = p.userData.baseZ;
    }
    if (this.tabards) {
      const l = (R.leg.L.hip.rotation.x + R.leg.R.hip.rotation.x) * 0.5;
      this.tabards[0].rotation.x = Math.min(0, -Math.abs(R.leg.L.hip.rotation.x)) * 0.7 - 0.05 + l * 0.2;
      this.tabards[1].rotation.x = Math.max(0, Math.abs(R.leg.R.hip.rotation.x)) * 0.6 + 0.05;
    }
    if (this.cape) {
      const p = this.cape.mesh.geometry.attributes.position, b = this.cape.base;
      for (let k = 0; k < p.count; k++) {
        const x = b[k * 3], y = b[k * 3 + 1];
        const d = -y / 1.22; // 0 top → 1 bottom
        const wave = Math.sin(t * 2.2 + d * 4 + x * 3) * 0.03 + Math.sin(t * 3.7 + x * 7) * 0.012;
        p.setZ(k, -d * d * (0.12 + w * 0.32) - d * 0.06 + wave * d * (1 + w * 2));
        p.setX(k, x * (1 + d * 0.25));
      }
      p.needsUpdate = true; this.cape.mesh.geometry.computeVertexNormals();
    }
    if (this.hairParts?.length) {
      this.hairParts.forEach((h, k) => {
        h.rotation.x = Math.sin(t * 1.6 - k * 0.5) * 0.05 * (1 + w * 2) + (this.app.hair === 2 ? 0.08 : 0) + w * 0.12;
        h.rotation.z = Math.sin(t * 1.1 - k * 0.4) * 0.04;
      });
    }
    if (this.tassel) { this.tassel.rotation.x = Math.sin(t * 2.3) * 0.15 + w * Math.sin(ph) * 0.3; this.tassel.rotation.z = Math.cos(t * 1.7) * 0.1; }
    // running lean and jump tuck (world gameplay)
    R.spine.rotation.x += this.lean * 0.22;
    R.head.rotation.x -= this.lean * 0.12;
    // combat overlays
    const isArcher = this.app.archetype === 'archer';
    if (this.action) {
      const a = this.action; a.t += dt;
      const k = Math.min(1, a.t / a.dur);
      const env = Math.sin(Math.PI * Math.min(1, k * 1.15)); // in-out envelope
      const AR = R.arm.R, AL = R.arm.L;
      if (a.name === 'hit') {
        R.spine.rotation.x -= env * 0.28; R.head.rotation.x -= env * 0.2;
      } else if (isArcher) {
        // raise bow, draw string back, release near the end
        const draw = k < 0.7 ? k / 0.7 : 1 - (k - 0.7) / 0.3;
        AL.shoulder.rotation.x = AL.shoulder.rotation.x * (1 - env) + env * -1.5;
        AL.shoulder.rotation.z = AL.shoulder.rotation.z * (1 - env) + env * AL.s * 0.05;
        AL.elbow.rotation.x *= 1 - env;
        AR.shoulder.rotation.x = AR.shoulder.rotation.x * (1 - env) + env * -1.45;
        AR.elbow.rotation.x = AR.elbow.rotation.x * (1 - env) + env * -(0.6 + draw * 1.6);
        R.spine.rotation.y += env * 0.5; R.head.rotation.y -= env * 0.45;
        if (a.name === 'skill') R.spine.rotation.x -= env * 0.15;
      } else {
        // overhead wind-up then a diagonal cut
        const big = a.name === 'skill' ? 1.25 : 1;
        const wind = k < 0.4 ? k / 0.4 : 1, cut = k < 0.4 ? 0 : Math.min(1, (k - 0.4) / 0.25);
        const sx = -2.5 * big * wind + cut * 2.3 * big;
        AR.shoulder.rotation.x = AR.shoulder.rotation.x * (1 - env) + env * sx;
        AR.shoulder.rotation.z = AR.shoulder.rotation.z * (1 - env) + env * AR.s * (0.5 - cut * 0.45);
        AR.elbow.rotation.x = AR.elbow.rotation.x * (1 - env) + env * (-0.7 + cut * 0.6);
        R.spine.rotation.y += env * (0.35 - cut * 0.8) * big;
        R.spine.rotation.x += env * cut * 0.18;
        for (const side of ['L', 'R']) R.leg[side].hip.rotation.x += env * (side === 'L' ? -0.25 : 0.2); // lunge stance
      }
      if (k >= 1) this.action = null;
    }
    this.deadBlend = damp(this.deadBlend, this.dead ? 1 : 0, this.dead ? 4 : 6, dt);
    if (this.deadBlend > 0.001) {
      const d = this.deadBlend;
      R.hips.rotation.x = R.hips.rotation.x * (1 - d) - d * 1.45;
      R.hips.position.y = R.hips.position.y * (1 - d) + d * 0.2;
      for (const side of ['L', 'R']) { R.leg[side].hip.rotation.x *= 1 - d; R.leg[side].knee.rotation.x = R.leg[side].knee.rotation.x * (1 - d) + d * 0.3; R.arm[side].shoulder.rotation.x = R.arm[side].shoulder.rotation.x * (1 - d) - d * 0.4; }
    }
    if (this.airborne > 0.001) {
      const a = this.airborne;
      for (const side of ['L', 'R']) {
        const L = R.leg[side];
        L.hip.rotation.x = L.hip.rotation.x * (1 - a) + a * (side === 'L' ? -0.6 : 0.15);
        L.knee.rotation.x = L.knee.rotation.x * (1 - a) + a * (side === 'L' ? 1.1 : 0.5);
      }
    }
  }

  /** Reveal height in metres (characters are revealed bottom → top). */
  setReveal(h) { this.clip.constant = h; }

  dispose() {
    // geometries are unique per model; shared textures are flagged and skipped
    disposeObject(this.group);
    this.materials.forEach((m) => m.dispose());
  }
}

// ============================================================ stage
/**
 * Owns the character on the dais: swapping with a materialize effect,
 * drag-to-rotate with inertia, and animation mode.
 */
export class CharacterStage extends Emitter {
  constructor(engine, hallEnv, audio) {
    super();
    this.engine = engine; this.env = hallEnv; this.audio = audio;
    this.anchor = new THREE.Group(); this.anchor.position.y = 0.555; hallEnv.scene.add(this.anchor);
    this.current = null;
    this.outgoing = [];
    this.yaw = 0; this.yawVel = 0; this.dragging = false; this.enabled = false;
    this.anim = 'idle';
    this.sensitivity = 1;

    // glowing ring that travels with the reveal plane
    this.revealRing = new THREE.Mesh(
      new THREE.TorusGeometry(0.55, 0.02, 8, 64),
      new THREE.MeshBasicMaterial({ color: '#ffd890', transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }),
    );
    this.revealRing.rotation.x = Math.PI / 2;
    this.anchor.add(this.revealRing);
    this.flash = new THREE.PointLight('#ffd8a0', 0, 6, 2); this.flash.position.y = 1.2; this.anchor.add(this.flash);

    engine.updaters.add((dt) => this.update(dt));
    this._bindInput(engine.canvas);
  }

  _bindInput(canvas) {
    let lastX = 0;
    canvas.addEventListener('pointerdown', (e) => {
      if (!this.enabled || e.button !== 0) return;
      this.dragging = true; lastX = e.clientX; this.yawVel = 0;
      canvas.setPointerCapture(e.pointerId); canvas.classList.add('grabbing');
    });
    canvas.addEventListener('pointermove', (e) => {
      if (!this.dragging) return;
      const dx = e.clientX - lastX; lastX = e.clientX;
      const d = dx * 0.008 * this.sensitivity;
      this.yaw += d; this.yawVel = d / 0.016;
    });
    const end = (e) => {
      if (!this.dragging) return;
      this.dragging = false; canvas.classList.remove('grabbing');
      try { canvas.releasePointerCapture(e.pointerId); } catch { /* already released */ }
    };
    canvas.addEventListener('pointerup', end);
    canvas.addEventListener('pointercancel', end);
    canvas.addEventListener('wheel', (e) => {
      if (!this.enabled || !this.zoomEnabled) return;
      e.preventDefault();
      this.engine.rig.setZoom(this.engine.rig.zoomTarget - Math.sign(e.deltaY) * 0.12);
    }, { passive: false });
  }

  setEnabled(on, { zoom = true } = {}) {
    this.enabled = on; this.zoomEnabled = zoom;
    this.engine.canvas.classList.toggle('grab', on);
    if (!on) this.engine.rig.setZoom(0);
  }

  setAnimation(name) { this.anim = name; this.current?.model.setAnimation(name); }

  /** Show a character. mode: 'reveal' (materialize) | 'instant' */
  show(appearance, { mode = 'reveal', resetYaw = true } = {}) {
    if (this.current) {
      const old = this.current;
      old.state = 'out'; old.t = 0;
      this.outgoing.push(old);
    }
    if (!appearance) { this.current = null; return; }
    const model = new CharacterModel(appearance);
    model.setAnimation(this.anim);
    this.anchor.add(model.group);
    this.engine.renderer.localClippingEnabled = true;
    const entry = { model, state: mode === 'reveal' ? 'in' : 'idle', t: 0 };
    model.setReveal(mode === 'reveal' ? 0 : 10);
    if (mode === 'reveal') { this.audio?.play('materialize'); this.flash.intensity = 25; }
    this.current = entry;
    if (resetYaw) { this.yaw = mode === 'reveal' ? -0.6 : this.yaw; this.yawVel = mode === 'reveal' ? 1.2 : 0; }
    return model;
  }

  get model() { return this.current?.model || null; }

  update(dt) {
    // inertia + gentle settle back toward facing camera when idle
    if (!this.dragging) {
      this.yaw += this.yawVel * dt;
      this.yawVel = damp(this.yawVel, 0, 3.5, dt);
      if (Math.abs(this.yawVel) < 0.05) this.yaw = damp(this.yaw, Math.round(this.yaw / (Math.PI * 2)) * Math.PI * 2, 0.6, dt);
    }
    this.anchor.rotation.y = this.yaw;
    this.flash.intensity = damp(this.flash.intensity, 0, 3, dt);

    const cur = this.current;
    let ringH = -1, ringA = 0;
    if (cur) {
      cur.model.update(dt);
      if (cur.state === 'in') {
        cur.t += dt / 1.1;
        const k = easeOutCubic(clamp(cur.t, 0, 1));
        const h = k * 2.1;
        cur.model.setReveal(h);
        ringH = h; ringA = 1 - k * 0.6;
        cur.model.group.position.y = (1 - k) * -0.05;
        if (cur.t >= 1) { cur.state = 'idle'; cur.model.setReveal(10); }
      }
    }
    for (let i = this.outgoing.length - 1; i >= 0; i--) {
      const o = this.outgoing[i];
      o.model.update(dt);
      o.t += dt / 0.45;
      const k = clamp(o.t, 0, 1);
      o.model.setReveal(2.1 * (1 - k));
      o.model.group.scale.setScalar(1 - k * 0.04);
      if (!cur || cur.state !== 'in') { ringH = 2.1 * (1 - k); ringA = Math.max(ringA, 1 - k); }
      if (k >= 1) { o.model.dispose(); this.outgoing.splice(i, 1); }
    }
    this.revealRing.visible = ringH >= 0;
    if (ringH >= 0) {
      this.revealRing.position.y = ringH;
      this.revealRing.material.opacity = ringA;
      const s = 0.6 + Math.sin(ringH * 1.5) * 0.25;
      this.revealRing.scale.set(s, s, s);
    }
  }
}
