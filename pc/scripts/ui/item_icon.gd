class_name ItemIcon
extends Control
## Procedurally drawn item / slot icon (original vector pictograms, no image
## assets). `shape` picks the pictogram; `ghost` draws a faint silhouette for
## an empty equipment slot.

var shape := ""
var tint := Color(0.8, 0.8, 0.8)
var rarity := Color(0, 0, 0, 0)
var count := 0
var ghost := false
var key := ""
var _tex: Texture2D           # rendered 3D look (shop armour), when ready


static func shape_for(k: String) -> String:
	if k == "gold":                       # a pet storage's gold stack
		return "coins"
	var it: Dictionary = Items.item(k)
	if it.has("look"):                    # field gear (DropGear) looks like its line's item
		return shape_for(String(it.look))
	match it.get("kind", ""):
		"equip":
			var s: String = it.get("slot", "")
			if s == "weapon":
				var cls: Array = it.get("cls", [])
				if k.begins_with("archer") or cls.has("archer"):
					return "bow"
				return "jian" if k.begins_with("eastern") or cls == ["eastern"] else "sword"
			return s
		"consumable":
			return "potion_mp" if it.get("heal", {}).has("mp") and not it.get("heal", {}).has("hp") else "potion_hp"
		"trophy":
			return "trophy"
		"avatar":
			return {"hat": "head", "dress": "chest", "attachment": "necklace"}.get(it.get("sub", ""), "chest")
		"alchemy":
			return {"elixirs": "elixir", "magic_stones": "gem", "attribute_stones": "orb", "boosters": "rune"}.get(String(it.get("alch", "")), "gem")
	var n := k.to_lower()
	if n.contains("tusk") or n.contains("fang") or n.contains("claw") or n.contains("horn"):
		return "tusk"
	if n.contains("hide") or n.contains("pelt") or n.contains("fur") or n.contains("leather") or n.contains("silk"):
		return "hide"
	return "ore"


static func tint_for(k: String) -> Color:
	var it: Dictionary = Items.item(k)
	if it.has("look"):
		return tint_for(String(it.look))
	var tier := int(k.get_slice("_", k.get_slice_count("_") - 1)) if k.get_slice_count("_") > 1 else 1
	if it.has("tint"):
		return Color(it.tint)
	match it.get("kind", ""):
		"equip":
			var metals := [Color(0.62, 0.6, 0.56), Color(0.72, 0.74, 0.78), Color(0.55, 0.7, 0.9), Color(0.75, 0.55, 0.9), Color(0.95, 0.75, 0.35), Color(1.0, 0.5, 0.3)]
			return metals[clampi(tier - 1, 0, 5)]
	return Color(0.72, 0.58, 0.42)


func set_item(k: String, n := 1) -> void:
	ghost = false
	key = k
	_tex = null
	if k == "":
		shape = ""
		count = 0
	else:
		var it: Dictionary = Items.item(k)
		if it.has("category") or it.has("model") or it.has("jewel") or it.get("kind", "") in ["avatar", "pet"]:
			_tex = ArmorIcons.icon(_icon_key(k))
			if not _tex:
				var ai := ArmorIcons.instance()
				if not ai.icon_ready.is_connected(_on_icon):
					ai.icon_ready.connect(_on_icon)
		shape = shape_for(k)
		tint = tint_for(k)
		rarity = Items.rarity_color(Items.item(k))
		count = n
	queue_redraw()


## The ArmorIcons key of item `k`: shop armour by its key, Item Mall items as
## "avatar:<gender>:<id>".
static func _icon_key(k: String) -> String:
	var it: Dictionary = Items.item(k)
	if it.get("kind", "") == "avatar":
		return "avatar:%s:%s" % [it.gender, it.mall_id]
	if it.get("kind", "") == "pet":
		return "pet:%s" % it.mall_id
	if it.has("look"):                    # field gear shares its look's icon
		return String(it.look)
	return k


func _on_icon(k: String) -> void:
	if key != "" and k == _icon_key(key) and is_inside_tree():
		_tex = ArmorIcons.icon(k)
		queue_redraw()


func set_ghost(slot_shape: String) -> void:
	key = ""
	_tex = null
	ghost = true
	shape = slot_shape
	count = 0
	queue_redraw()


func _draw() -> void:
	var s := size
	var c := s / 2.0
	var u := minf(s.x, s.y) / 40.0          # design units: 40 x 40
	if shape == "":
		return
	if not ghost:
		# rarity glow behind the pictogram
		draw_circle(c, 17 * u, Color(rarity, 0.16))
	if _tex and not ghost:
		var side := minf(s.x, s.y)
		draw_texture_rect(_tex, Rect2(c - Vector2(side, side) / 2.0, Vector2(side, side)), false)
		return
	var col := Color(0.5, 0.46, 0.38, 0.35) if ghost else tint
	var dark := Color(0.08, 0.06, 0.05, 0.0 if ghost else 0.9)
	var gold := Color(0.85, 0.68, 0.3, 0.35 if ghost else 1.0)
	var P := func(pts: Array) -> PackedVector2Array:
		var out := PackedVector2Array()
		for p in pts:
			out.append(c + Vector2(p[0], p[1]) * u)
		return out
	match shape:
		"sword", "jian":
			var blade: PackedVector2Array = P.call([[-1.6, 6], [-1.6, -14], [0, -17], [1.6, -14], [1.6, 6]])
			draw_colored_polygon(blade, col.lightened(0.25))
			draw_polyline(blade, dark, 1.0)
			draw_line(c + Vector2(0, -14) * u, c + Vector2(0, 5) * u, col.darkened(0.3), 1.0)
			var guard_w := 4.0 if shape == "jian" else 7.0
			draw_rect(Rect2(c + Vector2(-guard_w, 6) * u, Vector2(guard_w * 2, 2.4) * u), gold)
			draw_rect(Rect2(c + Vector2(-1.3, 8.4) * u, Vector2(2.6, 7) * u), Color(0.45, 0.12, 0.08, col.a) if shape == "jian" else Color(0.35, 0.22, 0.12, col.a))
			draw_circle(c + Vector2(0, 16.5) * u, 2.0 * u, gold)
			if shape == "jian" and not ghost:
				draw_line(c + Vector2(0, 16.5) * u, c + Vector2(3, 19.5) * u, Color(0.8, 0.15, 0.1), 1.5)
		"bow":
			var pts := PackedVector2Array()
			for i in 21:
				var t := i / 20.0 * 2.0 - 1.0
				pts.append(c + Vector2(-6.0 + 9.0 * (1.0 - t * t) - (3.0 * (absf(t) - 0.8) / 0.2 if absf(t) > 0.8 else 0.0), t * 16.0) * u)
			draw_polyline(pts, col.darkened(0.1) if ghost else Color(0.55, 0.32, 0.14), 3.2 * u)
			draw_line(pts[1], pts[19], Color(0.9, 0.86, 0.75, col.a), 1.0)
			draw_rect(Rect2(c + Vector2(1.5, -2.5) * u, Vector2(2.6, 5) * u), Color(0.6, 0.12, 0.08, col.a))
		"shield":
			var sh: PackedVector2Array = P.call([[-12, -13], [12, -13], [12, 0], [0, 15], [-12, 0]])
			draw_colored_polygon(sh, col.darkened(0.2))
			draw_colored_polygon(P.call([[-9, -10], [9, -10], [9, -0.5], [0, 11], [-9, -0.5]]), Color(0.55, 0.12, 0.08, col.a) if not ghost else col)
			draw_polyline(sh + PackedVector2Array([sh[0]]), gold, 1.5)
			draw_circle(c + Vector2(0, -1) * u, 3 * u, gold)
		"chest":
			var b: PackedVector2Array = P.call([[-6, -14], [-13, -10], [-15, 2], [-10, 3], [-9, -4], [-9, 15], [9, 15], [9, -4], [10, 3], [15, 2], [13, -10], [6, -14], [0, -10]])
			draw_colored_polygon(b, col.darkened(0.15))
			draw_polyline(b + PackedVector2Array([b[0]]), gold, 1.2)
			if not ghost:
				for k in 4:
					draw_line(c + Vector2(-8, -3 + k * 4.5) * u, c + Vector2(8, -3 + k * 4.5) * u, col.darkened(0.45), 1.0)
				draw_line(c + Vector2(0, -10) * u, c + Vector2(0, 15) * u, gold, 1.0)
		"feet":
			var bt: PackedVector2Array = P.call([[-5, -14], [4, -14], [4, 6], [14, 9], [14, 14], [-6, 14]])
			draw_colored_polygon(bt, col.darkened(0.25) if not ghost else col)
			draw_polyline(bt + PackedVector2Array([bt[0]]), gold, 1.2)
			draw_rect(Rect2(c + Vector2(-5.5, -14) * u, Vector2(10, 3) * u), gold)
		"ring":
			draw_arc(c + Vector2(0, 4) * u, 9 * u, 0, TAU, 32, gold, 3.2 * u)
			draw_circle(c + Vector2(0, -6) * u, 4.2 * u, Color(0.8, 0.15, 0.35, col.a) if not ghost else col)
			draw_circle(c + Vector2(-1.2, -7.2) * u, 1.2 * u, Color(1, 1, 1, 0.7 * col.a))
		"elixir":
			# tall alchemist's flask with a glowing liquid and a wax seal
			var glass: PackedVector2Array = P.call([[-3, -14], [3, -14], [3, -5], [10, 6], [10, 13], [-10, 13], [-10, 6], [-3, -5]])
			draw_colored_polygon(glass, Color(0.8, 0.88, 0.95, 0.25 * col.a + 0.05))
			draw_colored_polygon(P.call([[-8.6, 5], [8.6, 5], [8.6, 11.8], [-8.6, 11.8]]), col)
			draw_colored_polygon(P.call([[-5.5, -1], [5.5, -1], [8.6, 5], [-8.6, 5]]), col.lightened(0.15))
			draw_polyline(glass + PackedVector2Array([glass[0]]), Color(0.9, 0.95, 1.0, 0.8 * col.a), 1.2)
			draw_rect(Rect2(c + Vector2(-3.8, -17) * u, Vector2(7.6, 3.4) * u), Color(0.6, 0.12, 0.1, col.a))
			if not ghost:
				draw_circle(c + Vector2(-4, 8) * u, 1.6 * u, Color(1, 1, 1, 0.6))
				draw_circle(c + Vector2(3, 2) * u, 1.0 * u, Color(1, 1, 1, 0.5))
				draw_circle(c + Vector2(0, 8) * u, 12 * u, Color(col, 0.12))
		"gem":
			# faceted magic stone
			var g: PackedVector2Array = P.call([[0, -14], [11, -5], [7, 12], [-7, 12], [-11, -5]])
			draw_colored_polygon(g, col.darkened(0.2))
			draw_colored_polygon(P.call([[0, -14], [5, -4], [0, 2], [-5, -4]]), col.lightened(0.35))
			draw_colored_polygon(P.call([[-11, -5], [-5, -4], [0, 2], [-7, 12]]), col)
			draw_colored_polygon(P.call([[11, -5], [5, -4], [0, 2], [7, 12]]), col.darkened(0.35))
			draw_polyline(g + PackedVector2Array([g[0]]), Color(1, 1, 1, 0.5 * col.a), 1.0)
			if not ghost:
				draw_circle(c + Vector2(-2, -8) * u, 1.3 * u, Color(1, 1, 1, 0.8))
		"orb":
			# elemental attribute stone: a glowing sphere in a claw setting
			draw_circle(c, 12 * u, Color(col, 0.2))
			draw_circle(c, 9 * u, col.darkened(0.25))
			draw_circle(c + Vector2(-1.5, -1.5) * u, 6.5 * u, col)
			draw_circle(c + Vector2(-3, -3.5) * u, 2.4 * u, col.lightened(0.6))
			for a in [0.6, 2.55, 4.6]:
				var d := Vector2(cos(a), sin(a))
				draw_line(c + d * 8 * u, c + d * 13 * u, gold, 2.2 * u)
		"rune":
			# helper stone: a carved tablet with a glowing rune
			var t: PackedVector2Array = P.call([[-9, -13], [9, -13], [12, 0], [9, 13], [-9, 13], [-12, 0]])
			draw_colored_polygon(t, Color(0.42, 0.4, 0.38, col.a))
			draw_polyline(t + PackedVector2Array([t[0]]), Color(0.2, 0.18, 0.16, col.a), 1.4)
			draw_line(c + Vector2(0, -8) * u, c + Vector2(0, 8) * u, col, 2.2 * u)
			draw_line(c + Vector2(-5, -3) * u, c + Vector2(5, 3) * u, col, 2.0 * u)
			draw_line(c + Vector2(-5, 3) * u, c + Vector2(5, -3) * u, col, 2.0 * u)
			if not ghost:
				draw_circle(c, 9 * u, Color(col, 0.15))
		"potion_hp", "potion_mp":
			var liquid := Color(0.85, 0.18, 0.15) if shape == "potion_hp" else Color(0.2, 0.45, 0.95)
			if ghost:
				liquid = col
			draw_circle(c + Vector2(0, 5) * u, 10 * u, Color(0.8, 0.85, 0.9, 0.35 * col.a + 0.1))
			draw_circle(c + Vector2(0, 6) * u, 8.5 * u, liquid)
			draw_rect(Rect2(c + Vector2(-3, -12) * u, Vector2(6, 8) * u), Color(0.8, 0.85, 0.9, 0.5))
			draw_rect(Rect2(c + Vector2(-3.5, -15) * u, Vector2(7, 3.5) * u), Color(0.5, 0.33, 0.18, col.a))
			draw_circle(c + Vector2(-3.5, 2.5) * u, 2.0 * u, Color(1, 1, 1, 0.55))
		"tusk":
			var pts := PackedVector2Array()
			for i in 13:
				var t := i / 12.0
				pts.append(c + Vector2(-10 + t * 18, 12 - sin(t * 2.6) * 22) * u)
			draw_polyline(pts, Color(0.92, 0.88, 0.76, col.a), 5.0 * u * 1.0)
			draw_polyline(pts.slice(0, 5), Color(0.7, 0.62, 0.48, col.a), 5.0 * u)
		"hide":
			var h: PackedVector2Array = P.call([[-13, -9], [-6, -13], [0, -10], [7, -13], [13, -8], [11, 0], [14, 9], [6, 13], [0, 10], [-7, 13], [-14, 8], [-11, 0]])
			draw_colored_polygon(h, Color(0.55, 0.38, 0.24, col.a))
			draw_polyline(h + PackedVector2Array([h[0]]), Color(0.3, 0.2, 0.12, col.a), 1.2)
		"coins":
			for i in 5:
				var cc := c + Vector2(-5 + (i % 3) * 5, 8 - i * 4.5) * u
				draw_set_transform(cc, 0, Vector2(1, 0.45))
				draw_circle(Vector2.ZERO, 9 * u, Color(0.55, 0.38, 0.12))
				draw_circle(Vector2(0, -2.2 * u), 9 * u, Color(0.98, 0.78, 0.3))
				draw_arc(Vector2(0, -2.2 * u), 6 * u, 0, TAU, 20, Color(0.8, 0.56, 0.16), 1.4 * u)
				draw_set_transform(Vector2.ZERO)
		"trophy":
			draw_colored_polygon(P.call([[-9, -12], [9, -12], [6, 2], [-6, 2]]), gold)
			draw_rect(Rect2(c + Vector2(-1.5, 2) * u, Vector2(3, 7) * u), gold)
			draw_rect(Rect2(c + Vector2(-7, 9) * u, Vector2(14, 3.5) * u), gold)
		"head":
			draw_arc(c + Vector2(0, 2) * u, 11 * u, PI, TAU, 24, col, 7 * u)
			draw_rect(Rect2(c + Vector2(-13, 2) * u, Vector2(26, 4) * u), col)
			draw_line(c + Vector2(0, -16) * u, c + Vector2(0, -9) * u, col, 2.0)
		"shoulders":
			for sx in [-1, 1]:
				draw_arc(c + Vector2(sx * 7, 4) * u, 8 * u, PI, TAU, 16, col, 6 * u)
		"hands":
			draw_colored_polygon(P.call([[-7, 15], [-7, 0], [-9, -6], [-6, -7], [-4, -2], [-4, -14], [-1, -14], [-1, -4], [0, -15], [3, -15], [3, -4], [4, -13], [7, -13], [7, 15]]), col)
		"legs":
			draw_colored_polygon(P.call([[-9, -14], [9, -14], [10, 15], [3, 15], [0, -4], [-3, 15], [-10, 15]]), col)
		"earring":
			draw_arc(c + Vector2(0, -8) * u, 4 * u, 0, TAU, 16, col, 2 * u)
			draw_line(c + Vector2(0, -4) * u, c + Vector2(0, 4) * u, col, 2.0)
			draw_circle(c + Vector2(0, 9) * u, 4.5 * u, col)
		"necklace":
			draw_arc(c + Vector2(0, -6) * u, 12 * u, 0.15 * PI, 0.85 * PI, 24, col, 2.2 * u)
			draw_circle(c + Vector2(0, 8) * u, 4 * u, col)
		_:
			draw_colored_polygon(P.call([[0, -12], [10, 0], [0, 12], [-10, 0]]), col)
	if count > 1:
		var f := get_theme_default_font()
		var txt := str(count)
		var fs := maxi(10, int(11 * u * 40.0 / 40.0))
		var w := f.get_string_size(txt, HORIZONTAL_ALIGNMENT_RIGHT, -1, fs).x
		draw_string_outline(f, Vector2(s.x - w - 3, s.y - 4), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 4, Color.BLACK)
		draw_string(f, Vector2(s.x - w - 3, s.y - 4), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(1, 0.95, 0.85))
