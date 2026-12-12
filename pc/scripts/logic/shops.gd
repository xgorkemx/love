class_name Shops
## The NPC shops by key ("armorer", "weaponsmith", "jeweller", "alchemist",
## "apothecary", and Constantinople's "c_armorer", "c_weaponsmith",
## "c_jeweller" with the gear of Lv 32, 42 and 52):
## their tabs, item lists and prices, so the shop window and Economy work the
## same for every merchant.


## The alchemy materials (elixirs, stones and helpers) of Smith Hadrik.
const ALCHEMIST := "alchemist"
const ALCH_CATS := {"elixirs": {"label": "ELIXIR"}, "magic_stones": {"label": "MAGIC"},
	"attribute_stones": {"label": "ATTRIBUTE"}, "boosters": {"label": "HELPERS"}}
const ALCH_ORDER := ["elixirs", "magic_stones", "attribute_stones", "boosters"]

## HP and MP potions of the Apothecary on the plaza (bought by the stack).
const APOTHECARY := "apothecary"
const APO_CATS := {"potions": {"label": "POTION", "items": ["hpPotion", "mpPotion"]}}


static func order(shop: String) -> Array:
	if shop == APOTHECARY:
		return APO_CATS.keys()
	if shop == ALCHEMIST:
		return ALCH_ORDER
	if JewelryShop.SHOPS.has(shop):
		return JewelryShop.order(shop)
	return WeaponShop.CATEGORY_ORDER if WeaponShop.SHOPS.has(shop) else ArmorShop.CATEGORY_ORDER


static func label(shop: String, cat: String) -> String:
	if shop == APOTHECARY:
		return String(APO_CATS[cat].label)
	if shop == ALCHEMIST:
		return String(ALCH_CATS[cat].label)
	if JewelryShop.SHOPS.has(shop):
		return String(JewelryShop.CATEGORIES[cat].label)
	var d: Dictionary = WeaponShop.CATEGORIES if WeaponShop.SHOPS.has(shop) else ArmorShop.CATEGORIES
	return String(d[cat].label)


static func list(shop: String, cat: String) -> Array:
	if shop == APOTHECARY:
		return APO_CATS.get(cat, {}).get("items", [])
	if shop == ALCHEMIST:
		return Alchemy.cfg().get(cat, {}).keys()
	if JewelryShop.SHOPS.has(shop):
		return JewelryShop.list(cat, shop)
	return WeaponShop.list(cat, shop) if WeaponShop.SHOPS.has(shop) else ArmorShop.list(cat, "", shop)


static func entry(shop: String, k: String) -> Dictionary:
	if shop == APOTHECARY:
		for cat in APO_CATS:
			if k in APO_CATS[cat].items:
				return {"key": k, "category": cat, "price": int(Items.item(k).get("price", 30))}
		return {}
	if shop == ALCHEMIST:
		var m := Alchemy.material(k)
		return {} if m.is_empty() else {"key": k, "category": String(m.group), "price": int(m.get("price", 100))}
	if JewelryShop.SHOPS.has(shop):
		return JewelryShop.entry(shop, k)
	return WeaponShop.entry(shop, k) if WeaponShop.SHOPS.has(shop) else ArmorShop.entry(shop, k)


## The name shown over the merchant and in the talk prompt.
static func title(shop: String) -> String:
	if shop == APOTHECARY:
		return "Potion Shop"
	if shop == ALCHEMIST:
		return "Alchemy Shop"
	if JewelryShop.SHOPS.has(shop):
		return "Jewelry Shop"
	return "Weapon Shop" if WeaponShop.SHOPS.has(shop) else "Armor Shop"


## Every shop key (the exporter and the tests walk them).
static func all() -> Array:
	return ["armorer", "weaponsmith", "jeweller", "apothecary", "alchemist", "c_armorer", "c_weaponsmith", "c_jeweller"]
