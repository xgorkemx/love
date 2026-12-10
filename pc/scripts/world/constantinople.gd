class_name Constantinople
extends Node3D
## Constantinople: the Ottoman city on the plateau at the end of the
## Nightshade Ravine, and the dressing of the ravine itself.
##
## The city: banded land walls with square towers round a square, the great
## gate on the west where the ravine road comes in, a straight avenue east to
## the palace gate; on the way the plaza with the obelisk, the street fountain,
## shops and stalls; north of the avenue the great mosque with its court and
## four minarets, south the covered bazaar, the bath house and a neighbourhood
## mosque; the rest timber houses in blocks, cypresses, oil lamps.
## The ravine: braziers burning along the track (always lit: it is dark down
## there), a ruined watch post, a gibbet, dead trees, bones and rubble.
## Every model is project-original (tools/pc/build_ottoman.py).

const C := Terrain.CITY2                 # centre (x, z)
const L := 113.0                         # wall line (from the centre)
const GATE_HALF := 16.8                  # half the great gate's width
const MAP_KINDS := ["grand_mosque", "small_mosque", "bazaar", "hammam", "round_tower", "palace_gate", "obelisk",
	"sebil", "house_ochre", "house_rose", "house_blue", "house_shop", "house_white", "byz_gate", "bazaar_stall"]
const HOUSES := ["house_ochre", "house_rose", "house_blue", "house_white", "house_ochre", "house_rose"]

var terrain: Terrain
var lights: Array[OmniLight3D] = []      # lamps: lit at dusk by the day cycle
var fires: Array[OmniLight3D] = []       # the ravine's braziers: always lit, flickering
var npc_spots: Array = []                # [pos, yaw, role]
var stall_spots: Array = []              # [pos, yaw]
var footprints: Array = []               # [name, x, z, yaw, roof] for the map
var _taken: Array[Rect2] = []
var _rng := RandomNumberGenerator.new()
var _client := true
var _t := 0.0


func build(t: Terrain, client := true) -> void:
	terrain = t
	_client = client
	_rng.seed = 1453
	_walls()
	_reserve_streets()
	_landmarks()
	_plaza()
	_avenue()
	_houses()
	_ravine()
	set_process(client and not fires.is_empty())


func _process(dt: float) -> void:
	_t += dt
	for i in fires.size():
		var f := fires[i]
		f.light_energy = 2.4 + sin(_t * 9.0 + i * 1.7) * 0.35 + sin(_t * 23.0 + i) * 0.2


# ------------------------------------------------------------------ helpers
## World position of city-local (u east, v south) on the ground.
func _w(u: float, v: float) -> Vector3:
	var x := C.x + u
	var z := C.y + v
	return Vector3(x, terrain.height_at(x, z), z)


func place(name: String, u: float, v: float, yaw := 0.0, collide := true) -> Node3D:
	if name in MAP_KINDS:
		footprints.append([name, C.x + u, C.y + v, yaw, ""])
	return Props.place(self, name, _w(u, v), yaw, collide)


func _foot(name: String, yaw: float) -> Vector2:
	var sz: Array = Props.manifest()[name].size
	var f := Vector2(sz[0], sz[2])
	return Vector2(f.y, f.x) if absf(sin(yaw)) > 0.7 else f


func _free(r: Rect2) -> bool:
	for t in _taken:
		if t.intersects(r):
			return false
	return true


func _reserve(r: Rect2) -> void:
	_taken.append(r)


func build_at(name: String, u: float, v: float, yaw := 0.0, margin := 1.0) -> Node3D:
	var f := _foot(name, yaw)
	_reserve(Rect2(u - f.x / 2 - margin, v - f.y / 2 - margin, f.x + margin * 2, f.y + margin * 2))
	return place(name, u, v, yaw)


## yaw that turns a model's front (+z) towards direction (du, dv)
static func _face(du: float, dv: float) -> float:
	return atan2(du, dv)


func _light(n: Node3D, at: Vector3, colour: Color, rng: float, always := false) -> void:
	if not _client:
		return
	var l := OmniLight3D.new()
	l.light_color = colour
	l.light_energy = 2.4 if always else 0.0
	l.omni_range = rng
	l.shadow_enabled = false
	l.position = at
	l.distance_fade_enabled = true
	l.distance_fade_begin = 90.0
	l.distance_fade_length = 30.0
	n.add_child(l)
	if always:
		fires.append(l)
	else:
		lights.append(l)


# ------------------------------------------------------------------ walls
## Each side: towers every 34 m from the corners in, the gap filled by 22 m
## curtains (alternately set 0.3 m out so overlapping lengths never z-fight);
## the west side has the great gate in its middle.
func _walls() -> void:
	var towers: Array[float] = [-L, -L + 34.0, -L + 68.0, L - 68.0, L - 34.0, L]
	for side in 4:
		var yaw: float = [PI, PI / 2, 0.0, -PI / 2][side]       # outer face: north, east, south, west
		var west := side == 3
		var occupied: Array = []                         # [from, to] along the side
		for t in towers:
			occupied.append([t - 6.0, t + 6.0])
		if west:
			occupied.append([-GATE_HALF, GATE_HALF])
		else:
			occupied.append([-6.0, 6.0])
		occupied.sort_custom(func(a, b): return a[0] < b[0])
		for t in towers:
			if absf(t) < L:                              # corner towers once (on N and S)
				_tower(side, t, yaw)
			elif side == 0 or side == 2:
				_tower(side, t, yaw)
		if not west:
			_tower(side, 0.0, yaw)
		var k := 0
		for i in occupied.size() - 1:
			var a: float = occupied[i][1]
			var b: float = occupied[i + 1][0]
			var gap := b - a
			if gap < 0.5:
				continue
			var n := ceili(gap / 22.0)
			var step := (gap - 22.0) / maxf(n - 1, 1)
			for j in n:
				var mid := a + 11.0 + (step * j if n > 1 else (gap - 22.0) / 2.0)
				_wall(side, mid, yaw, 0.3 if k % 2 == 1 else 0.0)
				k += 1
	place("byz_gate", -L, 0.0, PI / 2)
	# Janissaries at the gate: just inside, either side of the passage, facing in
	for s in [-1, 1]:
		npc_spots.append([_w(-L + 11.0, s * 4.6), PI / 2, "janissary"])
	# and two outside, guarding the approach
	for s in [-1, 1]:
		npc_spots.append([_w(-L - 9.0, s * 5.0), -PI / 2, "janissary"])


func _side_pos(side: int, t: float, out := 0.0) -> Vector2:
	match side:
		0: return Vector2(t, -L - out)
		1: return Vector2(L + out, t)
		2: return Vector2(t, L + out)
		_: return Vector2(-L - out, t)


func _tower(side: int, t: float, yaw: float) -> void:
	var p := _side_pos(side, t, 1.0)
	place("byz_tower", p.x, p.y, yaw)


func _wall(side: int, t: float, yaw: float, out: float) -> void:
	var p := _side_pos(side, t, out)
	place("byz_wall", p.x, p.y, yaw)


# ------------------------------------------------------------------ layout
func _reserve_streets() -> void:
	_reserve(Rect2(-L - 20.0, -11.0, 2.0 * L + 40.0, 22.0))      # the avenue
	_reserve(Rect2(34.0, -L, 12.0, 2.0 * L))                     # the north-south street
	_reserve(Rect2(-64.0, -31.0, 48.0, 62.0))                    # the plaza
	# the wall walk: nothing within 9 m of the walls
	_reserve(Rect2(-L - 10.0, -L - 10.0, 2.0 * L + 20.0, 19.0))
	_reserve(Rect2(-L - 10.0, L - 9.0, 2.0 * L + 20.0, 19.0))
	_reserve(Rect2(-L - 10.0, -L - 10.0, 19.0, 2.0 * L + 20.0))
	_reserve(Rect2(L - 9.0, -L - 10.0, 19.0, 2.0 * L + 20.0))


func _landmarks() -> void:
	build_at("grand_mosque", 10.0, -62.0, 0.0, 2.0)
	# a cypress row along the mosque court and a garden behind the palace gate
	for v in [-34.0, -46.0, -58.0, -70.0, -82.0]:
		for u in [-15.0, 35.0]:
			place("cypress", u, v, _rng.randf() * TAU)
	build_at("bazaar", 10.0, 40.0, 0.0, 1.5)
	for i in 8:
		var u := 10.0 - 22.0 + 44.0 * (i + 0.5) / 8.0
		if i % 3 == 1:
			npc_spots.append([_w(u, 40.0 - 9.6), PI, "c_townsfolk"])
	build_at("hammam", 62.0, 46.0, PI, 1.5)
	build_at("small_mosque", -82.0, 58.0, PI, 1.5)
	build_at("round_tower", 72.0, -82.0, 0.0, 2.0)
	build_at("palace_gate", 82.0, 0.0, PI / 2, 0.5)
	for u in [96.0, 104.0]:
		for v in [-36.0, -26.0, -16.0, 16.0, 26.0, 36.0]:
			place("cypress", u, v, _rng.randf() * TAU)
	_reserve(Rect2(90.0, -42.0, 20.0, 84.0))
	for p in [Vector2(55.0, -22.0), Vector2(-90.0, -26.0)]:
		build_at("sebil", p.x, p.y, 0.0, 1.0)
	npc_spots.append([_w(86.0, 18.0), -PI / 2, "janissary"])
	npc_spots.append([_w(86.0, -18.0), -PI / 2, "janissary"])


## The plaza: the obelisk, a fountain, shops along its north and south sides
## (with the city's traders in front), stalls between.
func _plaza() -> void:
	place("obelisk", -40.0, -17.0, 0.0)
	place("sebil", -40.0, 19.0, 0.0)
	var roles := ["c_armorer", "c_weaponsmith", "c_jeweller", "c_apothecary", "c_blacksmith", "c_townsfolk"]
	var k := 0
	for s in [-1.0, 1.0]:
		for u in [-55.0, -40.0, -25.0]:
			var yaw := 0.0 if s < 0 else PI
			place("house_shop", u, s * 37.0, yaw)
			_reserve(Rect2(u - 6.5, s * 37.0 - 5.0, 13.0, 10.0))
			npc_spots.append([_w(u, s * 30.8), yaw, roles[k]])
			k += 1
	for s in [-1.0, 1.0]:
		for u in [-57.0, -51.0, -29.0, -23.0]:
			var yaw := 0.0 if s < 0 else PI
			place("bazaar_stall", u, s * 23.5, yaw)
			stall_spots.append([_w(u, s * 23.5) + Vector3(0, 0, -0.1).rotated(Vector3.UP, yaw), yaw])
	# townsfolk about the plaza
	for p in [Vector2(-48.0, -6.0), Vector2(-33.0, 7.0), Vector2(-60.0, 10.0)]:
		npc_spots.append([_w(p.x, p.y), _rng.randf() * TAU, "c_townsfolk"])


## Oil lamps down both sides of the avenue and the north-south street.
func _avenue() -> void:
	var u := -98.0
	while u < 76.0:
		if u < -64.0 or u > -16.0:
			for s in [-1, 1]:
				var n := place("oil_lamp", u, s * 9.5, 0.0)
				_light(n, Vector3(0, 3.1, 0), Color(1.0, 0.66, 0.34), 10.0)
		u += 16.0
	var v := -96.0
	while v < 100.0:
		if absf(v) > 14.0:
			var n := place("oil_lamp", 34.5, v, 0.0)
			_light(n, Vector3(0, 3.1, 0), Color(1.0, 0.66, 0.34), 10.0)
		v += 18.0
	# lamps round the plaza
	for p in [Vector2(-64.0, -18.0), Vector2(-64.0, 18.0), Vector2(-16.0, -18.0), Vector2(-16.0, 18.0)]:
		var n := place("oil_lamp", p.x, p.y, 0.0)
		_light(n, Vector3(0, 3.1, 0), Color(1.0, 0.66, 0.34), 11.0)


## Fill the quarters with houses facing the nearest street.
func _houses() -> void:
	var v := -L + 14.0
	while v < L - 8.0:
		var u := -L + 14.0
		while u < L - 8.0:
			_try_house(u + _rng.randf_range(-0.8, 0.8), v + _rng.randf_range(-0.6, 0.6))
			u += 13.5
		v += 14.0


func _try_house(u: float, v: float) -> void:
	var face := 0.0 if v < 0.0 else PI                 # towards the avenue
	if absf(u - 40.0) < 30.0 and absf(v) > 24.0:
		face = -PI / 2 if u > 40.0 else PI / 2          # towards the north-south street
	var kind: String = HOUSES[_rng.randi() % HOUSES.size()]
	for kd in [kind, "house_ochre"]:
		for yaw in [face, face + PI / 2]:
			var f := _foot(kd, yaw)
			var r := Rect2(u - f.x / 2 - 0.4, v - f.y / 2 - 0.4, f.x + 0.8, f.y + 0.8)
			if _free(r):
				_reserve(r)
				place(kd, u, v, yaw)
				if _rng.randf() < 0.18:
					var o := Vector3(0, 0, f.y / 2 + 2.0).rotated(Vector3.UP, yaw)
					if _free(Rect2(u + o.x - 1.0, v + o.z - 1.0, 2.0, 2.0)):
						place("cypress", u + o.x * 0.9, v + o.z * 0.9 + 0.0, _rng.randf() * TAU)
				return


# ------------------------------------------------------------------ the ravine
## Braziers along the track every ~60 m, alternating sides; the watch post at
## the mouth, a gibbet, wrecked carts, bones, dead trees and fallen rock.
func _ravine() -> void:
	var pts: Array = Terrain.RAVINE
	var acc := 30.0
	var side := 1.0
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]
		var b: Vector2 = pts[i + 1]
		var seg := a.distance_to(b)
		var dir := (b - a) / seg
		var nrm := Vector2(-dir.y, dir.x)
		var s := acc
		while s < seg:
			var p := a + dir * s + nrm * side * 7.5
			if p.x > 560.0 and p.x < 1120.0:
				var n := Props.place(self, "brazier", Vector3(p.x, terrain.height_at(p.x, p.y), p.y), 0.0, true)
				_light(n, Vector3(0, 1.6, 0), Color(1.0, 0.42, 0.14), 16.0, true)
			side = -side
			s += 58.0
		acc = s - seg
	var post := Vector2(612.0, -2.0)
	Props.place(self, "ravine_post", Vector3(post.x, terrain.height_at(post.x, post.y), post.y), 0.4, true)
	var deco := [
		["hanging_cage", 700.0, 26.0, 1.2], ["hanging_cage", 905.0, -58.0, -0.6], ["hanging_cage", 1030.0, -40.0, 2.0],
		["cart_wreck", 655.0, -10.0, 0.3], ["cart_wreck", 845.0, -36.0, 2.4],
		["bones", 740.0, 40.0, 0.0], ["ribcage", 728.0, 60.0, 1.0], ["skull_tusk", 990.0, -84.0, 0.5],
		["ribcage", 975.0, -112.0, 2.2], ["bones", 1000.0, -100.0, 1.4], ["bones", 868.0, -60.0, 0.6],
		["column_broken", 1048.0, 46.0, 0.0], ["column_fallen", 1030.0, 22.0, 0.8], ["standing_stone", 1052.0, 22.0, 0.2],
		["skull_tusk", 1150.0, 10.0, -1.4],
	]
	for d in deco:
		var x: float = d[1]
		var z: float = d[2]
		if Props.manifest().has(d[0]):
			Props.place(self, d[0], Vector3(x, terrain.height_at(x, z), z), d[3], true)
	if not _client:
		return
	# dead trees and rock along the walls' feet
	var models := ["DeadTree_1", "DeadTree_2", "DeadTree_3", "TwistedTree_1", "Rock_Medium_1", "Rock_Medium_2", "Rock_Medium_3"]
	for i in 70:
		var t := _rng.randf()
		var k := mini(int(t * (pts.size() - 1)), pts.size() - 2)
		var a: Vector2 = pts[k]
		var b: Vector2 = pts[k + 1]
		var p := a.lerp(b, _rng.randf())
		var dir := (b - a).normalized()
		p += Vector2(-dir.y, dir.x) * (_rng.randf_range(9.0, 14.0) * (1.0 if _rng.randf() < 0.5 else -1.0))
		if p.x < 600.0 or p.x > 1110.0:
			continue
		var nm: String = models[_rng.randi() % models.size()]
		var path := "res://assets/nature/%s.gltf" % nm
		if not ResourceLoader.exists(path):
			continue
		var m: Node3D = (load(path) as PackedScene).instantiate()
		m.position = Vector3(p.x, terrain.height_at(p.x, p.y) - 0.2, p.y)
		m.rotation.y = _rng.randf() * TAU
		m.scale = Vector3.ONE * _rng.randf_range(0.9, 1.5)
		add_child(m)
