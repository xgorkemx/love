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
	var spike := FastNoiseLite.new()
	spike.seed = 47
	spike.frequency = 0.004
	var am := ArrayMesh.new()
	for ri in ROWS.size():
		var row: Array = ROWS[ri]
		var rows: int = row[2]
		var col: Color = row[5]
		ridge.frequency = row[7]
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i in SEGMENTS + 1:
			var a := TAU * float(i % SEGMENTS) / SEGMENTS
			var d := Vector2(cos(a), sin(a))
			var r0 := border(d)
			var e := C + d * r0
			var h0 := t.height_at(clampf(e.x, Terrain.X_MIN, Terrain.X_MAX), clampf(e.y, Terrain.Z_MIN, Terrain.Z_MAX))
			# this bearing's crest. The crest line is read from a warped field,
			# so the peaks stand at uneven spacings: broad massifs (a slow
			# swell), each either rounded or sharp (a third, slow field), the
			# sharp ones with a few tall pointed summits
			var cp := C + d * (r0 + lerpf(row[0], row[1], 0.4))
			var cw := cp + Vector2(lump.get_noise_2d(cp.x * 1.7, cp.y * 1.7 + 300.0 * ri), lump.get_noise_2d(cp.x * 1.7 + 900.0, cp.y * 1.7)) * 420.0
			var sc := 0.3 + 0.22 * (lump.get_noise_2d(cp.x + 500.0 * ri, cp.y) * 0.5 + 0.5)
			var massif := 0.3 + 0.7 * smoothstep(-0.5, 0.5, lump.get_noise_2d(cw.x * 0.7 - 200.0 * ri, cw.y * 0.7))
			var sharpness := smoothstep(-0.35, 0.45, lump.get_noise_2d(cw.x * 0.5 + 1700.0, cw.y * 0.5 - 900.0 * ri))
			var rn := ridge.get_noise_2d(cw.x, cw.y) * 0.5 + 0.5
			var soft := spike.get_noise_2d(cw.x * 0.35, cw.y * 0.35) * 0.5 + 0.5
			var shape := lerpf(soft * soft * (3.0 - 2.0 * soft), pow(rn, 1.5 + sharpness * 2.5), sharpness)
			var crest: float = lerpf(row[3], row[4], massif * (0.35 + 0.65 * shape))
			var sp := maxf(spike.get_noise_2d(cw.x * 0.5 * (1.0 + ri * 0.3), cw.y * 0.5 * (1.0 + ri * 0.3)), 0.0)
			crest += pow(clampf(sp * 1.8, 0.0, 1.0), 2.5) * float(row[6]) * sharpness * massif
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
				# spurs and gullies down the faces
				var g := ridge.get_noise_2d(p.x * 3.0, p.y * 3.0) * 0.5 + 0.5
				h *= 0.78 + 0.3 * g * g
				if ri == 0:
					# the near row grows out of the land's own border mountains
					h = lerpf(h0 - 25.0, maxf(h, h0), smoothstep(0.0, 0.25, f))
				else:
					# the further rows' feet sink below the row in front
					h -= 120.0 * (1.0 - smoothstep(0.0, sc, f))
				# ink: darker towards the crests and down the gullies, paler on the spurs
				var c := col.darkened(0.14 * smoothstep(0.45, 1.0, h / maxf(crest, 1.0)) + 0.12 * (1.0 - g))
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
