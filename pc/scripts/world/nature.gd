class_name Nature
extends Node3D
## Scatters trees, bushes, rocks and grass over the terrain with MultiMeshes,
## by region: poplars and elms along the river and roads, pines on the northern
## slopes, dead trees and boulders in the dunes, grass tufts in the meadows.
## Rocks wear the photo-scanned Poly Haven rock material.

const DIR := "res://assets/nature/"

var terrain: Terrain
var colliders: StaticBody3D
var _meshes := {}
var _rng := RandomNumberGenerator.new()


func build(t: Terrain) -> void:
	terrain = t
	_rng.seed = 1234
	colliders = StaticBody3D.new()
	add_child(colliders)
	var trees_east := []
	var trees_north := []
	var dead := []
	var rocks := []
	var bushes := []
	var grass := []
	var flowers := []
	var H := Terrain.HALF - 20.0
	for k in 26000:
		var x := _rng.randf_range(-H, H)
		var z := _rng.randf_range(-H, H)
		if maxf(absf(x), absf(z)) < Terrain.CITY_HALF + 6.0:
			continue
		if Sites.clear_at(x, z):     # camps, ruins, villages, lairs
			continue
		var layer := terrain.layer_at(x, z)
		if layer == 4 or layer == 5:       # roads, paving
			continue
		var h := terrain.height_at(x, z)
		if h < Terrain.RIVER_Y + 0.4:
			continue
		var nrm := terrain.normal_at(x, z)
		var p := Vector3(x, h, z)
		var r := _rng.randf()
		var river := Terrain.water_dist(Vector2(x, z))
		match layer:
			0, 1, 6:   # grass / steppe
				if river < 70.0 and r < 0.06:
					trees_east.append(p)
				elif r < 0.006:
					trees_east.append(p)
				elif r < 0.03:
					bushes.append(p)
				elif r < 0.045:
					rocks.append(p)
				elif r < 0.10:
					flowers.append(p)
				else:
					grass.append(p)
			7:         # northern forest floor
				if r < 0.3:
					trees_north.append(p)
				elif r < 0.4:
					rocks.append(p)
				else:
					grass.append(p)
			2:         # sand
				if r < 0.012:
					dead.append(p)
				elif r < 0.05:
					rocks.append(p)
			3:         # rock
				if r < 0.08 and nrm.y > 0.6:
					rocks.append(p)
				elif r < 0.12 and nrm.y > 0.75:
					trees_north.append(p)
	_scatter(["CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "CommonTree_5"], trees_east, Vector2(0.9, 1.4), true, 0.6)
	_scatter(["Pine_1", "Pine_2", "Pine_3", "Pine_4", "Pine_5"], trees_north, Vector2(1.0, 1.6), true, 0.5)
	_scatter(["DeadTree_1", "DeadTree_2", "DeadTree_3"], dead, Vector2(0.8, 1.3), true, 0.4)
	_scatter(["Rock_Medium_1", "Rock_Medium_2", "Rock_Medium_3"], rocks, Vector2(0.5, 1.5), true, 0.8, true)
	_scatter(["Bush_Common", "Bush_Common_Flowers"], bushes, Vector2(0.8, 1.4), false)
	_scatter(["Grass_Wispy_Tall", "Grass_Common_Tall", "Grass_Wispy_Short", "Grass_Common_Short"], grass, Vector2(0.9, 1.6), false, 0.0, false, 140.0)
	_scatter(["Flower_3_Group", "Flower_4_Group", "Fern_1", "Plant_1"], flowers, Vector2(0.8, 1.3), false, 0.0, false, 120.0)
	# trees inside the city courtyards
	var city_trees := []
	for k in 60:
		var x := _rng.randf_range(-115, 115)
		var z := _rng.randf_range(-115, 115)
		if absf(x) < 34 or absf(z) < 34:
			continue
		city_trees.append(Vector3(x, terrain.height_at(x, z), z))
	_scatter(["CommonTree_3", "CommonTree_5"], city_trees, Vector2(0.7, 0.9), true, 0.5)
	_regional()


## Region plants and landmarks on top of the general scatter: willows and
## reeds on every shore, poplar rows along the roads through the green land,
## tamarisk on the dunes, flower fields in the eastern meadows, sandstone
## arches and old camel bones in the Singing Dunes.
func _regional() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4321
	var reeds := []
	var willows := []
	var poplars := []
	var shrubs := []
	var H := Terrain.HALF - 40.0
	for k in 40000:
		var x := rng.randf_range(-H, H)
		var z := rng.randf_range(-H, H)
		if maxf(absf(x), absf(z)) < Terrain.CITY_HALF + 12.0 or Sites.clear_at(x, z):
			continue
		var layer := terrain.layer_at(x, z)
		if layer == 4 or layer == 5:
			continue
		var h := terrain.height_at(x, z)
		var above := h - Terrain.RIVER_Y
		var r := rng.randf()
		if above > -0.35 and above < 0.7:            # the water's edge: river, lakes, ponds
			if r < 0.55:
				reeds.append(Vector3(x, h, z))
		elif above < 2.6 and terrain.normal_at(x, z).y > 0.85:
			if r < 0.05:
				willows.append(Vector3(x, h, z))
		elif layer == 2 or layer == 6:
			if r < (0.02 if layer == 2 else 0.035):
				shrubs.append(Vector3(x, h, z))
	# poplars in rows along the roads, where the land is green
	for road: Array in Terrain.ROADS:
		for i in road.size() - 1:
			var a: Vector2 = road[i]
			var b: Vector2 = road[i + 1]
			var n := (b - a).orthogonal().normalized()
			var steps := int(a.distance_to(b) / 13.0)
			for t in steps:
				for side in [-1.0, 1.0]:
					var q: Vector2 = a.lerp(b, (t + 0.5) / steps) + n * side * (10.0 + rng.randf_range(-1.0, 1.0))
					if rng.randf() > 0.55 or maxf(absf(q.x), absf(q.y)) < Terrain.CITY_HALF + 40.0 or Sites.clear_at(q.x, q.y):
						continue
					var lay := terrain.layer_at(q.x, q.y)
					var hq := terrain.height_at(q.x, q.y)
					if (lay == 0 or lay == 1) and q.x > -330.0 and hq > Terrain.RIVER_Y + 1.0 and Terrain.line_dist(q, Terrain.RIVER) > 22.0 and Terrain.stream_dist(q) > 11.0:
						poplars.append(Vector3(q.x, hq, q.y))
	_scatter(["@reeds"], reeds, Vector2(0.8, 1.3), false, 0.0, false, 130.0)
	_scatter(["@willow"], willows, Vector2(0.8, 1.15), true, 0.5)
	_scatter(["@poplar"], poplars, Vector2(0.85, 1.15), true, 0.35)
	_scatter(["@tamarisk"], shrubs, Vector2(0.7, 1.3), false, 0.0, false, 220.0)
	_flower_fields(rng)
	# landmarks of the dunes (the arches stand: they collide)
	for p: Vector2 in [Vector2(-395, 205), Vector2(-520, -170), Vector2(-505, -15), Vector2(-560, 250)]:
		if Sites.clear_at(p.x, p.y):
			continue
		var y := terrain.height_at(p.x, p.y)
		Props.place(self, "rock_arch", Vector3(p.x, y - 0.4, p.y), rng.randf() * TAU)
	for k in 24:
		var p := Vector2(rng.randf_range(-580, -370), rng.randf_range(-260, 300))
		if Sites.clear_at(p.x, p.y) or terrain.layer_at(p.x, p.y) != 2:
			continue
		var bones := Props.place(self, "camel_skeleton", Vector3(p.x, terrain.height_at(p.x, p.y) - 0.15, p.y), rng.randf() * TAU, false)
		bones.rotation.x = rng.randf_range(-0.05, 0.05)


## Patches of wild flowers in the eastern meadows: each patch is mostly one
## colour (poppies, buttercups, chamomile, irises), a multimesh of tiny crossed
## blossoms whose colour rides in the instance data.
func _flower_fields(rng: RandomNumberGenerator) -> void:
	const HUES := [Color(0.75, 0.08, 0.05), Color(0.9, 0.72, 0.1), Color(0.92, 0.9, 0.82), Color(0.45, 0.25, 0.7), Color(0.85, 0.42, 0.55)]
	var mesh := _blossom_mesh()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/blossom.gdshader")
	var cells := {}
	var patches := 0
	var tries := 0
	while patches < 72 and tries < 900:
		tries += 1
		# mostly the eastern meadows, the rest anywhere in the green land
		var c := Vector2(rng.randf_range(160, 560), rng.randf_range(-420, 460)) if patches % 3 != 2 else Vector2(rng.randf_range(-340, 160), rng.randf_range(-260, 460))
		if terrain.layer_at(c.x, c.y) != 0 or Sites.clear_at(c.x, c.y) or terrain.height_at(c.x, c.y) < Terrain.RIVER_Y + 1.0:
			continue
		if maxf(absf(c.x), absf(c.y)) < Terrain.CITY_HALF + 30.0:
			continue
		if maxf(absf(c.x), absf(c.y)) > Terrain.HALF - 120.0:
			continue
		patches += 1
		var hue: Color = HUES[rng.randi() % HUES.size()]
		var rad := rng.randf_range(7.0, 18.0)
		for k in int(rad * rad * 4.0):
			var o := Vector2(rng.randfn(0.0, rad * 0.5), rng.randfn(0.0, rad * 0.5))
			var p := c + o
			if terrain.layer_at(p.x, p.y) != 0:
				continue
			var col: Color = hue if rng.randf() < 0.85 else HUES[rng.randi() % HUES.size()]
			col = col.lightened(rng.randf_range(0.0, 0.15)).darkened(rng.randf_range(0.0, 0.12))
			var key := Vector2i(floori(p.x / 64.0), floori(p.y / 64.0))
			if not cells.has(key):
				cells[key] = []
			cells[key].append([Vector3(p.x, terrain.height_at(p.x, p.y), p.y), col])
	for key: Vector2i in cells:
		var list: Array = cells[key]
		var origin := Vector3((key.x + 0.5) * 64.0, 0, (key.y + 0.5) * 64.0)
		origin.y = terrain.height_at(origin.x, origin.z)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = mesh
		mm.instance_count = list.size()
		for k in list.size():
			var sc := rng.randf_range(0.7, 1.25)
			mm.set_instance_transform(k, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(sc, sc, sc)), list[k][0] - origin))
			mm.set_instance_custom_data(k, list[k][1])
		var mmi := MultiMeshInstance3D.new()
		mmi.multimesh = mm
		mmi.material_override = mat
		mmi.position = origin
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mmi.visibility_range_end = 150.0
		add_child(mmi)


## One blossom on a stem: two crossed quads for the head (vertex alpha 1: takes
## the instance colour) above a thin green stem (alpha 0).
static func _blossom_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var green := Color(0.16, 0.3, 0.08, 0.0)
	var head := Color(1, 1, 1, 1)
	for a in [0.0, PI / 2]:
		var d := Vector3(cos(a), 0, sin(a))
		var stem := [-d * 0.012, d * 0.012, d * 0.012 + Vector3(0, 0.34, 0), -d * 0.012 + Vector3(0, 0.34, 0)]
		var bloom := [-d * 0.1 + Vector3(0, 0.3, 0), d * 0.1 + Vector3(0, 0.3, 0), d * 0.1 + Vector3(0, 0.48, 0), -d * 0.1 + Vector3(0, 0.48, 0)]
		for quad: Array in [[stem, green], [bloom, head]]:
			var v: Array = quad[0]
			for k in [0, 1, 2, 0, 2, 3]:
				st.set_color(quad[1])
				st.set_normal(Vector3.UP)
				st.add_vertex(v[k])
	return st.commit()


func _mesh_parts(name: String) -> Array:
	## [[Mesh, Transform3D]] of a model, with materials adjusted for the realistic look.
	if _meshes.has(name):
		return _meshes[name]
	if name.begins_with("@"):          # one of the project's own models (materials set by Props)
		var arch := Props.arch(name.substr(1))
		var own := []
		for mi: MeshInstance3D in arch.find_children("*", "MeshInstance3D", true, false):
			own.append([mi.mesh, _local_xf(mi, arch)])
		arch.free()
		_meshes[name] = own
		return own
	var scene: Node3D = load(DIR + name + ".gltf").instantiate()
	var parts := []
	for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = mi.mesh.duplicate()
		for s in mesh.get_surface_count():
			var m: Material = mesh.surface_get_material(s)
			if m is StandardMaterial3D:
				var sm: StandardMaterial3D = m.duplicate()
				var n := String(sm.resource_name).to_lower()
				if name.begins_with("Rock") or name.begins_with("Pebble"):
					sm = Mats.pbr("rock", Vector3(0.35, 0.35, 0.35), true, Color(0.82, 0.8, 0.76), true)
				elif n.contains("leaf") or n.contains("leaves") or n.contains("grass") or n.contains("flower") or n.contains("bush") or n.contains("fern") or n.contains("plant") or n.contains("petal") or n.contains("pine"):
					sm.albedo_color = Color(0.78, 0.82, 0.62) if not name.begins_with("Pine") else Color(0.7, 0.78, 0.7)
					sm.cull_mode = BaseMaterial3D.CULL_DISABLED
					sm.roughness = 0.85
					sm.metallic_specular = 0.2
					if name.begins_with("Grass") or name.begins_with("Flower") or name.begins_with("Fern") or name.begins_with("Plant"):
						sm.albedo_color = Color(0.46, 0.5, 0.27) if name.begins_with("Grass") else Color(0.4, 0.5, 0.26)
						sm.vertex_color_use_as_albedo = false
				else:
					sm.albedo_color = Color(0.8, 0.74, 0.68)
				mesh.surface_set_material(s, sm)
		parts.append([mesh, _local_xf(mi, scene)])
	scene.free()
	_meshes[name] = parts
	return parts


static func _local_xf(n: Node3D, root: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	var cur: Node = n
	while cur and cur != root:
		if cur is Node3D:
			t = (cur as Node3D).transform * t
		cur = cur.get_parent()
	return t


func _scatter(names: Array, pts: Array, scale: Vector2, shadows: bool, trunk_r := 0.0, rock := false, vis := 0.0) -> void:
	if pts.is_empty():
		return
	# group by model and by 128 m cell so culling and visibility ranges work per cell
	var groups := {}
	for p: Vector3 in pts:
		var nm: String = names[_rng.randi() % names.size()]
		var key := "%s|%d|%d" % [nm, floori(p.x / 128.0), floori(p.z / 128.0)]
		if not groups.has(key):
			groups[key] = []
		groups[key].append(p)
	for key: String in groups:
		var nm := key.get_slice("|", 0)
		var list: Array = groups[key]
		var origin := Vector3((int(key.get_slice("|", 1)) + 0.5) * 128.0, 0, (int(key.get_slice("|", 2)) + 0.5) * 128.0)
		origin.y = terrain.height_at(origin.x, origin.z)
		var xforms: Array[Transform3D] = []
		for p: Vector3 in list:
			var sc := _rng.randf_range(scale.x, scale.y)
			var basis := Basis(Vector3.UP, _rng.randf() * TAU).scaled(Vector3(sc, sc, sc))
			if rock:
				basis = Basis(Vector3(_rng.randf(), _rng.randf(), _rng.randf()).normalized(), _rng.randf() * 0.4) * basis
			xforms.append(Transform3D(basis, p - origin - Vector3(0, 0.15 if not rock else 0.3 * sc, 0)))
			if trunk_r > 0.0:
				var cs := CollisionShape3D.new()
				var cyl := CylinderShape3D.new()
				cyl.radius = trunk_r * sc
				cyl.height = 4.0
				cs.shape = cyl
				cs.position = p + Vector3(0, 2.0, 0)
				colliders.add_child(cs)
		var part_i := 0
		for part in _mesh_parts(nm):
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = part[0]
			mm.instance_count = xforms.size()
			for k in xforms.size():
				mm.set_instance_transform(k, xforms[k] * part[1])
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			mmi.position = origin
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mmi.visibility_range_end = vis + 90.0 if vis > 0.0 else 900.0
			add_child(mmi)
			# which model this batch draws and that part's place in it (read by
			# tools/unity/export_world.gd to rebuild the scatter elsewhere)
			mmi.set_meta("src", nm)
			mmi.set_meta("part_xf", part[1])
			mmi.set_meta("part_i", part_i)
			part_i += 1
