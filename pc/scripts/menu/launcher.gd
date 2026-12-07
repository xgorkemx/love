class_name Launcher
extends Control
## The game launcher: a small borderless window shown before the game.
##   top:    the Jade Caravan logo (drag the top bar to move the window), ✕ closes
##   left:   a live 3D hero (the game's own character model and armour)
##   right:  announcements (data/launcher.json, or announcements_url if set)
##   bottom: Discord / Facebook / Home links, launcher settings (graphics,
##           window, sound), copyright, and START, which opens the game.
## Links and announcements are edited in data/launcher.json; a file
## user://launcher.json, if present, overrides it (no rebuild needed).
## Skipped for the dedicated server (--server), the developer self-test
## (JC_TEST / JC_SCREEN) and with --no-launcher.

const MAIN_SCENE := "res://scenes/main.tscn"
const WIN := Vector2i(960, 560)
const GOLD := Color("e9c46a")
const GOLD_HI := Color("fff1b8")
const GOLD_DIM := Color("8a6d3b")
const DARK := Color("120b07")

var cfg := {}
var last_opened := ""                  # the last link opened (tests read it)
var quit_hook := Callable()            # tests replace quitting
var settings_panel: PanelContainer
var start_btn: Button
var news: RichTextLabel
var link_buttons := {}                 # key -> Button
var close_btn: Button
var _drag := false
var _drag_from := Vector2i.ZERO
var _hero: Avatar
var _t := 0.0


static func skip() -> bool:
	var args := OS.get_cmdline_args() + OS.get_cmdline_user_args()
	return "--server" in args or "--no-launcher" in args or OS.get_environment("JC_TEST") != "" \
		or OS.get_environment("JC_SCREEN") != "" or DisplayServer.get_name() == "headless"


func _ready() -> void:
	if skip():
		get_tree().change_scene_to_file.call_deferred(MAIN_SCENE)
		return
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = UI.theme()
	cfg = load_config()
	_window()
	Sound.init()
	Sound.music.call_deferred(true)
	_build()
	_load_news()


static func load_config() -> Dictionary:
	var out := {}
	for path in ["res://data/launcher.json", "user://launcher.json"]:
		if not FileAccess.file_exists(path):
			continue
		var f := FileAccess.open(path, FileAccess.READ)
		if not f:
			continue
		var d = JSON.parse_string(f.get_as_text())
		if d is Dictionary:
			for k in d:
				out[k] = d[k]
	return out


func _window() -> void:
	if DisplayServer.get_name() == "headless":
		return
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, true)
	DisplayServer.window_set_size(WIN)
	var scr := DisplayServer.screen_get_usable_rect()
	DisplayServer.window_set_position(scr.position + (scr.size - WIN) / 2)
	get_window().title = "Jade Caravan Online — Launcher"


# ------------------------------------------------------------------ layout
func _build() -> void:
	var bg := ColorRect.new()
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	bg.material = _contour_material()
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)
	# the hero lives in the middle band, behind the frames
	add_child(_hero_view())
	add_child(_embers())
	# frames: outer double gold border and the two bands
	add_child(_frame())
	# top bar: logo, drag area, close
	var top := Control.new()
	top.name = "TopBar"
	top.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top.offset_bottom = 168
	top.gui_input.connect(_on_top_input)
	add_child(top)
	var logo := Logo.new()
	logo.set_anchors_preset(Control.PRESET_CENTER_TOP)
	logo.offset_left = -330
	logo.offset_right = 330
	logo.offset_top = 6
	logo.offset_bottom = 166
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(logo)
	close_btn = _flat_button("✕", 30)
	close_btn.name = "Close"
	close_btn.tooltip_text = "Close"
	close_btn.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	close_btn.offset_left = -62
	close_btn.offset_top = 10
	close_btn.offset_right = -14
	close_btn.offset_bottom = 54
	close_btn.pressed.connect(close)
	top.add_child(close_btn)
	# announcements
	var ann := PanelContainer.new()
	ann.name = "Announcements"
	var box := StyleBoxFlat.new()
	box.bg_color = Color(0.07, 0.035, 0.025, 0.93)
	box.border_color = Color(0.85, 0.66, 0.32)
	box.set_border_width_all(2)
	box.shadow_color = Color(0.5, 0.12, 0.02, 0.55)
	box.shadow_size = 10
	box.content_margin_left = 22
	box.content_margin_right = 18
	box.content_margin_top = 12
	box.content_margin_bottom = 14
	ann.add_theme_stylebox_override("panel", box)
	ann.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	ann.offset_left = -630
	ann.offset_right = -52
	ann.offset_top = 236
	ann.offset_bottom = 628
	add_child(ann)
	var av := VBoxContainer.new()
	av.add_theme_constant_override("separation", 8)
	ann.add_child(av)
	var at := Label.new()
	at.text = "ANNOUNCEMENTS"
	at.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	at.add_theme_font_override("font", UI.title_font)
	at.add_theme_font_size_override("font_size", 22)
	at.add_theme_color_override("font_color", GOLD)
	av.add_child(at)
	news = RichTextLabel.new()
	news.name = "News"
	news.bbcode_enabled = true
	news.scroll_active = true
	news.size_flags_vertical = Control.SIZE_EXPAND_FILL
	news.add_theme_font_size_override("normal_font_size", 16)
	news.add_theme_font_size_override("bold_font_size", 17)
	news.add_theme_color_override("default_color", Color(0.9, 0.84, 0.72))
	news.meta_clicked.connect(func(m): open_url(String(m)))
	av.add_child(news)
	# link buttons, bottom-left of the middle band
	var links := HBoxContainer.new()
	links.name = "Links"
	links.add_theme_constant_override("separation", 18)
	links.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	links.offset_left = 106
	links.offset_top = -258
	links.offset_bottom = -180
	add_child(links)
	for k in ["discord", "facebook", "home", "settings"]:
		var b := IconButton.new()
		b.name = k.capitalize()
		b.kind = k
		b.tooltip_text = {"discord": "Discord", "facebook": "Facebook", "home": "Home page", "settings": "Settings"}[k]
		b.custom_minimum_size = Vector2(78, 78)
		b.focus_mode = Control.FOCUS_NONE
		var kk: String = k
		b.pressed.connect(func(): toggle_settings() if kk == "settings" else open_link(kk))
		links.add_child(b)
		link_buttons[k] = b
	# copyright and start
	var copy := Label.new()
	copy.text = "Copyright © 2026 Jade Caravan Online. All rights reserved."
	copy.add_theme_color_override("font_color", Color(0.93, 0.78, 0.45))
	copy.add_theme_font_size_override("font_size", 18)
	copy.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	copy.offset_left = 140
	copy.offset_top = -92
	copy.offset_bottom = -60
	add_child(copy)
	var ver := Label.new()
	var v := String(ProjectSettings.get_setting("application/config/version", ""))
	ver.text = "Version " + (v if v != "" else "1.0")
	ver.add_theme_color_override("font_color", Color(0.6, 0.48, 0.3))
	ver.add_theme_font_size_override("font_size", 14)
	ver.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	ver.offset_left = 140
	ver.offset_top = -60
	ver.offset_bottom = -38
	add_child(ver)
	start_btn = StartButton.new()
	start_btn.name = "Start"
	start_btn.focus_mode = Control.FOCUS_NONE
	start_btn.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	start_btn.offset_left = -440
	start_btn.offset_right = -96
	start_btn.offset_top = -150
	start_btn.offset_bottom = -44
	start_btn.pressed.connect(start_game)
	add_child(start_btn)
	settings_panel = _settings()
	add_child(settings_panel)


func _flat_button(text: String, size: int) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", size)
	for st in ["normal", "hover", "pressed", "focus"]:
		var sb := StyleBoxEmpty.new()
		b.add_theme_stylebox_override(st, sb)
	b.add_theme_color_override("font_color", GOLD)
	b.add_theme_color_override("font_hover_color", GOLD_HI)
	b.add_theme_color_override("font_pressed_color", Color(1, 0.6, 0.3))
	return b


func _frame() -> Control:
	var f := FrameLines.new()
	f.set_anchors_preset(Control.PRESET_FULL_RECT)
	f.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return f


## Dark lacquer with slowly drifting gold contour lines (like a map of the
## dunes): an original procedural background.
func _contour_material() -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = """
shader_type canvas_item;
uniform vec2 res = vec2(1600.0, 933.0);
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) {
	float v = 0.0; float a = 0.5;
	for (int i = 0; i < 5; i++) { v += a * noise(p); p = p * 2.03 + vec2(1.7, 9.2); a *= 0.5; }
	return v;
}
void fragment() {
	vec2 p = UV * res / 260.0;
	float h = fbm(p + vec2(TIME * 0.01, -TIME * 0.006));
	float bands = h * 14.0;
	float line = abs(fract(bands) - 0.5) / fwidth(bands);
	float l = 1.0 - clamp(line, 0.0, 1.0);
	vec3 base = mix(vec3(0.045, 0.028, 0.018), vec3(0.10, 0.06, 0.035), smoothstep(0.2, 0.8, h));
	// warm glow behind the hero and a darker edge
	float glow = exp(-pow(length((UV - vec2(0.27, 0.5)) * vec2(1.6, 1.0)) * 2.2, 2.0));
	base += vec3(0.32, 0.17, 0.05) * glow * 0.55;
	float vign = smoothstep(1.15, 0.35, length(UV - 0.5));
	vec3 col = base * (0.55 + 0.45 * vign) + vec3(0.55, 0.40, 0.18) * l * 0.16;
	COLOR = vec4(col, 1.0);
}
"""
	var m := ShaderMaterial.new()
	m.shader = sh
	return m


## The game's own 3D character, armoured and holding a sword, lit warm.
func _hero_view() -> Control:
	var c := SubViewportContainer.new()
	c.name = "Hero"
	c.stretch = true
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	c.offset_left = 40
	c.offset_right = 900
	c.offset_top = 150
	c.offset_bottom = -170
	var vp := SubViewport.new()
	vp.transparent_bg = true
	vp.own_world_3d = true
	vp.msaa_3d = Viewport.MSAA_4X
	c.add_child(vp)
	var root := Node3D.new()
	vp.add_child(root)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_CLEAR_COLOR
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.55, 0.42, 0.32)
	e.ambient_light_energy = 0.55
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.glow_enabled = true
	env.environment = e
	root.add_child(env)
	var key := DirectionalLight3D.new()
	key.light_color = Color(1.0, 0.86, 0.66)
	key.light_energy = 1.6
	key.rotation = Vector3(deg_to_rad(-25), deg_to_rad(35), 0)
	key.shadow_enabled = true
	root.add_child(key)
	var rim := OmniLight3D.new()
	rim.light_color = Color(1.0, 0.55, 0.2)
	rim.light_energy = 6.0
	rim.omni_range = 6.0
	rim.position = Vector3(-1.2, 2.0, -1.4)
	root.add_child(rim)
	var rim2 := OmniLight3D.new()
	rim2.light_color = Color(1.0, 0.8, 0.45)
	rim2.light_energy = 3.0
	rim2.omni_range = 5.0
	rim2.position = Vector3(1.6, 1.2, -1.0)
	root.add_child(rim2)
	var app := {"archetype": "eastern", "gender": "male", "hair": 2, "hairColor": 0, "skin": 1, "outfit": 1, "hat": false}
	app.equip = Items.default_equipment("eastern", 40)
	_hero = Avatar.new()
	root.add_child(_hero)
	_hero.setup(app)
	_hero.hold_equipment(app)
	_hero.refresh_materials()
	_hero.rotation.y = deg_to_rad(28)
	_hero.play_base(&"Sword_Idle")
	var cam := Camera3D.new()
	cam.fov = 30.0
	cam.transform = Transform3D(Basis(), Vector3(0.15, 1.0, 4.4)).looking_at(Vector3(0.15, 0.92, 0.0))
	root.add_child(cam)
	return c


## Gold sparks drifting up over the hero.
func _embers() -> Control:
	var holder := Control.new()
	holder.set_anchors_preset(Control.PRESET_FULL_RECT)
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var p := CPUParticles2D.new()
	p.position = Vector2(470, 760)
	p.amount = 46
	p.lifetime = 5.0
	p.preprocess = 5.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(430, 20)
	p.direction = Vector2(0.15, -1)
	p.spread = 25.0
	p.gravity = Vector2(0, -8)
	p.initial_velocity_min = 25.0
	p.initial_velocity_max = 70.0
	p.scale_amount_min = 1.5
	p.scale_amount_max = 4.0
	var g := Gradient.new()
	g.set_color(0, Color(1.0, 0.8, 0.4, 0.0))
	g.set_color(1, Color(1.0, 0.45, 0.1, 0.0))
	g.add_point(0.15, Color(1.0, 0.85, 0.45, 0.9))
	g.add_point(0.7, Color(1.0, 0.55, 0.15, 0.5))
	p.color_ramp = g
	holder.add_child(p)
	return holder


# ------------------------------------------------------------------ announcements
func _load_news() -> void:
	show_news(cfg.get("announcements", []))
	var url := String(cfg.get("announcements_url", ""))
	if url.begins_with("https://") or url.begins_with("http://"):
		var req := HTTPRequest.new()
		req.timeout = 8.0
		add_child(req)
		req.request_completed.connect(func(result: int, code: int, _h, body: PackedByteArray):
			if result == HTTPRequest.RESULT_SUCCESS and code == 200:
				var d = JSON.parse_string(body.get_string_from_utf8())
				if d is Dictionary and d.get("announcements") is Array:
					d = d.announcements
				if d is Array:
					show_news(d)
			req.queue_free())
		req.request(url)


func show_news(list: Array) -> void:
	news.clear()
	if list.is_empty():
		news.append_text("[center][color=#a08860]No announcements.[/color][/center]")
		return
	var first := true
	for a in list:
		if not a is Dictionary:
			continue
		if not first:
			news.append_text("\n\n")
		first = false
		news.push_color(Color(0.62, 0.5, 0.33))
		news.add_text(String(a.get("date", "")))
		news.pop()
		news.append_text("\n")
		news.push_bold()
		news.push_color(GOLD)
		news.add_text(String(a.get("title", "")))
		news.pop()
		news.pop()
		news.append_text("\n")
		news.add_text(String(a.get("body", "")))


# ------------------------------------------------------------------ actions
func link(key: String) -> String:
	var links: Dictionary = cfg.get("links", {}) if cfg.get("links") is Dictionary else {}
	return String(links.get(key, ""))


func open_link(key: String) -> void:
	Sound.play("click")
	open_url(link(key))


func open_url(url: String) -> void:
	if not (url.begins_with("https://") or url.begins_with("http://")):
		return
	last_opened = url
	if DisplayServer.get_name() != "headless":
		OS.shell_open(url)


func toggle_settings() -> void:
	Sound.play("click")
	settings_panel.visible = not settings_panel.visible
	if settings_panel.visible:
		_fill_settings()


func close() -> void:
	if quit_hook.is_valid():
		quit_hook.call()
		return
	get_tree().quit()


## START: restore the game window (Settings) and open the menus.
func start_game() -> void:
	Sound.play("click")
	start_btn.disabled = true
	if DisplayServer.get_name() != "headless":
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, false)
		Settings.apply_video()
		get_window().title = String(ProjectSettings.get_setting("application/config/name", "Jade Caravan Online"))
	get_tree().change_scene_to_file(MAIN_SCENE)


func _on_top_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = e.pressed
		_drag_from = DisplayServer.mouse_get_position() - DisplayServer.window_get_position()
	elif e is InputEventMouseMotion and _drag:
		DisplayServer.window_set_position(DisplayServer.mouse_get_position() - _drag_from)


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_ESCAPE:
			if settings_panel.visible:
				settings_panel.visible = false
			else:
				close()
		elif e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER:
			start_game()


func _process(dt: float) -> void:
	_t += dt
	if _hero and is_instance_valid(_hero):
		_hero.rotation.y = deg_to_rad(28) + sin(_t * 0.35) * 0.12


# ------------------------------------------------------------------ settings
var _gfx: OptionButton
var _mode: OptionButton
var _res: OptionButton
var _vsync: CheckBox
var _vol := {}


func _settings() -> PanelContainer:
	var p := PanelContainer.new()
	p.name = "Settings"
	p.visible = false
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.06, 0.035, 0.02, 0.97)
	sb.border_color = GOLD
	sb.set_border_width_all(2)
	sb.shadow_color = Color(0, 0, 0, 0.7)
	sb.shadow_size = 18
	for side in ["left", "right", "top", "bottom"]:
		sb.set("content_margin_" + side, 22)
	p.add_theme_stylebox_override("panel", sb)
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.offset_left = -300
	p.offset_right = 300
	p.offset_top = -290
	p.offset_bottom = 290
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	p.add_child(v)
	var t := Label.new()
	t.text = "Settings"
	t.add_theme_font_override("font", UI.title_font)
	t.add_theme_font_size_override("font_size", 26)
	t.add_theme_color_override("font_color", GOLD)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(t)
	_gfx = OptionButton.new()
	for n in Gfx.LEVELS:
		_gfx.add_item(n)
	_gfx.item_selected.connect(func(i: int): Gfx.set_level(i))
	v.add_child(_row("Graphics quality", _gfx))
	_mode = OptionButton.new()
	for n in Settings.WINDOW_MODES:
		_mode.add_item(n)
	_mode.item_selected.connect(func(i: int): Settings.set_value("video", "window_mode", i))
	v.add_child(_row("Game window", _mode))
	_res = OptionButton.new()
	for r in Settings.RESOLUTIONS:
		_res.add_item("%d × %d" % [r.x, r.y])
	_res.item_selected.connect(func(i: int): Settings.set_value("video", "resolution", Settings.RESOLUTIONS[i]))
	v.add_child(_row("Resolution", _res))
	_vsync = CheckBox.new()
	_vsync.text = "On"
	_vsync.toggled.connect(func(on: bool): Settings.set_value("video", "vsync", on))
	v.add_child(_row("VSync", _vsync))
	for bus in ["master", "music", "sfx"]:
		var s := HSlider.new()
		s.min_value = 0.0
		s.max_value = 1.0
		s.step = 0.05
		s.custom_minimum_size.x = 260
		var bb: String = bus
		s.value_changed.connect(func(x: float): Settings.set_volume(bb, x))
		_vol[bus] = s
		v.add_child(_row({"master": "Master volume", "music": "Music", "sfx": "Effects"}[bus], s))
	var note := Label.new()
	note.text = "Graphics and window settings apply when the game starts.\nKeys and more options: in the game, Esc → Settings."
	note.add_theme_font_size_override("font_size", 14)
	note.add_theme_color_override("font_color", Color(0.65, 0.55, 0.4))
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(note)
	var ok := UI.button("Close", func(): settings_panel.visible = false, 160)
	ok.name = "SettingsClose"
	ok.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(ok)
	return p


func _row(text: String, w: Control) -> Control:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	var l := Label.new()
	l.text = text
	l.custom_minimum_size.x = 210
	l.add_theme_color_override("font_color", Color(0.92, 0.85, 0.7))
	h.add_child(l)
	w.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(w)
	return h


func _fill_settings() -> void:
	_gfx.select(Gfx.level())
	_mode.select(Settings.window_mode())
	var ri := Settings.RESOLUTIONS.find(Settings.resolution())
	_res.select(ri if ri >= 0 else 2)
	_vsync.set_pressed_no_signal(Settings.vsync())
	for bus in _vol:
		_vol[bus].set_value_no_signal(Settings.volume(bus))


# ------------------------------------------------------------------ drawn parts
## The logo: a carved jade disc with a caravan star, the name in gold.
class Logo extends Control:
	var _t := 0.0

	func _process(dt: float) -> void:
		_t += dt
		queue_redraw()

	func _draw() -> void:
		var w := size.x
		var cx := w / 2.0
		# jade disc (a bi: a ring with a hole) behind the name
		var f: Font = UI.title_font
		var name_s := "JADE CARAVAN"
		var fs := 64
		var tw := f.get_string_size(name_s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var r := 46.0
		var c := Vector2(cx - tw / 2.0 - r - 4, size.y * 0.5 - 8)
		cx += r / 2.0 + 6
		draw_circle(c, r + 4, Color(0.55, 0.42, 0.2, 0.9))
		draw_circle(c, r, Color(0.09, 0.32, 0.24))
		for i in 6:
			draw_circle(c + Vector2(-r * 0.25, -r * 0.3), r * (0.9 - i * 0.12), Color(0.2, 0.62, 0.45, 0.06))
		draw_arc(c, r * 0.82, 0, TAU, 64, Color(0.75, 0.9, 0.75, 0.25), 2.0)
		for i in 12:
			var a := TAU * i / 12.0 + _t * 0.05
			draw_line(c + Vector2.from_angle(a) * r * 0.55, c + Vector2.from_angle(a) * r * 0.78, Color(0.8, 0.95, 0.8, 0.22), 2.0)
		draw_circle(c, r * 0.36, Color(0.05, 0.03, 0.02))
		draw_arc(c, r * 0.36, 0, TAU, 48, Color(0.85, 0.68, 0.35), 2.0)
		# the name beside the disc
		var p := Vector2(cx - tw / 2.0, size.y * 0.5 + 6)
		for o in [Vector2(0, 5), Vector2(3, 4), Vector2(-3, 4)]:
			draw_string(f, p + o, name_s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.12, 0.05, 0.0, 0.9))
		draw_string_outline(f, p, name_s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, Color(0.3, 0.17, 0.04))
		draw_string(f, p, name_s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.98, 0.83, 0.45))
		# a moving shine across the letters
		var shine := fmod(_t * 0.25, 1.6) - 0.3
		draw_string(f, p, name_s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs,
			Color(1, 0.97, 0.85, clampf(0.35 - absf(shine - 0.5) * 0.9, 0.0, 0.35)))
		var sub := "·  O N L I N E  ·"
		var sw := f.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 22).x
		var sp := Vector2(cx - sw / 2.0, size.y * 0.5 + 40)
		draw_string_outline(f, sp, sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, 4, Color(0.15, 0.08, 0.02))
		draw_string(f, sp, sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color(0.9, 0.86, 0.75))


## The two gold bands and the outer double border.
class FrameLines extends Control:
	func _draw() -> void:
		var g := Color(0.85, 0.66, 0.32)
		var gd := Color(0.45, 0.32, 0.14)
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r.grow(-3), gd, false, 3.0)
		draw_rect(r.grow(-9), g, false, 2.0)
		# top band and bottom band edges
		for y in [168.0, 176.0, size.y - 178.0, size.y - 170.0]:
			draw_line(Vector2(9, y), Vector2(size.x - 9, y), g if int(y) % 2 == 0 else gd, 2.0)
		# dark top and bottom bands
		draw_rect(Rect2(10, 10, size.x - 20, 158), Color(0.05, 0.028, 0.018, 0.82))
		draw_rect(Rect2(10, size.y - 168, size.x - 20, 158), Color(0.05, 0.028, 0.018, 0.88))
		# corner ornaments
		for c in [Vector2(9, 9), Vector2(size.x - 9, 9), Vector2(9, size.y - 9), Vector2(size.x - 9, size.y - 9)]:
			draw_circle(c, 7, g)
			draw_circle(c, 3, Color(0.1, 0.05, 0.02))


## A square gold-framed button with a drawn symbol.
class IconButton extends Button:
	var kind := ""

	func _ready() -> void:
		var n := StyleBoxFlat.new()
		n.bg_color = Color(0.12, 0.075, 0.035, 0.95)
		n.border_color = Color(0.78, 0.6, 0.3)
		n.set_border_width_all(3)
		var h := n.duplicate()
		h.bg_color = Color(0.24, 0.15, 0.06, 0.98)
		h.border_color = Color(1.0, 0.86, 0.5)
		var pr := n.duplicate()
		pr.bg_color = Color(0.35, 0.2, 0.06)
		add_theme_stylebox_override("normal", n)
		add_theme_stylebox_override("hover", h)
		add_theme_stylebox_override("pressed", pr)
		add_theme_stylebox_override("focus", StyleBoxEmpty.new())
		mouse_entered.connect(queue_redraw)
		mouse_exited.connect(queue_redraw)

	func _draw() -> void:
		var c := size / 2.0
		var col := Color(1.0, 0.88, 0.55) if is_hovered() else Color(0.93, 0.74, 0.38)
		match kind:
			"discord":
				# a game-pad shaped chat face: the community server
				var pts := PackedVector2Array()
				for i in 24:
					var a := TAU * i / 24.0
					pts.append(c + Vector2(cos(a) * 22, sin(a) * 15))
				draw_colored_polygon(pts, col)
				draw_circle(c + Vector2(-16, 8), 7, col)
				draw_circle(c + Vector2(16, 8), 7, col)
				draw_circle(c + Vector2(-8, -1), 4.2, Color(0.12, 0.075, 0.035))
				draw_circle(c + Vector2(8, -1), 4.2, Color(0.12, 0.075, 0.035))
			"facebook":
				var f: Font = ThemeDB.fallback_font
				var fs := 46
				var w := f.get_string_size("f", HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
				draw_string(f, Vector2(c.x - w / 2.0, c.y + 16), "f", HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
			"home":
				draw_colored_polygon(PackedVector2Array([c + Vector2(-22, -2), c + Vector2(0, -21), c + Vector2(22, -2)]), col)
				draw_rect(Rect2(c + Vector2(-15, -3), Vector2(30, 21)), col)
				draw_rect(Rect2(c + Vector2(-5, 6), Vector2(10, 12)), Color(0.12, 0.075, 0.035))
			"settings":
				var pts := PackedVector2Array()
				for i in 48:
					var a := TAU * i / 48.0
					var rr := 21.0 if (i / 3) % 2 == 0 else 15.0
					pts.append(c + Vector2.from_angle(a) * rr)
				draw_colored_polygon(pts, col)
				draw_circle(c, 7, Color(0.12, 0.075, 0.035))


## The big START, gold letters that glow when hovered.
class StartButton extends Button:
	var _t := 0.0

	func _ready() -> void:
		for st in ["normal", "hover", "pressed", "focus", "disabled"]:
			add_theme_stylebox_override(st, StyleBoxEmpty.new())
		tooltip_text = "Start the game (Enter)"
		mouse_entered.connect(func(): Sound.play("click", 1.4, -12.0))

	func _process(dt: float) -> void:
		_t += dt
		queue_redraw()

	func _draw() -> void:
		var f: Font = UI.title_font
		var fs := 74
		var s := "START"
		var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		var p := Vector2((size.x - w) / 2.0, size.y / 2.0 + fs * 0.35)
		var hot := is_hovered() and not disabled
		var pulse := 0.5 + 0.5 * sin(_t * 2.4)
		var glow := Color(1.0, 0.55, 0.1, (0.35 if hot else 0.12 + 0.1 * pulse))
		for i in 4:
			draw_string_outline(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 10 + i * 6, Color(glow.r, glow.g, glow.b, glow.a / (i + 1)))
		draw_string_outline(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 5, Color(0.35, 0.14, 0.02))
		draw_string(f, p + Vector2(0, 3), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0.55, 0.28, 0.05))
		draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(1.0, 0.92, 0.6) if hot else Color(0.98, 0.78, 0.36))
		if disabled:
			draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(0, 0, 0, 0.4))
