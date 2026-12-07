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
## On a multiplayer server the server decides (default: off, real economy;
## `--test-mode` turns it on) and the connected clients follow it.

static var TEST_MODE := true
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
	var entry := Shops.entry(shop_key, item_key)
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


const BUYBACK_SIZE := 5


## Gold a merchant pays for one item (its "value"; equipment and materials).
static func sell_price(k: String) -> int:
	return maxi(1, int(Items.item(k).get("value", 1)))


## Sell the whole stack in bag slot `idx` to a merchant. The gold always goes
## to the real wallet. The stack is kept in the buy-back list (last 5).
static func sell(c: Dictionary, idx: int) -> Dictionary:
	if idx < 0 or idx >= c.inv.size() or c.inv[idx] == null:
		return {"ok": false, "msg": "Nothing to sell."}
	var e: Dictionary = c.inv[idx]
	var it := Items.item(e.key)
	if it.is_empty() or it.get("nosell", false):
		return {"ok": false, "msg": "%s cannot be sold." % it.get("name", "This")}
	var n := int(e.n)
	var total := sell_price(e.key) * n
	c.inv[idx] = null
	earn(c, total)
	if not c.has("buyback") or typeof(c.buyback) != TYPE_ARRAY:
		c.buyback = []
	c.buyback.push_front({"key": e.key, "n": n, "price": total})
	while c.buyback.size() > BUYBACK_SIZE:
		c.buyback.pop_back()
	return {"ok": true, "msg": "Sold %s%s for %s gold." % [it.name, " ×%d" % n if n > 1 else "", fmt(total)]}


## Buy back entry `i` of the buy-back list for the price it was sold at.
static func buy_back(c: Dictionary, i: int) -> Dictionary:
	var bb: Array = c.get("buyback", [])
	if i < 0 or i >= bb.size():
		return {"ok": false, "msg": "Nothing to buy back."}
	var e: Dictionary = bb[i]
	if Items.free_slots(c) <= 0:
		return {"ok": false, "msg": "Your bag is full."}
	# Always paid from the real wallet, even in TEST_MODE: selling pays real
	# gold, so a free buy-back would let sell/buy-back loops mint gold.
	var price := int(e.price)
	if wallet(c) < price:
		return {"ok": false, "msg": "Not enough gold (need %s, have %s)." % [fmt(price), fmt(wallet(c))]}
	c.gold = wallet(c) - price
	var left := Items.add(c, e.key, int(e.n))
	bb.remove_at(i)
	return {"ok": true, "msg": "Bought back %s for %s gold.%s" % [Items.item(e.key).name, fmt(price), " Some did not fit." if left > 0 else ""]}


## Silk: the Item Mall currency. In TEST_MODE the balance shown is TEST_SILK
## and Item Mall purchases cost nothing; otherwise they are paid from c.silk.
## (There is no way to buy Silk in this build.)
const TEST_SILK := 999_999


static func silk(c: Dictionary) -> int:
	return TEST_SILK if TEST_MODE else int(c.get("silk", 0))


static func spend_silk(c: Dictionary, price: int) -> String:
	if price < 0:
		return "Invalid price."
	if TEST_MODE:
		return ""
	if int(c.get("silk", 0)) < price:
		return "Not enough Silk (need %s, have %s)." % [fmt(price), fmt(int(c.get("silk", 0)))]
	c.silk = int(c.get("silk", 0)) - price
	return ""


static func fmt(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out
