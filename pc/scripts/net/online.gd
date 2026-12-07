class_name Online
extends Node3D
## The multiplayer side of the world scene: connects to the game server set
## on the realm screen (or Settings → Network, or `--connect=HOST`), sends this
## player's position and stats, shows the other players as characters with
## name tags, and hands party exp / loot from the server to the Player.

const LABEL_COL := Color(0.62, 0.86, 1.0)
const PARTY_COL := Color(0.55, 1.0, 0.6)
const LOD_FAR := 140.0             # remote players farther than this are hidden

var world: Node3D
var player: Player
var net: NetClient
var remotes := {}                  # peer id -> {root: Node3D, avatar: Avatar, label: Label3D, to: Vector3, yaw: float, anim}
var _pos_t := 0.0
var _stats_t := 0.0
var _last_stats := {}
var _last_sent_pos := Vector3.INF


func setup(w: Node3D, p: Player) -> void:
	name = "Online"
	world = w
	player = p
	net = NetClient.get_or_make()
	net.players_changed.connect(_sync_remotes)
	net.look_changed.connect(_on_look)
	net.party_changed.connect(_tint_labels)
	net.exp_shared.connect(_on_exp_share)
	net.loot_received.connect(player.on_party_loot)
	net.loot_free.connect(player.on_party_loot_free)
	player.look_changed.connect(func(): send_stats(true))
	var addr := NetClient.address()
	if net.is_online():
		_sync_remotes()
	elif addr != "":
		net.connect_to(addr, hello())


func _exit_tree() -> void:
	# leaving the world (menu / quit) leaves the server too
	if net and is_instance_valid(net):
		net.disconnect_now()


func connect_now(addr: String) -> String:
	Settings.set_value("net", "address", addr.strip_edges())
	if addr.strip_edges() == "":
		net.disconnect_now()
		return ""
	return net.connect_to(addr, hello())


## What the server and the other players need to know about this character.
func look() -> Dictionary:
	var c := player.c
	var d := {}
	for k in ["gender", "outfit", "hair", "skin", "hairColor", "hat", "archetype", "equip", "equip_plus",
			"avatar_hat", "avatar", "avatar_att"]:
		if c.has(k):
			d[k] = c[k]
	return d


func hello() -> Dictionary:
	var d := _stats()
	d.name = String(player.c.name)
	d.arch = String(player.c.archetype)
	d.look = look()
	d.pos = player.global_position
	return d


func _stats() -> Dictionary:
	return {"level": int(player.stats.level), "hp": player.hp, "maxhp": int(player.stats.maxHP),
		"mp": player.mp, "maxmp": int(player.stats.maxMP), "free": Items.free_slots(player.c)}


func send_stats(with_look := false) -> void:
	var s := _stats()
	if with_look:
		s.look = look()
	elif s == _last_stats:
		return
	_last_stats = _stats()
	net.send_stats(s)


func _process(dt: float) -> void:
	if not net.is_online():
		return
	_pos_t -= dt
	if _pos_t <= 0.0:
		_pos_t = NetProto.POS_RATE
		var p := player.global_position
		var a := String(player.avatar.anim.current_animation) if player.avatar.anim else "Idle"
		net.send_position(p, player.avatar.global_rotation.y, a)
	_stats_t -= dt
	if _stats_t <= 0.0:
		_stats_t = 0.5
		send_stats()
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
	remotes[id] = {"root": root, "avatar": av, "label": lb, "to": pos, "yaw": float(p.get("yaw", 0.0)), "anim": ""}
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
	_label(id)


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


# ------------------------------------------------------------------ party exp
func _on_exp_share(m: Dictionary) -> void:
	var n := int(m.get("n", 1))
	var what := "%s defeated" % m.get("monster", "Monster")
	if String(m.get("from", "")) != String(player.c.name):
		what = "%s (by %s)" % [what, m.from]
	if n > 1:
		what += " · party ×%d" % n
	player.gain_exp(int(m.exp), what)
