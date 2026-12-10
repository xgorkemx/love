class_name Online
extends Node3D
## The multiplayer side of the world scene. When the character was entered on
## a game server (realm screen → server sign-in → character), the server runs
## the game: this node sends the player's movement and actions, and applies
## what the server answers: own HP / MP and death, the character record
## (gold, items, exp, quests...), the monsters (shown as puppets), the drops,
## the other players with name tags, and messages. Without a server it does
## nothing and the game runs locally (single player).

const LABEL_COL := Color(0.62, 0.86, 1.0)
const PARTY_COL := Color(0.55, 1.0, 0.6)
const LOD_FAR := 140.0             # remote players farther than this are hidden

var world: Node3D
var player: Player
var net: NetClient
var remotes := {}                  # peer id -> {root: Node3D, avatar: Avatar, label: Label3D, to: Vector3, yaw: float, anim}
var drops := {}                    # server drop id -> Drop (shown only)
var _pos_t := 0.0


func setup(w: Node3D, p: Player) -> void:
	name = "Online"
	world = w
	player = p
	net = NetClient.get_or_make()
	net.players_changed.connect(_sync_remotes)
	net.look_changed.connect(_on_look)
	net.party_changed.connect(_tint_labels)
	if not (Game.online and net.is_online()):
		return
	player.net_sink = func(m: Dictionary): net.send(m)
	net.me.connect(player.net_state)
	net.pos_fix.connect(player.net_teleport)
	net.char_sync.connect(_on_char)
	net.alchemy_result.connect(func(res: Dictionary): player.alchemy_done(res))
	net.teleport_result.connect(func(res: Dictionary):
		if world.hud and world.hud.teleport:
			world.hud.teleport.on_server_result(res))
	net.monsters.connect(_on_monsters)
	net.server_msg.connect(func(t: String, col: Color): player.message.emit(t, col))
	net.server_float.connect(func(at: Vector3, t: String, col: Color): player.floating.emit(at, t, col))
	net.drop_added.connect(_add_drop)
	net.drop_taken.connect(_take_drop)
	net.drop_gone.connect(_del_drop)
	net.status_changed.connect(_on_status)
	var e: Dictionary = Game.net_enter
	if e.get("pos") is Vector3:
		player.net_teleport(e.pos)
	for d in e.get("drops", []):
		_add_drop(int(d[0]), String(d[1]), int(d[2]), d[3])
	_sync_remotes()


func _exit_tree() -> void:
	# leaving the world (menu / quit) leaves it on the server too
	if net and is_instance_valid(net) and net.is_online():
		net.leave_world()


## Characters on a server are signed in from the realm screen.
func connect_now(addr: String) -> String:
	Settings.set_value("net", "address", addr.strip_edges())
	if addr.strip_edges() == "":
		if net.is_online():
			net.disconnect_now()
		return ""
	return "Server characters are kept on the server: leave to the character screen (Esc → Character select), choose \"Change Realm\" and sign in to %s there." % addr.strip_edges()


func _on_status(_s: String) -> void:
	if Game.online and not net.connected:
		player.net_sink = Callable()
		player.message.emit("Connection to the server lost. Return to the character screen to sign in again; your progress is saved on the server.", UI.RED)


func _on_char(c: Dictionary, ack: int) -> void:
	# a reply to an older action: the newer ones are still on their way
	if ack < player.last_act_seq():
		return
	player.net_sync(c)


func _on_monsters(list: Array) -> void:
	var ms: Array = world.monsters
	for e in list:
		var i := int(e[0])
		if i >= 0 and i < ms.size():
			ms[i].net_state(e[1], float(e[2]), int(e[3]), int(e[4]), int(e[5]), e[6])


func _add_drop(id: int, k: String, n: int, at: Vector3) -> void:
	if drops.has(id) and is_instance_valid(drops[id]):
		return
	drops[id] = Drop.spawn(world, at, k, n)


func _take_drop(id: int, to: Vector3) -> void:
	var d: Drop = drops.get(id)
	drops.erase(id)
	if d and is_instance_valid(d) and d.is_in_group("drops"):
		d.vanish_to(to)
		if to.distance_to(player.global_position) < 3.0:
			Sound.play("coin" if d.key == "" else "click")


func _del_drop(id: int) -> void:
	var d: Drop = drops.get(id)
	drops.erase(id)
	if d and is_instance_valid(d) and d.is_in_group("drops"):
		d.queue_free()


func _process(dt: float) -> void:
	if not net.is_online():
		return
	_pos_t -= dt
	if _pos_t <= 0.0 and not player.travel_lock:     # (no reports while a teleport is under way)
		_pos_t = NetProto.POS_RATE
		var p := player.global_position
		var a := String(player.avatar.anim.current_animation) if player.avatar.anim else "Idle"
		net.send_position(p, player.avatar.global_rotation.y, a)
	_move_remotes(dt)


# ------------------------------------------------------------------ remote players
func _sync_remotes() -> void:
	for id in remotes.keys():
		if not net.players.has(id):
			remotes[id].root.queue_free()
			remotes.erase(id)
	for id in net.players:
		if not remotes.has(id):
			_make_remote(id)
	_tint_labels()


func _make_remote(id: int) -> void:
	var p: Dictionary = net.players[id]
	var root := Node3D.new()
	root.name = "Remote_%d" % id
	add_child(root)
	var app: Dictionary = p.look.duplicate() if p.look is Dictionary else {}
	if not app.has("archetype"):
		app.archetype = p.arch
	var av := Avatar.new()
	root.add_child(av)
	av.setup(app)
	av.hold_equipment(_held_record(app))
	av.refresh_materials()
	var lb := Label3D.new()
	lb.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	lb.no_depth_test = false
	lb.fixed_size = false
	lb.pixel_size = 0.006
	lb.font_size = 40
	lb.outline_size = 10
	lb.modulate = LABEL_COL
	lb.position.y = 2.25
	root.add_child(lb)
	var pos: Vector3 = p.pos if p.pos is Vector3 else Vector3.ZERO
	root.global_position = pos
	remotes[id] = {"root": root, "avatar": av, "label": lb, "to": pos, "yaw": float(p.get("yaw", 0.0)), "anim": "", "mount": null}
	_sync_mount(id, app)
	_label(id)


func _held_record(app: Dictionary) -> Dictionary:
	var r := app.duplicate()
	if not r.has("equip"):
		r.equip = {}
	return r


func _label(id: int) -> void:
	if not remotes.has(id) or not net.players.has(id):
		return
	var p: Dictionary = net.players[id]
	remotes[id].label.text = "%s  Lv %d" % [p.name, int(p.level)]


func _on_look(id: int) -> void:
	if not remotes.has(id):
		return
	var p: Dictionary = net.players[id]
	var app: Dictionary = p.look.duplicate() if p.look is Dictionary else {}
	if not app.has("archetype"):
		app.archetype = p.arch
	var av: Avatar = remotes[id].avatar
	av.appearance = app
	av.apply_appearance()
	av.hold_equipment(_held_record(app))
	_sync_mount(id, app)
	_label(id)


## Another player rides (look.mount, from the server's record): the animal
## goes under their character; the "Ride" clip comes with their position.
func _sync_mount(id: int, app: Dictionary) -> void:
	var r: Dictionary = remotes[id]
	var want := String(app.get("mount", ""))
	var cur = r.get("mount")
	if cur and is_instance_valid(cur) and cur.id != want:
		cur.release()
		cur = null
		r.mount = null
	if want != "" and not (cur and is_instance_valid(cur)) and PetModel.DEFS.has(String(ItemMall.pet(want).get("model", ""))):
		var m := Mount.new()
		r.root.add_child(m)
		m.setup(r.avatar, want)
		r.mount = m
	r.label.position.y = 3.3 if r.mount else 2.25


func _tint_labels() -> void:
	var mates := {}
	for m in net.party.members:
		mates[int(m.id)] = true
	for id in remotes:
		remotes[id].label.modulate = PARTY_COL if mates.has(id) else LABEL_COL
		_label(id)


func _move_remotes(dt: float) -> void:
	var me := player.global_position
	for id in remotes:
		if not net.players.has(id):
			continue
		var p: Dictionary = net.players[id]
		var r: Dictionary = remotes[id]
		var root: Node3D = r.root
		var to: Vector3 = p.pos if p.pos is Vector3 else root.global_position
		var far := root.global_position.distance_to(me) > LOD_FAR
		root.visible = not far
		if root.global_position.distance_to(to) > 25.0:
			root.global_position = to          # teleported
		else:
			root.global_position = root.global_position.lerp(to, clampf(dt * 10.0, 0.0, 1.0))
		r.avatar.rotation.y = lerp_angle(r.avatar.rotation.y, float(p.get("yaw", 0.0)), clampf(dt * 12.0, 0.0, 1.0))
		var a := StringName(String(p.get("anim", "Idle")))
		if a != r.anim and not far:
			r.anim = a
			if r.avatar.anim and r.avatar.anim.has_animation(a):
				r.avatar.play_base(a)
			if a == &"Spell_Simple_Shoot":
				r.avatar.bow_draw(0.35)          # an archer's shot: draw the held bow


## The remote players within `dist` metres, nearest first: [{id, name, level, dist}].
func nearby(dist := 40.0) -> Array:
	var out: Array = []
	var me := player.global_position
	for id in net.players:
		var p: Dictionary = net.players[id]
		if not p.pos is Vector3:
			continue
		var d := me.distance_to(p.pos)
		if d <= dist:
			out.append({"id": id, "name": p.name, "level": int(p.level), "dist": d})
	out.sort_custom(func(a, b): return a.dist < b.dist)
	return out
