class_name CreatureModel
extends Node3D
## Visual of a monster: either a procedural creature (assets/creatures/<family>.glb
## with Idle/Walk/Run/Attack/Hit/Death: boar, wolf, cat, spider, scorpion,
## golem; built by tools/pc/build_creatures.py and build_monsters.py) or a
## humanoid Avatar with a monster outfit. Exposes the same small animation API
## for both. The creature's main "Fur" material is tinted per species (pal).
## The bodies are CC0 models from Mint's free library rigged onto the
## project's own skeletons and animations by tools/pc/rig_mint.py.

const ANIMALS := ["boar", "wolf", "cat", "spider", "scorpion", "golem"]
## species drawn with another model than monsters.json names
const MODEL_OF := {"leopard": "cat", "islePanther": "cat"}
## standing height (m) of each model at scale 1, and its body radius
const SIZE := {"boar": [1.0, 0.45], "wolf": [1.1, 0.45], "cat": [1.0, 0.45], "spider": [1.2, 0.8],
	"scorpion": [1.6, 0.8], "golem": [2.35, 0.6], "humanoid": [1.9, 0.35]}
## models built small and grown here (body size of a typical one)
const BASE_SCALE := {"spider": 1.45, "scorpion": 1.7}
## when an attack's blow lands (s after it starts), per model family: the
## creature attacks (tools/pc/build_creatures.py, build_monsters.py) strike
## at that moment, and Monster applies the damage then
const HIT_TIME := {"boar": 0.35, "wolf": 0.35, "cat": 0.35, "spider": 0.38, "scorpion": 0.45,
	"golem": 0.55, "humanoid": 0.35}
## the attack variants of the creature models (picked at random)
const ATTACKS := [&"Attack", &"Attack2", &"Attack3"]
## humanoid monster looks: outfit index per culture, tint, weapons
const HUMANOIDS := {
	"bandit": {"archetype": "western", "outfit": 0, "gender": "male", "weapon": "longsword", "offhand": "",
		"equip": {"chest": "shop_protector_chest_1", "head": "shop_protector_head_1"}},
	"banditArcher": {"archetype": "western", "outfit": 1, "gender": "female", "weapon": "", "offhand": "bow"},
	"cultist": {"archetype": "eastern", "outfit": 2, "gender": "male", "weapon": "jian", "offhand": "",
		"equip": {"chest": "shop_garment_chest_3", "head": "shop_protector_head_1"}},
	# the canyon and the plains before Constantinople: every kind has its own dress and arms
	"marauder": {"archetype": "western", "outfit": 2, "gender": "male", "weapon": "shop/sword_1", "offhand": "shop/shield_kite_1",
		"equip": {"head": "shop_protector_head_2", "chest": "shop_protector_chest_2", "hands": "shop_protector_hands_2", "legs": "shop_protector_legs_2", "feet": "shop_protector_feet_2"}},
	"marauderArcher": {"archetype": "western", "outfit": 0, "gender": "female", "weapon": "", "offhand": "shop/bow_2",
		"equip": {"chest": "shop_protector_chest_2", "hands": "shop_protector_hands_2", "legs": "shop_protector_legs_2"}},
	"kasgar": {"archetype": "western", "outfit": 1, "gender": "male", "weapon": "shop/sword_3", "offhand": "shop/shield_kite_2",
		"equip": {"head": "shop_armor_head_2", "shoulders": "shop_armor_shoulders_2", "chest": "shop_armor_chest_2", "hands": "shop_armor_hands_2", "legs": "shop_armor_legs_2", "feet": "shop_armor_feet_2"}},
	"mineRaider": {"archetype": "eastern", "outfit": 0, "gender": "male", "weapon": "shop/blade_1", "offhand": "",
		"equip": {"chest": "shop_protector_chest_1", "hands": "shop_protector_hands_1", "feet": "shop_protector_feet_1"}},
	"boneSoldier": {"archetype": "eastern", "outfit": 2, "gender": "male", "weapon": "jian", "offhand": "shield_round",
		"equip": {"head": "shop_armor_head_1", "shoulders": "shop_armor_shoulders_1", "chest": "shop_armor_chest_1", "hands": "shop_armor_hands_1", "legs": "shop_armor_legs_1", "feet": "shop_armor_feet_1"}},
	"sunGuardian": {"archetype": "eastern", "outfit": 1, "gender": "male", "weapon": "shop/blade_3", "offhand": "shop/shield_round_3",
		"equip": {"head": "shop_armor_head_3", "shoulders": "shop_armor_shoulders_3", "chest": "shop_armor_chest_3", "hands": "shop_armor_hands_3", "legs": "shop_armor_legs_3", "feet": "shop_armor_feet_3"}},
	"drowned": {"archetype": "eastern", "outfit": 0, "gender": "female", "weapon": "shop/blade_2", "offhand": "",
		"equip": {"chest": "shop_garment_chest_1", "legs": "shop_garment_legs_1"}},
	"corsair": {"archetype": "western", "outfit": 1, "gender": "male", "weapon": "shop/sword_2", "offhand": "",
		"equip": {"chest": "shop_protector_chest_3", "legs": "shop_protector_legs_3", "feet": "shop_protector_feet_3"}},
	"corsairGunner": {"archetype": "western", "outfit": 2, "gender": "female", "weapon": "", "offhand": "shop/bow_3",
		"equip": {"chest": "shop_garment_chest_2", "shoulders": "shop_garment_shoulders_2", "legs": "shop_garment_legs_2"}},
	"captainVane": {"archetype": "western", "outfit": 0, "gender": "male", "weapon": "shop/sword_3", "offhand": "shop/shield_kite_3",
		"equip": {"head": "shop_armor_head_3", "shoulders": "shop_armor_shoulders_3", "chest": "shop_armor_chest_3", "hands": "shop_armor_hands_3", "legs": "shop_armor_legs_3", "feet": "shop_armor_feet_3"}},
}

var avatar: Avatar
var anim: AnimationPlayer
var family := ""
var _oneshot := false
var _base := &"Idle"


## The model family of species `key` (def = its monsters.json entry).
static func family_of(key: String, def: Dictionary) -> String:
	return MODEL_OF.get(key, def.get("model", "humanoid"))


## Seconds from the start of an attack to its blow, for species `key`.
static func hit_time(key: String, def: Dictionary) -> float:
	return float(def.get("hitTime", HIT_TIME.get(family_of(key, def), 0.35)))


## [height, radius] of species `key` in metres, scale included.
static func size_of(key: String, def: Dictionary) -> Array:
	var s: Array = SIZE.get(family_of(key, def), SIZE.humanoid)
	var k := float(def.get("scale", 1.0))
	return [s[0] * k, s[1] * k]


func setup(key: String, def: Dictionary, palette_seed := 0) -> void:
	family = family_of(key, def)
	var scale_f: float = def.get("scale", 1.0)
	if family in ANIMALS:
		var n: Node3D = load("res://assets/creatures/%s.glb" % family).instantiate()
		add_child(n)
		anim = n.find_child("AnimationPlayer", true, false)
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			for s in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(s)
				# BaseMaterial3D: textured CC0 bodies import as ORMMaterial3D
				if m is BaseMaterial3D and String(m.resource_name).begins_with("Fur"):
					var fm: BaseMaterial3D = m.duplicate()
					fm.vertex_color_use_as_albedo = true
					fm.albedo_color = _palette(def.get("pal", ""))
					fm.roughness = 0.95
					mi.set_surface_override_material(s, fm)
		for a in ["Idle", "Walk", "Run"]:
			if anim.has_animation(a):
				anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
		anim.animation_finished.connect(_done)
		scale = Vector3.ONE * scale_f * (1.15 if family == "wolf" else float(BASE_SCALE.get(family, 1.0)))
		if family == "golem" and def.get("pal", "") in ["ice", "flame", "sun"]:
			_tint_glow(n, {"ice": Color(0.4, 0.8, 1.0), "flame": Color(1.0, 0.45, 0.1), "sun": Color(1.0, 0.85, 0.4)}[def.pal])
	else:
		var look: Dictionary = HUMANOIDS.get(key, HUMANOIDS.bandit)
		avatar = Avatar.new()
		add_child(avatar)
		avatar.setup({"archetype": look.archetype, "gender": look.gender, "hair": palette_seed % 4, "hairColor": palette_seed % 3,
			"skin": (palette_seed + 1) % 4, "outfit": look.outfit, "hat": false, "equip": look.get("equip", {})})
		avatar.set_weapons(Props.weapon(look.weapon), Props.weapon(look.offhand))
		avatar.anim_finished.connect(func(_n): pass)
		anim = avatar.anim
		scale = Vector3.ONE * scale_f
	play(&"Idle")


const PALETTES := {
	"boar": Color(1.0, 0.92, 0.85), "fox": Color(1.6, 0.9, 0.5), "jackal": Color(1.3, 1.05, 0.7),
	"wolf": Color(1.0, 1.0, 1.0), "grey": Color(1.0, 1.0, 1.0), "shadow": Color(0.4, 0.38, 0.45),
	"moon": Color(1.45, 1.5, 1.65), "elite": Color(0.85, 0.78, 0.78), "leopard": Color(1.12, 1.1, 1.08),
	"panther": Color(0.24, 0.24, 0.27), "marsh": Color(0.8, 0.86, 0.68), "highland": Color(1.15, 1.0, 0.85),
	"reed": Color(1.15, 1.08, 0.72), "redstone": Color(1.35, 0.8, 0.58), "dire": Color(0.72, 0.68, 0.66),
	"frost": Color(1.5, 1.58, 1.75), "hyena": Color(1.3, 1.1, 0.72),
	# spiders
	"sand": Color(1.55, 1.25, 0.82), "forest": Color(0.85, 1.0, 0.62), "ash": Color(0.55, 0.52, 0.56),
	"cave": Color(0.78, 0.78, 0.9), "mire": Color(0.7, 0.86, 0.55), "ravine": Color(1.35, 0.72, 0.5),
	# scorpions
	"scorpion": Color(1.3, 1.02, 0.62), "magma": Color(0.55, 0.32, 0.26), "crab": Color(1.65, 0.72, 0.5),
	# golems
	"sandstone": Color(1.2, 0.98, 0.68), "granite": Color(0.95, 0.96, 1.02), "redrock": Color(1.4, 0.78, 0.56),
	"rubble": Color(1.05, 1.0, 0.92), "bog": Color(0.68, 0.82, 0.55), "moss": Color(0.7, 0.92, 0.55),
	"ice": Color(0.85, 1.15, 1.55), "flame": Color(0.5, 0.38, 0.36), "sun": Color(1.5, 1.32, 0.85),
}


static func _palette(pal: String) -> Color:
	return PALETTES.get(pal, Color.WHITE)


## Recolour the golem's glowing core and eyes.
func _tint_glow(n: Node, c: Color) -> void:
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for s in mi.mesh.get_surface_count():
			var m := mi.mesh.surface_get_material(s)
			if m is StandardMaterial3D and String(m.resource_name) == "Glow":
				var g: StandardMaterial3D = m.duplicate()
				g.albedo_color = c
				g.emission = c
				mi.set_surface_override_material(s, g)


func _map(n: StringName) -> StringName:
	if avatar:
		match n:
			&"Idle": return &"Sword_Idle"
			&"Walk": return &"Walk"
			&"Run": return &"Jog_Fwd"
			&"Attack": return [&"Sword_Attack", &"Sword_Regular_A", &"Sword_Regular_B"].pick_random()
			&"Hit": return &"Hit_Chest"
			&"Death": return &"Death01"
	if n == &"Attack":
		var have := ATTACKS.filter(func(a): return anim.has_animation(a))
		return have.pick_random() if not have.is_empty() else n
	return n


func play(n: StringName, speed := 1.0) -> void:
	_base = n
	if _oneshot:
		return
	var a := _map(n)
	if avatar:
		avatar.play_base(a, 0.2, speed)
	elif anim.current_animation != a:
		anim.play(a, 0.2, speed)


func play_once(n: StringName) -> void:
	var a := _map(n)
	if avatar:
		avatar.play_once(a)
		return
	_oneshot = true
	anim.play(a, 0.1)
	anim.seek(0.0, false)


func play_death() -> void:
	var a := _map(&"Death")
	_oneshot = true
	if avatar:
		avatar._oneshot = true
		avatar.anim.play(a, 0.15)
	else:
		anim.play(a, 0.1)


func _done(n: StringName) -> void:
	if _oneshot and n != &"Death":
		_oneshot = false
		anim.play(_map(_base), 0.2)
