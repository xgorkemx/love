class_name GameServer
extends Node
## The dedicated game server: `Launcher.exe --headless --server`.
##
## It owns the game: accounts and characters (AccountDB, saved on the server),
## the world with its monsters (the same Monster AI the single-player game
## uses), one Player "proxy" per connected character that fights with the
## same rules, the drops, parties (max 8) with shared exp and loot, and the
## trades. Clients send what the player does (move, attack, cast, buy, equip,
## ...); the server checks it, applies the same rules to its own copy and
## sends the results back. A client cannot give itself gold, items or exp.

const SAVE_EVERY := 30.0
const MONSTER_RANGE := 160.0        # clients get the state of monsters this close
const LOCK_FAILS := 5
const LOCK_SEC := 30.0

var peer := ENetMultiplayerPeer.new()
var db := AccountDB.new()
var world: Node3D
var test_mode := false
var sessions := {}         # peer id -> {user, nonce, login_user, new_salt}
var players := {}          # peer id (in the world) -> {name, user, char, proxy, party, anim, ack, csig, lsig, me}
var parties := {}          # party id -> {leader, members: [peer ids], loot: "round_robin"|"free", rr: int}
var invites := {}          # invited peer id -> {from, time}
var trades := {}           # trade id -> {a, b, offer: {a: {...}, b: {...}}, lock: {a, b}, ok: {a, b}}
var trade_of := {}         # peer id -> trade id
var trade_req := {}        # requested peer id -> {from, time}
var drops := {}            # drop id -> Drop
var log_lines: Array[String] = []
var _fails := {}           # user -> [count, locked_until]
var _secret := ""
var _next_party := 1
var _next_trade := 1
var _next_drop := 1
var _pos_t := 0.0
var _sync_t := 0.0
var _save_t := SAVE_EVERY
var _owners: Array = []    # owners of the drops being spawned right now
var _owners_ms := 0
var _quiet := false        # applying a client's action: it shows its own messages


## `with_world` false starts only accounts, chat, parties and trades (tests).
func start(port := NetProto.PORT, data_dir := "user://server_data/", with_world := true, test := false) -> int:
	Game.server_mode = true
	Economy.TEST_MODE = test
	test_mode = test
	_secret = Auth.random_hex(16)
	db.open(data_dir)
	_log("data: %s (%d accounts)" % [ProjectSettings.globalize_path(db.dir), db.accounts.size()])
	if db.test_roster:
		_log("test rosters: on. An account's characters are replaced once by the test character at its next login; the old ones are kept in %s" % ProjectSettings.globalize_path(db.dir + AccountDB.BACKUP_DIR))
	if with_world:
		world = load("res://scenes/world.tscn").instantiate()
		world.on_monster_died = _on_monster_died
		world.child_entered_tree.connect(_on_world_child)
		add_child(world)
	var err := peer.create_server(port, NetProto.MAX_CLIENTS, 2)
	if err != OK:
		_log("cannot listen on UDP %d (error %d)" % [port, err])
		return err
	peer.peer_connected.connect(_on_connect)
	peer.peer_disconnected.connect(_on_disconnect)
	_log("Jade Caravan game server listening on UDP %d (protocol %d, %s economy)" % [port, NetProto.VERSION, "test" if test else "real"])
	return OK


func _log(s: String) -> void:
	var line := "[%s] %s" % [Time.get_time_string_from_system(), s]
	log_lines.append(line)
	print(line)


func _process(dt: float) -> void:
	peer.poll()
	while peer.get_available_packet_count() > 0:
		var from := peer.get_packet_peer()
		var msg := NetProto.decode(peer.get_packet())
		if not msg.is_empty():
			_handle(from, msg)
	_pos_t -= dt
	if _pos_t <= 0.0:
		_pos_t = NetProto.POS_RATE
		_broadcast_positions()
		_send_monsters_and_me()
	_sync_t -= dt
	if _sync_t <= 0.0:
		_sync_t = 0.25
		_sync_characters()
	_save_t -= dt
	if _save_t <= 0.0:
		_save_t = SAVE_EVERY
		save_all()


func save_all() -> void:
	for id in players:
		_store(id)
	for id in sessions:
		if String(sessions[id].user) != "":
			db.save(String(sessions[id].user))


## Copy the live state (HP, MP, position) into the character record.
func _store(id: int) -> void:
	var pl: Dictionary = players[id]
	var p: Player = pl.proxy
	if is_instance_valid(p):
		p.save()
		pl.char.hp = p.hp
		pl.char.mp = p.mp
		var at: Vector3 = p.global_position if not p.is_dead() else p.respawn_point()
		pl.char.last_pos = [at.x, at.y, at.z, p.rotation.y]
	db.save(String(pl.user))


# ------------------------------------------------------------------ sending
func send(to: int, msg: Dictionary, reliable := true) -> void:
	if not sessions.has(to):
		return
	var pp := peer.get_peer(to)
	if not pp or pp.get_state() != ENetPacketPeer.STATE_CONNECTED:
		return                       # going away: nothing more to tell it
	peer.set_target_peer(to)
	peer.set_transfer_channel(0 if reliable else 1)
	peer.set_transfer_mode(MultiplayerPeer.TRANSFER_MODE_RELIABLE if reliable else MultiplayerPeer.TRANSFER_MODE_UNRELIABLE_ORDERED)
	peer.put_packet(NetProto.encode(msg))


func send_all(msg: Dictionary, except := 0) -> void:
	for id in players:
		if id != except:
			send(id, msg)


func info(to: int, text: String) -> void:
	send(to, {"t": "info", "text": text})


func _proxy(id: int) -> Player:
	return players[id].proxy if players.has(id) and is_instance_valid(players[id].proxy) else null


func _look(c: Dictionary) -> Dictionary:
	var d := {}
	for k in ["gender", "outfit", "hair", "skin", "hairColor", "hat", "height", "weight", "preset", "archetype", "equip", "equip_plus",
			"avatar_hat", "avatar", "avatar_att"]:
		if c.has(k):
			d[k] = c[k]
	var mount := ItemMall.pet_out(c, "mount")      # others see the rider on it
	if mount != "":
		d.mount = mount
	return d


func _public(id: int) -> Dictionary:
	var pl: Dictionary = players[id]
	var p := _proxy(id)
	return {"id": id, "name": pl.name, "level": int(pl.char.level), "arch": String(pl.char.archetype), "look": _look(pl.char),
		"pos": p.global_position if p else Vector3.ZERO, "yaw": p.rotation.y if p else 0.0, "anim": pl.anim}


func _broadcast_positions() -> void:
	if players.size() < 2:
		return
	var list: Array = []
	for id in players:
		var p := _proxy(id)
		if p:
			list.append([id, p.global_position, p.rotation.y, String(players[id].anim) if not p.is_dead() else "Death01"])
	for id in players:
		send(id, {"t": "pos", "list": list}, false)


## Each player gets the monsters near them, and their own HP / MP / death.
func _send_monsters_and_me() -> void:
	for id in players:
		var p := _proxy(id)
		if not p:
			continue
		var pl: Dictionary = players[id]
		var me := [p.hp, p.mp, p.is_dead()]
		if me != pl.me:
			if bool(pl.me[2]) and not p.is_dead():
				send(id, {"t": "pos_fix", "p": p.global_position})       # respawned in the city
			pl.me = me
			send(id, {"t": "me", "hp": p.hp, "mp": p.mp, "d": p.is_dead()})
		if world:
			var list: Array = []
			var at := p.global_position
			for m: Monster in world.monsters:
				if m.global_position.distance_squared_to(at) < MONSTER_RANGE * MONSTER_RANGE:
					list.append(m.net_pack())
			if not list.is_empty():
				send(id, {"t": "mons", "list": list}, false)


## Changed characters go back to their clients; changed looks to everyone.
func _sync_characters() -> void:
	for id in players:
		var pl: Dictionary = players[id]
		var c: Dictionary = pl.char
		var sig := hash(JSON.stringify(c))
		if sig != pl.csig or pl.dirty:
			pl.csig = sig
			pl.dirty = false
			send(id, {"t": "csync", "c": c, "ack": pl.ack})
			if players[id].party != 0:
				_send_party(players[id].party)
		var look := _look(c)
		var lsig := hash(JSON.stringify([look, c.level]))
		if lsig != pl.lsig:
			pl.lsig = lsig
			send_all({"t": "look", "id": id, "look": look, "level": int(c.level)}, id)


# ------------------------------------------------------------------ connect
func _on_connect(id: int) -> void:
	var pp := peer.get_peer(id)
	if pp:
		pp.set_timeout(32, NetProto.TIMEOUT_MIN, NetProto.TIMEOUT_MAX)
	sessions[id] = {"user": "", "nonce": "", "login_user": "", "new_salt": ""}


func _on_disconnect(id: int) -> void:
	if sessions.has(id):
		sessions[id].gone = true
	if players.has(id):
		_leave_world(id, true)
	if sessions.has(id) and String(sessions[id].user) != "":
		db.save(String(sessions[id].user))
		_log("%s logged out" % sessions[id].user)
	sessions.erase(id)


func _find(name: String) -> int:
	for id in players:
		if String(players[id].name).to_lower() == name.to_lower():
			return id
	return 0


# ------------------------------------------------------------------ messages
func _handle(from: int, m: Dictionary) -> void:
	if not sessions.has(from):
		return
	var sess: Dictionary = sessions[from]
	match String(m.t):
		"hello":
			if int(m.get("v", 0)) != NetProto.VERSION:
				send(from, {"t": "error", "text": "Version mismatch: server %d, client %d. Use the same game version." % [NetProto.VERSION, int(m.get("v", 0))]})
				_kick_later(from)
				return
			send(from, {"t": "hello_ok", "test": test_mode})
			return
		"auth_salt": _auth_salt(from, m)
		"auth_register": _auth_register(from, m)
		"auth_login": _auth_login(from, m)
	if String(sess.user) == "":
		return
	if not players.has(from):
		match String(m.t):
			"chars": send(from, {"t": "chars", "list": db.roster(sess.user)})
			"name_check":
				# asked from the character screen before creating: the same rules as creating
				var nm := String(m.get("name", "")).strip_edges().left(32)
				var why := db.name_problem(nm)
				send(from, {"t": "name_ok", "name": nm, "ok": why == "", "msg": why})
			"char_create":
				var r := db.create_character(sess.user, m.get("app", {}) if m.get("app") is Dictionary else {}, String(m.get("name", "")))
				send(from, {"t": "char_created", "ok": r.ok, "msg": r.get("msg", ""), "id": String(r.char.id) if r.ok else "", "list": db.roster(sess.user)})
			"char_delete":
				db.delete_character(sess.user, String(m.get("id", "")))
				send(from, {"t": "chars", "list": db.roster(sess.user)})
			"enter": _enter_world(from, String(m.get("id", "")))
		return
	var p := _proxy(from)
	match String(m.t):
		"leave_world":
			_leave_world(from, false)
			send(from, {"t": "chars", "list": db.roster(sess.user)})
		"pos":
			if m.get("p") is Vector3 and p:
				if not p.net_move(m.p, float(m.get("r", 0.0))):
					send(from, {"t": "pos_fix", "p": p.global_position})
				players[from].anim = String(m.get("a", "Idle")).left(32)
		"attack":
			var mon := _monster(int(m.get("m", -1)))
			if p and mon:
				p.net_attack(mon)
		"stop":
			if p:
				p.net_stop()
		"skill":
			if p:
				p.net_skill(String(m.get("id", "")), _monster(int(m.get("m", -1))))
		"act": _act(from, m)
		"alch": _alchemy(from, m)
		"tp": _teleport(from, m)
		"chat":
			var text := String(m.get("text", "")).strip_edges().left(200)
			if text != "":
				send_all({"t": "chat", "from": players[from].name, "text": text, "ch": "local"})
		"party_invite": _party_invite(from, m)
		"party_answer": _party_answer(from, bool(m.get("yes", false)))
		"party_leave": _leave_party(from, false)
		"party_kick": _party_kick(from, int(m.get("id", 0)))
		"party_loot": _party_loot(from, String(m.get("mode", "")))
		"trade_request": _trade_request(from, m)
		"trade_answer": _trade_answer(from, bool(m.get("yes", false)))
		"trade_lock": _trade_lock(from)
		"trade_confirm": _trade_confirm(from)
		"trade_cancel": _cancel_trade_of(from, "%s cancelled the trade." % players[from].name)


func _monster(i: int) -> Monster:
	if not world or i < 0 or i >= world.monsters.size():
		return null
	return world.monsters[i]


## Drop a refused peer a moment later, so its error message is delivered first.
func _kick_later(id: int) -> void:
	await get_tree().create_timer(0.4).timeout
	if peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED and sessions.has(id):
		peer.disconnect_peer(id)


# ------------------------------------------------------------------ accounts
func _auth_salt(from: int, m: Dictionary) -> void:
	var sess: Dictionary = sessions[from]
	var u := String(m.get("user", "")).strip_edges().to_lower()
	if bool(m.get("new", false)):
		sess.new_salt = Auth.random_hex(16)
		send(from, {"t": "salt", "user": u, "salt": sess.new_salt, "nonce": "", "new": true})
		return
	var salt: String
	if db.has(u):
		salt = String(db.accounts[u].salt)
	else:
		# an unknown account gets a made-up (but stable) salt: no hint it does not exist
		var ctx := HashingContext.new()
		ctx.start(HashingContext.HASH_SHA256)
		ctx.update((_secret + u).to_utf8_buffer())
		salt = ctx.finish().hex_encode().left(32)
	sess.nonce = Auth.random_hex(16)
	sess.login_user = u
	send(from, {"t": "salt", "user": u, "salt": salt, "nonce": sess.nonce, "new": false})


func _auth_register(from: int, m: Dictionary) -> void:
	var sess: Dictionary = sessions[from]
	var u := String(m.get("user", "")).strip_edges().to_lower()
	if String(sess.new_salt) == "":
		send(from, {"t": "auth_fail", "text": "Ask for a salt first."})
		return
	var err := db.create(u, String(sess.new_salt), String(m.get("verifier", "")))
	sess.new_salt = ""
	if err != "":
		send(from, {"t": "auth_fail", "text": err})
		return
	_log("account %s created" % u)
	_logged_in(from, u)


func _auth_login(from: int, m: Dictionary) -> void:
	var sess: Dictionary = sessions[from]
	var u := String(sess.login_user)
	var nonce := String(sess.nonce)
	sess.nonce = ""                     # one try per challenge
	var now := Time.get_unix_time_from_system()
	var f: Array = _fails.get(u, [0, 0.0])
	if now < float(f[1]):
		send(from, {"t": "auth_fail", "text": "Too many failed attempts. Try again in %ds." % ceili(float(f[1]) - now)})
		return
	var ok := nonce != "" and db.has(u) and Auth.same(Auth.proof(String(db.accounts[u].verifier), nonce), String(m.get("proof", "")))
	if not ok:
		f[0] = int(f[0]) + 1
		if int(f[0]) >= LOCK_FAILS:
			f = [0, now + LOCK_SEC]
		_fails[u] = f
		send(from, {"t": "auth_fail", "text": "Invalid account ID or password."})
		return
	_fails.erase(u)
	# one session per account: an older connection is closed
	for id in sessions.keys():
		if id != from and String(sessions[id].user) == u:
			if players.has(id):
				_leave_world(id, true)
			send(id, {"t": "error", "text": "This account logged in from another place."})
			sessions[id].user = ""
			_kick_later(id)
	_logged_in(from, u)


func _logged_in(from: int, u: String) -> void:
	sessions[from].user = u
	if db.use_test_roster(u):
		_log("%s: the roster is the test character now (the characters it had are kept in backup/)" % u)
	send(from, {"t": "auth_ok", "user": u, "list": db.roster(u), "test": test_mode})
	_log("%s logged in" % u)


# ------------------------------------------------------------------ world
func _enter_world(from: int, cid: String) -> void:
	var u := String(sessions[from].user)
	var c := db.character(u, cid)
	if c.is_empty():
		send(from, {"t": "enter_fail", "text": "No such character."})
		return
	if not world:
		send(from, {"t": "enter_fail", "text": "This server has no world."})
		return
	var pos := Vector3(0, 0, 24)
	var yaw := PI
	var lp = c.get("last_pos")
	if lp is Array and lp.size() >= 4:
		pos = Vector3(float(lp[0]), float(lp[1]), float(lp[2]))
		yaw = float(lp[3])
	pos.y = maxf(pos.y, world.terrain.height_at(pos.x, pos.z) + 0.1)
	var p := Player.new()
	p.name = "Proxy_%d" % from
	world.add_child(p)
	p.setup_proxy(world.terrain, c, pos, yaw, from, world.npcs)
	p.kill_hook = _kill_hook
	p.trade_hook = _trade_hook
	p.message.connect(func(text: String, col: Color):
		if not _quiet:
			send(from, {"t": "msg", "text": text, "col": col.to_html()}))
	p.floating.connect(func(at: Vector3, text: String, col: Color):
		send(from, {"t": "float", "p": at, "text": text, "col": col.to_html()}, false))
	players[from] = {"name": String(c.name), "user": u, "char": c, "proxy": p, "party": 0, "anim": "Idle",
		"ack": 0, "csig": 0, "lsig": hash(JSON.stringify([_look(c), c.level])), "me": [p.hp, p.mp, false], "dirty": false}
	var others: Array = []
	for id in players:
		if id != from:
			others.append(_public(id))
	var dl: Array = []
	for did in drops:
		var d: Drop = drops[did]
		if is_instance_valid(d) and d.is_in_group("drops"):
			dl.append([did, d.key, d.amount, d.global_position])
	send(from, {"t": "enter_ok", "id": from, "char": c, "pos": p.global_position, "yaw": yaw, "players": others,
		"test": test_mode, "monsters": world.monsters.size(), "drops": dl, "alch": _alch().cfg()})
	send_all({"t": "join", "player": _public(from)}, from)
	_log("%s (%s) entered the world, %d playing" % [c.name, u, players.size()])


func _leave_world(id: int, offline: bool) -> void:
	if not players.has(id):
		return
	_cancel_trade_of(id, "%s left." % players[id].name)
	_leave_party(id, true)
	invites.erase(id)
	trade_req.erase(id)
	_store(id)
	var p := _proxy(id)
	if p:
		for k in p.pets.keys():
			if is_instance_valid(p.pets[k]):
				p.pets[k].queue_free()
		p.queue_free()
	_log("%s left the world%s" % [players[id].name, " (offline)" if offline else ""])
	players.erase(id)
	send_all({"t": "leave", "id": id})


# ------------------------------------------------------------------ actions
func _act(from: int, m: Dictionary) -> void:
	var p := _proxy(from)
	if not p:
		return
	var op := String(m.get("op", ""))
	var a: Array = m.a if m.get("a") is Array else []
	players[from].ack = maxi(int(players[from].ack), int(m.get("seq", 0)))
	players[from].dirty = true
	if op.begins_with("t_"):
		# trade goods only move while a trade is open and this side is unlocked
		if not trade_of.has(from) or trades[trade_of[from]].lock[from]:
			return
	_quiet = true
	p.apply_act(op, a)
	_quiet = false


# ------------------------------------------------------------------ city teleport
## A journey by a city's teleporter (TeleportDatabase): the server checks that
## the player stands at a teleporter, the route and the gold, takes the fee and
## moves its copy of the player; the character is saved at once. The client
## only plays the journey with the answer (tp_result: ok, pos, yaw, msg).
func _teleport(from: int, m: Dictionary) -> void:
	var p := _proxy(from)
	if not p:
		return
	var pl: Dictionary = players[from]
	var rid := int(m.get("rid", 0)) if m.get("rid") is int or m.get("rid") is float else 0
	var now := Time.get_ticks_msec() / 1000.0
	var res: Dictionary
	if trade_of.has(from):
		res = {"ok": false, "msg": "Finish the trade first.", "error": "busy"}
	elif now < float(pl.get("tp_t", 0.0)) + 1.0:
		res = {"ok": false, "msg": "Please wait a moment.", "error": "busy"}
	else:
		pl.tp_t = now
		res = p.city_teleport(String(m.get("to", "")))
	if res.ok:
		_store(from)                 # saved now: paid and moved survive a disconnect
		pl.dirty = true
		_sync_characters()
		_log("teleport: %s/%s %s -> %s (%d gold)" % [String(pl.user), String(pl.name), String(res.from), String(res.to), int(res.fee)])
	send(from, {"t": "tp_result", "rid": rid, "res": res})


# ------------------------------------------------------------------ alchemy
## One alchemy attempt. The server alone rolls (Alchemy.secure_roll) and
## changes its own copy of the character; checks, materials and the piece
## change in one step (Alchemy.resolve validates everything again and
## changes nothing when a check fails). Rate-limited per player; the
## character is saved at once so a disconnect cannot undo or repeat it.
const ALCH_LOG := "user://logs/alchemy.log"


func _alchemy(from: int, m: Dictionary) -> void:
	var p := _proxy(from)
	if not p:
		return
	var pl: Dictionary = players[from]
	var rid := int(m.get("rid", 0)) if m.get("rid") is int or m.get("rid") is float else 0
	var now := Time.get_ticks_msec() / 1000.0
	var gap := float(_alch().cfg().get("request_cooldown", 0.6))
	if now < float(pl.get("alch_t", 0.0)) + gap or trade_of.has(from):
		var why := "Please wait a moment." if not trade_of.has(from) else "Finish the trade first."
		send(from, {"t": "alch_result", "rid": rid, "res": {"ok": false, "msg": why}})
		return
	pl.alch_t = now
	var req: Dictionary = _alch().clean(m.get("r"))
	var before: Dictionary = _alch().piece(pl.char, int(req.get("idx", -1))).duplicate(true)
	var res := p.net_alchemy(req)
	if res.ok:
		_store(from)                 # saved now: the result survives a disconnect
		pl.dirty = true
		_sync_characters()           # the new bag goes out before the result
		_alch_log(pl, before, res)
	send(from, {"t": "alch_result", "rid": rid, "res": res})


func _alch_log(pl: Dictionary, before: Dictionary, res: Dictionary) -> void:
	var line := "%s %s/%s %s %s +%d->+%d rate=%.1f roll=%.2f %s%s%s" % [Time.get_datetime_string_from_system(), String(pl.user), String(pl.name),
		String(res.tab), String(before.get("key", "?")), int(res.get("plus_from", 0)), int(res.get("plus_to", 0)), float(res.rate), float(res.roll),
		"SUCCESS" if res.success else "FAIL", " DESTROYED" if res.get("destroyed", false) else "",
		(" %s=%d" % [String(res.opt), int(res.total)]) if res.has("opt") else ""]
	_log("alchemy: " + line)
	DirAccess.make_dir_recursive_absolute("user://logs")
	var f := FileAccess.open(ALCH_LOG, FileAccess.READ_WRITE if FileAccess.file_exists(ALCH_LOG) else FileAccess.WRITE)
	if f:
		f.seek_end()
		f.store_line(line)


func _trade_hook(p: Player) -> void:
	var id := p.net_id
	if not trade_of.has(id):
		return
	var tr: Dictionary = trades[trade_of[id]]
	tr.offer[id] = TradeLogic.offer(p.c)
	for x in [tr.a, tr.b]:
		tr.lock[x] = false
		tr.ok[x] = false
	_send_trade(trade_of[id])


# ------------------------------------------------------------------ kills, exp, loot
func _on_monster_died(m: Monster) -> void:
	var k = m.last_hit_by
	if k is Player and is_instance_valid(k) and k.proxy and players.has(k.net_id):
		k.on_monster_died(m)


## The killer's party members near the kill share the exp (+10 % per extra
## member); with round-robin loot the drops go in turn into their bags.
func _kill_hook(p: Player, m: Monster, gain: int, gold: int, items: Array) -> void:
	var id := p.net_id
	var pid: int = players[id].party if players.has(id) else 0
	var near: Array = [p]
	if pid != 0 and parties.has(pid):
		for mid in parties[pid].members:
			var q := _proxy(mid)
			if q and q != p and not q.is_dead() and q.global_position.distance_to(m.global_position) <= NetProto.SHARE_RANGE:
				near.append(q)
	var each := NetProto.share_exp(gain, near.size())
	for q: Player in near:
		var what := "%s defeated" % m.def.name
		if q != p:
			what += " (by %s)" % p.c.name
		if near.size() > 1:
			what += " · party ×%d" % near.size()
		q.gain_exp(each, what)
	if pid != 0 and parties.has(pid) and parties[pid].loot == "round_robin" and near.size() > 1:
		var pt: Dictionary = parties[pid]
		var per := gold / near.size()
		var rest := gold - per * near.size()
		var got := {}
		for q: Player in near:
			got[q] = PackedStringArray()
			var g := per + (rest if q == p else 0)
			if g > 0:
				Economy.earn(q.c, g)
				got[q].append("%s gold" % Economy.fmt(g))
		for it in items:
			var q: Player = near[int(pt.rr) % near.size()]
			pt.rr = int(pt.rr) + 1
			var left := Items.add(q.c, String(it[0]), int(it[1]))
			if left > 0:
				_spawn_owned(q, q.global_position, 0, [[String(it[0]), left]])
			got[q].append("%s ×%d" % [Items.item(String(it[0])).get("name", it[0]), int(it[1])])
		for q: Player in near:
			if not got[q].is_empty():
				q.message.emit("Party loot (%s): %s" % [m.def.name, ", ".join(got[q])], UI.GREEN)
			q.changed.emit()
		return
	_spawn_owned(p, m.global_position, gold, items)


## Drops that only `p` (and their party) may pick up for the first 30 s.
func _spawn_owned(p: Player, at: Vector3, gold: int, items: Array) -> void:
	_owners = [p.net_id]
	var pid: int = players[p.net_id].party if players.has(p.net_id) else 0
	if pid != 0 and parties.has(pid):
		_owners = parties[pid].members.duplicate()
	_owners_ms = Time.get_ticks_msec() + 30000
	p.spawn_drops(at, gold, items)
	_owners = []


func _on_world_child(n: Node) -> void:
	if not n is Drop:
		return
	var d: Drop = n
	var id := _next_drop
	_next_drop += 1
	d.set_meta("net_id", id)
	if not _owners.is_empty():
		d.set_meta("owners", _owners.duplicate())
		d.set_meta("owners_until", _owners_ms)
	drops[id] = d
	d.picked.connect(func(to: Vector3): send_all({"t": "drop_take", "id": id, "to": to}))
	d.tree_exiting.connect(func():
		drops.erase(id)
		send_all({"t": "drop_del", "id": id}))
	_announce_drop.call_deferred(id)


func _announce_drop(id: int) -> void:
	var d: Drop = drops.get(id)
	if d and is_instance_valid(d):
		send_all({"t": "drop_add", "id": id, "k": d.key, "n": d.amount, "p": d.global_position})


# ------------------------------------------------------------------ party
func _send_party(pid: int) -> void:
	if not parties.has(pid):
		return
	var pt: Dictionary = parties[pid]
	var list: Array = []
	for id in pt.members:
		var p := _proxy(id)
		if not p:
			continue
		list.append({"id": id, "name": players[id].name, "level": int(p.c.level), "arch": String(p.c.archetype),
			"hp": p.hp, "maxhp": int(p.stats.maxHP), "mp": p.mp, "maxmp": int(p.stats.maxMP), "pos": p.global_position})
	for id in pt.members:
		send(id, {"t": "party", "party": pid, "leader": pt.leader, "loot": pt.loot, "members": list})


func _party_invite(from: int, m: Dictionary) -> void:
	var to := int(m.get("id", 0))
	if to == 0 and m.has("name"):
		to = _find(String(m.name))
	if not players.has(to) or to == from:
		info(from, "No such player online.")
		return
	var pid: int = players[from].party
	if pid != 0 and parties[pid].leader != from:
		info(from, "Only the party leader can invite.")
		return
	if pid != 0 and parties[pid].members.size() >= NetProto.PARTY_MAX:
		info(from, "The party is full (%d)." % NetProto.PARTY_MAX)
		return
	if players[to].party != 0:
		info(from, "%s is already in a party." % players[to].name)
		return
	if invites.has(to):
		info(from, "%s is answering another invitation." % players[to].name)
		return
	invites[to] = {"from": from, "time": Time.get_ticks_msec()}
	send(to, {"t": "party_invite", "from": from, "name": players[from].name})
	info(from, "Invitation sent to %s." % players[to].name)


func _party_answer(from: int, yes: bool) -> void:
	if not invites.has(from):
		return
	var inv: Dictionary = invites[from]
	invites.erase(from)
	var leader: int = inv.from
	if not players.has(leader):
		info(from, "The inviting player went offline.")
		return
	if not yes:
		info(leader, "%s declined the invitation." % players[from].name)
		return
	var pid: int = players[leader].party
	if pid == 0:
		pid = _next_party
		_next_party += 1
		parties[pid] = {"leader": leader, "members": [leader], "loot": "round_robin", "rr": 0}
		players[leader].party = pid
	if parties[pid].members.size() >= NetProto.PARTY_MAX:
		info(from, "The party is full.")
		return
	if players[from].party != 0:
		return
	parties[pid].members.append(from)
	players[from].party = pid
	for id in parties[pid].members:
		info(id, "%s joined the party." % players[from].name)
	_send_party(pid)


func _leave_party(id: int, offline: bool) -> void:
	if not players.has(id):
		return
	var pid: int = players[id].party
	if pid == 0 or not parties.has(pid):
		return
	var pt: Dictionary = parties[pid]
	pt.members.erase(id)
	players[id].party = 0
	if not offline:
		send(id, {"t": "party", "party": 0, "leader": 0, "loot": "", "members": []})
	for mm in pt.members:
		info(mm, "%s %s the party." % [players[id].name, "went offline and left" if offline else "left"])
	if pt.members.size() <= 1:
		for mm in pt.members:
			players[mm].party = 0
			send(mm, {"t": "party", "party": 0, "leader": 0, "loot": "", "members": []})
			info(mm, "The party was disbanded.")
		parties.erase(pid)
		return
	if pt.leader == id:
		pt.leader = pt.members[0]
		for mm in pt.members:
			info(mm, "%s now leads the party." % players[pt.leader].name)
	_send_party(pid)


func _party_kick(from: int, id: int) -> void:
	var pid: int = players[from].party
	if pid == 0 or parties[pid].leader != from or not id in parties[pid].members or id == from:
		return
	info(id, "You were removed from the party.")
	_leave_party(id, false)


func _party_loot(from: int, mode: String) -> void:
	var pid: int = players[from].party
	if pid == 0 or parties[pid].leader != from or not mode in ["round_robin", "free"]:
		return
	parties[pid].loot = mode
	for mm in parties[pid].members:
		info(mm, "Loot: %s." % ("round robin (shared in turn)" if mode == "round_robin" else "free for all (the killer's drops)"))
	_send_party(pid)


# ------------------------------------------------------------------ trade
func _trade_request(from: int, m: Dictionary) -> void:
	var to := int(m.get("id", 0))
	if to == 0 and m.has("name"):
		to = _find(String(m.name))
	if not players.has(to) or to == from:
		info(from, "No such player online.")
		return
	if trade_of.has(from) or trade_of.has(to):
		info(from, "%s is already trading." % (players[to].name if trade_of.has(to) else "You are"))
		return
	if _proxy(from).global_position.distance_to(_proxy(to).global_position) > 12.0:
		info(from, "%s is too far away to trade (stand within 12 m)." % players[to].name)
		return
	trade_req[to] = {"from": from, "time": Time.get_ticks_msec()}
	send(to, {"t": "trade_request", "from": from, "name": players[from].name})
	info(from, "Trade request sent to %s." % players[to].name)


func _trade_answer(from: int, yes: bool) -> void:
	if not trade_req.has(from):
		return
	var a: int = trade_req[from].from
	trade_req.erase(from)
	if not players.has(a):
		return
	if not yes:
		info(a, "%s declined the trade." % players[from].name)
		return
	if trade_of.has(a) or trade_of.has(from):
		return
	var tid := _next_trade
	_next_trade += 1
	# leftovers of an older trade go back first
	for id in [a, from]:
		TradeLogic.restore(_proxy(id).c)
	trades[tid] = {"a": a, "b": from, "offer": {a: {"items": [], "gold": 0}, from: {"items": [], "gold": 0}},
		"lock": {a: false, from: false}, "ok": {a: false, from: false}}
	trade_of[a] = tid
	trade_of[from] = tid
	for id in [a, from]:
		var other: int = from if id == a else a
		players[id].dirty = true
		send(id, {"t": "trade_open", "trade": tid, "with": other, "name": players[other].name})
	_send_trade(tid)


func _send_trade(tid: int) -> void:
	var tr: Dictionary = trades[tid]
	for id in [tr.a, tr.b]:
		var other: int = tr.b if id == tr.a else tr.a
		send(id, {"t": "trade_state", "trade": tid, "mine": tr.offer[id], "theirs": tr.offer[other],
			"my_lock": tr.lock[id], "their_lock": tr.lock[other], "my_ok": tr.ok[id], "their_ok": tr.ok[other]})


func _trade_lock(from: int) -> void:
	if not trade_of.has(from):
		return
	var tr: Dictionary = trades[trade_of[from]]
	tr.lock[from] = not tr.lock[from]
	for id in [tr.a, tr.b]:
		tr.ok[id] = false
	_send_trade(trade_of[from])


func _trade_confirm(from: int) -> void:
	if not trade_of.has(from):
		return
	var tid: int = trade_of[from]
	var tr: Dictionary = trades[tid]
	if not (tr.lock[tr.a] and tr.lock[tr.b]):
		info(from, "Both offers must be locked first.")
		return
	tr.ok[from] = true
	if not (tr.ok[tr.a] and tr.ok[tr.b]):
		_send_trade(tid)
		return
	var pa := _proxy(tr.a)
	var pb := _proxy(tr.b)
	# the goods are the escrows the server holds, never what a client says
	var oa := TradeLogic.offer(pa.c)
	var ob := TradeLogic.offer(pb.c)
	for x in [[pa, ob], [pb, oa]]:
		if x[1].items.size() > Items.free_slots(x[0].c):
			for id in [tr.a, tr.b]:
				info(id, "%s has no room for the items." % x[0].c.name)
				tr.ok[id] = false
			_send_trade(tid)
			return
	var left_a := TradeLogic.complete(pa.c, ob)
	var left_b := TradeLogic.complete(pb.c, oa)
	for x in [[pa, left_a], [pb, left_b]]:
		for it in x[1]:
			_spawn_owned(x[0], x[0].global_position, 0, [[String(it.key), int(it.n)]])
	send(tr.a, {"t": "trade_done", "trade": tid, "give": oa, "get": ob, "with": players[tr.b].name})
	send(tr.b, {"t": "trade_done", "trade": tid, "give": ob, "get": oa, "with": players[tr.a].name})
	_log("trade %d done: %s <-> %s" % [tid, players[tr.a].name, players[tr.b].name])
	_close_trade(tid)
	for id in [tr.a, tr.b]:
		players[id].dirty = true
		_store(id)


func _cancel_trade_of(id: int, why: String) -> void:
	if not trade_of.has(id):
		return
	var tid: int = trade_of[id]
	var tr: Dictionary = trades[tid]
	for x in [tr.a, tr.b]:
		var p := _proxy(x)
		if p:
			for it in TradeLogic.restore(p.c):
				_spawn_owned(p, p.global_position, 0, [[String(it.key), int(it.n)]])
			players[x].dirty = true
		send(x, {"t": "trade_cancel", "trade": tid, "text": why})
	_close_trade(tid)


func _close_trade(tid: int) -> void:
	var tr: Dictionary = trades[tid]
	trade_of.erase(tr.a)
	trade_of.erase(tr.b)
	trades.erase(tid)


## The alchemy rules (class Alchemy), loaded on first use: naming the class
## here would compile the item rules, which need the Game autoload, before
## that autoload exists when a test script loads this file.
static func _alch() -> GDScript:
	return load("res://scripts/logic/alchemy.gd")
