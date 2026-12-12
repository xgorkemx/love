class_name Items
## Inventory and equipment rules, ported from src/logic/items.js.
## The PC bag has 3 pages of 32 slots; c.inv is an Array of {key, n} or null.

const PAGE_COLS := 4
const PAGE_ROWS := 8
const PAGE_SIZE := PAGE_COLS * PAGE_ROWS
const PAGES := 3
const BAG_SIZE := PAGE_SIZE * PAGES

## Equipment slots shown around the character. "accepts" is the item slot type.
const EQUIP_SLOTS := {
	"weapon": {"label": "Weapon", "accepts": "weapon"},
	"shield": {"label": "Shield", "accepts": "shield"},
	"head": {"label": "Head", "accepts": "head"},
	"shoulders": {"label": "Shoulders", "accepts": "shoulders"},
	"chest": {"label": "Chest", "accepts": "chest"},
	"hands": {"label": "Hands", "accepts": "hands"},
	"legs": {"label": "Legs", "accepts": "legs"},
	"feet": {"label": "Feet", "accepts": "feet"},
	"earring": {"label": "Earring", "accepts": "earring"},
	"necklace": {"label": "Necklace", "accepts": "necklace"},
	"ring": {"label": "Ring", "accepts": "ring"},
	"ring2": {"label": "Ring", "accepts": "ring"},
}

const TIERS := [[1, 1], [2, 8], [3, 20], [4, 35], [5, 48], [6, 56]]   # [tier, level]


static func item(k: String) -> Dictionary:
	if k.begins_with(ItemMall.BAG_PREFIX):
		return ItemMall.bag_item(k)
	return Game.data.items.ITEMS.get(k, {})


static func ensure(c: Dictionary) -> void:
	var inv: Array = c.get("inv", [])
	# old compact list [{key, n}, ...] -> slot array
	var out: Array = []
	out.resize(BAG_SIZE)
	var i := 0
	for e in inv:
		if e != null and i < BAG_SIZE:
			out[i] = e
		i += 1
	c.inv = out
	if not c.has("equip") or typeof(c.equip) != TYPE_DICTIONARY:
		c.equip = default_equipment(c.archetype, int(c.get("level", 1)))


static func default_equipment(arch: String, level: int) -> Dictionary:
	var t := 1
	for tl in TIERS:
		if tl[1] <= level:
			t = tl[0]
	var eq := {"weapon": "%s_weapon_%d" % [arch, t], "chest": "%s_chest_%d" % [arch, t], "feet": "boots_%d" % t}
	if arch != "archer":
		eq.shield = "shield_%d" % t
	if level >= 15:
		eq.ring = "ring_%d" % mini(t, 3)
	for k in eq.keys():
		if item(eq[k]).is_empty():
			eq.erase(k)
	return eq


## The kinds of the first set a new character can choose to stand in, and
## the pieces of it that are given (the rest is bought or found).
const STARTER_KINDS := ["armor", "protector", "garment"]
const STARTER_SLOTS := ["chest", "legs", "feet"]


## Put the level 1 set of `kind` on a new character, in place of the plain
## tunic and shoes of its class. Any other kind leaves the character as it is.
static func starter_gear(c: Dictionary, kind: String) -> void:
	if not kind in STARTER_KINDS or typeof(c.get("equip")) != TYPE_DICTIONARY:
		return
	for s in STARTER_SLOTS:
		var k := "shop_%s_%s_1" % [kind, s]
		if not item(k).is_empty():
			c.equip[s] = k


static func equip_bonus(c: Dictionary) -> Dictionary:
	var b := {"atk": 0, "def": 0, "mdef": 0, "hp": 0, "mp": 0, "crit": 0.0, "speed": 0.0}
	for s in c.get("equip", {}):
		var it := item(String(c.equip[s]))
		var st: Dictionary = it.get("stats", {})
		for k in st:
			b[k] = b.get(k, 0) + st[k]
		# enhancement (+1 .. +10) and alchemy stones on this piece
		Alchemy.piece_bonus(b, st, plus_of(c, s), opts_of(c, s))
	b.def += b.get("pdef", 0)          # shop armour: physical defence adds to DEF
	return b


static func can_use_class(it: Dictionary, arch: String) -> bool:
	return not it.has("cls") or arch in it.cls


static func max_stack(k: String) -> int:
	var it := item(k)
	if it.get("kind", "") in ["equip", "avatar"]:
		return 1
	return int(it.get("stack", Game.data.items.STACK))


static func count(c: Dictionary, k: String) -> int:
	var n := 0
	for e in c.inv:
		if e != null and e.key == k:
			n += int(e.n)
	return n


## Adds items; returns how many did not fit.
static func add(c: Dictionary, k: String, n := 1) -> int:
	if item(k).is_empty():
		return n
	var mx := max_stack(k)
	for e in c.inv:
		if n > 0 and e != null and e.key == k and int(e.n) < mx:
			var a := mini(n, mx - int(e.n))
			e.n = int(e.n) + a
			n -= a
	for i in c.inv.size():
		if n <= 0:
			break
		if c.inv[i] == null:
			var a := mini(n, mx)
			c.inv[i] = {"key": k, "n": a}
			n -= a
	return n


static func remove_one(c: Dictionary, idx: int) -> void:
	var e = c.inv[idx]
	if e == null:
		return
	e.n = int(e.n) - 1
	if e.n <= 0:
		c.inv[idx] = null


static func free_slots(c: Dictionary) -> int:
	return c.inv.count(null)


## How many of item `k` still fit in the bag (open stacks and empty slots).
static func room_for(c: Dictionary, k: String) -> int:
	if item(k).is_empty():
		return 0
	var mx := max_stack(k)
	var n := 0
	for e in c.inv:
		if e == null:
			n += mx
		elif e.key == k:
			n += maxi(0, mx - int(e.n))
	return n


## Which equipment slot an item would go to (fills the empty ring slot first).
static func target_slot(c: Dictionary, k: String) -> String:
	var s: String = item(k).get("slot", "")
	if s == "ring" and c.equip.has("ring") and not c.equip.has("ring2"):
		return "ring2"
	return s


static func can_equip(c: Dictionary, k: String, slot: String) -> String:
	var it := item(k)
	if it.get("kind", "") != "equip":
		return "That cannot be equipped."
	if not EQUIP_SLOTS.has(slot) or EQUIP_SLOTS[slot].accepts != it.get("slot", ""):
		return "That does not go there."
	if not can_use_class(it, c.archetype):
		return "Your class cannot use this."
	if int(c.get("level", 1)) < int(it.get("level", 1)):
		return "Requires level %d." % int(it.level)
	return ""


## Equip from a bag slot; the replaced piece goes back into that bag slot.
static func equip_from(c: Dictionary, idx: int, slot := "") -> String:
	var e = c.inv[idx]
	if e == null:
		return ""
	if slot == "":
		slot = target_slot(c, e.key)
	var why := can_equip(c, e.key, slot)
	if why != "":
		return why
	var prev = c.equip.get(slot)
	var prev_plus := plus_of(c, slot)
	var prev_opts := opts_of(c, slot)
	c.equip[slot] = e.key
	_set_plus(c, slot, int(e.get("plus", 0)))
	_set_opts(c, slot, e.get("opts", {}))
	c.inv[idx] = _piece(prev, prev_plus, prev_opts) if prev else null
	return ""


## Unequip into a given bag slot (or the first free one).
static func unequip(c: Dictionary, slot: String, idx := -1) -> String:
	if not c.equip.has(slot):
		return ""
	var k: String = c.equip[slot]
	if idx >= 0 and c.inv[idx] != null:
		# swap with an item of the same slot type if possible
		var other: String = c.inv[idx].key
		if can_equip(c, other, slot) == "":
			var p := plus_of(c, slot)
			var o := opts_of(c, slot)
			c.equip[slot] = other
			_set_plus(c, slot, int(c.inv[idx].get("plus", 0)))
			_set_opts(c, slot, c.inv[idx].get("opts", {}))
			c.inv[idx] = _piece(k, p, o)
			return ""
		idx = -1
	if idx < 0:
		idx = c.inv.find(null)
	if idx < 0:
		return "Your bag is full."
	var p := plus_of(c, slot)
	var o := opts_of(c, slot)
	c.equip.erase(slot)
	_set_plus(c, slot, 0)
	_set_opts(c, slot, {})
	c.inv[idx] = _piece(k, p, o)
	return ""


## Enhancement level (+0 .. +10) of the piece worn in `slot`. A bag entry
## carries its own as {key, n, plus}; equipping and unequipping move it along.
## (The alchemy system raises it; WeaponGlow shows it.)
static func plus_of(c: Dictionary, slot: String) -> int:
	return int(c.get("equip_plus", {}).get(slot, 0))


static func set_plus(c: Dictionary, slot: String, plus: int) -> void:
	_set_plus(c, slot, clampi(plus, 0, 10))


static func _set_plus(c: Dictionary, slot: String, plus: int) -> void:
	if plus > 0:
		if not c.has("equip_plus"):
			c.equip_plus = {}
		c.equip_plus[slot] = plus
	elif c.has("equip_plus"):
		c.equip_plus.erase(slot)


static func _piece(k: String, plus: int, opts := {}) -> Dictionary:
	var e := {"key": k, "n": 1}
	if plus > 0:
		e.plus = plus
	if opts is Dictionary and not opts.is_empty():
		e.opts = opts.duplicate()
	return e


## Alchemy options (magic / attribute stones) of the piece worn in `slot`:
## {opt: value}. A bag entry carries its own as {key, n, plus, opts}.
static func opts_of(c: Dictionary, slot: String) -> Dictionary:
	var o = c.get("equip_opts", {}).get(slot, {})
	return o if o is Dictionary else {}


static func _set_opts(c: Dictionary, slot: String, opts) -> void:
	if opts is Dictionary and not opts.is_empty():
		if not c.get("equip_opts") is Dictionary:
			c.equip_opts = {}
		c.equip_opts[slot] = opts.duplicate()
	elif c.get("equip_opts") is Dictionary:
		c.equip_opts.erase(slot)


## Swap everything a worn piece carries between two slots (ring / ring2).
static func swap_slots(c: Dictionary, a: String, b: String) -> void:
	var x = c.equip.get(a)
	var y = c.equip.get(b)
	var xp := plus_of(c, a)
	var yp := plus_of(c, b)
	var xo := opts_of(c, a)
	var yo := opts_of(c, b)
	c.equip.erase(a)
	c.equip.erase(b)
	_set_plus(c, a, 0)
	_set_plus(c, b, 0)
	_set_opts(c, a, {})
	_set_opts(c, b, {})
	if x:
		c.equip[b] = x
		_set_plus(c, b, xp)
		_set_opts(c, b, xo)
	if y:
		c.equip[a] = y
		_set_plus(c, a, yp)
		_set_opts(c, a, yo)


## Move / merge / swap two bag slots.
static func move(c: Dictionary, from: int, to: int) -> void:
	if from == to:
		return
	var a = c.inv[from]
	var b = c.inv[to]
	if a != null and b != null and a.key == b.key and int(b.n) < max_stack(b.key):
		var add_n := mini(int(a.n), max_stack(b.key) - int(b.n))
		b.n = int(b.n) + add_n
		a.n = int(a.n) - add_n
		if a.n <= 0:
			c.inv[from] = null
		return
	c.inv[from] = b
	c.inv[to] = a


static func stat_lines(it: Dictionary) -> PackedStringArray:
	var out := PackedStringArray()
	var s: Dictionary = it.get("stats", {})
	if s.get("atk", 0): out.append("Attack +%d" % s.atk)
	if s.get("def", 0): out.append("Defence +%d" % s.def)
	if s.get("pdef", 0): out.append("Physical Def +%d" % s.pdef)
	if s.get("mdef", 0): out.append("Magical Def +%d" % s.mdef)
	if s.get("hp", 0): out.append("Max HP +%d" % s.hp)
	if s.get("mp", 0): out.append("Max MP +%d" % s.mp)
	if s.get("crit", 0): out.append("Critical +%d%%" % roundi(s.crit * 100))
	if s.get("speed", 0): out.append("Move speed +%d%%" % roundi(s.speed * 100))
	return out


static func rarity_color(it: Dictionary) -> Color:
	return Color(Game.data.items.RARITY.get(it.get("rarity", "common"), "#d8cfbf"))


static func tooltip(c: Dictionary, k: String, n := 1, plus := 0, opts := {}) -> String:
	var it := item(k)
	if it.is_empty():
		return ""
	var lines := PackedStringArray([it.name + (" +%d" % plus if plus > 0 else "") + ("  ×%d" % n if n > 1 else "")])
	if it.kind == "equip":
		lines.append("%s · %s · Lv %d" % [String(it.get("rarity", "common")).capitalize(), String(it.slot).capitalize(), int(it.get("level", 1))])
		lines.append_array(stat_lines(it))
		lines.append_array(Alchemy.tooltip_lines(it, plus, opts))
		if not can_use_class(it, c.archetype):
			lines.append("Your class cannot use this.")
		elif int(c.get("level", 1)) < int(it.get("level", 1)):
			lines.append("Requires level %d." % int(it.level))
	if it.get("desc", "") != "":
		lines.append(it.desc)
	if it.has("price"):
		lines.append("Price: %d gold" % int(it.price))
	if it.get("nosell", false):
		lines.append("Cannot be sold.")
	else:
		lines.append("Sell value: %d gold" % int(it.get("value", 1)))
	return "\n".join(lines)


# ------------------------------------------------------------------ sorting
const _SLOT_ORDER := ["weapon", "shield", "head", "shoulders", "chest", "hands", "legs", "feet",
	"earring", "necklace", "ring"]
const _RARITY_ORDER := ["legendary", "epic", "rare", "fine", "common"]


## Sort key: equipment (by slot, then level and rarity, highest first),
## Avatar items, consumables, then everything else; by name inside a group.
static func _sort_key(e: Dictionary) -> Array:
	var it := item(String(e.key))
	var kind: String = it.get("kind", "")
	var group := 3
	if kind == "equip":
		group = 0
	elif kind == "avatar":
		group = 1
	elif kind in ["potion", "consumable", "scroll"] or it.has("use") or it.has("heal"):
		group = 2
	var slot := _SLOT_ORDER.find(String(it.get("slot", "")))
	var rar := _RARITY_ORDER.find(String(it.get("rarity", "common")))
	return [group, slot if slot >= 0 else 99, -int(it.get("level", 0)), rar if rar >= 0 else 9,
		-int(e.get("plus", 0)), String(it.get("name", e.key))]


## Sort the whole bag (all pages): merge partial stacks, then order by
## _sort_key and pack the items at the front. Enhanced (+) pieces never merge.
static func sort_bag(c: Dictionary) -> void:
	var items: Array = []
	for e in c.inv:
		if e == null:
			continue
		var merged := false
		if int(e.get("plus", 0)) == 0 and max_stack(String(e.key)) > 1:
			for o in items:
				if o.key == e.key and int(o.get("plus", 0)) == 0 and int(o.n) < max_stack(String(o.key)):
					var a := mini(int(e.n), max_stack(String(o.key)) - int(o.n))
					o.n = int(o.n) + a
					e = e.duplicate()
					e.n = int(e.n) - a
					if e.n <= 0:
						merged = true
						break
		if not merged:
			items.append(e.duplicate())
	items.sort_custom(func(a, b): return _less(_sort_key(a), _sort_key(b)))
	for i in c.inv.size():
		c.inv[i] = items[i] if i < items.size() else null


static func _less(a: Array, b: Array) -> bool:
	for i in a.size():
		if a[i] != b[i]:
			return a[i] < b[i]
	return false


# ------------------------------------------------------------------ comparing
const _CMP_STATS := [["atk", "Attack", 1.0], ["def", "Defence", 1.0], ["pdef", "Physical Def", 1.0],
	["mdef", "Magical Def", 1.0], ["hp", "Max HP", 1.0], ["mp", "Max MP", 1.0],
	["crit", "Critical", 100.0], ["speed", "Move speed", 100.0]]


## The equipped piece item `k` would be compared with ("" if none / not equipment).
static func compare_slot(c: Dictionary, k: String) -> String:
	var it := item(k)
	if it.get("kind", "") != "equip":
		return ""
	var s: String = it.get("slot", "")
	if s == "ring":
		# compare with the weaker ring (the one a new ring would replace)
		if c.equip.has("ring") and c.equip.has("ring2"):
			return "ring" if _power(item(String(c.equip.ring))) <= _power(item(String(c.equip.ring2))) else "ring2"
		return "ring" if c.equip.has("ring") else ("ring2" if c.equip.has("ring2") else "ring")
	return s


static func _power(it: Dictionary) -> float:
	var s: Dictionary = it.get("stats", {})
	var p := 0.0
	for st in _CMP_STATS:
		p += float(s.get(st[0], 0)) * st[2]
	return p


## Stat changes if `k` replaced what is worn: [{label, delta, text}] with
## delta > 0 better. Empty when nothing comparable is worn or nothing changes.
static func compare(c: Dictionary, k: String) -> Array:
	var slot := compare_slot(c, k)
	if slot == "" or not c.get("equip", {}).has(slot):
		return []
	var a: Dictionary = item(k).get("stats", {})
	var b: Dictionary = item(String(c.equip[slot])).get("stats", {})
	var out: Array = []
	for st in _CMP_STATS:
		var d: float = (float(a.get(st[0], 0)) - float(b.get(st[0], 0))) * st[2]
		if absf(d) < 0.001:
			continue
		var unit := "%" if st[2] > 1.0 else ""
		out.append({"label": st[1], "delta": d, "text": "%s %s%d%s" % [st[1], "+" if d > 0 else "−", roundi(absf(d)), unit]})
	return out
