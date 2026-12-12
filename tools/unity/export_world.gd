extends SceneTree
## Bakes the Godot world for the Unity client (unity/): the game builds its
## world as usual (windowed, on the local hudtest account) and this script
## writes what stands where into unity/Assets/StreamingAssets/world/:
##   terrain.bin  heights and ground layers of every grid point
##   scatter.bin  the trees, rocks and bushes (model, place, turn, size)
##   world.json   placed models, people (NPCs and their looks), monsters,
##                the teleporters, tree trunks, the bridge decks, the
##                player's look and stats
## Everything is written in Godot's coordinates; the Unity side converts
## (x is mirrored there, the way its glTF importer mirrors the models).
##   cd pc && xvfb-run -a godot --path . -s ../tools/unity/export_world.gd

var out_dir := ""
var looks: Array = []
var look_ids := {}
var stats := {"models": 0, "scatter": 0, "people": 0, "monsters": 0, "built_meshes": 0, "loose_meshes": 0, "unbaked_multimesh": 0}


func _initialize() -> void:
	_go.call_deferred()


func _rel(path: String) -> String:
	return path.trim_prefix("res://assets/")


func _v(v: Vector3) -> Array:
	return [snappedf(v.x, 0.001), snappedf(v.y, 0.001), snappedf(v.z, 0.001)]


func _q(b: Basis) -> Array:
	var q := b.orthonormalized().get_rotation_quaternion()
	return [snappedf(q.x, 0.0001), snappedf(q.y, 0.0001), snappedf(q.z, 0.0001), snappedf(q.w, 0.0001)]


func _c(c: Color) -> Array:
	return [snappedf(c.r, 0.001), snappedf(c.g, 0.001), snappedf(c.b, 0.001)]


## The visible parts of an Avatar with their colours, and what it holds.
func _look(av) -> int:
	var parts := _parts(av)
	var held := []
	for att in [av.right_hand, av.left_hand]:
		if att == null:
			continue
		for ch in att.get_children():
			if ch is Node3D and String(ch.scene_file_path) != "":
				held.append({"bone": String(att.bone_name), "m": _rel(ch.scene_file_path), "p": _v(ch.position),
					"q": _q(ch.basis), "s": _v(ch.basis.get_scale())})
	var look := {"gender": String(av.appearance.get("gender", "male")), "parts": parts, "held": held}
	var key := JSON.stringify(look)
	if not look_ids.has(key):
		look_ids[key] = looks.size()
		looks.append(look)
	return look_ids[key]


## The body parts an Avatar shows now: name -> its surfaces' colour and texture.
func _parts(av) -> Dictionary:
	var parts := {}
	for mi: MeshInstance3D in av.skeleton.find_children("*", "MeshInstance3D", true, false):
		if av.is_attached(mi) or not mi.visible:
			continue
		var surfs := []
		for s in mi.mesh.get_surface_count():
			var m: Material = mi.get_surface_override_material(s)
			if m == null:
				m = mi.mesh.surface_get_material(s)
			if m is BaseMaterial3D:
				var tex := ""
				if m.albedo_texture and m.albedo_texture.resource_path != "":
					tex = _rel(m.albedo_texture.resource_path)
				surfs.append({"c": _c(m.albedo_color), "t": tex})
			else:
				surfs.append({"c": [1, 1, 1], "t": ""})
		parts[String(mi.name)] = surfs
	return parts


## Everything the Unity client needs to dress the player's body by what is
## worn, taken from the Godot Avatar itself: the bare body, the look's own
## garments (with the equipment slot that replaces each and the body regions
## each covers), every armour set, the weapon models with their place in the
## hand, and the enhancement glows.
func _wardrobe(w, G) -> Dictionary:
	var Av = load("res://scripts/character/avatar.gd")
	var AVis = load("res://scripts/character/armor_visual.gd")
	var IM = load("res://scripts/logic/item_mall.gd")
	var WG = load("res://scripts/character/weapon_glow.gd")
	var all: Dictionary = G.data.items.ITEMS
	var app: Dictionary = w.player.avatar.appearance.duplicate(true)
	app.erase("equip")
	for k in IM.SLOT_KEY.values():
		app.erase(k)
	var av = Av.new()
	root.add_child(av)
	var bare: Dictionary = app.duplicate(true)
	bare["parts"] = {}
	av.setup(bare)
	var naked := _parts(av)
	await process_frame
	av.setup(app)
	var dressed := _parts(av)
	var garments := {}
	for n in dressed:
		if String(n).begins_with("L_"):
			garments[n] = {"zone": String(Av.ZONE.get(n, "")), "covers": Av.COVERS.get(n, []), "surfaces": dressed[n]}
	var armour := {}
	var covers := {}
	for cat in AVis.LOOKS:
		for band in AVis.LOOKS[cat].size():
			var equip := {}
			for k in all:
				var it: Dictionary = all[k]
				if String(it.get("category", "")) == cat and int(it.get("band", -1)) == band and String(it.get("slot", "")) in AVis.SLOTS:
					equip[String(it.slot)] = k
			av.set_equipment(equip)
			var shown := _parts(av)
			var set_parts := {}
			for n in shown:
				if String(n).begins_with("A_"):
					set_parts[n] = shown[n]
			armour["%s/%d" % [cat, band]] = {"parts": set_parts, "slots": equip.keys()}
		for slot in AVis.SLOTS:
			if not covers.has(slot):
				covers[slot] = {}
			covers[slot][cat] = AVis.covers(slot, cat)
	av.set_equipment({})
	# what is held: the model of each weapon and shield the class can show
	var arch: Dictionary = G.ARCHETYPES[String(G.current.get("archetype", "western"))]
	var models := {}
	var names := [String(arch.weapon), String(arch.offhand)]
	for k in all:
		var m := String(all[k].get("model", ""))
		if m != "" and String(all[k].get("slot", "")) in ["weapon", "shield"] and not m in names:
			names.append(m)
	for m in names:
		var path := "res://assets/weapons/%s.glb" % m
		if m == "" or not ResourceLoader.exists(path):
			continue
		models[m] = {"m": _rel(path), "kind": Av.held_kind(load(path))}
	var mounts := {}
	for kind in ["blade", "shield", "bow"]:
		var t: Transform3D = Av.mount(kind)
		mounts[kind] = {"p": _v(t.origin), "q": _q(t.basis), "s": _v(t.basis.get_scale())}
	var glow := {}
	for lv in WG.LEVELS:
		var d: Array = WG.LEVELS[lv]
		glow[str(lv)] = {"c": _c(d[0]), "energy": d[1], "rim": d[2], "sweep": d[3], "flow": d[4], "pulse": d[5], "rainbow": d[6],
			"grow": d[7], "speed": d[8], "name": String(WG.NAMES[lv])}
	av.queue_free()
	print("WARDROBE naked ", naked.size(), " garments ", garments.size(), " armour sets ", armour.size(), " weapon models ", models.size())
	return {"gender": String(app.get("gender", "male")), "naked": naked, "garments": garments, "armour": armour, "covers": covers,
		"models": models, "mounts": mounts, "default_weapon": String(arch.weapon), "default_shield": String(arch.offhand), "glow": glow}


## Adds a mesh the game made in code to the bake, in world space, joined with
## the others of its material. Returns false for what the Unity client makes
## itself (teleport gates, water, the horizon) or cannot show (shader effects).
func _built_mesh(mi: MeshInstance3D, built: Dictionary) -> bool:
	if not mi.is_visible_in_tree():
		return false
	var cur: Node = mi
	while cur:
		if String(cur.name).begins_with("TeleportGate_"):
			return false
		cur = cur.get_parent()
	var g: Transform3D = mi.global_transform
	var nb: Basis = g.basis.inverse().transposed()
	var any := false
	for s in mi.mesh.get_surface_count():
		var m: Material = mi.material_override
		if m == null:
			m = mi.get_surface_override_material(s)
		if m == null:
			m = mi.mesh.surface_get_material(s)
		if not (m is BaseMaterial3D) or (m as BaseMaterial3D).transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
			continue
		var bm := m as BaseMaterial3D
		var tex := ""
		if bm.albedo_texture and bm.albedo_texture.resource_path != "":
			tex = _rel(bm.albedo_texture.resource_path)
		var em := _c(bm.emission * bm.emission_energy_multiplier) if bm.emission_enabled else []
		var tile: float = snappedf(bm.uv1_scale.x, 0.001) if bm.uv1_triplanar else 0.0
		var key := JSON.stringify([_c(bm.albedo_color), tex, tile, em])
		if not built.has(key):
			built[key] = {"c": _c(bm.albedo_color), "t": tex, "tile": tile, "e": em,
				"v": PackedFloat32Array(), "n": PackedFloat32Array(), "i": PackedInt32Array()}
		var arrays := mi.mesh.surface_get_arrays(s)
		var vs: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var ns = arrays[Mesh.ARRAY_NORMAL]
		var idx = arrays[Mesh.ARRAY_INDEX]
		var b: Dictionary = built[key]
		var base: int = b.v.size() / 3
		for k in vs.size():
			var p: Vector3 = g * vs[k]
			var nn: Vector3 = (nb * (ns[k] as Vector3)).normalized() if ns != null else Vector3.UP
			b.v.append_array(PackedFloat32Array([p.x, p.y, p.z]))
			b.n.append_array(PackedFloat32Array([nn.x, nn.y, nn.z]))
		if idx != null:
			for k in (idx as PackedInt32Array):
				b.i.append(base + k)
		else:
			for k in vs.size():
				b.i.append(base + k)
		any = true
	return any


## items.json: every item the game knows once the shops and the field gear
## have registered theirs, what each merchant sells, and the tables a kill's
## gear drop is rolled from, so the Unity client needs none of that code.
func _items(dir: String, G) -> void:
	var I = load("res://scripts/logic/items.gd")
	var S = load("res://scripts/logic/shops.gd")
	var DG = load("res://scripts/logic/drop_gear.gd")
	var all: Dictionary = G.data.items.ITEMS
	var shops := {}
	for shop in S.all():
		var tabs := []
		for cat in S.order(shop):
			var list := []
			for k in S.list(shop, cat):
				var e: Dictionary = S.entry(shop, k)
				if not e.is_empty() and not I.item(k).is_empty():
					list.append([k, int(e.price)])
			if not list.is_empty():
				tabs.append({"label": S.label(shop, cat), "items": list})
		shops[shop] = {"title": S.title(shop), "tabs": tabs}
	var groups := {}
	for line in DG.lines():
		var keys := []
		for lv in range(1, DG.MAX_LEVEL + 1):
			keys.append(DG.at(line, lv))
		var g := String(DG._lines[line].group)
		if not groups.has(g):
			groups[g] = []
		groups[g].append(keys)
	var slots := []
	for k in I.EQUIP_SLOTS:
		slots.append([k, I.EQUIP_SLOTS[k].label, I.EQUIP_SLOTS[k].accepts])
	var arch := String(G.current.get("archetype", "western"))
	var alchemy: Dictionary = load("res://scripts/logic/alchemy.gd").cfg().duplicate(true)
	alchemy.erase("_doc")
	var out := {
		"alchemy": alchemy,
		"items": all, "shops": shops, "rarity": G.data.items.RARITY, "stack": int(G.data.items.STACK),
		"bag": {"cols": I.PAGE_COLS, "rows": I.PAGE_ROWS, "pages": I.PAGES}, "equip_slots": slots,
		"default_equip": I.default_equipment(arch, 1),
		"drop": {"chance": DG.CHANCE, "boss_rolls": DG.BOSS_ROLLS, "weights": DG.GROUP_WEIGHT, "groups": groups},
	}
	var f := FileAccess.open(dir.path_join("items.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify(out))
	f.close()
	print("ITEMS ", all.size(), " shops ", shops.keys(), " drop groups ", groups.keys(), " alchemy keys ", alchemy.size())


func _under(n: Node, roots: Array) -> bool:
	var cur := n
	while cur:
		if cur in roots:
			return true
		cur = cur.get_parent()
	return false


func _go() -> void:
	var G = root.get_node("Game")
	G.account = "hudtest"
	G.select_server(G.SERVERS[0])
	G.current = G.characters[0]
	change_scene_to_file("res://scenes/world.tscn")
	while current_scene == null or not current_scene.get("_ready_done"):
		await process_frame
	var w = current_scene
	for i in 20:
		await process_frame
	out_dir = ProjectSettings.globalize_path("res://").path_join("../unity/Assets/StreamingAssets/world").simplify_path()
	DirAccess.make_dir_recursive_absolute(out_dir)
	var T = load("res://scripts/world/terrain.gd")
	var t = w.terrain
	# ---- terrain
	var f := FileAccess.open(out_dir.path_join("terrain.bin"), FileAccess.WRITE)
	f.store_32(T.NX)
	f.store_32(T.NZ)
	f.store_float(T.X_MIN)
	f.store_float(T.Z_MIN)
	f.store_float(T.CELL)
	f.store_float(T.RIVER_Y)
	var hs := PackedFloat32Array()
	hs.resize(T.NX * T.NZ)
	var ls := PackedByteArray()
	ls.resize(T.NX * T.NZ)
	for j in T.NZ:
		for i in T.NX:
			var x: float = T.X_MIN + i * T.CELL
			var z: float = T.Z_MIN + j * T.CELL
			hs[j * T.NX + i] = t.height_at(x, z)
			ls[j * T.NX + i] = t.layer_at(x, z)
	f.store_buffer(hs.to_byte_array())
	f.store_buffer(ls)
	f.close()
	# ---- the distant ranges (Horizon): per row its vertices, normals, colours (row in alpha), triangles
	if w.get("horizon") and w.horizon.mesh:
		var hm: ArrayMesh = w.horizon.mesh
		var hf := FileAccess.open(out_dir.path_join("horizon.bin"), FileAccess.WRITE)
		hf.store_32(hm.get_surface_count())
		for s in hm.get_surface_count():
			var arr := hm.surface_get_arrays(s)
			var hv: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			var hn: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
			var hc: PackedColorArray = arr[Mesh.ARRAY_COLOR]
			var hi: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
			hf.store_32(hv.size())
			hf.store_32(hi.size())
			var fl := PackedFloat32Array()
			for v in hv:
				fl.append_array([v.x, v.y, v.z])
			for v in hn:
				fl.append_array([v.x, v.y, v.z])
			for c in hc:
				fl.append_array([c.r, c.g, c.b, c.a])
			hf.store_buffer(fl.to_byte_array())
			hf.store_buffer(hi.to_byte_array())
		hf.close()
		print("HORIZON rows ", hm.get_surface_count())
	# ---- who is who
	var skip: Array = [w.player, w.hud, t]
	for m in w.monsters:
		skip.append(m)
	for n in w.npcs:
		skip.append(n)
	for n in get_nodes_in_group("pets"):
		skip.append(n)
	if w.get("grass"):
		skip.append(w.grass)
	# the rock towers and cliffs (Peaks): written apart, as "peaks", for the Unity client's own LOD groups
	var peaks := []
	var pk: Node = w.get_node_or_null("Peaks")
	if pk:
		skip.append(pk)
		for e: Dictionary in pk.placed:
			var x: Transform3D = e.xf
			peaks.append({"m": String(e.m), "p": _v(x.origin), "q": _q(x.basis), "s": _v(x.basis.get_scale()), "solid": bool(e.solid)})
	# ---- placed models and the scatter
	var models := []
	var built := {}                   # material key -> {c, t, tile, e, v, n, i}
	var scatter := {}                 # model -> PackedFloat32Array (10 per instance)
	var stack: Array = [w]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n in skip:
			continue
		if n is Node3D and n != w and String(n.scene_file_path) != "" and (String(n.scene_file_path).ends_with(".glb") or String(n.scene_file_path).ends_with(".gltf")):
			if not _under(n, get_nodes_in_group("avatars")):
				var g: Transform3D = n.global_transform
				var e := {"m": _rel(n.scene_file_path), "p": _v(g.origin), "q": _q(g.basis), "s": _v(g.basis.get_scale())}
				if n.has_meta("roof"):
					e.roof = String(n.get_meta("roof"))
				models.append(e)
				stats.models += 1
			continue
		if n is MultiMeshInstance3D:
			if n.has_meta("src"):
				if int(n.get_meta("part_i")) == 0:
					var src := String(n.get_meta("src"))
					var path := ("architecture/%s.glb" % src.substr(1)) if src.begins_with("@") else ("nature/%s.gltf" % src)
					if not scatter.has(path):
						scatter[path] = PackedFloat32Array()
					var inv: Transform3D = (n.get_meta("part_xf") as Transform3D).affine_inverse()
					var mm: MultiMesh = n.multimesh
					var arr: PackedFloat32Array = scatter[path]
					for k in mm.instance_count:
						var x: Transform3D = n.global_transform * mm.get_instance_transform(k) * inv
						var q := x.basis.orthonormalized().get_rotation_quaternion()
						var sc := x.basis.get_scale()
						arr.append_array(PackedFloat32Array([x.origin.x, x.origin.y, x.origin.z, q.x, q.y, q.z, q.w, sc.x, sc.y, sc.z]))
						stats.scatter += 1
					scatter[path] = arr
			else:
				stats.unbaked_multimesh += 1
		elif n is MeshInstance3D and (n as MeshInstance3D).mesh != null:
			if _built_mesh(n as MeshInstance3D, built):
				stats.built_meshes += 1
			else:
				stats.loose_meshes += 1
		for ch in n.get_children():
			stack.append(ch)
	var sf := FileAccess.open(out_dir.path_join("scatter.bin"), FileAccess.WRITE)
	var scatter_index := []
	for path in scatter:
		var arr: PackedFloat32Array = scatter[path]
		scatter_index.append({"m": path, "n": arr.size() / 10})
		sf.store_buffer(arr.to_byte_array())
	sf.close()
	# ---- the meshes the game makes in code (tents, footbridges, stalls), one per material
	var bf := FileAccess.open(out_dir.path_join("built.bin"), FileAccess.WRITE)
	var built_index := []
	for key in built:
		var b: Dictionary = built[key]
		built_index.append({"c": b.c, "t": b.t, "tile": b.tile, "e": b.e, "v": b.v.size() / 3, "i": b.i.size()})
		bf.store_buffer((b.v as PackedFloat32Array).to_byte_array())
		bf.store_buffer((b.n as PackedFloat32Array).to_byte_array())
		bf.store_buffer((b.i as PackedInt32Array).to_byte_array())
	bf.close()
	# ---- people: every avatar and model NPC that is not the player or a monster
	var people := []
	var done := {}
	for n in w.npcs:
		done[n] = true
		var e := {"p": _v(n.global_position), "yaw": snappedf(n.rotation.y, 0.001), "name": "", "label": ""}
		for ch in n.get_children():
			if ch is Label3D and e.label == "" and String(ch.text).length() > 1:
				e.label = String(ch.text)
			elif ch.has_method("apply_appearance"):
				e.look = _look(ch)
				e.anim = String(ch.anim.current_animation)
			elif ch is Node3D and String(ch.scene_file_path) != "":
				e.m = _rel(ch.scene_file_path)
				e.s = snappedf(ch.scale.x, 0.001)
		e.name = String(n.get_meta("npc_name", e.label.get_slice("\n", 0)))
		for k in ["shop", "teleport", "npc_id", "caravan"]:
			if n.has_meta(k):
				e[k] = String(n.get_meta(k))
		people.append(e)
	for av in get_nodes_in_group("avatars"):
		if _under(av, skip) or done.has(av.get_parent()):
			continue
		var holder: Node3D = av.get_parent() if av.get_parent() is Node3D else av
		people.append({"p": _v(holder.global_position), "yaw": snappedf(holder.global_rotation.y, 0.001), "name": "", "label": "",
			"look": _look(av), "anim": String(av.anim.current_animation)})
	stats.people = people.size()
	# ---- monsters
	var monsters := []
	var mon_looks := {}
	for m in w.monsters:
		monsters.append({"k": String(m.key), "lv": int(m.level), "p": _v(m.home)})
		if m.model and m.model.avatar and not mon_looks.has(m.key):
			mon_looks[m.key] = _look(m.model.avatar)
	stats.monsters = monsters.size()
	# ---- tree trunks and other round colliders of the scatter
	var trunks := []
	if w.nature and w.nature.colliders:
		for cs in w.nature.colliders.get_children():
			if cs is CollisionShape3D and cs.shape is CylinderShape3D:
				trunks.append([snappedf(cs.global_position.x, 0.01), snappedf(cs.global_position.y, 0.01), snappedf(cs.global_position.z, 0.01),
					snappedf(cs.shape.radius, 0.01), snappedf(cs.shape.height, 0.01)])
	# ---- the player
	var CS = load("res://scripts/logic/character_stats.gd")
	var table := []
	for lv in range(1, int(G.level_cap()) + 1):
		var c: Dictionary = G.current.duplicate(true)
		c.level = lv
		c.exp = 0
		c.equip = {}
		c.attr = {}
		var st: Dictionary = CS.compute(c, {}, {})
		table.append({"maxHP": st.maxHP, "maxMP": st.maxMP, "atk": st.atk, "def": st.def, "hit": st.hit, "parry": st.parry,
			"crit": snappedf(st.critChance, 0.001), "expNext": st.expNext})
	var TD = load("res://scripts/logic/teleport_database.gd")
	var tp := {}
	for id in TD.ids():
		var cd: Dictionary = TD.city(id)
		tp[id] = {"name": cd.name, "subtitle": cd.subtitle, "gate": [cd.gate.x, cd.gate.y], "arrive_yaw": cd.arrive_yaw,
			"npc": [cd.npc.x, cd.npc.y], "npc_name": cd.npc_name, "to": TD.destinations(id), "art": _rel(String(cd.art))}
	# ---- bridges: on a deck the deck is the floor, whatever the ground under it does.
	# Each is a strip along a line (p, dir, half width w) with its height at stations
	# along it (prof: t, y, t, y ...), the same figures world.gd builds the bridge from.
	var bridges := []
	var crossings: Array = T.bridges()
	for bx: float in load("res://scripts/world/city.gd").BRIDGES:
		crossings.append({"p": Vector2(bx, T.CANAL_Z), "dir": Vector2(0, 1), "kind": "stream", "span": 20.0, "deck": T.CITY_Y})
	for b: Dictionary in crossings:
		var kind := String(b.kind)
		var bp: Vector2 = b.p
		var bd: Vector2 = b.dir
		var half := float(b.span) / 2.0
		var ramp := 8.0          # how far the ramp runs past the deck's end
		var mid := 4.0           # where world.gd measures the ramp's drop
		var wide := 2.3
		var deck: float = T.RIVER_Y + 2.3
		var prof := []
		if kind == "stream":
			half = 10.0
			ramp = 6.0
			mid = 3.0
			wide = 3.05
			var e0 := bp - bd * (half + 0.5)
			var e1 := bp + bd * (half + 0.5)
			deck = float(b.deck) if b.has("deck") else maxf(maxf(float(t.height_at(e0.x, e0.y)), float(t.height_at(e1.x, e1.y))), T.RIVER_Y + 2.2) + 0.03
		if kind == "foot":
			var river := int(b.water) < 0
			var rise := 3.2 if river else 1.4
			var segs := 12 if river else 8
			ramp = 2.8
			mid = 1.4
			wide = 1.15
			var f0 := bp - bd * half
			var f1 := bp + bd * half
			deck = maxf(float(t.height_at(f0.x, f0.y)), float(t.height_at(f1.x, f1.y)))
			for k in segs + 1:
				var u := -1.0 + 2.0 * k / segs
				prof.append([u * half, deck + rise * (1.0 - u * u)])
		else:
			prof = [[-half, deck], [half, deck]]
		for sgn in [-1, 1]:
			var end: Vector2 = bp + bd * sgn * (half + mid)
			var drop: float = deck - float(t.height_at(end.x, end.y))
			if drop > 0.05:
				if sgn < 0:
					prof.push_front([-(half + ramp), deck - drop])
				else:
					prof.append([half + ramp, deck - drop])
		var flat := []
		for st: Array in prof:
			flat.append(snappedf(st[0], 0.001))
			flat.append(snappedf(st[1], 0.001))
		bridges.append({"p": [snappedf(bp.x, 0.001), snappedf(bp.y, 0.001)], "dir": [snappedf(bd.x, 0.00001), snappedf(bd.y, 0.00001)], "w": wide, "kind": kind, "prof": flat})
	var world := {
		"bridges": bridges,
		"layers": T.LAYERS, "models": models, "built": built_index, "scatter": scatter_index, "people": people, "looks": looks,
		"monsters": monsters, "monster_looks": mon_looks, "trunks": trunks,
		"player": {"look": _look(w.player.avatar), "start": _v(Vector3(0, t.height_at(0, 24), 24)), "yaw": PI,
			"archetype": String(G.current.get("archetype", "western")), "stats": table},
		"teleport": {"cities": tp, "fee": TD.DEFAULT_FEE, "range": TD.RANGE, "gate_radius": TD.GATE_RADIUS, "charge": TD.CHARGE_TIME},
		"peaks": peaks,
		"walk": {"x_min": T.X_MIN + 36.0, "x_max": T.WALK_X_MAX, "z_min": -T.WALK_LIMIT, "z_max": T.WALK_LIMIT},
	}
	# the landmarks of the heights (named spots for views and tests) and the
	# valley mist cards [x, y, z, width, height, alpha] the Unity client draws
	var lms := []
	for l: Array in w.outskirts.get("landmarks") if w.outskirts.get("landmarks") != null else []:
		lms.append([String(l[0])] + _v(l[1]))
	world["landmarks"] = lms
	var mist := []
	for m: Array in w.wilds.get("mist") if w.wilds.get("mist") != null else []:
		mist.append(_v(m[0]) + [snappedf(float(m[1]), 0.01), snappedf(float(m[2]), 0.01), snappedf(float(m[3]), 0.001)])
	world["mist"] = mist
	print("EXPORT landmarks ", lms.size(), " mist ", mist.size())
	world["wardrobe"] = await _wardrobe(w, G)
	_items(out_dir, G)
	var jf := FileAccess.open(out_dir.path_join("world.json"), FileAccess.WRITE)
	jf.store_string(JSON.stringify(world))
	jf.close()
	print("EXPORT peaks ", peaks.size())
	print("EXPORT ", stats, " looks=", looks.size(), " trunks=", trunks.size(), " -> ", out_dir)
	quit(0)
