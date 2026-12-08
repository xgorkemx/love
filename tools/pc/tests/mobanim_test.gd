extends SceneTree
## Monster attack animations: every creature model has three attack
## variants, the game picks among them, and the damage lands with the strike.
##   godot --headless --path pc -s ../tools/pc/tests/mobanim_test.gd
var fails := 0
var passes := 0


func _initialize() -> void:
	_go.call_deferred()


func check(what: String, ok: bool, info := "") -> void:
	if ok:
		passes += 1
	else:
		fails += 1
	printerr("%s  %s %s" % ["PASS" if ok else "FAIL", what, info])


func _go() -> void:
	var G = root.get_node("Game")
	var CM = load("res://scripts/world/creature_model.gd")
	for fam in CM.ANIMALS:
		var n: Node3D = load("res://assets/creatures/%s.glb" % fam).instantiate()
		root.add_child(n)
		var ap: AnimationPlayer = n.find_child("AnimationPlayer", true, false)
		var ok := true
		var info := ""
		for a in CM.ATTACKS:
			if not ap.has_animation(a):
				ok = false
				info += " missing " + a
				continue
			var anim := ap.get_animation(a)
			var ht: float = CM.HIT_TIME[fam]
			# the blow lands inside the animation, after a wind-up
			if ht < 0.25 or ht > anim.length - 0.3:
				ok = false
				info += " %s len %.2f hit %.2f" % [a, anim.length, ht]
			# the creature moves a lot between the start and the blow
			var moved := 0.0
			for ti in anim.get_track_count():
				if anim.track_get_type(ti) == Animation.TYPE_ROTATION_3D:
					var q0: Quaternion = anim.rotation_track_interpolate(ti, 0.0)
					var q1: Quaternion = anim.rotation_track_interpolate(ti, ht)
					moved = maxf(moved, q0.angle_to(q1))
			if moved < 0.3:
				ok = false
				info += " %s barely moves (%.2f rad)" % [a, moved]
		check("%s: three attacks that strike at %.2f s" % [fam, CM.HIT_TIME[fam]], ok, info)
		n.queue_free()
	# the model picks among the variants; the monster times its damage to it
	var m = CM.new()
	root.add_child(m)
	m.setup("shadowWolf", G.data.monsters.shadowWolf)
	var seen := {}
	for i in 60:
		seen[m._map(&"Attack")] = true
	check("a wolf plays all three attacks", seen.size() == 3, str(seen.keys()))
	check("hit time per species (golem slower than wolf)", CM.hit_time("colossus", G.data.monsters.colossus) > CM.hit_time("shadowWolf", G.data.monsters.shadowWolf))
	var src := FileAccess.get_file_as_string("res://scripts/world/monster.gd")
	check("Monster applies the damage at the model's hit time", src.contains("CreatureModel.hit_time(key, def)"))
	printerr("RESULT %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)
