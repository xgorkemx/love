class_name Terrain
extends Node3D
## Heightfield terrain of the sample region around Dunhuang Gate.
##
## Heights are generated once from noise plus hand-placed features (the walled
## city plateau, roads out of the four gates, the river, dunes in the west,
## mountains along the north and the edges). The mesh is split into chunks with
## a near and a far level of detail; collision is one HeightMapShape3D. Surface
## layers are blended in a shader from two control maps (8 PBR layers).

const CELL := 2.0
const CHUNK := 32             # cells per chunk side (64 m)
const HALF := 640.0           # the home region: a square 1280 m across, centred on Dunhuang
## The whole land: the home region plus the east (the ravine and Constantinople)
const X_MIN := -HALF
const X_MAX := 1600.0
const Z_MIN := -HALF
const Z_MAX := HALF
const WIDTH := X_MAX - X_MIN
const DEPTH := Z_MAX - Z_MIN
const NX := int(WIDTH / CELL) + 1
const NZ := int(DEPTH / CELL) + 1
const CITY_HALF := 138.0
const CITY_Y := 4.0
const LAYERS := ["grass", "steppe", "sand", "rock", "gravel", "paving", "dryground", "forest"]

## River polyline (x, z), flowing north to south east of the city.
const RIVER := [Vector2(300, -660), Vector2(320, -420), Vector2(290, -200), Vector2(330, 0), Vector2(310, 220), Vector2(350, 420), Vector2(330, 660)]
const RIVER_W := 16.0
const RIVER_Y := 1.2          # water surface height
## Brooks (x, z polylines, upstream first) that run from spring ponds through
## the green land into the river and the lakes. Narrower and shallower than
## the river; every road that crosses one has a stone bridge, and timber
## footbridges carry the field paths over them (see bridges()).
const STREAM_W := 7.0
const STREAMS := [
	# Pinewind Brook: from the spring lake below the pines east along the foothills
	[Vector2(-200, -222), Vector2(-150, -242), Vector2(-90, -262), Vector2(-40, -262), Vector2(5, -258),
		Vector2(48, -272), Vector2(100, -280), Vector2(150, -252), Vector2(200, -246), Vector2(258, -238), Vector2(296, -236)],
	# Willow Creek: joins the two lakes under the south road, then east to the river
	[Vector2(-42, 206), Vector2(0, 207), Vector2(36, 212), Vector2(70, 240), Vector2(120, 272), Vector2(170, 292),
		Vector2(215, 270), Vector2(255, 240), Vector2(318, 232)],
	# Ashen Run: from a spring in the eastern hills down to the marsh lake
	[Vector2(515, -84), Vector2(505, -28), Vector2(490, 30), Vector2(475, 80), Vector2(455, 112)],
	# Dune Spring: from the same spring lake south along the edge of the dunes
	[Vector2(-226, -205), Vector2(-205, -125), Vector2(-198, -40), Vector2(-200, 15), Vector2(-188, 100),
		Vector2(-172, 185), Vector2(-178, 262)],
]
## Spring and end ponds of the brooks (x, z, radius).
const STREAM_PONDS := [Vector3(-212, -216, 15.0), Vector3(515, -86, 11.0), Vector3(-178, 266, 17.0)]
## Timber footbridges where field paths cross the water: [stream index or -1
## for the river, a point near the crossing].
const FOOTBRIDGES := [[0, Vector2(-120, -252)], [1, Vector2(145, 282)], [-1, Vector2(345, 385)]]
## Roads: polylines (x, z) from the gates.
const ROADS := [
	[Vector2(0, -CITY_HALF), Vector2(10, -260), Vector2(-30, -420), Vector2(-20, -620)],
	[Vector2(0, CITY_HALF), Vector2(0, 260), Vector2(30, 420), Vector2(10, 640)],
	[Vector2(CITY_HALF, 0), Vector2(250, 10), Vector2(330, 2), Vector2(450, -30), Vector2(560, -30), Vector2(640, -14),
		Vector2(700, 14), Vector2(770, 22), Vector2(840, -6), Vector2(900, -44), Vector2(965, -52), Vector2(1030, -28),
		Vector2(1085, -6), Vector2(CITY2.x - CITY2_HALF, 0)],
	[Vector2(-CITY_HALF, 0), Vector2(-260, 20), Vector2(-420, -10), Vector2(-640, 0)],
]
const ROAD_W := 7.0
## The east: past the meadows the road enters the mountains through a narrow,
## dark ravine (cliffs 70-120 m high, a few wider hollows off the track) and
## comes out on the plateau of Constantinople, the walled Ottoman city.
const CITY2 := Vector2(1270, 0)
const CITY2_HALF := 130.0
const CITY2_Y := 10.0
const RAVINE := [Vector2(500, -32), Vector2(560, -30), Vector2(640, -14), Vector2(700, 14), Vector2(770, 22),
	Vector2(840, -6), Vector2(900, -44), Vector2(965, -52), Vector2(1030, -28), Vector2(1085, -6), Vector2(1150, 0)]
## Hollows off the ravine floor (x, z, radius): the hunting grounds.
const RAVINE_ROOMS := [Vector3(735, 52, 30.0), Vector3(860, -48, 34.0), Vector3(985, -98, 32.0), Vector3(1040, 34, 26.0)]
const RAVINE_FLOOR := 9.0
## Canal through the southern part of the city (east-west), between stone
## embankments; the region's water plane fills it.
const CANAL_Z := 78.0
const CANAL_HALF := 8.0        # bank line; the quays cover the outer 2.6 m
const CANAL_X := CITY_HALF - 10.0

var heights := PackedFloat32Array()
var ravine := PackedFloat32Array()   # 0..1 per grid point: how deep in the ravine (dark rock)
## The ravine's rock: darker and colder than the sunlit land (multiplies the layers)
## The open country round Constantinople (north, south and east of its walls):
## rolling grassland out to a rounded box, then the mountains again.
const PLAINS := Rect2(1150.0, -500.0, 370.0, 1000.0)
const RAVINE_TINT := Color(0.38, 0.36, 0.42)
var control_a: Image
var control_b: Image
var material: ShaderMaterial
var _noise := FastNoiseLite.new()
var _ridge := FastNoiseLite.new()
var _detail := FastNoiseLite.new()
var _warp := FastNoiseLite.new()   # bends the region borders so none runs straight
var _hill := FastNoiseLite.new()   # rounded foothills; peaks and saddles along the crests
var _vall := FastNoiseLite.new()   # (ridged) the V valleys and canyons that cut the ranges
var _cell := FastNoiseLite.new()   # (cellular distance) where the karst towers and buttes stand
var _cellv := FastNoiseLite.new()  # (cellular value) which cells hold one, and how tall
var _knoll := FastNoiseLite.new()  # (cellular distance) small rocky knolls in the foothills
var _knollv := FastNoiseLite.new()
var _site_h := PackedFloat32Array()  # pad height of each Outskirts site
## The relief's coarse maps (GRID m cells, bilinear): how far each point lies
## into the mountains from the nearest open land, how far out from them, and
## where the old ground must stay as it was (sites, monster grounds).
const GRID := 8.0
const GNX := int(WIDTH / GRID) + 1
const GNZ := int(DEPTH / GRID) + 1
var _depth := PackedFloat32Array()
var _foot := PackedFloat32Array()
var _keep := PackedFloat32Array()
## Places the rim mountains must leave open (Vector3(x, z, radius)): monster
## grounds and outskirts sites. Set before build(); the same on client and server.
var clearings: Array = []

## How far anything may walk: the rim mountains rise well inside this line and
## an invisible wall (and the server) hold everyone inside it.
const WALK_LIMIT := HALF - 36.0
const WALK_X_MAX := X_MAX - 36.0


## Whether (x, z) is inside the walkable land.
static func walkable(x: float, z: float) -> bool:
	return x > X_MIN + 36.0 and x < WALK_X_MAX and absf(z) < WALK_LIMIT


## 0..1: how deep into the ravine (x, z) lies (1 on its floor and walls,
## 0 out in the meadows or on Constantinople's plateau).
static func ravine_at(x: float, z: float) -> float:
	if x < 480.0 or x > 1200.0:
		return 0.0
	var d := line_dist(Vector2(x, z), RAVINE)
	for r: Vector3 in RAVINE_ROOMS:
		d = minf(d, maxf(Vector2(x - r.x, z - r.y).length() - r.z, 0.0))
	return smoothstep(500.0, 600.0, x) * (1.0 - smoothstep(30.0, 90.0, d)) * (1.0 - smoothstep(1090.0, 1150.0, x))


## Inside Constantinople's walls (with a margin, m).
static func in_city2(x: float, z: float, margin := 0.0) -> bool:
	return maxf(absf(x - CITY2.x), absf(z - CITY2.y)) < CITY2_HALF + margin


func build() -> void:
	var t0 := Time.get_ticks_msec()
	_noise.seed = 7
	_noise.frequency = 0.0022
	_noise.fractal_octaves = 4
	_ridge.seed = 11
	_ridge.noise_type = FastNoiseLite.TYPE_SIMPLEX
	_ridge.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	_ridge.frequency = 0.004
	_ridge.fractal_octaves = 4
	_detail.seed = 3
	_detail.frequency = 0.03
	_warp.seed = 19
	_warp.frequency = 0.0032
	_warp.fractal_octaves = 3
	_hill.seed = 23
	_hill.frequency = 0.006
	_hill.fractal_octaves = 3
	_vall.seed = 29
	_vall.noise_type = FastNoiseLite.TYPE_SIMPLEX
	_vall.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	_vall.frequency = 0.0042
	_vall.fractal_octaves = 2
	for c: FastNoiseLite in [_cell, _cellv, _knoll, _knollv]:
		c.noise_type = FastNoiseLite.TYPE_CELLULAR
		c.fractal_type = FastNoiseLite.FRACTAL_NONE
		c.cellular_jitter = 0.75
	_cell.seed = 31
	_cellv.seed = 31
	_cell.frequency = TOWER_FREQ
	_cellv.frequency = TOWER_FREQ
	_knoll.seed = 37
	_knollv.seed = 37
	_knoll.frequency = KNOLL_FREQ
	_knollv.frequency = KNOLL_FREQ
	for c: FastNoiseLite in [_cell, _knoll]:
		c.cellular_return_type = FastNoiseLite.RETURN_DISTANCE
	for c: FastNoiseLite in [_cellv, _knollv]:
		c.cellular_return_type = FastNoiseLite.RETURN_CELL_VALUE
	_relief_maps()
	_site_pads()
	_bake()
	print("terrain bake ", Time.get_ticks_msec() - t0, " ms")
	_build_material()
	_build_meshes()
	_build_collision()
	print("terrain total ", Time.get_ticks_msec() - t0, " ms")


# ------------------------------------------------------------------ height field
static func _seg_dist(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var t := clampf((p - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
	return p.distance_to(a + ab * t)


static func line_dist(p: Vector2, pts: Array) -> float:
	var d := INF
	for i in pts.size() - 1:
		d = minf(d, _seg_dist(p, pts[i], pts[i + 1]))
	return d


static var _stream_box: Array = []

## Distance from (p) to the nearest brook's centre line (INF beyond `reach`).
static func stream_dist(p: Vector2, reach := 120.0) -> float:
	if _stream_box.is_empty():
		for st: Array in STREAMS:
			var r := Rect2(st[0], Vector2.ZERO)
			for q: Vector2 in st:
				r = r.expand(q)
			_stream_box.append(r)
	var d := INF
	for k in STREAMS.size():
		if (_stream_box[k] as Rect2).grow(reach).has_point(p):
			d = minf(d, line_dist(p, STREAMS[k]))
	return d


## Distance to the nearest water course: the river or a brook.
static func water_dist(p: Vector2) -> float:
	return minf(line_dist(p, RIVER), stream_dist(p))


## Every bridge of the region, the same on client and server:
## {p: Vector2, dir: Vector2 (along the deck), kind: "river" | "stream" | "foot",
## span: metres between the banks it must clear, water: stream index or -1}.
static func bridges() -> Array:
	var out := []
	for road: Array in ROADS:
		for i in road.size() - 1:
			for j in RIVER.size() - 1:
				var hit = Geometry2D.segment_intersects_segment(road[i], road[i + 1], RIVER[j], RIVER[j + 1])
				if hit != null:
					out.append({"p": hit, "dir": (road[i + 1] - road[i]).normalized(), "kind": "river", "span": RIVER_W * 2.4, "water": -1})
			for k in STREAMS.size():
				var st: Array = STREAMS[k]
				for j in st.size() - 1:
					var hit = Geometry2D.segment_intersects_segment(road[i], road[i + 1], st[j], st[j + 1])
					if hit != null and out.all(func(o): return o.p.distance_to(hit) > 5.0):   # (a crossing on a joint counts once)
						out.append({"p": hit, "dir": (road[i + 1] - road[i]).normalized(), "kind": "stream", "span": 20.0, "water": k})
	for fb: Array in FOOTBRIDGES:
		var line: Array = RIVER if int(fb[0]) < 0 else STREAMS[int(fb[0])]
		var best := INF
		var at := Vector2.ZERO
		var along := Vector2.RIGHT
		for j in line.size() - 1:
			var q := Geometry2D.get_closest_point_to_segment(fb[1], line[j], line[j + 1])
			if q.distance_to(fb[1]) < best:
				best = q.distance_to(fb[1])
				at = q
				along = (line[j + 1] - line[j]).normalized()
		var river := int(fb[0]) < 0
		out.append({"p": at, "dir": Vector2(-along.y, along.x), "kind": "foot", "span": RIVER_W * 2.2 if river else 17.0, "water": int(fb[0])})
	return out


## The level of each outskirts site: the land's mean height round it (never
## below the water), or the site's own "y".
func _site_pads() -> void:
	_site_h.resize(Sites.SITES.size())
	for k in Sites.SITES.size():
		var s: Dictionary = Sites.SITES[k]
		if s.has("y"):
			_site_h[k] = s.y
			continue
		var sum := 0.0
		for i in 9:
			var o := Vector2.ZERO if i == 0 else Vector2(cos(i * TAU / 8.0), sin(i * TAU / 8.0)) * float(s.r) * 0.5
			sum += _raw_height(s.x + o.x, s.z + o.y, false).h
		_site_h[k] = maxf(sum / 9.0, Sites.PAD_MIN)


## 0..1: how far into the rim mountains (x, z) lies. The inner foot of the
## range wanders 120-200 m in and out with the bearing, the corners are
## rounded off, and valleys stay open round every clearing, so neither the
## land nor the map shows a square frame; only the outer ~100 m rise all the
## way round, up to the walk limit and past it.
func rim(x: float, z: float, wx := 0.0, wz := 0.0) -> float:
	if x > HALF:
		# the east: mountains everywhere (the ravine and the plateau are cut in later)
		return 1.0
	var cheb := maxf(absf(x), absf(z))
	var m := maxf(cheb, Vector2(x, z).length() * 0.82) + (wx + wz) * 0.35
	var a := atan2(z, x)
	var n := _warp.get_noise_2d(cos(a) * 230.0 + 900.0, sin(a) * 230.0 - 300.0)
	var foot := HALF - 175.0 - n * 150.0
	var e := smoothstep(foot, foot + 125.0, m)
	if e > 0.0:
		for c: Vector3 in clearings:
			var d := Vector2(x - c.x, z - c.y).length()
			e *= smoothstep(c.z, c.z + 70.0, d)
	return maxf(e, smoothstep(HALF - 110.0, HALF - 40.0, cheb))


func _raw_height(x: float, z: float, pads := true) -> Dictionary:
	var p := Vector2(x, z)
	var base := 6.0 + _noise.get_noise_2d(x, z) * 16.0 + _detail.get_noise_2d(x, z) * 0.6
	# region borders wander (up to ~55 m) instead of following straight lines
	var wx := _warp.get_noise_2d(x, z) * 55.0
	var wz := _warp.get_noise_2d(x + 731.0, z - 419.0) * 55.0
	# northern mountains and the rim of the region
	var north := smoothstep(-200.0, -560.0, z + wz * 0.8)
	var edge := rim(x, z, wx, wz)
	var mount := maxf(north * 0.9, edge)
	var r := (_ridge.get_noise_2d(x, z) * 0.5 + 0.5)
	# the old smooth humps: still the ground of every site and monster ground
	var old_mt := mount * (40.0 + r * 120.0)
	var road := INF
	for r2: Array in ROADS:
		road = minf(road, line_dist(p, r2))
	# the shaped ranges: rows of ridges, cliffs with ledges, karst towers, mesas
	var rl := _relief(x, z, wx, road, old_mt)
	# dunes west of the city
	# (only the far west is sand now: its edge has greened into grass and oases)
	var desert := smoothstep(-330.0, -440.0, x + wx) * (1.0 - north)
	var dunes := desert * (sin(x * 0.045 + sin(z * 0.02) * 2.0) * 3.5 + _noise.get_noise_2d(x * 2.0, z * 2.0) * 5.0 + 4.0)
	# barchan-like ridges: long sharp crests across the wind (from the west)
	var crest := 0.5 + 0.5 * sin(x * 0.028 + z * 0.009 + sin(z * 0.013 + x * 0.004) * 2.6 + wx * 0.02)
	dunes += desert * desert * (pow(crest, 3.0) * 7.0 - 1.5)
	# gentle meadows east
	var meadow := smoothstep(180.0, 260.0, x + wz * 0.8) * (1.0 - north) * (1.0 - smoothstep(560.0, 660.0, x))
	var meadow_h := 4.0 + _noise.get_noise_2d(x * 1.5, z * 1.5) * 9.0
	# the city plateau: flat inside the walls; outside, the slope back to the
	# land follows the distance to the walls (round at the corners) and
	# reaches out an uneven 35-100 m
	var out := Vector2(maxf(absf(x) - CITY_HALF - 2.0, 0.0), maxf(absf(z) - CITY_HALF - 2.0, 0.0)).length()
	var city := 1.0 - smoothstep(0.0, 68.0 + wx * 0.6, out)
	var inside := 1.0 - smoothstep(4.0, 10.0, out)     # paved ground: in the walls and a strip round them
	var canal := canal_mask(x, z)
	var rd := line_dist(p, RIVER)
	var sd := stream_dist(p)
	var lw := _low(base + rl.x + dunes, x, z, p, meadow, meadow_h, city, canal, rd, sd)
	var h := lw.x
	var bank := lw.y
	# roads: flatten towards a smoothed height
	var rw := 1.0 - smoothstep(ROAD_W * 0.5, ROAD_W * 0.5 + 6.0, road)
	rw *= smoothstep(RIVER_W * 0.5 + 12.0, RIVER_W * 0.5 + 22.0, rd)   # bridges span the river
	rw *= smoothstep(STREAM_W * 0.5 + 2.5, STREAM_W * 0.5 + 6.5, sd)   # and the brooks
	if rw > 0.0:
		var smooth := 6.0 + _noise.get_noise_2d(x, z) * 16.0
		smooth = lerpf(smooth, CITY_Y, city)
		smooth = lerpf(smooth, maxf(smooth, RIVER_Y + 1.5), bank)
		# the road keeps the height it always had (it ran over the old humps):
		# its bed is worked out from the old land, its shoulders meet the new
		var was := h
		if absf(rl.x - old_mt) > 0.001:
			was = _low(base + old_mt + dunes, x, z, p, meadow, meadow_h, city, canal, rd, sd).x
		h = lerpf(h, lerpf(was, maxf(smooth, RIVER_Y + 1.2), 0.85), rw)
	# outskirts sites: level pads with uneven edges, their own ground, a pool
	var site := 0.0
	var site_layer := -1
	if pads:
		for k in Sites.SITES.size():
			var s: Dictionary = Sites.SITES[k]
			var sr: float = s.r
			var d := p.distance_to(Vector2(s.x, s.z))
			if d > sr * 1.25:
				continue
			d += _warp.get_noise_2d(x * 4.0, z * 4.0) * sr * 0.22
			var w := (1.0 - smoothstep(sr * 0.55, sr, d)) * float(s.flat)
			h = lerpf(h, _site_h[k], w)
			if s.has("pond"):
				var pr: float = s.pond
				h = lerpf(h, RIVER_Y - 1.6, 1.0 - smoothstep(pr * 0.45, pr, d))
			var g := 1.0 - smoothstep(sr * 0.4, sr * 0.85, d)
			if int(s.ground) >= 0 and g > site:
				site = g
				site_layer = int(s.ground)
	# the east: the ravine and Constantinople's plateau
	var rav := 0.0
	var floor_w := 0.0
	var inside2 := 0.0
	if x > 470.0:
		var e := _east(x, z, h, wx)
		h = e.h
		rav = e.rav
		floor_w = e.floor
		inside2 = e.inside
		city = maxf(city, e.city)
		rw = maxf(rw * (1.0 - e.city), e.road)
	return {"h": h, "north": north, "edge": edge, "desert": desert, "meadow": meadow, "city": city, "inside": maxf(inside, inside2),
		"road": rw, "bank": bank, "rd": rd, "sd": sd, "canal": canal, "site": site, "site_layer": site_layer,
		"ravine": rav, "floor": floor_w, "mtn": rl.y * (1.0 - city), "mesa": rl.z}


## The lowland shaping that follows the mountains: the meadows, the city
## plateau and its canal, the river valley, the brooks and their ponds.
## Returns Vector2(height, bank weight).
func _low(h: float, x: float, z: float, p: Vector2, meadow: float, meadow_h: float, city: float, canal: float, rd: float, sd: float) -> Vector2:
	h = lerpf(h, meadow_h, meadow * 0.6)
	h = lerpf(h, CITY_Y, city)
	h = lerpf(h, RIVER_Y - 1.8, canal)
	# river valley
	var bank := 1.0 - smoothstep(RIVER_W * 0.5, RIVER_W * 0.5 + 40.0, rd)
	h = lerpf(h, minf(h, RIVER_Y + 2.5), bank)
	var bed := 1.0 - smoothstep(RIVER_W * 0.35, RIVER_W * 0.55, rd)
	h = lerpf(h, RIVER_Y - 2.2, bed)
	# brooks: a valley as wide as the land is high (gentle in the lowlands, a
	# ravine in the foothills), banks just above the water, a pebbly bed
	if sd < 120.0:
		var wide := 26.0 + clampf((h - RIVER_Y - 6.0) * 2.2, 0.0, 70.0)
		var sb := 1.0 - smoothstep(STREAM_W * 0.5, STREAM_W * 0.5 + wide, sd)
		h = lerpf(h, minf(h, RIVER_Y + 1.5 + _detail.get_noise_2d(x * 0.3, z * 0.3) * 0.4), sb)
		h = lerpf(h, RIVER_Y - 1.3, 1.0 - smoothstep(STREAM_W * 0.3, STREAM_W * 0.6, sd))
		bank = maxf(bank, sb)
	for pd: Vector3 in STREAM_PONDS:
		var dp := p.distance_to(Vector2(pd.x, pd.y))
		if dp < pd.z + 40.0:
			h = lerpf(h, minf(h, RIVER_Y + 1.5), 1.0 - smoothstep(pd.z, pd.z + 30.0, dp))
			h = lerpf(h, RIVER_Y - 1.6, 1.0 - smoothstep(pd.z * 0.45, pd.z, dp))
	return Vector2(h, bank)


# ------------------------------------------------------------------ the shaped ranges
## Cellular frequencies (1 / spacing in m) of the karst towers and the knolls.
const TOWER_FREQ := 0.005
const KNOLL_FREQ := 0.011

## Soft steps: flat ledges and short steep risers (`riser`: the share of each
## step that climbs), so cliffs climb in shelves and the strata read.
static func _terrace(h: float, step: float, riser: float) -> float:
	var s := h / step
	var k := floorf(s)
	return (k + smoothstep(1.0 - riser, 1.0, s - k)) * step


## The coarse maps the relief is shaped from, the same on client and server:
## which land is open (low ground, valleys round sites and monster grounds,
## the river, the roads, the ravine and Constantinople's plains), then how far
## each point lies into the mountains and how far out of them.
func _relief_maps() -> void:
	var n := GNX * GNZ
	var open := PackedByteArray()
	open.resize(n)
	_keep.resize(n)
	for gj in GNZ:
		var z := Z_MIN + gj * GRID
		for gi in GNX:
			var x := X_MIN + gi * GRID
			var p := Vector2(x, z)
			var k := 0.0
			for c: Vector3 in clearings:
				var d := Vector2(x - c.x, z - c.y).length()
				k = maxf(k, 1.0 - smoothstep(c.z * 1.15 + 4.0, c.z * 1.15 + 44.0, d))
			_keep[gj * GNX + gi] = k
			var wx := _warp.get_noise_2d(x, z) * 55.0
			var wz := _warp.get_noise_2d(x + 731.0, z - 419.0) * 55.0
			var north := smoothstep(-200.0, -560.0, z + wz * 0.8)
			var o := k > 0.5 or maxf(north * 0.9, rim(x, z, wx, wz)) < 0.3 or line_dist(p, RIVER) < 30.0
			if not o:
				for r2: Array in ROADS:
					if line_dist(p, r2) < 14.0:
						o = true
						break
			if not o and x > 470.0:
				o = PLAINS.grow(6.0).has_point(p) or (x < 1160.0 and line_dist(p, RAVINE) < 22.0)
				for r: Vector3 in RAVINE_ROOMS:
					o = o or Vector2(x - r.x, z - r.y).length() < r.z
			open[gj * GNX + gi] = 1 if o else 0
	_depth = _dist_map(open, 1)
	_foot = _dist_map(open, 0)


## Metres from every cell to the nearest cell whose `open` is `src` (two-pass chamfer).
static func _dist_map(open: PackedByteArray, src: int) -> PackedFloat32Array:
	var n := GNX * GNZ
	var d := PackedFloat32Array()
	d.resize(n)
	for k in n:
		d[k] = 0.0 if open[k] == src else 1e7
	var a := GRID
	var b := GRID * 1.41421
	for j in GNZ:
		for i in GNX:
			var k := j * GNX + i
			var v := d[k]
			if v == 0.0:
				continue
			if i > 0:
				v = minf(v, d[k - 1] + a)
			if j > 0:
				v = minf(v, d[k - GNX] + a)
				if i > 0:
					v = minf(v, d[k - GNX - 1] + b)
				if i < GNX - 1:
					v = minf(v, d[k - GNX + 1] + b)
			d[k] = v
	for j in range(GNZ - 1, -1, -1):
		for i in range(GNX - 1, -1, -1):
			var k := j * GNX + i
			var v := d[k]
			if v == 0.0:
				continue
			if i < GNX - 1:
				v = minf(v, d[k + 1] + a)
			if j < GNZ - 1:
				v = minf(v, d[k + GNX] + a)
				if i < GNX - 1:
					v = minf(v, d[k + GNX + 1] + b)
				if i > 0:
					v = minf(v, d[k + GNX - 1] + b)
			d[k] = v
	for k in n:
		if d[k] > 0.0:
			d[k] = minf(d[k] - GRID * 0.5, 5000.0)
	return d


## The three coarse maps at (x, z), bilinear: Vector3(depth, foot, keep).
func _maps_at(x: float, z: float) -> Vector3:
	var fx := clampf((x - X_MIN) / GRID, 0.0, GNX - 1.001)
	var fz := clampf((z - Z_MIN) / GRID, 0.0, GNZ - 1.001)
	var i := int(fx)
	var j := int(fz)
	var u := fx - i
	var v := fz - j
	var k := j * GNX + i
	var w00 := (1.0 - u) * (1.0 - v)
	var w10 := u * (1.0 - v)
	var w01 := (1.0 - u) * v
	var w11 := u * v
	return Vector3(
		_depth[k] * w00 + _depth[k + 1] * w10 + _depth[k + GNX] * w01 + _depth[k + GNX + 1] * w11,
		_foot[k] * w00 + _foot[k + 1] * w10 + _foot[k + GNX] * w01 + _foot[k + GNX + 1] * w11,
		_keep[k] * w00 + _keep[k + 1] * w10 + _keep[k + GNX] * w01 + _keep[k + GNX + 1] * w11)


## The mountains' share of the height at (x, z): Vector3(metres, how far into
## the ranges 0..1, how much of it is mesa land 0..1).
##
## Away from the open land the ranges climb in rows: each ridge a steep face
## towards the land with ledges up it, a longer back, a V valley, then the
## next row higher, crests rising to peaks and dipping to saddles along their
## length, V valleys cut across them. Out of the rows rise broad karst towers
## with near-vertical walls. In the west the rows give way to loess mesas:
## flat tops, stepped walls, canyons. In front of the ranges roll rounded
## green foothills with a few rocky knolls. Roads climb through passes; the
## ground of every site and monster ground stays as it was (`old_mt`).
func _relief(x: float, z: float, wx: float, road: float, old_mt: float) -> Vector3:
	var g := _maps_at(x, z)
	var depth := g.x
	var foot := g.y
	var keep := g.z
	var west := smoothstep(-370.0, -470.0, x + wx * 1.2)
	var mt := 0.0
	var v := _vall.get_noise_2d(x, z) * 0.5 + 0.5
	# foothills
	var fz := (1.0 - smoothstep(40.0, 200.0, foot)) * (1.0 - smoothstep(10.0, 90.0, depth))
	if depth <= 0.0:
		# the apron reaches out onto the open land
		var ap := 1.0 - smoothstep(0.0, 90.0, foot)
		mt += 16.0 * ap * ap * (1.0 - west * 0.5)
	if fz > 0.0:
		var hn := _hill.get_noise_2d(x, z) * 0.5 + 0.5
		mt += hn * hn * (3.0 - 2.0 * hn) * 20.0 * fz * (1.0 - west * 0.7)
		var kv := _knollv.get_noise_2d(x, z)
		if kv > 0.3:
			var kd := (_knoll.get_noise_2d(x, z) + 1.0) / KNOLL_FREQ
			var kr := 12.0 + 9.0 * fposmod(kv * 7.0, 1.0)
			var t := kd / kr
			if t < 1.0:
				var kh := 6.0 + 9.0 * fposmod(kv * 13.0, 1.0)
				mt += pow(1.0 - smoothstep(0.35, 1.0, t), 0.7) * kh * fz
		# lone buttes in the desert, stepped like the mesas
		if west > 0.3:
			var cv := _cellv.get_noise_2d(x * 2.3, z * 2.3)
			if cv > 0.1:
				var cd := (_cell.get_noise_2d(x * 2.3, z * 2.3) + 1.0) / (TOWER_FREQ * 2.3)
				var br := 20.0 + 14.0 * fposmod(cv * 7.0, 1.0)
				var t := cd / br
				if t < 1.0:
					var bh := 20.0 + 22.0 * fposmod(cv * 13.0, 1.0)
					var butte := _terrace((1.0 - smoothstep(0.72, 1.0, t)) * bh, 6.5, 0.4)
					mt = maxf(mt, butte * smoothstep(0.3, 0.7, west) * smoothstep(30.0, 50.0, road))
	# the ranges
	if depth > 0.0:
		var along := _hill.get_noise_2d(x * 0.45 + 517.0, z * 0.45 - 211.0) * 0.5 + 0.5
		var sharp := _ridge.get_noise_2d(x, z) * 0.5 + 0.5
		var period := 80.0 + _hill.get_noise_2d(x * 0.3 - 90.0, z * 0.3 + 40.0) * 22.0
		# buttresses and recesses: the rows' lines bent in and out by up to ~80 m
		var bend := _warp.get_noise_2d(x * 2.5, z * 2.5) * 24.0 + _hill.get_noise_2d(x * 0.55 - 400.0, z * 0.55 + 250.0) * 70.0
		var u := (depth + bend) / period
		var f := u - floorf(u)
		var tri := f / 0.32 if f < 0.32 else (1.0 - f) / 0.68
		var prof := lerpf(tri, tri * tri * (3.0 - 2.0 * tri), 0.3)
		# crests rise to pointed peaks where the ridged noise's lines cross them
		var top := minf(26.0 + 56.0 * maxf(u, 0.0), 230.0) * (0.68 + 0.42 * along + 0.4 * sharp * sharp * sharp)
		var ridges := top - 0.42 * top * (1.0 - prof)
		ridges *= 1.0 - 0.6 * pow(v, 4.0) * smoothstep(20.0, 120.0, depth)
		# ledges up the steep faces (the backs stay smooth)
		ridges = lerpf(ridges, _terrace(ridges, 14.0, 0.45), 0.6 * (1.0 - smoothstep(0.2, 0.42, f)))
		if west > 0.0:
			# mesas: tiers of flat tops, each wall a short sheer step, canyons
			var s := (depth + _warp.get_noise_2d(x * 1.7, z * 1.7) * 18.0) / 58.0
			var k := floorf(s)
			var tier := minf((k + smoothstep(0.72, 0.95, s - k)) * 30.0 + 20.0, 150.0)
			tier = lerpf(tier, 12.0 + tier * 0.12, smoothstep(0.8, 0.9, v) * smoothstep(30.0, 70.0, depth))
			tier = _terrace(tier, 6.5, 0.35)
			ridges = lerpf(ridges, tier, west)
		# karst towers rising out of the rows: broad columns, near-sheer walls
		# with shelves, a rounded top, a skirt of scree
		# (none on the land's border: the distant ranges start from its height there)
		var bd := minf(minf(x - X_MIN, X_MAX - x), minf(z - Z_MIN, Z_MAX - z))
		var tg := smoothstep(40.0, 110.0, depth) * (1.0 - west) * smoothstep(70.0, 170.0, bd)
		if tg > 0.0:
			var cv := _cellv.get_noise_2d(x, z)
			if cv > -0.15:
				var cd := (_cell.get_noise_2d(x, z) + 1.0) / TOWER_FREQ
				var tr := 44.0 + 30.0 * fposmod(cv * 7.0, 1.0)
				# the way out from the tower's axis (the distance's slope), for
				# buttresses and fluting round it
				var gx := (_cell.get_noise_2d(x + 1.0, z) + 1.0) / TOWER_FREQ - cd
				var gz := (_cell.get_noise_2d(x, z + 1.0) + 1.0) / TOWER_FREQ - cd
				var ang := atan2(gz, gx)
				var lobes := 3.0 + floorf(fposmod(cv * 29.0, 1.0) * 3.0)
				tr *= 1.0 + 0.2 * sin(ang * lobes + cv * 17.0) + 0.06 * sin(ang * 19.0 + cv * 5.0)
				var t := cd / tr
				if t < 1.7:
					var th := (115.0 + 105.0 * fposmod(cv * 13.0, 1.0)) * tg
					# a broken crown: crags and notches on top, not a dome
					var crown := 1.0 - 0.22 * minf(t / 0.72, 1.0) * minf(t / 0.72, 1.0) - 0.16 * (sharp - 0.5) - 0.12 * pow(v, 3.0)
					var tower := th * crown * pow(1.0 - smoothstep(0.66, 1.0, t), 0.4) + th * 0.14 * (1.0 - smoothstep(0.95, 1.7, t))
					tower = lerpf(tower, _terrace(tower, 17.0, 0.6), 0.55)
					ridges = maxf(ridges, ridges * 0.4 + tower)
		# the foot: a concave apron of scree and soil the faces stand on
		var apron := (16.0 + 0.5 * depth) * (1.0 - smoothstep(50.0, 110.0, depth)) * (1.0 - west * 0.5)
		mt += maxf(ridges * smoothstep(0.0, 45.0, depth), apron)
	# passes: near a road the land comes down to the road's own level
	mt = lerpf(old_mt * 0.15, mt, smoothstep(10.0, 70.0, road))
	mt = lerpf(mt, old_mt, keep)
	return Vector3(mt, smoothstep(0.0, 60.0, depth) * (1.0 - keep), west * (1.0 - keep))


## The ravine cut through the eastern mountains and the city plateau at its
## end. h: the land's height so far (mountains here). Returns the new height,
## how far into the ravine (darkness), its floor and road weights, and the
## plateau / paving weights of Constantinople.
func _east(x: float, z: float, h: float, wx: float) -> Dictionary:
	var p := Vector2(x, z)
	var cd := line_dist(p, RAVINE)
	# the floor: the track (about 20 m wide, wandering) and the hollows
	var jag := _detail.get_noise_2d(x * 0.08, z * 0.08)
	var dd := cd - (10.0 + jag * 3.0)
	for r: Vector3 in RAVINE_ROOMS:
		dd = minf(dd, Vector2(x - r.x, z - r.y).length() - r.z - jag * 4.0)
	var floor_y := RAVINE_FLOOR + _noise.get_noise_2d(x * 2.0, z * 2.0) * 1.2 + smoothstep(1060.0, 1140.0, x) * (CITY2_Y - RAVINE_FLOOR)
	# the walls: sheer at the foot, ragged, 70-120 m up to the ridges
	var rr := _ridge.get_noise_2d(x * 1.6, z * 1.6) * 0.5 + 0.5
	# (only along the ravine: further off the shaped ranges stand as they are,
	# not on one level plinth; round the sites the old walls stay exactly)
	var top := maxf(h, lerpf(h, floor_y + 70.0 + rr * 50.0, maxf(1.0 - smoothstep(70.0, 170.0, dd), _maps_at(x, z).z)))
	var w := smoothstep(0.0, 14.0 + rr * 10.0, dd + _detail.get_noise_2d(x * 0.3, z * 0.3) * 3.0)
	# ledges: the cliff climbs in steps
	var stepped := w + sin(w * 9.0 + rr * 4.0) * 0.035 * w
	var hc := lerpf(floor_y, top, clampf(pow(stepped, 0.55), 0.0, 1.0))
	if dd < 0.0:
		hc = floor_y - minf(-dd * 0.04, 0.6)          # a little dip in the hollows
	var mouth := smoothstep(480.0, 600.0, x)
	# the mouth: the meadow road runs on into the floor
	var out_h := lerpf(h, hc, mouth)
	if x < 600.0:
		out_h = lerpf(out_h, minf(out_h, lerpf(h, floor_y, 0.7)), (1.0 - smoothstep(0.0, 30.0, dd)) * (1.0 - mouth))
	# Constantinople: a level plateau, the land falling back to the
	# mountains over 40-90 m round the walls
	# the plains round the city: rolling grass, falling back into the
	# mountains over 50-80 m past the box
	var po := Vector2(maxf(maxf(PLAINS.position.x - x, x - PLAINS.end.x), 0.0),
		maxf(maxf(PLAINS.position.y - z, z - PLAINS.end.y), 0.0)).length()
	var open := 1.0 - smoothstep(0.0, 65.0 + wx * 0.25, po)
	var plains_h := CITY2_Y + 2.0 + _noise.get_noise_2d(x * 1.3, z * 1.3) * 9.0 + _detail.get_noise_2d(x * 0.5, z * 0.5) * 1.2
	out_h = lerpf(out_h, plains_h, open)
	var o2 := Vector2(maxf(absf(x - CITY2.x) - CITY2_HALF - 2.0, 0.0), maxf(absf(z - CITY2.y) - CITY2_HALF - 2.0, 0.0)).length()
	var c2 := 1.0 - smoothstep(0.0, 65.0 + wx * 0.5, o2)
	out_h = lerpf(out_h, CITY2_Y, c2)
	# the brooks near the mouth keep their beds (the walls must not lift them)
	var sdb := 1.0 - smoothstep(STREAM_W * 0.5 + 2.0, STREAM_W * 0.5 + 16.0, stream_dist(p, 40.0))
	out_h = lerpf(out_h, minf(out_h, h), sdb)
	var in2 := 1.0 - smoothstep(4.0, 10.0, o2)
	var rav := mouth * (1.0 - smoothstep(30.0, 90.0, cd)) * (1.0 - c2) * (1.0 - open)
	var flr := (1.0 - smoothstep(-2.0, 6.0, dd)) * mouth * (1.0 - c2) * (1.0 - open)
	var road := (1.0 - smoothstep(ROAD_W * 0.5, ROAD_W * 0.5 + 4.0, cd)) * smoothstep(520.0, 560.0, x) * (1.0 - in2)
	return {"h": out_h, "rav": rav, "floor": flr, "inside": in2, "city": c2, "road": road}


func _bake() -> void:
	heights.resize(NX * NZ)
	ravine.resize(NX * NZ)
	control_a = Image.create(NX, NZ, false, Image.FORMAT_RGBA8)
	control_b = Image.create(NX, NZ, false, Image.FORMAT_RGBA8)
	var info := []
	info.resize(NX * NZ)
	for j in NZ:
		var z := Z_MIN + j * CELL
		for i in NX:
			var x := X_MIN + i * CELL
			var r := _raw_height(x, z)
			heights[j * NX + i] = r.h
			ravine[j * NX + i] = r.ravine
			info[j * NX + i] = r
	for j in NZ:
		var z := Z_MIN + j * CELL
		for i in NX:
			var x := X_MIN + i * CELL
			var r: Dictionary = info[j * NX + i]
			var hx := heights[j * NX + mini(i + 1, NX - 1)] - heights[j * NX + maxi(i - 1, 0)]
			var hz := heights[mini(j + 1, NZ - 1) * NX + i] - heights[maxi(j - 1, 0) * NX + i]
			var slope := Vector2(hx, hz).length() / (2.0 * CELL)
			var h: float = r.h
			var n2 := _detail.get_noise_2d(x * 0.4, z * 0.4)
			# layer weights
			var w := [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
			# green everywhere outside the dunes and the pines: lush grass, a little
			# drier steppe grass in patches, bare earth only in rare spots
			var dry: float = smoothstep(0.0, 0.5, r.desert)          # the dunes' fringe dries out
			w[0] = 1.4                                             # grass
			w[1] = clampf(0.2 + n2 * 1.0, 0.0, 1.0) * (1.0 - r.meadow * 0.8) * 0.6 + dry * 0.8   # steppe grass
			w[6] = clampf(-n2 * 1.5 - 0.75, 0.0, 1.0) * (1.0 - r.meadow) * 0.6 + dry * 0.5
			w[2] = smoothstep(0.35, 0.8, r.desert) * 3.0
			w[7] = smoothstep(0.3, 0.8, r.north) * clampf(1.0 - (h - 60.0) / 40.0, 0.0, 1.0) * 1.5
			w[2] += smoothstep(RIVER_W * 0.6, RIVER_W * 0.3, r.rd) * 2.0
			# the ranges: bare rock on the cliffs and ledges' faces and the high
			# crests, pine forest on the gentler backs and saddles, dry loess
			# and sand on the mesa tops
			var mtn: float = r.mtn
			var mesa: float = r.mesa
			var gentle := 1.0 - smoothstep(0.32, 0.7, slope)
			w[3] = smoothstep(0.55, 1.0, slope) * 6.0 + smoothstep(70.0, 120.0, h) * 3.0 * (1.0 - mtn * gentle * 0.85)
			w[7] += mtn * gentle * (1.0 - mesa) * (1.0 - smoothstep(150.0, 200.0, h)) * 2.2 * (1.0 - r.desert)
			w[6] += mtn * mesa * gentle * 2.0
			w[2] += mtn * mesa * gentle * smoothstep(-0.2, 0.4, n2) * 2.4
			w[4] = r.road * 4.0 * (1.0 - r.inside)
			w[4] += smoothstep(STREAM_W * 0.75, STREAM_W * 0.35, r.sd) * 3.0   # pebbles in the brooks
			w[5] = r.inside * 8.0 * (1.0 - r.canal)
			# the ravine: grey scree on the floor, bare rock up the walls
			w[4] += r.floor * 2.5
			w[6] += r.ravine * (1.0 - r.floor) * 1.5
			w[3] += r.ravine * smoothstep(0.25, 0.6, slope) * 6.0
			w[0] *= 1.0 - r.ravine * 0.95
			w[1] *= 1.0 - r.ravine * 0.9
			w[4] += r.canal * 10.0
			if r.site_layer >= 0:
				w[r.site_layer] += r.site * 6.0
			var tot := 0.0
			for k in 8:
				tot += w[k]
			for k in 8:
				w[k] /= tot
			control_a.set_pixel(i, j, Color(w[0], w[1], w[2], w[3]))
			control_b.set_pixel(i, j, Color(w[4], w[5], w[6], w[7]))


## 0..1: how warm the bare rock is at (x, z): red-brown sandstone and loess
## in the west by the desert, ochre and tan round the ravine and in the
## eastern ranges and the south, the cool blue-grey limestone of an ink
## landscape in the northern range.
static func rock_warmth(x: float, z: float) -> float:
	var w := maxf(smoothstep(-340.0, -460.0, x), 0.62 * smoothstep(420.0, 620.0, x))
	w = maxf(w, 0.45 * smoothstep(150.0, 450.0, z))
	return w * (1.0 - 0.8 * smoothstep(-260.0, -420.0, z) * (1.0 - smoothstep(-460.0, -560.0, x)))


static func canal_mask(x: float, z: float) -> float:
	return (1.0 - smoothstep(CANAL_HALF - 1.8, CANAL_HALF - 0.2, absf(z - CANAL_Z))) * (1.0 - smoothstep(CANAL_X - 2.0, CANAL_X, absf(x)))


func height_at(x: float, z: float) -> float:
	var fx := clampf((x - X_MIN) / CELL, 0.0, NX - 1.001)
	var fz := clampf((z - Z_MIN) / CELL, 0.0, NZ - 1.001)
	var i := int(fx)
	var j := int(fz)
	var u := fx - i
	var v := fz - j
	var a := heights[j * NX + i]
	var b := heights[j * NX + i + 1]
	var c := heights[(j + 1) * NX + i]
	var d := heights[(j + 1) * NX + i + 1]
	return lerpf(lerpf(a, b, u), lerpf(c, d, u), v)


func normal_at(x: float, z: float) -> Vector3:
	var e := CELL
	return Vector3(height_at(x - e, z) - height_at(x + e, z), 2.0 * e, height_at(x, z - e) - height_at(x, z + e)).normalized()


func layer_at(x: float, z: float) -> int:
	var i := clampi(roundi((x - X_MIN) / CELL), 0, NX - 1)
	var j := clampi(roundi((z - Z_MIN) / CELL), 0, NZ - 1)
	var a := control_a.get_pixel(i, j)
	var b := control_b.get_pixel(i, j)
	var w := [a.r, a.g, a.b, a.a, b.r, b.g, b.b, b.a]
	var best := 0
	for k in 8:
		if w[k] > w[best]:
			best = k
	return best


# ------------------------------------------------------------------ rendering
static func _layer_image(path: String, size: int) -> Image:
	var tex: Texture2D = load(path)
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	img.clear_mipmaps()
	img.convert(Image.FORMAT_RGBA8)
	if img.get_width() != size:
		img.resize(size, size, Image.INTERPOLATE_BILINEAR)
	img.generate_mipmaps()
	# block-compressed on the GPU (a quarter of the memory of RGBA8); the
	# window-less server never draws it
	if not Game.server_mode:
		img.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_SRGB if path.ends_with("diff.jpg") else Image.COMPRESS_SOURCE_GENERIC)
	return img


func _build_material() -> void:
	# Low: half-size layers (integrated graphics share a small slice of memory)
	var sz := 512 if not Game.server_mode and Gfx.level() == 0 else 1024
	var arrays := {}
	for kind in ["diff", "nor", "arm"]:
		var imgs: Array[Image] = []
		for id in LAYERS:
			imgs.append(_layer_image("res://assets/materials/%s/%s.jpg" % [id, kind], sz))
		var arr := Texture2DArray.new()
		arr.create_from_images(imgs)
		arrays[kind] = arr
	material = ShaderMaterial.new()
	material.shader = load("res://shaders/terrain.gdshader")
	material.set_shader_parameter("albedo_layers", arrays.diff)
	material.set_shader_parameter("normal_layers", arrays.nor)
	material.set_shader_parameter("arm_layers", arrays.arm)
	material.set_shader_parameter("control_a", ImageTexture.create_from_image(control_a))
	material.set_shader_parameter("control_b", ImageTexture.create_from_image(control_b))
	material.set_shader_parameter("terrain_origin", Vector2(X_MIN, Z_MIN))
	material.set_shader_parameter("terrain_size", Vector2(WIDTH, DEPTH))
	material.set_shader_parameter("layer_scale", PackedFloat32Array([0.16, 0.14, 0.1, 0.05, 0.22, 0.2, 0.12, 0.15]))
	# grass greener, steppe grass a fresher olive, the rest as photographed
	material.set_shader_parameter("layer_tint", PackedVector3Array([Vector3(0.5, 0.86, 0.36), Vector3(0.95, 1.35, 0.7),
		Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3(0.9, 1.0, 0.85), Vector3(0.85, 1.0, 0.8)]))


func _chunk_mesh(ci: int, cj: int, step: int) -> ArrayMesh:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var cols := PackedColorArray()
	var idx := PackedInt32Array()
	var i0 := ci * CHUNK
	var j0 := cj * CHUNK
	var n := CHUNK / step + 1
	for b in n:
		for a in n:
			var i := mini(i0 + a * step, NX - 1)
			var j := mini(j0 + b * step, NZ - 1)
			var x := X_MIN + i * CELL
			var z := Z_MIN + j * CELL
			verts.append(Vector3(x, heights[j * NX + i], z))
			norms.append(_grid_normal(i, j))
			# alpha: how warm the rock is (sandstone by the desert, cool grey in the ranges)
			var c := RAVINE_TINT.lerp(Color.WHITE, 1.0 - ravine[j * NX + i])
			c.a = rock_warmth(x, z)
			cols.append(c)
	for b in n - 1:
		for a in n - 1:
			var k := b * n + a
			idx.append_array([k, k + 1, k + n, k + 1, k + n + 1, k + n])
	# skirts hide cracks between neighbouring LODs
	var border := []
	for a in n:
		border.append(a)
	for b in range(1, n):
		border.append(b * n + n - 1)
	for a in range(n - 2, -1, -1):
		border.append((n - 1) * n + a)
	for b in range(n - 2, 0, -1):
		border.append(b * n)
	border.append(0)
	# deep enough for the steep rim mountains, where a coarse neighbour can
	# sit tens of metres off the fine edge
	var lo := INF
	var hi := -INF
	for v in verts:
		lo = minf(lo, v.y)
		hi = maxf(hi, v.y)
	var depth := 3.0 + (hi - lo) * 0.3
	var base := verts.size()
	for k in border.size():
		var v := verts[border[k]]
		verts.append(v - Vector3(0, depth, 0))
		norms.append(norms[border[k]])
		cols.append(cols[border[k]])
	for k in border.size() - 1:
		var a1: int = border[k]
		var a2: int = border[k + 1]
		var b1 := base + k
		var b2 := base + k + 1
		idx.append_array([a1, b1, a2, a2, b1, b2])
	var arrs := []
	arrs.resize(Mesh.ARRAY_MAX)
	arrs[Mesh.ARRAY_VERTEX] = verts
	arrs[Mesh.ARRAY_NORMAL] = norms
	arrs[Mesh.ARRAY_COLOR] = cols
	arrs[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrs)
	return m


func _grid_normal(i: int, j: int) -> Vector3:
	var hl := heights[j * NX + maxi(i - 1, 0)]
	var hr := heights[j * NX + mini(i + 1, NX - 1)]
	var hu := heights[maxi(j - 1, 0) * NX + i]
	var hd := heights[mini(j + 1, NZ - 1) * NX + i]
	return Vector3(hl - hr, 2.0 * CELL, hu - hd).normalized()


func _build_meshes() -> void:
	for cj in (NZ - 1) / CHUNK:
		for ci in (NX - 1) / CHUNK:
			var center := Vector3(X_MIN + (ci + 0.5) * CHUNK * CELL, 0, Z_MIN + (cj + 0.5) * CHUNK * CELL)
			for lod in [[1, 0.0, 230.0], [4, 230.0, 0.0]]:
				var mi := MeshInstance3D.new()
				mi.mesh = _chunk_mesh(ci, cj, lod[0])
				mi.material_override = material
				mi.visibility_range_begin = lod[1]
				mi.visibility_range_end = lod[2]
				# no margins: with fading off a margin is hysteresis, and after a
				# jump (a teleport, a respawn) both levels could stay hidden
				mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if lod[0] > 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(mi)
				# visibility ranges are measured from the instance origin: use the chunk centre
				mi.position = Vector3.ZERO
				mi.set_meta("center", center)
	# move each instance's origin to its chunk centre so ranges work per chunk
	for mi: MeshInstance3D in get_children():
		var c: Vector3 = mi.get_meta("center")
		c.y = height_at(c.x, c.z)
		mi.mesh = _offset_mesh(mi.mesh, -c)
		mi.position = c
	# both levels of a chunk share one box: visibility ranges are measured to
	# the box, and on steep rim chunks the coarse mesh's own box sits so far
	# from the fine one's that neither was drawn at the switch distance
	var kids := get_children()
	for k in range(0, kids.size() - 1, 2):
		var a: MeshInstance3D = kids[k]
		var b: MeshInstance3D = kids[k + 1]
		var box := a.mesh.get_aabb().merge(b.mesh.get_aabb())
		a.custom_aabb = box
		b.custom_aabb = box


static func _offset_mesh(m: ArrayMesh, off: Vector3) -> ArrayMesh:
	var arrs := m.surface_get_arrays(0)
	var v: PackedVector3Array = arrs[Mesh.ARRAY_VERTEX]
	for k in v.size():
		v[k] += off
	arrs[Mesh.ARRAY_VERTEX] = v
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrs)
	return out


func _build_collision() -> void:
	var body := StaticBody3D.new()
	body.name = "TerrainBody"
	var cs := CollisionShape3D.new()
	var hs := HeightMapShape3D.new()
	hs.map_width = NX
	hs.map_depth = NZ
	hs.map_data = heights
	cs.shape = hs
	cs.scale = Vector3(CELL, 1.0, CELL)
	cs.position = Vector3((X_MIN + X_MAX) / 2.0, 0.0, (Z_MIN + Z_MAX) / 2.0)
	body.add_child(cs)
	add_child(body)
