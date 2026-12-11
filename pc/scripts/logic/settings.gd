class_name Settings
## Player settings, saved in user://settings.cfg next to the graphics level:
##   [audio] master / music / sfx / ambient volumes (0..1 slider positions;
##           the bus gain is the square of it, see Sound.apply_volumes),
##   [video] window mode, resolution, vsync, FPS counter, UI scale,
##   [general] language of the interface,
##   [windows] where each window was left (GameWindow),
##   [keys]  the rebindable keys (see Keys).

const CFG := "user://settings.cfg"
const WINDOW_MODES := ["Windowed", "Borderless", "Fullscreen"]
const RESOLUTIONS := [Vector2i(1280, 720), Vector2i(1366, 768), Vector2i(1600, 900),
	Vector2i(1920, 1080), Vector2i(2560, 1440), Vector2i(3840, 2160)]
const AUDIO_DEFAULTS := {"master": 0.9, "music": 0.7, "sfx": 0.9, "ambient": 0.75}
const AUDIO_CURVE := 2                # 1: slider = gain (old files), 2: gain = slider²
const UI_SCALES := [0.9, 1.0, 1.1, 1.25, 1.4, 1.5]
const LANGUAGES := [["en", "English"], ["tr", "Türkçe"]]      # locale, its own name

static var _cf: ConfigFile


static func _file() -> ConfigFile:
	if _cf == null:
		_cf = ConfigFile.new()
		_cf.load(CFG)
		_migrate_audio()
	return _cf


## Files from before the squared volume curve stored the gain itself: move
## each slider to the square root, so every volume sounds exactly as before.
static func _migrate_audio() -> void:
	if int(_cf.get_value("audio", "curve", 1)) >= AUDIO_CURVE:
		return
	var changed := false
	for b in AUDIO_DEFAULTS:
		if _cf.has_section_key("audio", b):
			_cf.set_value("audio", b, sqrt(clampf(float(_cf.get_value("audio", b)), 0.0, 1.0)))
			changed = true
	if changed:
		_cf.set_value("audio", "curve", AUDIO_CURVE)
		_cf.save(CFG)


static func get_value(section: String, key: String, default: Variant) -> Variant:
	return _file().get_value(section, key, default)


static func set_value(section: String, key: String, v: Variant) -> void:
	# re-read first: the graphics level (Gfx) writes the same file
	var cf := ConfigFile.new()
	cf.load(CFG)
	cf.set_value(section, key, v)
	cf.save(CFG)
	_cf = cf


## Remove a whole section (the remembered window places, say).
static func erase_section(section: String) -> void:
	var cf := ConfigFile.new()
	cf.load(CFG)
	if cf.has_section(section):
		cf.erase_section(section)
		cf.save(CFG)
	_cf = cf


# ------------------------------------------------------------------ audio
static func volume(bus: String) -> float:
	return clampf(float(get_value("audio", bus, AUDIO_DEFAULTS.get(bus, 1.0))), 0.0, 1.0)


static func set_volume(bus: String, v: float) -> void:
	set_value("audio", bus, clampf(v, 0.0, 1.0))
	set_value("audio", "curve", AUDIO_CURVE)
	Sound.apply_volumes()


# ------------------------------------------------------------------ video
static func window_mode() -> int:
	return clampi(int(get_value("video", "window_mode", 1)), 0, WINDOW_MODES.size() - 1)   # default: full screen (borderless)


static func resolution() -> Vector2i:
	var r = get_value("video", "resolution", Vector2i(1600, 900))
	return r if r is Vector2i else Vector2i(1600, 900)


static func vsync() -> bool:
	return bool(get_value("video", "vsync", true))


static func show_fps() -> bool:
	return bool(get_value("video", "show_fps", false))


## Size of the whole interface (text, windows, HUD): 0.9 to 1.5 of the
## 1600×900 layout. The 3D view is not affected.
static func ui_scale() -> float:
	return clampf(float(get_value("video", "ui_scale", 1.0)), 0.9, 1.5)


static func apply_ui_scale() -> void:
	var tree := Engine.get_main_loop() as SceneTree
	if tree and tree.root:
		tree.root.content_scale_factor = ui_scale()


## The interface language: a locale of LANGUAGES ("en" unless chosen).
static func language() -> String:
	var l := String(get_value("general", "language", "en"))
	for e in LANGUAGES:
		if e[0] == l:
			return l
	return "en"


static func set_language(locale: String) -> void:
	set_value("general", "language", locale)
	apply_language()


static func apply_language() -> void:
	TranslationServer.set_locale(language())


## Apply the window mode / size / vsync (call at start and after a change).
static func apply_video() -> void:
	apply_ui_scale()
	apply_language()
	if DisplayServer.get_name() == "headless":
		return
	match window_mode():
		0:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
			DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, false)
			var r := resolution()
			var scr := DisplayServer.screen_get_usable_rect()
			r = Vector2i(mini(r.x, scr.size.x), mini(r.y, scr.size.y))
			DisplayServer.window_set_size(r)
			DisplayServer.window_set_position(scr.position + (scr.size - r) / 2)
		1:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		2:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if vsync() else DisplayServer.VSYNC_DISABLED)
