class_name Horizon
extends MeshInstance3D
## Distant ranges beyond the edge of the region (client only, no collision).
##
## One ring mesh starts exactly on the terrain's border, at the height
## the rim mountains end at, and runs out ~1.8 km into ridged peaks with snow
## caps, then sinks towards the horizon. The fog hazes it into blue-grey
## silhouettes, so the world reads as one valley inside a larger mountain land
## instead of an island in the sky.

const OUTER := 2350.0
const SEGMENTS := 288      # around
const RINGS := 22          # outwards
const C := Vector2((Terrain.X_MIN + Terrain.X_MAX) / 2.0, (Terrain.Z_MIN + Terrain.Z_MAX) / 2.0)


func build(t: Terrain) -> void:
	name = "Horizon"
	var ridge := FastNoiseLite.new()
	ridge.seed = 41
	ridge.noise_type = FastNoiseLite.TYPE_SIMPLEX
	ridge.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	ridge.frequency = 0.0016
	ridge.fractal_octaves = 4
	var lump := FastNoiseLite.new()
	lump.seed = 43
	lump.frequency = 0.0007
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rock := Color(0.42, 0.36, 0.3)
	var dark := Color(0.3, 0.28, 0.26)
	var snow := Color(0.86, 0.88, 0.9)
	for i in SEGMENTS + 1:
		var a := TAU * float(i % SEGMENTS) / SEGMENTS
		var d := Vector2(cos(a), sin(a))
		# on the land's border (a rectangle round its centre C)
		var r0 := minf(Terrain.WIDTH / 2.0 / maxf(absf(d.x), 1e-4), Terrain.DEPTH / 2.0 / maxf(absf(d.y), 1e-4))
		var e := C + d * r0
		var h0 := t.height_at(clampf(e.x, Terrain.X_MIN, Terrain.X_MAX), clampf(e.y, Terrain.Z_MIN, Terrain.Z_MAX))
		for k in RINGS + 1:
			var f := float(k) / RINGS
			var p := C + d * lerpf(r0, OUTER, pow(f, 1.25))
			# peaks: highest a few hundred metres out, lower again at the horizon
			var env := smoothstep(0.0, 0.3, f) * (1.0 - 0.45 * smoothstep(0.55, 1.0, f))
			var peak := 110.0 + (ridge.get_noise_2d(p.x, p.y) * 0.5 + 0.5) * 230.0 + lump.get_noise_2d(p.x, p.y) * 90.0
			var h := lerpf(h0 - 0.5, maxf(peak, h0), env)
			if k == 0:
				h = h0 - 0.5
			var c := dark.lerp(rock, clampf(h / 260.0, 0.0, 1.0)).lerp(snow, smoothstep(250.0, 330.0, h))
			st.set_color(c)
			st.set_uv(Vector2(float(i) / SEGMENTS, f))
			st.add_vertex(Vector3(p.x, h, p.y))
	var row := RINGS + 1
	for i in SEGMENTS:
		for k in RINGS:
			var v := i * row + k
			st.add_index(v)
			st.add_index(v + row)
			st.add_index(v + 1)
			st.add_index(v + 1)
			st.add_index(v + row)
			st.add_index(v + row + 1)
	st.generate_normals()
	mesh = st.commit()
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/horizon.gdshader")
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	extra_cull_margin = 500.0


## Tint the haze with the sky: the world's fog colour of the hour, a little
## bluer (aerial perspective).
func set_haze(fog: Color) -> void:
	(material_override as ShaderMaterial).set_shader_parameter("haze_color", fog.lerp(Color(0.55, 0.65, 0.8), 0.25))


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
