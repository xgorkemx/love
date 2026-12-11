class_name SkillWindow
extends PanelContainer
## Skill Window (S): the selected build, character level, skill points and
## mastery totals; six mastery tabs, each with its mastery level (raised with
## skill points) and a skill tree whose lines show the prerequisites. Skills
## are learned / upgraded with ADD under the icon, the Learn / Upgrade buttons
## or a double-click, and dragged from here onto the skill bar. Every action
## goes through Player -> SkillBook, which enforces the rules.
## Draggable by its title bar, resizable from the corner, scrolls.

const NODE := 56.0
const COL_W := 86.0              # one skill level step (tier) per column
const ROW_H := 94.0             # one skill line per row
const LEFT := 92.0               # row header icon on the left
const LINES := 3
const TIERS := 5
const GROUPS := {"weapon": ["shadowblade", "arcanum", "marksman"], "force": ["inferno", "frostborn", "stormcaller"]}
const MIN_SIZE := Vector2(780, 600)

var player: Player
var tooltip: SkillTooltip
var tab := ""
var selected := ""
var _tabs := {}
var _groups := {}                # "weapon" / "force" -> Button
var group := "weapon"
var _sp_l: Label
var _total_l: Label
var _nodes := {}                 # skill id -> _Node
var _tree: _Tree
var _scroll: ScrollContainer
var _build_icon: TextureRect
var _build_name: Label
var _build_desc: Label
var _info: Label
var _m_icon: TextureRect
var _m_name: Label
var _m_desc: Label
var _m_level: Label
var _m_bar: ProgressBar
var _m_raise: Button
var _m_note: Label
var _d_icon: TextureRect
var _d_name: Label
var _d_text: Label
var _learn_btn: Button
var _upgrade_btn: Button
var _drag := false
var _resize := false
var _chooser: PanelContainer
var _confirm: PanelContainer


# ------------------------------------------------------------------ tree canvas
class _Tree:
	extends Control
	var win: SkillWindow

	func _draw() -> void:
		var c: Dictionary = win.player.c
		var mcol: Color = SkillData.mastery(win.tab).color
		var used := {}
		for id in win._nodes:
			used[win._nodes[id].get_meta("cell")] = true
		for line in SkillWindow.LINES:
			var y := 8.0 + line * SkillWindow.ROW_H
			# row band, header box and empty slots (like a grid of skill slots)
			draw_rect(Rect2(Vector2(4, y - 4), Vector2(size.x - 8, SkillWindow.ROW_H - 6)), Color(1, 1, 1, 0.03 if line % 2 == 0 else 0.012))
			var hr := Rect2(Vector2(14, y + 4), Vector2(SkillWindow.NODE, SkillWindow.NODE))
			draw_rect(hr.grow(4), Color(0, 0, 0, 0.75))
			draw_rect(hr.grow(2), mcol.darkened(0.45), false, 2.0)
			for t in SkillWindow.TIERS:
				if used.has(Vector2i(t, line)):
					continue
				var r := Rect2(Vector2(SkillWindow.LEFT + t * SkillWindow.COL_W, y), Vector2(SkillWindow.NODE, SkillWindow.NODE))
				draw_rect(r, Color(0.06, 0.055, 0.05))
				draw_rect(r, Color(0.2, 0.18, 0.15), false, 1.0)
				var cen := r.get_center()
				draw_colored_polygon(PackedVector2Array([cen + Vector2(0, -9), cen + Vector2(9, 0), cen + Vector2(0, 9), cen + Vector2(-9, 0)]), Color(0.16, 0.15, 0.13))
		# prerequisite connections: left to right, with an elbow between lines
		for id in win._nodes:
			var n: Control = win._nodes[id]
			for pre in SkillData.skill(id).pre:
				if not win._nodes.has(pre):
					continue
				var a: Control = win._nodes[pre]
				var learned := SkillBook.knows(c, pre)
				var col := mcol.lightened(0.35) if learned else Color(0.4, 0.37, 0.32)
				var w := 3.0 if learned else 2.0
				var p0 := a.position + Vector2(SkillWindow.NODE + 3, SkillWindow.NODE / 2.0)
				var p1 := n.position + Vector2(-4, SkillWindow.NODE / 2.0)
				var pts := PackedVector2Array([p0, p1])
				if absf(p0.y - p1.y) > 1.0:
					var mx := p1.x - 10.0
					pts = PackedVector2Array([p0, Vector2(mx, p0.y), Vector2(mx, p1.y), p1])
				draw_polyline(pts, Color(0, 0, 0, 0.6), w + 3.0)
				draw_polyline(pts, col, w)
				draw_colored_polygon(PackedVector2Array([p1 + Vector2(2, 0), p1 + Vector2(-7, -6), p1 + Vector2(-7, 6)]), col)


class _Node:
	extends Control
	var win: SkillWindow
	var id := ""
	var icon: TextureRect
	var badge: Label
	var btn: Button
	var st := ""
	var _hover := false

	func _init(w: SkillWindow, sid: String) -> void:
		win = w
		id = sid
		custom_minimum_size = Vector2(SkillWindow.NODE, SkillWindow.NODE + 26)
		size = custom_minimum_size
		mouse_filter = Control.MOUSE_FILTER_STOP
		icon = TextureRect.new()
		icon.texture = SkillData.icon(sid)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.position = Vector2(3, 3)
		icon.size = Vector2(SkillWindow.NODE - 6, SkillWindow.NODE - 6)
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(icon)
		badge = UI.label("", 13, UI.PAPER, true)
		badge.add_theme_constant_override("outline_size", 5)
		badge.add_theme_color_override("font_outline_color", Color.BLACK)
		badge.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		badge.position = Vector2(SkillWindow.NODE - 24, SkillWindow.NODE - 20)
		badge.size = Vector2(22, 18)
		badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(badge)
		btn = Button.new()
		btn.focus_mode = Control.FOCUS_NONE
		btn.add_theme_font_size_override("font_size", UI.MIN_TEXT)
		btn.position = Vector2(-4, SkillWindow.NODE + 3)
		btn.size = Vector2(SkillWindow.NODE + 8, 20)
		btn.pressed.connect(func(): win.do_learn(id))
		btn.mouse_entered.connect(func(): win.tooltip.show_skill(win.player, id))
		btn.mouse_exited.connect(func(): win.tooltip.hide_tip())
		add_child(btn)
		mouse_entered.connect(func():
			_hover = true
			queue_redraw()
			win.tooltip.show_skill(win.player, id))
		mouse_exited.connect(func():
			_hover = false
			queue_redraw()
			win.tooltip.hide_tip())

	func update() -> void:
		var c: Dictionary = win.player.c
		st = SkillBook.state(c, id)
		var lv := SkillBook.skill_level(c, id)
		badge.text = str(lv) if lv > 0 else ""
		var dim := st in ["locked", "incompatible"]
		icon.modulate = Color(0.42, 0.42, 0.42) if dim else Color.WHITE
		var why := SkillBook.can_learn(c, id)
		match st:
			"maxed":
				btn.text = "MAX"
				btn.disabled = true
			"incompatible":
				btn.text = "BUILD"
				btn.disabled = true
			"locked":
				var rl := SkillData.req_level(id, lv + 1)
				btn.text = ("Lv %d" % rl) if SkillBook.eff_level(c) < rl else "LOCKED"
				btn.disabled = true
			_:
				btn.text = "ADD"
				btn.disabled = why != ""
		btn.tooltip_text = ""
		_style_btn()
		queue_redraw()

	func _style_btn() -> void:
		var on := not btn.disabled
		for s in ["normal", "hover", "pressed", "disabled"]:
			var sb := StyleBoxFlat.new()
			sb.set_corner_radius_all(2)
			sb.set_border_width_all(1)
			if on:
				sb.bg_color = {"normal": Color("2a4a7a"), "hover": Color("3a64a2"), "pressed": Color("1d3558"), "disabled": Color("2a4a7a")}[s]
				sb.border_color = Color("9cc4ff")
			else:
				sb.bg_color = Color(0.1, 0.09, 0.08)
				sb.border_color = Color("5e4a2a") if st != "incompatible" else Color("6a2020")
			btn.add_theme_stylebox_override(s, sb)
		btn.add_theme_color_override("font_disabled_color", Color("d8c79a") if st == "maxed" else (Color("d06a5a") if st == "incompatible" else Color(0.6, 0.57, 0.5)))
		btn.add_theme_color_override("font_color", Color.WHITE)

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, Vector2(SkillWindow.NODE, SkillWindow.NODE))
		var mcol: Color = SkillData.mastery(SkillData.skill(id).m).color
		var frame := Color(0.25, 0.22, 0.18)
		match st:
			"learned": frame = mcol.lightened(0.3)
			"maxed": frame = Color("e8c26a")
			"available": frame = Color("9cc4ff")
			"incompatible": frame = Color("7a2525")
		draw_rect(r.grow(3), Color(0, 0, 0, 0.8))
		draw_rect(r, frame, false, 3.0)
		if badge.text != "":
			var br := Rect2(Vector2(SkillWindow.NODE - 22, SkillWindow.NODE - 19), Vector2(22, 19))
			draw_rect(br, Color(0.05, 0.05, 0.06, 0.92))
			draw_rect(br, Color(0.55, 0.5, 0.42), false, 1.0)
		if win.selected == id:
			draw_rect(r.grow(5), Color("f2d48a"), false, 2.0)
		if _hover:
			draw_rect(r.grow(1), Color(1, 1, 1, 0.5), false, 1.0)

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
			win.select(id)
			if e.double_click:
				win.do_learn(id)
			accept_event()

	func _get_drag_data(_p: Vector2) -> Variant:
		var c: Dictionary = win.player.c
		if not SkillBook.knows(c, id) or SkillData.skill(id).kind == "passive":
			return null
		var prev := TextureRect.new()
		prev.texture = SkillData.icon(id)
		prev.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		prev.size = Vector2(44, 44)
		prev.position = -prev.size / 2
		var holder := Control.new()
		holder.add_child(prev)
		set_drag_preview(holder)
		win.tooltip.hide_tip()
		return {"skill": id}


# ------------------------------------------------------------------ build
func setup(p: Player, tip: SkillTooltip) -> void:
	player = p
	tooltip = tip
	theme = UI.theme()
	mouse_filter = Control.MOUSE_FILTER_STOP
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.07, 0.065, 0.07, 0.97)
	sb.border_color = Color("9c7a3e")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(5)
	sb.shadow_color = Color(0, 0, 0, 0.6)
	sb.shadow_size = 10
	sb.content_margin_left = 10
	sb.content_margin_right = 10
	sb.content_margin_top = 6
	sb.content_margin_bottom = 10
	add_theme_stylebox_override("panel", sb)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	add_child(v)
	v.add_child(_title_bar())
	v.add_child(_build_strip())
	v.add_child(_tab_row())
	v.add_child(_mastery_header())
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	var inner := PanelContainer.new()
	var isb := StyleBoxFlat.new()
	isb.bg_color = Color(0.03, 0.028, 0.03, 0.9)
	isb.border_color = Color("4a3a22")
	isb.set_border_width_all(1)
	inner.add_theme_stylebox_override("panel", isb)
	inner.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inner.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_tree = _Tree.new()
	_tree.win = self
	_tree.custom_minimum_size = Vector2(LEFT + COL_W * TIERS + 10, ROW_H * LINES + 6)
	_tree.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	inner.add_child(_tree)
	_tree.resized.connect(_place_nodes)
	_scroll.add_child(inner)
	v.add_child(_scroll)
	v.add_child(_detail_bar())
	v.add_child(_status_strip())
	# the resize grip sits in an overlay: a PanelContainer stretches its
	# children over the whole window, so the grip itself must not be one
	var overlay := Control.new()
	overlay.name = "Overlay"
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(overlay)
	var grip := Control.new()
	grip.name = "Grip"
	grip.mouse_default_cursor_shape = Control.CURSOR_FDIAGSIZE
	grip.gui_input.connect(_grip_input)
	grip.draw.connect(func():
		for i in 3:
			grip.draw_line(Vector2(16, 4 + i * 5), Vector2(4 + i * 5, 16), Color("9c7a3e"), 1.5))
	grip.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	grip.offset_left = -16
	grip.offset_top = -16
	grip.offset_right = 0
	grip.offset_bottom = 0
	overlay.add_child(grip)
	size = Vector2(860, 760)
	visible = false
	player.skills_changed.connect(refresh)
	player.changed.connect(_light_refresh)
	set_tab(SkillData.build(SkillBook.build_id(player.c)).get("primary", "shadowblade"))


func _title_bar() -> Control:
	var bar := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.13, 0.1, 0.07)
	sb.border_color = Color("6e5530")
	sb.border_width_bottom = 1
	sb.content_margin_left = 8
	sb.content_margin_right = 4
	bar.add_theme_stylebox_override("panel", sb)
	bar.mouse_filter = Control.MOUSE_FILTER_STOP
	bar.mouse_default_cursor_shape = Control.CURSOR_MOVE
	bar.gui_input.connect(_title_input)
	var h := HBoxContainer.new()
	var t := UI.label("SKILLS  ·  MASTERY", 18, UI.GOLD, true)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(t)
	var hint := UI.label("S: open / close   ·   drag skills to the bar", 12, UI.MUTED)
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(hint)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(30, 26)
	x.pressed.connect(close)
	h.add_child(x)
	bar.add_child(h)
	return bar


func _build_strip() -> Control:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	_build_icon = TextureRect.new()
	_build_icon.custom_minimum_size = Vector2(60, 60)
	_build_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	h.add_child(_build_icon)
	var bv := VBoxContainer.new()
	bv.add_theme_constant_override("separation", 2)
	bv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var tl := UI.label("BUILD", 11, UI.MUTED, true)
	bv.add_child(tl)
	_build_name = UI.label("", 20, UI.GOLD, true)
	bv.add_child(_build_name)
	_build_desc = UI.wrap("", 13, UI.TEXT)
	_build_desc.custom_minimum_size.x = 380
	bv.add_child(_build_desc)
	h.add_child(bv)
	_info = UI.label("", 14, UI.PAPER)
	_info.custom_minimum_size.x = 200
	h.add_child(_info)
	var ch := UI.button("Change Build", open_chooser, 130)
	ch.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(ch)
	return h


func _tab_row() -> Control:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	# top: Weapon | Force
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 3)
	for g in ["weapon", "force"]:
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.text = "Weapon" if g == "weapon" else "Force"
		b.add_theme_font_size_override("font_size", 16)
		b.custom_minimum_size = Vector2(130, 32)
		b.pressed.connect(func(): set_group(g))
		top.add_child(b)
		_groups[g] = b
	v.add_child(top)
	# below: the three masteries of the open group
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 4)
	var pad := MarginContainer.new()
	pad.add_theme_constant_override("margin_top", 6)
	pad.add_child(h)
	for m in SkillData.MASTERY_ORDER:
		var b := Button.new()
		b.focus_mode = Control.FOCUS_NONE
		b.icon = SkillData.icon(SkillData.mastery(m).icon)
		b.expand_icon = false
		b.add_theme_constant_override("icon_max_width", 22)
		b.text = SkillData.mastery(m).name
		b.add_theme_font_size_override("font_size", 14)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size.y = 36
		b.pressed.connect(func(): set_tab(m))
		h.add_child(b)
		_tabs[m] = b
	v.add_child(pad)
	return v


static func group_of(m: String) -> String:
	return "weapon" if m in GROUPS.weapon else "force"


## Open the Weapon or Force page (its last / first mastery).
func set_group(g: String) -> void:
	if group == g and group_of(tab) == g:
		return
	var pick: String = GROUPS[g][0]
	var c := player.c
	for m in GROUPS[g]:                    # prefer a mastery the build can use
		if SkillBook.mastery_compatible(c, m) == "":
			pick = m
			break
	set_tab(pick)


func _mastery_header() -> Control:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.1, 0.08, 0.08)
	sb.border_color = Color("6e5530")
	sb.set_border_width_all(1)
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	p.add_theme_stylebox_override("panel", sb)
	p.name = "MHead"
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	_m_icon = TextureRect.new()
	_m_icon.custom_minimum_size = Vector2(46, 46)
	_m_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	h.add_child(_m_icon)
	var nv := VBoxContainer.new()
	nv.add_theme_constant_override("separation", 0)
	nv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_m_name = UI.label("", 18, UI.PAPER, true)
	nv.add_child(_m_name)
	_m_desc = UI.wrap("", 12, UI.MUTED)
	_m_desc.custom_minimum_size.x = 330
	nv.add_child(_m_desc)
	h.add_child(nv)
	var lv := VBoxContainer.new()
	lv.add_theme_constant_override("separation", 2)
	_m_level = UI.label("", 15, UI.GOLD, true)
	_m_level.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	lv.add_child(_m_level)
	_m_bar = ProgressBar.new()
	_m_bar.custom_minimum_size = Vector2(170, 10)
	_m_bar.show_percentage = false
	_m_bar.max_value = SkillData.CHAPTER_CAP
	lv.add_child(_m_bar)
	_m_note = UI.label("", 11, UI.MUTED)
	_m_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	lv.add_child(_m_note)
	h.add_child(lv)
	_m_raise = UI.button("Raise mastery", func(): _raise(), 140)
	_m_raise.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(_m_raise)
	p.add_child(h)
	return p


func _status_strip() -> Control:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.05, 0.045, 0.05)
	sb.border_color = Color("4a3a22")
	sb.set_border_width_all(1)
	sb.content_margin_left = 12
	sb.content_margin_right = 26
	sb.content_margin_top = 4
	sb.content_margin_bottom = 4
	p.add_theme_stylebox_override("panel", sb)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 40)
	_sp_l = UI.label("", 15, UI.GOLD)
	_total_l = UI.label("", 15, Color("9cc4ff"))
	h.add_child(_sp_l)
	h.add_child(_total_l)
	p.add_child(h)
	return p


func _detail_bar() -> Control:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.1, 0.08, 0.07)
	sb.border_color = Color("6e5530")
	sb.set_border_width_all(1)
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	p.add_theme_stylebox_override("panel", sb)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	_d_icon = TextureRect.new()
	_d_icon.custom_minimum_size = Vector2(44, 44)
	_d_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	h.add_child(_d_icon)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_d_name = UI.label("Select a skill", 16, UI.GOLD, true)
	v.add_child(_d_name)
	_d_text = UI.wrap("", 13, UI.TEXT)
	_d_text.custom_minimum_size.x = 380
	v.add_child(_d_text)
	h.add_child(v)
	_learn_btn = UI.button("Learn Skill", func(): do_learn(selected), 120)
	_upgrade_btn = UI.button("Upgrade Skill", func(): do_learn(selected), 130)
	for b in [_learn_btn, _upgrade_btn]:
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(b)
	p.add_child(h)
	return p


# ------------------------------------------------------------------ behaviour
func toggle() -> void:
	if visible:
		close()
	else:
		open()


func open() -> void:
	visible = true
	refresh()
	if position == Vector2.ZERO:
		var vp := get_viewport_rect().size
		position = ((vp - size) / 2.0 - Vector2(0, 30)).floor()
		position.y = maxf(10.0, position.y)
	move_to_front()


func close() -> void:
	visible = false
	tooltip.hide_tip()
	if _chooser:
		_chooser.visible = false
	if _confirm:
		_confirm.visible = false


## Lines are rows (a skill chain), tiers are columns, left to right.
func _place_nodes() -> void:
	for id in _nodes:
		var n: Control = _nodes[id]
		var cell: Vector2i = n.get_meta("cell")
		n.position = Vector2(LEFT + cell.x * COL_W, 8 + cell.y * ROW_H)
	_tree.queue_redraw()


func set_tab(m: String) -> void:
	tab = m
	group = group_of(m)
	for ch in _tree.get_children():
		ch.queue_free()
	_nodes.clear()
	var heads := {}
	for id in SkillData.skills_of(m):
		var s := SkillData.skill(id)
		var n := _Node.new(self, id)
		n.set_meta("cell", Vector2i(int(s.row), int(s.col)))     # tier -> column, line -> row
		_tree.add_child(n)
		_nodes[id] = n
		if not heads.has(int(s.col)) or int(s.row) > int(SkillData.skill(heads[int(s.col)]).row):
			heads[int(s.col)] = id
	# row headers: where the line leads (its highest skill), dimmed
	for line in heads:
		var hid: String = heads[line]
		var t := TextureRect.new()
		t.texture = SkillData.icon(hid)
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.size = Vector2(NODE - 8, NODE - 8)
		t.position = Vector2(18, 8 + line * ROW_H + 8)
		t.modulate = Color(0.62, 0.58, 0.55)
		t.tooltip_text = "Skill line leading to %s" % SkillData.skill(hid).name
		_tree.add_child(t)
	_place_nodes()
	if selected == "" or SkillData.skill(selected).m != m:
		selected = SkillData.skills_of(m)[0]
	refresh()


func select(id: String) -> void:
	selected = id
	refresh()


func do_learn(id: String) -> void:
	if id == "":
		return
	var r: Dictionary = player.act("learn", [id])
	if r.ok:
		_flash(id)
	if tooltip.shown_for() == id:
		tooltip.show_skill(player, id)


func _flash(id: String) -> void:
	var n: Control = _nodes.get(id)
	if n:
		n.pivot_offset = n.size / 2.0
		n.scale = Vector2(1.18, 1.18)
		create_tween().tween_property(n, "scale", Vector2.ONE, 0.2)


func _raise() -> void:
	player.act("mastery", [tab])


func _light_refresh() -> void:
	if visible:
		_update_header()


func _update_header() -> void:
	var c := player.c
	var b := SkillData.build(SkillBook.build_id(c))
	_build_icon.texture = SkillData.icon(b.icon)
	_build_name.text = b.name
	_build_name.add_theme_color_override("font_color", b.color.lightened(0.3))
	_build_desc.text = b.desc
	_info.text = "Character level  %d / %d\nSkill points  %s%s\nTotal mastery  %d / %d" % [SkillBook.eff_level(c), SkillData.CHAPTER_CAP,
		Economy.fmt(SkillBook.sp(c)), "  (test mode)" if SkillBook.test_mode() else "", SkillBook.total_mastery(c), SkillBook.mastery_cap_total(c)]


func refresh() -> void:
	if not player:
		return
	_update_header()
	var c := player.c
	for g in _groups:
		var gb: Button = _groups[g]
		var on: bool = g == group
		for st_name in ["normal", "hover", "pressed"]:
			var gsb := StyleBoxFlat.new()
			gsb.bg_color = Color("2d6f96") if on else (Color("2a2a2e") if st_name == "hover" else Color("18181b"))
			gsb.border_color = Color("9fd2ef") if on else Color("4a4a50")
			gsb.set_border_width_all(1)
			gsb.set_corner_radius_all(3)
			gsb.corner_radius_bottom_left = 0
			gsb.corner_radius_bottom_right = 0
			gb.add_theme_stylebox_override(st_name, gsb)
		gb.add_theme_color_override("font_color", Color.WHITE if on else Color(0.7, 0.7, 0.72))
	_sp_l.text = "Skill point   %s" % Economy.fmt(SkillBook.sp(c))
	_total_l.text = "Mastery level total   %d / %d" % [SkillBook.total_mastery(c), SkillBook.mastery_cap_total(c)]
	for m in _tabs:
		var b: Button = _tabs[m]
		b.visible = group_of(m) == group
		var md := SkillData.mastery(m)
		var ok := SkillBook.mastery_compatible(c, m) == ""
		var ml := SkillBook.mastery_level(c, m)
		b.text = "%s  %d" % [md.name, ml] if ok else "%s  ✕" % md.name
		for s in ["normal", "hover", "pressed"]:
			var sb := StyleBoxFlat.new()
			var on: bool = m == tab
			sb.bg_color = md.dark.lerp(md.color, 0.55 if on else (0.25 if s == "hover" else 0.12))
			sb.border_color = md.color.lightened(0.4) if on else Color("5e4a2a")
			sb.set_border_width_all(2 if on else 1)
			sb.border_width_bottom = 0 if on else 1
			sb.set_corner_radius_all(3)
			b.add_theme_stylebox_override(s, sb)
		b.add_theme_color_override("font_color", Color.WHITE if ok else Color(0.65, 0.55, 0.5))
		b.tooltip_text = SkillBook.mastery_compatible(c, m) if not ok else md.desc
	# mastery header
	var md := SkillData.mastery(tab)
	_m_icon.texture = SkillData.icon(md.icon)
	_m_name.text = "%s Mastery" % md.name
	_m_name.add_theme_color_override("font_color", md.color.lightened(0.35))
	_m_desc.text = md.desc
	var ml := SkillBook.mastery_level(c, tab)
	_m_level.text = "Lv %d / %d" % [ml, SkillData.CHAPTER_CAP]
	_m_bar.value = ml
	var fill := StyleBoxFlat.new()
	fill.bg_color = md.color
	_m_bar.add_theme_stylebox_override("fill", fill)
	var why := SkillBook.can_raise_mastery(c, tab)
	_m_raise.disabled = why != ""
	_m_raise.text = "Raise  (%d SP)" % SkillData.mastery_cost(ml) if ml < SkillData.CHAPTER_CAP else "Maxed"
	_m_raise.tooltip_text = why if why != "" else "Raise %s to level %d. Skill damage +1%% per mastery level." % [md.name, ml + 1]
	_m_note.text = why if why != "" else "Skill damage +%d%%" % ml
	_m_note.add_theme_color_override("font_color", UI.RED if why != "" and not why.begins_with("Not enough") else UI.MUTED)
	for id in _nodes:
		_nodes[id].update()
	_tree.queue_redraw()
	# detail bar
	if selected != "":
		var s := SkillData.skill(selected)
		var lv := SkillBook.skill_level(c, selected)
		_d_icon.texture = SkillData.icon(selected)
		_d_name.text = "%s   ·   %s" % [s.name, ("Lv %d / %d" % [lv, SkillData.MAX_SKILL_LEVEL]) if lv > 0 else "not learned"]
		var lw := SkillBook.can_learn(c, selected)
		var st := SkillBook.state(c, selected)
		_d_text.text = s.desc + "\n" + ({"maxed": "Maximum level reached.", "incompatible": lw}.get(st, ("Next level costs %d SP." % SkillData.sp_cost(selected, lv + 1)) if lw == "" else lw))
		_d_text.add_theme_color_override("font_color", UI.RED if st == "incompatible" or (lw != "" and st != "maxed") else UI.TEXT)
		_learn_btn.visible = lv == 0
		_upgrade_btn.visible = lv > 0
		_learn_btn.disabled = lw != ""
		_upgrade_btn.disabled = lw != ""
		_learn_btn.tooltip_text = lw
		_upgrade_btn.tooltip_text = lw
	if tooltip.visible and tooltip.shown_for() != "":
		tooltip.show_skill(player, tooltip.shown_for())


# ------------------------------------------------------------------ build chooser
func open_chooser() -> void:
	if _chooser:
		_chooser.queue_free()
	var v := UI.vbox(10)
	v.add_child(UI.label("Choose your Build", 22, UI.GOLD, true))
	var intro := UI.wrap("Changing the build resets every mastery and skill; all skill points you spent are refunded.", 13, UI.MUTED)
	intro.custom_minimum_size.x = 780
	v.add_child(intro)
	var h := UI.hbox(10)
	for b in SkillData.BUILD_ORDER:
		var d := SkillData.build(b)
		var card := UI.vbox(6)
		card.custom_minimum_size.x = 250
		var top := UI.hbox(8)
		var ic := TextureRect.new()
		ic.texture = SkillData.icon(d.icon)
		ic.custom_minimum_size = Vector2(52, 52)
		ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		top.add_child(ic)
		var nl := UI.label(d.name, 18, d.color.lightened(0.35), true)
		nl.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		top.add_child(nl)
		card.add_child(top)
		var dl := UI.wrap(d.desc, 13, UI.TEXT)
		dl.custom_minimum_size.x = 240
		card.add_child(dl)
		var ms: Array = []
		for m in d.masteries:
			ms.append(SkillData.mastery(m).name)
		var ml := UI.wrap("Masteries: " + ", ".join(ms), 12, UI.PAPER)
		ml.custom_minimum_size.x = 240
		card.add_child(ml)
		for line in d.identity:
			card.add_child(UI.label("•  " + line, 12, UI.MUTED))
		var why := SkillBook.build_allowed(player.c, b)
		var cur: bool = SkillBook.build_id(player.c) == b
		var btn := UI.button("Current build" if cur else "Select", func(): _ask_build(b), 200)
		btn.disabled = cur or why != ""
		card.add_child(btn)
		if why != "":
			card.add_child(UI.label(why, 12, UI.RED))
		var pc := UI.panel(card, 0.95)
		h.add_child(pc)
	v.add_child(h)
	v.add_child(UI.button("Close", func(): _chooser.visible = false, 120))
	_chooser = UI.panel(v, 0.98)
	_chooser.top_level = true
	_chooser.z_index = 50
	add_child(_chooser)
	_chooser.reset_size()
	var vp := get_viewport_rect().size
	var cp := global_position + ((size - _chooser.size) / 2.0).floor()
	_chooser.global_position = Vector2(clampf(cp.x, 4, maxf(4, vp.x - _chooser.size.x - 4)), clampf(cp.y, 4, maxf(4, vp.y - _chooser.size.y - 4)))


func _ask_build(b: String) -> void:
	if _confirm:
		_confirm.queue_free()
	var v := UI.vbox(10)
	v.add_child(UI.label(UI.t("Change build to %s?") % SkillData.build(b).name, 18, UI.GOLD, true))
	var warn := UI.wrap("All masteries and skills will be reset and the spent skill points refunded.", 14, UI.TEXT)
	warn.custom_minimum_size.x = 380
	v.add_child(warn)
	var h := UI.hbox(10)
	h.add_child(UI.button("Confirm", func():
		_confirm.visible = false
		if _chooser:
			_chooser.visible = false
		var r: Dictionary = player.act("build", [b])
		if r.ok:
			set_tab(SkillData.build(b).primary), 120))
	h.add_child(UI.button("Cancel", func(): _confirm.visible = false, 120))
	v.add_child(h)
	_confirm = UI.panel(v, 0.98)
	_confirm.top_level = true
	_confirm.z_index = 60
	add_child(_confirm)
	_confirm.reset_size()
	_confirm.global_position = global_position + ((size - _confirm.size) / 2.0).floor()


# ------------------------------------------------------------------ move / resize
func _title_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = e.pressed
		move_to_front()
	elif e is InputEventMouseMotion and _drag:
		var vp := get_viewport_rect().size
		position = (position + e.relative).clamp(Vector2(-size.x + 80, 0), vp - Vector2(80, 40))


func _grip_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_resize = e.pressed
	elif e is InputEventMouseMotion and _resize:
		var vp := get_viewport_rect().size
		size = (size + e.relative).clamp(MIN_SIZE, vp - position)
