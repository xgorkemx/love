"""Convert the downloaded CC0 model packs into game-ready GLB files.

    blender -b --factory-startup --python tools/blender/process_models.py [-- id ...]

Reads tools/assets/sources.json, takes each listed model from
tools/.cache/raw/ (fetched by tools/assets/fetch_models.py) and writes
public/assets/environment/<category>/<id>.glb plus a manifest.json.

Every GLB holds two meshes, "<id>_lod0" and "<id>_lod1" (a decimated copy for
distance), with the origin at the centre of the footprint on the ground and
+Z (glTF) as the model's front. Units are metres.

Two kinds of source:
  atlas  Kenney / KayKit low-poly kits coloured through a small palette
         texture. Each face is sampled from that palette and sorted by colour
         and slope into a surface class (stone, plaster, wood, roof, metal,
         cloth, foliage). The class becomes the material name and the palette
         colour is baked into COLOR_0; the game swaps the class for a Poly
         Haven PBR surface tinted by that colour, so the kit's colours stay
         and the faces gain real stone / wood / tile detail.
  pbr    Poly Haven photogrammetry models. Decimated to the triangle budget
         given in sources.json; their own PBR textures are kept, downsized
         and stored as WebP.
"""
import bpy, bmesh, json, math, os, sys, colorsys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RAW = os.path.join(ROOT, 'tools', '.cache', 'raw')
OUT = os.path.join(ROOT, 'public', 'assets', 'environment')
SRC = json.load(open(os.path.join(ROOT, 'tools', 'assets', 'sources.json')))
CLASSES = ['stone', 'plaster', 'wood', 'roof', 'paint', 'metal', 'cloth', 'foliage', 'water']


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_any(path):
    ext = path.rsplit('.', 1)[-1].lower()
    if ext in ('glb', 'gltf'):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == 'fbx':
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.wm.obj_import(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    for o in bpy.context.scene.objects:
        o.select_set(o.type == 'MESH')
    bpy.context.view_layer.objects.active = meshes[0]
    # bake parents / transforms, then join into one object
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.make_single_user(object=True, obdata=True)  # instanced meshes (e.g. a row of corn)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    for o in list(bpy.context.scene.objects):
        if o is not obj:
            bpy.data.objects.remove(o, do_unlink=True)
    return obj


def normalize(obj, scale=1.0, height=None):
    me = obj.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    lo, hi = co.min(0), co.max(0)
    if height:
        scale = height / max(1e-6, hi[2] - lo[2])
    co -= np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]], np.float32)
    co *= scale
    me.vertices.foreach_set('co', co.ravel())
    me.update()
    lo, hi = co.min(0), co.max(0)
    # Blender Z-up -> glTF: x, y(up)=z, depth=y
    return [round(float(hi[0] - lo[0]), 3), round(float(hi[2] - lo[2]), 3), round(float(hi[1] - lo[1]), 3)]


def tris(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)


def srgb_to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def atlas_image(obj):
    for slot in obj.material_slots:
        m = slot.material
        if m and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    return n.image
    return None


def classify(rgb, nz, kind, spread):
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    h *= 360
    sloped = 0.2 < nz < 0.97
    if spread > 0.2:
        # a face mapped across the whole palette is a water / glass sheet
        return 'water'
    if s < 0.16 or (s < 0.38 and 190 < h < 260 and v < 0.85):
        if v > 0.84:
            return 'plaster'
        if v < 0.2:
            return 'metal'
        return 'stone'
    if 70 < h < 175 and s > 0.3:
        return 'roof' if sloped and kind == 'building' and h > 130 else 'foliage'
    if 175 <= h < 205 and s > 0.25 and v > 0.7 and nz > 0.97:
        return 'water'
    if (h < 50 or h > 340) and s < 0.62:
        if v > 0.72 and s < 0.42:
            return 'plaster'
        return 'roof' if sloped and kind == 'building' and v > 0.45 and s > 0.45 else 'wood'
    if sloped:
        return 'roof'
    return 'paint' if kind == 'building' else 'cloth'


def material_colours(obj):
    """Per-loop colours from each face's material base colour (kits without a palette texture)."""
    me = obj.data
    base = []
    for slot in obj.material_slots:
        m = slot.material
        c = (0.8, 0.8, 0.8)
        if m and m.use_nodes:
            bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if bsdf:
                c = tuple(bsdf.inputs['Base Color'].default_value[:3])
        elif m:
            c = tuple(m.diffuse_color[:3])
        base.append(c)
    if not base:
        base = [(0.8, 0.8, 0.8)]
    lin = np.empty((len(me.loops), 3), np.float32)
    for p in me.polygons:
        lin[p.loop_start:p.loop_start + p.loop_total] = base[min(p.material_index, len(base) - 1)]
    return lin


def linear_to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0), 1 / 2.4) - 0.055)


def atlas_to_classes(obj, kind, plain=False, remap=None):
    img = atlas_image(obj)
    me = obj.data
    if img is None:
        loop_lin = material_colours(obj)
        loop_srgb = linear_to_srgb(loop_lin)
        uv = np.zeros((len(me.loops), 2), np.float32)
        return _classes_from(obj, kind, loop_lin, loop_srgb, uv, plain, remap)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[:, :, :3]
    if img.colorspace_settings.name.lower().startswith('srgb') or img.colorspace_settings.name == 'sRGB':
        lin = srgb_to_linear(px)
    else:
        lin = px
    srgb = px
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2) % 1.0
    xi = np.clip((uv[:, 0] * w).astype(int), 0, w - 1)
    yi = np.clip((uv[:, 1] * h).astype(int), 0, h - 1)
    loop_lin = lin[yi, xi]
    loop_srgb = srgb[yi, xi]
    return _classes_from(obj, kind, loop_lin, loop_srgb, uv, plain, remap)


def _classes_from(obj, kind, loop_lin, loop_srgb, uv, plain=False, remap=None):
    me = obj.data
    cols = np.ones((len(me.loops), 4), np.float32)
    cols[:, :3] = loop_lin

    me.materials.clear()
    mats = {}
    for c in CLASSES:
        m = bpy.data.materials.new(c)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Roughness'].default_value = 0.85
        if c == 'metal':
            bsdf.inputs['Metallic'].default_value = 0.8
            bsdf.inputs['Roughness'].default_value = 0.45
        vc = m.node_tree.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Color'
        m.node_tree.links.new(vc.outputs['Color'], bsdf.inputs['Base Color'])
        me.materials.append(m)
        mats[c] = len(me.materials) - 1

    used = set()
    idx = np.empty(len(me.polygons), np.int32)
    for p in me.polygons:
        sl = slice(p.loop_start, p.loop_start + p.loop_total)
        rgb = loop_srgb[sl].mean(0)
        spread = float((uv[sl].max(0) - uv[sl].min(0)).max())
        c = 'foliage' if plain else classify(rgb, p.normal.z, kind, spread)
        if remap:
            c = remap.get(c, remap.get('*', c))
        if c == 'water':
            cols[sl, :3] = (0.05, 0.16, 0.2)
        elif c in ('roof', 'paint', 'cloth'):
            # kit palettes are toy-bright: pull saturated colours towards grey
            # so they sit next to the photographic PBR surfaces
            lum = cols[sl, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            cols[sl, :3] = (cols[sl, :3] * 0.55 + lum[:, None] * 0.45) * 0.85
        idx[p.index] = mats[c]
        used.add(c)
    me.polygons.foreach_set('material_index', idx)
    attr = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    attr.data.foreach_set('color', cols.ravel())
    me.color_attributes.active_color = attr
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    # drop unused slots so the GLB only carries what it needs
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.material_slot_remove_unused()
    return sorted(used)


def shrink_textures(obj, size):
    seen = set()
    for slot in obj.material_slots:
        m = slot.material
        if not (m and m.use_nodes):
            continue
        for n in m.node_tree.nodes:
            if n.type == 'TEX_IMAGE' and n.image and n.image.name not in seen:
                seen.add(n.image.name)
                im = n.image
                if im.size[0] > size:
                    im.scale(size, size)
                # Re-create as a generated 8-bit RGBA image: the glTF WebP
                # writer cannot re-pack single-channel JPEG sources.
                w, h = im.size
                px = np.empty(w * h * 4, np.float32)
                im.pixels.foreach_get(px)
                new = bpy.data.images.new(im.name + '_w', w, h, alpha=False)
                new.colorspace_settings.name = im.colorspace_settings.name
                new.pixels.foreach_set(px)
                new.pack()
                im.user_remap(new)


def decimate(obj, ratio):
    if ratio >= 0.999:
        return
    if obj.data.shape_keys:
        obj.shape_key_clear()
    mod = obj.modifiers.new('dec', 'DECIMATE')
    mod.decimate_type = 'COLLAPSE'
    mod.ratio = max(0.01, ratio)
    mod.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)


def make_lod1(obj, mid, ratio):
    lod = obj.copy()
    lod.data = obj.data.copy()
    bpy.context.collection.objects.link(lod)
    decimate(lod, ratio)
    obj.name = obj.data.name = mid + '_lod0'
    lod.name = lod.data.name = mid + '_lod1'
    return lod


def export(path, webp_quality=80):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', export_image_format='WEBP',
        export_image_quality=webp_quality, export_vertex_color='ACTIVE',
        export_active_vertex_color_when_no_material=True,
        export_apply=True, export_yup=True, export_cameras=False,
        export_lights=False, export_animations=False, export_extras=False)


def process(m):
    pack = SRC['packs'][m['pack']]
    reset()
    if m['style'] == 'atlas':
        src = os.path.join(RAW, m['pack'], pack['root'], m['src'])
        obj = import_any(src)
        size = normalize(obj, m.get('scale', 1.0), m.get('height'))
        kind = 'building' if m['category'] in ('castles', 'buildings') else 'prop'
        classes = atlas_to_classes(obj, kind, m.get('plain', False), m.get('remap'))
        t0 = tris(obj)
        lod = make_lod1(obj, m['id'], 0.45 if t0 > 600 else 1.0)
    else:
        src = os.path.join(RAW, 'polyhaven', m['src'], m['src'] + '.gltf')
        obj = import_any(src)
        size = normalize(obj, 1.0, m.get('height'))
        t = tris(obj)
        decimate(obj, m.get('maxTris', 4000) / t)
        shrink_textures(obj, 1024 if m.get('maxTris', 0) >= 7000 else 512)
        classes = [s.material.name for s in obj.material_slots if s.material]
        lod = make_lod1(obj, m['id'], 0.3)
    t0, t1 = tris(obj), tris(lod)
    rel = '%s/%s.glb' % (m['category'], m['id'])
    out = os.path.join(OUT, rel)
    export(out)
    pk = SRC['packs'][m['pack']]
    return {
        'id': m['id'], 'file': rel, 'category': m['category'], 'style': m['style'],
        'size': size, 'tris': [t0, t1], 'materials': classes,
        'bytes': os.path.getsize(out),
        'source': pk['url'] if m['pack'] != 'polyhaven' else 'https://polyhaven.com/a/' + m['src'],
        'sourceFile': m['src'], 'author': pk['author'], 'pack': pk['title'],
        'license': pk['license'],
        # kit pieces kept in the library but not placed in the world are not loaded by the game
        'runtime': m.get('runtime', True),
    }


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    man_path = os.path.join(OUT, 'manifest.json')
    man = json.load(open(man_path)) if os.path.exists(man_path) else {'models': {}}
    man.setdefault('models', {})
    for m in SRC['models']:
        if argv and m['id'] not in argv:
            continue
        info = process(m)
        man['models'][m['id']] = {**man['models'].get(m['id'], {}), **info}
        print('MODEL %-18s %-9s size=%s tris=%s mats=%s %dKB' % (
            m['id'], m['category'], info['size'], info['tris'], ','.join(info['materials']), info['bytes'] // 1024))
    man['models'] = dict(sorted(man['models'].items()))
    with open(man_path, 'w') as f:
        json.dump(man, f, indent=1)


main()
