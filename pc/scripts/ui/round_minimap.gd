class_name RoundMinimap
extends Control
## Round minimap in the top-right corner: region banner, X / Y coordinates,
## the illustrated map clipped to a circle around the player (north up), a
## bronze compass ring, monster and NPC dots, and the player arrow.

const R := 50.0                   # about the size of the portrait on the left
var art: WorldMapArt
var player: Player
var world: Node3D
var span := 160.0                 # metres across the circle
var _map: TextureRect
var _mat: ShaderMaterial
var _region: Label
var _coords: Label
var _overlay: Control


func setup(a: WorldMapArt, p: Player, w: Node3D) -> void:
	art = a
	player = p
	world = w
	custom_minimum_size = Vector2(R * 2 + 32, R * 2 + 32 + 30)
	mouse_filter = Control.MOUSE_FILTER_PASS
	# region name + coordinates under the circle, outlined (no panel behind)
	_region = UI.label("", 12, UI.GOLD, true)
	_region.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_region.position = Vector2(-30, R * 2 + 30)
	_region.size = Vector2(custom_minimum_size.x + 60, 16)
	_region.clip_text = true
	add_child(_region)
	_coords = UI.label("", 11, UI.PAPER)
	_coords.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_coords.position = Vector2(-30, R * 2 + 45)
	_coords.size = Vector2(custom_minimum_size.x + 60, 14)
	add_child(_coords)
	for l in [_region, _coords]:
		l.add_theme_constant_override("outline_size", 4)
		l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	# circular map
	_map = TextureRect.new()
	_map.texture = art.get_texture()
	_map.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_map.position = Vector2(16, 16)
	_map.size = Vector2(R * 2, R * 2)
	_map.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sh := Shader.new()
	sh.code = """
shader_type canvas_item;
uniform vec2 centre = vec2(0.5);
uniform vec2 span = vec2(0.17);
void fragment() {
	vec2 d = UV - 0.5;
	float r = length(d);
	vec4 c = texture(TEXTURE, centre + d * span);
	c.rgb *= 1.0 - smoothstep(0.36, 0.5, r) * 0.35;
	c.a = 1.0 - smoothstep(0.485, 0.5, r);
	COLOR = c;
}
"""
	_mat = ShaderMaterial.new()
	_mat.shader = sh
	_map.material = _mat
	add_child(_map)
	_overlay = Control.new()
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_overlay.draw.connect(_draw_overlay)
	add_child(_overlay)
	# zoom buttons
	for d in [["+", -1], ["−", 1]]:
		var b := Button.new()
		b.text = d[0]
		b.focus_mode = Control.FOCUS_NONE
		b.custom_minimum_size = Vector2(16, 16)
		b.size = Vector2(16, 16)
		b.add_theme_font_size_override("font_size", UI.MIN_TEXT)
		for st in ["normal", "hover", "pressed"]:
			var sb := StyleBoxFlat.new()
			sb.bg_color = {"normal": Color(0.12, 0.09, 0.06, 0.85), "hover": Color(0.3, 0.22, 0.12, 0.9), "pressed": Color(0.45, 0.33, 0.15, 0.9)}[st]
			sb.border_color = Color(0.7, 0.53, 0.25)
			sb.set_border_width_all(1)
			sb.set_corner_radius_all(8)
			sb.set_content_margin_all(0)
			b.add_theme_stylebox_override(st, sb)
		b.position = Vector2(0, 16 + R * 2 - 30 + (0 if d[1] < 0 else 19))
		var dir: int = d[1]
		b.pressed.connect(func(): span = clampf(span * (0.75 if dir < 0 else 1.33), 90.0, 600.0))
		add_child(b)


func _process(_dt: float) -> void:
	if not player:
		return
	var p := player.global_position
	_mat.set_shader_parameter("centre", WorldMapArt.to_uv(p.x, p.z))
	_mat.set_shader_parameter("span", Vector2(span / Terrain.WIDTH, span / Terrain.DEPTH))
	_region.text = world.area_name(p)
	_coords.text = "X %d   Y %d" % [roundi(p.x), roundi(-p.z)]
	_overlay.queue_redraw()


func _draw_overlay() -> void:
	var o := _overlay
	var c := _map.position + Vector2(R, R)
	var me := player.global_position
	var k := R * 2.0 / span                     # px per metre
	# dots
	for m: Monster in get_tree().get_nodes_in_group("monsters"):
		if m.is_dead():
			continue
		var d := Vector2(m.global_position.x - me.x, m.global_position.z - me.z) * k
		if d.length() < R - 6:
			var col := Color(0.9, 0.2, 0.15) if m.def.get("aggressive", false) else Color(0.95, 0.75, 0.2)
			var rad := 3.0 if m == player.target else 2.0
			o.draw_circle(c + d, rad + 1.2, Color(0.1, 0.05, 0.02))
			o.draw_circle(c + d, rad, col)
	for n in world.npcs:
		var d := Vector2(n.global_position.x - me.x, n.global_position.z - me.z) * k
		if d.length() < R - 6:
			o.draw_circle(c + d, 2.8, Color(0.1, 0.05, 0.02))
			o.draw_circle(c + d, 2.0, Color(0.35, 0.85, 1.0))
	# bronze ring with cardinal marks
	o.draw_arc(c, R + 3, 0, TAU, 64, Color(0.2, 0.13, 0.07), 7.0, true)
	o.draw_arc(c, R + 3, 0, TAU, 64, Color(0.7, 0.53, 0.25), 3.5, true)
	o.draw_arc(c, R + 6.5, 0, TAU, 64, Color(0.35, 0.24, 0.1), 1.2, true)
	for i in 4:
		var a := i * PI / 2.0 - PI / 2.0
		var dir := Vector2(cos(a), sin(a))
		var tip := c + dir * (R + 11)
		var sd := Vector2(-dir.y, dir.x) * 4.5
		o.draw_colored_polygon(PackedVector2Array([tip, c + dir * (R + 2) + sd, c + dir * (R + 2) - sd]), Color(0.75, 0.15, 0.08) if i == 0 else Color(0.8, 0.62, 0.3))
	var f: Font = UI.title_font if UI.title_font else ThemeDB.fallback_font
	o.draw_string_outline(f, c + Vector2(-4, -R + 13), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, 4, Color.BLACK)
	o.draw_string(f, c + Vector2(-4, -R + 13), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, UI.GOLD)
	# player arrow
	var yaw := player.rotation.y
	var fw := Vector2(sin(yaw), cos(yaw))
	var sd2 := Vector2(fw.y, -fw.x)
	var tri := PackedVector2Array([c + fw * 8, c - fw * 4.5 + sd2 * 5, c - fw * 1.5, c - fw * 4.5 - sd2 * 5])
	o.draw_colored_polygon(tri, Color(1.0, 0.95, 0.85))
	o.draw_polyline(tri + PackedVector2Array([tri[0]]), Color(0.1, 0.05, 0.02), 1.6, true)
