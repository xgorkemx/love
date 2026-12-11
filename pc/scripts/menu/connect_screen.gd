class_name ConnectScreen
extends Control
## The full-screen CONNECT screen: a looping flight over Dunhuang (a video
## recorded from the game) framed by two black bands, the logo, and a small
## sign-in box: account ID, password, server, Connect and Exit.
## Connect signs in (the same accounts as before), opens the chosen realm and
## goes on to character selection. With a multiplayer server address set
## (realm screen / settings), it goes on to that server's sign-in instead.
## Errors are shown in a message box.

const VIDEO := "res://assets/video/connect_loop.ogv"
const PICTURE := "res://assets/ui/splash_city.jpg"
const MAIN_SCENE := "res://scenes/main.tscn"
const BAND := 74.0

var user: LineEdit
var pw: LineEdit
var server: OptionButton
var connect_btn: Button
var exit_btn: Button
var video: VideoStreamPlayer
var dialog: MessageBox
var quit_hook := Callable()          # tests replace quitting
var _busy := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	theme = UI.theme()
	Sound.init()
	Sound.music.call_deferred(true)
	_build()
	(pw if user.text != "" else user).call_deferred("grab_focus")


func _build() -> void:
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(black)
	# background: the looping video (or the still picture if it is missing)
	if ResourceLoader.exists(VIDEO):
		video = VideoStreamPlayer.new()
		video.name = "Video"
		video.stream = load(VIDEO)
		video.loop = true
		video.autoplay = true
		video.expand = true
		video.volume_db = -80.0
		video.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_fill(video)
		add_child(video)
	elif ResourceLoader.exists(PICTURE):
		var pic := TextureRect.new()
		pic.texture = load(PICTURE)
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		_fill(pic)
		add_child(pic)
	var vign := ColorRect.new()
	vign.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vign.material = _vignette()
	_fill(vign)
	add_child(vign)
	var bands := Bands.new()
	bands.set_anchors_preset(Control.PRESET_FULL_RECT)
	bands.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bands)
	# logo in the middle
	var logo := Launcher.Logo.new()
	logo.name = "Logo"
	logo.set_anchors_preset(Control.PRESET_CENTER)
	logo.offset_left = -330
	logo.offset_right = 330
	logo.offset_top = -270
	logo.offset_bottom = -110
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(logo)
	# the sign-in box under it
	var box := PanelContainer.new()
	box.name = "SignIn"
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.04, 0.025, 0.015, 0.86)
	sb.border_color = Color(0.78, 0.6, 0.3)
	sb.set_border_width_all(2)
	sb.corner_radius_top_left = 3
	sb.corner_radius_top_right = 3
	sb.corner_radius_bottom_left = 3
	sb.corner_radius_bottom_right = 3
	sb.shadow_color = Color(0, 0, 0, 0.6)
	sb.shadow_size = 12
	for side in ["left", "right"]:
		sb.set("content_margin_" + side, 18)
	for side in ["top", "bottom"]:
		sb.set("content_margin_" + side, 14)
	box.add_theme_stylebox_override("panel", sb)
	box.set_anchors_preset(Control.PRESET_CENTER)
	box.offset_left = -220
	box.offset_right = 220
	box.offset_top = -70
	box.offset_bottom = 90
	add_child(box)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 14)
	grid.add_theme_constant_override("v_separation", 10)
	box.add_child(grid)
	user = LineEdit.new()
	user.name = "ID"
	user.max_length = 24
	user.text = _remembered()
	user.custom_minimum_size = Vector2(290, 34)
	pw = LineEdit.new()
	pw.name = "Password"
	pw.secret = true
	pw.max_length = 64
	server = OptionButton.new()
	server.name = "Server"
	for s in Game.SERVERS:
		var st: String = s.status
		server.add_item("%s  —  %s" % [s.name, {"online": "Online", "busy": "Busy", "full": "Full", "offline": "Maintenance"}.get(st, st)])
	var last := String(Settings.get_value("net", "last_realm", ""))
	var pick := 0
	for i in Game.SERVERS.size():
		if Game.SERVERS[i].id == last:
			pick = i
	server.select(pick)
	for pair in [["ID", user], ["Password", pw], ["Server", server]]:
		var l := UI.label(pair[0], 17, Color(0.93, 0.82, 0.6))
		l.custom_minimum_size.x = 88
		grid.add_child(l)
		grid.add_child(pair[1])
	user.text_submitted.connect(func(_t): pw.grab_focus())
	pw.text_submitted.connect(func(_t): do_connect())
	# Connect / Exit under the box
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 18)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.set_anchors_preset(Control.PRESET_CENTER)
	row.offset_left = -200
	row.offset_right = 200
	row.offset_top = 106
	row.offset_bottom = 148
	add_child(row)
	connect_btn = _gold_button("Connect")
	connect_btn.pressed.connect(do_connect)
	row.add_child(connect_btn)
	exit_btn = _gold_button("Exit")
	exit_btn.pressed.connect(do_exit)
	row.add_child(exit_btn)
	dialog = MessageBox.new()
	dialog.name = "MessageBox"
	add_child(dialog)


func _fill(c: Control) -> void:
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.offset_top = BAND
	c.offset_bottom = -BAND


func _gold_button(text: String) -> Button:
	var b := Button.new()
	b.name = text
	b.text = text
	b.custom_minimum_size = Vector2(150, 40)
	b.focus_mode = Control.FOCUS_NONE
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var n := StyleBoxFlat.new()
	n.bg_color = Color(0.13, 0.07, 0.03, 0.95)
	n.border_color = Color(0.78, 0.6, 0.3)
	n.set_border_width_all(2)
	var h := n.duplicate()
	h.bg_color = Color(0.3, 0.17, 0.06, 0.98)
	h.border_color = Color(1.0, 0.86, 0.5)
	var p := n.duplicate()
	p.bg_color = Color(0.45, 0.25, 0.06)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", h)
	b.add_theme_stylebox_override("pressed", p)
	b.add_theme_stylebox_override("disabled", n)
	b.add_theme_font_override("font", UI.title_font)
	b.add_theme_font_size_override("font_size", 19)
	b.add_theme_color_override("font_color", Color(0.98, 0.82, 0.45))
	b.add_theme_color_override("font_hover_color", Color(1, 0.95, 0.75))
	return b


func _vignette() -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = """
shader_type canvas_item;
void fragment() {
	float d = length((UV - 0.5) * vec2(1.0, 0.8));
	COLOR = vec4(0.0, 0.0, 0.0, smoothstep(0.35, 0.85, d) * 0.75);
}
"""
	var m := ShaderMaterial.new()
	m.shader = sh
	return m


func _remembered() -> String:
	var f := FileAccess.open("user://remember.txt", FileAccess.READ) if FileAccess.file_exists("user://remember.txt") else null
	return f.get_as_text().strip_edges() if f else ""


# ------------------------------------------------------------------ actions
func do_connect() -> void:
	if _busy or dialog.visible:
		return
	Sound.play("click")
	var s: Dictionary = Game.SERVERS[server.selected]
	if s.status == "offline":
		dialog.open("%s is under maintenance. Please try again later." % s.name)
		return
	if s.status == "full":
		dialog.open("%s is full. Please choose another server." % s.name)
		return
	_busy = true
	connect_btn.disabled = true
	await get_tree().create_timer(0.4).timeout
	var err := Game.login(user.text, pw.text)
	pw.text = ""                       # never keep the password around
	_busy = false
	connect_btn.disabled = false
	if err != "":
		dialog.open(err, pw)
		return
	var f := FileAccess.open("user://remember.txt", FileAccess.WRITE)
	if f:
		f.store_string(Game.account)
	enter_realm(s)


## Signed in: open the realm and go on to the characters (or to a
## multiplayer server's own sign-in).
func enter_realm(s: Dictionary) -> void:
	Settings.set_value("net", "last_realm", s.id)
	var addr := String(Settings.get_value("net", "address", "")).strip_edges()
	if addr != "":
		Game.server = s
		Game.menu_start = "netlogin"
	else:
		Game.select_server(s)
	# a "connecting" curtain while the character screen loads
	var cur := ColorRect.new()
	cur.name = "Curtain"
	cur.color = Color(0, 0, 0, 0.0)
	cur.set_anchors_preset(Control.PRESET_FULL_RECT)
	cur.mouse_filter = Control.MOUSE_FILTER_STOP
	var l := UI.label(UI.t("Connecting to %s…") % s.name, 26, Color(0.95, 0.85, 0.6), true)
	l.set_anchors_preset(Control.PRESET_CENTER)
	l.offset_left = -300
	l.offset_right = 300
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cur.add_child(l)
	add_child(cur)
	await cur.create_tween().tween_property(cur, "color:a", 0.85, 0.35).finished
	ResourceLoader.load_threaded_request(MAIN_SCENE)
	while ResourceLoader.load_threaded_get_status(MAIN_SCENE) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		await get_tree().process_frame
	var packed = ResourceLoader.load_threaded_get(MAIN_SCENE)
	if packed is PackedScene:
		get_tree().change_scene_to_packed(packed)
	else:
		get_tree().change_scene_to_file(MAIN_SCENE)


func do_exit() -> void:
	Sound.play("click")
	if quit_hook.is_valid():
		quit_hook.call()
		return
	get_tree().quit()


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ESCAPE and not dialog.visible:
		do_exit()


# ------------------------------------------------------------------ drawn parts
## The black bands top and bottom with their gold trim and the CONNECT title.
class Bands extends Control:
	func _draw() -> void:
		var b := ConnectScreen.BAND
		var g := Color(0.85, 0.66, 0.32)
		var gd := Color(0.45, 0.32, 0.14)
		draw_rect(Rect2(0, 0, size.x, b), Color(0.02, 0.015, 0.01))
		draw_rect(Rect2(0, size.y - b, size.x, b), Color(0.02, 0.015, 0.01))
		for y in [b - 1.0, size.y - b]:
			draw_line(Vector2(0, y), Vector2(size.x, y), g, 2.0)
		for y in [b - 7.0, size.y - b + 6.0]:
			draw_line(Vector2(0, y), Vector2(size.x, y), gd, 1.0)
		# frame on the picture
		draw_rect(Rect2(10, b + 8, size.x - 20, size.y - 2 * b - 16), Color(g, 0.6), false, 1.5)
		# diamond ornaments in the middle of each trim
		for y in [b - 1.0, size.y - b]:
			var c := Vector2(size.x / 2.0, y)
			draw_colored_polygon(PackedVector2Array([c + Vector2(0, -12), c + Vector2(16, 0), c + Vector2(0, 12), c + Vector2(-16, 0)]), g)
			draw_colored_polygon(PackedVector2Array([c + Vector2(0, -6), c + Vector2(8, 0), c + Vector2(0, 6), c + Vector2(-8, 0)]), Color(0.08, 0.05, 0.02))
			for s in [-1.0, 1.0]:
				draw_circle(c + Vector2(s * 34, 0), 3.5, g)
				draw_line(c + Vector2(s * 44, 0), c + Vector2(s * 180, 0), Color(1, 0.9, 0.6), 2.5)
		# corner swirls bottom left / right
		for sx in [1.0, -1.0]:
			var o := Vector2(40.0 if sx > 0 else size.x - 40.0, size.y - b / 2.0)
			draw_arc(o, 18, 0, TAU, 32, gd, 2.0)
			draw_arc(o, 10, PI * 0.2, PI * 1.7, 24, g, 2.0)
		var f: Font = UI.title_font
		draw_string_outline(f, Vector2(34, b - 22), "CONNECT", HORIZONTAL_ALIGNMENT_LEFT, -1, 30, 4, Color(0, 0, 0))
		draw_string(f, Vector2(34, b - 22), "CONNECT", HORIZONTAL_ALIGNMENT_LEFT, -1, 30, Color(0.93, 0.88, 0.78))


## A modal message box: a red ✕ sign, the message and OK.
class MessageBox extends Control:
	var text: Label
	var ok: Button
	var _focus_after: Control

	func _init() -> void:
		visible = false
		set_anchors_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_STOP
		var dim := ColorRect.new()
		dim.color = Color(0, 0, 0, 0.45)
		dim.set_anchors_preset(Control.PRESET_FULL_RECT)
		add_child(dim)
		var p := PanelContainer.new()
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.08, 0.05, 0.03, 0.98)
		sb.border_color = Color(0.85, 0.66, 0.32)
		sb.set_border_width_all(2)
		sb.shadow_color = Color(0, 0, 0, 0.7)
		sb.shadow_size = 20
		for side in ["left", "right", "top", "bottom"]:
			sb.set("content_margin_" + side, 20)
		p.add_theme_stylebox_override("panel", sb)
		p.set_anchors_preset(Control.PRESET_CENTER)
		p.offset_left = -330
		p.offset_right = 330
		p.offset_top = -110
		p.offset_bottom = 110
		add_child(p)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 16)
		p.add_child(v)
		var t := UI.label("Jade Caravan Online", 18, Color(0.93, 0.82, 0.6), true)
		v.add_child(t)
		var h := HBoxContainer.new()
		h.add_theme_constant_override("separation", 18)
		v.add_child(h)
		var icon := ErrorIcon.new()
		icon.custom_minimum_size = Vector2(52, 52)
		h.add_child(icon)
		text = UI.wrap("", 18, Color(0.95, 0.9, 0.82))
		text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		text.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		h.add_child(text)
		ok = Button.new()
		ok.name = "OK"
		ok.text = "OK"
		ok.custom_minimum_size = Vector2(120, 36)
		ok.size_flags_horizontal = Control.SIZE_SHRINK_END
		ok.pressed.connect(close)
		v.add_child(ok)

	func open(msg: String, focus_after: Control = null) -> void:
		Sound.play("click", 0.7)
		text.text = msg
		_focus_after = focus_after
		visible = true
		ok.grab_focus()

	func close() -> void:
		visible = false
		if _focus_after and is_instance_valid(_focus_after):
			_focus_after.grab_focus()

	func _gui_input(e: InputEvent) -> void:
		accept_event()

	func _unhandled_key_input(e: InputEvent) -> void:
		if visible and e.pressed and (e.keycode == KEY_ESCAPE or e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER):
			close()
			get_viewport().set_input_as_handled()


class ErrorIcon extends Control:
	func _draw() -> void:
		var c := size / 2.0
		var r := minf(size.x, size.y) / 2.0 - 1.0
		draw_circle(c, r, Color(0.55, 0.06, 0.04))
		draw_circle(c, r - 2.5, Color(0.82, 0.16, 0.1))
		draw_circle(c + Vector2(-r * 0.2, -r * 0.25), r * 0.55, Color(1, 0.5, 0.4, 0.25))
		var k := r * 0.42
		draw_line(c + Vector2(-k, -k), c + Vector2(k, k), Color.WHITE, 5.0)
		draw_line(c + Vector2(k, -k), c + Vector2(-k, k), Color.WHITE, 5.0)
