"""Project-original nature models for the land outside Dunhuang Gate: the
desert's sandstone arches and camel bones, the river's poplars, willows and
reeds, the dunes' tamarisk shrubs, and the grazing sheep and horses of the
eastern meadows (bodies and heads apart, so the game can lower a head to
graze).

Same pipeline as build_outskirts.py / build_architecture.py.

Run: blender -b --factory-startup --python tools/pc/build_wilds.py [-- names]
"""
import bpy, bmesh, math, os, sys, random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as A
from build_architecture import B, beam
from build_outskirts import tilt, lump, arc

A.FLAT.update({            # linear colours
    'bark': ((0.09, 0.07, 0.05), 0.95, 0.0), 'barkpale': ((0.3, 0.27, 0.22), 0.9, 0.0),
    'poplarleaf': ((0.03, 0.075, 0.018), 0.8, 0.0), 'poplarleaf2': ((0.05, 0.09, 0.025), 0.8, 0.0), 'willowleaf': ((0.07, 0.11, 0.025), 0.75, 0.0),
    'tamarisk': ((0.13, 0.15, 0.08), 0.9, 0.0), 'tamariskpink': ((0.42, 0.17, 0.22), 0.85, 0.0),
    'reed': ((0.22, 0.2, 0.07), 0.85, 0.0), 'reedgreen': ((0.07, 0.13, 0.03), 0.8, 0.0),
    'cattail': ((0.1, 0.05, 0.02), 0.9, 0.0),
    'wool': ((0.36, 0.32, 0.25), 0.95, 0.0), 'sheepface': ((0.06, 0.05, 0.04), 0.8, 0.0),
    'horse': ((0.17, 0.07, 0.025), 0.6, 0.0), 'horsepale': ((0.42, 0.34, 0.24), 0.6, 0.0),
    'mane': ((0.025, 0.02, 0.015), 0.8, 0.0), 'hoof': ((0.02, 0.02, 0.02), 0.6, 0.0),
})


# ------------------------------------------------------------------ desert
def rock_arch(b):
    """A wind-carved sandstone arch: two weathered legs and a sagging bridge of
    layered rock between them, about 12 m across and 8 m high."""
    rng = random.Random(200)
    S, H = 6.0, 8.0
    for s in (-1, 1):                                        # the legs
        lump(b, s * S, 0, -0.5, 2.4, 2.0, 3.4, 'sandstone', 10, rng, taper=0.75, jag=0.22, rings=3)
        lump(b, s * S * 0.96, 0.1, 2.5, 1.9, 1.7, 3.2, 'sandstone', 9, rng, taper=0.95, jag=0.25, rings=2)
        b.collider(s * S, 0, -0.5, 4.0, 3.4, H)
    n = 14                                                   # the span: overlapping weathered masses
    for k in range(n + 1):
        t = k / n
        a = math.pi * t
        x = -S * 0.95 * math.cos(a)
        z = 5.0 + (H - 5.0) * math.sin(a) ** 0.6
        th = 2.1 - 0.7 * math.sin(a)                         # thinnest at the crown
        lump(b, x, rng.uniform(-0.2, 0.2), z - th * 0.3, 1.5 - 0.3 * math.sin(a), 1.5, th, 'sandstone', 9, rng, taper=0.85, jag=0.28, rings=2)
    for i in range(7):                                       # fallen blocks
        x, y = rng.uniform(-S - 2, S + 2), rng.uniform(-3.5, 3.5)
        if abs(x) < S - 2.5 and abs(y) < 1.2:
            y += 2.2
        lump(b, x, y, -0.2, rng.uniform(0.4, 0.9), rng.uniform(0.4, 0.8), rng.uniform(0.4, 0.9), 'sandstone', 6, rng)


def camel_skeleton(b):
    """A camel that fell on the caravan road long ago: skull, a curving neck,
    the spine and ribs half in the sand, scattered leg bones."""
    rng = random.Random(210)
    spine = [(0.0, -1.2 + k * 0.32, 0.45 + 0.25 * math.sin(k / 9 * math.pi)) for k in range(10)]
    arc(b, spine, 0.07, 'bone')
    neck = [(0.1 * t, spine[-1][1] + 0.3 * t, 0.5 - 0.06 * t) for t in range(6)]
    neck = [(0.0 + 0.35 * math.sin(t / 5 * 2.2), spine[-1][1] + 0.32 * t, 0.55 - 0.08 * t) for t in range(6)]
    arc(b, neck, 0.06, 'bone')
    for p in neck[::2]:
        b.cyl(p[0], p[1], p[2] - 0.07, 0.11, 0.09, 0.14, 'bone', 6)
    hx, hy, hz = neck[-1]
    with tilt(b, hx + 0.1, hy + 0.15, 0.05, 0.6, -math.pi / 2 + 0.1, 0):        # the skull, long and narrow
        lump(b, 0, 0, 0, 0.2, 0.15, 0.75, 'bone', 7, rng, taper=0.45, jag=0.05, rings=2)
    for k in range(1, 7):                                      # ribs, one side sunk in sand
        y0, z0 = spine[k][1], spine[k][2]
        L = 0.75 * math.sin(k / 7 * math.pi) + 0.25
        pts = [(0.0, y0, z0)] + [(0.95 * L * math.sin(a / 4 * 1.8), y0 + 0.05 * a, z0 + 0.45 * L * math.cos(a / 4 * 2.0) - 0.1 * a) for a in range(1, 5)]
        arc(b, pts, 0.03, 'bone')
        if k % 2:
            arc(b, [(0.0, y0, z0), (-0.35 * L, y0, z0 - 0.15), (-0.55 * L, y0 + 0.05, z0 - 0.4)], 0.03, 'bone')
    with tilt(b, -0.15, -1.45, 0.25, 0.3, 0, 0):              # the pelvis
        lump(b, 0, 0, -0.1, 0.35, 0.25, 0.3, 'bone', 6, rng, taper=0.8, jag=0.1)
    for i in range(6):                                         # leg bones
        with tilt(b, rng.uniform(-1.4, 1.4), rng.uniform(-1.8, 1.8), 0.05, rng.uniform(0, 6), 0, math.pi / 2):
            L = rng.uniform(0.6, 1.1)
            b.cyl(0, 0, -L / 2, 0.04, 0.035, L, 'bone', 5)
            b.cyl(0, 0, L / 2 - 0.04, 0.065, 0.06, 0.08, 'bone', 5)
    b.collider(0, 0, 0, 1.4, 3.6, 0.7)


def tamarisk(b):
    """A desert tamarisk: a tangle of thin red-brown stems from one root crown,
    feathery grey-green tufts, a few pink flower plumes."""
    rng = random.Random(220)
    for i in range(9):
        a = i / 9 * 2 * math.pi + rng.uniform(-0.3, 0.3)
        L = rng.uniform(1.1, 1.9)
        lean = rng.uniform(0.35, 0.7)
        tip = (math.cos(a) * L * lean, math.sin(a) * L * lean, L)
        beam(b, (0, 0, 0), tip, 0.025, 0.025, 'bark')
        lump(b, tip[0], tip[1], tip[2] - 0.45, rng.uniform(0.3, 0.45), rng.uniform(0.3, 0.45), rng.uniform(0.6, 0.9),
             'tamariskpink' if i % 4 == 0 else 'tamarisk', 6, rng, taper=0.5, jag=0.35)


# ------------------------------------------------------------------ river
def soften(b, mats):
    """Weld the leaf clouds of these materials and shade them smooth, so a
    crown reads as soft rounded masses, not cut facets."""
    import bmesh
    ids = {b.mi(m) for m in mats}
    faces = [f for f in b.bm.faces if f.material_index in ids]
    verts = list({v for f in faces for v in f.verts})
    bmesh.ops.remove_doubles(b.bm, verts=verts, dist=1e-4)
    for f in b.bm.faces:
        if f.material_index in ids:
            f.smooth = True


def tuft(b, cx, cy, cz, rx, ry, rz, m, rng, n=9):
    """A soft leaf tuft: a jittered ellipsoid of three latitude rings."""
    lats = [(-0.55, 0.78), (0.05, 1.0), (0.6, 0.72)]
    rings = []
    for zf, rf in lats:
        ring = []
        for i in range(n):
            a = (i + rng.uniform(-0.2, 0.2)) / n * 2 * math.pi
            k = rf * rng.uniform(0.82, 1.12)
            ring.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k, cz + zf * rz + rng.uniform(-0.08, 0.08) * rz))
        rings.append(ring)
    bot, top = (cx, cy, cz - rz), (cx + rng.uniform(-0.1, 0.1) * rx, cy, cz + rz)
    for i in range(n):
        j = (i + 1) % n
        b.face([rings[0][j], rings[0][i], bot], m)
        for lo, hi in zip(rings, rings[1:]):
            b.face([lo[i], lo[j], hi[j], hi[i]], m)
        b.face([rings[-1][i], rings[-1][j], top], m)


def poplar(b):
    """A Lombardy-like poplar of the river banks: a straight pale trunk and a
    tall narrow crown of leaf masses, about 13 m high."""
    rng = random.Random(230)
    b.cyl(0, 0, -0.3, 0.32, 0.12, 9.0, 'barkpale', 8)
    # the crown is a spindle of many small leaf tufts (soft ellipsoids),
    # widest at a third of its height and drawn to a point at the top, so it
    # never reads as a stack of drums
    for k in range(64):
        t = (k + rng.uniform(0.0, 0.8)) / 64
        z = 2.3 + t * 10.4
        r = 1.35 * math.sin(math.pi * min(1.0, 0.12 + 1.05 * t ** 0.85)) ** 0.9 * (1.0 - 0.55 * t) + 0.25
        a = k * 2.4 + rng.uniform(-0.5, 0.5)
        o = rng.uniform(0.45, 0.95) * r
        s_ = rng.uniform(0.42, 0.66) * (0.6 + r * 0.4)
        tuft(b, math.cos(a) * o, math.sin(a) * o, z, s_, s_ * rng.uniform(0.8, 1.1), s_ * rng.uniform(1.0, 1.5),
             'poplarleaf' if k % 3 else 'poplarleaf2', rng, 7)
    tuft(b, 0, 0, 7.0, 0.9, 0.9, 4.2, 'poplarleaf', rng, 8)            # a dark core so the crown never shows through
    soften(b, ('poplarleaf', 'poplarleaf2'))
    b.collider(0, 0, 0, 0.6, 0.6, 4.0)


def willow(b):
    """A weeping willow leaning over the water: a short gnarled trunk, a few
    thick boughs and long hanging curtains of leaves."""
    rng = random.Random(240)
    b.cyl(0, 0, -0.3, 0.55, 0.42, 2.6, 'bark', 9)
    tops = []
    for i in range(5):
        a = i / 5 * 2 * math.pi + rng.uniform(-0.3, 0.3)
        L = rng.uniform(2.6, 3.4)
        tip = (math.cos(a) * L * 0.75, math.sin(a) * L * 0.75, 2.2 + L * 0.8)
        beam(b, (0, 0, 2.1), tip, 0.13, 0.13, 'bark')
        tops.append(tip)
        lump(b, tip[0], tip[1], tip[2] - 0.6, 1.5, 1.4, 1.3, 'willowleaf', 10, rng, taper=0.55, jag=0.35, rings=2)
    lump(b, 0, 0, 4.2, 2.0, 2.0, 1.7, 'willowleaf', 9, rng, taper=0.5, jag=0.2)
    for i in range(150):                                   # the hanging curtains
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(1.6, 3.6)
        x, y = math.cos(a) * r, math.sin(a) * r
        z0 = rng.uniform(4.0, 5.2)
        L = rng.uniform(2.6, 4.2)
        w = rng.uniform(0.05, 0.12)
        d = (-math.sin(a) * w, math.cos(a) * w)
        q = [(x - d[0], y - d[1], z0), (x + d[0], y + d[1], z0),
             (x + d[0] * 0.4 + math.cos(a) * 0.3, y + d[1] * 0.4 + math.sin(a) * 0.3, z0 - L),
             (x - d[0] * 0.4 + math.cos(a) * 0.3, y - d[1] * 0.4 + math.sin(a) * 0.3, z0 - L)]
        b.face(q, 'willowleaf')
        b.face(q[::-1], 'willowleaf')
    b.collider(0, 0, 0, 1.0, 1.0, 4.0)


def reeds(b):
    """A clump of reeds and cattails for the river banks and the ponds."""
    rng = random.Random(250)
    for i in range(34):
        x, y = rng.gauss(0, 0.45), rng.gauss(0, 0.45)
        H = rng.uniform(1.1, 2.1)
        lx, ly = rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)
        w = 0.035
        a = rng.uniform(0, math.pi)
        dx, dy = math.cos(a) * w, math.sin(a) * w
        q = [(x - dx, y - dy, -0.1), (x + dx, y + dy, -0.1), (x + lx, y + ly, H)]
        m = 'reedgreen' if i % 3 else 'reed'
        b.face(q, m)
        b.face(q[::-1], m)
        if i % 5 == 0:                                       # a cattail head
            b.cyl(x + lx * 0.85, y + ly * 0.85, H * 0.78, 0.035, 0.035, 0.22, 'cattail', 5)


# ------------------------------------------------------------------ herds
def _legs(b, pts, z_top, r, m, hoof):
    for (x, y) in pts:
        b.cyl(x, y, 0.0, r * 0.8, r, z_top, m, 6)
        b.cyl(x, y, 0.0, r * 0.95, r * 0.85, 0.07, hoof, 6)


def sheep(b):
    """A fat-tailed steppe sheep (head apart: sheep_head), facing -y, about
    1.1 m long."""
    rng = random.Random(260)
    with tilt(b, 0, 0.05, 0.62, 0, -math.pi / 2, 0):       # the woolly body, lying along y
        lump(b, 0, 0, -0.55, 0.36, 0.33, 1.1, 'wool', 9, rng, taper=0.82, jag=0.12, rings=3)
    lump(b, 0, 0.62, 0.42, 0.2, 0.16, 0.3, 'wool', 7, rng, taper=0.7, jag=0.1)    # the fat tail
    _legs(b, [(-0.15, -0.38), (0.15, -0.38), (-0.15, 0.4), (0.15, 0.4)], 0.5, 0.045, 'sheepface', 'hoof')


def sheep_head(b):
    """The sheep's head and neck; origin at the neck joint, looking along -y."""
    rng = random.Random(261)
    beam(b, (0, 0, 0), (0, -0.22, 0.12), 0.1, 0.1, 'wool')
    with tilt(b, 0, -0.3, 0.12, 0, -math.pi / 2 - 0.5, 0):
        lump(b, 0, 0, -0.05, 0.1, 0.09, 0.3, 'sheepface', 7, rng, taper=0.6, jag=0.06, rings=2)
    for s in (-1, 1):
        b.face([(s * 0.08, -0.25, 0.18), (s * 0.24, -0.22, 0.13), (s * 0.08, -0.2, 0.12)], 'sheepface')
        b.face([(s * 0.08, -0.2, 0.12), (s * 0.24, -0.22, 0.13), (s * 0.08, -0.25, 0.18)], 'sheepface')


def horse(b, coat='horse'):
    """A steppe horse (head and neck apart: horse_head), facing -y, about
    2.1 m long and 1.45 m at the withers."""
    rng = random.Random(270)
    with tilt(b, 0, 0.05, 1.12, 0, -math.pi / 2, 0):
        lump(b, 0, 0, -0.95, 0.3, 0.34, 1.95, coat, 10, rng, taper=0.9, jag=0.06, rings=4)
    with tilt(b, 0, -0.55, 1.1, 0, -math.pi / 2, 0):        # the deep chest
        lump(b, 0, 0, -0.35, 0.3, 0.42, 0.7, coat, 10, rng, taper=0.8, jag=0.05, rings=2)
    with tilt(b, 0, 0.62, 1.16, 0, -math.pi / 2, 0):        # the round rump
        lump(b, 0, 0, -0.35, 0.36, 0.4, 0.7, coat, 10, rng, taper=0.75, jag=0.05, rings=2)
    for (x, y) in [(-0.17, -0.62), (0.17, -0.62), (-0.17, 0.66), (0.17, 0.66)]:
        b.cyl(x, y, 0.62, 0.11, 0.13, 0.42, coat, 7)              # upper legs
    _legs(b, [(-0.17, -0.62), (0.17, -0.62), (-0.17, 0.68), (0.17, 0.68)], 0.66, 0.05, coat, 'hoof')
    pts = [(0, 0.98, 1.2), (0, 1.12, 0.9), (0, 1.15, 0.45)]             # the tail
    for i in range(2):
        beam(b, pts[i], pts[i + 1], 0.07 - 0.02 * i, 0.05, 'mane')


def horse_head(b):
    """The horse's neck and head; origin at the withers, looking along -y."""
    rng = random.Random(271)
    beam(b, (0, 0.05, 0.0), (0, -0.48, 0.55), 0.13, 0.2, 'horse')
    with tilt(b, 0, -0.55, 0.62, 0, -math.pi / 2 - 0.9, 0):
        lump(b, 0, 0, -0.08, 0.12, 0.14, 0.62, 'horse', 8, rng, taper=0.7, jag=0.05, rings=2)
    for i in range(5):                                       # the mane
        t = i / 4
        y, z = 0.1 - 0.55 * t, 0.06 + 0.6 * t
        b.box(0, y, z, 0.05, 0.14, 0.2, 'mane')
    for s in (-1, 1):
        b.face([(s * 0.05, -0.6, 0.72), (s * 0.08, -0.58, 0.88), (s * 0.09, -0.52, 0.72)], 'horse')
        b.face([(s * 0.09, -0.52, 0.72), (s * 0.08, -0.58, 0.88), (s * 0.05, -0.6, 0.72)], 'horse')


# ------------------------------------------------------------------ the heights
A.FLAT.update({
    'pinebark': ((0.11, 0.07, 0.05), 0.95, 0.0), 'pineneedle': ((0.022, 0.06, 0.035), 0.8, 0.0),
    'pineneedle2': ((0.035, 0.075, 0.03), 0.8, 0.0),
    'bamboo': ((0.2, 0.27, 0.06), 0.55, 0.0), 'bamboodry': ((0.36, 0.32, 0.13), 0.7, 0.0),
    'bambooleaf': ((0.05, 0.13, 0.025), 0.7, 0.0),
    'saxaul': ((0.2, 0.17, 0.13), 0.95, 0.0), 'saxaulleaf': ((0.16, 0.18, 0.1), 0.9, 0.0),
})


def tube(b, pts, radii, m, n=7):
    """A closed bent limb: rings of n points along a polyline, tapering by
    `radii`, capped at both ends (one connected shell)."""
    from mathutils import Vector as V
    pts = [V(p) for p in pts]
    rings = []
    up = V((0, 0, 1))
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        u = d.cross(up if abs(d.z) < 0.95 else V((1, 0, 0))).normalized()
        t = d.cross(u).normalized()
        rings.append([p + (u * math.cos(i / n * 2 * math.pi) + t * math.sin(i / n * 2 * math.pi)) * radii[k] for i in range(n)])
    L = 0.0
    for k in range(len(rings) - 1):
        seg = (pts[k + 1] - pts[k]).length
        for i in range(n):
            j = (i + 1) % n
            q = [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
            b.face([tuple(v) for v in q], m, [(i / n * 0.6, L), ((i + 1) / n * 0.6, L), ((i + 1) / n * 0.6, L + seg), (i / n * 0.6, L + seg)])
        L += seg
    b.face([tuple(v) for v in reversed(rings[0])], m)
    b.face([tuple(v) for v in rings[-1]], m)


def pad(b, cx, cy, z, rx, ry, h, m, rng, n=9):
    """A flat cloud of needles: a jagged lens, domed on top, shallow below (the
    tiered crowns of cliff pines), closed all round."""
    rim = [(math.cos(i / n * 2 * math.pi) * rx * rng.uniform(0.62, 1.18), math.sin(i / n * 2 * math.pi) * ry * rng.uniform(0.62, 1.18)) for i in range(n)]
    lo = [(cx + x, cy + y, z + rng.uniform(-0.25, 0.12) * h) for x, y in rim]
    mid = [(cx + x * 0.72, cy + y * 0.72, z + h * rng.uniform(0.55, 0.75)) for x, y in rim]
    top = (cx, cy, z + h)
    bot = (cx, cy, z - h * 0.22)
    for i in range(n):
        j = (i + 1) % n
        b.face([lo[i], lo[j], mid[j], mid[i]], m)
        b.face([mid[i], mid[j], top], m)
        b.face([lo[j], lo[i], bot], m)


def _pine(b, seed, lean, reach, H):
    """A wind-bent cliff pine (our own take on the old pines of granite
    peaks): a crooked trunk leaning out, then turning up, long level boughs
    thrown to the open side, and the needles in flat tiers like clouds."""
    rng = random.Random(seed)
    pts, rad = [], []
    x = z = 0.0
    for k in range(8):
        t = k / 7
        pts.append((x, rng.uniform(-0.15, 0.15) * t, z))
        rad.append(0.42 * (1.0 - 0.72 * t) + 0.05)
        ang = lean * (1.0 - t) ** 1.4 + rng.uniform(-0.12, 0.12)     # radians from the vertical
        step = H / 7
        x += math.sin(ang) * step
        z += math.cos(ang) * step * 0.92
    pts[0] = (0, 0, -0.6)
    tube(b, pts, rad, 'pinebark', 7)
    for i in range(4):                                            # roots gripping the rock
        a = i / 4 * 2 * math.pi + rng.uniform(-0.4, 0.4)
        tube(b, [(0, 0, 0.4), (math.cos(a) * 0.7, math.sin(a) * 0.7, 0.05), (math.cos(a) * 1.3, math.sin(a) * 1.3, -0.35)], [0.2, 0.13, 0.06], 'pinebark', 5)
    tiers = []
    for k in range(5):                                            # level boughs, mostly to the open side
        t = 0.38 + k * 0.13
        i = min(6, int(t * 7))
        o = pts[i]
        side = 1.0 if k % 3 != 2 else -1.0
        a = (0.0 if side > 0 else math.pi) + rng.uniform(-0.9, 0.9)
        L = reach * rng.uniform(0.55, 1.0) * (1.15 - t * 0.5) * (1.0 if side > 0 else 0.55)
        e = (o[0] + math.cos(a) * L, o[1] + math.sin(a) * L, o[2] + rng.uniform(-0.3, 0.5))
        mid = ((o[0] + e[0]) / 2, (o[1] + e[1]) / 2 + rng.uniform(-0.3, 0.3), (o[2] + e[2]) / 2 + 0.35)
        tube(b, [o, mid, e], [rad[i] * 0.55, rad[i] * 0.35, 0.05], 'pinebark', 5)
        tiers.append((e, L))
    tiers.append((pts[-1], reach * 0.6))
    for k, (e, L) in enumerate(tiers):
        # each tier is a cluster of small needle clouds round the bough end,
        # spread along the bough, so the crown breaks up into soft tufts
        # instead of one flat slab
        o = pts[4]
        ax, ay = e[0] - o[0], e[1] - o[1]
        al = max(0.3, math.hypot(ax, ay))
        ax, ay = ax / al, ay / al
        span = 0.7 + L * 0.35
        nt = 3 + int(L > 1.6) + int(L > 2.8)
        for j in range(nt):
            f = (j / max(1, nt - 1) - 0.65) * span
            sx = e[0] + ax * f + rng.uniform(-0.45, 0.45) * ay
            sy = e[1] + ay * f + rng.uniform(-0.45, 0.45) * ax
            rr = rng.uniform(0.62, 1.0) * (0.75 + L * 0.12)
            pad(b, sx, sy, e[2] - 0.1 + rng.uniform(-0.25, 0.3), rr, rr * rng.uniform(0.65, 0.9), rng.uniform(0.45, 0.7),
                'pineneedle' if (j + k) % 2 else 'pineneedle2', rng, 8)
        if L > 2.0:                                               # a smaller tuft on top, inboard
            pad(b, e[0] - ax * span * 0.35, e[1] - ay * span * 0.35, e[2] + 0.45, 0.6, 0.48, 0.45, 'pineneedle', rng, 7)
    soften(b, ('pineneedle', 'pineneedle2'))
    b.collider(0, 0, 0, 0.8, 0.8, 4.0)


def mountain_pine(b):
    """A cliff pine about 8 m high, leaning out over the slope (+x)."""
    _pine(b, 300, 0.55, 3.6, 8.0)


def mountain_pine_b(b):
    """A lower, more wind-bent cliff pine, its trunk nearly level at first."""
    _pine(b, 301, 1.05, 4.2, 6.2)


def bamboo(b):
    """A clump of bamboo: green and straw-coloured culms (about 6-8 m) bowing
    outwards under sprays of narrow leaves."""
    rng = random.Random(310)
    for i in range(17):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.0, 0.75)
        x, y = math.cos(a) * r, math.sin(a) * r
        H = rng.uniform(5.5, 8.0)
        bow = rng.uniform(0.4, 1.4) * (0.6 + r)
        ox, oy = math.cos(a) * bow, math.sin(a) * bow
        pts = [(x, y, -0.2), (x + ox * 0.15, y + oy * 0.15, H * 0.4), (x + ox * 0.5, y + oy * 0.5, H * 0.75), (x + ox, y + oy, H)]
        rr = rng.uniform(0.045, 0.07)
        tube(b, pts, [rr, rr * 0.9, rr * 0.75, rr * 0.4], 'bamboo' if i % 4 else 'bamboodry', 5)
        for k in range(10):                                       # fans of narrow leaves on the upper half
            t = 0.42 + k * 0.058 + rng.uniform(-0.02, 0.02)
            j = min(2, int(t * 3))
            u = t * 3 - j
            p = [pts[j][c] + (pts[j + 1][c] - pts[j][c]) * u for c in range(3)]
            base = rng.uniform(0, 2 * math.pi)
            for s in range(4):
                ang = base + s * 0.55 + rng.uniform(-0.2, 0.2)
                L = rng.uniform(0.5, 0.95) * (1.2 - t * 0.4)
                w = rng.uniform(0.06, 0.09)
                d = (math.cos(ang), math.sin(ang))
                droop = rng.uniform(0.35, 0.7)
                mid = (p[0] + d[0] * L * 0.5, p[1] + d[1] * L * 0.5, p[2] - L * droop * 0.3 + s * 0.004)
                tip = (p[0] + d[0] * L, p[1] + d[1] * L, p[2] - L * droop + s * 0.004)
                q = [(p[0], p[1], p[2] + s * 0.004), (mid[0] - d[1] * w, mid[1] + d[0] * w, mid[2]), tip, (mid[0] + d[1] * w, mid[1] - d[0] * w, mid[2])]
                b.face(q, 'bambooleaf')
                b.face(q[::-1], 'bambooleaf')
    b.collider(0, 0, 0, 1.6, 1.6, 4.0)


def dry_shrub(b):
    """A low saxaul-like desert bush: grey twisted stems and sparse
    green-grey shoots, about 1.2 m."""
    rng = random.Random(320)
    for i in range(7):
        a = i / 7 * 2 * math.pi + rng.uniform(-0.3, 0.3)
        L = rng.uniform(0.7, 1.2)
        tip = (math.cos(a) * L * 0.6, math.sin(a) * L * 0.6, L)
        mid = (tip[0] * 0.4 + rng.uniform(-0.1, 0.1), tip[1] * 0.4 + rng.uniform(-0.1, 0.1), L * 0.5)
        tube(b, [(0, 0, -0.1), mid, tip], [0.05, 0.035, 0.015], 'saxaul', 4)
        lump(b, tip[0], tip[1], tip[2] - 0.3, rng.uniform(0.22, 0.32), rng.uniform(0.2, 0.3), rng.uniform(0.4, 0.55), 'saxaulleaf', 5, rng, taper=0.45, jag=0.4)


BUILD = {f.__name__: f for f in (rock_arch, camel_skeleton, tamarisk, poplar, willow, reeds,
                                  sheep, sheep_head, horse, horse_head,
                                  mountain_pine, mountain_pine_b, bamboo, dry_shrub)}

if __name__ == '__main__':
    A.BUILD = BUILD
    A.SOURCE = 'tools/pc/build_wilds.py'
    A.main()
