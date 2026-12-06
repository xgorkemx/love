class_name WorldMapArt
extends SubViewport
## Renders the illustrated world map once into a texture: the shader base
## (terrain colours, contours, water, parchment) plus ink-drawn mountains,
## trees, dunes, roads, the bridge, the city, labels, a compass and a frame.
## Everything is derived from the live terrain data; the art is original.

const S := 2048

var terrain: Terrain
var labels := []          # [text, Vector2(world x, z), size, colour]
var zones := []           # [text, Vector2(world x, z)]


func build(t: Terrain, zone_list: Array) -> void:
	terrain = t
	zones = zone_list
	size = Vector2i(S, S)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	transparent_bg = false
	disable_3d = true
	var base := ColorRect.new()
	base.size = Vector2(S, S)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/map_paper.gdshader")
	var himg := Image.create_from_data(Terrain.N, Terrain.N, false, Image.FORMAT_RF, t.heights.to_byte_array())
	mat.set_shader_parameter("height_tex", ImageTexture.create_from_image(himg))
	mat.set_shader_parameter("control_a", ImageTexture.create_from_image(t.control_a))
	mat.set_shader_parameter("control_b", ImageTexture.create_from_image(t.control_b))
	var nz := FastNoiseLite.new()
	nz.frequency = 0.02
	nz.fractal_octaves = 5
	var nt := NoiseTexture2D.new()
	nt.width = 512
	nt.height = 512
	nt.seamless = true
	nt.noise = nz
	mat.set_shader_parameter("paper_noise", nt)
	mat.set_shader_parameter("water_level", Terrain.RIVER_Y)
	mat.set_shader_parameter("texel", 1.0 / Terrain.N)
	base.material = mat
	add_child(base)
	var ink := Control.new()
	ink.size = Vector2(S, S)
	ink.draw.connect(_draw_ink.bind(ink))
	add_child(ink)


static func to_px(x: float, z: float) -> Vector2:
	return Vector2((x + Terrain.HALF) / Terrain.SIZE * S, (z + Terrain.HALF) / Terrain.SIZE * S)


static func to_uv(x: float, z: float) -> Vector2:
	return Vector2((x + Terrain.HALF) / Terrain.SIZE, (z + Terrain.HALF) / Terrain.SIZE)


# ------------------------------------------------------------------ ink layer
const INK := Color(0.24, 0.15, 0.08)
const INK_SOFT := Color(0.24, 0.15, 0.08, 0.55)


func _draw_ink(c: Control) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2024
	_roads(c)
	_bridges(c)
	var glyphs := []       # [y, kind, pos, scale]
	var step := 22.0
	var x := -Terrain.HALF + 12.0
	while x < Terrain.HALF - 12.0:
		var z := -Terrain.HALF + 12.0
		while z < Terrain.HALF - 12.0:
			var px := x + rng.randf_range(-8, 8)
			var pz := z + rng.randf_range(-8, 8)
			z += step
			if maxf(absf(px), absf(pz)) < Terrain.CITY_HALF + 10.0:
				continue
			var h := terrain.height_at(px, pz)
			if h < Terrain.RIVER_Y + 0.5:
				continue
			var layer := terrain.layer_at(px, pz)
			var p := to_px(px, pz)
			if h > 34.0:
				var sc := clampf((h - 30.0) / 70.0, 0.35, 1.25) * rng.randf_range(0.85, 1.15)
				if rng.randf() < 0.85:
					glyphs.append([p.y, "mount", p, sc])
			elif layer == 7 and rng.randf() < 0.75:
				glyphs.append([p.y, "pine", p, rng.randf_range(0.8, 1.1)])
			elif (layer == 0 or layer == 1) and rng.randf() < 0.12 and Terrain.line_dist(Vector2(px, pz), Terrain.RIVER) < 90.0:
				glyphs.append([p.y, "tree", p, rng.randf_range(0.8, 1.1)])
			elif layer == 2 and rng.randf() < 0.35:
				glyphs.append([p.y, "dune", p, rng.randf_range(0.8, 1.3)])
		x += step
	glyphs.sort_custom(func(a, b): return a[0] < b[0])
	for g in glyphs:
		match g[1]:
			"mount": _mountain(c, g[2], g[3], rng)
			"pine": _pine(c, g[2], g[3])
			"tree": _tree(c, g[2], g[3])
			"dune": _dune(c, g[2], g[3])
	_city(c)
	_compass(c, Vector2(S - 210, S - 230))
	_frame(c)


func _mountain(c: Control, p: Vector2, sc: float, rng: RandomNumberGenerator) -> void:
	var w := 34.0 * sc
	var h := 40.0 * sc
	var peak := p + Vector2(rng.randf_range(-4, 4) * sc, -h)
	var left := p + Vector2(-w, 0)
	var right := p + Vector2(w, 0)
	var mid := p + Vector2(rng.randf_range(-3, 3) * sc, 0)
	var shoulder_l := left.lerp(peak, 0.55) + Vector2(-3, 2) * sc
	var shoulder_r := right.lerp(peak, 0.5) + Vector2(4, 3) * sc
	# lit and shaded faces
	c.draw_colored_polygon(PackedVector2Array([left, shoulder_l, peak, mid]), Color(0.86, 0.76, 0.56))
	c.draw_colored_polygon(PackedVector2Array([mid, peak, shoulder_r, right]), Color(0.6, 0.48, 0.32))
	# hatching on the shaded side
	for k in 4:
		var t := 0.25 + k * 0.17
		var a := peak.lerp(right, t)
		var b := mid.lerp(right, t * 0.9)
		c.draw_line(a, a.lerp(b, 0.55), INK_SOFT, 1.2)
	# snow cap on the tall ones
	if sc > 0.95:
		c.draw_colored_polygon(PackedVector2Array([peak, peak.lerp(shoulder_l, 0.35), peak + Vector2(0, h * 0.22), peak.lerp(shoulder_r, 0.35)]), Color(0.97, 0.95, 0.9))
	c.draw_polyline(PackedVector2Array([left, shoulder_l, peak, shoulder_r, right]), INK, 2.0, true)
	c.draw_line(peak, mid + Vector2(0, -h * 0.15), INK_SOFT, 1.2)


func _pine(c: Control, p: Vector2, sc: float) -> void:
	var h := 22.0 * sc
	for k in 3:
		var y := p.y - k * h * 0.28
		var w := (10.0 - k * 2.5) * sc
		var tri := PackedVector2Array([Vector2(p.x - w, y), Vector2(p.x, y - h * 0.45), Vector2(p.x + w, y)])
		c.draw_colored_polygon(tri, Color(0.3, 0.42, 0.24))
		c.draw_polyline(PackedVector2Array([tri[0], tri[1], tri[2], tri[0]]), INK, 1.3, true)
	c.draw_line(p, p + Vector2(0, 5 * sc), INK, 2.0)


func _tree(c: Control, p: Vector2, sc: float) -> void:
	c.draw_line(p, p + Vector2(0, 7 * sc), INK, 2.0)
	c.draw_circle(p + Vector2(0, -4) * sc, 9 * sc, Color(0.45, 0.56, 0.3))
	c.draw_circle(p + Vector2(-3, -7) * sc, 4 * sc, Color(0.58, 0.68, 0.38))
	c.draw_arc(p + Vector2(0, -4) * sc, 9 * sc, 0, TAU, 20, INK, 1.4, true)


func _dune(c: Control, p: Vector2, sc: float) -> void:
	var pts := PackedVector2Array()
	for k in 9:
		var t := k / 8.0
		pts.append(p + Vector2((t - 0.5) * 30 * sc, -sin(t * PI) * 8 * sc))
	c.draw_polyline(pts, Color(0.55, 0.4, 0.22, 0.8), 1.6, true)
	c.draw_line(pts[4], pts[4] + Vector2(6, 6) * sc, Color(0.55, 0.4, 0.22, 0.5), 1.2)


func _roads(c: Control) -> void:
	for r: Array in Terrain.ROADS:
		var pts := PackedVector2Array()
		for i in r.size() - 1:
			var a: Vector2 = r[i]
			var b: Vector2 = r[i + 1]
			var n := int(a.distance_to(b) / 8.0)
			for k in n:
				var q := a.lerp(b, float(k) / n)
				pts.append(to_px(q.x, q.y))
		pts.append(to_px(r[-1].x, r[-1].y))
		c.draw_polyline(pts, Color(0.93, 0.86, 0.68), 7.0, true)
		# dashed ink edges
		for k in range(0, pts.size() - 1, 2):
			c.draw_line(pts[k], pts[k + 1], INK_SOFT, 1.6, true)


func _bridges(c: Control) -> void:
	for road: Array in Terrain.ROADS:
		for i in road.size() - 1:
			for j in Terrain.RIVER.size() - 1:
				var hit = Geometry2D.segment_intersects_segment(road[i], road[i + 1], Terrain.RIVER[j], Terrain.RIVER[j + 1])
				if hit == null:
					continue
				var d: Vector2 = (road[i + 1] - road[i]).normalized()
				var p := to_px(hit.x, hit.y)
				var a := p - d * 34
				var b := p + d * 34
				var sd := Vector2(-d.y, d.x) * 7
				c.draw_colored_polygon(PackedVector2Array([a - sd, b - sd, b + sd, a + sd]), Color(0.6, 0.38, 0.2))
				c.draw_line(a - sd, b - sd, INK, 2.0)
				c.draw_line(a + sd, b + sd, INK, 2.0)
				for k in 7:
					var q := a.lerp(b, k / 6.0)
					c.draw_line(q - sd, q + sd, INK_SOFT, 1.2)


func _city(c: Control) -> void:
	var hw := (Terrain.CITY_HALF - 8.0) / Terrain.SIZE * S
	var ctr := to_px(0, 0)
	var r := Rect2(ctr - Vector2(hw, hw), Vector2(hw, hw) * 2)
	c.draw_rect(r, Color(0.84, 0.74, 0.56))
	# streets
	c.draw_line(ctr - Vector2(hw, 0), ctr + Vector2(hw, 0), Color(0.93, 0.86, 0.7), 10)
	c.draw_line(ctr - Vector2(0, hw), ctr + Vector2(0, hw), Color(0.93, 0.86, 0.7), 10)
	# house blocks
	for qx in [-1, 1]:
		for qz in [-1, 1]:
			for a in [0.42, 0.7]:
				for b in [0.42, 0.7]:
					var p := ctr + Vector2(qx * a * hw, qz * b * hw)
					c.draw_rect(Rect2(p - Vector2(13, 9), Vector2(26, 18)), Color(0.55, 0.18, 0.12))
					c.draw_rect(Rect2(p - Vector2(13, 9), Vector2(26, 18)), INK, false, 1.2)
	# walls
	c.draw_rect(r, INK, false, 6.0)
	c.draw_rect(r.grow(-4), Color(0.7, 0.6, 0.45), false, 2.0)
	for s in [Vector2(0, -hw), Vector2(0, hw), Vector2(hw, 0), Vector2(-hw, 0)]:
		c.draw_rect(Rect2(ctr + s - Vector2(14, 14), Vector2(28, 28)), Color(0.55, 0.18, 0.12))
		c.draw_rect(Rect2(ctr + s - Vector2(14, 14), Vector2(28, 28)), INK, false, 2.0)
	for sx in [-1, 1]:
		for sz in [-1, 1]:
			c.draw_circle(ctr + Vector2(sx * hw, sz * hw), 10, Color(0.62, 0.5, 0.36))
			c.draw_arc(ctr + Vector2(sx * hw, sz * hw), 10, 0, TAU, 16, INK, 2.0)
	# the palace: a little pagoda emblem in the north of the plaza
	var pal := ctr + Vector2(0, -0.55 * hw)
	_pagoda(c, pal, 1.6)
	c.draw_circle(ctr, 14, Color(0.75, 0.66, 0.5))
	c.draw_arc(ctr, 14, 0, TAU, 20, INK, 2.0)


func _pagoda(c: Control, p: Vector2, sc: float) -> void:
	for k in 3:
		var y := p.y - k * 14 * sc
		var w := (26 - k * 6) * sc
		var roof := PackedVector2Array([Vector2(p.x - w - 6 * sc, y - 2 * sc), Vector2(p.x - w * 0.6, y - 10 * sc), Vector2(p.x + w * 0.6, y - 10 * sc), Vector2(p.x + w + 6 * sc, y - 2 * sc), Vector2(p.x + w, y)])
		c.draw_rect(Rect2(Vector2(p.x - w * 0.7, y), Vector2(w * 1.4, 8 * sc)), Color(0.66, 0.16, 0.1))
		c.draw_colored_polygon(roof + PackedVector2Array([Vector2(p.x - w, y)]), Color(0.22, 0.3, 0.26))
		c.draw_polyline(roof + PackedVector2Array([Vector2(p.x - w, y), roof[0]]), INK, 1.6, true)
	c.draw_line(Vector2(p.x, p.y - 42 * sc), Vector2(p.x, p.y - 52 * sc), INK, 2.0)


func _label(c: Control, text: String, p: Vector2, fs: int, col: Color, f: Font) -> void:
	var w := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var pos := p - Vector2(w / 2.0, -fs * 0.35)
	c.draw_string_outline(f, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, maxi(4, fs / 4), Color(0.95, 0.88, 0.7, 0.85))
	c.draw_string(f, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


const REGIONS := [["Pinewind Heights", Vector2(0, -430), 58], ["Singing Dunes", Vector2(-440, -40), 58],
	["Eastern Meadows", Vector2(220, 300), 52], ["Jade River", Vector2(410, -250), 48],
	["Bandit Road", Vector2(-90, 470), 44], ["Dunhuang Outskirts", Vector2(-220, 240), 40]]


## Labels are drawn live on top of the map (screen-sized), not baked into the
## texture, so the minimap stays clean. `view` is where the whole map is drawn.
func draw_labels(c: Control, view: Rect2, clip: Rect2) -> void:
	var title: Font = UI.title_font if UI.title_font else ThemeDB.fallback_font
	var body: Font = UI.body_font if UI.body_font else ThemeDB.fallback_font
	var k := view.size.x / S
	var items := [["Dunhuang Gate", Vector2(0, Terrain.CITY_HALF + 26), 60, Color(0.5, 0.1, 0.06), title]]
	for l in REGIONS:
		items.append([l[0], l[1], l[2], INK, title])
	for z in zones:
		items.append([z[0], z[1], 30, Color(0.45, 0.12, 0.08), body])
	for it in items:
		var wp: Vector2 = it[1]
		var p := view.position + to_px(wp.x, wp.y) * k
		if clip.has_point(p):
			_label(c, it[0], p, maxi(11, int(it[2] * k * 1.1)), it[3], it[4])


func _compass(c: Control, p: Vector2) -> void:
	var f: Font = UI.title_font if UI.title_font else ThemeDB.fallback_font
	c.draw_circle(p, 92, Color(0.9, 0.82, 0.62, 0.85))
	c.draw_arc(p, 92, 0, TAU, 48, INK, 3.0, true)
	c.draw_arc(p, 80, 0, TAU, 48, INK_SOFT, 1.5, true)
	for k in 8:
		var a := k * TAU / 8.0 - PI / 2.0
		var long := 78.0 if k % 2 == 0 else 46.0
		var tip := p + Vector2(cos(a), sin(a)) * long
		var l := p + Vector2(cos(a - 0.25), sin(a - 0.25)) * 14.0
		var r := p + Vector2(cos(a + 0.25), sin(a + 0.25)) * 14.0
		c.draw_colored_polygon(PackedVector2Array([p, l, tip]), Color(0.55, 0.14, 0.08) if k == 0 else Color(0.85, 0.76, 0.55))
		c.draw_colored_polygon(PackedVector2Array([p, tip, r]), INK if k == 0 else Color(0.55, 0.45, 0.3))
		c.draw_polyline(PackedVector2Array([l, tip, r]), INK, 1.4, true)
	for d in [["N", Vector2(0, -1)], ["E", Vector2(1, 0)], ["S", Vector2(0, 1)], ["W", Vector2(-1, 0)]]:
		var q: Vector2 = p + d[1] * 112.0
		_label(c, d[0], q, 34, INK, f)


func _frame(c: Control) -> void:
	c.draw_rect(Rect2(Vector2(14, 14), Vector2(S - 28, S - 28)), INK, false, 6.0)
	c.draw_rect(Rect2(Vector2(26, 26), Vector2(S - 52, S - 52)), Color(0.5, 0.32, 0.15), false, 2.0)
	# title cartouche
	var f: Font = UI.title_font if UI.title_font else ThemeDB.fallback_font
	var r := Rect2(Vector2(S / 2.0 - 330, 46), Vector2(660, 92))
	c.draw_rect(r, Color(0.88, 0.79, 0.58))
	c.draw_rect(r, INK, false, 3.0)
	c.draw_rect(r.grow(-8), Color(0.5, 0.32, 0.15), false, 1.5)
	_label(c, "The Jade Frontier", Vector2(S / 2.0, 82), 50, Color(0.45, 0.1, 0.06), f)
	# scale bar: 100 m
	var px100 := 100.0 / Terrain.SIZE * S
	var o := Vector2(90, S - 110)
	for k in 4:
		c.draw_rect(Rect2(o + Vector2(k * px100 / 2.0, 0), Vector2(px100 / 2.0, 12)), INK if k % 2 == 0 else Color(0.92, 0.85, 0.66))
	c.draw_rect(Rect2(o, Vector2(px100 * 2.0, 12)), INK, false, 2.0)
	var bf: Font = UI.body_font if UI.body_font else ThemeDB.fallback_font
	c.draw_string(bf, o + Vector2(0, 42), "0", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, INK)
	c.draw_string(bf, o + Vector2(px100 * 2.0 - 40, 42), "200 m", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, INK)
