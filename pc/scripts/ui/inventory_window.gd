class_name InventoryWindow
extends PanelContainer
## Inventory window (I / B): three bag pages of 4 × 8 slots on the left; on the
## right the character in 3D, turnable, framed by the equipment slots. Items
## move by drag and drop; double- or right-click uses / equips / unequips.

signal closed

## Equipment layout: [slot, column (0 left, 1 right, 2 top), row]
const LAYOUT := [
	["weapon", 2, 0], ["shield", 2, 1],
	["head", 0, 0], ["chest", 0, 1], ["legs", 0, 2], ["earring", 0, 3], ["ring", 0, 4],
	["shoulders", 1, 0], ["hands", 1, 1], ["feet", 1, 2], ["necklace", 1, 3], ["ring2", 1, 4],
]
## Item Mall Avatar slots under the character: [tab, ghost pictogram]
const AVATAR_LAYOUT := [["hat", "head"], ["dress", "chest"], ["attachment", "necklace"]]
const SLOT_PX := 54
const EQ_PX := 58

var player: Player
var page := 0
var _bag_slots: Array[Slot] = []
var _eq_slots := {}
var _av_slots := {}
var _tabs: Array[Button] = []
var _gold: Label
var _stats: Label
var _viewport: SubViewport
var _preview: Avatar
var _shown_sig := ""
var selling := false        # set while a merchant window is open
var alchemy: AlchemyWindow  # set by the HUD: right-click places items while it is open
var _pivot: Node3D
var _turn := 0.0
var _turn_drag := false
var _spin := 0.0


# ------------------------------------------------------------------ slot control
class Slot:
	extends Panel
	var win: InventoryWindow
	var kind := "bag"            # "bag", "equip" or "avatar"
	var index := 0               # bag index
	var eq := ""                 # equipment slot name (Avatar tab for "avatar")
	var icon: ItemIcon

	func _init(w: InventoryWindow, k: String, px: int) -> void:
		win = w
		kind = k
		custom_minimum_size = Vector2(px, px)
		mouse_filter = Control.MOUSE_FILTER_STOP
		icon = ItemIcon.new()
		icon.set_anchors_preset(Control.PRESET_FULL_RECT)
		icon.offset_left = 4
		icon.offset_top = 4
		icon.offset_right = -4
		icon.offset_bottom = -4
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(icon)
		add_theme_stylebox_override("panel", win._slot_box(false))

	func entry():
		if kind == "bag":
			return win.player.c.inv[index]
		if kind == "avatar":
			var id := ItemMall.worn_id(win.player.c, eq)
			return {"key": ItemMall.bag_key(id), "n": 1} if id != "" else null
		var k = win.player.c.equip.get(eq)
		return {"key": k, "n": 1, "plus": Items.plus_of(win.player.c, eq), "opts": Items.opts_of(win.player.c, eq)} if k else null

	func _get_drag_data(_pos: Vector2) -> Variant:
		var e = entry()
		if e == null:
			return null
		var prev := ItemIcon.new()
		prev.size = Vector2(46, 46)
		prev.set_item(e.key, int(e.n))
		prev.position = -prev.size / 2
		var holder := Control.new()
		holder.add_child(prev)
		set_drag_preview(holder)
		return {"from": self}

	func _can_drop_data(_pos: Vector2, d: Variant) -> bool:
		return d is Dictionary and d.has("from") and d.from is Slot and d.from != self

	func _drop_data(_pos: Vector2, d: Variant) -> void:
		win._move(d.from, self)

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed:
			if e.button_index == MOUSE_BUTTON_RIGHT or (e.button_index == MOUSE_BUTTON_LEFT and e.double_click):
				win._activate(self)
				accept_event()

	func _make_custom_tooltip(_t: String) -> Object:
		var e = entry()
		if e == null:
			if kind == "equip":
				return UI.panel(UI.label(Items.EQUIP_SLOTS[eq].label + " (empty)", 13, UI.MUTED), 0.95)
			if kind == "avatar":
				return UI.panel(UI.label("Avatar %s (empty)" % ItemMall.SUB_LABEL[eq], 13, UI.MUTED), 0.95)
			return null
		var it := Items.item(e.key)
		var v := UI.vbox(2)
		var plus := int(e.get("plus", 0))
		v.add_child(UI.label(it.name + (" +%d" % plus if plus > 0 else ""), 15, Items.rarity_color(it), true))
		for i in Items.tooltip(win.player.c, e.key, int(e.n), plus, e.get("opts", {})).split("\n").slice(1):
			var col := UI.RED if i.begins_with("Requires") or i.begins_with("Your class") else (UI.GREEN if i.contains("+") else UI.TEXT)
			v.add_child(UI.label(i, 13, col))
		if kind == "bag":
			_add_compare(v, String(e.key))
		return UI.panel(v, 0.95)

	## "Compared with what you wear": the stat changes, green better, red worse.
	func _add_compare(v: VBoxContainer, k: String) -> void:
		var slot := Items.compare_slot(win.player.c, k)
		if slot == "":
			return
		v.add_child(UI.divider())
		if not win.player.c.equip.has(slot):
			v.add_child(UI.label("Nothing worn in this slot: every stat is a gain.", 12, UI.GREEN))
			return
		var worn := Items.item(String(win.player.c.equip[slot]))
		v.add_child(UI.label("Compared with your " + String(worn.get("name", "item")) + ":", 12, UI.MUTED))
		var diff := Items.compare(win.player.c, k)
		if diff.is_empty():
			v.add_child(UI.label("Same stats.", 12, UI.MUTED))
		for d: Dictionary in diff:
			v.add_child(UI.label(("▲ " if d.delta > 0 else "▼ ") + d.text, 13, UI.GREEN if d.delta > 0 else UI.RED))

	func refresh() -> void:
		var e = entry()
		tooltip_text = " "          # enables _make_custom_tooltip
		if e == null:
			if kind == "avatar":
				for l in AVATAR_LAYOUT:
					if l[0] == eq:
						icon.set_ghost(l[1])
			elif kind == "equip":
				icon.set_ghost(Items.EQUIP_SLOTS[eq].accepts if eq != "weapon" else ("bow" if win.player.c.archetype == "archer" else "sword"))
			else:
				icon.set_item("")
			add_theme_stylebox_override("panel", win._slot_box(false))
		else:
			icon.set_item(e.key, int(e.n))
			add_theme_stylebox_override("panel", win._slot_box(true, Items.rarity_color(Items.item(e.key))))
		# held by the alchemy window: dimmed with a teal edge, cannot be moved
		var held := kind == "bag" and index in win.player.alchemy_lock
		icon.modulate = Color(0.55, 0.75, 0.75) if held else Color.WHITE
		if held:
			var b: StyleBoxFlat = win._slot_box(true, AlchemyWindow.TEAL)
			add_theme_stylebox_override("panel", b)


# ------------------------------------------------------------------ build
func setup(p: Player) -> void:
	player = p
	add_theme_stylebox_override("panel", _frame_box())
	var root := UI.vbox(10)
	add_child(root)
	# title bar
	var title := HBoxContainer.new()
	var t := UI.label("Inventory", 22, UI.GOLD, true)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_child(t)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(30, 30)
	x.pressed.connect(func(): visible = false; closed.emit())
	title.add_child(x)
	root.add_child(title)
	root.add_child(UI.divider())
	var body := UI.hbox(16)
	root.add_child(body)
	body.add_child(_build_bag())
	body.add_child(_build_paperdoll())
	refresh()


func _build_bag() -> Control:
	var v := UI.vbox(0)
	var tabs := UI.hbox(4)
	for i in Items.PAGES:
		var b := Button.new()
		b.text = UI.t("Page %d") % (i + 1)
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(82, 32)
		b.pressed.connect(_set_page.bind(i))
		tabs.add_child(b)
		_tabs.append(b)
	var sort := Button.new()
	sort.text = "Sort"
	sort.focus_mode = Control.FOCUS_NONE
	sort.custom_minimum_size = Vector2(56, 26)
	sort.tooltip_text = "Sort all bag pages: equipment by slot and level, then\nAvatar items, potions and the rest; merges partial stacks."
	sort.pressed.connect(sort_bag)
	v.add_child(tabs)
	var grid := GridContainer.new()
	grid.columns = Items.PAGE_COLS
	grid.add_theme_constant_override("h_separation", 4)
	grid.add_theme_constant_override("v_separation", 4)
	for i in Items.PAGE_SIZE:
		var s := Slot.new(self, "bag", SLOT_PX)
		grid.add_child(s)
		_bag_slots.append(s)
	var well := PanelContainer.new()
	well.add_theme_stylebox_override("panel", _well_box())
	well.add_child(grid)
	v.add_child(well)
	# gold
	var g := PanelContainer.new()
	g.add_theme_stylebox_override("panel", _well_box())
	var gh := UI.hbox(8)
	gh.add_child(sort)
	var al := Button.new()
	al.name = "AlchemyButton"
	al.text = "Alchemy"
	al.focus_mode = Control.FOCUS_NONE
	al.custom_minimum_size = Vector2(76, 26)
	al.tooltip_text = "Open the alchemy window (K): enhance equipment with elixirs\nand add magic or attribute stones."
	al.pressed.connect(func(): if alchemy: alchemy.open())
	gh.add_child(al)
	_gold = UI.label("0", 17, UI.PAPER, true)
	_gold.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_gold.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gh.add_child(_gold)
	gh.add_child(UI.label("Gold", 16, UI.GOLD))
	g.add_child(gh)
	var spacer := Control.new()
	spacer.custom_minimum_size.y = 8
	v.add_child(spacer)
	v.add_child(g)
	return v


func _build_paperdoll() -> Control:
	var area := Control.new()
	var W := 2 * EQ_PX + 230 + 24
	var H := 2 * EQ_PX + 5 * (EQ_PX + 10) + 70 + EQ_PX + 26
	area.custom_minimum_size = Vector2(W, H)
	var bg := Panel.new()
	bg.add_theme_stylebox_override("panel", _well_box())
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	area.add_child(bg)
	# 3D character preview between the two slot columns
	var svc := SubViewportContainer.new()
	svc.stretch = true
	svc.position = Vector2(EQ_PX + 16, EQ_PX + 22)
	svc.size = Vector2(W - 2 * EQ_PX - 32, H - EQ_PX - 80 - EQ_PX - 26)
	svc.mouse_filter = Control.MOUSE_FILTER_PASS
	svc.gui_input.connect(_preview_input)
	area.add_child(svc)
	_viewport = SubViewport.new()
	_viewport.own_world_3d = true
	_viewport.transparent_bg = true
	_viewport.msaa_3d = Viewport.MSAA_4X
	_viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	svc.add_child(_viewport)
	_build_preview_scene()
	# equipment slots
	for l in LAYOUT:
		var s := Slot.new(self, "equip", EQ_PX)
		s.eq = l[0]
		match int(l[1]):
			0: s.position = Vector2(8, EQ_PX + 26 + int(l[2]) * (EQ_PX + 10))
			1: s.position = Vector2(W - EQ_PX - 8, EQ_PX + 26 + int(l[2]) * (EQ_PX + 10))
			2: s.position = Vector2(8 if int(l[2]) == 0 else W - EQ_PX - 8, 8)
		area.add_child(s)
		_eq_slots[l[0]] = s
	# Item Mall Avatar slots (Hat, Dress, Attachment) along the bottom
	var av_y := H - EQ_PX - 12
	var av_l := UI.label("Avatar", 13, UI.GOLD)
	av_l.position = Vector2(12, av_y + EQ_PX / 2.0 - 10)
	area.add_child(av_l)
	for i in AVATAR_LAYOUT.size():
		var s := Slot.new(self, "avatar", EQ_PX)
		s.eq = AVATAR_LAYOUT[i][0]
		s.name = "Avatar_" + s.eq
		s.position = Vector2(W / 2.0 - 1.5 * EQ_PX - 10 + i * (EQ_PX + 10), av_y)
		area.add_child(s)
		_av_slots[s.eq] = s
	# stats line and turn buttons
	_stats = UI.label("", 12, UI.TEXT)
	_stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_stats.position = Vector2(EQ_PX + 16, 6)
	_stats.size = Vector2(W - 2 * EQ_PX - 32, EQ_PX + 6)
	_stats.autowrap_mode = TextServer.AUTOWRAP_WORD
	area.add_child(_stats)
	var turn := UI.hbox(6)
	for d in [["◀", -1.0], ["●", 0.0], ["▶", 1.0]]:
		var b := Button.new()
		b.text = d[0]
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(44, 30)
		var dir: float = d[1]
		b.button_down.connect(func(): _turn = dir; if dir == 0.0: _spin = 0.0)
		b.button_up.connect(func(): _turn = 0.0)
		turn.add_child(b)
	turn.position = Vector2(W / 2.0 - 75, H - EQ_PX - 26 - 44)
	area.add_child(turn)
	return area


func _build_preview_scene() -> void:
	var w := Node3D.new()
	_viewport.add_child(w)
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.55, 0.5, 0.45)
	env.ambient_light_energy = 0.7
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = env
	w.add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-25, -30, 0)
	key.light_energy = 1.4
	key.light_color = Color(1.0, 0.9, 0.78)
	w.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-10, 160, 0)
	rim.light_energy = 1.1
	rim.light_color = Color(0.7, 0.8, 1.0)
	w.add_child(rim)
	# a soft gold medallion floor under the feet
	var floor := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.75
	cyl.bottom_radius = 0.8
	cyl.height = 0.04
	floor.mesh = cyl
	var fm := StandardMaterial3D.new()
	fm.albedo_color = Color(0.25, 0.18, 0.1)
	fm.metallic = 0.6
	fm.roughness = 0.4
	floor.material_override = fm
	floor.position.y = -0.02
	w.add_child(floor)
	_pivot = Node3D.new()
	w.add_child(_pivot)
	var cam := Camera3D.new()
	cam.fov = 30
	cam.position = Vector3(0, 1.0, 4.4)
	cam.look_at_from_position(cam.position, Vector3(0, 0.92, 0), Vector3.UP)
	w.add_child(cam)
	cam.current = true
	_rebuild_avatar()


func _rebuild_avatar() -> void:
	if _preview:
		_preview.queue_free()
	_preview = Avatar.new()
	_pivot.add_child(_preview)
	_preview.setup(player.c)
	_preview.hold_equipment(player.c)
	_shown_sig = _preview_sig()
	_preview.play_base(&"Idle")


func _preview_sig() -> String:
	return str(player.c.get("equip", {})) + str(player.c.get("equip_plus", {}))


## The model turns only while the left button, pressed ON the preview, is
## dragged (never while an item is being dragged across it, and never by itself).
func _preview_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_turn_drag = e.pressed and not get_viewport().gui_is_dragging()
	elif e is InputEventMouseMotion and _turn_drag and (e.button_mask & MOUSE_BUTTON_MASK_LEFT) \
			and not get_viewport().gui_is_dragging():
		_spin += e.relative.x * 0.012


func _process(dt: float) -> void:
	if not visible or not _pivot:
		_turn = 0.0
		_turn_drag = false
		return
	if _turn != 0.0 and not Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		_turn = 0.0                       # a turn button's release was missed
	_spin += _turn * dt * 2.5
	_pivot.rotation.y = lerp_angle(_pivot.rotation.y, _spin, minf(1.0, dt * 10.0))


# ------------------------------------------------------------------ logic
func sort_bag() -> void:
	player.act("sort")
	_after_change(false)


func _set_page(i: int) -> void:
	page = i
	refresh()


func refresh() -> void:
	if not player:
		return
	for i in _tabs.size():
		_tabs[i].button_pressed = i == page
	for i in _bag_slots.size():
		_bag_slots[i].index = page * Items.PAGE_SIZE + i
		_bag_slots[i].refresh()
	for k in _eq_slots:
		_eq_slots[k].refresh()
	for k in _av_slots:
		_av_slots[k].refresh()
	_gold.text = Economy.fmt(Economy.balance(player.c))
	# equipment changed elsewhere (bought and worn at a shop, ...): redress the preview
	if _pivot and _preview_sig() != _shown_sig:
		_rebuild_avatar()
	var s := player.stats
	_stats.text = "Lv %d %s\nATK %d   P.DEF %d   M.DEF %d\nHP %d   MP %d" % [s.level, Game.ARCHETYPES[player.c.archetype].name, s.atk, s.def, s.mdef, s.maxHP, s.maxMP]


static func _thousands(n: int) -> String:
	var t := str(n)
	var out := ""
	while t.length() > 3:
		out = "," + t.right(3) + out
		t = t.left(t.length() - 3)
	return t + out


func _move(from: Slot, to: Slot) -> void:
	if from.kind == "avatar" or to.kind == "avatar":
		_move_avatar(from, to)
		return
	# every change goes through Player.act (online the server checks it)
	if from.kind == "bag" and to.kind == "bag":
		player.act("move", [from.index, to.index])
	elif from.kind == "bag" and to.kind == "equip":
		player.act("equip", [from.index, to.eq])
	elif from.kind == "equip" and to.kind == "bag":
		player.act("unequip", [from.eq, to.index])
	else:
		# equip -> equip: only the two ring slots can swap
		player.act("ring_swap", [from.eq, to.eq])
	_after_change(from.kind == "equip" or to.kind == "equip")


## Drag and drop with the Avatar slots: a bag item onto its own tab wears it,
## a worn item onto an empty bag slot takes it off there.
func _move_avatar(from: Slot, to: Slot) -> void:
	if from.kind == "bag" and to.kind == "avatar":
		var it := Items.item(from.entry().key)
		if it.get("kind", "") != "avatar" or it.sub != to.eq:
			player.message.emit("That does not go there.", UI.RED)
			return
		player.act("wear", [it.mall_id])
	elif from.kind == "avatar" and to.kind == "bag":
		var e = to.entry()
		if e != null:
			var it := Items.item(e.key)
			if it.get("kind", "") == "avatar" and it.sub == from.eq:
				player.act("wear", [it.mall_id])          # swap with the worn one
			else:
				player.message.emit("Drop it on an empty slot.", UI.RED)
				return
		else:
			player.act("wear", ["", from.eq, to.index])
	else:
		player.message.emit("That does not go there.", UI.RED)
		return
	_rebuild_avatar()
	refresh()


func _activate(s: Slot) -> void:
	if s.entry() == null:
		return
	if s.kind == "avatar":
		player.act("wear", ["", s.eq])
		_rebuild_avatar()
		refresh()
		return
	if s.kind == "bag" and alchemy and alchemy.visible:
		alchemy.place(s.index)                 # the alchemy window is open: right-click places
		refresh()
		return
	if s.kind == "bag" and selling:
		player.act("sell", [s.index])          # a shop is open: right-click sells
		refresh()
		return
	if s.kind == "bag":
		player.act("use", [s.index])
	else:
		player.act("unequip", [s.eq, -1])
	_after_change(true)


func _after_change(equip: bool) -> void:
	if equip:
		player.equipment_changed()
		_rebuild_avatar()
	else:
		player.changed.emit()
	refresh()


# ------------------------------------------------------------------ styles
func _frame_box() -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.07, 0.055, 0.045, 0.96)
	b.border_color = UI.GOLD_DIM
	b.set_border_width_all(2)
	b.set_corner_radius_all(4)
	b.shadow_color = Color(0, 0, 0, 0.6)
	b.shadow_size = 12
	b.set_content_margin_all(14)
	return b


func _well_box() -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.03, 0.025, 0.02, 0.9)
	b.border_color = Color(0.32, 0.26, 0.18)
	b.set_border_width_all(1)
	b.set_corner_radius_all(3)
	b.set_content_margin_all(8)
	return b


func _slot_box(filled: bool, rar := Color(0, 0, 0)) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.1, 0.085, 0.07) if filled else Color(0.055, 0.045, 0.04)
	b.border_color = rar.darkened(0.25) if filled else Color(0.24, 0.2, 0.15)
	b.set_border_width_all(2 if filled else 1)
	b.set_corner_radius_all(3)
	if filled:
		b.shadow_color = Color(rar, 0.25)
		b.shadow_size = 3
	return b
