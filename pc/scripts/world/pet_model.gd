class_name PetModel
extends Node3D
## One Item Mall pet's 3D model (assets/pets/*.glb, supplied by the project
## owner, see CREDITS.md): loaded, scaled to its in-game size, turned to face
## +Z, with its clips looping and the horizontal root motion of travelling clips
## removed (the Pet node does the moving).

## file, scale, yaw (to face +Z), lift (metres added under the model), the clips
## used while idle / moving / acting, and the in-game height (metres, for icons).
const DEFS := {
	"bee": {"file": "res://assets/pets/bee.glb", "scale": 0.022, "yaw": 0.0, "lift": 0.0,
		"idle": "hover", "move": "hover", "act": "hover", "h": 0.55},
	"hummingbird": {"file": "res://assets/pets/hummingbird.glb", "scale": 4.0, "yaw": 0.0, "lift": 0.0,
		"idle": "hover", "move": "flight", "act": "hover", "h": 0.4, "lock": ["flight"]},
	"penguin": {"file": "res://assets/pets/penguin.glb", "scale": 1.3, "yaw": 0.0, "lift": 0.0,
		"idle": "continuous_spin", "move": "skating", "act": "skating", "h": 0.55, "lock": ["skating"]},
	"dog": {"file": "res://assets/pets/dog.glb", "scale": 0.9, "yaw": 0.0, "lift": 0.0,
		"idle": "sitting", "move": "run", "stand": "standing", "act": "shake", "h": 0.78, "gait": true},
	# CC0 animals from Mint rigged onto the project's four-legged skeletons
	# (tools/pc/rig_pets.py): Idle / Walk / Run and three attacks
	"corgi": {"file": "res://assets/pets/corgi.glb", "scale": 0.368, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.50},
	"ferret": {"file": "res://assets/pets/ferret.glb", "scale": 0.265, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.36},
	"piglet": {"file": "res://assets/pets/piglet.glb", "scale": 0.344, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.46},
	"kitten": {"file": "res://assets/pets/kitten.glb", "scale": 0.360, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.40},
	"red_panda": {"file": "res://assets/pets/red_panda.glb", "scale": 0.414, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.46},
	"tiger": {"file": "res://assets/pets/tiger.glb", "scale": 0.882, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.98},
	"lynx": {"file": "res://assets/pets/lynx.glb", "scale": 0.648, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.72},
	"fox": {"file": "res://assets/pets/fox.glb", "scale": 0.456, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.62},
	"bear_cub": {"file": "res://assets/pets/bear_cub.glb", "scale": 0.583, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.78},
	"wild_dog": {"file": "res://assets/pets/wild_dog.glb", "scale": 0.545, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Attack", "acts": ["Attack", "Attack2", "Attack3"], "h": 0.74},
	# Item Mall mounts (tools/pc/rig_mounts.py): CC0 animals on the horse /
	# cat / wolf skeletons. h = in-game height (head or antler tips);
	# "run_v" / "walk_v": the ground speed (m/s) at which the clip plays at
	# speed 1 (Mount scales the playback to the real speed, so hooves do not slide)
	"arabian_horse": {"file": "res://assets/mounts/arabian_horse.glb", "scale": 0.933, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.20, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"black_stallion": {"file": "res://assets/mounts/black_stallion.glb", "scale": 0.975, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.30, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"steppe_horse": {"file": "res://assets/mounts/steppe_horse.glb", "scale": 0.869, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.05, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"bactrian_camel": {"file": "res://assets/mounts/bactrian_camel.glb", "scale": 1.102, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.60, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"dromedary": {"file": "res://assets/mounts/dromedary.glb", "scale": 1.081, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.55, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"wild_yak": {"file": "res://assets/mounts/wild_yak.glb", "scale": 0.848, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.00, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"zebra": {"file": "res://assets/mounts/zebra.glb", "scale": 0.890, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.10, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"reindeer": {"file": "res://assets/mounts/reindeer.glb", "scale": 0.996, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 2.35, "mount": true, "walk_v": 1.8, "run_v": 9.5},
	"war_tiger": {"file": "res://assets/mounts/war_tiger.glb", "scale": 1.619, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 1.80, "mount": true, "walk_v": 2.0, "run_v": 8.0},
	"dire_wolf": {"file": "res://assets/mounts/dire_wolf.glb", "scale": 1.398, "yaw": 0.0, "lift": 0.0,
		"idle": "Idle", "walk": "Walk", "move": "Run", "act": "Idle", "h": 1.90, "mount": true, "walk_v": 2.0, "run_v": 8.0},
}

var def: Dictionary
var anim: AnimationPlayer
var model: Node3D
var _clip := ""


func setup(kind: String) -> void:
	def = DEFS[kind]
	var ps: PackedScene = load(def.file)
	model = ps.instantiate()
	model.scale = Vector3.ONE * float(def.scale)
	model.rotation.y = float(def.yaw)
	model.position.y = float(def.lift)
	add_child(model)
	anim = model.find_child("AnimationPlayer", true, false)
	if anim:
		_fix_clips(anim, model, def.get("lock", []))
		if def.get("gait", false):
			_make_run(anim, model)
	play("idle")


## Play the clip of a role ("idle", "move", "act") or a clip by name.
func play(role: String, speed := 1.0, blend := 0.25) -> void:
	if not anim:
		return
	var clip := String(def.get(role, role))
	if not anim.has_animation(clip):
		return
	anim.speed_scale = speed
	if clip == _clip and anim.is_playing():
		return
	_clip = clip
	anim.play(clip, blend)


## Play clip `clip` from its start (an attack: each bite restarts it).
## Returns its length in seconds (0 when the model has no such clip).
func restart(clip: String, speed := 1.0) -> float:
	if not anim or not anim.has_animation(clip):
		return 0.0
	anim.speed_scale = speed
	_clip = clip
	anim.play(clip, 0.08)
	anim.seek(0.0, true)
	return anim.get_animation(clip).length / maxf(speed, 0.01)


## All clips loop; position tracks of the root and its direct children keep
## their first key's x / z (travelling clips play on the spot), and in the
## `lock` clips their rotation keeps its first key too (no circling). Done once
## per imported resource.
static func _fix_clips(ap: AnimationPlayer, root: Node, lock: Array) -> void:
	var sk: Skeleton3D = null
	for s in root.find_children("*", "Skeleton3D", true, false):
		sk = s
		break
	for lib_name in ap.get_animation_library_list():
		var lib := ap.get_animation_library(lib_name)
		if lib.has_meta("pet_fixed"):
			continue
		lib.set_meta("pet_fixed", true)
		for an in lib.get_animation_list():
			var a := lib.get_animation(an)
			a.loop_mode = Animation.LOOP_LINEAR
			if not sk:
				continue
			for t in a.get_track_count():
				var ty := a.track_get_type(t)
				if ty != Animation.TYPE_POSITION_3D and not (ty == Animation.TYPE_ROTATION_3D and String(an) in lock):
					continue
				var bone := sk.find_bone(String(a.track_get_path(t).get_concatenated_subnames()))
				if bone < 0:
					continue
				var par := sk.get_bone_parent(bone)
				if par >= 0 and sk.get_bone_parent(par) >= 0:
					continue
				if a.track_get_key_count(t) == 0:
					continue
				if ty == Animation.TYPE_ROTATION_3D:
					var q0: Quaternion = a.track_get_key_value(t, 0)
					for k in a.track_get_key_count(t):
						a.track_set_key_value(t, k, q0)
					continue
				var p0: Vector3 = a.track_get_key_value(t, 0)
				for k in a.track_get_key_count(t):
					var p: Vector3 = a.track_get_key_value(t, k)
					a.track_set_key_value(t, k, Vector3(p0.x, p.y, p0.z))


## Four-legged models with no running clip (the dog): build a trot from the
## standing pose. Diagonal legs move together (left front with right hind);
## each leg swings about the body's side axis, the lower joint folds while the
## leg comes forward, the body rocks a little and the tail wags.
const GAIT_PERIOD := 0.46
static func _make_run(ap: AnimationPlayer, root: Node) -> void:
	var sk: Skeleton3D = null
	for s in root.find_children("*", "Skeleton3D", true, false):
		sk = s
		break
	if not sk or not ap.has_animation("standing") or ap.has_animation("run"):
		return
	var base: Animation = ap.get_animation("standing")
	var run: Animation = base.duplicate(true)
	run.length = GAIT_PERIOD
	run.loop_mode = Animation.LOOP_LINEAR
	var side := Vector3.RIGHT          # the model faces +Z, up is +Y
	# bone prefix -> [phase, swing (deg), fold joint, fold (deg)]
	var legs := {
		"L_shoulder_jnt": [0.0, 26.0, "L_elbow_jnt", -38.0],
		"R_hip_jnt": [0.0, 24.0, "R_ankle_jnt", 34.0],
		"R_shoulder_jnt": [0.5, 26.0, "R_elbow_jnt", -38.0],
		"L_hip_jnt": [0.5, 24.0, "L_ankle_jnt", 34.0],
	}
	var keys := 12
	for leg in legs:
		var cfg: Array = legs[leg]
		_wave(run, sk, base, leg, side, keys, func(t: float) -> float:
			return deg_to_rad(cfg[1]) * sin(TAU * (t + cfg[0])))
		_wave(run, sk, base, cfg[2], side, keys, func(t: float) -> float:
			return deg_to_rad(cfg[3]) * maxf(0.0, cos(TAU * (t + cfg[0]))))
	_wave(run, sk, base, "spine_1_jnt", side, keys, func(t: float) -> float:
		return deg_to_rad(3.0) * sin(TAU * t * 2.0))
	_wave(run, sk, base, "neck_base_jnt", side, keys, func(t: float) -> float:
		return deg_to_rad(-4.0) * sin(TAU * t * 2.0))
	_wave(run, sk, base, "tail_1_jnt", Vector3.UP, keys, func(t: float) -> float:
		return deg_to_rad(18.0) * sin(TAU * t))
	var lib := ap.get_animation_library(ap.find_animation_library(base))
	lib.add_animation("run", run)


## Replace (or add) the rotation track of the bone whose name starts with
## `prefix`: the standing pose turned by f(t) about `axis` (skeleton space).
static func _wave(run: Animation, sk: Skeleton3D, base: Animation, prefix: String, axis: Vector3, keys: int, f: Callable) -> void:
	var bone := -1
	for i in sk.get_bone_count():
		if sk.get_bone_name(i).begins_with(prefix):
			bone = i
			break
	if bone < 0:
		return
	var bname := sk.get_bone_name(bone)
	var track := -1
	for t in run.get_track_count():
		if run.track_get_type(t) == Animation.TYPE_ROTATION_3D and String(run.track_get_path(t).get_concatenated_subnames()) == bname:
			track = t
			break
	var q0 := sk.get_bone_rest(bone).basis.get_rotation_quaternion()
	if track >= 0:
		if run.track_get_key_count(track) > 0:
			q0 = run.track_get_key_value(track, 0)
		while run.track_get_key_count(track) > 0:
			run.track_remove_key(track, 0)
	else:
		var prefix_path := ""
		for t in run.get_track_count():
			prefix_path = String(run.track_get_path(t)).get_slice(":", 0)
			break
		track = run.add_track(Animation.TYPE_ROTATION_3D)
		run.track_set_path(track, NodePath(prefix_path + ":" + bname))
	# the axis in the bone's own frame (its global rest orientation)
	var g := sk.get_bone_global_rest(bone).basis.orthonormalized()
	var local_axis := (g.inverse() * axis).normalized()
	for k in keys + 1:
		var t := float(k) / keys
		run.rotation_track_insert_key(track, t * run.length, q0 * Quaternion(local_axis, f.call(t)))
	# drop any position/scale keys past the new length
	for tr in run.get_track_count():
		for k in range(run.track_get_key_count(tr) - 1, -1, -1):
			if run.track_get_key_time(tr, k) > run.length + 0.001:
				run.track_remove_key(tr, k)

