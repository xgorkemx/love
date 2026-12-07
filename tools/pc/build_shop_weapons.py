"""The weaponsmith's own weapons: one line per class at Lv 1, 8 and 20 (Blender, procedural).

  Blade Warden (jian + round shield)
    Lv 1  Bamboo Grove Jian      Rattan Shield
    Lv 8  Azure Cloud Jian       Tiger Ward Shield
    Lv 20 Crimson Phoenix Jian   Jade Dragon Shield
  Iron Knight (longsword + kite shield)
    Lv 1  Militia Arming Sword   Oak Heater
    Lv 8  Knight-Captain's Sword Lion Kite
    Lv 20 Dawnbreaker Claymore   Aegis of Dawn
  Wind Archer (bow)
    Lv 1  Hunter's Shortbow
    Lv 8  Horn Recurve
    Lv 20 Moonwing Bow

Same conventions as tools/pc/build_props.py: the grip is at the origin and the
blade / bow points along +Z (Godot +Y); blades are flat in X (thin along Y);
shields face -Y (Godot +Z) with the handle behind. All shapes and the painted
shield faces are made here (project-original).
Run: blender -b --factory-startup --python tools/pc/build_shop_weapons.py [-- names]
Output: pc/assets/weapons/shop/<name>.glb
"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'weapons', 'shop')
TAU = 2 * math.pi


# ------------------------------------------------------------------ basics
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, col, rough=0.5, metal=0.0, tex=None, emit=None, emit_k=2.0):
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
        b.inputs['Emission Strength'].default_value = emit_k
    if tex:
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = tex
        m.node_tree.links.new(n.outputs['Color'], b.inputs['Base Color'])
    return m


def obj(name, bm, m, smooth=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = smooth
    return o


def circle(r, n=12, sx=1.0, sy=1.0, a0=0.0):
    return [(math.cos(a0 + i / n * TAU) * r * sx, math.sin(a0 + i / n * TAU) * r * sy) for i in range(n)]


def loft(name, sections, m, smooth=False, cap=True):
    """sections: (z, [(x, y), ...]) rings of equal length along Z."""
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
    return obj(name, bm, m, smooth)


def cyl(name, z0, z1, r0, r1, m, n=12, sx=1.0, sy=1.0):
    return loft(name, [(z0, circle(r0, n, sx, sy)), (z1, circle(r1, n, sx, sy))], m, True)


def tube(name, pts, radii, m, n=8, smooth=True, flat=1.0, cap=True):
    """A tube along 3D points (parallel-transported rings). flat < 1 squashes it
    across the path's normal (a ribbon)."""
    pts = [Vector(p) for p in pts]
    if isinstance(radii, (int, float)):
        radii = [radii] * len(pts)
    bm = bmesh.new()
    rings = []
    t_prev = (pts[1] - pts[0]).normalized()
    ref = Vector((0, 1, 0)) if abs(t_prev.y) < 0.9 else Vector((1, 0, 0))
    u = t_prev.cross(ref).normalized()
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u).normalized()
        r = radii[i]
        rings.append([bm.verts.new(p + u * math.cos(a) * r + v * math.sin(a) * r * flat) for a in (k / n * TAU for k in range(n))])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new([a[k], a[j], b[j], b[k]])
    if cap:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    return obj(name, bm, m, smooth)


def plate(name, outline, thick, m, y=0.0, bevel=0.0):
    """A flat plate from a 2D outline in the X-Z plane, `thick` deep along Y."""
    bm = bmesh.new()
    f = [bm.verts.new((x, y - thick / 2, z)) for x, z in outline]
    b = [bm.verts.new((x * (1 - bevel), y + thick / 2, z * (1 - bevel) if bevel else z)) for x, z in outline]
    n = len(outline)
    bm.faces.new(f)
    bm.faces.new(list(reversed(b)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([f[i], b[i], b[j], f[j]])
    bmesh.ops.triangulate(bm, faces=[fc for fc in bm.faces if len(fc.verts) > 4])
    return obj(name, bm, m, False)


def place(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=None):
    o.location = loc
    o.rotation_euler = rot
    if scale:
        o.scale = scale
    return o


def sphere(name, r, m, loc, n=10, sz=1.0):
    secs = []
    for i in range(1, n):
        a = i / n * math.pi
        secs.append((-math.cos(a) * r * sz, circle(math.sin(a) * r, n)))
    secs = [(-r * sz, circle(0.0005, n))] + secs + [(r * sz, circle(0.0005, n))]
    return place(loft(name, secs, m, True), loc)


def tex_png(name, fn, size=512):
    y, x = np.mgrid[0:size, 0:size] / size
    col = fn(x, y)
    img = bpy.data.images.new(name, size, size)
    px = np.concatenate([np.clip(col, 0, 1), np.ones((size, size, 1))], 2).astype(np.float32)   # row 0 = v 0 (bottom)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def planar_uv(o, x0, x1, z0, z1):
    me = o.data
    uv = me.uv_layers.new()
    mw = o.matrix_world
    for l in me.loops:
        v = mw @ me.vertices[l.vertex_index].co
        uv.data[l.index].uv = ((v.x - x0) / (x1 - x0), (v.z - z0) / (z1 - z0))


def export(name, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True)
    co = [v.co for v in o.data.vertices]
    print('WEAPON', name, len(o.data.polygons), 'tris~', 'size', [round(max(c[i] for c in co) - min(c[i] for c in co), 2) for i in range(3)])


# ------------------------------------------------------------------ blade helpers
def hexsec(w, th, cx=0.0):
    """Flattened hexagon: a blade with bevelled edges and a flat."""
    return [(cx + w / 2, 0), (cx + w * 0.28, th / 2), (cx - w * 0.28, th / 2), (cx - w / 2, 0), (cx - w * 0.28, -th / 2), (cx + w * 0.28, -th / 2)]


def blade(name, length, width_fn, th, m, steps=24, cx_fn=None, tip=0.1, th_fn=None):
    """width_fn(t) / cx_fn(t) / th_fn(t) for t in 0..1 along the blade up to the tip."""
    secs = []
    body = length - tip
    for i in range(steps + 1):
        t = i / steps
        cx = cx_fn(t) if cx_fn else 0.0
        secs.append((t * body, hexsec(width_fn(t), th * (th_fn(t) if th_fn else 1.0), cx)))
    cx1 = cx_fn(1.0) if cx_fn else 0.0
    for k, f in ((0.55, 0.55), (0.85, 0.22)):
        secs.append((body + tip * k, hexsec(width_fn(1.0) * f, th * (0.6 if f > 0.3 else 0.35), cx1 * (1 - k * 0.6))))
    secs.append((length, hexsec(0.002, 0.001, cx1 * 0.3)))
    return loft(name, secs, m)


def inlay(name, z0, z1, w_fn, m, th, cx_fn=None, steps=12):
    """A thin strip just proud of both faces of a blade (fuller / gold inlay)."""
    parts = []
    for s in (-1, 1):
        secs = []
        for i in range(steps + 1):
            t = i / steps
            z = z0 + (z1 - z0) * t
            w = w_fn(t)
            cx = cx_fn(t) if cx_fn else 0.0
            y = s * (th / 2 + 0.0006)
            secs.append((z, [(cx + w / 2, y), (cx - w / 2, y), (cx - w / 2, y - s * 0.0012), (cx + w / 2, y - s * 0.0012)]))
        parts.append(loft(name + str(s), secs, m))
    return parts


def wrapped_grip(name, z0, z1, r, m1, m2, turns=7, n=10, sx=1.15):
    """A grip with raised diagonal cord wraps."""
    parts = [cyl(name, z0, z1, r, r * 0.96, m1, n, sx)]
    for k in range(turns):
        z = z0 + (k + 0.5) / turns * (z1 - z0)
        parts.append(place(cyl(name + 'w%d' % k, -0.006, 0.006, r * 1.12, r * 1.12, m2, n, sx), (0, 0, z), (0.35, 0, 0)))
    return parts


def tassel(name, top, length, m, cord=None):
    x, y, z = top
    parts = [tube(name + 'c', [(x, y, z), (x + 0.01, y, z - 0.05), (x + 0.015, y, z - 0.09)], 0.004, cord or m, 6)]
    zt = z - 0.09
    parts.append(sphere(name + 'k', 0.014, cord or m, (x + 0.015, y, zt - 0.005), 8))
    for k in range(7):
        a = k / 7 * TAU
        parts.append(tube(name + str(k), [(x + 0.015, y, zt), (x + 0.015 + math.cos(a) * 0.012, y + math.sin(a) * 0.012, zt - length * 0.5),
                                          (x + 0.015 + math.cos(a) * 0.02, y + math.sin(a) * 0.02, zt - length)], [0.006, 0.005, 0.002], m, 5))
    return parts


# ================================================================== BLADE WARDEN: JIANS
def jian_bamboo():
    """Lv 1: a plain, well-made starter jian; bamboo-segment grip, carved
    wooden cloud guard, red silk tassel."""
    reset()
    steel = mat('Steel', (0.74, 0.76, 0.79), 0.28, 1.0)
    bamboo = mat('Bamboo', (0.55, 0.52, 0.22), 0.55)
    node_m = mat('BambooNode', (0.35, 0.3, 0.12), 0.6)
    wood = mat('GuardWood', (0.33, 0.18, 0.08), 0.6)
    silk = mat('RedSilk', (0.6, 0.06, 0.05), 0.7)
    parts = [place(blade('b', 0.74, lambda t: 0.04 * (1 - 0.15 * t), 0.008, steel), (0, 0, 0.085))]
    parts += inlay('ridge', 0.1, 0.7, lambda t: 0.004, steel, 0.008)
    # cloud guard: a lens with two curled ends
    parts.append(loft('guard', [(0.055, circle(0.042, 12, 1.0, 0.32)), (0.07, circle(0.058, 12, 1.0, 0.38)), (0.085, circle(0.03, 12, 1.0, 0.4))], wood, True))
    for s in (-1, 1):
        parts.append(tube('curl%d' % s, [(s * 0.05, 0, 0.07), (s * 0.068, 0, 0.078), (s * 0.072, 0, 0.09), (s * 0.062, 0, 0.096), (s * 0.055, 0, 0.088)], 0.007, wood, 6))
    # bamboo grip: three segments with nodes
    parts.append(cyl('grip', -0.15, 0.055, 0.017, 0.016, bamboo, 10))
    for z in (-0.15, -0.08, -0.01, 0.05):
        parts.append(place(cyl('node', -0.005, 0.005, 0.0195, 0.0195, node_m, 10), (0, 0, z)))
    parts.append(loft('pommel', [(-0.175, circle(0.012, 10)), (-0.165, circle(0.022, 10)), (-0.152, circle(0.017, 10))], wood, True))
    parts += tassel('t', (0, 0, -0.178), 0.12, silk)
    export('blade_1', parts)


def jian_azure():
    """Lv 8: blued blade with a gold cloud inlay, ruyi-cloud gilt guard, white
    ray-skin grip with blue cord, jade pommel ring, blue tassel."""
    reset()
    blue = mat('BluedSteel', (0.14, 0.3, 0.72), 0.18, 1.0)
    edge = mat('EdgeSteel', (0.85, 0.87, 0.9), 0.15, 1.0)
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.25, 1.0)
    ray = mat('RaySkin', (0.88, 0.86, 0.78), 0.6)
    cord = mat('BlueCord', (0.06, 0.16, 0.45), 0.6)
    jade = mat('Jade', (0.25, 0.62, 0.45), 0.2, 0.0, None, (0.05, 0.2, 0.12), 0.6)
    L = 0.8
    parts = [place(blade('b', L, lambda t: 0.042 * (1 - 0.12 * t), 0.009, blue), (0, 0, 0.09))]
    # bright edges: a slightly wider, thinner blade just behind the blue one
    parts.append(place(blade('e', L + 0.004, lambda t: 0.046 * (1 - 0.12 * t), 0.004, edge), (0, 0, 0.088)))
    # gold cloud scroll inlay: a sine line up the flat
    parts += inlay('cloud', 0.13, 0.5, lambda t: 0.003, gold, 0.009, lambda t: 0.009 * math.sin(t * TAU * 2.5))
    parts += inlay('stem', 0.5, 0.8, lambda t: 0.003 * (1 - t), gold, 0.009)
    # ruyi guard: three lobes each side
    parts.append(loft('guard', [(0.06, circle(0.05, 16, 1.0, 0.36)), (0.074, circle(0.068, 16, 1.0, 0.4)), (0.09, circle(0.034, 16, 1.0, 0.42))], gold, True))
    for s in (-1, 1):
        for k, (dx, dz, r) in enumerate(((0.07, 0.085, 0.017), (0.082, 0.07, 0.014), (0.064, 0.06, 0.012))):
            parts.append(sphere('lobe', r, gold, (s * dx, 0, dz), 8, 0.7))
    parts += wrapped_grip('grip', -0.16, 0.06, 0.017, ray, cord, 8)
    parts.append(loft('ferrule', [(-0.17, circle(0.019, 12)), (-0.16, circle(0.02, 12))], gold, True))
    # jade ring pommel
    ring = []
    for k in range(17):
        a = k / 16 * TAU
        ring.append((math.cos(a) * 0.028, 0, -0.2 + math.sin(a) * 0.028))
    parts.append(tube('jade', ring, 0.009, jade, 8, cap=False))
    cordm = mat('BlueTassel', (0.1, 0.3, 0.75), 0.6)
    parts += tassel('t', (0, 0, -0.23), 0.14, cordm, gold)
    export('blade_2', parts)


def jian_phoenix():
    """Lv 20: a flame-waved blade of crimson-gold damascus, a phoenix guard
    whose wings sweep up along the blade, a red lacquer and gold grip, a
    ruby pommel and a fire tassel."""
    reset()
    crimson = mat('CrimsonSteel', (0.6, 0.12, 0.08), 0.22, 1.0)
    edge = mat('GoldEdge', (1.0, 0.78, 0.35), 0.18, 1.0)
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.22, 1.0)
    lac = mat('RedLacquer', (0.45, 0.03, 0.02), 0.25)
    ruby = mat('Ruby', (0.75, 0.02, 0.05), 0.1, 0.0, None, (0.9, 0.05, 0.05), 1.5)
    flame = mat('FlameSilk', (1.0, 0.35, 0.05), 0.5, 0.0, None, (0.9, 0.25, 0.02), 0.8)
    L = 0.86
    wave = lambda t: 0.048 * (1 - 0.2 * t) * (1 + 0.16 * math.sin(t * TAU * 3.5))
    parts = [place(blade('b', L, wave, 0.009, crimson, 40), (0, 0, 0.1))]
    parts.append(place(blade('e', L + 0.006, lambda t: wave(t) + 0.005, 0.004, edge, 40), (0, 0, 0.098)))
    parts += inlay('spine', 0.14, 0.82, lambda t: 0.004 * (1 - 0.5 * t), gold, 0.009)
    # phoenix guard: a body and two swept wings rising along the blade
    parts.append(loft('body', [(0.06, circle(0.03, 12, 1.0, 0.5)), (0.085, circle(0.05, 12, 1.0, 0.55)), (0.105, circle(0.025, 12, 1.0, 0.6))], gold, True))
    for s in (-1, 1):
        wing = [(s * 0.02, 0.07), (s * 0.075, 0.07), (s * 0.11, 0.1), (s * 0.12, 0.15), (s * 0.095, 0.13), (s * 0.1, 0.19), (s * 0.075, 0.16),
                (s * 0.07, 0.215), (s * 0.05, 0.17), (s * 0.035, 0.12), (s * 0.02, 0.1)]
        parts.append(plate('wing%d' % s, wing if s > 0 else wing[::-1], 0.008, gold))
        for k in range(3):
            parts.append(plate('feather%d%d' % (s, k), [(s * (0.03 + k * 0.02), 0.08 + k * 0.012), (s * (0.07 + k * 0.012), 0.11 + k * 0.03),
                                                        (s * (0.035 + k * 0.02), 0.095 + k * 0.012)][:: (1 if s > 0 else -1)], 0.011, ruby if k == 1 else gold))
    parts.append(sphere('eye', 0.012, ruby, (0, -0.016, 0.085), 8))
    parts.append(sphere('eye2', 0.012, ruby, (0, 0.016, 0.085), 8))
    parts += wrapped_grip('grip', -0.18, 0.06, 0.018, lac, gold, 9, 12, 1.2)
    parts.append(loft('pommel', [(-0.235, circle(0.004, 12)), (-0.225, circle(0.022, 12)), (-0.205, circle(0.03, 12)), (-0.185, circle(0.02, 12))], gold, True))
    parts.append(sphere('ruby', 0.016, ruby, (0, -0.022, -0.208), 10))
    parts.append(sphere('ruby2', 0.016, ruby, (0, 0.022, -0.208), 10))
    parts += tassel('t', (0, 0, -0.238), 0.17, flame, gold)
    export('blade_3', parts)


# ================================================================== BLADE WARDEN: ROUND SHIELDS
def round_shield(name, r, face_img, face_m_args, rim_m, boss_m, profile, extra=None):
    face = mat(name + 'Face', (1, 1, 1), *face_m_args, face_img)
    secs = [(z, circle(r * k, 40)) for z, k in profile]
    f = loft('face', secs, face, True)
    me = f.data
    uv = me.uv_layers.new()
    for l in me.loops:
        v = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (0.5 + v.x / (2 * r), 0.5 + v.y / (2 * r))
    parts = [f]
    back = mat('ShieldBack', (0.25, 0.16, 0.09), 0.8)
    parts.append(cyl('back', -0.014, 0.0, r * 0.985, r * 0.985, back, 40))
    parts.append(place(cyl('handle', -0.06, 0.06, 0.012, 0.012, back, 8), (0, 0, -0.04), (0, math.pi / 2, 0)))
    if extra:
        parts += extra
    R = Matrix.Rotation(math.pi / 2, 4, 'X')
    bpy.context.view_layer.update()
    for o in parts:          # lay the disc (and everything placed on it) in X-Z, facing -Y
        o.matrix_world = R @ o.matrix_world
    return parts


def _rattan(x, y):
    cx, cy = x - 0.5, y - 0.5
    r = np.sqrt(cx * cx + cy * cy) + 1e-6
    a = np.arctan2(cy, cx)
    coil = r * 70 + a / TAU                      # one continuous coiled cane
    row = 0.5 + 0.5 * np.cos(coil * TAU)
    stitch = (np.abs(np.sin(a * 36 + np.floor(coil) * 0.9)) < 0.18) & (row > 0.35)
    base = np.array([0.66, 0.5, 0.26]) * (0.62 + 0.38 * row[..., None])
    base = np.where(stitch[..., None], np.array([0.42, 0.26, 0.12]), base)
    band = (np.abs(r - 0.3) < 0.018) | (np.abs(r - 0.44) < 0.012)
    return np.where(band[..., None], np.array([0.5, 0.12, 0.08]), base)


def _tiger(x, y):
    cx, cy = (x - 0.5) * 2, (y - 0.5) * 2
    r = np.sqrt(cx * cx + cy * cy)
    red = np.array([0.5, 0.05, 0.04])
    orange = np.array([0.92, 0.52, 0.12])
    black = np.array([0.05, 0.04, 0.04])
    white = np.array([0.95, 0.92, 0.85])
    gold = np.array([0.95, 0.72, 0.25])
    col = np.ones(x.shape + (3,)) * red
    # wide fierce head
    head = (cx * cx / 0.62 + (cy + 0.02) ** 2 / 0.5) < 1.0
    col = np.where(head[..., None], orange, col)
    for s_ in (-1, 1):
        ear = (((cx - s_ * 0.6) ** 2 + (cy - 0.6) ** 2) < 0.045)
        col = np.where(ear[..., None], orange, col)
        inner = (((cx - s_ * 0.6) ** 2 + (cy - 0.6) ** 2) < 0.018)
        col = np.where(inner[..., None], black, col)
        # cheek stripes sweeping back
        for k in range(4):
            st = (np.abs(cy - 0.1 + k * 0.13 - (s_ * cx - 0.3) * 0.55) < 0.026) & (s_ * cx > 0.38 + k * 0.02) & (s_ * cx < 0.8)
            col = np.where(st[..., None], black, col)
        # slanted angry eyes with a black brow
        ex, ey = cx - s_ * 0.3, cy - 0.12
        u = ex * 0.95 + s_ * ey * 0.3
        v = ey - s_ * ex * 0.35
        eye = (u * u / 0.028 + v * v / 0.004) < 1.0
        col = np.where(eye[..., None], gold * 1.05, col)
        pupil = (u * u / 0.0016 + v * v / 0.0035) < 1.0
        col = np.where(pupil[..., None], black, col)
        brow = (np.abs(v - 0.075) < 0.022) & (np.abs(u) < 0.2)
        col = np.where(brow[..., None], black, col)
    # the 王 mark on the forehead
    wang = ((np.abs(cy - 0.36) < 0.022) | (np.abs(cy - 0.46) < 0.022) | (np.abs(cy - 0.56) < 0.022)) & (np.abs(cx) < 0.12)
    wang |= (np.abs(cx) < 0.022) & (cy > 0.34) & (cy < 0.58)
    col = np.where(wang[..., None], black, col)
    # muzzle, nose, mouth and fangs
    muzzle = (cx * cx / 0.1 + (cy + 0.3) ** 2 / 0.05) < 1.0
    col = np.where(muzzle[..., None], white, col)
    nose = (cx * cx / 0.012 + (cy + 0.12) ** 2 / 0.006) < 1.0
    col = np.where(nose[..., None], black, col)
    mouth = (np.abs(cy + 0.36 - 0.5 * cx * cx) < 0.02) & (np.abs(cx) < 0.26)
    col = np.where(mouth[..., None], black, col)
    for s_ in (-1, 1):
        fang = (cy < -0.37) & (cy > -0.52) & (np.abs(cx - s_ * 0.13) < 0.035 * (cy + 0.52) / 0.15)
        col = np.where(fang[..., None], white, col)
    rim = ((r > 0.88) & (r < 0.94))[..., None]
    return np.where(rim, gold, col)


def _dragon(x, y):
    """Jade dragon scales: rows of overlapping scales round a pearl, each scale
    with a gold edge, inside a ring of gold clouds."""
    cx, cy = (x - 0.5) * 2, (y - 0.5) * 2
    r = np.sqrt(cx * cx + cy * cy) + 1e-6
    a = np.arctan2(cy, cx)
    row = np.floor(r * 9)
    ang_n = 10 + row * 6
    sa = (a / TAU * ang_n + row * 0.5) % 1.0 - 0.5
    sr = r * 9 - row
    d = np.sqrt((sa * 1.6) ** 2 + (1 - sr) ** 2 * 1.2)        # distance from each scale's centre
    jade = np.array([0.1, 0.42, 0.28]) * (0.7 + 0.45 * (1 - np.clip(d, 0, 1)))[..., None]
    edge = (d > 0.72) & (d < 0.86)
    col = np.where(edge[..., None], np.array([0.95, 0.74, 0.3]), jade)
    pearl = r < 0.12
    col = np.where(pearl[..., None], np.array([0.95, 0.93, 0.86]), col)
    cloud = (r > 0.86) & ((r < 0.9) | ((np.cos(a * 12) * 0.05 + 0.95 > r) & (r > 0.9)))
    return np.where(cloud[..., None], np.array([0.98, 0.76, 0.32]), col)


def shield_rattan():
    reset()
    img = tex_png('rattan', _rattan)
    bronze = mat('Bronze', (0.62, 0.42, 0.18), 0.4, 1.0)
    r = 0.3
    extra = [cyl('rim', -0.006, 0.022, r + 0.008, r + 0.008, mat('RimCane', (0.42, 0.28, 0.12), 0.6), 40),
             loft('boss', [(0.05, circle(0.06, 16)), (0.075, circle(0.045, 16)), (0.085, circle(0.001, 16))], bronze, True)]
    export('shield_round_1', round_shield('rattan', r, img, (0.75, 0.0), None, bronze, [(0.0, 1.0), (0.025, 0.96), (0.055, 0.55), (0.06, 0.001)], extra))


def shield_tiger():
    reset()
    img = tex_png('tiger', _tiger)
    iron = mat('StudIron', (0.25, 0.24, 0.24), 0.35, 1.0)
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.25, 1.0)
    r = 0.33
    extra = [cyl('rim', -0.008, 0.03, r + 0.014, r + 0.014, iron, 40)]
    for k in range(16):
        a = k / 16 * TAU
        extra.append(sphere('stud', 0.012, gold, (math.cos(a) * (r + 0.004), math.sin(a) * (r + 0.004), 0.032), 6))
    export('shield_round_2', round_shield('tiger', r, img, (0.35, 0.0), iron, None, [(0.0, 1.0), (0.03, 0.97), (0.07, 0.6), (0.09, 0.001)], extra))


def shield_jade_dragon():
    reset()
    img = tex_png('dragon', _dragon)
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.22, 1.0)
    jade = mat('Jade', (0.25, 0.62, 0.45), 0.2, 0.0, None, (0.05, 0.2, 0.12), 0.6)
    pearl = mat('Pearl', (0.95, 0.93, 0.86), 0.2, 0.0, None, (0.4, 0.4, 0.35), 0.6)
    r = 0.35
    extra = []
    # scalloped (lotus-petal) gold rim
    wave = []
    for k in range(97):
        a = k / 96 * TAU
        rr = r + 0.012 + 0.012 * math.cos(a * 12)
        wave.append((math.cos(a) * rr, math.sin(a) * rr, 0.018 + 0.006 * math.cos(a * 12)))
    extra.append(tube('wave', wave, 0.016, gold, 8, cap=False))
    extra.append(cyl('rim', -0.006, 0.024, r + 0.006, r + 0.006, gold, 48))
    extra.append(loft('boss', [(0.08, circle(0.07, 20)), (0.1, circle(0.06, 20)), (0.115, circle(0.03, 20)), (0.12, circle(0.001, 20))], gold, True))
    extra.append(sphere('pearl', 0.035, pearl, (0, 0, 0.12), 12))
    for k in range(4):                         # four jade cabochons around the boss
        a = k / 4 * TAU + TAU / 8
        extra.append(sphere('cab', 0.022, jade, (math.cos(a) * 0.2, math.sin(a) * 0.2, 0.06), 10, 0.5))
    export('shield_round_3', round_shield('dragon', r, img, (0.25, 0.0), gold, gold, [(0.0, 1.0), (0.03, 0.97), (0.085, 0.6), (0.1, 0.001)], extra))


# ================================================================== IRON KNIGHT: LONGSWORDS
def sword_militia():
    """Lv 1: a sturdy arming sword: straight bar guard, wheel pommel, leather grip."""
    reset()
    steel = mat('Steel', (0.72, 0.74, 0.77), 0.3, 1.0)
    iron = mat('DarkIron', (0.28, 0.28, 0.3), 0.5, 1.0)
    leather = mat('Leather', (0.3, 0.17, 0.08), 0.75)
    parts = [place(blade('b', 0.84, lambda t: 0.052 * (1 - 0.3 * t), 0.01, steel), (0, 0, 0.11))]
    parts += inlay('fuller', 0.13, 0.62, lambda t: 0.012 * (1 - 0.5 * t), iron, 0.01)
    parts.append(place(cyl('cross', -0.11, 0.11, 0.013, 0.013, iron, 8, 1.0, 0.8), (0, 0, 0.1), (0, math.pi / 2, 0)))
    parts += wrapped_grip('grip', -0.14, 0.09, 0.017, leather, leather, 5, 10, 1.1)
    parts.append(place(cyl('wheel', -0.012, 0.012, 0.035, 0.035, iron, 16), (0, 0, -0.17), (math.pi / 2, 0, 0)))
    export('sword_1', parts)


def sword_captain():
    """Lv 8: a hand-and-a-half sword: longer fullered blade with a ricasso,
    down-swept quillons with a side ring, gold-wire grip, scent-stopper pommel."""
    reset()
    steel = mat('Steel', (0.8, 0.81, 0.84), 0.2, 1.0)
    dark = mat('Blackened', (0.12, 0.12, 0.13), 0.35, 1.0)
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.25, 1.0)
    grip = mat('DarkLeather', (0.12, 0.06, 0.04), 0.7)
    parts = [place(blade('b', 0.98, lambda t: 0.048 * (1 - 0.25 * t) if t > 0.06 else 0.036, 0.011, steel), (0, 0, 0.12))]
    parts += inlay('fuller', 0.2, 0.78, lambda t: 0.01 * (1 - 0.6 * t), dark, 0.011)
    parts += inlay('mark', 0.15, 0.19, lambda t: 0.014, gold, 0.011)
    quil = [(-0.13, 0, 0.07), (-0.09, 0, 0.1), (0, 0, 0.115), (0.09, 0, 0.1), (0.13, 0, 0.07)]
    parts.append(tube('quillons', quil, [0.008, 0.011, 0.014, 0.011, 0.008], dark, 8))
    for s in (-1, 1):
        parts.append(sphere('qend', 0.014, gold, (s * 0.132, 0, 0.066), 8))
    ring = [(math.cos(a) * 0.035, -0.025 + math.sin(a) * 0.0, 0.115 + math.sin(a) * 0.035) for a in (k / 14 * TAU for k in range(15))]
    parts.append(tube('ring', [(p[0], -0.03, p[2]) for p in ring], 0.005, dark, 6, cap=False))
    parts += wrapped_grip('grip', -0.2, 0.105, 0.017, grip, gold, 12, 10, 1.15)
    parts.append(loft('pommel', [(-0.29, circle(0.004, 12)), (-0.27, circle(0.022, 12)), (-0.245, circle(0.03, 12)), (-0.222, circle(0.018, 12)), (-0.205, circle(0.015, 12))], dark, True))
    parts.append(loft('pommelband', [(-0.25, circle(0.031, 12)), (-0.24, circle(0.031, 12))], gold, True))
    export('sword_2', parts)


def sword_dawn():
    """Lv 20: a broad two-handed claymore with a sun emblem on the blade,
    angel-wing crossguard, a long white-and-gold grip and a sun-gem pommel."""
    reset()
    steel = mat('WhiteSteel', (0.9, 0.9, 0.92), 0.12, 1.0)
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.2, 1.0)
    white = mat('WhiteLeather', (0.88, 0.85, 0.78), 0.6)
    sun = mat('SunGem', (1.0, 0.7, 0.2), 0.1, 0.0, None, (1.0, 0.6, 0.15), 1.6)
    L = 1.1
    w = lambda t: 0.068 * (1 - 0.35 * t) * (1.12 if t < 0.08 else 1.0)
    parts = [place(blade('b', L, w, 0.013, steel, 30), (0, 0, 0.14))]
    parts += inlay('fuller', 0.3, 0.95, lambda t: 0.014 * (1 - 0.6 * t), gold, 0.013)
    # sun emblem near the guard (both faces)
    for s in (-1, 1):
        y = s * 0.0075
        parts.append(place(cyl('sun', -0.002, 0.002, 0.024, 0.024, gold, 16), (0, y, 0.22), (math.pi / 2, 0, 0)))
        for k in range(12):
            a = k / 12 * TAU
            parts.append(plate('ray', [(0, 0), (0.007, 0.0), (0.0035, 0.024)], 0.003, gold))
            o = parts[-1]
            o.location = (math.cos(a) * 0.024, y, 0.22 + math.sin(a) * 0.024)
            o.rotation_euler = (0, -a + math.pi / 2, 0)
    # wings: layered feathers sweeping up and out
    for s in (-1, 1):
        for k in range(4):
            length = 0.21 - k * 0.032
            base = (s * (0.03 + k * 0.006), 0, 0.12 + k * 0.008)
            ang = 0.35 + k * 0.22
            tip = (base[0] + s * math.cos(ang) * length, 0, base[2] + math.sin(ang) * length)
            mid = ((base[0] + tip[0]) / 2 + s * 0.004, 0, (base[2] + tip[2]) / 2 - 0.012)
            parts.append(tube('feather%d%d' % (s, k), [base, mid, tip], [0.016 - k * 0.002, 0.013 - k * 0.002, 0.002], gold if k % 2 == 0 else steel, 6, True, 0.35))
    parts.append(loft('block', [(0.1, circle(0.035, 12, 1.0, 0.55)), (0.14, circle(0.042, 12, 1.0, 0.55))], gold, True))
    parts += wrapped_grip('grip', -0.3, 0.1, 0.019, white, gold, 14, 12, 1.15)
    parts.append(loft('pommel', [(-0.37, circle(0.004, 14)), (-0.355, circle(0.026, 14)), (-0.33, circle(0.036, 14)), (-0.305, circle(0.02, 14))], gold, True))
    parts.append(sphere('gem', 0.018, sun, (0, -0.03, -0.335), 10))
    parts.append(sphere('gem2', 0.018, sun, (0, 0.03, -0.335), 10))
    export('sword_3', parts)


# ================================================================== IRON KNIGHT: KITE SHIELDS
def kite(name, img, face_args, w, top, bottom, rim_m, extra=None, rim_r=0.012):
    face = mat(name + 'Face', (1, 1, 1), *face_args, img)
    outline = []
    n = 48
    for i in range(n):
        t = i / n * TAU
        x = math.sin(t) * w
        z = math.cos(t)
        z = top * z if z > 0 else bottom * z
        x *= (1 - max(0, -math.cos(t)) ** 1.5 * 0.88)
        outline.append((x, z))
    bm = bmesh.new()
    front, backv = [], []
    for x, z in outline:
        bulge = 0.065 * (1 - (x / w) ** 2)
        front.append(bm.verts.new((x, -bulge, z)))
        backv.append(bm.verts.new((x, -bulge + 0.02, z)))
    c = bm.verts.new((0, -0.08, 0.0))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([c, front[j], front[i]])
        bm.faces.new([front[i], front[j], backv[j], backv[i]])
    bm.faces.new(backv)
    f = obj('face', bm, face, True)
    me = f.data
    uv = me.uv_layers.new()
    for l in me.loops:
        v = me.vertices[l.vertex_index].co
        uv.data[l.index].uv = (0.5 + v.x / (2 * w), (v.z + bottom) / (top + bottom))
    pts = []
    for x, z in outline + [outline[0]]:
        bulge = 0.065 * (1 - (x / w) ** 2)
        pts.append((x, -bulge + 0.006, z))
    parts = [f, tube('rim', pts, rim_r, rim_m, 6, cap=False)]
    back = mat('ShieldBack', (0.25, 0.16, 0.09), 0.8)
    parts.append(place(cyl('handle', -0.07, 0.07, 0.012, 0.012, back, 8), (0, 0.045, 0), (0, math.pi / 2, 0)))
    return parts + (extra or [])


def _oak(x, y):
    plank = np.floor(x * 6)
    px = x * 6 - plank
    knot = np.exp(-(((px - 0.5) * 3) ** 2 + ((y - 0.25 - (plank % 3) * 0.2) * 9) ** 2))
    grain = 0.5 + 0.5 * np.sin(px * 40 + np.sin(y * 9 + plank * 2.3) * 2.2 + knot * 6 + plank * 5)
    fine = 0.5 + 0.5 * np.sin(px * 170 + y * 3 + plank)
    base = np.array([0.5, 0.32, 0.16]) * (0.72 + 0.2 * grain[..., None] + 0.08 * fine[..., None])
    base *= (0.9 + 0.1 * ((plank * 7) % 3) / 2)[..., None]
    gap = ((px < 0.03) | (px > 0.97))[..., None]
    band = ((np.abs(y - 0.72) < 0.035) | (np.abs(y - 0.3) < 0.035))[..., None]
    col = base * (1 - gap) + np.array([0.12, 0.07, 0.04]) * gap
    return col * (1 - band) + np.array([0.3, 0.3, 0.32]) * band


def _lion(x, y):
    cx, cy = (x - 0.5) * 2, (y - 0.56) * 2
    blue = np.array([0.1, 0.2, 0.55])
    silver = np.array([0.85, 0.86, 0.88])
    gold = np.array([0.95, 0.72, 0.28])
    dgold = np.array([0.7, 0.45, 0.12])
    red = np.array([0.6, 0.06, 0.06])
    black = np.array([0.1, 0.06, 0.04])
    quarter = ((cx > 0) ^ (cy > 0))
    col = np.where(quarter[..., None], silver, blue)
    cross = (np.abs(cx) < 0.08) | (np.abs(cy) < 0.08)
    col = np.where(cross[..., None], gold, col)
    r = np.sqrt(cx ** 2 + cy ** 2) + 1e-6
    a = np.arctan2(cy, cx)
    col = np.where((r < 0.56)[..., None], red, col)
    col = np.where(((r > 0.53) & (r < 0.57))[..., None], gold, col)
    # lion head: flame-like mane, face, ears, eyes, nose and mouth
    mane = r < 0.42 + 0.06 * np.sin(a * 14) * (cy < 0.15)
    col = np.where(mane[..., None], dgold, col)
    strands = mane & (np.sin(a * 28 + r * 20) > 0.6)
    col = np.where(strands[..., None], gold * 0.8, col)
    face = (cx ** 2 / 0.07 + (cy + 0.03) ** 2 / 0.09) < 1.0
    col = np.where(face[..., None], gold, col)
    for s_ in (-1, 1):
        ear = ((cx - s_ * 0.2) ** 2 + (cy - 0.24) ** 2) < 0.005
        col = np.where(ear[..., None], dgold, col)
        eye = ((cx - s_ * 0.1) ** 2 / 0.003 + (cy - 0.06) ** 2 / 0.0012) < 1.0
        col = np.where(eye[..., None], black, col)
    nose = (cx ** 2 / 0.004 + (cy + 0.08) ** 2 / 0.002) < 1.0
    col = np.where(nose[..., None], black, col)
    mouth = (np.abs(cy + 0.17 - 1.6 * cx * cx) < 0.014) & (np.abs(cx) < 0.12)
    col = np.where(mouth[..., None], black, col)
    tongue = ((cx ** 2 / 0.002 + (cy + 0.21) ** 2 / 0.0012) < 1.0)
    return np.where(tongue[..., None], red, col)


def _sunburst(x, y):
    cx, cy = (x - 0.5) * 2, (y - 0.62) * 2
    r = np.sqrt(cx * cx + cy * cy) + 1e-6
    a = np.arctan2(cy, cx)
    white = np.array([0.94, 0.93, 0.9])
    gold = np.array([1.0, 0.78, 0.35])
    rays = (np.cos(a * 16) > 0.55 - 0.4 * r) & (r < 0.95)
    col = np.where(rays[..., None], gold * (1 - 0.25 * r[..., None]), white)
    disk = r < 0.22
    col = np.where(disk[..., None], gold, col)
    border = ((np.abs(x - 0.5) > 0.44) | (y > 0.96))[..., None]
    return col * (1 - border) + gold * border


def shield_oak():
    reset()
    img = tex_png('oak', _oak)
    iron = mat('RimIron', (0.3, 0.3, 0.32), 0.5, 1.0)
    extra = [place(loft('boss', [(0, circle(0.05, 12)), (0.02, circle(0.04, 12)), (0.03, circle(0.001, 12))], iron, True), (0, -0.075, 0.0), (math.pi / 2, 0, 0))]
    for z in (0.18, -0.2):
        for x in (-0.12, 0.12):
            extra.append(sphere('rivet', 0.01, iron, (x * (1 - max(0, -z) * 1.2), -0.065 * (1 - (x / 0.25) ** 2) - 0.004, z), 6))
    export('shield_kite_1', kite('oak', img, (0.7, 0.0), 0.25, 0.3, 0.52, iron, extra))


def shield_lion():
    reset()
    img = tex_png('lion', _lion)
    steel = mat('RimSteel', (0.75, 0.76, 0.8), 0.25, 1.0)
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.25, 1.0)
    extra = []
    for s in (-1, 1):                     # gilt corner mounts at the top
        extra.append(sphere('mount', 0.025, gold, (s * 0.24, -0.012, 0.2), 8, 0.5))
    export('shield_kite_2', kite('lion', img, (0.4, 0.0), 0.27, 0.32, 0.56, steel, extra, 0.014))


def shield_aegis():
    reset()
    img = tex_png('sunburst', _sunburst)
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.2, 1.0)
    sun = mat('SunGem', (1.0, 0.7, 0.2), 0.1, 0.0, None, (1.0, 0.6, 0.15), 1.6)
    extra = []
    # raised gold sun with a gem, wings of gold at the top corners, a point finial
    extra.append(place(loft('sun', [(0, circle(0.075, 24)), (0.025, circle(0.065, 24)), (0.035, circle(0.04, 24))], gold, True), (0, -0.07, 0.1), (math.pi / 2, 0, 0)))
    extra.append(sphere('gem', 0.032, sun, (0, -0.11, 0.1), 12))
    for s in (-1, 1):
        for k in range(3):
            b0 = (s * 0.2, -0.02, 0.24 - k * 0.04)
            tip = (s * (0.36 - k * 0.03), -0.01, 0.36 - k * 0.07)
            extra.append(tube('wing', [b0, ((b0[0] + tip[0]) / 2, -0.015, (b0[2] + tip[2]) / 2 + 0.02), tip], [0.022, 0.016, 0.002], gold, 6, True, 0.3))
    extra.append(loft('finial', [(-0.6, circle(0.001, 8)), (-0.56, circle(0.02, 8)), (-0.54, circle(0.012, 8))], gold, True))
    export('shield_kite_3', kite('aegis', img, (0.3, 0.1), 0.28, 0.34, 0.6, gold, extra, 0.016))


# ================================================================== WIND ARCHER: BOWS
def bow_curve(h, depth, recurve, n=33):
    """Points of a bow limb in the Y-Z plane (string on -Y), grip at the origin."""
    pts = []
    for i in range(n):
        t = i / (n - 1) * 2 - 1
        z = t * h
        y = -depth * t * t
        a = abs(t)
        if recurve and a > 0.78:
            k = (a - 0.78) / 0.22
            y += recurve * k * k            # tips flick forward (+Y), away from the string
        pts.append((0, y, z))
    return pts


def limb_radii(n, r0, r1):
    return [r0 * (1 - abs(i / (n - 1) * 2 - 1)) + r1 * abs(i / (n - 1) * 2 - 1) for i in range(n)]


def bow_hunter():
    """Lv 1: a simple self bow: one stave of yew with a leather-wrapped grip and
    horn nocks; strung with linen."""
    reset()
    yew = mat('Yew', (0.55, 0.34, 0.15), 0.55)
    leather = mat('Leather', (0.3, 0.17, 0.08), 0.75)
    horn = mat('Horn', (0.85, 0.8, 0.65), 0.4)
    linen = mat('Linen', (0.9, 0.86, 0.75), 0.8)
    pts = bow_curve(0.62, 0.11, 0.0)
    parts = [tube('stave', pts, limb_radii(len(pts), 0.022, 0.009), yew, 8, True, 0.75)]
    parts.append(cyl('grip', -0.07, 0.07, 0.026, 0.026, leather, 10))
    for s in (-1, 1):
        parts.append(place(cyl('nock', -0.025, 0.025, 0.011, 0.006, horn, 8), pts[0 if s < 0 else -1], (0 if s > 0 else math.pi, 0, 0)))
    parts.append(tube('string', [pts[0], pts[-1]], 0.0025, linen, 4))
    export('bow_1', parts)


def bow_horn():
    """Lv 8: a horn-backed composite recurve: dark horn limbs with sinew-cream
    backs, bone siyahs (stiff ears), a red silk grip and lacquer bands."""
    reset()
    horn = mat('DarkHorn', (0.12, 0.08, 0.06), 0.35)
    sinew = mat('Sinew', (0.75, 0.62, 0.42), 0.6)
    bone = mat('Bone', (0.9, 0.86, 0.74), 0.4)
    red = mat('RedSilk', (0.6, 0.06, 0.05), 0.6)
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.25, 1.0)
    string = mat('String', (0.85, 0.8, 0.7), 0.8)
    pts = bow_curve(0.66, 0.15, 0.14, 41)
    rad = limb_radii(len(pts), 0.024, 0.01)
    parts = [tube('limb', pts, rad, horn, 8, True, 0.7)]
    back = [(0, y + 0.007, z) for _, y, z in pts]
    parts.append(tube('back', back[2:-2], [r * 0.8 for r in rad[2:-2]], sinew, 8, True, 0.45))
    # siyahs: straight bone ears at each tip
    for end in (0, -1):
        p = Vector(pts[end])
        q = Vector(pts[end + 1 if end == 0 else end - 1])
        d = (p - q).normalized()
        parts.append(tube('siyah', [p, p + d * 0.1], [0.012, 0.006], bone, 6))
    parts.append(cyl('grip', -0.08, 0.08, 0.028, 0.028, red, 12))
    for z in (-0.09, 0.09, -0.26, 0.26):
        y = -0.15 * (z / 0.66) ** 2
        parts.append(place(cyl('band', -0.007, 0.007, 0.022, 0.022, gold, 10, 1.0, 0.8), (0, y, z)))
    tips = [Vector(pts[0]) + (Vector(pts[0]) - Vector(pts[1])).normalized() * 0.09, Vector(pts[-1]) + (Vector(pts[-1]) - Vector(pts[-2])).normalized() * 0.09]
    parts.append(tube('string', [tips[0], tips[1]], 0.0025, string, 4))
    export('bow_2', parts)


def bow_moonwing():
    """Lv 20: a great recurve whose limbs are silver wings, feathered blades
    along the back, a crescent-moon riser with a moonstone and a glowing
    blue string."""
    reset()
    silver = mat('Silver', (0.85, 0.87, 0.92), 0.18, 1.0)
    navy = mat('NightLacquer', (0.05, 0.08, 0.22), 0.25)
    feather = mat('FeatherSteel', (0.62, 0.72, 0.9), 0.2, 1.0)
    moon = mat('Moonstone', (0.75, 0.85, 1.0), 0.05, 0.0, None, (0.45, 0.6, 1.0), 0.8)
    stringm = mat('StarString', (0.6, 0.8, 1.0), 0.3, 0.0, None, (0.4, 0.65, 1.0), 2.0)
    pts = bow_curve(0.74, 0.16, 0.16, 45)
    rad = limb_radii(len(pts), 0.026, 0.009)
    parts = [tube('limb', pts, rad, navy, 8, True, 0.65)]
    parts.append(tube('edge', [(0, y - 0.012, z) for _, y, z in pts[3:-3]], [r * 0.45 for r in rad[3:-3]], silver, 6, True, 0.5))
    # feathered blades on the back of each limb (pointing away from the grip)
    for s in (-1, 1):
        for k in range(6):
            i = len(pts) // 2 + s * (4 + k * 3)
            _, y, z = pts[i]
            ln = 0.1 - k * 0.008
            base = (0, y + 0.012, z)
            tip = (0, y + 0.012 + ln * 0.75, z + s * ln * 0.7)
            mid = (0, (base[1] + tip[1]) / 2 + 0.006, (base[2] + tip[2]) / 2 - s * 0.01)
            dz, dy = tip[2] - base[2], tip[1] - base[1]
            ln2 = math.hypot(dz, dy)
            nz, ny = -dy / ln2, dz / ln2              # across the feather
            leaf = []
            for q in range(9):                         # a leaf outline: base -> tip -> base
                u = q / 8
                wd = 0.018 * math.sin(u * math.pi) * (1.2 - u * 0.5)
                leaf.append((base[2] + dz * u + nz * wd, base[1] + dy * u + ny * wd))
            for q in range(7, 0, -1):
                u = q / 8
                wd = 0.006 * math.sin(u * math.pi)
                leaf.append((base[2] + dz * u - nz * wd, base[1] + dy * u - ny * wd))
            f = plate('f', [(yy, zz) for zz, yy in leaf], 0.004, feather if k % 2 else silver)
            # plate() lays the outline in X-Z; turn it into the Y-Z plane
            bpy.context.view_layer.update()
            f.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'Z') @ f.matrix_world
            parts.append(f)
    # crescent riser around the grip
    cres = []
    for k in range(13):
        a = -1.2 + k / 12 * 2.4
        cres.append((0, 0.05 + math.cos(a) * 0.07, math.sin(a) * 0.12))
    parts.append(tube('crescent', cres, [0.006 + 0.012 * math.sin(k / 12 * math.pi) for k in range(13)], silver, 8, True, 0.6))
    parts.append(sphere('moonstone', 0.022, moon, (0, 0.1, 0.0), 12))
    parts.append(cyl('grip', -0.085, 0.085, 0.028, 0.028, navy, 12))
    for z in (-0.085, 0.085):
        parts.append(place(cyl('cap', -0.008, 0.008, 0.031, 0.031, silver, 12), (0, 0, z)))
    for end in (0, -1):                     # silver tip finials
        p = Vector(pts[end])
        q = Vector(pts[end + 1 if end == 0 else end - 1])
        d = (p - q).normalized()
        parts.append(tube('tip', [p, p + d * 0.06], [0.01, 0.001], silver, 6))
    parts.append(tube('string', [pts[1], pts[-2]], 0.003, stringm, 4))
    export('bow_3', parts)


BUILD = {
    'blade_1': jian_bamboo, 'blade_2': jian_azure, 'blade_3': jian_phoenix,
    'shield_round_1': shield_rattan, 'shield_round_2': shield_tiger, 'shield_round_3': shield_jade_dragon,
    'sword_1': sword_militia, 'sword_2': sword_captain, 'sword_3': sword_dawn,
    'shield_kite_1': shield_oak, 'shield_kite_2': shield_lion, 'shield_kite_3': shield_aegis,
    'bow_1': bow_hunter, 'bow_2': bow_horn, 'bow_3': bow_moonwing,
}

if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(BUILD)
    for k in want:
        BUILD[k]()
