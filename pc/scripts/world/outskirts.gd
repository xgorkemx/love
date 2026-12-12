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
	put("inn", c.x + 2.0, c.y - 12.0, PI / 2.0)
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
