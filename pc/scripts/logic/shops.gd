class_name Shops
## The NPC shops by key ("armorer", "weaponsmith"): their tabs, item lists and
## prices, so the shop window and Economy work the same for every merchant.


static func order(shop: String) -> Array:
	return WeaponShop.CATEGORY_ORDER if shop == WeaponShop.SHOP else ArmorShop.CATEGORY_ORDER


static func label(shop: String, cat: String) -> String:
	var d: Dictionary = WeaponShop.CATEGORIES if shop == WeaponShop.SHOP else ArmorShop.CATEGORIES
	return String(d[cat].label)


static func list(shop: String, cat: String) -> Array:
	return WeaponShop.list(cat) if shop == WeaponShop.SHOP else ArmorShop.list(cat)


static func entry(shop: String, k: String) -> Dictionary:
	return WeaponShop.entry(shop, k) if shop == WeaponShop.SHOP else ArmorShop.entry(shop, k)


## The name shown over the merchant and in the talk prompt.
static func title(shop: String) -> String:
	return "Weapon Shop" if shop == WeaponShop.SHOP else "Armor Shop"
