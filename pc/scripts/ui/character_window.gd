class_name CharacterWindow
extends PanelContainer
## Character window (C): on the left the character in 3D with name, level,
## class, build and the worn equipment; on the right the STR / INT attribute
## points with (+) buttons and automatic distribution, HP / MP, and every
## derived statistic. All numbers are read from player.stats, which comes
## from CharacterStats.compute — the same values combat uses.

const EQ_LEFT := ["weapon", "head", "chest", "legs", "earring", "ring"]
const EQ_RIGHT := ["shield", "shoulders", "hands", "feet", "necklace", "ring2"]
const EQ_PX := 46
const PANEL := Color(0.06, 0.05, 0.045, 0.97)

var player: Player
var _viewport: SubViewport
var _pivot: Node3D
var _preview: Avatar
var _shown_sig := ""
var _spin := 0.0
var _drag := false
var _move_from := Vector2.INF
var _eq := {}                    # slot -> [Panel, ItemIcon]
var _name_l: Label
var _sub_l: Label
var _points_l: Label
var _attr := {}                  # "str"/"int" -> {value: Label, plus: Button, row: Control}
var _hp_bar: ProgressBar
var _mp_bar: ProgressBar
var _hp_l: Label
var _mp_l: Label
var _exp_l: Label
var _gold_l: Label
var _mode: OptionButton
var _auto_btn: Button
var _msg: Label
var _rows := {}                  # stat key -> value Label


func setup(p: Player) -> void:
	player = p
	name = "CharacterWindow"
	visible = false
	add_theme_stylebox_override("panel", _box(PANEL, UI.GOLD_DIM, 2, 4, 12))
	var root := UI.vbox(8)
	add_child(root)
	root.add_child(_title_bar())
	root.add_child(UI.divider())
	var body := UI.hbox(12)
	root.add_child(body)
	body.add_child(_left())
	body.add_child(_right())
	_msg = UI.label("", 13, UI.MUTED)
	_msg.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	root.add_child(_msg)
	player.changed.connect(func(): if visible: refresh())


# ------------------------------------------------------------------ open / close
func toggle() -> void:
	if visible:
		close()
	else:
		open()


func open() -> void:
	visible = true
	refresh()
	reset_size()
	if position == Vector2.ZERO:
		var vp := get_viewport_rect().size
		position = ((vp - size) / 2.0 - Vector2(0, 20)).floor()


func close() -> void:
	visible = false
	_drag = false


# ------------------------------------------------------------------ building
static func _box(bg: Color, border: Color, w := 1, r := 3, m := 6) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = bg
	b.border_color = border
	b.set_border_width_all(w)
	b.set_corner_radius_all(r)
	b.set_content_margin_all(m)
	return b


func _title_bar() -> Control:
	var h := HBoxContainer.new()
	var t := UI.label("Character", 22, UI.GOLD, true)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	t.mouse_filter = Control.MOUSE_FILTER_STOP
	t.tooltip_text = "Drag to move. C closes the window."
	t.gui_input.connect(_title_input)
	h.add_child(t)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(30, 30)
	x.pressed.connect(close)
	h.add_child(x)
	return h


func _title_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_move_from = e.global_position - position if e.pressed else Vector2.INF
	elif e is InputEventMouseMotion and _move_from != Vector2.INF:
		var vp := get_viewport_rect().size
		position = (e.global_position - _move_from).clamp(Vector2(-size.x + 80, 0), vp - Vector2(80, 40)).floor()


## Left: portrait in 3D, identity and the worn equipment.
func _left() -> Control:
	var well := PanelContainer.new()
	well.add_theme_stylebox_override("panel", _box(Color(0.03, 0.025, 0.02, 0.92), Color(0.32, 0.26, 0.18), 1, 3, 8))
	var v := UI.vbox(4)
	well.add_child(v)
	_name_l = UI.label("", 20, UI.GOLD, true)
	_name_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_name_l)
	_sub_l = UI.label("", 13, UI.TEXT)
	_sub_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_sub_l)
	var area := Control.new()
	var W := 2 * EQ_PX + 200 + 16
	var H := 6 * (EQ_PX + 8) + 4
	area.custom_minimum_size = Vector2(W, H)
	v.add_child(area)
	var svc := SubViewportContainer.new()
	svc.stretch = true
	svc.position = Vector2(EQ_PX + 8, 0)
	svc.size = Vector2(W - 2 * EQ_PX - 16, H)
	svc.mouse_filter = Control.MOUSE_FILTER_STOP
	svc.tooltip_text = "Drag to turn the character."
	svc.gui_input.connect(_preview_input)
	area.add_child(svc)
	_viewport = SubViewport.new()
	_viewport.own_world_3d = true
	_viewport.transparent_bg = true
	_viewport.msaa_3d = Viewport.MSAA_4X
	_viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	svc.add_child(_viewport)
	_build_preview()
	for col in 2:
		var list: Array = EQ_LEFT if col == 0 else EQ_RIGHT
		for i in list.size():
			var slot: String = list[i]
			var p := Panel.new()
			p.custom_minimum_size = Vector2(EQ_PX, EQ_PX)
			p.size = Vector2(EQ_PX, EQ_PX)
			p.position = Vector2(0 if col == 0 else W - EQ_PX, i * (EQ_PX + 8))
			p.mouse_filter = Control.MOUSE_FILTER_STOP
			var ic := ItemIcon.new()
			ic.position = Vector2(3, 3)
			ic.size = Vector2(EQ_PX - 6, EQ_PX - 6)
			ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
			p.add_child(ic)
			area.add_child(p)
			_eq[slot] = [p, ic]
	var hint := UI.label("Equipment changes in the Inventory (I)", 11, UI.MUTED)
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(hint)
	return well


func _build_preview() -> void:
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
	var floor := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.7
	cyl.bottom_radius = 0.75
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
	cam.position = Vector3(0, 1.0, 4.6)
	cam.look_at_from_position(cam.position, Vector3(0, 0.92, 0), Vector3.UP)
	w.add_child(cam)
	cam.current = true


func _rebuild_avatar() -> void:
	if _preview:
		_preview.queue_free()
	_preview = Avatar.new()
	_pivot.add_child(_preview)
	_preview.setup(player.c)
	_preview.hold_equipment(player.c)
	_preview.play_base(&"Idle")
	_shown_sig = _sig()


func _sig() -> String:
	return str(player.c.get("equip", {})) + str(player.c.get("equip_plus", {})) + str(player.c.get("avatar", {}))


func _preview_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = e.pressed
	elif e is InputEventMouseMotion and _drag:
		_spin += e.relative.x * 0.012


func _process(dt: float) -> void:
	if not visible or not _pivot:
		return
	_pivot.rotation.y = lerp_angle(_pivot.rotation.y, _spin, minf(1.0, dt * 10.0))


## Right: attributes, HP / MP and the derived statistics.
func _right() -> Control:
	var v := UI.vbox(6)
	v.custom_minimum_size = Vector2(540, 0)
	# experience and gold
	var top := PanelContainer.new()
	top.add_theme_stylebox_override("panel", _box(Color(0.02, 0.02, 0.025, 0.95), Color(0.3, 0.26, 0.2), 1, 3, 8))
	var tg := GridContainer.new()
	tg.columns = 4
	tg.add_theme_constant_override("h_separation", 14)
	top.add_child(tg)
	tg.add_child(_key("Experience", "Experience earned towards the next level."))
	_exp_l = _val("")
	tg.add_child(_exp_l)
	tg.add_child(_key("Gold", "Gold carried."))
	_gold_l = _val("")
	tg.add_child(_gold_l)
	v.add_child(top)
	# attribute points, STR / INT, HP / MP
	var mid := PanelContainer.new()
	mid.add_theme_stylebox_override("panel", _box(Color(0.05, 0.045, 0.04, 0.95), Color(0.3, 0.26, 0.2), 1, 3, 8))
	var mv := UI.vbox(6)
	mid.add_child(mv)
	var ph := UI.hbox(10)
	ph.add_child(_key("Attribute points", "Free points to put into STR or INT. You get %d each level." % CharacterStats.POINTS_PER_LEVEL))
	_points_l = UI.label("", 16, UI.GOLD, true)
	ph.add_child(_points_l)
	mv.add_child(ph)
	for which in ["str", "int"]:
		mv.add_child(_attr_row(which))
	var auto := UI.hbox(8)
	auto.add_child(_key("Auto distribution", "Spends free points for you, now and on every level up. Manual keeps them free."))
	_mode = OptionButton.new()
	_mode.focus_mode = Control.FOCUS_NONE
	for m in CharacterStats.MODE_ORDER:
		_mode.add_item(CharacterStats.MODES[m][0])
	_mode.item_selected.connect(_on_mode)
	auto.add_child(_mode)
	_auto_btn = Button.new()
	_auto_btn.text = "Distribute now"
	_auto_btn.focus_mode = Control.FOCUS_NONE
	_auto_btn.pressed.connect(_on_auto)
	auto.add_child(_auto_btn)
	mv.add_child(auto)
	v.add_child(mid)
	# derived statistics
	var stats := PanelContainer.new()
	stats.add_theme_stylebox_override("panel", _box(Color(0.03, 0.028, 0.025, 0.95), Color(0.3, 0.26, 0.2), 1, 3, 8))
	var sg := UI.hbox(18)
	stats.add_child(sg)
	var c1 := UI.vbox(2)
	var c2 := UI.vbox(2)
	c1.custom_minimum_size.x = 250
	c2.custom_minimum_size.x = 250
	sg.add_child(c1)
	sg.add_child(c2)
	_section(c1, "Attack", [
		["phys_atk", "Phys. attack", "Physical damage range of a basic attack: physical attack ±10 %. Raised by STR (archers: DEX and STR), weapons and buffs."],
		["mag_atk", "Mag. attack", "Magical attack range: magical attack ±10 %. Raised by INT, weapons (60 %) and buffs."],
		["phys_dmg", "Phys. damage", "Bonus to all physical damage: STR plus passive skills."],
		["mag_dmg", "Mag. damage", "Bonus to all magical and elemental damage: INT plus passive skills."],
		["crit", "Critical rate", "Chance of a critical hit (physical and magical). DEX, equipment, passives and buffs."],
		["crit_dmg", "Phys. critical damage", "Damage multiplier of a physical critical hit. STR raises it."],
		["mag_crit_dmg", "Mag. critical damage", "Damage multiplier of a magical / elemental critical hit."],
		["hit", "Hit rate", "Chance to land physical attacks against the target's parry. DEX, level and buffs."],
		["aspd", "Attack speed", "Basic attacks per second and weapon-skill speed. Passives and buffs."],
		["cspd", "Casting speed", "Shortens skill casting times."],
		["range", "Attack range", "Reach of your basic attack (bow range for archers)."],
	])
	_section(c2, "Defence", [
		["max_hp", "Max HP", "Maximum health. VIT, STR, level and equipment (Armor gives HP)."],
		["max_mp", "Max MP", "Maximum mana. INT, level and equipment (Garment gives MP)."],
		["def", "Phys. defence", "Reduces physical damage taken. VIT, STR, level, equipment and buffs."],
		["mdef", "Mag. defence", "Reduces magical damage taken. INT, level, equipment and buffs."],
		["parry", "Parry rate", "Chance to dodge enemy attacks. DEX and level."],
	])
	_section(c2, "Resistance", [
		["res_fire", "Fire resistance", "Less damage from fire attacks."],
		["res_ice", "Frost resistance", "Less damage from frost attacks."],
		["res_light", "Lightning resistance", "Less damage from lightning attacks."],
	])
	_section(c2, "Elemental damage", [
		["fire_dmg", "Fire", "Bonus fire damage: INT plus passives and buffs."],
		["ice_dmg", "Frost", "Bonus frost damage: INT plus passives."],
		["light_dmg", "Lightning", "Bonus lightning damage: INT plus passives."],
	])
	_section(c1, "Movement", [
		["move", "Movement speed", "Running speed in metres per second. Equipment and buffs."],
		["aspd_b", "Attack speed bonus", "Attack speed added by passives and buffs."],
		["cspd_b", "Casting speed bonus", "Casting speed added by passives and buffs."],
	])
	v.add_child(stats)
	return v


func _key(t: String, tip: String) -> Label:
	var l := UI.label(t, 13, Color(0.86, 0.78, 0.55))
	l.tooltip_text = tip
	l.mouse_filter = Control.MOUSE_FILTER_PASS
	return l


func _val(t: String) -> Label:
	var l := UI.label(t, 13, UI.PAPER)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	return l


func _attr_row(which: String) -> Control:
	var h := UI.hbox(8)
	h.mouse_filter = Control.MOUSE_FILTER_PASS
	var box := PanelContainer.new()
	box.add_theme_stylebox_override("panel", _box(Color(0.1, 0.09, 0.08), Color(0.45, 0.38, 0.26), 1, 3, 4))
	box.custom_minimum_size = Vector2(150, 0)
	box.mouse_filter = Control.MOUSE_FILTER_PASS
	var bh := UI.hbox(6)
	box.add_child(bh)
	var name_l := UI.label(which.to_upper(), 16, UI.GOLD, true)
	name_l.custom_minimum_size.x = 38
	bh.add_child(name_l)
	var plus := Button.new()
	plus.name = "Plus_" + which
	plus.text = "+"
	plus.focus_mode = Control.FOCUS_NONE
	plus.custom_minimum_size = Vector2(26, 24)
	plus.tooltip_text = "Add one point to %s (Shift: five)." % which.to_upper()
	plus.pressed.connect(func(): _on_plus(which))
	bh.add_child(plus)
	var value := UI.label("", 16, UI.PAPER, true)
	value.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	bh.add_child(value)
	h.add_child(box)
	# HP beside STR, MP beside INT (like the classic window)
	var bar := ProgressBar.new()
	bar.show_percentage = false
	bar.custom_minimum_size = Vector2(320, 22)
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var fill := StyleBoxFlat.new()
	fill.bg_color = Color(0.72, 0.12, 0.1) if which == "str" else Color(0.15, 0.3, 0.75)
	fill.set_corner_radius_all(2)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.05, 0.04, 0.04)
	bg.border_color = Color(0.4, 0.34, 0.24)
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(2)
	bar.add_theme_stylebox_override("fill", fill)
	bar.add_theme_stylebox_override("background", bg)
	var l := UI.label("", 13, UI.PAPER)
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	bar.add_child(l)
	var tag := UI.label("HP" if which == "str" else "MP", 13, Color(0.86, 0.78, 0.55))
	h.add_child(tag)
	h.add_child(bar)
	if which == "str":
		_hp_bar = bar
		_hp_l = l
	else:
		_mp_bar = bar
		_mp_l = l
	_attr[which] = {"value": value, "plus": plus, "row": box, "name": name_l}
	return h


func _section(col: VBoxContainer, title: String, rows: Array) -> void:
	var t := UI.label(title, 14, UI.GOLD, true)
	col.add_child(t)
	for r in rows:
		var h := UI.hbox(6)
		h.mouse_filter = Control.MOUSE_FILTER_PASS
		h.tooltip_text = r[2]
		var k := UI.label(r[1], 13, Color(0.8, 0.74, 0.6))
		k.mouse_filter = Control.MOUSE_FILTER_PASS
		k.tooltip_text = r[2]
		h.add_child(k)
		var v := _val("")
		v.mouse_filter = Control.MOUSE_FILTER_PASS
		v.tooltip_text = r[2]
		h.add_child(v)
		col.add_child(h)
		_rows[r[0]] = v
	col.add_child(Control.new())


# ------------------------------------------------------------------ actions
func _on_plus(which: String) -> void:
	var n := 5 if Input.is_key_pressed(KEY_SHIFT) else 1
	n = mini(n, CharacterStats.unspent(player.c))
	var why: String = player.act("attr", [which, maxi(n, 1)])
	_msg.text = why if why != "" else "+%d %s" % [n, which.to_upper()]
	_msg.add_theme_color_override("font_color", UI.RED if why != "" else UI.GREEN)
	refresh()


func _on_mode(i: int) -> void:
	var m: String = CharacterStats.MODE_ORDER[i]
	CharacterStats.set_mode(player.c, m)
	player.save()
	_msg.text = "Points stay free: spend them with (+)." if m == "manual" else \
		"%s: free points are spent on every level up." % CharacterStats.MODES[m][0]
	_msg.add_theme_color_override("font_color", UI.MUTED)
	refresh()


func _on_auto() -> void:
	var m: String = CharacterStats.MODE_ORDER[_mode.selected]
	if m == "manual":
		_msg.text = "Choose an automatic mode first."
		_msg.add_theme_color_override("font_color", UI.RED)
		return
	var r: Dictionary = player.act("attr_auto", [m])
	_msg.text = "Distributed: +%d STR, +%d INT" % [r.str, r.int]
	_msg.add_theme_color_override("font_color", UI.GREEN)
	refresh()


# ------------------------------------------------------------------ refresh
static func _n(x: float) -> String:
	var s := str(roundi(x))
	var out := ""
	for i in s.length():
		if i > 0 and (s.length() - i) % 3 == 0 and s[i - 1] != "-":
			out += ","
		out += s[i]
	return out


func refresh() -> void:
	if not player:
		return
	var c := player.c
	var s: Dictionary = player.stats
	if _sig() != _shown_sig:
		_rebuild_avatar()
	var arch: Dictionary = Game.ARCHETYPES[c.archetype]
	var build: Dictionary = SkillData.BUILDS.get(String(c.get("build", "")), {})
	_name_l.text = String(c.name)
	_sub_l.text = "Lv %d  ·  %s (%s)  ·  %s" % [s.level, arch.name, arch.race, build.get("name", "No build")]
	_exp_l.text = "%s / %s" % [_n(s.exp), _n(s.expNext)]
	_gold_l.text = _n(float(c.get("gold", 0)))
	var free := CharacterStats.unspent(c)
	_points_l.text = str(free)
	_points_l.add_theme_color_override("font_color", UI.GOLD if free > 0 else UI.MUTED)
	var mods := player.stat_mods()
	for which in ["str", "int"]:
		var a: Dictionary = _attr[which]
		var key: String = which.to_upper()
		a.value.text = str(s[key])
		a.plus.disabled = free <= 0
		var tip := _attr_tip(which, s, mods)
		a.row.tooltip_text = tip
		a.name.tooltip_text = tip
		a.value.tooltip_text = tip
	_hp_bar.max_value = s.maxHP
	_hp_bar.value = player.hp
	_hp_l.text = "%s / %s" % [_n(player.hp), _n(s.maxHP)]
	_mp_bar.max_value = s.maxMP
	_mp_bar.value = player.mp
	_mp_l.text = "%s / %s" % [_n(player.mp), _n(s.maxMP)]
	_mode.select(CharacterStats.MODE_ORDER.find(String(c.get("attr_mode", "manual"))))
	_auto_btn.disabled = free <= 0 or String(c.get("attr_mode", "manual")) == "manual"
	var pct := func(k: String) -> String: return "+%.1f %%" % float(s.get(k, 0))
	_rows.phys_atk.text = "%s ~ %s" % [_n(s.atkMin), _n(s.atkMax)]
	_rows.mag_atk.text = "%s ~ %s" % [_n(s.matkMin), _n(s.matkMax)]
	_rows.phys_dmg.text = pct.call("phys_dmg")
	_rows.mag_dmg.text = pct.call("mag_dmg")
	_rows.crit.text = "%.1f %%" % (float(s.critChance) * 100.0)
	_rows.crit_dmg.text = "×%.2f" % float(s.critDmg)
	_rows.mag_crit_dmg.text = "×%.2f" % float(s.magCritDmg)
	_rows.hit.text = _n(s.hit)
	_rows.aspd.text = "%.2f / s" % (1.0 / player.attack_interval())
	_rows.cspd.text = "%d %%" % roundi(100.0 + float(s.get("cspd", 0)))
	_rows.range.text = "%.1f m" % player.attack_range()
	_rows.max_hp.text = _n(s.maxHP)
	_rows.max_mp.text = _n(s.maxMP)
	_rows.def.text = _n(s.def)
	_rows.mdef.text = _n(s.mdef)
	_rows.parry.text = _n(s.parry)
	for k in ["res_fire", "res_ice", "res_light"]:
		_rows[k].text = "%d %%" % roundi(float(s.get(k, 0)))
	for k in ["fire_dmg", "ice_dmg", "light_dmg"]:
		_rows[k].text = pct.call(k)
	_rows.move.text = "%.1f m/s" % (Player.WALK_SPEED * (1.0 + float(s.speedBonus)))
	_rows.aspd_b.text = "+%d %%" % roundi(float(s.get("aspd", 0)))
	_rows.cspd_b.text = "+%d %%" % roundi(float(s.get("cspd", 0)))
	# worn equipment
	for slot in _eq:
		var p: Panel = _eq[slot][0]
		var ic: ItemIcon = _eq[slot][1]
		var k := String(c.get("equip", {}).get(slot, ""))
		var it := Items.item(k) if k != "" else {}
		p.add_theme_stylebox_override("panel", _box(Color(0.1, 0.085, 0.07) if k != "" else Color(0.055, 0.045, 0.04),
			Items.rarity_color(it).darkened(0.25) if k != "" else Color(0.24, 0.2, 0.15), 2 if k != "" else 1, 3, 0))
		if k != "":
			ic.ghost = false
			ic.set_item(k)
			var lines := ["%s%s" % [it.get("name", k), (" +%d" % Items.plus_of(c, slot)) if Items.plus_of(c, slot) > 0 else ""]]
			for sk in it.get("stats", {}):
				lines.append("  %s %s" % [sk.to_upper(), str(it.stats[sk])])
			p.tooltip_text = "\n".join(lines)
		else:
			ic.set_item("")
			ic.set_ghost(Items.EQUIP_SLOTS[slot].accepts if slot != "weapon" else ("bow" if c.archetype == "archer" else "sword"))
			p.tooltip_text = Items.EQUIP_SLOTS[slot].label + " (empty)"


## STR / INT tooltip: what it does, its value and sources, and exactly what
## one more point would change (computed by CharacterStats).
func _attr_tip(which: String, s: Dictionary, mods: Dictionary) -> String:
	var key: String = which.to_upper()
	var lines: Array = []
	if which == "str":
		lines.append("STR (Strength): physical power and toughness.")
		lines.append("Raises max HP, physical attack, physical damage, physical critical damage and physical defence. Never raises magical attack.")
	else:
		lines.append("INT (Intelligence): magical power and resilience.")
		lines.append("Raises max MP, magical attack, magical damage, magic defence and elemental damage. Never raises physical attack.")
	lines.append("")
	lines.append("%s %d  =  base %d  +  points %d%s" % [key, int(s[key]), int(s[which + "Base"]), int(s[which + "Alloc"]),
		("  +  equipment %d" % int(s[which + "Equip"])) if int(s[which + "Equip"]) != 0 else ""])
	lines.append("")
	lines.append("One more point:")
	for d in CharacterStats.preview_point(player.c, mods, which):
		if d.key == key:
			continue
		var f := "%.2f" if d.key == "critDmg" else ("%.2f" if d.from is float and d.key.ends_with("dmg") else "%d")
		lines.append("  %s: %s → %s" % [d.label, f % d.from, f % d.to])
	return "\n".join(lines)
