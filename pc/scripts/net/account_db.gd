class_name AccountDB
extends RefCounted
## The game server's accounts and characters, one JSON file per account under
## the server's data folder (default user://server_data, or --data=<folder>).
## Files are written to a temporary file first and then renamed, so a crash
## never leaves half a save. Nothing is ever deleted except a character its
## owner deletes; local single-player saves are not touched.
##
## Passwords never reach the server: the client sends a salted verifier once
## when the account is created (see Auth) and afterwards proves it knows the
## password by signing a random challenge.

const MAX_CHARS := 6

var dir := "user://server_data/"
var accounts := {}             # user -> {user, salt, verifier, created, characters: [...]}
var names := {}                # lower-case character name -> user (unique on the server)
## Test rosters (the dedicated server switches them on unless it is started with
## --keep-rosters): at its next login an account's characters are replaced, once,
## by the test character. The old ones are kept in <data>/backup/.
var test_roster := false
const BACKUP_DIR := "backup/"


func open(path: String) -> void:
	dir = path if path.ends_with("/") else path + "/"
	DirAccess.make_dir_recursive_absolute(dir + "accounts")
	accounts.clear()
	names.clear()
	var d := DirAccess.open(dir + "accounts")
	if d:
		for f in d.get_files():
			if not f.ends_with(".json"):
				continue
			var fa := FileAccess.open(dir + "accounts/" + f, FileAccess.READ)
			var a = JSON.parse_string(fa.get_as_text()) if fa else null
			if a is Dictionary and a.has("user"):
				accounts[String(a.user)] = a
				for c in a.get("characters", []):
					names[String(c.name).to_lower()] = String(a.user)


static func valid_user(u: String) -> String:
	if u.length() < 3 or u.length() > 16:
		return "Account IDs are 3–16 characters long."
	if not RegEx.create_from_string("^[a-z0-9_]+$").search(u):
		return "Account IDs use a–z, 0–9 and _ only."
	return ""


func has(u: String) -> bool:
	return accounts.has(u)


func create(u: String, salt: String, verifier: String) -> String:
	var why := valid_user(u)
	if why != "":
		return why
	if accounts.has(u):
		return "That account ID is taken."
	if salt.length() != 32 or verifier.length() != 64:
		return "Invalid account data."
	accounts[u] = {"user": u, "salt": salt, "verifier": verifier,
		"created": Time.get_unix_time_from_system(), "characters": []}
	save(u)
	return ""


func save(u: String) -> void:
	if not accounts.has(u):
		return
	var path := dir + "accounts/%s.json" % u
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if not f:
		push_error("cannot write %s" % tmp)
		return
	f.store_string(JSON.stringify(accounts[u]))
	f.close()
	DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(path))


func characters(u: String) -> Array:
	return accounts[u].characters if accounts.has(u) else []


func character(u: String, id: String) -> Dictionary:
	for c in characters(u):
		if String(c.id) == id:
			return c
	return {}


## Short rows for the character select screen.
func roster(u: String) -> Array:
	return characters(u).duplicate(true)


## Why a character cannot be called `char_name` on this server, or "".
func name_problem(char_name: String) -> String:
	char_name = char_name.strip_edges()
	if char_name.length() < 3 or char_name.length() > 14 or not RegEx.create_from_string("^[A-Za-z][A-Za-z'\\-]*$").search(char_name):
		return "Names are 3–14 letters (apostrophes and hyphens allowed)."
	if names.has(char_name.to_lower()):
		return "That name is already taken on this server."
	return ""


func create_character(u: String, app: Dictionary, char_name: String) -> Dictionary:
	if not accounts.has(u):
		return {"ok": false, "msg": "Not logged in."}
	char_name = char_name.strip_edges()
	if characters(u).size() >= MAX_CHARS:
		return {"ok": false, "msg": "All character slots are in use."}
	var problem := name_problem(char_name)
	if problem != "":
		return {"ok": false, "msg": problem}
	if not Game.ARCHETYPES.has(String(app.get("archetype", ""))) or not String(app.get("gender", "")) in ["male", "female"]:
		return {"ok": false, "msg": "Invalid appearance."}
	var clean := {"archetype": String(app.archetype), "gender": String(app.gender),
		"hair": clampi(int(app.get("hair", 0)), 0, 15), "hairColor": clampi(int(app.get("hairColor", 0)), 0, 15),
		"skin": clampi(int(app.get("skin", 0)), 0, 3), "outfit": clampi(int(app.get("outfit", 0)), 0, 2),
		"hat": bool(app.get("hat", false)),
		# the body: five heights and five weights, 2 is the middle one
		"height": clampi(int(app.get("height", 2)), 0, 4), "weight": clampi(int(app.get("weight", 2)), 0, 4),
		# one of the eight preset faces and fit builds of the body, -1 the plain body (characters made before them)
		"preset": clampi(int(app.get("preset", -1)), -1, 7)}
	var c := Game.new_character(clean, char_name)
	# the first gear: armor, protector or garment, as chosen on the design screen
	Items.starter_gear(c, String(app.get("gear", "")))
	c.id = "s%d_%d" % [Time.get_unix_time_from_system(), randi() % 100000]
	accounts[u].characters.append(c)
	names[char_name.to_lower()] = u
	save(u)
	return {"ok": true, "char": c}


## Once for an account: its characters are put aside in <data>/backup/ (kept,
## never deleted) and its roster becomes the test character alone (TestHero).
## True if the roster was replaced now.
func use_test_roster(u: String) -> bool:
	if not test_roster or not accounts.has(u):
		return false
	var a: Dictionary = accounts[u]
	if int(a.get("roster_version", 0)) >= TestHero.ROSTER_VERSION:
		return false
	var old: Array = a.get("characters", [])
	if not old.is_empty():
		DirAccess.make_dir_recursive_absolute(dir + BACKUP_DIR)
		var stamp := Time.get_datetime_string_from_system().replace(":", "-")
		var f := FileAccess.open(dir + BACKUP_DIR + "%s_%s.json" % [u, stamp], FileAccess.WRITE)
		if not f:
			push_warning("test roster: could not back up the characters of %s; they are left as they are." % u)
			return false
		f.store_string(JSON.stringify({"user": u, "saved": stamp, "characters": old}))
		f.close()
	for c in old:
		names.erase(String(c.name).to_lower())
	var hero := TestHero.make("eastern", _test_name())
	hero.id = "s%d_%d" % [Time.get_unix_time_from_system(), randi() % 100000]
	a.characters = [hero]
	a.roster_version = TestHero.ROSTER_VERSION
	names[String(hero.name).to_lower()] = u
	save(u)
	return true


## Names are unique on a server: Tester, then TesterA, TesterB, ... TesterAA ...
func _test_name() -> String:
	var n := 0
	while true:
		var tail := ""
		var k := n
		while k > 0:
			k -= 1
			tail = char(65 + k % 26) + tail
			k = k / 26
		if not names.has((TestHero.NAME + tail).to_lower()):
			return TestHero.NAME + tail
		n += 1
	return TestHero.NAME


func delete_character(u: String, id: String) -> bool:
	var c := character(u, id)
	if c.is_empty():
		return false
	accounts[u].characters.erase(c)
	names.erase(String(c.name).to_lower())
	save(u)
	return true
