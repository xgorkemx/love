class_name SkillCombat
## Skill combat: damage numbers, hit resolution, status effects and the
## execution of every skill type (strike, shot, bolt, wave, nova, blast,
## meteor, storm, chain, infuse, shield, buff).
##
## The tooltip and the real hit use the same functions: parts() gives the
## damage range of a skill for the caster's current stats, statuses() its
## status effects, describe() turns both into tooltip rows, and resolve()
## rolls a hit from exactly those parts.

const MAG_ARMOUR := 0.8          # monsters' magical defence = DEF × this
const CRIT_MULT := 1.75
const STATUS_RESIST_PER_LV := 0.04


# ------------------------------------------------------------------ numbers
static func mastery_factor(c: Dictionary, id: String) -> float:
	return 1.0 + 0.01 * SkillBook.mastery_level(c, SkillData.skill(id).m)


static func weapon_range(c: Dictionary, st: Dictionary) -> float:
	var r := float(Game.data.config.ATTACK_RANGE.get(c.get("archetype", ""), 2.3))
	if c.get("archetype", "") == "archer":
		r += float(st.get("range", 0.0))
	return r


static func skill_range(c: Dictionary, st: Dictionary, id: String, lv: int) -> float:
	var r = SkillData.value(id, "range", lv, 0.0)
	if r is String:
		return weapon_range(c, st)
	if SkillData.skill(id).m == "marksman":
		return float(r) + float(st.get("range", 0.0))
	return float(r)


static func radius_of(st: Dictionary, id: String, lv: int) -> float:
	var r := float(SkillData.value(id, "radius", lv, 0.0))
	if SkillData.skill(id).get("act", "") == "meteor":
		r += float(st.get("meteor_radius", 0.0))
	return r


static func delay_of(st: Dictionary, id: String, lv: int) -> float:
	return float(SkillData.value(id, "delay", lv, 0.0)) * (1.0 - float(st.get("meteor_delay", 0)) / 100.0)


static func cooldown_of(id: String, lv: int) -> float:
	return float(SkillData.value(id, "cd", lv, 0.0))


static func mp_of(id: String, lv: int) -> int:
	return int(SkillData.value(id, "mp", lv, 0))


static func _part(kind: String, el: String, pct: float, base: float) -> Dictionary:
	return {"kind": kind, "el": el, "pct": pct, "min": maxi(1, roundi(base * 0.9)), "max": maxi(1, roundi(base * 1.1))}


## The damage of ONE hit of skill `id` at level `lv` for stats `st`:
## [{kind: phys|mag|elem, el, pct, min, max}].
static func parts(st: Dictionary, c: Dictionary, id: String, lv: int) -> Array:
	var s := SkillData.skill(id)
	var out: Array = []
	var mf := mastery_factor(c, id)
	if s.get("act", "") == "meteor":
		mf *= 1.0 + float(st.get("meteor_dmg", 0)) / 100.0
	if SkillData.has_value(id, "phys"):
		var pct := float(SkillData.value(id, "phys", lv))
		out.append(_part("phys", "phys", pct, float(st.atk) * pct / 100.0 * (1.0 + float(st.get("phys_dmg", 0)) / 100.0) * mf))
	if SkillData.has_value(id, "mag"):
		var pct := float(SkillData.value(id, "mag", lv))
		out.append(_part("mag", "arcane", pct, float(st.matk) * pct / 100.0 * (1.0 + float(st.get("mag_dmg", 0)) / 100.0) * mf))
	if SkillData.has_value(id, "elem") and s.get("act", "") != "infuse":
		var el := String(s.el)
		var pct := float(SkillData.value(id, "elem", lv))
		out.append(_part("elem", el, pct, float(st.matk) * pct / 100.0 * (1.0 + (float(st.get("mag_dmg", 0)) + float(st.get(el + "_dmg", 0))) / 100.0) * mf))
	return out


## The extra damage the active weapon infusion adds to an attack ({} = none).
static func infusion_part(st: Dictionary, c: Dictionary, inf: Dictionary) -> Dictionary:
	if inf.is_empty():
		return {}
	var id: String = inf.skill
	var lv := int(inf.lv)
	var el := String(SkillData.skill(id).el)
	var pct := float(SkillData.value(id, "elem", lv))
	if el == "fire":
		pct += float(st.get("infuse_fire", 0))
	return _part("elem", el, pct, float(st.matk) * pct / 100.0 * (1.0 + (float(st.get("mag_dmg", 0)) + float(st.get(el + "_dmg", 0))) / 100.0) * mastery_factor(c, id))


## The colour of a self-cast skill's opening effects.
static func buff_colour(s: Dictionary) -> Color:
	var el := String(s.get("el", "phys"))
	if el != "phys":
		return SkillFx.col(el)
	return Color(SkillData.mastery(String(s.m)).color).lightened(0.25)


## Buffs, weapon infusions and shields open with a casting animation.
static func is_self_cast(s: Dictionary) -> bool:
	return s.get("kind", "") == "buff" or String(s.get("act", "")) in ["infuse", "shield"]


## Blazing Fury: fire damage added to a melee hit ({} = none / ranged).
static func melee_fire_part(st: Dictionary, c: Dictionary) -> Dictionary:
	var pct := float(st.get("melee_fire", 0))
	if pct <= 0.0 or c.get("archetype", "") == "archer":
		return {}
	return _part("elem", "fire", pct, float(st.matk) * pct / 100.0 * (1.0 + (float(st.get("mag_dmg", 0)) + float(st.get("fire_dmg", 0))) / 100.0))


static func _v(id: String, k: String, lv: int) -> float:
	return float(SkillData.value(id, k, lv, 0.0))


## Status effects skill `id` may cause: [{type, ch, dur, dps | pct}].
static func statuses(st: Dictionary, c: Dictionary, id: String, lv: int, infusion := false) -> Array:
	var out: Array = []
	if SkillData.has_value(id, "burn_ch"):
		var ch: float = _v(id, "burn_ch", lv)
		if infusion:
			ch += float(st.get("infuse_burn", 0))
		out.append({"type": "burn", "ch": ch, "dur": _v(id, "burn_dur", lv),
			"dps": float(st.matk) * _v(id, "burn_dps", lv) / 100.0 * (1.0 + (float(st.get("burn_dmg", 0)) + float(st.get("fire_dmg", 0))) / 100.0)})
	if SkillData.has_value(id, "bleed_ch"):
		out.append({"type": "bleed", "ch": _v(id, "bleed_ch", lv), "dur": _v(id, "bleed_dur", lv),
			"dps": float(st.atk) * _v(id, "bleed_dps", lv) / 100.0 * (1.0 + float(st.get("phys_dmg", 0)) / 100.0)})
	if SkillData.has_value(id, "slow_ch"):
		out.append({"type": "slow", "ch": _v(id, "slow_ch", lv), "dur": _v(id, "slow_dur", lv), "pct": minf(80.0, _v(id, "slow_pct", lv) + float(st.get("slow_bonus", 0)))})
	if SkillData.has_value(id, "freeze_ch"):
		out.append({"type": "freeze", "ch": _v(id, "freeze_ch", lv), "dur": _v(id, "freeze_dur", lv)})
	if SkillData.has_value(id, "stun_ch"):
		out.append({"type": "stun", "ch": minf(100.0, _v(id, "stun_ch", lv) + float(st.get("stun_bonus", 0))), "dur": _v(id, "stun_dur", lv)})
	return out


# ------------------------------------------------------------------ resolving a hit
static func mon_resist(m: Node3D, el: String) -> float:
	var r: Dictionary = SkillData.MONSTER_RESIST.get(String(m.def.get("model", "")), {})
	return float(r.get(el, 0.0))


## Chance (0..1) that monster `m` shrugs off a status from caster level `lv`.
static func status_resist(m: Node3D, lv: int) -> float:
	return clampf((int(m.level) - lv) * STATUS_RESIST_PER_LV, 0.0, 0.4)


## Roll one hit of `pts` (+ crit bonus %) on monster `m`, apply `sts`.
## Returns the damage dealt (0 on a miss).
static func resolve(p: Node3D, m: Node3D, pts: Array, crit_bonus: float, sts: Array) -> int:
	if not is_instance_valid(m) or m.is_dead():
		return 0
	if m.get("remote"):
		return 0          # online: the game server rolls the hit and sends the numbers
	var st: Dictionary = p.stats
	var lv_diff: int = int(st.level) - int(m.level)
	var physical := false
	for pt in pts:
		if pt.kind == "phys":
			physical = true
	if physical:
		var hit_chance := clampf(0.88 + (float(st.hit) - float(m.stats.parry)) * 0.004 + lv_diff * 0.01, 0.55, 0.99)
		if randf() > hit_chance:
			p.floating.emit(m.head_pos(), "Miss", Color(0.8, 0.8, 0.8))
			m.take_damage(0, p)
			return 0
	var crit := randf() < float(st.critChance) + crit_bonus / 100.0
	var total := 0.0
	var top_el := "phys"
	var top := 0.0
	for pt in pts:
		var raw := randf_range(float(pt.min), float(pt.max))
		var armour := float(m.stats.def) * (1.0 if pt.kind == "phys" else MAG_ARMOUR)
		var amt := Rules.mitigate(raw, armour, lv_diff) * (1.0 - mon_resist(m, pt.el))
		if crit:
			# STR raises the physical critical multiplier (CharacterStats)
			amt *= float(st.get("critDmg", CRIT_MULT)) if pt.kind == "phys" else float(st.get("magCritDmg", CRIT_MULT))
		total += amt
		if amt > top:
			top = amt
			top_el = pt.el
	var dmg := maxi(1, roundi(total))
	var colr := Color(1, 1, 1) if top_el == "phys" else SkillFx.col(top_el).lightened(0.3)
	p.floating.emit(m.head_pos(), ("%d!" if crit else "%d") % dmg, Color(1.0, 0.85, 0.3) if crit else colr)
	m.take_damage(dmg, p)
	if not m.is_dead():
		apply_statuses(p, m, sts)
	return dmg


static func apply_statuses(p: Node3D, m: Node3D, sts: Array) -> void:
	var res := status_resist(m, int(p.stats.level))
	for s in sts:
		if randf() * 100.0 >= float(s.ch) * (1.0 - res):
			continue
		var e: Dictionary = {"type": s.type, "dur": float(s.dur), "source": p}
		if s.has("dps"):
			var el := "fire" if s.type == "burn" else "phys"
			e.dps = maxf(1.0, float(s.dps) * (1.0 - mon_resist(m, el)))
		if s.has("pct"):
			e.pct = float(s.pct)
		if m.effects.add(e) and s.type in ["freeze", "stun"]:
			p.floating.emit(m.head_pos() + Vector3(0, 0.4, 0), "Frozen!" if s.type == "freeze" else "Stunned!", StatusEffects.INFO[s.type][2])


## A basic attack (weapon swing or arrow) with the active weapon infusion.
static func basic_attack(p: Node3D, m: Node3D) -> void:
	var st: Dictionary = p.stats
	var pts: Array = [_part("phys", "phys", 100.0, float(st.atk) * (1.0 + float(st.get("phys_dmg", 0)) / 100.0))]
	var sts: Array = []
	var inf: Dictionary = p.effects.find("infuse")
	if not inf.is_empty():
		pts.append(infusion_part(st, p.c, inf))
		sts = statuses(st, p.c, inf.skill, int(inf.lv), true)
	var mf := melee_fire_part(st, p.c)
	if not mf.is_empty():
		pts.append(mf)
	pts.append_array(Alchemy.weapon_parts(st))      # attribute stone on the weapon
	resolve(p, m, pts, 0.0, sts)


# ------------------------------------------------------------------ targets
static func monsters_near(tree: SceneTree, centre: Vector3, radius: float, limit: int, exclude := []) -> Array:
	var found: Array = []
	for m in tree.get_nodes_in_group("monsters"):
		if m.is_dead() or m in exclude:
			continue
		var d := Vector2(m.global_position.x - centre.x, m.global_position.z - centre.z).length()
		if d <= radius:
			found.append([d, m])
	found.sort_custom(func(a, b): return a[0] < b[0])
	var out: Array = []
	for f in found.slice(0, limit if limit > 0 else found.size()):
		out.append(f[1])
	return out


# ------------------------------------------------------------------ execution
## Carry out skill `id` (level `lv`) for player `p` on `target` (may be null
## for self skills). MP and cooldown are already paid by the caller.
static func execute(p: Node3D, id: String, lv: int, target: Node3D) -> void:
	var s := SkillData.skill(id)
	var st: Dictionary = p.stats
	var c: Dictionary = p.c
	var world: Node = p.get_parent()
	var tree := p.get_tree()
	var el := String(s.el)
	var pts := parts(st, c, id, lv)
	var sts := statuses(st, c, id, lv)
	var crit := float(SkillData.value(id, "crit", lv, 0))
	var weapon_skill: bool = SkillData.mastery(s.m).get("kind", "") == "weapon" or String(s.get("act", "")) == "strike"
	var inf: Dictionary = p.effects.find("infuse")
	if weapon_skill and not inf.is_empty() and String(s.get("act", "")) in ["strike", "shot"]:
		pts.append(infusion_part(st, c, inf))
		sts = sts + statuses(st, c, inf.skill, int(inf.lv), true)
	if String(s.get("act", "")) == "strike":
		var mfp := melee_fire_part(st, c)
		if not mfp.is_empty():
			pts.append(mfp)
	if weapon_skill and String(s.get("act", "")) in ["strike", "shot"]:
		pts.append_array(Alchemy.weapon_parts(st))      # attribute stone on the weapon
	match String(s.get("act", "")):
		"strike":
			var hits := int(SkillData.value(id, "hits", lv, 1))
			for i in hits:
				if not is_instance_valid(target) or target.is_dead():
					return
				var pos: Vector3 = target.head_pos() - Vector3(0, 0.6, 0)
				var yaw: float = p.rotation.y + (0.0 if i % 2 == 0 else PI)
				SkillFx.slash(world, pos, yaw, SkillFx.col("blood" if s.get("fx", "") == "slash" and sts.size() > 0 and i == hits - 1 else el), 1.4 if s.get("fx", "") != "heavy" else 2.2, randf_range(-0.5, 0.5))
				if s.get("fx", "") == "heavy":
					SkillFx.ring(world, target.global_position, SkillFx.col(el), 2.5, 0.4)
				resolve(p, target, pts, crit, sts if i == 0 else [])
				if i < hits - 1:
					await tree.create_timer(0.14 if hits > 3 else 0.22).timeout
		"shot":
			var n := int(SkillData.value(id, "arrows", lv, 1))
			var tg: Array = [target] + monsters_near(tree, target.global_position, 7.0, n - 1, [target])
			var look := SkillData.arrow_look(id)
			var kind := "arrow" if look == "arrow" else "arrow:" + look
			# a volley leaves together, fanned out sideways
			var side: Vector3 = p.global_transform.basis.x.normalized()
			var half := SkillData.volley_bend(id, n)
			for i in n:
				var t: Node3D = tg[i % tg.size()]
				var fan := 0.0 if n == 1 else (float(i) / float(n - 1) - 0.5) * 2.0
				_fly_and_hit(p, t, kind, float(SkillData.value(id, "speed", lv, 45.0)), pts, crit, sts, id, lv, side * fan * half)
				if n == 1:
					break
				await tree.create_timer(0.02).timeout
		"bolt":
			if s.get("fx", "") == "sky":
				await tree.create_timer(0.12).timeout
				if is_instance_valid(target) and not target.is_dead():
					SkillFx.sky_strike(world, target.global_position, SkillFx.col(el))
					resolve(p, target, pts, crit, sts)
			else:
				await SkillFx.projectile(world, p.head_pos() - Vector3(0, 0.4, 0), target, Vector3.ZERO, el, float(SkillData.value(id, "speed", lv, 20.0)))
				if is_instance_valid(target) and not target.is_dead():
					if el == "ice":
						SkillFx.shards(world, target.global_position, 1.0, 5)
					resolve(p, target, pts, crit, sts)
		"wave":
			var from: Vector3 = p.global_position + Vector3(0, 1.0, 0)
			var dir: Vector3 = (target.global_position - p.global_position) if is_instance_valid(target) else -p.global_transform.basis.z
			dir.y = 0
			dir = dir.normalized()
			var reach := skill_range(c, st, id, lv)
			var speed := float(SkillData.value(id, "speed", lv, 22.0))
			SkillFx.projectile(world, from, null, from + dir * reach, ("arrow:" + SkillData.arrow_look(id)) if s.get("fx", "") == "arrow" else el, speed)
			var line: Array = []
			for m in tree.get_nodes_in_group("monsters"):
				if m.is_dead():
					continue
				var rel: Vector3 = m.global_position - p.global_position
				rel.y = 0
				var along := rel.dot(dir)
				if along > 0.0 and along <= reach + 0.5 and (rel - dir * along).length() <= 1.4:
					line.append([along, m])
			line.sort_custom(func(a, b): return a[0] < b[0])
			var t0 := 0.0
			for e in line.slice(0, int(SkillData.value(id, "pierce", lv, 1))):
				await tree.create_timer(maxf(0.01, (float(e[0]) - t0) / speed)).timeout
				t0 = float(e[0])
				resolve(p, e[1], pts, crit, sts)
		"nova":
			var r := radius_of(st, id, lv)
			var hits := int(SkillData.value(id, "hits", lv, 1))
			for i in hits:
				var centre: Vector3 = p.global_position
				if s.get("fx", "") == "whirl":
					SkillFx.slash(world, centre + Vector3(0, 1.0, 0), p.rotation.y + i * 2.1, SkillFx.col(el), r * 0.9, 0.0)
					SkillFx.ring(world, centre, SkillFx.col(el), r, 0.3)
				else:
					SkillFx.nova(world, centre, el, r)
				for m in monsters_near(tree, centre, r, int(SkillData.value(id, "targets", lv, 8))):
					resolve(p, m, pts, crit, sts if i == 0 else [])
				if i < hits - 1:
					await tree.create_timer(0.25).timeout
		"blast":
			var centre: Vector3 = target.global_position
			var r := radius_of(st, id, lv)
			if el == "ice":
				SkillFx.zone(world, centre, SkillFx.col(el), r, 1.2)
				SkillFx.shards(world, centre, r, 12)
			else:
				SkillFx.nova(world, centre, el, r)
			for m in monsters_near(tree, centre, r, int(SkillData.value(id, "targets", lv, 8))):
				resolve(p, m, pts, crit, sts)
		"meteor":
			var centre: Vector3 = target.global_position
			var r := radius_of(st, id, lv)
			var delay := delay_of(st, id, lv)
			var fall := minf(0.6, delay)
			SkillFx.zone(world, centre, SkillFx.col("fire"), r, delay)
			if delay - fall > 0.0:
				await tree.create_timer(delay - fall).timeout
			await SkillFx.meteor_fall(world, centre, fall)
			SkillFx.meteor_impact(world, centre, r)
			for m in monsters_near(tree, centre, r, int(SkillData.value(id, "targets", lv, 8))):
				resolve(p, m, pts, crit, sts)
		"storm":
			var centre: Vector3 = target.global_position
			var r := radius_of(st, id, lv)
			SkillFx.zone(world, centre, SkillFx.col(el), r, float(SkillData.value(id, "waves", lv, 1)) * float(SkillData.value(id, "interval", lv, 0.5)) + 0.3)
			for w in int(SkillData.value(id, "waves", lv, 1)):
				var pool := monsters_near(tree, centre, r, 0)
				pool.shuffle()
				for m in pool.slice(0, int(SkillData.value(id, "targets", lv, 4))):
					var mp: Vector3 = m.global_position
					match el:
						"light": SkillFx.sky_strike(world, mp, SkillFx.col(el))
						"ice":
							SkillFx.shards(world, mp, 1.2, 4)
							SkillFx.burst(world, mp + Vector3(0, 0.5, 0), SkillFx.col(el), 1.0, 0.3)
						_:
							SkillFx.projectile(world, mp + Vector3(randf_range(-1, 1), 12, randf_range(-1, 1)), m, Vector3.ZERO, "arrow:" + SkillData.arrow_look(id), 40.0)
					resolve(p, m, pts, crit, sts)
				# empty spots of the area get strikes too, so the storm is visible
				var q := centre + Vector3(randf_range(-r, r) * 0.7, 0, randf_range(-r, r) * 0.7)
				q.y = p.terrain.height_at(q.x, q.z) if p.terrain else centre.y
				if el == "light":
					SkillFx.sky_strike(world, q, SkillFx.col(el))
				elif el == "ice":
					SkillFx.shards(world, q, 1.0, 3)
				await tree.create_timer(float(SkillData.value(id, "interval", lv, 0.5))).timeout
		"chain":
			await tree.create_timer(0.1).timeout
			_chain(p, target, id, lv, pts, crit, sts, int(SkillData.value(id, "chain", lv, 2)))
		"infuse":
			p.effects.add({"type": "infuse", "dur": float(SkillData.value(id, "dur", lv, 30.0)), "skill": id, "lv": lv, "el": el, "icon": id, "name": s.name})
			SkillFx.buff_release(p, SkillFx.col(el))
		"shield":
			var hp := roundi(float(st.maxHP) * float(SkillData.value(id, "absorb", lv)) / 100.0)
			p.effects.add({"type": "shield", "dur": float(SkillData.value(id, "dur", lv, 20.0)), "hp": hp, "max": hp, "skill": id, "icon": id, "name": s.name})
			SkillFx.shards(world, p.global_position, 1.3, 8)
			SkillFx.buff_release(p, SkillFx.col("ice"))
		_:
			if s.kind == "buff":
				var mods := {}
				for k in s.get("mods", []):
					mods[k] = SkillData.value(id, k, lv)
				p.effects.add({"type": "buff", "dur": float(SkillData.value(id, "dur", lv, 30.0)), "skill": id, "mods": mods, "icon": id, "name": s.name})
				SkillFx.buff_release(p, buff_colour(s))
	p.on_effects_changed()


static func _fly_and_hit(p: Node3D, t: Node3D, kind: String, speed: float, pts: Array, crit: float, sts: Array, id: String, lv: int, bend := Vector3.ZERO) -> void:
	var from: Vector3 = p.shot_origin() if p.has_method("shot_origin") else p.global_position + Vector3(0, 1.4, 0)
	await SkillFx.projectile(p.get_parent(), from, t, Vector3.ZERO, kind, speed, bend)
	if not is_instance_valid(t) or t.is_dead():
		return
	resolve(p, t, pts, crit, sts)
	if SkillData.has_value(id, "chain"):
		_chain(p, t, id, lv, pts, crit, sts, int(SkillData.value(id, "chain", lv, 1)), false)


## Lightning from `first` jumping to the nearest new enemy within the chain
## range, `jumps` times; each jump deals chain_fall % of the one before.
static func _chain(p: Node3D, first: Node3D, id: String, lv: int, pts: Array, crit: float, sts: Array, jumps: int, hit_first := true) -> void:
	var world: Node = p.get_parent()
	var hit: Array = [first]
	var cur: Node3D = first
	var col := SkillFx.col("light")
	if hit_first:
		SkillFx.bolt(world, p.head_pos() - Vector3(0, 0.3, 0), first.head_pos() - Vector3(0, 0.3, 0), col, 0.09)
		resolve(p, first, pts, crit, sts)
	var fall := float(SkillData.value(id, "chain_fall", lv, 80)) / 100.0
	var rng := float(SkillData.value(id, "chain_rng", lv, 6.0))
	var scale := 1.0
	for j in jumps:
		await p.get_tree().create_timer(0.12).timeout
		if not is_instance_valid(cur):
			return
		var nxt := monsters_near(p.get_tree(), cur.global_position, rng, 1, hit)
		if nxt.is_empty():
			return
		var n: Node3D = nxt[0]
		scale *= fall
		var scaled: Array = []
		for pt in pts:
			var q: Dictionary = pt.duplicate()
			q.min = maxi(1, roundi(pt.min * scale))
			q.max = maxi(1, roundi(pt.max * scale))
			scaled.append(q)
		SkillFx.bolt(world, cur.head_pos() - Vector3(0, 0.3, 0), n.head_pos() - Vector3(0, 0.3, 0), col, 0.08)
		resolve(p, n, scaled, crit, sts)
		hit.append(n)
		cur = n


# ------------------------------------------------------------------ tooltip rows
## Rows describing skill `id` at level `lv` for stats `st`:
## [{key, label, text, num, high}] (num compares levels; high = higher is better).
static func describe(st: Dictionary, c: Dictionary, id: String, lv: int) -> Array:
	var s := SkillData.skill(id)
	var rows: Array = []
	var add := func(key: String, label: String, text: String, num: float, high: bool) -> void:
		rows.append({"key": key, "label": label, "text": text, "num": num, "high": high})
	if s.kind == "passive":
		for k in s.get("mods", []):
			var mi: Array = SkillData.MOD_INFO[k]
			var val = SkillData.value(id, k, lv)
			add.call(k, mi[0], mi[1] % val, float(val), true)
		return rows
	for k in ["mp", "cast", "cd", "dur"]:
		if SkillData.has_value(id, k) and float(SkillData.value(id, k, lv)) > 0.0:
			var info: Array = SkillData.STAT_INFO[k]
			var txt: String = info[1] % SkillData.value(id, k, lv)
			if k == "dur" and float(SkillData.value(id, k, lv)) >= 120.0:
				txt = "%d min" % roundi(float(SkillData.value(id, k, lv)) / 60.0)
			add.call(k, info[0], txt, float(SkillData.value(id, k, lv)), info[2])
	var buff: bool = s.kind == "buff"
	if SkillData.has_value(id, "range") and not buff:
		var r := skill_range(c, st, id, lv)
		add.call("range", "Range", "%.1f m%s" % [r, " (weapon)" if SkillData.value(id, "range", lv) is String else ""], r, true)
	if SkillData.has_value(id, "radius"):
		var r := radius_of(st, id, lv)
		add.call("radius", "Area radius", "%.1f m" % r, r, true)
	for k in ["targets", "hits", "arrows", "speed", "pierce", "waves", "interval"]:
		if SkillData.has_value(id, k) and not buff:
			var info: Array = SkillData.STAT_INFO[k]
			add.call(k, info[0], info[1] % SkillData.value(id, k, lv), float(SkillData.value(id, k, lv)), info[2])
	if String(s.get("act", "")) == "meteor":
		var d := delay_of(st, id, lv)
		add.call("delay", "Impact delay", "%.2f s" % d, d, false)
	for pt in parts(st, c, id, lv):
		var label: String = {"phys": "Phys. damage", "mag": "Mag. damage"}.get(pt.kind, "%s damage" % SkillData.ELEMENT_NAMES[pt.el])
		add.call("dmg_" + pt.kind, label + (" / hit" if SkillData.has_value(id, "hits") and int(SkillData.value(id, "hits", lv)) > 1 else ""),
			"%d ~ %d  (%d%%)" % [pt.min, pt.max, pt.pct], (pt.min + pt.max) / 2.0, true)
	if String(s.get("act", "")) == "meteor" and float(st.get("meteor_dmg", 0)) > 0.0:
		add.call("meteor_bonus", "Enhanced Meteor damage", "+%d%%" % int(st.meteor_dmg), float(st.meteor_dmg), true)
	if String(s.get("act", "")) == "infuse":
		var ip := infusion_part(st, c, {"skill": id, "lv": lv})
		add.call("infuse", "%s damage per attack" % SkillData.ELEMENT_NAMES[s.el], "%d ~ %d  (%d%%)" % [ip.min, ip.max, ip.pct], (ip.min + ip.max) / 2.0, true)
	if SkillData.has_value(id, "crit") and not buff:
		add.call("crit", "Critical chance", "+%d%%" % int(SkillData.value(id, "crit", lv)), float(SkillData.value(id, "crit", lv)), true)
	if SkillData.has_value(id, "chain"):
		add.call("chain", "Chain targets", "%d" % int(SkillData.value(id, "chain", lv)), float(SkillData.value(id, "chain", lv)), true)
		add.call("chain_rng", "Chain range", "%.1f m" % float(SkillData.value(id, "chain_rng", lv)), float(SkillData.value(id, "chain_rng", lv)), true)
		add.call("chain_fall", "Damage per jump", "%d%% of the last" % int(SkillData.value(id, "chain_fall", lv)), float(SkillData.value(id, "chain_fall", lv)), true)
	for e in statuses(st, c, id, lv, String(s.get("act", "")) == "infuse"):
		match e.type:
			"burn":
				add.call("burn_ch", "Burning chance", "%d%%" % roundi(e.ch), e.ch, true)
				add.call("burn_dur", "Burning duration", "%.1f s" % e.dur, e.dur, true)
				add.call("burn_dps", "Burn damage per second", "%d" % roundi(e.dps), e.dps, true)
				add.call("fire_bonus", "Fire damage bonus", "+%d%%" % int(st.get("fire_dmg", 0)), float(st.get("fire_dmg", 0)), true)
			"bleed":
				add.call("bleed_ch", "Bleeding chance", "%d%%" % roundi(e.ch), e.ch, true)
				add.call("bleed_dur", "Bleeding duration", "%.1f s" % e.dur, e.dur, true)
				add.call("bleed_dps", "Bleed damage per second", "%d (stacks ×3)" % roundi(e.dps), e.dps, true)
			"slow":
				add.call("slow_ch", "Slow chance", "%d%%" % roundi(e.ch), e.ch, true)
				add.call("slow_pct", "Slow", "%d%% movement" % roundi(e.pct), e.pct, true)
				add.call("slow_dur", "Slow duration", "%.1f s" % e.dur, e.dur, true)
			"freeze":
				add.call("freeze_ch", "Freeze chance", "%d%%" % roundi(e.ch), e.ch, true)
				add.call("freeze_dur", "Freeze duration", "%.1f s" % e.dur, e.dur, true)
			"stun":
				add.call("stun_ch", "Stun chance", "%d%%" % roundi(e.ch), e.ch, true)
				add.call("stun_dur", "Stun duration", "%.1f s" % e.dur, e.dur, true)
	if SkillData.has_value(id, "absorb"):
		var a := roundi(float(st.maxHP) * float(SkillData.value(id, "absorb", lv)) / 100.0)
		add.call("absorb", "Ice shield absorption", "%d HP  (%d%% of max HP)" % [a, int(SkillData.value(id, "absorb", lv))], float(a), true)
	if s.kind == "buff":
		for k in s.get("mods", []):
			var mi: Array = SkillData.MOD_INFO[k]
			var val = SkillData.value(id, k, lv)
			add.call(k, mi[0] + " bonus" if k in ["speed", "aspd"] else mi[0], mi[1] % val, float(val), true)
	return rows
