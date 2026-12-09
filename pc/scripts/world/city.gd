class_name City
extends Node3D
## Dunhuang Gate: the walled eastern caravan city at the centre of the region.
## Square walls with four gate towers, two paved avenues, a central plaza, the
## governor's hall, the palace, temples, a caravanserai and inns, a canal with
## stone bridges, and dense merchant and residential quarters.

var terrain: Terrain
var lights: Array[OmniLight3D] = []
var npc_spots: Array = []         # [pos, yaw, role]
var shop_fronts: Array = []       # [pos, yaw]: in front of a shop, facing the street
var stall_spots: Array = []       # [pos, yaw]: behind a market stall's counter
var _taken: Array[Rect2] = []     # occupied ground (x, z) for the fill pass
## Every building and plaza piece as placed, for the illustrated map
## (WorldMapArt draws their real footprints and roofs): [name, x, z, yaw, roof].
var footprints: Array = []
const MAP_KINDS := ["hall", "pagoda", "house", "house_tall", "paifang", "market_stall", "well", "stage_dais",
	"palace", "inn", "caravanserai", "temple", "temple_jade", "pavilion", "drum_tower", "shop_row",
	"tailor_shop", "weapon_shop", "jewel_shop", "herb_shop"]
var _rng := RandomNumberGenerator.new()
const H := Terrain.CITY_HALF - 8.0  # wall line
const BRIDGES := [-64.0, 0.0, 64.0]


func build(t: Terrain) -> void:
	terrain = t
	_rng.seed = 42
	_walls()
	_avenues()
	_plaza()
	_canal()
	_landmarks()
	_districts()


func _y(x: float, z: float) -> float:
	return terrain.height_at(x, z)


func place(name: String, x: float, z: float, yaw := 0.0, collide := true, roof := "") -> Node3D:
	if name in MAP_KINDS:
		footprints.append([name, x, z, yaw, roof])
	return Props.place(self, name, Vector3(x, _y(x, z), z), yaw, collide, roof)


## Footprint (x, z size) of a model turned by `yaw`, from the manifest.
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


## Place a building and reserve its footprint (plus a margin).
func build_at(name: String, x: float, z: float, yaw := 0.0, roof := "", margin := 1.0) -> Node3D:
	var f := _foot(name, yaw)
	_reserve(Rect2(x - f.x / 2 - margin, z - f.y / 2 - margin, f.x + margin * 2, f.y + margin * 2))
	return place(name, x, z, yaw, true, roof)


func _walls() -> void:
	# gates: N/S tunnels run along z (no rotation), E/W rotated
	place("gate_tower", 0, -H, 0)
	place("gate_tower", 0, H, PI)
	place("gate_tower", H, 0, PI / 2)
	place("gate_tower", -H, 0, -PI / 2)
	for s in [-1, 1]:
		for t in [25.0, 45.0, 65.0, 85.0, 105.0]:
			place("city_wall", s * t, -H, 0)
			place("city_wall", s * t, H, PI)
			place("city_wall", H, s * t, PI / 2)
			place("city_wall", -H, s * t, -PI / 2)
	for sx in [-1, 1]:
		for sz in [-1, 1]:
			place("wall_tower", sx * H, sz * H, 0)
	# flanking towers at the gates, flush against the gatehouse (it is 30 m
	# wide, a tower body 10 m: centre 15 + 5, overlapped 0.4 m) so wall, tower and gate join
	for s in [-1, 1]:
		place("wall_tower", s * 19.6, -H - 1.0, 0)
		place("wall_tower", s * 19.6, H + 1.0, 0)
		place("wall_tower", H + 1.0, s * 19.6, 0)
		place("wall_tower", -H - 1.0, s * 19.6, 0)
	# two guards at each gate: just inside, either side of the passage, facing
	# into the city
	for p in [Vector3(0, 0, -H + 10.5), Vector3(0, 0, H - 10.5), Vector3(H - 10.5, 0, 0), Vector3(-H + 10.5, 0, 0)]:
		for s in [-1, 1]:
			var off := Vector3(s * 4.6, 0, 0) if absf(p.z) > 1 else Vector3(0, 0, s * 4.6)
			npc_spots.append([p + off, atan2(-p.x, -p.z), "guard"])


func _avenues() -> void:
	# lantern posts lining both avenues
	for k in range(-6, 7):
		if absi(k) < 2:
			continue
		var t := k * 17.0
		for s in [-1, 1]:
			if absf(t - Terrain.CANAL_Z) > Terrain.CANAL_HALF + 3.0:
				_lantern(Vector3(s * 13.0, 0, t), PI / 2 * -s)
			_lantern(Vector3(t, 0, s * 13.0), 0.0 if s > 0 else PI)


func _lantern(p: Vector3, yaw: float) -> void:
	var n := place("lantern_post", p.x, p.z, yaw)
	var l := OmniLight3D.new()
	l.light_color = Color(1.0, 0.6, 0.3)
	l.light_energy = 0.0             # switched on at dusk by the day cycle
	l.omni_range = 9.0
	l.shadow_enabled = false
	l.position = Vector3(0.95, 2.9, 0)
	l.distance_fade_enabled = true
	l.distance_fade_begin = 80.0
	l.distance_fade_length = 30.0
	n.add_child(l)
	lights.append(l)


func _plaza() -> void:
	place("stage_dais", 0, 0, 0)
	place("paifang", 0, 30, 0)
	place("paifang", 0, -30, PI)
	place("paifang", 30, 0, PI / 2)
	place("paifang", -30, 0, -PI / 2)
	build_at("hall", 0, -78, 0)
	place("well", -17, 15)                       # (moved aside for the jeweller's shop)
	place("well", -17, -15)                      # (moved aside for the apothecary)
	# the armourer's clothing shop on the plaza, its open front to the avenue
	place("tailor_shop", 28, 24, -PI / 2)
	npc_spots.append([Vector3(21.0, 0, 24), -PI / 2, "armorer"])
	# the weaponsmith's forge opposite it, across the east-west avenue
	var forge := place("weapon_shop", 28, -24, -PI / 2)
	var fl := OmniLight3D.new()                  # the forge glows day and night
	fl.light_color = Color(1.0, 0.45, 0.15)
	fl.light_energy = 1.6
	fl.omni_range = 4.5
	fl.shadow_enabled = false
	fl.position = Vector3(-3.9, 1.9, -1.9)
	fl.distance_fade_enabled = true
	fl.distance_fade_begin = 50.0
	fl.distance_fade_length = 20.0
	forge.add_child(fl)
	npc_spots.append([Vector3(21.0, 0, -24), -PI / 2, "weaponsmith"])
	# the jeweller's house on the west side of the plaza, facing the armourer
	place("jewel_shop", -28, 24, PI / 2)
	npc_spots.append([Vector3(-21.0, 0, 24), PI / 2, "jeweller"])
	# the apothecary (HP / MP potions) beside it, facing the weaponsmith's forge
	place("herb_shop", -28, -24, PI / 2)
	npc_spots.append([Vector3(-21.0, 0, -24), PI / 2, "apothecary"])
	for x in [-24.0, -12.0, 12.0, 24.0]:
		place("banner", x, -33.0, 0.0)
		place("banner", x, 33.0, PI)
	# the plaza, the avenues and the gate approaches stay open
	_reserve(Rect2(-36, -36, 72, 72))
	_reserve(Rect2(-14, -H, 28, H * 2))
	_reserve(Rect2(-H, -14, H * 2, 28))
	_reserve(Rect2(40, -19, 66, 38))         # market stalls on the east-west avenue
	_reserve(Rect2(-106, -19, 66, 38))
	npc_spots.append([Vector3(4.5, 0, -63.5), 0.0, "governor"])     # at the hall's steps


## The canal: stone embankments with parapets on both banks, open only where
## the three stone bridges cross; willow-like trees are left to the fill pass.
func _canal() -> void:
	var cz := Terrain.CANAL_Z
	var hw := Terrain.CANAL_HALF
	_reserve(Rect2(-H, cz - hw - 3.0, H * 2, hw * 2 + 6.0))
	for bx: float in BRIDGES:
		Props.place(self, "canal_bridge", Vector3(bx, Terrain.CITY_Y, cz), 0.0)
	# wall runs between the bridges (segments overlap to fill each run exactly)
	var edges := [-H + 3.5]
	for bx: float in BRIDGES:
		edges.append(bx - 3.5)
		edges.append(bx + 3.5)
	edges.append(H - 3.5)
	for i in range(0, edges.size(), 2):
		var a: float = edges[i]
		var b: float = edges[i + 1]
		var n := maxi(1, ceili((b - a) / 10.0))
		for k in n:
			var x := a + 5.0 + (b - a - 10.0) * (float(k) / maxf(1.0, n - 1.0)) if n > 1 else (a + b) / 2.0
			Props.place(self, "canal_wall", Vector3(x, Terrain.CITY_Y, cz + hw), 0.0)
			Props.place(self, "canal_wall", Vector3(x, Terrain.CITY_Y, cz - hw), PI)
	for bx: float in BRIDGES:                  # lanterns at the bridge heads
		for s in [-1, 1]:
			_lantern(Vector3(bx + 5.0, 0, cz + s * (hw + 4.0)), PI)
			_lantern(Vector3(bx - 5.0, 0, cz + s * (hw + 4.0)), 0.0)


## Landmarks: palace, temples, caravanserai, inns, drum tower, pavilions.
func _landmarks() -> void:
	build_at("palace", -80, -90, 0.0, "", 2.0)
	build_at("temple", 82, -104, 0.0)
	build_at("pagoda", 64, -70, 0.0)
	build_at("pavilion", 104, -72, 0.0)
	build_at("caravanserai", -84, 42, PI, "", 2.0)
	build_at("inn", 62, 26, PI)
	build_at("inn", -58, -24, 0.0)
	build_at("drum_tower", 44, 110, PI)
	build_at("temple_jade", -72, 108, PI)
	build_at("pavilion", -32, 102, 0.0)
	build_at("pavilion", 96, 98, 0.0)
	build_at("pagoda", 98, 50, 0.0)


func _districts() -> void:
	# shop rows lining the avenues (fronts facing the street)
	for s in [-1, 1]:
		for t in [-108.0, -72.0, 50.0, 108.0]:
			var r := Rect2(s * 26.0 - 8.0, t - 17.0, 16.0, 34.0)
			if _free(r):
				build_at("shop_row", s * 26.0, t, -PI / 2 * s, "", 0.5)
				_shop_fronts(Vector3(s * 26.0, 0, t), -PI / 2 * s)
		for t in [-104.0, -68.0, 46.0, 104.0]:
			var r := Rect2(t - 17.0, s * 26.0 - 8.0, 34.0, 16.0)
			if _free(r):
				build_at("shop_row", t, s * 26.0, 0.0 if s < 0 else PI, "", 0.5)
				_shop_fronts(Vector3(t, 0, s * 26.0), 0.0 if s < 0 else PI)
	# market stalls along the east-west avenue
	for k in range(3, 7):
		for s in [-1, 1]:
			_stall(k * 16.0 * s, 16.5, PI)
			_stall(k * 16.0 * s, -16.5, 0)
	# banners along the avenues
	for k in range(-7, 8):
		if absi(k) < 3:
			continue
		place("banner", 14.5, k * 16.0 + 8.0, -PI / 2, true)
		place("banner", k * 16.0 + 8.0, -14.5, 0.0, true)
	# dense quarters: every cell gets a house; a few offsets and both turns are
	# tried so the houses pack round the landmarks
	var roofs := ["", "", "", "red", "red", "jade", "gold", "blue"]
	var offs := [Vector2.ZERO, Vector2(2, 0), Vector2(-2, 0), Vector2(0, 2), Vector2(0, -2), Vector2(2, 2), Vector2(-2, -2), Vector2(2, -2), Vector2(-2, 2)]
	for origin: float in [-H + 10.5, -H + 16.0]:
		_fill_houses(origin, roofs, offs)
	# street clutter in the gaps that are left: crates, wells, stalls
	var z := -H + 7.0
	while z <= H - 7.0:
		var x := -H + 7.0
		while x <= H - 7.0:
			var c := Vector2(x + _rng.randf_range(-1.5, 1.5), z + _rng.randf_range(-1.5, 1.5))
			var r := Rect2(c.x - 3.0, c.y - 2.0, 6.0, 4.0)
			if _free(r) and absf(c.x) > 16.0 and absf(c.y) > 16.0 and _rng.randf() < 0.45:
				var roll := _rng.randf()
				var kind := "crates" if roll < 0.55 else ("market_stall" if roll < 0.85 else "well")
				if kind == "market_stall":
					_stall(c.x, c.y, _rng.randi_range(0, 3) * PI / 2)
				else:
					place(kind, c.x, c.y, _rng.randi_range(0, 3) * PI / 2)
				_reserve(r)
			x += 7.5
		z += 7.5
	_shopkeepers()


## The merchant, the smith and the townsfolk stand in front of shops: first
## one per row (the rows nearest the plaza first), then the other shop doors.
func _shopkeepers() -> void:
	var rows := {}
	for f in shop_fronts:
		var key: String = f[2]
		if not rows.has(key) or f[0].length() < rows[key][0].length():
			rows[key] = f
	var best: Array = rows.values()
	best.sort_custom(func(a, b): return a[0].length() < b[0].length())
	var rest := shop_fronts.filter(func(f): return not best.has(f))
	rest.sort_custom(func(a, b): return a[0].length() < b[0].length())
	best.append_array(rest)
	var roles := ["merchant", "blacksmith", "townsfolk", "townsfolk", "townsfolk", "townsfolk"]
	for i in mini(roles.size(), best.size()):
		npc_spots.append([best[i][0], best[i][1], roles[i]])


## Spots in front of the three shops of a shop row at `pos` turned by `yaw`.
func _shop_fronts(pos: Vector3, yaw: float) -> void:
	for lx in [-10.5, -0.5, 10.0]:
		shop_fronts.append([pos + Vector3(lx, 0, 6.6).rotated(Vector3.UP, yaw), yaw, "%d|%d" % [roundi(pos.x), roundi(pos.z)]])


## A market stall with a spot for its (purely decorative) seller behind it.
func _stall(x: float, z: float, yaw: float) -> void:
	place("market_stall", x, z, yaw)
	stall_spots.append([Vector3(x, 0, z) + Vector3(0, 0, -1.55).rotated(Vector3.UP, yaw), yaw])


## Fill the quarters with blocks of attached houses: three houses to a block
## along x and two along z, with alleys between the blocks.
func _fill_houses(origin: float, roofs: Array, offs: Array) -> void:
	var zs: Array[float] = []
	var z := origin
	var k := 0
	while z <= H - 6.0:
		zs.append(z)
		z += 12.0 + (4.5 if k % 2 == 1 else 0.0)
		k += 1
	var xs: Array[float] = []
	var x := origin
	k = 0
	while x <= H - 6.0:
		xs.append(x)
		x += 13.4 + (4.5 if k % 3 == 2 else 0.0)
		k += 1
	for zz in zs:
		for xx in xs:
			_try_house(xx, zz, roofs, offs)


func _try_house(x: float, z: float, roofs: Array, offs: Array) -> void:
	var face: float
	if absf(x) < absf(z):
		face = -PI / 2 if x > 0 else PI / 2
	else:
		face = PI if z > 0 else 0.0
	var kinds := ["house_tall", "house"] if _rng.randf() < 0.5 else ["house", "house_tall"]
	for kind: String in kinds:
		for yaw: float in [face, face + PI / 2]:
			for o: Vector2 in offs:
				var f := _foot(kind, yaw)
				var c := Vector2(x, z) + o
				var r := Rect2(c.x - f.x / 2 - 0.3, c.y - f.y / 2 - 0.3, f.x + 0.6, f.y + 0.6)
				if r.position.x < -H + 4.5 or r.end.x > H - 4.5 or r.position.y < -H + 4.5 or r.end.y > H - 4.5:
					continue
				if _free(r):
					build_at(kind, c.x, c.y, yaw, roofs[_rng.randi() % roofs.size()], 0.3)
					return
