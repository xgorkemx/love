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

## Hairstyles by the index stored in appearance.hair: the kit's four first (saved
## characters keep them), then the sculpted styles of the preset characters
## (tools/pc/hair_<gender>.py). Only one is shown at a time.
const HAIRS := {
	"male": ["Hair_SimpleParted", "Hair_Buzzed", "Hair_Long", "Hair_Beard",
		"Hair_Topknot", "Hair_LowPonytail", "Hair_SlickedKnot", "Hair_CrownBun", "Hair_WarriorCut", "Hair_LongFlowing"],
	"female": ["Hair_Long", "Hair_Buns", "Hair_BuzzedFemale", "Hair_SimpleParted",
		"Hair_Chignon", "Hair_TwinBuns", "Hair_StraightBangs", "Hair_HighPonytail", "Hair_SideSwept", "Hair_HalfUp", "Hair_SideBraid"],
}
const HAIR_NAMES := {
	"male": ["Parted", "Close Crop", "Long Mane", "Bearded",
		"Topknot", "Low Ponytail", "Slicked Knot", "Crown Bun", "Warrior Cut", "Flowing Mane"],
	"female": ["Long Flowing", "Twin Buns", "Close Crop", "Parted",
		"Chignon", "Double Buns", "Straight Bangs", "High Ponytail", "Side Swept", "Half Up", "Side Braid"],
}
## Facial hair is worn together with a hairstyle (a preset's "facialHair"); only a
## mask-like hat hides it, a helmet does not.
const FACIAL_HAIRS := ["Hair_Beard", "Hair_MoustacheGoatee"]
## Styles that come through the bamboo straw hat: hidden while it is worn (the
## kit's long hair, the looped chignon and the high ponytail; every other style,
## the men's topknot and crown bun too, sits inside its cone).
const HAT_HIDES := ["Hair_Long", "Hair_Chignon", "Hair_HighPonytail"]
## The sculpted styles bring their own knot, band, pins and ribbons: the looks'
## cloth topknot wrap (L_Topknot) and hair ornament (L_Ornament), made for the
## kit's hair, are not put over them.
const OWN_KNOT := ["Hair_Topknot", "Hair_LowPonytail", "Hair_SlickedKnot", "Hair_CrownBun", "Hair_WarriorCut", "Hair_LongFlowing",
	"Hair_Chignon", "Hair_TwinBuns", "Hair_StraightBangs", "Hair_HighPonytail", "Hair_SideSwept", "Hair_HalfUp", "Hair_SideBraid"]
## The preset characters (tools/pc/presets_<gender>.json, written here by
## body_presets.write_presets): a face (blend shape FaceN on the head pieces), a
## face and an eye texture, a hairstyle, facial hair and a fit build.
const PRESETS_FILE := "res://assets/characters/presets.json"
## build parameter -> the bones it scales (tools/pc/body_presets.py PARAMS)
const BUILD_BONES := {
	"head": ["Head"], "neck": ["neck_01"], "chest": ["spine_03"], "waist": ["spine_01"], "belly": ["spine_02"],
	"hips": ["pelvis"], "shoulders": ["clavicle_l", "clavicle_r"], "upperarm": ["upperarm_l", "upperarm_r"],
	"forearm": ["lowerarm_l", "lowerarm_r"], "hand": ["hand_l", "hand_r"], "thigh": ["thigh_l", "thigh_r"],
	"calf": ["calf_l", "calf_r"], "foot": ["foot_l", "foot_r"],
}
const HAIR_COLORS := [Color("17110e"), Color("3b2416"), Color("6b4423"), Color("a8783f"), Color("d9c28d"), Color("8c8c8c"), Color("7a231c"), Color("25324f"), Color("2a6b66")]
const SKIN_TONES := [Color(1.0, 0.93, 0.86), Color(1.06, 0.98, 0.9), Color(0.92, 0.82, 0.74), Color(0.78, 0.66, 0.56)]
const SKIN_NAMES := ["Sun-kissed", "Fair", "Olive", "Bronze"]

## The six original looks, three per body (stored in appearance.outfit 0-2).
## Each look shows garment parts built in Blender from the body itself
## (tools/pc/build_characters.py), coloured [main, trim] here, and comes with a
## hairstyle and hair colour (the player can still change both).
const LOOKS := {
	"male": [
		{"name": "Wanderer", "hair": 0, "hairColor": 3, "parts": {
			"L_Shirt": [Color(0.95, 0.88, 0.74), Color(0.82, 0.72, 0.56)],
			"L_Trousers": [Color(0.36, 0.35, 0.36), Color(0.28, 0.27, 0.27)],
			"L_Boots": [Color(0.62, 0.44, 0.28), Color(0.42, 0.29, 0.18)],
			"L_Belt": [Color(0.42, 0.27, 0.15)], "L_Belt_Buckle": [Color(0.9, 0.75, 0.42)],
			"L_Strap": [Color(0.5, 0.33, 0.19)], "L_Pauldron_L": [Color(0.55, 0.38, 0.22)]}},
		{"name": "Blade Disciple", "hair": 0, "hairColor": 5, "parts": {
			"L_Tunic": [Color(0.96, 0.96, 0.93), Color(0.3, 0.68, 0.55)],
			"L_TunicSkirt": [Color(0.96, 0.96, 0.93), Color(0.3, 0.68, 0.55)],
			"L_Collar": [Color(0.96, 0.96, 0.93), Color(0.3, 0.68, 0.55)],
			"L_WideTrousers": [Color(0.86, 0.87, 0.85), Color(0.3, 0.68, 0.55)],
			"L_Sash": [Color(0.28, 0.6, 0.5), Color(0.92, 0.9, 0.8)],
			"L_ShinWraps": [Color(0.92, 0.92, 0.9)], "L_ArmWraps": [Color(0.3, 0.62, 0.52)],
			"L_Shoes": [Color(0.22, 0.22, 0.22), Color(0.3, 0.68, 0.55)], "L_Topknot": []}},
		{"name": "Fist Monk", "hair": 1, "hairColor": 0, "parts": {
			"L_WideTrousers": [Color(0.5, 0.4, 0.3), Color(0.36, 0.27, 0.2)],
			"L_Sash": [Color(0.8, 0.22, 0.16), Color(0.95, 0.8, 0.45)],
			"L_ShinWraps": [Color(0.9, 0.86, 0.78)], "L_ArmWraps": [Color(0.9, 0.86, 0.78)],
			"L_Headband": [Color(0.82, 0.18, 0.14)], "L_Headband_Tail": [Color(0.82, 0.18, 0.14)],
			"L_Tattoo": [Color(1, 1, 1)], "L_Shoes": [Color(0.25, 0.2, 0.17), Color(0.18, 0.14, 0.12)]}},
	],
	"female": [
		{"name": "Crimson Dancer", "hair": 0, "hairColor": 6, "parts": {
			"L_Dress": [Color(0.86, 0.2, 0.17), Color(0.98, 0.82, 0.45)],
			"L_DressSkirt": [Color(0.86, 0.2, 0.17), Color(0.98, 0.82, 0.45)],
			"L_Collar": [Color(0.86, 0.2, 0.17), Color(0.98, 0.82, 0.45)],
			"L_Sleeves": [Color(0.2, 0.18, 0.19), Color(0.98, 0.82, 0.45)],
			"L_Boots": [Color(0.22, 0.2, 0.2), Color(0.45, 0.38, 0.3)]}},
		{"name": "Sand Rover", "hair": 3, "hairColor": 8, "parts": {
			"L_CropTop": [Color(0.66, 0.48, 0.32), Color(0.45, 0.31, 0.19)],
			"L_ShortSkirt": [Color(0.66, 0.48, 0.32), Color(0.45, 0.31, 0.19)],
			"L_Belt": [Color(0.4, 0.26, 0.15)], "L_Belt_Buckle": [Color(0.85, 0.72, 0.45)],
			"L_Boots": [Color(0.6, 0.43, 0.27), Color(0.42, 0.29, 0.17)],
			"L_ArmWraps": [Color(0.6, 0.43, 0.27)]}},
		{"name": "Court Lady", "hair": 1, "hairColor": 0, "parts": {
			"L_Robe": [Color(0.5, 0.62, 0.9), Color(0.96, 0.84, 0.5)],
			"L_RobeSkirt": [Color(0.5, 0.62, 0.9), Color(0.96, 0.84, 0.5)],
			"L_Collar": [Color(0.94, 0.94, 0.97), Color(0.96, 0.84, 0.5)],
			"L_Sash": [Color(0.95, 0.8, 0.42), Color(0.8, 0.25, 0.2)],
			"L_Ornament": [Color(1, 1, 1)], "L_Shoes": [Color(0.4, 0.5, 0.8), Color(0.96, 0.84, 0.5)]}},
	],
}

## Body regions (Body_<name>) a garment covers completely: they are hidden
## under it, so the skin never pokes through while animating.
const COVERS := {
	"L_Shirt": ["Torso", "UpperArms"], "L_Tunic": ["Torso"], "L_Dress": ["Torso"],
	"L_Sleeves": ["UpperArms", "LowerArms"], "L_Robe": ["Torso", "UpperArms", "LowerArms", "Hips"],
	"L_Trousers": ["Hips", "Thighs", "Calves"], "L_WideTrousers": ["Hips", "Thighs"],
	"L_Boots": ["Feet"], "L_Shoes": ["Feet"],
}
## Equipment slot that replaces a look part when shop armour is worn there.
const ZONE := {
	"L_Shirt": "chest", "L_Tunic": "chest", "L_TunicSkirt": "chest", "L_Dress": "chest", "L_DressSkirt": "chest",
	"L_CropTop": "chest", "L_ShortSkirt": "chest", "L_Robe": "chest", "L_RobeSkirt": "chest", "L_Collar": "chest",
	"L_Strap": "chest", "L_Belt": "chest", "L_Belt_Buckle": "chest", "L_Sash": "chest", "L_Tattoo": "chest", "L_Sleeves": "chest",
	"L_Pauldron_L": "shoulders", "L_Trousers": "legs", "L_WideTrousers": "legs", "L_ShinWraps": "legs",
	"L_Boots": "feet", "L_Shoes": "feet", "L_ArmWraps": "hands",
	"L_Headband": "head", "L_Headband_Tail": "head", "L_Ornament": "head", "L_Topknot": "head",
}

static var _anim_lib: AnimationLibrary
static var _tex_cache := {}
static var _mat_cache := {}
static var _presets := {}

var appearance := {}
var model: Node3D
var skeleton: Skeleton3D
var anim: AnimationPlayer
var right_hand: BoneAttachment3D
var left_hand: BoneAttachment3D
var jewels: Array[Node3D] = []      # earring / necklace attachments (JewelryVisual)
var pose: PoseLayer               # run lean and riding seat on top of the clips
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
	_anim_lib.add_animation(RUN, _make_run(_anim_lib.get_animation(&"Jog_Fwd")))
	var ride: Animation = _anim_lib.get_animation(&"Driving").duplicate()
	ride.loop_mode = Animation.LOOP_LINEAR
	_anim_lib.add_animation(RIDE, ride)
	for n in ["Idle", "Walk", "Jog_Fwd", "Sprint", "Sword_Idle", "Idle_Shield", "Swim_Idle", "Swim_Fwd", "Crouch_Idle", "Sitting_Idle", "Idle_FoldArms", "Idle_Talking", "Spell_Simple_Idle", "Dance"]:
		if _anim_lib.has_animation(n):
			_anim_lib.get_animation(n).loop_mode = Animation.LOOP_LINEAR
	return _anim_lib


## The run used while moving: Jog_Fwd is a bounding, cartoon run (2.8 m per
## step, long airborne phases, big splits). This calms it into a natural run:
## every joint swings RUN_AMP of its original arc around its average pose,
## the hips bounce less, and the clip is sped up so that the planted foot
## slides back exactly at the ground speed (Player.WALK_SPEED, about 170
## steps a minute). The tempo is baked in, so speed 1.0 is right everywhere
## (remote players too).
const RUN := &"Run"
## In the saddle (Mount): seated with the hands forward on the reins; the
## PoseLayer turns the chair seat into a riding seat.
const RIDE := &"Ride"
const RUN_AMP := {"thigh": 0.74, "calf": 0.8, "foot": 0.75, "ball": 0.7, "upperarm": 0.72, "lowerarm": 0.85,
	"clavicle": 0.7, "spine": 0.6, "neck": 0.5, "Head": 0.5, "pelvis": 0.7}
const RUN_BOB := 0.55             # share of the hips' up-down bounce kept
const RUN_NATURAL := 6.2          # Jog_Fwd's own ground speed (planted foot, m/s)
const RUN_STRIDE := 0.795         # its step length after RUN_AMP (measured: planted-foot speed)
const RUN_SPEED := 6.6            # = Player.WALK_SPEED


static func _make_run(src: Animation) -> Animation:
	var a: Animation = src.duplicate()
	# the stride shrinks with the leg swing: the clip must run that much
	# faster (and a little more for the higher speed) to keep the feet planted
	var tempo := RUN_SPEED / (RUN_NATURAL * RUN_STRIDE)
	for t in a.get_track_count():
		var path := String(a.track_get_path(t))
		var bone := path.get_slice(":", 1)
		var typ := a.track_get_type(t)
		var n := a.track_get_key_count(t)
		if typ == Animation.TYPE_ROTATION_3D and n > 1:
			var amp := 1.0
			for k in RUN_AMP:
				if bone.begins_with(k):
					amp = float(RUN_AMP[k])
					break
			if amp < 1.0:
				var q0: Quaternion = a.track_get_key_value(t, 0)
				var acc := Vector4.ZERO
				for i in n:
					var q: Quaternion = a.track_get_key_value(t, i)
					if q.dot(q0) < 0.0:
						q = -q
					acc += Vector4(q.x, q.y, q.z, q.w)
				var mean := Quaternion(acc.x, acc.y, acc.z, acc.w).normalized()
				for i in n:
					var q: Quaternion = a.track_get_key_value(t, i)
					a.track_set_key_value(t, i, mean.slerp(q, amp))
		elif typ == Animation.TYPE_POSITION_3D and bone == "pelvis" and n > 1:
			var my := 0.0
			for i in n:
				my += (a.track_get_key_value(t, i) as Vector3).y
			my /= n
			for i in n:
				var p: Vector3 = a.track_get_key_value(t, i)
				p.y = my + (p.y - my) * RUN_BOB
				a.track_set_key_value(t, i, p)
		# bake the tempo: keys earlier, clip shorter
		for i in n:
			a.track_set_key_time(t, i, a.track_get_key_time(t, i) / tempo)
	a.length = src.length / tempo
	a.loop_mode = Animation.LOOP_LINEAR
	return a


static func texture(file: String) -> Texture2D:
	if not _tex_cache.has(file):
		_tex_cache[file] = load(TEX + file)
	return _tex_cache[file]


func setup(app: Dictionary) -> Avatar:
	appearance = app.duplicate()
	add_to_group("avatars")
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
	pose = PoseLayer.new()
	pose.avatar = self
	skeleton.add_child(pose)
	right_hand = _attach("hand_r")
	left_hand = _attach("hand_l")
	jewels.clear()
	apply_appearance()
	if app.has("equip"):
		set_equipment(app.equip)
	play_base(&"Idle")
	return self


## Show the worn shop armour (Blender-made pieces, see ArmorVisual).
func set_equipment(equip: Dictionary) -> void:
	appearance.equip = equip.duplicate()
	apply_appearance()


func _attach(bone: String) -> BoneAttachment3D:
	var b := BoneAttachment3D.new()
	b.bone_name = bone
	skeleton.add_child(b)
	return b


## The preset characters of a body (Dictionaries; empty without the file).
static func presets_for(gender: String) -> Array:
	if _presets.is_empty():
		_presets = {"male": [], "female": []}
		var f := FileAccess.open(PRESETS_FILE, FileAccess.READ)
		if f:
			var d: Variant = JSON.parse_string(f.get_as_text())
			if d is Dictionary:
				for g in ["male", "female"]:
					if d.get(g) is Array:
						_presets[g] = d[g]
	return _presets.get(gender, [])


## The preset of an appearance, or {} (preset -1: the plain body of the characters made before them).
static func preset_of(app: Dictionary) -> Dictionary:
	var ps := presets_for(app.get("gender", "male"))
	var i := int(app.get("preset", -1))
	return ps[i] if i >= 0 and i < ps.size() else {}


## Choose preset `i` for an appearance: its face and build, and its hairstyle,
## hair colour and complexion to start with (the player can still change those).
static func take_preset(app: Dictionary, i: int) -> void:
	app.preset = i
	var p := preset_of(app)
	if p.is_empty():
		return
	var hi: int = HAIRS[app.get("gender", "male")].find(String(p.get("hair", "")))
	if hi >= 0:
		app.hair = hi
	app.hairColor = clampi(int(p.get("hairColour", 0)), 0, HAIR_COLORS.size() - 1)
	app.skin = clampi(int(p.get("skin", 0)), 0, SKIN_TONES.size() - 1)


static func looks_for(gender: String) -> Array:
	return LOOKS.get(gender, LOOKS.male)


## The look (LOOKS entry) of an appearance; old saves keep their 0-2 index.
static func look_of(app: Dictionary) -> Dictionary:
	var ls := looks_for(app.get("gender", "male"))
	return ls[clampi(int(app.get("outfit", 0)), 0, ls.size() - 1)]


## The worn Item Mall dress of an appearance, or {}.
static func costume_of(app: Dictionary) -> Dictionary:
	return ItemMall.worn_extra(app, "dress")


func apply_appearance() -> void:
	var gender: String = appearance.get("gender", "male")
	var lk := look_of(appearance)
	var dress := costume_of(appearance)
	# a worn Item Mall dress replaces the outfit and covers the armour
	# (an appearance may bring its own garment colours: "parts", e.g. NPCs)
	var looks: Dictionary = appearance.get("parts", lk.parts) if dress.is_empty() else {}
	var hairs: Array = HAIRS[gender]
	var hair_name: String = hairs[clampi(int(appearance.get("hair", 0)), 0, hairs.size() - 1)]
	var hair_col: Color = HAIR_COLORS[clampi(int(appearance.get("hairColor", 0)), 0, HAIR_COLORS.size() - 1)]
	var skin: Color = SKIN_TONES[clampi(int(appearance.get("skin", 0)), 0, SKIN_TONES.size() - 1)]
	# shop armour worn: slot -> [category, set]
	# (a worn costume covers the armour visually)
	var worn := {} if not dress.is_empty() else ArmorVisual.worn(appearance.get("equip", {}))
	# Item Mall hat / attachment: a hat covers the helmet (and the hair, unless
	# it is a tiara-like piece)
	var mall_hat := ItemMall.worn_extra(appearance, "hat")
	var extras := {}
	var covered := {}
	for it: Dictionary in [dress, mall_hat, ItemMall.worn_extra(appearance, "attachment")]:
		if not it.is_empty():
			extras[it.part] = it.colors
			for r: String in it.get("covers", []):
				covered[r] = true
	if not mall_hat.is_empty():
		worn.erase("head")
	var helmet := worn.has("head") or not mall_hat.is_empty()
	var hide_hair: bool = worn.has("head") or (not mall_hat.is_empty() and not mall_hat.get("hair", false))
	var hide_beard: bool = mall_hat.get("face", false)
	var hat: bool = appearance.get("hat", false) and not helmet
	var preset := preset_of(appearance)
	var face: String = preset.get("face", "")
	var facial: String = preset.get("facialHair", "")
	var face_tex: Texture2D = texture(preset.faceTex) if String(preset.get("faceTex", "")) != "" else null
	var eye_tex: Texture2D = texture(preset.eyeTex) if String(preset.get("eyeTex", "")) != "" else null
	var shown := {}
	for p: String in looks:
		var zone: String = ZONE.get(p, "")
		if not worn.has(zone) and not (zone == "head" and helmet):
			shown[p] = looks[p]
			for r: String in COVERS.get(p, []):
				covered[r] = true
	for slot: String in worn:
		for r: String in ArmorVisual.covers(slot, worn[slot][0]):
			covered[r] = true
	for mi: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
		if is_attached(mi):
			continue                          # held weapons and jewellery are not body parts
		var n := String(mi.name)
		var show := false
		var armour := ""
		if n in ["Eyes", "Brows"]:
			show = true
		elif n.begins_with("Body_"):
			show = not covered.has(n.substr(5))
		elif n in FACIAL_HAIRS:
			# worn with the hair (a helmet leaves it); only a mask-like hat hides it
			show = (n == hair_name or n == facial) and not hide_beard
		elif n.begins_with("Hair_"):
			show = n == hair_name and not hide_hair and not (hat and n in HAT_HIDES)
		elif n == "East_StrawHat":
			show = hat
		elif n == "L_Topknot" or n == "L_Ornament":
			show = shown.has(n) and not hair_name in OWN_KNOT
		elif n.begins_with("L_"):
			show = shown.has(n)
		elif n.begins_with("A_"):
			armour = ArmorVisual.slot_of(n, worn)
			show = armour != ""
		elif n.begins_with("X_"):
			show = extras.has(n)
		mi.visible = show
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		_park(mi, show)
		if not show:
			continue
		_set_face(mi, face)
		for s in mi.mesh.get_surface_count():
			var base: Material = mi.mesh.surface_get_material(s)
			if not base is StandardMaterial3D:
				continue
			var mname := String(base.resource_name).get_slice(".", 0)
			var m: Material = null
			if armour != "":
				m = ArmorVisual.material(worn[armour][0], worn[armour][1], mname.trim_prefix("AM_"))
			elif n == "L_Topknot":
				m = _tinted(base, hair_col * 1.6 if s == 0 else Color(0.3, 0.6, 0.5))
			elif n.begins_with("X_"):
				m = _tinted(base, Color.html(extras[n].get(mname, "ffffff")))
			elif n.begins_with("L_"):
				var cols: Array = shown[n]
				m = _tinted(base, cols[mini(s, cols.size() - 1)] if cols.size() > 0 else Color.WHITE)
			elif mname.begins_with("M_Orn_"):
				m = null                          # the hair's gold, jade and ribbon keep their own colours
			elif n.begins_with("Hair_") or n == "Brows":
				m = _tinted(base, hair_col * 2.2)
			elif mname.contains("Superhero") or mname.contains("Regular"):
				m = _tinted(base, skin)
				if n == "Body_Head" and face_tex:
					m = _retextured(m, face_tex)  # the preset's face painted on the head
			elif n == "East_StrawHat":
				m = _tinted(base, Color.WHITE)
			if n == "Eyes" and eye_tex:
				m = _retextured(base, eye_tex)    # the preset's eye colour
			# Ultra: rim light, metal clearcoat, skin subsurface scattering
			if n != "Eyes":
				var kind := ""
				if mname.contains("Superhero") or mname.contains("Regular"):
					kind = "skin"
				elif (n.begins_with("Hair_") or n == "Brows" or n == "L_Topknot") and not mname.begins_with("M_Orn_"):
					kind = "hair"
				m = Gfx.dress(m if m else base, kind)
				if m == base:
					m = null
			mi.set_surface_override_material(s, m)
	JewelryVisual.apply(self)          # earrings and necklace, over the clothes
	if model:
		model.scale = body_scale(appearance)
	if pose:
		pose.set_build(build_scales(preset.get("build", {}), skeleton))


## A hidden part gives up its mesh until it is shown again (kept in the node's meta).
## Every skinned mesh in the tree costs each avatar its own GPU copy of the vertices,
## shown or not: ~12 MB for the ~200 parts of a body, of which a dozen are worn.
## Hundreds of city folk and monsters filled the GPU (software Vulkan crashed in the
## world); with the hidden parts parked an avatar costs ~0.3 MB.
static func _park(mi: MeshInstance3D, show: bool) -> void:
	if show:
		if mi.mesh == null and mi.has_meta("parked_mesh"):
			mi.mesh = mi.get_meta("parked_mesh")
	elif mi.mesh != null:
		mi.set_meta("parked_mesh", mi.mesh)
		mi.mesh = null


## The preset's face on a mesh: its blend shape FaceN full, the other faces off
## ("" leaves them all off: the plain head).
static func _set_face(mi: MeshInstance3D, face: String) -> void:
	var mesh := mi.mesh as ArrayMesh
	if mesh == null or mesh.get_blend_shape_count() == 0:
		return
	for i in mesh.get_blend_shape_count():
		var bn := String(mesh.get_blend_shape_name(i))
		if bn.begins_with("Face"):
			mi.set_blend_shape_value(i, 1.0 if bn == face else 0.0)


## bone index -> its own uniform local scale for a build: each bone's factor over
## its parent's, as in Blender (tools/pc/body_presets.apply_blender) and Unity (PhysiqueBones).
static func build_scales(build: Dictionary, sk: Skeleton3D) -> Dictionary:
	var own := {}
	for k: String in build:
		for b: String in BUILD_BONES.get(k, []):
			own[b] = clampf(float(build[k]), 0.85, 1.15)
	var out := {}
	if own.is_empty() or sk == null:
		return out
	for i in sk.get_bone_count():
		var mine: float = own.get(sk.get_bone_name(i), 1.0)
		var par := sk.get_bone_parent(i)
		var pf: float = own.get(sk.get_bone_name(par), 1.0) if par >= 0 else 1.0
		if absf(mine / pf - 1.0) > 1e-4:
			out[i] = mine / pf
	return out


## A shared, cached copy of `base` showing another albedo texture.
static func _retextured(base: BaseMaterial3D, tex: Texture2D) -> BaseMaterial3D:
	var key := "%d|tex%d" % [base.get_instance_id(), tex.get_instance_id()]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m: BaseMaterial3D = base.duplicate()
	m.albedo_texture = tex
	_mat_cache[key] = m
	return m


## The size of a body: five heights (3 % apart) and five weights (5 % apart in
## width); 2 is the middle one, and what a character without the fields has.
static func body_scale(app: Dictionary) -> Vector3:
	var h := 1.0 + (clampi(int(app.get("height", 2)), 0, 4) - 2) * 0.03
	var w := h * (1.0 + (clampi(int(app.get("weight", 2)), 0, 4) - 2) * 0.05)
	return Vector3(w, h, w)


## True for a mesh held in a hand or worn as jewellery (not a body part).
func is_attached(mi: Node) -> bool:
	if right_hand.is_ancestor_of(mi) or left_hand.is_ancestor_of(mi):
		return true
	for j in jewels:
		if is_instance_valid(j) and j.is_ancestor_of(mi):
			return true
	return false


## A shared, cached copy of `base` with another albedo colour (two-sided cloth).
static func _tinted(base: StandardMaterial3D, col: Color) -> StandardMaterial3D:
	var key := "%d|%s" % [base.get_instance_id(), col.to_html()]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m: StandardMaterial3D = base.duplicate()
	m.albedo_color = col
	var name := String(base.resource_name)
	if not name.contains("Superhero") and not name.contains("Eyes"):
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	if name.begins_with("M_Veil") or name.begins_with("M_Ice"):
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	elif col.a < 1.0:
		m.albedo_color.a = 1.0
	if name.begins_with("M_Glow"):
		m.emission_enabled = true
		m.emission = col
		m.emission_energy_multiplier = 1.6
	if name.begins_with("M_Tattoo"):
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		m.alpha_scissor_threshold = 0.4
	_mat_cache[key] = m
	return m


## How a held model sits in the hand bone's frame. The hand bones' axes:
## +Y runs from the wrist along the fingers, +Z along the knuckles toward the
## thumb, and the palm faces -X on the right hand, +X on the left (mirrored).
## The models: grip at the origin, blade / limbs along +Y, blades flat in X;
## shields face +Z with the handle behind along X; bow strings on +Z.
##   blade:  the grip runs through the fist along the knuckles, blade out of
##           the thumb side, edges in the fingers' plane
##   shield: the handle in the fist, the inside against the forearm and the
##           face out past the back of the hand, the top toward the elbow
##   bow:    the grip in the fist, upper limb above the thumb, string on the
##           back-of-hand side (toward the archer)
const GRIP := 0.08            # wrist -> the middle of the closed fist (m)
const PALM := 0.024           # from the bone line toward the palm
static func mount(kind: String) -> Transform3D:
	match kind:
		"shield":
			# handle 6.5 cm behind the face: put the face that far out past the fist
			return Transform3D(Basis(Vector3(0, 0, -1), Vector3(0, -1, 0), Vector3(-1, 0, 0)), Vector3(PALM - 0.065, GRIP, 0))
		"bow":
			return Transform3D(Basis(Vector3(0, -1, 0), Vector3(0, 0, 1), Vector3(-1, 0, 0)), Vector3(PALM, GRIP, 0))
	return Transform3D(Basis(Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(1, 0, 0)), Vector3(-PALM, GRIP, 0))


static func held_kind(ps: PackedScene) -> String:
	var f := ps.resource_path.get_file()
	return "shield" if f.begins_with("shield") else ("bow" if f.begins_with("bow") else "blade")


## Hold weapons: scenes instanced on the hands (or cleared with null), each
## mounted in the fist (mount()) with its enhancement glow (+0 = none).
func set_weapons(main: PackedScene, off: PackedScene = null, main_plus := 0, off_plus := 0) -> void:
	for h in [right_hand, left_hand]:
		for c in h.get_children():
			c.queue_free()
	for e in [[main, right_hand, main_plus], [off, left_hand, off_plus]]:
		if e[0] == null:
			continue
		var n: Node3D = (e[0] as PackedScene).instantiate()
		n.transform = mount(held_kind(e[0]))
		(e[1] as Node3D).add_child(n)
		n.set_meta("plus", e[2])
		if e[2] > 0 or Gfx.ultra():
			WeaponGlow.apply(n, e[2])
	_setup_bow_draw()
	_apply_infusion()


var bow_drawer: BowDraw


## A bow in the left hand gets the draw modifier (see BowDraw).
func _setup_bow_draw() -> void:
	if bow_drawer:
		bow_drawer.queue_free()
		bow_drawer = null
	for n in left_hand.get_children():
		if n.is_queued_for_deletion() or not n is Node3D or not n.has_meta("plus"):
			continue
		if n.scene_file_path.get_file().begins_with("bow"):
			bow_drawer = BowDraw.new()
			bow_drawer.name = "BowDraw"
			skeleton.add_child(bow_drawer)
			bow_drawer.setup(skeleton, n)


## Draw the held bow for `dur` seconds (an arrow of colour `look` in the right
## hand) and let go; the caller releases the projectile at the end.
func bow_draw(dur: float, look := "arrow") -> void:
	if bow_drawer:
		bow_drawer.shoot(dur, look)


## Where shot arrows leave from (the bow hand), or null without a bow.
func bow_point() -> Variant:
	if bow_drawer and is_instance_valid(bow_drawer.bow):
		return bow_drawer.bow.global_position
	return null


## Rebuild the body and weapon materials after the graphics level changed
## (Ultra uses richer materials, see Gfx.dress).
func refresh_materials() -> void:
	apply_appearance()
	for h in [right_hand, left_hand]:
		for n in h.get_children():
			if n.has_meta("plus"):
				WeaponGlow.apply(n, int(n.get_meta("plus")))


var _infuse_el := ""


## Show (el = fire / ice / light) or remove ("") the weapon infusion aura.
func set_infusion(el: String) -> void:
	if el == _infuse_el:
		return
	_infuse_el = el
	_apply_infusion()


func _apply_infusion() -> void:
	for h in [right_hand, left_hand]:
		var old: Node = h.get_node_or_null("InfusionAura")
		if old:
			h.remove_child(old)
			old.queue_free()
	if _infuse_el == "" or not is_inside_tree():
		return
	var hand: Node3D = right_hand if right_hand.get_child_count() > 0 else left_hand
	SkillFx.weapon_aura(hand, _infuse_el)


## Hold what character `c` wears (Props.held), glowing by its + levels.
func hold_equipment(c: Dictionary) -> void:
	var h := Props.held(c.archetype, c.get("equip", {}))
	var wp := Items.plus_of(c, "weapon")
	var sp := Items.plus_of(c, "shield")
	if c.archetype == "archer":
		set_weapons(null, h[1], 0, wp)
	else:
		set_weapons(h[0], h[1], wp, sp)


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
