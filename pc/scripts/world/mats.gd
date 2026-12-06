class_name Mats
## PBR materials from the Poly Haven texture sets in assets/materials/<id>/.

static var _cache := {}


static func pbr(id: String, uv := Vector3(1, 1, 1), triplanar := false, tint := Color.WHITE, world_tri := false) -> StandardMaterial3D:
	var key := "%s|%s|%s|%s|%s" % [id, uv, triplanar, tint, world_tri]
	if _cache.has(key):
		return _cache[key]
	var d := "res://assets/materials/%s/" % id
	var m := StandardMaterial3D.new()
	m.albedo_texture = load(d + "diff.jpg")
	m.albedo_color = tint
	m.normal_enabled = true
	m.normal_texture = load(d + "nor.jpg")
	m.orm_texture = load(d + "arm.jpg")
	m.ao_enabled = true
	m.ao_light_affect = 0.6
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.uv1_scale = uv
	if triplanar:
		m.uv1_triplanar = true
		m.uv1_triplanar_sharpness = 4.0
		m.uv1_world_triplanar = world_tri
	_cache[key] = m
	return m


static func color(c: Color, rough := 0.8, metal := 0.0) -> StandardMaterial3D:
	var key := "c|%s|%s|%s" % [c, rough, metal]
	if _cache.has(key):
		return _cache[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	_cache[key] = m
	return m


static func glow(c: Color, energy := 2.0) -> StandardMaterial3D:
	var m := color(c, 0.6).duplicate()
	m.emission_enabled = true
	m.emission = c
	m.emission_energy_multiplier = energy
	return m
