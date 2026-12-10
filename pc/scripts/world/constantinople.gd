class_name Constantinople
extends Node3D
## Constantinople: the Ottoman city on the plateau at the end of the
## Nightshade Ravine, and the dressing of the ravine itself.
##
## The city: the land walls (limestone banded with brick, square and
## octagonal towers, a lower outer wall in front of the west side) with four
## gates: the great triple-arched gate on the west where the ravine road comes
## in, and lesser gates north, south and east that open on the plains. From
## the great gate the main avenue bends gently east past the plaza (obelisk,
## fountain kiosk, two shop arcades and stalls) to the palace gate and its
## cypress garden; streets wind from the plaza to the north and south gates and
## from the avenue to the east gate. The great mosque and its court stand north
## of the avenue, the covered bazaar south of it; a caravanserai, a bath house,
## a neighbourhood mosque with its graves and a round watch tower in the
## quarters; timber houses (konak) line every street, plane trees and
## cypresses in the gaps, iron lamps along the streets.
## The ravine: braziers burning along the track (always lit: it is dark down
## there), a ruined watch post, a gibbet, dead trees, bones and rubble.
## Every model is project-original (tools/pc/build_ottoman.py).

const C := Terrain.CITY2                 # centre (x, z)
const L := 113.0                         # wall line (from the centre)
const GATE_HALF := 22.6                  # half the great gate's width
## The gates: [side (0 N, 1 E, 2 S, 3 W), position along the side, half width]
const GATES := [[3, 0.0, 22.6], [0, -50.0, 14.6], [2, -50.0, 14.6], [1, 55.0, 14.6]]
const KONAK := ["konak_1", "konak_2", "konak_3", "konak_4", "konak_5", "konak_6", "konak_7", "konak_8"]
const MAP_KINDS := ["grand_mosque", "small_mosque", "bazaar", "han", "hammam", "round_tower", "palace_gate", "obelisk",
	"cesme", "shop_row", "bazaar_stall", "graves", "great_gate", "side_gate", "land_wall", "tower_sq", "tower_oct",
	"outer_wall", "outer_tower", "konak_1", "konak_2", "konak_3", "konak_4", "konak_5", "konak_6", "konak_7", "konak_8"]
## The streets (city-local polylines u east, v south) and their half widths.
const STREETS := [
	# the avenue: great gate -> plaza -> palace gate
	[[Vector2(-140, 0), Vector2(-100, 1), Vector2(-72, 0), Vector2(-20, 0), Vector2(4, 5), Vector2(30, 7),
		Vector2(52, 4), Vector2(72, 0)], 8.0],
	# plaza -> north gate
	[[Vector2(-44, -26), Vector2(-46, -50), Vector2(-52, -72), Vector2(-50, -95), Vector2(-50, -130)], 5.0],
	# plaza -> south gate
	[[Vector2(-44, 26), Vector2(-40, 48), Vector2(-46, 72), Vector2(-50, 95), Vector2(-50, 130)], 5.0],
	# avenue -> east gate
	[[Vector2(44, 8), Vector2(52, 26), Vector2(68, 44), Vector2(92, 54), Vector2(130, 55)], 5.0],
	# lanes
	[[Vector2(-100, 1), Vector2(-96, -30), Vector2(-84, -62), Vector2(-52, -72)], 3.6],
	[[Vector2(-100, 1), Vector2(-94, 34), Vector2(-76, 56), Vector2(-46, 72)], 3.6],
	[[Vector2(4, 5), Vector2(2, 26), Vector2(-6, 60), Vector2(-40, 48)], 3.6],
	[[Vector2(52, 26), Vector2(40, 62), Vector2(26, 92), Vector2(-50, 95)], 3.6],
	[[Vector2(52, 4), Vector2(56, -26), Vector2(44, -100)], 3.6],
]
const PLAZA := Rect2(-72, -26, 52, 52)

var terrain: Terrain
var lights: Array[OmniLight3D] = []      # lamps: lit at dusk by the day cycle
var fires: Array[OmniLight3D] = []       # the ravine's braziers: always lit, flickering
var npc_spots: Array = []                # [pos, yaw, role]
var stall_spots: Array = []              # [pos, yaw]
var footprints: Array = []               # [name, x, z, yaw, roof] for the map
var _taken: Array[Rect2] = []
var _street_pts: Array = []              # samples along every street: [point, half width]
var _paved := PackedByteArray()          # 1 m grid over the city: 1 where a street or the plaza is
const GRID_O := -L - 30.0                # the grid's first cell (u and v)
const GRID_N := 286
var _rng := RandomNumberGenerator.new()
var _client := true
var _t := 0.0


func build(t: Terrain, client := true) -> void:
	terrain = t
	_client = client
	_rng.seed = 1453
	_walls()
	_streets()
	_landmarks()
	_plaza()
	_lamps()
	_houses()
	_trees()
	_ravine()
	set_process(client and not fires.is_empty())


func _process(dt: float) -> void:
	_t += dt
	for i in fires.size():
		var f := fires[i]
		f.light_energy = 5.0 + sin(_t * 9.0 + i * 1.7) * 0.7 + sin(_t * 23.0 + i) * 0.4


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
	# clear of the streets (their true round-ended shape, from the grid)
	# (the cells whose centres lie inside r)
	var i0 := clampi(int(ceil(r.position.x - GRID_O - 0.5)), 0, GRID_N - 1)
	var i1 := clampi(int(floor(r.end.x - GRID_O - 0.5)), 0, GRID_N - 1)
	var j0 := clampi(int(ceil(r.position.y - GRID_O - 0.5)), 0, GRID_N - 1)
	var j1 := clampi(int(floor(r.end.y - GRID_O - 0.5)), 0, GRID_N - 1)
	for j in range(j0, j1 + 1):
		for i in range(i0, i1 + 1):
			if _paved[j * GRID_N + i]:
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
	l.light_energy = 5.0 if always else 0.0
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


## Is (u, v) on a street or the plaza?
func on_street(u: float, v: float, pad := 0.0) -> bool:
	if PLAZA.grow(pad).has_point(Vector2(u, v)):
		return true
	for s in _street_pts:
		if (s[0] as Vector2).distance_to(Vector2(u, v)) < float(s[1]) + pad:
			return true
	return false


## The nearest street sample to (u, v): [point, half width]
func _nearest_street(p: Vector2) -> Array:
	var best: Array = _street_pts[0]
	var bd := INF
	for s in _street_pts:
		var d := (s[0] as Vector2).distance_squared_to(p)
		if d < bd:
			bd = d
			best = s
	return best


# ------------------------------------------------------------------ walls
## Each side: towers about every 32 m (square and octagonal in turn, octagonal
## at the corners), none where a gate stands, curtains of 22 m between them
## (alternately set 0.3 m out so overlapping lengths never z-fight); the west
## side has a lower outer wall in front, with small towers.
func _walls() -> void:
	var step := 2.0 * L / 7.0
	for side in 4:
		var yaw: float = [PI, PI / 2, 0.0, -PI / 2][side]       # outer face: north, east, south, west
		var occupied: Array = []                         # [from, to] along the side
		for g in GATES:
			if g[0] == side:
				occupied.append([g[1] - g[2], g[1] + g[2]])
		for k in 8:
			var t := -L + step * k
			var clash := false
			for g in GATES:
				if g[0] == side and absf(t - g[1]) < g[2] + 7.0:
					clash = true
			if clash:
				continue
			var corner := k == 0 or k == 7
			occupied.append([t - 6.4, t + 6.4])
			if corner and (side == 1 or side == 3):
				continue                                 # corners once (on N and S)
			var p := _side_pos(side, t, 1.0)
			place("tower_oct" if corner or k % 2 == 0 else "tower_sq", p.x, p.y, yaw)
		occupied.sort_custom(func(a, b): return a[0] < b[0])
		var n_wall := 0
		for i in occupied.size() - 1:
			var a: float = occupied[i][1]
			var b: float = occupied[i + 1][0]
			var gap := b - a
			if gap < 0.5:
				continue
			var n := ceili(gap / 22.0)
			var st := (gap - 22.0) / maxf(n - 1, 1)
			for j in n:
				var mid := a + 11.0 + (st * j if n > 1 else (gap - 22.0) / 2.0)
				var p := _side_pos(side, mid, 0.3 if n_wall % 2 == 1 else 0.0)
				place("land_wall", p.x, p.y, yaw)
				n_wall += 1
	for g in GATES:
		var p := _side_pos(g[0], g[1], 0.0)
		var gy: float = PI / 2 if g[0] % 2 == 1 else 0.0      # passages run across the wall
		place("great_gate" if g[0] == 3 else "side_gate", p.x, p.y, gy)
	# the outer wall before the west side, with a gap at the gate
	var ox := -L - 17.0
	var v := -L + 4.0
	var k := 0
	while v < L - 4.0:
		var mid := v + 11.0
		if absf(mid) > 25.0:
			place("outer_wall", ox - (0.25 if k % 2 else 0.0), mid, -PI / 2)
		if k % 2 == 0 and absf(v) > 16.0:
			place("outer_tower", ox - 1.0, v, -PI / 2)
		v += 22.0
		k += 1
	# Janissaries: at the great gate inside and out, and two at each side gate
	for s in [-1, 1]:
		npc_spots.append([_w(-L + 13.0, s * 5.5), PI / 2, "janissary"])
		npc_spots.append([_w(-L - 11.0, s * 5.5), -PI / 2, "janissary"])
	for g in GATES:
		if g[0] == 3:
			continue
		var inward: Vector2 = [Vector2(0, 1), Vector2(-1, 0), Vector2(0, -1)][g[0]]
		var along: Vector2 = Vector2(inward.y, -inward.x)
		var base: Vector2 = _side_pos(g[0], g[1], 0.0) + inward * 9.0
		for s in [-1.0, 1.0]:
			var q: Vector2 = base + along * s * 4.0
			npc_spots.append([_w(q.x, q.y), _face(inward.x, inward.y), "janissary"])


func _side_pos(side: int, t: float, out := 0.0) -> Vector2:
	match side:
		0: return Vector2(t, -L - out)
		1: return Vector2(L + out, t)
		2: return Vector2(t, L + out)
		_: return Vector2(-L - out, t)


# ------------------------------------------------------------------ layout
func _streets() -> void:
	for st in STREETS:
		var pts: Array = st[0]
		var w: float = st[1]
		for i in pts.size() - 1:
			var a: Vector2 = pts[i]
			var b: Vector2 = pts[i + 1]
			var n := maxi(1, ceili(a.distance_to(b) / 3.0))
			for j in n + 1:
				var p := a.lerp(b, float(j) / n)
				_street_pts.append([p, w])
	_paved.resize(GRID_N * GRID_N)
	_paved.fill(0)
	for sp in _street_pts:
		var p: Vector2 = sp[0]
		var w: float = sp[1]
		for j in range(int(p.y - w - GRID_O) - 1, int(p.y + w - GRID_O) + 2):
			for i in range(int(p.x - w - GRID_O) - 1, int(p.x + w - GRID_O) + 2):
				if i < 0 or j < 0 or i >= GRID_N or j >= GRID_N:
					continue
				# a cell is paved when its centre lies within the street
				if Vector2(GRID_O + i + 0.5, GRID_O + j + 0.5).distance_to(p) < w:
					_paved[j * GRID_N + i] = 1
	_reserve(PLAZA)
	# the wall walk: nothing within 10 m of the walls
	_reserve(Rect2(-L - 30.0, -L - 10.0, 2.0 * L + 40.0, 20.0))
	_reserve(Rect2(-L - 10.0, L - 10.0, 2.0 * L + 20.0, 20.0))
	_reserve(Rect2(-L - 30.0, -L - 10.0, 40.0, 2.0 * L + 20.0))
	_reserve(Rect2(L - 10.0, -L - 10.0, 20.0, 2.0 * L + 20.0))


func _landmarks() -> void:
	# the great mosque, its court towards the avenue
	place("grand_mosque", 10.0, -64.0, 0.0)
	_reserve(Rect2(-18.0, -102.0, 56.0, 82.0))
	# an open forecourt between the avenue and the court's gate, cypresses either side
	_reserve(Rect2(-10.0, -22.0, 40.0, 20.0))
	for u in [-6.0, 26.0]:
		for v in [-8.0, -16.0]:
			place("cypress", u, v, _rng.randf() * TAU)
	for v in [-30.0, -44.0, -58.0, -72.0, -86.0]:
		for u in [-22.0, 42.0]:
			if not on_street(u, v, 1.5):
				place("cypress", u, v, _rng.randf() * TAU)
	build_at("graves", 66.0, -92.0, 0.3, 0.5)
	for p in [Vector2(60.0, -84.0), Vector2(73.0, -99.0)]:
		place("cypress", p.x, p.y, _rng.randf() * TAU)
	# the bazaar south of the avenue, with townsfolk at its doors
	build_at("bazaar", 22.0, 30.0, 0.0, 1.0)
	for i in [1, 4, 6]:
		var u: float = 22.0 - 24.0 + 48.0 * (i + 0.5) / 8.0
		npc_spots.append([_w(u, 30.0 - 9.5), PI, "c_townsfolk"])
	build_at("han", 84.0, -48.0, -PI / 2, 1.0)
	build_at("hammam", 74.0, 84.0, PI, 1.0)
	build_at("small_mosque", -82.0, 82.0, PI, 1.0)
	build_at("graves", -96.0, 60.0, PI / 2, 0.5)
	build_at("round_tower", -84.0, -90.0, 0.0, 1.5)
	# the palace gate at the avenue's end, the palace garden behind
	build_at("palace_gate", 82.0, 0.0, -PI / 2, 0.5)
	for u in [98.0, 104.0]:
		for v in [-28.0, -18.0, 18.0, 28.0]:
			place("cypress", u, v, _rng.randf() * TAU)
	_reserve(Rect2(92.0, -32.0, 20.0, 64.0))
	npc_spots.append([_w(72.0, 12.0), -PI / 2, "janissary"])
	npc_spots.append([_w(72.0, -12.0), -PI / 2, "janissary"])


## The plaza: the obelisk, the fountain kiosk, a shop arcade along its north
## and south sides (with the city's traders in front), stalls between.
func _plaza() -> void:
	place("obelisk", -58.0, -11.0, 0.0)
	place("cesme", -32.0, 12.0, 0.0)
	var roles := ["c_armorer", "c_weaponsmith", "c_jeweller", "c_apothecary", "c_blacksmith", "c_townsfolk"]
	var k := 0
	for s in [-1.0, 1.0]:
		var yaw := 0.0 if s < 0 else PI
		for u in [-58.0, -34.0]:
			place("shop_row", u, s * 30.0, yaw)
			_reserve(Rect2(u - 11.8, s * 30.0 - 3.6, 23.6, 7.2))
		for u in [-64.0, -46.0, -28.0]:
			npc_spots.append([_w(u, s * 24.6), yaw, roles[k]])
			k += 1
	for s in [-1.0, 1.0]:
		var yaw := 0.0 if s < 0 else PI
		for u in [-66.0, -52.0, -40.0, -26.0]:
			place("bazaar_stall", u, s * 15.5, yaw)
			stall_spots.append([_w(u, s * 15.5) + Vector3(0, 0, -0.1).rotated(Vector3.UP, yaw), yaw])
	for p in [Vector2(-48.0, -5.0), Vector2(-36.0, 3.0), Vector2(-62.0, 6.0)]:
		npc_spots.append([_w(p.x, p.y), _rng.randf() * TAU, "c_townsfolk"])


## Iron lamps along every street, alternating sides, and round the plaza.
func _lamps() -> void:
	for st in STREETS:
		var pts: Array = st[0]
		var w: float = st[1]
		var acc := 8.0
		var side := 1.0
		for i in pts.size() - 1:
			var a: Vector2 = pts[i]
			var b: Vector2 = pts[i + 1]
			var seg := a.distance_to(b)
			var dir := (b - a) / seg
			var s := acc
			while s < seg:
				var p: Vector2 = a + dir * s + Vector2(-dir.y, dir.x) * side * (w - 0.8)
				if absf(p.x) < L - 8.0 and absf(p.y) < L - 8.0 and not PLAZA.grow(2.0).has_point(p):
					var n := place("oil_lamp", p.x, p.y, 0.0)
					_light(n, Vector3(0, 3.3, 0), Color(1.0, 0.66, 0.34), 11.0)
				side = -side
				s += 22.0 if w > 4.0 else 28.0
			acc = s - seg
	for p in [Vector2(-72.0, -20.0), Vector2(-72.0, 20.0), Vector2(-20.0, -20.0), Vector2(-20.0, 20.0)]:
		var n := place("oil_lamp", p.x, p.y, 0.0)
		_light(n, Vector3(0, 3.3, 0), Color(1.0, 0.66, 0.34), 12.0)


## Houses: first a row along both sides of every street, each turned to face
## it, then the blocks behind filled in, facing the nearest street.
func _houses() -> void:
	for st in STREETS:
		var pts: Array = st[0]
		var w: float = st[1]
		for side in [-1.0, 1.0]:
			var acc := 2.0
			for i in pts.size() - 1:
				var a: Vector2 = pts[i]
				var b: Vector2 = pts[i + 1]
				var seg := a.distance_to(b)
				var dir := (b - a) / seg
				var nrm: Vector2 = Vector2(-dir.y, dir.x) * side
				var s := acc
				while s < seg:
					var kind: String = KONAK[_rng.randi() % KONAK.size()]
					var sz: Array = Props.manifest()[kind].size
					var depth: float = sz[2]
					var p: Vector2 = a + dir * s + nrm * (w + 0.8 + depth / 2.0)
					var used := _house(kind, p, _face(-nrm.x, -nrm.y))
					if not used:
						# a narrower house may fit the gap
						kind = "konak_5"
						sz = Props.manifest()[kind].size
						p = a + dir * s + nrm * (w + 0.8 + float(sz[2]) / 2.0)
						used = _house(kind, p, _face(-nrm.x, -nrm.y))
					s += (float(sz[0]) + 0.4) if used else 2.0
				acc = s - seg
	var v := -L + 12.0
	while v < L - 10.0:
		var u := -L + 12.0
		while u < L - 10.0:
			var p := Vector2(u + _rng.randf_range(-1.5, 1.5), v + _rng.randf_range(-1.5, 1.5))
			var ns: Array = _nearest_street(p)
			var d: Vector2 = (ns[0] as Vector2) - p
			var k0 := _rng.randi() % KONAK.size()
			for k in 3:
				if _house(KONAK[(k0 + k * 3) % KONAK.size()], p, _face(d.x, d.y)):
					break
			u += 6.0
		v += 6.0


func _house(kind: String, p: Vector2, yaw: float) -> bool:
	if absf(p.x) > L - 10.0 or absf(p.y) > L - 10.0:
		return false
	# snap the facing to whole quarter turns when close (the blocks read tidier)
	for q in [0.0, PI / 2, PI, -PI / 2, -PI]:
		if absf(angle_difference(yaw, q)) < 0.2:
			yaw = q
	var f := _foot(kind, yaw)
	var c := absf(cos(yaw))
	var sn := absf(sin(yaw))
	var sz: Array = Props.manifest()[kind].size
	var ext := Vector2(float(sz[0]) * c + float(sz[2]) * sn, float(sz[0]) * sn + float(sz[2]) * c)
	if c > 0.2 and sn > 0.2:
		f = ext * 0.92
	var r := Rect2(p.x - f.x / 2 - 0.3, p.y - f.y / 2 - 0.3, f.x + 0.6, f.y + 0.6)
	if not _free(r):
		return false
	_reserve(r)
	place(kind, p.x, p.y, yaw)
	return true


## Plane trees and cypresses in the gaps left between the houses (client only:
## the server does not need them).
func _trees() -> void:
	var models := ["CommonTree_1", "CommonTree_2", "CommonTree_4", "CommonTree_5"]
	var v := -L + 10.0
	while v < L - 10.0:
		var u := -L + 10.0
		while u < L - 10.0:
			var p := Vector2(u + _rng.randf_range(-2.0, 2.0), v + _rng.randf_range(-2.0, 2.0))
			var r := Rect2(p.x - 2.5, p.y - 2.5, 5.0, 5.0)
			if _free(r) and _rng.randf() < 0.55:
				_reserve(r)
				# (the same draws on client and server, so both place the same cypresses)
				var cyp := _rng.randf() < 0.45
				var turn := _rng.randf() * TAU
				var pick := _rng.randi() % models.size()
				var scl := _rng.randf_range(1.1, 1.5)
				if cyp:
					place("cypress", p.x, p.y, turn)
				elif _client:
					var path := "res://assets/nature/%s.gltf" % models[pick]
					if ResourceLoader.exists(path):
						var m: Node3D = (load(path) as PackedScene).instantiate()
						m.position = _w(p.x, p.y) - Vector3(0, 0.15, 0)
						m.rotation.y = turn
						m.scale = Vector3.ONE * scl
						add_child(m)
			u += 7.0
		v += 7.0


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
				_light(n, Vector3(0, 1.8, 0), Color(1.0, 0.45, 0.16), 24.0, true)
			side = -side
			s += 42.0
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
