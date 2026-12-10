class_name TeleportEffect
extends Node3D
## The look of a city teleport, all built in code (shaders and particles; no
## textures to license):
##  - a magic circle on the ground under the traveller: rings of light, a band
##    of rune marks and a turning star, blue and white with gold edges;
##  - blue, white and gold motes rising round the body;
##  - a column of light and ribbons of energy climbing it;
##  - a light that swells with the spell and a flash at the jump.
## charge() gathers it at the start, burst() is the jump (and plays alone at
## the arrival), fizzle() lets it die when the journey is refused.
## TeleportGate uses the same circle, calmer, on its platform.

signal done

const BLUE := Color(0.35, 0.65, 1.0)
const WHITE := Color(0.92, 0.96, 1.0)
const GOLD := Color(1.0, 0.78, 0.32)

var radius := 1.9
var _circle: MeshInstance3D
var _column: MeshInstance3D
var _motes: GPUParticles3D
var _sparks: GPUParticles3D
var _light: OmniLight3D
var _power := 0.0          # 0..1, drives every part
var _t := 0.0

static var _circle_shader: Shader
static var _column_shader: Shader


## The circle's shader: rings, rune marks and a star, in uv space centred on the quad.
static func circle_shader() -> Shader:
	if _circle_shader:
		return _circle_shader
	_circle_shader = Shader.new()
	_circle_shader.code = """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform float power = 1.0;
uniform float spin = 0.0;
uniform vec3 blue = vec3(0.35, 0.65, 1.0);
uniform vec3 gold = vec3(1.0, 0.78, 0.32);
float ring(float r, float at, float w) { return smoothstep(w, 0.0, abs(r - at)); }
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float m = 0.0;
	vec3 col = vec3(0.0);
	// gold rims
	float g = ring(r, 0.96, 0.018) + ring(r, 0.70, 0.012) + ring(r, 0.36, 0.012);
	// blue-white rings
	float b = ring(r, 0.90, 0.01) + ring(r, 0.76, 0.008) + ring(r, 0.30, 0.02) * 0.6;
	// rune band: short marks between 0.78 and 0.88, turning
	float ra = a + spin;
	float cell = fract(ra * 32.0 / 6.2831853);
	float idx = floor(ra * 32.0 / 6.2831853);
	float h = fract(sin(idx * 12.9898) * 43758.5453);
	float band = step(0.785, r) * step(r, 0.875);
	float mark = band * step(0.25, cell) * step(cell, 0.25 + 0.15 + h * 0.35)
		* step(0.80 + h * 0.03, r) * step(r, 0.86 - (1.0 - h) * 0.02);
	// a six-pointed star (two triangles) turning the other way inside
	float sa = a - spin * 1.6;
	float tri1 = cos(3.1415926 / 3.0) / cos(mod(sa, 2.0943951) - 1.0471976);
	float tri2 = cos(3.1415926 / 3.0) / cos(mod(sa + 1.0471976, 2.0943951) - 1.0471976);
	float star = (ring(r, 0.66 * tri1, 0.01) + ring(r, 0.66 * tri2, 0.01)) * step(r, 0.68);
	// soft glow at the centre
	float core = smoothstep(0.55, 0.0, r) * 0.35;
	col += gold * g * 1.6;
	col += mix(blue, vec3(0.95), 0.35) * (b + star * 0.9 + mark * 1.4);
	col += blue * core;
	float fade = smoothstep(1.0, 0.94, r);
	ALBEDO = col * power * fade;
	ALPHA = 1.0;
}
"""
	return _circle_shader


## The column: a soft cylinder of light with ribbons climbing it.
static func column_shader() -> Shader:
	if _column_shader:
		return _column_shader
	_column_shader = Shader.new()
	_column_shader.code = """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;
uniform float power = 1.0;
uniform float t = 0.0;
uniform vec3 blue = vec3(0.35, 0.65, 1.0);
uniform vec3 gold = vec3(1.0, 0.78, 0.32);
void fragment() {
	float v = UV.y;                       // 0 at the top, 1 at the bottom
	float up = pow(v, 1.6);               // brighter at the foot
	float a = UV.x * 6.2831853;
	float rib = smoothstep(0.92, 1.0, sin(a * 3.0 + v * 14.0 + t * 7.0)) ;
	float rib2 = smoothstep(0.94, 1.0, sin(-a * 2.0 + v * 10.0 + t * 5.0));
	vec3 col = blue * up * 0.55 + vec3(0.9, 0.95, 1.0) * rib * up * 1.4 + gold * rib2 * up * 1.1;
	float edge = 1.0 - abs(dot(NORMAL, VIEW));
	ALBEDO = col * power * (0.35 + edge * 0.8);
	ALPHA = 1.0;
}
"""
	return _column_shader


func _ready() -> void:
	_circle = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(radius * 2.0, radius * 2.0)
	q.orientation = PlaneMesh.FACE_Y
	_circle.mesh = q
	var cm := ShaderMaterial.new()
	cm.shader = circle_shader()
	_circle.material_override = cm
	_circle.position.y = 0.06
	_circle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_circle)
	_column = MeshInstance3D.new()
	var cy := CylinderMesh.new()
	cy.top_radius = radius * 0.42
	cy.bottom_radius = radius * 0.55
	cy.height = 4.2
	cy.cap_top = false
	cy.cap_bottom = false
	cy.radial_segments = 24
	_column.mesh = cy
	var colm := ShaderMaterial.new()
	colm.shader = column_shader()
	_column.material_override = colm
	_column.position.y = 2.1
	_column.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_column)
	_motes = _particles(64, 1.7, Vector3(0, 2.6, 0), 0.06, radius * 0.75)
	_sparks = _particles(90, 0.9, Vector3(0, 6.5, 0), 0.04, radius * 0.4)
	_sparks.one_shot = true
	_sparks.explosiveness = 0.85
	_sparks.emitting = false
	_light = OmniLight3D.new()
	_light.light_color = Color(0.55, 0.75, 1.0)
	_light.omni_range = 7.0
	_light.light_energy = 0.0
	_light.shadow_enabled = false
	_light.position.y = 1.2
	add_child(_light)
	_apply()


## Rising motes: blue, white and gold (a colour ramp over the batch).
func _particles(n: int, life: float, vel: Vector3, size: float, spread: float) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = life
	p.local_coords = false
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	pm.emission_ring_axis = Vector3.UP
	pm.emission_ring_radius = spread
	pm.emission_ring_inner_radius = spread * 0.3
	pm.emission_ring_height = 0.1
	pm.direction = Vector3.UP
	pm.spread = 12.0
	pm.initial_velocity_min = vel.y * 0.6
	pm.initial_velocity_max = vel.y
	pm.gravity = Vector3(0, 0.4, 0)
	pm.tangential_accel_min = 1.5
	pm.tangential_accel_max = 3.0
	pm.scale_min = 0.6
	pm.scale_max = 1.3
	var g := Gradient.new()
	g.set_color(0, Color(BLUE, 1.0))
	g.set_color(1, Color(GOLD, 1.0))
	g.add_point(0.5, Color(WHITE, 1.0))
	var gt := GradientTexture1D.new()
	gt.gradient = g
	pm.color_initial_ramp = gt
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 1))
	fade.set_color(1, Color(1, 1, 1, 0))
	var ft := GradientTexture1D.new()
	ft.gradient = fade
	pm.color_ramp = ft
	p.process_material = pm
	var mesh := SphereMesh.new()
	mesh.radius = size
	mesh.height = size * 2.0
	mesh.radial_segments = 6
	mesh.rings = 3
	var mm := StandardMaterial3D.new()
	mm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mm.vertex_color_use_as_albedo = true
	mm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mm.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mm.albedo_color = Color(1.6, 1.6, 1.6)
	mesh.material = mm
	p.draw_pass_1 = mesh
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 12, 8))
	add_child(p)
	return p


func _set_power(v: float) -> void:
	_power = v
	_apply()


func _apply() -> void:
	(_circle.material_override as ShaderMaterial).set_shader_parameter("power", _power * 1.4)
	(_column.material_override as ShaderMaterial).set_shader_parameter("power", _power)
	_column.visible = _power > 0.02
	_light.light_energy = _power * 3.5
	_motes.emitting = _power > 0.15
	_motes.amount_ratio = clampf(_power, 0.2, 1.0)


func _process(dt: float) -> void:
	_t += dt
	(_circle.material_override as ShaderMaterial).set_shader_parameter("spin", _t * (0.6 + _power * 2.2))
	(_column.material_override as ShaderMaterial).set_shader_parameter("t", _t)
	_circle.scale = Vector3.ONE * (0.85 + _power * 0.15)
	_light.light_energy = _power * (3.2 + sin(_t * 17.0) * 0.4)


## Gather the spell over `secs`.
func charge(secs := TeleportDatabase.CHARGE_TIME) -> void:
	var tw := create_tween()
	tw.tween_method(_set_power, 0.0, 1.0, secs).set_trans(Tween.TRANS_SINE)
	tw.tween_callback(func(): done.emit())


## The jump: a flash, a spray of sparks, then the circle fades and the node goes.
func burst() -> void:
	_power = maxf(_power, 1.0)
	_apply()
	_sparks.restart()
	_sparks.emitting = true
	_light.light_energy = 9.0
	var tw := create_tween()
	tw.tween_method(_set_power, 1.3, 0.0, 1.1).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_interval(0.8)
	tw.tween_callback(queue_free)


## Refused: the light drains away.
func fizzle() -> void:
	var tw := create_tween()
	tw.tween_method(_set_power, _power, 0.0, 0.5)
	tw.tween_callback(queue_free)
