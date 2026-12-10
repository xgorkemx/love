class_name Mount
extends Node3D
## The animal under a riding character (Item Mall mounts, ItemMall.PETS kind
## "mount"). Added next to the rider's Avatar (on the Player, or on another
## player's node online) and follows it: the same place and heading.
##  - gait: Idle / Walk / Run picked from the real ground speed, the clip's
##    tempo scaled to it (PetModel DEFS walk_v / run_v), so hooves do not slide;
##  - the rider sits in the saddle (assets/mounts/mounts.json, measured on
##    each mesh by tools/pc/rig_mounts.py), carried by the mount's spine bone so
##    the rider rises and falls with the gallop;
##  - the Avatar plays Avatar.RIDE and its PoseLayer opens the legs round the
##    animal's barrel (girth from the same file).
## Whether a character rides, and on what, is the server's (c.pets_out.mount,
## the "pet" act; the look broadcast carries it to the other players).

const INFO := "res://assets/mounts/mounts.json"
const SEAT_UP := 0.07            # the hip joint sits this far above the saddle
const SEAT_BACK := 0.12          # and this far behind the measured point (clear of the withers)
## per-model nudges of the measured saddle [up, forward] in game metres
## (two humps: the rider sits in the dip between them)
const SEAT_ADJ := {"bactrian_camel": [-0.26, -0.24], "wild_yak": [-0.12, -0.25], "reindeer": [0.0, -0.05]}
static var _info := {}

var id := ""
var def: Dictionary               # ItemMall.PETS entry
var avatar: Avatar
var model: PetModel
var _mdef: Dictionary              # PetModel.DEFS entry
var _sk: Skeleton3D
var _spine := -1
var _seat_bone := Transform3D()   # the saddle in the spine bone's frame
var _last := Vector3.INF
var _v := 0.0
var _avatar_pos := Vector3.ZERO


static func info(model_name: String) -> Dictionary:
	if _info.is_empty() and FileAccess.file_exists(INFO):
		var d = JSON.parse_string(FileAccess.get_file_as_string(INFO))
		if d is Dictionary:
			_info = d
	return _info.get(model_name, {})


func setup(av: Avatar, mount_id: String) -> Mount:
	avatar = av
	id = mount_id
	def = ItemMall.pet(mount_id)
	model = PetModel.new()
	add_child(model)
	model.setup(String(def.model))
	_mdef = PetModel.DEFS[def.model]
	_avatar_pos = avatar.position
	add_to_group("mounts")
	var inf := info(String(def.model))
	var sc := float(_mdef.scale)
	var seat := Vector3(0, 1.4, 0) / sc
	if inf.has("seat"):
		seat = Vector3(float(inf.seat[0]), float(inf.seat[1]), float(inf.seat[2]))
	var adj: Array = SEAT_ADJ.get(String(def.model), [0.0, 0.0])
	seat += Vector3(0, float(adj[0]), float(adj[1]) - SEAT_BACK) / sc
	# the rider's thighs open round the barrel: wider animals, wider seat
	var girth := float(inf.get("girth", 0.3)) * sc
	if avatar.pose:
		avatar.pose.ride_spread = clampf(0.1 + girth * 1.1, 0.3, 0.85)
	_sk = model.model.find_child("Skeleton3D", true, false) if model.model else null
	if _sk:
		_spine = _sk.find_bone("spine")
		if _spine >= 0:
			_seat_bone = _sk.get_bone_global_rest(_spine).affine_inverse() * Transform3D(Basis(), seat)
	if _spine < 0:
		_seat_bone = Transform3D(Basis(), seat)
	_follow()
	_place_rider()
	return self


func _process(dt: float) -> void:
	if not is_instance_valid(avatar):
		queue_free()
		return
	_follow()
	# ground speed (smoothed) -> gait and its tempo
	var p := global_position
	if _last != Vector3.INF and dt > 0.0:
		var v := Vector2(p.x - _last.x, p.z - _last.z).length() / dt
		_v = lerpf(_v, minf(v, 30.0), clampf(dt * 8.0, 0.0, 1.0))
	_last = p
	if _v < 0.35:
		model.play("idle", 1.0, 0.3)
	elif _v < 4.0:
		model.play("walk", clampf(_v / float(_mdef.get("walk_v", 1.8)), 0.6, 2.2), 0.25)
	else:
		model.play("move", clampf(_v / float(_mdef.get("run_v", 9.5)), 0.6, 1.6), 0.2)
	_place_rider()


## Stand where the rider's character stands, facing where it faces.
func _follow() -> void:
	position = Vector3(_avatar_pos.x, 0.0, _avatar_pos.z)
	rotation.y = avatar.rotation.y


## The saddle, carried by the spine bone (so it bobs and pitches with the
## gait), in the rider's parent space; the Avatar is moved so its hip joint
## sits on it.
func _place_rider() -> void:
	var seat_w: Vector3
	if _sk and _spine >= 0:
		seat_w = (_sk.global_transform * _sk.get_bone_global_pose(_spine) * _seat_bone).origin
	elif _sk:
		seat_w = (_sk.global_transform * _seat_bone).origin
	else:
		seat_w = global_position + Vector3(0, 1.4, 0)
	var pelvis := _pelvis_in_avatar()
	var want := seat_w + Vector3(0, SEAT_UP, 0) - avatar.global_basis * pelvis
	var par := avatar.get_parent() as Node3D
	avatar.position = par.to_local(want) if par else want
	if avatar.pose:
		avatar.pose.ride = 1.0


## The rider's hip joint in the Avatar's own space (from the Ride clip).
func _pelvis_in_avatar() -> Vector3:
	var sk := avatar.skeleton
	if not sk:
		return Vector3(0, 0.55, 0)
	var b := sk.find_bone("pelvis")
	if b < 0:
		return Vector3(0, 0.55, 0)
	return (avatar.global_transform.affine_inverse() * sk.global_transform * sk.get_bone_global_pose(b)).origin


## Off the mount: the rider stands where it was.
func release() -> void:
	if is_instance_valid(avatar):
		avatar.position = _avatar_pos
		if avatar.pose:
			avatar.pose.ride = 0.0
	queue_free()
