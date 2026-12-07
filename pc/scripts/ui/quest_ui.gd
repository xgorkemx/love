class_name QuestUI
extends Control
## Quest interface: the NPC dialog (talk to an NPC: G or click), the tracker on
## the right side of the screen and the quest log (L). All of it reads and
## changes the quests through Quests (scripts/logic/quests.gd).

var player: Player
var hud: Hud
var dialog: PanelContainer
var tracker: VBoxContainer
var log_win: PanelContainer
var _npc: Node3D
var _npc_id := ""
var _sel := ""
var _list: VBoxContainer
var _detail: VBoxContainer
var _log_list: VBoxContainer
var _log_detail: VBoxContainer
var _log_sel := ""
var _title: Label
var _tracker_sig := ""

const W := 560


func setup(p: Player, h: Hud) -> void:
	player = p
	hud = h
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	Quests.ensure(player.c)
	_build_tracker()
	_build_dialog()
	_build_log()
	player.changed.connect(_refresh_tracker)
	refresh()


## A word-wrapped label of a fixed width (a wrap label in a container needs
## one, or it grows to the height of one word per line).
func _wrap(text: String, size: int, col: Color, w := W - 32) -> Label:
	var l := UI.wrap(text, size, col)
	l.custom_minimum_size.x = w
	return l


# ------------------------------------------------------------------ tracker
func _build_tracker() -> void:
	tracker = UI.vbox(4)
	tracker.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tracker.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	tracker.offset_left = -270
	tracker.offset_right = -14
	tracker.offset_top = 196
	add_child(tracker)


func _tracker_label(text: String, size: int, col: Color) -> Label:
	var l := UI.label(text, size, col)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = 256
	l.add_theme_constant_override("outline_size", 5)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _refresh_tracker() -> void:
	var ids := Quests.active_ids(player.c)
	# rebuilt only when something shown changed (player.changed fires often)
	var sig := ""
	for id in ids:
		sig += id + ":"
		for i in Quests.data(id).objectives.size():
			sig += str(Quests.progress(player.c, id, i)) + ","
	if sig == _tracker_sig and tracker.get_child_count() > 0 or (sig == "" and _tracker_sig == ""):
		return
	_tracker_sig = sig
	hud.world.update_quest_markers()
	for ch in tracker.get_children():
		ch.queue_free()
	if ids.is_empty():
		return
	tracker.add_child(_tracker_label("Quests  (L)", 14, UI.GOLD))
	for id in ids.slice(0, 5):
		var q := Quests.data(id)
		var done := Quests.is_complete(player.c, id)
		tracker.add_child(_tracker_label(q.title + ("  ✓" if done else ""), 14, UI.GREEN if done else UI.PAPER))
		if done:
			tracker.add_child(_tracker_label("Return to " + Quests.NPC_NAMES.get(Quests.turn_in_npc(id), "the giver"), 12, UI.GREEN))
			continue
		var objs: Array = q.objectives
		for i in objs.size():
			var n := Quests.progress(player.c, id, i)
			var full := n >= int(objs[i].count)
			tracker.add_child(_tracker_label("%s  %d/%d" % [Quests.objective_label(id, i), n, int(objs[i].count)], 12, UI.MUTED if full else UI.TEXT))


# ------------------------------------------------------------------ NPC dialog
func _window(title: String, close: Callable) -> Array:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UI.panel_box(0.95))
	p.visible = false
	p.custom_minimum_size = Vector2(W, 0)
	var v := UI.vbox(8)
	p.add_child(v)
	var bar := UI.hbox(8)
	var t := UI.label(title, 20, UI.GOLD, true)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.add_child(t)
	var x := Button.new()
	x.text = "✕"
	x.focus_mode = Control.FOCUS_NONE
	x.custom_minimum_size = Vector2(28, 28)
	x.pressed.connect(close)
	bar.add_child(x)
	v.add_child(bar)
	v.add_child(UI.divider())
	add_child(p)
	return [p, v, t]


func _build_dialog() -> void:
	var w := _window("", close_dialog)
	dialog = w[0]
	_title = w[2]
	var v: VBoxContainer = w[1]
	_list = UI.vbox(4)
	v.add_child(_list)
	v.add_child(UI.divider())
	_detail = UI.vbox(6)
	v.add_child(_detail)


func is_open() -> bool:
	return dialog.visible or log_win.visible


## True if talking to `n` has something to show (quests or a talk objective).
func npc_has_quests(n: Node3D) -> bool:
	var id := String(n.get_meta("npc_id", ""))
	if id == "":
		return false
	for qid in Quests.active_ids(player.c):
		for o in Quests.data(qid).objectives:
			if o.type == "talk" and o.npc == id:
				return true
	var f := Quests.for_npc(player.c, id)
	return not (f.offer.is_empty() and f.turn_in.is_empty() and f.active.is_empty() and f.later.is_empty())


func open_npc(n: Node3D) -> void:
	_npc = n
	_npc_id = String(n.get_meta("npc_id", ""))
	player.pending_npc = null
	var met := Quests.on_talk(player.c, _npc_id)
	for id in met:
		hud.log_msg("Quest updated: %s" % Quests.data(id).title, UI.GOLD)
	if not met.is_empty():
		player.save()
	_sel = ""
	_title.text = String(n.get_meta("npc_name", "Stranger"))
	dialog.visible = true
	_refresh_dialog()
	dialog.reset_size()
	var vp := get_viewport_rect().size
	dialog.position = ((vp - dialog.size) / 2.0 - Vector2(0, 60)).floor()
	refresh()


func close_dialog() -> void:
	dialog.visible = false
	_npc = null


func _refresh_dialog() -> void:
	for ch in _list.get_children():
		ch.queue_free()
	for ch in _detail.get_children():
		ch.queue_free()
	var f := Quests.for_npc(player.c, _npc_id)
	var entries: Array = []
	for id in f.turn_in: entries.append([id, "?", UI.GREEN])
	for id in f.offer: entries.append([id, "!", UI.GOLD])
	for id in f.active: entries.append([id, "…", UI.MUTED])
	if _sel == "" and not entries.is_empty():
		_sel = entries[0][0]
	if entries.is_empty():
		var greet := "Safe roads, traveller."
		if not f.later.is_empty():
			greet = "Come back when you are stronger (level %d). I may have work for you then." % int(Quests.data(f.later[0]).level)
		_list.add_child(_wrap(greet, 15, UI.TEXT))
	for e in entries:
		var b := Button.new()
		b.text = "%s  %s" % [e[1], Quests.data(e[0]).title]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.focus_mode = Control.FOCUS_NONE
		b.toggle_mode = true
		b.button_pressed = e[0] == _sel
		b.add_theme_color_override("font_color", e[2])
		b.pressed.connect(func(): _sel = e[0]; _refresh_dialog())
		_list.add_child(b)
	if _npc and _npc.has_meta("shop"):
		_list.add_child(UI.button("Trade: " + Shops.title(String(_npc.get_meta("shop"))), func():
			var n := _npc
			close_dialog()
			hud.open_shop(n), 240))
	if _sel != "" and Quests.data(_sel).size() > 0:
		_fill_detail(_detail, _sel, true)


## Title, story, objectives, rewards and the action button of quest `id`.
func _fill_detail(box: VBoxContainer, id: String, at_npc: bool) -> void:
	var q := Quests.data(id)
	var st := Quests.state(player.c, id)
	var done := Quests.is_complete(player.c, id)
	box.add_child(UI.label(q.title, 18, UI.GOLD, true))
	box.add_child(UI.label("Level %d · from %s" % [int(q.level), Quests.NPC_NAMES.get(q.giver, q.giver)], 12, UI.MUTED))
	box.add_child(_wrap(q.done if done and at_npc else q.text, 14, UI.TEXT, int(box.custom_minimum_size.x) if box.custom_minimum_size.x > 0 else W - 32))
	box.add_child(UI.label("Objectives", 14, UI.GOLD))
	var objs: Array = q.objectives
	for i in objs.size():
		var n := Quests.progress(player.c, id, i) if st == "active" else 0
		var full := n >= int(objs[i].count)
		box.add_child(UI.label(("✓ " if full else "• ") + "%s  %d/%d" % [Quests.objective_label(id, i), n, int(objs[i].count)], 13, UI.GREEN if full else UI.TEXT))
	if Quests.turn_in_npc(id) != q.giver:
		box.add_child(UI.label("Hand in to %s." % Quests.NPC_NAMES.get(Quests.turn_in_npc(id), "?"), 12, UI.MUTED))
	box.add_child(UI.label("Rewards", 14, UI.GOLD))
	var r: Dictionary = q.get("reward", {})
	var parts := PackedStringArray()
	if int(r.get("exp", 0)) > 0: parts.append("%s EXP" % Economy.fmt(int(r.exp)))
	if int(r.get("gold", 0)) > 0: parts.append("%s gold" % Economy.fmt(int(r.gold)))
	for e in Quests.reward_items(player.c, id):
		parts.append(String(Items.item(e[0]).get("name", e[0])) + (" ×%d" % e[1] if int(e[1]) > 1 else ""))
	box.add_child(_wrap(", ".join(parts), 13, UI.GREEN, int(box.custom_minimum_size.x) if box.custom_minimum_size.x > 0 else W - 32))
	var row := UI.hbox(8)
	box.add_child(row)
	if at_npc and st == "" :
		var why := Quests.can_accept(player.c, id)
		var b := UI.button("Accept", func(): _accept(id), 140)
		b.disabled = why != ""
		row.add_child(b)
		if why != "":
			row.add_child(UI.label(why, 13, UI.RED))
	elif at_npc and done and Quests.turn_in_npc(id) == _npc_id:
		row.add_child(UI.button("Complete", func(): _complete(id), 140))
	elif st == "active" and not at_npc:
		row.add_child(UI.button("Abandon", func(): _abandon(id), 120))


func _accept(id: String) -> void:
	var why := Quests.accept(player.c, id)
	if why != "":
		hud.log_msg(why, UI.RED)
		return
	hud.log_msg("Quest accepted: %s" % Quests.data(id).title, UI.GOLD)
	Sound.play("quest_accept")
	player.save()
	_sel = id
	_refresh_dialog()
	refresh()


func _complete(id: String) -> void:
	var old_lv := int(player.c.level)
	var r := Quests.turn_in(player.c, id)
	if r.error != "":
		hud.log_msg(r.error, UI.RED)
		return
	var names := PackedStringArray()
	for e in r.items:
		names.append(String(Items.item(e[0]).get("name", e[0])))
	hud.log_msg("Quest complete: %s  +%d EXP, +%d gold%s" % [Quests.data(id).title, r.exp, r.gold,
		(", " + ", ".join(names)) if not names.is_empty() else ""], UI.GOLD)
	Sound.play("quest_done")
	player.after_exp_gain(old_lv, int(r.levels))
	SkillFx.burst(player.get_parent(), player.global_position + Vector3(0, 1, 0), Color(1.0, 0.85, 0.4), 1.4)
	player.save()
	_sel = ""
	_refresh_dialog()
	refresh()


func _abandon(id: String) -> void:
	Quests.abandon(player.c, id)
	hud.log_msg("Quest abandoned: %s" % Quests.data(id).title, UI.MUTED)
	player.save()
	_log_sel = ""
	refresh()


# ------------------------------------------------------------------ quest log
func _build_log() -> void:
	var w := _window("Quest Log", func(): log_win.visible = false)
	log_win = w[0]
	var v: VBoxContainer = w[1]
	var body := UI.hbox(12)
	v.add_child(body)
	_log_list = UI.vbox(4)
	_log_list.custom_minimum_size.x = 200
	body.add_child(_log_list)
	_log_detail = UI.vbox(6)
	_log_detail.custom_minimum_size.x = 330
	body.add_child(_log_detail)


func toggle_log() -> void:
	log_win.visible = not log_win.visible
	if log_win.visible:
		_refresh_log()
		log_win.reset_size()
		var vp := get_viewport_rect().size
		log_win.position = ((vp - log_win.size) / 2.0 - Vector2(0, 60)).floor()


func _refresh_log() -> void:
	for ch in _log_list.get_children():
		ch.queue_free()
	for ch in _log_detail.get_children():
		ch.queue_free()
	var ids := Quests.active_ids(player.c)
	_log_list.add_child(UI.label("Active (%d/%d)" % [ids.size(), Quests.MAX_ACTIVE], 13, UI.MUTED))
	if ids.is_empty():
		_log_list.add_child(_wrap("No quests. Look for people with a gold \"!\" over their head.", 13, UI.MUTED, 200))
	if _log_sel == "" or not _log_sel in ids:
		_log_sel = ids[0] if not ids.is_empty() else ""
	for id in ids:
		var b := Button.new()
		b.text = Quests.data(id).title + ("  ✓" if Quests.is_complete(player.c, id) else "")
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.focus_mode = Control.FOCUS_NONE
		b.toggle_mode = true
		b.button_pressed = id == _log_sel
		b.pressed.connect(func(): _log_sel = id; _refresh_log())
		_log_list.add_child(b)
	var done := 0
	for id in Quests.DATA:
		if Quests.state(player.c, id) == "done":
			done += 1
	_log_list.add_child(UI.label("Completed: %d / %d" % [done, Quests.DATA.size()], 12, UI.MUTED))
	if _log_sel != "":
		_fill_detail(_log_detail, _log_sel, false)


# ------------------------------------------------------------------ refresh
func refresh() -> void:
	_tracker_sig = "-"
	_refresh_tracker()
	if log_win and log_win.visible:
		_refresh_log()
	if dialog and dialog.visible:
		_refresh_dialog()
	hud.world.update_quest_markers()
