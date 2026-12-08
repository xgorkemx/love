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
		var river := Terrain.line_dist(Vector2(x, z), Terrain.RIVER)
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


func _mesh_parts(name: String) -> Array:
	## [[Mesh, Transform3D]] of a model, with materials adjusted for the realistic look.
	if _meshes.has(name):
		return _meshes[name]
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
