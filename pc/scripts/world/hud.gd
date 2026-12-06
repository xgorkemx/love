class_name Hud
extends CanvasLayer
## In-game interface: character frame (HP/MP), EXP bar, target frame, skill bar
## with cooldowns, combat log, floating damage numbers, minimap and a small
## menu (inventory / back to character select / quit).

var player: Player
var world: Node3D
var _hp: ProgressBar
var _mp: ProgressBar
var _hp_t: Label
var _mp_t: Label
var _exp: ProgressBar
var _exp_t: Label
var _name: Label
var _tframe: PanelContainer
var _t_name: Label
var _t_hp: ProgressBar
var _skill_btns: Array[Button] = []
var _skill_cd: Array[Label] = []
var _log: VBoxContainer
var _float_root: Control
var _floats: Array = []
var _minimap: Control
var _clock: Label
var _area: Label
var _menu: PanelContainer
var _inv: PanelContainer
var _inv_grid: GridContainer
var _gold: Label
var _buffs: Label
var root: Control


func setup(p: Player, w: Node3D) -> void:
	player = p
	world = w
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UI.theme()
	add_child(root)
	_float_root = Control.new()
	_float_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_float_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_float_root)
	_build_char_frame()
	_build_target_frame()
	_build_skillbar()
	_build_log()
	_build_minimap()
	_build_menu()
	_build_inventory()
	p.changed.connect(_refresh)
	p.message.connect(log_msg)
	p.floating.connect(_spawn_float)
	p.target_changed.connect(_on_target)
	_refresh()
	_on_target(null)
	log_msg("Welcome to %s, %s." % [Game.server.get("name", "the realm"), p.c.name], UI.GOLD)
	log_msg("Single-player preview: the world runs on this PC; there is no game server yet.", UI.MUTED)
	log_msg("Left-click: move / target • double-click or F: attack • 1-4 skills • Tab: next target • Q/E potions • right-drag: camera • I: bag", UI.MUTED)


func _bar(col: Color, w: float, h: float) -> ProgressBar:
	var b := ProgressBar.new()
	b.custom_minimum_size = Vector2(w, h)
	b.show_percentage = false
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.05, 0.04, 0.03, 0.85)
	bg.border_color = UI.GOLD_DIM
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(2)
	var fg := StyleBoxFlat.new()
	fg.bg_color = col
	fg.set_corner_radius_all(2)
	b.add_theme_stylebox_override("background", bg)
	b.add_theme_stylebox_override("fill", fg)
	return b


func _over(bar: ProgressBar) -> Label:
	var l := UI.label("", 12, UI.PAPER)
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	bar.add_child(l)
	return l


func _build_char_frame() -> void:
	var v := UI.vbox(4)
	_name = UI.label("", 17, UI.GOLD, true)
	v.add_child(_name)
	_hp = _bar(Color("b43a2c"), 260, 18)
	_hp_t = _over(_hp)
	v.add_child(_hp)
	_mp = _bar(Color("2f5f9e"), 260, 14)
	_mp_t = _over(_mp)
	v.add_child(_mp)
	_buffs = UI.label("", 12, UI.BLUE)
	v.add_child(_buffs)
	var p := UI.panel(v, 0.75)
	p.position = Vector2(16, 14)
	root.add_child(p)


func _build_target_frame() -> void:
	var v := UI.vbox(4)
	_t_name = UI.label("", 16, UI.PAPER, true)
	_t_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_t_name)
	_t_hp = _bar(Color("a8322a"), 300, 14)
	v.add_child(_t_hp)
	_tframe = UI.panel(v, 0.75)
	_tframe.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_tframe.position = Vector2(-170, 14)
	root.add_child(_tframe)


func _build_skillbar() -> void:
	var v := UI.vbox(6)
	var h := UI.hbox(6)
	for i in 4:
		var s: Dictionary = player.skills[i] if i < player.skills.size() else {}
		var b := Button.new()
		b.custom_minimum_size = Vector2(64, 64)
		b.focus_mode = Control.FOCUS_NONE
		b.text = "%d\n%s" % [i + 1, _abbr(s.get("name", ""))]
		b.add_theme_font_size_override("font_size", 12)
		b.tooltip_text = "%s (Lv %d)\n%s\nMP %d • cooldown %d s" % [s.name, s.level, s.desc, s.mp, s.cooldown] if s else ""
		b.pressed.connect(player.use_skill.bind(i))
		var cd := UI.label("", 20, UI.PAPER, true)
		cd.set_anchors_preset(Control.PRESET_FULL_RECT)
		cd.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		cd.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		cd.add_theme_constant_override("outline_size", 5)
		cd.add_theme_color_override("font_outline_color", Color.BLACK)
		cd.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.add_child(cd)
		h.add_child(b)
		_skill_btns.append(b)
		_skill_cd.append(cd)
	for k in [["Q", "hpPotion"], ["E", "mpPotion"]]:
		var b := Button.new()
		b.custom_minimum_size = Vector2(64, 64)
		b.focus_mode = Control.FOCUS_NONE
		b.add_theme_font_size_override("font_size", 12)
		b.pressed.connect(player.use_potion.bind(k[1]))
		b.set_meta("item", k[1])
		b.set_meta("key", k[0])
		h.add_child(b)
		_skill_btns.append(b)
	v.add_child(h)
	_exp = _bar(Color("c9a24a"), 6 * 64 + 5 * 6, 10)
	_exp_t = _over(_exp)
	_exp_t.add_theme_font_size_override("font_size", 10)
	v.add_child(_exp)
	var p := UI.panel(v, 0.7)
	p.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BEGIN
	p.position.y -= 14
	root.add_child(p)


static func _abbr(n: String) -> String:
	var parts := n.split(" ")
	return n if parts.size() == 1 else "\n".join(parts.slice(0, 2))


func _build_log() -> void:
	_log = UI.vbox(2)
	_log.custom_minimum_size = Vector2(440, 0)
	var p := UI.panel(_log, 0.5)
	p.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	p.grow_vertical = Control.GROW_DIRECTION_BEGIN
	p.position += Vector2(16, -16)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(p)


func log_msg(text: String, col := UI.TEXT) -> void:
	var l := UI.wrap(text, 13, col)
	l.custom_minimum_size.x = 430
	_log.add_child(l)
	while _log.get_child_count() > 8:
		var o := _log.get_child(0)
		_log.remove_child(o)
		o.queue_free()


func _build_minimap() -> void:
	var v := UI.vbox(4)
	_area = UI.label("", 14, UI.GOLD, true)
	_area.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_area)
	_minimap = Control.new()
	_minimap.custom_minimum_size = Vector2(200, 200)
	_minimap.clip_contents = true
	_minimap.draw.connect(_draw_minimap)
	v.add_child(_minimap)
	_clock = UI.label("", 12, UI.MUTED)
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_clock)
	var p := UI.panel(v, 0.75)
	p.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.position += Vector2(-16, 14)
	root.add_child(p)


func _draw_minimap() -> void:
	var sz := _minimap.size
	var scale := 0.55               # px per metre (≈ 360 m across)
	var me := player.global_position
	var ctr := sz / 2.0
	_minimap.draw_rect(Rect2(Vector2.ZERO, sz), Color(0.16, 0.18, 0.12))
	var mm: Texture2D = world.minimap_tex
	if mm:
		# the map image covers the whole terrain (Terrain.SIZE), north up
		var px := scale * Terrain.SIZE
		var origin := ctr - Vector2(me.x + Terrain.HALF, me.z + Terrain.HALF) * scale
		_minimap.draw_texture_rect(mm, Rect2(origin, Vector2(px, px)), false)
	for m: Monster in get_tree().get_nodes_in_group("monsters"):
		if m.is_dead():
			continue
		var d := Vector2(m.global_position.x - me.x, m.global_position.z - me.z) * scale
		if d.length() < sz.x * 0.5:
			var col := Color(1.0, 0.3, 0.25) if m.def.get("aggressive", false) else Color(1.0, 0.85, 0.3)
			_minimap.draw_circle(ctr + d, 2.5 if m != player.target else 4.0, col)
	for n in world.npcs:
		var d := Vector2(n.global_position.x - me.x, n.global_position.z - me.z) * scale
		if d.length() < sz.x * 0.5:
			_minimap.draw_circle(ctr + d, 2.5, Color(0.4, 0.9, 1.0))
	# player arrow
	var f := Vector2(sin(player.rotation.y), cos(player.rotation.y))
	var r := Vector2(f.y, -f.x)
	_minimap.draw_colored_polygon(PackedVector2Array([ctr + f * 8, ctr - f * 5 + r * 5, ctr - f * 3, ctr - f * 5 - r * 5]), Color.WHITE)
	_minimap.draw_rect(Rect2(Vector2.ZERO, sz), UI.GOLD_DIM, false, 1.0)


func _build_menu() -> void:
	var v := UI.vbox(8)
	v.add_child(UI.label("Menu", 20, UI.GOLD, true))
	v.add_child(UI.button("Resume", func(): _menu.visible = false, 220))
	v.add_child(UI.button("Character Select", func(): world.leave_to_menu(), 220))
	v.add_child(UI.button("Quit Game", func(): world.quit_game(), 220))
	_menu = UI.panel(v, 0.92)
	_menu.set_anchors_preset(Control.PRESET_CENTER)
	_menu.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_menu.grow_vertical = Control.GROW_DIRECTION_BOTH
	_menu.visible = false
	root.add_child(_menu)


func _build_inventory() -> void:
	var v := UI.vbox(8)
	v.add_child(UI.label("Bag", 20, UI.GOLD, true))
	_inv_grid = GridContainer.new()
	_inv_grid.columns = 6
	_inv_grid.add_theme_constant_override("h_separation", 4)
	_inv_grid.add_theme_constant_override("v_separation", 4)
	v.add_child(_inv_grid)
	_gold = UI.label("", 15, UI.GOLD)
	v.add_child(_gold)
	_inv = UI.panel(v, 0.9)
	_inv.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	_inv.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_inv.grow_vertical = Control.GROW_DIRECTION_BOTH
	_inv.position.x -= 20
	_inv.visible = false
	root.add_child(_inv)


func _refresh_inventory() -> void:
	for ch in _inv_grid.get_children():
		ch.queue_free()
	var inv: Array = player.c.get("inv", [])
	for i in int(Game.data.items.INV_SIZE):
		var cell := PanelContainer.new()
		cell.custom_minimum_size = Vector2(54, 54)
		cell.add_theme_stylebox_override("panel", UI.button_box(Color(0.08, 0.06, 0.05, 0.9), UI.GOLD_DIM))
		if i < inv.size():
			var it: Dictionary = Game.data.items.ITEMS.get(inv[i].key, {})
			var l := UI.label("%s\n×%d" % [_short(it.get("name", inv[i].key)), int(inv[i].n)], 10, _rarity(it))
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			cell.tooltip_text = "%s\n%s" % [it.get("name", ""), it.get("desc", "")]
			cell.add_child(l)
		_inv_grid.add_child(cell)
	_gold.text = "Gold: %d" % int(player.c.get("gold", 0))


static func _short(n: String) -> String:
	return n if n.length() <= 9 else n.split(" ")[-1].left(9)


static func _rarity(it: Dictionary) -> Color:
	match it.get("rarity", ""):
		"rare": return UI.BLUE
		"epic": return Color("b07ad8")
		"uncommon": return UI.GREEN
	return UI.TEXT


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_ESCAPE and not player.target:
			_menu.visible = not _menu.visible
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_I or e.keycode == KEY_B:
			_inv.visible = not _inv.visible
			if _inv.visible:
				_refresh_inventory()


func _on_target(t: Node3D) -> void:
	_tframe.visible = t != null


func _refresh() -> void:
	var s := player.stats
	_name.text = "%s  ·  Lv %d %s" % [player.c.name, s.level, Game.ARCHETYPES[player.c.archetype].name]
	_hp.max_value = s.maxHP
	_hp.value = player.hp
	_hp_t.text = "%d / %d" % [player.hp, s.maxHP]
	_mp.max_value = s.maxMP
	_mp.value = player.mp
	_mp_t.text = "%d / %d" % [player.mp, s.maxMP]
	_exp.max_value = maxi(1, s.expNext)
	_exp.value = int(player.c.exp)
	_exp_t.text = "EXP %d / %d  (%.1f%%)" % [int(player.c.exp), s.expNext, 100.0 * int(player.c.exp) / maxf(1.0, s.expNext)]
	var bl := []
	for k in player.buffs:
		bl.append("%s +%d%% (%ds)" % [k.to_upper(), roundi(player.buffs[k].value * 100), ceili(player.buffs[k].left)])
	_buffs.text = "  ".join(bl)
	for b in _skill_btns:
		if b.has_meta("item"):
			var n := player.count_item(b.get_meta("item"))
			b.text = "%s\n%s\n×%d" % [b.get_meta("key"), "HP" if b.get_meta("item") == "hpPotion" else "MP", n]
	if _inv.visible:
		_refresh_inventory()


func _process(dt: float) -> void:
	# skill cooldowns / availability
	for i in _skill_cd.size():
		if i >= player.skills.size():
			continue
		var s: Dictionary = player.skills[i]
		var left: float = player.cooldowns.get(s.key, 0.0)
		_skill_cd[i].text = str(ceili(left)) if left > 0.0 else ""
		_skill_btns[i].modulate = Color(1, 1, 1) if player.skill_ready(i) == "" else Color(0.55, 0.55, 0.55)
	if player.buffs.size() > 0:
		_refresh()
	# target frame
	var t := player.target
	if t:
		_t_name.text = "%s  ·  Lv %d%s" % [t.def.name, t.level, "  ·  Aggressive" if t.def.get("aggressive", false) else ""]
		_t_name.modulate = t._name_color()
		_t_hp.max_value = t.stats.maxHp
		_t_hp.value = t.hp
	# floating numbers
	var cam := get_viewport().get_camera_3d()
	for f in _floats.duplicate():
		f.t += dt
		if f.t > 1.1 or not cam:
			f.label.queue_free()
			_floats.erase(f)
			continue
		var wp: Vector3 = f.pos + Vector3(0, f.t * 1.2, 0)
		if cam.is_position_behind(wp):
			f.label.visible = false
			continue
		f.label.visible = true
		f.label.position = cam.unproject_position(wp) - f.label.size / 2.0
		f.label.modulate.a = 1.0 - maxf(0.0, f.t - 0.6) / 0.5
	_minimap.queue_redraw()
	_area.text = world.area_name(player.global_position)
	_clock.text = world.clock_text()


func _spawn_float(pos: Vector3, text: String, col: Color) -> void:
	var l := UI.label(text, 22 if text.ends_with("!") else 18, col, true)
	l.add_theme_constant_override("outline_size", 6)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_float_root.add_child(l)
	_floats.append({"label": l, "pos": pos + Vector3(randf_range(-0.3, 0.3), 0, randf_range(-0.3, 0.3)), "t": 0.0})
