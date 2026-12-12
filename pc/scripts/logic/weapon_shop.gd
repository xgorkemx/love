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
## Tiers 4-6 (Lv 32, 42 and 52) are the work of Constantinople's swordsmith
## ("c_weaponsmith"): Tidewatch sea-steel, Porphyry purple and gold, Sunfire
## white-gold. The Dunhuang forge keeps the first three.

const SHOP := "weaponsmith"
const CATEGORIES := {
	"blade": {"label": "BLADE"},
	"sword": {"label": "SWORD"},
	"bow": {"label": "BOW"},
	"shield": {"label": "SHIELD"},
}
const CATEGORY_ORDER := ["blade", "sword", "bow", "shield"]
const LEVELS := [1, 8, 20, 32, 42, 52]
const RARITY := ["common", "fine", "rare", "epic", "epic", "legendary"]
const ATK := [10, 25, 52, 80, 112, 150]
const PRICE := [75, 430, 1880, 5200, 9800, 17500]
## shop key -> the tiers (indices into LEVELS) its merchant sells
const SHOPS := {"weaponsmith": [0, 1, 2], "c_weaponsmith": [3, 4, 5]}

## line -> [category, slot, class, model prefix, names per level, description]
const LINES := {
	"blade": ["blade", "weapon", "eastern", "blade_", ["Bamboo Grove Jian", "Azure Cloud Jian", "Crimson Phoenix Jian",
			"Tidewatch Jian", "Porphyry Court Jian", "Sunfire Seraph Jian"],
		["A plain jian with a bamboo grip and a red tassel.", "A blued blade inlaid with gold clouds.", "A crimson blade with a phoenix guard and a ruby pommel.",
			"A broad leaf blade of sea-steel with a teal fuller, two silver wave crests round a shell for a guard and a pearl pommel.", "A stepped court blade with a purple and gold laurel panel, a lion mask in a gold wreath and a great amethyst in a crown pommel.",
			"A pale blade split round a glowing amber core, a sun disc between two raised wings for a guard and a rayed sun pommel."]],
	"sword": ["sword", "weapon", "western", "sword_", ["Militia Arming Sword", "Knight-Captain's Sword", "Dawnbreaker Claymore",
			"Wall-Guard Longsword", "Purple-Born Longsword", "Seraph Flame Longsword"],
		["A sturdy arming sword with a wheel pommel.", "A gilt-hilted sword for an officer of the guard.", "A great winged claymore set with sun gems.",
			"A great sea-steel blade with wave hooks over the ricasso, a silver crossguard ending in two tridents and a disc pommel.", "A stepped court blade with a gold and purple laurel panel, gold quillons ending in lion heads and a crown pommel with an amethyst.",
			"A broad pale blade with flame tongues along both edges, a rayed halo and two spread wings for a guard, and a sun pommel."]],
	"bow": ["bow", "weapon", "archer", "bow_", ["Hunter's Shortbow", "Crimson Lacquer Recurve", "Celestial Dragon Bow",
			"Sea-Horn Bow", "Porphyry Recurve", "Sunfire Wing Bow"],
		["A carved yew bow with sinew bindings and a feather charm.", "Red lacquer limbs with stepped gold guards and a sapphire.", "A gold dragon bow with blue enamel, blade fins and a sky orb.",
			"Dark horn with silver wave blades and teal inlay along its back, and silver ears that curl like waves round pearls.", "Purple lacquer limbs wrapped in gold laurel, a crescent blade on each, a carved gold riser and lion heads at the tips.",
			"Two wings of long white blade feathers round a sun disc in a rayed halo, tipped with amber crystals."]],
	"round": ["shield", "shield", "eastern", "shield_round_", ["Rattan Shield", "Horned Qilin Ward", "Vermilion Sun Shield",
			"Tidewatch Buckler", "Porphyry Medallion", "Sunfire Halo Shield"],
		["Coiled cane bound with leather round a bronze lotus boss.", "A lacquered beast mask with ivory horns on an iron disc.", "A crimson sun with gold rays inside a crown of flame.",
			"Breaking waves round the rim with a pearl in each curl, a teal band and a silver shell that holds a great pearl.",
			"Purple enamel in a gold laurel wreath round a lion mask, under a small crown.",
			"An amber sun in a halo ring, long rays past the rim and a feather wing on each side."]],
	"kite": ["shield", "shield", "western", "shield_kite_", ["Oak Heater", "Lion Kite", "Aegis of Dawn",
			"Sea-Wall Kite", "Imperial Laurel Kite", "Seraph Wing Aegis"],
		["Oak planks with riveted iron straps.", "Azure and silver with a gilt cross and a lion medallion.", "Pearl and gold with sculpted wings and rose crystals.",
			"Battlements over a teal sea, a silver trident and shell, waves breaking off both edges and an anchor at the foot.",
			"A purple field in gold laurel, a lion's head over the top and a wreath round an amethyst star.",
			"Folded feather wings over the face, a raised wing behind each shoulder and a sun gem in a rayed halo."]],
}
## shield stats per level: round shields favour HP, kite shields defence
const SHIELD_STATS := {
	"round": [{"def": 5, "hp": 14}, {"def": 12, "hp": 32}, {"def": 25, "hp": 66},
		{"def": 40, "hp": 104}, {"def": 56, "hp": 146}, {"def": 76, "hp": 198}],
	"kite": [{"def": 6, "hp": 10}, {"def": 15, "hp": 24}, {"def": 30, "hp": 50},
		{"def": 48, "hp": 80}, {"def": 67, "hp": 112}, {"def": 90, "hp": 150}],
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
			_catalogue[k] = {"key": k, "category": d[0], "price": price, "tier": i}


## Item keys of one tab of a merchant, by level (the shield tab: round and
## kite side by side).
static func list(cat: String, shop := SHOP) -> Array:
	var out: Array = []
	for i in SHOPS.get(shop, []):
		for line in LINES:
			if LINES[line][0] == cat:
				out.append(key_for(line, i))
	return out


static func entry(shop: String, k: String) -> Dictionary:
	var e: Dictionary = _catalogue.get(k, {})
	return e if not e.is_empty() and int(e.tier) in SHOPS.get(shop, []) else {}
