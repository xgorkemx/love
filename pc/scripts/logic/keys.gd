class_name Keys
## Rebindable keys. Code asks Keys.is_action(event, "inventory") or
## Keys.held("attack") instead of naming a key; the player changes them in
## Settings → Controls (saved in user://settings.cfg [keys]).
## Hotbar keys 1-0 and Esc / Enter stay fixed.

## [action, label, default key]
const ACTIONS := [
	["target", "Target nearest enemy", KEY_TAB],
	["attack", "Attack target", KEY_F],
	["talk", "Talk / interact", KEY_G],
	["slot_11", "Hotbar slot 11", KEY_Q],
	["slot_12", "Hotbar slot 12", KEY_E],
	["bar_page", "Next hotbar page", KEY_QUOTELEFT],
	["bar_page_1", "Hotbar page 1", KEY_F1],
	["bar_page_2", "Hotbar page 2", KEY_F2],
	["bar_page_3", "Hotbar page 3", KEY_F3],
	["bar_page_4", "Hotbar page 4", KEY_F4],
	["bar_page_5", "Hotbar page 5", KEY_F5],
	["inventory", "Inventory", KEY_I],
	["character", "Character", KEY_C],
	["skills", "Skills", KEY_S],
	["quests", "Quest log", KEY_L],
	["party", "Party", KEY_P],
	["map", "World map", KEY_M],
	["alchemy", "Alchemy", KEY_K],
	["mall", "Item Mall", KEY_F10],
]

static var _cache := {}


static func default_key(action: String) -> int:
	for a in ACTIONS:
		if a[0] == action:
			return a[2]
	return KEY_NONE


static func key(action: String) -> int:
	if _cache.is_empty():
		reload()
	return int(_cache.get(action, default_key(action)))


static func reload() -> void:
	_cache = {}
	for a in ACTIONS:
		_cache[a[0]] = int(Settings.get_value("keys", a[0], a[2]))


## Bind `action` to `k`. An action that had `k` before takes the old key of
## `action` (swap), except movement / skills sharing S on purpose.
## Returns the action that was swapped ("" if none).
static func bind(action: String, k: int) -> String:
	var old := key(action)
	var swapped := ""
	for a in ACTIONS:
		var other: String = a[0]
		if other != action and key(other) == k and not _shared(action, other):
			Settings.set_value("keys", other, old)
			swapped = other
	Settings.set_value("keys", action, k)
	reload()
	return swapped


## (Walking is by mouse only: click the ground; there are no movement keys.)
static func _shared(a: String, b: String) -> bool:
	return (a == "back" and b == "skills") or (a == "skills" and b == "back")


static func reset() -> void:
	for a in ACTIONS:
		Settings.set_value("keys", a[0], a[2])
	reload()


static func name_of(k: int) -> String:
	return OS.get_keycode_string(k) if k != KEY_NONE else "—"


## True if the key event `e` is `action`'s key (by physical key when set).
static func is_action(e: InputEvent, action: String) -> bool:
	if not e is InputEventKey:
		return false
	var k := key(action)
	return e.keycode == k or (e.physical_keycode != KEY_NONE and e.physical_keycode == k)


static func held(action: String) -> bool:
	var k := key(action)
	return Input.is_physical_key_pressed(k) or Input.is_key_pressed(k)
