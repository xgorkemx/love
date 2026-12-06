class_name Props
## Loads the project's models (architecture, weapons, nature kits), replaces the
## placeholder materials by name with the PBR sets, and places them with
## collision. Repeated models share their meshes (Godot instances them).

const ARCH_DIR := "res://assets/architecture/"
## metres per texture repeat for each named material
const TILE := {
	"wallstone": 3.0, "rammed": 6.0, "plaster": 3.0, "paving": 3.0, "rooftiles": 2.2, "roofgrey": 2.2,
	"lacquer": 1.5, "darkwood": 2.0, "planks": 2.0, "granite": 2.0, "sandstone": 3.0, "castle": 3.0,
}
const TINT := {"rammed": Color(1.0, 0.9, 0.78), "lacquer": Color(1.0, 0.55, 0.5), "rooftiles": Color(0.62, 0.72, 0.6), "roofgrey": Color(0.78, 0.78, 0.8)}

static var _scenes := {}
static var _manifest := {}


static func manifest() -> Dictionary:
	if _manifest.is_empty():
		var f := FileAccess.open(ARCH_DIR + "architecture.json", FileAccess.READ)
		_manifest = JSON.parse_string(f.get_as_text())
	return _manifest


static func _fix_materials(n: Node) -> void:
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		var mesh := mi.mesh
		for s in mesh.get_surface_count():
			var m := mesh.surface_get_material(s)
			if m == null:
				continue
			var id := String(m.resource_name)
			if TILE.has(id):
				var t: float = TILE[id]
				mesh.surface_set_material(s, Mats.pbr(id, Vector3(1.0 / t, 1.0 / t, 1), false, TINT.get(id, Color.WHITE)))
			elif id == "paper":
				var g := Mats.glow(Color(1.0, 0.55, 0.22), 2.5)
				mesh.surface_set_material(s, g)


static func scene(path: String) -> PackedScene:
	if not _scenes.has(path):
		var ps: PackedScene = load(path)
		var inst := ps.instantiate()
		_fix_materials(inst)            # meshes are shared resources: fixing once fixes all
		inst.free()
		_scenes[path] = ps
	return _scenes[path]


static func arch(name: String) -> Node3D:
	return scene(ARCH_DIR + name + ".glb").instantiate()


## Place an architecture model with its box colliders under `parent`.
static func place(parent: Node3D, name: String, pos: Vector3, yaw := 0.0, collide := true) -> Node3D:
	var n := arch(name)
	n.position = pos
	n.rotation.y = yaw
	parent.add_child(n)
	if collide and manifest().has(name):
		var body := StaticBody3D.new()
		n.add_child(body)
		for c in manifest()[name].colliders:
			var cs := CollisionShape3D.new()
			var bs := BoxShape3D.new()
			bs.size = Vector3(c.size[0], c.size[1], c.size[2])
			cs.shape = bs
			cs.position = Vector3(c.pos[0], c.pos[1], c.pos[2])
			cs.rotation.y = c.yaw
			body.add_child(cs)
	return n


static func weapon(name: String) -> PackedScene:
	return load("res://assets/weapons/%s.glb" % name) if name != "" else null
