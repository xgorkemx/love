class_name SkillBook
## A character's skill progression, kept in the character save record:
##   c.build      selected build id (SkillData.BUILDS)
##   c.sp         skill points (the real, saved balance)
##   c.sp_spent   points actually spent (refunded when the build changes)
##   c.mastery    mastery id -> mastery level (0..24)
##   c.skills     skill id -> skill level (1..10)
##   c.hotbar     {"page": 0..4, "pages": [5 pages of 12 entries]}
##   c.skill_cd   skill id -> unix time its cooldown ends
## Every rule (points, requirements, prerequisites, build compatibility) is
## checked here; the UI only calls these functions and shows their answers.
##
## Skill points are always real: every kill and level earns them (c.sp) and
## learning spends them, also in the development build's test mode (which
## only makes gold free). Tests may set free_skills for unlimited points
## (the saved c.sp is untouched then); every requirement still applies.

const TEST_SP := 999_999_999
const HOTBAR_SLOTS := 12
const HOTBAR_PAGES := 5         # switched with F1-F5 (or ` / ▲▼)

## Tests: free_skills = unlimited points while Economy.TEST_MODE is on;
## force_normal switches that off again.
static var free_skills := false
static var force_normal := false


static func test_mode() -> bool:
	return Economy.TEST_MODE and free_skills and not force_normal


# ------------------------------------------------------------------ points
static func eff_level(c: Dictionary) -> int:
	return clampi(int(c.get("level", 1)), 1, SkillData.CHAPTER_CAP)


static func sp(c: Dictionary) -> int:
	return TEST_SP if test_mode() else int(c.get("sp", 0))


static func earn_sp(c: Dictionary, n: int) -> void:
	c.sp = int(c.get("sp", 0)) + maxi(0, n)


static func _spend(c: Dictionary, n: int) -> String:
	if test_mode():
		return ""
	if int(c.get("sp", 0)) < n:
		return "Not enough skill points (need %d, have %d)." % [n, int(c.get("sp", 0))]
	c.sp = int(c.sp) - n
	c.sp_spent = int(c.get("sp_spent", 0)) + n
	return ""


## Points for reaching new levels (from `old_lv` + 1 up to `new_lv`).
static func on_level_up(c: Dictionary, old_lv: int, new_lv: int) -> int:
	var n := 0
	for l in range(old_lv + 1, mini(new_lv, SkillData.CHAPTER_CAP) + 1):
		n += SkillData.sp_for_level(l)
	earn_sp(c, n)
	return n


# ------------------------------------------------------------------ build
static func build_id(c: Dictionary) -> String:
	return String(c.get("build", ""))


static func build_allowed(c: Dictionary, b: String) -> String:
	var d := SkillData.build(b)
	if d.is_empty():
		return "Unknown build."
	if not String(c.get("archetype", "")) in d.classes:
		var names: Array = []
		for a in d.classes:
			names.append(Game.ARCHETYPES[a].name if Game.ARCHETYPES.has(a) else a)
		return "%s is for %s only." % [d.name, " and ".join(names)]
	return ""


## Choose a build. Changing it refunds every mastery and skill point spent.
static func set_build(c: Dictionary, b: String) -> Dictionary:
	var why := build_allowed(c, b)
	if why != "":
		return {"ok": false, "msg": why}
	if build_id(c) == b:
		return {"ok": false, "msg": "%s is already your build." % SkillData.build(b).name}
	var refunded := reset(c)
	c.build = b
	return {"ok": true, "msg": "Build changed to %s.%s" % [SkillData.build(b).name, (" %d skill points refunded." % refunded) if refunded > 0 else ""]}


## Forget every skill and mastery level; spent points come back.
static func reset(c: Dictionary) -> int:
	var back := int(c.get("sp_spent", 0))
	c.sp = int(c.get("sp", 0)) + back
	c.sp_spent = 0
	c.mastery = {}
	c.skills = {}
	_clean_hotbar(c)
	return back


# ------------------------------------------------------------------ masteries
static func mastery_level(c: Dictionary, m: String) -> int:
	return int(c.get("mastery", {}).get(m, 0))


static func total_mastery(c: Dictionary) -> int:
	var t := 0
	for m in c.get("mastery", {}):
		t += int(c.mastery[m])
	return t


static func mastery_cap_total(c: Dictionary) -> int:
	return eff_level(c) * SkillData.MASTERY_TOTAL_PER_LEVEL


## "" when build `c.build` may use mastery `m`, otherwise why not.
static func mastery_compatible(c: Dictionary, m: String) -> String:
	var b := SkillData.build(build_id(c))
	if b.is_empty():
		return "Choose a build first."
	if not m in b.masteries:
		return "%s cannot be learned by the %s build." % [SkillData.mastery(m).name, b.name]
	return ""


static func can_raise_mastery(c: Dictionary, m: String) -> String:
	var why := mastery_compatible(c, m)
	if why != "":
		return why
	var ml := mastery_level(c, m)
	if ml >= SkillData.CHAPTER_CAP:
		return "%s is at the chapter limit (%d)." % [SkillData.mastery(m).name, SkillData.CHAPTER_CAP]
	if ml >= eff_level(c):
		return "Mastery level cannot exceed your character level (%d)." % eff_level(c)
	if total_mastery(c) >= mastery_cap_total(c):
		return "Total mastery limit reached (%d = level × %d)." % [mastery_cap_total(c), SkillData.MASTERY_TOTAL_PER_LEVEL]
	if sp(c) < SkillData.mastery_cost(ml):
		return "Not enough skill points (need %d)." % SkillData.mastery_cost(ml)
	return ""


static func raise_mastery(c: Dictionary, m: String) -> Dictionary:
	var why := can_raise_mastery(c, m)
	if why != "":
		return {"ok": false, "msg": why}
	var ml := mastery_level(c, m)
	why = _spend(c, SkillData.mastery_cost(ml))
	if why != "":
		return {"ok": false, "msg": why}
	if not c.has("mastery") or not c.mastery is Dictionary:
		c.mastery = {}
	c.mastery[m] = ml + 1
	return {"ok": true, "msg": "%s mastery raised to level %d." % [SkillData.mastery(m).name, ml + 1]}


# ------------------------------------------------------------------ skills
static func skill_level(c: Dictionary, id: String) -> int:
	return int(c.get("skills", {}).get(id, 0))


static func knows(c: Dictionary, id: String) -> bool:
	return skill_level(c, id) > 0


## "" when the build can ever learn skill `id`, otherwise why not.
static func compatible(c: Dictionary, id: String) -> String:
	var s := SkillData.skill(id)
	if s.is_empty():
		return "Unknown skill."
	var why := mastery_compatible(c, s.m)
	if why != "":
		return "Incompatible with your build: " + why
	var b := SkillData.build(build_id(c))
	if id in b.exclude:
		return "Incompatible with your build: the %s build cannot learn %s." % [b.name, s.name]
	# a skill whose prerequisite the build cannot learn can never be reached
	for pre in s.pre:
		if compatible(c, pre) != "":
			return "Incompatible with your build: it needs %s, which the %s build cannot learn." % [SkillData.skill(pre).name, b.name]
	return ""


## Requirement lines for the next level of `id`: [[text, met], ...].
static func requirements(c: Dictionary, id: String) -> Array:
	var s := SkillData.skill(id)
	var nxt := skill_level(c, id) + 1
	if nxt > SkillData.MAX_SKILL_LEVEL:
		return []
	var out: Array = []
	var rl := SkillData.req_level(id, nxt)
	var rm := SkillData.req_mastery(id, nxt)
	out.append(["Character level %d" % rl, eff_level(c) >= rl])
	out.append(["%s mastery level %d" % [SkillData.mastery(s.m).name, rm], mastery_level(c, s.m) >= rm])
	for p in s.pre:
		out.append(["Learn %s" % SkillData.skill(p).name, knows(c, p)])
	out.append(["%d skill points" % SkillData.sp_cost(id, nxt), sp(c) >= SkillData.sp_cost(id, nxt)])
	return out


## "" when the next level of `id` can be learned now, otherwise the reason.
static func can_learn(c: Dictionary, id: String) -> String:
	var why := compatible(c, id)
	if why != "":
		return why
	var s := SkillData.skill(id)
	var nxt := skill_level(c, id) + 1
	if nxt > SkillData.MAX_SKILL_LEVEL:
		return "%s is already at its maximum level." % s.name
	var rl := SkillData.req_level(id, nxt)
	if eff_level(c) < rl:
		return "Requires character level %d." % rl
	var rm := SkillData.req_mastery(id, nxt)
	if mastery_level(c, s.m) < rm:
		return "Requires %s mastery level %d." % [SkillData.mastery(s.m).name, rm]
	for p in s.pre:
		if not knows(c, p):
			return "Learn %s first." % SkillData.skill(p).name
	if sp(c) < SkillData.sp_cost(id, nxt):
		return "Not enough skill points (need %d)." % SkillData.sp_cost(id, nxt)
	return ""


## Learn skill `id` (level 1) or upgrade it by one level.
static func learn(c: Dictionary, id: String) -> Dictionary:
	var why := can_learn(c, id)
	if why != "":
		return {"ok": false, "msg": why}
	var nxt := skill_level(c, id) + 1
	why = _spend(c, SkillData.sp_cost(id, nxt))
	if why != "":
		return {"ok": false, "msg": why}
	if not c.has("skills") or not c.skills is Dictionary:
		c.skills = {}
	c.skills[id] = nxt
	var s := SkillData.skill(id)
	if nxt == 1 and s.kind != "passive":
		auto_place(c, id)
	return {"ok": true, "msg": ("Learned %s." % s.name) if nxt == 1 else ("%s upgraded to level %d." % [s.name, nxt])}


## locked | available | learned | maxed | incompatible
static func state(c: Dictionary, id: String) -> String:
	if compatible(c, id) != "":
		return "incompatible"
	var lv := skill_level(c, id)
	if lv >= SkillData.MAX_SKILL_LEVEL:
		return "maxed"
	if lv > 0:
		return "learned"
	var why := can_learn(c, id)
	return "available" if why == "" or why.begins_with("Not enough skill points") else "locked"


## Why skill `id` cannot be used right now ("" = it can), apart from MP,
## cooldown and target (the player checks those).
static func usable(c: Dictionary, id: String) -> String:
	var s := SkillData.skill(id)
	if s.is_empty():
		return "Unknown skill."
	if not knows(c, id):
		return "You have not learned %s." % s.name
	var why := compatible(c, id)
	if why != "":
		return why
	if s.kind == "passive":
		return "%s is a passive skill." % s.name
	var m := SkillData.mastery(s.m)
	if m.get("kind", "") == "weapon" and s.get("act", "") != "infuse":
		if not c.get("equip", {}).has("weapon"):
			return "%s needs a weapon in hand." % s.name
		var bow: bool = String(c.get("archetype", "")) == "archer"
		if m.weapon == "bow" and not bow:
			return "%s needs a bow." % s.name
		if m.weapon == "melee" and bow:
			return "%s needs a sword or blade." % s.name
	return ""


## Character modifiers from learned passives, summed (percent / metres).
static func passive_mods(c: Dictionary) -> Dictionary:
	var out := {}
	for id in c.get("skills", {}):
		var s := SkillData.skill(id)
		if s.is_empty() or s.kind != "passive" or compatible(c, id) != "":
			continue
		var lv := skill_level(c, id)
		for k in s.get("mods", []):
			out[k] = out.get(k, 0) + SkillData.value(id, k, lv)
	return out


# ------------------------------------------------------------------ hotbar
static func hotbar(c: Dictionary) -> Dictionary:
	if not c.get("hotbar") is Dictionary or not c.hotbar.get("pages") is Array or c.hotbar.pages.is_empty():
		c.hotbar = default_hotbar()
	var pages: Array = c.hotbar.pages
	if pages.size() != HOTBAR_PAGES:
		# a bar saved with another page count (two pages before F1-F5):
		# keep its pages, add empty ones (or drop the extra ones)
		while pages.size() < HOTBAR_PAGES:
			pages.append(_empty_page())
		pages.resize(HOTBAR_PAGES)
		c.hotbar.page = clampi(int(c.hotbar.get("page", 0)), 0, HOTBAR_PAGES - 1)
	return c.hotbar


static func _empty_page() -> Array:
	var p: Array = []
	for i in HOTBAR_SLOTS:
		p.append(null)
	return p


static func default_hotbar() -> Dictionary:
	var pages: Array = []
	for pg in HOTBAR_PAGES:
		pages.append(_empty_page())
	pages[0][4] = {"t": "attack"}
	pages[0][10] = {"t": "item", "key": "hpPotion"}
	pages[0][11] = {"t": "item", "key": "mpPotion"}
	return {"page": 0, "pages": pages}


static func slot(c: Dictionary, page: int, i: int):
	var h := hotbar(c)
	return h.pages[page][i]


static func set_slot(c: Dictionary, page: int, i: int, e) -> void:
	var h := hotbar(c)
	if page < 0 or page >= HOTBAR_PAGES or i < 0 or i >= HOTBAR_SLOTS:
		return
	if e is Dictionary and e.get("t", "") == "skill":
		var s := SkillData.skill(String(e.get("id", "")))
		if s.is_empty() or s.kind == "passive" or not knows(c, e.id):
			return
	h.pages[page][i] = e


## Put a newly learned skill in the first free slot of page 1 (if any).
static func auto_place(c: Dictionary, id: String) -> void:
	var h := hotbar(c)
	for pg in h.pages:
		for e in pg:
			if e is Dictionary and e.get("id", "") == id:
				return
	for pg in HOTBAR_PAGES:
		for i in [0, 1, 2, 3, 5, 6, 7, 8, 9]:
			if h.pages[pg][i] == null:
				h.pages[pg][i] = {"t": "skill", "id": id}
				return


static func _clean_hotbar(c: Dictionary) -> void:
	var h := hotbar(c)
	for pg in h.pages:
		for i in pg.size():
			var e = pg[i]
			if e == null:
				continue
			if not e is Dictionary:
				pg[i] = null
			elif e.get("t", "") == "skill" and (not SkillData.exists(String(e.get("id", ""))) or not knows(c, e.id) or SkillData.skill(e.id).kind == "passive"):
				pg[i] = null
			elif e.get("t", "") == "item" and Items.item(String(e.get("key", ""))).is_empty():
				pg[i] = null
			elif not e.get("t", "") in ["skill", "item", "attack"]:
				pg[i] = null
	h.page = clampi(int(h.get("page", 0)), 0, HOTBAR_PAGES - 1)


# ------------------------------------------------------------------ load / validate
## Set up or repair the skill fields of a loaded character. Characters made
## before the skill system get the points their level has earned.
static func ensure(c: Dictionary) -> void:
	if not c.has("sp"):
		c.sp = SkillData.sp_earned_by_level(int(c.get("level", 1)))
		c.sp_spent = 0
	c.sp = maxi(0, int(c.sp))
	c.sp_spent = maxi(0, int(c.get("sp_spent", 0)))
	if build_allowed(c, build_id(c)) != "":
		c.build = SkillData.DEFAULT_BUILD.get(String(c.get("archetype", "")), "shadow_reaper")
	if not c.get("mastery") is Dictionary:
		c.mastery = {}
	if not c.get("skills") is Dictionary:
		c.skills = {}
	if not c.get("skill_cd") is Dictionary:
		c.skill_cd = {}
	# masteries: known, allowed, within level and the total limit
	var lv := eff_level(c)
	for m in c.mastery.keys():
		if not SkillData.MASTERIES.has(m) or mastery_compatible(c, m) != "":
			c.mastery.erase(m)
		else:
			c.mastery[m] = clampi(int(c.mastery[m]), 0, lv)
	while total_mastery(c) > mastery_cap_total(c):
		var top := ""
		for m in c.mastery:
			if top == "" or int(c.mastery[m]) > int(c.mastery[top]):
				top = m
		c.mastery[top] = int(c.mastery[top]) - 1
	# skills: known, compatible, levels the requirements allow, prerequisites
	var changed := true
	while changed:
		changed = false
		for id in c.skills.keys():
			var s := SkillData.skill(id)
			if s.is_empty() or compatible(c, id) != "":
				c.skills.erase(id)
				changed = true
				continue
			var l := clampi(int(c.skills[id]), 0, SkillData.MAX_SKILL_LEVEL)
			while l > 0 and (SkillData.req_level(id, l) > lv or SkillData.req_mastery(id, l) > mastery_level(c, s.m)):
				l -= 1
			var pre_ok := true
			for p in s.pre:
				if not knows(c, p):
					pre_ok = false
			if l <= 0 or not pre_ok:
				c.skills.erase(id)
				changed = true
			else:
				c.skills[id] = l          # always an int (JSON loads numbers as floats)
	for id in c.skill_cd.keys():
		if not knows(c, id):
			c.skill_cd.erase(id)
	hotbar(c)
	_clean_hotbar(c)
