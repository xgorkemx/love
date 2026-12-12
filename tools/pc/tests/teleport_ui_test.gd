extends SceneTree
## City teleport in the real game (windowed, single player on the hudtest
## account, which run_tests.sh backs up and restores): walk up to the
## Dunhuang teleporter, see the prompt, open the window with E, check the
## destination, fee and gold (and the warning when the gold is short, with
## the real economy), confirm, see the character locked while the spell
## gathers, arrive on the Constantinople platform with the camera behind it,
## walk on; then click the Constantinople teleporter, talk to it (G), confirm
## and arrive back in Dunhuang. Screenshots go to $SHOTS (default user://test_shots/teleport/),
## none with NOSHOTS=1.
##   godot --path pc -s ../tools/pc/tests/teleport_ui_test.gd
## With the user argument "art" it renders the two city pictures of the
## teleport window instead (pc/assets/ui/teleport/*.jpg) and quits.

var fails := 0
var passes := 0
var shots := ""
var w
var hud
var TD
var EC


func _initialize() -> void:
	_go.call_deferred()


func check(n: int, what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  #%d %s %s" % ["PASS" if ok else "FAIL", n, what, info])


func frames(n: int) -> void:
	for i in n:
		await process_frame


func shot(name: String) -> void:
	if shots == "":
		return
	await RenderingServer.frame_post_draw
	root.get_viewport().get_texture().get_image().save_png(shots.path_join(name + ".png"))


func key(k: Key) -> void:
	var e := InputEventKey.new()
	e.keycode = k
	e.physical_keycode = k
	e.pressed = true
	Input.parse_input_event(e)
	await process_frame
	var u := e.duplicate()
	u.pressed = false
	Input.parse_input_event(u)
	await process_frame


func click_at(world_pos: Vector3) -> void:
	var cam: Camera3D = root.get_viewport().get_camera_3d()
	var sp := cam.unproject_position(world_pos)
	for down in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		e.position = sp
		e.global_position = sp
		Input.parse_input_event(e)
		await process_frame


func _go() -> void:
	TD = load("res://scripts/logic/teleport_database.gd")
	EC = load("res://scripts/logic/economy.gd")
	var G = root.get_node("Game")
	G.account = "hudtest"
	G.select_server(G.SERVERS[0])
	G.current = G.characters[0]
	change_scene_to_file("res://scenes/world.tscn")
	while current_scene == null or not current_scene.get("_ready_done"):
		await process_frame
	w = current_scene
	hud = w.hud
	w.time_of_day = 15.0
	w._apply_time()
	await frames(30)
	if "art" in OS.get_cmdline_user_args():
		await _art()
		quit(0)
		return
	if OS.get_environment("NOSHOTS") != "1":
		shots = OS.get_environment("SHOTS") if OS.get_environment("SHOTS") != "" else ProjectSettings.globalize_path("user://test_shots/teleport")
		DirAccess.make_dir_recursive_absolute(shots)
	var p = w.player
	# both teleporters stand in the client's world, each with its platform
	var tp := {}
	for n in w.npcs:
		if n.has_meta("teleport"):
			tp[String(n.get_meta("teleport"))] = n
	check(1, "the client shows a teleporter NPC in both cities", tp.has("dunhuang") and tp.has("constantinople"))
	check(2, "each city has its teleport platform", w.has_node("TeleportGate_dunhuang") and w.has_node("TeleportGate_constantinople"))
	# --- Dunhuang: walk up to the teleporter by clicking it
	var npc: Node3D = tp.dunhuang
	w.debug_teleport(npc.global_position + Vector3(-9, 0, 3), PI / 2)
	await frames(20)
	await click_at(npc.global_position + Vector3(0, 1.0, 0))
	var t0 := Time.get_ticks_msec()
	# 8 s is plenty at a normal frame rate; on a loaded machine the walk is
	# given as long as the character is still on its way (at most 90 s)
	while not hud.teleport_window.visible and (Time.get_ticks_msec() - t0 < 8000
			or (is_finite(p._move_to.x) and Time.get_ticks_msec() - t0 < 90000)):
		await process_frame
	check(3, "clicking the Dunhuang teleporter walks there and opens the teleport window", hud.teleport_window.visible,
		"(%.1f m from it)" % p.global_position.distance_to(npc.global_position))
	hud.teleport_window.close()
	await frames(2)
	check(4, "by the teleporter the prompt offers the journey", String(hud._prompt.text).contains("Teleport") and String(hud._prompt.text).contains("Constantinople"),
		"(%s)" % hud._prompt.text)
	await shot("01_dunhuang_teleporter")
	await key(KEY_E)
	await frames(3)
	var win = hud.teleport_window
	check(5, "E opens the window: destination Constantinople only", win.visible and win.from == "dunhuang" and win.to == "constantinople"
		and String(win._name_l.text) == "CONSTANTINOPLE" and win._art.texture != null)
	# the real economy: short of gold, then enough
	var test0: bool = EC.TEST_MODE
	EC.TEST_MODE = false
	var gold_keep := int(p.c.get("gold", 0))
	p.c.gold = 100
	win.refresh()
	await frames(2)
	check(6, "short of gold: a warning and no Confirm", win._ok.disabled and win._warn.visible and String(win._warn.text).contains("Not enough"),
		"(%s)" % win._warn.text)
	await shot("02_window_short_of_gold")
	var fee: int = TD.fee("dunhuang", "constantinople")
	p.c.gold = fee + 777
	win.refresh()
	await frames(2)
	check(7, "the window shows the fee and the gold", not win._ok.disabled and String(win._fee_l.text).contains(EC.fmt(fee))
		and String(win._gold_l.text).contains(EC.fmt(fee + 777)))
	await shot("03_window")
	var pos0: Vector3 = p.global_position
	win._ok.pressed.emit()
	await frames(10)
	check(8, "Confirm: the character is locked while the spell gathers", hud.teleport.busy and p.travel_lock)
	await click_at(p.global_position + Vector3(6, 0, 6))
	await frames(20)
	check(9, "no walking while locked", Vector2(p.global_position.x - pos0.x, p.global_position.z - pos0.z).length() < 0.05)
	await shot("04_spell")
	while hud.teleport.busy:
		await process_frame
	var g2: Vector3 = TD.gate_pos("constantinople")
	var flat := Vector2(p.global_position.x - g2.x, p.global_position.z - g2.z).length()
	check(10, "arrived on the Constantinople platform", flat < 0.05 and absf(p.global_position.y - w.terrain.height_at(g2.x, g2.z)) < 0.3,
		"(%.2f m off, area %s)" % [flat, w.area_name(p.global_position)])
	check(11, "the fee was paid once", int(p.c.gold) == 777, "(%d)" % int(p.c.gold))
	check(12, "the character is free again", not p.travel_lock)
	var cam: Camera3D = root.get_viewport().get_camera_3d()
	var on_screen: Vector2 = cam.unproject_position(p.global_position + Vector3(0, 1, 0))
	var vp: Vector2 = root.get_viewport().get_visible_rect().size
	check(13, "the camera followed (close behind, character on screen)", cam == p.camera and cam.global_position.distance_to(p.global_position) < 30.0
		and Rect2(vp * 0.2, vp * 0.6).has_point(on_screen), "(%.1f m)" % cam.global_position.distance_to(p.global_position))
	await frames(20)
	await shot("05_constantinople_arrival")
	# walk on
	var at: Vector3 = p.global_position
	p._move_to = at + Vector3(4, 0, 0)
	await frames(90)
	check(14, "the character walks after arriving", Vector2(p.global_position.x - at.x, p.global_position.z - at.z).length() > 2.0)
	# --- Constantinople: talk to its teleporter (G)
	var npc2: Node3D = tp.constantinople
	w.debug_teleport(npc2.global_position + Vector3(0, 0, 2.5), PI)
	await frames(10)
	check(15, "the Constantinople prompt offers Dunhuang", String(hud._prompt.text).contains("Dunhuang"), "(%s)" % hud._prompt.text)
	await key(KEY_G)
	await frames(3)
	check(16, "G at the Constantinople teleporter opens its window: destination Dunhuang only", win.visible and win.from == "constantinople"
		and win.to == "dunhuang" and String(win._name_l.text) == "DUNHUANG")
	await shot("06_constantinople_window")
	p.c.gold = fee + 10
	win.refresh()
	win._ok.pressed.emit()
	await frames(5)
	while hud.teleport.busy:
		await process_frame
	var g1: Vector3 = TD.gate_pos("dunhuang")
	check(17, "arrived back on the Dunhuang platform", Vector2(p.global_position.x - g1.x, p.global_position.z - g1.z).length() < 0.05
		and int(p.c.gold) == 10, "(%s)" % w.area_name(p.global_position))
	await frames(20)
	await shot("07_dunhuang_arrival")
	EC.TEST_MODE = test0
	p.c.gold = gold_keep
	# away from the teleporters E is the hotbar slot again
	w.debug_teleport(Vector3(0, 0, 40), PI)
	await frames(5)
	await key(KEY_E)
	await frames(3)
	check(18, "away from a teleporter E does not open the window", not win.visible)
	printerr("teleport_ui_test: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)


## The two pictures of the teleport window, rendered from the game (no HUD).
func _art() -> void:
	hud.visible = false
	for ch in hud.get_children():
		if ch is CanvasItem:
			ch.visible = false
	var out := ProjectSettings.globalize_path("res://assets/ui/teleport")
	DirAccess.make_dir_recursive_absolute(out)
	var views := {
		"dunhuang": [Vector3(30, 0, 70), Vector3(-6, 28, 118), Vector3(0, 8, 0)],
		"constantinople": [Vector3(1200, 0, 0), Vector3(1150, 60, 70), Vector3(1260, 12, -25)],
	}
	for id in views:
		var v: Array = views[id]
		w.debug_teleport(v[0], PI)
		w.debug_camera(v[1].x, v[1].y, v[1].z)
		w._debug_cam.look_at(v[2])
		await frames(80)
		await RenderingServer.frame_post_draw
		var img: Image = root.get_viewport().get_texture().get_image()
		var sz := img.get_size()
		var h := int(sz.x * 190.0 / 400.0)
		img = img.get_region(Rect2i(0, (sz.y - h) / 2, sz.x, h))
		img.resize(800, 380, Image.INTERPOLATE_LANCZOS)
		img.save_jpg(out.path_join(id + ".jpg"), 0.86)
		print("ART ", id)
