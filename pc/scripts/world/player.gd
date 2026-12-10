class_name Player
extends CharacterBody3D
## The local player's character: click-to-move (no movement keys), MMO orbit camera,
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
signal alchemy_result(res: Dictionary) # an alchemy attempt finished (here or on the server)

const WALK_SPEED := 6.6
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
var _attack_cd := 0.0
var _move_to := Vector3.INF
var _auto_attack := false
var pending_npc: Node3D = null    # NPC clicked on: the HUD opens it when we arrive
var _pending_skill := {}
var _combat_timer := 0.0
var _regen_acc := 0.0
var _save_timer := 10.0
var _dead := false
## A city teleport is under way: no walking, fighting or casting until it ends.
var travel_lock := false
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
var mount: Mount                 # the animal ridden (c.pets_out.mount), or null
var pets := {}                # "pickup" / "attack" -> Pet


func setup(t: Terrain, pos: Vector3, yaw: float, record := {}) -> void:
	terrain = t
	c = record if proxy else Game.current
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
	if not proxy:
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
	if riding():
		return Avatar.RIDE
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
		elif e.button_index == MOUSE_BUTTON_LEFT and e.pressed and not _dead and not travel_lock:
			_click(e.position, e.double_click)
	elif e is InputEventMouseMotion and _rmb:
		cam_yaw -= e.relative.x * 0.005
		cam_pitch = clampf(cam_pitch - e.relative.y * 0.004, -1.2, 0.25)
	elif e is InputEventKey and e.pressed and not e.echo and not _dead and not travel_lock:
		if Keys.is_action(e, "target"):
			target_nearest()
		elif Keys.is_action(e, "attack"):
			if target: _auto_attack = true
		elif e.keycode == KEY_ESCAPE:
			set_target(null)
		elif Keys.is_action(e, "skills"):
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


## Buy `n` of an item from a shop (n > 1 for stacking items such as potions).
## Gold rules live in Economy; the items go into the bag. With `wear` it is
## equipped at once if the level and class allow.
func buy_item(shop: String, k: String, wear := false, n := 1) -> Dictionary:
	if not near_npc("", shop):
		return _far("merchant")
	var r := Economy.buy(c, shop, k, n)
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
	if not near_npc():
		return _far("merchant")
	var r := Economy.sell(c, i)
	message.emit(r.msg, UI.GOLD if r.ok else UI.RED)
	if r.ok:
		changed.emit()
		save()
	return r


func buy_back(i: int) -> Dictionary:
	if not near_npc():
		return _far("merchant")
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
	if proxy:
		_proxy_physics(dt)
		return
	if online():
		_net_combat_state()
	if _dead:
		velocity = Vector3(0, velocity.y - 30.0 * dt, 0)
		move_and_slide()
		_update_camera(dt)
		return
	# walking is by mouse only (click the ground / a target): no movement keys
	var input := Vector2.ZERO
	input = input.limit_length(1.0)
	if typing():
		input = Vector2.ZERO
	if input.length() > 0.05:
		pending_npc = null
	var vel := Vector3.ZERO
	var speed: float = move_speed()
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
	if casting != "" or travel_lock:
		vel = Vector3.ZERO
	if vel.length() > 0.1:
		_face(global_position + vel, minf(1.0, dt * 12.0))
		avatar.play_base(Avatar.RIDE if riding() else Avatar.RUN, 0.15)
	else:
		avatar.play_base(_idle_anim())
	velocity = Vector3(vel.x, velocity.y - 30.0 * dt if not is_on_floor() else -2.0, vel.z)
	move_and_slide()
	var gy := terrain.height_at(global_position.x, global_position.z)
	if global_position.y < gy - 0.05:
		global_position.y = gy
	if not online():          # online the server picks up (drops are only shown here)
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
	if _dead or online():     # online HP / MP come from the server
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


## Where this character's arrows leave from: the bow hand, or chest height.
func shot_origin() -> Vector3:
	var b: Variant = avatar.bow_point() if avatar else null
	return b if b != null else global_position + Vector3(0, 1.4, 0)


func _basic_attack() -> void:
	_dismount_to_fight()
	_attack_cd = attack_interval()
	_combat_timer = 6.0
	var sp := ATTACK_CD / attack_interval()
	if c.archetype == "archer":
		avatar.play_once(&"Spell_Simple_Shoot", 0.1, 1.3 * sp)
		var inf0 := effects.find("infuse")
		avatar.bow_draw(0.38 / sp, "arrow" if inf0.is_empty() else String(inf0.el))
	else:
		avatar.play_once([&"Sword_Attack", &"Sword_Regular_A", &"Sword_Regular_B"].pick_random(), 0.1, 1.15 * sp)
	var t := target
	await get_tree().create_timer(0.38 / sp).timeout
	if not is_instance_valid(t) or t.is_dead() or _dead:
		return
	if c.archetype == "archer":
		var inf := effects.find("infuse")
		await SkillFx.projectile(get_parent(), shot_origin(), t, Vector3.ZERO, "arrow" if inf.is_empty() else "arrow:" + String(inf.el), 45.0)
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
	_dismount_to_fight()
	var s := SkillData.skill(id)
	var lv := SkillBook.skill_level(c, id)
	var t := target
	if needs_target(id) and (not is_instance_valid(t) or t.is_dead()):
		return
	if online():
		net_sink.call({"t": "skill", "id": id, "m": t.net_id if is_instance_valid(t) else -1})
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
			# a weapon infusion: the cooldown runs with the flame (it starts
			# when the weapon catches fire, after the opening), so the skill
			# is ready again the moment the flame goes out
			if String(s.get("act", "")) == "infuse" and cooldowns.has(id):
				var inf: Dictionary = effects.find("infuse")
				if not inf.is_empty():
					cooldowns[id] = maxf(SkillCombat.cooldown_of(id, lv), float(inf.left))
		return
	var anim := StringName(s.get("anim", "Spell_Simple_Shoot"))
	if c.archetype == "archer" and String(anim).begins_with("Sword"):
		anim = &"Spell_Simple_Shoot"
	avatar.play_once(anim, 0.1, 1.2 * sp)
	if c.archetype == "archer":
		avatar.bow_draw(cast + 0.3 / sp, SkillData.arrow_look(id))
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


## Where a fallen character wakes: the nearer town (Dunhuang or, past the
## ravine's middle, Constantinople, just inside its west gate).
static func town_spawn(at: Vector3) -> Vector3:
	if at.x > 900.0:
		return Vector3(Terrain.CITY2.x - 88.0, 0.0, 4.0)     # inside the great gate
	return Vector3(0, 0, 24)


func _die() -> void:
	hp = 0
	_dead = true
	_respawn_at = town_spawn(global_position)
	if terrain:
		_respawn_at.y = terrain.height_at(_respawn_at.x, _respawn_at.z) + 0.1
	if ItemMall.dismount(c):
		sync_pets()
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
	if kill_hook.is_valid():
		# on the game server: exp and loot are shared with the party
		kill_hook.call(self, m, gain, int(loot.gold), items)
	else:
		gain_exp(gain, "%s defeated" % m.def.name)
		spawn_drops(m.global_position, int(loot.gold), items)
	await get_tree().create_timer(1.2).timeout
	if target == m:
		set_target(null)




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
	_grow_pet(gain)
	if sp_gain > 0:
		floating.emit(global_position + Vector3(0, 2.3, 0), "+%d SP" % sp_gain, Color(0.6, 0.85, 1.0))
	_recalc()
	if ups > 0:
		hp = stats.maxHP
		mp = stats.maxMP
		Sound.play("levelup")
		message.emit("Level up! You are now level %d." % stats.level, UI.GOLD)
		SkillFx.burst(get_parent(), global_position + Vector3(0, 1, 0), Color(1.0, 0.85, 0.4), 2.0)
	changed.emit()


## The attack pet out gains the same EXP (PetGrowth); it cannot pass this
## character's level. Runs where the kill is counted: the game server online.
func _grow_pet(gain: int) -> void:
	var id := ItemMall.pet_out(c, "attack")
	if id == "" or not PetGrowth.grows(id):
		return
	var ups := PetGrowth.grant(c, id, gain, PetGrowth.max_level(int(c.level), Game.level_cap()))
	if ups > 0:
		message.emit("%s grew to level %d!" % [ItemMall.pet(id).name, PetGrowth.level(c, id)], Color(0.6, 0.95, 0.7))
	pets_changed.emit()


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


# ------------------------------------------------------------------ inventory
# ------------------------------------------------------------------ drops and pets
## True when drop `d` would fit (gold always does).
func can_pick(d: Drop) -> bool:
	if online():
		return false
	if proxy and d.has_meta("owners") and Time.get_ticks_msec() < int(d.get_meta("owners_until", 0)) and not net_id in d.get_meta("owners"):
		return false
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
	if online() or not can_pick(d):
		return false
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


## Movement speed (m/s): the base run, skills and buffs, and the mount ridden.
## The server checks moves against the same number.
func move_speed() -> float:
	return WALK_SPEED * (1.0 + float(stats.get("speedBonus", 0)) + ItemMall.mount_speed(c))


func riding() -> bool:
	return ItemMall.pet_out(c, "mount") != ""


## Attacking or casting from the saddle: get off first (on the server too,
## where the same attack runs on its copy of the character).
func _dismount_to_fight() -> void:
	if ItemMall.dismount(c):
		sync_pets()
		message.emit("You dismount to fight.", UI.GOLD)


## The mount ridden (c.pets_out.mount) is shown under the character. The
## server keeps no model: it only checks the speed.
func _sync_mount() -> void:
	var want := ItemMall.pet_out(c, "mount")
	if mount and is_instance_valid(mount) and mount.id != want:
		mount.release()
		mount = null
	if want != "" and not (mount and is_instance_valid(mount)) and avatar and not Game.server_mode \
			and PetModel.DEFS.has(String(ItemMall.pet(want).get("model", ""))):
		mount = Mount.new()
		add_child(mount)
		mount.setup(avatar, want)
	if not _dead and avatar:
		avatar.play_base(_idle_anim())


## Pets out (c.pets_out) are spawned, the others sent away.
func sync_pets() -> void:
	_sync_mount()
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
	if i < 0 or i >= c.inv.size():
		return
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
	if online():
		_net_prefs()
		return
	c.hp = hp
	c.mp = mp
	var now := Time.get_unix_time_from_system()
	c.skill_cd = {}
	for id in cooldowns:
		c.skill_cd[id] = now + float(cooldowns[id])
	c.lastPlayed = Time.get_unix_time_from_system()
	Game.save_characters()


# ================================================================== network
# A Player is one of three things:
#  - single player (default): everything runs here and is saved locally;
#  - online client (net_sink set): movement, camera, animations and effects
#    run here, but every change to the character goes to the game server
#    (act), combat is resolved there, and the record follows its snapshots;
#  - server proxy (proxy = true): the server's copy of a connected player.
#    It has no camera or input; it moves where its client says (checked),
#    fights with the same rules and owns the character record.

var proxy := false
var net_id := 0                    # server: the client's peer id
var npcs: Array = []               # server: NPCs for the range checks
var kill_hook: Callable            # server: party exp and loot sharing
var trade_hook: Callable           # server: the trade offer changed
var net_sink: Callable             # client: sends a message to the server
var _act_seq := 0
var _sent_combat := ""
var _net_t := 0


func online() -> bool:
	return net_sink.is_valid()


## Everything the UI changes on the character goes through here: applied at
## once (and, online, sent to the server, which applies the same rules to
## its own copy and sends the result back).
func act(op: String, args := []) -> Variant:
	var why := _lock_check(op, args)
	if why != "":
		message.emit(why, UI.RED)
		return {"ok": false, "msg": why}
	if online():
		_act_seq += 1
		net_sink.call({"t": "act", "op": op, "a": args, "seq": _act_seq})
	return apply_act(op, args)


# ------------------------------------------------------------------ alchemy
## Bag slots held by the alchemy window: they cannot be sold, moved, used,
## equipped or traded until the window lets go (client side only; the
## server checks every attempt on its own copy).
var alchemy_lock: Array = []
var alchemy_busy := false          # an attempt is on its way to the server
var _alch_rid := 0


func _lock_check(op: String, a: Array) -> String:
	if alchemy_lock.is_empty() and not alchemy_busy:
		return ""
	var touched: Array = []
	match op:
		"sell", "use", "equip", "t_put": touched = [_i(a, 0, -1)]
		"move": touched = [_i(a, 0, -1), _i(a, 1, -1)]
		"unequip": touched = [_i(a, 1, -1)]
		"sort": return "Close the alchemy window before sorting the bag."
	for i in touched:
		if i >= 0 and (i in alchemy_lock or alchemy_busy):
			return "That item is in use in the alchemy window."
	return ""


## Try request `req` (see Alchemy). Single player rolls here with the secure
## generator; online the server rolls and the answer comes back through
## alchemy_done. Returns at once ({pending: true} online).
func alchemy(req: Dictionary) -> Dictionary:
	req = Alchemy.clean(req)
	var why := Alchemy.check(c, req)
	if why != "":
		return {"ok": false, "msg": why}
	if alchemy_busy:
		return {"ok": false, "msg": "Please wait for the last attempt."}
	if online():
		alchemy_busy = true
		_alch_rid += 1
		net_sink.call({"t": "alch", "r": req, "rid": _alch_rid})
		return {"ok": true, "pending": true}
	var res := Alchemy.resolve(c, req, [Alchemy.secure_roll(), Alchemy.secure_roll()])
	alchemy_done(res)
	if res.ok:
		save()
	return res


## The result of an attempt (online: from the server; the bag follows in
## the next character sync).
func alchemy_done(res: Dictionary) -> void:
	alchemy_busy = false
	if bool(res.get("ok", false)):
		changed.emit()
	alchemy_result.emit(res)


## Server: one attempt by this player, rolled with the secure generator.
func net_alchemy(req) -> Dictionary:
	var res := Alchemy.resolve(c, Alchemy.clean(req), [Alchemy.secure_roll(), Alchemy.secure_roll()])
	if res.ok:
		changed.emit()
	return res


func last_act_seq() -> int:
	return _act_seq


func _s(a: Array, i: int, d := "") -> String:
	return String(a[i]) if i < a.size() and (a[i] is String or a[i] is StringName) else d


func _i(a: Array, i: int, d := 0) -> int:
	return int(a[i]) if i < a.size() and (a[i] is int or a[i] is float) else d


func apply_act(op: String, a: Array) -> Variant:
	match op:
		"buy": return buy_item(_s(a, 0), _s(a, 1), a.size() > 2 and bool(a[2]), _i(a, 3, 1))
		"sell": return sell_bag_slot(_i(a, 0, -1))
		"buy_back": return buy_back(_i(a, 0, -1))
		"mall_buy": return buy_from_mall(_s(a, 0))
		"wear": return wear_costume(_s(a, 0), _s(a, 1, "dress"), _i(a, 2, -1))
		"use":
			use_bag_slot(_i(a, 0, -1))
			return {"ok": true}
		"potion":
			use_potion(_s(a, 0))
			return {"ok": true}
		"pet": return toggle_pet(_s(a, 0))
		"learn": return learn_skill(_s(a, 0))
		"mastery": return raise_mastery(_s(a, 0))
		"build": return change_build(_s(a, 0))
		"attr": return add_attribute(_s(a, 0), clampi(_i(a, 1, 1), 1, 1000))
		"attr_auto": return auto_attributes(_s(a, 0))
		"move": return bag_move(_i(a, 0, -1), _i(a, 1, -1))
		"equip": return equip_slot(_i(a, 0, -1), _s(a, 1))
		"unequip": return unequip_slot(_s(a, 0), _i(a, 1, -1))
		"ring_swap": return ring_swap(_s(a, 0), _s(a, 1))
		"sort": return sort_bag()
		"q_talk": return quest_talk(_s(a, 0))
		"q_accept": return quest_accept(_s(a, 0))
		"q_turnin": return quest_turn_in(_s(a, 0))
		"q_abandon": return quest_abandon(_s(a, 0))
		"pet_move": return pet_store_move(_s(a, 0), _i(a, 1, -1), _i(a, 2, -1))
		"pet_sort": return pet_store_sort(_s(a, 0))
		"pet_take": return pet_take(_s(a, 0), _i(a, 1, -1))
		"pet_take_all": return pet_take_all(_s(a, 0))
		"t_put": return trade_put(_i(a, 0, -1))
		"t_take": return trade_take(_i(a, 0, -1))
		"t_gold": return trade_gold(_i(a, 0, 0))
		"prefs": return set_prefs(a[0] if a.size() > 0 and a[0] is Dictionary else {})
		"test_level": return test_level(_i(a, 0, 1))
	return {"ok": false, "msg": "Unknown action."}


## Test mode only (the server's setting when online): jump to a level.
func test_level(lv: int) -> Dictionary:
	if not Economy.TEST_MODE:
		return {"ok": false}
	lv = clampi(lv, 1, Game.level_cap())
	var old := int(c.level)
	c.level = lv
	c.exp = 0
	if lv > old:
		SkillBook.on_level_up(c, old, lv)
	SkillBook.ensure(c)
	return _after_skill_change({"ok": true, "msg": "Test mode: level set to %d." % lv})


## Server: is this player close to an NPC (by role id, or any shop / one shop)?
func near_npc(npc_id := "", shop := "*") -> bool:
	if not proxy:
		return true
	for n in npcs:
		if not is_instance_valid(n) or n.global_position.distance_to(global_position) > 9.0:
			continue
		if npc_id != "" and String(n.get_meta("npc_id", "")) == npc_id:
			return true
		if npc_id == "" and n.has_meta("shop") and (shop == "*" or String(n.get_meta("shop")) == shop):
			return true
	return false


func _far(what: String) -> Dictionary:
	var r := {"ok": false, "msg": "You are too far from the %s." % what, "error": "far"}
	message.emit(r.msg, UI.RED)
	return r


# ------------------------------------------------------------------ bag and equipment
func bag_move(from: int, to: int) -> Dictionary:
	if from < 0 or to < 0 or from >= c.inv.size() or to >= c.inv.size():
		return {"ok": false}
	Items.move(c, from, to)
	changed.emit()
	save()
	return {"ok": true}


func equip_slot(idx: int, slot := "") -> String:
	if idx < 0 or idx >= c.inv.size():
		return "Nothing there."
	var why := Items.equip_from(c, idx, slot)
	if why != "":
		message.emit(why, UI.RED)
	equipment_changed()
	save()
	return why


func unequip_slot(slot: String, idx := -1) -> String:
	if not Items.EQUIP_SLOTS.has(slot):
		return "Nothing there."
	var why := Items.unequip(c, slot, idx)
	message.emit(why if why != "" else "Unequipped.", UI.RED if why != "" else UI.MUTED)
	equipment_changed()
	save()
	return why


## The two ring slots (or any two slots taking the same kind) swap.
func ring_swap(a: String, b: String) -> Dictionary:
	if not Items.EQUIP_SLOTS.has(a) or not Items.EQUIP_SLOTS.has(b) or Items.EQUIP_SLOTS[a].accepts != Items.EQUIP_SLOTS[b].accepts:
		return {"ok": false}
	Items.swap_slots(c, a, b)
	equipment_changed()
	save()
	return {"ok": true}


func sort_bag() -> Dictionary:
	Items.sort_bag(c)
	changed.emit()
	save()
	return {"ok": true}


# ------------------------------------------------------------------ quests
func quest_talk(npc: String) -> Array:
	if not near_npc(npc):
		return []
	var met := Quests.on_talk(c, npc)
	for id in met:
		message.emit("Quest updated: %s" % Quests.data(id).title, UI.GOLD)
	if not met.is_empty():
		save()
	return met


func quest_accept(id: String) -> String:
	var q := Quests.data(id)
	if q.is_empty():
		return "Unknown quest."
	if not near_npc(String(q.giver)):
		return _far(Quests.NPC_NAMES.get(q.giver, "quest giver")).msg
	var why := Quests.accept(c, id)
	if why != "":
		message.emit(why, UI.RED)
		return why
	message.emit("Quest accepted: %s" % q.title, UI.GOLD)
	Sound.play("quest_accept")
	changed.emit()
	save()
	return ""


func quest_turn_in(id: String) -> Dictionary:
	var q := Quests.data(id)
	if q.is_empty():
		return {"error": "Unknown quest."}
	if not near_npc(Quests.turn_in_npc(id)):
		return {"error": _far(Quests.NPC_NAMES.get(Quests.turn_in_npc(id), "quest giver")).msg}
	var old_lv := int(c.level)
	var r := Quests.turn_in(c, id)
	if r.error != "":
		message.emit(r.error, UI.RED)
		return r
	var names := PackedStringArray()
	for e in r.items:
		names.append(String(Items.item(e[0]).get("name", e[0])))
	message.emit("Quest complete: %s  +%d EXP, +%d gold%s" % [q.title, r.exp, r.gold,
		(", " + ", ".join(names)) if not names.is_empty() else ""], UI.GOLD)
	Sound.play("quest_done")
	after_exp_gain(old_lv, int(r.levels))
	if not proxy:
		SkillFx.burst(get_parent(), global_position + Vector3(0, 1, 0), Color(1.0, 0.85, 0.4), 1.4)
	save()
	return r


func quest_abandon(id: String) -> Dictionary:
	if Quests.data(id).is_empty():
		return {"ok": false}
	Quests.abandon(c, id)
	message.emit("Quest abandoned: %s" % Quests.data(id).title, UI.MUTED)
	changed.emit()
	save()
	return {"ok": true}


# ------------------------------------------------------------------ pet storage
func _pet_ok(pet: String) -> bool:
	return ItemMall.pet(pet).size() > 0 and ItemMall.owns(c, pet)


func pet_store_move(pet: String, a: int, b: int) -> Dictionary:
	if not _pet_ok(pet):
		return {"ok": false}
	PetStore.move(c, pet, a, b)
	pets_changed.emit()
	save()
	return {"ok": true}


func pet_store_sort(pet: String) -> Dictionary:
	if not _pet_ok(pet):
		return {"ok": false}
	PetStore.sort(c, pet)
	pets_changed.emit()
	save()
	return {"ok": true}


func pet_take(pet: String, i: int) -> String:
	if not _pet_ok(pet):
		return "No such pet."
	var why := PetStore.take(c, pet, i)
	if why != "":
		message.emit(why, UI.RED)
	changed.emit()
	pets_changed.emit()
	save()
	return why


func pet_take_all(pet: String) -> int:
	if not _pet_ok(pet):
		return 0
	var n := PetStore.take_all(c, pet)
	changed.emit()
	pets_changed.emit()
	save()
	return n


# ------------------------------------------------------------------ trade escrow
func trade_put(idx: int) -> String:
	var why := TradeLogic.put_item(c, idx)
	_after_trade_change()
	return why


func trade_take(i: int) -> String:
	var why := TradeLogic.take_item(c, i)
	_after_trade_change()
	return why


func trade_gold(n: int) -> String:
	var why := TradeLogic.set_gold(c, n)
	_after_trade_change()
	return why


func _after_trade_change() -> void:
	if trade_hook.is_valid():
		trade_hook.call(self)
	changed.emit()


# ------------------------------------------------------------------ preferences
## Hotbar, pick filter and attribute mode: harmless settings the client may
## send freely (checked for their shape).
func set_prefs(d: Dictionary) -> Dictionary:
	# (a client may send fewer pages, e.g. an older one with two: SkillBook
	# pads them)
	if d.get("hotbar") is Dictionary and d.hotbar.get("pages") is Array and d.hotbar.pages.size() >= 1 \
			and d.hotbar.pages.size() <= SkillBook.HOTBAR_PAGES:
		var pages: Array = []
		for pg in d.hotbar.pages:
			if not pg is Array or pg.size() != SkillBook.HOTBAR_SLOTS:
				return {"ok": false}
			var row: Array = []
			for e in pg:
				if e is Dictionary and String(e.get("t", "")) in ["skill", "item", "attack"]:
					row.append(_clean_slot(e))
				else:
					row.append(null)
			pages.append(row)
		var hb: Dictionary = d.hotbar.duplicate()
		hb.pages = pages
		hb.page = clampi(int(hb.get("page", 0)), 0, SkillBook.HOTBAR_PAGES - 1)
		c.hotbar = hb
		SkillBook.hotbar(c)
	if d.get("pick_filter") is Dictionary:
		c.pick_filter = d.pick_filter.duplicate(true)
	if d.has("attr_mode"):
		CharacterStats.set_mode(c, String(d.attr_mode))
	return {"ok": true}


static func _clean_slot(e: Dictionary) -> Dictionary:
	var out := {"t": String(e.t)}
	if e.has("id"):
		out.id = String(e.id)
	if e.has("key"):
		out.key = String(e.key)
	return out


func _net_prefs() -> void:
	net_sink.call({"t": "act", "op": "prefs", "a": [{"hotbar": c.get("hotbar", {}), "pick_filter": c.get("pick_filter", {}),
		"attr_mode": c.get("attr_mode", "")}], "seq": _act_seq})


# ------------------------------------------------------------------ server proxy
## Server: build this player for a connected client (no camera, no input).
func setup_proxy(t: Terrain, record: Dictionary, pos: Vector3, yaw: float, peer: int, npc_list: Array) -> void:
	proxy = true
	net_id = peer
	npcs = npc_list
	set_process_unhandled_input(false)
	setup(t, pos, yaw, record)
	_net_t = Time.get_ticks_msec()


func _proxy_physics(_dt: float) -> void:
	if _dead:
		return
	if target and is_instance_valid(target) and target.is_dead():
		_auto_attack = false
		_pending_skill = {}
	if not _pending_skill.is_empty() and Time.get_ticks_msec() - int(_pending_skill.get("at", 0)) > 4000:
		_pending_skill = {}
	if target and is_instance_valid(target) and not target.is_dead() and (_auto_attack or not _pending_skill.is_empty()):
		# the client walks into range; its position reaches us a little late
		var reach: float = float(_pending_skill.get("range", attack_range())) + 1.5
		if _flat(target.global_position) <= reach:
			_face(target.global_position, 1.0)
			if not _pending_skill.is_empty():
				var sk: Dictionary = _pending_skill
				_pending_skill = {}
				_cast(String(sk.id))
			elif _attack_cd <= 0.0 and not avatar.is_busy():
				_basic_attack()
	for d: Drop in get_tree().get_nodes_in_group("drops"):
		if _flat(d.global_position) < 1.4 and absf(d.global_position.y - global_position.y) < 2.0 and can_pick(d):
			pick_up(d)


## Server: the client moved. Refused (false) when faster than possible.
func net_move(pos: Vector3, yaw: float) -> bool:
	if _dead:
		return false
	var now := Time.get_ticks_msec()
	var dt := clampf((now - _net_t) / 1000.0, 0.05, 2.0)
	var flat := Vector2(pos.x - global_position.x, pos.z - global_position.z).length()
	var maxd := move_speed() * dt * 1.6 + 1.0
	if flat > maxd:
		return false
	if not Terrain.walkable(pos.x, pos.z):
		return false             # beyond the rim of the region
	_net_t = now
	var gy := terrain.height_at(pos.x, pos.z)
	pos.y = clampf(pos.y, gy - 2.0, gy + 25.0)
	global_position = pos
	rotation.y = yaw
	return true


func net_attack(m: Monster) -> void:
	if _dead or not m or m.is_dead():
		return
	set_target(m)
	_auto_attack = true
	_combat_timer = 6.0


func net_stop() -> void:
	_auto_attack = false
	_pending_skill = {}


func net_skill(id: String, m: Monster) -> void:
	var why := skill_ready(id)
	if why != "" or casting != "":
		return
	if not needs_target(id):
		_cast(id)
		return
	if not m or m.is_dead():
		return
	set_target(m)
	var lv := SkillBook.skill_level(c, id)
	_pending_skill = {"id": id, "range": SkillCombat.skill_range(c, stats, id, lv), "at": Time.get_ticks_msec()}


## Server: put the player somewhere (respawn); the client is told.
func respawn_point() -> Vector3:
	return _respawn_at


# ------------------------------------------------------------------ online client
## Client: tell the server what we are fighting (auto-attack on / off).
func _net_combat_state() -> void:
	var want := ""
	if target and is_instance_valid(target) and not target.is_dead() and _auto_attack and not _dead:
		want = "a%d" % target.net_id
	if want != _sent_combat:
		_sent_combat = want
		net_sink.call({"t": "attack", "m": target.net_id} if want != "" else {"t": "stop"})


## Client: HP / MP / death as the server has them.
func net_state(new_hp: int, new_mp: int, dead: bool) -> void:
	var was := [hp, mp]
	hp = new_hp
	mp = new_mp
	if dead and not _dead:
		_dead = true
		casting = ""
		_auto_attack = false
		_pending_skill = {}
		_move_to = Vector3.INF
		avatar._oneshot = true
		avatar.anim.play(&"Death01", 0.15)
	elif not dead and _dead:
		_dead = false
		avatar._oneshot = false
		set_target(null)
		avatar.play_base(_idle_anim())
	if was != [hp, mp] or dead != _dead:
		changed.emit()


func net_teleport(pos: Vector3) -> void:
	global_position = pos
	velocity = Vector3.ZERO
	_move_to = Vector3.INF


# ------------------------------------------------------------------ city teleport
## Travel by a city's teleporter to the city `to` (TeleportDatabase): checked,
## paid and done here, at once. Runs on the game server (the only place it
## happens online; the client gets the result and plays the journey) and in
## single player. -> {ok, msg, from, to, fee, pos, yaw}
func city_teleport(to: String) -> Dictionary:
	if _dead:
		return {"ok": false, "msg": "You cannot travel while dead.", "error": "dead"}
	if casting != "":
		return {"ok": false, "msg": "Finish your skill first.", "error": "busy"}
	var r := TeleportDatabase.resolve(c, global_position, to)
	if not r.ok:
		return r
	var at: Vector3 = r.pos
	at.y = terrain.height_at(at.x, at.z) + 0.05 if terrain else at.y
	r.pos = at
	arrive_at(at, float(r.yaw))
	_net_t = Time.get_ticks_msec()          # (server) the next position report starts from here
	changed.emit()
	return r


## Put the character down at `at` facing `yaw` (a teleport's arrival): stop
## walking and fighting, and bring the camera straight behind.
func arrive_at(at: Vector3, yaw: float) -> void:
	global_position = at
	rotation.y = yaw
	velocity = Vector3.ZERO
	_move_to = Vector3.INF
	pending_npc = null
	_auto_attack = false
	_pending_skill = {}
	if target:
		set_target(null)
	if not proxy and camera:
		cam_yaw = yaw + PI
		_update_camera(0.0)


## Client: the server's copy of the character replaces ours.
func net_sync(snap: Dictionary) -> void:
	var old_equip: String = JSON.stringify([c.get("equip", {}), c.get("equip_plus", {})])
	var old_pets: String = JSON.stringify(c.get("pets_out", []))
	var old_look: String = JSON.stringify([c.get("avatar_hat"), c.get("avatar"), c.get("avatar_att")])
	for k in c.keys():
		if not snap.has(k):
			c.erase(k)
	for k in snap:
		c[k] = snap[k]
	Items.ensure(c)
	_recalc()
	if JSON.stringify([c.get("equip", {}), c.get("equip_plus", {})]) != old_equip:
		equipment_changed()
	if JSON.stringify([c.get("avatar_hat"), c.get("avatar"), c.get("avatar_att")]) != old_look:
		for k: String in ItemMall.SLOT_KEY.values():
			if c.has(k):
				avatar.appearance[k] = c[k]
			else:
				avatar.appearance.erase(k)
		avatar.apply_appearance()
		look_changed.emit()
	if JSON.stringify(c.get("pets_out", [])) != old_pets:
		sync_pets()
	pets_changed.emit()
	skills_changed.emit()
	changed.emit()
