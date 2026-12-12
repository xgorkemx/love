class_name LobbyStage
extends Node3D
## The 3D backdrop of the menus: a temple courtyard at golden hour with the
## character dais. Holds the avatars shown on character select / creation.

var cam: Camera3D
var sun: DirectionalLight3D
var avatars: Array[Avatar] = []
var _cam_from := Transform3D()
var _cam_to := Transform3D()
var _cam_t := 1.0
var _time := 0.0
var spin := 0.0            # creation turntable yaw

var SHOTS := {
	"title": [Vector3(0, 9, 44), Vector3(0, 7, -20)],
	"login": [Vector3(-9, 4.5, 26), Vector3(-2, 5, 0)],
	"select": [Vector3(0, 2.6, 7.2), Vector3(0, 1.75, 0)],
	"create": [Vector3(-1.0, 2.0, 4.6), Vector3(-1.0, 1.45, 0)],
	"create_face": [Vector3(-0.62, 2.74, 1.45), Vector3(-0.36, 2.64, 0.3)],
}


func _ready() -> void:
	_build_environment()
	_build_set()
	cam = Camera3D.new()
	cam.fov = 50
	cam.far = 3000
	add_child(cam)
	shot("title", true)


func _build_environment() -> void:
	var we := WorldEnvironment.new()
	var e := Environment.new()
	var sky := Sky.new()
	var pm := PanoramaSkyMaterial.new()
	pm.panorama = load("res://assets/sky/day.hdr")
	pm.energy_multiplier = 0.9
	sky.sky_material = pm
	e.background_mode = Environment.BG_SKY
	e.sky = sky
	e.sky_rotation.y = deg_to_rad(110)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	e.ambient_light_energy = 0.8
	e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_ACES
	e.tonemap_exposure = 0.95
	e.ssao_enabled = true
	e.ssao_radius = 1.2
	e.glow_enabled = true
	e.glow_intensity = 0.45
	e.glow_bloom = 0.05
	e.fog_enabled = true
	e.fog_light_color = Color(0.85, 0.74, 0.6)
	e.fog_density = 0.0015
	e.fog_aerial_perspective = 0.5
	e.adjustment_enabled = true
	e.adjustment_saturation = 1.08
	e.adjustment_contrast = 1.05
	Gfx.apply_env(e)
	we.environment = e
	we.camera_attributes = Gfx.camera_attributes()
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.86, 0.68)
	sun.light_energy = 1.6
	sun.rotation_degrees = Vector3(-24, -35, 0)
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 120
	add_child(sun)


func _build_set() -> void:
	# ground: stone courtyard paving
	var g := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(400, 400)
	pm.subdivide_depth = 4
	pm.subdivide_width = 4
	g.mesh = pm
	g.material_override = Mats.pbr("paving", Vector3(80, 80, 1))
	add_child(g)
	Props.place(self, "stage_dais", Vector3(0, 0, 0), 0, false)
	Props.place(self, "hall", Vector3(0, 0, -28), 0, false)
	Props.place(self, "pagoda", Vector3(-34, 0, -48), 0.3, false)
	Props.place(self, "pagoda", Vector3(40, 0, -62), -0.2, false)
	Props.place(self, "paifang", Vector3(0, 0, 18), PI, false)
	for x in [-14, 14]:
		Props.place(self, "house_tall", Vector3(x * 1.9, 0, -6), -signf(x) * PI / 2, false)
	for i in 6:
		var z := -14.0 + i * 6.0
		for s in [-1, 1]:
			Props.place(self, "lantern_post", Vector3(s * 11, 0, z), PI if s < 0 else 0.0, false)
			var l := OmniLight3D.new()
			l.light_color = Color(1.0, 0.6, 0.3)
			l.light_energy = 1.2
			l.omni_range = 7
			l.position = Vector3(s * 11 + (-0.95 if s < 0 else 0.95), 2.9, z)
			add_child(l)
	for s in [-1, 1]:                      # lanterns on the dais pillars
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.62, 0.32)
		l.light_energy = 2.0
		l.omni_range = 9
		l.position = Vector3(s * 7.5, 7.6, 3.0)
		add_child(l)
	# far city wall line
	for i in range(-6, 7):
		Props.place(self, "city_wall", Vector3(i * 20, 0, -95), 0, false)
	Props.place(self, "gate_tower", Vector3(0, 0, -96), 0, false)
	# soft key light on the dais for portraits
	var spot := SpotLight3D.new()
	spot.position = Vector3(2, 6, 7)
	spot.light_color = Color(1.0, 0.9, 0.78)
	spot.light_energy = 3.0
	spot.spot_range = 16
	spot.spot_angle = 30
	spot.shadow_enabled = true
	add_child(spot)
	spot.look_at(Vector3(0, 1.2, 0))


func shot(name: String, instant := false) -> void:
	var s: Array = SHOTS[name]
	var t := Transform3D().looking_at(s[1] - s[0], Vector3.UP)
	t.origin = s[0]
	_cam_from = cam.global_transform if not instant else t
	_cam_to = t
	_cam_t = 1.0 if instant else 0.0
	if instant:
		cam.global_transform = t


func _process(dt: float) -> void:
	_time += dt
	if _cam_t < 1.0:
		_cam_t = minf(1.0, _cam_t + dt / 1.4)
		var k := 1.0 - pow(1.0 - _cam_t, 3.0)
		cam.global_transform = _cam_from.interpolate_with(_cam_to, k)
	elif cam:
		# gentle breathing drift
		var t := _cam_to
		t.origin += Vector3(sin(_time * 0.21) * 0.15, sin(_time * 0.33) * 0.06, 0)
		cam.global_transform = t
	for a in avatars:
		if a.has_meta("spin"):
			a.rotation.y = lerp_angle(a.rotation.y, spin, minf(1.0, dt * 8.0))


# ------------------------------------------------------------------ avatars
func clear_avatars() -> void:
	for a in avatars:
		a.queue_free()
	avatars.clear()


func show_roster(chars: Array, selected: int) -> void:
	clear_avatars()
	var n := chars.size()
	for i in n:
		var a := make_avatar(chars[i])
		var x := (i - (n - 1) / 2.0) * minf(1.9, 7.2 / maxf(n - 1, 1.0))      # six stand closer than four
		a.position = Vector3(x, 1.0, -0.4 if i == selected else -1.2)
		a.rotation.y = -x * 0.08
		avatars.append(a)
	highlight(selected)


func highlight(i: int) -> void:
	for k in avatars.size():
		var a := avatars[k]
		var tw := create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		tw.tween_property(a, "position:z", 0.6 if k == i else -1.2, 0.5)
		if k == i:
			a.play_base(&"Idle" if a.appearance.archetype != "archer" else &"Idle_FoldArms")
			a.play_once(&"Yes")
		else:
			a.play_base(&"Idle")


func show_single(app: Dictionary) -> Avatar:
	clear_avatars()
	var a := make_avatar(app)
	a.position = Vector3(0, 1.0, 0.3)
	a.set_meta("spin", true)
	avatars.append(a)
	return a


func make_avatar(app: Dictionary) -> Avatar:
	var a := Avatar.new()
	add_child(a)
	a.setup(app)
	var arch: Dictionary = Game.ARCHETYPES[app.archetype]
	if app.get("equip") is Dictionary:
		a.hold_equipment(app)              # an existing character: what it wears
	elif app.archetype == "archer":
		a.set_weapons(null, Props.weapon("bow"))
	else:
		a.set_weapons(Props.weapon(arch.weapon), Props.weapon(arch.offhand))
	return a
