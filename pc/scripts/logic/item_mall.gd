class_name ItemMall
## Item Mall catalogue and purchases (original content).
##
## Categories: Avatar and Pet. Avatar has three tabs: Hat, Dress and
## Attachment. Everything is bought with Silk (Economy.spend_silk: free in
## TEST_MODE, otherwise from c.silk), kept in c.avatars, and can be worn or
## taken off; one item per tab is worn (c.avatar_hat, c.avatar, c.avatar_att).
## A dress decides how the character looks (one of the six looks in its own
## colours) and covers the armour visually; a hat covers the hair and helmet;
## an attachment (cape, quiver, pendant, wings) is added on top. Stats are
## never changed.
## Pets are not in the game yet: the category is shown empty until their
## models are added.

const CATEGORIES := ["avatar", "pet"]
const CATEGORY_LABEL := {"avatar": "Avatar", "pet": "Pet"}
const CATEGORY_ICON := {"avatar": "👘", "pet": "🐾"}
## Avatar tabs, in menu order, and the character key that holds the worn one.
const SUBS := ["hat", "dress", "attachment"]
const SUB_LABEL := {"hat": "Hat", "dress": "Dress", "attachment": "Attachment"}
const SLOT_KEY := {"hat": "avatar_hat", "dress": "avatar", "attachment": "avatar_att"}

## Hats and attachments (both bodies): the model part (Blender-made, see
## tools/pc/build_characters.py mall_parts) and its colours per material.
const EXTRAS := {
	"hat": [
		{"id": "hat_scholar", "name": "Scholar's Cap", "part": "X_Hat_Scholar", "price": 250, "tag": "N",
			"colors": {"M_Silk": Color(0.1, 0.1, 0.11), "M_Trim": Color(0.95, 0.78, 0.36)}},
		{"id": "hat_veil", "name": "Veiled Traveller Hat", "part": "X_Hat_Veil", "price": 300, "tag": "N",
			"colors": {"M_Cloth": Color(0.86, 0.74, 0.5), "M_Trim": Color(0.62, 0.14, 0.12), "M_Veil": Color(0.95, 0.93, 0.88, 0.42)}},
		{"id": "hat_turban", "name": "Desert Turban", "part": "X_Hat_Turban", "price": 250, "tag": "N",
			"colors": {"M_Silk": Color(0.2, 0.36, 0.62), "M_Metal": Color(1, 1, 1), "M_Trim": Color(0.95, 0.92, 0.85)}},
		{"id": "hat_fur", "name": "Steppe Fur Hat", "part": "X_Hat_Fur", "price": 200, "tag": "H",
			"colors": {"M_Leather": Color(0.62, 0.14, 0.12), "M_Fur": Color(0.55, 0.42, 0.3), "M_Trim": Color(0.95, 0.78, 0.36)}},
		{"id": "hat_jade_cap", "name": "Jade Scholar's Cap", "part": "X_Hat_Scholar", "price": 200, "tag": "H",
			"colors": {"M_Silk": Color(0.16, 0.42, 0.33), "M_Trim": Color(0.92, 0.93, 0.96)}},
		{"id": "hat_pearl", "name": "Pearl Turban", "part": "X_Hat_Turban", "price": 200, "tag": "H",
			"colors": {"M_Silk": Color(0.94, 0.92, 0.86), "M_Metal": Color(1, 1, 1), "M_Trim": Color(0.82, 0.2, 0.2)}},
	],
	"attachment": [
		{"id": "att_wings", "name": "Crane Wings", "part": "X_Att_Wings", "price": 600, "tag": "N",
			"colors": {"M_Silk": Color(0.96, 0.96, 0.95), "M_Trim": Color(0.16, 0.16, 0.18), "M_Metal": Color(1, 1, 1)}},
		{"id": "att_phoenix", "name": "Phoenix Wings", "part": "X_Att_Wings", "price": 650, "tag": "N",
			"colors": {"M_Silk": Color(0.9, 0.24, 0.1), "M_Trim": Color(1.0, 0.78, 0.25), "M_Metal": Color(1, 1, 1)}},
		{"id": "att_cape", "name": "Crimson Cape", "part": "X_Att_Cape", "price": 350, "tag": "N",
			"colors": {"M_Silk": Color(0.62, 0.1, 0.1), "M_Trim": Color(0.95, 0.78, 0.36)}},
		{"id": "att_dune_cape", "name": "Dune Cape", "part": "X_Att_Cape", "price": 250, "tag": "H",
			"colors": {"M_Silk": Color(0.78, 0.66, 0.46), "M_Trim": Color(0.4, 0.28, 0.16)}},
		{"id": "att_quiver", "name": "Hunter's Quiver", "part": "X_Att_Quiver", "price": 200, "tag": "H",
			"colors": {"M_Leather": Color(0.46, 0.3, 0.18), "M_Trim": Color(0.85, 0.7, 0.35), "M_Cloth": Color(0.95, 0.95, 0.92)}},
		{"id": "att_pendant", "name": "Jade Pendant", "part": "X_Att_Pendant", "price": 150, "tag": "H",
			"colors": {"M_Jade": Color(0.3, 0.75, 0.5), "M_Trim": Color(0.95, 0.78, 0.36), "M_Silk": Color(0.78, 0.12, 0.12)}},
	],
}

## Costumes per body: look index (Avatar.LOOKS), price in Silk, tag N (new) /
## H (hot), and [main, trim] colours that replace the look's own.
const AVATARS := {
	"male": [
		{"id": "av_m_dune", "name": "Dune Wanderer", "look": 0, "price": 450, "tag": "N", "colors": {
			"L_Shirt": [Color(0.86, 0.74, 0.52), Color(0.6, 0.45, 0.28)], "L_Trousers": [Color(0.44, 0.43, 0.3), Color(0.32, 0.31, 0.22)],
			"L_Boots": [Color(0.36, 0.25, 0.16), Color(0.25, 0.17, 0.1)], "L_Strap": [Color(0.3, 0.2, 0.12)],
			"L_Belt": [Color(0.3, 0.2, 0.12)], "L_Pauldron_L": [Color(0.36, 0.25, 0.16)]}},
		{"id": "av_m_night", "name": "Night Blade", "look": 1, "price": 500, "tag": "N", "colors": {
			"L_Tunic": [Color(0.17, 0.17, 0.19), Color(0.82, 0.16, 0.13)], "L_TunicSkirt": [Color(0.17, 0.17, 0.19), Color(0.82, 0.16, 0.13)],
			"L_Collar": [Color(0.17, 0.17, 0.19), Color(0.82, 0.16, 0.13)], "L_WideTrousers": [Color(0.22, 0.22, 0.24), Color(0.82, 0.16, 0.13)],
			"L_Sash": [Color(0.78, 0.15, 0.12), Color(0.95, 0.8, 0.42)], "L_ShinWraps": [Color(0.32, 0.32, 0.34)],
			"L_ArmWraps": [Color(0.78, 0.15, 0.12)], "L_Shoes": [Color(0.12, 0.12, 0.12), Color(0.82, 0.16, 0.13)]}},
		{"id": "av_m_saffron", "name": "Saffron Monk", "look": 2, "price": 450, "tag": "N", "colors": {
			"L_WideTrousers": [Color(0.96, 0.6, 0.2), Color(0.72, 0.36, 0.1)], "L_Sash": [Color(0.56, 0.12, 0.12), Color(0.95, 0.8, 0.42)],
			"L_Headband": [Color(0.56, 0.12, 0.12)], "L_Headband_Tail": [Color(0.56, 0.12, 0.12)]}},
		{"id": "av_m_wanderer", "name": "Wanderer", "look": 0, "price": 300, "tag": "H", "colors": {}},
		{"id": "av_m_disciple", "name": "Blade Disciple", "look": 1, "price": 300, "tag": "H", "colors": {}},
		{"id": "av_m_monk", "name": "Fist Monk", "look": 2, "price": 300, "tag": "H", "colors": {}},
	],
	"female": [
		{"id": "av_f_jade", "name": "Jade Dancer", "look": 0, "price": 500, "tag": "N", "colors": {
			"L_Dress": [Color(0.22, 0.62, 0.47), Color(0.92, 0.93, 0.96)], "L_DressSkirt": [Color(0.22, 0.62, 0.47), Color(0.92, 0.93, 0.96)],
			"L_Collar": [Color(0.22, 0.62, 0.47), Color(0.92, 0.93, 0.96)], "L_Sleeves": [Color(0.13, 0.21, 0.19), Color(0.92, 0.93, 0.96)],
			"L_Boots": [Color(0.15, 0.2, 0.19), Color(0.4, 0.45, 0.44)]}},
		{"id": "av_f_midnight", "name": "Midnight Rover", "look": 1, "price": 450, "tag": "N", "colors": {
			"L_CropTop": [Color(0.22, 0.22, 0.26), Color(0.36, 0.62, 0.64)], "L_ShortSkirt": [Color(0.22, 0.22, 0.26), Color(0.36, 0.62, 0.64)],
			"L_Belt": [Color(0.15, 0.15, 0.17)], "L_Boots": [Color(0.2, 0.2, 0.24), Color(0.36, 0.62, 0.64)],
			"L_ArmWraps": [Color(0.32, 0.56, 0.58)]}},
		{"id": "av_f_rose", "name": "Rose Court Lady", "look": 2, "price": 500, "tag": "N", "colors": {
			"L_Robe": [Color(0.96, 0.64, 0.74), Color(0.98, 0.86, 0.5)], "L_RobeSkirt": [Color(0.96, 0.64, 0.74), Color(0.98, 0.86, 0.5)],
			"L_Sash": [Color(0.76, 0.2, 0.36), Color(0.98, 0.86, 0.5)], "L_Shoes": [Color(0.9, 0.55, 0.65), Color(0.98, 0.86, 0.5)]}},
		{"id": "av_f_dancer", "name": "Crimson Dancer", "look": 0, "price": 300, "tag": "H", "colors": {}},
		{"id": "av_f_rover", "name": "Sand Rover", "look": 1, "price": 300, "tag": "H", "colors": {}},
		{"id": "av_f_court", "name": "Court Lady", "look": 2, "price": 300, "tag": "H", "colors": {}},
	],
}


static func avatars_for(gender: String) -> Array:
	return AVATARS.get(gender, AVATARS.male)


## Every Avatar item of one tab ("hat" / "dress" / "attachment") for this body,
## each with its "sub" tab set.
static func items_for(gender: String, sub: String) -> Array:
	var src: Array = avatars_for(gender) if sub == "dress" else EXTRAS.get(sub, [])
	var out := []
	for a: Dictionary in src:
		var e := a.duplicate()
		e.sub = sub
		out.append(e)
	return out


## The dress (costume) `id` for this body, or {}.
static func avatar(gender: String, id: String) -> Dictionary:
	for a: Dictionary in avatars_for(gender):
		if a.id == id:
			return a
	return {}


## Any Avatar item (hat, dress or attachment) by id, with its "sub" tab, or {}.
static func item(gender: String, id: String) -> Dictionary:
	if id == "":
		return {}
	for sub: String in SUBS:
		for a: Dictionary in items_for(gender, sub):
			if a.id == id:
				return a
	return {}


## The worn item id of a tab ("" = none).
static func worn_id(c: Dictionary, sub: String) -> String:
	return String(c.get(SLOT_KEY[sub], ""))


## The worn hat or attachment (with its model part), or {}.
static func worn_extra(c: Dictionary, sub: String) -> Dictionary:
	var a := item(c.get("gender", "male"), worn_id(c, sub))
	return a if a.get("sub", "") == sub else {}


static func owns(c: Dictionary, id: String) -> bool:
	return id in c.get("avatars", [])


## Catalogue entries of a category, or of one Avatar tab with `sub`
## (optionally filtered by a name search).
static func entries(c: Dictionary, cat: String, query := "", sub := "") -> Array:
	var out := []
	if cat == "avatar":
		for s: String in SUBS:
			if sub != "" and s != sub:
				continue
			for a: Dictionary in items_for(c.get("gender", "male"), s):
				if query == "" or a.name.to_lower().contains(query.to_lower()):
					out.append(a)
	return out


## Buy costume `id`; it is worn at once. Returns {ok, msg}.
static func buy(c: Dictionary, id: String) -> Dictionary:
	var a := item(c.get("gender", "male"), id)
	if a.is_empty():
		return {"ok": false, "msg": "This item is not sold here."}
	if owns(c, id):
		return {"ok": false, "msg": "You already own %s." % a.name}
	var why := Economy.spend_silk(c, int(a.price))
	if why != "":
		return {"ok": false, "msg": why}
	if typeof(c.get("avatars")) != TYPE_ARRAY:
		c.avatars = []
	c.avatars.append(id)
	c[SLOT_KEY[a.sub]] = id
	if typeof(c.get("mall_log")) != TYPE_ARRAY:
		c.mall_log = []
	c.mall_log.push_front({"id": id, "name": a.name, "price": int(a.price), "time": int(Time.get_unix_time_from_system())})
	while c.mall_log.size() > 30:
		c.mall_log.pop_back()
	return {"ok": true, "msg": "Bought %s for %s Silk%s. You are wearing it." % [a.name, Economy.fmt(int(a.price)), " (test mode: free)" if Economy.TEST_MODE else ""]}


## Wear an owned item, or take off the one worn in tab `sub` with id ""
## (sub "" takes off everything).
static func wear(c: Dictionary, id: String, sub := "dress") -> Dictionary:
	if id == "":
		for s: String in (SUBS if sub == "" else [sub]):
			c.erase(SLOT_KEY[s])
		return {"ok": true, "msg": "Avatar items taken off." if sub == "" else "%s taken off." % SUB_LABEL[sub]}
	var a := item(c.get("gender", "male"), id)
	if a.is_empty() or not owns(c, id):
		return {"ok": false, "msg": "You do not own this item."}
	c[SLOT_KEY[a.sub]] = id
	return {"ok": true, "msg": "You are wearing %s." % a.name}
