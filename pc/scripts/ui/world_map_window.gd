class_name WorldMapWindow
extends Control
## Full-screen illustrated world map (M). Shows the player's live position as a
## small arrow pointing the way they face, plus coordinates and region, and
## where the monsters are: each hunting ground (the world's SPAWNS) as a shaded
## circle coloured by difficulty for the player (as the name plates; the
## map art writes the species and levels), bosses with a crown mark, and
## every living monster as a red dot. Mouse wheel zooms, left-drag pans, the "centre" button recentres,
## the "Monsters" button hides or shows the monster layer.

var art: WorldMapArt
var player: Player
var world: Node3D
var zoom := 1.0
var center := Vector2(0.5, 0.5)     # map UV at the middle of the view
var _drag := false
var _info: Label
var _t := 0.0
var show_monsters := true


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
	bar.add_child(UI.button("Monsters", func(): show_monsters = not show_monsters, 130))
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
	var aspect := float(WorldMapArt.SW) / WorldMapArt.SH
	var w := minf(size.x - 40.0, (size.y - 110.0) * aspect) * zoom
	var dim := Vector2(w, w / aspect)
	var origin := size / 2.0 - Vector2(0, 30) - center * dim
	return Rect2(origin, dim)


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
		center -= e.relative / _view_rect().size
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
	var tex_size := Vector2(WorldMapArt.SW, WorldMapArt.SH)
	var src := Rect2((vis.position - r.position) / r.size * tex_size, vis.size / r.size * tex_size)
	draw_texture_rect_region(art.get_texture(), vis, src)
	draw_rect(vis, Color(0.55, 0.42, 0.22), false, 3.0)
	art.draw_labels(self, r, vis)
	if show_monsters:
		_draw_monsters(r, clip)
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


## Colour of a monster level for this player (as the name plates).
func _level_colour(lv: int) -> Color:
	var diff: int = lv - int(Game.current.get("level", 1))
	if diff >= 5: return Color(1.0, 0.3, 0.25)
	if diff >= 2: return Color(1.0, 0.65, 0.25)
	if diff >= -2: return Color(1.0, 0.95, 0.6)
	if diff >= -6: return Color(0.45, 0.9, 0.4)
	return Color(0.7, 0.7, 0.7)


func _draw_monsters(r: Rect2, clip: Rect2) -> void:
	var px := r.size.x / WorldMapArt.SW               # screen pixels per map pixel
	var m_per_uv := WorldMapArt.to_uv(1000.0, 0.0).x - WorldMapArt.to_uv(0.0, 0.0).x
	var scale := r.size.x * m_per_uv / 1000.0          # screen pixels per metre
	var spawns: Array = world.get_script().get_script_constant_map().get("SPAWNS", []) if world else []
	for z in spawns:
		var key: String = z[0]
		var def: Dictionary = Game.data.monsters.get(key, {})
		if def.is_empty():
			continue
		var c: Vector2 = z[1]
		var pos := r.position + WorldMapArt.to_uv(c.x, c.y) * r.size
		if not clip.grow(60).has_point(pos):
			continue
		var lv: Array = def.get("levels", [1, 1])
		var col := _level_colour(int(lv[0]))
		var boss := int(z[3]) == 1
		var rad := maxf(float(z[2]) * scale, 5.0)
		if boss:
			pos.y -= 18.0                                  # above the map's label
			var s := 9.0
			draw_circle(pos, s + 3.0, Color(0.1, 0.03, 0.02, 0.85))
			var crown := PackedVector2Array([pos + Vector2(-s, 4), pos + Vector2(-s, -4), pos + Vector2(-s * 0.5, 0),
				pos + Vector2(0, -6), pos + Vector2(s * 0.5, 0), pos + Vector2(s, -4), pos + Vector2(s, 4)])
			draw_colored_polygon(crown, col)
		else:
			draw_circle(pos, rad, Color(col, 0.16))
			draw_arc(pos, rad, 0, TAU, 40, Color(col, 0.75), 2.0, true)
	# live monsters
	if world and "monsters" in world:
		for m in world.monsters:
			if not is_instance_valid(m) or m.is_dead():
				continue
			var p: Vector3 = m.global_position
			var mp := r.position + WorldMapArt.to_uv(p.x, p.z) * r.size
			if clip.has_point(mp):
				draw_circle(mp, 2.6 + px * 2.0, Color(0.85, 0.12, 0.08, 0.95))
