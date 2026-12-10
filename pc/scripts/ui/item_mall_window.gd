class_name ItemMallWindow
extends Control
## The Item Mall (F10 or the Mall button). Opening it first asks for
## confirmation, because the world keeps running while it is open: Yes opens
## the mall, No closes the question.
##
## Layout: categories on the left (Main page, Avatar, Pet; Avatar opens its
## Hat / Dress / Attachment tabs below it), a name search and the item cards in
## the middle ("New Item" / "Best Item"), and on the right a 3D preview of your
## character wearing the selected item, Buy / Original, the buying and obtained
## lists and the Silk balance. Purchases go through ItemMall / Economy.

const CARD_W := 290
const ICON := 76

var player: Player
var _ask: PanelContainer
var _mall: PanelContainer
var _view := "main"               # main | hat | dress | attachment | pet | buying | obtained
var _sel := ""                    # selected item id
var _cat_btns := {}
var _sub_box: VBoxContainer       # the Avatar tabs, shown while one is open
var _sub_boxes := {}              # category -> its tabs box (Avatar, Pet)
var _sub_btns := {}
var _search: LineEdit
var _list: VBoxContainer
var _scroll: ScrollContainer
var _icons := {}                  # icon key -> [TextureRect]
var _buy: Button
var _orig: Button
var _who: Label
var _silk: Label
var _worn: Label
var _msg: Label
# preview
var _pv_pivot: Node3D
var _pv_avatar: Avatar
var _pv_pet: PetModel
var _spin := 0.0
var _turn_drag := false


func setup(p: Player) -> void:
	player = p
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_ask()
	_build_mall()
	ArmorIcons.instance().icon_ready.connect(_on_icon)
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
	_sel = ""
	_show("main")
	_preview_app("")
	_center(_mall)


func _center(p: Control) -> void:
	p.reset_size()
	var vp := get_viewport_rect().size
	p.position = ((vp - p.size) / 2.0).floor()


# ------------------------------------------------------------------ styles
static func _box(bg: Color, border: Color, w := 1, r := 3) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(w)
	s.set_corner_radius_all(r)
	s.content_margin_left = 8
	s.content_margin_right = 8
	s.content_margin_top = 6
	s.content_margin_bottom = 6
	return s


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


func _section(title: String) -> Control:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.36, 0.17, 0.14)
	sb.border_color = Color(0.55, 0.3, 0.22)
	sb.border_width_bottom = 1
	sb.content_margin_left = 12
	sb.content_margin_top = 4
	sb.content_margin_bottom = 4
	p.add_theme_stylebox_override("panel", sb)
	p.add_child(UI.label(title, 17, UI.PAPER, true))
	return p


# ------------------------------------------------------------------ confirm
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


# ------------------------------------------------------------------ mall
func _build_mall() -> void:
	var outer := UI.vbox(8)
	var top := UI.hbox(10)
	var title := UI.label("ITEM MALL", 22, UI.GOLD, true)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(title)
	top.add_child(UI.button("×", hide_all))
	outer.add_child(top)
	var row := UI.hbox(10)
	outer.add_child(row)
	# left: categories
	var left := UI.vbox(8)
	left.custom_minimum_size.x = 190
	_cat_btns["main"] = _cat_button("MAIN PAGE", "", "main")
	left.add_child(_cat_btns["main"])
	for cat: String in ItemMall.CATEGORIES:
		var subs: Array = ItemMall.SUBS if cat == "avatar" else ItemMall.PET_SUBS
		_cat_btns[cat] = _cat_button(ItemMall.CATEGORY_LABEL[cat], ItemMall.CATEGORY_ICON[cat], subs[0])
		_cat_btns[cat].name = "Cat_" + cat
		left.add_child(_cat_btns[cat])
		var box := UI.vbox(2)
		box.visible = false
		for sub: String in subs:
			var b := Button.new()
			b.name = "Sub_" + sub
			b.text = _sub_label(sub)
			b.flat = true
			b.focus_mode = Control.FOCUS_NONE
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			b.custom_minimum_size = Vector2(190, 34)
			b.add_theme_font_size_override("font_size", 18)
			b.add_theme_constant_override("h_separation", 0)
			var st := StyleBoxEmpty.new()
			st.content_margin_left = 58
			for k in ["normal", "hover", "pressed", "focus"]:
				b.add_theme_stylebox_override(k, st)
			b.pressed.connect(func():
				_search.text = ""
				_show(sub))
			_sub_btns[sub] = b
			box.add_child(b)
		_sub_boxes[cat] = box
		if cat == "avatar":
			_sub_box = box
		left.add_child(box)
	row.add_child(left)
	# middle: search + cards
	var mid := UI.vbox(8)
	var sh := UI.hbox(8)
	_search = LineEdit.new()
	_search.placeholder_text = "Write item name"
	_search.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_search.text_submitted.connect(func(_t): _show(_view if _view in _browse_views() else "main"))
	sh.add_child(_search)
	sh.add_child(UI.button("Search", func(): _show(_view if _view in _browse_views() else "main"), 100))
	mid.add_child(sh)
	_scroll = ScrollContainer.new()
	_scroll.custom_minimum_size = Vector2(CARD_W * 2 + 30, 560)
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_list = UI.vbox(8)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(_list)
	mid.add_child(_scroll)
	row.add_child(mid)
	# right: preview + actions + info
	var right := UI.vbox(8)
	right.custom_minimum_size.x = 300
	right.add_child(_build_preview())
	var ab := UI.hbox(8)
	_buy = UI.button("Buy", _on_buy, 140)
	_orig = UI.button("Original", func():
		_sel = ""
		_preview_app("")
		_refresh_cards(), 140)
	ab.add_child(_buy)
	ab.add_child(_orig)
	right.add_child(ab)
	var lb := UI.hbox(8)
	lb.add_child(UI.button("Buying list", func(): _show("buying"), 140))
	lb.add_child(UI.button("Obtained list", func(): _show("obtained"), 140))
	right.add_child(lb)
	var info := UI.vbox(4)
	_who = UI.label("", 15, UI.PAPER)
	_silk = UI.label("", 15, UI.GOLD)
	_worn = UI.label("", 13, UI.MUTED)
	info.add_child(_who)
	info.add_child(_silk)
	info.add_child(_worn)
	var ip := PanelContainer.new()
	ip.add_theme_stylebox_override("panel", _box(Color(0.1, 0.08, 0.06), Color(0.45, 0.36, 0.2)))
	ip.add_child(info)
	right.add_child(ip)
	_msg = UI.wrap("", 13, UI.GOLD)
	_msg.custom_minimum_size.x = 290
	right.add_child(_msg)
	row.add_child(right)
	_mall = UI.panel(outer, 0.96)
	_mall.name = "ItemMall"
	add_child(_mall)


static func _browse_views() -> Array:
	return ["main"] + ItemMall.SUBS + ItemMall.PET_SUBS


static func _sub_label(sub: String) -> String:
	return ItemMall.SUB_LABEL.get(sub, ItemMall.PET_SUB_LABEL.get(sub, sub))


func _cat_button(text: String, icon: String, view: String) -> Button:
	var b := Button.new()
	b.text = ("%s   %s" % [icon, text]) if icon != "" else text
	b.toggle_mode = true
	b.custom_minimum_size = Vector2(190, 52 if icon != "" else 44)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT if icon != "" else HORIZONTAL_ALIGNMENT_CENTER
	b.add_theme_font_size_override("font_size", 19)
	b.focus_mode = Control.FOCUS_NONE
	b.pressed.connect(func():
		_search.text = ""
		_show(view))
	return b


func _build_preview() -> Control:
	var svc := SubViewportContainer.new()
	svc.stretch = true
	svc.custom_minimum_size = Vector2(300, 380)
	svc.gui_input.connect(func(e: InputEvent):
		# turns only when dragged with the left button pressed on the preview
		if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
			_turn_drag = e.pressed and not get_viewport().gui_is_dragging()
		elif e is InputEventMouseMotion and _turn_drag and (e.button_mask & MOUSE_BUTTON_MASK_LEFT) \
				and not get_viewport().gui_is_dragging():
			_spin += e.relative.x * 0.012)
	var vp := SubViewport.new()
	vp.own_world_3d = true
	vp.transparent_bg = false
	vp.msaa_3d = Viewport.MSAA_4X
	svc.add_child(vp)
	var w := Node3D.new()
	vp.add_child(w)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.07, 0.06, 0.08)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.7, 0.66, 0.75)
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	var we := WorldEnvironment.new()
	we.environment = env
	w.add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-30, 30, 0)
	key.light_energy = 1.4
	w.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-10, 170, 0)
	rim.light_energy = 1.3
	rim.light_color = Color(0.75, 0.7, 1.0)
	w.add_child(rim)
	var floor := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.7
	cyl.bottom_radius = 0.75
	cyl.height = 0.04
	floor.mesh = cyl
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.22, 0.16, 0.1)
	fm.metallic = 0.6
	fm.roughness = 0.4
	floor.material_override = fm
	floor.position.y = -0.02
	w.add_child(floor)
	_pv_pivot = Node3D.new()
	w.add_child(_pv_pivot)
	var cam := Camera3D.new()
	cam.fov = 30
	cam.look_at_from_position(Vector3(0, 1.0, 4.2), Vector3(0, 0.92, 0), Vector3.UP)
	w.add_child(cam)
	cam.current = true
	var frame := PanelContainer.new()
	var sb := _box(Color(0, 0, 0, 0), Color(0.6, 0.48, 0.25), 2)
	sb.set_content_margin_all(2)
	frame.add_theme_stylebox_override("panel", sb)
	frame.add_child(svc)
	return frame


## Show the character in the preview, wearing item `id` ("" = as they are now).
func _preview_app(id: String) -> void:
	if _pv_pet:
		_pv_pet.queue_free()
		_pv_pet = null
	var pt := ItemMall.pet(id)
	if not pt.is_empty():
		# a pet: shown on the stand instead of the character, scaled up a little
		if _pv_avatar:
			_pv_avatar.queue_free()
			_pv_avatar = null
		_pv_pet = PetModel.new()
		_pv_pivot.add_child(_pv_pet)
		_pv_pet.setup(pt.model)
		var k := 1.05 / float(_pv_pet.def.h)
		if _pv_pet.def.get("mount", false):      # long animals: fit the length too
			var ln := float(Mount.info(String(pt.model)).get("len", 2.0)) * float(_pv_pet.def.scale)
			k = 1.5 / maxf(float(_pv_pet.def.h), ln)
		_pv_pet.scale = Vector3.ONE * k
		_pv_pet.position.y = 0.55 if PetModel.DEFS.has(pt.model) and pt.model in ["bee", "hummingbird"] else 0.0
		_pv_pet.play("idle" if pt.model != "dog" else "move")
		_update_side()
		return
	var app: Dictionary = player.c.duplicate()
	var it := ItemMall.item("", id)
	if not it.is_empty() and it.gender != app.get("gender", "male"):
		# an item for the other body: shown on a stand-in of that body
		app = {"gender": it.gender, "outfit": 0, "hair": 0, "hairColor": 0, "skin": int(player.c.get("skin", 0))}
	if not it.is_empty():
		app[ItemMall.SLOT_KEY[it.sub]] = id
	if _pv_avatar:
		_pv_avatar.queue_free()
	_pv_avatar = Avatar.new()
	_pv_pivot.add_child(_pv_avatar)
	_pv_avatar.setup(app)
	_pv_avatar.play_base(&"Idle")
	_update_side()


func _process(dt: float) -> void:
	if _mall and _mall.visible and _pv_pivot:
		# no automatic turning: the model faces the front and turns only when
		# dragged with the left mouse button
		_pv_pivot.rotation.y = lerp_angle(_pv_pivot.rotation.y, _spin, minf(1.0, dt * 10.0))


# ------------------------------------------------------------------ views
func _show(view: String) -> void:
	_view = view
	for k: String in _cat_btns:
		_cat_btns[k].button_pressed = k == view or (k == "avatar" and view in ItemMall.SUBS) or (k == "pet" and view in ItemMall.PET_SUBS)
	_sub_boxes["avatar"].visible = view in ItemMall.SUBS
	_sub_boxes["pet"].visible = view in ItemMall.PET_SUBS
	for k: String in _sub_btns:
		var col: Color = UI.GOLD if k == view else UI.PAPER
		_sub_btns[k].text = ("▸ " if k == view else "") + _sub_label(k)
		for st in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
			_sub_btns[k].add_theme_color_override(st, col)
	_refresh_cards()


func _refresh_cards() -> void:
	for ch in _list.get_children():
		ch.queue_free()
	_icons.clear()
	var q := _search.text.strip_edges()
	match _view:
		"main", "hat", "dress", "attachment":
			var sub := "" if _view == "main" else _view
			var men := ItemMall.entries("male", sub, q)
			var women := ItemMall.entries("female", sub, q)
			if _view == "main":
				_add_split("New Item", men.filter(func(a): return a.tag == "N"), women.filter(func(a): return a.tag == "N"))
			else:
				_add_split(ItemMall.SUB_LABEL[_view], men, women)
			if men.is_empty() and women.is_empty():
				_list.add_child(UI.label("No item matches \"%s\"." % q, 15, UI.MUTED))
			if _view == "main":
				_add_grid("Pet", ItemMall.PETS.filter(func(p): return q == "" or String(p.name).to_lower().contains(q.to_lower())))
		"growth_pet", "ability_pet", "vehicle":
			var list := ItemMall.pets_for(_view, q)
			_list.add_child(_section(_sub_label(_view)))
			if list.is_empty():
				_list.add_child(UI.wrap("No items yet." if q == "" else "No item matches \"%s\"." % q, 15, UI.MUTED))
			else:
				_list.add_child(UI.wrap("Ability pets collect the gold and items that drop near you. Growth pets fight beside you." , 13, UI.MUTED))
				_add_grid("", list)
		"obtained":
			_list.add_child(_section("Obtained list"))
			var own := ItemMall.entries(player.c.get("gender", "male")).filter(func(a): return ItemMall.owns(player.c, a.id))
			own += ItemMall.PETS.filter(func(a): return ItemMall.owns(player.c, a.id))
			if own.is_empty():
				_list.add_child(UI.label("You have not bought any item yet.", 15, UI.MUTED))
			else:
				_add_grid("", own)
		"buying":
			_list.add_child(_section("Buying list"))
			var log: Array = player.c.get("mall_log", [])
			if log.is_empty():
				_list.add_child(UI.label("No purchases yet.", 15, UI.MUTED))
			for e: Dictionary in log:
				var h := UI.hbox(10)
				var n := UI.label(e.name, 15, UI.PAPER)
				n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				h.add_child(n)
				h.add_child(UI.label("%s Silk" % Economy.fmt(int(e.price)), 14, UI.GOLD))
				h.add_child(UI.label(Time.get_datetime_string_from_unix_time(int(e.time)).replace("T", " ").left(16), 13, UI.MUTED))
				_list.add_child(h)
	_update_side()


func _add_grid(title: String, items: Array) -> void:
	if items.is_empty():
		return
	if title != "":
		_list.add_child(_section(title))
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 8)
	g.add_theme_constant_override("v_separation", 8)
	for a: Dictionary in items:
		g.add_child(_card(a))
	_list.add_child(g)


## Male items in the left column, female items in the right one.
func _add_split(title: String, men: Array, women: Array) -> void:
	if title != "":
		_list.add_child(_section(title))
	var h := UI.hbox(8)
	for pair in [["Male", men], ["Female", women]]:
		var col := UI.vbox(8)
		col.custom_minimum_size.x = CARD_W
		var head := UI.label(("♂  " if pair[0] == "Male" else "♀  ") + pair[0], 17,
			Color(0.55, 0.75, 1.0) if pair[0] == "Male" else Color(1.0, 0.6, 0.78), true)
		head.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		col.add_child(head)
		for a: Dictionary in pair[1]:
			col.add_child(_card(a))
		h.add_child(col)
	_list.add_child(h)


func _card(a: Dictionary) -> Control:
	var sel: bool = a.id == _sel
	var p := PanelContainer.new()
	p.custom_minimum_size = Vector2(CARD_W, ICON + 22)
	p.add_theme_stylebox_override("panel", _box(Color(0.12, 0.1, 0.09) if not sel else Color(0.26, 0.2, 0.1),
		Color(0.42, 0.34, 0.22) if not sel else UI.GOLD, 1 if not sel else 2))
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	p.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	var id: String = a.id
	p.gui_input.connect(func(e: InputEvent):
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			_select(id)
			if e.double_click:
				_on_buy())
	var h := UI.hbox(10)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# picture: the costume rendered in 3D, with an N / H badge
	var pic := PanelContainer.new()
	pic.add_theme_stylebox_override("panel", _box(Color(0.06, 0.05, 0.05), Color(0.7, 0.55, 0.25), 2, 2))
	pic.custom_minimum_size = Vector2(ICON, ICON)
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var tr := TextureRect.new()
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	tr.custom_minimum_size = Vector2(ICON - 8, ICON - 8)
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var is_pet: bool = a.has("kind")
	var ik := ("pet:%s" % id) if is_pet else "avatar:%s:%s" % [a.gender, id]
	tr.texture = ArmorIcons.icon(ik)
	if not _icons.has(ik):
		_icons[ik] = []
	_icons[ik].append(tr)
	pic.add_child(tr)
	var badge := UI.label(a.tag, 12, Color.WHITE)
	badge.add_theme_stylebox_override("normal", _box(Color(0.15, 0.3, 0.75) if a.tag == "N" else Color(0.85, 0.35, 0.12), Color(1, 1, 1, 0.6), 1, 2))
	badge.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	badge.size_flags_vertical = Control.SIZE_SHRINK_END
	pic.add_child(badge)
	h.add_child(pic)
	var v := UI.vbox(2)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var n := UI.label(a.name, 16, UI.PAPER)
	n.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	v.add_child(n)
	var pr := UI.label("%s ◉ Silk" % Economy.fmt(int(a.price)), 16, UI.GOLD)
	pr.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	v.add_child(pr)
	var mine: bool = is_pet or a.gender == player.c.get("gender", "male")
	var state := ("Out" if ItemMall.pet_out(player.c, a.kind) == id else ("Owned" if ItemMall.owns(player.c, id) else "1 Unit")) if is_pet else "Worn" if ItemMall.worn_id(player.c, a.sub) == id else ("Owned" if ItemMall.owns(player.c, id) else ("1 Unit" if mine else "%s only" % a.gender.capitalize()))
	var st := UI.label(state, 13, UI.GREEN if state in ["Worn", "Owned", "Out"] else UI.MUTED)
	st.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	v.add_child(st)
	h.add_child(v)
	p.add_child(h)
	return p


func _on_icon(key: String) -> void:
	for tr: TextureRect in _icons.get(key, []):
		if is_instance_valid(tr):
			tr.texture = ArmorIcons.icon(key)


func _select(id: String) -> void:
	_sel = id
	_preview_app(id)
	_refresh_cards()


func _update_side() -> void:
	var c := player.c
	var g: String = c.get("gender", "male")
	_who.text = "%s   Lv %d" % [c.get("name", ""), int(c.get("level", 1))]
	_silk.text = "Silk   %s%s" % [Economy.fmt(Economy.silk(c)), "  (test mode)" if Economy.TEST_MODE else ""]
	var lines := []
	var any := false
	for sub: String in ItemMall.SUBS:
		var w := ItemMall.item(g, ItemMall.worn_id(c, sub))
		any = any or not w.is_empty()
		lines.append("%s: %s" % [ItemMall.SUB_LABEL[sub], w.name if not w.is_empty() else "none"])
	for kind in ["pickup", "attack", "mount"]:
		var pp := ItemMall.pet(ItemMall.pet_out(c, kind))
		lines.append("%s: %s" % [ItemMall.PET_KIND_LABEL[kind], pp.name if not pp.is_empty() else "none"])
	_worn.text = "\n".join(lines)
	var pt := ItemMall.pet(_sel)
	if not pt.is_empty():
		_buy.disabled = false
		if pt.kind == "mount":
			_buy.text = ("Dismount" if ItemMall.pet_out(c, pt.kind) == _sel else "Ride") if ItemMall.owns(c, _sel) else "Buy"
		else:
			_buy.text = ("Send back" if ItemMall.pet_out(c, pt.kind) == _sel else "Call pet") if ItemMall.owns(c, _sel) else "Buy"
		return
	var it := ItemMall.item("", _sel)
	if not it.is_empty() and it.gender != g:
		_buy.text = "%s only" % it.gender.capitalize()
		_buy.disabled = true
	elif it.is_empty():
		_buy.text = "Take off all" if any else "Buy"
		_buy.disabled = not any
	elif ItemMall.worn_id(c, it.sub) == _sel:
		_buy.text = "Take off"
		_buy.disabled = false
	elif ItemMall.owns(c, _sel):
		_buy.text = "Wear"
		_buy.disabled = false
	else:
		_buy.text = "Buy"
		_buy.disabled = false


func _on_buy() -> void:
	var r: Dictionary
	var c := player.c
	var it := ItemMall.item(c.get("gender", "male"), _sel)
	if not ItemMall.pet(_sel).is_empty():
		if ItemMall.owns(c, _sel):
			r = player.act("pet", [_sel])
		else:
			r = player.act("mall_buy", [_sel])
	elif _sel != "" and it.is_empty():
		r = player.act("mall_buy", [_sel])        # the other body's item: refused with a reason
	elif it.is_empty():
		r = player.act("wear", ["", ""])
	elif ItemMall.worn_id(c, it.sub) == _sel:
		r = player.act("wear", ["", it.sub])
	elif ItemMall.owns(c, _sel):
		r = player.act("wear", [_sel])
	else:
		r = player.act("mall_buy", [_sel])
	_msg.text = r.msg
	_msg.add_theme_color_override("font_color", UI.GOLD if r.ok else UI.RED)
	_preview_app(_sel)
	_refresh_cards()
