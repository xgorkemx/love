class_name TeleportWindow
extends PanelContainer
## The city teleporter's window (talk to the teleporter, or E by it or on its
## platform): the destination's name in large letters with its subtitle and
## a picture of the city, the fee, the gold one has, and Confirm / Cancel.
## Lists only the cities this teleporter sends to (TeleportDatabase.LINKS);
## with more than one, a row of city buttons picks the destination.
## Confirm hands the journey to TeleportManager; nothing is paid here.

signal confirmed(to: String)

const ART_SIZE := Vector2(400, 190)

var player: Player
var from := ""
var to := ""
var _dests: HBoxContainer
var _from_l: Label
var _name_l: Label
var _sub_l: Label
var _art: TextureRect
var _fee_l: Label
var _gold_l: Label
var _warn: Label
var _ok: Button


func setup(p: Player) -> void:
	player = p
	var sb := UI.panel_box(0.96)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 10
	sb.content_margin_bottom = 14
	add_theme_stylebox_override("panel", sb)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var v := UI.vbox(8)
	add_child(v)
	var top := UI.hbox(6)
	_from_l = UI.label("Teleporter", 15, UI.PAPER, true)
	_from_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_from_l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(_from_l)
	var x := UI.button("✕", close, 26)
	x.custom_minimum_size = Vector2(26, 24)
	x.add_theme_font_size_override("font_size", UI.MIN_TEXT)
	top.add_child(x)
	v.add_child(top)
	v.add_child(UI.divider())
	_dests = UI.hbox(6)
	_dests.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(_dests)
	var dest_cap := UI.label("DESTINATION", 12, UI.MUTED)
	dest_cap.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(dest_cap)
	_name_l = UI.label("", 34, UI.GOLD, true)
	_name_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_name_l)
	_sub_l = UI.label("", 14, UI.TEXT)
	_sub_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_sub_l)
	# the picture in a thin gold frame
	var frame := PanelContainer.new()
	var fb := StyleBoxFlat.new()
	fb.bg_color = Color(0, 0, 0, 0.6)
	fb.border_color = UI.GOLD_DIM
	fb.set_border_width_all(2)
	fb.content_margin_left = 2
	fb.content_margin_right = 2
	fb.content_margin_top = 2
	fb.content_margin_bottom = 2
	frame.add_theme_stylebox_override("panel", fb)
	frame.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_art = TextureRect.new()
	_art.custom_minimum_size = ART_SIZE
	_art.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_art.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(_art)
	v.add_child(frame)
	# fee and gold
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 24)
	grid.add_theme_constant_override("v_separation", 4)
	grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	grid.add_child(UI.label("Travel fee", 15, UI.MUTED))
	_fee_l = UI.label("", 15, UI.GOLD)
	_fee_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	grid.add_child(_fee_l)
	grid.add_child(UI.label("Your gold", 15, UI.MUTED))
	_gold_l = UI.label("", 15, UI.TEXT)
	_gold_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	grid.add_child(_gold_l)
	v.add_child(grid)
	_warn = UI.wrap("", 14, UI.RED)
	_warn.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_warn.custom_minimum_size.x = ART_SIZE.x
	_warn.visible = false
	v.add_child(_warn)
	v.add_child(UI.divider())
	var row := UI.hbox(14)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	_ok = UI.button("Confirm", _confirm, 130)
	row.add_child(_ok)
	row.add_child(UI.button("Cancel", close, 130))
	v.add_child(row)


## Open the window of `city`'s teleporter.
func open(city: String) -> void:
	from = city
	var dests := TeleportDatabase.destinations(city)
	_from_l.text = UI.t("Teleporter of %s") % TeleportDatabase.city_name(city)
	for ch in _dests.get_children():
		ch.queue_free()
	_dests.visible = dests.size() > 1
	if dests.size() > 1:
		for d in dests:
			var b := UI.button(TeleportDatabase.city_name(d), _pick.bind(String(d)))
			b.toggle_mode = true
			b.set_meta("dest", String(d))
			_dests.add_child(b)
	visible = true
	_pick(String(dests[0]) if not dests.is_empty() else "")
	reset_size()
	var vp := get_viewport_rect().size
	position = ((vp - size) / 2.0 - Vector2(0, 40)).floor()
	_ok.grab_focus()
	Sound.play("click", 1.0, -10.0)


func _pick(d: String) -> void:
	to = d
	for b in _dests.get_children():
		if b is Button:
			b.button_pressed = String(b.get_meta("dest", "")) == d
	var cd := TeleportDatabase.city(d)
	_name_l.text = String(cd.get("name", "—")).to_upper()
	_sub_l.text = String(cd.get("subtitle", ""))
	var art := String(cd.get("art", ""))
	_art.texture = load(art) if art != "" and ResourceLoader.exists(art) else null
	refresh()


## Fee, gold and the warning (also called while the window stays open).
func refresh() -> void:
	if not visible or not player:
		return
	var fee := TeleportDatabase.fee(from, to)
	var have := Economy.balance(player.c)
	_fee_l.text = UI.t("%s gold") % Economy.fmt(fee) + ("  (test mode: free)" if Economy.TEST_MODE else "")
	_gold_l.text = UI.t("%s gold") % Economy.fmt(have)
	var why := ""
	var poor := false
	if to == "":
		why = "This teleporter has no destination."
	elif not Economy.can_afford(player.c, fee):
		poor = true
		why = UI.t("Not enough gold: you need %s more.") % Economy.fmt(fee - Economy.wallet(player.c))
	elif TeleportDatabase.city_at(player.global_position) != from:
		why = "Stand by the teleporter to travel."
	_gold_l.add_theme_color_override("font_color", UI.RED if poor else UI.TEXT)
	_warn.text = why
	_warn.visible = why != ""
	_ok.disabled = why != ""


func _process(_dt: float) -> void:
	if visible:
		refresh()


func _confirm() -> void:
	refresh()
	if _ok.disabled:
		Sound.play("error", 1.0, -6.0)
		return
	var d := to
	close()
	confirmed.emit(d)


func close() -> void:
	visible = false
