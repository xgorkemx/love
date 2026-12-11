class_name Vfx
## The effect library: reusable GPU particle effects, one look per element
## (fire, ice, lightning, dark, holy, physical, bow), in four forms:
##
##   burst     one explosion of particles around a point (a hit, a blast)
##   eruption  particles rising out of a patch of ground for a while
##   aura      a ring of particles circling up around someone (buff, heal, teleport)
##   trail     particles left behind something that flies
##
## SkillFx calls these from its own effects, so every skill gets them; they
## are pure visuals and never touch damage or timing.
##
## Cost is bounded three ways. Emitters are pooled: an effect that ends hides
## its GPUParticles3D and the next one of the same kind reuses it. No more
## than MAX_LIVE emitters run at once (further effects are skipped). And the
## distance to the camera (SkillFx.detail) and the graphics level decide how
## much is shown: nothing far away or on a server, half the particles and
## only the main layer at middle distance or on the Low level. Lights go
## through SkillFx.flash, so they stay inside the light budget.

const ELEMENTS := ["fire", "ice", "light", "dark", "holy", "phys", "bow"]
const KINDS := ["burst", "eruption", "aura", "trail"]
const MAX_LIVE := 36              # emitters running at the same time
const POOL_PER_KEY := 4           # idle emitters kept per element / form / layer
const SHADER := "res://scripts/vfx/vfx_particle.gdshader"

## The game's damage elements (SkillData) and the look each one uses.
const LOOK_OF := {"phys": "phys", "blood": "phys", "arcane": "dark", "fire": "fire", "ice": "ice", "light": "light"}

## One entry per element: the colour of its light and its particle layers
## (the first is the main one, the second is only shown close by).
##   shape  the picture, drawn by the shader: 0 flame, 1 crystal, 2 spark,
##          3 wisp, 4 star, 5 chip, 6 needle
##   ramp   colour over the particle's life      grow   size at birth, middle, end
##   grav   m/s², up is positive                 speed  m/s
##   size   metres                               life   seconds
##   turb   turbulence                           spin   turns per second
##   align  stretched along the flight           n      particles of a burst of radius 1
##   mix    alpha blended instead of added (smoke)
const PRESETS := {
	"fire": {"light": Color(1.0, 0.55, 0.18), "layers": [
		{"shape": 0, "ramp": [Color(1.0, 0.95, 0.65), Color(1.0, 0.52, 0.12), Color(0.75, 0.12, 0.02, 0.0)],
			"grow": [0.5, 1.0, 0.25], "grav": 3.2, "speed": 3.0, "size": 0.62, "life": 0.7, "turb": 0.5, "spin": 0.2, "n": 26},
		{"shape": 2, "ramp": [Color(1.0, 0.9, 0.5), Color(1.0, 0.45, 0.1), Color(0.6, 0.1, 0.0, 0.0)],
			"grow": [1.0, 0.7, 0.1], "grav": -4.0, "speed": 6.5, "size": 0.26, "life": 0.55, "align": true, "n": 14}]},
	"ice": {"light": Color(0.55, 0.85, 1.0), "layers": [
		{"shape": 1, "ramp": [Color(0.95, 1.0, 1.0), Color(0.55, 0.85, 1.0), Color(0.25, 0.5, 1.0, 0.0)],
			"grow": [0.3, 1.0, 0.6], "grav": -6.0, "speed": 4.5, "size": 0.3, "life": 0.8, "spin": 0.6, "n": 24},
		{"shape": 3, "ramp": [Color(0.8, 0.95, 1.0, 0.5), Color(0.6, 0.85, 1.0, 0.3), Color(0.5, 0.75, 1.0, 0.0)],
			"grow": [0.5, 1.0, 1.4], "grav": 0.4, "speed": 1.6, "size": 1.1, "life": 1.0, "turb": 0.3, "spin": 0.05, "n": 10}]},
	"light": {"light": Color(0.75, 0.85, 1.0), "layers": [
		{"shape": 2, "ramp": [Color(1.0, 1.0, 1.0), Color(0.75, 0.82, 1.0), Color(0.45, 0.4, 1.0, 0.0)],
			"grow": [1.0, 0.8, 0.2], "grav": 0.0, "speed": 9.0, "size": 0.42, "life": 0.28, "align": true, "n": 22},
		{"shape": 4, "ramp": [Color(1.0, 1.0, 1.0), Color(0.8, 0.85, 1.0), Color(0.5, 0.5, 1.0, 0.0)],
			"grow": [0.4, 1.0, 0.0], "grav": 0.0, "speed": 2.5, "size": 0.32, "life": 0.4, "n": 10}]},
	"dark": {"light": Color(0.75, 0.3, 1.0), "layers": [
		{"shape": 3, "mix": true, "ramp": [Color(0.55, 0.2, 0.75, 0.75), Color(0.2, 0.05, 0.32, 0.6), Color(0.05, 0.0, 0.1, 0.0)],
			"grow": [0.4, 1.0, 1.5], "grav": 0.8, "speed": 2.2, "size": 0.95, "life": 1.0, "turb": 0.6, "spin": 0.08, "n": 16},
		{"shape": 4, "ramp": [Color(1.0, 0.75, 1.0), Color(0.85, 0.35, 1.0), Color(0.4, 0.1, 0.8, 0.0)],
			"grow": [0.3, 1.0, 0.0], "grav": 1.0, "speed": 3.5, "size": 0.26, "life": 0.7, "n": 14}]},
	"holy": {"light": Color(1.0, 0.9, 0.6), "layers": [
		{"shape": 4, "ramp": [Color(1.0, 1.0, 0.9), Color(1.0, 0.88, 0.5), Color(1.0, 0.7, 0.2, 0.0)],
			"grow": [0.2, 1.0, 0.0], "grav": 1.4, "speed": 2.4, "size": 0.34, "life": 0.9, "n": 22},
		{"shape": 3, "ramp": [Color(1.0, 0.95, 0.7, 0.45), Color(1.0, 0.85, 0.45, 0.25), Color(1.0, 0.8, 0.3, 0.0)],
			"grow": [0.5, 1.0, 1.3], "grav": 1.0, "speed": 1.2, "size": 0.9, "life": 1.0, "turb": 0.2, "spin": 0.05, "n": 8}]},
	"phys": {"light": Color(1.0, 0.92, 0.75), "layers": [
		{"shape": 6, "ramp": [Color(1.0, 1.0, 0.95), Color(1.0, 0.9, 0.7), Color(1.0, 0.8, 0.5, 0.0)],
			"grow": [1.0, 0.8, 0.3], "grav": -2.0, "speed": 8.0, "size": 0.5, "life": 0.22, "align": true, "n": 12},
		{"shape": 5, "ramp": [Color(0.9, 0.85, 0.75, 0.9), Color(0.7, 0.62, 0.5, 0.8), Color(0.5, 0.42, 0.32, 0.0)],
			"grow": [1.0, 0.9, 0.5], "mix": true, "grav": -9.8, "speed": 4.5, "size": 0.11, "life": 0.6, "spin": 1.5, "n": 12}]},
	"bow": {"light": Color(0.85, 0.92, 1.0), "layers": [
		{"shape": 6, "ramp": [Color(1.0, 1.0, 1.0), Color(0.85, 0.92, 1.0), Color(0.6, 0.75, 1.0, 0.0)],
			"grow": [1.0, 0.7, 0.2], "grav": -3.0, "speed": 6.0, "size": 0.42, "life": 0.3, "align": true, "n": 12},
		{"shape": 4, "ramp": [Color(1.0, 1.0, 1.0), Color(0.9, 0.95, 1.0), Color(0.7, 0.8, 1.0, 0.0)],
			"grow": [0.3, 1.0, 0.0], "grav": -0.6, "speed": 1.6, "size": 0.2, "life": 0.55, "n": 8}]},
}

static var made := 0              # emitters created
static var reused := 0            # effects served from the pool
static var skipped := 0           # effects dropped by the MAX_LIVE budget
static var _idle := {}            # key -> [GPUParticles3D]
static var _active: Array = []    # emitters in use
static var _quads := {}           # "shape/mix" -> QuadMesh with its shader material
static var _bases := {}           # key -> ParticleProcessMaterial every emitter of the key copies
static var _mix_shader: Shader


## The look (an ELEMENTS entry) of damage element or look `el`.
static func of(el: String) -> String:
	if PRESETS.has(el):
		return el
	return String(LOOK_OF.get(el, "phys"))


static func light_colour(el: String) -> Color:
	return PRESETS[of(el)].light


## Emitters running now.
static func live() -> int:
	_active = _active.filter(func(e): return is_instance_valid(e) and e.is_inside_tree())
	return _active.size()


## Idle emitters waiting in the pool.
static func pooled() -> int:
	var n := 0
	for k in _idle:
		_idle[k] = (_idle[k] as Array).filter(func(e): return is_instance_valid(e) and e.is_inside_tree())
		n += (_idle[k] as Array).size()
	return n


# ------------------------------------------------------------------ the four forms
## An explosion of particles around `p`, about `radius` metres wide.
## `tint` colours it (white = the element's own colours); `light` adds a
## short flash when the light budget allows.
static func burst(parent: Node, p: Vector3, el: String, radius := 1.0, tint := Color.WHITE, light := false) -> int:
	var lod := _lod(parent, p)
	if lod <= 0.0:
		return 0
	var look := of(el)
	var k := clampf(radius, 0.4, 3.5)
	var n := 0
	for i in _layer_count(look, lod):
		var layer: Dictionary = PRESETS[look].layers[i]
		var e := _take(parent, look, "burst", i)
		if e == null:
			break
		var pm: ParticleProcessMaterial = e.process_material
		var sp := float(layer.speed) * (0.55 + 0.45 * k)
		pm.color = tint
		pm.emission_sphere_radius = 0.12 * k
		pm.initial_velocity_min = sp * 0.4
		pm.initial_velocity_max = sp
		pm.damping_min = sp * 0.5
		pm.damping_max = sp * 0.9
		pm.scale_min = float(layer.size) * 0.55 * (0.75 + 0.25 * k)
		pm.scale_max = float(layer.size) * (0.75 + 0.25 * k)
		e.amount = maxi(4, roundi(float(layer.n) * (0.5 + 0.5 * k) * lod))
		e.one_shot = true
		e.explosiveness = 0.92
		e.global_position = p
		e.restart()
		e.emitting = true
		_later(parent, float(layer.life) + 0.2, _give.bind(e))
		n += 1
	if light and n > 0:
		SkillFx.flash(parent, p, _tinted(PRESETS[look].light, tint), 2.6, 3.0 + k, 0.3)
	return n


## Particles rising out of the ground inside `radius` around `p` for `dur` seconds.
static func eruption(parent: Node, p: Vector3, el: String, radius := 1.5, dur := 0.8, tint := Color.WHITE) -> int:
	return _ring_form(parent, p, el, "eruption", radius, dur, tint)


## A ring of particles circling up around `p` (someone's feet) for `dur` seconds.
static func aura(parent: Node, p: Vector3, el: String, radius := 0.8, dur := 1.0, tint := Color.WHITE) -> int:
	return _ring_form(parent, p, el, "aura", radius, dur, tint)


static func _ring_form(parent: Node, p: Vector3, el: String, kind: String, radius: float, dur: float, tint: Color) -> int:
	var lod := _lod(parent, p)
	if lod <= 0.0:
		return 0
	var look := of(el)
	var k := clampf(radius, 0.4, 8.0)
	var n := 0
	for i in _layer_count(look, lod):
		var layer: Dictionary = PRESETS[look].layers[i]
		var e := _take(parent, look, kind, i)
		if e == null:
			break
		var pm: ParticleProcessMaterial = e.process_material
		pm.color = tint
		pm.emission_ring_radius = k
		pm.emission_ring_inner_radius = k * 0.82 if kind == "aura" else 0.0
		pm.scale_min = float(layer.size) * 0.55
		pm.scale_max = float(layer.size)
		# particles alive at once: thicker for a wide patch, never a flood
		var per := float(layer.n) * (0.7 if kind == "aura" else 0.9) * clampf(k, 0.8, 3.0)
		e.amount = maxi(4, roundi(per * lod))
		e.one_shot = false
		e.explosiveness = 0.0
		e.global_position = p + Vector3(0, 0.08, 0)
		e.restart()
		e.emitting = true
		_later(parent, maxf(0.1, dur), _stop.bind(e, float(layer.life) + 0.2, parent))
		n += 1
	return n


## Particles left behind `src` while it moves; they end by themselves when
## `src` leaves the scene.
static func trail(src: Node3D, el: String, tint := Color.WHITE, size := 1.0) -> int:
	if not is_instance_valid(src) or not src.is_inside_tree():
		return 0
	var parent := src.get_parent()
	var lod := _lod(parent, src.global_position)
	if lod <= 0.0:
		return 0
	var look := of(el)
	var n := 0
	for i in _layer_count(look, lod):
		var layer: Dictionary = PRESETS[look].layers[i]
		var e := _take(parent, look, "trail", i)
		if e == null:
			break
		var pm: ParticleProcessMaterial = e.process_material
		pm.color = tint
		pm.scale_min = float(layer.size) * 0.4 * size
		pm.scale_max = float(layer.size) * 0.7 * size
		e.amount = maxi(4, roundi(float(layer.n) * 0.8 * lod))
		e.one_shot = false
		e.explosiveness = 0.0
		e.global_position = src.global_position
		e.restart()
		e.emitting = true
		var f := Follow.new()
		f.src = src
		f.life = float(layer.life) + 0.2
		e.add_child(f)
		n += 1
	return n


## Moves a trail emitter with what it follows, and ends it afterwards.
class Follow:
	extends Node
	var src: Node3D
	var life := 0.5

	func _process(_dt: float) -> void:
		var e := get_parent() as GPUParticles3D
		if is_instance_valid(src) and src.is_inside_tree():
			e.global_position = src.global_position
			return
		set_process(false)
		Vfx._stop(e, life, e.get_parent())
		queue_free()


# ------------------------------------------------------------------ budget, pool
## How much of an effect at `p` is shown: 0 nothing, 0.5 reduced, 1 all.
static func _lod(where: Node, p: Vector3) -> float:
	if where == null or not where.is_inside_tree():
		return 0.0
	var d := SkillFx.detail(where, p)
	if d == 0:
		return 0.0
	if d == 1 or Gfx.level() == 0:
		return 0.5
	return 1.0


static func _layer_count(look: String, lod: float) -> int:
	return (PRESETS[look].layers as Array).size() if lod >= 1.0 else 1


static func _tinted(c: Color, tint: Color) -> Color:
	return Color(c.r * tint.r, c.g * tint.g, c.b * tint.b)


static func _later(where: Node, t: float, what: Callable) -> void:
	where.get_tree().create_timer(t).timeout.connect(what)


## (untyped: the emitter or its scene may be gone by the time a timer calls this)
static func _stop(e, life: float, where) -> void:
	if not is_instance_valid(e):
		_active.erase(e)
		return
	e.emitting = false
	if is_instance_valid(where) and where.is_inside_tree():
		_later(where, life, _give.bind(e))
	else:
		_give(e)


static func _take(parent: Node, look: String, kind: String, layer_i: int) -> GPUParticles3D:
	if live() >= MAX_LIVE:
		skipped += 1
		return null
	var key := "%s/%s/%d" % [look, kind, layer_i]
	var idle: Array = _idle.get(key, [])
	var e: GPUParticles3D = null
	while not idle.is_empty() and e == null:
		var q = idle.pop_back()
		if is_instance_valid(q) and q.is_inside_tree():
			e = q
	if e == null:
		e = _make(key, PRESETS[look].layers[layer_i], kind)
		parent.add_child(e)
		made += 1
	else:
		reused += 1
		if e.get_parent() != parent:
			e.reparent(parent, false)
	_idle[key] = idle
	e.visible = true
	_active.append(e)
	return e


static func _give(e) -> void:
	_active.erase(e)
	if not is_instance_valid(e):
		return
	e.emitting = false
	e.visible = false
	var key := String(e.get_meta("vfx_key", ""))
	var idle: Array = _idle.get(key, [])
	if e.is_inside_tree() and idle.size() < POOL_PER_KEY:
		idle.append(e)
		_idle[key] = idle
	else:
		e.queue_free()


# ------------------------------------------------------------------ building
static func _make(key: String, layer: Dictionary, kind: String) -> GPUParticles3D:
	var e := GPUParticles3D.new()
	e.set_meta("vfx_key", key)
	if not _bases.has(key):
		_bases[key] = _process_mat(layer, kind)
	e.process_material = (_bases[key] as ParticleProcessMaterial).duplicate()
	e.draw_pass_1 = _quad(layer)
	e.lifetime = float(layer.life)
	e.local_coords = false
	e.emitting = false
	e.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	e.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY if layer.get("align", false) else GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD
	e.visibility_aabb = AABB(Vector3(-14, -4, -14), Vector3(28, 20, 28))
	return e


static func _process_mat(layer: Dictionary, kind: String) -> ParticleProcessMaterial:
	var m := ParticleProcessMaterial.new()
	var sp := float(layer.speed)
	var grav := float(layer.grav)
	m.color_ramp = _ramp(layer.ramp)
	m.scale_curve = _curve(layer.grow)
	m.scale_min = float(layer.size) * 0.55
	m.scale_max = float(layer.size)
	m.lifetime_randomness = 0.35
	m.direction = Vector3.UP
	if not layer.get("align", false):
		m.angle_min = -180.0
		m.angle_max = 180.0
		var spin := float(layer.get("spin", 0.0)) * 360.0
		m.angular_velocity_min = -spin
		m.angular_velocity_max = spin
	if float(layer.get("turb", 0.0)) > 0.0:
		m.turbulence_enabled = true
		m.turbulence_noise_strength = float(layer.turb)
		m.turbulence_noise_scale = 3.0
		m.turbulence_influence_min = 0.05
		m.turbulence_influence_max = 0.25
	match kind:
		"burst":
			m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
			m.emission_sphere_radius = 0.12
			m.spread = 180.0
			m.initial_velocity_min = sp * 0.4
			m.initial_velocity_max = sp
			m.gravity = Vector3(0, grav, 0)
		"eruption":
			_ring(m)
			m.spread = 16.0
			m.initial_velocity_min = sp * 0.7
			m.initial_velocity_max = sp * 1.4
			m.gravity = Vector3(0, grav, 0)
		"aura":
			_ring(m)
			m.spread = 5.0
			m.initial_velocity_min = sp * 0.15
			m.initial_velocity_max = sp * 0.35
			m.gravity = Vector3(0, 0.8 + absf(grav) * 0.25, 0)
			m.tangential_accel_min = 2.0
			m.tangential_accel_max = 3.5
		"trail":
			m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
			m.emission_sphere_radius = 0.06
			m.spread = 180.0
			m.initial_velocity_min = sp * 0.04
			m.initial_velocity_max = sp * 0.16
			m.gravity = Vector3(0, grav * 0.3, 0)
	return m


static func _ring(m: ParticleProcessMaterial) -> void:
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	m.emission_ring_axis = Vector3.UP
	m.emission_ring_height = 0.05
	m.emission_ring_radius = 1.0
	m.emission_ring_inner_radius = 0.0


static func _ramp(cols: Array) -> GradientTexture1D:
	var g := Gradient.new()
	g.set_color(0, cols[0])
	g.set_offset(0, 0.0)
	g.set_color(1, cols[cols.size() - 1])
	g.set_offset(1, 1.0)
	for i in range(1, cols.size() - 1):
		g.add_point(float(i) / float(cols.size() - 1), cols[i])
	var t := GradientTexture1D.new()
	t.gradient = g
	t.width = 64
	return t


static func _curve(grow: Array) -> CurveTexture:
	var c := Curve.new()
	c.add_point(Vector2(0.0, float(grow[0])))
	c.add_point(Vector2(0.35, float(grow[1])))
	c.add_point(Vector2(1.0, float(grow[2])))
	var t := CurveTexture.new()
	t.curve = c
	t.width = 32
	return t


static func _quad(layer: Dictionary) -> QuadMesh:
	var mix := bool(layer.get("mix", false))
	var key := "%d/%s" % [int(layer.shape), mix]
	if _quads.has(key):
		return _quads[key]
	var sh: Shader = load(SHADER)
	if mix:
		if _mix_shader == null:
			_mix_shader = Shader.new()
			_mix_shader.code = sh.code.replace("blend_add", "blend_mix")
		sh = _mix_shader
	var mat := ShaderMaterial.new()
	mat.shader = sh
	mat.set_shader_parameter("shape", int(layer.shape))
	mat.set_shader_parameter("glow", 1.0 if mix else 1.5)
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	q.material = mat
	_quads[key] = q
	return q
