class_name TeleportDatabase
## The city teleport network: which cities have a teleporter, where its NPC
## and its platform (the gate) stand, where travellers arrive, which cities
## each one sends to and what the journey costs.
##
## Only two cities exist today (Dunhuang and Constantinople) and each sends
## to the other. A new city is one more entry in CITIES and its id added to
## LINKS; nothing else in the teleport code names a city.
##
## The rules (check / resolve) run in the same form on the game server, which
## alone decides online, and in single player.

## id -> name, subtitle (shown in the window), gate (the platform's centre,
## world x / z; travellers arrive on it), arrive_yaw (facing on arrival),
## npc (the teleporter's spot), npc_yaw, npc_name, art (picture in the window).
## The spots were picked on open, level paving: away from buildings, stalls,
## lamps and the other NPCs (see tools/pc/tests/teleport_test.gd).
const CITIES := {
	"dunhuang": {
		"name": "Dunhuang", "subtitle": "Gate of the Jade Frontier",
		"gate": Vector2(15.0, 15.0), "arrive_yaw": PI,
		"npc": Vector2(20.2, 15.0), "npc_yaw": -PI / 2, "npc_name": "Teleporter Mei Lan", "role": "teleporter",
		"art": "res://assets/ui/teleport/dunhuang.jpg",
	},
	"constantinople": {
		"name": "Constantinople", "subtitle": "City of the Golden Horn",
		"gate": Vector2(1228.0, -2.0), "arrive_yaw": PI / 2,
		"npc": Vector2(1228.0, -7.4), "npc_yaw": 0.0, "npc_name": "Teleporter Selim", "role": "c_teleporter",
		"art": "res://assets/ui/teleport/constantinople.jpg",
	},
}

## Where each city's teleporter can send you.
const LINKS := {
	"dunhuang": ["constantinople"],
	"constantinople": ["dunhuang"],
}

## The price of one journey, in gold (both directions unless FEES says other).
const DEFAULT_FEE := 2500
## Per-route prices: "from>to" -> gold. Adjustable (a server can set them at
## start-up); a route missing here costs DEFAULT_FEE.
static var FEES := {}

const RANGE := 8.0          # how near the teleporter or its platform one must stand
const GATE_RADIUS := 2.6    # the platform's radius (standing on it counts as "at the gate")
const CHARGE_TIME := 1.6    # seconds the spell gathers before the jump (client effect)


static func ids() -> Array:
	return CITIES.keys()


static func city(id: String) -> Dictionary:
	return CITIES.get(id, {})


static func city_name(id: String) -> String:
	return String(CITIES.get(id, {}).get("name", id))


static func destinations(from: String) -> Array:
	return (LINKS.get(from, []) as Array).filter(func(t): return CITIES.has(t) and t != from)


static func fee(from: String, to: String) -> int:
	return maxi(0, int(FEES.get("%s>%s" % [from, to], DEFAULT_FEE)))


## Set the price of a route (both ways when `both`).
static func set_fee(from: String, to: String, gold: int, both := true) -> void:
	FEES["%s>%s" % [from, to]] = maxi(0, gold)
	if both:
		FEES["%s>%s" % [to, from]] = maxi(0, gold)


## The teleporter's platform centre / its NPC's spot as world positions (y 0).
static func gate_pos(id: String) -> Vector3:
	var g: Vector2 = CITIES[id].gate
	return Vector3(g.x, 0.0, g.y)


static func npc_pos(id: String) -> Vector3:
	var g: Vector2 = CITIES[id].npc
	return Vector3(g.x, 0.0, g.y)


## The city whose teleporter (NPC or platform) is within `rng` of `pos`, or "".
static func city_at(pos: Vector3, rng := RANGE) -> String:
	var p := Vector2(pos.x, pos.z)
	for id in CITIES:
		var cd: Dictionary = CITIES[id]
		if p.distance_to(cd.gate) <= rng or p.distance_to(cd.npc) <= rng:
			return id
	return ""


## Can this character, standing at `pos`, travel to `to`? -> {ok, msg, from, to, fee}
static func check(c: Dictionary, pos: Vector3, to: String) -> Dictionary:
	var from := city_at(pos)
	if from == "":
		return {"ok": false, "msg": "You must stand by a city's teleporter.", "error": "far"}
	if not CITIES.has(to):
		return {"ok": false, "msg": "Unknown destination.", "error": "dest"}
	if to == from or not (to in destinations(from)):
		return {"ok": false, "msg": "The teleporter of %s cannot send you to %s." % [city_name(from), city_name(to)], "error": "dest"}
	var price := fee(from, to)
	if not Economy.can_afford(c, price):
		return {"ok": false, "msg": "Not enough gold for the journey (need %s, have %s)." % [Economy.fmt(price), Economy.fmt(Economy.wallet(c))],
			"error": "gold", "from": from, "to": to, "fee": price}
	return {"ok": true, "msg": "", "from": from, "to": to, "fee": price}


## Check and pay: the gold is taken only here, after every check passed, and
## the arrival spot is returned. -> {ok, msg, from, to, fee, pos, yaw}
## (Nothing changes when ok is false.)
static func resolve(c: Dictionary, pos: Vector3, to: String) -> Dictionary:
	var r := check(c, pos, to)
	if not r.ok:
		return r
	var why := Economy.spend(c, int(r.fee))
	if why != "":
		return {"ok": false, "msg": why, "error": "gold"}
	r.pos = gate_pos(to)
	r.yaw = float(CITIES[to].arrive_yaw)
	r.msg = "You travel to %s for %s gold%s." % [city_name(to), Economy.fmt(int(r.fee)), " (test mode: free)" if Economy.TEST_MODE else ""]
	return r
