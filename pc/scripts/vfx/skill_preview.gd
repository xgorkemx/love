class_name SkillPreview
extends Node3D
## A small stage that casts one skill, the real way, on training dummies:
## a maxed character of the right class (TestHero) casts through
## Player._cast, so the animation, the casting time, SkillCombat.execute, the
## hit rules, the status effects and every effect are the ones of the game.
##
## One scene per skill lives in scenes/skill_preview/<skill_id>.tscn (written
## by tools/pc/skill_previews.gd). Opened by itself a scene repeats its skill
## every few seconds; the tool and the tests set `auto` off and call cast().
##
## Nothing is saved: the character exists only on the stage, and the stage
## refuses to start while an account is signed in.

signal landed                    # the first blow hit, or the buff took hold

@export var skill_id := ""
@export var level := 0           # 0 = the highest level
var auto := true                 # repeat by itself (a scene opened on its own)

var player: Player
var dummies: Array[TrainingDummy] = []
var camera: Camera3D
var ready_to_cast := false
var report := {}                 # what the last cast did (see _finish_report)
var _terrain: Terrain
var _world: Node3D
var _landed := false
var _effects_before := 0
var _made_before := 0
var _again := 0.0


## A flat piece of ground for the player and the monsters to stand on.
class Flat:
	extends Terrain

	func height_at(_x: float, _z: float) -> float:
		return 0.0


func _ready() -> void:
	if not Game.account.is_empty():
		push_warning("SkillPreview: an account is signed in; the preview stage only runs on its own.")
		return
	if not SkillData.exists(skill_id):
		push_warning("SkillPreview: unknown skill '%s'." % skill_id)
		return
	_stage()
	_actors()
	_caption()
	await get_tree().create_timer(0.5).timeout
	ready_to_cast = true
	_again = 0.3


func _process(dt: float) -> void:
	if not ready_to_cast:
		return
	# a buff or shield "lands" when it takes hold on the caster
	if not _landed and player.effects.list.size() > _effects_before and not report.is_empty():
		_mark_landed()
	if auto and player.casting == "":
		_again -= dt
		if _again <= 0.0:
			_again = 4.5
			cast()


# ------------------------------------------------------------------ casting
## The kind of thing the skill is, for the caption and the checks:
## "attack" hits an enemy, "self" is a buff / infusion / shield, "passive".
func mode() -> String:
	var s := SkillData.skill(skill_id)
	if s.kind == "passive":
		return "passive"
	return "self" if SkillCombat.is_self_cast(s) else "attack"


## Cast the skill now. Returns "" or the reason it could not be cast.
func cast() -> String:
	if not ready_to_cast:
		return "The stage is not ready."
	if player.casting != "":
		return "Still casting."
	var s := SkillData.skill(skill_id)
	for d in dummies:
		d.hits = 0
		d.misses = 0
		d.dealt = 0
		d.statuses = {}
		d.effects.clear()
		d.effects.cc_immune = 0.0
		d.effects.changed = true
	player.effects.clear()
	player.on_effects_changed()
	player.cooldowns.clear()
	player.mp = int(player.stats.maxMP)
	player.target = dummies[0]
	_landed = false
	_effects_before = player.effects.list.size()
	_made_before = Vfx.made + Vfx.reused
	report = {"skill": skill_id, "mode": mode(), "landed": false}
	if s.kind == "passive":
		# a passive has nothing to cast: its numbers are in the stats, so the
		# preview shows a plain attack made with it
		player._basic_attack()
		return ""
	var why := player.skill_ready(skill_id)
	if why != "":
		report.error = why
		return why
	player._cast(skill_id)
	if String(s.get("act", "")) == "infuse":
		_strike_after_infusion()
	return ""


## A weapon infusion shows on the next blow: strike once after it is lit.
func _strike_after_infusion() -> void:
	await landed
	await get_tree().create_timer(0.5).timeout
	if is_instance_valid(player) and player.casting == "" and not player.effects.find("infuse").is_empty():
		player._basic_attack()


func _on_struck(amount: int) -> void:
	if amount > 0 and not _landed and mode() != "self":
		_mark_landed()


func _mark_landed() -> void:
	_landed = true
	finish_report()
	landed.emit()


## Fill `report` with what the cast has done so far.
func finish_report() -> Dictionary:
	var hits := 0
	var dealt := 0
	var struck := 0
	var st := {}
	for d in dummies:
		hits += d.hits
		dealt += d.dealt
		struck += 1 if d.hits > 0 else 0
		st.merge(d.statuses)
	report.landed = _landed
	report.hits = hits
	report.dealt = dealt
	report.targets = struck
	report.statuses = st.keys()
	report.buffs = player.effects.list.map(func(e): return String(e.type))
	report.emitters = Vfx.made + Vfx.reused - _made_before
	return report


# ------------------------------------------------------------------ the stage
func _stage() -> void:
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color(0.07, 0.08, 0.11)
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color(0.5, 0.52, 0.58)
	e.ambient_light_energy = 0.9
	e.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	e.glow_enabled = true
	e.glow_intensity = 0.9
	e.glow_bloom = 0.12
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, 35, 0)
	sun.light_energy = 0.9
	sun.shadow_enabled = true
	add_child(sun)
	_world = Node3D.new()
	_world.name = "World"
	add_child(_world)
	_terrain = Flat.new()
	_world.add_child(_terrain)
	var floor_mesh := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(80, 80)
	floor_mesh.mesh = pm
	var gm := StandardMaterial3D.new()
	gm.albedo_color = Color(0.3, 0.29, 0.27)
	gm.roughness = 0.95
	floor_mesh.material_override = gm
	_world.add_child(floor_mesh)
	var body := StaticBody3D.new()
	body.collision_layer = 1
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(80, 1, 80)
	cs.shape = box
	cs.position.y = -0.5
	body.add_child(cs)
	_world.add_child(body)
	camera = Camera3D.new()
	camera.fov = 42
	add_child(camera)
	camera.make_current()


func _actors() -> void:
	var s := SkillData.skill(skill_id)
	var arch := "western"
	if s.m == "marksman":
		arch = "archer"
	elif s.m == "shadowblade":
		arch = "eastern"
	var c := TestHero.make(arch, "Preview")
	# every preview shows the skill itself, whatever the build's level limits
	c.mastery[s.m] = maxi(SkillBook.mastery_level(c, s.m), int(c.level))
	c.skills[skill_id] = level if level > 0 else SkillData.MAX_SKILL_LEVEL
	var lv := int(c.skills[skill_id])
	player = Player.new()
	_world.add_child(player)
	player.setup_proxy(_terrain, c, Vector3.ZERO, 0.0, 0, [])
	player.floating.connect(_float_text)
	# how far the first dummy stands: inside the skill's reach / radius
	var dist := 2.0
	var area := 0.0
	if s.kind == "active":
		area = SkillCombat.radius_of(player.stats, skill_id, lv)
		if String(s.get("act", "")) == "nova":
			dist = clampf(area * 0.55, 1.6, 4.0)
		elif Player.needs_target(skill_id):
			dist = clampf(SkillCombat.skill_range(c, player.stats, skill_id, lv) * 0.8, 1.7, 9.0)
	if s.kind == "passive":
		dist = clampf(player.attack_range() * 0.8, 1.7, 9.0)
	var spots := [Vector3(dist, 0, 0), Vector3(dist + 1.4, 0, 2.0), Vector3(dist + 1.4, 0, -2.0)]
	if String(s.get("act", "")) == "wave":
		spots = [Vector3(dist, 0, 0), Vector3(dist + 2.0, 0, 0.4), Vector3(dist + 4.0, 0, -0.4)]    # in a line: the wave pierces
	player.position = Vector3(-dist * 0.5, 0, 0)
	for i in spots.size():
		var d := TrainingDummy.new()
		_world.add_child(d)
		d.setup("bandit", 1, spots[i] - Vector3(dist * 0.5, 0, 0), _terrain, i)
		d.stats.maxHp = 9_999_999
		d.hp = d.stats.maxHp
		d.nameplate.text = "Training Dummy"
		d.nameplate.modulate = Color(0.9, 0.9, 0.85)
		d.rotation.y = -PI / 2.0          # facing the caster
		d.struck.connect(_on_struck)
		dummies.append(d)
	player.rotation.y = PI / 2.0           # facing the dummies
	var back := 6.5 + dist * 0.75 + area * 0.5
	camera.look_at_from_position(Vector3(0.6, 2.6 + back * 0.22, back), Vector3(0.6, 1.1, 0))


func _caption() -> void:
	var s := SkillData.skill(skill_id)
	var layer := CanvasLayer.new()
	add_child(layer)
	var box := VBoxContainer.new()
	box.position = Vector2(24, 18)
	layer.add_child(box)
	box.add_child(UI.label(String(s.name), 30, UI.GOLD))
	var what := {"attack": String(s.get("act", "skill")), "self": "self cast", "passive": "passive (shown with a plain attack)"}
	box.add_child(UI.label("%s  ·  %s  ·  %s" % [SkillData.mastery(s.m).name, SkillData.ELEMENT_NAMES.get(String(s.el), String(s.el)), what[mode()]], 17, UI.TEXT))


## Damage numbers and words over the dummies, as the HUD shows them.
func _float_text(pos: Vector3, text: String, color: Color) -> void:
	var l := Label3D.new()
	l.text = text
	l.modulate = color
	l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	l.no_depth_test = true
	l.fixed_size = true
	l.pixel_size = 0.0011
	l.font_size = 30
	l.outline_size = 8
	_world.add_child(l)
	l.global_position = pos + Vector3(randf_range(-0.3, 0.3), 0.2, 0)
	var tw := l.create_tween().set_parallel()
	tw.tween_property(l, "global_position:y", pos.y + 1.4, 0.9)
	tw.tween_property(l, "modulate:a", 0.0, 0.9).set_ease(Tween.EASE_IN)
	tw.chain().tween_callback(l.queue_free)
