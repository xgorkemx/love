class_name AlchemyWindow
extends PanelContainer
## The alchemy window (K, or the Alchemy button in the inventory): three tabs
## (Magic Stone, Attribute Stone, Elixir), an item slot, a material slot and
## helper slots filled by dragging from the bag (or right-clicking a bag item
## while the window is open). It shows the success chance, what a failure
## does and what the helpers protect before every attempt, then runs the
## attempt: a short process animation, after which the request goes to
## Player.alchemy, which online asks the game server; the window shows
## whatever result comes back. The window never decides a result.
##
## Parts: AlchemyWindow (window, tab controller, result handler),
## AlchemyWindow.Slot (one drop slot), Alchemy (rules, validation,
## materials), Player.alchemy / GameServer._alchemy (the attempt).

signal closed

const TEAL := Color("3fd0c9")
const TEAL_DIM := Color("1f6f6b")
const STEEL := Color(0.16, 0.17, 0.19, 0.97)
const STEEL_LIGHT := Color(0.24, 0.26, 0.29)
const TAB_INFO := {
	"magic": ["Magic Stone", "Magic stones add a lasting bonus to one piece: attack, defence, critical, hit rate, parry, HP or MP. Each stone fits only some kinds of equipment, and every stone used raises the bonus up to its limit. A stone that does not take is used up, but the item is never harmed."],
	"attr": ["Attribute Stone", "Attribute stones give a piece an element. On a weapon every hit adds fire, frost, lightning, shadow or crushing damage; on armour, shields and accessories they give resistance or defence. A piece carries one element: an Elemental Stone lets a new one replace it."],
	"elixir": ["Elixir", "Elixirs raise a piece's enhancement level by one, up to +10, and every level adds to its base stats. Use the elixir for the item's kind. The higher the level, the lower the chance; a failure can keep, lower or destroy the item. Helper stones protect against these outcomes."],
}
const TAB_ORDER := ["magic", "attr", "elixir"]
const HELPER_SLOTS := 3

enum State { IDLE, CONFIRM, PROCESSING, WAITING, RESULT }

var player: Player
var tab := "elixir"
var state := State.IDLE
var item_idx := -1               # bag slot of the piece
var main_key := ""
var helper_keys: Array = []      # one key per helper slot ("" = empty)
var compact := false             # small screens: one column, larger hit targets

var _tabs := {}
var _desc: Label
var _item_slot: Slot
var _main_slot: Slot
var _helper_slots: Array[Slot] = []
var _item_name: Label
var _levels: Label
var _rate: Label
var _fail: Label
var _protect: Label
var _needs: VBoxContainer
var _bar: ProcessBar
var _altar: Altar
var _start: Button
var _cancel: Button
var _status: Label
var _banner: Label
var _confirm: PanelContainer
var _confirm_text: Label
var _t := 0.0
var _result: Dictionary = {}
var _pending := false
var _drag_from := Vector2.INF


# ------------------------------------------------------------------ slots
## One drop slot: "item" (a piece), "main" (elixir / stone) or "helper".
class Slot:
	extends Panel
	var win: AlchemyWindow
	var role := "item"
	var n := 0                    # helper slot number
	var icon: ItemIcon
	var flash := 0.0
	var flash_col := Color.WHITE

	func _init(w: AlchemyWindow, r: String, px: int, i := 0) -> void:
		win = w
		role = r
		n = i
		custom_minimum_size = Vector2(px, px)
		mouse_filter = Control.MOUSE_FILTER_STOP
		icon = ItemIcon.new()
		icon.set_anchors_preset(Control.PRESET_FULL_RECT)
		icon.offset_left = 5
		icon.offset_top = 5
		icon.offset_right = -5
		icon.offset_bottom = -5
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(icon)
		tooltip_text = " "

	func key() -> String:
		match role:
			"item":
				var e = win._piece_entry()
				return String(e.key) if e else ""
			"main":
				return win.main_key
		return String(win.helper_keys[n])

	func _can_drop_data(_p: Vector2, d: Variant) -> bool:
		return win.state in [State.IDLE, State.RESULT] and d is Dictionary and d.has("from") \
			and d.from is InventoryWindow.Slot and d.from.kind == "bag" and d.from.entry() != null

	func _drop_data(_p: Vector2, d: Variant) -> void:
		win.place(d.from.index, role, n)

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and (e.button_index == MOUSE_BUTTON_RIGHT or e.double_click):
			win.take_out(role, n)
			accept_event()

	func _make_custom_tooltip(_t: String) -> Object:
		var k := key()
		var v := UI.vbox(2)
		if k == "":
			v.add_child(UI.label(win._slot_hint(role), 13, UI.MUTED))
			return UI.panel(v, 0.95)
		var it := Items.item(k)
		var plus := 0
		var opts := {}
		if role == "item":
			var e = win._piece_entry()
			plus = int(e.get("plus", 0))
			opts = e.get("opts", {})
		v.add_child(UI.label(String(it.name) + (" +%d" % plus if plus > 0 else ""), 15, Items.rarity_color(it), true))
		for line in Items.tooltip(win.player.c, k, 1, plus, opts).split("\n").slice(1):
			if line.begins_with("Price") or line.begins_with("Sell"):
				continue
			v.add_child(UI.label(line, 13, AlchemyWindow.TEAL if line.begins_with("◆") else UI.TEXT))
		v.add_child(UI.label("Right-click to take it out.", 11, UI.MUTED))
		return UI.panel(v, 0.95)

	func refresh() -> void:
		var k := key()
		if k == "":
			icon.set_ghost({"item": "sword", "main": "elixir" if win.tab == "elixir" else ("gem" if win.tab == "magic" else "orb"), "helper": "rune"}[role])
		else:
			icon.set_item(k, 1 if role == "item" else Items.count(win.player.c, k))
		queue_redraw()

	func _process(dt: float) -> void:
		if flash > 0.0:
			flash = maxf(0.0, flash - dt * 2.0)
			queue_redraw()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		var filled := key() != ""
		draw_rect(r, Color(0.09, 0.1, 0.11) if filled else Color(0.06, 0.065, 0.075))
		var col := AlchemyWindow.TEAL if filled else Color(0.32, 0.35, 0.38)
		if role == "item" and filled:
			col = Items.rarity_color(Items.item(key()))
		draw_rect(r.grow(-1), col.darkened(0.2), false, 2.0 if filled else 1.0)
		# metal corner studs
		for c in [Vector2(4, 4), Vector2(size.x - 4, 4), Vector2(4, size.y - 4), size - Vector2(4, 4)]:
			draw_circle(c, 2.0, Color(0.55, 0.58, 0.62))
		if flash > 0.0:
			draw_rect(r, Color(flash_col, flash * 0.45))
			draw_rect(r.grow(-1), Color(flash_col, flash), false, 3.0)


## The progress bar: turquoise fill with a moving shine.
class ProcessBar:
	extends Control
	var value := 0.0
	var col := AlchemyWindow.TEAL
	var _shine := 0.0

	func _process(dt: float) -> void:
		_shine = fmod(_shine + dt * 0.9, 1.4)
		queue_redraw()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		draw_rect(r, Color(0.04, 0.045, 0.05))
		var w := size.x * clampf(value, 0.0, 1.0)
		if w > 1.0:
			draw_rect(Rect2(0, 0, w, size.y), col.darkened(0.35))
			draw_rect(Rect2(0, 0, w, size.y * 0.45), col.darkened(0.05))
			var sx := (_shine - 0.2) * size.x
			if sx < w:
				draw_rect(Rect2(clampf(sx, 0, w), 0, minf(size.x * 0.08, w - clampf(sx, 0, w)), size.y), Color(1, 1, 1, 0.25))
		draw_rect(r, Color(0.45, 0.48, 0.52), false, 1.0)
		var t := "%d%%" % roundi(value * 100.0)
		var f := get_theme_default_font()
		draw_string(f, Vector2(0, size.y / 2.0 + 5), t, HORIZONTAL_ALIGNMENT_CENTER, size.x, 13, Color(0.95, 0.98, 1.0))


## The circle between the slots: runes that turn while the process runs and
## burst gold (success) or red (failure).
class Altar:
	extends Control
	var spin := 0.0
	var speed := 0.25
	var glow := 0.0
	var glow_col := AlchemyWindow.TEAL
	var burst := 0.0
	var burst_col := Color.GOLD

	func _process(dt: float) -> void:
		spin += dt * speed
		burst = maxf(0.0, burst - dt * 1.2)
		queue_redraw()

	func _draw() -> void:
		var c := size / 2.0
		var r := minf(size.x, size.y) * 0.42
		draw_circle(c, r * 1.05, Color(0.05, 0.055, 0.06))
		draw_arc(c, r, 0, TAU, 64, Color(0.4, 0.43, 0.47), 2.0)
		draw_arc(c, r * 0.72, 0, TAU, 48, Color(glow_col, 0.35 + glow * 0.6), 1.5 + glow * 2.0)
		for i in 8:
			var a := spin + i * TAU / 8.0
			var p := c + Vector2(cos(a), sin(a)) * r * 0.86
			draw_circle(p, 3.0 + glow * 2.0, Color(glow_col, 0.5 + glow * 0.5))
		for i in 3:
			var a := -spin * 1.7 + i * TAU / 3.0
			var p1 := c + Vector2(cos(a), sin(a)) * r * 0.6
			var p2 := c + Vector2(cos(a + TAU / 3.0), sin(a + TAU / 3.0)) * r * 0.6
			draw_line(p1, p2, Color(glow_col, 0.3 + glow * 0.6), 1.5)
		if glow > 0.0:
			draw_circle(c, r * 0.3 * (0.8 + glow * 0.4), Color(glow_col, 0.25 * glow))
		if burst > 0.0:
			var k := 1.0 - burst
			draw_arc(c, r * (0.3 + k * 1.2), 0, TAU, 64, Color(burst_col, burst), 4.0 * burst + 1.0)
			for i in 12:
				var a := i * TAU / 12.0 + 0.2
				draw_line(c + Vector2(cos(a), sin(a)) * r * (0.2 + k), c + Vector2(cos(a), sin(a)) * r * (0.45 + k * 1.3), Color(burst_col, burst), 2.0)


# ------------------------------------------------------------------ build
func setup(p: Player) -> void:
	player = p
	helper_keys.resize(HELPER_SLOTS)
	helper_keys.fill("")
	add_theme_stylebox_override("panel", _frame_box())
	mouse_filter = Control.MOUSE_FILTER_STOP
	var root := UI.vbox(8)
	add_child(root)
	# title bar (drag to move)
	var title := HBoxContainer.new()
	title.name = "TitleBar"
	title.mouse_filter = Control.MOUSE_FILTER_STOP
	title.gui_input.connect(_title_input)
	var t := UI.label("Alchemy", 22, Color(0.86, 0.92, 0.95), true)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title.add_child(t)
	var x := _btn("✕", close, 30)
	x.name = "Close"
	title.add_child(x)
	root.add_child(title)
	# tabs
	var tabs := UI.hbox(4)
	for k in TAB_ORDER:
		var b := _btn(TAB_INFO[k][0], set_tab.bind(k), 150)
		b.toggle_mode = true
		b.name = "Tab_" + k
		tabs.add_child(b)
		_tabs[k] = b
	root.add_child(tabs)
	# description
	_desc = UI.wrap("", 13, Color(0.78, 0.84, 0.86))
	_desc.custom_minimum_size = Vector2(470, 0)
	root.add_child(_well(_desc))
	# slots around the altar
	var mid := UI.hbox(14)
	mid.alignment = BoxContainer.ALIGNMENT_CENTER
	var left := UI.vbox(4)
	left.add_child(_caption("Item"))
	_item_slot = Slot.new(self, "item", 76)
	_item_slot.name = "ItemSlot"
	left.add_child(_item_slot)
	_item_name = UI.label("", 13, UI.TEXT, true)
	_item_name.custom_minimum_size = Vector2(130, 0)
	_item_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	left.add_child(_item_name)
	_levels = UI.label("", 14, TEAL, true)
	left.add_child(_levels)
	mid.add_child(left)
	_altar = Altar.new()
	_altar.custom_minimum_size = Vector2(120, 120)
	mid.add_child(_altar)
	var right := UI.vbox(4)
	right.add_child(_caption("Material"))
	_main_slot = Slot.new(self, "main", 64)
	_main_slot.name = "MainSlot"
	right.add_child(_main_slot)
	right.add_child(_caption("Helpers"))
	var hb := UI.hbox(4)
	for i in HELPER_SLOTS:
		var s := Slot.new(self, "helper", 44, i)
		s.name = "Helper%d" % i
		hb.add_child(s)
		_helper_slots.append(s)
	right.add_child(hb)
	mid.add_child(right)
	root.add_child(mid)
	# chance, outcome, protection, materials
	var info := UI.vbox(3)
	_rate = UI.label("", 18, TEAL, true)
	_rate.mouse_filter = Control.MOUSE_FILTER_PASS
	_rate.tooltip_text = "The chance decided by the server for this attempt (helpers included)."
	info.add_child(_rate)
	_fail = UI.wrap("", 13, UI.RED)
	info.add_child(_fail)
	_protect = UI.wrap("", 13, TEAL)
	info.add_child(_protect)
	_needs = UI.vbox(1)
	info.add_child(_needs)
	root.add_child(_well(info))
	_bar = ProcessBar.new()
	_bar.custom_minimum_size = Vector2(0, 20)
	root.add_child(_bar)
	_status = UI.label("", 13, UI.MUTED)
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	root.add_child(_status)
	var bot := UI.hbox(8)
	bot.alignment = BoxContainer.ALIGNMENT_CENTER
	_start = _btn("Start", start, 120)
	_start.name = "Start"
	bot.add_child(_start)
	_cancel = _btn("Cancel", cancel, 110)
	_cancel.name = "Cancel"
	bot.add_child(_cancel)
	var cl := _btn("Close", close, 100)
	cl.name = "CloseButton"
	bot.add_child(cl)
	root.add_child(bot)
	# result banner (over everything) and the confirmation box
	_banner = UI.label("", 34, Color.GOLD, true)
	_banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_banner.add_theme_constant_override("outline_size", 8)
	_banner.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_banner.visible = false
	_confirm_text = UI.wrap("", 14, UI.TEXT)
	_confirm_text.custom_minimum_size = Vector2(380, 0)
	var cv := UI.vbox(10)
	cv.add_child(UI.label("Confirm the attempt", 17, TEAL, true))
	cv.add_child(_confirm_text)
	var ch := UI.hbox(10)
	ch.alignment = BoxContainer.ALIGNMENT_CENTER
	var ok := _btn("Confirm", confirm, 120)
	ok.name = "Confirm"
	ch.add_child(ok)
	ch.add_child(_btn("Back", cancel, 100))
	cv.add_child(ch)
	_confirm = PanelContainer.new()
	_confirm.add_theme_stylebox_override("panel", _frame_box(TEAL))
	_confirm.add_child(cv)
	_confirm.visible = false
	add_child(_overlay([_confirm, _banner]))
	player.alchemy_result.connect(_on_result)
	player.changed.connect(func(): if visible and state != State.PROCESSING: refresh())
	set_tab(tab)


## A full-size layer over the window, centring its children.
func _overlay(kids: Array) -> Control:
	var c := CenterContainer.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for k in kids:
		c.add_child(k)
	return c


func _btn(text: String, cb: Callable, w := 0) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(w, 34 if not compact else 44)
	b.add_theme_stylebox_override("normal", _button_box(Color(0.2, 0.215, 0.235), Color(0.4, 0.43, 0.47)))
	b.add_theme_stylebox_override("hover", _button_box(Color(0.25, 0.27, 0.3), TEAL_DIM))
	b.add_theme_stylebox_override("pressed", _button_box(Color(0.1, 0.3, 0.3), TEAL))
	b.add_theme_stylebox_override("disabled", _button_box(Color(0.13, 0.135, 0.145), Color(0.25, 0.26, 0.28)))
	b.add_theme_color_override("font_pressed_color", Color(0.85, 1.0, 0.98))
	b.add_theme_color_override("font_hover_color", Color(0.85, 1.0, 0.98))
	b.pressed.connect(func(): Sound.play("click"); cb.call())
	return b


func _caption(t: String) -> Label:
	return UI.label(t, 12, Color(0.62, 0.68, 0.72))


func _well(c: Control) -> PanelContainer:
	var p := PanelContainer.new()
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.07, 0.075, 0.085, 0.95)
	b.border_color = Color(0.3, 0.32, 0.35)
	b.set_border_width_all(1)
	b.set_corner_radius_all(3)
	b.set_content_margin_all(8)
	p.add_theme_stylebox_override("panel", b)
	p.add_child(c)
	return p


func _frame_box(border := Color(0.48, 0.52, 0.56)) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = STEEL
	b.border_color = border
	b.set_border_width_all(2)
	b.set_corner_radius_all(5)
	b.shadow_color = Color(0, 0, 0, 0.6)
	b.shadow_size = 12
	b.set_content_margin_all(14)
	return b


func _button_box(bg: Color, border: Color) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = bg
	b.border_color = border
	b.set_border_width_all(1)
	b.set_corner_radius_all(3)
	b.set_content_margin_all(6)
	return b


func _slot_hint(role: String) -> String:
	match role:
		"item": return "Drop a weapon, armour, shield or accessory from your bag here."
		"main": return {"elixir": "Drop an elixir for this kind of item here.", "magic": "Drop a magic stone here.", "attr": "Drop an attribute stone here."}[tab]
	var names := PackedStringArray()
	for k in Alchemy.helpers_for(tab):
		names.append(String(Items.item(k).get("name", k)))
	return "Optional helper: " + ", ".join(names) + "."


# ------------------------------------------------------------------ open / close
func open() -> void:
	if visible:
		return
	visible = true
	_fit()
	pivot_offset = size / 2.0
	scale = Vector2(0.85, 0.85) * _fit_scale()
	modulate.a = 0.0
	var tw := create_tween().set_parallel().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(self, "scale", Vector2.ONE * _fit_scale(), 0.22)
	tw.tween_property(self, "modulate:a", 1.0, 0.18)
	Sound.play_file(_sound("open"))
	refresh()


func close() -> void:
	if not visible or state in [State.WAITING]:
		if state == State.WAITING:
			_status.text = "Waiting for the server's answer…"
		return
	if state == State.PROCESSING:
		cancel()
	Sound.play_file(_sound("close"))
	var tw := create_tween().set_parallel()
	tw.tween_property(self, "scale", scale * 0.9, 0.14)
	tw.tween_property(self, "modulate:a", 0.0, 0.14)
	await tw.finished
	visible = false
	scale = Vector2.ONE * _fit_scale()
	modulate.a = 1.0
	item_idx = -1
	main_key = ""
	helper_keys.fill("")
	_unlock()
	state = State.IDLE
	closed.emit()


## Small windows (phones, tablets, 720p): scale the window down to fit.
func _fit_scale() -> float:
	var vp := get_viewport_rect().size if is_inside_tree() else Vector2(1600, 900)
	var need := get_combined_minimum_size()
	if need.x <= 0.0 or need.y <= 0.0:
		return 1.0
	return clampf(minf((vp.x * 0.96) / need.x, (vp.y * 0.94) / need.y), 0.55, 1.0)


func _fit() -> void:
	reset_size()
	var vp := get_viewport_rect().size
	var s := _fit_scale()
	compact = s < 0.8
	position = ((vp - size * s) / 2.0).floor()


func _sound(k: String) -> String:
	return String(Alchemy.cfg().get("sounds", {}).get(k, ""))


func _title_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag_from = get_global_mouse_position() - position if e.pressed else Vector2.INF
	elif e is InputEventMouseMotion and _drag_from != Vector2.INF:
		var vp := get_viewport_rect().size
		position = (get_global_mouse_position() - _drag_from).clamp(Vector2(-size.x * 0.5, 0), vp - Vector2(60, 40))


# ------------------------------------------------------------------ tabs
func set_tab(k: String) -> void:
	if state in [State.PROCESSING, State.WAITING]:
		return
	if k != tab:
		main_key = ""
		helper_keys.fill("")
	tab = k
	state = State.IDLE
	for t in _tabs:
		_tabs[t].button_pressed = t == k
		_tabs[t].add_theme_color_override("font_color", TEAL if t == k else Color(0.75, 0.78, 0.8))
	_desc.text = TAB_INFO[k][1]
	refresh()


# ------------------------------------------------------------------ placing
func _piece_entry():
	if item_idx < 0 or item_idx >= player.c.inv.size():
		return null
	var e = player.c.inv[item_idx]
	return e if e != null and not Alchemy.category(Items.item(String(e.key))).is_empty() else null


## Put bag item `idx` into a slot (role "" picks the right one). Invalid
## items are refused with a reason and a red flash.
func place(idx: int, role := "", n := -1) -> void:
	if state in [State.PROCESSING, State.WAITING, State.CONFIRM]:
		return
	if state == State.RESULT:
		state = State.IDLE
	var e = player.c.inv[idx] if idx >= 0 and idx < player.c.inv.size() else null
	if e == null:
		return
	var k := String(e.key)
	var it := Items.item(k)
	var is_piece := not Alchemy.category(it).is_empty()
	var group := String(it.get("alch", ""))
	if role == "":
		if is_piece:
			role = "item"
		elif k in Alchemy.mains_for(tab):
			role = "main"
		elif k in Alchemy.helpers_for(tab):
			role = "helper"
		else:
			# a material of another tab: switch to it
			for t in TAB_ORDER:
				if k in Alchemy.mains_for(t) or k in Alchemy.helpers_for(t):
					set_tab(t)
					place(idx, "", -1)
					return
	var slot := _slot_of(role, n)
	var why := ""
	match role:
		"item":
			if not is_piece:
				why = "Only weapons, armour, shields and accessories go in the item slot."
		"main":
			if not k in Alchemy.mains_for(tab):
				why = "%s does not go in the %s slot." % [String(it.get("name", k)), TAB_INFO[tab][0].to_lower()] if group != "" else "That is not an alchemy material."
		"helper":
			if not k in Alchemy.helpers_for(tab):
				why = "%s cannot help here." % String(it.get("name", k))
			elif k in helper_keys:
				why = "That helper is already placed."
		_:
			why = "Nothing goes there."
	if why == "":
		why = _compat(role, k)
	if why != "":
		_reject(slot, why)
		return
	match role:
		"item": item_idx = idx
		"main": main_key = k
		"helper":
			if n < 0:
				n = helper_keys.find("")
				if n < 0:
					n = HELPER_SLOTS - 1
			helper_keys[n] = k
			slot = _helper_slots[n]
	Sound.play_file(_sound("place"))
	_pulse(slot, TEAL)
	_status.text = ""
	refresh()


## The piece and the main material must suit each other (checked again by
## the rules and the server).
func _compat(role: String, k: String) -> String:
	var piece_key := k if role == "item" else (String(_piece_entry().key) if _piece_entry() else "")
	var mat := main_key if role == "item" else (k if role == "main" else "")
	if piece_key == "" or mat == "":
		return ""
	var cat := Alchemy.category(Items.item(piece_key))
	var m := Alchemy.material(mat)
	if m.group == "elixirs" and String(m.category) != cat:
		return "%s only works on %s." % [String(m.name), Alchemy.category_label(String(m.category))]
	if m.group == "magic_stones" and not cat in m.fits:
		return "%s does not fit %s." % [String(m.name), Alchemy.category_label(cat)]
	return ""


func take_out(role: String, n := 0) -> void:
	if state in [State.PROCESSING, State.WAITING, State.CONFIRM]:
		return
	match role:
		"item": item_idx = -1
		"main": main_key = ""
		"helper": helper_keys[n] = ""
	state = State.IDLE
	refresh()


func _slot_of(role: String, n: int) -> Slot:
	match role:
		"item": return _item_slot
		"main": return _main_slot
	return _helper_slots[clampi(n, 0, HELPER_SLOTS - 1)] if n >= 0 else _helper_slots[maxi(0, helper_keys.find(""))]


func _reject(slot: Slot, why: String) -> void:
	_status.text = why
	_status.add_theme_color_override("font_color", UI.RED)
	if slot:
		_pulse(slot, UI.RED)
		var x := slot.position.x
		var tw := slot.create_tween()
		for i in 3:
			tw.tween_property(slot, "position:x", x + 5, 0.03)
			tw.tween_property(slot, "position:x", x - 5, 0.03)
		tw.tween_property(slot, "position:x", x, 0.03)
	player.message.emit(why, UI.RED)


func _pulse(slot: Slot, col: Color) -> void:
	if slot:
		slot.flash = 1.0
		slot.flash_col = col


# ------------------------------------------------------------------ state
func request() -> Dictionary:
	var extra: Array = []
	for k in helper_keys:
		if k != "":
			extra.append(k)
	return {"tab": tab, "idx": item_idx, "main": main_key, "extra": extra}


## Bag slots the window holds: locked against selling, moving and trading.
func _lock() -> void:
	var l: Array = []
	if _piece_entry() != null:
		l.append(item_idx)
	for k in [main_key] + helper_keys:
		if k != "":
			for i in player.c.inv.size():
				var e = player.c.inv[i]
				if e != null and String(e.key) == k:
					l.append(i)
	if l != player.alchemy_lock:
		player.alchemy_lock = l
		player.changed.emit()        # the bag shows the held slots


func _unlock() -> void:
	if not player.alchemy_lock.is_empty():
		player.alchemy_lock = []
		player.changed.emit()


func refresh() -> void:
	if not player:
		return
	if item_idx >= 0 and _piece_entry() == null:
		item_idx = -1
	if main_key != "" and Items.count(player.c, main_key) <= 0:
		main_key = ""
	for i in HELPER_SLOTS:
		if helper_keys[i] != "" and Items.count(player.c, helper_keys[i]) <= 0:
			helper_keys[i] = ""
	_lock()
	_item_slot.refresh()
	_main_slot.refresh()
	for s in _helper_slots:
		s.refresh()
	var e = _piece_entry()
	if e:
		var it := Items.item(String(e.key))
		var plus := int(e.get("plus", 0))
		_item_name.text = String(it.name) + (" +%d" % plus if plus > 0 else "")
		_item_name.add_theme_color_override("font_color", Items.rarity_color(it))
		if tab == "elixir":
			_levels.text = ("+%d  →  +%d" % [plus, plus + 1]) if plus < Alchemy.max_plus() else "+%d  (maximum)" % plus
		else:
			_levels.text = "+%d" % plus
	else:
		_item_name.text = "Empty"
		_item_name.add_theme_color_override("font_color", UI.MUTED)
		_levels.text = ""
	var pv := Alchemy.preview(player.c, request())
	var ready: bool = pv.ok
	var maxed: bool = tab == "elixir" and e != null and int(e.get("plus", 0)) >= Alchemy.max_plus()
	if maxed:
		_rate.text = "Maximum enhancement reached (+%d)." % Alchemy.max_plus()
		_rate.add_theme_color_override("font_color", Color(1.0, 0.85, 0.4))
	elif e and main_key != "":
		_rate.text = "Success chance: %s%%" % _pct(float(pv.rate))
		_rate.add_theme_color_override("font_color", _rate_col(float(pv.rate)))
		if tab != "elixir" and pv.has("roll"):
			var lbl := String(pv.get("opt_label", ""))
			_rate.text += "   ·   adds %d–%d (now %d / %d)" % [int(pv.roll[0]), int(pv.roll[1]), int(pv.get("opt_now", 0)), int(pv.get("cap", 0))]
			_rate.tooltip_text = lbl.replace("{v}", "N")
	elif e and tab == "elixir" and int(e.get("plus", 0)) < Alchemy.max_plus():
		var nxt := int(e.get("plus", 0)) + 1
		_rate.text = "Success chance at +%d: %s%%" % [nxt, _pct(float(Alchemy.cfg().get("rates", {}).get(str(nxt), 0)))]
		_rate.add_theme_color_override("font_color", UI.MUTED)
	else:
		_rate.text = "Place an item and a material."
		_rate.add_theme_color_override("font_color", UI.MUTED)
	_fail.text = String(pv.get("fail", "")) if e and main_key != "" and not maxed else ""
	_fail.add_theme_color_override("font_color", UI.RED if String(pv.get("fail_kind", "")) in ["drop", "destroy"] else Color(0.8, 0.78, 0.7))
	_protect.text = String(pv.get("protect", ""))
	_needs_list()
	if not pv.ok and e and main_key != "" and state == State.IDLE:
		_status.text = String(pv.why)
		_status.add_theme_color_override("font_color", UI.RED)
	elif state == State.IDLE and _status.get_theme_color("font_color") == UI.RED and ready:
		_status.text = ""
	var at_max: bool = tab == "elixir" and e != null and int(e.get("plus", 0)) >= Alchemy.max_plus()
	_start.disabled = not ready or at_max or state in [State.PROCESSING, State.WAITING, State.CONFIRM]
	_cancel.disabled = not state in [State.PROCESSING, State.CONFIRM]
	for t in _tabs:
		_tabs[t].disabled = state in [State.PROCESSING, State.WAITING]
	if at_max:
		_status.text = "+%d is the highest enhancement level." % Alchemy.max_plus()
		_status.add_theme_color_override("font_color", TEAL)


func _pct(v: float) -> String:
	return str(int(v)) if is_equal_approx(v, roundf(v)) else "%.1f" % v


func _rate_col(r: float) -> Color:
	if r >= 70.0:
		return Color(0.45, 0.9, 0.55)
	if r >= 30.0:
		return TEAL
	if r >= 10.0:
		return Color(1.0, 0.75, 0.3)
	return Color(1.0, 0.4, 0.3)


## Materials needed for one attempt and how many the bag holds.
func _needs_list() -> void:
	for ch in _needs.get_children():
		ch.queue_free()
	var keys: Array = []
	if main_key != "":
		keys.append(main_key)
	for k in helper_keys:
		if k != "":
			keys.append(k)
	if keys.is_empty():
		return
	_needs.add_child(UI.label("Uses:", 12, Color(0.62, 0.68, 0.72)))
	for k in keys:
		var have := Items.count(player.c, k)
		var need := maxi(1, int(Alchemy.cfg().get("elixir_consume", 1))) if k == main_key and tab == "elixir" else 1
		var l := UI.label("• %s ×%d   (you have %d)" % [String(Items.item(k).get("name", k)), need, have], 13, UI.GREEN if have >= need else UI.RED)
		_needs.add_child(l)


# ------------------------------------------------------------------ the attempt
func start() -> void:
	if state != State.IDLE and state != State.RESULT:
		return
	state = State.IDLE
	var why := Alchemy.check(player.c, request())
	if why != "":
		_reject(null, why)
		return
	_status.text = ""
	var pv := Alchemy.preview(player.c, request())
	var lines := PackedStringArray()
	var e = _piece_entry()
	lines.append("%s with %s." % [_item_name.text, String(Items.item(main_key).name)])
	lines.append("Success chance: %s%%." % _pct(float(pv.rate)))
	if String(pv.fail) != "":
		lines.append(String(pv.fail))
	if String(pv.protect) != "":
		lines.append(String(pv.protect))
	elif tab == "elixir" and String(pv.get("fail_kind", "")) != "keep":
		lines.append("No protection is placed.")
	lines.append("The materials listed are used up by the attempt.")
	_confirm_text.text = "\n".join(lines)
	state = State.CONFIRM
	_confirm.visible = true
	_confirm.modulate.a = 0.0
	create_tween().tween_property(_confirm, "modulate:a", 1.0, 0.12)
	refresh()


func confirm() -> void:
	if state != State.CONFIRM:
		return
	_confirm.visible = false
	state = State.PROCESSING
	_t = 0.0
	_bar.value = 0.0
	_bar.col = TEAL
	_altar.speed = 2.5
	_altar.glow_col = TEAL
	_status.text = "Processing…"
	_status.add_theme_color_override("font_color", TEAL)
	Sound.play_file(_sound("start"))
	refresh()


func cancel() -> void:
	match state:
		State.CONFIRM:
			_confirm.visible = false
			state = State.IDLE
		State.PROCESSING:
			state = State.IDLE
			_bar.value = 0.0
			_altar.speed = 0.25
			_altar.glow = 0.0
			_status.text = "Cancelled. Nothing was used."
			_status.add_theme_color_override("font_color", UI.MUTED)
			Sound.play_file(_sound("close"))
	refresh()


func _process(dt: float) -> void:
	if not visible:
		return
	if state == State.PROCESSING:
		var dur := maxf(0.3, float(Alchemy.cfg().get("process_time", 2.0)))
		_t += dt
		_bar.value = minf(1.0, _t / dur)
		_altar.glow = _bar.value
		_altar.speed = 2.5 + _bar.value * 6.0
		if _t >= dur:
			_send()
	elif state == State.WAITING:
		_altar.speed = 6.0
		_altar.glow = 0.7 + 0.3 * sin(Time.get_ticks_msec() / 120.0)
	else:
		_altar.speed = lerpf(_altar.speed, 0.25, dt * 2.0)
		_altar.glow = maxf(0.0, _altar.glow - dt * 0.8)


## The bar is full: the request goes out. Online the answer comes back
## through Player.alchemy_result; single player answers at once.
func _send() -> void:
	state = State.WAITING
	_status.text = "Waiting for the server…" if player.online() else "…"
	_result = {}
	var r := player.alchemy(request())
	if not r.get("ok", false):
		_show_failure_to_send(String(r.get("msg", "The attempt could not be made.")))
	refresh()


func _show_failure_to_send(why: String) -> void:
	state = State.IDLE
	_bar.value = 0.0
	_reject(null, why)


func _on_result(res: Dictionary) -> void:
	if not visible or state != State.WAITING:
		return
	if not res.get("ok", false):
		_show_failure_to_send(String(res.get("msg", "The attempt failed to run.")))
		refresh()
		return
	state = State.RESULT
	_result = res
	var ok: bool = res.success
	var rare: bool = ok and (int(res.get("plus_to", 0)) >= int(Alchemy.cfg().get("rare_from", 7)) and res.tab == "elixir")
	_bar.value = 1.0
	_bar.col = Color(0.95, 0.8, 0.3) if ok else Color(0.85, 0.25, 0.2)
	_altar.burst = 1.0
	_altar.burst_col = Color(1.0, 0.85, 0.35) if ok else Color(0.95, 0.25, 0.2)
	_altar.glow_col = _altar.burst_col
	Sound.play_file(_sound("rare" if rare else ("success" if ok else "fail")))
	var head := "SUCCESS!" if ok else ("DESTROYED" if res.get("destroyed", false) else "FAILED")
	if ok and res.tab == "elixir":
		head = "+%d SUCCESS!" % int(res.plus_to)
	_banner.text = head
	_banner.add_theme_color_override("font_color", Color(1.0, 0.86, 0.4) if ok else Color(1.0, 0.35, 0.3))
	_banner.visible = true
	_banner.pivot_offset = _banner.size / 2.0
	_banner.scale = Vector2(0.4, 0.4)
	_banner.modulate.a = 1.0
	var tw := _banner.create_tween()
	tw.tween_property(_banner, "scale", Vector2(1.15, 1.15), 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(_banner, "scale", Vector2.ONE, 0.12)
	tw.tween_interval(1.1)
	tw.tween_property(_banner, "modulate:a", 0.0, 0.4)
	tw.tween_callback(func(): _banner.visible = false)
	if not ok:
		var x := position.x
		var sh := create_tween()
		for i in 4:
			sh.tween_property(self, "position:x", x + 6, 0.035)
			sh.tween_property(self, "position:x", x - 6, 0.035)
		sh.tween_property(self, "position:x", x, 0.035)
	_pulse(_item_slot, Color(1.0, 0.85, 0.35) if ok else UI.RED)
	_status.text = String(res.get("msg", ""))
	_status.add_theme_color_override("font_color", UI.GREEN if ok else UI.RED)
	player.message.emit(String(res.get("msg", "")), UI.GREEN if ok else UI.RED)
	if res.get("destroyed", false):
		item_idx = -1
	# the bag changed (here, or in the server's sync that came first)
	refresh()
