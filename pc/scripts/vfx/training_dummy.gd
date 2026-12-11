class_name TrainingDummy
extends Monster
## The target of the skill preview scenes: a real monster (same hit rules,
## resistances and status effects) that stands still, never dies and counts
## what lands on it.

signal struck(amount: int)

var hits := 0                 # blows that did damage
var misses := 0
var dealt := 0                # total damage
var statuses := {}            # status type -> true, every status it ever had


func take_damage(amount: int, attacker: Node3D) -> void:
	if amount > 0:
		hits += 1
		dealt += amount
		if attacker is Player:
			Sound.play("hit", randf_range(0.9, 1.1), -4.0)
		if randf() < 0.35 and not effects.disabled() and is_instance_valid(model):
			model.play_once(&"Hit")
	else:
		misses += 1
	struck.emit(amount)


## No senses and no legs: only the status effects run (damage over time, the
## marks of burn, frost, stun, and the frozen pose).
func _physics_process(dt: float) -> void:
	for d in effects.tick(dt):
		var src = d.source
		if is_instance_valid(src):
			src.floating.emit(head_pos(), "%d" % d.amount, StatusEffects.INFO[d.type][2])
		take_damage(int(d.amount), src if is_instance_valid(src) else null)
	for e in effects.list:
		statuses[String(e.type)] = true
	if effects.changed:
		effects.changed = false
		SkillFx.sync_status(self, effects, nameplate.position.y - 0.3)
	var frozen := effects.has("freeze")
	if frozen != _frozen_anim and model and model.anim:
		_frozen_anim = frozen
		model.anim.speed_scale = 0.0 if frozen else 1.0


func _process(_dt: float) -> void:
	pass                       # never sleeps, never hidden by distance
