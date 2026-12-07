class_name WeaponShop
## Weaponsmith catalogue: the game's weapons and shields, one tab per kind
## (Blade = eastern jian, Sword = western longsword, Bow = archer, Shield).
## The smith sells grades G1-G3 (Lv 1, 8 and 20); G4-G6 are only found on
## monsters. Prices come from data/items.json ("price"). Weapon upgrading will
## be added later.

const SHOP := "weaponsmith"
const CATEGORIES := {
	"blade": {"label": "BLADE", "prefix": "eastern_weapon_"},
	"sword": {"label": "SWORD", "prefix": "western_weapon_"},
	"bow": {"label": "BOW", "prefix": "archer_weapon_"},
	"shield": {"label": "SHIELD", "prefix": "shield_"},
}
const CATEGORY_ORDER := ["blade", "sword", "bow", "shield"]
const GRADES := [1, 2, 3]


## Item keys of one tab, in grade order.
static func list(cat: String) -> Array:
	var out: Array = []
	for g in GRADES:
		var k := "%s%d" % [CATEGORIES[cat].prefix, g]
		if not Items.item(k).is_empty():
			out.append(k)
	return out


static func entry(shop: String, k: String) -> Dictionary:
	if shop != SHOP:
		return {}
	for c in CATEGORY_ORDER:
		if k in list(c):
			return {"key": k, "category": c, "price": int(Items.item(k).get("price", 0))}
	return {}
