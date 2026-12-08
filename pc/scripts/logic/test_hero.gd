class_name TestHero
## The development build's test character: the highest level of this chapter,
## the best gear the class can wear at +10 with every alchemy option at its
## cap, full stacks of every alchemy material, all skill points and every
## skill the build allows at its highest level.
##
## Everything goes through the normal rules (Items, Alchemy caps, SkillBook,
## CharacterStats), so the character is one a player could reach; nothing
## here bypasses a check in play.
##
## The local accounts' rosters are replaced by this one character once
## (ROSTER_VERSION). The characters that were there are not deleted: they are
## moved to user://accounts/backup/ and can be put back by copying the file.

const NAME := "Tester"
const ROSTER_VERSION := 1
const BACKUP_DIR := "user://accounts/backup/"
const MAX_SP := 999_999_999
const MAX_GOLD := 999_999_999
const MATERIAL_STACKS := 2          # full stacks of each alchemy material
const POTION_STACKS := 2


## A new maxed character of class `arch` ("eastern", "western", "archer").
static func make(arch := "eastern", char_name := NAME) -> Dictionary:
	var app := {"archetype": arch, "gender": "female" if arch == "archer" else "male",
		"hair": 0, "hairColor": 0, "skin": 0, "outfit": 0, "hat": false}
	var c := Game.new_character(app, char_name)
	var lv := Game.level_cap()
	c.level = lv
	c.exp = 0
	c.gold = MAX_GOLD
	c.location = "Dunhuang Gate"
	SkillBook.ensure(c)              # the class's default build (armour line)
	CharacterStats.ensure(c)
	CharacterStats.set_mode(c, "build")
	CharacterStats.auto_distribute(c)
	_gear(c)
	_bag(c)
	_skills(c)
	c.sp = MAX_SP
	c.hp = -1
	c.mp = -1
	Items.ensure(c)
	SkillBook.ensure(c)
	CharacterStats.ensure(c)
	return c


# ------------------------------------------------------------------ gear
## The armour line that suits each build (the armour shop's three lines):
## heavy armour for the blade fighter, robes for the spell sword, leather
## for the archer.
const ARMOUR_LINE := {"shadow_reaper": "shop_armor_", "arcane_destroyer": "shop_garment_", "phantom_ranger": "shop_protector_"}


## The strongest piece of each equipment slot the class may wear at this
## level; for armour, from the line that suits the build when it has one.
static func best_piece(c: Dictionary, slot: String) -> String:
	var best := ""
	var best_p := -1.0
	var items: Dictionary = Game.data.items.ITEMS
	var line := String(ARMOUR_LINE.get(SkillBook.build_id(c), ""))
	for k in items:
		if Items.can_equip(c, String(k), slot) != "":
			continue
		var it: Dictionary = items[k]
		var p := Items._power(it) + float(it.get("level", 1)) * 0.01   # ties: the newer piece
		if line != "" and String(k).begins_with(line):
			p += 10000.0
		if p > best_p:
			best_p = p
			best = String(k)
	return best


## Every alchemy option a piece of category `cat` can carry, at its cap.
## A piece holds one element: weapons get `element` damage, the other
## pieces a resistance (spread over the elements).
static func max_opts(cat: String, element: String) -> Dictionary:
	var cfg := Alchemy.cfg()
	var out := {}
	for k in cfg.get("magic_stones", {}):
		var ms: Dictionary = cfg.magic_stones[k]
		if cat in ms.get("fits", []):
			out[String(ms.opt)] = int(ms.cap)
	for k in cfg.get("attribute_stones", {}):
		var at: Dictionary = cfg.attribute_stones[k]
		if String(at.get("element", "")) == element:
			var side: Dictionary = at["weapon" if cat == "weapon" else "armor"]
			out[String(side.opt)] = int(side.cap)
	return out


static func _gear(c: Dictionary) -> void:
	c.equip = {}
	c.equip_plus = {}
	c.equip_opts = {}
	var plus := Alchemy.max_plus()
	var el_i := 0
	for slot in Items.EQUIP_SLOTS:
		var k := best_piece(c, slot)
		if k == "":
			continue
		c.equip[slot] = k
		var cat := Alchemy.category(Items.item(k))
		if cat == "":
			continue
		Items.set_plus(c, slot, plus)
		var el := "fire"
		if cat != "weapon":
			el = Alchemy.ELEMENTS[el_i % Alchemy.ELEMENTS.size()]
			el_i += 1
		Items._set_opts(c, slot, max_opts(cat, el))


# ------------------------------------------------------------------ bag
static func _bag(c: Dictionary) -> void:
	c.inv = []
	Items.ensure(c)
	for k in Game.data.items.ITEMS:
		if String(Game.data.items.ITEMS[k].get("kind", "")) == "alchemy":
			Items.add(c, String(k), Items.max_stack(String(k)) * MATERIAL_STACKS)
	for k in ["hpPotion", "mpPotion"]:
		Items.add(c, k, Items.max_stack(k) * POTION_STACKS)
	# a clean (+0) copy of the weapon and the chest piece to try alchemy on
	for slot in ["weapon", "chest"]:
		if c.equip.has(slot):
			Items.add(c, String(c.equip[slot]), 1)


# ------------------------------------------------------------------ skills
## Masteries: the build's masteries in order, each to the chapter cap, until
## the total limit (level × 3) is used; then every skill they open, to its
## highest level, through the normal SkillBook rules.
static func _skills(c: Dictionary) -> void:
	SkillBook.ensure(c)
	c.mastery = {}
	c.skills = {}
	c.sp = MAX_SP
	c.sp_spent = 0
	var b := SkillData.build(SkillBook.build_id(c))
	for m in b.masteries:
		while SkillBook.can_raise_mastery(c, m) == "":
			SkillBook.raise_mastery(c, m)
	var grew := true
	while grew:
		grew = false
		for id in SkillData.SKILLS:
			if SkillBook.can_learn(c, id) == "":
				SkillBook.learn(c, id)
				grew = true


# ------------------------------------------------------------------ roster
static func _marker(path: String) -> String:
	return path.get_basename() + ".roster"


## Called when a local account's roster is loaded. The first time (per
## account and realm) the characters are moved to the backup folder and the
## roster becomes the test character alone. Returns true if it replaced it.
static func replace_roster(save_path: String, account: String) -> bool:
	if FileAccess.file_exists(_marker(save_path)):
		var f := FileAccess.open(_marker(save_path), FileAccess.READ)
		if f and int(f.get_as_text().strip_edges()) >= ROSTER_VERSION:
			return false
	if FileAccess.file_exists(save_path):
		DirAccess.make_dir_recursive_absolute(BACKUP_DIR)
		var stamp := Time.get_datetime_string_from_system().replace(":", "-")
		var to := BACKUP_DIR + "%s_%s.json" % [save_path.get_file().get_basename(), stamp]
		if DirAccess.copy_absolute(save_path, to) != OK:
			push_warning("TestHero: could not back up %s; the roster is left as it is." % save_path)
			return false
	Game.characters = [make("eastern")]
	Game.save_characters()
	var m := FileAccess.open(_marker(save_path), FileAccess.WRITE)
	m.store_string(str(ROSTER_VERSION))
	print("Test roster: %s now has the test character only (old characters backed up)." % account)
	return true
