class_name CharacterStatus
extends Control
## Character status frame (top-left): round live 3D portrait in a forged metal
## ring, name and level, HP and MP bars with numbers, a thin EXP bar.
## Bars animate smoothly; a pale trail shows what was just lost; HP pulses when
## low; the ring flashes on level-up. All art is procedural (shaders in
## res://shaders/ui), no external textures.
##
## API: set_character_name, set_level, set_hp, set_mp, set_exp, set_appearance.

const SIZE := Vector2(338, 112)
const PORTRAIT_POS := Vector2(4, 4)
const PORTRAIT_D := 96.0
const BAR_X := 108.0
const BAR_W := 214.0

var _hp := _Track.new()
var _mp := _Track.new()
var _exp := _Track.new()
var _level := 1

var _plate: ColorRect
var _ring: ColorRect
var _ring_mat: ShaderMaterial
var _portrait: TextureRect
var _vp: SubViewport
var _avatar: Avatar
var _name_l: Label
var _level_l: Label
var _hp_bar: ColorRect
var _mp_bar: ColorRect
var _exp_bar: ColorRect
var _hp_l: Label
var _mp_l: Label
var buffs_label: Label


## Animated value: shown value eases to the target, the trail waits, then follows.
class _Track:
	var cur := 1.0
	var max_v := 1.0
	var shown := 1.0           # 0..1
	var trail := 1.0           # 0..1
	var _hold := 0.0

	func set_v(c: float, m: float) -> void:
		var before := cur / maxf(max_v, 1.0)
		cur = c
		max_v = maxf(m, 1.0)
		var now := cur / max_v
		if now < before:
			_hold = 0.55          # keep the trail for a moment after a loss
		else:
			trail = maxf(trail, now)

	func frac() -> float:
		return clampf(cur / max_v, 0.0, 1.0)

	func step(dt: float) -> void:
		var t := frac()
		shown = move_toward(shown, t, dt * maxf(0.8, absf(shown - t) * 6.0))
		_hold -= dt
		if _hold <= 0.0:
			trail = move_toward(trail, shown, dt * 0.9)
		trail = maxf(trail, shown)


func _ready() -> void:
	custom_minimum_size = SIZE
	size = SIZE
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()


func _build() -> void:
	# backing plate behind the bars
	_plate = ColorRect.new()
	_plate.position = Vector2(46, 12)
	_plate.size = Vector2(SIZE.x - 46, 78)
	var pm := ShaderMaterial.new()
	pm.shader = load("res://shaders/ui/metal_plate.gdshader")
	pm.set_shader_parameter("px", _plate.size)
	_plate.material = pm
	_plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_plate)
	# portrait (live 3D render) and its ring
	_vp = SubViewport.new()
	_vp.size = Vector2i(192, 192)
	_vp.own_world_3d = true
	_vp.msaa_3d = Viewport.MSAA_4X
	_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_vp)
	_build_portrait_scene()
	var inset := PORTRAIT_D * 0.11
	_portrait = TextureRect.new()
	_portrait.texture = _vp.get_texture()
	_portrait.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_portrait.position = PORTRAIT_POS + Vector2(inset, inset)
	_portrait.size = Vector2.ONE * (PORTRAIT_D - inset * 2)
	var prm := ShaderMaterial.new()
	prm.shader = load("res://shaders/ui/portrait.gdshader")
	_portrait.material = prm
	_portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_portrait)
	_ring = ColorRect.new()
	_ring.position = PORTRAIT_POS
	_ring.size = Vector2.ONE * PORTRAIT_D
	_ring_mat = ShaderMaterial.new()
	_ring_mat.shader = load("res://shaders/ui/metal_ring.gdshader")
	_ring.material = _ring_mat
	_ring.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_ring)
	# name and level
	_name_l = _text(15, Color("e9cf8f"), true)
	_name_l.position = Vector2(BAR_X, 15)
	_name_l.size = Vector2(150, 20)
	add_child(_name_l)
	_level_l = _text(15, Color("f2e6c4"), true)
	_level_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_level_l.position = Vector2(SIZE.x - 92, 15)
	_level_l.size = Vector2(80, 20)
	_level_l.pivot_offset = Vector2(80, 10)
	add_child(_level_l)
	# bars
	_hp_bar = _bar(Vector2(BAR_X, 37), Vector2(BAR_W, 18), Color(0.98, 0.32, 0.22), Color(0.42, 0.04, 0.03))
	_mp_bar = _bar(Vector2(BAR_X, 59), Vector2(BAR_W, 15), Color(0.35, 0.62, 1.0), Color(0.04, 0.14, 0.45))
	_hp_l = _over(_hp_bar, 12)
	_mp_l = _over(_mp_bar, 11)
	# thin experience bar under the plate
	_exp_bar = _bar(Vector2(62, 94), Vector2(SIZE.x - 70, 7), Color(0.98, 0.86, 0.4), Color(0.55, 0.38, 0.08))
	var em: ShaderMaterial = _exp_bar.material
	em.set_shader_parameter("trail_col", Color(1.0, 1.0, 0.85))
	em.set_shader_parameter("segments", 10.0)
	_exp_bar.mouse_filter = Control.MOUSE_FILTER_STOP
	buffs_label = _text(12, UI.BLUE, false)
	buffs_label.position = Vector2(62, 102)
	buffs_label.size = Vector2(SIZE.x - 60, 16)
	add_child(buffs_label)


func _text(fs: int, col: Color, title: bool) -> Label:
	var l := UI.label("", fs, col, title)
	l.add_theme_constant_override("outline_size", 5)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.95))
	l.add_theme_constant_override("shadow_offset_x", 1)
	l.add_theme_constant_override("shadow_offset_y", 1)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.6))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _bar(pos: Vector2, sz: Vector2, top: Color, bottom: Color) -> ColorRect:
	var r := ColorRect.new()
	r.position = pos
	r.size = sz
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/ui/status_bar.gdshader")
	m.set_shader_parameter("top_col", top)
	m.set_shader_parameter("bottom_col", bottom)
	m.set_shader_parameter("px", sz)
	m.set_shader_parameter("segments", 8.0)
	r.material = m
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(r)
	return r


func _over(bar: ColorRect, fs: int) -> Label:
	var l := _text(fs, Color(1, 0.97, 0.9), false)
	l.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	bar.add_child(l)
	return l


# ------------------------------------------------------------------ portrait
var _portrait_root: Node3D


func _build_portrait_scene() -> void:
	_portrait_root = Node3D.new()
	_vp.add_child(_portrait_root)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.1, 0.16, 0.17)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.52, 0.5)
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = env
	_portrait_root.add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-20, -35, 0)
	key.light_color = Color(1.0, 0.88, 0.74)
	key.light_energy = 1.6
	_portrait_root.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-15, 150, 0)
	rim.light_color = Color(0.55, 0.75, 1.0)
	rim.light_energy = 1.4
	_portrait_root.add_child(rim)
	var cam := Camera3D.new()
	cam.fov = 24.0
	_portrait_root.add_child(cam)
	cam.look_at_from_position(Vector3(0.28, 1.66, 1.05), Vector3(0, 1.57, 0), Vector3.UP)
	cam.current = true


func set_appearance(app: Dictionary) -> void:
	if _avatar:
		_avatar.queue_free()
	_avatar = Avatar.new()
	_portrait_root.add_child(_avatar)
	_avatar.setup(app)
	_avatar.play_base(&"Idle")


# ------------------------------------------------------------------ API
func set_character_name(n: String) -> void:
	_name_l.text = n


func set_level(l: int) -> void:
	var up := l > _level and _level > 0 and _level_l.text != ""
	_level = l
	_level_l.text = "Lv. %d" % l
	if up:
		_level_up_fx()


func set_hp(cur: int, max_v: int) -> void:
	_hp.set_v(cur, max_v)
	_hp_l.text = "%d / %d" % [cur, max_v]


func set_mp(cur: int, max_v: int) -> void:
	_mp.set_v(cur, max_v)
	_mp_l.text = "%d / %d" % [cur, max_v]


func set_exp(cur: int, max_v: int) -> void:
	_exp.set_v(cur, max_v)
	_exp_bar.tooltip_text = "EXP %d / %d  (%.2f%%)" % [cur, max_v, 100.0 * cur / maxf(1.0, max_v)]


## Show or hide the thin EXP strip (hidden when the action bar carries the
## full-width EXP bar).
func show_exp(v: bool) -> void:
	_exp_bar.visible = v
	buffs_label.position.y = 102 if v else 92


## Jump the animated bars to their targets (used when the HUD first appears).
func snap() -> void:
	for t in [_hp, _mp, _exp]:
		t.shown = t.frac()
		t.trail = t.shown


func _level_up_fx() -> void:
	var tw := create_tween()
	tw.tween_method(func(v: float): _ring_mat.set_shader_parameter("glow", v), 1.0, 0.0, 1.6)
	var tw2 := create_tween()
	_level_l.scale = Vector2(1.6, 1.6)
	tw2.tween_property(_level_l, "scale", Vector2.ONE, 0.6).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func _process(dt: float) -> void:
	for pair in [[_hp, _hp_bar], [_mp, _mp_bar], [_exp, _exp_bar]]:
		var t: _Track = pair[0]
		t.step(dt)
		var m: ShaderMaterial = pair[1].material
		m.set_shader_parameter("value", t.shown)
		m.set_shader_parameter("trail", t.trail)
	(_hp_bar.material as ShaderMaterial).set_shader_parameter("low_pulse", 1.0 if _hp.frac() < 0.25 and _hp.cur > 0 else 0.0)
