"""The jeweller's own accessories: one set per level (Lv 1, 8, 20 and the
Constantinople sets at Lv 32, 42, 52), each an earring, a necklace and a ring
(Blender, procedural, project-original).

  Lv 1   Caravan Copper   copper hoop with a turquoise bead, a leather cord
                          with a cash coin and wooden beads, a studded copper
                          band with a turquoise
  Lv 8   Silver Lotus     silver lotus earring with a jade drop, a silver chain
                          with a jade disc held in lotus petals, a silver ring
                          with a jade stone in a lotus setting
  Lv 20  Golden Phoenix   gold phoenix-feather earring with a ruby and pearls,
                          a gold and pearl chain with a phoenix medallion, a
                          ruby and three drops, a gold ring with filigree wings
                          round a faceted ruby
  Lv 32  Tidewatch Pearl  a silver wave that curls down to a sea pearl under a
                          smaller pearl; a strand of graded pearls on silver
                          with a great pearl in a ring of waves and a pearl
                          drop; two silver bands crossing like waves, a big
                          pearl in a ribbed shell, an aquamarine on each
                          shoulder
  Lv 42  Porphyry Signet  a gold-framed oval of purple porphyry between two
                          laurel leaves under a gold stud; a gold chain with an
                          oval porphyry medallion in a beaded frame and a
                          laurel wreath; a broad gold signet: an oval of
                          porphyry in a beaded bezel, a gold rosette set into
                          the stone, a ruby on each shoulder
  Lv 52  Sunfire Halo     a citrine in a standing halo of white-gold rays; a
                          white-gold collar with a citrine sun at the breast,
                          long and short rays round it; white gold: a faceted
                          amber sun in a halo of twelve rays, flame leaves up
                          the shoulders

Real sizes (metres): earrings 3-5 cm long, rings 2.2 cm across, necklaces
about 45 cm round. Z is up (Godot +Y). An earring hangs from the origin, a
necklace's pendant hangs at -Y (the front), a ring is centred on the origin
with its band in the X-Z plane and the stone on top (+Z).

Shares the mesh helpers of tools/pc/build_shop_weapons.py.
Run:  blender -b --factory-startup --python tools/pc/build_shop_jewelry.py [-- names]
      add "-- --preview <folder> [names]" to render the approval pictures instead
Output: pc/assets/jewelry/shop/<name>.glb
"""
import bpy, bmesh, math, os, sys, importlib.util
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('sw', os.path.join(HERE, 'build_shop_weapons.py'))
sw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sw)
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'jewelry', 'shop')
TAU = math.tau
mat, obj, circle, loft, tube, sphere, place = sw.mat, sw.obj, sw.circle, sw.loft, sw.tube, sw.sphere, sw.place


# ------------------------------------------------------------------ materials
def M():
    return {
        'copper': mat('Copper', (0.93, 0.52, 0.34), 0.42, 1.0),
        'bronze': mat('Bronze', (0.62, 0.4, 0.2), 0.58, 0.85),
        'silver': mat('Silver', (0.9, 0.91, 0.93), 0.18, 1.0),
        'gold': mat('Gold', (1.0, 0.74, 0.3), 0.22, 1.0),
        'gold_dk': mat('GoldDark', (0.78, 0.5, 0.16), 0.35, 1.0),
        'turq': mat('Turquoise', (0.12, 0.68, 0.64), 0.35, 0.0),
        'jade': mat('Jade', (0.22, 0.62, 0.36), 0.12, 0.0, emit=(0.05, 0.2, 0.1), emit_k=0.6),
        'ruby': mat('Ruby', (0.75, 0.02, 0.07), 0.04, 0.0, emit=(0.5, 0.0, 0.03), emit_k=1.2),
        'pearl': mat('Pearl', (0.96, 0.93, 0.86), 0.22, 0.15),
        'leather': mat('Leather', (0.28, 0.15, 0.07), 0.7, 0.0),
        'wood': mat('Wood', (0.46, 0.27, 0.11), 0.55, 0.0),
        'silk': mat('SilkRed', (0.72, 0.05, 0.08), 0.6, 0.0),
        'aqua': mat('Aquamarine', (0.1, 0.7, 0.72), 0.05, 0.0, emit=(0.02, 0.3, 0.32), emit_k=0.9),
        'porphyry': mat('Porphyry', (0.36, 0.06, 0.42), 0.16, 0.0, emit=(0.12, 0.01, 0.16), emit_k=0.6),
        'whitegold': mat('WhiteGold', (0.97, 0.93, 0.82), 0.16, 1.0),
        'amber': mat('Amber', (1.0, 0.5, 0.06), 0.05, 0.0, emit=(1.0, 0.42, 0.04), emit_k=1.8),
    }


# ------------------------------------------------------------------ shapes
def torus(name, R, r, m, mw=Matrix(), nu=20, nv=8, sx=1.0, flat=1.0, smooth=True):
    """A torus in its local X-Z plane (axis Y), stretched by sx along X; mw
    places it."""
    bm = bmesh.new()
    rings = []
    for i in range(nu):
        a = i / nu * TAU
        c = Vector((math.cos(a) * R * sx, 0, math.sin(a) * R))
        out = Vector((math.cos(a), 0, math.sin(a)))
        rings.append([bm.verts.new(mw @ (c + out * math.cos(b) * r + Vector((0, 1, 0)) * math.sin(b) * r * flat))
                      for b in (k / nv * TAU for k in range(nv))])
    for i in range(nu):
        a, b = rings[i], rings[(i + 1) % nu]
        for k in range(nv):
            j = (k + 1) % nv
            bm.faces.new([a[k], b[k], b[j], a[j]])
    return obj(name, bm, m, smooth)


def gem(name, r, h_top, h_bot, m, loc, sides=8, table=0.55, rot=(0, 0, 0)):
    """A faceted stone: flat table on top, crown, girdle and a pointed pavilion."""
    o = loft(name, [(-h_bot, circle(0.0003, sides)), (0.0, circle(r, sides)),
                    (h_top * 0.45, circle(r * 0.86, sides, a0=math.pi / sides)), (h_top, circle(r * table, sides))], m, False)
    return place(o, loc, rot)


def cabochon(name, r, h, m, loc, sx=1.0, n=14, rot=(0, 0, 0)):
    secs = [(0.0, circle(r, n, sx))]
    for k in range(1, 6):
        t = k / 6
        secs.append((h * math.sin(t * math.pi / 2), circle(r * math.cos(t * math.pi / 2) + 0.0002, n, sx)))
    return place(loft(name, secs, m, True), loc, rot)


def bead(name, r, m, loc, n=10, sz=1.0):
    return sphere(name, r, m, loc, n, sz)


def drop(name, r, length, m, loc, n=12):
    """A teardrop hanging down from loc (point on top)."""
    secs = [(0.0, circle(0.0003, n))]
    for k in range(1, 9):
        t = k / 8
        rad = r * math.sin(t * math.pi * 0.62) ** 1.2 if t < 0.85 else r * math.sin(t * math.pi) * 1.9
        secs.append((-length * t, circle(max(rad, 0.0003), n)))
    secs.append((-length * 1.02, circle(0.0003, n)))
    return place(loft(name, secs, m, True), loc)


def petal(name, length, width, m, base, ang, tilt, thick=0.25):
    """A lotus petal: a pointed, cupped leaf from `base`, leaning out by `tilt`."""
    secs = []
    for k in range(9):
        t = k / 8
        w = width * math.sin(math.pi * min(t * 1.15, 1.0)) ** 0.8 if t < 0.95 else width * 0.08
        secs.append((length * t, [(x * w, (abs(x) ** 2) * w * 0.4 * thick * 4 - w * thick * 0.4 + y * w * thick)
                                  for x, y in circle(1.0, 10, 1.0, 0.25)]))
    o = loft(name, secs, m, True)
    o.rotation_euler = (tilt, 0, ang)
    o.location = base
    return o


def coin(name, r, hole, th, m, mw=Matrix()):
    """A cash coin: a disc with a square hole and a raised rim (X-Z plane)."""
    n = 32
    bm = bmesh.new()

    def sq(a):           # point on the square hole at the same angle
        c, s = math.cos(a), math.sin(a)
        k = hole / max(abs(c), abs(s))
        return c * k, s * k
    outer_f, outer_b, inner_f, inner_b = [], [], [], []
    for i in range(n):
        a = i / n * TAU + math.pi / 4
        outer_f.append(bm.verts.new(mw @ Vector((math.cos(a) * r, -th / 2, math.sin(a) * r))))
        outer_b.append(bm.verts.new(mw @ Vector((math.cos(a) * r, th / 2, math.sin(a) * r))))
        x, z = sq(a)
        inner_f.append(bm.verts.new(mw @ Vector((x, -th / 2, z))))
        inner_b.append(bm.verts.new(mw @ Vector((x, th / 2, z))))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([outer_f[i], outer_f[j], inner_f[j], inner_f[i]])
        bm.faces.new([outer_b[j], outer_b[i], inner_b[i], inner_b[j]])
        bm.faces.new([outer_f[j], outer_f[i], outer_b[i], outer_b[j]])
        bm.faces.new([inner_f[i], inner_f[j], inner_b[j], inner_b[i]])
    return obj(name, bm, m, False)


def frame_at(p, t):
    """A matrix at point p whose local X follows the tangent t (and Y faces out)."""
    t = t.normalized()
    up = Vector((0, 0, 1)) if abs(t.z) < 0.95 else Vector((1, 0, 0))
    y = t.cross(up).normalized()
    z = t.cross(y).normalized()
    return Matrix(((t.x, y.x, z.x, p.x), (t.y, y.y, z.y, p.y), (t.z, y.z, z.z, p.z), (0, 0, 0, 1)))


def necklace_path(n, rx=0.075, ry=0.06, drop_z=0.16, top_z=0.0):
    """Points round the neck: a loop that dips at the front (-Y) to drop_z
    below the back. Returns [(point, tangent)]."""
    pts = []
    for i in range(n):
        a = i / n * TAU
        x = math.sin(a) * rx
        y = -math.cos(a) * ry
        front = (1 + math.cos(a)) / 2                    # 1 at the front, 0 at the back
        z = top_z - drop_z * front ** 1.6
        y -= 0.05 * front ** 2                           # falls forward over the chest
        pts.append(Vector((x, y, z)))
    out = []
    for i in range(n):
        out.append((pts[i], pts[(i + 1) % n] - pts[i - 1]))
    return out


def chain(name, m, n=90, link=0.0042, wire=0.0009, **kw):
    """Alternating oval links along the necklace path."""
    parts = []
    for i, (p, t) in enumerate(necklace_path(n, **kw)):
        mw = frame_at(p, t) @ Matrix.Rotation(math.pi / 2 * (i % 2), 4, 'X')
        parts.append(torus('%s%d' % (name, i), link, wire, m, mw, 10, 5, 1.6))
    return parts


def path_point(frac, **kw):
    pts = necklace_path(400, **kw)
    return pts[int(frac * 400) % 400]


# ------------------------------------------------------------------ Lv 1: Caravan Copper
def earring_1():
    m = M()
    p = []
    p.append(torus('hoop', 0.011, 0.0011, m['copper'], Matrix.Translation((0, 0, -0.011)), 28, 6))
    p.append(bead('bead', 0.0042, m['turq'], (0, 0, -0.0262), 10))
    p.append(bead('cap', 0.0016, m['copper'], (0, 0, -0.0212), 8))
    p.append(bead('tip', 0.0013, m['copper'], (0, 0, -0.0312), 8))
    export('earring_1', p)


def necklace_1():
    m = M()
    pts = [q for q, _ in necklace_path(60)]
    p = [tube('cord', pts + [pts[0]], 0.0014, m['leather'], 6, True, 0.8, False)]
    front, _ = path_point(0.0)
    cc = front + Vector((0, -0.002, -0.017))
    p.append(coin('coin', 0.0135, 0.0042, 0.0016, m['bronze'], Matrix.Translation(cc)))
    # raised outer rim, a rim round the hole and four characters (bars)
    p.append(torus('crim', 0.0128, 0.0009, m['copper'], Matrix.Translation(cc + Vector((0, -0.0007, 0))), 32, 5, 1.0, 0.7))
    p.append(torus('hrim', 0.0056, 0.0006, m['copper'], Matrix.Translation(cc + Vector((0, -0.0007, 0))) @ Matrix.Rotation(math.pi / 4, 4, 'Y'), 4, 4, 1.0, 0.7, False))
    for a in range(4):
        ang = a * math.pi / 2
        d = Vector((math.cos(ang), 0, math.sin(ang))) * 0.0088
        bar = place(loft('ch%d' % a, [(-0.0022, circle(0.00075, 4, 1.0, 0.6)), (0.0022, circle(0.00075, 4, 1.0, 0.6))], m['copper'], False),
                    tuple(cc + d + Vector((0, -0.0009, 0))), (0, ang, 0))
        p.append(bar)
    p.append(torus('bail', 0.003, 0.0008, m['copper'], Matrix.Translation(front + Vector((0, -0.001, -0.0032))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), 12, 5))
    for f in (0.035, 0.07, -0.035, -0.07):
        q, t = path_point(f)
        p.append(bead('wb%.2f' % f, 0.0045 if abs(f) < 0.05 else 0.0036, m['wood'], q, 10))
    for f in (0.1, -0.1):
        q, t = path_point(f)
        p.append(bead('tq%.2f' % f, 0.0032, m['turq'], q, 8))
    export('necklace_1', p)


def ring_1():
    m = M()
    p = []
    # a round band with small copper studs round it
    p.append(torus('band', 0.0098, 0.0016, m['copper'], Matrix(), 32, 8, 1.0, 1.5, True))
    for k in range(10):
        a = k / 10 * TAU + 0.3
        if abs(math.sin(a) - 1.0) < 0.15:
            continue                       # not under the stone
        p.append(sphere('dent%d' % k, 0.001, m['copper'], (math.cos(a) * 0.0112, 0, math.sin(a) * 0.0112), 6, 0.5))
    p.append(loft('seat', [(0.0098, circle(0.0036, 10)), (0.0122, circle(0.0042, 10))], m['copper'], False))
    p.append(cabochon('stone', 0.0034, 0.0024, m['turq'], (0, 0, 0.0121), 1.0, 12))
    export('ring_1', p)


# ------------------------------------------------------------------ Lv 8: Silver Lotus
def lotus(prefix, m, at, r, n=8, tilt=0.65, layers=2):
    out = []
    for L in range(layers):
        for i in range(n):
            a = i / n * TAU + L * math.pi / n
            out.append(petal('%s%d_%d' % (prefix, L, i), r * (1.0 - 0.18 * L), r * 0.42, m, at, a, tilt + 0.35 * L))
    return out


def earring_2():
    m = M()
    p = [tube('hook', [(0, 0.004, 0.006), (0, 0.006, 0.012), (0, 0.0, 0.016), (0, -0.004, 0.012), (0, -0.002, 0.004), (0, 0, 0.0)],
              0.0006, m['silver'], 6, True, 1.0, True)]
    p.append(bead('knot', 0.0014, m['silver'], (0, 0, -0.0012), 8))
    # an upside-down lotus cup the jade drop hangs from
    lo = lotus('lt', m['silver'], Vector((0, 0, -0.0035)), 0.0055, 6, 2.55, 2)
    p += lo
    p.append(drop('jade', 0.0045, 0.016, m['jade'], (0, 0, -0.006), 12))
    p.append(bead('end', 0.0012, m['silver'], (0, 0, -0.0228), 8))
    export('earring_2', p)


def necklace_2():
    m = M()
    p = chain('ch', m['silver'], 84)
    front, _ = path_point(0.0)
    c = front + Vector((0, -0.003, -0.022))
    # jade bi disc (a flat ring) seen from the front: torus in the X-Z plane
    p.append(torus('bi', 0.0105, 0.0042, m['jade'], Matrix.Translation(c), 28, 10, 1.0, 0.55))
    p.append(cabochon('core', 0.0042, 0.0022, m['silver'], tuple(c + Vector((0, -0.001, 0))), 1.0, 12, (math.pi / 2, 0, 0)))
    # silver lotus holding it from below and a bail on top
    lp = lotus('lc', m['silver'], c + Vector((0, 0, -0.0125)), 0.007, 7, 0.95, 1)
    for o in lp:
        o.scale = (1.0, 0.45, 1.0)
    p += lp
    p.append(torus('bail', 0.0035, 0.0009, m['silver'], Matrix.Translation(front + Vector((0, -0.002, -0.0045))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), 14, 6))
    p.append(cyl_(c + Vector((0, 0, 0.0148)), 0.0012, 0.0045, m['silver']))
    for f in (0.12, -0.12):
        q, t = path_point(f)
        p.append(bead('jb%.2f' % f, 0.0034, m['jade'], q, 10))
    export('necklace_2', p)


def cyl_(top, r, h, m):
    return place(loft('stem', [(-h, circle(r, 8)), (0.0, circle(r, 8))], m, True), tuple(top))


def ring_2():
    m = M()
    p = [torus('band', 0.0098, 0.0013, m['silver'], Matrix(), 32, 8, 1.0, 1.3)]
    for s in (-1, 1):               # a twisted shoulder each side of the setting
        p.append(tube('sh%d' % s, [(s * 0.0035, 0, 0.0112), (s * 0.0062, 0.0, 0.0085), (s * 0.0083, 0, 0.005)], [0.0011, 0.0009, 0.0005], m['silver'], 6))
    lp = lotus('lr', m['silver'], Vector((0, 0, 0.0104)), 0.0072, 8, 1.1, 2)
    p += lp
    p.append(cabochon('jade', 0.0040, 0.0034, m['jade'], (0, 0, 0.0118), 1.0, 14))
    export('ring_2', p)


# ------------------------------------------------------------------ Lv 20: Golden Phoenix
def feather(name, length, width, m, base, ang, curl=0.25):
    """A flat feather: a quill with a vane that tapers to a point."""
    pts, rad = [], []
    for k in range(9):
        t = k / 8
        pts.append((base[0] + math.sin(ang + curl * t) * length * t, base[1], base[2] - math.cos(ang + curl * t) * length * t))
        rad.append(max(width * math.sin(math.pi * min(t * 1.1, 1.0)) ** 0.7, 0.0003))
    return tube(name, pts, rad, m, 8, True, 0.22)


def earring_3():
    m = M()
    p = [tube('hook', [(0, 0.004, 0.006), (0, 0.006, 0.012), (0, 0.0, 0.016), (0, -0.004, 0.012), (0, -0.002, 0.004), (0, 0, 0.0)],
              0.0007, m['gold'], 6, True, 1.0, True)]
    p.append(gem('ruby', 0.0036, 0.0016, 0.003, m['ruby'], (0, -0.0004, -0.004), 8, 0.55, (math.pi / 2, 0, 0)))
    p.append(torus('bezel', 0.0037, 0.0007, m['gold'], Matrix.Translation((0, 0, -0.004)), 20, 5))
    # three phoenix feathers fanning down
    for i, a in enumerate((-0.42, 0.0, 0.42)):
        ln = 0.03 if i == 1 else 0.024
        cu = 0.18 * (-1 if a < 0 else (1 if a > 0 else 0))
        p.append(feather('f%d' % i, ln, 0.0036, m['gold'] if i == 1 else m['gold_dk'], (0, 0, -0.0075), a, cu))
        tip = (math.sin(a + cu) * ln, 0, -0.0075 - math.cos(a + cu) * ln)
        p.append(bead('pl%d' % i, 0.0019, m['pearl'], (tip[0], 0, tip[2] - 0.0012), 8))
    export('earring_3', p)


def necklace_3():
    m = M()
    p = chain('ch', m['gold'], 76)
    for i in range(10):              # pearls set along the front half
        f = (i - 4.5) / 4.5 * 0.2
        if abs(f) < 0.035:
            continue
        q, t = path_point(f)
        p.append(bead('pr%d' % i, 0.0034, m['pearl'], q, 10))
    front, _ = path_point(0.0)
    c = front + Vector((0, -0.004, -0.03))
    # phoenix medallion: gold disc, raised rim, spread wings and a big ruby
    p.append(place(loft('disc', [(-0.0015, circle(0.016, 32)), (0.0015, circle(0.016, 32))], m['gold'], True), tuple(c), (math.pi / 2, 0, 0)))
    p.append(torus('rim', 0.0158, 0.0013, m['gold_dk'], Matrix.Translation(c + Vector((0, -0.0016, 0))), 40, 6))
    for s in (-1, 1):
        for k in range(5):
            ang = s * (1.05 + k * 0.28)
            p.append(feather('w%d%d' % (s, k), 0.024 - k * 0.0025, 0.004 - k * 0.0004, m['gold'] if k % 2 == 0 else m['gold_dk'],
                             (c.x + s * 0.004, c.y - 0.0025, c.z + 0.004), ang, -s * 0.5))
    p.append(gem('ruby', 0.0068, 0.0028, 0.0055, m['ruby'], tuple(c + Vector((0, -0.0028, 0))), 10, 0.55, (math.pi / 2, 0, 0)))
    p.append(torus('bezel', 0.0069, 0.0009, m['gold'], Matrix.Translation(c + Vector((0, -0.0025, 0))), 28, 6))
    p.append(torus('bail', 0.004, 0.001, m['gold'], Matrix.Translation(c + Vector((0, 0, 0.019))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), 14, 6))
    # three drops below: a pearl and a small ruby each
    for i, x in enumerate((-0.008, 0.0, 0.008)):
        top = c + Vector((x, 0, -0.016))
        ln = 0.012 if i == 1 else 0.008
        p.append(tube('dc%d' % i, [tuple(top), tuple(top + Vector((0, 0, -ln)))], 0.0005, m['gold'], 5, True, 1.0, True))
        p.append(bead('dp%d' % i, 0.0026, m['pearl'], tuple(top + Vector((0, 0, -ln - 0.0026))), 8))
        p.append(gem('dr%d' % i, 0.0018, 0.0008, 0.0016, m['ruby'], tuple(top + Vector((0, 0, -ln - 0.0068))), 6, 0.5, (math.pi, 0, 0)))
    export('necklace_3', p)


def ring_3():
    m = M()
    p = [torus('band', 0.0098, 0.0015, m['gold'], Matrix(), 32, 8, 1.0, 1.25)]
    p.append(torus('band2', 0.0098, 0.0006, m['gold_dk'], Matrix.Translation((0, 0.0016, 0)), 32, 5))
    p.append(torus('band3', 0.0098, 0.0006, m['gold_dk'], Matrix.Translation((0, -0.0016, 0)), 32, 5))
    # filigree wings: feathers sweeping back over the shoulders
    for s in (-1, 1):
        for k in range(3):
            p.append(feather('w%d%d' % (s, k), 0.0085 - k * 0.0013, 0.0016, m['gold'] if k != 1 else m['gold_dk'],
                             (s * 0.0035, (k - 1) * 0.0011, 0.0118), s * (1.95 + k * 0.17), s * 0.35))
    # crown setting: six prongs round a faceted ruby
    p.append(loft('basket', [(0.0102, circle(0.0028, 12)), (0.0128, circle(0.0046, 12))], m['gold'], True))
    for i in range(6):
        a = i / 6 * TAU
        p.append(tube('pr%d' % i, [(math.cos(a) * 0.0042, math.sin(a) * 0.0042, 0.0122), (math.cos(a) * 0.0049, math.sin(a) * 0.0049, 0.0148)],
                      [0.0006, 0.0004], m['gold'], 5, True, 1.0, True))
    p.append(gem('ruby', 0.0048, 0.0022, 0.0036, m['ruby'], (0, 0, 0.0134), 10))
    export('ring_3', p)


# ------------------------------------------------------------------ Constantinople (rings only)
FLAT = Matrix.Rotation(math.pi / 2, 4, 'X')          # a torus lying flat (axis Z)


def ring_4():
    """Tidewatch Pearl Ring."""
    m = M()
    p = []
    for s in (-1, 1):                     # two bands leaning apart: they cross under the shell and under the finger
        p.append(torus('band%d' % s, 0.0098, 0.0011, m['silver'], Matrix.Rotation(s * 0.2, 4, 'Z'), 36, 8, 1.0, 1.2))
    # the shell: a shallow dish with seven ribs fanning from the hinge
    p.append(cabochon('shell', 0.0062, 0.0016, m['silver'], (0, 0, 0.0102), 1.0, 16))
    hinge = Vector((0, 0.0052, 0.0112))
    for i in range(7):
        a = (i - 3) * 0.36
        tip = Vector((math.sin(a) * 0.0064, 0.0052 - math.cos(a) * 0.0112, 0.0114))
        mid = (hinge + tip) / 2 + Vector((0, 0, 0.0012))
        p.append(tube('rib%d' % i, [tuple(hinge), tuple(mid), tuple(tip)], [0.0005, 0.0007, 0.0004], m['silver'], 5))
    p.append(sphere('hinge', 0.0012, m['silver'], tuple(hinge), 8))
    p.append(sphere('pearl', 0.0052, m['pearl'], (0, -0.0004, 0.0162), 16))
    # five wave crests curl up round the pearl and hold it; a rim of small pearls and aquamarines round the shell
    for i in range(5):
        a = i / 5 * TAU + 0.31
        ca, sa = math.cos(a), math.sin(a)
        p.append(tube('wave%d' % i, [(ca * 0.0058, sa * 0.0058 - 0.0004, 0.0112), (ca * 0.0066, sa * 0.0066 - 0.0004, 0.0146), (ca * 0.0052, sa * 0.0052 - 0.0004, 0.0182),
                                     (ca * 0.0036 - sa * 0.0012, sa * 0.0036 + ca * 0.0012 - 0.0004, 0.0196)], [0.0009, 0.0008, 0.0006, 0.0002], m['silver'], 6))
    for i in range(14):
        a = i / 14 * TAU
        p.append(sphere('rim%d' % i, 0.00085, m['pearl'] if i % 2 else m['aqua'], (math.cos(a) * 0.0068, math.sin(a) * 0.0068, 0.0108), 6))
    for s in (-1, 1):                     # an aquamarine on each shoulder
        p.append(loft('seat%d' % s, [(-0.0006, circle(0.0024, 8)), (0.0004, circle(0.0027, 8))], m['silver'], False))
        place(p[-1], (s * 0.0078, 0, 0.0079), (0, s * 0.78, 0))
        p.append(gem('aqua%d' % s, 0.0023, 0.0014, 0.0014, m['aqua'], (s * 0.0082, 0, 0.0083), 8, 0.5, (0, s * 0.78, 0)))
    export('ring_4', p)


def ring_5():
    """Porphyry Signet Ring."""
    m = M()
    # a broad band, widest under the stone
    p = [torus('band', 0.0098, 0.0014, m['gold'], Matrix(), 36, 8, 1.0, 2.1)]
    p.append(torus('edge1', 0.0099, 0.0005, m['gold_dk'], Matrix.Translation((0, 0.0029, 0)), 36, 5))
    p.append(torus('edge2', 0.0099, 0.0005, m['gold_dk'], Matrix.Translation((0, -0.0029, 0)), 36, 5))
    # the oval table: a stepped bezel, a low porphyry cabochon, a ring of gold grains round it
    p.append(loft('bezel', [(0.0096, circle(0.0058, 20, 1.0, 1.3)), (0.0126, circle(0.0074, 20, 1.0, 1.3)), (0.0134, circle(0.0069, 20, 1.0, 1.3))], m['gold'], False))
    stone = cabochon('stone', 0.0062, 0.002, m['porphyry'], (0, 0, 0.0133), 1.0, 20)
    stone.scale = (1.0, 1.3, 1.0)
    p.append(stone)
    for i in range(28):
        a = i / 28 * TAU
        p.append(sphere('grain%d' % i, 0.00065, m['gold'], (math.cos(a) * 0.0071, math.sin(a) * 0.0092, 0.0133), 6))
    for i in range(4):                    # a ruby at each quarter of the bezel
        a = i / 4 * TAU
        p.append(cabochon('q%d' % i, 0.0013, 0.001, m['ruby'], (math.cos(a) * 0.0079, math.sin(a) * 0.0102, 0.0126), 1.0, 8))
    for s in (-1, 1):                     # laurel leaves climb each shoulder to the bezel
        for k in range(4):
            p.append(feather('lau%d%d' % (s, k), 0.0052 - k * 0.0006, 0.0015, m['gold'] if k % 2 == 0 else m['gold_dk'],
                             (s * (0.0046 + k * 0.0012), (0.0019 if k % 2 else -0.0019), 0.0112 - k * 0.0012), s * (2.0 + k * 0.12), s * 0.32))
    # the seal: a rosette of four leaves and a boss
    for i in range(8):
        a = i / 8 * TAU + math.pi / 8
        k = 1.0 if i % 2 == 0 else 0.62
        p.append(tube('leaf%d' % i, [(0, 0, 0.0153), (math.cos(a) * 0.002 * k, math.sin(a) * 0.0026 * k, 0.0154), (math.cos(a) * 0.0038 * k, math.sin(a) * 0.005 * k, 0.0148)],
                      [0.0003, 0.001, 0.0002], m['gold'], 6, True, 0.45))
    p.append(sphere('boss', 0.0011, m['gold'], (0, 0, 0.0156), 8, 0.7))
    for s in (-1, 1):                     # a ruby on each shoulder, in a collar
        p.append(place(loft('col%d' % s, [(-0.0005, circle(0.0021, 10)), (0.0006, circle(0.0023, 10))], m['gold_dk'], False), (s * 0.0085, 0, 0.0068), (0, s * 0.9, 0)))
        p.append(cabochon('ruby%d' % s, 0.0018, 0.0012, m['ruby'], (s * 0.009, 0, 0.0072), 1.0, 10, (0, s * 0.9, 0)))
    export('ring_5', p)


def ring_6():
    """Sunfire Halo Ring."""
    m = M()
    p = [torus('band', 0.0098, 0.0013, m['whitegold'], Matrix(), 36, 8, 1.0, 1.2)]
    p.append(torus('thread', 0.0109, 0.0005, m['gold'], Matrix(), 36, 5))            # a gold thread round the middle
    top = 0.0142
    # the sun: a large faceted amber in six claws, two halos round it, sixteen rays (every other one long)
    p.append(loft('cup', [(0.0102, circle(0.003, 12)), (top - 0.0006, circle(0.0052, 12))], m['whitegold'], True))
    p.append(gem('sun', 0.0054, 0.0029, 0.0036, m['amber'], (0, 0, top), 12, 0.5))
    for i in range(6):
        a = i / 6 * TAU + 0.26
        p.append(tube('claw%d' % i, [(math.cos(a) * 0.0047, math.sin(a) * 0.0047, top - 0.0012), (math.cos(a) * 0.0056, math.sin(a) * 0.0056, top + 0.0014)],
                      [0.0006, 0.0003], m['gold'], 5))
    p.append(torus('halo', 0.0074, 0.0007, m['gold'], Matrix.Translation((0, 0, top)) @ FLAT, 28, 6))
    p.append(torus('halo2', 0.0092, 0.0004, m['whitegold'], Matrix.Translation((0, 0, top - 0.0002)) @ FLAT, 28, 5))
    for i in range(16):
        a = i / 16 * TAU
        r1 = 0.0128 if i % 2 == 0 else 0.0104
        p.append(tube('ray%d' % i, [(math.cos(a) * 0.0074, math.sin(a) * 0.0074, top), (math.cos(a) * r1, math.sin(a) * r1, top - 0.0004)],
                      [0.0008, 0.00012], m['gold'] if i % 2 == 0 else m['whitegold'], 5, True, 0.6))
    for s in (-1, 1):                     # a wing of four feathers on each shoulder, a small amber at its root
        for k in range(4):
            p.append(feather('fl%d%d' % (s, k), 0.0086 - k * 0.0013, 0.0015, m['gold'] if k % 2 == 0 else m['whitegold'],
                             (s * 0.0042, (k - 1.5) * 0.0011, 0.0114), s * (2.0 + k * 0.13), s * 0.3))
        p.append(gem('amb%d' % s, 0.0015, 0.001, 0.001, m['amber'], (s * 0.0088, 0, 0.0074), 8, 0.5, (0, s * 0.85, 0)))
    export('ring_6', p)


# ------------------------------------------------------------------ Constantinople earrings and necklaces
FRONT = (math.pi / 2, 0, 0)                          # a stone turned to face the front (-Y)


def MC():
    """M() and the citrine of the Sunfire pieces."""
    m = M()
    m['citrine'] = mat('Citrine', (1.0, 0.82, 0.3), 0.08, 0.0, emit=(0.9, 0.6, 0.1), emit_k=0.4)
    return m


def hook(m):
    """The ear wire of tiers 2 and 3: up from the origin, over and down behind."""
    return tube('hook', [(0, 0.004, 0.006), (0, 0.006, 0.012), (0, 0.0, 0.016), (0, -0.004, 0.012), (0, -0.002, 0.004), (0, 0, 0.0)],
                0.0007, m, 6, True, 1.0, True)


def leaf(name, pts, width, m, n=6, flat=0.3):
    """A flat pointed leaf along 3D points (its face in the plane of the bend)."""
    P = sw.cr(pts, 3)
    k = len(P) - 1
    rad = [max(width * math.sin(math.pi * (0.08 + 0.92 * i / k)) ** 0.8, 0.00025) for i in range(k + 1)]
    return tube(name, P, rad, m, n, True, flat)


def ray(name, c, a, r0, r1, wid, m, flat=0.5, n=5):
    """A sun ray in the X-Z plane through c: from r0 out to a point at r1, at angle a."""
    ca, sa = math.cos(a), math.sin(a)
    return tube(name, [(c[0] + ca * r, c[1], c[2] + sa * r) for r in (r0, r0 + (r1 - r0) * 0.3, r1)], [wid * 0.75, wid, 0.00015], m, n, True, flat)


def path_even(k, f0=0.5):
    """k places evenly spaced by length round the necklace path, the first f0
    of a spacing from the front: [(point, tangent, frontness 1..0)]."""
    pts = necklace_path(400)
    acc = [0.0]
    for i in range(400):
        acc.append(acc[-1] + (pts[(i + 1) % 400][0] - pts[i][0]).length)
    out, j = [], 0
    for i in range(k):
        d = (i + f0) / k * acc[-1]
        while acc[j + 1] < d:
            j += 1
        out.append((pts[j][0], pts[j][1], (1 + math.cos(j / 400 * TAU)) / 2))
    return out


def chain_lt(name, m, n=64, link=0.005, wire=0.001):
    """chain() with fewer faces a link, for the pieces that spend them on the pendant."""
    parts = []
    for i, (p, t) in enumerate(necklace_path(n)):
        mw = frame_at(p, t) @ Matrix.Rotation(math.pi / 2 * (i % 2), 4, 'X')
        parts.append(torus('%s%d' % (name, i), link, wire, m, mw, 8, 4, 1.6))
    return parts


def band(name, path, half, m, n=8, flat=0.28):
    """A closed ribbon along [(point, tangent)], `half` its half height at each
    point: it lies flat against the body (thin across the way out from the neck)."""
    bm = bmesh.new()
    rings = []
    for (q, t), r in zip(path, half):
        f = frame_at(q, t)
        out, dn = Vector((f[0][1], f[1][1], f[2][1])), Vector((f[0][2], f[1][2], f[2][2]))
        rings.append([bm.verts.new(q + dn * math.cos(b) * r + out * math.sin(b) * r * flat) for b in (k / n * TAU for k in range(n))])
    for i in range(len(rings)):
        a, b = rings[i], rings[(i + 1) % len(rings)]
        for k in range(n):
            j = (k + 1) % n
            bm.faces.new([a[k], a[j], b[j], b[k]])
    return obj(name, bm, m, True)


def on_path(o, frac, lift=0.0, hang=False):
    """Put o on the necklace path at frac, `lift` out from the neck: its local
    Z faces out (a stone), or with hang its local Z points down the chest and
    its local Y out (something that hangs from the chain)."""
    q, t = path_point(frac)
    if hang:
        o.matrix_world = frame_at(q, t) @ Matrix.Translation((0, lift, 0))
    else:
        o.matrix_world = frame_at(q, t) @ Matrix.Rotation(-math.pi / 2, 4, 'X') @ Matrix.Translation((0, 0, lift))
    return o


def earring_4():
    """Tidewatch Pearl Drops: a silver wave that curls down to a sea pearl, a
    smaller pearl above it."""
    m = MC()
    sv = m['silver']
    p = [hook(sv)]
    p.append(bead('knot', 0.0013, sv, (0, 0, -0.0012), 8))
    p.append(bead('pearl2', 0.0028, m['pearl'], (0, 0, -0.0048), 10))
    p.append(bead('cap', 0.0013, sv, (0, 0, -0.0079), 8))
    PZ, PR = -0.035, 0.0058
    # the wave: a swell to one side, back under the stud, then round under the pearl and over it as the curl
    w = [(0, -0.0079), (0.0034, -0.0112), (0.0052, -0.0158), (0.0036, -0.0208), (-0.0015, -0.0248), (-0.0054, -0.0288)]
    for a in (184, 216, 250, 284, 318, 352, 386, 418, 446):
        r = PR + 0.0009
        w.append((math.cos(math.radians(a)) * r, PZ + math.sin(math.radians(a)) * r))
    P = sw.cr([(x, 0, z) for x, z in w], 3)
    k = len(P) - 1
    rad = [(0.0009 + 0.0005 * math.sin(math.pi * i / k)) * min(1.0, (k - i) / (k * 0.14) + 0.25) for i in range(k + 1)]
    p.append(tube('wave', P, rad, sv, 6, True, 0.7))
    # a second, finer crest inside the swell and foam beads along it
    p.append(tube('crest', sw.cr([(0.003, -0.0004, -0.0112), (0.0024, -0.0004, -0.0152), (0.001, -0.0004, -0.019), (-0.0018, -0.0004, -0.0226), (-0.0046, -0.0004, -0.0276)], 3),
                  [0.0003, 0.0005, 0.0006, 0.0006, 0.0006, 0.0006, 0.0006, 0.0006, 0.0006, 0.0005, 0.0004, 0.0003, 0.0002], sv, 5))
    p.append(cabochon('aq1', 0.0015, 0.0011, m['aqua'], (0.0048, -0.0007, -0.0158), 1.0, 8, FRONT))
    p.append(cabochon('aq2', 0.0012, 0.0009, m['aqua'], (-0.0036, -0.0007, -0.0268), 1.0, 8, FRONT))
    p.append(sphere('pearl', PR, m['pearl'], (0, 0, PZ), 14))
    p.append(drop('aqd', 0.0021, 0.0066, m['aqua'], (0, 0, PZ - PR - 0.0015), 8))
    export('earring_4', p)


def earring_5():
    """Porphyry Laurel Earrings: a gold-framed oval of purple porphyry between
    two laurel leaves, a small gold stud above."""
    m = MC()
    g, gd = m['gold'], m['gold_dk']
    p = [hook(g)]
    p.append(bead('knot', 0.0013, g, (0, 0, -0.0009), 8))
    p.append(cabochon('stud', 0.003, 0.0019, g, (0, -0.0003, -0.0036), 1.0, 10, FRONT))
    p.append(torus('studrim', 0.003, 0.0006, gd, Matrix.Translation((0, -0.0003, -0.0036)), 16, 5))
    p.append(torus('link', 0.0016, 0.0005, g, Matrix.Translation((0, 0, -0.0083)), 10, 5))
    CZ, A, B = -0.0195, 0.0058, 0.0085
    stone = cabochon('stone', 0.0052, 0.0022, m['porphyry'], (0, -0.0002, CZ), 1.0, 16, FRONT)
    stone.scale = (1.0, 0.0079 / 0.0052, 1.0)
    p.append(stone)
    p.append(torus('frame', B, 0.0009, g, Matrix.Translation((0, -0.0004, CZ)), 28, 6, A / B))
    for i in range(18):                   # gold grains round the frame
        a = (i + 0.5) / 18 * TAU
        p.append(sphere('grain%d' % i, 0.0007, g, (math.cos(a) * (A + 0.0012), -0.0006, CZ + math.sin(a) * (B + 0.0012)), 6))
    for s in (-1, 1):                     # a laurel leaf up each side, a vein down its middle
        pts = [(s * 0.0008, 0.0006, CZ - 0.0114), (s * 0.0072, 0.0006, CZ - 0.008), (s * 0.0104, 0.0006, CZ - 0.001), (s * 0.0102, 0.0006, CZ + 0.006), (s * 0.0084, 0.0006, CZ + 0.012)]
        p.append(leaf('leaf%d' % s, pts, 0.0035, g, 6, 0.26))
        p.append(tube('vein%d' % s, sw.cr([(x, -0.0006, z) for x, _, z in pts[:4]] + [(s * 0.0088, -0.0004, CZ + 0.0104)], 2), 0.00045, gd, 4))
        for k in range(4):                # side veins, slanting to the tip
            x, z = (0.0088, 0.0102, 0.0104, 0.0098)[k], CZ - 0.0052 + 0.0036 * k
            for d in (-1, 1):
                p.append(tube('sv%d%d%d' % (s, k, d), [(s * x, -0.0005, z), (s * (x + d * 0.0019), -0.0002, z + 0.0019)], [0.0003, 0.00015], gd, 4))
    p.append(cabochon('ruby', 0.002, 0.0014, m['ruby'], (0, -0.0006, CZ - 0.0112), 1.0, 10, FRONT))
    p.append(torus('collar', 0.0021, 0.0006, g, Matrix.Translation((0, -0.0004, CZ - 0.0112)), 14, 5))
    p.append(drop('pd', 0.0023, 0.0085, m['porphyry'], (0, 0, CZ - 0.013), 10))
    p.append(bead('tip', 0.001, g, (0, 0, CZ - 0.0222), 6))
    export('earring_5', p)


def earring_6():
    """Sunfire Halo Earrings: a citrine in a standing halo of white-gold sun
    rays."""
    m = MC()
    wg, g, cit = m['whitegold'], m['gold'], m['citrine']
    p = [hook(wg)]
    p.append(bead('knot', 0.0013, wg, (0, 0, -0.0009), 8))
    p.append(gem('stud', 0.0025, 0.0012, 0.0016, cit, (0, -0.0006, -0.0037), 8, 0.55, FRONT))
    p.append(torus('studrim', 0.0026, 0.0006, wg, Matrix.Translation((0, -0.0004, -0.0037)), 16, 5))
    C = (0, 0, -0.0238)
    p.append(gem('sun', 0.0054, 0.0024, 0.003, cit, (0, -0.0006, C[2]), 10, 0.55, FRONT))
    p.append(torus('bezel', 0.0056, 0.0009, g, Matrix.Translation((0, -0.0004, C[2])), 22, 6))
    p.append(torus('halo', 0.0092, 0.0006, wg, Matrix.Translation(C), 28, 5))
    for i in range(12):                   # long and short rays; the one that stands on the stud and the one below are longest
        a = math.pi / 2 + i / 12 * TAU
        r1 = 0.0178 if i == 0 else (0.0205 if i == 6 else (0.0148 if i % 2 == 0 else 0.0122))
        p.append(ray('ray%d' % i, C, a, 0.0058, r1, 0.0015 if i % 2 == 0 else 0.0011, wg if i % 2 == 0 else g))
    for i in range(4):                    # a citrine where each slanting long ray crosses the halo
        a = math.radians((30, 150, 210, 330)[i])
        p.append(cabochon('hc%d' % i, 0.0011, 0.0009, cit, (math.cos(a) * 0.0092, -0.0005, C[2] + math.sin(a) * 0.0092), 1.0, 6, FRONT))
    p.append(drop('tipdrop', 0.0017, 0.0052, cit, (0, 0, C[2] - 0.0186), 8))
    export('earring_6', p)


def necklace_4():
    """Tidewatch Pearl Strand: sea pearls on a silver wire, a great pearl in a
    ring of waves at the breast and a pearl drop below."""
    m = MC()
    sv, pearl, aqua = m['silver'], m['pearl'], m['aqua']
    pts = [q for q, _ in necklace_path(60)]
    p = [tube('wire', pts + [pts[0]], 0.0008, sv, 5, True, 1.0, False)]
    K = 48
    for i, (q, t, f) in enumerate(path_even(K)):     # graded pearls, the largest at the front; an aquamarine in every sixth place
        j = min(i, K - 1 - i)
        if j % 6 == 3 and f > 0.2:
            p.append(bead('aq%d' % i, 0.0026 + 0.0012 * f, aqua, q, 7))
        else:
            p.append(bead('pr%d' % i, 0.0029 + 0.002 * f, pearl, q, 7 if f > 0.62 else (6 if f > 0.2 else 5)))
    front, _ = path_point(0.0)
    c = front + Vector((0, -0.004, -0.0275))
    R = 0.0108
    p.append(torus('bail', 0.0036, 0.0009, sv, Matrix.Translation(front + Vector((0, -0.002, -0.0046))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), 12, 5))
    p.append(cyl_(c + Vector((0, -0.002, 0.0195)), 0.0011, 0.0088, sv))
    # a shallow silver dish behind the great pearl, the ring round it
    p.append(place(loft('dish', [(-0.003, circle(0.006, 16)), (-0.0012, circle(0.0102, 16)), (0.0024, circle(0.011, 16))], sv, True), tuple(c), FRONT))
    gp = sphere('great', 0.0088, pearl, tuple(c + Vector((0, -0.0036, 0))), 14)
    gp.scale = (1.0, 0.75, 1.0)
    p.append(gp)
    p.append(torus('ring', R, 0.0012, sv, Matrix.Translation(c + Vector((0, -0.003, 0))), 28, 6))
    for s in (-1, 1):                     # three wave crests a side, breaking upward from the foot to the top
        for i in range(3):
            a0 = math.radians(-70 + 52 * i)
            crest = []
            for dr, da in ((0.0, 0.0), (0.0032, 0.1), (0.0058, 0.3), (0.0066, 0.52), (0.0052, 0.7), (0.0034, 0.68), (0.003, 0.54)):
                a = a0 + da
                crest.append((c.x + s * math.cos(a) * (R + dr), c.y - 0.003, c.z + math.sin(a) * (R + dr)))
            P = sw.cr(crest, 2)
            p.append(tube('crest%d%d' % (s, i), P, [0.0014 - 0.0011 * (k / (len(P) - 1)) ** 1.3 for k in range(len(P))], sv, 5, True, 0.8))
            for k, da in enumerate((16, 36)):
                a = a0 + math.radians(da)
                p.append(cabochon('aqr%d%d%d' % (s, i, k), 0.0013 if k else 0.0011, 0.001, aqua, (c.x + s * math.cos(a) * R, c.y - 0.004, c.z + math.sin(a) * R), 1.0, 6, FRONT))
    # the drop: a pearl on a silver cap under the ring
    top = c + Vector((0, -0.003, -R - 0.0006))
    p.append(torus('dlink', 0.0015, 0.0005, sv, Matrix.Translation(top + Vector((0, 0, -0.0012))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), 8, 4))
    p.append(bead('dcap', 0.0016, sv, tuple(top + Vector((0, 0, -0.0034))), 8))
    p.append(drop('pdrop', 0.0043, 0.014, pearl, tuple(top + Vector((0, 0, -0.004))), 10))
    export('necklace_4', p)


def necklace_5():
    """Porphyry Laurel Pendant: a gold chain with an oval porphyry medallion
    in a beaded frame and a laurel wreath."""
    m = MC()
    g, gd, por = m['gold'], m['gold_dk'], m['porphyry']
    p = chain_lt('ch', g, 62)
    for f in (0.075, 0.14, -0.075, -0.14):           # porphyry beads between gold caps along the front of the chain
        q, t = path_point(f)
        p.append(bead('pb%.3f' % f, 0.0036 if abs(f) < 0.1 else 0.003, por, q, 7))
    front, _ = path_point(0.0)
    c = front + Vector((0, -0.004, -0.031))
    A, B = 0.0102, 0.0134
    stone = cabochon('stone', 0.0096, 0.003, por, tuple(c + Vector((0, -0.0004, 0))), 1.0, 20, FRONT)
    stone.scale = (1.0, 0.0128 / 0.0096, 1.0)
    p.append(stone)
    p.append(torus('frame', B, 0.0011, g, Matrix.Translation(c + Vector((0, -0.0008, 0))), 28, 5, A / B))
    for i in range(24):                   # the beaded frame
        a = (i + 0.5) / 24 * TAU
        p.append(sphere('grain%d' % i, 0.0009, g, (c.x + math.cos(a) * (A + 0.0017), c.y - 0.001, c.z + math.sin(a) * (B + 0.0017)), 4))
    # the wreath: a branch up each side from the tie at the foot, seven leaves on each
    WA, WB = A + 0.006, B + 0.006
    for s in (-1, 1):
        stem = []
        for i in range(9):
            a = math.radians(-88 + 152 * i / 8)
            stem.append((c.x + s * math.cos(a) * WA, c.y + 0.0002, c.z + math.sin(a) * WB))
        p.append(tube('stem%d' % s, stem, 0.00055, gd, 4))
        for i in range(7):
            a = math.radians(-78 + 21 * i)
            b = Vector((s * math.cos(a) * WA, 0, math.sin(a) * WB))
            t = Vector((-s * math.sin(a) * WA, 0, math.cos(a) * WB)).normalized()
            o = Vector((s * math.cos(a), 0, math.sin(a)))
            side = 1 if i % 2 == 0 else -0.2       # leaves lean out and, every other one, in over the frame
            ln = 0.0092 - 0.0004 * i
            tip = b + t * ln * 0.86 + o * ln * 0.5 * side
            mid = b + t * ln * 0.45 + o * ln * 0.34 * side
            y = c.y - (0.0002 if side > 0 else 0.0016)
            p.append(leaf('lf%d%d' % (s, i), [(c.x + b.x, y, c.z + b.z), (c.x + mid.x, y, c.z + mid.z), (c.x + tip.x, y, c.z + tip.z)],
                          0.0024, g if i % 2 == 0 else gd, 5, 0.32))
    foot = c + Vector((0, -0.0012, -WB))
    p.append(cabochon('ruby', 0.0023, 0.0016, m['ruby'], tuple(foot), 1.0, 10, FRONT))
    p.append(torus('tie', 0.0025, 0.0007, g, Matrix.Translation(foot + Vector((0, 0.0003, 0))), 14, 5))
    p.append(drop('pd', 0.003, 0.0105, por, tuple(c + Vector((0, 0, -WB - 0.0022))), 10))
    p.append(bead('tip', 0.0012, g, tuple(c + Vector((0, 0, -WB - 0.0136))), 6))
    # bail and its collar on top of the frame
    p.append(torus('bail', 0.0042, 0.001, g, Matrix.Translation(front + Vector((0, -0.002, -0.0052))) @ Matrix.Rotation(math.pi / 2, 4, 'Z'), 12, 5))
    p.append(cyl_(c + Vector((0, -0.0006, 0.0218)), 0.0013, 0.0078, g))
    p.append(bead('bcol', 0.0021, gd, tuple(c + Vector((0, -0.0008, B + 0.0016))), 8))
    export('necklace_5', p)


def necklace_6():
    """Sunfire Halo Collar: a white-gold collar with a citrine sun at the
    breast, long and short rays round it."""
    m = MC()
    wg, g, cit = m['whitegold'], m['gold'], m['citrine']
    N = 72
    pp = necklace_path(N)
    half = [0.0022 + 0.003 * ((1 + math.cos(i / N * TAU)) / 2) ** 1.5 for i in range(N)]    # broad at the breast, slim behind the neck
    p = [band('band', pp, half, wg, 8, 0.28)]
    p.append(band('thread', pp, [h * 0.28 + 0.0004 for h in half], g, 5, 1.0))               # a gold thread round the middle
    for k, f in enumerate((0.034, 0.058, 0.082, 0.106, 0.13)):      # rays hang from the collar, long and short by turns
        for s in (-1, 1):
            hb = 0.0022 + 0.003 * ((1 + math.cos(f * TAU)) / 2) ** 1.5
            ln = (0.0115, 0.0065, 0.0095, 0.0055, 0.0075)[k]
            o = tube('hr%d%d' % (s, k), [(0, 0, hb * 0.7), (0, 0, hb + ln * 0.35), (0, 0, hb + ln)], [0.0011, 0.0015, 0.00015], wg if k % 2 == 0 else g, 5, True, 0.5)
            p.append(on_path(o, s * f, 0.0004, True))
            if k % 2 == 1:                # a citrine on the collar over each short ray
                p.append(on_path(cabochon('cc%d%d' % (s, k), 0.0022, 0.0015, cit, (0, 0, 0), 1.0, 8), s * f, hb * 0.28))
                p.append(on_path(torus('ccr%d%d' % (s, k), 0.0023, 0.0005, g, FLAT, 12, 4), s * f, hb * 0.28 + 0.0002))
    front, _ = path_point(0.0)
    c = front + Vector((0, -0.003, -0.0285))
    # the sun: a faceted citrine in a gold bezel, a halo, sixteen rays
    p.append(gem('sun', 0.0086, 0.0032, 0.0042, cit, tuple(c + Vector((0, -0.0008, 0))), 12, 0.55, FRONT))
    p.append(torus('bezel', 0.0089, 0.0012, g, Matrix.Translation(c + Vector((0, -0.0006, 0))), 24, 6))
    p.append(torus('halo', 0.0135, 0.0008, wg, Matrix.Translation(c), 32, 5))
    for i in range(16):
        a = math.pi / 2 + i / 16 * TAU
        r1 = 0.0238 if i == 0 else (0.03 if i == 8 else (0.0215 if i % 2 == 0 else 0.0168))
        p.append(ray('ray%d' % i, c, a, 0.0092, r1, 0.002 if i % 2 == 0 else 0.0014, wg if i % 2 == 0 else g))
    for i in range(8):                    # small citrines on the halo between the long rays
        a = math.pi / 2 + (i * 2 + 1) / 16 * TAU
        p.append(cabochon('hc%d' % i, 0.0013, 0.001, cit, (c.x + math.cos(a) * 0.0135, c.y - 0.0007, c.z + math.sin(a) * 0.0135), 1.0, 6, FRONT))
    # the yoke that carries the sun: a boss on the collar and an arm to each side of the halo
    p.append(bead('boss', 0.0028, g, tuple(front + Vector((0, -0.0022, -0.0046))), 8))
    for s in (-1, 1):
        q, t = path_point(s * 0.022)
        p.append(tube('arm%d' % s, [tuple(q + Vector((0, -0.0016, -0.003))), tuple(c + Vector((s * 0.0118, -0.0004, 0.0142))), tuple(c + Vector((s * 0.0098, 0, 0.0096)))],
                      [0.0011, 0.001, 0.0008], wg, 5))
    p.append(drop('sdrop', 0.0024, 0.0075, cit, tuple(c + Vector((0, 0, -0.0272))), 8))
    export('necklace_6', p)


# ------------------------------------------------------------------ export
def export(name, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    if PREVIEW is not None:
        PREVIEW.append(o)
        return
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', use_selection=True, export_yup=True)
    co = [v.co for v in o.data.vertices]
    o.data.calc_loop_triangles()
    print('JEWEL', name, len(o.data.loop_triangles), 'tris', 'size', [round(max(c[i] for c in co) - min(c[i] for c in co), 3) for i in range(3)])
    bpy.data.objects.remove(o, do_unlink=True)


BUILD = {
    'earring_1': earring_1, 'necklace_1': necklace_1, 'ring_1': ring_1,
    'earring_2': earring_2, 'necklace_2': necklace_2, 'ring_2': ring_2,
    'earring_3': earring_3, 'necklace_3': necklace_3, 'ring_3': ring_3,
    'ring_4': ring_4, 'ring_5': ring_5, 'ring_6': ring_6,
    # after the pieces above, so a full run still builds those exactly as before
    'earring_4': earring_4, 'necklace_4': necklace_4,
    'earring_5': earring_5, 'necklace_5': necklace_5,
    'earring_6': earring_6, 'necklace_6': necklace_6,
}
SETS = ['Lv 1  Caravan Copper', 'Lv 8  Silver Lotus', 'Lv 20  Golden Phoenix']
PREVIEW = None
ONLY = []


def _bbox(o):
    co = [o.matrix_world @ v.co for v in o.data.vertices]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    return lo, hi


def preview(folder):
    """Approval renders: one picture per piece (its own framing) and a close
    view of each necklace's pendant, in `folder`. tools/pc/jewelry_sheet.py
    puts them on one sheet."""
    global PREVIEW
    sw.reset()
    PREVIEW = []
    for k in (ONLY or BUILD):
        BUILD[k]()
    sc = bpy.context.scene
    bg = mat('Back', (0.06, 0.05, 0.045), 0.85)
    bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0.3, 0), rotation=(math.pi / 2, 0, 0))
    back = bpy.context.active_object
    back.data.materials.append(bg)
    w = bpy.data.worlds.new('W')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.4, 0.38, 0.35, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.5
    sc.world = w
    for loc, e, col in (((-1.2, -3, 1.6), 260, (1, 0.95, 0.88)), ((2, -2.4, 0.3), 140, (0.8, 0.88, 1.0)), ((0.3, -1.5, -2.5), 70, (1, 0.9, 0.8))):
        bpy.ops.object.light_add(type='AREA', location=loc)
        L = bpy.context.active_object
        L.data.energy = e
        L.data.size = 2.5
        L.data.color = col
        L.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.camera_add(location=(0, -3, 0), rotation=(math.pi / 2, 0, 0))
    cam = bpy.context.active_object
    cam.data.type = 'ORTHO'
    sc.camera = cam
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.render.resolution_x = 600
    sc.render.resolution_y = 600
    sc.view_settings.view_transform = 'Standard'
    os.makedirs(folder, exist_ok=True)
    shots = []
    for o in PREVIEW:
        if o.name.startswith('ring'):
            o.rotation_euler = (math.radians(42), 0, math.radians(-28))
        elif o.name.startswith('necklace'):
            o.rotation_euler = (math.radians(-22), 0, 0)
        bpy.context.view_layer.update()
        lo, hi = _bbox(o)
        shots.append((o, o.name, (lo + hi) / 2, max(hi.x - lo.x, hi.z - lo.z) * 1.15))
        if o.name.startswith('necklace'):
            # the pendant: the lowest 4.5 cm of the front
            shots.append((o, o.name + '_pendant', Vector(((lo.x + hi.x) / 2, 0, lo.z + 0.024)), 0.052))
    for o in PREVIEW:
        o.hide_render = True
    for o, name, c, size in shots:
        o.hide_render = False
        back.location = (c.x, 0.3, c.z)
        back.scale = (size, size, size)
        cam.location = (c.x, -3, c.z)
        cam.data.ortho_scale = size
        cam.data.clip_end = 10
        sc.render.filepath = os.path.join(folder, name + '.png')
        bpy.ops.render.render(write_still=True)
        o.hide_render = True
    print('PREVIEW', folder)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if '--preview' in args:
        ONLY = args[args.index('--preview') + 2:]          # optional: only these pieces
        preview(os.path.abspath(args[args.index('--preview') + 1]))
    else:
        want = args or list(BUILD)
        sw.reset()
        for k in want:
            BUILD[k]()
