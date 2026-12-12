extends Node
## Menu flow: title → login → realm → character select / create → world.
## The 3D stage stays behind every screen; screens are built in code.

const WORLD_SCENE := "res://scenes/world.tscn"

var stage: LobbyStage
var ui: CanvasLayer
var root: Control
var screen := ""
var _sel := 0
var _draft_name := ""
var _app := {}
var _create_avatar: Avatar
var _busy := false
var _dragging := false


func _ready() -> void:
	if _server_mode():
		return
	Gfx.apply_viewport(get_viewport())
	Settings.apply_video()
	Sound.init()
	Sound.music.call_deferred(true)
	stage = LobbyStage.new()
	add_child(stage)
	ui = CanvasLayer.new()
	add_child(ui)
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.theme = UI.theme()
	ui.add_child(root)
	var start: String = OS.get_environment("JC_SCREEN")
	var net := NetClient.peek()
	if Game.online:
		if net and net.connected and net.user != "":
			# back from a server world: the server has the up-to-date roster
			net.roster.connect(_on_roster)
			net.list_characters()
		else:
			_offline()
	if Game.menu_start != "":
		var first := Game.menu_start
		Game.menu_start = ""
		go(first)
	elif not Game.account.is_empty():
		go("select" if not Game.server.is_empty() else "servers")
	else:
		go(start if start != "" else "title")


## `Launcher.exe --headless --server [--port=24600]`: run the dedicated
## multiplayer server instead of the game (no window, no menus).
func _server_mode() -> bool:
	var args := OS.get_cmdline_args() + OS.get_cmdline_user_args()
	if not "--server" in args:
		return false
	var port := NetProto.PORT
	for a in args:
		if a.begins_with("--port="):
			port = int(a.trim_prefix("--port="))
	Engine.max_fps = 60
	var data := "user://server_data/"
	for a in args:
		if a.begins_with("--data="):
			data = a.trim_prefix("--data=")
	var srv := GameServer.new()
	srv.name = "GameServer"
	add_child(srv)
	# for now every account plays the test character (TestHero); --keep-rosters leaves the characters as they are
	srv.db.test_roster = not "--keep-rosters" in args
	if srv.start(port, data, true, "--test-mode" in args) != OK:
		get_tree().quit(1)
	return true


func go(name: String) -> void:
	screen = name
	for c in root.get_children():
		c.queue_free()
	match name:
		"title": _title()
		"login": _login()
		"servers": _servers()
		"netlogin": _net_login()
		"select": _select()
		"create": _create()


func _unhandled_input(e: InputEvent) -> void:
	if screen == "title" and (e is InputEventKey or e is InputEventMouseButton) and e.is_pressed():
		go("login")
	if screen == "create" and _create_avatar:
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
			_dragging = e.pressed
		elif e is InputEventMouseMotion and _dragging:
			stage.spin += e.relative.x * 0.012


# ------------------------------------------------------------------ shared bits
func _full() -> Control:
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(c)
	c.modulate.a = 0.0
	create_tween().tween_property(c, "modulate:a", 1.0, 0.45)
	return c


func _brand(parent: Control, big := false) -> void:
	var v := UI.vbox(2)
	v.set_anchors_preset(Control.PRESET_CENTER_TOP if big else Control.PRESET_TOP_LEFT)
	v.position = Vector2(40, 26)
	if big:
		v.position = Vector2(-430, 90)
		v.custom_minimum_size.x = 860
	var t := UI.label("JADE CARAVAN", 64 if big else 28, UI.GOLD, true)
	var s := UI.label("ONLINE  ·  THE SILK ROAD AWAITS" if big else "ONLINE", 18 if big else 12, UI.PAPER, true)
	if big:
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(t)
	v.add_child(s)
	parent.add_child(v)


func _footer(parent: Control, text: String) -> void:
	var l := UI.label(text, 13, UI.MUTED)
	l.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	l.position = Vector2(24, -34)
	parent.add_child(l)


# ------------------------------------------------------------------ title
func _title() -> void:
	stage.clear_avatars()
	stage.shot("title")
	var c := _full()
	_brand(c, true)
	var p := UI.label("Press any key", 22, UI.PAPER, true)
	p.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	p.position = Vector2(-90, -150)
	c.add_child(p)
	var tw := p.create_tween().set_loops()
	tw.tween_property(p, "modulate:a", 0.35, 1.1)
	tw.tween_property(p, "modulate:a", 1.0, 1.1)
	_footer(c, "PC client · single-player preview — no game server yet (characters are saved on this computer)")


# ------------------------------------------------------------------ login
func _login() -> void:
	stage.shot("login")
	var c := _full()
	_brand(c)
	var v := UI.vbox(12)
	v.custom_minimum_size.x = 380
	v.add_child(UI.label("Sign in", 30, UI.GOLD, true))
	v.add_child(UI.label("Gateway: Silk Road Network", 13, UI.MUTED))
	v.add_child(UI.divider())
	var user := LineEdit.new()
	user.placeholder_text = "Account ID"
	user.max_length = 24
	var remembered := _remembered()
	user.text = remembered
	var pw := LineEdit.new()
	pw.placeholder_text = "Password"
	pw.secret = true
	pw.max_length = 64
	var remember := CheckBox.new()
	remember.text = "Remember account ID"
	remember.button_pressed = remembered != ""
	var msg := UI.wrap("", 14, UI.RED)
	var btn := UI.button("Login", func(): _do_login(user, pw, remember, msg))
	user.text_submitted.connect(func(_t): pw.grab_focus())
	pw.text_submitted.connect(func(_t): _do_login(user, pw, remember, msg))
	for w in [UI.label("Account ID", 13, UI.MUTED), user, UI.label("Password", 13, UI.MUTED), pw, remember, msg, btn]:
		v.add_child(w)
	var h := UI.hbox()
	h.add_child(UI.button("Exit", func(): get_tree().quit()))
	v.add_child(h)
	var p := UI.panel(v)
	p.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	p.position = Vector2(-520, -260)
	c.add_child(p)
	_footer(c, "Demo account: demo — see README for the password")
	(pw if user.text != "" else user).call_deferred("grab_focus")


func _remembered() -> String:
	var f := FileAccess.open("user://remember.txt", FileAccess.READ)
	return f.get_as_text().strip_edges() if f else ""


func _do_login(user: LineEdit, pw: LineEdit, remember: CheckBox, msg: Label) -> void:
	if _busy:
		return
	_busy = true
	msg.add_theme_color_override("font_color", UI.GREEN)
	msg.text = "Contacting gateway…"
	await get_tree().create_timer(0.5).timeout
	var err := Game.login(user.text, pw.text)
	pw.text = ""                       # never keep the password around
	_busy = false
	if err != "":
		msg.add_theme_color_override("font_color", UI.RED)
		msg.text = err
		pw.grab_focus()
		return
	var f := FileAccess.open("user://remember.txt", FileAccess.WRITE)
	f.store_string(Game.account if remember.button_pressed else "")
	go("servers")


# ------------------------------------------------------------------ servers
func _servers() -> void:
	stage.shot("login")
	var c := _full()
	_brand(c)
	var v := UI.vbox(10)
	v.custom_minimum_size = Vector2(620, 0)
	v.add_child(UI.label("Choose a realm", 30, UI.GOLD, true))
	v.add_child(UI.label(UI.t("Signed in as %s") % Game.account, 13, UI.MUTED))
	v.add_child(UI.divider())
	var detail := UI.wrap("", 14, UI.TEXT)
	var chosen := {"s": {}}
	var connect := UI.button("Connect", func(): _connect(chosen.s, detail))
	var group := ButtonGroup.new()
	for s in Game.SERVERS:
		var row := Button.new()
		row.toggle_mode = true
		row.button_group = group
		row.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var st: String = s.status
		var pop: String = "—" if st == "offline" else ("Full" if s.pop >= 0.98 else ("High" if s.pop > 0.75 else ("Medium" if s.pop > 0.4 else "Low")))
		row.text = "%-16s %-18s %-9s  %s   %s" % [s.name, s.region, st.capitalize(), pop, ("%d ms" % s.ping) if s.ping > 0 else ""]
		row.add_theme_font_override("font", UI.body_font)
		var col: Color = {"online": UI.GREEN, "busy": Color("e8a33c"), "full": UI.RED, "offline": UI.MUTED}[st]
		row.add_theme_color_override("font_color", col)
		row.toggled.connect(func(on):
			if on:
				chosen.s = s
				detail.text = "%s · %s\n%s" % [s.type, s.region, s.desc]
				connect.disabled = st == "offline" or st == "full")
		v.add_child(row)
		if chosen.s.is_empty() and st == "online":
			row.button_pressed = true
	v.add_child(UI.divider())
	v.add_child(detail)
	var net := UI.hbox(8)
	var nl := UI.label("Multiplayer server", 14, UI.TEXT)
	nl.custom_minimum_size.x = 170
	net.add_child(nl)
	var addr := LineEdit.new()
	addr.placeholder_text = "IP or host (empty = play alone)"
	addr.text = String(Settings.get_value("net", "address", ""))
	addr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	addr.text_changed.connect(func(t: String): Settings.set_value("net", "address", t.strip_edges()))
	net.add_child(addr)
	v.add_child(net)
	var nh := UI.wrap("Friends who enter the same server see each other and can party (P) and trade. Start one with: Launcher.exe --headless --server  (UDP %d)." % NetProto.PORT, 12, UI.MUTED)
	nh.custom_minimum_size.x = 600
	v.add_child(nh)
	var h := UI.hbox()
	h.add_child(UI.button("Back", func():
		Game.logout()
		go("login")))
	h.add_child(connect)
	v.add_child(h)
	var p := UI.panel(v)
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.position = Vector2(-330, -260)
	c.add_child(p)


func _connect(s: Dictionary, detail: Label) -> void:
	if s.is_empty() or _busy:
		return
	var addr := String(Settings.get_value("net", "address", "")).strip_edges()
	if addr != "":
		Game.server = s
		go("netlogin")
		return
	_offline()
	_busy = true
	detail.text = UI.t("Connecting to %s…") % s.name
	await get_tree().create_timer(0.6).timeout
	_busy = false
	Game.select_server(s)
	_sel = 0
	go("select")


# ------------------------------------------------------------------ server account
## Sign in to (or create) an account on a multiplayer game server. The server
## keeps that account's characters; the password never leaves this PC.
func _net_login() -> void:
	stage.shot("login")
	var addr := String(Settings.get_value("net", "address", "")).strip_edges()
	var net := NetClient.get_or_make()
	var c := _full()
	_brand(c)
	var v := UI.vbox(12)
	v.custom_minimum_size.x = 400
	v.add_child(UI.label("Server account", 30, UI.GOLD, true))
	var st := UI.wrap(UI.t("Connecting to %s…") % addr, 13, UI.MUTED)
	v.add_child(st)
	v.add_child(UI.divider())
	var user := LineEdit.new()
	user.placeholder_text = "Account ID on this server"
	user.max_length = 16
	user.text = Game.account
	var pw := LineEdit.new()
	pw.placeholder_text = "Password"
	pw.secret = true
	pw.max_length = 64
	var msg := UI.wrap("", 14, UI.RED)
	var signin := UI.button("Sign in", func(): _net_auth(net, user, pw, msg, false))
	var make := UI.button("Create account", func(): _net_auth(net, user, pw, msg, true))
	signin.disabled = true
	make.disabled = true
	user.text_submitted.connect(func(_t): pw.grab_focus())
	pw.text_submitted.connect(func(_t): if not signin.disabled: _net_auth(net, user, pw, msg, false))
	for w in [UI.label("Account ID", 13, UI.MUTED), user, UI.label("Password", 13, UI.MUTED), pw, msg]:
		v.add_child(w)
	var h := UI.hbox()
	h.add_child(UI.button("Back", func():
		_offline()
		go("servers")))
	h.add_child(make)
	h.add_child(signin)
	v.add_child(h)
	v.add_child(UI.wrap("Server accounts are separate from this PC's login. The server keeps the characters and runs the game; your password is never sent (only a one-time proof).", 12, UI.MUTED))
	var p := UI.panel(v)
	p.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	p.position = Vector2(-540, -280)
	c.add_child(p)
	var ok := func():
		st.text = "Connected to %s%s" % [net.host, " · test economy" if net.test_mode else ""]
		st.add_theme_color_override("font_color", UI.GREEN)
		signin.disabled = false
		make.disabled = false
	net.server_ready.connect(func(_t): if is_instance_valid(st): ok.call())
	net.status_changed.connect(func(s: String):
		if is_instance_valid(st) and not net.server_ok:
			st.text = s
			st.add_theme_color_override("font_color", UI.RED if not s.begins_with("Connecting") else UI.MUTED))
	net.auth_failed.connect(func(t: String):
		_busy = false
		if is_instance_valid(msg):
			msg.add_theme_color_override("font_color", UI.RED)
			msg.text = t)
	net.authed.connect(func(_u: String, list: Array):
		_busy = false
		Game.online = true
		if not net.roster.is_connected(_on_roster):
			net.roster.connect(_on_roster)
		_on_roster(list)
		_sel = 0
		go("select"))
	if net.server_ok and net.user == "":
		ok.call()
	else:
		var err := net.connect_to(addr)
		if err != "":
			st.text = err
	(pw if user.text != "" else user).call_deferred("grab_focus")


func _net_auth(net: NetClient, user: LineEdit, pw: LineEdit, msg: Label, create: bool) -> void:
	if _busy:
		return
	var u := user.text.strip_edges().to_lower()
	var why := AccountDB.valid_user(u)
	if why == "" and pw.text.length() < 6:
		why = "Passwords are at least 6 characters long."
	if why != "":
		msg.add_theme_color_override("font_color", UI.RED)
		msg.text = why
		return
	_busy = true
	msg.add_theme_color_override("font_color", UI.GREEN)
	msg.text = "Creating the account…" if create else "Signing in…"
	await get_tree().process_frame
	if create:
		net.register(u, pw.text)
	else:
		net.login(u, pw.text)
	pw.text = ""                       # never keep the password around


## The server's character list for this account.
func _on_roster(list: Array) -> void:
	Game.characters = []
	for ch in list:
		if ch is Dictionary and Game.ARCHETYPES.has(String(ch.get("archetype", ""))):
			Items.ensure(ch)
			SkillBook.ensure(ch)
			CharacterStats.ensure(ch)
			Game.characters.append(ch)
	if screen == "select":
		go("select")


## Back to single player: leave the server.
func _offline() -> void:
	var net := NetClient.peek()
	if net:
		net.disconnect_now()
	if Game.online:
		Game.online = false
		Game.characters = []
		if not Game.server.is_empty():
			Game.select_server(Game.server)


# ------------------------------------------------------------------ select
func _select() -> void:
	stage.shot("select")
	var chars := Game.characters
	_sel = clampi(_sel, 0, maxi(0, chars.size() - 1))
	stage.show_roster(chars, _sel)
	var c := _full()
	_brand(c)
	var info := UI.vbox(8)
	info.custom_minimum_size = Vector2(340, 0)
	var p := UI.panel(info)
	p.set_anchors_preset(Control.PRESET_CENTER_LEFT)
	p.position = Vector2(40, -220)
	c.add_child(p)
	var fill := func():
		for k in info.get_children():
			k.queue_free()
		if chars.is_empty():
			info.add_child(UI.label("No characters yet", 22, UI.GOLD, true))
			info.add_child(UI.wrap("Create your first traveller to begin the journey along the Silk Road.", 15))
			return
		var ch: Dictionary = chars[_sel]
		var a: Dictionary = Game.ARCHETYPES[ch.archetype]
		info.add_child(UI.label(ch.name, 30, UI.GOLD, true))
		info.add_child(UI.label(UI.t("Level %d %s") % [ch.level, a.name], 17, UI.PAPER))
		info.add_child(UI.label("%s · %s" % [a.race, a.faction], 14, UI.MUTED))
		info.add_child(UI.divider())
		info.add_child(UI.label(UI.t("Location: %s") % ch.location, 14))
		var st := Rules.derive_stats(ch)
		info.add_child(UI.label("HP %d   MP %d   ATK %d   DEF %d" % [st.maxHP, st.maxMP, st.atk, st.def], 14, UI.MUTED))
	fill.call()
	# slot buttons along the bottom
	var bar := UI.hbox(8)
	bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	bar.position = Vector2(-420, -96)
	for i in chars.size():
		var i2 := i
		bar.add_child(UI.button(chars[i].name, func():
			_sel = i2
			stage.highlight(_sel)
			fill.call(), 130))
	if chars.size() < (AccountDB.MAX_CHARS if Game.online else Game.MAX_SLOTS):
		bar.add_child(UI.button("+ Create", func(): go("create"), 130))
	c.add_child(bar)
	var right := UI.vbox(10)
	right.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	right.position = Vector2(-260, -230)
	right.custom_minimum_size.x = 220
	var start := UI.button("Enter World", func(): _enter_world())
	start.disabled = chars.is_empty()
	start.add_theme_font_size_override("font_size", 20)
	right.add_child(start)
	var del := UI.button("Delete", func(): _confirm_delete(c))
	del.disabled = chars.is_empty()
	right.add_child(del)
	right.add_child(UI.button("Change Realm", func():
		_offline()
		go("servers")))
	right.add_child(UI.button("Logout", func():
		_offline()
		Game.logout()
		stage.clear_avatars()
		go("login")))
	c.add_child(right)
	var net := NetClient.peek()
	if Game.online and net:
		_footer(c, "Game server %s · account %s · %d/%d character slots (kept on the server)" % [net.host, net.user, chars.size(), AccountDB.MAX_CHARS])
	else:
		_footer(c, "Realm: %s · %d/%d character slots" % [Game.server.name, chars.size(), Game.MAX_SLOTS])


func _confirm_delete(c: Control) -> void:
	var ch: Dictionary = Game.characters[_sel]
	var v := UI.vbox(12)
	v.add_child(UI.label(UI.t("Delete %s?") % ch.name, 24, UI.RED, true))
	v.add_child(UI.wrap("Type the character's name to confirm. This cannot be undone.", 14))
	var le := LineEdit.new()
	v.add_child(le)
	var p := UI.panel(v, 0.97)
	var h := UI.hbox()
	h.add_child(UI.button("Cancel", func(): p.queue_free()))
	h.add_child(UI.button("Delete", func():
		if le.text.strip_edges() == ch.name:
			if Game.online:
				NetClient.peek().delete_character(String(ch.id))
				Game.characters.erase(ch)
			else:
				Game.delete_character(ch.id)
			_sel = 0
			go("select")))
	v.add_child(h)
	p.set_anchors_preset(Control.PRESET_CENTER)
	p.position = Vector2(-200, -110)
	p.custom_minimum_size.x = 400
	c.add_child(p)
	le.grab_focus()


func _enter_world() -> void:
	if Game.characters.is_empty() or _busy:
		return
	_busy = true
	if Game.online:
		var net := NetClient.peek()
		if not net or not net.connected:
			_busy = false
			_offline()
			go("servers")
			return
		net.enter(String(Game.characters[_sel].id))
		var res: Array = []
		var ok := func(m: Dictionary): res.append(m)
		var bad := func(t: String): res.append(t)
		net.entered.connect(ok)
		net.enter_failed.connect(bad)
		while res.is_empty() and net.connected:
			await get_tree().process_frame
		net.entered.disconnect(ok)
		net.enter_failed.disconnect(bad)
		if res.is_empty() or not res[0] is Dictionary:
			_busy = false
			_footer(root.get_child(0), String(res[0]) if not res.is_empty() else "Lost the connection to the server.")
			return
		var m: Dictionary = res[0]
		Game.current = m.char
		Items.ensure(Game.current)
		SkillBook.ensure(Game.current)
		CharacterStats.ensure(Game.current)
		Game.net_enter = m
		Economy.TEST_MODE = bool(m.get("test", false))
	else:
		Game.current = Game.characters[_sel]
		Game.current.lastPlayed = Time.get_unix_time_from_system()
		Game.save_characters()
	var fade := ColorRect.new()
	fade.color = Color(0, 0, 0, 0)
	fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(fade)
	var tw := create_tween()
	tw.tween_property(fade, "color:a", 1.0, 0.6)
	await tw.finished
	get_tree().change_scene_to_file(WORLD_SCENE)


# ------------------------------------------------------------------ create
var _create_near := false          # the camera on the face (the "Face" button)


func _create() -> void:
	stage.shot("create")
	if _app.is_empty():
		_app = {"archetype": "eastern", "gender": "male", "hair": 0, "hairColor": 4, "skin": 0, "outfit": 0, "hat": false}
		# a new traveller starts as the first of the preset characters of the body
		if not Avatar.presets_for(_app.gender).is_empty():
			Avatar.take_preset(_app, 0)
	stage.spin = 0.0
	_create_avatar = stage.show_single(_app)
	var c := _full()
	_brand(c)
	var v := UI.vbox(9)
	v.custom_minimum_size = Vector2(400, 0)
	v.add_child(UI.label("Create a traveller", 28, UI.GOLD, true))
	var desc := UI.wrap("", 14, UI.TEXT)
	var rebuild := func():
		_create_avatar = stage.show_single(_app)
		var a: Dictionary = Game.ARCHETYPES[_app.archetype]
		desc.text = "%s — %s, %s\n%s" % [a.name, a.race, a.faction, a.desc]
	# archetype choice
	var arch_row := UI.hbox(6)
	var g := ButtonGroup.new()
	for k in Game.ARCHETYPES:
		var b := Button.new()
		b.toggle_mode = true
		b.button_group = g
		b.text = "%s  %s" % [Game.ARCHETYPES[k].crest, Game.ARCHETYPES[k].name]
		b.button_pressed = _app.archetype == k
		b.toggled.connect(func(on):
			if on:
				_app.archetype = k
				rebuild.call())
		arch_row.add_child(b)
	v.add_child(arch_row)
	v.add_child(desc)
	v.add_child(UI.divider())
	var pick_look := func(i: int):
		# a look brings its own hairstyle and hair colour (both can still be changed);
		# a preset character keeps its own
		var lk: Dictionary = Avatar.looks_for(_app.gender)[i]
		_app.outfit = i
		if int(_app.get("preset", -1)) < 0:
			_app.hair = lk.hair
			_app.hairColor = lk.hairColor
	v.add_child(_cycler("Body", func(): return "Male" if _app.gender == "male" else "Female", func(d):
		_app.gender = "female" if _app.gender == "male" else "male"
		var n := Avatar.presets_for(_app.gender).size()
		if n > 0:
			Avatar.take_preset(_app, clampi(int(_app.get("preset", 0)), 0, n - 1))
		pick_look.call(clampi(int(_app.outfit), 0, 2))
		go("create")))
	# the preset characters: eight faces and fit builds for each body
	var presets := Avatar.presets_for(_app.gender)
	if not presets.is_empty():
		v.add_child(_cycler("Face", func(): return String(Avatar.preset_of(_app).get("name", "Plain")), func(d):
			Avatar.take_preset(_app, posmod(int(_app.get("preset", -1)) + d, presets.size()))
			go("create")))
	v.add_child(_cycler("Character", func(): return Avatar.looks_for(_app.gender)[_app.outfit].name, func(d):
		pick_look.call(posmod(_app.outfit + d, Avatar.looks_for(_app.gender).size()))
		go("create")))
	v.add_child(_cycler("Hair", func(): return Avatar.HAIR_NAMES[_app.gender][_app.hair], func(d):
		_app.hair = posmod(_app.hair + d, Avatar.HAIRS[_app.gender].size())
		_create_avatar.appearance = _app.duplicate()
		_create_avatar.apply_appearance()))
	v.add_child(_cycler("Hair colour", func(): return "%d / %d" % [_app.hairColor + 1, Avatar.HAIR_COLORS.size()], func(d):
		_app.hairColor = posmod(_app.hairColor + d, Avatar.HAIR_COLORS.size())
		_create_avatar.appearance = _app.duplicate()
		_create_avatar.apply_appearance()))
	v.add_child(_cycler("Complexion", func(): return Avatar.SKIN_NAMES[_app.skin], func(d):
		_app.skin = posmod(_app.skin + d, Avatar.SKIN_TONES.size())
		_create_avatar.appearance = _app.duplicate()
		_create_avatar.apply_appearance()))
	var hat := CheckBox.new()
	hat.text = "Bamboo travel hat"
	hat.button_pressed = _app.hat
	hat.toggled.connect(func(on):
		_app.hat = on
		_create_avatar.appearance = _app.duplicate()
		_create_avatar.apply_appearance())
	v.add_child(hat)
	v.add_child(UI.divider())
	var name_edit := LineEdit.new()
	name_edit.placeholder_text = "Character name"
	name_edit.max_length = 14
	name_edit.text = _draft_name
	name_edit.text_changed.connect(func(t): _draft_name = t)
	v.add_child(name_edit)
	var msg := UI.wrap("", 14, UI.RED)
	v.add_child(msg)
	var h := UI.hbox()
	h.add_child(UI.button("Back", func():
		_app = {}
		_draft_name = ""
		go("select")))
	h.add_child(UI.button("Random", func():
		var o := randi() % 3
		var gd: String = ["male", "female"].pick_random()
		var lk: Dictionary = Avatar.looks_for(gd)[o]
		_app = {"archetype": Game.ARCHETYPES.keys().pick_random(), "gender": gd, "hair": lk.hair if randf() < 0.7 else randi() % 4,
			"hairColor": lk.hairColor if randf() < 0.7 else randi() % Avatar.HAIR_COLORS.size(), "skin": randi() % 4, "outfit": o, "hat": randf() < 0.15}
		var n := Avatar.presets_for(gd).size()
		if n > 0:
			Avatar.take_preset(_app, randi() % n)
		go("create")))
	var create_btn := UI.button("Create", func():
		var err := Game.name_error(name_edit.text)
		if Game.characters.size() >= (AccountDB.MAX_CHARS if Game.online else Game.MAX_SLOTS):
			err = "All character slots are in use."
		if err != "":
			msg.text = err
			return
		if Game.online:
			_net_create(name_edit.text, msg)
			return
		var ch := Game.create_character(_app, name_edit.text)
		_sel = Game.characters.find(ch)
		_app = {}
		_draft_name = ""
		go("select"))
	h.add_child(create_btn)
	v.add_child(h)
	var p := UI.panel(v)
	p.set_anchors_preset(Control.PRESET_CENTER_LEFT)
	p.position = Vector2(40, -330)
	c.add_child(p)
	var near := UI.button("Face" if not _create_near else "Whole", func(): pass)
	near.pressed.connect(func():
		_create_near = not _create_near
		near.text = "Whole" if _create_near else "Face"
		stage.shot("create_face" if _create_near else "create"))
	near.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	near.position = Vector2(-40, -100)
	c.add_child(near)
	if _create_near:
		stage.shot("create_face")
	var tip := UI.label("Drag to turn the character", 13, UI.MUTED)
	tip.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	tip.position = Vector2(-80, -60)
	c.add_child(tip)
	var a: Dictionary = Game.ARCHETYPES[_app.archetype]
	desc.text = "%s — %s, %s\n%s" % [a.name, a.race, a.faction, a.desc]


func _net_create(n: String, msg: Label) -> void:
	if _busy:
		return
	var net := NetClient.peek()
	if not net or not net.connected:
		msg.text = "Lost the connection to the server."
		return
	_busy = true
	msg.add_theme_color_override("font_color", UI.GREEN)
	msg.text = "Creating on the server…"
	net.create_character(_app, n.strip_edges())
	var res: Array = await net.char_created
	_busy = false
	if not bool(res[0]):
		if is_instance_valid(msg):
			msg.add_theme_color_override("font_color", UI.RED)
			msg.text = String(res[1])
		return
	for i in Game.characters.size():
		if String(Game.characters[i].id) == String(res[2]):
			_sel = i
	_app = {}
	_draft_name = ""
	go("select")


func _cycler(title: String, value: Callable, change: Callable) -> Control:
	var h := UI.hbox(8)
	var l := UI.label(title, 14, UI.MUTED)
	l.custom_minimum_size.x = 110
	h.add_child(l)
	var val := UI.label(value.call(), 15, UI.PAPER)
	val.custom_minimum_size.x = 170
	val.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var prev := UI.button("‹", func():
		change.call(-1)
		val.text = value.call())
	var next := UI.button("›", func():
		change.call(1)
		val.text = value.call())
	h.add_child(prev)
	h.add_child(val)
	h.add_child(next)
	return h


func debug_camera(x: float, y: float, z: float) -> void:
	stage.SHOTS["debug"] = [Vector3(x, y, z), Vector3(0, 1.4, 0.6)]
	stage.shot("debug", true)
