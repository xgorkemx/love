class_name ItemMallWindow
extends Control
## The Item Mall (F10 or the Mall button). Opening it first asks for
## confirmation, because the world keeps running while it is open: Yes opens
## the mall, No closes the question. Purchases go through ItemMall / Economy.

var player: Player
var _ask: PanelContainer
var _mall: PanelContainer
var _tab := "supplies"
var _tab_btns := {}
var _list: VBoxContainer
var _gold: Label
var _msg: Label


func setup(p: Player) -> void:
	player = p
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_ask()
	_build_mall()
	hide_all()


func is_open() -> bool:
	return _ask.visible or _mall.visible


## F10 / Mall button: ask first, or close whatever is open.
func toggle() -> void:
	if is_open():
		hide_all()
	else:
		_ask.visible = true
		_center(_ask)


func hide_all() -> void:
	_ask.visible = false
	_mall.visible = false


func open_mall() -> void:
	_ask.visible = false
	_mall.visible = true
	_msg.text = ""
	_refresh()
	_center(_mall)


func _center(p: Control) -> void:
	p.reset_size()
	var vp := get_viewport_rect().size
	p.position = ((vp - p.size) / 2.0).floor()


static func _banner(title: String, sub: String) -> PanelContainer:
	var v := UI.vbox(0)
	var t := UI.label(title, 30, UI.GOLD, true)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(t)
	var s := UI.label(sub, 13, Color(0.86, 0.78, 0.55))
	s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(s)
	var p := PanelContainer.new()
	var sb := UI.button_box(Color(0.3, 0.24, 0.13), Color(0.85, 0.68, 0.32), 2)
	sb.content_margin_left = 34
	sb.content_margin_right = 34
	p.add_theme_stylebox_override("panel", sb)
	p.add_child(v)
	return p


func _build_ask() -> void:
	var v := UI.vbox(14)
	var title := UI.label("Enter Item Mall", 20, UI.PAPER, true)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(title)
	v.add_child(UI.divider())
	var c := CenterContainer.new()
	c.add_child(_banner("ITEM MALL", "Jade Caravan item shop"))
	v.add_child(c)
	var t := UI.wrap("The world does not stop while the Item Mall is open:\nmonsters and other players can still attack you.\nIt is safest to use it inside a city.", 15, UI.TEXT)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.custom_minimum_size.x = 440
	v.add_child(t)
	var h := UI.hbox(16)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	var yes := UI.button("Yes", open_mall, 120)
	yes.name = "Yes"
	var no := UI.button("No", hide_all, 120)
	no.name = "No"
	h.add_child(yes)
	h.add_child(no)
	v.add_child(h)
	_ask = UI.panel(v, 0.95)
	_ask.name = "MallConfirm"
	add_child(_ask)


func _build_mall() -> void:
	var v := UI.vbox(10)
	var top := UI.hbox(10)
	var c := CenterContainer.new()
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.add_child(_banner("ITEM MALL", "Jade Caravan item shop"))
	top.add_child(c)
	var x := UI.button("×", hide_all)
	x.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	top.add_child(x)
	v.add_child(top)
	var tabs := UI.hbox(6)
	for t: String in ItemMall.TABS:
		var b := UI.button(ItemMall.TAB_LABEL[t], func():
			_tab = t
			_msg.text = ""
			_refresh(), 130)
		b.toggle_mode = true
		_tab_btns[t] = b
		tabs.add_child(b)
	v.add_child(tabs)
	_list = UI.vbox(6)
	_list.custom_minimum_size = Vector2(520, 0)
	v.add_child(_list)
	v.add_child(UI.divider())
	_msg = UI.wrap("", 14, UI.GOLD)
	v.add_child(_msg)
	_gold = UI.label("", 16, UI.GOLD)
	v.add_child(_gold)
	_mall = UI.panel(v, 0.95)
	_mall.name = "ItemMall"
	add_child(_mall)


func _refresh() -> void:
	for t: String in _tab_btns:
		_tab_btns[t].button_pressed = t == _tab
	for ch in _list.get_children():
		ch.queue_free()
	for e: Dictionary in ItemMall.entries(player.c, _tab):
		var row := UI.hbox(10)
		var ic := UI.label(e.icon, 26)
		ic.custom_minimum_size.x = 40
		row.add_child(ic)
		var tv := UI.vbox(0)
		tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tv.add_child(UI.label(e.name, 16, UI.PAPER))
		tv.add_child(UI.label(e.desc, 12, UI.MUTED))
		row.add_child(tv)
		var pr := UI.label("%s gold" % Economy.fmt(e.price), 15, UI.GOLD)
		pr.custom_minimum_size.x = 110
		pr.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		row.add_child(pr)
		var id: String = e.id
		var b := UI.button("Worn" if e.owned else "Buy", func(): _buy(id), 80)
		b.disabled = e.owned
		row.add_child(b)
		_list.add_child(row)
	_gold.text = "%s gold%s" % [Economy.fmt(Economy.balance(player.c)), "  (test mode)" if Economy.TEST_MODE else ""]
	_mall.reset_size()


func _buy(id: String) -> void:
	var r := player.buy_from_mall(id)
	_msg.text = r.msg
	_msg.add_theme_color_override("font_color", UI.GOLD if r.ok else UI.RED)
	_refresh()
