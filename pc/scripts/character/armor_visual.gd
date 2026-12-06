class_name ArmorVisual
## Wearable armour meshes for the shop sets (original procedural art).
##
## Every piece is fitted to the character it is put on: the vertices of the
## body meshes are grouped by the bone that drives them, an ellipse is fitted
## around each limb or torso segment, and a low-poly shell (plates, cuffs,
## domes and trims) is built slightly larger. Shells are attached to the bones
## with BoneAttachment3D, so they follow every animation. The look depends on
## the category (Armor = plate, Protector = leather / scale, Garment = cloth)
## and the set (Lv 1-8, 9-16, 17-24): colours, trims, layers and ornaments.

## [main, trim, accent] colours, metallic, roughness per category and set.
const LOOKS := {
	"armor": [
		{"main": Color(0.56, 0.57, 0.6), "trim": Color(0.42, 0.3, 0.17), "accent": Color(0.35, 0.36, 0.38), "metal": 0.6, "rough": 0.45},
		{"main": Color(0.42, 0.07, 0.05), "trim": Color(0.82, 0.62, 0.25), "accent": Color(0.08, 0.07, 0.07), "metal": 0.35, "rough": 0.3},
		{"main": Color(0.1, 0.36, 0.3), "trim": Color(0.95, 0.75, 0.3), "accent": Color(0.75, 0.6, 0.22), "metal": 0.75, "rough": 0.28},
	],
	"protector": [
		{"main": Color(0.42, 0.27, 0.15), "trim": Color(0.25, 0.16, 0.09), "accent": Color(0.55, 0.55, 0.55), "metal": 0.0, "rough": 0.85},
		{"main": Color(0.14, 0.19, 0.3), "trim": Color(0.5, 0.36, 0.18), "accent": Color(0.8, 0.62, 0.3), "metal": 0.1, "rough": 0.7},
		{"main": Color(0.4, 0.37, 0.33), "trim": Color(0.88, 0.86, 0.8), "accent": Color(0.5, 0.42, 0.3), "metal": 0.25, "rough": 0.6},
	],
	"garment": [
		{"main": Color(0.82, 0.76, 0.62), "trim": Color(0.45, 0.3, 0.18), "accent": Color(0.6, 0.45, 0.3), "metal": 0.0, "rough": 0.95},
		{"main": Color(0.1, 0.42, 0.45), "trim": Color(0.85, 0.66, 0.28), "accent": Color(0.6, 0.12, 0.1), "metal": 0.0, "rough": 0.55},
		{"main": Color(0.78, 0.76, 0.92), "trim": Color(0.82, 0.84, 0.9), "accent": Color(0.35, 0.3, 0.6), "metal": 0.2, "rough": 0.4},
	],
}
const INFLATE := {"armor": 1.2, "protector": 1.13, "garment": 1.07}
const NODE_PREFIX := "Armor_"

static var _mats := {}


# ------------------------------------------------------------------ public
## Show the shop armour in `equip` on the avatar (other slots: nothing changes).
## Returns the parts that hide hair (a helmet or hood is worn).
static func apply(av: Avatar, equip: Dictionary) -> bool:
	clear(av)
	var hides_hair := false
	var fit := Fit.new(av)
	for slot in ["head", "shoulders", "chest", "hands", "legs", "feet"]:
		var k = equip.get(slot)
		if k == null:
			continue
		var it := Items.item(String(k))
		if not it.has("category"):
			continue
		build(av, fit, slot, String(it.category), int(it.band))
		for mi: MeshInstance3D in av.skeleton.find_children("*", "MeshInstance3D", true, false):
			for h: String in hidden_by(slot):
				if String(mi.name).begins_with(h):
					mi.visible = false
		if slot == "head":
			hides_hair = true
	return hides_hair


static func clear(av: Avatar) -> void:
	if not av.skeleton:
		return
	for c in av.skeleton.get_children():
		if String(c.name).begins_with(NODE_PREFIX):
			c.queue_free()
			av.skeleton.remove_child(c)


## Build one piece on the avatar.
static func build(av: Avatar, fit: Fit, slot: String, cat: String, band: int) -> void:
	var b := PieceBuilder.new(av, fit, cat, band)
	match slot:
		"head": b.head()
		"shoulders": b.shoulders()
		"chest": b.chest()
		"hands": b.hands()
		"legs": b.legs()
		"feet": b.feet()
	b.commit()


static func material(cat: String, band: int, role: String) -> StandardMaterial3D:
	var key := "%s/%d/%s" % [cat, band, role]
	if _mats.has(key):
		return _mats[key]
	var l: Dictionary = LOOKS[cat][band]
	var m := StandardMaterial3D.new()
	m.albedo_color = l[role]
	m.metallic = l.metal if role != "trim" or cat == "armor" else 0.6 * l.metal
	m.roughness = l.rough if role == "main" else maxf(0.25, l.rough - 0.2)
	if role == "trim" and (cat == "armor" or band > 0):
		m.metallic = maxf(m.metallic, 0.7)
	if cat == "garment" and band == 2 and role == "trim":
		m.emission_enabled = true
		m.emission = Color(0.55, 0.6, 0.9)
		m.emission_energy_multiplier = 0.35
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mats[key] = m
	return m


# ------------------------------------------------------------------ fitting
## Vertices of the avatar's visible body meshes, grouped by their main bone
## (in skeleton rest space), plus bone rest positions.
class Fit:
	var sk: Skeleton3D
	var pts := {}          # bone name -> PackedVector3Array

	func _init(av: Avatar) -> void:
		sk = av.skeleton
		var cache_key := "%s|%s" % [av.appearance.get("gender", "male"), av.appearance.get("outfit", 0)]
		if ArmorVisual._fit_cache.has(cache_key):
			pts = ArmorVisual._fit_cache[cache_key]
			return
		for mi: MeshInstance3D in sk.find_children("*", "MeshInstance3D", true, false):
			var mn := String(mi.name)
			if not mi.visible or not mi.mesh or not mi.skin or mn.begins_with(ArmorVisual.NODE_PREFIX) or not ArmorVisual.is_body_mesh(mn):
				continue
			var xf := mi.transform
			for s in mi.mesh.get_surface_count():
				var arr := mi.mesh.surface_get_arrays(s)
				var vs: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				var bs = arr[Mesh.ARRAY_BONES]
				var ws = arr[Mesh.ARRAY_WEIGHTS]
				if bs == null or ws == null or vs.is_empty():
					continue
				var per := int(bs.size() / vs.size())
				for i in vs.size():
					var best := 0
					for j in per:
						if ws[i * per + j] > ws[i * per + best]:
							best = j
					var bind := int(bs[i * per + best])
					var bn := String(mi.skin.get_bind_name(bind))
					if bn == "":
						var bi := mi.skin.get_bind_bone(bind)
						bn = sk.get_bone_name(bi) if bi >= 0 else ""
					if bn == "":
						continue
					if not pts.has(bn):
						pts[bn] = PackedVector3Array()
					pts[bn].append(xf * vs[i])
		ArmorVisual._fit_cache[cache_key] = pts

	func pos(bone: String) -> Vector3:
		var i := sk.find_bone(bone)
		return sk.get_bone_global_rest(i).origin if i >= 0 else Vector3.ZERO

	func points(bones: Array) -> PackedVector3Array:
		var out := PackedVector3Array()
		for b in bones:
			if pts.has(b):
				out.append_array(pts[b])
		return out

	## Ellipse fit of `bones`' vertices around the segment a->b.
	## Returns {basis, a, len, c (Vector2 centre), r0, r1 (Vector2 radii at
	## the start / end), t0, t1 (covered range along the axis, 0..1)}.
	func segment(bones: Array, a: Vector3, b: Vector3, ref := Vector3(0, 0, 1)) -> Dictionary:
		var y := (b - a).normalized()
		var z := (ref - y * ref.dot(y))
		if z.length() < 0.2:
			z = Vector3(1, 0, 0) - y * y.x
		z = z.normalized()
		var x := y.cross(z).normalized()
		var basis := Basis(x, y, z)
		var L := a.distance_to(b)
		var ps := points(bones)
		var qs: Array = []
		var mn := Vector3.INF
		var mx := -Vector3.INF
		for p in ps:
			var q := basis.transposed() * (p - a)
			var t := q.y / L
			if t < -0.25 or t > 1.25:
				continue
			qs.append(q)
			mn = mn.min(q)
			mx = mx.max(q)
		if qs.is_empty():
			return {"basis": basis, "a": a, "len": L, "c": Vector2.ZERO, "r0": Vector2(0.05, 0.05), "r1": Vector2(0.05, 0.05), "t0": 0.0, "t1": 1.0}
		var c := Vector2((mn.x + mx.x) * 0.5, (mn.z + mx.z) * 0.5)
		var r := [Vector2(0.01, 0.01), Vector2(0.01, 0.01)]
		for q in qs:
			var half := 0 if q.y / L < 0.5 else 1
			r[half] = Vector2(maxf(r[half].x, absf(q.x - c.x)), maxf(r[half].y, absf(q.z - c.y)))
		var cap := 0.22
		r[0] = r[0].clamp(Vector2(0.02, 0.02), Vector2(cap, cap))
		r[1] = r[1].clamp(Vector2(0.02, 0.02), Vector2(cap, cap))
		return {"basis": basis, "a": a, "len": L, "c": c, "r0": r[0], "r1": r[1],
			"t0": clampf(mn.y / L, -0.25, 0.5), "t1": clampf(mx.y / L, 0.5, 1.25)}


static var _fit_cache := {}


## Meshes that follow the body closely (used for fitting). Skirts, cloaks,
## hoods, belts and pauldrons of the base outfits are left out.
static func is_body_mesh(n: String) -> bool:
	if n.begins_with("Hair") or n.begins_with("East_") or n.begins_with("West_"):
		return false
	for bad in ["_Acc_", "_Head_Hood", "_Belt"]:
		if n.contains(bad):
			return false
	return true


## Outfit accessories that would poke through a worn piece.
static func hidden_by(slot: String) -> Array:
	match slot:
		"chest": return ["East_RobeSkirt", "West_Cloak", "Outfit_Ranger_Body_Belt"]
		"legs": return ["East_RobeSkirt"]
		"shoulders": return ["East_Pauldron_", "Outfit_Ranger_Acc_Pauldron"]
		"head": return ["Outfit_Ranger_Head_Hood", "East_StrawHat"]
	return []


# ------------------------------------------------------------------ geometry
## Collects shells per bone, then attaches them.
class PieceBuilder:
	var av: Avatar
	var fit: Fit
	var cat: String
	var band: int
	var inflate: float
	var parts := {}           # bone -> {role -> SurfaceTool}
	var _centre := Vector3.ZERO     # centre of the primitive being built (normals point away)
	var _axis_a := Vector3.ZERO
	var _axis_d := Vector3.UP

	func _init(a: Avatar, f: Fit, c: String, b: int) -> void:
		av = a
		fit = f
		cat = c
		band = b
		inflate = ArmorVisual.INFLATE[c]

	func _st(bone: String, role: String) -> SurfaceTool:
		if not parts.has(bone):
			parts[bone] = {}
		if not parts[bone].has(role):
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			st.set_smooth_group(-1)
			parts[bone][role] = st
		return parts[bone][role]

	## Elliptic tube along a fitted segment from t0 to t1 (fractions of its
	## length). r0 / r1 scale the fitted radii; `flare` widens the ends.
	func tube(bone: String, role: String, s: Dictionary, t0: float, t1: float, k0: float, k1: float, sides := 12, extra := 0.0) -> void:
		var st := _st(bone, role)
		_centre = Vector3.INF          # tubes: away from the axis, per quad
		_axis_a = s.a + s.basis * Vector3(s.c.x, 0, s.c.y)
		_axis_d = s.basis.y
		var rings := 4
		var ring_pts: Array = []
		for ri in rings + 1:
			var f := float(ri) / rings
			var t := lerpf(t0, t1, f)
			var tt := clampf((t - s.t0) / maxf(0.01, s.t1 - s.t0), 0.0, 1.0)
			var rad: Vector2 = s.r0.lerp(s.r1, tt) * lerpf(k0, k1, f) * inflate + Vector2.ONE * (0.006 + extra)
			var ring := PackedVector3Array()
			for si in sides:
				var a := TAU * si / sides
				var q := Vector3(s.c.x + cos(a) * rad.x, t * s.len, s.c.y + sin(a) * rad.y)
				ring.append(s.a + s.basis * q)
			ring_pts.append(ring)
		for ri in rings:
			for si in sides:
				var a0: Vector3 = ring_pts[ri][si]
				var a1: Vector3 = ring_pts[ri][(si + 1) % sides]
				var b0: Vector3 = ring_pts[ri + 1][si]
				var b1: Vector3 = ring_pts[ri + 1][(si + 1) % sides]
				_quad(st, a0, a1, b1, b0)

	## Dome (part of an ellipsoid) centred at `c` with radii `r` in `basis`,
	## covering latitudes lat0..lat1 (-1 = bottom pole, 1 = top pole) and
	## longitudes lon0..lon1 (0..1 = full turn, 0 faces +z).
	func dome(bone: String, role: String, c: Vector3, r: Vector3, basis: Basis, lat0: float, lat1: float, lon0 := 0.0, lon1 := 1.0, seg := 14) -> void:
		var st := _st(bone, role)
		_centre = c
		var rows := 6
		var grid: Array = []
		for i in rows + 1:
			var la := lerpf(lat0, lat1, float(i) / rows) * PI * 0.5
			var row := PackedVector3Array()
			for j in seg + 1:
				var lo := lerpf(lon0, lon1, float(j) / seg) * TAU
				var q := Vector3(sin(lo) * cos(la) * r.x, sin(la) * r.y, cos(lo) * cos(la) * r.z)
				row.append(c + basis * q)
			grid.append(row)
		for i in rows:
			for j in seg:
				_quad(st, grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j])

	func box(bone: String, role: String, c: Vector3, half: Vector3, basis: Basis) -> void:
		var st := _st(bone, role)
		_centre = c
		var p := func(x: float, y: float, z: float) -> Vector3: return c + basis * Vector3(x * half.x, y * half.y, z * half.z)
		var faces := [
			[[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], [[1, -1, -1], [-1, -1, -1], [-1, 1, -1], [1, 1, -1]],
			[[-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]], [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]],
			[[1, -1, 1], [1, -1, -1], [1, 1, -1], [1, 1, 1]], [[-1, -1, -1], [-1, -1, 1], [-1, 1, 1], [-1, 1, -1]]]
		for f in faces:
			_quad(st, p.call(f[0][0], f[0][1], f[0][2]), p.call(f[1][0], f[1][1], f[1][2]), p.call(f[2][0], f[2][1], f[2][2]), p.call(f[3][0], f[3][1], f[3][2]))

	func stud(bone: String, c: Vector3, r: float) -> void:
		dome(bone, "accent", c, Vector3(r, r, r), Basis.IDENTITY, -1.0, 1.0, 0.0, 1.0, 6)

	func _quad(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
		var n := (b - a).cross(d - a)
		if n.length() < 1e-9:
			n = (c - b).cross(a - b)
		n = n.normalized()
		var mid := (a + b + c + d) * 0.25
		var ref := _centre
		if _centre == Vector3.INF:
			ref = _axis_a + _axis_d * (mid - _axis_a).dot(_axis_d)
		var flip := n.dot(mid - ref) < 0.0
		if flip:
			n = -n
		for v in ([a, d, c, a, c, b] if flip else [a, b, c, a, c, d]):
			st.set_normal(n)
			st.add_vertex(v)

	# ---------------------------------------------------------------- pieces
	func chest() -> void:
		var s := fit.segment(["spine_01", "spine_02", "spine_03"], fit.pos("spine_01") - Vector3(0, 0.06, 0), fit.pos("neck_01"))
		var top := 0.97 if cat != "garment" else 1.0
		tube("spine_02", "main", s, 0.0, 0.72, 0.98, 1.02, 14)
		tube("spine_02", "main", s, 0.72, top, 1.02, 0.72, 14)                          # shoulder slope
		tube("spine_02", "trim", s, top - 0.04, top + 0.03, 0.76, 0.66, 14, 0.008)      # collar
		tube("spine_02", "trim", s, -0.03, 0.04, 1.05, 1.05, 14, 0.008)                # lower rim
		var pelvis := fit.segment(["pelvis"], fit.pos("pelvis") + Vector3(0, 0.08, 0), fit.pos("pelvis") - Vector3(0, 0.22, 0), Vector3(0, 0, 1))
		match cat:
			"armor":
				# breast plate ridge and layered faulds
				var front: Vector3 = s.a + s.basis * Vector3(s.c.x, s.len * 0.55, s.c.y + s.r1.y * inflate + 0.012)
				box("spine_02", "accent" if band == 0 else "trim", front, Vector3(0.012, s.len * 0.32, 0.01), s.basis)
				tube("pelvis", "main", pelvis, 0.0, 0.55 + band * 0.12, 1.0, 1.25, 14)
				tube("pelvis", "trim", pelvis, 0.5 + band * 0.12, 0.6 + band * 0.12, 1.26, 1.3, 14, 0.004)
				if band >= 1:
					for sx in [-1.0, 1.0]:
						stud("spine_02", s.a + s.basis * Vector3(s.c.x + sx * s.r1.x * 0.55, s.len * 0.78, s.c.y + s.r1.y * inflate + 0.008), 0.016)
				if band == 2:
					dome("spine_02", "trim", front + s.basis * Vector3(0, 0.02, 0.006), Vector3(0.05, 0.05, 0.02), s.basis, -1.0, 1.0)
			"protector":
				tube("pelvis", "trim", pelvis, 0.0, 0.18, 1.08, 1.08, 14, 0.01)              # belt
				stud("pelvis", pelvis.a + pelvis.basis * Vector3(pelvis.c.x, pelvis.len * 0.09, pelvis.c.y + pelvis.r0.y * 1.15 + 0.012), 0.022)
				if band >= 1:
					for i in 4:
						for sx in [-1.0, 1.0]:
							stud("spine_02", s.a + s.basis * Vector3(s.c.x + sx * s.r1.x * 0.5, s.len * (0.3 + i * 0.16), s.c.y + s.r1.y * inflate + 0.006), 0.011)
				if band == 2:
					tube("spine_02", "trim", s, 0.88, 1.03, 1.18, 1.05, 14, 0.02)     # fur collar
			"garment":
				tube("pelvis", "main", pelvis, 0.0, 0.85, 1.05, 1.45, 14)              # robe skirt
				tube("pelvis", "trim", pelvis, 0.8, 0.88, 1.43, 1.48, 14, 0.004)
				tube("pelvis", "accent", pelvis, 0.05, 0.2, 1.08, 1.1, 14, 0.008)      # sash
				var front: Vector3 = s.a + s.basis * Vector3(s.c.x, s.len * 0.55, s.c.y + s.r1.y * inflate + 0.006)
				box("spine_02", "trim", front, Vector3(0.01, s.len * 0.45, 0.004), s.basis)

	func shoulders() -> void:
		for side: String in ["l", "r"]:
			var ua := fit.segment(["upperarm_" + side], fit.pos("upperarm_" + side), fit.pos("lowerarm_" + side))
			var c: Vector3 = fit.pos("upperarm_" + side) + Vector3(0, 0.025, 0)
			var out := (fit.pos("lowerarm_" + side) - fit.pos("upperarm_" + side)).normalized()
			var b := Basis(Vector3(0, 0, 1).cross(out).normalized() * (1.0 if side == "l" else -1.0), Vector3.UP, Vector3(0, 0, 1)).orthonormalized()
			var r: float = maxf(ua.r0.x, ua.r0.y) * inflate
			var bone: String = "upperarm_" + side
			match cat:
				"armor":
					dome(bone, "main", c, Vector3(r * 1.45, r * 1.05, r * 1.35), b, -0.15, 1.0)
					dome(bone, "trim", c - Vector3(0, 0.035, 0) + out * 0.02, Vector3(r * 1.5, r * 0.75, r * 1.4), b, -0.2, 0.3)
					if band >= 1:
						dome(bone, "main", c - Vector3(0, 0.07, 0) + out * 0.04, Vector3(r * 1.38, r * 0.7, r * 1.28), b, -0.2, 0.6)
					if band == 2:
						box(bone, "trim", c + Vector3(0, r * 1.25, 0) + out * 0.01, Vector3(0.012, 0.04, 0.05), Basis(Vector3(0, 0, 1), out.angle_to(Vector3.UP) * 0.3))
				"protector":
					dome(bone, "main", c, Vector3(r * 1.5, r * 1.1, r * 1.4), b, -0.1, 1.0)
					dome(bone, "trim", c - Vector3(0, 0.03, 0), Vector3(r * 1.55, r * 0.5, r * 1.45), b, -0.3, 0.2)
					if band >= 1:
						stud(bone, c + Vector3(0, r * 1.05, 0), 0.014)
				"garment":
					dome(bone, "main", c - Vector3(0, 0.02, 0), Vector3(r * 1.45, r * 1.0, r * 1.35), b, -0.4, 1.0)
					dome(bone, "trim", c - Vector3(0, 0.055, 0), Vector3(r * 1.5, r * 0.45, r * 1.4), b, -0.5, 0.0)
		if cat == "garment":
			# mantle collar across the shoulders
			var s := fit.segment(["spine_03"], fit.pos("spine_03"), fit.pos("neck_01"))
			tube("spine_03", "main", s, 0.25, 1.0, 1.35, 1.05, 14, 0.02)

	func hands() -> void:
		for side: String in ["l", "r"]:
			var la := fit.segment(["lowerarm_" + side], fit.pos("lowerarm_" + side), fit.pos("hand_" + side))
			var bone: String = "lowerarm_" + side
			var cuff := 1.25 if cat == "armor" else (1.12 if cat == "protector" else 1.05)
			tube(bone, "main", la, 0.35, 1.0, 1.0, 1.05, 10)
			tube(bone, "trim", la, 0.9, 1.08, cuff, cuff + 0.15, 10, 0.004)
			if cat == "armor" and band >= 1:
				tube(bone, "trim", la, 0.35, 0.42, 1.06, 1.06, 10, 0.004)
			var hb := ["hand_" + side]
			for f in ["index", "middle", "ring", "pinky"]:
				hb.append("%s_01_%s" % [f, side])
			var h := fit.segment(hb, fit.pos("hand_" + side), fit.pos("hand_" + side) + (fit.pos("hand_" + side) - fit.pos("lowerarm_" + side)).normalized() * 0.11)
			tube("hand_" + side, "main" if cat != "garment" else "accent", h, 0.0, 0.85, 1.0, 0.95, 8)
			if cat == "armor":
				var back: Vector3 = h.a + h.basis * Vector3(h.c.x, h.len * 0.4, h.c.y + h.r0.y * inflate + 0.008)
				box("hand_" + side, "accent" if band == 0 else "trim", back, Vector3(0.03, 0.035, 0.006), h.basis)

	func legs() -> void:
		for side: String in ["l", "r"]:
			var th := fit.segment(["thigh_" + side], fit.pos("thigh_" + side), fit.pos("calf_" + side))
			var ca := fit.segment(["calf_" + side], fit.pos("calf_" + side), fit.pos("foot_" + side))
			var k := 1.0 if cat != "garment" else 0.97
			tube("thigh_" + side, "main", th, 0.12, 0.92, k, k, 12)
			tube("calf_" + side, "main", ca, 0.02, 0.72, k, k * 0.95, 12)
			match cat:
				"armor":
					var knee: Vector3 = fit.pos("calf_" + side) + Vector3(0, 0.01, maxf(th.r1.y, 0.05) * inflate + 0.01)
					dome("calf_" + side, "trim", knee, Vector3(0.06, 0.07, 0.04), Basis.IDENTITY, -1.0, 1.0, -0.25, 0.25)
					tube("calf_" + side, "trim", ca, 0.66, 0.72, 1.06, 1.06, 12, 0.004)
					if band >= 1:
						tube("thigh_" + side, "trim", th, 0.12, 0.18, 1.08, 1.08, 12, 0.004)
				"protector":
					tube("thigh_" + side, "trim", th, 0.55, 0.62, 1.05, 1.05, 12, 0.004)
					tube("calf_" + side, "trim", ca, 0.3, 0.36, 1.05, 1.05, 12, 0.004)
				"garment":
					tube("calf_" + side, "trim", ca, 0.66, 0.72, 1.1, 1.1, 12, 0.004)

	func feet() -> void:
		for side: String in ["l", "r"]:
			var ft := fit.segment(["foot_" + side, "ball_" + side], fit.pos("foot_" + side) - Vector3(0, 0, 0.06), fit.pos("ball_leaf_" + side) + Vector3(0, 0, 0.02), Vector3.UP)
			var bone: String = "foot_" + side
			tube(bone, "main", ft, 0.0, 1.0, 1.0, 0.9, 10)
			var ca := fit.segment(["calf_" + side], fit.pos("calf_" + side), fit.pos("foot_" + side))
			var hi := 0.6 if cat == "armor" else (0.68 if cat == "protector" else 0.8)
			tube("calf_" + side, "main", ca, hi, 1.02, 1.02, 1.08, 10)
			tube("calf_" + side, "trim", ca, hi - 0.04, hi + 0.03, 1.12, 1.12, 10, 0.004)
			if cat == "armor":
				tube(bone, "trim", ft, 0.75, 1.0, 1.05, 0.95, 10, 0.003)

	func head() -> void:
		var hp := fit.pos("Head_2")
		var s := fit.segment(["Head_2"], hp, hp + Vector3(0, 0.25, 0))
		var c: Vector3 = s.a + Vector3(s.c.x, s.len * 0.5, s.c.y)
		var r := Vector3(s.r1.x, s.len * 0.5, s.r1.y)
		var b := Basis.IDENTITY
		var k := inflate * 1.02
		match cat:
			"armor":
				dome("Head_2", "main", c, Vector3(r.x * k, r.y * 1.18, r.z * k), b, -0.05, 1.0)
				dome("Head_2", "trim", c - Vector3(0, r.y * 0.05, 0), Vector3(r.x * k * 1.06, r.y * 0.3, r.z * k * 1.06), b, -0.2, 0.25)
				# neck guard and cheek plates
				dome("Head_2", "main", c - Vector3(0, r.y * 0.25, 0), Vector3(r.x * k * 1.05, r.y * 0.9, r.z * k * 1.05), b, -0.75, -0.05, 0.3, 0.7)
				if band >= 1:
					box("Head_2", "trim", c + Vector3(0, r.y * 1.18, 0), Vector3(0.012, 0.02, r.z * 0.9), b)       # crest
				if band == 2:
					for sx in [-1.0, 1.0]:
						box("Head_2", "trim", c + Vector3(sx * r.x * 0.75, r.y * 1.05, r.z * 0.2), Vector3(0.008, 0.06, 0.03), Basis(Vector3(0, 0, 1), sx * 0.5))
			"protector":
				dome("Head_2", "main", c, Vector3(r.x * k, r.y * 1.12, r.z * k), b, 0.05, 1.0)
				dome("Head_2", "trim", c, Vector3(r.x * k * 1.05, r.y * 0.25, r.z * k * 1.05), b, -0.1, 0.35)
				if band >= 1:
					stud("Head_2", c + Vector3(0, r.y * 0.1, r.z * k * 1.05), 0.016)
				if band == 2:
					dome("Head_2", "trim", c - Vector3(0, r.y * 0.2, 0), Vector3(r.x * k * 1.1, r.y * 0.8, r.z * k * 1.1), b, -0.6, 0.0, 0.3, 0.7)
			"garment":
				dome("Head_2", "main", c - Vector3(0, r.y * 0.05, -r.z * 0.12), Vector3(r.x * k * 1.12, r.y * 1.25, r.z * k * 1.2), b, -0.55, 1.0, 0.13, 0.87, 16)
				dome("Head_2", "trim", c - Vector3(0, r.y * 0.05, -r.z * 0.12), Vector3(r.x * k * 1.14, r.y * 1.27, r.z * k * 1.22), b, -0.55, 1.0, 0.11, 0.15, 4)
				dome("Head_2", "trim", c - Vector3(0, r.y * 0.05, -r.z * 0.12), Vector3(r.x * k * 1.14, r.y * 1.27, r.z * k * 1.22), b, -0.55, 1.0, 0.85, 0.89, 4)
				if band >= 1:
					box("Head_2", "accent", c + Vector3(0, r.y * 0.85, r.z * 0.9), Vector3(0.02, 0.02, 0.005), b)

	## Turn the collected geometry into meshes attached to the bones.
	func commit() -> void:
		for bone in parts:
			var bi := fit.sk.find_bone(bone)
			if bi < 0:
				continue
			var att := BoneAttachment3D.new()
			att.name = ArmorVisual.NODE_PREFIX + bone + "_" + str(att.get_instance_id())
			att.bone_name = bone
			fit.sk.add_child(att)
			var inv := fit.sk.get_bone_global_rest(bi).affine_inverse()
			var mesh := ArrayMesh.new()
			for role in parts[bone]:
				var st: SurfaceTool = parts[bone][role]
				st.set_material(ArmorVisual.material(cat, band, role))
				st.commit(mesh)
			var mi := MeshInstance3D.new()
			mi.mesh = mesh
			mi.transform = inv
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			att.add_child(mi)
