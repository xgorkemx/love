"""The weaponsmith's own weapons: one line per class at Lv 1, 8 and 20 (Blender, procedural).

  Blade Warden (jian + round shield)
    Lv 1  Bamboo Grove Jian      Rattan Shield
    Lv 8  Azure Cloud Jian       Horned Qilin Ward
    Lv 20 Crimson Phoenix Jian   Vermilion Sun Shield
  Iron Knight (longsword + kite shield)
    Lv 1  Militia Arming Sword   Oak Heater
    Lv 8  Knight-Captain's Sword Lion Kite
    Lv 20 Dawnbreaker Claymore   Aegis of Dawn
  Wind Archer (bow)
    Lv 1  Hunter's Shortbow
    Lv 8  Crimson Lacquer Recurve
    Lv 20 Celestial Dragon Bow

Same conventions as tools/pc/build_props.py: the grip is at the origin and the
blade / bow points along +Z (Godot +Y); blades are flat in X (thin along Y);
shields face -Y (Godot +Z) with the handle behind. All shapes, the sculpted
reliefs (relief(): a displaced, painted sheet) and their textures are made
here (project-original).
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
    o.data.calc_loop_triangles()
    print('WEAPON', name, len(o.data.loop_triangles), 'tris', 'size', [round(max(c[i] for c in co) - min(c[i] for c in co), 2) for i in range(3)])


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


def _oak(x, y, bands=True):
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
    if not bands:
        return col
    return col * (1 - band) + np.array([0.3, 0.3, 0.32]) * band


# ================================================================== SCULPT HELPERS
def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def blob(x, z, cx, cz, rx, rz):
    return np.exp(-(((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2))


def seg_d(x, z, ax, az, bx, bz):
    """Distance from (x, z) to the segment a-b."""
    px, pz = x - ax, z - az
    dx, dz = bx - ax, bz - az
    t = np.clip((px * dx + pz * dz) / (dx * dx + dz * dz), 0, 1)
    return np.hypot(px - t * dx, pz - t * dz)


def ridge(d, w):
    return np.exp(-(d / w) ** 2)


def lerp3(c0, c1, t):
    t = np.asarray(t)[..., None]
    return np.array(c0) * (1 - t) + np.array(c1) * t


def tex_mat(name, img, rough, metal, emit_k=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    n = m.node_tree.nodes.new('ShaderNodeTexImage')
    n.image = img
    m.node_tree.links.new(n.outputs['Color'], b.inputs['Base Color'])
    if emit_k:
        m.node_tree.links.new(n.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit_k
    return m


def relief(name, X, Z, H, col_fn, rough=0.4, metal=0.0, y=0.0, solid=0.0, keep=None, tex=512, emit_k=0.0, decimate=0.35):
    """A sculpted sheet: the vertex grid X, Z (2D arrays) raised toward -Y by H
    (the viewer's side), painted by col_fn(x, z) -> rgb through a planar texture
    over the X-Z box. keep (2D bool) drops quads with a corner outside;
    solid > 0 gives the sheet that much thickness behind."""
    ny, nx = X.shape
    x0, x1, z0, z1 = float(X.min()), float(X.max()), float(Z.min()), float(Z.max())
    img = tex_png(name + 'Tex', lambda u, v: col_fn(x0 + u * (x1 - x0), z0 + v * (z1 - z0)), tex)
    m = tex_mat(name + 'M', img, rough, metal, emit_k)
    idx = np.arange(ny * nx).reshape(ny, nx)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if keep is not None:
        k = keep[:-1, :-1] & keep[:-1, 1:] & keep[1:, 1:] & keep[1:, :-1]
        q = q[k.ravel()]
    V = np.stack([X.ravel(), y - H.ravel(), Z.ravel()], -1)
    a, b, d = V[q[:, 0]], V[q[:, 1]], V[q[:, 3]]
    if np.cross(b - a, d - a)[:, 1].sum() > 0:          # face the viewer (-Y)
        q = q[:, ::-1]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], q.tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-7, edges=bm.edges)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(me)
    bm.free()
    uv = me.uv_layers.new()
    vi = np.zeros(len(me.loops), int)
    me.loops.foreach_get('vertex_index', vi)
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    uv.data.foreach_set('uv', np.stack([(co[vi, 0] - x0) / (x1 - x0), (co[vi, 2] - z0) / (z1 - z0)], -1).ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    bpy.context.view_layer.objects.active = o
    if decimate < 1.0:                        # the painting carries the fine detail
        dm = o.modifiers.new('dec', 'DECIMATE')
        dm.ratio = decimate
        bpy.ops.object.modifier_apply(modifier=dm.name)
    if solid:
        mod = o.modifiers.new('solid', 'SOLIDIFY')
        mod.thickness = solid
        mod.offset = -1.0                     # grow behind (away from the viewer)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o


def polar(r0, r1, nr, na):
    S = np.linspace(0, 1, nr)[:, None] * np.ones((1, na + 1))
    A = np.ones((nr, 1)) * np.linspace(0, TAU, na + 1)[None, :]
    R = r0 + (r1 - r0) * S
    return R, A, S


def spiral(cx, cz, r0, turns, a0, sign, n=24, shrink=0.85):
    out = []
    for i in range(n + 1):
        t = i / n
        a = a0 + sign * t * turns * TAU
        rr = r0 * (1 - shrink * t)
        out.append((cx + math.cos(a) * rr, cz + math.sin(a) * rr))
    return out


def ring_xz(name, r, y, rad, m, n=72, cx=0.0, cz=0.0):
    pts = [(cx + math.cos(k / n * TAU) * r, y, cz + math.sin(k / n * TAU) * r) for k in range(n + 1)]
    return tube(name, pts, rad, m, 8, True, 1.0, False)


def facing(o, y):
    """A loft built along +Z, turned to point toward the viewer (-Y) from depth y."""
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.location = (o.location[0], y, o.location[2])
    return o


def round_back(R, m=None):
    back = m or mat('ShieldBack', (0.25, 0.16, 0.09), 0.8)
    parts = [place(cyl('back', 0.0, 0.016, R, R * 0.96, back, 48), (0, 0, 0), (-math.pi / 2, 0, 0))]
    parts.append(place(cyl('handle', -0.07, 0.07, 0.012, 0.012, back, 8), (0, 0.065, 0), (0, math.pi / 2, 0)))
    for s in (-1, 1):
        parts.append(place(cyl('post', 0.0, 0.05, 0.012, 0.012, back, 8), (s * 0.06, 0.015, 0), (-math.pi / 2, 0, 0)))
    return parts


def crystal(name, length, r, m, sides=6):
    """An elongated bipyramid along +Z from 0 to length."""
    return loft(name, [(0, circle(0.0008, sides)), (length * 0.3, circle(r, sides)), (length * 0.55, circle(r * 0.9, sides)), (length, circle(0.0008, sides))], m)


# ================================================================== BLADE WARDEN: ROUND SHIELDS
def shield_rattan():
    """Lv 1: a real coiled-cane shield: one cane wound in a spiral and stitched
    with radial binders, a bronze lotus boss, a bound cane rim and red tassels."""
    reset()
    R = 0.3
    cane = mat('Cane', (0.68, 0.5, 0.25), 0.6)
    cane2 = mat('CaneDark', (0.46, 0.3, 0.13), 0.65)
    bronze = mat('Bronze', (0.7, 0.46, 0.2), 0.3, 1.0)
    red = mat('Lacquer', (0.62, 0.07, 0.05), 0.5)
    leather = mat('Leather', (0.3, 0.16, 0.07), 0.7)

    def dome(r):
        return 0.05 * (1 - (r / R) ** 2)

    Rr, A, S = polar(0.004, R, 30, 64)
    parts = [relief('backing', Rr * np.cos(A), Rr * np.sin(A), dome(Rr) - 0.004,
                    lambda x, z: np.ones(x.shape + (3,)) * np.array([0.22, 0.13, 0.06]), 0.9, 0.0, 0.0, 0.0, None, 16)]
    # the coil
    pts, N, per = [], 14, 60
    for i in range(N * per + 1):
        t = i / (N * per)
        a = t * N * TAU
        r = 0.035 + t * (R - 0.035)
        pts.append((math.cos(a) * r, -dome(r) - 0.009, math.sin(a) * r))
    parts.append(tube('coil', pts, 0.0098, cane, 7, True, 0.85, True))
    # radial binders over the coil
    for k in range(16):
        a = k / 16 * TAU + 0.1
        rs = [0.07 + j / 14 * (R - 0.08) for j in range(15)]
        parts.append(tube('bind', [(math.cos(a) * r, -dome(r) - 0.019, math.sin(a) * r) for r in rs], 0.0065, cane2, 6, True, 0.4))
    for rr in (0.13, 0.235):
        parts.append(tube('cord', [(math.cos(k / 72 * TAU) * rr, -dome(rr) - 0.022, math.sin(k / 72 * TAU) * rr) for k in range(73)], 0.0055, red, 6, True, 1.0, False))
    # bronze lotus boss
    parts.append(facing(loft('boss', [(0, circle(0.06, 20)), (0.02, circle(0.056, 20)), (0.04, circle(0.04, 20)), (0.052, circle(0.018, 20)), (0.056, circle(0.001, 20))], bronze, True), -0.045))
    for k in range(8):
        a = k / 8 * TAU
        c, s = math.cos(a), math.sin(a)
        parts.append(tube('petal', [(c * 0.045, -0.06, s * 0.045), (c * 0.08, -dome(0.08) - 0.02, s * 0.08), (c * 0.11, -dome(0.11) - 0.014, s * 0.11)],
                          [0.022, 0.018, 0.002], bronze, 8, True, 0.3))
    # bound rim
    parts.append(ring_xz('rim', R + 0.006, -0.004, 0.017, cane2, 80))
    for k in range(28):
        a = k / 28 * TAU
        o = Vector((math.cos(a), 0, math.sin(a)))
        c = o * (R + 0.006) + Vector((0, -0.004, 0))
        ring = [c + (o * math.cos(b) + Vector((0, 1, 0)) * math.sin(b)) * 0.0195 for b in (j / 10 * TAU for j in range(11))]
        parts.append(tube('wrap', ring, 0.0045, leather, 6, True, 1.0, False))
    for s in (-1, 1):
        parts += tassel('ts', (s * 0.07, -0.01, -R - 0.012), 0.15, red, bronze)
    parts += round_back(R)
    export('shield_round_1', parts)


def qilin_h(x, z):
    """Height of the horned beast mask (metres toward the viewer)."""
    h = 0.03 * blob(x, z, 0, 0.12, 0.17, 0.12)
    for s in (-1, 1):
        # brows: a flame stroke that lifts at the outer end
        h = h + 0.017 * ridge(seg_d(x, z, s * 0.025, 0.045, s * 0.12, 0.075), 0.011)
        h = h + 0.014 * ridge(seg_d(x, z, s * 0.12, 0.075, s * 0.185, 0.14), 0.009)
        h = h + 0.026 * blob(x, z, s * 0.1, 0.0, 0.048, 0.032)              # eye mound
        h = h + 0.018 * blob(x, z, s * 0.135, -0.095, 0.065, 0.06)          # cheek
        h = h - 0.024 * blob(x, z, s * 0.034, -0.118, 0.015, 0.011)         # nostril
        rho = np.hypot(x - s * 0.15, z + 0.1)
        h = h + 0.0035 * (0.5 + 0.5 * np.cos(rho * TAU / 0.018)) * sstep(0.058, 0.045, rho)
    h = h + 0.05 * blob(x, z, 0, -0.065, 0.06, 0.095) + 0.016 * blob(x, z, 0, 0.02, 0.026, 0.07)
    mouth = np.abs(z - (-0.19 + 0.9 * x * x))
    h = h - 0.03 * ridge(mouth, 0.015) * sstep(0.16, 0.12, np.abs(x))
    h = h + 0.008 * ridge(np.abs(z - (-0.166 + 0.9 * x * x)), 0.007) * sstep(0.17, 0.13, np.abs(x))
    h = h + 0.008 * blob(x, z, 0, -0.232, 0.08, 0.025)
    h = h + 0.008 * ridge(np.abs(np.hypot(x, z - 0.15) - 0.026), 0.005)
    return h


def qilin_shape(x, z):
    wz = 0.215 * (1 - 0.35 * sstep(-0.08, -0.25, z))
    return 1 - (np.abs(x / wz) ** 2.6 + np.abs((z + 0.005) / 0.245) ** 2.6)


def shield_qilin():
    """Lv 8: Horned Qilin Ward: a dark iron disc carrying a lacquered beast mask
    in relief (gilt brows, cheek whorls, glaring amber eyes), ivory horns and
    fangs, and a ring of gilt cloud scrolls round the rim."""
    reset()
    R = 0.3
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.25, 1.0)
    ivory = mat('Ivory', (0.93, 0.88, 0.74), 0.35)
    eye = mat('AmberEye', (1.0, 0.72, 0.15), 0.2, 0.0, None, (1.0, 0.55, 0.1), 1.4)
    black = mat('Pupil', (0.02, 0.02, 0.02), 0.3)
    jade = mat('Jade', (0.2, 0.62, 0.42), 0.15, 0.0, None, (0.04, 0.2, 0.1), 0.5)
    red = mat('EarLacquer', (0.6, 0.12, 0.06), 0.4, 0.3)

    def dome(r):
        return 0.06 * (1 - (r / R) ** 2)

    def disc_col(x, z):
        r = np.hypot(x, z)
        a = np.arctan2(z, x)
        iron = np.array([0.13, 0.13, 0.15]) * (0.85 + 0.15 * np.sin(x * 260 + np.sin(z * 210) * 2)[..., None])
        cloud = (np.abs(np.sin(a * 6 + r * 40)) > 0.93) & (r > 0.12)
        col = np.where(cloud[..., None], np.array([0.3, 0.29, 0.3]), iron)
        band = (np.abs(r - 0.27) < 0.007)[..., None]
        return np.where(band, np.array([0.95, 0.72, 0.3]), col)

    Rr, A, S = polar(0.003, R, 36, 128)
    H = dome(Rr) + 0.006 * ridge(Rr - 0.27, 0.005)
    parts = [relief('disc', Rr * np.cos(A), Rr * np.sin(A), H, disc_col, 0.35, 0.8)]
    for k in range(24):
        a = k / 24 * TAU
        parts.append(sphere('stud', 0.008, gold, (math.cos(a) * 0.285, -dome(0.285) - 0.006, math.sin(a) * 0.285), 6))
    parts.append(ring_xz('rim', R + 0.004, -0.003, 0.014, gold, 96))
    # gilt cloud scrolls round the rim
    for k in range(12):
        ph = k / 12 * TAU + TAU / 24
        O = Vector((math.cos(ph), 0, math.sin(ph)))
        T = Vector((-math.sin(ph), 0, math.cos(ph)))
        B = O * (R + 0.012)
        for sg in (-1, 1):
            C = O * (R + 0.045) + T * sg * 0.021
            d = B - C
            sp = spiral(C.x, C.z, d.length, 1.15, math.atan2(d.z, d.x), -sg, 26, 0.8)
            parts.append(tube('cloud', [(x, 0.004, z) for x, z in sp], [0.0075 - 0.005 * i / 26 for i in range(27)], gold, 7))
    # the beast mask
    nx, nz = 104, 116
    X, Z = np.meshgrid(np.linspace(-0.22, 0.22, nx), np.linspace(-0.255, 0.25, nz))
    shp = qilin_shape(X, Z)
    edge = sstep(0.0, 0.12, shp)
    HM = 0.008 + qilin_h(X, Z) * edge
    ym = -0.062

    def mask_col(x, z):
        h = qilin_h(x, z)
        sh = qilin_shape(x, z)
        lac = np.array([0.6, 0.12, 0.06]) * (0.55 + 0.45 * np.clip(h / 0.05, 0, 1))[..., None]
        # fine engraved gold filigree over the lacquer
        fil = (np.abs(np.sin(np.hypot(x - 0.0, z - 0.2) * 90 + 3 * np.sin(np.arctan2(z - 0.2, x) * 5))) < 0.06) & (z > 0.07)
        fil |= (np.abs(np.sin(x * 70 + np.cos(z * 45) * 2.5)) < 0.05) & (z < -0.2)
        col = np.where(fil[..., None], np.array([0.85, 0.6, 0.22]), lac)
        gilt = np.zeros(x.shape, bool)
        for s in (-1, 1):
            gilt |= ridge(seg_d(x, z, s * 0.025, 0.045, s * 0.12, 0.075), 0.011) > 0.5
            gilt |= ridge(seg_d(x, z, s * 0.12, 0.075, s * 0.185, 0.14), 0.009) > 0.5
            rho = np.hypot(x - s * 0.15, z + 0.1)
            gilt |= (np.cos(rho * TAU / 0.018) > 0.55) & (rho < 0.054)
            ring = np.abs(np.hypot((x - s * 0.1) / 1.5, z) - 0.034) < 0.0035   # gold eye rims
            gilt |= ring
        gilt |= ridge(np.abs(z - (-0.166 + 0.9 * x * x)), 0.007) * (np.abs(x) < 0.15) > 0.5
        gilt |= ridge(np.abs(np.hypot(x, z - 0.15) - 0.026), 0.005) > 0.5
        gilt |= (sh < 0.06) & (sh > 0.0)
        col = np.where(gilt[..., None], np.array([0.98, 0.74, 0.3]) * (0.8 + 0.2 * np.clip(h / 0.04, 0, 1))[..., None], col)
        dark = (ridge(np.abs(z - (-0.19 + 0.9 * x * x)), 0.015) * (np.abs(x) < 0.15) > 0.45)
        for s in (-1, 1):
            dark |= blob(x, z, s * 0.034, -0.118, 0.015, 0.011) > 0.5
        return np.where(dark[..., None], np.array([0.05, 0.015, 0.015]), col)

    parts.append(relief('mask', X, Z, HM, mask_col, 0.35, 0.45, ym, 0.03, shp > 0.0, 1024))

    def on_mask(x, z, off=0.0):
        return ym - 0.008 - float(qilin_h(np.array(x), np.array(z))) - off

    for s in (-1, 1):
        ex, ez = s * 0.1, 0.005
        parts.append(sphere('eye', 0.021, eye, (ex, on_mask(ex, ez) + 0.006, ez), 12, 0.8))
        parts.append(place(sphere('pupil', 0.0105, black, (0, 0, 0), 8), (ex, on_mask(ex, ez) - 0.01, ez), scale=(0.35, 0.4, 1.0)))
        # ivory horns sweeping up and back, with gilt sleeves
        hb = Vector((s * 0.075, on_mask(s * 0.075, 0.19) + 0.01, 0.19))
        hp = [hb, hb + Vector((s * 0.025, 0.02, 0.08)), hb + Vector((s * 0.07, 0.05, 0.15)), hb + Vector((s * 0.14, 0.09, 0.19)), hb + Vector((s * 0.21, 0.12, 0.18))]
        parts.append(tube('horn', hp, [0.03, 0.025, 0.018, 0.01, 0.002], ivory, 10))
        parts.append(tube('sleeve', [hp[0], hb + (hp[1] - hb) * 0.45], 0.034, gold, 10))
        # ears
        eb = Vector((s * 0.185, on_mask(s * 0.17, 0.15) + 0.012, 0.14))
        parts.append(tube('ear', [eb, eb + Vector((s * 0.06, 0.01, 0.06)), eb + Vector((s * 0.1, 0.02, 0.12))], [0.034, 0.028, 0.002], red, 8, True, 0.3))
        parts.append(tube('earin', [eb + Vector((0, -0.01, 0)), eb + Vector((s * 0.06, -0.0, 0.06)), eb + Vector((s * 0.095, 0.01, 0.115))], [0.018, 0.014, 0.001], gold, 8, True, 0.3))
        # fangs down from the upper lip, tusks up from the corners
        fz = -0.17 + 0.9 * 0.06 ** 2
        fb = Vector((s * 0.06, on_mask(s * 0.06, fz) + 0.004, fz))
        parts.append(tube('fang', [fb, fb + Vector((0, -0.012, -0.05))], [0.012, 0.001], ivory, 8))
        tb = Vector((s * 0.13, on_mask(s * 0.13, -0.18) + 0.004, -0.18))
        parts.append(tube('tusk', [tb, tb + Vector((s * 0.025, -0.025, 0.035)), tb + Vector((s * 0.06, -0.035, 0.075))], [0.015, 0.01, 0.0015], ivory, 8))
    parts.append(sphere('gem', 0.018, jade, (0, on_mask(0, 0.15) + 0.004, 0.15), 10))
    # crest of gilt flame spikes between the horns
    for k, x in enumerate((-0.04, 0.0, 0.04)):
        b = Vector((x, on_mask(x, 0.215) + 0.01, 0.215))
        parts.append(tube('crest', [b, b + Vector((x * 0.4, 0.0, 0.05)), b + Vector((x * 1.2, 0.02, 0.1 - abs(x)))], [0.016, 0.011, 0.001], gold, 7, True, 0.4))
    parts += round_back(R)
    export('shield_round_2', parts)


def shield_vermilion_sun():
    """Lv 20: Vermilion Sun Shield: a domed crimson lacquer disc with raised gold
    sun rays and painted flame wisps, a tiered gold boss with a jade ring and a
    ruby heart, a crown of living flame round the rim, ruby studs and a hanging
    red crystal."""
    reset()
    R = 0.3
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.2, 1.0)
    ruby = mat('Ruby', (0.85, 0.05, 0.05), 0.08, 0.0, None, (1.0, 0.1, 0.05), 0.9)
    jade = mat('Jade', (0.2, 0.62, 0.42), 0.15, 0.0, None, (0.04, 0.2, 0.1), 0.4)
    crys = mat('RedCrystal', (0.9, 0.1, 0.12), 0.05, 0.0, None, (1.0, 0.15, 0.1), 1.2)

    def dome(r):
        return 0.075 * (1 - (r / R) ** 2)

    def rays(r, a):
        da1 = ((a * 8 / TAU) % 1.0 - 0.5) * TAU / 8 * r
        w1 = 0.004 + 0.02 * np.clip(1 - (r - 0.08) / 0.2, 0, 1)
        m1 = ridge(da1, w1) * sstep(0.075, 0.1, r) * sstep(R - 0.012, R - 0.05, r)
        da2 = (((a * 8 / TAU) + 0.5) % 1.0 - 0.5) * TAU / 8 * r
        w2 = 0.003 + 0.01 * np.clip(1 - (r - 0.08) / 0.16, 0, 1)
        m2 = ridge(da2, w2) * sstep(0.075, 0.1, r) * sstep(0.23, 0.2, r)
        return m1, m2

    def face_h(r, a):
        m1, m2 = rays(r, a)
        return (dome(r) + 0.017 * m1 + 0.009 * m2 + 0.01 * ridge(r - 0.086, 0.006)
                + 0.008 * ridge(r - 0.277, 0.006) * (0.55 + 0.45 * np.cos(a * 48)))

    def face_col(x, z):
        r = np.hypot(x, z) + 1e-6
        a = np.arctan2(z, x)
        m1, m2 = rays(r, a)
        lac = np.array([0.4, 0.035, 0.03]) * (0.8 + 0.2 * (r / R))[..., None]
        wisp = np.sin(r * 70 + 2.5 * np.sin(a * 16 + r * 20))
        col = np.where(((wisp > 0.88) & (r > 0.1) & (r < 0.265))[..., None], np.array([0.95, 0.42, 0.08]), lac)
        g = np.array([1.0, 0.76, 0.3])
        col = np.where(((m1 > 0.35) | (m2 > 0.35))[..., None], g * (0.8 + 0.2 * np.maximum(m1, m2))[..., None], col)
        col = np.where((ridge(r - 0.086, 0.006) > 0.4)[..., None], g, col)
        inner = r < 0.08
        star = inner & (np.cos(a * 8) > 0.75 - 0.0 * r)
        col = np.where(inner[..., None], np.array([0.06, 0.03, 0.03]), col)
        col = np.where(star[..., None], g * 0.85, col)
        col = np.where((ridge(r - 0.277, 0.006) > 0.4)[..., None], g, col)
        return col

    Rr, A, S = polar(0.003, R, 56, 208)
    parts = [relief('face', Rr * np.cos(A), Rr * np.sin(A), face_h(Rr, A), face_col, 0.3, 0.35, 0.0, 0.0, None, 1024)]
    # crown of flame: the outer edge follows the tongues exactly; they curl as they rise
    K, L = 20, 0.13
    na, nr = 320, 12
    s_ = np.linspace(0, 1, nr)[:, None] * np.ones((1, na + 1))
    a_ = np.ones((nr, 1)) * np.linspace(0, TAU, na + 1)[None, :]
    p = (a_ * K / TAU) % 1.0
    idx = np.floor(a_ * K / TAU)
    tri = 1 - np.abs(2 * p - 1)
    F = 0.012 + np.where(idx % 2 == 0, L, L * 0.62) * tri ** 1.35
    rr = (R - 0.012) + s_ * F
    aa = a_ + 0.1 * s_ ** 1.6
    Hc = 0.012 * (1 - s_) + 0.006 * tri * (1 - s_)

    def flame_col(x, z):
        t = np.clip((np.hypot(x, z) - (R - 0.01)) / L, 0, 1)
        c = lerp3((0.75, 0.06, 0.02), (1.0, 0.42, 0.05), np.clip(t * 2, 0, 1))
        return np.where((t > 0.5)[..., None], lerp3((1.0, 0.42, 0.05), (1.0, 0.86, 0.35), (t - 0.5) * 2), c)

    parts.append(relief('flames', rr * np.cos(aa), rr * np.sin(aa), Hc, flame_col, 0.4, 0.0, 0.012, 0.008, None, 512, 1.3))
    parts.append(ring_xz('rim', R, -0.004, 0.013, gold, 120))
    for k in range(16):
        a = k / 16 * TAU + TAU / 32
        parts.append(sphere('stud', 0.01, ruby, (math.cos(a) * R, -0.018, math.sin(a) * R), 8))
    # tiered boss
    parts.append(facing(loft('boss', [(0, circle(0.072, 32)), (0.018, circle(0.068, 32)), (0.026, circle(0.05, 32)), (0.04, circle(0.046, 32)),
                                      (0.05, circle(0.03, 32)), (0.056, circle(0.001, 32))], gold, True), -dome(0.0) + 0.005))
    parts.append(ring_xz('jadering', 0.05, -0.075 - 0.03, 0.007, jade, 48))
    parts.append(sphere('heart', 0.022, ruby, (0, -0.075 - 0.052, 0), 14))
    for k in range(8):
        a = k / 8 * TAU
        r = 0.245
        parts.append(sphere('raygem', 0.009, ruby, (math.cos(a) * r, -dome(r) - 0.02, math.sin(a) * r), 8))
    # pendant: a short chain and a red crystal under the rim
    top = Vector((0, -0.01, -R - 0.012))
    for k in range(5):
        c = top + Vector((0, 0, -0.016 * k - 0.008))
        if k % 2:
            pts = [c + Vector((0, math.cos(b) * 0.009, math.sin(b) * 0.009)) for b in (j / 10 * TAU for j in range(11))]
        else:
            pts = [c + Vector((math.cos(b) * 0.009, 0, math.sin(b) * 0.009)) for b in (j / 10 * TAU for j in range(11))]
        parts.append(tube('link', pts, 0.0025, gold, 5, True, 1.0, False))
    cz = top.z - 0.09
    parts.append(place(loft('cap', [(0, circle(0.004, 8)), (0.015, circle(0.016, 8)), (0.02, circle(0.012, 8))], gold, True), (0, -0.01, cz + 0.01), (math.pi, 0, 0)))
    parts.append(place(crystal('crys', 0.11, 0.022, crys), (0, -0.01, cz - 0.005), (math.pi, 0, 0)))
    parts += round_back(R)
    export('shield_round_3', parts)


# ================================================================== IRON KNIGHT: KITE SHIELDS
def kite_hw(z, w, top, bottom):
    z = np.asarray(z, float)
    ct = np.clip(np.where(z >= 0, z / top, z / bottom), -1, 1)
    st = np.sqrt(np.maximum(0, 1 - ct ** 2))
    return np.maximum(w * st * (1 - np.maximum(0, -ct) ** 1.5 * 0.88), 1e-4)


class Kite:
    """A kite (heater) shield face: exact outline, domed across, the painting
    col_fn(x, z) in world units. ys(x, z) is the face's depth for placing trim."""
    def __init__(self, w, top, bottom, bulge=0.065):
        self.w, self.top, self.bottom, self.bulge = w, top, bottom, bulge

    def hw(self, z):
        return kite_hw(z, self.w, self.top, self.bottom)

    def ys(self, x, z, off=0.0):
        u = np.clip(x / self.hw(z), -1, 1)
        return float(-(0.01 + self.bulge * (1 - u * u)) - off)

    def face(self, name, col_fn, rough, metal, tex=1024):
        Z = np.linspace(-self.bottom, self.top, 110)[:, None] * np.ones((1, 57))
        U = np.ones((110, 1)) * np.linspace(-1, 1, 57)[None, :]
        X = U * self.hw(Z)
        return relief(name, X, Z, 0.01 + self.bulge * (1 - U * U), col_fn, rough, metal, 0.0, 0.022, None, tex)

    def outline(self, scale=1.0, off=0.004, n=120):
        pts = []
        for i in range(n + 1):
            t = i / n * TAU
            z = math.cos(t)
            z = self.top * z if z > 0 else self.bottom * z
            x = float(self.hw(z)) * (1 if math.sin(t) >= 0 else -1) * scale
            z *= scale
            pts.append((x, self.ys(x, z) + off, z))
        return pts

    def path(self, xz, off=0.006):
        return [(x, self.ys(x, z, off), z) for x, z in xz]

    def back(self):
        back = mat('ShieldBack', (0.25, 0.16, 0.09), 0.8)
        parts = [place(cyl('handle', -0.07, 0.07, 0.012, 0.012, back, 8), (0, 0.06, 0), (0, math.pi / 2, 0))]
        for s in (-1, 1):
            parts.append(place(cyl('post', 0.0, 0.05, 0.012, 0.012, back, 8), (s * 0.06, 0.012, 0), (-math.pi / 2, 0, 0)))
        return parts


def shield_oak():
    """Lv 1: Oak Heater: oak planks with two riveted iron straps, an iron boss,
    an iron rim and a pointed foot."""
    reset()
    k = Kite(0.25, 0.3, 0.52)
    iron = mat('RimIron', (0.3, 0.3, 0.32), 0.45, 1.0)
    parts = [k.face('oak', lambda x, z: _oak((x + k.w) / (2 * k.w), (z + k.bottom) / (k.top + k.bottom), False), 0.75, 0.0)]
    parts.append(tube('rim', k.outline(), 0.013, iron, 7, True, 1.0, False))
    for zz in (0.16, -0.14):
        hw = float(k.hw(zz)) * 0.97
        xs = [-hw + i / 20 * 2 * hw for i in range(21)]
        parts.append(tube('strap', k.path([(x, zz) for x in xs], 0.004), 0.016, iron, 6, True, 0.3))
        for x in xs[1:-1:3]:
            parts.append(sphere('rivet', 0.0075, iron, (x, k.ys(x, zz, 0.011), zz), 6))
    parts.append(facing(loft('boss', [(0, circle(0.055, 20)), (0.015, circle(0.05, 20)), (0.03, circle(0.03, 20)), (0.036, circle(0.001, 20))], iron, True), k.ys(0, 0.0) + 0.002))
    for a in range(4):
        ang = a / 4 * TAU + TAU / 8
        x, z = math.cos(ang) * 0.06, math.sin(ang) * 0.06
        parts.append(sphere('brivet', 0.008, iron, (x, k.ys(x, z, 0.004), z), 6))
    parts.append(loft('foot', [(-k.bottom - 0.04, circle(0.001, 8)), (-k.bottom + 0.01, circle(0.016, 8)), (-k.bottom + 0.03, circle(0.012, 8))], iron, True))
    parts += k.back()
    export('shield_kite_1', parts)


def lion_h(x, z):
    x, z = x / 1.2, z / 1.2                       # the head fills the medallion
    r = np.hypot(x, z) + 1e-6
    a = np.arctan2(z, x)
    h = 0.012 * sstep(0.1, 0.085, r)
    tuft = 0.5 + 0.5 * np.cos(a * 16 + 0.5 * np.sin(r * 90))
    h = h + 0.016 * sstep(0.098, 0.08, r) * sstep(0.03, 0.05, r) * (0.45 + 0.55 * tuft)
    h = h + 0.03 * blob(x, z, 0, 0.0, 0.046, 0.056)
    for s in (-1, 1):
        h = h + 0.01 * ridge(seg_d(x, z, s * 0.006, 0.022, s * 0.038, 0.03), 0.006)
        h = h - 0.007 * blob(x, z, s * 0.021, 0.012, 0.008, 0.005)
        h = h + 0.014 * blob(x, z, s * 0.012, -0.03, 0.017, 0.015)
        h = h + 0.014 * blob(x, z, s * 0.044, 0.048, 0.013, 0.013)
    h = h + 0.012 * blob(x, z, 0, -0.012, 0.011, 0.009)
    h = h - 0.01 * ridge(np.abs(z + 0.05 - 3 * x * x), 0.004) * sstep(0.035, 0.025, np.abs(x))
    return h


def shield_lion():
    """Lv 8: Lion Kite: quartered azure and silver with a fine lozenge
    damask, a raised gilt cross with scroll ends, a gold lion medallion on red
    enamel, steel and gilt rims, a fleur crest and a steel foot."""
    reset()
    k = Kite(0.27, 0.32, 0.56)
    steel = mat('RimSteel', (0.78, 0.79, 0.83), 0.22, 1.0)
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.22, 1.0)
    enamel = mat('RedEnamel', (0.55, 0.04, 0.05), 0.25, 0.1)
    CZ = 0.06

    def col(x, z):
        blue = np.array([0.08, 0.17, 0.5])
        silver = np.array([0.82, 0.83, 0.86])
        q = (x > 0) ^ (z > CZ)
        base = np.where(q[..., None], silver, blue)
        loz = (np.abs(np.sin((x + z) * 60)) < 0.07) | (np.abs(np.sin((x - z) * 60)) < 0.07)
        base = base * np.where(loz[..., None], 0.82, 1.0)
        hw = kite_hw(z, k.w, k.top, k.bottom)
        border = (np.abs(x) > hw - 0.03)
        return np.where(border[..., None], np.array([0.12, 0.1, 0.12]), base)

    parts = [k.face('lion', col, 0.35, 0.3)]
    parts.append(tube('rim', k.outline(), 0.015, steel, 8, True, 1.0, False))
    parts.append(tube('rim2', k.outline(0.9, 0.0), 0.006, gold, 6, True, 1.0, False))
    # raised gilt cross with scroll ends
    vz = [(-k.bottom * 0.78) + i / 30 * (k.top * 0.82 + k.bottom * 0.78) for i in range(31)]
    parts.append(tube('crossv', k.path([(0, z) for z in vz], 0.006), 0.017, gold, 6, True, 0.35))
    hw = float(k.hw(CZ)) * 0.82
    parts.append(tube('crossh', k.path([(-hw + i / 24 * 2 * hw, CZ) for i in range(25)], 0.006), 0.017, gold, 6, True, 0.35))
    for (ex, ez, ang) in ((0, vz[-1], math.pi / 2), (0, vz[0], -math.pi / 2), (hw, CZ, 0.0), (-hw, CZ, math.pi)):
        ox, oz = math.cos(ang), math.sin(ang)
        tx, tz = -oz, ox
        for sg in (-1, 1):
            cx, cz = ex + ox * 0.012 + tx * sg * 0.022, ez + oz * 0.012 + tz * sg * 0.022
            d = (ex - cx, ez - cz)
            sp = spiral(cx, cz, math.hypot(*d), 1.0, math.atan2(d[1], d[0]), sg if ang in (0.0, math.pi / 2) else -sg, 18, 0.75)
            parts.append(tube('scroll', k.path(sp, 0.008), [0.007 - 0.0045 * i / 18 for i in range(19)], gold, 6))
    # medallion: red enamel disc, gold ring, lion head in relief
    yc = k.ys(0, CZ)
    parts.append(place(cyl('enamel', 0.0, 0.012, 0.13, 0.13, enamel, 40), (0, yc - 0.012, CZ), (math.pi / 2, 0, 0)))
    parts.append(ring_xz('medring', 0.132, yc - 0.012, 0.009, gold, 64, 0.0, CZ))
    X, Z = np.meshgrid(np.linspace(-0.12, 0.12, 96), np.linspace(-0.12, 0.12, 96))
    keep = np.hypot(X, Z) < 0.119

    def lion_col(x, z):
        h = lion_h(x, z)
        g = np.array([0.96, 0.73, 0.3]) * (0.6 + 0.4 * np.clip(h / 0.035, 0, 1))[..., None]
        xs, zs = x / 1.2, z / 1.2
        face = blob(xs, zs, 0, 0.0, 0.046, 0.056) > 0.35
        return np.where(face[..., None], g * np.array([1.02, 1.0, 0.85]), g * np.array([0.9, 0.78, 0.62]))

    parts.append(place(relief('lionhead', X, Z, lion_h(X, Z), lion_col, 0.28, 1.0, 0.0, 0.006, keep, 512), (0, yc - 0.016, CZ)))
    for s in (-1, 1):
        parts.append(sphere('lioneye', 0.006, enamel, (s * 0.025, yc - 0.016 - 0.03, CZ + 0.015), 6))
    # fleur crest at the top and a steel foot
    tz = k.top
    parts.append(tube('fleur', [(0, -0.01, tz - 0.02), (0, -0.012, tz + 0.04), (0, -0.01, tz + 0.09)], [0.016, 0.014, 0.001], gold, 7, True, 0.45))
    for s in (-1, 1):
        sp = spiral(s * 0.04, tz + 0.03, 0.04, 0.8, math.pi if s > 0 else 0.0, -s, 16, 0.7)
        parts.append(tube('fleurc', [(x, -0.01, z) for x, z in sp], [0.011 - 0.008 * i / 16 for i in range(17)], gold, 6, True, 0.6))
    parts.append(sphere('fleurb', 0.016, gold, (0, -0.012, tz + 0.005), 8))
    parts.append(loft('foot', [(-k.bottom - 0.06, circle(0.001, 8)), (-k.bottom + 0.01, circle(0.018, 8)), (-k.bottom + 0.03, circle(0.013, 8))], steel, True))
    parts += k.back()
    export('shield_kite_2', parts)


def shield_aegis():
    """Lv 20: Aegis of Dawn: pearl-white field with gold filigree, a raised gold
    sunburst medallion with a radiant sun gem, sculpted gold-and-pearl wings,
    four rose-crystal blades fanning out behind, beaded gold rim and a gem foot."""
    reset()
    k = Kite(0.28, 0.34, 0.6)
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.18, 1.0)
    pearl = mat('PearlFeather', (0.95, 0.93, 0.88), 0.3, 0.2)
    sun = mat('SunGem', (1.0, 0.72, 0.25), 0.05, 0.0, None, (1.0, 0.6, 0.15), 2.0)
    rose = mat('RoseCrystal', (1.0, 0.5, 0.7), 0.08, 0.0, None, (0.9, 0.25, 0.5), 0.8)
    CZ = 0.08

    def col(x, z):
        white = np.array([0.93, 0.91, 0.86])
        g = np.array([0.95, 0.74, 0.32])
        fil = np.abs(np.sin(x * 40 + 3 * np.sin(z * 25))) < 0.06
        fil |= np.abs(np.sin(z * 40 + 3 * np.sin(x * 25))) < 0.05
        col = np.where(fil[..., None], g, white)
        hw = kite_hw(z, k.w, k.top, k.bottom)
        border = (np.abs(x) > hw - 0.028) | (z > k.top - 0.03)
        return np.where(border[..., None], g, col)

    parts = [k.face('aegis', col, 0.3, 0.25)]
    parts.append(tube('rim', k.outline(), 0.016, gold, 8, True, 1.0, False))
    ol = k.outline(0.93, 0.0, 64)
    for p in ol[:-1]:
        parts.append(sphere('bead', 0.0065, gold, (p[0], p[1] - 0.006, p[2]), 6))
    # sunburst medallion
    yc = k.ys(0, CZ)
    X, Z = np.meshgrid(np.linspace(-0.13, 0.13, 90), np.linspace(-0.13, 0.13, 90))
    r = np.hypot(X, Z)
    a = np.arctan2(Z, X)

    def sun_h(r, a):
        da = ((a * 16 / TAU) % 1.0 - 0.5) * TAU / 16 * r
        ray = ridge(da, 0.002 + 0.012 * np.clip(1 - r / 0.13, 0, 1)) * sstep(0.035, 0.05, r)
        return 0.006 + 0.016 * ray * np.where(np.floor(a * 16 / TAU) % 2 == 0, 1.0, 0.65) + 0.022 * sstep(0.045, 0.03, r) + 0.006 * ridge(r - 0.042, 0.004)

    def sun_col(x, z):
        rr = np.hypot(x, z)
        h = sun_h(rr, np.arctan2(z, x))
        return np.array([1.0, 0.77, 0.33]) * (0.6 + 0.4 * np.clip(h / 0.022, 0, 1))[..., None]

    parts.append(place(relief('sun', X, Z, sun_h(r, a), sun_col, 0.22, 1.0, 0.0, 0.008, r < 0.128, 512), (0, yc - 0.004, CZ)))
    parts.append(sphere('sungem', 0.03, sun, (0, yc - 0.03, CZ), 16, 0.7))
    # wings: a fan of long pearl primaries with gold coverts over them, from a shoulder on each side
    for s in (-1, 1):
        sh = Vector((s * 0.17, 0.004, 0.2))
        for layer, (cnt, lmin, lmax, wid, m_a, m_b, dy) in enumerate(((8, 0.24, 0.42, 0.034, pearl, gold, 0.02), (6, 0.14, 0.24, 0.03, gold, pearl, 0.0))):
            for j in range(cnt):
                t = j / (cnt - 1)
                ang = math.radians(-12 + t * 92)
                ln = lmin + (lmax - lmin) * math.sin(t * math.pi * 0.85 + 0.25)
                d = Vector((s * math.cos(ang), 0, math.sin(ang)))
                side = Vector((-d.z * s, 0, d.x * s)) * s
                b0 = sh + d * 0.02 + Vector((0, dy - j * 0.002, 0))
                pts = [b0, b0 + d * ln * 0.35 + Vector((0, 0.006, 0)), b0 + d * ln * 0.75 - side * 0.012 + Vector((0, 0.012, 0)), b0 + d * ln - side * 0.03 + Vector((0, 0.018, 0))]
                parts.append(tube('feather', pts, [wid * 0.45, wid, wid * 0.8, 0.002], m_a if j % 2 == 0 else m_b, 8, True, 0.16))
                parts.append(tube('shaft', [p + Vector((0, -0.004, 0)) for p in pts[:3]] + [pts[3] + Vector((0, -0.004, 0)) - d * 0.02], 0.003, gold, 5))
        parts.append(sphere('shoulder', 0.034, gold, (s * 0.17, -0.02, 0.2), 12, 0.8))
        parts.append(sphere('shgem', 0.016, rose, (s * 0.17, -0.045, 0.2), 10))
    # rose-crystal blades behind, fanning out diagonally
    for s in (-1, 1):
        for (bz, ang, ln) in ((-0.05, -20, 0.34), (-0.25, -45, 0.3)):
            b = Vector((s * 0.1, 0.022, bz))
            d = Vector((s * math.cos(math.radians(ang)), 0, math.sin(math.radians(ang))))
            parts.append(tube('blade', [b, b + d * ln * 0.4, b + d * ln * 0.85, b + d * ln], [0.04, 0.042, 0.02, 0.001], rose, 4, False, 0.28))
            parts.append(sphere('collar', 0.02, gold, tuple(b + d * 0.1 + Vector((0, -0.01, 0))), 8, 0.6))
    # filigree scrolls around the medallion
    for (cx, cz, sg) in ((-0.1, -0.12, 1), (0.1, -0.12, -1), (-0.07, -0.3, 1), (0.07, -0.3, -1)):
        sp = spiral(cx, cz, 0.045, 1.3, math.pi / 2, sg, 26, 0.85)
        parts.append(tube('fil', k.path(sp, 0.004), [0.006 - 0.004 * i / 26 for i in range(27)], gold, 6))
    # crown spikes above the top and a gem foot
    for x, h in ((0.0, 0.12), (-0.07, 0.08), (0.07, 0.08)):
        z0 = float(k.top) * math.sqrt(max(0.0, 1 - (x / k.w) ** 2)) - 0.02
        parts.append(tube('spike', [(x, 0.0, z0), (x * 1.3, -0.002, z0 + h)], [0.016, 0.001], gold, 6, True, 0.45))
    parts.append(loft('foot', [(-k.bottom - 0.05, circle(0.001, 8)), (-k.bottom + 0.01, circle(0.018, 8)), (-k.bottom + 0.03, circle(0.012, 8))], gold, True))
    parts.append(sphere('footgem', 0.014, sun, (0, -0.03, -k.bottom + 0.06), 10))
    parts += k.back()
    export('shield_kite_3', parts)


# ================================================================== WIND ARCHER: BOWS
def bow_curve(h, depth, recurve, n=33):
    """Points of a bow limb in the Y-Z plane (string on -Y), grip at the origin."""
    pts = []
    for i in range(n):
        t = i / (n - 1) * 2 - 1
        z = t * h
        y = -depth * t * t
        a = abs(t)
        if recurve and a > 0.72:
            k = (a - 0.72) / 0.28
            y += recurve * k * k            # tips flick forward (+Y), away from the string
        pts.append((0, y, z))
    return pts


def limb_radii(n, r0, r1):
    return [r0 * (1 - abs(i / (n - 1) * 2 - 1)) + r1 * abs(i / (n - 1) * 2 - 1) for i in range(n)]


def bow_frame(pts):
    """Per point: the unit tangent and the back normal (away from the string)."""
    out = []
    for i in range(len(pts)):
        a = Vector(pts[max(0, i - 1)])
        b = Vector(pts[min(len(pts) - 1, i + 1)])
        t = (b - a).normalized()
        out.append((t, Vector((0, t.z, -t.y))))
    return out


def side_plate(name, base, t, b, outline, thick, m):
    """A plate in the bow's plane (thin across X): outline in (along t, along b)."""
    pts = [(base + t * u + b * v) for u, v in outline]
    o = plate(name, [(p.y, p.z) for p in pts], thick, m)
    bpy.context.view_layer.update()
    o.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'Z') @ o.matrix_world
    return o


def limb_band(name, pts, rad, i, m, k=1.18, flat=0.6):
    return tube(name, [pts[i - 1], pts[i], pts[i + 1]], [rad[i] * k] * 3, m, 8, True, flat)


def tip_curl(name, p, t, b, r0, turns, m, rad0, sign=1):
    """A scroll curling from the tip toward the back."""
    c = p + b * r0
    out = []
    n = 22
    a0 = math.atan2(-1.0, 0.0)          # start at p, i.e. at -b from the centre
    for i in range(n + 1):
        s = i / n
        a = a0 + sign * s * turns * TAU
        rr = r0 * (1 - 0.7 * s)
        out.append(c + (t * math.cos(a) + b * math.sin(a)) * rr)
    return tube(name, out, [rad0 * (1 - 0.7 * i / n) for i in range(n + 1)], m, 7)


def bow_hunter():
    """Lv 1: a carved yew self bow: a flat stave with a slight recurve, a cord-
    wrapped leather grip, sinew bindings, horn nocks, a linen string and a
    small feather charm."""
    reset()
    yew = mat('Yew', (0.58, 0.36, 0.16), 0.5)
    sap = mat('Sapwood', (0.86, 0.74, 0.5), 0.55)
    leather = mat('Leather', (0.3, 0.17, 0.08), 0.75)
    cord = mat('Cord', (0.55, 0.42, 0.25), 0.8)
    sinew = mat('Sinew', (0.78, 0.66, 0.45), 0.6)
    horn = mat('Horn', (0.85, 0.8, 0.65), 0.35)
    linen = mat('Linen', (0.9, 0.86, 0.75), 0.8)
    feather = mat('Feather', (0.5, 0.36, 0.22), 0.7)
    fw = mat('FeatherTip', (0.92, 0.9, 0.85), 0.7)
    pts = bow_curve(0.62, 0.1, 0.035, 45)
    rad = limb_radii(len(pts), 0.024, 0.01)
    fr = bow_frame(pts)
    parts = [tube('stave', pts, rad, yew, 10, True, 0.55)]
    parts.append(tube('sap', [Vector(p) - fr[i][1] * rad[i] * 0.42 for i, p in enumerate(pts)][3:-3], [r * 0.7 for r in rad[3:-3]], sap, 8, True, 0.35))
    parts += wrapped_grip('grip', -0.075, 0.075, 0.027, leather, cord, 8, 10)
    for i in (9, 15, 29, 35):
        parts.append(limb_band('bind', pts, rad, i, sinew, 1.22))
    for end, nb in ((0, 1), (-1, -2)):
        p, q = Vector(pts[end]), Vector(pts[nb])
        d = (p - q).normalized()
        parts.append(tube('nock', [p - d * 0.01, p + d * 0.03, p + d * 0.045 + fr[end][1] * 0.012], [0.012, 0.009, 0.003], horn, 8))
    parts.append(tube('string', [pts[1], pts[-2]], 0.0025, linen, 4))
    # feather charm hanging from the lower limb
    a = Vector(pts[12]) + Vector((0.0, 0.01, 0))
    parts.append(tube('charmc', [a, a + Vector((0.01, 0.02, -0.05)), a + Vector((0.012, 0.025, -0.09))], 0.002, cord, 5))
    bead = a + Vector((0.012, 0.025, -0.095))
    parts.append(sphere('bead', 0.009, mat('Turquoise', (0.2, 0.65, 0.6), 0.3), tuple(bead), 8))
    for k_, dx in enumerate((-0.012, 0.012)):
        f0 = bead + Vector((dx * 0.5, 0, -0.008))
        f1 = f0 + Vector((dx * 0.8, 0.005, -0.05))
        f2 = f0 + Vector((dx * 1.6, 0.01, -0.1))
        parts.append(tube('feather', [f0, f1, f2], [0.003, 0.011, 0.002], feather, 6, True, 0.25))
        parts.append(tube('ftip', [f1 + (f2 - f1) * 0.55, f2], [0.008, 0.001], fw, 6, True, 0.25))
    export('bow_1', parts)


def bow_crimson():
    """Lv 8: Crimson Lacquer Recurve: deep red lacquered limbs edged in gold,
    stepped gold fret guards with red enamel, gold scroll tips, a black grip
    with gold caps, a sapphire set in the riser and a red silk tassel."""
    reset()
    lac = mat('RedLacquer', (0.5, 0.04, 0.03), 0.28, 0.1)
    gold = mat('Gilt', (0.95, 0.72, 0.3), 0.22, 1.0)
    enamel = mat('RedEnamel', (0.5, 0.03, 0.03), 0.3)
    black = mat('BlackWrap', (0.06, 0.05, 0.05), 0.6)
    sapph = mat('Sapphire', (0.1, 0.3, 0.95), 0.05, 0.0, None, (0.1, 0.3, 1.0), 0.9)
    silk = mat('RedSilk', (0.75, 0.06, 0.05), 0.6)
    string = mat('String', (0.88, 0.82, 0.7), 0.8)
    pts = bow_curve(0.66, 0.22, 0.075, 53)
    rad = limb_radii(len(pts), 0.026, 0.011)
    fr = bow_frame(pts)
    n = len(pts)
    parts = [tube('limb', pts, rad, lac, 10, True, 1.3)]
    for sx in (-1, 1):       # gold edges on both sides of the limbs
        parts.append(tube('edge', [Vector(p) + Vector((sx * rad[i] * 0.92, 0, 0)) for i, p in enumerate(pts)][4:-4], [0.0045] * (n - 8), gold, 6, True, 2.4))
    parts += wrapped_grip('grip', -0.08, 0.08, 0.029, black, gold, 6, 12)
    for z in (-0.085, 0.085):
        parts.append(place(cyl('cap', -0.01, 0.01, 0.033, 0.033, gold, 14, 1.15), (0, 0, z)))
    # stepped fret guards on the back of each limb
    fret = [(-0.05, 0.0), (0.05, 0.0), (0.05, 0.035), (0.032, 0.05), (0.032, 0.07), (0.062, 0.07), (0.062, 0.1),
            (-0.012, 0.1), (-0.012, 0.07), (0.012, 0.07), (0.012, 0.05), (-0.05, 0.025)]
    inner = [(u * 0.62 + 0.004, v * 0.62 + 0.015) for u, v in fret]
    for i, sc in ((n // 2 - 12, 1.55), (n // 2 + 12, 1.55), (n // 2 - 20, 1.0), (n // 2 + 20, 1.0)):
        t, b = fr[i]
        if i < n // 2:
            t = -t                                 # point toward the tip
        base = Vector(pts[i]) + b * rad[i] * 0.4
        parts.append(side_plate('fret', base, t, b, [(u * sc, v * sc) for u, v in fret], 0.014, gold))
        parts.append(side_plate('fretin', base, t, b, [(u * sc, v * sc) for u, v in inner], 0.02, enamel))
        parts.append(limb_band('fband', pts, rad, i, gold, 1.25, 1.3))
    for i in (n // 2 - 6, n // 2 + 6, 8, n - 9, 12, n - 13):
        parts.append(limb_band('band', pts, rad, i, gold, 1.2, 1.3))
    # gold scroll tips
    for end, nb, sg in ((0, 1, 1), (n - 1, n - 2, -1)):
        p, q = Vector(pts[end]), Vector(pts[nb])
        d = (p - q).normalized()
        b = Vector((0, d.z, -d.y)) * (-sg)
        if b.y < 0:
            b = -b
        parts.append(tube('tipstem', [p - d * 0.01, p + d * 0.035], [0.012, 0.01], gold, 8))
        parts.append(tip_curl('curl', p + d * 0.035, d, b, 0.04, 1.2, gold, 0.012, 1 if d.z > 0 else -1))
    # sapphire in a gold bezel on the back of the riser
    parts.append(place(cyl('bezel', 0.0, 0.012, 0.026, 0.022, gold, 20), (0, 0.022, 0.12), (-math.pi / 2, 0, 0)))
    parts.append(sphere('sapph', 0.017, sapph, (0, 0.04, 0.12), 12, 0.8))
    parts += tassel('ts', (0, -0.0, -0.1), 0.16, silk, gold)
    tips = [Vector(pts[0]) + (Vector(pts[0]) - Vector(pts[1])).normalized() * 0.03, Vector(pts[-1]) + (Vector(pts[-1]) - Vector(pts[-2])).normalized() * 0.03]
    parts.append(tube('string', [tips[0], tips[1]], 0.0026, string, 4))
    export('bow_2', parts)


def bow_dragon():
    """Lv 20: Celestial Dragon Bow: gold limbs inlaid with blue enamel on both faces, swept
    blade fins, great curled finials, a gold dragon head with ruby eyes, horns
    and whiskers above the grip, a sapphire orb in gold claws below it, pale
    cloud ribbons and a glowing string."""
    reset()
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.18, 1.0)
    blue = mat('BlueEnamel', (0.06, 0.2, 0.62), 0.2, 0.1, None, (0.05, 0.15, 0.5), 0.35)
    ruby = mat('RubyEye', (0.9, 0.08, 0.05), 0.08, 0.0, None, (1.0, 0.15, 0.05), 1.5)
    orb = mat('SkyOrb', (0.25, 0.5, 1.0), 0.04, 0.0, None, (0.3, 0.55, 1.0), 1.4)
    ribbon = mat('CloudSilk', (0.6, 0.86, 1.0), 0.55)
    wrap = mat('BlueWrap', (0.08, 0.12, 0.3), 0.6)
    stringm = mat('StarString', (0.6, 0.8, 1.0), 0.3, 0.0, None, (0.4, 0.65, 1.0), 2.0)
    pts = bow_curve(0.76, 0.24, 0.085, 61)
    n = len(pts)
    rad = limb_radii(n, 0.026, 0.011)
    fr = bow_frame(pts)
    parts = [tube('limb', pts, rad, gold, 10, True, 1.35)]
    for sx in (-1, 1):
        parts.append(tube('enamel', [Vector(p) + Vector((sx * rad[i] * 0.8, 0, 0)) for i, p in enumerate(pts)][4:-4], [r * 0.42 for r in rad[4:-4]], blue, 8, True, 2.2))
    # swept blade fins along the back
    fin = [(-0.045, 0.0), (0.035, 0.0), (0.07, 0.04), (0.12, 0.115), (0.05, 0.075), (0.005, 0.055), (-0.03, 0.03)]
    for i, sc in ((n // 2 - 11, 1.7), (n // 2 - 21, 1.3), (n // 2 + 11, 1.7), (n // 2 + 21, 1.3)):
        t, b = fr[i]
        if i < n // 2:
            t = -t
        base = Vector(pts[i]) + b * rad[i] * 0.3
        parts.append(side_plate('fin', base, t, b, [(u * sc, v * sc) for u, v in fin], 0.009, gold))
        parts.append(side_plate('finin', base, t, b, [(u * sc * 0.6 + 0.012, v * sc * 0.6 + 0.012) for u, v in fin], 0.013, blue))
        parts.append(limb_band('fband', pts, rad, i, gold, 1.3, 1.35))
    for i in (6, n - 7, n // 2 - 16, n // 2 + 16, n // 2 - 6, n // 2 + 6):
        parts.append(limb_band('band', pts, rad, i, gold, 1.25, 1.35))
    # great curled finials with a small spike
    for end, nb in ((0, 1), (n - 1, n - 2)):
        p, q = Vector(pts[end]), Vector(pts[nb])
        d = (p - q).normalized()
        b = Vector((0, 1, 0))
        parts.append(tube('tipstem', [p - d * 0.01, p + d * 0.03], [0.013, 0.011], gold, 8))
        parts.append(tip_curl('curl', p + d * 0.03, d, b, 0.055, 1.35, gold, 0.014, 1 if d.z > 0 else -1))
        parts.append(tube('spike', [p + d * 0.03 + b * 0.004, p + d * 0.1 - b * 0.012], [0.008, 0.001], gold, 6, True, 0.4))
    # grip
    parts += wrapped_grip('grip', -0.07, 0.07, 0.03, wrap, gold, 7, 12)
    for z in (-0.075, 0.075):
        parts.append(place(cyl('cap', -0.009, 0.009, 0.034, 0.034, gold, 14, 1.15), (0, 0, z)))
    # dragon head above the grip, facing outward (+Y)
    hz, hy = 0.12, 0.012
    n_head = len(parts)
    head = loft('head', [(0, circle(0.036, 14, 1.0, 1.15)), (0.03, circle(0.04, 14, 1.0, 1.0)), (0.06, circle(0.03, 14, 0.95, 0.75)),
                         (0.09, circle(0.022, 14, 0.9, 0.6)), (0.11, circle(0.016, 14, 1.0, 0.55)), (0.118, circle(0.002, 14))], gold, True)
    head.rotation_euler = (-math.pi / 2, 0, 0)
    head.location = (0, hy, hz)
    parts.append(head)
    jaw = tube('jaw', [(0, hy + 0.035, hz - 0.03), (0, hy + 0.08, hz - 0.035), (0, hy + 0.11, hz - 0.028)], [0.02, 0.013, 0.003], gold, 10, True, 0.7)
    parts.append(jaw)
    for s in (-1, 1):
        parts.append(sphere('eye', 0.0095, ruby, (s * 0.027, hy + 0.06, hz + 0.018), 8))
        parts.append(tube('brow', [(s * 0.02, hy + 0.045, hz + 0.03), (s * 0.033, hy + 0.068, hz + 0.03), (s * 0.03, hy + 0.08, hz + 0.022)], [0.008, 0.007, 0.002], gold, 6))
        parts.append(tube('horn', [(s * 0.022, hy + 0.035, hz + 0.03), (s * 0.04, hy + 0.025, hz + 0.08), (s * 0.045, hy + 0.0, hz + 0.13), (s * 0.035, hy - 0.02, hz + 0.16)],
                          [0.01, 0.008, 0.005, 0.001], gold, 7))
        wb = Vector((s * 0.016, hy + 0.1, hz - 0.005))
        sp = [wb, wb + Vector((s * 0.03, 0.02, -0.01)), wb + Vector((s * 0.06, 0.015, -0.04)), wb + Vector((s * 0.07, -0.005, -0.075)), wb + Vector((s * 0.06, -0.015, -0.09))]
        parts.append(tube('whisker', sp, [0.003, 0.0028, 0.0022, 0.0015, 0.0008], gold, 5))
        parts.append(tube('fang', [(s * 0.012, hy + 0.1, hz - 0.016), (s * 0.012, hy + 0.104, hz - 0.03)], [0.004, 0.0005], mat('Ivory', (0.95, 0.92, 0.82), 0.3), 5))
    for k in range(4):                          # blue mane flames behind the head
        z0 = hz + 0.02 + k * 0.012
        parts.append(tube('mane', [(0, hy + 0.01, z0), (((k % 2) * 2 - 1) * 0.02, hy - 0.002, z0 + 0.05), (((k % 2) * 2 - 1) * 0.03, hy - 0.006, z0 + 0.1 - k * 0.012)],
                          [0.012, 0.009, 0.001], blue, 7, True, 0.35))
    bpy.context.view_layer.update()
    piv = Matrix.Translation((0, 0.0, hz)) @ Matrix.Scale(1.6, 4) @ Matrix.Translation((0, 0.0, -hz))
    for o in parts[n_head:]:
        o.matrix_world = piv @ o.matrix_world
    n_orb = len(parts)
    # sapphire orb in gold claws below the grip
    oc = Vector((0, 0.035, -0.12))
    parts.append(sphere('orb', 0.026, orb, tuple(oc), 16))
    for k in range(4):
        a = k / 4 * TAU + TAU / 8
        c = [Vector((0, 0.008, -0.085)), oc + Vector((math.cos(a) * 0.02, 0.0 + math.sin(a) * 0.012, 0.02)), oc + Vector((math.cos(a) * 0.03, math.sin(a) * 0.028, 0.0)),
             oc + Vector((math.cos(a) * 0.02, math.sin(a) * 0.024, -0.017))]
        parts.append(tube('claw', c, [0.007, 0.006, 0.005, 0.001], gold, 6))
    bpy.context.view_layer.update()
    piv = Matrix.Translation((0, 0.0, -0.085)) @ Matrix.Scale(1.4, 4) @ Matrix.Translation((0, 0.0, 0.085))
    for o in parts[n_orb:]:
        o.matrix_world = piv @ o.matrix_world
    # cloud ribbons
    for s in (-1, 1):
        b0 = Vector((s * 0.014, 0.02, -0.12))
        rp = [b0 + Vector((s * (0.02 + 0.035 * j / 11), 0.03 * math.sin(j * 0.8), -0.032 * j - 0.012 * math.sin(j * 1.1))) for j in range(12)]
        parts.append(tube('ribbon', rp, [0.02] * 11 + [0.004], ribbon, 8, True, 0.18))
    parts.append(tube('string', [pts[1], pts[-2]], 0.003, stringm, 4))
    export('bow_3', parts)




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


# ================================================================== SHIELD GUARD: DAO (single-edged sabres, carried with a shield)
def wedge(w, th, cx=0.0, back=0.5):
    """A single-edged section: the sharp edge at +X, a thick flat spine at -X."""
    return [(cx + w / 2, 0), (cx + w * 0.05, th / 2), (cx - w / 2, th * back), (cx - w / 2, -th * back), (cx + w * 0.05, -th / 2)]


def dao_cx(curve, t):
    return -curve * t * t


def dao_blade(name, length, width_fn, th, m, curve=0.06, steps=30, clip=0.2, back=0.5, grow=0.0, thin=1.0):
    """A sabre blade bending back toward its spine: width_fn(t) along it, the
    last `clip` of it cut from the spine down to the point. `grow` widens it
    on the edge side alone (a bright edge behind a darker blade)."""
    secs = []
    for i in range(steps + 1):
        t = i / steps
        w = width_fn(t)
        s = max(0.0, (t - (1 - clip)) / clip)
        k = 1 - s ** 1.6 * 0.985
        secs.append((t * length, wedge((w + grow) * k, th * thin * (1 - 0.6 * s), dao_cx(curve, t) + w * (1 - k) / 2 + grow / 2, back)))
    return loft(name, secs, m)


def dao_inlay(name, zb, length, curve, t0, t1, w_fn, off_fn, m, th, steps=14):
    """A strip on both flats of a dao, following its curve; off_fn(t): how far from the blade's middle toward the spine."""
    return inlay(name, zb + t0 * length, zb + t1 * length, lambda u: w_fn(t0 + (t1 - t0) * u), m, th,
                 lambda u: dao_cx(curve, t0 + (t1 - t0) * u) - off_fn(t0 + (t1 - t0) * u), steps)


def ring_at(name, c, r, rad, m, tilt=0.0, n=18, sides=6):
    """A loose ring in the blade's plane about `c`, leaning by `tilt`."""
    pts = []
    for k in range(n + 1):
        a = k / n * TAU
        x, z = math.cos(a) * r, math.sin(a) * r
        pts.append((c[0] + x, c[1] + z * math.sin(tilt), c[2] + z * math.cos(tilt)))
    return tube(name, pts, rad, m, sides, cap=False)


def cloth_strip(name, top, length, m, sway=0.03, w=0.02):
    x, y, z = top
    pts = [(x + sway * math.sin(k / 6 * 2.2), y + 0.01 * math.sin(k / 6 * 4.0), z - length * k / 6) for k in range(7)]
    return tube(name, pts, [w, w, w * 0.95, w * 0.9, w * 0.85, w * 0.7, w * 0.3], m, 6, True, 0.12)


def dao_guard():
    """Lv 1: a soldier's willow-leaf sabre: a plain bright blade with one
    groove, an iron disc guard, a cord-bound wooden grip and a ring pommel
    with a strip of red cloth."""
    reset()
    steel = mat('Steel', (0.72, 0.74, 0.77), 0.3, 1.0)
    iron = mat('DarkIron', (0.26, 0.26, 0.28), 0.5, 1.0)
    wood = mat('GripWood', (0.3, 0.17, 0.08), 0.65)
    cord = mat('HempCord', (0.62, 0.52, 0.34), 0.8)
    cloth = mat('RedCloth', (0.62, 0.07, 0.05), 0.75)
    L, C = 0.7, 0.05
    w = lambda t: 0.05 * (0.8 + 0.3 * t)
    parts = [place(dao_blade('b', L, w, 0.008, steel, C), (0, 0, 0.075))]
    parts += dao_inlay('groove', 0.075, L, C, 0.08, 0.7, lambda t: 0.004, lambda t: w(t) * 0.24, iron, 0.008)
    parts.append(loft('guard', [(0.058, circle(0.05, 16, 1.0, 0.62)), (0.066, circle(0.056, 16, 1.0, 0.66)), (0.075, circle(0.05, 16, 1.0, 0.62))], iron, True))
    parts.append(loft('collar', [(0.075, circle(0.024, 10, 1.0, 0.35)), (0.1, circle(0.026, 10, 1.0, 0.3))], iron, True))
    parts += wrapped_grip('grip', -0.13, 0.058, 0.017, wood, cord, 6, 10, 1.12)
    parts.append(loft('cap', [(-0.14, circle(0.019, 10)), (-0.13, circle(0.02, 10))], iron, True))
    parts.append(ring_at('ring', (0, 0, -0.165), 0.026, 0.006, iron))
    parts.append(cloth_strip('cloth', (0, 0, -0.19), 0.2, cloth))
    export('saber_1', parts)


def dao_tiger():
    """Lv 8: an oxtail sabre that widens to a heavy clipped point: dark
    patterned steel with a bright edge and two bronze grooves, a bronze guard
    with four fangs, a tiger-striped grip and an amber pommel."""
    reset()
    dark = mat('PatternSteel', (0.2, 0.22, 0.26), 0.25, 1.0)
    edge = mat('EdgeSteel', (0.85, 0.87, 0.9), 0.15, 1.0)
    bronze = mat('Bronze', (0.72, 0.47, 0.2), 0.3, 1.0)
    orange = mat('TigerOrange', (0.85, 0.42, 0.08), 0.6)
    black = mat('TigerBlack', (0.06, 0.05, 0.05), 0.6)
    amber = mat('Amber', (0.9, 0.5, 0.08), 0.12, 0.0, None, (0.9, 0.42, 0.05), 1.0)
    L, C = 0.76, 0.085
    w = lambda t: 0.05 * (0.82 + 0.85 * t ** 1.5)
    parts = [place(dao_blade('b', L, w, 0.0095, dark, C, 34, 0.24), (0, 0, 0.085))]
    parts.append(place(dao_blade('e', L + 0.003, w, 0.0095, edge, C, 34, 0.24, 0.5, 0.006, 0.42), (0, 0, 0.084)))
    for k, off in enumerate((0.3, 0.16)):
        parts += dao_inlay('groove%d' % k, 0.085, L, C, 0.1, 0.72 - k * 0.08, lambda t: 0.0035, lambda t, off=off: w(t) * off, bronze, 0.0095)
    # the sleeve that grips the blade's root, with a tongue along the spine
    parts.append(loft('sleeve', [(0.085, circle(0.027, 10, 1.0, 0.34)), (0.13, circle(0.026, 10, 1.0, 0.3))], bronze, True))
    parts.append(place(plate('tongue', [(-0.026, 0.0), (-0.01, 0.0), (-0.024, 0.085), (-0.03, 0.08)], 0.012, bronze), (0, 0, 0.125)))
    # guard: a thick oval with a fang at each quarter
    parts.append(loft('guard', [(0.062, circle(0.05, 16, 1.0, 0.7)), (0.074, circle(0.06, 16, 1.0, 0.74)), (0.086, circle(0.048, 16, 1.0, 0.7))], bronze, True))
    for sx, sy in ((1, 0), (-1, 0)):
        parts.append(place(cyl('fang', 0.0, 0.035, 0.011, 0.001, bronze, 8), (sx * 0.05, 0, 0.078), (0, sx * 0.5, 0)))
    for sy in (-1, 1):
        parts.append(sphere('boss', 0.012, amber, (0, sy * 0.036, 0.074), 8, 0.6))
    # tiger-striped grip
    parts.append(cyl('grip', -0.15, 0.062, 0.018, 0.017, orange, 12, 1.12))
    for k in range(7):
        z = -0.135 + k * 0.028
        parts.append(place(cyl('stripe%d' % k, -0.004, 0.004, 0.0195, 0.0195, black, 12, 1.12), (0, 0, z), (0.5 if k % 2 else -0.5, 0, 0)))
    parts.append(loft('pommel', [(-0.2, circle(0.006, 12)), (-0.19, circle(0.024, 12)), (-0.168, circle(0.03, 12)), (-0.15, circle(0.02, 12))], bronze, True))
    for sy in (-1, 1):
        parts.append(sphere('eye', 0.013, amber, (0, sy * 0.024, -0.17), 8))
    parts += tassel('t', (0, 0, -0.2), 0.13, orange, bronze)
    export('saber_2', parts)


def dao_nine_rings():
    """Lv 20: the nine-ring broadsword: a huge gilt-backed blade with nine
    loose gold rings along its spine, a thunder-cloud inlay, a jade guard,
    a red lacquer grip bound in gold and a lightning-gem pommel."""
    reset()
    steel = mat('MirrorSteel', (0.86, 0.88, 0.92), 0.1, 1.0)
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.2, 1.0)
    lac = mat('RedLacquer', (0.5, 0.04, 0.03), 0.25)
    jade = mat('Jade', (0.2, 0.6, 0.42), 0.18, 0.0, None, (0.05, 0.22, 0.12), 0.7)
    gem = mat('StormGem', (0.45, 0.7, 1.0), 0.08, 0.0, None, (0.3, 0.6, 1.0), 2.0)
    silk = mat('GoldSilk', (0.95, 0.7, 0.15), 0.5, 0.0, None, (0.6, 0.4, 0.05), 0.5)
    L, C = 0.84, 0.07
    w = lambda t: 0.075 * (0.9 + 0.55 * t ** 1.3)
    parts = [place(dao_blade('b', L, w, 0.011, steel, C, 36, 0.22), (0, 0, 0.1))]
    # a gold back along the spine and a cloud line down the flat
    parts += dao_inlay('back', 0.1, L, C, 0.0, 0.76, lambda t: 0.012, lambda t: w(t) * 0.42, gold, 0.011, 20)
    parts += dao_inlay('cloud', 0.1, L, C, 0.12, 0.66, lambda t: 0.004, lambda t: w(t) * (0.05 + 0.12 * math.sin(t * TAU * 4.0)), gold, 0.011, 40)
    # nine rings through the spine
    for k in range(9):
        t = 0.08 + k * 0.078
        c = (dao_cx(C, t) - w(t) / 2 - 0.006, 0, 0.1 + t * L)
        parts.append(ring_at('ring%d' % k, c, 0.02, 0.0035, gold, (0.35 if k % 2 else -0.35) + 0.1 * math.sin(k * 1.7), 14, 5))
    # jade guard: a cloud-shaped block with gold rims, and a gilt sleeve on the blade's root
    parts.append(loft('guard', [(0.07, circle(0.055, 18, 1.0, 0.7)), (0.086, circle(0.07, 18, 1.0, 0.74)), (0.1, circle(0.05, 18, 1.0, 0.68))], jade, True))
    parts.append(loft('rim', [(0.083, circle(0.072, 18, 1.0, 0.75)), (0.089, circle(0.072, 18, 1.0, 0.75))], gold, True))
    for s in (-1, 1):
        parts.append(tube('curl%d' % s, [(s * 0.06, 0, 0.086), (s * 0.085, 0, 0.1), (s * 0.09, 0, 0.122), (s * 0.076, 0, 0.13), (s * 0.068, 0, 0.118)], [0.01, 0.009, 0.008, 0.006, 0.003], gold, 6))
    parts.append(loft('sleeve', [(0.1, circle(0.04, 12, 1.0, 0.24)), (0.17, circle(0.036, 12, 1.0, 0.2))], gold, True))
    parts.append(sphere('gem', 0.014, gem, (0, -0.012, 0.135), 8, 0.9))
    parts.append(sphere('gem2', 0.014, gem, (0, 0.012, 0.135), 8, 0.9))
    parts += wrapped_grip('grip', -0.2, 0.07, 0.019, lac, gold, 10, 12, 1.15)
    parts.append(loft('pommel', [(-0.262, circle(0.005, 14)), (-0.25, circle(0.026, 14)), (-0.225, circle(0.034, 14)), (-0.2, circle(0.021, 14))], gold, True))
    for sy in (-1, 1):
        parts.append(sphere('pgem', 0.016, gem, (0, sy * 0.027, -0.227), 10))
    parts += tassel('t', (0, 0, -0.264), 0.16, silk, gold)
    export('saber_3', parts)


# ================================================================== SPEARS (held in both hands; the rear hand's grip at the origin)
def leaf(W, t, swell=0.32):
    """The width of a leaf-shaped spearhead along it."""
    if t < swell:
        return W * (0.42 + 0.58 * math.sin(t / swell * math.pi / 2))
    return W * (1 - 0.86 * ((t - swell) / (1 - swell)) ** 1.25)


def shaft(name, z0, z1, r, m, n=10, taper=0.9):
    return cyl(name, z0, z1, r, r * taper, m, n)


def band(name, z, r, m, h=0.012, n=10):
    return place(cyl(name, -h / 2, h / 2, r, r, m, n), (0, 0, z))


def horsehair(name, z, r, length, m, n=14, cord=None, spread=1.0):
    """A collar of hair hanging round the shaft below the head."""
    parts = [band(name + 'c', z, r * 1.5, cord or m, 0.02)]
    for k in range(n):
        a = k / n * TAU + 0.2 * math.sin(k * 3.1)
        ca, sa = math.cos(a), math.sin(a)
        l = length * (0.8 + 0.25 * math.sin(k * 2.3))
        out = (0.03 + 0.012 * math.sin(k * 1.9)) * spread
        parts.append(tube(name + str(k), [(ca * r * 1.3, sa * r * 1.3, z), (ca * (r + out), sa * (r + out), z - l * 0.45),
                                          (ca * (r + out * 0.8), sa * (r + out * 0.8), z - l)], [0.008, 0.007, 0.002], m, 5))
    return parts


def spear_ash():
    """Lv 1: a soldier's spear: an ash shaft, a leaf-shaped iron head on a
    socket bound with rawhide, a red horsehair collar and an iron shoe."""
    reset()
    ash = mat('AshWood', (0.6, 0.47, 0.28), 0.6)
    iron = mat('DarkIron', (0.3, 0.3, 0.32), 0.45, 1.0)
    steel = mat('Steel', (0.72, 0.74, 0.77), 0.3, 1.0)
    hide = mat('Rawhide', (0.72, 0.62, 0.42), 0.8)
    hair = mat('RedHair', (0.66, 0.07, 0.05), 0.8)
    top = 1.02
    parts = [shaft('shaft', -0.8, top, 0.0155, ash, 10, 0.86)]
    for k in range(4):
        parts.append(band('hide%d' % k, top - 0.02 - k * 0.016, 0.0155, hide, 0.012))
    parts.append(cyl('socket', top, top + 0.1, 0.017, 0.011, iron, 10))
    parts.append(place(blade('head', 0.26, lambda t: leaf(0.062, t), 0.011, steel, 22, None, 0.03), (0, 0, top + 0.09)))
    parts += inlay('rib', top + 0.1, top + 0.3, lambda t: 0.006 * (1 - 0.7 * t), iron, 0.011)
    parts += horsehair('hair', top - 0.085, 0.0155, 0.15, hair, 14, iron)
    parts.append(cyl('shoe', -0.86, -0.8, 0.008, 0.017, iron, 10))
    parts.append(band('grip1', -0.02, 0.0165, hide, 0.16))
    export('spear_1', parts)


def spear_serpent():
    """Lv 8: the serpent spear: a long blued blade that winds like a snake
    and forks at the tip, a brass serpent coiled round the socket, a black
    lacquer shaft with brass bands, a blue collar and a brass spike."""
    reset()
    blue = mat('BluedSteel', (0.16, 0.3, 0.62), 0.18, 1.0)
    edge = mat('EdgeSteel', (0.85, 0.87, 0.9), 0.15, 1.0)
    brass = mat('Brass', (0.85, 0.65, 0.25), 0.28, 1.0)
    lac = mat('BlackLacquer', (0.05, 0.05, 0.06), 0.22)
    hair = mat('BlueHair', (0.1, 0.3, 0.75), 0.7)
    eye = mat('SnakeEye', (0.3, 0.9, 0.4), 0.1, 0.0, None, (0.2, 0.9, 0.3), 1.6)
    top = 1.05
    parts = [shaft('shaft', -0.82, top, 0.016, lac, 12, 0.9)]
    for z in (-0.5, -0.2, 0.2, 0.6, 0.95):
        parts.append(band('band', z, 0.0168, brass, 0.014, 12))
    parts.append(cyl('socket', top, top + 0.12, 0.018, 0.012, brass, 12))
    # the winding blade, a bright edge behind it
    Lh = 0.42
    wind = lambda t: 0.017 * math.sin(t * TAU * 2.25) * (1 - 0.35 * t)
    wd = lambda t: 0.046 * (1 - 0.45 * t)
    parts.append(place(blade('head', Lh, wd, 0.011, blue, 44, wind, 0.02), (0, 0, top + 0.11)))
    parts.append(place(blade('edge', Lh + 0.004, lambda t: wd(t) + 0.006, 0.0045, edge, 44, wind, 0.02), (0, 0, top + 0.109)))
    # the forked tongue at the tip
    zt = top + 0.11 + Lh
    for s in (-1, 1):
        parts.append(tube('fork%d' % s, [(wind(1.0) * 0.3, 0, zt - 0.03), (s * 0.012, 0, zt + 0.01), (s * 0.022, 0, zt + 0.045)], [0.006, 0.005, 0.001], edge, 6, True, 0.45))
    # a serpent coiled on the socket, its head lying on the blade's root
    coil = []
    for k in range(40):
        u = k / 39
        a = u * TAU * 2.6
        r = 0.022 - 0.004 * u
        coil.append((math.cos(a) * r, math.sin(a) * r, top - 0.01 + u * 0.14))
    parts.append(tube('snake', coil, [0.004 + 0.004 * math.sin(min(1, u * 1.2) * math.pi) + 0.002 for u in (k / 39 for k in range(40))], brass, 6))
    hx, hy, hz = coil[-1]
    parts.append(sphere('snakehead', 0.011, brass, (hx, hy, hz + 0.008), 8, 1.5))
    parts.append(sphere('eye1', 0.004, eye, (hx + 0.007, hy + 0.004, hz + 0.012), 6))
    parts.append(sphere('eye2', 0.004, eye, (hx - 0.007, hy + 0.004, hz + 0.012), 6))
    parts += horsehair('hair', top - 0.07, 0.016, 0.17, hair, 16, brass)
    parts.append(cyl('spike', -0.98, -0.82, 0.002, 0.018, brass, 10))
    parts.append(band('spikeband', -0.82, 0.019, brass, 0.02, 12))
    export('spear_2', parts)


def spear_dragon():
    """Lv 20: the dragon spear: a gold dragon's head holds a long white blade
    in its jaws; a crescent blade stands off one side on two bars; the red
    lacquer shaft is wound with a gold band, a sky gem burns in the dragon's
    brow and the butt ends in a lotus finial."""
    reset()
    white = mat('WhiteSteel', (0.9, 0.9, 0.93), 0.1, 1.0)
    gold = mat('Gold', (1.0, 0.76, 0.32), 0.2, 1.0)
    lac = mat('RedLacquer', (0.5, 0.04, 0.03), 0.25)
    gem = mat('SkyGem', (0.4, 0.8, 1.0), 0.08, 0.0, None, (0.25, 0.7, 1.0), 2.2)
    mane = mat('GoldMane', (1.0, 0.62, 0.1), 0.5, 0.0, None, (0.7, 0.35, 0.03), 0.6)
    top = 1.06
    parts = [shaft('shaft', -0.84, top, 0.017, lac, 12, 0.92)]
    # a gold band wound up the shaft
    helix = []
    for k in range(120):
        u = k / 119
        a = u * TAU * 9
        r = 0.0175 * (1 - 0.08 * u) + 0.0012
        helix.append((math.cos(a) * r, math.sin(a) * r, -0.78 + u * (top - 0.08 + 0.78)))
    parts.append(tube('wind', helix, 0.0032, gold, 5))
    # the dragon's head: skull, snout, two jaws, horns, brow gem
    z0 = top
    parts.append(loft('neck', [(z0 - 0.03, circle(0.019, 12)), (z0 + 0.02, circle(0.03, 12)), (z0 + 0.06, circle(0.036, 12, 1.0, 0.9)),
                               (z0 + 0.1, circle(0.03, 12, 1.0, 0.85)), (z0 + 0.13, circle(0.022, 12, 1.0, 0.8))], gold, True))
    for s in (-1, 1):
        parts.append(loft('jaw%d' % s, [(z0 + 0.12, [(x, s * 0.012 + y * 0.35) for x, y in circle(0.022, 8)]),
                                        (z0 + 0.17, [(x, s * 0.02 + y * 0.3) for x, y in circle(0.016, 8)]),
                                        (z0 + 0.2, [(x, s * 0.024 + y * 0.2) for x, y in circle(0.006, 8)])], gold, True))
        parts.append(tube('horn%d' % s, [(s * 0.02, 0.0, z0 + 0.06), (s * 0.045, 0.0, z0 + 0.03), (s * 0.07, 0.0, z0 - 0.02), (s * 0.08, 0.0, z0 - 0.07)],
                          [0.009, 0.008, 0.005, 0.001], gold, 6))
        parts.append(tube('whisker%d' % s, [(s * 0.018, 0.0, z0 + 0.13), (s * 0.05, 0.0, z0 + 0.16), (s * 0.06, 0.0, z0 + 0.22), (s * 0.045, 0.0, z0 + 0.27)],
                          [0.004, 0.0035, 0.0025, 0.0008], gold, 5))
        parts.append(sphere('eye%d' % s, 0.007, gem, (s * 0.026, -0.016, z0 + 0.085), 6))
        parts.append(sphere('eyeb%d' % s, 0.007, gem, (s * 0.026, 0.016, z0 + 0.085), 6))
    for sy in (-1, 1):
        parts.append(sphere('brow', 0.012, gem, (0, sy * 0.03, z0 + 0.06), 8, 0.8))
    # the blade out of the jaws, with a gold spine
    Lh = 0.46
    wd = lambda t: 0.06 * (1 - 0.3 * t) * (1.1 if t < 0.07 else 1.0)
    parts.append(place(blade('head', Lh, wd, 0.012, white, 30, None, 0.09), (0, 0, z0 + 0.16)))
    parts += inlay('spine', z0 + 0.19, z0 + 0.16 + Lh * 0.85, lambda t: 0.007 * (1 - 0.7 * t), gold, 0.012)
    # the crescent on one side, on two bars
    cz = z0 + 0.3
    outer, inner = [], []
    for k in range(13):
        a = -1.15 + k / 12 * 2.3
        outer.append((0.075 + math.cos(a) * 0.075, cz + math.sin(a) * 0.15))
    for k in range(13):
        a = 1.15 - k / 12 * 2.3
        inner.append((0.105 + math.cos(a) * 0.05, cz + math.sin(a) * 0.118))
    parts.append(plate('crescent', outer + inner, 0.008, white))
    for dz in (-0.07, 0.07):
        parts.append(place(cyl('bar', 0.0, 0.1, 0.006, 0.006, gold, 6), (0.02, 0, cz + dz), (0, math.pi / 2, 0)))
    # a mane of gold hair under the head and the lotus at the butt
    parts += horsehair('mane', top - 0.06, 0.017, 0.2, mane, 18, gold, 1.25)
    parts.append(loft('lotus', [(-0.96, circle(0.003, 10)), (-0.93, circle(0.022, 10)), (-0.9, circle(0.03, 10)), (-0.87, circle(0.02, 10)), (-0.84, circle(0.019, 10))], gold, True))
    for k in range(6):
        a = k / 6 * TAU
        parts.append(tube('petal%d' % k, [(math.cos(a) * 0.018, math.sin(a) * 0.018, -0.86), (math.cos(a) * 0.036, math.sin(a) * 0.036, -0.885),
                                          (math.cos(a) * 0.03, math.sin(a) * 0.03, -0.925)], [0.008, 0.009, 0.002], gold, 5, True, 0.5))
    parts.append(sphere('buttgem', 0.012, gem, (0, 0, -0.9), 8))
    export('spear_3', parts)


BUILD = {
    'blade_1': jian_bamboo, 'blade_2': jian_azure, 'blade_3': jian_phoenix,
    'shield_round_1': shield_rattan, 'shield_round_2': shield_qilin, 'shield_round_3': shield_vermilion_sun,
    'sword_1': sword_militia, 'sword_2': sword_captain, 'sword_3': sword_dawn,
    'shield_kite_1': shield_oak, 'shield_kite_2': shield_lion, 'shield_kite_3': shield_aegis,
    'bow_1': bow_hunter, 'bow_2': bow_crimson, 'bow_3': bow_dragon,
    'saber_1': dao_guard, 'saber_2': dao_tiger, 'saber_3': dao_nine_rings,
    'spear_1': spear_ash, 'spear_2': spear_serpent, 'spear_3': spear_dragon,
}


if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(BUILD)
    for k in want:
        BUILD[k]()
