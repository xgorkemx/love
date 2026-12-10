class_name NetClient
extends Node
## The client side of the game server. The realm screen connects (or the
## command line `--connect=HOST`), then the player signs in to their server
## account (the password never leaves this PC, see Auth), picks or creates a
## character the server stores, and enters the world. In the world it carries
## what the player does to the server and the server's answers back: own
## HP / MP, character updates, monsters, drops, other players, party, trade.
## One instance lives under the scene tree root (NetClient.get_or_make()).

signal status_changed(text: String)
signal players_changed
signal party_changed
signal party_invited(from: int, name: String)
signal trade_requested(from: int, name: String)
signal trade_opened(with: int, name: String)
signal trade_state(state: Dictionary)
signal trade_closed(text: String)
signal trade_done(msg: Dictionary)
signal info(text: String)
signal server_ready(test_mode: bool)
signal authed(user: String, roster: Array)
signal auth_failed(text: String)
signal roster(list: Array)
signal char_created(ok: bool, text: String, id: String)
signal entered(msg: Dictionary)
signal enter_failed(text: String)
signal me(hp: int, mp: int, dead: bool)
signal pos_fix(pos: Vector3)
signal char_sync(c: Dictionary, ack: int)
signal alchemy_result(res: Dictionary)
signal teleport_result(res: Dictionary)
signal monsters(list: Array)
signal server_msg(text: String, col: Color)
signal server_float(at: Vector3, text: String, col: Color)
signal drop_added(id: int, key: String, n: int, pos: Vector3)
signal drop_taken(id: int, to: Vector3)
signal drop_gone(id: int)
signal look_changed(id: int)
signal chat(from: String, text: String)

var peer: ENetMultiplayerPeer
var my_id := 0
var connected := false
var server_ok := false          # the server answered hello
var user := ""               # signed-in server account ("" = not yet)
var in_world := false
var test_mode := false
var _auth := {}              # pending sign-in: {user, pw, new} (cleared at once)
var host := ""
var players := {}            # id -> {name, level, arch, look, pos, yaw, anim}
var party := {"party": 0, "leader": 0, "loot": "", "members": []}
var trade := {}              # {trade, with, name, state}
var _pending_invite := {}
var _hello := {}
var _pos_t := 0.0
var status := "Offline"


static func get_or_make() -> NetClient:
	var tree := Engine.get_main_loop() as SceneTree
	var n := tree.root.get_node_or_null("NetClient")
	if n:
		return n
	var c := NetClient.new()
	c.name = "NetClient"
	c.process_mode = Node.PROCESS_MODE_ALWAYS
	tree.root.add_child(c)
	return c


## The client if one exists (never creates it).
static func peek() -> NetClient:
	var tree := Engine.get_main_loop() as SceneTree
	return tree.root.get_node_or_null("NetClient") as NetClient


static func address() -> String:
	for a in OS.get_cmdline_args() + OS.get_cmdline_user_args():
		if a.begins_with("--connect="):
			return a.trim_prefix("--connect=")
	return String(Settings.get_value("net", "address", ""))


func connect_to(addr: String, hello := {}) -> String:
	disconnect_now()
	addr = addr.strip_edges()
	if addr == "":
		return "No server address."
	var port := NetProto.PORT
	if addr.contains(":"):
		port = int(addr.get_slice(":", 1))
		addr = addr.get_slice(":", 0)
	peer = ENetMultiplayerPeer.new()
	var err := peer.create_client(addr, port, 2)
	if err != OK:
		peer = null
		_set_status("Cannot connect (error %d)." % err)
		return status
	host = "%s:%d" % [addr, port]
	_hello = hello
	_set_status("Connecting to %s…" % host)
	return ""


func disconnect_now() -> void:
	_alch().use_remote({})
	if peer:
		peer.close()
	peer = null
	connected = false
	server_ok = false
	user = ""
	in_world = false
	_auth = {}
	my_id = 0
	players.clear()
	party = {"party": 0, "leader": 0, "loot": "", "members": []}
	trade = {}
	_set_status("Offline")
	players_changed.emit()
	party_changed.emit()


func _set_status(s: String) -> void:
	status = s
	status_changed.emit(s)


func _online_status(announce := true) -> void:
	status = "Online: %s (%d other player%s)" % [host, players.size(), "" if players.size() == 1 else "s"]
	if announce:
		status_changed.emit(status)


## In the world on a server.
func is_online() -> bool:
	return connected and in_world and my_id != 0


func in_party() -> bool:
	return int(party.party) != 0


func is_leader() -> bool:
	return in_party() and int(party.leader) == my_id


func send(msg: Dictionary, reliable := true) -> void:
	if not peer or peer.get_connection_status() != MultiplayerPeer.CONNECTION_CONNECTED:
		return
	peer.set_target_peer(1)
	peer.set_transfer_channel(0 if reliable else 1)
	peer.set_transfer_mode(MultiplayerPeer.TRANSFER_MODE_RELIABLE if reliable else MultiplayerPeer.TRANSFER_MODE_UNRELIABLE_ORDERED)
	peer.put_packet(NetProto.encode(msg))


func _process(_dt: float) -> void:
	if not peer:
		return
	peer.poll()
	var st := peer.get_connection_status()
	if st == MultiplayerPeer.CONNECTION_CONNECTED and not connected:
		connected = true
		# loading the world blocks for a while on slow PCs: keep the link alive
		peer.get_peer(1).set_timeout(32, NetProto.TIMEOUT_MIN, NetProto.TIMEOUT_MAX)
		var h := _hello.duplicate()
		h.t = "hello"
		h.v = NetProto.VERSION
		send(h)
	elif st == MultiplayerPeer.CONNECTION_DISCONNECTED and (connected or status.begins_with("Connecting")):
		var was := connected
		disconnect_now()
		_set_status("Disconnected from the server." if was else "No answer from the server.")
		return
	while peer and peer.get_available_packet_count() > 0:
		var m := NetProto.decode(peer.get_packet())
		if not m.is_empty():
			_handle(m)


func _handle(m: Dictionary) -> void:
	match String(m.t):
		"hello_ok":
			server_ok = true
			test_mode = bool(m.get("test", false))
			_set_status("Connected to %s" % host)
			server_ready.emit(test_mode)
		"salt": _on_salt(m)
		"auth_ok":
			_auth = {}
			user = String(m.user)
			test_mode = bool(m.get("test", false))
			authed.emit(user, m.list)
		"auth_fail":
			_auth = {}
			auth_failed.emit(String(m.text))
		"chars":
			roster.emit(m.list)
		"char_created":
			roster.emit(m.list)
			char_created.emit(bool(m.ok), String(m.msg), String(m.id))
		"enter_ok":
			_alch().use_remote(m.get("alch", {}) if m.get("alch") is Dictionary else {})
			my_id = int(m.id)
			in_world = true
			test_mode = bool(m.get("test", false))
			players.clear()
			for p in m.players:
				players[int(p.id)] = p
			_online_status()
			entered.emit(m)
			players_changed.emit()
		"enter_fail":
			enter_failed.emit(String(m.text))
		"me":
			me.emit(int(m.hp), int(m.mp), bool(m.d))
		"pos_fix":
			pos_fix.emit(m.p)
		"csync":
			char_sync.emit(m.c, int(m.ack))
		"tp_result":
			teleport_result.emit(m.get("res", {}) if m.get("res") is Dictionary else {"ok": false, "msg": "No answer."})
		"alch_result":
			alchemy_result.emit(m.get("res", {}) if m.get("res") is Dictionary else {"ok": false, "msg": "No answer."})
		"mons":
			monsters.emit(m.list)
		"msg":
			server_msg.emit(String(m.text), Color.html(String(m.col)))
		"float":
			server_float.emit(m.p, String(m.text), Color.html(String(m.col)))
		"drop_add":
			drop_added.emit(int(m.id), String(m.k), int(m.n), m.p)
		"drop_take":
			drop_taken.emit(int(m.id), m.to)
		"drop_del":
			drop_gone.emit(int(m.id))
		"error":
			info.emit(String(m.text))
			_set_status(String(m.text))
		"join":
			players[int(m.player.id)] = m.player
			info.emit("%s came online." % m.player.name)
			_online_status(false)
			players_changed.emit()
		"leave":
			var id := int(m.id)
			if players.has(id):
				info.emit("%s went offline." % players[id].name)
			players.erase(id)
			_online_status(false)
			players_changed.emit()
		"pos":
			for e in m.list:
				var id := int(e[0])
				if players.has(id):
					players[id].pos = e[1]
					players[id].yaw = e[2]
					players[id].anim = e[3]
		"info":
			info.emit(String(m.text))
		"chat":
			chat.emit(String(m.from), String(m.text))
		"party":
			party = {"party": int(m.party), "leader": int(m.leader), "loot": String(m.loot), "members": m.members}
			party_changed.emit()
		"party_invite":
			_pending_invite = {"from": int(m.from), "name": String(m.name)}
			party_invited.emit(int(m.from), String(m.name))
		"look":
			var id := int(m.id)
			if players.has(id):
				players[id].look = m.look
				players[id].level = int(m.level)
				look_changed.emit(id)
		"trade_request":
			trade_requested.emit(int(m.from), String(m.name))
		"trade_open":
			trade = {"trade": int(m.trade), "with": int(m.with), "name": String(m.name), "state": {}}
			trade_opened.emit(int(m.with), String(m.name))
		"trade_state":
			if not trade.is_empty():
				trade.state = m
				trade_state.emit(m)
		"trade_cancel":
			trade = {}
			trade_closed.emit(String(m.get("text", "Trade cancelled.")))
		"trade_done":
			trade = {}
			trade_done.emit(m)


# ------------------------------------------------------------------ requests
func send_position(pos: Vector3, yaw: float, anim: String) -> void:
	send({"t": "pos", "p": pos, "r": yaw, "a": anim}, false)


# ------------------------------------------------------------------ account
## Sign in: the server sends the salt and a one-time nonce, we answer with a
## proof derived from the password (the password itself is never sent).
func login(u: String, pw: String) -> void:
	u = u.strip_edges().to_lower()
	_auth = {"user": u, "pw": pw, "new": false}
	send({"t": "auth_salt", "user": u})


## Create an account: the server picks a salt, we send only the verifier.
func register(u: String, pw: String) -> void:
	u = u.strip_edges().to_lower()
	_auth = {"user": u, "pw": pw, "new": true}
	send({"t": "auth_salt", "user": u, "new": true})


func _on_salt(m: Dictionary) -> void:
	if _auth.is_empty() or String(m.user) != String(_auth.user) or bool(m.new) != bool(_auth.new):
		return
	var v := Auth.verifier(String(_auth.user), String(_auth.pw), String(m.salt))
	_auth.pw = ""                       # not kept in memory any longer
	if bool(m.new):
		send({"t": "auth_register", "user": String(_auth.user), "verifier": v})
	else:
		send({"t": "auth_login", "proof": Auth.proof(v, String(m.nonce))})


func list_characters() -> void:
	send({"t": "chars"})


func create_character(app: Dictionary, n: String) -> void:
	send({"t": "char_create", "app": app, "name": n})


func delete_character(id: String) -> void:
	send({"t": "char_delete", "id": id})


func enter(id: String) -> void:
	send({"t": "enter", "id": id})


func leave_world() -> void:
	_alch().use_remote({})
	if in_world:
		send({"t": "leave_world"})
	in_world = false
	players.clear()
	party = {"party": 0, "leader": 0, "loot": "", "members": []}
	trade = {}


func invite(id: int) -> void:
	send({"t": "party_invite", "id": id})


func invite_name(n: String) -> void:
	send({"t": "party_invite", "name": n})


func answer_invite(yes: bool) -> void:
	send({"t": "party_answer", "yes": yes})
	_pending_invite = {}


func leave_party() -> void:
	send({"t": "party_leave"})


func kick(id: int) -> void:
	send({"t": "party_kick", "id": id})


func set_loot(mode: String) -> void:
	send({"t": "party_loot", "mode": mode})


func request_trade(id: int) -> void:
	send({"t": "trade_request", "id": id})


func request_trade_name(n: String) -> void:
	send({"t": "trade_request", "name": n})


func answer_trade(yes: bool) -> void:
	send({"t": "trade_answer", "yes": yes})


func trade_lock() -> void:
	send({"t": "trade_lock"})


func trade_confirm() -> void:
	send({"t": "trade_confirm"})


func trade_cancel() -> void:
	send({"t": "trade_cancel"})


## The alchemy rules (class Alchemy), loaded on first use: naming the class
## here would compile the item rules, which need the Game autoload, before
## that autoload exists when a test script loads this file.
static func _alch() -> GDScript:
	return load("res://scripts/logic/alchemy.gd")
