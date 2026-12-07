class_name TradeLogic
## The bag side of a player trade. Items and gold put into the trade window
## leave the bag at once and wait in an escrow (c.trade_escrow), so they
## cannot be sold, used or equipped while the trade is open. A cancelled
## trade puts them back; a finished one keeps them out and adds what the
## other player gave. The escrow is saved with the character, so a crash
## mid-trade returns the goods at the next login (restore()).

const SLOTS := 8


static func escrow(c: Dictionary) -> Dictionary:
	if not c.get("trade_escrow") is Dictionary:
		c.trade_escrow = {"items": [], "gold": 0}
	return c.trade_escrow


static func has_escrow(c: Dictionary) -> bool:
	var e = c.get("trade_escrow")
	return e is Dictionary and (not e.items.is_empty() or int(e.gold) > 0)


## The offer as it goes over the network: [{key, n, plus}], gold.
static func offer(c: Dictionary) -> Dictionary:
	var e := escrow(c)
	var items: Array = []
	for it in e.items:
		var o := {"key": String(it.key), "n": int(it.n), "plus": int(it.get("plus", 0))}
		if it.get("opts") is Dictionary and not it.opts.is_empty():
			o.opts = it.opts.duplicate()
		items.append(o)
	return {"items": items, "gold": int(e.gold)}


## Moves bag slot `idx` (the whole stack) into the trade. Returns "" or why not.
static func put_item(c: Dictionary, idx: int) -> String:
	Items.ensure(c)
	if idx < 0 or idx >= c.inv.size() or c.inv[idx] == null:
		return "That slot is empty."
	var e := escrow(c)
	if e.items.size() >= SLOTS:
		return "The trade window is full (%d items)." % SLOTS
	var it: Dictionary = c.inv[idx]
	if Items.item(String(it.key)).is_empty():
		return "That item cannot be traded."
	e.items.append(it.duplicate())
	c.inv[idx] = null
	return ""


## Takes trade item `i` back into the bag. Returns "" or why not.
static func take_item(c: Dictionary, i: int) -> String:
	var e := escrow(c)
	if i < 0 or i >= e.items.size():
		return "Nothing there."
	var slot: int = c.inv.find(null)
	if slot < 0:
		return "Your bag is full."
	c.inv[slot] = e.items[i]
	e.items.remove_at(i)
	return ""


## Sets the gold in the trade; uses the real wallet (also in test mode, so
## a trade never creates gold). Returns "" or why not.
static func set_gold(c: Dictionary, gold: int) -> String:
	var e := escrow(c)
	gold = maxi(0, gold)
	var have := Economy.wallet(c) + int(e.gold)
	if gold > have:
		return "You have only %s gold." % Economy.fmt(have)
	c.gold = have - gold
	e.gold = gold
	return ""


## Cancelled trade: everything goes back (to the ground list if the bag is full).
## Returns the items that did not fit in the bag.
static func restore(c: Dictionary) -> Array:
	if not c.get("trade_escrow") is Dictionary:
		return []
	var e: Dictionary = c.trade_escrow
	c.gold = Economy.wallet(c) + int(e.gold)
	var left: Array = []
	for it in e.items:
		var slot: int = c.inv.find(null)
		if slot >= 0:
			c.inv[slot] = it
		else:
			left.append(it)
	c.erase("trade_escrow")
	return left


## Finished trade: the escrow is gone (the other player has it) and `got`
## ({items, gold}) comes in. Returns the items that did not fit in the bag.
static func complete(c: Dictionary, got: Dictionary) -> Array:
	c.erase("trade_escrow")
	Economy.earn(c, clampi(int(got.get("gold", 0)), 0, 2_000_000_000))
	var left: Array = []
	for it in got.get("items", []):
		var k := String(it.get("key", ""))
		if Items.item(k).is_empty():
			continue
		var n := clampi(int(it.get("n", 1)), 1, 999)
		var plus := clampi(int(it.get("plus", 0)), 0, Alchemy.max_plus())
		var opts := Alchemy.sanitize_opts(it.get("opts"))
		if plus > 0 or not opts.is_empty():
			var piece := Items._piece(k, plus, opts)
			var slot: int = c.inv.find(null)
			if slot >= 0:
				c.inv[slot] = piece
			else:
				left.append(piece)
		else:
			var rest := Items.add(c, k, n)
			if rest > 0:
				left.append({"key": k, "n": rest})
	return left
