"""Project-original weapons and shields for the PC client (Blender, procedural).

Every model is exported as glTF with the grip at the origin and the blade / bow
pointing along +Y (Godot up), so the game can mount it on a hand bone.
Run: blender -b --factory-startup --python tools/pc/build_props.py
"""
import bpy, bmesh, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'weapons')


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, col, rough=0.5, metal=0.0, tex=None, emit=None):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = 2.0
    if tex:
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = tex
        m.node_tree.links.new(n.outputs['Color'], b.inputs['Base Color'])
    return m


def obj(name, bm, m, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = smooth
    return o


def loft(name, sections, m, smooth=False, cap=True):
    """Sections: list of (z, [(x, y), ...]) rings of equal length (Blender Z up)."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for x, y in pts] for z, pts in sections]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return obj(name, bm, m, smooth)


def circle(r, n=12, sx=1.0, sy=1.0):
    return [(math.cos(i / n * 2 * math.pi) * r * sx, math.sin(i / n * 2 * math.pi) * r * sy) for i in range(n)]


def blade(name, length, width, thick, tip, m, fuller=True):
    """Double-edged straight blade: diamond cross-section tapering to a point."""
    secs = []
    steps = 10
    for i in range(steps + 1):
        t = i / steps
        z = t * (length - tip)
        w = width * (1 - 0.18 * t)
        secs.append((z, [(w / 2, 0), (0, thick / 2), (-w / 2, 0), (0, -thick / 2)]))
    secs.append((length - tip * 0.5, [(width * 0.33, 0), (0, thick * 0.35), (-width * 0.33, 0), (0, -thick * 0.35)]))
    secs.append((length, [(0.001, 0), (0, 0.001), (-0.001, 0), (0, -0.001)]))
    return loft(name, secs, m)


def box(name, cx, cy, cz, sx, sy, sz, m):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x = cx + v.co.x * sx
        v.co.y = cy + v.co.y * sy
        v.co.z = cz + v.co.z * sz
    return obj(name, bm, m)


def cyl(name, z0, z1, r0, r1, m, n=12, sx=1.0):
    return loft(name, [(z0, circle(r0, n, sx)), (z1, circle(r1, n, sx))], m, True)


def export(name, objs):
    for o in bpy.data.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True)
    print('PROP', name, len(o.data.polygons), os.path.getsize(p))


def tex_png(name, fn, size=512):
    y, x = np.mgrid[0:size, 0:size] / size
    col = fn(x, y)
    img = bpy.data.images.new(name, size, size)
    px = np.concatenate([np.clip(col, 0, 1), np.ones((size, size, 1))], 2)[::-1].astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def disc_uv(o, r):
    me = o.data
    uv = me.uv_layers.new()
    for l in me.loops:
        v = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (0.5 + v.x / (2 * r), 0.5 + v.z / (2 * r))


# ------------------------------------------------------------------ weapons
def jian():
    reset()
    steel = mat('Steel', (0.78, 0.8, 0.83), 0.22, 1.0)
    bronze = mat('Bronze', (0.72, 0.5, 0.22), 0.35, 1.0)
    wrap = mat('SilkWrap', (0.08, 0.06, 0.06), 0.7)
    jade = mat('Jade', (0.18, 0.55, 0.38), 0.25)
    parts = [blade('b', 0.78, 0.042, 0.009, 0.08, steel)]
    for o in parts:
        o.location.z = 0.09
    parts.append(loft('guard', [(0.06, circle(0.05, 8, 1.0, 0.35)), (0.075, circle(0.065, 8, 1.0, 0.4)), (0.09, circle(0.03, 8, 1.0, 0.45))], bronze))
    parts.append(cyl('grip', -0.14, 0.06, 0.016, 0.015, wrap, 10, 1.25))
    parts.append(loft('pommel', [(-0.17, circle(0.012, 10)), (-0.155, circle(0.026, 10, 1.0, 0.6)), (-0.14, circle(0.018, 10))], bronze))
    tassel = cyl('tassel', -0.33, -0.18, 0.018, 0.006, jade, 8)
    parts.append(tassel)
    export('jian', parts)


def longsword():
    reset()
    steel = mat('Steel', (0.8, 0.81, 0.84), 0.25, 1.0)
    iron = mat('DarkIron', (0.3, 0.3, 0.32), 0.45, 1.0)
    leather = mat('Leather', (0.22, 0.13, 0.07), 0.75)
    b = blade('b', 0.95, 0.055, 0.011, 0.12, steel)
    b.location.z = 0.12
    parts = [b, box('cross', 0, 0, 0.11, 0.24, 0.028, 0.026, iron)]
    for s in (-1, 1):
        parts.append(loft('q%d' % s, [(0, circle(0.016, 8)), (0.03, circle(0.02, 8))], iron))
        parts[-1].rotation_euler = (0, math.pi / 2 * s, 0)
        parts[-1].location = (0.12 * s, 0, 0.11)
    parts.append(cyl('grip', -0.17, 0.1, 0.017, 0.016, leather, 10))
    parts.append(loft('pommel', [(-0.215, circle(0.012, 10)), (-0.195, circle(0.032, 10)), (-0.172, circle(0.014, 10))], iron, True))
    export('longsword', parts)


def bow():
    reset()
    wood = mat('BowWood', (0.42, 0.24, 0.1), 0.55)
    horn = mat('Horn', (0.1, 0.08, 0.06), 0.4)
    wrap = mat('Grip', (0.55, 0.1, 0.08), 0.7)
    stringm = mat('String', (0.85, 0.8, 0.7), 0.8)
    # recurve limb as a swept profile in the Y-Z plane (string on -Y)
    pts = []
    for i in range(25):
        t = i / 24 * 2 - 1
        z = t * 0.62
        y = 0.12 * (1 - t * t) - 0.06 * max(0, abs(t) - 0.8) / 0.2 * (1 if abs(t) > 0.8 else 0)
        pts.append((z, y))
    bm = bmesh.new()
    rings = []
    for k, (z, y) in enumerate(pts):
        t = abs(k / 24 * 2 - 1)
        w = 0.042 * (1 - 0.55 * t) + 0.01
        d = 0.03 * (1 - 0.5 * t) + 0.01
        rings.append([bm.verts.new((x * w, y + yy * d, z)) for x, yy in circle(0.5, 6)])
    for a, b2 in zip(rings, rings[1:]):
        for i in range(6):
            j = (i + 1) % 6
            bm.faces.new([a[i], a[j], b2[j], b2[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    limb = obj('limb', bm, wood, True)
    tips = []
    for s in (-1, 1):
        tips.append(cyl('tip', 0.58 * s - 0.04, 0.58 * s + 0.04, 0.009, 0.009, horn, 6))
    grip = cyl('grip', -0.07, 0.07, 0.024, 0.024, wrap, 10)
    grip.location.y = 0.12
    s = cyl('string', -0.6, 0.6, 0.004, 0.004, stringm, 4)
    s.location.y = -0.045
    parts = [limb, grip, s] + tips
    for o in parts:
        o.location.y -= 0.12            # grip at the origin
    export('bow', parts)


def shield_round():
    reset()
    face = tex_png('roundface', lambda x, y: _spiral_face(x, y))
    lac = mat('LacquerFace', (1, 1, 1), 0.3, 0.0, face)
    rim = mat('BronzeRim', (0.7, 0.5, 0.2), 0.35, 1.0)
    wood = mat('BackWood', (0.3, 0.2, 0.12), 0.8)
    r = 0.33
    secs = [(0.0, circle(r, 32)), (0.03, circle(r * 0.97, 32)), (0.07, circle(r * 0.6, 32)), (0.085, circle(0.08, 32)), (0.09, circle(0.001, 32))]
    f = loft('face', secs, lac, True)
    disc_uv(f, r)
    ring = cyl('rim', -0.005, 0.02, r + 0.012, r + 0.012, rim, 32)
    boss = loft('boss', [(0.08, circle(0.075, 16)), (0.11, circle(0.05, 16)), (0.12, circle(0.001, 16))], rim, True)
    back = cyl('back', -0.012, 0.0, r * 0.98, r * 0.98, wood, 32)
    handle = box('handle', 0, 0, -0.04, 0.03, 0.12, 0.025, wood)
    parts = [f, ring, boss, back, handle]
    for o in parts:                       # face outward along +X of the forearm: lay the disc in X-Z
        o.rotation_euler = (math.pi / 2, 0, 0)
    export('shield_round', parts)


def _spiral_face(x, y):
    cx, cy = x - 0.5, y - 0.5
    r = np.sqrt(cx * cx + cy * cy) + 1e-6
    a = np.arctan2(cy, cx)
    base = np.ones(x.shape + (3,)) * np.array([0.55, 0.08, 0.06])
    sp = (np.sin(a * 3 + r * 38) > 0.55) & (r > 0.12) & (r < 0.42)
    ring = (np.abs(r - 0.44) < 0.015) | (np.abs(r - 0.12) < 0.012)
    gold = np.array([0.85, 0.65, 0.25])
    m = (sp | ring)[..., None].astype(float)
    return base * (1 - m) + gold * m


def shield_kite():
    reset()
    face = tex_png('kiteface', lambda x, y: _chevron_face(x, y))
    paint = mat('KiteFace', (1, 1, 1), 0.45, 0.0, face)
    rim = mat('SteelRim', (0.7, 0.72, 0.75), 0.3, 1.0)
    wood = mat('BackWood', (0.3, 0.2, 0.12), 0.8)
    # kite outline in X-Z (Z up), bulged toward -Y
    outline = []
    for i in range(40):
        t = i / 40 * 2 * math.pi
        x = math.sin(t) * 0.26
        z = math.cos(t)
        z = 0.32 * z if z > 0 else 0.55 * z
        x *= (1 - max(0, -math.cos(t)) ** 1.6 * 0.85)
        outline.append((x, z))
    bm = bmesh.new()
    front, backv = [], []
    for x, z in outline:
        bulge = 0.06 * (1 - (x / 0.26) ** 2)
        front.append(bm.verts.new((x, -bulge, z)))
        backv.append(bm.verts.new((x, -bulge + 0.02, z)))
    c = bm.verts.new((0, -0.075, 0.0))
    for i in range(40):
        j = (i + 1) % 40
        bm.faces.new([c, front[j], front[i]])
        bm.faces.new([front[i], front[j], backv[j], backv[i]])
    bm.faces.new(backv)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    f = obj('face', bm, paint, True)
    me = f.data
    uv = me.uv_layers.new()
    for l in me.loops:
        v = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (0.5 + v.x / 0.6, (v.z + 0.55) / 0.9)
    boss = loft('boss', [(-0.08, circle(0.05, 12)), (-0.1, circle(0.03, 12)), (-0.105, circle(0.001, 12))], rim, True)
    boss.rotation_euler = (math.pi / 2, 0, 0)
    boss.location.y = 0.0
    handle = box('handle', 0, 0.04, 0, 0.12, 0.025, 0.03, wood)
    export('shield_kite', [f, boss, handle])


def _chevron_face(x, y):
    base = np.ones(x.shape + (3,)) * np.array([0.12, 0.22, 0.5])
    chev = (np.abs(np.abs(x - 0.5) * 1.1 - (y - 0.38)) < 0.06)
    border = (np.abs(x - 0.5) > 0.45) | (y > 0.95) | (y < 0.05)
    white = np.array([0.88, 0.86, 0.8])
    m = (chev | border)[..., None].astype(float)
    return base * (1 - m) + white * m


if __name__ == '__main__':
    jian()
    longsword()
    bow()
    shield_round()
    shield_kite()
