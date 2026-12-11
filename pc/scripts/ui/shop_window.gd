class_name ShopWindow
extends PanelContainer
## Compact NPC shop (armorer and weaponsmith): merchant title, the shop's own
## tabs (Armor / Protector / Garment, or Blade / Sword / Bow / Shield), a 4 x 4 grid of item
## pictures (the real 3D look of each piece), page arrows, a buy-back row and
## the gold line. Hovering shows the item's details next to it.
##
## Click selects, double- or right-click buys. Items that stack (the
## Apothecary's potions) are bought by the amount in the Qty box. While the
## shop is open, bag
## items are sold by right-clicking them in the inventory or by dragging them
## onto this window. Prices, gold and bag rules live in Economy.

const COLS := 4
const ROWS := 4
const PER_PAGE := COLS * ROWS
const CELL := 54

var player: Player
var shop := ArmorShop.SHOP
var npc: Node3D
var _cat := "armor"
var _state := {}                  # per "shop/tab": {page, sel}
var _tabs: HBoxContainer
var _tab_btns := {}
var _cells: Array = []            # of _Cell
var _bb_cells: Array = []         # buy-back cells
var _title: Label
var _page_l: Label
var _gold: Label
var _hint: Label
var _buy: Button
var _qty: SpinBox
var _qty_box: HBoxContainer


## One grid cell (shop item or buy-back entry).
class _Cell extends Panel:
	var win: ShopWindow
	var icon: ItemIcon
	var key := ""
	var bb := -1                  # buy-back index, or -1
	var lock: ColorRect

	func _init(w: ShopWindow, buyback: bool) -> void:
		win = w
		custom_minimum_size = Vector2(ShopWindow.CELL, ShopWindow.CELL) * (0.8 if buyback else 1.0)
		mouse_filter = Control.MOUSE_FILTER_STOP
		icon = ItemIcon.new()
		icon.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		icon.offset_left = 3
		icon.offset_top = 3
		icon.offset_right = -3
		icon.offset_bottom = -3
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(icon)
		lock = ColorRect.new()
		lock.color = Color(0.6, 0.05, 0.03, 0.28)
		lock.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		lock.mouse_filter = Control.MOUSE_FILTER_IGNORE
		lock.visible = false
		add_child(lock)
		tooltip_text = " "

	func set_entry(k: String, n := 1, selected := false, locked := false) -> void:
		key = k
		icon.set_item(k, n)
		lock.visible = locked
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.05, 0.05, 0.06, 0.95)
		sb.border_color = Color(0.95, 0.8, 0.4) if selected else Color(0.32, 0.28, 0.22)
		sb.set_border_width_all(2 if selected else 1)
		sb.set_corner_radius_all(2)
		add_theme_stylebox_override("panel", sb)

	func _gui_input(e: InputEvent) -> void:
		if not (e is InputEventMouseButton and e.pressed) or key == "":
			return
		if bb >= 0:
			if e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
				win._buy_back(bb)
		elif e.button_index == MOUSE_BUTTON_RIGHT or (e.button_index == MOUSE_BUTTON_LEFT and e.double_click):
			win.select(key)
			win._do_buy(false)
		elif e.button_index == MOUSE_BUTTON_LEFT:
			win.select(key)
		accept_event()

	func _make_custom_tooltip(_t: String) -> Object:
		return win.detail_panel(key, bb)

	func _can_drop_data(_p: Vector2, d: Variant) -> bool:
		return win._can_drop_data(_p, d)

	func _drop_data(_p: Vector2, d: Variant) -> void:
		win._drop_data(_p, d)


func setup(p: Player) -> void:
	player = p
	var sb := UI.panel_box(0.96)
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 8
	sb.content_margin_bottom = 10
	add_theme_stylebox_override("panel", sb)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := UI.vbox(6)
	add_child(v)
	# title
	var top := UI.hbox(6)
	_title = UI.label("Armorer", 15, UI.PAPER, true)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(_title)
	var x := UI.button("✕", close, 26)
	x.custom_minimum_size = Vector2(26, 24)
	x.add_theme_font_size_override("font_size", UI.MIN_TEXT)
	top.add_child(x)
	v.add_child(top)
	# tabs
	_tabs = UI.hbox(2)
	v.add_child(_tabs)
	_build_tabs()
	# grid
	var grid := GridContainer.new()
	grid.columns = COLS
	grid.add_theme_constant_override("h_separation", 3)
	grid.add_theme_constant_override("v_separation", 3)
	for i in PER_PAGE:
		var cell := _Cell.new(self, false)
		grid.add_child(cell)
		_cells.append(cell)
	var gwrap := CenterContainer.new()
	gwrap.add_child(grid)
	v.add_child(gwrap)
	# pages
	var pg := UI.hbox(6)
	pg.alignment = BoxContainer.ALIGNMENT_CENTER
	var prev := UI.button("◀", func(): _turn(-1), 28)
	var next := UI.button("▶", func(): _turn(1), 28)
	for b in [prev, next]:
		b.custom_minimum_size = Vector2(28, 22)
		b.add_theme_font_size_override("font_size", UI.MIN_TEXT)
	_page_l = UI.label("1", 13, UI.PAPER)
	pg.add_child(prev)
	pg.add_child(_page_l)
	pg.add_child(next)
	v.add_child(pg)
	# buy back
	var bbr := UI.hbox(3)
	var bl := UI.label("Buy back", 12, UI.MUTED)
	bl.custom_minimum_size.x = 58
	bbr.add_child(bl)
	for i in Economy.BUYBACK_SIZE:
		var cell := _Cell.new(self, true)
		cell.bb = i
		bbr.add_child(cell)
		_bb_cells.append(cell)
	v.add_child(bbr)
	# gold + buy
	var bot := UI.hbox(6)
	_gold = UI.label("", 13, UI.GOLD, true)
	_gold.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bot.add_child(_gold)
	_qty_box = UI.hbox(3)
	_qty_box.add_child(UI.label("Qty", 12, UI.MUTED))
	_qty = SpinBox.new()
	_qty.min_value = 1
	_qty.max_value = 50
	_qty.value = 10
	_qty.rounded = true
	_qty.custom_minimum_size = Vector2(64, 26)
	_qty.select_all_on_focus = true
	_qty.value_changed.connect(func(_v): _qty_changed())
	_qty_box.add_child(_qty)
	_qty_box.alignment = BoxContainer.ALIGNMENT_END
	v.add_child(_qty_box)
	for q in [1, 10, 50]:
		var qb := UI.button(str(q), func(): _qty.value = minf(q, _qty.max_value), 30)
		qb.custom_minimum_size = Vector2(30, 26)
		qb.add_theme_font_size_override("font_size", UI.MIN_TEXT)
		qb.focus_mode = Control.FOCUS_NONE
		_qty_box.add_child(qb)
	_buy = UI.button("Buy", func(): _do_buy(false), 70)
	_buy.custom_minimum_size = Vector2(70, 26)
	_buy.add_theme_font_size_override("font_size", UI.MIN_TEXT)
	bot.add_child(_buy)
	v.add_child(bot)
	_hint = UI.wrap("", 11, UI.MUTED)
	_hint.custom_minimum_size.x = COLS * (CELL + 3)
	v.add_child(_hint)


# ------------------------------------------------------------------ open / close
func open(n: Node3D) -> void:
	npc = n
	var s := String(n.get_meta("shop", ArmorShop.SHOP))
	if s != shop:
		shop = s
		_cat = Shops.order(shop)[0]
		_build_tabs()
	_title.text = String(n.get_meta("npc_name", "Merchant"))
	visible = true
	set_category(_cat)


func close() -> void:
	visible = false
	npc = null


# ------------------------------------------------------------------ tabs / pages
## One tab button per category of the current shop.
func _build_tabs() -> void:
	for ch in _tabs.get_children():
		_tabs.remove_child(ch)              # out now, so the window's size is right at once
		ch.queue_free()
	_tab_btns.clear()
	var cats := Shops.order(shop)
	for c in cats:
		var b := Button.new()
		b.text = Shops.label(shop, c).capitalize()
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(76 if cats.size() <= 3 else 56, 24)
		b.add_theme_font_size_override("font_size", UI.MIN_TEXT)
		b.pressed.connect(set_category.bind(c))
		_tabs.add_child(b)
		_tab_btns[c] = b


func _st() -> Dictionary:
	var k := shop + "/" + _cat
	if not _state.has(k):
		_state[k] = {"page": 0, "sel": ""}
	return _state[k]


func _keys() -> Array:
	return Shops.list(shop, _cat)


func set_category(c: String) -> void:
	_cat = c
	for k in _tab_btns:
		_tab_btns[k].button_pressed = k == c
	refresh()


## Kept for callers/tests of the earlier layout: the grid always shows all parts.
func set_part(_part: String) -> void:
	refresh()


func select(k: String) -> void:
	_st().sel = k
	var keys := _keys()
	var i := keys.find(k)
	if i >= 0:
		_st().page = i / PER_PAGE
	refresh()


func _pages() -> int:
	return ceili(_keys().size() / float(PER_PAGE))


func _turn(d: int) -> void:
	_st().page = clampi(_st().page + d, 0, _pages() - 1)
	refresh()


func refresh() -> void:
	if not player:
		return
	var keys := _keys()
	var page: int = _st().page
	var lvl := int(player.c.get("level", 1))
	for i in PER_PAGE:
		var idx := page * PER_PAGE + i
		var cell: _Cell = _cells[i]
		if idx < keys.size():
			var k: String = keys[idx]
			cell.set_entry(k, 1, k == _st().sel, lvl < int(Items.item(k).get("level", 1)))
		else:
			cell.set_entry("")
	_page_l.text = "%d / %d" % [page + 1, _pages()]
	var bb: Array = player.c.get("buyback", [])
	for i in _bb_cells.size():
		var cell: _Cell = _bb_cells[i]
		if i < bb.size():
			cell.set_entry(bb[i].key, int(bb[i].n))
		else:
			cell.set_entry("")
	_gold.text = "%s Gold%s" % [Economy.fmt(Economy.balance(player.c)), "  (test)" if Economy.TEST_MODE else ""]
	_buy.disabled = _st().sel == ""
	var stacks: bool = _st().sel != "" and Items.max_stack(_st().sel) > 1
	_qty_box.visible = stacks
	if stacks:
		_qty.max_value = Items.max_stack(_st().sel)
		_buy.text = UI.t("Buy ×%d") % _qty_n()
		_buy.tooltip_text = UI.t("%s gold") % Economy.fmt(_price(_st().sel) * _qty_n())
	else:
		_buy.text = "Buy"
		_buy.tooltip_text = ""
	if _hint.text == "" or not _hint.has_meta("result"):
		_hint.text = "Double-click to buy. Sell: right-click a bag item or drag it here."


## Older name, used by the HUD on every change.
func _details() -> void:
	refresh()


# ------------------------------------------------------------------ details popup
func detail_panel(k: String, bb := -1) -> Control:
	if k == "":
		return null
	var it := Items.item(k)
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UI.panel_box(0.97))
	var v := UI.vbox(2)
	p.add_child(v)
	var name_l := UI.label(it.name, 15, Items.rarity_color(it), true)
	v.add_child(name_l)
	var lvl := int(player.c.get("level", 1))
	if it.has("category"):
		var lines := [
			["Sort of item", String(ArmorShop.CATEGORIES[it.category].label).capitalize(), UI.TEXT],
			["Mounting part", ArmorShop.PART_LABEL.get(it.slot, it.slot), UI.TEXT],
			["Set", "%s (Lv %d–%d)" % [it.set, ArmorShop.BANDS[it.band][0], ArmorShop.BANDS[it.band][1]], UI.TEXT],
			["Phy. def.", str(it.stats.pdef), UI.PAPER],
			["Mag. def.", str(it.stats.mdef), UI.BLUE],
		]
		for s in Items.stat_lines(it):
			if not s.begins_with("Physical") and not s.begins_with("Magical"):
				lines.append(["Bonus", s, UI.GREEN])
		lines.append(["Required level", str(it.level), UI.TEXT if lvl >= int(it.level) else UI.RED])
		lines.append(["Class", "all", UI.TEXT])
		for l in lines:
			var h := UI.hbox(8)
			var a := UI.label(l[0], 12, UI.MUTED)
			a.custom_minimum_size.x = 100
			h.add_child(a)
			h.add_child(UI.label(l[1], 12, l[2]))
			v.add_child(h)
	else:
		for s in Items.tooltip(player.c, k).split("\n").slice(1):
			v.add_child(UI.label(s, 12, UI.TEXT))
	if bb >= 0:
		var e: Dictionary = player.c.get("buyback", [])[bb]
		v.add_child(UI.label(UI.t("Buy back for %s gold") % Economy.fmt(int(e.price)), 13, UI.GOLD))
	elif not Shops.entry(shop, k).is_empty():
		v.add_child(UI.label("Price: %s gold%s" % [Economy.fmt(_price(k)), " each" if Items.max_stack(k) > 1 else ""], 13, UI.GOLD))
		if lvl < int(it.level):
			v.add_child(UI.label("You can buy it, but not wear it yet.", 11, UI.RED))
	return p


# ------------------------------------------------------------------ actions
## How many to buy of the selected item (1 unless it stacks).
func _qty_n() -> int:
	var k: String = _st().sel
	if k == "" or Items.max_stack(k) <= 1:
		return 1
	return clampi(int(_qty.value), 1, Items.max_stack(k))


func _price(k: String) -> int:
	var e := Shops.entry(shop, k)
	return int(e.price) if not e.is_empty() else 0


func _qty_changed() -> void:
	if _st().sel != "" and Items.max_stack(_st().sel) > 1:
		_buy.text = UI.t("Buy ×%d") % _qty_n()
		_buy.tooltip_text = UI.t("%s gold") % Economy.fmt(_price(_st().sel) * _qty_n())


func _do_buy(wear: bool) -> void:
	var k: String = _st().sel
	if k == "":
		return
	var r: Dictionary = player.act("buy", [shop, k, wear, _qty_n()])
	_result(r)


func _buy_back(i: int) -> void:
	_result(player.act("buy_back", [i]))


func sell(idx: int) -> void:
	_result(player.act("sell", [idx]))


func _result(r: Dictionary) -> void:
	_hint.text = r.msg + ("\n" + r.wear_error if r.has("wear_error") else "")
	_hint.set_meta("result", true)
	_hint.modulate = Color(0.75, 1.0, 0.75) if r.ok else Color(1.0, 0.6, 0.55)
	refresh()


## Bag items dragged from the inventory onto the shop are sold.
func _can_drop_data(_p: Vector2, d: Variant) -> bool:
	return d is Dictionary and d.has("from") and d.from is Object and d.from.get("kind") == "bag"


func _drop_data(_p: Vector2, d: Variant) -> void:
	sell(int(d.from.index))
	var inv := d.from.get("win") as InventoryWindow
	if inv:
		inv.refresh()


func _process(_dt: float) -> void:
	if visible and npc and player.global_position.distance_to(npc.global_position) > 7.0:
		close()
