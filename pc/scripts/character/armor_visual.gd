class_name ArmorVisual
## How the shop armour sets look when worn (original art).
##
## The pieces are modelled in Blender from the character body itself
## (tools/pc/build_characters.py, parts A_<category>_<slot>[_extra]): they are
## skinned like the body, so they fit and follow every animation. The category
## sets the cut and texture (Armor = laced lamellar plates, Protector = leather,
## Garment = cloth / silk robes) and the set (Lv 1-8, 9-16, 17-24) the colours:
## materials AM_main / AM_trim / AM_accent are recoloured here.

## [main, trim, accent] colours, metallic, roughness per category and set.
const LOOKS := {
	"armor": [
		{"main": Color(0.56, 0.57, 0.6), "trim": Color(0.42, 0.3, 0.17), "accent": Color(0.35, 0.36, 0.38), "metal": 0.6, "rough": 0.45},
		{"main": Color(0.42, 0.07, 0.05), "trim": Color(0.82, 0.62, 0.25), "accent": Color(0.08, 0.07, 0.07), "metal": 0.35, "rough": 0.3},
		{"main": Color(0.1, 0.36, 0.3), "trim": Color(0.95, 0.75, 0.3), "accent": Color(0.75, 0.6, 0.22), "metal": 0.75, "rough": 0.28},
	],
	"protector": [
		{"main": Color(0.42, 0.27, 0.15), "trim": Color(0.25, 0.16, 0.09), "accent": Color(0.55, 0.55, 0.55), "metal": 0.0, "rough": 0.85},
		{"main": Color(0.14, 0.19, 0.3), "trim": Color(0.5, 0.36, 0.18), "accent": Color(0.8, 0.62, 0.3), "metal": 0.1, "rough": 0.7},
		{"main": Color(0.4, 0.37, 0.33), "trim": Color(0.88, 0.86, 0.8), "accent": Color(0.5, 0.42, 0.3), "metal": 0.25, "rough": 0.6},
	],
	"garment": [
		{"main": Color(0.82, 0.76, 0.62), "trim": Color(0.45, 0.3, 0.18), "accent": Color(0.6, 0.45, 0.3), "metal": 0.0, "rough": 0.95},
		{"main": Color(0.1, 0.42, 0.45), "trim": Color(0.85, 0.66, 0.28), "accent": Color(0.6, 0.12, 0.1), "metal": 0.0, "rough": 0.55},
		{"main": Color(0.78, 0.76, 0.92), "trim": Color(0.82, 0.84, 0.9), "accent": Color(0.35, 0.3, 0.6), "metal": 0.2, "rough": 0.4},
	],
}
const TEXTURE := {
	"armor": "T_Grain_Lamellar.png", "protector": "T_Grain_Leather.png", "garment": "T_Grain_Silk.png",
}
const SLOTS := ["head", "shoulders", "chest", "hands", "legs", "feet"]

static var _mats := {}


## Worn shop armour: slot -> [category, set index] for the pieces in `equip`.
static func worn(equip: Dictionary) -> Dictionary:
	var out := {}
	for slot: String in SLOTS:
		var k = equip.get(slot)
		if k == null:
			continue
		var it := Items.item(String(k))
		if it.has("category") and LOOKS.has(String(it.category)):
			out[slot] = [String(it.category), clampi(int(it.get("band", 0)), 0, 2)]
	return out


## Slot shown by armour mesh `n` (A_<category>_<slot>...), or "" when not worn.
static func slot_of(n: String, worn_now: Dictionary) -> String:
	for slot: String in worn_now:
		if n.begins_with("A_%s_%s" % [worn_now[slot][0], slot]):
			return slot
	return ""


## Body regions a piece covers completely (hidden under it).
static func covers(slot: String, cat: String) -> Array:
	match slot:
		"chest":
			return {"armor": ["Torso"], "protector": ["Torso", "UpperArms"], "garment": ["Torso", "UpperArms", "LowerArms", "Hips"]}[cat]
		"legs":
			return ["Hips", "Thighs", "Calves"] if cat == "protector" else ["Hips", "Thighs"]
		"feet":
			return ["Feet"]
		"hands":
			return ["Hands"] if cat == "garment" else ["Hands", "LowerArms"]
	return []


static func material(cat: String, band: int, role: String) -> StandardMaterial3D:
	if not role in ["main", "trim", "accent"]:
		role = "main"
	var key := "%s/%d/%s" % [cat, band, role]
	if _mats.has(key):
		return _mats[key]
	var l: Dictionary = LOOKS[cat][band]
	var m := StandardMaterial3D.new()
	m.albedo_color = l[role]
	m.metallic = l.metal if role != "trim" or cat == "armor" else 0.6 * l.metal
	m.roughness = l.rough if role == "main" else maxf(0.25, l.rough - 0.2)
	if role == "trim" and (cat == "armor" or band > 0):
		m.metallic = maxf(m.metallic, 0.7)
	var tex: String = TEXTURE[cat] if role == "main" else ("T_Grain_Trim.png" if role == "trim" else "T_Grain_Leather.png")
	m.albedo_texture = Avatar.texture(tex)
	if cat == "garment" and band == 2 and role == "trim":
		m.emission_enabled = true
		m.emission = Color(0.55, 0.6, 0.9)
		m.emission_energy_multiplier = 0.35
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mats[key] = m
	return m
