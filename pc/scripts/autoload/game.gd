extends Node
## Global game state: design data (exported from the shared src/logic), the login
## session, the realm and the account's characters (saved under user://).
##
## There is no game server yet: login is checked against hashed demo accounts and
## characters are stored locally. Nothing here pretends to be multiplayer.

signal session_changed

const SAVE_DIR := "user://accounts/"
const MAX_SLOTS := 4
const MAX_ATTEMPTS := 5
const LOCK_SEC := 30.0

# SHA-256("jc-gateway:<user>:<password>"), the same table as the web client.
# Passwords are only hashed in memory: never stored, logged or shown.
const ACCOUNTS := {
	"demo": "186df21a8163b3c3cfcc59d7772bd3023c26766e274689fbc3c544c9a9f5cc3a",
	"merchant": "b5e0fca00f864fe716a4e80f4a9faa9be12d05daea90a2a2cedda056eb1d6a65",
}

const SERVERS := [
	{"id": "dunhuang", "name": "Dunhuang", "region": "Eastern Frontier", "status": "online", "pop": 0.42, "ping": 38, "type": "PvE · Trade", "desc": "The gateway oasis. Calm roads and a bustling caravan market — ideal for new travellers."},
	{"id": "samarkand", "name": "Samarkand", "region": "Central Steppe", "status": "busy", "pop": 0.86, "ping": 64, "type": "PvP · Trade", "desc": "The great crossroads. Expect queues at peak hours and fierce guild rivalry."},
	{"id": "constantinople", "name": "Constantinople", "region": "Western Reach", "status": "full", "pop": 1.0, "ping": 112, "type": "PvP · Hardcore", "desc": "Oldest realm of the western kingdom. Character creation is currently closed."},
	{"id": "kashgar", "name": "Kashgar", "region": "Tarim Basin", "status": "offline", "pop": 0.0, "ping": 0, "type": "PvE · Roleplay", "desc": "Scheduled maintenance in progress. The gates will reopen shortly."},
	{"id": "merv", "name": "Merv", "region": "Southern Oasis", "status": "online", "pop": 0.18, "ping": 52, "type": "PvE · New realm", "desc": "A freshly opened realm. Bonus experience for the first caravans to arrive."},
]

const ARCHETYPES := {
	"eastern": {"name": "Blade Warden", "race": "Eastern", "faction": "Eastern Empire", "crest": "刀",
		"desc": "Disciplined guardians of the caravan roads. Wardens pair a straight jian with a lacquered round shield and fight with patient, flowing footwork.",
		"stats": {"STR": 16, "INT": 9, "DEX": 12, "VIT": 15}, "weapon": "jian", "offhand": "shield_round"},
	"western": {"name": "Iron Knight", "race": "Western", "faction": "Western Kingdom", "crest": "✦",
		"desc": "Armoured knights sworn to escort merchant guilds across the steppe. Slow to tire, and nearly impossible to move once their kite shield is set.",
		"stats": {"STR": 17, "INT": 8, "DEX": 9, "VIT": 18}, "weapon": "longsword", "offhand": "shield_kite"},
	"archer": {"name": "Wind Archer", "race": "Eastern", "faction": "Eastern Empire", "crest": "弓",
		"desc": "Scouts of the dune passes. Archers wear light leather over a wind robe, strike from range with a willow recurve and vanish before the dust settles.",
		"stats": {"STR": 10, "INT": 11, "DEX": 19, "VIT": 11}, "weapon": "", "offhand": "bow"},
}

var data := {}            # monsters, items, quests, skills, world, config
var account := ""         # logged-in account id ("" = none)
var server := {}
var characters: Array = []
var current: Dictionary = {}
var online := false        # playing on a game server: it owns the characters
var server_mode := false   # this process is the dedicated server
var menu_start := ""       # a menu screen to open first (set by the connect screen)
var net_enter := {}        # the server's answer when entering its world (position, drops...)
var _fails := 0
var _locked_until := 0.0


func _ready() -> void:
	Settings.apply_language()
	for n in ["monsters", "items", "quests", "skills", "world", "config"]:
		var f := FileAccess.open("res://data/%s.json" % n, FileAccess.READ)
		data[n] = JSON.parse_string(f.get_as_text()) if f else {}
	ArmorShop.register(data.items.ITEMS)
	WeaponShop.register(data.items.ITEMS)
	JewelryShop.register(data.items.ITEMS)
	DropGear.register(data.items.ITEMS)        # after every shop: field gear between their levels
	Alchemy.register(data.items.ITEMS)
	DirAccess.make_dir_recursive_absolute(SAVE_DIR)


## Chapter 1 is a test version: characters stop at level 24 (SkillData.
## CHAPTER_CAP). Saved levels above it are kept, and count as 24.
func level_cap() -> int:
	return mini(int(data.config.get("LEVEL_CAP", 60)), SkillData.CHAPTER_CAP)


# ------------------------------------------------------------------ login
static func hash_credentials(user: String, password: String) -> String:
	var ctx := HashingContext.new()
	ctx.start(HashingContext.HASH_SHA256)
	ctx.update(("jc-gateway:%s:%s" % [user, password]).to_utf8_buffer())
	return ctx.finish().hex_encode()


## Returns "" on success or a user-facing error message.
func login(user: String, password: String) -> String:
	user = user.strip_edges().to_lower()
	var now := Time.get_unix_time_from_system()
	if now < _locked_until:
		return "Too many failed attempts. Try again in %ds." % ceili(_locked_until - now)
	if user.is_empty() and password.is_empty():
		return "Please enter your account ID and password."
	if user.is_empty():
		return "Please enter your account ID."
	if password.is_empty():
		return "Please enter your password."
	var ok: bool = ACCOUNTS.get(user, "") == hash_credentials(user, password)
	if not ok:
		_fails += 1
		if _fails >= MAX_ATTEMPTS:
			_fails = 0
			_locked_until = now + LOCK_SEC
			return "Too many failed attempts. Login locked for %ds." % int(LOCK_SEC)
		return "Invalid account ID or password. (%d attempts left)" % (MAX_ATTEMPTS - _fails)
	_fails = 0
	account = user
	session_changed.emit()
	return ""


func logout() -> void:
	save_characters()
	account = ""
	server = {}
	characters = []
	current = {}
	session_changed.emit()


# ------------------------------------------------------------------ characters
func _save_path() -> String:
	return SAVE_DIR + "%s_%s.json" % [account, server.get("id", "none")]


func select_server(s: Dictionary) -> void:
	server = s
	load_characters()


func load_characters() -> void:
	characters = []
	var f := FileAccess.open(_save_path(), FileAccess.READ)
	if f:
		var d = JSON.parse_string(f.get_as_text())
		if d is Array:
			characters = d.filter(func(c): return c is Dictionary and ARCHETYPES.has(c.get("archetype", "")))
	elif account == "demo":
		characters = _demo_roster()
		save_characters()
	# development build: the local accounts start from the test character
	# (once; the old roster is backed up, see TestHero)
	if not online and ACCOUNTS.has(account):
		TestHero.replace_roster(_save_path(), account)
	for c in characters:
		Items.ensure(c)
		SkillBook.ensure(c)
		CharacterStats.ensure(c)


func save_characters() -> void:
	# online the server stores the characters; the local save is never written
	if account.is_empty() or server.is_empty() or online:
		return
	if not current.is_empty():
		for i in characters.size():
			if characters[i].id == current.id:
				characters[i] = current
	var f := FileAccess.open(_save_path(), FileAccess.WRITE)
	f.store_string(JSON.stringify(characters, " "))


func name_error(n: String) -> String:
	n = n.strip_edges()
	if n.length() < 3 or n.length() > 14:
		return "Names are 3–14 characters long."
	var re := RegEx.create_from_string("^[A-Za-z][A-Za-z'\\-]*$")
	if not re.search(n):
		return "Use letters, apostrophes or hyphens only."
	for c in characters:
		if String(c.name).to_lower() == n.to_lower():
			return "That name is already taken on this realm."
	return ""


func create_character(app: Dictionary, char_name: String) -> Dictionary:
	var c := new_character(app, char_name)
	characters.append(c)
	save_characters()
	return c


## A new level-1 character record (also used by the game server).
static func new_character(app: Dictionary, char_name: String) -> Dictionary:
	var c := {}
	for k in ["archetype", "gender", "hair", "hairColor", "skin", "outfit", "hat", "height", "weight"]:
		if app.has(k):
			c[k] = app[k]
	c.id = "c%d" % Time.get_ticks_usec()
	c.name = char_name.strip_edges()
	c.level = 1
	c.exp = 0
	c.gold = 120
	c.hp = -1
	c.mp = -1
	c.location = "Caravanserai of Merv" if ARCHETYPES[c.archetype].race == "Western" else "Dunhuang Gate"
	c.lastPlayed = Time.get_unix_time_from_system()
	c.inv = []
	Items.ensure(c)
	SkillBook.ensure(c)
	CharacterStats.ensure(c)
	return c


func delete_character(id: String) -> void:
	characters = characters.filter(func(c): return c.id != id)
	save_characters()


func _demo_roster() -> Array:
	var now := Time.get_unix_time_from_system()
	return [
		{"id": "c1", "name": "Wulan", "archetype": "eastern", "gender": "male", "hair": 0, "hairColor": 0, "skin": 0, "outfit": 1, "hat": false, "level": 42, "exp": 0, "gold": 5400, "hp": -1, "mp": -1, "location": "Dunhuang Gate", "lastPlayed": now - 86400, "inv": []},
		{"id": "c2", "name": "Aldric", "archetype": "western", "gender": "male", "hair": 3, "hairColor": 3, "skin": 1, "outfit": 0, "hat": false, "level": 37, "exp": 0, "gold": 3100, "hp": -1, "mp": -1, "location": "Caravanserai of Merv", "lastPlayed": now - 86400 * 6, "inv": []},
		{"id": "c3", "name": "Meixing", "archetype": "archer", "gender": "female", "hair": 1, "hairColor": 1, "skin": 2, "outfit": 2, "hat": true, "level": 29, "exp": 0, "gold": 1900, "hp": -1, "mp": -1, "location": "Singing Dunes", "lastPlayed": now - 86400 * 2, "inv": []},
	]


# ------------------------------------------------------------------ progression (ported from src/logic/combat.js)
static func exp_to_next(level: int) -> int:
	return roundi(100.0 * pow(level, 1.85))


func grant_exp(c: Dictionary, amount: int) -> int:
	var ups := 0
	if c.level >= level_cap():
		return 0
	c.exp += amount
	while c.level < level_cap() and c.exp >= exp_to_next(c.level):
		c.exp -= exp_to_next(c.level)
		c.level += 1
		ups += 1
	if c.level >= level_cap():
		c.exp = 0
	return ups

