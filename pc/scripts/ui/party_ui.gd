class_name PartyUI
extends Control
## Party and multiplayer UI: the party window (P) with the members (max 8),
## loot mode, invite / kick / leave and the nearby players (Invite, Trade);
## the member frames under the character frame; and the invitation popups
## (party invites and trade requests). Everything goes through the game
## server (NetClient); nothing here changes another player directly.

const W := 460

var hud: Hud
var player: Player
var online: Online
var net: NetClient
var window: PanelContainer
var frames: VBoxContainer
var popup: PanelContainer
var trade: TradeWindow
var _title: Label
var _status: Label
var _body: VBoxContainer
var _popup_text: Label
var _popup_yes: Callable
var _popup_no: Callable
var _queue: Array = []             # pending popups [text, yes, no]
var _refresh_t := 0.0
var _loot_ob: OptionButton


func setup(h: Hud, o: Online) -> void:
	hud = h
	player = h.player
	online = o
	net = o.net
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_frames()
	_build_window()
	_build_popup()
	trade = TradeWindow.new()
	add_child(trade)
	trade.setup(player, net, h)
	net.party_changed.connect(_on_party)
	net.players_changed.connect(_refresh_if_open)
	net.status_changed.connect(func(_s): _refresh_if_open())
	net.info.connect(func(t: String): hud.chat.post("system", t, UI.GOLD))
	net.chat.connect(func(from: String, text: String): hud.chat.post("local", "%s: %s" % [from, text], UI.TEXT))
	net.party_invited.connect(func(_from: int, n: String):
		ask("%s invites you to a party." % n, func(): net.answer_invite(true), func(): net.answer_invite(false)))
	net.trade_requested.connect(func(_from: int, n: String):
		ask("%s wants to trade with you." % n, func(): net.answer_trade(true), func(): net.answer_trade(false)))
	_on_party()


# ------------------------------------------------------------------ member frames
func _build_frames() -> void:
	frames = UI.vbox(6)
	frames.position = Vector2(14, 112)
	frames.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(frames)


func _bar(col: Color, w: float, h: float, v: float) -> ProgressBar:
	var b := ProgressBar.new()
	b.show_percentage = false
	b.custom_minimum_size = Vector2(w, h)
	b.max_value = 1.0
	b.value = v
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0, 0, 0, 0.6)
	var fg := StyleBoxFlat.new()
	fg.bg_color = col
	b.add_theme_stylebox_override("background", bg)
	b.add_theme_stylebox_override("fill", fg)
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return b


func _frac(a, b) -> float:
	return clampf(float(a) / maxf(1.0, float(b)), 0.0, 1.0)


func _rebuild_frames() -> void:
	for ch in frames.get_children():
		ch.queue_free()
	if not net.in_party():
		return
	for m in net.party.members:
		if int(m.id) == net.my_id:
			continue
		var p := PanelContainer.new()
		p.add_theme_stylebox_override("panel", UI.panel_box(0.7))
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var v := UI.vbox(2)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		p.add_child(v)
		var lead := "★ " if int(m.id) == int(net.party.leader) else ""
		var near: bool = m.pos is Vector3 and player.global_position.distance_to(m.pos) <= NetProto.SHARE_RANGE
		var l := UI.label("%s%s  Lv %d" % [lead, m.name, int(m.level)], 13, UI.TEXT if near else UI.MUTED)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(l)
		v.add_child(_bar(Color(0.78, 0.16, 0.14), 170, 7, _frac(m.hp, m.maxhp)))
		v.add_child(_bar(Color(0.2, 0.4, 0.9), 170, 5, _frac(m.mp, m.maxmp)))
		frames.add_child(p)


# ------------------------------------------------------------------ window
func _build_window() -> void:
	window = PanelContainer.new()
	window.add_theme_stylebox_override("panel", UI.panel_box(0.95))
	window.visible = false
	window.custom_minimum_size = Vector2(W, 0)
	var v := UI.vbox(8)
	window.add_child(v)
	var bar := UI.hbox(8)
	_title = UI.label("Party", 20, UI.GOLD, true)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(_title)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(28, 28)
	x.pressed.connect(close)
	bar.add_child(x)
	v.add_child(bar)
	_status = UI.label("", 12, UI.MUTED)
	v.add_child(_status)
	v.add_child(UI.divider())
	_body = UI.vbox(6)
	v.add_child(_body)
	add_child(window)


func toggle() -> void:
	if window.visible:
		close()
	else:
		window.visible = true
		refresh()
		window.reset_size()
		var vp := get_viewport_rect().size
		window.position = Vector2(vp.x - window.size.x - 300, 150).floor()


func close() -> void:
	window.visible = false


func _refresh_if_open() -> void:
	if window.visible:
		refresh()


func _on_party() -> void:
	_rebuild_frames()
	_refresh_if_open()


func _wrap(text: String, size: int, col: Color) -> Label:
	var l := UI.wrap(text, size, col)
	l.custom_minimum_size.x = W - 32
	return l


func _small(text: String, cb: Callable) -> Button:
	var b := UI.button(text, cb)
	b.custom_minimum_size = Vector2(70, 26)
	b.add_theme_font_size_override("font_size", 13)
	return b


func refresh() -> void:
	for ch in _body.get_children():
		ch.queue_free()
	_status.text = net.status
	if not net.is_online():
		_title.text = "Party"
		_body.add_child(_wrap("You are not connected to a game server. Parties, shared exp and loot, and trades work between players on the same server.", 14, UI.TEXT))
		var h := UI.hbox(8)
		var addr := LineEdit.new()
		addr.placeholder_text = "Server IP or host"
		addr.text = String(Settings.get_value("net", "address", ""))
		addr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(addr)
		h.add_child(UI.button("Connect", func():
			var err := online.connect_now(addr.text)
			if err != "":
				_status.text = err))
		_body.add_child(h)
		_body.add_child(_wrap("A friend starts the server with  JadeCaravan.exe --headless --server  (UDP %d must be reachable)." % NetProto.PORT, 12, UI.MUTED))
		return
	var members: Array = net.party.members
	_title.text = "Party (%d/%d)" % [maxi(1, members.size()), NetProto.PARTY_MAX]
	if not net.in_party():
		_body.add_child(_wrap("You are not in a party. Invite a nearby player below, or by name. Up to %d players; exp is shared among the members within %d m (+%d%% per extra member)." % [NetProto.PARTY_MAX, int(NetProto.SHARE_RANGE), int(NetProto.PARTY_BONUS * 100)], 13, UI.MUTED))
	else:
		for m in members:
			_body.add_child(_member_row(m))
		var lh := UI.hbox(8)
		var ll := UI.label("Loot", 14, UI.TEXT)
		ll.custom_minimum_size.x = 60
		lh.add_child(ll)
		if net.is_leader():
			var ob := OptionButton.new()
			_loot_ob = ob
			ob.add_item("Round robin (shared in turn)")
			ob.add_item("Free for all (killer's drops)")
			ob.selected = 0 if net.party.loot == "round_robin" else 1
			ob.item_selected.connect(func(i: int): net.set_loot("round_robin" if i == 0 else "free"))
			ob.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			lh.add_child(ob)
		else:
			lh.add_child(UI.label("Round robin (shared in turn)" if net.party.loot == "round_robin" else "Free for all (killer's drops)", 14, UI.MUTED))
		_body.add_child(lh)
		_body.add_child(UI.button("Leave party", func(): net.leave_party()))
	_body.add_child(UI.divider())
	var ih := UI.hbox(8)
	var nm := LineEdit.new()
	nm.placeholder_text = "Character name"
	nm.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ih.add_child(nm)
	ih.add_child(UI.button("Invite", func():
		if nm.text.strip_edges() != "":
			net.invite_name(nm.text.strip_edges())))
	_body.add_child(ih)
	_body.add_child(UI.label("Nearby players", 15, UI.GOLD))
	var near := online.nearby(40.0)
	if near.is_empty():
		_body.add_child(UI.label("Nobody within 40 m.", 13, UI.MUTED))
	var mates := {}
	for m in members:
		mates[int(m.id)] = true
	for p in near:
		var h := UI.hbox(6)
		var l := UI.label("%s  Lv %d  ·  %d m" % [p.name, p.level, roundi(p.dist)], 14, UI.TEXT)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(l)
		var pid: int = p.id
		if not mates.has(pid):
			h.add_child(_small("Invite", func(): net.invite(pid)))
		h.add_child(_small("Trade", func(): net.request_trade(pid)))
		_body.add_child(h)


func _member_row(m: Dictionary) -> Control:
	var h := UI.hbox(8)
	var lead := int(m.id) == int(net.party.leader)
	var me := int(m.id) == net.my_id
	var l := UI.label("%s%s  Lv %d%s" % ["★ " if lead else "", m.name, int(m.level), "  (you)" if me else ""], 14, UI.GOLD if lead else UI.TEXT)
	l.custom_minimum_size.x = 200
	h.add_child(l)
	var bars := UI.vbox(2)
	bars.add_child(_bar(Color(0.78, 0.16, 0.14), 110, 8, _frac(m.hp, m.maxhp)))
	bars.add_child(_bar(Color(0.2, 0.4, 0.9), 110, 6, _frac(m.mp, m.maxmp)))
	bars.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(bars)
	if net.is_leader() and not me:
		var id := int(m.id)
		h.add_child(_small("Kick", func(): net.kick(id)))
	return h


# ------------------------------------------------------------------ popups
func _build_popup() -> void:
	popup = PanelContainer.new()
	popup.add_theme_stylebox_override("panel", UI.panel_box(0.96))
	popup.visible = false
	popup.custom_minimum_size = Vector2(380, 0)
	var v := UI.vbox(10)
	popup.add_child(v)
	_popup_text = UI.wrap("", 15, UI.TEXT)
	_popup_text.custom_minimum_size.x = 350
	_popup_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_popup_text)
	var h := UI.hbox(12)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.add_child(UI.button("Accept", func(): _answer(true), 120))
	h.add_child(UI.button("Decline", func(): _answer(false), 120))
	v.add_child(h)
	add_child(popup)


## Shows a yes / no question (queued when one is already open).
func ask(text: String, yes: Callable, no: Callable) -> void:
	_queue.append([text, yes, no])
	if not popup.visible:
		_next_popup()


func _next_popup() -> void:
	if _queue.is_empty():
		popup.visible = false
		return
	var q: Array = _queue.pop_front()
	_popup_text.text = q[0]
	_popup_yes = q[1]
	_popup_no = q[2]
	popup.visible = true
	popup.reset_size()
	var vp := get_viewport_rect().size
	popup.position = Vector2((vp.x - popup.size.x) / 2.0, 120).floor()
	Sound.play("quest_accept")


func _answer(yes: bool) -> void:
	if yes and _popup_yes.is_valid():
		_popup_yes.call()
	elif not yes and _popup_no.is_valid():
		_popup_no.call()
	_next_popup()


func _process(dt: float) -> void:
	_refresh_t -= dt
	if _refresh_t <= 0.0:
		_refresh_t = 1.0
		if net.in_party():
			_rebuild_frames()
		if window.visible and net.is_online():
			# keep distances / bars fresh without rebuilding while typing
			var f := get_viewport().gui_get_focus_owner()
			var menu_open := is_instance_valid(_loot_ob) and _loot_ob.get_popup().visible
			if not menu_open and not (f is LineEdit and window.is_ancestor_of(f)):
				refresh()
