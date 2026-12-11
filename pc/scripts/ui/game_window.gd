class_name GameWindow
extends Node
## One behaviour for every window of the HUD. It is added to a window that
## already exists (GameWindow.attach), so each window keeps its own contents
## and code and gains the same handling:
##   - drag it by its title strip (the top TITLE_H pixels that no button covers),
##   - it stays where it was left: the place is saved in settings.cfg
##     ([windows] <id>) and used again the next time it opens,
##   - it never opens or is left outside the screen (also after the game's
##     window or the interface size changes),
##   - a click on it brings it in front of the other windows,
##   - it fades in when it opens.
## Hud.setup attaches it to the windows; Settings -> Video has a button that
## forgets every saved place (GameWindow.reset_all).

const FADE := 0.14
const TITLE_H := 46.0
const SECTION := "windows"

static var all: Array = []            # every attached window still alive

var win: Control
var id := ""
var title_h := TITLE_H
var drag := true                      # false: the window moves itself by its own title; we remember where
var fade := true
var remember := true
var centre := false                   # a window nobody places opens in the middle, not in the corner

var _from := Vector2.INF              # the pointer's offset in the window while it is dragged
var _placed := false                  # its opener put it somewhere on purpose for this showing
var _pending := false                 # it has just opened and is not settled yet
var _settled := Vector2.INF           # where it stood once it was open
var _tween: Tween


## Give `w` the shared behaviour under the name `wid`. Options: title_h (px),
## drag, fade, remember (default true), centre (default false).
static func attach(w: Control, wid: String, opts := {}) -> GameWindow:
	var old := of(w)
	if old:
		return old
	var g := GameWindow.new()
	g.name = "GameWindow"
	g.win = w
	g.id = wid
	g.title_h = float(opts.get("title_h", TITLE_H))
	g.drag = bool(opts.get("drag", true))
	g.fade = bool(opts.get("fade", true))
	g.remember = bool(opts.get("remember", true))
	g.centre = bool(opts.get("centre", false))
	w.add_child(g, false, Node.INTERNAL_MODE_BACK)
	return g


static func of(w: Control) -> GameWindow:
	if w == null:
		return null
	for c in w.get_children(true):
		if c is GameWindow:
			return c
	return null


## The opener placed `w` itself this time (two windows side by side, say):
## the remembered place is not used for this showing.
static func placed(w: Control) -> void:
	var g := of(w)
	if g and g._pending:
		g._placed = true


## The attached window in front under a point of the screen, or null.
static func top_at(point: Vector2) -> GameWindow:
	var best: GameWindow = null
	for g in all:
		if not is_instance_valid(g) or not g.win.is_visible_in_tree() or not g.win.get_global_rect().has_point(point):
			continue
		if best == null or g.win.get_parent() != best.win.get_parent() or g.win.get_index() > best.win.get_index():
			best = g
	return best


## Forget every remembered place; open windows stay where they are.
static func reset_all() -> void:
	Settings.erase_section(SECTION)
	for g in all:
		if is_instance_valid(g):
			g._settled = g.win.position


## The saved place of window `wid`, or Vector2.INF.
static func saved(wid: String) -> Vector2:
	var v = Settings.get_value(SECTION, wid, null)
	return v if v is Vector2 else Vector2.INF


func _ready() -> void:
	all = all.filter(func(g): return is_instance_valid(g))
	all.append(self)
	win.visibility_changed.connect(_on_visibility)
	if drag:
		win.gui_input.connect(_on_gui_input)
	get_viewport().size_changed.connect(_on_resized)


func _exit_tree() -> void:
	all.erase(self)


## Keep at least the title strip on the screen.
func clamp_to_screen() -> void:
	var vp := win.get_viewport_rect().size
	var s := win.size * win.scale
	var lo := Vector2(minf(0.0, 80.0 - s.x), 0.0)
	var hi := Vector2(maxf(lo.x, vp.x - 80.0), maxf(0.0, vp.y - 40.0))
	win.position = win.position.clamp(lo, hi).floor()


## In front of the other windows (but not of what the HUD keeps above them).
func raise() -> void:
	var parent := win.get_parent()
	if parent == null:
		return
	var top := win.get_index()
	for g in all:
		if is_instance_valid(g) and g.win.get_parent() == parent:
			top = maxi(top, g.win.get_index())
	if top != win.get_index():
		parent.move_child(win, top)


func _on_visibility() -> void:
	if not win.is_visible_in_tree():
		_from = Vector2.INF
		# a window that moves itself: where it was left is where it opens next
		if remember and not drag and _settled != Vector2.INF and win.position != _settled:
			Settings.set_value(SECTION, id, win.position)
		_settled = Vector2.INF
		return
	_pending = true
	if fade:
		if _tween:
			_tween.kill()
		win.modulate.a = 0.0
		_tween = win.create_tween()
		_tween.tween_property(win, "modulate:a", 1.0, FADE)
	_settle.call_deferred()


## After the opener has laid the window out: its remembered place, on screen.
func _settle() -> void:
	_pending = false
	if not is_instance_valid(win) or not win.is_visible_in_tree():
		_placed = false
		return
	if _placed:
		_placed = false
	else:
		var at := saved(id) if remember else Vector2.INF
		if at != Vector2.INF:
			win.position = at
		elif centre and win.position == Vector2.ZERO:
			win.reset_size()
			var vp := win.get_viewport_rect().size
			win.position = ((vp - win.size * win.scale) / 2.0 - Vector2(0, 30)).floor().max(Vector2(8, 8))
	clamp_to_screen()
	_settled = win.position


func _on_resized() -> void:
	if is_instance_valid(win) and win.is_visible_in_tree():
		clamp_to_screen()


func _on_gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.pressed and e.position.y <= title_h:
		_from = e.global_position - win.global_position
		win.accept_event()


func _input(e: InputEvent) -> void:
	if not is_instance_valid(win) or not win.is_visible_in_tree():
		return
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		if e.pressed:
			if top_at(e.position) == self:
				raise()
		elif _from != Vector2.INF:
			_from = Vector2.INF
			clamp_to_screen()
			_settled = win.position
			if remember:
				Settings.set_value(SECTION, id, win.position)
	elif e is InputEventMouseMotion and _from != Vector2.INF:
		if e.button_mask & MOUSE_BUTTON_MASK_LEFT == 0:
			_from = Vector2.INF
			return
		win.global_position = e.position - _from
		clamp_to_screen()
