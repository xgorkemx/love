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


def cr(pts, per=5):
    """A smooth run through 2D points (Catmull-Rom), `per` samples a span, both ends included."""
    P = [Vector(p) for p in pts]
    n = len(P)
    out = []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for k in range(per):
            u = k / per
            out.append(tuple(0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)))
    out.append(tuple(P[-1]))
    return out


def mirror_x(right):
    """A symmetric outline from its right half (bottom to tip; points on the axis are not doubled)."""
    return list(right) + [(-x, z) for x, z in reversed(right) if x > 1e-6]


def at2(outline, base, d, k=1.0, flip=1):
    """Set a local outline (u along, v across) at `base` pointing along `d` in the X-Z plane."""
    d = Vector(d).normalized()
    s = Vector((-d.y, d.x)) * flip
    return [(base[0] + (d.x * u + s.x * v) * k, base[1] + (d.y * u + s.y * v) * k) for u, v in outline]


def _clean(outline, eps=2e-4):
    out = []
    for p in outline:
        if not out or (Vector(p) - Vector(out[-1])).length > eps:
            out.append(tuple(p))
    if len(out) > 1 and (Vector(out[0]) - Vector(out[-1])).length <= eps:
        out.pop()
    return out


def _inner(outline, d):
    """The outline moved inward by d along each corner's bisector, held back
    where the shape is thin or comes to a point so that the result never folds
    over itself."""
    P = [Vector(p) for p in outline]
    n = len(P)
    area = sum(P[i].x * P[(i + 1) % n].y - P[(i + 1) % n].x * P[i].y for i in range(n))
    sg = 1.0 if area > 0 else -1.0
    seg = [(P[(i + 1) % n] - P[i]).length for i in range(n)]
    arc = [0.0]
    for i in range(n - 1):
        arc.append(arc[-1] + seg[i])
    total = arc[-1] + seg[-1]
    bis, move = [], []
    for i in range(n):
        a, v, b = P[i - 1], P[i], P[(i + 1) % n]
        e1, e2 = (v - a).normalized(), (b - v).normalized()
        n1, n2 = Vector((-e1.y, e1.x)) * sg, Vector((-e2.y, e2.x)) * sg
        bi = n1 + n2
        if bi.length < 1e-6:
            bi = n1.copy()
        bi.normalize()
        gap = 1e9
        for j in range(n):
            if j == i or (j + 1) % n == i:
                continue
            p, r = P[j], P[(j + 1) % n] - P[j]
            u = max(0.0, min(1.0, (v - p).dot(r) / max(r.length_squared, 1e-18)))
            dist = (p + r * u - v).length
            along = abs(arc[j] + seg[j] * u - arc[i])
            if dist < 0.55 * min(along, total - along):
                gap = min(gap, dist)
        bis.append(bi)
        move.append(min((d(v.x, v.y) if callable(d) else d) / max(0.4, bi.dot(n1)), 0.42 * gap))
    for _ in range(2):                         # no corner may reach much further in than its neighbours
        for i in list(range(n)) + list(range(n - 1, -1, -1)):
            move[i] = min(move[i], move[i - 1] + 0.5 * seg[i - 1], move[(i + 1) % n] + 0.5 * seg[i])

    def crossing(Q):
        bad = set()
        for i in range(n):
            a, b = Q[i], Q[(i + 1) % n]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                c, e = Q[j], Q[(j + 1) % n]
                r, q = b - a, e - c
                den = r.x * q.y - r.y * q.x
                if abs(den) < 1e-14:
                    continue
                w = c - a
                t = (w.x * q.y - w.y * q.x) / den
                u = (w.x * r.y - w.y * r.x) / den
                if 1e-6 < t < 1 - 1e-6 and 1e-6 < u < 1 - 1e-6:
                    bad.update((i, (i + 1) % n, j, (j + 1) % n))
        return bad
    for _ in range(12):
        Q = [P[i] + bis[i] * move[i] for i in range(n)]
        bad = crossing(Q)
        if not bad:
            break
        for i in bad:
            move[i] *= 0.55
    return [P[i] + bis[i] * move[i] for i in range(n)]


def cut_blade(name, outline, th, m, bevel=0.011, edge=None, y=0.0, th_fn=None):
    """A blade or plate cut from a silhouette in the X-Z plane: sharp all round
    its rim, ground `bevel` wide up to flats `th` apart. edge: a second material
    for the ground edges. th_fn(x, z): a factor on the thickness. bevel may be
    a function of (x, z): a wide grind on the edge, a narrow one on the back."""
    outline = _clean(outline)
    inn = _inner(outline, bevel)
    bm = bmesh.new()
    rim = [bm.verts.new((x, y, z)) for x, z in outline]
    k = [th / 2 * (th_fn(p.x, p.y) if th_fn else 1.0) for p in inn]
    f = [bm.verts.new((p.x, y - k[i], p.y)) for i, p in enumerate(inn)]
    b = [bm.verts.new((p.x, y + k[i], p.y)) for i, p in enumerate(inn)]
    n = len(rim)
    side = bm.faces.layers.int.new('side')
    for i in range(n):
        j = (i + 1) % n
        for sgn, q in ((-1, [rim[i], rim[j], f[j], f[i]]), (1, [rim[j], rim[i], b[i], b[j]])):
            fc = bm.faces.new(q)
            fc.material_index = 1 if edge else 0
            fc[side] = sgn
    for sgn, q in ((-1, f), (1, list(reversed(b)))):
        bm.faces.new(q)[side] = sgn
    bm.normal_update()
    bmesh.ops.triangulate(bm, faces=[fc for fc in bm.faces if len(fc.verts) > 4])
    bm.normal_update()
    for fc in bm.faces:                      # every face looks out of its own side, whatever the outline did
        if fc.normal.y * fc[side] < 0:
            fc.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(m)
    if edge:
        me.materials.append(edge)
    return o


def gem_pair(name, r, m, c, depth, sy=0.7, n=8, sx=1.0, sz=1.0):
    """The same cabochon on both faces of a flat piece: c = (x, z), `depth` from the middle plane."""
    out = []
    for s in (-1, 1):
        o = sphere(name, r, m, (c[0], s * depth, c[1]), n)
        o.scale = (sx, sy, sz)
        out.append(o)
    return out


def skin(name, rings, m, smooth=False):
    """Quads between closed rings of 3D points (no caps: the end rings are meant to close on themselves)."""
    bm = bmesh.new()
    R = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([a[i], a[j], b[j], b[i]])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    return obj(name, bm, m, smooth)


def scallop(name, hinge, r, m, dome=0.014, ribs=7, a0=25.0, a1=155.0, nu=5):
    """A fluted scallop shell standing in the X-Z plane, fanning from `hinge`
    (x, z) through the angles a0..a1 (degrees), domed on both faces."""
    nv = ribs * 4

    def pt(u, v, s):
        a = math.radians(a0 + (a1 - a0) * v)
        fl = 0.5 + 0.5 * math.cos(v * ribs * TAU)                    # 1 on a rib, 0 in a groove
        rr = r * u * (1 - 0.07 * (1 - fl) * u)
        h = dome * math.sin(min(1.0, u * 1.12) * math.pi) ** 0.6 * (0.6 + 0.4 * fl) * math.sin(v * math.pi) ** 0.35 if 0 < u < 0.999 else 0.0
        return (hinge[0] + math.cos(a) * rr, s * h, hinge[1] + math.sin(a) * rr)
    rings = []
    for i in range(nu + 1):
        u = i / nu
        rings.append([pt(u, j / nv, -1) for j in range(nv + 1)] + [pt(u, j / nv, 1) for j in range(nv - 1, 0, -1)])
    return [skin(name, rings, m)]


def feather_plate(name, base, d, ln, wid, th, m, edge=None, bend=0.0, flip=1):
    """A blade-like feather cut flat in the X-Z plane from `base` along `d`; `bend` sweeps its tip sideways."""
    o = [(0.0, -0.32), (0.3, -1.0), (0.62, -0.92), (0.86, -0.5), (1.0, 0.0), (0.8, 0.42), (0.55, 0.6), (0.25, 0.55), (0.0, 0.3)]
    o = [(u * ln, v * wid + bend * u * u) for u, v in o]
    return cut_blade(name, at2(o, base, d, 1.0, flip), th, m, min(wid * 0.45, 0.008), edge)


def side_cut(name, outline, th, m, bevel=0.006, edge=None):
    """cut_blade() in the bow's plane: outline in (y, z), thin across X."""
    o = cut_blade(name, outline, th, m, bevel, edge)
    bpy.context.view_layer.update()
    o.matrix_world = Matrix.Rotation(math.pi / 2, 4, 'Z') @ o.matrix_world
    return o


def limb_at(pts, s):
    """A point of the limb at a fractional index, with its tangent and back normal."""
    n = len(pts)
    s = max(0.0, min(n - 1.0001, s))
    i = int(s)
    f = s - i
    p = Vector(pts[i]).lerp(Vector(pts[i + 1]), f)
    t = (Vector(pts[min(n - 1, i + 2)]) - Vector(pts[max(0, i - 1)])).normalized()
    return p, t, Vector((0, t.z, -t.y))


def bow_blade(name, pts, rad, s0, s1, prof, th, m, bevel=0.008, edge=None, steps=40, sink=0.2):
    """A blade standing along the back of a limb between the fractional
    indices s0 and s1 (s1 toward the tip): prof(u) is its height off the back
    for u in 0..1."""
    inner, outer = [], []
    for k in range(steps + 1):
        u = k / steps
        s = s0 + (s1 - s0) * u
        p, t, b = limb_at(pts, s)
        r = rad[int(round(s))]
        inner.append(p + b * r * sink)
        h = prof(u)
        o = p + b * (r * sink + h[1]) + t * (h[0] if s1 > s0 else -h[0]) if isinstance(h, tuple) else p + b * (r * sink + h)
        outer.append(o)
    return side_cut(name, [(q.y, q.z) for q in inner + outer[::-1]], th, m, bevel, edge)


# ------------------------------------------------------------------ jians 4-6
def jian_tidewatch():
    """Lv 32: Tidewatch Jian: a broad leaf of sea-steel with bright ground
    edges, barbed like a breaking wave above the guard, a teal fuller rimmed
    in silver and a rising line of pearls; the guard is two great silver wave
    crests curling round pearls about a fluted scallop shell; a teal grip in
    silver wire, a pearl in a claw setting, a silver fluke and a teal tassel."""
    reset()
    M = tide()
    sea, silver, teal, pearl = M['sea'], M['silver'], M['teal'], M['pearl']
    th = 0.012
    right = [(0.0, 0.095), (0.03, 0.095), (0.03, 0.15), (0.041, 0.154)] + cr([(0.06, 0.176), (0.045, 0.24), (0.037, 0.38), (0.041, 0.55), (0.051, 0.72), (0.047, 0.83), (0.028, 0.95), (0.0, 1.035)], 5)
    parts = [cut_blade('b', mirror_x(right), th, sea, 0.012, silver, 0.0, lambda x, z: 1.0 if z < 0.8 else 1.0 - 0.5 * (z - 0.8) / 0.235)]
    full = cr([(0.0, 0.17), (0.0085, 0.24), (0.0105, 0.42), (0.0075, 0.62), (0.0, 0.73)], 4)
    parts.append(cut_blade('fullerrim', mirror_x([(x * 1.45 + (0.0 if x == 0 else 0.001), z + (0.012 if z > 0.7 else -0.012 if z < 0.2 else 0)) for x, z in full]), th + 0.0016, silver, 0.002))
    parts.append(cut_blade('fuller', mirror_x(full), th + 0.0036, teal, 0.003))
    for k, (z, r) in enumerate(((0.775, 0.0075), (0.805, 0.006), (0.83, 0.0048))):
        parts += gem_pair('dot%d' % k, r, pearl, (0, z), th / 2 - 0.0005, 0.7, 6)
    # the guard: a scallop shell over the blade's root, a wave crest to either side
    parts += scallop('shell', (0.0, 0.058), 0.082, silver, 0.019, 7, 28, 152)
    parts += gem_pair('hinge', 0.0125, M['aqua'], (0, 0.074), 0.014, 0.8, 8)
    wave = cr([(0.012, 0.06), (0.05, 0.054), (0.09, 0.062), (0.12, 0.084), (0.134, 0.115), (0.131, 0.147), (0.115, 0.168), (0.094, 0.172), (0.079, 0.159), (0.078, 0.141), (0.089, 0.132)], 3) + \
        cr([(0.092, 0.146), (0.102, 0.151), (0.112, 0.141), (0.114, 0.121), (0.103, 0.101), (0.08, 0.091), (0.05, 0.092), (0.012, 0.106)], 3)
    foam = cr([(0.03, 0.066), (0.06, 0.062), (0.09, 0.072), (0.113, 0.092), (0.123, 0.118)], 3) + cr([(0.112, 0.102), (0.09, 0.083), (0.06, 0.076), (0.03, 0.082)], 3)
    for s in (-1, 1):
        parts.append(cut_blade('wave%d' % s, [(s * x, z) for x, z in wave], 0.02, silver, 0.006))
        parts.append(cut_blade('foam%d' % s, [(s * x, z) for x, z in foam], 0.024, teal, 0.003))
        parts.append(sphere('drop%d' % s, 0.0125, pearl, (s * 0.096, 0, 0.1345), 8))
        # a lesser crest under the great one
        low = cr([(0.03, 0.062), (0.064, 0.052), (0.092, 0.05), (0.118, 0.06), (0.128, 0.052), (0.112, 0.04), (0.085, 0.036), (0.05, 0.044), (0.03, 0.05)], 2)
        parts.append(cut_blade('low%d' % s, [(s * x, z) for x, z in low], 0.014, silver, 0.004))
    parts.append(loft('boss', [(0.05, circle(0.024, 12, 1.15, 0.9)), (0.062, circle(0.03, 12, 1.2, 0.8)), (0.074, circle(0.024, 12, 1.2, 0.6))], silver, True))
    # grip: teal, a silver wire wound up it, silver ferrules
    parts.append(cyl('grip', -0.172, 0.058, 0.0165, 0.0175, M['wrap'], 12, 1.15))
    parts.append(helix('wire', -0.165, 0.052, 0.0178, 9, 0.0026, silver, 8, 4, 1.15))
    for z in (-0.168, 0.05):
        parts.append(place(cyl('ferrule', -0.006, 0.006, 0.0195, 0.0195, silver, 12, 1.15), (0, 0, z)))
    # the pearl in a silver cup with four claws, and a fluke below it
    parts.append(loft('cup', [(-0.2, circle(0.017, 12)), (-0.186, circle(0.026, 12)), (-0.172, circle(0.019, 12))], silver, True))
    parts.append(sphere('pearl', 0.031, pearl, (0, 0, -0.218), 12))
    for k in range(4):
        a = k / 4 * TAU + TAU / 8
        ca, sa = math.cos(a), math.sin(a)
        parts.append(tube('claw', [(ca * 0.022, sa * 0.022, -0.19), (ca * 0.033, sa * 0.033, -0.212), (ca * 0.029, sa * 0.029, -0.234), (ca * 0.012, sa * 0.012, -0.25)], [0.0055, 0.005, 0.004, 0.002], silver, 5))
    fluke = [(0.0, -0.243), (0.012, -0.25)] + cr([(0.016, -0.262), (0.04, -0.262), (0.062, -0.276), (0.07, -0.298)], 3) + cr([(0.054, -0.288), (0.03, -0.286), (0.0, -0.278)], 3)
    parts.append(cut_blade('fluke', mirror_x(fluke), 0.012, silver, 0.005))
    parts += gem_pair('flukegem', 0.007, M['aqua'], (0, -0.264), 0.005, 0.7, 6)
    parts += tassel('t', (0, 0, -0.276), 0.15, teal, silver)
    export('blade_4', parts)


def jian_porphyry():
    """Lv 42: Porphyry Court Jian: a broad imperial blade with stepped
    shoulders and a flared spear point, a gold panel down the flat filled with
    purple enamel and a gold laurel branch; the guard is a lion mask on either
    face inside an open gold laurel wreath, with two amethyst-tipped quillons;
    a purple lacquer grip in gold bands and a crown pommel holding a great
    amethyst, with a purple silk tassel."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    th = 0.012
    right = [(0.0, 0.1), (0.033, 0.1), (0.033, 0.168), (0.041, 0.176), (0.041, 0.2), (0.05, 0.21), (0.047, 0.5), (0.043, 0.76), (0.058, 0.812), (0.05, 0.86), (0.0, 1.03)]
    parts = [cut_blade('b', mirror_x(right), th, steel, 0.012, None, 0.0, lambda x, z: 1.0 if z < 0.8 else 1.0 - 0.5 * (z - 0.8) / 0.23)]
    panel = [(0.0, 0.2), (0.021, 0.2), (0.021, 0.23), (0.026, 0.24), (0.022, 0.7), (0.0, 0.79)]
    parts.append(cut_blade('panel', mirror_x(panel), th + 0.0016, gold, 0.002))
    parts.append(cut_blade('enamel', mirror_x([(0.0, 0.215), (0.015, 0.215), (0.019, 0.25), (0.016, 0.69), (0.0, 0.76)]), th + 0.0034, purple, 0.003))
    for s in (-1, 1):
        br = [(0.0, s * (th / 2 + 0.0034), 0.235 + k * 0.047) for k in range(11)]
        parts += laurel('sprig%d' % s, br, gold, 0.03, 0.0085, 1, 0.0028, 0.75, 1, 1, 0.3)
    parts += gem_pair('tipgem', 0.01, gem, (0, 0.822), th / 2, 0.6, 6, 1.0, 1.5)
    # the wreath: two branches from under the lion, round and up to nearly meet over the blade
    for s in (-1, 1):
        br = []
        for k in range(13):
            a = math.radians(-78 + k / 12 * 160)
            br.append((s * 0.102 * math.cos(a), 0, 0.162 + 0.102 * math.sin(a)))
        parts += laurel('wreath%d' % s, br, gold, 0.05, 0.015, 1, 0.006, 0.7, 1, s, 0.42)
        # a quillon through the wreath, an amethyst at its end
        parts.append(tube('quillon%d' % s, [(s * 0.02, 0, 0.088), (s * 0.07, 0, 0.09), (s * 0.118, 0, 0.1), (s * 0.15, 0, 0.122)], [0.012, 0.0105, 0.009, 0.0075], gold, 8))
        parts.append(sphere('qgem%d' % s, 0.0135, gem, (s * 0.156, 0, 0.128), 8))
        parts.append(place(cyl('qcap%d' % s, -0.004, 0.004, 0.0105, 0.0105, gold, 8), (s * 0.146, 0, 0.119), (0, s * 0.95, 0)))
    for s in (-1, 1):
        head = lion_head(gold, gem, M['dgold'], 8, 12, 1)
        xform(head, Matrix.Translation((0, s * 0.012, 0.1)) @ Matrix.Rotation(0 if s < 0 else math.pi, 4, 'Z') @ Matrix.Scale(0.031, 4))
        parts += head
    parts.append(loft('boss', [(0.052, circle(0.021, 12, 1.15, 1.0)), (0.066, circle(0.03, 12, 1.1, 0.9)), (0.12, circle(0.034, 12, 1.0, 0.5)), (0.14, circle(0.03, 12, 1.1, 0.34))], gold, True))
    # grip: a slight barrel in purple lacquer, four gold bands
    parts.append(loft('grip', [(-0.175, circle(0.0165, 12, 1.15)), (-0.06, circle(0.0195, 12, 1.15)), (0.058, circle(0.017, 12, 1.15))], purple, True))
    for z, r in ((-0.168, 0.0185), (-0.095, 0.0205), (-0.02, 0.0205), (0.05, 0.019)):
        parts.append(place(cyl('band', -0.005, 0.005, r, r, gold, 12, 1.15), (0, 0, z)))
    # crown pommel: a gold circlet with eight points round a great amethyst
    parts.append(loft('collar', [(-0.2, circle(0.02, 12)), (-0.188, circle(0.03, 12)), (-0.175, circle(0.019, 12))], gold, True))
    parts.append(loft('amethyst', [(-0.282, circle(0.0008, 8)), (-0.262, circle(0.024, 8)), (-0.228, circle(0.034, 8)), (-0.2, circle(0.022, 8))], gem))
    for k in range(8):
        a = k / 8 * TAU
        ca, sa = math.cos(a), math.sin(a)
        ln = 0.058 if k % 2 == 0 else 0.04
        parts.append(tube('point', [(ca * 0.027, sa * 0.027, -0.192), (ca * 0.038, sa * 0.038, -0.192 - ln * 0.55), (ca * 0.041, sa * 0.041, -0.192 - ln)], [0.008, 0.0065, 0.001], gold, 5, True, 0.5))
        if k % 2 == 0:
            parts.append(sphere('bead', 0.0055, gold, (ca * 0.042, sa * 0.042, -0.192 - ln - 0.003), 5))
    parts.append(place(cyl('circlet', -0.005, 0.005, 0.0315, 0.0315, gold, 16), (0, 0, -0.196)))
    parts.append(sphere('finial', 0.008, gold, (0, 0, -0.287), 6))
    parts += tassel('t', (0, 0, -0.292), 0.15, M['silk'], gold)
    export('blade_5', parts)


def jian_seraph():
    """Lv 52: Sunfire Seraph Jian: a broad pale blade split down its lower
    half round a burning amber core, its root flaring in two flame barbs
    plated in white-gold; the guard is a sun disc in a halo ring with a fan
    of rays, between two raised wings of layered blade feathers; a white grip
    crossed in white-gold wire and a rayed sun pommel with a gold tassel."""
    reset()
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']
    th = 0.012
    outer = [(0.03, 0.1), (0.033, 0.14), (0.046, 0.172), (0.062, 0.222), (0.049, 0.205), (0.042, 0.218), (0.039, 0.25), (0.047, 0.288), (0.057, 0.332), (0.046, 0.318), (0.041, 0.334)] + \
        cr([(0.04, 0.4), (0.044, 0.56), (0.048, 0.7), (0.043, 0.84), (0.026, 0.97), (0.0, 1.07)], 5)
    inner = cr([(0.0, 0.66), (0.01, 0.56), (0.0125, 0.4), (0.0105, 0.25), (0.007, 0.17)], 4)[1:] + [(0.007, 0.1)]
    half = outer + inner
    thf = lambda x, z: 1.0 if z < 0.82 else 1.0 - 0.5 * (z - 0.82) / 0.25
    for s in (-1, 1):
        parts_ = cut_blade('b%d' % s, [(s * x, z) for x, z in half], th, pale, 0.011, None, 0.0, thf)
        if s < 0:
            parts = [parts_]
        else:
            parts.append(parts_)
        cheek = [(0.011, 0.1), (0.03, 0.1), (0.033, 0.14), (0.044, 0.172), (0.054, 0.208), (0.046, 0.198), (0.037, 0.215), (0.035, 0.25), (0.043, 0.29), (0.05, 0.32), (0.043, 0.312), (0.036, 0.332), (0.034, 0.42), (0.022, 0.54), (0.0165, 0.4), (0.0145, 0.25), (0.011, 0.17)]
        parts.append(cut_blade('cheek%d' % s, [(s * x, z) for x, z in cheek], th + 0.003, wgold, 0.004))
    parts.append(place(crystal('core', 0.5, 0.0105, amber, 6), (0, 0, 0.165)))
    for k, z in enumerate((0.26, 0.4, 0.54)):
        parts.append(bar_x('tie%d' % k, -0.014, 0.014, z, 0.004, wgold, 4))
    # the guard: sun disc, halo, rays and two raised wings
    gz = 0.09
    parts.append(disc_xz('sun', (0, 0, gz), 0.04, 0.03, wgold, 20))
    parts.append(ring_at('halo', (0, 0, gz), 0.062, 0.0048, wgold, 0.0, 28, 5))
    parts += gem_pair('core', 0.024, amber, (0, gz), 0.011, 0.6, 10)
    for deg, ln in ((62, 0.105), (90, 0.0), (118, 0.105), (205, 0.076), (232, 0.062), (308, 0.062), (335, 0.076)):
        if not ln:
            continue
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        parts.append(spike('ray', (ca * 0.034, 0, gz + sa * 0.034), (ca * ln, 0, gz + sa * ln), 0.012, wgold))
    for s in (-1, 1):
        arm = [(s * 0.03, 0, gz - 0.004), (s * 0.062, 0, gz - 0.002), (s * 0.096, 0, gz + 0.012), (s * 0.122, 0, gz + 0.042)]
        parts.append(tube('arm%d' % s, arm, [0.013, 0.0125, 0.011, 0.007], wgold, 8))
        for j, (bx, bz, deg, ln, wd) in enumerate(((0.11, 0.03, 54, 0.108, 0.02), (0.097, 0.018, 61, 0.108, 0.02), (0.08, 0.008, 68, 0.1, 0.019), (0.063, 0.002, 77, 0.084, 0.018), (0.047, 0.0, 85, 0.066, 0.016))):
            a = math.radians(deg)
            parts.append(feather_plate('f%d%d' % (s, j), (s * bx, gz + bz), (s * math.cos(a), math.sin(a)), ln, wd, 0.006 + 0.0022 * j, white if j % 2 == 0 else wgold, None, 0.012, -s))
        parts.append(sphere('wgem%d' % s, 0.0095, amber, (s * 0.082, 0, gz + 0.004), 8))
    # grip
    parts.append(cyl('grip', -0.178, 0.07, 0.016, 0.017, M['ivory'], 12, 1.15))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.172, 0.064, 0.0175, 5, 0.0024, wgold, 8, 4, 1.15, hand))
    for z in (-0.174, 0.06):
        parts.append(place(cyl('ferrule', -0.006, 0.006, 0.0195, 0.0195, wgold, 12, 1.15), (0, 0, z)))
    # sun pommel: an amber heart in a ring, rays all round but where the grip stands
    pz = -0.222
    parts.append(loft('neck', [(-0.196, circle(0.013, 10)), (-0.178, circle(0.019, 10))], wgold, True))
    parts.append(disc_xz('pommel', (0, 0, pz), 0.033, 0.024, wgold, 20))
    parts += gem_pair('pgem', 0.022, amber, (0, pz), 0.008, 0.6, 10)
    for j in range(12):
        a = j / 12 * TAU
        if j == 3:
            continue
        ln = 0.072 if j % 2 else 0.054
        parts.append(spike('pray', (math.cos(a) * 0.029, 0, pz + math.sin(a) * 0.029), (math.cos(a) * ln, 0, pz + math.sin(a) * ln), 0.0105, wgold))
    parts += tassel('t', (0, 0, pz - 0.07), 0.13, M['citrine'], wgold)
    export('blade_6', parts)


WAVE_CREST = cr([(0.0, 0.0), (0.04, -0.006), (0.08, 0.002), (0.11, 0.024), (0.124, 0.055), (0.121, 0.087), (0.105, 0.108), (0.084, 0.112), (0.069, 0.099), (0.068, 0.081), (0.079, 0.072)], 3) + \
    cr([(0.082, 0.086), (0.092, 0.091), (0.102, 0.081), (0.104, 0.061), (0.093, 0.041), (0.07, 0.031), (0.04, 0.032), (0.0, 0.046)], 3)


def dao_grind(mid, wide=0.03, back=0.005):
    """The bevel of a single-edged blade: a wide grind on the edge side (x beyond mid(z)), a narrow chamfer on the back."""
    return lambda x, z: back + (wide - back) * sstep(-0.012, 0.012, x - mid(z))


# ------------------------------------------------------------------ daos 4-6
def cord_loop(name, top, rx, rz, rad, m, n=20, sides=5):
    """A cord loop hanging from `top` in the blade's plane."""
    x, y, z = top
    pts = [(x + math.sin(k / n * TAU) * rx, y, z - rz + math.cos(k / n * TAU) * rz) for k in range(n + 1)]
    return tube(name, pts, rad, m, sides, cap=False)


def dao_galley():
    """Lv 32: Galley Cutter Dao: a broad sea-steel cutter that widens to a
    deep clipped point, bright along its wide ground edge; its back is cut
    into three breaking waves and ends in a curling wave hook that holds an
    aquamarine; a teal groove runs under the back. The guard is a scallop
    shell between two silver wave crests, one rising and one falling over
    the knuckles; a rope-wound grip, a great ring pommel with a pearl and two
    teal streamers."""
    reset()
    M = tide()
    sea, silver, teal, rope, pearl = M['sea'], M['silver'], M['teal'], M['rope'], M['pearl']
    zb, th = 0.1, 0.013
    xs = lambda z: -0.036 - 0.054 * max(0.0, (z - 0.1) / 0.7) ** 1.25
    edge = cr([(0.036, 0.1), (0.04, 0.3), (0.047, 0.5), (0.05, 0.68), (0.038, 0.82), (0.006, 0.925), (-0.044, 0.985)], 5)
    clip = cr([(-0.044, 0.985), (-0.054, 0.94), (-0.07, 0.895), (-0.088, 0.866)], 3)[1:]
    K = 1.35
    curl = [(-0.088 + u * K, 0.866 + v * K) for u, v in ((-0.014, -0.002), (-0.025, 0.008), (-0.025, 0.021), (-0.017, 0.026), (-0.009, 0.019), (-0.016, 0.038), (-0.03, 0.038),
                                                       (-0.042, 0.024), (-0.044, 0.004), (-0.034, -0.016), (-0.016, -0.032), (-0.002, -0.062))]
    back = []
    z = 0.866 - 0.062 * K
    back.append((xs(0.76), 0.76))
    for zc in (0.64, 0.49, 0.34):
        back += [(xs(zc + 0.03), zc + 0.03), (xs(zc + 0.034) - 0.022, zc + 0.046), (xs(zc) - 0.015, zc + 0.004), (xs(zc - 0.04) - 0.006, zc - 0.04), (xs(zc - 0.075), zc - 0.075)]
    back += [(xs(0.17), 0.17), (-0.036, 0.1)]
    out = edge + clip + curl + back
    mid = lambda z: -0.008 - 0.04 * max(0.0, (z - 0.1) / 0.88) ** 2
    thf = lambda x, z: 1.0 if z < 0.8 else 1.0 - 0.5 * (z - 0.8) / 0.19
    parts = [cut_blade('b', out, th, sea, dao_grind(mid, 0.032, 0.005), silver, 0.0, thf)]
    parts += inlay('groove', 0.16, 0.74, lambda u: 0.007 * (1 - 0.3 * u), teal, th, lambda u: xs(0.16 + 0.58 * u) + 0.02, 16)
    parts += inlay('groove2', 0.18, 0.66, lambda u: 0.003, silver, th, lambda u: xs(0.18 + 0.48 * u) + 0.031, 14)
    parts += gem_pair('hookgem', 0.0095, M['aqua'], (-0.088 - 0.022 * K, 0.866 + 0.004 * K), th / 2 - 0.002, 0.7, 8)
    for k, zc in enumerate((0.64, 0.49, 0.34)):
        parts += gem_pair('wpearl%d' % k, 0.0065, pearl, (xs(zc) - 0.004, zc + 0.012), th / 2 - 0.001, 0.7, 6)
    parts.append(cut_blade('sleeve', [(-0.04, 0.096), (0.04, 0.096), (0.042, 0.13), (0.02, 0.15), (-0.012, 0.136), (-0.04, 0.165)], th + 0.005, silver, 0.005))
    # the guard: a shell between a rising and a falling wave
    parts += scallop('shell', (0.0, 0.07), 0.07, silver, 0.02, 7, 25, 155)
    parts += gem_pair('hinge', 0.012, M['aqua'], (0, 0.084), 0.016, 0.8, 8)
    parts.append(cut_blade('crestup', [(-0.014 - u * 0.86, 0.074 + v * 0.86) for u, v in WAVE_CREST], 0.02, silver, 0.006))
    parts.append(cut_blade('crestdown', [(0.014 + u * 0.8, 0.096 - v * 0.8) for u, v in WAVE_CREST], 0.02, silver, 0.006))
    parts.append(sphere('drop1', 0.011, pearl, (-0.014 - 0.084 * 0.86, 0, 0.074 + 0.087 * 0.86), 8))
    parts.append(sphere('drop2', 0.0105, pearl, (0.014 + 0.084 * 0.8, 0, 0.096 - 0.087 * 0.8), 8))
    parts.append(loft('hub', [(0.066, circle(0.024, 12, 1.12, 1.0)), (0.08, circle(0.032, 12, 1.15, 0.85)), (0.1, circle(0.028, 12, 1.2, 0.55))], silver, True))
    # the grip, wound with rope
    parts.append(cyl('grip', -0.19, 0.07, 0.0155, 0.0165, M['wood'], 10, 1.12))
    parts.append(helix('rope', -0.18, 0.064, 0.019, 17, 0.0072, rope, 8, 4, 1.12))
    parts.append(loft('cap', [(-0.222, circle(0.012, 12)), (-0.212, circle(0.025, 12)), (-0.196, circle(0.027, 12)), (-0.182, circle(0.021, 12))], silver, True))
    parts.append(place(cyl('capband', -0.004, 0.004, 0.0285, 0.0285, teal, 12), (0, 0, -0.203)))
    # ring pommel, a pearl hung in it, two streamers
    parts.append(ring_at('ring', (0, 0, -0.258), 0.036, 0.0075, silver, 0.0, 20, 6))
    parts.append(sphere('ringpearl', 0.014, pearl, (0, 0, -0.262), 8))
    parts.append(cyl('ringpin', -0.249, -0.222, 0.003, 0.003, silver, 5))
    parts.append(cloth_strip('stream1', (0.006, 0.004, -0.292), 0.17, teal, 0.03, 0.021))
    parts.append(cloth_strip('stream2', (-0.008, -0.004, -0.292), 0.13, M['wrap'], -0.026, 0.018))
    export('saber_4', parts)


def dao_purple_lion():
    """Lv 42: Purple Lion Dao: a heavy court blade that flares to a broad
    point, its back cut in two steps and plated in gold set with amethysts, a
    purple groove and a gold laurel branch on the flat; the guard is a gold
    lion's head in profile whose open jaws hold the root of the blade, its
    mane spread over the hand; a purple grip under gold wire, a gold ring
    pommel and a purple silk tassel."""
    reset()
    M = porph()
    steel, gold, purple, gem, dgold = M['steel'], M['gold'], M['purple'], M['gem'], M['dgold']
    th = 0.013
    edge = [(0.026, 0.1), (0.026, 0.21), (0.044, 0.232)] + cr([(0.044, 0.232), (0.046, 0.4), (0.056, 0.58), (0.074, 0.74), (0.085, 0.85), (0.072, 0.94), (0.032, 1.0), (-0.036, 1.032)], 5)[1:]
    bk = [(-0.046, 0.792), (-0.04, 0.6), (-0.035, 0.4), (-0.036, 0.232)]
    back = [(-0.052, 0.992), (-0.066, 0.952), (-0.096, 0.95), (-0.072, 0.915), (-0.074, 0.862), (-0.058, 0.852), (-0.06, 0.802)] + cr(bk, 4) + [(-0.026, 0.215), (-0.026, 0.1)]

    def xs(z):
        for (x1, z1), (x0, z0) in zip(bk, bk[1:]):
            if z0 <= z <= z1:
                return x0 + (x1 - x0) * (z - z0) / (z1 - z0)
        return bk[0][0] if z > bk[0][1] else bk[-1][0]
    mid = lambda z: 0.004 + 0.004 * max(0.0, (z - 0.1) / 0.9) ** 2
    thf = lambda x, z: 1.0 if z < 0.86 else 1.0 - 0.45 * (z - 0.86) / 0.17
    parts = [cut_blade('b', edge + back, th, steel, dao_grind(mid, 0.036, 0.005), None, 0.0, thf)]
    spine = [(xs(z) + 0.003, z) for z in (0.25, 0.4, 0.55, 0.7, 0.782)] + [(xs(z) + 0.021, z) for z in (0.8, 0.7, 0.55, 0.4, 0.27)]
    parts.append(cut_blade('spine', spine, th + 0.004, gold, 0.003))
    for k, z in enumerate((0.31, 0.43, 0.55, 0.67)):
        parts += gem_pair('stud%d' % k, 0.007, gem, (xs(z) + 0.012, z), th / 2 + 0.0015, 0.6, 6)
    parts += inlay('groove', 0.27, 0.8, lambda u: 0.009 * (1 - 0.3 * u), purple, th, lambda u: xs(0.27 + 0.53 * u) + 0.034, 14)
    # gold on the stepped back and a wreathed amethyst on the broad of the blade
    parts.append(cut_blade('backplate', [(-0.058, 0.81), (-0.056, 0.85), (-0.071, 0.862), (-0.069, 0.912), (-0.09, 0.947), (-0.064, 0.948), (-0.05, 0.985), (-0.04, 0.96), (-0.046, 0.9), (-0.04, 0.84)], th + 0.004, gold, 0.004))
    parts += gem_pair('bladegem', 0.016, gem, (0.004, 0.86), th / 2, 0.5, 8)
    for sy in (-1, 1):
        parts += rope_ring('gemrim%d' % sy, 0.019, sy * (th / 2 + 0.002), 0.0024, 0.0022, gold, 10, 3, 4, 0.004, 0.86)
        for sg in (-1, 1):
            br = [(0.004 + sg * 0.036 * math.sin(math.radians(a)), sy * (th / 2 + 0.0008), 0.86 - 0.036 * math.cos(math.radians(a))) for a in range(20, 171, 25)]
            parts += laurel('wreath%d%d' % (sy, sg), br, gold, 0.024, 0.008, 1, 0.0025, 0.7, 1, -sg, 0.3)
    # the lion: skull, two jaws round the blade's root, fangs, eyes, ears and mane
    sk = sphere('skull', 0.04, gold, (-0.002, 0, 0.09), 10)
    sk.scale = (1.22, 0.8, 0.95)
    parts.append(sk)
    parts.append(tube('upper', [(-0.026, 0, 0.098), (-0.047, 0, 0.134), (-0.051, 0, 0.172), (-0.04, 0, 0.206)], [0.024, 0.021, 0.018, 0.012], gold, 8, True, 1.0))
    parts.append(tube('lower', [(0.026, 0, 0.098), (0.045, 0, 0.128), (0.05, 0, 0.158), (0.042, 0, 0.186)], [0.02, 0.017, 0.014, 0.009], gold, 8, True, 1.0))
    nose = sphere('nose', 0.012, dgold, (-0.043, 0, 0.212), 6)
    nose.scale = (1.0, 1.4, 0.8)
    parts.append(nose)
    for sy in (-1, 1):
        parts.append(tube('fangu', [(-0.038, sy * 0.013, 0.2), (-0.018, sy * 0.0115, 0.186)], [0.0065, 0.0008], M['steel'], 5))
        parts.append(tube('fangl', [(0.038, sy * 0.012, 0.178), (0.018, sy * 0.011, 0.192)], [0.006, 0.0008], M['steel'], 5))
        parts.append(tube('toothu', [(-0.046, sy * 0.012, 0.165), (-0.03, sy * 0.011, 0.158)], [0.0045, 0.0008], M['steel'], 4))
        parts.append(sphere('eye', 0.0085, gem, (-0.03, sy * 0.022, 0.126), 6))
        parts.append(tube('brow', [(-0.05, sy * 0.016, 0.112), (-0.036, sy * 0.027, 0.137), (-0.016, sy * 0.022, 0.146)], [0.006, 0.0085, 0.004], gold, 5))
        ear = sphere('ear', 0.013, gold, (-0.047, sy * 0.022, 0.078), 6)
        ear.scale = (1.0, 0.55, 1.2)
        parts.append(ear)
        for k, (deg, ln) in enumerate(((150, 0.062), (178, 0.07), (205, 0.068), (232, 0.058), (308, 0.056), (335, 0.066), (2, 0.068), (28, 0.058))):
            a = math.radians(deg)
            ca, sa = math.cos(a), math.sin(a)
            c = Vector((-0.002, sy * 0.01, 0.086))
            a2 = a + (0.3 if ca < 0 else -0.3)
            parts.append(tube('lock', [c + Vector((ca * 0.03, 0, sa * 0.025)), c + Vector((ca * ln * 0.75, sy * 0.008, sa * ln * 0.62)), c + Vector((math.cos(a2) * ln * 1.25, sy * 0.012, math.sin(a2) * ln * 0.95))],
                              [0.013, 0.014, 0.0015], gold, 5, True, 0.6))
    # grip
    parts.append(loft('grip', [(-0.19, circle(0.017, 12, 1.12)), (-0.06, circle(0.0195, 12, 1.12)), (0.064, circle(0.0175, 12, 1.12))], purple, True))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.184, 0.06, 0.0196, 6, 0.0024, gold, 8, 4, 1.12, hand))
    for z in (-0.186, 0.058):
        parts.append(place(cyl('ferrule', -0.006, 0.006, 0.021, 0.021, gold, 12, 1.12), (0, 0, z)))
    # ring pommel with an amethyst, the tassel from it
    parts.append(loft('cap', [(-0.222, circle(0.013, 12)), (-0.21, circle(0.027, 12)), (-0.196, circle(0.028, 12)), (-0.184, circle(0.021, 12))], gold, True))
    parts.append(ring_at('ring', (0, 0, -0.256), 0.034, 0.0075, gold, 0.0, 20, 6))
    parts += gem_pair('ringgem', 0.017, gem, (0, -0.256), 0.004, 0.6, 8)
    for a in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        parts.append(tube('spoke', [(math.cos(a) * 0.015, 0, -0.256 + math.sin(a) * 0.015), (math.cos(a) * 0.03, 0, -0.256 + math.sin(a) * 0.03)], 0.003, gold, 4))
    parts += tassel('t', (0, 0, -0.296), 0.16, M['silk'], gold)
    export('saber_5', parts)


def dao_crescent():
    """Lv 52: Sunfire Wing Dao: a blade made like a wing: one long pale
    primary with a glowing amber quill, and four white and white-gold
    feathers laid over its back, each ending in its own point so the back
    rises in steps to the swept tip; a flame collar at the root, a sun-disc
    guard with a ring of rays, a white grip in white-gold bands and an amber
    pommel in flame prongs with two hanging feathers."""
    reset()
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']
    zb, th = 0.1, 0.012
    edge = cr([(0.034, 0.1), (0.05, 0.3), (0.062, 0.5), (0.06, 0.68), (0.04, 0.84), (-0.008, 0.955), (-0.085, 1.01)], 5)
    back = cr([(-0.085, 1.01), (-0.06, 0.93), (-0.042, 0.8), (-0.034, 0.6), (-0.03, 0.3), (-0.03, 0.1)], 4)[1:]
    mid = lambda z: 0.012 - 0.02 * max(0.0, (z - 0.1) / 0.9) ** 2
    thf = lambda x, z: 1.0 if z < 0.82 else 1.0 - 0.5 * (z - 0.82) / 0.19
    parts = [cut_blade('b', edge + back, th, pale, dao_grind(mid, 0.03, 0.005), None, 0.0, thf)]
    quill = cr([(0.006, 0.17), (0.014, 0.35), (0.018, 0.55), (0.008, 0.75), (-0.03, 0.92)], 4)
    parts.append(cut_blade('quill', [(x + 0.004 * (1 - i / len(quill)), z) for i, (x, z) in enumerate(quill)] + [(x - 0.004 * (1 - i / len(quill)), z) for i, (x, z) in reversed(list(enumerate(quill)))][1:],
                           th + 0.003, amber, 0.0015))
    # the feathers over the back, the lowest lying on top, each splayed further so its point stands clear
    for j, (bx, bz, deg, ln, wd) in enumerate(((-0.002, 0.13, 20, 0.3, 0.03), (-0.004, 0.3, 21, 0.31, 0.031), (-0.01, 0.47, 23, 0.3, 0.03), (-0.02, 0.63, 26, 0.27, 0.027))):
        d = Vector((-math.sin(math.radians(deg)), math.cos(math.radians(deg))))
        parts.append(feather_plate('f%d' % j, (bx, bz), d, ln, wd, th + 0.0105 - 0.0026 * j, wgold if j % 2 == 0 else white, None, -0.03, 1))
        parts.append(cut_blade('fq%d' % j, at2([(0.04, -0.003), (ln * 0.5, -0.0035 - 0.0075), (ln * 0.9, -0.024), (ln * 0.5, 0.0035 - 0.0075), (0.04, 0.003)], (bx, bz), d), th + 0.0125 - 0.0026 * j, amber if j % 2 else white, 0.0012))
    # flame collar on the root
    parts.append(cut_blade('collar', [(-0.034, 0.096), (0.038, 0.096), (0.044, 0.14), (0.034, 0.19), (0.024, 0.15), (0.014, 0.22), (0.002, 0.16), (-0.008, 0.2), (-0.018, 0.15), (-0.03, 0.175)], th + 0.014, wgold, 0.005))
    parts += gem_pair('collargem', 0.011, amber, (0.004, 0.128), th / 2 + 0.007, 0.6, 8, 1.0, 1.3)
    for j, (bx, bz, deg, ln, wd, flip) in enumerate(((-0.03, 0.094, 160, 0.085, 0.017, -1), (-0.03, 0.1, 138, 0.075, 0.016, -1), (0.03, 0.094, -18, 0.085, 0.017, 1), (0.032, 0.088, -44, 0.07, 0.016, 1))):
        a = math.radians(deg)
        parts.append(feather_plate('g%d' % j, (bx, bz), (math.cos(a), math.sin(a)), ln, wd, 0.008 + 0.003 * (j % 2), white if j % 2 else wgold, None, 0.01, flip))
    # the sun-disc guard, square to the blade, with a ring of rays
    gz = 0.082
    parts.append(loft('disc', [(gz - 0.009, circle(0.036, 24)), (gz - 0.004, circle(0.046, 24)), (gz + 0.004, circle(0.046, 24)), (gz + 0.009, circle(0.036, 24))], wgold, True))
    for j in range(14):
        a = j / 14 * TAU
        ln = 0.08 if j % 2 == 0 else 0.064
        parts.append(tube('ray', [(math.cos(a) * 0.042, math.sin(a) * 0.042, gz), (math.cos(a) * ln, math.sin(a) * ln, gz)], [0.0105, 0.0008], wgold, 4, False, 0.5))
    parts.append(place(cyl('amberring', -0.003, 0.003, 0.032, 0.032, amber, 20), (0, 0, gz + 0.0095)))
    parts.append(loft('seat', [(gz + 0.006, circle(0.027, 12, 1.0, 0.6)), (zb + 0.002, circle(0.024, 12, 1.0, 0.4))], wgold, True))
    # grip
    parts.append(cyl('grip', -0.2, gz - 0.006, 0.0165, 0.0175, M['ivory'], 12, 1.12))
    for z in (-0.194, -0.13, -0.066, -0.002, 0.062):
        parts.append(place(cyl('band', -0.0045, 0.0045, 0.0195, 0.0195, wgold, 12, 1.12), (0, 0, z)))
    # amber in flame prongs, two feathers hanging from it
    pz = -0.238
    parts.append(loft('pcollar', [(-0.214, circle(0.016, 12)), (-0.204, circle(0.024, 12)), (-0.194, circle(0.02, 12))], wgold, True))
    parts.append(sphere('amber', 0.028, amber, (0, 0, pz), 12))
    for j in range(5):
        a = j / 5 * TAU
        ca, sa = math.cos(a), math.sin(a)
        parts.append(tube('prong', [(ca * 0.018, sa * 0.018, -0.208), (ca * 0.033, sa * 0.033, pz + 0.006), (ca * 0.029, sa * 0.029, pz - 0.022),
                                    (math.cos(a + 0.5) * 0.012, math.sin(a + 0.5) * 0.012, pz - 0.05)], [0.006, 0.0065, 0.005, 0.0008], wgold, 5, True, 0.6))
    parts.append(tube('cord', [(0, 0, pz - 0.03), (0.004, 0, pz - 0.06), (0.002, 0, pz - 0.085)], 0.0025, wgold, 5))
    parts.append(sphere('cordbead', 0.008, amber, (0.002, 0, pz - 0.088), 6))
    parts.append(feather_plate('hang1', (0.002, pz - 0.09), (0.28, -1), 0.1, 0.017, 0.006, white, None, 0.01, 1))
    parts.append(feather_plate('hang2', (0.002, pz - 0.09), (-0.34, -1), 0.08, 0.015, 0.0085, wgold, None, -0.008, 1))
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
    """Lv 32: Harbour Trident-Glaive: a broad sea-steel leaf blade with bright
    ground edges between two side tines that sweep out and curl over like
    breaking waves, a teal fuller and pearls on the blade; a silver socket
    under a scallop shell, a teal collar hung with loose rings and a teal
    tassel, a tarred shaft bound with rope and a small silver trident at the butt."""
    reset()
    M = tide()
    sea, silver, teal, rope, pearl = M['sea'], M['silver'], M['teal'], M['rope'], M['pearl']
    top = 1.06
    parts = [shaft('shaft', -0.84, top, 0.0165, M['wood'], 12, 0.9)]
    for z in (-0.6, -0.3, 0.3, 0.62, 0.9):
        parts.append(band('band', z, 0.0175, silver, 0.016, 12))
    parts.append(helix('whip', -0.1, 0.1, 0.0185, 13, 0.0048, rope, 8, 4))
    parts.append(helix('whip2', 0.42, 0.56, 0.0178, 9, 0.0048, rope, 8, 4))
    parts.append(loft('socket', [(top - 0.012, circle(0.021, 12)), (top + 0.05, circle(0.023, 12)), (top + 0.12, circle(0.016, 12, 1.5, 0.7))], silver, True))
    # the head: one plate, a leaf between two wave tines
    th = 0.015
    right = [(0.0, 1.12), (0.02, 1.12), (0.022, 1.158)] + \
        cr([(0.022, 1.158), (0.055, 1.166), (0.09, 1.19), (0.112, 1.24), (0.12, 1.31), (0.124, 1.37), (0.136, 1.412), (0.156, 1.424)], 3)[1:] + \
        cr([(0.156, 1.424), (0.134, 1.44), (0.108, 1.42), (0.096, 1.37), (0.09, 1.3), (0.078, 1.245), (0.058, 1.222), (0.04, 1.236)], 3)[1:] + \
        cr([(0.04, 1.236), (0.049, 1.32), (0.058, 1.43), (0.052, 1.55), (0.031, 1.65), (0.0, 1.725)], 4)[1:]
    parts.append(cut_blade('head', mirror_x(right), th, sea, 0.013, silver, 0.0, lambda x, z: 1.0 if z < 1.5 else 1.0 - 0.5 * (z - 1.5) / 0.225))
    parts.append(cut_blade('fullerrim', mirror_x(cr([(0.0, 1.21), (0.016, 1.28), (0.018, 1.42), (0.0, 1.6)], 4)), th + 0.0016, silver, 0.002))
    parts.append(cut_blade('fuller', mirror_x(cr([(0.0, 1.235), (0.0105, 1.29), (0.012, 1.42), (0.0, 1.565)], 4)), th + 0.0034, teal, 0.003))
    for k, (z, r) in enumerate(((1.61, 0.0075), (1.635, 0.006), (1.656, 0.0048))):
        parts += gem_pair('dot%d' % k, r, pearl, (0, z), th / 2 - 0.0005, 0.7, 6)
    for s in (-1, 1):
        parts += gem_pair('tpearl%d' % s, 0.0085, pearl, (s * 0.132, 1.424), th / 2 - 0.002, 0.8, 6)
        parts.append(cut_blade('tinein%d' % s, [(s * x, z) for x, z in cr([(0.05, 1.185), (0.086, 1.21), (0.102, 1.26), (0.106, 1.33)], 3) + cr([(0.1, 1.27), (0.082, 1.225), (0.05, 1.2)], 3)], th + 0.003, teal, 0.002))
    # the shell under the head, the collar with its loose rings and the tassel
    parts += scallop('shell', (0.0, top + 0.085), 0.085, silver, 0.024, 7, 205, 335)
    parts += gem_pair('hinge', 0.014, M['aqua'], (0, top + 0.1), 0.019, 0.8, 8)
    for z in (top - 0.022, top - 0.062):
        parts.append(band('rim', z, 0.0235, silver, 0.008, 14))
    parts.append(band('collar', top - 0.042, 0.021, teal, 0.034, 14))
    for k, (tilt, rr) in enumerate(((0.35, 0.034), (-0.3, 0.038), (0.15, 0.031))):
        pts = [(math.cos(q) * rr + 0.006 * (k - 1), math.sin(q) * rr, top - 0.09 - k * 0.012 + math.cos(q) * rr * tilt) for q in (j / 16 * TAU for j in range(17))]
        parts.append(tube('ring%d' % k, pts, 0.0032, silver, 5, True, 1.0, False))
    parts += tassel('t', (0.022, 0, top - 0.064), 0.18, teal, silver)
    parts.append(sphere('tpearl', 0.008, pearl, (0.03, 0, top - 0.105), 6))
    # the butt: a silver shoe and a small trident
    parts.append(loft('shoe', [(-0.9, circle(0.012, 12)), (-0.885, circle(0.021, 12)), (-0.84, circle(0.0185, 12))], silver, True))
    fork = [(0.0, 0.0), (0.011, 0.0), (0.014, -0.014), (0.03, -0.022), (0.038, -0.05), (0.025, -0.034), (0.011, -0.03), (0.0, -0.07)]
    parts.append(cut_blade('fork', mirror_x([(x, -0.893 + z) for x, z in fork]), 0.014, silver, 0.004))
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
    """Lv 42: Imperial Lion Glaive: a great single-edged glaive blade of court
    steel, flaring to a swept point, with a hooked spur on its back, a gold
    spine and a purple enamel panel bearing a gold laurel branch; it rises
    from a gold socket with a lion mask on either face; a purple swallow-tailed
    banner trimmed in gold hangs from the spur, a collar of purple silk under
    the lions, a purple lacquer shaft in gold bands and a gold orb and spike
    at the butt."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    top = 1.06
    parts = [shaft('shaft', -0.84, top, 0.0165, purple, 12, 0.92)]
    for z in (-0.62, -0.36, -0.12, 0.12, 0.4, 0.68, 0.92):
        parts.append(band('band', z, 0.0176, gold, 0.02 if z in (-0.12, 0.12) else 0.012, 12))
    parts.append(loft('socket', [(top - 0.02, circle(0.019, 12)), (top + 0.05, circle(0.024, 12)), (top + 0.12, circle(0.024, 12, 1.3, 0.8)), (top + 0.17, circle(0.018, 12, 1.6, 0.5))], gold, True))
    # the glaive blade
    th = 0.015
    edge = [(0.016, 1.15), (0.018, 1.21)] + cr([(0.034, 1.222), (0.062, 1.29), (0.088, 1.4), (0.1, 1.51), (0.09, 1.61), (0.05, 1.69), (-0.03, 1.735)], 5)
    back = [(-0.044, 1.675), (-0.05, 1.615), (-0.108, 1.612), (-0.068, 1.57), (-0.05, 1.52), (-0.042, 1.4), (-0.036, 1.31), (-0.058, 1.285), (-0.032, 1.255), (-0.018, 1.21), (-0.016, 1.15)]
    mid = lambda z: 0.012 + 0.03 * sstep(1.2, 1.5, z) - 0.03 * sstep(1.55, 1.73, z)
    thf = lambda x, z: 1.0 if z < 1.56 else 1.0 - 0.45 * (z - 1.56) / 0.175
    parts.append(cut_blade('head', edge + back, th, steel, dao_grind(mid, 0.036, 0.006), None, 0.0, thf))
    parts.append(cut_blade('spine', [(-0.034, 1.3), (-0.04, 1.4), (-0.048, 1.52), (-0.064, 1.568), (-0.1, 1.608), (-0.048, 1.606), (-0.042, 1.66), (-0.03, 1.6), (-0.03, 1.52), (-0.022, 1.4), (-0.018, 1.3)], th + 0.004, gold, 0.004))
    for k, z in enumerate((1.34, 1.42, 1.5)):
        parts += gem_pair('stud%d' % k, 0.0075, gem, (-0.031 - 0.05 * (z - 1.34) / 0.16 * 0.16, z), th / 2 + 0.0015, 0.6, 6)
    parts.append(cut_blade('panelrim', cr([(0.0, 1.27), (0.03, 1.32), (0.052, 1.42), (0.058, 1.52), (0.04, 1.6), (0.0, 1.64)], 3) + cr([(-0.012, 1.56), (-0.008, 1.4), (-0.004, 1.3)], 3), th + 0.0016, gold, 0.002))
    parts.append(cut_blade('panel', cr([(0.003, 1.29), (0.027, 1.335), (0.045, 1.425), (0.05, 1.515), (0.034, 1.585), (0.006, 1.615)], 3) + cr([(-0.004, 1.55), (0.0, 1.4)], 3), th + 0.0034, purple, 0.003))
    for s in (-1, 1):
        br = [(0.008 + 0.022 * math.sin((k / 9) * 2.2), s * (th / 2 + 0.0034), 1.31 + k * 0.03) for k in range(10)]
        parts += laurel('sprig%d' % s, br, gold, 0.03, 0.009, 1, 0.003, 0.75, 1, 1, 0.3)
    # the lions on the socket
    for s in (-1, 1):
        head = lion_head(gold, gem, M['dgold'], 8, 12, 1)
        xform(head, Matrix.Translation((0, s * 0.016, top + 0.075)) @ Matrix.Rotation(0 if s < 0 else math.pi, 4, 'Z') @ Matrix.Scale(0.036, 4))
        parts += head
    # the banner on the spur
    parts.append(ring_at('bring', (-0.112, 0, 1.6), 0.012, 0.003, gold, 0.0, 10, 5))
    parts += pennon('banner', -0.168, -0.09, 1.586, 0.27, M['silk'], gold, 0.06)
    parts.append(sphere('bgem', 0.009, gem, (-0.129, 0, 1.586 - 0.27 * 0.32), 6))
    parts[-1].scale = (1, 0.8, 1)
    # silk collar under the lions, and the butt
    parts += horsehair('silk', top - 0.03, 0.0165, 0.16, M['silk'], 14, gold, 1.1)
    parts.append(loft('butt', [(-0.905, circle(0.014, 12)), (-0.88, circle(0.028, 12)), (-0.855, circle(0.026, 12)), (-0.84, circle(0.018, 12))], gold, True))
    parts.append(band('buttband', -0.868, 0.0295, purple, 0.008, 12))
    parts.append(cyl('buttspike', -0.975, -0.9, 0.001, 0.012, gold, 8))
    export('spear_5', parts)


def spear_seraph():
    """Lv 52: Seraph Sun Halberd: a long pale spike with a glowing amber
    heart above a white-gold sun disc; to one side a great crescent axe blade
    overlaid with a burst of white-gold rays, to the other a wing of three
    layered blade feathers; a sun collar with a ring of rays under the head,
    a white shaft in white-gold bands and an amber finial among feathers."""
    reset()
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']
    top = 1.06
    parts = [shaft('shaft', -0.84, top, 0.0165, M['ivory'], 12, 0.92)]
    for z in (-0.66, -0.4, -0.14, 0.14, 0.4, 0.66, 0.9):
        parts.append(band('band', z, 0.0178, wgold, 0.03 if abs(z) < 0.2 else 0.016, 12))
    parts.append(loft('socket', [(top - 0.03, circle(0.019, 12)), (top + 0.04, circle(0.024, 12)), (top + 0.2, circle(0.021, 12)), (top + 0.36, circle(0.016, 12, 1.4, 0.7))], wgold, True))
    # sun collar, square to the shaft
    gz = top - 0.012
    parts.append(loft('disc', [(gz - 0.008, circle(0.034, 20)), (gz - 0.003, circle(0.044, 20)), (gz + 0.003, circle(0.044, 20)), (gz + 0.008, circle(0.034, 20))], wgold, True))
    for j in range(12):
        a = j / 12 * TAU
        ln = 0.086 if j % 2 == 0 else 0.064
        parts.append(tube('ray', [(math.cos(a) * 0.04, math.sin(a) * 0.04, gz), (math.cos(a) * ln, math.sin(a) * ln, gz)], [0.011, 0.0008], wgold, 4, False, 0.5))
    th = 0.015
    cz = top + 0.27
    # the spike
    spike_r = [(0.0, cz + 0.04), (0.018, cz + 0.05), (0.046, cz + 0.125), (0.027, cz + 0.108), (0.023, cz + 0.135)] + cr([(0.023, cz + 0.135), (0.035, cz + 0.2), (0.03, cz + 0.3), (0.0, cz + 0.41)], 4)[1:]
    parts.append(cut_blade('spike', mirror_x(spike_r), th, pale, 0.012, None, 0.0, lambda x, z: 1.0 if z < cz + 0.25 else 1.0 - 0.5 * (z - cz - 0.25) / 0.16))
    parts.append(cut_blade('glowrim', mirror_x(cr([(0.0, cz + 0.1), (0.014, cz + 0.18), (0.0, cz + 0.35)], 4)), th + 0.0016, wgold, 0.002))
    parts.append(cut_blade('glow', mirror_x(cr([(0.0, cz + 0.12), (0.0085, cz + 0.185), (0.0, cz + 0.32)], 4)), th + 0.0034, amber, 0.002))
    # the crescent axe: two horns and a long curved edge
    axe = [(0.012, cz - 0.034), (0.05, cz - 0.04)] + cr([(0.05, cz - 0.04), (0.076, cz - 0.075), (0.086, cz - 0.125), (0.068, cz - 0.178)], 3)[1:] + \
        cr([(0.068, cz - 0.178), (0.118, cz - 0.142), (0.158, cz - 0.08), (0.174, cz), (0.158, cz + 0.08), (0.118, cz + 0.142), (0.068, cz + 0.178)], 4)[1:] + \
        cr([(0.068, cz + 0.178), (0.086, cz + 0.125), (0.076, cz + 0.075), (0.05, cz + 0.04)], 3)[1:] + [(0.012, cz + 0.034)]
    parts.append(cut_blade('axe', axe, th, pale, lambda x, z: 0.006 + 0.026 * sstep(0.1, 0.15, x), None))
    burst = [(0.02, cz - 0.03)]
    for j, a in enumerate((-56, -28, 0, 28, 56)):
        r1 = 0.118 if j % 2 == 0 else 0.1
        burst.append((0.03 + math.cos(math.radians(a - 14)) * 0.052, cz + math.sin(math.radians(a - 14)) * 0.052))
        burst.append((0.03 + math.cos(math.radians(a)) * r1, cz + math.sin(math.radians(a)) * r1 * 1.1))
    burst += [(0.03 + math.cos(math.radians(70)) * 0.052, cz + math.sin(math.radians(70)) * 0.052), (0.02, cz + 0.03)]
    parts.append(cut_blade('burst', burst, th + 0.004, wgold, 0.004))
    for k, dz in enumerate((-0.118, 0.118)):
        parts += gem_pair('horngem%d' % k, 0.0085, amber, (0.084, cz + dz), th / 2 - 0.001, 0.7, 6)
    # a halo about the sun, behind everything
    parts.append(ring_at('halo', (0, 0, cz), 0.082, 0.0055, wgold, 0.0, 30, 5))
    # the wing behind
    for j, (deg, ln, wd, bz) in enumerate(((178, 0.135, 0.024, 0.0), (150, 0.125, 0.022, 0.018), (208, 0.115, 0.022, -0.016))):
        a = math.radians(deg)
        parts.append(feather_plate('w%d' % j, (-0.014, cz + bz), (math.cos(a), math.sin(a)), ln, wd, 0.013 - 0.0025 * j, white if j else wgold, None, 0.012 if deg < 180 else -0.012, 1))
    # the sun at the meeting of the three
    parts.append(disc_xz('sun', (0, 0, cz), 0.044, 0.05, wgold, 20))
    parts += gem_pair('heart', 0.028, amber, (0, cz), 0.021, 0.6, 10)
    for sy in (-1, 1):
        parts += rope_ring('sunrim%d' % sy, 0.034, sy * 0.024, 0.003, 0.0028, wgold, 14, 3, 4, 0.0, cz)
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
    """Lv 32: Sea-Horn Bow: a deeply recurved bow of dark horn, broad in the
    limb, its back carrying a silver blade cut into breaking waves and a
    great curling crest beside the grip; the ears are sheathed in silver and
    end in big wave curls that each hold a pearl; fluted scallop shells stand
    above and below a teal grip bound in rope."""
    reset()
    M = tide()
    silver, teal, pearl, rope = M['silver'], M['teal'], M['pearl'], M['rope']
    horn = mat('SeaHorn', (0.06, 0.07, 0.085), 0.45)
    sinew = mat('Sinew', (0.82, 0.74, 0.56), 0.6)
    string = mat('String', (0.88, 0.84, 0.74), 0.8)
    pts = bow_curve(0.72, 0.25, 0.16, 57)
    n = len(pts)
    mid = n // 2
    rad = [0.026 + 0.008 * math.sin(min(1.0, abs(i / (n - 1) * 2 - 1) * 2.2) * math.pi) - 0.014 * abs(i / (n - 1) * 2 - 1) for i in range(n)]
    fr = bow_frame(pts)
    parts = [tube('limb', pts, rad, horn, 10, True, 0.8)]
    parts.append(tube('back', [Vector(p) - fr[i][1] * rad[i] * 0.58 for i, p in enumerate(pts)][4:-4], [r * 0.5 for r in rad[4:-4]], sinew, 8, True, 0.3))
    for sl in (slice(0, 6), slice(n - 6, n)):
        ep = [Vector(p) for p in pts[sl]]
        e0, e1 = (0, 1) if sl.start == 0 else (-1, -2)
        ep[e0] = ep[e0] + (ep[e0] - ep[e1]).normalized() * 0.003          # the sheath closes over the end of the horn
        parts.append(tube('ear', ep, [r * 1.14 for r in rad[sl]], silver, 10, True, 0.84))
    for i in (6, 7, 8, n - 7, n - 8, n - 9):
        parts.append(limb_band('lash', pts, rad, i, sinew, 1.2, 0.86))
    for i in (12, 19, n - 13, n - 20):
        parts.append(limb_band('band', pts, rad, i, silver, 1.16, 0.86))
    # the wave blade on the back of each limb, the great crest beside the grip
    def saw(u):
        f = (u * 3) % 1.0
        k = 1 - 0.45 * u
        return (0.03 * k * f ** 4, (0.026 + 0.085 * k * f ** 1.4) * min(1.0, (1 - u) * 14) * min(1.0, u * 10 + 0.25))
    for sg in (1, -1):
        parts.append(bow_blade('wave%d' % sg, pts, rad, mid + sg * 10.5, mid + sg * 22.5, saw, 0.015, silver, 0.01, None, 60))
        parts.append(bow_blade('wavein%d' % sg, pts, rad, mid + sg * 11, mid + sg * 22, lambda u: 0.012 + 0.03 * (1 - 0.45 * u) * ((u * 3 + 0.03) % 1.0) ** 1.4, 0.019, teal, 0.002, None, 36))
        p, t, b = limb_at(pts, mid + sg * 5.5)
        t = t * sg
        K = 1.12
        parts.append(side_cut('crest%d' % sg, [((p + b * rad[mid + sg * 6] * 0.1 + t * u * K + b * v * K).y, (p + t * u * K + b * v * K).z) for u, v in WAVE_CREST], 0.016, silver, 0.006))
        parts.append(sphere('cpearl', 0.0125, pearl, tuple(p + t * 0.084 * K + b * 0.087 * K), 8))
        # shell above / below the grip, fanning up the limb and back
        sh = scallop('shell%d' % sg, (0.012, sg * 0.082), 0.092, silver, 0.014, 7, 12 if sg > 0 else -100, 100 if sg > 0 else -12)
        xform(sh, Matrix.Rotation(math.pi / 2, 4, 'Z'))
        parts += sh
    for p, d, b, sg in bow_tips(pts):
        K = 1.5
        base = p - d * 0.045
        parts.append(side_cut('curl', [((base + d * u * K + b * v * K).y, (base + d * u * K + b * v * K).z) for u, v in WAVE_CREST], 0.018, silver, 0.007))
        parts.append(side_cut('curlin', [((base + d * u * K + b * v * K).y, (base + d * u * K + b * v * K).z) for u, v in ((0.02, 0.008), (0.05, 0.004), (0.078, 0.012), (0.1, 0.03), (0.112, 0.056), (0.1, 0.04), (0.078, 0.024), (0.05, 0.02), (0.02, 0.026))],
                              0.023, teal, 0.003))
        parts.append(sphere('tpearl', 0.018, pearl, tuple(base + d * 0.084 * K + b * 0.087 * K), 8))
    # grip
    parts.append(cyl('grip', -0.078, 0.078, 0.027, 0.027, M['wrap'], 12))
    parts.append(helix('rope', -0.07, 0.07, 0.029, 8, 0.0045, rope, 8, 4))
    for z in (-0.084, 0.084):
        parts.append(place(cyl('cap', -0.009, 0.009, 0.032, 0.032, silver, 14), (0, 0, z)))
    parts.append(place(cyl('bezel', 0.0, 0.01, 0.02, 0.017, silver, 16), (0, 0.022, 0.0), (-math.pi / 2, 0, 0)))
    parts.append(sphere('pearl', 0.014, pearl, (0, 0.034, 0.0), 10, 0.8))
    parts.append(bow_string('string', pts, fr, string, 0.003))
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
    """Lv 42: Porphyry Lion Bow: thick purple-lacquered limbs wrapped in gold
    laurel, each carrying a long crescent blade of court steel with a gold
    spine and a purple panel along its back; a great carved gold riser with
    scrolled shoulders, purple enamel and amethysts; each limb tip ends in a
    roaring gold lion's head."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    string = mat('String', (0.9, 0.84, 0.7), 0.8)
    pts = bow_curve(0.74, 0.22, 0.075, 57)
    n = len(pts)
    mid = n // 2
    rad = limb_radii(n, 0.027, 0.014)
    fr = bow_frame(pts)
    parts = [tube('limb', pts, rad, purple, 10, True, 1.1)]
    for i in (4, 7, 12, 18, 23, n - 5, n - 8, n - 13, n - 19, n - 24):
        parts.append(limb_band('band', pts, rad, i, gold, 1.2, 1.1))
    # the crescent blades and the laurel
    def moon(u):
        h = 0.094 * math.sin(math.pi * min(1.0, u * 1.04) ** 0.62) ** 0.85
        return (0.03 * u ** 3, h * (1 - 0.25 * u) + 0.004)
    for sg in (1, -1):
        s0, s1 = mid + sg * 9.5, mid + sg * 24.5
        parts.append(bow_blade('moon%d' % sg, pts, rad, s0, s1, moon, 0.013, steel, 0.02, None, 40, 0.3))
        parts.append(bow_blade('moonspine%d' % sg, pts, rad, s0 + sg * 0.3, s1 - sg * 2.0, lambda u: 0.02 * math.sin(math.pi * min(1.0, u * 1.02) ** 0.7) ** 0.6 + 0.003, 0.02, gold, 0.004, None, 24, 0.3))
        parts.append(bow_blade('moonpanel%d' % sg, pts, rad, s0 + sg * 1.6, s1 - sg * 5.0, lambda u: 0.052 * math.sin(math.pi * u ** 0.7) ** 1.3 + 0.016, 0.017, purple, 0.003, None, 24, 0.42))
        for k, sx in enumerate((3.2, 6.2, 9.0)):
            p, t, b = limb_at(pts, s0 + sg * sx)
            c = p + b * (rad[int(s0 + sg * sx)] * 0.3 + 0.038 - 0.006 * k)
            g = sphere('moongem', 0.0085 - 0.001 * k, gem, tuple(c), 6)
            g.scale = (1.7, 1, 1)
            parts.append(g)
        idx = [mid + sg * k for k in range(8, 26)]
        br = [tuple(Vector(pts[i]) - fr[i][1] * rad[i] * 0.2) for i in idx]
        parts += laurel('wrap%d' % sg, br, gold, 0.075, 0.022, 2, 0.004, 0.62, 1, 1, 0.4)
    # the riser, carved in one piece
    rz = [(0.215, -0.04), (0.1, -0.032), (0.07, -0.022), (-0.07, -0.022), (-0.1, -0.032), (-0.215, -0.04), (-0.23, -0.008), (-0.195, 0.022), (-0.155, 0.05), (-0.118, 0.06),
          (-0.092, 0.047), (-0.076, 0.024), (0.076, 0.024), (0.092, 0.047), (0.118, 0.06), (0.155, 0.05), (0.195, 0.022), (0.23, -0.008)]
    O, Zt, Yb = Vector((0, 0, 0)), Vector((0, 0, 1)), Vector((0, 1, 0))
    RK = 1.22
    rz = [(u * RK, v * RK if v > 0 else v) for u, v in rz]
    parts.append(side_plate('riser', O, Zt, Yb, rz, 0.04, gold, True))
    for s in (-1, 1):
        panel = [(u * RK, v * RK if v > 0 else v) for u, v in ((s * 0.1, 0.03), (s * 0.12, 0.046), (s * 0.15, 0.038), (s * 0.182, 0.016), (s * 0.196, -0.012), (s * 0.12, -0.016))]
        parts.append(side_plate('panel%d' % s, O, Zt, Yb, panel, 0.045, purple, True))
        for sx in (-1, 1):
            parts.append(sphere('rgem', 0.015, gem, (sx * 0.022, 0.018, s * 0.17), 8, 1.0))
            parts[-1].scale = (0.6, 1, 1)
        sp = spiral(0.08, s * 0.144, 0.036, 1.25, -math.pi / 2, s, 20, 0.8)
        parts.append(tube('scroll%d' % s, [(0, y, z) for y, z in sp], [0.0105 - 0.006 * i / 20 for i in range(21)], gold, 6))
    parts += wrapped_grip('grip', -0.07, 0.07, 0.028, M['silk'], gold, 6, 12)
    for z in (-0.076, 0.076):
        parts.append(place(cyl('cap', -0.008, 0.008, 0.032, 0.032, gold, 14), (0, 0, z)))
    # lion heads on the tips, looking forward
    for p, d, b, sg in bow_tips(pts):
        parts.append(tube('neck', [p - d * 0.03, p + d * 0.004, p + d * 0.03], [0.016, 0.021, 0.024], gold, 8))
        head = lion_head(gold, gem, M['dgold'], 8, 12, 1)
        c = p + d * 0.05 + Vector((0, 0.02, 0))
        xform(head, basis((-sg, 0, 0), (0, -1, 0), (0, 0, sg), tuple(c), 0.038))      # a turn, never a mirror: the lower head is upside down
        parts += head
    parts.append(tube('string', [pts[1], pts[-2]], 0.003, string, 4))
    export('bow_5', parts)


FEATHER = [(-0.015, 0.0), (0.022, 0.0), (0.064, 0.03), (0.1, 0.085), (0.06, 0.062), (0.026, 0.042), (-0.005, 0.02)]
QUILL = [(-0.015, 0.0), (0.022, 0.0), (0.064, 0.03), (0.1, 0.085), (0.054, 0.04), (0.016, 0.012), (-0.015, 0.008)]


def bow_sunwing():
    """Lv 52: Sunfire Wing Bow: white-gold limbs that are a pair of wings:
    long blade feathers of white edged in white-gold sweep back from each
    limb, with shorter gold coverts over their roots and more spread to
    either side; above the white grip a sun disc with an amber heart stands
    in a halo ring with a fan of rays, a lesser sun below; the tips end in
    long amber points."""
    reset()
    M = sunf()
    wgold, white, amber, pale = M['wgold'], M['white'], M['amber'], M['pale']
    string = mat('GoldString', (0.95, 0.88, 0.6), 0.5)
    pts = bow_curve(0.78, 0.24, 0.06, 61)
    n = len(pts)
    rad = limb_radii(n, 0.025, 0.012)
    fr = bow_frame(pts)
    mid = n // 2
    parts = [tube('limb', pts, rad, wgold, 8, True, 1.0)]
    FE = [(0.0, -0.32), (0.3, -1.0), (0.62, -0.92), (0.86, -0.5), (1.0, 0.0), (0.8, 0.42), (0.55, 0.6), (0.25, 0.55), (0.0, 0.3)]

    def quill(name, s, sg, deg, ln, wd, th, m, edge, lift=0.3):
        p, t, b = limb_at(pts, s)
        t = t * sg
        a = math.radians(deg)
        d, nr = t * math.cos(a) + b * math.sin(a), b * math.cos(a) - t * math.sin(a)
        base = p + b * rad[int(round(s))] * lift
        q = [base + d * (u * ln) + nr * (v * wd + 0.16 * ln * u * u) for u, v in FE]
        return side_cut(name, [(v.y, v.z) for v in q], th, m, min(0.008, wd * 0.4), edge), base, t

    for sg in (1, -1):
        for j in range(7):
            s = mid + sg * (6.5 + j * 3.1)
            f = j / 6
            o, base, t = quill('prim', s, sg, 50 - 26 * f, 0.29 - 0.13 * f, 0.036 - 0.012 * f, 0.006 + 0.0018 * j, white if j % 2 == 0 else pale, wgold)
            parts.append(o)
            o, base, t = quill('covert', s - sg * 0.8, sg, 62 - 24 * f, 0.13 - 0.045 * f, 0.027 - 0.008 * f, 0.021 + 0.0024 * (j % 3), wgold, None)
            parts.append(o)
            if j < 5:                              # the same covert spread to either side of the bow's plane
                for side in (-1, 1):
                    o, base, t = quill('spread', s + sg * 0.6, sg, 46 - 20 * f, 0.15 - 0.05 * f, 0.024 - 0.007 * f, 0.006, white if side > 0 else wgold, None, 0.6)
                    xform([o], Matrix.Translation(base) @ Matrix.Rotation(side * math.radians(38), 4, t) @ Matrix.Translation(-base))
                    parts.append(o)
        for j in (3, 12, 21):
            parts.append(limb_band('band', pts, rad, mid + sg * (4 + j), wgold, 1.3, 1.0))
    # amber tips
    for p, d, b, sg in bow_tips(pts):
        parts.append(tube('socket', [p - d * 0.016, p + d * 0.014, p + d * 0.026], [0.013, 0.0165, 0.011], wgold, 8))
        cr_ = crystal('tip', 0.14, 0.024, amber)
        xform([cr_], basis((sg, 0, 0), b, d, tuple(p + d * 0.014)))
        parts.append(cr_)
    # grip
    parts.append(cyl('grip', -0.075, 0.075, 0.026, 0.026, M['ivory'], 12))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.07, 0.07, 0.0272, 3.5, 0.0026, wgold, 8, 4, 1.0, hand))
    for z in (-0.08, 0.08):
        parts.append(place(cyl('cap', -0.008, 0.008, 0.03, 0.03, wgold, 14), (0, 0, z)))
    # the suns above and below the hand, in the bow's plane
    for C, R, rays in ((Vector((0, 0.03, 0.165)), 1.0, True), (Vector((0, 0.022, -0.14)), 0.62, False)):
        parts.append(place(loft('sun', [(-0.012 * R, circle(0.05 * R, 20)), (-0.006 * R, circle(0.06 * R, 20)), (0.006 * R, circle(0.06 * R, 20)), (0.012 * R, circle(0.05 * R, 20))], wgold, True), tuple(C), (0, math.pi / 2, 0)))
        for sx in (-1, 1):
            parts.append(sphere('core', 0.034 * R, amber, (sx * 0.009 * R, C.y, C.z), 10))
            parts[-1].scale = (0.55, 1, 1)
        if rays:
            parts.append(tube('halo', [C + Vector((0, math.cos(q), math.sin(q))) * 0.088 for q in (k / 28 * TAU for k in range(29))], 0.0048, wgold, 5, True, 1.0, False))
        for j in range(12):
            a = j / 12 * TAU
            dv = Vector((0, math.cos(a), math.sin(a)))
            if dv.y < -0.6 or (not rays and dv.z > 0.3) or (rays and dv.z < -0.7):
                continue                              # none toward the string, none over the hand
            ln = (0.145 if j % 2 == 0 else 0.112) * R
            parts.append(side_cut('ray', [((C + dv * 0.054 * R + Vector((0, -dv.z, dv.y)) * 0.014 * R).y, (C + dv * 0.054 * R + Vector((0, -dv.z, dv.y)) * 0.014 * R).z),
                                          ((C + dv * ln).y, (C + dv * ln).z),
                                          ((C + dv * 0.054 * R - Vector((0, -dv.z, dv.y)) * 0.014 * R).y, (C + dv * 0.054 * R - Vector((0, -dv.z, dv.y)) * 0.014 * R).z)], 0.012 * R, wgold, 0.004))
    parts.append(tube('string', [pts[1], pts[-2]], 0.003, string, 4))
    export('bow_6', parts)


# ------------------------------------------------------------------ longswords 4-6
def sword_wallguard():
    """Lv 32: Wall-Guard Greatsword: a broad sea-steel blade with bright
    ground edges, two wave-curled parrying hooks above a silver ricasso, a
    dark fuller with a teal wave running up it; the crossguard is a heavy
    silver bar ending in two tridents, a scallop shell at its middle; a teal
    grip with silver risers and a disc pommel inlaid with teal and a pearl."""
    reset()
    M = tide()
    sea, silver, teal, deep, pearl = M['sea'], M['silver'], M['teal'], M['deep'], M['pearl']
    th = 0.014
    hook = cr([(0.04, 0.262), (0.062, 0.262), (0.084, 0.276), (0.098, 0.302), (0.097, 0.334), (0.082, 0.35)], 3) + cr([(0.084, 0.328), (0.075, 0.308), (0.058, 0.302)], 3)
    right = [(0.0, 0.135), (0.04, 0.135)] + hook + cr([(0.058, 0.33), (0.055, 0.6), (0.05, 0.9), (0.053, 1.07), (0.037, 1.2), (0.0, 1.3)], 5)
    parts = [cut_blade('b', mirror_x(right), th, sea, 0.014, silver, 0.0, lambda x, z: 1.0 if z < 1.0 else 1.0 - 0.5 * (z - 1.0) / 0.3)]
    full = [(0.0, 0.32), (0.02, 0.33), (0.023, 0.5), (0.019, 0.86), (0.0, 0.98)]
    parts.append(cut_blade('fullerrim', mirror_x([(0.0, 0.305), (0.025, 0.318), (0.028, 0.5), (0.023, 0.87), (0.0, 1.0)]), th + 0.0016, silver, 0.002))
    parts.append(cut_blade('fuller', mirror_x(full), th + 0.0034, deep, 0.003))
    parts += inlay('tide', 0.34, 0.95, lambda t: 0.0065 * (1 - 0.6 * t), teal, th + 0.0034, lambda t: 0.01 * math.sin(t * TAU * 4.0) * (1 - 0.6 * t), 48)
    for k, z in enumerate((1.02, 1.05, 1.075)):
        parts += gem_pair('dot%d' % k, 0.0085 - 0.0016 * k, pearl, (0, z), th / 2 - 0.0005, 0.7, 6)
    # ricasso: a silver sleeve with a teal lozenge and a pearl
    parts.append(cut_blade('sleeve', mirror_x([(0.0, 0.14), (0.043, 0.14), (0.043, 0.25), (0.03, 0.27), (0.0, 0.3)]), th + 0.004, silver, 0.005))
    parts.append(cut_blade('lozenge', mirror_x([(0.0, 0.195), (0.022, 0.232), (0.0, 0.278)]), th + 0.0075, teal, 0.004))
    for s in (-1, 1):
        parts += gem_pair('hookpearl%d' % s, 0.0085, pearl, (s * 0.084, 0.298), th / 2 - 0.001, 0.8, 6)
    # the crossguard: a bar ending in two tridents, a shell at its middle
    gz = 0.122
    tri = [(0.0, -0.014), (0.05, -0.013), (0.06, -0.034), (0.08, -0.05), (0.108, -0.054), (0.13, -0.044), (0.106, -0.04), (0.088, -0.032), (0.08, -0.017), (0.094, -0.011), (0.158, 0.0)]
    tri = tri + [(u, -v) for u, v in reversed(tri[:-1])]
    for s in (-1, 1):
        parts.append(bar_x('cross%d' % s, s * 0.02, s * 0.106, gz, 0.019, silver, 4))
        parts.append(cut_blade('trident%d' % s, at2(tri, (s * 0.092, gz), (s, 0)), 0.024, silver, 0.006))
        parts.append(cut_blade('trienamel%d' % s, at2([(0.01, 0.0), (0.03, -0.007), (0.052, 0.0), (0.03, 0.007)], (s * 0.092, gz), (s, 0)), 0.03, teal, 0.003))
        parts.append(place(cyl('collar%d' % s, -0.006, 0.006, 0.0225, 0.0225, silver, 10), (s * 0.092, 0, gz), (0, math.pi / 2, 0)))
    parts += scallop('shell', (0.0, gz - 0.03), 0.098, silver, 0.023, 9, 30, 150)
    parts += gem_pair('hinge', 0.015, M['aqua'], (0, gz - 0.006), 0.018, 0.8, 8)
    parts.append(loft('boss', [(gz - 0.03, circle(0.023, 12, 1.15, 1.0)), (gz - 0.016, circle(0.034, 12, 1.2, 0.85)), (gz + 0.01, circle(0.03, 12, 1.3, 0.6))], silver, True))
    # the grip: waisted, three silver risers
    parts.append(loft('grip', [(-0.29, circle(0.0155, 12, 1.15)), (-0.12, circle(0.019, 12, 1.15)), (-0.06, circle(0.021, 12, 1.15)), (0.104, circle(0.0185, 12, 1.15))], M['wrap'], True))
    for z, r in ((-0.283, 0.0175), (-0.175, 0.0195), (-0.06, 0.023), (0.03, 0.0215), (0.098, 0.0205)):
        parts.append(place(cyl('riser', -0.0045, 0.0045, r, r, silver, 12, 1.15), (0, 0, z)))
    parts.append(helix('cord', -0.17, -0.066, 0.02, 9, 0.003, M['rope'], 8, 4, 1.15))
    # disc pommel with a pearl, a small trident for a peen
    pz = -0.338
    parts.append(disc_xz('pommel', (0, 0, pz), 0.052, 0.032, silver, 24, 0.82))
    parts.append(disc_xz('inlay', (0, 0, pz), 0.036, 0.039, teal, 20, 0.86))
    parts += gem_pair('ppearl', 0.016, pearl, (0, pz), 0.018, 0.7, 8)
    fork = [(0.0, 0.0), (0.011, 0.0), (0.014, -0.014), (0.03, -0.024), (0.036, -0.05), (0.024, -0.034), (0.011, -0.03), (0.0, -0.066)]
    parts.append(cut_blade('fork', mirror_x([(x, pz - 0.046 + z) for x, z in fork]), 0.014, silver, 0.004))
    export('sword_4', parts)


def sword_purpleborn():
    """Lv 42: Purple-Born Greatsword: a great tapering court blade with
    stepped shoulders and a flared spear point, a gold panel filled with
    purple enamel and a laurel branch down the flat; a gold-sheathed ricasso
    under a second small guard of laurel points; heavy gold quillons that
    curve down to two roaring lion heads, a wreathed amethyst between them, a
    purple grip crossed in gold wire and a crown pommel round a great amethyst."""
    reset()
    M = porph()
    steel, gold, purple, gem = M['steel'], M['gold'], M['purple'], M['gem']
    th = 0.014
    right = [(0.0, 0.135), (0.036, 0.135), (0.036, 0.3), (0.052, 0.312), (0.052, 0.34), (0.064, 0.352), (0.056, 0.7), (0.046, 1.02), (0.064, 1.085), (0.054, 1.14), (0.0, 1.32)]
    parts = [cut_blade('b', mirror_x(right), th, steel, 0.014, None, 0.0, lambda x, z: 1.0 if z < 1.05 else 1.0 - 0.5 * (z - 1.05) / 0.27)]
    parts.append(cut_blade('panel', mirror_x([(0.0, 0.345), (0.026, 0.345), (0.026, 0.385), (0.033, 0.4), (0.025, 0.93), (0.0, 1.04)]), th + 0.0016, gold, 0.002))
    parts.append(cut_blade('enamel', mirror_x([(0.0, 0.365), (0.018, 0.365), (0.025, 0.41), (0.019, 0.92), (0.0, 1.005)]), th + 0.0034, purple, 0.003))
    for s in (-1, 1):
        br = [(0.0, s * (th / 2 + 0.0034), 0.395 + k * 0.05) for k in range(12)]
        parts += laurel('sprig%d' % s, br, gold, 0.036, 0.0105, 1, 0.0032, 0.75, 1, 1, 0.3)
    parts += gem_pair('tipgem', 0.012, gem, (0, 1.098), th / 2, 0.6, 6, 1.0, 1.5)
    # ricasso sleeve and the second guard
    parts.append(cut_blade('sleeve', mirror_x([(0.0, 0.14), (0.04, 0.14), (0.04, 0.275), (0.0, 0.3)]), th + 0.005, gold, 0.006))
    parts.append(cut_blade('sleevein', mirror_x([(0.0, 0.165), (0.022, 0.165), (0.022, 0.25), (0.0, 0.272)]), th + 0.008, purple, 0.004))
    parts += gem_pair('sleevegem', 0.014, gem, (0, 0.215), th / 2 + 0.003, 0.6, 8, 1.0, 1.5)
    lug = [(0.0, 0.282), (0.04, 0.276), (0.075, 0.28), (0.1, 0.298), (0.112, 0.33), (0.092, 0.314), (0.07, 0.304), (0.04, 0.304), (0.0, 0.312)]
    parts.append(cut_blade('lugs', mirror_x(lug), 0.026, gold, 0.007))
    # quillons down to the lions
    gz = 0.125
    for s in (-1, 1):
        q = [(0, 0, gz), (s * 0.06, 0, gz + 0.006), (s * 0.118, 0, gz - 0.01), (s * 0.16, 0, gz - 0.044), (s * 0.18, 0, gz - 0.084)]
        parts.append(tube('quillon%d' % s, q, [0.02, 0.018, 0.016, 0.0145, 0.014], gold, 8))
        parts.append(place(cyl('qband%d' % s, -0.006, 0.006, 0.0205, 0.0205, purple, 10), (s * 0.09, 0, gz - 0.001), (0, math.pi / 2 + s * 0.2, 0)))
        head = lion_head(gold, gem, M['dgold'], 7, 10, 1)
        xform(head, Matrix.Translation((s * 0.188, 0, gz - 0.104)) @ Matrix.Rotation(-s * math.radians(40), 4, 'Y') @ Matrix.Rotation(s * math.pi / 2, 4, 'Z') @ Matrix.Scale(0.031, 4))
        parts += head
        # a laurel spray rising from each quillon
        br = [(s * (0.03 + 0.016 * k), 0, gz + 0.012 + 0.019 * k - 0.0011 * k * k) for k in range(8)]
        parts += laurel('spray%d' % s, br, gold, 0.042, 0.013, 1, 0.005, 0.75, 1, -s, 0.42)
    parts.append(loft('block', [(gz - 0.024, circle(0.024, 12, 1.15, 1.0)), (gz - 0.008, circle(0.036, 12, 1.25, 0.85)), (gz + 0.022, circle(0.034, 12, 1.3, 0.6))], gold, True))
    parts += gem_pair('cab', 0.022, gem, (0, gz + 0.004), 0.02, 0.55, 10, 1.0, 1.15)
    for sy in (-1, 1):
        parts += rope_ring('cabrim%d' % sy, 0.025, sy * 0.027, 0.0028, 0.0026, gold, 12, 3, 4, 0.0, gz + 0.004)
    # grip
    parts.append(loft('grip', [(-0.295, circle(0.016, 12, 1.15)), (-0.1, circle(0.0205, 12, 1.15)), (0.104, circle(0.018, 12, 1.15))], purple, True))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.288, 0.098, 0.0208, 7, 0.0026, gold, 6, 4, 1.15, hand, 0.0, 0.0196))
    for z, r in ((-0.29, 0.019), (-0.1, 0.0228), (0.098, 0.0205)):
        parts.append(place(cyl('band', -0.0055, 0.0055, r, r, gold, 12, 1.15), (0, 0, z)))
    # crown pommel
    parts.append(loft('collar', [(-0.325, circle(0.024, 12)), (-0.31, circle(0.035, 12)), (-0.295, circle(0.02, 12))], gold, True))
    parts.append(loft('amethyst', [(-0.42, circle(0.0008, 8)), (-0.396, circle(0.028, 8)), (-0.358, circle(0.04, 8)), (-0.325, circle(0.026, 8))], gem))
    for k in range(8):
        a = k / 8 * TAU
        ca, sa = math.cos(a), math.sin(a)
        ln = 0.07 if k % 2 == 0 else 0.048
        parts.append(tube('point', [(ca * 0.032, sa * 0.032, -0.316), (ca * 0.045, sa * 0.045, -0.316 - ln * 0.55), (ca * 0.049, sa * 0.049, -0.316 - ln)], [0.0095, 0.008, 0.001], gold, 5, True, 0.5))
        if k % 2 == 0:
            parts.append(sphere('bead', 0.0065, gold, (ca * 0.05, sa * 0.05, -0.316 - ln - 0.004), 5))
    parts.append(place(cyl('circlet', -0.006, 0.006, 0.037, 0.037, gold, 16), (0, 0, -0.32)))
    parts.append(sphere('finial', 0.01, gold, (0, 0, -0.426), 6))
    export('sword_5', parts)


def sword_seraph():
    """Lv 52: Seraph Flame Greatsword: a broad pale blade whose two edges
    rise in tongues of flame to a long point, a glowing amber fuller framed
    in white-gold and three white-gold sun rays laid up its root; a halo ring
    stands round the blade's base above a sun disc, between two great spread
    wings of layered blade feathers; a white grip crossed in white-gold wire
    and a rayed sun pommel with an amber heart."""
    reset()
    M = sunf()
    pale, wgold, white, amber = M['pale'], M['wgold'], M['white'], M['amber']
    th = 0.014
    # the flame edge: five tongues, each swelling up and outward to a point and cut back under it
    right = [(0.0, 0.14), (0.04, 0.14), (0.04, 0.2)]
    z0, z1, nt = 0.2, 1.03, 5
    for j in range(nt):
        za, dz = z0 + (z1 - z0) * j / nt, (z1 - z0) / nt
        b0, b1 = 0.04 - 0.012 * j / nt, 0.04 - 0.012 * (j + 1) / nt
        amp = 0.032 - 0.016 * j / nt
        for u, v in ((0.3, 0.14), (0.6, 0.45), (0.85, 0.8), (1.1, 1.0), (0.98, 0.62), (0.94, 0.28), (1.0, 0.0)):
            right.append((b0 + (b1 - b0) * min(u, 1.0) + amp * v, za + dz * u))
    right += cr([(0.028, 1.03), (0.03, 1.12), (0.019, 1.25), (0.0, 1.34)], 4)[1:]
    parts = [cut_blade('b', mirror_x(right), th, pale, 0.013, None, 0.0, lambda x, z: 1.0 if z < 1.05 else 1.0 - 0.5 * (z - 1.05) / 0.29)]
    parts.append(cut_blade('fullerrim', mirror_x(cr([(0.0, 0.3), (0.018, 0.4), (0.016, 0.8), (0.0, 1.08)], 4)), th + 0.0016, wgold, 0.002))
    parts.append(cut_blade('glow', mirror_x(cr([(0.0, 0.34), (0.011, 0.42), (0.0095, 0.8), (0.0, 1.04)], 4)), th + 0.0034, amber, 0.003))
    # sun rays laid on the root of the blade
    parts.append(cut_blade('root', mirror_x([(0.0, 0.145), (0.044, 0.145), (0.046, 0.2), (0.056, 0.3), (0.042, 0.27), (0.036, 0.32), (0.044, 0.44), (0.028, 0.36), (0.022, 0.3), (0.012, 0.36), (0.0, 0.3)]), th + 0.004, wgold, 0.005))
    parts += gem_pair('rootgem', 0.014, amber, (0, 0.245), th / 2 + 0.002, 0.6, 8, 1.0, 1.6)
    # the halo round the blade's base
    gz = 0.13
    hz = gz + 0.105
    parts.append(ring_at('halo', (0, 0, hz), 0.112, 0.0075, wgold, 0.0, 36, 6))
    for j in range(9):
        a = math.radians(18 + j * 18)
        if abs(math.cos(a)) < 0.45:
            continue
        ca, sa = math.cos(a), math.sin(a)
        parts.append(spike('haloray', (ca * 0.114, 0, hz + sa * 0.114), (ca * (0.158 if j % 2 else 0.14), 0, hz + sa * (0.158 if j % 2 else 0.14)), 0.01, wgold))
    # the wings
    for s in (-1, 1):
        arm = [(s * 0.02, 0, gz), (s * 0.066, 0, gz + 0.004), (s * 0.116, 0, gz + 0.02), (s * 0.158, 0, gz + 0.05)]
        parts.append(tube('arm%d' % s, arm, [0.02, 0.018, 0.015, 0.009], wgold, 8))
        for j, (bx, bz, deg, ln, wd) in enumerate(((0.15, 0.04, 30, 0.112, 0.024), (0.134, 0.028, 40, 0.122, 0.026), (0.115, 0.016, 50, 0.122, 0.026), (0.095, 0.008, 60, 0.114, 0.025),
                                                   (0.076, 0.004, 67, 0.098, 0.023), (0.052, 0.002, 77, 0.076, 0.02))):
            a = math.radians(deg)
            parts.append(feather_plate('f%d%d' % (s, j), (s * bx, gz + bz), (s * math.cos(a), math.sin(a)), ln, wd, 0.007 + 0.0022 * j, white if j % 2 == 0 else wgold, None, 0.014, -s))
        for j, (bx, bz) in enumerate(((0.14, 0.014), (0.1, 0.0), (0.06, -0.006))):
            parts.append(feather_plate('c%d%d' % (s, j), (s * bx, gz + bz + 0.012), (s * 0.5, -1), 0.05, 0.016, 0.024 - 0.002 * j, wgold, None, 0.0, s))
    parts.append(disc_xz('sun', (0, 0, gz + 0.004), 0.04, 0.044, wgold, 20))
    parts += gem_pair('sungem', 0.026, amber, (0, gz + 0.004), 0.018, 0.6, 10)
    # grip
    parts.append(cyl('grip', -0.3, 0.11, 0.0165, 0.019, M['ivory'], 12, 1.15))
    for hand in (-1, 1):
        parts.append(helix('wire%d' % hand, -0.293, 0.1, 0.018, 6, 0.0026, wgold, 6, 4, 1.15, hand, 0.0, 0.0205))
    for z, r in ((-0.294, 0.0195), (-0.1, 0.0205), (0.1, 0.0225)):
        parts.append(place(cyl('band', -0.0055, 0.0055, r, r, wgold, 12, 1.15), (0, 0, z)))
    # sun pommel
    pz = -0.352
    parts.append(disc_xz('pommel', (0, 0, pz), 0.038, 0.03, wgold, 20))
    parts += gem_pair('pgem', 0.025, amber, (0, pz), 0.011, 0.6, 10)
    for j in range(12):
        a = j / 12 * TAU
        if j == 3:
            continue                                  # the grip stands there
        ln = 0.088 if j % 2 else 0.066
        parts.append(spike('ray', (math.cos(a) * 0.033, 0, pz + math.sin(a) * 0.033), (math.cos(a) * ln, 0, pz + math.sin(a) * ln), 0.012, wgold))
    parts.append(loft('neck', [(pz + 0.032, circle(0.014, 10)), (pz + 0.052, circle(0.019, 10))], wgold, True))
    export('sword_6', parts)


# ------------------------------------------------------------------ shield pieces 4-6
# a breaking wave seen from the side: u runs the way it travels, v is its height; the last two points sink its foot into whatever carries it
BREAKER = cr([(0.0, 0.012), (0.035, 0.022), (0.07, 0.046), (0.1, 0.066), (0.125, 0.068), (0.143, 0.056), (0.148, 0.04), (0.139, 0.028), (0.128, 0.033)], 3) + \
    cr([(0.134, 0.043), (0.125, 0.05), (0.113, 0.044), (0.107, 0.03), (0.11, 0.018), (0.126, 0.012)], 3) + [(0.126, -0.03), (0.0, -0.03)]


def wrap_xz(outline, R, a0, k=1.0, turn=1, cx=0.0, cz=0.0):
    """A local outline (u along, v outward) laid round a circle of radius R in
    the X-Z plane from the angle a0, running counter-clockwise (turn = 1) or
    clockwise (-1), scaled by k."""
    out = []
    for u, v in outline:
        a = a0 + turn * u * k / R
        out.append((cx + math.cos(a) * (R + v * k), cz + math.sin(a) * (R + v * k)))
    return out


def cab(name, r, m, loc, sy=0.6, n=8, sx=1.0, sz=1.0):
    """A cabochon: a low dome of stone set on a face that looks toward -Y."""
    o = sphere(name, r, m, loc, n)
    o.scale = (sx, sy, sz)
    return o


def ray_plate(name, c, a, r0, r1, wid, th, m, edge=None, y=0.0, waist=0.3):
    """A blade ray in the X-Z plane from radius r0 to r1 about c = (x, z) at the
    angle a, `wid` to either side at its widest, `waist` of the way out."""
    d = (math.cos(a), math.sin(a))
    ln = r1 - r0
    o = [(0.0, -wid * 0.5), (waist * ln, -wid), (ln, 0.0), (waist * ln, wid), (0.0, wid * 0.5)]
    return cut_blade(name, at2(o, (c[0] + d[0] * r0, c[1] + d[1] * r0), d), th, m, min(wid * 0.55, 0.009), edge, y)


def flame_plate(name, c, a, r0, r1, wid, th, m, edge=None, y=0.0, flip=1):
    """A tongue of flame cut flat in the X-Z plane, licking out from r0 to r1 about c at the angle a."""
    d = (math.cos(a), math.sin(a))
    ln = r1 - r0
    o = [(0.0, -1.0), (0.24, -1.2), (0.47, -0.55), (0.66, -0.8), (1.0, 0.3), (0.7, 0.42), (0.5, 1.05), (0.26, 0.8), (0.0, 1.0)]
    return cut_blade(name, at2([(u * ln, v * wid) for u, v in o], (c[0] + d[0] * r0, c[1] + d[1] * r0), d, 1.0, flip), th, m, min(wid * 0.4, 0.006), edge, y)


def shell_fan(name, hinge, r, m, surf, dome=0.03, ribs=9, a0=18.0, a1=162.0, nu=6, u0=0.1, sink=0.003):
    """The upper valve of a fluted scallop laid on a face: it fans from `hinge`
    (x, z) through a0..a1 degrees, swells `dome` toward the viewer (-Y) and
    its scalloped edge sinks into the face (surf(x, z) -> y). The small hole
    left at the hinge is for a boss to cover."""
    nv = ribs * 4

    def fn(i, j):
        u = u0 + (1 - u0) * i
        a = math.radians(a0 + (a1 - a0) * j)
        fl = 0.5 + 0.5 * math.cos(j * ribs * TAU)                    # 1 on a rib, 0 in a groove
        rr = r * u * (1 - 0.08 * (1 - fl) * u * u)
        x, z = hinge[0] + math.cos(a) * rr, hinge[1] + math.sin(a) * rr
        h = dome * math.sin(min(1.0, u * 1.06) * math.pi) ** 0.55 * (0.5 + 0.5 * fl) * math.sin(j * math.pi) ** 0.3 if 0 < j < 1 else 0.0
        return (x, surf(x, z) + sink - h, z)
    o = sheet(name, fn, nu, nv, m)
    if sum(p.normal.y * p.area for p in o.data.polygons) > 0:        # an open sheet: make sure it looks at the viewer
        o.data.flip_normals()
    return o


def set_y(o, y):
    """Push a piece built in the X-Z plane back (+) or forward (-) to depth y."""
    o.location = (o.location[0], y, o.location[2])
    return o


# ------------------------------------------------------------------ round shields 4-6
def shield_tidewatch():
    """Lv 32: Tidewatch Buckler: a sea-steel buckler ringed by eight breaking
    waves that chase each other round the rim, each curling over a pearl; a
    silver rim and a ring of laid rope inside it, a band of teal enamel set
    with pearls and aquamarines between two silver rings that run in waves,
    and on the middle a great fluted silver scallop shell fanning up from a
    sea pearl, two wave scrolls curling away under its hinge."""
    reset()
    R = 0.28
    M = tide()
    deep, silver, pearl, rope, aqua = M['deep'], M['silver'], M['pearl'], M['rope'], M['aqua']
    RI, RO = 0.192, 0.25

    def dome(r):
        return 0.05 * (1 - (r / R) ** 2)

    def ring_r(k, a):
        return (RI, RO)[k] + 0.006 * np.sin(16 * a + k * math.pi)

    def foam(r, a):
        return ridge(r - (0.221 + 0.011 * np.sin(8 * a + 0.6)), 0.0045)

    def face_h(r, a):
        h = dome(r) + 0.004 * foam(r, a)
        for k in range(2):
            h = h + 0.009 * ridge(r - ring_r(k, a), 0.007)
        return h

    def face_col(x, z):
        r = np.hypot(x, z) + 1e-6
        a = np.arctan2(z, x)
        col = np.array([0.5, 0.62, 0.72]) * (0.8 + 0.2 * np.cos(a * 48 + 2.0 * np.sin(r * 40)))[..., None]
        band = (r > ring_r(0, a)) & (r < ring_r(1, a))
        teal = np.array([0.02, 0.4, 0.42]) * (0.8 + 0.2 * np.sin(a * 24 + 14 * np.sin(r * 60)))[..., None]
        col = np.where(band[..., None], teal, col)
        col = np.where((band & (foam(r, a) > 0.45))[..., None], np.array([0.55, 0.86, 0.86]), col)
        col = np.where((r > ring_r(1, a))[..., None], np.array([0.16, 0.27, 0.34]) * (0.85 + 0.15 * np.sin(a * 96))[..., None], col)
        for k in range(2):
            col = np.where((ridge(r - ring_r(k, a), 0.007) > 0.42)[..., None], np.array([0.9, 0.92, 0.94]), col)
        return col

    surf = lambda x, z: -dome(math.hypot(x, z))
    Rr, A, S = polar(0.003, R, 36, 96)
    parts = [relief('face', Rr * np.cos(A), Rr * np.sin(A), face_h(Rr, A), face_col, 0.26, 0.9, 0.0, 0.0, None, 1024, 0.0, 0.3)]
    # the waves round the rim
    NW, RB = 10, R - 0.006
    KW = TAU * RB / NW / 0.126                      # each wave's foot stands on the back of the next
    for j in range(NW):
        a0 = j / NW * TAU + 0.12
        parts.append(cut_blade('wave%d' % j, wrap_xz(BREAKER, RB, a0, KW), 0.016, deep, 0.007, silver, -0.004))
        ap, rp = a0 + 0.1135 * KW / RB, RB + 0.036 * KW
        parts.append(sphere('wpearl%d' % j, 0.013, pearl, (math.cos(ap) * rp, -0.004, math.sin(ap) * rp), 5))
    parts.append(ring_xz('rim', R, -0.005, 0.013, silver, 56))
    rr = R - 0.025
    parts += rope_ring('rope', rr, -dome(rr) - 0.006, 0.0062, 0.0072, rope, 26, 4, 4)
    # pearls and aquamarines on the enamel
    for j in range(16):
        a = j / 16 * TAU
        c = (math.cos(a) * 0.221, -dome(0.221) - 0.004, math.sin(a) * 0.221)
        if j % 2:
            parts.append(sphere('pearl%d' % j, 0.0085, pearl, c, 5))
        else:
            parts.append(disc_xz('seat%d' % j, c, 0.0165, 0.008, silver, 8))
            parts.append(cab('aqua%d' % j, 0.0125, aqua, (c[0], c[1] - 0.003, c[2]), 0.6, 6))
    # the shell and the pearl at its hinge
    HZ = -0.082
    parts.append(shell_fan('shell', (0, HZ), 0.18, silver, surf, 0.034, 9, 16, 164, 6))
    yh = surf(0, HZ)
    parts.append(disc_xz('hinge', (0, yh - 0.012, HZ), 0.042, 0.02, silver, 16))
    parts.append(cab('hpearl', 0.031, pearl, (0, yh - 0.02, HZ), 0.75, 12))
    for s in (-1, 1):
        sp = [(0.0, HZ - 0.036), (s * 0.03, HZ - 0.046), (s * 0.058, HZ - 0.05)] + spiral(s * 0.086, HZ - 0.02, 0.031, 0.95, -math.pi / 2, s, 14, 0.75)
        parts.append(tube('scroll%d' % s, [(x, surf(x, z) - 0.006, z) for x, z in sp], [0.0105 - 0.007 * i / 17 for i in range(18)], silver, 6))
        parts.append(cab('ear%d' % s, 0.012, aqua, (s * 0.052, surf(s * 0.052, HZ + 0.004) - 0.012, HZ + 0.004), 0.6, 6))
    parts += round_back(R)
    export('shield_round_4', parts)


def shield_porphyry():
    """Lv 42: Porphyry Medallion: a domed field of purple enamel traced with
    gold inside a heavy gold rim, and round the rim a triumphal wreath: two
    gold laurel branches whose leaves stand out past the shield, tied below
    with purple ribbons and meeting above under a three-pointed diadem with
    an amethyst; amethysts in gold collars ring the field, and in the middle
    roars a gold lion mask, a ring in its jaws."""
    reset()
    R = 0.285
    M = porph()
    gold, gem, silk = M['gold'], M['gem'], M['silk']
    RS = R + 0.004

    def dome(r):
        return 0.06 * (1 - (r / R) ** 2)

    def face_h(r, a):
        return dome(r) + 0.007 * ridge(r - 0.262, 0.006) + 0.006 * ridge(r - 0.168, 0.005)

    def face_col(x, z):
        r = np.hypot(x, z) + 1e-6
        a = np.arctan2(z, x)
        g = np.array([1.0, 0.7, 0.18])
        col = np.array([0.15, 0.015, 0.23]) * (0.75 + 0.35 * (r / R))[..., None]
        fil = (np.abs(np.sin(a * 16 + 5 * np.sin(r * 42))) < 0.055) & (r > 0.175) & (r < 0.256)
        col = np.where(fil[..., None], g * 0.7, col)
        sc = (np.abs(np.sin(r * 150 + np.abs(np.sin(a * 12)) * 1.8)) < 0.1) & (r < 0.162)      # scales under the mane
        col = np.where(sc[..., None], g * 0.55, col)
        return np.where(((ridge(r - 0.262, 0.006) > 0.4) | (ridge(r - 0.168, 0.005) > 0.4) | (r > 0.272))[..., None], g, col)

    Rr, A, S = polar(0.003, R, 36, 96)
    parts = [relief('face', Rr * np.cos(A), Rr * np.sin(A), face_h(Rr, A), face_col, 0.25, 0.45, 0.0, 0.0, None, 1024, 0.0, 0.35)]
    parts.append(ring_xz('rim', RS, -0.003, 0.016, gold, 60))

    # the wreath: its stems lie on the rim, the great leaves stand out past it and the lesser lie in on the enamel
    def wsurf(x, z):
        r = math.hypot(x, z)
        return -0.024 + 0.2 * (r - RS) if r >= RS else min(-0.024, -dome(r) - 0.01)
    for s in (-1, 1):
        br = []
        for i in range(21):
            a = math.radians(-90 + s * (8 + i / 20 * 150))
            br.append((math.cos(a) * RS, -0.024, math.sin(a) * RS))
        parts += laurel('wreath%d' % s, br, gold, 0.105, 0.028, 1, 0.006, 0.74, 1, 1, 0.3, -s, wsurf)
        bi = [(x * (RS - 0.02) / RS, wsurf(x * (RS - 0.02) / RS, z * (RS - 0.02) / RS), z * (RS - 0.02) / RS) for x, y, z in br]
        parts += laurel('wreathin%d' % s, bi, gold, 0.052, 0.016, 2, 0.0035, 0.7, 2, 1, 0.3, s, wsurf)
    # the ribbons that tie it
    parts.append(sphere('knot', 0.021, gold, (0, -0.026, -RS), 8))
    for s in (-1, 1):
        d = (s * 0.42, -1)
        parts.append(cut_blade('ribbon%d' % s, at2([(0.0, -0.013), (0.125, -0.023), (0.106, 0.0), (0.125, 0.023), (0.0, 0.013)], (s * 0.006, -RS - 0.006), d), 0.007, silk, 0.003, None, -0.02))
        parts.append(cut_blade('ribtip%d' % s, at2([(0.09, -0.0225), (0.103, -0.0235), (0.086, 0.0), (0.103, 0.0235), (0.09, 0.0225), (0.073, 0.0)], (s * 0.006, -RS - 0.006), d), 0.01, gold, 0.002, None, -0.02))
    # the diadem
    zt = RS
    crown = [(0.0, zt - 0.03), (0.082, zt - 0.04), (0.096, zt + 0.004), (0.084, zt + 0.07), (0.056, zt + 0.024), (0.03, zt + 0.036), (0.0, zt + 0.108)]
    parts.append(cut_blade('diadem', mirror_x(crown), 0.022, gold, 0.006, None, -0.02))
    parts.append(cab('crowngem', 0.03, gem, (0, -0.033, zt + 0.014), 0.6, 10, 0.85, 1.2))
    for x, z in ((0.0, zt + 0.108), (0.084, zt + 0.07), (-0.084, zt + 0.07)):
        parts.append(sphere('crownbead', 0.0085, gold, (x, -0.02, z), 6))
    # amethysts round the field
    for j in range(8):
        a = j / 8 * TAU + TAU / 16
        c = (math.cos(a) * 0.212, -dome(0.212) - 0.004, math.sin(a) * 0.212)
        parts.append(disc_xz('collar%d' % j, c, 0.02, 0.009, gold, 10))
        parts.append(cab('fgem%d' % j, 0.015, gem, (c[0], c[1] - 0.004, c[2]), 0.6, 8))
    # the lion mask
    y0 = -dome(0.0) - 0.012
    head = lion_head(gold, gem, M['dgold'], 10, 16)
    xform(head, Matrix.Translation((0, y0 - 0.036, 0.014)) @ Matrix.Diagonal((0.094, 0.062, 0.094, 1.0)))
    parts += head
    parts.append(ring_xz('knocker', 0.042, y0 - 0.116, 0.008, gold, 20, 0.0, -0.076))
    parts += round_back(R)
    export('shield_round_5', parts)


def shield_halo():
    """Lv 52: Sunfire Halo Shield: a winged sun: a white-gold disc chased with
    rays about a great glowing amber in a corona, six long blade rays and
    eight flames standing out past its rim, a halo ring carried on the rays
    clear of the disc with a citrine at every crossing, and to either side a
    wing of white blade feathers edged in white-gold under a row of gold
    coverts, sweeping up from behind the disc."""
    reset()
    M = sunf()
    pale, wgold, white, amber, citrine = M['pale'], M['wgold'], M['white'], M['amber'], M['citrine']
    Rd, RH = 0.235, 0.33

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
    parts = [relief('face', Rr * np.cos(A), Rr * np.sin(A), face_h(Rr, A), face_col, 0.2, 1.0, 0.0, 0.0, None, 1024, 0.0, 0.42)]
    parts.append(ring_xz('rim', Rd, -0.004, 0.0125, wgold, 64))
    # the wings, behind the disc: feathers hung along a rising arm, short and level at the root, long and raised at the tip
    for s in (-1, 1):
        for j in range(7):
            a = math.radians(-30 + 15 * j)
            b = (s * (0.2 + 0.014 * j), -0.075 + 0.026 * j)
            parts.append(set_y(feather_plate('prim%d%d' % (s, j), b, (s * math.cos(a), math.sin(a)), 0.122 + 0.024 * j, 0.036, 0.008, white, wgold, 0.02, -s), 0.0055 + 0.0018 * j))
        for j in range(5):
            a = math.radians(-24 + 19 * j)
            b = (s * (0.205 + 0.019 * j), -0.058 + 0.036 * j)
            parts.append(set_y(feather_plate('cov%d%d' % (s, j), b, (s * math.cos(a), math.sin(a)), 0.07 + 0.012 * j, 0.027, 0.008, wgold, None, 0.01, -s), -0.006 - 0.0018 * j))
        arm = [(s * 0.17, -0.014, -0.1), (s * 0.215, -0.016, -0.062), (s * 0.25, -0.016, 0.0), (s * 0.28, -0.016, 0.07), (s * 0.292, -0.014, 0.12)]
        parts.append(tube('arm%d' % s, arm, [0.016, 0.016, 0.014, 0.011, 0.005], wgold, 7))
        parts.append(disc_xz('wboss%d' % s, (s * 0.262, -0.025, 0.0), 0.026, 0.014, wgold, 12))
        parts.append(cab('wgem%d' % s, 0.018, citrine, (s * 0.262, -0.032, 0.0), 0.6, 8))
    # long rays out through the halo, flames between them
    for deg, r1 in ((90, 0.45), (45, 0.385), (135, 0.385), (270, 0.47), (225, 0.395), (315, 0.395)):
        a = math.radians(deg)
        parts.append(ray_plate('ray%d' % deg, (0, 0), a, 0.19, r1, 0.027, 0.016, wgold, pale, -0.014, 0.34))
        parts.append(cab('cit%d' % deg, 0.0135, citrine, (math.cos(a) * RH, -0.026, math.sin(a) * RH), 0.7, 6))
    for j in range(8):
        a = (j + 0.5) / 8 * TAU
        parts.append(flame_plate('flame%d' % j, (0, 0), a, 0.2, 0.312, 0.019, 0.01, pale, wgold, -0.009, 1 if j % 2 else -1))
    parts.append(ring_xz('halo', RH, -0.014, 0.0105, wgold, 72))
    parts.append(ring_xz('halo2', RH - 0.02, -0.012, 0.0045, wgold, 48))
    # the amber heart in a bezel with a corona of small rays
    y0 = -dome(0.0) - 0.004
    parts.append(facing(loft('bezel', [(0, circle(0.094, 28)), (0.014, circle(0.09, 28)), (0.026, circle(0.076, 28))], wgold, True), y0))
    core = sphere('core', 0.076, amber, (0, y0 - 0.018, 0), 16)
    core.scale = (1, 0.6, 1)
    parts.append(core)
    for j in range(16):
        a = j / 16 * TAU
        o = Vector((math.cos(a), 0, math.sin(a)))
        parts.append(tube('corona', [o * 0.088 + Vector((0, -dome(0.088) - 0.016, 0)), o * (0.146 if j % 2 == 0 else 0.124) + Vector((0, -dome(0.135) - 0.006, 0))], [0.012, 0.001], wgold, 4, False, 0.45))
    for j in range(8):
        a = (j + 0.5) / 8 * TAU
        parts.append(cab('rimcit%d' % j, 0.01, citrine, (math.cos(a) * 0.19, -dome(0.19) - 0.006, math.sin(a) * 0.19), 0.7, 6))
    parts += round_back(Rd)
    export('shield_round_6', parts)


# ------------------------------------------------------------------ kite shields 4-6
def shield_seawall():
    """Lv 32: Sea-Wall Kite: a tall teal kite with a band of pale masonry
    across it and painted swell below, crowned with three silver merlons; a
    great wave climbs each shoulder and breaks outward over a pearl, two
    lesser waves below it; down the middle a silver trident rises out of a
    fluted scallop shell with an aquamarine at its hinge, its staff running
    down between wave scrolls to the foot, which is an anchor."""
    reset()
    k = Kite(0.232, 0.28, 0.6, 0.06)
    M = tide()
    deep, silver, pearl, aqua = M['deep'], M['silver'], M['pearl'], M['aqua']
    W0, CH, NC = 0.03, 0.035, 4                      # the wall: its foot, course height, courses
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
        seac = lerp3((0.01, 0.2, 0.26), (0.03, 0.42, 0.44), depth)
        swell = (np.sin(z * 70 + 2.4 * np.sin(x * 26 + z * 9)) > 0.9) & (z < W0 - 0.02)
        c = np.where(swell[..., None], np.array([0.5, 0.82, 0.82]), seac)
        inw, mortar, idx = wall(x, z)
        stone = np.array([0.78, 0.8, 0.8]) * (0.86 + 0.14 * np.sin(idx * 2.1))[..., None]
        c = np.where(inw[..., None], stone, c)
        c = np.where(mortar[..., None], np.array([0.26, 0.3, 0.33]), c)
        border = (np.abs(x) > hw - 0.03) | (z > k.top - 0.02)
        return np.where(border[..., None], np.array([0.86, 0.88, 0.91]), c)

    def h_fn(X, Z):
        inw, mortar, idx = wall(X, Z)
        return 0.005 * (inw & ~mortar)

    def ztop(x):
        return k.top * math.sqrt(max(0.0, 1 - (x / k.w) ** 2))

    parts = [k.face('wall', col, 0.35, 0.35, 1024, 78, 35, 0.36, h_fn)]
    parts.append(tube('rim', k.outline(1.0, 0.004, 80), 0.014, silver, 7, True, 1.0, False))
    for i, q in enumerate(k.outline(0.9, 0.0, 22)[:-1]):
        if q[2] < 0.2:
            parts.append(sphere('rivet%d' % i, 0.008, pearl if i % 2 else silver, (q[0], q[1] - 0.008, q[2]), 5))
    # merlons on the top edge
    for x, hw_, hh in ((-0.112, 0.032, 0.05), (0.0, 0.04, 0.062), (0.112, 0.032, 0.05)):
        z0, z1 = ztop(abs(x) + hw_) - 0.012, ztop(x) + hh
        mer = [(x - hw_, z0), (x + hw_, z0), (x + hw_, z1 - 0.014), (x + hw_ + 0.007, z1 - 0.014), (x + hw_ + 0.007, z1), (x - hw_ - 0.007, z1), (x - hw_ - 0.007, z1 - 0.014), (x - hw_, z1 - 0.014)]
        parts.append(cut_blade('merlon', mer, 0.034, silver, 0.004, None, -0.014))
    parts.append(cut_blade('loop', [(-0.007, ztop(0) + 0.012), (0.007, ztop(0) + 0.012), (0.007, ztop(0) + 0.04), (0.0, ztop(0) + 0.048), (-0.007, ztop(0) + 0.04)], 0.04, M['deep'], 0.002, None, -0.014))
    # the waves up each side
    for s in (-1, 1):
        for j, (zb, kw, lean) in enumerate(((-0.15, 1.0, 10.0), (-0.37, 1.0, 4.0), (-0.52, 0.72, 4.0))):
            z1 = zb + 0.146 * kw
            b = (s * (float(k.hw(zb)) - 0.004), zb)
            d = Matrix.Rotation(-s * math.radians(lean), 2) @ Vector((s * (float(k.hw(z1)) - float(k.hw(zb))), z1 - zb))       # leaning out from the edge it climbs
            parts.append(cut_blade('wave%d%d' % (s, j), at2(BREAKER, b, d, kw, -s), 0.016, deep, 0.006 * kw + 0.001, silver, -0.008))
            dn = Vector(d).normalized()
            pc = Vector(b) + (dn * 0.12 + Vector((-dn.y, dn.x)) * -s * 0.031) * kw
            parts.append(sphere('wpearl%d%d' % (s, j), 0.0105 * kw, pearl, (pc.x, -0.008, pc.y), 6))
    # the trident out of the shell
    HZ = -0.2
    parts.append(tube('tine', k.path([(0, HZ + 0.06), (0, 0.07), (0, 0.168), (0, 0.198), (0, 0.262)], 0.008), [0.014, 0.0125, 0.0125, 0.027, 0.001], silver, 6, True, 0.5))
    for s in (-1, 1):
        tine = [(0, HZ + 0.07), (s * 0.05, HZ + 0.1), (s * 0.084, HZ + 0.15), (s * 0.094, 0.03), (s * 0.094, 0.098), (s * 0.094, 0.124), (s * 0.098, 0.18)]
        parts.append(tube('tine%d' % s, k.path(tine, 0.008), [0.013, 0.013, 0.0125, 0.012, 0.0115, 0.023, 0.001], silver, 6, True, 0.5))
    shell = scallop('shell', (0.0, HZ), 0.135, silver, 0.024, 9, 20, 160)
    ysh = k.ys(0, HZ + 0.06, 0.004)
    for o in shell:
        set_y(o, ysh)
    parts += shell
    parts.append(disc_xz('bezel', (0, ysh - 0.014, HZ + 0.012), 0.037, 0.018, silver, 14))
    parts.append(cab('aqua', 0.03, aqua, (0, ysh - 0.022, HZ + 0.012), 0.7, 12))
    stem = [(0, HZ - 0.01 - i / 12 * 0.34) for i in range(13)]
    parts.append(tube('rib', k.path(stem, 0.006), 0.014, silver, 6, True, 0.5))
    for s in (-1, 1):
        sp = spiral(s * 0.046, -0.4, 0.046, 1.15, math.pi if s > 0 else 0.0, s, 20, 0.8)
        parts.append(tube('scroll%d' % s, k.path(sp, 0.0095 + 0.0015 * s), [0.0105 - 0.007 * i / 20 for i in range(21)], silver, 7))
        sp = spiral(s * 0.03, -0.49, 0.03, 1.1, math.pi if s > 0 else 0.0, s, 16, 0.8)
        parts.append(tube('scrollb%d' % s, k.path(sp, 0.0095 + 0.0015 * s), [0.008 - 0.005 * i / 16 for i in range(17)], silver, 7))
    # the anchor at the foot
    zf = -k.bottom
    anchor = [(0.0, zf - 0.105), (0.035, zf - 0.098), (0.07, zf - 0.074), (0.092, zf - 0.04), (0.116, zf - 0.022), (0.098, zf + 0.022), (0.07, zf - 0.018), (0.076, zf - 0.042),
              (0.056, zf - 0.064), (0.03, zf - 0.076), (0.015, zf - 0.074), (0.015, zf + 0.05), (0.0, zf + 0.05)]
    parts.append(cut_blade('anchor', mirror_x(anchor), 0.022, silver, 0.006, None, -0.012))
    parts.append(cab('anchorgem', 0.011, aqua, (0, -0.024, zf - 0.086), 0.6, 6))
    parts += k.back()
    export('shield_kite_4', parts)


def shield_laurel():
    """Lv 42: Imperial Laurel Kite: a broad kite of purple enamel diapered
    with gold in a studded gold border. A gold lion looks out over its top,
    his mane spilling past the shoulders and a forepaw gripping the rim on
    either side; two laurel branches climb the lower edges, their leaves
    standing out past the rim, and in the middle an amethyst burns in an
    eight-rayed boss inside a wreath tied with a ribbon; an amethyst drop
    hangs from the foot."""
    reset()
    k = Kite(0.275, 0.33, 0.56, 0.065)
    M = porph()
    gold, gem, dgold = M['gold'], M['gem'], M['dgold']
    CZ = -0.045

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

    parts = [k.face('laurel', col, 0.25, 0.45, 1024, 72, 33, 0.3)]
    parts.append(tube('rim', k.outline(1.0, 0.004, 80), 0.016, gold, 7, True, 1.0, False))
    for i, q in enumerate(k.outline(0.925, 0.0, 26)[:-1]):
        if q[2] < 0.1:
            parts.append(sphere('stud%d' % i, 0.0095, gem if i % 3 == 0 else gold, (q[0], q[1] - 0.009, q[2]), 5))
    # laurel up the lower edges
    for s in (-1, 1):
        br = []
        for i in range(15):
            z = -0.5 + i / 14 * 0.5
            x = s * float(k.hw(z))
            br.append((x, k.ys(x, z) - 0.014, z))
        parts += laurel('edge%d' % s, br, gold, 0.088, 0.025, 1, 0.006, 0.78, 1, 1, 0.3, -s)
    # the wreath round the boss, open above
    surf = lambda x, z: k.ys(x, z, 0.007)
    RW = 0.132
    for s in (-1, 1):
        br = []
        for j in range(15):
            a = math.radians(-90 + s * (7 + j / 14 * 132))
            x, z = math.cos(a) * RW, CZ + math.sin(a) * RW * 1.06
            br.append((x, surf(x, z), z))
        parts += laurel('wreath%d' % s, br, gold, 0.062, 0.018, 1, 0.005, 0.62, 1, s, 0.3, 0, surf)
    zt = CZ - RW * 1.06
    parts.append(sphere('knot', 0.018, gold, (0, surf(0, zt) - 0.009, zt), 8))
    for s in (-1, 1):
        tail = [(s * 0.01, zt), (s * 0.036, zt - 0.028), (s * 0.066, zt - 0.028), (s * 0.088, zt - 0.048), (s * 0.102, zt - 0.082)]
        parts.append(tube('tail%d' % s, k.path(tail, 0.008), [0.011, 0.015, 0.015, 0.013, 0.003], M['silk'], 6, True, 0.22))
    # the boss: eight rays and an amethyst
    yc = k.ys(0, CZ)
    for j in range(8):
        a = j / 8 * TAU + TAU / 16
        ln = 0.105 if j % 2 == 0 else 0.074
        parts.append(tube('ray', k.path([(math.cos(a) * 0.03, CZ + math.sin(a) * 0.03), (math.cos(a) * ln * 0.6, CZ + math.sin(a) * ln * 0.6), (math.cos(a) * ln, CZ + math.sin(a) * ln)], 0.01),
                          [0.021, 0.0125, 0.001], gold, 4, False, 0.5))
    parts.append(facing(loft('boss', [(0, circle(0.052, 20)), (0.014, circle(0.048, 20)), (0.024, circle(0.038, 20))], gold, True), yc - 0.004))
    parts[-1].location.z = CZ
    parts.append(cab('heart', 0.038, gem, (0, yc - 0.03, CZ), 0.65, 12))
    # the lion over the top, a paw on each shoulder
    zl = 0.283
    head = lion_head(gold, gem, dgold, 10, 14)
    xform(head, Matrix.Translation((0, k.ys(0, zl) - 0.03, zl)) @ Matrix.Diagonal((0.082, 0.056, 0.082, 1.0)))
    parts += head
    for s in (-1, 1):
        px, pz = s * 0.205, 0.17
        paw = [cab('pad%d' % s, 0.046, gold, (0, 0, 0), 0.78, 8, 1.0, 0.95)]
        for j, x in enumerate((-0.66, -0.23, 0.23, 0.66)):
            paw.append(cab('toe%d%d' % (s, j), 0.02, gold, (x * 0.046, 0.006, -(0.82 + (0.16 if j in (1, 2) else 0.0)) * 0.046), 1.0, 6, 1.0, 1.25))
        xform(paw, Matrix.Translation((px, k.ys(px, pz) - 0.02, pz)) @ Matrix.Rotation(s * math.radians(14), 4, 'Y'))
        parts.append(tube('foreleg%d' % s, [(px + s * 0.002, k.ys(px, pz) - 0.022, pz + 0.02), (px + s * 0.008, -0.022, pz + 0.074), (px + s * 0.006, 0.002, pz + 0.064)], [0.03, 0.032, 0.024], gold, 8))
    # the foot and its drop
    zf = -k.bottom
    parts.append(loft('foot', [(zf - 0.045, circle(0.001, 8)), (zf - 0.012, circle(0.02, 8)), (zf + 0.012, circle(0.02, 8)), (zf + 0.035, circle(0.012, 8))], gold, True))
    parts.append(place(crystal('drop', 0.085, 0.02, gem), (0, 0, zf - 0.046), (math.pi, 0, 0)))
    parts.append(place(cyl('dropcap', -0.006, 0.006, 0.012, 0.012, gold, 8), (0, 0, zf - 0.05)))
    parts += k.back()
    export('shield_kite_5', parts)


def shield_seraph():
    """Lv 52: Seraph Wing Aegis: a kite made of six wings. Two folded wings
    of white and gold feathers close over the face from white-gold arms that
    arch over the shoulders; behind them a pair of blade-feather wings is
    raised above the top, a second pair spread to the sides and a third
    swept down the edges to the point. Where the wings meet burns a sun gem
    in a halo ring whose rays stand out past the top, above a white-gold
    spine that ends in a long blade at the foot."""
    reset()
    k = Kite(0.25, 0.3, 0.58, 0.055)
    M = sunf()
    pale, wgold, white, amber, citrine = M['pale'], M['wgold'], M['white'], M['amber'], M['citrine']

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

    def plume(name, b, tip, wid, m, edge, y, bend, flip):
        d = (tip[0] - b[0], tip[1] - b[1])
        return set_y(feather_plate(name, b, d, math.hypot(*d), wid, 0.008, m, edge, bend, flip), y)

    for s in (-1, 1):
        # the folded wings on the face: primaries fan from under the wrist down to the kite's edge, the innermost to the foot
        for j in range(7):
            zt = -0.6 + j * 0.086
            xt = float(k.hw(max(zt, -k.bottom + 0.001))) * 1.04 if j else 0.016
            parts += quill('prim%d%d' % (s, j), (s * (0.07 + j * 0.024), 0.11 + j * 0.012), (s * xt, zt), 0.034, white, 0.004 + 0.0046 * j)
        for j in range(6):                             # secondaries: pale steel, leaning in toward the spine
            xb = 0.045 + j * 0.036
            parts += quill('sec%d%d' % (s, j), (s * xb, 0.225), (s * (xb * 0.8 + 0.004), -0.025 + j * 0.015), 0.035, pale, 0.026 + 0.0013 * j)
        for j in range(6):                             # coverts: a short white-gold row under the arm
            xb = 0.04 + j * 0.04
            zb = 0.262 + 0.05 * math.sin(min(1.0, j / 4.5) * math.pi) - 0.02 * max(0, j - 4)
            parts += quill('cov%d%d' % (s, j), (s * xb, zb), (s * (xb * 0.9 + 0.01), zb - 0.125), 0.035, wgold, 0.037, False)
        arm = [(s * 0.0, 0.262), (s * 0.055, 0.312), (s * 0.125, 0.338), (s * 0.2, 0.315), (s * 0.256, 0.255), (s * 0.284, 0.17), (s * 0.288, 0.07), (s * 0.274, -0.02), (s * 0.25, -0.09)]
        parts.append(tube('arm%d' % s, k.path(arm, 0.036), [0.02, 0.023, 0.023, 0.021, 0.018, 0.015, 0.012, 0.008, 0.003], wgold, 8))
        parts.append(sphere('wrist%d' % s, 0.026, wgold, (s * 0.256, k.ys(s * 0.256, 0.255, 0.04), 0.255), 8))
        parts.append(cab('wristgem%d' % s, 0.014, citrine, (s * 0.256, k.ys(s * 0.256, 0.255, 0.04) - 0.02, 0.255), 0.7, 6))
        # the raised pair: a wing lifted behind each shoulder, its feathers longer and steeper toward the tip
        for j in range(6):
            a = math.radians(2 + 15 * j)
            ln = 0.095 + 0.019 * j
            b = (s * (0.2 + 0.012 * j), 0.196 + 0.025 * j)
            parts.append(plume('up%d%d' % (s, j), b, (b[0] + s * math.cos(a) * ln, b[1] + math.sin(a) * ln), 0.034, white, wgold, 0.003 + 0.002 * j, 0.016, -s))
        for j in range(4):
            a = math.radians(10 + 20 * j)
            ln = 0.056 + 0.012 * j
            b = (s * (0.212 + 0.016 * j), 0.214 + 0.034 * j)
            parts.append(plume('upc%d%d' % (s, j), b, (b[0] + s * math.cos(a) * ln, b[1] + math.sin(a) * ln), 0.022, wgold, None, -0.006 - 0.002 * j, 0.008, -s))
        uarm = [(s * 0.19, 0.18), (s * 0.216, 0.23), (s * 0.244, 0.29), (s * 0.264, 0.34), (s * 0.27, 0.375)]
        parts.append(tube('uparm%d' % s, [(x, -0.016, z) for x, z in uarm], [0.014, 0.014, 0.012, 0.009, 0.004], wgold, 7))
        # the swept pair: down the edges, their points standing clear of the kite
        for j in range(5):
            zt = -0.22 - j * 0.092
            xt = float(k.hw(max(zt, -k.bottom + 0.001))) + 0.045 - 0.004 * j
            b = (s * (0.2 - 0.03 * j), -0.03 - 0.036 * j)
            parts.append(plume('down%d%d' % (s, j), b, (s * xt, zt), 0.038, white, wgold, 0.012 - 0.002 * j, -0.02, -s))
    # the spine between the wings and the blade at the foot
    parts.append(tube('spine', k.path([(0, 0.1), (0, -0.2), (0, -0.5), (0, -0.6)], 0.007), [0.016, 0.012, 0.008, 0.002], wgold, 6, True, 0.5))
    zf = -k.bottom
    parts.append(cut_blade('footblade', mirror_x([(0.0, zf - 0.1), (0.02, zf - 0.024), (0.03, zf + 0.008), (0.016, zf + 0.04), (0.0, zf + 0.05)]), 0.016, wgold, 0.008, pale, -0.012))
    parts.append(cab('footgem', 0.014, amber, (0, -0.024, zf + 0.006), 0.6, 8, 0.8, 1.3))
    # the sun where the wings meet: a gem in a halo, rays out past the top
    GZ = 0.14
    yc = k.ys(0, GZ, 0.054)
    for j in range(12):
        a = j / 12 * TAU + TAU / 24
        up = math.sin(a) > 0.3
        r1 = (0.25 if j % 2 == 0 else 0.215) if up else (0.15 if j % 2 == 0 else 0.118)
        parts.append(ray_plate('ray%d' % j, (0, GZ), a, 0.05, r1, 0.015, 0.012, wgold, pale if up else None, yc + (0.014 if up else 0.004), 0.3))
    parts.append(ring_xz('halo', 0.098, yc + 0.004, 0.0065, wgold, 44, 0.0, GZ))
    parts.append(facing(loft('bezel', [(0, circle(0.064, 24)), (0.012, circle(0.06, 24)), (0.02, circle(0.05, 24))], wgold, True), yc + 0.004))
    parts[-1].location.z = GZ
    g = sphere('sungem', 0.05, amber, (0, yc - 0.018, GZ), 14)
    g.scale = (1, 0.62, 1)
    parts.append(g)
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
