class_name Sites
## The places outside the walls (Outskirts builds them), shared with the
## terrain, which gives each a level pad with uneven edges, its own ground and
## a pool where it has one, and with the map, which labels them. Kept apart
## from Terrain and Outskirts so the three can use one another's constants.

## id, map label ("" = none), centre, radius, ground layer (-1 keeps the
## land's own), flatten weight, optional "y" (pad height), "pond" (radius of
## a pool below water level), "clear" (share of the radius kept free of trees).
const SITES := [
	{"id": "bandit_camp", "name": "Bandit Stockade", "x": -90.0, "z": 372.0, "r": 30.0, "ground": 6, "flat": 1.0},
	{"id": "caravan", "name": "", "x": 34.0, "z": 318.0, "r": 12.0, "ground": -1, "flat": 0.6},
	{"id": "kelan", "name": "Ruins of Kelan", "x": -455.0, "z": -95.0, "r": 46.0, "ground": 6, "flat": 0.9},
	{"id": "oasis", "name": "Crescent Oasis", "x": -350.0, "z": 95.0, "r": 46.0, "ground": 0, "flat": 1.0, "y": 3.4, "pond": 14.0},
	{"id": "shrine", "name": "Pinewind Shrine", "x": -62.0, "z": -378.0, "r": 30.0, "ground": 5, "flat": 1.0},
	{"id": "woodcutters", "name": "Woodcutters", "x": 70.0, "z": -238.0, "r": 22.0, "ground": 6, "flat": 1.0},
	{"id": "waystation", "name": "North Waystation", "x": -42.0, "z": -205.0, "r": 32.0, "ground": 6, "flat": 1.0},
	{"id": "village", "name": "Reedwater", "x": 272.0, "z": 305.0, "r": 46.0, "ground": 6, "flat": 0.9},
	{"id": "beacon_w", "name": "", "x": -480.0, "z": 30.0, "r": 12.0, "ground": 6, "flat": 1.0},
	{"id": "beacon_s", "name": "", "x": 5.0, "z": 470.0, "r": 12.0, "ground": 6, "flat": 1.0},
	{"id": "beacon_n", "name": "", "x": 28.0, "z": -300.0, "r": 13.0, "ground": 6, "flat": 1.0},
	{"id": "beacon_e", "name": "", "x": 415.0, "z": -50.0, "r": 12.0, "ground": 6, "flat": 1.0},
	{"id": "tusk", "name": "Tusk Wallow", "x": 230.0, "z": -200.0, "r": 30.0, "ground": 6, "flat": 1.0, "clear": 0.9},
	{"id": "moon", "name": "Moonfang Circle", "x": 480.0, "z": -150.0, "r": 26.0, "ground": -1, "flat": 1.0, "clear": 0.9},
	{"id": "nest", "name": "Matriarch's Nest", "x": 470.0, "z": -215.0, "r": 24.0, "ground": 6, "flat": 0.9, "clear": 0.5},
	{"id": "colossus", "name": "Colossus Arena", "x": 215.0, "z": 480.0, "r": 44.0, "ground": 2, "flat": 1.0, "clear": 1.0},
]
## Lowest pad height: every site stays dry above the region's water plane.
const PAD_MIN := 3.0             # Terrain.RIVER_Y + 1.8

## The site with this id.
static func site(id: String) -> Dictionary:
	for s: Dictionary in SITES:
		if s.id == id:
			return s
	return {}


## True where a site keeps the ground free of scattered trees and rocks.
static func clear_at(x: float, z: float) -> bool:
	for s: Dictionary in SITES:
		var r: float = s.r * float(s.get("clear", 0.8))
		if Vector2(x - s.x, z - s.z).length_squared() < r * r:
			return true
	return false
