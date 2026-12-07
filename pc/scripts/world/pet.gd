class_name Pet
extends Node3D
## A summoned Item Mall pet (ItemMall.PETS) following the player.
##  - pickup pets (bee, hummingbird, penguin) go to the nearest drop within
##    PICK_RANGE of the player that the pick filter wants, put it in their own
##    storage (PetStore) and come back;
##  - attack pets (dog) run to the monster the player is fighting and bite it
##    (damage from the player's attack, BITE_MULT), aggro stays on the player.
## Flying pets hover at FLY height, the others walk on the terrain.
##
## Runs locally — this is the single-player preview; a server would own pets.

const PICK_RANGE := 14.0
const FIGHT_RANGE := 22.0
const BITE_CD := 1.5
const BITE_MULT := 0.4
const FLY := {"bee": 1.5, "hummingbird": 1.7}

var id := ""
var def: Dictionary
var player: Player
var terrain: Terrain
var model: PetModel
var _drop: Drop
var _bite_cd := 0.0
var _t := 0.0
var _still := 0.0
var _label: Label3D


func setup(p: Player, pet_id: String) -> void:
	player = p
	terrain = p.terrain
	id = pet_id
	def = ItemMall.pet(pet_id)
	model = PetModel.new()
	add_child(model)
	model.setup(def.model)
	_label = Label3D.new()
	_label.text = def.name
	_label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_label.fixed_size = true
	_label.pixel_size = 0.0011
	_label.font_size = 20
	_label.outline_size = 6
	_label.modulate = Color(0.6, 0.95, 0.7)
	_label.position.y = float(model.def.h) + 0.25
	add_child(_label)
	add_to_group("pets")
	global_position = _home()
	rotation.y = player.rotation.y


func _flying() -> bool:
	return FLY.has(def.model)


## Where the pet waits: behind the player, to the left (pickup) or right (attack).
func _home() -> Vector3:
	var side := -0.9 if def.kind == "pickup" else 0.9
	var p := player.global_position + player.global_transform.basis * Vector3(side, 0, -1.0)
	return _ground(p)


func _ground(p: Vector3) -> Vector3:
	var y := terrain.height_at(p.x, p.z)
	if _flying():
		y += float(FLY[def.model]) + sin(_t * 2.2) * 0.1
	return Vector3(p.x, y, p.z)


func _process(dt: float) -> void:
	if not is_instance_valid(player):
		queue_free()
		return
	_t += dt
	_bite_cd -= dt
	var goal := _home()
	var speed := 8.0
	var acting := false
	if def.kind == "pickup":
		_pickup_goal()
		if _drop:
			goal = _ground(_drop.global_position)
			if not _flying():
				goal.y = terrain.height_at(goal.x, goal.z)
			speed = 9.0
			if _flat(goal) < 0.5:
				player.pet_collect(_drop, self)
				_drop = null
	else:
		var m := _fight_target()
		if m:
			var to := m.global_position - global_position
			to.y = 0
			goal = _ground(m.global_position - to.normalized() * 1.1)
			speed = 9.0
			if _flat(m.global_position) < 1.8:
				goal = global_position
				acting = true
				_face(m.global_position, 1.0)
				if _bite_cd <= 0.0:
					_bite(m)
	var d := goal - global_position
	if d.length() > 40.0:
		global_position = goal          # left far behind (teleport, death): catch up
		d = Vector3.ZERO
	var flat := Vector2(d.x, d.z).length()
	var moving := flat > 0.35
	if moving:
		var step := minf(flat, speed * dt * clampf(flat / 1.5, 0.35, 1.0))
		var dir := Vector3(d.x, 0, d.z).normalized()
		global_position += dir * step
		_face(global_position + dir, minf(1.0, dt * 10.0))
		_still = 0.0
	else:
		_still += dt
		if not acting:
			rotation.y = lerp_angle(rotation.y, player.rotation.y, minf(1.0, dt * 2.0))
	# height: flying pets glide, walkers stay on the ground
	var gy := goal.y if _flying() else terrain.height_at(global_position.x, global_position.z)
	global_position.y = lerpf(global_position.y, gy, minf(1.0, dt * 6.0))
	if acting:
		model.play("act")
	elif moving:
		model.play("move", 1.0 if flat < 3.0 else 1.4)
		if def.model == "dog":
			model.model.position.y = absf(sin(_t * 11.0)) * 0.05     # trotting bob
	else:
		model.play("idle" if _still > 1.5 or def.model != "dog" else "stand")
		if def.model == "dog":
			model.model.position.y = 0.0


func _flat(p: Vector3) -> float:
	return Vector2(p.x - global_position.x, p.z - global_position.z).length()


func _face(p: Vector3, w: float) -> void:
	var d := p - global_position
	if Vector2(d.x, d.z).length() > 0.05:
		rotation.y = lerp_angle(rotation.y, atan2(d.x, d.z), w)


## Keep or choose the drop to collect: the nearest unclaimed one near the
## player that fits in the bag.
func _pickup_goal() -> void:
	if _drop and (not is_instance_valid(_drop) or not _drop.is_in_group("drops")):
		_drop = null
	if _drop:
		return
	var best: Drop = null
	var bd := PICK_RANGE
	for dr: Drop in get_tree().get_nodes_in_group("drops"):
		if dr.claimed:
			continue
		var dp := dr.global_position.distance_to(player.global_position)
		if dp < bd and player.pet_can_take(dr, self):
			bd = dp
			best = dr
	if best:
		best.claimed = true
		_drop = best


func release() -> void:
	if _drop and is_instance_valid(_drop):
		_drop.claimed = false
	_drop = null


## The monster the player is fighting (targeted and in combat), or null.
func _fight_target() -> Monster:
	var m: Monster = player.target
	if not m or not is_instance_valid(m) or m.is_dead() or player.is_dead():
		return null
	if not player.in_combat_with(m):
		return null
	if m.global_position.distance_to(player.global_position) > FIGHT_RANGE:
		return null
	return m


func _bite(m: Monster) -> void:
	_bite_cd = BITE_CD
	model.play("act", 1.4, 0.1)
	if m.remote:
		return            # online: the server's copy of this pet bites
	var r := Rules.roll_damage({"atk": int(player.stats.atk * BITE_MULT) + int(player.stats.level) * 2, "hit": player.stats.hit,
		"level": player.stats.level, "critChance": 0.05}, {"def": m.stats.def, "parry": m.stats.parry, "level": m.level}, 1.0)
	if r.miss:
		player.floating.emit(m.head_pos(), "Miss", Color(0.8, 0.8, 0.8))
		return
	player.floating.emit(m.head_pos(), "%d" % r.amount, Color(0.6, 0.95, 0.7))
	m.take_damage(r.amount, player)


func _exit_tree() -> void:
	release()
