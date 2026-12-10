class_name TeleportGate
extends Node3D
## A city teleporter's platform, built in code: a round dais of pale stone
## with a gold inlaid rim and a gold eight-pointed star set into it, the
## TeleportEffect circle turning slowly on top, four short stone posts with
## blue crystals and a few drifting motes. It is flush with the ground (no
## collision): travellers simply walk onto it. Client only (the server has
## no visuals).

const STONE := Color(0.82, 0.78, 0.7)
const GOLD := Color(1.0, 0.76, 0.3)
const CRYSTAL := Color(0.35, 0.65, 1.0)

var radius := TeleportDatabase.GATE_RADIUS
var _circle_mat: ShaderMaterial
var _t := 0.0


func _ready() -> void:
	var stone := StandardMaterial3D.new()
	stone.albedo_color = STONE
	stone.roughness = 0.75
	var gold := StandardMaterial3D.new()
	gold.albedo_color = GOLD
	gold.metallic = 0.9
	gold.roughness = 0.3
	gold.emission_enabled = true
	gold.emission = GOLD
	gold.emission_energy_multiplier = 0.15
	var crystal := StandardMaterial3D.new()
	crystal.albedo_color = CRYSTAL
	crystal.emission_enabled = true
	crystal.emission = CRYSTAL
	crystal.emission_energy_multiplier = 2.2
	crystal.roughness = 0.15
	# the dais: mostly sunk so its top stands 6 cm above the ground (it also
	# covers small slopes)
	var dais := CylinderMesh.new()
	dais.top_radius = radius
	dais.bottom_radius = radius + 0.15
	dais.height = 0.6
	dais.radial_segments = 48
	_add(dais, stone, Vector3(0, -0.24, 0))
	var step := CylinderMesh.new()
	step.top_radius = radius + 0.45
	step.bottom_radius = radius + 0.55
	step.height = 0.5
	step.radial_segments = 48
	_add(step, stone, Vector3(0, -0.27, 0))
	# gold rims (inner and outer)
	for r in [radius - 0.08, radius * 0.62]:
		var tor := TorusMesh.new()
		tor.inner_radius = r - 0.05
		tor.outer_radius = r + 0.05
		tor.rings = 64
		tor.ring_segments = 6
		var mi := _add(tor, gold, Vector3(0, 0.06, 0))
		mi.scale.y = 0.3
	# the gold star: eight thin bars from the centre
	for i in 8:
		var bar := BoxMesh.new()
		bar.size = Vector3(0.07, 0.02, radius * (0.6 if i % 2 == 0 else 0.42))
		var mi := _add(bar, gold, Vector3(0, 0.065, 0))
		mi.rotation.y = i * PI / 4.0
		mi.position += Basis(Vector3.UP, i * PI / 4.0) * Vector3(0, 0, bar.size.z / 2.0)
	# four posts with crystals, on the step
	for i in 4:
		var a := PI / 4.0 + i * PI / 2.0
		var at := Vector3(sin(a), 0, cos(a)) * (radius + 0.25)
		var post := CylinderMesh.new()
		post.top_radius = 0.1
		post.bottom_radius = 0.14
		post.height = 0.9
		post.radial_segments = 8
		_add(post, stone, at + Vector3(0, 0.45, 0))
		var cap := TorusMesh.new()
		cap.inner_radius = 0.08
		cap.outer_radius = 0.15
		_add(cap, gold, at + Vector3(0, 0.9, 0))
		var gem := PrismMesh.new()
		gem.size = Vector3(0.16, 0.3, 0.16)
		var g := _add(gem, crystal, at + Vector3(0, 1.08, 0))
		var g2 := _add(gem, crystal, at + Vector3(0, 0.98, 0))
		g2.rotation.x = PI
		g2.scale = Vector3(1, 0.5, 1)
		g.set_meta("bob", i)
	# the circle of light on the dais
	var q := QuadMesh.new()
	q.size = Vector2(radius * 1.9, radius * 1.9)
	q.orientation = PlaneMesh.FACE_Y
	_circle_mat = ShaderMaterial.new()
	_circle_mat.shader = TeleportEffect.circle_shader()
	_circle_mat.set_shader_parameter("power", 0.45)
	var c := MeshInstance3D.new()
	c.mesh = q
	c.material_override = _circle_mat
	c.position.y = 0.075
	c.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	c.visibility_range_end = 90.0
	add_child(c)
	# drifting motes
	var motes := GPUParticles3D.new()
	motes.amount = 24
	motes.lifetime = 3.0
	motes.visibility_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 6, 8))
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	pm.emission_ring_axis = Vector3.UP
	pm.emission_ring_radius = radius * 0.8
	pm.emission_ring_inner_radius = radius * 0.2
	pm.emission_ring_height = 0.05
	pm.direction = Vector3.UP
	pm.spread = 12.0
	pm.initial_velocity_min = 0.3
	pm.initial_velocity_max = 0.7
	pm.gravity = Vector3.ZERO
	pm.scale_min = 0.6
	pm.scale_max = 1.2
	var ramp := Gradient.new()
	ramp.set_color(0, Color(CRYSTAL, 1.0))
	ramp.set_color(1, Color(GOLD, 1.0))
	ramp.add_point(0.5, Color(0.92, 0.96, 1.0))
	var rt := GradientTexture1D.new()
	rt.gradient = ramp
	pm.color_initial_ramp = rt
	var fade := Curve.new()
	fade.add_point(Vector2(0, 0))
	fade.add_point(Vector2(0.2, 1))
	fade.add_point(Vector2(1, 0))
	var ft := CurveTexture.new()
	ft.curve = fade
	pm.scale_curve = ft
	motes.process_material = pm
	var dot := QuadMesh.new()
	dot.size = Vector2(0.06, 0.06)
	var dm := StandardMaterial3D.new()
	dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	dm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	dm.vertex_color_use_as_albedo = true
	dm.albedo_color = Color(1.6, 1.6, 1.6)
	dot.material = dm
	motes.draw_pass_1 = dot
	motes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	motes.visibility_range_end = 70.0
	add_child(motes)
	var light := OmniLight3D.new()
	light.light_color = Color(0.55, 0.75, 1.0)
	light.light_energy = 0.6
	light.omni_range = 5.0
	light.position.y = 0.8
	light.distance_fade_enabled = true
	light.distance_fade_begin = 50.0
	light.distance_fade_length = 10.0
	add_child(light)


func _add(mesh: Mesh, mat: Material, at: Vector3) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = at
	mi.visibility_range_end = 160.0
	add_child(mi)
	return mi


func _process(dt: float) -> void:
	_t += dt
	_circle_mat.set_shader_parameter("spin", _t * 0.25)
	_circle_mat.set_shader_parameter("power", 0.4 + 0.08 * sin(_t * 1.7))
	for ch in get_children():
		if ch.has_meta("bob"):
			ch.rotation.y = _t * 0.8
