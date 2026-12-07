class_name WeaponShop
## Weaponsmith catalogue: each class's own weapons at Lv 1, 8 and 20, built in
## Blender by tools/pc/build_shop_weapons.py (assets/weapons/shop/). Like the
## armour shop, the items are generated here and registered into the item
## table at start-up, so the bag, equipment and stat code treat them like any
## item. An item's "model" is the scene held in the hand when it is worn.
##   Blade Warden (eastern): jian + round shield
##   Iron Knight (western):  longsword + kite shield
##   Wind Archer (archer):   bow
## The older G1-G6 weapons stay in the game as monster drops.

const SHOP := "weaponsmith"
const CATEGORIES := {
	"blade": {"label": "BLADE"},
	"sword": {"label": "SWORD"},
	"bow": {"label": "BOW"},
	"shield": {"label": "SHIELD"},
}
const CATEGORY_ORDER := ["blade", "sword", "bow", "shield"]
const LEVELS := [1, 8, 20]
const RARITY := ["common", "fine", "rare"]
const ATK := [10, 25, 52]
const PRICE := [75, 430, 1880]

## line -> [category, slot, class, model prefix, names per level, description]
const LINES := {
	"blade": ["blade", "weapon", "eastern", "blade_", ["Bamboo Grove Jian", "Azure Cloud Jian", "Crimson Phoenix Jian"],
		["A plain jian with a bamboo grip and a red tassel.", "A blued blade inlaid with gold clouds.", "A crimson blade with a phoenix guard and a ruby pommel."]],
	"sword": ["sword", "weapon", "western", "sword_", ["Militia Arming Sword", "Knight-Captain's Sword", "Dawnbreaker Claymore"],
		["A sturdy arming sword with a wheel pommel.", "A gilt-hilted sword for an officer of the guard.", "A great winged claymore set with sun gems."]],
	"bow": ["bow", "weapon", "archer", "bow_", ["Hunter's Shortbow", "Crimson Lacquer Recurve", "Celestial Dragon Bow"],
		["A carved yew bow with sinew bindings and a feather charm.", "Red lacquer limbs with stepped gold guards and a sapphire.", "A gold dragon bow with blue enamel, blade fins and a sky orb."]],
	"round": ["shield", "shield", "eastern", "shield_round_", ["Rattan Shield", "Horned Qilin Ward", "Vermilion Sun Shield"],
		["Coiled cane bound with leather round a bronze lotus boss.", "A lacquered beast mask with ivory horns on an iron disc.", "A crimson sun with gold rays inside a crown of flame."]],
	"kite": ["shield", "shield", "western", "shield_kite_", ["Oak Heater", "Lion Kite", "Aegis of Dawn"],
		["Oak planks with riveted iron straps.", "Azure and silver with a gilt cross and a lion medallion.", "Pearl and gold with sculpted wings and rose crystals."]],
}
## shield stats per level: round shields favour HP, kite shields defence
const SHIELD_STATS := {
	"round": [{"def": 5, "hp": 14}, {"def": 12, "hp": 32}, {"def": 25, "hp": 66}],
	"kite": [{"def": 6, "hp": 10}, {"def": 15, "hp": 24}, {"def": 30, "hp": 50}],
}

static var _catalogue := {}       # item key -> entry


static func key_for(line: String, lv: int) -> String:
	return "smith_%s_%d" % [line, lv + 1]


## Build the catalogue and add the items to the item table (idempotent).
static func register(items: Dictionary) -> void:
	_catalogue.clear()
	for line in LINES:
		var d: Array = LINES[line]
		for i in LEVELS.size():
			var k := key_for(line, i)
			var stats: Dictionary = {"atk": ATK[i]} if d[1] == "weapon" else SHIELD_STATS[line][i].duplicate()
			var price: int = PRICE[i] if d[1] == "weapon" else roundi(PRICE[i] * 0.75)
			items[k] = {
				"name": d[4][i], "kind": "equip", "slot": d[1], "cls": [d[2]], "level": LEVELS[i],
				"rarity": RARITY[i], "icon": {"blade": "🗡", "sword": "⚔", "bow": "🏹"}.get(d[0], "🛡"),
				"stats": stats, "price": price, "value": roundi(price * 0.3),
				"model": "shop/%s%d" % [d[3], i + 1], "desc": d[5][i],
			}
			_catalogue[k] = {"key": k, "category": d[0], "price": price}


## Item keys of one tab, by level (the shield tab: round and kite side by side).
static func list(cat: String) -> Array:
	var out: Array = []
	for i in LEVELS.size():
		for line in LINES:
			if LINES[line][0] == cat:
				out.append(key_for(line, i))
	return out


static func entry(shop: String, k: String) -> Dictionary:
	if shop != SHOP:
		return {}
	return _catalogue.get(k, {})
