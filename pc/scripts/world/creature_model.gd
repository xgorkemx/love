class_name CreatureModel
extends Node3D
## Visual of a monster: either a procedural animal (assets/creatures/<family>.glb
## with Idle/Walk/Run/Attack/Hit/Death) or a humanoid Avatar with a monster
## outfit. Exposes the same small animation API for both.

const ANIMALS := ["boar", "wolf"]
## humanoid monster looks: outfit index per culture, tint, weapons
const HUMANOIDS := {
	"bandit": {"archetype": "western", "outfit": 0, "gender": "male", "weapon": "longsword", "offhand": "",
		"equip": {"chest": "shop_protector_chest_1", "head": "shop_protector_head_1"}},
	"banditArcher": {"archetype": "western", "outfit": 1, "gender": "female", "weapon": "", "offhand": "bow"},
}

var avatar: Avatar
var anim: AnimationPlayer
var family := ""
var _oneshot := false
var _base := &"Idle"


func setup(key: String, def: Dictionary, palette_seed := 0) -> void:
	family = def.get("model", "humanoid")
	var scale_f: float = def.get("scale", 1.0)
	if family in ANIMALS:
		var n: Node3D = load("res://assets/creatures/%s.glb" % family).instantiate()
		add_child(n)
		anim = n.find_child("AnimationPlayer", true, false)
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
			for s in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(s)
				if m is StandardMaterial3D and String(m.resource_name) == "Fur":
					var fm: StandardMaterial3D = m.duplicate()
					fm.vertex_color_use_as_albedo = true
					fm.albedo_color = _palette(def.get("pal", ""))
					fm.roughness = 0.95
					mi.set_surface_override_material(s, fm)
		for a in ["Idle", "Walk", "Run"]:
			if anim.has_animation(a):
				anim.get_animation(a).loop_mode = Animation.LOOP_LINEAR
		anim.animation_finished.connect(_done)
		scale = Vector3.ONE * scale_f * (1.15 if family == "wolf" else 1.0)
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


static func _palette(pal: String) -> Color:
	match pal:
		"boar": return Color(1.0, 0.92, 0.85)
		"fox": return Color(1.6, 0.9, 0.5)
		"jackal": return Color(1.3, 1.05, 0.7)
		"wolf": return Color(1.0, 1.0, 1.0)
		"shadow": return Color(0.4, 0.38, 0.45)
	return Color.WHITE


func _map(n: StringName) -> StringName:
	if avatar:
		match n:
			&"Idle": return &"Sword_Idle"
			&"Walk": return &"Walk"
			&"Run": return &"Jog_Fwd"
			&"Attack": return [&"Sword_Attack", &"Sword_Regular_A", &"Sword_Regular_B"].pick_random()
			&"Hit": return &"Hit_Chest"
			&"Death": return &"Death01"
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
