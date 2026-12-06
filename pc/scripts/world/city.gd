class_name City
extends Node3D
## Dunhuang Gate: the walled eastern caravan city at the centre of the region.
## Square walls with four gate towers, two paved avenues, a central plaza, the
## governor's hall, pagodas, merchant streets with stalls and lanterns.

var terrain: Terrain
var lights: Array[OmniLight3D] = []
var npc_spots: Array = []         # [pos, yaw, role]
const H := Terrain.CITY_HALF - 8.0  # wall line


func build(t: Terrain) -> void:
	terrain = t
	_walls()
	_avenues()
	_plaza()
	_districts()


func _y(x: float, z: float) -> float:
	return terrain.height_at(x, z)


func place(name: String, x: float, z: float, yaw := 0.0, collide := true) -> Node3D:
	return Props.place(self, name, Vector3(x, _y(x, z), z), yaw, collide)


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
	for s in [-1, 1]:                    # flanking towers at the gates
		place("wall_tower", s * 22.0, -H - 1.0, 0)
		place("wall_tower", s * 22.0, H + 1.0, 0)
		place("wall_tower", H + 1.0, s * 22.0, 0)
		place("wall_tower", -H - 1.0, s * 22.0, 0)
	for p in [Vector3(0, 0, -H + 14), Vector3(0, 0, H - 14), Vector3(H - 14, 0, 0), Vector3(-H + 14, 0, 0)]:
		for s in [-1, 1]:
			var off := Vector3(s * 7.0, 0, 0) if absf(p.z) > 1 else Vector3(0, 0, s * 7.0)
			npc_spots.append([p + off, atan2(-p.x, -p.z) + PI, "guard"])


func _avenues() -> void:
	# lantern posts lining both avenues
	for k in range(-6, 7):
		if absi(k) < 2:
			continue
		var t := k * 17.0
		for s in [-1, 1]:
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
	place("hall", 0, -78, 0)
	place("pagoda", -70, -72, 0.0)
	place("pagoda", 70, -72, 0.0)
	place("well", 22, 22)
	place("well", -22, -22)
	npc_spots.append([Vector3(6, 0, -52), 0.0, "governor"])
	npc_spots.append([Vector3(-18, 0, 18), PI * 0.75, "merchant"])
	npc_spots.append([Vector3(18, 0, -18), -PI * 0.25, "blacksmith"])
	npc_spots.append([Vector3(7, 0, 15), atan2(-7.0, 9.0), "armorer"])
	npc_spots.append([Vector3(-6, 0, 22), 0.3, "townsfolk"])
	npc_spots.append([Vector3(9, 0, 40), PI, "townsfolk"])


func _districts() -> void:
	# merchant streets: houses facing the avenues, stalls in front
	var rng := RandomNumberGenerator.new()
	rng.seed = 42
	for s in [-1, 1]:
		var z := 44.0
		while z < 116.0:
			var kind := "house_tall" if rng.randf() < 0.35 else "house"
			# along the N-S avenue, both halves of the city
			for half in [-1, 1]:
				place(kind, s * 26.0, half * z, -PI / 2 * s)
			z += 15.0 if kind == "house" else 16.0
		var x := 44.0
		while x < 116.0:
			var kind := "house_tall" if rng.randf() < 0.35 else "house"
			for half in [-1, 1]:
				place(kind, half * x, s * 26.0, 0.0 if s > 0 else PI)
			x += 15.0 if kind == "house" else 16.0
	# market stalls along the east-west avenue
	for k in range(3, 7):
		for s in [-1, 1]:
			place("market_stall", k * 16.0 * s, 17.5, PI)
			place("market_stall", k * 16.0 * s, -17.5, 0)
	# courtyard houses filling the quarters (behind the street fronts)
	for qx in [-1, 1]:
		for qz in [-1, 1]:
			for a in [60.0, 88.0]:
				for b in [60.0, 88.0]:
					var px: float = qx * a
					var pz: float = qz * b
					if pz < -50 and absf(px) > 50 and absf(px) < 95 and absf(pz) < 95:
						continue        # pagoda grounds
					place("house" if rng.randf() < 0.6 else "house_tall", px, pz, rng.randi_range(0, 3) * PI / 2)
