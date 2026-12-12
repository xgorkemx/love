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
	# Constantinople
	"janissary": "Janissary", "c_weaponsmith": "Swordsmith Orhan", "c_armorer": "Armorer Kemal", "c_jeweller": "Jeweller Leyla",
	"c_apothecary": "Herbalist Nilufer", "c_blacksmith": "Smith Ferhat",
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

	# ---- Constantinople: the north field (Lv 30-40), the south field (Lv 40-49), the east field (Lv 50-58)
	"q_c_walls": {"title": "The Walls of the City", "giver": "janissary", "turn_in": "c_weaponsmith", "level": 28,
		"text": "A stranger from the east road. The city has three fields beyond its walls and none of them is safe: marauders to the north, the dead to the south, and to the east things no blade likes. Swordsmith Orhan arms those who go out. See him first.",
		"done": "The janissaries sent you? Then you mean to go out of the gates. Good steel first, then.",
		"objectives": [{"type": "talk", "npc": "c_weaponsmith", "count": 1, "label": "Speak with Swordsmith Orhan"}],
		"reward": {"exp": 12000, "gold": 800, "items": [["hpPotion", 10], ["mpPotion", 10]]}},
	"q_c_marauders": {"title": "Marauders at the North Gate", "giver": "janissary", "level": 30, "requires": ["q_c_walls"],
		"text": "Canyon marauders camp in sight of the north gate and their bowmen shoot at the watch. Ten marauders and six bowmen; the garrison pays for each.",
		"done": "The watch saw it from the wall. Here is the garrison's silver.",
		"objectives": [{"type": "kill", "monster": "marauder", "count": 10}, {"type": "kill", "monster": "marauderArcher", "count": 6}],
		"reward": {"exp": 55000, "gold": 2600, "items": [["hpPotion", 15]]}},
	"q_c_insignia": {"title": "Badges for the Forge", "giver": "c_weaponsmith", "level": 31, "requires": ["q_c_walls"],
		"text": "The marauders wear badges of good bronze. Bring me eight; I melt them down for guard fittings, and I pay better than the garrison.",
		"done": "Good bronze, badly used. It will do better work now.",
		"objectives": [{"type": "collect", "item": "banditInsignia", "count": 8}],
		"reward": {"exp": 40000, "gold": 3200, "items": [["jadeShard", 2]]}},
	"q_c_spiders": {"title": "Silk from the Caves", "giver": "c_apothecary", "level": 34,
		"text": "The cave spiders of the north field spin a silk that closes wounds better than thread. Kill ten of them and bring me six skeins.",
		"done": "Careful hands. This will sew up many a janissary.",
		"objectives": [{"type": "kill", "monster": "caveSpider", "count": 10}, {"type": "collect", "item": "spiderSilk", "count": 6}],
		"reward": {"exp": 68000, "gold": 3400, "items": [["hpPotion", 15], ["mpPotion", 15]]}},
	"q_c_golems": {"title": "Hearts of Red Stone", "giver": "c_blacksmith", "level": 37,
		"text": "The redrock golems by the north-east corner carry cores that burn hotter than charcoal. Break ten of them and bring me two cores for the furnace.",
		"done": "Feel that heat. The furnace will not go cold this winter.",
		"objectives": [{"type": "kill", "monster": "redGolem", "count": 10}, {"type": "collect", "item": "golemCore", "count": 2}],
		"reward": {"exp": 80000, "gold": 4200, "items": [["jadeShard", 3]]}},
	"q_c_kasgar": {"title": "Warlord Kasgar", "giver": "janissary", "level": 40, "requires": ["q_c_marauders"],
		"text": "The marauders have a warlord, Kasgar, and while he lives they come back. He keeps to the far corner of the north field. Bring his helm to the gate.",
		"done": "Kasgar's helm! Hang it over the north gate. The city thanks you; take this ring from its treasury.",
		"objectives": [{"type": "collect", "item": "kasgarHelm", "count": 1}],
		"reward": {"exp": 120000, "gold": 8000, "items": [["jewel_ring_4", 1], ["jadeShard", 3]]}},
	"q_c_raiders": {"title": "The Stolen Ore", "giver": "c_blacksmith", "level": 40,
		"text": "Raiders took the copper mine south of the walls and sell my ore back to me. Twelve of them, and six loads of ore, and we are even.",
		"done": "My own ore, back at last. Here, your share of what it is worth.",
		"objectives": [{"type": "kill", "monster": "mineRaider", "count": 12}, {"type": "collect", "item": "copperOre", "count": 6}],
		"reward": {"exp": 92000, "gold": 5000, "items": [["hpPotion", 20]]}},
	"q_c_widows": {"title": "Widows of the South Field", "giver": "c_apothecary", "level": 43,
		"text": "The ravine widows have come up into the south field, and their bite kills a mule in an hour. Twelve fewer of them, please.",
		"done": "The carters will sleep tonight. Take these for the road.",
		"objectives": [{"type": "kill", "monster": "ravineSpider", "count": 12}],
		"reward": {"exp": 105000, "gold": 5600, "items": [["hpPotion", 20], ["mpPotion", 20]]}},
	"q_c_bones": {"title": "The Bone Legion", "giver": "c_jeweller", "level": 46,
		"text": "The dead of an old siege walk the south-east field in their armour. Put twelve back in the ground, and bring me six measures of their dust: it polishes gold like nothing else.",
		"done": "Grim work, and fine dust. The city owes you.",
		"objectives": [{"type": "kill", "monster": "boneSoldier", "count": 12}, {"type": "collect", "item": "boneDust", "count": 6}],
		"reward": {"exp": 119000, "gold": 6500, "items": [["jadeShard", 4]]}},
	"q_c_wyrm": {"title": "The Echo Wyrm", "giver": "c_jeweller", "level": 48, "requires": ["q_c_widows"],
		"text": "Beyond the widows, at the far end of the south field, something answers every sound with its own. The Echo Wyrm. One of its scales is worth a signet ring of mine.",
		"done": "Listen: it still rings. A bargain is a bargain; the signet is yours.",
		"objectives": [{"type": "collect", "item": "echoScale", "count": 1}],
		"reward": {"exp": 170000, "gold": 12000, "items": [["jewel_ring_5", 1], ["jadeShard", 4]]}},
	"q_c_rubble": {"title": "Stones that Walk", "giver": "c_armorer", "level": 50,
		"text": "The east field is strewn with the rubble of the old wall, and the rubble gets up. Fourteen golems down, and the masons can go back to work.",
		"done": "The masons are already out there with their carts. Well done.",
		"objectives": [{"type": "kill", "monster": "rubbleGolem", "count": 14}],
		"reward": {"exp": 139000, "gold": 9000, "items": [["hpPotion", 25], ["mpPotion", 25]]}},
	"q_c_hyenas": {"title": "The Laughing Field", "giver": "c_armorer", "level": 54, "requires": ["q_c_rubble"],
		"text": "Past the golems the plateau hyenas hunt in packs, the strongest beasts this side of the sea. Sixteen of them, and eight pelts for the linings of the guard's armour.",
		"done": "Nobody has brought in so many. The Sunfire ring is the least the city can give.",
		"objectives": [{"type": "kill", "monster": "plateauHyena", "count": 16}, {"type": "collect", "item": "wolfPelt", "count": 8}],
		"reward": {"exp": 160000, "gold": 15000, "items": [["jewel_ring_6", 1], ["jadeShard", 5]]}},
	# the newer grounds: the corsairs' camp, the frost hollow, the ember field, the Sun Altar
	"q_c_corsairs": {"title": "Sails without a Flag", "giver": "janissary", "level": 44, "requires": ["q_c_raiders"],
		"text": "Corsairs came up from the coast by night and made camp south of the walls. Twelve of their blades and six of their archers, and bring me ten of the coins they carry: I want to know who pays them.",
		"done": "No king's head on any of them. Paid by nobody, then, or by somebody careful. Here is yours, honestly minted.",
		"objectives": [{"type": "kill", "monster": "corsair", "count": 12}, {"type": "kill", "monster": "corsairGunner", "count": 6}, {"type": "collect", "item": "corsairCoin", "count": 10}],
		"reward": {"exp": 96000, "gold": 6200, "items": [["hpPotion", 20], ["mpPotion", 20]]}},
	"q_c_vane": {"title": "Captain Vane", "giver": "janissary", "level": 48, "requires": ["q_c_corsairs"],
		"text": "Their captain calls himself Vane and stands at the back of the camp where the fires are. He steers by a compass that never points north. Bring it to me and the camp will not find its way home.",
		"done": "It turns towards the treasury. Of course it does. The city is in your debt.",
		"objectives": [{"type": "collect", "item": "vaneCompass", "count": 1}],
		"reward": {"exp": 175000, "gold": 13000, "items": [["jadeShard", 5], ["hpPotion", 25]]}},
	"q_c_frost": {"title": "The Hollow that Never Thaws", "giver": "c_apothecary", "level": 46,
		"text": "South-east of the walls there is a hollow where the dew freezes at noon. Ice golems walk there. Twelve of them, and eight of their crystals: nothing keeps a fever down like one.",
		"done": "Cold as the day they formed. The ward will be glad of these.",
		"objectives": [{"type": "kill", "monster": "iceGolem", "count": 12}, {"type": "collect", "item": "frostCrystal", "count": 8}],
		"reward": {"exp": 112000, "gold": 7400, "items": [["hpPotion", 25], ["mpPotion", 25]]}},
	"q_c_embers": {"title": "The Ember Field", "giver": "c_blacksmith", "level": 51, "requires": ["q_c_frost"],
		"text": "Past the frost the ground smokes. Flame golems in the south, magma scorpions in the north, and both carry a core that burns hotter than my forge. Ten of each beast, eight cores.",
		"done": "Stand back. There. That is a fire a man could temper an emperor's sword in.",
		"objectives": [{"type": "kill", "monster": "flameGolem", "count": 10}, {"type": "kill", "monster": "magmaScorpion", "count": 10}, {"type": "collect", "item": "emberCore", "count": 8}],
		"reward": {"exp": 150000, "gold": 10000, "items": [["jadeShard", 4], ["mpPotion", 30]]}},
	"q_c_guardians": {"title": "Keepers of the Altar", "giver": "c_weaponsmith", "level": 56, "requires": ["q_c_embers"],
		"text": "In the far south-east stands an altar older than the city. Men in gilded armour keep it and let nobody near. Fourteen of them must fall before anyone can see what they are keeping.",
		"done": "So it is true. There is something inside the rings, and it is awake.",
		"objectives": [{"type": "kill", "monster": "sunGuardian", "count": 14}, {"type": "collect", "item": "sunShard", "count": 6}],
		"reward": {"exp": 190000, "gold": 14000, "items": [["jadeShard", 5], ["hpPotion", 30]]}},
	"q_c_colossus": {"title": "The Celestial Colossus", "giver": "c_weaponsmith", "level": 58, "requires": ["q_c_guardians"],
		"text": "What stands on the Sun Altar is three times the height of a man and made of the same gold as its keepers. Nobody has beaten it alone. Bring it down, and your name goes on the Golden Gate.",
		"done": "The whole city heard it fall. Take these. And look up at the gate when you leave.",
		"objectives": [{"type": "kill", "monster": "sunColossus", "count": 1}],
		"reward": {"exp": 420000, "gold": 40000, "items": [["jadeShard", 12], ["hpPotion", 40], ["mpPotion", 40]]}},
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
