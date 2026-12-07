class_name Player
extends CharacterBody3D
## The local player's character: WASD or click-to-move, MMO orbit camera,
## targeting, auto-attack and the skill system (SkillBook / SkillCombat), using
## the shared combat rules. Progress (level, exp, gold, items, hp/mp) is written back to
## the character save. Single-player preview: there is no server authority.

signal message(text: String, color: Color)
signal changed
signal look_changed
signal floating(pos: Vector3, text: String, color: Color)
signal target_changed(t: Node3D)
signal pets_changed                 # a pet came / left, or its storage changed
signal skill_window_toggle          # S tapped (held S walks backwards)
signal skills_changed               # learned skills, points or hotbar changed

const WALK_SPEED := 6.2
const ATTACK_CD := 1.25

var c: Dictionary                # the character save record (Game.current)
var stats := {}
var hp := 1
var mp := 1
var avatar: Avatar
var terrain: Terrain
var target: Monster
var cooldowns := {}              # skill id -> seconds left
var effects := StatusEffects.new()   # buffs, ice shield, weapon infusion
var casting := ""                # skill being cast ("" = none)
var _s_held := -1.0              # how long S has been held (-1 = up)
const S_TAP := 0.22              # shorter than this: S opens the Skill Window
var _attack_cd := 0.0
var _move_to := Vector3.INF
var _auto_attack := false
var pending_npc: Node3D = null    # NPC clicked on: the HUD opens it when we arrive
var _pending_skill := {}
var _combat_timer := 0.0
var _regen_acc := 0.0
var _save_timer := 10.0
var _dead := false
var _respawn_at := Vector3.ZERO
var _pot_cd := 0.0

# camera
var cam_rig: Node3D
var cam_pivot: Node3D
var spring: SpringArm3D
var camera: Camera3D
var cam_yaw := 0.0
var cam_pitch := -0.32
var cam_dist := 9.0
var _rmb := false
var pets := {}                # "pickup" / "attack" -> Pet


func setup(t: Terrain, pos: Vector3, yaw: float) -> void:
	terrain = t
	c = Game.current
	Items.ensure(c)
	ItemMall.ensure(c)
	# goods left in a trade window when the game closed come back
	var lost := TradeLogic.restore(c) if TradeLogic.has_escrow(c) else []
	for it in lost:
		Items.add(c, String(it.key), int(it.n))
	sync_pets.call_deferred()
	add_to_group("player")
	collision_layer = 2
	collision_mask = 1 | 16            # world + market sellers (World.VENDOR_LAYER)
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.35
	cap.height = 1.8
	cs.shape = cap
	cs.position.y = 0.9
	add_child(cs)
	floor_snap_length = 0.6
	floor_max_angle = deg_to_rad(50)
	avatar = Avatar.new()
	add_child(avatar)
	avatar.setup(c)
	avatar.hold_equipment(c)
	SkillBook.ensure(c)
	Quests.ensure(c)
	CharacterStats.ensure(c)
	var now := Time.get_unix_time_from_system()
	for id in c.skill_cd:
		var left := float(c.skill_cd[id]) - now
		if left > 0.0:
			cooldowns[id] = left
	_recalc()
	hp = int(c.get("hp", -1))
	mp = int(c.get("mp", -1))
	if hp <= 0 or hp > stats.maxHP: hp = stats.maxHP
	if mp < 0 or mp > stats.maxMP: mp = stats.maxMP
	_respawn_at = pos
	position = pos
	rotation.y = yaw
	cam_yaw = yaw + PI
	_build_camera()
	avatar.play_base(_idle_anim())


func _build_camera() -> void:
	cam_rig = Node3D.new()
	cam_rig.top_level = true
	add_child(cam_rig)
	cam_pivot = Node3D.new()
	cam_rig.add_child(cam_pivot)
	spring = SpringArm3D.new()
	spring.collision_mask = 1
	spring.margin = 0.3
	var sph := SphereShape3D.new()
	sph.radius = 0.25
	spring.shape = sph
	cam_pivot.add_child(spring)
	camera = Camera3D.new()
	camera.fov = 58.0
	camera.far = 2600.0
	camera.near = 0.08
	spring.add_child(camera)
	camera.current = true
	spring.add_excluded_object(get_rid())
	_update_camera(0.0)


func _update_camera(dt: float) -> void:
	var p := global_position + Vector3(0, 1.65, 0)
	cam_rig.global_position = p if dt == 0.0 else cam_rig.global_position.lerp(p, minf(1.0, dt * 14.0))
	cam_rig.rotation.y = cam_yaw
	cam_pivot.rotation.x = cam_pitch
	spring.spring_length = cam_dist
	# keep the camera above the ground on slopes
	var cp := camera.global_position
	var gy := terrain.height_at(cp.x, cp.z) + 0.6
	if cp.y < gy:
		camera.global_position.y = gy


## Upright idle; the crouched sword stance only while fighting (a few seconds
## after the last blow, or with an attacking target).
func _idle_anim() -> StringName:
	var fighting := _combat_timer > 0.0 or _auto_attack or (target and is_instance_valid(target) and not target.is_dead() and target.target == self)
	return &"Sword_Idle" if fighting and c.archetype != "archer" else &"Idle"


## Passive skill and active buff modifiers, each counted once.
func stat_mods() -> Dictionary:
	var mods := SkillBook.passive_mods(c)
	var bm := effects.buff_mods()
	for k in bm:
		mods[k] = mods.get(k, 0) + bm[k]
	return mods


## All player statistics come from CharacterStats (see character_stats.gd).
func _recalc() -> void:
	CharacterStats.ensure(c)
	stats = CharacterStats.compute(c, {}, stat_mods())


## Character window: spend attribute points / choose the automatic mode.
func add_attribute(which: String, n := 1) -> String:
	var why := CharacterStats.allocate(c, which, n)
	if why == "":
		_after_attr_change()
	return why


func auto_attributes(mode: String) -> Dictionary:
	CharacterStats.set_mode(c, mode)
	var r := CharacterStats.auto_distribute(c, mode)
	_after_attr_change()
	return r


func _after_attr_change() -> void:
	var old_hp: int = stats.maxHP
	var old_mp: int = stats.maxMP
	_recalc()
	# raising max HP / MP raises the current values by the same amount
	hp = clampi(hp + int(stats.maxHP) - old_hp, 1, stats.maxHP)
	mp = clampi(mp + int(stats.maxMP) - old_mp, 0, stats.maxMP)
	changed.emit()
	save()


## Buffs, shields or infusions changed: stats and the HUD follow.
func on_effects_changed() -> void:
	_recalc()
	if avatar:
		avatar.set_infusion(String(effects.find("infuse").get("el", "")))
	changed.emit()


func is_dead() -> bool:
	return _dead


func head_pos() -> Vector3:
	return global_position + Vector3(0, 1.9, 0)


func attack_range() -> float:
	return SkillCombat.weapon_range(c, stats)


# ------------------------------------------------------------------ input
func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_RIGHT:
			_rmb = e.pressed
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if e.pressed else Input.MOUSE_MODE_VISIBLE
		elif e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			cam_dist = maxf(2.5, cam_dist * 0.9)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			cam_dist = minf(26.0, cam_dist * 1.1)
		elif e.button_index == MOUSE_BUTTON_LEFT and e.pressed and not _dead:
			_click(e.position, e.double_click)
	elif e is InputEventMouseMotion and _rmb:
		cam_yaw -= e.relative.x * 0.005
		cam_pitch = clampf(cam_pitch - e.relative.y * 0.004, -1.2, 0.25)
	elif e is InputEventKey and e.pressed and not e.echo and not _dead:
		if Keys.is_action(e, "target"):
			target_nearest()
		elif Keys.is_action(e, "attack"):
			if target: _auto_attack = true
		elif e.keycode == KEY_ESCAPE:
			set_target(null)
		elif Keys.is_action(e, "skills") and Keys.key("skills") != Keys.key("back"):
			skill_window_toggle.emit()


func _click(screen: Vector2, double: bool) -> void:
	var from := camera.project_ray_origin(screen)
	var dir := camera.project_ray_normal(screen)
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * 600.0, 1 | 4 | Drop.LAYER)
	q.exclude = [get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty():
		return
	if hit.collider is Node and hit.collider.has_meta("npc"):
		var npc: Node3D = hit.collider.get_meta("npc")
		pending_npc = npc
		_move_to = npc.global_position + (global_position - npc.global_position).normalized() * 1.6
		_auto_attack = false
		return
	if hit.collider is Drop:
		_move_to = hit.collider.global_position
		_auto_attack = false
		_pending_skill = {}
		return
	if hit.collider is Monster:
		var m: Monster = hit.collider
		if target == m or double:
			_auto_attack = true
		set_target(m)
		return
	_move_to = hit.position
	_auto_attack = false
	_pending_skill = {}


## True while a text field (the chat box) has keyboard focus: movement keys
## then type letters instead of walking.
func typing() -> bool:
	return get_viewport().gui_get_focus_owner() is LineEdit


## Attack the current target, or pick the nearest one first.
func start_attack() -> void:
	if _dead:
		return
	if not target or target.is_dead():
		target_nearest()
	if target:
		_auto_attack = true


## Buy one item from a shop. Gold rules live in Economy; the item goes into
## the bag. With `wear` it is equipped at once if the level and class allow.
func buy_item(shop: String, k: String, wear := false) -> Dictionary:
	var r := Economy.buy(c, shop, k)
	if not r.ok:
		message.emit(r.msg, UI.RED)
		return r
	message.emit(r.msg, UI.GOLD)
	if wear and r.idx >= 0:
		var why := Items.equip_from(c, r.idx)
		if why == "":
			message.emit("Equipped %s." % Items.item(k).name, UI.GREEN)
			equipment_changed()
		else:
			message.emit("%s It stays in your bag." % why, UI.MUTED)
			r.wear_error = why
	changed.emit()
	save()
	return r


## Buy an Item Mall costume (ItemMall); it goes into the bag.
func buy_from_mall(id: String) -> Dictionary:
	var r := ItemMall.buy(c, id)
	_after_mall(r)
	return r


## Wear an owned Avatar item, or take off tab `sub`'s with "" (sub "": all).
func wear_costume(id: String, sub := "dress", to := -1) -> Dictionary:
	var r := ItemMall.wear(c, id, sub, to)
	_after_mall(r)
	return r


func _after_mall(r: Dictionary) -> void:
	message.emit(r.msg, UI.GOLD if r.ok else UI.RED)
	if not r.ok:
		return
	for k: String in ItemMall.SLOT_KEY.values():
		if c.has(k):
			avatar.appearance[k] = c[k]
		else:
			avatar.appearance.erase(k)
	avatar.apply_appearance()
	look_changed.emit()
	changed.emit()
	save()


## Sell bag slot `i` to the merchant (only while a shop is open).
func sell_bag_slot(i: int) -> Dictionary:
	var r := Economy.sell(c, i)
	message.emit(r.msg, UI.GOLD if r.ok else UI.RED)
	if r.ok:
		changed.emit()
		save()
	return r


func buy_back(i: int) -> Dictionary:
	var r := Economy.buy_back(c, i)
	message.emit(r.msg, UI.GOLD if r.ok else UI.RED)
	if r.ok:
		changed.emit()
		save()
	return r


func set_target(m: Monster) -> void:
	if target == m:
		return
	target = m
	if not m:
		_auto_attack = false
	target_changed.emit(m)


func target_nearest() -> void:
	var best: Monster = null
	var bd := 40.0
	for m: Monster in get_tree().get_nodes_in_group("monsters"):
		if m.is_dead() or m == target:
			continue
		var d := m.global_position.distance_to(global_position)
		if d < bd:
			bd = d
			best = m
	if best:
		set_target(best)


# ------------------------------------------------------------------ frame
func _physics_process(dt: float) -> void:
	_tick_timers(dt)
	if _dead:
		velocity = Vector3(0, velocity.y - 30.0 * dt, 0)
		move_and_slide()
		_update_camera(dt)
		return
	var input := Vector2(Input.get_axis(&"ui_left", &"ui_right"), Input.get_axis(&"ui_up", &"ui_down"))
	# S: a tap opens the Skill Window, holding it walks backwards
	# (when "skills" and "back" share a key, the default S)
	var shared := Keys.key("skills") == Keys.key("back")
	var s_down := Keys.held("back") and not typing()
	if s_down:
		_s_held = maxf(_s_held, 0.0) + dt
	elif _s_held >= 0.0:
		if _s_held < S_TAP and shared:
			skill_window_toggle.emit()
		_s_held = -1.0
	var back := s_down and (_s_held >= S_TAP or not shared)
	input += Vector2(float(Keys.held("right")) - float(Keys.held("left")),
		float(back) - float(Keys.held("forward")))
	input = input.limit_length(1.0)
	if typing():
		input = Vector2.ZERO
	if input.length() > 0.05:
		pending_npc = null
	var vel := Vector3.ZERO
	var speed: float = WALK_SPEED * (1.0 + float(stats.speedBonus))
	if input.length() > 0.05:
		_move_to = Vector3.INF
		_auto_attack = false
		_pending_skill = {}
		var dir := Vector3(input.x, 0, input.y).rotated(Vector3.UP, cam_yaw + PI)
		vel = dir * speed
	elif target and (_auto_attack or not _pending_skill.is_empty()) and not target.is_dead():
		var reach: float = float(_pending_skill.get("range", attack_range())) - 0.2
		var d := _flat(target.global_position)
		if d > reach:
			vel = _toward(target.global_position) * speed
		else:
			_face(target.global_position, 1.0)
			if not _pending_skill.is_empty():
				var s: Dictionary = _pending_skill
				_pending_skill = {}
				_cast(String(s.id))
			elif _attack_cd <= 0.0 and not avatar.is_busy():
				_basic_attack()
	elif _move_to != Vector3.INF:
		if _flat(_move_to) < 0.4:
			_move_to = Vector3.INF
		else:
			vel = _toward(_move_to) * speed
	if target and target.is_dead():
		_auto_attack = false
	if casting != "":
		vel = Vector3.ZERO
	if vel.length() > 0.1:
		_face(global_position + vel, minf(1.0, dt * 12.0))
		avatar.play_base(&"Jog_Fwd", 0.15, 1.05)
	else:
		avatar.play_base(_idle_anim())
	velocity = Vector3(vel.x, velocity.y - 30.0 * dt if not is_on_floor() else -2.0, vel.z)
	move_and_slide()
	var gy := terrain.height_at(global_position.x, global_position.z)
	if global_position.y < gy - 0.05:
		global_position.y = gy
	for d: Drop in get_tree().get_nodes_in_group("drops"):
		if _flat(d.global_position) < 0.9 and absf(d.global_position.y - global_position.y) < 1.5 and can_pick(d):
			pick_up(d)
	_update_camera(dt)


func _flat(p: Vector3) -> float:
	return Vector2(global_position.x - p.x, global_position.z - p.z).length()


func _toward(p: Vector3) -> Vector3:
	var d := p - global_position
	d.y = 0
	return d.normalized() if d.length() > 0.01 else Vector3.ZERO


func _face(p: Vector3, w: float) -> void:
	var d := p - global_position
	if Vector2(d.x, d.z).length() > 0.05:
		rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), w)


func _tick_timers(dt: float) -> void:
	_attack_cd -= dt
	_pot_cd -= dt
	_combat_timer -= dt
	for k in cooldowns.keys():
		cooldowns[k] -= dt
		if cooldowns[k] <= 0.0:
			cooldowns.erase(k)
	effects.tick(dt)
	if effects.changed:
		effects.changed = false
		on_effects_changed()
	if _dead:
		return
	# regeneration, faster out of combat
	_regen_acc += dt
	if _regen_acc >= 1.0:
		_regen_acc -= 1.0
		var f := 0.012 if _combat_timer > 0.0 else 0.05
		var old := [hp, mp]
		hp = mini(stats.maxHP, hp + maxi(1, int(stats.maxHP * f)))
		mp = mini(stats.maxMP, mp + maxi(1, int(stats.maxMP * f * 1.2)))
		if old != [hp, mp]:
			changed.emit()
	_save_timer -= dt
	if _save_timer <= 0.0:
		_save_timer = 15.0
		save()


# ------------------------------------------------------------------ combat
## Seconds between basic attacks, shortened by attack speed.
func attack_interval() -> float:
	return ATTACK_CD / (1.0 + float(stats.get("aspd", 0)) / 100.0)


func _basic_attack() -> void:
	_attack_cd = attack_interval()
	_combat_timer = 6.0
	var sp := ATTACK_CD / attack_interval()
	if c.archetype == "archer":
		avatar.play_once(&"Spell_Simple_Shoot", 0.1, 1.3 * sp)
	else:
		avatar.play_once([&"Sword_Attack", &"Sword_Regular_A", &"Sword_Regular_B"].pick_random(), 0.1, 1.15 * sp)
	var t := target
	await get_tree().create_timer(0.38 / sp).timeout
	if not is_instance_valid(t) or t.is_dead() or _dead:
		return
	if c.archetype == "archer":
		var inf := effects.find("infuse")
		await SkillFx.projectile(get_parent(), global_position + Vector3(0, 1.4, 0), t, Vector3.ZERO, "arrow" if inf.is_empty() else "arrow:" + String(inf.el), 45.0)
		if not is_instance_valid(t) or t.is_dead():
			return
	SkillCombat.basic_attack(self, t)


# ------------------------------------------------------------------ skills
## Why skill `id` cannot be used right now ("" = it can).
func skill_ready(id: String) -> String:
	if _dead:
		return "You are dead."
	var why := SkillBook.usable(c, id)
	if why != "":
		return why
	if cooldowns.has(id):
		return "Not ready"
	var lv := SkillBook.skill_level(c, id)
	if mp < SkillCombat.mp_of(id, lv):
		return "Not enough MP"
	return ""


## True when skill `id` needs an enemy target.
static func needs_target(id: String) -> bool:
	var s := SkillData.skill(id)
	return s.kind == "active" and not s.get("act", "") in ["nova", "infuse", "shield"]


## Use skill `id` (hotbar). Walks into range first when the target is far.
func use_skill(id: String) -> void:
	var why := skill_ready(id)
	if why != "":
		message.emit(why, UI.MUTED)
		return
	if casting != "":
		return
	if not needs_target(id):
		_cast(id)
		return
	if not target or target.is_dead():
		target_nearest()
	if not target:
		message.emit("No target", UI.MUTED)
		return
	var lv := SkillBook.skill_level(c, id)
	var reach := SkillCombat.skill_range(c, stats, id, lv)
	_pending_skill = {"id": id, "range": reach}
	_auto_attack = true
	_move_to = Vector3.INF


func _cast(id: String) -> void:
	Sound.play("cast", 1.0, -6.0)
	if skill_ready(id) != "" or casting != "":
		return
	var s := SkillData.skill(id)
	var lv := SkillBook.skill_level(c, id)
	var t := target
	if needs_target(id) and (not is_instance_valid(t) or t.is_dead()):
		return
	# pay first: MP and cooldown
	mp -= SkillCombat.mp_of(id, lv)
	cooldowns[id] = SkillCombat.cooldown_of(id, lv)
	_combat_timer = 6.0
	changed.emit()
	casting = id
	if is_instance_valid(t):
		_face(t.global_position, 1.0)
	var weapon: bool = SkillData.mastery(s.m).get("kind", "") == "weapon"
	var sp := ATTACK_CD / attack_interval() if weapon else 1.0
	var cast := float(SkillData.value(id, "cast", lv, 0.0)) / (1.0 + float(stats.get("cspd", 0)) / 100.0)
	if SkillCombat.is_self_cast(s):
		await _buff_opening(s)
		casting = ""
		if not _dead:
			SkillCombat.execute(self, id, lv, t)
		return
	var anim := StringName(s.get("anim", "Spell_Simple_Shoot"))
	if c.archetype == "archer" and String(anim).begins_with("Sword"):
		anim = &"Spell_Simple_Shoot"
	avatar.play_once(anim, 0.1, 1.2 * sp)
	if cast > 0.0:
		SkillFx.ring(get_parent(), global_position, SkillFx.col(String(s.el)), 1.2, cast)
	await get_tree().create_timer(cast + 0.3 / sp).timeout
	casting = ""
	if _dead:
		return
	if needs_target(id) and (not is_instance_valid(t) or t.is_dead()):
		return
	SkillCombat.execute(self, id, lv, t)
	_attack_cd = maxf(_attack_cd, 0.5)


## The opening of a buff: hands rise and gather power over a spinning rune
## circle, then the power is released (SkillCombat.execute adds the flash).
func _buff_opening(s: Dictionary) -> void:
	var col := SkillCombat.buff_colour(s)
	avatar.play_once(&"Spell_Simple_Enter", 0.1, 1.0)
	SkillFx.buff_charge(self, col, 0.75)
	await get_tree().create_timer(0.45).timeout
	if _dead:
		return
	avatar.play_once(&"Spell_Simple_Idle", 0.1, 1.6)
	await get_tree().create_timer(0.3).timeout
	if _dead:
		return
	avatar.play_once(&"Spell_Simple_Shoot", 0.05, 1.4)
	await get_tree().create_timer(0.12).timeout


## Skill Window actions: every rule is in SkillBook; the player applies the
## result (stats, hotbar, save) and reports it.
func learn_skill(id: String) -> Dictionary:
	return _after_skill_change(SkillBook.learn(c, id))


func raise_mastery(m: String) -> Dictionary:
	return _after_skill_change(SkillBook.raise_mastery(c, m))


func change_build(b: String) -> Dictionary:
	var r := SkillBook.set_build(c, b)
	if r.ok:
		cooldowns.clear()
		effects.clear()
	return _after_skill_change(r)


func _after_skill_change(r: Dictionary) -> Dictionary:
	message.emit(r.msg, UI.GOLD if r.ok else UI.RED)
	if r.ok:
		_recalc()
		hp = mini(hp, stats.maxHP)
		mp = mini(mp, stats.maxMP)
		skills_changed.emit()
		changed.emit()
		save()
	return r


## Monster attacks land here.
func take_hit(from: Node3D, att: Dictionary) -> void:
	if _dead:
		return
	_combat_timer = 6.0
	var r := Rules.roll_damage(att, {"def": stats.def, "mdef": stats.mdef, "parry": stats.parry, "level": stats.level})
	if r.miss:
		floating.emit(head_pos(), "Dodge", Color(0.7, 0.85, 1.0))
		return
	var amount: int = r.amount
	# some species mix an element into their blows: resistances reduce that share
	var el := String(SkillData.MONSTER_ELEMENT.get(from.key if from is Monster else "", ""))
	if el != "":
		var share := amount * SkillData.MONSTER_ELEMENT_SHARE
		amount = maxi(1, roundi(amount - share + share * (1.0 - clampf(float(stats.get("res_" + el, 0)) / 100.0, 0.0, 0.8))))
	var before := amount
	amount = effects.absorb(amount)
	if amount < before:
		floating.emit(head_pos() + Vector3(0, 0.3, 0), "Absorbed %d" % (before - amount), Color(0.6, 0.9, 1.0))
	if amount <= 0:
		changed.emit()
		return
	hp -= amount
	floating.emit(head_pos(), "-%d" % amount, Color(1.0, 0.35, 0.3) if el == "" else SkillFx.col(el))
	if not target and from is Monster:
		set_target(from)
	if hp <= 0:
		_die()
	elif not avatar.is_busy() and randf() < 0.25:
		avatar.play_once(&"Hit_Chest")
	changed.emit()


func _die() -> void:
	hp = 0
	_dead = true
	casting = ""
	effects.clear()
	_auto_attack = false
	_pending_skill = {}
	_move_to = Vector3.INF
	var lost := Rules.death_penalty(c)
	avatar._oneshot = true
	avatar.anim.play(&"Death01", 0.15)
	message.emit("You have fallen. Lost %d EXP. Returning to the city…" % lost, UI.RED)
	changed.emit()
	await get_tree().create_timer(4.0).timeout
	_dead = false
	avatar._oneshot = false
	hp = int(stats.maxHP * 0.5)
	mp = int(stats.maxMP * 0.5)
	global_position = _respawn_at
	set_target(null)
	avatar.play_base(_idle_anim())
	changed.emit()
	save()


func on_monster_died(m: Monster) -> void:
	if target == m:
		_auto_attack = false
	var gain := Rules.exp_for_kill(float(m.def.exp), m.level, stats.level)
	for id in Quests.on_kill(c, m.key):
		message.emit("Quest updated: %s" % Quests.data(id).title, UI.GOLD)
	var loot := Rules.roll_loot(m.key)
	var items: Array = []
	for k: String in loot.items:
		items.append([k, int(loot.items[k])])
	var net := NetClient.peek()
	if net and net.is_online() and net.in_party():
		# in a party the game server shares the exp (and, with round-robin
		# loot, the drops) among the members near the kill
		_kill_seq += 1
		_party_kills[_kill_seq] = {"pos": m.global_position, "gold": int(loot.gold), "items": items}
		if _party_kills.size() > 40:
			_party_kills.erase(_party_kills.keys()[0])
		net.report_kill(m.key, m.def.name, gain, m.global_position, int(loot.gold), items, _kill_seq)
	else:
		gain_exp(gain, "%s defeated" % m.def.name)
		spawn_drops(m.global_position, int(loot.gold), items)
	await get_tree().create_timer(1.2).timeout
	if target == m:
		set_target(null)


var _kill_seq := 0
var _party_kills := {}         # kill id -> {pos, gold, items} until the server answers


## Exp from a kill (alone, or this player's party share); `what` starts the
## log line ("Gray Wolf defeated").
func gain_exp(gain: int, what: String) -> void:
	var old_lv := int(c.level)
	var ups := Game.grant_exp(c, gain)
	var sp_gain := SkillData.sp_for_kill(gain) if old_lv < Game.level_cap() else 0
	SkillBook.earn_sp(c, sp_gain)
	if ups > 0:
		sp_gain += SkillBook.on_level_up(c, old_lv, int(c.level))
		CharacterStats.on_level_up(c)
	skills_changed.emit()
	message.emit("%s: +%d EXP, +%d SP" % [what, gain, sp_gain], UI.GOLD)
	_recalc()
	if ups > 0:
		hp = stats.maxHP
		mp = stats.maxMP
		Sound.play("levelup")
		message.emit("Level up! You are now level %d." % stats.level, UI.GOLD)
		SkillFx.burst(get_parent(), global_position + Vector3(0, 1, 0), Color(1.0, 0.85, 0.4), 2.0)
	changed.emit()


## Gold and items fall on the ground around `at`.
func spawn_drops(at: Vector3, gold: int, items: Array) -> void:
	var drops := []
	if gold > 0:
		drops.append(["", gold])
	for it in items:
		drops.append([String(it[0]), int(it[1])])
	for i in drops.size():
		var a := TAU * i / maxf(1.0, drops.size()) + randf() * 0.6
		var p := at + Vector3(cos(a), 0, sin(a)) * randf_range(0.6, 1.3)
		p.y = terrain.height_at(p.x, p.z)
		Drop.spawn(get_parent(), p, drops[i][0], drops[i][1])


## The server says: free-for-all loot, so this kill's drops fall as usual.
func on_party_loot_free(kid: int) -> void:
	var k: Dictionary = _party_kills.get(kid, {})
	_party_kills.erase(kid)
	if not k.is_empty():
		spawn_drops(k.pos, int(k.gold), k.items)


## Round-robin loot: this player's share goes straight into the bag.
func on_party_loot(msg: Dictionary) -> void:
	_party_kills.erase(int(msg.get("kid", 0)))
	var gold := int(msg.get("gold", 0))
	var parts: PackedStringArray = []
	if gold > 0:
		Economy.earn(c, gold)
		Sound.play("coin")
		parts.append("%s gold" % Economy.fmt(gold))
	for it in msg.get("items", []):
		var k := String(it[0])
		var n := int(it[1])
		var rest := Items.add(c, k, n)
		if rest > 0:
			spawn_drops(global_position, 0, [[k, rest]])
		parts.append("%s ×%d" % [Items.item(k).get("name", k), n])
	if not parts.is_empty():
		message.emit("Party loot (%s): %s" % [msg.get("monster", ""), ", ".join(parts)], UI.GREEN)
	changed.emit()


# ------------------------------------------------------------------ inventory
# ------------------------------------------------------------------ drops and pets
## True when drop `d` would fit (gold always does).
func can_pick(d: Drop) -> bool:
	if d.key == "":
		return true
	for e in c.inv:
		if e == null or (e.key == d.key and int(e.n) + d.amount <= Items.max_stack(d.key)):
			return true
	return false


## Pick up drop `d` (walking over it, clicking it, or brought by pet `by`).
func pick_up(d: Drop, by: Node3D = null) -> bool:
	if not is_instance_valid(d) or not d.is_in_group("drops"):
		return false
	if d.key == "":
		Economy.earn(c, d.amount)
		Sound.play("coin")
		message.emit("Picked up %s gold%s" % [Economy.fmt(d.amount), (" (%s)" % by.def.name) if by else ""], UI.GOLD)
	else:
		if not can_pick(d):
			d.claimed = false
			message.emit("Inventory full", UI.RED)
			return false
		add_item(d.key, d.amount)
		message.emit("Picked up %s ×%d%s" % [Items.item(d.key).get("name", d.key), d.amount, (" (%s)" % by.def.name) if by else ""], UI.GREEN)
	d.vanish_to((by if by else self).global_position + Vector3(0, 0.6, 0))
	changed.emit()
	return true


## True when pickup pet `pet` wants drop `d` (pick filter) and has room for it.
func pet_can_take(d: Drop, pet: Node3D) -> bool:
	var k := PetStore.GOLD if d.key == "" else d.key
	return PetStore.wanted(c, k) and PetStore.fits(c, pet.id, k, d.amount)


## Pickup pet `pet` collects drop `d` into its own storage.
func pet_collect(d: Drop, pet: Node3D) -> bool:
	if not is_instance_valid(d) or not d.is_in_group("drops"):
		return false
	if not pet_can_take(d, pet):
		d.claimed = false
		return false
	var k := PetStore.GOLD if d.key == "" else d.key
	PetStore.add(c, pet.id, k, d.amount)
	if d.key == "":
		message.emit("%s picked up %s gold" % [pet.def.name, Economy.fmt(d.amount)], UI.GOLD)
	else:
		message.emit("%s picked up %s ×%d" % [pet.def.name, Items.item(d.key).get("name", d.key), d.amount], UI.GREEN)
	d.vanish_to(pet.global_position + Vector3(0, 0.4, 0))
	pets_changed.emit()
	save()
	return true


## True while the player is fighting monster `m` (attacking it or chased by it).
func in_combat_with(m: Monster) -> bool:
	return target == m and (_auto_attack or not _pending_skill.is_empty() or _combat_timer > 0.0 or m.target == self)


## Call pet `id` or send it away (its item must be in the bag).
func toggle_pet(id: String) -> Dictionary:
	var r := ItemMall.toggle_pet(c, id)
	message.emit(r.msg, UI.GOLD if r.ok else UI.RED)
	if r.ok:
		sync_pets()
		changed.emit()
		save()
	return r


## Pets out (c.pets_out) are spawned, the others sent away.
func sync_pets() -> void:
	for kind in ["pickup", "attack"]:
		var want := ItemMall.pet_out(c, kind)
		var cur: Pet = pets.get(kind)
		if cur and is_instance_valid(cur) and cur.id != want:
			cur.queue_free()
			cur = null
			pets.erase(kind)
		if want != "" and not cur and get_parent():
			var pt := Pet.new()
			get_parent().add_child(pt)
			pt.setup(self, want)
			pets[kind] = pt
	pets_changed.emit()


## The summoned pet of `kind` ("pickup" / "attack"), or null.
func pet_of(kind: String) -> Pet:
	var p: Pet = pets.get(kind)
	return p if p and is_instance_valid(p) and not p.is_queued_for_deletion() else null


func add_item(k: String, n: int) -> bool:
	return Items.add(c, k, n) == 0


func count_item(k: String) -> int:
	return Items.count(c, k)


func use_potion(k: String) -> void:
	for i in c.inv.size():
		if c.inv[i] != null and c.inv[i].key == k:
			use_bag_slot(i)
			return
	message.emit("No %s left" % Items.item(k).name, UI.MUTED)


## Use / equip the item in a bag slot (double- or right-click in the bag).
func use_bag_slot(i: int) -> void:
	var e = c.inv[i]
	if e == null or _dead:
		return
	var it := Items.item(e.key)
	match it.get("kind", ""):
		"consumable":
			if _pot_cd > 0.0:
				return
			var heal: Dictionary = it.get("heal", {})
			hp = mini(stats.maxHP, hp + int(stats.maxHP * heal.get("hp", 0.0)))
			mp = mini(stats.maxMP, mp + int(stats.maxMP * heal.get("mp", 0.0)))
			Items.remove_one(c, i)
			_pot_cd = float(it.get("cooldown", 1.5))
			avatar.play_once(&"Consume", 0.1, 1.5)
			message.emit("Used %s" % it.name, UI.GREEN)
		"avatar":
			wear_costume(it.mall_id)
			return
		"pet":
			toggle_pet(it.mall_id)
			return
		"equip":
			var why := Items.equip_from(c, i)
			message.emit(why if why != "" else "Equipped %s." % it.name, UI.RED if why != "" else UI.GREEN)
			equipment_changed()
			return
		_:
			return
	changed.emit()


func equipment_changed() -> void:
	avatar.set_equipment(c.equip)          # worn armour is shown on the model
	avatar.hold_equipment(c)               # and the weapon / shield in hand
	_recalc()
	hp = mini(hp, stats.maxHP)
	mp = mini(mp, stats.maxMP)
	changed.emit()


## After exp came from somewhere else than a kill (quest rewards): the skill
## points and attribute points of the levels gained, full HP / MP.
func after_exp_gain(old_lv: int, ups: int) -> void:
	if ups > 0:
		SkillBook.on_level_up(c, old_lv, int(c.level))
		CharacterStats.on_level_up(c)
		_recalc()
		hp = stats.maxHP
		mp = stats.maxMP
		Sound.play("levelup")
		message.emit("Level up! You are now level %d." % stats.level, UI.GOLD)
	skills_changed.emit()
	changed.emit()


func save() -> void:
	c.hp = hp
	c.mp = mp
	var now := Time.get_unix_time_from_system()
	c.skill_cd = {}
	for id in cooldowns:
		c.skill_cd[id] = now + float(cooldowns[id])
	c.lastPlayed = Time.get_unix_time_from_system()
	Game.save_characters()
