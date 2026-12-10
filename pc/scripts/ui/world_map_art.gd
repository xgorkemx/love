class_name WorldMapArt
extends SubViewport
## Renders the illustrated world map once into a texture, shared by the M map
## and the minimap: the shader base (map_paper.gdshader: land colours, relief,
## contours, water, parchment) plus an ink layer drawn from the live world:
##  - mountains spaced by height (no grid), each with its own ridge line, lit
##    and shaded faces, hatching and snow on the high peaks;
##  - forests of round crowns and conifers, groves along the river, dunes
##    with slip faces, grass tufts;
##  - smooth roads with edges and the bridges over the river;
##  - the city from its real layout (City.footprints): every building's
##    footprint with a hipped roof in its own colour, the palace and the
##    caravanserai as courtyards, pagodas, pavilions, stalls and wells, the
##    avenues, the plaza, the canal and its bridges, the walls with
##    battlements, towers and gatehouses;
##  - a compass rose, a scale bar, a title cartouche and an ornamented frame.
## Labels are drawn live on top (draw_labels). The art is original.

## Texture size: about 4000 x 2420 px (1.9 px per metre) from the Medium
## preset up, 2660 x 1610 on Low (the land is 2112 m east-west, 1280 north-south).
static var SW := 2662
static var SH := 1613

var terrain: Terrain
var city: City
var zones := []           # [text, Vector2(world x, z)]
var outskirts: Outskirts
var city2: Constantinople
var K := 1.6              # pixels per metre
var u := 1.0              # stroke scale (1 at 2048 px)


func build(t: Terrain, zone_list: Array, c: City = null, o: Outskirts = null, c2: Constantinople = null) -> void:
	terrain = t
	city = c
	city2 = c2
	outskirts = o
	zones = zone_list
	var base_s := 3072.0 if Gfx.level() >= 1 else 2048.0
	K = base_s * 1.3 / Terrain.WIDTH
	SW = int(Terrain.WIDTH * K)
	SH = int(Terrain.DEPTH * K)
	u = base_s / 2048.0
	size = Vector2i(SW, SH)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	transparent_bg = false
	disable_3d = true
	var base := ColorRect.new()
	base.size = Vector2(SW, SH)
	var mat := ShaderMaterial.new()
	mat.shader = load("res://shaders/map_paper.gdshader")
	var himg := Image.create_from_data(Terrain.NX, Terrain.NZ, false, Image.FORMAT_RF, t.heights.to_byte_array())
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
	mat.set_shader_parameter("texel", Vector2(1.0 / Terrain.NX, 1.0 / Terrain.NZ))
	base.material = mat
	add_child(base)
	var ink := Control.new()
	ink.size = Vector2(SW, SH)
	ink.draw.connect(_draw_ink.bind(ink))
	add_child(ink)


static func to_px(x: float, z: float) -> Vector2:
	return Vector2((x - Terrain.X_MIN) / Terrain.WIDTH * SW, (z - Terrain.Z_MIN) / Terrain.DEPTH * SH)


static func to_uv(x: float, z: float) -> Vector2:
	return Vector2((x - Terrain.X_MIN) / Terrain.WIDTH, (z - Terrain.Z_MIN) / Terrain.DEPTH)


# ------------------------------------------------------------------ ink layer
const INK := Color(0.24, 0.15, 0.08)
const INK_SOFT := Color(0.24, 0.15, 0.08, 0.5)
const SHADOW := Color(0.2, 0.13, 0.06, 0.22)


func _draw_ink(c: Control) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2024
	_roads(c)
	_bridges(c)
	var glyphs := []                       # [base y, kind, pos, size, extra]
	_mountains(glyphs, rng)
	_vegetation(glyphs, rng)
	glyphs.sort_custom(func(a, b): return a[0] < b[0])
	for g in glyphs:
		match g[1]:
			"mount": _mountain(c, g[2], g[3], g[4], rng)
			"pine": _pine(c, g[2], g[3], rng)
			"tree": _tree(c, g[2], g[3])
			"dune": _dune(c, g[2], g[3])
			"tuft": _tuft(c, g[2], g[3])
	_outskirts(c)
	_city(c)
	_city2(c)
	_compass(c, Vector2(SW - 215 * u, SH - 235 * u))
	_frame(c)


## A filled polygon; skipped when it cannot be triangulated (a ridge
## folded over itself), instead of an engine error.
static func _poly(c: Control, pts: PackedVector2Array, col: Color) -> void:
	if pts.size() >= 3 and not Geometry2D.triangulate_polygon(pts).is_empty():
		c.draw_colored_polygon(pts, col)


func _in_city(x: float, z: float, margin: float) -> bool:
	return maxf(absf(x), absf(z)) < Terrain.CITY_HALF + margin


func _near_road(x: float, z: float, d: float) -> bool:
	for r: Array in Terrain.ROADS:
		if Terrain.line_dist(Vector2(x, z), r) < d:
			return true
	return false


## Peaks: candidates on a loose jittered grid, the highest first, each keeping
## a clear space that grows with its size, so big peaks stand alone and the
## foothills fill in between (no rows of equal triangles).
func _mountains(glyphs: Array, rng: RandomNumberGenerator) -> void:
	var cands := []
	var step := 11.0
	var x := Terrain.X_MIN + 6.0
	while x < Terrain.X_MAX - 6.0:
		var z := Terrain.Z_MIN + 6.0
		while z < Terrain.Z_MAX - 6.0:
			var px := x + rng.randf_range(-5, 5)
			var pz := z + rng.randf_range(-5, 5)
			z += step
			var h := terrain.height_at(px, pz)
			if h > 30.0 and not _in_city(px, pz, 40.0) and not Sites.clear_at(px, pz):
				cands.append([h + rng.randf_range(0, 8), px, pz])
		x += step
	cands.sort_custom(func(a, b): return a[0] > b[0])
	var cell := 30.0
	var grid := {}
	for cd in cands:
		var h: float = cd[0]
		var sc := clampf((h - 26.0) / 85.0, 0.3, 1.4)
		var r := 9.0 + sc * 20.0                      # metres of clear space
		var key := Vector2i(floori(cd[1] / cell), floori(cd[2] / cell))
		var ok := true
		for gx in range(key.x - 2, key.x + 3):
			for gz in range(key.y - 2, key.y + 3):
				for o in grid.get(Vector2i(gx, gz), []):
					if Vector2(cd[1], cd[2]).distance_to(Vector2(o[0], o[1])) < (r + o[2]) * 0.6:
						ok = false
						break
				if not ok:
					break
			if not ok:
				break
		if not ok:
			continue
		if not grid.has(key):
			grid[key] = []
		grid[key].append([cd[1], cd[2], r])
		var p := to_px(cd[1], cd[2])
		glyphs.append([p.y, "mount", p, sc, h])


func _vegetation(glyphs: Array, rng: RandomNumberGenerator) -> void:
	var grove := FastNoiseLite.new()
	grove.seed = 77
	grove.frequency = 0.012
	var step := 7.5
	var x := Terrain.X_MIN + 8.0
	while x < Terrain.X_MAX - 8.0:
		var z := Terrain.Z_MIN + 8.0
		while z < Terrain.Z_MAX - 8.0:
			var px := x + rng.randf_range(-3.2, 3.2)
			var pz := z + rng.randf_range(-3.2, 3.2)
			z += step
			if _in_city(px, pz, 6.0) or Sites.clear_at(px, pz):
				continue
			var h := terrain.height_at(px, pz)
			if h < Terrain.RIVER_Y + 0.6 or h > 75.0:
				continue
			var layer := terrain.layer_at(px, pz)
			var p := to_px(px, pz)
			var roll := rng.randf()
			if layer == 7:
				if _near_road(px, pz, 6.0):
					continue
				if h > 22.0 or roll < 0.3:
					glyphs.append([p.y, "pine", p, rng.randf_range(0.8, 1.15), 0])
				elif roll < 0.85:
					glyphs.append([p.y, "tree", p, rng.randf_range(0.85, 1.2), 0])
			elif layer == 0 or layer == 1:
				var g := grove.get_noise_2d(px, pz)
				var river := Terrain.water_dist(Vector2(px, pz))
				var dens := smoothstep(0.25, 0.55, g) * 0.6 + (0.14 if river < 70.0 else 0.0)
				if roll < dens and not _near_road(px, pz, 6.0):
					glyphs.append([p.y, "tree", p, rng.randf_range(0.75, 1.1), 0])
				elif roll > 0.985:
					glyphs.append([p.y, "tuft", p, rng.randf_range(0.8, 1.2), 0])
			elif layer == 2 and fmod(absf(px * 0.37 + pz * 0.11), 3.0) < 0.6 and roll < 0.22:
				glyphs.append([p.y, "dune", p, rng.randf_range(0.8, 1.35), 0])
		x += step


func _mountain(c: Control, p: Vector2, sc: float, h: float, rng: RandomNumberGenerator) -> void:
	var w := (12.0 + sc * 22.0) * K * 0.85
	var ht := w * rng.randf_range(0.85, 1.2) * (0.8 + sc * 0.25)
	var peak := p + Vector2(rng.randf_range(-0.15, 0.15) * w, -ht)
	var left := p + Vector2(-w, 0)
	var right := p + Vector2(w * rng.randf_range(0.9, 1.1), 0)
	# ridge lines: a few knees on each side, so no two peaks are the same
	var lr := PackedVector2Array([left])
	for t in [0.38, 0.7]:
		lr.append(left.lerp(peak, t) + Vector2(rng.randf_range(-0.12, 0.08) * w, rng.randf_range(-0.06, 0.1) * ht))
	var rr := PackedVector2Array()
	for t in [0.32, 0.66]:
		rr.append(peak.lerp(right, t) + Vector2(rng.randf_range(-0.06, 0.12) * w, rng.randf_range(-0.12, 0.04) * ht))
	var foot := p + Vector2(rng.randf_range(0.05, 0.3) * w, 0)
	var grey := smoothstep(60.0, 150.0, h)
	var lit := Color(0.86, 0.77, 0.6).lerp(Color(0.8, 0.77, 0.71), grey)
	var dark := Color(0.56, 0.44, 0.31).lerp(Color(0.5, 0.48, 0.46), grey)
	# soft ground shadow to the south-east
	var sh := PackedVector2Array()
	for k in 14:
		var a := k * TAU / 14.0
		sh.append(p + Vector2(w * 0.3, -ht * 0.02) + Vector2(cos(a) * w * 1.05, sin(a) * ht * 0.16))
	_poly(c, sh, SHADOW)
	var lit_face := PackedVector2Array(lr)
	lit_face.append(peak)
	lit_face.append(foot)
	var dark_face := PackedVector2Array([peak])
	dark_face.append_array(rr)
	dark_face.append(right)
	dark_face.append(foot)
	_poly(c, lit_face, lit)
	_poly(c, dark_face, dark)
	# hatching down the shaded face
	var n := 3 + int(sc * 4.0)
	for k in n:
		var t := (k + 1.0) / (n + 1.0)
		var a := peak.lerp(right, t)
		var b := a.lerp(foot.lerp(right, t), 0.45)
		c.draw_line(a, b, INK_SOFT, 1.1 * u, true)
	# snow on the high peaks, with a ragged lower edge
	if h > 125.0:
		var sl := peak.lerp(lr[2], 0.32)
		var sr := peak.lerp(rr[0], 0.4)
		var snow := PackedVector2Array([sl])
		for k in 4:
			var t := (k + 0.5) / 4.0
			snow.append(sl.lerp(sr, t) + Vector2(0, (0.12 if k % 2 == 0 else -0.02) * ht))
		snow.append(sr)
		snow.append(peak)
		_poly(c, snow, Color(0.98, 0.97, 0.94))
		_poly(c, PackedVector2Array([peak, sr, snow[snow.size() - 3]]), Color(0.84, 0.86, 0.88))
	var out := PackedVector2Array(lr)
	out.append(peak)
	out.append_array(rr)
	out.append(right)
	c.draw_polyline(out, INK, 1.7 * u, true)
	c.draw_line(peak, peak.lerp(foot, 0.55), INK_SOFT, 1.2 * u, true)


func _pine(c: Control, p: Vector2, sc: float, rng: RandomNumberGenerator) -> void:
	var h := 9.0 * K * sc
	var w := 3.0 * K * sc
	_poly(c, _ellipse(p + Vector2(w * 0.6, 0), w * 1.2, w * 0.35, 10), SHADOW)
	var l := PackedVector2Array([p + Vector2(0, -h)])
	var r := PackedVector2Array([p + Vector2(0, -h)])
	for k in 3:
		var t := (k + 1) / 3.0
		var y := -h + h * 0.82 * t
		l.append(p + Vector2(-w * t * rng.randf_range(0.9, 1.1), y))
		l.append(p + Vector2(-w * t * 0.45, y - h * 0.06))
		r.append(p + Vector2(w * t * rng.randf_range(0.9, 1.1), y))
		r.append(p + Vector2(w * t * 0.45, y - h * 0.06))
	var base := p + Vector2(0, -h * 0.18)
	var lh := PackedVector2Array(l)
	lh.remove_at(lh.size() - 1)
	lh.append(base)
	var rh := PackedVector2Array(r)
	rh.remove_at(rh.size() - 1)
	rh.append(base)
	_poly(c, lh, Color(0.35, 0.47, 0.28))
	_poly(c, rh, Color(0.22, 0.33, 0.2))
	c.draw_line(base, p, INK, 1.4 * u)
	var out := PackedVector2Array(lh)
	out.remove_at(out.size() - 1)
	var rr := PackedVector2Array(rh)
	rr.remove_at(rr.size() - 1)
	rr.reverse()
	out.append_array(rr)
	c.draw_polyline(out, Color(INK, 0.8), 1.0 * u, true)


func _tree(c: Control, p: Vector2, sc: float) -> void:
	var r := 3.2 * K * sc
	var ctr := p + Vector2(0, -r * 0.9)
	_poly(c, _ellipse(p + Vector2(r * 0.5, -r * 0.1), r * 1.05, r * 0.45, 12), SHADOW)
	c.draw_line(p, ctr, INK, 1.3 * u)
	c.draw_circle(ctr, r, Color(0.33, 0.45, 0.25))
	c.draw_circle(ctr + Vector2(-r * 0.28, -r * 0.28), r * 0.62, Color(0.47, 0.58, 0.33))
	c.draw_circle(ctr + Vector2(-r * 0.4, -r * 0.42), r * 0.25, Color(0.6, 0.69, 0.42))
	c.draw_arc(ctr, r, -0.6, 2.4, 10, Color(INK, 0.75), 1.1 * u, true)


func _dune(c: Control, p: Vector2, sc: float) -> void:
	# a dune crest curving round to its horns (down-wind, east), with the
	# steep lee side in soft shadow below it
	var w := 13.0 * K * sc
	var crest := PackedVector2Array()
	for k in 13:
		var t := lerpf(-1.0, 1.0, k / 12.0)
		crest.append(p + Vector2(t * w * 0.55 + t * t * w * 0.35, t * w * 0.5 - (1.0 - t * t) * w * 0.12))
	var lee := PackedVector2Array(crest)
	for k in range(crest.size() - 1, -1, -1):
		var t := lerpf(-1.0, 1.0, k / 12.0)
		lee.append(crest[k] + Vector2(w * 0.18 * (1.0 - t * t), 0))
	_poly(c, lee, Color(0.55, 0.38, 0.2, 0.2))
	c.draw_polyline(crest, Color(0.52, 0.37, 0.2, 0.75), 1.2 * u, true)


func _tuft(c: Control, p: Vector2, sc: float) -> void:
	var s := 2.2 * K * sc
	for k in [-1, 0, 1]:
		c.draw_line(p, p + Vector2(k * s * 0.6, -s * (1.0 if k == 0 else 0.7)), Color(0.36, 0.4, 0.2, 0.7), 1.0 * u, true)


func _ellipse(ctr: Vector2, rx: float, ry: float, n: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	for k in n:
		var a := k * TAU / n
		out.append(ctr + Vector2(cos(a) * rx, sin(a) * ry))
	return out


## A polyline through `pts` smoothed with Catmull-Rom curves.
static func _smooth(pts: PackedVector2Array, sub := 8) -> PackedVector2Array:
	if pts.size() < 3:
		return pts
	var out := PackedVector2Array()
	for i in pts.size() - 1:
		var p0 := pts[maxi(i - 1, 0)]
		var p1 := pts[i]
		var p2 := pts[i + 1]
		var p3 := pts[mini(i + 2, pts.size() - 1)]
		for k in sub:
			var t := float(k) / sub
			var t2 := t * t
			var t3 := t2 * t
			out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
	out.append(pts[pts.size() - 1])
	return out


func _roads(c: Control) -> void:
	for r: Array in Terrain.ROADS:
		var pts := PackedVector2Array()
		for q: Vector2 in r:
			pts.append(to_px(q.x, q.y))
		pts = _smooth(pts, 12)
		c.draw_polyline(pts, Color(0.36, 0.25, 0.13, 0.55), (Terrain.ROAD_W + 2.4) * K, true)
		c.draw_polyline(pts, Color(0.9, 0.83, 0.65), Terrain.ROAD_W * K, true)
		c.draw_polyline(pts, Color(0.8, 0.7, 0.5, 0.6), Terrain.ROAD_W * K * 0.35, true)
		# wheel ruts: a dashed centre line
		var walked := 0.0
		for i in pts.size() - 1:
			walked += pts[i].distance_to(pts[i + 1])
			if fmod(walked, 18.0 * u) < 9.0 * u:
				c.draw_line(pts[i], pts[i + 1], INK_SOFT, 1.2 * u, true)


func _bridges(c: Control) -> void:
	# the region's bridges (Terrain.bridges()): timber on the river, stone
	# arches on the brooks, narrow footbridges on the field paths
	for br: Dictionary in Terrain.bridges():
		var d: Vector2 = br.dir
		var p := to_px(br.p.x, br.p.y)
		var kind := String(br.kind)
		var half: float = (21.0 if kind == "river" else float(br.span) * 0.5 + 1.0) * K
		var wide: float = {"river": 4.5, "stream": 4.0, "foot": 1.6}[kind] * K
		var deck: Color = {"river": Color(0.62, 0.42, 0.24), "stream": Color(0.72, 0.68, 0.6), "foot": Color(0.6, 0.44, 0.28)}[kind]
		var a := p - d * half
		var b := p + d * half
		var sd := Vector2(-d.y, d.x) * wide
		_poly(c, PackedVector2Array([a - sd * 1.3 + Vector2(3, 3) * u, b - sd * 1.3 + Vector2(3, 3) * u, b + sd * 1.3 + Vector2(3, 3) * u, a + sd * 1.3 + Vector2(3, 3) * u]), SHADOW)
		_poly(c, PackedVector2Array([a - sd, b - sd, b + sd, a + sd]), deck)
		var ticks := 15 if kind == "river" else (7 if kind == "foot" else 0)
		for k in ticks:
			var q := a.lerp(b, k / float(ticks - 1))
			c.draw_line(q - sd, q + sd, Color(INK, 0.45), 1.0 * u)
		if kind == "stream":                     # the arch, seen from above
			c.draw_line(p - sd * 1.25, p + sd * 1.25, Color(INK, 0.35), 1.0 * u)
		for s in [-1.0, 1.0]:
			c.draw_line(a + sd * s * 1.15, b + sd * s * 1.15, INK, (2.2 if kind != "foot" else 1.4) * u, true)


# ------------------------------------------------------------------ the city
const ROOF_COL := {"": Color(0.45, 0.49, 0.46), "red": Color(0.66, 0.22, 0.15), "jade": Color(0.27, 0.55, 0.44),
	"gold": Color(0.8, 0.62, 0.24), "blue": Color(0.3, 0.42, 0.62)}
## Roof colour of the buildings whose model has its own (not recoloured).
const KIND_ROOF := {"palace": "gold", "hall": "red", "temple": "red", "temple_jade": "jade", "pagoda": "red",
	"drum_tower": "red", "inn": "", "caravanserai": "", "gate_tower": "red", "pavilion": "jade"}
const STONE := Color(0.72, 0.66, 0.55)
const GROUND := Color(0.82, 0.76, 0.63)


## Rect (px) of a model `name` at (x, z) turned by `yaw` (quarter turns).
func _rect(name: String, x: float, z: float, yaw: float) -> Rect2:
	var sz: Array = Props.manifest()[name].size
	var f := Vector2(sz[0], sz[2])
	if absf(sin(yaw)) > 0.7:
		f = Vector2(f.y, f.x)
	return Rect2(to_px(x - f.x / 2.0, z - f.y / 2.0), f * K)


func _city(c: Control) -> void:
	var H := Terrain.CITY_HALF - 8.0
	var o := to_px(0, 0)
	var inner := Rect2(to_px(-H, -H), Vector2(H, H) * 2.0 * K)
	c.draw_rect(inner, GROUND)
	# quarters: slightly darker courtyards behind the streets
	c.draw_rect(inner.grow(-5.0 * K), Color(0.78, 0.71, 0.58))
	# avenues and plaza
	var av := 13.0 * K
	c.draw_rect(Rect2(Vector2(o.x - av, inner.position.y), Vector2(av * 2, inner.size.y)), Color(0.9, 0.85, 0.73))
	c.draw_rect(Rect2(Vector2(inner.position.x, o.y - av), Vector2(inner.size.x, av * 2)), Color(0.9, 0.85, 0.73))
	for s in [-1.0, 1.0]:
		c.draw_line(Vector2(o.x + s * av, inner.position.y), Vector2(o.x + s * av, inner.end.y), Color(INK, 0.35), 1.0 * u)
		c.draw_line(Vector2(inner.position.x, o.y + s * av), Vector2(inner.end.x, o.y + s * av), Color(INK, 0.35), 1.0 * u)
	var plaza := Rect2(to_px(-36, -36), Vector2(72, 72) * K)
	c.draw_rect(plaza, Color(0.92, 0.87, 0.76))
	c.draw_rect(plaza, Color(INK, 0.4), false, 1.2 * u)
	for rr in [30.0, 22.0]:
		c.draw_arc(o, rr * K, 0, TAU, 48, Color(INK, 0.25), 1.0 * u, true)
	# the canal and its three bridges
	var cz := Terrain.CANAL_Z
	var ch := Terrain.CANAL_HALF
	var canal := Rect2(to_px(-Terrain.CANAL_X, cz - ch), Vector2(Terrain.CANAL_X * 2.0, ch * 2.0) * K)
	c.draw_rect(canal, Color(0.36, 0.55, 0.57))
	c.draw_rect(canal.grow_individual(0, -ch * 0.55 * K, 0, -ch * 0.55 * K), Color(0.3, 0.48, 0.52))
	for s in [-1.0, 1.0]:
		var y := to_px(0, cz + s * ch).y
		c.draw_line(Vector2(canal.position.x, y), Vector2(canal.end.x, y), STONE.darkened(0.2), 2.2 * K)
		c.draw_line(Vector2(canal.position.x, y), Vector2(canal.end.x, y), INK, 1.0 * u)
	for bx: float in City.BRIDGES:
		var br := Rect2(to_px(bx - 3.5, cz - ch - 2.0), Vector2(7.0, ch * 2.0 + 4.0) * K)
		c.draw_rect(Rect2(br.position + Vector2(2, 2) * u, br.size), SHADOW)
		c.draw_rect(br, STONE)
		c.draw_rect(br, INK, false, 1.2 * u)
		c.draw_line(br.position + Vector2(br.size.x / 2, 0), br.position + Vector2(br.size.x / 2, br.size.y), Color(INK, 0.35), 1.0 * u)
	# buildings: all shadows, then all roofs
	var fps: Array = city.footprints if city else []
	for f in fps:
		var r := _rect(f[0], f[1], f[2], f[3])
		if f[0] in ["well", "paifang", "market_stall"]:
			continue
		c.draw_rect(Rect2(r.position + Vector2(2.0, 2.4) * K, r.size), SHADOW)
	for f in fps:
		_building(c, f[0], _rect(f[0], f[1], f[2], f[3]), String(f[4]), float(f[3]))
	if fps.is_empty():
		_building(c, "palace", _rect("palace", -80, -90, 0), "", 0.0)
		_building(c, "hall", _rect("hall", 0, -78, 0), "", 0.0)
	_walls(c, H)


func _roof_col(kind: String, roof: String) -> Color:
	if roof == "":
		roof = KIND_ROOF.get(kind, "")
	return ROOF_COL.get(roof, ROOF_COL[""])


## A hipped roof seen from above: ridge along the long side, lit north and
## west faces, shaded south and east faces.
func _roof(c: Control, r: Rect2, col: Color, outline := true) -> void:
	var lit := col.lightened(0.18)
	var dk := col.darkened(0.3)
	var x0 := r.position.x
	var y0 := r.position.y
	var x1 := r.end.x
	var y1 := r.end.y
	if r.size.x >= r.size.y:
		var hh := r.size.y / 2.0
		var cy := y0 + hh
		var a := Vector2(x0 + hh, cy)
		var b := Vector2(x1 - hh, cy)
		_poly(c, PackedVector2Array([Vector2(x0, y0), Vector2(x1, y0), b, a]), lit)
		_poly(c, PackedVector2Array([Vector2(x0, y1), a, b, Vector2(x1, y1)]), dk)
		_poly(c, PackedVector2Array([Vector2(x0, y0), a, Vector2(x0, y1)]), col)
		_poly(c, PackedVector2Array([Vector2(x1, y0), Vector2(x1, y1), b]), col.darkened(0.15))
		if outline:
			c.draw_line(a, b, Color(INK, 0.8), 1.1 * u)
			for q in [[x0, y0, a], [x0, y1, a], [x1, y0, b], [x1, y1, b]]:
				c.draw_line(Vector2(q[0], q[1]), q[2], Color(INK, 0.45), 0.9 * u, true)
	else:
		var hw := r.size.x / 2.0
		var cx := x0 + hw
		var a := Vector2(cx, y0 + hw)
		var b := Vector2(cx, y1 - hw)
		_poly(c, PackedVector2Array([Vector2(x0, y0), Vector2(x0, y1), b, a]), lit)
		_poly(c, PackedVector2Array([Vector2(x1, y0), a, b, Vector2(x1, y1)]), dk)
		_poly(c, PackedVector2Array([Vector2(x0, y0), Vector2(x1, y0), a]), col.lightened(0.08))
		_poly(c, PackedVector2Array([Vector2(x0, y1), b, Vector2(x1, y1)]), col.darkened(0.15))
		if outline:
			c.draw_line(a, b, Color(INK, 0.8), 1.1 * u)
			for q in [[x0, y0, a], [x1, y0, a], [x0, y1, b], [x1, y1, b]]:
				c.draw_line(Vector2(q[0], q[1]), q[2], Color(INK, 0.45), 0.9 * u, true)
	if outline:
		c.draw_rect(r, INK, false, 1.2 * u)


func _building(c: Control, kind: String, r: Rect2, roof: String, yaw: float) -> void:
	var col := _roof_col(kind, roof)
	match kind:
		"palace":
			# a walled compound: court, main hall, side halls, gate hall
			c.draw_rect(r, Color(0.86, 0.8, 0.68))
			c.draw_rect(r, STONE.darkened(0.25), false, 2.4 * K)
			c.draw_rect(r, INK, false, 1.2 * u)
			var w := r.size.x
			var h := r.size.y
			_roof(c, Rect2(r.position + Vector2(w * 0.22, h * 0.12), Vector2(w * 0.56, h * 0.3)), col)
			_roof(c, Rect2(r.position + Vector2(w * 0.08, h * 0.48), Vector2(w * 0.18, h * 0.38)), ROOF_COL["red"])
			_roof(c, Rect2(r.position + Vector2(w * 0.74, h * 0.48), Vector2(w * 0.18, h * 0.38)), ROOF_COL["red"])
			_roof(c, Rect2(r.position + Vector2(w * 0.36, h * 0.84), Vector2(w * 0.28, h * 0.12)), col)
			c.draw_line(r.position + Vector2(w / 2, h * 0.42), r.position + Vector2(w / 2, h * 0.84), Color(0.93, 0.88, 0.76), 3.0 * K)
		"caravanserai":
			# rooms round an open courtyard
			c.draw_rect(r, Color(0.8, 0.72, 0.56))
			var t := minf(r.size.x, r.size.y) * 0.22
			_roof(c, Rect2(r.position, Vector2(r.size.x, t)), col)
			_roof(c, Rect2(r.position + Vector2(0, r.size.y - t), Vector2(r.size.x, t)), col)
			_roof(c, Rect2(r.position + Vector2(0, t), Vector2(t, r.size.y - t * 2)), col)
			_roof(c, Rect2(r.position + Vector2(r.size.x - t, t), Vector2(t, r.size.y - t * 2)), col)
			c.draw_circle(r.get_center(), t * 0.35, Color(0.4, 0.58, 0.6))
			c.draw_arc(r.get_center(), t * 0.35, 0, TAU, 16, INK, 1.0 * u, true)
		"pagoda":
			var ctr := r.get_center()
			var rad := minf(r.size.x, r.size.y) * 0.5
			for k in 3:
				var rr := rad * (1.0 - k * 0.27)
				var oct := PackedVector2Array()
				for j in 8:
					var a := PI / 8.0 + j * TAU / 8.0
					oct.append(ctr + Vector2(cos(a), sin(a)) * rr)
				_poly(c, oct, col.lightened(k * 0.08))
				var line := PackedVector2Array(oct)
				line.append(oct[0])
				c.draw_polyline(line, INK, 1.1 * u, true)
			c.draw_circle(ctr, rad * 0.12, Color(0.85, 0.66, 0.24))
		"temple", "temple_jade", "hall", "drum_tower":
			_roof(c, r, col)
			_roof(c, r.grow(-minf(r.size.x, r.size.y) * 0.18), col.lightened(0.05))    # double eaves
		"paifang":
			c.draw_rect(r, Color(0.6, 0.16, 0.1))
			c.draw_rect(r, INK, false, 1.0 * u)
		"well":
			var ctr := r.get_center()
			c.draw_circle(ctr, r.size.x * 0.5, STONE)
			c.draw_circle(ctr, r.size.x * 0.3, Color(0.2, 0.3, 0.32))
			c.draw_arc(ctr, r.size.x * 0.5, 0, TAU, 12, INK, 1.0 * u, true)
		"market_stall":
			var stripes := 4
			var along_x := r.size.x >= r.size.y
			for k in stripes:
				var t := float(k) / stripes
				var sr := Rect2(r.position + (Vector2(r.size.x * t, 0) if along_x else Vector2(0, r.size.y * t)),
					Vector2(r.size.x / stripes, r.size.y) if along_x else Vector2(r.size.x, r.size.y / stripes))
				c.draw_rect(sr, Color(0.72, 0.25, 0.16) if k % 2 == 0 else Color(0.93, 0.86, 0.7))
			c.draw_rect(r, Color(INK, 0.7), false, 1.0 * u)
		"stage_dais":
			c.draw_rect(r, STONE)
			c.draw_rect(r.grow(-r.size.y * 0.18), STONE.lightened(0.12))
			c.draw_rect(r, INK, false, 1.2 * u)
		"shop_row":
			_roof(c, r, col)
			# three shops under one roof
			var along_x := r.size.x >= r.size.y
			for t in [1.0 / 3.0, 2.0 / 3.0]:
				if along_x:
					c.draw_line(r.position + Vector2(r.size.x * t, 0), r.position + Vector2(r.size.x * t, r.size.y), Color(INK, 0.55), 1.0 * u)
				else:
					c.draw_line(r.position + Vector2(0, r.size.y * t), r.position + Vector2(r.size.x, r.size.y * t), Color(INK, 0.55), 1.0 * u)
		_:
			_roof(c, r, col)


## Walls with battlements on the outside, round-cornered towers with roofs,
## and the four gatehouses over the avenues.
func _walls(c: Control, H: float) -> void:
	var t := 4.0
	var outer := Rect2(to_px(-H - t, -H - t), Vector2(H + t, H + t) * 2.0 * K)
	var inner := Rect2(to_px(-H + t, -H + t), Vector2(H - t, H - t) * 2.0 * K)
	c.draw_rect(Rect2(outer.position + Vector2(3, 3) * K, outer.size), SHADOW, false, t * 2.0 * K)
	c.draw_rect(outer.grow(-t * K), STONE, false, t * 2.0 * K)
	c.draw_rect(outer.grow(-t * K * 0.45), STONE.lightened(0.12), false, t * 0.6 * K)   # wall walk
	c.draw_rect(outer, INK, false, 2.0 * u)
	c.draw_rect(inner, INK, false, 1.2 * u)
	# battlements: merlons along the outer face
	var step := 3.2 * K
	var m := 1.2 * K
	var n := int(outer.size.x / step)
	for k in n:
		var a := outer.position.x + k * step + step * 0.25
		for y in [outer.position.y, outer.end.y - m]:
			c.draw_rect(Rect2(Vector2(a, y), Vector2(step * 0.5, m)), STONE.darkened(0.25))
		var b := outer.position.y + k * step + step * 0.25
		for x in [outer.position.x, outer.end.x - m]:
			c.draw_rect(Rect2(Vector2(x, b), Vector2(m, step * 0.5)), STONE.darkened(0.25))
	# towers
	var towers := []
	for sx in [-1, 1]:
		for sz in [-1, 1]:
			towers.append(Vector2(sx * H, sz * H))
	for s in [-1, 1]:
		towers.append_array([Vector2(s * 19.6, -H - 1.0), Vector2(s * 19.6, H + 1.0), Vector2(H + 1.0, s * 19.6), Vector2(-H - 1.0, s * 19.6)])
	for p: Vector2 in towers:
		var r := _rect("wall_tower", p.x, p.y, 0.0)
		c.draw_rect(Rect2(r.position + Vector2(2.5, 2.5) * K, r.size), SHADOW)
		c.draw_rect(r.grow(1.0 * K), STONE.darkened(0.1))
		_roof(c, r.grow(-0.5 * K), ROOF_COL[""])
	# gatehouses
	for g in [[0.0, -H, 0.0], [0.0, H, PI], [H, 0.0, PI / 2], [-H, 0.0, -PI / 2]]:
		var r := _rect("gate_tower", g[0], g[1], g[2])
		c.draw_rect(Rect2(r.position + Vector2(3, 3) * K, r.size), SHADOW)
		c.draw_rect(r, STONE.darkened(0.15))
		_roof(c, r.grow(-1.5 * K), ROOF_COL["red"])
		# the gate passage
		var along_z := absf(sin(float(g[2]))) < 0.7
		var way := Rect2(r.get_center() - (Vector2(3.0, r.size.y / K / 2.0 + 0.5) if along_z else Vector2(r.size.x / K / 2.0 + 0.5, 3.0)) * K,
			(Vector2(6.0, r.size.y / K + 1.0) if along_z else Vector2(r.size.x / K + 1.0, 6.0)) * K)
		c.draw_rect(way, Color(0.28, 0.2, 0.13, 0.55))


# ------------------------------------------------------------------ Constantinople
const LEAD := Color(0.52, 0.55, 0.58)
const TERRACOTTA := Color(0.72, 0.38, 0.24)
const MARBLE := Color(0.9, 0.88, 0.82)


func _city2(c: Control) -> void:
	var cx := Terrain.CITY2.x
	var cz := Terrain.CITY2.y
	var L := Constantinople.L
	var inner := Rect2(to_px(cx - L, cz - L), Vector2(L, L) * 2.0 * K)
	c.draw_rect(inner, GROUND)
	c.draw_rect(inner.grow(-6.0 * K), Color(0.8, 0.73, 0.6))
	# the streets and the plaza
	var paving := Color(0.9, 0.85, 0.73)
	for st in Constantinople.STREETS:
		var pts := PackedVector2Array()
		for q in st[0]:
			var p: Vector2 = q
			pts.append(to_px(cx + clampf(p.x, -L - 20.0, L + 20.0), cz + clampf(p.y, -L - 20.0, L + 20.0)))
		c.draw_polyline(pts, paving, float(st[1]) * 2.0 * K, true)
	var pr: Rect2 = Constantinople.PLAZA
	var plaza := Rect2(to_px(cx + pr.position.x, cz + pr.position.y), pr.size * K)
	c.draw_rect(plaza, Color(0.92, 0.87, 0.76))
	c.draw_rect(plaza, Color(INK, 0.4), false, 1.2 * u)
	var fps: Array = city2.footprints if city2 else []
	for f in fps:
		if f[0] in ["bazaar_stall", "obelisk", "graves"]:
			continue
		var r := _rect(f[0], f[1], f[2], f[3])
		c.draw_rect(Rect2(r.position + Vector2(2.0, 2.4) * K, r.size), SHADOW)
	for f in fps:
		_ottoman(c, String(f[0]), float(f[1]), float(f[2]), float(f[3]))


## One of Constantinople's buildings seen from above.
func _ottoman(c: Control, kind: String, x: float, z: float, yaw: float) -> void:
	var dome := func(lx: float, lz: float, r: float) -> void:
		var p := _at(x, z, yaw, lx, lz)
		c.draw_circle(p, r * K, LEAD)
		c.draw_circle(p - Vector2(r, r) * 0.3 * K, r * 0.45 * K, LEAD.lightened(0.25))
		c.draw_arc(p, r * K, 0, TAU, 24, Color(INK, 0.8), 1.0 * u, true)
	var minaret := func(lx: float, lz: float) -> void:
		var p := _at(x, z, yaw, lx, lz)
		c.draw_circle(p, 2.0 * K, MARBLE)
		c.draw_arc(p, 2.0 * K, 0, TAU, 12, INK, 1.0 * u, true)
	match kind:
		"grand_mosque":
			# hall (local z -14), court (local z +24), four minarets
			_quad(c, _corners(x - 14.0 * sin(yaw), z - 14.0 * cos(yaw), yaw, 42.0, 42.0), STONE, 1.2)
			_quad(c, _corners(x + 24.0 * sin(yaw), z + 24.0 * cos(yaw), yaw, 42.0, 34.0), MARBLE, 1.2)
			dome.call(0.0, -14.0, 14.5)
			for s in [-1.0, 1.0]:
				dome.call(0.0, -14.0 + s * 9.0, 9.3)
				for t in [-1.0, 1.0]:
					dome.call(s * 17.0, -14.0 + t * 17.0, 3.5)
			dome.call(0.0, 24.0, 3.0)
			for s in [-1.0, 1.0]:
				minaret.call(s * 23.6, 4.6)
				minaret.call(s * 23.6, 41.4)
		"small_mosque":
			_quad(c, _corners(x, z, yaw, 14.0, 14.0), STONE, 1.2)
			dome.call(0.0, 0.0, 6.2)
			minaret.call(9.4, -4.6)
		"hammam":
			_quad(c, _corners(x, z, yaw, 22.0, 18.0), STONE, 1.2)
			dome.call(0.0, -4.0, 4.8)
			dome.call(0.0, 5.0, 3.6)
		"bazaar":
			_quad(c, _corners(x, z, yaw, 48.0, 15.0), STONE, 1.2)
			for i in 8:
				dome.call(-24.0 + 48.0 * (i + 0.5) / 8.0, 0.0, 2.8)
		"han":
			_quad(c, _corners(x, z, yaw, 34.0, 34.0), STONE, 1.2)
			_quad(c, _corners(x, z, yaw, 15.0, 15.0), Color(0.86, 0.8, 0.68), 1.0)
			for s in 4:
				for i in 6:
					var t := -17.0 + 34.0 * (i + 0.5) / 6.0
					var lp: Vector2 = [Vector2(t, 3.5), Vector2(t, -3.5), Vector2(3.5, t), Vector2(-3.5, t)][s]
					var e: Vector2 = [Vector2(0, -17), Vector2(0, 17), Vector2(-17, 0), Vector2(17, 0)][s]
					dome.call(e.x + lp.x if s >= 2 else lp.x, e.y + lp.y if s < 2 else lp.y, 2.1)
		"round_tower":
			var p := to_px(x, z)
			c.draw_circle(p, 7.0 * K, STONE)
			c.draw_circle(p, 6.0 * K, LEAD)
			c.draw_arc(p, 7.0 * K, 0, TAU, 24, INK, 1.2 * u, true)
		"palace_gate":
			_quad(c, _corners(x, z, yaw, 17.0, 11.0), MARBLE, 1.2)
			for s in [-1.0, 1.0]:
				dome.call(s * 11.5, 0.0, 3.6)
		"cesme":
			_quad(c, _corners(x, z, yaw, 10.0, 10.0), LEAD, 1.0)
			dome.call(0.0, 0.0, 1.4)
		"obelisk":
			c.draw_rect(Rect2(to_px(x - 3.0, z - 3.0), Vector2(6.0, 6.0) * K), MARBLE)
			c.draw_circle(to_px(x, z), 1.3 * K, INK)
		"bazaar_stall":
			_quad(c, _corners(x, z, yaw, 3.6, 2.4), Color(0.62, 0.16, 0.12), 0.8)
		"graves":
			_quad(c, _corners(x, z, yaw, 12.0, 8.0), Color(0.6, 0.62, 0.5), 0.6)
		"land_wall", "outer_wall", "tower_sq", "tower_oct", "outer_tower":
			var r := _rect(kind, x, z, yaw)
			c.draw_rect(r, STONE.darkened(0.08 if kind.begins_with("tower") else 0.0))
			c.draw_rect(r, INK, false, 1.0 * u)
		"great_gate", "side_gate":
			var r := _rect(kind, x, z, yaw)
			c.draw_rect(r, MARBLE)
			c.draw_rect(r, INK, false, 1.4 * u)
			var hw := 4.0 if kind == "great_gate" else 2.6
			_quad(c, _corners(x, z, yaw, hw * 2.0, 18.0), Color(0.28, 0.2, 0.13, 0.55), 0.0)
		"shop_row":
			_roof(c, _rect(kind, x, z, yaw).grow(-0.3 * K), TERRACOTTA)
		_:
			# houses: a terracotta hipped roof
			_roof(c, _rect(kind, x, z, yaw).grow(-0.6 * K), TERRACOTTA)


# ------------------------------------------------------------------ the outskirts
const EARTH := Color(0.74, 0.6, 0.42)
const BONE := Color(0.9, 0.86, 0.74)
const HIDE := Color(0.66, 0.52, 0.36)
const WOOD := Color(0.45, 0.3, 0.18)


## Corners (px) of a w x d (metres) rectangle at (x, z) turned by `yaw`
## (the models' turn: local x runs to (cos, -sin), local z to (sin, cos)).
func _corners(x: float, z: float, yaw: float, w: float, d: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for q in [Vector2(-w, -d), Vector2(w, -d), Vector2(w, d), Vector2(-w, d)]:
		var lx: float = q.x * 0.5
		var lz: float = q.y * 0.5
		out.append(to_px(x + lx * cos(yaw) + lz * sin(yaw), z - lx * sin(yaw) + lz * cos(yaw)))
	return out


func _quad(c: Control, pts: PackedVector2Array, fill: Color, edge := 1.0) -> void:
	_poly(c, pts, fill)
	if edge > 0.0:
		var line := PackedVector2Array(pts)
		line.append(pts[0])
		c.draw_polyline(line, Color(INK, 0.8), edge * u, true)


## Point (px) at local (lx, lz) metres of a thing at (x, z) turned by `yaw`.
func _at(x: float, z: float, yaw: float, lx: float, lz: float) -> Vector2:
	return to_px(x + lx * cos(yaw) + lz * sin(yaw), z - lx * sin(yaw) + lz * cos(yaw))


func _outskirts(c: Control) -> void:
	if not outskirts:
		return
	# fields and pads first, then shadows, then everything standing
	for f in outskirts.footprints:
		if f[0] in ["field", "field_wheat"]:
			_field(c, f)
	for f in outskirts.footprints:
		var sz: Array = Props.manifest()[f[0]].size
		if f[0] in ["field", "field_wheat", "bones", "milestone", "signpost", "stone_lantern", "fence", "boat", "pier",
				"campfire", "arena_wall", "palm", "column_broken", "column_fallen", "standing_stone", "lantern_post", "banner"]:
			continue
		var sh := _corners(f[1] + 1.6, f[2] + 2.0, f[3], sz[0] * 0.9, sz[2] * 0.9)
		_poly(c, sh, SHADOW)
	for f in outskirts.footprints:
		_thing(c, f)


func _field(c: Control, f: Array) -> void:
	var sz: Array = Props.manifest()[f[0]].size
	var x: float = f[1]
	var z: float = f[2]
	var yaw: float = f[3]
	var wheat: bool = f[0] == "field_wheat"
	_quad(c, _corners(x, z, yaw, sz[0], sz[2]), Color(0.62, 0.5, 0.33), 0.8)
	var rows := 9
	for r in rows:
		var lz: float = -sz[2] * 0.42 + sz[2] * 0.84 * r / (rows - 1)
		c.draw_line(_at(x, z, yaw, -sz[0] * 0.45, lz), _at(x, z, yaw, sz[0] * 0.45, lz),
			Color(0.82, 0.68, 0.3) if wheat else Color(0.42, 0.55, 0.24), 1.1 * K, true)


func _thing(c: Control, f: Array) -> void:
	var kind: String = f[0]
	var x: float = f[1]
	var z: float = f[2]
	var yaw: float = f[3]
	var sz: Array = Props.manifest()[kind].size
	var p := to_px(x, z)
	match kind:
		"field", "field_wheat", "banner", "lantern_post":
			pass
		"tent":
			_quad(c, _corners(x, z, yaw, 3.4, 4.4), HIDE)
			c.draw_line(_at(x, z, yaw, 0, -2.2), _at(x, z, yaw, 0, 2.2), Color(INK, 0.7), 1.0 * u)
		"tent_big":
			c.draw_circle(p, 3.9 * K, Color(0.7, 0.2, 0.14))
			c.draw_arc(p, 3.9 * K, 0, TAU, 20, INK, 1.2 * u, true)
			c.draw_circle(p, 0.8 * K, Color(0.3, 0.12, 0.08))
		"palisade":
			var a := _at(x, z, yaw, -4.0, 0)
			var b := _at(x, z, yaw, 4.0, 0)
			c.draw_line(a, b, WOOD, 1.4 * K, true)
			for k in 9:
				var q := a.lerp(b, k / 8.0)
				c.draw_circle(q, 0.45 * K, WOOD.darkened(0.3))
		"watchtower_wood", "beacon_tower":
			var w: float = 3.6 if kind == "watchtower_wood" else 5.4
			_quad(c, _corners(x, z, yaw, w, w), WOOD if kind == "watchtower_wood" else EARTH)
			c.draw_circle(p, w * 0.22 * K, Color(0.75, 0.3, 0.1) if kind == "beacon_tower" else WOOD.darkened(0.4))
		"campfire":
			c.draw_circle(p, 1.6 * K, Color(1.0, 0.6, 0.2, 0.35))
			c.draw_circle(p, 0.8 * K, Color(0.9, 0.38, 0.1))
		"cart_wreck", "crates", "weapon_rack", "log_pile":
			_quad(c, _corners(x, z, yaw, sz[0] * 0.7, sz[2] * 0.6), WOOD.lightened(0.15), 0.8)
		"ruin_wall":
			for k in 5:
				if k == 3:
					continue
				var a := _at(x, z, yaw, -6.0 + k * 2.4, 0)
				var b := _at(x, z, yaw, -6.0 + k * 2.4 + 2.2, 0)
				c.draw_line(a, b, EARTH, 1.6 * K, true)
				c.draw_line(a, b, Color(INK, 0.5), 0.5 * K)
		"ruin_corner":
			for seg in [[Vector2(-7.0, 0), Vector2(0.4, 0)], [Vector2(0.2, 0), Vector2(0.2, -7.4)]]:
				var a := _at(x, z, yaw, seg[0].x, seg[0].y)
				var b := _at(x, z, yaw, seg[1].x, seg[1].y)
				c.draw_line(a, b, EARTH, 1.6 * K, true)
				c.draw_line(a, b, Color(INK, 0.5), 0.5 * K)
			c.draw_circle(_at(x, z, yaw, 0.5, 0.4), 2.0 * K, EARTH.darkened(0.1))
		"ruin_gate":
			for s in [-1.0, 1.0]:
				_quad(c, _corners(_at_m(x, z, yaw, s * 5.6, 0).x, _at_m(x, z, yaw, s * 5.6, 0).y, yaw, 6.0, 6.0), EARTH)
		"ruin_stupa":
			_quad(c, _corners(x, z, yaw, 11.0, 11.0), EARTH.lightened(0.1))
			_quad(c, _corners(x, z, yaw, 7.2, 7.2), EARTH)
			c.draw_circle(p, 3.0 * K, EARTH.darkened(0.12))
			c.draw_arc(p, 3.0 * K, 0, TAU, 20, INK, 1.0 * u, true)
		"column_broken", "standing_stone":
			c.draw_circle(p, 0.9 * K, STONE.darkened(0.35) if kind == "standing_stone" else STONE)
			c.draw_arc(p, 0.9 * K, 0, TAU, 10, Color(INK, 0.7), 0.8 * u, true)
		"column_fallen", "standing_stone_lintel":
			c.draw_line(_at(x, z, yaw, -2.5 if kind == "standing_stone_lintel" else 0.0, 0),
				_at(x, z, yaw, 2.5 if kind == "standing_stone_lintel" else 6.5, 0.3), STONE.darkened(0.2), 1.1 * K, true)
		"palm":
			for k in 7:
				var a := k * TAU / 7.0 + yaw
				c.draw_line(p, p + Vector2(cos(a), sin(a)) * 3.0 * K, Color(0.3, 0.45, 0.2), 0.7 * K, true)
			c.draw_circle(p, 0.6 * K, Color(0.35, 0.25, 0.15))
		"oasis_well", "well":
			c.draw_circle(p, 1.1 * K, STONE)
			c.draw_circle(p, 0.6 * K, Color(0.2, 0.32, 0.34))
		"milestone", "stone_lantern":
			c.draw_circle(p, 0.6 * K, STONE.darkened(0.25))
		"signpost":
			c.draw_line(p - Vector2(1.2, 0) * K, p + Vector2(1.2, 0) * K, WOOD, 0.5 * K)
			c.draw_line(p - Vector2(0, 1.2) * K, p + Vector2(0, 1.2) * K, WOOD, 0.5 * K)
		"waystation":
			var r := _corners(x, z, yaw, 22.0, 16.0)
			_poly(c, r, Color(0.84, 0.77, 0.62))
			var line := PackedVector2Array(r)
			line.append(r[0])
			c.draw_polyline(line, STONE.darkened(0.25), 1.0 * K, true)
			_quad(c, PackedVector2Array([_at(x, z, yaw, -8.5, -5.7), _at(x, z, yaw, 4.5, -5.7), _at(x, z, yaw, 4.5, -2.0), _at(x, z, yaw, -8.5, -2.0)]), ROOF_COL[""])
		"shrine_ruin", "hut", "watermill":
			var col := ROOF_COL["red"] if kind == "shrine_ruin" else (Color(0.5, 0.38, 0.26) if kind == "hut" else ROOF_COL[""])
			var r := _corners(x, z, yaw, sz[0] * 0.75, sz[2] * 0.75)
			_quad(c, r, col)
			c.draw_line((r[0] + r[1]) * 0.5, (r[2] + r[3]) * 0.5, Color(INK, 0.6), 1.0 * u)
			if kind == "shrine_ruin":                # the fallen corner
				_poly(c, PackedVector2Array([r[2], r[2].lerp(r[1], 0.45), r[2].lerp(r[3], 0.4)]), Color(0.7, 0.6, 0.45))
			if kind == "watermill":
				c.draw_arc(_at(x, z, yaw, 4.4, 0), 1.6 * K, 0, TAU, 14, WOOD, 0.5 * K, true)
		"pagoda_ruin":
			var rad := 4.6 * K
			var oct := PackedVector2Array()
			for j in 8:
				var a := PI / 8.0 + j * TAU / 8.0
				oct.append(p + Vector2(cos(a), sin(a)) * rad)
			_quad(c, oct, ROOF_COL["red"].lerp(STONE, 0.5))
			c.draw_circle(p, rad * 0.35, Color(0.7, 0.62, 0.5))
		"pier":
			_quad(c, PackedVector2Array([_at(x, z, yaw, -1.3, 0), _at(x, z, yaw, 1.3, 0), _at(x, z, yaw, 1.3, 14), _at(x, z, yaw, -1.3, 14)]), WOOD.lightened(0.25), 0.7)
		"boat":
			c.draw_colored_polygon(_corners(x, z, yaw, 1.6, 6.4), WOOD)
		"fence":
			c.draw_line(_at(x, z, yaw, -3, 0), _at(x, z, yaw, 3, 0), WOOD, 0.35 * K)
		"haystack":
			c.draw_circle(p, 1.6 * K, Color(0.82, 0.68, 0.32))
			c.draw_arc(p, 1.6 * K, 0, TAU, 12, Color(INK, 0.6), 0.8 * u, true)
		"moon_altar":
			for rr in [5.6, 4.4, 3.2]:
				c.draw_circle(p, rr * K, STONE.lightened(0.05 * (5.6 - rr)))
				c.draw_arc(p, rr * K, 0, TAU, 28, Color(INK, 0.5), 0.8 * u, true)
			c.draw_circle(p, 1.0 * K, Color(0.55, 0.68, 0.9))
		"ribcage":
			for k in 7:
				var lz := -3.4 + k * 1.1
				var span := 2.6 * sin((k + 1) / 8.0 * PI) + 0.6
				c.draw_line(_at(x, z, yaw, -span, lz), _at(x, z, yaw, span, lz + 0.3), BONE, 0.35 * K, true)
			c.draw_line(_at(x, z, yaw, 0, -4), _at(x, z, yaw, 0, 4), BONE.darkened(0.15), 0.5 * K, true)
		"skull_tusk":
			c.draw_circle(p, 1.6 * K, BONE)
			c.draw_arc(p, 1.6 * K, 0, TAU, 14, Color(INK, 0.7), 0.8 * u, true)
			for s in [-1.0, 1.0]:
				c.draw_line(_at(x, z, yaw, s * 0.7, 2.0), _at(x, z, yaw, s * 1.6, 3.4), BONE, 0.4 * K, true)
		"bones":
			for k in 4:
				var q := _at(x, z, yaw, -2.0 + k * 1.3, (k % 2) * 1.4 - 0.7)
				c.draw_line(q, q + Vector2(0.9, 0.4) * K, BONE, 0.25 * K)
		"web_nest":
			var ctr := _at(x, z, yaw, 0, -1.8)
			for k in 8:
				var a := k * TAU / 8.0
				c.draw_line(ctr, ctr + Vector2(cos(a), sin(a)) * 4.0 * K, Color(0.95, 0.95, 0.92, 0.8), 0.18 * K)
			for rr in [1.5, 2.8, 4.0]:
				c.draw_arc(ctr, rr * K, 0, TAU, 8, Color(0.95, 0.95, 0.92, 0.7), 0.15 * K)
		"arena_wall":
			var mid := atan2(cos(yaw), sin(yaw))
			c.draw_arc(p, 33.2 * K, mid - deg_to_rad(20), mid + deg_to_rad(20), 16, Color(0.8, 0.68, 0.48), 6.0 * K)
			c.draw_arc(p, 30.0 * K, mid - deg_to_rad(20), mid + deg_to_rad(20), 16, Color(INK, 0.7), 1.0 * u)
			c.draw_arc(p, 36.6 * K, mid - deg_to_rad(20), mid + deg_to_rad(20), 16, INK, 1.4 * u)
			for k in 4:
				var a := mid - deg_to_rad(20) + deg_to_rad(40) * (k + 0.5) / 4.0
				c.draw_line(p + Vector2(cos(a), sin(a)) * 30.0 * K, p + Vector2(cos(a), sin(a)) * 36.6 * K, Color(INK, 0.35), 0.8 * u)
		"statue_ruin":
			_quad(c, _corners(_at_m(x, z, yaw, 0, 3.0).x, _at_m(x, z, yaw, 0, 3.0).y, yaw, 7.0, 4.6), Color(0.8, 0.7, 0.5))
			c.draw_circle(_at(x, z, yaw, -2.2, -3.6), 2.0 * K, Color(0.78, 0.68, 0.48))
			c.draw_arc(_at(x, z, yaw, -2.2, -3.6), 2.0 * K, 0, TAU, 14, INK, 1.0 * u, true)
		_:
			if Props.manifest().has(kind):
				_building(c, kind, _rect(kind, x, z, yaw), String(f[4]), yaw)


## World point (metres) at local (lx, lz) of a thing at (x, z) turned by `yaw`.
static func _at_m(x: float, z: float, yaw: float, lx: float, lz: float) -> Vector2:
	return Vector2(x + lx * cos(yaw) + lz * sin(yaw), z - lx * sin(yaw) + lz * cos(yaw))


func _label(c: Control, text: String, p: Vector2, fs: int, col: Color, f: Font) -> void:
	var w := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var pos := p - Vector2(w / 2.0, -fs * 0.35)
	c.draw_string_outline(f, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, maxi(4, fs / 4), Color(0.95, 0.88, 0.7, 0.85))
	c.draw_string(f, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


const REGIONS := [["Nightshade Ravine", Vector2(850, 120), 44], ["Constantinople", Vector2(1270, 168), 50],
	["Pinewind Heights", Vector2(0, -430), 58], ["Singing Dunes", Vector2(-440, -40), 58],
	["Eastern Meadows", Vector2(220, 300), 52], ["Jade River", Vector2(410, -250), 48],
	["Bandit Road", Vector2(-90, 470), 44], ["Dunhuang Outskirts", Vector2(-220, 240), 40]]


## Labels are drawn live on top of the map (screen-sized), not baked into the
## texture, so the minimap stays clean. `view` is where the whole map is drawn.
## (Sizes are given for a 2048 px map.)
func draw_labels(c: Control, view: Rect2, clip: Rect2) -> void:
	var title: Font = UI.title_font if UI.title_font else ThemeDB.fallback_font
	var body: Font = UI.body_font if UI.body_font else ThemeDB.fallback_font
	var k := view.size.x / 2048.0
	var items := [["Dunhuang Gate", Vector2(0, Terrain.CITY_HALF + 26), 60, Color(0.5, 0.1, 0.06), title]]
	for l in REGIONS:
		items.append([l[0], l[1], l[2], INK, title])
	for z in zones:
		items.append([z[0], z[1], 30, Color(0.45, 0.12, 0.08), body])
	for st: Dictionary in Sites.SITES:
		if st.name != "":
			items.append([st.name, Vector2(st.x, st.z - float(st.r) * 0.72), 27, Color(0.3, 0.2, 0.1), body])
	for it in items:
		var wp: Vector2 = it[1]
		var p := view.position + to_uv(wp.x, wp.y) * view.size
		if clip.has_point(p):
			_label(c, it[0], p, maxi(11, int(it[2] * k * 1.1)), it[3], it[4])


func _compass(c: Control, p: Vector2) -> void:
	var f: Font = UI.title_font if UI.title_font else ThemeDB.fallback_font
	var R := 92.0 * u
	c.draw_circle(p + Vector2(4, 4) * u, R, SHADOW)
	c.draw_circle(p, R, Color(0.91, 0.84, 0.65, 0.9))
	c.draw_arc(p, R, 0, TAU, 64, INK, 3.0 * u, true)
	c.draw_arc(p, R * 0.87, 0, TAU, 64, INK_SOFT, 1.5 * u, true)
	for k in 32:                                         # degree ticks
		var a := k * TAU / 32.0
		var d := Vector2(cos(a), sin(a))
		c.draw_line(p + d * R * (0.87 if k % 4 == 0 else 0.92), p + d * R, INK_SOFT, 1.2 * u)
	for k in 16:
		var a := k * TAU / 16.0 - PI / 2.0
		var long := R * (0.85 if k % 4 == 0 else (0.55 if k % 2 == 0 else 0.36))
		var wd := 0.25 if k % 4 == 0 else 0.18
		var tip := p + Vector2(cos(a), sin(a)) * long
		var l := p + Vector2(cos(a - wd), sin(a - wd)) * long * 0.2
		var r := p + Vector2(cos(a + wd), sin(a + wd)) * long * 0.2
		_poly(c, PackedVector2Array([p, l, tip]), Color(0.6, 0.14, 0.08) if k == 0 else Color(0.88, 0.8, 0.6))
		_poly(c, PackedVector2Array([p, tip, r]), INK if k == 0 else Color(0.55, 0.45, 0.3))
		c.draw_polyline(PackedVector2Array([l, tip, r]), INK, 1.2 * u, true)
	c.draw_circle(p, 6.0 * u, Color(0.85, 0.66, 0.24))
	c.draw_arc(p, 6.0 * u, 0, TAU, 16, INK, 1.2 * u, true)
	for d in [["N", Vector2(0, -1)], ["E", Vector2(1, 0)], ["S", Vector2(0, 1)], ["W", Vector2(-1, 0)]]:
		_label(c, d[0], p + d[1] * (R + 22.0 * u), int(34 * u), INK, f)


func _frame(c: Control) -> void:
	var a := 14.0 * u
	var b := 40.0 * u
	# outer band with alternating segments, like the degree border of old charts
	c.draw_rect(Rect2(Vector2(a, a), Vector2(SW - a * 2, SH - a * 2)), INK, false, 3.0 * u)
	c.draw_rect(Rect2(Vector2(b, b), Vector2(SW - b * 2, SH - b * 2)), INK, false, 2.0 * u)
	var mid := (a + b) / 2.0
	var seg := 64.0 * u
	var bw := (b - a) * 0.34
	var band := Color(0.42, 0.26, 0.12, 0.85)
	for k in int((SW - b * 2) / seg):
		if k % 2 == 1:
			continue
		var s := b + k * seg
		var e := minf(s + seg, SW - b)
		c.draw_rect(Rect2(Vector2(s, mid - bw / 2), Vector2(e - s, bw)), band)
		c.draw_rect(Rect2(Vector2(s, SH - mid - bw / 2), Vector2(e - s, bw)), band)
	for k in int((SH - b * 2) / seg):
		if k % 2 == 1:
			continue
		var s := b + k * seg
		var e := minf(s + seg, SH - b)
		c.draw_rect(Rect2(Vector2(mid - bw / 2, s), Vector2(bw, e - s)), band)
		c.draw_rect(Rect2(Vector2(SW - mid - bw / 2, s), Vector2(bw, e - s)), band)
	# corner rosettes
	for q in [Vector2(mid, mid), Vector2(SW - mid, mid), Vector2(mid, SH - mid), Vector2(SW - mid, SH - mid)]:
		c.draw_circle(q, 20.0 * u, Color(0.88, 0.79, 0.58))
		c.draw_arc(q, 20.0 * u, 0, TAU, 24, INK, 2.0 * u, true)
		for k in 8:
			var ang := k * TAU / 8.0
			c.draw_line(q, q + Vector2(cos(ang), sin(ang)) * 16.0 * u, Color(0.55, 0.14, 0.08), 2.0 * u, true)
		c.draw_circle(q, 5.0 * u, Color(0.55, 0.14, 0.08))
	# title cartouche: a scroll with curled ends
	var f: Font = UI.title_font if UI.title_font else ThemeDB.fallback_font
	var r := Rect2(Vector2(SW / 2.0 - 330 * u, 62 * u), Vector2(660, 92) * u)
	c.draw_rect(Rect2(r.position + Vector2(5, 5) * u, r.size), SHADOW)
	c.draw_rect(r, Color(0.9, 0.82, 0.62))
	for s in [r.position.x, r.end.x]:
		var ctr := Vector2(s, r.get_center().y)
		c.draw_circle(ctr, r.size.y * 0.5, Color(0.82, 0.72, 0.5))
		c.draw_arc(ctr, r.size.y * 0.5, 0, TAU, 32, INK, 2.5 * u, true)
		c.draw_arc(ctr, r.size.y * 0.25, 0, TAU, 24, INK_SOFT, 1.5 * u, true)
	c.draw_line(r.position, Vector2(r.end.x, r.position.y), INK, 2.5 * u)
	c.draw_line(Vector2(r.position.x, r.end.y), r.end, INK, 2.5 * u)
	c.draw_line(r.position + Vector2(0, 9 * u), Vector2(r.end.x, r.position.y + 9 * u), INK_SOFT, 1.2 * u)
	c.draw_line(Vector2(r.position.x, r.end.y - 9 * u), r.end - Vector2(0, 9 * u), INK_SOFT, 1.2 * u)
	_label(c, "The Jade Frontier", r.get_center() - Vector2(0, 16 * u), int(50 * u), Color(0.45, 0.1, 0.06), f)
	# scale bar: 200 m
	var px100 := 100.0 * K
	var o := Vector2(90, SH - 120 * u)
	if o.x < b + 30.0 * u:
		o.x = b + 30.0 * u
	for k in 4:
		c.draw_rect(Rect2(o + Vector2(k * px100 / 2.0, 0), Vector2(px100 / 2.0, 12 * u)), INK if k % 2 == 0 else Color(0.92, 0.85, 0.66))
	c.draw_rect(Rect2(o, Vector2(px100 * 2.0, 12 * u)), INK, false, 2.0 * u)
	var bf: Font = UI.body_font if UI.body_font else ThemeDB.fallback_font
	c.draw_string(bf, o + Vector2(0, 42 * u), "0", HORIZONTAL_ALIGNMENT_LEFT, -1, int(24 * u), INK)
	c.draw_string(bf, o + Vector2(px100 * 2.0 - 40 * u, 42 * u), "200 m", HORIZONTAL_ALIGNMENT_LEFT, -1, int(24 * u), INK)
