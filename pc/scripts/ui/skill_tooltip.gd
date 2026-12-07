class_name SkillTooltip
extends PanelContainer
## Skill tooltip: dark metal panel, gold title, the skill's icon, description,
## requirements, and a CURRENT LEVEL | NEXT LEVEL table built from
## SkillCombat.describe() (the same numbers combat uses). Better values are
## green, worse red, equal ones neutral. Follows the mouse and stays on screen.

const W := 430.0
const NEUTRAL := Color("d9cdb4")

var _shown_for := ""


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	top_level = true
	z_index = 100
	visible = false
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.055, 0.05, 0.06, 0.97)
	sb.border_color = Color("b08a46")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(4)
	sb.shadow_color = Color(0, 0, 0, 0.7)
	sb.shadow_size = 8
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	add_theme_stylebox_override("panel", sb)


func _lbl(t: String, fs: int, col: Color, title := false) -> Label:
	var l := UI.label(t, fs, col, title)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Show the tooltip of skill `id` for player `p`.
func show_skill(p: Node, id: String) -> void:
	for ch in get_children():
		ch.queue_free()
	var c: Dictionary = p.c
	var st: Dictionary = p.stats
	var s := SkillData.skill(id)
	var m := SkillData.mastery(s.m)
	var lv := SkillBook.skill_level(c, id)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(v)
	# header: icon, gold name, level and type
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", 10)
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var ic := TextureRect.new()
	ic.texture = SkillData.icon(id)
	ic.custom_minimum_size = Vector2(52, 52)
	ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	ic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	head.add_child(ic)
	var hv := VBoxContainer.new()
	hv.add_theme_constant_override("separation", 0)
	hv.add_child(_lbl(s.name, 19, UI.GOLD, true))
	var kind := "Passive" if s.kind == "passive" else ("Buff" if s.kind == "buff" else "Active")
	hv.add_child(_lbl("%s  ·  %s  ·  %s" % [kind, m.name, SkillData.ELEMENT_NAMES[s.el]], 13, m.color.lightened(0.35)))
	var lvtxt := "Not learned  (max Lv %d)" % SkillData.MAX_SKILL_LEVEL if lv == 0 else "Skill level %d / %d" % [lv, SkillData.MAX_SKILL_LEVEL]
	hv.add_child(_lbl(lvtxt, 13, UI.PAPER if lv > 0 else UI.MUTED))
	head.add_child(hv)
	v.add_child(head)
	var d := UI.wrap(s.desc, 14, UI.TEXT)
	d.custom_minimum_size.x = W - 24
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(d)
	# build / requirement lines
	var comp := SkillBook.compatible(c, id)
	if comp != "":
		var l := UI.wrap(comp, 13, UI.RED)
		l.custom_minimum_size.x = W - 24
		v.add_child(l)
	elif lv < SkillData.MAX_SKILL_LEVEL:
		v.add_child(_lbl("Requirements for level %d:" % (lv + 1), 13, UI.MUTED))
		for r in SkillBook.requirements(c, id):
			v.add_child(_lbl(("✔ " if r[1] else "✘ ") + String(r[0]), 13, UI.GREEN if r[1] else UI.RED))
	v.add_child(_sep())
	# current | next table
	var cur: Array = SkillCombat.describe(st, c, id, lv) if lv > 0 else []
	var nxt: Array = SkillCombat.describe(st, c, id, lv + 1) if lv < SkillData.MAX_SKILL_LEVEL else []
	var g := GridContainer.new()
	g.columns = 3
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 2)
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	g.add_child(_lbl("", 12, UI.MUTED))
	g.add_child(_lbl("CURRENT LEVEL" + (" (%d)" % lv if lv > 0 else ""), 12, UI.GOLD, true))
	g.add_child(_lbl(("NEXT LEVEL (%d)" % (lv + 1)) if nxt.size() > 0 else "MAXED", 12, UI.GOLD, true))
	var keys: Array = []
	var by_cur := {}
	var by_nxt := {}
	for r in cur:
		by_cur[r.key] = r
		if not r.key in keys:
			keys.append(r.key)
	for r in nxt:
		by_nxt[r.key] = r
		if not r.key in keys:
			keys.append(r.key)
	for k in keys:
		var rc: Dictionary = by_cur.get(k, {})
		var rn: Dictionary = by_nxt.get(k, {})
		var label: String = rc.get("label", rn.get("label", k))
		g.add_child(_lbl(label, 13, UI.MUTED))
		g.add_child(_lbl(rc.get("text", "—"), 13, NEUTRAL))
		var col := NEUTRAL
		if not rc.is_empty() and not rn.is_empty():
			var diff: float = float(rn.num) - float(rc.num)
			if absf(diff) > 0.0001:
				col = UI.GREEN if (diff > 0) == bool(rn.high) else UI.RED
		elif rc.is_empty() and not rn.is_empty() and lv > 0:
			col = UI.GREEN
		g.add_child(_lbl(rn.get("text", "—") if nxt.size() > 0 else "", 13, col))
	v.add_child(g)
	if s.kind != "passive":
		v.add_child(_sep())
		var cost := SkillData.sp_cost(id, lv + 1) if lv < SkillData.MAX_SKILL_LEVEL else 0
		var foot := "Drag to the skill bar to use it." if lv > 0 else "Learn it, then drag it to the skill bar."
		if cost > 0:
			foot += "   Next level: %d SP" % cost
		v.add_child(_lbl(foot, 12, UI.MUTED))
	elif lv < SkillData.MAX_SKILL_LEVEL:
		v.add_child(_lbl("Passive: always active once learned.   Next level: %d SP" % SkillData.sp_cost(id, lv + 1), 12, UI.MUTED))
	_shown_for = id
	custom_minimum_size.x = W
	reset_size()
	visible = true
	follow()


func _sep() -> Control:
	var r := ColorRect.new()
	r.color = Color("6e5530")
	r.custom_minimum_size = Vector2(W - 24, 1)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


func hide_tip() -> void:
	visible = false
	_shown_for = ""


func shown_for() -> String:
	return _shown_for


## Place next to the mouse, flipped to stay inside the screen.
func follow() -> void:
	if not visible:
		return
	var vp := get_viewport_rect().size
	var mp := get_viewport().get_mouse_position()
	var sz := size
	var pos := mp + Vector2(20, 20)
	if pos.x + sz.x > vp.x - 6:
		pos.x = mp.x - sz.x - 16
	if pos.y + sz.y > vp.y - 6:
		pos.y = mp.y - sz.y - 16
	pos.x = clampf(pos.x, 6, maxf(6, vp.x - sz.x - 6))
	pos.y = clampf(pos.y, 6, maxf(6, vp.y - sz.y - 6))
	global_position = pos


func _process(_dt: float) -> void:
	follow()
