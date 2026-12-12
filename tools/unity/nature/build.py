"""Game-ready nature models from Poly Haven's CC0 scans.

    blender -b --factory-startup -P tools/unity/nature/build.py -- <scans dir> <out dir> [name ...]

Each scan (a glTF with 1k maps, one folder per asset, the alpha maps fetched
beside them) holds one model or several variants side by side.  Every variant
is set on its base, brought down to three levels of detail and written as
<model>.glb (objects <model>_lod0, _lod1, _lod2).  Rock and wood are reduced
as surfaces.  Plants are made of leaf cards, which do not survive that: their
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
    "fir_tree_01":            dict(kind="tree", wood=[8000, 2000, 900], leaf=[52000, 12000, 3000]),
}


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def tris_of(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def load(scans, name, pick, whole=False):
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


def thin(ob, keep, name, seed, big=0.30, round_to=None):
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
    grow = np.where(large, 1.0, (1.0 / max(keep, 1e-6)) ** 0.42 if keep < 1.0 else 1.0)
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
        a = thin(leaves, min(1.0, spec["leaf"][i] / have), "%s_l%d" % (model, i), 31 + i, big=9.0, round_to=crown)
        # twigs too thin to see at this level's distance go first, then the rest is reduced as a surface
        # (as the scan has them: its twigs are separate pieces until the seams are welded)
        kept = prune(wood, (0.012, 0.05, 0.11)[i], "%s_p%d" % (model, i))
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
    col = rgb[:, :, :3].copy()
    known = al > 0.5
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
    if not known.all():
        col[~known] = col[known].mean(axis=0)
    img = bpy.data.images.new("cut", w, h, alpha=True)
    img.alpha_mode = "STRAIGHT"
    px = np.concatenate([col, al[:, :, None]], axis=2).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = to
    img.file_format = "PNG"
    img.save()
    for i in (d, a, img):
        bpy.data.images.remove(i)


def build(scans, out, name):
    spec = SPECS[name]
    clear()
    stems, cut = maps(scans, name, out)
    made = {}
    for k, (letter, ob) in enumerate(load(scans, name, spec.get("pick"), spec["kind"] == "tree")):
        model = name + ("_" + letter if letter else "")
        full = tris_of(ob)
        if spec["kind"] == "tree":
            size = seat_tree(ob)
            slots = [i for i, m in enumerate(ob.data.materials) if stems.get(m.name.split(".")[0]) in cut]
            lods = tree_levels(ob, spec, model, slots)
        elif spec["kind"] == "plant":
            size = seat(ob, spec.get("sink", 0.0))
            lods = plant_levels(ob, spec, model, 7 + 13 * k)
        else:
            size = seat(ob, spec.get("sink", 0.0))
            lods = [reduce(ob, t, "%s_lod%d" % (model, i)) for i, t in enumerate(spec["tris"])]
        for o in bpy.context.scene.objects:
            o.select_set(o in lods)
        bpy.ops.export_scene.gltf(filepath=os.path.join(out, model + ".glb"), export_format="GLB", use_selection=True,
                                  export_image_format="NONE", export_tangents=True, export_yup=True, export_apply=True,
                                  export_animations=False, export_skins=False, export_morph=False)
        made[model] = dict(kind=spec["kind"], scan=name, size=[round(float(v), 3) for v in size], scan_tris=full,
                           tris=[tris_of(o) for o in lods], maps=stems, cut=cut)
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
    for n in names:
        table.update(build(scans, out, n))
        json.dump(table, open(path, "w"), indent=1, sort_keys=True)


main()
