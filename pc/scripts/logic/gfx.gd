class_name Gfx
## Graphics quality: Low / Medium / High / Ultra, chosen once from the graphics
## card (integrated or software GPU -> Low; Ultra is never picked
## automatically) and changeable in the system menu (Esc).
## Ultra adds on top of High: SDFGI global illumination, SSIL, volumetric fog
## with sun shafts, HDR bloom on emissive effects, TAA, longer
## and softer (PCSS) shadows, a colour-grading LUT, optional depth of field and
## richer character / weapon materials (rim light, clearcoat metal, skin
## subsurface scattering).
## Saved in user://settings.cfg. Applies to the window's viewport (resolution
## scale with FSR, anti-aliasing, frame cap), the world's environment (SSAO,
## glow), the sun's shadows, the vegetation and NPC draw distances.

const LEVELS := ["Low", "Medium", "High", "Ultra"]
const ULTRA := 3
const CFG := "user://settings.cfg"

static var _level := -1


## 0 Low, 1 Medium, 2 High, 3 Ultra.
static func level() -> int:
	if _level < 0:
		var cf := ConfigFile.new()
		if cf.load(CFG) == OK and cf.has_section_key("gfx", "level"):
			_level = clampi(int(cf.get_value("gfx", "level")), 0, ULTRA)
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
	_level = clampi(l, 0, ULTRA)
	var cf := ConfigFile.new()
	cf.load(CFG)
	cf.set_value("gfx", "level", _level)
	cf.save(CFG)


static func ultra() -> bool:
	return level() == ULTRA


## Depth of field (Ultra only, off by default): distant scenery softly blurred.
static func dof() -> bool:
	var cf := ConfigFile.new()
	return cf.load(CFG) == OK and bool(cf.get_value("gfx", "dof", false))


static func set_dof(on: bool) -> void:
	var cf := ConfigFile.new()
	cf.load(CFG)
	cf.set_value("gfx", "dof", on)
	cf.save(CFG)


## Window-wide settings (call once at start and after a change).
static func apply_viewport(vp: Viewport) -> void:
	var l := level()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if l == 0 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = [0.67, 0.9, 1.0, 1.0][l]
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_DISABLED, Viewport.MSAA_4X, Viewport.MSAA_4X][l]
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if l >= 2 else Viewport.SCREEN_SPACE_AA_FXAA
	# Ultra: temporal AA on top of MSAA (smooth foliage, thin edges, specular)
	vp.use_taa = l == ULTRA
	vp.mesh_lod_threshold = [4.0, 2.0, 1.0, 0.75][l]
	Engine.max_fps = [60, 75, 0, 0][l]
	# a slow frame runs at most this many physics steps to catch up (more
	# would make the next frame slower still: the frame rate spirals down)
	Engine.max_physics_steps_per_frame = [3, 4, 8, 8][l]
	RenderingServer.directional_shadow_atlas_set_size([1024, 2048, 4096, 8192][l], true)
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_HARD,
		RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_HIGH,
		RenderingServer.SHADOW_QUALITY_SOFT_ULTRA][l])
	RenderingServer.positional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_HARD,
		RenderingServer.SHADOW_QUALITY_SOFT_VERY_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		RenderingServer.SHADOW_QUALITY_SOFT_HIGH][l])


## The sky's reflection / ambient map: small and refreshed a slice per frame
## on Low (a full re-filter is one of the most expensive passes on an
## integrated GPU).
static func apply_sky(sky: Sky) -> void:
	if sky == null:
		return
	var l := level()
	sky.radiance_size = [Sky.RADIANCE_SIZE_32, Sky.RADIANCE_SIZE_128, Sky.RADIANCE_SIZE_256, Sky.RADIANCE_SIZE_256][l]
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL if l == 0 else Sky.PROCESS_MODE_AUTOMATIC


## The scene's own look (set by whoever built the environment) is kept in a
## meta on first use, so leaving Ultra restores it exactly.
const _ENV_KEYS := ["glow_intensity", "glow_bloom", "glow_hdr_threshold", "glow_hdr_scale",
	"glow_blend_mode", "adjustment_saturation", "adjustment_contrast", "adjustment_brightness",
	"adjustment_color_correction", "fog_density", "tonemap_white", "tonemap_exposure"]


static func apply_env(env: Environment) -> void:
	var l := level()
	var u := l == ULTRA
	if not env.has_meta("gfx_base"):
		var b := {}
		for k in _ENV_KEYS:
			b[k] = env.get(k)
		var lv := []
		for i in 7:
			lv.append(env.get_glow_level(i))
		b.levels = lv
		env.set_meta("gfx_base", b)
	var base: Dictionary = env.get_meta("gfx_base")
	for k in _ENV_KEYS:
		env.set(k, base[k])
	for i in 7:
		env.set_glow_level(i, base.levels[i])
	env.ssao_enabled = l >= 2
	env.glow_enabled = l >= 1
	env.ssr_enabled = false
	# 1. lighting: real-time global illumination, indirect light, volumetric fog
	env.sdfgi_enabled = u
	env.ssil_enabled = u
	env.volumetric_fog_enabled = u
	if u:
		# SDFGI tuned for the open heightfield world: with small cells, occlusion
		# and strong bounce feedback the probes leaked into bright blotches on
		# the ground. Coarser, flatter cells and larger biases keep the bounce
		# light even (checked side by side on the city square at 16:30).
		env.sdfgi_use_occlusion = false
		env.sdfgi_cascades = 4
		env.sdfgi_min_cell_size = 1.0
		env.sdfgi_y_scale = Environment.SDFGI_Y_SCALE_50_PERCENT
		env.sdfgi_probe_bias = 2.0
		env.sdfgi_normal_bias = 2.0
		env.sdfgi_energy = 0.7
		env.sdfgi_bounce_feedback = 0.2
		env.ssil_radius = 2.5
		env.ssil_intensity = 0.35
		env.ssao_intensity = 2.2
		env.ssao_detail = 0.6
		env.volumetric_fog_density = 0.0011
		env.volumetric_fog_albedo = Color(0.85, 0.82, 0.76)
		env.volumetric_fog_anisotropy = 0.65          # forward scatter: sun shafts
		env.volumetric_fog_length = 140.0
		env.volumetric_fog_detail_spread = 2.0
		env.volumetric_fog_ambient_inject = 0.05
		env.volumetric_fog_sky_affect = 0.0
		env.volumetric_fog_temporal_reprojection_enabled = true
		env.fog_density = float(base.fog_density) * 0.85   # the volume carries part of it
		# 2. HDR bloom: only what is brighter than white (emissive effects,
		# infusions, lanterns, enhanced weapons) blooms, wide and soft
		env.glow_hdr_threshold = 1.15
		env.glow_hdr_scale = 1.6
		env.glow_intensity = float(base.glow_intensity) * 1.1
		env.glow_bloom = 0.0
		env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
		for i in 7:
			env.set_glow_level(i, [0.0, 0.55, 1.0, 0.85, 0.6, 0.35, 0.0][i])
		# 5. colour grading: warm highlights, cool shadows (3D LUT)
		env.adjustment_enabled = true
		env.adjustment_saturation = float(base.adjustment_saturation) * 1.04
		env.adjustment_contrast = float(base.adjustment_contrast) * 1.03
		env.adjustment_color_correction = grade_lut()


## Ultra camera: the optional depth of field (null otherwise). Auto exposure
## was tried and left out: with the day / night cycle it turned dusk into
## daylight and lit the night, so the exposure stays fixed as on High.
static func camera_attributes() -> CameraAttributes:
	if not ultra() or not dof():
		return null
	var ca := CameraAttributesPractical.new()
	ca.auto_exposure_enabled = false
	ca.dof_blur_far_enabled = true
	ca.dof_blur_far_distance = 90.0
	ca.dof_blur_far_transition = 70.0
	ca.dof_blur_amount = 0.06
	return ca


static var _lut: ImageTexture3D


## A 17³ colour-grading LUT: a gentle teal-and-amber split tone that keeps
## skin and sand warm and pushes shadows slightly cool, plus a soft S-curve.
static func grade_lut() -> ImageTexture3D:
	if _lut:
		return _lut
	const N := 17
	var imgs: Array[Image] = []
	for z in N:
		var img := Image.create(N, N, false, Image.FORMAT_RGB8)
		for y in N:
			for x in N:
				var c := Color(x / float(N - 1), y / float(N - 1), z / float(N - 1))
				var lum := c.r * 0.2126 + c.g * 0.7152 + c.b * 0.0722
				var sh := clampf(1.0 - lum * 2.0, 0.0, 1.0)
				var hi := clampf(lum * 2.0 - 1.0, 0.0, 1.0)
				c.r += -0.025 * sh + 0.03 * hi
				c.g += 0.006 * sh + 0.012 * hi
				c.b += 0.03 * sh - 0.03 * hi
				for k in 3:
					var v: float = clampf(c[k], 0.0, 1.0)
					c[k] = lerpf(v, v * v * (3.0 - 2.0 * v), 0.18)
				img.set_pixel(x, y, c)
		imgs.append(img)
	_lut = ImageTexture3D.new()
	_lut.create(Image.FORMAT_RGB8, N, N, N, false, imgs)
	return _lut


static func apply_sun(sun: DirectionalLight3D) -> void:
	var l := level()
	# Low: one shadow map near the player (each split re-draws the scene)
	sun.directional_shadow_mode = [DirectionalLight3D.SHADOW_ORTHOGONAL, DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS,
		DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS, DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS][l]
	sun.directional_shadow_max_distance = [45.0, 140.0, 220.0, 420.0][l]
	sun.shadow_blur = [0.0, 1.0, 1.5, 1.2][l]
	# Ultra: soft contact-hardening shadows (PCSS) and sun shafts in the fog
	sun.light_angular_distance = 0.6 if l == ULTRA else 0.0
	sun.light_volumetric_fog_energy = 1.4 if l == ULTRA else 1.0
	sun.directional_shadow_fade_start = 0.85 if l == ULTRA else 0.8


## Distance multiplier for the vegetation (grass and flowers fade earlier).
static func veg_scale() -> float:
	return [0.45, 0.75, 1.0, 1.35][level()]


## NPCs farther from the player than this are hidden and not animated.
static func npc_range() -> float:
	return [45.0, 70.0, 110.0, 150.0][level()]


## How far the city's lantern lights reach the eye (0: lanterns glow but cast
## no light, the cheapest at night).
static func lantern_range() -> float:
	return [0.0, 50.0, 80.0, 120.0][level()]


# ------------------------------------------------------------------ materials
static var _mat_cache := {}


## Ultra character / weapon materials. `kind`: "skin", "hair", "cloth",
## "leather", "metal" (guessed from metallic / roughness when ""). Below Ultra
## the material comes back unchanged. Cached per source material.
static func dress(m: Material, kind := "") -> Material:
	if not ultra() or not m is BaseMaterial3D:
		return m
	var src := m as BaseMaterial3D
	if src.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED or src.blend_mode == BaseMaterial3D.BLEND_MODE_ADD:
		return m
	var key := "%d|%s" % [src.get_instance_id(), kind]
	if _mat_cache.has(key):
		return _mat_cache[key]
	if kind == "":
		kind = "metal" if src.metallic >= 0.5 else ("leather" if src.roughness >= 0.6 else "cloth")
	var d: BaseMaterial3D = src.duplicate()
	d.rim_enabled = true
	match kind:
		"skin":
			d.rim = 0.35
			d.rim_tint = 0.75
			d.subsurf_scatter_enabled = true
			d.subsurf_scatter_strength = 0.22
			d.subsurf_scatter_skin_mode = true
		"hair":
			d.rim = 0.55
			d.rim_tint = 0.6
			d.roughness = minf(d.roughness, 0.55)
		"metal":
			d.rim = 0.25
			d.rim_tint = 0.2
			d.metallic = maxf(d.metallic, 0.75)
			d.metallic_specular = 0.75
			d.roughness = clampf(d.roughness * 0.8, 0.15, 0.6)
			d.clearcoat_enabled = true
			d.clearcoat = 0.35
			d.clearcoat_roughness = 0.25
		"leather":
			d.rim = 0.3
			d.rim_tint = 0.45
			d.metallic_specular = 0.35
			d.roughness = clampf(d.roughness * 0.92, 0.45, 0.9)
		_:
			d.rim = 0.4
			d.rim_tint = 0.55
	_mat_cache[key] = d
	return d
