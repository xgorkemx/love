class_name Hud
extends CanvasLayer
## In-game interface: character frame (HP/MP), target frame, bottom action bar
## (hotkey slots, cooldowns, full-width EXP bar), chat window, floating damage numbers, minimap and a small
## menu (inventory / back to character select / quit).

var player: Player
var world: Node3D
var status: CharacterStatus
var _tframe: PanelContainer
var _t_name: Label
var _t_hp: ProgressBar
var skill_bar: SkillBar
var shop: ShopWindow
var mall: ItemMallWindow
var _prompt: Label
var chat: ChatWindow
var _float_root: Control
var _floats: Array = []
var _minimap: RoundMinimap
var pet_bar: PetBar
var pet_window: PetWindow
var map_art: WorldMapArt
var _world_map: WorldMapWindow
var _clock: Label
var _menu: PanelContainer
var _inv: InventoryWindow
var alchemy: AlchemyWindow
var _buffs: Label
var root: Control
var skill_window: SkillWindow
var char_window: CharacterWindow
var quests: QuestUI
var teleport_window: TeleportWindow
var teleport: TeleportManager
var settings: SettingsWindow
var party: PartyUI
var _fps: Label
var skill_tip: SkillTooltip
var _effect_bar: HBoxContainer          # the player's buffs / shield / infusion
var _target_fx: HBoxContainer           # the target's status effects


func setup(p: Player, w: Node3D) -> void:
	player = p
	world = w
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UI.theme()
	add_child(root)
	_float_root = Control.new()
	_float_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_float_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_float_root)
	skill_tip = SkillTooltip.new()
	_build_char_frame()
	_build_target_frame()
	_build_skillbar()
	_build_log()
	_build_minimap()
	_build_menu()
	_build_inventory()
	_build_shop()
	_build_mall()
	_build_teleport()
	skill_window = SkillWindow.new()
	root.add_child(skill_window)
	skill_window.setup(player, skill_tip)
	p.skill_window_toggle.connect(toggle_skills)
	p.skills_changed.connect(func(): skill_bar.rebuild_slots())
	root.add_child(skill_tip)
	char_window = CharacterWindow.new()
	root.add_child(char_window)
	char_window.setup(player)
	quests = QuestUI.new()
	root.add_child(quests)
	quests.setup(player, self)
	settings = SettingsWindow.new()
	root.add_child(settings)
	settings.setup()
	settings.gfx_changed.connect(world.apply_gfx)
	_fps = UI.label("", 13, UI.GREEN)
	_fps.add_theme_constant_override("outline_size", 4)
	_fps.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_fps.position = Vector2(370, 8)
	_fps.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_fps)
	root.add_child(pet_window)
	pet_window.setup(player)
	pet_bar.setup(player, pet_window)
	_attach_windows()
	p.changed.connect(_refresh)
	p.message.connect(log_msg)
	p.floating.connect(_spawn_float)
	p.target_changed.connect(_on_target)
	_refresh()
	status.snap()
	skill_bar.snap()
	_on_target(null)
	chat.post("system", "Welcome to %s, %s." % [Game.server.get("name", "the realm"), p.c.name], UI.GOLD)
	if Game.online:
		chat.post("system", "Online: the game server runs this world and keeps your character. P: party · /who · /invite <name> · /trade <name>", UI.MUTED)
	else:
		chat.post("system", "Single player: your character is saved on this PC. To play together, enter a game server address on the realm screen and sign in there.", UI.MUTED)
	chat.post("system", "Left-click: move / target • double-click or F: attack • 1-0, Q, E: skill bar (F1-F5: bar page 1-5) • S: skills (hold S to walk back) • Tab: next target • right-drag: camera • I: inventory • K: alchemy • M: map • G: talk • L: quests • P: party • Enter: chat", UI.MUTED)
	if Economy.TEST_MODE:
		chat.post("system", "Test mode: unlimited gold. Skill points are real: earn them from kills and levels. /level <1-24> sets your level.", UI.MUTED)


func _bar(col: Color, w: float, h: float) -> ProgressBar:
	var b := ProgressBar.new()
	b.custom_minimum_size = Vector2(w, h)
	b.show_percentage = false
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.05, 0.04, 0.03, 0.85)
	bg.border_color = UI.GOLD_DIM
	bg.set_border_width_all(1)
	bg.set_corner_radius_all(2)
	var fg := StyleBoxFlat.new()
	fg.bg_color = col
	fg.set_corner_radius_all(2)
	b.add_theme_stylebox_override("background", bg)
	b.add_theme_stylebox_override("fill", fg)
	return b


func _over(bar: ProgressBar) -> Label:
	var l := UI.label("", 12, UI.PAPER)
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	bar.add_child(l)
	return l


func _build_char_frame() -> void:
	status = CharacterStatus.new()
	status.position = Vector2(10, 8)
	root.add_child(status)
	status.set_appearance(player.c)
	_buffs = status.buffs_label
	_buffs.visible = false
	status.show_exp(false)          # EXP lives in the full-width bar under the action bar
	_effect_bar = HBoxContainer.new()
	_effect_bar.add_theme_constant_override("separation", 3)
	_effect_bar.position = Vector2(status.position.x + CharacterStatus.SIZE.x + 8, 14)
	root.add_child(_effect_bar)


func _build_target_frame() -> void:
	var v := UI.vbox(4)
	_t_name = UI.label("", 16, UI.PAPER, true)
	_t_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_t_name)
	_t_hp = _bar(Color("a8322a"), 300, 14)
	v.add_child(_t_hp)
	_target_fx = HBoxContainer.new()
	_target_fx.add_theme_constant_override("separation", 4)
	_target_fx.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(_target_fx)
	_tframe = UI.panel(v, 0.75)
	_tframe.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_tframe.position = Vector2(-170, 14)
	root.add_child(_tframe)


func _build_skillbar() -> void:
	skill_bar = SkillBar.new()
	root.add_child(skill_bar)
	skill_bar.setup(player, self)


func _build_log() -> void:
	chat = ChatWindow.new()
	root.add_child(chat)
	chat.player_name = player.c.name
	chat.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	chat.position = Vector2(10, root.get_viewport_rect().size.y - SkillBar.BAR_H - SkillBar.EXP_H - 14 - ChatWindow.H)
	root.resized.connect(func(): chat.position.y = root.size.y - SkillBar.BAR_H - SkillBar.EXP_H - 14 - ChatWindow.H)
	chat.command.connect(_chat_command)


## Every window gets the shared handling (GameWindow): drag by the title,
## a remembered place, kept on the screen, brought forward by a click, a
## fade when it opens. The character and alchemy windows move by their own
## title bars; alchemy also has its own opening movement.
func _attach_windows() -> void:
	GameWindow.attach(_inv, "inventory", {"centre": true})
	GameWindow.attach(shop, "shop")
	GameWindow.attach(skill_window, "skills")
	GameWindow.attach(char_window, "character", {"drag": false})
	GameWindow.attach(alchemy, "alchemy", {"drag": false, "fade": false})
	GameWindow.attach(settings, "settings")
	GameWindow.attach(pet_window, "pet")
	GameWindow.attach(teleport_window, "teleport")
	GameWindow.attach(quests.log_win, "quest_log")
	GameWindow.attach(quests.dialog, "npc_dialog", {"remember": false})
	GameWindow.attach(mall._mall, "mall")
	# tooltips stay above whichever window is in front
	root.move_child(skill_tip, -1)


## System and combat lines from the game go to the chat box. Damage, loot and
## EXP lines land in the Combat tab, everything else in System.
## Multiplayer: the party window (P), member frames, trade window, popups.
func setup_online(o: Online) -> void:
	party = PartyUI.new()
	root.add_child(party)
	party.setup(self, o)
	GameWindow.attach(party.window, "party")
	GameWindow.attach(party.trade, "trade")
	chat.send_hook = func(t: String) -> bool:
		if not o.net.is_online():
			return false
		o.net.send({"t": "chat", "text": t})
		return true
	o.net.status_changed.connect(func(s: String): chat.post("system", s, UI.MUTED))


func log_msg(text: String, col := UI.TEXT) -> void:
	var t := text.to_lower()
	var combat := false
	for w in ["damage", "hit", "miss", "exp", "defeat", "loot", "crit", "dodge", "you were", "attack", "slain", "kill", "obtained", "picked"]:
		if t.contains(w):
			combat = true
			break
	chat.post("combat" if combat else "system", text, col)


func _chat_command(t: String) -> void:
	var parts := t.substr(1).split(" ", false)
	var cmd := parts[0].to_lower() if parts.size() > 0 else ""
	match cmd:
		"help", "?":
			chat.post("system", "Commands: /help  /clear  /pos  /time  /who  /invite <name>  /trade <name>  /leave  /disconnect", UI.GOLD)
			chat.post("system", "Enter opens the chat, Enter sends, Esc cancels. Tabs filter the lines.", UI.MUTED)
		"clear":
			chat.clear()
		"pos", "loc":
			var p := player.global_position
			chat.post("system", "%s   X %d   Y %d" % [world.area_name(p), roundi(p.x), roundi(-p.z)], UI.GOLD)
		"time":
			chat.post("system", "Game time: %s" % world.clock_text(), UI.GOLD)
		"who":
			var net := NetClient.peek()
			if net and net.is_online():
				var names: PackedStringArray = [String(player.c.name)]
				for id in net.players:
					names.append("%s (Lv %d)" % [net.players[id].name, int(net.players[id].level)])
				chat.post("system", "Online (%d): %s" % [names.size(), ", ".join(names)], UI.GOLD)
			else:
				chat.post("system", "Not on a game server: only you are here (choose a server on the realm screen).", UI.MUTED)
		"invite", "trade":
			var net := NetClient.peek()
			var who := " ".join(parts.slice(1)).strip_edges()
			if not net or not net.is_online():
				chat.post("system", "Not connected to a game server.", UI.RED)
			elif who == "":
				chat.post("system", "Usage: /%s <character name>" % cmd, UI.RED)
			elif cmd == "invite":
				net.invite_name(who)
			else:
				net.request_trade_name(who)
		"leave":
			var net := NetClient.peek()
			if net and net.in_party():
				net.leave_party()
		"connect":
			if parts.size() < 2:
				chat.post("system", "Usage: /connect <server ip or host>", UI.RED)
			else:
				var err := party.online.connect_now(parts[1])
				if err != "":
					chat.post("system", err, UI.RED)
		"disconnect":
			party.online.connect_now("")
		"level":
			if not Economy.TEST_MODE:
				chat.post("system", "/level is only available in test mode.", UI.RED)
				return
			player.act("test_level", [int(parts[1]) if parts.size() > 1 else 1])
		"sp":
			chat.post("system", "Skill points: %s real (saved)%s." % [Economy.fmt(int(player.c.get("sp", 0))), ", unlimited while test mode is on" if SkillBook.test_mode() else ""], UI.GOLD)
		_:
			chat.post("system", "Unknown command /%s. Type /help." % cmd, UI.RED)


func _build_minimap() -> void:
	# the illustrated map is rendered once and shared by the minimap and the M map
	map_art = WorldMapArt.new()
	add_child(map_art)
	var zones := []
	for z in world.SPAWNS:
		var d: Dictionary = Game.data.monsters[z[0]]
		var lv := "Lv %d" % int(d.levels[0]) if int(d.levels[0]) == int(d.levels[1]) else "Lv %d-%d" % [int(d.levels[0]), int(d.levels[1])]
		zones.append(["%s  %s" % [d.name, lv], z[1]])
	map_art.build(world.terrain, zones, world.city, world.outskirts, world.city2)
	var v := UI.vbox(2)
	_minimap = RoundMinimap.new()
	_minimap.setup(map_art, player, world)
	v.add_child(_minimap)
	_clock = UI.label("", 11, UI.PAPER)
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_clock.add_theme_constant_override("outline_size", 4)
	_clock.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	v.add_child(_clock)
	var p := v                     # no panel behind the minimap: just the round map
	# summoned pets' portraits sit left of the minimap
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	top.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	top.position += Vector2(-16, 14)
	pet_window = PetWindow.new()
	pet_window.theme = UI.theme()
	pet_bar = PetBar.new()
	top.add_child(pet_bar)
	top.add_child(p)
	root.add_child(top)
	_world_map = WorldMapWindow.new()
	root.add_child(_world_map)
	_world_map.setup(map_art, player, world)


func toggle_world_map() -> void:
	if _world_map.visible:
		_world_map.visible = false
	else:
		_world_map.open()


func _build_menu() -> void:
	var v := UI.vbox(8)
	v.add_child(UI.label("Menu", 20, UI.GOLD, true))
	v.add_child(UI.button("Resume", func(): _menu.visible = false, 220))
	v.add_child(UI.button("Settings", func():
		_menu.visible = false
		settings.open(), 220))
	v.add_child(UI.button("Character Select", func(): world.leave_to_menu(), 220))
	v.add_child(UI.button("Quit Game", func(): world.quit_game(), 220))
	_menu = UI.panel(v, 0.92)
	_menu.set_anchors_preset(Control.PRESET_CENTER)
	_menu.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_menu.grow_vertical = Control.GROW_DIRECTION_BOTH
	_menu.visible = false
	root.add_child(_menu)


func _build_inventory() -> void:
	_inv = InventoryWindow.new()
	root.add_child(_inv)
	_inv.setup(player)
	_inv.visible = false
	alchemy = AlchemyWindow.new()
	alchemy.name = "AlchemyWindow"
	root.add_child(alchemy)
	alchemy.setup(player)
	alchemy.visible = false
	_inv.alchemy = alchemy
	alchemy.closed.connect(func(): if _inv.visible: _inv.refresh())


## K / the inventory's Alchemy button: the alchemy window, with the bag beside it.
func toggle_alchemy() -> void:
	if alchemy.visible:
		alchemy.close()
		return
	alchemy.open()
	if not _inv.visible:
		toggle_inventory()
	var vp := root.get_viewport_rect().size
	var s := alchemy.scale.x
	var aw := alchemy.get_combined_minimum_size().x * s
	var iw := _inv.get_combined_minimum_size().x
	if vp.x >= aw + iw + 40:
		alchemy.position.x = floorf((vp.x - (aw + 16 + iw)) / 2.0)
		_inv.position.x = alchemy.position.x + aw + 16
		GameWindow.placed(alchemy)          # side by side: not their remembered places
		GameWindow.placed(_inv)
	_inv.refresh()


func toggle_inventory() -> void:
	_inv.visible = not _inv.visible
	if _inv.visible:
		_inv.refresh()
	if shop and shop.visible:
		shop._details()
		_inv.reset_size()
		var vp := root.get_viewport_rect().size
		_inv.position = ((vp - _inv.size) / 2.0).floor()
		_inv.position.y = maxf(8.0, _inv.position.y - 30.0)
		GameWindow.placed(_inv)


func _input(e: InputEvent) -> void:
	# clicking anywhere outside the chat box ends typing
	if e is InputEventMouseButton and e.pressed and chat.is_typing() and not chat.get_global_rect().has_point(e.position):
		get_viewport().gui_release_focus()


func _build_mall() -> void:
	mall = ItemMallWindow.new()
	root.add_child(mall)
	mall.setup(player)
	player.look_changed.connect(func():
		status.set_appearance(player.c)
		_inv._rebuild_avatar())


## F10 / the Mall button: asks first, then opens the Item Mall.
func toggle_item_mall() -> void:
	mall.toggle()


func _build_shop() -> void:
	shop = ShopWindow.new()
	root.add_child(shop)
	shop.setup(player)
	_prompt = UI.label("", 16, UI.GOLD, true)
	_prompt.add_theme_constant_override("outline_size", 5)
	_prompt.add_theme_color_override("font_outline_color", Color.BLACK)
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.offset_left = -300
	_prompt.offset_right = 300
	_prompt.offset_top = -130
	_prompt.offset_bottom = -104
	_prompt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_prompt)


## The city teleporter: its window and the journey (TeleportManager).
func _build_teleport() -> void:
	teleport_window = TeleportWindow.new()
	root.add_child(teleport_window)
	teleport_window.setup(player)
	teleport = TeleportManager.new()
	add_child(teleport)
	teleport.setup(player, world, root)
	teleport_window.confirmed.connect(func(to: String): teleport.start(to))


## The city whose teleporter (NPC or platform) we stand by, or "".
func teleport_city_in_range() -> String:
	return TeleportDatabase.city_at(player.global_position, TeleportDatabase.RANGE)


func open_teleport(city: String) -> void:
	if city == "" or teleport.busy:
		return
	player.pending_npc = null
	if shop.visible:
		shop.close()
	if quests.dialog.visible:
		quests.close_dialog()
	teleport_window.open(city)


const TALK_RANGE := 4.0


## The nearest NPC one can talk to (quests and / or a shop) within range, or null.
func talk_npc_in_range() -> Node3D:
	var best: Node3D = null
	var bd := TALK_RANGE
	for n in world.npcs:
		if n.has_meta("npc_id") or n.has_meta("shop") or n.has_meta("teleport"):
			var d: float = n.global_position.distance_to(player.global_position)
			if d <= bd:
				best = n
				bd = d
	return best


## Talk to `n`: its quests (or greeting) first; a merchant with nothing to say
## about quests opens the shop straight away (the dialog also has a Trade button).
func talk_to(n: Node3D) -> void:
	if n.has_meta("teleport"):
		open_teleport(String(n.get_meta("teleport")))
	elif n.has_meta("shop") and not quests.npc_has_quests(n):
		open_shop(n)
	else:
		quests.open_npc(n)


func open_shop(n: Node3D) -> void:
	player.pending_npc = null
	shop.open(n)
	shop.reset_size()
	# merchant window on the left, the bag next to it (sell by right-click)
	if not _inv.visible:
		toggle_inventory()
		GameWindow.placed(_inv)
	var vp := root.get_viewport_rect().size
	GameWindow.placed(shop)
	shop.position = Vector2(maxf(10.0, _inv.position.x - shop.size.x - 12.0), maxf(60.0, (vp.y - shop.size.y) / 2.0 - 60.0)).floor()


func toggle_character() -> void:
	char_window.toggle()


func toggle_skills() -> void:
	skill_window.toggle()


func toggle_menu() -> void:
	_menu.visible = not _menu.visible


## The hotbar page (0-4) whose key (F1-F5 by default) event `e` is, or -1.
func _bar_page_key(e: InputEvent) -> int:
	for i in SkillBook.HOTBAR_PAGES:
		if Keys.is_action(e, "bar_page_%d" % (i + 1)):
			return i
	return -1


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and player.travel_lock:
		get_viewport().set_input_as_handled()      # nothing while a teleport is under way
		return
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_ESCAPE and teleport_window.visible:
			teleport_window.close()
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "slot_12") and teleport_city_in_range() != "":
			# E by a teleporter or on its platform: the teleport window (else the hotbar slot)
			if teleport_window.visible:
				teleport_window.close()
			else:
				open_teleport(teleport_city_in_range())
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER:
			chat.focus_input()
			get_viewport().set_input_as_handled()
		elif e.keycode >= KEY_1 and e.keycode <= KEY_9 or e.keycode == KEY_0:
			skill_bar.activate(9 if e.keycode == KEY_0 else e.keycode - KEY_1)
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "slot_11") or Keys.is_action(e, "slot_12"):
			skill_bar.activate(10 if Keys.is_action(e, "slot_11") else 11)
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "bar_page"):
			skill_bar.set_page(skill_bar.page() + 1)
			get_viewport().set_input_as_handled()
		elif _bar_page_key(e) >= 0:
			skill_bar.set_page(_bar_page_key(e))
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "character"):
			toggle_character()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and char_window.visible:
			char_window.close()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and skill_window.visible:
			skill_window.close()
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "talk"):
			var n := talk_npc_in_range()
			if shop.visible:
				shop.close()
			elif teleport_window.visible:
				teleport_window.close()
			elif quests.dialog.visible:
				quests.close_dialog()
			elif n:
				talk_to(n)
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "party"):
			party.toggle()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and party.popup.visible:
			party._answer(false)
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and party.trade.visible:
			party.online.net.trade_cancel()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and party.window.visible:
			party.close()
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "quests"):
			quests.toggle_log()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and settings.visible:
			settings.close()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and quests.dialog.visible:
			quests.close_dialog()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and quests.log_win.visible:
			quests.log_win.visible = false
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "mall"):
			toggle_item_mall()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and mall.is_open():
			mall.hide_all()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and shop.visible:
			shop.close()
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "map"):
			toggle_world_map()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and _world_map.visible:
			_world_map.visible = false
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and pet_window.visible:
			pet_window.visible = false
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "alchemy"):
			toggle_alchemy()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and alchemy.visible:
			alchemy.close()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and _inv.visible:
			_inv.visible = false
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and not player.target:
			_menu.visible = not _menu.visible
			get_viewport().set_input_as_handled()
		elif Keys.is_action(e, "inventory") or e.keycode == KEY_B:
			toggle_inventory()
			get_viewport().set_input_as_handled()


func _on_target(t: Node3D) -> void:
	_tframe.visible = t != null


var _equip_seen := ""


func _refresh() -> void:
	var s := player.stats
	var eq_key := str(player.c.get("equip", {}))
	if eq_key != _equip_seen:
		if _equip_seen != "":
			status.set_appearance(player.c)      # portrait shows the new armour
		_equip_seen = eq_key
	status.set_character_name(player.c.name)
	status.set_level(s.level)
	status.set_hp(player.hp, s.maxHP)
	status.set_mp(player.mp, s.maxMP)
	status.set_exp(int(player.c.exp), s.expNext)
	skill_bar.refresh()
	if _inv and _inv.visible:
		_inv.refresh()
	if _inv.visible:
		_inv.refresh()


## Effect icons with their remaining seconds (player buffs, target statuses).
func _show_effects(box: HBoxContainer, fx: StatusEffects, big: bool) -> void:
	var list: Array = fx.list
	while box.get_child_count() < list.size():
		var cell := Control.new()
		cell.custom_minimum_size = Vector2(28, 40) if big else Vector2(24, 34)
		cell.mouse_filter = Control.MOUSE_FILTER_PASS
		if big:
			# a thin dark frame with a gold edge behind the icon
			var fr := Panel.new()
			var sb := StyleBoxFlat.new()
			sb.bg_color = Color(0.03, 0.03, 0.04, 0.85)
			sb.border_color = Color(0.78, 0.66, 0.38, 0.9)
			sb.set_border_width_all(1)
			sb.set_corner_radius_all(2)
			fr.add_theme_stylebox_override("panel", sb)
			fr.size = Vector2(28, 28)
			fr.mouse_filter = Control.MOUSE_FILTER_IGNORE
			cell.add_child(fr)
		var ic := TextureRect.new()
		ic.name = "I"
		ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ic.position = Vector2(2, 2) if big else Vector2.ZERO
		ic.size = Vector2(24, 24)
		ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cell.add_child(ic)
		var l := UI.label("", 10 if big else 11, UI.PAPER)
		l.name = "T"
		l.add_theme_constant_override("outline_size", 4)
		l.add_theme_color_override("font_outline_color", Color.BLACK)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.position = Vector2(-4, 27 if big else ic.size.y - 2)
		l.size = Vector2(36 if big else ic.size.x + 8, 12)
		l.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cell.add_child(l)
		box.add_child(cell)
	for i in box.get_child_count():
		var cell: Control = box.get_child(i)
		cell.visible = i < list.size()
		if i >= list.size():
			continue
		var e: Dictionary = list[i]
		var ic: TextureRect = cell.get_node("I")
		ic.texture = SkillData.icon(String(e.icon))
		# a new effect pops in: big and bright, settling into place
		var key := "%s:%s" % [e.type, e.get("skill", e.get("icon", ""))]
		var now := Time.get_ticks_msec()
		if cell.get_meta("k", "") != key:
			cell.set_meta("k", key)
			cell.set_meta("pop", now + 450)
			ic.pivot_offset = ic.size / 2.0
			ic.scale = Vector2.ONE * 2.6
			ic.modulate = Color(3.0, 3.0, 3.0, 0.0)
			var tw := ic.create_tween().set_parallel()
			tw.tween_property(ic, "scale", Vector2.ONE, 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.tween_property(ic, "modulate", Color.WHITE, 0.4)
		elif now > int(cell.get_meta("pop", 0)):
			# blinking in the last five seconds
			ic.modulate.a = 0.35 + 0.65 * absf(cos(now / 160.0)) if e.left < 5.0 else 1.0
		(cell.get_node("T") as Label).text = "%d" % ceili(e.left) if e.left < 60 else "%dm" % ceili(e.left / 60.0)
		var extra := ""
		if e.type == "shield":
			extra = "\nAbsorbs %d more damage" % int(e.hp)
		elif e.type == "slow":
			extra = "\n%d%% slower" % int(e.pct)
		elif e.has("dps"):
			extra = "\n%d damage per second" % roundi(float(e.dps))
		elif e.type == "buff":
			for k in e.mods:
				extra += "\n" + SkillData.MOD_INFO[k][0] + " " + (SkillData.MOD_INFO[k][1] % e.mods[k])
		elif e.type == "infuse":
			extra = "\nYour attacks deal extra %s damage" % SkillData.ELEMENT_NAMES[e.el]
		var left := "%d s" % ceili(e.left) if e.left < 60 else "%d:%02d" % [floori(e.left / 60.0), ceili(e.left) % 60]
		cell.tooltip_text = "%s — %s left%s" % [e.name, left, extra]


func _process(dt: float) -> void:
	_show_effects(_effect_bar, player.effects, true)
	if player.target:
		_show_effects(_target_fx, player.target.effects, false)
	# target frame
	var t := player.target
	if t:
		_t_name.text = "%s  ·  Lv %d%s" % [t.def.name, t.level, "  ·  Aggressive" if t.def.get("aggressive", false) else ""]
		_t_name.modulate = t._name_color()
		_t_hp.max_value = t.stats.maxHp
		_t_hp.value = t.hp
	# floating numbers
	var cam := get_viewport().get_camera_3d()
	for f in _floats.duplicate():
		f.t += dt
		if f.t > 1.1 or not cam:
			f.label.queue_free()
			_floats.erase(f)
			continue
		var wp: Vector3 = f.pos + Vector3(0, f.t * 1.2, 0)
		if cam.is_position_behind(wp):
			f.label.visible = false
			continue
		f.label.visible = true
		f.label.position = cam.unproject_position(wp) - f.label.size / 2.0
		f.label.modulate.a = 1.0 - maxf(0.0, f.t - 0.6) / 0.5
	_clock.text = world.clock_text()
	_fps.visible = Settings.show_fps()
	if _fps.visible:
		_fps.text = "%d FPS" % Engine.get_frames_per_second()
	_inv.selling = shop.visible
	# merchant interaction: prompt in range, open when we walked up after a click
	var near := talk_npc_in_range()
	var busy := shop.visible or quests.dialog.visible or teleport_window.visible or teleport.busy
	_prompt.text = ""
	var tp_city := teleport_city_in_range()
	if tp_city != "" and not busy:
		var dests := TeleportDatabase.destinations(tp_city)
		_prompt.text = UI.t("[%s] Teleport — %s") % [Keys.name_of(Keys.key("slot_12")), " / ".join(dests.map(func(d): return TeleportDatabase.city_name(d)))]
	elif near and not busy:
		_prompt.text = UI.t("[G] Talk to %s") % near.get_meta("npc_name", "")
		if near.has_meta("shop"):
			_prompt.text += " — " + Shops.title(String(near.get_meta("shop")))
	if player.pending_npc and player.pending_npc == near:
		talk_to(near)


func _spawn_float(pos: Vector3, text: String, col: Color) -> void:
	var l := UI.label(text, 22 if text.ends_with("!") else 18, col, true)
	l.add_theme_constant_override("outline_size", 6)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_float_root.add_child(l)
	_floats.append({"label": l, "pos": pos + Vector3(randf_range(-0.3, 0.3), 0, randf_range(-0.3, 0.3)), "t": 0.0})
