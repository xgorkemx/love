extends SceneTree
## Quest rules (headless): accept, requirements, kill / collect / talk
## progress, hand-in with rewards, bag-full refusal, abandon. No save touched.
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
	var Q = load("res://scripts/logic/quests.gd")
	var IT = load("res://scripts/logic/items.gd")
	var EC = load("res://scripts/logic/economy.gd")
	var G = root.get_node("Game")
	var c := {"archetype": "western", "level": 1, "exp": 0, "inv": [], "gold": 0, "name": "T"}
	IT.ensure(c)
	Q.ensure(c)
	# every quest refers to things that exist
	var bad := []
	for id in Q.DATA:
		var q: Dictionary = Q.DATA[id]
		if not Q.NPC_NAMES.has(q.giver) or not Q.NPC_NAMES.has(Q.turn_in_npc(id)): bad.append(id + ":npc")
		for o in q.objectives:
			if o.type == "kill" and not G.data.monsters.has(o.monster): bad.append(id + ":" + o.monster)
			if o.type == "collect" and IT.item(o.item).is_empty(): bad.append(id + ":" + o.item)
			if o.type == "talk" and not Q.NPC_NAMES.has(o.npc): bad.append(id + ":" + o.npc)
		for r in q.get("requires", []):
			if not Q.DATA.has(r): bad.append(id + ":req " + r)
		for arch in ["western", "eastern", "archer"]:
			var cc := {"archetype": arch}
			if q.reward.has("classItem") and IT.item("%s_%s" % [arch, q.reward.classItem]).is_empty(): bad.append(id + ":class " + arch)
	check(1, "all NPCs, monsters, items and class rewards exist", bad.is_empty(), str(bad))
	check(2, "guard offers the first quest", Q.for_npc(c, "guard").offer.has("q_welcome") and Q.marker(c, "guard") == "!")
	check(3, "chained quest locked before its requirement", Q.can_accept(c, "q_meadow") != "")
	check(4, "accept", Q.accept(c, "q_welcome") == "" and Q.state(c, "q_welcome") == "active")
	check(5, "cannot accept twice", Q.accept(c, "q_welcome") != "")
	check(6, "talk objective not met yet", not Q.is_complete(c, "q_welcome"))
	check(7, "talking to the governor meets it", Q.on_talk(c, "governor") == ["q_welcome"] and Q.is_complete(c, "q_welcome"))
	check(8, "governor shows '?'", Q.marker(c, "governor") == "?" and Q.for_npc(c, "governor").turn_in.has("q_welcome"))
	var exp0 := int(c.exp)
	var gold0: int = EC.wallet(c)
	var r: Dictionary = Q.turn_in(c, "q_welcome")
	check(9, "hand-in pays exp, gold and items", r.error == "" and int(c.exp) + 0 >= 0 and EC.wallet(c) == gold0 + 20 and IT.count(c, "hpPotion") == 3, str(r))
	check(10, "exp granted (level or exp rose)", int(c.level) > 1 or int(c.exp) > exp0)
	check(11, "quest done, cannot redo", Q.state(c, "q_welcome") == "done" and Q.can_accept(c, "q_welcome") != "")
	# kill quest
	check(12, "next quest unlocked", Q.accept(c, "q_meadow") == "")
	for i in 4: Q.on_kill(c, "boar")
	Q.on_kill(c, "fox")
	check(13, "kills counted for the right monster only", Q.progress(c, "q_meadow", 0) == 4)
	for i in 5: Q.on_kill(c, "boar")
	check(14, "kill count capped at the goal", Q.progress(c, "q_meadow", 0) == 6 and Q.is_complete(c, "q_meadow"))
	# collect quest + full bag
	c.level = 3
	check(15, "collect quest accepted", Q.accept(c, "q_foxtails") == "")
	IT.add(c, "foxTail", 3)
	check(16, "collect progress reads the bag", Q.progress(c, "q_foxtails", 0) == 3 and not Q.is_complete(c, "q_foxtails"))
	IT.add(c, "foxTail", 4)
	check(17, "collect complete", Q.is_complete(c, "q_foxtails"))
	var saved_inv: Array = c.inv.duplicate(true)
	for i in c.inv.size():
		if c.inv[i] == null: c.inv[i] = {"key": "tusk", "n": 1}
	# meadow reward: ring_1 (needs a slot) + potions (stack onto existing)
	var rf: Dictionary = Q.turn_in(c, "q_meadow")
	check(18, "full bag: hand-in refused, nothing taken", rf.error != "" and Q.state(c, "q_meadow") == "active", rf.error)
	c.inv = saved_inv
	var r2: Dictionary = Q.turn_in(c, "q_foxtails")
	check(19, "collect hand-in takes exactly 5 tails", r2.error == "" and IT.count(c, "foxTail") == 2, str(IT.count(c, "foxTail")))
	var r3: Dictionary = Q.turn_in(c, "q_meadow")
	check(20, "kill quest reward ring in bag", r3.error == "" and IT.count(c, "ring_1") == 1)
	# class item
	c.level = 7
	Q.accept(c, "q_bandits")
	for i in 6: Q.on_kill(c, "bandit")
	for i in 4: Q.on_kill(c, "banditArcher")
	var r4: Dictionary = Q.turn_in(c, "q_bandits")
	check(21, "class reward matches the class", r4.error == "" and IT.count(c, "western_weapon_2") == 1)
	# abandon + level gate
	check(22, "level gate", Q.can_accept(c, "q_wolves").begins_with("Requires level"))
	c.level = 10
	Q.accept(c, "q_wolves")
	Q.on_kill(c, "wolf")
	Q.abandon(c, "q_wolves")
	check(23, "abandon clears the quest", Q.state(c, "q_wolves") == "" and Q.accept(c, "q_wolves") == "" and Q.progress(c, "q_wolves", 0) == 0)
	# save round-trip
	var js := JSON.stringify(c)
	var c2: Dictionary = JSON.parse_string(js)
	check(24, "quests survive a JSON save / load", Q.state(c2, "q_bandits") == "done" and Q.state(c2, "q_wolves") == "active")
	Q.on_kill(c2, "wolf")
	check(25, "progress works after loading (floats from JSON)", Q.progress(c2, "q_wolves", 0) == 1)
	printerr("QUEST TEST: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
