class_name TeleportNPC
extends RefCounted
## Makes a spawned NPC a city teleporter (see World._spawn_npcs and
## TeleportDatabase): it can be clicked and talked to (G / E open the
## teleport window), its name plate says what it is, and the city's
## platform (TeleportGate) is placed beside it on the client.


## The NPC spots of every city teleporter: [pos, yaw, role] like the cities' npc_spots.
static func spots() -> Array:
	var out: Array = []
	for id in TeleportDatabase.ids():
		var cd := TeleportDatabase.city(id)
		out.append([TeleportDatabase.npc_pos(id), float(cd.npc_yaw), String(cd.role)])
	return out


## The city whose teleporter role `role` is, or "".
static func city_of_role(role: String) -> String:
	for id in TeleportDatabase.ids():
		if String(TeleportDatabase.city(id).role) == role:
			return id
	return ""


## Mark NPC `n` (with its click body and name plate) as `city`'s teleporter.
static func setup(n: Node3D, body: StaticBody3D, lbl: Label3D, city: String, world: Node3D, terrain: Terrain) -> void:
	n.set_meta("teleport", city)
	n.set_meta("npc_name", TeleportDatabase.city(city).npc_name)
	body.set_meta("npc", n)
	lbl.text = "%s\n[Teleporter]" % TeleportDatabase.city(city).npc_name
	lbl.modulate = Color(0.6, 0.82, 1.0)
	if Game.server_mode:
		return
	var gate := TeleportGate.new()
	gate.name = "TeleportGate_%s" % city
	var g := TeleportDatabase.gate_pos(city)
	g.y = terrain.height_at(g.x, g.z)
	gate.position = g
	world.add_child(gate)
