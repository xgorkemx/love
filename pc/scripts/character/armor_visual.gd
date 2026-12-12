class_name ArmorVisual
## How the shop armour sets look when worn (original art).
##
## The pieces are modelled in Blender from the character body itself
## (tools/pc/build_characters.py, parts A_<category>_<slot>[_extra]): they are
## skinned like the body, so they fit and follow every animation. The category
## sets the cut and texture (Armor = laced lamellar plates, Protector = leather,
## Garment = cloth / silk robes) and the set (Lv 1-8, 9-16, 17-24) the colours:
## materials AM_main / AM_trim / AM_accent are recoloured here.
##
## The three Constantinople sets of each category (Lv 32, 42, 52) are meshes of
## their own, A_<category><4..6>_<slot> (tools/pc/city_armour.py), and each
## has colours of its own (Sea-Wall steel and teal, Cataphract black and
## crimson, Lionguard tawny and gold ...), so their looks below also name the
## grain they are made of.

## [main, trim, accent] colours, metallic, roughness per category and set.
const LOOKS := {
	"armor": [
		{"main": Color(0.29, 0.31, 0.35), "trim": Color(0.72, 0.48, 0.27), "accent": Color(0.35, 0.20, 0.14), "metal": 0.6, "rough": 0.45},
		{"main": Color(0.54, 0.42, 0.25), "trim": Color(0.08, 0.32, 0.31), "accent": Color(0.09, 0.22, 0.23), "metal": 0.35, "rough": 0.3},
		{"main": Color(0.21, 0.25, 0.31), "trim": Color(0.77, 0.63, 0.31), "accent": Color(0.66, 0.15, 0.12), "metal": 0.75, "rough": 0.28},
		{"main": Color(0.3, 0.4, 0.52), "trim": Color(0.82, 0.84, 0.88), "accent": Color(0.04, 0.45, 0.48), "metal": 0.8, "rough": 0.34, "grain": "T_Grain_Metal.png"},
		{"main": Color(0.1, 0.1, 0.12), "trim": Color(0.9, 0.68, 0.22), "accent": Color(0.62, 0.06, 0.08), "metal": 0.75, "rough": 0.36, "grain": "T_Grain_Metal.png"},
		{"main": Color(0.93, 0.9, 0.8), "trim": Color(0.98, 0.78, 0.26), "accent": Color(1, 0.55, 0.1), "metal": 0.85, "rough": 0.24, "grain": "T_Grain_Metal.png", "glow": 0.2},
	],
	"protector": [
		{"main": Color(0.48, 0.33, 0.20), "trim": Color(0.80, 0.75, 0.60), "accent": Color(0.61, 0.20, 0.14), "metal": 0.0, "rough": 0.85},
		{"main": Color(0.42, 0.13, 0.11), "trim": Color(0.79, 0.64, 0.29), "accent": Color(0.16, 0.14, 0.13), "metal": 0.1, "rough": 0.7},
		{"main": Color(0.16, 0.29, 0.42), "trim": Color(0.60, 0.64, 0.68), "accent": Color(0.91, 0.88, 0.80), "metal": 0.25, "rough": 0.6},
		{"main": Color(0.1, 0.3, 0.24), "trim": Color(0.72, 0.5, 0.24), "accent": Color(0.8, 0.26, 0.2), "metal": 0.05, "rough": 0.75},
		{"main": Color(0.62, 0.4, 0.18), "trim": Color(0.92, 0.72, 0.26), "accent": Color(0.25, 0.13, 0.07), "metal": 0.1, "rough": 0.65},
		{"main": Color(0.12, 0.25, 0.6), "trim": Color(0.95, 0.76, 0.28), "accent": Color(0.97, 0.95, 0.92), "metal": 0.2, "rough": 0.55, "glow": 0.12},
	],
	"garment": [
		{"main": Color(0.72, 0.66, 0.53), "trim": Color(0.31, 0.37, 0.24), "accent": Color(0.72, 0.60, 0.35), "metal": 0.0, "rough": 0.95},
		{"main": Color(0.25, 0.35, 0.47), "trim": Color(0.89, 0.86, 0.78), "accent": Color(0.11, 0.13, 0.21), "metal": 0.0, "rough": 0.55},
		{"main": Color(0.75, 0.54, 0.20), "trim": Color(0.49, 0.14, 0.10), "accent": Color(0.30, 0.48, 0.41), "metal": 0.2, "rough": 0.4},
		{"main": Color(0.86, 0.95, 0.93), "trim": Color(0.95, 0.95, 0.97), "accent": Color(0.08, 0.16, 0.4), "metal": 0, "rough": 0.6},
		{"main": Color(0.36, 0.08, 0.43), "trim": Color(0.92, 0.7, 0.23), "accent": Color(0.94, 0.92, 0.88), "metal": 0, "rough": 0.5},
		{"main": Color(0.8, 0.16, 0.06), "trim": Color(0.98, 0.8, 0.28), "accent": Color(1, 0.62, 0.12), "metal": 0.1, "rough": 0.4, "glow": 0.45},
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
			out[slot] = [String(it.category), clampi(int(it.get("band", 0)), 0, LOOKS[String(it.category)].size() - 1)]
	return out


## Slot shown by armour mesh `n` (A_<category>_<slot>...), or "" when not worn.
static func slot_of(n: String, worn_now: Dictionary) -> String:
	for slot: String in worn_now:
		if n.begins_with(ArmorShop.mesh_prefix(worn_now[slot][0], worn_now[slot][1]) + slot):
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
	var tex: String = l.get("grain", TEXTURE[cat]) if role == "main" else ("T_Grain_Trim.png" if role == "trim" else "T_Grain_Leather.png")
	if band >= ArmorShop.OWN_MESH_FROM and role == "accent":
		tex = "T_Grain_Silk.png"                 # gems, plumes and sashes, not leather
		m.metallic = 0.0
		m.roughness = 0.3
		if l.has("glow"):
			m.emission_enabled = true
			m.emission = l.accent
			m.emission_energy_multiplier = l.glow
	m.albedo_texture = Avatar.texture(tex)
	if cat == "garment" and band == 2 and role == "trim":
		m.emission_enabled = true
		m.emission = Color(0.55, 0.6, 0.9)
		m.emission_energy_multiplier = 0.35
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mats[key] = m
	return m
