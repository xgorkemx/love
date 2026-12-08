class_name JewelryVisual
## Shows the worn earrings and necklace (the jeweller's pieces, JewelryShop)
## on an Avatar. The pieces are the Blender models, real size scaled up a
## little so they read at play distance:
##   earrings: one per ear lobe, on the Head bone, hanging free,
##   necklace: on the upper-chest bone (spine_03), its loop round the base of
##             the neck and its pendant over the chest. The drape is pushed
##             forward to clear whatever is worn on the chest (bare torso,
##             shirt, robe, armour), measured from those meshes' rest shape,
##             so it always sits on top of the clothes.
## Rings are not shown (too small to see).

## per gender: ear lobe point (skeleton space), the neck loop centre and
## half-size, the earring scale
const FIT := {
	"male": {"ear": Vector3(0.086, 1.656, -0.016), "neck": Vector3(0.0, 1.565, -0.04), "loop": Vector2(0.108, 0.08), "drop": 0.19, "ear_k": 1.7, "neck_r": 0.068, "shoulder": 1.555},
	"female": {"ear": Vector3(0.081, 1.624, -0.03), "neck": Vector3(0.0, 1.508, -0.042), "loop": Vector2(0.082, 0.066), "drop": 0.16, "ear_k": 1.6, "neck_r": 0.056, "shoulder": 1.495},
}
## the models' own loop (build_shop_jewelry.py necklace_path): half-width,
## half-depth and the front's drop below the back
const MODEL_RX := 0.075
const MODEL_RY := 0.06
const MODEL_DROP := 0.16
const CLEAR := 0.006             # gap kept between the chain and the clothes

static var _map_cache := {}      # mesh id|shoulder -> {Vector2i(cell x, cell z): top y}
const CELL := 0.015
static var _mesh_cache := {}     # piece|mesh|fit -> the conformed ArrayMesh


## Rebuild the jewellery of `av` from its appearance's equipment.
static func apply(av: Avatar) -> void:
	var equip: Dictionary = av.appearance.get("equip", {})
	var ear := String(equip.get("earring", ""))
	var neck := String(equip.get("necklace", ""))
	var gender := String(av.appearance.get("gender", "male"))
	for n: Node in av.jewels:
		if is_instance_valid(n):
			n.get_parent().remove_child(n)
			n.queue_free()
	av.jewels.clear()
	var fit: Dictionary = FIT.get(gender, FIT.male)
	var es := JewelryShop.scene(ear) if ear != "" else null
	if es:
		for side in [-1.0, 1.0]:
			var at := _attach(av, "Head")
			var m: Node3D = es.instantiate()
			m.name = "J_earring"
			var p: Vector3 = fit.ear
			p.x *= side
			# the model hangs from its origin; turn it to face out of the ear
			var b := Basis(Vector3.UP, side * PI / 2).scaled(Vector3.ONE * float(fit.ear_k))
			_place(av, at, m, Transform3D(b, p))
	var ns := JewelryShop.scene(neck) if neck != "" else null
	if ns:
		var at := _attach(av, "spine_03")
		var m: Node3D = ns.instantiate()
		m.name = "J_necklace"
		var xf := fit_necklace(av, fit)
		_place(av, at, m, xf)
		_conform(m, xf, _height_map(av, float(fit.shoulder)), neck + "|" + gender)


## Where the necklace rests: the model's loop (necklace_path) is sized per
## gender to sit round the base of the neck (its back on the nape, its sides
## over the collarbones), then its front leans out (a shear: the lower, the
## further forward) until the chain and the pendant lie on top of whatever
## is worn on the chest. The chest is read from a height map of the visible
## meshes' rest shape (the top surface over each 1.5 cm cell).
static func fit_necklace(av: Avatar, fit: Dictionary) -> Transform3D:
	var centre: Vector3 = fit.neck
	var loop: Vector2 = fit.loop
	var sx := loop.x / MODEL_RX
	var sz := loop.y / MODEL_RY
	var sy := float(fit.drop) / MODEL_DROP
	var top := _height_map(av, float(fit.shoulder))
	var lean := 0.0
	for i in 7:
		var ang := (i - 3) * 0.1
		var f := (1.0 + cos(ang)) / 2.0
		var down := MODEL_DROP * pow(f, 1.6)
		var w := Vector3(sin(ang) * MODEL_RX * sx, centre.y - down * sy, centre.z + sz * (MODEL_RY * cos(ang) + 0.05 * f * f))
		var front := _front_at(top, w.x, w.y)
		if front > -1.0 and down > 0.02:
			lean = maxf(lean, (front + CLEAR - w.z) / down)
	# the pendant hangs below the chain's front: keep it on the chest too
	var pd := MODEL_DROP + 0.035
	var pf := _front_at(top, 0.0, centre.y - pd * sy)
	if pf > -1.0:
		lean = maxf(lean, (pf + CLEAR - centre.z - sz * (MODEL_RY + 0.05)) / pd)
	return Transform3D(Basis(Vector3(sx, 0, 0), Vector3(0, sy, -lean), Vector3(0, 0, sz)), centre)


## Lift every vertex of the necklace that would sink under the body's top
## surface onto it (the chain then lies over the shoulders and collarbones
## instead of passing through them). The deformed meshes are cached per
## piece and body shape.
static func _conform(m: Node3D, xf: Transform3D, top: Dictionary, tag: String) -> void:
	const N := 36
	var cz := xf.origin.z
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		var key := "%s|%d|%d" % [tag, mi.mesh.get_rid().get_id(), hash(top.size()) ^ hash(xf)]
		if not _mesh_cache.has(key):
			var to_body := xf * _local_to(m, mi)
			var from_body := to_body.affine_inverse()
			var surfaces := []
			# how far each slice round the neck must rise to clear the body
			# (the front, which leans out over the chest, is left as it is)
			var need := PackedFloat32Array()
			need.resize(N)
			for si in mi.mesh.get_surface_count():
				var arr := mi.mesh.surface_get_arrays(si)
				surfaces.append(arr)
				for v in (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array):
					var w := to_body * v
					var th := atan2(w.x, w.z - cz)
					if absf(th) < 0.55:
						continue
					var bi := posmod(int(round(th / TAU * N)), N)
					need[bi] = maxf(need[bi], _top_at(top, w.x, w.z) + CLEAR - w.y)
			var smooth := PackedFloat32Array()
			smooth.resize(N)
			for i in N:
				var v := need[i]
				for d in [1, 2, 3]:
					v = maxf(v, maxf(need[(i + d) % N], need[(i - d + N) % N]) * (1.0 - d * 0.22))
				smooth[i] = v
			var out := ArrayMesh.new()
			for si in surfaces.size():
				var arr: Array = surfaces[si]
				var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				for i in vs.size():
					var w := to_body * vs[i]
					var f := posmod(atan2(w.x, w.z - cz) / TAU * N, float(N))
					var i0 := int(floor(f)) % N
					var lift := lerpf(smooth[i0], smooth[(i0 + 1) % N], f - floor(f))
					if lift > 0.0:
						w.y += lift
						vs[i] = from_body * w
				arr[Mesh.ARRAY_VERTEX] = vs
				out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
				out.surface_set_material(si, mi.mesh.surface_get_material(si))
			_mesh_cache[key] = out
		mi.mesh = _mesh_cache[key]


## The transform from mesh instance `mi` to the root `m` of its scene.
static func _local_to(m: Node3D, mi: Node3D) -> Transform3D:
	var t := Transform3D.IDENTITY
	var n: Node = mi
	while n != m and n is Node3D:
		t = (n as Node3D).transform * t
		n = n.get_parent()
	return t


## The body's top surface at (x, z): the highest of the 3x3 cells round it.
static func _top_at(top: Dictionary, x: float, z: float) -> float:
	var cx := int(floor(x / CELL))
	var cz := int(floor(z / CELL))
	var t := -INF
	for dx in [-1, 0, 1]:
		for dz in [-1, 0, 1]:
			t = maxf(t, float(top.get(Vector2i(cx + dx, cz + dz), -INF)))
	return t


## The front of the body at (x, y): the furthest-forward cell near x whose
## top surface reaches up to y (or -INF).
static func _front_at(top: Dictionary, x: float, y: float) -> float:
	var cx := int(floor(x / CELL))
	var best := -INF
	for kk: Vector2i in top:
		if absi(kk.x - cx) <= 1 and float(top[kk]) >= y:
			best = maxf(best, (kk.y + 1) * CELL)
	return best


## Top surface (max height) per 1.5 cm cell of the visible body and clothes,
## from the vertices between the waist and the shoulder line.
static func _height_map(av: Avatar, shoulder: float) -> Dictionary:
	var out := {}
	for mi: MeshInstance3D in av.skeleton.find_children("*", "MeshInstance3D", true, false):
		if not mi.visible or not mi.mesh:
			continue
		var n := String(mi.name)
		if n.begins_with("Hair_") or n in ["Eyes", "Brows", "East_StrawHat"] or n.ends_with("_head") or n.contains("_hat_") or n.contains("_att_"):
			continue
		if av.is_attached(mi):
			continue
		var key := "%d|%.3f" % [mi.mesh.get_rid().get_id(), shoulder]
		if not _map_cache.has(key):
			var d := {}
			for s in mi.mesh.get_surface_count():
				var vs: PackedVector3Array = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
				for v0 in vs:
					var v: Vector3 = mi.transform * v0
					if v.y < 1.1 or v.y > shoulder or absf(v.x) > 0.3:
						continue
					var kk := Vector2i(int(floor(v.x / CELL)), int(floor(v.z / CELL)))
					d[kk] = maxf(float(d.get(kk, -INF)), v.y)
			_map_cache[key] = d
		var dm: Dictionary = _map_cache[key]
		for kk in dm:
			out[kk] = maxf(float(out.get(kk, -INF)), float(dm[kk]))
	return out


## A bone attachment of `av` for one piece (kept in av.jewels).
static func _attach(av: Avatar, bone: String) -> BoneAttachment3D:
	var at := BoneAttachment3D.new()
	at.bone_name = bone
	av.skeleton.add_child(at)
	av.jewels.append(at)
	return at


## Put `m` at `rest_xf` (skeleton space, rest pose) under the attachment.
static func _place(av: Avatar, at: BoneAttachment3D, m: Node3D, rest_xf: Transform3D) -> void:
	var bi := av.skeleton.find_bone(at.bone_name)
	var bone_rest := av.skeleton.get_bone_global_rest(bi)
	at.add_child(m)
	m.transform = bone_rest.affine_inverse() * rest_xf
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
