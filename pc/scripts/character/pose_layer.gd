class_name PoseLayer
extends SkeletonModifier3D
## Procedural touches on top of the playing clip (runs after the
## AnimationPlayer, before skinning):
##   - a forward lean while running (a real runner leans 5-7 degrees into the
##     run from the ankles; the clip runs upright), eased in and out;
##   - the riding seat (ride > 0): legs astride the mount's back, knees bent
##     and thighs spread, the body slightly forward over the withers.
## Rotations are given about the character's own axes (forward / up / side)
## and turned into each bone's local frame through its parent's current pose.

const LEAN_RUN := 0.11            # radians, ~6 degrees
const RUN_CLIPS := [&"Run", &"Jog_Fwd", &"Sprint"]

var avatar: Node                  # Avatar (reads its current clip)
var ride := 0.0                   # 0 = on foot, 1 = in the saddle
var ride_spread := 0.42           # thigh spread (radians) for the mount's girth
var _lean := 0.0
var _fwd := Vector3(0, 0, 1)      # skeleton space
var _up := Vector3.UP
var _side := Vector3.RIGHT
var _out := 1.0
var _ids := {}


func _ready() -> void:
	var sk := get_skeleton()
	if not sk:
		return
	for n in ["pelvis", "spine_01", "spine_02", "neck_01", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r",
			"upperarm_l", "upperarm_r"]:
		_ids[n] = sk.find_bone(n)
	# the character's forward: from the ankle toward the toes, at rest
	var f := sk.find_bone("foot_l")
	var b := sk.find_bone("ball_l")
	if f >= 0 and b >= 0:
		var d := sk.get_bone_global_rest(b).origin - sk.get_bone_global_rest(f).origin
		d.y = 0.0
		if d.length() > 0.001:
			_fwd = d.normalized()
	_side = _up.cross(_fwd).normalized()       # rotating about it tips the top toward _fwd
	# which way is "out" for the left leg (+1 when the left thigh is on +_side)
	var tl := sk.find_bone("thigh_l")
	if tl >= 0:
		_out = 1.0 if sk.get_bone_global_rest(tl).origin.dot(_side) > 0.0 else -1.0


## A preset's fit build: bone index -> its own uniform local scale (Avatar.build_scales),
## set again every frame after the clip.
var _build := {}


func set_build(scales: Dictionary) -> void:
	var sk := get_skeleton()
	if sk:
		for i: int in _build:
			if not scales.has(i):
				sk.set_bone_pose_scale(i, Vector3.ONE)
	_build = scales.duplicate()


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if sk:
		for i: int in _build:
			var f: float = _build[i]
			sk.set_bone_pose_scale(i, Vector3(f, f, f))
	if not sk or _ids.is_empty():
		return
	var running := false
	if avatar and avatar.anim:
		running = avatar.anim.current_animation in RUN_CLIPS
	var want := LEAN_RUN if running and ride <= 0.0 else 0.0
	_lean = move_toward(_lean, want, delta * 0.6) if delta > 0.0 else want
	if _lean > 0.0005:
		_turn(sk, "spine_01", _side, _lean * 0.6)
		_turn(sk, "spine_02", _side, _lean * 0.4)
		_turn(sk, "neck_01", _side, -_lean * 0.7)      # the eyes stay on the road
	if ride > 0.0:
		_seat(sk, ride)


## Astride (on the Ride clip, which sits as on a chair with the hands
## forward on the reins): the thighs tip down from the hip and open round
## the mount's barrel, the lower legs hang a little forward, the hands come
## down to the withers, the back leans into the ride.
func _seat(sk: Skeleton3D, k: float) -> void:
	for s in ["l", "r"]:
		var sgn := 1.0 if s == "l" else -1.0
		_turn(sk, "thigh_" + s, _side, 0.62 * k)                    # down
		_turn(sk, "thigh_" + s, _up, sgn * _out * ride_spread * k)  # apart
		_turn(sk, "thigh_" + s, _fwd, sgn * _out * 0.12 * k)        # rolled out
		_turn(sk, "calf_" + s, _side, -0.3 * k)                     # lower leg forward
		_turn(sk, "foot_" + s, _side, -0.25 * k)                    # heel down, toes up
		_turn(sk, "upperarm_" + s, _side, 0.35 * k)                 # hands lower, on the reins
	_turn(sk, "spine_01", _side, 0.1 * k)


## Rotate bone `bn` by `ang` about `axis` given in skeleton space.
func _turn(sk: Skeleton3D, bn: String, axis: Vector3, ang: float) -> void:
	var i: int = _ids.get(bn, -1)
	if i < 0:
		return
	var p := sk.get_bone_parent(i)
	var pg := sk.get_bone_global_pose(p).basis.get_rotation_quaternion() if p >= 0 else Quaternion()
	var r := Quaternion(axis.normalized(), ang)
	var q := pg.inverse() * r * pg * sk.get_bone_pose_rotation(i)
	sk.set_bone_pose_rotation(i, q.normalized())
