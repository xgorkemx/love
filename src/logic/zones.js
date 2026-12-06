// World layout as pure data: cities, hunting zones (with level ranges and the
// species that spawn there), rivers, lakes and roads. The client builds terrain,
// spawns and the map from this, and the Phase 5 server will read the same file.
// Coordinates are metres; north is −z.

export const WORLD_BOUNDS = { x0: -800, x1: 2040, z0: -780, z1: 1560 };

export const CITIES = {
  dunhuang: {
    name: 'Dunhuang Gate', style: 'eastern', x: 0, z: 0, half: 185, start: true,
    portal: { x: 118, z: 80, arrive: { x: 118, z: 92, yaw: 0 } },
    desc: 'The great caravan capital of the east, gateway to the Silk Road.',
  },
  aurelion: {
    name: 'Aurelion', style: 'western', x: 1450, z: 0, half: 150, portalOpen: true,
    portal: { x: 1450, z: 60, arrive: { x: 1450, z: 72, yaw: 0 } },
    desc: 'A white-walled western citadel at the end of the long road.',
  },
};

// style: terrain look; species: [key, weight]; uniques: [key, x, z]
export const ZONES = [
  { id: 'meadows', name: 'Jade Meadows', x: 330, z: 60, r: 120, style: 'meadow', count: 30, species: [['boar', 0.6], ['fox', 0.4]], route: 'East Gate → Caravan Road', desc: 'Peaceful fields, streams and wooden bridges.' },
  { id: 'fringe', name: 'Dune Fringe', x: -330, z: 40, r: 115, style: 'desert', count: 28, species: [['jackal', 0.6], ['crawler', 0.4]], route: 'West Gate → Western Road', desc: 'Where the meadows give way to the singing sand.' },
  { id: 'ravine', name: 'Bandit Ravine', x: 30, z: 380, r: 105, style: 'canyon', count: 26, species: [['bandit', 0.55], ['banditArcher', 0.45]], route: 'South Gate → Ravine Trail', desc: 'Red canyons hiding a bandit camp.' },
  { id: 'pines', name: 'Whispering Pines', x: 300, z: -360, r: 125, style: 'forest', count: 28, species: [['wolf', 0.55], ['pineSpider', 0.45]], uniques: [['oldTusk', 380, -290]], route: 'Caravan Road → North Fork', desc: 'Old pine forest, hunter camps and a waterfall.' },
  { id: 'dunes', name: 'Singing Dunes', x: -600, z: -20, r: 135, style: 'desert', count: 28, species: [['scorpion', 0.6], ['sandGuardian', 0.4]], route: 'West Gate → Western Road → Kelan', desc: 'Deep desert around the buried city of Kelan.' },
  { id: 'ashwood', name: 'Ashen Wood', x: -40, z: -500, r: 125, style: 'darkforest', count: 28, species: [['shadowWolf', 0.5], ['cultist', 0.5]], uniques: [['matriarch', -70, -570]], route: 'North Gate → Ash Road', desc: 'A dark, burned forest and an abandoned village.' },
  { id: 'qilian', name: 'Qilian Pass', x: -440, z: -420, r: 115, style: 'mountain', count: 24, species: [['leopard', 0.55], ['passWarden', 0.45]], uniques: [['colossus', -480, -480]], route: 'West Gate → Pass Road', desc: 'A high mountain pass with a ruined temple.' },
  { id: 'moonwell', name: 'Moonwell Grotto', x: 470, z: -480, r: 34, style: 'forest', count: 0, species: [], uniques: [['moonfang', 470, -488]], hidden: true, route: 'Hidden — east of the waterfall', desc: 'A secret glade with a moonlit well.' },
  { id: 'willow', name: 'Willowford Vale', x: 770, z: 40, r: 130, style: 'meadow', count: 28, species: [['marshBoar', 0.5], ['reedStalker', 0.5]], route: 'Caravan Road → Jade River Bridge', desc: 'River valley around the village of Willowford.' },
  { id: 'copper', name: 'Copperhill Mines', x: 840, z: -370, r: 120, style: 'canyon', count: 26, species: [['mineRaider', 0.5], ['caveSpider', 0.5]], route: 'Willowford → Mine Road', desc: 'Mining camp and tunnels in the copper hills.' },
  { id: 'hazar', name: 'Fort Hazar Ruins', x: 860, z: 410, r: 120, style: 'ruins', count: 26, species: [['boneSoldier', 0.55], ['rubbleGolem', 0.45]], route: 'Willowford → Fort Road', desc: 'An ancient fortress where the dead still stand guard.' },
  { id: 'greywolf', name: 'Greywolf Highlands', x: 1130, z: -420, r: 130, style: 'mountain', count: 26, species: [['direWolf', 0.55], ['highlandBoar', 0.45]], route: 'Halfway Inn → Highland Path', desc: 'Windy highland valleys and wolf dens.' },
  { id: 'mirewood', name: 'Mirewood', x: 1140, z: 420, r: 130, style: 'swamp', count: 26, species: [['mireSpider', 0.5], ['bogHorror', 0.5]], route: 'Halfway Inn → Bog Causeway', desc: 'A cursed swamp forest.' },
  { id: 'hollow', name: "Hermit's Hollow", x: 1010, z: 600, r: 30, style: 'swamp', count: 0, species: [], hidden: true, route: 'Hidden — south of the Mirewood', desc: 'A hermit hid his treasures here.' },
  { id: 'frost', name: 'Frostspine Peaks', x: 1480, z: -510, r: 140, style: 'snow', count: 26, species: [['frostWolf', 0.5], ['iceGolem', 0.5]], route: 'Aurelion North Gate', desc: 'Snow-covered peaks above Aurelion.' },
  { id: 'ember', name: 'Ember Basin', x: 1500, z: 510, r: 140, style: 'volcanic', count: 26, species: [['magmaScorpion', 0.5], ['flameGolem', 0.5]], route: 'Aurelion South Gate', desc: 'Black ash fields and lava pools.' },
  { id: 'sunfall', name: 'Sunfall Citadel', x: 1830, z: 0, r: 140, style: 'citadel', count: 24, species: [['sunGuardian', 1]], uniques: [['sunColossus', 1900, 0]], minLevel: 50, route: 'Aurelion East Gate', desc: 'The endgame: ruins of a fallen sun temple.' },
  // ---- the south (Sections 40–41): farmland, the Great Ravine, the coast and the islands
  { id: 'farms', name: 'Dunhuang Farmlands', x: 260, z: 280, r: 95, style: 'farmland', count: 14, species: [['boar', 0.5], ['fox', 0.5]], route: 'Caravan Road → Farm Lane', desc: 'Fenced fields, barns and pastures that feed the capital.' },
  { id: 'gorge', name: 'Redstone Gorge', x: -190, z: 760, r: 110, style: 'ravine', count: 24, species: [['gorgeStalker', 0.55], ['redScorpion', 0.45]], route: "Ravine Road → Dragon's Throat → west branch", desc: 'A red side canyon with a waterfall and the Gorge Stair to the rim.' },
  { id: 'throat', name: "Dragon's Throat", x: 25, z: 860, r: 130, style: 'ravine', count: 30, species: [['marauder', 0.4], ['marauderArcher', 0.3], ['redGolem', 0.3]], uniques: [['kasgar', 34, 684]], route: 'South Gate → Ravine Trail → Ravine Road', desc: 'The great canyon: sixty-metre walls, the Throat River, natural arches and the marauder camp.' },
  { id: 'bridges', name: 'Hanging Bridges', x: 330, z: 790, r: 120, style: 'ravine', count: 26, species: [['plateauHyena', 0.5], ['ravineSpider', 0.5]], route: 'Rim Path → the plateau', desc: 'High plateau cut by a hanging valley; old bridges cross the chasm.' },
  { id: 'echo', name: 'Echo Grotto', x: -100, z: 1032, r: 26, style: 'ravine', count: 0, species: [], uniques: [['echoWyrm', -112, 1030]], hidden: true, route: "Hidden — a slot canyon west of Dustwater", desc: 'A roofed slot canyon where every sound returns.' },
  { id: 'saltcoast', name: 'Saltmere Coast', x: 860, z: 1110, r: 150, style: 'coast', count: 26, species: [['shoreCrab', 0.55], ['drowned', 0.45]], route: 'Fort Hazar → Salt Road, or the Coast Road', desc: 'Beaches, shipwrecks and the harbour town of Saltmere.' },
  { id: 'pearl', name: 'Pearl Strand', x: -470, z: 1190, r: 130, style: 'coast', count: 18, species: [['shoreCrab', 0.6], ['drowned', 0.4]], route: 'Ferry from Saltmere', desc: 'A long desert beach where the dunes meet the sea.' },
  { id: 'wrecks', name: 'Isle of Wrecks', x: 1000, z: 1420, r: 80, style: 'island', count: 22, species: [['corsair', 0.6], ['corsairGunner', 0.4]], uniques: [['captainVane', 1012, 1452]], route: 'Ferry from Saltmere (Lv 40+)', desc: 'A rocky island ringed by wrecks: the corsairs\' hideout.' },
  { id: 'verdant', name: 'Verdant Isle', x: 1720, z: 1430, r: 90, style: 'jungle', count: 22, species: [['islePanther', 0.5], ['jungleBrute', 0.5]], route: 'Ferry from Saltmere (Lv 50+)', desc: 'A large unexplored jungle island.' },
  { id: 'atoll', name: 'Palm Atoll', x: 560, z: 1430, r: 55, style: 'island', count: 0, species: [], route: 'Ferry from Saltmere (Lv 30+)', desc: 'White sand, palms and a buried chest.' },
  { id: 'smugglers', name: "Smuggler's Key", x: -300, z: 1440, r: 50, style: 'island', count: 0, species: [], hidden: true, route: 'Hidden — ferry from Pearl Strand', desc: 'A sandbar where smugglers hid their cargo.' },
];

// rivers flow from the first point to the last; width in metres
export const RIVERS = [
  { id: 'jade', name: 'Jade River', width: 18, depth: 3.2, pts: [[560, -800], [590, -500], [540, -250], [600, -60], [588, 120], [640, 330], [600, 560], [620, 800], [615, 960], [655, 1090], [652, 1235]] },
  { id: 'brook', name: 'Meadow Brook', width: 7, depth: 1.6, pts: [[372, -180], [360, -60], [420, 60], [470, 150], [540, 200], [606, 236]] },
  { id: 'aurel', name: 'Aurel River', width: 16, depth: 3, pts: [[1250, -800], [1270, -400], [1215, -120], [1222, 120], [1260, 400], [1240, 800], [1228, 950], [1196, 1060], [1186, 1160]] },
  { id: 'falls', name: 'Pine Falls', width: 6, depth: 1.4, pts: [[300, -505], [302, -470], [300, -432], [300, -400], [312, -360]] },
  // the Great Ravine (see logic/geography.js)
  { id: 'throat', name: 'Throat River', width: 7, depth: 1.4, pts: [[48, 590], [34, 650], [-4, 735], [10, 830], [36, 935], [72, 1022], [118, 1100], [140, 1200]] },
  { id: 'redfall', name: 'Redfall Stream', width: 5, depth: 1.1, pts: [[440, 712], [380, 766], [300, 821], [210, 881], [118, 921], [60, 934], [34, 942]] },
  { id: 'gorgeRun', name: 'Gorge Run', width: 5, depth: 1.1, pts: [[-262, 686], [-170, 746], [-90, 771], [-10, 786]] },
  { id: 'veil', name: 'Veil Falls', width: 5, depth: 1.2, pts: [[-170, 955], [-120, 962], [-70, 966], [-30, 964], [-6, 961], [14, 960]] },
];
export const LAKES = [
  { id: 'willowLake', name: 'Willow Lake', x: 790, z: 250, r: 46 },
  { id: 'fallsPool', name: 'Falls Pool', x: 300, z: -405, r: 16 },
  { id: 'moonwell', name: 'Moonwell', x: 470, z: -470, r: 7 },
];
// raised plateau the Pine Falls drop from
export const PLATEAUS = [{ x: 300, z: -480, r: 48, h: 16 }];

export const ROADS = [
  { id: 'caravan', name: 'Caravan Road', main: true, pts: [[190, 0], [300, 10], [450, 30], [592, 30], [700, 40], [850, 20], [1000, -20], [1150, 10], [1222, 0], [1298, 0]] },
  { id: 'west', name: 'Western Road', pts: [[-190, 0], [-330, 30], [-460, 10], [-560, -10]] },
  { id: 'pass', name: 'Pass Road', pts: [[-330, 30], [-400, -180], [-430, -360]] },
  { id: 'ash', name: 'Ash Road', pts: [[0, -190], [-20, -330], [-30, -450]] },
  { id: 'ravine', name: 'Ravine Trail', pts: [[0, 190], [20, 300], [30, 380]] },
  { id: 'northFork', name: 'North Fork', pts: [[300, 10], [290, -150], [250, -280], [260, -380]] },
  { id: 'mine', name: 'Mine Road', pts: [[700, 40], [760, -150], [820, -320]] },
  { id: 'fort', name: 'Fort Road', pts: [[700, 40], [760, 180], [840, 370]] },
  { id: 'highland', name: 'Highland Path', pts: [[1000, -20], [1060, -220], [1120, -400]] },
  { id: 'bog', name: 'Bog Causeway', pts: [[1000, -20], [1060, 200], [1130, 400]] },
  { id: 'frostRoad', name: 'Frost Road', pts: [[1450, -152], [1470, -330], [1480, -470]] },
  { id: 'emberRoad', name: 'Ember Road', pts: [[1450, 152], [1480, 330], [1500, 470]] },
  { id: 'sunRoad', name: 'Sun Road', pts: [[1602, 0], [1700, 0], [1790, 0]] },
  { id: 'farmLane', name: 'Farm Lane', pts: [[300, 10], [286, 120], [262, 226], [200, 300], [22, 302]] },
  { id: 'ravineRoad', name: 'Ravine Road', pts: [[30, 380], [48, 470], [64, 560], [48, 650], [14, 740], [30, 830], [52, 915]] },
  { id: 'mouthRoad', name: 'Throat Road', pts: [[52, 915], [84, 1010], [126, 1088]] },
  { id: 'coastRoad', name: 'Coast Road', pts: [[126, 1088], [260, 1134], [420, 1150], [560, 1152], [652, 1168], [780, 1172], [900, 1124], [1000, 1086], [1100, 1062]] },
  { id: 'saltRoad', name: 'Salt Road', pts: [[1100, 1062], [1090, 880], [1020, 700], [960, 560], [890, 460]] },
  { id: 'capeRoad', name: 'Cape Road', pts: [[1100, 1062], [1250, 1092], [1360, 1150], [1428, 1196]] },
];

// Small settlements and points of interest (built by the client, listed on the map)
export const SETTLEMENTS = [
  { id: 'willowford', name: 'Willowford', kind: 'village', x: 690, z: 115, rest: true },
  { id: 'outpost', name: 'Eastwatch Outpost', kind: 'outpost', x: 460, z: -12, rest: true },
  { id: 'hunters', name: "Hunters' Camp", kind: 'camp', x: 215, z: -262, rest: true },
  { id: 'banditCamp', name: 'Bandit Camp', kind: 'banditCamp', x: 40, z: 430 },
  { id: 'ashVillage', name: 'Abandoned Village', kind: 'ruinedVillage', x: 10, z: -455 },
  { id: 'kelan', name: 'Ruins of Kelan', kind: 'ruins', x: -610, z: -40 },
  { id: 'qilianTemple', name: 'Ruined Pass Temple', kind: 'ruins', x: -470, z: -430 },
  { id: 'mines', name: 'Copperhill Camp', kind: 'mine', x: 795, z: -300, rest: true },
  { id: 'halfway', name: 'Halfway Inn', kind: 'inn', x: 1000, z: 22, rest: true },
  { id: 'fishers', name: 'Lakeside Fishers', kind: 'fishing', x: 735, z: 255 },
  { id: 'hazarFort', name: 'Fort Hazar', kind: 'fortress', x: 870, z: 420 },
  { id: 'frostCamp', name: 'Frostspine Lodge', kind: 'camp', x: 1460, z: -330, rest: true },
  { id: 'sunfall', name: 'Sunfall Citadel', kind: 'citadel', x: 1840, z: 0 },
  { id: 'kasgarCamp', name: 'Marauder Camp', kind: 'banditCamp', x: 30, z: 680 },
  { id: 'dustwater', name: 'Dustwater (abandoned)', kind: 'ruinedVillage', x: 25, z: 962 },
  { id: 'rimwatch', name: 'Rimwatch Tower', kind: 'watchpost', x: 166, z: 706 },
  { id: 'saltmere', name: 'Saltmere Harbor', kind: 'harbor', x: 1108, z: 1066, rest: true },
  { id: 'cape', name: 'Cape Lantern', kind: 'lighthouse', x: 1442, z: 1214 },
  { id: 'wreckCove', name: 'Shipwreck Cove', kind: 'wreck', x: 772, z: 1200 },
  { id: 'pearlVillage', name: 'Pearl Strand Fishers', kind: 'fishvillage', x: -430, z: 1192, rest: true },
  { id: 'corsairDen', name: "Corsairs' Den", kind: 'pirateCamp', x: 996, z: 1430 },
];

export function zoneById(id) { return ZONES.find((z) => z.id === id); }

/** Hunting zone containing a point (smallest radius wins), or null. */
export function zoneAt(x, z) {
  let best = null;
  for (const zn of ZONES) {
    const d = Math.hypot(x - zn.x, z - zn.z);
    if (d < zn.r && (!best || zn.r < best.r)) best = zn;
  }
  return best;
}

export function cityAt(x, z, pad = 0) {
  for (const [id, c] of Object.entries(CITIES)) if (Math.abs(x - c.x) < c.half + pad && Math.abs(z - c.z) < c.half + pad) return id;
  return null;
}

/** Difficulty label of a level range relative to the player. */
export function difficulty(min, max, playerLevel) {
  if (playerLevel > max + 5) return { label: 'Trivial', cls: 'grey' };
  if (playerLevel >= min - 1 && playerLevel <= max + 5) return { label: playerLevel >= min ? 'Suitable' : 'Challenging', cls: playerLevel >= min ? 'green' : 'yellow' };
  if (playerLevel >= min - 4) return { label: 'Dangerous', cls: 'orange' };
  return { label: 'Deadly', cls: 'red' };
}
