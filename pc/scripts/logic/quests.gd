class_name Quests
## Quests of Dunhuang Gate: given and taken back by the city's NPCs (the npc
## ids are the roles of world.gd NPC_LOOKS), with kill / collect / talk
## objectives and exp / gold / item rewards.
##
## Saved per character in c.quests = {id: {"state": "active" | "done",
## "kills": [n per objective]}}. Collect objectives count the bag live (and
## take the items at hand-in); talk objectives are met by talking to the NPC.

const NPC_NAMES := {
	"guard": "Gate Guard", "governor": "Governor Shen Yao", "merchant": "Merchant Bai Lin",
	"blacksmith": "Smith Hadrik", "armorer": "Armorer Gao Jin", "weaponsmith": "Weaponsmith Tie Shan",
	"jeweller": "Jeweller Lan Yue",
}

## The quests. "next" chains: a quest needs every quest in "requires" done.
## classItem "weapon_2" gives the player's own class weapon of tier 2.
const DATA := {
	"q_welcome": {"title": "A Word at the Gate", "giver": "guard", "turn_in": "governor", "level": 1,
		"text": "Welcome to Dunhuang Gate, traveller. The Governor wants to see every new face that passes the walls. Go up the avenue to the hall and speak with Governor Shen Yao.",
		"done": "So the guards sent you. Good. This city lives on caravans, and caravans need people like you.",
		"objectives": [{"type": "talk", "npc": "governor", "count": 1, "label": "Speak with Governor Shen Yao"}],
		"reward": {"exp": 60, "gold": 20, "items": [["hpPotion", 3], ["mpPotion", 3]]}},
	"q_meadow": {"title": "Boars on the Caravan Road", "giver": "governor", "level": 1, "requires": ["q_welcome"],
		"text": "Steppe boars have been charging the mules on the road east of the city. Thin them out in the Jade Meadows past the East Gate.",
		"done": "The drivers already say the road is calmer. Take this, you earned it.",
		"objectives": [{"type": "kill", "monster": "boar", "count": 6}],
		"reward": {"exp": 260, "gold": 60, "items": [["ring_1", 1], ["hpPotion", 3]]}},
	"q_foxtails": {"title": "Tails for the Market", "giver": "merchant", "level": 2,
		"text": "Fox tails sell well to the northern traders: trim for their hats. Bring me five from the Jade Meadows and I will make it worth your while.",
		"done": "Lovely, thick ones! Here, potions from my own shelf.",
		"objectives": [{"type": "collect", "item": "foxTail", "count": 5}],
		"reward": {"exp": 320, "gold": 90, "items": [["hpPotion", 5], ["mpPotion", 5]]}},
	"q_pelts": {"title": "Leather for the Forge", "giver": "blacksmith", "level": 3, "requires": ["q_meadow"],
		"text": "My grip wraps need jackal leather, and the tanners are out. The Dune Fringe beyond the West Gate is full of jackals. Six pelts.",
		"done": "Good hides. A smith pays his debts: take this.",
		"objectives": [{"type": "collect", "item": "jackalPelt", "count": 6}],
		"reward": {"exp": 520, "gold": 150, "items": [["hpPotion", 5]]}},
	"q_crawlers": {"title": "Sand in the Wells", "giver": "guard", "level": 4,
		"text": "Sand crawlers are nesting in the western wells. Kill eight of them before they foul the water for the whole city.",
		"done": "The well keepers will sleep tonight. Thank you.",
		"objectives": [{"type": "kill", "monster": "crawler", "count": 8}],
		"reward": {"exp": 700, "gold": 180, "items": [["mpPotion", 5]]}},
	"q_bandits": {"title": "The Ravine Gang", "giver": "governor", "level": 7, "requires": ["q_meadow"],
		"text": "A bandit gang holds the ravine south of the city and robs every caravan that takes the trail. Break them: six bandits and four of their archers.",
		"done": "The trail is open again. The city treasury thanks you, and so do I.",
		"objectives": [{"type": "kill", "monster": "bandit", "count": 6}, {"type": "kill", "monster": "banditArcher", "count": 4}],
		"reward": {"exp": 2600, "gold": 240, "classItem": "weapon_2"}},
	"q_insignia": {"title": "Proof of the Deed", "giver": "weaponsmith", "level": 8, "requires": ["q_bandits"],
		"text": "Bandits wear brass insignia. Melted down they make fine guards for a hilt. Bring me five and I will pay in coin.",
		"done": "Fine brass. Here is your coin, as promised.",
		"objectives": [{"type": "collect", "item": "banditInsignia", "count": 5}],
		"reward": {"exp": 1800, "gold": 420}},
	"q_wolves": {"title": "Wolves of the Pines", "giver": "armorer", "level": 10,
		"text": "Grey wolves came down from the Whispering Pines and killed two of the herders. Hunt eight of them, north of the caravan road.",
		"done": "The herders can graze again. Take this armour, it will serve you better than coin.",
		"objectives": [{"type": "kill", "monster": "wolf", "count": 8}],
		"reward": {"exp": 7000, "gold": 380, "classItem": "chest_2"}},
	"q_oldtusk": {"title": "The Old Tusk", "giver": "blacksmith", "level": 10, "requires": ["q_pelts"],
		"text": "There is a boar in the Whispering Pines older than this city, they say. Its ivory would make a hilt fit for a general. Bring it to me.",
		"done": "By the forge... it is real. Take this jade, it is all I can spare.",
		"objectives": [{"type": "collect", "item": "oldTusk", "count": 1}],
		"reward": {"exp": 4200, "gold": 600, "items": [["jadeShard", 2]]}},
	"q_scorpions": {"title": "Stingers of the Dunes", "giver": "merchant", "level": 12,
		"text": "The apothecaries pay well for scorpion venom. Kill eight giant scorpions in the Singing Dunes and bring me four stingers.",
		"done": "Careful with those, they still drip. Here is your share.",
		"objectives": [{"type": "kill", "monster": "scorpion", "count": 8}, {"type": "collect", "item": "stinger", "count": 4}],
		"reward": {"exp": 9000, "gold": 700, "items": [["hpPotion", 10]]}},
	"q_ash": {"title": "Ash in the Wind", "giver": "governor", "level": 16, "requires": ["q_bandits"],
		"text": "A cult has taken the Ashen Wood north of the city, and its wolves hunt with them. Eight cultists and six shadow wolves: show them the city is not afraid.",
		"done": "The smoke over the wood is thinner already. Well done.",
		"objectives": [{"type": "kill", "monster": "cultist", "count": 8}, {"type": "kill", "monster": "shadowWolf", "count": 6}],
		"reward": {"exp": 16000, "gold": 900, "items": [["hpPotion", 10], ["mpPotion", 10]]}},
	"q_matriarch": {"title": "The Ashen Matriarch", "giver": "governor", "level": 20, "requires": ["q_ash"],
		"text": "The cult serves something in the deepest part of the Ashen Wood: the Ashen Matriarch. End it, and the wood is free.",
		"done": "Then it is over. Dunhuang Gate will remember your name.",
		"objectives": [{"type": "kill", "monster": "matriarch", "count": 1}],
		"reward": {"exp": 30000, "gold": 2000, "classItem": "weapon_3", "items": [["jadeShard", 3]]}},
}

const MAX_ACTIVE := 10


static func ensure(c: Dictionary) -> void:
	if not c.get("quests") is Dictionary:
		c.quests = {}


static func data(id: String) -> Dictionary:
	return DATA.get(id, {})


static func state(c: Dictionary, id: String) -> String:
	ensure(c)
	return String(c.quests.get(id, {}).get("state", ""))


static func active_ids(c: Dictionary) -> Array:
	ensure(c)
	var out: Array = []
	for id in DATA:
		if state(c, id) == "active":
			out.append(id)
	return out


static func turn_in_npc(id: String) -> String:
	var q := data(id)
	return String(q.get("turn_in", q.get("giver", "")))


## Why `c` cannot take quest `id` ("" when it can).
static func can_accept(c: Dictionary, id: String) -> String:
	var q := data(id)
	if q.is_empty():
		return "Unknown quest."
	if state(c, id) != "":
		return "Already taken." if state(c, id) == "active" else "Already done."
	if int(c.get("level", 1)) < int(q.get("level", 1)):
		return "Requires level %d." % int(q.level)
	for r in q.get("requires", []):
		if state(c, r) != "done":
			return "Finish \"%s\" first." % String(data(r).get("title", r))
	if active_ids(c).size() >= MAX_ACTIVE:
		return "Your quest log is full (%d)." % MAX_ACTIVE
	return ""


static func accept(c: Dictionary, id: String) -> String:
	var why := can_accept(c, id)
	if why != "":
		return why
	var kills: Array = []
	for o in data(id).objectives:
		kills.append(0)
	c.quests[id] = {"state": "active", "kills": kills}
	return ""


static func abandon(c: Dictionary, id: String) -> void:
	if state(c, id) == "active":
		c.quests.erase(id)


## Progress of objective `i` (collect objectives count the bag).
static func progress(c: Dictionary, id: String, i: int) -> int:
	var o: Dictionary = data(id).objectives[i]
	var n := 0
	if o.type == "collect":
		n = Items.count(c, String(o.item))
	else:
		var k: Array = c.quests.get(id, {}).get("kills", [])
		n = int(k[i]) if i < k.size() else 0
	return mini(n, int(o.count))


static func objective_label(id: String, i: int) -> String:
	var o: Dictionary = data(id).objectives[i]
	if o.has("label"):
		return String(o.label)
	if o.type == "kill":
		var m: Dictionary = Game.data.monsters.get(String(o.monster), {})
		return "Defeat %s" % String(m.get("name", o.monster))
	return "Collect %s" % String(Items.item(String(o.item)).get("name", o.item))


static func is_complete(c: Dictionary, id: String) -> bool:
	if state(c, id) != "active":
		return false
	var objs: Array = data(id).objectives
	for i in objs.size():
		if progress(c, id, i) < int(objs[i].count):
			return false
	return true


## A monster died to the player: counts for every active kill objective.
## Returns the ids whose progress changed.
static func on_kill(c: Dictionary, monster_key: String) -> Array:
	var out: Array = []
	for id in active_ids(c):
		var objs: Array = data(id).objectives
		for i in objs.size():
			var o: Dictionary = objs[i]
			if o.type == "kill" and o.monster == monster_key:
				var k: Array = c.quests[id].kills
				if int(k[i]) < int(o.count):
					k[i] = int(k[i]) + 1
					out.append(id)
	return out


## Talking to `npc` meets the talk objectives aimed at it. Returns the ids.
static func on_talk(c: Dictionary, npc: String) -> Array:
	var out: Array = []
	for id in active_ids(c):
		var objs: Array = data(id).objectives
		for i in objs.size():
			var o: Dictionary = objs[i]
			if o.type == "talk" and o.npc == npc:
				var k: Array = c.quests[id].kills
				if int(k[i]) < int(o.count):
					k[i] = int(o.count)
					out.append(id)
	return out


## The reward items of `id` for character `c`: [[key, n], ...].
static func reward_items(c: Dictionary, id: String) -> Array:
	var r: Dictionary = data(id).get("reward", {})
	var out: Array = []
	if r.has("classItem"):
		var k := "%s_%s" % [c.archetype, r.classItem]
		if not Items.item(k).is_empty():
			out.append([k, 1])
	for e in r.get("items", []):
		if not Items.item(String(e[0])).is_empty():
			out.append([String(e[0]), int(e[1])])
	return out


## Hand quest `id` in: takes the collected items, gives the rewards.
## Returns {"error": ""} or {"error": "", "exp": n, "gold": n, "items": [...], "levels": n}.
static func turn_in(c: Dictionary, id: String) -> Dictionary:
	if not is_complete(c, id):
		return {"error": "The quest is not finished yet."}
	var items := reward_items(c, id)
	# room for the rewards (collected items leave the bag first)
	var need := 0
	for e in items:
		if Items.count(c, e[0]) == 0 or Items.max_stack(e[0]) == 1:
			need += 1
	var freed := 0
	for o in data(id).objectives:
		if o.type == "collect":
			freed += 1 if Items.count(c, String(o.item)) <= int(o.count) else 0
	if Items.free_slots(c) + freed < need:
		return {"error": "Make room in your bag for the reward (%d slots)." % need}
	for o in data(id).objectives:
		if o.type == "collect":
			_take(c, String(o.item), int(o.count))
	var r: Dictionary = data(id).get("reward", {})
	var gold := int(r.get("gold", 0))
	Economy.earn(c, gold)
	for e in items:
		Items.add(c, e[0], e[1])
	var levels := Game.grant_exp(c, int(r.get("exp", 0)))
	c.quests[id] = {"state": "done"}
	return {"error": "", "exp": int(r.get("exp", 0)), "gold": gold, "items": items, "levels": levels}


static func _take(c: Dictionary, k: String, n: int) -> void:
	for i in c.inv.size():
		if n <= 0:
			return
		var e = c.inv[i]
		if e != null and e.key == k:
			var t := mini(n, int(e.n))
			e.n = int(e.n) - t
			n -= t
			if e.n <= 0:
				c.inv[i] = null


## What NPC `npc` has for `c`: {"offer": [ids it can give now], "turn_in":
## [ids ready to hand in to it], "active": [ids of its still running quests],
## "later": [ids it will give at a higher level]}.
static func for_npc(c: Dictionary, npc: String) -> Dictionary:
	var out := {"offer": [], "turn_in": [], "active": [], "later": []}
	for id in DATA:
		var q: Dictionary = DATA[id]
		var st := state(c, id)
		if st == "active" and turn_in_npc(id) == npc:
			if is_complete(c, id):
				out.turn_in.append(id)
			else:
				out.active.append(id)
		elif st == "" and q.giver == npc:
			var why := can_accept(c, id)
			if why == "":
				out.offer.append(id)
			elif why.begins_with("Requires level"):
				var ok := true
				for r in q.get("requires", []):
					ok = ok and state(c, r) == "done"
				if ok:
					out.later.append(id)
	return out


## The marker over an NPC's head: "?" a quest to hand in, "!" a quest to take,
## "" nothing.
static func marker(c: Dictionary, npc: String) -> String:
	var f := for_npc(c, npc)
	if not f.turn_in.is_empty():
		return "?"
	if not f.offer.is_empty():
		return "!"
	return ""
