class_name GrassField
extends MultiMeshInstance3D
## A dense carpet of grass round the camera (client only). One MultiMesh of
## small blade clumps on a regular grid follows the camera in whole grid
## steps; the shader (grass_field.gdshader) anchors every clump to its world
## grid cell, lifts it onto the terrain from a height texture and lets it grow
## only where the terrain's layer weights are grass (none on sand, rock,
## roads, paving or under water), so the whole green land reads as a meadow
## without hundreds of thousands of placed instances. Its size follows the
## graphics level.

const LEVELS := [   # [radius m, spacing m]
	[26.0, 1.15], [40.0, 1.0], [55.0, 0.85], [70.0, 0.8],
]

var terrain: Terrain
var _spacing := 1.0
var _mat: ShaderMaterial


func build(t: Terrain) -> void:
	terrain = t
	name = "GrassField"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var hm := Image.create_from_data(Terrain.NX, Terrain.NZ, false, Image.FORMAT_RF, t.heights.to_byte_array())
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://shaders/grass_field.gdshader")
	_mat.set_shader_parameter("height_map", ImageTexture.create_from_image(hm))
	_mat.set_shader_parameter("control_a", t.material.get_shader_parameter("control_a"))
	_mat.set_shader_parameter("control_b", t.material.get_shader_parameter("control_b"))
	_mat.set_shader_parameter("terrain_origin", Vector2(Terrain.X_MIN, Terrain.Z_MIN))
	_mat.set_shader_parameter("terrain_size", Vector2(Terrain.WIDTH, Terrain.DEPTH))
	_mat.set_shader_parameter("cells", Vector2(Terrain.NX, Terrain.NZ))
	_mat.set_shader_parameter("water_y", Terrain.RIVER_Y)
	material_override = _mat
	apply_quality(Gfx.level())


## Rebuild the grid for a graphics level (0 Low .. 3 Ultra).
func apply_quality(level: int) -> void:
	var l: Array = LEVELS[clampi(level, 0, LEVELS.size() - 1)]
	var radius: float = l[0]
	_spacing = l[1]
	var n := int(ceil(radius * 2.0 / _spacing))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _clump()
	mm.instance_count = n * n
	for j in n:
		for i in n:
			mm.set_instance_transform(j * n + i, Transform3D(Basis.IDENTITY, Vector3((i - n / 2) * _spacing, 0, (j - n / 2) * _spacing)))
	multimesh = mm
	custom_aabb = AABB(Vector3(-radius - 2.0, -40.0, -radius - 2.0), Vector3(radius * 2.0 + 4.0, 260.0, radius * 2.0 + 4.0))
	_mat.set_shader_parameter("spacing", _spacing)
	_mat.set_shader_parameter("radius", radius)


## Follow a point (the camera) in whole grid steps.
func follow(p: Vector3) -> void:
	var s := _spacing
	var c := Vector3(roundf(p.x / s) * s, 0.0, roundf(p.z / s) * s)
	if c.x != position.x or c.z != position.z:
		position = c
		_mat.set_shader_parameter("centre", Vector2(c.x, c.z))


## Five tapered, slightly bent blades round a point, ~0.5 m tall.
static func _clump() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	for b in 5:
		var a := TAU * b / 5.0 + rng.randf_range(-0.4, 0.4)
		var at := Vector3(cos(a), 0, sin(a)) * rng.randf_range(0.03, 0.16)
		var face := a + rng.randf_range(-1.2, 1.2)
		var side := Vector3(cos(face), 0, sin(face))
		var lean := Vector3(cos(a), 0, sin(a)) * rng.randf_range(0.08, 0.22)
		var h := rng.randf_range(0.35, 0.62)
		var w := rng.randf_range(0.035, 0.06)
		var pts := []
		for k in 4:
			var t := k / 3.0
			var c := at + lean * t * t + Vector3(0, h * t, 0)
			var hw := w * (1.0 - t * 0.85)
			pts.append([c - side * hw, c + side * hw])
		for k in 3:
			var q0: Vector3 = pts[k][0]
			var q1: Vector3 = pts[k][1]
			var q2: Vector3 = pts[k + 1][1]
			var q3: Vector3 = pts[k + 1][0]
			for v in [q0, q1, q2, q0, q2, q3]:
				st.set_normal(Vector3.UP)
				st.add_vertex(v)
	return st.commit()
