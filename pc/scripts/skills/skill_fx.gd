class_name SkillFx
## Visual effects of the skills and status effects: glowing projectiles with
## trails, arrows, slashes, lightning bolts and chains, explosions, shock
## rings, the falling meteor and its warning circle, ice shards, and the marks
## a status leaves on a monster (flames, ice block, stars, frost ring, blood).
## Pure visuals: no damage is dealt here.

const COLORS := {
	"phys": Color(1.0, 0.92, 0.75), "arcane": Color(1.0, 0.45, 0.95), "fire": Color(1.0, 0.5, 0.12),
	"ice": Color(0.55, 0.88, 1.0), "light": Color(0.75, 0.85, 1.0), "blood": Color(0.85, 0.08, 0.1),
	# arrow looks (BowDraw.LOOKS)
	"gold": Color(1.0, 0.82, 0.18), "red": Color(1.0, 0.2, 0.06), "blue": Color(0.3, 0.62, 1.0),
	"storm": Color(0.72, 0.62, 1.0), "blast": Color(1.0, 0.5, 0.08), "silver": Color(0.85, 0.92, 1.0),
	"wind": Color(0.55, 1.0, 0.7), "phantom": Color(0.35, 1.0, 0.9),
}

static var _mats := {}
static var _soft: Texture2D


## A soft round spot (white centre fading to transparent) for particles.
static func soft_tex() -> Texture2D:
	if _soft == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.add_point(0.35, Color(1, 1, 1, 0.55))
		g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		t.width = 64
		t.height = 64
		_soft = t
	return _soft


## Additive particle material: soft spot texture tinted by the particle colour.
static func particle_mat(billboard := BaseMaterial3D.BILLBOARD_PARTICLES) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = soft_tex()
	m.billboard_mode = billboard
	m.billboard_keep_scale = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


static func col(el: String) -> Color:
	return COLORS.get(el, COLORS.phys)


## Additive, unshaded, glowing material (cached per colour).
static func glow_mat(c: Color, energy := 3.0) -> StandardMaterial3D:
	var k := "%s_%.1f" % [c.to_html(), energy]
	if _mats.has(k):
		return _mats[k]
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.albedo_color = Color(c.r * energy * 0.5, c.g * energy * 0.5, c.b * energy * 0.5, c.a)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.no_depth_test = false
	_mats[k] = m
	return m


static func _fade_mat(c: Color, energy := 3.0) -> StandardMaterial3D:
	var m: StandardMaterial3D = glow_mat(c, energy).duplicate()
	return m


static func _mesh(parent: Node, mesh: Mesh, mat: Material, pos: Vector3) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	mi.global_position = pos
	return mi


static func _sphere(r: float) -> SphereMesh:
	var s := SphereMesh.new()
	s.radius = r
	s.height = r * 2.0
	s.radial_segments = 12
	s.rings = 6
	return s


## Expanding, fading sphere.
static func burst(parent: Node, p: Vector3, c: Color, radius: float, dur := 0.45) -> void:
	var mat := _fade_mat(c, 2.5)
	var m := _mesh(parent, _sphere(0.5), mat, p)
	m.scale = Vector3.ONE * 0.2
	var tw := m.create_tween().set_parallel()
	tw.tween_property(m, "scale", Vector3(radius * 2, radius * 0.8, radius * 2), dur).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	tw.tween_property(mat, "albedo_color:a", 0.0, dur)
	tw.chain().tween_callback(m.queue_free)


## Flat shock ring on the ground growing to `radius`.
static func ring(parent: Node, p: Vector3, c: Color, radius: float, dur := 0.5) -> void:
	var t := TorusMesh.new()
	t.inner_radius = 0.86
	t.outer_radius = 1.0
	t.rings = 32
	t.ring_segments = 6
	var mat := _fade_mat(c, 3.0)
	var m := _mesh(parent, t, mat, p + Vector3(0, 0.15, 0))
	m.scale = Vector3(0.3, 0.15, 0.3)
	var tw := m.create_tween().set_parallel()
	tw.tween_property(m, "scale", Vector3(radius, 0.15, radius), dur).set_ease(Tween.EASE_OUT)
	tw.tween_property(mat, "albedo_color:a", 0.0, dur)
	tw.chain().tween_callback(m.queue_free)


## A ground circle that stays for `dur` seconds (meteor warning, frozen ground).
static func zone(parent: Node, p: Vector3, c: Color, radius: float, dur: float) -> void:
	var cyl := CylinderMesh.new()
	cyl.top_radius = 1.0
	cyl.bottom_radius = 1.0
	cyl.height = 0.04
	cyl.radial_segments = 40
	var mat := _fade_mat(Color(c, 0.28), 1.6)
	var m := _mesh(parent, cyl, mat, p + Vector3(0, 0.08, 0))
	m.scale = Vector3(radius, 1, radius)
	var t := TorusMesh.new()
	t.inner_radius = 0.95
	t.outer_radius = 1.0
	t.rings = 48
	var edge := _mesh(m, t, _fade_mat(Color(c, 0.9), 3.0), p + Vector3(0, 0.1, 0))
	edge.scale = Vector3(1, 0.5, 1)
	var tw := m.create_tween()
	tw.tween_property(mat, "albedo_color:a", 0.45, dur * 0.8)
	tw.tween_property(m, "scale", Vector3(radius * 1.05, 1, radius * 1.05), dur * 0.2)
	tw.tween_callback(m.queue_free)


## Melee slash: a bright crescent swept in front of the attacker at `p`.
static func slash(parent: Node, p: Vector3, yaw: float, c: Color, size := 1.6, tilt := 0.0) -> void:
	var am := ArrayMesh.new()
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 16
	for i in n:
		var a0 := lerpf(-1.2, 1.2, float(i) / n)
		var a1 := lerpf(-1.2, 1.2, float(i + 1) / n)
		var w0 := sin(PI * float(i) / n) * 0.28
		var w1 := sin(PI * float(i + 1) / n) * 0.28
		var o0 := Vector3(sin(a0), 0, cos(a0))
		var o1 := Vector3(sin(a1), 0, cos(a1))
		st.add_vertex(o0 * (1.0 - w0))
		st.add_vertex(o0)
		st.add_vertex(o1)
		st.add_vertex(o0 * (1.0 - w0))
		st.add_vertex(o1)
		st.add_vertex(o1 * (1.0 - w1))
	st.commit(am)
	var mat := _fade_mat(c, 3.5)
	var m := _mesh(parent, am, mat, p)
	m.rotation = Vector3(tilt, yaw, 0)
	m.scale = Vector3.ONE * size * 0.6
	var tw := m.create_tween().set_parallel()
	tw.tween_property(m, "scale", Vector3.ONE * size, 0.18)
	tw.tween_property(m, "rotation:y", yaw + 0.6, 0.22)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.25).set_delay(0.06)
	tw.chain().tween_callback(m.queue_free)


## A jagged lightning bolt from `a` to `b`.
static func bolt(parent: Node, a: Vector3, b: Vector3, c: Color, width := 0.07, dur := 0.28) -> void:
	var holder := Node3D.new()
	parent.add_child(holder)
	var pts: Array = [a]
	var segs := maxi(4, int(a.distance_to(b) / 1.2))
	var dir := (b - a)
	var side := dir.cross(Vector3.UP).normalized()
	if side.length() < 0.1:
		side = Vector3.RIGHT
	var up := dir.cross(side).normalized()
	for i in range(1, segs):
		var t := float(i) / segs
		var jit := sin(t * PI) * 0.45
		pts.append(a + dir * t + side * randf_range(-jit, jit) + up * randf_range(-jit, jit))
	pts.append(b)
	var mat := _fade_mat(c, 4.0)
	for i in pts.size() - 1:
		var p0: Vector3 = pts[i]
		var p1: Vector3 = pts[i + 1]
		var bx := BoxMesh.new()
		bx.size = Vector3(width, width, p0.distance_to(p1))
		var m := _mesh(holder, bx, mat, (p0 + p1) / 2.0)
		if p0.distance_to(p1) > 0.01:
			m.look_at(p1, Vector3.UP if absf((p1 - p0).normalized().y) < 0.98 else Vector3.RIGHT)
	var tw := holder.create_tween()
	tw.tween_property(mat, "albedo_color:a", 0.0, dur).set_delay(dur * 0.4)
	tw.tween_callback(holder.queue_free)


## A bolt from the sky onto `p`, with a flash.
static func sky_strike(parent: Node, p: Vector3, c: Color) -> void:
	bolt(parent, p + Vector3(randf_range(-1.5, 1.5), 14, randf_range(-1.5, 1.5)), p, c, 0.12, 0.3)
	bolt(parent, p + Vector3(randf_range(-2, 2), 12, randf_range(-2, 2)), p, Color(c, 0.6), 0.05, 0.25)
	burst(parent, p + Vector3(0, 0.3, 0), c, 1.2, 0.35)
	ring(parent, p, c, 1.8, 0.35)


## Ice crystals bursting out of the ground around `p`.
static func shards(parent: Node, p: Vector3, radius: float, count := 10) -> void:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.75, 0.92, 1.0, 0.75)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.emission_enabled = true
	mat.emission = Color(0.3, 0.6, 1.0)
	mat.emission_energy_multiplier = 1.2
	mat.roughness = 0.05
	mat.metallic_specular = 1.0
	var pm := PrismMesh.new()
	pm.size = Vector3(0.35, 1.2, 0.35)
	for i in count:
		var a := TAU * i / count + randf() * 0.4
		var r := radius * randf_range(0.35, 0.95)
		var q := p + Vector3(cos(a) * r, 0, sin(a) * r)
		var m := _mesh(parent, pm, mat, q - Vector3(0, 0.8, 0))
		m.rotation = Vector3(randf_range(-0.4, 0.4), randf() * TAU, randf_range(-0.4, 0.4))
		var s := randf_range(0.6, 1.3)
		m.scale = Vector3(s, s, s)
		var tw := m.create_tween()
		tw.tween_property(m, "global_position:y", q.y + 0.2, 0.12)
		tw.tween_interval(0.5)
		tw.tween_property(m, "scale", Vector3(s, 0.01, s), 0.3)
		tw.tween_callback(m.queue_free)


## Trail puffs left behind a moving projectile (pooled: see _glow_take).
static func puff(parent: Node, p: Vector3, c: Color, r := 0.18) -> void:
	var m := _glow_take(parent, c, p, r)
	var mat: StandardMaterial3D = m.material_override
	var tw := m.create_tween().set_parallel()
	tw.tween_property(m, "scale", Vector3.ONE * r * 0.2, 0.35)
	tw.tween_property(mat, "albedo_color:a", 0.0, 0.35)
	tw.chain().tween_callback(func(): _glow_give(m))


## A small glowing mote flying from `p` by `vel` (m/s) for `life` seconds,
## shrinking as it goes (embers, sparkles, frost, debris). Pooled.
static func spark(parent: Node, p: Vector3, c: Color, vel: Vector3, life := 0.4, r := 0.05) -> void:
	var m := _glow_take(parent, c, p, r)
	var mat: StandardMaterial3D = m.material_override
	var tw := m.create_tween().set_parallel()
	tw.tween_property(m, "global_position", p + vel * life, life).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	tw.tween_property(m, "scale", Vector3.ONE * r * 0.15, life)
	tw.tween_property(mat, "albedo_color:a", 0.0, life).set_ease(Tween.EASE_IN)
	tw.chain().tween_callback(func(): _glow_give(m))


# ------------------------------------------------------------------ pooling, LOD
## Puffs and sparks are many small, short-lived spheres: they are kept in a
## pool and reused instead of being made and freed every few frames. Pooled
## spheres stay hidden under the node they were last used in; when that node
## goes (a scene change) they go with it and the pool skips them.
const POOL_MAX := 160
static var _pool: Array = []
static var _unit: SphereMesh


static func _glow_take(parent: Node, c: Color, p: Vector3, r: float) -> MeshInstance3D:
	var m: MeshInstance3D = null
	while not _pool.is_empty() and m == null:
		var q = _pool.pop_back()
		if is_instance_valid(q) and q.is_inside_tree():
			m = q
	if m == null:
		if _unit == null:
			_unit = _sphere(1.0)
			_unit.radial_segments = 8
			_unit.rings = 4
		m = MeshInstance3D.new()
		m.mesh = _unit
		m.material_override = _fade_mat(Color.WHITE, 2.0)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(m)
	elif m.get_parent() != parent:
		m.reparent(parent, false)
	var mat: StandardMaterial3D = m.material_override
	mat.albedo_color = Color(c.r, c.g, c.b, 1.0)
	m.visible = true
	m.global_position = p
	m.scale = Vector3.ONE * r
	return m


static func _glow_give(m: MeshInstance3D) -> void:
	if not is_instance_valid(m):
		return
	if _pool.size() < POOL_MAX:
		m.visible = false
		_pool.append(m)
	else:
		m.queue_free()


## Level of detail for effects at `p`: 2 full, 1 reduced (no lights), 0 far
## away or on a window-less server (only what is needed to see the hit).
static func detail(where: Node, p: Vector3) -> int:
	if DisplayServer.get_name() == "headless" or not where.is_inside_tree():
		return 0
	var cam := where.get_viewport().get_camera_3d()
	if cam == null:
		return 1
	var d := cam.global_position.distance_to(p)
	if d > 60.0:
		return 0
	return 2 if d < 38.0 else 1


## Dynamic lights from effects are capped (LIGHT_MAX at once) and only used
## from the Medium graphics level up.
const LIGHT_MAX := 6
static var _lights := 0


static func light_ok(where: Node, p: Vector3) -> bool:
	return _lights < LIGHT_MAX and Gfx.level() >= 1 and detail(where, p) == 2


static func make_light(c: Color, energy: float, rng: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = c
	l.light_energy = energy
	l.omni_range = rng
	l.shadow_enabled = false
	_lights += 1
	l.tree_exited.connect(func(): _lights -= 1)
	return l


## A short flash of light where something lands (within the light budget).
static func flash(parent: Node, p: Vector3, c: Color, energy := 3.0, rng := 4.0, dur := 0.3) -> void:
	if not light_ok(parent, p):
		return
	var l := make_light(c, energy, rng)
	parent.add_child(l)
	l.global_position = p + Vector3(0, 0.3, 0)
	var tw := l.create_tween()
	tw.tween_property(l, "light_energy", 0.0, dur).set_ease(Tween.EASE_IN)
	tw.tween_callback(l.queue_free)


## A glowing ribbon left behind a flying arrow: the last TRAIL_LIFE seconds of
## its path as a strip that faces the camera, wide and bright at the arrow and
## thinning to nothing behind it. It stays in the world after the arrow lands
## and fades out.
class Ribbon:
	extends MeshInstance3D
	const LIFE := 0.16
	var src: Node3D
	var colour := Color.WHITE
	var width := 0.12
	var _pts: Array = []          # [position, age]
	var _im := ImmediateMesh.new()
	static var _mat: StandardMaterial3D

	func setup(from: Node3D, c: Color, w: float) -> void:
		src = from
		colour = c
		width = w
		top_level = true
		mesh = _im
		cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if _mat == null:
			_mat = SkillFx.particle_mat(BaseMaterial3D.BILLBOARD_DISABLED)
			_mat.albedo_texture = null
		material_override = _mat
		_pts.append([from.global_position, 0.0])

	func _process(dt: float) -> void:
		for q in _pts:
			q[1] += dt
		while not _pts.is_empty() and _pts[0][1] > LIFE:
			_pts.pop_front()
		if is_instance_valid(src) and src.is_inside_tree():
			_pts.append([src.global_position, 0.0])
		elif _pts.is_empty():
			queue_free()
			return
		_draw()

	func _draw() -> void:
		_im.clear_surfaces()
		if _pts.size() < 2:
			return
		var cam := get_viewport().get_camera_3d()
		var eye: Vector3 = cam.global_position if cam else Vector3(0, 50, 0)
		_im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
		for i in _pts.size():
			var p: Vector3 = _pts[i][0]
			var nxt: Vector3 = _pts[mini(i + 1, _pts.size() - 1)][0]
			var prv: Vector3 = _pts[maxi(i - 1, 0)][0]
			var dir := (nxt - prv)
			var side := dir.cross(eye - p)
			side = side.normalized() if side.length() > 1e-5 else Vector3.UP
			var k := 1.0 - clampf(float(_pts[i][1]) / LIFE, 0.0, 1.0)
			var c := Color(colour.r * 1.3, colour.g * 1.3, colour.b * 1.3, 0.7 * k * k)
			_im.surface_set_color(c)
			_im.surface_add_vertex(p + side * width * k)
			_im.surface_set_color(c)
			_im.surface_add_vertex(p - side * width * k)
		_im.surface_end()


## Projectile flying from `from` to node `target` (homing) or to point `to`.
## kind "arrow", "arrow:<look>" (a coloured arrow, BowDraw.LOOKS / element)
## or an element. `bend` swings the flight sideways (fanned volleys) and is 0
## at both ends. Awaitable: returns when it arrives.
static func projectile(parent: Node, from: Vector3, target: Node3D, to: Vector3, kind: String, speed: float, bend := Vector3.ZERO) -> void:
	var p := Proj.new()
	p.bend = bend
	parent.add_child(p)
	p.start(from, target, to, kind, speed)
	await p.arrived


## What an arrow of `look` does where it lands.
static func arrow_impact(parent: Node, p: Vector3, look: String) -> void:
	var c := col(look)
	match look:
		"gold":
			flash(parent, p, c, 3.0, 4.0, 0.3)
			burst(parent, p, c, 0.9, 0.3)
			ring(parent, p - Vector3(0, 0.9, 0), c, 1.2, 0.35)
			for i in 8:
				spark(parent, p, Color(1.0, 0.95, 0.6), Vector3(randf_range(-2, 2), randf_range(0.5, 2.5), randf_range(-2, 2)), 0.35, 0.035)
			for i in 6:
				var a := TAU * i / 6.0
				var e := _mesh(parent, _sphere(0.06), glow_mat(c, 4.0), p)
				var tw := e.create_tween()
				tw.tween_property(e, "global_position", p + Vector3(cos(a), randf_range(0.2, 0.8), sin(a)) * 0.9, 0.3)
				tw.tween_callback(e.queue_free)
		"red", "fire":
			flash(parent, p, Color(1.0, 0.45, 0.1), 4.0, 4.5, 0.4)
			burst(parent, p, Color(1.0, 0.35, 0.05), 1.1, 0.4)
			burst(parent, p, Color(1.0, 0.8, 0.3), 0.6, 0.25)
			for i in 10:
				spark(parent, p, Color(1.0, randf_range(0.3, 0.7), 0.08), Vector3(randf_range(-1.5, 1.5), randf_range(1.0, 3.0), randf_range(-1.5, 1.5)), randf_range(0.4, 0.7), 0.045)
		"blue", "ice":
			flash(parent, p, Color(0.6, 0.85, 1.0), 2.5, 4.0, 0.35)
			burst(parent, p, c, 0.9, 0.35)
			shards(parent, p - Vector3(0, 0.9, 0), 0.9, 5)
			ring(parent, p - Vector3(0, 0.95, 0), Color(0.8, 0.95, 1.0), 1.1, 0.45)
			for i in 8:
				spark(parent, p, Color(0.85, 0.95, 1.0), Vector3(randf_range(-1.8, 1.8), randf_range(-0.6, 0.8), randf_range(-1.8, 1.8)), 0.5, 0.04)
		"storm", "light":
			flash(parent, p, c, 3.0, 4.0, 0.25)
			burst(parent, p, c, 0.8, 0.3)
			for i in 4:
				bolt(parent, p, p + Vector3(randf_range(-1.6, 1.6), randf_range(-0.6, 0.9), randf_range(-1.6, 1.6)), c, 0.04, 0.22)
		"blast":
			flash(parent, p, Color(1.0, 0.6, 0.2), 6.0, 7.0, 0.5)
			meteor_impact(parent, p - Vector3(0, 0.6, 0), 2.2)
			burst(parent, p, Color(1.0, 0.9, 0.6), 0.8, 0.2)
			ring(parent, p, Color(1.0, 0.75, 0.4), 2.6, 0.3)
			for i in 14:
				var a := TAU * i / 14.0
				spark(parent, p, Color(1.0, randf_range(0.4, 0.8), 0.1), Vector3(cos(a) * 4.0, randf_range(1.0, 4.0), sin(a) * 4.0), randf_range(0.35, 0.6), 0.06)
		"wind":
			ring(parent, p, c, 1.4, 0.3)
			burst(parent, p, c, 0.6, 0.25)
		_:
			burst(parent, p, c, 0.6, 0.3)


class Proj:
	extends Node3D
	signal arrived
	var target: Node3D
	var to := Vector3.ZERO
	var speed := 30.0
	var kind := "arrow"
	var _acc := 0.0
	var _t := 0.0
	var trail := ""
	var bend := Vector3.ZERO
	var _base := Vector3.ZERO
	var _dist0 := 1.0
	var _lod := 2
	var _n := 0

	## Ribbon colour and width per arrow look ("" = no ribbon: a plain arrow).
	const RIBBON := {"gold": 0.11, "red": 0.12, "fire": 0.12, "blue": 0.11, "ice": 0.11, "storm": 0.1, "light": 0.1,
		"blast": 0.14, "silver": 0.05, "wind": 0.08, "phantom": 0.1}
	## Light carried by glowing arrows: [energy, range].
	const GLOW := {"gold": [1.6, 2.6], "red": [2.0, 3.0], "fire": [2.0, 3.0], "blue": [1.5, 2.6], "ice": [1.5, 2.6],
		"storm": [1.6, 2.6], "light": [1.6, 2.6], "blast": [2.4, 3.2]}

	func start(from: Vector3, t: Node3D, dest: Vector3, k: String, spd: float) -> void:
		global_position = from
		target = t
		to = dest
		kind = k
		speed = maxf(4.0, spd)
		trail = k.get_slice(":", 1) if k.contains(":") else ""
		_base = from
		_dist0 = maxf(from.distance_to(_dest()), 0.5)
		if k.begins_with("arrow"):
			var a := BowDraw.arrow_mesh(trail if trail != "" else "arrow")
			a.scale = Vector3.ONE * 1.6          # easier to see in flight
			add_child(a)
			_lod = SkillFx.detail(self, from)
			if _lod > 0 and RIBBON.has(trail):
				var rb := SkillFx.Ribbon.new()
				get_parent().add_child(rb)
				rb.setup(self, SkillFx.col(trail), float(RIBBON[trail]) * 0.75)
			if GLOW.has(trail) and SkillFx.light_ok(self, from):
				var g: Array = GLOW[trail]
				var l := SkillFx.make_light(SkillFx.col(trail), float(g[0]) * (1.4 if Gfx.level() >= Gfx.ULTRA else 1.0), float(g[1]))
				add_child(l)
		else:
			var c := SkillFx.col(k)
			var core := MeshInstance3D.new()
			core.mesh = SkillFx._sphere(0.22 if k != "fire" else 0.3)
			core.material_override = SkillFx.glow_mat(c, 4.0)
			core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(core)
			var halo := MeshInstance3D.new()
			halo.mesh = SkillFx._sphere(0.5)
			halo.material_override = SkillFx.glow_mat(Color(c, 0.35), 2.0)
			halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(halo)
		_aim()

	func _dest() -> Vector3:
		if is_instance_valid(target):
			return target.head_pos() - Vector3(0, 0.3, 0) if target.has_method("head_pos") else target.global_position
		return to

	func _aim() -> void:
		var d := _dest()
		if global_position.distance_to(d) > 0.01:
			look_at(d, Vector3.UP if absf((d - global_position).normalized().y) < 0.98 else Vector3.RIGHT)

	func _process(dt: float) -> void:
		_t += dt
		var d := _dest()
		var step := speed * dt
		if _base.distance_to(d) <= step or _t > 4.0:
			global_position = d
			arrived.emit()
			if kind.begins_with("arrow") and trail != "":
				SkillFx.arrow_impact(get_parent(), d, trail)
			elif not kind.begins_with("arrow"):
				SkillFx.burst(get_parent(), d, SkillFx.col(kind), 0.8, 0.3)
			queue_free()
			return
		_base = _base.move_toward(d, step)
		var prog := clampf(1.0 - _base.distance_to(d) / _dist0, 0.0, 1.0)
		var was := global_position
		global_position = _base + bend * sin(prog * PI)
		if bend != Vector3.ZERO:
			var ahead := global_position - was
			if ahead.length() > 0.001:
				look_at(global_position + ahead, Vector3.UP if absf(ahead.normalized().y) < 0.98 else Vector3.RIGHT)
		else:
			_aim()
		_acc += dt
		if kind.begins_with("arrow"):
			if trail != "" and _acc > (0.03 if _lod == 2 else 0.06) and _lod > 0:
				_acc = 0.0
				_arrow_bits()
		elif _acc > 0.03:
			_acc = 0.0
			SkillFx.puff(get_parent(), global_position, SkillFx.col(kind), 0.16 if kind != "fire" else 0.22)

	## What a coloured arrow sheds in flight, by its look.
	func _arrow_bits() -> void:
		_n += 1
		var w := get_parent()
		var p := global_position
		var c := SkillFx.col(trail)
		match trail:
			"gold":
				SkillFx.puff(w, p, c, 0.1)
				SkillFx.spark(w, p, Color(1.0, 0.95, 0.6), Vector3(randf_range(-0.6, 0.6), randf_range(-0.2, 0.6), randf_range(-0.6, 0.6)), 0.35, 0.03)
			"red", "fire":
				SkillFx.puff(w, p, Color(1.0, 0.4, 0.08), 0.15)
				SkillFx.spark(w, p, Color(1.0, randf_range(0.3, 0.7), 0.05), Vector3(randf_range(-0.4, 0.4), randf_range(0.6, 1.4), randf_range(-0.4, 0.4)), 0.5, 0.035)
			"blue", "ice":
				SkillFx.puff(w, p, Color(0.75, 0.92, 1.0), 0.12)
				if _n % 2 == 0:
					SkillFx.spark(w, p, Color(0.9, 0.97, 1.0), Vector3(randf_range(-0.3, 0.3), randf_range(-1.0, -0.4), randf_range(-0.3, 0.3)), 0.5, 0.03)
			"storm", "light":
				SkillFx.puff(w, p, c, 0.09)
				if _n % 4 == 0:
					SkillFx.bolt(w, p, p + Vector3(randf_range(-0.5, 0.5), randf_range(-0.4, 0.4), randf_range(-0.5, 0.5)), c, 0.02, 0.1)
			"blast":
				SkillFx.puff(w, p, Color(1.0, 0.55, 0.12), 0.16)
				SkillFx.spark(w, p, Color(1.0, 0.8, 0.3), Vector3(randf_range(-0.8, 0.8), randf_range(-0.3, 0.8), randf_range(-0.8, 0.8)), 0.3, 0.04)
			_:
				SkillFx.puff(w, p, c, 0.11)


## The meteor: falls from the sky onto `p` over `fall` seconds. Awaitable.
static func meteor_fall(parent: Node, p: Vector3, fall: float) -> void:
	var rock := Node3D.new()
	parent.add_child(rock)
	var start := p + Vector3(9, 32, 7)
	rock.global_position = start
	var core := MeshInstance3D.new()
	core.mesh = _sphere(0.9)
	var rm := StandardMaterial3D.new()
	rm.albedo_color = Color(0.25, 0.08, 0.03)
	rm.emission_enabled = true
	rm.emission = Color(1.0, 0.35, 0.05)
	rm.emission_energy_multiplier = 3.0
	rm.roughness = 0.9
	core.material_override = rm
	rock.add_child(core)
	var halo := MeshInstance3D.new()
	halo.mesh = _sphere(1.6)
	halo.material_override = glow_mat(Color(1.0, 0.45, 0.1, 0.45), 2.5)
	rock.add_child(halo)
	var steps := 18
	for i in steps:
		var t := float(i + 1) / steps
		rock.global_position = start.lerp(p + Vector3(0, 0.6, 0), t * t)
		puff(parent, rock.global_position, Color(1.0, 0.45, 0.1), 0.9)
		puff(parent, rock.global_position + Vector3(randf_range(-0.5, 0.5), 0.4, randf_range(-0.5, 0.5)), Color(1.0, 0.75, 0.3), 0.5)
		await parent.get_tree().create_timer(fall / steps).timeout
	rock.queue_free()


## Impact of the meteor: fireball, two shock rings, flying embers.
static func meteor_impact(parent: Node, p: Vector3, radius: float) -> void:
	burst(parent, p + Vector3(0, 0.5, 0), Color(1.0, 0.5, 0.1), radius, 0.6)
	burst(parent, p + Vector3(0, 0.8, 0), Color(1.0, 0.85, 0.4), radius * 0.55, 0.4)
	ring(parent, p, Color(1.0, 0.55, 0.15), radius * 1.1, 0.55)
	ring(parent, p, Color(1.0, 0.3, 0.05), radius * 0.7, 0.8)
	for i in 14:
		var a := TAU * i / 14.0
		var e := _mesh(parent, _sphere(0.12), glow_mat(Color(1.0, 0.6, 0.2), 3.0), p + Vector3(0, 0.5, 0))
		var dest := p + Vector3(cos(a) * radius * randf_range(0.6, 1.1), randf_range(1.0, 3.5), sin(a) * radius * randf_range(0.6, 1.1))
		var tw := e.create_tween()
		tw.tween_property(e, "global_position", dest, 0.5).set_ease(Tween.EASE_OUT)
		tw.tween_property(e, "scale", Vector3.ONE * 0.1, 0.3)
		tw.tween_callback(e.queue_free)


## Rune circle / nova visuals around `p`.
static func nova(parent: Node, p: Vector3, el: String, radius: float) -> void:
	var c := col(el)
	ring(parent, p, c, radius, 0.5)
	ring(parent, p, Color(c, 0.6), radius * 0.6, 0.35)
	burst(parent, p + Vector3(0, 0.4, 0), c, radius * 0.7, 0.4)
	if el == "ice":
		shards(parent, p, radius, 14)


# ------------------------------------------------------------------ status marks on a monster
## Keep the status visuals on `who` (a Node3D with head_pos) in line with `fx`.
static func sync_status(who: Node3D, fx: StatusEffects, height: float) -> void:
	for t in ["burn", "bleed", "slow", "freeze", "stun"]:
		var want := fx.has(t)
		var n: Node3D = who.get_node_or_null("fx_" + t)
		if want and not n:
			n = _status_node(t, height)
			n.name = "fx_" + t
			who.add_child(n)
		elif not want and n:
			n.queue_free()


static func _status_node(t: String, h: float) -> Node3D:
	var root := Node3D.new()
	match t:
		"burn", "bleed":
			var p := CPUParticles3D.new()
			p.amount = 18 if t == "burn" else 10
			p.lifetime = 0.7
			p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
			p.emission_sphere_radius = 0.35
			p.direction = Vector3.UP if t == "burn" else Vector3.DOWN
			p.spread = 25.0
			p.gravity = Vector3(0, 2.5, 0) if t == "burn" else Vector3(0, -6, 0)
			p.initial_velocity_min = 0.6
			p.initial_velocity_max = 1.4
			p.scale_amount_min = 0.6
			p.scale_amount_max = 1.2
			var q := QuadMesh.new()
			q.size = Vector2(0.22, 0.22) if t == "burn" else Vector2(0.08, 0.12)
			q.material = particle_mat()
			p.mesh = q
			var g := Gradient.new()
			if t == "burn":
				g.set_color(0, Color(1.0, 0.75, 0.3, 0.95))
				g.add_point(0.45, Color(1.0, 0.35, 0.05, 0.7))
				g.set_color(g.get_point_count() - 1, Color(0.4, 0.05, 0.0, 0.0))
			else:
				g.set_color(0, Color(0.8, 0.05, 0.05, 0.9))
				g.set_color(g.get_point_count() - 1, Color(0.4, 0.0, 0.0, 0.0))
			p.color_ramp = g
			p.position.y = h * 0.55
			root.add_child(p)
		"freeze":
			var bx := BoxMesh.new()
			bx.size = Vector3(1.2, h * 1.05, 1.2)
			var m := StandardMaterial3D.new()
			m.albedo_color = Color(0.7, 0.9, 1.0, 0.45)
			m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
			m.roughness = 0.05
			m.metallic_specular = 1.0
			m.emission_enabled = true
			m.emission = Color(0.25, 0.5, 0.8)
			m.emission_energy_multiplier = 0.6
			var mi := MeshInstance3D.new()
			mi.mesh = bx
			mi.material_override = m
			mi.position.y = h * 0.5
			mi.rotation.y = 0.4
			root.add_child(mi)
		"stun":
			var spin := Node3D.new()
			spin.position.y = h + 0.15
			spin.set_script(_spin())
			for i in 3:
				var s := MeshInstance3D.new()
				var pm := PrismMesh.new()
				pm.size = Vector3(0.16, 0.16, 0.05)
				s.mesh = pm
				s.material_override = glow_mat(Color(1.0, 0.9, 0.3), 3.0)
				var a := TAU * i / 3.0
				s.position = Vector3(cos(a) * 0.4, 0, sin(a) * 0.4)
				spin.add_child(s)
			root.add_child(spin)
		"slow":
			var t2 := TorusMesh.new()
			t2.inner_radius = 0.6
			t2.outer_radius = 0.75
			var mi := MeshInstance3D.new()
			mi.mesh = t2
			mi.material_override = glow_mat(Color(0.4, 0.75, 1.0, 0.7), 2.0)
			mi.scale = Vector3(1, 0.2, 1)
			mi.position.y = 0.1
			root.add_child(mi)
	return root


static var _spin_script: GDScript


static func _spin() -> GDScript:
	if not _spin_script:
		_spin_script = GDScript.new()
		_spin_script.source_code = "extends Node3D\nfunc _process(dt):\n\trotation.y += dt * 4.0\n"
		_spin_script.reload()
	return _spin_script


## Elemental glow in the weapon hand while an infusion (Ember Brand, Rime
## Edge, Static Edge) is active: a small, bright, pulsing orb at the grip
## with a white-hot core, a coloured halo, a few sparks and a little light.
## `hand` is the BoneAttachment3D holding the weapon. Returns the orb node.
static func weapon_aura(hand: Node3D, el: String) -> Node3D:
	var root := Node3D.new()
	root.name = "InfusionAura"
	hand.add_child(root)
	# sit on the grip: the held weapon's origin is where the hand closes
	for ch in hand.get_children():
		if ch != root and ch is Node3D:
			root.position = (ch as Node3D).position
			break
	var tint: Color = {"fire": Color(1.0, 0.5, 0.1), "ice": Color(0.35, 0.75, 1.0), "light": Color(0.6, 0.45, 1.0)}.get(el, Color(1.0, 0.5, 0.1))
	# white-hot core
	var core := MeshInstance3D.new()
	core.mesh = _sphere(0.045)
	core.material_override = glow_mat(tint.lerp(Color.WHITE, 0.75), 3.0)
	core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(core)
	# halo and wide flare: soft round billboards
	var layers := [[0.34, 0.95], [0.75, 0.38]]
	for L in layers:
		var q := QuadMesh.new()
		q.size = Vector2(L[0], L[0])
		var m := particle_mat(BaseMaterial3D.BILLBOARD_ENABLED)
		m.vertex_color_use_as_albedo = false
		m.albedo_color = Color(tint.lerp(Color.WHITE, 0.25), L[1])
		q.material = m
		var mi := MeshInstance3D.new()
		mi.mesh = q
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
		# slow pulse
		var tw := mi.create_tween().set_loops()
		var a: float = 0.85 if L[0] < 0.5 else 0.9
		tw.tween_property(mi, "scale", Vector3.ONE * 1.15, 0.45 + L[0] * 0.3).set_trans(Tween.TRANS_SINE)
		tw.tween_property(mi, "scale", Vector3.ONE * a, 0.45 + L[0] * 0.3).set_trans(Tween.TRANS_SINE)
	# a few sparks around the hand
	var p := CPUParticles3D.new()
	p.amount = 14
	p.lifetime = 0.45 if el != "light" else 0.2
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
	p.emission_sphere_radius = 0.07
	p.direction = Vector3.UP
	p.spread = 180.0
	p.gravity = Vector3(0, 1.5, 0) if el == "fire" else (Vector3(0, -0.6, 0) if el == "ice" else Vector3.ZERO)
	p.initial_velocity_min = 0.15 if el != "light" else 0.8
	p.initial_velocity_max = 0.5 if el != "light" else 1.8
	var sq := QuadMesh.new()
	sq.size = Vector2(0.05, 0.05)
	sq.material = particle_mat()
	p.mesh = sq
	var g := Gradient.new()
	g.set_color(0, Color(tint.lerp(Color.WHITE, 0.5), 1.0))
	g.set_color(g.get_point_count() - 1, Color(tint, 0.0))
	p.color_ramp = g
	root.add_child(p)
	var light := OmniLight3D.new()
	light.light_color = tint
	light.light_energy = 1.4
	light.omni_range = 1.8
	light.shadow_enabled = false
	root.add_child(light)
	return root


# ------------------------------------------------------------------ buff opening
static var _rune_tex: ImageTexture

## A procedural rune circle: two rings, a band of rune ticks and a hexagram.
static func rune_tex() -> ImageTexture:
	if _rune_tex:
		return _rune_tex
	var n := 256
	var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
	var tri := func(x: float, y: float, rot: float) -> float:
		# distance to the edges of an equilateral triangle of circumradius 0.62
		var d := 1e9
		for i in 3:
			var a := rot + TAU * i / 3.0
			var b := rot + TAU * (i + 1) / 3.0
			var p1 := Vector2(cos(a), sin(a)) * 0.62
			var p2 := Vector2(cos(b), sin(b)) * 0.62
			var q := Vector2(x, y)
			var t := clampf((q - p1).dot(p2 - p1) / (p2 - p1).length_squared(), 0.0, 1.0)
			d = minf(d, q.distance_to(p1 + (p2 - p1) * t))
		return d
	for py in n:
		for px in n:
			var x := (px + 0.5) / n * 2.0 - 1.0
			var y := (py + 0.5) / n * 2.0 - 1.0
			var r := sqrt(x * x + y * y)
			var ang := atan2(y, x)
			var a := 0.0
			a = maxf(a, 1.0 - absf(r - 0.95) / 0.025)
			a = maxf(a, 1.0 - absf(r - 0.70) / 0.015)
			if r > 0.75 and r < 0.89:
				var seg := floori((ang + PI) / TAU * 36.0)
				var f := fposmod((ang + PI) / TAU * 36.0, 1.0)
				var h := (seg * 7919) % 5
				var top := 0.77 + 0.03 * h
				if f > 0.2 and f < 0.8 and r < top + 0.05:
					a = maxf(a, 0.75)
				if h == 2 and absf(f - 0.5) < 0.08:
					a = maxf(a, 0.9)
			if r < 0.66:
				var d := minf(tri.call(x, y, -PI / 2.0), tri.call(x, y, PI / 2.0))
				a = maxf(a, 1.0 - d / 0.018)
				a = maxf(a, 1.0 - absf(r - 0.2) / 0.015)
			img.set_pixel(px, py, Color(1, 1, 1, clampf(a, 0.0, 1.0)))
	_rune_tex = ImageTexture.create_from_image(img)
	return _rune_tex


static func _add_mat(tex: Texture2D, c: Color, energy := 2.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_texture = tex
	m.albedo_color = Color(c.r * energy, c.g * energy, c.b * energy, 1.0)
	return m


## Buff opening, part 1 (while the caster raises their hands): a rune
## circle unfolds and spins under the caster's feet and motes of the
## element's colour are drawn into their body. Follows `who`.
static func buff_charge(who: Node3D, c: Color, dur: float) -> void:
	var root := Node3D.new()
	root.name = "BuffCharge"
	who.add_child(root)
	# rune circle
	var q := QuadMesh.new()
	q.size = Vector2(3.2, 3.2)
	q.orientation = PlaneMesh.FACE_Y
	var mat := _add_mat(rune_tex(), c.darkened(0.1), 1.25)
	var circle := MeshInstance3D.new()
	circle.mesh = q
	circle.material_override = mat
	circle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	circle.position.y = 0.08
	circle.scale = Vector3.ONE * 0.1
	root.add_child(circle)
	var tw := circle.create_tween().set_parallel()
	tw.tween_property(circle, "scale", Vector3.ONE, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(circle, "rotation:y", PI * 1.5, dur + 0.7)
	tw.chain().tween_property(mat, "albedo_color:a", 0.0, 0.45)
	# converging motes
	var p := CPUParticles3D.new()
	p.amount = 48
	p.lifetime = 0.55
	p.local_coords = true
	p.position.y = 1.0
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE_SURFACE
	p.emission_sphere_radius = 1.5
	p.gravity = Vector3.ZERO
	p.radial_accel_min = -9.0
	p.radial_accel_max = -6.0
	p.initial_velocity_min = 0.0
	p.initial_velocity_max = 0.2
	var sq := QuadMesh.new()
	sq.size = Vector2(0.09, 0.09)
	sq.material = particle_mat()
	p.mesh = sq
	var g := Gradient.new()
	g.set_color(0, Color(c, 0.0))
	g.add_point(0.4, Color(c, 1.0))
	g.set_color(g.get_point_count() - 1, Color(c.lerp(Color.WHITE, 0.4), 1.0))
	p.color_ramp = g
	root.add_child(p)
	# a glow building up in the chest
	var orb := MeshInstance3D.new()
	var oq := QuadMesh.new()
	oq.size = Vector2(1.0, 1.0)
	var om := particle_mat(BaseMaterial3D.BILLBOARD_ENABLED)
	om.vertex_color_use_as_albedo = false
	om.albedo_color = Color(c.lerp(Color.WHITE, 0.3), 0.9)
	oq.material = om
	orb.mesh = oq
	orb.position.y = 1.15
	orb.scale = Vector3.ONE * 0.05
	root.add_child(orb)
	var tw2 := orb.create_tween()
	tw2.tween_property(orb, "scale", Vector3.ONE * 1.1, dur).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	root.get_tree().create_timer(dur).timeout.connect(func() -> void:
		if is_instance_valid(p):
			p.emitting = false
		if is_instance_valid(orb):
			orb.queue_free())
	root.get_tree().create_timer(dur + 1.3).timeout.connect(func() -> void:
		if is_instance_valid(root):
			root.queue_free())


## Buff opening, part 2 (the moment the buff takes hold): a flash, a pillar
## of light that bursts up and narrows away, a spiral of sparks climbing
## around the caster and a shock ring on the ground.
static func buff_release(who: Node3D, c: Color) -> void:
	var root := Node3D.new()
	root.name = "BuffRelease"
	who.add_child(root)
	# pillar of light
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.55
	cyl.bottom_radius = 0.75
	cyl.height = 4.0
	cyl.radial_segments = 24
	cyl.cap_top = false
	cyl.cap_bottom = false
	var pm := _fade_mat(Color(c, 0.4), 1.6)
	var pillar := MeshInstance3D.new()
	pillar.mesh = cyl
	pillar.material_override = pm
	pillar.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pillar.position.y = 2.0
	pillar.scale = Vector3(1.0, 0.05, 1.0)
	root.add_child(pillar)
	var tw := pillar.create_tween()
	tw.tween_property(pillar, "scale", Vector3(1.0, 1.0, 1.0), 0.14).set_ease(Tween.EASE_OUT)
	tw.set_parallel()
	tw.chain().tween_property(pillar, "scale", Vector3(0.05, 1.3, 0.05), 0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(pm, "albedo_color:a", 0.0, 0.55)
	# flash
	var fq := QuadMesh.new()
	fq.size = Vector2(1, 1)
	var fm := particle_mat(BaseMaterial3D.BILLBOARD_ENABLED)
	fm.vertex_color_use_as_albedo = false
	fm.albedo_color = Color(c.lerp(Color.WHITE, 0.2), 0.8)
	fq.material = fm
	var flash := MeshInstance3D.new()
	flash.mesh = fq
	flash.position.y = 1.15
	flash.scale = Vector3.ONE * 0.6
	root.add_child(flash)
	var tf := flash.create_tween().set_parallel()
	tf.tween_property(flash, "scale", Vector3.ONE * 3.6, 0.35).set_ease(Tween.EASE_OUT)
	tf.tween_property(fm, "albedo_color:a", 0.0, 0.35)
	# climbing spiral of sparks
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 0.55
	p.amount = 70
	p.lifetime = 1.0
	p.local_coords = true
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_radius = 0.85
	p.emission_ring_inner_radius = 0.6
	p.emission_ring_height = 0.1
	p.direction = Vector3.UP
	p.spread = 8.0
	p.gravity = Vector3.ZERO
	p.initial_velocity_min = 2.2
	p.initial_velocity_max = 3.6
	p.tangential_accel_min = 9.0
	p.tangential_accel_max = 12.0
	p.radial_accel_min = -1.5
	p.radial_accel_max = -0.5
	p.damping_min = 0.5
	p.damping_max = 1.0
	var sq := QuadMesh.new()
	sq.size = Vector2(0.11, 0.11)
	sq.material = particle_mat()
	p.mesh = sq
	var g := Gradient.new()
	g.set_color(0, Color(Color.WHITE, 1.0))
	g.add_point(0.3, Color(c.lerp(Color.WHITE, 0.3), 1.0))
	g.set_color(g.get_point_count() - 1, Color(c, 0.0))
	p.color_ramp = g
	p.emitting = true
	root.add_child(p)
	var light := OmniLight3D.new()
	light.light_color = c
	light.light_energy = 3.0
	light.omni_range = 5.0
	light.position.y = 1.2
	root.add_child(light)
	light.create_tween().tween_property(light, "light_energy", 0.0, 0.8)
	ring(who.get_parent(), who.global_position, c, 2.6, 0.55)
	root.get_tree().create_timer(1.5).timeout.connect(func() -> void:
		if is_instance_valid(root):
			root.queue_free())
