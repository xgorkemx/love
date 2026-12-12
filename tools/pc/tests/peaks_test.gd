extends SceneTree
## The rock towers and cliffs round the region (Peaks): the kit is complete
## and within its budgets; every piece is set into the ground (never floating,
## never buried out of sight); none stands on a road, a river or brook, a
## site, a monster ground or in a city; every piece inside the walk limit has
## its colliders, and the server builds exactly the same colliders as the
## client; no monster ground lies inside a collider. Also measures what of the
## land a walker can reach (slopes up to 50 degrees), to show which pieces
## stand on reachable ground.
## Builds only the terrain (no window needed):
##   godot --headless --path pc -s ../tools/pc/tests/peaks_test.gd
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
	var T = load("res://scripts/world/terrain.gd")
	var W = load("res://scripts/world/world.gd")
	var P = load("res://scripts/world/peaks.gd")
	var Sites = load("res://scripts/logic/sites.gd")
	var keep: bool = G.server_mode
	G.server_mode = true                       # the land only: no textures, no meshes to draw
	var t = T.new()
	t.clearings = W._clearings()
	root.add_child(t)
	t.build()
	G.server_mode = keep
	var w := Node3D.new()
	w.set_script(W)                            # (not in the tree: its _ready never runs)
	var server = P.new()
	server.world = w
	root.add_child(server)
	server.build(t, false)
	var client = P.new()
	client.world = w
	root.add_child(client)
	client.build(t, true)

	# ---- the kit
	var kit: Dictionary = client.kit
	var over := []
	var tris := [0, 0]
	for k: String in kit:
		var e: Dictionary = kit[k]
		tris[0] += int(e.tris[0])
		tris[1] += int(e.tris[1])
		if int(e.tris[0]) > 7000 or int(e.tris[1]) > 1000 or not ResourceLoader.exists("res://assets/peaks/" + String(e.file)):
			over.append(k)
	check("the kit: %d models, each in budget and imported" % kit.size(), kit.size() >= 14 and over.is_empty(), str(over))
	print("KIT tris lod0 %d lod1 %d over %d models" % [tris[0], tris[1], kit.size()])

	# ---- what stands
	var placed: Array = client.placed
	print("PLACED %d, left out %d" % [placed.size(), client.skipped.size()])
	for s: Array in client.skipped:
		print("  left out: ", s)
	check("more than 60 pieces stand", placed.size() > 60, str(placed.size()))
	var kinds := {}
	var inst := [0, 0]
	for e: Dictionary in placed:
		kinds[e.piece] = int(kinds.get(e.piece, 0)) + 1
		inst[0] += int(kit[e.piece].tris[0])
		inst[1] += int(kit[e.piece].tris[1])
	print("PIECES ", kinds)
	print("ALL PLACED tris at lod0 %d, at lod1 %d" % inst)
	check("every model of the kit is used", kinds.size() == kit.size(), str(kit.keys().filter(func(k): return not kinds.has(k))))

	# ---- in the ground: the base under the ground all round, the piece not buried away
	var floating := []
	var buried := []
	for e: Dictionary in placed:
		var x: Transform3D = e.xf
		var s := x.basis.get_scale().x
		var k: Dictionary = kit[e.piece]
		var r: float = float(k.foot.r) * s
		var lo := INF
		var sum := 0.0
		for i in 16:
			var q := Vector2(x.origin.x, x.origin.z) + Vector2(cos(i * TAU / 16.0), sin(i * TAU / 16.0)) * r * 0.85
			var h: float = t.height_at(q.x, q.y)
			lo = minf(lo, h)
			sum += h
		if x.origin.y > lo - 0.4 or lo - x.origin.y > float(k.under) * s:
			floating.append([e.cluster, e.piece, snappedf(x.origin.y, 0.1), snappedf(lo, 0.1)])
		if sum / 16.0 - x.origin.y > float(k.height) * s * 0.45:
			buried.append([e.cluster, e.piece, snappedf(sum / 16.0 - x.origin.y, 0.1), snappedf(float(k.height) * s, 0.1)])
	check("no piece shows its base (sunk below the lowest ground round its foot)", floating.is_empty(), str(floating.slice(0, 5)))
	check("no piece is buried past half its height", buried.is_empty(), str(buried.slice(0, 5)))

	# ---- clear of roads, water, sites, monster grounds and the cities (measured again here)
	var spawns: Array = W.get_script_constant_map()["SPAWNS"]
	var bad := []
	for e: Dictionary in placed:
		var x: Transform3D = e.xf
		var p := Vector2(x.origin.x, x.origin.z)
		var r: float = float(kit[e.piece].foot.r) * x.basis.get_scale().x
		if not T.walkable(p.x, p.y) and not _inside(T, p, r):
			continue
		var why := ""
		for road: Array in T.ROADS:
			if T.line_dist(p, road) < r + 15.0:
				why = "road"
		if T.line_dist(p, T.RIVER) < r + 25.0 or T.stream_dist(p, r + 20.0) < r + 12.0:
			why = "water"
		if T.line_dist(p, T.RAVINE) < r + 30.0:
			why = "ravine floor"
		for s: Dictionary in Sites.SITES:
			if p.distance_to(Vector2(s.x, s.z)) < float(s.r) + r + 15.0:
				why = "site " + String(s.id)
		for z: Array in spawns:
			if p.distance_to(z[1]) < float(z[2]) + r + 8.0:
				why = "monsters " + String(z[0])
		if maxf(absf(p.x), absf(p.y)) < T.CITY_HALF + 60.0 or T.in_city2(p.x, p.y, 60.0):
			why = "city"
		if why != "":
			bad.append([e.cluster, e.piece, p, why])
	check("no piece on a road, water, a site, a monster ground or a city", bad.is_empty(), str(bad.slice(0, 5)))

	# ---- colliders: inside the walk limit always, the same on the server
	var loose := []
	for e: Dictionary in placed:
		var x: Transform3D = e.xf
		var r: float = float(kit[e.piece].foot.r) * x.basis.get_scale().x
		if _inside(T, Vector2(x.origin.x, x.origin.z), r) and not e.solid:
			loose.append([e.cluster, e.piece])
	check("every piece within reach of the walk limit has colliders", loose.is_empty(), str(loose))
	var a_cols: Array = server.colliders.get_children()
	var b_cols: Array = client.colliders.get_children()
	var same: bool = a_cols.size() == b_cols.size() and server.placed.size() == placed.size()
	if same:
		for i in a_cols.size():
			if (a_cols[i] as Node3D).position.distance_to((b_cols[i] as Node3D).position) > 0.001:
				same = false
	check("the server stands the same %d colliders as the client" % b_cols.size(), same, "%d / %d" % [a_cols.size(), b_cols.size()])
	var hit := []
	for z: Array in spawns:
		var c: Vector2 = z[1]
		for cs: CollisionShape3D in b_cols:
			var cyl := cs.shape as CylinderShape3D
			if Vector2(cs.position.x, cs.position.z).distance_to(c) < cyl.radius + float(z[2]):
				hit.append(z[0])
				break
	check("no monster ground reaches into a rock collider", hit.is_empty(), str(hit))
	var meshes := 0
	for ch in client.get_children():
		if ch is MeshInstance3D:
			meshes += 1
	check("the client draws two levels of each piece, the server none", meshes == placed.size() * 2 and server.get_child_count() == 1,
		"%d meshes for %d pieces, server children %d" % [meshes, placed.size(), server.get_child_count()])

	# ---- what a walker can reach (4 m steps, slopes up to 50 degrees, from the city)
	var step := 4.0
	var nx := int((T.X_MAX - T.X_MIN) / step) + 1
	var nz := int((T.Z_MAX - T.Z_MIN) / step) + 1
	var hs := PackedFloat32Array()
	hs.resize(nx * nz)
	for j in nz:
		for i in nx:
			hs[j * nx + i] = t.height_at(T.X_MIN + i * step, T.Z_MIN + j * step)
	var seen := PackedByteArray()
	seen.resize(nx * nz)
	var queue := PackedInt32Array()
	var start := int((0.0 - T.Z_MIN + 24.0) / step) * nx + int((0.0 - T.X_MIN) / step)
	seen[start] = 1
	queue.append(start)
	var head := 0
	var climb := tan(deg_to_rad(50.0)) * step
	while head < queue.size():
		var c := queue[head]
		head += 1
		var ci := c % nx
		var cj := c / nx
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var ni := ci + d.x
			var nj := cj + d.y
			if ni < 0 or nj < 0 or ni >= nx or nj >= nz:
				continue
			var n := nj * nx + ni
			if seen[n] == 1 or absf(hs[n] - hs[c]) > climb or not T.walkable(T.X_MIN + ni * step, T.Z_MIN + nj * step):
				continue
			seen[n] = 1
			queue.append(n)
	var reach_cells := queue.size()
	var on_reach := 0
	for e: Dictionary in placed:
		var x: Transform3D = e.xf
		var r: float = float(kit[e.piece].foot.r) * x.basis.get_scale().x
		var any := false
		for i in 12:
			var q := Vector2(x.origin.x, x.origin.z) + Vector2(cos(i * TAU / 12.0), sin(i * TAU / 12.0)) * (r + 4.0)
			var gi := int(round((q.x - T.X_MIN) / step))
			var gj := int(round((q.y - T.Z_MIN) / step))
			if gi >= 0 and gj >= 0 and gi < nx and gj < nz and seen[gj * nx + gi] == 1:
				any = true
		if any:
			on_reach += 1
			if not e.solid:
				loose.append([e.cluster, e.piece, "reachable"])
	print("REACH %d of %d cells (4 m) reachable; %d pieces touch reachable ground" % [reach_cells, nx * nz, on_reach])
	# what the Unity walk's peak views see (Godot coordinates; 100 degree wide view, 1100 m far plane)
	for v: Array in [["north_gate", Vector2(-5, -200), Vector2(0, -1)], ["south_road", Vector2(25, 400), Vector2(0, 1)],
			["west_desert", Vector2(-400, -5), Vector2(-1, 0)], ["ravine", Vector2(470, -20), Vector2(1, 0)],
			["plains", Vector2(1300, -230), Vector2(0, -1)]]:
		var n := 0
		var vt := 0
		for e: Dictionary in placed:
			var x: Transform3D = e.xf
			var d: Vector2 = Vector2(x.origin.x, x.origin.z) - v[1]
			var r: float = float(kit[e.piece].foot.r) * x.basis.get_scale().x
			if d.length() - r > 1100.0 or (d.length() > r and d.normalized().dot(v[2]) < cos(deg_to_rad(50.0))):
				continue
			n += 1
			var sw := clampf(520.0 * float(kit[e.piece].height) * x.basis.get_scale().x / 100.0, 160.0, 900.0)
			vt += int(kit[e.piece].tris[0 if d.length() < sw else 1])
		print("VIEW %s: %d pieces in view (%d draw calls before instancing), %d triangles" % [v[0], n, n, vt])
	check("every piece a walker can reach has colliders", loose.is_empty(), str(loose))
	print("PEAKS TEST: %d passed, %d failed" % [passes, fails])
	quit(1 if fails > 0 else 0)


func _inside(T, p: Vector2, r: float) -> bool:
	return p.x > T.X_MIN + 36.0 - r and p.x < T.WALK_X_MAX + r and absf(p.y) < T.WALK_LIMIT + r
