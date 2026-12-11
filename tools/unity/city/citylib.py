"""Modelling library for the Unity client's Constantinople (Blender, headless).

Every building is made the hard-surface way: closed solids (boxes, prisms,
lathes, roofs) are unioned with the exact boolean solver, openings (windows,
doors, arcades) are cut out of the result, and inserts (glass, door leaves,
grilles) are unioned back in.  The outcome is one watertight mesh without
hidden or overlapping faces.  It is then smoothed by angle with weighted
normals, given a second UV set, and its ambient occlusion is baked (Cycles)
into a small texture.

UV set 0 is in metres (1 unit = 1 m): walls run u along the wall and v up,
roofs run u along the eave and v up the slope, turned shapes are wrapped
round.  The solids get these coordinates when they are made; the boolean
modifier carries them through.

Front of a model is -Y (Blender), which becomes +Z in the game.

Blender 4.2 LTS or newer.  The asset checks are the blender-asset-qa skill's
scripts (qa_check.py, review_shots.py), found through BLENDER_SKILLS.
"""
import bpy, bmesh, math, os, sys, json, time
from contextlib import contextmanager
from mathutils import Vector, Matrix

TAU = 2 * math.pi
SKILLS = os.environ.get('BLENDER_SKILLS', os.path.expanduser('~/.claude/skills'))

# name: (texture set or '', tint, metres per repeat, roughness, metallic, emission)
# The tint multiplies the texture (or is the colour itself when there is no
# set).  Unity reads this table from materials.json.
MATS = {
    # stone
    'limestone':   ('sandstone', (1.10, 1.06, 0.98), 3.0, 0.85, 0, 0),
    'limestone_d': ('sandstone', (0.86, 0.82, 0.74), 3.0, 0.88, 0, 0),
    'ashlar':      ('castle', (1.04, 1.0, 0.93), 3.2, 0.85, 0, 0),
    'rubble':      ('wallstone', (1.0, 0.97, 0.9), 3.0, 0.9, 0, 0),
    'granite':     ('granite', (1.0, 1.0, 1.0), 2.0, 0.7, 0, 0),
    'marble':      ('marble', (1.0, 1.0, 1.0), 2.5, 0.35, 0, 0),
    'porphyry':    ('marble', (0.50, 0.17, 0.24), 2.5, 0.3, 0, 0),
    'verde':       ('marble', (0.30, 0.50, 0.38), 2.5, 0.3, 0, 0),
    'paving':      ('paving', (1.0, 1.0, 1.0), 3.0, 0.8, 0, 0),
    'brick':       ('brick', (1.0, 1.0, 1.0), 2.0, 0.85, 0, 0),
    'brick_d':     ('brick', (0.72, 0.6, 0.56), 2.0, 0.88, 0, 0),
    'brick_p':     ('brick', (1.18, 1.05, 0.95), 2.0, 0.85, 0, 0),
    # plaster
    'plaster_white': ('plaster', (1.0, 0.98, 0.94), 3.0, 0.9, 0, 0),
    'plaster_cream': ('plaster', (1.0, 0.9, 0.72), 3.0, 0.9, 0, 0),
    'plaster_ochre': ('plaster', (1.0, 0.76, 0.46), 3.0, 0.9, 0, 0),
    'plaster_rose':  ('plaster', (1.0, 0.70, 0.64), 3.0, 0.9, 0, 0),
    'plaster_terra': ('plaster', (0.92, 0.52, 0.38), 3.0, 0.9, 0, 0),
    'plaster_blue':  ('plaster', (0.70, 0.83, 1.0), 3.0, 0.9, 0, 0),
    'plaster_sage':  ('plaster', (0.74, 0.86, 0.70), 3.0, 0.9, 0, 0),
    'plaster_grey':  ('plaster', (0.78, 0.77, 0.74), 3.0, 0.9, 0, 0),
    # roofs
    'roofclay':    ('rooftiles', (1.30, 0.80, 0.60), 2.2, 0.8, 0, 0),
    'roofclay_o':  ('rooftiles', (1.0, 0.66, 0.52), 2.2, 0.85, 0, 0),
    'roofclay_p':  ('rooftiles', (1.45, 1.0, 0.74), 2.2, 0.8, 0, 0),
    'roofslate':   ('roofgrey', (0.74, 0.76, 0.80), 2.2, 0.7, 0, 0),
    # wood
    'wood_dark':    ('darkwood', (1.0, 1.0, 1.0), 2.0, 0.75, 0, 0),
    'wood_raw':     ('planks', (1.0, 0.92, 0.8), 2.0, 0.8, 0, 0),
    'wood_ochre':   ('planks', (1.5, 1.05, 0.5), 2.0, 0.75, 0, 0),
    'wood_oxblood': ('planks', (1.05, 0.42, 0.32), 2.0, 0.75, 0, 0),
    'wood_cream':   ('planks', (1.75, 1.6, 1.3), 2.0, 0.75, 0, 0),
    'wood_slate':   ('planks', (0.8, 0.95, 1.05), 2.0, 0.75, 0, 0),
    'wood_green':   ('planks', (0.62, 0.95, 0.66), 2.0, 0.75, 0, 0),
    'wood_blue':    ('planks', (0.6, 0.86, 1.3), 2.0, 0.75, 0, 0),
    # plain colours
    'white':     ('plaster', (1.09, 1.11, 1.09), 3.0, 0.7, 0, 0),
    'lead':      ('granite', (1.43, 1.50, 1.62), 2.6, 1.25, 0.3, 0),
    'leadrib':   ('granite', (1.58, 1.65, 1.76), 2.6, 1.2, 0.3, 0),
    'gild':      ('', (1.0, 0.78, 0.34), 1, 0.28, 1, 0),
    'bronze':    ('', (0.62, 0.42, 0.22), 1, 0.4, 1, 0),
    'verdigris': ('plaster', (0.42, 0.79, 0.75), 2.0, 0.8, 0.25, 0),
    'iron':      ('', (0.10, 0.10, 0.11), 1, 0.55, 0.8, 0),
    'glass':     ('', (0.05, 0.08, 0.11), 1, 0.08, 0, 0),
    'glass_lit': ('', (0.95, 0.66, 0.30), 1, 0.2, 0, 1.6),
    'dark':      ('', (0.035, 0.03, 0.028), 1, 0.95, 0, 0),
    'water':     ('', (0.06, 0.20, 0.22), 1, 0.05, 0, 0),
    'tile_blue': ('', (0.08, 0.22, 0.62), 1, 0.15, 0, 0),
    'tile_turq': ('', (0.07, 0.50, 0.52), 1, 0.15, 0, 0),
    'tile_white':('', (0.86, 0.88, 0.86), 1, 0.15, 0, 0),
    'cloth_red':  ('', (0.62, 0.12, 0.10), 1, 0.9, 0, 0),
    'cloth_blue': ('', (0.14, 0.26, 0.52), 1, 0.9, 0, 0),
    'cloth_sand': ('', (0.80, 0.70, 0.48), 1, 0.9, 0, 0),
    'cloth_green':('', (0.20, 0.42, 0.24), 1, 0.9, 0, 0),
    'terracotta': ('rammed', (1.07, 0.60, 0.43), 1.2, 0.85, 0, 0),
    'foliage':    ('grass', (0.47, 0.79, 0.66), 1.5, 1.0, 0, 0),
    'foliage_d':  ('grass', (0.34, 0.65, 0.66), 1.5, 1.0, 0, 0),
    'bark':       ('planks', (1.0, 0.9, 0.8), 1.0, 1.0, 0, 0),
    'straw':      ('sand', (1.40, 1.33, 0.88), 1.5, 1.0, 0, 0),
    'earth':      ('mud', (1.0, 1.0, 1.0), 1.5, 1.0, 0, 0),
}
# Surfaces Unity draws a pattern on (in metres, from the same coordinates):
# 1 glazed wall tiles with a motif, 2 striped awning cloth.
PATTERNS = {'tile_blue': 1, 'tile_turq': 1, 'tile_white': 1,
            'cloth_red': 2, 'cloth_blue': 2, 'cloth_sand': 2, 'cloth_green': 2}

NAMES = list(MATS)
IDX = {n: i for i, n in enumerate(NAMES)}
# approximate colours of the texture sets, for Blender previews alone
SET_COL = {'sandstone': (0.62, 0.55, 0.42), 'castle': (0.5, 0.47, 0.42), 'wallstone': (0.45, 0.42, 0.37),
           'granite': (0.4, 0.4, 0.4), 'marble': (0.8, 0.8, 0.78), 'paving': (0.42, 0.4, 0.37),
           'brick': (0.5, 0.25, 0.17), 'plaster': (0.75, 0.72, 0.66), 'rooftiles': (0.42, 0.3, 0.24),
           'roofgrey': (0.4, 0.4, 0.42), 'darkwood': (0.16, 0.1, 0.07), 'planks': (0.36, 0.26, 0.17),
           'grass': (0.3, 0.33, 0.14), 'rammed': (0.58, 0.5, 0.44), 'sand': (0.5, 0.45, 0.35), 'mud': (0.3, 0.22, 0.15)}


def preview_colour(name):
    s, tint = MATS[name][:2]
    base = SET_COL.get(s, (1, 1, 1))
    return tuple(min(1.0, base[i] * tint[i]) for i in range(3))


def materials():
    """The Blender materials, one per name (made once)."""
    out = []
    for n in NAMES:
        m = bpy.data.materials.get(n)
        if m is None:
            m = bpy.data.materials.new(n)
            m.use_nodes = True
            c = preview_colour(n)
            m.diffuse_color = (*c, 1)
            for node in m.node_tree.nodes:
                if node.type == 'BSDF_PRINCIPLED':
                    node.inputs['Base Color'].default_value = (*c, 1)
                    node.inputs['Roughness'].default_value = MATS[n][3]
                    node.inputs['Metallic'].default_value = MATS[n][4]
        out.append(m)
    return out


def arch(w, hs, kind='round', n=10, x0=0.0, z0=0.0):
    """Outline (x, z) of an opening w wide whose arch springs at hs: 'round',
    'pointed', 'segment' (a low arc), 'flat'.  Anticlockwise from bottom left."""
    a, b = x0 - w / 2, x0 + w / 2
    pts = [(a, z0), (b, z0)]
    if kind == 'flat':
        return pts + [(b, z0 + hs), (a, z0 + hs)]
    if kind == 'round':
        r = w / 2
        for i in range(n + 1):
            t = math.pi * i / n
            pts.append((x0 + r * math.cos(t), z0 + hs + r * math.sin(t)))
    elif kind == 'segment':
        rise = w * 0.22
        r = (w * w / 4 + rise * rise) / (2 * rise)
        half = math.asin(w / 2 / r)
        for i in range(n + 1):
            t = -half + 2 * half * i / n
            pts.append((x0 - r * math.sin(t) * -1, z0 + hs + r * math.cos(t) - (r - rise)))
        pts[2:] = sorted(pts[2:], key=lambda p: -p[0])
    elif kind == 'pointed':
        # two centres, each a quarter of the width inside the far jamb
        r = w * 0.75
        top = math.sqrt(r * r - (w / 4) ** 2)
        m = max(2, n // 2)
        right = []
        for i in range(m + 1):
            t = math.acos((w / 4) / r) * i / m
            right.append((x0 - w / 4 + r * math.cos(t), z0 + hs + r * math.sin(t)))
        pts += right
        pts += [(2 * x0 - x, z) for x, z in reversed(right[:-1])]
    return pts


def arch_h(w, hs, kind='round'):
    """Height of that opening at its crown."""
    if kind == 'flat':
        return hs
    if kind == 'round':
        return hs + w / 2
    if kind == 'segment':
        return hs + w * 0.22
    r = w * 0.75
    return hs + math.sqrt(r * r - (w / 4) ** 2)


TRI = os.environ.get('CITY_TRI', '0') != '0'     # triangulate between operations (kit.py's second try)
SEED = 0                                           # shifts the sub-millimetre growth of each solid


class Model:
    def __init__(self, name):
        self.name = name
        self.parts = {'add': [], 'cut': [], 'ins': []}
        self.colliders = []
        self.stack = [Matrix.Identity(4)]
        self.mats = materials()
        self.lights = []
        self.count = 0
        self.t0 = time.time()

    # ------------------------------------------------------------ frames
    @contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, yaw=0.0):
        """A local frame: everything made inside is moved and turned."""
        self.stack.append(self.stack[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z'))
        try:
            yield self
        finally:
            self.stack.pop()

    def side(self, W, D, s):
        """Frame on face s of a W x D block centred on the origin: 0 front
        (-y), 1 right (+x), 2 back (+y), 3 left (-x).  In it x runs along the
        wall, -y points out of it."""
        return self.at(*[(0, -D / 2, 0, 0.0), (W / 2, 0, 0, math.pi / 2), (0, D / 2, 0, math.pi),
                         (-W / 2, 0, 0, -math.pi / 2)][s])

    @staticmethod
    def side_len(W, D, s):
        return W if s % 2 == 0 else D

    # ------------------------------------------------------------ solids
    def _emit(self, bm, k):
        # General position: the exact solver leaves stray faces where two
        # solids only touch or share a plane, so every solid is grown by its
        # own fraction of a millimetre (0 to 4 mm) and nothing coincides.
        self.count += 1
        e = 0.0004 * ((self.count * 7 + SEED * 3) % 11)
        lo = Vector((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), min(v.co.z for v in bm.verts)))
        hi = Vector((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), max(v.co.z for v in bm.verts)))
        c = (lo + hi) / 2
        f = [((hi[i] - lo[i]) + 2 * e) / (hi[i] - lo[i]) if hi[i] - lo[i] > 1e-6 else 1.0 for i in range(3)]
        for v in bm.verts:
            v.co = Vector((c.x + (v.co.x - c.x) * f[0], c.y + (v.co.y - c.y) * f[1], c.z + (v.co.z - c.z) * f[2]))
        mw = self.stack[-1]
        bmesh.ops.transform(bm, matrix=mw, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        bm.normal_update()
        uv = bm.loops.layers.uv.verify()
        cyl = bm.faces.layers.int.get('cyl')
        for f in bm.faces:
            if cyl is not None and f[cyl]:
                continue
            n = f.normal
            if abs(n.z) > 0.97:
                t, b = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                t = Vector((0, 0, 1)).cross(n).normalized()
                b = n.cross(t)
            for l in f.loops:
                l[uv].uv = (l.vert.co.dot(t), l.vert.co.dot(b))
        if cyl is not None:
            bm.faces.layers.int.remove(cyl)
        me = bpy.data.meshes.new('p')
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new('p', me)
        self.parts[k].append(ob)
        return ob

    @staticmethod
    def _paint(bm, m, mt=None, mb=None):
        for f in bm.faces:
            f.material_index = IDX[m]
        bm.normal_update()
        if mt or mb:
            c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
            for f in bm.faces:
                n = f.normal if (f.calc_center_median() - c).dot(f.normal) >= 0 else -f.normal
                if mt and n.z > 0.5:
                    f.material_index = IDX[mt]
                if mb and n.z < -0.5:
                    f.material_index = IDX[mb]

    def box(self, x, y, z, sx, sy, sz, m, k='add', yaw=0.0, mt=None, mb=None):
        """A box sx by sy standing on z, centred on (x, y)."""
        bm = bmesh.new()
        hx, hy = sx / 2, sy / 2
        v = [bm.verts.new((px, py, pz)) for pz in (0, sz) for px, py in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
        for q in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            bm.faces.new([v[i] for i in q])
        self._paint(bm, m, mt, mb)
        with self.at(x, y, z, yaw):
            return self._emit(bm, k)

    def frustum(self, x, y, z, sx, sy, tx, ty, h, m, k='add', yaw=0.0, mt=None, mb=None, ox=0.0, oy=0.0):
        """A tapering block: sx by sy at the foot, tx by ty at the top (shifted
        by ox, oy)."""
        bm = bmesh.new()
        v = [bm.verts.new((px, py, 0)) for px, py in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
        if tx < 1e-4 and ty < 1e-4:
            a = bm.verts.new((ox, oy, h))
            bm.faces.new(v[::-1])
            for i in range(4):
                bm.faces.new((v[i], v[(i + 1) % 4], a))
        elif ty < 1e-4 or tx < 1e-4:
            if ty < 1e-4:
                a, b = bm.verts.new((ox - tx / 2, oy, h)), bm.verts.new((ox + tx / 2, oy, h))
                bm.faces.new(v[::-1])
                bm.faces.new((v[0], v[1], b, a))
                bm.faces.new((v[1], v[2], b))
                bm.faces.new((v[2], v[3], a, b))
                bm.faces.new((v[3], v[0], a))
            else:
                a, b = bm.verts.new((ox, oy - ty / 2, h)), bm.verts.new((ox, oy + ty / 2, h))
                bm.faces.new(v[::-1])
                bm.faces.new((v[0], v[1], a))
                bm.faces.new((v[1], v[2], b, a))
                bm.faces.new((v[2], v[3], b))
                bm.faces.new((v[3], v[0], a, b))
        else:
            t = [bm.verts.new((ox + px, oy + py, h)) for px, py in ((-tx / 2, -ty / 2), (tx / 2, -ty / 2), (tx / 2, ty / 2), (-tx / 2, ty / 2))]
            bm.faces.new(v[::-1])
            bm.faces.new(t)
            for i in range(4):
                bm.faces.new((v[i], v[(i + 1) % 4], t[(i + 1) % 4], t[i]))
        self._paint(bm, m, mt, mb)
        with self.at(x, y, z, yaw):
            return self._emit(bm, k)

    def prism(self, pts, a0, a1, m, k='add', axis='y', mt=None, mb=None, mend=None):
        """An outline pushed along an axis from a0 to a1.  axis 'y': pts are
        (x, z); 'x': pts are (y, z); 'z': pts are (x, y).  mend paints the two
        end faces."""
        bm = bmesh.new()

        def P(p, a):
            if axis == 'y':
                return (p[0], a, p[1])
            if axis == 'x':
                return (a, p[0], p[1])
            return (p[0], p[1], a)
        lo = [bm.verts.new(P(p, a0)) for p in pts]
        hi = [bm.verts.new(P(p, a1)) for p in pts]
        n = len(pts)
        e0 = bm.faces.new(lo[::-1])
        e1 = bm.faces.new(hi)
        for i in range(n):
            bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
        self._paint(bm, m, mt, mb)
        if mend:
            e0.material_index = e1.material_index = IDX[mend]
        return self._emit(bm, k)

    def lathe(self, x, y, prof, m, n=16, k='add', a0=0.0, z=0.0, mt=None, mb=None, sx=1.0, sy=1.0,
              lobes=0, lobe=0.0):
        """A turned shape: prof is a list of (radius, height) from the bottom
        up.  A radius of 0 at either end closes it to a point, otherwise it is
        capped.  sx, sy squash it; lobes scallops it (a ribbed dome)."""
        bm = bmesh.new()
        cyl = bm.faces.layers.int.new('cyl')
        uv = bm.loops.layers.uv.verify()
        rmax = max(r for r, _ in prof)
        rings = []
        vs = [0.0]
        for i in range(1, len(prof)):
            vs.append(vs[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
        for r, h in prof:
            if r < 1e-5:
                rings.append([bm.verts.new((0, 0, h))])
            else:
                ring = []
                for j in range(n):
                    a = a0 + TAU * j / n
                    rr = r * (1 + lobe * (abs(math.cos(a * lobes / 2)) - 0.6)) if lobes else r
                    ring.append(bm.verts.new((rr * math.cos(a) * sx, rr * math.sin(a) * sy, h)))
                rings.append(ring)
        circ = TAU * rmax * 0.7

        def put(f, i0, i1, j):
            f[cyl] = 1
            f.material_index = IDX[m]
            for l in f.loops:
                ri = i0 if l.vert in rings[i0] else i1
                ring = rings[ri]
                jj = ring.index(l.vert) if len(ring) > 1 else j
                if len(ring) > 1 and jj == 0 and j == n - 1:
                    jj = n
                u = (jj if len(ring) > 1 else j + 0.5) / n * circ
                l[uv].uv = (u, vs[ri])
        for i in range(len(prof) - 1):
            A, B = rings[i], rings[i + 1]
            for j in range(n):
                j2 = (j + 1) % n
                if len(A) == 1 and len(B) == 1:
                    continue
                if len(A) == 1:
                    f = bm.faces.new((A[0], B[j2], B[j]))
                elif len(B) == 1:
                    f = bm.faces.new((A[j], A[j2], B[0]))
                else:
                    f = bm.faces.new((A[j], A[j2], B[j2], B[j]))
                put(f, i, i + 1, j)
        if len(rings[0]) > 1:
            f = bm.faces.new(rings[0][::-1])
            f.material_index = IDX[mb or m]
        if len(rings[-1]) > 1:
            f = bm.faces.new(rings[-1])
            f.material_index = IDX[mt or m]
        with self.at(x, y, z):
            ob = self._emit(bm, k)
        return ob

    def hip(self, x, y, z, W, D, h, m, k='add', ridge=None, fascia=0.14, mb='wood_dark', yaw=0.0):
        """A hipped roof over a W x D rectangle (eaves included): a fascia
        board all round, slopes up to a ridge along the longer side (ridge
        sets its length; 0 makes a pyramid)."""
        bm = bmesh.new()
        hx, hy = W / 2, D / 2
        lo = [bm.verts.new((px, py, 0)) for px, py in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
        up = [bm.verts.new((px, py, fascia)) for px, py in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
        along_x = W >= D
        if ridge is None:
            ridge = abs(W - D)
        bm.faces.new(lo[::-1]).material_index = IDX[mb]
        for i in range(4):
            bm.faces.new((lo[i], lo[(i + 1) % 4], up[(i + 1) % 4], up[i])).material_index = IDX[mb]
        top = fascia + h
        if ridge < 1e-3:
            a = bm.verts.new((0, 0, top))
            for i in range(4):
                bm.faces.new((up[i], up[(i + 1) % 4], a)).material_index = IDX[m]
        elif along_x:
            a, b = bm.verts.new((-ridge / 2, 0, top)), bm.verts.new((ridge / 2, 0, top))
            for q in ((up[0], up[1], b, a), (up[1], up[2], b), (up[2], up[3], a, b), (up[3], up[0], a)):
                bm.faces.new(q).material_index = IDX[m]
        else:
            a, b = bm.verts.new((0, -ridge / 2, top)), bm.verts.new((0, ridge / 2, top))
            for q in ((up[0], up[1], a), (up[1], up[2], b, a), (up[2], up[3], b), (up[3], up[0], a, b)):
                bm.faces.new(q).material_index = IDX[m]
        with self.at(x, y, z, yaw):
            return self._emit(bm, k)

    def gable(self, x, y, z, W, D, h, m, k='add', along='x', t=0.16, mb='wood_dark', mg=None, yaw=0.0, infill=None):
        """A pitched roof over W x D with its ridge along x (or y): a bent
        slab t thick, boarded underneath (mb), mg on its two ends.  infill =
        (width across, length along, material) builds the wall's gable under
        it."""
        bm = bmesh.new()
        hx, hy = W / 2, D / 2
        half = hy if along == 'x' else hx
        prof = [(-half, 0), (0, h), (half, 0), (half, t), (0, h + t), (-half, t)]
        if along == 'x':
            lo = [bm.verts.new((-hx, p[0], p[1])) for p in prof]
            hi = [bm.verts.new((hx, p[0], p[1])) for p in prof]
        else:
            lo = [bm.verts.new((p[0], hy, p[1])) for p in prof]
            hi = [bm.verts.new((p[0], -hy, p[1])) for p in prof]
        e0 = bm.faces.new(lo[::-1])
        e1 = bm.faces.new(hi)
        mats = [mb, mb, mg or mb, m, m, mg or mb]
        for i in range(6):
            bm.faces.new((lo[i], lo[(i + 1) % 6], hi[(i + 1) % 6], hi[i])).material_index = IDX[mats[i]]
        e0.material_index = e1.material_index = IDX[mg or mb]
        with self.at(x, y, z, yaw):
            ob = self._emit(bm, k)
            if infill:
                bw, bl, mat = infill
                top = h * bw / (2 * half) + 0.04
                tri = [(-bw / 2, -0.05), (bw / 2, -0.05), (0, top)]
                if along == 'x':
                    self.prism(tri, -bl / 2, bl / 2, mat, k=k, axis='x')
                else:
                    self.prism(tri, -bl / 2, bl / 2, mat, k=k, axis='y')
        return ob

    def dome(self, x, y, z, r, m='lead', n=24, rings=7, rise=1.0, k='add', lobes=0, lobe=0.0, finial='gild',
             open_r=0.0):
        """A dome of radius r standing on z; rise stretches its height."""
        prof = []
        for i in range(rings + 1):
            t = (math.pi / 2) * i / rings
            rr = r * math.cos(t)
            if rr < open_r:
                prof.append((open_r, r * rise * math.sin(math.acos(min(1.0, open_r / r)))))
                break
            prof.append((0.0 if i == rings else rr, r * rise * math.sin(t)))
        ob = self.lathe(x, y, prof, m, n=n, k=k, z=z, lobes=lobes, lobe=lobe)
        if finial and not open_r:
            top = z + r * rise
            s = max(0.12, r * 0.07)
            self.lathe(x, y, [(s * 0.5, -0.1), (s, s * 0.6), (s * 0.35, s * 1.5), (s * 0.8, s * 2.4), (s * 0.3, s * 3.3),
                              (s * 0.5, s * 3.9), (0, s * 5.2)], finial, n=8, k=k, z=top)
        return ob

    def cyl(self, x, y, z, r, h, m, n=16, k='add', r1=None, mt=None, mb=None, a0=0.0):
        return self.lathe(x, y, [(r, 0), (r if r1 is None else r1, h)], m, n=n, k=k, z=z, mt=mt, mb=mb, a0=a0)

    def collide(self, x, y, z, sx, sy, sz, yaw=0.0):
        """A box the player cannot walk through (model space, in the current frame)."""
        mw = self.stack[-1]
        c = mw @ Vector((x, y, z + sz / 2))
        fwd = mw.to_3x3() @ Vector((1, 0, 0))
        a = math.atan2(fwd.y, fwd.x) + yaw
        self.colliders.append({'pos': [round(c.x, 3), round(c.z, 3), round(-c.y, 3)],
                               'size': [round(sx, 3), round(sz, 3), round(sy, 3)], 'yaw': round(a, 4)})

    def light(self, x, y, z, colour=(1.0, 0.72, 0.42), reach=9.0):
        """A lamp flame (the game lights it at dusk)."""
        c = self.stack[-1] @ Vector((x, y, z))
        self.lights.append({'pos': [round(c.x, 3), round(c.z, 3), round(-c.y, 3)], 'c': list(colour), 'r': reach})

    # ------------------------------------------------------------ finish
    def _union(self, base, obs, op):
        """base (op) every object in obs.  The operands are joined into one
        mesh and handed to the exact solver with self-intersection on, which
        resolves them against each other as well as against the base
        (MODE = 'seq' does it one operand at a time instead)."""
        if not obs:
            return base
        mode = os.environ.get('CITY_BOOL', 'seq')
        dg = bpy.context.evaluated_depsgraph_get()
        if mode == 'seq':
            for o in obs:
                bpy.context.scene.collection.objects.link(o)
                mod = base.modifiers.new('b', 'BOOLEAN')
                mod.operation = op
                mod.object = o
                mod.solver = 'EXACT'
                # triangles stay flat when the result is rounded to floats; an
                # n-gon does not, and the next operation then misjudges it
                tri = base.modifiers.new('t', 'TRIANGULATE') if TRI else None
                dg = bpy.context.evaluated_depsgraph_get()
                me = bpy.data.meshes.new_from_object(base.evaluated_get(dg))
                base.modifiers.remove(mod)
                if tri:
                    base.modifiers.remove(tri)
                old = base.data
                base.data = me
                bpy.data.meshes.remove(old)
                d = o.data
                bpy.data.objects.remove(o)
                bpy.data.meshes.remove(d)
            return base
        bm = bmesh.new()
        for o in obs:
            bm.from_mesh(o.data)
        me = bpy.data.meshes.new('ops')
        bm.to_mesh(me)
        bm.free()
        for m in self.mats:
            me.materials.append(m)
        tool = bpy.data.objects.new('ops', me)
        bpy.context.scene.collection.objects.link(tool)
        mod = base.modifiers.new('b', 'BOOLEAN')
        mod.operation = op
        mod.object = tool
        mod.solver = 'EXACT'
        mod.use_self = True
        dg = bpy.context.evaluated_depsgraph_get()
        res = bpy.data.meshes.new_from_object(base.evaluated_get(dg))
        base.modifiers.remove(mod)
        old = base.data
        base.data = res
        bpy.data.meshes.remove(old)
        bpy.data.objects.remove(tool)
        bpy.data.meshes.remove(me)
        for o in obs:
            d = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(d)
        return base

    def finish(self, out_dir, bevel=0.0, ao_res=512, ao_samples=40, review=None, smooth=38.0, final=True):
        """Union, cut, insert; clean; smooth; UVs; bake the occlusion; check;
        export name.glb and name_ao.jpg.  Returns the manifest entry."""
        sc = bpy.context.scene
        adds = self.parts['add']
        base = adds[0]
        base.name = self.name
        sc.collection.objects.link(base)
        self._union(base, adds[1:], 'UNION')
        self._union(base, self.parts['cut'], 'DIFFERENCE')
        self._union(base, self.parts['ins'], 'UNION')
        me = base.data
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        if TRI and os.environ.get('CITY_DISS', '1') != '0':     # flat faces back in one piece
            bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(0.4), verts=bm.verts, edges=bm.edges,
                                     delimit={'MATERIAL', 'UV'})
            bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        # faces whose UVs collapsed (slivers left by the solver, or caps mapped edge-on)
        uvl = bm.loops.layers.uv.active
        if uvl:
            thin = []
            for f in bm.faces:
                ps = [l[uvl].uv for l in f.loops]
                a2 = sum(ps[i].x * ps[(i + 1) % len(ps)].y - ps[(i + 1) % len(ps)].x * ps[i].y for i in range(len(ps)))
                if abs(a2) >= 1e-9:
                    continue
                if f.calc_area() < 1e-7:
                    thin.append(f)
                    continue
                n = f.normal
                ax = max(range(3), key=lambda i: abs(n[i]))
                ua, va = ((1, 2), (0, 2), (0, 1))[ax]
                for l in f.loops:
                    l[uvl].uv = (l.vert.co[ua], l.vert.co[va])
            if thin:
                es = list({e for f in thin for e in f.edges})
                bmesh.ops.dissolve_degenerate(bm, dist=3e-4, edges=es)
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        under = [f for f in bm.faces if f.normal.z < -0.9 and max(v.co.z for v in f.verts) < 0.02]
        if under:
            bmesh.ops.delete(bm, geom=under, context='FACES')
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(me)
        bm.free()
        # the slots actually used, in the table's order
        used = sorted({p.material_index for p in me.polygons})
        remap = {u: i for i, u in enumerate(used)}
        idx = [remap[p.material_index] for p in me.polygons]
        me.materials.clear()
        for u in used:
            me.materials.append(self.mats[u])
        me.polygons.foreach_set('material_index', idx)
        me.set_sharp_from_angle(angle=math.radians(smooth))
        bpy.context.view_layer.objects.active = base
        base.select_set(True)
        if bevel > 0:
            bv = base.modifiers.new('bevel', 'BEVEL')
            bv.width = bevel
            bv.segments = 1
            bv.limit_method = 'ANGLE'
            bv.angle_limit = math.radians(50)
            bv.use_clamp_overlap = True
            bv.harden_normals = True
            bv.miter_outer = 'MITER_ARC'
        wn = base.modifiers.new('wn', 'WEIGHTED_NORMAL')
        wn.mode = 'FACE_AREA'
        wn.weight = 50
        wn.keep_sharp = True
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(base.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        base.modifiers.clear()
        base.data = me2
        bpy.data.meshes.remove(me)
        me = me2
        me.name = self.name
        if me.uv_layers:
            me.uv_layers[0].name = 'UVMap'
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        xs = [v.co for v in me.vertices]
        lo = Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs)))
        hi = Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
        # checks (blender-asset-qa)
        sys.path.insert(0, os.path.join(SKILLS, 'blender-asset-qa', 'scripts'))
        qa = {}
        try:
            import qa_check
            qa = qa_check.run(objects=[self.name], profile='game', eps=0.001)
        except Exception as e:            # the check must not stop a build
            qa = {'pass': False, 'errors': ['qa_check failed: %s' % e], 'warnings': []}
        if not qa.get('pass') and not final:               # kit.py builds it again another way
            d = base.data
            bpy.data.objects.remove(base)
            bpy.data.meshes.remove(d)
            return {'retry': True, 'qa': {'pass': False, 'errors': qa.get('errors', [])}}
        if review:
            try:
                import review_shots
                os.makedirs(review, exist_ok=True)
                review_shots.run(objects=[self.name], out=os.path.join(review, self.name + '.png'), mode='material', res=640,
                                 views=['three_quarter', 'front', (-1.0, 1.0, 0.45), 'top'])
            except Exception as e:
                print('review failed', e)
        # second UV set + baked occlusion
        ao_file = None
        if ao_res:
            ao_file = self._bake_ao(base, out_dir, ao_res, ao_samples)
        if os.environ.get('CITY_DEBUG'):
            bm = bmesh.new()
            bm.from_mesh(me)
            for e in bm.edges:
                if len(e.link_faces) == 2 and not e.is_contiguous:
                    print('WINDING', [tuple(round(c, 3) for c in v.co) for v in e.verts])
                if len(e.link_faces) > 2:
                    print('NONMANIFOLD', [tuple(round(c, 3) for c in v.co) for v in e.verts], len(e.link_faces),
                          [(round(f.normal.x, 2), round(f.normal.y, 2), round(f.normal.z, 2)) for f in e.link_faces])
            bm.free()
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, self.name + '.glb')
        bpy.ops.object.select_all(action='DESELECT')
        base.select_set(True)
        bpy.context.view_layer.objects.active = base
        tm = base.modifiers.new('tri', 'TRIANGULATE')        # tangents need triangles
        tm.keep_custom_normals = True
        tm.quad_method = 'BEAUTY'
        tm.ngon_method = 'BEAUTY'
        bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                                  export_texcoords=True, export_normals=True, export_tangents=True,
                                  export_materials='EXPORT',
                                  export_image_format='NONE', export_yup=True, export_animations=False)
        entry = {'file': self.name + '.glb', 'size': [round(hi.x - lo.x, 2), round(hi.z, 2), round(hi.y - lo.y, 2)],
                 'tris': tris, 'colliders': self.colliders, 'ao': bool(ao_file), 'lights': self.lights,
                 'qa': {'pass': qa.get('pass'), 'errors': qa.get('errors', []), 'warnings': qa.get('warnings', [])},
                 'secs': round(time.time() - self.t0, 1)}
        d = base.data
        bpy.data.objects.remove(base)
        bpy.data.meshes.remove(d)
        return entry

    def _bake_ao(self, ob, out_dir, res, samples):
        sc = bpy.context.scene
        me = ob.data
        uv2 = me.uv_layers.new(name='UVMap_AO')
        me.uv_layers.active = uv2
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        margin = 3.0 / res
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=margin)
        bpy.ops.object.mode_set(mode='OBJECT')
        # ground under the model, so walls darken where they meet it
        gm = bpy.data.meshes.new('ground')
        s = 400
        gm.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
        ground = bpy.data.objects.new('ground', gm)
        sc.collection.objects.link(ground)
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'CPU'
        sc.cycles.samples = samples
        sc.cycles.use_denoising = False
        if sc.world is None:
            sc.world = bpy.data.worlds.new('w')
        sc.world.light_settings.distance = 3.5
        img = bpy.data.images.new(self.name + '_ao', res, res, alpha=False)
        img.colorspace_settings.name = 'Non-Color'
        nodes = []
        for mat in me.materials:
            nt = mat.node_tree
            nd = nt.nodes.new('ShaderNodeTexImage')
            nd.image = img
            nt.nodes.active = nd
            nodes.append((nt, nd))
        sc.render.bake.margin = 3
        sc.render.bake.use_clear = True
        sc.render.bake.target = 'IMAGE_TEXTURES'
        bpy.ops.object.bake(type='AO')
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, self.name + '_ao.jpg')
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 88
        sc.render.image_settings.color_mode = 'BW'
        img.save_render(path, scene=sc)
        for nt, nd in nodes:
            nt.nodes.remove(nd)
        bpy.data.images.remove(img)
        bpy.data.objects.remove(ground)
        bpy.data.meshes.remove(gm)
        me.uv_layers.active = me.uv_layers[0]
        return path
