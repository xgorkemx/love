class_name PetBar
extends HBoxContainer
## Portraits of the summoned pets, left of the minimap: the pet's picture in a
## frame, its name, and for a pickup pet a bar of how full its storage is; for
## an attack pet its level and a bar of its EXP toward the next level.
## Click a portrait to open the pet's window (PetWindow).

const PX := 64

var player: Player
var window: PetWindow


func setup(p: Player, w: PetWindow) -> void:
	player = p
	window = w
	add_theme_constant_override("separation", 8)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	player.pets_changed.connect(rebuild)
	ArmorIcons.instance().icon_ready.connect(func(k): if String(k).begins_with("pet:"): rebuild())
	rebuild()


func rebuild() -> void:
	for ch in get_children():
		ch.queue_free()
	for kind in ["pickup", "attack"]:
		var pt := player.pet_of(kind)
		if pt:
			add_child(_portrait(pt, kind))


func _portrait(pt: Pet, kind: String) -> Control:
	var v := UI.vbox(3)
	v.mouse_filter = Control.MOUSE_FILTER_STOP
	var lv := PetGrowth.level(player.c, pt.id)
	var need := PetGrowth.exp_to_next(lv)
	v.tooltip_text = "%s — %s\nClick: open%s" % [pt.def.name, ItemMall.PET_KIND_LABEL.get(kind, kind),
		("\nStorage %d / %d" % [PetStore.used(player.c, pt.id), PetStore.SIZE]) if kind == "pickup"
		else "\nLevel %d · EXP %d / %d" % [lv, PetGrowth.exp_of(player.c, pt.id), need]]
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", _frame(kind))
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pic := TextureRect.new()
	pic.custom_minimum_size = Vector2(PX, PX)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	pic.texture = ArmorIcons.icon("pet:" + pt.id)
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(pic)
	v.add_child(frame)
	var bar := ProgressBar.new()
	bar.custom_minimum_size = Vector2(PX + 8, 7)
	bar.show_percentage = false
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var fill := StyleBoxFlat.new()
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.05, 0.04, 0.03, 0.9)
	bg.border_color = Color(0.3, 0.24, 0.16)
	bg.set_border_width_all(1)
	if kind == "pickup":
		bar.max_value = PetStore.SIZE
		bar.value = PetStore.used(player.c, pt.id)
		fill.bg_color = Color(0.86, 0.66, 0.24) if bar.value < bar.max_value else Color(0.8, 0.25, 0.2)
	else:
		bar.max_value = need              # attack pets: EXP toward the next level
		bar.value = PetGrowth.exp_of(player.c, pt.id)
		fill.bg_color = Color(0.4, 0.75, 0.45)
	bar.add_theme_stylebox_override("fill", fill)
	bar.add_theme_stylebox_override("background", bg)
	v.add_child(bar)
	if kind == "attack":
		var lvl := UI.label("Lv %d" % lv, 11, UI.GOLD)
		lvl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		lvl.custom_minimum_size.x = PX + 8
		v.add_child(lvl)
	var name := UI.label(pt.def.name, 11, Color(0.6, 0.95, 0.7))
	name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name.custom_minimum_size.x = PX + 8
	name.clip_text = true
	name.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS   # "Bengal Ti…", not the middle
	v.add_child(name)
	v.gui_input.connect(func(e: InputEvent):
		if e is InputEventMouseButton and e.pressed and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
			if window.visible and window.kind == kind:
				window.visible = false
			else:
				window.open_pet(kind)
			v.accept_event())
	return v


func _frame(kind: String) -> StyleBoxFlat:
	var b := StyleBoxFlat.new()
	b.bg_color = Color(0.06, 0.05, 0.04, 0.85)
	b.border_color = UI.GOLD if kind == "pickup" else Color(0.75, 0.35, 0.28)
	b.set_border_width_all(2)
	b.set_corner_radius_all(4)
	b.set_content_margin_all(3)
	b.shadow_color = Color(0, 0, 0, 0.5)
	b.shadow_size = 4
	return b
