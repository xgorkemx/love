class_name StatusEffects
extends RefCounted
## Timed effects on one fighter (a monster or the player): damage over time
## (burn, bleed), crowd control (freeze, stun), slows, and the player's buffs,
## ice shields and weapon infusions. Each effect has a duration, an icon, a
## stack rule and (for damage over time) a per-second tick.
##
## Stack rules:
##   burn     one at a time; a new burn refreshes the time and keeps the
##            stronger damage per second
##   bleed    up to 3 stacks, each with its own timer (a 4th replaces the
##            one closest to ending)
##   slow     one; the stronger slow wins, the time refreshes
##   freeze / stun  one each; the longer time wins. When either ends the
##            target is immune to both for CC_IMMUNE seconds
##   buff     one per skill; recasting refreshes it
##   shield   one; a new shield replaces the old one
##   infuse   one weapon infusion; a new one (any element) replaces it

const CC_IMMUNE := 1.5
const MAX_BLEED := 3

## Display data per effect type: [name, icon file, colour]
const INFO := {
	"burn": ["Burning", "status_burn", Color(1.0, 0.55, 0.2)],
	"bleed": ["Bleeding", "status_bleed", Color(0.9, 0.2, 0.2)],
	"slow": ["Slowed", "status_slow", Color(0.55, 0.8, 1.0)],
	"freeze": ["Frozen", "status_freeze", Color(0.6, 0.9, 1.0)],
	"stun": ["Stunned", "status_stun", Color(1.0, 0.9, 0.4)],
}

var list: Array = []          # of Dictionary
var cc_immune := 0.0
var changed := false          # set whenever the list changes (UI refresh)


## Add effect `e` = {type, dur, ...}. Returns false when it did not take hold.
func add(e: Dictionary) -> bool:
	var t: String = e.type
	e.left = float(e.dur)
	e.tick = 1.0
	if not e.has("icon"):
		e.icon = INFO.get(t, ["", ""])[1]
	if not e.has("name"):
		e.name = INFO.get(t, [t])[0]
	changed = true
	match t:
		"freeze", "stun":
			if cc_immune > 0.0:
				return false
			var cur := find(t)
			if cur.is_empty():
				list.append(e)
			else:
				cur.left = maxf(cur.left, e.left)
				cur.dur = maxf(float(cur.dur), float(e.dur))
			return true
		"burn":
			var cur := find("burn")
			if cur.is_empty():
				list.append(e)
			else:
				cur.left = maxf(cur.left, e.left)
				cur.dur = e.dur
				cur.dps = maxf(float(cur.dps), float(e.dps))
				cur.source = e.get("source")
			return true
		"bleed":
			var stacks := all("bleed")
			if stacks.size() >= MAX_BLEED:
				var low: Dictionary = stacks[0]
				for s in stacks:
					if s.left < low.left:
						low = s
				list.erase(low)
			list.append(e)
			return true
		"slow":
			var cur := find("slow")
			if cur.is_empty():
				list.append(e)
			else:
				cur.pct = maxf(float(cur.pct), float(e.pct))
				cur.left = maxf(cur.left, e.left)
				cur.dur = e.dur
			return true
		"buff":
			remove_where(func(x): return x.type == "buff" and x.get("skill", "") == e.get("skill", ""))
			list.append(e)
			return true
		"shield", "infuse":
			remove_where(func(x): return x.type == t)
			list.append(e)
			return true
	list.append(e)
	return true


func find(t: String) -> Dictionary:
	for e in list:
		if e.type == t:
			return e
	return {}


func all(t: String) -> Array:
	return list.filter(func(e): return e.type == t)


func has(t: String) -> bool:
	return not find(t).is_empty()


func remove_where(f: Callable) -> void:
	var n := list.size()
	list = list.filter(func(e): return not f.call(e))
	if list.size() != n:
		changed = true


func clear() -> void:
	list.clear()
	cc_immune = 0.0
	changed = true


## Frozen or stunned: cannot move or act.
func disabled() -> bool:
	return has("freeze") or has("stun")


## Movement / attack speed factor from slows (1 = normal).
func speed_factor() -> float:
	var s := find("slow")
	return 1.0 - clampf(float(s.get("pct", 0.0)) / 100.0, 0.0, 0.8) if not s.is_empty() else 1.0


## Advance the timers. Returns the damage-over-time ticks due:
## [{type, amount, element, source}].
func tick(dt: float) -> Array:
	var out: Array = []
	cc_immune = maxf(0.0, cc_immune - dt)
	for e in list.duplicate():
		e.left -= dt
		if e.type in ["burn", "bleed"]:
			e.tick -= dt
			if e.tick <= 0.0:
				e.tick += 1.0
				out.append({"type": e.type, "amount": maxi(1, roundi(float(e.dps))), "element": "fire" if e.type == "burn" else "phys", "source": e.get("source")})
		if e.left <= 0.0:
			list.erase(e)
			changed = true
			if e.type in ["freeze", "stun"]:
				cc_immune = CC_IMMUNE
	return out


# ------------------------------------------------------------------ player side
## Sum of the modifiers of the active buffs (percent / metres).
func buff_mods() -> Dictionary:
	var out := {}
	for e in list:
		if e.type == "buff":
			for k in e.mods:
				out[k] = out.get(k, 0) + e.mods[k]
	return out


## Let the ice shield take `amount`; returns what gets through.
func absorb(amount: int) -> int:
	var s := find("shield")
	if s.is_empty():
		return amount
	var take := mini(amount, int(s.hp))
	s.hp = int(s.hp) - take
	if int(s.hp) <= 0:
		list.erase(s)
	changed = true
	return amount - take
