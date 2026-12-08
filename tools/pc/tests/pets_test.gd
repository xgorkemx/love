extends SceneTree
## The ten Item Mall pets added with the CC0 animal models: five pickup and
## five attack pets, each with its own abilities; attack pets grow from level
## 1 up to their owner's level (PetGrowth).
##   godot --headless --path pc -s ../tools/pc/tests/pets_test.gd
var fails := 0
var passes := 0

const PICKUP := ["pet_corgi", "pet_ferret", "pet_piglet", "pet_kitten", "pet_red_panda"]
const ATTACK := ["pet_tiger", "pet_lynx", "pet_fox", "pet_bear_cub", "pet_wild_dog"]


func _initialize() -> void:
	_go.call_deferred()


func check(what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  %s %s" % ["PASS" if ok else "FAIL", what, info])


func _fake_monster(hp: int, max_hp: int) -> Node3D:
	var gs := GDScript.new()
	gs.source_code = "extends Node3D\nvar stats := {}\nvar hp := 0\nvar level := 10\n"
	gs.reload()
	var m: Node3D = gs.new()
	m.stats = {"maxHp": max_hp, "def": 20, "parry": 0}
	m.hp = hp
	return m


func _go() -> void:
	var IM = load("res://scripts/logic/item_mall.gd")
	var PM = load("res://scripts/world/pet_model.gd")
	var PT = load("res://scripts/world/pet.gd")
	# --- data: five of each kind, all new and well formed
	var ids: Array = []
	for p in IM.PETS:
		ids.append(p.id)
	var unique := {}
	for i in ids:
		unique[i] = true
	check("pet ids are unique", unique.size() == ids.size())
	var ok_kind := true
	for id in PICKUP:
		var p: Dictionary = IM.pet(id)
		ok_kind = ok_kind and not p.is_empty() and p.kind == "pickup" and p.sub == "ability_pet"
	check("five new pickup pets (Ability Pet tab)", ok_kind)
	ok_kind = true
	for id in ATTACK:
		var p: Dictionary = IM.pet(id)
		ok_kind = ok_kind and not p.is_empty() and p.kind == "attack" and p.sub == "growth_pet"
	check("five new attack pets (Growth Pet tab)", ok_kind)
	# --- models: each its own GLB with the clips the pet plays
	var models := {}
	var clips_ok := true
	var bad := []
	for id in PICKUP + ATTACK:
		var p: Dictionary = IM.pet(id)
		models[p.model] = true
		var d: Dictionary = PM.DEFS.get(p.model, {})
		if d.is_empty() or not ResourceLoader.exists(d.file):
			clips_ok = false
			bad.append(id)
			continue
		var sc: Node = (load(d.file) as PackedScene).instantiate()
		var ap: AnimationPlayer = sc.find_child("AnimationPlayer", true, false)
		for role in ["idle", "walk", "move"]:
			if not ap or not ap.has_animation(String(d[role])):
				clips_ok = false
				bad.append("%s:%s" % [id, role])
		for a in d.acts:
			if not ap.has_animation(String(a)):
				clips_ok = false
				bad.append("%s:%s" % [id, a])
		sc.free()
	check("ten different animal models", models.size() == 10, str(models.keys()))
	check("each model loads with idle, walk, run and three attack clips", clips_ok, str(bad))
	# --- distinct abilities
	var sigs := {}
	for id in PICKUP:
		var p: Dictionary = IM.pet(id)
		sigs["%s/%s/%s" % [IM.pet_stat(p, "range"), IM.pet_stat(p, "speed"), IM.pet_stat(p, "prefer")]] = true
	check("each pickup pet collects differently (range, speed, preference)", sigs.size() == 5, str(sigs.keys()))
	sigs = {}
	for id in ATTACK:
		var p: Dictionary = IM.pet(id)
		sigs["%s/%s/%s/%s/%s" % [IM.pet_stat(p, "mult"), IM.pet_stat(p, "cd"), IM.pet_stat(p, "crit"),
			p.get("status", {}).get("type", ""), IM.pet_stat(p, "finisher")]] = true
	check("each attack pet fights differently (damage, speed, crit, effect)", sigs.size() == 5, str(sigs.keys()))
	var st_ok := true
	for id in ATTACK:
		var st: Dictionary = IM.pet(id).get("status", {})
		if not st.is_empty() and not StatusEffects.INFO.has(st.type):
			st_ok = false
	check("bite effects are real status effects", st_ok)
	# --- pickup preference: gold first / items first
	var pig: Dictionary = IM.pet("pet_piglet")
	var cat: Dictionary = IM.pet("pet_kitten")
	var corgi: Dictionary = IM.pet("pet_corgi")
	check("the piglet takes far gold before a near item", PT.pick_score(pig, 10.0, true) < PT.pick_score(pig, 2.0, false))
	check("the kitten takes a far item before near gold", PT.pick_score(cat, 10.0, false) < PT.pick_score(cat, 2.0, true))
	check("the corgi takes the nearest", PT.pick_score(corgi, 2.0, false) < PT.pick_score(corgi, 10.0, true))
	check("search range differs: corgi reaches 17 m, ferret does not",
		PT.pick_score(corgi, 17.0, true) < INF and PT.pick_score(IM.pet("pet_ferret"), 17.0, true) == INF)
	check("the red panda searches widest (22 m)", PT.pick_score(IM.pet("pet_red_panda"), 21.0, false) < INF)
	# --- bite damage: share of the attack, finisher
	var ps := {"atk": 400, "hit": 999, "level": 20}
	var full := _fake_monster(1000, 1000)
	var low := _fake_monster(300, 1000)
	var avg := func(pd: Dictionary, m: Node3D, lv := 24) -> float:
		var s := 0.0
		for i in 400:
			var r: Dictionary = PT.bite_damage(pd, ps, m, lv, 24)
			s += r.amount
		return s / 400.0
	var tiger: float = avg.call(IM.pet("pet_tiger"), full, 24)
	var fox: float = avg.call(IM.pet("pet_fox"), full, 24)
	check("the tiger bites harder than the fox", tiger > fox * 1.6, "%.0f vs %.0f" % [tiger, fox])
	var wd_full: float = avg.call(IM.pet("pet_wild_dog"), full)
	var wd_low: float = avg.call(IM.pet("pet_wild_dog"), low)
	check("the wild dog bites harder below half health", wd_low > wd_full * 1.3, "%.0f vs %.0f" % [wd_low, wd_full])
	var crits := 0
	for i in 400:
		if PT.bite_damage(IM.pet("pet_lynx"), ps, full, 1, 24).crit:
			crits += 1
	check("the lynx lands about 30 % critical bites", crits > 80 and crits < 160, str(crits))
	# --- growth: level 1 up to the owner's level, bigger and stronger
	var PG = load("res://scripts/logic/pet_growth.gd")
	var g := {"level": 5}
	check("a new attack pet is level 1", PG.level(g, "pet_tiger") == 1 and PG.exp_of(g, "pet_tiger") == 0)
	check("pickup pets do not grow", not PG.grows("pet_corgi") and PG.grant(g, "pet_corgi", 999, 5) == 0)
	var ups: int = PG.grant(g, "pet_tiger", PG.exp_to_next(1) + 10, PG.max_level(5, 24))
	check("EXP levels it up", ups == 1 and PG.level(g, "pet_tiger") == 2 and PG.exp_of(g, "pet_tiger") == 10)
	PG.grant(g, "pet_tiger", 10000000, PG.max_level(5, 24))
	check("it cannot pass its owner's level", PG.level(g, "pet_tiger") == 5
		and PG.exp_of(g, "pet_tiger") == PG.exp_to_next(5) - 1, "(Lv %d)" % PG.level(g, "pet_tiger"))
	g.level = 6
	PG.grant(g, "pet_tiger", 1, PG.max_level(6, 24))
	check("when the owner levels up, the pet follows", PG.level(g, "pet_tiger") == 6)
	PG.grant(g, "pet_tiger", 1000000000, PG.max_level(60, 24))
	check("nor the game's last level", PG.level(g, "pet_tiger") == 24)
	check("it grows from a cub to full size", PG.size(1, 24) < 0.7 and PG.size(24, 24) > 1.2 and PG.size(12, 24) > PG.size(11, 24))
	check("it bites faster as it grows", PT.bite_cooldown(IM.pet("pet_tiger"), 24, 24) < PT.bite_cooldown(IM.pet("pet_tiger"), 1, 24))
	var t1: float = avg.call(IM.pet("pet_tiger"), full, 1)
	var t24: float = avg.call(IM.pet("pet_tiger"), full, 24)
	check("a grown pet bites much harder", t24 > t1 * 1.8, "%.0f vs %.0f" % [t24, t1])
	check("its effect gets likelier (percent)", PG.effect_chance(35.0, 24, 24) > PG.effect_chance(35.0, 1, 24)
		and PG.effect_chance(35.0, 24, 24) <= 100.0 and PG.effect_chance(35.0, 1, 24) > 1.0)
	check("the bag text says it grows", String(IM.bag_item("mall_pet_tiger").desc).contains("grows"))
	full.free()
	low.free()
	# --- buy, summon one of each kind, swap
	var c := {"gender": "male", "inv": [], "silk": 100000}
	for i in 32:
		c.inv.append(null)
	for id in ["pet_corgi", "pet_tiger", "pet_fox"]:
		var r: Dictionary = IM.buy(c, id)
		check("buy %s" % id, r.ok, r.msg)
	IM.toggle_pet(c, "pet_corgi")
	IM.toggle_pet(c, "pet_tiger")
	check("a pickup and an attack pet out together", IM.pet_out(c, "pickup") == "pet_corgi" and IM.pet_out(c, "attack") == "pet_tiger")
	IM.toggle_pet(c, "pet_fox")
	check("calling another attack pet sends the first away", IM.pet_out(c, "attack") == "pet_fox" and IM.pet_out(c, "pickup") == "pet_corgi")
	check("a pet not owned cannot be called", not IM.toggle_pet(c, "pet_lynx").ok)
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)
