class_name SkillBar
extends Control
## Bottom action bar spanning the screen width (layout after the user's
## reference): left a level / gold / EXP block, centre twelve hotkey slots
## (1-0, Q, E) on five pages (F1-F5, ▲▼ or the ` key), right a MENU block with round
## buttons, and underneath a thin full-width EXP bar with the percentage.
## Slots hold skills, the basic attack or potions, configured by drag and
## drop (from the Skill Window, the bag, or another slot; dragging a slot off
## the bar empties it) and saved with the character (SkillBook hotbar). Each
## shows its cooldown sweep and seconds, its MP cost, and greys out when the
## skill cannot be used. Every slot calls the real player action.

const BAR_H := 66.0
const EXP_H := 13.0
const SLOT := 46.0
const GAP := 4.0
const KEYS := ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "Q", "E"]

var player: Player
var hud: Node
var _plate: ColorRect
var _exp_bar: ColorRect
var _exp_l: Label
var _lv_l: Label
var _gold_l: Label             # the skill point readout
var _pct_l: Label
var _slots: Array = []           # of _Slot
var _page_l: Label
var _exp_shown := 0.0
var _exp_target := 0.0


class _Slot extends Control:
	var bar: SkillBar
	var idx := 0
	var holder: Control
	var cd: ColorRect
	var count_l: Label
	var mp_l: Label
	var cd_l: Label
	var _dragging := false

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and (e.button_index == MOUSE_BUTTON_LEFT or e.button_index == MOUSE_BUTTON_RIGHT) and not e.double_click:
			bar.activate(idx)
			accept_event()

	func _get_drag_data(_p: Vector2) -> Variant:
		var e = bar.entry(idx)
		if e == null:
			return null
		var prev := TextureRect.new()
		prev.texture = SkillData.icon(e.id if e.t == "skill" else "basic_attack") if e.t != "item" else null
		if e.t == "item":
			var ii := ItemIcon.new()
			ii.set_item(e.key, 0)
			ii.size = Vector2(40, 40)
			ii.position = -ii.size / 2
			var hold := Control.new()
			hold.add_child(ii)
			set_drag_preview(hold)
		else:
			prev.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			prev.size = Vector2(40, 40)
			prev.position = -prev.size / 2
			var hold := Control.new()
			hold.add_child(prev)
			set_drag_preview(hold)
		_dragging = true
		bar.hide_tip()
		return {"hotbar": idx, "page": bar.page()}

	func _can_drop_data(_p: Vector2, d: Variant) -> bool:
		if not d is Dictionary:
			return false
		if d.has("skill") or d.has("hotbar"):
			return true
		if d.has("from") and d.from is InventoryWindow.Slot and d.from.kind == "bag":
			var e = d.from.entry()
			return e != null and Items.item(e.key).get("kind", "") == "consumable"
		return false

	func _drop_data(_p: Vector2, d: Variant) -> void:
		bar.drop(idx, d)

	func _notification(what: int) -> void:
		if what == NOTIFICATION_DRAG_END and _dragging:
			_dragging = false
			# dropped outside any slot: take it off the bar
			if not get_viewport().gui_is_drag_successful():
				bar.clear_slot(idx)



func setup(p: Player, h: Node) -> void:
	player = p
	hud = h
	set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	offset_top = -(BAR_H + EXP_H + 4)
	offset_bottom = 0
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_plate = ColorRect.new()
	var pm := ShaderMaterial.new()
	pm.shader = load("res://shaders/ui/metal_plate.gdshader")
	pm.set_shader_parameter("corner", 8.0)
	_plate.material = pm
	_plate.mouse_filter = Control.MOUSE_FILTER_STOP     # clicks on the bar don't walk the hero
	add_child(_plate)
	_build_info()
	_build_slots()
	_build_menu()
	_build_exp()
	resized.connect(_layout)
	_layout()


# ------------------------------------------------------------------ build
func _txt(t: String, fs: int, col: Color, title := false) -> Label:
	var l := UI.label(t, fs, col, title)
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _build_info() -> void:
	var box := Control.new()
	box.name = "Info"
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.size = Vector2(200, BAR_H)
	add_child(box)
	# recessed inner panel like the reference's left block
	var inner := ColorRect.new()
	inner.color = Color(0.03, 0.03, 0.03, 0.75)
	inner.position = Vector2(12, 10)
	inner.size = Vector2(180, BAR_H - 20)
	inner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(inner)
	# skill points (earned from every kill and level, spent in the Skill
	# window, S); gold is in the inventory (I)
	var g1 := _txt("Skill Points", 13, UI.MUTED)
	g1.position = Vector2(20, 12)
	box.add_child(g1)
	_gold_l = _txt("0", 13, Color(0.6, 0.85, 1.0))
	_gold_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_gold_l.position = Vector2(70, 12)
	_gold_l.size = Vector2(114, 18)
	box.add_child(_gold_l)
	_lv_l = _txt("Lv. 1", 15, UI.GOLD, true)
	_lv_l.position = Vector2(20, 32)
	box.add_child(_lv_l)
	_pct_l = _txt("EXP 0%", 13, Color(0.98, 0.86, 0.45))
	_pct_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_pct_l.position = Vector2(84, 33)
	_pct_l.size = Vector2(100, 18)
	box.add_child(_pct_l)


## The entry of slot `i` on the shown page (null = empty).
func entry(i: int):
	return SkillBook.slot(player.c, page(), i)


func page() -> int:
	return int(SkillBook.hotbar(player.c).page)


func set_page(p: int) -> void:
	SkillBook.hotbar(player.c).page = posmod(p, SkillBook.HOTBAR_PAGES)
	_page_l.text = "%d" % (page() + 1)
	rebuild_slots()


func _build_slots() -> void:
	for i in KEYS.size():
		var s := _Slot.new()
		s.bar = self
		s.idx = i
		s.size = Vector2(SLOT, SLOT)
		s.mouse_filter = Control.MOUSE_FILTER_STOP
		# sunk frame
		var frame := Panel.new()
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.04, 0.035, 0.03, 0.95)
		sb.border_color = Color(0.55, 0.42, 0.22)
		sb.set_border_width_all(2)
		sb.set_corner_radius_all(3)
		sb.shadow_color = Color(0, 0, 0, 0.6)
		sb.shadow_size = 2
		frame.add_theme_stylebox_override("panel", sb)
		frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
		s.add_child(frame)
		s.holder = Control.new()
		_fit(s.holder)
		s.add_child(s.holder)
		# cooldown sweep / lock overlay
		s.cd = ColorRect.new()
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/ui/cooldown.gdshader")
		s.cd.material = m
		_fit(s.cd)
		s.add_child(s.cd)
		s.count_l = _txt("", 12, UI.PAPER)
		s.count_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		s.count_l.position = Vector2(2, SLOT - 18)
		s.count_l.size = Vector2(SLOT - 5, 16)
		s.add_child(s.count_l)
		s.mp_l = _txt("", 10, Color(0.55, 0.75, 1.0))
		s.mp_l.position = Vector2(4, SLOT - 16)
		s.mp_l.size = Vector2(SLOT - 6, 14)
		s.add_child(s.mp_l)
		s.cd_l = _txt("", 16, Color(1, 1, 1), true)
		s.cd_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		s.cd_l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		s.cd_l.position = Vector2.ZERO
		s.cd_l.size = Vector2(SLOT, SLOT)
		s.add_child(s.cd_l)
		var kl := _txt(KEYS[i], 11, Color(1, 0.95, 0.8))
		kl.position = Vector2(4, 1)
		s.add_child(kl)
		s.mouse_entered.connect(func():
			var e = entry(s.idx)
			if e is Dictionary and e.t == "skill" and hud.skill_tip:
				hud.skill_tip.show_skill(player, e.id))
		s.mouse_exited.connect(hide_tip)
		add_child(s)
		_slots.append(s)
	# page switch: up / page number / down
	var pg := Control.new()
	pg.name = "Pages"
	pg.size = Vector2(26, BAR_H)
	pg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(pg)
	for k in 2:
		var b := Button.new()
		b.text = "▲" if k == 0 else "▼"
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", UI.MIN_TEXT)
		for st_name in ["normal", "hover", "pressed"]:
			var sb := StyleBoxFlat.new()
			sb.bg_color = Color(0.16, 0.12, 0.08) if st_name == "normal" else Color(0.3, 0.22, 0.12)
			sb.border_color = Color("8a6a34")
			sb.set_border_width_all(1)
			sb.set_corner_radius_all(3)
			sb.set_content_margin_all(0)
			b.add_theme_stylebox_override(st_name, sb)
		b.clip_text = true
		b.custom_minimum_size = Vector2(24, 18)
		b.position = Vector2(1, 4 + k * 40)
		b.size = Vector2(24, 18)
		b.tooltip_text = "Skill bar page (F1-F5, or ` for the next)"
		b.pressed.connect(func(): set_page(page() + (1 if k == 0 else -1)))
		pg.add_child(b)
	_page_l = _txt("1", 14, UI.GOLD, true)
	_page_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_page_l.position = Vector2(0, 23)
	_page_l.size = Vector2(24, 18)
	pg.add_child(_page_l)
	_page_l.text = "%d" % (page() + 1)
	rebuild_slots()


## Show the shown page's entries in the slots.
func rebuild_slots() -> void:
	for s in _slots:
		for ch in s.holder.get_children():
			ch.queue_free()
		var e = entry(s.idx)
		s.tooltip_text = ""
		s.count_l.text = ""
		s.mp_l.text = ""
		if e == null:
			s.tooltip_text = "Empty slot [%s] — drag a skill here from the Skill Window (S)" % KEYS[s.idx]
			continue
		match String(e.t):
			"skill":
				var ic := TextureRect.new()
				ic.texture = SkillData.icon(e.id)
				ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				ic.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
				ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
				s.holder.add_child(ic)
				s.mp_l.text = "%d" % SkillCombat.mp_of(e.id, maxi(1, SkillBook.skill_level(player.c, e.id)))
			"attack":
				var ic := TextureRect.new()
				ic.texture = SkillData.icon("basic_attack")
				ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				ic.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
				ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
				s.holder.add_child(ic)
				s.tooltip_text = "Attack  [%s / F]\nAttack the selected target (or the nearest one)." % KEYS[s.idx]
			"item":
				var ic := ItemIcon.new()
				ic.set_item(e.key, 0)
				ic.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
				ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
				s.holder.add_child(ic)
				s.tooltip_text = "%s  [%s]" % [Items.item(e.key).get("name", e.key), KEYS[s.idx]]
	refresh()


func _fit(c: Control) -> void:
	c.position = Vector2(3, 3)
	c.size = Vector2(SLOT - 6, SLOT - 6)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE


func _build_menu() -> void:
	var box := Control.new()
	box.name = "Menu"
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.size = Vector2(296, BAR_H)
	add_child(box)
	var tab := _txt("MENU", 12, UI.GOLD, true)
	tab.position = Vector2(126, 2)
	box.add_child(tab)
	var defs := [["Char", "Character (C)", "toggle_character"], ["Skill", "Skills (S)", "toggle_skills"], ["Inv", "Inventory (I)", "toggle_inventory"], ["Map", "World map (M)", "toggle_world_map"], ["Mall", "Item Mall (F10)", "toggle_item_mall"], ["Sys", "System menu (Esc)", "toggle_menu"]]
	for i in defs.size():
		var b := Button.new()
		b.text = defs[i][0]
		b.tooltip_text = defs[i][1]
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", UI.MIN_TEXT)
		for st in ["normal", "hover", "pressed"]:
			var sb := StyleBoxFlat.new()
			sb.bg_color = {"normal": Color(0.16, 0.14, 0.12), "hover": Color(0.3, 0.24, 0.15), "pressed": Color(0.45, 0.33, 0.15)}[st]
			sb.border_color = Color(0.78, 0.6, 0.3)
			sb.set_border_width_all(2)
			sb.set_corner_radius_all(20)
			b.add_theme_stylebox_override(st, sb)
		b.position = Vector2(10 + i * 47, 18)
		b.size = Vector2(42, 42)
		var method: String = defs[i][2]
		b.pressed.connect(func(): hud.call(method))
		box.add_child(b)


func _build_exp() -> void:
	_exp_bar = ColorRect.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/ui/status_bar.gdshader")
	m.set_shader_parameter("top_col", Color(0.98, 0.86, 0.4))
	m.set_shader_parameter("bottom_col", Color(0.55, 0.38, 0.08))
	m.set_shader_parameter("trail_col", Color(1.0, 1.0, 0.85))
	m.set_shader_parameter("segments", 20.0)
	_exp_bar.material = m
	_exp_bar.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_exp_bar)
	_exp_l = _txt("0%", 11, Color(1, 0.98, 0.9))
	_exp_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_exp_l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_exp_l.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_exp_bar.add_child(_exp_l)


func _layout() -> void:
	var w := size.x
	_plate.position = Vector2(0, 0)
	_plate.size = Vector2(w, BAR_H)
	(_plate.material as ShaderMaterial).set_shader_parameter("px", _plate.size)
	get_node("Info").position = Vector2(4, 0)
	get_node("Menu").position = Vector2(w - 300, 0)
	var total := KEYS.size() * SLOT + (KEYS.size() - 1) * GAP + 12.0
	var x0 := roundf((w - total) / 2.0)
	get_node("Pages").position = Vector2(x0 - 34, 0)
	for i in _slots.size():
		var extra := 12.0 if i >= 10 else 0.0           # small gap before Q / E
		_slots[i].position = Vector2(x0 + i * (SLOT + GAP) + extra, (BAR_H - SLOT) / 2.0)
	_exp_bar.position = Vector2(6, BAR_H + 2)
	_exp_bar.size = Vector2(w - 12, EXP_H)
	(_exp_bar.material as ShaderMaterial).set_shader_parameter("px", _exp_bar.size)


# ------------------------------------------------------------------ behaviour
func activate(i: int) -> void:
	if i < 0 or i >= _slots.size():
		return
	var e = entry(i)
	if e == null:
		return
	match String(e.t):
		"skill": player.use_skill(e.id)
		"attack": player.start_attack()
		"item": player.act("potion", [e.key])
	var s: Control = _slots[i]
	s.pivot_offset = s.size / 2.0
	s.scale = Vector2(0.9, 0.9)
	create_tween().tween_property(s, "scale", Vector2.ONE, 0.15)


## Something dropped on slot `i`: a skill from the Skill Window, another slot
## of the bar (the two swap), or a potion from the bag.
func drop(i: int, d: Dictionary) -> void:
	var c := player.c
	var pg := page()
	if d.has("skill"):
		# a skill already on this page moves rather than being duplicated
		for j in KEYS.size():
			var e = entry(j)
			if e is Dictionary and e.get("id", "") == d.skill:
				SkillBook.set_slot(c, pg, j, null)
		SkillBook.set_slot(c, pg, i, {"t": "skill", "id": d.skill})
	elif d.has("hotbar"):
		var from := int(d.hotbar)
		var a = SkillBook.slot(c, int(d.page), from)
		var b = SkillBook.slot(c, pg, i)
		SkillBook.hotbar(c).pages[int(d.page)][from] = b
		SkillBook.hotbar(c).pages[pg][i] = a
	elif d.has("from"):
		SkillBook.set_slot(c, pg, i, {"t": "item", "key": d.from.entry().key})
	rebuild_slots()
	player.save()


func clear_slot(i: int) -> void:
	SkillBook.set_slot(player.c, page(), i, null)
	rebuild_slots()
	player.save()


func hide_tip() -> void:
	if hud and hud.skill_tip:
		hud.skill_tip.hide_tip()


func refresh() -> void:
	if _exp_l == null:            # still being built
		return
	var st := player.stats
	var ex := int(player.c.exp)
	var nx := maxi(1, int(st.expNext))
	var pct := 100.0 * ex / nx
	_lv_l.text = "Lv. %d" % st.level
	_gold_l.text = Economy.fmt(int(player.c.get("sp", 0)))
	_pct_l.text = "EXP %.1f%%" % pct
	_exp_l.text = "%.2f%%   (%d / %d)" % [pct, ex, nx]
	_exp_bar.tooltip_text = UI.t("Experience %d / %d") % [ex, nx]
	var f := clampf(float(ex) / nx, 0.0, 1.0)
	if f < _exp_target:          # level-up wrapped the bar
		_exp_shown = 0.0
	_exp_target = f
	for s in _slots:
		var e = entry(s.idx)
		if e is Dictionary and e.t == "item":
			s.count_l.text = "%d" % player.count_item(e.key)
		elif e is Dictionary and e.t == "skill":
			s.mp_l.text = "%d" % SkillCombat.mp_of(e.id, maxi(1, SkillBook.skill_level(player.c, e.id)))


func snap() -> void:
	_exp_shown = _exp_target


static func _thousands(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return ("-" if n < 0 else "") + s + out


func _process(dt: float) -> void:
	if not player:
		return
	_exp_shown = move_toward(_exp_shown, _exp_target, dt * maxf(0.3, absf(_exp_target - _exp_shown) * 4.0))
	var em: ShaderMaterial = _exp_bar.material
	em.set_shader_parameter("value", _exp_shown)
	em.set_shader_parameter("trail", _exp_target)
	for s in _slots:
		var m: ShaderMaterial = s.cd.material
		var e = entry(s.idx)
		var rem := 0.0
		var locked := 0.0
		var cd_text := ""
		if e is Dictionary:
			match String(e.t):
				"skill":
					var lv := maxi(1, SkillBook.skill_level(player.c, e.id))
					var left: float = player.cooldowns.get(e.id, 0.0)
					rem = clampf(left / maxf(0.1, SkillCombat.cooldown_of(e.id, lv)), 0.0, 1.0)
					if left > 0.0:
						cd_text = ("%.1f" % left) if left < 10.0 else "%d" % ceili(left)
					var why := player.skill_ready(e.id)
					locked = 1.0 if why != "" and why != "Not ready" else 0.0
					s.mp_l.add_theme_color_override("font_color", Color(1.0, 0.4, 0.35) if why == "Not enough MP" else Color(0.55, 0.75, 1.0))
				"item":
					locked = 1.0 if player.count_item(e.key) <= 0 else 0.0
		m.set_shader_parameter("remaining", rem)
		m.set_shader_parameter("locked", locked)
		s.cd_l.text = cd_text
