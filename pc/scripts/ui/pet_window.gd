class_name PetWindow
extends PanelContainer
## A summoned pet's window, opened from its portrait next to the minimap.
##  - Info: picture, kind and what it does; send it back.
##  - Storage (pickup pets): what the pet collected, 3 pages of 7 × 4 slots.
##    Double- or right-click takes a slot (gold to the wallet, items to the
##    bag); drag to rearrange; Auto Sort; Take All.
##  - Pick Filter (pickup pets): General / Equipment / Materials / Others; the
##    options are the things monsters drop now (PetStore.drop_table) and
##    Confirm saves them.

const SLOT_PX := 52
const BODY_W := 470               # width of the tab pages

var player: Player
var kind := "pickup"
var page := 0
var _title: Label
var _tabs: Array[Button] = []
var _pages: Array[Control] = []
var _slots: Array[Slot] = []
var _page_lbl: Label
var _used_lbl: Label
var _info_pic: TextureRect
var _info_txt: Label
var _f := {}                       # working copy of the pick filter
var _f_boxes := []                 # [CheckBox, path Array]
var _f_tabs: Array[Button] = []
var _f_pages: Array[Control] = []
var _on_box: CheckBox
var _off_box: CheckBox


class Slot:
	extends Panel
	var win: PetWindow
	var index := 0
	var icon: ItemIcon

	func _init(w: PetWindow) -> void:
		win = w
		custom_minimum_size = Vector2(SLOT_PX, SLOT_PX)
		mouse_filter = Control.MOUSE_FILTER_STOP
		icon = ItemIcon.new()
		icon.set_anchors_preset(Control.PRESET_FULL_RECT)
		for side in ["offset_left", "offset_top"]:
			icon.set(side, 4)
		for side in ["offset_right", "offset_bottom"]:
			icon.set(side, -4)
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(icon)

	func entry():
		var pt := win.pet()
		return PetStore.store(win.player.c, pt.id)[index] if pt else null

	func refresh() -> void:
		var e = entry()
		tooltip_text = " "
		if e == null:
			icon.set_item("")
			add_theme_stylebox_override("panel", PetWindow.slot_box(false))
		else:
			icon.set_item(e.key, int(e.n))
			add_theme_stylebox_override("panel", PetWindow.slot_box(true,
				Color(1.0, 0.8, 0.3) if e.key == PetStore.GOLD else Items.rarity_color(Items.item(e.key))))

	func _get_drag_data(_pos: Vector2) -> Variant:
		var e = entry()
		if e == null:
			return null
		var prev := ItemIcon.new()
		prev.size = Vector2(44, 44)
		prev.set_item(e.key, int(e.n))
		prev.position = -prev.size / 2
		var holder := Control.new()
		holder.add_child(prev)
		set_drag_preview(holder)
		return {"pet_from": index}

	func _can_drop_data(_pos: Vector2, d: Variant) -> bool:
		return d is Dictionary and d.has("pet_from") and d.pet_from != index

	func _drop_data(_pos: Vector2, d: Variant) -> void:
		var pt := win.pet()
		if pt:
			win.player.act("pet_move", [pt.id, d.pet_from, index])
			win.refresh()

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed:
			if e.button_index == MOUSE_BUTTON_RIGHT or (e.button_index == MOUSE_BUTTON_LEFT and e.double_click):
				win._take(index)
				accept_event()

	func _make_custom_tooltip(_t: String) -> Object:
		var e = entry()
		if e == null:
			return null
		if e.key == PetStore.GOLD:
			return UI.panel(UI.label("%s Gold\nDouble- or right-click: to your wallet" % Economy.fmt(int(e.n)), 13, UI.GOLD), 0.95)
		var it := Items.item(e.key)
		var v := UI.vbox(2)
		v.add_child(UI.label(it.name + (" ×%d" % int(e.n) if int(e.n) > 1 else ""), 15, Items.rarity_color(it), true))
		for i in Items.tooltip(win.player.c, e.key, int(e.n)).split("\n").slice(1):
			v.add_child(UI.label(i, 13, UI.TEXT))
		v.add_child(UI.label("Double- or right-click: to your inventory", 12, UI.MUTED))
		return UI.panel(v, 0.95)


# ------------------------------------------------------------------ build
func setup(p: Player) -> void:
	player = p
	add_theme_stylebox_override("panel", _frame_box())
	var root := UI.vbox(8)
	add_child(root)
	var title := HBoxContainer.new()
	_title = UI.label("Pet", 20, UI.GOLD, true)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_child(_title)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(30, 30)
	x.pressed.connect(func(): visible = false)
	title.add_child(x)
	root.add_child(title)
	root.add_child(UI.divider())
	var tabs := UI.hbox(4)
	for i in 3:
		var b := Button.new()
		b.text = ["Info", "Storage", "Pick Filter"][i]
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(112, 32)
		b.pressed.connect(_show.bind(i))
		tabs.add_child(b)
		_tabs.append(b)
	root.add_child(tabs)
	var body := PanelContainer.new()
	body.add_theme_stylebox_override("panel", _well_box())
	body.custom_minimum_size = Vector2(BODY_W + 16, 0)
	root.add_child(body)
	var stack := Control.new()
	stack.custom_minimum_size = Vector2(BODY_W, 4 * SLOT_PX + 3 * 4 + 100)
	body.add_child(stack)
	for pg in [_build_info(), _build_storage(), _build_filter()]:
		pg.set_anchors_preset(Control.PRESET_FULL_RECT)
		stack.add_child(pg)
		_pages.append(pg)
	player.pets_changed.connect(func():
		if visible:
			if not pet():
				visible = false
			else:
				refresh())
	visible = false


func _build_info() -> Control:
	var h := UI.hbox(14)
	_info_pic = TextureRect.new()
	_info_pic.custom_minimum_size = Vector2(120, 120)
	_info_pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_info_pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	h.add_child(_info_pic)
	var v := UI.vbox(8)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_info_txt = UI.wrap("", 14)
	_info_txt.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(_info_txt)
	v.add_child(UI.button("Send back", func():
		var pt := pet()
		if pt:
			player.act("pet", [pt.id]), 160))
	h.add_child(v)
	return h


func _build_storage() -> Control:
	var v := UI.vbox(6)
	var head := UI.hbox(8)
	var hl := UI.label("Storage", 15, UI.GOLD, true)
	hl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(hl)
	_used_lbl = UI.label("", 13, UI.MUTED)
	head.add_child(_used_lbl)
	v.add_child(head)
	var grid := GridContainer.new()
	grid.columns = PetStore.PAGE_COLS
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	for i in PetStore.PAGE_SIZE:
		var s := Slot.new(self)
		grid.add_child(s)
		_slots.append(s)
	v.add_child(grid)
	var bottom := UI.hbox(6)
	var prev := UI.button("◀", func(): _page(-1))
	prev.custom_minimum_size = Vector2(40, 30)
	bottom.add_child(prev)
	_page_lbl = UI.label("1 / 3", 14, UI.PAPER)
	_page_lbl.custom_minimum_size.x = 54
	_page_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	bottom.add_child(_page_lbl)
	var next := UI.button("▶", func(): _page(1))
	next.custom_minimum_size = Vector2(40, 30)
	bottom.add_child(next)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bottom.add_child(sp)
	bottom.add_child(UI.button("Take All", _take_all))
	bottom.add_child(UI.button("Auto Sort", func():
		var pt := pet()
		if pt:
			player.act("pet_sort", [pt.id])
			refresh()))
	v.add_child(bottom)
	return v


func _build_filter() -> Control:
	var v := UI.vbox(6)
	var tabs := UI.hbox(4)
	for i in 4:
		var b := Button.new()
		b.text = ["General", "Equipment", "Materials", "Others"][i]
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(0, 28)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_theme_font_size_override("font_size", 14)
		b.pressed.connect(_show_filter.bind(i))
		tabs.add_child(b)
		_f_tabs.append(b)
	v.add_child(tabs)
	var stack := Control.new()
	stack.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(stack)
	var dt := PetStore.drop_table()
	# General
	var g := UI.vbox(6)
	g.add_child(UI.label("Pickup", 15, UI.GOLD, true))
	var onoff := UI.hbox(16)
	var grp := ButtonGroup.new()
	_on_box = _check("On", grp)
	_off_box = _check("Off", grp)
	onoff.add_child(_on_box)
	onoff.add_child(_off_box)
	g.add_child(onoff)
	g.add_child(UI.label("Pick up", 15, UI.GOLD, true))
	g.add_child(_opt("Gold", ["gold"]))
	g.add_child(_opt("Boss trophies (rare monster parts)", ["trophy"]))
	g.add_child(UI.wrap("Monsters drop items from level 1 to %d now; every option that drops starts on." % dt.max_level, 12, UI.MUTED))
	# Equipment
	var e := UI.vbox(6)
	e.add_child(UI.label("Grade", 15, UI.GOLD, true))
	var gg := GridContainer.new()
	gg.columns = 3
	gg.add_theme_constant_override("h_separation", 6)
	for gr in dt.grades:
		gg.add_child(_opt("G%d  (Lv %d)" % [gr[0], gr[1]], ["grades", str(gr[0])]))
	e.add_child(gg)
	e.add_child(UI.label("Kind", 15, UI.GOLD, true))
	var kg := GridContainer.new()
	kg.columns = 3
	kg.add_theme_constant_override("h_separation", 6)
	for ek in PetStore.EQUIP_KINDS:
		kg.add_child(_opt(ek[1], ["equip", ek[0]]))
	e.add_child(kg)
	# Materials
	var m := UI.vbox(6)
	m.add_child(UI.label("Monster materials", 15, UI.GOLD, true))
	for mg in PetStore.MATERIAL_GROUPS:
		m.add_child(_opt(mg[1], ["material", mg[0]]))
	# Others
	var o := UI.vbox(6)
	o.add_child(UI.label("Potions and other items", 15, UI.GOLD, true))
	for ot in PetStore.OTHERS:
		o.add_child(_opt(ot[1], ["other", ot[0]]))
	for pg in [g, e, m, o]:
		pg.set_anchors_preset(Control.PRESET_FULL_RECT)
		stack.add_child(pg)
		_f_pages.append(pg)
	var bottom := UI.hbox(8)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bottom.add_child(sp)
	bottom.add_child(UI.button("Confirm", _confirm_filter, 120))
	v.add_child(bottom)
	_show_filter(0)
	return v


func _check(text: String, grp: ButtonGroup = null) -> CheckBox:
	var cb := CheckBox.new()
	cb.text = text
	cb.focus_mode = Control.FOCUS_NONE
	cb.add_theme_font_override("font", UI.body_font)
	cb.add_theme_font_size_override("font_size", 14)
	cb.custom_minimum_size = Vector2(150, 26)
	# CheckBox falls back to Button's boxes and Cinzel; give every state the
	# same flat box so the text is never squeezed when a box is ticked.
	for st in ["normal", "hover", "pressed", "hover_pressed", "focus", "disabled"]:
		var bx := StyleBoxFlat.new()
		bx.bg_color = Color(0.22, 0.15, 0.08, 0.55) if st.begins_with("hover") else Color(0, 0, 0, 0)
		bx.set_corner_radius_all(3)
		bx.content_margin_left = 4
		bx.content_margin_right = 6
		bx.content_margin_top = 2
		bx.content_margin_bottom = 2
		cb.add_theme_stylebox_override(st, bx)
	for c in ["font_color", "font_pressed_color", "font_hover_color", "font_hover_pressed_color", "font_focus_color"]:
		cb.add_theme_color_override(c, UI.TEXT if c == "font_color" else UI.PAPER)
	if grp:
		cb.button_group = grp
	return cb


func _opt(text: String, path: Array) -> CheckBox:
	var cb := _check(text)
	_f_boxes.append([cb, path])
	return cb


# ------------------------------------------------------------------ use
## The pet this window shows (the summoned one of `kind`), or null.
func pet() -> Pet:
	return player.pet_of(kind) if player else null


func open_pet(k: String) -> void:
	kind = k
	if not pet():
		return
	visible = true
	_load_filter()
	_show(1 if kind == "pickup" else 0)
	reset_size()
	var vp := get_viewport_rect().size
	position = ((vp - size) / 2.0).floor() + Vector2(180, -40)
	position = position.clamp(Vector2(8, 8), vp - size - Vector2(8, 8))


func _show(i: int) -> void:
	if kind != "pickup" and i > 0:
		i = 0
	for k in _pages.size():
		_pages[k].visible = k == i
		_tabs[k].button_pressed = k == i
		_tabs[k].visible = kind == "pickup" or k == 0
	refresh()


func _show_filter(i: int) -> void:
	for k in _f_pages.size():
		_f_pages[k].visible = k == i
		_f_tabs[k].button_pressed = k == i


func _page(d: int) -> void:
	page = posmod(page + d, PetStore.PAGES)
	refresh()


func refresh() -> void:
	var pt := pet()
	if not pt:
		return
	_title.text = pt.def.name
	var pic := ArmorIcons.icon("pet:" + pt.id)
	if pic:
		_info_pic.texture = pic
	else:
		ArmorIcons.instance().icon_ready.connect(func(k):
			if k == "pet:" + pt.id and is_instance_valid(_info_pic):
				_info_pic.texture = ArmorIcons.icon(k), CONNECT_ONE_SHOT)
	var lines := "%s\n%s\n\n%s" % [ItemMall.PET_KIND_LABEL.get(pt.def.kind, pt.def.kind), pt.def.get("desc", ""),
		"Collects the drops the Pick Filter allows into its own storage (%d / %d slots used)." % [PetStore.used(player.c, pt.id), PetStore.SIZE]
		if pt.def.kind == "pickup" else growth_text(player.c, pt.id)]
	_info_txt.text = lines
	if pt.def.kind == "pickup":
		_used_lbl.text = "%d / %d" % [PetStore.used(player.c, pt.id), PetStore.SIZE]
		_page_lbl.text = "%d / %d" % [page + 1, PetStore.PAGES]
		for i in _slots.size():
			_slots[i].index = page * PetStore.PAGE_SIZE + i
			_slots[i].refresh()


## The level part of an attack pet's Info page.
static func growth_text(c: Dictionary, id: String) -> String:
	var pd := ItemMall.pet(id)
	var cap := Game.level_cap()
	var lv := PetGrowth.level(c, id)
	var top := PetGrowth.max_level(int(c.get("level", 1)), cap)
	var t := "Fights the monster you are fighting.\n\nLevel %d / %d   ·   EXP %d / %d" % [lv, cap,
		PetGrowth.exp_of(c, id), PetGrowth.exp_to_next(lv)]
	t += "\nBite: %d %% of your attack + %d, every %.1f s, %d %% critical" % [
		roundi(float(ItemMall.pet_stat(pd, "mult")) * PetGrowth.power(lv, cap) * 100.0), lv * 3,
		Pet.bite_cooldown(pd, lv, cap), roundi(PetGrowth.crit(float(ItemMall.pet_stat(pd, "crit")), lv, cap) * 100.0)]
	var st: Dictionary = pd.get("status", {})
	if not st.is_empty():
		t += ", %d %% %s" % [roundi(PetGrowth.effect_chance(float(st.ch), lv, cap)), st.type]
	t += "\nSize %d %%" % roundi(PetGrowth.size(lv, cap) * 100.0)
	if lv >= cap:
		t += "\nFully grown."
	elif lv >= top:
		t += "\nIt cannot grow past your level: level up to let it grow."
	else:
		t += "\nIt gains the EXP you earn from kills while it is out."
	return t


func _take(i: int) -> void:
	var pt := pet()
	if not pt:
		return
	player.act("pet_take", [pt.id, i])
	refresh()


func _take_all() -> void:
	var pt := pet()
	if not pt:
		return
	var n: int = player.act("pet_take_all", [pt.id])
	var left := PetStore.used(player.c, pt.id)
	player.message.emit("Took %d slot%s from %s.%s" % [n, "" if n == 1 else "s", pt.def.name,
		(" %d left: your inventory is full." % left) if left > 0 else ""], UI.GOLD if left == 0 else UI.RED)
	refresh()


func _load_filter() -> void:
	_f = PetStore.filter(player.c).duplicate(true)
	_on_box.button_pressed = _f.on
	_off_box.button_pressed = not _f.on
	for b in _f_boxes:
		var d = _f
		for k in b[1].slice(0, b[1].size() - 1):
			d = d[k]
		b[0].button_pressed = bool(d.get(b[1][-1], false))


func _confirm_filter() -> void:
	_f.on = _on_box.button_pressed
	for b in _f_boxes:
		var d = _f
		for k in b[1].slice(0, b[1].size() - 1):
			d = d[k]
		d[b[1][-1]] = b[0].button_pressed
	player.c.pick_filter = _f.duplicate(true)
	player.save()
	player.message.emit("Pick filter saved.", UI.GOLD)


# ------------------------------------------------------------------ styles
static func slot_box(filled: bool, rar := Color(0, 0, 0)) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.1, 0.085, 0.07) if filled else Color(0.055, 0.045, 0.04)
	b.border_color = rar.darkened(0.25) if filled else Color(0.24, 0.2, 0.15)
	b.set_border_width_all(2 if filled else 1)
	b.set_corner_radius_all(3)
	return b


func _frame_box() -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.07, 0.055, 0.045, 0.96)
	b.border_color = UI.GOLD_DIM
	b.set_border_width_all(2)
	b.set_corner_radius_all(4)
	b.shadow_color = Color(0, 0, 0, 0.6)
	b.shadow_size = 12
	b.set_content_margin_all(12)
	return b


func _well_box() -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.03, 0.025, 0.02, 0.9)
	b.border_color = Color(0.32, 0.26, 0.18)
	b.set_border_width_all(1)
	b.set_corner_radius_all(3)
	b.set_content_margin_all(8)
	return b
