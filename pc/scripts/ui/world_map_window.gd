class_name WorldMapWindow
extends Control
## Full-screen illustrated world map (M). Shows the player's live position as a
## small arrow pointing the way they face, plus coordinates and region.
## Mouse wheel zooms, left-drag pans, the "centre" button recentres.

var art: WorldMapArt
var player: Player
var world: Node3D
var zoom := 1.0
var center := Vector2(0.5, 0.5)     # map UV at the middle of the view
var _drag := false
var _info: Label
var _t := 0.0


func setup(a: WorldMapArt, p: Player, w: Node3D) -> void:
	art = a
	player = p
	world = w
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false
	var bar := UI.hbox(12)
	bar.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	bar.grow_horizontal = Control.GROW_DIRECTION_BOTH
	bar.grow_vertical = Control.GROW_DIRECTION_BEGIN
	bar.position.y -= 18
	_info = UI.label("", 16, UI.PAPER, true)
	var p1 := UI.panel(_info, 0.85)
	bar.add_child(p1)
	bar.add_child(UI.button("Centre on me", func(): center = _player_uv(), 160))
	bar.add_child(UI.button("Close (M)", func(): visible = false, 130))
	add_child(bar)


func open() -> void:
	visible = true
	zoom = 1.0
	center = Vector2(0.5, 0.5)


func _player_uv() -> Vector2:
	var p := player.global_position
	return WorldMapArt.to_uv(p.x, p.z)


func _view_rect() -> Rect2:
	## where the whole map texture is drawn on screen
	var side := minf(size.x - 40.0, size.y - 110.0) * zoom
	var origin := size / 2.0 - Vector2(0, 30) - center * side
	return Rect2(origin, Vector2(side, side))


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP or e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			var r := _view_rect()
			var at: Vector2 = (e.position - r.position) / r.size        # uv under the mouse
			zoom = clampf(zoom * (1.15 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1 / 1.15), 1.0, 4.0)
			var r2 := _view_rect()
			center += (at - (e.position - r2.position) / r2.size)
			_clamp()
		elif e.button_index == MOUSE_BUTTON_LEFT:
			_drag = true
	elif e is InputEventMouseButton and not e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = false
	elif e is InputEventMouseMotion and _drag:
		center -= e.relative / _view_rect().size.x
		_clamp()
	accept_event()


func _clamp() -> void:
	var half := 0.5 / zoom
	center = center.clamp(Vector2(half, half), Vector2(1.0 - half, 1.0 - half)) if zoom > 1.0 else Vector2(0.5, 0.5)


func _process(dt: float) -> void:
	if not visible:
		return
	_t += dt
	var p := player.global_position
	_info.text = "%s    X %d   Y %d" % [world.area_name(p), roundi(p.x), roundi(-p.z)]
	queue_redraw()


func _draw() -> void:
	if size.x < 200 or size.y < 200:
		return
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.04, 0.03, 0.02, 0.82))
	var r := _view_rect()
	var clip := Rect2(Vector2(20, 20), Vector2(size.x - 40, size.y - 110))
	# draw the visible part of the texture
	var vis := r.intersection(clip)
	if vis.size.x <= 0:
		return
	var src := Rect2((vis.position - r.position) / r.size * WorldMapArt.S, vis.size / r.size * WorldMapArt.S)
	draw_texture_rect_region(art.get_texture(), vis, src)
	draw_rect(vis, Color(0.55, 0.42, 0.22), false, 3.0)
	art.draw_labels(self, r, vis)
	# player arrow
	var pos := r.position + _player_uv() * r.size
	if clip.has_point(pos):
		var yaw := player.rotation.y
		var f := Vector2(sin(yaw), cos(yaw))               # facing in map space (+z is down)
		var sd := Vector2(f.y, -f.x)
		var pulse := 1.0 + 0.25 * sin(_t * 5.0)
		draw_circle(pos, 16.0 * pulse, Color(1.0, 0.85, 0.3, 0.22))
		var s := 11.0
		var tri := PackedVector2Array([pos + f * s * 1.5, pos - f * s * 0.8 + sd * s, pos - f * s * 0.3, pos - f * s * 0.8 - sd * s])
		draw_colored_polygon(tri, Color(0.95, 0.2, 0.12))
		draw_polyline(tri + PackedVector2Array([tri[0]]), Color(0.1, 0.05, 0.02), 2.0, true)
