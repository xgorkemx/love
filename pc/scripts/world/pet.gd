class_name Pet
extends Node3D
## A summoned Item Mall pet (ItemMall.PETS) following the player.
##  - pickup pets (bee, hummingbird, penguin) go to the nearest drop within
##    its search range of the player that the pick filter wants, put it in their own
##    storage (PetStore) and come back;
##  - attack pets (dog) run to the monster the player is fighting and bite it
##    (damage: a share of the player's attack), aggro stays on the player.
## Each pet has its own abilities (ItemMall.PETS, ItemMall.pet_stat): a
## pickup pet's search range, speed and preference (gold or items first); an
## attack pet's share of the player's attack, bite cooldown, critical chance,
## a status effect its bites can cause (bleed, slow, stun) and a finisher bonus.
## Flying pets hover at FLY height, the others walk on the terrain.
## Attack pets grow (PetGrowth): from level 1 up to their owner's level, they
## get bigger and fight better; the level is read from the owner's character.
##
## Runs locally — this is the single-player preview; a server would own pets.

const FIGHT_RANGE := 22.0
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
var _act_left := 0.0           # the attack clip still playing after a bite
var level := 1                 # attack pets: PetGrowth level (1 for pickup pets)
var _size := 1.0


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
	add_child(_label)
	add_to_group("pets")
	level = PetGrowth.level(player.c, id) if PetGrowth.grows(id) else 1
	_apply_level(false)
	player.changed.connect(_on_owner_changed)
	global_position = _home()
	rotation.y = player.rotation.y


## The game's last level: an attack pet is fully grown there.
static func cap() -> int:
	return Game.level_cap()


## The owner's character changed (EXP from a kill, or the server's sync): grow
## when the pet's level went up.
func _on_owner_changed() -> void:
	if not PetGrowth.grows(id) or not is_instance_valid(player):
		return
	var lv := PetGrowth.level(player.c, id)
	if lv != level:
		var up := lv > level
		level = lv
		_apply_level(up)


## Size and name tag for the current level; `celebrate`: it just levelled up.
func _apply_level(celebrate: bool) -> void:
	var grows := PetGrowth.grows(id)
	_size = PetGrowth.size(level, cap()) if grows else 1.0
	_label.text = "%s  Lv %d" % [def.name, level] if grows else String(def.name)
	_label.position.y = float(model.def.h) * _size + 0.25
	# (the server's copy of a pet only keeps its size: the client celebrates)
	if not celebrate or not is_inside_tree() or player.net_id != 0:
		model.scale = Vector3.ONE * _size
		return
	var tw := create_tween()
	tw.tween_property(model, "scale", Vector3.ONE * _size * 1.25, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(model, "scale", Vector3.ONE * _size, 0.35).set_trans(Tween.TRANS_SINE)
	player.floating.emit(global_position + Vector3(0, float(model.def.h) * _size + 0.6, 0),
		"Pet Lv %d!" % level, Color(0.6, 0.95, 0.7))
	SkillFx.burst(get_parent(), global_position + Vector3(0, 0.4, 0), Color(0.55, 0.95, 0.6), 1.2)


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
	_act_left -= dt
	var goal := _home()
	var speed := 8.0
	var acting := false
	if def.kind == "pickup":
		_pickup_goal()
		if _drop:
			goal = _ground(_drop.global_position)
			if not _flying():
				goal.y = terrain.height_at(goal.x, goal.z)
			speed = float(ItemMall.pet_stat(def, "speed"))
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
	if acting and model.def.has("acts"):
		if _act_left <= 0.0:
			model.play("idle")             # between bites: on guard
	elif acting:
		model.play("act")
	elif moving:
		if model.def.has("walk") and flat < 2.0:
			model.play("walk", 1.2)
		else:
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
	var bd := INF
	for dr: Drop in get_tree().get_nodes_in_group("drops"):
		if dr.claimed:
			continue
		var sc := pick_score(def, dr.global_position.distance_to(player.global_position), dr.key == "")
		if sc < bd and player.pet_can_take(dr, self):
			bd = sc
			best = dr
	if best:
		best.claimed = true
		_drop = best


## How much pickup pet `pd` wants a drop `dist` metres from its owner (lower
## is first; INF: out of its range). A preferred kind of drop (gold or items)
## counts as much nearer, so it is taken first.
static func pick_score(pd: Dictionary, dist: float, gold: bool) -> float:
	if dist >= float(ItemMall.pet_stat(pd, "range")):
		return INF
	var prefer := String(ItemMall.pet_stat(pd, "prefer"))
	if (prefer == "gold" and gold) or (prefer == "items" and not gold):
		return dist - 1000.0
	return dist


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
	_bite_cd = bite_cooldown(def, level, cap())
	var acts: Array = model.def.get("acts", [])
	if acts.is_empty():
		model.play("act", 1.4, 0.1)
	else:                               # one of three attacks, from its start
		_act_left = model.restart(String(acts.pick_random()), 1.2)
	if m.remote:
		return            # online: the server's copy of this pet bites
	var r := bite_damage(def, player.stats, m, level, cap())
	if r.miss:
		player.floating.emit(m.head_pos(), "Miss", Color(0.8, 0.8, 0.8))
		return
	player.floating.emit(m.head_pos(), ("%d!" if r.crit else "%d") % r.amount, Color(0.6, 0.95, 0.7))
	m.take_damage(r.amount, player)
	if m.is_dead():
		return
	var st: Dictionary = def.get("status", {})
	if not st.is_empty():
		var e := {"type": st.type, "ch": PetGrowth.effect_chance(float(st.ch), level, cap()), "dur": st.dur}
		if st.has("dps_mult"):
			e.dps = maxf(1.0, float(player.stats.atk) * float(st.dps_mult))
		if st.has("pct"):
			e.pct = st.pct
		SkillCombat.apply_statuses(player, m, [e])


## One bite of attack pet `pd` (an ItemMall.PETS entry) at level `lv` (game
## level cap `lv_cap`) owned by a player with stats `ps` on monster `m`:
## Rules.roll_damage result {amount, miss, crit}. A higher level bites harder
## (PetGrowth.power, +3 per level) and lands more critical bites.
static func bite_damage(pd: Dictionary, ps: Dictionary, m: Node3D, lv := 1, lv_cap := 60) -> Dictionary:
	var mult := float(ItemMall.pet_stat(pd, "mult")) * PetGrowth.power(lv, lv_cap)
	var hp_max := maxf(1.0, float(m.stats.get("maxHp", m.stats.get("hp", 1))))
	if float(m.hp) / hp_max < 0.5:
		mult *= 1.0 + float(ItemMall.pet_stat(pd, "finisher"))
	return Rules.roll_damage({"atk": int(ps.atk * mult) + lv * 3, "hit": ps.hit,
		"level": lv, "critChance": PetGrowth.crit(float(ItemMall.pet_stat(pd, "crit")), lv, lv_cap)},
		{"def": m.stats.def, "parry": m.stats.parry, "level": m.level}, 1.0)


## Seconds between bites of attack pet `pd` at level `lv`.
static func bite_cooldown(pd: Dictionary, lv: int, lv_cap: int) -> float:
	return PetGrowth.cooldown(float(ItemMall.pet_stat(pd, "cd")), lv, lv_cap)


func _exit_tree() -> void:
	release()
