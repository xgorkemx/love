class_name Peaks
extends Node3D
## The great rock forms of the mountains round the region, after the ink
## landscapes: tall karst towers with pines on their heads in clusters of two
## to five, sheer cliff walls set into the mountainsides, layered red Danxia
## buttresses along the desert edge, a natural arch, balanced and leaning
## crags, and boulders and scree heaped at their feet. Some stand to frame the
## view out of a city gate or along a road; most stand on the rim mountains
## and beyond the edge of the land, where they draw the skyline.
##
## The models are tools/pc/build_peaks.py's (assets/peaks/*.glb, two levels of
## detail each, sizes and ground colliders in assets/peaks/peaks.json). Each
## piece is set into the ground where it stands: the height is sampled from
## the terrain here, never written down, so the pieces follow the land when it
## changes. A piece never stands on a road, a river or brook, a site, a monster
## ground or in a city; one that would is left out.
##
## Client and server: world.gd adds this node before the land is built; it
## builds itself as soon as the terrain stands. Every piece inside the walk
## limit gets upright cylinder colliders, on the client and on the game
## server alike (players can climb the rim mountains, so nothing is assumed to
## be out of reach); the server builds only those. Pieces beyond the walk limit
## are pure decoration. tools/unity/export_world.gd writes `placed` for the
## Unity client (world.json "peaks").

const DIR := "res://assets/peaks/"
const LOD_SWITCH := 520.0        # metres at scale 1 for a 100 m piece: the far level beyond
const SMALL_REACH := 480.0       # boulders and scree are not drawn beyond this

## Clusters: [name, centre (x, z), [[piece, dx, dz, yaw (degrees), scale, sink (m)], ...]].
## Pieces whose names start with "cliff" or "danxia_buttress_a" face +z of
## their yaw (their sheer side); the towers look alike from every side.
const CLUSTERS := [
	# ---- the north gate of Dunhuang: two groups flank the road into the pass
	["north_pass_w", Vector2(-120, -555), [
		["karst_tower_c", 25, 10, 20, 0.95, 5], ["karst_tower_a", -15, -35, 140, 1.1, 5], ["karst_twin", -60, 20, 30, 0.8, 4],
		["crag_overhang", 40, 55, 200, 1.1, 3]]],
	["north_pass_e", Vector2(85, -560), [
		["karst_tower_a", -15, 5, 70, 1.0, 5], ["karst_tower_b", 30, -35, 200, 0.85, 5], ["karst_tower_c", -40, -50, 300, 0.8, 5]]],
	# ---- the north range, west and east of the pass
	["north_w", Vector2(-330, -575), [
		["karst_tower_b", 0, 0, 10, 1.15, 6], ["karst_tower_a", -55, -20, 100, 1.3, 6], ["karst_tower_d", 50, 25, 0, 0.9, 4],
		["karst_tower_c", 25, -40, 250, 1.0, 5]]],
	["north_mid", Vector2(-470, -470), [
		["cliff_slab_b", 0, 0, 40, 1.0, 8], ["karst_tower_a", 45, -45, 30, 0.9, 5]]],
	["north_e", Vector2(215, -580), [
		["karst_tower_a", 0, 0, 200, 1.2, 6], ["karst_tower_d", -50, 20, 90, 1.0, 4], ["karst_tower_c", 30, -35, 60, 0.9, 5]]],
	["north_river_e", Vector2(470, -570), [
		["karst_twin", 0, 0, 150, 1.1, 5], ["karst_tower_b", 60, -20, 0, 1.0, 6], ["karst_tower_a", -45, -30, 80, 0.85, 5]]],
	# ---- far behind the north rim: the skyline
	["north_sky", Vector2(0, -690), [
		["karst_tower_c", -450, 10, 0, 1.15, 6], ["karst_tower_a", -230, -15, 60, 1.35, 6], ["karst_tower_b", -90, 20, 120, 1.2, 6],
		["karst_tower_c", 140, 0, 200, 1.25, 6], ["karst_twin", 330, -10, 30, 1.3, 6], ["karst_tower_a", 560, 15, 300, 1.3, 6]]],
	# ---- the south gate: the road leaves between two groups
	["south_pass_w", Vector2(-75, 575), [
		["karst_tower_a", 0, 0, 30, 1.0, 5], ["karst_tower_c", -45, 25, 200, 1.0, 5], ["karst_tower_d", -95, -10, 0, 0.8, 4]]],
	["south_pass_e", Vector2(105, 580), [
		["karst_tower_b", 0, 0, 120, 0.95, 5], ["karst_twin", 45, 25, 260, 0.85, 5], ["crag_balanced", -25, -45, 0, 1.2, 2]]],
	["south_e", Vector2(470, 570), [
		["karst_tower_a", 0, 0, 0, 1.15, 6], ["karst_tower_c", 45, 30, 90, 1.0, 5], ["karst_tower_d", -50, 25, 0, 0.95, 4],
		["cliff_slab_a", 110, -10, 180, 0.8, 8]]],
	["south_sky", Vector2(0, 690), [
		["karst_tower_a", -330, 0, 10, 1.3, 6], ["karst_tower_c", 230, 10, 70, 1.2, 6], ["karst_tower_b", 330, -10, 200, 1.25, 6],
		["karst_twin", 520, 15, 90, 1.2, 6]]],
	# ---- the desert edge (west): red Danxia buttresses and towers, the arch
	["west_road_n", Vector2(-585, -75), [
		["danxia_buttress_a", 0, 0, 90, 1.0, 5], ["danxia_buttress_b", 15, -55, 40, 0.9, 5]]],
	["west_road_s", Vector2(-585, 85), [
		["danxia_buttress_b", 0, 0, 160, 1.0, 5], ["danxia_buttress_a", 10, 60, 100, 0.85, 5]]],
	["west_arch", Vector2(-590, -230), [
		["stone_arch", 0, 0, 95, 1.0, 6], ["danxia_buttress_b", 10, -70, 0, 0.75, 4]]],
	["west_redstone", Vector2(-420, 560), [
		["danxia_buttress_a", 0, 0, 200, 1.1, 5], ["danxia_buttress_b", -70, -20, 30, 1.0, 5], ["danxia_buttress_b", 55, 30, 300, 0.8, 5]]],
	["west_sw", Vector2(-570, 330), [
		["danxia_buttress_a", 0, 0, 80, 0.95, 5], ["danxia_buttress_b", -10, 70, 200, 1.1, 5]]],
	["west_nw", Vector2(-560, -420), [
		["karst_tower_a", 0, 0, 0, 1.0, 5], ["danxia_buttress_b", -20, 60, 90, 1.0, 5], ["karst_tower_c", 30, -50, 150, 0.9, 5]]],
	["west_sky", Vector2(-700, 0), [
		["danxia_buttress_a", 0, -150, 90, 1.5, 6], ["danxia_buttress_b", 10, 140, 0, 1.4, 6], ["danxia_buttress_b", -20, -330, 60, 1.3, 6],
		["karst_tower_c", -10, 330, 0, 1.2, 6], ["danxia_buttress_a", 0, 450, 90, 1.3, 6]]],
	# ---- the ravine mouth and its rims (east of the meadows)
	["ravine_mouth", Vector2(575, -135), [
		["karst_tower_c", 0, 0, 0, 1.0, 5], ["karst_tower_a", 40, -40, 100, 0.95, 5]]],
	["ravine_mouth_s", Vector2(590, 95), [
		["karst_tower_b", 0, 0, 30, 0.9, 5], ["karst_tower_c", 35, 30, 200, 0.85, 5]]],
	["ravine_n1", Vector2(720, -110), [
		["cliff_slab_b", 0, 0, 0, 0.9, 10], ["karst_tower_a", 55, -35, 40, 1.0, 5]]],
	["ravine_s1", Vector2(760, 120), [
		["karst_twin", 0, 0, 210, 1.0, 5], ["karst_tower_c", -50, 30, 90, 0.9, 5]]],
	["ravine_n2", Vector2(880, -140), [
		["karst_tower_c", 0, 0, 0, 1.1, 5], ["karst_tower_d", 50, -40, 0, 1.0, 4]]],
	["ravine_s2", Vector2(905, 80), [
		["cliff_slab_a", 0, 0, 180, 0.7, 10], ["karst_tower_a", 60, 35, 0, 1.0, 5]]],
	["ravine_s3", Vector2(1020, 110), [
		["karst_tower_b", 0, 0, 0, 1.0, 5], ["karst_tower_c", -70, 70, 0, 1.0, 5]]],
	["ravine_n3", Vector2(995, -175), [
		["karst_tower_a", 0, 0, 0, 1.05, 5], ["crag_overhang", -55, -10, 90, 1.2, 3]]],
	# ---- round Constantinople's plains: north, south and the east beyond the walk limit
	["plains_n", Vector2(1310, -590), [
		["karst_tower_a", -110, 10, 0, 1.2, 6], ["karst_tower_c", 0, -10, 90, 1.1, 6], ["karst_tower_b", 120, 5, 30, 1.0, 6],
		["karst_tower_d", 190, 20, 0, 0.9, 4]]],
	["plains_s", Vector2(1310, 595), [
		["karst_twin", -120, 0, 0, 1.1, 6], ["karst_tower_c", -10, 15, 90, 1.15, 6], ["karst_tower_a", 110, -5, 180, 1.2, 6]]],
	["plains_e", Vector2(1610, 0), [
		["karst_tower_a", 0, -330, 0, 1.3, 6], ["karst_tower_c", 15, -130, 60, 1.2, 6], ["karst_twin", -5, 70, 0, 1.25, 6],
		["karst_tower_b", 20, 260, 120, 1.3, 6], ["karst_tower_c", 0, 430, 0, 1.1, 6]]],
	["plains_sky_n", Vector2(1300, -700), [
		["karst_tower_c", -160, 0, 0, 1.3, 6], ["karst_tower_a", 60, -20, 40, 1.4, 6], ["karst_tower_c", 230, 10, 120, 1.2, 6]]],
	["plains_sky_s", Vector2(1300, 700), [
		["karst_tower_a", -200, 0, 0, 1.35, 6], ["karst_tower_c", 40, 15, 0, 1.3, 6], ["karst_tower_b", 220, -10, 0, 1.25, 6]]],
]

var terrain: Terrain
var world: Node
var client := true
var kit := {}                   # peaks.json
## What stands where (for the Unity export): [{"m": "peaks/x.glb", "xf": Transform3D, "piece": name, "solid": bool}]
var placed: Array = []
## Pieces left out by the guards, with the reason (for the tests)
var skipped: Array = []
var colliders: StaticBody3D
var _meshes := {}               # piece -> [lod0 mesh, lod1 mesh]
var _mat: ShaderMaterial
var _built := false


func _ready() -> void:
	name = "Peaks"
	if world == null:
		world = get_parent()
	client = not Game.server_mode


func _process(_dt: float) -> void:
	if _built:
		set_process(false)
		return
	var t = world.get("terrain") if world else null
	if t is Terrain and (t as Terrain).heights.size() == Terrain.NX * Terrain.NZ:
		build(t)


## Set every piece; called once the terrain stands (or directly, by the tests).
func build(t: Terrain, is_client := client) -> void:
	if _built:
		return
	_built = true
	terrain = t
	client = is_client
	kit = JSON.parse_string(FileAccess.get_file_as_string(DIR + "peaks.json"))
	colliders = StaticBody3D.new()
	colliders.name = "PeakColliders"
	add_child(colliders)
	if client:
		_mat = ShaderMaterial.new()
		_mat.shader = load("res://shaders/peak.gdshader")
		_mat.set_shader_parameter("rock_albedo", load("res://assets/materials/rock/diff.jpg"))
		_mat.set_shader_parameter("rock_normal", load("res://assets/materials/rock/nor.jpg"))
	var rng := RandomNumberGenerator.new()
	rng.seed = 2718
	for c: Array in CLUSTERS:
		var centre: Vector2 = c[1]
		for m: Array in c[2]:
			var at := centre + Vector2(m[1], m[2])
			var tower := _put(String(m[0]), at, deg_to_rad(float(m[3])), float(m[4]), float(m[5]), String(c[0]))
			if tower.is_empty():
				continue
			# boulders and scree at the feet of what can be seen from close by
			if Terrain.walkable(at.x, at.y) or _near_walk(at, 60.0):
				var red := String(m[0]).begins_with("danxia")
				var r: float = tower.r
				for k in 3:
					var a := rng.randf() * TAU
					var piece := "scree_pile" if k == 0 else ("boulder_c" if red else ("boulder_a" if k == 1 else "boulder_b"))
					var d := r * rng.randf_range(0.85, 1.25) + (6.0 if k == 0 else 4.0)
					_put(piece, at + Vector2(cos(a), sin(a)) * d, a + PI * 0.5 if k == 0 else rng.randf() * TAU,
						rng.randf_range(0.8, 1.3), 1.0 if k == 0 else 1.5, String(c[0]))
	print("peaks: %d placed, %d left out, %d colliders (%s)" % [placed.size(), skipped.size(), colliders.get_child_count(),
		"client" if client else "server"])


func _near_walk(p: Vector2, margin: float) -> bool:
	return p.x > Terrain.X_MIN + 36.0 - margin and p.x < Terrain.WALK_X_MAX + margin and absf(p.y) < Terrain.WALK_LIMIT + margin


## Why nothing may stand at p with a footprint of radius r ("" when it may).
func blocked(p: Vector2, r: float) -> String:
	if not _near_walk(p, r):
		return ""                                # beyond the edge: nothing to keep clear
	if maxf(absf(p.x), absf(p.y)) < Terrain.CITY_HALF + 80.0 + r or Terrain.in_city2(p.x, p.y, 80.0 + r):
		return "city"
	for road: Array in Terrain.ROADS:
		if Terrain.line_dist(p, road) < r + 25.0:
			return "road"
	if Terrain.line_dist(p, Terrain.RAVINE) < r + 40.0:
		return "ravine"
	for rm: Vector3 in Terrain.RAVINE_ROOMS:
		if p.distance_to(Vector2(rm.x, rm.y)) < rm.z + r + 25.0:
			return "ravine hollow"
	if Terrain.line_dist(p, Terrain.RIVER) < r + 35.0:
		return "river"
	if Terrain.stream_dist(p, r + 25.0) < r + 20.0:
		return "brook"
	for pd: Vector3 in Terrain.STREAM_PONDS:
		if p.distance_to(Vector2(pd.x, pd.y)) < pd.z + r + 15.0:
			return "pond"
	for s: Dictionary in Sites.SITES:
		if p.distance_to(Vector2(s.x, s.z)) < float(s.r) + r + 25.0:
			return "site " + String(s.id)
	if p.distance_to(Outskirts.SUN_ALTAR) < 35.0 + r:
		return "sun altar"
	var spawns = world.get_script().get_script_constant_map().get("SPAWNS") if world and world.get_script() else null
	if spawns is Array:
		for z: Array in spawns:
			if p.distance_to(z[1]) < float(z[2]) + r + 15.0:
				return "spawn " + String(z[0])
	return ""


## Set one piece into the ground at p (turned by yaw, scaled by s, sunk by
## sink metres). Returns {r: footprint radius} or {} when left out.
## The ground round a foot (16 points at 0.85 of its radius): the piece sunk below the
## lowest of them, `sink` under their mean, but never buried past 40% of its height;
## {} where the ground is too steep for both ({y, lo, hi} otherwise).
func _seat(p: Vector2, r: float, tall: float, sink: float) -> Dictionary:
	var lo := INF
	var hi := -INF
	var sum := 0.0
	for k in 16:
		var q := p + Vector2(cos(k * TAU / 16.0), sin(k * TAU / 16.0)) * r * 0.85
		var h := terrain.height_at(q.x, q.y)
		lo = minf(lo, h)
		hi = maxf(hi, h)
		sum += h
	var mean := sum / 16.0
	var y := minf(mean - sink, lo - maxf(0.8, sink * 0.5))
	y = maxf(y, mean - tall * 0.4)
	if y > lo - 0.6:
		return {}
	return {"y": y, "lo": lo, "hi": hi}


func _put(piece: String, p: Vector2, yaw: float, s: float, sink: float, cluster: String) -> Dictionary:
	var e: Dictionary = kit.get(piece, {})
	if e.is_empty():
		skipped.append([cluster, piece, p, "no model"])
		return {}
	var r: float = float(e.foot.r) * s
	var why := blocked(p, r)
	if why != "":
		skipped.append([cluster, piece, p, why])
		return {}
	# set into the ground where it was put, or (on ground too steep there) at the
	# nearest of a few points round about that is clear and level enough
	var tall: float = float(e.height) * s
	var seat := _seat(p, r, tall, sink)
	if seat.is_empty():
		var rings := [4.0, 8.0, 12.0] if tall < 30.0 else [20.0, 40.0, 60.0]
		for d: float in rings:
			for k in 8:
				var q := p + Vector2(cos(k * TAU / 8.0 + d), sin(k * TAU / 8.0 + d)) * d
				if blocked(q, r) != "":
					continue
				seat = _seat(q, r, tall, sink)
				if not seat.is_empty():
					p = q
					break
			if not seat.is_empty():
				break
	if seat.is_empty():
		skipped.append([cluster, piece, p, "too steep all round"])
		return {}
	var y: float = seat.y
	var lo: float = seat.lo
	var hi: float = seat.hi
	var xf := Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3(s, s, s)), Vector3(p.x, y, p.y))
	var solid := _near_walk(p, r + 10.0)
	placed.append({"m": "peaks/" + String(e.file), "xf": xf, "piece": piece, "solid": solid, "cluster": cluster})
	if solid:
		for c: Array in e.colliders:
			var cs := CollisionShape3D.new()
			var cyl := CylinderShape3D.new()
			cyl.radius = float(c[2]) * s
			cyl.height = minf(float(c[3]) * s, 60.0) + (hi - lo)
			cs.shape = cyl
			var at := xf * Vector3(float(c[0]), 0.0, float(c[1]))
			cs.position = Vector3(at.x, y + cyl.height * 0.5, at.z)
			colliders.add_child(cs)
	if client:
		_show(piece, e, xf)
	return {"r": r}


func _show(piece: String, e: Dictionary, xf: Transform3D) -> void:
	if not _meshes.has(piece):
		var scene: Node = (load(DIR + String(e.file)) as PackedScene).instantiate()
		var pair := [null, null]
		for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			pair[1 if String(mi.name).ends_with("lod1") else 0] = mi.mesh
		scene.free()
		_meshes[piece] = pair
	var pair: Array = _meshes[piece]
	var s := xf.basis.get_scale().x
	var size := float(e.height) * s
	var small := size < 30.0
	var switch_at := clampf(LOD_SWITCH * size / 100.0, 160.0, 900.0)
	for lod in 2:
		if pair[lod] == null:
			continue
		var mi := MeshInstance3D.new()
		mi.mesh = pair[lod]
		mi.material_override = _mat
		mi.transform = xf
		mi.visibility_range_begin = 0.0 if lod == 0 else switch_at
		mi.visibility_range_end = switch_at if lod == 0 else (SMALL_REACH if small else 0.0)
		mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
		# far pieces cast no shadow (the sun's shadow reaches only so far anyway)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if lod == 0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.extra_cull_margin = 4.0
		add_child(mi)
