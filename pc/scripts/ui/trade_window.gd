class_name TradeWindow
extends PanelContainer
## The trade window between two players. Click a bag item to put it in your
## offer (up to 8 stacks), click an offered item to take it back, set gold.
## Both players Lock their offers, then both Confirm; any change unlocks both.
## The server does the exchange; offered goods wait in an escrow (TradeLogic)
## so they cannot be sold or used meanwhile, and come back if it is cancelled.

const CELL := 46

var player: Player
var net: NetClient
var hud: Hud
var _title: Label
var _mine: GridContainer
var _theirs: GridContainer
var _bag: GridContainer
var _gold: SpinBox
var _their_gold: Label
var _my_state: Label
var _their_state: Label
var _lock: Button
var _confirm: Button
var _msg: Label
var _state := {}


func setup(p: Player, n: NetClient, h: Hud) -> void:
	player = p
	net = n
	hud = h
	name = "TradeWindow"
	visible = false
	add_theme_stylebox_override("panel", UI.panel_box(0.96))
	var v := UI.vbox(8)
	add_child(v)
	var bar := UI.hbox(8)
	_title = UI.label("Trade", 20, UI.GOLD, true)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(_title)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(28, 28)
	x.pressed.connect(func(): net.trade_cancel())
	bar.add_child(x)
	v.add_child(bar)
	v.add_child(UI.divider())
	var cols := UI.hbox(18)
	v.add_child(cols)
	# your offer
	var a := UI.vbox(6)
	a.add_child(UI.label("Your offer", 16, UI.GOLD))
	_mine = _grid()
	a.add_child(_mine)
	var gh := UI.hbox(6)
	gh.add_child(UI.label("Gold", 14, UI.TEXT))
	_gold = SpinBox.new()
	_gold.max_value = 2_000_000_000
	_gold.step = 1
	_gold.custom_minimum_size.x = 150
	gh.add_child(_gold)
	gh.add_child(UI.button("Set", _set_gold))
	a.add_child(gh)
	_my_state = UI.label("", 13, UI.MUTED)
	a.add_child(_my_state)
	cols.add_child(a)
	# their offer
	var b := UI.vbox(6)
	b.name = "Theirs"
	b.add_child(UI.label("Their offer", 16, UI.GOLD))
	_theirs = _grid()
	b.add_child(_theirs)
	_their_gold = UI.label("Gold 0", 14, UI.TEXT)
	_their_gold.custom_minimum_size.y = 31
	b.add_child(_their_gold)
	_their_state = UI.label("", 13, UI.MUTED)
	b.add_child(_their_state)
	cols.add_child(b)
	v.add_child(UI.divider())
	v.add_child(UI.label("Your bag (click to offer)", 14, UI.TEXT))
	var sc := ScrollContainer.new()
	sc.custom_minimum_size = Vector2(0, 150)
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_bag = GridContainer.new()
	_bag.columns = 10
	_bag.add_theme_constant_override("h_separation", 4)
	_bag.add_theme_constant_override("v_separation", 4)
	sc.add_child(_bag)
	v.add_child(sc)
	var bh := UI.hbox(10)
	_lock = UI.button("Lock offer", func(): net.trade_lock(Items.free_slots(player.c)), 150)
	_confirm = UI.button("Confirm trade", func(): net.trade_confirm(), 150)
	bh.add_child(_lock)
	bh.add_child(_confirm)
	bh.add_child(UI.button("Cancel", func(): net.trade_cancel(), 110))
	v.add_child(bh)
	_msg = UI.label("", 13, UI.MUTED)
	v.add_child(_msg)
	net.trade_opened.connect(_on_open)
	net.trade_state.connect(_on_state)
	net.trade_closed.connect(_on_closed)
	net.trade_done.connect(_on_done)
	net.status_changed.connect(func(_s):
		if visible and not net.is_online():
			_on_closed("Connection to the server lost; the trade was cancelled."))


func _grid() -> GridContainer:
	var g := GridContainer.new()
	g.columns = 4
	g.add_theme_constant_override("h_separation", 4)
	g.add_theme_constant_override("v_separation", 4)
	g.custom_minimum_size = Vector2(4 * CELL + 12, 2 * CELL + 4)
	return g


func _cell(e, cb: Callable, tip: String) -> Control:
	var b := Button.new()
	b.custom_minimum_size = Vector2(CELL, CELL)
	b.focus_mode = Control.FOCUS_NONE
	var ic := ItemIcon.new()
	ic.set_anchors_preset(Control.PRESET_FULL_RECT)
	ic.offset_left = 4
	ic.offset_top = 4
	ic.offset_right = -4
	ic.offset_bottom = -4
	ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	b.add_child(ic)
	if e != null:
		ic.set_item(String(e.key), int(e.n))
		b.tooltip_text = tip
		if cb.is_valid():
			b.pressed.connect(cb)
	else:
		b.disabled = true
	return b


func _tip(e) -> String:
	var plus := int(e.get("plus", 0))
	var t := Items.tooltip(player.c, String(e.key), int(e.n), plus)
	return t if t != "" else String(e.key)


# ------------------------------------------------------------------ events
func _on_open(_with: int, n: String) -> void:
	_title.text = "Trade with %s" % n
	_state = {}
	_msg.text = "Click your bag items to offer them. Both lock, then both confirm."
	visible = true
	_rebuild()
	reset_size()
	var vp := get_viewport_rect().size
	position = ((vp - size) / 2.0 - Vector2(0, 40)).floor().max(Vector2(8, 8))
	Sound.play("quest_accept")


func _on_state(st: Dictionary) -> void:
	_state = st
	_rebuild()


func _on_closed(text: String) -> void:
	var lost := TradeLogic.restore(player.c)
	for it in lost:
		player.spawn_drops(player.global_position, 0, [[String(it.key), int(it.n)]])
	visible = false
	hud.chat.post("system", text, UI.MUTED)
	player.changed.emit()
	player.save()


func _on_done(m: Dictionary) -> void:
	var got: Dictionary = m.get("get", {})
	var left := TradeLogic.complete(player.c, got)
	for it in left:
		player.spawn_drops(player.global_position, 0, [[String(it.key), int(it.n)]])
	visible = false
	var parts: PackedStringArray = []
	for it in got.get("items", []):
		parts.append("%s ×%d" % [Items.item(String(it.key)).get("name", it.key), int(it.n)])
	if int(got.get("gold", 0)) > 0:
		parts.append("%s gold" % Economy.fmt(int(got.gold)))
	hud.chat.post("system", "Trade with %s done. You received: %s." % [m.get("with", "?"), ", ".join(parts) if not parts.is_empty() else "nothing"], UI.GREEN)
	Sound.play("coin")
	player.changed.emit()
	player.save()


# ------------------------------------------------------------------ actions
func _send() -> void:
	var o := TradeLogic.offer(player.c)
	net.trade_offer(o.items, int(o.gold))
	_rebuild()
	player.changed.emit()


func _put(idx: int) -> void:
	var err := TradeLogic.put_item(player.c, idx)
	if err != "":
		_msg.text = err
		return
	_send()


func _take(i: int) -> void:
	var err := TradeLogic.take_item(player.c, i)
	if err != "":
		_msg.text = err
		return
	_send()


func _set_gold() -> void:
	var err := TradeLogic.set_gold(player.c, int(_gold.value))
	if err != "":
		_msg.text = err
		_gold.value = int(TradeLogic.escrow(player.c).gold)
		return
	_send()


func _rebuild() -> void:
	for g in [_mine, _theirs, _bag]:
		for ch in g.get_children():
			ch.queue_free()
	var esc := TradeLogic.escrow(player.c)
	var my_lock := bool(_state.get("my_lock", false))
	for i in TradeLogic.SLOTS:
		var e = esc.items[i] if i < esc.items.size() else null
		var idx: int = i
		_mine.add_child(_cell(e, (func(): _take(idx)) if not my_lock else Callable(), _tip(e) if e != null else ""))
	var theirs: Dictionary = _state.get("theirs", {})
	var titems: Array = theirs.get("items", [])
	for i in TradeLogic.SLOTS:
		var e = titems[i] if i < titems.size() else null
		_theirs.add_child(_cell(e, Callable(), _tip(e) if e != null else ""))
	_their_gold.text = "Gold %s" % Economy.fmt(int(theirs.get("gold", 0)))
	for i in player.c.inv.size():
		var e = player.c.inv[i]
		if e == null:
			continue
		var idx: int = i
		_bag.add_child(_cell(e, (func(): _put(idx)) if not my_lock else Callable(), _tip(e)))
	_gold.editable = not my_lock
	if not _gold.get_line_edit().has_focus():
		_gold.value = int(esc.gold)
	var their_lock := bool(_state.get("their_lock", false))
	_my_state.text = "Confirmed" if _state.get("my_ok", false) else ("Locked" if my_lock else "Not locked")
	_their_state.text = "Confirmed" if _state.get("their_ok", false) else ("Locked" if their_lock else "Not locked")
	_my_state.add_theme_color_override("font_color", UI.GREEN if my_lock else UI.MUTED)
	_their_state.add_theme_color_override("font_color", UI.GREEN if their_lock else UI.MUTED)
	_lock.text = "Unlock" if my_lock else "Lock offer"
	_confirm.disabled = not (my_lock and their_lock) or bool(_state.get("my_ok", false))
