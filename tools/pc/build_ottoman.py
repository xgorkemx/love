"""Project-original models for Constantinople, the Ottoman city at the end of
the Nightshade Ravine, and for the ravine itself.

  - the land walls: banded limestone and brick curtain walls, towers with
    crenellations, and the great gate (twin marble towers round a tall arch);
  - the grand mosque: a square prayer hall under a central dome on a
    windowed drum, half domes, corner domes and buttress turrets, a court
    with a domed portico and an ablution fountain, four slender minarets
    with balconies and lead caps;
  - a neighbourhood mosque, a covered bazaar under rows of lead domes, a
    domed bath house, a round watch tower, the palace gate with its two
    pointed towers, an obelisk on its plinth, a street fountain (sebil);
  - Ottoman timber houses (stone ground floor, jettied upper floors with
    bay windows, low hipped clay roofs) in three plans, bazaar stalls,
    oil-lamp posts, cypresses;
  - for the ravine: iron braziers, a hanged cage, a ruined watch post.

Same pipeline as build_architecture.py (its builder and exporter): real-world
UVs, material slots named after the PBR sets (sandstone, marble, brick,
plaster, darkwood, planks, granite, paving, castle; roofclay and the plaster
tints are aliases the game maps onto the same textures) or flat colours, box
colliders written to architecture.json. Every shape is drawn here; nothing is
copied from a real building's plans.

Run: blender -b --factory-startup --python tools/pc/build_ottoman.py [-- names]
"""
import bpy, math, os, sys, random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_architecture as A
from build_architecture import B, beam

A.FLAT.update({            # linear colours (glTF base colours are linear)
    'lead': ((0.075, 0.085, 0.095), 0.5, 0.45),
    'tileblue': ((0.02, 0.12, 0.42), 0.25, 0.0),
    'tileturq': ((0.03, 0.32, 0.34), 0.25, 0.0),
    'cypress': ((0.012, 0.045, 0.02), 0.85, 0.0),
    'cypressbark': ((0.09, 0.05, 0.03), 0.9, 0.0),
    'water': ((0.03, 0.08, 0.09), 0.1, 0.0),
    'awning': ((0.5, 0.06, 0.05), 0.85, 0.0),
    'awningb': ((0.75, 0.66, 0.45), 0.85, 0.0),
    'carpet': ((0.32, 0.04, 0.05), 0.9, 0.0),
    'carpetb': ((0.05, 0.12, 0.3), 0.9, 0.0),
})

TAU = 2 * math.pi


# ------------------------------------------------------------------ shapes
def ring_pts(cx, cy, z, r, n, a0=0.0):
    return [(cx + math.cos(a0 + i / n * TAU) * r, cy + math.sin(a0 + i / n * TAU) * r, z) for i in range(n)]


def band(b, lo, hi, m, close=True):
    """Side faces between two rings of points (same count), facing out."""
    n = len(lo)
    rng = range(n) if close else range(n - 1)
    circ = 0.0
    for i in rng:
        j = (i + 1) % n
        a, c = lo[i], lo[j]
        seg = math.dist(a[:2], c[:2])
        h = hi[i][2] - lo[i][2]
        b.face([a, c, hi[j], hi[i]], m, [(circ, a[2]), (circ + seg, c[2]), (circ + seg, hi[j][2]), (circ, hi[i][2])])
        circ += seg


def dome(b, cx, cy, z0, r, m='lead', n=20, rings=7, rise=1.0, finial='gold', fin_h=None, part=1.0, a0=0.0, a1=TAU):
    """A dome on (cx, cy, z0): rise 1 is a hemisphere, more for the slightly
    pointed Ottoman profile. part < 1 leaves an opening on top (unused).
    a0..a1: the arc of the base (a half dome is pi wide)."""
    full = abs(a1 - a0 - TAU) < 1e-6
    cols = n if full else n + 1
    prev = None
    for k in range(rings + 1):
        t = k / rings * (math.pi / 2) * part
        rr = r * math.cos(t)
        z = z0 + r * rise * math.sin(t)
        if k == rings:
            rr = max(rr, 0.0)
        pts = [(cx + math.cos(a0 + (a1 - a0) * i / (n if full else n)) * rr,
                cy + math.sin(a0 + (a1 - a0) * i / (n if full else n)) * rr, z) for i in range(cols)]
        if prev is not None:
            band(b, prev, pts, m, close=full)
        prev = pts
    if finial:
        top = z0 + r * rise
        fh = fin_h if fin_h is not None else max(0.6, r * 0.22)
        b.cyl(cx, cy, top - 0.05, r * 0.05 + 0.06, r * 0.03 + 0.04, fh * 0.55, finial, 8)
        b.cyl(cx, cy, top + fh * 0.5, r * 0.06 + 0.08, 0.0, fh * 0.5, finial, 8)
        # the crescent: a thin bent bar
        cr = fh * 0.32
        pts = [(cx + math.sin(a) * cr, cy, top + fh * 1.05 + math.cos(a) * cr) for a in [-2.2 + i * 0.55 for i in range(9)]]
        for p, q in zip(pts, pts[1:]):
            beam(b, p, q, 0.035, 0.035, finial)


def cone(b, cx, cy, z0, r, h, m='lead', n=12, finial='gold'):
    b.cyl(cx, cy, z0, r, 0.0, h, m, n)
    if finial:
        b.cyl(cx, cy, z0 + h - 0.1, 0.07, 0.04, 1.4, finial, 6)
        b.cyl(cx, cy, z0 + h + 0.7, 0.16, 0.0, 0.5, finial, 6)


def arch_pts(x0, x1, zs, ze, n=8, pointed=0.0):
    """Outline (x, z) of an arch: jambs from zs to the springing ze, then a
    round (pointed > 0: an Ottoman pointed) head."""
    w = (x1 - x0) / 2
    cx = (x0 + x1) / 2
    head = []
    for i in range(n + 1):
        a = math.pi - i / n * math.pi
        x = cx + math.cos(a) * w
        z = ze + math.sin(a) * w * (1.0 + pointed)
        if pointed and 0 < i < n:
            z += math.sin(a) ** 6 * w * pointed * 0.3
        head.append((x, z))
    return [(x0, zs)] + head + [(x1, zs)]


def niche(b, x0, x1, zs, ze, y, m='black', face=-1, pointed=0.25, frame=None, fw=0.25):
    """A flat dark arched opening on a wall plane at y (facing -y when
    face=-1, +y when face=1), drawn just proud of it; with frame, a voussoir
    border of that material round it."""
    eps = 0.03 * face
    pts = arch_pts(x0, x1, zs, ze, 8, pointed)
    poly = [(x, y + eps, z) for x, z in pts]
    if face < 0:
        poly = poly[::-1]
    b.face(poly, m)
    if frame:
        outer = arch_pts(x0 - fw, x1 + fw, zs, ze, 8, pointed)
        inner = pts
        for i in range(len(inner) - 1):
            q = [(inner[i][0], y + eps * 1.5, inner[i][1]), (inner[i + 1][0], y + eps * 1.5, inner[i + 1][1]),
                 (outer[i + 1][0], y + eps * 1.5, outer[i + 1][1]), (outer[i][0], y + eps * 1.5, outer[i][1])]
            b.face(q if face > 0 else q[::-1], frame)


def banded(b, cx, cy, z0, sx, sy, sz, stone='sandstone', brick='brick', course=1.5, bh=0.42, top=True):
    """A box built in courses: stone, then a band of brick, and so on."""
    z = z0
    k = 0
    while z < z0 + sz - 1e-3:
        h = min(course if k % 2 == 0 else bh, z0 + sz - z)
        b.box(cx, cy, z, sx, sy, h, stone if k % 2 == 0 else brick, top=(top and z + h >= z0 + sz - 1e-3))
        z += h
        k += 1


def merlons(b, x0, x1, y, z, m, w=0.9, gap=0.8, h=1.1, t=0.6):
    n = max(1, int((x1 - x0) / (w + gap)))
    step = (x1 - x0) / n
    for i in range(n):
        b.box(x0 + step * (i + 0.5), y, z, w, t, h, m)


def hip_roof(b, W, D, z, h, m='roofclay', over=0.8, fascia='darkwood'):
    """A low hipped roof with broad eaves (ridge along the longer side)."""
    x0, x1, y0, y1 = -W / 2 - over, W / 2 + over, -D / 2 - over, D / 2 + over
    if W >= D:
        r = (y1 - y0) / 2
        rx0, rx1 = x0 + r, x1 - r
        top = [(rx0, 0, z + h), (rx1, 0, z + h)]
        b.face([(x0, y0, z), (x1, y0, z), (rx1, 0, z + h), (rx0, 0, z + h)], m)
        b.face([(x1, y1, z), (x0, y1, z), (rx0, 0, z + h), (rx1, 0, z + h)], m)
        b.face([(x1, y0, z), (x1, y1, z), (rx1, 0, z + h)], m)
        b.face([(x0, y1, z), (x0, y0, z), (rx0, 0, z + h)], m)
    else:
        r = (x1 - x0) / 2
        ry0, ry1 = y0 + r, y1 - r
        b.face([(x1, y0, z), (x1, y1, z), (0, ry1, z + h), (0, ry0, z + h)], m)
        b.face([(x0, y1, z), (x0, y0, z), (0, ry0, z + h), (0, ry1, z + h)], m)
        b.face([(x0, y0, z), (x1, y0, z), (0, ry0, z + h)], m)
        b.face([(x1, y1, z), (x0, y1, z), (0, ry1, z + h)], m)
    # underside of the eaves and a thin fascia
    b.face([(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)], fascia)
    b.box(0, y0 + 0.05, z - 0.18, x1 - x0, 0.1, 0.18, fascia, top=False)
    b.box(0, y1 - 0.05, z - 0.18, x1 - x0, 0.1, 0.18, fascia, top=False)
    b.box(x0 + 0.05, 0, z - 0.18, 0.1, y1 - y0, 0.18, fascia, top=False)
    b.box(x1 - 0.05, 0, z - 0.18, 0.1, y1 - y0, 0.18, fascia, top=False)


def minaret(b, x, y, z0, h=50.0, r=1.5, m='marble', galleries=2):
    """A pencil minaret: a square base, a twelve-sided shaft, one or two
    balconies on corbels with a railing, a narrower top and a lead cone."""
    b.box(x, y, z0, r * 2.6, r * 2.6, 6.0, m)
    b.cyl(x, y, z0 + 6.0, r * 1.3, r, 1.2, m, 12)
    shaft_top = z0 + h * 0.78
    gz = [z0 + h * (0.55 if galleries > 1 else 0.7), z0 + h * 0.74][-galleries:]
    z = z0 + 7.2
    rr = r
    for g in gz:
        b.cyl(x, y, z, rr, rr, g - z, m, 12)
        b.cyl(x, y, g - 0.9, rr, rr * 1.75, 0.9, m, 12)          # corbels
        b.cyl(x, y, g, rr * 1.75, rr * 1.75, 0.2, m, 16)          # floor
        for i in range(16):                                        # railing posts
            a = i / 16 * TAU
            b.box(x + math.cos(a) * rr * 1.68, y + math.sin(a) * rr * 1.68, g + 0.2, 0.12, 0.12, 0.95, m, top=False)
        ring = ring_pts(x, y, g + 1.1, rr * 1.7, 16)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            beam(b, p, q, 0.07, 0.07, m)
        z = g + 0.2
        rr = rr * 0.86
    b.cyl(x, y, z, rr, rr, shaft_top - z, m, 12)
    b.cyl(x, y, shaft_top, rr * 1.08, rr * 1.08, 0.3, m, 12)
    cone(b, x, y, shaft_top + 0.3, rr * 1.12, h * 0.2, 'lead', 12)
    b.collider(x, y, z0, r * 2.6, r * 2.6, 7.0)
    b.collider(x, y, z0 + 7.0, r * 1.6, r * 1.6, h * 0.7)


def windows_row(b, W, D, z, h, n, m='black', frame='marble', pointed=0.3, sides=(0, 1, 2, 3), w=1.1):
    """n arched windows along each of the given sides of a W x D block
    (0: -y, 1: +y, 2: -x, 3: +x)."""
    for s in sides:
        L = W if s < 2 else D
        for i in range(n):
            c = -L / 2 + L * (i + 0.5) / n
            if s == 0:
                niche(b, c - w / 2, c + w / 2, z, z + h - w / 2, -D / 2, m, -1, pointed, frame, 0.18)
            elif s == 1:
                niche(b, c - w / 2, c + w / 2, z, z + h - w / 2, D / 2, m, 1, pointed, frame, 0.18)
            else:
                with b.at(-W / 2 if s == 2 else W / 2, 0, 0, -math.pi / 2 if s == 2 else math.pi / 2):
                    niche(b, c - w / 2, c + w / 2, z, z + h - w / 2, 0, m, -1, pointed, frame, 0.18)


# ------------------------------------------------------------------ land walls
def byz_wall(b):
    """A 22 m curtain of the land walls (outer face -y): banded masonry, a
    wall walk, merlons on the outside, a low inner parapet."""
    L, T, H = 22.0, 4.6, 10.5
    banded(b, 0, 0, -1.0, L, T, H + 1.0, 'sandstone', 'brick', 1.45, 0.4)
    b.box(0, -T / 2 + 0.2, H - 0.1, L, 0.5, 0.25, 'sandstone')
    merlons(b, -L / 2, L / 2, -T / 2 + 0.3, H, 'sandstone', 1.0, 0.75, 1.25, 0.6)
    b.box(0, T / 2 - 0.25, H, L, 0.5, 0.75, 'sandstone')
    # a few drain slits and a blind arcade at the foot of the outer face
    for i in range(4):
        c = -L / 2 + L * (i + 0.5) / 4
        niche(b, c - 1.6, c + 1.6, 0.4, 3.6, -T / 2, 'brick', -1, 0.0)
        niche(b, c - 0.18, c + 0.18, 6.2, 7.2, -T / 2, 'black', -1, 0.0)
    b.collider(0, 0, -1.0, L, T, H + 2.3)


def byz_tower(b):
    """A square wall tower, 12 m wide and 17 m high, banded, with arched
    windows under the battlements."""
    W, H = 12.0, 17.0
    banded(b, 0, 0, -1.0, W, W, H + 1.0, 'sandstone', 'brick', 1.45, 0.4)
    b.box(0, 0, H, W + 0.5, W + 0.5, 0.3, 'sandstone')
    for s in range(4):
        with b.at(0, 0, 0, s * math.pi / 2):
            merlons(b, -W / 2, W / 2, -W / 2 + 0.05, H + 0.3, 'sandstone', 1.0, 0.8, 1.3, 0.6)
            niche(b, -2.3, -0.9, 11.2, 13.4, -W / 2, 'black', -1, 0.0, 'brick', 0.3)
            niche(b, 0.9, 2.3, 11.2, 13.4, -W / 2, 'black', -1, 0.0, 'brick', 0.3)
            niche(b, -0.25, 0.25, 6.0, 7.4, -W / 2, 'black', -1, 0.0)
    b.collider(0, 0, -1.0, W, W, H + 2.6)


def byz_gate(b):
    """The great gate (passage along y): two marble towers round a tall
    arched passage, the arch framed in brick and marble, an inscription
    panel and a gilt boss above it."""
    TW, TH, P = 11.0, 21.0, 7.0          # tower width, height; passage width
    D = 13.0
    for sx in (-1, 1):
        cx = sx * (P / 2 + 2.0 + TW / 2)
        banded(b, cx, 0, -1.0, TW, TW + 1.0, TH + 1.0, 'marble', 'brick', 2.2, 0.35)
        b.box(cx, 0, TH, TW + 0.6, TW + 1.6, 0.35, 'marble')
        for s in range(4):
            with b.at(cx, 0, 0, s * math.pi / 2):
                merlons(b, -TW / 2, TW / 2, -(TW + (1.0 if s % 2 == 0 else 0.0)) / 2 + 0.05, TH + 0.35, 'marble', 1.0, 0.8, 1.3, 0.6)
        for face in (-1, 1):
            niche(b, cx - 1.4, cx + 1.4, 12.5, 15.5, face * (TW + 1.0) / 2, 'black', face, 0.0, 'brick', 0.35)
        b.collider(cx, 0, -1.0, TW, TW + 1.0, TH + 2.6)
    # the arch block between the towers
    span = P + 4.0
    Hb = 16.0
    for sx in (-1, 1):
        b.box(sx * (P / 2 + 1.0), 0, -1.0, 2.0, D, Hb + 1.0, 'marble')         # piers
        b.collider(sx * (P / 2 + 1.0), 0, -1.0, 2.0, D, Hb + 1.0)
    spring = 9.0
    # vault and the wall above it, in thin slices so the arch is open
    n = 10
    for i in range(n):
        a0 = math.pi - i / n * math.pi
        a1 = math.pi - (i + 1) / n * math.pi
        x0, x1 = math.cos(a0) * P / 2, math.cos(a1) * P / 2
        z0, z1 = spring + math.sin(a0) * P / 2, spring + math.sin(a1) * P / 2
        # soffit
        b.face([(x0, -D / 2, z0), (x1, -D / 2, z1), (x1, D / 2, z1), (x0, D / 2, z0)], 'brick')
        for yy, f in ((-D / 2, -1), (D / 2, 1)):
            q = [(x0, yy, z0), (x1, yy, z1), (x1, yy, Hb), (x0, yy, Hb)]
            b.face(q if f > 0 else q[::-1], 'marble')
    b.box(0, 0, Hb, span, D, 0.4, 'marble')
    merlons(b, -span / 2, span / 2, -D / 2 + 0.3, Hb + 0.4, 'marble', 0.9, 0.7, 1.2, 0.6)
    merlons(b, -span / 2, span / 2, D / 2 - 0.3, Hb + 0.4, 'marble', 0.9, 0.7, 1.2, 0.6)
    for face in (-1, 1):
        yy = face * D / 2
        # voussoirs: alternating brick and marble round the arch
        for i in range(12):
            a0 = math.pi - i / 12 * math.pi
            a1 = math.pi - (i + 1) / 12 * math.pi
            r0, r1 = P / 2, P / 2 + 1.0
            q = [(math.cos(a0) * r0, yy + face * 0.04, spring + math.sin(a0) * r0), (math.cos(a1) * r0, yy + face * 0.04, spring + math.sin(a1) * r0),
                 (math.cos(a1) * r1, yy + face * 0.04, spring + math.sin(a1) * r1), (math.cos(a0) * r1, yy + face * 0.04, spring + math.sin(a0) * r1)]
            b.face(q if face > 0 else q[::-1], 'brick' if i % 2 == 0 else 'sandstone')
        q = [(-3.0, yy + face * 0.05, 13.6), (3.0, yy + face * 0.05, 13.6), (3.0, yy + face * 0.05, 15.2), (-3.0, yy + face * 0.05, 15.2)]
        b.face(q if face > 0 else q[::-1], 'granite')
        with b.at(0, yy + face * 0.15, 0):
            b.box(0, 0, 14.05, 0.9, 0.2, 0.9, 'gold')
    b.collider(0, 0, spring + P / 2, span, D, Hb - spring - P / 2 + 1.6)


# ------------------------------------------------------------------ mosques
def grand_mosque(b):
    """The great mosque (front, the court's gate, towards -y): prayer hall
    34 x 34 m under a 12 m central dome on a windowed drum, half domes east
    and west, corner domes, turrets; a court with a domed portico on three
    sides and a fountain; four minarets."""
    HW, HY = 34.0, 12.0            # hall width; hall centre y
    WH = 14.0                      # hall wall height
    with b.at(0, HY, 0):
        b.box(0, 0, -1.0, HW + 1.2, HW + 1.2, 1.4, 'granite')
        b.box(0, 0, 0.4, HW, HW, WH - 0.4, 'sandstone')
        windows_row(b, HW, HW, 2.0, 3.2, 6, 'black', 'marble', 0.0, (1, 2, 3))
        windows_row(b, HW, HW, 7.0, 3.8, 6, 'black', 'marble', 0.35, (1, 2, 3))
        windows_row(b, HW, HW, 11.0, 2.0, 9, 'black', None, 0.3, (0, 1, 2, 3), 0.8)
        b.box(0, 0, WH, HW + 0.8, HW + 0.8, 0.5, 'marble')
        # drum with windows between buttresses, the great dome
        R = 12.0
        b.cyl(0, 0, WH + 0.5, R + 0.6, R + 0.6, 5.0, 'sandstone', 24)
        for i in range(24):
            a = (i + 0.5) / 24 * TAU
            with b.at(math.cos(a) * (R + 0.6), math.sin(a) * (R + 0.6), 0, a - math.pi / 2):
                niche(b, -0.6, 0.6, WH + 1.4, WH + 3.6, 0, 'black', 1, 0.3)
        for i in range(12):
            a = i / 12 * TAU
            b.box(math.cos(a) * (R + 1.1), math.sin(a) * (R + 1.1), WH + 0.5, 1.0, 1.0, 4.6, 'sandstone')
        b.cyl(0, 0, WH + 5.5, R + 0.9, R + 0.9, 0.35, 'marble', 24)
        dome(b, 0, 0, WH + 5.85, R + 0.4, 'lead', 28, 9, 1.08, 'gold', 2.2)
        # half domes east and west, against the drum
        for sx in (-1, 1):
            a0 = math.pi / 2 if sx < 0 else -math.pi / 2
            dome(b, sx * 9.0, 0, WH + 0.5, 8.0, 'lead', 14, 6, 1.0, None, None, 1.0, a0, a0 + math.pi)
            b.cyl(sx * 9.0, 0, WH + 0.2, 8.3, 8.3, 0.3, 'marble', 16)
        # corner domes and turrets
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.cyl(sx * 11.5, sy * 11.5, WH + 0.5, 4.0, 4.0, 1.4, 'sandstone', 12)
                dome(b, sx * 11.5, sy * 11.5, WH + 1.9, 4.0, 'lead', 12, 5, 1.0, 'gold', 0.9)
                b.cyl(sx * (HW / 2 - 0.2), sy * (HW / 2 - 0.2), WH, 1.2, 1.2, 4.2, 'sandstone', 8)
                cone(b, sx * (HW / 2 - 0.2), sy * (HW / 2 - 0.2), WH + 4.2, 1.35, 2.6, 'lead', 8)
        # the portal on the court side: a tall frame with a pointed niche and tiles
        b.box(0, -HW / 2 - 0.6, 0.4, 9.0, 1.2, 17.5, 'marble')
        niche(b, -3.0, 3.0, 0.4, 11.0, -HW / 2 - 1.2, 'tileblue', -1, 0.35, 'sandstone', 0.5)
        niche(b, -1.3, 1.3, 0.4, 3.6, -HW / 2 - 1.25, 'darkwood', -1, 0.2)
        merlons(b, -4.5, 4.5, -HW / 2 - 0.6, 17.9, 'marble', 0.5, 0.4, 0.7, 1.0)
        b.collider(0, 0, -1.0, HW, HW, WH + 1.0)
        b.collider(0, 0, WH, 2 * R, 2 * R, 18.0)
    # the court: low walls, a portico of arches under small domes on three sides
    CW, CD, CY = 34.0, 28.0, HY - 17.0 - 14.0      # court width, depth, centre y
    with b.at(0, CY, 0):
        b.box(0, 0, -1.0, CW + 1.2, CD + 1.2, 1.2, 'granite')
        b.box(0, 0, 0.18, CW - 12.0, CD - 12.0, 0.04, 'marble')
        for s, (L, off, ang) in enumerate(((CW, -CD / 2, 0.0), (CD, -CW / 2, -math.pi / 2), (CD, CW / 2, math.pi / 2))):
            with b.at(0, 0, 0, ang):
                y0 = off if s == 0 else -CW / 2
                with b.at(0, y0, 0):
                    b.box(0, 0, 0.2, L, 1.2, 7.0, 'sandstone')                       # outer wall
                    n = int(L / 5.5)
                    for i in range(n):
                        c = -L / 2 + L * (i + 0.5) / n
                        if s == 0 and abs(c) < 3.5:
                            continue
                        niche(b, c - 1.0, c + 1.0, 1.8, 4.2, -0.6, 'black', -1, 0.3, 'marble', 0.2)
                        dome(b, c, 3.6, 7.6, 2.3, 'lead', 10, 4, 1.0, 'gold', 0.5)
                        b.cyl(c, 3.6, 7.2, 2.5, 2.5, 0.45, 'sandstone', 10)
                        b.cyl(c - L / n / 2, 6.0, 0.2, 0.32, 0.28, 5.0, 'marble', 8)       # columns
                    b.box(0, 3.6, 7.0, L, 5.2, 0.25, 'sandstone')                          # portico roof slab
                    b.box(0, 6.0, 5.2, L, 0.6, 1.8, 'sandstone')                            # arcade beam
                    b.collider(0, 0, 0.2, L, 1.2, 7.0)
        # court gate (the front): a tall portal through the outer wall
        with b.at(0, -CD / 2, 0):
            b.box(0, -0.8, 0.2, 7.5, 2.0, 11.5, 'marble')
            niche(b, -2.0, 2.0, 0.2, 6.5, -1.8, 'black', -1, 0.35, 'tileturq', 0.45)
            merlons(b, -3.7, 3.7, -0.8, 11.7, 'marble', 0.45, 0.35, 0.6, 1.8)
        # the ablution fountain: an octagon under a lead dome on columns
        b.cyl(0, 0, 0.2, 3.4, 3.4, 0.8, 'marble', 8)
        b.cyl(0, 0, 1.0, 2.6, 2.4, 1.4, 'marble', 8)
        b.cyl(0, 0, 2.4, 2.45, 2.45, 0.02, 'water', 8)
        for i in range(8):
            a = i / 8 * TAU
            b.cyl(math.cos(a) * 3.2, math.sin(a) * 3.2, 0.2, 0.18, 0.18, 4.0, 'marble', 6)
        b.cyl(0, 0, 4.2, 4.0, 4.0, 0.4, 'sandstone', 8)
        dome(b, 0, 0, 4.6, 3.5, 'lead', 12, 5, 1.05, 'gold', 0.6)
        b.collider(0, 0, 0.2, 5.0, 5.0, 2.2)
    # four minarets at the corners of court and hall
    for sx in (-1, 1):
        minaret(b, sx * (HW / 2 + 2.2), HY + HW / 2 - 1.0, 0.0, 54.0, 1.4, 'marble', 2)
        minaret(b, sx * (CW / 2 + 2.2), CY - CD / 2 + 1.0, 0.0, 44.0, 1.25, 'marble', 1)


def small_mosque(b):
    """A neighbourhood mosque: a domed cube with a porch of three small
    domes on the front (-y) and one minaret."""
    W, H = 13.0, 9.0
    b.box(0, 0, -1.0, W + 0.8, W + 0.8, 1.2, 'granite')
    banded(b, 0, 0, 0.2, W, W, H - 0.2, 'sandstone', 'brick', 1.3, 0.38)
    windows_row(b, W, W, 1.6, 2.6, 3, 'black', 'marble', 0.2, (1, 2, 3))
    windows_row(b, W, W, 5.4, 2.4, 3, 'black', 'marble', 0.35, (0, 1, 2, 3), 0.9)
    # squinches: an octagonal drum
    b.cyl(0, 0, H, W / 2 * 0.98, W / 2 * 0.9, 1.6, 'sandstone', 8)
    dome(b, 0, 0, H + 1.6, W / 2 * 0.86, 'lead', 18, 7, 1.05, 'gold', 1.2)
    # porch
    for i, c in enumerate((-4.2, 0.0, 4.2)):
        b.cyl(c - 2.1, -W / 2 - 4.0, 0.2, 0.25, 0.22, 4.4, 'marble', 8)
        dome(b, c, -W / 2 - 2.1, 5.4, 1.9, 'lead', 10, 4, 1.0, None)
    b.cyl(6.3, -W / 2 - 4.0, 0.2, 0.25, 0.22, 4.4, 'marble', 8)
    b.box(0, -W / 2 - 2.1, 4.6, W, 4.2, 0.8, 'sandstone')
    niche(b, -1.2, 1.2, 0.2, 2.6, -W / 2, 'darkwood', -1, 0.25, 'tileblue', 0.3)
    minaret(b, W / 2 + 2.0, W / 2 - 2.0, 0.0, 30.0, 1.0, 'sandstone', 1)
    b.collider(0, 0, -1.0, W, W, H + 1.0)
    b.collider(0, -W / 2 - 2.1, 4.4, W, 4.2, 1.0)


# ------------------------------------------------------------------ city
def bazaar(b):
    """A covered bazaar: a long vaulted hall roofed by a row of lead domes,
    arched shop fronts on both long sides, gates at the ends (along x)."""
    L, W, H = 44.0, 13.0, 6.5
    b.box(0, 0, -1.0, L + 0.6, W + 0.6, 1.2, 'granite')
    banded(b, 0, 0, 0.2, L, W, H - 0.2, 'sandstone', 'brick', 1.25, 0.36)
    n = 8
    for i in range(n):
        c = -L / 2 + L * (i + 0.5) / n
        for face in (-1, 1):
            niche(b, c - 1.7, c + 1.7, 0.2, 3.0, face * W / 2, 'darkwood', face, 0.25, 'brick', 0.35)
            b.box(c, face * (W / 2 + 0.7), 3.6, 4.2, 1.4, 0.12, 'awning' if (i + (face > 0)) % 2 == 0 else 'awningb')
        b.cyl(c, 0, H, 2.6, 2.6, 0.6, 'sandstone', 10)
        dome(b, c, 0, H + 0.6, 2.5, 'lead', 12, 4, 1.0, None)
        b.cyl(c, 0, H + 3.0, 0.4, 0.4, 0.5, 'glass', 6)
    for sx in (-1, 1):
        with b.at(sx * L / 2, 0, 0, -math.pi / 2 if sx < 0 else math.pi / 2):
            b.box(0, 0.2, 0.2, 7.0, 1.0, 9.0, 'sandstone')
            niche(b, -1.8, 1.8, 0.2, 4.5, -0.3, 'black', -1, 0.3, 'marble', 0.35)
            merlons(b, -3.5, 3.5, 0.2, 9.2, 'sandstone', 0.45, 0.35, 0.6, 1.0)
    b.collider(0, 0, -1.0, L, W, H + 1.2)


def bazaar_stall(b):
    """A street stall: a counter of planks, carpets and goods, a striped
    awning on poles (front -y)."""
    W, D = 3.6, 2.4
    b.box(0, -D / 2 + 0.4, 0, W, 0.8, 0.95, 'planks')
    b.box(0, -D / 2 + 0.4, 0.95, W + 0.1, 0.9, 0.06, 'darkwood')
    b.box(-0.8, -D / 2 + 0.4, 1.01, 1.4, 0.7, 0.04, 'carpet')
    b.box(0.9, -D / 2 + 0.4, 1.01, 1.2, 0.7, 0.04, 'carpetb')
    for i in range(5):
        b.cyl(-1.4 + i * 0.7, -D / 2 + 0.4, 1.05, 0.16, 0.12, 0.28, 'clay' if i % 2 else 'copper', 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(sx * (W / 2 - 0.08), sy * (D / 2 - 0.08), 0, 0.12, 0.12, 2.5 if sy < 0 else 2.9, 'darkwood')
    for i in range(6):
        x0 = -W / 2 + W * i / 6
        x1 = -W / 2 + W * (i + 1) / 6
        b.face([(x0, -D / 2 - 0.4, 2.4), (x1, -D / 2 - 0.4, 2.4), (x1, D / 2, 2.95), (x0, D / 2, 2.95)], 'awning' if i % 2 == 0 else 'awningb')
    b.box(0, D / 2 - 0.3, 0, W, 0.6, 1.3, 'planks')
    b.collider(0, -D / 2 + 0.4, 0, W, 0.8, 1.0)


def _house(b, W, D, floors, plaster, bay=True, shop=False, seed=1):
    """An Ottoman town house: a stone ground floor (with shop shutters when
    `shop`), timber upper floors jettied out on corbels, plastered and
    painted, rows of tall windows with shutters, a bay window on the front,
    a low hipped clay roof with broad eaves. Front: -y."""
    rnd = random.Random(seed)
    G = 3.2
    b.box(0, 0, -0.8, W, D, G + 0.8, 'sandstone')
    if shop:
        for i in range(int(W / 2.6)):
            c = -W / 2 + 2.6 * (i + 0.5) + (W - int(W / 2.6) * 2.6) / 2
            niche(b, c - 1.0, c + 1.0, 0.0, 2.2, -D / 2, 'darkwood', -1, 0.0, 'granite', 0.15)
        b.box(0, -D / 2 - 0.7, 2.6, W, 1.4, 0.1, 'awning' if seed % 2 else 'awningb')
    else:
        niche(b, -0.7, 0.7, 0.0, 2.0, -D / 2, 'darkwood', -1, 0.15, 'granite', 0.2)
        for c in (-W / 2 + 1.5, W / 2 - 1.5):
            niche(b, c - 0.4, c + 0.4, 1.4, 2.4, -D / 2, 'black', -1, 0.0, None)
    z = G
    w, d = W, D
    for f in range(floors):
        jut = 0.6
        w2, d2 = w + 0.2, d + jut * 2
        # corbels / brackets under the jetty
        for i in range(int(w / 1.6) + 1):
            c = -w / 2 + i * (w / max(1, int(w / 1.6)))
            for sy in (-1, 1):
                beam(b, (c, sy * d / 2, z - 0.7), (c, sy * (d / 2 + jut), z), 0.06, 0.06, 'darkwood')
        b.box(0, 0, z, w2, d2, 0.25, 'darkwood')
        FH = 2.9
        b.box(0, 0, z + 0.25, w2, d2, FH - 0.25, plaster)
        # timber frame lines and windows
        for sy in (-1, 1):
            yy = sy * d2 / 2
            b.box(0, yy + sy * 0.03, z + FH - 0.18, w2, 0.06, 0.18, 'darkwood', top=False)
            nwin = max(2, int(w2 / 1.7))
            for i in range(nwin):
                c = -w2 / 2 + w2 * (i + 0.5) / nwin
                niche(b, c - 0.42, c + 0.42, z + 0.95, z + 2.35, yy, 'black', sy, 0.0, 'darkwood', 0.09)
                if rnd.random() < 0.5:
                    for s in (-1, 1):
                        q = [(c + s * 0.42, yy + sy * 0.06, z + 0.95), (c + s * 0.95, yy + sy * 0.12, z + 0.95),
                             (c + s * 0.95, yy + sy * 0.12, z + 2.4), (c + s * 0.42, yy + sy * 0.06, z + 2.4)]
                        b.face(q if (s * sy) > 0 else q[::-1], 'darkwood')
        for sx in (-1, 1):
            xx = sx * w2 / 2
            with b.at(xx, 0, 0, math.pi / 2 if sx > 0 else -math.pi / 2):
                niche(b, -0.42, 0.42, z + 0.95, z + 2.35, 0, 'black', -1, 0.0, 'darkwood', 0.09)
        z += FH
        w, d = w2, d2
    # the bay window (cumba) on the upper floors' front
    if bay and floors >= 1:
        bw, bd = min(3.6, W * 0.45), 1.0
        bz = G + 0.25
        bh = 2.9 * floors - 0.3
        b.box(0, -d / 2 - bd / 2, bz, bw, bd, bh, plaster)
        for i in range(2):
            beam(b, (-bw / 2 + 0.3 + i * (bw - 0.6), -d / 2, bz - 0.8), (-bw / 2 + 0.3 + i * (bw - 0.6), -d / 2 - bd, bz), 0.07, 0.07, 'darkwood')
        for f in range(floors):
            for c in (-bw / 2 + 0.75, bw / 2 - 0.75):
                niche(b, c - 0.4, c + 0.4, bz + f * 2.9 + 0.8, bz + f * 2.9 + 2.2, -d / 2 - bd, 'black', -1, 0.0, 'darkwood', 0.08)
        with b.at(0, -d / 2 - bd / 2, 0):
            hip_roof(b, bw, bd, bz + bh, 0.5, 'roofclay', 0.25)
    with b.at(0, 0, 0):
        hip_roof(b, w, d, z, min(w, d) * 0.22, 'roofclay', 0.9)
    # a chimney
    b.box(w / 2 - 1.0, d / 4, z, 0.6, 0.6, min(w, d) * 0.22 + 1.2, 'brick')
    b.collider(0, 0, -0.8, W, D, G + 0.8)
    b.collider(0, 0, G, w, d, z - G + 1.0)


def house_ochre(b):
    _house(b, 8.0, 7.0, 1, 'plaster_ochre', True, False, 3)


def house_rose(b):
    _house(b, 9.0, 8.0, 2, 'plaster_rose', True, False, 5)


def house_blue(b):
    _house(b, 7.5, 7.5, 2, 'plaster_blue', True, False, 7)


def house_shop(b):
    _house(b, 10.0, 7.0, 1, 'plaster', False, True, 9)


def house_white(b):
    _house(b, 11.0, 8.0, 2, 'plaster', True, True, 11)


def hammam(b):
    """A bath house: a low domed hot room behind a vaulted dressing hall,
    many small glass oculi in the domes (front -y)."""
    b.box(0, 0, -1.0, 22.0, 16.0, 1.2, 'granite')
    banded(b, 0, 3.0, 0.2, 16.0, 10.0, 5.8, 'sandstone', 'brick', 1.2, 0.35)
    b.cyl(0, 3.0, 6.0, 4.6, 4.6, 0.8, 'sandstone', 12)
    dome(b, 0, 3.0, 6.8, 4.4, 'lead', 16, 6, 1.0, 'gold', 0.7)
    for i in range(10):
        a = i / 10 * TAU
        b.cyl(math.cos(a) * 2.6, 3.0 + math.sin(a) * 2.6, 6.8 + 2.4, 0.22, 0.22, 0.4, 'glass', 6)
    for sx in (-1, 1):
        dome(b, sx * 5.8, 3.0, 6.0, 2.0, 'lead', 10, 4, 1.0, None)
    b.box(0, -5.0, 0.2, 18.0, 6.0, 7.0, 'sandstone')
    b.cyl(0, -5.0, 7.2, 3.4, 3.4, 0.6, 'sandstone', 10)
    dome(b, 0, -5.0, 7.8, 3.3, 'lead', 14, 5, 1.0, 'gold', 0.6)
    niche(b, -1.3, 1.3, 0.2, 3.4, -8.0, 'darkwood', -1, 0.3, 'marble', 0.35)
    windows_row(b, 18.0, 6.0, 2.0, 2.0, 4, 'black', 'marble', 0.2, (2, 3), 0.8)
    b.collider(0, 3.0, -1.0, 16.0, 10.0, 7.0)
    b.collider(0, -5.0, -1.0, 18.0, 6.0, 8.0)


def round_tower(b):
    """A round stone watch tower (40 m): tapering shaft with string courses,
    an arcade of windows at the top, a gallery and a lead cone."""
    R0, R1, H = 6.0, 5.4, 30.0
    b.cyl(0, 0, -1.0, R0 + 0.4, R0 + 0.4, 2.0, 'granite', 20)
    z = 1.0
    k = 0
    while z < H:
        h = min(3.6 if k % 2 == 0 else 0.4, H - z)
        t0, t1 = (z - 1.0) / (H - 1.0), (z + h - 1.0) / (H - 1.0)
        b.cyl(0, 0, z, R0 + (R1 - R0) * t0, R0 + (R1 - R0) * t1, h, 'castle' if k % 2 == 0 else 'brick', 20)
        z += h
        k += 1
    for i in range(6):
        a = i / 6 * TAU + 0.3
        with b.at(math.cos(a) * (R0 - 0.1), math.sin(a) * (R0 - 0.1), 0, a - math.pi / 2):
            niche(b, -0.3, 0.3, 6 + i * 3.5, 7.4 + i * 3.5, 0, 'black', 1, 0.0)
    b.cyl(0, 0, H, R1 + 1.4, R1 + 1.4, 0.4, 'sandstone', 20)
    for i in range(20):
        a = i / 20 * TAU
        b.box(math.cos(a) * (R1 + 1.3), math.sin(a) * (R1 + 1.3), H + 0.4, 0.16, 0.16, 1.0, 'darkwood', top=False)
    ring = ring_pts(0, 0, H + 1.4, R1 + 1.3, 20)
    for p, q in zip(ring, ring[1:] + ring[:1]):
        beam(b, p, q, 0.06, 0.06, 'darkwood')
    b.cyl(0, 0, H + 0.4, R1 - 0.3, R1 - 0.3, 4.2, 'castle', 20)
    for i in range(12):
        a = (i + 0.5) / 12 * TAU
        with b.at(math.cos(a) * (R1 - 0.3), math.sin(a) * (R1 - 0.3), 0, a - math.pi / 2):
            niche(b, -0.55, 0.55, H + 1.0, H + 3.2, 0, 'black', 1, 0.1, 'brick', 0.15)
    b.cyl(0, 0, H + 4.6, R1 + 0.1, R1 + 0.1, 0.3, 'sandstone', 20)
    cone(b, 0, 0, H + 4.9, R1 + 0.4, 9.0, 'lead', 20)
    niche(b, -1.0, 1.0, 1.0, 3.6, -R0 - 0.02, 'darkwood', -1, 0.2, 'granite', 0.3)
    b.collider(0, 0, -1.0, R0 * 1.6, R0 * 1.6, H + 6.0)


def palace_gate(b):
    """The palace gate: a marble gatehouse with a deep arched passage (along
    y) between two octagonal towers with tall pointed lead caps, a wide eave
    over the entrance."""
    W, D, H = 16.0, 10.0, 10.0
    P = 4.6
    for sx in (-1, 1):
        b.box(sx * (P / 2 + (W / 2 - P / 2) / 2), 0, -1.0, W / 2 - P / 2, D, H + 1.0, 'marble')
    b.box(0, 0, 6.2, P, D, H - 6.2, 'marble')
    for face in (-1, 1):
        niche(b, -P / 2, P / 2, 0.0, 4.4, face * D / 2, 'black', face, 0.3, 'tileturq', 0.5)
        for c in (-5.5, 5.5):
            niche(b, c - 1.0, c + 1.0, 1.0, 4.0, face * D / 2, 'tileblue', face, 0.3, 'gold', 0.12)
    b.box(0, 0, H, W + 0.6, D + 0.6, 0.4, 'marble')
    # broad eave on carved brackets over the front
    b.box(0, -D / 2 - 1.6, 7.6, W - 1.0, 3.2, 0.18, 'darkwood')
    for i in range(7):
        c = -W / 2 + 1.0 + i * (W - 2.0) / 6
        beam(b, (c, -D / 2, 6.4), (c, -D / 2 - 3.0, 7.6), 0.08, 0.08, 'darkwood')
    with b.at(0, -D / 2 - 1.6, 0):
        hip_roof(b, W - 1.0, 3.2, 7.78, 0.7, 'lead', 0.2)
    hip_roof(b, W - 0.6, D - 0.6, H + 0.4, 1.4, 'lead', 0.4)
    for sx in (-1, 1):
        x = sx * (W / 2 + 2.6)
        b.cyl(x, 0, -1.0, 3.2, 3.2, H + 6.0, 'marble', 8)
        for i in range(8):
            a = (i + 0.5) / 8 * TAU
            with b.at(x + math.cos(a) * 3.1, math.sin(a) * 3.1, 0, a - math.pi / 2):
                niche(b, -0.35, 0.35, H + 1.4, H + 3.4, 0, 'black', 1, 0.3)
        b.cyl(x, 0, H + 5.0, 3.5, 3.5, 0.4, 'marble', 8)
        cone(b, x, 0, H + 5.4, 3.6, 11.0, 'lead', 8)
        b.collider(x, 0, -1.0, 5.6, 5.6, H + 7.0)
    for sx in (-1, 1):
        b.collider(sx * (P / 2 + (W / 2 - P / 2) / 2), 0, -1.0, W / 2 - P / 2, D, H + 1.0)
    b.collider(0, 0, 6.2, P, D, H - 6.2 + 1.8)


def obelisk(b):
    """A granite obelisk with a pyramid tip on a stepped marble plinth."""
    b.box(0, 0, -0.5, 5.6, 5.6, 0.8, 'marble')
    b.box(0, 0, 0.3, 4.4, 4.4, 0.6, 'marble')
    b.box(0, 0, 0.9, 3.2, 3.2, 3.0, 'marble')
    b.box(0, 0, 3.9, 3.6, 3.6, 0.35, 'marble')
    for i in range(4):
        b.cyl(math.cos(i * math.pi / 2 + math.pi / 4) * 1.6, math.sin(i * math.pi / 2 + math.pi / 4) * 1.6, 4.25, 0.32, 0.32, 0.5, 'gold', 6)
    base, top, H = 1.25, 0.8, 19.0
    z0 = 4.75
    pts0 = [(-base, -base, z0), (base, -base, z0), (base, base, z0), (-base, base, z0)]
    pts1 = [(-top, -top, z0 + H), (top, -top, z0 + H), (top, top, z0 + H), (-top, top, z0 + H)]
    band(b, pts0, pts1, 'granite')
    apex = (0, 0, z0 + H + 1.6)
    for i in range(4):
        b.face([pts1[i], pts1[(i + 1) % 4], apex], 'granite')
    b.collider(0, 0, -0.5, 5.6, 5.6, 4.6)
    b.collider(0, 0, 4.0, 2.6, 2.6, H + 1.6)


def sebil(b):
    """A street fountain: an octagonal kiosk with brass grilles over the
    windows, a marble basin and spout on each side, a wide eave and a small
    lead dome."""
    R = 2.6
    b.cyl(0, 0, -0.5, R + 0.6, R + 0.6, 0.7, 'marble', 8)
    b.cyl(0, 0, 0.2, R, R, 3.6, 'marble', 8)
    for i in range(8):
        a = (i + 0.5) / 8 * TAU
        with b.at(math.cos(a) * R * 0.95, math.sin(a) * R * 0.95, 0, a - math.pi / 2):
            if i % 2 == 0:
                niche(b, -0.6, 0.6, 1.0, 2.9, 0, 'copper', 1, 0.3, 'tileturq', 0.15)
            else:
                niche(b, -0.4, 0.4, 0.5, 1.4, 0, 'gold', 1, 0.2, 'marble', 0.12)
                b.box(0, 0.35, 0.2, 1.0, 0.6, 0.5, 'marble')
    b.cyl(0, 0, 3.8, R + 1.4, R + 1.2, 0.25, 'darkwood', 8)
    b.cyl(0, 0, 4.05, R * 0.8, R * 0.75, 0.6, 'marble', 8)
    dome(b, 0, 0, 4.65, R * 0.76, 'lead', 12, 5, 1.05, 'gold', 0.6)
    b.collider(0, 0, -0.5, R * 2, R * 2, 4.4)


def oil_lamp(b):
    """An iron lamp post with a glass lantern (front -y; the light hangs at
    (0, 3.1, -0.0) in game space)."""
    b.box(0, 0, -0.3, 0.6, 0.6, 0.5, 'granite')
    b.cyl(0, 0, 0.2, 0.09, 0.07, 3.0, 'iron', 8)
    for i in range(4):
        a = i / 4 * TAU
        beam(b, (0, 0, 2.6), (math.cos(a) * 0.25, math.sin(a) * 0.25, 3.0), 0.02, 0.02, 'iron')
    b.cyl(0, 0, 2.95, 0.24, 0.26, 0.5, 'paper', 6)
    b.cyl(0, 0, 3.45, 0.3, 0.0, 0.35, 'iron', 6)
    b.collider(0, 0, -0.3, 0.5, 0.5, 3.6)


def cypress(b):
    """A cypress: a slim dark-green flame on a short trunk."""
    rnd = random.Random(4)
    b.cyl(0, 0, -0.2, 0.18, 0.14, 1.4, 'cypressbark', 6)
    H = 10.5
    rings = 9
    prev = None
    for k in range(rings + 1):
        t = k / rings
        r = 1.2 * math.sin(math.pi * min(1.0, t * 1.25 + 0.08)) ** 0.8 * (1.0 - 0.35 * t)
        if k == rings:
            r = 0.02
        pts = [(math.cos(i / 8 * TAU) * r * (1.0 + rnd.uniform(-0.12, 0.12)), math.sin(i / 8 * TAU) * r * (1.0 + rnd.uniform(-0.12, 0.12)), 1.0 + t * H) for i in range(8)]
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
    b.cyl(0, 0, 0.95, 0.3, 0.55, 0.35, 'iron', 10)
    b.cyl(0, 0, 1.28, 0.5, 0.5, 0.02, 'ember', 10)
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
        ring = ring_pts(2.0, 0, z, 0.5 if z < cz + 1.6 else 0.45, 8)
        for p, q in zip(ring, ring[1:] + ring[:1]):
            beam(b, p, q, 0.03, 0.03, 'iron')
    beam(b, (2.0, 0, cz + 1.7), (2.0, 0, 4.0), 0.02, 0.02, 'iron')
    b.cyl(2.0, 0, cz + 0.05, 0.15, 0.1, 0.25, 'bone', 6)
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


BUILD = {f.__name__: f for f in (byz_wall, byz_tower, byz_gate, grand_mosque, small_mosque, bazaar, bazaar_stall,
                                  house_ochre, house_rose, house_blue, house_shop, house_white, hammam, round_tower,
                                  palace_gate, obelisk, sebil, oil_lamp, cypress, brazier, hanging_cage, ravine_post)}

if __name__ == "__main__":
    A.BUILD = BUILD
    A.SOURCE = 'tools/pc/build_ottoman.py'
    A.main()
