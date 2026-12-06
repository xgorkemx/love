// Large-scale geography of the southern half of the continent (pure data, shared
// by the terrain, the map and — later — the server): the sea and its coastline,
// islands, the Great Ravine (a plateau cut by a network of terraced canyons),
// cliff paths that climb it, and the farmsteads of the countryside.
// Coordinates are metres; north is −z. Sea level is y = 0.

export const SEA_LEVEL = 0;

/** Coastline control points [x, z]: land is north of the line (smaller z). */
export const COAST = [
  [-860, 1300], [-620, 1265], [-420, 1225], [-250, 1215], [-80, 1200], [60, 1185], [130, 1150], [210, 1172],
  [360, 1205], [520, 1195], [650, 1215], [760, 1222], [900, 1180], [1010, 1135], [1100, 1112], [1190, 1140],
  [1290, 1180], [1380, 1240], [1440, 1262], [1520, 1218], [1650, 1196], [1820, 1222], [2100, 1262],
];
// stretches of steep rocky coast instead of beach: [x0, x1]
export const CLIFF_COAST = [[-200, 60], [1320, 1560], [1900, 2100]];

export const ISLANDS = [
  { id: 'wrecks', name: 'Isle of Wrecks', x: 1000, z: 1420, r: 88, h: 13, kind: 'rocky' },
  { id: 'atoll', name: 'Palm Atoll', x: 560, z: 1430, r: 58, h: 5, kind: 'tropical' },
  { id: 'gull', name: 'Gull Rock', x: 1300, z: 1385, r: 26, h: 24, kind: 'rock' },
  { id: 'smugglers', name: "Smuggler's Key", x: -300, z: 1440, r: 50, h: 8, kind: 'desert' },
  { id: 'verdant', name: 'Verdant Isle', x: 1720, z: 1430, r: 96, h: 20, kind: 'forest' },
  { id: 'twins', name: 'The Twins', x: 260, z: 1380, r: 18, h: 16, kind: 'rock' },
  { id: 'twins2', name: 'The Twins', x: 300, z: 1405, r: 15, h: 13, kind: 'rock' },
];

// ---------------------------------------------------------------- the Great Ravine
/** The plateau the canyons are cut into (an irregular ellipse). */
export const PLATEAU = { x: 120, z: 830, rx: 470, rz: 255, h: 56 };

/**
 * Canyons: centre polylines, floor height profile along the line ([t, h] pairs,
 * piecewise linear; a sharp step is a waterfall), half width of the flat floor
 * and the horizontal width of the terraced walls.
 */
export const CANYONS = [
  { id: 'throat', name: "Dragon's Throat", w: 26, wall: 46,
    pts: [[40, 470], [52, 560], [30, 650], [-10, 740], [8, 830], [30, 930], [70, 1020], [120, 1100], [140, 1175]],
    floor: [[0, 10], [0.3, 8], [0.62, 5], [0.85, 2.4], [1, -2]] },
  { id: 'gorge', name: 'Redstone Gorge', w: 20, wall: 40,
    pts: [[-290, 672], [-250, 690], [-170, 745], [-90, 770], [-14, 785]],
    floor: [[0, 19], [0.55, 17], [0.6, 11], [1, 7]] },
  { id: 'bridges', name: 'Hanging Bridges', w: 16, wall: 34,
    pts: [[470, 680], [450, 700], [380, 765], [300, 820], [210, 880], [118, 920], [42, 935]],
    floor: [[0, 27], [0.4, 25], [0.43, 16], [0.8, 14.5], [0.86, 14], [1, 13]] },
  { id: 'slot', name: 'Echo Slot', w: 6, wall: 20,
    pts: [[-12, 1010], [-70, 1035], [-125, 1030]],
    floor: [[0, 4], [1, 5]] },
];
/** Wide basins on the canyon floor (settlements, camps). */
export const BASINS = [
  { id: 'dustwater', x: 25, z: 960, r: 48, h: 4.2 },
  { id: 'kasgar', x: 30, z: 680, r: 34, h: 8.4 },
];
/** Free-standing rock pillars (hoodoos / buttes) on the canyon floors. */
export const PILLARS = [
  { x: 6, z: 955, r: 8, h: 30 }, { x: 52, z: 985, r: 5, h: 24 }, { x: 16, z: 720, r: 6, h: 22 },
  { x: -150, z: 752, r: 4, h: 18 }, { x: 90, z: 1060, r: 7, h: 26 }, { x: 360, z: 780, r: 4, h: 14 },
];
/** Natural rock arches spanning a canyon: ends on the rims (built as meshes). */
export const ARCHES = [
  { x: 18, z: 885, yaw: 0.25, span: 54, h: 36 },
  { x: -120, z: 760, yaw: 1.1, span: 40, h: 22 },
];
/** Old stone bridges across a canyon at rim height (broken = a gap in the middle). */
export const RIM_BRIDGES = [
  { x: 335, z: 802, yaw: 0.9, len: 46, broken: false, name: 'Hanging Bridge' },
  { x: 240, z: 862, yaw: 1.0, len: 44, broken: false, name: 'Rope Crossing' },
  { x: -5, z: 610, yaw: 1.4, len: 50, broken: true, name: 'Broken Bridge' },
  { x: 90, z: 1040, yaw: 0.6, len: 52, broken: true, name: 'Fallen Span' },
];
/**
 * Paths cut into the canyon walls: [x, z] polylines carved into the terrain as a
 * flat shelf `w` wide.
 */
export const CLIFF_PATHS = [
  { id: 'rimPath', name: 'Rim Path', w: 3.4, pts: [[14, 772], [80, 735], [142, 690]] },
  { id: 'goatPath', name: 'Goat Path', w: 3.2, pts: [[58, 978], [120, 1000], [188, 1004]] },
  { id: 'gorgeStair', name: 'Gorge Stair', w: 3.2, pts: [[-114, 778], [-150, 812], [-204, 852]] },
]; // walking height: a constant grade from the floor at the first point to the rim at the last

// ---------------------------------------------------------------- farmland
/** Farmsteads: a house, a barn, fenced fields and pens laid out from the seed. */
export const FARMS = [
  { id: 'greenhollow', name: 'Greenhollow Farm', x: 236, z: 236, yaw: 0.15, seed: 11, kind: 'mixed' },
  { id: 'millbrook', name: 'Millbrook Farm', x: 330, z: 300, yaw: -0.35, seed: 23, kind: 'crops' },
  { id: 'redbarn', name: 'Red Barn Ranch', x: 190, z: 330, yaw: 0.6, seed: 37, kind: 'livestock' },
  { id: 'saltfields', name: 'Saltmere Fields', x: 1010, z: 980, yaw: -0.1, seed: 51, kind: 'mixed' },
  { id: 'cliffside', name: 'Cliffside Croft', x: 1240, z: 1040, yaw: 0.4, seed: 63, kind: 'livestock' },
  { id: 'willowfields', name: 'Willow Fields', x: 610, z: 160, yaw: 0.3, seed: 77, kind: 'crops' },
];
export const FARMLAND = { x: 270, z: 270, r: 130 }; // gentle relief around the Dunhuang farms

/** Ferries between harbour docks (client travel like the portals; level-gated). */
export const FERRIES = [
  { id: 'saltmere', name: 'Saltmere Harbor', x: 1104, z: 1150, arrive: { x: 1104, z: 1128, yaw: 0 } },
  { id: 'wrecks', name: 'Isle of Wrecks', x: 1000, z: 1336, arrive: { x: 1000, z: 1350, yaw: Math.PI }, minLevel: 40 },
  { id: 'atoll', name: 'Palm Atoll', x: 560, z: 1376, arrive: { x: 560, z: 1392, yaw: Math.PI }, minLevel: 30 },
  { id: 'verdant', name: 'Verdant Isle', x: 1660, z: 1338, arrive: { x: 1668, z: 1356, yaw: Math.PI }, minLevel: 50 },
  { id: 'smugglers', name: "Smuggler's Key", x: -300, z: 1394, arrive: { x: -300, z: 1408, yaw: Math.PI }, minLevel: 42 },
  { id: 'pearl', name: 'Pearl Strand', x: -430, z: 1236, arrive: { x: -430, z: 1214, yaw: 0 } },
];
export const FERRY_RANGE = 6;

// ---------------------------------------------------------------- helpers (pure)
const lerp = (a, b, t) => a + (b - a) * t;

/** z of the coastline at x (piecewise linear between control points). */
export function coastZ(x) {
  const P = COAST;
  if (x <= P[0][0]) return P[0][1];
  for (let i = 0; i < P.length - 1; i++) if (x <= P[i + 1][0]) return lerp(P[i][1], P[i + 1][1], (x - P[i][0]) / (P[i + 1][0] - P[i][0]));
  return P[P.length - 1][1];
}

/** 0 (beach) .. 1 (cliff) for a coastal x. */
export function cliffiness(x) {
  let c = 0;
  for (const [a, b] of CLIFF_COAST) c = Math.max(c, Math.min(1, Math.max(0, Math.min(x - a, b - x) / 40)));
  return c;
}

/** Profile value along a polyline's [t, h] pairs. */
export function profile(P, t) {
  if (t <= P[0][0]) return P[0][1];
  for (let i = 0; i < P.length - 1; i++) if (t <= P[i + 1][0]) return lerp(P[i][1], P[i + 1][1], (t - P[i][0]) / (P[i + 1][0] - P[i][0]));
  return P[P.length - 1][1];
}

/** Precomputed segments for fast nearest-point queries. */
export function prepLine(pts) {
  const segs = [];
  let acc = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1], dx = bx - ax, dz = bz - az, L = Math.hypot(dx, dz);
    segs.push({ ax, az, dx, dz, L2: dx * dx + dz * dz, L, s0: acc, i });
    acc += L;
  }
  let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const [x, z] of pts) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
  return { segs, len: acc, bbox: [x0, x1, z0, z1] };
}

/** Nearest point: { d, t (0..1 along the whole line), i (segment), u (0..1 in segment) }. */
export function nearestOnLine(line, x, z) {
  let best = Infinity, bt = 0, bi = 0, bu = 0;
  for (const s of line.segs) {
    const u = Math.max(0, Math.min(1, ((x - s.ax) * s.dx + (z - s.az) * s.dz) / s.L2));
    const ex = x - (s.ax + s.dx * u), ez = z - (s.az + s.dz * u), d2 = ex * ex + ez * ez;
    if (d2 < best) { best = d2; bt = (s.s0 + s.L * u) / line.len; bi = s.i; bu = u; }
  }
  return { d: Math.sqrt(best), t: bt, i: bi, u: bu };
}

/** Ferry by id. */
export const ferryById = (id) => FERRIES.find((f) => f.id === id);
