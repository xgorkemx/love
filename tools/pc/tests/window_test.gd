extends SceneTree
## The shared window handling (GameWindow), the interface language and the
## smallest text size, in the real game (windowed, single player on the
## hudtest account, which run_tests.sh backs up and restores; settings.cfg is
## removed after the run): every window has the handling; the inventory is
## dragged by its title with the mouse, stays where it was left, is kept on
## the screen, comes forward on a click; a merchant's window still stands
## beside the bag; the saved places can be forgotten; Türkçe translates the
## windows and comes back to English; no label or button is smaller than
## UI.MIN_TEXT; at 150 % the windows still open on the screen.
## Screenshots go to $SHOTS (default user://test_shots/window/), none with NOSHOTS=1.
##   godot --path pc -s ../tools/pc/tests/window_test.gd

var fails := 0
var passes := 0
var shots := ""
var w
var hud
var GW
var ST
var U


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


func button(at: Vector2, down: bool) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.pressed = down
	e.button_mask = MOUSE_BUTTON_MASK_LEFT if down else 0
	e.position = at
	e.global_position = at
	Input.parse_input_event(e)
	await process_frame


func move(from: Vector2, to: Vector2, steps := 6) -> void:
	for i in range(1, steps + 1):
		var e := InputEventMouseMotion.new()
		var at := from.lerp(to, float(i) / steps)
		e.position = at
		e.global_position = at
		e.relative = (to - from) / steps
		e.button_mask = MOUSE_BUTTON_MASK_LEFT
		Input.parse_input_event(e)
		await process_frame


## Press at `from`, move to `to`, let go.
func drag(from: Vector2, to: Vector2) -> void:
	await button(from, true)
	await move(from, to)
	await button(to, false)
	await frames(2)


func _go() -> void:
	GW = load("res://scripts/ui/game_window.gd")
	ST = load("res://scripts/logic/settings.gd")
	U = load("res://scripts/ui/ui.gd")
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
	if OS.get_environment("NOSHOTS") != "1":
		shots = OS.get_environment("SHOTS") if OS.get_environment("SHOTS") != "" else ProjectSettings.globalize_path("user://test_shots/window")
		DirAccess.make_dir_recursive_absolute(shots)
	ST.erase_section("windows")
	var vp: Vector2 = root.get_viewport().get_visible_rect().size

	# 1: every window has the handling
	var wins := {"inventory": hud._inv, "shop": hud.shop, "skills": hud.skill_window, "character": hud.char_window,
		"alchemy": hud.alchemy, "settings": hud.settings, "pet": hud.pet_window, "teleport": hud.teleport_window,
		"quest_log": hud.quests.log_win, "npc_dialog": hud.quests.dialog, "mall": hud.mall._mall}
	var missing := []
	for k in wins:
		var g = GW.of(wins[k])
		if g == null or g.id != k:
			missing.append(k)
	check(1, "every window has the shared handling", missing.is_empty(), "(%d windows; missing %s)" % [wins.size(), missing])

	# 2: the inventory opens with a fade and ends fully shown
	var inv: Control = hud._inv
	hud.toggle_inventory()
	await process_frame
	var a0: float = inv.modulate.a
	await frames(30)
	check(2, "a window fades in and ends fully shown", inv.visible and a0 < 0.9 and is_equal_approx(inv.modulate.a, 1.0), "(alpha %.2f -> %.2f)" % [a0, inv.modulate.a])
	await shot("01_inventory")

	# 3: dragged by its title strip with the mouse
	var p0: Vector2 = inv.position
	var grip: Vector2 = inv.global_position + Vector2(70, 22)
	await drag(grip, grip + Vector2(-180, 60))
	var p1: Vector2 = inv.position
	check(3, "the title strip drags the window", p1.distance_to(p0 + Vector2(-180, 60)) < 2.0 and Rect2(Vector2.ZERO, vp).grow(-100).has_point(p0 + inv.size / 2.0),
		"(%s -> %s; it opened in the middle)" % [p0, p1])
	check(4, "its place is saved in settings.cfg", GW.saved("inventory").distance_to(p1) < 0.5, "(%s)" % GW.saved("inventory"))
	# 5: a press below the title strip does not move it
	var body: Vector2 = inv.global_position + Vector2(inv.size.x * 0.5, inv.size.y - 6)
	await drag(body, body + Vector2(90, -50))
	check(5, "the body of a window does not drag it", inv.position.distance_to(p1) < 0.5, "(%s)" % inv.position)

	# 6: closed and opened again, it stands where it was left
	hud.toggle_inventory()
	await frames(3)
	inv.position = Vector2(41, 43)
	hud.toggle_inventory()
	await frames(4)
	check(6, "it opens again where it was left", inv.visible and inv.position.distance_to(p1) < 0.5, "(%s, left at %s)" % [inv.position, p1])

	# 7: it cannot be dragged off the screen
	grip = inv.global_position + Vector2(70, 22)
	await drag(grip, Vector2(vp.x + 400, vp.y + 300))
	var on: bool = inv.position.x <= vp.x - 79.0 and inv.position.y <= vp.y - 39.0 and inv.position.x + inv.size.x >= 79.0 and inv.position.y >= 0.0
	check(7, "it stays on the screen", on, "(%s of %s)" % [inv.position, vp])
	await shot("02_inventory_at_the_edge")
	grip = inv.global_position + Vector2(70, 22)
	await drag(grip, Vector2(vp.x * 0.62, vp.y * 0.2))

	# 8-9: a click brings a window in front of the others
	hud.toggle_character()
	await frames(6)
	var ch: Control = hud.char_window
	ch.position = inv.position + Vector2(-ch.size.x * 0.5, 60)
	await frames(2)
	var only_inv: Vector2 = Vector2(inv.global_position.x + inv.size.x - 40, inv.global_position.y + inv.size.y - 12)
	await button(only_inv, true)
	await button(only_inv, false)
	await frames(2)
	check(8, "a click brings the inventory in front", inv.get_index() > ch.get_index(), "(inventory %d, character %d)" % [inv.get_index(), ch.get_index()])
	var only_ch: Vector2 = ch.global_position + Vector2(16, ch.size.y - 10)
	await button(only_ch, true)
	await button(only_ch, false)
	await frames(2)
	check(9, "and a click on the other brings that one forward", ch.get_index() > inv.get_index() and hud.skill_tip.get_index() > ch.get_index(),
		"(inventory %d, character %d, tooltip %d)" % [inv.get_index(), ch.get_index(), hud.skill_tip.get_index()])
	await shot("03_two_windows")
	hud.toggle_character()
	await frames(2)

	# 10: a merchant's window still stands beside the bag, not on it
	hud.toggle_inventory()
	await frames(2)
	var keeper: Node3D = null
	for n in w.npcs:
		if n.has_meta("shop") and (keeper == null or String(n.get_meta("shop")) == "weaponsmith"):
			keeper = n
	w.debug_teleport(keeper.global_position + keeper.global_transform.basis.z * 2.5, 0.0)
	await frames(10)
	hud.open_shop(keeper)
	await frames(8)
	var sr: Rect2 = hud.shop.get_global_rect()
	var ir: Rect2 = inv.get_global_rect()
	check(10, "a merchant's window stands beside the bag", hud.shop.visible and inv.visible and not sr.intersects(ir) and Rect2(Vector2.ZERO, vp).encloses(sr),
		"(shop %s, bag %s)" % [sr, ir])
	await shot("04_shop_and_bag")
	hud.shop.close()
	hud.toggle_inventory()
	await frames(2)

	# 11: forgetting the places
	GW.reset_all()
	check(11, "Reset forgets every saved place", GW.saved("inventory") == Vector2.INF and not ST.get_value("windows", "inventory", null) is Vector2)

	# 12-14: Türkçe
	hud.settings.open()
	await frames(4)
	await shot("05_settings_english")
	ST.set_language("tr")
	await frames(4)
	var title: Label = null
	for l in inv.find_children("*", "Label", true, false):
		if l.text == "Inventory":
			title = l
	check(12, "Türkçe: the texts are found in the table", TranslationServer.get_locale().begins_with("tr") and U.t("Inventory") == "Envanter"
		and U.t("Page %d") % 2 == "Sayfa 2" and U.t("Reset to defaults") == "Varsayılanlara dön", "(%s, %s)" % [TranslationServer.get_locale(), U.t("Inventory")])
	check(13, "a label keeps its English text and shows the Turkish one", title != null and title.text == "Inventory" and title.atr(title.text) == "Envanter")
	hud.settings._tabs.current_tab = 1
	await frames(4)
	await shot("06_settings_turkish")
	hud.settings.close()
	hud.toggle_inventory()
	await frames(6)
	await shot("07_inventory_turkish")
	hud.toggle_inventory()
	hud.teleport_window.open("dunhuang")
	await frames(6)
	await shot("08_teleport_turkish")
	hud.teleport_window.close()
	ST.set_language("en")
	await frames(3)
	check(14, "and English comes back", TranslationServer.get_locale().begins_with("en") and U.t("Inventory") == "Inventory" and title.atr(title.text) == "Inventory")

	# 15: no label or button of the HUD is smaller than the smallest text size
	var small := []
	var counted := 0
	for c in hud.root.find_children("*", "Control", true, false):
		if c is Label or c is Button:
			counted += 1
			var fs: int = c.get_theme_font_size("font_size")
			if fs < U.MIN_TEXT:
				small.append("%s (%d)" % [hud.root.get_path_to(c), fs])
	check(15, "no text is smaller than %d px" % U.MIN_TEXT, small.is_empty(), "(%d labels and buttons; %s)" % [counted, ", ".join(small.slice(0, 6))])

	# 16: at 150 % the windows open on the (smaller) screen
	ST.set_value("video", "ui_scale", 1.5)
	ST.apply_ui_scale()
	await frames(4)
	var vp2: Vector2 = root.get_viewport().get_visible_rect().size
	var off := []
	hud.toggle_inventory()
	hud.toggle_skills()
	hud.settings.open()
	await frames(6)
	for c in [inv, hud.skill_window, hud.settings]:
		var r: Rect2 = c.get_global_rect()
		if r.position.y < -0.5 or r.position.x > vp2.x - 79.0 or r.position.y > vp2.y - 39.0 or r.end.x < 79.0:
			off.append("%s %s" % [c.name, r])
	check(16, "at 150 % the windows open on the screen", vp2.x < vp.x and off.is_empty(), "(screen %s; %s)" % [vp2, off])
	await shot("09_at_150_percent")
	hud.settings.close()
	hud.toggle_skills()
	hud.toggle_inventory()
	ST.set_value("video", "ui_scale", 1.0)
	ST.apply_ui_scale()
	GW.reset_all()
	await frames(4)

	printerr("window_test: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
