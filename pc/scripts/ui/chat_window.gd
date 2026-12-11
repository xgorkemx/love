class_name ChatWindow
extends Control
## Chat box in the bottom-left corner (above the action bar), after the user's
## reference: translucent, outlined text, tabs (All / Local / System / Combat)
## and an input line opened with Enter.
##
## There is no game server yet, so only this player's own lines, system
## notices and the combat log appear here; nothing is faked. `post()` is the
## single entry point a future network layer would call for other players.

const W := 470.0
const H := 196.0
const MAX_LINES := 200
const TABS := ["All", "Local", "System", "Combat"]

signal command(text: String)

var send_hook: Callable          # returns true when it sent the line to the server

var player_name := "You"
var _lines: Array = []           # {ch, text, col}
var _tab := 0
var _bg: ColorRect
var _log: RichTextLabel
var _input: LineEdit
var _tab_btns: Array[Button] = []


func _ready() -> void:
	size = Vector2(W, H)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bg = ColorRect.new()
	_bg.color = Color(0.02, 0.02, 0.02, 0.28)
	_bg.position = Vector2(0, 24)
	_bg.size = Vector2(W, H - 24)
	_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_bg)
	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 2)
	tabs.position = Vector2(0, 0)
	for i in TABS.size():
		var b := Button.new()
		b.text = TABS[i]
		b.toggle_mode = true
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(66, 22)
		b.add_theme_font_size_override("font_size", UI.MIN_TEXT)
		b.pressed.connect(_set_tab.bind(i))
		tabs.add_child(b)
		_tab_btns.append(b)
	add_child(tabs)
	_log = RichTextLabel.new()
	_log.bbcode_enabled = true
	_log.scroll_following = true
	_log.selection_enabled = false
	_log.position = Vector2(6, 28)
	_log.size = Vector2(W - 10, H - 62)
	_log.add_theme_font_size_override("normal_font_size", 13)
	_log.add_theme_constant_override("outline_size", 4)
	_log.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.95))
	_log.mouse_filter = Control.MOUSE_FILTER_PASS        # wheel scrolls the log
	add_child(_log)
	_input = LineEdit.new()
	_input.placeholder_text = "Enter: type a message   /help: commands"
	_input.max_length = 200
	_input.position = Vector2(0, H - 30)
	_input.size = Vector2(W, 28)
	_input.add_theme_font_size_override("font_size", 13)
	_input.text_submitted.connect(_submit)
	_input.gui_input.connect(_input_keys)
	_input.focus_exited.connect(_on_blur)
	add_child(_input)
	_set_tab(0)
	_on_blur()


## Add a line. `ch` is "local", "system" or "combat".
func post(ch: String, text: String, col := Color(0.9, 0.86, 0.78)) -> void:
	_lines.append({"ch": ch, "text": text, "col": col})
	if _lines.size() > MAX_LINES:
		_lines.pop_front()
	if _visible_in_tab(ch):
		_log.append_text(_fmt(_lines[-1]))
		_log.newline()


func clear() -> void:
	_lines.clear()
	_redraw()


## Open the input line (Enter key).
func focus_input() -> void:
	_input.visible = true
	_input.editable = true
	_bg.color.a = 0.5
	_input.grab_focus()


func is_typing() -> bool:
	return _input.has_focus()


func _visible_in_tab(ch: String) -> bool:
	return _tab == 0 or TABS[_tab].to_lower() == ch


func _fmt(l: Dictionary) -> String:
	var t: String = l.text.replace("[", "[lb]")
	return "[color=#%s]%s[/color]" % [(l.col as Color).to_html(false), t]


func _redraw() -> void:
	_log.clear()
	for l in _lines:
		if _visible_in_tab(l.ch):
			_log.append_text(_fmt(l))
			_log.newline()


func _set_tab(i: int) -> void:
	_tab = i
	for k in _tab_btns.size():
		_tab_btns[k].button_pressed = k == i
	_redraw()


func _submit(t: String) -> void:
	t = t.strip_edges()
	_input.clear()
	_input.release_focus()
	if t == "":
		return
	if t.begins_with("/"):
		command.emit(t)
		return
	# online: the server echoes the line to everyone (this player included)
	if send_hook.is_valid() and send_hook.call(t):
		return
	post("local", "%s: %s" % [player_name, t], Color(1, 1, 1))


func _input_keys(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and e.keycode == KEY_ESCAPE:
		_input.clear()
		_input.release_focus()
		_input.accept_event()


func _on_blur() -> void:
	_bg.color.a = 0.28
	_input.modulate.a = 0.55
	if _input.has_focus():
		_input.modulate.a = 1.0


func _process(_dt: float) -> void:
	_input.modulate.a = 1.0 if _input.has_focus() else 0.55
