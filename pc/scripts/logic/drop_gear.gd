class_name DropGear
## Wearable gear dropped by monsters, at every level from 1 to the level cap.
## The shops and the base table only have gear at a few levels (1, 8/9,
## 17/20, 35, 45, 55); in between, monsters drop "field" pieces of the level
## of the monster: a Lv 1-3 monster drops Lv 1, 2 or 3 gear, a Lv 19-24 one
## Lv 19..24 gear, and so on.
##
## A field piece is generated from a line of existing items (the Jian line,
## the Ironbound helm line, ...): its stats, price and value are interpolated
## by level between the line's items (and carried on past its last one), and
## it looks like the highest-level item of the line at or below its level
## ("look": that item's key; the same model, armour mesh, tint and icon). At a
## level where the line has a real item, that item drops instead.
## The items are generated deterministically at start-up (client and game
## server alike) and registered into the item table: keys "drop_<line>_<lv>".

const MAX_LEVEL := 60

## line -> [group, stat series (item keys), extra look candidates]
## The series gives the stats; the look is picked among series + candidates.
const LINES := {
	"eastern_weapon": ["weapon", ["eastern_weapon_1", "eastern_weapon_2", "eastern_weapon_3", "eastern_weapon_4", "eastern_weapon_5", "eastern_weapon_6"],
		["smith_blade_1", "smith_blade_2", "smith_blade_3", "smith_blade_4", "smith_blade_5", "smith_blade_6"]],
	"western_weapon": ["weapon", ["western_weapon_1", "western_weapon_2", "western_weapon_3", "western_weapon_4", "western_weapon_5", "western_weapon_6"],
		["smith_sword_1", "smith_sword_2", "smith_sword_3", "smith_sword_4", "smith_sword_5", "smith_sword_6"]],
	"archer_weapon": ["weapon", ["archer_weapon_1", "archer_weapon_2", "archer_weapon_3", "archer_weapon_4", "archer_weapon_5", "archer_weapon_6"],
		["smith_bow_1", "smith_bow_2", "smith_bow_3", "smith_bow_4", "smith_bow_5", "smith_bow_6"]],
	"eastern_chest": ["chest", ["eastern_chest_1", "eastern_chest_2", "eastern_chest_3", "eastern_chest_4", "eastern_chest_5", "eastern_chest_6"], []],
	"western_chest": ["chest", ["western_chest_1", "western_chest_2", "western_chest_3", "western_chest_4", "western_chest_5", "western_chest_6"], []],
	"archer_chest": ["chest", ["archer_chest_1", "archer_chest_2", "archer_chest_3", "archer_chest_4", "archer_chest_5", "archer_chest_6"], []],
	"shield": ["shield", ["shield_1", "shield_2", "shield_3", "shield_4", "shield_5", "shield_6"], []],
	"boots": ["boots", ["boots_1", "boots_2", "boots_3", "boots_4", "boots_5", "boots_6"], []],
	"ring": ["jewel", ["ring_1", "ring_2", "ring_3", "ring_4", "ring_5", "ring_6"], []],
	"jewel_earring": ["jewel", ["jewel_earring_1", "jewel_earring_2", "jewel_earring_3"], ["jewel_earring_4", "jewel_earring_5", "jewel_earring_6"]],
	"jewel_necklace": ["jewel", ["jewel_necklace_1", "jewel_necklace_2", "jewel_necklace_3"], ["jewel_necklace_4", "jewel_necklace_5", "jewel_necklace_6"]],
	"jewel_ring": ["jewel", ["jewel_ring_1", "jewel_ring_2", "jewel_ring_3"], ["jewel_ring_4", "jewel_ring_5", "jewel_ring_6"]],
}
## the shop armour sets (ArmorShop): one line per category and slot. The
## numbers of a field piece come from the first three bands, as they always
## have (so a piece found before keeps its numbers); from Lv 32 on it looks
## like Constantinople's set of its level, as the weapons and rings do.
const STAT_BANDS := 3
const SET_CATEGORIES := ["armor", "protector", "garment"]
const SET_SLOTS := ["head", "shoulders", "chest", "legs", "hands", "feet"]
## how often each group is picked when gear drops
const GROUP_WEIGHT := {"weapon": 30, "chest": 14, "shield": 8, "boots": 8, "set": 26, "jewel": 14}
## chance that a kill drops field gear, by monster kind
const CHANCE := {"normal": 0.07, "elite": 0.25, "boss": 1.0}
const BOSS_ROLLS := 2

static var _lines := {}          # line -> {"group", "series": [keys], "looks": [keys]}
static var _by_group := {}       # group -> [line, ...]
static var _keys := {}           # line -> {level: item key}


static func key_for(line: String, lv: int) -> String:
	return "drop_%s_%d" % [line, lv]


## Build every line's pieces into `items` (idempotent; run after the shops
## have registered their items).
static func register(items: Dictionary) -> void:
	_lines.clear()
	_by_group.clear()
	_keys.clear()
	var all := {}
	for line: String in LINES:
		var d: Array = LINES[line]
		all[line] = {"group": d[0], "series": d[1], "looks": (d[1] as Array) + (d[2] as Array)}
	for cat: String in SET_CATEGORIES:
		for slot: String in SET_SLOTS:
			var s := []
			var looks := []
			for i in ArmorShop.BANDS.size():
				var k := "shop_%s_%s_%d" % [cat, slot, i + 1]
				looks.append(k)
				if i < STAT_BANDS:
					s.append(k)
			all["set_%s_%s" % [cat, slot]] = {"group": "set", "series": s, "looks": looks}
	for line: String in all:
		var ln: Dictionary = all[line]
		ln.series = (ln.series as Array).filter(func(k): return items.has(k))
		ln.looks = (ln.looks as Array).filter(func(k): return items.has(k))
		if (ln.series as Array).size() < 2:
			continue                                 # the line's items are missing
		(ln.series as Array).sort_custom(func(a, b): return int(items[a].level) < int(items[b].level))
		_lines[line] = ln
		if not _by_group.has(ln.group):
			_by_group[ln.group] = []
		_by_group[ln.group].append(line)
		_keys[line] = {}
		for lv in range(1, MAX_LEVEL + 1):
			var real := _real_at(items, ln, lv)
			if real != "":
				_keys[line][lv] = real
				continue
			var k := key_for(line, lv)
			items[k] = _make(items, ln, lv)
			_keys[line][lv] = k


## The line's own item at exactly level `lv` (a series item first), or "".
static func _real_at(items: Dictionary, ln: Dictionary, lv: int) -> String:
	for k: String in ln.series:
		if int(items[k].level) == lv:
			return k
	return ""


## A field piece of line `ln` at level `lv`.
static func _make(items: Dictionary, ln: Dictionary, lv: int) -> Dictionary:
	var series: Array = ln.series
	# the two series items around lv (the last two past the end)
	var lo: String = series[0]
	var hi: String = series[1]
	for i in series.size() - 1:
		if int(items[series[i]].level) <= lv:
			lo = series[i]
			hi = series[i + 1]
	var l0 := float(items[lo].level)
	var l1 := float(items[hi].level)
	var t := (lv - l0) / (l1 - l0)
	var look := _look_for(items, ln, lv)
	var it: Dictionary = (items[look] as Dictionary).duplicate(true)
	var stats := {}
	var s0: Dictionary = items[lo].stats
	var s1: Dictionary = items[hi].stats
	for st: String in s0:
		var v := lerpf(float(s0[st]), float(s1.get(st, s0[st])), t)
		stats[st] = snappedf(maxf(v, 0.0), 0.001) if absf(float(s0[st])) < 1.0 and absf(float(s1.get(st, 1.0))) < 1.0 else maxi(roundi(v), 1)
	it.stats = stats
	it.level = lv
	it.price = maxi(1, roundi(lerpf(float(items[lo].get("price", 10)), float(items[hi].get("price", 10)), t)))
	it.value = maxi(1, roundi(lerpf(float(items[lo].get("value", 3)), float(items[hi].get("value", 3)), t)))
	it.rarity = items[lo].get("rarity", "common") if t < 0.5 else items[hi].get("rarity", "common")
	it.name = "%s %s" % [_quality(t, lv > l1), String(items[look].name)]
	it.look = look
	it.field = true
	it.desc = "Field gear found on Lv %d monsters, after the %s." % [lv, String(items[look].name)]
	return it


## The look of a piece: the highest-level look candidate at or below lv
## (a weaponsmith model wins over a plain class weapon of the same level).
static func _look_for(items: Dictionary, ln: Dictionary, lv: int) -> String:
	var best: String = ln.series[0]
	var best_lv := -1
	var best_model := false
	for k: String in ln.looks:
		var l := int(items[k].level)
		var m: bool = items[k].has("model")
		if l <= lv and (l > best_lv or (l == best_lv and m and not best_model)):
			best = k
			best_lv = l
			best_model = m
	return best


static func _quality(t: float, beyond: bool) -> String:
	if beyond:
		return "Exalted" if t > 1.6 else "Ancient"
	if t < 0.34:
		return "Sturdy"
	if t < 0.67:
		return "Honed"
	return "Masterwork"


## The gear key of `line` at level `lv` (a real item where there is one).
static func at(line: String, lv: int) -> String:
	return String(_keys.get(line, {}).get(clampi(lv, 1, MAX_LEVEL), ""))


static func lines() -> Array:
	return _lines.keys()


## Field gear dropped by one kill of monster `d` (data/monsters.json entry):
## item keys of levels in the monster's level range.
static func roll(d: Dictionary, rng_f := Callable()) -> Array:
	var r := func() -> float: return rng_f.call() if rng_f.is_valid() else randf()
	var kind := "boss" if d.get("boss", false) else ("elite" if d.get("elite", false) else "normal")
	var rolls := BOSS_ROLLS if kind == "boss" else 1
	var out := []
	if _lines.is_empty():
		return out
	var lv0 := int(d.levels[0])
	var lv1 := int(d.levels[1])
	for i in rolls:
		if r.call() >= float(CHANCE[kind]):
			continue
		var lv := clampi(lv0 + int(r.call() * (lv1 - lv0 + 1)), lv0, lv1)
		var group := _pick_group(r.call())
		var ls: Array = _by_group.get(group, [])
		if ls.is_empty():
			continue
		var line: String = ls[mini(int(r.call() * ls.size()), ls.size() - 1)]
		var k := at(line, lv)
		if k != "":
			out.append(k)
	return out


static func _pick_group(x: float) -> String:
	var total := 0
	for g: String in GROUP_WEIGHT:
		if _by_group.has(g):
			total += int(GROUP_WEIGHT[g])
	var acc := 0.0
	for g: String in GROUP_WEIGHT:
		if not _by_group.has(g):
			continue
		acc += float(GROUP_WEIGHT[g]) / total
		if x < acc:
			return g
	return _by_group.keys()[0]
