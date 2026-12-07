class_name BowDraw
extends SkeletonModifier3D
## The archer's draw. Runs on the avatar's skeleton after the animation:
## the bow arm (left) is pushed out toward the target with the bow upright,
## the upper body turns side-on, the head keeps looking at the target, and the
## right hand takes an arrow to the string and pulls it back to the cheek.
## The bow's own string is hidden while drawing and drawn instead as two
## straight cords from the bow tips to the fingers, so the string really bends
## back with the hand; at the release it snaps straight and the arrow leaves.
##
## Use: Avatar.bow_draw(seconds, look) — look is the arrow's colour ("arrow",
## "gold", "red", "blue", "storm", "blast", "silver", "wind", "phantom" or an
## element), shown on the arrow in the hand while it is drawn.

const TWIST := -0.85           # upper-body turn (rad): the bow shoulder leads
const RAISE := 0.22            # share of the draw spent raising the bow
const HOLD := 0.12             # share held at full draw before the release
const SETTLE := 0.28           # seconds to fall back to the animation after a release
const ARROW_LEN := 0.82

const LOOKS := {
	"arrow": [Color(0.42, 0.3, 0.18), 0.0],
	"phys": [Color(0.42, 0.3, 0.18), 0.0],
	"gold": [Color(1.0, 0.82, 0.18), 3.2],
	"red": [Color(1.0, 0.18, 0.06), 3.4],
	"fire": [Color(1.0, 0.3, 0.06), 3.4],
	"blue": [Color(0.25, 0.6, 1.0), 3.2],
	"ice": [Color(0.4, 0.75, 1.0), 3.0],
	"storm": [Color(0.7, 0.6, 1.0), 3.6],
	"light": [Color(0.75, 0.8, 1.0), 3.4],
	"blast": [Color(1.0, 0.5, 0.08), 3.6],
	"silver": [Color(0.85, 0.92, 1.0), 2.4],
	"wind": [Color(0.55, 1.0, 0.7), 2.6],
	"phantom": [Color(0.35, 1.0, 0.9), 3.0],
}

var bow: Node3D                 # the held bow scene (child of the left hand)
var _bones := {}
var _tips: Array = []           # bow-local [top, bottom] string ends
var _string_mi: MeshInstance3D
var _string_surf := -1
var _string_old: Material
var _cords: Array = []          # two MeshInstance3D: tip -> nock
var _arrow: Node3D
var _look := ""
var _dur := 0.0
var _t := 0.0
var _w := 0.0                   # how much of the pose is ours (0..1)
var _draw := 0.0                # 0 = string at rest, 1 = full draw
var _active := false
var _settle := 0.0


static func look_colour(look: String) -> Color:
	return LOOKS.get(look, LOOKS.arrow)[0]


## An arrow along -Z (point at -Z, nock at +Z), ARROW_LEN long, its centre at
## the origin. `look` colours the shaft and makes it glow.
static func arrow_mesh(look: String) -> Node3D:
	var root := Node3D.new()
	var d: Array = LOOKS.get(look, LOOKS.arrow)
	var c: Color = d[0]
	var glow: float = d[1]
	var shaft := MeshInstance3D.new()
	var cyl := CylinderMesh.new()
	cyl.top_radius = 0.0075
	cyl.bottom_radius = 0.0075
	cyl.height = ARROW_LEN
	cyl.radial_segments = 6
	cyl.rings = 1
	shaft.mesh = cyl
	shaft.rotation.x = PI / 2
	shaft.material_override = Mats.color(Color(0.45, 0.32, 0.18) if glow == 0.0 else c.lerp(Color.WHITE, 0.25))
	if glow > 0.0:
		var sm := StandardMaterial3D.new()
		sm.albedo_color = c
		sm.emission_enabled = true
		sm.emission = c
		sm.emission_energy_multiplier = glow
		shaft.material_override = sm
	root.add_child(shaft)
	var head := MeshInstance3D.new()
	var cone := CylinderMesh.new()
	cone.top_radius = 0.0
	cone.bottom_radius = 0.022
	cone.height = 0.085
	cone.radial_segments = 4
	cone.rings = 1
	head.mesh = cone
	head.rotation.x = -PI / 2
	head.position.z = -ARROW_LEN / 2 - 0.035
	if glow > 0.0:
		head.material_override = SkillFx.glow_mat(c, glow)
	else:
		head.material_override = Mats.color(Color(0.7, 0.7, 0.75), 0.3, 0.8)
	root.add_child(head)
	# three fletches at the nock end
	var fm := Mats.color(Color(0.92, 0.9, 0.85) if glow == 0.0 else c.lerp(Color.WHITE, 0.5))
	for i in 3:
		var f := MeshInstance3D.new()
		var q := BoxMesh.new()
		q.size = Vector3(0.002, 0.03, 0.12)
		f.mesh = q
		f.material_override = fm
		var a := TAU * i / 3.0
		f.position = Vector3(cos(a) * 0.018, sin(a) * 0.018, ARROW_LEN / 2 - 0.08)
		f.rotation.z = a - PI / 2
		root.add_child(f)
	if glow > 0.0:
		var halo := MeshInstance3D.new()
		var cap := CapsuleMesh.new()
		cap.radius = 0.02
		cap.height = ARROW_LEN * 0.9
		cap.radial_segments = 8
		cap.rings = 2
		halo.mesh = cap
		halo.rotation.x = PI / 2
		halo.material_override = SkillFx.glow_mat(Color(c, 0.22), 1.4)
		halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(halo)
	return root


## Attach to `sk` for `bow_node` (the bow instanced in the left hand).
func setup(sk: Skeleton3D, bow_node: Node3D) -> void:
	bow = bow_node
	for n in ["spine_01", "spine_02", "spine_03", "neck_01", "Head", "upperarm_l", "lowerarm_l", "hand_l",
			"upperarm_r", "lowerarm_r", "hand_r", "middle_01_r", "middle_01_l"]:
		_bones[n] = sk.find_bone(n)
	_find_string()
	var cm := StandardMaterial3D.new()
	cm.albedo_color = Color(0.92, 0.88, 0.78)
	cm.roughness = 0.7
	for i in 2:
		var mi := MeshInstance3D.new()
		var cyl := CylinderMesh.new()
		cyl.top_radius = 0.0035
		cyl.bottom_radius = 0.0035
		cyl.height = 1.0
		cyl.radial_segments = 4
		cyl.rings = 1
		mi.mesh = cyl
		mi.material_override = cm
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		add_child(mi)
		_cords.append(mi)


## The bow's string: the thin 8-vertex box running tip to tip.
func _find_string() -> void:
	_tips = []
	_string_mi = null
	if not is_instance_valid(bow):
		return
	for mi: MeshInstance3D in bow.find_children("*", "MeshInstance3D", true, false):
		var xf := Transform3D()
		var node: Node = mi
		while node != bow and node != null:
			xf = (node as Node3D).transform * xf
			node = node.get_parent()
		for s in mi.mesh.get_surface_count():
			var v: PackedVector3Array = mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]
			if v.size() != 8:
				continue
			var box := AABB(v[0], Vector3.ZERO)
			for p in v:
				box = box.expand(p)
			if box.size.y > 0.6 and box.size.x < 0.02 and box.size.z < 0.02:
				var c := box.get_center()
				_tips = [xf * Vector3(c.x, box.end.y, c.z), xf * Vector3(c.x, box.position.y, c.z)]
				_string_mi = mi
				_string_surf = s
				return
	# no string mesh: guess from the bow's height
	var aabb := AABB()
	for mi: MeshInstance3D in bow.find_children("*", "MeshInstance3D", true, false):
		aabb = aabb.merge(mi.transform * mi.get_aabb())
	_tips = [Vector3(0, aabb.end.y * 0.95, 0.05), Vector3(0, aabb.position.y * 0.95, 0.05)]


func is_drawing() -> bool:
	return _active


## Raise, draw for `dur` seconds and release (the caller fires the arrow then).
func shoot(dur: float, look: String) -> void:
	_dur = maxf(dur, 0.2)
	_t = 0.0
	_active = true
	_settle = 0.0
	if _arrow == null or _look != look:
		if _arrow:
			_arrow.queue_free()
		_arrow = arrow_mesh(look)
		_arrow.visible = false
		add_child(_arrow)
		_look = look
	_hide_string(true)


func _hide_string(on: bool) -> void:
	if not is_instance_valid(_string_mi) or _string_surf < 0:
		return
	if on:
		var cur := _string_mi.get_surface_override_material(_string_surf)
		if cur != null and cur.has_meta("bow_hidden"):
			return
		_string_old = cur
		var m := StandardMaterial3D.new()
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		m.albedo_color = Color(0, 0, 0, 0)
		m.set_meta("bow_hidden", true)
		_string_mi.set_surface_override_material(_string_surf, m)
	else:
		var cur := _string_mi.get_surface_override_material(_string_surf)
		if cur != null and cur.has_meta("bow_hidden"):
			_string_mi.set_surface_override_material(_string_surf, _string_old)


func _process(dt: float) -> void:
	if _active:
		_t += dt
		var f := _t / _dur
		_w = smoothstep(0.0, 1.0, clampf(f / RAISE, 0.0, 1.0))
		_draw = clampf((f - RAISE) / (1.0 - RAISE - HOLD), 0.0, 1.0)
		_draw = 1.0 - pow(1.0 - _draw, 2.0)
		if _t >= _dur:
			_active = false
			_settle = SETTLE
			_draw = 0.0
	elif _settle > 0.0:
		_settle = maxf(_settle - dt, 0.0)
		_w = smoothstep(0.0, 1.0, _settle / SETTLE)
		_draw = 0.0
		if _settle == 0.0:
			_w = 0.0
			_hide_string(false)
			for c in _cords:
				c.visible = false
	if _arrow:
		_arrow.visible = _active


func _process_modification() -> void:
	if _w <= 0.001 or not is_instance_valid(bow):
		return
	var sk := get_skeleton()
	if sk == null or _bones.get("hand_r", -1) < 0:
		return
	var w := _w
	# --- body: turn the bow shoulder toward the target, the head back to it
	var sl := sk.get_bone_global_pose(_bones.upperarm_l).origin
	var sr := sk.get_bone_global_pose(_bones.upperarm_r).origin
	var up := Vector3.UP
	var fwd := up.cross(sr - sl)
	fwd.y = 0.0
	fwd = fwd.normalized() if fwd.length() > 0.001 else Vector3(0, 0, 1)
	var right := fwd.cross(up).normalized()          # the archer's right
	var split := {"spine_01": 0.25, "spine_02": 0.35, "spine_03": 0.4, "neck_01": -0.55, "Head": -0.45}
	for n in split:
		_turn(sk, _bones[n], up, TWIST * float(split[n]) * w)
	# --- aim: the arrow's line passes just under the right eye, straight ahead
	var head := sk.get_bone_global_pose(_bones.Head).origin
	var anchor := head + right * 0.035 - up * 0.05 + fwd * 0.07
	var aim := fwd
	sl = sk.get_bone_global_pose(_bones.upperarm_l).origin
	var arm_l := _len(sk, "upperarm_l", "lowerarm_l") + _len(sk, "lowerarm_l", "hand_l")
	var grip := _point_at(anchor, aim, sl, arm_l * 0.96)
	# bow arm
	_ik(sk, "upperarm_l", "lowerarm_l", "hand_l", grip - aim * 0.02, sl - up * 0.35 - right * 0.3, w)
	# bow upright, string side toward the archer, a slight cant
	var by := (up + right * 0.12).normalized()
	var bz := -aim
	var bx := by.cross(bz).normalized()
	bz = bx.cross(by).normalized()
	var want_bow := Basis(bx, by, bz)
	var mount := Avatar.mount("bow").basis
	_set_global_rot(sk, _bones.hand_l, want_bow * mount.inverse(), w)
	# where the string is now
	var hand_l := sk.get_bone_global_pose(_bones.hand_l)
	var bow_xf := hand_l * Avatar.mount("bow")
	var top: Vector3 = bow_xf * _tips[0]
	var bot: Vector3 = bow_xf * _tips[1]
	var rest := (top + bot) * 0.5
	# string hand: from the string at rest back to the anchor
	var nock := rest.lerp(anchor - aim * 0.02, _draw)
	if not _active:
		nock = rest
	var fing := _len(sk, "hand_r", "middle_01_r") * 1.05
	var wrist := nock - aim * fing - up * 0.015
	var sr2 := sk.get_bone_global_pose(_bones.upperarm_r).origin
	_ik(sk, "upperarm_r", "lowerarm_r", "hand_r", wrist, sr2 + right * 0.4 - up * 0.05 - aim * 0.3, w)
	# fingers toward the bow, palm down
	var hr := sk.get_bone_global_pose(_bones.hand_r)
	var fdir := (sk.get_bone_global_pose(_bones.middle_01_r).origin - hr.origin).normalized()
	var to := (rest - hr.origin).normalized() if _draw < 0.05 else aim
	var turn := Quaternion(fdir, to) if fdir.dot(to) < 0.9999 else Quaternion()
	_set_global_rot(sk, _bones.hand_r, Basis(turn) * hr.basis.orthonormalized(), w)
	# real finger position after the hand turned
	hr = sk.get_bone_global_pose(_bones.hand_r)
	var tipf := hr.origin + (sk.get_bone_global_pose(_bones.middle_01_r).origin - hr.origin) * 1.05
	var pull := tipf if (_active and w > 0.5) else rest
	_place_cord(_cords[0], top, pull)
	_place_cord(_cords[1], bot, pull)
	for c in _cords:
		c.visible = true
	if _arrow:
		var dir := (rest - tipf).normalized() if _draw < 0.05 else ((hand_l * Avatar.mount("bow")).origin - tipf).normalized()
		_arrow.transform = Transform3D(_look_basis(-dir), tipf + dir * (ARROW_LEN / 2.0))


func _len(sk: Skeleton3D, a: String, b: String) -> float:
	return sk.get_bone_global_pose(_bones[a] if _bones.has(a) else sk.find_bone(a)).origin.distance_to(
		sk.get_bone_global_pose(_bones[b] if _bones.has(b) else sk.find_bone(b)).origin)


## The point on the line p + d*t (t > 0) at distance r from c (or the nearest).
static func _point_at(p: Vector3, d: Vector3, c: Vector3, r: float) -> Vector3:
	var m := p - c
	var b := m.dot(d)
	var disc := b * b - (m.length_squared() - r * r)
	if disc < 0.0:
		return p + d * maxf(-b, 0.05)
	return p + d * maxf(-b + sqrt(disc), 0.05)


func _turn(sk: Skeleton3D, b: int, axis: Vector3, angle: float) -> void:
	if b < 0 or absf(angle) < 0.0001:
		return
	var g := sk.get_bone_global_pose(b)
	_set_global_rot(sk, b, Basis(axis, angle) * g.basis.orthonormalized(), 1.0)


## Give bone `b` the skeleton-space rotation `basis`, blended by `w` with what
## it has now.
func _set_global_rot(sk: Skeleton3D, b: int, basis: Basis, w: float) -> void:
	var par := sk.get_bone_parent(b)
	var pb := sk.get_bone_global_pose(par).basis.orthonormalized() if par >= 0 else Basis()
	var local := Quaternion((pb.inverse() * basis.orthonormalized()).orthonormalized())
	var cur := sk.get_bone_pose_rotation(b)
	sk.set_bone_pose_rotation(b, cur.slerp(local, w) if w < 0.999 else local)


## Two-bone IK: put the end of upper->lower->end at `target`, the elbow toward `pole`.
func _ik(sk: Skeleton3D, upper: String, lower: String, end: String, target: Vector3, pole: Vector3, w: float) -> void:
	var u: int = _bones[upper]
	var l: int = _bones[lower]
	var e: int = _bones[end]
	var a := sk.get_bone_global_pose(u).origin
	var b := sk.get_bone_global_pose(l).origin
	var c := sk.get_bone_global_pose(e).origin
	var la := a.distance_to(b)
	var lb := b.distance_to(c)
	var to_t := target - a
	var d := clampf(to_t.length(), absf(la - lb) + 0.001, la + lb - 0.001)
	var n := to_t.normalized()
	var m := (pole - a) - n * (pole - a).dot(n)
	if m.length() < 0.0001:
		m = n.cross(Vector3.UP)
	m = m.normalized()
	var cos_a := clampf((la * la + d * d - lb * lb) / (2.0 * la * d), -1.0, 1.0)
	var elbow := a + n * la * cos_a + m * la * sqrt(1.0 - cos_a * cos_a)
	var q1 := _arc((b - a).normalized(), (elbow - a).normalized())
	_set_global_rot(sk, u, Basis(q1) * sk.get_bone_global_pose(u).basis.orthonormalized(), w)
	b = sk.get_bone_global_pose(l).origin
	c = sk.get_bone_global_pose(e).origin
	var goal := a + n * d
	var q2 := _arc((c - b).normalized(), (goal - b).normalized())
	_set_global_rot(sk, l, Basis(q2) * sk.get_bone_global_pose(l).basis.orthonormalized(), w)


static func _arc(from: Vector3, to: Vector3) -> Quaternion:
	if from.dot(to) > 0.99999:
		return Quaternion()
	if from.dot(to) < -0.99999:
		var ax := from.cross(Vector3.UP)
		if ax.length() < 0.001:
			ax = from.cross(Vector3.RIGHT)
		return Quaternion(ax.normalized(), PI)
	return Quaternion(from, to)


static func _look_basis(fwd: Vector3) -> Basis:
	# -Z along fwd
	var z := -fwd.normalized()
	var x := Vector3.UP.cross(z)
	if x.length() < 0.001:
		x = Vector3.RIGHT
	x = x.normalized()
	return Basis(x, z.cross(x), z)


func _place_cord(mi: MeshInstance3D, a: Vector3, b: Vector3) -> void:
	var d := b - a
	var len := maxf(d.length(), 0.001)
	var y := d / len
	var x := y.cross(Vector3.FORWARD)
	if x.length() < 0.001:
		x = y.cross(Vector3.RIGHT)
	x = x.normalized()
	var z := x.cross(y)
	mi.transform = Transform3D(Basis(x, y * len, z), (a + b) * 0.5)
