class_name Economy
## Gold economy. Every balance read and every purchase goes through here so the
## rules live in one place, the way a future game server would own them.
##
## TEST_MODE is the single switch for the development build:
##   true  -> the shown balance is 999,999,999 and purchases cost nothing.
##            The character's real wallet (c.gold) is never touched by
##            purchases; loot gold is still added to it.
##   false -> purchases deduct the price from c.gold and are refused when the
##            character cannot afford them.
## Turning TEST_MODE off therefore goes straight back to the real balance.

const TEST_MODE := true
const TEST_BALANCE := 999_999_999


## Gold the character can spend right now.
static func balance(c: Dictionary) -> int:
	return TEST_BALANCE if TEST_MODE else wallet(c)


## The character's real, saved gold.
static func wallet(c: Dictionary) -> int:
	return int(c.get("gold", 0))


static func can_afford(c: Dictionary, price: int) -> bool:
	return TEST_MODE or wallet(c) >= price


## Gold earned in play (loot, quests, selling). Always goes to the real wallet.
static func earn(c: Dictionary, amount: int) -> void:
	c.gold = wallet(c) + maxi(0, amount)


## Takes `price` gold; returns "" on success or the reason it failed.
static func spend(c: Dictionary, price: int) -> String:
	if price < 0:
		return "Invalid price."
	if TEST_MODE:
		return ""
	if wallet(c) < price:
		return "Not enough gold (need %s, have %s)." % [fmt(price), fmt(wallet(c))]
	c.gold = wallet(c) - price
	return ""


## Buy one item from a shop catalogue. The price comes from the catalogue,
## never from the UI. Returns {ok, msg, idx} (idx = bag slot it went into).
static func buy(c: Dictionary, shop_key: String, item_key: String) -> Dictionary:
	var entry := ArmorShop.entry(shop_key, item_key)
	if entry.is_empty():
		return {"ok": false, "msg": "This merchant does not sell that."}
	if Items.free_slots(c) <= 0:
		return {"ok": false, "msg": "Your bag is full."}
	var price := int(entry.price)
	if not can_afford(c, price):
		return {"ok": false, "msg": "Not enough gold (need %s, have %s)." % [fmt(price), fmt(wallet(c))]}
	var why := spend(c, price)
	if why != "":
		return {"ok": false, "msg": why}
	var idx: int = c.inv.find(null)
	Items.add(c, item_key, 1)
	return {"ok": true, "idx": idx, "msg": "Purchased %s for %s gold%s." % [Items.item(item_key).name, fmt(price), " (test mode: free)" if TEST_MODE else ""]}


static func fmt(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out
