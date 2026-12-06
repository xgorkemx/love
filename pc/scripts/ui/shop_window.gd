class_name ShopWindow
extends PanelContainer
## NPC armor shop window. Laid out like a classic MMO merchant window:
## category tabs on top (ARMOR / PROTECTOR / GARMENT, each keeping its own
## part filter and selection), the part list on the left, the item list in the
## middle (icon, name, level, physical / magical defence, price) and the
## selected item's details with Buy / Buy & Wear on the right.
## All rules (price, gold, bag space, level) are applied by Economy / Items
## through Player.buy_item; this window only shows and asks.

const W := 960.0
const H := 580.0

var player: Player
var shop := ArmorShop.SHOP
var npc: Node3D
var _cat := "armor"
var _state := {}                 # per tab: {part, sel}
var _tab_btns := {}
var _part_btns := {}
var _list: VBoxContainer
var _title: Label
var _gold: Label
var _mode: Label
var _d_icon: ItemIcon
var _d_name: Label
var _d_body: RichTextLabel
var _buy: Button
var _buy_wear: Button
var _status: Label


func setup(p: Player) -> void:
	player = p
	for c in ArmorShop.CATEGORY_ORDER:
		_state[c] = {"part": "", "sel": ""}
	custom_minimum_size = Vector2(W, H)
	add_theme_stylebox_override("panel", UI.panel_box(0.96))
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := UI.vbox(8)
	add_child(v)
	# title bar
	var top := UI.hbox(8)
	_title = UI.label("Armor Shop", 20, UI.GOLD, true)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(_title)
	top.add_child(UI.button("✕", close, 36))
	v.add_child(top)
	# category tabs
	var tabs := UI.hbox(4)
	for c in ArmorShop.CATEGORY_ORDER:
		var b := Button.new()
		b.text = ArmorShop.CATEGORIES[c].label
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(150, 34)
		b.pressed.connect(set_category.bind(c))
		tabs.add_child(b)
		_tab_btns[c] = b
	v.add_child(tabs)
	v.add_child(UI.divider())
	# three columns
	var cols := UI.hbox(10)
	cols.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(cols)
	# left: parts
	var left := UI.vbox(4)
	left.custom_minimum_size = Vector2(140, 0)
	left.add_child(UI.label("Category", 14, UI.MUTED, true))
	for part in [""] + ArmorShop.PARTS:
		var b := Button.new()
		b.text = "All parts" if part == "" else ArmorShop.PART_LABEL[part]
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.custom_minimum_size = Vector2(140, 30)
		b.pressed.connect(set_part.bind(part))
		left.add_child(b)
		_part_btns[part] = b
	cols.add_child(left)
	# middle: list with a header row
	var mid := UI.vbox(2)
	mid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mid.add_child(_row_header())
	var sc := ScrollContainer.new()
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_list = UI.vbox(2)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(_list)
	mid.add_child(sc)
	cols.add_child(mid)
	# right: details
	var right := UI.vbox(8)
	right.custom_minimum_size = Vector2(240, 0)
	var head := UI.hbox(8)
	_d_icon = ItemIcon.new()
	_d_icon.custom_minimum_size = Vector2(64, 64)
	head.add_child(_d_icon)
	_d_name = UI.wrap("", 16, UI.PAPER)
	_d_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_d_name)
	right.add_child(head)
	_d_body = RichTextLabel.new()
	_d_body.bbcode_enabled = true
	_d_body.fit_content = true
	_d_body.custom_minimum_size = Vector2(240, 220)
	_d_body.add_theme_font_size_override("normal_font_size", 14)
	right.add_child(_d_body)
	_buy = UI.button("Buy", func(): _do_buy(false), 240)
	_buy_wear = UI.button("Buy & Wear", func(): _do_buy(true), 240)
	right.add_child(_buy)
	right.add_child(_buy_wear)
	_status = UI.wrap("", 13, UI.MUTED)
	_status.custom_minimum_size = Vector2(240, 0)
	right.add_child(_status)
	cols.add_child(right)
	# bottom: gold
	v.add_child(UI.divider())
	var bot := UI.hbox(10)
	bot.add_child(UI.label("Gold", 15, UI.MUTED, true))
	_gold = UI.label("", 17, UI.GOLD, true)
	bot.add_child(_gold)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bot.add_child(sp)
	_mode = UI.label("", 13, UI.GREEN)
	bot.add_child(_mode)
	v.add_child(bot)


func _row_header() -> Control:
	var h := UI.hbox(6)
	for col in [["", 40], ["Item", 0], ["Lv", 40], ["P.Def", 54], ["M.Def", 54], ["Price", 90]]:
		var l := UI.label(col[0], 13, UI.MUTED, true)
		if col[1] == 0:
			l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		else:
			l.custom_minimum_size.x = col[1]
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT if col[0] != "" else HORIZONTAL_ALIGNMENT_LEFT
		h.add_child(l)
	return h


# ------------------------------------------------------------------ open / close
func open(n: Node3D) -> void:
	npc = n
	shop = String(n.get_meta("shop", ArmorShop.SHOP))
	_title.text = "%s — Armor Shop" % n.get_meta("npc_name", "Armorer")
	visible = true
	_status.text = ""
	set_category(_cat)


func close() -> void:
	visible = false
	npc = null


# ------------------------------------------------------------------ tabs
func set_category(c: String) -> void:
	_cat = c
	for k in _tab_btns:
		_tab_btns[k].button_pressed = k == c
	set_part(_state[c].part)


func set_part(part: String) -> void:
	_state[_cat].part = part
	for k in _part_btns:
		_part_btns[k].button_pressed = k == part
	_fill()


func select(k: String) -> void:
	_state[_cat].sel = k
	_fill()


func _fill() -> void:
	for ch in _list.get_children():
		_list.remove_child(ch)
		ch.queue_free()
	var keys := ArmorShop.list(_cat, _state[_cat].part)
	var band := -1
	for k in keys:
		var it := Items.item(k)
		if int(it.band) != band:
			band = int(it.band)
			var b: Array = ArmorShop.BANDS[band]
			_list.add_child(UI.label("Lv %d – %d  ·  %s set" % [b[0], b[1], it.set], 14, UI.GOLD, true))
		_list.add_child(_row(k, it))
	if _state[_cat].sel == "" or not keys.has(_state[_cat].sel):
		_state[_cat].sel = keys[0] if keys.size() > 0 else ""
		if keys.size() > 0:
			(_list.get_child(1) as Button).button_pressed = true
	_details()


func _row(k: String, it: Dictionary) -> Button:
	var b := Button.new()
	b.toggle_mode = true
	b.button_pressed = k == _state[_cat].sel
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(0, 40)
	b.tooltip_text = Items.tooltip(player.c, k)
	b.pressed.connect(select.bind(k))
	var h := UI.hbox(6)
	h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	h.offset_left = 4
	h.offset_right = -6
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var ic := ItemIcon.new()
	ic.set_item(k, 1)
	ic.custom_minimum_size = Vector2(36, 36)
	ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(ic)
	var lvl_ok := int(player.c.get("level", 1)) >= int(it.level)
	var cells := [[it.name, 0, Items.rarity_color(it)], [str(it.level), 40, UI.PAPER if lvl_ok else UI.RED],
		[str(it.stats.pdef), 54, UI.PAPER], [str(it.stats.mdef), 54, UI.BLUE], [Economy.fmt(int(it.price)), 90, UI.GOLD]]
	for c in cells:
		var l := UI.label(c[0], 14, c[2])
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		if c[1] == 0:
			l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			l.clip_text = true
		else:
			l.custom_minimum_size.x = c[1]
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		h.add_child(l)
	b.add_child(h)
	return b


func _details() -> void:
	var k: String = _state[_cat].sel
	_gold.text = Economy.fmt(Economy.balance(player.c))
	_mode.text = "TEST MODE: unlimited gold, purchases are free" if Economy.TEST_MODE else ""
	if k == "":
		_d_icon.set_item("", 0)
		_d_name.text = ""
		_d_body.text = ""
		_buy.disabled = true
		_buy_wear.disabled = true
		return
	var it := Items.item(k)
	_d_icon.set_item(k, 1)
	_d_name.text = it.name
	_d_name.modulate = Items.rarity_color(it)
	var lvl := int(player.c.get("level", 1))
	var lines := PackedStringArray()
	lines.append("[color=#a99a80]%s · %s · %s[/color]" % [ArmorShop.CATEGORIES[it.category].label.capitalize(), ArmorShop.PART_LABEL[it.slot], String(it.rarity).capitalize()])
	lines.append("[color=#%s]Required level: %d%s[/color]" % ["efe3c8" if lvl >= int(it.level) else "c8503c", it.level, "" if lvl >= int(it.level) else "  (you are %d: you can buy it but not wear it yet)" % lvl])
	lines.append("Physical Defense: [color=#efe3c8]%d[/color]" % it.stats.pdef)
	lines.append("Magical Defense: [color=#6fa8dc]%d[/color]" % it.stats.mdef)
	for s in Items.stat_lines(it):
		if not s.begins_with("Physical") and not s.begins_with("Magical"):
			lines.append("[color=#6fc48a]%s[/color]" % s)
	lines.append("Class: all")
	var eq_k = player.c.equip.get(it.slot)
	if eq_k:
		var cur := Items.item(eq_k)
		var cs: Dictionary = cur.get("stats", {})
		lines.append("[color=#a99a80]Worn now: %s (P.Def %d, M.Def %d)[/color]" % [cur.name, int(cs.get("pdef", cs.get("def", 0))), int(cs.get("mdef", 0))])
	lines.append("")
	lines.append("Price: [color=#d8b46a]%s gold[/color]" % Economy.fmt(int(it.price)))
	_d_body.text = "\n".join(lines)
	var afford := Economy.can_afford(player.c, int(it.price))
	_buy.disabled = not afford
	_buy_wear.disabled = not afford or lvl < int(it.level)
	_buy_wear.tooltip_text = "" if lvl >= int(it.level) else "Requires level %d to wear." % int(it.level)


func _do_buy(wear: bool) -> void:
	var k: String = _state[_cat].sel
	if k == "":
		return
	var r := player.buy_item(shop, k, wear)
	_status.text = r.msg + ("\n" + r.wear_error if r.has("wear_error") else "")
	_status.modulate = UI.GREEN if r.ok else UI.RED
	_details()


func _process(_dt: float) -> void:
	# close when the player walks away from the merchant
	if visible and npc and player.global_position.distance_to(npc.global_position) > 7.0:
		close()
