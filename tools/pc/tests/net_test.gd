extends SceneTree
## Multiplayer test over real UDP (ENet on localhost): one GameServer with its
## world (monsters with AI) and up to eleven NetClients in this process.
## Covers: server accounts (create, wrong password, lock-out, re-login, the
## password never stored), server-side characters (create, unique names,
## enter), the server refusing cheats (buying away from a shop, impossible
## moves, client "stats"), potions bought by the stack at the apothecary
## and paid on the server, server-simulated combat (a client attacks, the
## server's monster takes damage and dies, exp lands on the server's record),
## party (limit 8, shared exp in range), a full trade with the server's
## escrow, that the character is saved in the server's database, and that an
## attack pet grows on the server from its owner's kills (PetGrowth), and
## that a mount is ridden on the server (faster moves, seen by others,
## dismounted by attacking).
## Uses a temporary data folder; no player save is touched.
##   godot --headless --path pc -s ../tools/pc/tests/net_test.gd

const PORT := 24631
const PW := "test-pass-123"
var fails := 0
var passes := 0
var server
var cl: Array = []                 # NetClient
var got := {}                      # client index -> Array of received messages (by signal)
var data_dir := ""


func _initialize() -> void:
	_go.call_deferred()


func check(n: int, what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  #%d %s %s" % ["PASS" if ok else "FAIL", n, what, info])


func until(cond: Callable, max_frames := 600) -> bool:
	for i in max_frames:
		if cond.call():
			return true
		await process_frame
	return cond.call()


func pump(frames := 10) -> void:
	for i in frames:
		await process_frame


func _client(i: int) -> NetClient:
	var c := NetClient.new()
	c.name = "Client%d" % i
	root.add_child(c)
	got[i] = []
	c.info.connect(func(t): got[i].append(["info", t]))
	c.authed.connect(func(_u, l): got[i].append(["authed", l]))
	c.auth_failed.connect(func(t): got[i].append(["authfail", t]))
	c.char_created.connect(func(ok, t, id): got[i].append(["created", [ok, t, id]]))
	c.entered.connect(func(m): got[i].append(["entered", m]))
	c.party_invited.connect(func(_f, n): got[i].append(["invite", n]))
	c.trade_opened.connect(func(_w, n): got[i].append(["topen", n]))
	c.trade_done.connect(func(m): got[i].append(["tdone", m]))
	c.trade_closed.connect(func(t): got[i].append(["tclosed", t]))
	c.pos_fix.connect(func(p): got[i].append(["posfix", p]))
	c.me.connect(func(hp, mp, d): got[i].append(["me", [hp, mp, d]]))
	c.monsters.connect(func(l): got[i].append(["mons", l]))
	c.char_sync.connect(func(ch, _ack): got[i].append(["csync", ch]))
	c.connect_to("127.0.0.1:%d" % PORT)
	return c


func _bag(c: Dictionary, k: String) -> int:
	var n := 0
	for e in c.inv:
		if e != null and e.key == k:
			n += int(e.n)
	return n


func _has(i: int, kind: String, text := "") -> bool:
	for e in got[i]:
		if e[0] == kind and (text == "" or (e[1] is String and String(e[1]).contains(text))):
			return true
	return false


func _last(i: int, kind: String):
	for k in range(got[i].size() - 1, -1, -1):
		if got[i][k][0] == kind:
			return got[i][k][1]
	return null


func _count(i: int, kind: String) -> int:
	return got[i].filter(func(e): return e[0] == kind).size()


## Sign client i in (register or login) and wait for the answer.
func _auth(i: int, user: String, pw: String, create: bool) -> bool:
	var c: NetClient = cl[i]
	await until(func(): return c.server_ok)
	var before := _count(i, "authed") + _count(i, "authfail")
	if create:
		c.register(user, pw)
	else:
		c.login(user, pw)
	await until(func(): return _count(i, "authed") + _count(i, "authfail") > before)
	for k in range(got[i].size() - 1, -1, -1):
		if got[i][k][0] in ["authed", "authfail"]:
			return got[i][k][0] == "authed"
	return false


func _create(i: int, n: String, arch := "western") -> Array:
	var before := _count(i, "created")
	cl[i].create_character({"archetype": arch, "gender": "male", "hair": 1, "skin": 0, "outfit": 0, "hat": false}, n)
	await until(func(): return _count(i, "created") > before)
	var r = _last(i, "created")
	return r if r is Array else [false, "no answer", ""]


func _enter(i: int, id: String) -> Dictionary:
	var before := _count(i, "entered")
	cl[i].enter(id)
	await until(func(): return _count(i, "entered") > before)
	var m = _last(i, "entered")
	return m if m is Dictionary else {}


func _proxy(i: int):
	return server.players[cl[i].my_id].proxy if server.players.has(cl[i].my_id) else null


func _escrow(p) -> Dictionary:
	return load("res://scripts/logic/trade_logic.gd").escrow(p.c)


func _go() -> void:
	data_dir = "user://net_test_%d/" % Time.get_ticks_usec()
	server = load("res://scripts/net/game_server.gd").new()
	server.name = "GameServer"
	root.add_child(server)
	var t0 := Time.get_ticks_msec()
	check(1, "server starts with its world", server.start(PORT, data_dir, true, false) == OK and server.world != null)
	await until(func(): return server.world.get("_ready_done") == true, 2000)
	check(2, "server world has monsters and NPCs", server.world.monsters.size() > 50 and server.world.npcs.size() > 3,
		"(%d monsters, %d NPCs, %d ms)" % [server.world.monsters.size(), server.world.npcs.size(), Time.get_ticks_msec() - t0])
	# the east: the ravine's monsters and Constantinople's people exist on the server too
	var shops2: int = server.world.npcs.filter(func(n): return n.has_meta("shop") and n.global_position.x > 1100.0).size()
	var rav: Array = server.world.monsters.filter(func(m): return m.home.x > 1150.0 and not load("res://scripts/world/terrain.gd").in_city2(m.home.x, m.home.z))
	var in_ravine: int = server.world.monsters.filter(func(m): return m.home.x > 600.0 and m.home.x < 1100.0).size()
	check(49, "the server builds Constantinople with its shops and guards", server.world.city2 != null and shops2 >= 5
		and server.world.city2.npc_spots.filter(func(s): return s[2] == "janissary").size() >= 4, "(%d shops)" % shops2)
	check(50, "the Lv 30-60 monsters live on the plains round Constantinople (with the Echo Wyrm and the Celestial Colossus), none in the ravine",
		rav.size() >= 40 and in_ravine == 0 and rav.any(func(m): return m.key == "echoWyrm")
		and rav.all(func(m): return m.level >= 30 and m.level <= 60) and rav.any(func(m): return m.level <= 32) and rav.any(func(m): return m.key == "sunColossus" and m.level == 60),
		"(%d plains, %d ravine, Lv %d-%d)" % [rav.size(), in_ravine, rav.map(func(m): return m.level).min(), rav.map(func(m): return m.level).max()])
	var tr = server.world.terrain
	check(51, "the ravine, the city and the plains are walkable; past the world edge is not",
		tr.walkable(800.0, 20.0) and tr.walkable(1300.0, 0.0) and tr.walkable(1460.0, -300.0) and not tr.walkable(1590.0, 0.0)
		and absf(tr.height_at(1270.0, 0.0) - 10.0) < 0.6)

	# ---------------------------------------------------------------- accounts
	cl.append(_client(0))
	cl.append(_client(1))
	check(3, "account created (alice)", await _auth(0, "alice", PW, true))
	check(4, "account created (bobby)", await _auth(1, "bobby", PW, true))
	cl.append(_client(2))
	check(5, "a taken account ID is refused", not await _auth(2, "alice", "other-pass", true) and _has(2, "authfail", "taken"))
	check(6, "a wrong password is refused", not await _auth(2, "alice", "wrong-pass", false) and _has(2, "authfail", "Invalid"))
	check(7, "an unknown account gets the same answer", not await _auth(2, "nobody", PW, false) and String(_last(2, "authfail")).contains("Invalid"))
	var f := FileAccess.open(data_dir + "accounts/alice.json", FileAccess.READ)
	var raw := f.get_as_text() if f else ""
	check(8, "the server stores a verifier, never the password", raw.contains("verifier") and not raw.contains(PW))

	# ---------------------------------------------------------------- characters
	var r: Array = await _create(0, "Alicia")
	check(9, "character created on the server", r[0] and server.db.character("alice", String(r[2])).get("name") == "Alicia")
	var alicia := String(r[2])
	r = await _create(1, "alicia")
	check(10, "names are unique on the server (any account)", not r[0] and String(r[1]).contains("taken"))
	r = await _create(1, "Bobor", "eastern")
	var bobor := String(r[2])
	check(11, "second character created", r[0])
	r = await _create(1, "Xy")
	check(12, "invalid names are refused by the server", not r[0])

	# ---------------------------------------------------------------- world
	var ea := await _enter(0, alicia)
	check(13, "enter world: the server sends the stored character", ea.get("char", {}).get("name") == "Alicia" and int(ea.char.gold) == 120)
	var eb := await _enter(1, bobor)
	await until(func(): return cl[0].players.size() == 1)
	check(14, "second player enters and sees the first", eb.get("players", []).size() == 1 and cl[0].players.size() == 1)
	var pa = _proxy(0)
	var pb = _proxy(1)
	check(15, "a proxy player exists on the server per character", pa != null and pb != null and pa.proxy)

	# ---------------------------------------------------------------- cheats
	var shop_item := ""
	var shops = load("res://scripts/logic/shops.gd")
	cl[0].send({"t": "act", "op": "buy", "a": ["weapon", "sword_1", false], "seq": 1})
	cl[0].send({"t": "stats", "gold": 999999, "level": 60})
	await pump(20)
	check(16, "buying away from a shop / fake stats are refused", int(pa.c.gold) == 120 and int(pa.c.level) == 1)
	# ---------------------------------------------------------------- the apothecary
	# potions are bought by the stack, at the apothecary only, and paid on the server
	var apo = null
	for n in server.world.npcs:
		if String(n.get_meta("shop", "")) == "apothecary":
			apo = n
	var home: Vector3 = pa.global_position
	var potions_hp := _bag(pa.c, "hpPotion")
	cl[0].send({"t": "act", "op": "buy", "a": ["apothecary", "hpPotion", false, 3], "seq": 7})
	await pump(20)
	check(42, "potions cannot be bought away from the apothecary", int(pa.c.gold) == 120 and _bag(pa.c, "hpPotion") == potions_hp)
	pa.global_position = apo.global_position + Vector3(1.5, 0, 0)
	pa._net_t = Time.get_ticks_msec()
	cl[0].send({"t": "act", "op": "buy", "a": ["apothecary", "hpPotion", false, 3], "seq": 8})
	await until(func(): return _bag(pa.c, "hpPotion") == potions_hp + 3)
	check(43, "3 HP potions bought at the apothecary: the server takes 3 x 30 gold",
		_bag(pa.c, "hpPotion") == potions_hp + 3 and int(pa.c.gold) == 30, "(gold %d)" % int(pa.c.gold))
	var potions_mp := _bag(pa.c, "mpPotion")
	cl[0].send({"t": "act", "op": "buy", "a": ["apothecary", "mpPotion", false, 2], "seq": 9})
	cl[0].send({"t": "act", "op": "buy", "a": ["apothecary", "ring_1", false, 1], "seq": 10})
	await pump(20)
	check(44, "the server refuses what the gold does not cover and what the apothecary does not sell",
		_bag(pa.c, "mpPotion") == potions_mp and int(pa.c.gold) == 30 and _bag(pa.c, "ring_1") == 0)
	pa.c.gold = 120                    # (back to the starting purse for the trade checks)
	pa.global_position = home
	pa._net_t = Time.get_ticks_msec()
	await pump(5)
	var at: Vector3 = pa.global_position
	cl[0].send_position(at + Vector3(400, 0, 0), 0.0, "Idle")
	await until(func(): return _has(0, "posfix"))
	check(17, "an impossible move is refused (pos_fix)", _has(0, "posfix") and pa.global_position.distance_to(at) < 5.0)

	# ---------------------------------------------------------------- combat
	var mon = null
	var best := 1e9
	for m in server.world.monsters:
		var d: float = m.global_position.distance_to(at)
		if int(m.level) <= 3 and d < best and not m.is_dead():
			best = d
			mon = m
	check(18, "a low-level monster to fight", mon != null, "(Lv %d, %d m)" % [int(mon.level) if mon else 0, best])
	# the test plays the client's legs: stand both players next to it
	var spot: Vector3 = mon.global_position + Vector3(1.2, 0, 0)
	for p in [pa, pb]:
		p.global_position = spot
		p._net_t = Time.get_ticks_msec()
	await pump(5)
	# an attack pet out, bought and called through the server's actions
	pa.c.silk = 5000                  # (Silk is topped up outside the game)
	cl[0].send({"t": "act", "op": "mall_buy", "a": ["pet_tiger"], "seq": 5})
	await pump(10)
	cl[0].send({"t": "act", "op": "pet", "a": ["pet_tiger"], "seq": 6})
	await until(func(): return pa.pet_of("attack") != null)
	check(37, "the server calls the bought attack pet (level 1)", pa.pet_of("attack") != null and pa.pet_of("attack").level == 1)
	# a mount from the mall's Vehicle tab: ridden through the server's actions
	var walk_v: float = pa.move_speed()
	pa.c.silk = int(pa.c.silk) + 3000
	cl[0].send({"t": "act", "op": "mall_buy", "a": ["mount_steppe_horse"], "seq": 11})
	await pump(10)
	cl[0].send({"t": "act", "op": "pet", "a": ["mount_steppe_horse"], "seq": 12})
	await until(func(): return pa.riding())
	var a_id := -1
	for id in cl[1].players:
		if String(cl[1].players[id].get("name", "")) == "Alicia":
			a_id = int(id)
	await until(func(): return a_id >= 0 and String(cl[1].players[a_id].get("look", {}).get("mount", "")) == "mount_steppe_horse")
	check(45, "the server puts the bought mount under its rider and tells the others",
		String(pa.c.get("pets_out", {}).get("mount", "")) == "mount_steppe_horse" and a_id >= 0
		and String(cl[1].players[a_id].get("look", {}).get("mount", "")) == "mount_steppe_horse")
	check(46, "riding is faster on the server", pa.move_speed() > walk_v * 1.5, "(%.1f -> %.1f m/s)" % [walk_v, pa.move_speed()])
	# 8 m in half a second: too far on foot (max ~6.3 m), fine in the saddle
	var from: Vector3 = pa.global_position
	var fixes := _count(0, "posfix")
	pa._net_t = Time.get_ticks_msec() - 500
	cl[0].send_position(from + Vector3(8, 0, 0), 0.0, "Ride")
	await pump(10)
	check(47, "the server accepts a rider's faster move", pa.global_position.distance_to(from) > 7.0 and _count(0, "posfix") == fixes,
		"(%.1f m)" % pa.global_position.distance_to(from))
	pa.global_position = spot
	pa._net_t = Time.get_ticks_msec()
	await pump(5)
	# party first, so the kill is shared
	cl[0].invite_name("Bobor")
	await until(func(): return _has(1, "invite"))
	cl[1].answer_invite(true)
	await until(func(): return cl[0].in_party() and cl[1].in_party())
	check(19, "party formed (P)", cl[0].in_party() and cl[1].party.members.size() == 2)
	var hp0 := int(mon.hp)
	var exp_a := int(pa.c.exp)
	var exp_b := int(pb.c.exp)
	cl[0].send({"t": "attack", "m": int(mon.net_id)})
	var hit := await until(func(): return int(mon.hp) < hp0, 600)
	check(20, "the client's attack hurts the server's monster", hit, "(%d → %d)" % [hp0, int(mon.hp)])
	var off := await until(func(): return not pa.riding(), 300)
	check(48, "attacking from the saddle dismounts on the server", off)
	var seen := await until(func():
		for e in got[0]:
			if e[0] == "mons":
				for row in e[1]:
					if int(row[0]) == int(mon.net_id) and int(row[4]) < hp0:
						return true
		return false, 120)
	check(21, "the client is told the monster's HP", seen)
	var died := await until(func(): return mon.is_dead(), 3000)
	check(22, "the monster dies on the server", died)
	await until(func(): return int(pa.c.exp) > exp_a and int(pb.c.exp) > exp_b, 120)
	check(23, "exp lands on the server's records (killer + party member)", int(pa.c.exp) > exp_a and int(pb.c.exp) > exp_b,
		"(+%d / +%d)" % [int(pa.c.exp) - exp_a, int(pb.c.exp) - exp_b])
	await until(func():
		var c = _last(0, "csync")
		return c is Dictionary and int(c.exp) == int(pa.c.exp), 120)
	var cs = _last(0, "csync")
	check(24, "the client receives its updated character (csync)", cs is Dictionary and int(cs.exp) == int(pa.c.exp))
	# "me" goes out only when HP / MP change: whether the monster landed a hit
	# depends on timing, so wound the player on the server and wait for the news
	pa.hp = maxi(1, int(pa.hp) - 7)
	var hp_now: int = pa.hp
	var told := await until(func():
		var m = _last(0, "me")
		return m is Array and int(m[0]) == hp_now, 120)
	check(25, "the client gets its own HP from the server", told, "(%d)" % hp_now)
	var PG = load("res://scripts/logic/pet_growth.gd")
	var pexp: int = PG.exp_of(pa.c, "pet_tiger")
	check(38, "the pet gains EXP from the kill on the server", pexp > 0, "(%d)" % pexp)
	check(39, "it cannot grow past its owner's level", PG.level(pa.c, "pet_tiger") <= int(pa.c.level),
		"(pet %d, owner %d)" % [PG.level(pa.c, "pet_tiger"), int(pa.c.level)])
	check(40, "the client's character sync carries the pet's level and EXP",
		cs is Dictionary and PG.exp_of(cs, "pet_tiger") == pexp)

	# ---------------------------------------------------------------- trade
	cl[0].send({"t": "act", "op": "t_gold", "a": [50], "seq": 2})
	await pump(10)
	check(26, "gold goes into the escrow only while a trade is open", int(_escrow(pa).gold) == 0)
	cl[0].request_trade_name("Bobor")
	await pump(20)
	cl[1].answer_trade(true)
	await until(func(): return _has(0, "topen") and _has(1, "topen"))
	check(27, "trade window opens on both sides", _has(0, "topen") and _has(1, "topen"))
	var gold_a := int(pa.c.gold)
	var gold_b := int(pb.c.gold)
	cl[0].send({"t": "act", "op": "t_gold", "a": [gold_a + 5000], "seq": 3})
	await pump(15)
	check(28, "cannot offer more gold than owned", int(_escrow(pa).gold) == 0)
	cl[0].send({"t": "act", "op": "t_gold", "a": [50], "seq": 4})
	await until(func(): return int(_escrow(pa).gold) == 50)
	check(29, "the offer sits in the server's escrow", int(_escrow(pa).gold) == 50 and int(pa.c.gold) == gold_a - 50)
	cl[0].trade_lock()
	cl[1].trade_lock()
	await pump(15)
	cl[0].trade_confirm()
	cl[1].trade_confirm()
	await until(func(): return _has(0, "tdone") and _has(1, "tdone"))
	check(30, "trade done: gold moved on the server", int(pa.c.gold) == gold_a - 50 and int(pb.c.gold) == gold_b + 50,
		"(%d, %d)" % [int(pa.c.gold), int(pb.c.gold)])

	# ---------------------------------------------------------------- party limit
	var names: Array = []
	for i in range(3, 10):
		cl.append(_client(i))
		await _auth(i, "user%d" % i, PW, true)
		var cr: Array = await _create(i, "Member%s" % char(65 + i))
		await _enter(i, String(cr[2]))
		names.append("Member%s" % char(65 + i))
	for n in names:
		cl[0].invite_name(n)
		await pump(6)
	for i in range(3, 10):
		cl[i].answer_invite(true)
		await pump(6)
	await pump(20)
	check(31, "party is limited to 8", cl[0].party.members.size() == 8 and not cl[9].in_party(), "(%d)" % cl[0].party.members.size())

	# ---------------------------------------------------------------- saving
	var exp_saved := int(pa.c.exp)
	var gold_saved := int(pa.c.gold)
	var aid: int = cl[0].my_id
	cl[0].leave_world()
	await until(func(): return not server.players.has(aid))
	await pump(10)
	var db2 = load("res://scripts/net/account_db.gd").new()
	db2.open(data_dir)
	var saved: Dictionary = db2.character("alice", alicia)
	check(32, "leaving saves the character in the server database", int(saved.get("exp", -1)) == exp_saved and int(saved.get("gold", -1)) == gold_saved,
		"(exp %d, gold %d)" % [int(saved.get("exp", -1)), int(saved.get("gold", -1))])
	cl[2].disconnect_now()
	cl[2].connect_to("127.0.0.1:%d" % PORT)
	var relog := await _auth(2, "alice", PW, false)
	check(33, "signing in again (new connection) works", relog and _last(2, "authed").size() == 1)
	await until(func(): return not cl[0].connected, 300)
	check(34, "one session per account: the older connection is closed", not cl[0].connected)
	var en := await _enter(2, alicia)
	check(35, "re-entering restores the saved character", int(en.get("char", {}).get("exp", -1)) == exp_saved)
	check(41, "the pet's growth is saved and restored with the character",
		PG.exp_of(saved, "pet_tiger") == pexp and PG.exp_of(en.get("char", {}), "pet_tiger") == pexp)

	# ---------------------------------------------------------------- lock-out
	cl.append(_client(10))
	for k in 5:
		await _auth(10, "bobby", "bad-pass-%d" % k, false)
	var locked := not await _auth(10, "bobby", PW, false)
	check(36, "too many wrong passwords lock the account for a while", locked and String(_last(10, "authfail")).contains("Too many"))

	for c in cl:
		c.disconnect_now()
	await pump(10)
	_rm(ProjectSettings.globalize_path(data_dir))
	printerr("\nNET TEST: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)


func _rm(path: String) -> void:
	var d := DirAccess.open(path)
	if not d:
		return
	for sub in d.get_directories():
		_rm(path.path_join(sub))
	for f in d.get_files():
		DirAccess.remove_absolute(path.path_join(f))
	DirAccess.remove_absolute(path)
