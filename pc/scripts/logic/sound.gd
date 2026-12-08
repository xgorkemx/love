class_name Sound
## Audio: four buses (Master, Music, SFX, Ambient) whose volumes come from
## Settings, a pool of effect players, the music loop and the region ambience
## (a base wind and five layers crossfaded by place and hour).
## The sounds are original, synthesised by tools/pc/build_sounds.py.

const BUSES := ["Music", "SFX", "Ambient"]
## An effect name and its takes: a sound with several takes never plays the
## same take twice in a row (repeated hits and swings do not sound machine-made).
const SFX := {
	"click": ["ui_click.wav"], "hit": ["hit.wav", "hit_2.wav", "hit_3.wav"],
	"swing": ["swing.wav", "swing_2.wav", "swing_3.wav"], "coin": ["coin.wav", "coin_2.wav", "coin_3.wav"],
	"levelup": ["levelup.wav"], "quest_accept": ["quest_accept.wav"], "quest_done": ["quest_done.wav"],
	"cast": ["cast.wav", "cast_2.wav", "cast_3.wav"],
}
const POOL := 8
## Region ambience layers over the base wind, crossfaded by where the player is
## (see Wilds): the dunes' sand wind, meadow birds, the river, the pine
## heights, night crickets.
const LAYERS := {"desert": "ambient_desert.wav", "meadow": "ambient_meadow.wav", "river": "ambient_river.wav",
	"forest": "ambient_forest.wav", "night": "ambient_night.wav"}
const LAYER_GAIN := {"desert": 0.9, "meadow": 0.75, "river": 0.85, "forest": 0.8, "night": 0.6}

static var _node: Node
static var _pool: Array[AudioStreamPlayer] = []
static var _next := 0
static var _music: AudioStreamPlayer
static var _ambient: AudioStreamPlayer
static var _layers := {}            # region ambience players by layer
static var _streams := {}
static var _last_take := {}


static func _ensure_buses() -> void:
	for b in BUSES:
		if AudioServer.get_bus_index(b) < 0:
			AudioServer.add_bus()
			var i := AudioServer.bus_count - 1
			AudioServer.set_bus_name(i, b)
			AudioServer.set_bus_send(i, "Master")


static func apply_volumes() -> void:
	_ensure_buses()
	for b in ["Master"] + BUSES:
		var v := Settings.volume(b.to_lower())
		var i := AudioServer.get_bus_index(b)
		# the slider is squared: loudness then changes evenly over its whole
		# travel (a linear slider puts nearly all the change near the bottom)
		AudioServer.set_bus_mute(i, v <= 0.001)
		if v > 0.001:
			AudioServer.set_bus_volume_linear(i, v * v)


static func _stream(file: String, loop := false) -> AudioStream:
	if _streams.has(file):
		return _streams[file]
	var s: AudioStream = load("res://assets/audio/" + file)
	if loop and s is AudioStreamWAV:
		s = s.duplicate()
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_begin = 0
		s.loop_end = s.data.size() / 2          # 16-bit mono frames
	_streams[file] = s
	return s


## Create the players under the scene tree root (once).
static func init() -> void:
	if _node and is_instance_valid(_node):
		return
	apply_volumes()
	var tree := Engine.get_main_loop() as SceneTree
	_node = Node.new()
	_node.name = "Sound"
	_node.process_mode = Node.PROCESS_MODE_ALWAYS
	tree.root.add_child.call_deferred(_node)
	_pool.clear()
	for i in POOL:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		_node.add_child(p)
		_pool.append(p)
	_music = AudioStreamPlayer.new()
	_music.bus = "Music"
	_node.add_child(_music)
	_ambient = AudioStreamPlayer.new()
	_ambient.bus = "Ambient"
	_node.add_child(_ambient)


static func play(name: String, pitch := 1.0, volume_db := 0.0) -> void:
	if not SFX.has(name):
		return
	init()
	var p := _pool[_next]
	if not p.is_inside_tree():
		return
	_next = (_next + 1) % POOL
	p.stream = _stream(take(name))
	p.pitch_scale = pitch * randf_range(0.96, 1.04)
	p.volume_db = volume_db
	p.play()


## The file to play for effect `name`: a random take, not the last one played.
static func take(name: String) -> String:
	var takes: Array = SFX[name]
	if takes.size() == 1:
		return takes[0]
	var i := randi() % takes.size()
	if _last_take.has(name):
		i = randi() % (takes.size() - 1)
		if i >= int(_last_take[name]):
			i += 1
	_last_take[name] = i
	return takes[i]


## Play a sound file from res://assets/audio (sounds named in settings, such
## as the alchemy window's in data/alchemy.json).
static func play_file(file: String, pitch := 1.0, volume_db := 0.0) -> void:
	if file == "" or not ResourceLoader.exists("res://assets/audio/" + file):
		return
	init()
	var p := _pool[_next]
	if not p.is_inside_tree():
		return
	_next = (_next + 1) % POOL
	p.stream = _stream(file)
	p.pitch_scale = pitch
	p.volume_db = volume_db
	p.play()


static func music(on: bool) -> void:
	init()
	if on and not _music.playing:
		_music.stream = _stream("music_caravan.wav", true)
		_music.play()
	elif not on:
		_music.stop()


static func ambient(on: bool) -> void:
	init()
	if on and not _ambient.playing:
		_ambient.stream = _stream("ambient_wind.wav", true)
		_ambient.play()
		for k: String in LAYERS:
			if not _layers.has(k):
				var p := AudioStreamPlayer.new()
				p.bus = "Ambient"
				p.volume_linear = 0.0
				_node.add_child(p)
				_layers[k] = p
			var pl: AudioStreamPlayer = _layers[k]
			pl.stream = _stream(LAYERS[k], true)
			if pl.is_inside_tree():
				pl.play(randf() * 5.0)
			else:
				pl.play.call_deferred(randf() * 5.0)
	elif not on:
		_ambient.stop()
		for pl: AudioStreamPlayer in _layers.values():
			pl.stop()


## Region ambience: blend the layers towards `weights` (0..1 each, keys of
## LAYERS plus "wind" for the base wind), over about a second.
static func set_ambience(weights: Dictionary, dt: float) -> void:
	if not _ambient or not _ambient.playing:
		return
	var k := clampf(dt * 1.2, 0.0, 1.0)
	_ambient.volume_linear = lerpf(_ambient.volume_linear, clampf(float(weights.get("wind", 1.0)), 0.0, 1.0), k)
	for key: String in _layers:
		var pl: AudioStreamPlayer = _layers[key]
		pl.volume_linear = lerpf(pl.volume_linear, clampf(float(weights.get(key, 0.0)), 0.0, 1.0) * LAYER_GAIN.get(key, 1.0), k)


## The current blend (for tests): layer -> linear volume.
static func ambience() -> Dictionary:
	var out := {"wind": _ambient.volume_linear if _ambient else 0.0}
	for key: String in _layers:
		out[key] = (_layers[key] as AudioStreamPlayer).volume_linear
	return out
