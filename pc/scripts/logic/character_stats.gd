class_name CharacterStats
## THE character statistics: every number the game uses for the player (the
## Character window, combat, skills, equipment and buffs) comes from
## compute(). Inputs:
##   • the class base attributes plus +1 STR and +1 INT per level,
##   • the STR / INT points the player allocated (c.attr),
##   • worn equipment (Items.equip_bonus),
##   • `mods`: percent modifiers from passive skills and active buffs, merged
##     once by the caller (Player.stat_mods).
##
## STR feeds: max HP, physical attack, physical damage %, physical critical
##   damage and physical defence. It never touches magical attack.
## INT feeds: max MP, magical attack, magical damage %, magic defence and
##   elemental (fire / frost / lightning) damage %. It never touches physical
##   attack.
## DEX and VIT are fixed class attributes (hit rate, parry, critical chance,
## base HP); they grow by half a point per level and cannot be allocated.

## Free attribute points earned per level gained (configurable).
const POINTS_PER_LEVEL := 3

## Per point of STR / INT. Change the balance here.
const STR_HP := 5.0                 # max HP
const STR_ATK := 2.2                # physical attack (melee classes)
const STR_ATK_ARCHER := 0.9         # physical attack (archer; DEX does the rest)
const STR_PHYS_DMG := 0.08          # physical damage %
const STR_CRIT_DMG := 0.0015        # physical critical multiplier (base 1.75)
const STR_DEF := 0.5                # physical defence
const INT_MP := 10.0                # max MP
const INT_MATK := 2.3               # magical attack
const INT_MAG_DMG := 0.08           # magical damage %
const INT_ELEM_DMG := 0.05          # fire / frost / lightning damage %
const INT_MDEF := 1.2               # magic defence
const CRIT_MULT := 1.75
const CRIT_MULT_MAX := 2.5
const SPREAD := 0.1                 # attack ranges: ±10 % around the mean

## Automatic distribution modes: [label, STR share]. "manual" spends nothing.
const MODES := {
	"manual": ["Manual", -1.0],
	"build": ["Build recommendation", -1.0],
	"str": ["Full STR", 1.0],
	"int": ["Full INT", 0.0],
	"balanced": ["Balanced STR / INT", 0.5],
}
const MODE_ORDER := ["manual", "build", "str", "int", "balanced"]
## The recommended STR share for each build (never enforced).
const BUILD_STR_SHARE := {"shadow_reaper": 0.8, "arcane_destroyer": 0.2, "phantom_ranger": 0.8}


# ------------------------------------------------------------------ allocation
## Make sure the save has the attribute fields (old saves get 0 allocated and
## every point earned so far to spend).
static func ensure(c: Dictionary) -> void:
	if not c.get("attr") is Dictionary:
		c.attr = {"str": 0, "int": 0}
	c.attr.str = maxi(0, int(c.attr.get("str", 0)))
	c.attr.int = maxi(0, int(c.attr.get("int", 0)))
	if not MODES.has(String(c.get("attr_mode", ""))):
		c.attr_mode = "manual"
	c.stat_points = unspent(c)


static func earned(c: Dictionary) -> int:
	return maxi(0, clampi(int(c.get("level", 1)), 1, Game.level_cap()) - 1) * POINTS_PER_LEVEL


static func spent(c: Dictionary) -> int:
	var a: Dictionary = c.get("attr", {})
	return int(a.get("str", 0)) + int(a.get("int", 0))


static func unspent(c: Dictionary) -> int:
	return maxi(0, earned(c) - spent(c))


## Put `n` points into "str" or "int". Returns "" or why it cannot.
static func allocate(c: Dictionary, which: String, n := 1) -> String:
	ensure(c)
	if not which in ["str", "int"]:
		return "Unknown attribute."
	if n <= 0:
		return "Nothing to add."
	if n > unspent(c):
		return "Not enough attribute points."
	c.attr[which] = int(c.attr[which]) + n
	c.stat_points = unspent(c)
	return ""


## The STR share the mode `m` aims for (build recommendation included).
static func str_share(c: Dictionary, m: String) -> float:
	if m == "build":
		return float(BUILD_STR_SHARE.get(String(c.get("build", "")), 0.5))
	return float(MODES.get(m, MODES.manual)[1])


## Spend every free point by mode `m` (default: the saved mode). Each point
## goes where the total allocation is furthest behind the mode's share, so a
## mix of manual and automatic points converges on the wanted ratio.
## Returns {str, int} added.
static func auto_distribute(c: Dictionary, m := "") -> Dictionary:
	ensure(c)
	if m == "":
		m = String(c.attr_mode)
	var out := {"str": 0, "int": 0}
	var share := str_share(c, m)
	if share < 0.0:
		return out
	var free := unspent(c)
	for i in free:
		var s := int(c.attr.str)
		var total := s + int(c.attr.int) + 1
		var which := "str" if float(s) < share * total - 0.001 else "int"
		if share >= 1.0:
			which = "str"
		elif share <= 0.0:
			which = "int"
		c.attr[which] = int(c.attr[which]) + 1
		out[which] += 1
	c.stat_points = unspent(c)
	return out


## The player picks an automatic mode; "manual" keeps the points free.
static func set_mode(c: Dictionary, m: String) -> void:
	ensure(c)
	if MODES.has(m):
		c.attr_mode = m


## Called after levelling up: the automatic mode spends the new points.
static func on_level_up(c: Dictionary) -> Dictionary:
	ensure(c)
	return auto_distribute(c)


# ------------------------------------------------------------------ attributes
static func base_attrs(c: Dictionary) -> Dictionary:
	var a: Dictionary = Game.ARCHETYPES[c.archetype].stats
	var grow := clampi(int(c.get("level", 1)), 1, Game.level_cap()) - 1
	return {"STR": int(a.STR) + grow, "INT": int(a.INT) + grow,
		"DEX": int(a.DEX) + floori(grow * 0.5), "VIT": int(a.VIT) + floori(grow * 0.5)}


# ------------------------------------------------------------------ the stats
## Every derived statistic. `buffs`: legacy fractions (atk, def, crit) of the
## shared web rules; `mods`: percent modifiers of passives and buffs.
static func compute(c: Dictionary, buffs := {}, mods := {}) -> Dictionary:
	var L := clampi(int(c.get("level", 1)), 1, Game.level_cap())
	var base := base_attrs(c)
	var at: Dictionary = c.get("attr", {})
	var eq := Items.equip_bonus(c)
	var str_alloc := int(at.get("str", 0))
	var int_alloc := int(at.get("int", 0))
	var STR: int = base.STR + str_alloc + int(eq.get("str", 0))
	var INT: int = base.INT + int_alloc + int(eq.get("int", 0))
	var DEX: int = base.DEX
	var VIT: int = base.VIT
	var archer: bool = c.archetype == "archer"
	var pm := func(k: String) -> float: return float(mods.get(k, 0)) / 100.0

	var atk_base: float = (DEX * 1.4 + STR * STR_ATK_ARCHER) if archer else STR * STR_ATK
	var atk := roundi((atk_base + L * 3 + eq.atk) * (1.0 + buffs.get("atk", 0.0) + pm.call("atk")))
	var matk := roundi((INT * INT_MATK + L * 3 + eq.atk * 0.6 + float(eq.get("matk", 0))) * (1.0 + pm.call("matk")))
	var st := {
		"level": L, "STR": STR, "INT": INT, "DEX": DEX, "VIT": VIT,
		"strBase": base.STR, "intBase": base.INT, "strAlloc": str_alloc, "intAlloc": int_alloc,
		"strEquip": int(eq.get("str", 0)), "intEquip": int(eq.get("int", 0)),
		"statPoints": unspent(c),
		"maxHP": roundi(80 + VIT * 12 + L * 22 + STR * STR_HP + eq.hp),
		"maxMP": roundi(40 + INT * INT_MP + L * 12 + eq.mp),
		"exp": int(c.get("exp", 0)), "expNext": Game.exp_to_next(L),
		"hit": roundi((DEX * 2 + L + float(eq.get("hit", 0))) * (1.0 + pm.call("hit"))),
		"parry": roundi(DEX * 1.5 + L + float(eq.get("parry", 0))),
		"critChance": minf(0.6, minf(0.5, 0.05 + DEX * 0.002 + eq.crit + buffs.get("crit", 0.0)) + pm.call("crit")),
		"critDmg": minf(CRIT_MULT_MAX, CRIT_MULT + STR * STR_CRIT_DMG),
		"magCritDmg": CRIT_MULT,
		"atk": atk, "atkMin": roundi(atk * (1.0 - SPREAD)), "atkMax": roundi(atk * (1.0 + SPREAD)),
		"matk": matk, "matkMin": roundi(matk * (1.0 - SPREAD)), "matkMax": roundi(matk * (1.0 + SPREAD)),
		# Earth / Darkness attribute stones on armour: % more physical / magical defence
		"def": roundi((VIT * 1.6 + STR * STR_DEF + L * 2 + eq.def) * (1.0 + buffs.get("def", 0.0) + pm.call("def") + float(eq.get("eres", 0)) / 100.0)),
		"mdef": roundi((INT * INT_MDEF + L * 1.5 + eq.mdef) * (1.0 + pm.call("mdef") + float(eq.get("mres", 0)) / 100.0)),
		"speedBonus": eq.speed + pm.call("speed"),
	}
	# every other skill modifier passes through as a value (aspd, range, res_*,
	# burn_dmg, meteor_*, ...); the attribute shares are added on top
	for k in mods:
		if not k in ["atk", "def", "mdef", "hit", "crit", "speed", "matk"]:
			st[k] = mods[k]
	st.phys_dmg = float(mods.get("phys_dmg", 0)) + STR * STR_PHYS_DMG
	st.mag_dmg = float(mods.get("mag_dmg", 0)) + INT * INT_MAG_DMG
	for el in ["fire", "ice", "light"]:
		st[el + "_dmg"] = float(mods.get(el + "_dmg", 0)) + INT * INT_ELEM_DMG
	# attribute stones: elemental resistance from armour, elemental damage on the weapon
	for el in ["fire", "ice", "light"]:
		if eq.has("res_" + el):
			st["res_" + el] = float(st.get("res_" + el, 0)) + float(eq["res_" + el])
	for el in Alchemy.ELEMENTS:
		if eq.has("el_" + el):
			st["el_" + el] = float(eq["el_" + el])
	st.aspd = float(mods.get("aspd", 0))
	st.cspd = float(mods.get("cspd", 0))
	return st


## How the stats change if one more point goes into `which` ("str" / "int"):
## [{key, label, from, to}] for every value that moves.
static func preview_point(c: Dictionary, mods: Dictionary, which: String) -> Array:
	var now := compute(c, {}, mods)
	var c2 := c.duplicate(true)
	ensure(c2)
	c2.attr[which] = int(c2.attr[which]) + 1
	var after := compute(c2, {}, mods)
	var out: Array = []
	for k in PREVIEW_KEYS:
		var a = now.get(k[0], 0)
		var b = after.get(k[0], 0)
		if absf(float(b) - float(a)) > 0.0001:
			out.append({"key": k[0], "label": k[1], "from": a, "to": b})
	return out


const PREVIEW_KEYS := [
	["STR", "STR"], ["INT", "INT"], ["maxHP", "Max HP"], ["maxMP", "Max MP"],
	["atkMin", "Phys. attack (min)"], ["atkMax", "Phys. attack (max)"], ["phys_dmg", "Phys. damage %"],
	["critDmg", "Phys. critical damage"], ["def", "Phys. defence"],
	["matkMin", "Mag. attack (min)"], ["matkMax", "Mag. attack (max)"], ["mag_dmg", "Mag. damage %"],
	["fire_dmg", "Fire damage %"], ["ice_dmg", "Frost damage %"], ["light_dmg", "Lightning damage %"],
	["mdef", "Mag. defence"],
]
