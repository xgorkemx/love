"""Constantinople, rebuilt: project-original models of an Ottoman city, made
to read as real buildings rather than blocks.

What makes them read as real:
  - curved things are smooth: domes, drums, cones and columns are shaded
    smooth (sharp edges are kept where a curve meets a flat face), with
    enough segments that the silhouettes are round;
  - nothing is a flat painted hole: windows and doors are built proud of
    the wall (stone or timber frames, sills, lintels, hoods, iron grilles,
    sashes and glazing bars, wooden lattices, shutters), so they cast
    shadows; arcades, porticoes and gates are real open arches (piers,
    spandrels and soffits, two-centred pointed arches);
  - masonry is coursed: limestone ashlar with brick bands, quoins, string
    courses and cornices; lead domes have their seams (ribs) and finials;
  - roofs carry their tiles the right way (rows along the eaves), with
    ridge and hip tiles, broad eaves with soffits, chimneys;
  - timber houses (konak) have a rubble-stone ground floor, jettied upper
    floors on brackets, painted weatherboarding with white trim, bay
    windows (cumba) on angled braces.

Models
  walls:     land_wall, tower_sq, tower_oct, outer_wall, outer_tower,
             great_gate (three arches between marble towers),
             side_gate (one arch between octagonal towers)
  worship:   grand_mosque (with court, şadırvan, four minarets),
             small_mosque, graves
  city:      bazaar (domed hall), shop_row (arasta), han (two-storey
             caravanserai round a court), hammam, round_tower,
             palace_gate, cesme (square fountain kiosk), obelisk,
             konak_1 .. konak_8 (timber houses), bazaar_stall, oil_lamp,
             cypress
  ravine:    brazier, hanging_cage, ravine_post

Same pipeline as build_architecture.py: real-world UVs, material slots named
after the PBR sets or flat colours, box colliders into architecture.json.

Run: blender -b --factory-startup --python tools/pc/build_ottoman.py [-- names]
"""
import bpy, math, os, sys, random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as A
from build_architecture import beam
from mathutils import Vector

TAU = 2 * math.pi

A.FLAT.update({            # linear colours (glTF base colours are linear)
    'lead': ((0.075, 0.085, 0.095), 0.45, 0.5),
    'leadrib': ((0.11, 0.12, 0.13), 0.4, 0.55),
    'tileblue': ((0.02, 0.1, 0.38), 0.22, 0.0),
    'tileturq': ((0.02, 0.28, 0.3), 0.22, 0.0),
    'cypress': ((0.01, 0.04, 0.018), 0.85, 0.0),
    'cypressbark': ((0.09, 0.05, 0.03), 0.9, 0.0),
    'water': ((0.03, 0.08, 0.09), 0.08, 0.0),
    'awning': ((0.45, 0.06, 0.05), 0.85, 0.0),
    'awningb': ((0.7, 0.62, 0.42), 0.85, 0.0),
    'carpet': ((0.32, 0.04, 0.05), 0.9, 0.0),
    'carpetb': ((0.05, 0.12, 0.3), 0.9, 0.0),
    'trim': ((0.78, 0.76, 0.68), 0.7, 0.0),
    'pane': ((0.02, 0.026, 0.03), 0.12, 0.3),
    'gild': ((0.8, 0.6, 0.22), 0.3, 1.0),
})


# ------------------------------------------------------------------ builder
class OB(A.B):
    """The shared builder, plus smooth shading for curved surfaces."""

    def __init__(self):
        super().__init__()
        self.smooth = False

    def face(self, pts, m, uvs=None):
        f = super().face(pts, m, uvs)
        f.smooth = self.smooth
        return f

    class _Smooth:
        def __init__(s, b):
            s.b = b

        def __enter__(s):
            s.old = s.b.smooth
            s.b.smooth = True

        def __exit__(s, *a):
            s.b.smooth = s.old

    def smoothed(self):
        return OB._Smooth(self)


_orient0 = A.orient


def _orient(bm):
    """Weld and orient as before, then keep hard edges hard: an edge is sharp
    unless both its faces are smooth and meet at a shallow angle."""
    _orient0(bm)
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) != 2:
            e.smooth = False
            continue
        f1, f2 = lf
        e.smooth = bool(f1.smooth and f2.smooth and f1.normal.angle(f2.normal, 0.0) < 0.8)


A.orient = _orient
A.B = OB


def uvface(b, pts, m):
    """A face whose texture runs along its first edge (u) and across it (v):
    roof tiles in rows along the eaves, boards along a wall."""
    p0, p1 = Vector(pts[0]), Vector(pts[1])
    e = (p1 - p0).normalized()
    n = (Vector(pts[1]) - p0).cross(Vector(pts[2]) - p0)
    if n.length < 1e-9 and len(pts) > 3:
        n = (Vector(pts[2]) - p0).cross(Vector(pts[3]) - p0)
    s = n.normalized().cross(e).normalized()
    uv = [((Vector(p) - p0).dot(e), (Vector(p) - p0).dot(s)) for p in pts]
    return b.face(pts, m, uv)


def ring(cx, cy, z, r, n, a0=0.0):
    return [(cx + math.cos(a0 + i / n * TAU) * r, cy + math.sin(a0 + i / n * TAU) * r, z) for i in range(n)]


def band(b, lo, hi, m, close=True):
    n = len(lo)
    circ = 0.0
    for i in (range(n) if close else range(n - 1)):
        j = (i + 1) % n
        a, c = lo[i], lo[j]
        seg = math.dist(a[:2], c[:2])
        b.face([a, c, hi[j], hi[i]], m, [(circ, a[2]), (circ + seg, c[2]), (circ + seg, hi[j][2]), (circ, hi[i][2])])
        circ += seg


def tube(b, cx, cy, z0, r0, r1, h, m, n=16, smooth=True, cap=True):
    """A smooth-sided cylinder or cone."""
    if smooth:
        with b.smoothed():
            band(b, ring(cx, cy, z0, r0, n), ring(cx, cy, z0 + h, r1, n), m)
    else:
        band(b, ring(cx, cy, z0, r0, n), ring(cx, cy, z0 + h, r1, n), m)
    if cap and r1 > 1e-4:
        b.face(ring(cx, cy, z0 + h, r1, n), m)


def dome(b, cx, cy, z0, r, m='lead', n=32, rings=10, rise=1.05, ribs=0, finial='gild', fin=None, a0=0.0, a1=TAU):
    """A dome (a half dome when a0..a1 spans pi): smooth, with lead seams
    (ribs) and a finial with a crescent."""
    full = abs(a1 - a0 - TAU) < 1e-6
    cols = n if full else n + 1
    prof = []
    for k in range(rings + 1):
        t = k / rings * (math.pi / 2)
        prof.append((r * math.cos(t), z0 + r * rise * math.sin(t)))
    prev = None
    with b.smoothed():
        for rr, z in prof:
            pts = [(cx + math.cos(a0 + (a1 - a0) * i / n) * rr, cy + math.sin(a0 + (a1 - a0) * i / n) * rr, z) for i in range(cols)]
            if prev is not None:
                band(b, prev, pts, m, close=full)
            prev = pts
    if not full:                                # the flat back of a half dome
        back = [(cx + math.cos(a0) * rr, cy + math.sin(a0) * rr, z) for rr, z in prof]
        back += [(cx + math.cos(a1) * rr, cy + math.sin(a1) * rr, z) for rr, z in reversed(prof)]
        b.face(back, m)
    if ribs:
        for i in range(ribs if full else ribs + 1):
            a = a0 + (a1 - a0) * i / ribs
            pts = [(cx + math.cos(a) * (rr + 0.03), cy + math.sin(a) * (rr + 0.03), z + 0.02) for rr, z in prof[:-1]]
            for p, q in zip(pts, pts[1:]):
                beam(b, p, q, max(0.03, r * 0.006), 0.03, 'leadrib')
    if finial and full:
        top = z0 + r * rise
        fh = fin if fin is not None else max(0.7, r * 0.2)
        tube(b, cx, cy, top - 0.05, r * 0.05 + 0.1, r * 0.03 + 0.05, fh * 0.35, finial, 10)
        sphere(b, cx, cy, top + fh * 0.42, fh * 0.12, finial)
        tube(b, cx, cy, top + fh * 0.5, fh * 0.05, fh * 0.03, fh * 0.35, finial, 8)
        cr = fh * 0.22
        c0 = top + fh * 1.05
        pts = [(cx + math.sin(a) * cr, cy, c0 + math.cos(a) * cr) for a in [-2.3 + i * 0.575 for i in range(9)]]
        for p, q in zip(pts, pts[1:]):
            beam(b, p, q, 0.03 + fh * 0.012, 0.03, finial)


def sphere(b, cx, cy, cz, r, m, n=12, rings=6):
    prev = None
    with b.smoothed():
        for k in range(rings + 1):
            t = -math.pi / 2 + k / rings * math.pi
            pts = ring(cx, cy, cz + math.sin(t) * r, max(math.cos(t) * r, 1e-4), n)
            if prev is not None:
                band(b, prev, pts, m)
            prev = pts


def cone(b, cx, cy, z0, r, h, m='lead', n=16, finial='gild'):
    tube(b, cx, cy, z0, r, 0.0, h, m, n, True, False)
    if finial:
        tube(b, cx, cy, z0 + h - 0.15, 0.08, 0.04, 1.3, finial, 6)
        sphere(b, cx, cy, z0 + h + 0.55, 0.16, finial, 8, 4)
        tube(b, cx, cy, z0 + h + 0.7, 0.05, 0.0, 0.7, finial, 6)


def arch_curve(x0, x1, zs, k=0.25, n=8):
    """A two-centred (pointed) arch from (x0, zs) over the apex to (x1, zs);
    k=0 is a round arch."""
    w = x1 - x0
    cx = (x0 + x1) / 2
    R = w * (0.5 + k)
    cl = x0 + R
    a_end = math.acos(max(-1.0, min(1.0, (cx - cl) / R)))
    left = [(cl + R * math.cos(a), zs + R * math.sin(a)) for a in [math.pi + (a_end - math.pi) * i / n for i in range(n + 1)]]
    right = [(2 * cx - x, z) for x, z in reversed(left[:-1])]
    return left + right


def arched_wall(b, x0, x1, y0, y1, z0, H, openings, m, soffit=None, voussoir=None, vw=0.45):
    """A wall slab from x0 to x1 (thickness y0..y1, height z0..H) pierced by
    open arches: openings = [(xa, xb, spring, k)]. Piers, spandrels and the
    arch soffits are built; voussoir: a ring of that material round each
    arch on both faces."""
    soffit = soffit or m
    xs = sorted(openings)
    cur = x0
    for xa, xb, zs, k in xs:
        if xa - cur > 1e-3:
            b.box((cur + xa) / 2, (y0 + y1) / 2, z0, xa - cur, y1 - y0, H - z0, m)
        cur = xb
        curve = arch_curve(xa, xb, zs, k, 10)
        # jambs (inside faces of the piers) and the soffit
        for yy in (y0, y1):
            pass
        b.face([(xa, y0, z0), (xa, y1, z0), (xa, y1, zs), (xa, y0, zs)], soffit)
        b.face([(xb, y1, z0), (xb, y0, z0), (xb, y0, zs), (xb, y1, zs)], soffit)
        for (pa, za), (pb, zb) in zip(curve, curve[1:]):
            b.face([(pa, y1, za), (pb, y1, zb), (pb, y0, zb), (pa, y0, za)], soffit)
            # spandrels above the curve on both faces
            b.face([(pa, y0, za), (pb, y0, zb), (pb, y0, H), (pa, y0, H)], m)
            b.face([(pb, y1, zb), (pa, y1, za), (pa, y1, H), (pb, y1, H)], m)
        b.face([(xa, y0, H), (xb, y0, H), (xb, y1, H), (xa, y1, H)], m)
        if voussoir:
            outer = arch_curve(xa - vw, xb + vw, zs, k * (xb - xa) / (xb - xa + 2 * vw) if k else 0.0, 10)
            for yy, sg in ((y0 - 0.03, -1), (y1 + 0.03, 1)):
                for i in range(len(curve) - 1):
                    q = [(curve[i][0], yy, curve[i][1]), (curve[i + 1][0], yy, curve[i + 1][1]),
                         (outer[i + 1][0], yy, outer[i + 1][1]), (outer[i][0], yy, outer[i][1])]
                    b.face(q if sg > 0 else q[::-1], voussoir if i % 2 == 0 else m)
    if x1 - cur > 1e-3:
        b.box((cur + x1) / 2, (y0 + y1) / 2, z0, x1 - cur, y1 - y0, H - z0, m)


def win(b, cx, z0, w, h, y, face=-1, frame='trim', fw=0.12, arch=0.0, grille=None, sash=True, lattice=False,
        sill=None, hood=None, shutters=None, pane='pane'):
    """A window on a wall plane at y facing -y (face=-1) or +y: a pane, a
    frame proud of the wall, a sill, a lintel or an arched head, and
    optionally glazing bars, an iron grille, a timber lattice (kafes),
    shutters, a hood moulding."""
    d = face
    yp = y + d * 0.025
    yf = y + d * 0.07
    x0, x1 = cx - w / 2, cx + w / 2
    top = z0 + h
    # pane
    if arch:
        cur = arch_curve(x0, x1, top - w / 2 * (1 + arch * 0.6), arch, 8)
        poly = [(x0, yp, z0)] + [(x, yp, z) for x, z in cur] + [(x1, yp, z0)]
    else:
        poly = [(x0, yp, z0), (x1, yp, z0), (x1, yp, top), (x0, yp, top)]
    b.face(poly if d > 0 else poly[::-1], pane)
    # frame: jambs and head
    if arch:
        b.box(x0 - fw / 2, (y + yf) / 2, z0, fw, abs(yf - y) * 2, cur[0][1] - z0, frame)
        b.box(x1 + fw / 2, (y + yf) / 2, z0, fw, abs(yf - y) * 2, cur[0][1] - z0, frame)
        for (xa, za), (xb, zb) in zip(cur, cur[1:]):
            beam(b, (xa, yf - d * 0.03, za + fw * 0.3), (xb, yf - d * 0.03, zb + fw * 0.3), fw * 0.5, 0.05, frame)
    else:
        b.box(x0 - fw / 2, (y + yf) / 2, z0, fw, abs(yf - y) * 2, h, frame)
        b.box(x1 + fw / 2, (y + yf) / 2, z0, fw, abs(yf - y) * 2, h, frame)
        b.box(cx, (y + yf) / 2, top, w + fw * 2.4, abs(yf - y) * 2, fw * 1.2, hood or frame)
        if hood:
            b.box(cx, y + d * 0.12, top + fw * 1.2, w + fw * 3.4, 0.24, 0.1, hood)
    b.box(cx, y + d * 0.1, z0 - 0.09, w + fw * 3.0, 0.2, 0.1, sill or frame)
    if sash and not lattice:
        ym = y + d * 0.045
        beam(b, (cx, ym, z0), (cx, ym, top - (w / 2 if arch else 0.0)), 0.022, 0.02, frame)
        for t in (0.35, 0.68):
            zz = z0 + h * t
            beam(b, (x0, ym, zz), (x1, ym, zz), 0.02, 0.02, frame)
    if lattice:
        ym = y + d * 0.06
        step = 0.16
        nx = max(2, int(w / step))
        for i in range(1, nx):
            xx = x0 + w * i / nx
            beam(b, (xx, ym, z0), (xx, ym, top), 0.018, 0.018, 'darkwood')
        nz = max(2, int(h / step))
        for i in range(1, nz):
            zz = z0 + h * i / nz
            beam(b, (x0, ym, zz), (x1, ym, zz), 0.018, 0.018, 'darkwood')
    if grille:
        ym = y + d * 0.06
        n = max(2, int(w / 0.13))
        for i in range(1, n):
            xx = x0 + w * i / n
            beam(b, (xx, ym, z0), (xx, ym, top - (w / 2 if arch else 0.0)), 0.014, 0.014, grille)
        for t in (0.3, 0.62):
            beam(b, (x0, ym, z0 + h * t), (x1, ym, z0 + h * t), 0.014, 0.014, grille)
    if shutters:
        for s in (-1, 1):
            xa = cx + s * (w / 2 + fw)
            xb = xa + s * w * 0.48
            q = [(xa, y + d * 0.05, z0), (xb, y + d * 0.09, z0), (xb, y + d * 0.09, top), (xa, y + d * 0.05, top)]
            b.face(q if (s * d) < 0 else q[::-1], shutters)
            b.face(q[::-1] if (s * d) < 0 else q, shutters)


def on_side(b, W, D, side):
    """Context: draw on side 0 (-y), 1 (+y), 2 (-x), 3 (+x) of a W x D block
    as if it were the -y face at y = 0 (x along the face)."""
    if side == 0:
        return b.at(0, -D / 2, 0, 0.0)
    if side == 1:
        return b.at(0, D / 2, 0, math.pi)
    if side == 2:
        return b.at(-W / 2, 0, 0, -math.pi / 2)
    return b.at(W / 2, 0, 0, math.pi / 2)


def side_len(W, D, side):
    return W if side < 2 else D


def banded(b, cx, cy, z0, sx, sy, sz, stone='limestone', brick='brick', course=1.5, bh=0.5, top=True):
    """Ashlar in courses with brick bands (each band a little proud)."""
    z = z0
    k = 0
    while z < z0 + sz - 1e-3:
        h = min(course if k % 2 == 0 else bh, z0 + sz - z)
        last = z + h >= z0 + sz - 1e-3
        if k % 2 == 0:
            b.box(cx, cy, z, sx, sy, h, stone, top=top and last)
        else:
            b.box(cx, cy, z, sx + 0.04, sy + 0.04, h, brick, top=top and last)
        z += h
        k += 1


def merlons(b, x0, x1, y, z, m, w=1.0, gap=0.8, h=1.3, t=0.7):
    n = max(1, int((x1 - x0 + gap) / (w + gap)))
    step = (x1 - x0) / n
    for i in range(n):
        b.box(x0 + step * (i + 0.5), y, z, w, t, h, m)
        b.box(x0 + step * (i + 0.5), y, z + h, w + 0.12, t + 0.12, 0.12, m)


def hip_roof(b, W, D, z, h, m='roofclay', over=0.9, soffit='trim', fascia='darkwood', ridge=True):
    """A hipped roof over W x D at height z (eaves `over` past the walls):
    tiles in rows along the eaves, ridge and hip tiles, a soffit and a
    fascia board."""
    x0, x1, y0, y1 = -W / 2 - over, W / 2 + over, -D / 2 - over, D / 2 + over
    if W >= D:
        r = (y1 - y0) / 2
        a, c = (x0 + r, 0, z + h), (x1 - r, 0, z + h)
        uvface(b, [(x0, y0, z), (x1, y0, z), c, a], m)
        uvface(b, [(x1, y1, z), (x0, y1, z), a, c], m)
        uvface(b, [(x1, y0, z), (x1, y1, z), c], m)
        uvface(b, [(x0, y1, z), (x0, y0, z), a], m)
        hips = [((x0, y0, z), a), ((x0, y1, z), a), ((x1, y0, z), c), ((x1, y1, z), c), (a, c)]
    else:
        r = (x1 - x0) / 2
        a, c = (0, y0 + r, z + h), (0, y1 - r, z + h)
        uvface(b, [(x1, y0, z), (x1, y1, z), c, a], m)
        uvface(b, [(x0, y1, z), (x0, y0, z), a, c], m)
        uvface(b, [(x0, y0, z), (x1, y0, z), a], m)
        uvface(b, [(x1, y1, z), (x0, y1, z), c], m)
        hips = [((x0, y0, z), a), ((x1, y0, z), a), ((x0, y1, z), c), ((x1, y1, z), c), (a, c)]
    if ridge:
        for p, q in hips:
            if math.dist(p, q) > 0.05:
                beam(b, (p[0], p[1], p[2] + 0.06), (q[0], q[1], q[2] + 0.06), 0.11, 0.07, m)
    b.face([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], soffit)
    for (xa, ya), (xb, yb) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        beam(b, (xa, ya, z - 0.08), (xb, yb, z - 0.08), 0.04, 0.1, fascia)


def eave_brackets(b, x0, x1, y, z, d=-1, step=0.9, m='darkwood', reach=0.8):
    n = max(1, int((x1 - x0) / step))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        beam(b, (x, y, z - 0.7), (x, y + d * reach, z - 0.05), 0.05, 0.05, m)


def string_course(b, W, D, z, m='limestone', proj=0.08, h=0.22):
    b.box(0, 0, z, W + proj * 2, D + proj * 2, h, m)


def quoins(b, W, D, z0, z1, m='limestone', s=0.45):
    """Dressed corner stones, alternating long and short."""
    z = z0
    k = 0
    while z < z1 - 0.1:
        hgt = min(0.42, z1 - z)
        for sx in (-1, 1):
            for sy in (-1, 1):
                lx = (0.9 if k % 2 == 0 else 0.5)
                ly = (0.5 if k % 2 == 0 else 0.9)
                b.box(sx * (W / 2 - lx / 2 + 0.03), sy * (D / 2 - ly / 2 + 0.03), z, lx + 0.06, ly + 0.06, hgt - 0.03, m, top=False)
        z += hgt
        k += 1


# ------------------------------------------------------------------ minaret
def minaret(b, x, y, z0, h=64.0, r=1.6, galleries=2, m='limestone'):
    """A pencil minaret: a square pedestal with a bevelled transition, a
    sixteen-sided shaft, galleries on stepped corbels with pierced parapets,
    an upper shaft and a tall lead spire."""
    P = r * 2.7
    b.box(x, y, z0, P, P, 8.0, m)
    b.box(x, y, z0 + 8.0, P + 0.25, P + 0.25, 0.3, m)
    # the transition: a pyramid-ish collar from square to sixteen sides
    # (close the collar's corner gaps with a short sixteen-sided skirt)
    tube(b, x, y, z0 + 8.3, r * 1.32, r * 1.05, 1.7, m, 16, False, False)
    gz = [z0 + h * f for f in ((0.52, 0.72) if galleries == 2 else (0.48, 0.64, 0.78) if galleries == 3 else (0.7,))]
    z = z0 + 10.0
    rr = r * 1.05
    for g in gz:
        tube(b, x, y, z, rr, rr * 0.97, g - z - 1.2, m, 16, False, False)
        rr *= 0.97
        # stepped corbels (a stalactite collar read as three widening rings)
        zc = g - 1.2
        for k in range(3):
            tube(b, x, y, zc + k * 0.4, rr + k * 0.28, rr + (k + 1) * 0.28, 0.4, m, 16, False, False)
        b.cyl(x, y, g, rr + 1.0, rr + 1.0, 0.18, m, 16)
        # pierced parapet: posts and two rails, panels between
        pr = rr + 0.92
        pts = ring(x, y, g + 0.18, pr, 16)
        top = ring(x, y, g + 1.15, pr, 16)
        for i in range(16):
            beam(b, pts[i], top[i], 0.07, 0.07, m)
        for p, q in zip(top, top[1:] + top[:1]):
            beam(b, p, q, 0.06, 0.08, m)
        mid = ring(x, y, g + 0.55, pr, 16)
        for p, q in zip(mid, mid[1:] + mid[:1]):
            beam(b, p, q, 0.03, 0.04, m)
        z = g + 0.18
        rr *= 0.9
    top_z = z0 + h * 0.84
    tube(b, x, y, z, rr, rr, top_z - z, m, 16, False, False)
    b.cyl(x, y, top_z, rr + 0.18, rr + 0.18, 0.3, m, 16)
    cone(b, x, y, top_z + 0.3, rr + 0.25, h * 0.16, 'lead', 16)
    b.collider(x, y, z0, P, P, 10.0)
    b.collider(x, y, z0 + 10.0, r * 2.1, r * 2.1, h * 0.6)


# ------------------------------------------------------------------ the walls
def land_wall(b):
    """A 22 m curtain of the land walls (outer face -y): limestone ashlar
    with five-course brick bands, a wall walk, merlons outside, a parapet
    inside, blind arches on the inner face, drain slits."""
    L, T, H = 22.0, 5.0, 12.0
    banded(b, 0, 0, -1.2, L, T, H + 1.2, 'limestone', 'brick', 1.55, 0.5)
    b.box(0, 0, H - 0.05, L, T + 0.3, 0.25, 'limestone')
    merlons(b, -L / 2, L / 2, -T / 2 + 0.35, H + 0.2, 'limestone', 1.1, 0.85, 1.4, 0.7)
    b.box(0, T / 2 - 0.3, H + 0.2, L, 0.6, 0.9, 'limestone')
    for i in range(2):
        c = -L / 2 + L * (i + 0.5) / 2
        with b.at(0, T / 2, 0, math.pi):
            arched_wall(b, c - 4.2, c + 4.2, -0.02, 0.6, 0.0, 6.4, [(c - 3.5, c + 3.5, 3.4, 0.0)], 'limestone', 'brick', 'brick', 0.5)
        for s in (-1, 1):
            b.box(c + s * 2.5, -T / 2 - 0.05, 7.6, 0.25, 0.1, 0.9, 'pane')
    b.collider(0, 0, -1.2, L, T, H + 3.0)


def tower_sq(b):
    """A square tower, 12 m wide and 21 m high: banded, a stone base with a
    batter, two storeys of brick-arched windows, a crenellated terrace."""
    W, H = 12.0, 21.0
    b.box(0, 0, -1.2, W + 0.8, W + 0.8, 2.6, 'limestone')
    banded(b, 0, 0, 1.4, W, W, H - 1.4, 'limestone', 'brick', 1.55, 0.5)
    quoins(b, W, W, 1.4, H, 'limestone')
    b.box(0, 0, H - 0.1, W + 0.5, W + 0.5, 0.35, 'limestone')
    for s in range(4):
        with on_side(b, W + 0.5, W + 0.5, s):
            merlons(b, -W / 2, W / 2, 0.35, H + 0.25, 'limestone', 1.0, 0.8, 1.4, 0.7)
        with on_side(b, W, W, s):
            for c in (-2.3, 2.3):
                win(b, c, 14.2, 1.3, 2.6, 0.0, -1, 'brick', 0.32, arch=0.0001, sash=False, sill='limestone', pane='pane')
            win(b, 0.0, 8.4, 0.7, 1.6, 0.0, -1, 'brick', 0.25, arch=0.0001, sash=False, sill='limestone')
    b.collider(0, 0, -1.2, W, W, H + 2.8)


def tower_oct(b):
    """An octagonal tower, 13 m across, 21 m high, banded, with arched
    windows on every face and a crenellated top."""
    R, H, n = 6.8, 21.0, 8
    b.cyl(0, 0, -1.2, R + 0.5, R + 0.4, 2.6, 'limestone', n)
    z = 1.4
    k = 0
    while z < H:
        h = min(1.55 if k % 2 == 0 else 0.5, H - z)
        b.cyl(0, 0, z, R + (0.03 if k % 2 else 0.0), R + (0.03 if k % 2 else 0.0), h, 'limestone' if k % 2 == 0 else 'brick', n)
        z += h
        k += 1
    b.cyl(0, 0, H - 0.1, R + 0.3, R + 0.3, 0.35, 'limestone', n)
    apo = R * math.cos(math.pi / n)
    side = 2 * R * math.sin(math.pi / n)
    for i in range(n):
        a = (i + 0.5) / n * TAU
        with b.at(math.cos(a) * apo, math.sin(a) * apo, 0, a + math.pi / 2):
            win(b, 0.0, 14.0, 1.2, 2.5, 0.0, 1, 'brick', 0.3, arch=0.0001, sash=False, sill='limestone')
            merlons(b, -side / 2 + 0.2, side / 2 - 0.2, 0.25, H + 0.25, 'limestone', 0.95, 0.75, 1.4, 0.65)
    b.collider(0, 0, -1.2, R * 1.7, R * 1.7, H + 2.8)


def outer_wall(b):
    """The lower outer wall (proteichisma) in front of the main wall: 7 m,
    banded, crenellated, with a row of arrow slits."""
    L, T, H = 22.0, 2.6, 7.0
    banded(b, 0, 0, -1.2, L, T, H + 1.2, 'limestone', 'brick', 1.35, 0.45)
    merlons(b, -L / 2, L / 2, -T / 2 + 0.3, H, 'limestone', 0.95, 0.75, 1.2, 0.6)
    for i in range(5):
        c = -L / 2 + L * (i + 0.5) / 5
        b.box(c, -T / 2 - 0.04, 4.0, 0.18, 0.1, 1.2, 'pane')
    b.collider(0, 0, -1.2, L, T, H + 2.4)


def outer_tower(b):
    """A small horseshoe-plan tower of the outer wall."""
    R, H = 3.6, 11.0
    tube(b, 0, -1.0, -1.2, R, R, H + 1.2, 'limestone', 20, False, True)
    for k in range(3):
        b.cyl(0, -1.0, 2.0 + k * 3.0, R + 0.03, R + 0.03, 0.45, 'brick', 20)
    b.box(0, 1.2, -1.2, 2 * R, 2.6, H + 1.2, 'limestone')
    for i in range(10):
        a = math.pi + (i + 0.5) / 10 * math.pi
        b.box(math.cos(a) * (R - 0.2), -1.0 + math.sin(a) * (R - 0.2), H, 0.9, 0.9, 1.2, 'limestone')
    for i in range(3):
        a = math.pi * (1.25 + i * 0.25)
        with b.at(math.cos(a) * R, -1.0 + math.sin(a) * R, 0, a + math.pi / 2):
            b.box(0, 0.05, 6.0, 0.2, 0.12, 1.3, 'pane')
    b.collider(0, 0, -1.2, 2 * R, 2 * R + 1.0, H + 1.8)


def great_gate(b):
    """The great gate (passage along y): a triumphal triple archway in
    marble, the tall central arch between two lower ones, two square marble
    towers, a crenellated attic with a gilt inscription band and eagle-less
    roundels; brick-and-stone voussoirs."""
    D = 14.0
    TW, TH = 12.0, 23.0
    span = 21.0
    for sx in (-1, 1):
        cx = sx * (span / 2 + TW / 2 - 0.3)
        b.box(cx, 0, -1.2, TW + 0.8, D + 0.8, 2.4, 'marble')
        banded(b, cx, 0, 1.2, TW, D, TH - 1.2, 'marble', 'brick', 2.4, 0.4)
        with b.at(cx, 0, 0):
            quoins(b, TW, D, 1.2, TH, 'marble')
        b.box(cx, 0, TH, TW + 0.6, D + 0.6, 0.4, 'marble')
        with b.at(cx, 0, 0):
            for s in range(4):
                with on_side(b, TW + 0.6, D + 0.6, s):
                    L = side_len(TW + 0.6, D + 0.6, s)
                    merlons(b, -L / 2, L / 2, 0.35, TH + 0.4, 'marble', 1.1, 0.8, 1.5, 0.7)
            for face in (0, 1):
                with on_side(b, TW, D, face):
                    for c in (-2.4, 2.4):
                        win(b, c, 15.0, 1.4, 3.0, 0.0, -1, 'brick', 0.35, arch=0.0001, sash=False, sill='marble')
        b.collider(cx, 0, -1.2, TW, D, TH + 3.0)
    # the arch block
    H = 18.0
    arched_wall(b, -span / 2, span / 2, -D / 2, D / 2, 0.0, H,
                [(-3.8, 3.8, 9.0, 0.0), (-9.0, -5.4, 6.0, 0.0), (5.4, 9.0, 6.0, 0.0)], 'marble', 'brick', 'brick', 0.6)
    b.box(0, 0, H, span, D, 0.5, 'marble')
    for yy in (-D / 2, D / 2):
        sg = -1 if yy < 0 else 1
        b.box(0, yy + sg * 0.1, 14.6, 10.0, 0.25, 1.4, 'limestone')
        b.box(0, yy + sg * 0.25, 14.85, 8.4, 0.1, 0.9, 'gild')
        for c in (-7.2, 7.2):
            b.cyl(c, yy + sg * 0.12, 13.6, 0.9, 0.9, 0.0001, 'gild', 16)
        # engaged columns either side of the central arch
        for c in (-4.6, 4.6):
            tube(b, c, yy + sg * 0.45, 0.0, 0.45, 0.42, 9.0, 'marble', 16)
            b.box(c, yy + sg * 0.45, 9.0, 1.2, 1.2, 0.5, 'marble')
    merlons(b, -span / 2, span / 2, -D / 2 + 0.35, H + 0.5, 'marble', 1.0, 0.75, 1.3, 0.7)
    merlons(b, -span / 2, span / 2, D / 2 - 0.35, H + 0.5, 'marble', 1.0, 0.75, 1.3, 0.7)
    for xa, xb in ((-span / 2, -9.0), (-5.4, -3.8), (3.8, 5.4), (9.0, span / 2)):
        b.collider((xa + xb) / 2, 0, -1.0, xb - xa, D, H + 1.0)
    b.collider(0, 0, 12.8, span, D, H - 12.8 + 2.0)


def side_gate(b):
    """A lesser gate (passage along y): one arch between two octagonal
    towers, banded, crenellated."""
    D, P = 10.0, 5.2
    for sx in (-1, 1):
        cx = sx * (P / 2 + 1.2 + 5.0)
        with b.at(cx, 0, 0):
            R, H, n = 5.4, 18.0, 8
            b.cyl(0, 0, -1.2, R + 0.4, R + 0.3, 2.4, 'limestone', n)
            z, k = 1.2, 0
            while z < H:
                hh = min(1.5 if k % 2 == 0 else 0.5, H - z)
                b.cyl(0, 0, z, R, R, hh, 'limestone' if k % 2 == 0 else 'brick', n)
                z += hh
                k += 1
            b.cyl(0, 0, H - 0.1, R + 0.3, R + 0.3, 0.3, 'limestone', n)
            apo = R * math.cos(math.pi / n)
            sd = 2 * R * math.sin(math.pi / n)
            for i in range(n):
                a = (i + 0.5) / n * TAU
                with b.at(math.cos(a) * apo, math.sin(a) * apo, 0, a + math.pi / 2):
                    merlons(b, -sd / 2 + 0.2, sd / 2 - 0.2, 0.25, H + 0.2, 'limestone', 0.9, 0.7, 1.3, 0.6)
                    if i % 2 == 0:
                        win(b, 0.0, 11.5, 0.9, 2.0, 0.0, 1, 'brick', 0.28, arch=0.0001, sash=False, sill='limestone')
            b.collider(0, 0, -1.2, R * 1.7, R * 1.7, H + 2.6)
    W = P + 2.4
    arched_wall(b, -W / 2, W / 2, -D / 2, D / 2, 0.0, 14.0, [(-P / 2, P / 2, 6.0, 0.18)], 'limestone', 'brick', 'brick', 0.55)
    b.box(0, 0, 14.0, W + 0.4, D, 0.35, 'limestone')
    merlons(b, -W / 2, W / 2, -D / 2 + 0.3, 14.35, 'limestone', 0.9, 0.7, 1.3, 0.6)
    merlons(b, -W / 2, W / 2, D / 2 - 0.3, 14.35, 'limestone', 0.9, 0.7, 1.3, 0.6)
    for yy, sg in ((-D / 2, -1), (D / 2, 1)):
        b.box(0, yy + sg * 0.1, 11.4, 3.6, 0.2, 1.0, 'marble')
        b.box(0, yy + sg * 0.22, 11.6, 2.8, 0.06, 0.6, 'tileturq')
    for sx in (-1, 1):
        b.collider(sx * (P / 2 + 0.6), 0, -1.0, 1.2, D, 15.0)
    b.collider(0, 0, 9.5, W, D, 5.5)


# ------------------------------------------------------------------ the great mosque
def grand_mosque(b):
    """The great mosque (front -y). A raised precinct; the prayer hall
    (42 x 42 m) under a 28 m central dome on a drum of windows, with half
    domes front and back each opening into two small exedra domes, corner
    domes, four octagonal weight turrets, buttress piers and arcaded side
    galleries; two tiers of framed windows with grilles. The court (42 x 34
    m) is ringed by a domed arcade of pointed arches on marble columns and
    has an octagonal ablution fountain; four minarets (three galleries on
    the two at the hall, two on the court's front pair)."""
    HW, HD, WH = 42.0, 42.0, 17.0
    HY = 14.0                       # hall centre (y)
    CW, CD = 42.0, 34.0
    CY = HY - HD / 2 - CD / 2       # court centre
    # the precinct terrace under both
    b.box(0, (HY + HD / 2 + CY - CD / 2) / 2, -1.2, HW + 6.0, HD + CD + 6.0, 1.6, 'limestone')
    with b.at(0, HY, 0):
        banded(b, 0, 0, 0.4, HW, HD, WH - 0.4, 'limestone', 'limestone', 3.0, 0.0001)
        string_course(b, HW, HD, 7.6, 'limestone', 0.12, 0.3)
        string_course(b, HW, HD, WH - 0.4, 'limestone', 0.2, 0.45)
        # buttress piers on the sides
        for sx in (-1, 1):
            for t in (-12.0, 12.0):
                b.box(sx * (HW / 2 + 1.2), t, 0.4, 2.4, 3.0, WH + 3.0, 'limestone')
                b.box(sx * (HW / 2 + 1.2), t, WH + 3.0, 2.8, 3.4, 0.35, 'limestone')
        for s in (1, 2, 3):
            with on_side(b, HW, HD, s):
                L = side_len(HW, HD, s)
                n = 7
                for i in range(n):
                    c = -L / 2 + L * (i + 0.5) / n
                    if s >= 2 and abs(abs(c) - 12.0) < 2.4:
                        continue
                    win(b, c, 2.2, 1.6, 3.2, 0.0, -1, 'marble', 0.2, grille='iron', sash=False, sill='marble', hood='marble')
                    win(b, c, 9.0, 1.5, 3.4, 0.0, -1, 'marble', 0.18, arch=0.18, sash=True, sill='marble')
                    win(b, c, 13.6, 0.9, 2.0, 0.0, -1, 'limestone', 0.14, arch=0.0001, sash=False)
        # the side galleries: an arcade of five bays under small domes
        for sx in (-1, 1):
            with b.at(sx * (HW / 2 + 5.0), 0, 0, -math.pi / 2 if sx < 0 else math.pi / 2):
                L = 30.0
                ops = [(-L / 2 + L * i / 5 + 0.8, -L / 2 + L * (i + 1) / 5 - 0.8, 4.2, 0.2) for i in range(5)]
                arched_wall(b, -L / 2, L / 2, -0.6, 0.6, 0.4, 7.2, ops, 'limestone', 'limestone', 'brick', 0.35)
                b.box(0, 1.9, 7.2, L, 5.0, 0.4, 'limestone')
                for i in range(5):
                    c = -L / 2 + L * (i + 0.5) / 5
                    dome(b, c, 2.0, 7.6, 2.4, 'lead', 18, 6, 1.0, 8, 'gild', 0.5)
        b.box(0, 0, WH, HW + 0.6, HD + 0.6, 0.5, 'limestone')
        # weight turrets and the drum
        R = 14.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * 12.5, sy * 12.5
                b.cyl(x, y, WH + 0.5, 2.4, 2.4, 7.5, 'limestone', 8)
                b.cyl(x, y, WH + 8.0, 2.7, 2.7, 0.3, 'limestone', 8)
                for i in range(8):
                    a = (i + 0.5) / 8 * TAU
                    with b.at(x + math.cos(a) * 2.2, y + math.sin(a) * 2.2, 0, a + math.pi / 2):
                        win(b, 0, WH + 4.4, 0.5, 1.4, 0.0, 1, 'limestone', 0.08, arch=0.0001, sash=False)
                dome(b, x, y, WH + 8.3, 2.6, 'lead', 16, 5, 1.25, 8, 'gild', 0.9)
        nd = 28
        b.cyl(0, 0, WH + 0.5, R + 0.4, R + 0.4, 6.0, 'limestone', nd)
        apo = (R + 0.4) * math.cos(math.pi / nd)
        for i in range(nd):
            a = (i + 0.5) / nd * TAU
            with b.at(math.cos(a) * apo, math.sin(a) * apo, 0, a + math.pi / 2):
                win(b, 0.0, WH + 1.6, 1.1, 3.0, 0.0, 1, 'limestone', 0.12, arch=0.15, sash=True)
        for i in range(nd):
            a = i / nd * TAU
            b.box(math.cos(a) * (R + 0.9), math.sin(a) * (R + 0.9), WH + 0.5, 1.1, 1.1, 5.8, 'limestone')
        b.cyl(0, 0, WH + 6.5, R + 1.0, R + 1.0, 0.45, 'limestone', nd)
        dome(b, 0, 0, WH + 6.95, R + 0.5, 'lead', 48, 14, 1.08, 40, 'gild', 3.2)
        # half domes front and back, each with two exedrae
        for sy in (-1, 1):
            a0 = 0.0 if sy > 0 else math.pi
            hy = sy * 9.0
            b.cyl(0, hy, WH, 9.6, 9.6, 0.5, 'limestone', 24)
            dome(b, 0, hy, WH + 0.5, 9.3, 'lead', 24, 8, 1.0, 12, None, None, a0, a0 + math.pi)
            for sx in (-1, 1):
                ex, ey = sx * 7.2, sy * 14.0
                b.cyl(ex, ey, WH, 4.6, 4.6, 0.4, 'limestone', 16)
                dome(b, ex, ey, WH + 0.4, 4.4, 'lead', 16, 6, 1.0, 8, None, None, a0, a0 + math.pi)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.cyl(sx * 17.0, sy * 17.0, WH + 0.5, 3.6, 3.6, 1.4, 'limestone', 16)
                dome(b, sx * 17.0, sy * 17.0, WH + 1.9, 3.5, 'lead', 18, 6, 1.0, 10, 'gild', 0.8)
        # the portal on the court side: a tall frame, a muqarnas-like hood of
        # stepped niches, a tiled tympanum, wooden doors
        with b.at(0, -HD / 2, 0):
            b.box(0, -0.8, 0.4, 11.0, 1.6, 20.0, 'marble')
            b.box(0, -1.65, 19.6, 11.6, 0.5, 0.8, 'marble')
            merlons(b, -5.4, 5.4, -0.8, 20.4, 'marble', 0.55, 0.35, 0.9, 1.6)
            arched_wall(b, -4.0, 4.0, -1.62, -0.02, 0.4, 16.5, [(-3.0, 3.0, 9.0, 0.25)], 'marble', 'marble', 'tileblue', 0.5)
            b.face([(-3.0, -0.0, 0.4), (3.0, -0.0, 0.4), (3.0, -0.0, 13.6), (-3.0, -0.0, 13.6)], 'tileturq')
            for k in range(4):
                for j in range(5 - k):
                    xx = -2.4 + j * 1.2 + k * 0.6
                    b.box(xx, -0.25 - k * 0.18, 9.4 + k * 0.85, 1.0, 0.5, 0.75, 'marble')
            b.box(0, -0.1, 0.4, 3.2, 0.2, 5.0, 'darkwood')
            for sx in (-1, 1):
                for zz in (1.2, 2.8, 4.0):
                    b.box(sx * 0.8, -0.24, zz, 1.2, 0.08, 0.9, 'darkwood')
            b.box(0, -0.25, 5.2, 3.8, 0.3, 0.6, 'marble')
        b.collider(0, 0, -1.2, HW, HD, WH + 1.2)
        b.collider(0, 0, WH, 2 * R, 2 * R, 20.0)
    # the court
    with b.at(0, CY, 0):
        b.box(0, 0, 0.36, CW - 13.0, CD - 13.0, 0.04, 'marble')
        sides = [(CW, -CD / 2, 0.0), (CD, CW / 2, math.pi / 2), (CD, -CW / 2, -math.pi / 2), (CW, CD / 2, math.pi)]
        for k, (L, off, ang) in enumerate(sides):
            with b.at(0, 0, 0, ang):
                y0 = -CD / 2 if k in (0, 3) else -CW / 2
                with b.at(0, y0, 0):
                    # outer wall with windows (the front has the gateway)
                    b.box(0, 0, 0.4, L, 1.4, 8.4, 'limestone')
                    b.box(0, 0, 8.8, L + 0.2, 1.6, 0.4, 'limestone')
                    n = 6
                    if k != 3:
                        for i in range(n):
                            c = -L / 2 + L * (i + 0.5) / n
                            if k == 0 and abs(c) < 4.0:
                                continue
                            win(b, c, 2.4, 1.3, 2.6, -0.7, -1, 'marble', 0.16, grille='iron', sash=False, sill='marble', hood='marble')
                    # the arcade: pointed arches on columns, small domes over the bays
                    nb = int(L / 6.0)
                    if k == 3:
                        continue                      # the hall's front is the fourth side
                    ops = []
                    for i in range(nb):
                        c0 = -L / 2 + 5.6 + (L - 11.2) * i / nb
                        c1 = -L / 2 + 5.6 + (L - 11.2) * (i + 1) / nb
                        ops.append((c0 + 0.35, c1 - 0.35, 4.4, 0.22))
                        tube(b, c1, 5.6, 0.4, 0.36, 0.33, 4.0, 'marble', 14)
                        b.box(c1, 5.6, 4.4, 0.9, 0.9, 0.35, 'marble')
                    arched_wall(b, -L / 2 + 5.0, L / 2 - 5.0, 5.3, 5.9, 4.4, 7.4, [(a, c, 4.75, kk) for a, c, s_, kk in ops], 'limestone', None, 'brick', 0.3)
                    b.box(0, 3.2, 7.4, L - 10.0, 6.2, 0.35, 'limestone')
                    for i in range(nb):
                        c = -L / 2 + 5.6 + (L - 11.2) * (i + 0.5) / nb
                        b.cyl(c, 3.2, 7.75, 2.5, 2.5, 0.5, 'limestone', 12)
                        dome(b, c, 3.2, 8.25, 2.35, 'lead', 16, 5, 1.0, 8, 'gild', 0.45)
        # the court gateway (front)
        with b.at(0, -CD / 2, 0):
            b.box(0, -0.9, 0.4, 9.0, 2.2, 13.5, 'marble')
            arched_wall(b, -3.4, 3.4, -2.05, 0.75, 0.4, 11.0, [(-2.2, 2.2, 5.0, 0.28)], 'marble', 'marble', 'tileturq', 0.45)
            merlons(b, -4.4, 4.4, -0.9, 13.9, 'marble', 0.5, 0.35, 0.8, 2.0)
            b.box(0, -2.1, 9.6, 4.6, 0.15, 1.0, 'gild')
        # the şadırvan: an octagonal basin under a broad eave on columns
        b.cyl(0, 0, 0.4, 4.2, 4.2, 0.5, 'marble', 8)
        b.cyl(0, 0, 0.9, 3.0, 2.8, 1.5, 'marble', 8)
        b.cyl(0, 0, 2.4, 2.75, 2.75, 0.02, 'water', 8)
        for i in range(8):
            a = (i + 0.5) / 8 * TAU
            tube(b, math.cos(a) * 3.8, math.sin(a) * 3.8, 0.9, 0.2, 0.18, 3.8, 'marble', 10)
            b.box(math.cos(a) * 2.95, math.sin(a) * 2.95, 1.6, 0.12, 0.12, 0.25, 'gild')
        b.cyl(0, 0, 4.7, 5.6, 5.2, 0.3, 'darkwood', 8)
        b.cyl(0, 0, 5.0, 5.2, 3.4, 0.9, 'lead', 8)
        b.cyl(0, 0, 5.9, 3.2, 3.2, 0.6, 'limestone', 12)
        dome(b, 0, 0, 6.5, 3.0, 'lead', 16, 5, 1.05, 8, 'gild', 0.6)
        b.collider(0, 0, 0.4, 5.6, 5.6, 2.2)
        for k, (L, off, ang) in enumerate(sides[:3]):
            if ang == 0.0:
                for s in (-1, 1):
                    b.collider(s * (L / 4 + 2.2), -CD / 2, 0.4, L / 2 - 4.4, 1.4, 8.8)
            else:
                b.collider(off, 0, 0.4, 1.4, CD, 8.8)
    # minarets
    for sx in (-1, 1):
        minaret(b, sx * (HW / 2 + 2.6), HY - HD / 2 + 2.6, -0.2, 72.0, 1.7, 3)
        minaret(b, sx * (CW / 2 + 2.6), CY - CD / 2 - 0.4, -0.2, 58.0, 1.5, 2)


def small_mosque(b):
    """A neighbourhood mosque: a domed cube of banded masonry on an
    octagonal drum, a portico of three domed bays on columns with pointed
    arches, one minaret, a few graves under a cypress."""
    W, H = 14.0, 10.0
    b.box(0, -2.0, -1.0, W + 3.0, W + 9.0, 1.4, 'limestone')
    banded(b, 0, 0, 0.4, W, W, H - 0.4, 'limestone', 'brick', 1.35, 0.45)
    quoins(b, W, W, 0.4, H, 'limestone')
    b.box(0, 0, H, W + 0.4, W + 0.4, 0.35, 'limestone')
    for s in (1, 2, 3):
        with on_side(b, W, W, s):
            for c in (-3.6, 0.0, 3.6):
                win(b, c, 1.9, 1.2, 2.4, 0.0, -1, 'marble', 0.16, grille='iron', sash=False, sill='marble', hood='marble')
                win(b, c, 6.2, 1.1, 2.3, 0.0, -1, 'limestone', 0.14, arch=0.2)
    b.cyl(0, 0, H + 0.35, W / 2 * 0.97, W / 2 * 0.92, 2.2, 'limestone', 8)
    apo = W / 2 * 0.94 * math.cos(math.pi / 8)
    for i in range(8):
        a = (i + 0.5) / 8 * TAU
        with b.at(math.cos(a) * apo, math.sin(a) * apo, 0, a + math.pi / 2):
            win(b, 0, H + 0.8, 0.8, 1.4, 0.0, 1, 'limestone', 0.1, arch=0.15, sash=False)
    b.cyl(0, 0, H + 2.55, W / 2 * 0.95, W / 2 * 0.95, 0.3, 'limestone', 24)
    dome(b, 0, 0, H + 2.85, W / 2 * 0.88, 'lead', 32, 10, 1.06, 24, 'gild', 1.4)
    # the portico (front -y)
    P = 5.0
    with b.at(0, -W / 2 - P / 2, 0):
        ops = [(-W / 2 + W * i / 3 + 0.45, -W / 2 + W * (i + 1) / 3 - 0.45, 3.4, 0.22) for i in range(3)]
        arched_wall(b, -W / 2, W / 2, -P / 2 - 0.3, -P / 2 + 0.3, 0.4, 5.6, ops, 'limestone', None, 'brick', 0.3)
        for i in range(4):
            x = -W / 2 + W * i / 3
            tube(b, x, -P / 2, 0.4, 0.3, 0.28, 3.0, 'marble', 14)
        b.box(0, 0, 5.6, W, P + 0.6, 0.35, 'limestone')
        for i in range(3):
            c = -W / 2 + W * (i + 0.5) / 3
            b.cyl(c, 0.2, 5.95, 2.2, 2.2, 0.4, 'limestone', 12)
            dome(b, c, 0.2, 6.35, 2.05, 'lead', 16, 5, 1.0, 8, 'gild', 0.4)
    with on_side(b, W, W, 0):
        b.box(0, -0.15, 0.4, 3.4, 0.3, 4.6, 'marble')
        b.box(0, -0.32, 0.4, 1.8, 0.06, 2.8, 'darkwood')
        b.box(0, -0.32, 3.4, 2.4, 0.06, 0.9, 'tileturq')
    minaret(b, W / 2 + 2.4, W / 2 - 2.4, -0.2, 34.0, 1.05, 1)
    b.collider(0, 0, -1.0, W, W, H + 1.4)
    b.collider(0, -W / 2 - P / 2, 4.2, W, P, 2.0)


def graves(b):
    """A small graveyard: slender headstones (turbans for the men, a flat
    top for the women), low curbs and footstones, most leaning."""
    rnd = random.Random(31)
    b.box(0, 0, -0.3, 12.0, 8.0, 0.5, 'limestone')
    for k in range(4):
        x = -4.5 + k * 3.0
        for r in range(2):
            y = -2.0 + r * 4.0
            lean = rnd.uniform(-0.18, 0.18)
            with b.at(x + rnd.uniform(-0.3, 0.3), y, 0.2, lean * 0.3):
                b.box(0, 0, 0, 0.9, 2.0, 0.25, 'limestone')
                hz = rnd.uniform(1.2, 1.7)
                beam(b, (0, -0.9, 0.2), (lean, -0.9, 0.2 + hz), 0.16, 0.06, 'marble')
                if (k + r) % 3 != 2:
                    tube(b, lean * (1 + 0.15 / hz), -0.9, 0.2 + hz, 0.16, 0.2, 0.25, 'marble', 10)
                    sphere(b, lean * 1.1, -0.9, 0.55 + hz, 0.2, 'marble', 10, 5)
                beam(b, (0, 0.9, 0.2), (0, 0.9, 0.85), 0.12, 0.05, 'marble')


# ------------------------------------------------------------------ city buildings
def bazaar(b):
    """A covered bazaar: a long hall of square bays each under a lead dome
    on a low drum with a lantern; arched shop fronts with wooden shutters
    along both sides; marble gateways at the ends (along x)."""
    L, W, H = 48.0, 15.0, 7.0
    n = 8
    b.box(0, 0, -1.0, L + 1.0, W + 1.0, 1.3, 'limestone')
    banded(b, 0, 0, 0.3, L, W, H - 0.3, 'limestone', 'brick', 1.3, 0.42)
    b.box(0, 0, H, L + 0.4, W + 0.4, 0.35, 'limestone')
    for face in (-1, 1):
        for i in range(n):
            c = -L / 2 + L * (i + 0.5) / n
            yy = face * W / 2
            with b.at(0, yy, 0, 0.0 if face < 0 else math.pi):
                win(b, (c if face < 0 else -c), 0.3, 3.6, 2.8, 0.0, -1, 'limestone', 0.3, arch=0.06, sash=False,
                    shutters=None, pane='darkwood')
                b.box((c if face < 0 else -c), -0.9, 3.6, 4.6, 1.8, 0.1, 'awning' if (i + (face > 0)) % 2 == 0 else 'awningb')
                for t in (-1.2, 0.0, 1.2):
                    beam(b, ((c if face < 0 else -c) + t, -0.08, 0.6), ((c if face < 0 else -c) + t, -0.08, 2.6), 0.05, 0.03, 'darkwood')
    for i in range(n):
        c = -L / 2 + L * (i + 0.5) / n
        b.cyl(c, 0, H + 0.35, 2.9, 2.9, 0.8, 'limestone', 12)
        dome(b, c, 0, H + 1.15, 2.75, 'lead', 18, 5, 1.0, 8, None)
        tube(b, c, 0, H + 3.85, 0.5, 0.5, 0.6, 'glass', 8)
        dome(b, c, 0, H + 4.45, 0.55, 'lead', 8, 3, 1.0, 0, 'gild', 0.35)
        if i < n - 1:
            b.box(c + L / n / 2, 0, H + 0.35, 0.8, W, 1.2, 'limestone')
    for sx in (-1, 1):
        with b.at(sx * L / 2, 0, 0, -math.pi / 2 if sx < 0 else math.pi / 2):
            b.box(0, 0.4, 0.3, 8.0, 1.2, 10.0, 'marble')
            arched_wall(b, -3.0, 3.0, -0.4, 0.2, 0.3, 8.0, [(-2.0, 2.0, 4.0, 0.25)], 'marble', 'marble', 'tileturq', 0.4)
            merlons(b, -4.0, 4.0, 0.4, 10.3, 'marble', 0.45, 0.35, 0.6, 1.2)
            b.box(0, -0.45, 7.2, 3.2, 0.1, 0.7, 'gild')
    b.collider(0, 0, -1.0, L, W, H + 1.4)


def bazaar_stall(b):
    """A street stall: plank counter, carpets and goods, striped awning."""
    W, D = 3.6, 2.4
    b.box(0, -D / 2 + 0.4, 0, W, 0.8, 0.95, 'planks')
    b.box(0, -D / 2 + 0.4, 0.95, W + 0.1, 0.9, 0.06, 'darkwood')
    b.box(-0.8, -D / 2 + 0.4, 1.01, 1.4, 0.7, 0.04, 'carpet')
    b.box(0.9, -D / 2 + 0.4, 1.01, 1.2, 0.7, 0.04, 'carpetb')
    for i in range(5):
        b.cyl(-1.4 + i * 0.7, -D / 2 + 0.4, 1.05, 0.16, 0.12, 0.28, 'clay' if i % 2 else 'copper', 10)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(sx * (W / 2 - 0.08), sy * (D / 2 - 0.08), 0, 0.1, 0.1, 2.5 if sy < 0 else 2.9, 'darkwood')
    for i in range(6):
        x0 = -W / 2 + W * i / 6
        x1 = -W / 2 + W * (i + 1) / 6
        b.face([(x0, -D / 2 - 0.4, 2.4), (x1, -D / 2 - 0.4, 2.4), (x1, D / 2, 2.95), (x0, D / 2, 2.95)], 'awning' if i % 2 == 0 else 'awningb')
        b.face([(x0, D / 2, 2.95), (x1, D / 2, 2.95), (x1, -D / 2 - 0.4, 2.4), (x0, -D / 2 - 0.4, 2.4)], 'awning' if i % 2 == 0 else 'awningb')
    b.box(0, D / 2 - 0.3, 0, W, 0.6, 1.3, 'planks')
    b.collider(0, -D / 2 + 0.4, 0, W, 0.8, 1.0)


def shop_row(b):
    """An arasta: a row of five stone shops under one tiled roof, each with
    an arched opening, a wooden counter and folding shutters, a deep timber
    eave on brackets over the street (front -y)."""
    L, D, H = 22.0, 6.0, 4.6
    b.box(0, 0, -0.8, L, D, H + 0.8, 'castle')
    quoins(b, L, D, -0.2, H, 'limestone')
    string_course(b, L, D, H - 0.3, 'limestone', 0.1, 0.3)
    for i in range(5):
        c = -L / 2 + L * (i + 0.5) / 5
        with on_side(b, L, D, 0):
            win(b, c, 0.0, 3.0, 3.0, 0.0, -1, 'limestone', 0.3, arch=0.05, sash=False, pane='darkwood')
            b.box(c, -0.45, 0.0, 2.8, 0.7, 0.9, 'planks')
            b.box(c, -0.45, 0.9, 3.0, 0.85, 0.06, 'darkwood')
            for s in (-1, 1):
                q = [(c + s * 1.5, -0.1, 0.0), (c + s * 2.1, -0.6, 0.0), (c + s * 2.1, -0.6, 2.9), (c + s * 1.5, -0.1, 2.9)]
                b.face(q, 'darkwood')
                b.face(q[::-1], 'darkwood')
            b.box(c - 0.6, -0.5, 0.96, 0.5, 0.4, 0.3, 'copper' if i % 2 else 'clay')
            b.box(c + 0.5, -0.5, 0.96, 0.9, 0.5, 0.05, 'carpet' if i % 2 == 0 else 'carpetb')
    eave_brackets(b, -L / 2 + 0.3, L / 2 - 0.3, -D / 2, H + 0.05, -1, 1.1, 'darkwood', 1.2)
    with b.at(0, -0.6, 0):
        hip_roof(b, L, D + 1.2, H + 0.1, 1.6, 'roofclay', 0.5)
    b.collider(0, 0, -0.8, L, D, H + 1.6)


def han(b):
    """A caravanserai (han): two storeys of rooms round a square court with
    arcades on both floors, a lead dome over every room, a tall marble
    gateway with an iron-studded door, a fountain in the court."""
    S, Dp, H1, H2 = 34.0, 7.0, 5.0, 4.2
    H = H1 + H2
    b.box(0, 0, -1.0, S + 1.0, S + 1.0, 1.2, 'limestone')
    for s in range(4):
        with on_side(b, S, S, s):
            # outer wall with small windows
            banded(b, 0, Dp / 2, 0.2, S, Dp, H, 'limestone', 'brick', 1.4, 0.45)
            for i in range(6):
                c = -S / 2 + S * (i + 0.5) / 6
                if s == 0 and abs(c) < 4.0:
                    continue
                win(b, c, 1.6, 0.7, 1.2, 0.0, -1, 'limestone', 0.12, grille='iron', sash=False)
                win(b, c, H1 + 0.9, 0.9, 1.7, 0.0, -1, 'brick', 0.18, arch=0.0001, sash=True)
            # the court side: two arcades
            with b.at(0, Dp + 2.6, 0):
                L = S - 2 * (Dp + 2.6)
                n = 5
                o1 = [(-L / 2 + L * i / n + 0.45, -L / 2 + L * (i + 1) / n - 0.45, 2.8, 0.2) for i in range(n)]
                arched_wall(b, -L / 2 - 2.6, L / 2 + 2.6, -0.4, 0.4, 0.2, H1, o1, 'limestone', None, 'brick', 0.3)
                o2 = [(a, c, H1 + 2.2, 0.2) for a, c, z, k in o1]
                arched_wall(b, -L / 2 - 2.6, L / 2 + 2.6, -0.3, 0.3, H1, H, o2, 'limestone', None, 'brick', 0.25)
                b.box(0, -1.3, H1 - 0.2, L + 5.2, 2.6, 0.3, 'limestone')
                for i in range(n + 1):
                    b.box(-L / 2 + L * i / n, 0.4, H1 + 0.1, 0.06, 0.06, 0.9, 'iron')
                beam(b, (-L / 2, 0.45, H1 + 1.0), (L / 2, 0.45, H1 + 1.0), 0.04, 0.04, 'iron')
            for i in range(6):
                c = -S / 2 + S * (i + 0.5) / 6
                b.cyl(c, Dp / 2, H + 0.2, 2.3, 2.3, 0.5, 'limestone', 10)
                dome(b, c, Dp / 2, H + 0.7, 2.15, 'lead', 14, 4, 1.0, 6, None)
                b.box(c + 1.6, Dp - 0.6, H + 0.2, 0.6, 0.6, 1.8, 'brick')
            b.box(0, Dp / 2, H + 0.2, S, Dp, 0.3, 'limestone', top=True)
    with on_side(b, S, S, 0):
        b.box(0, -0.6, 0.2, 9.0, 1.4, H + 3.0, 'marble')
        arched_wall(b, -3.2, 3.2, -1.32, 0.02, 0.2, H + 1.8, [(-2.0, 2.0, 4.6, 0.25)], 'marble', 'marble', 'brick', 0.45)
        b.box(0, -0.05, 0.2, 4.0, 0.1, 6.4, 'darkwood')
        for zz in (1.0, 2.0, 3.0, 4.0):
            for xx in (-1.4, -0.7, 0.0, 0.7, 1.4):
                sphere(b, xx, -0.12, zz, 0.05, 'iron', 6, 3)
        merlons(b, -4.5, 4.5, -0.6, H + 3.2, 'marble', 0.5, 0.35, 0.7, 1.4)
    b.cyl(0, 0, 0.2, 2.4, 2.4, 0.7, 'marble', 8)
    b.cyl(0, 0, 0.9, 2.2, 2.2, 0.02, 'water', 8)
    tube(b, 0, 0, 0.9, 0.3, 0.2, 1.4, 'marble', 10)
    for s in range(4):
        with on_side(b, S, S, s):
            b.collider(0, Dp / 2 + 1.3, -1.0, S, Dp + 2.6, H + 2.0)


def hammam(b):
    """A bath house: the domed hot room studded with star-shaped glass
    oculi, two small side domes, a tall domed dressing hall with a lantern,
    a marble doorway (front -y)."""
    b.box(0, 0, -1.0, 24.0, 20.0, 1.3, 'limestone')
    with b.at(0, 4.0, 0):
        banded(b, 0, 0, 0.3, 16.0, 11.0, 6.2, 'limestone', 'brick', 1.25, 0.4)
        b.cyl(0, 0, 6.5, 5.0, 5.0, 0.9, 'limestone', 16)
        dome(b, 0, 0, 7.4, 4.8, 'lead', 28, 8, 1.0, 16, 'gild', 0.7)
        for k, (rr, nn) in enumerate(((2.2, 8), (3.6, 12))):
            for i in range(nn):
                a = (i + k * 0.5) / nn * TAU
                zz = 7.4 + math.sqrt(max(4.8 ** 2 - rr ** 2, 0.0)) * 1.0
                tube(b, math.cos(a) * rr, math.sin(a) * rr, zz - 0.2, 0.16, 0.14, 0.45, 'glass', 6)
        for sx in (-1, 1):
            b.cyl(sx * 6.0, 0, 6.5, 2.1, 2.1, 0.4, 'limestone', 12)
            dome(b, sx * 6.0, 0, 6.9, 2.0, 'lead', 16, 5, 1.0, 8, None)
        b.collider(0, 0, -1.0, 16.0, 11.0, 8.0)
    with b.at(0, -5.0, 0):
        banded(b, 0, 0, 0.3, 14.0, 8.0, 7.6, 'limestone', 'brick', 1.25, 0.4)
        b.box(0, 0, 7.9, 14.4, 8.4, 0.3, 'limestone')
        b.cyl(0, 0, 8.2, 3.8, 3.8, 0.9, 'limestone', 16)
        dome(b, 0, 0, 9.1, 3.6, 'lead', 24, 7, 1.0, 12, None)
        tube(b, 0, 0, 12.6, 0.8, 0.8, 1.0, 'glass', 10)
        dome(b, 0, 0, 13.6, 0.85, 'lead', 10, 3, 1.0, 0, 'gild', 0.5)
        with on_side(b, 14.0, 8.0, 0):
            b.box(0, -0.15, 0.3, 4.2, 0.3, 5.0, 'marble')
            win(b, 0, 0.3, 1.8, 3.2, -0.3, -1, 'marble', 0.25, arch=0.2, sash=False, pane='darkwood')
            for c in (-4.5, 4.5):
                win(b, c, 3.0, 1.1, 2.2, 0.0, -1, 'marble', 0.15, grille='iron', sash=False, sill='marble')
        b.collider(0, 0, -1.0, 14.0, 8.0, 9.0)


def round_tower(b):
    """A round watch tower in rough stone (about 50 m): a tapering shaft with
    string courses and slit windows, an arcaded top storey, a timber
    gallery on brackets and a tall lead cone."""
    R0, R1, H = 6.5, 5.8, 33.0
    tube(b, 0, 0, -1.0, R0 + 0.5, R0 + 0.4, 2.2, 'castle', 28, True, True)
    tube(b, 0, 0, 1.2, R0, R1, H - 1.2, 'castle', 28, True, False)
    for k in range(4):
        z = 6.0 + k * 7.0
        r = R0 + (R1 - R0) * (z - 1.2) / (H - 1.2)
        tube(b, 0, 0, z, r + 0.12, r + 0.12, 0.35, 'limestone', 28, True, True)
    for i in range(7):
        a = i / 7 * TAU + 0.4
        z = 8.0 + i * 3.4
        r = R0 + (R1 - R0) * (z - 1.2) / (H - 1.2)
        with b.at(math.cos(a) * r, math.sin(a) * r, 0, a + math.pi / 2):
            win(b, 0, z, 0.35, 1.3, 0.0, 1, 'limestone', 0.12, sash=False)
    b.cyl(0, 0, H, R1 + 1.6, R1 + 1.6, 0.35, 'darkwood', 28)
    for i in range(28):
        a = i / 28 * TAU
        beam(b, (math.cos(a) * R1, math.sin(a) * R1, H - 1.4), (math.cos(a) * (R1 + 1.5), math.sin(a) * (R1 + 1.5), H), 0.07, 0.07, 'darkwood')
        b.box(math.cos(a) * (R1 + 1.45), math.sin(a) * (R1 + 1.45), H + 0.35, 0.1, 0.1, 1.0, 'darkwood', top=False)
    rg = ring(0, 0, H + 1.35, R1 + 1.45, 28)
    for p, q in zip(rg, rg[1:] + rg[:1]):
        beam(b, p, q, 0.05, 0.06, 'darkwood')
    tube(b, 0, 0, H + 0.35, R1 - 0.3, R1 - 0.3, 4.6, 'limestone', 28, True, False)
    for i in range(14):
        a = (i + 0.5) / 14 * TAU
        with b.at(math.cos(a) * (R1 - 0.3), math.sin(a) * (R1 - 0.3), 0, a + math.pi / 2):
            win(b, 0, H + 1.0, 0.9, 2.6, 0.0, 1, 'brick', 0.18, arch=0.0001, sash=True)
    b.cyl(0, 0, H + 4.95, R1 + 0.25, R1 + 0.25, 0.35, 'limestone', 28)
    cone(b, 0, 0, H + 5.3, R1 + 0.6, 11.0, 'lead', 28)
    with b.at(0, -R0, 0):
        win(b, 0, 1.2, 1.6, 2.6, 0.0, -1, 'limestone', 0.3, arch=0.15, sash=False, pane='darkwood')
    b.collider(0, 0, -1.0, R0 * 1.6, R0 * 1.6, H + 6.0)


def palace_gate(b):
    """The palace gate: a marble gatehouse with a deep arched passage (along
    y) between two octagonal towers with drums and tall pointed lead caps; in
    front a portico of six marble columns under a broad eave with a painted
    soffit and a lead roof; tiled panels and a gilt inscription."""
    W, D, H, P = 17.0, 11.0, 11.0, 4.6
    arched_wall(b, -W / 2, W / 2, -D / 2, D / 2, -1.0, H, [(-P / 2, P / 2, 4.6, 0.25)], 'marble', 'marble', 'tileturq', 0.55)
    b.box(0, 0, H, W + 0.6, D + 0.6, 0.4, 'marble')
    for yy, sg in ((-D / 2, -1), (D / 2, 1)):
        for c in (-5.6, 5.6):
            with b.at(0, yy, 0, 0.0 if sg < 0 else math.pi):
                win(b, c if sg < 0 else -c, 1.4, 1.6, 3.0, 0.0, -1, 'gild', 0.12, arch=0.25, sash=False, pane='tileblue')
        b.box(0, yy + sg * 0.12, 8.4, 6.0, 0.2, 0.9, 'gild')
    hip_roof(b, W, D, H + 0.4, 1.6, 'lead', 0.6, 'trim', 'darkwood', ridge=False)
    # the portico
    pd = 4.2
    with b.at(0, -D / 2 - pd / 2, 0):
        for i in range(6):
            x = -W / 2 + 0.8 + (W - 1.6) * i / 5
            b.box(x, -pd / 2 + 0.3, -0.2, 0.9, 0.9, 0.5, 'marble')
            tube(b, x, -pd / 2 + 0.3, 0.3, 0.32, 0.28, 6.0, 'marble', 16)
            b.box(x, -pd / 2 + 0.3, 6.3, 0.9, 0.9, 0.4, 'marble')
        b.box(0, -pd / 2 + 0.3, 6.7, W, 0.5, 0.5, 'darkwood')
        hip_roof(b, W - 0.4, pd, 7.2, 0.9, 'lead', 0.9, 'tileturq', 'darkwood', ridge=False)
        eave_brackets(b, -W / 2 + 0.4, W / 2 - 0.4, -pd / 2 + 0.3, 7.2, -1, 1.2, 'darkwood', 1.0)
        for i in range(6):
            x = -W / 2 + 0.8 + (W - 1.6) * i / 5
            b.collider(x, -pd / 2 + 0.3, -0.2, 0.8, 0.8, 6.9)
    for sx in (-1, 1):
        x = sx * (W / 2 + 3.0)
        b.cyl(x, 0, -1.0, 3.6, 3.6, H + 6.0, 'marble', 8)
        for k in range(3):
            b.cyl(x, 0, 3.0 + k * 4.5, 3.63, 3.63, 0.3, 'limestone', 8)
        apo = 3.6 * math.cos(math.pi / 8)
        for i in range(8):
            a = (i + 0.5) / 8 * TAU
            with b.at(x + math.cos(a) * apo, math.sin(a) * apo, 0, a + math.pi / 2):
                win(b, 0, H + 1.4, 0.7, 2.0, 0.0, 1, 'marble', 0.12, arch=0.25, sash=False, grille='iron')
        b.cyl(x, 0, H + 5.0, 4.0, 4.0, 0.4, 'marble', 16)
        cone(b, x, 0, H + 5.4, 3.9, 12.0, 'lead', 24)
        b.collider(x, 0, -1.0, 6.2, 6.2, H + 7.0)
    for sx in (-1, 1):
        b.collider(sx * (P / 2 + (W / 2 - P / 2) / 2), 0, -1.0, W / 2 - P / 2, D, H + 1.0)
    b.collider(0, 0, 7.0, P, D, H - 7.0 + 2.0)


def cesme(b):
    """A square fountain kiosk: marble faces each with a carved niche, a
    bronze spout and a trough, blind panels with tiles, rounded corner
    grilles (sebil), a wide timber eave and a lead roof with a small central
    dome and four corner domes."""
    S, H = 7.0, 5.0
    b.box(0, 0, -0.5, S + 1.2, S + 1.2, 0.7, 'marble')
    b.box(0, 0, 0.2, S, S, H, 'marble')
    for s in range(4):
        with on_side(b, S, S, s):
            b.box(0, -0.2, 0.2, 2.6, 0.4, 3.8, 'marble')
            arched_wall(b, -1.1, 1.1, -0.42, -0.2, 0.2, 3.6, [(-0.8, 0.8, 2.0, 0.3)], 'marble', 'marble', 'gild', 0.12)
            b.face([(-0.8, -0.19, 0.2), (0.8, -0.19, 0.2), (0.8, -0.19, 3.2), (-0.8, -0.19, 3.2)], 'tileturq')
            beam(b, (0, -0.2, 1.3), (0, -0.55, 1.25), 0.05, 0.05, 'copper')
            b.box(0, -0.75, 0.2, 2.4, 0.6, 0.6, 'marble')
            b.box(0, -0.75, 0.75, 2.2, 0.5, 0.02, 'water')
            for c in (-2.2, 2.2):
                b.face([(c - 0.55, -0.03, 1.2), (c + 0.55, -0.03, 1.2), (c + 0.55, -0.03, 3.6), (c - 0.55, -0.03, 3.6)], 'tileblue')
                b.box(c, -0.06, 1.1, 1.3, 0.1, 0.12, 'gild')
                b.box(c, -0.06, 3.6, 1.3, 0.1, 0.12, 'gild')
    for sx in (-1, 1):
        for sy in (-1, 1):
            tube(b, sx * S / 2, sy * S / 2, 0.2, 0.75, 0.75, H, 'marble', 16)
            for i in range(8):
                a = math.atan2(sy, sx) - 1.0 + i * 0.28
                beam(b, (sx * S / 2 + math.cos(a) * 0.78, sy * S / 2 + math.sin(a) * 0.78, 1.4),
                     (sx * S / 2 + math.cos(a) * 0.78, sy * S / 2 + math.sin(a) * 0.78, 3.6), 0.025, 0.025, 'gild')
    b.box(0, 0, H + 0.2, S + 0.4, S + 0.4, 0.3, 'marble')
    hip_roof(b, S, S, H + 0.5, 0.9, 'lead', 1.6, 'tileturq', 'darkwood', ridge=False)
    b.cyl(0, 0, H + 1.4, 1.5, 1.5, 0.5, 'marble', 12)
    dome(b, 0, 0, H + 1.9, 1.4, 'lead', 16, 5, 1.05, 8, 'gild', 0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            dome(b, sx * (S / 2 + 0.6), sy * (S / 2 + 0.6), H + 0.65, 0.8, 'lead', 12, 4, 1.0, 0, 'gild', 0.3)
    b.collider(0, 0, -0.5, S + 1.0, S + 1.0, H + 1.0)


def obelisk(b):
    """A granite obelisk with a gilt-capped pyramid tip on a stepped marble
    plinth with carved panels."""
    b.box(0, 0, -0.5, 6.0, 6.0, 0.8, 'marble')
    b.box(0, 0, 0.3, 4.8, 4.8, 0.6, 'marble')
    b.box(0, 0, 0.9, 3.4, 3.4, 3.2, 'marble')
    for s in range(4):
        with on_side(b, 3.4, 3.4, s):
            b.box(0, -0.04, 1.4, 2.4, 0.1, 2.2, 'limestone')
    b.box(0, 0, 4.1, 3.8, 3.8, 0.35, 'marble')
    for i in range(4):
        a = i * math.pi / 2 + math.pi / 4
        b.cyl(math.cos(a) * 1.7, math.sin(a) * 1.7, 4.45, 0.3, 0.3, 0.5, 'copper', 10)
    base, top, H = 1.25, 0.82, 19.0
    z0 = 4.95
    p0 = [(-base, -base, z0), (base, -base, z0), (base, base, z0), (-base, base, z0)]
    p1 = [(-top, -top, z0 + H), (top, -top, z0 + H), (top, top, z0 + H), (-top, top, z0 + H)]
    band(b, p0, p1, 'granite')
    apex = (0, 0, z0 + H + 1.6)
    for i in range(4):
        b.face([p1[i], p1[(i + 1) % 4], apex], 'gild')
    for s in range(4):
        with b.at(0, 0, 0, s * math.pi / 2):
            for k in range(7):
                zz = z0 + 2.0 + k * 2.3
                w = base - (base - top) * (zz - z0) / H
                b.box(0, -w - 0.01, zz, w * 0.8, 0.04, 1.4, 'black')
    b.collider(0, 0, -0.5, 6.0, 6.0, 5.0)
    b.collider(0, 0, 4.4, 2.6, 2.6, H + 1.6)


# ------------------------------------------------------------------ houses
def konak(b, W, D, floors, wood, seed, cumba=True, shop=False, side_win=True, door_x=0.0, roof_h=None):
    """An Ottoman town house (front -y): a rubble-stone ground floor with a
    stone-framed double door and barred windows (or shop fronts with
    shutters), timber upper floors jettied over the street on brackets,
    weatherboarding painted `wood` with white corner boards and floor bands,
    rows of tall sash windows (some behind wooden lattices), a bay window on
    angled braces, broad eaves with a soffit, a hipped clay-tile roof with
    ridge and hip tiles, brick chimneys."""
    rnd = random.Random(seed)
    G = 3.1
    b.box(0, 0, -0.8, W, D, G + 0.8, 'castle')
    quoins(b, W, D, -0.2, G, 'limestone')
    string_course(b, W, D, G - 0.2, 'limestone', 0.06, 0.2)
    with on_side(b, W, D, 0):
        if shop:
            n = max(1, int(W / 3.0))
            for i in range(n):
                c = -W / 2 + W * (i + 0.5) / n
                win(b, c, 0.0, 2.2, 2.4, 0.0, -1, 'limestone', 0.22, sash=False, pane='darkwood')
                b.box(c, -0.35, 0.0, 2.0, 0.5, 0.85, 'planks')
                for s in (-1, 1):
                    q = [(c + s * 1.1, -0.1, 0.05), (c + s * 1.7, -0.5, 0.05), (c + s * 1.7, -0.5, 2.3), (c + s * 1.1, -0.1, 2.3)]
                    b.face(q, 'darkwood')
                    b.face(q[::-1], 'darkwood')
            b.box(0, -0.9, 2.55, W - 0.4, 1.6, 0.08, 'awning' if seed % 2 else 'awningb')
        else:
            win(b, door_x, 0.0, 1.5, 2.3, 0.0, -1, 'limestone', 0.28, sash=False, pane='darkwood', hood='limestone')
            for s in (-1, 1):
                for zz in (0.25, 1.2):
                    b.box(door_x + s * 0.38, -0.06, zz, 0.6, 0.05, 0.8, 'darkwood')
            sphere(b, door_x + 0.15, -0.1, 1.15, 0.04, 'copper', 6, 3)
            for c in (-W / 2 + 1.3, W / 2 - 1.3):
                if abs(c - door_x) > 1.6:
                    win(b, c, 1.2, 0.7, 1.0, 0.0, -1, 'limestone', 0.14, grille='iron', sash=False)
    # upper floors
    FH = 2.85
    jut = 0.7
    z = G
    w, d, yc = W + 0.2, D + jut, -jut / 2
    for f in range(floors):
        # joist ends and brackets under the jetty
        if f == 0:
            for i in range(int(W / 0.6) + 1):
                x = -W / 2 + 0.1 + i * (W - 0.2) / int(W / 0.6)
                b.box(x, -D / 2 - jut / 2, z, 0.12, jut, 0.16, 'darkwood')
            for i in range(int(W / 1.6) + 1):
                x = -W / 2 + 0.15 + i * (W - 0.3) / max(1, int(W / 1.6))
                beam(b, (x, -D / 2, z - 0.9), (x, -D / 2 - jut + 0.05, z - 0.02), 0.06, 0.06, 'darkwood')
        with b.at(0, yc, 0):
            b.box(0, 0, z, w + 0.06, d + 0.06, 0.2, 'trim')
            b.box(0, 0, z + 0.2, w, d, FH - 0.2, wood)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    b.box(sx * (w / 2 - 0.06), sy * (d / 2 - 0.06), z + 0.2, 0.2, 0.2, FH - 0.2, 'trim', top=False)
            for s in (0, 1, 2, 3):
                if s >= 2 and not side_win:
                    continue
                L = side_len(w, d, s)
                n = max(1, int((L - 0.6) / 1.3))
                if s >= 2:
                    n = max(1, n - 1)
                with on_side(b, w, d, s):
                    for i in range(n):
                        c = -L / 2 + L * (i + 0.5) / n
                        if s == 0 and cumba and abs(c) < 2.0:
                            continue
                        lat = (rnd.random() < 0.25) and f == floors - 1
                        win(b, c, z + 0.75, 0.78, 1.5, 0.0, -1, 'trim', 0.09, lattice=lat, sill='trim',
                            shutters=None if rnd.random() < 0.7 else 'darkwood')
        z += FH
        w += 0.0
    top = z
    # the bay window (cumba) on the upper floors
    if cumba and floors >= 1:
        cw, cp = min(3.6, W * 0.42), 0.95
        z0 = G + 0.2
        z1 = top - 0.1
        yf = -D / 2 - jut
        fa, fb = (-cw / 2 + 0.45, yf - cp), (cw / 2 - 0.45, yf - cp)
        ba, bb = (-cw / 2, yf), (cw / 2, yf)
        for (p, q) in ((ba, fa), (fa, fb), (fb, bb)):
            uvface(b, [(p[0], p[1], z0), (q[0], q[1], z0), (q[0], q[1], z1), (p[0], p[1], z1)], wood)
        b.face([(ba[0], ba[1], z0), (bb[0], bb[1], z0), (fb[0], fb[1], z0), (fa[0], fa[1], z0)], wood)
        b.face([(fa[0], fa[1], z1), (fb[0], fb[1], z1), (bb[0], bb[1], z1), (ba[0], ba[1], z1)], wood)
        for p in (fa, fb):
            b.box(p[0], p[1], z0, 0.16, 0.16, z1 - z0, 'trim', top=False)
        for x in (fa[0] + 0.1, fb[0] - 0.1):
            beam(b, (x, yf, z0 - 1.0), (x, yf - cp + 0.1, z0), 0.07, 0.07, 'darkwood')
        for f in range(floors):
            zz = G + f * FH + 0.75
            with b.at(0, yf - cp, 0):
                win(b, -0.55, zz, 0.7, 1.5, 0.0, -1, 'trim', 0.08, sill='trim')
                win(b, 0.55, zz, 0.7, 1.5, 0.0, -1, 'trim', 0.08, sill='trim')
            for sx, (p, q) in ((-1, (ba, fa)), (1, (fb, bb))):
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                ang = math.atan2(q[1] - p[1], q[0] - p[0])
                with b.at(mx, my, 0, ang):
                    win(b, 0, zz, 0.45, 1.5, 0.0, -1, 'trim', 0.07, sill='trim', sash=False)
            b.box(0, (yf + yf - cp) / 2, G + (f + 1) * FH - 0.1, cw, cp, 0.12, 'trim', top=False)
    # roof, eaves, chimneys
    rh = roof_h if roof_h is not None else min(W + 0.2, D + jut) * 0.24
    with b.at(0, -jut / 2, 0):
        hip_roof(b, W + 0.2, D + jut, top, rh, 'roofclay', 0.85, 'trim', 'darkwood')
    for k in range(1 if W < 9 else 2):
        cx = (W / 2 - 1.2) * (1 if k == 0 else -1) * (0.6 if k else 1.0)
        cy = D / 4
        b.box(cx, cy, top - 0.5, 0.65, 0.65, rh + 1.6, 'brick')
        b.box(cx, cy, top + rh + 1.1, 0.85, 0.85, 0.12, 'limestone')
        b.box(cx, cy, top + rh + 1.22, 0.5, 0.5, 0.25, 'brick')
    b.collider(0, 0, -0.8, W, D, G + 0.8)
    b.collider(0, -jut / 2, G, W + 0.2, D + jut, top - G + 1.0)


def konak_1(b):
    konak(b, 8.0, 7.5, 1, 'wood_ochre', 1, True)


def konak_2(b):
    konak(b, 9.5, 8.0, 2, 'wood_oxblood', 2, True)


def konak_3(b):
    konak(b, 7.0, 8.0, 2, 'wood_cream', 3, False, False, False, -1.6)


def konak_4(b):
    konak(b, 10.5, 8.5, 2, 'wood_slate', 4, True, True)


def konak_5(b):
    konak(b, 6.5, 7.0, 1, 'wood_oxblood', 5, False, True, False)


def konak_6(b):
    konak(b, 12.0, 9.0, 2, 'wood_cream', 6, True, False, True, 2.5)


def konak_7(b):
    konak(b, 8.5, 7.0, 1, 'wood_slate', 7, True, False, True, -2.0)


def konak_8(b):
    konak(b, 9.0, 7.5, 2, 'wood_ochre', 8, True, True, False)


# ------------------------------------------------------------------ small things
def oil_lamp(b):
    """A cast-iron lamp post: fluted shaft on a stone base, a glazed lantern
    with a domed cap (the game hangs its light at 3.3 m)."""
    b.box(0, 0, -0.3, 0.6, 0.6, 0.55, 'limestone')
    tube(b, 0, 0, 0.25, 0.12, 0.09, 0.4, 'iron', 10)
    tube(b, 0, 0, 0.65, 0.07, 0.05, 2.25, 'iron', 10)
    tube(b, 0, 0, 2.9, 0.1, 0.18, 0.12, 'iron', 10)
    for i in range(6):
        a = i / 6 * TAU
        beam(b, (math.cos(a) * 0.18, math.sin(a) * 0.18, 3.0), (math.cos(a) * 0.22, math.sin(a) * 0.22, 3.6), 0.015, 0.015, 'iron')
    tube(b, 0, 0, 3.0, 0.17, 0.21, 0.6, 'paper', 6, False, True)
    tube(b, 0, 0, 3.6, 0.26, 0.0, 0.3, 'iron', 10, True, False)
    sphere(b, 0, 0, 3.95, 0.05, 'iron', 6, 3)
    b.collider(0, 0, -0.3, 0.5, 0.5, 4.0)


def cypress(b):
    """A cypress: a dense dark flame of foliage, lumpy, on a short trunk."""
    rnd = random.Random(4)
    tube(b, 0, 0, -0.2, 0.2, 0.14, 1.5, 'cypressbark', 8)
    H, rings, n = 12.0, 16, 12
    prev = None
    with b.smoothed():
        for k in range(rings + 1):
            t = k / rings
            r = 1.35 * math.sin(math.pi * min(1.0, t * 1.15 + 0.1)) ** 0.7 * (1.0 - 0.45 * t)
            if k == rings:
                r = 0.03
            pts = [(math.cos(i / n * TAU) * r * (1.0 + rnd.uniform(-0.16, 0.16)),
                    math.sin(i / n * TAU) * r * (1.0 + rnd.uniform(-0.16, 0.16)), 1.0 + t * H) for i in range(n)]
            if prev:
                band(b, prev, pts, 'cypress')
            prev = pts
    b.collider(0, 0, -0.2, 0.5, 0.5, 3.0)


# ------------------------------------------------------------------ the ravine
def brazier(b):
    """An iron brazier on three legs with glowing coals (the game lights it)."""
    for i in range(3):
        a = i / 3 * TAU
        beam(b, (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.0), (math.cos(a) * 0.3, math.sin(a) * 0.3, 1.05), 0.04, 0.04, 'iron')
    b.cyl(0, 0, 0.95, 0.3, 0.55, 0.35, 'iron', 12)
    b.cyl(0, 0, 1.28, 0.5, 0.5, 0.02, 'ember', 12)
    for i in range(7):
        a = i / 7 * TAU
        b.box(math.cos(a) * 0.25, math.sin(a) * 0.25, 1.26, 0.18, 0.14, 0.1, 'black')
    b.collider(0, 0, 0.0, 0.8, 0.8, 1.3)


def hanging_cage(b):
    """A gibbet: a crooked timber post and arm with an iron cage on a chain."""
    beam(b, (0, 0, -0.5), (0.15, 0, 5.2), 0.16, 0.16, 'darkwood')
    beam(b, (0.1, 0, 5.0), (2.2, 0, 5.15), 0.12, 0.12, 'darkwood')
    beam(b, (0.1, 0, 4.0), (1.0, 0, 5.05), 0.07, 0.07, 'darkwood')
    beam(b, (2.0, 0, 5.1), (2.0, 0, 4.0), 0.02, 0.02, 'iron')
    cz = 2.2
    for i in range(8):
        a = i / 8 * TAU
        beam(b, (2.0 + math.cos(a) * 0.5, math.sin(a) * 0.5, cz), (2.0 + math.cos(a) * 0.45, math.sin(a) * 0.45, cz + 1.7), 0.025, 0.025, 'iron')
    for z in (cz, cz + 0.85, cz + 1.7):
        rg = ring(2.0, 0, z, 0.5 if z < cz + 1.6 else 0.45, 8)
        for p, q in zip(rg, rg[1:] + rg[:1]):
            beam(b, p, q, 0.03, 0.03, 'iron')
    beam(b, (2.0, 0, cz + 1.7), (2.0, 0, 4.0), 0.02, 0.02, 'iron')
    b.collider(0, 0, -0.5, 0.5, 0.5, 5.5)


def ravine_post(b):
    """A ruined watch post on the ravine track: a broken stone tower stump,
    a fallen palisade, a torn banner."""
    rnd = random.Random(8)
    b.box(0, 0, -1.0, 5.0, 5.0, 1.2, 'castle')
    for i, h in enumerate((5.2, 3.4, 4.6, 2.2)):
        a = i / 4 * TAU + math.pi / 4
        with b.at(math.cos(a) * 1.75, math.sin(a) * 1.75, 0, a):
            b.box(0, 0, 0.2, 1.4, 1.4, h, 'castle')
    for i in range(7):
        x = -3.5 + i * 1.0
        beam(b, (x, 4.0, -0.3), (x + rnd.uniform(-0.3, 0.3), 4.0 + rnd.uniform(-0.4, 0.4), 2.2 + rnd.uniform(-0.8, 0.5)), 0.12, 0.12, 'darkwood')
    beam(b, (2.6, -2.6, -0.3), (2.6, -2.6, 5.5), 0.07, 0.07, 'darkwood')
    b.face([(2.6, -2.6, 5.4), (2.6, -1.0, 5.2), (2.6, -1.3, 3.8), (2.6, -2.6, 3.9)], 'cloth')
    b.face([(2.6, -2.6, 3.9), (2.6, -1.3, 3.8), (2.6, -1.0, 5.2), (2.6, -2.6, 5.4)], 'cloth')
    b.collider(0, 0, -1.0, 5.0, 5.0, 5.0)


BUILD = {f.__name__: f for f in (
    land_wall, tower_sq, tower_oct, outer_wall, outer_tower, great_gate, side_gate,
    grand_mosque, small_mosque, graves, bazaar, bazaar_stall, shop_row, han, hammam, round_tower,
    palace_gate, cesme, obelisk, konak_1, konak_2, konak_3, konak_4, konak_5, konak_6, konak_7, konak_8,
    oil_lamp, cypress, brazier, hanging_cage, ravine_post)}

# the first Constantinople's models, now replaced (removed from the manifest)
RETIRED = ['byz_wall', 'byz_tower', 'byz_gate', 'house_ochre', 'house_rose', 'house_blue', 'house_shop',
           'house_white', 'sebil']

if __name__ == "__main__":
    A.BUILD = BUILD
    A.SOURCE = 'tools/pc/build_ottoman.py'
    A.main()
    import json
    man_p = os.path.join(A.OUT, 'architecture.json')
    man = json.load(open(man_p))
    for k in RETIRED:
        man.pop(k, None)
        for ext in ('.glb', '.glb.import'):
            p = os.path.join(A.OUT, k + ext)
            if os.path.exists(p):
                os.remove(p)
    json.dump(man, open(man_p, 'w'), indent=1)
