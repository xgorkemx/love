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
var _buffs: Label
var root: Control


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
	_build_char_frame()
	_build_target_frame()
	_build_skillbar()
	_build_log()
	_build_minimap()
	_build_menu()
	_build_inventory()
	_build_shop()
	_build_mall()
	root.add_child(pet_window)
	pet_window.setup(player)
	pet_bar.setup(player, pet_window)
	p.changed.connect(_refresh)
	p.message.connect(log_msg)
	p.floating.connect(_spawn_float)
	p.target_changed.connect(_on_target)
	_refresh()
	status.snap()
	skill_bar.snap()
	_on_target(null)
	chat.post("system", "Welcome to %s, %s." % [Game.server.get("name", "the realm"), p.c.name], UI.GOLD)
	chat.post("system", "Single-player preview: the world runs on this PC; there is no game server yet.", UI.MUTED)
	chat.post("system", "Left-click: move / target • double-click, F or 5: attack • 1-4 skills • Tab: next target • Q/E potions • right-drag: camera • I: inventory • M: map • G: talk to merchant • Enter: chat", UI.MUTED)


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
	status.show_exp(false)          # EXP lives in the full-width bar under the action bar


func _build_target_frame() -> void:
	var v := UI.vbox(4)
	_t_name = UI.label("", 16, UI.PAPER, true)
	_t_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_t_name)
	_t_hp = _bar(Color("a8322a"), 300, 14)
	v.add_child(_t_hp)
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


## System and combat lines from the game go to the chat box. Damage, loot and
## EXP lines land in the Combat tab, everything else in System.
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
			chat.post("system", "Commands: /help  /clear  /pos  /time  /who", UI.GOLD)
			chat.post("system", "Enter opens the chat, Enter sends, Esc cancels. Tabs filter the lines.", UI.MUTED)
		"clear":
			chat.clear()
		"pos", "loc":
			var p := player.global_position
			chat.post("system", "%s   X %d   Y %d" % [world.area_name(p), roundi(p.x), roundi(-p.z)], UI.GOLD)
		"time":
			chat.post("system", "Game time: %s" % world.clock_text(), UI.GOLD)
		"who":
			chat.post("system", "Online here: %s (single-player preview: there is no game server yet, so no other players)." % player.c.name, UI.MUTED)
		_:
			chat.post("system", "Unknown command /%s. Type /help." % cmd, UI.RED)


func _build_minimap() -> void:
	# the illustrated map is rendered once and shared by the minimap and the M map
	map_art = WorldMapArt.new()
	add_child(map_art)
	var zones := []
	for z in world.SPAWNS:
		var d: Dictionary = Game.data.monsters[z[0]]
		zones.append(["%s  Lv %d-%d" % [d.name, d.levels[0], d.levels[1]], z[1]])
	map_art.build(world.terrain, zones)
	var v := UI.vbox(2)
	_minimap = RoundMinimap.new()
	_minimap.setup(map_art, player, world)
	v.add_child(_minimap)
	_clock = UI.label("", 12, UI.MUTED)
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(_clock)
	var p := UI.panel(v, 0.6)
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
	var gfx := UI.button("Graphics: " + Gfx.level_name(), func(): pass, 220)
	gfx.pressed.connect(func():
		Gfx.set_level((Gfx.level() + 1) % 3)
		gfx.text = "Graphics: " + Gfx.level_name()
		world.apply_gfx()
		log_msg("Graphics quality: %s." % Gfx.level_name(), UI.GOLD))
	gfx.tooltip_text = "Low: for older or laptop PCs (lower resolution, short shadows and draw distance).\nMedium: balanced.\nHigh: full quality."
	v.add_child(gfx)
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


const TALK_RANGE := 4.0


## The nearest NPC with a shop within talking range, or null.
func shop_npc_in_range() -> Node3D:
	var best: Node3D = null
	var bd := TALK_RANGE
	for n in world.npcs:
		if n.has_meta("shop"):
			var d: float = n.global_position.distance_to(player.global_position)
			if d <= bd:
				best = n
				bd = d
	return best


func open_shop(n: Node3D) -> void:
	player.pending_npc = null
	shop.open(n)
	shop.reset_size()
	# merchant window on the left, the bag next to it (sell by right-click)
	if not _inv.visible:
		toggle_inventory()
	var vp := root.get_viewport_rect().size
	shop.position = Vector2(maxf(10.0, _inv.position.x - shop.size.x - 12.0), maxf(60.0, (vp.y - shop.size.y) / 2.0 - 60.0)).floor()


func toggle_menu() -> void:
	_menu.visible = not _menu.visible


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER:
			chat.focus_input()
			get_viewport().set_input_as_handled()
		elif e.keycode >= KEY_5 and e.keycode <= KEY_9 or e.keycode == KEY_0:
			skill_bar.activate(9 if e.keycode == KEY_0 else e.keycode - KEY_1)
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_G:
			var n := shop_npc_in_range()
			if n and not shop.visible:
				open_shop(n)
			elif shop.visible:
				shop.close()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_F10:
			toggle_item_mall()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and mall.is_open():
			mall.hide_all()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and shop.visible:
			shop.close()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_M:
			toggle_world_map()
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and _world_map.visible:
			_world_map.visible = false
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and pet_window.visible:
			pet_window.visible = false
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and _inv.visible:
			_inv.visible = false
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_ESCAPE and not player.target:
			_menu.visible = not _menu.visible
			get_viewport().set_input_as_handled()
		elif e.keycode == KEY_I or e.keycode == KEY_B:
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
	var bl := []
	for k in player.buffs:
		bl.append("%s +%d%% (%ds)" % [k.to_upper(), roundi(player.buffs[k].value * 100), ceili(player.buffs[k].left)])
	_buffs.text = "  ".join(bl)
	if _inv.visible:
		_inv.refresh()


func _process(dt: float) -> void:
	if player.buffs.size() > 0:
		_refresh()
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
	_inv.selling = shop.visible
	# merchant interaction: prompt in range, open when we walked up after a click
	var near := shop_npc_in_range()
	_prompt.text = "[G] Talk to %s — %s" % [near.get_meta("npc_name"), Shops.title(String(near.get_meta("shop")))] if near and not shop.visible else ""
	if player.pending_npc and player.pending_npc == near:
		open_shop(near)


func _spawn_float(pos: Vector3, text: String, col: Color) -> void:
	var l := UI.label(text, 22 if text.ends_with("!") else 18, col, true)
	l.add_theme_constant_override("outline_size", 6)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_float_root.add_child(l)
	_floats.append({"label": l, "pos": pos + Vector3(randf_range(-0.3, 0.3), 0, randf_range(-0.3, 0.3)), "t": 0.0})
