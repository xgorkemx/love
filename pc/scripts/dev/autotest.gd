extends Node
## Developer self-test, inactive unless JC_TEST is set. Drives the real menus and
## the world and saves screenshots to JC_SHOTS (a directory). The password comes
## from JC_TEST_PASS and is never printed.

var shots := ""
var steps: PackedStringArray


func _ready() -> void:
	var t := OS.get_environment("JC_TEST")
	if t == "":
		set_process(false)
		return
	shots = OS.get_environment("JC_SHOTS")
	steps = t.split(",")
	get_tree().create_timer(float(OS.get_environment("JC_TIMEOUT") if OS.get_environment("JC_TIMEOUT") != "" else "600")).timeout.connect(func():
		print("AUTOTEST timeout")
		get_tree().quit(2))
	_run.call_deferred()


func snap(name: String) -> void:
	await get_tree().create_timer(float(OS.get_environment("JC_WAIT") if OS.get_environment("JC_WAIT") != "" else "1.5")).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(shots.path_join(name + ".png"))
	print("SHOT ", name, " fps=", Engine.get_frames_per_second())


func main() -> Node:
	return get_tree().current_scene


func _run() -> void:
	await get_tree().process_frame
	for s in steps:
		var a := s.split(":")
		match a[0]:
			"shot":
				await snap(a[1])
			"wait":
				await get_tree().create_timer(float(a[1])).timeout
			"screen":
				main().go(a[1])
			"login":
				var err: String = Game.login(OS.get_environment("JC_TEST_USER"), OS.get_environment("JC_TEST_PASS"))
				print("LOGIN ", "ok" if err == "" else err)
			"badlogin":
				print("BADLOGIN ", Game.login("demo", "wrong-password"))
			"server":
				Game.select_server(Game.SERVERS[int(a[1])])
			"select":
				main()._sel = int(a[1])
				main().go("select")
			"create":
				main()._app = {"archetype": a[1], "gender": a[2], "hair": int(a[3]), "hairColor": int(a[4]), "skin": int(a[5]), "outfit": int(a[6]), "hat": a[7] == "1"}
				if a.size() > 8:                 # a preset character (its hair, colour and skin)
					Avatar.take_preset(main()._app, int(a[8]))
				if a.size() > 9:
					main()._create_near = a[9] == "face"
				main().go("create")
			"spin":
				main().stage.spin = float(a[1])
			"enter":
				main()._enter_world()
				await get_tree().create_timer(1.0).timeout
				while get_tree().current_scene == null or not get_tree().current_scene.has_method("is_ready") or not get_tree().current_scene.is_ready():
					await get_tree().process_frame
			"tp":
				main().debug_teleport(Vector3(float(a[1]), 0, float(a[2])), float(a[3]) if a.size() > 3 else 0.0)
			"cam":
				main().debug_camera(float(a[1]), float(a[2]), float(a[3]))
			"call":
				main().call(a[1])
			"quit":
				get_tree().quit(0)
	get_tree().quit(0)
