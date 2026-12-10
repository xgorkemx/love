class_name TeleportManager
extends Node
## Plays one city journey from the client side (TeleportWindow's Confirm):
##  1. checks again here (the server checks for real), locks the character
##     (no walking, clicking, skills or position reports) and gathers the
##     spell at its feet (TeleportEffect.charge);
##  2. fades the screen to a pale blue-white;
##  3. asks for the journey: online the game server checks the route and the
##     gold, takes the fee, moves its copy of the character and saves it
##     (tp_result); single player does the same here (Player.city_teleport);
##  4. on success the character is put down on the destination's platform,
##     the camera follows, the arrival flash plays and the screen clears;
##     on failure the spell fizzles, the screen clears and nothing is lost;
##  5. the character is let go.

signal finished(res: Dictionary)

const FADE_OUT := 0.35
const HOLD := 0.7            # time in the white while the destination streams in
const FADE_IN := 0.6
const ANSWER_TIMEOUT := 8.0

var player: Player
var world: Node3D
var busy := false
var _overlay: ColorRect
var _overlay_l: Label
var _rid := 0
var _answer: Dictionary = {}
var _waiting_rid := -1


func setup(p: Player, w: Node3D, ui_root: Control) -> void:
	player = p
	world = w
	_overlay = ColorRect.new()
	_overlay.color = Color(0.86, 0.93, 1.0, 0.0)
	_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.visible = false
	_overlay.z_index = 100
	ui_root.add_child(_overlay)
	_overlay_l = UI.label("", 40, Color(0.75, 0.55, 0.15), true)
	_overlay_l.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_overlay_l.offset_left = -400
	_overlay_l.offset_right = 400
	_overlay_l.offset_top = -30
	_overlay_l.offset_bottom = 30
	_overlay_l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_overlay_l.add_theme_color_override("font_shadow_color", Color(1, 1, 1, 0.6))
	_overlay_l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.add_child(_overlay_l)


## Online: the game server's answers come here (NetClient.teleport_result).
func on_server_result(res: Dictionary) -> void:
	if _waiting_rid == -1:
		# a late answer (after the time-out): the server has moved us, follow it
		if bool(res.get("ok", false)) and res.get("pos") is Vector3:
			player.arrive_at(res.pos, float(res.get("yaw", 0.0)))
			player.message.emit(String(res.get("msg", "")), UI.GOLD)
		return
	_answer = res
	_waiting_rid = -1


## Start the journey to `to`. Returns false when it cannot start.
func start(to: String) -> bool:
	if busy:
		return false
	var pre := TeleportDatabase.check(player.c, player.global_position, to)
	if not pre.ok:
		player.message.emit(String(pre.msg), UI.RED)
		return false
	if player.casting != "":
		player.message.emit("Finish your skill first.", UI.RED)
		return false
	_run(String(pre.from), to)
	return true


func _run(from: String, to: String) -> void:
	busy = true
	player.travel_lock = true
	player.velocity = Vector3.ZERO
	player.message.emit("The teleporter of %s opens the way to %s…" % [TeleportDatabase.city_name(from), TeleportDatabase.city_name(to)], UI.BLUE)
	var fx := TeleportEffect.new()
	world.add_child(fx)
	fx.global_position = player.global_position
	fx.charge(TeleportDatabase.CHARGE_TIME)
	Sound.play("cast", 0.8, -4.0)
	await get_tree().create_timer(TeleportDatabase.CHARGE_TIME).timeout
	# the jump: flash and fade to white
	_overlay_l.text = TeleportDatabase.city_name(to)
	_overlay_l.modulate.a = 0.0
	_overlay.visible = true
	var tw := create_tween()
	tw.tween_property(_overlay, "color:a", 1.0, FADE_OUT)
	await tw.finished
	var res := await _ask(to)
	if bool(res.get("ok", false)):
		fx.burst()
		if player.online():
			var at: Vector3 = res.get("pos", TeleportDatabase.gate_pos(to))
			if world.get("terrain"):
				at.y = world.terrain.height_at(at.x, at.z) + 0.05
			player.arrive_at(at, float(res.get("yaw", 0.0)))
		var arrive := TeleportEffect.new()
		world.add_child(arrive)
		arrive.global_position = player.global_position
		create_tween().tween_property(_overlay_l, "modulate:a", 1.0, 0.25)
		await get_tree().create_timer(HOLD).timeout
		arrive.burst()
		Sound.play("levelup", 1.3, -8.0)
		player.message.emit(String(res.get("msg", "You arrive in %s." % TeleportDatabase.city_name(to))), UI.GOLD)
		player.changed.emit()
	else:
		fx.fizzle()
		player.message.emit(String(res.get("msg", "The journey failed.")), UI.RED)
	var tw2 := create_tween()
	tw2.tween_property(_overlay, "color:a", 0.0, FADE_IN)
	tw2.parallel().tween_property(_overlay_l, "modulate:a", 0.0, FADE_IN * 0.6)
	await tw2.finished
	_overlay.visible = false
	player.travel_lock = false
	busy = false
	finished.emit(res)


## The journey itself: the game server's answer online, here in single player.
func _ask(to: String) -> Dictionary:
	if not player.online():
		var r := player.city_teleport(to)
		if r.ok:
			player.save()
		return r
	_rid += 1
	_answer = {}
	_waiting_rid = _rid
	player.net_sink.call({"t": "tp", "to": to, "rid": _rid})
	var t := 0.0
	while _waiting_rid != -1 and t < ANSWER_TIMEOUT:
		await get_tree().process_frame
		t += get_process_delta_time()
	if _waiting_rid != -1:
		_waiting_rid = -1
		return {"ok": false, "msg": "The teleporter did not answer. Nothing was paid; try again."}
	return _answer
