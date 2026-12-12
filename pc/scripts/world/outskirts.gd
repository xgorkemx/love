class_name Outskirts
extends Node3D
## The land outside the walls: a place for every region of the map and the
## boss lairs, built from the project's own models (tools/pc/build_outskirts.py).
##
##  - Bandit Road: the Ravine Bandits' stockade by the lake (tents, the chief's
##    tent, watchtowers, a campfire) and a plundered caravan on the road.
##  - Singing Dunes: the ruined fortress of Kelan (broken walls, its gate, a
##    stupa, columns) and an oasis (a pond, palms, a caravan's camp).
##  - Pinewind Heights: a ruined mountain shrine and pagoda with stone lanterns,
##    and a woodcutters' clearing.
##  - The north road: a walled waystation with an inn and a stable.
##  - Jade River: Reedwater, a village of farmers and fishers (houses, a mill,
##    a jetty with boats, fields, haystacks).
##  - The roads: beacon towers, milestones and signposts outside the gates.
##  - Boss lairs: Old Tusk's wallow (bones, a giant skull, broken columns),
##    the Moonfang circle (standing stones round a moon altar), the Ashen
##    Matriarch's nest (webs between dead trees) and the Qilian Colossus'
##    amphitheatre (ruined tiers round the fallen statue).
##  - The heights: watchtowers on the crests, the old frontier wall up a
##    ridge, a mountain path from a stone gateway up to a cliff temple (see
##    _heights()).
##
## SITES is shared with the terrain (each site gets a level pad with uneven
## edges and its own ground) and the map (labels). The server builds the same
## colliders (players and monsters walk round the same walls); decoration
## without collision, lights and visibility ranges are client-only.

## The sites themselves (centre, radius, ground, map label) are in Sites,
## which the terrain shares.

var terrain: Terrain
var client := true
## [name, x, z, yaw, roof] of every structure, for the map (like City.footprints).
var footprints: Array = []
## [centre Vector2, radius]: ground taken by solid structures (spawn points are
## pushed out of these).
var blockers: Array = []
var lights: Array[OmniLight3D] = []
var _rng := RandomNumberGenerator.new()


func build(t: Terrain, is_client := true) -> void:
	terrain = t
	client = is_client
	_rng.seed = 314
	_bandit_camp()
	_caravan()
	_kelan()
	_oasis()
	_shrine()
	_woodcutters()
	_waystation()
	_village()
	_roads()
	_tusk_wallow()
	_moon_circle()
	_nest()
	_colossus_arena()
	_sun_altar()
	_heights()


# ------------------------------------------------------------------ placing
func _c(id: String) -> Vector2:
	var s := Sites.site(id)
	return Vector2(s.x, s.z)


## Yaw that turns a model's front (its +z side) towards `dir`.
static func facing(dir: Vector2) -> float:
	return atan2(dir.x, dir.y)


## Place model `name` at (x, z) on the ground (or at height `y`). Solid models
## are placed everywhere; the rest (collide = false) only on the client.
func put(name: String, x: float, z: float, yaw := 0.0, collide := true, roof := "", y := NAN, sink := 0.0) -> Node3D:
	if not client and not collide:
		return null
	var gy: float = terrain.height_at(x, z) - sink if is_nan(y) else y
	var n := Props.place(self, name, Vector3(x, gy, z), yaw, collide, roof)
	footprints.append([name, x, z, yaw, roof])
	var sz: Array = Props.manifest()[name].size
	if collide and name != "arena_wall":
		blockers.append([Vector2(x, z), maxf(sz[0], sz[2]) * 0.5 + 1.0])
	if client:
		# far things fade out: big buildings stay in sight longer than clutter
		var reach := clampf(maxf(maxf(sz[0], sz[2]), sz[1]) * 26.0, 140.0, 700.0)
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			mi.visibility_range_end = reach
			mi.visibility_range_end_margin = 20.0
			mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
			if maxf(sz[0], sz[2]) < 3.5:
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return n


## A ring of `name` round `c` at radius `r`, `n` places, skipping the angles
## (radians, 0 = east, increasing towards south) within `gap` of `skip`.
func _ring(name: String, c: Vector2, r: float, n: int, start := 0.0, skip := [], gap := 0.4, tangent := true) -> void:
	for i in n:
		var a := start + TAU * i / n
		var bad := false
		for s: float in skip:
			if absf(angle_difference(a, s)) < gap:
				bad = true
		if bad:
			continue
		var p := c + Vector2(cos(a), sin(a)) * r
		var yaw := PI / 2.0 - a if tangent else facing(c - p)
		put(name, p.x, p.y, yaw)


## A light that the day cycle switches on at dusk (World adds it to the city's).
func _fire_light(pos: Vector3, colour := Color(1.0, 0.55, 0.22), rng_m := 10.0) -> void:
	if not client:
		return
	var l := OmniLight3D.new()
	l.light_color = colour
	l.light_energy = 0.0
	l.omni_range = rng_m
	l.shadow_enabled = false
	l.position = pos
	l.distance_fade_enabled = true
	l.distance_fade_begin = 90.0
	l.distance_fade_length = 30.0
	add_child(l)
	lights.append(l)


## Push a point out of every solid structure (monster spawn points).
func free_spot(p: Vector2) -> Vector2:
	for k in 3:
		var moved := false
		for b in blockers:
			var c: Vector2 = b[0]
			var r: float = b[1] + 0.8
			var d := p - c
			if d.length() < r:
				p = c + (d.normalized() if d.length() > 0.01 else Vector2.RIGHT) * r
				moved = true
		if not moved:
			break
	return p


# ------------------------------------------------------------------ sites
func _bandit_camp() -> void:
	var c := _c("bandit_camp")
	# the stockade: stakes all round, the gate towards the lake shore path (east)
	_ring("palisade", c, 20.0, 16, 0.0, [0.0], 0.3)
	for s in [-1.0, 1.0]:
		var a: float = s * 0.42
		var p := c + Vector2(cos(a), sin(a)) * 17.0
		put("watchtower_wood", p.x, p.y, facing(Vector2(1, 0)))
	put("tent_big", c.x - 8.0, c.y, facing(Vector2(1, 0)))
	put("banner", c.x - 8.0, c.y - 6.5, PI / 2.0)
	for i in 6:
		var a := PI * 0.55 + i * PI * 0.18
		var p := c + Vector2(cos(a) * 12.0, sin(a) * 12.5)
		if i >= 3:
			p = c + Vector2(cos(-a) * 12.0, sin(-a) * 12.5)
		put("tent", p.x, p.y, facing(c - p))
	put("campfire", c.x + 3.0, c.y + 1.0, 0.3, false)
	_fire_light(Vector3(c.x + 3.0, terrain.height_at(c.x + 3.0, c.y + 1.0) + 1.2, c.y + 1.0), Color(1.0, 0.5, 0.2), 12.0)
	put("weapon_rack", c.x + 6.0, c.y - 9.0, PI)
	put("weapon_rack", c.x - 1.0, c.y + 10.0, 0.0)
	put("crates", c.x + 9.0, c.y + 8.0, 0.4)
	put("crates", c.x - 14.0, c.y - 9.0, 1.2)
	put("cart_wreck", c.x + 10.0, c.y - 3.5, 1.9)          # a plundered cart, dragged in
	put("bones", c.x + 26.0, c.y + 2.0, 0.0, false)


func _caravan() -> void:
	# the caravan they caught on the road
	var c := _c("caravan")
	put("cart_wreck", c.x, c.y, 2.6)
	put("crates", c.x - 3.0, c.y + 5.0, 0.9)
	put("bones", c.x + 3.0, c.y - 3.0, 0.0, false)


func _kelan() -> void:
	var c := _c("kelan")
	var h := 18.0
	# the walls of the old fort, the gate on the south side towards the road
	put("ruin_corner", c.x + h, c.y + h, 0.0)
	put("ruin_corner", c.x + h, c.y - h, PI / 2.0)
	put("ruin_corner", c.x - h, c.y - h, PI)
	put("ruin_corner", c.x - h, c.y + h, -PI / 2.0)
	put("ruin_wall", c.x - 4.0, c.y - h, 0.0)
	put("ruin_wall", c.x + 7.0, c.y - h, PI)
	put("ruin_wall", c.x - h, c.y - 3.0, PI / 2.0)
	put("ruin_wall", c.x + h, c.y + 3.0, -PI / 2.0)
	put("ruin_gate", c.x, c.y + h + 1.0, 0.0)
	put("ruin_stupa", c.x - 4.0, c.y - 3.0, 0.2)
	for k in 4:
		put("column_broken", c.x + 9.0, c.y - 9.0 + k * 5.5, 0.4 * k)
	put("column_fallen", c.x + 5.0, c.y + 10.0, 2.6)
	put("bones", c.x + 2.0, c.y + 26.0, 0.0, false)
	# a lone stupa and a broken column out in the sand
	put("ruin_stupa", c.x + 36.0, c.y - 24.0, 0.9)
	put("column_broken", c.x - 32.0, c.y + 26.0, 1.1)


func _oasis() -> void:
	var c := _c("oasis")
	var pond: float = Sites.site("oasis").pond
	for i in 13:
		var a := TAU * i / 13.0 + _rng.randf_range(-0.2, 0.2)
		var r := pond + _rng.randf_range(2.5, 9.0)
		put("palm", c.x + cos(a) * r, c.y + sin(a) * r, _rng.randf_range(0, TAU), true, "", NAN, 0.2)
	# a caravan resting at the water
	var k := c + Vector2(24.0, 12.0)
	put("tent", k.x, k.y, facing(c - k))
	put("tent", k.x + 6.0, k.y - 5.0, facing(c - k) + 0.3)
	put("campfire", k.x - 2.0, k.y - 6.0, 0.0, false)
	_fire_light(Vector3(k.x - 2.0, terrain.height_at(k.x - 2.0, k.y - 6.0) + 1.2, k.y - 6.0), Color(1.0, 0.5, 0.2), 11.0)
	put("crates", k.x + 7.0, k.y + 3.0, 0.5)
	put("oasis_well", c.x - 20.0, c.y - 16.0, 0.7)


func _shrine() -> void:
	var c := _c("shrine")
	put("shrine_ruin", c.x - 4.0, c.y, facing(Vector2(1, 0)))
	put("pagoda_ruin", c.x - 2.0, c.y - 17.0, 0.0)
	put("paifang", c.x + 22.0, c.y, PI / 2.0)
	for k in 3:
		for s in [-1.0, 1.0]:
			put("stone_lantern", c.x + 8.0 + k * 5.0, c.y + s * 4.0, PI / 2.0)
	put("column_fallen", c.x + 6.0, c.y + 14.0, 0.5)


func _woodcutters() -> void:
	var c := _c("woodcutters")
	put("hut", c.x - 4.0, c.y, facing(Vector2(-1, 0.3)))
	put("hut", c.x + 6.0, c.y - 8.0, facing(Vector2(-0.5, 1)))
	put("log_pile", c.x + 1.0, c.y + 7.0, 0.2)
	put("log_pile", c.x + 9.0, c.y + 3.0, 1.4)
	put("crates", c.x - 9.0, c.y + 7.0, 0.8)
	put("fence", c.x - 12.0, c.y - 4.0, PI / 2.0)
	put("fence", c.x - 12.0, c.y + 2.0, PI / 2.0)


func _waystation() -> void:
	var c := _c("waystation")
	put("waystation", c.x + 4.0, c.y + 10.0, PI / 2.0)
	put("post_inn", c.x + 2.0, c.y - 12.0, PI / 2.0)     # its own weathered post-house (was the city inn)
	for s in [-1.0, 1.0]:
		put("lantern_post", c.x + 18.0, c.y + 10.0 + s * 5.0, PI)
	_fire_light(Vector3(c.x + 18.0, terrain.height_at(c.x + 18.0, c.y + 10.0) + 2.9, c.y + 10.0), Color(1.0, 0.6, 0.3), 12.0)
	put("banner", c.x + 18.5, c.y - 4.0, PI / 2.0)
	put("crates", c.x + 14.0, c.y - 20.0, 0.0)


func _village() -> void:
	var c := _c("village")
	# houses round a little square with a well
	put("well", c.x, c.y)
	var houses := [["house", -14.0, -8.0, ""], ["house_tall", 2.0, -15.0, "red"], ["house", 16.0, -6.0, "jade"],
		["house", -13.0, 10.0, "red"], ["house_tall", 6.0, 15.0, ""]]
	for hh in houses:
		var p: Vector2 = c + Vector2(hh[1], hh[2])
		put(hh[0], p.x, p.y, facing(c - p), true, hh[3])
	# the mill on the bank, the jetty and boats on the river
	var rx := _river_x(c.y - 22.0)
	put("watermill", rx - 13.0, c.y - 22.0, 0.0)
	var jz := c.y + 12.0
	var jx := _river_x(jz) - 16.0
	put("pier", jx, jz, PI / 2.0, true, "", terrain.height_at(jx, jz) + 0.1)
	if client:
		put("boat", jx + 12.0, jz + 3.5, 0.3, false, "", Terrain.RIVER_Y - 0.2)
		put("boat", _river_x(jz + 30.0) - 2.0, jz + 30.0, 2.8, false, "", Terrain.RIVER_Y - 0.2)
	# fields to the west, fenced, with haystacks
	put("field", c.x - 36.0, c.y - 14.0, 0.0, false)
	put("field_wheat", c.x - 36.0, c.y + 2.0, 0.0, false)
	put("field", c.x - 22.0, c.y + 30.0, PI / 2.0, false)
	for k in 3:
		put("fence", c.x - 47.0, c.y - 16.0 + k * 6.2, PI / 2.0)
	put("haystack", c.x - 24.0, c.y + 14.0)
	put("haystack", c.x - 30.0, c.y + 16.0)
	put("haystack", c.x - 10.0, c.y + 28.0)
	put("crates", c.x + 10.0, c.y + 4.0, 0.3)


## x of the river at depth z (its polyline).
func _river_x(z: float) -> float:
	var r := Terrain.RIVER
	for i in r.size() - 1:
		var a: Vector2 = r[i]
		var b: Vector2 = r[i + 1]
		if z >= a.y and z <= b.y:
			return lerpf(a.x, b.x, (z - a.y) / (b.y - a.y))
	return r[0].x


func _roads() -> void:
	for id in ["beacon_w", "beacon_s", "beacon_n", "beacon_e"]:
		var c := _c(id)
		var road := _nearest_road_point(c)
		put("beacon_tower", c.x, c.y, facing(road - c))
	# signposts outside the four gates
	put("signpost", 10.0, -184.0, 0.0)
	put("signpost", -10.0, 186.0, PI)
	put("signpost", 186.0, 12.0, -PI / 2.0)
	put("signpost", -186.0, -6.0, PI / 2.0)
	# a milestone every 110 m along each road, on its right-hand side
	for road: Array in Terrain.ROADS:
		var along := 0.0
		var next := 70.0
		for i in road.size() - 1:
			var a: Vector2 = road[i]
			var b: Vector2 = road[i + 1]
			var seg := a.distance_to(b)
			while next <= along + seg:
				var p := a.lerp(b, (next - along) / seg)
				var d := (b - a).normalized()
				var q := p + Vector2(-d.y, d.x) * 6.0
				next += 110.0
				if maxf(absf(q.x), absf(q.y)) > Terrain.HALF - 90.0 or Sites.clear_at(q.x, q.y):
					continue
				if Terrain.line_dist(q, Terrain.RIVER) < Terrain.RIVER_W + 14.0 or Terrain.stream_dist(q) < Terrain.STREAM_W + 14.0:
					continue
				put("milestone", q.x, q.y, facing(p - q), true, "", NAN, 0.1)
			along += seg


func _nearest_road_point(p: Vector2) -> Vector2:
	var best := p
	var bd := INF
	for road: Array in Terrain.ROADS:
		for i in road.size() - 1:
			var q := Geometry2D.get_closest_point_to_segment(p, road[i], road[i + 1])
			if q.distance_to(p) < bd:
				bd = q.distance_to(p)
				best = q
	return best


# ------------------------------------------------------------------ boss lairs
func _tusk_wallow() -> void:
	var c := _c("tusk")
	put("ribcage", c.x - 11.0, c.y + 7.0, 0.6, false)
	put("skull_tusk", c.x + 10.0, c.y - 9.0, facing(c - Vector2(c.x + 10.0, c.y - 9.0)))
	put("bones", c.x - 5.0, c.y - 8.0, 0.0, false)
	put("bones", c.x + 8.0, c.y + 9.0, 1.3, false)
	put("bones", c.x + 2.0, c.y + 2.0, 2.4, false)
	_ring("column_broken", c, 20.0, 7, 0.2, [PI * 0.75], 0.5, false)
	put("column_fallen", c.x + 17.0, c.y + 14.0, 0.9)
	put("column_fallen", c.x - 19.0, c.y - 10.0, 2.2)


func _moon_circle() -> void:
	var c := _c("moon")
	_ring("standing_stone", c, 16.0, 11, 0.0, [PI / 2.0, -PI / 2.0], 0.25, true)
	for a in [PI / 2.0, -PI / 2.0]:
		var p := c + Vector2(cos(a), sin(a)) * 16.5
		put("standing_stone_lintel", p.x, p.y, PI / 2.0 - a)
	put("moon_altar", c.x, c.y - 8.5, 0.0, true, "", NAN, 0.15)
	put("bones", c.x + 5.0, c.y + 5.0, 0.7, false)
	put("bones", c.x - 6.0, c.y + 2.0, 2.1, false)
	put("bones", c.x + 2.0, c.y - 4.0, 4.0, false)
	# an older shrine broken up round the stones: columns outside the ring
	_ring("column_broken", c, 23.0, 5, 0.35, [PI / 2.0, -PI / 2.0], 0.5, false)
	put("column_fallen", c.x - 21.0, c.y + 9.0, 1.2)
	_fire_light(Vector3(c.x, terrain.height_at(c.x, c.y - 8.5) + 3.2, c.y - 8.5), Color(0.55, 0.7, 1.0), 14.0)


func _nest() -> void:
	var c := _c("nest")
	put("web_nest", c.x - 7.0, c.y - 8.0, 0.3)
	put("web_nest", c.x + 8.0, c.y + 6.0, 2.6)
	put("bones", c.x - 3.0, c.y + 6.0, 0.4, false)
	put("bones", c.x + 5.0, c.y - 6.0, 2.0, false)
	put("ribcage", c.x + 12.0, c.y - 11.0, 2.2, false)
	put("bones", c.x - 10.0, c.y + 2.0, 3.1, false)
	put("bones", c.x + 1.0, c.y + 12.0, 1.0, false)
	# the stumps of a watch post the spiders took
	_ring("column_broken", c, 18.0, 4, 0.9, [], 0.0, false)


## The Sun Altar in the far south-east of Constantinople's plains: the ground
## of the Celestial Colossus (Lv 60) and its guardians. Two broken rings open
## to the north-west, where the hunters come from, and the altar at the back.
const SUN_ALTAR := Vector2(1476, 462)

func _sun_altar() -> void:
	var c := SUN_ALTAR
	var gate := atan2(-1.0, -1.0)                # the way in: north-west
	_ring("standing_stone", c, 15.0, 10, 0.2, [gate], 0.5, true)
	_ring("column_broken", c, 24.0, 12, 0.0, [gate], 0.45, false)
	put("moon_altar", c.x + 6.5, c.y + 7.5, gate + PI, true, "", NAN, 0.15)
	put("statue_ruin", c.x + 13.0, c.y + 15.0, PI * 1.25)
	put("column_fallen", c.x - 20.0, c.y + 12.0, 0.6)
	put("column_fallen", c.x + 9.0, c.y - 21.0, 2.3)
	put("bones", c.x - 5.0, c.y - 6.0, 0.4, false)
	put("bones", c.x + 3.0, c.y - 9.0, 2.2, false)
	put("ribcage", c.x - 9.0, c.y + 2.0, 1.1, false)
	put("bones", c.x - 12.0, c.y - 12.0, 3.0, false)
	_fire_light(Vector3(c.x + 6.5, terrain.height_at(c.x + 6.5, c.y + 7.5) + 3.2, c.y + 7.5), Color(1.0, 0.82, 0.4), 16.0)


func _colossus_arena() -> void:
	var c := _c("colossus")
	# the amphitheatre: five arcs of ruined tiers, open on the west
	for k in 6:
		var yaw := k * PI / 3.0
		var dir := Vector2(sin(yaw), cos(yaw))       # where this arc stands
		if dir.x < -0.9:
			continue
		put("arena_wall", c.x, c.y, yaw)
		for t in [-0.24, 0.0, 0.24]:
			var a: float = atan2(dir.y, dir.x) + t
			blockers.append([c + Vector2(cos(a), sin(a)) * 33.5, 4.5])
	put("statue_ruin", c.x, c.y - 15.0, 0.0)
	_ring("column_broken", c, 22.0, 8, 0.4, [atan2(-1.0, 0.0), PI], 0.45, false)
	put("column_fallen", c.x + 14.0, c.y + 12.0, 0.7)
	put("bones", c.x - 6.0, c.y + 8.0, 0.0, false)
	put("bones", c.x + 9.0, c.y - 4.0, 1.9, false)
	put("bones", c.x - 2.0, c.y - 9.0, 3.3, false)
	put("ribcage", c.x + 4.0, c.y + 15.0, 1.4, false)       # those who came before


# ------------------------------------------------------------------ the heights and the passes
## The heights round the home plain: ruined watchtowers on the ridge crests a
## walker sees from the plain, stretches of the old rammed-earth frontier wall
## following a spur up into the northern mountains, a stone gateway at the
## foot of a mountain path that winds (a stone stair where it is steep) up to
## a small temple clinging to the slope, a plank walkway pinned to the rock
## beside it, and stelae, shrines and lanterns along the way. Everything is
## found on the land as the terrain made it (heights sampled here, nothing
## hard-coded), the same on the client and the server; the solid pieces get
## colliders on both.

## The mountain path, gate to temple (x, z points): Nature keeps it clear and
## the client lays its steps.
var path: Array = []
## Where the frontier wall runs (polylines, x z), for Nature to keep clear.
var wall_lines: Array = []
## Crests chosen for the watchtowers (Vector3).
var crests: Array = []
## Where the landmarks stand: [name, Vector3] (for the tests and the Unity walk).
var landmarks: Array = []
var _hr := RandomNumberGenerator.new()
var _taken: Array = []            # [Vector2, radius] already used up here
var _peaks: Array = []            # [Vector2, radius] of the rock pillars (Peaks), kept 30 m off


func _heights() -> void:
	_hr.seed = 2718
	_peaks = _peak_spots()
	crests = _find_crests()
	_frontier_wall()
	_watchtowers()
	_mountain_path()
	_trail_marks()


## The rock pillars of the Peaks kit (pc/scripts/world/peaks.gd), if it is
## in the game: [Vector2, radius] of every piece of its CLUSTERS ([name,
## centre, [[piece, dx, dz, yaw, scale, sink], ...]]), about 18 m a piece at
## scale 1. Read from the script's constants, so the order of building does
## not matter.
static func _peak_spots() -> Array:
	var out := []
	for c: Dictionary in ProjectSettings.get_global_class_list():
		if String(c.class) != "Peaks":
			continue
		var consts: Dictionary = (load(String(c.path)) as Script).get_script_constant_map()
		for cl in consts.get("CLUSTERS", []):
			if not (cl is Array) or cl.size() < 3 or not (cl[1] is Vector2):
				continue
			for pc in cl[2]:
				if pc is Array and pc.size() >= 5:
					out.append([(cl[1] as Vector2) + Vector2(float(pc[1]), float(pc[2])), 18.0 * float(pc[4])])
	return out


## True where a landmark of radius r may stand: in the home region (not the
## ravine nor Constantinople's plains), off the cities, roads, water, monster
## grounds, sites, rock pillars and what already stands here.
func _free_at(p: Vector2, r: float) -> bool:
	if p.x < Terrain.X_MIN + 20.0 or p.x > 600.0 or absf(p.y) > Terrain.HALF - 20.0:
		return false
	if maxf(absf(p.x), absf(p.y)) < Terrain.CITY_HALF + 90.0:
		return false
	if Terrain.ravine_at(p.x, p.y) > 0.05:
		return false
	for road: Array in Terrain.ROADS:
		if Terrain.line_dist(p, road) < r + 9.0:
			return false
	if Terrain.water_dist(p) < r + 14.0:
		return false
	for c: Vector3 in terrain.clearings:
		if p.distance_to(Vector2(c.x, c.y)) < c.z + r + 6.0:
			return false
	for s: Dictionary in Sites.SITES:
		if p.distance_to(Vector2(s.x, s.z)) < float(s.r) + r + 10.0:
			return false
	for k: Array in _peaks:
		if p.distance_to(k[0]) < float(k[1]) + r + 30.0:
			return false
	for k: Array in _taken:
		if p.distance_to(k[0]) < float(k[1]) + r:
			return false
	return true


## How much the land at p stands above its surroundings (m): its height less
## the mean of a ring of radius rr.
func _prominence(p: Vector2, rr: float) -> float:
	var s := 0.0
	for i in 8:
		var a := TAU * i / 8.0
		s += terrain.height_at(p.x + cos(a) * rr, p.y + sin(a) * rr)
	return terrain.height_at(p.x, p.y) - s / 8.0


## Whether the slope at p looks down onto the plain round Dunhuang: going
## from p towards the city, nothing rises above it and the land falls away.
func _faces_plain(p: Vector2, h: float, drop := 18.0) -> bool:
	var d := -p.normalized()
	var low := h
	for k in range(1, 9):
		var q := p + d * (20.0 * k)
		var hq := terrain.height_at(q.x, q.y)
		if hq > h + 2.0:
			return false
		low = minf(low, hq)
	return low < h - drop


## Ridge crests seen from the plain: local highs on a 12 m grid (none higher
## within 36 m, standing clear of a 48 m ring), on the slopes round the plain.
func _find_crests() -> Array:
	var out := []
	var step := 12.0
	var z := -Terrain.HALF + 30.0
	while z < Terrain.HALF - 30.0:
		var x := Terrain.X_MIN + 30.0
		while x < 600.0:
			var p := Vector2(x, z)
			x += step
			if maxf(absf(p.x), absf(p.y)) < 260.0:
				continue
			var h := terrain.height_at(p.x, p.y)
			if h < 24.0:
				continue
			var top := true
			for i in 8:
				var a := TAU * i / 8.0
				for rr in [16.0, 36.0]:
					if terrain.height_at(p.x + cos(a) * rr, p.y + sin(a) * rr) > h:
						top = false
			if not top or _prominence(p, 48.0) < 5.0 or not _faces_plain(p, h):
				continue
			out.append(Vector3(p.x, h, p.y))
		z += step
	# nearer and lower crests first: those are the ones the plain looks at
	out.sort_custom(func(a: Vector3, b: Vector3) -> bool: return Vector2(a.x, a.z).length() + a.y * 1.5 < Vector2(b.x, b.z).length() + b.y * 1.5)
	return out


## Watchtowers on the crests: the nearest crests the plain can see, spread
## out all round (at least 150 m apart and off the wall's own towers).
func _watchtowers() -> void:
	var placed := 0
	for c: Vector3 in crests:
		if placed >= 8:
			break
		var p := Vector2(c.x, c.z)
		if not _free_at(p, 10.0):
			continue
		var near := false
		for l: Array in landmarks:
			if String(l[0]).begins_with("watchtower") and Vector2(l[1].x, l[1].z).distance_to(p) < 150.0:
				near = true
		if near:
			continue
		var y := terrain.height_at(p.x, p.y) - 1.2
		put("watchtower_ruin", p.x, p.y, facing(-p) + _hr.randf_range(-0.5, 0.5), true, "", y)
		landmarks.append(["watchtower_ruin", Vector3(p.x, y, p.y)])
		_taken.append([p, 14.0])
		placed += 1


## The lowest ground under a footprint of radius r round p (less a little):
## a model standing there never floats over a dip.
func _low_ground(p: Vector2, r: float) -> float:
	var lo := terrain.height_at(p.x, p.y)
	for i in 8:
		var a := TAU * i / 8.0
		lo = minf(lo, terrain.height_at(p.x + cos(a) * r, p.y + sin(a) * r))
	return lo - 0.3


## Follow a ridge from p: each 8 m step goes the way (within 50 degrees of
## the heading) where the land is highest, a little against turning, never
## back over its own track (or `avoid`); it ends where the ridge falls away
## (40 m under `top`, or three steps running downhill) or leaves the region.
func _ridge_walk(p: Vector2, dir: Vector2, steps: int, top: float, avoid := []) -> Array:
	var pts := [p]
	var falling := 0
	var h := terrain.height_at(p.x, p.y)
	for k in steps:
		var best := Vector2.INF
		var bs := -INF
		for i in range(-5, 6):
			var d := dir.rotated(i * 0.17)
			var q := p + d * 8.0
			var back := false
			for j in range(0, pts.size() - 1):
				if (pts[j] as Vector2).distance_to(q) < 11.0:
					back = true
					break
			for j in avoid.size():
				if (avoid[j] as Vector2).distance_to(q) < 12.0:
					back = true
					break
			if back:
				continue
			var s := terrain.height_at(q.x, q.y) - absf(i) * 0.12
			if s > bs:
				bs = s
				best = q
		if best == Vector2.INF or best.x < Terrain.X_MIN + 30.0 or best.x > 600.0 or absf(best.y) > Terrain.HALF - 25.0:
			break
		var hb := terrain.height_at(best.x, best.y)
		falling = falling + 1 if hb < h - 1.5 else 0
		if falling >= 3 or hb < top - 40.0 or hb < 18.0:
			break
		dir = (best - p).normalized()
		p = best
		h = hb
		pts.append(p)
	return pts


## The frontier wall: along the front ridge of a range as the plain sees it
## (from a crest both ways along the crest line), then from its far end up a
## ridge into the mountains behind. One in the northern range, one along the
## western hills above the dunes. Breaches, worn stretches, gaps where it
## would cross a road or a monster ground; a tower every 13 lengths.
func _frontier_wall() -> void:
	for want: Array in [[Vector2(-480, -470), Vector2(420, -300), Vector2(0, -1)], [Vector2(-610, -330), Vector2(-330, 330), Vector2(-1, 0)]]:
		var lo: Vector2 = want[0]
		var hi: Vector2 = want[1]
		var inland: Vector2 = want[2]
		for c: Vector3 in crests:
			var p := Vector2(c.x, c.z)
			if p.x < lo.x or p.x > hi.x or p.y < lo.y or p.y > hi.y:
				continue
			var side := Vector2(-p.y, p.x).normalized()            # along the front ridge
			var east := _ridge_walk(p, side, 22, c.y)
			var west := _ridge_walk(p, -side, 22, c.y, east.slice(2))
			west.reverse()
			var line: Array = west + east.slice(1)
			if line.size() < 16:
				continue
			# on from the end deeper in the range, up into the mountains
			var e: Vector2 = line[-1]
			var f: Vector2 = line[0]
			var deep := e if e.dot(inland) > f.dot(inland) else f
			var into := _ridge_walk(deep, (inland * 1.5 + (deep - p).normalized()).normalized(), 26, terrain.height_at(deep.x, deep.y), line.slice(2, -2) if deep == e else line.slice(2, -2))
			if deep == f:
				line.reverse()
			line += into.slice(1)
			wall_lines.append(line)
			_wall_along(line)
			break


func _wall_along(line: Array) -> void:
	var n := 0
	for i in line.size() - 1:
		var a: Vector2 = line[i]
		var b: Vector2 = line[i + 1]
		var m := (a + b) * 0.5
		n += 1
		var gap := _hr.randf() < 0.12
		var low := _hr.randf() < 0.28
		if not _only_taken(m):
			continue
		var ha := terrain.height_at(a.x, a.y)
		var hb := terrain.height_at(b.x, b.y)
		var d := (b - a).normalized()
		if n % 13 == 7:
			# a tower astride the wall
			var y := terrain.height_at(m.x, m.y) - 1.2
			put("watchtower_ruin", m.x, m.y, atan2(-d.y, d.x), true, "", y)
			landmarks.append(["watchtower_ruin", Vector3(m.x, y, m.y)])
			_taken.append([m, 12.0])
			continue
		if gap:
			continue
		var y := minf((ha + hb) * 0.5, terrain.height_at(m.x, m.y)) - 0.25
		var w := put("frontier_wall_low" if low else "frontier_wall", m.x, m.y, atan2(-d.y, d.x), true, "", y)
		if w:
			w.rotation.z = clampf(atan2(hb - ha, a.distance_to(b)), -0.5, 0.5)
		if n % 6 == 0:
			landmarks.append(["frontier_wall", Vector3(m.x, y, m.y)])


## Whether p is barred only by what this section placed itself (the wall may
## run past its own towers).
func _only_taken(p: Vector2) -> bool:
	var saved := _taken
	_taken = []
	var ok := _free_at(p, 2.0)
	_taken = saved
	return ok


## The mountain path: a slope facing the plain, 25-70 m above it, where a
## small temple can cling; from there the path winds down (never steeper than
## a stair, turning back on itself where the slope is too steep) to the
## foot, where a stone gateway stands.
func _mountain_path() -> void:
	var best := Vector2.INF
	var bs := -INF
	var z := -Terrain.HALF + 40.0
	while z < Terrain.HALF - 40.0:
		var x := Terrain.X_MIN + 40.0
		while x < 600.0:
			var p := Vector2(x, z)
			x += 16.0
			var h := terrain.height_at(p.x, p.y)
			if h < 28.0 or h > 90.0 or not Terrain.walkable(p.x, p.y):
				continue
			var nrm := terrain.normal_at(p.x, p.y)
			if nrm.y < 0.55 or nrm.y > 0.9 or not _faces_plain(p, h, 22.0) or not _free_at(p, 26.0):
				continue
			# near the northern shrine is best (pilgrims), then any slope near the plain
			var s := -p.distance_to(Vector2(-62, -378)) * 0.5 - p.length() * 0.15 + (1.0 - nrm.y) * 30.0
			if s > bs:
				bs = s
				best = p
		z += 16.0
	if best == Vector2.INF:
		return
	var down := _descend(best)
	if down.size() < 6:
		return
	path = down.duplicate()
	path.reverse()
	# the temple, its back to the slope, its deck at the path's head
	var top: Vector2 = path[-1]
	var nt := terrain.normal_at(top.x, top.y)
	var downhill := Vector2(nt.x, nt.z).normalized()
	var across := Vector2(-downhill.y, downhill.x)
	var yaw := facing(downhill)
	# the model's -x end (its steps) meets the path
	var xa := Vector2(cos(yaw), -sin(yaw))
	var tc := top + xa * 8.5 - downhill * 1.0
	var ty := terrain.height_at(tc.x, tc.y) + 0.6
	put("cliff_temple", tc.x, tc.y, yaw, true, "", ty)
	landmarks.append(["cliff_temple", Vector3(tc.x, ty, tc.y)])
	_taken.append([tc, 14.0])
	_fire_light(Vector3(tc.x, ty + 2.6, tc.y), Color(1.0, 0.6, 0.3), 12.0)
	# the plank walkway on along the slope at the deck's height
	_plank_walk(tc + xa * 9.0, xa, ty)
	# the gateway at the foot, facing down the path
	var g: Vector2 = path[0]
	var gd: Vector2 = (path[0] - path[1]).normalized()
	var gy := _low_ground(g, 2.0) + 0.2
	put("stone_gate", g.x, g.y, facing(gd), true, "", gy)
	landmarks.append(["stone_gate", Vector3(g.x, gy, g.y)])
	_taken.append([g, 8.0])
	for s in [-1.0, 1.0]:
		var q: Vector2 = g + gd * 4.0 + Vector2(-gd.y, gd.x) * s * 5.5
		put("stone_lantern", q.x, q.y, facing(gd), true, "", NAN, 0.1)
	# shrines, lanterns and a stele at turns of the path
	var turns := 0
	for i in range(2, path.size() - 2):
		var d0: Vector2 = (path[i] - path[i - 1]).normalized()
		var d1: Vector2 = (path[i + 1] - path[i]).normalized()
		if absf(d0.angle_to(d1)) < 0.5 or i % 2 == 1:
			continue
		var side := -signf(d0.cross(d1))
		var q: Vector2 = path[i] + Vector2(-d0.y, d0.x) * side * 3.2
		var kind: String = ["wayside_shrine", "stone_lantern", "stele", "stone_lantern"][turns % 4]
		put(kind, q.x, q.y, facing(path[i] - q), true, "", NAN, 0.15)
		landmarks.append([kind, Vector3(q.x, terrain.height_at(q.x, q.y), q.y)])
		turns += 1
	_stair()
	for q: Vector2 in path:
		_taken.append([q, 4.0])


## Down from p, a step of 3.5 m at a time: the way that falls by about a
## third of the step (a comfortable stair), keeping the heading where it can
## and turning back (a switchback) where the slope is too steep.
func _descend(p: Vector2) -> Array:
	var pts := [p]
	var nrm := terrain.normal_at(p.x, p.y)
	var dir := Vector2(nrm.x, nrm.z).normalized().rotated(1.1)
	var h := terrain.height_at(p.x, p.y)
	var home := -p.normalized()
	for k in 90:
		var best := Vector2.INF
		var bs := INF
		var bd := dir
		for i in range(-8, 9):
			var d := dir.rotated(i * 0.2)
			var q := p + d * 3.5
			var fall := h - terrain.height_at(q.x, q.y)
			if fall < -0.3:
				continue
			# about a third of the step down; a gentle bias against turning; off the slope's cliffs
			var s := absf(fall - 1.15) + absf(i) * 0.08 + (1.0 - d.dot(home)) * 0.45
			if not _free_at(q, 1.0):
				s += 2.0
			if terrain.normal_at(q.x, q.y).y < 0.6:
				s += 3.0
			if s < bs:
				bs = s
				best = q
				bd = d
		if best == Vector2.INF:
			break
		p = best
		dir = bd
		h = terrain.height_at(p.x, p.y)
		if not Terrain.walkable(p.x, p.y):
			break
		pts.append(p)
		if h < 12.0 or (h < 22.0 and terrain.normal_at(p.x, p.y).y > 0.97):
			break
	return pts


## The stone stair of the mountain path: a step every 0.7 m along `path`,
## 2.1 m wide, its tread a hand above the highest ground under it, each block
## sunk half a metre into the slope. One mesh (world-triplanar stone, so the
## Unity export bakes it into built.bin). Decoration: people walk on the
## terrain under it, never more than ~0.3 m below a tread, so client only.
func _stair() -> void:
	if not client or path.size() < 2:
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var steps := 0
	var along := 0.0
	for i in path.size() - 1:
		var a: Vector2 = path[i]
		var b: Vector2 = path[i + 1]
		var seg := a.distance_to(b)
		var d := (b - a) / seg
		var sd := Vector2(-d.y, d.x)
		while along < seg:
			var c := a + d * along
			along += 0.7
			var top := -INF
			for o: Vector2 in [Vector2.ZERO, sd * 1.0, -sd * 1.0, d * 0.35 + sd * 0.9, d * 0.35 - sd * 0.9, d * 0.4]:
				top = maxf(top, terrain.height_at(c.x + o.x, c.y + o.y))
			top += 0.1
			var w := 1.05 + 0.08 * sin(c.x * 1.7 + c.y)
			_block(st, c, d * 0.42, sd * w, top, top - 0.55)
			steps += 1
		along -= seg
	var mi := MeshInstance3D.new()
	mi.name = "MountainStair"
	mi.mesh = st.commit()
	mi.material_override = Mats.pbr("wallstone", Vector3(0.4, 0.4, 0.4), true, Color(0.92, 0.9, 0.85), true)
	add_child(mi)
	stair_steps = steps


var stair_steps := 0


## A box of stone centred on c (half extents hd along, hs across), from y0
## down to y1, wound to face outwards.
func _block(st: SurfaceTool, c: Vector2, hd: Vector2, hs: Vector2, y0: float, y1: float) -> void:
	var P := func(u: float, v: float, y: float) -> Vector3:
		var q: Vector2 = c + hd * u + hs * v
		return Vector3(q.x, y, q.y)
	var dn := Vector3(hd.x, 0, hd.y).normalized()
	var sn := Vector3(hs.x, 0, hs.y).normalized()
	_quad(st, P.call(-1, -1, y0), P.call(1, -1, y0), P.call(1, 1, y0), P.call(-1, 1, y0), Vector3.UP)
	_quad(st, P.call(-1, -1, y1), P.call(-1, 1, y1), P.call(-1, 1, y0), P.call(-1, -1, y0), -dn)
	_quad(st, P.call(1, -1, y1), P.call(1, 1, y1), P.call(1, 1, y0), P.call(1, -1, y0), dn)
	_quad(st, P.call(-1, -1, y1), P.call(1, -1, y1), P.call(1, -1, y0), P.call(-1, -1, y0), -sn)
	_quad(st, P.call(-1, 1, y1), P.call(1, 1, y1), P.call(1, 1, y0), P.call(-1, 1, y0), sn)


func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, n: Vector3) -> void:
	# Godot's front faces wind clockwise seen from the front
	if (b - a).cross(c - a).dot(n) > 0.0:
		var t := b
		b = d
		d = t
	for v: Vector3 in [a, b, c, a, c, d]:
		st.set_normal(n)
		st.add_vertex(v)


## Plank walkway pinned along the slope at height y, starting at p and going
## along `along`: each 6 m length is moved in or out until the rock face meets
## its back; where there is no face steep enough it ends. Decoration only.
func _plank_walk(p: Vector2, along: Vector2, y: float) -> void:
	if not client:
		return
	var placed := 0
	for k in 6:
		var q := p + along * (6.0 * k)
		var n := terrain.normal_at(q.x, q.y)
		var dn := Vector2(n.x, n.z).normalized()
		# slide along the fall line to where the ground is at deck height
		var lo := -18.0
		var hi := 18.0
		for it in 14:
			var mid := (lo + hi) * 0.5
			var r := q + dn * mid
			if terrain.height_at(r.x, r.y) > y:
				lo = mid
			else:
				hi = mid
		var at := q + dn * lo
		if terrain.normal_at(at.x, at.y).y > 0.72 or absf(lo) > 16.0:
			break
		put("plank_walk", at.x, at.y, facing(dn), false, "", y)
		placed += 1
	if placed > 0:
		landmarks.append(["plank_walk", Vector3(p.x, y, p.y)])


## Waymarks where the roads climb into the mountains: a stele, a little
## shrine or a pair of lanterns beside the road, wherever it runs high.
func _trail_marks() -> void:
	var kinds := ["stele", "wayside_shrine", "stone_lantern"]
	var k := 0
	for road: Array in Terrain.ROADS:
		var along := 0.0
		var next := 40.0
		for i in road.size() - 1:
			var a: Vector2 = road[i]
			var b: Vector2 = road[i + 1]
			var seg := a.distance_to(b)
			while next <= along + seg:
				var p := a.lerp(b, (next - along) / seg)
				next += 47.0
				if p.x > 600.0 or terrain.height_at(p.x, p.y) < 20.0 or not Terrain.walkable(p.x, p.y):
					continue
				var d := (b - a).normalized()
				var q := p + Vector2(d.y, -d.x) * 8.0
				if Sites.clear_at(q.x, q.y) or Terrain.water_dist(q) < 12.0 or terrain.normal_at(q.x, q.y).y < 0.75:
					continue
				var kind: String = kinds[k % kinds.size()]
				k += 1
				put(kind, q.x, q.y, facing(p - q), true, "", NAN, 0.15)
				landmarks.append([kind, Vector3(q.x, terrain.height_at(q.x, q.y), q.y)])
			along += seg
