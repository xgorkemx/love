class_name ClientSplash
extends Control
## The small client window that opens after the launcher's START: the game's
## picture in a gold frame over the lacquer background, the logo, and a
## loading bar. It loads the connect screen (and its background video) on a
## thread, waits about 6.5 s in all, then turns the window full screen and
## opens the connect screen.

const NEXT := "res://scenes/connect.tscn"
const WIN := Vector2i(840, 500)
const MIN_TIME := 6.5
const PICTURE := "res://assets/ui/splash_city.jpg"
const STEPS := [
	[0.00, "Checking game files…"],
	[0.22, "Loading the caravan roads…"],
	[0.48, "Loading textures and models…"],
	[0.74, "Preparing the gateway…"],
	[0.94, "Starting…"],
]
const TIPS := [
	"Tip: double-click a monster to attack it until it falls.",
	"Tip: press L to see your quests, S for skills, C for your character.",
	"Tip: party up with P — exp and loot are shared with everyone nearby.",
	"Tip: the city storage keeps what your bags cannot carry.",
]

var progress := 0.0
var status: Label
var bar: LoadBar
var _t := 0.0
var _done := false
var fast := false               # tests: skip the wait


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = UI.theme()
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, true)
		DisplayServer.window_set_size(WIN)
		var scr := DisplayServer.screen_get_usable_rect()
		DisplayServer.window_set_position(scr.position + (scr.size - WIN) / 2)
	_build()
	ResourceLoader.load_threaded_request(NEXT)


func _build() -> void:
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.material = Launcher.contour_material()
	add_child(bg)
	# the game picture, framed
	var frame := Panel.new()
	var fb := StyleBoxFlat.new()
	fb.bg_color = Color(0.03, 0.02, 0.01)
	fb.border_color = Color(0.85, 0.66, 0.32)
	fb.set_border_width_all(3)
	fb.shadow_color = Color(0, 0, 0, 0.7)
	fb.shadow_size = 16
	frame.add_theme_stylebox_override("panel", fb)
	frame.set_anchors_preset(Control.PRESET_FULL_RECT)
	frame.offset_left = 60
	frame.offset_right = -60
	frame.offset_top = 50
	frame.offset_bottom = -200
	add_child(frame)
	var pic := TextureRect.new()
	pic.name = "Picture"
	if ResourceLoader.exists(PICTURE):
		pic.texture = load(PICTURE)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	pic.set_anchors_preset(Control.PRESET_FULL_RECT)
	pic.offset_left = 3
	pic.offset_top = 3
	pic.offset_right = -3
	pic.offset_bottom = -3
	frame.add_child(pic)
	# a slow push-in on the picture
	pic.pivot_offset = Vector2(740, 330)
	pic.create_tween().tween_property(pic, "scale", Vector2(1.08, 1.08), MIN_TIME + 1.0)
	var shade := TextureRect.new()
	var g := Gradient.new()
	g.set_color(0, Color(0, 0, 0, 0.55))
	g.set_color(1, Color(0, 0, 0, 0.0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill_from = Vector2(0.5, 0.0)
	gt.fill_to = Vector2(0.5, 0.5)
	shade.texture = gt
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	frame.add_child(shade)
	frame.clip_contents = true
	var logo := Launcher.Logo.new()
	logo.set_anchors_preset(Control.PRESET_CENTER_TOP)
	logo.offset_left = -330
	logo.offset_right = 330
	logo.offset_top = 20
	logo.offset_bottom = 180
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(logo)
	# loading area
	status = UI.label(STEPS[0][1], 22, Color(0.95, 0.86, 0.66))
	status.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	status.offset_left = 70
	status.offset_top = -176
	status.offset_bottom = -140
	add_child(status)
	bar = LoadBar.new()
	bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bar.offset_left = 66
	bar.offset_right = -66
	bar.offset_top = -132
	bar.offset_bottom = -102
	add_child(bar)
	var tip := UI.label(TIPS[randi() % TIPS.size()], 18, Color(0.7, 0.6, 0.45))
	tip.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	tip.offset_left = 70
	tip.offset_top = -86
	tip.offset_bottom = -56
	add_child(tip)
	var ver := UI.label("Jade Caravan Online", 18, Color(0.6, 0.48, 0.3))
	ver.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	ver.offset_left = -300
	ver.offset_right = -70
	ver.offset_top = -86
	ver.offset_bottom = -56
	ver.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	add_child(ver)
	var edge := ReferenceRect.new()
	edge.border_color = Color(0.85, 0.66, 0.32)
	edge.border_width = 2.0
	edge.editor_only = false
	edge.set_anchors_preset(Control.PRESET_FULL_RECT)
	edge.offset_left = 6
	edge.offset_top = 6
	edge.offset_right = -6
	edge.offset_bottom = -6
	edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(edge)


func _process(dt: float) -> void:
	if _done:
		return
	_t += dt * (8.0 if fast else 1.0)
	var loaded := ResourceLoader.load_threaded_get_status(NEXT)
	var target := clampf(_t / MIN_TIME, 0.0, 1.0)
	if loaded == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		target = minf(target, 0.9)
	progress = move_toward(progress, target, dt * 0.9)
	bar.value = progress
	for s in STEPS:
		if progress >= s[0]:
			status.text = s[1]
	if progress >= 1.0:
		_done = true
		_open()


func _open() -> void:
	var packed: PackedScene = ResourceLoader.load_threaded_get(NEXT)
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, false)
		Settings.apply_video()
		get_window().title = String(ProjectSettings.get_setting("application/config/name", "Jade Caravan Online"))
	get_tree().change_scene_to_packed(packed)


## A gold loading bar with a moving shine.
class LoadBar extends Control:
	var value := 0.0:
		set(v):
			value = v
			queue_redraw()
	var _t := 0.0

	func _process(dt: float) -> void:
		_t += dt
		queue_redraw()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Color(0.05, 0.03, 0.02))
		draw_rect(r, Color(0.55, 0.42, 0.2), false, 2.0)
		var f := r.grow(-4)
		f.size.x *= clampf(value, 0.0, 1.0)
		if f.size.x > 1.0:
			draw_rect(f, Color(0.78, 0.55, 0.2))
			draw_rect(Rect2(f.position, Vector2(f.size.x, f.size.y * 0.45)), Color(1.0, 0.85, 0.5, 0.55))
			var sx := fmod(_t * 220.0, maxf(f.size.x, 1.0))
			draw_rect(Rect2(f.position + Vector2(maxf(sx - 40.0, 0.0), 0), Vector2(minf(40.0, sx), f.size.y)), Color(1, 1, 0.9, 0.25))
		var pct := "%d%%" % int(value * 100.0)
		var font: Font = UI.body_font
		var w := font.get_string_size(pct, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
		draw_string(font, Vector2((size.x - w) / 2.0, size.y / 2.0 + 7), pct, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(1, 0.96, 0.85))
