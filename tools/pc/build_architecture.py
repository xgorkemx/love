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
        'clothb': ((0.85, 0.78, 0.6), 0.85, 0.0)}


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


BUILD = {f.__name__: f for f in (hall, pagoda, gate_tower, city_wall, wall_tower, house, house_tall, paifang,
                                  lantern_post, market_stall, well, stage_dais)}


def to_object(b, name):
    me = bpy.data.meshes.new(name)
    b.bm.normal_update()
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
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
                     'colliders': b.colliders, 'license': 'project-original', 'source': 'tools/pc/build_architecture.py'}
        print('ARCH', name, size, man[name]['tris'], len(b.colliders))
    json.dump(man, open(man_p, 'w'), indent=1)


main()
