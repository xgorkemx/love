class_name Props
## Loads the project's models (architecture, weapons, nature kits), replaces the
## placeholder materials by name with the PBR sets, and places them with
## collision. Repeated models share their meshes (Godot instances them).

const ARCH_DIR := "res://assets/architecture/"
## metres per texture repeat for each named material
const TILE := {
	"wallstone": 3.0, "rammed": 6.0, "plaster": 3.0, "paving": 3.0, "rooftiles": 2.2, "roofgrey": 2.2,
	"lacquer": 1.5, "darkwood": 2.0, "planks": 2.0, "granite": 2.0, "sandstone": 3.0, "castle": 3.0,
	"rock": 4.0, "dryground": 3.0, "marble": 2.5, "brick": 2.0, "darkrock": 4.0,
}
## Material names that reuse a texture set with a tint (Constantinople's
## painted plaster and its terracotta roofs).
const ALIAS := {
	"plaster_ochre": ["plaster", Color(1.0, 0.8, 0.52)], "plaster_rose": ["plaster", Color(1.0, 0.72, 0.68)],
	"plaster_blue": ["plaster", Color(0.74, 0.86, 1.0)], "roofclay": ["rooftiles", Color(1.3, 0.8, 0.6)],
	"limestone": ["sandstone", Color(1.12, 1.08, 1.0)],
	"wood_ochre": ["planks", Color(1.5, 1.05, 0.5)], "wood_oxblood": ["planks", Color(1.05, 0.42, 0.32)],
	"wood_cream": ["planks", Color(1.75, 1.6, 1.3)], "wood_slate": ["planks", Color(0.8, 0.95, 1.05)],
}
const TINT := {"rammed": Color(1.0, 0.9, 0.78), "lacquer": Color(1.0, 0.55, 0.5), "rooftiles": Color(0.62, 0.72, 0.6), "roofgrey": Color(0.78, 0.78, 0.8)}
## Glazed roof colours: the roof-tile texture with a colour (models name these
## materials directly; `place(..., roof)` recolours any building's roof).
## (These multiply the neutral grey roof texture, hence values above 1.)
const ROOF := {
	"gold": Color(2.2, 1.6, 0.5), "jade": Color(0.5, 1.4, 1.05), "red": Color(1.75, 0.5, 0.38),
	"blue": Color(0.6, 0.82, 1.45),
}
const ROOF_MAT := {"roofgold": "gold", "roofjade": "jade", "roofred": "red"}

static var _scenes := {}
static var _manifest := {}
static var _roof_surfaces := {}     # Mesh -> surface indices holding roof tiles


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
			if id in ["rooftiles", "roofgrey"] or ROOF_MAT.has(id):
				if not _roof_surfaces.has(mesh):
					_roof_surfaces[mesh] = []
				_roof_surfaces[mesh].append(s)
			if ROOF_MAT.has(id):
				mesh.surface_set_material(s, roof_material(ROOF_MAT[id]))
			elif ALIAS.has(id):
				var src: String = ALIAS[id][0]
				var ta: float = TILE[src]
				var am := Mats.pbr(src, Vector3(1.0 / ta, 1.0 / ta, 1), false, ALIAS[id][1])
				if src == "rooftiles":
					am.cull_mode = BaseMaterial3D.CULL_DISABLED
				mesh.surface_set_material(s, am)
			elif TILE.has(id):
				var t: float = TILE[id]
				var pm := Mats.pbr(id, Vector3(1.0 / t, 1.0 / t, 1), false, TINT.get(id, Color.WHITE))
				if id in ["rooftiles", "roofgrey", "darkwood"]:
					pm.cull_mode = BaseMaterial3D.CULL_DISABLED     # thin roof shells: both sides
				mesh.surface_set_material(s, pm)
			elif id == "paper":
				var g := Mats.glow(Color(1.0, 0.55, 0.22), 2.5)
				mesh.surface_set_material(s, g)
			elif id == "ember":                         # forge coals, a hot blade
				mesh.surface_set_material(s, Mats.glow(Color(1.0, 0.36, 0.08), 3.0))
			elif id == "elixir_red":                    # the apothecary's healing potions
				mesh.surface_set_material(s, Mats.glow(Color(0.85, 0.06, 0.08), 0.9))
			elif id == "elixir_blue":                   # and its spirit (MP) potions
				mesh.surface_set_material(s, Mats.glow(Color(0.12, 0.3, 1.0), 0.9))


static func roof_material(colour: String) -> Material:
	var t: float = TILE.roofgrey
	var m := Mats.pbr("roofgrey", Vector3(1.0 / t, 1.0 / t, 1), false, ROOF.get(colour, Color.WHITE))
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## Recolour every roof of an instance (shared meshes stay untouched).
static func set_roof(n: Node, colour: String) -> void:
	var m := roof_material(colour)
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for s in _roof_surfaces.get(mi.mesh, []):
			mi.set_surface_override_material(s, m)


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
static func place(parent: Node3D, name: String, pos: Vector3, yaw := 0.0, collide := true, roof := "") -> Node3D:
	var n := arch(name)
	n.position = pos
	n.rotation.y = yaw
	parent.add_child(n)
	if roof != "":
		set_roof(n, roof)
		n.set_meta("roof", roof)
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


## The held scenes [right hand, left hand] of an archetype wearing `equip`:
## a weaponsmith item shows its own model, other weapons the class default;
## nothing for an empty slot. Archers hold the bow in the left hand.
static func held(arch: String, equip: Dictionary) -> Array:
	var a: Dictionary = Game.ARCHETYPES[arch]
	var wm := String(Items.item(String(equip.get("weapon", ""))).get("model", ""))
	var sm := String(Items.item(String(equip.get("shield", ""))).get("model", ""))
	if a.offhand == "bow":
		return [null, weapon(wm if wm != "" else "bow") if equip.has("weapon") else null]
	return [weapon(wm if wm != "" else String(a.weapon)) if equip.has("weapon") else null,
		weapon(sm if sm != "" else String(a.offhand)) if equip.has("shield") else null]
