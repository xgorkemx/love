class_name NetClient
extends Node
## The client side of the game server: connects (Settings → Network, or the
## command line `--connect=HOST`), sends this player's position and stats,
## shows the other players, and carries the party and trade messages.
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
signal exp_shared(msg: Dictionary)
signal loot_received(msg: Dictionary)
signal loot_free(kid: int)
signal look_changed(id: int)
signal chat(from: String, text: String)

var peer: ENetMultiplayerPeer
var my_id := 0
var connected := false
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


func connect_to(addr: String, hello: Dictionary) -> String:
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
	if peer:
		peer.close()
	peer = null
	connected = false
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


func is_online() -> bool:
	return connected and my_id != 0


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
		"welcome":
			my_id = int(m.id)
			players.clear()
			for p in m.players:
				players[int(p.id)] = p
			_online_status()
			players_changed.emit()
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
		"exp_share":
			exp_shared.emit(m)
		"loot":
			loot_received.emit(m)
		"loot_free":
			loot_free.emit(int(m.get("kid", 0)))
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


func send_stats(d: Dictionary) -> void:
	var m := d.duplicate()
	m.t = "stats"
	send(m)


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


func report_kill(key: String, name: String, exp: int, pos: Vector3, gold: int, items: Array, kid := 0) -> void:
	send({"t": "kill", "key": key, "name": name, "exp": exp, "pos": pos, "gold": gold, "items": items, "kid": kid})


func request_trade(id: int) -> void:
	send({"t": "trade_request", "id": id})


func request_trade_name(n: String) -> void:
	send({"t": "trade_request", "name": n})


func answer_trade(yes: bool) -> void:
	send({"t": "trade_answer", "yes": yes})


func trade_offer(items: Array, gold: int) -> void:
	send({"t": "trade_offer", "items": items, "gold": gold})


func trade_lock(free_slots: int) -> void:
	send({"t": "trade_lock", "free": free_slots})


func trade_confirm() -> void:
	send({"t": "trade_confirm"})


func trade_cancel() -> void:
	send({"t": "trade_cancel"})
