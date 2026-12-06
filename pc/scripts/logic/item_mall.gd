class_name ItemMall
## Item Mall catalogue and purchases (original content).
##
## Categories: Avatar (costumes) and Pet. Avatar costumes are bought with Silk
## (Economy.spend_silk: free in TEST_MODE, otherwise from c.silk). A bought
## costume is kept in c.avatars and can be worn or taken off; while one is
## worn it decides how the character looks (one of the six looks in its own
## colours) and covers the armour visually (stats are unchanged).
## Pets are not in the game yet: the category is shown empty until their
## models are added.

const CATEGORIES := ["avatar", "pet"]
const CATEGORY_LABEL := {"avatar": "Avatar", "pet": "Pet"}
const CATEGORY_ICON := {"avatar": "👘", "pet": "🐾"}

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


## The costume `id` for this body, or {}.
static func avatar(gender: String, id: String) -> Dictionary:
	for a: Dictionary in avatars_for(gender):
		if a.id == id:
			return a
	return {}


static func owns(c: Dictionary, id: String) -> bool:
	return id in c.get("avatars", [])


## Catalogue entries of a category (optionally filtered by a name search).
static func entries(c: Dictionary, cat: String, query := "") -> Array:
	var out := []
	if cat == "avatar":
		for a: Dictionary in avatars_for(c.get("gender", "male")):
			if query == "" or a.name.to_lower().contains(query.to_lower()):
				out.append(a)
	return out


## Buy costume `id`; it is worn at once. Returns {ok, msg}.
static func buy(c: Dictionary, id: String) -> Dictionary:
	var a := avatar(c.get("gender", "male"), id)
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
	c.avatar = id
	if typeof(c.get("mall_log")) != TYPE_ARRAY:
		c.mall_log = []
	c.mall_log.push_front({"id": id, "name": a.name, "price": int(a.price), "time": int(Time.get_unix_time_from_system())})
	while c.mall_log.size() > 30:
		c.mall_log.pop_back()
	return {"ok": true, "msg": "Bought %s for %s Silk%s. You are wearing it." % [a.name, Economy.fmt(int(a.price)), " (test mode: free)" if Economy.TEST_MODE else ""]}


## Wear an owned costume, or take it off with id "".
static func wear(c: Dictionary, id: String) -> Dictionary:
	if id == "":
		c.erase("avatar")
		return {"ok": true, "msg": "Costume taken off."}
	if not owns(c, id):
		return {"ok": false, "msg": "You do not own this costume."}
	c.avatar = id
	return {"ok": true, "msg": "You are wearing %s." % avatar(c.get("gender", "male"), id).get("name", id)}
