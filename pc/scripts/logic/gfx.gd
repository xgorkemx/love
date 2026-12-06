class_name Gfx
## Graphics quality: Low / Medium / High, chosen once from the graphics card
## (integrated or software GPU -> Low) and changeable in the system menu (Esc).
## Saved in user://settings.cfg. Applies to the window's viewport (resolution
## scale with FSR, anti-aliasing, frame cap), the world's environment (SSAO,
## glow), the sun's shadows, the vegetation and NPC draw distances.

const LEVELS := ["Low", "Medium", "High"]
const CFG := "user://settings.cfg"

static var _level := -1


## 0 Low, 1 Medium, 2 High.
static func level() -> int:
	if _level < 0:
		var cf := ConfigFile.new()
		if cf.load(CFG) == OK and cf.has_section_key("gfx", "level"):
			_level = clampi(int(cf.get_value("gfx", "level")), 0, 2)
		else:
			_level = detect()
	return _level


static func level_name() -> String:
	return LEVELS[level()]


## A guess from the graphics card: integrated / software / unknown -> Low,
## discrete with little memory -> Medium, otherwise High.
static func detect() -> int:
	var t := RenderingServer.get_video_adapter_type()
	if t == RenderingDevice.DEVICE_TYPE_DISCRETE_GPU:
		var name := RenderingServer.get_video_adapter_name().to_lower()
		for weak in ["gt 7", "gt 10", "gtx 7", "gtx 9", "mx", "r7", "rx 5", "hd 7"]:
			if name.contains(weak):
				return 1
		return 2
	if t == RenderingDevice.DEVICE_TYPE_VIRTUAL_GPU:
		return 1
	return 0


static func set_level(l: int) -> void:
	_level = clampi(l, 0, 2)
	var cf := ConfigFile.new()
	cf.load(CFG)
	cf.set_value("gfx", "level", _level)
	cf.save(CFG)


## Window-wide settings (call once at start and after a change).
static func apply_viewport(vp: Viewport) -> void:
	var l := level()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if l == 0 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = [0.72, 0.9, 1.0][l]
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_DISABLED, Viewport.MSAA_4X][l]
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if l == 2 else Viewport.SCREEN_SPACE_AA_FXAA
	vp.mesh_lod_threshold = [4.0, 2.0, 1.0][l]
	Engine.max_fps = [60, 75, 0][l]
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 4096][l], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_HARD,
		RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_HIGH][l])
	RenderingServer.positional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_HARD,
		RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW][l])


static func apply_env(env: Environment) -> void:
	var l := level()
	env.ssao_enabled = l == 2
	env.glow_enabled = l >= 1
	env.sdfgi_enabled = false
	env.ssil_enabled = false
	env.ssr_enabled = false


static func apply_sun(sun: DirectionalLight3D) -> void:
	var l := level()
	sun.directional_shadow_mode = [DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS, DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS,
		DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS][l]
	sun.directional_shadow_max_distance = [70.0, 140.0, 220.0][l]
	sun.shadow_blur = [0.0, 1.0, 1.5][l]


## Distance multiplier for the vegetation (grass and flowers fade earlier).
static func veg_scale() -> float:
	return [0.45, 0.75, 1.0][level()]


## NPCs farther from the player than this are hidden and not animated.
static func npc_range() -> float:
	return [45.0, 70.0, 110.0][level()]


## How far the city's lantern lights reach the eye (0: lanterns glow but cast
## no light, the cheapest at night).
static func lantern_range() -> float:
	return [0.0, 50.0, 80.0][level()]
