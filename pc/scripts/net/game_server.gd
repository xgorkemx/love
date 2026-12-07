class_name GameServer
extends Node
## The dedicated game server: `JadeCaravan.exe --server` (or `godot --headless
## --path pc -- --server`). Holds the truth about who is online and where they
## are, the parties (max 8), exp and loot sharing inside a party, and every
## trade between two players. Clients never change each other directly: they
## ask the server, the server checks and tells everyone involved.
##
## The world simulation (monsters) still runs on each player's PC; the server
## decides how a kill's exp and loot are shared in a party.

var peer := ENetMultiplayerPeer.new()
var players := {}          # peer id -> {name, level, arch, look, pos, yaw, anim, hp.., party, free}
var parties := {}          # party id -> {leader, members: [peer ids], loot: "round_robin"|"free", rr: int}
var invites := {}          # invited peer id -> {from, party, time}
var trades := {}           # trade id -> {a, b, offer: {a: {...}, b: {...}}, lock: {a, b}, ok: {a, b}}
var trade_of := {}         # peer id -> trade id
var trade_req := {}        # requested peer id -> {from, time}
var _next_party := 1
var _next_trade := 1
var _pos_t := 0.0
var log_lines: Array[String] = []


func start(port := NetProto.PORT) -> int:
	var err := peer.create_server(port, NetProto.MAX_CLIENTS, 2)
	if err != OK:
		_log("cannot listen on UDP %d (error %d)" % [port, err])
		return err
	peer.peer_connected.connect(_on_connect)
	peer.peer_disconnected.connect(_on_disconnect)
	_log("Jade Caravan game server listening on UDP %d (protocol %d)" % [port, NetProto.VERSION])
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


# ------------------------------------------------------------------ sending
func send(to: int, msg: Dictionary, reliable := true) -> void:
	if not players.has(to) and msg.t != "welcome" and msg.t != "error":
		return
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


func _public(id: int) -> Dictionary:
	var p: Dictionary = players[id]
	return {"id": id, "name": p.name, "level": p.level, "arch": p.arch, "look": p.look,
		"pos": p.pos, "yaw": p.yaw, "anim": p.anim}


func _broadcast_positions() -> void:
	if players.size() < 2:
		return
	var list: Array = []
	for id in players:
		var p: Dictionary = players[id]
		list.append([id, p.pos, p.yaw, p.anim])
	for id in players:
		send(id, {"t": "pos", "list": list}, false)


# ------------------------------------------------------------------ connect
func _on_connect(id: int) -> void:
	_log("peer %d connected" % id)


func _on_disconnect(id: int) -> void:
	if not players.has(id):
		return
	_log("%s left" % players[id].name)
	_cancel_trade_of(id, "%s went offline." % players[id].name)
	_leave_party(id, true)
	players.erase(id)
	invites.erase(id)
	trade_req.erase(id)
	send_all({"t": "leave", "id": id})


func _find(name: String) -> int:
	for id in players:
		if String(players[id].name).to_lower() == name.to_lower():
			return id
	return 0


# ------------------------------------------------------------------ messages
func _handle(from: int, m: Dictionary) -> void:
	if m.t == "hello":
		_hello(from, m)
		return
	if not players.has(from):
		return
	match String(m.t):
		"pos":
			var p: Dictionary = players[from]
			if m.get("p") is Vector3:
				p.pos = m.p
			p.yaw = float(m.get("r", 0.0))
			p.anim = String(m.get("a", "Idle"))
		"stats":
			var p: Dictionary = players[from]
			for k in ["level", "hp", "maxhp", "mp", "maxmp", "free"]:
				if m.has(k):
					p[k] = int(m[k])
			if m.has("look") and m.look is Dictionary:
				p.look = m.look
			if m.has("look") or m.has("level"):
				send_all({"t": "look", "id": from, "look": p.look, "level": p.level}, from)
			if p.party != 0:
				_send_party(p.party)
		"chat":
			var text := String(m.get("text", "")).strip_edges().left(200)
			if text != "":
				send_all({"t": "chat", "from": players[from].name, "text": text, "ch": "local"})
		"party_invite": _party_invite(from, m)
		"party_answer": _party_answer(from, bool(m.get("yes", false)))
		"party_leave": _leave_party(from, false)
		"party_kick": _party_kick(from, int(m.get("id", 0)))
		"party_loot": _party_loot(from, String(m.get("mode", "")))
		"kill": _kill(from, m)
		"trade_request": _trade_request(from, m)
		"trade_answer": _trade_answer(from, bool(m.get("yes", false)))
		"trade_offer": _trade_offer(from, m)
		"trade_lock": _trade_lock(from, int(m.get("free", -1)))
		"trade_confirm": _trade_confirm(from)
		"trade_cancel": _cancel_trade_of(from, "%s cancelled the trade." % players[from].name)
		"trade_applied": pass


## Drop a refused peer a moment later, so its error message is delivered first.
func _kick_later(id: int) -> void:
	await get_tree().create_timer(0.4).timeout
	if peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED:
		peer.disconnect_peer(id)


func _hello(from: int, m: Dictionary) -> void:
	if int(m.get("v", 0)) != NetProto.VERSION:
		send(from, {"t": "error", "text": "Version mismatch: server %d, client %d." % [NetProto.VERSION, int(m.get("v", 0))]})
		_kick_later(from)
		return
	var name := String(m.get("name", "")).strip_edges().left(24)
	if name == "" or _find(name) != 0:
		send(from, {"t": "error", "text": "A character named \"%s\" is already online." % name})
		_kick_later(from)
		return
	players[from] = {"name": name, "level": int(m.get("level", 1)), "arch": String(m.get("arch", "western")),
		"look": m.get("look", {}) if m.get("look") is Dictionary else {}, "pos": m.get("pos", Vector3.ZERO) if m.get("pos") is Vector3 else Vector3.ZERO,
		"yaw": 0.0, "anim": "Idle", "hp": int(m.get("hp", 1)), "maxhp": int(m.get("maxhp", 1)),
		"mp": int(m.get("mp", 0)), "maxmp": int(m.get("maxmp", 1)), "party": 0, "free": int(m.get("free", 0))}
	var others: Array = []
	for id in players:
		if id != from:
			others.append(_public(id))
	send(from, {"t": "welcome", "id": from, "players": others})
	send_all({"t": "join", "player": _public(from)}, from)
	_log("%s joined (Lv %d %s), %d online" % [name, players[from].level, players[from].arch, players.size()])


# ------------------------------------------------------------------ party
func _party_members(pid: int) -> Array:
	return parties[pid].members if parties.has(pid) else []


func _send_party(pid: int) -> void:
	if not parties.has(pid):
		return
	var pt: Dictionary = parties[pid]
	var list: Array = []
	for id in pt.members:
		var p: Dictionary = players[id]
		list.append({"id": id, "name": p.name, "level": p.level, "arch": p.arch, "hp": p.hp, "maxhp": p.maxhp,
			"mp": p.mp, "maxmp": p.maxmp, "pos": p.pos})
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
	_log("party %d: %d members" % [pid, parties[pid].members.size()])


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
	for m in pt.members:
		info(m, "%s %s the party." % [players[id].name, "went offline and left" if offline else "left"])
	if pt.members.size() <= 1:
		# a party of one dissolves
		for m in pt.members:
			players[m].party = 0
			send(m, {"t": "party", "party": 0, "leader": 0, "loot": "", "members": []})
			info(m, "The party was disbanded.")
		parties.erase(pid)
		return
	if pt.leader == id:
		pt.leader = pt.members[0]
		for m in pt.members:
			info(m, "%s now leads the party." % players[pt.leader].name)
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
	for m in parties[pid].members:
		info(m, "Loot: %s." % ("round robin (shared in turn)" if mode == "round_robin" else "free for all (the killer's drops)"))
	_send_party(pid)


## A party member killed a monster. Exp is shared among the members in range
## (+10 % per extra member); with round-robin loot the items go in turn to
## the members in range and the gold is split.
func _kill(from: int, m: Dictionary) -> void:
	var pid: int = players[from].party
	var exp := clampi(int(m.get("exp", 0)), 0, 5_000_000)
	var pos: Vector3 = m.get("pos", players[from].pos) if m.get("pos") is Vector3 else players[from].pos
	var near: Array = [from]
	if pid != 0:
		near = []
		for id in parties[pid].members:
			if id == from or players[id].pos.distance_to(pos) <= NetProto.SHARE_RANGE:
				near.append(id)
	var each := NetProto.share_exp(exp, near.size())
	var mname := String(m.get("name", "a monster"))
	for id in near:
		send(id, {"t": "exp_share", "exp": each, "from": players[from].name, "monster": mname, "n": near.size(),
			"key": String(m.get("key", ""))})
	var kid := int(m.get("kid", 0))
	if pid == 0 or parties[pid].loot != "round_robin":
		send(from, {"t": "loot_free", "kid": kid})
		return
	var pt: Dictionary = parties[pid]
	var gold := clampi(int(m.get("gold", 0)), 0, 10_000_000)
	var per := gold / near.size()
	var rest := gold - per * near.size()
	var gets := {}
	for id in near:
		gets[id] = {"gold": per + (rest if id == from else 0), "items": []}
	for it in m.get("items", []):
		if not it is Array or it.size() < 2:
			continue
		var who: int = near[int(pt.rr) % near.size()]
		pt.rr = int(pt.rr) + 1
		gets[who].items.append([String(it[0]), clampi(int(it[1]), 1, 999)])
	for id in gets:
		send(id, {"t": "loot", "gold": gets[id].gold, "items": gets[id].items, "monster": mname,
			"killer": from, "kid": kid if id == from else 0})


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
	if players[from].pos.distance_to(players[to].pos) > 12.0:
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
	trades[tid] = {"a": a, "b": from, "offer": {a: _empty_offer(), from: _empty_offer()},
		"lock": {a: false, from: false}, "ok": {a: false, from: false}, "free": {a: 0, from: 0}}
	trade_of[a] = tid
	trade_of[from] = tid
	for id in [a, from]:
		var other: int = from if id == a else a
		send(id, {"t": "trade_open", "trade": tid, "with": other, "name": players[other].name})
	_send_trade(tid)


func _empty_offer() -> Dictionary:
	return {"items": [], "gold": 0}


func _send_trade(tid: int) -> void:
	var tr: Dictionary = trades[tid]
	for id in [tr.a, tr.b]:
		var other: int = tr.b if id == tr.a else tr.a
		send(id, {"t": "trade_state", "trade": tid, "mine": tr.offer[id], "theirs": tr.offer[other],
			"my_lock": tr.lock[id], "their_lock": tr.lock[other], "my_ok": tr.ok[id], "their_ok": tr.ok[other]})


func _trade_offer(from: int, m: Dictionary) -> void:
	if not trade_of.has(from):
		return
	var tr: Dictionary = trades[trade_of[from]]
	if tr.lock[from]:
		info(from, "Unlock your offer first.")
		return
	var items: Array = []
	for it in m.get("items", []):
		if it is Dictionary and it.has("key") and items.size() < NetProto.TRADE_SLOTS:
			items.append({"key": String(it.key), "n": clampi(int(it.get("n", 1)), 1, 999), "plus": clampi(int(it.get("plus", 0)), 0, 20)})
	tr.offer[from] = {"items": items, "gold": clampi(int(m.get("gold", 0)), 0, 2_000_000_000)}
	# any change of an offer unlocks both sides
	for id in [tr.a, tr.b]:
		tr.lock[id] = false
		tr.ok[id] = false
	_send_trade(trade_of[from])


func _trade_lock(from: int, free := -1) -> void:
	if not trade_of.has(from):
		return
	var tr: Dictionary = trades[trade_of[from]]
	tr.lock[from] = not tr.lock[from]
	tr.ok[from] = false
	tr.free[from] = free if free >= 0 else int(players[from].free)
	if not tr.lock[from]:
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
	# room in the bags (the clients reported their free slots when locking;
	# offered items already left the bag, into the trade escrow)
	for id in [tr.a, tr.b]:
		var other: int = tr.b if id == tr.a else tr.a
		var need: int = tr.offer[other].items.size()
		if need > int(tr.free[id]):
			for x in [tr.a, tr.b]:
				info(x, "%s has no room for the items." % players[id].name)
				tr.ok[x] = false
			_send_trade(tid)
			return
	for id in [tr.a, tr.b]:
		var other: int = tr.b if id == tr.a else tr.a
		send(id, {"t": "trade_done", "trade": tid, "give": tr.offer[id], "get": tr.offer[other], "with": players[other].name})
	_log("trade %d done: %s <-> %s" % [tid, players[tr.a].name, players[tr.b].name])
	_close_trade(tid)


func _cancel_trade_of(id: int, why: String) -> void:
	if not trade_of.has(id):
		return
	var tid: int = trade_of[id]
	var tr: Dictionary = trades[tid]
	for x in [tr.a, tr.b]:
		send(x, {"t": "trade_cancel", "trade": tid, "text": why})
	_close_trade(tid)


func _close_trade(tid: int) -> void:
	var tr: Dictionary = trades[tid]
	trade_of.erase(tr.a)
	trade_of.erase(tr.b)
	trades.erase(tid)
