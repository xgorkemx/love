extends SceneTree
## Inventory sorting and the equipment comparison (headless, no save touched).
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


func _go() -> void:
	var IT = load("res://scripts/logic/items.gd")
	var c := {"archetype": "western", "level": 20, "inv": []}
	IT.ensure(c)
	c.equip = {"weapon": "western_weapon_2", "ring": "ring_3"}
	c.inv[40] = {"key": "jackalPelt", "n": 3}
	c.inv[3] = {"key": "hpPotion", "n": 20}
	c.inv[70] = {"key": "hpPotion", "n": 45}
	c.inv[10] = {"key": "ring_1", "n": 1}
	c.inv[50] = {"key": "western_weapon_3", "n": 1}
	c.inv[60] = {"key": "western_weapon_3", "n": 1, "plus": 4}
	c.inv[5] = {"key": "western_weapon_1", "n": 1}
	var before := 0
	for e in c.inv:
		if e != null: before += int(e.n)
	IT.sort_bag(c)
	var after := 0
	var keys: Array = []
	for e in c.inv:
		if e != null:
			after += int(e.n)
			keys.append(e.key + ("+%d" % e.plus if e.has("plus") else "") + "x%d" % e.n)
	printerr(keys)
	check(1, "no item lost or duplicated", before == after, "%d -> %d" % [before, after])
	check(2, "items packed at the front", c.inv[keys.size()] == null and c.inv[keys.size() - 1] != null)
	check(3, "weapons first, best level / enhanced first", keys[0] == "western_weapon_3+4x1" and keys[1] == "western_weapon_3x1" and keys[2] == "western_weapon_1x1", str(keys.slice(0, 3)))
	check(4, "ring after weapons", keys[3] == "ring_1x1")
	check(5, "potions merged into full stacks", keys.has("hpPotionx50") and keys.has("hpPotionx15"))
	check(6, "materials last", keys[keys.size() - 1] == "jackalPeltx3")
	IT.sort_bag(c)
	var keys2: Array = []
	for e in c.inv:
		if e != null: keys2.append(e.key + ("+%d" % e.plus if e.has("plus") else "") + "x%d" % e.n)
	check(7, "sorting twice changes nothing", keys == keys2)
	# compare
	var d: Array = IT.compare(c, "western_weapon_3")
	var atk3: float = float(IT.item("western_weapon_3").stats.get("atk", 0)) - float(IT.item("western_weapon_2").stats.get("atk", 0))
	check(8, "better weapon shows a positive attack delta", d.size() > 0 and d[0].label == "Attack" and is_equal_approx(d[0].delta, atk3), str(d))
	var d1: Array = IT.compare(c, "western_weapon_1")
	check(9, "weaker weapon shows a negative delta", d1.size() > 0 and d1[0].delta < 0, str(d1))
	check(10, "ring compared with the worn ring", IT.compare_slot(c, "ring_1") == "ring")
	c.equip.ring2 = "ring_1"
	check(11, "with two rings: compared with the weaker one", IT.compare_slot(c, "ring_2") == "ring2")
	check(12, "potion has nothing to compare", IT.compare_slot(c, "hpPotion") == "" and IT.compare(c, "hpPotion").is_empty())
	c.equip.erase("weapon")
	check(13, "empty slot: no comparison rows", IT.compare(c, "western_weapon_3").is_empty() and IT.compare_slot(c, "western_weapon_3") == "weapon")
	printerr("INV TEST: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
