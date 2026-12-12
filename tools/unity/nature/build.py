"""Game-ready nature models from Poly Haven's CC0 scans.

    blender -b --factory-startup -P tools/unity/nature/build.py -- <scans dir> <out dir> [name ...]

Each scan (a glTF with 1k maps, one folder per asset, the alpha maps fetched
beside them) holds one model or several variants side by side.  Every variant
is set on its base, brought down to three levels of detail and written as
<model>.glb (objects <model>_lod0, _lod1, _lod2).  Rock and wood are reduced
as surfaces.  A tree's last level is two crossed cards with a picture of the
tree (<model>_far_diff.png; `--far [model ...]` makes those anew).  Plants are made of leaf cards, which do not survive that: their
lower levels keep a part of the cards and enlarge those, so the plant stays as
full.  The maps go beside the models: <stem>_diff.png (colour, with the leaf
shapes in its alpha where the scan has them) or _diff.jpg, _nor.jpg, _arm.jpg.
The scans themselves stay out of the repository; tools/assets/sources.json
lists where each comes from.
"""
import bpy, bmesh, sys, os, shutil, json, math
import numpy as np

# name: kind, sink = how far the base sinks into the ground (part of the height),
# pick = which of the scan's variants to take.
# rock / wood: tris = triangles per level.
# tree: the whole scan is one tree; its leaf cards are thinned and enlarged like a plant's, its wood reduced as a surface.
# plant: cap = most triangles of the first level, keep = part of the cards kept in the two lower ones.
SPECS = {
    "rock_07":                dict(kind="rock",  tris=[2200, 500, 120], sink=0.10),
    "rock_09":                dict(kind="rock",  tris=[2200, 500, 120], sink=0.10),
    "boulder_01":             dict(kind="rock",  tris=[3500, 900, 180], sink=0.06),
    "namaqualand_boulder_04": dict(kind="rock",  tris=[3500, 900, 180], sink=0.06),
    "dead_tree_trunk_02":     dict(kind="wood",  tris=[4000, 1000, 250], sink=0.04),
    "quiver_tree_02":         dict(kind="wood",  tris=[6000, 1500, 400], sink=0.0),
    "shrub_02":               dict(kind="plant", cap=9500, keep=[0.42, 0.14]),
    "shrub_03":               dict(kind="plant", cap=2400, keep=[0.40, 0.14], pick=["a", "b"]),
    "shrub_04":               dict(kind="plant", cap=7000, keep=[0.35, 0.12]),
    "wild_rooibos_bush":      dict(kind="plant", cap=7000, keep=[0.40, 0.14], pick=["a", "b", "c"]),
    "searsia_lucida":         dict(kind="plant", cap=14000, keep=[0.35, 0.10], pick=["a", "b", "c", "d"]),
    "fern_02":                dict(kind="plant", cap=2400, keep=[0.50, 0.20]),
    "weed_plant_02":          dict(kind="plant", cap=3000, keep=[0.40, 0.15], pick=["a", "b"]),
    "nettle_plant":           dict(kind="plant", cap=3500, keep=[0.40, 0.14], pick=["tall_a", "tall_b", "medium_a"]),
    "dandelion_01":           dict(kind="plant", cap=3200, keep=[0.40, 0.14], pick=["a", "c"]),
    "flower_gazania":         dict(kind="plant", cap=3600, keep=[0.45, 0.16], pick=["e", "f", "g", "h"]),
    "flower_ursinia":         dict(kind="plant", cap=4300, keep=[0.40, 0.14], pick=["a", "b", "c"]),
    # tree: wood = triangles of trunk and branches per level, leaf = triangles of leaf cards per level
    "island_tree_01":         dict(kind="tree", wood=[7000, 1800, 800], leaf=[42000, 10000, 2600]),
    "island_tree_02":         dict(kind="tree", wood=[7000, 1800, 800], leaf=[42000, 10000, 2600]),
    "tree_small_02":          dict(kind="tree", wood=[7000, 1800, 800], leaf=[42000, 10000, 2600]),
    "jacaranda_tree":         dict(kind="tree", wood=[9000, 2200, 900], leaf=[52000, 12000, 3000]),
    # three firs in one scan: each is a tree of its own
    "fir_tree_01":            dict(kind="tree", each=True, wood=[4500, 1300, 600], leaf=[30000, 8000, 2200]),
}


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def tris_of(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def load(scans, name, pick, whole=False, welded=True):
    """The scan's variants as mesh objects (letter, object), transforms applied.  With `whole`, the scan is
    one model in several parts (a tree): they are joined."""
    bpy.ops.import_scene.gltf(filepath=os.path.join(scans, name, name + ".gltf"))
    found = []
    meshes = sorted((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: o.name)
    for ob in meshes:
        world = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = world
        with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if whole:
        ob = meshes[0]
        if len(meshes) > 1:
            with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=meshes, selected_editable_objects=meshes):
                bpy.ops.object.join()
        return [("", ob)]
    for ob in meshes:
        letter = ob.name
        if letter.startswith(name):
            letter = letter[len(name):]
        letter = letter.replace("_LOD0", "").strip("_")
        if pick and letter not in pick:
            continue
        if welded:
            weld(ob)
        found.append((letter, ob))
    return found


def seat(ob, sink):
    n = len(ob.data.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lo, hi = co.min(axis=0), co.max(axis=0)
    co[:, 0] -= (lo[0] + hi[0]) * 0.5
    co[:, 1] -= (lo[1] + hi[1]) * 0.5
    co[:, 2] -= lo[2] + (hi[2] - lo[2]) * sink
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()
    return hi - lo


def reduce(ob, target, name):
    """A copy of the mesh brought down to about `target` triangles."""
    c = ob.copy()
    c.data = ob.data.copy()
    c.name = name
    bpy.context.scene.collection.objects.link(c)
    have = tris_of(c)
    if have > target:
        m = c.modifiers.new("d", "DECIMATE")
        m.decimate_type = "COLLAPSE"
        m.ratio = target / have
        m.use_collapse_triangulate = True
        with bpy.context.temp_override(object=c, active_object=c, selected_objects=[c]):
            bpy.ops.object.modifier_apply(modifier="d")
    for p in c.data.polygons:
        p.use_smooth = True
    return c


def islands(me):
    """Which connected piece each vertex belongs to (a label per vertex, 0..n-1) and the number of pieces."""
    nv = len(me.vertices)
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    lab = np.arange(nv, dtype=np.int64)
    while True:
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]])
        new = lab.copy()
        np.minimum.at(new, e[:, 0], m)
        np.minimum.at(new, e[:, 1], m)
        new = new[new]
        new = new[new]
        if np.array_equal(new, lab):
            break
        lab = new
    uniq, lab = np.unique(lab, return_inverse=True)
    return lab, len(uniq)


def arrays(me):
    """A triangle mesh as arrays: points, the point of each corner, the material of each face, the map place of each corner."""
    nv, nl, nq = len(me.vertices), len(me.loops), len(me.polygons)
    co = np.empty(nv * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    lv = np.empty(nl, dtype=np.int32)
    me.loops.foreach_get("vertex_index", lv)
    mat = np.empty(nq, dtype=np.int32)
    me.polygons.foreach_get("material_index", mat)
    uv = np.empty(nl * 2, dtype=np.float32)
    me.uv_layers.active.data.foreach_get("uv", uv)
    return co.reshape(-1, 3), lv.astype(np.int64), mat, uv.reshape(-1, 2)


def remesh(name, co, lv, mat, uv, keep_poly, materials, normals=None):
    """A new object from the faces chosen in `keep_poly` (triangles only)."""
    keep_loop = np.repeat(keep_poly, 3)
    used, lv2 = np.unique(lv[keep_loop], return_inverse=True)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(used))
    me.vertices.foreach_set("co", co[used].astype(np.float32).ravel())
    me.loops.add(len(lv2))
    me.loops.foreach_set("vertex_index", lv2.astype(np.int32))
    count = len(lv2) // 3
    me.polygons.add(count)
    me.polygons.foreach_set("loop_start", np.arange(0, count * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", mat[keep_poly].astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(count, dtype=bool))
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv[keep_loop].astype(np.float32).ravel())
    for m in materials:
        me.materials.append(m)
    me.update(calc_edges=True)
    me.validate()
    if normals is not None:
        me.normals_split_custom_set_from_vertices(normals[used].tolist())
    c = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(c)
    return c


def thin(ob, keep, name, seed, big=0.30, round_to=None, grow_by=0.42):
    """A copy with only `keep` of its small pieces (leaf cards), those enlarged to cover as much.
    Pieces larger than `big` of the whole (stems) stay as they are.  With `round_to` (a point), the
    cards are lit as parts of one rounded crown about it instead of each by its own flat side."""
    src = ob.data
    co, lv, mat, uv = arrays(src)
    lab, n = islands(src)
    # each piece: its middle and its size
    count = np.bincount(lab, minlength=n).astype(np.float64)
    mid = np.stack([np.bincount(lab, weights=co[:, k], minlength=n) / count for k in range(3)], axis=1)
    lo = np.full((n, 3), 1e9)
    hi = np.full((n, 3), -1e9)
    np.minimum.at(lo, lab, co)
    np.maximum.at(hi, lab, co)
    size = np.linalg.norm(hi - lo, axis=1)
    whole = float(np.linalg.norm(co.max(axis=0) - co.min(axis=0)))
    rng = np.random.default_rng(seed)
    large = size > whole * big                      # stems and trunks stay as they are
    chosen = large | (rng.random(n) < keep)
    grow = np.where(large, 1.0, (1.0 / max(keep, 1e-6)) ** grow_by if keep < 1.0 else 1.0)
    co2 = mid[lab] + (co - mid[lab]) * grow[lab][:, None]
    # the base of a grown piece stays where it was, so nothing lifts off the ground
    co2[:, 2] = np.maximum(co2[:, 2], np.minimum(co[:, 2], 0.0))
    normals = None
    if round_to is not None:
        nv = len(src.vertices)
        own = np.empty(nv * 3, dtype=np.float32)
        src.vertices.foreach_get("normal", own)
        own = own.reshape(-1, 3)
        out = mid[lab] - np.asarray(round_to)[None, :]
        out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-6)
        normals = out * 0.75 + own * 0.25
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-6)
    keep_poly = chosen[lab[lv[0::3]]]
    return remesh(name, co2, lv, mat, uv, keep_poly, src.materials, normals)


def prune(ob, least, name):
    """A copy without the pieces smaller than `least` of the whole."""
    co, lv, mat, uv = arrays(ob.data)
    lab, n = islands(ob.data)
    lo = np.full((n, 3), 1e9)
    hi = np.full((n, 3), -1e9)
    np.minimum.at(lo, lab, co)
    np.maximum.at(hi, lab, co)
    size = np.linalg.norm(hi - lo, axis=1)
    whole = float(np.linalg.norm(co.max(axis=0) - co.min(axis=0)))
    return remesh(name, co, lv, mat, uv, (size > whole * least)[lab[lv[0::3]]], ob.data.materials)


def weld(ob):
    # the scan's vertices are split along its seams; welded, the mesh can be reduced as one surface
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(ob.data)
    bm.free()


def tree_levels(ob, spec, model, cut_slots):
    """A tree's three levels: the wood reduced as a surface, the leaf cards fewer and larger, joined again."""
    co, lv, mat, uv = arrays(ob.data)
    leafy = np.isin(mat, cut_slots)
    leaves = remesh(model + "_leaves", co, lv, mat, uv, leafy, ob.data.materials)
    wood = remesh(model + "_wood", co, lv, mat, uv, ~leafy, ob.data.materials)
    have = tris_of(leaves)
    lco = co[np.unique(lv[np.repeat(leafy, 3)])]
    crown = lco.mean(axis=0)
    lods = []
    for i in range(3):
        a = thin(leaves, min(1.0, spec["leaf"][i] / have), "%s_l%d" % (model, i), 31 + i, big=9.0, round_to=crown, grow_by=0.5)
        # twigs too thin to see at this level's distance go first, then the rest is reduced as a surface
        # (as the scan has them: its twigs are separate pieces until the seams are welded)
        kept = prune(wood, (0.02, 0.05, 0.11)[i], "%s_p%d" % (model, i))
        weld(kept)
        b = reduce(kept, spec["wood"][i], "%s_w%d" % (model, i))
        print("   wood level", i, tris_of(wood), "->", tris_of(kept), "->", tris_of(b), flush=True)
        bpy.data.objects.remove(kept, do_unlink=True)
        with bpy.context.temp_override(object=b, active_object=b, selected_objects=[a, b], selected_editable_objects=[a, b]):
            bpy.ops.object.join()
        b.name = "%s_lod%d" % (model, i)
        lods.append(b)
    for o in (leaves, wood):
        bpy.data.objects.remove(o, do_unlink=True)
    return lods


def seat_tree(ob):
    """A tree stands on the foot of its trunk: the origin goes to the middle of the lowest wood."""
    n = len(ob.data.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lo, hi = co.min(axis=0), co.max(axis=0)
    foot = co[co[:, 2] < lo[2] + (hi[2] - lo[2]) * 0.02]
    co[:, 0] -= foot[:, 0].mean()
    co[:, 1] -= foot[:, 1].mean()
    co[:, 2] -= lo[2] + (hi[2] - lo[2]) * 0.004
    ob.data.vertices.foreach_set("co", co.ravel())
    ob.data.update()
    return hi - lo


def plant_levels(ob, spec, model, seed):
    """A plant's three levels: the scan itself (thinned if it is too heavy), then fewer and larger cards."""
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        m = ob.modifiers.new("t", "TRIANGULATE")
        bpy.ops.object.modifier_apply(modifier="t")
    have = tris_of(ob)
    first = min(1.0, spec["cap"] / have)
    lods = [thin(ob, first, model + "_lod0", seed)]
    for i, k in enumerate(spec["keep"]):
        lods.append(thin(ob, first * k, "%s_lod%d" % (model, i + 1), seed + 1 + i))
    return lods


def maps(scans, name, out):
    """The scan's maps, copied under short names; returns material name -> file stem (and which stems are cut out)."""
    from_dir = os.path.join(scans, name)
    g = json.load(open(os.path.join(from_dir, name + ".gltf")))
    stems, cut = {}, []
    for m in g.get("materials", []):
        pbr = m.get("pbrMetallicRoughness", {})
        def uri(slot):
            if slot is None:
                return None
            return g["images"][g["textures"][slot["index"]]["source"]]["uri"]
        diff = uri(pbr.get("baseColorTexture"))
        nor = uri(m.get("normalTexture"))
        arm = uri(pbr.get("metallicRoughnessTexture"))
        stem = os.path.basename(diff).replace("_diff_1k.jpg", "") if diff else m["name"]
        stems[m["name"]] = stem
        alpha = os.path.join(from_dir, "textures", stem + "_alpha_1k.png")
        for src, tag in ((nor, "nor"), (arm, "arm")):
            if src:
                shutil.copyfile(os.path.join(from_dir, src), os.path.join(out, stem + "_" + tag + ".jpg"))
        if diff and os.path.exists(alpha):
            cutout(os.path.join(from_dir, diff), alpha, os.path.join(out, stem + "_diff.png"))
            if stem not in cut:
                cut.append(stem)
        elif diff:
            shutil.copyfile(os.path.join(from_dir, diff), os.path.join(out, stem + "_diff.jpg"))
    return stems, cut


def spread(col, known):
    """Colour carried outwards from the pixels that have one, 24 steps far; the rest takes the average."""
    known = known.copy()
    for _ in range(24):
        if known.all():
            break
        acc = np.zeros_like(col)
        cnt = np.zeros(known.shape, dtype=np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.roll(known, (dy, dx), axis=(0, 1))
            acc += np.roll(col, (dy, dx), axis=(0, 1)) * k[:, :, None]
            cnt += k
        fill = (~known) & (cnt > 0)
        col[fill] = acc[fill] / cnt[fill][:, None]
        known = known | fill
    if known.any() and not known.all():
        col[~known] = col[known].mean(axis=0)
    return col


def save_rgba(px, to):
    h, w = px.shape[:2]
    img = bpy.data.images.new("cut", w, h, alpha=True)
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(px.astype(np.float32).ravel())
    img.filepath_raw = to
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def far_cards(src, model, out, stems, cut):
    """A tree for the far distance: two upright cards crossed, each with a picture of the tree taken from
    its side (colour without light, the crown's own shade in it).  Leaf cards thinned this far leave a
    skeleton; the picture keeps the tree whole for four triangles.  Writes <model>_far_diff.png."""
    sc = bpy.context.scene
    shot = src.copy()
    shot.data = src.data.copy()
    sc.collection.objects.link(shot)
    made = []
    for slot in shot.material_slots:
        stem = stems.get(slot.material.name.split(".")[0]) if slot.material else None
        if stem is None:
            continue
        m = bpy.data.materials.new("shot_" + stem)
        m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        tex = nt.nodes.new("ShaderNodeTexImage")
        png = os.path.join(out, stem + "_diff.png")
        tex.image = bpy.data.images.load(png if stem in cut else os.path.join(out, stem + "_diff.jpg"))
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.inputs["Distance"].default_value = max(src.dimensions) * 0.12
        ao.samples = 8
        shade = nt.nodes.new("ShaderNodeMath")
        shade.operation = "MULTIPLY_ADD"                # the crown's inside is darker, never black
        shade.inputs[1].default_value = 0.62
        shade.inputs[2].default_value = 0.38
        nt.links.new(ao.outputs["AO"], shade.inputs[0])
        mul = nt.nodes.new("ShaderNodeMixRGB")
        mul.blend_type = "MULTIPLY"
        mul.inputs["Fac"].default_value = 1.0
        nt.links.new(tex.outputs["Color"], mul.inputs["Color1"])
        nt.links.new(shade.outputs[0], mul.inputs["Color2"])
        em = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(mul.outputs["Color"], em.inputs["Color"])
        if stem in cut:
            clear_ = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix = nt.nodes.new("ShaderNodeMixShader")
            nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
            nt.links.new(clear_.outputs[0], mix.inputs[1])
            nt.links.new(em.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], o.inputs["Surface"])
        else:
            nt.links.new(em.outputs[0], o.inputs["Surface"])
        slot.material = m
        made.append(m)
    n = len(src.data.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    src.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    lo, hi = co.min(axis=0), co.max(axis=0)
    mid = (lo + hi) * 0.5
    wide = float(max(hi[0] - lo[0], hi[1] - lo[1])) * 1.03
    tall = float(hi[2] - lo[2]) * 1.03
    per = 512.0 / max(wide, tall)
    rx, ry = max(64, int(math.ceil(wide * per / 4.0)) * 4), max(64, int(math.ceil(tall * per / 4.0)) * 4)
    hidden = [o for o in sc.objects if o is not shot and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    cam = bpy.data.cameras.new("far")
    cam.type = "ORTHO"
    cam.ortho_scale = max(wide, tall)
    cam.clip_start, cam.clip_end = 0.01, max(wide, tall) * 4.0
    eye = bpy.data.objects.new("far", cam)
    sc.collection.objects.link(eye)
    sc.camera = eye
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.cycles.transparent_max_bounces = 48
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    views = []
    reach = max(wide, tall) * 1.5
    # from the front (the picture's right is +x) and from the right side (its right is +y)
    for k, (at, turn) in enumerate((((mid[0], mid[1] - reach, mid[2]), (math.pi / 2, 0, 0)),
                                    ((mid[0] + reach, mid[1], mid[2]), (math.pi / 2, 0, math.pi / 2)))):
        eye.location = at
        eye.rotation_euler = turn
        path = os.path.join(out, "_far%d.png" % k)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        px = np.empty(rx * ry * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(ry, rx, 4)
        a = px[:, :, 3]
        col = spread(px[:, :, :3].copy(), a > 0.5)
        views.append(np.concatenate([col, a[:, :, None]], axis=2))
        bpy.data.images.remove(img)
        os.remove(path)
    save_rgba(np.concatenate(views, axis=1), os.path.join(out, model + "_far_diff.png"))
    bpy.data.objects.remove(eye, do_unlink=True)
    bpy.data.objects.remove(shot, do_unlink=True)
    for m in made:
        bpy.data.materials.remove(m)
    for o in hidden:
        o.hide_render = False
    # the two cards, each lit as part of a rounded crown: the normals lean outwards and up
    x0, x1, y0, y1 = mid[0] - wide / 2, mid[0] + wide / 2, mid[1] - wide / 2, mid[1] + wide / 2
    z0, z1 = mid[2] - tall / 2, mid[2] + tall / 2
    pts = [(x0, mid[1], z0), (x1, mid[1], z0), (x1, mid[1], z1), (x0, mid[1], z1),
           (mid[0], y0, z0), (mid[0], y1, z0), (mid[0], y1, z1), (mid[0], y0, z1)]
    uvs = [(0.0, 0.0), (0.5, 0.0), (0.5, 1.0), (0.0, 1.0), (0.5, 0.0), (1.0, 0.0), (1.0, 1.0), (0.5, 1.0)]
    me = bpy.data.meshes.new(model + "_lod2")
    me.from_pydata(pts, [], [(0, 1, 2, 3), (4, 5, 6, 7)])
    layer = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            layer.data[li].uv = uvs[me.loops[li].vertex_index]
    normals = []
    for x, y, z in pts:
        v = np.array([(x - mid[0]) * 0.8 / (wide / 2), (y - mid[1]) * 0.8 / (wide / 2), 0.75])
        normals.append(tuple(v / np.linalg.norm(v)))
    for poly in me.polygons:
        poly.use_smooth = True
    me.normals_split_custom_set_from_vertices(normals)
    mat = bpy.data.materials.new(model + "_far")
    me.materials.append(mat)
    ob = bpy.data.objects.new(model + "_lod2", me)
    sc.collection.objects.link(ob)
    return ob


def cutout(diff, alpha, to):
    """Colour and leaf shape in one picture.  The colour is spread out past the shapes' edges first:
    the smaller copies of the picture (mip maps) average across them, and would darken every edge."""
    d = bpy.data.images.load(diff)
    a = bpy.data.images.load(alpha)
    w, h = d.size
    rgb = np.empty(w * h * 4, dtype=np.float32)
    d.pixels.foreach_get(rgb)
    rgb = rgb.reshape(h, w, 4)
    al = np.empty(a.size[0] * a.size[1] * 4, dtype=np.float32)
    a.pixels.foreach_get(al)
    al = al.reshape(a.size[1], a.size[0], 4)[:, :, 0]
    col = spread(rgb[:, :, :3].copy(), al > 0.5)
    save_rgba(np.concatenate([col, al[:, :, None]], axis=2), to)
    for i in (d, a):
        bpy.data.images.remove(i)


def write(lods, path):
    for o in bpy.context.scene.objects:
        o.select_set(o in lods)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_image_format="NONE", export_tangents=True, export_yup=True, export_apply=True,
                              export_animations=False, export_skins=False, export_morph=False)


def refar(out, table, model):
    """Make a finished tree's far cards anew from its written model (`--far`), without building the tree again."""
    e = table[model]
    clear()
    bpy.ops.import_scene.gltf(filepath=os.path.join(out, model + ".glb"))
    lods = [bpy.data.objects.get("%s_lod%d" % (model, i)) for i in range(3)]
    if lods[0] is None or lods[1] is None:
        raise RuntimeError(model + ": levels not found in its model")
    if lods[2] is not None:
        bpy.data.objects.remove(lods[2], do_unlink=True)
    cut = [c for c in e["cut"] if c != model + "_far"]
    lods[2] = far_cards(lods[0], model, out, e["maps"], cut)
    write(lods, os.path.join(out, model + ".glb"))
    e["tris"] = [tris_of(o) for o in lods]
    e["maps"] = dict(e["maps"], **{model + "_far": model + "_far"})
    e["cut"] = cut + [model + "_far"]
    print("@@", model, json.dumps(e)[:230], flush=True)


def build(scans, out, name):
    spec = SPECS[name]
    clear()
    stems, cut = maps(scans, name, out)
    made = {}
    tree = spec["kind"] == "tree"
    for k, (letter, ob) in enumerate(load(scans, name, spec.get("pick"), tree and not spec.get("each"), not tree)):
        # a rock or a log is one model under the scan's name, whatever its part is called
        model = name + ("_" + letter if letter and spec["kind"] in ("plant", "tree") else "")
        full = tris_of(ob)
        if spec["kind"] == "tree":
            size = seat_tree(ob)
            slots = [i for i, m in enumerate(ob.data.materials) if stems.get(m.name.split(".")[0]) in cut]
            lods = tree_levels(ob, spec, model, slots)
            # from far away the tree is two crossed pictures of itself
            bpy.data.objects.remove(lods[2], do_unlink=True)
            lods[2] = far_cards(lods[0], model, out, stems, cut)
        elif spec["kind"] == "plant":
            size = seat(ob, spec.get("sink", 0.0))
            lods = plant_levels(ob, spec, model, 7 + 13 * k)
        else:
            size = seat(ob, spec.get("sink", 0.0))
            lods = [reduce(ob, t, "%s_lod%d" % (model, i)) for i, t in enumerate(spec["tris"])]
        write(lods, os.path.join(out, model + ".glb"))
        made[model] = dict(kind=spec["kind"], scan=name, size=[round(float(v), 3) for v in size], scan_tris=full,
                           tris=[tris_of(o) for o in lods], maps=stems, cut=cut)
        if tree:
            made[model]["maps"] = dict(stems, **{model + "_far": model + "_far"})
            made[model]["cut"] = cut + [model + "_far"]
        print("@@", model, json.dumps(made[model])[:230], flush=True)
        for o in lods:
            bpy.data.objects.remove(o, do_unlink=True)
    return made


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    scans, out, names = args[0], args[1], args[2:] or list(SPECS)
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "nature.json")
    table = json.load(open(path)) if os.path.exists(path) else {}
    if "--far" in names:
        for n in [k for k in names if k != "--far"] or [k for k, v in table.items() if v["kind"] == "tree"]:
            refar(out, table, n)
            json.dump(table, open(path, "w"), indent=1, sort_keys=True)
        return
    for n in names:
        made = build(scans, out, n)
        for old in [k for k, v in table.items() if v.get("scan") == n and k not in made]:
            del table[old]                      # a model this scan no longer makes
            if os.path.exists(os.path.join(out, old + ".glb")):
                os.remove(os.path.join(out, old + ".glb"))
        table.update(made)
        json.dump(table, open(path, "w"), indent=1, sort_keys=True)


main()
