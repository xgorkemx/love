class_name Wilds
extends Node3D
## The living land outside the walls (client only; nothing here touches play):
## herds of sheep and horses grazing in the eastern meadows, flocks of birds
## wheeling over the river, the meadows, the pines and the oasis by day, sand
## blowing over the Singing Dunes, and the region ambience (wind, sand, birds,
## water, pines, night crickets) crossfaded by where the player stands and the
## hour.

## Herds: model, centre, wander radius, head count, walking speed (m/s).
const HERDS := [
	["sheep", Vector2(385, 330), 26.0, 11, 0.55],
	["sheep", Vector2(120, -150), 22.0, 8, 0.55],
	["horse", Vector2(255, 70), 34.0, 6, 1.3],
	["horse", Vector2(-150, 200), 30.0, 5, 1.3],
]
## Where each herd animal's head joins its body (model space) and how far it
## dips to graze.
const NECK := {"sheep": [Vector3(0, 0.78, 0.48), 0.95], "horse": [Vector3(0, 1.35, 0.75), 1.25]}
## Bird flocks: centre, circle radius, height above the ground, birds.
const FLOCKS := [
	[Vector2(300, -10), 60.0, 34.0, 9],        # over the river by the bridge
	[Vector2(330, 260), 80.0, 40.0, 12],       # the eastern meadows
	[Vector2(-40, -330), 70.0, 55.0, 8],       # the pine heights
	[Vector2(-350, 95), 45.0, 28.0, 7],        # the oasis
	[Vector2(200, -260), 90.0, 50.0, 6],       # the northern steppe
]
const ACTIVE := 180.0          # herds further than this from the camera stand still

var world: Node
var terrain: Terrain
var animals: Array = []        # [{root, head, kind, home, radius, speed, target, wait, graze}]
var birds: Array = []          # [{root, wings: [l, r], c, r, h, a, w, flap}]
var sand: GPUParticles3D
var sand_wisps: GPUParticles3D
var region := {}               # the last ambience weights (also for tests)
var _rng := RandomNumberGenerator.new()
var _t := 0.0


func build(w: Node, t: Terrain) -> void:
	name = "Wilds"
	world = w
	terrain = t
	_rng.seed = 777
	for h: Array in HERDS:
		_herd(h[0], h[1], h[2], int(h[3]), h[4])
	var mesh := _bird_meshes()
	for f: Array in FLOCKS:
		for i in int(f[3]):
			_bird(mesh, f[0], f[1], f[2])
	_build_sand()


# ------------------------------------------------------------------ herds
func _herd(kind: String, c: Vector2, r: float, count: int, speed: float) -> void:
	for i in count:
		var p := _graze_spot(c, r)
		var root := Props.arch(kind)
		add_child(root)
		var head := Props.arch(kind + "_head")
		root.add_child(head)
		head.position = NECK[kind][0]
		root.position = Vector3(p.x, terrain.height_at(p.x, p.y), p.y)
		root.rotation.y = _rng.randf() * TAU
		var sc := _rng.randf_range(0.9, 1.08)
		root.scale = Vector3(sc, sc, sc)
		for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			mi.visibility_range_end = 160.0
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if kind == "horse" else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		animals.append({"root": root, "head": head, "kind": kind, "home": c, "radius": r, "speed": speed * _rng.randf_range(0.85, 1.15),
			"target": Vector2.INF, "wait": _rng.randf_range(0.0, 8.0), "graze": _rng.randf() < 0.6, "phase": _rng.randf() * TAU})


func _graze_spot(c: Vector2, r: float) -> Vector2:
	for k in 12:
		var p := c + Vector2.from_angle(_rng.randf() * TAU) * sqrt(_rng.randf()) * r
		if terrain.height_at(p.x, p.y) > Terrain.RIVER_Y + 0.8 and not Sites.clear_at(p.x, p.y):
			return p
	return c


func _update_herds(dt: float, cam: Vector3) -> void:
	for a: Dictionary in animals:
		var root: Node3D = a.root
		var pos := root.position
		if Vector2(pos.x - cam.x, pos.z - cam.z).length() > ACTIVE:
			continue
		var head: Node3D = a.head
		var dip: float = NECK[a.kind][1]
		if a.target == Vector2.INF:
			# standing: graze (head down, a nibble now and then) or look about
			a.wait -= dt
			var want: float = dip + sin(_t * 2.3 + a.phase) * 0.08 if a.graze else -0.1 + sin(_t * 0.7 + a.phase) * 0.12
			head.rotation.x = lerpf(head.rotation.x, want, clampf(dt * 2.5, 0.0, 1.0))
			if a.wait <= 0.0:
				a.target = _graze_spot(a.home, a.radius)
				if a.target.distance_to(Vector2(pos.x, pos.z)) > a.radius:      # not across the whole field at once
					a.target = Vector2(pos.x, pos.z).lerp(a.target, 0.4)
		else:
			var to: Vector2 = a.target - Vector2(pos.x, pos.z)
			if to.length() < 0.4:
				a.target = Vector2.INF
				a.wait = _rng.randf_range(4.0, 14.0)
				a.graze = _rng.randf() < 0.7
				continue
			var yaw := atan2(to.x, to.y)
			root.rotation.y = lerp_angle(root.rotation.y, yaw, clampf(dt * 3.0, 0.0, 1.0))
			var step: Vector2 = to.normalized() * float(a.speed) * dt
			pos.x += step.x
			pos.z += step.y
			head.rotation.x = lerpf(head.rotation.x, 0.15 + sin(_t * 6.0 + a.phase) * 0.05, clampf(dt * 3.0, 0.0, 1.0))
		var bob := absf(sin(_t * 7.0 + a.phase)) * 0.04 if a.target != Vector2.INF else 0.0
		pos.y = terrain.height_at(pos.x, pos.z) + bob
		root.position = pos


# ------------------------------------------------------------------ birds
static func _bird_meshes() -> Array:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.12, 0.1, 0.09)
	mat.roughness = 0.9
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	var body := PrismMesh.new()
	body.size = Vector3(0.09, 0.07, 0.34)
	body.material = mat
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for v in [Vector3(0, 0, 0.09), Vector3(0, 0, -0.07), Vector3(0.42, 0, -0.02)]:
		st.set_normal(Vector3.UP)
		st.add_vertex(v)
	st.set_material(mat)
	return [body, st.commit()]


func _bird(mesh: Array, c: Vector2, r: float, h: float) -> void:
	var root := Node3D.new()
	add_child(root)
	var body := MeshInstance3D.new()
	body.mesh = mesh[0]
	body.rotation.x = PI / 2          # the prism's ridge points along +z
	body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(body)
	var wings := []
	for s in [-1.0, 1.0]:
		var w := MeshInstance3D.new()
		w.mesh = mesh[1]
		w.scale = Vector3(s, 1, 1)
		w.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(w)
		wings.append(w)
	var sc := _rng.randf_range(0.9, 1.3)
	root.scale = Vector3(sc, sc, sc)
	birds.append({"root": root, "wings": wings, "c": c, "r": r * _rng.randf_range(0.6, 1.1), "h": h + _rng.randf_range(-6.0, 8.0),
		"a": _rng.randf() * TAU, "w": _rng.randf_range(0.12, 0.2) * (1.0 if _rng.randf() < 0.85 else -1.0),
		"flap": _rng.randf() * TAU, "wob": _rng.randf() * TAU})


func _update_birds(dt: float, day: float, cam: Vector3) -> void:
	var show := day > 0.05
	for b: Dictionary in birds:
		var root: Node3D = b.root
		root.visible = show
		if not show:
			continue
		var c: Vector2 = b.c
		if Vector2(c.x - cam.x, c.y - cam.z).length() > 420.0:
			root.visible = false
			continue
		b.a += float(b.w) * dt
		var a: float = b.a
		# loose circles that breathe in and out, rising and sinking a little
		var r: float = b.r * (1.0 + 0.25 * sin(_t * 0.21 + b.wob))
		var p := c + Vector2(cos(a), sin(a)) * r
		var y := terrain.height_at(c.x, c.y) + float(b.h) + sin(_t * 0.5 + b.wob) * 3.0
		root.position = Vector3(p.x, y, p.y)
		var dir := Vector2(-sin(a), cos(a)) * signf(b.w)
		root.rotation.y = atan2(dir.x, dir.y)
		root.rotation.z = -signf(b.w) * 0.25           # banked into the turn
		# flap in bursts, then glide
		var burst := sin(_t * 0.6 + b.wob) > -0.2
		b.flap += dt * (13.0 if burst else 0.0)
		var flap := sin(float(b.flap)) * 0.7 if burst else lerpf(0.0, 0.1, 0.5)
		(b.wings[0] as Node3D).rotation.z = flap
		(b.wings[1] as Node3D).rotation.z = -flap


# ------------------------------------------------------------------ blowing sand
func _build_sand() -> void:
	# fine streaks racing low over the ground, and big soft veils of dust
	sand = _sand_emitter(1600, Vector2(1.4, 0.06), Vector2(0.6, 1.4), 2.4, Color(1.0, 0.95, 0.82, 0.75), Vector3(70, 1.6, 70), true)
	sand_wisps = _sand_emitter(110, Vector2(9.0, 3.0), Vector2(0.8, 1.6), 5.0, Color(0.97, 0.9, 0.74, 0.2), Vector3(90, 2.0, 90), false)


func _sand_emitter(count: int, size: Vector2, size_range: Vector2, life: float, col: Color, box: Vector3, streak: bool) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = count
	p.lifetime = life
	p.local_coords = false
	p.emitting = false
	p.visibility_aabb = AABB(Vector3(-80, -10, -80), Vector3(160, 30, 160))
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	pm.emission_box_extents = box * 0.5
	pm.direction = Vector3(1.0, 0.04, 0.35)
	pm.spread = 8.0
	pm.initial_velocity_min = 6.0 if streak else 2.5
	pm.initial_velocity_max = 11.0 if streak else 4.5
	pm.gravity = Vector3(0, -0.2, 0)
	pm.scale_min = size_range.x
	pm.scale_max = size_range.y
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0))
	fade.add_point(0.25, Color(1, 1, 1, 1))
	fade.add_point(0.75, Color(1, 1, 1, 1))
	fade.set_color(fade.get_point_count() - 1, Color(1, 1, 1, 0))
	var ft := GradientTexture1D.new()
	ft.gradient = fade
	pm.color_ramp = ft
	pm.color = col
	p.process_material = pm
	var q := QuadMesh.new()
	q.size = size
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.disable_receive_shadows = true
	m.albedo_texture = _soft_dot()
	# streaks lie along their flight; veils face the camera
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES if not streak else BaseMaterial3D.BILLBOARD_FIXED_Y
	q.material = m
	p.draw_pass_1 = q
	add_child(p)
	return p


static func _soft_dot() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(1.0, 0.5)
	t.width = 64
	t.height = 64
	return t


# ------------------------------------------------------------------ per frame
func _process(dt: float) -> void:
	_t += dt
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var cp := cam.global_position
	var h: float = world.time_of_day
	var day := clampf(sin((h - 6.0) / 12.0 * PI) * 2.0 + 0.2, 0.0, 1.0)
	_update_herds(dt, cp)
	_update_birds(dt, day, cp)
	# where the player stands decides the sand and the sound
	var me: Vector3 = world.player.global_position if world.player else cp
	region = weights_at(me.x, me.z, day)
	var d: float = region.desert
	for e: GPUParticles3D in [sand, sand_wisps]:
		e.emitting = d > 0.25
		e.amount_ratio = clampf((d - 0.2) * 1.5, 0.0, 1.0) * (0.5 if Gfx.level() == 0 else 1.0)
		e.global_position = Vector3(me.x - 20.0, me.y + (1.2 if e == sand else 3.2), me.z - 7.0)   # upwind of the player
	Sound.set_ambience(region, dt)


## Ambience weights at (x, z): wind, desert, meadow, river, forest, night.
func weights_at(x: float, z: float, day: float) -> Dictionary:
	var r := terrain._raw_height(x, z, false)
	var city: float = r.city
	var desert: float = clampf(float(r.desert) * 1.2, 0.0, 1.0) * (1.0 - city)
	var north: float = r.north
	var river := maxf(1.0 - smoothstep(12.0, 80.0, float(r.rd)), (1.0 - smoothstep(6.0, 40.0, float(r.sd))) * 0.85)   # brooks babble too
	var green := clampf(1.0 - desert - north * 0.8, 0.0, 1.0)
	var night := 1.0 - day
	return {
		"wind": 0.35 + 0.5 * maxf(float(r.edge), maxf(north * 0.7, desert * 0.4)),
		"desert": desert,
		"meadow": green * (0.55 + 0.45 * float(r.meadow)) * day * (1.0 - city * 0.6),
		"river": river,
		"forest": north * (1.0 - float(r.edge) * 0.5) * (0.4 + 0.6 * day),
		"night": night * (1.0 - desert * 0.7) * (1.0 - city * 0.5),
	}
