class_name Avatar
extends Node3D
## A player / NPC character: one skinned body model (all parts) with the parts of
## the chosen appearance shown, outfit colour variants as material overrides, the
## Universal Animation Library clips and weapon attachments on the hands.

signal anim_finished(name: StringName)

const BODY := {
	"male": "res://assets/characters/body_male.gltf",
	"female": "res://assets/characters/body_female.gltf",
}
const ANIM_LIBS := ["res://assets/animations/UAL1.glb", "res://assets/animations/UAL2.glb"]
const TEX := "res://assets/characters/textures/"

const HAIRS := {
	"male": ["Hair_SimpleParted", "Hair_Buzzed", "Hair_Long", "Hair_Beard"],
	"female": ["Hair_Long", "Hair_Buns", "Hair_BuzzedFemale", "Hair_SimpleParted"],
}
const HAIR_NAMES := {
	"male": ["Parted", "Close Crop", "Long Mane", "Bearded"],
	"female": ["Long Flowing", "Twin Buns", "Close Crop", "Parted"],
}
const HAIR_COLORS := [Color("17110e"), Color("3b2416"), Color("6b4423"), Color("a8783f"), Color("d9c28d"), Color("8c8c8c"), Color("7a231c"), Color("25324f")]
const SKIN_TONES := [Color(1.0, 0.93, 0.86), Color(1.06, 0.98, 0.9), Color(0.92, 0.82, 0.74), Color(0.78, 0.66, 0.56)]
const SKIN_NAMES := ["Sun-kissed", "Fair", "Olive", "Bronze"]

## Outfits per culture: parts shown + texture overrides (material name -> texture file).
const OUTFITS := {
	"east": [
		{"name": "Silk Robe", "parts": ["Outfit_Peasant_", "East_RobeSkirt"], "tex": {"MI_Peasant": "T_Peasant_East_BaseColor.png"}},
		{"name": "Crimson Lamellar", "parts": ["Outfit_Ranger_", "East_Pauldron_"], "hide": ["Outfit_Ranger_Head_Hood", "Outfit_Ranger_Acc_Pauldron"], "tex": {"MI_Ranger": "T_Ranger_East_BaseColor.png"}},
		{"name": "Vermilion Robe", "parts": ["Outfit_Peasant_", "East_RobeSkirt", "East_Pauldron_"], "tex": {"MI_Peasant": "T_Peasant_EastRed_BaseColor.png"}},
	],
	"west": [
		{"name": "Azure Ranger", "parts": ["Outfit_Ranger_", "West_Cloak"], "hide": ["Outfit_Ranger_Head_Hood"], "tex": {"MI_Ranger": "T_Ranger_West_BaseColor.png"}, "tint": {"M_Cloak": Color(0.25, 0.32, 0.62)}},
		{"name": "Hooded Ranger", "parts": ["Outfit_Ranger_"], "tex": {}},
		{"name": "Traveller", "parts": ["Outfit_Peasant_", "West_Cloak"], "tex": {"MI_Peasant": "T_Peasant_West_BaseColor.png"}, "tint": {"M_Cloak": Color(0.42, 0.3, 0.2)}},
	],
}

static var _anim_lib: AnimationLibrary
static var _tex_cache := {}

var appearance := {}
var model: Node3D
var skeleton: Skeleton3D
var anim: AnimationPlayer
var right_hand: BoneAttachment3D
var left_hand: BoneAttachment3D
var _base_anim := &"Idle"
var _oneshot := false


static func culture_of(archetype: String) -> String:
	return "west" if archetype == "western" else "east"


static func anim_library() -> AnimationLibrary:
	if _anim_lib:
		return _anim_lib
	_anim_lib = AnimationLibrary.new()
	for path in ANIM_LIBS:
		var scene: Node = load(path).instantiate()
		var ap: AnimationPlayer = scene.find_child("AnimationPlayer", true, false)
		for n in ap.get_animation_list():
			if _anim_lib.has_animation(n):
				continue
			var a: Animation = ap.get_animation(n).duplicate()
			# keep the character's own proportions: drop bone translation tracks except the hips
			for t in range(a.get_track_count() - 1, -1, -1):
				if a.track_get_type(t) == Animation.TYPE_POSITION_3D and not str(a.track_get_path(t)).ends_with(":pelvis") and not str(a.track_get_path(t)).ends_with(":root"):
					a.remove_track(t)
			_anim_lib.add_animation(n, a)
		scene.free()
	for n in ["Idle", "Walk", "Jog_Fwd", "Sprint", "Sword_Idle", "Idle_Shield", "Swim_Idle", "Swim_Fwd", "Crouch_Idle", "Sitting_Idle", "Idle_FoldArms", "Idle_Talking", "Spell_Simple_Idle", "Dance"]:
		if _anim_lib.has_animation(n):
			_anim_lib.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	return _anim_lib


static func texture(file: String) -> Texture2D:
	if not _tex_cache.has(file):
		_tex_cache[file] = load(TEX + file)
	return _tex_cache[file]


func setup(app: Dictionary) -> Avatar:
	appearance = app.duplicate()
	var gender: String = app.get("gender", "male")
	if model:
		model.queue_free()
	model = load(BODY[gender]).instantiate()
	add_child(model)
	skeleton = model.find_child("Skeleton3D", true, false)
	anim = AnimationPlayer.new()
	model.add_child(anim)
	anim.add_animation_library("", anim_library())
	anim.animation_finished.connect(_on_anim_finished)
	right_hand = _attach("hand_r")
	left_hand = _attach("hand_l")
	apply_appearance()
	if app.has("equip"):
		set_equipment(app.equip)
	play_base(&"Idle")
	return self


## Show the worn shop armour (see ArmorVisual). A helmet or hood hides the hair.
func set_equipment(equip: Dictionary) -> void:
	appearance.equip = equip.duplicate()
	apply_appearance()
	if ArmorVisual.apply(self, equip):
		for mi: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
			var n := String(mi.name)
			if n.begins_with("Hair_") and n != "Hair_Beard" or n == "East_StrawHat":
				mi.visible = false


func _attach(bone: String) -> BoneAttachment3D:
	var b := BoneAttachment3D.new()
	b.bone_name = bone
	skeleton.add_child(b)
	return b


func apply_appearance() -> void:
	var gender: String = appearance.get("gender", "male")
	var culture := culture_of(appearance.get("archetype", "eastern"))
	var outfits: Array = OUTFITS[culture]
	var outfit: Dictionary = outfits[clampi(appearance.get("outfit", 0), 0, outfits.size() - 1)]
	var hairs: Array = HAIRS[gender]
	var hair_name: String = hairs[clampi(appearance.get("hair", 0), 0, hairs.size() - 1)]
	var hat: bool = appearance.get("hat", false) and culture == "east"
	var hair_col: Color = HAIR_COLORS[clampi(appearance.get("hairColor", 0), 0, HAIR_COLORS.size() - 1)]
	var skin: Color = SKIN_TONES[clampi(appearance.get("skin", 0), 0, SKIN_TONES.size() - 1)]
	for mi: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
		var n := String(mi.name)
		var show := false
		if n in ["Head", "Eyes", "Brows"]:
			show = true
		elif n.begins_with("Hair_"):
			show = n == hair_name and not (hat and n == "Hair_Long")
		elif n == "East_StrawHat":
			show = hat
		else:
			for p: String in outfit.parts:
				if n.begins_with(p):
					show = true
			for h: String in outfit.get("hide", []):
				if n.begins_with(h):
					show = false
		mi.visible = show
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		if not show:
			continue
		for s in mi.get_surface_override_material_count():
			var base: Material = mi.mesh.surface_get_material(s)
			if not base is StandardMaterial3D:
				continue
			var mname := String(base.resource_name).get_slice(".", 0)
			var m: StandardMaterial3D = base
			var changed := false
			if outfit.tex.has(mname):
				m = base.duplicate()
				m.albedo_texture = texture(outfit.tex[mname])
				changed = true
			if outfit.get("tint", {}).has(mname):
				m = m.duplicate() if not changed else m
				m.albedo_color = outfit.tint[mname]
				changed = true
			if n.begins_with("Hair_") or n == "Brows":
				m = m.duplicate() if not changed else m
				m.albedo_color = hair_col * 2.2
				changed = true
			elif mname.contains("Superhero") or mname.contains("Regular"):
				m = m.duplicate() if not changed else m
				m.albedo_color = skin
				changed = true
			if m.cull_mode != BaseMaterial3D.CULL_DISABLED and (n.begins_with("Hair_") or n.begins_with("East_") or n.begins_with("West_")):
				m = m.duplicate() if not changed else m
				m.cull_mode = BaseMaterial3D.CULL_DISABLED
				changed = true
			mi.set_surface_override_material(s, m if changed else null)


## Hold weapons: scenes instanced on the hands (or cleared with null).
func set_weapons(main: PackedScene, off: PackedScene = null) -> void:
	for h in [right_hand, left_hand]:
		for c in h.get_children():
			c.queue_free()
	if main:
		right_hand.add_child(main.instantiate())
	if off:
		left_hand.add_child(off.instantiate())


func play_base(n: StringName, blend := 0.2, speed := 1.0) -> void:
	_base_anim = n
	if _oneshot:
		return
	if anim.current_animation != n:
		anim.play(n, blend, speed)
	else:
		anim.speed_scale = speed


func play_once(n: StringName, blend := 0.12, speed := 1.0) -> void:
	if not anim.has_animation(n):
		return
	_oneshot = true
	anim.speed_scale = 1.0
	anim.play(n, blend, speed)
	anim.seek(0.0, false)


func is_busy() -> bool:
	return _oneshot


func _on_anim_finished(n: StringName) -> void:
	if _oneshot:
		_oneshot = false
		anim.play(_base_anim, 0.25)
	anim_finished.emit(n)
