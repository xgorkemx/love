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
		"idle": "sitting", "move": "standing", "act": "shake", "h": 0.78},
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
