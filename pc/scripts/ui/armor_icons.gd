class_name ArmorIcons
extends SubViewport
## Renders the real 3D look of each shop armour piece into a small icon (the
## piece alone, body hidden), once, and caches it. ItemIcon asks for these;
## until an icon is ready it shows the vector pictogram.

signal icon_ready(key: String)

const PX := 128
static var _inst: ArmorIcons
static var _cache := {}

var _queue: Array[String] = []
var _busy := false
var _avatar: Avatar
var _cam: Camera3D
var _stage: Node3D


## The cached icon, or null (rendering is then queued).
static func icon(key: String) -> Texture2D:
	if _cache.has(key):
		return _cache[key]
	_instance().request(key)
	return null


static func instance() -> ArmorIcons:
	return _instance()


static func _instance() -> ArmorIcons:
	if _inst and is_instance_valid(_inst):
		return _inst
	_inst = ArmorIcons.new()
	(Engine.get_main_loop() as SceneTree).root.add_child.call_deferred(_inst)
	return _inst


func _init() -> void:
	size = Vector2i(PX, PX)
	transparent_bg = true
	own_world_3d = true
	msaa_3d = Viewport.MSAA_4X
	render_target_update_mode = SubViewport.UPDATE_DISABLED


func _ready() -> void:
	_stage = Node3D.new()
	add_child(_stage)
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.75, 0.75, 0.78)
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	var we := WorldEnvironment.new()
	we.environment = env
	_stage.add_child(we)
	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-35, 35, 0)
	key.light_energy = 1.7
	_stage.add_child(key)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-20, 200, 0)
	rim.light_energy = 1.1
	rim.light_color = Color(0.7, 0.8, 1.0)
	_stage.add_child(rim)
	_cam = Camera3D.new()
	_cam.fov = 22.0
	_stage.add_child(_cam)
	_cam.current = true
	_avatar = Avatar.new()
	_stage.add_child(_avatar)
	_avatar.setup({"archetype": "western", "gender": "male", "outfit": 0})
	_avatar.anim.stop()
	_pump()


func request(key: String) -> void:
	if not _cache.has(key) and not _queue.has(key):
		_queue.append(key)
	if is_inside_tree():
		_pump()


func _pump() -> void:
	if _busy or _queue.is_empty() or not _avatar:
		return
	_busy = true
	var key: String = _queue.pop_front()
	if key.begins_with("pet:"):
		await _pet_icon(key)
		_busy = false
		_pump()
		return
	var it := Items.item(key)
	if it.has("jewel"):
		await _jewel_icon(key)
		_busy = false
		_pump()
		return
	if it.has("model"):
		await _model_icon(key, String(it.model))
		_busy = false
		_pump()
		return
	var slot := String(it.get("slot", ""))
	# "avatar:<gender>:<item id>": a dress is the whole figure, a hat or an
	# attachment is shown on its own
	var costume := key.begins_with("avatar:")
	var extra := ""
	if costume:
		var g := key.get_slice(":", 1)
		var it_ := ItemMall.item(g, key.get_slice(":", 2))
		extra = String(it_.get("sub", "dress")) if it_.get("sub", "dress") != "dress" else ""
		var lk: Dictionary = Avatar.look_of({"gender": g, "avatar": key.get_slice(":", 2) if extra == "" else ""})
		var app := {"gender": g, "hair": lk.hair, "hairColor": lk.hairColor, "skin": 0}
		app[ItemMall.SLOT_KEY.get(it_.get("sub", "dress"), "avatar")] = key.get_slice(":", 2)
		_avatar.setup(app)
	elif _avatar.appearance.get("avatar", "") != "" or _avatar.appearance.get("gender", "") != "male" \
			or _avatar.appearance.has("avatar_hat") or _avatar.appearance.has("avatar_att"):
		_avatar.setup({"archetype": "western", "gender": "male", "outfit": 0})
	_avatar.anim.stop()
	_avatar.skeleton.reset_bone_poses()
	if costume:                                  # a standing pose, not the T-pose
		_avatar.anim.play(&"Idle")
		_avatar.anim.seek(0.4, true)
		_avatar.anim.pause()
	else:
		_avatar.set_equipment({slot: key})
	await get_tree().process_frame
	# hide the body, frame the piece
	var box := AABB()
	var first := true
	for mi: MeshInstance3D in _avatar.skeleton.find_children("*", "MeshInstance3D", true, false):
		var armour := mi.visible and ((costume and extra == "") or String(mi.name).begins_with("X_" if extra != "" else "A_"))
		mi.visible = armour
		if armour:
			var b: AABB = mi.global_transform * mi.get_aabb()
			box = b if first else box.merge(b)
			first = false
	if costume and extra == "":
		box = AABB(Vector3(-0.32, 0.0, -0.2), Vector3(0.64, 1.86, 0.4))
	if slot == "shoulders" or slot == "hands":
		# both sides of a pair are far apart in the rest pose: frame one side
		var x0 := maxf(box.position.x, box.get_center().x + 0.05)
		box = AABB(Vector3(x0, box.position.y, box.position.z), Vector3(box.end.x - x0, box.size.y, box.size.z))
	var dir := Vector3(0.45, 0.3, 1.0).normalized() if not costume else Vector3(0.3, 0.12, 1.0).normalized()
	if slot == "shoulders" or slot == "hands":
		dir = Vector3(0.15, 0.25, 1.0).normalized()
	elif extra == "hat":
		dir = Vector3(0.55, 0.3, 1.0).normalized()
	elif extra == "attachment":
		dir = Vector3(0.45, 0.2, -1.0).normalized()      # seen from behind
	var radius := maxf(box.size.length() * 0.5, 0.05)
	var dist := radius / sin(deg_to_rad(_cam.fov * 0.5)) * 1.02
	var centre := box.get_center()
	_cam.look_at_from_position(centre + dir * dist, centre, Vector3.UP)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img := get_texture().get_image()
	if img:
		_cache[key] = ImageTexture.create_from_image(img)
		icon_ready.emit(key)
	_busy = false
	_pump()


## A held item (weapon / shield) by its model, tilted across the frame.
func _model_icon(key: String, model: String) -> void:
	var ps := Props.weapon(model)
	if ps == null:
		return
	_avatar.visible = false
	var w: Node3D = ps.instantiate()
	_stage.add_child(w)
	var shield := String(Items.item(key).get("slot", "")) == "shield"
	w.rotation_degrees = Vector3(0, -25, 0) if shield else Vector3(0, -70 if model.contains("bow") else -20, -38 if not model.contains("bow") else -30)
	await get_tree().process_frame
	var box := AABB()
	var first := true
	for mi: MeshInstance3D in w.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = mi.global_transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	var radius := maxf(box.size.length() * 0.5, 0.05)
	var dist := radius / sin(deg_to_rad(_cam.fov * 0.5)) * (0.82 if shield else 0.72)
	var centre := box.get_center()
	_cam.look_at_from_position(centre + Vector3(0, 0.05, 1.0).normalized() * dist, centre, Vector3.UP)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img := get_texture().get_image()
	if img:
		_cache[key] = ImageTexture.create_from_image(img)
		icon_ready.emit(key)
	w.queue_free()
	_avatar.visible = true


## A jeweller's piece (JewelryShop) by its model: rings and earrings a little
## turned, the necklace seen from the front and slightly above.
func _jewel_icon(key: String) -> void:
	var ps := JewelryShop.scene(key)
	if ps == null:
		return
	_avatar.visible = false
	var w: Node3D = ps.instantiate()
	_stage.add_child(w)
	var slot := String(Items.item(key).get("slot", ""))
	w.rotation_degrees = {"ring": Vector3(-12, -28, 0), "earring": Vector3(0, -30, 0)}.get(slot, Vector3(0, 0, 0))
	await get_tree().process_frame
	var box := AABB()
	var first := true
	for mi: MeshInstance3D in w.find_children("*", "MeshInstance3D", true, false):
		var b: AABB = mi.global_transform * mi.get_aabb()
		box = b if first else box.merge(b)
		first = false
	var radius := maxf(box.size.length() * 0.5, 0.005)
	var dist := radius / sin(deg_to_rad(_cam.fov * 0.5)) * 0.78
	var centre := box.get_center()
	var dir := Vector3(0, 0.55, 1.0).normalized() if slot == "necklace" else Vector3(0, 0.15, 1.0).normalized()
	_cam.near = 0.002
	_cam.look_at_from_position(centre + dir * dist, centre, Vector3.UP)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img := get_texture().get_image()
	if img:
		_cache[key] = ImageTexture.create_from_image(img)
		icon_ready.emit(key)
	_cam.near = 0.05
	w.queue_free()
	_avatar.visible = true


## "pet:<id>": the pet's model, three-quarter view.
func _pet_icon(key: String) -> void:
	var pt := ItemMall.pet(key.get_slice(":", 1))
	if pt.is_empty():
		return
	_avatar.visible = false
	var pm := PetModel.new()
	_stage.add_child(pm)
	pm.setup(pt.model)
	pm.play("idle" if pt.model != "dog" else "move", 1.0, 0.0)
	pm.anim.seek(0.5, true)
	pm.anim.pause()
	await get_tree().process_frame
	var h := float(pm.def.h)
	if pm.def.get("mount", false):              # long animals: frame the length
		h = maxf(h, float(Mount.info(String(pt.model)).get("len", 2.0)) * float(pm.def.scale) * 0.75)
	var centre := Vector3(0, float(pm.def.h) * 0.5, 0)
	var dist := h * 0.62 / sin(deg_to_rad(_cam.fov * 0.5))
	_cam.look_at_from_position(centre + Vector3(0.75, 0.35, 1.0).normalized() * dist, centre, Vector3.UP)
	render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img := get_texture().get_image()
	if img:
		_cache[key] = ImageTexture.create_from_image(img)
		icon_ready.emit(key)
	pm.queue_free()
	_avatar.visible = true
