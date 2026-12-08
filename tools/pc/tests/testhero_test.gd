extends SceneTree
## The test character (TestHero) and the one-time roster replacement.
## Uses a realm id of its own ("zz_testhero"), so no real save is touched;
## its files are removed at the end.
##   godot --headless --path pc -s ../tools/pc/tests/testhero_test.gd
var fails := 0
var passes := 0
const REALM := {"id": "zz_testhero", "name": "Test realm"}


func _initialize() -> void:
	_go.call_deferred()


func check(what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  %s %s" % ["PASS" if ok else "FAIL", what, info])


func _go() -> void:
	var G = root.get_node("Game")
	var TH = load("res://scripts/logic/test_hero.gd")
	var IT = load("res://scripts/logic/items.gd")
	var AL = load("res://scripts/logic/alchemy.gd")
	var SB = load("res://scripts/skills/skill_book.gd")
	var SD = load("res://scripts/skills/skill_data.gd")
	for arch in ["eastern", "western", "archer"]:
		var c: Dictionary = TH.make(arch)
		check("%s: level is the chapter cap" % arch, int(c.level) == G.level_cap(), str(c.level))
		check("%s: gold and skill points at the maximum" % arch, int(c.gold) == TH.MAX_GOLD and int(c.sp) == TH.MAX_SP)
		# gear
		var missing: Array = []
		var low: Array = []
		var not_capped: Array = []
		for slot in IT.EQUIP_SLOTS:
			if not c.equip.has(slot):
				if TH.best_piece(c, slot) != "":
					missing.append(slot)
				continue
			if IT.can_equip(c, String(c.equip[slot]), slot) != "":
				missing.append(slot + " (cannot wear)")
			if AL.category(IT.item(String(c.equip[slot]))) == "":
				continue
			if IT.plus_of(c, slot) != AL.max_plus():
				low.append(slot)
			for o in IT.opts_of(c, slot):
				if int(IT.opts_of(c, slot)[o]) != AL.opt_cap(String(o)):
					not_capped.append("%s.%s" % [slot, o])
		check("%s: every slot that has a piece for the class is filled" % arch, missing.is_empty(), "missing %s, worn %s" % [missing, c.equip.keys()])
		check("%s: every piece at +%d" % [arch, AL.max_plus()], low.is_empty(), str(low))
		check("%s: every alchemy option at its cap" % arch, not_capped.is_empty() and IT.opts_of(c, "weapon").has("el_fire"), str(not_capped))
		# bag
		var short: Array = []
		for k in G.data.items.ITEMS:
			if String(G.data.items.ITEMS[k].get("kind", "")) == "alchemy" and IT.count(c, k) < IT.max_stack(k) * TH.MATERIAL_STACKS:
				short.append(k)
		check("%s: full stacks of every alchemy material" % arch, short.is_empty(), str(short))
		check("%s: potions and room left in the bag" % arch, IT.count(c, "hpPotion") > 0 and IT.free_slots(c) >= 20, "%d free" % IT.free_slots(c))
		# skills
		var b: Dictionary = SD.build(SB.build_id(c))
		check("%s: mastery total uses the whole limit" % arch, SB.total_mastery(c) == SB.mastery_cap_total(c), "%d / %d" % [SB.total_mastery(c), SB.mastery_cap_total(c)])
		var open: Array = []
		for id in SD.SKILLS:
			var s: Dictionary = SD.SKILLS[id]
			if SB.mastery_level(c, s.m) >= SD.CHAPTER_CAP and SB.state(c, id) != "maxed" and SB.state(c, id) != "incompatible":
				open.append(id)
		check("%s: every skill of a full mastery is at its highest level" % arch, open.is_empty(), str(open))
		var known: int = c.skills.size()
		var snap := var_to_str(c)
		IT.ensure(c)
		SB.ensure(c)
		check("%s: the save rules keep everything (%d skills, build %s)" % [arch, known, b.name], var_to_str(c) == snap)
	# ------------------------------------------------------------ roster
	G.account = "demo"
	G.server = REALM
	var path: String = G._save_path()
	var marker: String = path.get_basename() + ".roster"
	var old := [{"id": "c_old", "name": "Oldhand", "archetype": "western", "gender": "male", "level": 7, "gold": 55, "inv": []}]
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(old))
	f = null
	var before := _backups()
	G.load_characters()
	check("the roster is the test character alone", G.characters.size() == 1 and G.characters[0].name == TH.NAME, str(G.characters.map(func(x): return x.name)))
	var added: Array = _backups().filter(func(n): return not n in before)
	var kept := false
	for n in added:
		var d = JSON.parse_string(FileAccess.get_file_as_string(TH.BACKUP_DIR + n))
		kept = kept or (d is Array and d.size() == 1 and d[0].name == "Oldhand")
	check("the old characters are kept in the backup folder", kept, str(added))
	# the player may make more characters: they stay
	G.create_character({"archetype": "archer", "gender": "female", "hair": 0, "hairColor": 0, "skin": 0, "outfit": 0, "hat": false}, "Newbow")
	G.load_characters()
	check("replaced only once: later characters stay", G.characters.size() == 2, str(G.characters.map(func(x): return x.name)))
	# a test account (not a login account) is never replaced
	G.account = "zz_notalogin"
	G.load_characters()
	check("accounts that are not login accounts are left alone", G.characters.is_empty())
	# clean up
	for n in added:
		DirAccess.remove_absolute(TH.BACKUP_DIR + n)
	DirAccess.remove_absolute(path)
	DirAccess.remove_absolute(marker)
	G.account = ""
	G.server = {}
	G.characters = []
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)


func _backups() -> Array:
	var TH = load("res://scripts/logic/test_hero.gd")
	if not DirAccess.dir_exists_absolute(TH.BACKUP_DIR):
		return []
	return Array(DirAccess.get_files_at(TH.BACKUP_DIR)).filter(func(n): return n.begins_with("demo_zz_testhero"))
