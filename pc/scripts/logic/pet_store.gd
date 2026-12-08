class_name PetStore
## A pickup pet's own storage and its pick filter.
##
## Everything a pickup pet collects goes into the pet's storage (not the
## character's bag): 3 pages of 7 × 4 slots, saved on the character as
## c.pet_store[<pet id>] (Array of {key, n} or null). Gold is kept there too, as
## one "gold" stack, and goes to the wallet when taken out.
##
## The pick filter (c.pick_filter, shared by all pickup pets) says what the pet
## picks up. Its options are built from what monsters really drop
## (data/monsters.json): gold, boss trophies, equipment by grade and kind,
## monster materials by group, and potions. Every option starts on.
##
## Runs locally like the rest of this single-player preview; a game server
## would own the storage.

const PAGE_COLS := 7
const PAGE_ROWS := 4
const PAGE_SIZE := PAGE_COLS * PAGE_ROWS
const PAGES := 3
const SIZE := PAGE_SIZE * PAGES
const GOLD := "gold"

## Equipment kinds: [filter key, label, key prefix(es)]
const EQUIP_KINDS := [
	["eastern_weapon", "Eastern weapons", ["eastern_weapon_", "smith_blade_"]],
	["eastern_armor", "Eastern armour", ["eastern_chest_"]],
	["western_weapon", "Western weapons", ["western_weapon_", "smith_sword_"]],
	["western_armor", "Western armour", ["western_chest_"]],
	["archer_weapon", "Bows", ["archer_weapon_", "smith_bow_"]],
	["archer_armor", "Archer robes", ["archer_chest_"]],
	["shield", "Shields", ["shield_", "smith_round_", "smith_kite_"]],
	["boots", "Boots", ["boots_"]],
	["ring", "Rings", ["ring_"]],
	["armor_set", "Armour sets", ["shop_armor_", "shop_protector_", "shop_garment_"]],
	["jewellery", "Jewellery", ["jewel_"]],
]
## Material groups: [filter key, label]
const MATERIAL_GROUPS := [
	["hides", "Hides, pelts and silk"],
	["parts", "Tusks, shells, scales and dust"],
	["ores", "Ores, gems, crystals and cores"],
	["tokens", "Insignias and coins"],
]
const OTHERS := [["hpPotion", "HP potions"], ["mpPotion", "MP potions"], ["other", "Other items"]]
const TROPHY_VALUE := 240        # materials worth this much are boss trophies


# ------------------------------------------------------------------ storage
static func store(c: Dictionary, pet_id: String) -> Array:
	if not c.has("pet_store") or not (c.pet_store is Dictionary):
		c.pet_store = {}
	if not c.pet_store.has(pet_id) or not (c.pet_store[pet_id] is Array):
		c.pet_store[pet_id] = []
	var s: Array = c.pet_store[pet_id]
	if s.size() < SIZE:
		for i in SIZE - s.size():
			s.append(null)
	return s


static func max_stack(k: String) -> int:
	return 1 << 30 if k == GOLD else Items.max_stack(k)


## True when `n` of `k` fit into the pet's storage.
static func fits(c: Dictionary, pet_id: String, k: String, n: int) -> bool:
	var room := 0
	var mx := max_stack(k)
	for e in store(c, pet_id):
		if e == null:
			room += mx
		elif e.key == k:
			room += mx - int(e.n)
		if room >= n:
			return true
	return false


## Put `n` of `k` into the storage; returns how many did not fit.
static func add(c: Dictionary, pet_id: String, k: String, n: int) -> int:
	var s := store(c, pet_id)
	var mx := max_stack(k)
	for e in s:
		if n > 0 and e != null and e.key == k and int(e.n) < mx:
			var a := mini(n, mx - int(e.n))
			e.n = int(e.n) + a
			n -= a
	for i in s.size():
		if n <= 0:
			break
		if s[i] == null:
			var a := mini(n, mx)
			s[i] = {"key": k, "n": a}
			n -= a
	return n


static func used(c: Dictionary, pet_id: String) -> int:
	return SIZE - store(c, pet_id).count(null)


## Move slot `i` to the character: gold to the wallet, items to the bag.
## Returns "" or why it could not (bag full: the rest stays with the pet).
static func take(c: Dictionary, pet_id: String, i: int) -> String:
	var s := store(c, pet_id)
	var e = s[i]
	if e == null:
		return ""
	if e.key == GOLD:
		Economy.earn(c, int(e.n))
		s[i] = null
		return ""
	var left := Items.add(c, e.key, int(e.n))
	if left > 0:
		e.n = left
		return "Your inventory is full."
	s[i] = null
	return ""


## Take everything that fits; returns how many slots were emptied.
static func take_all(c: Dictionary, pet_id: String) -> int:
	var s := store(c, pet_id)
	var moved := 0
	for i in s.size():
		if s[i] != null and take(c, pet_id, i) == "":
			moved += 1
	return moved


## Swap / merge two storage slots (drag and drop inside the storage).
static func move(c: Dictionary, pet_id: String, from: int, to: int) -> void:
	var s := store(c, pet_id)
	if from == to:
		return
	var a = s[from]
	var b = s[to]
	if a != null and b != null and a.key == b.key:
		var mx := max_stack(a.key)
		var n := mini(int(a.n), mx - int(b.n))
		b.n = int(b.n) + n
		a.n = int(a.n) - n
		if int(a.n) <= 0:
			s[from] = null
		return
	s[from] = b
	s[to] = a


## Merge stacks and order: gold, trophies, equipment (by grade), materials, potions.
static func sort(c: Dictionary, pet_id: String) -> void:
	var s := store(c, pet_id)
	var totals := {}
	var order: Array[String] = []
	for e in s:
		if e != null:
			if not totals.has(e.key):
				order.append(e.key)
			totals[e.key] = int(totals.get(e.key, 0)) + int(e.n)
	order.sort_custom(func(a, b): return _rank(a) < _rank(b) or (_rank(a) == _rank(b) and a < b))
	for i in s.size():
		s[i] = null
	for k in order:
		add(c, pet_id, k, totals[k])


static func _rank(k: String) -> int:
	match group_of(k):
		"gold": return 0
		"trophy": return 1
		"equip": return 2
		"material": return 3
	return 4


# ------------------------------------------------------------------ filter
## What monsters drop now, from data/monsters.json: {"keys": [...],
## "grades": [[grade, level], ...] of the equipment, "max_level": int}.
static func drop_table() -> Dictionary:
	var keys := {}
	var max_lv := 1
	for mk in Game.data.monsters:
		var d: Dictionary = Game.data.monsters[mk]
		max_lv = maxi(max_lv, int(d.levels[1]))
		for dr in d.drops:
			keys[String(dr[0])] = true
	var grades := {}
	for tl in Items.TIERS:                 # field gear (DropGear) drops at every level
		grades[int(tl[0])] = int(tl[1])
	for k: String in keys:
		var it := Items.item(k)
		if it.get("kind", "") == "equip":
			grades[grade_of(k)] = int(it.get("level", 1))
	var gl := []
	for g in grades:
		gl.append([g, grades[g]])
	gl.sort_custom(func(a, b): return a[0] < b[0])
	return {"keys": keys.keys(), "grades": gl, "max_level": max_lv}


## The equipment grade (1-6) of an item key (its _N suffix).
## Field gear (DropGear) has the grade of its level (Items.TIERS).
static func grade_of(k: String) -> int:
	var it := Items.item(k)
	if it.get("field", false):
		var g := 1
		for tl in Items.TIERS:
			if int(tl[1]) <= int(it.get("level", 1)):
				g = int(tl[0])
		return g
	return int(k.get_slice("_", k.get_slice_count("_") - 1))


## "gold", "trophy", "equip", "material" or "other".
static func group_of(k: String) -> String:
	if k == GOLD:
		return "gold"
	var it := Items.item(k)
	var kind := String(it.get("kind", ""))
	if kind == "equip":
		return "equip"
	if kind == "trophy" or (kind == "material" and int(it.get("value", 0)) >= TROPHY_VALUE):
		return "trophy"
	if kind == "material":
		return "material"
	return "other"


static func material_group(k: String) -> String:
	var n := k.to_lower()
	for w in ["hide", "pelt", "fur", "tail", "silk"]:
		if n.contains(w):
			return "hides"
	for w in ["tusk", "shell", "carapace", "stinger", "scale", "dust", "bone", "fang", "claw"]:
		if n.contains(w):
			return "parts"
	for w in ["insignia", "coin", "badge", "token"]:
		if n.contains(w):
			return "tokens"
	return "ores"


static func equip_kind(k: String) -> String:
	k = String(Items.item(k).get("look", k))     # field gear: the kind of its look
	for ek in EQUIP_KINDS:
		for p: String in ek[2]:
			if k.begins_with(p):
				return ek[0]
	return ""


## The filter, created with every option on (what drops in the game now).
static func filter(c: Dictionary) -> Dictionary:
	if c.has("pick_filter") and c.pick_filter is Dictionary and c.pick_filter.has("grades"):
		return c.pick_filter
	var f := {"on": true, "gold": true, "trophy": true, "grades": {}, "equip": {}, "material": {}, "other": {}}
	for g in drop_table().grades:
		f.grades[str(g[0])] = true
	for ek in EQUIP_KINDS:
		f.equip[ek[0]] = true
	for mg in MATERIAL_GROUPS:
		f.material[mg[0]] = true
	for o in OTHERS:
		f.other[o[0]] = true
	c.pick_filter = f
	return f


## Whether the pet picks up `k` under the filter.
static func wanted(c: Dictionary, k: String) -> bool:
	var f := filter(c)
	if not f.on:
		return false
	match group_of(k):
		"gold":
			return f.gold
		"trophy":
			return f.trophy
		"equip":
			return bool(f.grades.get(str(grade_of(k)), false)) and bool(f.equip.get(equip_kind(k), true))
		"material":
			return bool(f.material.get(material_group(k), false))
	return bool(f.other.get(k, f.other.get("other", false)))
