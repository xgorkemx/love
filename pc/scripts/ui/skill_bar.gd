class_name SkillBar
extends Control
## Bottom action bar spanning the screen width (layout after the user's
## reference): left a level / gold / EXP block, centre twelve hotkey slots
## (1-0, Q, E) with procedural icons and a radial cooldown sweep, right a
## MENU block with round buttons, and underneath a thin full-width EXP bar
## with the percentage. Every slot calls the real player action.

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
var _gold_l: Label
var _pct_l: Label
var _slots: Array = []           # of _Slot
var _exp_shown := 0.0
var _exp_target := 0.0


class _Slot extends Control:
	var action := {}
	var bar: SkillBar
	var cd: ColorRect
	var count_l: Label

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed and (e.button_index == MOUSE_BUTTON_LEFT or e.button_index == MOUSE_BUTTON_RIGHT):
			bar.activate(get_index_in_bar())
			accept_event()

	func get_index_in_bar() -> int:
		return bar._slots.find(self)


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
	var g1 := _txt("Gold", 13, UI.MUTED)
	g1.position = Vector2(20, 12)
	box.add_child(g1)
	_gold_l = _txt("0", 13, UI.PAPER)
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


func _actions() -> Array:
	var a: Array = []
	for i in 4:
		a.append({"type": "skill", "i": i} if i < player.skills.size() else {})
	a.append({"type": "attack"})
	for i in 5:
		a.append({})
	a.append({"type": "item", "key": "hpPotion"})
	a.append({"type": "item", "key": "mpPotion"})
	return a


func _build_slots() -> void:
	var acts := _actions()
	for i in KEYS.size():
		var s := _Slot.new()
		s.bar = self
		s.action = acts[i]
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
		var t: String = s.action.get("type", "")
		var tip := ""
		if t == "skill":
			var sk: Dictionary = player.skills[s.action.i]
			var ic := SkillIcon.new()
			ic.set_skill(sk.key, sk.type)
			_fit(ic)
			s.add_child(ic)
			tip = "%s  [%s]\nRequires level %d\n%s\nMP %d • cooldown %d s" % [sk.name, KEYS[i], sk.level, sk.desc, sk.mp, sk.cooldown]
		elif t == "attack":
			var ic := SkillIcon.new()
			ic.set_skill("attack", "attack")
			_fit(ic)
			s.add_child(ic)
			tip = "Attack  [5 / F]\nAttack the selected target (or the nearest one)."
		elif t == "item":
			var ic := ItemIcon.new()
			ic.set_item(s.action.key, 0)
			_fit(ic)
			s.add_child(ic)
			tip = "%s  [%s]" % [Items.item(s.action.key).get("name", s.action.key), KEYS[i]]
			s.count_l = _txt("", 12, UI.PAPER)
			s.count_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			s.count_l.position = Vector2(2, SLOT - 18)
			s.count_l.size = Vector2(SLOT - 5, 16)
		else:
			tip = "Empty slot [%s]" % KEYS[i]
		s.tooltip_text = tip
		# cooldown sweep / lock overlay
		s.cd = ColorRect.new()
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/ui/cooldown.gdshader")
		s.cd.material = m
		_fit(s.cd)
		s.add_child(s.cd)
		if s.count_l:
			s.add_child(s.count_l)
		var kl := _txt(KEYS[i], 11, Color(1, 0.95, 0.8))
		kl.position = Vector2(4, 1)
		s.add_child(kl)
		add_child(s)
		_slots.append(s)


func _fit(c: Control) -> void:
	c.position = Vector2(3, 3)
	c.size = Vector2(SLOT - 6, SLOT - 6)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE


func _build_menu() -> void:
	var box := Control.new()
	box.name = "Menu"
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.size = Vector2(244, BAR_H)
	add_child(box)
	var tab := _txt("MENU", 12, UI.GOLD, true)
	tab.position = Vector2(97, 2)
	box.add_child(tab)
	var defs := [["Inv", "Inventory (I)", "toggle_inventory"], ["Map", "World map (M)", "toggle_world_map"], ["Mall", "Item Mall (F10)", "toggle_item_mall"], ["Sys", "System menu (Esc)", "toggle_menu"]]
	for i in defs.size():
		var b := Button.new()
		b.text = defs[i][0]
		b.tooltip_text = defs[i][1]
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", 11)
		for st in ["normal", "hover", "pressed"]:
			var sb := StyleBoxFlat.new()
			sb.bg_color = {"normal": Color(0.16, 0.14, 0.12), "hover": Color(0.3, 0.24, 0.15), "pressed": Color(0.45, 0.33, 0.15)}[st]
			sb.border_color = Color(0.78, 0.6, 0.3)
			sb.set_border_width_all(2)
			sb.set_corner_radius_all(20)
			b.add_theme_stylebox_override(st, sb)
		b.position = Vector2(16 + i * 54, 18)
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
	get_node("Menu").position = Vector2(w - 248, 0)
	var total := KEYS.size() * SLOT + (KEYS.size() - 1) * GAP + 12.0
	var x0 := roundf((w - total) / 2.0)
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
	var a: Dictionary = _slots[i].action
	match a.get("type", ""):
		"skill": player.use_skill(a.i)
		"attack": player.start_attack()
		"item": player.use_potion(a.key)
	if a.size() > 0:
		var s: Control = _slots[i]
		s.pivot_offset = s.size / 2.0
		s.scale = Vector2(0.9, 0.9)
		create_tween().tween_property(s, "scale", Vector2.ONE, 0.15)


func refresh() -> void:
	var st := player.stats
	var ex := int(player.c.exp)
	var nx := maxi(1, int(st.expNext))
	var pct := 100.0 * ex / nx
	_lv_l.text = "Lv. %d" % st.level
	_gold_l.text = Economy.fmt(Economy.balance(player.c))
	_pct_l.text = "EXP %.1f%%" % pct
	_exp_l.text = "%.2f%%   (%d / %d)" % [pct, ex, nx]
	_exp_bar.tooltip_text = "Experience %d / %d" % [ex, nx]
	var f := clampf(float(ex) / nx, 0.0, 1.0)
	if f < _exp_target:          # level-up wrapped the bar
		_exp_shown = 0.0
	_exp_target = f
	for s in _slots:
		if s.count_l:
			s.count_l.text = "%d" % player.count_item(s.action.key)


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
		var a: Dictionary = s.action
		var rem := 0.0
		var locked := 0.0
		match a.get("type", ""):
			"skill":
				var sk: Dictionary = player.skills[a.i]
				var left: float = player.cooldowns.get(sk.key, 0.0)
				rem = clampf(left / maxf(0.1, float(sk.cooldown)), 0.0, 1.0)
				var why := player.skill_ready(a.i)
				locked = 1.0 if why != "" and why != "Not ready" else 0.0
			"item":
				locked = 1.0 if player.count_item(a.key) <= 0 else 0.0
		m.set_shader_parameter("remaining", rem)
		m.set_shader_parameter("locked", locked)
