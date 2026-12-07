class_name Settings
## Player settings, saved in user://settings.cfg next to the graphics level:
##   [audio] master / music / sfx / ambient volumes (0..1),
##   [video] window mode, resolution, vsync, FPS counter,
##   [keys]  the rebindable keys (see Keys).

const CFG := "user://settings.cfg"
const WINDOW_MODES := ["Windowed", "Borderless", "Fullscreen"]
const RESOLUTIONS := [Vector2i(1280, 720), Vector2i(1366, 768), Vector2i(1600, 900),
	Vector2i(1920, 1080), Vector2i(2560, 1440), Vector2i(3840, 2160)]
const AUDIO_DEFAULTS := {"master": 0.8, "music": 0.5, "sfx": 0.8, "ambient": 0.6}

static var _cf: ConfigFile


static func _file() -> ConfigFile:
	if _cf == null:
		_cf = ConfigFile.new()
		_cf.load(CFG)
	return _cf


static func get_value(section: String, key: String, default: Variant) -> Variant:
	return _file().get_value(section, key, default)


static func set_value(section: String, key: String, v: Variant) -> void:
	# re-read first: the graphics level (Gfx) writes the same file
	var cf := ConfigFile.new()
	cf.load(CFG)
	cf.set_value(section, key, v)
	cf.save(CFG)
	_cf = cf


# ------------------------------------------------------------------ audio
static func volume(bus: String) -> float:
	return clampf(float(get_value("audio", bus, AUDIO_DEFAULTS.get(bus, 1.0))), 0.0, 1.0)


static func set_volume(bus: String, v: float) -> void:
	set_value("audio", bus, clampf(v, 0.0, 1.0))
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


## Apply the window mode / size / vsync (call at start and after a change).
static func apply_video() -> void:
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
