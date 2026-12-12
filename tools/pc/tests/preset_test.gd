extends SceneTree
## The preset characters (8 men, 8 women) on the Godot avatar: each shows its
## face (blend shape FaceN on the head pieces), its face and eye textures, its
## sculpted hairstyle with its facial hair, and its fit build (bone scales);
## the hair's gold, jade and ribbon keep their colours; a helmet hides the hair
## but not a beard; the straw hat hides only the styles that come through it;
## the cloth topknot and the hair ornament are not put over sculpted styles;
## old characters (preset -1, kit hair 0-3) look as before; the server keeps
## the new hair indices.
##   godot --headless --path pc -s ../tools/pc/tests/preset_test.gd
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


func _avatar(app: Dictionary):
	var av = load("res://scripts/character/avatar.gd").new()
	root.add_child(av)
	av.setup(app)
	return av


func _mesh(av, n: String) -> MeshInstance3D:
	return av.skeleton.find_child(n, true, false) as MeshInstance3D


## The names of the shown Hair_ parts.
func _hairs(av) -> Array:
	var out := []
	for mi: MeshInstance3D in av.skeleton.find_children("Hair_*", "MeshInstance3D", true, false):
		if mi.visible:
			out.append(String(mi.name))
	out.sort()
	return out


## The face blend shapes at full on a mesh.
func _faces(mi: MeshInstance3D) -> Array:
	var out := []
	for i in mi.mesh.get_blend_shape_count():
		if mi.get_blend_shape_value(i) > 0.5:
			out.append(String(mi.mesh.get_blend_shape_name(i)))
	return out


func _albedo_file(mi: MeshInstance3D, s := 0) -> String:
	var m: Material = mi.get_surface_override_material(s)
	if m == null:
		m = mi.mesh.surface_get_material(s)
	var t: Texture2D = (m as BaseMaterial3D).albedo_texture if m is BaseMaterial3D else null
	return t.resource_path.get_file() if t else ""


func _go() -> void:
	var A = load("res://scripts/character/avatar.gd")
	for g in ["male", "female"]:
		var ps: Array = A.presets_for(g)
		check("%s: eight presets" % g, ps.size() == 8, str(ps.size()))
		for i in ps.size():
			var p: Dictionary = ps[i]
			var app := {"archetype": "eastern", "gender": g, "hair": 0, "hairColor": 0, "skin": 0, "outfit": 1, "hat": false}
			A.take_preset(app, i)
			var av = _avatar(app)
			var want := [String(p.hair)]
			if String(p.get("facialHair", "")) != "":
				want.append(String(p.facialHair))
			want.sort()
			check("%s %d %s: hair %s" % [g, i + 1, p.name, " ".join(want)], _hairs(av) == want, str(_hairs(av)))
			check("%s %d: the hair index names its style" % [g, i + 1], A.HAIRS[g][int(app.hair)] == String(p.hair))
			var head := _mesh(av, "Body_Head")
			check("%s %d: the head shows %s alone" % [g, i + 1, p.face], _faces(head) == [String(p.face)], str(_faces(head)))
			var hair := _mesh(av, String(p.hair))
			check("%s %d: the hair follows the face" % [g, i + 1], _faces(hair) == [String(p.face)], str(_faces(hair)))
			check("%s %d: face texture %s" % [g, i + 1, p.faceTex], _albedo_file(head) == String(p.faceTex), _albedo_file(head))
			check("%s %d: eye texture %s" % [g, i + 1, p.eyeTex], _albedo_file(_mesh(av, "Eyes")) == String(p.eyeTex), _albedo_file(_mesh(av, "Eyes")))
			# the build: every scaled bone at its own factor over its parent's
			var sk: Skeleton3D = av.skeleton
			var scales: Dictionary = A.build_scales(p.build, sk)
			var hb := sk.find_bone("Head")
			var nb := sk.find_bone("neck_01")
			var want_head := float(p.build.head) / float(p.build.neck)
			check("%s %d: build on the bones" % [g, i + 1], av.pose._build == scales and (absf(want_head - 1.0) < 1e-4 or absf(float(scales.get(hb, 1.0)) - want_head) < 1e-4) and nb >= 0)
			# the ornaments keep their own colours; the hair itself is tinted
			var orn_ok := true
			var tinted := false
			for s in hair.mesh.get_surface_count():
				var base: Material = hair.mesh.surface_get_material(s)
				var mname := String(base.resource_name)
				var over: Material = hair.get_surface_override_material(s)
				if mname.begins_with("M_Orn_"):
					orn_ok = orn_ok and (over == null or (over as BaseMaterial3D).albedo_color == (base as BaseMaterial3D).albedo_color)
				elif mname.begins_with("M_HairSculpt"):
					tinted = over != null and (over as BaseMaterial3D).albedo_color != (base as BaseMaterial3D).albedo_color
			check("%s %d: ornaments untinted, hair tinted" % [g, i + 1], orn_ok and tinted)
			av.queue_free()
	# the man's and the woman's strand textures are files of their own
	var mh = _avatar({"archetype": "eastern", "gender": "male", "hair": 4, "hairColor": 0, "skin": 0, "outfit": 0, "preset": 0})
	var fh = _avatar({"archetype": "eastern", "gender": "female", "hair": 4, "hairColor": 0, "skin": 0, "outfit": 0, "preset": 1})
	var mt := ""
	var ft := ""
	for s in _mesh(mh, "Hair_Topknot").mesh.get_surface_count():
		if String(_mesh(mh, "Hair_Topknot").mesh.surface_get_material(s).resource_name).begins_with("M_HairSculpt"):
			mt = _albedo_file(_mesh(mh, "Hair_Topknot"), s)
	for s in _mesh(fh, "Hair_Chignon").mesh.get_surface_count():
		if String(_mesh(fh, "Hair_Chignon").mesh.surface_get_material(s).resource_name).begins_with("M_HairSculpt"):
			ft = _albedo_file(_mesh(fh, "Hair_Chignon"), s)
	check("strand textures: T_HairSculptM (man), T_HairSculpt (woman)", mt == "T_HairSculptM.png" and ft == "T_HairSculpt.png", mt + " " + ft)
	mh.queue_free()
	fh.queue_free()
	# the Elder Sword Master (slicked knot + moustache and goatee) under a helmet: hair hidden, the beard stays
	var elder := {"archetype": "eastern", "gender": "male", "hair": 0, "hairColor": 0, "skin": 0, "outfit": 0, "hat": false}
	A.take_preset(elder, 2)
	elder.equip = {"head": "shop_armor_head_1"}
	var av = _avatar(elder)
	check("under a helmet only the facial hair shows", load("res://scripts/character/armor_visual.gd").worn(elder.equip).has("head") and _hairs(av) == ["Hair_MoustacheGoatee"], str(_hairs(av)))
	av.queue_free()
	# the straw hat: the high ponytail and the chignon come through it and are hidden; the topknot sits inside
	for t in [["female", 5, false], ["female", 1, false], ["male", 0, true], ["female", 3, true]]:
		var app := {"archetype": "eastern", "gender": t[0], "hair": 0, "hairColor": 0, "skin": 0, "outfit": 0, "hat": true}
		A.take_preset(app, t[1])
		av = _avatar(app)
		var hn: String = A.HAIRS[t[0]][int(app.hair)]
		check("straw hat over %s: %s" % [hn, "shown" if t[2] else "hidden"], _mesh(av, "East_StrawHat").visible and _mesh(av, hn).visible == t[2])
		av.queue_free()
	# the Blade Disciple look's cloth topknot and the Court Lady's hair ornament: not over a sculpted style
	var bd := {"archetype": "eastern", "gender": "male", "hair": 0, "hairColor": 0, "skin": 0, "outfit": 1}
	av = _avatar(bd)
	check("cloth topknot over the kit's parted hair", _mesh(av, "L_Topknot").visible)
	av.queue_free()
	A.take_preset(bd, 0)
	av = _avatar(bd)
	check("no cloth topknot over the sculpted topknot", not _mesh(av, "L_Topknot").visible and _mesh(av, "Hair_Topknot").visible)
	av.queue_free()
	var cl := {"archetype": "eastern", "gender": "female", "hair": 1, "hairColor": 0, "skin": 0, "outfit": 2}
	av = _avatar(cl)
	check("hair ornament over the kit's buns", _mesh(av, "L_Ornament").visible)
	av.queue_free()
	A.take_preset(cl, 0)
	av = _avatar(cl)
	check("no hair ornament over the sculpted half-up", not _mesh(av, "L_Ornament").visible)
	av.queue_free()
	# characters made before the presets: plain head, kit hair, no build
	for t in [["male", 3, "Hair_Beard"], ["male", 1, "Hair_Buzzed"], ["female", 1, "Hair_Buns"]]:
		av = _avatar({"archetype": "eastern", "gender": t[0], "hair": t[1], "hairColor": 2, "skin": 1, "outfit": 0, "hat": false})
		check("old %s hair %d: %s, plain face, plain body" % [t[0], t[1], t[2]], _hairs(av) == [t[2]] and _faces(_mesh(av, "Body_Head")).is_empty() and av.pose._build.is_empty()
			and _albedo_file(_mesh(av, "Body_Head")).begins_with("T_Superhero"), str(_hairs(av)) + " " + _albedo_file(_mesh(av, "Body_Head")))
		av.queue_free()
	# the server keeps the new hair indices and the preset (a data folder of its own, removed after)
	var db = load("res://scripts/net/account_db.gd").new()
	var data_dir := "user://preset_test_%d/" % Time.get_ticks_usec()
	db.open(data_dir)
	db.accounts["presettest"] = {"user": "presettest", "characters": []}
	var made: Dictionary = db.create_character("presettest", {"archetype": "eastern", "gender": "female", "hair": 10, "hairColor": 1, "skin": 2, "outfit": 0, "preset": 2}, "Presettest")
	check("the server keeps hair 10 and preset 2", made.get("ok", false) and int(made.char.hair) == 10 and int(made.char.preset) == 2, str(made.get("msg", "")))
	var made2: Dictionary = db.create_character("presettest", {"archetype": "eastern", "gender": "male", "hair": 99, "preset": 12}, "Presettwo")
	check("the server clamps hair and preset", made2.get("ok", false) and int(made2.char.hair) == 15 and int(made2.char.preset) == 7)
	for f in DirAccess.get_files_at(data_dir + "accounts"):
		DirAccess.remove_absolute(ProjectSettings.globalize_path(data_dir + "accounts/" + f))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(data_dir + "accounts"))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(data_dir))
	printerr("RESULT pass=%d fail=%d" % [passes, fails])
	quit(1 if fails > 0 else 0)
