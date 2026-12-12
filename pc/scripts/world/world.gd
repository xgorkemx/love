extends Node3D
## The playable region around Dunhuang Gate: terrain, city, river and bridge,
## vegetation, day/night, monster spawn zones, NPCs, the player and the HUD.

const DAY_MINUTES := 24.0          # real minutes per in-game day

## Spawn zones: monster key, centre (x, z), radius, count.
const SPAWNS := [
	["boar", Vector2(215, -60), 55.0, 9],
	["fox", Vector2(205, 150), 50.0, 7],
	["boar", Vector2(180, 230), 40.0, 5],
	["jackal", Vector2(-250, 60), 60.0, 8],
	["jackal", Vector2(-260, -110), 45.0, 6],
	["bandit", Vector2(40, 360), 45.0, 6],
	["banditArcher", Vector2(-10, 380), 40.0, 4],
	["wolf", Vector2(-120, -300), 55.0, 7],
	["wolf", Vector2(150, -310), 50.0, 6],
	["crawler", Vector2(-330, -25), 35.0, 5],
	["pineSpider", Vector2(30, -340), 35.0, 5],
	["oldTusk", Vector2(230, -200), 4.0, 1],
	# Lv 13-18: Kelan sands (far west), Ashen thicket (far east, past the river)
	["scorpion", Vector2(-440, 130), 45.0, 7],
	["sandGuardian", Vector2(-440, -80), 40.0, 5],
	["shadowWolf", Vector2(430, -180), 35.0, 7],
	["cultist", Vector2(462, -105), 30.0, 6],
	["moonfang", Vector2(480, -150), 4.0, 1],
	# Lv 19-25: the river marsh (east), the southern foothills, Redstone draw (south-west)
	["matriarch", Vector2(470, -215), 4.0, 1],
	["marshBoar", Vector2(430, 60), 40.0, 7],
	["reedStalker", Vector2(450, 170), 40.0, 7],
	["leopard", Vector2(160, 420), 35.0, 6],
	["passWarden", Vector2(250, 440), 28.0, 5],
	["colossus", Vector2(215, 480), 4.0, 1],
	["gorgeStalker", Vector2(-200, 420), 40.0, 6],
	["redScorpion", Vector2(-245, 335), 35.0, 6],
	# Lv 30-58: the plains round Constantinople, the hunting grounds of the
	# city's Lv 32, 42 and 52 gear: the north field is Lv 30-40, the south
	# field Lv 40-49, the east field Lv 50-58 (the levels are set for these
	# clients in tools/pc/export_logic.mjs); the Nightshade Ravine itself is
	# a quiet, dark passage
	["marauder", Vector2(1185, -300), 30.0, 6],
	["marauderArcher", Vector2(1220, -430), 24.0, 5],
	["caveSpider", Vector2(1345, -340), 30.0, 6],
	["redGolem", Vector2(1470, -300), 28.0, 5],
	["kasgar", Vector2(1460, -455), 4.0, 1],
	["rubbleGolem", Vector2(1475, -70), 28.0, 5],
	["plateauHyena", Vector2(1475, 110), 30.0, 6],
	["boneSoldier", Vector2(1460, 300), 30.0, 6],
	["ravineSpider", Vector2(1325, 345), 30.0, 6],
	["mineRaider", Vector2(1190, 320), 30.0, 6],
	["echoWyrm", Vector2(1300, 465), 4.0, 1],
	# Lv 44-60: the newer grounds on the same plains. South of the walls the
	# corsairs' camp (Lv 44-48) and the frost hollow (Lv 46-50), east of them
	# the ember field (Lv 51-55), north-east the magma scorpions (Lv 51-55),
	# and in the far south-east the Sun Altar: its guardians (Lv 56-60) round
	# the Celestial Colossus, the Lv 60 world boss (Outskirts builds the altar)
	["corsair", Vector2(1250, 212), 26.0, 6],
	["corsairGunner", Vector2(1312, 232), 20.0, 4],
	["captainVane", Vector2(1268, 262), 4.0, 1],
	["iceGolem", Vector2(1395, 212), 24.0, 5],
	["flameGolem", Vector2(1482, 205), 22.0, 5],
	["magmaScorpion", Vector2(1470, -185), 24.0, 5],
	["sunGuardian", Vector2(1446, 416), 22.0, 6],
	["sunColossus", Vector2(1476, 462), 4.0, 1],
]

const STREAM_NAMES := ["Pinewind Brook", "Willow Creek", "Ashen Run", "Dune Spring"]   # Terrain.STREAMS

const VENDOR_LAYER := 16           # market sellers: solid, but not clickable
const VENDOR_HATS := ["desert", "pirate", "winter", "pharaoh"]   # Item Mall hats a seller may wear
const NPC_LOOKS := {
	"guard": {"archetype": "eastern", "outfit": 1, "weapon": "jian", "offhand": "shield_round", "names": ["Gate Guard"],
		"equip": {"head": "shop_armor_head_2", "shoulders": "shop_armor_shoulders_2", "chest": "shop_armor_chest_2",
			"hands": "shop_armor_hands_2", "legs": "shop_armor_legs_2", "feet": "shop_armor_feet_2"}},
	"governor": {"archetype": "eastern", "outfit": 1, "weapon": "", "offhand": "", "names": ["Governor Shen Yao"],
		"equip": {"chest": "shop_garment_chest_3", "shoulders": "shop_garment_shoulders_3"}},
	"merchant": {"archetype": "eastern", "outfit": 2, "weapon": "", "offhand": "", "names": ["Merchant Bai Lin"]},
	"blacksmith": {"archetype": "western", "outfit": 2, "weapon": "longsword", "offhand": "", "names": ["Smith Hadrik"], "shop": "alchemist"},
	"armorer": {"archetype": "western", "outfit": 1, "weapon": "", "offhand": "", "names": ["Armorer Gao Jin"], "shop": "armorer",
		"model": "res://assets/npcs/armorer.glb", "height": 1.85},
	"weaponsmith": {"archetype": "western", "outfit": 1, "weapon": "", "offhand": "", "names": ["Weaponsmith Tie Shan"], "shop": "weaponsmith",
		"model": "res://assets/npcs/weaponsmith.glb", "height": 1.85},
	"jeweller": {"archetype": "eastern", "outfit": 1, "weapon": "", "offhand": "", "names": ["Jeweller Lan Yue"], "shop": "jeweller",
		"model": "res://assets/npcs/jeweller.glb", "height": 1.8},
	"apothecary": {"archetype": "eastern", "outfit": 2, "weapon": "", "offhand": "", "names": ["Apothecary Su He"], "shop": "apothecary",
		"gender": "female", "hat": true},
	"townsfolk": {"archetype": "eastern", "outfit": -1, "weapon": "", "offhand": "", "names": ["Tea Seller", "Caravan Porter", "Pilgrim"]},
	# Constantinople
	"janissary": {"archetype": "western", "outfit": 1, "weapon": "longsword", "offhand": "shield_round", "names": ["Janissary"],
		"equip": {"head": "shop_armor_head_2", "shoulders": "shop_armor_shoulders_2", "chest": "shop_armor_chest_2",
			"hands": "shop_armor_hands_2", "legs": "shop_armor_legs_2", "feet": "shop_armor_feet_2"}},
	"c_armorer": {"archetype": "western", "outfit": 1, "weapon": "", "offhand": "", "names": ["Armorer Kemal"], "shop": "c_armorer",
		"model": "res://assets/npcs/armorer.glb", "height": 1.85},
	"c_weaponsmith": {"archetype": "western", "outfit": 1, "weapon": "", "offhand": "", "names": ["Swordsmith Orhan"], "shop": "c_weaponsmith",
		"model": "res://assets/npcs/weaponsmith.glb", "height": 1.85},
	"c_jeweller": {"archetype": "western", "outfit": 1, "weapon": "", "offhand": "", "names": ["Jeweller Leyla"], "shop": "c_jeweller",
		"model": "res://assets/npcs/jeweller.glb", "height": 1.8},
	"c_apothecary": {"archetype": "western", "outfit": 2, "weapon": "", "offhand": "", "names": ["Herbalist Nilufer"], "shop": "apothecary",
		"gender": "female", "hat": true},
	"c_blacksmith": {"archetype": "western", "outfit": 2, "weapon": "longsword", "offhand": "", "names": ["Smith Ferhat"], "shop": "alchemist"},
	"c_townsfolk": {"archetype": "western", "outfit": -1, "weapon": "", "offhand": "", "names": ["Simit Seller", "Water Carrier", "Scribe", "Porter", "Spice Trader"]},
	# the city teleporters (TeleportDatabase / TeleportNPC): robed mages in a scholar's hat
	"teleporter": {"archetype": "eastern", "outfit": 2, "weapon": "", "offhand": "", "names": ["Teleporter Mei Lan"], "gender": "female", "hat": true,
		"equip": {"chest": "shop_garment_chest_3", "shoulders": "shop_garment_shoulders_3"}},
	"c_teleporter": {"archetype": "western", "outfit": 2, "weapon": "", "offhand": "", "names": ["Teleporter Selim"], "hat": true,
		"equip": {"chest": "shop_garment_chest_3", "shoulders": "shop_garment_shoulders_3"}},
	# the caravan masters, across the road from the teleporters. The caravan
	# trade itself is in the Unity client's single-player rules: here and on
	# the game server they only stand at their post.
	"caravan_master": {"archetype": "eastern", "outfit": 1, "weapon": "", "offhand": "", "names": ["Caravan Master Hong"], "hat": true, "caravan": "dunhuang"},
	"c_caravan_master": {"archetype": "western", "outfit": 0, "weapon": "", "offhand": "", "names": ["Caravan Master Yusuf"], "hat": true, "caravan": "constantinople"},
}

## Where the caravan masters stand: [position, yaw, role], mirrored across the
## road from each city's teleporter.
const CARAVAN_SPOTS := [
	[Vector3(-20.2, 0.0, 15.0), PI / 2.0, "caravan_master"],
	[Vector3(1228.0, 0.0, 7.4), PI, "c_caravan_master"],
]

var terrain: Terrain
var city: City
var city2: Constantinople
var outskirts: Outskirts
var horizon: Horizon
var wilds: Wilds
var nature: Nature
var grass: GrassField
var player: Player
var hud: Hud
var online: Online
var monsters: Array[Monster] = []    # by net_id (the spawn order, the same everywhere)
var on_monster_died: Callable        # server: who gets the kill
var env: Environment
var we: WorldEnvironment
var _gfx_ultra := Gfx.ultra()
var sun: DirectionalLight3D
var moon: DirectionalLight3D
var sky_mat: PanoramaSkyMaterial
var npcs: Array[Node3D] = []
var time_of_day := 9.5             # hours
var _ready_done := false
var _debug_cam: Camera3D
var _lod_t := 0.0
## 0..1: the gloom of the ravine round the camera (dim sun, dark cold fog)
var gloom := 0.0
var _fog0 := 0.0011
var _vfog0 := 0.0011
var _sat0 := 1.06


func _ready() -> void:
	add_child(Peaks.new())   # rock towers and cliffs: they build themselves once the land stands (client and server)
	if Game.server_mode:
		_build_server_world()
		return
	if Game.current.is_empty():
		# launched directly without logging in: back to the login screens
		get_tree().change_scene_to_file.call_deferred("res://scenes/main.tscn")
		return
	var t0 := Time.get_ticks_msec()
	# a loading screen while the world is built, a few steps per frame
	var loading := LoadingScreen.new()
	add_child(loading)
	await loading.step(0.05, "Preparing the sky…")
	_build_environment()
	await loading.step(0.12, "Shaping the land…")
	terrain = Terrain.new()
	terrain.clearings = _clearings()
	add_child(terrain)
	terrain.build()
	horizon = Horizon.new()
	add_child(horizon)
	horizon.build(terrain)
	Horizon.add_walls(self)
	await loading.step(0.40, "Filling rivers and lakes…")
	_build_water()
	_build_bridges()
	await loading.step(0.48, "Raising the city of Dunhuang…")
	city = City.new()
	add_child(city)
	city.build(terrain)
	await loading.step(0.55, "Raising Constantinople…")
	city2 = Constantinople.new()
	add_child(city2)
	city2.build(terrain, true)
	city.lights.append_array(city2.lights)
	await loading.step(0.6, "Raising the camps, ruins and villages…")
	outskirts = Outskirts.new()
	add_child(outskirts)
	outskirts.build(terrain, true)
	city.lights.append_array(outskirts.lights)
	await loading.step(0.7, "Planting the oases…")
	nature = Nature.new()
	add_child(nature)
	nature.build(terrain)
	grass = GrassField.new()
	add_child(grass)
	grass.build(terrain)
	wilds = Wilds.new()
	add_child(wilds)
	wilds.build(self, terrain)
	await loading.step(0.84, "Waking the townsfolk and the wild…")
	_spawn_npcs()
	player = Player.new()
	add_child(player)
	var start := Vector3(0, 0, 24)
	start.y = terrain.height_at(start.x, start.z) + 0.1
	player.setup(terrain, start, PI)
	_spawn_monsters()
	hud = Hud.new()
	add_child(hud)
	hud.setup(player, self)
	online = Online.new()
	add_child(online)
	online.setup(self, player)
	hud.setup_online(online)
	apply_gfx()
	Sound.init()
	Sound.music.call_deferred(true)
	Sound.ambient.call_deferred(true)
	print("world ready in ", Time.get_ticks_msec() - t0, " ms")
	loading.finish()
	_apply_time()
	await get_tree().process_frame
	_ready_done = true


func is_ready() -> bool:
	return _ready_done


## The game server's world: terrain, city (walls and NPC positions), bridges,
## the outskirts' solid structures and the monsters with their AI. No sky,
## water, plants, sound or HUD.
func _build_server_world() -> void:
	var t0 := Time.get_ticks_msec()
	terrain = Terrain.new()
	terrain.clearings = _clearings()
	add_child(terrain)
	terrain.build()
	Horizon.add_walls(self)
	_build_bridges()
	city = City.new()
	add_child(city)
	city.build(terrain)
	city2 = Constantinople.new()
	add_child(city2)
	city2.build(terrain, false)
	outskirts = Outskirts.new()
	add_child(outskirts)
	outskirts.build(terrain, false)
	_spawn_npcs()
	_spawn_monsters()
	print("server world ready in %d ms: %d monsters, %d NPCs" % [Time.get_ticks_msec() - t0, monsters.size(), npcs.size()])
	_ready_done = true


# ------------------------------------------------------------------ environment
func _build_environment() -> void:
	we = WorldEnvironment.new()
	env = Environment.new()
	var sky := Sky.new()
	sky_mat = PanoramaSkyMaterial.new()
	sky_mat.panorama = load("res://assets/sky/day.hdr")
	sky.sky_material = sky_mat
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.88
	env.ssao_enabled = true
	env.ssao_radius = 1.5
	env.glow_enabled = true
	env.glow_intensity = 0.4
	env.glow_bloom = 0.04
	env.fog_enabled = true
	env.fog_light_color = Color(0.78, 0.74, 0.66)
	env.fog_density = 0.0011
	env.fog_aerial_perspective = 0.6
	env.fog_sky_affect = 0.25
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.06
	env.adjustment_contrast = 1.04
	we.environment = env
	add_child(we)
	sun = DirectionalLight3D.new()
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 220.0
	sun.shadow_blur = 1.5
	add_child(sun)
	moon = DirectionalLight3D.new()
	moon.light_color = Color(0.55, 0.65, 0.95)
	moon.shadow_enabled = false
	add_child(moon)


func _process(dt: float) -> void:
	if not _ready_done or Game.server_mode:
		return
	time_of_day = fmod(time_of_day + dt * 24.0 / (DAY_MINUTES * 60.0), 24.0)
	_apply_time()
	var cam := get_viewport().get_camera_3d()
	if grass and cam:
		grass.follow(cam.global_position)
	if cam:
		gloom = move_toward(gloom, Terrain.ravine_at(cam.global_position.x, cam.global_position.z), dt * 0.4)
	_lod_t -= dt
	if _lod_t <= 0.0:
		_lod_t = 0.4
		_npc_lod()


## Apply the graphics level (Gfx) to the whole world; called at start and when
## the player changes it in the system menu.
func apply_gfx() -> void:
	Gfx.apply_viewport(get_viewport())
	Gfx.apply_env(env)
	Gfx.apply_sun(sun)
	Gfx.apply_sky(env.sky)
	if terrain and terrain.material:
		terrain.material.set_shader_parameter("lite", Gfx.level() == 0)
	we.camera_attributes = Gfx.camera_attributes()
	if _gfx_ultra != Gfx.ultra():
		_gfx_ultra = Gfx.ultra()
		get_tree().call_group("avatars", "refresh_materials")
	if grass:
		grass.apply_quality(Gfx.level())
	_fog0 = env.fog_density
	_vfog0 = env.volumetric_fog_density
	_sat0 = env.adjustment_saturation
	var vs := Gfx.veg_scale()
	for mmi: MultiMeshInstance3D in nature.find_children("*", "MultiMeshInstance3D", true, false):
		if not mmi.has_meta("vis"):
			mmi.set_meta("vis", mmi.visibility_range_end)
		var base: float = mmi.get_meta("vis")
		mmi.visibility_range_end = base * (vs if base < 500.0 else maxf(vs, 0.6))
	var lr := Gfx.lantern_range()
	for l in city.lights:
		l.visible = lr > 0.0
		l.distance_fade_begin = maxf(lr, 1.0)
		l.distance_fade_length = 25.0
	_npc_lod()


func _apply_time() -> void:
	var h := time_of_day
	var day := clampf(sin((h - 6.0) / 12.0 * PI), -1.0, 1.0)   # 1 at noon, <0 at night
	var elev := day * 62.0
	sun.rotation_degrees = Vector3(-maxf(elev, -10.0), (h - 12.0) * 15.0 + 200.0, 0)
	var dl := clampf(day * 2.5, 0.0, 1.0)
	var warm := 1.0 - clampf(day * 1.8, 0.0, 1.0)            # low sun -> warm light
	sun.light_color = Color(1.0, 0.95, 0.88).lerp(Color(1.0, 0.62, 0.36), warm)
	sun.light_energy = 1.55 * dl
	sun.visible = dl > 0.01
	var night := clampf(-day * 3.0, 0.0, 1.0)
	moon.rotation_degrees = Vector3(-50, 30, 0)
	moon.light_energy = 0.45 * night
	moon.visible = night > 0.01
	# any change to the sky material re-filters the whole sky reflection map
	# (a large share of a weak GPU's frame): change it in steps, not per frame
	var sky_e := snappedf(lerpf(0.12, 1.0, clampf(day * 2.0 + 0.15, 0.0, 1.0)), 0.02)
	if not is_equal_approx(sky_mat.energy_multiplier, sky_e):
		sky_mat.energy_multiplier = sky_e
	env.ambient_light_energy = lerpf(0.55, 0.85, clampf(day * 2.0 + 0.15, 0.0, 1.0))
	env.fog_light_color = Color(0.78, 0.74, 0.66).lerp(Color(0.9, 0.6, 0.4), warm * dl).lerp(Color(0.1, 0.12, 0.18), night)
	# the ravine: the sky shrinks to a strip, light falls grey and cold, the
	# air thickens into a dark haze
	var g := gloom
	if g > 0.001:
		sun.light_energy *= lerpf(1.0, 0.35, g)
		moon.light_energy *= lerpf(1.0, 0.5, g)
		env.ambient_light_energy *= lerpf(1.0, 0.42, g)
		env.fog_light_color = env.fog_light_color.lerp(Color(0.13, 0.13, 0.17), g * 0.85)
	env.fog_density = _fog0 * lerpf(1.0, 9.0, g)
	env.volumetric_fog_density = _vfog0 * lerpf(1.0, 6.0, g)
	env.adjustment_saturation = _sat0 * lerpf(1.0, 0.7, g)
	if horizon:
		horizon.set_haze(env.fog_light_color)
	var lamps := 1.0 - clampf(day * 4.0 + 0.2, 0.0, 1.0)
	for l in city.lights if city else []:
		l.light_energy = 2.2 * lamps


func clock_text() -> String:
	var h := int(time_of_day)
	var m := int((time_of_day - h) * 60.0)
	var part := "Night"
	if time_of_day >= 5.0 and time_of_day < 8.0: part = "Dawn"
	elif time_of_day >= 8.0 and time_of_day < 17.0: part = "Day"
	elif time_of_day >= 17.0 and time_of_day < 20.0: part = "Dusk"
	return "%02d:%02d · %s · %s" % [h, m, part, Game.server.get("name", "")]


func area_name(p: Vector3) -> String:
	if maxf(absf(p.x), absf(p.z)) < Terrain.CITY_HALF:
		return "Dunhuang Gate"
	if Terrain.in_city2(p.x, p.z):
		return "Constantinople"
	if Terrain.PLAINS.has_point(Vector2(p.x, p.z)):
		return "Plains of Constantinople"
	if Terrain.ravine_at(p.x, p.z) > 0.3:
		return "Nightshade Ravine"
	if Terrain.line_dist(Vector2(p.x, p.z), Terrain.RIVER) < 60.0:
		return "Jade River"
	if p.z < -220.0:
		return "Pinewind Heights"
	var sd := Terrain.stream_dist(Vector2(p.x, p.z))
	if sd < 30.0:
		for k in Terrain.STREAMS.size():
			if Terrain.line_dist(Vector2(p.x, p.z), Terrain.STREAMS[k]) <= sd + 0.01:
				return STREAM_NAMES[k]
	if p.x < -340.0:
		return "Singing Dunes"
	if p.x > 160.0:
		return "Eastern Meadows"
	if p.z > 220.0:
		return "Bandit Road"
	return "Dunhuang Outskirts"


# ------------------------------------------------------------------ water & bridges
func _water_normal(seed_n: int, freq: float) -> Texture2D:
	var n := FastNoiseLite.new()
	n.seed = seed_n
	n.frequency = freq
	n.fractal_octaves = 3
	var t := NoiseTexture2D.new()
	t.width = 512
	t.height = 512
	t.seamless = true
	t.as_normal_map = true
	t.bump_strength = 6.0
	t.noise = n
	t.generate_mipmaps = true
	return t


func _build_water() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/water.gdshader")
	mat.set_shader_parameter("normal_a", _water_normal(5, 0.02))
	mat.set_shader_parameter("normal_b", _water_normal(9, 0.035))
	# one plane at water level over the whole region: fills the river and every
	# basin below it (the lakes the map shows); the terrain hides the rest
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var q := [Vector2(Terrain.X_MIN, Terrain.Z_MIN), Vector2(Terrain.X_MAX, Terrain.Z_MIN),
		Vector2(Terrain.X_MAX, Terrain.Z_MAX), Vector2(Terrain.X_MIN, Terrain.Z_MAX)]
	for k in [0, 1, 2, 0, 2, 3]:
		st.set_normal(Vector3.UP)
		st.add_vertex(Vector3(q[k].x, Terrain.RIVER_Y, q[k].y))
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _build_bridges() -> void:
	# every road crossing the river or a brook, and the footbridges on the
	# field paths (Terrain.bridges(): the same list on client and server)
	for b: Dictionary in Terrain.bridges():
		match String(b.kind):
			"river":
				_bridge(b.p, b.dir)
			"stream":
				_stone_bridge(b.p, b.dir)
			"foot":
				_footbridge(b.p, b.dir, float(b.span), int(b.water) < 0)


## A road over a brook: the stone arch bridge model, its deck level with the
## higher of the two road ends, with a short paved ramp down to the lower.
func _stone_bridge(p: Vector2, dir: Vector2) -> void:
	var half := 10.0
	var e0 := p - dir * (half + 0.5)
	var e1 := p + dir * (half + 0.5)
	var deck := maxf(maxf(terrain.height_at(e0.x, e0.y), terrain.height_at(e1.x, e1.y)), Terrain.RIVER_Y + 2.2) + 0.03
	var n := Props.place(self, "canal_bridge", Vector3(p.x, deck, p.y), atan2(dir.x, dir.y), true)
	n.name = "StreamBridge"
	var stone := Mats.pbr("paving", Vector3(0.35, 0.35, 0.35), true, Color.WHITE, true)
	for s in [-1, 1]:
		var end: Vector2 = p + dir * s * (half + 3.0)
		var drop := deck - terrain.height_at(end.x, end.y)
		if drop > 0.05:
			var r := _box(n, Vector3(6.6, 0.4, 6.4), Vector3(0, -drop / 2.0 - 0.2, s * (half + 3.0)), stone, true)
			r.rotation.x = s * atan2(drop, 6.0)


## A timber footbridge on a field path: an arched deck on posts, hand rails.
func _footbridge(p: Vector2, dir: Vector2, span: float, river: bool) -> void:
	var n := Node3D.new()
	n.name = "Footbridge"
	add_child(n)
	var half := span / 2.0
	var e0 := p - dir * half
	var e1 := p + dir * half
	var y0 := terrain.height_at(e0.x, e0.y)
	var y1 := terrain.height_at(e1.x, e1.y)
	var base := maxf(y0, y1)
	n.position = Vector3(p.x, base, p.y)
	n.rotation.y = atan2(dir.x, dir.y)
	var rise := 3.2 if river else 1.4
	var wood := Mats.pbr("planks", Vector3(0.5, 0.5, 0.5), true, Color(0.8, 0.68, 0.55), true)
	var dark := Mats.pbr("planks", Vector3(0.5, 0.5, 0.5), true, Color(0.45, 0.36, 0.3), true)
	var segs := 12 if river else 8
	var w := 2.6
	var arc := func(t: float) -> float:          # deck height over the base, t in -1..1
		return rise * (1.0 - t * t)
	for k in segs:
		var ta := -1.0 + 2.0 * k / segs
		var tb := -1.0 + 2.0 * (k + 1) / segs
		var za := ta * half
		var zb := tb * half
		var ya: float = arc.call(ta)
		var yb: float = arc.call(tb)
		var sl := Vector2(zb - za, yb - ya).length()
		var seg := _box(n, Vector3(w, 0.22, sl + 0.08), Vector3(0, (ya + yb) / 2.0 - 0.11, (za + zb) / 2.0), wood, true)
		seg.rotation.x = -atan2(yb - ya, zb - za)
		for s in [-1, 1]:                          # hand rail
			var rail := _box(n, Vector3(0.1, 0.1, sl + 0.05), Vector3(s * (w / 2.0 - 0.05), (ya + yb) / 2.0 + 0.95, (za + zb) / 2.0), dark, false)
			rail.rotation.x = seg.rotation.x
			_box(n, Vector3(0.14, 1.0, 0.14), Vector3(s * (w / 2.0 - 0.05), ya + 0.45, za), dark, false)
	for s in [-1, 1]:
		_box(n, Vector3(0.14, 1.0, 0.14), Vector3(s * (w / 2.0 - 0.05), 0.45, half), dark, false)
	# posts down into the water under the middle of the arch
	var posts := [-0.45, 0.45] if river else [0.0]
	for t: float in posts:
		var top: float = arc.call(t) - 0.2
		var bottom := Terrain.RIVER_Y - 2.6 - base
		for s in [-1, 1]:
			_box(n, Vector3(0.3, top - bottom, 0.3), Vector3(s * (w / 2.0 - 0.2), (top + bottom) / 2.0, t * half), dark, false)
	# the lower bank end: a step of planks down to the ground
	for s in [-1, 1]:
		var end: Vector2 = p + dir * s * (half + 1.4)
		var drop := base - terrain.height_at(end.x, end.y)
		if drop > 0.05:
			var r := _box(n, Vector3(w, 0.22, 3.0), Vector3(0, -drop / 2.0 - 0.11, s * (half + 1.4)), wood, true)
			r.rotation.x = s * atan2(drop, 2.8)


func _bridge(p: Vector2, dir: Vector2) -> void:
	var n := Node3D.new()
	add_child(n)
	var deck_y := Terrain.RIVER_Y + 2.3
	n.position = Vector3(p.x, deck_y, p.y)
	n.rotation.y = atan2(dir.x, dir.y)
	var length := Terrain.RIVER_W * 2.4
	var wood := Mats.pbr("planks", Vector3(0.5, 0.5, 0.5), true, Color(0.85, 0.75, 0.65), true)
	var stone := Mats.pbr("wallstone", Vector3(0.4, 0.4, 0.4), true, Color.WHITE, true)
	var lacquer := Mats.pbr("lacquer", Vector3(0.5, 0.5, 0.5), true, Color(1.0, 0.55, 0.5), true)
	_box(n, Vector3(5.2, 0.35, length), Vector3(0, -0.17, 0), wood, true)
	for s in [-1, 1]:
		_box(n, Vector3(0.18, 0.9, length), Vector3(s * 2.5, 0.45, 0), lacquer, true)
		for k in range(-4, 5):
			_box(n, Vector3(0.26, 1.25, 0.26), Vector3(s * 2.5, 0.6, k * length / 8.5), lacquer, false)
	for k in [-1, 0, 1]:
		_box(n, Vector3(6.0, 6.0, 2.2), Vector3(0, -3.3, k * length * 0.3), stone, false)
	# ramps down to the banks on both ends
	for s in [-1, 1]:
		var end: Vector3 = Vector3(p.x, 0, p.y) + Vector3(dir.x, 0, dir.y) * s * (length / 2.0 + 4.0)
		var gy := terrain.height_at(end.x, end.z)
		var drop := deck_y - gy
		if drop > 0.05:
			var r := _box(n, Vector3(5.2, 0.35, 8.4), Vector3(0, -drop / 2.0 - 0.17, s * (length / 2.0 + 4.0)), wood, true)
			r.rotation.x = s * atan2(drop, 8.0)


func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, collide: bool) -> Node3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	if collide:
		var body := StaticBody3D.new()
		var cs := CollisionShape3D.new()
		var bs := BoxShape3D.new()
		bs.size = size
		cs.shape = bs
		body.add_child(cs)
		mi.add_child(body)
	return mi


# ------------------------------------------------------------------ actors
func _spawn_npcs() -> void:
	var counters := {}
	for spot in city.npc_spots + city2.npc_spots + TeleportNPC.spots() + CARAVAN_SPOTS:
		var role: String = spot[2]
		var look: Dictionary = NPC_LOOKS[role]
		var k: int = counters.get(role, 0)
		counters[role] = k + 1
		var n := Node3D.new()
		var pos: Vector3 = spot[0]
		pos.y = terrain.height_at(pos.x, pos.z)
		n.position = pos
		n.rotation.y = spot[1]
		add_child(n)
		if look.has("model"):
			_npc_model(n, look)
		else:
			var av := Avatar.new()
			n.add_child(av)
			av.setup({"archetype": look.archetype, "gender": look.get("gender", "female" if (role.ends_with("townsfolk") and k % 2 == 1) or role == "merchant" else "male"),
				"hair": k % 4, "hairColor": (k * 3) % 5, "skin": k % 4, "outfit": look.outfit if look.outfit >= 0 else (k / 2) % 3,
				"hat": look.get("hat", role.ends_with("townsfolk") and k % 4 == 0),
				"equip": look.get("equip", {})})
			av.set_weapons(Props.weapon(look.weapon), Props.weapon(look.offhand))
			av.play_base(&"Idle_FoldArms" if role.ends_with("blacksmith") else &"Idle")     # all stand upright
			av.anim.seek(fmod(k * 0.73, 2.0), true)
		var names: Array = look.names
		var lbl := Label3D.new()
		lbl.text = names[k % names.size()]
		lbl.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		lbl.fixed_size = true
		lbl.pixel_size = 0.0009
		lbl.font_size = 20
		lbl.outline_size = 6
		lbl.modulate = Color(0.55, 0.9, 1.0)
		lbl.position.y = 2.15
		lbl.visibility_range_end = 40.0
		n.add_child(lbl)
		var body := StaticBody3D.new()
		var cs := CollisionShape3D.new()
		var cap := CapsuleShape3D.new()
		cap.radius = 0.35
		cs.shape = cap
		cs.position.y = 0.9
		body.add_child(cs)
		n.add_child(body)
		if Quests.NPC_NAMES.has(role):
			# a named NPC: talk (quests) by clicking it or G
			n.set_meta("npc_id", role)
			n.set_meta("npc_name", lbl.text)
			body.set_meta("npc", n)
			var mark := Label3D.new()
			mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			mark.fixed_size = true
			mark.pixel_size = 0.0016
			mark.font_size = 40
			mark.outline_size = 10
			mark.modulate = Color(1.0, 0.82, 0.25)
			mark.position.y = 2.55 if not look.has("model") else 2.7
			mark.visibility_range_end = 60.0
			mark.no_depth_test = true
			n.add_child(mark)
			n.set_meta("qmark", mark)
		if TeleportNPC.city_of_role(role) != "":
			TeleportNPC.setup(n, body, lbl, TeleportNPC.city_of_role(role), self, terrain)
		if look.has("caravan"):
			n.set_meta("caravan", look.caravan)
			n.set_meta("npc_name", lbl.text)
		if look.has("shop"):
			n.set_meta("shop", look.shop)
			lbl.text += "\n[%s]" % Shops.title(look.shop)
			lbl.modulate = Color(1.0, 0.85, 0.45)
		npcs.append(n)
	_spawn_vendors()


## The "!" (quest to take) and "?" (quest to hand in) over the NPCs' heads.
func update_quest_markers() -> void:
	if not player:
		return
	var cache := {}
	for n in npcs:
		if n.has_meta("qmark"):
			var id := String(n.get_meta("npc_id"))
			if not cache.has(id):
				cache[id] = Quests.marker(player.c, id)
			var m: Label3D = n.get_meta("qmark")
			m.text = cache[id]
			m.modulate = Color(0.45, 1.0, 0.55) if cache[id] == "?" else Color(1.0, 0.82, 0.25)


## The market stalls' sellers: decoration only (no name, no click, not solid to
## the mouse ray), each one dressed differently (see _vendor_look).
func _spawn_vendors() -> void:
	var i := 0
	for spot in city.stall_spots + city2.stall_spots:
		var n := Node3D.new()
		var pos: Vector3 = spot[0]
		pos.y = terrain.height_at(pos.x, pos.z)
		n.position = pos
		n.rotation.y = spot[1]
		add_child(n)
		var av := Avatar.new()
		n.add_child(av)
		av.setup(_vendor_look(i))
		av.play_base(&"Idle")
		av.anim.seek(fmod(i * 0.61, 2.0), true)
		var body := StaticBody3D.new()
		body.collision_layer = VENDOR_LAYER          # blocks walking, ignored by clicks
		body.collision_mask = 0
		var cs := CollisionShape3D.new()
		var cap := CapsuleShape3D.new()
		cap.radius = 0.3
		cs.shape = cap
		cs.position.y = 0.9
		body.add_child(cs)
		n.add_child(body)
		npcs.append(n)
		i += 1


## A one-off look for market seller `i`: one of the garment sets of the body
## (Blender-made parts, tools/pc/build_characters.py) recoloured with its own
## colours (golden-ratio hues, so no two sellers share a palette), with its own
## hair, hair colour, skin and headwear.
static func _vendor_look(i: int) -> Dictionary:
	var g := "female" if i % 2 == 1 else "male"
	var base: Dictionary = Avatar.looks_for(g)[(i / 2) % 3]
	var h := fmod(0.08 + i * 0.618034, 1.0)
	# dyed cloth: muted colours, never neon
	var sat := 0.22 + 0.3 * float((i * 7) % 5) / 4.0
	var val := 0.38 + 0.4 * float((i * 3) % 4) / 3.0
	var main := Color.from_hsv(h, sat, val)
	var trim := Color.from_hsv(fmod(h + 0.45 + 0.1 * (i % 3), 1.0), 0.35, 0.78)
	var third := Color.from_hsv(fmod(h + 0.2, 1.0), 0.3, 0.3 + 0.08 * (i % 4))
	var parts := {}
	for p: String in base.parts:
		var cols: Array = base.parts[p]
		if p in ["L_Tattoo", "L_Ornament", "L_Topknot"]:
			parts[p] = cols
		elif p in ["L_Boots", "L_Shoes", "L_Belt", "L_Strap", "L_Trousers", "L_WideTrousers"]:
			parts[p] = [third, third.darkened(0.25)]
		elif cols.size() == 1:
			parts[p] = [trim]
		else:
			parts[p] = [main, trim]
	if g == "male" and (i / 2) % 3 == 2 and i % 4 == 0:       # monks wear a shirt at the stall
		parts["L_Shirt"] = [main.lightened(0.2), trim]
	var app := {"gender": g, "archetype": "eastern", "outfit": (i / 2) % 3, "parts": parts,
		"hair": (i * 3 + i / 5) % 4, "hairColor": (i * 5 + 2) % Avatar.HAIR_COLORS.size(), "skin": (i + i / 4) % 4,
		"hat": i % 5 == 1}
	if i % 5 == 3:                                    # some wear a headdress / bandana / turban
		var hats: Array = ItemMall.items_for(g, "hat").filter(func(it): return String(it.id).get_slice("_", 2) in VENDOR_HATS)
		app[ItemMall.SLOT_KEY["hat"]] = String(hats[(i / 5) % hats.size()].id)
	return app


## Show only the NPCs near the camera (they are skinned and animated: the far
## ones cost frames for nothing). Range from the graphics level.
func _npc_lod() -> void:
	if not player:
		return
	var r2 := Gfx.npc_range() * Gfx.npc_range()
	var at := player.global_position
	for n in npcs:
		var near := n.global_position.distance_squared_to(at) < r2
		if n.visible != near:
			n.visible = near
			for ap: AnimationPlayer in n.find_children("*", "AnimationPlayer", true, false):
				ap.active = near


## NPC with its own model and animations (e.g. the armourer): scaled to
## `height`, idling, and now and then working with the hammer.
func _npc_model(n: Node3D, look: Dictionary) -> void:
	var m: Node3D = load(look.model).instantiate()
	n.add_child(m)
	var box := AABB()
	var first := true
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		var b := mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	var h := maxf(box.size.y, 0.1)
	m.scale = Vector3.ONE * (float(look.get("height", 1.8)) / h)
	var ap: AnimationPlayer = m.find_child("AnimationPlayer", true, false)
	if not ap:
		return
	if ap.has_animation(&"Idle"):
		ap.get_animation(&"Idle").loop_mode = Animation.LOOP_LINEAR
		ap.play(&"Idle")
	# (stands upright in front of the shop: no hammer work any more)


## Monster grounds and outskirts sites, kept clear of the rim mountains.
static func _clearings() -> Array:
	var out := []
	for z in SPAWNS:
		if z[1].x < 480.0:          # (the ravine's grounds are cut into the mountains already)
			out.append(Vector3(z[1].x, z[1].y, float(z[2]) + 18.0))
	for s: Dictionary in Sites.SITES:
		out.append(Vector3(s.x, s.z, float(s.r) * 1.3))
	return out


func _spawn_monsters() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 99
	var count := 0
	for z in SPAWNS:
		var key: String = z[0]
		var def: Dictionary = Game.data.monsters[key]
		for i in int(z[3]):
			var p: Vector2 = z[1] + Vector2(rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * float(z[2])
			p = outskirts.free_spot(p)       # not inside a tent, a wall or a ruin
			if Terrain.line_dist(p, Terrain.RIVER) < Terrain.RIVER_W or Terrain.stream_dist(p) < Terrain.STREAM_W or terrain.height_at(p.x, p.y) < Terrain.RIVER_Y + 0.4:
				continue
			var m := Monster.new()
			m.net_id = monsters.size()
			m.remote = Game.online
			add_child(m)
			m.add_to_group("monsters")
			monsters.append(m)
			var lvl := rng.randi_range(int(def.levels[0]), int(def.levels[1]))
			m.setup(key, lvl, Vector3(p.x, terrain.height_at(p.x, p.y), p.y), terrain, i)
			if Game.server_mode:
				m.died.connect(func(x: Monster): if on_monster_died.is_valid(): on_monster_died.call(x))
			elif not Game.online:
				m.died.connect(player.on_monster_died)
			count += 1
	print("monsters spawned: ", count)


# ------------------------------------------------------------------ leaving
func leave_to_menu() -> void:
	player.save()
	get_tree().change_scene_to_file("res://scenes/main.tscn")


func quit_game() -> void:
	player.save()
	get_tree().quit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and player:
		player.save()


# ------------------------------------------------------------------ dev hooks (autotest)
func debug_teleport(pos: Vector3, yaw: float) -> void:
	pos.y = terrain.height_at(pos.x, pos.z) + 0.2
	player.global_position = pos
	player.rotation.y = yaw
	player.cam_yaw = yaw + PI
	player._update_camera(0.0)
	player.camera.current = true


func debug_camera(x: float, y: float, z: float) -> void:
	if not _debug_cam:
		_debug_cam = Camera3D.new()
		_debug_cam.far = 2600.0
		_debug_cam.fov = 58.0
		add_child(_debug_cam)
	_debug_cam.global_position = Vector3(x, y, z)
	_debug_cam.look_at(player.global_position + Vector3(0, 1.5, 0))
	_debug_cam.current = true


func debug_near_monster() -> void:
	var best: Monster = null
	for m: Monster in get_tree().get_nodes_in_group("monsters"):
		if not best or m.global_position.distance_to(player.global_position) < best.global_position.distance_to(player.global_position):
			best = m
	var dir := Vector3(1, 0, 0.4).normalized()
	debug_teleport(best.global_position - dir * 6.0, atan2(dir.x, dir.z))
	player.cam_dist = 7.0
	player.set_target(best)


func debug_fight() -> void:
	player._auto_attack = true


func debug_skill(i := 0) -> void:
	hud.skill_bar.activate(i)


func debug_night() -> void:
	time_of_day = 21.5
	_apply_time()


func debug_map() -> void:
	hud.toggle_world_map()


func debug_inventory() -> void:
	hud.toggle_inventory()


func debug_loot() -> void:
	for k in ["hpPotion", "mpPotion", "boarHide", "tusk", "ring_2", "boots_2", "shield_2", "eastern_weapon_2", "western_chest_2", "archer_weapon_1"]:
		Items.add(player.c, k, 3 if Items.max_stack(k) > 1 else 1)
	player.changed.emit()


func debug_equip_test() -> void:
	var c := player.c
	var before: int = player.stats.def
	var ring_i := -1
	var boots_i := -1
	for i in c.inv.size():
		if c.inv[i] != null and c.inv[i].key == "ring_2": ring_i = i
		if c.inv[i] != null and c.inv[i].key == "boots_2": boots_i = i
	print("EQ ring->ring2: '", Items.equip_from(c, ring_i), "' equip=", c.equip)
	print("EQ ring wrong slot: '", Items.can_equip(c, "ring_1", "feet"), "'")
	print("EQ wrong class: '", Items.can_equip(c, "archer_weapon_1", "weapon"), "'")
	print("EQ boots: '", Items.equip_from(c, boots_i), "' old boots back in bag: ", c.inv[boots_i])
	player.equipment_changed()
	print("EQ def ", before, " -> ", player.stats.def)
	print("EQ unequip ring2: '", Items.unequip(c, "ring2"), "' count ring_2=", Items.count(c, "ring_2"))
	hud._inv.refresh()


func debug_status_test() -> void:
	player.hp = int(player.stats.maxHP * 0.2)
	player.mp = int(player.mp * 0.55)
	player.c.exp = int(player.stats.expNext * 0.62)
	player.changed.emit()


func debug_level_up() -> void:
	var ups := Game.grant_exp(player.c, player.stats.expNext)
	player._recalc()
	print("STATUS level ups ", ups, " -> ", player.stats.level)
	player.changed.emit()
