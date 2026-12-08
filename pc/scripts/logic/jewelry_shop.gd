class_name JewelryShop
## Jeweller catalogue: three sets of earrings, necklace and ring at Lv 1, 8
## and 20, built in Blender by tools/pc/build_shop_jewelry.py
## (assets/jewelry/shop/). Like the weapon and armour shops, the items are
## generated here and registered into the item table at start-up. Any class
## may wear them. Earrings and necklaces are shown on the character (Avatar,
## see JewelryVisual); rings are too small to see and only have an icon.
##   Lv 1  Caravan Copper   copper, bronze coin, turquoise
##   Lv 8  Silver Lotus     silver, jade, lotus
##   Lv 20 Golden Phoenix   gold, ruby, pearls, phoenix feathers

const SHOP := "jeweller"
const CATEGORIES := {
	"earring": {"label": "EARRING"},
	"necklace": {"label": "NECKLACE"},
	"ring": {"label": "RING"},
}
const CATEGORY_ORDER := ["earring", "necklace", "ring"]
const LEVELS := [1, 8, 20]
const RARITY := ["common", "fine", "rare"]
const SETS := ["Caravan Copper", "Silver Lotus", "Golden Phoenix"]
const DIR := "res://assets/jewelry/shop/"

## category -> [names per level, stats per level, price factor, descriptions]
const LINES := {
	"earring": [["Caravan Copper Hoops", "Silver Lotus Earrings", "Golden Phoenix Earrings"],
		[{"mdef": 3, "crit": 0.005}, {"mdef": 8, "crit": 0.01}, {"mdef": 18, "crit": 0.02}], 0.8,
		["Copper hoops with a turquoise bead.", "Silver hooks with a lotus cap and a jade teardrop.",
			"Gold hooks with a ruby and three phoenix feathers tipped with pearls."]],
	"necklace": [["Caravan Coin Necklace", "Silver Lotus Pendant", "Golden Phoenix Necklace"],
		[{"hp": 25, "mdef": 4}, {"hp": 65, "mdef": 10}, {"hp": 140, "mdef": 22}], 1.0,
		["A leather cord with a bronze cash coin, wooden and turquoise beads.",
			"A silver chain with a jade bi disc under a silver lotus.",
			"A gold chain with pearls and a winged phoenix medallion set with rubies."]],
	"ring": [["Caravan Copper Ring", "Silver Lotus Ring", "Golden Phoenix Ring"],
		[{"mp": 20, "crit": 0.01}, {"mp": 45, "crit": 0.02}, {"mp": 90, "crit": 0.03}], 0.9,
		["A studded copper band set with a turquoise.", "A silver ring with a jade cabochon in a lotus.",
			"A gold ring with filigree feather wings and a six-prong ruby."]],
}
const PRICE := [60, 360, 1600]
const ICON := {"earring": "✦", "necklace": "📿", "ring": "💍"}

static var _catalogue := {}       # item key -> entry


static func key_for(cat: String, lv: int) -> String:
	return "jewel_%s_%d" % [cat, lv + 1]


## Build the catalogue and add the items to the item table (idempotent).
static func register(items: Dictionary) -> void:
	_catalogue.clear()
	for cat in LINES:
		var d: Array = LINES[cat]
		for i in LEVELS.size():
			var k := key_for(cat, i)
			var price := roundi(PRICE[i] * float(d[2]))
			items[k] = {
				"name": d[0][i], "kind": "equip", "slot": cat, "level": LEVELS[i],
				"rarity": RARITY[i], "icon": ICON[cat], "stats": (d[1][i] as Dictionary).duplicate(),
				"price": price, "value": roundi(price * 0.3), "jewel": "%s_%d" % [cat, i + 1],
				"set": SETS[i], "desc": d[3][i],
			}
			_catalogue[k] = {"key": k, "category": cat, "price": price}


static func list(cat: String) -> Array:
	var out: Array = []
	for i in LEVELS.size():
		out.append(key_for(cat, i))
	return out


static func entry(shop: String, k: String) -> Dictionary:
	if shop != SHOP:
		return {}
	return _catalogue.get(k, {})


## The scene of a jewel item (its "jewel" model name), or null.
static func scene(k: String) -> PackedScene:
	var m := String(Items.item(k).get("jewel", ""))
	if m == "" or not ResourceLoader.exists(DIR + m + ".glb"):
		return null
	return load(DIR + m + ".glb")
