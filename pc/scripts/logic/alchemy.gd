class_name Alchemy
## The alchemy rules: enhancement with elixirs (+0 .. +10), magic stones and
## attribute stones, and the helper materials. Pure rules shared by the
## single-player game, the online client (for showing rates and checking a
## request before it is sent) and the game server, which alone decides the
## result of an online attempt (Alchemy.resolve with its secure random
## rolls; the client never rolls).
##
## Settings: res://data/alchemy.json; on a server, user://alchemy.json (an
## administrator's copy) replaces any key it holds. The server sends its
## settings to each client on entering the world (use_remote), so the rates
## the window shows are the ones the server uses.
##
## Item data:
##   bag entry   {key, n: 1, plus: 0..10, opts: {opt: value}}
##   worn piece  c.equip[slot], c.equip_plus[slot], c.equip_opts[slot]
## An attempt is made on a piece in the bag (as in the alchemy window).
##
## A request: {tab: "elixir"|"magic"|"attr", idx: bag slot of the piece,
##   main: key of the elixir / stone, extra: [keys of helper materials]}.

const RES := "res://data/alchemy.json"
const ADMIN := "user://alchemy.json"
const TABS := ["elixir", "magic", "attr"]
const MAX_EXTRA := 4
## The helpers each tab accepts (booster "tab" in the settings decides; the
## Advanced Alchemy Stone works on magic and attribute stones alike).
const ELEMENTS := ["fire", "ice", "light", "dark", "earth"]

static var _base: Dictionary = {}
static var _remote: Dictionary = {}


# ------------------------------------------------------------------ settings
static func cfg() -> Dictionary:
	if not _remote.is_empty():
		return _remote
	if _base.is_empty():
		reload()
	return _base


## (Re)read the settings: the shipped file, then the administrator's copy.
static func reload() -> void:
	_base = _read(RES)
	var admin := _read(ADMIN)
	for k in admin:
		if not String(k).begins_with("_"):
			_base[k] = admin[k]
	_base.max_plus = clampi(int(_base.get("max_plus", 10)), 1, 10)   # +10 is the absolute maximum


static func _read(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var f := FileAccess.open(path, FileAccess.READ)
	var d = JSON.parse_string(f.get_as_text()) if f else null
	return d if d is Dictionary else {}


## Online client: the server's settings (rates, failure rules, values).
static func use_remote(d: Dictionary) -> void:
	_remote = d.duplicate(true) if d is Dictionary else {}
	if not _remote.is_empty():
		_remote.max_plus = clampi(int(_remote.get("max_plus", 10)), 1, 10)


static func max_plus() -> int:
	return int(cfg().get("max_plus", 10))


## Every material as an item definition: added to the item table at start so
## the bag, the shop, trade and tooltips treat them like any other item.
static func register(items: Dictionary) -> void:
	var c := cfg()
	for group in ["elixirs", "boosters", "magic_stones", "attribute_stones"]:
		var d: Dictionary = c.get(group, {})
		for k in d:
			var m: Dictionary = d[k]
			items[k] = {"name": String(m.name), "kind": "alchemy", "alch": group, "rarity": String(m.get("rarity", "fine")),
				"desc": material_desc(k), "price": int(m.get("price", 100)), "value": maxi(1, int(m.get("price", 100)) / 4),
				"stack": int(m.get("stack", 50)), "tint": String(m.get("tint", "#c8c0b0")), "icon": "◆"}


## The material's settings and its group ("" if not a material).
static func material(k: String) -> Dictionary:
	var c := cfg()
	for group in ["elixirs", "boosters", "magic_stones", "attribute_stones"]:
		if c.get(group, {}).has(k):
			var m: Dictionary = c[group][k].duplicate()
			m.group = group
			return m
	return {}


static func material_desc(k: String) -> String:
	var m := material(k)
	if m.is_empty():
		return ""
	var t := String(m.get("desc", ""))
	t = t.replace("{value}", str(m.get("value", ""))).replace("{max_target}", str(m.get("max_target", "")))
	match String(m.group):
		"elixirs":
			t += "\nWorks on: %s." % category_label(String(m.category))
		"magic_stones":
			t += "\nWorks on: %s. Adds: %s (%d–%d, up to %d)." % [_cats(m.fits, ", "),
				String(m.label).replace("{v}", "").replace("+%", "%").strip_edges(), int(m.roll[0]), int(m.roll[1]), int(m.cap)]
		"attribute_stones":
			t += "\nWorks on weapons, armour, shields and accessories."
	return t


static func _cats(list: Array, sep: String) -> String:
	var out := PackedStringArray()
	for x in list:
		out.append(category_label(String(x)))
	return sep.join(out)


static func category_label(cat: String) -> String:
	return {"weapon": "weapons", "protector": "armour and shields", "accessory": "accessories"}.get(cat, cat)


# ------------------------------------------------------------------ pieces
## "weapon" | "protector" | "accessory" | "" for an item definition.
static func category(it: Dictionary) -> String:
	if it.get("kind", "") != "equip":
		return ""
	var slot := String(it.get("slot", ""))
	var cats: Dictionary = cfg().get("categories", {})
	for cat in cats:
		if slot in cats[cat]:
			return cat
	return ""


## The bag entry at `idx` if it is a piece alchemy can work on, else {}.
static func piece(c: Dictionary, idx: int) -> Dictionary:
	if idx < 0 or idx >= c.get("inv", []).size():
		return {}
	var e = c.inv[idx]
	if not e is Dictionary or category(Items.item(String(e.key))).is_empty():
		return {}
	return e


static func _rate_for(target: int) -> float:
	return float(cfg().get("rates", {}).get(str(target), 0))


static func _boost(k: String) -> Dictionary:
	return cfg().get("boosters", {}).get(k, {})


## The helper materials tab `tab` accepts.
static func helpers_for(tab: String) -> Array:
	var out: Array = []
	var b: Dictionary = cfg().get("boosters", {})
	for k in b:
		var t := String(b[k].get("tab", ""))
		if t == tab or (String(b[k].get("effect", "")) == "advanced" and tab in ["magic", "attr"]):
			out.append(k)
	return out


## The main materials tab `tab` accepts.
static func mains_for(tab: String) -> Array:
	match tab:
		"elixir": return cfg().get("elixirs", {}).keys()
		"magic": return cfg().get("magic_stones", {}).keys()
		"attr": return cfg().get("attribute_stones", {}).keys()
	return []


static func _effects(extra: Array) -> Dictionary:
	var fx := {}
	for k in extra:
		var b := _boost(String(k))
		if not b.is_empty():
			fx[String(b.effect)] = b
	return fx


## The element an attribute stone already put on a piece ("" = none).
static func element_of(opts: Dictionary) -> String:
	for el in ELEMENTS:
		for pre in ["el_", "res_"]:
			if opts.has(pre + el):
				return el
	if opts.has("mres"):
		return "dark"
	if opts.has("eres"):
		return "earth"
	return ""


static func _attr_side(cat: String) -> String:
	return "weapon" if cat == "weapon" else "armor"


# ------------------------------------------------------------------ checking
## Normalise a request from the network: right types, known keys only.
static func clean(req) -> Dictionary:
	if not req is Dictionary:
		return {}
	var extra: Array = []
	if req.get("extra") is Array:
		for k in req.extra:
			if (k is String or k is StringName) and extra.size() < MAX_EXTRA:
				extra.append(String(k))
	var idx = req.get("idx", -1)
	return {"tab": String(req.get("tab", "")) if req.get("tab") is String else "",
		"idx": int(idx) if idx is int or idx is float else -1,
		"main": String(req.get("main", "")) if req.get("main") is String else "", "extra": extra}


## "" if the request can be attempted, otherwise why not.
static func check(c: Dictionary, req: Dictionary) -> String:
	var tab := String(req.get("tab", ""))
	if not tab in TABS:
		return "Choose Magic Stone, Attribute Stone or Elixir."
	var e := piece(c, int(req.get("idx", -1)))
	if e.is_empty():
		return "Place a weapon, armour, shield or accessory in the item slot."
	var it := Items.item(String(e.key))
	var cat := category(it)
	var main := String(req.get("main", ""))
	if main == "":
		return "Place %s in the material slot." % {"elixir": "an elixir", "magic": "a magic stone", "attr": "an attribute stone"}[tab]
	if not main in mains_for(tab):
		return "That material does not belong in this tab."
	var opts: Dictionary = e.get("opts", {}) if e.get("opts") is Dictionary else {}
	var plus := int(e.get("plus", 0))
	match tab:
		"elixir":
			var el: Dictionary = cfg().elixirs[main]
			if String(el.category) != cat:
				return "%s only works on %s." % [String(el.name), category_label(String(el.category))]
			if plus >= max_plus():
				return "+%d is the highest enhancement level." % max_plus()
		"magic":
			var ms: Dictionary = cfg().magic_stones[main]
			if not cat in ms.fits:
				return "%s only works on %s." % [String(ms.name), _cats(ms.fits, " or ")]
			if int(opts.get(String(ms.opt), 0)) >= int(ms.cap):
				return "This piece already has the most %s it can hold." % String(ms.name).trim_suffix(" Stone").to_lower()
		"attr":
			var at: Dictionary = cfg().attribute_stones[main]
			var side: Dictionary = at[_attr_side(cat)]
			var have := element_of(opts)
			if have != "" and have != String(at.element) and not "elemental_stone" in req.get("extra", []):
				return "This piece already carries %s. An Elemental Stone lets a new element replace it." % have.capitalize()
			if int(opts.get(String(side.opt), 0)) >= int(side.cap):
				return "This piece already holds as much of this element as it can."
	var seen := {}
	for k in req.get("extra", []):
		if seen.has(k):
			return "Each helper material can be used once per attempt."
		seen[k] = true
		if not k in helpers_for(tab):
			return "%s cannot be used here." % String(Items.item(k).get("name", k))
		var b := _boost(k)
		if String(b.get("effect", "")) == "protect" and tab == "elixir" and plus + 1 > int(b.get("max_target", 10)):
			return "%s only protects attempts up to +%d." % [String(b.name), int(b.max_target)]
		if String(b.get("effect", "")) == "overwrite" and element_of(opts) == "":
			return "The Elemental Stone is only needed when the piece already has an element."
	for k in [main] + req.get("extra", []):
		if Items.count(c, k) < 1:
			return "You have no %s." % String(Items.item(k).get("name", k))
	return ""


## Everything the window shows before the attempt: {ok, why, rate, cur,
## next, max, fail: text, protect: text, roll: [lo, hi], opt_label}.
static func preview(c: Dictionary, req: Dictionary) -> Dictionary:
	var why := check(c, req)
	var out := {"ok": why == "", "why": why, "rate": 0.0, "cur": 0, "next": 0, "max": max_plus(), "fail": "", "protect": ""}
	var e := piece(c, int(req.get("idx", -1)))
	if e.is_empty():
		return out
	var tab := String(req.get("tab", ""))
	var plus := int(e.get("plus", 0))
	out.cur = plus
	out.next = mini(plus + 1, max_plus())
	var fx := _effects(req.get("extra", []))
	if tab == "elixir":
		var rate := _rate_for(plus + 1)
		if fx.has("luck"):
			rate += float(fx.luck.get("value", 0))
		out.rate = clampf(rate, 0.0, 100.0)
		var f := fail_outcome(plus + 1, fx)
		out.fail = fail_text(f, plus)
		out.fail_kind = String(f.outcome)
		var p := PackedStringArray()
		if fx.has("protect"):
			p.append("Protection Stone: no loss of level and no destruction (up to +%d)." % int(fx.protect.get("max_target", 7)))
		if fx.has("no_destroy"):
			p.append("Immortal Stone: the item cannot be destroyed.")
		if fx.has("no_drop"):
			p.append("Astral Stone: the item keeps its level.")
		if fx.has("refund"):
			p.append("Enhancement Stabilizer: the elixir is kept if the attempt fails.")
		if fx.has("luck"):
			p.append("Lucky Stone: +%d%% success chance." % int(fx.luck.get("value", 0)))
		out.protect = "\n".join(p)
	elif tab in ["magic", "attr"] and String(req.get("main", "")) in mains_for(tab):
		var d := _stone(tab, String(req.main), category(Items.item(String(e.key))))
		out.rate = 100.0 if fx.has("advanced") else float(d.get("chance", 100))
		var lo := int(d.roll[0])
		var hi := int(d.roll[1])
		if fx.has("advanced"):
			lo = ceili((lo + hi) / 2.0)
		out.roll = [lo, hi]
		out.opt_label = String(d.label)
		var opts: Dictionary = e.get("opts", {}) if e.get("opts") is Dictionary else {}
		out.opt_now = int(opts.get(String(d.opt), 0))
		out.cap = int(d.cap)
		out.fail = "On failure only the stone is used up; the item is not harmed."
		if fx.has("advanced"):
			out.protect = "Advanced Alchemy Stone: the stone always takes, from the upper half of its range."
		if fx.has("overwrite"):
			out.protect += ("\n" if out.protect != "" else "") + "Elemental Stone: the old element is removed first."
	return out


## The stone settings for the piece's category (attribute stones differ for
## weapons and the rest): {opt, label, roll, cap, chance}.
static func _stone(tab: String, k: String, cat: String) -> Dictionary:
	if tab == "magic":
		return cfg().magic_stones[k]
	var at: Dictionary = cfg().attribute_stones[k]
	var d: Dictionary = at[_attr_side(cat)].duplicate()
	d.chance = at.get("chance", 100)
	return d


## What a failed enhancement to `target` does, after the helpers:
## {outcome: keep|drop|destroy, levels}.
static func fail_outcome(target: int, fx: Dictionary) -> Dictionary:
	var c := cfg()
	var f := {"outcome": "keep", "levels": 0}
	for r in c.get("failure", []):
		if target <= int(r.get("max_target", 0)):
			f = {"outcome": String(r.outcome), "levels": int(r.get("levels", 0))}
			break
	if f.outcome == "destroy" and not bool(c.get("destroy_enabled", true)):
		var fb: Dictionary = c.get("destroy_fallback", {"outcome": "drop", "levels": 3})
		f = {"outcome": String(fb.get("outcome", "drop")), "levels": int(fb.get("levels", 3))}
	if fx.has("protect") and target <= int(fx.protect.get("max_target", 7)):
		return {"outcome": "keep", "levels": 0}
	if f.outcome == "destroy" and fx.has("no_destroy"):
		var fb: Dictionary = c.get("destroy_fallback", {"outcome": "drop", "levels": 3})
		f = {"outcome": "drop", "levels": int(fb.get("levels", 3))}
	if f.outcome == "drop" and fx.has("no_drop"):
		f = {"outcome": "keep", "levels": 0}
	return f


static func fail_text(f: Dictionary, plus: int) -> String:
	match String(f.outcome):
		"drop":
			return "On failure: the item drops to +%d." % maxi(0, plus - int(f.levels))
		"destroy":
			return "On failure: the item is DESTROYED."
	return "On failure: the item keeps +%d." % plus


# ------------------------------------------------------------------ resolving
## A random number 0 <= x < 1 from the operating system's secure generator.
static func secure_roll() -> float:
	var b := Crypto.new().generate_random_bytes(4)
	var v := b.decode_u32(0)
	return float(v) / 4294967296.0


## Carry out the request on `c` with `rolls` = [success roll 0..1, value roll
## 0..1] (the server's secure rolls; single player rolls the same way).
## Validates again, takes the materials and changes the piece; returns
## {ok, msg, success, ...}. Nothing is changed when ok is false.
static func resolve(c: Dictionary, req: Dictionary, rolls: Array) -> Dictionary:
	req = clean(req)
	var why := check(c, req)
	if why != "":
		return {"ok": false, "msg": why}
	var pv := preview(c, req)
	var idx := int(req.idx)
	var e: Dictionary = c.inv[idx]
	var it := Items.item(String(e.key))
	var cat := category(it)
	var tab := String(req.tab)
	var fx := _effects(req.extra)
	var r0 := clampf(float(rolls[0]) if rolls.size() > 0 else 1.0, 0.0, 0.999999)
	var r1 := clampf(float(rolls[1]) if rolls.size() > 1 else 0.0, 0.0, 0.999999)
	var success := r0 * 100.0 < float(pv.rate)
	var res := {"ok": true, "success": success, "tab": tab, "key": String(e.key), "name": String(it.name),
		"rate": float(pv.rate), "roll": snappedf(r0 * 100.0, 0.01), "main": String(req.main)}
	# materials: the main one (kept by the stabilizer on a failed enhancement), then every helper
	var used: Array = []
	if success or tab != "elixir" or not fx.has("refund"):
		var n_main: int = maxi(1, int(cfg().get("elixir_consume", 1))) if tab == "elixir" else 1
		for i in n_main:
			used.append(String(req.main))
	for k in req.extra:
		used.append(String(k))
	for k in used:
		if not _take(c, k, idx):
			return {"ok": false, "msg": "Materials are missing."}       # cannot happen after check()
	res.used = used
	var plus := int(e.get("plus", 0))
	res.plus_from = plus
	if tab == "elixir":
		if success:
			plus = mini(plus + 1, max_plus())
			res.msg = "Success! %s is now +%d." % [String(it.name), plus]
		else:
			var f := fail_outcome(plus + 1, fx)
			res.outcome = String(f.outcome)
			match String(f.outcome):
				"drop":
					plus = maxi(0, plus - int(f.levels))
					res.msg = "The enhancement failed. %s fell to +%d." % [String(it.name), plus]
				"destroy":
					c.inv[idx] = null
					res.destroyed = true
					res.plus_to = 0
					res.msg = "The enhancement failed and %s +%d shattered." % [String(it.name), res.plus_from]
					return res
				_:
					res.msg = "The enhancement failed. %s keeps +%d." % [String(it.name), plus]
		if plus > 0:
			e.plus = plus
		else:
			e.erase("plus")
		res.plus_to = plus
		return res
	# magic / attribute stone
	var d := _stone(tab, String(req.main), cat)
	var opts: Dictionary = e.get("opts", {}).duplicate() if e.get("opts") is Dictionary else {}
	if not success:
		res.msg = "The %s did not take. The item is unharmed." % String(Items.item(String(req.main)).get("name", "stone"))
		res.plus_to = plus
		return res
	if tab == "attr" and fx.has("overwrite"):
		for k in opts.keys():
			if String(k).begins_with("el_") or String(k).begins_with("res_") or k in ["mres", "eres"]:
				opts.erase(k)
	var lo := int(d.roll[0])
	var hi := int(d.roll[1])
	if fx.has("advanced"):
		lo = ceili((lo + hi) / 2.0)
	var v := lo + int(floor(r1 * (hi - lo + 1)))
	var o := String(d.opt)
	var before := int(opts.get(o, 0))
	opts[o] = mini(int(d.cap), before + v)
	e.opts = opts
	res.opt = o
	res.value = int(opts[o]) - before
	res.total = int(opts[o])
	res.plus_to = plus
	res.msg = "Success! %s: %s." % [String(it.name), String(d.label).replace("{v}", str(res.total))]
	return res


## Take one `k` from the bag (never from the piece's own slot).
static func _take(c: Dictionary, k: String, skip: int) -> bool:
	for i in c.inv.size():
		var e = c.inv[i]
		if i != skip and e != null and String(e.key) == k and int(e.n) > 0:
			Items.remove_one(c, i)
			return true
	return false


# ------------------------------------------------------------------ the stats
## Add the enhancement level and the stones of one worn piece to the
## equipment bonus `b` (Items.equip_bonus). `base`: the piece's own stats.
static func piece_bonus(b: Dictionary, base: Dictionary, plus: int, opts: Dictionary) -> void:
	if plus > 0:
		var f := float(cfg().get("plus_stat_pct", 8)) * clampi(plus, 0, 10) / 100.0
		for k in ["atk", "def", "pdef", "mdef", "hp", "mp"]:
			if base.has(k):
				b[k] = b.get(k, 0) + roundi(float(base[k]) * f)
	for o in opts:
		var v := float(opts[o])
		match String(o):
			"patk_pct": b.atk = b.get("atk", 0) + roundi(float(base.get("atk", 0)) * v / 100.0)
			"pdef_pct": b.def = b.get("def", 0) + roundi(float(base.get("def", 0) + base.get("pdef", 0)) * v / 100.0)
			"mdef_pct": b.mdef = b.get("mdef", 0) + roundi(float(base.get("mdef", 0)) * v / 100.0)
			"crit": b.crit = float(b.get("crit", 0.0)) + v / 100.0
			_: b[o] = b.get(o, 0) + v      # matk, hit, parry, hp, mp, el_*, res_*, mres, eres


## Extra tooltip lines for a piece: its enhancement and stones.
static func tooltip_lines(it: Dictionary, plus: int, opts) -> PackedStringArray:
	var out := PackedStringArray()
	if plus > 0:
		out.append("Enhancement +%d: base stats +%d%%" % [plus, roundi(float(cfg().get("plus_stat_pct", 8)) * plus)])
	if opts is Dictionary:
		for o in opts:
			var lbl := opt_label(String(o))
			if lbl != "":
				out.append("◆ " + lbl.replace("{v}", str(int(opts[o]))))
	return out


## The display label of an option key ("" if unknown).
static func opt_label(o: String) -> String:
	var c := cfg()
	for k in c.get("magic_stones", {}):
		if String(c.magic_stones[k].opt) == o:
			return String(c.magic_stones[k].label)
	for k in c.get("attribute_stones", {}):
		for side in ["weapon", "armor"]:
			if String(c.attribute_stones[k][side].opt) == o:
				return String(c.attribute_stones[k][side].label)
	return ""


## The cap of an option key (0 = unknown key).
static func opt_cap(o: String) -> int:
	var c := cfg()
	for k in c.get("magic_stones", {}):
		if String(c.magic_stones[k].opt) == o:
			return int(c.magic_stones[k].cap)
	for k in c.get("attribute_stones", {}):
		for side in ["weapon", "armor"]:
			if String(c.attribute_stones[k][side].opt) == o:
				return int(c.attribute_stones[k][side].cap)
	return 0


## Options that came over the network (trade): known keys, capped values.
static func sanitize_opts(opts) -> Dictionary:
	var out := {}
	if not opts is Dictionary:
		return out
	for o in opts:
		var cap := opt_cap(String(o))
		var v = opts[o]
		if cap > 0 and (v is int or v is float) and int(v) > 0:
			out[String(o)] = mini(int(v), cap)
	return out


## The extra damage a weapon's attribute stone adds to a hit (one part per
## element): fire / frost / lightning as elemental damage, darkness as
## magical damage and earth as physical damage, all from attack power.
static func weapon_parts(st: Dictionary) -> Array:
	var out: Array = []
	var atk := float(st.get("atk", 0))
	for el in ELEMENTS:
		var pct := float(st.get("el_" + el, 0))
		if pct <= 0.0:
			continue
		var base: float
		var kind := "elem"
		var e: String = el
		match el:
			"dark":
				kind = "mag"
				e = "arcane"
				base = atk * pct / 100.0 * (1.0 + float(st.get("mag_dmg", 0)) / 100.0)
			"earth":
				kind = "phys"
				e = "phys"
				base = atk * pct / 100.0 * (1.0 + float(st.get("phys_dmg", 0)) / 100.0)
			_:
				base = atk * pct / 100.0 * (1.0 + float(st.get(el + "_dmg", 0)) / 100.0)
		out.append({"kind": kind, "el": e, "pct": pct, "min": maxi(1, roundi(base * 0.9)), "max": maxi(1, roundi(base * 1.1))})
	return out
