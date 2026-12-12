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
## Constantinople's jeweller ("c_jeweller") sells three sets of her own
## (earrings, necklace and ring each):
##   Lv 32 Tidewatch Pearl  silver waves round a sea pearl, aquamarines
##   Lv 42 Porphyry Signet  gold with a purple stone and a laurel
##   Lv 52 Sunfire Halo     white gold, a citrine in a halo of rays

const SHOP := "jeweller"
const CATEGORIES := {
	"earring": {"label": "EARRING"},
	"necklace": {"label": "NECKLACE"},
	"ring": {"label": "RING"},
}
const CATEGORY_ORDER := ["earring", "necklace", "ring"]
const LEVELS := [1, 8, 20, 32, 42, 52]
const RARITY := ["common", "fine", "rare", "epic", "epic", "legendary"]
const SETS := ["Caravan Copper", "Silver Lotus", "Golden Phoenix", "Tidewatch Pearl", "Porphyry Signet", "Sunfire Halo"]
## shop key -> the tiers its merchant sells; a line has as many tiers as names
const SHOPS := {"jeweller": [0, 1, 2], "c_jeweller": [3, 4, 5]}
const DIR := "res://assets/jewelry/shop/"

## category -> [names per level, stats per level, price factor, descriptions]
const LINES := {
	"earring": [["Caravan Copper Hoops", "Silver Lotus Earrings", "Golden Phoenix Earrings",
			"Tidewatch Pearl Drops", "Porphyry Laurel Earrings", "Sunfire Halo Earrings"],
		[{"mdef": 3, "crit": 0.005}, {"mdef": 8, "crit": 0.01}, {"mdef": 18, "crit": 0.02},
			{"mdef": 30, "crit": 0.03}, {"mdef": 40, "crit": 0.036}, {"mdef": 50, "crit": 0.042}], 0.8,
		["Copper hoops with a turquoise bead.", "Silver hooks with a lotus cap and a jade teardrop.",
			"Gold hooks with a ruby and three phoenix feathers tipped with pearls.",
			"A silver wave that curls down to a sea pearl, a smaller pearl above it.",
			"A gold-framed oval of purple porphyry between two laurel leaves.",
			"A citrine in a standing halo of white-gold sun rays."]],
	"necklace": [["Caravan Coin Necklace", "Silver Lotus Pendant", "Golden Phoenix Necklace",
			"Tidewatch Pearl Strand", "Porphyry Laurel Pendant", "Sunfire Halo Collar"],
		[{"hp": 25, "mdef": 4}, {"hp": 65, "mdef": 10}, {"hp": 140, "mdef": 22},
			{"hp": 230, "mdef": 36}, {"hp": 300, "mdef": 46}, {"hp": 370, "mdef": 58}], 1.0,
		["A leather cord with a bronze cash coin, wooden and turquoise beads.",
			"A silver chain with a jade bi disc under a silver lotus.",
			"A gold chain with pearls and a winged phoenix medallion set with rubies.",
			"A strand of sea pearls on silver, a great pearl in a ring of waves at the breast.",
			"A gold chain with an oval porphyry medallion in a laurel wreath.",
			"White gold with a citrine sun at the breast, its rays standing round it."]],
	"ring": [["Caravan Copper Ring", "Silver Lotus Ring", "Golden Phoenix Ring",
			"Tidewatch Pearl Ring", "Porphyry Signet Ring", "Sunfire Halo Ring"],
		[{"mp": 20, "crit": 0.01}, {"mp": 45, "crit": 0.02}, {"mp": 90, "crit": 0.03},
			{"mp": 150, "crit": 0.045}, {"mp": 195, "crit": 0.055}, {"mp": 240, "crit": 0.065}], 0.9,
		["A studded copper band set with a turquoise.", "A silver ring with a jade cabochon in a lotus.",
			"A gold ring with filigree feather wings and a six-prong ruby.",
			"Two silver waves that curl round a sea pearl between aquamarines.",
			"A heavy gold signet: a purple stone cut with a laurel, between lion shoulders.",
			"White gold with a citrine inside a standing halo of sun rays."]],
}
const PRICE := [60, 360, 1600, 4400, 8200, 14500]
const ICON := {"earring": "✦", "necklace": "📿", "ring": "💍"}

static var _catalogue := {}       # item key -> entry


static func key_for(cat: String, lv: int) -> String:
	return "jewel_%s_%d" % [cat, lv + 1]


## Build the catalogue and add the items to the item table (idempotent).
static func register(items: Dictionary) -> void:
	_catalogue.clear()
	for cat in LINES:
		var d: Array = LINES[cat]
		for i in tiers(cat):
			var k := key_for(cat, i)
			var price := roundi(PRICE[i] * float(d[2]))
			items[k] = {
				"name": d[0][i], "kind": "equip", "slot": cat, "level": LEVELS[i],
				"rarity": RARITY[i], "icon": ICON[cat], "stats": (d[1][i] as Dictionary).duplicate(),
				"price": price, "value": roundi(price * 0.3), "jewel": "%s_%d" % [cat, i + 1],
				"set": SETS[i], "desc": d[3][i],
			}
			_catalogue[k] = {"key": k, "category": cat, "price": price, "tier": i}


## How many tiers a line has (six each: three of Dunhuang, three of Constantinople).
static func tiers(cat: String) -> int:
	return (LINES[cat][0] as Array).size() if LINES.has(cat) else 0


## The tabs of a merchant: the lines with something in her tiers.
static func order(shop := SHOP) -> Array:
	var out: Array = []
	for cat in CATEGORY_ORDER:
		if not list(cat, shop).is_empty():
			out.append(cat)
	return out


static func list(cat: String, shop := SHOP) -> Array:
	var out: Array = []
	for i in SHOPS.get(shop, []):
		if i < tiers(cat):
			out.append(key_for(cat, i))
	return out


static func entry(shop: String, k: String) -> Dictionary:
	var e: Dictionary = _catalogue.get(k, {})
	return e if not e.is_empty() and int(e.tier) in SHOPS.get(shop, []) else {}


## The scene of a jewel item (its "jewel" model name), or null.
static func scene(k: String) -> PackedScene:
	var m := String(Items.item(k).get("jewel", ""))
	if m == "" or not ResourceLoader.exists(DIR + m + ".glb"):
		return null
	return load(DIR + m + ".glb")
