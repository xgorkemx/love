class_name UI
## Shared look of the menus and the HUD: dark lacquer panels with gilded borders,
## Cinzel for headings, Noto Sans for text — and small builders for common widgets.

const GOLD := Color("d8b46a")
const GOLD_DIM := Color("8a6d3b")
const INK := Color("0d0a08")
const PAPER := Color("efe3c8")
const TEXT := Color("e6dcc6")
const MUTED := Color("a99a80")
const RED := Color("c8503c")
const GREEN := Color("6fc48a")
const BLUE := Color("6fa8dc")

const MIN_TEXT := 13            # no text of the interface is smaller (at the 1600×900 layout)

static var _theme: Theme
static var title_font: FontVariation
static var body_font: FontVariation


## A text in the chosen language (assets/i18n/ui.csv; the key is the English
## text). Labels and buttons look their text up themselves; this is for
## texts that carry a value: UI.t("Page %d") % n.
static func t(text: String) -> String:
	return TranslationServer.translate(text)


static func theme() -> Theme:
	if _theme:
		return _theme
	var cinzel: FontFile = load("res://assets/fonts/Cinzel.ttf")
	var noto: FontFile = load("res://assets/fonts/NotoSans.ttf")
	title_font = FontVariation.new()
	title_font.base_font = cinzel
	title_font.variation_opentype = {"wght": 700}
	body_font = FontVariation.new()
	body_font.base_font = noto
	body_font.variation_opentype = {"wght": 450}
	var t := Theme.new()
	t.default_font = body_font
	t.default_font_size = 16
	t.set_color("font_color", "Label", TEXT)
	# panels
	t.set_stylebox("panel", "PanelContainer", panel_box())
	t.set_stylebox("panel", "Panel", panel_box())
	# buttons
	t.set_stylebox("normal", "Button", button_box(Color(0.16, 0.11, 0.07, 0.95), GOLD_DIM))
	t.set_stylebox("hover", "Button", button_box(Color(0.27, 0.18, 0.09, 0.98), GOLD))
	t.set_stylebox("pressed", "Button", button_box(Color(0.36, 0.22, 0.08, 1.0), GOLD))
	t.set_stylebox("disabled", "Button", button_box(Color(0.1, 0.08, 0.07, 0.8), Color(0.3, 0.26, 0.2)))
	t.set_stylebox("focus", "Button", button_box(Color(0, 0, 0, 0), GOLD, 2))
	t.set_font("font", "Button", title_font)
	t.set_font_size("font_size", "Button", 16)
	t.set_color("font_color", "Button", PAPER)
	t.set_color("font_hover_color", "Button", Color.WHITE)
	t.set_color("font_disabled_color", "Button", Color(0.5, 0.45, 0.38))
	# text input
	var le := StyleBoxFlat.new()
	le.bg_color = Color(0.03, 0.025, 0.02, 0.9)
	le.border_color = GOLD_DIM
	le.set_border_width_all(1)
	le.set_corner_radius_all(3)
	le.content_margin_left = 12
	le.content_margin_right = 12
	le.content_margin_top = 8
	le.content_margin_bottom = 8
	var lef := le.duplicate()
	lef.border_color = GOLD
	t.set_stylebox("normal", "LineEdit", le)
	t.set_stylebox("focus", "LineEdit", lef)
	t.set_color("font_color", "LineEdit", PAPER)
	t.set_color("caret_color", "LineEdit", GOLD)
	t.set_color("font_placeholder_color", "LineEdit", Color(0.55, 0.5, 0.42))
	t.set_font_size("font_size", "LineEdit", 17)
	# check box / misc
	t.set_color("font_color", "CheckBox", TEXT)
	t.set_stylebox("normal", "CheckBox", StyleBoxEmpty.new())
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.1, 0.07, 0.05, 0.6)
	t.set_stylebox("scroll", "VScrollBar", sb)
	var g := StyleBoxFlat.new()
	g.bg_color = GOLD_DIM
	g.set_corner_radius_all(3)
	t.set_stylebox("grabber", "VScrollBar", g)
	t.set_stylebox("grabber_highlight", "VScrollBar", g)
	var pb := StyleBoxFlat.new()
	pb.bg_color = Color(0.05, 0.04, 0.03, 0.9)
	pb.border_color = Color(0, 0, 0, 0.9)
	pb.set_border_width_all(1)
	t.set_stylebox("background", "ProgressBar", pb)
	var pf := StyleBoxFlat.new()
	pf.bg_color = GOLD
	t.set_stylebox("fill", "ProgressBar", pf)
	t.set_font_size("font_size", "ProgressBar", MIN_TEXT)
	var tip := panel_box()
	tip.content_margin_left = 10
	tip.content_margin_right = 10
	t.set_stylebox("panel", "TooltipPanel", tip)
	_theme = t
	return t


static func panel_box(alpha := 0.88) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.07, 0.05, 0.035, alpha)
	s.border_color = GOLD_DIM
	s.set_border_width_all(1)
	s.border_width_top = 2
	s.set_corner_radius_all(4)
	s.shadow_color = Color(0, 0, 0, 0.55)
	s.shadow_size = 14
	s.content_margin_left = 22
	s.content_margin_right = 22
	s.content_margin_top = 18
	s.content_margin_bottom = 18
	return s


static func button_box(bg: Color, border: Color, w := 1) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = bg
	s.border_color = border
	s.set_border_width_all(w)
	s.set_corner_radius_all(3)
	s.content_margin_left = 18
	s.content_margin_right = 18
	s.content_margin_top = 9
	s.content_margin_bottom = 9
	return s


static func label(text: String, size := 16, color := TEXT, title := false) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", maxi(size, MIN_TEXT))
	l.add_theme_color_override("font_color", color)
	if title:
		l.add_theme_font_override("font", title_font)
	l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8))
	l.add_theme_constant_override("shadow_offset_y", 2)
	return l


static func wrap(text: String, size := 15, color := TEXT) -> Label:
	var l := label(text, size, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


static func button(text: String, cb: Callable, min_w := 0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size.x = min_w
	b.pressed.connect(cb)
	b.pressed.connect(func(): Sound.play("click", 1.0, -8.0))
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	return b


static func vbox(sep := 10) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v


static func hbox(sep := 10) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", sep)
	return h


static func panel(child: Control, alpha := 0.88) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", panel_box(alpha))
	p.add_child(child)
	return p


static func divider() -> Control:
	var c := ColorRect.new()
	c.color = Color(GOLD_DIM, 0.6)
	c.custom_minimum_size = Vector2(0, 1)
	return c
