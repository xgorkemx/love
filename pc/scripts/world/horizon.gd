class_name Horizon
extends MeshInstance3D
## Distant ranges beyond the edge of the region (client only, no collision).
##
## Three rows of mountains stand round the land, one behind the other, the
## way an ink landscape builds depth: the near range starts exactly on the
## terrain's border, at the height the border mountains end at, and climbs to
## dark blue-green crests; behind it a middle range, paler and taller; far
## out a last range of tall pointed peaks, palest of all, the very highest
## with a little snow. Mist gathers at the foot of every row, so each ridge
## line stands out against the paler one behind it. One surface per row
## (0 near, 1 middle, 2 far); the Unity client draws the same rows from the
## baked mesh (tools/unity/export_world.gd -> horizon.bin).

const SEGMENTS := 720      # around
const C := Vector2((Terrain.X_MIN + Terrain.X_MAX) / 2.0, (Terrain.Z_MIN + Terrain.Z_MAX) / 2.0)
## Each row: [inner edge and outer edge (metres out from the land's border),
## rows across, crest height low..high, colour (sRGB), pointed-peak height,
## noise frequency of its crests]
const ROWS := [
	[0.0, 820.0, 26, 170.0, 330.0, Color(0.27, 0.32, 0.40), 70.0, 0.0011],
	[650.0, 1500.0, 16, 250.0, 450.0, Color(0.43, 0.50, 0.61), 150.0, 0.0008],
	[1300.0, 2300.0, 14, 320.0, 560.0, Color(0.61, 0.68, 0.80), 240.0, 0.0006],
]
## Snow line of each row (the shaders lay the snow on by height and slope):
## only the tallest summits of the middle and far rows carry any
const SNOW_H := [430.0, 470.0, 560.0]


## Distance from C to the land's border along the bearing `d`.
static func border(d: Vector2) -> float:
	return minf(Terrain.WIDTH / 2.0 / maxf(absf(d.x), 1e-4), Terrain.DEPTH / 2.0 / maxf(absf(d.y), 1e-4))


func build(t: Terrain) -> void:
	name = "Horizon"
	var ridge := FastNoiseLite.new()
	ridge.seed = 41
	ridge.noise_type = FastNoiseLite.TYPE_SIMPLEX
	ridge.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	ridge.fractal_octaves = 4
	var lump := FastNoiseLite.new()
	lump.seed = 43
	lump.frequency = 0.0009
	var am := ArrayMesh.new()
	for ri in ROWS.size():
		var row: Array = ROWS[ri]
		var rows: int = row[2]
		var col: Color = row[5]
		ridge.frequency = row[7]
		var mid: float = lerpf(row[0], row[1], 0.4)
		# arc length round this row's crest line
		var arc := PackedFloat32Array()
		arc.resize(SEGMENTS + 1)
		var prev := Vector2.ZERO
		for i in SEGMENTS + 1:
			var a := TAU * float(i % SEGMENTS) / SEGMENTS
			var d := Vector2(cos(a), sin(a))
			var q := C + d * (border(d) + mid)
			arc[i] = 0.0 if i == 0 else arc[i - 1] + q.distance_to(prev)
			prev = q
		var peaks := _massifs(row, ri, arc[SEGMENTS])
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i in SEGMENTS + 1:
			var a := TAU * float(i % SEGMENTS) / SEGMENTS
			var d := Vector2(cos(a), sin(a))
			var r0 := border(d)
			var e := C + d * r0
			var h0 := t.height_at(clampf(e.x, Terrain.X_MIN, Terrain.X_MAX), clampf(e.y, Terrain.Z_MIN, Terrain.Z_MAX))
			var cp := C + d * (r0 + mid)
			var crest := _crest(peaks, row, arc[i % SEGMENTS], arc[SEGMENTS], ridge, lump, cp, ri)
			var sc := 0.3 + 0.22 * (lump.get_noise_2d(cp.x + 500.0 * ri, cp.y) * 0.5 + 0.5)
			# behind the warm sandstone country (the west) the near rows are
			# lower, flat-topped and stepped like the mesas in front of them,
			# and tinted the same red-brown under the haze
			var warm := Terrain.rock_warmth(clampf(e.x, Terrain.X_MIN, Terrain.X_MAX), clampf(e.y, Terrain.Z_MIN, Terrain.Z_MAX)) * (1.0 - 0.5 * ri)
			if ri < 2 and warm > 0.0:
				var cw := crest * 0.72
				var stp := 42.0
				var kq := floorf(cw / stp)
				cw = (kq + smoothstep(0.7, 1.0, cw / stp - kq)) * stp
				crest = lerpf(crest, cw, warm)
			var rcol := col.lerp(Color(0.55, 0.39, 0.31), warm * 0.75)
			for k in rows + 1:
				var f := float(k) / rows
				# (the near row starts a little inside the border and below the
				# ground there, so no seam shows where it meets the land)
				var p := C + d * (r0 + lerpf(row[0] - (30.0 if ri == 0 else 0.0), row[1], f))
				var h: float
				if f <= sc:
					# the face towards the land: steep high up, a long foot in the mist
					var u := f / sc
					h = crest * pow(u, 1.8)
				else:
					var u := (f - sc) / (1.0 - sc)
					h = crest * (1.0 - 0.8 * u * u)
				# spurs and gullies down the faces (not on the crest line itself,
				# so the skyline stays the massifs' own)
				var g := ridge.get_noise_2d(p.x * 2.0, p.y * 2.0) * 0.5 + 0.5
				var g2 := ridge.get_noise_2d(p.x * 6.0 + 77.0, p.y * 6.0) * 0.5 + 0.5
				var face := smoothstep(0.0, 0.18, absf(f - sc))
				h *= 1.0 - (0.24 * (1.0 - g * g) + 0.1 * (1.0 - g2 * g2)) * face
				if ri == 0:
					# the near row grows out of the land's own border mountains
					h = lerpf(h0 - 25.0, maxf(h, h0), smoothstep(0.0, 0.25, f))
				else:
					# the further rows' feet sink below the row in front
					h -= 120.0 * (1.0 - smoothstep(0.0, sc, f))
				# ink: darker towards the crests and down the gullies, paler on the spurs
				var c := rcol.darkened(0.14 * smoothstep(0.45, 1.0, h / maxf(crest, 1.0)) + 0.2 * (1.0 - g) + 0.08 * (1.0 - g2)).lightened(0.1 * g * g)
				c.a = float(ri) / 2.0          # which row (the shader's haze and mist)
				st.set_color(c)
				st.set_uv(Vector2(float(i) / SEGMENTS, f))
				st.add_vertex(Vector3(p.x, h, p.y))
		var stride := rows + 1
		# outer rows first: the Unity client draws each row without a depth
		# test among its own triangles, back to front
		for k in range(rows - 1, -1, -1):
			for i in SEGMENTS:
				var v := i * stride + k
				st.add_index(v)
				st.add_index(v + stride)
				st.add_index(v + 1)
				st.add_index(v + 1)
				st.add_index(v + stride)
				st.add_index(v + stride + 1)
		st.generate_normals()
		st.commit(am)
	mesh = am
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/horizon.gdshader")
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 2000.0



## The massifs along one row: [where along the crest line (m), height,
## half-width, sharpness 0..1, summit height, summit offset, shoulder side].
## Broad and unevenly spaced: every massif is at least three times as wide at
## its foot as it is tall, and the gaps between them vary from a narrow col to
## a long low saddle.
static func _massifs(row: Array, ri: int, length: float) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = 9100 + ri * 7
	var out := []
	var s := rng.randf_range(0.0, 400.0)
	while s < length - 300.0:
		var h := lerpf(row[3], row[4], pow(rng.randf(), 0.8))
		var sharp := rng.randf()
		var acc: float = float(row[6]) * rng.randf_range(0.5, 1.0) if sharp > 0.55 else 0.0
		var w := (h + acc) * rng.randf_range(1.6, 2.5)
		out.append([s, h, w, sharp, acc, rng.randf_range(-0.25, 0.25) * w, 1.0 if rng.randf() < 0.5 else -1.0])
		s += w * rng.randf_range(0.8, 1.8)
	return out


## Crest height at `s` metres along the row's crest line (of `length`).
static func _crest(peaks: Array, row: Array, s: float, length: float, ridge: FastNoiseLite, lump: FastNoiseLite, cp: Vector2, ri: int) -> float:
	# the low saddles between the massifs
	var c: float = float(row[3]) * (0.5 + 0.15 * lump.get_noise_2d(cp.x * 2.0 + 300.0 * ri, cp.y * 2.0))
	for pk: Array in peaks:
		var d: float = s - float(pk[0])
		if d > length * 0.5:
			d -= length
		elif d < -length * 0.5:
			d += length
		var w: float = pk[2]
		if absf(d) >= w * 1.3:
			continue
		var hh: float = pk[1]
		# one flank longer than the other (no symmetric cones)
		var t := absf(d) / (w * (1.0 + 0.3 * float(pk[6]) * signf(d)))
		var v := 0.0
		if t < 1.0:
			# rounded (a bell) or sharp (a cone with concave flanks)
			v = hh * lerpf((1.0 - t * t) * (1.0 - t * t), pow(1.0 - t, 1.5), pk[3])
		# a lower shoulder on one side
		var ts := absf(d - 0.5 * w * float(pk[6])) / (0.65 * w)
		if ts < 1.0:
			v = maxf(v, 0.6 * hh * (1.0 - ts * ts) * (1.0 - ts * ts))
		# a pointed summit on the sharp ones (still broad at its foot)
		var acc: float = pk[4]
		if acc > 0.0:
			var ta := absf(d - float(pk[5])) / (1.8 * acc)
			if ta < 1.0:
				v += acc * pow(1.0 - ta, 1.4)
		c = maxf(c, v)
	# a little roughness, broad enough not to turn into spikes
	# broken crest lines: knobs and notches a few hundred metres across
	return c * (1.0 + 0.06 * ridge.get_noise_2d(cp.x * 1.5, cp.y * 1.5) + 0.07 * ridge.get_noise_2d(cp.x * 4.0, cp.y * 4.0) + 0.03 * ridge.get_noise_2d(cp.x * 9.0, cp.y * 9.0))

## Tint the haze with the sky: the world's fog colour of the hour, a little
## bluer (aerial perspective).
func set_haze(fog: Color) -> void:
	(material_override as ShaderMaterial).set_shader_parameter("haze_color", fog.lerp(Color(0.6, 0.7, 0.84), 0.35))


## Invisible walls just inside the border: nobody walks off the region, even
## along a road or the river bed that runs out through a pass.
static func add_walls(parent: Node3D) -> void:
	var body := StaticBody3D.new()
	body.name = "WorldEdge"
	parent.add_child(body)
	var cx := (Terrain.X_MIN + Terrain.X_MAX) / 2.0
	# [centre, size]: north, south, west, east
	var walls := [
		[Vector3(cx, 200.0, -Terrain.WALK_LIMIT - 2.0), Vector3(Terrain.WIDTH, 600.0, 4.0)],
		[Vector3(cx, 200.0, Terrain.WALK_LIMIT + 2.0), Vector3(Terrain.WIDTH, 600.0, 4.0)],
		[Vector3(Terrain.X_MIN + 34.0, 200.0, 0.0), Vector3(4.0, 600.0, Terrain.DEPTH)],
		[Vector3(Terrain.WALK_X_MAX + 2.0, 200.0, 0.0), Vector3(4.0, 600.0, Terrain.DEPTH)],
	]
	for w: Array in walls:
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = w[1]
		cs.shape = box
		cs.position = w[0]
		body.add_child(cs)
