class_name SkillIcon
extends Control
## Procedurally drawn skill icon (original vector art, no image assets). The
## background colour follows the skill type (strike / aoe / buff), the
## pictogram follows the skill key.

var key := ""
var kind := ""


func set_skill(k: String, t: String) -> void:
	key = k
	kind = t
	queue_redraw()


func _bg_colors() -> Array:
	match kind:
		"strike": return [Color(0.85, 0.36, 0.12), Color(0.28, 0.06, 0.03)]
		"aoe": return [Color(0.2, 0.62, 0.55), Color(0.04, 0.16, 0.18)]
		"buff": return [Color(0.9, 0.72, 0.25), Color(0.3, 0.17, 0.04)]
		"attack": return [Color(0.62, 0.6, 0.58), Color(0.14, 0.13, 0.13)]
	return [Color(0.3, 0.3, 0.3), Color(0.08, 0.08, 0.08)]


func _draw() -> void:
	if key == "":
		return
	var s := size
	var cols := _bg_colors()
	# radial-ish gradient background
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(s.x, 0), s, Vector2(0, s.y)]),
		PackedColorArray([cols[0], cols[0].lerp(cols[1], 0.5), cols[1], cols[0].lerp(cols[1], 0.5)]))
	draw_circle(s * 0.5, s.x * 0.42, Color(1, 1, 1, 0.06))
	var c := s * 0.5
	var u := s.x / 40.0              # drawing unit: icons are designed on a 40 px grid
	var ink := Color(0.08, 0.04, 0.02, 0.9)
	var hi := Color(1.0, 0.97, 0.88)
	match key:
		"risingDragon":
			_arc_slash(c + Vector2(-2, 4) * u, 13 * u, PI * 0.55, PI * 1.6, hi, u)
			for i in 4:
				draw_circle(c + Vector2(6 + i * 2, -10 + i * 3) * u, (1.6 - i * 0.3) * u, Color(1, 0.8, 0.4))
		"whirlingLotus":
			for i in 6:
				var a := i * TAU / 6.0
				_petal(c, a, 13 * u, 5 * u, Color(1.0, 0.75, 0.85) if i % 2 == 0 else hi, ink)
			draw_circle(c, 3.5 * u, Color(1, 0.85, 0.3))
		"ironWill", "bulwark":
			var sh := PackedVector2Array([c + Vector2(-11, -12) * u, c + Vector2(11, -12) * u, c + Vector2(10, 2) * u, c + Vector2(0, 14) * u, c + Vector2(-10, 2) * u])
			draw_colored_polygon(sh, Color(0.75, 0.78, 0.82) if key == "ironWill" else Color(0.85, 0.65, 0.3))
			draw_polyline(sh + PackedVector2Array([sh[0]]), ink, 1.8 * u, true)
			if key == "ironWill":
				draw_rect(Rect2(c + Vector2(-2, -8) * u, Vector2(4, 16) * u), Color(0.95, 0.25, 0.15))
				draw_rect(Rect2(c + Vector2(-7, -3) * u, Vector2(14, 4) * u), Color(0.95, 0.25, 0.15))
			else:
				draw_circle(c + Vector2(0, -1) * u, 5 * u, Color(0.4, 0.2, 0.08))
				draw_circle(c + Vector2(0, -1) * u, 3 * u, Color(1, 0.85, 0.4))
		"heavenSplitter", "judgement":
			var bolt := PackedVector2Array([c + Vector2(3, -15) * u, c + Vector2(-5, 1) * u, c + Vector2(1, 1) * u, c + Vector2(-4, 15) * u, c + Vector2(7, -3) * u, c + Vector2(1, -3) * u])
			draw_colored_polygon(bolt, Color(1.0, 0.95, 0.55) if key == "heavenSplitter" else Color(0.75, 0.9, 1.0))
			draw_polyline(bolt + PackedVector2Array([bolt[0]]), ink, 1.4 * u, true)
			if key == "judgement":
				for i in 8:
					var a := i * TAU / 8.0
					draw_line(c + Vector2(cos(a), sin(a)) * 15 * u, c + Vector2(cos(a), sin(a)) * 18 * u, Color(1, 0.9, 0.5), 1.5 * u)
		"shieldBash":
			draw_circle(c + Vector2(-3, 0) * u, 11 * u, ink)
			draw_circle(c + Vector2(-3, 0) * u, 9.5 * u, Color(0.7, 0.5, 0.28))
			draw_circle(c + Vector2(-3, 0) * u, 3 * u, Color(0.85, 0.85, 0.85))
			for i in 3:
				var y := -7.0 + i * 7.0
				draw_line(c + Vector2(10, y) * u, c + Vector2(17, y * 1.4) * u, hi, 2 * u)
		"cleave":
			_arc_slash(c + Vector2(0, 10) * u, 16 * u, PI * 1.1, PI * 1.9, hi, u)
			_arc_slash(c + Vector2(0, 16) * u, 15 * u, PI * 1.2, PI * 1.8, Color(1, 0.7, 0.4), u * 0.7)
		"piercingShot", "phoenixArrow":
			var a0 := c + Vector2(-13, 13) * u
			var a1 := c + Vector2(12, -12) * u
			if key == "phoenixArrow":
				for i in 3:
					var off := Vector2(-4 - i * 3, -4 + i * 3) * u
					draw_colored_polygon(PackedVector2Array([c + off + Vector2(-2, 0) * u, c + off + Vector2(-12, -6 + i * 2) * u, c + off + Vector2(-6, 4) * u]), Color(1.0, 0.45 + i * 0.15, 0.1))
			_arrow(a0, a1, hi, ink, u)
			if key == "piercingShot":
				for i in 3:
					draw_line(c + Vector2(-16 + i * 3, 2 + i * 4) * u, c + Vector2(-8 + i * 3, -6 + i * 4) * u, Color(1, 1, 1, 0.5), 1.0 * u)
		"arrowRain":
			for i in 4:
				var x := (-12 + i * 8) * u
				var y0 := (-14 + (i % 2) * 6) * u
				_arrow(c + Vector2(x - 3 * u, y0), c + Vector2(x + 2 * u, y0 + 20 * u), hi, ink, u * 0.7)
		"hawkEye":
			var eye := PackedVector2Array()
			for i in 17:
				var t := float(i) / 16.0
				eye.append(c + Vector2(lerpf(-15, 15, t), -sin(t * PI) * 8) * u)
			for i in range(15, 0, -1):
				var t := float(i) / 16.0
				eye.append(c + Vector2(lerpf(-15, 15, t), sin(t * PI) * 8) * u)
			draw_colored_polygon(eye, hi)
			draw_polyline(eye + PackedVector2Array([eye[0]]), ink, 1.6 * u, true)
			draw_circle(c, 6 * u, Color(0.85, 0.55, 0.1))
			draw_circle(c, 3 * u, ink)
			draw_circle(c + Vector2(-1.5, -1.5) * u, 1.2 * u, Color.WHITE)
		"attack":
			for sgn in [-1.0, 1.0]:
				var p0 := c + Vector2(-12 * sgn, 12) * u
				var p1 := c + Vector2(11 * sgn, -11) * u
				draw_line(p0, p1, ink, 4.5 * u)
				draw_line(p0, p1, Color(0.9, 0.92, 0.95), 2.5 * u)
				var g := p0.lerp(p1, 0.22)
				var nrm := (p1 - p0).normalized().orthogonal()
				draw_line(g - nrm * 5 * u, g + nrm * 5 * u, Color(0.85, 0.65, 0.25), 2.5 * u)
		_:
			draw_circle(c, 10 * u, hi)
	# inner bevel
	draw_rect(Rect2(Vector2.ONE, s - Vector2(2, 2)), Color(1, 1, 1, 0.16), false, 1.0)


func _arc_slash(centre: Vector2, r: float, a0: float, a1: float, col: Color, u: float) -> void:
	var pts := PackedVector2Array()
	var n := 18
	for i in n + 1:
		var t := float(i) / n
		var a := lerpf(a0, a1, t)
		pts.append(centre + Vector2(cos(a), sin(a)) * (r + sin(t * PI) * 2.5 * u))
	for i in range(n, -1, -1):
		var t := float(i) / n
		var a := lerpf(a0, a1, t)
		pts.append(centre + Vector2(cos(a), sin(a)) * (r - sin(t * PI) * 2.5 * u))
	draw_colored_polygon(pts, col)


func _petal(c: Vector2, a: float, length: float, width: float, col: Color, ink: Color) -> void:
	var d := Vector2(cos(a), sin(a))
	var n := d.orthogonal()
	var pts := PackedVector2Array([c + d * 3.0, c + d * length * 0.5 + n * width, c + d * length, c + d * length * 0.5 - n * width])
	draw_colored_polygon(pts, col)
	draw_polyline(pts + PackedVector2Array([pts[0]]), ink, 1.0, true)


func _arrow(a: Vector2, b: Vector2, col: Color, ink: Color, u: float) -> void:
	var d := (b - a).normalized()
	var n := d.orthogonal()
	draw_line(a, b - d * 4 * u, ink, 3.4 * u)
	draw_line(a, b - d * 4 * u, Color(0.75, 0.55, 0.3), 1.8 * u)
	var head := PackedVector2Array([b, b - d * 7 * u + n * 4 * u, b - d * 7 * u - n * 4 * u])
	draw_colored_polygon(head, col)
	draw_polyline(head + PackedVector2Array([head[0]]), ink, 1.0 * u, true)
	for k in [-1.0, 1.0]:
		draw_line(a + d * 2 * u, a - d * 2 * u + n * 4 * u * k, Color(0.95, 0.35, 0.25), 1.8 * u)
