class_name ArmorShop
## Armor merchant catalogue: three independent categories (Armor = heavy plate,
## Protector = medium leather / scale, Garment = light cloth), each with three
## level bands (1-8, 9-16, 17-24) and six parts (head, shoulders, chest, legs,
## hands, feet). 54 items, generated here and registered into the item table
## at start-up, so the bag, equipment and stat code treat them like any item.

const SHOP := "armorer"

const CATEGORIES := {
	"armor": {"label": "ARMOR", "pdef": 14.0, "mdef": 4.0, "price": 1.25, "extra": "hp", "extra_k": 6.0,
		"tint": Color(0.72, 0.74, 0.78),
		"sets": ["Ironbound", "Lamellar", "Dragonscale"],
		"parts": {"head": "Helm", "shoulders": "Pauldrons", "chest": "Cuirass", "legs": "Greaves", "hands": "Gauntlets", "feet": "Sabatons"}},
	"protector": {"label": "PROTECTOR", "pdef": 10.0, "mdef": 8.0, "price": 1.0, "extra": "crit", "extra_k": 0.004,
		"tint": Color(0.68, 0.5, 0.32),
		"sets": ["Hardened Leather", "Studded Brigandine", "Wolfhide Scale"],
		"parts": {"head": "Cap", "shoulders": "Spaulders", "chest": "Jerkin", "legs": "Leggings", "hands": "Bracers", "feet": "Boots"}},
	"garment": {"label": "GARMENT", "pdef": 6.0, "mdef": 13.0, "price": 0.9, "extra": "mp", "extra_k": 7.0,
		"tint": Color(0.55, 0.72, 0.9),
		"sets": ["Linen", "Silk Weave", "Moon-Silk"],
		"parts": {"head": "Hood", "shoulders": "Mantle", "chest": "Robe", "legs": "Trousers", "hands": "Gloves", "feet": "Shoes"}},
}
const CATEGORY_ORDER := ["armor", "protector", "garment"]
const BANDS := [[1, 8], [9, 16], [17, 24]]
const BAND_MULT := [1.0, 2.4, 4.0]
const BAND_PRICE := [120, 900, 3600]
const BAND_RARITY := ["common", "fine", "rare"]
const PARTS := ["head", "shoulders", "chest", "legs", "hands", "feet"]
const PART_LABEL := {"head": "Head", "shoulders": "Shoulder", "chest": "Chest", "legs": "Legs", "hands": "Hands", "feet": "Foot"}
const PART_WEIGHT := {"head": 0.6, "shoulders": 0.6, "chest": 1.0, "legs": 0.8, "hands": 0.45, "feet": 0.5}

static var _catalogue := {}       # item key -> entry


static func key_for(cat: String, band: int, part: String) -> String:
	return "shop_%s_%s_%d" % [cat, part, band + 1]


## Build the catalogue and add the items to the item table (idempotent).
static func register(items: Dictionary) -> void:
	_catalogue.clear()
	for cat in CATEGORY_ORDER:
		var d: Dictionary = CATEGORIES[cat]
		for b in BANDS.size():
			for part in PARTS:
				var w: float = PART_WEIGHT[part]
				var m: float = BAND_MULT[b]
				var stats := {
					"pdef": maxi(1, roundi(d.pdef * w * m)),
					"mdef": maxi(1, roundi(d.mdef * w * m)),
				}
				var ex: float = d.extra_k * w * m * 10.0
				stats[d.extra] = snappedf(ex / 10.0, 0.01) if d.extra == "crit" else roundi(ex)
				var k := key_for(cat, b, part)
				var it := {
					"name": "%s %s" % [d.sets[b], d.parts[part]],
					"kind": "equip", "slot": part, "level": BANDS[b][0],
					"rarity": BAND_RARITY[b], "stats": stats,
					"price": roundi(BAND_PRICE[b] * w * d.price),
					"value": roundi(BAND_PRICE[b] * w * d.price * 0.25),
					"set": d.sets[b], "category": cat, "band": b,
					"tint": d.tint.lerp(Color(1.0, 0.85, 0.45), b * 0.22).to_html(false),
					"desc": "%s set (Lv %d–%d), %s." % [d.sets[b], BANDS[b][0], BANDS[b][1], String(d.label).to_lower()],
				}
				items[k] = it
				_catalogue[k] = {"key": k, "category": cat, "band": b, "part": part, "price": it.price}


static func entry(shop: String, k: String) -> Dictionary:
	if shop != SHOP:
		return {}
	return _catalogue.get(k, {})


## Item keys for one tab, optionally only one part ("" = all), in band order.
static func list(cat: String, part := "") -> Array:
	var out: Array = []
	for b in BANDS.size():
		for p in PARTS:
			if part == "" or part == p:
				out.append(key_for(cat, b, p))
	return out
