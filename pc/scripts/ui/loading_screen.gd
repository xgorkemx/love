class_name LoadingScreen
extends CanvasLayer
## The screen between character selection and the world: the game's picture,
## the character, a loading bar and a tip. The world calls step() between its
## build steps (each step draws one frame) and finish() at the end, which
## fades the screen out.

const PICTURE := "res://assets/ui/splash_city.jpg"

var bar: ClientSplash.LoadBar
var status: Label
var _root: Control


func _init() -> void:
	layer = 100
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.theme = UI.theme()
	add_child(_root)
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(black)
	var pic := TextureRect.new()
	if ResourceLoader.exists(PICTURE):
		pic.texture = load(PICTURE)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	pic.set_anchors_preset(Control.PRESET_FULL_RECT)
	pic.modulate = Color(0.75, 0.72, 0.68)
	_root.add_child(pic)
	var shade := TextureRect.new()
	var g := Gradient.new()
	g.set_color(0, Color(0, 0, 0, 0.0))
	g.set_color(1, Color(0, 0, 0, 0.92))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill_from = Vector2(0.5, 0.45)
	gt.fill_to = Vector2(0.5, 1.0)
	shade.texture = gt
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(shade)
	var logo := Launcher.Logo.new()
	logo.set_anchors_preset(Control.PRESET_CENTER_TOP)
	logo.offset_left = -330
	logo.offset_right = 330
	logo.offset_top = 40
	logo.offset_bottom = 200
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(logo)
	var c: Dictionary = Game.current
	var who := UI.label("%s  ·  Level %d %s" % [String(c.get("name", "")), int(c.get("level", 1)),
		String(Game.ARCHETYPES.get(String(c.get("archetype", "")), {}).get("name", ""))], 26, Color(0.98, 0.86, 0.55), true)
	who.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	who.offset_left = 90
	who.offset_right = 1200
	who.offset_top = -210
	who.offset_bottom = -170
	_root.add_child(who)
	var realm := UI.label(UI.t("Realm: %s") % String(Game.server.get("name", "")), 16, Color(0.75, 0.66, 0.5))
	realm.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	realm.offset_left = 92
	realm.offset_right = 800
	realm.offset_top = -168
	realm.offset_bottom = -144
	_root.add_child(realm)
	status = UI.label("Loading…", 18, Color(0.95, 0.88, 0.72))
	status.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	status.offset_left = 92
	status.offset_right = 900
	status.offset_top = -132
	status.offset_bottom = -106
	_root.add_child(status)
	bar = ClientSplash.LoadBar.new()
	bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bar.offset_left = 90
	bar.offset_right = -90
	bar.offset_top = -100
	bar.offset_bottom = -72
	_root.add_child(bar)
	var tip := UI.label(ClientSplash.TIPS[randi() % ClientSplash.TIPS.size()], 16, Color(0.7, 0.6, 0.45))
	tip.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	tip.offset_left = 92
	tip.offset_right = 1400
	tip.offset_top = -60
	tip.offset_bottom = -36
	_root.add_child(tip)


## Show a step and let one frame draw before the next (blocking) part.
func step(value: float, text: String) -> void:
	bar.value = value
	status.text = text
	await get_tree().process_frame
	await get_tree().process_frame


func finish() -> void:
	bar.value = 1.0
	status.text = "Entering the world…"
	await get_tree().create_timer(0.3).timeout
	var tw := create_tween()
	tw.tween_property(_root, "modulate:a", 0.0, 0.7)
	await tw.finished
	queue_free()
