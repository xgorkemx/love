class_name Drop
extends StaticBody3D
## Gold or an item lying on the ground after a monster dies. The player picks
## it up by walking over it or clicking it; a pickup pet collects it on its own.
## It disappears after LIFETIME seconds: for the last FADE seconds it blinks,
## faster and faster, so the player can see it is about to go. Collision layer 8 (clicks only: the
## player and monsters do not collide with it).
##
## Single player: runs locally. Online the game server owns the drops and the
## client only shows them (Online adds / removes them as the server says).

signal picked(to: Vector3)

const LIFETIME := 60.0
const FADE := 10.0
const LAYER := 8

var key := ""                 # item key, or "" for gold
var amount := 0               # gold, or item count
var claimed := false          # a pet is on its way to it
var _age := 0.0
var _vis: Node3D


static func spawn(parent: Node, pos: Vector3, k: String, n: int) -> Drop:
	var d := Drop.new()
	d.key = k
	d.amount = n
	parent.add_child(d)
	d.global_position = pos
	return d


func _ready() -> void:
	add_to_group("drops")
	collision_layer = LAYER
	collision_mask = 0
	set_meta("drop", true)
	var cs := CollisionShape3D.new()
	var sp := SphereShape3D.new()
	sp.radius = 0.35
	cs.shape = sp
	cs.position.y = 0.2
	add_child(cs)
	_vis = Node3D.new()
	add_child(_vis)
	var col := Color(1.0, 0.82, 0.25)
	if key == "":
		# a little pile of coins
		var m := _mat(Color(1.0, 0.8, 0.25), 0.9, 0.3, 0.4)
		for i in 5:
			var c := MeshInstance3D.new()
			var cy := CylinderMesh.new()
			cy.top_radius = 0.08
			cy.bottom_radius = 0.08
			cy.height = 0.02
			c.mesh = cy
			c.material_override = m
			c.position = Vector3(randf_range(-0.08, 0.08), 0.012 + i * 0.022, randf_range(-0.08, 0.08))
			c.rotation = Vector3(randf_range(-0.2, 0.2), randf() * TAU, randf_range(-0.2, 0.2))
			_vis.add_child(c)
	else:
		# a tied cloth pouch in the item's rarity colour
		col = Items.rarity_color(Items.item(key))
		var bag := MeshInstance3D.new()
		var sm := SphereMesh.new()
		sm.radius = 0.15
		sm.height = 0.26
		bag.mesh = sm
		bag.material_override = _mat(Color(0.55, 0.42, 0.28).lerp(col, 0.35), 0.0, 0.85, 0.0)
		bag.position.y = 0.13
		_vis.add_child(bag)
		var neck := MeshInstance3D.new()
		var cm := CylinderMesh.new()
		cm.top_radius = 0.07
		cm.bottom_radius = 0.04
		cm.height = 0.08
		neck.mesh = cm
		neck.material_override = bag.material_override
		neck.position.y = 0.28
		_vis.add_child(neck)
		var tie := MeshInstance3D.new()
		var tm := TorusMesh.new()
		tm.inner_radius = 0.04
		tm.outer_radius = 0.06
		tie.mesh = tm
		tie.material_override = _mat(col, 0.3, 0.5, 0.6)
		tie.position.y = 0.255
		_vis.add_child(tie)
	var lbl := Label3D.new()
	lbl.text = "%s Gold" % Economy.fmt(amount) if key == "" else (Items.item(key).get("name", key) + (" ×%d" % amount if amount > 1 else ""))
	lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lbl.fixed_size = true
	lbl.pixel_size = 0.0011
	lbl.font_size = 22
	lbl.outline_size = 6
	lbl.modulate = col
	lbl.no_depth_test = false
	lbl.position.y = 0.6
	add_child(lbl)


static func _mat(c: Color, metal: float, rough: float, glow: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.metallic = metal
	m.roughness = rough
	if glow > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = glow
	return m


func _process(dt: float) -> void:
	_age += dt
	_vis.rotation.y += dt * 0.8
	if _age > LIFETIME:
		queue_free()
	elif _age > LIFETIME - FADE:
		var left := LIFETIME - _age
		var rate := lerpf(10.0, 2.0, left / FADE)          # blinks per second
		visible = fmod(_age * rate, 1.0) < 0.6


## Fly toward `to` and vanish (picked up).
func vanish_to(to: Vector3) -> void:
	remove_from_group("drops")
	picked.emit(to)
	collision_layer = 0
	set_process(false)
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(self, "global_position", to, 0.25)
	tw.tween_property(self, "scale", Vector3.ONE * 0.2, 0.25)
	tw.chain().tween_callback(queue_free)
