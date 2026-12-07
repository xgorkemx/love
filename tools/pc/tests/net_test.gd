extends SceneTree
## Multiplayer test over real UDP (ENet on localhost): one GameServer and nine
## NetClients in this process. Covers joining, unique names, the party limit
## (8), leader rules, exp sharing in range, round-robin and free loot, kick /
## leave / leader hand-over, a full trade with escrow, trade refusals and
## disconnect clean-up. No save file is touched.
##   godot --headless --path pc -s ../tools/pc/tests/net_test.gd

const PORT := 24631
var fails := 0
var passes := 0
var server: GameServer
var cl: Array = []                 # NetClient
var IT = null                      # Items / TradeLogic loaded at run time (they use autoloads)
var TL = null
var got := {}                      # client index -> Array of received messages (by signal)


func _initialize() -> void:
	_go.call_deferred()


func check(n: int, what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  #%d %s %s" % ["PASS" if ok else "FAIL", n, what, info])


func pump(frames := 6) -> void:
	for i in frames:
		await process_frame


func until(cond: Callable, max_frames := 300) -> bool:
	for i in max_frames:
		if cond.call():
			return true
		await process_frame
	return cond.call()


func _client(i: int, name: String, pos: Vector3) -> NetClient:
	var c := NetClient.new()
	c.name = "Client%d" % i
	root.add_child(c)
	got[i] = []
	c.exp_shared.connect(func(m): got[i].append(["exp", m]))
	c.loot_received.connect(func(m): got[i].append(["loot", m]))
	c.loot_free.connect(func(k): got[i].append(["free", k]))
	c.info.connect(func(t): got[i].append(["info", t]))
	c.party_invited.connect(func(_f, n): got[i].append(["invite", n]))
	c.trade_requested.connect(func(_f, n): got[i].append(["treq", n]))
	c.trade_done.connect(func(m): got[i].append(["tdone", m]))
	c.trade_closed.connect(func(t): got[i].append(["tclosed", t]))
	c.connect_to("127.0.0.1:%d" % PORT, {"name": name, "level": 10 + i, "arch": "western", "look": {"gender": "male"},
		"pos": pos, "hp": 100, "maxhp": 100, "mp": 50, "maxmp": 50, "free": 10})
	return c


func _has(i: int, kind: String, text := "") -> bool:
	for e in got[i]:
		if e[0] == kind and (text == "" or (e[1] is String and String(e[1]).contains(text))):
			return true
	return false


func _first(i: int, kind: String):
	for e in got[i]:
		if e[0] == kind:
			return e[1]
	return null


func _go() -> void:
	IT = load("res://scripts/logic/items.gd")
	TL = load("res://scripts/logic/trade_logic.gd")
	server = GameServer.new()
	root.add_child(server)
	check(1, "server listens", server.start(PORT) == OK)
	for i in 9:
		cl.append(_client(i, "Hero%d" % i, Vector3(i * 2.0, 0, 0)))
	var all_in := await until(func():
		for c in cl:
			if not c.is_online():
				return false
		return server.players.size() == 9)
	check(2, "nine players online", all_in, "server=%d" % server.players.size())
	await until(func(): return cl[0].players.size() == 8)
	check(3, "each client sees the other eight", cl[0].players.size() == 8 and cl[8].players.size() == 8,
		"%d / %d" % [cl[0].players.size(), cl[8].players.size()])
	# a duplicate name is refused
	var dup := NetClient.new()
	root.add_child(dup)
	var dup_err := [""]
	dup.info.connect(func(t): dup_err[0] = t)
	dup.connect_to("127.0.0.1:%d" % PORT, {"name": "hero3", "level": 1})
	await until(func(): return dup_err[0] != "")
	check(4, "duplicate name refused", dup_err[0].contains("already online") and server.players.size() == 9, dup_err[0])
	dup.queue_free()
	# positions reach the others
	cl[1].send_position(Vector3(5, 1, 7), 1.0, "Run")
	await until(func(): return cl[0].players.get(cl[1].my_id, {}).get("pos", Vector3.ZERO) == Vector3(5, 1, 7))
	check(5, "position synced through the server", cl[0].players[cl[1].my_id].pos == Vector3(5, 1, 7) and cl[0].players[cl[1].my_id].anim == "Run")
	cl[1].send_position(Vector3(2, 0, 0), 0.0, "Idle")

	# ---- party: Hero0 invites 1..7 -> 8 members
	for i in range(1, 8):
		cl[0].invite(cl[i].my_id)
		await until(func(): return _has(i, "invite"))
		cl[i].answer_invite(true)
		await until(func(): return cl[i].in_party())
	await until(func(): return cl[0].party.members.size() == 8)
	check(6, "party of eight", cl[0].party.members.size() == 8 and cl[7].in_party(), "%d" % cl[0].party.members.size())
	check(7, "Hero0 leads", cl[3].party.leader == cl[0].my_id and cl[0].is_leader())
	cl[0].invite(cl[8].my_id)
	await until(func(): return _has(0, "info", "full"))
	check(8, "ninth member refused: party full", _has(0, "info", "full") and not _has(8, "invite"))
	cl[2].invite(cl[8].my_id)
	await until(func(): return _has(2, "info", "leader"))
	check(9, "only the leader invites", _has(2, "info", "Only the party leader"))

	# ---- exp share: Hero7 far away
	cl[7].send_position(Vector3(900, 0, 900), 0.0, "Idle")
	await pump(20)
	cl[0].report_kill("steppeBoar", "Steppe Boar", 100, Vector3(0, 0, 0), 0, [], 1)
	await until(func(): return _has(1, "exp") and _has(0, "exp"))
	await pump(10)
	var e0 = _first(0, "exp")
	var expect := NetProto.share_exp(100, 7)
	check(10, "exp shared among the 7 in range (+bonus)", e0 != null and int(e0.exp) == expect and int(e0.n) == 7, "got %s want %d" % [e0.exp if e0 else "-", expect])
	check(11, "member out of range gets nothing", not _has(7, "exp"))
	var total := 0
	for i in 7:
		var e = _first(i, "exp")
		total += int(e.exp) if e else 0
	check(12, "everyone in range got the share", total == expect * 7, "%d" % total)

	# ---- round-robin loot
	for i in 9:
		got[i].clear()
	cl[3].report_kill("steppeBoar", "Steppe Boar", 50, Vector3(0, 0, 0), 71,
		[["hpPotion", 2], ["jackalPelt", 1], ["mpPotion", 1], ["boarTusk", 3]], 55)
	await until(func():
		var n := 0
		for i in 7:
			if _has(i, "loot"):
				n += 1
		return n == 7)
	var items := 0
	var gold := 0
	var holders := 0
	var kid_ok := false
	for i in 7:
		var l = _first(i, "loot")
		if l:
			gold += int(l.gold)
			items += l.items.size()
			holders += 1 if l.items.size() > 0 else 0
			if i == 3:
				kid_ok = int(l.kid) == 55
	check(13, "round robin: 4 drops to 4 different members", items == 4 and holders == 4, "items=%d holders=%d" % [items, holders])
	check(14, "gold split without loss", gold == 71, "%d" % gold)
	check(15, "killer gets its kill id back", kid_ok)
	check(16, "no free-loot message in round robin", not _has(3, "free"))
	# free for all
	cl[0].set_loot("free")
	await until(func(): return cl[1].party.loot == "free")
	cl[4].report_kill("steppeBoar", "Steppe Boar", 50, Vector3(0, 0, 0), 30, [["hpPotion", 1]], 77)
	await until(func(): return _has(4, "free"))
	check(17, "free for all: the killer drops its own loot", _first(4, "free") == 77)
	cl[1].set_loot("round_robin")
	await pump(10)
	check(18, "non-leader cannot change loot", cl[1].party.loot == "free")

	# ---- kick, leave, leader hand-over
	cl[0].kick(cl[7].my_id)
	await until(func(): return not cl[7].in_party())
	check(19, "leader kicks a member", not cl[7].in_party() and cl[0].party.members.size() == 7)
	cl[0].leave_party()
	await until(func(): return not cl[0].in_party() and cl[1].party.members.size() == 6)
	check(20, "leader leaves, leadership passes on", cl[1].party.leader != cl[0].my_id and cl[1].party.leader != 0 and cl[1].party.members.size() == 6)

	# ---- trade between Hero0 and Hero8 (escrow + server exchange)
	var ca := {"archetype": "western", "level": 20, "gold": 1000, "inv": []}
	var cb := {"archetype": "western", "level": 20, "gold": 50, "inv": []}
	IT.ensure(ca)
	IT.ensure(cb)
	ca.inv[0] = {"key": "hpPotion", "n": 5}
	ca.inv[1] = {"key": "western_weapon_3", "n": 1, "plus": 3}
	cb.inv[0] = {"key": "jackalPelt", "n": 2}
	cl[8].send_position(Vector3(400, 0, 0), 0.0, "Idle")
	await pump(20)
	for i in 9:
		got[i].clear()
	cl[0].request_trade(cl[8].my_id)
	await until(func(): return _has(0, "info", "too far"))
	check(21, "trade refused beyond 12 m", _has(0, "info", "too far") and not _has(8, "treq"))
	cl[8].send_position(Vector3(3, 0, 0), 0.0, "Idle")
	await pump(20)
	cl[0].request_trade(cl[8].my_id)
	await until(func(): return _has(8, "treq"))
	cl[8].answer_trade(true)
	await until(func(): return not cl[0].trade.is_empty() and not cl[8].trade.is_empty())
	check(22, "trade window opens on both sides", not cl[0].trade.is_empty() and cl[8].trade.name == "Hero0")
	check(23, "escrow: offered stack leaves the bag", TL.put_item(ca, 1) == "" and ca.inv[1] == null and TL.put_item(ca, 0) == "")
	check(24, "escrow: gold leaves the wallet", TL.set_gold(ca, 300) == "" and int(ca.gold) == 700)
	check(25, "cannot offer more gold than owned", TL.set_gold(cb, 51) != "" and int(cb.gold) == 50)
	TL.put_item(cb, 0)
	var oa: Dictionary = TL.offer(ca)
	var ob: Dictionary = TL.offer(cb)
	cl[0].trade_offer(oa.items, oa.gold)
	cl[8].trade_offer(ob.items, ob.gold)
	await pump(15)
	cl[0].trade_lock(IT.free_slots(ca))
	cl[8].trade_lock(IT.free_slots(cb))
	await until(func(): return cl[0].trade.state.get("their_lock", false) and cl[0].trade.state.get("my_lock", false))
	# a locked offer cannot change; unlocking and changing it unlocks both
	cl[8].trade_offer(ob.items, 0)
	await until(func(): return _has(8, "info", "Unlock your offer first"))
	cl[8].trade_lock(IT.free_slots(cb))
	await pump(6)
	cl[8].trade_offer(ob.items, 0)
	await until(func(): return not cl[0].trade.state.get("my_lock", true))
	check(26, "changing an offer unlocks both sides", not cl[0].trade.state.my_lock and not cl[8].trade.state.my_lock)
	cl[8].trade_offer(ob.items, ob.gold)
	await pump(10)
	cl[0].trade_lock(IT.free_slots(ca))
	cl[8].trade_lock(IT.free_slots(cb))
	await until(func(): return cl[8].trade.state.get("their_lock", false) and cl[8].trade.state.get("my_lock", false))
	cl[0].trade_confirm()
	await pump(10)
	check(27, "one confirmation is not enough", not _has(0, "tdone") and not _has(8, "tdone"))
	cl[8].trade_confirm()
	await until(func(): return _has(0, "tdone") and _has(8, "tdone"))
	check(28, "trade completes on both sides", _has(0, "tdone") and _has(8, "tdone"))
	var da = _first(0, "tdone")
	var db = _first(8, "tdone")
	TL.complete(ca, da.get)
	TL.complete(cb, db.get)
	check(29, "Hero0 got the pelts, kept 700 gold", IT.count(ca, "jackalPelt") == 2 and int(ca.gold) == 700 and IT.count(ca, "hpPotion") == 0)
	var plus_ok := false
	for e in cb.inv:
		if e != null and e.key == "western_weapon_3" and int(e.get("plus", 0)) == 3:
			plus_ok = true
	check(30, "Hero8 got potions, the +3 sword and 300 gold", IT.count(cb, "hpPotion") == 5 and plus_ok and int(cb.gold) == 350 and IT.count(cb, "jackalPelt") == 0)
	check(31, "escrows cleared", not ca.has("trade_escrow") and not cb.has("trade_escrow"))
	# cancelled trade gives everything back
	cl[0].request_trade(cl[8].my_id)
	await until(func(): return _has(8, "treq"))
	got[8].clear()
	cl[8].answer_trade(true)
	await until(func(): return not cl[0].trade.is_empty())
	TL.put_item(ca, ca.inv.find({"key": "jackalPelt", "n": 2}))
	TL.set_gold(ca, 100)
	cl[8].trade_cancel()
	await until(func(): return _has(0, "tclosed"))
	TL.restore(ca)
	check(32, "cancel returns items and gold", _has(0, "tclosed") and IT.count(ca, "jackalPelt") == 2 and int(ca.gold) == 700 and cl[0].trade.is_empty())

	# ---- disconnect clean-up
	var gone: int = cl[2].my_id
	cl[2].disconnect_now()
	await until(func(): return not cl[1].players.has(gone) and cl[1].party.members.size() == 5)
	check(33, "disconnect: others see the player leave", not cl[1].players.has(gone) and server.players.size() == 8)
	check(34, "disconnect: the party shrinks", cl[1].party.members.size() == 5, "%d" % cl[1].party.members.size())
	printerr("NET TEST: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
