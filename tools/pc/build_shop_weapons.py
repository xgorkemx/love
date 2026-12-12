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


def plate(name, outline, thick, m, y=0.0, bevel=0.0, exact=False):
    """A flat plate from a 2D outline in the X-Z plane, `thick` deep along Y.
    exact: fill a concave outline properly (the tier 4-6 pieces ask for it)."""
    bm = bmesh.new()
    f = [bm.verts.new((x, y - thick / 2, z)) for x, z in outline]
    b = [bm.verts.new((x * (1 - bevel), y + thick / 2, z * (1 - bevel) if bevel else z)) for x, z in outline]
    n = len(outline)
    bm.faces.new(f)
    bm.faces.new(list(reversed(b)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([f[i], b[i], b[j], f[j]])
    if exact:
        bm.normal_update()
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

    def face(self, name, col_fn, rough, metal, tex=1024, nz=110, nu=57, decimate=0.35, h_fn=None):
        Z = np.linspace(-self.bottom, self.top, nz)[:, None] * np.ones((1, nu))
        U = np.ones((nz, 1)) * np.linspace(-1, 1, nu)[None, :]
        X = U * self.hw(Z)
        H = 0.01 + self.bulge * (1 - U * U)
        if h_fn:
            H = H + h_fn(X, Z)
        return relief(name, X, Z, H, col_fn, rough, metal, 0.0, 0.022, None, tex, 0.0, decimate)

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


def side_plate(name, base, t, b, outline, thick, m, exact=False):
    """A plate in the bow's plane (thin across X): outline in (along t, along b)."""
    pts = [(base + t * u + b * v) for u, v in outline]
    o = plate(name, [(p.y, p.z) for p in pts], thick, m, 0.0, 0.0, exact)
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


# ================================================================== THE WESTERN CITY: TIERS 4-6 (Lv 32 / 42 / 52)
# Tidewatch (sea-steel, silver, teal, pearl), Porphyry (purple, gold, amethyst,
# laurel and lion) and Sunfire (white-gold, pale steel, amber, rays and wings).
def tide():
    return dict(
        sea=mat('SeaSteel', (0.5, 0.62, 0.72), 0.2, 1.0),
        deep=mat('DeepSteel', (0.16, 0.27, 0.34), 0.3, 1.0),
        silver=mat('Silver', (0.88, 0.9, 0.92), 0.2, 1.0),
        teal=mat('TealEnamel', (0.02, 0.4, 0.42), 0.22, 0.1),
        wrap=mat('TealWrap', (0.02, 0.2, 0.23), 0.7),
        pearl=mat('Pearl', (0.96, 0.94, 0.9), 0.12, 0.0, None, (0.5, 0.48, 0.45), 0.25),
        aqua=mat('Aquamarine', (0.3, 0.85, 0.82), 0.05, 0.0, None, (0.1, 0.55, 0.55), 0.6),
        rope=mat('SeaRope', (0.74, 0.64, 0.42), 0.85),
        wood=mat('TarredOak', (0.17, 0.13, 0.1), 0.6))


def porph():
    return dict(
        steel=mat('CourtSteel', (0.84, 0.85, 0.89), 0.14, 1.0),
        gold=mat('ImperialGold', (1.0, 0.7, 0.18), 0.2, 1.0),
        dgold=mat('DeepGold', (0.62, 0.38, 0.08), 0.3, 1.0),
        purple=mat('PorphyryEnamel', (0.15, 0.015, 0.23), 0.2, 0.1),
        silk=mat('PurpleSilk', (0.23, 0.03, 0.34), 0.7),
        gem=mat('Amethyst', (0.5, 0.16, 0.85), 0.06, 0.0, None, (0.4, 0.1, 0.8), 0.6))


def sunf():
    return dict(
        pale=mat('PaleSteel', (0.93, 0.94, 0.97), 0.1, 1.0),
        wgold=mat('WhiteGold', (0.96, 0.88, 0.62), 0.16, 1.0),
        white=mat('SeraphWhite', (0.95, 0.94, 0.9), 0.4, 0.1),
        ivory=mat('IvoryWrap', (0.9, 0.87, 0.78), 0.6),
        amber=mat('SunAmber', (1.0, 0.6, 0.1), 0.06, 0.0, None, (1.0, 0.5, 0.06), 1.8),
        citrine=mat('Citrine', (1.0, 0.82, 0.3), 0.08, 0.0, None, (0.9, 0.6, 0.1), 0.4))


def xform(objs, M):
    """Move finished parts by a matrix (build a piece at the origin, then set it in place)."""
    bpy.context.view_layer.update()
    for o in objs:
        o.matrix_world = M @ o.matrix_world
    return objs


def basis(X, Y, Z, T=(0, 0, 0), k=1.0):
    """The matrix taking the local axes to X, Y, Z (unit vectors) at T, scaled by k."""
    X, Y, Z = Vector(X) * k, Vector(Y) * k, Vector(Z) * k
    return Matrix(((X.x, Y.x, Z.x, T[0]), (X.y, Y.y, Z.y, T[1]), (X.z, Y.z, Z.z, T[2]), (0, 0, 0, 1)))


def helix(name, z0, z1, r, turns, rad, m, per=8, sides=5, sx=1.0, hand=1, a0=0.0, r1=None):
    """A cord wound round the Z axis."""
    n = max(2, int(abs(turns) * per))
    pts = []
    for k in range(n + 1):
        u = k / n
        a = a0 + hand * u * turns * TAU
        rr = r + ((r1 if r1 is not None else r) - r) * u
        pts.append((math.cos(a) * rr * sx, math.sin(a) * rr, z0 + (z1 - z0) * u))
    return tube(name, pts, rad, m, sides)


def spike(name, a, b, r, m, n=4, flat=0.45, smooth=False):
    """A flat pointed ray from a to b."""
    return tube(name, [a, b], [r, 0.0008], m, n, smooth, flat)


def disc_xz(name, c, r, th, m, n=20, bevel=0.8):
    """A disc facing the viewer (its axis along Y) with chamfered edges."""
    o = loft(name, [(-th / 2, circle(r * bevel, n)), (-th * 0.3, circle(r, n)), (th * 0.3, circle(r, n)), (th / 2, circle(r * bevel, n))], m, True)
    return place(o, c, (math.pi / 2, 0, 0))


def bar_x(name, x0, x1, z, r, m, n=4, sy=1.0, r1=None, y=0.0):
    """A bar along X (square-on for n = 4)."""
    o = loft(name, [(x0, circle(r, n, 1.0, sy, math.pi / n)), (x1, circle(r1 or r, n, 1.0, sy, math.pi / n))], m, n > 6)
    return place(o, (0, y, z), (0, math.pi / 2, 0))


def feather(name, base, d, ln, wid, m, n=6, flat=0.3, droop=(0, 0, 0), y=0.0):
    """A feather: a flat pointed quill from base along d, bending by `droop` at the tip."""
    b, d, dr = Vector(base), Vector(d).normalized(), Vector(droop)
    off = Vector((0, y, 0))
    return tube(name, [b, b + d * ln * 0.3 + dr * 0.1 + off * 0.5, b + d * ln * 0.72 + dr * 0.5 + off, b + d * ln + dr + off], [wid * 0.55, wid, wid * 0.8, 0.0015], m, n, True, flat)


def laurel(name, pts, m, leaf=0.03, wid=0.009, every=1, stem=0.004, splay=0.6, start=1, flip=1, flat=0.35, only=0, surf=None):
    """A laurel branch along 3D points lying roughly in the X-Z plane: a stem with
    leaves alternating to either side, pointing the way the branch grows."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    parts = [tube(name + 's', pts, [stem * (1 - 0.5 * i / (n - 1)) for i in range(n)], m, 5)]
    for i in range(start, n - 1, every):
        t = (pts[i + 1] - pts[i - 1]).normalized()
        side = Vector((-t.z, 0, t.x))
        for j, sg in enumerate((1, -1)):
            if (only and sg * flip != only) or (not only and every == 1 and (i + j) % 2):
                continue
            d = (t * math.cos(splay) + side * sg * flip * math.sin(splay)).normalized()
            k = 1 - 0.3 * i / n
            b = pts[i]
            lp = [b, b + d * leaf * 0.5 * k + Vector((0, -0.002, 0)), b + d * leaf * k]
            if surf:                               # lay the leaf on a curved face: surf(x, z) -> y
                lp = [Vector((q.x, surf(q.x, q.z) - (0.004 if j_ == 1 else 0.0), q.z)) for j_, q in enumerate(lp)]
            parts.append(tube(name + 'l', lp, [wid * 0.3 * k, wid * k, 0.0008], m, 6, True, flat))
    return parts


def lion_head(gold, eye, dark, detail=10, locks=14, rows=2):
    """A lion's head of unit radius at the origin, facing -Y, crown up (+Z): a list
    of parts to scale and set in place with xform()."""
    def ball(name, r, loc, sc, m=gold, n=None):
        o = sphere(name, r, m, loc, n or max(5, detail - 2))
        o.scale = sc
        return o
    lo = detail <= 6                       # a small head: fewer, coarser parts
    sn = 5 if lo else 6
    P = [ball('skull', 1.0, (0, 0, 0.05), (1.0, 0.95, 0.95), gold, detail)]
    P.append(ball('muzzle', 0.6, (0, -0.74, -0.32), (1.05, 1.0, 0.8)))
    if not lo:
        P.append(ball('chin', 0.36, (0, -0.8, -0.74), (1.1, 0.9, 0.7), gold, sn))
    P.append(ball('nose', 0.2, (0, -1.3, -0.18), (1.25, 0.7, 0.85), dark, sn))
    P.append(tube('bridge', [(0, -0.82, 0.5), (0, -1.02, 0.2), (0, -1.24, -0.1)], [0.27, 0.25, 0.2], gold, 6))
    for s in (-1, 1):
        P.append(tube('brow', [(s * 0.1, -0.88, 0.52), (s * 0.45, -0.9, 0.62), (s * 0.8, -0.62, 0.45)], [0.15, 0.18, 0.07], gold, 6))
        P.append(ball('eye', 0.15, (s * 0.42, -0.9, 0.32), (1, 1, 1), eye, sn))
        if not lo:
            P.append(ball('pad', 0.3, (s * 0.3, -1.1, -0.38), (1.0, 0.8, 0.8), gold, sn))
        P.append(ball('ear', 0.3, (s * 0.74, -0.2, 0.84), (1.0, 0.5, 1.0), gold, sn))
    for k in range(locks):
        a = (k + 0.5) / locks * TAU
        ca, sa = math.cos(a), math.sin(a)
        ln = 1.55 + 0.18 * (k % 2) + (0.35 if sa < -0.5 else 0.0)        # a longer beard below
        a2 = a + 0.22
        P.append(tube('lock', [(ca * 0.75, 0.15, sa * 0.75), (ca * 1.22, 0.08, sa * 1.22), (math.cos(a2) * ln, 0.4, math.sin(a2) * ln)],
                      [0.32, 0.4, 0.04], gold, 5 if lo else 6, True, 0.6))
        if rows < 2:
            continue
        a3 = a + math.pi / locks
        P.append(tube('lock2', [(math.cos(a3) * 0.6, 0.45, math.sin(a3) * 0.6), (math.cos(a3) * 1.05, 0.5, math.sin(a3) * 1.05), (math.cos(a3 + 0.2) * 1.4, 0.8, math.sin(a3 + 0.2) * 1.4)],
                      [0.32, 0.38, 0.04], gold, 5, True, 0.6))
    return P


def rope_ring(name, R, y, rho, rad, m, twists=36, per=5, sides=4, cx=0.0, cz=0.0):
    """A two-strand rope laid round a circle in the X-Z plane."""
    parts = []
    n = twists * per
    for k0 in (0, 1):
        pts = []
        for i in range(n + 1):
            th = i / n * TAU
            ph = th * twists + k0 * math.pi
            rr = R + math.cos(ph) * rho
            pts.append((cx + math.cos(th) * rr, y + math.sin(ph) * rho, cz + math.sin(th) * rr))
        parts.append(tube(name + str(k0), pts, rad, m, sides, True, 1.0, False))
    return parts


def sheet(name, fn, nu, nv, m, thick=0.0, smooth=True):
    """A surface fn(u, v) -> (x, y, z) over the unit square, given `thick` of body."""
    bm = bmesh.new()
    g = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new([g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]])
    o = obj(name, bm, m, smooth)
    if thick:
        bpy.context.view_layer.objects.active = o
        mod = o.modifiers.new('solid', 'SOLIDIFY')
        mod.thickness = thick
        mod.offset = 0.0
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return o


def edge_blade(name, length, edge_fn, spine_fn, th, m, steps=48, back=0.5, th_fn=None):
    """A single-edged blade from its two outlines: edge_fn(t) and spine_fn(t) give
    the x of the cutting edge and of the back along it; they meet at the point."""
    secs = []
    for i in range(steps + 1):
        t = i / steps
        e, s = edge_fn(t), spine_fn(t)
        w = max(e - s, 0.0016)
        secs.append((t * length, wedge(w, th * (th_fn(t) if th_fn else 1.0), e - w / 2, back)))
    return loft(name, secs, m)


# ------------------------------------------------------------------ jians 4-6
def jian_tidewatch():
    """Lv 32: Tidewatch Jian: a sea-steel blade with a faint waist and a teal
    fuller, a silver guard cut as two breaking waves that each curl round a
    pearl, a teal grip bound with silver wire and a great pearl pommel."""
    reset()
    M = tide()
    sea, silver, teal, pearl = M['sea'], M['silver'], M['teal'], M['pearl']
    L = 0.86
    w = lambda t: 0.046 * (0.9 + 0.1 * math.cos(t * TAU * 0.85))
    parts = [place(blade('b', L, w, 0.009, sea, 28, None, 0.12), (0, 0, 0.1))]
    parts.append(place(blade('e', L + 0.004, lambda t: w(t) + 0.005, 0.004, silver, 28, None, 0.12), (0, 0, 0.098)))
    parts += inlay('fuller', 0.15, 0.6, lambda t: 0.008 * (1 - 0.6 * t), teal, 0.009)
    for sy in (-1, 1):
        parts.append(sphere('dot', 0.0055, pearl, (0, sy * 0.0045, 0.625), 6, 1.0))
    # the guard: a boss and two breaking waves
    parts.append(loft('boss', [(0.056, circle(0.026, 12, 1.0, 0.5)), (0.076, circle(0.038, 12, 1.0, 0.52)), (0.1, circle(0.027, 12, 1.0, 0.45))], silver, True))
    wave = [(0.015, 0.060), (0.05, 0.056), (0.08, 0.060), (0.102, 0.072), (0.116, 0.090), (0.119, 0.108), (0.111, 0.124), (0.096, 0.131),
            (0.083, 0.125), (0.079, 0.112), (0.089, 0.117), (0.098, 0.111), (0.1, 0.099), (0.091, 0.087), (0.07, 0.081), (0.045, 0.085), (0.015, 0.096)]
    foam = [(0.03, 0.066), (0.05, 0.063), (0.078, 0.067), (0.096, 0.079), (0.08, 0.075), (0.06, 0.073), (0.04, 0.077), (0.03, 0.084)]
    for s in (-1, 1):
        parts.append(plate('wave%d' % s, [(s * x, z) for x, z in wave], 0.013, silver, 0.0, 0.0, True))
        parts.append(plate('foam%d' % s, [(s * x, z) for x, z in foam], 0.017, teal, 0.0, 0.0, True))
        parts.append(sphere('drop%d' % s, 0.0085, pearl, (s * 0.0895, 0, 0.1035), 8))
    for sy in (-1, 1):
        parts.append(sphere('gpearl', 0.011, pearl, (0, sy * 0.017, 0.078), 8, 0.8))
    # grip: teal, a silver wire wound up it, silver ferrules
    parts.append(cyl('grip', -0.172, 0.058, 0.0165, 0.0175, M['wrap'], 12, 1.15))
    parts.append(helix('wire', -0.165, 0.052, 0.0178, 9, 0.0026, silver, 8, 4, 1.15))
    for z in (-0.168, 0.05):
        parts.append(place(cyl('ferrule', -0.006, 0.006, 0.0195, 0.0195, silver, 12, 1.15), (0, 0, z)))
    # the pearl in a silver cup with four claws
    parts.append(loft('cup', [(-0.2, circle(0.015, 12)), (-0.186, circle(0.023, 12)), (-0.172, circle(0.019, 12))], silver, True))
    parts.append(sphere('pearl', 0.026, pearl, (0, 0, -0.214), 12))
    for k in range(4):
        a = k / 4 * TAU + TAU / 8
        ca, sa = math.cos(a), math.sin(a)
        parts.append(tube('claw', [(ca * 0.02, sa * 0.02, -0.19), (ca * 0.028, sa * 0.028, -0.208), (ca * 0.024, sa * 0.024, -0.226)], [0.005, 0.0045, 0.001], silver, 5))
    parts.append(ring_at('loop', (0, 0, -0.248), 0.009, 0.0028, silver, 0.0, 10, 5))
    parts += tassel('t', (0, 0, -0.256), 0.11, M['teal'], silver)
    export('blade_4', parts)


def jian_porphyry():
    """Lv 42: Porphyry Court Jian: a bright court blade with a gold-inlaid
    fuller and a purple heart, a guard that is an open gold laurel wreath round
    the blade's root, a purple lacquer grip in gold bands and a faceted
    amethyst pommel in gold prongs."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    L = 0.88
    w = lambda t: 0.046 * (1 - 0.22 * t) * (1.16 if t < 0.06 else 1.0)
    parts = [place(blade('b', L, w, 0.009, steel, 24, None, 0.1), (0, 0, 0.105))]
    parts += inlay('fuller', 0.15, 0.74, lambda t: 0.012 * (1 - 0.65 * t), gold, 0.009)
    parts += inlay('heart', 0.17, 0.52, lambda t: 0.0045 * (1 - 0.5 * t), purple, 0.0102)
    # the wreath: two branches from under the boss, round and up to nearly meet over the blade
    for s in (-1, 1):
        br = []
        for k in range(12):
            a = math.radians(-82 + k / 11 * 158)
            br.append((s * 0.08 * math.cos(a), 0, 0.137 + 0.08 * math.sin(a)))
        parts += laurel('wreath%d' % s, br, gold, 0.034, 0.0095, 1, 0.0045, 0.62, 1, s)
    parts.append(loft('boss', [(0.056, circle(0.024, 12, 1.0, 0.55)), (0.076, circle(0.036, 12, 1.0, 0.58)), (0.1, circle(0.03, 12, 1.0, 0.5)), (0.112, circle(0.026, 12, 1.0, 0.3))], gold, True))
    for sy in (-1, 1):
        parts.append(sphere('cab', 0.013, gem, (0, sy * 0.017, 0.078), 8, 0.8))
    # grip: a slight barrel in purple lacquer, four gold bands
    parts.append(loft('grip', [(-0.175, circle(0.0165, 12, 1.15)), (-0.06, circle(0.0195, 12, 1.15)), (0.058, circle(0.017, 12, 1.15))], purple, True))
    for z, r in ((-0.168, 0.0185), (-0.095, 0.0205), (-0.02, 0.0205), (0.05, 0.019)):
        parts.append(place(cyl('band', -0.005, 0.005, r, r, gold, 12, 1.15), (0, 0, z)))
    # the amethyst: a faceted drop held by a gold collar and three prongs
    parts.append(loft('collar', [(-0.196, circle(0.016, 12)), (-0.186, circle(0.024, 12)), (-0.175, circle(0.019, 12))], gold, True))
    parts.append(loft('amethyst', [(-0.262, circle(0.0008, 6)), (-0.244, circle(0.021, 6)), (-0.216, circle(0.03, 6)), (-0.192, circle(0.018, 6))], gem))
    for k in range(3):
        a = k / 3 * TAU + TAU / 12
        ca, sa = math.cos(a), math.sin(a)
        parts.append(tube('prong', [(ca * 0.02, sa * 0.02, -0.19), (ca * 0.031, sa * 0.031, -0.216), (ca * 0.023, sa * 0.023, -0.242), (ca * 0.004, sa * 0.004, -0.264)],
                          [0.0045, 0.004, 0.0035, 0.003], gold, 5))
    parts.append(sphere('finial', 0.007, gold, (0, 0, -0.268), 6))
    export('blade_5', parts)


def jian_seraph():
    """Lv 52: Sunfire Seraph Jian: a slim pale blade with a glowing amber
    fuller, a guard that is a sun: a white-gold disc with an amber heart and a
    burst of spikes, a white grip crossed with white-gold wire and a pommel
    with a pair of small wings."""
    reset()
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']
    L = 0.92
    w = lambda t: 0.035 * (1 - 0.3 * t)
    parts = [place(blade('b', L, w, 0.008, pale, 24, None, 0.14), (0, 0, 0.1))]
    parts += inlay('fuller', 0.17, 0.84, lambda t: 0.0065 * (1 - 0.7 * t), amber, 0.008)
    parts.append(loft('sleeve', [(0.1, circle(0.024, 10, 1.0, 0.3)), (0.16, circle(0.016, 10, 1.0, 0.34))], wgold, True))
    # the sun guard
    gz = 0.088
    parts.append(disc_xz('sun', (0, 0, gz), 0.034, 0.022, wgold, 20))
    parts.append(ring_at('halo', (0, 0, gz), 0.05, 0.0035, wgold, 0.0, 24, 5))
    for sy in (-1, 1):
        parts.append(sphere('core', 0.019, amber, (0, sy * 0.009, gz), 10, 0.6))
    for deg, ln in ((0, 0.112), (30, 0.066), (58, 0.086), (122, 0.086), (150, 0.066), (180, 0.112), (207, 0.058), (236, 0.046), (304, 0.046), (333, 0.058)):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(spike('ray', (ca * 0.028, 0, gz + sa * 0.028), (ca * ln, 0, gz + sa * ln), 0.013 if ln > 0.1 else 0.011, wgold))
    # grip
    parts.append(cyl('grip', -0.178, 0.07, 0.016, 0.017, M['ivory'], 12, 1.15))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.172, 0.064, 0.0175, 5, 0.0024, wgold, 8, 4, 1.15, hand))
    for z in (-0.174, 0.06):
        parts.append(place(cyl('ferrule', -0.006, 0.006, 0.0195, 0.0195, wgold, 12, 1.15), (0, 0, z)))
    # winged pommel
    pz = -0.2
    parts.append(loft('pommel', [(pz - 0.058, circle(0.0008, 10)), (pz - 0.03, circle(0.012, 10)), (pz - 0.012, circle(0.024, 10)), (pz + 0.008, circle(0.024, 10)), (pz + 0.022, circle(0.017, 10))], wgold, True))
    for sy in (-1, 1):
        parts.append(sphere('pgem', 0.013, amber, (0, sy * 0.019, pz), 8, 0.7))
    wing = [(0.012, 0.016), (0.04, 0.031), (0.075, 0.036), (0.105, 0.03), (0.13, 0.012), (0.112, 0.006), (0.124, -0.014), (0.098, -0.006), (0.108, -0.03),
            (0.08, -0.014), (0.088, -0.04), (0.062, -0.02), (0.066, -0.044), (0.044, -0.022), (0.044, -0.04), (0.028, -0.02), (0.012, -0.014)]
    covert = [(0.014, 0.011), (0.04, 0.024), (0.072, 0.027), (0.097, 0.019), (0.084, 0.008), (0.06, 0.002), (0.036, -0.005), (0.014, -0.007)]
    for s in (-1, 1):
        parts.append(plate('wing%d' % s, [(s * x, pz + z) for x, z in wing], 0.007, wgold, 0.0, 0.0, True))
        parts.append(plate('covert%d' % s, [(s * x, pz + z) for x, z in covert], 0.011, white, 0.0, 0.0, True))
    export('blade_6', parts)


# ------------------------------------------------------------------ daos 4-6
def cord_loop(name, top, rx, rz, rad, m, n=20, sides=5):
    """A cord loop hanging from `top` in the blade's plane."""
    x, y, z = top
    pts = [(x + math.sin(k / n * TAU) * rx, y, z - rz + math.cos(k / n * TAU) * rz) for k in range(n + 1)]
    return tube(name, pts, rad, m, sides, cap=False)


def dao_galley():
    """Lv 32: Galley Cutter Dao: a broad sea-steel cutter with a deep clipped
    point and a back ground into a row of waves, a silver scallop-shell guard
    over the knuckles, a rope-wound grip and a rope lanyard."""
    reset()
    M = tide()
    sea, silver, teal, rope = M['sea'], M['silver'], M['teal'], M['rope']
    L, zb, C, th = 0.8, 0.1, 0.035, 0.011
    cx = lambda t: -C * t * t
    w = lambda t: 0.064 + 0.03 * t ** 1.2
    clip = lambda t: max(0.0, (t - 0.72) / 0.28)
    edge = lambda t: cx(t) + w(t) / 2 - (w(1.0) / 2 - 0.014) * clip(t) ** 2.2
    wave = lambda t: 0.011 * abs(math.sin(math.pi * 5 * min(t, 0.72) / 0.72)) ** 0.8

    def spine(t):
        f = clip(t) ** 0.62
        return (cx(t) - w(t) / 2 - wave(t)) * (1 - f) + (cx(1.0) + 0.014) * f

    thf = lambda t: 1 - 0.6 * clip(t)
    parts = [place(edge_blade('b', L, edge, spine, th, sea, 60, 0.5, thf), (0, 0, zb))]
    parts.append(place(edge_blade('e', L + 0.003, lambda t: edge(t) + 0.006, spine, th * 0.42, silver, 60, 0.5, thf), (0, 0, zb - 0.001)))
    parts += inlay('groove', zb + 0.06, zb + 0.56, lambda u: 0.005, teal, th, lambda u: cx(0.075 + 0.625 * u) - w(0.075 + 0.625 * u) * 0.22, 14)
    parts += inlay('groove2', zb + 0.06, zb + 0.44, lambda u: 0.003, silver, th, lambda u: cx(0.075 + 0.475 * u) - w(0.075 + 0.475 * u) * 0.36, 12)
    parts.append(loft('sleeve', [(zb - 0.004, circle(0.036, 10, 1.0, 0.26)), (zb + 0.04, circle(0.034, 10, 1.0, 0.22))], silver, True))
    # the shell: a fluted fan over the knuckles on the edge side, drooping toward the pommel
    def shell(u, v):
        a = math.radians(-100 + 200 * v)
        r = (0.018 + 0.08 * u) * (1 + 0.1 * u * math.cos(9 * a))
        z = 0.094 - 0.09 * u ** 1.7 + 0.004 * u * math.cos(9 * a)
        return (r * math.cos(a) + 0.004, r * math.sin(a) * 0.72, z)
    parts.append(sheet('shell', shell, 7, 36, silver, 0.005))
    for k in range(5):
        a = math.radians(-80 + k * 40)
        r = 0.094
        parts.append(sphere('bead', 0.006, M['pearl'], (r * math.cos(a) + 0.004, r * math.sin(a) * 0.72, 0.006), 6))
    parts.append(loft('hub', [(0.07, circle(0.026, 12, 1.0, 0.8)), (0.086, circle(0.034, 12, 1.0, 0.8)), (0.1, circle(0.028, 12, 1.0, 0.7))], silver, True))
    parts.append(tube('quillon', [(-0.02, 0, 0.088), (-0.05, 0, 0.09), (-0.068, 0, 0.102), (-0.07, 0, 0.12)], [0.009, 0.008, 0.007, 0.006], silver, 6))
    parts.append(sphere('knot', 0.011, silver, (-0.07, 0, 0.125), 8))
    # the grip, wound with rope, and the lanyard
    parts.append(cyl('grip', -0.19, 0.07, 0.0155, 0.0165, M['wood'], 10, 1.12))
    parts.append(helix('rope', -0.18, 0.064, 0.019, 17, 0.0072, rope, 8, 4, 1.12))
    parts.append(loft('cap', [(-0.222, circle(0.012, 12)), (-0.212, circle(0.025, 12)), (-0.196, circle(0.027, 12)), (-0.182, circle(0.021, 12))], silver, True))
    parts.append(place(cyl('capband', -0.004, 0.004, 0.0285, 0.0285, teal, 12), (0, 0, -0.203)))
    parts.append(ring_at('eye', (0, 0, -0.232), 0.011, 0.004, silver, 0.0, 12, 5))
    parts.append(cord_loop('lanyard', (0, 0, -0.238), 0.03, 0.062, 0.0052, rope))
    parts.append(sphere('toggle', 0.0095, silver, (0, 0, -0.246), 6))
    export('saber_4', parts)


def dao_purple_lion():
    """Lv 42: Purple Lion Dao: a heavy blade that flares to the point, its back
    rising in a fin before the clip, gold along the spine and a purple groove;
    a scalloped gold guard filled with purple enamel, a purple grip under gold
    wire and a roaring gold lion's head for a pommel."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    L, zb, C, th = 0.84, 0.1, 0.06, 0.012
    cx = lambda t: -C * t * t
    w = lambda t: 0.064 + 0.062 * t ** 1.5
    clip = lambda t: max(0.0, (t - 0.74) / 0.26)
    edge = lambda t: cx(t) + w(t) / 2 - (w(1.0) / 2 + 0.022) * clip(t) ** 2.3
    fin = lambda t: 0.026 * min(1.0, max(0.0, (t - 0.56) / 0.18)) ** 2.2 * (1.0 if t <= 0.745 else max(0.0, 1 - (t - 0.745) / 0.03))

    def spine(t):
        f = clip(t) ** 0.8
        return (cx(t) - w(t) / 2) * (1 - f) + (cx(1.0) - 0.022) * f - fin(t)

    thf = lambda t: 1 - 0.6 * clip(t)
    parts = [place(edge_blade('b', L, edge, spine, th, steel, 72, 0.5, thf), (0, 0, zb))]
    parts += inlay('back', zb + 0.02, zb + 0.6 * L, lambda u: 0.011, gold, th, lambda u: cx(0.024 + 0.576 * u) - w(0.024 + 0.576 * u) / 2 + 0.008, 18)
    parts += inlay('groove', zb + 0.07, zb + 0.66 * L, lambda u: 0.006 * (1 - 0.4 * u), purple, th, lambda u: cx(0.083 + 0.577 * u) - w(0.083 + 0.577 * u) * 0.16, 18)
    parts.append(loft('sleeve', [(zb - 0.004, circle(0.034, 12, 1.0, 0.27)), (zb + 0.05, circle(0.031, 12, 1.0, 0.23))], gold, True))
    for sy in (-1, 1):
        parts.append(sphere('sleevegem', 0.011, gem, (0, sy * 0.008, zb + 0.024), 8, 0.6))
    # scalloped disc guard: eight gold lobes, purple enamel within
    def lobes(R, sy=0.74):
        return [(math.cos(k / 40 * TAU) * R * (0.86 + 0.14 * abs(math.cos(4 * k / 40 * TAU))), math.sin(k / 40 * TAU) * R * sy * (0.86 + 0.14 * abs(math.cos(4 * k / 40 * TAU)))) for k in range(40)]
    parts.append(loft('guard', [(0.07, lobes(0.056)), (0.076, lobes(0.068)), (0.086, lobes(0.068)), (0.092, lobes(0.056))], gold, True))
    parts.append(loft('enamel', [(0.0665, lobes(0.05)), (0.0955, lobes(0.05))], purple, True))
    parts.append(loft('seat', [(0.06, circle(0.022, 12, 1.12)), (0.1, circle(0.03, 12, 1.0, 0.5))], gold, True))
    # grip
    parts.append(loft('grip', [(-0.19, circle(0.017, 12, 1.12)), (-0.06, circle(0.0195, 12, 1.12)), (0.064, circle(0.0175, 12, 1.12))], purple, True))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.184, 0.06, 0.0196, 6, 0.0024, gold, 8, 4, 1.12, hand))
    for z in (-0.186, 0.058):
        parts.append(place(cyl('ferrule', -0.006, 0.006, 0.021, 0.021, gold, 12, 1.12), (0, 0, z)))
    # the lion: looks along the edge and a little down
    head = lion_head(gold, gem, M['dgold'], 9, 12)
    tilt = math.radians(28)
    xform(head, Matrix.Translation((0.006, 0, -0.222)) @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Scale(0.027, 4))
    parts += head
    parts += tassel('t', (-0.03, 0, -0.248), 0.13, M['silk'], gold)
    export('saber_5', parts)


def dao_crescent():
    """Lv 52: Sunfire Crescent Dao: a pale crescent of a blade, swelling at the
    belly and swept far back, its back cut into leaning flames edged in
    white-gold, a glowing amber line down the flat; a sun-disc guard with a
    ring of rays, a white grip and an amber pommel held in flame prongs."""
    reset()
    M = sunf()
    pale, wgold, amber = M['pale'], M['wgold'], M['amber']
    L, zb, C, th = 0.86, 0.1, 0.15, 0.0105
    cx = lambda t: -C * t * t + 0.02 * t
    w = lambda t: 0.042 + 0.04 * math.sin(math.pi * min(1.0, t) ** 0.85)
    k = lambda t: 1 - max(0.0, (t - 0.66) / 0.34) ** 1.5 * 0.985
    edge = lambda t: cx(t) + w(t) / 2 * k(t)

    def flame(t):
        if t < 0.1 or t > 0.96:
            return 0.0
        p = ((t - 0.1) / 0.86 * 7) % 1.0
        return 0.018 * p ** 1.5 * (0.6 + 0.4 * k(t))

    spine = lambda t: cx(t) - w(t) / 2 * k(t) - flame(t)
    thf = lambda t: 0.45 + 0.55 * k(t)
    parts = [place(edge_blade('b', L, edge, spine, th, pale, 84, 0.5, thf), (0, 0, zb))]
    # white-gold flames: the same back, thicker and only as deep as the teeth
    parts.append(place(edge_blade('f', L * 0.96, lambda t: cx(t) - w(t) / 2 * k(t) + 0.006, lambda t: spine(t) - 0.0015, th * 1.25, wgold, 80, 0.5, thf), (0, 0, zb)))
    parts += inlay('glow', zb + 0.07, zb + 0.6, lambda u: 0.0045 * (1 - 0.5 * u), amber, th, lambda u: cx(0.08 + 0.62 * u) - w(0.08 + 0.62 * u) * 0.12, 22)
    parts.append(loft('sleeve', [(zb - 0.004, circle(0.026, 12, 1.0, 0.33)), (zb + 0.03, circle(0.024, 12, 1.0, 0.3))], wgold, True))
    parts.append(plate('tongue', [(-0.02, zb + 0.02), (0.02, zb + 0.02), (0.016, zb + 0.05), (0.004, zb + 0.062), (0.008, zb + 0.085), (-0.004, zb + 0.07), (-0.012, zb + 0.1), (-0.018, zb + 0.06)],
                       0.0135, wgold, 0.0, 0.0, True))
    # the sun-disc guard, square to the blade, with a ring of rays
    gz = 0.082
    parts.append(loft('disc', [(gz - 0.009, circle(0.036, 24)), (gz - 0.004, circle(0.044, 24)), (gz + 0.004, circle(0.044, 24)), (gz + 0.009, circle(0.036, 24))], wgold, True))
    for j in range(14):
        a = j / 14 * TAU
        ln = 0.074 if j % 2 == 0 else 0.06
        parts.append(tube('ray', [(math.cos(a) * 0.04, math.sin(a) * 0.04, gz), (math.cos(a) * ln, math.sin(a) * ln, gz)], [0.0095, 0.0008], wgold, 4, False, 0.5))
    parts.append(place(cyl('amberring', -0.003, 0.003, 0.031, 0.031, amber, 20), (0, 0, gz + 0.0095)))
    parts.append(loft('seat', [(gz + 0.006, circle(0.027, 12, 1.0, 0.6)), (zb + 0.002, circle(0.024, 12, 1.0, 0.4))], wgold, True))
    # grip
    parts.append(cyl('grip', -0.2, gz - 0.006, 0.0165, 0.0175, M['ivory'], 12, 1.12))
    for z in (-0.194, -0.13, -0.066, -0.002, 0.062):
        parts.append(place(cyl('band', -0.0045, 0.0045, 0.0195, 0.0195, wgold, 12, 1.12), (0, 0, z)))
    # amber in flame prongs
    pz = -0.236
    parts.append(loft('collar', [(-0.214, circle(0.016, 12)), (-0.204, circle(0.023, 12)), (-0.194, circle(0.02, 12))], wgold, True))
    parts.append(sphere('amber', 0.026, amber, (0, 0, pz), 12))
    for j in range(5):
        a = j / 5 * TAU
        ca, sa = math.cos(a), math.sin(a)
        parts.append(tube('prong', [(ca * 0.018, sa * 0.018, -0.208), (ca * 0.031, sa * 0.031, pz + 0.006), (ca * 0.027, sa * 0.027, pz - 0.02),
                                    (math.cos(a + 0.5) * 0.012, math.sin(a + 0.5) * 0.012, pz - 0.046)], [0.006, 0.0065, 0.005, 0.0008], wgold, 5, True, 0.6))
    export('saber_6', parts)


# ------------------------------------------------------------------ spears 4-6
def chain(name, a, b, links, m, sag=0.0, r=0.0085, rad=0.0022):
    """A chain of loose links from a to b, hanging by `sag`."""
    a, b = Vector(a), Vector(b)
    parts = []
    for k in range(links):
        u = (k + 0.5) / links
        c = a + (b - a) * u + Vector((0, 0, -sag * 4 * u * (1 - u)))
        d = (b - a).normalized()
        side = Vector((0, 1, 0)) if k % 2 else d.cross(Vector((0, 1, 0))).normalized()
        pts = [c + (d * math.cos(q) * 1.25 + side * math.sin(q)) * r for q in (j / 8 * TAU for j in range(9))]
        parts.append(tube(name + str(k), pts, rad, m, 4, True, 1.0, False))
    return parts


def spear_harbour():
    """Lv 32: Harbour Chain Spear: a broad sea-steel leaf with two hooked lugs
    like a boat-hook, a silver collar hung with loose rings and two swags of
    chain, a teal tassel, a tarred shaft bound with rope and a mooring ring at
    the butt."""
    reset()
    M = tide()
    sea, silver, teal, rope = M['sea'], M['silver'], M['teal'], M['rope']
    top = 1.06
    parts = [shaft('shaft', -0.84, top, 0.0165, M['wood'], 12, 0.9)]
    for z in (-0.6, -0.3, 0.3, 0.62, 0.9):
        parts.append(band('band', z, 0.0175, silver, 0.016, 12))
    parts.append(helix('whip', -0.1, 0.1, 0.0185, 13, 0.0048, rope, 8, 4))
    parts.append(helix('whip2', 0.42, 0.56, 0.0178, 9, 0.0048, rope, 8, 4))
    parts.append(cyl('socket', top - 0.01, top + 0.12, 0.02, 0.012, silver, 12))
    Lh, zh = 0.4, top + 0.1
    lw = lambda t: leaf(0.088, t, 0.3)
    parts.append(place(blade('head', Lh, lw, 0.012, sea, 26, None, 0.04), (0, 0, zh)))
    parts.append(place(blade('edge', Lh + 0.004, lambda t: lw(t) + 0.007, 0.005, silver, 26, None, 0.04), (0, 0, zh - 0.001)))
    parts += inlay('rib', zh + 0.01, zh + Lh * 0.8, lambda t: 0.008 * (1 - 0.75 * t), silver, 0.012)
    parts += inlay('ribin', zh + 0.03, zh + Lh * 0.5, lambda t: 0.003, teal, 0.0132)
    # two hooked lugs below the leaf
    zl = top + 0.075
    for s in (-1, 1):
        parts.append(tube('lug%d' % s, [(s * 0.01, 0, zl), (s * 0.045, 0, zl + 0.014), (s * 0.078, 0, zl + 0.006), (s * 0.095, 0, zl - 0.022), (s * 0.088, 0, zl - 0.052), (s * 0.07, 0, zl - 0.062)],
                          [0.011, 0.0105, 0.01, 0.009, 0.007, 0.001], silver, 6, True, 0.6))
        # chain from each hook down to the collar
        parts += chain('chain%d' % s, (s * 0.088, 0, zl - 0.045), (s * 0.024, 0, top - 0.045), 6, silver, 0.035)
    # the collar: two rims, loose rings round the shaft
    for z in (top - 0.022, top - 0.062):
        parts.append(band('rim', z, 0.0235, silver, 0.008, 14))
    parts.append(band('collar', top - 0.042, 0.021, teal, 0.034, 14))
    for k, (tilt, rr) in enumerate(((0.35, 0.034), (-0.3, 0.038), (0.15, 0.031))):
        pts = [(math.cos(q) * rr + 0.006 * (k - 1), math.sin(q) * rr, top - 0.09 - k * 0.012 + math.cos(q) * rr * tilt) for q in (j / 16 * TAU for j in range(17))]
        parts.append(tube('ring%d' % k, pts, 0.0032, silver, 5, True, 1.0, False))
    parts += tassel('t', (0.022, 0, top - 0.064), 0.15, teal, silver)
    parts.append(sphere('tpearl', 0.008, M['pearl'], (0.03, 0, top - 0.105), 6))
    # the butt: a silver shoe and a mooring ring
    parts.append(loft('shoe', [(-0.9, circle(0.012, 12)), (-0.885, circle(0.021, 12)), (-0.84, circle(0.0185, 12))], silver, True))
    parts.append(ring_at('moor', (0, 0, -0.925), 0.026, 0.0055, silver, 0.0, 16, 6))
    export('spear_4', parts)


def pennon(name, x0, x1, z, length, m, trim, fork=0.045):
    """A swallow-tailed pennon hanging below z between x0 and x1, with a trim bar and a roundel."""
    xm = (x0 + x1) / 2
    out = [(x0, z), (x1, z), (x1 + (x1 - x0) * 0.08, z - length * 0.5), (x1, z - length), (xm, z - length + fork), (x0, z - length), (x0 - (x1 - x0) * 0.08, z - length * 0.5)]
    parts = [plate(name, out, 0.004, m, 0.0, 0.0, True)]
    parts.append(plate(name + 'bar', [(x0, z + 0.004), (x1, z + 0.004), (x1, z - 0.01), (x0, z - 0.01)], 0.008, trim))
    parts.append(plate(name + 'hem', [(x0, z - length * 0.6), (x1, z - length * 0.6), (x1, z - length * 0.6 - 0.008), (x0, z - length * 0.6 - 0.008)], 0.0065, trim))
    parts.append(disc_xz(name + 'disc', (xm, 0, z - length * 0.32), abs(x1 - x0) * 0.3, 0.008, trim, 12))
    return parts


def spear_standard():
    """Lv 42: Imperial Standard Spear: a long narrow blade of court steel
    above a gold orb and a gold crossbar hung with two short purple pennons, a
    collar of laurel leaves, a purple lacquer shaft in gold bands and an orb
    at the butt."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    top = 1.06
    parts = [shaft('shaft', -0.84, top, 0.0165, purple, 12, 0.92)]
    for z in (-0.62, -0.36, -0.12, 0.12, 0.4, 0.68, 0.92):
        parts.append(band('band', z, 0.0176, gold, 0.02 if z in (-0.12, 0.12) else 0.012, 12))
    parts.append(loft('socket', [(top - 0.02, circle(0.019, 12)), (top + 0.05, circle(0.021, 12)), (top + 0.09, circle(0.015, 12))], gold, True))
    # the laurel collar: two rings of leaves standing round the socket
    for tier, (zc, cnt, ln, lean) in enumerate(((top - 0.012, 8, 0.062, 0.02), (top + 0.022, 8, 0.05, 0.016))):
        for k in range(cnt):
            lf = tube('leaf', [(0, 0.017, 0), (0, 0.022 + lean, ln * 0.5), (0, 0.02 + lean * 2.4, ln)], [0.005, 0.0125, 0.001], gold, 6, True, 0.3)
            xform([lf], Matrix.Translation((0, 0, zc)) @ Matrix.Rotation((k + 0.5 * tier) / cnt * TAU, 4, 'Z'))
            parts.append(lf)
    # orb and crossbar
    zc = top + 0.112
    parts.append(sphere('orb', 0.027, gold, (0, 0, zc), 12))
    for sy in (-1, 1):
        parts.append(sphere('orbgem', 0.011, gem, (0, sy * 0.021, zc), 8, 0.7))
    parts.append(bar_x('cross', -0.125, 0.125, zc, 0.0085, gold, 8))
    for s in (-1, 1):
        parts.append(loft('acorn%d' % s, [(0.0, circle(0.008, 8)), (0.01, circle(0.015, 8)), (0.024, circle(0.011, 8)), (0.036, circle(0.0008, 8))], gold, True))
        place(parts[-1], (s * 0.122, 0, zc), (0, s * math.pi / 2, 0))
        parts += pennon('pennon%d' % s, s * 0.05, s * 0.112, zc - 0.012, 0.19, M['silk'], gold)
        for x in (0.058, 0.104):
            parts.append(ring_at('hang', (s * x, 0, zc - 0.006), 0.008, 0.002, gold, math.pi / 2, 8, 4))
    # the blade
    Lh, zh = 0.5, zc + 0.02
    hw = lambda t: 0.042 * (1 - 0.6 * t) * (1.35 if t < 0.05 else 1.0)
    parts.append(place(blade('head', Lh, hw, 0.013, steel, 20, None, 0.08), (0, 0, zh)))
    parts += inlay('rib', zh + 0.02, zh + Lh * 0.62, lambda t: 0.009 * (1 - 0.7 * t), gold, 0.013)
    parts += inlay('ribin', zh + 0.04, zh + Lh * 0.36, lambda t: 0.0035, purple, 0.0142)
    parts.append(loft('neck', [(zc + 0.02, circle(0.016, 10)), (zc + 0.05, circle(0.012, 10, 1.6, 0.5))], gold, True))
    # the butt
    parts.append(loft('butt', [(-0.93, circle(0.0008, 12)), (-0.905, circle(0.014, 12)), (-0.88, circle(0.026, 12)), (-0.855, circle(0.024, 12)), (-0.84, circle(0.018, 12))], gold, True))
    parts.append(band('buttband', -0.868, 0.0275, purple, 0.008, 12))
    export('spear_5', parts)


def spear_seraph():
    """Lv 52: Seraph Wing Spear: a three-tongued flame of pale steel with a
    glowing amber heart, rising from a pair of spread white wings; under them
    a sun-disc collar with a ring of rays, a white shaft in white-gold bands
    and an amber finial."""
    reset()
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']
    top = 1.06
    parts = [shaft('shaft', -0.84, top, 0.0165, M['ivory'], 12, 0.92)]
    for z in (-0.66, -0.4, -0.14, 0.14, 0.4, 0.66, 0.9):
        parts.append(band('band', z, 0.0178, wgold, 0.03 if abs(z) < 0.2 else 0.016, 12))
    parts.append(loft('socket', [(top - 0.03, circle(0.019, 12)), (top + 0.04, circle(0.024, 12)), (top + 0.1, circle(0.016, 12))], wgold, True))
    # sun-disc collar, square to the shaft
    gz = top - 0.012
    parts.append(loft('disc', [(gz - 0.008, circle(0.032, 20)), (gz - 0.003, circle(0.041, 20)), (gz + 0.003, circle(0.041, 20)), (gz + 0.008, circle(0.032, 20))], wgold, True))
    for j in range(12):
        a = j / 12 * TAU
        ln = 0.076 if j % 2 == 0 else 0.058
        parts.append(tube('ray', [(math.cos(a) * 0.037, math.sin(a) * 0.037, gz), (math.cos(a) * ln, math.sin(a) * ln, gz)], [0.01, 0.0008], wgold, 4, False, 0.5))
    # the wings
    wz = top + 0.075
    n_wing = len(parts)
    for s in (-1, 1):
        arm = [(s * 0.012, 0, wz), (s * 0.06, 0, wz + 0.034), (s * 0.115, 0, wz + 0.04), (s * 0.165, 0, wz + 0.02)]
        parts.append(tube('arm%d' % s, arm, [0.013, 0.012, 0.009, 0.004], wgold, 6))
        for j, (bx, bz, deg, ln, wd) in enumerate(((0.165, 0.02, -30, 0.075, 0.0125), (0.14, 0.03, -52, 0.095, 0.014), (0.112, 0.037, -66, 0.1, 0.015), (0.084, 0.036, -76, 0.092, 0.015),
                                                   (0.056, 0.03, -84, 0.076, 0.014), (0.03, 0.016, -90, 0.056, 0.013))):
            a = math.radians(deg)
            parts.append(feather('f%d%d' % (s, j), (s * bx, 0.002 * (j % 2), wz + bz), (s * math.cos(a), 0, math.sin(a)), ln, wd, white if j % 2 == 0 else wgold, 6, 0.3, (s * 0.012, 0, 0)))
        for j, (bx, bz) in enumerate(((0.13, 0.036), (0.095, 0.04), (0.06, 0.034))):
            parts.append(feather('c%d%d' % (s, j), (s * bx, -0.006, wz + bz), (s * 0.3, 0, -1), 0.042, 0.013, wgold, 6, 0.3))
            parts.append(feather('cb%d%d' % (s, j), (s * bx, 0.006, wz + bz), (s * 0.3, 0, -1), 0.042, 0.013, wgold, 6, 0.3))
    xform(parts[n_wing:], Matrix.Translation((0, 0, wz)) @ Matrix.Scale(0.76, 4) @ Matrix.Translation((0, 0, -wz)))
    for sy in (-1, 1):
        parts.append(sphere('heart', 0.017, amber, (0, sy * 0.014, wz + 0.004), 10, 0.75))
    # the flame: a waving middle tongue and two lesser ones
    Lh, zh = 0.47, top + 0.09
    fw = lambda t: 0.082 * (1 - 0.74 * t ** 1.1) * (1 + 0.22 * math.sin(t * TAU * 2.5 + 0.6))
    fc = lambda t: 0.013 * math.sin(t * TAU * 1.75) * (1 - t) * min(1.0, t * 6)
    parts.append(place(blade('head', Lh, fw, 0.012, pale, 44, fc, 0.05), (0, 0, zh)))
    parts += inlay('glow', zh + 0.03, zh + Lh * 0.7, lambda t: 0.008 * (1 - 0.8 * t), amber, 0.012, lambda t: fc((0.03 + Lh * 0.7 * t - 0.0) / (Lh - 0.05)), 24)
    for s in (-1, 1):
        parts.append(tube('tongue%d' % s, [(s * 0.02, 0, zh + 0.0), (s * 0.056, 0, zh + 0.05), (s * 0.05, 0, zh + 0.105), (s * 0.068, 0, zh + 0.15), (s * 0.06, 0, zh + 0.185)],
                          [0.012, 0.021, 0.014, 0.01, 0.0008], wgold, 6, True, 0.26))
    # the butt
    parts.append(loft('butt', [(-0.9, circle(0.012, 12)), (-0.88, circle(0.024, 12)), (-0.855, circle(0.022, 12)), (-0.84, circle(0.018, 12))], wgold, True))
    parts.append(place(crystal('finial', 0.075, 0.018, amber), (0, 0, -0.89), (math.pi, 0, 0)))
    for j in range(4):
        a = j / 4 * TAU
        parts.append(feather('bf%d' % j, (math.cos(a) * 0.018, math.sin(a) * 0.018, -0.862), (math.cos(a) * 0.5, math.sin(a) * 0.5, 1), 0.06, 0.011, wgold, 5, 0.4))
    export('spear_6', parts)


# ------------------------------------------------------------------ bows 4-6
def bow_string(name, pts, fr, m, rad=0.0026, gap=0.012):
    """The string of a bow whose ears stand forward of its limbs: from nock to
    nock, lying on the belly where the limbs come furthest back."""
    n = len(pts)
    lo = min(range(n // 2), key=lambda i: pts[i][1])
    hi = n - 1 - lo
    a, b = Vector(pts[lo]) + Vector((0, -gap, 0)), Vector(pts[hi]) + Vector((0, -gap, 0))
    return tube(name, [Vector(pts[1]) - fr[1][1] * gap, a, b, Vector(pts[-2]) - fr[-2][1] * gap], rad, m, 4)


def bow_tips(pts):
    """(point, outward direction, back normal, +1 upper / -1 lower) for the two tips."""
    out = []
    for end, nb, sg in ((len(pts) - 1, len(pts) - 2, 1), (0, 1, -1)):
        p, q = Vector(pts[end]), Vector(pts[nb])
        d = (p - q).normalized()
        b = Vector((0, d.z, -d.y)) * sg
        out.append((p, d, b, sg))
    return out


WAVE_TIP = [(-0.03, -0.009), (0.02, -0.011), (0.05, -0.004), (0.072, 0.012), (0.08, 0.034), (0.072, 0.054), (0.054, 0.062), (0.038, 0.054), (0.034, 0.04),
            (0.046, 0.046), (0.056, 0.042), (0.06, 0.03), (0.052, 0.016), (0.03, 0.01), (-0.03, 0.01)]


def bow_seahorn():
    """Lv 32: Sea-Horn Bow: a short, deeply recurved bow of dark horn with a
    pale sinew back, its stiff ears sheathed in silver and ending in curling
    waves that each hold a pearl; a teal grip bound in rope, small wave crests
    above and below it and a pearl in the riser."""
    reset()
    M = tide()
    silver, teal, pearl, rope = M['silver'], M['teal'], M['pearl'], M['rope']
    horn = mat('SeaHorn', (0.06, 0.07, 0.085), 0.45)
    sinew = mat('Sinew', (0.82, 0.74, 0.56), 0.6)
    string = mat('String', (0.88, 0.84, 0.74), 0.8)
    pts = bow_curve(0.72, 0.25, 0.16, 57)
    n = len(pts)
    rad = limb_radii(n, 0.028, 0.013)
    fr = bow_frame(pts)
    parts = [tube('limb', pts, rad, horn, 10, True, 0.55)]
    parts.append(tube('back', [Vector(p) + fr[i][1] * rad[i] * 0.38 for i, p in enumerate(pts)][4:-4], [r * 0.8 for r in rad[4:-4]], sinew, 8, True, 0.3))
    # ears: silver sheaths, sinew lashings at their roots
    for sl in (slice(0, 6), slice(n - 6, n)):
        parts.append(tube('ear', pts[sl], [r * 1.12 for r in rad[sl]], silver, 10, True, 0.75))
    for i in (6, 7, 8, n - 7, n - 8, n - 9):
        parts.append(limb_band('lash', pts, rad, i, sinew, 1.2, 0.62))
    for i in (13, 19, n - 14, n - 20):
        parts.append(limb_band('band', pts, rad, i, silver, 1.16, 0.62))
    for p, d, b, sg in bow_tips(pts):
        K = 1.7
        parts.append(side_plate('wave', p, d, b, [(u * K, v * K) for u, v in WAVE_TIP], 0.014, silver, True))
        parts.append(side_plate('wavein', p, d, b, [(u * K, v * K) for u, v in ((0.0, -0.004), (0.03, -0.005), (0.056, 0.006), (0.066, 0.024), (0.05, 0.008), (0.028, 0.003), (0.0, 0.004))], 0.018, teal, True))
        parts.append(sphere('tpearl', 0.013, pearl, tuple(p + d * 0.043 * K + b * 0.028 * K), 8))
    # grip and riser
    parts.append(cyl('grip', -0.078, 0.078, 0.027, 0.027, M['wrap'], 12))
    parts.append(helix('rope', -0.07, 0.07, 0.029, 8, 0.0045, rope, 8, 4))
    for z in (-0.084, 0.084):
        parts.append(place(cyl('cap', -0.009, 0.009, 0.032, 0.032, silver, 14), (0, 0, z)))
    for di, K in ((6, 1.25), (13, 0.95), (19, 0.7)):
        for i in (n // 2 + di, n // 2 - di):
            t, b = fr[i]
            if i < n // 2:
                t = -t
            parts.append(side_plate('crest', Vector(pts[i]) + b * rad[i] * 0.2, t, b, [(u * K, v * K) for u, v in WAVE_TIP], 0.011, silver, True))
            parts.append(sphere('cpearl', 0.0085 * K, pearl, tuple(Vector(pts[i]) + b * rad[i] * 0.2 + t * 0.043 * K + b * 0.028 * K), 6))
    parts.append(place(cyl('bezel', 0.0, 0.01, 0.02, 0.017, silver, 16), (0, 0.022, 0.0), (-math.pi / 2, 0, 0)))
    parts.append(sphere('pearl', 0.014, pearl, (0, 0.034, 0.0), 10, 0.8))
    parts.append(bow_string('string', pts, fr, string))
    export('bow_4', parts)


def lion_paw(gold, claw):
    """A lion's paw of unit size at the origin: toes toward +Z, the pad facing -Y."""
    def ball(name, r, loc, sc, m=gold, n=7):
        o = sphere(name, r, m, loc, n)
        o.scale = sc
        return o
    P = [ball('pad', 1.0, (0, 0, 0), (1.0, 0.78, 0.95), gold, 8)]
    for k, x in enumerate((-0.66, -0.23, 0.23, 0.66)):
        dz = 0.16 if k in (1, 2) else 0.0
        P.append(ball('toe', 0.43, (x, -0.12, 0.82 + dz), (1.0, 1.0, 1.25), gold, 6))
        P.append(tube('claw', [(x, -0.26, 1.2 + dz), (x, -0.5, 1.5 + dz), (x, -0.82, 1.56 + dz)], [0.17, 0.12, 0.01], claw, 5))
    P.append(cyl('cuff', -1.15, -0.75, 0.62, 0.8, gold, 10))
    P.append(place(cyl('cuffrim', -0.08, 0.08, 0.9, 0.9, gold, 10), (0, 0, -0.75)))
    return P


def bow_porphyry():
    """Lv 42: Porphyry Recurve: purple-lacquered limbs ringed in gold, a great
    carved gold riser with two scrolled shoulders, purple enamel panels and
    amethysts, and limb tips that end in gold lion paws."""
    reset()
    M = porph()
    gold, purple, gem = M['gold'], M['purple'], M['gem']
    string = mat('String', (0.9, 0.84, 0.7), 0.8)
    pts = bow_curve(0.74, 0.22, 0.075, 57)
    n = len(pts)
    rad = limb_radii(n, 0.025, 0.012)
    fr = bow_frame(pts)
    parts = [tube('limb', pts, rad, purple, 10, True, 1.25)]
    parts.append(tube('spine', [Vector(p) + fr[i][1] * rad[i] * 1.2 for i, p in enumerate(pts)][4:-4], 0.0038, gold, 5))
    for i in (4, 7, 12, 13, 18, n - 5, n - 8, n - 13, n - 14, n - 19):
        parts.append(limb_band('band', pts, rad, i, gold, 1.2, 1.25))
    # the riser, carved in one piece
    rz = [(0.215, -0.04), (0.1, -0.032), (0.07, -0.022), (-0.07, -0.022), (-0.1, -0.032), (-0.215, -0.04), (-0.23, -0.008), (-0.195, 0.022), (-0.155, 0.05), (-0.118, 0.06),
          (-0.092, 0.047), (-0.076, 0.024), (0.076, 0.024), (0.092, 0.047), (0.118, 0.06), (0.155, 0.05), (0.195, 0.022), (0.23, -0.008)]
    O, Zt, Yb = Vector((0, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
    RK = 1.22
    rz = [(u * RK, v * RK if v > 0 else v) for u, v in rz]
    parts.append(side_plate('riser', O, Zt, Yb, rz, 0.036, gold, True))
    for s in (-1, 1):
        panel = [(u * RK, v * RK if v > 0 else v) for u, v in ((s * 0.1, 0.03), (s * 0.12, 0.046), (s * 0.15, 0.038), (s * 0.182, 0.016), (s * 0.196, -0.012), (s * 0.12, -0.016))]
        parts.append(side_plate('panel%d' % s, O, Zt, Yb, panel, 0.041, purple, True))
        for sx in (-1, 1):
            parts.append(sphere('rgem', 0.014, gem, (sx * 0.02, 0.018, s * 0.17), 8, 1.0))
            parts[-1].scale = (0.6, 1, 1)
        # a scroll on each shoulder
        sp = spiral(0.075, s * 0.144, 0.03, 1.25, -math.pi / 2, s, 20, 0.8)
        parts.append(tube('scroll%d' % s, [(0, y, z) for y, z in sp], [0.0085 - 0.005 * i / 20 for i in range(21)], gold, 6))
    parts += wrapped_grip('grip', -0.07, 0.07, 0.028, M['silk'], gold, 6, 12)
    for z in (-0.076, 0.076):
        parts.append(place(cyl('cap', -0.008, 0.008, 0.032, 0.032, gold, 14), (0, 0, z)))
    # lion paws on the tips
    for p, d, b, sg in bow_tips(pts):
        paw = lion_paw(gold, M['dgold'])
        xform(paw, basis((sg, 0, 0), b, d, tuple(p + d * 0.036), 0.034))
        parts += paw
    # a laurel spray along the back of each limb, beyond the riser
    for sg in (1, -1):
        idx = [n // 2 + sg * k for k in range(10, 25)]
        br = [(pts[i][1] + fr[i][1].y * rad[i] * 1.25, 0, pts[i][2] + fr[i][1].z * rad[i] * 1.25) for i in idx]
        spray = laurel('spray%d' % sg, br, gold, 0.075, 0.024, 2, 0.003, 0.7, 1, 1, 0.22, -sg)
        xform(spray, Matrix.Rotation(math.pi / 2, 4, 'Z'))
        parts += spray
    parts.append(tube('string', [pts[1], pts[-2]], 0.0027, string, 4))
    export('bow_5', parts)


FEATHER = [(-0.015, 0.0), (0.022, 0.0), (0.064, 0.03), (0.1, 0.085), (0.06, 0.062), (0.026, 0.042), (-0.005, 0.02)]
QUILL = [(-0.015, 0.0), (0.022, 0.0), (0.064, 0.03), (0.1, 0.085), (0.054, 0.04), (0.016, 0.012), (-0.015, 0.008)]


def bow_sunwing():
    """Lv 52: Sunfire Wing Bow: white-gold limbs that are wings: rows of
    layered white and gold feathers sweep back toward amber tips; above the
    white grip stands a sun-disc with an amber heart and a ring of rays."""
    reset()
    M = sunf()
    wgold, white, amber = M['wgold'], M['white'], M['amber']
    string = mat('GoldString', (0.95, 0.88, 0.6), 0.5)
    pts = bow_curve(0.78, 0.24, 0.06, 61)
    n = len(pts)
    rad = limb_radii(n, 0.021, 0.009)
    fr = bow_frame(pts)
    mid = n // 2
    parts = [tube('limb', pts, rad, wgold, 8, True, 1.15)]
    # feathers along the back of each limb: long quills, a row of coverts over their roots
    for sg in (1, -1):
        for j in range(7):
            i = mid + sg * (7 + j * 3)
            t, b = fr[i]
            if sg < 0:
                t = -t
            sc = 1.9 - 0.2 * j                       # the longest feathers at the shoulder
            base = Vector(pts[i]) + b * rad[i] * 0.5
            parts.append(side_plate('vane', base, t, b, [(a * sc, c * sc) for a, c in FEATHER], 0.005 if j % 2 else 0.008, white, True))
            parts.append(side_plate('quill', base, t, b, [(a * sc, c * sc) for a, c in QUILL], 0.011, wgold, True))
            i2 = i - sg * 2
            t2, b2 = fr[i2]
            if sg < 0:
                t2 = -t2
            parts.append(side_plate('covert', Vector(pts[i2]) + b2 * rad[i2] * 0.5, t2, b2, [(a * sc * 0.55, c * sc * 0.6) for a, c in FEATHER], 0.016, wgold if j % 2 else white, True))
        for j in (2, 11, 20):
            parts.append(limb_band('band', pts, rad, mid + sg * (4 + j), wgold, 1.3, 1.15))
    # amber tips
    for p, d, b, sg in bow_tips(pts):
        parts.append(tube('socket', [p - d * 0.014, p + d * 0.012, p + d * 0.02], [0.011, 0.0135, 0.009], wgold, 8))
        cr = crystal('tip', 0.11, 0.02, amber)
        xform([cr], basis((sg, 0, 0), b, d, tuple(p + d * 0.012)))
        parts.append(cr)
    # grip
    parts.append(cyl('grip', -0.075, 0.075, 0.026, 0.026, M['ivory'], 12))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.07, 0.07, 0.0272, 3.5, 0.0026, wgold, 8, 4, 1.0, hand))
    for z in (-0.08, 0.08):
        parts.append(place(cyl('cap', -0.008, 0.008, 0.03, 0.03, wgold, 14), (0, 0, z)))
    # the sun-disc above the hand, in the bow's plane
    C = Vector((0, 0.024, 0.145))
    parts.append(place(loft('sun', [(-0.011, circle(0.044, 20)), (-0.006, circle(0.054, 20)), (0.006, circle(0.054, 20)), (0.011, circle(0.044, 20))], wgold, True), tuple(C), (0, math.pi / 2, 0)))
    for sx in (-1, 1):
        parts.append(sphere('core', 0.03, amber, (sx * 0.008, C.y, C.z), 10))
        parts[-1].scale = (0.55, 1, 1)
    for j in range(12):
        a = j / 12 * TAU
        dv = Vector((0, math.cos(a), math.sin(a)))
        ln = 0.1 if j % 2 == 0 else 0.078
        if j == 6:
            continue                              # none toward the string
        if abs(dv.y) > 0.9:
            parts.append(tube('ray', [C + dv * 0.048, C + dv * ln], [0.012, 0.0008], wgold, 4, False, 0.42))
        else:
            parts.append(tube('ray', [C + dv * 0.048, C + dv * ln], [0.005, 0.0008], wgold, 4, False, 2.4))
    parts.append(place(crystal('drop', 0.07, 0.013, amber), (0, 0.012, -0.088), (math.pi, 0, 0)))
    parts.append(tube('string', [pts[1], pts[-2]], 0.0027, string, 4))
    export('bow_6', parts)


# ------------------------------------------------------------------ longswords 4-6
def sword_wallguard():
    """Lv 32: Wall-Guard Longsword: a wide sea-steel blade with a broad dark
    fuller, a straight square crossguard crowned with merlons like a wall
    walk and ending in two rings, a teal grip with silver risers and a disc
    pommel inlaid with teal."""
    reset()
    M = tide()
    sea, silver, teal, deep = M['sea'], M['silver'], M['teal'], M['deep']
    L, zb = 1.06, 0.14
    w = lambda t: 0.076 * (1 - 0.14 * t)
    parts = [place(blade('b', L, w, 0.012, sea, 20, None, 0.13), (0, 0, zb))]
    parts.append(place(blade('e', L + 0.004, lambda t: w(t) + 0.006, 0.005, silver, 20, None, 0.13), (0, 0, zb - 0.002)))
    parts += inlay('fuller', zb + 0.05, zb + L * 0.74, lambda t: 0.026 * (1 - 0.55 * t), deep, 0.012)
    parts += inlay('fullerline', zb + 0.06, zb + L * 0.66, lambda t: 0.004 * (1 - 0.5 * t), silver, 0.0132)
    # the crossguard: a square bar, merlons along its top, a ring at each end
    gz = 0.122
    parts.append(bar_x('cross', -0.15, 0.15, gz, 0.019, silver, 4))
    for s in (-1, 1):
        for x in (0.062, 0.096, 0.13):
            parts.append(plate('merlon', [(s * x - 0.011, gz + 0.01), (s * x + 0.011, gz + 0.01), (s * x + 0.011, gz + 0.029), (s * x - 0.011, gz + 0.029)], 0.024, silver))
        parts.append(ring_at('ring%d' % s, (s * 0.176, 0, gz), 0.027, 0.0075, silver, 0.0, 18, 6))
        parts.append(sphere('ringgem%d' % s, 0.0095, M['aqua'], (s * 0.176, 0, gz), 8))
    parts.append(plate('block', [(-0.04, gz - 0.02), (0.04, gz - 0.02), (0.046, gz + 0.03), (0.03, gz + 0.052), (-0.03, gz + 0.052), (-0.046, gz + 0.03)], 0.032, silver))
    parts.append(plate('lozenge', [(0, gz - 0.012), (0.024, gz + 0.014), (0, gz + 0.044), (-0.024, gz + 0.014)], 0.037, teal))
    # the grip: waisted, three silver risers
    parts.append(loft('grip', [(-0.29, circle(0.0155, 12, 1.15)), (-0.12, circle(0.019, 12, 1.15)), (-0.06, circle(0.021, 12, 1.15)), (0.104, circle(0.0185, 12, 1.15))], M['wrap'], True))
    for z, r in ((-0.283, 0.0175), (-0.175, 0.0195), (-0.06, 0.023), (0.03, 0.0215), (0.098, 0.0205)):
        parts.append(place(cyl('riser', -0.0045, 0.0045, r, r, silver, 12, 1.15), (0, 0, z)))
    parts.append(helix('cord', -0.17, -0.066, 0.02, 9, 0.003, M['rope'], 8, 4, 1.15))
    # disc pommel
    pz = -0.336
    parts.append(disc_xz('pommel', (0, 0, pz), 0.048, 0.03, silver, 24, 0.82))
    parts.append(disc_xz('inlay', (0, 0, pz), 0.031, 0.037, teal, 20, 0.86))
    for sy in (-1, 1):
        parts.append(sphere('rivet', 0.009, silver, (0, sy * 0.018, pz), 8, 0.6))
    parts.append(loft('peen', [(pz - 0.062, circle(0.006, 8)), (pz - 0.052, circle(0.011, 8)), (pz - 0.044, circle(0.011, 8))], silver, True))
    export('sword_4', parts)


def sword_purpleborn():
    """Lv 42: Purple-Born Longsword: a tapering court blade with a purple
    fuller edged in gold, heavy gold quillons that curve down to two lion
    heads, a pointed gold langet set with an amethyst, a purple grip crossed
    with gold wire and a gold wheel pommel filled with a faceted amethyst."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    L, zb = 1.1, 0.14
    w = lambda t: 0.062 * (1 - 0.5 * t) * (1.16 if t < 0.06 else 1.0)
    parts = [place(blade('b', L, w, 0.012, steel, 24, None, 0.1), (0, 0, zb))]
    parts += inlay('fuller', zb + 0.06, zb + L * 0.66, lambda t: 0.017 * (1 - 0.6 * t), gold, 0.012)
    parts += inlay('fullerin', zb + 0.075, zb + L * 0.6, lambda t: 0.0095 * (1 - 0.6 * t), purple, 0.0132)
    # quillons down to the lions
    gz = 0.125
    for s in (-1, 1):
        q = [(0, 0, gz), (s * 0.055, 0, gz + 0.004), (s * 0.108, 0, gz - 0.012), (s * 0.148, 0, gz - 0.046), (s * 0.166, 0, gz - 0.084)]
        parts.append(tube('quillon%d' % s, q, [0.017, 0.0155, 0.014, 0.0125, 0.012], gold, 8))
        parts.append(place(cyl('qband%d' % s, -0.005, 0.005, 0.0175, 0.0175, purple, 10), (s * 0.085, 0, gz - 0.002), (0, math.pi / 2 + s * 0.22, 0)))
        head = lion_head(gold, gem, M['dgold'], 6, 9, 1)
        # each lion looks outward and down
        xform(head, Matrix.Translation((s * 0.172, 0, gz - 0.1)) @ Matrix.Rotation(-s * math.radians(40), 4, 'Y') @ Matrix.Rotation(s * math.pi / 2, 4, 'Z') @ Matrix.Scale(0.025, 4))
        parts += head
    parts.append(plate('langet', [(-0.036, gz - 0.022), (0.036, gz - 0.022), (0.04, gz + 0.03), (0.022, gz + 0.064), (0, gz + 0.1), (-0.022, gz + 0.064), (-0.04, gz + 0.03)], 0.034, gold))
    parts.append(plate('langetin', [(-0.02, gz + 0.0), (0.02, gz + 0.0), (0.024, gz + 0.03), (0, gz + 0.078), (-0.024, gz + 0.03)], 0.038, purple))
    for sy in (-1, 1):
        parts.append(sphere('cab', 0.014, gem, (0, sy * 0.017, gz + 0.022), 8, 0.9))
        parts[-1].scale = (1, 0.6, 1.2)
    # grip
    parts.append(loft('grip', [(-0.295, circle(0.016, 12, 1.15)), (-0.1, circle(0.0205, 12, 1.15)), (0.104, circle(0.018, 12, 1.15))], purple, True))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.288, 0.098, 0.0208, 7, 0.0026, gold, 6, 4, 1.15, hand, 0.0, 0.0196))
    for z, r in ((-0.29, 0.019), (-0.1, 0.0228), (0.098, 0.0205)):
        parts.append(place(cyl('band', -0.0055, 0.0055, r, r, gold, 12, 1.15), (0, 0, z)))
    # wheel pommel: a gold rim, the amethyst cut to a low point on both faces
    pz = -0.345
    parts.append(disc_xz('wheel', (0, 0, pz), 0.05, 0.026, gold, 24, 0.86))
    parts.append(place(loft('stone', [(-0.024, circle(0.0008, 8)), (-0.016, circle(0.034, 8)), (0.016, circle(0.034, 8)), (0.024, circle(0.0008, 8))], gem), (0, 0, pz), (math.pi / 2, 0, 0)))
    for k in range(8):
        a = k / 8 * TAU + TAU / 16
        parts.append(sphere('bead', 0.0075, gold, (math.cos(a) * 0.042, 0, pz + math.sin(a) * 0.042), 5))
        parts[-1].scale = (1, 2.0, 1)
    parts.append(loft('neck', [(pz + 0.04, circle(0.014, 10)), (pz + 0.052, circle(0.019, 10))], gold, True))
    parts.append(loft('peen', [(pz - 0.066, circle(0.005, 8)), (pz - 0.056, circle(0.011, 8)), (pz - 0.046, circle(0.012, 8))], gold, True))
    export('sword_5', parts)


def sword_seraph():
    """Lv 52: Seraph Flame Longsword: a pale flame blade whose two edges wave
    together to the point, a white-gold spine; a crossguard of two spread
    wings with hanging white feathers about a sun gem, a white grip crossed
    with white-gold wire and a sun pommel with an amber heart."""
    reset()
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']
    L, zb = 1.1, 0.15
    fade = lambda t: min(1.0, max(0.0, (t - 0.07) / 0.1))
    cx = lambda t: 0.0115 * math.sin(t * TAU * 5.5) * fade(t) * (1 - 0.45 * t)
    w = lambda t: 0.058 * (1 - 0.4 * t) * (1 + 0.09 * math.sin(t * TAU * 11 + 1.0) * fade(t))
    parts = [place(blade('b', L, w, 0.012, pale, 66, cx, 0.09), (0, 0, zb))]
    body = L - 0.09
    parts += inlay('spine', zb + 0.03, zb + body * 0.8, lambda u: 0.008 * (1 - 0.7 * u), wgold, 0.012, lambda u: cx((0.03 + body * 0.8 * u) / body), 33)
    parts.append(loft('sleeve', [(zb - 0.01, circle(0.036, 12, 1.0, 0.32)), (zb + 0.05, circle(0.026, 12, 1.0, 0.3))], wgold, True))
    # the wings
    gz = 0.13
    n_wing = len(parts)
    for s in (-1, 1):
        arm = [(s * 0.012, 0, gz), (s * 0.06, 0, gz + 0.026), (s * 0.118, 0, gz + 0.03), (s * 0.17, 0, gz + 0.012), (s * 0.2, 0, gz - 0.016)]
        parts.append(tube('arm%d' % s, arm, [0.016, 0.0145, 0.012, 0.009, 0.004], wgold, 8))
        for j, (bx, bz, deg, ln, wd) in enumerate(((0.195, -0.012, -38, 0.075, 0.0135), (0.172, 0.008, -54, 0.088, 0.015), (0.146, 0.02, -66, 0.09, 0.016), (0.118, 0.026, -75, 0.084, 0.016),
                                                   (0.09, 0.026, -82, 0.072, 0.0155), (0.062, 0.022, -88, 0.058, 0.015), (0.036, 0.012, -92, 0.044, 0.014))):
            a = math.radians(deg)
            parts.append(feather('f%d%d' % (s, j), (s * bx, 0.0025 * (j % 2), gz + bz), (s * math.cos(a), 0, math.sin(a)), ln, wd, white if j % 2 == 0 else wgold, 6, 0.3, (s * 0.014, 0, 0)))
        for sy in (-1, 1):
            for j, (bx, bz) in enumerate(((0.14, 0.024), (0.094, 0.03), (0.05, 0.022))):
                parts.append(feather('c%d%d' % (s, j), (s * bx, sy * 0.007, gz + bz), (s * 0.35, 0, -1), 0.042, 0.015, wgold, 5, 0.3))
    xform(parts[n_wing:], Matrix.Translation((0, 0, gz)) @ Matrix.Scale(0.86, 4) @ Matrix.Translation((0, 0, -gz)))
    parts.append(disc_xz('sun', (0, 0, gz + 0.004), 0.03, 0.036, wgold, 16))
    for sy in (-1, 1):
        parts.append(sphere('sungem', 0.019, amber, (0, sy * 0.016, gz + 0.004), 10, 1.0))
        parts[-1].scale = (1, 0.6, 1)
    # grip
    parts.append(cyl('grip', -0.3, 0.11, 0.0165, 0.019, M['ivory'], 12, 1.15))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.293, 0.1, 0.018, 6, 0.0026, wgold, 6, 4, 1.15, hand, 0.0, 0.0205))
    for z, r in ((-0.294, 0.0195), (-0.1, 0.0205), (0.1, 0.0225)):
        parts.append(place(cyl('band', -0.0055, 0.0055, r, r, wgold, 12, 1.15), (0, 0, z)))
    # sun pommel
    pz = -0.35
    parts.append(disc_xz('pommel', (0, 0, pz), 0.033, 0.028, wgold, 20))
    for sy in (-1, 1):
        parts.append(sphere('pgem', 0.021, amber, (0, sy * 0.012, pz), 10))
        parts[-1].scale = (1, 0.6, 1)
    for j in range(12):
        a = j / 12 * TAU
        if j == 3:
            continue                                  # the grip stands there
        ln = 0.074 if j % 2 else 0.056
        parts.append(spike('ray', (math.cos(a) * 0.029, 0, pz + math.sin(a) * 0.029), (math.cos(a) * ln, 0, pz + math.sin(a) * ln), 0.0105, wgold))
    parts.append(loft('neck', [(pz + 0.028, circle(0.014, 10)), (pz + 0.05, circle(0.019, 10))], wgold, True))
    export('sword_6', parts)


# ------------------------------------------------------------------ round shields 4-6
def shield_tidewatch():
    """Lv 32: Tidewatch Buckler: a turned sea-steel disc with four raised
    silver rings that run in waves, teal enamel between them and a ring of
    pearls, a great domed aquamarine in a clawed silver bezel, and a rim of
    laid rope held by silver clasps."""
    reset()
    R = 0.3
    M = tide()
    silver, pearl, rope = M['silver'], M['pearl'], M['rope']
    RINGS = (0.118, 0.162, 0.206, 0.25)

    def dome(r):
        return 0.045 * (1 - (r / R) ** 2)

    def ring_r(k, a):
        return RINGS[k] + 0.0075 * np.sin(12 * a + k * math.pi)

    def face_h(r, a):
        h = dome(r) + 0.01 * sstep(0.105, 0.09, r)
        for k in range(4):
            h = h + 0.0085 * ridge(r - ring_r(k, a), 0.0075)
        return h

    def face_col(x, z):
        r = np.hypot(x, z) + 1e-6
        a = np.arctan2(z, x)
        col = np.array([0.5, 0.62, 0.72]) * (0.84 + 0.16 * np.sin(r * 520 + 1.5 * np.sin(a * 3)))[..., None]
        band = (r > ring_r(1, a)) & (r < ring_r(2, a))
        teal = np.array([0.02, 0.4, 0.42]) * (0.8 + 0.2 * np.sin(a * 24 + 14 * np.sin(r * 60)))[..., None]
        col = np.where(band[..., None], teal, col)
        col = np.where((r > ring_r(3, a))[..., None], np.array([0.16, 0.27, 0.34]) * (0.85 + 0.15 * np.sin(a * 96))[..., None], col)
        inner = r < ring_r(0, a)
        crest = inner & (np.sin(r * 150 - 2.0 * np.sin(a * 12)) > 0.86) & (r > 0.095)
        col = np.where(crest[..., None], np.array([0.86, 0.9, 0.93]), col)
        for k in range(4):
            col = np.where((ridge(r - ring_r(k, a), 0.0075) > 0.42)[..., None], np.array([0.9, 0.92, 0.94]), col)
        return col

    Rr, A, S = polar(0.003, R, 36, 96)
    parts = [relief('face', Rr * np.cos(A), Rr * np.sin(A), face_h(Rr, A), face_col, 0.26, 0.9, 0.0, 0.0, None, 1024, 0.0, 0.45)]
    for k in range(12):
        a = k / 12 * TAU + TAU / 24
        r = 0.184
        parts.append(sphere('pearl', 0.0105, pearl, (math.cos(a) * r, -dome(r) - 0.006, math.sin(a) * r), 6))
    # the boss: an aquamarine dome in a silver bezel with six claws
    y0 = -dome(0.0) - 0.006
    parts.append(facing(loft('bezel', [(0, circle(0.1, 28)), (0.014, circle(0.096, 28)), (0.026, circle(0.08, 28))], silver, True), y0))
    gemo = sphere('aqua', 0.08, M['aqua'], (0, y0 - 0.018, 0), 16)
    gemo.scale = (1, 0.62, 1)
    parts.append(gemo)
    for k in range(6):
        a = k / 6 * TAU
        ca, sa = math.cos(a), math.sin(a)
        parts.append(tube('claw', [(ca * 0.098, y0 - 0.006, sa * 0.098), (ca * 0.084, y0 - 0.036, sa * 0.084), (ca * 0.056, y0 - 0.057, sa * 0.056)], [0.009, 0.008, 0.002], silver, 6, True, 0.6))
    # rope rim and its clasps
    parts += rope_ring('rope', R + 0.004, -0.005, 0.0085, 0.0098, rope, 34, 5, 4)
    for k in range(8):
        a = k / 8 * TAU
        o = Vector((math.cos(a), 0, math.sin(a)))
        c = o * (R + 0.004) + Vector((0, -0.005, 0))
        loop = [c + (o * math.cos(b) + Vector((0, 1, 0)) * math.sin(b)) * 0.02 for b in (j / 10 * TAU for j in range(11))]
        parts.append(tube('clasp', loop, 0.0075, silver, 6, True, 2.2, False))
    parts += round_back(R)
    export('shield_round_4', parts)


def shield_porphyry():
    """Lv 42: Porphyry Medallion: a domed field of purple enamel traced with
    gold, a gold laurel wreath laid round it and tied below, an amethyst where
    the branches meet, a raised gold lion mask with a ring in its jaws, and a
    heavy gold rim set with amethysts."""
    reset()
    R = 0.3
    M = porph()
    gold, gem = M['gold'], M['gem']

    def dome(r):
        return 0.06 * (1 - (r / R) ** 2)

    def face_h(r, a):
        return dome(r) + 0.007 * ridge(r - 0.272, 0.006) + 0.006 * ridge(r - 0.15, 0.006) + 0.012 * sstep(0.13, 0.115, r)

    def face_col(x, z):
        r = np.hypot(x, z) + 1e-6
        a = np.arctan2(z, x)
        g = np.array([1.0, 0.7, 0.18])
        col = np.array([0.15, 0.015, 0.23]) * (0.75 + 0.35 * (r / R))[..., None]
        fil = (np.abs(np.sin(a * 16 + 5 * np.sin(r * 42))) < 0.055) & (r > 0.158) & (r < 0.264)
        col = np.where(fil[..., None], g * 0.7, col)
        dots = (np.hypot(((a * 24 / TAU) % 1.0 - 0.5) * TAU / 24 * r, r - 0.262) < 0.0035)
        col = np.where(dots[..., None], g, col)
        col = np.where(((ridge(r - 0.272, 0.006) > 0.4) | (ridge(r - 0.15, 0.006) > 0.4) | (r > 0.284))[..., None], g, col)
        flute = 0.78 + 0.22 * np.cos(a * 20)
        return np.where((r < 0.13)[..., None], g * flute[..., None], col)

    Rr, A, S = polar(0.003, R, 36, 96)
    parts = [relief('face', Rr * np.cos(A), Rr * np.sin(A), face_h(Rr, A), face_col, 0.25, 0.45, 0.0, 0.0, None, 1024, 0.0, 0.45)]
    surf = lambda x, z: -dome(math.hypot(x, z)) - 0.007
    RW = 0.214
    for s in (-1, 1):
        br = []
        for k in range(24):
            a = math.radians(-90 + s * (5 + k / 23 * 166))
            br.append((math.cos(a) * RW, surf(math.cos(a) * RW, math.sin(a) * RW), math.sin(a) * RW))
        parts += laurel('wreath%d' % s, br, gold, 0.058, 0.0165, 1, 0.005, 0.6, 1, s, 0.32, 0, surf)
    parts.append(sphere('knot', 0.016, gold, (0, surf(0, -RW) - 0.008, -RW), 8))
    for s in (-1, 1):
        parts.append(tube('tail%d' % s, [(s * 0.008, surf(0, -RW) - 0.006, -RW), (s * 0.03, surf(0.03, -0.245) - 0.002, -0.245), (s * 0.022, surf(0.022, -0.268), -0.27)], [0.008, 0.0095, 0.006], gold, 6, True, 0.3))
    parts.append(sphere('topgem', 0.017, gem, (0, surf(0, RW) - 0.008, RW), 10, 0.8))
    parts.append(ring_xz('topbezel', 0.019, surf(0, RW) - 0.003, 0.005, gold, 16, 0.0, RW))
    # the lion mask
    y0 = -dome(0.0) - 0.012
    head = lion_head(gold, gem, M['dgold'], 12, 16)
    xform(head, Matrix.Translation((0, y0 - 0.03, 0.008)) @ Matrix.Diagonal((0.068, 0.05, 0.068, 1.0)))
    parts += head
    parts.append(ring_xz('knocker', 0.033, y0 - 0.1, 0.0065, gold, 24, 0.0, -0.062))
    # rim
    parts.append(ring_xz('rim', R + 0.004, -0.003, 0.016, gold, 72))
    for k in range(12):
        a = k / 12 * TAU + TAU / 24
        parts.append(sphere('rimgem', 0.011, gem, (math.cos(a) * (R + 0.004), -0.018, math.sin(a) * (R + 0.004)), 6))
    parts += round_back(R)
    export('shield_round_5', parts)


def shield_halo():
    """Lv 52: Sunfire Halo Shield: a white-gold sun: a domed disc chased with
    rays about a great glowing amber, eight long rays and eight flames between
    them standing out past its rim, and a halo ring carried on the long rays
    clear of the disc, a citrine at every crossing."""
    reset()
    M = sunf()
    pale, wgold, amber = M['pale'], M['wgold'], M['amber']
    Rd, RH = 0.235, 0.335

    def dome(r):
        return 0.055 * (1 - (r / Rd) ** 2)

    def rays(r, a):
        da = ((a * 16 / TAU + 0.5) % 1.0 - 0.5) * TAU / 16 * r
        w = 0.004 + 0.017 * np.clip((r - 0.085) / 0.14, 0, 1)
        return ridge(da, w) * sstep(0.09, 0.105, r) * sstep(Rd - 0.008, Rd - 0.024, r)

    def face_h(r, a):
        return dome(r) + 0.009 * rays(r, a) + 0.008 * ridge(r - 0.094, 0.006) + 0.006 * ridge(r - (Rd - 0.012), 0.006)

    def face_col(x, z):
        r = np.hypot(x, z) + 1e-6
        a = np.arctan2(z, x)
        g = np.array([0.96, 0.88, 0.62])
        steel = np.array([0.9, 0.91, 0.95]) * (0.86 + 0.14 * np.sin(a * 160))[..., None]
        m = rays(r, a)
        col = np.where((m > 0.4)[..., None], g * (0.82 + 0.18 * m)[..., None], steel)
        tri = (np.abs(((a * 32 / TAU) % 1.0) - 0.5) < (Rd - 0.014 - r) * 9) & (r > Rd - 0.07) & (m < 0.4)
        col = np.where(tri[..., None], g * 0.9, col)
        col = np.where(((ridge(r - 0.094, 0.006) > 0.4) | (r > Rd - 0.02) | (r < 0.09))[..., None], g, col)
        return col

    Rr, A, S = polar(0.003, Rd, 30, 96)
    parts = [relief('face', Rr * np.cos(A), Rr * np.sin(A), face_h(Rr, A), face_col, 0.2, 1.0, 0.0, 0.0, None, 1024, 0.0, 0.45)]
    parts.append(ring_xz('rim', Rd, -0.004, 0.0125, wgold, 72))
    # long rays out through the halo, flames between them
    for j in range(16):
        a = j / 16 * TAU + TAU / 32
        o = Vector((math.cos(a), 0, math.sin(a)))
        tg = Vector((-o.z, 0, o.x))
        if j % 2 == 0:
            parts.append(tube('ray', [o * 0.2 + Vector((0, -dome(0.2) - 0.006, 0)), o * 0.29 + Vector((0, -0.016, 0)), o * 0.42 + Vector((0, -0.012, 0))],
                              [0.026, 0.019, 0.001], wgold, 4, False, 0.4))
            parts.append(sphere('cit', 0.0125, M['citrine'], tuple(o * RH + Vector((0, -0.03, 0))), 6))
        else:
            fl = [o * 0.205 + Vector((0, -dome(0.205) - 0.005, 0)), o * 0.24 + tg * 0.012 + Vector((0, -0.012, 0)), o * 0.27 - tg * 0.01 + Vector((0, -0.01, 0)),
                  o * 0.297 + tg * 0.008 + Vector((0, -0.008, 0)), o * 0.318 + Vector((0, -0.008, 0))]
            parts.append(tube('flame', fl, [0.02, 0.017, 0.013, 0.008, 0.001], pale, 6, True, 0.35))
    parts.append(ring_xz('halo', RH, -0.014, 0.011, wgold, 96))
    parts.append(ring_xz('halo2', RH - 0.019, -0.012, 0.0045, wgold, 64))
    # the amber heart in a bezel with a corona of small rays
    y0 = -dome(0.0) - 0.004
    parts.append(facing(loft('bezel', [(0, circle(0.094, 28)), (0.014, circle(0.09, 28)), (0.026, circle(0.076, 28))], wgold, True), y0))
    core = sphere('core', 0.076, amber, (0, y0 - 0.018, 0), 16)
    core.scale = (1, 0.6, 1)
    parts.append(core)
    for j in range(16):
        a = j / 16 * TAU
        o = Vector((math.cos(a), 0, math.sin(a)))
        parts.append(tube('corona', [o * 0.088 + Vector((0, -dome(0.088) - 0.016, 0)), o * (0.142 if j % 2 == 0 else 0.124) + Vector((0, -dome(0.135) - 0.006, 0))], [0.012, 0.001], wgold, 4, False, 0.45))
    parts += round_back(Rd)
    export('shield_round_6', parts)


# ------------------------------------------------------------------ kite shields 4-6
def shield_seawall():
    """Lv 32: Sea-Wall Kite: a tall teal kite with a band of pale masonry and
    battlements across it and painted swell below, a silver rib up the middle
    that parts into three tines like a trident about an aquamarine, wave
    scrolls at its foot, a riveted silver rim and merlons along the top edge."""
    reset()
    k = Kite(0.25, 0.3, 0.64, 0.06)
    M = tide()
    silver = M['silver']
    W0, CH, NC = 0.045, 0.035, 4                     # the wall: its foot, course height, courses
    W1 = W0 + CH * NC

    def wall(x, z):
        course = np.floor((z - W0) / CH)
        body = (z >= W0) & (z < W1)
        merlon = (z >= W1) & (z < W1 + 0.036) & ((((x + 0.0275) / 0.11) % 1.0) < 0.5)
        xx = x + (course % 2) * 0.04
        mortar = body & ((((xx / 0.08) % 1.0) < 0.07) | ((((z - W0) / CH) % 1.0) < 0.1))
        return body | merlon, mortar, np.floor(xx / 0.08) * 3.7 + course * 1.3

    def col(x, z):
        hw = kite_hw(z, k.w, k.top, k.bottom)
        depth = np.clip((z + k.bottom) / (k.top + k.bottom), 0, 1)
        sea = lerp3((0.01, 0.2, 0.26), (0.03, 0.42, 0.44), depth)
        swell = (np.sin(z * 70 + 2.4 * np.sin(x * 26 + z * 9)) > 0.9) & (z < W0 - 0.02)
        c = np.where(swell[..., None], np.array([0.5, 0.82, 0.82]), sea)
        inw, mortar, idx = wall(x, z)
        stone = np.array([0.78, 0.8, 0.8]) * (0.86 + 0.14 * np.sin(idx * 2.1))[..., None]
        c = np.where(inw[..., None], stone, c)
        c = np.where(mortar[..., None], np.array([0.26, 0.3, 0.33]), c)
        border = (np.abs(x) > hw - 0.03) | (z > k.top - 0.02)
        return np.where(border[..., None], np.array([0.86, 0.88, 0.91]), c)

    def h_fn(X, Z):
        inw, mortar, idx = wall(X, Z)
        return 0.005 * (inw & ~mortar)

    parts = [k.face('wall', col, 0.35, 0.35, 1024, 78, 35, 0.5, h_fn)]
    parts.append(tube('rim', k.outline(1.0, 0.004, 80), 0.014, silver, 7, True, 1.0, False))
    for q in k.outline(0.9, 0.0, 26)[:-1]:
        parts.append(sphere('rivet', 0.008, silver, (q[0], q[1] - 0.008, q[2]), 5))
    # the rib and its three tines
    stem = [(0, -0.57 + i / 16 * 0.55) for i in range(17)]
    parts.append(tube('rib', k.path(stem, 0.006), 0.015, silver, 6, True, 0.5))
    parts.append(tube('tine', k.path([(0, -0.02), (0, 0.1), (0, 0.19), (0, 0.215), (0, 0.27)], 0.008), [0.013, 0.012, 0.012, 0.024, 0.001], silver, 6, True, 0.5))
    for s in (-1, 1):
        tine = [(0, -0.05), (s * 0.045, -0.036), (s * 0.085, 0.0), (s * 0.1, 0.06), (s * 0.1, 0.13), (s * 0.1, 0.155), (s * 0.104, 0.205)]
        parts.append(tube('tine%d' % s, k.path(tine, 0.008), [0.013, 0.013, 0.012, 0.012, 0.011, 0.021, 0.001], silver, 6, True, 0.5))
        sp = spiral(s * 0.05, -0.47, 0.05, 1.15, math.pi if s > 0 else 0.0, s, 22, 0.8)
        parts.append(tube('scroll%d' % s, k.path(sp, 0.007), [0.011 - 0.007 * i / 22 for i in range(23)], silver, 6))
        sp = spiral(s * 0.036, -0.34, 0.036, 1.1, math.pi if s > 0 else 0.0, s, 18, 0.8)
        parts.append(tube('scrollb%d' % s, k.path(sp, 0.007), [0.009 - 0.006 * i / 18 for i in range(19)], silver, 6))
    yc = k.ys(0, -0.045)
    parts.append(ring_xz('bezel', 0.034, yc - 0.012, 0.008, silver, 24, 0.0, -0.045))
    g = sphere('aqua', 0.031, M['aqua'], (0, yc - 0.014, -0.045), 12)
    g.scale = (1, 0.7, 1)
    parts.append(g)
    # merlons along the top edge and a pointed foot
    for x in (-0.168, -0.084, 0.0, 0.084, 0.168):
        z0 = k.top * math.sqrt(max(0.0, 1 - (x / k.w) ** 2))
        parts.append(plate('merlon', [(x - 0.024, z0 - 0.012), (x + 0.024, z0 - 0.012), (x + 0.024, z0 + 0.034), (x - 0.024, z0 + 0.034)], 0.022, silver, -0.006))
    parts.append(loft('foot', [(-k.bottom - 0.05, circle(0.001, 8)), (-k.bottom + 0.01, circle(0.018, 8)), (-k.bottom + 0.035, circle(0.012, 8))], silver, True))
    parts += k.back()
    export('shield_kite_4', parts)


def shield_laurel():
    """Lv 42: Imperial Laurel Kite: a broad round-shouldered kite of purple
    enamel diapered with gold, a gold border set with studs, and on it a great
    gold laurel wreath tied with a ribbon about an eight-rayed boss with an
    amethyst heart."""
    reset()
    k = Kite(0.29, 0.38, 0.56, 0.065)
    M = porph()
    gold, gem = M['gold'], M['gem']
    CZ = 0.04

    def col(x, z):
        g = np.array([1.0, 0.7, 0.18])
        hw = kite_hw(z, k.w, k.top, k.bottom)
        base = np.array([0.15, 0.015, 0.23]) * (0.85 + 0.15 * np.cos(x * 9))[..., None]
        u, v = (x + z) * 22, (x - z) * 22
        lat = (np.abs((u % 1.0) - 0.5) > 0.46) | (np.abs((v % 1.0) - 0.5) > 0.46)
        c = base * np.where(lat[..., None], 1.9, 1.0)
        dot = np.hypot((u % 1.0) - 0.5, (v % 1.0) - 0.5) < 0.09
        c = np.where(dot[..., None], g * 0.85, c)
        edge = np.minimum(hw - np.abs(x), (k.top - z) * 1.2)
        c = np.where(((edge < 0.05) & (edge > 0.043))[..., None], g, c)
        return np.where((edge < 0.036)[..., None], g * (0.82 + 0.18 * np.sin((x + z) * 180))[..., None], c)

    parts = [k.face('laurel', col, 0.25, 0.45, 1024, 72, 33, 0.5)]
    parts.append(tube('rim', k.outline(1.0, 0.004, 84), 0.016, gold, 7, True, 1.0, False))
    for i, q in enumerate(k.outline(0.925, 0.0, 30)[:-1]):
        parts.append(sphere('stud', 0.0095, gem if i % 5 == 0 else gold, (q[0], q[1] - 0.009, q[2]), 5))
    # the wreath
    surf = lambda x, z: k.ys(x, z, 0.007)
    RW = 0.158
    for s in (-1, 1):
        br = []
        for j in range(22):
            a = math.radians(-90 + s * (6 + j / 21 * 158))
            x, z = math.cos(a) * RW, CZ + math.sin(a) * RW * 1.06
            br.append((x, surf(x, z), z))
        parts += laurel('wreath%d' % s, br, gold, 0.07, 0.02, 1, 0.006, 0.62, 1, s, 0.3, 0, surf)
    zt = CZ - RW * 1.06
    parts.append(sphere('knot', 0.02, gold, (0, surf(0, zt) - 0.01, zt), 8))
    for s in (-1, 1):
        tail = [(s * 0.01, zt), (s * 0.04, zt - 0.03), (s * 0.075, zt - 0.03), (s * 0.1, zt - 0.052), (s * 0.118, zt - 0.09)]
        parts.append(tube('tail%d' % s, k.path(tail, 0.008), [0.012, 0.016, 0.016, 0.014, 0.003], gold, 6, True, 0.22))
    # the boss: eight rays and an amethyst
    yc = k.ys(0, CZ)
    for j in range(8):
        a = j / 8 * TAU + TAU / 16
        ln = 0.1 if j % 2 == 0 else 0.07
        parts.append(tube('ray', k.path([(math.cos(a) * 0.03, CZ + math.sin(a) * 0.03), (math.cos(a) * ln * 0.6, CZ + math.sin(a) * ln * 0.6), (math.cos(a) * ln, CZ + math.sin(a) * ln)], 0.01),
                          [0.02, 0.012, 0.001], gold, 4, False, 0.5))
    parts.append(facing(loft('boss', [(0, circle(0.05, 20)), (0.014, circle(0.046, 20)), (0.024, circle(0.036, 20))], gold, True), yc - 0.004))
    parts[-1].location.z = CZ
    g = sphere('heart', 0.036, gem, (0, yc - 0.03, CZ), 12)
    g.scale = (1, 0.65, 1)
    parts.append(g)
    parts.append(loft('foot', [(-k.bottom - 0.045, circle(0.001, 8)), (-k.bottom - 0.012, circle(0.02, 8)), (-k.bottom + 0.012, circle(0.02, 8)), (-k.bottom + 0.035, circle(0.012, 8))], gold, True))
    parts += k.back()
    export('shield_kite_5', parts)


def shield_seraph():
    """Lv 52: Seraph Wing Aegis: a kite made of two folded wings: white-gold
    arms arch over the shoulders, rows of white and gold feathers hang from
    them and close to a point at the foot, and where the wings meet burns a
    sun gem in a ring of rays above a white-gold spine."""
    reset()
    k = Kite(0.25, 0.3, 0.58, 0.055)
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']

    def col(x, z):
        hw = kite_hw(z, k.w, k.top, k.bottom)
        base = np.array([0.93, 0.92, 0.88])
        sc = (np.abs(np.sin((z * 30) + np.abs(np.sin(x * 34)) * 1.6)) < 0.12)
        c = np.where(sc[..., None], np.array([0.96, 0.88, 0.62]), base)
        return np.where((np.abs(x) > hw - 0.02)[..., None], np.array([0.96, 0.88, 0.62]), c)

    parts = [k.face('aegis', col, 0.3, 0.3, 512, 58, 25, 0.5)]

    def quill(name, b, tip, wid, m, off, shaft=True, n=6):
        pts = [(b[0] + (tip[0] - b[0]) * f, b[1] + (tip[1] - b[1]) * f) for f in (0.0, 0.28, 0.7, 1.0)]
        out = [tube(name, k.path(pts, off), [wid * 0.6, wid, wid * 0.85, 0.0015], m, n, True, 0.22)]
        if shaft:
            out.append(tube(name + 's', k.path(pts[:3] + [(b[0] + (tip[0] - b[0]) * 0.93, b[1] + (tip[1] - b[1]) * 0.93)], off + wid * 0.2), 0.0032, wgold, 4))
        return out

    for s in (-1, 1):
        # primaries: a fan from under the wrist down to the kite's edge, the innermost to the foot
        for j in range(7):
            zt = -0.6 + j * 0.086
            xt = float(k.hw(max(zt, -k.bottom + 0.001))) * 1.04 if j else 0.016
            parts += quill('prim%d%d' % (s, j), (s * (0.07 + j * 0.024), 0.11 + j * 0.012), (s * xt, zt), 0.034, white, 0.004 + 0.002 * j)
        # secondaries: pale steel, leaning in toward the spine
        for j in range(6):
            xb = 0.045 + j * 0.036
            parts += quill('sec%d%d' % (s, j), (s * xb, 0.225), (s * (xb * 0.8 + 0.004), -0.025 + j * 0.015), 0.035, pale, 0.018 + 0.001 * j)
        # coverts: a short white-gold row under the arm
        for j in range(6):
            xb = 0.04 + j * 0.04
            zb = 0.262 + 0.05 * math.sin(min(1.0, j / 4.5) * math.pi) - 0.02 * max(0, j - 4)
            parts += quill('cov%d%d' % (s, j), (s * xb, zb), (s * (xb * 0.9 + 0.01), zb - 0.125), 0.035, wgold, 0.029, False)
        arm = [(s * 0.0, 0.262), (s * 0.055, 0.312), (s * 0.125, 0.338), (s * 0.2, 0.315), (s * 0.256, 0.255), (s * 0.284, 0.17), (s * 0.288, 0.07), (s * 0.274, -0.02), (s * 0.25, -0.09)]
        parts.append(tube('arm%d' % s, k.path(arm, 0.03), [0.02, 0.023, 0.023, 0.021, 0.018, 0.015, 0.012, 0.008, 0.003], wgold, 8))
        parts.append(sphere('wrist%d' % s, 0.026, wgold, (s * 0.256, k.ys(s * 0.256, 0.255, 0.034), 0.255), 8))
    # the spine between the wings and the sun gem where they meet
    parts.append(tube('spine', k.path([(0, 0.1), (0, -0.2), (0, -0.5), (0, -0.6)], 0.026), [0.016, 0.012, 0.008, 0.002], wgold, 6, True, 0.5))
    GZ = 0.14
    yc = k.ys(0, GZ, 0.046)
    for j in range(12):
        a = j / 12 * TAU
        ln = 0.125 if j % 2 == 0 else 0.092
        parts.append(tube('ray', [(math.cos(a) * 0.045, yc, GZ + math.sin(a) * 0.045), (math.cos(a) * ln, yc + 0.01, GZ + math.sin(a) * ln)], [0.016, 0.001], wgold, 4, False, 0.45))
    parts.append(facing(loft('bezel', [(0, circle(0.064, 24)), (0.012, circle(0.06, 24)), (0.02, circle(0.05, 24))], wgold, True), yc + 0.004))
    parts[-1].location.z = GZ
    g = sphere('sungem', 0.05, amber, (0, yc - 0.018, GZ), 14)
    g.scale = (1, 0.62, 1)
    parts.append(g)
    parts.append(loft('foot', [(-k.bottom - 0.06, circle(0.001, 8)), (-k.bottom - 0.01, circle(0.014, 8)), (-k.bottom + 0.03, circle(0.01, 8))], wgold, True))
    parts.append(sphere('footgem', 0.013, amber, (0, -0.036, -k.bottom + 0.05), 8))
    parts += k.back()
    export('shield_kite_6', parts)


BUILD = {
    'blade_1': jian_bamboo, 'blade_2': jian_azure, 'blade_3': jian_phoenix,
    'shield_round_1': shield_rattan, 'shield_round_2': shield_qilin, 'shield_round_3': shield_vermilion_sun,
    'sword_1': sword_militia, 'sword_2': sword_captain, 'sword_3': sword_dawn,
    'shield_kite_1': shield_oak, 'shield_kite_2': shield_lion, 'shield_kite_3': shield_aegis,
    'bow_1': bow_hunter, 'bow_2': bow_crimson, 'bow_3': bow_dragon,
    'saber_1': dao_guard, 'saber_2': dao_tiger, 'saber_3': dao_nine_rings,
    'spear_1': spear_ash, 'spear_2': spear_serpent, 'spear_3': spear_dragon,
    # the western city's smith (Lv 32 / 42 / 52)
    'blade_4': jian_tidewatch, 'blade_5': jian_porphyry, 'blade_6': jian_seraph,
    'spear_4': spear_harbour, 'spear_5': spear_standard, 'spear_6': spear_seraph,
    'bow_4': bow_seahorn, 'bow_5': bow_porphyry, 'bow_6': bow_sunwing,
    'sword_4': sword_wallguard, 'sword_5': sword_purpleborn, 'sword_6': sword_seraph,
    'shield_round_4': shield_tidewatch, 'shield_round_5': shield_porphyry, 'shield_round_6': shield_halo,
    'shield_kite_4': shield_seawall, 'shield_kite_5': shield_laurel, 'shield_kite_6': shield_seraph,
    'saber_4': dao_galley, 'saber_5': dao_purple_lion, 'saber_6': dao_crescent,
}


if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(BUILD)
    for k in want:
        BUILD[k]()
