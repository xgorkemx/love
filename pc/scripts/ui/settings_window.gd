class_name SettingsWindow
extends PanelContainer
## Settings (Esc → Settings): Audio volumes, Video (graphics level, window,
## resolution, vsync, FPS counter, depth of field) and Controls (rebind keys).
## Every change applies at once and is saved in user://settings.cfg.

signal gfx_changed
signal closed

var _tabs: TabContainer
var _keys_box: VBoxContainer
var _wait_action := ""          # the action waiting for a new key
var _key_buttons := {}
var _msg: Label
var _fps_toggle: CheckButton
var _scale_opt: OptionButton


func setup() -> void:
	name = "SettingsWindow"
	visible = false
	add_theme_stylebox_override("panel", UI.panel_box(0.96))
	custom_minimum_size = Vector2(520, 0)
	var v := UI.vbox(8)
	add_child(v)
	var bar := UI.hbox(8)
	var t := UI.label("Settings", 22, UI.GOLD, true)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(t)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(28, 28)
	x.pressed.connect(close)
	bar.add_child(x)
	v.add_child(bar)
	_tabs = TabContainer.new()
	_tabs.custom_minimum_size = Vector2(500, 430)
	v.add_child(_tabs)
	_tabs.add_child(_audio_tab())
	_tabs.add_child(_video_tab())
	_tabs.add_child(_controls_tab())
	_msg = UI.label("", 13, UI.MUTED)
	v.add_child(_msg)


func open() -> void:
	visible = true
	_refresh_keys()
	_sync_scale()
	reset_size()
	var vp := get_viewport_rect().size
	position = ((vp - size) / 2.0).floor().max(Vector2(8, 8))


## Show the interface size that is in use (it can change outside this window).
func _sync_scale() -> void:
	if _scale_opt == null:
		return
	for i in Settings.UI_SCALES.size():
		if is_equal_approx(Settings.UI_SCALES[i], Settings.ui_scale()):
			_scale_opt.selected = i


func close() -> void:
	_wait_action = ""
	visible = false
	closed.emit()


func _wrap(text: String, size: int, col: Color) -> Label:
	var l := UI.wrap(text, size, col)
	l.custom_minimum_size.x = 470
	return l


func _row(label: String, ctl: Control) -> HBoxContainer:
	var h := UI.hbox(10)
	var l := UI.label(label, 15, UI.TEXT)
	l.custom_minimum_size.x = 190
	h.add_child(l)
	ctl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(ctl)
	return h


# ------------------------------------------------------------------ audio
func _audio_tab() -> Control:
	var v := UI.vbox(14)
	v.name = "Audio"
	for b in [["master", "Master volume"], ["music", "Music"], ["sfx", "Effects"], ["ambient", "Ambience"]]:
		var h := UI.hbox(8)
		var s := HSlider.new()
		s.min_value = 0
		s.max_value = 100
		s.step = 1
		s.value = roundi(Settings.volume(b[0]) * 100)
		s.custom_minimum_size.x = 220
		var val := UI.label("%d%%" % s.value, 14, UI.MUTED)
		val.custom_minimum_size.x = 48
		s.value_changed.connect(func(x: float):
			Settings.set_volume(b[0], x / 100.0)
			val.text = "%d%%" % x)
		s.drag_ended.connect(func(_c): if b[0] == "sfx" or b[0] == "master": Sound.play("click"))
		h.add_child(s)
		h.add_child(val)
		v.add_child(_row(b[1], h))
	v.add_child(_wrap("The music, ambience and effects are original sounds made for the game (tools/pc/build_sounds.py).", 12, UI.MUTED))
	return v


# ------------------------------------------------------------------ video
func _video_tab() -> Control:
	var v := UI.vbox(12)
	v.name = "Video"
	var q := OptionButton.new()
	for i in Gfx.LEVELS.size():
		q.add_item(Gfx.LEVELS[i], i)
	q.selected = Gfx.level()
	q.tooltip_text = "Low: older or laptop PCs.  Medium: balanced.  High: full quality.\nUltra: strong graphics cards (global illumination, volumetric fog, HDR bloom, TAA)."
	var dof := CheckButton.new()
	dof.text = "Depth of field (Ultra)"
	dof.button_pressed = Gfx.dof()
	dof.disabled = not Gfx.ultra()
	q.item_selected.connect(func(i: int):
		Gfx.set_level(i)
		dof.disabled = not Gfx.ultra()
		gfx_changed.emit()
		_msg.text = UI.t("Graphics quality: %s.") % Gfx.level_name())
	dof.toggled.connect(func(on: bool):
		Gfx.set_dof(on)
		gfx_changed.emit())
	v.add_child(_row("Graphics quality", q))
	v.add_child(_row("", dof))
	var wm := OptionButton.new()
	for i in Settings.WINDOW_MODES.size():
		wm.add_item(Settings.WINDOW_MODES[i], i)
	wm.selected = Settings.window_mode()
	var res := OptionButton.new()
	var cur := Settings.resolution()
	for i in Settings.RESOLUTIONS.size():
		var r: Vector2i = Settings.RESOLUTIONS[i]
		res.add_item("%d × %d" % [r.x, r.y], i)
		if r == cur:
			res.selected = i
	res.disabled = Settings.window_mode() != 0
	wm.item_selected.connect(func(i: int):
		Settings.set_value("video", "window_mode", i)
		res.disabled = i != 0
		Settings.apply_video())
	res.item_selected.connect(func(i: int):
		Settings.set_value("video", "resolution", Settings.RESOLUTIONS[i])
		Settings.apply_video())
	v.add_child(_row("Window", wm))
	v.add_child(_row("Resolution (windowed)", res))
	var vs := CheckButton.new()
	vs.button_pressed = Settings.vsync()
	vs.toggled.connect(func(on: bool):
		Settings.set_value("video", "vsync", on)
		Settings.apply_video())
	v.add_child(_row("Vertical sync", vs))
	_fps_toggle = CheckButton.new()
	_fps_toggle.button_pressed = Settings.show_fps()
	_fps_toggle.toggled.connect(func(on: bool): Settings.set_value("video", "show_fps", on))
	v.add_child(_row("Show FPS counter", _fps_toggle))
	var us := OptionButton.new()
	_scale_opt = us
	for i in Settings.UI_SCALES.size():
		us.add_item("%d %%" % roundi(Settings.UI_SCALES[i] * 100.0), i)
	_sync_scale()
	us.tooltip_text = "Size of the text, windows and HUD (the 3D view is not changed)."
	us.item_selected.connect(func(i: int):
		Settings.set_value("video", "ui_scale", Settings.UI_SCALES[i])
		Settings.apply_ui_scale()
		_msg.text = UI.t("Interface size: %d %%.") % roundi(Settings.UI_SCALES[i] * 100.0))
	v.add_child(_row("Interface size", us))
	var lang := OptionButton.new()
	lang.auto_translate_mode = Node.AUTO_TRANSLATE_MODE_DISABLED      # each language in its own name
	for i in Settings.LANGUAGES.size():
		lang.add_item(Settings.LANGUAGES[i][1], i)
		if Settings.LANGUAGES[i][0] == Settings.language():
			lang.selected = i
	lang.tooltip_text = "Language of the menus and windows. Item, skill and quest names stay in English."
	lang.item_selected.connect(func(i: int):
		Settings.set_language(Settings.LANGUAGES[i][0])
		_msg.text = UI.t("Language: %s. Some texts change when the game is next started.") % Settings.LANGUAGES[i][1])
	v.add_child(_row("Language", lang))
	var places := UI.button("Reset", func():
		GameWindow.reset_all()
		_msg.text = "Window places forgotten.", 110)
	places.tooltip_text = "Windows open where you left them. Reset: back to their first places."
	places.size_flags_horizontal = Control.SIZE_SHRINK_END
	v.add_child(_row("Window places", places))
	return v


# ------------------------------------------------------------------ controls
func _controls_tab() -> Control:
	var outer := UI.vbox(8)
	outer.name = "Controls"
	outer.add_child(_wrap("Click a key, then press the new one (Esc cancels). A key used by another action is swapped. Hotbar 1-0, Enter (chat) and Esc stay fixed.", 12, UI.MUTED))
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(480, 320)
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_keys_box = UI.vbox(4)
	_keys_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(_keys_box)
	outer.add_child(sc)
	for a in Keys.ACTIONS:
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(150, 28)
		b.pressed.connect(func():
			_wait_action = a[0]
			b.text = "Press a key…"
			_msg.text = UI.t("Press the new key for \"%s\".") % UI.t(a[1]))
		_key_buttons[a[0]] = b
		var r := _row(a[1], b)
		b.size_flags_horizontal = Control.SIZE_SHRINK_END
		_keys_box.add_child(r)
	outer.add_child(UI.button("Reset to defaults", func():
		Keys.reset()
		_refresh_keys()
		_msg.text = "Keys reset to the defaults.", 200))
	return outer


func _refresh_keys() -> void:
	for a in Keys.ACTIONS:
		if _key_buttons.has(a[0]):
			_key_buttons[a[0]].text = Keys.name_of(Keys.key(a[0]))


func _input(e: InputEvent) -> void:
	if _wait_action == "" or not visible or not e is InputEventKey or not e.pressed or e.echo:
		return
	get_viewport().set_input_as_handled()
	var act := _wait_action
	_wait_action = ""
	if e.keycode == KEY_ESCAPE:
		_msg.text = "Cancelled."
		_refresh_keys()
		return
	var k: int = e.keycode
	if k in [KEY_ENTER, KEY_KP_ENTER] or (k >= KEY_0 and k <= KEY_9):
		_msg.text = UI.t("%s is reserved (chat / hotbar).") % Keys.name_of(k)
		_refresh_keys()
		return
	var swapped := Keys.bind(act, k)
	_refresh_keys()
	var label := ""
	for a in Keys.ACTIONS:
		if a[0] == swapped:
			label = a[1]
	_msg.text = UI.t("%s bound.") % Keys.name_of(k) + (" \"%s\" took the old key." % label if swapped != "" else "")
