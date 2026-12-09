"""Project-original eastern (Tang-style caravan city) architecture for the PC client.

Procedural Blender models with real-world UVs (1 UV unit = 1 metre) and material
slots named after the PBR sets in pc/assets/materials (the game swaps them in by
name): wallstone, rammed, plaster, paving, rooftiles, roofgrey, lacquer, darkwood,
planks, granite, plus flat 'gold', 'red', 'jade', 'paper' (glowing lanterns).
Each model also gets simple box colliders, written to architecture.json.

Run: blender -b --factory-startup --python tools/pc/build_architecture.py [-- names]
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'architecture')
FLAT = {'gold': ((0.78, 0.58, 0.22), 0.35, 1.0), 'red': ((0.55, 0.08, 0.05), 0.45, 0.0),
        'jade': ((0.2, 0.5, 0.38), 0.3, 0.0), 'paper': ((1.0, 0.55, 0.22), 0.6, 0.0),
        'black': ((0.05, 0.045, 0.04), 0.6, 0.0), 'cloth': ((0.72, 0.12, 0.08), 0.85, 0.0),
        'clothb': ((0.85, 0.78, 0.6), 0.85, 0.0),
        'silkblue': ((0.12, 0.22, 0.62), 0.45, 0.0), 'silkviolet': ((0.42, 0.12, 0.5), 0.45, 0.0),
        'silkgreen': ((0.1, 0.42, 0.3), 0.45, 0.0), 'silkgold': ((0.85, 0.62, 0.2), 0.4, 0.2),
        'silkwhite': ((0.92, 0.9, 0.84), 0.5, 0.0),
        'iron': ((0.2, 0.2, 0.22), 0.45, 1.0), 'steel': ((0.72, 0.74, 0.77), 0.22, 1.0),
        'leather': ((0.3, 0.16, 0.07), 0.75, 0.0), 'ember': ((1.0, 0.36, 0.08), 0.6, 0.0),
        'silver': ((0.8, 0.82, 0.86), 0.25, 1.0), 'ruby': ((0.62, 0.02, 0.06), 0.15, 0.0),
        'sapphire': ((0.05, 0.16, 0.6), 0.15, 0.0), 'pearl': ((0.92, 0.9, 0.84), 0.25, 0.0),
        'turquoise': ((0.1, 0.62, 0.6), 0.3, 0.0), 'velvet': ((0.22, 0.03, 0.12), 0.95, 0.0),
        'glass': ((0.62, 0.74, 0.78), 0.05, 0.4),
        # the apothecary: potion liquids (glow in the game), dried herbs,
        # copper, porcelain and fired clay
        'elixir_red': ((0.8, 0.05, 0.06), 0.1, 0.0), 'elixir_blue': ((0.08, 0.25, 0.85), 0.1, 0.0),
        'herb': ((0.36, 0.38, 0.16), 0.9, 0.0), 'herbdry': ((0.55, 0.42, 0.2), 0.9, 0.0),
        'copper': ((0.72, 0.38, 0.2), 0.35, 1.0), 'porcelain': ((0.9, 0.9, 0.86), 0.2, 0.0),
        'clay': ((0.52, 0.28, 0.16), 0.8, 0.0)}


class B:
    """Mesh builder: geometry per material, real-world UVs, a transform stack."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new()
        self.mats = []
        self.stack = [Matrix.Identity(4)]
        self.colliders = []

    def mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    class _At:
        def __init__(s, b, M):
            s.b, s.M = b, M

        def __enter__(s):
            s.b.stack.append(s.b.stack[-1] @ s.M)

        def __exit__(s, *a):
            s.b.stack.pop()

    def at(self, x=0, y=0, z=0, rz=0):
        """Blender coords: x east, y north(depth), z up. rz rotates about z."""
        return B._At(self, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z'))

    def face(self, pts, m, uvs=None):
        M = self.stack[-1]
        vs = [self.bm.verts.new(M @ Vector(p)) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.mi(m)
        if uvs is None:                       # planar projection on the dominant axis
            n = (vs[1].co - vs[0].co).cross(vs[2].co - vs[0].co)
            ax = max(range(3), key=lambda i: abs(n[i]))
            a, b = [(1, 2), (0, 2), (0, 1)][ax]
            uvs = [(v.co[a], v.co[b]) for v in vs]
        for l, uv in zip(f.loops, uvs):
            l[self.uv].uv = uv
        return f

    def box(self, cx, cy, z0, sx, sy, sz, m, top=True, bottom=False):
        x0, x1, y0, y1, z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z0 + sz
        self.face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], m)
        self.face([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], m)
        self.face([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], m)
        self.face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], m)
        if top:
            self.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], m)
        if bottom:
            self.face([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], m)

    def cyl(self, cx, cy, z0, r0, r1, h, m, n=12):
        M = self.stack[-1]
        circ = 2 * math.pi * max(r0, r1)
        for i in range(n):
            a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
            p = [(cx + math.cos(a0) * r0, cy + math.sin(a0) * r0, z0), (cx + math.cos(a1) * r0, cy + math.sin(a1) * r0, z0),
                 (cx + math.cos(a1) * r1, cy + math.sin(a1) * r1, z0 + h), (cx + math.cos(a0) * r1, cy + math.sin(a0) * r1, z0 + h)]
            u0, u1 = i / n * circ, (i + 1) / n * circ
            self.face(p, m, [(u0, 0), (u1, 0), (u1, h), (u0, h)])
        self.face([(cx + math.cos(i / n * 6.2832) * r1, cy + math.sin(i / n * 6.2832) * r1, z0 + h) for i in range(n)], m)

    def collider(self, cx, cy, z0, sx, sy, sz):
        M = self.stack[-1]
        c = M @ Vector((cx, cy, z0 + sz / 2))
        rot = math.atan2(M[1][0], M[0][0])
        # stored in Godot coordinates: x, y(up), z(south) ; yaw about up
        self.colliders.append({'pos': [round(c.x, 3), round(c.z, 3), round(-c.y, 3)], 'size': [round(sx, 3), round(sz, 3), round(sy, 3)], 'yaw': round(rot, 4)})


# ------------------------------------------------------------------ roof
def roof(b, W, D, z, h, m='rooftiles', over=1.4, lift=0.9, ridge_m='roofgrey', hip=True, thick=0.28, ornaments=True):
    """Concave hip roof with upturned corners over a W x D footprint (plus overhang).

    The eaves sit at height z, the ridge at z + h. Built as a grid surface with a
    thick fascia so it reads well from below; the ridge gets a raised beam with
    end ornaments.
    """
    W2, D2 = W / 2 + over, D / 2 + over
    nx, ny = max(8, int(W2 * 2.2)), max(6, int(D2 * 2.2))
    run = D2 if hip else D2

    def height(x, y):
        dx, dy = W2 - abs(x), D2 - abs(y)
        t = min(dx if hip else 1e9, dy) / run
        t = min(1.0, max(0.0, t))
        zz = z + h * t ** 1.65
        c = 1 - min(1, abs(dx - dy) / (run * 0.9)) if hip else 0
        e = max(0.0, 1 - t * 2.2)
        return zz + lift * (c ** 2.5) * (e ** 2) + 0.12 * lift * e * e

    grid = []
    for j in range(ny + 1):
        y = -D2 + 2 * D2 * j / ny
        row = []
        for i in range(nx + 1):
            x = -W2 + 2 * W2 * i / nx
            row.append((x, y, height(x, y)))
        grid.append(row)

    def uvof(p):
        # tiles run down-slope: u across, v along the fall line
        return (p[0] if abs(p[1]) > abs(p[0]) - (W2 - D2) else p[1], (p[2] - z) * 1.6 + (D2 - min(abs(p[1]), D2)) * 0.2)

    for j in range(ny):
        for i in range(nx):
            q = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            b.face(q, m, [uvof(p) for p in q])
            # underside (soffit, dark wood)
            u = [(p[0], p[1], p[2] - thick) for p in reversed(q)]
            b.face(u, 'darkwood')
    # fascia around the edge
    edge = [grid[0][i] for i in range(nx + 1)] + [grid[j][nx] for j in range(1, ny + 1)] + \
           [grid[ny][i] for i in range(nx - 1, -1, -1)] + [grid[j][0] for j in range(ny - 1, 0, -1)]
    acc = 0
    for k in range(len(edge)):
        p, q = edge[k], edge[(k + 1) % len(edge)]
        L = math.dist(p[:2], q[:2])
        b.face([p, (p[0], p[1], p[2] - thick), (q[0], q[1], q[2] - thick), q], 'darkwood' if ornaments else m,
               [(acc, 0.3), (acc, 0), (acc + L, 0), (acc + L, 0.3)])
        acc += L
    # ridge beam and ornaments
    rl = max(0.6, W2 - D2) if hip else W2
    zt = z + h
    b.box(0, 0, zt - 0.1, rl * 2 + 0.4, 0.55, 0.55, ridge_m)
    if ornaments:
        for s in (-1, 1):
            with b.at(s * (rl + 0.2), 0, zt + 0.35):
                b.box(0, 0, 0, 0.5, 0.45, 0.9, ridge_m)
                b.box(-s * 0.25, 0, 0.7, 0.3, 0.3, 0.5, ridge_m)
        if hip:   # hip ridges down to the corners
            for sx in (-1, 1):
                for sy in (-1, 1):
                    p0 = Vector((sx * rl, 0, zt))
                    p1 = Vector((sx * (W2 - 0.3), sy * (D2 - 0.3), height(sx * (W2 - 0.3), sy * (D2 - 0.3))))
                    steps = 6
                    for k in range(steps):
                        a = p0.lerp(p1, k / steps)
                        c = p0.lerp(p1, (k + 1) / steps)
                        a.z = height(a.x, a.y) if k else zt
                        c.z = height(c.x, c.y)
                        mid = (a + c) / 2
                        L = (c - a).length
                        ang = math.atan2(c.y - a.y, c.x - a.x)
                        with b.at(mid.x, mid.y, mid.z - 0.05, ang):
                            b.box(0, 0, 0, L + 0.1, 0.28, 0.3, ridge_m)
                    with b.at(p1.x, p1.y, p1.z):          # upturned beast at the tip
                        b.box(0, 0, 0, 0.3, 0.3, 0.55, ridge_m)


def bracket_ring(b, W, D, z, n_w, n_d):
    """Dougong-like bracket blocks under the eaves."""
    for s in (-1, 1):
        for i in range(n_w + 1):
            x = -W / 2 + W * i / n_w
            b.box(x, s * D / 2, z, 0.5, 0.7, 0.35, 'lacquer')
            b.box(x, s * (D / 2 + 0.2), z + 0.35, 0.8, 0.5, 0.25, 'jade')
        for i in range(1, n_d):
            y = -D / 2 + D * i / n_d
            b.box(s * W / 2, y, z, 0.7, 0.5, 0.35, 'lacquer')
            b.box(s * (W / 2 + 0.2), y, z + 0.35, 0.5, 0.8, 0.25, 'jade')


def colonnade(b, W, D, z, h, n_w, n_d, r=0.32):
    for s in (-1, 1):
        for i in range(n_w + 1):
            x = -W / 2 + W * i / n_w
            b.cyl(x, s * D / 2, z, r, r * 0.92, h, 'lacquer')
            b.cyl(x, s * D / 2, z - 0.01, r * 1.4, r * 1.25, 0.3, 'granite', 10)
        for i in range(1, n_d):
            y = -D / 2 + D * i / n_d
            b.cyl(s * W / 2, y, z, r, r * 0.92, h, 'lacquer')
            b.cyl(s * W / 2, y, z - 0.01, r * 1.4, r * 1.25, 0.3, 'granite', 10)
    # architrave
    for s in (-1, 1):
        b.box(0, s * D / 2, z + h, W + 0.6, 0.5, 0.55, 'lacquer')
        b.box(s * W / 2, 0, z + h, 0.5, D + 0.6, 0.55, 'lacquer')
        b.box(0, s * D / 2, z + h - 0.55, W, 0.3, 0.3, 'gold')


def lattice_wall(b, x0, x1, y, z, h, m='lacquer', panel='paper', door=False):
    """A front of carved lattice panels between posts (window or door bays)."""
    W = x1 - x0
    n = max(1, round(W / 1.6))
    for i in range(n):
        a = x0 + W * i / n
        c = x0 + W * (i + 1) / n
        b.face([(a, y, z), (c, y, z), (c, y, z + h), (a, y, z + h)], 'darkwood')
        # lattice bars
        for k in range(1, 6):
            xx = a + (c - a) * k / 6
            b.box(xx, y + 0.03, z + (0.2 if door else 1.0), 0.05, 0.06, h - (0.3 if door else 1.3), m)
        for k in range(1, 5 if door else 3):
            zz = z + (0.2 if door else 1.0) + (h - (0.3 if door else 1.3)) * k / (5 if door else 3)
            b.box((a + c) / 2, y + 0.03, zz, c - a - 0.1, 0.06, 0.05, m)
        b.box(a + 0.04, y + 0.05, z, 0.1, 0.1, h, m)
    b.box(x1 - 0.04, y + 0.05, z, 0.1, 0.1, h, m)


def platform(b, W, D, h, m='granite', steps_front=True, rail=False):
    b.box(0, 0, -1.0, W, D, h + 1.0, m)
    b.box(0, 0, h - 0.05, W + 0.2, D + 0.2, 0.12, m)
    if steps_front:
        n = max(2, int(h / 0.22))
        for i in range(n):
            b.box(0, -D / 2 - 0.35 * (n - i), -1.0 + 0, min(W * 0.5, 6), 0.36, (h + 1.0) * (i + 1) / n, m)
    b.collider(0, 0, -1.0, W + 0.2, D + 0.2, h + 1.0)
    if steps_front:
        b.collider(0, -D / 2 - 0.35 * n / 2, -1.0, min(W * 0.5, 6), 0.35 * n, (h + 1.0) * 0.5)


# ------------------------------------------------------------------ buildings
def hall(b):
    """Grand hall: stone platform, red colonnade, double hip roof with glazed tiles."""
    W, D, P = 22.0, 14.0, 1.6
    platform(b, W + 6, D + 6, P)
    colonnade(b, W, D, P, 5.6, 6, 4, 0.36)
    lattice_wall(b, -W / 2 + 0.6, W / 2 - 0.6, -D / 2 + 1.4, P, 5.2, door=True)
    b.box(0, 1.4, P, W - 1.0, D - 2.0, 5.6, 'plaster', top=False)
    bracket_ring(b, W, D, P + 6.15, 6, 4)
    roof(b, W, D, P + 6.8, 2.2, 'rooftiles', over=2.4, lift=1.1)
    b.box(0, 0, P + 8.6, W * 0.7, D * 0.55, 2.0, 'lacquer', top=False)
    roof(b, W * 0.7, D * 0.55, P + 10.4, 3.4, 'rooftiles', over=2.2, lift=1.2)
    b.box(0, -D / 2 - 0.4, P + 7.8, 3.0, 0.2, 1.4, 'black')        # name plaque
    b.box(0, -D / 2 - 0.45, P + 7.9, 2.6, 0.2, 1.2, 'gold')
    b.collider(0, 1.4, P, W - 1.0, D - 2.0, 9.0)


def pagoda(b):
    """Seven-storey octagonal-looking (square) pagoda with diminishing tiers."""
    platform(b, 14, 14, 1.2)
    z = 1.2
    w = 8.0
    for k in range(7):
        h = 3.6 if k == 0 else 2.8
        b.box(0, 0, z, w, w, h, 'plaster' if k % 2 == 0 else 'plaster', top=False)
        for s in range(4):
            with b.at(0, 0, z, s * math.pi / 2):
                b.box(0, -w / 2 - 0.02, 0.2 if k == 0 else 0.9, 1.4, 0.1, 2.4 if k == 0 else 1.3, 'black')
                b.box(0, -w / 2 - 0.05, (0.2 if k == 0 else 0.9), 1.7, 0.08, 0.15, 'lacquer')
                for c in (-1, 1):
                    b.box(c * w / 2, -w / 2, 0, 0.35, 0.35, h, 'lacquer')
        roof(b, w, w, z + h + 0.15, 1.0 + 0.05 * k, 'rooftiles', over=1.5 - k * 0.08, lift=0.7, ornaments=k == 6)
        z += h + 0.8
        w *= 0.88
    b.cyl(0, 0, z + 0.3, 0.25, 0.08, 4.5, 'gold', 8)
    for i in range(5):
        b.cyl(0, 0, z + 1.0 + i * 0.7, 0.5 - i * 0.06, 0.5 - i * 0.06, 0.15, 'gold', 10)
    b.collider(0, 0, 1.2, 8.0, 8.0, 30)


def gate_tower(b):
    """City gate: a massive rammed-earth/stone block with an arched tunnel and a
    two-storey gate hall on top. 30 m wide, the tunnel along y."""
    W, D, H = 30.0, 16.0, 11.0
    tw, th = 6.0, 7.0
    # two masses either side of the tunnel
    for s in (-1, 1):
        cx = s * (tw / 2 + (W - tw) / 4)
        b.box(cx, 0, -1.0, (W - tw) / 2, D, H + 1.0, 'wallstone')
        b.collider(cx, 0, -1.0, (W - tw) / 2, D, H + 1.0)
    # arch: barrel vault over the tunnel
    n = 12
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        p0 = (math.cos(a0) * tw / 2, th - tw / 2 + math.sin(a0) * tw / 2)
        p1 = (math.cos(a1) * tw / 2, th - tw / 2 + math.sin(a1) * tw / 2)
        b.face([(p0[0], -D / 2, p0[1]), (p0[0], D / 2, p0[1]), (p1[0], D / 2, p1[1]), (p1[0], -D / 2, p1[1])], 'wallstone')
        for yy in (-D / 2, D / 2):     # spandrel infill on the faces
            top = H
            b.face([(p0[0], yy, p0[1]), (p1[0], yy, p1[1]), (p1[0], yy, top), (p0[0], yy, top)], 'wallstone')
    b.box(0, 0, th, tw, D, H - th, 'wallstone', top=True)
    b.box(0, 0, -1.0, tw, D, 1.0, 'paving')
    # side walls of the tunnel
    for s in (-1, 1):
        b.face([(s * tw / 2, -D / 2, 0), (s * tw / 2, D / 2, 0), (s * tw / 2, D / 2, th - tw / 2), (s * tw / 2, -D / 2, th - tw / 2)], 'wallstone')
    b.collider(0, 0, th - 0.5, tw, D, H - th + 0.5)
    # gate leaves (open)
    for s in (-1, 1):
        with b.at(s * tw / 2, -D / 2 + 1.0, 0, s * 1.4):
            b.box(-s * tw / 4, 0, 0, tw / 2, 0.25, th - 1.0, 'lacquer')
            for k in range(5):
                for r in range(4):
                    b.cyl(-s * (0.5 + r * 0.7), -0.15, 0.8 + k * 1.1, 0.07, 0.07, 0.05, 'gold', 6)
    # crenellated parapet
    for yy in (-D / 2 + 0.3, D / 2 - 0.3):
        for i in range(int(W / 1.6)):
            x = -W / 2 + 0.8 + i * 1.6
            b.box(x, yy, H, 1.0, 0.6, 1.2, 'wallstone')
    b.box(0, 0, H, W, D, 0.15, 'paving')
    # gate hall on top
    HW, HD = 20.0, 9.0
    with b.at(0, 0, H):
        colonnade(b, HW, HD, 0.15, 4.2, 6, 3, 0.32)
        b.box(0, 0, 0.15, HW - 0.8, HD - 0.8, 4.2, 'plaster', top=False)
        for s in (-1, 1):
            lattice_wall(b, -HW / 2 + 0.6, HW / 2 - 0.6, s * (HD / 2 - 0.42), 0.2, 3.8)
        bracket_ring(b, HW, HD, 4.9, 6, 3)
        roof(b, HW, HD, 5.5, 1.6, 'rooftiles', over=2.0, lift=1.0)
        b.box(0, 0, 7.1, HW * 0.75, HD * 0.6, 1.8, 'lacquer', top=False)
        roof(b, HW * 0.75, HD * 0.6, 8.9, 3.0, 'rooftiles', over=2.0, lift=1.2)
        b.box(0, -HD / 2 - 1.9, 6.3, 3.2, 0.2, 1.3, 'black')
        b.box(0, -HD / 2 - 1.95, 6.4, 2.8, 0.2, 1.1, 'gold')
        b.collider(0, 0, 0.15, HW - 0.8, HD - 0.8, 8.0)


def city_wall(b):
    """20 m straight wall: battered stone base, rammed body, walkway, merlons."""
    L, D, H = 20.0, 7.0, 10.0
    b.box(0, 0, -1.5, L, D + 1.0, 2.5, 'wallstone')
    b.box(0, 0, 1.0, L, D, H - 1.0, 'rammed')
    b.box(0, 0, H - 0.1, L, D + 0.2, 0.2, 'paving')
    for i in range(int(L / 1.6)):
        x = -L / 2 + 0.8 + i * 1.6
        b.box(x, -D / 2 + 0.3, H, 1.0, 0.6, 1.3, 'wallstone')
        b.box(x, D / 2 - 0.3, H, 1.0, 0.6, 0.9, 'wallstone')
    for i in range(4):                            # rammed-earth layering bands
        b.box(0, -D / 2 - 0.02, 2.4 + i * 2.0, L, 0.06, 0.12, 'darkwood')
    b.collider(0, 0, -1.5, L, D + 1.0, H + 2.8)


def wall_tower(b):
    """Square bastion projecting from the wall, with a small pavilion on top."""
    S, H = 10.0, 11.5
    b.box(0, 0, -1.5, S + 1.0, S + 1.0, 2.5, 'wallstone')
    b.box(0, 0, 1.0, S, S, H - 1.0, 'rammed')
    b.box(0, 0, H - 0.1, S + 0.2, S + 0.2, 0.2, 'paving')
    for s in range(4):
        with b.at(0, 0, H, s * math.pi / 2):
            for i in range(6):
                b.box(-S / 2 + 0.9 + i * 1.65, -S / 2 + 0.3, 0, 1.0, 0.6, 1.3, 'wallstone')
    with b.at(0, 0, H):
        colonnade(b, 5.0, 5.0, 0.1, 3.0, 2, 2, 0.22)
        roof(b, 5.0, 5.0, 3.7, 1.8, 'rooftiles', over=1.3, lift=0.8)
    b.collider(0, 0, -1.5, S + 1.0, S + 1.0, H + 4)


def house(b):
    """Merchant house / shop: whitewashed walls, timber frame, grey tile roof, awning."""
    W, D, H = 10.0, 7.0, 3.6
    b.box(0, 0, -0.6, W + 0.6, D + 0.6, 0.9, 'granite')
    b.box(0, 0, 0.3, W, D, H, 'plaster', top=False)
    for s in (-1, 1):
        for i in range(4):
            x = -W / 2 + W * i / 3
            b.box(x, s * (D / 2 + 0.05), 0.3, 0.28, 0.28, H, 'darkwood')
        b.box(0, s * (D / 2 + 0.05), 0.3 + H - 0.3, W, 0.25, 0.3, 'darkwood')
    lattice_wall(b, -W / 2 + 0.4, -0.8, -D / 2 - 0.06, 0.3, H - 0.5)
    lattice_wall(b, 0.8, W / 2 - 0.4, -D / 2 - 0.06, 0.3, H - 0.5, door=True)
    b.box(0, -D / 2 - 0.08, 0.3, 1.4, 0.1, 2.6, 'black')
    roof(b, W, D, 0.3 + H + 0.1, 2.2, 'roofgrey', over=1.1, lift=0.45, ridge_m='roofgrey')
    # cloth awning on poles
    with b.at(0, -D / 2 - 1.6, 0):
        b.face([(-W / 2 + 0.5, 1.5, 3.3), (W / 2 - 0.5, 1.5, 3.3), (W / 2 - 0.5, -0.6, 2.6), (-W / 2 + 0.5, -0.6, 2.6)], 'cloth')
        for x in (-W / 2 + 0.6, W / 2 - 0.6):
            b.cyl(x, -0.6, 0, 0.06, 0.06, 2.6, 'darkwood', 6)
    b.collider(0, 0, -0.6, W + 0.6, D + 0.6, H + 3.0)


def house_tall(b):
    """Two-storey teahouse with a balcony and double eaves."""
    W, D = 11.0, 8.0
    b.box(0, 0, -0.6, W + 0.6, D + 0.6, 0.9, 'granite')
    b.box(0, 0, 0.3, W, D, 3.4, 'plaster', top=False)
    lattice_wall(b, -W / 2 + 0.4, W / 2 - 0.4, -D / 2 - 0.06, 0.3, 3.0, door=True)
    roof(b, W, D, 3.9, 0.9, 'roofgrey', over=1.0, lift=0.35, ornaments=False)
    b.box(0, 0, 4.3, W - 1.2, D - 1.2, 3.0, 'plaster', top=False)
    lattice_wall(b, -W / 2 + 1.0, W / 2 - 1.0, -D / 2 + 0.54, 4.4, 2.6)
    # balcony rail
    for i in range(12):
        b.box(-W / 2 + 0.9 + i * (W - 1.8) / 11, -D / 2 + 0.2, 4.3, 0.12, 0.12, 0.9, 'lacquer')
    b.box(0, -D / 2 + 0.2, 5.15, W - 1.6, 0.14, 0.12, 'lacquer')
    roof(b, W - 1.2, D - 1.2, 7.4, 2.2, 'roofgrey', over=1.2, lift=0.6)
    for x in (-3, 0, 3):                               # hanging lanterns
        b.cyl(x, -D / 2 - 0.4, 2.6, 0.25, 0.25, 0.55, 'paper', 10)
    b.collider(0, 0, -0.6, W + 0.6, D + 0.6, 9.5)


def paifang(b):
    """Ceremonial three-bay archway (pailou)."""
    W = 12.0
    for x, h in ((-W / 2, 6.0), (-W / 6, 7.5), (W / 6, 7.5), (W / 2, 6.0)):
        b.box(x, 0, -0.5, 1.0, 1.4, 0.8, 'granite')
        b.cyl(x, 0, 0.3, 0.32, 0.3, h - 0.3, 'lacquer')
        b.collider(x, 0, -0.5, 1.0, 1.4, h)
    for (x0, x1, z) in ((-W / 6, W / 6, 7.5), (-W / 2, -W / 6, 6.0), (W / 6, W / 2, 6.0)):
        cx = (x0 + x1) / 2
        b.box(cx, 0, z - 1.6, x1 - x0 + 0.6, 0.5, 0.5, 'lacquer')
        b.box(cx, 0, z - 1.1, x1 - x0 + 0.4, 0.4, 0.6, 'jade')
        b.box(cx, 0, z - 0.5, x1 - x0 + 0.6, 0.5, 0.5, 'lacquer')
        with b.at(cx, 0, 0):
            roof(b, x1 - x0 + 0.2, 0.9, z + 0.05, 0.9, 'rooftiles', over=0.9, lift=0.5, hip=True)
    b.box(0, -0.3, 6.2, 2.6, 0.12, 0.9, 'gold')


def lantern_post(b):
    b.box(0, 0, -0.3, 0.8, 0.8, 0.6, 'granite')
    b.box(0, 0, 0.3, 0.22, 0.22, 3.2, 'darkwood')
    b.box(0.5, 0, 3.3, 1.2, 0.12, 0.12, 'darkwood')
    b.cyl(0.95, 0, 2.6, 0.22, 0.26, 0.6, 'paper', 10)
    b.cyl(0.95, 0, 3.2, 0.12, 0.12, 0.1, 'black', 8)
    b.collider(0, 0, -0.3, 0.6, 0.6, 3.6)


def market_stall(b):
    W, D = 4.0, 2.6
    b.box(0, 0.2, 0, W - 0.4, D - 0.8, 0.95, 'planks')
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2):
            b.cyl(x, y, 0, 0.07, 0.07, 2.6 if y > 0 else 2.2, 'darkwood', 6)
    b.face([(-W / 2 - 0.3, -D / 2 - 0.5, 2.0), (W / 2 + 0.3, -D / 2 - 0.5, 2.0), (W / 2 + 0.3, D / 2 + 0.2, 2.75), (-W / 2 - 0.3, D / 2 + 0.2, 2.75)], 'cloth')
    b.face([(-W / 2 - 0.3, D / 2 + 0.2, 2.75), (W / 2 + 0.3, D / 2 + 0.2, 2.75), (W / 2 + 0.3, -D / 2 - 0.5, 2.0), (-W / 2 - 0.3, -D / 2 - 0.5, 2.0)], 'cloth')
    for i in range(5):                                     # goods: cloth bolts and jars
        b.cyl(-1.5 + i * 0.75, 0.2, 0.95, 0.18, 0.18, 0.35, 'clothb' if i % 2 else 'jade', 8)
    b.collider(0, 0.2, 0, W - 0.4, D - 0.8, 1.0)


def well(b):
    b.cyl(0, 0, 0, 1.1, 1.1, 0.9, 'granite', 16)
    b.cyl(0, 0, 0.85, 0.85, 0.85, 0.08, 'black', 16)
    for s in (-1, 1):
        b.box(s * 1.0, 0, 0.9, 0.18, 0.18, 1.9, 'darkwood')
    b.box(0, 0, 2.7, 2.4, 0.2, 0.2, 'darkwood')
    roof(b, 1.6, 1.4, 2.9, 0.7, 'roofgrey', over=0.5, lift=0.25, ornaments=False)
    b.collider(0, 0, 0, 2.2, 2.2, 1.0)


def stage_dais(b):
    """The character-select dais: a round terraced platform with a rail and two
    lantern pillars (also used as a plaza ornament)."""
    for k, (r, h) in enumerate(((6.5, 0.35), (5.2, 0.7), (4.0, 1.0))):
        b.cyl(0, 0, -0.5, r, r, h + 0.5, 'granite' if k < 2 else 'paving', 40)
    for i in range(24):
        a = i / 24 * 2 * math.pi
        if abs(math.sin(a)) < 0.25 and math.cos(a) < 0:
            continue
        b.box(math.cos(a) * 6.3, math.sin(a) * 6.3, 0.35, 0.18, 0.18, 0.75, 'lacquer')
    for s in (-1, 1):
        b.cyl(s * 7.5, 3.0, 0, 0.45, 0.4, 7.0, 'lacquer', 14)
        b.cyl(s * 7.5, 3.0, -0.2, 0.8, 0.7, 0.6, 'granite', 14)
        b.cyl(s * 7.5, 3.0, 7.0, 0.6, 0.6, 0.3, 'gold', 14)



# ------------------------------------------------------------------ dense-city additions
def _wall_run(b, x0, y0, x1, y1, h, t=0.9, m='rammed', cap='roofgrey', coll=True):
    """A straight compound wall from (x0,y0) to (x1,y1) with a small tiled cap."""
    L = math.hypot(x1 - x0, y1 - y0)
    with b.at((x0 + x1) / 2, (y0 + y1) / 2, 0, math.atan2(y1 - y0, x1 - x0)):
        b.box(0, 0, -0.5, L, t, h + 0.5, m)
        roof(b, L - 0.2, t, h + 0.05, 0.45, cap, over=0.35, lift=0.15, ornaments=False, thick=0.12)
        if coll:
            b.collider(0, 0, -0.5, L, t + 0.2, h + 1.0)


def palace(b):
    """Governor's palace compound: walled court, gate hall, a great hall on a
    three-tier marble terrace with a golden double roof, two red-roofed side halls."""
    W, D = 64.0, 56.0
    b.box(0, 0, -0.5, W - 1, D - 1, 0.55, 'paving')
    for s in (-1, 1):
        _wall_run(b, s * W / 2, -D / 2, s * W / 2, D / 2, 4.6)
        _wall_run(b, s * 6.0, -D / 2, s * W / 2, -D / 2, 4.6)
    _wall_run(b, -W / 2, D / 2, W / 2, D / 2, 4.6)
    with b.at(0, -D / 2, 0):                                   # gate hall over the opening
        colonnade(b, 12.0, 5.0, 0.0, 5.0, 4, 2, 0.32)
        bracket_ring(b, 12.0, 5.0, 5.55, 4, 2)
        roof(b, 12.0, 5.0, 6.0, 2.4, 'roofgold', over=1.8, lift=1.0)
        b.box(0, -3.2, 4.4, 3.6, 0.2, 1.3, 'black')
        b.box(0, -3.25, 4.5, 3.2, 0.2, 1.1, 'gold')
        for s in (-1, 1):
            b.collider(s * 6.0, 0, 0, 0.8, 5.4, 5.0)
            b.box(s * 4.2, -5.0, 0, 1.2, 1.8, 1.0, 'granite')        # guardian lions on plinths
            b.box(s * 4.2, -5.0, 1.0, 0.8, 1.2, 1.3, 'black')
            b.box(s * 4.2, -5.5, 2.0, 0.7, 0.6, 0.7, 'black')
            b.collider(s * 4.2, -5.0, 0, 1.2, 1.8, 2.6)
    # terrace and great hall
    with b.at(0, 9.0, 0):
        for k, (tw, td) in enumerate(((36.0, 24.0), (32.0, 20.5), (28.0, 17.0))):
            b.box(0, 0, -0.5 + k * 1.1, tw, td, 1.6, 'granite')
            for i in range(int(tw / 1.2)):                      # balustrade posts
                x = -tw / 2 + 0.6 + i * 1.2
                b.box(x, -td / 2 + 0.15, 1.1 + k * 1.1, 0.16, 0.16, 0.8, 'granite')
            b.box(0, -td / 2 + 0.15, 1.75 + k * 1.1, tw - 0.4, 0.14, 0.12, 'granite')
        for i in range(12):                                     # central stair
            b.box(0, -12.0 - 3.6 + i * 0.36, -0.5, 7.0, 0.4, 0.3 + i * 0.3, 'granite')
        b.box(0, -14.2, -0.5, 2.6, 4.8, 3.2, 'gold', top=True)    # carved dragon ramp
        b.collider(0, -14.0, -0.5, 7.0, 4.4, 2.0)
        b.collider(0, 0, -0.5, 36.0, 24.0, 3.8)
        P = 3.3
        HW, HD = 24.0, 13.0
        colonnade(b, HW, HD, P, 6.4, 8, 4, 0.42)
        b.box(0, 1.0, P, HW - 1.2, HD - 2.4, 6.4, 'plaster', top=False)
        lattice_wall(b, -HW / 2 + 0.7, HW / 2 - 0.7, -HD / 2 + 1.2, P, 6.0, door=True)
        bracket_ring(b, HW, HD, P + 6.95, 8, 4)
        roof(b, HW, HD, P + 7.6, 2.0, 'roofgold', over=2.8, lift=1.3)
        b.box(0, 0, P + 9.6, HW * 0.72, HD * 0.58, 2.6, 'lacquer', top=False)
        bracket_ring(b, HW * 0.72, HD * 0.58, P + 11.9, 6, 3)
        roof(b, HW * 0.72, HD * 0.58, P + 12.4, 4.2, 'roofgold', ridge_m='gold', over=2.6, lift=1.5)
        b.box(0, -HD * 0.29 - 0.3, P + 10.2, 4.0, 0.2, 1.6, 'black')
        b.box(0, -HD * 0.29 - 0.35, P + 10.3, 3.6, 0.2, 1.4, 'gold')
        b.collider(0, 1.0, P, HW - 1.2, HD - 2.4, 12.0)
    # side halls
    for s in (-1, 1):
        with b.at(s * 22.0, -4.0, 0, -s * math.pi / 2):
            platform(b, 18.0, 10.0, 0.9)
            colonnade(b, 15.0, 7.0, 0.9, 4.4, 5, 2, 0.3)
            b.box(0, 0.6, 0.9, 14.0, 5.6, 4.4, 'plaster', top=False)
            lattice_wall(b, -6.8, 6.8, -2.25, 0.9, 4.0, door=True)
            bracket_ring(b, 15.0, 7.0, 5.85, 5, 2)
            roof(b, 15.0, 7.0, 6.4, 2.8, 'roofred', over=1.8, lift=1.0)
            b.collider(0, 0.6, 0.9, 14.0, 5.6, 7.0)
    # bronze incense burners and flag poles in the court
    for s in (-1, 1):
        b.cyl(s * 8.0, -10.0, 0, 1.0, 1.25, 1.3, 'black', 12)
        b.cyl(s * 8.0, -10.0, 1.3, 1.35, 1.0, 0.35, 'gold', 12)
        b.collider(s * 8.0, -10.0, 0, 2.4, 2.4, 1.7)
        b.cyl(s * 14.0, -22.0, 0, 0.16, 0.1, 12.0, 'lacquer', 8)
        b.face([(s * 14.0, -22.0, 11.6), (s * 14.0, -22.0, 6.0), (s * 14.0 + s * 2.0, -22.0, 6.3), (s * 14.0 + s * 2.0, -22.0, 11.6)], 'cloth')
        b.face([(s * 14.0 + s * 2.0, -22.0, 11.6), (s * 14.0 + s * 2.0, -22.0, 6.3), (s * 14.0, -22.0, 6.0), (s * 14.0, -22.0, 11.6)], 'cloth')


def inn(b):
    """Four-storey caravan inn (han) with balconies on every floor, red eaves,
    a tall sign board, lantern rows and pennants."""
    W, D = 16.0, 12.0
    b.box(0, 0, -0.6, W + 0.8, D + 0.8, 0.9, 'granite')
    z = 0.3
    for st in range(4):
        h = 3.8 if st == 0 else 3.1
        ww, dd = W - st * 0.9, D - st * 0.9
        b.box(0, 0, z, ww, dd, h, 'plaster' if st % 2 == 0 else 'planks', top=False)
        for s in (-1, 1):
            for i in range(5):
                b.box(-ww / 2 + i * ww / 4, s * (dd / 2 + 0.05), z, 0.3, 0.3, h, 'lacquer')
        lattice_wall(b, -ww / 2 + 0.4, ww / 2 - 0.4, -dd / 2 - 0.06, z, h - 0.4, door=st == 0)
        lattice_wall(b, -ww / 2 + 0.4, ww / 2 - 0.4, dd / 2 + 0.06, z + (0.6 if st == 0 else 0), h - 1.0)
        if st > 0:                                  # balcony
            b.box(0, -dd / 2 - 0.65, z - 0.15, ww + 0.4, 1.3, 0.18, 'darkwood')
            for i in range(13):
                b.box(-ww / 2 + i * ww / 12, -dd / 2 - 1.25, z, 0.1, 0.1, 1.0, 'lacquer')
            b.box(0, -dd / 2 - 1.25, z + 1.0, ww + 0.2, 0.14, 0.12, 'lacquer')
        last = st == 3
        roof(b, ww, dd, z + h + 0.05, 3.0 if last else 0.75, 'rooftiles' if last else 'roofred',
             over=1.6 if last else 1.2, lift=0.9 if last else 0.45, ornaments=last, thick=0.22)
        for lx in range(5):                         # lanterns under each eave
            b.cyl(-ww / 2 + 1.2 + lx * (ww - 2.4) / 4, -dd / 2 - (1.6 if st else 0.9), z + h - 0.9, 0.26, 0.26, 0.55, 'paper', 10)
        z += h + (0.0 if last else 0.75)
    b.box(-W / 2 - 0.6, -D / 2 - 0.2, 1.0, 1.2, 0.2, 7.5, 'black')     # tall sign board
    b.box(-W / 2 - 0.6, -D / 2 - 0.3, 1.2, 0.95, 0.15, 7.1, 'gold')
    for s in (-1, 1):                                                 # pennant poles
        b.cyl(s * (W / 2 + 1.4), -D / 2 - 1.2, 0, 0.1, 0.07, 9.0, 'darkwood', 6)
        b.face([(s * (W / 2 + 1.4), -D / 2 - 1.2, 8.8), (s * (W / 2 + 1.4), -D / 2 - 1.2, 5.6), (s * (W / 2 + 2.8), -D / 2 - 1.2, 8.4)], 'cloth')
        b.face([(s * (W / 2 + 2.8), -D / 2 - 1.2, 8.4), (s * (W / 2 + 1.4), -D / 2 - 1.2, 5.6), (s * (W / 2 + 1.4), -D / 2 - 1.2, 8.8)], 'cloth')
    b.collider(0, 0, -0.6, W + 0.8, D + 0.8, z + 2.0)


def caravanserai(b):
    """Walled caravanserai: rammed-earth enclosure with corner towers, a tall
    gateway, arcaded stalls and rooms round a courtyard with a well and troughs."""
    S, H, T = 46.0, 7.0, 1.4
    b.box(0, 0, -0.5, S - 2, S - 2, 0.55, 'paving')
    half = S / 2
    for (x0, y0, x1, y1) in ((-half, half, half, half), (-half, -half, -half, half), (half, -half, half, half),
                             (-half, -half, -4.5, -half), (4.5, -half, half, -half)):
        L = math.hypot(x1 - x0, y1 - y0)
        with b.at((x0 + x1) / 2, (y0 + y1) / 2, 0, math.atan2(y1 - y0, x1 - x0)):
            b.box(0, 0, -0.5, L, T, H + 0.5, 'rammed')
            for i in range(int(L / 1.8)):
                b.box(-L / 2 + 0.9 + i * 1.8, -T / 2 + 0.2, H, 1.0, 0.4, 0.9, 'rammed')
            for k in range(3):
                b.box(0, -T / 2 - 0.02, 1.6 + k * 1.8, L, 0.06, 0.1, 'darkwood')
            b.collider(0, 0, -0.5, L, T + 0.2, H + 1.4)
    for sx in (-1, 1):                                         # corner towers
        for sy in (-1, 1):
            with b.at(sx * half, sy * half, 0):
                b.box(0, 0, -0.5, 5.0, 5.0, H + 3.0, 'rammed')
                for s4 in range(4):
                    with b.at(0, 0, H + 2.5, s4 * math.pi / 2):
                        for i in range(3):
                            b.box(-1.6 + i * 1.6, -2.3, 0, 0.9, 0.4, 0.9, 'rammed')
                b.collider(0, 0, -0.5, 5.0, 5.0, H + 4.0)
    with b.at(0, -half, 0):                                    # gateway
        for s in (-1, 1):
            b.box(s * 4.5, 0, -0.5, 4.0, 4.0, H + 4.0, 'rammed')
            b.collider(s * 4.5, 0, -0.5, 4.0, 4.0, H + 4.0)
        b.box(0, 0, 6.0, 5.2, 4.0, 4.5, 'rammed')
        for s in (-1, 1):                                    # open gate leaves
            with b.at(s * 2.6, -2.0, 0, -s * 1.9):
                b.box(-s * 1.3, 0, 0, 2.6, 0.2, 5.6, 'darkwood')
        b.box(0, -2.05, 5.6, 5.2, 0.3, 0.4, 'darkwood')
        b.box(0, -2.1, 7.0, 3.6, 0.2, 1.4, 'black')
        b.box(0, -2.15, 7.1, 3.2, 0.2, 1.2, 'gold')
        with b.at(0, 0, H + 3.5):
            colonnade(b, 9.0, 4.0, 0.0, 3.0, 3, 1, 0.25)
            roof(b, 9.0, 4.0, 3.5, 2.0, 'roofred', over=1.5, lift=0.9)
    for side in range(4):                                     # arcades and rooms
        with b.at(0, 0, 0, side * math.pi / 2):
            yb = half - T / 2
            depth = 6.0
            for i in range(9):
                x = -half + 5.5 + i * (S - 11.0) / 8
                if side == 0 and abs(x) < 6:
                    continue
                b.cyl(x, yb - depth, 0, 0.22, 0.2, 3.6, 'lacquer', 8)
                b.box(x, yb - 0.02, 0, 1.4, 0.1, 2.4, 'black')            # room doors
            b.face([(-half + 4, yb - depth - 0.8, 3.4), (half - 4, yb - depth - 0.8, 3.4),
                    (half - 4, yb, 4.9), (-half + 4, yb, 4.9)], 'roofgrey')
            b.face([(-half + 4, yb, 4.75), (half - 4, yb, 4.75),
                    (half - 4, yb - depth - 0.8, 3.25), (-half + 4, yb - depth - 0.8, 3.25)], 'darkwood')
            b.box(0, yb - depth, 3.4, S - 9, 0.3, 0.3, 'lacquer')
    # courtyard: well, troughs, hay, crates, hitching rails
    b.cyl(0, 2, 0, 1.4, 1.4, 1.0, 'granite', 16)
    b.cyl(0, 2, 0.95, 1.1, 1.1, 0.08, 'black', 16)
    b.collider(0, 2, 0, 2.8, 2.8, 1.1)
    for s in (-1, 1):
        b.box(s * 7.0, 2, 0, 1.0, 6.0, 0.8, 'planks')
        b.box(s * 7.0, 2, 0.75, 0.7, 5.6, 0.06, 'black')
        b.collider(s * 7.0, 2, 0, 1.0, 6.0, 0.9)
        for k in range(4):
            b.box(s * 12.0, -8 + k * 1.4, 0, 1.6, 1.1, 1.0, 'clothb')
        b.box(s * 12.0, -6.6, 1.0, 1.6, 1.1, 1.0, 'clothb')
        b.collider(s * 12.0, -6, 0, 1.8, 5.8, 2.0)
        b.box(s * 13.0, 10.0, 0, 0.2, 8.0, 0.2, 'darkwood')
        b.box(s * 13.0, 10.0, 1.0, 0.16, 8.0, 0.14, 'darkwood')
        for k in range(3):
            b.box(s * 13.0, 6.5 + k * 3.5, 0, 0.2, 0.2, 1.15, 'darkwood')
    for i in range(6):
        b.box(-15 + i * 0.95, 16, 0, 0.85, 0.85, 0.85, 'planks')
    b.collider(-12.6, 16, 0, 6.0, 1.0, 0.9)


def temple(b, rm='roofgold'):
    W, D, P = 18.0, 12.0, 2.2
    platform(b, W + 8, D + 8, P)
    colonnade(b, W, D, P, 5.0, 6, 4, 0.34)
    b.box(0, 1.2, P, W - 1, D - 2.4, 5.0, 'plaster', top=False)
    lattice_wall(b, -W / 2 + 0.6, W / 2 - 0.6, -D / 2 + 1.2, P, 4.8, door=True)
    bracket_ring(b, W, D, P + 5.55, 6, 4)
    roof(b, W, D, P + 6.2, 1.6, rm, over=2.4, lift=1.2)
    b.box(0, 0, P + 7.6, W * 0.68, D * 0.6, 2.4, 'lacquer', top=False)
    roof(b, W * 0.68, D * 0.6, P + 10.0, 3.6, rm, over=2.2, lift=1.3)
    b.cyl(0, -D / 2 - 8, 0, 1.0, 1.2, 1.4, 'black', 12)
    b.cyl(0, -D / 2 - 8, 1.4, 1.3, 1.0, 0.3, 'gold', 12)
    b.collider(0, -D / 2 - 8, 0, 2.4, 2.4, 1.7)
    for s in (-1, 1):
        b.box(s * 6, -D / 2 - 9, 0, 0.9, 0.5, 2.8, 'granite')
        b.collider(s * 6, -D / 2 - 9, 0, 0.9, 0.5, 2.8)
    b.collider(0, 1.2, P, W - 1, D - 2.4, 9.0)


def temple_jade(b):
    temple(b, 'roofjade')


def pavilion(b):
    b.cyl(0, 0, -0.5, 4.2, 4.4, 1.2, 'granite', 6)
    for i in range(6):
        a = i * math.pi / 3
        b.cyl(math.cos(a) * 3.3, math.sin(a) * 3.3, 0.7, 0.22, 0.2, 3.6, 'lacquer', 8)
        b.collider(math.cos(a) * 3.3, math.sin(a) * 3.3, 0.7, 0.45, 0.45, 3.6)
    for i in range(6):
        a0, a1 = i * math.pi / 3, (i + 1) * math.pi / 3
        if i == 4:
            continue
        p0 = (math.cos(a0) * 3.3, math.sin(a0) * 3.3)
        p1 = (math.cos(a1) * 3.3, math.sin(a1) * 3.3)
        b.face([(p0[0], p0[1], 1.25), (p1[0], p1[1], 1.25), (p1[0], p1[1], 1.35), (p0[0], p0[1], 1.35)], 'lacquer')
    roof(b, 6.0, 6.0, 4.3, 2.8, 'roofjade', over=1.4, lift=1.1)
    b.cyl(0, 0, 7.0, 0.3, 0.05, 1.6, 'gold', 8)
    b.collider(0, 0, -0.5, 8.0, 8.0, 1.2)


def drum_tower(b):
    W, D, H = 22.0, 16.0, 9.0
    b.box(0, 0, -1, W, D, H + 1, 'wallstone')
    b.box(0, -D / 2 - 0.05, 0, 5, 0.1, 6, 'black')
    for s in (-1, 1):
        b.box(s * W / 2, 0, H, 0.6, D, 1.0, 'wallstone')
    b.collider(0, 0, -1, W, D, H + 1)
    with b.at(0, 0, H):
        colonnade(b, 14, 9, 0, 4.6, 5, 3, 0.3)
        b.box(0, 0, 0, 13, 8, 4.4, 'plaster', top=False)
        lattice_wall(b, -6.5, 6.5, -4.06, 0, 4.2, door=True)
        bracket_ring(b, 14, 9, 5.15, 5, 3)
        roof(b, 14, 9, 5.7, 1.2, 'roofred', over=2.0, lift=1.0, ornaments=False)
        b.box(0, 0, 6.6, 11, 6.5, 3.2, 'lacquer', top=False)
        roof(b, 11, 6.5, 9.8, 3.2, 'roofred', over=2.0, lift=1.2)
        b.cyl(0, -1, 1.5, 1.6, 1.6, 1.6, 'red', 16)
        b.collider(0, 0, 0, 13, 8, 10)


def shop_row(b):
    """Three joined shop houses of different heights, sign boards, balconies."""
    x = -15.0
    for k, (w, storeys) in enumerate(((9.0, 2), (11.0, 3), (10.0, 2))):
        cx = x + w / 2
        with b.at(cx, 0, 0):
            b.box(0, 0, -0.5, w, 8.6, 0.8, 'granite')
            z = 0.3
            for st in range(storeys):
                h = 3.4 if st == 0 else 3.0
                ww = w - st * 0.6
                b.box(0, st * 0.3, z, ww, 8 - st * 0.6, h, 'plaster' if (k + st) % 2 == 0 else 'planks', top=False)
                lattice_wall(b, -ww / 2 + 0.3, ww / 2 - 0.3, -4.0 + st * 0.3 - 0.06, z, h - 0.4, door=st == 0)
                if st > 0:
                    for i in range(9):
                        b.box(-ww / 2 + 0.4 + i * (ww - 0.8) / 8, -4.4 + st * 0.3, z, 0.1, 0.1, 0.9, 'lacquer')
                    b.box(0, -4.4 + st * 0.3, z + 0.9, ww - 0.6, 0.12, 0.1, 'lacquer')
                    b.box(0, -4.0 + st * 0.3, z - 0.1, ww, 1.0, 0.15, 'darkwood')
                last = st == storeys - 1
                roof(b, ww, 8 - st * 0.6, z + h + 0.05, 2.2 if last else 0.7,
                     ('roofgrey', 'roofred', 'rooftiles')[k], over=1.0, lift=0.5 if last else 0.3, ornaments=last)
                z += h + (0.0 if last else 0.6)
            b.box(-w / 2 + 1.0, -4.9, 0.6, 0.7, 0.12, 2.6, 'black')
            b.box(-w / 2 + 1.0, -4.95, 0.75, 0.5, 0.1, 2.3, 'gold' if k % 2 else 'red')
            for lx in (-w / 4, w / 4):
                b.cyl(lx, -4.9, 2.4, 0.28, 0.28, 0.6, 'paper', 10)
            b.face([(-w / 2 + 0.3, -4.0, 3.2), (w / 2 - 0.3, -4.0, 3.2), (w / 2 - 0.3, -6.0, 2.6), (-w / 2 + 0.3, -6.0, 2.6)],
                   'cloth' if k != 1 else 'clothb')
            b.collider(0, 0, -0.5, w, 8.6, z + 2.5)
        x += w


def canal_wall(b):
    """10 m of canal quay: a 2.6 m stone walk over the bank, a vertical stone face
    into the water and a parapet. The line is the bank; the canal is on +y
    (Godot -z), the face at y = 2.6."""
    L, Q = 10.0, 2.6
    b.box(0, Q / 2, -0.5, L, Q, 0.5, 'paving')
    b.box(0, Q - 0.2, -4.4, L, 0.4, 3.9, 'granite', top=False)
    for k in range(3):                                   # courses
        b.box(0, Q + 0.01, -3.6 + k * 1.1, L, 0.04, 0.08, 'black')
    for x in (-3.0, 2.0):                                # mooring rings
        b.cyl(x, Q + 0.05, -1.6, 0.18, 0.18, 0.05, 'black', 8)
    b.box(0, Q - 0.25, 0, L, 0.5, 0.7, 'granite')
    b.box(0, Q - 0.25, 0.7, L, 0.62, 0.12, 'granite')
    for x in (-L / 2 + 0.3, L / 2 - 0.3):
        b.box(x, Q - 0.25, 0, 0.62, 0.62, 1.1, 'granite')
    b.collider(0, Q / 2, -1.0, L, Q, 1.0)
    b.collider(0, Q - 0.25, 0, L, 0.6, 1.8)


def canal_bridge(b):
    """Flat-decked stone bridge with an arch underneath: 20 m along y, 7 m wide."""
    L, Wd = 20.0, 7.0
    b.box(0, 0, -0.45, Wd, L, 0.45, 'paving')
    n = 14
    for s in (-1, 1):                                          # arch faces
        x = s * Wd / 2
        for i in range(n):
            y0, y1 = -7 + 14 * i / n, -7 + 14 * (i + 1) / n
            z0 = -4.2 + 3.4 * math.cos(math.pi * y0 / 14)
            z1 = -4.2 + 3.4 * math.cos(math.pi * y1 / 14)
            b.face([(x, y0, z0), (x, y1, z1), (x, y1, -0.45), (x, y0, -0.45)] if s > 0 else
                   [(x, y1, z1), (x, y0, z0), (x, y0, -0.45), (x, y1, -0.45)], 'granite')
            b.face([(-Wd / 2, y1, z1), (Wd / 2, y1, z1), (Wd / 2, y0, z0), (-Wd / 2, y0, z0)], 'wallstone')   # soffit faces down
        for yy in (-L / 2, -7.0), (7.0, L / 2):
            b.box(x, (yy[0] + yy[1]) / 2, -4.2, 0.05, yy[1] - yy[0], 3.75, 'wallstone', top=False)
        for i in range(11):                                    # rails
            b.box(s * (Wd / 2 - 0.2), -L / 2 + 0.3 + i * (L - 0.6) / 10, 0, 0.3, 0.3, 1.15, 'granite')
        b.box(s * (Wd / 2 - 0.2), 0, 0.85, 0.22, L - 0.4, 0.2, 'granite')
        b.box(s * (Wd / 2 - 0.2), 0, 0.2, 0.12, L - 0.4, 0.55, 'granite')
        b.collider(s * (Wd / 2 - 0.2), 0, 0, 0.35, L - 1.0, 1.3)
    b.collider(0, 0, -1.0, Wd, L, 1.0)


def banner(b):
    b.box(0, 0, -0.3, 0.8, 0.8, 0.6, 'granite')
    b.cyl(0, 0, 0.3, 0.12, 0.08, 9.0, 'darkwood', 8)
    b.face([(0, 0, 8.8), (0, 0, 4.0), (1.6, 0, 4.2), (1.6, 0, 8.8)], 'cloth')
    b.face([(1.6, 0, 8.8), (1.6, 0, 4.2), (0, 0, 4.0), (0, 0, 8.8)], 'cloth')
    b.cyl(0, 0, 9.3, 0.2, 0.0, 0.6, 'gold', 8)
    b.collider(0, 0, -0.3, 0.6, 0.6, 9.0)


def crates(b):
    for (x, y) in ((-1.4, -0.6), (-0.5, 0.5), (0.4, -0.4), (1.2, 0.6), (-1.0, 0.9)):
        b.box(x, y, 0, 0.8, 0.8, 0.8, 'planks')
    b.box(-0.5, 0.5, 0.8, 0.8, 0.8, 0.8, 'planks')
    b.cyl(2.2, 0, 0, 0.4, 0.45, 0.9, 'jade', 10)
    b.cyl(2.2, 1.0, 0, 0.35, 0.4, 0.8, 'darkwood', 10)
    b.collider(0.3, 0.2, 0, 4.4, 2.4, 1.2)


def courtyard_wall(b):
    _wall_run(b, -6, 0, 6, 0, 3.0)


def tailor_shop(b):
    """The armourer's clothing shop: an open-fronted two-storey tailor's house with
    a counter, robes on stands, bolts of silk on shelves and hanging garments, a
    painted signboard and a jade-tiled double roof. Front (shop side) on -y."""
    W, D, H = 11.0, 8.0, 3.8
    b.box(0, 0, -0.6, W + 0.8, D + 0.8, 0.9, 'granite')
    # back and side walls (the front stands open between red posts)
    b.box(0, D / 2 - 0.15, 0.3, W, 0.3, H, 'plaster')
    for sx in (-1, 1):
        b.box(sx * (W / 2 - 0.15), 0, 0.3, 0.3, D, H, 'plaster')
    b.box(0, 0, 0.29, W - 0.3, D - 0.3, 0.02, 'planks')
    for i in range(5):                                   # lacquered front posts
        x = -W / 2 + 0.2 + i * (W - 0.4) / 4
        b.cyl(x, -D / 2 + 0.2, 0.3, 0.17, 0.15, H, 'lacquer', 10)
    b.box(0, -D / 2 + 0.2, 0.3 + H - 0.45, W, 0.35, 0.45, 'darkwood')
    # upper storey with a lattice front and a balcony
    z2 = 0.3 + H
    b.box(0, 0.4, z2, W - 0.6, D - 1.2, 3.0, 'plaster', top=False)
    lattice_wall(b, -W / 2 + 0.6, W / 2 - 0.6, -D / 2 + 0.74, z2, 2.6)
    b.box(0, -D / 2 + 0.3, z2 - 0.1, W - 0.4, 1.1, 0.15, 'darkwood')
    for i in range(11):
        b.box(-W / 2 + 0.5 + i * (W - 1.0) / 10, -D / 2 - 0.15, z2, 0.1, 0.1, 0.9, 'lacquer')
    b.box(0, -D / 2 - 0.15, z2 + 0.9, W - 0.8, 0.12, 0.1, 'lacquer')
    roof(b, W + 0.4, D + 0.4, z2 - 0.15, 0.6, 'roofjade', over=1.0, lift=0.3, ornaments=False)
    roof(b, W - 0.6, D - 1.2, z2 + 3.05, 2.3, 'roofjade', over=1.1, lift=0.5, ridge_m='roofgrey')
    # counter across the front, a bolt of silk and folded cloth on it
    b.box(-1.6, -D / 2 + 1.6, 0.3, 4.6, 0.8, 1.0, 'darkwood')
    b.box(-1.6, -D / 2 + 1.6, 1.3, 4.8, 0.9, 0.08, 'lacquer')
    for i, m in enumerate(('silkblue', 'silkgold', 'silkviolet')):
        b.box(-3.0 + i * 0.9, -D / 2 + 1.6, 1.38, 0.6, 0.45, 0.12 + 0.04 * i, m)
    with b.at(0.4, -D / 2 + 1.6, 1.55, rz=math.pi / 2):
        b.cyl(0, 0, -0.2, 0.15, 0.15, 0.9, 'silkgreen', 10)
    # shelves of silk bolts along the back wall
    for sh in range(3):
        zz = 0.6 + sh * 0.95
        b.box(0, D / 2 - 0.6, zz, W - 1.2, 0.6, 0.06, 'darkwood')
        for i in range(9):
            m = ('silkblue', 'silkviolet', 'silkgreen', 'silkgold', 'silkwhite', 'cloth')[(i + sh * 2) % 6]
            b.box(-W / 2 + 1.2 + i * (W - 2.4) / 8, D / 2 - 0.6, zz + 0.06, 0.5, 0.5, 0.36, m)
    # robes on stands (simple dress forms) inside the open front
    for x, m, t in ((2.6, 'silkviolet', 'silkgold'), (4.0, 'silkblue', 'silkwhite')):
        with b.at(x, -D / 2 + 1.9, 0.3):
            b.cyl(0, 0, 0, 0.25, 0.25, 0.05, 'darkwood', 10)
            b.cyl(0, 0, 0.05, 0.03, 0.03, 0.4, 'darkwood', 6)
            b.cyl(0, 0, 0.45, 0.42, 0.2, 0.9, m, 12)        # skirt
            b.cyl(0, 0, 1.35, 0.2, 0.24, 0.35, m, 12)       # waist to chest
            b.cyl(0, 0, 1.33, 0.22, 0.22, 0.08, t, 12)      # sash
            b.cyl(0, 0, 1.7, 0.24, 0.1, 0.12, m, 12)        # shoulders
            b.cyl(0, 0, 1.82, 0.03, 0.03, 0.15, 'darkwood', 6)
            for sx in (-1, 1):                               # sleeves
                with b.at(sx * 0.26, 0, 1.68, rz=0):
                    b.cyl(0, 0, -0.55, 0.12, 0.07, 0.55, m, 8)
    # garments hanging from a rail under the eaves (both sides of the door)
    b.box(0, -D / 2 - 0.4, 3.35, W - 0.6, 0.06, 0.06, 'darkwood')
    for i, m in enumerate(('silkblue', 'silkgold', 'cloth', 'silkgreen', 'silkviolet', 'silkwhite')):
        x = -W / 2 + 0.9 + i * (W - 1.8) / 5
        if abs(x) < 1.2:
            continue
        b.face([(x - 0.35, -D / 2 - 0.4, 3.3), (x + 0.35, -D / 2 - 0.4, 3.3), (x + 0.42, -D / 2 - 0.4, 2.25), (x - 0.42, -D / 2 - 0.4, 2.25)], m)
        b.face([(x + 0.35, -D / 2 - 0.4, 3.3), (x - 0.35, -D / 2 - 0.4, 3.3), (x - 0.42, -D / 2 - 0.4, 2.25), (x + 0.42, -D / 2 - 0.4, 2.25)], m)
        b.face([(x - 0.35, -D / 2 - 0.42, 3.22), (x - 0.65, -D / 2 - 0.42, 2.85), (x - 0.5, -D / 2 - 0.42, 2.78), (x - 0.3, -D / 2 - 0.42, 3.0)], m)
        b.face([(x + 0.3, -D / 2 - 0.42, 3.0), (x + 0.5, -D / 2 - 0.42, 2.78), (x + 0.65, -D / 2 - 0.42, 2.85), (x + 0.35, -D / 2 - 0.42, 3.22)], m)
    # signboard over the entrance: a gold-edged board with a robe emblem
    b.box(0, -D / 2 - 0.05, z2 + 2.75, 3.4, 0.12, 0.9, 'black')
    b.box(0, -D / 2 - 0.1, z2 + 2.7, 3.6, 0.1, 1.0, 'gold')
    b.box(0, -D / 2 - 0.13, z2 + 2.78, 3.3, 0.06, 0.84, 'black')
    b.face([(-0.25, -D / 2 - 0.17, z2 + 3.45), (0.25, -D / 2 - 0.17, z2 + 3.45), (0.4, -D / 2 - 0.17, z2 + 2.85), (-0.4, -D / 2 - 0.17, z2 + 2.85)], 'silkgold')
    b.face([(-0.25, -D / 2 - 0.17, z2 + 3.4), (-0.6, -D / 2 - 0.17, z2 + 3.1), (-0.5, -D / 2 - 0.17, z2 + 3.0), (-0.22, -D / 2 - 0.17, z2 + 3.2)], 'silkgold')
    b.face([(0.22, -D / 2 - 0.17, z2 + 3.2), (0.5, -D / 2 - 0.17, z2 + 3.0), (0.6, -D / 2 - 0.17, z2 + 3.1), (0.25, -D / 2 - 0.17, z2 + 3.4)], 'silkgold')
    # lanterns and a cloth awning
    for lx in (-W / 2 + 0.6, W / 2 - 0.6):
        b.cyl(lx, -D / 2 - 0.25, 2.5, 0.26, 0.26, 0.55, 'paper', 10)
    b.collider(0, D / 2 - 0.15, -0.6, W, 0.6, H + 4.0)
    for sx in (-1, 1):
        b.collider(sx * (W / 2 - 0.15), 0, -0.6, 0.6, D, H + 4.0)
    b.collider(-1.6, -D / 2 + 1.6, -0.6, 4.8, 0.9, 1.9)
    b.collider(0, 0, -0.6, W + 0.8, D + 0.8, 0.9)
    b.collider(0, 1.0, z2, W, D - 2.0, 5.0)


def beam(b, p0, p1, w, d, m):
    """A box from p0 to p1 (any direction), half-width w and half-depth d."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized()
    u = ax.cross(Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))).normalized()
    t = ax.cross(u).normalized()
    ring = [u * w + t * d, -u * w + t * d, -u * w - t * d, u * w - t * d]
    a = [p0 + r for r in ring]
    c = [p1 + r for r in ring]
    for i in range(4):
        j = (i + 1) % 4
        b.face([a[i], a[j], c[j], c[i]], m)
    b.face([a[3], a[2], a[1], a[0]], m)
    b.face(c, m)


def disc(b, cx, y, cz, r, m, n=14, rim=None, boss=None):
    """A round shield hanging on a wall that faces -y."""
    pts = [(cx + math.cos(i / n * 2 * math.pi) * r, y, cz + math.sin(i / n * 2 * math.pi) * r) for i in range(n)]
    b.face(pts[::-1], m)
    b.face(pts, m)
    if rim:
        for i in range(n):
            a, c = pts[i], pts[(i + 1) % n]
            beam(b, (a[0], y - 0.03, a[2]), (c[0], y - 0.03, c[2]), 0.035, 0.03, rim)
    if boss:
        b.cyl(cx, y - 0.02, cz - 0.08, 0.09, 0.05, 0.16, boss, 8)


def sword(b, x, y, z, h=1.0, tilt=0.0, blade='steel', guard='gold'):
    """A sword standing on its point-up: grip, guard, blade (tilt in the x-z plane)."""
    d = Vector((math.sin(tilt), 0, math.cos(tilt)))
    p = Vector((x, y, z))
    beam(b, p, p + d * 0.22, 0.025, 0.025, 'darkwood')          # grip
    beam(b, p - d * 0.04, p, 0.04, 0.04, guard)                # pommel
    g = p + d * 0.22
    side = Vector((math.cos(tilt), 0, -math.sin(tilt)))
    beam(b, g - side * 0.14, g + side * 0.14, 0.03, 0.03, guard)  # cross guard
    beam(b, g, g + d * h, 0.045, 0.01, blade)                  # blade
    beam(b, g + d * h, g + d * (h + 0.1), 0.02, 0.008, blade)  # point


def spear(b, x, y, z, h=2.6, tilt=0.0):
    d = Vector((math.sin(tilt), 0, math.cos(tilt)))
    p = Vector((x, y, z))
    beam(b, p, p + d * h, 0.025, 0.025, 'darkwood')
    beam(b, p + d * h, p + d * (h + 0.3), 0.05, 0.012, 'steel')
    beam(b, p + d * (h - 0.05), p + d * (h + 0.02), 0.04, 0.04, 'cloth')   # red tassel


def bow(b, x, y, z, h=1.3):
    """A recurve bow hanging flat against a wall that faces -y."""
    n = 8
    pts = []
    for i in range(n + 1):
        t = i / n
        zz = z + (t - 0.5) * h
        xx = x - math.sin(t * math.pi) * 0.22 + (0.05 if i in (0, n) else 0)
        pts.append((xx, y, zz))
    for i in range(n):
        beam(b, pts[i], pts[i + 1], 0.028, 0.02, 'darkwood' if i in (3, 4) else 'lacquer')
    beam(b, (pts[0][0] - 0.02, y - 0.01, pts[0][2]), (pts[-1][0] - 0.02, y - 0.01, pts[-1][2]), 0.005, 0.005, 'clothb')


def weapon_shop(b):
    """The weaponsmith's forge and shop: a stone-and-timber house with an open
    front, a glowing forge and chimney, an anvil, racks of swords, spears and
    bows, shields on the walls, display stands outside, a quench trough and a
    signboard with crossed blades. Same footprint as the tailor's shop. Front
    (shop side) on -y."""
    W, D, H = 11.0, 8.0, 3.8
    b.box(0, 0, -0.6, W + 0.8, D + 0.8, 0.9, 'granite')
    # stone ground storey (back and sides), dark timber frame on top
    b.box(0, D / 2 - 0.2, 0.3, W - 0.78, 0.4, H, 'wallstone')     # between the side walls (no shared corners)
    for sx in (-1, 1):
        b.box(sx * (W / 2 - 0.2), 0, 0.3, 0.4, D, H, 'wallstone')
    b.box(0, 0, 0.29, W - 0.4, D - 0.4, 0.02, 'paving')
    for i in range(4):                                   # heavy timber posts at the front
        x = -W / 2 + 0.3 + i * (W - 0.6) / 3
        b.box(x, -D / 2 + 0.25, 0.3, 0.42, 0.42, H, 'darkwood')
    b.box(0, -D / 2 + 0.25, 0.3 + H - 0.5, W, 0.5, 0.5, 'darkwood')
    z2 = 0.3 + H
    b.box(0, 0.4, z2, W - 0.6, D - 1.2, 2.6, 'plaster', top=False)
    for i in range(7):                                   # timber framing on the upper storey
        x = -W / 2 + 0.3 + i * (W - 0.6) / 6
        b.box(x, -D / 2 + 0.78, z2, 0.18, 0.1, 2.6, 'darkwood')
    b.box(0, -D / 2 + 0.78, z2 + 1.25, W - 0.6, 0.1, 0.16, 'darkwood')
    roof(b, W + 0.6, D + 0.6, z2 - 0.1, 0.6, 'roofgrey', over=1.0, lift=0.25, ornaments=False)
    roof(b, W - 0.6, D - 1.2, z2 + 2.6, 2.2, 'roofred', over=1.0, lift=0.45, ridge_m='roofgrey')
    # forge in the back-left corner: stone hearth, glowing coals, hood, chimney
    fx, fy = -W / 2 + 1.6, D / 2 - 1.4
    b.box(fx, fy, 0.3, 2.2, 1.8, 0.95, 'wallstone')
    b.box(fx, fy - 0.1, 1.25, 1.5, 1.1, 0.12, 'ember')
    for i in range(6):
        b.box(fx - 0.55 + (i % 3) * 0.5, fy - 0.35 + (i // 3) * 0.55, 1.33, 0.32, 0.3, 0.1, 'ember' if i % 2 else 'black')
    b.box(fx, fy, 2.55, 2.0, 1.6, 0.25, 'wallstone')
    for k in range(4):                                   # hood narrowing into the chimney
        w = 1.8 - k * 0.3
        b.box(fx, fy + 0.05 * k, 2.8 + k * 0.4, w, w * 0.8, 0.4, 'wallstone')
    b.box(fx, fy + 0.2, 4.4, 0.9, 0.8, 5.4, 'wallstone')
    b.box(fx, fy + 0.2, 9.8, 1.1, 1.0, 0.25, 'granite')
    beam(b, (fx + 1.2, fy - 0.2, 0.3), (fx + 1.25, fy - 0.2, 1.1), 0.25, 0.3, 'leather')   # bellows
    beam(b, (fx + 1.0, fy - 0.2, 0.9), (fx + 0.6, fy - 0.2, 1.15), 0.04, 0.04, 'darkwood')
    # anvil on a stump in front of the forge, a hammer and a blade on it
    ax_, ay = -W / 2 + 3.4, 0.3
    b.cyl(ax_, ay, 0.3, 0.4, 0.36, 0.55, 'darkwood', 10)
    b.box(ax_, ay, 0.85, 0.3, 0.42, 0.18, 'iron')
    b.box(ax_, ay, 1.03, 0.42, 0.75, 0.22, 'iron')
    beam(b, (ax_, ay - 0.37, 1.14), (ax_, ay - 0.65, 1.14), 0.1, 0.06, 'iron')            # horn
    beam(b, (ax_ - 0.1, ay + 0.1, 1.27), (ax_ + 0.35, ay + 0.3, 1.27), 0.02, 0.02, 'darkwood')
    b.box(ax_ + 0.38, ay + 0.32, 1.25, 0.1, 0.16, 0.09, 'iron')
    beam(b, (ax_ - 0.15, ay - 0.2, 1.26), (ax_ + 0.1, ay + 0.15, 1.26), 0.05, 0.008, 'ember')
    # quench trough
    b.box(ax_ + 1.4, ay + 1.4, 0.3, 1.3, 0.6, 0.55, 'darkwood')
    b.box(ax_ + 1.4, ay + 1.4, 0.8, 1.15, 0.45, 0.02, 'jade')
    # racks of swords and spears along the back wall
    b.box(1.6, D / 2 - 0.55, 0.3, 6.6, 0.3, 0.25, 'darkwood')
    b.box(1.6, D / 2 - 0.55, 1.6, 6.6, 0.12, 0.1, 'darkwood')
    for i in range(9):
        x = -1.4 + i * 0.75
        if i % 3 == 1:
            spear(b, x, D / 2 - 0.62, 0.55, 2.5)
        else:
            sword(b, x, D / 2 - 0.62, 0.55, 1.05 + 0.1 * (i % 2), 0.0, 'steel', 'gold' if i % 2 else 'iron')
    for i in range(3):                                   # bows hanging above the rack
        bow(b, -0.3 + i * 1.7, D / 2 - 0.45, 3.0, 1.2)
    # shields on the inner right wall and on the outside of the front posts
    for i, (zz, mt) in enumerate(((1.4, 'red'), (2.6, 'jade'), (1.4, 'lacquer'), (2.6, 'darkwood'))):
        with b.at(W / 2 - 0.45, -1.4 + (i // 2) * 1.6, 0, rz=-math.pi / 2):
            disc(b, 0, 0, zz, 0.45, mt, rim='iron', boss='gold')
    for sx in (-1, 1):
        disc(b, sx * (W / 2 - 0.3), -D / 2 - 0.0, 2.3, 0.42, 'red' if sx < 0 else 'jade', rim='iron', boss='gold')
    # counter across the front-right with blades laid out on it
    b.box(2.2, -D / 2 + 1.7, 0.3, 4.2, 0.8, 1.0, 'darkwood')
    b.box(2.2, -D / 2 + 1.7, 1.3, 4.4, 0.9, 0.08, 'lacquer')
    for i in range(4):
        with b.at(0.7 + i * 1.0, -D / 2 + 1.7, 1.42, rz=math.pi / 2 + 0.15 * (i - 1.5)):
            beam(b, (-0.45, 0, 0), (0.35, 0, 0), 0.01, 0.04, 'steel')
            beam(b, (-0.62, 0, 0), (-0.45, 0, 0), 0.022, 0.022, 'darkwood')
            beam(b, (-0.45, -0.12, 0), (-0.45, 0.12, 0), 0.025, 0.02, 'gold')
    # display stands on both sides of the entrance (outside)
    for sx in (-1, 1):
        cx = sx * 3.9
        with b.at(cx, -D / 2 - 0.9, 0.3):
            b.box(0, 0, 0, 1.4, 0.5, 0.12, 'darkwood')
            for ex in (-0.6, 0.6):
                b.box(ex, 0, 0.12, 0.1, 0.1, 1.6, 'darkwood')
            b.box(0, 0, 1.0, 1.4, 0.08, 0.08, 'darkwood')
            b.box(0, 0, 1.62, 1.4, 0.08, 0.08, 'darkwood')
            for k in range(3):
                sword(b, -0.4 + k * 0.4, 0.0, 0.15, 1.0, 0.0, 'steel', 'gold' if k == 1 else 'iron')
        # a barrel of spears beside each stand
        with b.at(cx + sx * 1.3, -D / 2 - 0.8, 0.3):
            b.cyl(0, 0, 0, 0.36, 0.4, 0.9, 'darkwood', 12)
            for k, (dx, t) in enumerate(((-0.12, -0.12), (0.0, 0.04), (0.13, 0.14))):
                spear(b, dx, (k - 1) * 0.1, 0.2, 2.0, t)
    # signboard over the entrance: crossed blades on black, gold frame
    b.box(0, -D / 2 - 0.05, z2 + 1.35, 3.4, 0.12, 0.9, 'black')
    b.box(0, -D / 2 - 0.1, z2 + 1.3, 3.6, 0.1, 1.0, 'gold')
    b.box(0, -D / 2 - 0.13, z2 + 1.38, 3.3, 0.06, 0.84, 'black')
    for sg in (-1, 1):
        p0 = (sg * 0.45, -D / 2 - 0.19, z2 + 1.45)
        p1 = (-sg * 0.32, -D / 2 - 0.19, z2 + 2.12)
        beam(b, p0, p1, 0.05, 0.012, 'steel')
        beam(b, (sg * 0.36 - 0.12 * sg, -D / 2 - 0.2, z2 + 1.58), (sg * 0.36 + 0.12 * sg, -D / 2 - 0.2, z2 + 1.46), 0.025, 0.015, 'gold')
    # lanterns at the corners of the front
    for lx in (-W / 2 + 0.3, W / 2 - 0.3):
        b.cyl(lx, -D / 2 - 0.25, 2.5, 0.26, 0.26, 0.55, 'paper', 10)
    b.collider(0, D / 2 - 0.2, -0.6, W, 0.8, H + 4.0)
    for sx in (-1, 1):
        b.collider(sx * (W / 2 - 0.2), 0, -0.6, 0.8, D, H + 4.0)
    b.collider(fx, fy, -0.6, 2.2, 1.8, 3.5)
    b.collider(2.2, -D / 2 + 1.7, -0.6, 4.4, 0.9, 1.9)
    b.collider(ax_, ay, -0.6, 0.8, 0.8, 1.9)
    b.collider(ax_ + 1.4, ay + 1.4, -0.6, 1.3, 0.6, 1.5)
    for sx in (-1, 1):
        b.collider(sx * 3.9, -D / 2 - 0.9, -0.6, 1.4, 0.5, 2.5)
        b.collider(sx * 5.2, -D / 2 - 0.8, -0.6, 0.8, 0.8, 1.8)
    b.collider(0, 0, -0.6, W + 0.8, D + 0.8, 0.9)
    b.collider(0, 1.0, z2, W, D - 2.0, 5.0)


def gem(b, x, y, z, r, m):
    """A cut stone: an eight-sided double cone (crown up)."""
    b.cyl(x, y, z, r * 0.55, r, r * 0.5, m, 8)
    b.cyl(x, y, z + r * 0.5, r, r * 0.6, r * 0.35, m, 8)
    b.cyl(x, y, z - r * 0.8, 0.002, r * 0.55, r * 0.8, m, 8)


def ring_band(b, x, y, z, r, m, gem_m=None, axis='y', n=12):
    """A finger ring standing upright (its hole along `axis`), a stone on top."""
    pts = []
    for i in range(n):
        a = i / n * 2 * math.pi
        if axis == 'y':
            pts.append((x + math.cos(a) * r, y, z + r + math.sin(a) * r))
        else:
            pts.append((x, y + math.cos(a) * r, z + r + math.sin(a) * r))
    for i in range(n):
        beam(b, pts[i], pts[(i + 1) % n], r * 0.22, r * 0.22, m)
    if gem_m:
        gem(b, x, y, z + 2 * r + r * 0.25, r * 0.45, gem_m)


def necklace_bust(b, x, y, z, m_chain, m_stone, h=0.55):
    """A velvet neck stand with a necklace draped on it (front on -y)."""
    b.cyl(x, y, z, 0.14, 0.16, 0.05, 'darkwood', 10)
    b.cyl(x, y, z + 0.05, 0.03, 0.03, h * 0.35, 'gold', 6)
    b.cyl(x, y, z + 0.05 + h * 0.35, 0.16, 0.1, h * 0.4, 'velvet', 10)        # shoulders to neck
    b.cyl(x, y, z + 0.05 + h * 0.75, 0.07, 0.065, h * 0.25, 'velvet', 10)     # neck
    n = 10
    zc = z + 0.05 + h * 0.62
    pts = []
    for i in range(n + 1):
        a = math.pi * (0.1 + 0.8 * i / n)
        pts.append((x + math.cos(a) * 0.12, y - math.sin(a) * 0.1 - 0.012, zc - math.sin(a) * 0.09))
    for i in range(n):
        beam(b, pts[i], pts[i + 1], 0.009, 0.009, m_chain)
    gem(b, x, y - 0.115, zc - 0.13, 0.035, m_stone)


def casket(b, x, y, z, w, d, h, m='lacquer'):
    """A lacquered jewel casket with gold trim and a gold clasp."""
    b.box(x, y, z, w, d, h, m)
    b.box(x, y, z + h, w + 0.02, d + 0.02, 0.025, 'gold')
    b.box(x, y, z + h + 0.025, w, d, h * 0.35, m)
    b.box(x, y - d / 2 - 0.01, z + h * 0.6, 0.06, 0.02, 0.08, 'gold')


def display_case(b, x, y, z, w, d, items):
    """A low glass-topped case: a darkwood frame, velvet bed, jewels inside."""
    b.box(x, y, z, w, d, 0.95, 'darkwood')
    b.box(x, y, z + 0.95, w - 0.1, d - 0.1, 0.04, 'velvet')
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(x + sx * (w / 2 - 0.03), y + sy * (d / 2 - 0.03), z + 0.95, 0.06, 0.06, 0.3, 'gold')
    b.box(x, y, z + 1.25, w, d, 0.03, 'glass')
    for i, (m_band, m_gem) in enumerate(items):
        ix = x - w / 2 + 0.25 + i * (w - 0.5) / max(1, len(items) - 1)
        ring_band(b, ix, y - 0.08, z + 0.99, 0.035, m_band, m_gem)
        gem(b, ix + 0.08, y + 0.12, z + 1.02, 0.03, m_gem)


def jewel_shop(b):
    """The jeweller's house: an elegant two-storey shop with an open front, glass
    display cases of rings and stones, necklaces on velvet busts, lacquered
    caskets on shelves, an iron strongbox, a gold-framed signboard with a ring
    and a ruby, and a golden double roof. Same footprint as the tailor's shop.
    Front (shop side) on -y."""
    W, D, H = 11.0, 8.0, 3.8
    b.box(0, 0, -0.6, W + 0.8, D + 0.8, 0.9, 'granite')
    b.box(0, D / 2 - 0.15, 0.3, W, 0.3, H, 'plaster')
    for sx in (-1, 1):
        b.box(sx * (W / 2 - 0.15), 0, 0.3, 0.3, D, H, 'plaster')
    b.box(0, 0, 0.29, W - 0.3, D - 0.3, 0.02, 'planks')
    for i in range(5):                                   # lacquered front posts with gold caps
        x = -W / 2 + 0.2 + i * (W - 0.4) / 4
        b.cyl(x, -D / 2 + 0.2, 0.3, 0.17, 0.15, H, 'lacquer', 10)
        b.cyl(x, -D / 2 + 0.2, 0.3, 0.2, 0.2, 0.18, 'gold', 10)
        b.cyl(x, -D / 2 + 0.2, 0.3 + H - 0.3, 0.19, 0.19, 0.12, 'gold', 10)
    b.box(0, -D / 2 + 0.2, 0.3 + H - 0.45, W, 0.35, 0.45, 'darkwood')
    b.box(0, -D / 2 + 0.01, 0.3 + H - 0.3, W, 0.04, 0.08, 'gold')
    # upper storey: lattice front and a balcony
    z2 = 0.3 + H
    b.box(0, 0.4, z2, W - 0.6, D - 1.2, 3.0, 'plaster', top=False)
    lattice_wall(b, -W / 2 + 0.6, W / 2 - 0.6, -D / 2 + 0.74, z2, 2.6)
    b.box(0, -D / 2 + 0.3, z2 - 0.1, W - 0.4, 1.1, 0.15, 'darkwood')
    for i in range(11):
        b.box(-W / 2 + 0.5 + i * (W - 1.0) / 10, -D / 2 - 0.15, z2, 0.1, 0.1, 0.9, 'lacquer')
    b.box(0, -D / 2 - 0.15, z2 + 0.9, W - 0.8, 0.12, 0.1, 'gold')
    roof(b, W + 0.4, D + 0.4, z2 - 0.15, 0.6, 'roofgold', over=1.0, lift=0.3, ornaments=False)
    roof(b, W - 0.6, D - 1.2, z2 + 3.05, 2.3, 'roofgold', over=1.1, lift=0.5, ridge_m='roofred')
    # three glass display cases inside the open front
    display_case(b, -3.2, -D / 2 + 1.7, 0.3, 2.4, 0.9, [('gold', 'ruby'), ('silver', 'jade'), ('gold', 'sapphire'), ('silver', 'turquoise')])
    display_case(b, 0.0, -D / 2 + 1.7, 0.3, 2.4, 0.9, [('gold', 'pearl'), ('gold', 'jade'), ('silver', 'ruby'), ('gold', 'turquoise')])
    display_case(b, 3.2, -D / 2 + 1.7, 0.3, 2.4, 0.9, [('silver', 'sapphire'), ('gold', 'ruby'), ('silver', 'pearl'), ('gold', 'jade')])
    # necklaces on velvet busts along a stepped stand behind the cases
    b.box(0, 0.9, 0.3, W - 2.0, 0.7, 0.8, 'darkwood')
    b.box(0, 1.3, 0.3, W - 2.0, 0.5, 1.2, 'darkwood')
    for i, (mc, ms) in enumerate((('gold', 'ruby'), ('silver', 'jade'), ('gold', 'pearl'), ('silver', 'sapphire'), ('gold', 'jade'), ('gold', 'turquoise'))):
        x = -3.6 + i * 1.45
        yy, zz = (0.9, 1.1) if i % 2 == 0 else (1.3, 1.5)
        necklace_bust(b, x, yy, zz, mc, ms)
    # shelves of caskets on the back wall, a gold scale and an iron strongbox
    for sh in range(3):
        zz = 0.6 + sh * 0.95
        b.box(0, D / 2 - 0.55, zz, W - 1.2, 0.5, 0.06, 'darkwood')
        for i in range(7):
            m = ('lacquer', 'black', 'darkwood')[(i + sh) % 3]
            casket(b, -W / 2 + 1.3 + i * (W - 2.6) / 6, D / 2 - 0.55, zz + 0.06, 0.45, 0.32, 0.18 + 0.04 * ((i + sh) % 2), m)
    with b.at(W / 2 - 1.2, D / 2 - 1.4, 0.3):            # strongbox
        b.box(0, 0, 0, 1.1, 0.8, 0.9, 'iron')
        b.box(0, -0.41, 0.2, 0.9, 0.02, 0.5, 'steel')
        b.cyl(0, -0.43, 0.42, 0.08, 0.08, 0.06, 'gold', 8)
    with b.at(-W / 2 + 1.2, D / 2 - 1.3, 0.3):            # side table with a balance scale
        b.box(0, 0, 0, 1.2, 0.7, 0.9, 'darkwood')
        b.box(0, 0, 0.9, 1.3, 0.8, 0.05, 'lacquer')
        b.cyl(0, 0, 0.95, 0.12, 0.08, 0.04, 'gold', 8)
        b.cyl(0, 0, 0.99, 0.02, 0.02, 0.5, 'gold', 6)
        beam(b, (-0.35, 0, 1.47), (0.35, 0, 1.47), 0.012, 0.012, 'gold')
        for sx in (-1, 1):
            beam(b, (sx * 0.35, 0, 1.47), (sx * 0.35, 0, 1.25), 0.004, 0.004, 'gold')
            b.cyl(sx * 0.35, 0, 1.2, 0.04, 0.12, 0.05, 'gold', 10)
    # outside: a pair of potted dwarf pines on gold-rimmed stands
    for sx in (-1, 1):
        with b.at(sx * 4.4, -D / 2 - 0.9, 0.3):
            b.cyl(0, 0, 0, 0.36, 0.4, 0.5, 'jade', 10)
            b.cyl(0, 0, 0.5, 0.42, 0.42, 0.06, 'gold', 10)
            b.cyl(0, 0, 0.56, 0.06, 0.08, 0.6, 'darkwood', 6)
            b.cyl(0, 0, 1.0, 0.45, 0.05, 0.5, 'silkgreen', 8)
            b.cyl(0.15, 0.05, 1.25, 0.3, 0.04, 0.35, 'silkgreen', 8)
    # signboard: a gold ring with a ruby on black, gold frame
    b.box(0, -D / 2 - 0.05, z2 + 2.75, 3.4, 0.12, 0.9, 'black')
    b.box(0, -D / 2 - 0.1, z2 + 2.7, 3.6, 0.1, 1.0, 'gold')
    b.box(0, -D / 2 - 0.13, z2 + 2.78, 3.3, 0.06, 0.84, 'black')
    n = 16
    rr = 0.26
    cz = z2 + 3.12
    pts = [(math.cos(i / n * 2 * math.pi) * rr, -D / 2 - 0.19, cz + math.sin(i / n * 2 * math.pi) * rr) for i in range(n)]
    for i in range(n):
        beam(b, pts[i], pts[(i + 1) % n], 0.045, 0.02, 'gold')
    with b.at(0, -D / 2 - 0.22, cz + rr + 0.12):
        b.cyl(0, 0, -0.06, 0.06, 0.12, 0.08, 'ruby', 8)
        b.cyl(0, 0, 0.02, 0.12, 0.07, 0.06, 'ruby', 8)
    for sx in (-1, 1):                                   # pearls on the board's corners
        b.cyl(sx * 1.45, -D / 2 - 0.2, z2 + 2.85, 0.07, 0.07, 0.12, 'pearl', 8)
        b.cyl(sx * 1.45, -D / 2 - 0.2, z2 + 3.38, 0.07, 0.07, 0.12, 'pearl', 8)
    # lanterns
    for lx in (-W / 2 + 0.6, W / 2 - 0.6):
        b.cyl(lx, -D / 2 - 0.25, 2.5, 0.26, 0.26, 0.55, 'paper', 10)
    b.collider(0, D / 2 - 0.15, -0.6, W, 0.6, H + 4.0)
    for sx in (-1, 1):
        b.collider(sx * (W / 2 - 0.15), 0, -0.6, 0.6, D, H + 4.0)
    for cx in (-3.2, 0.0, 3.2):
        b.collider(cx, -D / 2 + 1.7, -0.6, 2.4, 0.9, 2.2)
    b.collider(0, 1.1, -0.6, W - 2.0, 1.1, 2.1)
    b.collider(W / 2 - 1.2, D / 2 - 1.4, -0.6, 1.1, 0.8, 1.8)
    b.collider(-W / 2 + 1.2, D / 2 - 1.3, -0.6, 1.3, 0.8, 1.8)
    for sx in (-1, 1):
        b.collider(sx * 4.4, -D / 2 - 0.9, -0.6, 0.8, 0.8, 1.6)
    b.collider(0, 0, -0.6, W + 0.8, D + 0.8, 0.9)
    b.collider(0, 1.0, z2, W, D - 2.0, 5.0)


def flask(b, x, y, z, s, m):
    """A round potion flask of liquid `m`: bulb, glass neck, cork (s = scale)."""
    b.cyl(x, y, z, 0.05 * s, 0.09 * s, 0.06 * s, m, 10)
    b.cyl(x, y, z + 0.06 * s, 0.09 * s, 0.035 * s, 0.08 * s, m, 10)
    b.cyl(x, y, z + 0.14 * s, 0.025 * s, 0.025 * s, 0.07 * s, 'glass', 8)
    b.cyl(x, y, z + 0.21 * s, 0.028 * s, 0.024 * s, 0.035 * s, 'darkwood', 8)


def vial(b, x, y, z, s, m):
    """A tall square-shouldered vial of liquid `m`."""
    b.cyl(x, y, z, 0.045 * s, 0.045 * s, 0.16 * s, m, 8)
    b.cyl(x, y, z + 0.16 * s, 0.045 * s, 0.018 * s, 0.03 * s, m, 8)
    b.cyl(x, y, z + 0.19 * s, 0.018 * s, 0.018 * s, 0.05 * s, 'glass', 6)
    b.cyl(x, y, z + 0.24 * s, 0.022 * s, 0.02 * s, 0.03 * s, 'darkwood', 6)


def gourd(b, x, y, z, s, m='clay', cord='red'):
    """A bottle gourd (the apothecary's sign): two bulbs and a waist, a cord."""
    b.cyl(x, y, z, 0.07 * s, 0.16 * s, 0.1 * s, m, 12)
    b.cyl(x, y, z + 0.1 * s, 0.16 * s, 0.13 * s, 0.08 * s, m, 12)
    b.cyl(x, y, z + 0.18 * s, 0.13 * s, 0.05 * s, 0.07 * s, m, 12)
    b.cyl(x, y, z + 0.25 * s, 0.05 * s, 0.1 * s, 0.06 * s, m, 12)
    b.cyl(x, y, z + 0.31 * s, 0.1 * s, 0.03 * s, 0.09 * s, m, 12)
    b.cyl(x, y, z + 0.4 * s, 0.022 * s, 0.018 * s, 0.05 * s, 'darkwood', 6)
    b.cyl(x, y, z + 0.235 * s, 0.058 * s, 0.058 * s, 0.03 * s, cord, 10)


def herb_bundle(b, x, y, z, s=1.0, m='herbdry'):
    """Dried herbs hanging head down from a cord tied at z."""
    beam(b, (x, y, z), (x, y, z - 0.2 * s), 0.008, 0.008, 'leather')
    b.cyl(x, y, z - 0.2 * s, 0.025 * s, 0.03 * s, 0.06 * s, 'cloth', 6)        # the tie
    b.cyl(x, y, z - 0.5 * s, 0.11 * s, 0.03 * s, 0.3 * s, m, 7)                 # stalks fanning down
    b.cyl(x, y, z - 0.56 * s, 0.05 * s, 0.11 * s, 0.06 * s, m, 7)


def herb_shop(b):
    """The apothecary's house: a dark-wood shop with a green glazed double roof,
    an open front with a long counter of red (healing) and blue (spirit)
    potion flasks, a wall-high medicine cabinet of little drawers, shelves of
    flasks, vials, porcelain jars and gourds, bundles of dried herbs hanging
    from the beams, a copper brewing pot on a glowing brazier, a mortar and
    pestle, baskets of herbs drying outside and a gourd hanging from the eave
    as the sign. Same footprint as the jeweller's house. Front on -y."""
    W, D, H = 11.0, 8.0, 3.8
    b.box(0, 0, -0.6, W + 0.8, D + 0.8, 0.9, 'granite')
    b.box(0, D / 2 - 0.15, 0.3, W, 0.3, H, 'plaster')
    for sx in (-1, 1):
        b.box(sx * (W / 2 - 0.15), 0, 0.3, 0.3, D, H, 'plaster')
        b.box(sx * (W / 2 - 0.15), 0, 0.3, 0.34, D + 0.04, 0.45, 'darkwood')      # dark wainscot
    b.box(0, D / 2 - 0.15, 0.3, W + 0.04, 0.34, 0.45, 'darkwood')
    b.box(0, 0, 0.29, W - 0.3, D - 0.3, 0.02, 'planks')
    for i in range(5):                                   # dark posts with jade bands
        x = -W / 2 + 0.2 + i * (W - 0.4) / 4
        b.cyl(x, -D / 2 + 0.2, 0.3, 0.17, 0.15, H, 'darkwood', 10)
        b.cyl(x, -D / 2 + 0.2, 0.3, 0.2, 0.2, 0.2, 'granite', 10)
        b.cyl(x, -D / 2 + 0.2, 0.3 + H - 0.35, 0.18, 0.18, 0.12, 'jade', 10)
    b.box(0, -D / 2 + 0.2, 0.3 + H - 0.45, W, 0.35, 0.45, 'darkwood')
    b.box(0, -D / 2 + 0.01, 0.3 + H - 0.32, W, 0.04, 0.1, 'jade')
    # upper storey: lattice front, a narrow balcony
    z2 = 0.3 + H
    b.box(0, 0.4, z2, W - 0.6, D - 1.2, 3.0, 'plaster', top=False)
    lattice_wall(b, -W / 2 + 0.6, W / 2 - 0.6, -D / 2 + 0.74, z2, 2.6, 'darkwood')
    b.box(0, -D / 2 + 0.3, z2 - 0.1, W - 0.4, 1.1, 0.15, 'darkwood')
    for i in range(11):
        b.box(-W / 2 + 0.5 + i * (W - 1.0) / 10, -D / 2 - 0.15, z2, 0.1, 0.1, 0.9, 'darkwood')
    b.box(0, -D / 2 - 0.15, z2 + 0.9, W - 0.8, 0.12, 0.1, 'jade')
    roof(b, W + 0.4, D + 0.4, z2 - 0.15, 0.6, 'roofjade', over=1.0, lift=0.3, ornaments=False)
    roof(b, W - 0.6, D - 1.2, z2 + 3.05, 2.3, 'roofjade', over=1.1, lift=0.5, ridge_m='roofgrey')
    # the long counter across the open front, potions in rows on it
    cy = -D / 2 + 1.6
    b.box(0, cy, 0.3, W - 2.2, 0.7, 0.95, 'darkwood')
    b.box(0, cy, 1.25, W - 2.0, 0.8, 0.06, 'lacquer')
    b.box(0, cy - 0.36, 0.45, W - 2.4, 0.02, 0.6, 'jade')                      # inlaid front panel
    for i in range(14):
        x = -W / 2 + 1.5 + i * (W - 3.0) / 13
        m = 'elixir_red' if i % 2 == 0 else 'elixir_blue'
        flask(b, x, cy - 0.15, 1.31, 1.3, m)
        vial(b, x + 0.18, cy + 0.18, 1.31, 1.0, 'elixir_blue' if i % 2 == 0 else 'elixir_red')
    # a mortar and pestle and a gourd at the counter's ends
    b.cyl(-W / 2 + 1.25, cy, 1.31, 0.12, 0.17, 0.16, 'granite', 10)
    b.cyl(-W / 2 + 1.25, cy, 1.47, 0.12, 0.12, 0.01, 'black', 10)
    beam(b, (-W / 2 + 1.25, cy, 1.4), (-W / 2 + 1.36, cy - 0.06, 1.72), 0.035, 0.035, 'granite')
    gourd(b, W / 2 - 1.25, cy, 1.31, 1.1)
    # the medicine cabinet: the whole back wall in little drawers with brass pulls
    cw, ch, cz0 = W - 1.4, 2.6, 0.3
    b.box(0, D / 2 - 0.6, cz0, cw, 0.6, ch, 'darkwood')
    cols, rows = 14, 8
    for r in range(rows):
        for c in range(cols):
            dx = -cw / 2 + (c + 0.5) * cw / cols
            dz = cz0 + 0.15 + (r + 0.5) * (ch - 0.3) / rows
            m = 'lacquer' if (r + c) % 5 == 0 else 'darkwood'
            b.box(dx, D / 2 - 0.92, dz - 0.12, cw / cols - 0.06, 0.04, 0.24, m)
            b.cyl(dx, D / 2 - 0.96, dz - 0.02, 0.018, 0.018, 0.04, 'gold', 6)
    # porcelain jars and gourds along the cabinet's top
    for i in range(9):
        x = -cw / 2 + 0.5 + i * (cw - 1.0) / 8
        if i % 3 == 1:
            gourd(b, x, D / 2 - 0.6, cz0 + ch, 1.0, 'clay' if i % 2 else 'porcelain')
        else:
            b.cyl(x, D / 2 - 0.6, cz0 + ch, 0.13, 0.17, 0.2, 'porcelain', 12)
            b.cyl(x, D / 2 - 0.6, cz0 + ch + 0.2, 0.17, 0.09, 0.12, 'porcelain', 12)
            b.cyl(x, D / 2 - 0.6, cz0 + ch + 0.12, 0.172, 0.172, 0.05, 'silkblue', 12)
            b.cyl(x, D / 2 - 0.6, cz0 + ch + 0.32, 0.1, 0.08, 0.05, 'silkblue', 12)
    # side walls: three shelves of potions on the left, jars and gourds on the right
    for sx in (-1, 1):
        wx = sx * (W / 2 - 0.55)
        for sh in range(3):
            zz = 0.75 + sh * 0.8
            b.box(wx, 0.3, zz, 0.5, D - 3.4, 0.05, 'darkwood')
            for k in range(7):
                yy = 0.3 - (D - 3.4) / 2 + 0.3 + k * (D - 4.0) / 6
                if sx < 0:
                    flask(b, wx, yy, zz + 0.05, 1.15, 'elixir_red' if (k + sh) % 2 == 0 else 'elixir_blue')
                elif (k + sh) % 3 == 0:
                    gourd(b, wx, yy, zz + 0.05, 0.8, 'clay')
                else:
                    b.cyl(wx, yy, zz + 0.05, 0.1, 0.12, 0.2, 'clay' if k % 2 else 'porcelain', 10)
                    b.cyl(wx, yy, zz + 0.25, 0.12, 0.06, 0.06, 'clay' if k % 2 else 'porcelain', 10)
            for k in (-1, 1):                            # shelf brackets
                b.box(wx, 0.3 + k * ((D - 3.4) / 2 - 0.1), zz - 0.2, 0.06, 0.06, 0.2, 'darkwood')
    # the brewing corner: a copper pot on a glowing brazier
    with b.at(W / 2 - 1.5, D / 2 - 1.9, 0.3):
        b.cyl(0, 0, 0, 0.42, 0.36, 0.45, 'iron', 12)
        b.cyl(0, 0, 0.45, 0.3, 0.3, 0.06, 'ember', 10)
        b.cyl(0, 0, 0.5, 0.26, 0.38, 0.22, 'copper', 12)
        b.cyl(0, 0, 0.72, 0.38, 0.32, 0.18, 'copper', 12)
        b.cyl(0, 0, 0.9, 0.3, 0.3, 0.02, 'herb', 12)                             # the brew
        beam(b, (-0.36, 0, 0.88), (-0.48, 0, 0.98), 0.03, 0.03, 'copper')
        beam(b, (0.36, 0, 0.88), (0.48, 0, 0.98), 0.03, 0.03, 'copper')
        beam(b, (0.05, 0.05, 0.9), (0.25, 0.2, 1.45), 0.03, 0.03, 'darkwood')   # the ladle
    # a low table with a scale and herb trays on the other side
    with b.at(-W / 2 + 1.5, D / 2 - 1.9, 0.3):
        b.box(0, 0, 0, 1.2, 0.7, 0.8, 'darkwood')
        b.box(0, 0, 0.8, 1.3, 0.8, 0.05, 'lacquer')
        for k, m in enumerate(('herb', 'herbdry', 'elixir_red')):
            b.cyl(-0.38 + k * 0.38, 0, 0.85, 0.15, 0.17, 0.05, 'clothb', 10)
            b.cyl(-0.38 + k * 0.38, 0, 0.88, 0.13, 0.1, 0.04, m, 8)
    # dried herbs hanging from a beam under the eave and inside
    for i in range(12):
        x = -W / 2 + 0.9 + i * (W - 1.8) / 11
        herb_bundle(b, x, -D / 2 + 0.55, 0.3 + H - 0.5, 0.9 + 0.2 * (i % 3), ('herbdry', 'herb')[i % 2])
    beam(b, (-W / 2 + 0.4, 0.2, 0.3 + H - 0.3), (W / 2 - 0.4, 0.2, 0.3 + H - 0.3), 0.1, 0.12, 'darkwood')
    for i in range(9):
        x = -W / 2 + 1.3 + i * (W - 2.6) / 8
        herb_bundle(b, x, 0.2, 0.3 + H - 0.36, 1.0, ('herb', 'herbdry')[i % 2])
    # outside: herbs drying in flat baskets on a rack, potted herbs by the steps
    with b.at(-3.9, -D / 2 - 1.0, 0.3):
        for sx in (-0.65, 0.65):
            b.box(sx, 0, 0, 0.08, 0.6, 1.0, 'darkwood')
        for lv in range(3):
            zz = 0.25 + lv * 0.35
            b.box(0, 0, zz, 1.4, 0.65, 0.04, 'darkwood')
            for k in range(2):
                b.cyl(-0.33 + k * 0.66, 0, zz + 0.04, 0.3, 0.31, 0.06, 'clothb', 12)
                b.cyl(-0.33 + k * 0.66, 0, zz + 0.07, 0.26, 0.2, 0.04, ('herb', 'herbdry', 'elixir_red')[(lv + k) % 3], 10)
    with b.at(4.2, -D / 2 - 0.9, 0.3):
        b.cyl(0, 0, 0, 0.34, 0.4, 0.5, 'clay', 10)
        b.cyl(0, 0, 0.5, 0.42, 0.42, 0.05, 'clay', 10)
        for k in range(6):                                # a bushy medicinal herb
            a = k / 6 * 2 * math.pi
            b.cyl(math.cos(a) * 0.15, math.sin(a) * 0.15, 0.5, 0.2, 0.04, 0.55 + 0.1 * (k % 2), 'silkgreen', 7)
        b.cyl(0, 0, 0.5, 0.26, 0.04, 0.75, 'silkgreen', 8)
    # signboard: black with a jade frame and a red gourd; a real gourd hangs at the eave
    b.box(0, -D / 2 - 0.05, z2 + 2.75, 3.4, 0.12, 0.9, 'black')
    b.box(0, -D / 2 - 0.1, z2 + 2.7, 3.6, 0.1, 1.0, 'jade')
    b.box(0, -D / 2 - 0.13, z2 + 2.78, 3.3, 0.06, 0.84, 'black')
    with b.at(0, -D / 2 - 0.2, z2 + 2.82):
        gourd(b, 0, 0, 0, 1.7, 'red', 'gold')
    for sx in (-1, 1):
        with b.at(sx * 1.05, -D / 2 - 0.2, z2 + 2.9):
            flask(b, 0, 0, 0, 2.2, 'elixir_red' if sx < 0 else 'elixir_blue')
    beam(b, (1.9, -D / 2 - 0.35, 0.3 + H - 0.1), (1.9, -D / 2 - 0.35, 0.3 + H - 0.7), 0.02, 0.02, 'cloth')
    with b.at(1.9, -D / 2 - 0.35, 0.3 + H - 1.4):
        gourd(b, 0, 0, 0, 1.6, 'clay', 'red')
    # lanterns
    for lx in (-W / 2 + 0.6, W / 2 - 0.6):
        b.cyl(lx, -D / 2 - 0.25, 2.5, 0.26, 0.26, 0.55, 'paper', 10)
    b.collider(0, D / 2 - 0.15, -0.6, W, 0.6, H + 4.0)
    for sx in (-1, 1):
        b.collider(sx * (W / 2 - 0.15), 0, -0.6, 0.6, D, H + 4.0)
        b.collider(sx * (W / 2 - 0.55), 0.3, -0.6, 0.6, D - 3.4, 3.2)
    b.collider(0, cy, -0.6, W - 2.0, 0.8, 2.2)
    b.collider(0, D / 2 - 0.6, -0.6, cw, 0.8, 3.6)
    b.collider(W / 2 - 1.5, D / 2 - 1.9, -0.6, 0.9, 0.9, 1.9)
    b.collider(-W / 2 + 1.5, D / 2 - 1.9, -0.6, 1.3, 0.8, 1.8)
    b.collider(-3.9, -D / 2 - 1.0, -0.6, 1.5, 0.7, 2.0)
    b.collider(4.2, -D / 2 - 0.9, -0.6, 0.9, 0.9, 1.9)
    b.collider(0, 0, -0.6, W + 0.8, D + 0.8, 0.9)
    b.collider(0, 1.0, z2, W, D - 2.0, 5.0)


BUILD = {f.__name__: f for f in (hall, pagoda, gate_tower, city_wall, wall_tower, house, house_tall, paifang,
                                  lantern_post, market_stall, well, stage_dais, palace, inn, caravanserai,
                                  temple, temple_jade, pavilion, drum_tower, shop_row, canal_wall, canal_bridge,
                                  banner, crates, courtyard_wall, tailor_shop, weapon_shop, jewel_shop, herb_shop)}


def orient(bm):
    """Make every face point outwards.

    The builders emit loose faces, so first weld them into connected shells
    (on loose faces recalc_face_normals flips about a third of them at random).
    Each shell is then made consistent with its neighbours by topology, and
    turned as a whole to whichever side most of its area was built facing: the
    topology fixes the odd face a builder wound backwards (a vault, an arch),
    the builders' intent picks outside from inside on open shells such as a
    bridge side or a box without a bottom, where the topology cannot tell."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    bm.normal_update()
    built = {f: f.normal.copy() for f in bm.faces}
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    seen = set()
    for f0 in bm.faces:
        if f0 in seen:
            continue
        shell, todo = [], [f0]
        seen.add(f0)
        while todo:
            f = todo.pop()
            shell.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g)
                        todo.append(g)
        vote = sum(f.normal.dot(built[f]) * f.calc_area() for f in shell)
        if vote < 0.0:
            bmesh.ops.reverse_faces(bm, faces=shell)
    bm.normal_update()


def to_object(b, name):
    me = bpy.data.meshes.new(name)
    orient(b.bm)
    b.bm.to_mesh(me)
    for m in b.mats:
        mat = bpy.data.materials.get(m) or bpy.data.materials.new(m)
        if m in FLAT and mat.use_nodes is False:
            mat.use_nodes = True
            bs = mat.node_tree.nodes['Principled BSDF']
            col, r, mt = FLAT[m]
            bs.inputs['Base Color'].default_value = (*col, 1)
            bs.inputs['Roughness'].default_value = r
            bs.inputs['Metallic'].default_value = mt
            if m == 'paper':
                bs.inputs['Emission Color'].default_value = (*col, 1)
                bs.inputs['Emission Strength'].default_value = 3.0
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    b.bm.free()
    return o


SOURCE = 'tools/pc/build_architecture.py'   # recorded in the manifest (other builders override it)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    os.makedirs(OUT, exist_ok=True)
    man_p = os.path.join(OUT, 'architecture.json')
    man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    for name, fn in BUILD.items():
        if argv and name not in argv:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        b = B()
        fn(b)
        o = to_object(b, name)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.remove_doubles(threshold=0.001)
        bpy.ops.object.mode_set(mode='OBJECT')
        p = os.path.join(OUT, name + '.glb')
        bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True)
        co = [v.co for v in o.data.vertices]
        size = [round(max(c.x for c in co) - min(c.x for c in co), 1), round(max(c.z for c in co), 1), round(max(c.y for c in co) - min(c.y for c in co), 1)]
        man[name] = {'file': name + '.glb', 'size': size, 'tris': sum(len(p.vertices) - 2 for p in o.data.polygons),
                     'colliders': b.colliders, 'license': 'project-original', 'source': SOURCE}
        print('ARCH', name, size, man[name]['tris'], len(b.colliders))
    json.dump(man, open(man_p, 'w'), indent=1)


if __name__ == "__main__":
    main()
