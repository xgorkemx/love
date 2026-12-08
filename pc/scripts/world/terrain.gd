class_name Terrain
extends Node3D
## Heightfield terrain of the sample region around Dunhuang Gate.
##
## Heights are generated once from noise plus hand-placed features (the walled
## city plateau, roads out of the four gates, the river, dunes in the west,
## mountains along the north and the edges). The mesh is split into chunks with
## a near and a far level of detail; collision is one HeightMapShape3D. Surface
## layers are blended in a shader from two control maps (8 PBR layers).

const SIZE := 1280.0          # metres, square, centred on the city
const CELL := 2.0
const N := int(SIZE / CELL) + 1
const CHUNK := 32             # cells per chunk side (64 m)
const HALF := SIZE / 2.0
const CITY_HALF := 138.0
const CITY_Y := 4.0
const LAYERS := ["grass", "steppe", "sand", "rock", "gravel", "paving", "dryground", "forest"]

## River polyline (x, z), flowing north to south east of the city.
const RIVER := [Vector2(300, -660), Vector2(320, -420), Vector2(290, -200), Vector2(330, 0), Vector2(310, 220), Vector2(350, 420), Vector2(330, 660)]
const RIVER_W := 16.0
const RIVER_Y := 1.2          # water surface height
## Brooks (x, z polylines, upstream first) that run from spring ponds through
## the green land into the river and the lakes. Narrower and shallower than
## the river; every road that crosses one has a stone bridge, and timber
## footbridges carry the field paths over them (see bridges()).
const STREAM_W := 7.0
const STREAMS := [
	# Pinewind Brook: from the spring lake below the pines east along the foothills
	[Vector2(-200, -222), Vector2(-150, -242), Vector2(-90, -262), Vector2(-40, -262), Vector2(5, -258),
		Vector2(48, -272), Vector2(100, -280), Vector2(150, -252), Vector2(200, -246), Vector2(258, -238), Vector2(296, -236)],
	# Willow Creek: joins the two lakes under the south road, then east to the river
	[Vector2(-42, 206), Vector2(0, 207), Vector2(36, 212), Vector2(70, 240), Vector2(120, 272), Vector2(170, 292),
		Vector2(215, 270), Vector2(255, 240), Vector2(318, 232)],
	# Ashen Run: from a spring in the eastern hills down to the marsh lake
	[Vector2(515, -84), Vector2(505, -28), Vector2(490, 30), Vector2(475, 80), Vector2(455, 112)],
	# Dune Spring: from the same spring lake south along the edge of the dunes
	[Vector2(-226, -205), Vector2(-205, -125), Vector2(-198, -40), Vector2(-200, 15), Vector2(-188, 100),
		Vector2(-172, 185), Vector2(-178, 262)],
]
## Spring and end ponds of the brooks (x, z, radius).
const STREAM_PONDS := [Vector3(-212, -216, 15.0), Vector3(515, -86, 11.0), Vector3(-178, 266, 17.0)]
## Timber footbridges where field paths cross the water: [stream index or -1
## for the river, a point near the crossing].
const FOOTBRIDGES := [[0, Vector2(-120, -252)], [1, Vector2(145, 282)], [-1, Vector2(345, 385)]]
## Roads: polylines (x, z) from the gates.
const ROADS := [
	[Vector2(0, -CITY_HALF), Vector2(10, -260), Vector2(-30, -420), Vector2(-20, -620)],
	[Vector2(0, CITY_HALF), Vector2(0, 260), Vector2(30, 420), Vector2(10, 640)],
	[Vector2(CITY_HALF, 0), Vector2(250, 10), Vector2(330, 2), Vector2(450, -30), Vector2(640, -20)],
	[Vector2(-CITY_HALF, 0), Vector2(-260, 20), Vector2(-420, -10), Vector2(-640, 0)],
]
const ROAD_W := 7.0
## Canal through the southern part of the city (east-west), between stone
## embankments; the region's water plane fills it.
const CANAL_Z := 78.0
const CANAL_HALF := 8.0        # bank line; the quays cover the outer 2.6 m
const CANAL_X := CITY_HALF - 10.0

var heights := PackedFloat32Array()
var control_a: Image
var control_b: Image
var material: ShaderMaterial
var _noise := FastNoiseLite.new()
var _ridge := FastNoiseLite.new()
var _detail := FastNoiseLite.new()
var _warp := FastNoiseLite.new()   # bends the region borders so none runs straight
var _site_h := PackedFloat32Array()  # pad height of each Outskirts site
## Places the rim mountains must leave open (Vector3(x, z, radius)): monster
## grounds and outskirts sites. Set before build(); the same on client and server.
var clearings: Array = []

## How far anything may walk: the rim mountains rise well inside this line and
## an invisible wall (and the server) hold everyone inside it.
const WALK_LIMIT := HALF - 36.0


func build() -> void:
	var t0 := Time.get_ticks_msec()
	_noise.seed = 7
	_noise.frequency = 0.0022
	_noise.fractal_octaves = 4
	_ridge.seed = 11
	_ridge.noise_type = FastNoiseLite.TYPE_SIMPLEX
	_ridge.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	_ridge.frequency = 0.004
	_ridge.fractal_octaves = 4
	_detail.seed = 3
	_detail.frequency = 0.03
	_warp.seed = 19
	_warp.frequency = 0.0032
	_warp.fractal_octaves = 3
	_site_pads()
	_bake()
	print("terrain bake ", Time.get_ticks_msec() - t0, " ms")
	_build_material()
	_build_meshes()
	_build_collision()
	print("terrain total ", Time.get_ticks_msec() - t0, " ms")


# ------------------------------------------------------------------ height field
static func _seg_dist(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var t := clampf((p - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
	return p.distance_to(a + ab * t)


static func line_dist(p: Vector2, pts: Array) -> float:
	var d := INF
	for i in pts.size() - 1:
		d = minf(d, _seg_dist(p, pts[i], pts[i + 1]))
	return d


static var _stream_box: Array = []

## Distance from (p) to the nearest brook's centre line (INF beyond `reach`).
static func stream_dist(p: Vector2, reach := 120.0) -> float:
	if _stream_box.is_empty():
		for st: Array in STREAMS:
			var r := Rect2(st[0], Vector2.ZERO)
			for q: Vector2 in st:
				r = r.expand(q)
			_stream_box.append(r)
	var d := INF
	for k in STREAMS.size():
		if (_stream_box[k] as Rect2).grow(reach).has_point(p):
			d = minf(d, line_dist(p, STREAMS[k]))
	return d


## Distance to the nearest water course: the river or a brook.
static func water_dist(p: Vector2) -> float:
	return minf(line_dist(p, RIVER), stream_dist(p))


## Every bridge of the region, the same on client and server:
## {p: Vector2, dir: Vector2 (along the deck), kind: "river" | "stream" | "foot",
## span: metres between the banks it must clear, water: stream index or -1}.
static func bridges() -> Array:
	var out := []
	for road: Array in ROADS:
		for i in road.size() - 1:
			for j in RIVER.size() - 1:
				var hit = Geometry2D.segment_intersects_segment(road[i], road[i + 1], RIVER[j], RIVER[j + 1])
				if hit != null:
					out.append({"p": hit, "dir": (road[i + 1] - road[i]).normalized(), "kind": "river", "span": RIVER_W * 2.4, "water": -1})
			for k in STREAMS.size():
				var st: Array = STREAMS[k]
				for j in st.size() - 1:
					var hit = Geometry2D.segment_intersects_segment(road[i], road[i + 1], st[j], st[j + 1])
					if hit != null and out.all(func(o): return o.p.distance_to(hit) > 5.0):   # (a crossing on a joint counts once)
						out.append({"p": hit, "dir": (road[i + 1] - road[i]).normalized(), "kind": "stream", "span": 20.0, "water": k})
	for fb: Array in FOOTBRIDGES:
		var line: Array = RIVER if int(fb[0]) < 0 else STREAMS[int(fb[0])]
		var best := INF
		var at := Vector2.ZERO
		var along := Vector2.RIGHT
		for j in line.size() - 1:
			var q := Geometry2D.get_closest_point_to_segment(fb[1], line[j], line[j + 1])
			if q.distance_to(fb[1]) < best:
				best = q.distance_to(fb[1])
				at = q
				along = (line[j + 1] - line[j]).normalized()
		var river := int(fb[0]) < 0
		out.append({"p": at, "dir": Vector2(-along.y, along.x), "kind": "foot", "span": RIVER_W * 2.2 if river else 17.0, "water": int(fb[0])})
	return out


## The level of each outskirts site: the land's mean height round it (never
## below the water), or the site's own "y".
func _site_pads() -> void:
	_site_h.resize(Sites.SITES.size())
	for k in Sites.SITES.size():
		var s: Dictionary = Sites.SITES[k]
		if s.has("y"):
			_site_h[k] = s.y
			continue
		var sum := 0.0
		for i in 9:
			var o := Vector2.ZERO if i == 0 else Vector2(cos(i * TAU / 8.0), sin(i * TAU / 8.0)) * float(s.r) * 0.5
			sum += _raw_height(s.x + o.x, s.z + o.y, false).h
		_site_h[k] = maxf(sum / 9.0, Sites.PAD_MIN)


## 0..1: how far into the rim mountains (x, z) lies. The inner foot of the
## range wanders 120-200 m in and out with the bearing, the corners are
## rounded off, and valleys stay open round every clearing, so neither the
## land nor the map shows a square frame; only the outer ~100 m rise all the
## way round, up to the walk limit and past it.
func rim(x: float, z: float, wx := 0.0, wz := 0.0) -> float:
	var cheb := maxf(absf(x), absf(z))
	var m := maxf(cheb, Vector2(x, z).length() * 0.82) + (wx + wz) * 0.35
	var a := atan2(z, x)
	var n := _warp.get_noise_2d(cos(a) * 230.0 + 900.0, sin(a) * 230.0 - 300.0)
	var foot := HALF - 175.0 - n * 150.0
	var e := smoothstep(foot, foot + 125.0, m)
	if e > 0.0:
		for c: Vector3 in clearings:
			var d := Vector2(x - c.x, z - c.y).length()
			e *= smoothstep(c.z, c.z + 70.0, d)
	return maxf(e, smoothstep(HALF - 110.0, HALF - 40.0, cheb))


func _raw_height(x: float, z: float, pads := true) -> Dictionary:
	var p := Vector2(x, z)
	var h := 6.0 + _noise.get_noise_2d(x, z) * 16.0 + _detail.get_noise_2d(x, z) * 0.6
	# region borders wander (up to ~55 m) instead of following straight lines
	var wx := _warp.get_noise_2d(x, z) * 55.0
	var wz := _warp.get_noise_2d(x + 731.0, z - 419.0) * 55.0
	# northern mountains and the rim of the region
	var north := smoothstep(-200.0, -560.0, z + wz * 0.8)
	var edge := rim(x, z, wx, wz)
	var mount := maxf(north * 0.9, edge)
	var r := (_ridge.get_noise_2d(x, z) * 0.5 + 0.5)
	h += mount * (40.0 + r * 120.0)
	# dunes west of the city
	# (only the far west is sand now: its edge has greened into grass and oases)
	var desert := smoothstep(-330.0, -440.0, x + wx) * (1.0 - north)
	h += desert * (sin(x * 0.045 + sin(z * 0.02) * 2.0) * 3.5 + _noise.get_noise_2d(x * 2.0, z * 2.0) * 5.0 + 4.0)
	# barchan-like ridges: long sharp crests across the wind (from the west)
	var crest := 0.5 + 0.5 * sin(x * 0.028 + z * 0.009 + sin(z * 0.013 + x * 0.004) * 2.6 + wx * 0.02)
	h += desert * desert * (pow(crest, 3.0) * 7.0 - 1.5)
	# gentle meadows east
	var meadow := smoothstep(180.0, 260.0, x + wz * 0.8) * (1.0 - north)
	h = lerpf(h, 4.0 + _noise.get_noise_2d(x * 1.5, z * 1.5) * 9.0, meadow * 0.6)
	# the city plateau: flat inside the walls; outside, the slope back to the
	# land follows the distance to the walls (round at the corners) and
	# reaches out an uneven 35-100 m
	var out := Vector2(maxf(absf(x) - CITY_HALF - 2.0, 0.0), maxf(absf(z) - CITY_HALF - 2.0, 0.0)).length()
	var city := 1.0 - smoothstep(0.0, 68.0 + wx * 0.6, out)
	var inside := 1.0 - smoothstep(4.0, 10.0, out)     # paved ground: in the walls and a strip round them
	h = lerpf(h, CITY_Y, city)
	var canal := canal_mask(x, z)
	h = lerpf(h, RIVER_Y - 1.8, canal)
	# river valley
	var rd := line_dist(p, RIVER)
	var bank := 1.0 - smoothstep(RIVER_W * 0.5, RIVER_W * 0.5 + 40.0, rd)
	h = lerpf(h, minf(h, RIVER_Y + 2.5), bank)
	var bed := 1.0 - smoothstep(RIVER_W * 0.35, RIVER_W * 0.55, rd)
	h = lerpf(h, RIVER_Y - 2.2, bed)
	# brooks: a valley as wide as the land is high (gentle in the lowlands, a
	# ravine in the foothills), banks just above the water, a pebbly bed
	var sd := stream_dist(p)
	if sd < 120.0:
		var wide := 26.0 + clampf((h - RIVER_Y - 6.0) * 2.2, 0.0, 70.0)
		var sb := 1.0 - smoothstep(STREAM_W * 0.5, STREAM_W * 0.5 + wide, sd)
		h = lerpf(h, minf(h, RIVER_Y + 1.5 + _detail.get_noise_2d(x * 0.3, z * 0.3) * 0.4), sb)
		h = lerpf(h, RIVER_Y - 1.3, 1.0 - smoothstep(STREAM_W * 0.3, STREAM_W * 0.6, sd))
		bank = maxf(bank, sb)
	for pd: Vector3 in STREAM_PONDS:
		var dp := p.distance_to(Vector2(pd.x, pd.y))
		if dp < pd.z + 40.0:
			h = lerpf(h, minf(h, RIVER_Y + 1.5), 1.0 - smoothstep(pd.z, pd.z + 30.0, dp))
			h = lerpf(h, RIVER_Y - 1.6, 1.0 - smoothstep(pd.z * 0.45, pd.z, dp))
	# roads: flatten towards a smoothed height
	var road := INF
	for r2: Array in ROADS:
		road = minf(road, line_dist(p, r2))
	var rw := 1.0 - smoothstep(ROAD_W * 0.5, ROAD_W * 0.5 + 6.0, road)
	rw *= smoothstep(RIVER_W * 0.5 + 12.0, RIVER_W * 0.5 + 22.0, rd)   # bridges span the river
	rw *= smoothstep(STREAM_W * 0.5 + 2.5, STREAM_W * 0.5 + 6.5, sd)   # and the brooks
	if rw > 0.0:
		var smooth := 6.0 + _noise.get_noise_2d(x, z) * 16.0
		smooth = lerpf(smooth, CITY_Y, city)
		smooth = lerpf(smooth, maxf(smooth, RIVER_Y + 1.5), bank)
		h = lerpf(h, maxf(smooth, RIVER_Y + 1.2), rw * 0.85)
	# outskirts sites: level pads with uneven edges, their own ground, a pool
	var site := 0.0
	var site_layer := -1
	if pads:
		for k in Sites.SITES.size():
			var s: Dictionary = Sites.SITES[k]
			var sr: float = s.r
			var d := p.distance_to(Vector2(s.x, s.z))
			if d > sr * 1.25:
				continue
			d += _warp.get_noise_2d(x * 4.0, z * 4.0) * sr * 0.22
			var w := (1.0 - smoothstep(sr * 0.55, sr, d)) * float(s.flat)
			h = lerpf(h, _site_h[k], w)
			if s.has("pond"):
				var pr: float = s.pond
				h = lerpf(h, RIVER_Y - 1.6, 1.0 - smoothstep(pr * 0.45, pr, d))
			var g := 1.0 - smoothstep(sr * 0.4, sr * 0.85, d)
			if int(s.ground) >= 0 and g > site:
				site = g
				site_layer = int(s.ground)
	return {"h": h, "north": north, "edge": edge, "desert": desert, "meadow": meadow, "city": city, "inside": inside,
		"road": rw, "bank": bank, "rd": rd, "sd": sd, "canal": canal, "site": site, "site_layer": site_layer}


func _bake() -> void:
	heights.resize(N * N)
	control_a = Image.create(N, N, false, Image.FORMAT_RGBA8)
	control_b = Image.create(N, N, false, Image.FORMAT_RGBA8)
	var info := []
	info.resize(N * N)
	for j in N:
		var z := -HALF + j * CELL
		for i in N:
			var x := -HALF + i * CELL
			var r := _raw_height(x, z)
			heights[j * N + i] = r.h
			info[j * N + i] = r
	for j in N:
		var z := -HALF + j * CELL
		for i in N:
			var x := -HALF + i * CELL
			var r: Dictionary = info[j * N + i]
			var hx := heights[j * N + mini(i + 1, N - 1)] - heights[j * N + maxi(i - 1, 0)]
			var hz := heights[mini(j + 1, N - 1) * N + i] - heights[maxi(j - 1, 0) * N + i]
			var slope := Vector2(hx, hz).length() / (2.0 * CELL)
			var h: float = r.h
			var n2 := _detail.get_noise_2d(x * 0.4, z * 0.4)
			# layer weights
			var w := [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
			# green everywhere outside the dunes and the pines: lush grass, a little
			# drier steppe grass in patches, bare earth only in rare spots
			var dry: float = smoothstep(0.0, 0.5, r.desert)          # the dunes' fringe dries out
			w[0] = 1.4                                             # grass
			w[1] = clampf(0.2 + n2 * 1.0, 0.0, 1.0) * (1.0 - r.meadow * 0.8) * 0.6 + dry * 0.8   # steppe grass
			w[6] = clampf(-n2 * 1.5 - 0.75, 0.0, 1.0) * (1.0 - r.meadow) * 0.6 + dry * 0.5
			w[2] = smoothstep(0.35, 0.8, r.desert) * 3.0
			w[7] = smoothstep(0.3, 0.8, r.north) * clampf(1.0 - (h - 60.0) / 40.0, 0.0, 1.0) * 1.5
			w[2] += smoothstep(RIVER_W * 0.6, RIVER_W * 0.3, r.rd) * 2.0
			w[3] = smoothstep(0.55, 1.0, slope) * 6.0 + smoothstep(70.0, 120.0, h) * 3.0
			w[4] = r.road * 4.0 * (1.0 - r.inside)
			w[4] += smoothstep(STREAM_W * 0.75, STREAM_W * 0.35, r.sd) * 3.0   # pebbles in the brooks
			w[5] = r.inside * 8.0 * (1.0 - r.canal)
			w[4] += r.canal * 10.0
			if r.site_layer >= 0:
				w[r.site_layer] += r.site * 6.0
			var tot := 0.0
			for k in 8:
				tot += w[k]
			for k in 8:
				w[k] /= tot
			control_a.set_pixel(i, j, Color(w[0], w[1], w[2], w[3]))
			control_b.set_pixel(i, j, Color(w[4], w[5], w[6], w[7]))


static func canal_mask(x: float, z: float) -> float:
	return (1.0 - smoothstep(CANAL_HALF - 1.8, CANAL_HALF - 0.2, absf(z - CANAL_Z))) * (1.0 - smoothstep(CANAL_X - 2.0, CANAL_X, absf(x)))


func height_at(x: float, z: float) -> float:
	var fx := clampf((x + HALF) / CELL, 0.0, N - 1.001)
	var fz := clampf((z + HALF) / CELL, 0.0, N - 1.001)
	var i := int(fx)
	var j := int(fz)
	var u := fx - i
	var v := fz - j
	var a := heights[j * N + i]
	var b := heights[j * N + i + 1]
	var c := heights[(j + 1) * N + i]
	var d := heights[(j + 1) * N + i + 1]
	return lerpf(lerpf(a, b, u), lerpf(c, d, u), v)


func normal_at(x: float, z: float) -> Vector3:
	var e := CELL
	return Vector3(height_at(x - e, z) - height_at(x + e, z), 2.0 * e, height_at(x, z - e) - height_at(x, z + e)).normalized()


func layer_at(x: float, z: float) -> int:
	var i := clampi(roundi((x + HALF) / CELL), 0, N - 1)
	var j := clampi(roundi((z + HALF) / CELL), 0, N - 1)
	var a := control_a.get_pixel(i, j)
	var b := control_b.get_pixel(i, j)
	var w := [a.r, a.g, a.b, a.a, b.r, b.g, b.b, b.a]
	var best := 0
	for k in 8:
		if w[k] > w[best]:
			best = k
	return best


# ------------------------------------------------------------------ rendering
static func _layer_image(path: String, size: int) -> Image:
	var tex: Texture2D = load(path)
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	img.clear_mipmaps()
	img.convert(Image.FORMAT_RGBA8)
	if img.get_width() != size:
		img.resize(size, size, Image.INTERPOLATE_BILINEAR)
	img.generate_mipmaps()
	# block-compressed on the GPU (a quarter of the memory of RGBA8); the
	# window-less server never draws it
	if not Game.server_mode:
		img.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_SRGB if path.ends_with("diff.jpg") else Image.COMPRESS_SOURCE_GENERIC)
	return img


func _build_material() -> void:
	# Low: half-size layers (integrated graphics share a small slice of memory)
	var sz := 512 if not Game.server_mode and Gfx.level() == 0 else 1024
	var arrays := {}
	for kind in ["diff", "nor", "arm"]:
		var imgs: Array[Image] = []
		for id in LAYERS:
			imgs.append(_layer_image("res://assets/materials/%s/%s.jpg" % [id, kind], sz))
		var arr := Texture2DArray.new()
		arr.create_from_images(imgs)
		arrays[kind] = arr
	material = ShaderMaterial.new()
	material.shader = load("res://shaders/terrain.gdshader")
	material.set_shader_parameter("albedo_layers", arrays.diff)
	material.set_shader_parameter("normal_layers", arrays.nor)
	material.set_shader_parameter("arm_layers", arrays.arm)
	material.set_shader_parameter("control_a", ImageTexture.create_from_image(control_a))
	material.set_shader_parameter("control_b", ImageTexture.create_from_image(control_b))
	material.set_shader_parameter("terrain_size", SIZE)
	material.set_shader_parameter("layer_scale", PackedFloat32Array([0.16, 0.14, 0.1, 0.05, 0.22, 0.2, 0.12, 0.15]))
	# grass greener, steppe grass a fresher olive, the rest as photographed
	material.set_shader_parameter("layer_tint", PackedVector3Array([Vector3(0.5, 0.86, 0.36), Vector3(0.95, 1.35, 0.7),
		Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3.ONE, Vector3(0.9, 1.0, 0.85), Vector3(0.85, 1.0, 0.8)]))


func _chunk_mesh(ci: int, cj: int, step: int) -> ArrayMesh:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var idx := PackedInt32Array()
	var i0 := ci * CHUNK
	var j0 := cj * CHUNK
	var n := CHUNK / step + 1
	for b in n:
		for a in n:
			var i := mini(i0 + a * step, N - 1)
			var j := mini(j0 + b * step, N - 1)
			var x := -HALF + i * CELL
			var z := -HALF + j * CELL
			verts.append(Vector3(x, heights[j * N + i], z))
			norms.append(_grid_normal(i, j))
	for b in n - 1:
		for a in n - 1:
			var k := b * n + a
			idx.append_array([k, k + 1, k + n, k + 1, k + n + 1, k + n])
	# skirts hide cracks between neighbouring LODs
	var border := []
	for a in n:
		border.append(a)
	for b in range(1, n):
		border.append(b * n + n - 1)
	for a in range(n - 2, -1, -1):
		border.append((n - 1) * n + a)
	for b in range(n - 2, 0, -1):
		border.append(b * n)
	border.append(0)
	# deep enough for the steep rim mountains, where a coarse neighbour can
	# sit tens of metres off the fine edge
	var lo := INF
	var hi := -INF
	for v in verts:
		lo = minf(lo, v.y)
		hi = maxf(hi, v.y)
	var depth := 3.0 + (hi - lo) * 0.3
	var base := verts.size()
	for k in border.size():
		var v := verts[border[k]]
		verts.append(v - Vector3(0, depth, 0))
		norms.append(norms[border[k]])
	for k in border.size() - 1:
		var a1: int = border[k]
		var a2: int = border[k + 1]
		var b1 := base + k
		var b2 := base + k + 1
		idx.append_array([a1, b1, a2, a2, b1, b2])
	var arrs := []
	arrs.resize(Mesh.ARRAY_MAX)
	arrs[Mesh.ARRAY_VERTEX] = verts
	arrs[Mesh.ARRAY_NORMAL] = norms
	arrs[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrs)
	return m


func _grid_normal(i: int, j: int) -> Vector3:
	var hl := heights[j * N + maxi(i - 1, 0)]
	var hr := heights[j * N + mini(i + 1, N - 1)]
	var hu := heights[maxi(j - 1, 0) * N + i]
	var hd := heights[mini(j + 1, N - 1) * N + i]
	return Vector3(hl - hr, 2.0 * CELL, hu - hd).normalized()


func _build_meshes() -> void:
	var chunks := (N - 1) / CHUNK
	for cj in chunks:
		for ci in chunks:
			var center := Vector3(-HALF + (ci + 0.5) * CHUNK * CELL, 0, -HALF + (cj + 0.5) * CHUNK * CELL)
			for lod in [[1, 0.0, 230.0], [4, 230.0, 0.0]]:
				var mi := MeshInstance3D.new()
				mi.mesh = _chunk_mesh(ci, cj, lod[0])
				mi.material_override = material
				mi.visibility_range_begin = lod[1]
				mi.visibility_range_end = lod[2]
				# no margins: with fading off a margin is hysteresis, and after a
				# jump (a teleport, a respawn) both levels could stay hidden
				mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if lod[0] > 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(mi)
				# visibility ranges are measured from the instance origin: use the chunk centre
				mi.position = Vector3.ZERO
				mi.set_meta("center", center)
	# move each instance's origin to its chunk centre so ranges work per chunk
	for mi: MeshInstance3D in get_children():
		var c: Vector3 = mi.get_meta("center")
		c.y = height_at(c.x, c.z)
		mi.mesh = _offset_mesh(mi.mesh, -c)
		mi.position = c
	# both levels of a chunk share one box: visibility ranges are measured to
	# the box, and on steep rim chunks the coarse mesh's own box sits so far
	# from the fine one's that neither was drawn at the switch distance
	var kids := get_children()
	for k in range(0, kids.size() - 1, 2):
		var a: MeshInstance3D = kids[k]
		var b: MeshInstance3D = kids[k + 1]
		var box := a.mesh.get_aabb().merge(b.mesh.get_aabb())
		a.custom_aabb = box
		b.custom_aabb = box


static func _offset_mesh(m: ArrayMesh, off: Vector3) -> ArrayMesh:
	var arrs := m.surface_get_arrays(0)
	var v: PackedVector3Array = arrs[Mesh.ARRAY_VERTEX]
	for k in v.size():
		v[k] += off
	arrs[Mesh.ARRAY_VERTEX] = v
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrs)
	return out


func _build_collision() -> void:
	var body := StaticBody3D.new()
	body.name = "TerrainBody"
	var cs := CollisionShape3D.new()
	var hs := HeightMapShape3D.new()
	hs.map_width = N
	hs.map_depth = N
	hs.map_data = heights
	cs.shape = hs
	cs.scale = Vector3(CELL, 1.0, CELL)
	body.add_child(cs)
	add_child(body)
