"""Procedural city architecture built in Blender and exported as GLB.

    blender -b --factory-startup --python tools/blender/architecture.py [-- name ...]

Writes public/assets/environment/{castles,buildings,props}/<name>.glb and
merges an entry per model into public/assets/environment/manifest.json.

Every model is real geometry: arched passages are cut through walls, towers
have corbelled parapets and merlons, roofs have thickness and overhangs. Faces
carry a material slot named after the PBR surface the game puts on them
(stone, block, plaster, adobe, wood, darkwood, roof, slate, tile, paving,
metal, gold, cloth, paint, water) and a COLOR_0 tint. Two meshes per file:
<name>_lod0 (full detail) and <name>_lod1 (no merlons / small ornaments,
fewer segments) for distance.

Geometry is written in game space: metres, +Y up, +Z is the front. The
origin is the centre of the footprint at ground level.
"""
import bpy, bmesh, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'public', 'assets', 'environment')

RUNTIME_OFF = {'stone_bridge'}  # in the library, not yet placed in the world

MATS = ['stone', 'block', 'plaster', 'adobe', 'wood', 'darkwood', 'roof', 'slate', 'tile',
        'paving', 'metal', 'gold', 'cloth', 'paint', 'water']


def hexcol(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


TINT = {
    'stone': '#c4bcae', 'block': '#dccbaa', 'plaster': '#eee4d2', 'adobe': '#dcbc8e',
    'wood': '#9a6c48', 'darkwood': '#5e4030', 'roof': '#b4643e', 'slate': '#6a7380',
    'tile': '#59666a', 'paving': '#c9bba2', 'metal': '#454548', 'gold': '#d8aa48',
    'cloth': '#a8302a', 'paint': '#a8302a', 'water': '#1d3c46',
}


class B:
    """Mesh builder in game space with a transform stack."""

    def __init__(self, detail=True):
        self.detail = detail
        self.bm = bmesh.new()
        self.cols = []
        self.M = np.eye(4)
        self.stack = []
        self.colliders = []

    # -- transforms
    def push(self, x=0, y=0, z=0, ry=0, s=1):
        self.stack.append(self.M.copy())
        c, sn = math.cos(ry), math.sin(ry)
        T = np.array([[c * s, 0, sn * s, x], [0, s, 0, y], [-sn * s, 0, c * s, z], [0, 0, 0, 1]])
        self.M = self.M @ T
        return self

    def pop(self):
        self.M = self.stack.pop()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.pop()

    def at(self, x=0, y=0, z=0, ry=0, s=1):
        return self.push(x, y, z, ry, s)

    def w(self, p):
        v = self.M @ np.array([p[0], p[1], p[2], 1.0])
        return v[:3]

    # -- raw faces
    def face(self, pts, mat, tint=None):
        if len(pts) < 3:
            return
        vs = []
        for p in pts:
            g = self.w(p)
            vs.append(self.bm.verts.new((g[0], -g[2], g[1])))
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return
        f.material_index = MATS.index(mat)
        self.cols.append((f, hexcol(tint or TINT[mat])))

    def collider(self, x, z, w, d, ry=0):
        """Axis-aligned (local) footprint box, stored in model space."""
        c = self.w((x, 0, z))
        yaw = math.atan2(self.M[0, 2], self.M[0, 0])
        self.colliders.append([round(float(c[0]), 2), round(float(c[2]), 2), round(w / 2, 2), round(d / 2, 2), round(-yaw + ry, 4)])

    # -- primitives
    def box(self, x, y, z, w, h, d, mat, tint=None, top=True, bottom=False):
        x0, x1, y0, y1, z0, z1 = x - w / 2, x + w / 2, y, y + h, z - d / 2, z + d / 2
        F = self.face
        F([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat, tint)
        F([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], mat, tint)
        F([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], mat, tint)
        F([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], mat, tint)
        if top:
            F([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], mat, tint)
        if bottom:
            F([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], mat, tint)

    @staticmethod
    def ring(n, r, phase=0.0, cx=0.0, cz=0.0):
        return [(cx + r * math.cos(phase + i * 2 * math.pi / n), cz - r * math.sin(phase + i * 2 * math.pi / n)) for i in range(n)]

    def prism(self, poly, y0, y1, mat, tint=None, top=True, bottom=False, top_mat=None):
        n = len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            self.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat, tint)
        if top:
            self.face([(p[0], y1, p[1]) for p in poly], top_mat or mat, tint if not top_mat else None)
        if bottom:
            self.face([(p[0], y0, p[1]) for p in reversed(poly)], mat, tint)

    def cyl(self, x, y, z, r, h, n, mat, tint=None, top=True, phase=0.0):
        self.prism(self.ring(n, r, phase, x, z), y, y + h, mat, tint, top)

    def cone(self, x, y, z, r, h, n, mat, tint=None, r2=0.0, phase=0.0, bottom=False):
        lo = self.ring(n, r, phase, x, z)
        hi = self.ring(n, r2, phase, x, z) if r2 > 0 else None
        for i in range(n):
            a, b = lo[i], lo[(i + 1) % n]
            if hi:
                c, d = hi[(i + 1) % n], hi[i]
                self.face([(a[0], y, a[1]), (b[0], y, b[1]), (c[0], y + h, c[1]), (d[0], y + h, d[1])], mat, tint)
            else:
                self.face([(a[0], y, a[1]), (b[0], y, b[1]), (x, y + h, z)], mat, tint)
        if hi:
            self.face([(p[0], y + h, p[1]) for p in hi], mat, tint)
        if bottom:
            self.face([(p[0], y, p[1]) for p in reversed(lo)], mat, tint)

    def slab(self, quad, mat, tint=None, t=0.18):
        """A sloped roof plane with thickness (top + underside + edges)."""
        self.face(quad, mat, tint)
        lo = [(p[0], p[1] - t, p[2]) for p in quad]
        self.face(list(reversed(lo)), mat, tint)
        n = len(quad)
        for i in range(n):
            a, b = quad[i], quad[(i + 1) % n]
            self.face([lo[i], lo[(i + 1) % n], b, a], mat, tint)

    def gable(self, w, d, y0, h, o=0.6, mat='roof', tint=None, end_mat='plaster', end_tint=None, ends=True):
        """Gable roof, ridge along X, over a w x d footprint."""
        X, Z, yr = w / 2 + o, d / 2 + o, y0 + h
        dy = h * o / (d / 2) if d > 0 else 0
        ye = y0 - dy
        self.slab([(-X, ye, Z), (X, ye, Z), (X, yr, 0), (-X, yr, 0)], mat, tint)
        self.slab([(X, ye, -Z), (-X, ye, -Z), (-X, yr, 0), (X, yr, 0)], mat, tint)
        if ends:
            self.face([(w / 2, y0, d / 2), (w / 2, y0, -d / 2), (w / 2, yr, 0)], end_mat, end_tint)
            self.face([(-w / 2, y0, -d / 2), (-w / 2, y0, d / 2), (-w / 2, yr, 0)], end_mat, end_tint)

    def hip(self, w, d, y0, h, o=0.6, mat='roof', tint=None, lift=0.0):
        """Hip roof (ridge along X when w > d). `lift` raises the eave corners (eastern style)."""
        W, D = w / 2 + o, d / 2 + o
        yr = y0 + h
        r = max(0.0, W - D)
        ye = y0 - h * o / max(0.1, d / 2)
        E = [(-W, ye + lift, -D), (W, ye + lift, -D), (W, ye + lift, D), (-W, ye + lift, D)]
        mid = lambda a, b: ((a[0] + b[0]) / 2, ye, (a[2] + b[2]) / 2)
        R0, R1 = (-r, yr, 0), (r, yr, 0)
        # each side split at its middle so lifted corners curve up
        for (a, b, ra, rb) in [(E[3], E[2], R0, R1), (E[1], E[0], R1, R0)]:
            m = mid(a, b)
            if r > 0.01:
                self.slab([a, m, ((ra[0] + rb[0]) / 2, yr, 0), ra], mat, tint)
                self.slab([m, b, rb, ((ra[0] + rb[0]) / 2, yr, 0)], mat, tint)
            else:
                self.slab([a, m, ra], mat, tint)
                self.slab([m, b, ra], mat, tint)
        for (a, b, rr) in [(E[2], E[1], R1), (E[0], E[3], R0)]:
            m = mid(a, b)
            self.slab([a, m, rr], mat, tint)
            self.slab([m, b, rr], mat, tint)

    def strip(self, xs, bot, top, z0, z1, mat, tint=None, ends=True):
        """Solid between z0..z1 whose outline along X is bot(x)..top(x): cuts arches."""
        F = self.face
        for i in range(len(xs) - 1):
            xi, xj = xs[i], xs[i + 1]
            bi, bj, ti, tj = bot[i], bot[i + 1], top[i], top[i + 1]
            if xj - xi > 1e-6:
                F([(xi, bi, z1), (xj, bj, z1), (xj, tj, z1), (xi, ti, z1)], mat, tint)
                F([(xj, bj, z0), (xi, bi, z0), (xi, ti, z0), (xj, tj, z0)], mat, tint)
                F([(xi, ti, z1), (xj, tj, z1), (xj, tj, z0), (xi, ti, z0)], mat, tint)
            if abs(bj - bi) > 1e-6 or xj - xi > 1e-6:
                if bi > 1e-3 or bj > 1e-3:
                    F([(xi, bi, z0), (xj, bj, z0), (xj, bj, z1), (xi, bi, z1)], mat, tint)
        if ends:
            x, b, t = xs[0], bot[0], top[0]
            F([(x, b, z0), (x, b, z1), (x, t, z1), (x, t, z0)], mat, tint)
            x, b, t = xs[-1], bot[-1], top[-1]
            F([(x, b, z1), (x, b, z0), (x, t, z0), (x, t, z1)], mat, tint)

    @staticmethod
    def arch_profile(x0, x1, top, openings, n=10):
        """xs/bot/top lists for a wall from x0..x1 with arched openings
        [(cx, half_width, spring_height)], bottom at 0 elsewhere."""
        xs, bot = [x0], [0.0]
        for cx, a, s in sorted(openings):
            xs += [cx - a, cx - a]
            bot += [0.0, s]
            for k in range(1, n):
                t = math.pi - k * math.pi / n
                xs.append(cx + a * math.cos(t))
                bot.append(s + a * math.sin(t))
            xs += [cx + a, cx + a]
            bot += [s, 0.0]
        xs.append(x1)
        bot.append(0.0)
        tops = [top(x) if callable(top) else top for x in xs]
        return xs, bot, tops

    def arch_panel(self, x, y, z, w, h, mat='water', tint=None, n=8, frame=None):
        """Flat arched opening (window / door leaf) facing +Z at depth z."""
        r = w / 2
        ys = y + h - r
        pts = [(x - r, y, z), (x + r, y, z)]
        for k in range(n + 1):
            t = k * math.pi / n
            pts.append((x + r * math.cos(t), ys + r * math.sin(t), z))
        pts.append((x - r, y, z))
        pts = pts[:-1]
        pts2 = [pts[0], pts[1]] + pts[2:]
        self.face(pts2, mat, tint)
        if frame and self.detail:
            self.box(x, y - 0.18, z + 0.05, w + 0.5, 0.18, 0.3, frame)

    def rect_panel(self, x, y, z, w, h, mat='water', tint=None, frame=None, sill=True):
        self.face([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y + h, z), (x - w / 2, y + h, z)], mat, tint)
        if frame and self.detail:
            if sill:
                self.box(x, y - 0.15, z + 0.06, w + 0.4, 0.15, 0.25, frame)
            self.box(x, y + h, z + 0.04, w + 0.4, 0.22, 0.2, frame)

    def disc(self, x, y, z, r, n, mat, tint=None):
        self.face([(x + r * math.cos(i * 2 * math.pi / n), y + r * math.sin(i * 2 * math.pi / n), z) for i in range(n)], mat, tint)

    def merlons_line(self, x0, x1, y, z, t, mat='stone', tint=None, mw=0.9, mh=1.1, gap=0.8):
        if not self.detail:
            return
        L = x1 - x0
        n = max(1, int((L + gap) / (mw + gap)))
        step = L / n
        for i in range(n):
            self.box(x0 + step * (i + 0.5), y, z, min(mw, step * 0.6), mh, t, mat, tint)

    def merlons_ring(self, r, y, t=0.6, mat='stone', tint=None, n=None, mh=1.1):
        if not self.detail:
            return
        n = n or max(8, int(2 * math.pi * r / 1.7))
        for i in range(n):
            a = (i + 0.5) * 2 * math.pi / n
            with self.at(math.cos(a) * (r - t / 2), y, -math.sin(a) * (r - t / 2), ry=a + math.pi / 2):
                self.box(0, 0, 0, 2 * math.pi * r / n * 0.55, mh, t, mat, tint)

    # -- composite parts
    def round_tower(self, x, z, r, h, roof='slate', roof_h=None, seg=16, tint=None, windows=3, cap='cone'):
        seg = seg if self.detail else max(8, seg // 2)
        with self.at(x, 0, z):
            self.cyl(0, -0.5, 0, r * 1.08, 1.6, seg, 'stone', tint)          # battered plinth
            self.cyl(0, 1.1, 0, r, h - 1.1, seg, 'stone', tint)
            self.cyl(0, h, 0, r * 1.14, 1.0, seg, 'stone', tint)            # corbelled ring
            if self.detail:
                for i in range(seg):
                    a = (i + 0.5) * 2 * math.pi / seg
                    with self.at(math.cos(a) * r * 1.02, h - 0.7, -math.sin(a) * r * 1.02, ry=a + math.pi / 2):
                        self.box(0, 0, 0, 0.35, 0.7, 0.4, 'stone', tint)
            if cap == 'cone':
                self.cyl(0, h + 1.0, 0, r * 1.14, 1.0, seg, 'stone', tint, top=True)
                rh = roof_h or r * 1.9
                self.cone(0, h + 1.9, 0, r * 1.3, rh, seg, roof)
                if self.detail:
                    self.cyl(0, h + 1.9 + rh - 0.2, 0, 0.12, 2.2, 6, 'metal')
                    self.cone(0, h + 1.9 + rh + 1.6, 0, 0.35, 0.9, 6, 'gold')
            else:
                self.merlons_ring(r * 1.14, h + 1.0, 0.55, 'stone', tint)
            if self.detail:
                for k in range(windows):
                    a = k * 2 * math.pi / windows + 0.4
                    with self.at(math.cos(a) * (r + 0.02), 0, -math.sin(a) * (r + 0.02), ry=a + math.pi / 2):
                        for yy in (h * 0.35, h * 0.65):
                            self.arch_panel(0, yy, 0, 0.5, 1.5, 'water')

    def square_tower(self, x, z, s, h, roof='slate', roof_h=None, tint=None, cap='hip'):
        with self.at(x, 0, z):
            self.box(0, -0.5, 0, s + 0.5, 1.4, s + 0.5, 'stone', tint)
            self.box(0, 0.9, 0, s, h - 0.9, s, 'stone', tint)
            self.box(0, h, 0, s + 0.8, 0.9, s + 0.8, 'stone', tint)
            if cap == 'hip':
                self.hip(s + 0.6, s + 0.6, h + 0.9, roof_h or s * 1.1, 0.4, roof)
                if self.detail:
                    self.cone(0, h + 0.9 + (roof_h or s * 1.1) - 0.1, 0, 0.3, 1.4, 6, 'gold')
            else:
                for k in range(4):
                    with self.at(ry=k * math.pi / 2):
                        self.merlons_line(-(s + 0.8) / 2, (s + 0.8) / 2, h + 0.9, (s + 0.8) / 2 - 0.3, 0.6, 'stone', tint)
            if self.detail:
                for k in range(4):
                    with self.at(ry=k * math.pi / 2):
                        for yy in (h * 0.4, h * 0.7):
                            self.arch_panel(0, yy, s / 2 + 0.02, 0.6, 1.6, 'water')

    def banner(self, x, y, z, w, h, tint='#8e2a22'):
        """Hanging cloth banner on a +Z facing wall, pointed bottom."""
        self.face([(x - w / 2, y, z), (x, y - 0.8, z), (x + w / 2, y, z), (x + w / 2, y + h, z), (x - w / 2, y + h, z)], 'cloth', tint)
        if self.detail:
            self.box(x, y + h, z + 0.05, w + 0.4, 0.15, 0.15, 'darkwood')
            self.disc(x, y + h * 0.55, z + 0.02, w * 0.28, 8, 'gold')


# ====================================================================== castles
def grand_keep(b):
    """Aurelion's royal keep: plinth, 4 round corner towers, a tall central donjon."""
    st = '#c9c1b2'
    b.box(0, -1, 0, 38, 2.6, 38, 'block')                         # plinth
    if b.detail:
        for k in range(4):                                       # grand stair front
            b.box(0, -1 + k * 0.4, 19 + 4 - k * 1.0, 14 - k * 0.8, 0.4 + 0.0, 2.0, 'block')
    b.box(0, 1.6, 0, 28, 20, 28, 'stone', st)
    b.box(0, 8.4, 0, 28.6, 0.6, 28.6, 'block')                    # string courses
    b.box(0, 15.0, 0, 28.6, 0.6, 28.6, 'block')
    b.box(0, 21.6, 0, 29.4, 1.1, 29.4, 'stone', st)
    for k in range(4):
        with b.at(ry=k * math.pi / 2):
            b.merlons_line(-14.7, 14.7, 22.7, 14.4, 0.7, 'stone', st)
            if b.detail:
                for i in range(-2, 3):
                    for yy in (4.0, 10.2, 16.6):
                        if k == 0 and i == 0 and yy == 4.0:
                            continue
                        b.arch_panel(i * 4.6, yy, 14.02, 1.3, 2.8, 'water', frame='block')
                for i in (-1, 1):                                # pilaster buttresses
                    b.box(i * 7, 1.6, 14.2, 1.4, 19, 0.8, 'stone', st)
    # main door
    b.box(0, 1.6, 14.4, 7.6, 8.4, 1.2, 'block')
    b.arch_panel(0, 1.6, 15.02, 5.0, 7.2, 'darkwood')
    if b.detail:
        for i in (-1, 1):
            b.banner(i * 4.8, 10.5, 14.1, 2.0, 5.5, '#2a3f7a')
    # corner towers
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.round_tower(sx * 14, sz * 14, 5.0, 27, 'slate', 10, tint=st, seg=20)
    # central donjon
    b.box(0, 22.7, -2, 12, 13, 12, 'stone', st)
    b.box(0, 35.7, -2, 12.8, 1.0, 12.8, 'stone', st)
    with b.at(0, 0, -2):
        b.hip(12.8, 12.8, 36.7, 9.5, 0.5, 'slate')
        if b.detail:
            for k in range(4):
                with b.at(ry=k * math.pi / 2):
                    for i in (-3, 0, 3):
                        b.arch_panel(i, 27, 6.02, 1.0, 2.4, 'water', frame='block')
            b.cyl(0, 45.8, 0, 0.15, 3.4, 6, 'metal')
            b.cone(0, 48.6, 0, 0.55, 1.4, 8, 'gold')
    b.collider(0, 0, 38, 38)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.collider(sx * 14, sz * 14, 10, 10)


def curtain_wall(b):
    """20 m stone curtain wall with walkway, merlons and arrow slits (+Z = outside)."""
    st = '#c9c1b2'
    L, H, T = 20, 9, 3.2
    b.box(0, -1, 0, L, 2.2, T + 1.2, 'stone', st)                 # battered footing
    b.box(0, 1.2, 0, L, H - 1.2, T, 'stone', st)
    b.box(0, H, T / 2 - 0.1, L, 0.5, 0.9, 'stone', st)             # corbel line outside
    b.box(0, H, 0, L, 0.3, T + 0.6, 'stone', st)
    b.merlons_line(-L / 2, L / 2, H + 0.3, T / 2 + 0.05, 0.7, 'stone', st, mw=1.2, mh=1.4, gap=0.9)
    if b.detail:
        b.box(0, H + 0.3, -T / 2 + 0.15, L, 0.9, 0.3, 'stone', st)   # inner parapet
        for i in range(-3, 4):
            b.rect_panel(i * 2.8, 4.2, T / 2 + 0.02, 0.22, 1.6, 'water')
        for i in range(-4, 5):                                    # inner buttresses
            if i % 2 == 0:
                b.box(i * 2.4, -0.5, -T / 2 - 0.4, 1.0, H - 1.5, 0.8, 'stone', st)
    b.collider(0, 0, L, T + 1.2)


def wall_tower_round(b):
    b.round_tower(0, 0, 5.2, 16, 'slate', 9, tint='#c9c1b2', seg=20, windows=4)
    b.collider(0, 0, 10.6, 10.6)


def gatehouse(b):
    """Twin-towered gatehouse with an arched passage and portcullis (passage along Z)."""
    st = '#c9c1b2'
    W, D, H = 12, 12, 13
    xs, bot, top = B.arch_profile(-W / 2, W / 2, H, [(0, 3.4, 4.6)], n=12 if b.detail else 6)
    b.strip(xs, bot, top, -D / 2, D / 2, 'stone', st)
    b.box(0, H, 0, W + 0.6, 0.8, D + 0.6, 'stone', st)
    for k in (0, 2):
        with b.at(ry=k * math.pi / 2):
            b.merlons_line(-W / 2, W / 2, H + 0.8, D / 2, 0.7, 'stone', st)
            if b.detail:
                # voussoir ring and coat of arms
                for i in range(9):
                    t = math.pi - i * math.pi / 8
                    with b.at(3.75 * math.cos(t), 4.6 + 3.75 * math.sin(t), D / 2 + 0.1, ry=0):
                        b.box(0, -0.35, 0, 0.7, 0.7, 0.3, 'block')
                b.disc(0, 10.3, D / 2 + 0.04, 1.3, 12, 'gold')
    if b.detail:
        # portcullis half raised
        for i in range(-3, 4):
            b.box(i * 0.95, 5.0, 2.2, 0.12, 4.0, 0.12, 'metal')
        for j in range(4):
            b.box(0, 5.4 + j * 1.0, 2.2, 6.6, 0.12, 0.14, 'metal')
    for sx in (-1, 1):
        b.square_tower(sx * (W / 2 + 3.6), 0, 7.4, 18, 'slate', 7, tint=st)
        if b.detail:
            with b.at(sx * (W / 2 + 3.6), 0, 0):
                b.banner(0, 9.5, 3.72, 2.2, 5.0, '#2a3f7a')
    for sx in (-1, 1):
        b.collider(sx * (W / 2 + 3.6), 0, 8.2, 8.2)
        b.collider(sx * 4.6, 0, 2.4, D)


def stone_bridge(b):
    """Three-arch stone bridge, 36 m along X, deck 6 m wide."""
    L, Wd, top = 36, 6.0, 6.4
    ops = [(-12, 4.2, 1.2), (0, 5.0, 1.0), (12, 4.2, 1.2)]
    xs, bot, tops = B.arch_profile(-L / 2, L / 2, lambda x: top - 0.9 * (abs(x) / (L / 2)) ** 2 * 1.6, ops, n=12 if b.detail else 6)
    b.strip(xs, bot, tops, -Wd / 2, Wd / 2, 'block', '#d2c3a6')
    for sz in (-1, 1):                                           # parapets
        px, pb, pt = xs, [t for t in tops], [t + 1.0 for t in tops]
        b.strip([x for x in px], pb, pt, sz * Wd / 2 - (0.45 if sz > 0 else 0), sz * Wd / 2 + (0 if sz > 0 else 0.45), 'block', '#d2c3a6')
    # piers with cutwaters
    for x in (-6.4, 6.4):
        for sz in (-1, 1):
            with b.at(x, 0, sz * (Wd / 2), ry=0 if sz > 0 else math.pi):
                b.prism([(-1.3, 0), (0, -1.6), (1.3, 0)][::-1], -2, 4.2, 'block', '#cdbd9e')
                b.cone(0, 4.2, -0.53, 1.0, 1.0, 4, 'block', '#cdbd9e', phase=math.pi / 4)
    b.box(-L / 2 - 1, -1.5, 0, 3, 1.5 + top * 0.3, Wd + 1, 'block', '#cdbd9e')
    b.box(L / 2 + 1, -1.5, 0, 3, 1.5 + top * 0.3, Wd + 1, 'block', '#cdbd9e')


def garden_bridge(b):
    """Marble garden bridge, 28 m along X, its deck follows the game's arched
    deck curve (rise 1.4 m) so it matches the walkable deck exactly."""
    L, Wd, rise = 28.0, 3.6, 1.4
    n = 28 if b.detail else 12
    xs = [-L / 2 + i * L / n for i in range(n + 1)]
    span = 7.0
    for k in (-span, span):
        if k not in xs:
            xs.append(k)
    xs.sort()
    top = [rise * (1 - (2 * x / L) ** 2) for x in xs]
    bot = [max(-0.6, 1.25 * math.sqrt(max(0.0, 1 - (x / span) ** 2)) - 0.6) if abs(x) < span else -0.6 for x in xs]
    b.strip(xs, bot, top, -Wd / 2, Wd / 2, 'block', '#ebe5d8')
    for sz in (-1, 1):
        z0 = Wd / 2 if sz > 0 else -Wd / 2 - 0.3
        b.strip(xs, top, [t + 0.85 for t in top], z0, z0 + 0.3, 'block', '#f2ede2')
    if b.detail:
        for x in (-L / 2 + 0.3, L / 2 - 0.3):
            for sz in (-1, 1):
                b.box(x, 0, sz * (Wd / 2 + 0.15), 0.6, 1.4, 0.6, 'block', '#f2ede2')
                b.cone(x, 1.4, sz * (Wd / 2 + 0.15), 0.35, 0.6, 8, 'block', '#f2ede2')


# ====================================================================== sacred & palaces
def cathedral(b):
    """Gothic cathedral: nave + aisles, transept, apse, twin west towers with spires.
    Entrance faces +Z."""
    st, sl = '#d6ccb8', 'slate'
    NW, NL, NH = 12, 40, 19            # nave
    AW, AH = 6, 9                      # aisles
    zf = NL / 2
    # nave (ridge along Z)
    b.box(0, 0, 0, NW, NH, NL, 'block', st)
    with b.at(ry=math.pi / 2):
        b.gable(NL, NW, NH, 8.5, 0.5, sl, end_mat='block', end_tint=st)
        # aisles (lean-to roofs)
        for s in (-1, 1):
            b.box(0, 0, s * (NW / 2 + AW / 2), NL - 6, AH, AW, 'block', st)
            zo, zi = s * (NW / 2 + AW + 0.5), s * (NW / 2)
            q = [(-NL / 2 + 3, AH - 0.3, zo), (NL / 2 - 3, AH - 0.3, zo), (NL / 2 - 3, AH + 4.2, zi), (-NL / 2 + 3, AH + 4.2, zi)]
            b.slab(q if s > 0 else [q[1], q[0], q[3], q[2]], sl)
            if b.detail:
                for i in range(-4, 5):
                    xx = i * 3.8
                    if abs(xx) < 5:                       # leave the transept free
                        continue
                    with b.at(xx, 0, s * (NW / 2 + AW), ry=0 if s > 0 else math.pi):
                        b.box(0, 0, 0.5, 1.2, AH + 1.2, 1.4, 'block', st)          # buttress
                        b.arch_panel(1.9, 2.4, 0.02, 1.5, 4.2, 'water', frame='block')
                    with b.at(xx, 0, s * NW / 2, ry=0 if s > 0 else math.pi):
                        b.arch_panel(1.9, AH + 4.8, 0.02, 1.3, 4.0, 'water')       # clerestory
                        # flying buttress
                        b.box(0, AH + 3.2, AW / 2 + 0.2, 0.7, 0.8, AW + 0.6, 'block', st)
    # transept (ridge along X)
    TW, TL = 10, 34
    b.box(0, 0, -2, TL, NH - 2, TW, 'block', st)
    with b.at(0, 0, -2):
        b.gable(TL, TW, NH - 2, 7.5, 0.5, sl, end_mat='block', end_tint=st)
        if b.detail:
            for s in (-1, 1):
                with b.at(s * TL / 2, 0, 0, ry=s * math.pi / 2):
                    b.disc(0, NH - 6, 0.04, 2.4, 16, 'water')
                    b.disc(0, NH - 6, 0.02, 2.9, 16, 'block', st)
                    b.arch_panel(0, 2.0, 0.04, 3.0, 7.0, 'water', frame='block')
    # crossing tower + spire
    with b.at(0, 0, -2):
        b.box(0, NH, 0, 8, 7, 8, 'block', st)
        b.box(0, NH + 7, 0, 8.8, 0.8, 8.8, 'block', st)
        b.cone(0, NH + 7.8, 0, 4.4, 16, 8 if b.detail else 4, sl, phase=math.pi / 8)
        if b.detail:
            for k in range(4):
                with b.at(ry=k * math.pi / 2):
                    b.arch_panel(0, NH + 1.5, 4.02, 1.6, 4.2, 'water')
            b.cone(0, NH + 23.4, 0, 0.5, 1.6, 6, 'gold')
    # apse (half octagon) at the back
    with b.at(0, 0, -NL / 2):
        poly = [(NW / 2 * math.cos(a), -NW / 2 * math.sin(a)) for a in [i * math.pi / 4 for i in range(5)]]
        poly = [(-p[0], p[1]) for p in poly]
        apse = [(x, z) for (x, z) in poly]
        b.prism(list(reversed(apse)), 0, NH - 3, 'block', st)
        b.cone(0, NH - 3, 0, NW / 2 + 0.5, 6, 8 if b.detail else 4, sl, phase=math.pi / 8)
    # west front: two towers + portal + rose window
    TS, TH = 8, 34
    for s in (-1, 1):
        x = s * (NW / 2 + TS / 2 - 1)
        with b.at(x, 0, zf):
            b.box(0, 0, 0, TS, TH, TS, 'block', st)
            b.box(0, TH, 0, TS + 0.8, 1.0, TS + 0.8, 'block', st)
            for k in range(4):
                with b.at(ry=k * math.pi / 2):
                    b.merlons_line(-TS / 2 - 0.4, TS / 2 + 0.4, TH + 1.0, TS / 2 + 0.1, 0.5, 'block', st, mw=0.6, mh=1.2, gap=0.6)
                    if b.detail:
                        b.arch_panel(0, TH - 9, TS / 2 + 0.02, 1.6, 6.0, 'water', frame='block')
                        b.arch_panel(0, TH - 19, TS / 2 + 0.02, 1.2, 3.4, 'water')
                        for c in (-1, 1):
                            b.box(c * (TS / 2 - 0.3), 0, TS / 2 + 0.35, 0.9, TH - 4, 0.7, 'block', st)
            b.cone(0, TH + 1.0, 0, TS / 2 - 0.4, 18, 8 if b.detail else 4, sl, phase=math.pi / 8)
            if b.detail:
                for c in ((-1, -1), (1, -1), (1, 1), (-1, 1)):       # pinnacles
                    b.cone(c[0] * (TS / 2 - 0.1), TH + 1.0, c[1] * (TS / 2 - 0.1), 0.45, 3.2, 4, 'block', st)
                b.cyl(0, TH + 18.6, 0, 0.12, 2.2, 6, 'metal')
                b.cone(0, TH + 20.4, 0, 0.45, 1.2, 6, 'gold')
    # facade between towers
    b.box(0, NH, zf - 0.6, NW, 7, 1.2, 'block', st)
    b.face([(-NW / 2, NH + 7, zf), (NW / 2, NH + 7, zf), (0, NH + 11, zf)], 'block', st)
    b.box(0, 0, zf + 0.6, NW - 1, 9.5, 1.2, 'block', st)                  # portal block
    b.arch_panel(0, 0, zf + 1.22, 5.0, 8.0, 'darkwood')
    if b.detail:
        for i in range(4):                                                # receding archivolts
            b.arch_panel(0, 0, zf + 1.21 - i * 0.002, 5.0 + i * 0.9, 8.0 + i * 0.6, 'block', '#cfc3ac' if i % 2 else '#e0d6c2')
        b.disc(0, NH - 4.5, zf + 0.04, 3.4, 20, 'water')
        b.disc(0, NH - 4.5, zf + 0.03, 4.1, 20, 'block', '#e0d6c2')
        for k in range(10):
            a = k * 2 * math.pi / 10
            with b.at(math.cos(a) * 1.9, NH - 4.5 + math.sin(a) * 1.9, zf + 0.06):
                b.box(0, -0.12, 0, 0.24, 0.24, 0.1, 'block', '#e0d6c2')
        b.box(0, 9.6, zf + 1.0, NW + 2 * TS - 2, 0.7, 1.4, 'block', st)     # gallery cornice
        for i in range(-5, 6):
            b.box(i * 1.1, 10.3, zf + 1.2, 0.4, 1.6, 0.4, 'block', st)
    b.collider(0, -3, NW + 2 * AW + 1, NL + 10)
    b.collider(0, -2, TL, TW)
    for s in (-1, 1):
        b.collider(s * (NW / 2 + TS / 2 - 1), zf, TS, TS)


def eastern_palace(b):
    """Silk Road palace hall on a stone terrace with double eaves (front +Z)."""
    red, tile, gold = '#9c2a1e', '#4c5a5c', '#d8aa48'
    PW, PD, PH = 36, 24, 2.6
    b.box(0, -1, 0, PW, PH + 1, PD, 'block', '#d9cdb2')
    b.box(0, PH - 0.2, 0, PW + 0.6, 0.35, PD + 0.6, 'block', '#e6dcc6')
    # front stair
    for k in range(7):
        b.box(0, -1, PD / 2 + 3.2 - k * 0.5, 10, 0.5 + k * 0.4, 1.0, 'block', '#d9cdb2')
    if b.detail:
        for s in (-1, 1):   # balustrade
            for i in range(0, 14):
                x = s * (6 + i * 1.0)
                if x * s > PW / 2 - 0.5:
                    break
                b.box(x, PH + 0.15, PD / 2 - 0.3, 0.22, 1.0, 0.22, 'block', '#efe6d4')
            b.box(s * (PW / 4 + 3), PH + 1.05, PD / 2 - 0.3, PW / 2 - 6, 0.18, 0.3, 'block', '#efe6d4')
        for x in (-5.4, 5.4):
            b.box(x, -1, PD / 2 + 3.4, 1.0, PH + 2.2, 7.4, 'block', '#efe6d4')
    # hall
    HW, HD, CH = 26, 15, 6.5
    y0 = PH + 0.15
    b.box(0, y0, -0.8, HW - 3, CH, HD - 3, 'plaster', '#b8463a')
    n = 8 if b.detail else 6
    for i in range(n):
        x = -HW / 2 + 0.6 + i * (HW - 1.2) / (n - 1)
        for z in (HD / 2 - 0.6, -HD / 2 + 0.6):
            b.cyl(x, y0, z, 0.42, CH, 10 if b.detail else 6, 'paint', red)
    for z in (0,):
        for x in (-HW / 2 + 0.6, HW / 2 - 0.6):
            b.cyl(x, y0, z, 0.42, CH, 10 if b.detail else 6, 'paint', red)
    if b.detail:
        for i in range(-2, 3):           # lattice doors
            b.rect_panel(i * 3.6, y0, HD / 2 - 2.18, 2.4, 4.4, 'darkwood', '#6a2a20')
            for j in range(5):
                b.box(i * 3.6, y0 + 0.6 + j * 0.85, HD / 2 - 2.1, 2.4, 0.08, 0.06, 'gold', gold)
        b.box(0, y0 + CH - 0.8, HD / 2 - 0.6, HW, 0.8, 0.5, 'paint', '#2f6a5e')   # painted beam
        b.box(0, y0 + CH - 1.4, HD / 2 - 0.6, HW, 0.4, 0.45, 'gold', gold)
    # double eaves
    b.box(0, y0 + CH, 0, HW + 1, 0.6, HD + 1, 'darkwood', '#6a3a28')
    b.hip(HW + 1, HD + 1, y0 + CH + 0.6, 2.6, 2.4, 'tile', tile, lift=1.0)
    b.box(0, y0 + CH + 1.6, -0.4, HW - 5, 3.0, HD - 5, 'plaster', '#b8463a')
    b.hip(HW - 4, HD - 4, y0 + CH + 4.6, 4.6, 2.0, 'tile', tile, lift=1.0)
    if b.detail:
        r = (HW - 4) / 2 + 2.0 - (HD - 4) / 2 - 2.0
        b.box(0, y0 + CH + 9.1, 0, 2 * r + 1.5, 0.6, 0.5, 'tile', '#3a4648')
        for s in (-1, 1):
            with b.at(s * (r + 0.4), y0 + CH + 9.7, 0):
                b.cone(0, 0, 0, 0.5, 1.6, 6, 'gold', gold)
        b.disc(0, y0 + CH + 2.8, (HD - 5) / 2 + 0.03, 1.0, 8, 'gold', gold)
    # side pavilions
    for s in (-1, 1):
        with b.at(s * (PW / 2 - 4), PH, -PD / 2 + 4.5):
            for cx in (-2, 2):
                for cz in (-2, 2):
                    b.cyl(cx, 0, cz, 0.3, 3.6, 8 if b.detail else 5, 'paint', red)
            b.hip(5.2, 5.2, 3.6, 3.2, 1.0, 'tile', tile, lift=0.6)
            if b.detail:
                b.cone(0, 6.7, 0, 0.35, 1.2, 6, 'gold', gold)
    b.collider(0, 0, PW, PD)
    b.collider(0, PD / 2 + 1.8, 11, 3.8)


def pagoda(b):
    """Seven-tier octagonal pagoda with flared eaves."""
    red, tile = '#a8352a', '#4c5a5c'
    b.prism(B.ring(8, 7.6, math.pi / 8), -1, 1.4, 'block', '#d9cdb2')
    y, r = 1.4, 5.0
    tiers = 7
    for t in range(tiers):
        h = 4.2 if t == 0 else 3.1
        seg = 8
        b.prism(B.ring(seg, r, math.pi / 8), y, y + h, 'plaster', '#e7dcc6' if t % 2 == 0 else '#e2d4ba')
        if b.detail:
            for k in range(8):
                a = math.pi / 8 + k * math.pi / 4
                b.cyl(math.cos(a) * r, y, -math.sin(a) * r, 0.22, h, 6, 'paint', red)
            for k in range(4):
                a = k * math.pi / 2
                with b.at(0, 0, 0, ry=a):
                    b.arch_panel(0, y + 0.5, r * math.cos(math.pi / 8) + 0.02, 1.0, 1.9, 'darkwood', '#6a2a20')
        y += h
        er = r + 2.1
        # flared octagonal eave: lifted corner ring
        lo = B.ring(seg, er, math.pi / 8)
        mid = B.ring(seg, r * 0.92, math.pi / 8)
        for k in range(seg):
            a0, a1 = lo[k], lo[(k + 1) % seg]
            m0, m1 = mid[k], mid[(k + 1) % seg]
            mx, mz = (a0[0] + a1[0]) / 2 * 0.97, (a0[1] + a1[1]) / 2 * 0.97
            q1 = [(a0[0], y + 0.55, a0[1]), (mx, y + 0.1, mz), (m1[0] * 0.5 + m0[0] * 0.5, y + 1.6, m1[1] * 0.5 + m0[1] * 0.5), (m0[0], y + 1.6, m0[1])]
            q2 = [(mx, y + 0.1, mz), (a1[0], y + 0.55, a1[1]), (m1[0], y + 1.6, m1[1]), (m1[0] * 0.5 + m0[0] * 0.5, y + 1.6, m1[1] * 0.5 + m0[1] * 0.5)]
            b.slab(q1, 'tile', tile, 0.25)
            b.slab(q2, 'tile', tile, 0.25)
        b.prism(B.ring(seg, r * 0.92, math.pi / 8), y, y + 1.6, 'darkwood', '#5a3424', top=True)
        y += 1.6
        r *= 0.88
    # finial
    b.cone(0, y, 0, r * 1.0, 2.2, 8, 'tile', tile, phase=math.pi / 8)
    if b.detail:
        b.cyl(0, y + 1.6, 0, 0.18, 5.5, 6, 'gold')
        for k in range(5):
            b.cyl(0, y + 2.4 + k * 0.8, 0, 0.55 - k * 0.06, 0.18, 10, 'gold')
        b.cone(0, y + 7.0, 0, 0.4, 1.3, 8, 'gold')
    b.collider(0, 0, 15.2, 15.2)


# ====================================================================== houses
def _windows(b, w, d, floors, fh, y0=0.0, mat='water', frame='darkwood', step=2.6, skip_door=True, shutters=None):
    if not b.detail:
        return
    for k in range(4):
        L = w if k % 2 == 0 else d
        D = d if k % 2 == 0 else w
        with b.at(ry=k * math.pi / 2):
            n = max(1, int(L / step))
            for f in range(floors):
                for i in range(n):
                    x = -L / 2 + (i + 0.5) * L / n
                    if skip_door and f == 0 and k == 0 and abs(x) < 1.3:
                        continue
                    yy = y0 + f * fh + fh * 0.35
                    b.rect_panel(x, yy, D / 2 + 0.02, 0.9, 1.25, mat, frame=frame)
                    if shutters:
                        for s in (-1, 1):
                            b.box(x + s * 0.72, yy, D / 2 + 0.05, 0.45, 1.25, 0.06, 'paint', shutters)


def timber_house(b):
    """Two-storey half-timbered house with a jettied upper floor."""
    w, d = 8.0, 7.0
    b.box(0, -0.6, 0, w, 3.8, d, 'stone', '#bdb4a4')
    b.box(0, 3.2, 0, w + 0.8, 0.35, d + 0.8, 'darkwood')
    b.box(0, 3.55, 0, w + 0.8, 3.0, d + 0.8, 'plaster', '#ece0c8')
    b.gable(w + 0.8, d + 0.8, 6.55, 4.4, 0.7, 'roof', '#a85a3a', end_mat='plaster', end_tint='#ece0c8')
    if b.detail:
        W2, D2 = (w + 0.8) / 2, (d + 0.8) / 2
        for k in range(4):
            L = w + 0.8 if k % 2 == 0 else d + 0.8
            D = D2 if k % 2 == 0 else W2
            with b.at(ry=k * math.pi / 2):
                for i in range(5):
                    x = -L / 2 + i * L / 4
                    b.box(x, 3.55, D + 0.04, 0.25, 3.0, 0.1, 'darkwood')
                b.box(0, 5.0, D + 0.04, L, 0.2, 0.1, 'darkwood')
                for i in range(4):                               # braces
                    x0 = -L / 2 + i * L / 4
                    with b.at(x0 + L / 8, 4.3, D + 0.05, ry=0):
                        b.face([(-L / 8, -0.7, 0), (-L / 8 + 0.3, -0.7, 0), (L / 8, 0.7, 0), (L / 8 - 0.3, 0.7, 0)], 'darkwood')
        # gable end timbers
        for s in (-1, 1):
            with b.at(s * W2, 0, 0, ry=s * math.pi / 2):
                b.box(0, 6.55, 0.04, 0.25, 4.0, 0.1, 'darkwood')
        b.rect_panel(0, 0, d / 2 + 0.02, 1.3, 2.3, 'darkwood', '#5a3a28', frame='stone', sill=False)
        _windows(b, w, d, 1, 3.2, 0.0, frame='stone', step=2.8)
        _windows(b, w + 0.8, d + 0.8, 1, 3.0, 3.55, frame=None, step=2.4, skip_door=False, shutters='#3e6a4a')
        b.box(2.2, 6.0, -1.2, 1.0, 5.6, 1.0, 'stone', '#9d968a')         # chimney
    b.collider(0, 0, w + 0.8, d + 0.8)


def stone_cottage(b):
    w, d = 9.0, 6.0
    b.box(0, -0.6, 0, w, 4.2, d, 'stone', '#b1a894')
    b.gable(w, d, 3.6, 3.6, 0.8, 'roof', '#8c7a52', end_mat='stone', end_tint='#b1a894')
    if b.detail:
        b.box(-w / 2 + 0.8, 2.0, 0, 1.4, 6.2, 1.4, 'stone', '#a49b88')
        b.rect_panel(1.5, 0, d / 2 + 0.02, 1.2, 2.2, 'darkwood', '#4e3424', frame='stone', sill=False)
        b.box(1.5, 2.2, d / 2 + 0.5, 2.0, 0.15, 1.2, 'wood')                   # door hood
        _windows(b, w, d, 1, 3.6, 0.0, frame='wood', step=3.0, skip_door=False, shutters='#7a4a2a')
        for i in range(3):                                               # firewood stack
            b.box(-3.2, i * 0.3, d / 2 + 0.6, 1.6, 0.3, 0.8, 'wood', '#8a6040')
    b.collider(0, 0, w, d)


def townhouse(b):
    """Narrow three-storey townhouse, gable to the street, shop with awning."""
    w, d, fh = 6.4, 10.0, 3.1
    b.box(0, -0.6, 0, w, 0.6 + fh, d, 'block', '#d8c6a6')
    b.box(0, fh, 0, w, fh * 2, d, 'plaster', '#e8d3a8')
    b.box(0, fh, 0, w + 0.3, 0.3, d + 0.3, 'block', '#d8c6a6')
    with b.at(ry=math.pi / 2):
        b.gable(d, w, fh * 3, 4.2, 0.5, 'slate', end_mat='plaster', end_tint='#e8d3a8')
    if b.detail:
        b.rect_panel(-1.4, 0, d / 2 + 0.02, 2.4, 2.4, 'water', frame='darkwood', sill=False)
        b.rect_panel(1.6, 0, d / 2 + 0.02, 1.2, 2.3, 'darkwood', '#3e2a1e', sill=False)
        q = [(-w / 2, 2.9, d / 2), (w / 2, 2.9, d / 2), (w / 2, 2.4, d / 2 + 1.8), (-w / 2, 2.4, d / 2 + 1.8)]
        b.slab([q[3], q[2], q[1], q[0]][::-1], 'cloth', '#3c6a8a', 0.05)
        for f in (1, 2):
            for x in (-1.6, 1.6):
                b.rect_panel(x, f * fh + 0.8, d / 2 + 0.02, 1.0, 1.5, 'water', frame='block')
            b.box(0, f * fh + 0.5, d / 2 + 0.5, w - 1, 0.12, 0.9, 'darkwood')
        b.disc(0, 3 * fh + 1.4, d / 2 + 0.02, 0.6, 10, 'water')
        _windows(b, 0.0001, d, 3, fh, 0.0, frame='block', step=3.0, skip_door=False)
        b.box(1.6, fh * 3, -2.5, 0.9, 5.0, 0.9, 'block', '#bfae90')
    b.collider(0, 0, w, d)


def merchant_hall(b):
    """Two-storey merchant hall with an arcaded ground floor (front +Z)."""
    w, d, fh = 16.0, 10.0, 4.0
    xs, bot, top = B.arch_profile(-w / 2, w / 2, fh, [(-5.4, 1.5, 1.6), (-1.8, 1.5, 1.6), (1.8, 1.5, 1.6), (5.4, 1.5, 1.6)], n=10 if b.detail else 5)
    b.strip(xs, bot, top, d / 2 - 2.6, d / 2, 'block', '#dcc9a4')
    b.box(0, -0.6, -1.3, w, fh + 0.6, d - 2.6, 'block', '#d4c19c')
    b.box(0, fh, 0, w + 0.4, 0.4, d + 0.4, 'block', '#cbb792')
    b.box(0, fh + 0.4, 0, w, fh - 0.4, d, 'plaster', '#e6d2ae')
    b.hip(w, d, fh * 2, 4.2, 0.9, 'roof', '#ad5c38')
    if b.detail:
        for i in range(-3, 4):
            b.rect_panel(i * 2.2, fh + 1.3, d / 2 + 0.02, 1.1, 1.7, 'water', frame='block')
        for x in (-5.4, -1.8, 1.8, 5.4):
            b.rect_panel(x, 0, d / 2 - 2.58, 1.6, 2.6, 'darkwood', '#4a3020', sill=False)
        _windows(b, w, d, 1, fh, fh + 0.4, frame='block', step=2.4, skip_door=False)
        b.box(0, fh * 2 - 0.8, d / 2 + 0.1, 4.2, 0.9, 0.2, 'gold')                       # sign board
        for s in (-1, 1):
            b.box(s * (w / 2 - 2), fh * 2, 0, 1.0, 5.2, 1.0, 'block', '#bfae90')
    b.collider(0, -1.3, w, d - 2.6)


def guild_hall(b):
    """Guild hall with a clock tower (front +Z)."""
    w, d, fh = 18.0, 11.0, 4.4
    b.box(0, -0.6, 0, w, fh + 0.6, d, 'stone', '#c3b8a2')
    b.box(0, fh, 0, w + 0.4, 0.4, d + 0.4, 'block')
    b.box(0, fh + 0.4, 0, w, fh, d, 'plaster', '#efe2c8')
    b.gable(w, d, fh * 2 + 0.4, 4.8, 0.8, 'slate', end_mat='plaster', end_tint='#efe2c8')
    # clock tower
    T = 5.0
    b.box(0, -0.6, d / 2 - T / 2 + 1.0, T, 21.6, T, 'stone', '#c3b8a2')
    b.box(0, 21, d / 2 - T / 2 + 1.0, T + 0.8, 0.6, T + 0.8, 'block')
    with b.at(0, 0, d / 2 - T / 2 + 1.0):
        for cx in (-1, 1):
            for cz in (-1, 1):
                b.box(cx * (T / 2 - 0.3), 21.6, cz * (T / 2 - 0.3), 0.6, 3.2, 0.6, 'stone', '#c3b8a2')
        b.box(0, 24.8, 0, T + 0.8, 0.6, T + 0.8, 'block')
        b.hip(T + 0.8, T + 0.8, 25.4, 5.4, 0.3, 'slate')
        if b.detail:
            for k in range(4):
                with b.at(ry=k * math.pi / 2):
                    b.disc(0, 17.5, T / 2 + 0.03, 1.5, 16, 'plaster', '#f6f0e2')
                    b.disc(0, 17.5, T / 2 + 0.05, 0.25, 8, 'gold')
                    b.box(0.3, 17.4, T / 2 + 0.07, 0.9, 0.12, 0.04, 'metal')
                    b.box(0, 17.5, T / 2 + 0.07, 0.1, 1.1, 0.04, 'metal')
                    b.arch_panel(0, 11, T / 2 + 0.02, 0.9, 2.4, 'water', frame='block')
            b.box(0, 22.6, 0, 1.6, 1.6, 1.6, 'gold', '#b8862a')                     # bell
            b.cone(0, 30.7, 0, 0.3, 1.4, 6, 'gold')
    if b.detail:
        b.arch_panel(0, 0, d / 2 + 1.02, 2.2, 3.4, 'darkwood', frame='block')
        _windows(b, w, d, 2, fh, 0.0, frame='block', step=2.6)
        for s in (-1, 1):
            b.banner(s * 5.5, fh + 1.4, d / 2 + 0.02, 1.4, 2.8, '#2a3f7a')
    b.collider(0, 0, w, d)
    b.collider(0, d / 2 - T / 2 + 1.0, T, T)


def adobe_house(b):
    """Desert house: flat roof with parapet, roof room, protruding beams, awning."""
    w, d = 10.0, 8.0
    ad = '#d6b384'
    b.box(0, -0.6, 0, w, 4.8, d, 'adobe', ad)
    b.box(0, 4.2, 0, w + 0.2, 0.25, d + 0.2, 'adobe', '#c9a474')
    for k in range(4):
        L = w if k % 2 == 0 else d
        D = d if k % 2 == 0 else w
        with b.at(ry=k * math.pi / 2):
            b.box(0, 4.45, D / 2 - 0.2, L, 0.8, 0.4, 'adobe', ad)
    b.box(-2.2, 4.2, -1.6, 4.4, 2.8, 4.0, 'adobe', '#dcbb8c')
    b.box(-2.2, 7.0, -1.6, 4.7, 0.2, 4.3, 'wood', '#7a5434')
    if b.detail:
        for i in range(-4, 5):
            b.box(i * 1.1, 3.7, d / 2 + 0.3, 0.22, 0.22, 0.6, 'wood', '#6a4a30')         # vigas
        b.arch_panel(1.5, 0, d / 2 + 0.02, 1.4, 2.6, 'darkwood', '#4e3424')
        q = [(-w / 2 + 0.4, 2.8, d / 2), (-0.2, 2.8, d / 2), (-0.2, 2.3, d / 2 + 2.0), (-w / 2 + 0.4, 2.3, d / 2 + 2.0)]
        b.slab(q[::-1][::-1], 'cloth', '#b0563a', 0.04)
        for x in (-w / 2 + 0.6, -0.4):
            b.box(x, -0.2, d / 2 + 1.9, 0.12, 2.6, 0.12, 'wood')
        _windows(b, w, d, 1, 4.2, 0.2, mat='water', frame='wood', step=3.2, skip_door=False)
        for i in range(6):                                                        # outer stair
            b.box(w / 2 + 0.6, -0.6 + i * 0.8, -d / 2 + 1.0 + i * 1.0, 1.2, 0.8, 1.0, 'adobe', ad)
        for x, z, s in ((2.5, 2.2, 0.7), (3.4, 1.4, 0.5)):
            b.cyl(x, 4.45, z, s * 0.5, s * 1.1, 8, 'adobe', '#b8784a')                   # rooftop jars
    b.collider(0, 0, w + 0.4, d + 0.4)


def eastern_house(b):
    """Courtyard house of the Silk Road: red-column porch and curved tile roof."""
    w, d = 12.0, 8.5
    b.box(0, -0.6, 0, w + 1.0, 1.2, d + 1.0, 'block', '#cdbfa4')
    b.box(0, 0.6, -0.6, w - 1.4, 3.6, d - 2.6, 'plaster', '#e9dfcc')
    for i in range(6):
        x = -w / 2 + 0.5 + i * (w - 1.0) / 5
        b.cyl(x, 0.6, d / 2 - 0.4, 0.22, 3.6, 8 if b.detail else 5, 'paint', '#9c2a1e')
    b.box(0, 4.2, 0, w + 0.2, 0.4, d + 0.2, 'darkwood', '#5a3424')
    b.hip(w, d, 4.6, 2.8, 1.4, 'tile', '#4c5a5c', lift=0.7)
    if b.detail:
        b.box(0, 3.6, d / 2 - 0.4, w, 0.45, 0.3, 'paint', '#2f6a5e')
        for i in (-3, 0, 3):
            b.rect_panel(i, 0.6, d / 2 - 1.88, 1.8, 2.7, 'darkwood', '#6a2a20', sill=False)
            for j in range(4):
                b.box(i, 0.9 + j * 0.6, d / 2 - 1.82, 1.8, 0.06, 0.05, 'gold')
        r = w / 2 + 1.4 - (d / 2 + 1.4)
        b.box(0, 7.3, 0, 2 * r + 1.0, 0.4, 0.4, 'tile', '#3a4648')
        for s in (-1, 1):
            b.cone(s * (r + 0.3), 7.6, 0, 0.3, 0.9, 6, 'gold')
    b.collider(0, 0, w + 1.0, d + 1.0)


def watchtower_house(b):
    """Tall tower-house: stone base, timber gallery, steep pyramid roof."""
    s = 6.0
    b.box(0, -0.6, 0, s, 9.6, s, 'stone', '#b9b09c')
    b.box(0, 9.0, 0, s + 1.6, 0.3, s + 1.6, 'darkwood')
    b.box(0, 9.3, 0, s + 1.2, 2.8, s + 1.2, 'plaster', '#e6dac0')
    b.hip(s + 1.2, s + 1.2, 12.1, 5.6, 0.7, 'roof', '#9e5534')
    if b.detail:
        for k in range(4):
            with b.at(ry=k * math.pi / 2):
                for x in (-(s + 1.2) / 2, 0, (s + 1.2) / 2):
                    b.box(x, 9.3, (s + 1.2) / 2 + 0.04, 0.25, 2.8, 0.1, 'darkwood')
                b.rect_panel(-1.4, 10.0, (s + 1.2) / 2 + 0.05, 0.9, 1.2, 'water')
                b.rect_panel(1.4, 10.0, (s + 1.2) / 2 + 0.05, 0.9, 1.2, 'water')
                b.arch_panel(0, 5.2, s / 2 + 0.02, 0.5, 1.4, 'water')
                for i in range(4):          # gallery brackets
                    b.box(-2.4 + i * 1.6, 8.3, s / 2 + 0.3, 0.2, 0.7, 0.6, 'darkwood')
        b.rect_panel(0, 0, s / 2 + 0.02, 1.2, 2.2, 'darkwood', '#4e3424', frame='stone', sill=False)
        b.cone(0, 17.6, 0, 0.25, 1.2, 6, 'gold')
    b.collider(0, 0, s + 0.6, s + 0.6)


# ====================================================================== street & plaza props
def grand_fountain(b):
    """Three-tier octagonal fountain with water in every basin."""
    st = '#e2dccf'
    n = 16 if b.detail else 8
    b.prism(B.ring(8, 7.2, math.pi / 8), -0.4, 0.2, 'paving', '#cfc4b0')
    outer = B.ring(8, 6.4, math.pi / 8)
    inner = B.ring(8, 5.8, math.pi / 8)
    # basin wall as eight blocks with a lip
    for k in range(8):
        a0, a1, i0, i1 = outer[k], outer[(k + 1) % 8], inner[k], inner[(k + 1) % 8]
        y0, y1 = 0.2, 1.0
        b.face([(a0[0], y0, a0[1]), (a1[0], y0, a1[1]), (a1[0], y1, a1[1]), (a0[0], y1, a0[1])], 'block', st)
        b.face([(i1[0], y0, i1[1]), (i0[0], y0, i0[1]), (i0[0], y1, i0[1]), (i1[0], y1, i1[1])], 'block', st)
        b.face([(a0[0], y1, a0[1]), (a1[0], y1, a1[1]), (i1[0], y1, i1[1]), (i0[0], y1, i0[1])], 'block', '#efe9dc')
    b.prism(inner, 0.2, 0.75, 'water', top=True)
    b.cyl(0, 0.2, 0, 1.2, 1.9, n, 'block', st)
    b.cone(0, 2.1, 0, 3.4, 0.7, n, 'block', st, r2=1.0)
    b.cyl(0, 2.1, 0, 3.4, 0.35, n, 'block', '#efe9dc', top=False)
    b.cyl(0, 2.45, 0, 3.0, 0.2, n, 'water')
    b.cyl(0, 2.45, 0, 0.6, 1.6, n, 'block', st)
    b.cone(0, 4.0, 0, 1.8, 0.5, n, 'block', st, r2=0.5)
    b.cyl(0, 4.0, 0, 1.8, 0.25, n, 'block', '#efe9dc', top=False)
    b.cyl(0, 4.25, 0, 1.55, 0.12, n, 'water')
    b.cyl(0, 4.3, 0, 0.3, 1.3, n // 2, 'block', st)
    b.cone(0, 5.6, 0, 0.55, 1.0, n // 2, 'gold')
    if b.detail:
        for k in range(8):                                 # spouts
            a = k * math.pi / 4
            with b.at(math.cos(a) * 1.25, 1.5, -math.sin(a) * 1.25, ry=a + math.pi / 2):
                b.box(0, 0, 0.15, 0.3, 0.3, 0.5, 'gold')
    b.collider(0, 0, 13.0, 13.0)


def obelisk(b):
    b.box(0, -0.5, 0, 3.2, 1.2, 3.2, 'block', '#d8ccb6')
    b.box(0, 0.7, 0, 2.4, 1.0, 2.4, 'block', '#e2d8c4')
    b.cone(0, 1.7, 0, 1.0, 10.5, 4, 'block', '#e8dfcc', r2=0.62, phase=math.pi / 4)
    b.cone(0, 12.2, 0, 0.62, 1.2, 4, 'gold', phase=math.pi / 4)
    b.collider(0, 0, 3.2, 3.2)


def triumphal_arch(b):
    """Triumphal arch over an avenue (passage along Z)."""
    st = '#e3dac8'
    W, D, H = 16, 4.4, 13
    xs, bot, top = B.arch_profile(-W / 2, W / 2, H, [(-5.2, 1.2, 3.2), (0, 2.9, 6.0), (5.2, 1.2, 3.2)], n=12 if b.detail else 6)
    b.strip(xs, bot, top, -D / 2, D / 2, 'block', st)
    b.box(0, H, 0, W + 0.8, 0.8, D + 0.8, 'block', '#d6ccb8')
    b.box(0, H + 0.8, 0, W - 2, 2.4, D, 'block', st)
    b.box(0, H + 3.2, 0, W - 1.4, 0.5, D + 0.4, 'block', '#d6ccb8')
    if b.detail:
        for s in (-1, 1):
            for c in (-7.3, -3.2, 3.2, 7.3):
                b.cyl(c, 0, s * (D / 2 + 0.45), 0.42, H, 10, 'block', '#f0e9da')
            with b.at(ry=0 if s > 0 else math.pi):
                b.box(0, H + 1.1, D / 2 + 0.02, 7.0, 1.6, 0.1, 'gold', '#b8902e')
                b.disc(0, 7.8, D / 2 + 0.03, 1.0, 12, 'gold')
        for s in (-1, 1):
            b.box(s * 5.0, H + 3.7, 0, 1.6, 1.6, 1.6, 'gold', '#b8902e')
    b.collider(-6.6, 0, 3.0, D + 1.4)
    b.collider(6.6, 0, 3.0, D + 1.4)
    b.collider(-3.3, 0, 1.1, D + 1.4)
    b.collider(3.3, 0, 1.1, D + 1.4)


def street_lamp(b):
    b.cyl(0, 0, 0, 0.28, 0.5, 8, 'metal')
    b.cyl(0, 0.5, 0, 0.1, 3.6, 6, 'metal')
    b.box(0, 4.0, 0, 0.9, 0.08, 0.08, 'metal')
    b.prism(B.ring(6, 0.32, 0), 3.55, 4.1, 'water', '#f2d08a')
    b.cone(0, 4.1, 0, 0.45, 0.45, 6, 'metal')
    b.collider(0, 0, 0.6, 0.6)


def market_hall(b):
    """Open timber market hall on stone piers with a big hip roof."""
    w, d = 18.0, 10.0
    b.box(0, -0.4, 0, w + 1, 0.6, d + 1, 'paving', '#c9bba2')
    for i in range(6):
        for s in (-1, 1):
            x = -w / 2 + i * w / 5
            b.box(x, 0.2, s * d / 2, 0.8, 1.2, 0.8, 'stone', '#b9b09c')
            b.box(x, 1.4, s * d / 2, 0.45, 3.0, 0.45, 'wood', '#7a5434')
    b.box(0, 4.4, 0, w + 0.4, 0.5, d + 0.4, 'darkwood')
    b.hip(w, d, 4.9, 4.5, 1.0, 'roof', '#a85a3a')
    if b.detail:
        for i in range(5):
            for s in (-1, 1):
                x = -w / 2 + (i + 0.5) * w / 5
                with b.at(x, 3.7, s * d / 2):
                    b.face([(-1.6, 0.7, 0), (1.6, 0.7, 0), (0.25, 0, 0), (-0.25, 0, 0)], 'wood')
        for i in range(4):
            b.box(-6 + i * 4, 0.2, 0, 2.6, 0.9, 1.2, 'wood', '#8a6040')     # trestle tables
    for i in range(6):
        for s in (-1, 1):
            b.collider(-w / 2 + i * w / 5, s * d / 2, 0.9, 0.9)


BUILD = {
    'castles': {'grand_keep': grand_keep, 'curtain_wall': curtain_wall, 'wall_tower_round': wall_tower_round,
                'gatehouse': gatehouse, 'stone_bridge': stone_bridge, 'garden_bridge': garden_bridge},
    'buildings': {'cathedral': cathedral, 'eastern_palace': eastern_palace, 'pagoda': pagoda,
                  'timber_house': timber_house, 'stone_cottage': stone_cottage, 'townhouse': townhouse,
                  'merchant_hall': merchant_hall, 'guild_hall': guild_hall, 'adobe_house': adobe_house,
                  'eastern_house': eastern_house, 'watchtower_house': watchtower_house, 'market_hall': market_hall},
    'props': {'grand_fountain': grand_fountain, 'obelisk': obelisk, 'triumphal_arch': triumphal_arch,
              'street_lamp': street_lamp},
}


def to_object(b, name):
    bm = b.bm
    me = bpy.data.meshes.new(name)
    bm.faces.index_update()
    cols = [(f.index, c) for f, c in b.cols if f.is_valid]
    bm.to_mesh(me)
    for m in MATS:
        mat = bpy.data.materials.get(m) or bpy.data.materials.new(m)
        if not mat.use_nodes:
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Roughness'].default_value = 0.3 if m == 'water' else 0.4 if m in ('metal', 'gold') else 0.85
            if m in ('metal', 'gold'):
                bsdf.inputs['Metallic'].default_value = 1.0
            vc = mat.node_tree.nodes.new('ShaderNodeVertexColor')
            vc.layer_name = 'Color'
            mat.node_tree.links.new(vc.outputs['Color'], bsdf.inputs['Base Color'])
        me.materials.append(mat)
    fc = {i: c for i, c in cols}
    attr = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
    data = np.ones((len(me.loops), 4), np.float32)
    for p in me.polygons:
        c = fc.get(p.index, (1, 1, 1))
        data[p.loop_start:p.loop_start + p.loop_total, :3] = c
    attr.data.foreach_set('color', data.ravel())
    me.color_attributes.active_color = attr
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.material_slot_remove_unused()
    bm.free()
    return obj


def build(cat, name, fn):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    hi = B(True)
    fn(hi)
    lo = B(False)
    fn(lo)
    colliders = hi.colliders
    o0 = to_object(hi, name + '_lod0')
    o1 = to_object(lo, name + '_lod1')
    for o in (o0, o1):
        o.data.calc_loop_triangles()
    tris = [len(o0.data.loop_triangles), len(o1.data.loop_triangles)]
    co = np.array([v.co[:] for v in o0.data.vertices])
    lo_, hi_ = co.min(0), co.max(0)
    size = [round(float(hi_[0] - lo_[0]), 2), round(float(hi_[2]), 2), round(float(hi_[1] - lo_[1]), 2)]
    mats = sorted({s.material.name for s in o0.material_slots if s.material})
    rel = '%s/%s.glb' % (cat, name)
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_vertex_color='ACTIVE',
                              export_active_vertex_color_when_no_material=True, export_texcoords=False,
                              export_yup=True, export_cameras=False, export_lights=False,
                              export_animations=False, export_extras=False, export_apply=True)
    return {
        'id': name, 'file': rel, 'category': cat, 'style': 'arch', 'size': size, 'tris': tris,
        'materials': mats, 'bytes': os.path.getsize(path), 'colliders': colliders,
        'source': 'tools/blender/architecture.py', 'author': 'Jade Caravan Online (procedural, Blender)',
        'license': 'project-original',
        'runtime': name not in RUNTIME_OFF,
    }


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    man_path = os.path.join(OUT, 'manifest.json')
    man = json.load(open(man_path)) if os.path.exists(man_path) else {'models': {}}
    for cat, fns in BUILD.items():
        for name, fn in fns.items():
            if argv and name not in argv:
                continue
            info = build(cat, name, fn)
            man['models'][name] = info
            print('ARCH %-18s %-9s size=%s tris=%s mats=%s %dKB' % (name, cat, info['size'], info['tris'], ','.join(info['materials']), info['bytes'] // 1024))
    man['models'] = dict(sorted(man['models'].items()))
    with open(man_path, 'w') as f:
        json.dump(man, f, indent=1)


main()
