class_name WeaponGlow
## Enhancement glow for weapons and shields, +1 to +10, shown on held items by
## the piece's + level (Items.plus_of; Avatar.hold_equipment). apply(node, plus) adds an additive glow pass to every
## mesh of `node` (the materials are duplicated, so other copies of the same
## weapon are not affected); from +5 a small light, from +7 rising sparks,
## and +10 the brightest of all with the widest light.

const SHADER := preload("res://shaders/enhance_glow.gdshader")

## Per level: colour, energy, rim, sweep, flow, pulse, rainbow, halo (m), speed
const LEVELS := {
	1: [Color(0.85, 0.9, 1.0), 0.9, 0.0, 0.35, 0.0, 0.0, 0.0, 0.001, 0.8],
	2: [Color(0.85, 0.92, 1.0), 1.1, 0.12, 0.6, 0.0, 0.0, 0.0, 0.0015, 0.9],
	3: [Color(0.65, 0.85, 1.0), 1.3, 0.35, 0.7, 0.0, 0.0, 0.0, 0.002, 1.0],
	4: [Color(0.25, 0.6, 1.0), 1.6, 0.7, 0.5, 0.0, 0.15, 0.0, 0.003, 1.0],
	# the three steps a smith is proud of, +5, +7 and +10, each jump clearly past the one before
	5: [Color(0.2, 0.55, 1.0), 2.5, 1.15, 1.0, 0.35, 0.4, 0.0, 0.006, 1.1],
	6: [Color(0.62, 0.3, 1.0), 2.6, 1.15, 0.6, 0.4, 0.25, 0.0, 0.006, 1.1],
	7: [Color(0.7, 0.25, 1.0), 3.1, 1.35, 0.7, 1.0, 0.3, 0.0, 0.008, 1.2],
	8: [Color(1.0, 0.68, 0.18), 3.2, 1.35, 0.6, 1.0, 0.2, 0.0, 0.008, 1.3],
	9: [Color(1.0, 0.3, 0.06), 3.5, 1.45, 0.7, 1.2, 0.25, 0.0, 0.009, 1.5],
	10: [Color(1.0, 0.85, 0.45), 4.6, 1.9, 1.1, 1.6, 0.25, 0.7, 0.013, 1.6],
}
const NAMES := {1: "Silver sheen", 2: "Bright sheen", 3: "Frost edge", 4: "Azure aura", 5: "Azure pulse",
	6: "Violet aura", 7: "Violet surge", 8: "Golden flow", 9: "Phoenix flame", 10: "Radiant"}


## The small light a glowing piece carries (from +5) and its rising sparks (from +7).
static func light_energy(plus: int) -> float:
	return 0.0 if plus < 5 else 0.45 if plus < 7 else 0.75 if plus < 9 else 0.95 if plus < 10 else 1.7


static func sparks(plus: int) -> int:
	return 0 if plus < 7 else 12 if plus < 9 else 20 if plus < 10 else 64


static func material(plus: int) -> ShaderMaterial:
	var d: Array = LEVELS[clampi(plus, 1, 10)]
	var m := ShaderMaterial.new()
	m.shader = SHADER
	m.set_shader_parameter("glow_col", d[0])
	m.set_shader_parameter("energy", d[1])
	m.set_shader_parameter("fres_k", d[2])
	m.set_shader_parameter("sweep_k", d[3])
	m.set_shader_parameter("flow_k", d[4])
	m.set_shader_parameter("pulse_k", d[5])
	m.set_shader_parameter("rainbow", d[6])
	m.set_shader_parameter("grow", d[7])
	m.set_shader_parameter("speed", d[8])
	return m


## Give `node` (a weapon or shield scene) the glow of +plus (0 removes it).
static func apply(node: Node3D, plus: int) -> void:
	for ch in node.get_children():
		if ch.has_meta("enhance_fx"):
			ch.queue_free()
	var gm: ShaderMaterial = material(plus) if plus > 0 else null
	for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for s in mi.mesh.get_surface_count():
			var base: Material = mi.mesh.surface_get_material(s)
			if base == null:
				continue
			var ub := Gfx.dress(base)          # Ultra: PBR metal / leather, rim light
			if gm == null:
				mi.set_surface_override_material(s, ub if ub != base else null)
				continue
			var m := ub.duplicate() as Material
			m.next_pass = gm
			mi.set_surface_override_material(s, m)
	if plus < 5:
		return
	var box := AABB()
	var first := true
	for mi: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		var b := mi.transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	var d: Array = LEVELS[plus]
	var light := OmniLight3D.new()
	light.set_meta("enhance_fx", true)
	light.light_color = d[0]
	light.light_energy = light_energy(plus)
	light.omni_range = 2.2 if plus >= 10 else 1.4
	light.position = box.get_center()
	node.add_child(light)
	if plus < 7:
		return
	var p := CPUParticles3D.new()
	p.set_meta("enhance_fx", true)
	p.amount = sparks(plus)
	p.lifetime = 1.1
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	p.emission_box_extents = box.size * 0.5
	p.position = box.get_center()
	p.direction = Vector3.UP
	p.spread = 25.0
	p.gravity = Vector3(0, 0.25, 0)
	p.initial_velocity_min = 0.05
	p.initial_velocity_max = 0.2
	p.scale_amount_min = 0.5
	p.scale_amount_max = 1.0
	var curve := Curve.new()
	curve.add_point(Vector2(0, 0))
	curve.add_point(Vector2(0.2, 1))
	curve.add_point(Vector2(1, 0))
	p.scale_amount_curve = curve
	var q := SphereMesh.new()                   # small round sparks
	q.radius = 0.007
	q.height = 0.014
	q.radial_segments = 8
	q.rings = 4
	var sm := StandardMaterial3D.new()
	sm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	sm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	sm.albedo_color = Color(1.0, 0.88, 0.55) * 2.5
	sm.vertex_color_use_as_albedo = true
	q.material = sm
	p.mesh = q
	var g := Gradient.new()
	g.set_color(0, Color(1.0, 0.95, 0.8))
	g.set_color(1, Color(1.0, 0.6, 0.2))
	p.color_ramp = g
	node.add_child(p)
