class_name Monster
extends CharacterBody3D
## A field monster: wanders around its spawn slot, notices the player (aggressive
## species), chases, attacks with the shared combat rules, leashes back home,
## dies with loot and EXP, and respawns after the configured delay.
## Perception runs SENSE_HZ times a second (not every frame): the nearest
## living player inside the aggro range that the monster can see (a ray
## against the world layer, so not through walls or hills) is noticed, and
## after REACTION seconds the chase starts. A stuck guard watches progress
## while moving: a wander gives up, a chase goes home, and a monster that
## cannot walk home is put back at its spawn.
## Alone it runs here. On a game server the server runs it (with every
## connected player as a possible target) and the clients only show it:
## `remote` monsters follow the server's state (net_state) and never decide
## anything themselves.

signal died(m: Monster)

enum S { IDLE, WANDER, CHASE, ATTACK, RETURN, DEAD }

var key := ""
var def := {}
var stats := {}
var level := 1
var hp := 1
var state := S.IDLE
var home := Vector3.ZERO
var target: Node3D
var model: CreatureModel
var terrain: Terrain
var _timer := 0.0
var _attack_cd := 0.0
var _wander_to := Vector3.ZERO
var _respawn := 3.0
var nameplate: Label3D
var _hp_bar: Sprite3D
var effects := StatusEffects.new()     # burn, bleed, slow, freeze, stun
var _frozen_anim := false
var net_id := -1                       # index in the spawn list (same on server and clients)
var last_hit_by: Node3D                # who dealt the last blow (the server rewards them)
var remote := false                    # client of a game server: a puppet of the server's monster
var attacks := 0                       # server: counts attacks (clients play the swing)
var _net_pos := Vector3.ZERO
var _net_yaw := 0.0
var _net_state := 0
var _net_attacks := 0
var _net_seen := false                 # a state came from the server (until then: stand at the spawn)
const SENSE_HZ := 8.0
const REACTION := 0.3                  # seconds between noticing a player and charging
const STUCK_TIME := 2.0                # seconds without STUCK_DIST of progress = stuck
const STUCK_DIST := 0.5
var _sense := 0.0
var _spotted: Node3D                   # noticed, charging after _react
var _react := 0.0
var _prog_pos := Vector3.ZERO
var _prog_t := 0.0
var _prog_state := -1


func setup(k: String, lvl: int, pos: Vector3, t: Terrain, seed_n := 0) -> void:
	key = k
	def = Game.data.monsters[k]
	level = lvl
	terrain = t
	home = pos
	stats = Rules.monster_stats(k, lvl)
	hp = stats.maxHp
	_respawn = float(def.get("respawn", Game.data.config.get("RESPAWN_SECONDS", 3)))   # a world boss names its own
	_sense = randf() / SENSE_HZ          # spread the monsters' perception over the frames
	collision_layer = 4
	collision_mask = 1
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	var size := CreatureModel.size_of(k, def)
	cap.radius = clampf(float(size[1]), 0.3, 1.6)
	cap.height = maxf(float(size[0]) * 0.95, cap.radius * 2.0 + 0.1)
	cs.shape = cap
	cs.position.y = cap.height / 2.0
	add_child(cs)
	model = CreatureModel.new()
	add_child(model)
	model.setup(k, def, seed_n)
	nameplate = Label3D.new()
	nameplate.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	nameplate.no_depth_test = false
	nameplate.fixed_size = true
	nameplate.pixel_size = 0.0009
	nameplate.font_size = 20
	nameplate.outline_size = 6
	nameplate.position.y = float(size[0]) + 0.3
	nameplate.text = "%s  Lv %d" % [def.name, level]
	nameplate.modulate = _name_color()
	nameplate.visibility_range_end = 45.0
	add_child(nameplate)
	position = pos
	rotation.y = randf() * TAU
	_timer = randf_range(1.0, 4.0)


func _name_color() -> Color:
	var diff: int = level - int(Game.current.get("level", 1))
	if diff >= 5: return Color(1.0, 0.35, 0.3)
	if diff >= 2: return Color(1.0, 0.7, 0.3)
	if diff >= -2: return Color(1.0, 1.0, 0.85)
	if diff >= -6: return Color(0.5, 0.9, 0.5)
	return Color(0.65, 0.65, 0.65)


func is_dead() -> bool:
	return state == S.DEAD


func head_pos() -> Vector3:
	return global_position + Vector3(0, nameplate.position.y - 0.3, 0)


const LOD_FAR := 150.0               # farther than this from the camera: not drawn, not animated
var _lod_t := randf() * 0.5


## Farther than this from every player, an idle monster sleeps: no AI, no
## physics (126 monsters moving every physics tick cost more than the rest of
## the game together). It wakes up within LOD_STEP when a player comes near.
const ACTIVE_RANGE := 90.0
const LOD_STEP := 0.5
var _awake := true


func _process(dt: float) -> void:
	_lod_t -= dt
	if _lod_t > 0.0 or not is_instance_valid(model):
		return
	_lod_t = LOD_STEP
	_update_awake()
	if Game.server_mode:
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var far := global_position.distance_squared_to(cam.global_position) > LOD_FAR * LOD_FAR
	if model.visible == far:
		model.visible = not far
		if model.anim:
			model.anim.active = not far


## Sleep (no physics) far from every player while idle; a chase, a return,
## a death or a status effect keeps the monster awake.
func _update_awake() -> void:
	if remote:
		return                          # a puppet follows the server
	var near := INF
	for p in get_tree().get_nodes_in_group("player"):
		near = minf(near, global_position.distance_squared_to((p as Node3D).global_position))
	var busy := state in [S.CHASE, S.ATTACK, S.RETURN, S.DEAD] or not effects.list.is_empty()
	var awake := busy or near < ACTIVE_RANGE * ACTIVE_RANGE
	if not awake and state == S.WANDER:
		state = S.IDLE                  # nobody near to see it wander
		_timer = randf_range(2.0, 6.0)
	if awake == _awake:
		return
	_awake = awake
	set_physics_process(awake)
	if not awake:
		velocity = Vector3.ZERO
		if model:
			model.play(&"Idle")


func is_awake() -> bool:
	return _awake


func _physics_process(dt: float) -> void:
	if remote:
		_puppet(dt)
		return
	if state == S.DEAD:
		_timer -= dt
		if _timer <= 0.0:
			_revive()
		return
	# status effects: damage over time, then freeze / stun / slow
	for d in effects.tick(dt):
		if state == S.DEAD:
			break
		var src = d.source
		if is_instance_valid(src):
			src.floating.emit(head_pos(), "%d" % d.amount, StatusEffects.INFO[d.type][2])
		take_damage(int(d.amount), src if is_instance_valid(src) else null)
	if state == S.DEAD:
		return
	if effects.changed:
		effects.changed = false
		SkillFx.sync_status(self, effects, nameplate.position.y - 0.3)
	var frozen := effects.has("freeze")
	if frozen != _frozen_anim and model and model.anim:
		_frozen_anim = frozen
		model.anim.speed_scale = 0.0 if frozen else 1.0
	if effects.disabled():
		velocity = Vector3(0, velocity.y - 30.0 * dt, 0)
		move_and_slide()
		if effects.has("stun") and model:
			model.play(&"Idle")
		return
	var slow := effects.speed_factor()
	_attack_cd -= dt * slow
	var speed: float = def.get("speed", 4.0) * slow
	var vel := Vector3.ZERO
	match state:
		S.IDLE:
			model.play(&"Idle")
			_timer -= dt
			if _timer <= 0.0:
				_wander_to = home + Vector3(randf_range(-9, 9), 0, randf_range(-9, 9))
				state = S.WANDER
			_look_for_player()
		S.WANDER:
			vel = _steer(_wander_to, speed * 0.35)
			model.play(&"Walk")
			if _flat_dist(_wander_to) < 0.8:
				state = S.IDLE
				_timer = randf_range(3.0, 8.0)
			_look_for_player()
		S.CHASE:
			if not _valid_target() or _flat_dist(home) > def.get("leash", 34.0):
				_go_home()
			else:
				var reach: float = def.get("attackRange", 2.0) + 0.4
				if _flat_dist(target.global_position) <= reach:
					state = S.ATTACK
				else:
					vel = _steer(target.global_position, speed)
					model.play(&"Run")
		S.ATTACK:
			if not _valid_target():
				_go_home()
			else:
				_face(target.global_position)
				var reach: float = def.get("attackRange", 2.0) + 0.6
				if _flat_dist(target.global_position) > reach:
					state = S.CHASE
				elif _attack_cd <= 0.0:
					_attack_cd = def.get("attackCd", 1.8)
					attacks += 1
					model.play_once(&"Attack")
					_hit_target_later()
				else:
					model.play(&"Idle")
		S.RETURN:
			vel = _steer(home, speed * 1.2)
			model.play(&"Run")
			hp = mini(stats.maxHp, hp + int(stats.maxHp * 0.5 * dt) + 1)
			if _flat_dist(home) < 1.5:
				state = S.IDLE
				hp = stats.maxHp
				_timer = 2.0
	_stuck_guard(dt, vel)
	if vel.length_squared() < 0.0001 and is_on_floor() and velocity.y <= 0.0:
		velocity = Vector3.ZERO           # standing on the ground: nothing to move
		return
	velocity = Vector3(vel.x, velocity.y - 30.0 * dt, vel.z)
	move_and_slide()
	var gy := terrain.height_at(global_position.x, global_position.z)
	if global_position.y < gy:
		global_position.y = gy
		velocity.y = 0.0


func _valid_target() -> bool:
	return is_instance_valid(target) and not target.is_dead()


func _look_for_player() -> void:
	if not def.get("aggressive", false):
		return
	var dt := get_physics_process_delta_time()
	if _spotted:
		# noticed: turn to it, charge after the reaction time (if still in reach)
		_react -= dt
		if not is_instance_valid(_spotted) or _spotted.is_dead() or _flat_dist(_spotted.global_position) > float(def.get("aggroRange", 10.0)) * 1.3:
			_spotted = null
		elif _react <= 0.0:
			target = _spotted
			_spotted = null
			state = S.CHASE
		else:
			_face(_spotted.global_position)
		return
	_sense -= dt
	if _sense > 0.0:
		return
	_sense = 1.0 / SENSE_HZ
	# the nearest living, visible player (on a server every connected player counts)
	var near: Array = []
	var reach: float = def.get("aggroRange", 10.0)
	for p in get_tree().get_nodes_in_group("player"):
		if p.is_dead():
			continue
		var d := _flat_dist(p.global_position)
		if d < reach:
			near.append([d, p])
	near.sort_custom(func(a, b): return a[0] < b[0])
	for e in near:
		if _can_see(e[1]):
			_spotted = e[1]
			_react = REACTION
			return


## A clear line from the monster's eyes to the player's chest or head
## (world layer only: walls, buildings, terrain).
func _can_see(p: Node3D) -> bool:
	var space := get_world_3d().direct_space_state
	var eye := head_pos() - Vector3(0, 0.25, 0)
	for h in [1.2, 1.7]:
		var q := PhysicsRayQueryParameters3D.create(eye, p.global_position + Vector3(0, h, 0), 1)
		if space.intersect_ray(q).is_empty():
			return true
	return false


## No progress while moving for STUCK_TIME: give up the wander, stop a chase,
## or put a monster that cannot walk home back at its spawn.
func _stuck_guard(dt: float, vel: Vector3) -> void:
	if vel.length_squared() < 0.01 or not (state in [S.WANDER, S.CHASE, S.RETURN]) or state != _prog_state:
		_prog_t = 0.0
		_prog_pos = global_position
		_prog_state = state
		return
	_prog_t += dt
	if _prog_t < STUCK_TIME:
		return
	var moved := Vector2(global_position.x - _prog_pos.x, global_position.z - _prog_pos.z).length()
	_prog_t = 0.0
	_prog_pos = global_position
	if moved >= STUCK_DIST:
		return
	match state:
		S.WANDER:
			state = S.IDLE
			_timer = randf_range(1.0, 3.0)
		S.CHASE:
			_go_home()
		S.RETURN:
			global_position = Vector3(home.x, terrain.height_at(home.x, home.z), home.z)
			velocity = Vector3.ZERO
			hp = stats.maxHp
			state = S.IDLE
			_timer = 2.0


func _go_home() -> void:
	target = null
	_spotted = null
	state = S.RETURN


func _flat_dist(p: Vector3) -> float:
	return Vector2(global_position.x - p.x, global_position.z - p.z).length()


func _face(p: Vector3) -> void:
	var d := p - global_position
	if Vector2(d.x, d.z).length() > 0.05:
		rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), 0.25)


func _steer(p: Vector3, speed: float) -> Vector3:
	var d := p - global_position
	d.y = 0
	if d.length() < 0.1:
		return Vector3.ZERO
	_face(p)
	return d.normalized() * speed


func _hit_target_later() -> void:
	# the blow lands with the attack animation's strike (CreatureModel.HIT_TIME)
	await get_tree().create_timer(CreatureModel.hit_time(key, def)).timeout
	if state == S.DEAD or not _valid_target():
		return
	if _flat_dist(target.global_position) <= def.get("attackRange", 2.0) + 1.2:
		target.take_hit(self, {"atk": stats.atk, "hit": stats.hit, "level": level, "critChance": 0.05})


## Called by the player's attacks. Returns the roll result.
func take_damage(amount: int, attacker: Node3D) -> void:
	if attacker is Player and amount > 0:
		Sound.play("hit", randf_range(0.9, 1.1), -4.0)
	if remote:
		return                         # the server decides
	if state == S.DEAD:
		return
	if attacker and amount >= 0:
		last_hit_by = attacker
	hp -= amount
	if hp <= 0:
		_die()
		return
	if attacker and state in [S.IDLE, S.WANDER, S.RETURN]:
		target = attacker
		state = S.CHASE
	if randf() < 0.35 and not effects.disabled():
		model.play_once(&"Hit")


func _die() -> void:
	hp = 0
	state = S.DEAD
	effects.clear()
	SkillFx.sync_status(self, effects, 1.0)
	if model and model.anim:
		model.anim.speed_scale = 1.0
	_frozen_anim = false
	_timer = _respawn + 3.0         # corpse lingers ~3 s, then the configured respawn delay
	model.play_death()
	collision_layer = 0
	nameplate.visible = false
	died.emit(self)
	var tw := create_tween()
	tw.tween_interval(2.6)
	tw.tween_property(model, "position:y", -1.2, 0.6)


func _revive() -> void:
	position = home + Vector3(randf_range(-4, 4), 0, randf_range(-4, 4))
	position.y = terrain.height_at(position.x, position.z)
	hp = stats.maxHp
	state = S.IDLE
	_timer = 2.0
	collision_layer = 4
	nameplate.visible = true
	nameplate.modulate = _name_color()
	model.queue_free()
	model = CreatureModel.new()
	add_child(model)
	model.setup(key, def, randi() % 7)


# ------------------------------------------------------------------ server state
## Server: the compact state sent to the clients near this monster.
func net_pack() -> Array:
	var fx: Array = []
	for e in effects.list:
		if not String(e.type) in fx:
			fx.append(String(e.type))
	return [net_id, global_position, rotation.y, int(state), hp, attacks, fx]


## Client: the server's state for this puppet.
func net_state(pos: Vector3, yaw: float, st: int, new_hp: int, atk: int, fx: Array) -> void:
	_net_pos = pos
	_net_yaw = yaw
	hp = new_hp
	if not _net_seen:
		_net_seen = true
		global_position = pos
	if st == S.DEAD and state != S.DEAD:
		state = S.DEAD
		_die_visual()
	elif st != S.DEAD and state == S.DEAD:
		_revive()
		global_position = pos
		_net_attacks = atk
	elif global_position.distance_to(pos) > 20.0:
		global_position = pos               # first state, or a long way off
	_net_state = st
	state = st
	if atk != _net_attacks:
		_net_attacks = atk
		if st != S.DEAD and model:
			model.play_once(&"Attack")
	# status effects (freeze / stun / burn...) are shown, not simulated
	var cur: Array = []
	for e in effects.list:
		cur.append(String(e.type))
	cur.sort()
	var want := fx.duplicate()
	want.sort()
	if cur != want:
		effects.list.clear()
		for t in want:
			effects.list.append({"type": String(t), "dur": 99.0})
		SkillFx.sync_status(self, effects, nameplate.position.y - 0.3)
	var frozen := effects.has("freeze")
	if frozen != _frozen_anim and model and model.anim:
		_frozen_anim = frozen
		model.anim.speed_scale = 0.0 if frozen else 1.0


func _puppet(dt: float) -> void:
	if state == S.DEAD or not _net_seen:
		return
	var before := global_position
	global_position = global_position.lerp(_net_pos, clampf(dt * 8.0, 0.0, 1.0))
	rotation.y = lerp_angle(rotation.y, _net_yaw, clampf(dt * 10.0, 0.0, 1.0))
	var moving := Vector2(global_position.x - before.x, global_position.z - before.z).length() / maxf(dt, 0.001)
	if model and not effects.disabled():
		model.play(&"Run" if moving > 3.0 else (&"Walk" if moving > 0.4 else &"Idle"))


## Death as seen by a client (the server already rewarded the killer).
func _die_visual() -> void:
	hp = 0
	effects.clear()
	SkillFx.sync_status(self, effects, 1.0)
	if model and model.anim:
		model.anim.speed_scale = 1.0
	_frozen_anim = false
	model.play_death()
	collision_layer = 0
	nameplate.visible = false
	var tw := create_tween()
	tw.tween_interval(2.6)
	tw.tween_property(model, "position:y", -1.2, 0.6)
