class_name ItemMall
## Item Mall catalogue and purchases (original content). Prices are in gold and
## go through Economy, like every other purchase, so TEST_MODE and the real
## wallet rules apply. Two tabs:
##   supplies  potion bundles, added to the bag
##   wardrobe  the three looks of the character's body: buying one changes the
##             character's look (saved), the way a look-change ticket would.

const TABS := ["supplies", "wardrobe"]
const TAB_LABEL := {"supplies": "Supplies", "wardrobe": "Wardrobe"}
const LOOK_PRICE := 5000

const SUPPLIES := [
	{"id": "hp10", "item": "hpPotion", "n": 10, "price": 250},
	{"id": "hp50", "item": "hpPotion", "n": 50, "price": 1100},
	{"id": "mp10", "item": "mpPotion", "n": 10, "price": 250},
	{"id": "mp50", "item": "mpPotion", "n": 50, "price": 1100},
]


## Entries shown on a tab for this character: {id, name, desc, icon, price, owned}.
static func entries(c: Dictionary, tab: String) -> Array:
	var out := []
	if tab == "supplies":
		for s: Dictionary in SUPPLIES:
			var it := Items.item(s.item)
			out.append({"id": s.id, "name": "%s ×%d" % [it.get("name", s.item), s.n], "desc": it.get("desc", ""),
				"icon": it.get("icon", "?"), "price": s.price, "owned": false})
	else:
		var looks := Avatar.looks_for(c.get("gender", "male"))
		for i in looks.size():
			out.append({"id": "look%d" % i, "name": "%s look" % looks[i].name, "desc": "Changes your character's clothes, hairstyle and hair colour.",
				"icon": "👘", "price": LOOK_PRICE, "owned": int(c.get("outfit", 0)) == i})
	return out


## Buy entry `id`. Returns {ok, msg, look} (look = true when the look changed).
static func buy(c: Dictionary, id: String) -> Dictionary:
	if id.begins_with("look"):
		var i := int(id.substr(4))
		var looks := Avatar.looks_for(c.get("gender", "male"))
		if i < 0 or i >= looks.size():
			return {"ok": false, "msg": "That look is not sold here."}
		if int(c.get("outfit", 0)) == i:
			return {"ok": false, "msg": "You already wear this look."}
		var why := Economy.spend(c, LOOK_PRICE)
		if why != "":
			return {"ok": false, "msg": why}
		c.outfit = i
		c.hair = looks[i].hair
		c.hairColor = looks[i].hairColor
		return {"ok": true, "look": true, "msg": "Your look is now %s." % looks[i].name}
	for s: Dictionary in SUPPLIES:
		if s.id != id:
			continue
		if Items.free_slots(c) <= 0 and Items.count(c, s.item) % Items.max_stack(s.item) == 0:
			return {"ok": false, "msg": "Your bag is full."}
		var why := Economy.spend(c, s.price)
		if why != "":
			return {"ok": false, "msg": why}
		var left := Items.add(c, s.item, s.n)
		var msg := "Bought %s ×%d." % [Items.item(s.item).name, s.n - left]
		if left > 0 and not Economy.TEST_MODE:
			# refund what did not fit
			var back := s.price * left / s.n
			Economy.earn(c, back)
			msg += " %d did not fit; %s gold refunded." % [left, Economy.fmt(back)]
		return {"ok": true, "look": false, "msg": msg}
	return {"ok": false, "msg": "That is not sold here."}
