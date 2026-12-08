class_name Shops
## The NPC shops by key ("armorer", "weaponsmith", "jeweller", "alchemist"):
## their tabs, item lists and prices, so the shop window and Economy work the
## same for every merchant.


## The alchemy materials (elixirs, stones and helpers) of Smith Hadrik.
const ALCHEMIST := "alchemist"
const ALCH_CATS := {"elixirs": {"label": "ELIXIR"}, "magic_stones": {"label": "MAGIC"},
	"attribute_stones": {"label": "ATTRIBUTE"}, "boosters": {"label": "HELPERS"}}
const ALCH_ORDER := ["elixirs", "magic_stones", "attribute_stones", "boosters"]


static func order(shop: String) -> Array:
	if shop == ALCHEMIST:
		return ALCH_ORDER
	if shop == JewelryShop.SHOP:
		return JewelryShop.CATEGORY_ORDER
	return WeaponShop.CATEGORY_ORDER if shop == WeaponShop.SHOP else ArmorShop.CATEGORY_ORDER


static func label(shop: String, cat: String) -> String:
	if shop == ALCHEMIST:
		return String(ALCH_CATS[cat].label)
	if shop == JewelryShop.SHOP:
		return String(JewelryShop.CATEGORIES[cat].label)
	var d: Dictionary = WeaponShop.CATEGORIES if shop == WeaponShop.SHOP else ArmorShop.CATEGORIES
	return String(d[cat].label)


static func list(shop: String, cat: String) -> Array:
	if shop == ALCHEMIST:
		return Alchemy.cfg().get(cat, {}).keys()
	if shop == JewelryShop.SHOP:
		return JewelryShop.list(cat)
	return WeaponShop.list(cat) if shop == WeaponShop.SHOP else ArmorShop.list(cat)


static func entry(shop: String, k: String) -> Dictionary:
	if shop == ALCHEMIST:
		var m := Alchemy.material(k)
		return {} if m.is_empty() else {"key": k, "category": String(m.group), "price": int(m.get("price", 100))}
	if shop == JewelryShop.SHOP:
		return JewelryShop.entry(shop, k)
	return WeaponShop.entry(shop, k) if shop == WeaponShop.SHOP else ArmorShop.entry(shop, k)


## The name shown over the merchant and in the talk prompt.
static func title(shop: String) -> String:
	if shop == ALCHEMIST:
		return "Alchemy Shop"
	if shop == JewelryShop.SHOP:
		return "Jewelry Shop"
	return "Weapon Shop" if shop == WeaponShop.SHOP else "Armor Shop"
