extends SceneTree
## Alchemy rules (headless, no save touched): enhancement rates and the +10
## cap, failure outcomes and the protection stones, magic / attribute
## stones, material use, stats, trade sanitising and request validation.
var fails := 0
var passes := 0


func _initialize() -> void:
	_go.call_deferred()


func check(n: int, what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  #%d %s %s" % ["PASS" if ok else "FAIL", n, what, info])


func _char() -> Dictionary:
	var IT = load("res://scripts/logic/items.gd")
	var c := {"archetype": "western", "level": 20, "inv": [], "gold": 0}
	IT.ensure(c)
	c.equip = {}
	return c


func _go() -> void:
	var AL = load("res://scripts/logic/alchemy.gd")
	var IT = load("res://scripts/logic/items.gd")
	var CS = load("res://scripts/logic/character_stats.gd")
	var TL = load("res://scripts/logic/trade_logic.gd")
	var cfg: Dictionary = AL.cfg()
	check(1, "settings load, +10 max", int(cfg.max_plus) == 10)
	var want := {"1": 90, "2": 80, "3": 70, "4": 55, "5": 40, "6": 25, "7": 15, "8": 10, "9": 6, "10": 3}
	var ok := true
	for k in want:
		ok = ok and int(cfg.rates[k]) == want[k]
	check(2, "success rates +1..+10 as specified", ok)
	var items: Dictionary = root.get_node("Game").data.items.ITEMS
	ok = true
	for k in ["weapon_elixir", "protector_elixir", "accessory_elixir", "lucky_stone", "immortal_stone", "astral_stone",
			"advanced_alchemy_stone", "protection_stone", "elemental_stone", "enhancement_stabilizer",
			"stone_patk", "stone_matk", "stone_pdef", "stone_mdef", "stone_crit", "stone_hit", "stone_parry", "stone_hp", "stone_mp",
			"attr_fire", "attr_ice", "attr_light", "attr_dark", "attr_earth"]:
		ok = ok and items.has(k) and String(items[k].kind) == "alchemy" and String(items[k].desc) != ""
	check(3, "every material is a real item with name and description", ok)
	var sword := "western_weapon_3"
	check(4, "categories", AL.category(IT.item(sword)) == "weapon" and AL.category(IT.item("boots_2")) == "protector"
		and AL.category(IT.item("ring_1")) == "accessory" and AL.category(IT.item("hpPotion")) == "")

	# ---- enhancement
	var c := _char()
	c.inv[0] = {"key": sword, "n": 1}
	c.inv[1] = {"key": "weapon_elixir", "n": 10}
	c.inv[2] = {"key": "protector_elixir", "n": 1}
	var req := {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": []}
	var pv: Dictionary = AL.preview(c, req)
	check(5, "preview +0 -> +1 at 90%", pv.ok and int(pv.cur) == 0 and int(pv.next) == 1 and is_equal_approx(float(pv.rate), 90.0), str(pv))
	check(6, "wrong elixir is refused", AL.check(c, {"tab": "elixir", "idx": 0, "main": "protector_elixir", "extra": []}) != "")
	check(7, "elixir in the magic tab is refused", AL.check(c, {"tab": "magic", "idx": 0, "main": "weapon_elixir", "extra": []}) != "")
	check(8, "non-equipment piece is refused", AL.check(c, {"tab": "elixir", "idx": 1, "main": "weapon_elixir", "extra": []}) != "")
	var r: Dictionary = AL.resolve(c, req, [0.0, 0.0])
	check(9, "success raises +1 and uses one elixir", r.ok and r.success and int(c.inv[0].plus) == 1 and int(c.inv[1].n) == 9, str(r))
	r = AL.resolve(c, req, [0.99, 0.0])
	check(10, "failure at +2 keeps the level", r.ok and not r.success and int(c.inv[0].plus) == 1 and int(c.inv[1].n) == 8)
	c.inv[0].plus = 5
	r = AL.resolve(c, req, [0.99, 0.0])
	check(11, "failure at +6 drops one level", int(c.inv[0].plus) == 4, str(c.inv[0]))
	c.inv[0].plus = 9
	r = AL.resolve(c, req, [0.99, 0.0])
	check(12, "failure at +10 destroys the item", c.inv[0] == null and r.get("destroyed", false))
	c.inv[0] = {"key": sword, "n": 1, "plus": 10}
	check(13, "+10 cannot be enhanced further", AL.check(c, req).contains("+10"))
	pv = AL.preview(c, req)
	check(14, "preview at +10 is not ok", not pv.ok)

	# ---- protection
	c.inv[0] = {"key": sword, "n": 1, "plus": 9}
	c.inv[3] = {"key": "immortal_stone", "n": 1}
	r = AL.resolve(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["immortal_stone"]}, [0.99, 0.0])
	check(15, "Immortal Stone: no destruction, level drops", c.inv[0] != null and int(c.inv[0].get("plus", 0)) == 6 and c.inv[3] == null, str(c.inv[0]))
	c.inv[0] = {"key": sword, "n": 1, "plus": 5}
	c.inv[3] = {"key": "astral_stone", "n": 1}
	r = AL.resolve(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["astral_stone"]}, [0.99, 0.0])
	check(16, "Astral Stone: keeps the level", int(c.inv[0].plus) == 5)
	c.inv[0] = {"key": sword, "n": 1, "plus": 8}
	c.inv[3] = {"key": "protection_stone", "n": 1}
	check(17, "Protection Stone refused above +7", AL.check(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["protection_stone"]}) != "")
	c.inv[0].plus = 6
	r = AL.resolve(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["protection_stone"]}, [0.99, 0.0])
	check(18, "Protection Stone: no loss at +7", int(c.inv[0].plus) == 6 and c.inv[3] == null)
	c.inv[3] = {"key": "lucky_stone", "n": 1}
	pv = AL.preview(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["lucky_stone"]})
	check(19, "Lucky Stone adds 5% (+7: 15 -> 20)", is_equal_approx(float(pv.rate), 20.0), str(pv.rate))
	var n_el := int(c.inv[1].n)
	c.inv[3] = {"key": "enhancement_stabilizer", "n": 1}
	r = AL.resolve(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["enhancement_stabilizer"]}, [0.99, 0.0])
	check(20, "Stabilizer keeps the elixir on failure", int(c.inv[1].n) == n_el and c.inv[3] == null)
	check(21, "unknown helper refused", AL.check(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["hpPotion"]}) != "")
	check(22, "missing material refused", AL.check(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["lucky_stone"]}) != "")
	check(23, "same helper twice refused", AL.check(c, {"tab": "elixir", "idx": 0, "main": "weapon_elixir", "extra": ["lucky_stone", "lucky_stone"]}) != "")

	# ---- magic stones
	c = _char()
	c.inv[0] = {"key": sword, "n": 1}
	c.inv[1] = {"key": "stone_patk", "n": 3}
	c.inv[2] = {"key": "stone_hp", "n": 1}
	c.inv[4] = {"key": "advanced_alchemy_stone", "n": 1}
	check(24, "HP stone does not fit a weapon", AL.check(c, {"tab": "magic", "idx": 0, "main": "stone_hp", "extra": []}) != "")
	r = AL.resolve(c, {"tab": "magic", "idx": 0, "main": "stone_patk", "extra": []}, [0.0, 0.0])
	check(25, "Physical Attack stone adds patk_pct", r.success and int(c.inv[0].opts.patk_pct) == 2 and int(c.inv[1].n) == 2, str(c.inv[0]))
	r = AL.resolve(c, {"tab": "magic", "idx": 0, "main": "stone_patk", "extra": []}, [0.99, 0.0])
	check(26, "failed stone: only the stone is used", not r.success and int(c.inv[0].opts.patk_pct) == 2 and int(c.inv[1].n) == 1)
	r = AL.resolve(c, {"tab": "magic", "idx": 0, "main": "stone_patk", "extra": ["advanced_alchemy_stone"]}, [0.99, 0.0])
	check(27, "Advanced stone always takes, upper half", r.success and int(r.value) >= 4, str(r))

	# ---- attribute stones
	c = _char()
	c.inv[0] = {"key": sword, "n": 1}
	c.inv[1] = {"key": "attr_fire", "n": 2}
	c.inv[2] = {"key": "attr_ice", "n": 1}
	c.inv[3] = {"key": "elemental_stone", "n": 1}
	c.inv[5] = {"key": "boots_2", "n": 1}
	r = AL.resolve(c, {"tab": "attr", "idx": 0, "main": "attr_fire", "extra": []}, [0.0, 0.5])
	check(28, "fire stone on a weapon: el_fire", r.success and int(c.inv[0].opts.el_fire) > 0)
	check(29, "second element refused without Elemental Stone", AL.check(c, {"tab": "attr", "idx": 0, "main": "attr_ice", "extra": []}) != "")
	r = AL.resolve(c, {"tab": "attr", "idx": 0, "main": "attr_ice", "extra": ["elemental_stone"]}, [0.0, 0.5])
	check(30, "Elemental Stone replaces the element", r.success and not c.inv[0].opts.has("el_fire") and c.inv[0].opts.has("el_ice"), str(c.inv[0]))
	r = AL.resolve(c, {"tab": "attr", "idx": 5, "main": "attr_fire", "extra": []}, [0.0, 0.5])
	check(31, "fire stone on armour: res_fire", r.success and c.inv[5].opts.has("res_fire"))

	# ---- stats: enhancement and stones change real numbers
	c = _char()
	c.equip = {"weapon": sword}
	var base: Dictionary = CS.compute(c)
	c.equip_plus = {"weapon": 5}
	var plus5: Dictionary = CS.compute(c)
	check(32, "+5 raises attack", int(plus5.atk) > int(base.atk), "%d -> %d" % [base.atk, plus5.atk])
	c.equip_opts = {"weapon": {"patk_pct": 10, "hit": 20, "crit": 2, "el_fire": 10}}
	var st: Dictionary = CS.compute(c)
	check(33, "stones raise attack, hit and crit", int(st.atk) > int(plus5.atk) and int(st.hit) == int(plus5.hit) + 20 and float(st.critChance) > float(plus5.critChance))
	var parts: Array = AL.weapon_parts(st)
	check(34, "fire stone adds a fire damage part", parts.size() == 1 and String(parts[0].el) == "fire" and int(parts[0].min) > 0, str(parts))
	c.equip_opts = {"chest": {"res_fire": 12, "eres": 10}}
	c.equip.chest = "western_chest_2"
	var st2: Dictionary = CS.compute(c)
	check(35, "armour stones: resistance and defence", float(st2.get("res_fire", 0)) >= 12.0 and int(st2.def) > int(plus5.def))

	# ---- carrying: equip / unequip / ring swap / trade
	c = _char()
	c.inv[0] = {"key": sword, "n": 1, "plus": 7, "opts": {"patk_pct": 9}}
	IT.equip_from(c, 0, "weapon")
	check(36, "equipping carries plus and stones", IT.plus_of(c, "weapon") == 7 and int(IT.opts_of(c, "weapon").patk_pct) == 9)
	IT.unequip(c, "weapon", 4)
	check(37, "unequipping carries them back", c.inv[4] != null and int(c.inv[4].plus) == 7 and int(c.inv[4].opts.patk_pct) == 9 and not c.get("equip_opts", {}).has("weapon"))
	c.equip = {"ring": "ring_1", "ring2": "ring_2"}
	c.equip_plus = {"ring": 3}
	c.equip_opts = {"ring": {"crit": 2}}
	IT.swap_slots(c, "ring", "ring2")
	check(38, "ring swap moves plus and stones", c.equip.ring2 == "ring_1" and IT.plus_of(c, "ring2") == 3 and IT.opts_of(c, "ring2").has("crit") and IT.plus_of(c, "ring") == 0)
	var got := {"items": [{"key": sword, "n": 1, "plus": 99, "opts": {"patk_pct": 999, "hack": 5}}], "gold": 0}
	var c2 := _char()
	TL.complete(c2, got)
	var e = c2.inv[0]
	check(39, "trade clamps plus to +10 and stones to their caps", e != null and int(e.plus) == 10 and int(e.opts.patk_pct) == 25 and not e.opts.has("hack"), str(e))
	var tt: String = IT.tooltip(c2, sword, 1, 10, e.opts)
	check(40, "tooltip shows enhancement and stones", tt.contains("+10") and tt.contains("Physical attack +25%"), tt)

	# ---- request cleaning
	var cl: Dictionary = AL.clean({"tab": 5, "idx": "x", "main": null, "extra": ["a", 1, "b", "c", "d", "e"]})
	check(41, "bad requests are cleaned", cl.tab == "" and cl.idx == -1 and cl.main == "" and cl.extra.size() == 4)
	var rb: Dictionary = AL.resolve(_char(), cl, [0.0, 0.0])
	check(42, "invalid request changes nothing", not rb.ok)
	var s := 0.0
	for i in 2000:
		s += AL.secure_roll()
	check(43, "secure roll spreads 0..1", s / 2000.0 > 0.45 and s / 2000.0 < 0.55, str(s / 2000.0))
	printerr("ALCHEMY: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
