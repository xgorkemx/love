"""Street furniture for Dunhuang (agent D): lamps, banners, goods, wells,
canal quays, the canal bridge and potted trees.

    blender -b --factory-startup --python tools/unity/dunhuang/kit.py -- lamp_* well_* ...

BUILDERS maps a model name to its build function (M -> None); plan() hands
them to kit.py.  Conventions are citylib's and tang's: 1 unit = 1 m, z up,
front -y (Godot +z), the model stands on z = 0 at its origin.

Replacements for the old Godot props (layout.py MANY):
  lantern_post -> lamp_0..2      banner -> banner_0..3     crates -> goods_0..3
  well -> well_0..2              canal_wall -> canal_0..1  canal_bridge -> bridge_0
  (plant_0..1 are extra: potted trees for courtyards and squares.)

canal_0/1 keep the old canal_wall's plan: 10 m along x (x = -5..5), the quay
walk from y = 0 (the bank line, landward) to the water face at y = 2.6 (+y is
the water, Godot -z), the walk's top at z = 0 (+3 cm paving), the face down to
z = -4.6, the parapet along y = 2.35 and the old colliders.  They tile at a
10 m pitch, and also at the old overlapping pitch (9.4-10 m): the +x end of
each segment carries a pier, a joint slab and a pilaster that cover the next
segment's first 0.7 m, so overlapping pieces never show coplanar faces.

bridge_0 keeps the old canal_bridge's plan: 7.1 m wide (x), 20 m long (y),
a flat deck whose top is z = 0 (the game walks it by height), rails at
x = +-3.3 and the old colliders; the arch spans the 10.4 m of water between
the quays (water at z = -2.8).
"""
import math, random
from contextlib import contextmanager
import bmesh
from mathutils import Matrix, Vector
import tang as T
import citylib as L

TAU = 2 * math.pi
PI = math.pi


# ------------------------------------------------------------------ frames and helpers
@contextmanager
def scaled(M, s):
    """Everything made inside is scaled by s about the current origin (do not
    call M.collide inside: its sizes are not scaled)."""
    M.stack.append(M.stack[-1] @ Matrix.Diagonal((s, s, s, 1.0)))
    try:
        yield M
    finally:
        M.stack.pop()


@contextmanager
def frame(M, x=0.0, y=0.0, z=0.0, yaw=0.0, pitch=0.0, roll=0.0):
    """A local frame turned about z (yaw), then x (pitch), then y (roll)."""
    M.stack.append(M.stack[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(yaw, 4, 'Z')
                   @ Matrix.Rotation(pitch, 4, 'X') @ Matrix.Rotation(roll, 4, 'Y'))
    try:
        yield M
    finally:
        M.stack.pop()


@contextmanager
def along(M, p0, p1):
    """A frame at p0 whose z axis points at p1; yields the distance."""
    d = Vector(p1) - Vector(p0)
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    M.stack.append(M.stack[-1] @ Matrix.Translation(p0) @ rot)
    try:
        yield d.length
    finally:
        M.stack.pop()


def limb(M, p0, p1, r0, r1, m, n=7, over=None):
    """A tapering round bar from p0 to p1 (carried on past p1 by `over`)."""
    with along(M, p0, p1) as ln:
        o = r1 * 0.9 if over is None else over
        M.lathe(0, 0, [(r0, -r0 * 0.4), (r1, ln + o)], m, n=n)


class batch:
    """Solids made inside are handed to the solver as ONE operand (much faster
    than one boolean each).  They must not touch or overlap one another."""
    def __init__(self, M, k='add'):
        self.M, self.k = M, k

    def __enter__(self):
        self.i = len(self.M.parts[self.k])
        return self

    def __exit__(self, et, ev, tb):
        if et:
            return False
        obs = self.M.parts[self.k][self.i:]
        del self.M.parts[self.k][self.i:]
        if not obs:
            return False
        if len(obs) == 1:
            self.M.parts[self.k].append(obs[0])
            return False
        bm = bmesh.new()
        for o in obs:
            bm.from_mesh(o.data)
        cyl = bm.faces.layers.int.new('cyl')          # keep the UVs the solids already have
        for f in bm.faces:
            f[cyl] = 1
        for o in obs:
            d = o.data
            import bpy
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(d)
        self.M.stack.append(Matrix.Identity(4))
        try:
            self.M._emit(bm, self.k)
        finally:
            self.M.stack.pop()
        return False


def blob(M, x, y, z, r, m='foliage', sq=0.8, n=7, sx=1.0, sy=1.0):
    """A rounded clump (leaves) centred on z."""
    M.lathe(x, y, [(0.0, -r * sq), (r * 0.72, -r * sq * 0.72), (r, 0), (r * 0.72, r * sq * 0.72), (0.0, r * sq)], m, n=n,
            z=z, sx=sx, sy=sy)


def pad(M, x, y, z, r, m='foliage_d', n=8):
    """A flat cloud of pine needles (a bonsai pad)."""
    M.lathe(x, y, [(0.0, -r * 0.16), (r * 0.8, -r * 0.14), (r, 0.0), (r * 0.82, r * 0.16), (r * 0.4, r * 0.3), (0.0, r * 0.33)],
            m, n=n, z=z, sy=0.85)


# ------------------------------------------------------------------ cloth
class Cloth:
    """A hanging cloth in the xz plane of the current frame: x0..x1 wide, from
    ztop down to zbot (plus bottom(u)), its folds running down (sine along x,
    stronger towards the hem) and its hem swaying back by `sway` (+y)."""
    def __init__(self, x0, x1, ztop, zbot, amp=0.05, waves=1.5, phase=0.0, sway=0.0, bottom=None, flare=0.0):
        self.x0, self.x1, self.zt, self.zb = x0, x1, ztop, zbot
        self.amp, self.waves, self.phase, self.sway, self.bottom, self.flare = amp, waves, phase, sway, bottom, flare

    def P(self, u, v):
        x = self.x0 + (self.x1 - self.x0) * u
        x += self.flare * v * (u - 0.5) * 2
        zb = self.zb + (self.bottom(u) if self.bottom else 0.0)
        z = self.zt + (zb - self.zt) * v
        y = self.amp * (0.3 + 0.7 * v) * math.sin(TAU * self.waves * u + self.phase + 1.4 * v) + self.sway * v * v
        return (x, y, z)

    def sheet(self, M, m, u0=0.0, u1=1.0, v0=0.0, v1=1.0, t=0.03, nx=8, nz=5, k='add'):
        me = T._Mesh()
        us = [u0 + (u1 - u0) * i / nx for i in range(nx + 1)]
        vs = [v0 + (v1 - v0) * j / nz for j in range(nz + 1)]

        def Q(i, j, s):
            x, y, z = self.P(us[i], vs[j])
            return (x, y + s * t / 2, z)

        def quad(a, b, c, d):
            me.face([a, b, c], m)
            me.face([a, c, d], m)
        for i in range(nx):
            for j in range(nz):
                quad(Q(i, j, -1), Q(i + 1, j, -1), Q(i + 1, j + 1, -1), Q(i, j + 1, -1))
                quad(Q(i, j + 1, 1), Q(i + 1, j + 1, 1), Q(i + 1, j, 1), Q(i, j, 1))
        for i in range(nx):                            # top and bottom rims
            quad(Q(i, 0, 1), Q(i + 1, 0, 1), Q(i + 1, 0, -1), Q(i, 0, -1))
            quad(Q(i, nz, -1), Q(i + 1, nz, -1), Q(i + 1, nz, 1), Q(i, nz, 1))
        for j in range(nz):                            # side rims
            quad(Q(0, j, -1), Q(0, j + 1, -1), Q(0, j + 1, 1), Q(0, j, 1))
            quad(Q(nx, j, 1), Q(nx, j + 1, 1), Q(nx, j + 1, -1), Q(nx, j, -1))
        return T.emit(M, me, k)

    def glyphs(self, M, u, v0, v1, n, size, m='t_gild', t=0.07, r=None):
        """n abstract characters down the cloth at u, between v0 and v1."""
        r = r or random.Random(11)
        for i in range(n):
            v = v0 + (v1 - v0) * (i + 0.5) / n
            x, y, z = self.P(u, v)
            cs = size
            strokes = r.choice([((0, 0.35, 1, 0.12), (0, -0.1, 0.8, 0.1), (0, -0.4, 1, 0.12), (-0.1, 0, 0.12, 0.9)),
                                ((-0.3, 0, 0.12, 1), (0.3, 0, 0.12, 1), (0, 0.4, 0.7, 0.1), (0, -0.05, 0.6, 0.1)),
                                ((0, 0.42, 0.9, 0.1), (0, 0, 0.12, 0.8), (-0.25, -0.2, 0.5, 0.1), (0.25, -0.4, 0.5, 0.1)),
                                ((0, 0, 1, 0.12), (0, 0, 0.12, 1), (-0.3, 0.35, 0.3, 0.1), (0.3, -0.35, 0.3, 0.1))])
            for sx, sz, sw, sh in strokes:
                xx = x + sx * cs
                uu = (xx - self.x0) / (self.x1 - self.x0)
                _, yy, _ = self.P(min(1, max(0, uu)), v)
                M.box(xx, yy, z + sz * cs - sh * cs / 2, sw * cs, t, sh * cs, m)


# ------------------------------------------------------------------ shared small parts
def clamp_stones(M, h=1.3, w=0.5, gap=0.1, t=0.14, m='t_stone', pins=(0.9,), along_x=False):
    """The pair of upright stones that hold a pole (round-topped slabs either
    side of it, pinned through)."""
    o = [(-w / 2, -0.1), (w / 2, -0.1), (w / 2, h - 0.25), (w * 0.36, h - 0.08), (0, h), (-w * 0.36, h - 0.08),
         (-w / 2, h - 0.25)]
    for s in (-1, 1):
        a, b = sorted((s * gap, s * (gap + t)))
        if along_x:
            M.prism(o, a, b, m, axis='x')
        else:
            M.prism(o, a, b, m, axis='y')
    for pz in pins:
        if along_x:
            M.box(0, 0, pz, 2 * (gap + t) + 0.08, 0.07, 0.07, 't_iron')
        else:
            M.box(0, 0, pz, 0.07, 2 * (gap + t) + 0.08, 0.07, 't_iron')


def cask(M, x, y, z=0.0, r=0.36, h=0.92, m='t_timber', hoops=(0.12, 0.5, 0.88)):
    """A standing cask (its foot on z)."""
    M.lathe(x, y, [(r * 0.82, 0), (r * 0.95, h * 0.22), (r, h * 0.5), (r * 0.95, h * 0.78), (r * 0.82, h)], m, n=12,
            z=z - 0.02, mt='t_timber_dark')
    for t in hoops:
        rr = r * (0.82 + 0.18 * math.sin(PI * t)) + 0.012
        M.lathe(x, y, [(rr, 0), (rr, 0.05)], 't_iron', n=12, z=z + h * t - 0.025)


def sack(M, x, y, z=0.0, s=1.0, m='t_felt', n=10, sx=1.0, sy=0.8, tie='t_straw'):
    """A tied sack standing on z."""
    M.lathe(x, y, [(0.2 * s, 0), (0.3 * s, 0.08 * s), (0.33 * s, 0.28 * s), (0.27 * s, 0.48 * s), (0.1 * s, 0.6 * s),
                   (0.0, 0.62 * s)], m, n=n, z=z - 0.02, sx=sx, sy=sy)
    M.lathe(x, y, [(0.075 * s, 0), (0.09 * s, 0.06 * s), (0.12 * s, 0.16 * s), (0.0, 0.18 * s)], m, n=6, z=z + 0.56 * s)
    M.lathe(x, y, [(0.09 * s, 0), (0.09 * s, 0.04 * s)], tie, n=6, z=z + 0.6 * s)


def jar(M, x, y, z=0.0, s=1.0, m='t_pottery', lid='t_cloth_red', n=12, kind=0):
    """A storage jar: 0 a big wine jar with a cloth-tied lid, 1 a slim jar
    with a narrow neck, 2 a squat pot with a wooden lid."""
    if kind == 0:
        M.lathe(x, y, [(0.2 * s, 0), (0.33 * s, 0.14 * s), (0.4 * s, 0.38 * s), (0.36 * s, 0.6 * s), (0.22 * s, 0.76 * s),
                       (0.19 * s, 0.8 * s), (0.22 * s, 0.84 * s)], m, n=n, z=z - 0.02)
        M.lathe(x, y, [(0.25 * s, 0), (0.26 * s, 0.05 * s), (0.2 * s, 0.12 * s), (0.0, 0.15 * s)], lid, n=n, z=z + 0.8 * s)
        M.lathe(x, y, [(0.235 * s, 0), (0.235 * s, 0.035 * s)], 't_straw', n=n, z=z + 0.8 * s)
    elif kind == 1:
        M.lathe(x, y, [(0.13 * s, 0), (0.24 * s, 0.2 * s), (0.27 * s, 0.42 * s), (0.17 * s, 0.66 * s), (0.08 * s, 0.78 * s),
                       (0.08 * s, 0.9 * s), (0.12 * s, 0.95 * s), (0.1 * s, 0.98 * s)], m, n=n, z=z - 0.02)
        M.lathe(x, y, [(0.06 * s, 0), (0.09 * s, 0.04 * s), (0.0, 0.08 * s)], 't_timber_dark', n=8, z=z + 0.95 * s)
    else:
        M.lathe(x, y, [(0.22 * s, 0), (0.34 * s, 0.12 * s), (0.36 * s, 0.28 * s), (0.3 * s, 0.42 * s), (0.31 * s, 0.46 * s)],
                m, n=n, z=z - 0.02)
        M.lathe(x, y, [(0.33 * s, 0), (0.33 * s, 0.04 * s), (0.08 * s, 0.08 * s), (0.08 * s, 0.13 * s), (0.0, 0.14 * s)],
                't_timber_dark', n=n, z=z + 0.44 * s)


def crate(M, x, y, z=0.0, s=0.8, yaw=0.0, m='t_timber', h=None):
    """A crate with dark rims and corner battens."""
    h = h or s
    with M.at(x, y, z, yaw):
        M.box(0, 0, -0.02, s, s, h + 0.02, m)
        M.box(0, 0, h - 0.08, s + 0.04, s + 0.04, 0.08, 't_timber_dark')
        M.box(0, 0, 0.0, s + 0.04, s + 0.04, 0.08, 't_timber_dark')
        for cx in (-1, 1):
            for cy in (-1, 1):
                M.box(cx * s / 2, cy * s / 2, 0.06, 0.08, 0.08, h - 0.12, 't_timber_dark')
        M.box(0, -s / 2, h * 0.45, s - 0.1, 0.04, 0.09, 't_timber_dark')


def stone_balustrade(M, x0, x1, y, z, h=1.0, step=1.6, m='t_stone', post_m=None, ends=(True, True), tall_ends=False,
                     rail=True, curb=True):
    """A carved stone balustrade along x (x0..x1) at y, standing on z: curb,
    square posts with lotus-bud caps, panels with a raised medallion, vase
    supports and a rounded handrail.  Returns the post positions."""
    post_m = post_m or m
    ln = x1 - x0
    n = max(1, int(round(ln / step)))
    xs = [x0 + ln * i / n for i in range(n + 1)]
    pxs = [px for i, px in enumerate(xs) if (i > 0 or ends[0]) and (i < n or ends[1])]
    if curb:
        M.box((x0 + x1) / 2, y, z - 0.06, ln + 0.3, 0.36, 0.2, m)
    zc = z + 0.12
    with batch(M):
        for i, px in enumerate(pxs):
            tall = tall_ends and (px == xs[0] or px == xs[-1])
            M.box(px, y, zc - 0.04, 0.26, 0.26, (h + 0.5 if tall else h) - 0.12 + 0.04, post_m)
    with batch(M):
        for px in pxs:
            tall = tall_ends and (px == xs[0] or px == xs[-1])
            ztop = zc + (h + 0.5 if tall else h) - 0.12
            s = 1.35 if tall else 1.0
            M.lathe(px, y, [(0.15 * s, -0.04), (0.16 * s, 0.03), (0.1 * s, 0.08), (0.14 * s, 0.17), (0.12 * s, 0.25),
                            (0.05 * s, 0.33), (0.0, 0.36 * s)], post_m, n=8, z=ztop, a0=TAU / 16)
    with batch(M):
        for i in range(n):
            a, b = xs[i] + 0.12, xs[i + 1] - 0.12
            M.box((a + b) / 2, y, zc - 0.02, b - a + 0.04, 0.1, 0.5, m)
    with batch(M):
        for i in range(n):
            a, b = xs[i] + 0.12, xs[i + 1] - 0.12
            if b - a > 0.6:
                M.box((a + b) / 2, y, zc + 0.1, b - a - 0.34, 0.16, 0.26, m)
    if rail:
        with batch(M):
            for i in range(n):
                a, b = xs[i] + 0.12, xs[i + 1] - 0.12
                for f in (0.25, 0.75):
                    c = a + (b - a) * f
                    M.prism([(c - 0.06, zc + 0.44), (c + 0.06, zc + 0.44), (c + 0.11, zc + 0.56), (c + 0.04, zc + 0.66),
                             (c + 0.1, zc + 0.8), (c - 0.1, zc + 0.8), (c - 0.04, zc + 0.66), (c - 0.11, zc + 0.56)],
                            y - 0.05, y + 0.05, m)
        r = 0.065
        oct_ = [(y + r * math.cos(TAU * k / 8 + TAU / 16), zc + 0.84 + r * math.sin(TAU * k / 8 + TAU / 16)) for k in range(8)]
        M.prism(oct_, x0 - (0 if ends[0] else 0.05), x1 + (0 if ends[1] else 0.05), m, axis='x')
    return pxs


# ------------------------------------------------------------------ lamps
def lamp_0(M):
    """A stone lantern: plinth, lotus foot, octagonal shaft, lotus bowl,
    a fire chamber with four lit openings and a flared stone cap."""
    S, G = 't_stone', 't_stone_grey'
    M.box(0, 0, -0.3, 0.95, 0.95, 0.42, G)
    M.frustum(0, 0, 0.1, 0.82, 0.82, 0.62, 0.62, 0.12, S)
    M.lathe(0, 0, [(0.36, 0), (0.38, 0.07), (0.3, 0.17), (0.18, 0.25)], S, n=16, z=0.2, lobes=8, lobe=0.12)
    M.lathe(0, 0, [(0.13, 0), (0.12, 0.85)], S, n=8, z=0.4, a0=TAU / 16)
    M.lathe(0, 0, [(0.17, 0), (0.17, 0.09)], G, n=8, z=0.78, a0=TAU / 16)
    M.lathe(0, 0, [(0.13, 0), (0.28, 0.1), (0.42, 0.19), (0.44, 0.24)], S, n=16, z=1.2, lobes=8, lobe=0.1)
    zf, hb = 1.42, 0.5
    M.box(0, 0, zf, 0.56, 0.56, hb, S)
    for yaw in (0.0, PI / 2):
        M.box(0, 0, zf + 0.1, 0.28, 0.8, 0.32, G, k='cut', yaw=yaw)
    M.box(0, 0, zf + 0.06, 0.34, 0.34, 0.38, 't_paper_lit', k='ins')
    for yaw in (0.0, PI / 2):
        M.box(0, 0, zf + 0.04, 0.04, 0.62, 0.42, G, k='ins', yaw=yaw)          # a mullion in each opening
    zc = zf + hb
    M.box(0, 0, zc - 0.02, 0.68, 0.68, 0.08, G)
    with M.at(0, 0, zc + 0.04):
        with scaled(M, 0.5):
            T.roof(M, 'pyramid', 0, 0, 0, 2.4, 2.4, 0.9, tile=S, under=G, ridge=G, over=0.55, t=0.22, orn_m=S, res=0)
    M.light(0, 0, zf + 0.26, (1.0, 0.7, 0.4), 7.0)
    M.collide(0, 0, 0, 0.8, 0.8, 2.4)


def lamp_1(M):
    """A red-lacquered post on a stone drum carrying a hexagonal palace
    lantern (paper panels in a dark frame) under a flared cap."""
    M.lathe(0, 0, [(0.36, 0), (0.38, 0.08), (0.35, 0.14), (0.31, 0.34), (0.24, 0.42)], 't_stone', n=12, z=-0.2)
    M.lathe(0, 0, [(0.26, 0), (0.28, 0.05), (0.16, 0.12)], 't_stone_grey', n=12, z=0.18, lobes=6, lobe=0.12)
    M.lathe(0, 0, [(0.095, 0), (0.088, 2.62)], 't_red', n=8, z=0.24)
    for zz in (0.42, 2.5):
        M.lathe(0, 0, [(0.112, 0), (0.112, 0.07)], 't_gild', n=8, z=zz)
    zt = 2.84
    M.box(0, 0, zt - 0.12, 0.26, 0.26, 0.17, 't_timber_dark')
    M.box(0, 0, zt + 0.02, 0.72, 0.14, 0.1, 't_green_lac')
    M.box(0, 0, zt + 0.03, 0.14, 0.72, 0.1, 't_green_lac')
    with batch(M):
        for a in range(4):
            c, s = math.cos(a * PI / 2), math.sin(a * PI / 2)
            M.box(0.3 * c, 0.3 * s, zt + 0.1, 0.13, 0.13, 0.1, 't_timber_dark')
    M.box(0, 0, zt + 0.18, 0.6, 0.6, 0.06, 't_timber_dark')
    zl, hl = zt + 0.23, 0.62
    M.lathe(0, 0, [(0.25, 0), (0.28, 0.1), (0.28, hl - 0.1), (0.25, hl)], 't_paper_lit', n=6, z=zl, a0=PI / 6)
    with batch(M):
        for i in range(6):
            a = PI / 6 + i * PI / 3
            M.box(0.285 * math.cos(a), 0.285 * math.sin(a), zl + 0.02, 0.05, 0.05, hl - 0.04, 't_timber_dark', yaw=a)
    for zz in (zl - 0.01, zl + hl - 0.06):
        M.lathe(0, 0, [(0.31, 0), (0.31, 0.07)], 't_timber_dark', n=6, z=zz, a0=PI / 6)
    zr = zl + hl + 0.0
    M.lathe(0, 0, [(0.44, 0), (0.44, 0.04), (0.33, 0.1), (0.2, 0.2), (0.09, 0.3), (0.05, 0.36)], 't_tile_dark', n=6,
            z=zr, a0=PI / 6, mb='t_timber_dark')
    with batch(M):
        for i in range(6):
            a = PI / 6 + i * PI / 3
            with M.at(0, 0, zr, a):
                M.prism([(0.3, 0.0), (0.47, 0.02), (0.53, 0.13), (0.49, 0.12), (0.44, 0.06), (0.3, 0.07)], -0.03, 0.03,
                        't_gild')
    T.finial(M, 0, 0, zr + 0.3, 0.32, 't_gild')
    with batch(M):
        for i in range(0, 6, 2):
            a = PI / 6 + i * PI / 3
            M.box(0.31 * math.cos(a), 0.31 * math.sin(a), zl - 0.36, 0.04, 0.04, 0.38, 't_cloth_red')
    M.light(0, 0, zl + hl / 2, (1.0, 0.72, 0.42), 8.0)
    M.collide(0, 0, 0, 0.6, 0.6, 3.0)


def lamp_2(M):
    """A gallows post between clamp stones with a tiled crossbeam and two red
    lanterns hanging from its ends; a vertical tablet on the post."""
    M.box(0, 0, -0.3, 1.0, 0.72, 0.45, 't_stone')
    M.box(0, 0, 0.07, 1.06, 0.78, 0.08, 't_stone_grey')
    with M.at(0, 0, 0.1):
        clamp_stones(M, h=1.2, w=0.48, gap=0.095, t=0.14, pins=(0.55, 0.9))
    M.box(0, 0, 0.1, 0.2, 0.2, 3.62, 't_red_dull')
    zb = 3.55
    M.prism([(-1.32, zb + 0.16), (-1.2, zb), (1.2, zb), (1.32, zb + 0.16), (1.26, zb + 0.28), (-1.26, zb + 0.28)],
            -0.08, 0.08, 't_red_dull')
    M.box(0, 0, zb - 0.36, 1.5, 0.13, 0.15, 't_green_lac')
    for s in (-1, 1):
        M.prism([(s * 0.06, zb - 0.95), (s * 0.06, zb - 0.72), (s * 0.78, zb + 0.03), (s * 0.56, zb + 0.03)], -0.05, 0.05,
                't_timber_dark')
    with batch(M):
        for x in (-0.85, 0.0, 0.85):
            M.box(x, 0, zb + 0.26, 0.2, 0.2, 0.16, 't_timber_dark')
    M.box(0, 0, zb + 0.38, 2.2, 0.14, 0.2, 't_green_lac')
    with M.at(0, 0, zb + 0.48):
        with scaled(M, 0.5):
            T.roof(M, 'gable', 0, 0, 0, 6.0, 1.7, 0.75, over=0.5, t=0.24, res=0, ornament='simple')
    for s in (-1, 1):
        T.lantern(M, s * 1.06, 0, zb + 0.05, r=0.24, cord=0.24, reach=8.0)
    with M.at(0, -0.1, 0):
        T.signboard(M, 0, 1.55, 0.3, 1.05, vertical=True, chars=3, r=random.Random(5))
    M.collide(0, 0, 0, 1.0, 0.72, 3.6)


# ------------------------------------------------------------------ banners
def banner_0(M):
    """A tall red flagpole between clamp stones flying a long vertical banner
    with an indigo head band, gilt characters and a swallowtail."""
    M.box(0, 0, -0.3, 1.2, 0.9, 0.5, 't_stone')
    M.box(0, 0, 0.12, 1.3, 1.0, 0.1, 't_stone_grey')
    with M.at(0, 0, 0.18):
        clamp_stones(M, h=1.75, w=0.62, gap=0.115, t=0.17, pins=(0.7, 1.3))
    M.lathe(0, 0, [(0.13, 0), (0.115, 4.0), (0.08, 9.0)], 't_red', n=10, z=0.15)
    M.lathe(0, 0, [(0.11, 0), (0.17, 0.05), (0.1, 0.1)], 't_gild', n=10, z=8.55)
    M.lathe(0, 0, [(0.07, 0), (0.1, 0.08), (0.04, 0.16), (0.09, 0.42), (0.0, 0.85)], 't_gild', n=8, z=9.1)
    M.box(0.72, 0, 8.25, 1.5, 0.08, 0.08, 't_timber_dark')
    M.box(1.48, 0, 8.2, 0.1, 0.12, 0.2, 't_gild')
    c = Cloth(0.2, 1.38, 8.3, 3.7, amp=0.08, waves=1.1, sway=0.18, phase=0.4,
              bottom=lambda u: -0.55 * abs(2 * u - 1))
    c.sheet(M, 't_cloth_red', v0=0.09, v1=1.0, nx=8, nz=9)
    c.sheet(M, 't_cloth_indigo', v0=0.0, v1=0.12, t=0.05, nx=8, nz=1)
    c.sheet(M, 't_cloth_ochre', u0=0.0, u1=0.07, v0=0.1, v1=1.0, t=0.05, nx=1, nz=9)
    c.sheet(M, 't_cloth_ochre', u0=0.93, u1=1.0, v0=0.1, v1=1.0, t=0.05, nx=1, nz=9)
    c.glyphs(M, 0.5, 0.18, 0.62, 3, 0.62, 't_gild', t=0.07, r=random.Random(3))
    M.collide(0, 0, 0, 1.2, 0.9, 2.0)


def banner_1(M):
    """A temple streamer: a gilded hook on a dark pole holding a long
    segmented banner (triangular head, three panels, ribbon legs and side
    streamers)."""
    M.lathe(0, 0, [(0.55, 0), (0.56, 0.08), (0.46, 0.2), (0.3, 0.34), (0.2, 0.42)], 't_stone', n=16, z=-0.2, lobes=8,
            lobe=0.1)
    M.lathe(0, 0, [(0.1, 0), (0.085, 3.5), (0.07, 7.5)], 't_timber_dark', n=8, z=0.15)
    M.lathe(0, 0, [(0.1, 0), (0.12, 0.08), (0.0, 0.3)], 't_gild', n=8, z=7.6)
    hook = [(-0.05, 7.05), (0.06, 7.04), (0.2, 7.3), (0.55, 7.47), (0.95, 7.47), (1.22, 7.34), (1.3, 7.18), (1.22, 7.12),
            (1.12, 7.24), (0.92, 7.36), (0.58, 7.37), (0.25, 7.25), (0.08, 7.42), (-0.05, 7.42)]
    M.prism(hook, -0.05, 0.05, 't_gild')
    cx = 1.2
    M.box(cx, 0, 6.95, 0.04, 0.04, 0.25, 't_iron')
    M.lathe(cx, 0, [(0.05, 0), (0.07, 0.05), (0.0, 0.12)], 't_gild', n=6, z=7.12)
    M.prism([(cx - 0.38, 6.42), (cx + 0.38, 6.42), (cx + 0.02, 7.0), (cx - 0.02, 7.0)], -0.03, 0.03, 't_cloth_red')
    M.prism([(cx - 0.3, 6.5), (cx + 0.3, 6.5), (cx + 0.02, 6.9), (cx - 0.02, 6.9)], -0.05, 0.05, 't_cloth_ochre')
    M.box(cx, 0, 6.38, 0.82, 0.07, 0.07, 't_timber_dark')
    c = Cloth(cx - 0.32, cx + 0.32, 6.4, 1.9, amp=0.035, waves=1.0, sway=0.12, phase=1.1,
              bottom=lambda u: -0.25 * (1 - abs(2 * u - 1)))
    cols = ['t_cloth_indigo', 't_cloth_ochre', 't_cloth_green']
    segs = [(0.0, 0.22), (0.235, 0.455), (0.47, 0.69)]
    for (v0, v1), m in zip(segs, cols):
        c.sheet(M, m, v0=v0, v1=v1, nx=6, nz=3)
    for v in (0.228, 0.463, 0.696):
        x, y, z = c.P(0.5, v)
        M.box(x, y, z - 0.035, 0.72, 0.08, 0.07, 't_timber_dark')
    for i in range(4):
        u0 = 0.04 + i * 0.25
        c.sheet(M, 't_cloth_red' if i % 2 == 0 else 't_cloth_white', u0=u0, u1=u0 + 0.17, v0=0.692, v1=1.0, nx=1, nz=4)
    c.glyphs(M, 0.5, 0.25, 0.44, 1, 0.3, 't_gild', t=0.06, r=random.Random(9))
    for s in (-1, 1):
        st = Cloth(cx + s * 0.4 - 0.05, cx + s * 0.4 + 0.05, 6.46, 2.7, amp=0.04, waves=0.5, sway=0.1 * s,
                   flare=0.0, phase=s)
        st.sheet(M, 't_cloth_red', nx=1, nz=6, t=0.025)
        M.box(cx + s * 0.385, 0, 6.38, 0.16, 0.05, 0.12, 't_timber_dark')
    M.collide(0, 0, 0, 1.0, 1.0, 1.6)


def banner_2(M):
    """A street banner frame: two lacquered posts on stone footings, a
    beam under a small tiled roof, and two long hanging sign banners."""
    X = 1.5
    for s in (-1, 1):
        M.box(s * X, 0, -0.3, 0.56, 0.56, 0.58, 't_stone')
        M.lathe(s * X, 0, [(0.22, 0), (0.22, 0.06), (0.16, 0.12)], 't_stone_grey', n=8, z=0.26, a0=TAU / 16)
        M.lathe(s * X, 0, [(0.1, 0), (0.095, 4.2)], 't_red', n=8, z=0.28)
        M.prism([(s * (X - 0.05), 3.15), (s * (X - 0.05), 3.38), (s * (X - 0.62), 3.92), (s * (X - 0.85), 3.92)], -0.05, 0.05,
                't_timber_dark')
    M.box(0, 0, 3.86, 2 * X + 0.6, 0.16, 0.2, 't_red')
    M.box(0, 0, 4.24, 2 * X + 0.9, 0.18, 0.22, 't_green_lac')
    with batch(M):
        for x in (-X, -0.5, 0.5, X):
            M.box(x, 0, 4.05, 0.18, 0.18, 0.2, 't_timber_dark')
    with M.at(0, 0, 4.42):
        with scaled(M, 0.5):
            T.roof(M, 'gable', 0, 0, 0, 8.4, 1.8, 0.8, over=0.55, t=0.24, res=0, ornament='simple')
    for s, m in ((-1, 't_cloth_indigo'), (1, 't_cloth_red')):
        c = Cloth(s * 0.72 - 0.36, s * 0.72 + 0.36, 3.92, 1.1, amp=0.02, waves=0.8, sway=0.04, phase=0.6 * s,
                  bottom=lambda u: -0.12 * (1 - abs(2 * u - 1)))
        c.sheet(M, m, v0=0.0, v1=1.0, nx=5, nz=6)
        c.sheet(M, 't_cloth_ochre', v0=0.9, v1=1.0, t=0.05, nx=5, nz=1)
        c.sheet(M, 't_cloth_ochre', v0=0.0, v1=0.06, t=0.05, nx=5, nz=1)
        c.glyphs(M, 0.5, 0.1, 0.86, 4, 0.42, 't_gild' if s < 0 else 't_cloth_white', t=0.06, r=random.Random(20 + s))
    M.collide(-X, 0, 0, 0.56, 0.56, 3.8)
    M.collide(X, 0, 0, 0.56, 0.56, 3.8)


def banner_3(M):
    """A wine-shop flag: a bamboo pole on a stone block with an arm flying a
    white flag (red border, a black character, zigzag hem), wine jars at its
    foot."""
    M.box(0, 0, -0.3, 0.72, 0.72, 0.52, 't_stone')
    prof = []
    z = 0.0
    for i in range(7):
        prof += [(0.075, z), (0.07, z + 0.92), (0.085, z + 0.97), (0.07, z + 1.02)]
        z += 1.02
    M.lathe(0, 0, prof[:-2] + [(0.06, z)], 't_timber_pale', n=8, z=0.18)
    zt = 0.18 + z
    M.lathe(0, 0, [(0.07, 0), (0.0, 0.25)], 't_timber_pale', n=8, z=zt - 0.02)
    za = 6.6
    with frame(M, 0, 0, za, roll=PI / 2):
        M.lathe(0, 0, [(0.05, -0.1), (0.045, 1.7)], 't_timber_pale', n=8)
    M.prism([(0.04, za - 0.8), (0.04, za - 0.55), (0.75, za + 0.02), (0.55, za + 0.02)], -0.03, 0.03, 't_timber_pale')
    c = Cloth(0.18, 1.55, za + 0.0, 4.55, amp=0.07, waves=1.3, sway=0.12, phase=0.2,
              bottom=lambda u: -0.16 * abs(math.sin(u * PI * 5)))
    c.sheet(M, 't_cloth_white', u0=0.07, u1=0.93, v0=0.07, v1=0.93, nx=7, nz=6)
    for u0, u1, v0, v1 in ((0, 1, 0, 0.08), (0, 1, 0.92, 1), (0, 0.08, 0.06, 0.94), (0.92, 1, 0.06, 0.94)):
        c.sheet(M, 't_cloth_red', u0=u0, u1=u1, v0=v0, v1=v1, t=0.05, nx=7 if u1 - u0 > 0.5 else 1,
                nz=1 if v1 - v0 < 0.5 else 6)
    for i in range(4):
        x, y, zz = c.P(0.07 + 0.29 * i, 0.0)
        M.box(x, 0, za - 0.06, 0.07, 0.11, 0.14, 't_iron')
    c.glyphs(M, 0.5, 0.25, 0.75, 1, 0.75, 't_black_lac', t=0.07, r=random.Random(31))
    tail = Cloth(1.47, 1.57, za + 0.0, 3.6, amp=0.05, waves=0.5, sway=0.2, phase=2.0)
    tail.sheet(M, 't_cloth_red', nx=1, nz=6, t=0.025)
    jar(M, 0.55, -0.22, 0.0, 1.0, 't_pottery', kind=0)
    jar(M, -0.48, 0.28, 0.0, 0.85, 't_glaze_amber', kind=0)
    jar(M, 0.12, -0.5, 0.0, 0.6, 't_black_lac', kind=1)
    M.collide(0, 0, 0, 1.6, 1.4, 1.2)


# ------------------------------------------------------------------ goods
def goods_0(M):
    """Crates on a pallet: a stack, a small box, silk bolts and a sack."""
    for x in (-1.0, 0.0, 1.0):
        M.box(x, 0, -0.02, 0.14, 1.7, 0.12, 't_timber_dark')
    M.box(0, 0, 0.09, 2.6, 1.7, 0.07, 't_timber', mt='t_timber')
    z0 = 0.15
    crate(M, -0.72, 0.18, z0, 0.88, 0.06)
    crate(M, 0.3, 0.25, z0, 0.8, -0.12)
    crate(M, -0.68, 0.2, z0 + 0.88, 0.7, -0.25)
    crate(M, 0.95, -0.4, z0, 0.55, 0.35, m='t_timber_pale')
    for i, (dx, dz, m) in enumerate(((-0.16, 0.0, 't_cloth_indigo'), (0.16, 0.0, 't_cloth_red'), (0.0, 0.27, 't_cloth_green'))):
        with frame(M, 0.3 + dx, 0.25, z0 + 0.8 + 0.13 + dz, roll=PI / 2):
            M.lathe(0, 0, [(0.15, -0.36), (0.15, 0.36)], m, n=8)
            M.lathe(0, 0, [(0.155, -0.18), (0.155, -0.13)], 't_cloth_ochre', n=8)
    sack(M, -0.2, -0.6, z0, 1.0, 't_felt')
    sack(M, 0.42, -0.62, z0, 0.8, 't_cloth_white')
    M.collide(0, 0, 0, 2.6, 1.7, 1.8)


def goods_1(M):
    """Casks and sacks on a straw mat: three standing casks, one on a cradle,
    a heap of grain sacks."""
    M.box(0, 0, -0.02, 2.8, 2.0, 0.05, 't_straw')
    cask(M, -0.85, 0.45, 0.02, 0.38, 0.95)
    cask(M, -0.08, 0.5, 0.02, 0.36, 0.9, m='t_timber_pale')
    cask(M, -0.55, -0.25, 0.02, 0.3, 0.75)
    for y in (0.05, 0.7):
        M.prism([(-0.42, 0.0), (0.42, 0.0), (0.42, 0.24), (0.24, 0.24), (0.0, 0.1), (-0.24, 0.24), (-0.42, 0.24)],
                y - 0.07, y + 0.07, 't_timber_dark', axis='x') if False else \
            M.prism([(0.4, 0.0), (1.24, 0.0), (1.24, 0.24), (1.06, 0.24), (0.82, 0.1), (0.58, 0.24), (0.4, 0.24)], y - 0.07,
                    y + 0.07, 't_timber_dark')
    with frame(M, 0.82, 0.38, 0.44, pitch=PI / 2):
        r, h = 0.36, 0.95
        M.lathe(0, 0, [(r * 0.82, -h / 2), (r * 0.95, -h * 0.28), (r, 0), (r * 0.95, h * 0.28), (r * 0.82, h / 2)],
                't_timber', n=12, mt='t_timber_dark', mb='t_timber_dark')
        for t in (-0.38, 0.0, 0.38):
            rr = r * (0.82 + 0.18 * math.cos(PI * t)) + 0.012
            M.lathe(0, 0, [(rr, t * h - 0.025), (rr, t * h + 0.025)], 't_iron', n=12)
    sack(M, 0.25, -0.55, 0.02, 1.0, 't_felt')
    sack(M, 0.85, -0.5, 0.02, 0.9, 't_cloth_white', sy=0.75)
    with frame(M, 0.5, -0.45, 0.62, pitch=-PI / 2 + 0.15, yaw=0.3):
        sack(M, 0, 0, -0.3, 0.85, 't_felt', sx=1.0, sy=0.7)
    sack(M, -0.12, -0.72, 0.02, 0.7, 't_straw', tie='t_cloth_red')
    M.collide(0, 0, 0, 2.6, 1.9, 1.1)


def goods_2(M):
    """Pottery for sale on a low plank stand: wine jars with tied cloth lids,
    slim glazed jars, lidded pots, a stack of bowls."""
    for x in (-1.0, 1.0):
        M.box(x, 0, -0.02, 0.16, 1.4, 0.14, 't_timber_dark')
    M.box(0, 0, 0.1, 2.4, 1.5, 0.08, 't_timber', mt='t_timber')
    z0 = 0.17
    jar(M, -0.75, 0.3, z0, 1.0, 't_pottery', kind=0)
    jar(M, 0.05, 0.35, z0, 0.92, 't_glaze_amber', kind=0, lid='t_cloth_indigo')
    jar(M, 0.82, 0.3, z0, 1.0, 't_glaze_green', kind=1)
    jar(M, -0.25, -0.38, z0, 0.72, 't_glaze_green', kind=2)
    jar(M, 0.45, -0.35, z0, 0.65, 't_black_lac', kind=1)
    jar(M, 0.95, -0.4, z0, 0.6, 't_pottery', kind=2)
    prof = []
    for i in range(5):
        zz = i * 0.07
        prof += [(0.1, zz), (0.2, zz + 0.04), (0.23, zz + 0.075)]
    M.lathe(-0.85, -0.4, [(0.09, 0)] + prof + [(0.0, 0.36)], 't_cloth_white', n=12, z=z0 - 0.01)
    jar(M, -1.45, 0.25, 0.0, 1.05, 't_pottery', kind=0)
    jar(M, 1.45, -0.2, 0.0, 0.8, 't_glaze_amber', kind=2)
    M.collide(0, 0, 0, 3.2, 1.5, 1.1)


def wheel(M, R=0.62, spokes=10, seg=16, w=0.09):
    """A spoked cart wheel in the xy plane of the current frame (axle along z)."""
    M.lathe(0, 0, [(0.1, -0.14), (0.12, -0.05), (0.12, 0.05), (0.1, 0.14)], 't_timber_dark', n=10)
    rc = R - w / 2
    sl = 2 * rc * math.sin(PI / seg) + 0.05
    with batch(M):
        for i in range(0, seg, 2):
            a = TAU * (i + 0.5) / seg
            M.box(rc * math.cos(a), rc * math.sin(a), -0.045, w, sl, 0.09, 't_timber', yaw=a)
    with batch(M):
        for i in range(1, seg, 2):
            a = TAU * (i + 0.5) / seg
            M.box(rc * math.cos(a), rc * math.sin(a), -0.04, w + 0.01, sl, 0.08, 't_timber', yaw=a)
    with batch(M):
        for i in range(0, seg, 4):
            a = TAU * (i + 0.5) / seg
            M.box((R + 0.004) * math.cos(a), (R + 0.004) * math.sin(a), -0.05, 0.03, 0.08, 0.1, 't_iron', yaw=a)
    for i in range(spokes):
        a = TAU * i / spokes
        M.box((rc - 0.02) / 2 + 0.05, 0, -0.025, rc - 0.06, 0.045, 0.05, 't_timber_dark', yaw=0) if False else None
    with batch(M):
        for i in range(0, spokes, 2):
            a = TAU * i / spokes
            with M.at(0, 0, 0, a):
                M.box((rc + 0.1) / 2, 0, -0.025, rc - 0.12, 0.045, 0.05, 't_timber_dark')
    with batch(M):
        for i in range(1, spokes, 2):
            a = TAU * i / spokes
            with M.at(0, 0, 0, a):
                M.box((rc + 0.1) / 2, 0, -0.02, rc - 0.12, 0.04, 0.04, 't_timber_dark')


def goods_3(M):
    """A two-wheeled handcart resting on its shafts, loaded with sacks, a
    crate and a jar under a rope."""
    R = 0.62
    ya = 0.25
    for s in (-1, 1):
        with frame(M, s * 0.86, ya, R, roll=PI / 2):
            wheel(M, R)
    with frame(M, 0, ya, R, roll=PI / 2):
        M.lathe(0, 0, [(0.05, -0.92), (0.05, 0.92)], 't_iron', n=8)
    tilt = math.atan2(R + 0.02, 2.55)
    with frame(M, 0, ya, R, pitch=tilt):
        M.box(0, -0.15, 0.02, 1.36, 2.0, 0.08, 't_timber')
        for s in (-1, 1):
            M.box(s * 0.52, -0.6, -0.08, 0.1, 3.2, 0.11, 't_timber_dark')
            M.box(s * 0.52, -2.18, -0.06, 0.09, 0.12, 0.07, 't_iron')
        with batch(M):
            for s in (-1, 1):
                for yy in (-0.95, -0.35, 0.25, 0.75):
                    M.box(s * 0.65, yy, 0.08, 0.07, 0.07, 0.42, 't_timber_dark')
        for s in (-1, 1):
            M.box(s * 0.65, -0.15, 0.46, 0.08, 1.96, 0.07, 't_timber_dark')
            M.box(s * 0.65, -0.15, 0.25, 0.04, 1.9, 0.12, 't_timber')
        M.box(0, -1.13, 0.08, 1.36, 0.06, 0.3, 't_timber')
        M.box(0, -0.96, -0.16, 1.2, 0.09, 0.1, 't_timber_dark')
        crate(M, -0.28, 0.45, 0.1, 0.6, 0.1, m='t_timber_pale')
        with frame(M, 0.25, 0.35, 0.36, pitch=PI / 2, yaw=0.15):
            sack(M, 0, 0, -0.32, 0.9, 't_felt', sx=1.0, sy=0.7)
        with frame(M, -0.15, -0.5, 0.33, pitch=PI / 2, yaw=PI / 2 + 0.1):
            sack(M, 0, 0, -0.32, 0.85, 't_cloth_white', sx=1.0, sy=0.7)
        jar(M, 0.33, -0.55, 0.08, 0.62, 't_glaze_green', kind=1)
        M.box(0, -0.3, 0.42, 1.34, 0.05, 0.04, 't_straw', yaw=0.0)
    M.box(0, -2.12, -0.02, 1.3, 0.14, 0.06, 't_timber_dark') if False else None
    M.collide(0, -0.55, 0, 1.9, 3.3, 1.3)


# ------------------------------------------------------------------ wells
def bucket(M, x, y, z, s=1.0, rope=0.0):
    M.lathe(x, y, [(0.15 * s, 0), (0.19 * s, 0.3 * s)], 't_timber', n=10, z=z, mt='t_water')
    for t in (0.06, 0.22):
        M.lathe(x, y, [(0.16 * s + 0.04 * t / 0.3 + 0.01, 0), (0.16 * s + 0.04 * t / 0.3 + 0.01, 0.035)], 't_iron', n=10,
                z=z + t * s)
    M.box(x, y, z + 0.27 * s, 0.4 * s, 0.03, 0.03, 't_iron')
    for sx in (-1, 1):
        M.box(x + sx * 0.19 * s, y, z + 0.2 * s, 0.03, 0.03, 0.1 * s, 't_iron')
    if rope:
        M.box(x, y, z + 0.28 * s, 0.025, 0.025, rope, 't_straw')


def well_0(M):
    """A round stone well with a lotus-moulded curb and an open windlass:
    two posts, a rope drum with a crank, a bucket over the shaft."""
    M.lathe(0, 0, [(0.92, 0), (0.95, 0.08), (0.86, 0.16), (0.8, 0.5), (0.86, 0.6), (0.86, 0.72), (0.8, 0.76)],
            't_stone_grey', n=18, z=-0.2, lobes=0)
    M.lathe(0, 0, [(0.84, 0), (0.88, 0.06), (0.62, 0.1)], 't_stone', n=18, z=0.54)
    M.cyl(0, 0, -1.2, 0.5, 2.2, 't_stone_grey', n=14, k='cut')
    M.cyl(0, 0, -0.42, 0.53, 0.06, 't_water', n=14, k='ins')
    for s in (-1, 1):
        M.box(s * 0.68, 0, 0.3, 0.14, 0.2, 1.55, 't_timber_dark')
        M.box(s * 0.68, 0, 0.3, 0.22, 0.28, 0.12, 't_iron')
        M.prism([(s * 0.62, 0.45), (s * 0.62, 0.62), (s * 0.84, 0.62)], -0.06, 0.06, 't_timber_dark') if False else None
    M.box(0, 0, 1.78, 1.62, 0.18, 0.12, 't_timber_dark')
    with frame(M, 0, 0, 1.45, roll=PI / 2):
        M.lathe(0, 0, [(0.05, -0.8), (0.05, 0.8)], 't_timber_dark', n=8)
        M.lathe(0, 0, [(0.14, -0.4), (0.15, -0.36), (0.13, 0.0), (0.15, 0.36), (0.14, 0.4)], 't_straw', n=10)
        M.lathe(0, 0, [(0.16, -0.46), (0.16, -0.4)], 't_timber', n=10)
        M.lathe(0, 0, [(0.16, 0.4), (0.16, 0.46)], 't_timber', n=10)
    M.box(0.86, -0.15, 1.42, 0.06, 0.36, 0.06, 't_iron')
    M.box(0.86, -0.32, 1.12, 0.06, 0.06, 0.36, 't_iron')
    M.box(0.95, -0.32, 1.1, 0.16, 0.05, 0.05, 't_timber_dark')
    M.box(0.12, -0.13, 0.62, 0.025, 0.025, 0.85, 't_straw')
    bucket(M, 0.12, -0.13, 0.4, 0.9)
    bucket(M, -0.6, -0.62, 0.66, 0.85)
    M.collide(0, 0, 0, 1.8, 1.8, 1.0)


def well_1(M):
    """A square stone well under a little hip-roofed pavilion on four red
    columns, with a pulley beam and a bucket."""
    M.box(0, 0, -0.3, 2.9, 2.9, 0.45, 't_stone', mt='t_paving')
    M.box(0, 0, 0.0, 1.5, 1.5, 0.72, 't_brick_grey')
    M.box(0, 0, 0.68, 1.66, 1.66, 0.12, 't_stone')
    M.box(0, 0, -1.2, 1.0, 1.0, 2.3, 't_stone_grey', k='cut')
    M.box(0, 0, -0.42, 1.04, 1.04, 0.06, 't_water', k='ins')
    C = 1.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            T.column(M, sx * C, sy * C, 0.15, 2.35, r=0.1, n=8)
    with M.side(2 * C, 2 * C, 0):
        pass
    for s in (0, 1, 2, 3):
        with M.side(2 * C, 2 * C, s):
            M.box(0, 0, 2.26, 2 * C + 0.24, 0.16, 0.22, 't_red')
            M.box(0, 0.0, 2.46, 2 * C + 0.3, 0.2, 0.1, 't_green_lac')
            M.box(0, -0.06, 1.98, 1.7, 0.08, 0.12, 't_timber_dark')
            with batch(M):
                for x in (-0.6, 0.0, 0.6):
                    M.box(x, -0.04, 2.04, 0.06, 0.06, 0.24, 't_timber_dark')
    M.box(0, 0, 2.08, 2 * C, 0.16, 0.18, 't_timber_dark')
    with frame(M, 0, 0, 1.92, roll=PI / 2):
        M.lathe(0, 0, [(0.13, -0.05), (0.13, 0.05)], 't_timber', n=10)
    M.box(0, 0, 1.86, 0.06, 0.14, 0.25, 't_iron')
    with M.at(0, 0, 2.55):
        with scaled(M, 0.5):
            T.roof(M, 'xieshan', 0, 0, 0, 6.6, 6.6, 2.3, over=1.1, t=0.26, res=0, ornament='chiwei')
    M.box(0.08, 0, 0.6, 0.025, 0.025, 1.25, 't_straw')
    bucket(M, 0.08, 0, 0.35, 0.95)
    bucket(M, 1.0, -0.9, 0.15, 0.85)
    M.collide(0, 0, 0, 1.7, 1.7, 1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            M.collide(sx * C, sy * C, 0, 0.3, 0.3, 2.4)


def well_2(M):
    """An octagonal plaza well with a carved curb, a gabled two-post
    windlass shed with bracket blocks, a stone horse trough beside it."""
    M.lathe(0, 0, [(1.2, 0), (1.2, 0.1), (1.12, 0.14)], 't_stone', n=8, z=-0.2, a0=TAU / 16)
    M.lathe(0, 0, [(0.9, 0), (0.95, 0.06), (0.84, 0.14), (0.84, 0.56), (0.92, 0.62), (0.92, 0.74), (0.86, 0.78)],
            't_stone', n=8, z=-0.06, a0=TAU / 16)
    with batch(M):
        for i in range(8):
            a = TAU * i / 8 + TAU / 16 + TAU / 16
            r = 0.84 * math.cos(PI / 8)
            M.box(r * math.cos(a), r * math.sin(a), 0.2, 0.08, 0.42, 0.26, 't_stone_grey', yaw=a)
    M.cyl(0, 0, -1.2, 0.55, 2.3, 't_stone_grey', n=12, k='cut')
    M.cyl(0, 0, -0.45, 0.58, 0.06, 't_water', n=12, k='ins')
    X = 1.12
    for s in (-1, 1):
        M.box(s * X, 0, -0.1, 0.5, 0.5, 0.3, 't_stone')
        M.box(s * X, 0, 0.1, 0.2, 0.2, 2.6, 't_red')
        M.box(s * X, 0, 2.6, 0.3, 0.3, 0.16, 't_timber_dark')
        M.prism([(s * (X - 0.08), 1.9), (s * (X - 0.08), 2.1), (s * (X - 0.5), 2.62), (s * (X - 0.7), 2.62)], -0.05, 0.05,
                't_timber_dark')
    M.box(0, 0, 2.62, 2 * X + 0.6, 0.16, 0.22, 't_red')
    M.box(0, 0, 2.82, 2 * X + 0.4, 0.3, 0.12, 't_green_lac')
    with batch(M):
        for x in (-0.6, 0.0, 0.6):
            M.box(x, 0, 2.9, 0.24, 0.24, 0.14, 't_timber_dark')
    with M.at(0, 0, 3.02):
        with scaled(M, 0.5):
            T.roof(M, 'gable', 0, 0, 0, 6.2, 3.6, 1.3, over=0.7, t=0.26, res=0, ornament='chiwei')
    with frame(M, 0, 0, 1.55, roll=PI / 2):
        M.lathe(0, 0, [(0.05, -1.0), (0.05, 1.0)], 't_timber_dark', n=8)
        M.lathe(0, 0, [(0.13, -0.35), (0.15, -0.3), (0.13, 0.0), (0.15, 0.3), (0.13, 0.35)], 't_straw', n=10)
        for zz in (-0.41, 0.35):
            M.lathe(0, 0, [(0.17, zz), (0.17, zz + 0.06)], 't_timber', n=10)
    M.box(X + 0.18, -0.15, 1.52, 0.06, 0.36, 0.06, 't_iron')
    M.box(X + 0.18, -0.32, 1.2, 0.06, 0.06, 0.38, 't_iron')
    M.box(-0.1, -0.13, 0.75, 0.025, 0.025, 0.74, 't_straw')
    bucket(M, -0.1, -0.13, 0.5, 0.9)
    # the trough, against the curb's back
    with M.at(0, 1.55, 0):
        M.box(0, 0, -0.1, 1.9, 0.62, 0.62, 't_stone_grey')
        M.box(0, 0, 0.2, 1.65, 0.4, 0.6, 't_stone_grey', k='cut')
        M.box(0, 0, 0.34, 1.68, 0.43, 0.05, 't_water', k='ins')
    M.collide(0, 0, 0, 1.9, 1.9, 1.0)
    M.collide(0, 1.55, 0, 1.9, 0.62, 0.8)
    for s in (-1, 1):
        M.collide(s * X, 0, 0, 0.5, 0.5, 2.6)


# ------------------------------------------------------------------ canal
QL, QD, QF = 10.0, 2.6, -4.6           # quay length, depth to the water face, foot


def _face_y(z):
    """The water face's y at height z (a slight batter: 2.6 at the top, 2.8 at the foot)."""
    return QD + 0.2 * (-0.3 - z) / (-0.3 - QF)


def quay(M, stairs=False):
    """A canal quay segment (see the module notes)."""
    G, S = 't_stone_grey', 't_stone'
    # body, deck, edge
    M.prism([(-0.1, QF), (QD + 0.2, QF), (QD, -0.3), (-0.1, -0.3)], -QL / 2, QL / 2, G, axis='x')
    M.box(0, QD / 2 - 0.05, -0.35, QL, QD + 0.1, 0.39, 't_paving', mt='t_paving')
    M.box(0, QD - 0.2, -0.42, QL, 0.56, 0.5, S)                         # coping, 8 cm proud of the face, 4 cm over the deck
    with batch(M):                                                       # string courses
        for zc in (-1.25, -2.25):
            M.prism([(QD - 0.2, zc), (_face_y(zc) + 0.05, zc), (_face_y(zc + 0.14) + 0.05, zc + 0.14), (QD - 0.2, zc + 0.14)],
                    -QL / 2, QL / 2, G, axis='x')
    with batch(M):                                                       # corbels under the coping
        for i in range(16):
            x = -QL / 2 + 0.45 + i * 0.6
            if x > QL / 2 - 0.8:
                break
            M.box(x, QD + 0.02, -0.62, 0.18, 0.16, 0.22, S)
    # the +x end: joint slab, pier, pilaster (cover the next segment's first 0.7 m)
    M.box(QL / 2 - 0.36, QD / 2 - 0.05, -0.2, 0.74, QD + 0.14, 0.27, 't_paving')
    M.prism([(QD - 0.3, QF), (QD + 0.28, QF), (QD + 0.12, -0.32), (QD - 0.3, -0.32)], QL / 2 - 0.72, QL / 2 + 0.02, S,
            axis='x')
    # parapet
    yb = QD - 0.25
    if stairs:
        segs = [(-QL / 2, -3.4), (3.3, QL / 2 - 0.36)]
    else:
        segs = [(-QL / 2, QL / 2 - 0.36)]
    for a, b in segs:
        stone_balustrade(M, a, b, yb, 0.04, h=1.0, step=1.55, ends=(a > -QL / 2 + 0.1, False))
    M.box(QL / 2 - 0.36, yb, -0.32, 0.76, 0.84, 1.36, S)                 # end pier
    M.box(QL / 2 - 0.36, yb, 1.0, 0.86, 0.94, 0.12, S)
    M.lathe(QL / 2 - 0.36, yb, [(0.3, 0), (0.32, 0.06), (0.2, 0.14), (0.26, 0.3), (0.2, 0.42), (0.08, 0.52), (0.0, 0.56)],
            S, n=8, z=1.1, a0=TAU / 16)
    # a carved beast-head spout on the face
    xs = -1.6 if stairs else 1.2
    with M.at(xs, _face_y(-1.0) - 0.05, 0):
        M.prism([(0.0, -1.25), (0.32, -1.15), (0.46, -0.98), (0.4, -0.88), (0.22, -0.86), (0.18, -0.7), (0.0, -0.66)],
                -0.18, 0.18, S, axis='x')
        M.box(0, 0.38, -0.96, 0.14, 0.12, 0.07, 't_dark') if False else None
    if not stairs:
        M.lathe(-2.6, 1.7, [(0.17, 0), (0.17, 0.32), (0.21, 0.4), (0.12, 0.5), (0.0, 0.55)], S, n=8, z=0.0)
        for x in (-3.3, 3.2):
            with frame(M, x, _face_y(-1.6) + 0.02, -1.6, pitch=PI / 2):
                M.lathe(0, 0, [(0.17, -0.03), (0.17, 0.03)], 't_iron', n=10)
                M.cyl(0, 0, -0.03, 0.11, 0.07, G, n=8, k='cut')
    else:
        _water_stairs(M)
    M.collide(0, QD / 2, -1.0, QL, QD, 1.0)
    if stairs:
        M.collide(-4.2, QD - 0.25, 0, 1.6, 0.6, 1.8)
        M.collide(4.15, QD - 0.25, 0, 1.7, 0.6, 1.8)
        M.collide(-0.05, 1.95, 0, 6.9, 1.4, 1.8)
    else:
        M.collide(0, QD - 0.25, 0, QL, 0.6, 1.8)


def _water_stairs(M):
    """A flight cut into the quay, down along +x from the walk to a landing
    just above the water (z = -2.8), railed on its landward side, a gate at
    its head."""
    x0, x1, y0 = -3.4, 3.3, 1.4
    n, rise, run = 14, 0.19, 0.32
    pts = [(x0, 1.6)]
    z = 0.04
    x = x0
    for i in range(n):
        z -= rise
        pts += [(x, z)]
        x += run
        pts += [(x, z)]
    zl = z
    pts += [(x1, zl), (x1, 1.6)]
    pts = [pts[0]] + pts[1:]
    M.prism([(p[0], p[1]) for p in pts], y0, QD + 0.5, 't_stone', k='cut')
    # side wall of the flight on the landward side, a nosing on the landing
    stone_balustrade(M, x0 + 0.12, x1, y0 - 0.12, 0.04, h=1.0, step=1.35, ends=(True, True))
    with M.at(x1 - 0.02, 0, 0, PI / 2):
        stone_balustrade(M, y0 - 0.12, QD - 0.25, 0.0, 0.04, h=1.0, step=1.2, ends=(False, False), curb=True)
    M.box(-3.4 + 0.06, QD - 0.25, -0.1, 0.36, 0.36, 1.42, 't_stone')       # parapet's end post at the stair head
    M.lathe(-3.4 + 0.06, QD - 0.25, [(0.2, 0), (0.21, 0.05), (0.13, 0.1), (0.18, 0.2), (0.14, 0.3), (0.0, 0.42)],
            't_stone', n=8, z=1.3, a0=TAU / 16)
    # the gate between the end post and the rail's first post
    ga, gb = -3.4 + 0.24, -3.4 + 0.24
    y_a, y_b = y0 - 0.12 + 0.13, QD - 0.25 - 0.18
    with M.at(-3.4 + 0.1, 0, 0, PI / 2):
        for k, (a, b) in enumerate(((y_a, (y_a + y_b) / 2 - 0.02), ((y_a + y_b) / 2 + 0.02, y_b))):
            c = (a + b) / 2
            w = b - a
            M.box(c, 0, 0.12, w, 0.06, 0.06, 't_red')
            M.box(c, 0, 0.92, w, 0.06, 0.06, 't_red')
            with batch(M):
                for f in (0.0, 0.33, 0.67, 1.0):
                    M.box(a + 0.03 + (w - 0.06) * f, 0, 0.16, 0.05, 0.05, 0.74, 't_red')
    # landing: mooring post
    M.lathe(x1 - 0.5, QD - 0.45, [(0.12, 0), (0.12, 0.5), (0.15, 0.56), (0.0, 0.66)], 't_stone_grey', n=8, z=zl - 0.04)


def canal_0(M):
    quay(M, stairs=False)


def canal_1(M):
    quay(M, stairs=True)


def bridge_0(M):
    """An arched stone bridge: a flat deck (z = 0) over a segmental arch of
    dressed voussoirs with beast-head keystones, corbelled deck edges, and
    carved balustrades with tall lotus-bud end posts and drum-stone ends."""
    G, S = 't_stone_grey', 't_stone'
    HL, HW = 10.0, 3.3                       # half length, half width of the body
    a, zs, rise = 4.95, -2.55, 1.75          # arch half span, springing, rise

    def arch_pts(k, off=0.0, rev=False):
        ps = []
        for i in range(k + 1):
            t = PI * i / k
            ps.append((-(a + off) * math.cos(t), zs + (rise + off) * math.sin(t)))
        return ps[::-1] if rev else ps
    body = [(-HL, -0.12), (-HL, QF), (-a, QF), (-a, zs)] + arch_pts(16)[1:-1] + [(a, zs), (a, QF), (HL, QF), (HL, -0.12)]
    M.prism(body[::-1], -HW, HW, G, axis='x')
    # voussoir ring, 10 cm proud each side, dipping 3 cm below the soffit
    ring = [(p[0], p[1]) for p in arch_pts(16, -0.03)] + [(p[0], p[1]) for p in arch_pts(16, 0.5, rev=True)]
    M.prism([(y, z) for y, z in ring][::-1], -HW - 0.1, HW + 0.1, S, axis='x')
    with batch(M):                                                    # voussoir joints, raised
        for i in range(1, 16):
            if i == 8:
                continue
            t = PI * i / 16
            c = Vector((-(a + 0.25) * math.cos(t), zs + (rise + 0.25) * math.sin(t)))
            nrm = Vector((-(rise + 0.25) * math.cos(t) * (a + 0.25), (a + 0.25) * math.sin(t) * (rise + 0.25)))
            ang = math.atan2(nrm.y, nrm.x)
            for s in (-1, 1):
                with frame(M, s * (HW + 0.12), c.x, c.y, pitch=ang - PI / 2):
                    M.box(0, 0, -0.27, 0.05, 0.06, 0.56, G)
    for s in (-1, 1):                                                 # keystones with beast heads
        with M.at(s * (HW + 0.06), 0, 0, -s * PI / 2):
            M.box(0, -0.02, zs + rise - 0.08, 0.62, 0.36, 0.9, S)
            M.prism([(0.0, zs + rise + 0.05), (0.26, zs + rise + 0.12), (0.34, zs + rise + 0.3), (0.26, zs + rise + 0.42),
                     (0.12, zs + rise + 0.5), (0.0, zs + rise + 0.62)], -0.16, 0.16, S, axis='x') if False else None
        with M.at(s * (HW + 0.06), 0, 0, PI / 2 if s > 0 else -PI / 2):
            pass
        with frame(M, s * (HW + 0.2), 0, zs + rise + 0.25, yaw=-s * PI / 2):
            M.prism([(-0.05, -0.2), (0.12, -0.16), (0.26, -0.06), (0.3, 0.08), (0.2, 0.2), (0.06, 0.24), (-0.05, 0.22)],
                    -0.17, 0.17, S, axis='x', mt=S)
            M.box(0, 0.22, -0.02, 0.26, 0.1, 0.08, 't_dark')
    # string course and the deck slab with corbels under its lip
    for s in (-1, 1):
        M.box(s * (HW + 0.04), 0, -0.62, 0.2, 2 * HL, 0.2, S)
    M.box(0, 0, -0.34, 7.1, 2 * HL, 0.34, 't_paving', mt='t_paving')
    with batch(M):
        for s in (-1, 1):
            for i in range(32):
                y = -HL + 0.35 + i * 0.62
                if y > HL - 0.3:
                    break
                M.box(s * (HW + 0.13), y, -0.48, 0.2, 0.18, 0.16, S)
    # end abutment pilasters (cover the body's corners at the banks)
    for sy in (-1, 1):
        for s in (-1, 1):
            M.box(s * (HW + 0.06), sy * (HL - 0.35), QF, 0.3, 0.7, -QF - 0.6, S)
    # balustrades
    for s in (-1, 1):
        with M.at(s * HW, 0, 0, PI / 2):
            stone_balustrade(M, -HL + 0.75, HL - 0.75, 0.0, 0.0, h=1.0, step=1.55, tall_ends=True)
        for sy in (-1, 1):                                            # drum stones at the ends
            with M.at(s * HW, sy * (HL - 0.38), 0):
                M.box(0, 0, -0.05, 0.36, 0.62, 0.32, S)
                with M.at(0, 0, 0, 0 if sy > 0 else PI):
                    M.prism([(-0.3, 0.2), (0.24, 0.2), (0.28, 0.32), (0.22, 0.52), (0.06, 0.66), (-0.12, 0.7),
                             (-0.3, 0.7)], -0.14, 0.14, S, axis='x') if False else \
                        M.prism([(-0.36, 0.24), (0.3, 0.24), (0.28, 0.42), (0.18, 0.6), (0.0, 0.7), (-0.2, 0.74), (-0.36, 0.74)],
                                -0.14, 0.14, S, axis='x')
                    M.lathe(0, 0.02, [(0.0, -0.21), (0.18, -0.19), (0.21, 0.0), (0.18, 0.19), (0.0, 0.21)], S, n=10,
                            z=0.46) if False else None
    # colliders: the old bridge's
    for s in (-1, 1):
        M.collide(s * HW, 0, 0, 0.35, 19.0, 1.3)
    M.collide(0, 0, -1.0, 7.0, 20.0, 1.0)


bridge_0.ao = 1024
canal_0.ao = canal_1.ao = 1024


# ------------------------------------------------------------------ plants
def plant_0(M):
    """A courtyard pine trained like a bonsai, in a hexagonal green-glazed
    pot on a carved stone stand."""
    M.lathe(0, 0, [(0.62, 0), (0.64, 0.06), (0.56, 0.12), (0.5, 0.3), (0.58, 0.34), (0.58, 0.4)], 't_stone', n=6, z=-0.2,
            a0=PI / 6, mt='t_stone')
    with batch(M):
        for i in range(6):
            a = PI / 6 + i * PI / 3 + PI / 6
            r = 0.5 * math.cos(PI / 6)
            M.box(r * math.cos(a), r * math.sin(a), -0.02, 0.06, 0.22, 0.2, 't_stone_grey', yaw=a)
    M.lathe(0, 0, [(0.36, 0), (0.46, 0.1), (0.56, 0.48), (0.62, 0.56), (0.62, 0.62), (0.55, 0.62)], 't_glaze_green', n=6,
            z=0.18, a0=PI / 6, mt='earth')
    M.lathe(0, 0, [(0.4, 0), (0.4, 0.04)], 't_gild', n=6, z=0.62, a0=PI / 6)
    pts = [(0.0, 0.0, 0.7), (0.12, 0.05, 1.05), (0.02, -0.05, 1.35), (-0.18, 0.02, 1.6), (-0.12, 0.08, 1.9), (0.05, 0.0, 2.15)]
    for i in range(len(pts) - 1):
        limb(M, pts[i], pts[i + 1], 0.12 - 0.017 * i, 0.12 - 0.017 * (i + 1), 'bark', n=7)
    brs = [((0.02, -0.05, 1.35), (0.55, -0.1, 1.5), 0.06), ((-0.18, 0.02, 1.6), (-0.7, 0.1, 1.72), 0.05),
           ((-0.12, 0.08, 1.9), (0.35, 0.25, 2.05), 0.04)]
    for p0, p1, r in brs:
        limb(M, p0, p1, r, r * 0.6, 'bark', n=6)
    for (x, y, z, r) in ((0.62, -0.1, 1.55, 0.42), (-0.78, 0.1, 1.78, 0.4), (0.4, 0.26, 2.1, 0.36), (0.05, 0.0, 2.28, 0.44),
                         (-0.15, 0.1, 1.98, 0.28)):
        pad(M, x, y, z, r, 'foliage_d')
    M.collide(0, 0, 0, 1.2, 1.2, 1.0)


def plant_1(M):
    """A flowering tree in a raised grey-brick planter with a stone coping."""
    M.box(0, 0, -0.2, 2.2, 2.2, 0.7, 't_brick_grey')
    M.box(0, 0, 0.42, 2.36, 2.36, 0.12, 't_stone')
    M.box(0, 0, 0.3, 1.9, 1.9, 0.4, 't_stone', k='cut')
    M.box(0, 0, 0.36, 1.94, 1.94, 0.05, 'earth', k='ins')
    pts = [(0.0, 0.0, 0.2), (0.08, 0.04, 1.3), (-0.05, 0.0, 2.2), (0.0, -0.06, 2.9)]
    for i in range(len(pts) - 1):
        limb(M, pts[i], pts[i + 1], 0.17 - 0.035 * i, 0.17 - 0.035 * (i + 1), 'bark', n=7)
    brs = [((0.08, 0.04, 1.4), (0.9, 0.3, 2.6), 0.08), ((-0.04, 0.0, 1.9), (-0.85, -0.25, 2.85), 0.07),
           ((-0.05, 0.0, 2.3), (0.2, 0.75, 3.2), 0.06), ((0.0, -0.05, 2.5), (0.15, -0.8, 3.3), 0.05)]
    for p0, p1, r in brs:
        limb(M, p0, p1, r, r * 0.55, 'bark', n=6)
    r = random.Random(4)
    for (x, y, z, s, m) in ((0.95, 0.35, 2.85, 0.8, 'foliage'), (-0.95, -0.25, 3.05, 0.85, 'foliage'),
                            (0.2, 0.85, 3.35, 0.75, 'foliage_d'), (0.2, -0.85, 3.45, 0.7, 'foliage'),
                            (0.0, 0.0, 3.4, 0.95, 'foliage_d'), (0.45, 0.0, 3.9, 0.6, 'foliage')):
        blob(M, x, y, z, s, m, sq=0.72, n=8)
    with batch(M):
        for (x, y, z) in ((1.45, 0.4, 2.95), (-1.5, -0.2, 3.2), (0.3, 1.3, 3.4), (0.35, -1.25, 3.5), (0.6, 0.5, 4.15),
                          (-0.6, 0.55, 3.75), (-0.4, -0.7, 3.85), (0.95, -0.55, 3.2)):
            M.lathe(x, y, [(0.0, -0.1), (0.1, -0.05), (0.12, 0.02), (0.0, 0.1)], 't_cloth_white' if x > 0 else 't_plaster_rose',
                    n=5, z=z)
    M.collide(0, 0, 0, 2.36, 2.36, 0.6)
    M.collide(0, 0, 0, 0.4, 0.4, 2.5)


BUILDERS = {
    'lamp_0': lamp_0, 'lamp_1': lamp_1, 'lamp_2': lamp_2,
    'banner_0': banner_0, 'banner_1': banner_1, 'banner_2': banner_2, 'banner_3': banner_3,
    'goods_0': goods_0, 'goods_1': goods_1, 'goods_2': goods_2, 'goods_3': goods_3,
    'well_0': well_0, 'well_1': well_1, 'well_2': well_2,
    'canal_0': canal_0, 'canal_1': canal_1, 'bridge_0': bridge_0,
    'plant_0': plant_0, 'plant_1': plant_1,
}


def plan():
    return {k: (f, ()) for k, f in BUILDERS.items()}
