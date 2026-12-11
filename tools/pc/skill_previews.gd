extends SceneTree
## The skill preview scenes (pc/scenes/skill_preview/<skill_id>.tscn).
##
##   write the scenes (one per skill in SkillData; stale ones are reported):
##     godot --headless --path pc -s ../tools/pc/skill_previews.gd -- --gen
##
##   run every scene, check that its skill really works on the dummies, and
##   render a contact sheet (needs a window):
##     SHOTS=/some/dir godot --path pc --resolution 960x540 -s ../tools/pc/skill_previews.gd
##     (add  -- id1 id2 …  to run only some)
##
## A skill passes when it could be cast and it landed: an attack did damage
## to a dummy, a buff / infusion / shield took hold on the caster, a passive's
## plain attack hit. Writes skill_previews.png (all frames) and one PNG per
## skill into $SHOTS; exits with the number of failures.

const DIR := "res://scenes/skill_preview/"
const SCRIPT := "res://scripts/vfx/skill_preview.gd"
const TILE := Vector2i(480, 270)
const COLS := 8


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if "--gen" in args:
		_gen()
		quit(0)
		return
	_run.call_deferred(Array(args))


func _ids() -> Array:
	var out: Array = []
	for m in SkillData.MASTERY_ORDER:
		var of_m: Array = SkillData.skills_of(m).map(func(e): return String(e) if e is String else String(e.get("id", "")))
		out.append_array(of_m)
	for id in SkillData.SKILLS:
		if not id in out:
			out.append(id)
	return out


func _gen() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR))
	var wrote := 0
	for id in SkillData.SKILLS:
		var n := Node3D.new()
		n.name = String(id)
		n.set_script(load(SCRIPT))
		n.set("skill_id", String(id))
		var ps := PackedScene.new()
		ps.pack(n)
		var err := ResourceSaver.save(ps, DIR + String(id) + ".tscn")
		n.free()
		if err != OK:
			print("FAIL could not write ", id, " (", err, ")")
		else:
			wrote += 1
	var stale: Array = []
	for f in DirAccess.get_files_at(DIR):
		if f.ends_with(".tscn") and not SkillData.exists(f.get_basename()):
			stale.append(f)
	print("wrote %d preview scenes to %s" % [wrote, DIR])
	if not stale.is_empty():
		print("stale scenes (no such skill any more): ", stale)


func _run(only: Array) -> void:
	Gfx._level = 2
	var out := OS.get_environment("SHOTS")
	if out != "":
		DirAccess.make_dir_recursive_absolute(out)
	var ids := _ids().filter(func(id): return only.is_empty() or id in only)
	var shots: Array = []
	var fails := 0
	for id in ids:
		var path := DIR + String(id) + ".tscn"
		if not ResourceLoader.exists(path):
			print("FAIL ", id, ": no preview scene (run with -- --gen)")
			fails += 1
			continue
		var s: SkillPreview = load(path).instantiate()
		s.auto = false
		root.add_child(s)
		var t0 := Time.get_ticks_msec()
		while not s.ready_to_cast and Time.get_ticks_msec() - t0 < 8000:
			await process_frame
		var why := s.cast() if s.ready_to_cast else "the stage did not start"
		if why == "":
			t0 = Time.get_ticks_msec()
			while not s.report.get("landed", false) and Time.get_ticks_msec() - t0 < 9000:
				await process_frame
			await create_timer(0.14).timeout
		var r: Dictionary = s.finish_report() if s.ready_to_cast else {}
		var ok: bool = why == "" and bool(r.get("landed", false))
		if not ok:
			fails += 1
		print("%s %-24s %-8s hits %d on %d, damage %d, statuses %s, buffs %s, emitters %d%s" % ["PASS" if ok else "FAIL", id, r.get("mode", "?"),
			int(r.get("hits", 0)), int(r.get("targets", 0)), int(r.get("dealt", 0)), r.get("statuses", []), r.get("buffs", []), int(r.get("emitters", 0)),
			"" if why == "" else "  (" + why + ")"])
		await process_frame
		var img := root.get_viewport().get_texture().get_image()
		if out != "":
			img.save_png(out.path_join(String(id) + ".png"))
		img.resize(TILE.x, TILE.y, Image.INTERPOLATE_LANCZOS)
		shots.append(img)
		s.queue_free()
		await process_frame
		await process_frame
	if out != "" and not shots.is_empty():
		var rows := ceili(float(shots.size()) / COLS)
		var sheet := Image.create(TILE.x * mini(COLS, shots.size()), TILE.y * rows, false, Image.FORMAT_RGB8)
		for i in shots.size():
			var im: Image = shots[i]
			im.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(im, Rect2i(Vector2i.ZERO, TILE), Vector2i((i % COLS) * TILE.x, (i / COLS) * TILE.y))
		sheet.save_png(out.path_join("skill_previews.png"))
		print("contact sheet: ", out.path_join("skill_previews.png"))
	print("%d skills, %d failed; emitters made %d, reused %d, skipped %d" % [ids.size(), fails, Vfx.made, Vfx.reused, Vfx.skipped])
	quit(fails)
