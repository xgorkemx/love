"""Dunhuang shops (agent C): the four named shops, rows of joined shopfronts,
market stalls and two inns.

    shop_weapon shop_tailor shop_herb shop_jewel   the old named shops' plans:
        an 11 x 8 m two-storey shop on an 11.8 x 8.8 m platform (top 0.35),
        open front (-y) between red columns, a pent roof all round the ground
        floor (eaves 13.4 x 10.4, as before), an upper storey under a
        hip-and-gable roof.  Each is told apart by its goods: weapon racks,
        bolts of cloth and robes, a medicine-drawer wall and jars, jewellery
        cases and curio shelves; and by a hanging emblem sign.
    shoprow_0..3   3-5 joined shopfronts, 22 x 6 m (the old shop_row's block),
        open counters, awnings, signboards and hanging emblem signs.
    stall_0..5     market stalls, 3.6 x 1.8 m counters (the old stall's
        collider); the stall keeper stands 1.55 m behind the centre (+y), so
        that spot is left free.
    inn_0..1       two-storey inns with a balcony and lanterns; the body's
        front stays behind y = -5.6 (a stall keeper stands just in front of
        the old inn).

Front is -y (citylib); every part overlaps what carries it.
"""
import math, random
from contextlib import contextmanager
import tang as T

TAU = 2 * math.pi
PH = 0.35                      # the shops' platform height
OFF = set()                    # parts left out (tri tests)


# ================================================================== goods
def octagon(cx, cz, r, n=8, a0=None):
    a0 = math.pi / n if a0 is None else a0
    return [(cx + r * math.cos(a0 + TAU * i / n), cz + r * math.sin(a0 + TAU * i / n)) for i in range(n)]


def sword(M, x, y, z, L=0.95, blade='t_steel', grip='t_leather', guard='t_bronze'):
    """A sword standing point-up, its pommel at z (blade flat across x)."""
    M.box(x, y, z, 0.07, 0.07, 0.07, guard)
    M.box(x, y, z + 0.05, 0.045, 0.045, 0.24, grip)
    M.box(x, y, z + 0.27, 0.22, 0.08, 0.05, guard)
    M.box(x, y, z + 0.3, 0.07, 0.03, L * 0.82, blade)
    M.frustum(x, y, z + 0.3 + L * 0.82 - 0.01, 0.07, 0.03, 0.0, 0.0, L * 0.16, blade)


def sword_flat(M, x, y, z, L=0.95, yaw=0.0, blade='t_steel', grip='t_leather', guard='t_bronze'):
    """A sword lying on a surface at z, along x (turned by yaw)."""
    with M.at(x, y, z - 0.01, yaw):
        M.box(-L / 2 + 0.14, 0, 0, 0.26, 0.045, 0.045, grip)
        M.box(-L / 2 + 0.28, 0, 0, 0.05, 0.2, 0.07, guard)
        M.box(0.13, 0, 0.0, L - 0.3, 0.07, 0.03, blade)
        M.box(-L / 2 + 0.02, 0, 0, 0.06, 0.06, 0.06, guard)


def polearm(M, x, y, z, L=2.6, kind='spear', head='t_steel', shaft='t_timber_dark', tassel='t_cloth_red'):
    """A spear ('spear'), halberd ('ji') or glaive ('dao') standing on z."""
    M.cyl(x, y, z, 0.028, L, shaft, n=6)
    top = z + L
    if kind == 'spear':
        M.frustum(x, y, top - 0.03, 0.08, 0.035, 0.0, 0.0, 0.34, head)
        M.box(x, y, top - 0.16, 0.1, 0.1, 0.12, tassel)
    elif kind == 'ji':
        M.frustum(x, y, top - 0.03, 0.07, 0.03, 0.0, 0.0, 0.3, head)
        with M.at(x, y, top - 0.32):
            M.prism([(-0.01, 0.0), (0.3, 0.06), (0.36, 0.16), (0.2, 0.14), (-0.01, 0.12)], -0.015, 0.015, head)
        M.box(x, y, top - 0.5, 0.1, 0.1, 0.12, tassel)
    else:                                   # a long curved blade
        with M.at(x, y, top - 0.05):
            M.prism([(-0.03, 0.0), (0.06, 0.0), (0.13, 0.3), (0.09, 0.6), (-0.02, 0.78), (0.0, 0.4)], -0.018, 0.018,
                    head)
        M.box(x, y, top - 0.16, 0.12, 0.08, 0.1, 't_bronze')


def shield(M, x, z, r=0.38, m='t_red', boss='t_bronze', n=10, y0=0.03):
    """A round shield hung on a wall frame's face (centre at height z)."""
    M.prism(octagon(x, z, r, n), -0.07, y0, m, axis='y')
    M.prism(octagon(x, z, r * 0.3, 8), -0.12, -0.03, boss, axis='y')
    M.prism([(x - r * 0.95, z - 0.04), (x + r * 0.95, z - 0.04), (x + r * 0.95, z + 0.04), (x - r * 0.95, z + 0.04)],
            -0.09, -0.03, boss, axis='y')


def bolt_end(M, x, z, r=0.13, L=0.7, m='t_cloth_red', y0=0.0):
    """A bolt of cloth lying on a shelf, seen end on (axis along y, from y0
    outwards); z is the shelf top."""
    M.prism(octagon(x, z + r - 0.01, r, 8), y0 - L, y0, m, axis='y')


def bolt_up(M, x, y, z, r=0.12, h=1.1, m='t_cloth_red'):
    """A bolt of cloth standing on end."""
    M.cyl(x, y, z - 0.02, r, h, m, n=8)


def robe(M, x, z, m='t_cloth_red', trim='t_cloth_white', s=1.0, y0=0.0):
    """A robe hung flat (sleeves out) on a wall frame; z is the shoulder line,
    the robe hangs from it (y0: its back face)."""
    o = [(-0.22, 0.0), (-0.75, -0.08), (-0.78, -0.42), (-0.36, -0.42), (-0.34, -1.25), (0.34, -1.25), (0.36, -0.42),
         (0.78, -0.42), (0.75, -0.08), (0.22, 0.0)]
    M.prism([(x + px * s, z + pz * s) for px, pz in o], y0 - 0.06, y0, m, axis='y')
    M.prism([(x - 0.24 * s, z + 0.02), (x + 0.24 * s, z + 0.02), (x + 0.06 * s, z - 0.75 * s), (x - 0.06 * s, z - 0.75 * s)],
            y0 - 0.09, y0 - 0.03, trim, axis='y')
    M.box(x, y0 - 0.06, z - 0.62 * s, 0.7 * s, 0.06, 0.1 * s, trim)


def jar(M, x, y, z, s=1.0, m='t_pottery', lid='t_cloth_red', n=10):
    """A big-bellied jar standing on z (0.56 s tall) with a cloth lid."""
    M.lathe(x, y, [(0.13 * s, 0), (0.22 * s, 0.08 * s), (0.26 * s, 0.26 * s), (0.2 * s, 0.44 * s), (0.11 * s, 0.5 * s),
                   (0.12 * s, 0.56 * s)], m, n=n, z=z - 0.01)
    if lid:
        M.lathe(x, y, [(0.14 * s, 0), (0.15 * s, 0.05 * s), (0.0, 0.1 * s)], lid, n=n, z=z + 0.52 * s)


def vase(M, x, y, z, s=1.0, m='t_glaze_green', n=10):
    M.lathe(x, y, [(0.09 * s, 0), (0.15 * s, 0.12 * s), (0.13 * s, 0.3 * s), (0.05 * s, 0.42 * s), (0.08 * s, 0.55 * s)],
            m, n=n, z=z - 0.01)


def basket(M, x, y, z, r=0.3, h=0.26, m='t_straw', top='t_herb', n=10):
    """A round basket heaped with goods (top colour)."""
    M.lathe(x, y, [(r * 0.8, 0), (r, h)], m, n=n, z=z - 0.01, mt=top)
    M.lathe(x, y, [(r * 0.92, 0), (r * 0.6, 0.07), (0.0, 0.11)], top, n=n, z=z + h - 0.02)


def sack(M, x, y, z, r=0.24, m='t_cloth_white', top='t_cloth_red', n=8):
    """An open sack of spice or grain, its mouth rolled down."""
    M.lathe(x, y, [(r * 0.85, 0), (r, 0.16), (r * 0.95, 0.36), (r * 1.08, 0.42), (r * 0.98, 0.46)], m, n=n, z=z - 0.01,
            mt=top)
    M.lathe(x, y, [(r * 0.9, 0), (r * 0.5, 0.08), (0.0, 0.12)], top, n=n, z=z + 0.44)


def crate(M, x, y, z, s=0.6, yaw=0.0, m='t_timber', band='t_timber_dark'):
    M.box(x, y, z - 0.01, s, s, s * 0.8, m, yaw=yaw, mt=band)


def stack(M, x, y, z, w, d, n, m, h=0.07, jit=0.04, r=None):
    """Folded cloth or paper: n thin slabs piled on z."""
    r = r or random.Random(3)
    for i in range(n):
        M.box(x + r.uniform(-jit, jit), y + r.uniform(-jit, jit), z + i * h - 0.01, w, d, h + 0.01, m[i % len(m)] if
              isinstance(m, (list, tuple)) else m)


def ingot(M, x, y, z, s=1.0, m='t_gild'):
    """A boat-shaped gold ingot."""
    M.frustum(x, y, z - 0.01, 0.12 * s, 0.07 * s, 0.17 * s, 0.09 * s, 0.06 * s, m)


def bi_disc(M, x, y, z, r=0.14, m='t_jade'):
    """A jade disc standing on a little stand (faces -y)."""
    M.box(x, y, z - 0.01, r * 1.1, 0.12, 0.05, 't_black_lac')
    M.prism(octagon(x, z + 0.03 + r, r, 10), y - 0.025, y + 0.025, m, axis='y')


def coral(M, x, y, z, s=1.0, m='t_red'):
    """A branching coral piece on a stand."""
    M.box(x, y, z - 0.01, 0.22 * s, 0.16 * s, 0.07 * s, 't_black_lac')
    with M.at(x, y, z + 0.05 * s):
        M.prism([(-0.02 * s, 0), (0.03 * s, 0), (0.04 * s, 0.25 * s), (0.17 * s, 0.38 * s), (0.15 * s, 0.42 * s),
                 (0.03 * s, 0.33 * s), (0.0 * s, 0.5 * s), (-0.04 * s, 0.5 * s), (-0.03 * s, 0.32 * s),
                 (-0.16 * s, 0.4 * s), (-0.18 * s, 0.36 * s), (-0.03 * s, 0.22 * s)], -0.025 * s, 0.025 * s, m)


def scale(M, x, y, z, m='t_bronze'):
    """A beam balance on a post."""
    M.box(x, y, z - 0.01, 0.2, 0.14, 0.04, 't_timber_dark')
    M.box(x, y, z, 0.03, 0.03, 0.42, m)
    M.box(x, y, z + 0.38, 0.5, 0.03, 0.03, m)
    for s in (-1, 1):
        M.box(x + s * 0.23, y, z + 0.18, 0.01 + 0.012, 0.012, 0.21, m)
        M.lathe(x + s * 0.23, y, [(0.06, 0), (0.09, 0.03)], m, n=8, z=z + 0.16)


def bundle(M, x, y, z, m='t_herb', L=0.45):
    """A bundle of herbs hanging from z (cord, bound stems, leafy head)."""
    M.box(x, y, z - 0.18, 0.02, 0.02, 0.22, 't_straw')
    M.frustum(x, y, z - 0.18 - L, 0.2, 0.2, 0.05, 0.05, L, m, yaw=0.4)


# ================================================================== signs
EMBLEMS = ('blade', 'spool', 'gourd', 'coin', 'jar', 'leaf', 'cup', 'fish', 'lozenge', 'lantern', 'bowl', 'knot')


def emblem(M, kind, x, z, s=1.0, m='t_gild', y0=-0.1, y1=-0.02):
    """A flat symbol on a board (x, z: its centre in a board frame facing
    -y; the symbol stands proud between y0 and y1)."""
    def P(o):
        return [(x + px * s, z + pz * s) for px, pz in o]
    if kind == 'blade':
        M.prism(P([(-0.04, -0.3), (0.04, -0.3), (0.04, 0.28), (0.0, 0.38), (-0.04, 0.28)]), y0, y1, m, axis='y')
        M.prism(P([(-0.13, -0.2), (0.13, -0.2), (0.13, -0.16), (-0.13, -0.16)]), y0 - 0.02, y1, m, axis='y')
    elif kind == 'spool':
        M.prism(P([(-0.16, -0.26), (0.16, -0.26), (0.16, -0.2), (0.1, -0.18), (0.1, 0.18), (0.16, 0.2), (0.16, 0.26),
                   (-0.16, 0.26), (-0.16, 0.2), (-0.1, 0.18), (-0.1, -0.18), (-0.16, -0.2)]), y0, y1, m, axis='y')
        M.prism(P([(-0.1, -0.12), (0.1, 0.06), (0.1, 0.12), (-0.1, -0.06)]), y0 - 0.02, y1, 't_cloth_red', axis='y')
    elif kind == 'gourd':
        M.prism(octagon(x, z - 0.1 * s, 0.17 * s, 10), y0, y1, m, axis='y')
        M.prism(octagon(x, z + 0.15 * s, 0.11 * s, 10), y0, y1, m, axis='y')
        M.prism(P([(-0.02, 0.24), (0.02, 0.24), (0.03, 0.34), (-0.03, 0.34)]), y0, y1, 't_cloth_red', axis='y')
    elif kind == 'coin':
        M.prism(octagon(x, z, 0.26 * s, 12), y0, y1, m, axis='y')
        M.prism(P([(-0.08, -0.08), (0.08, -0.08), (0.08, 0.08), (-0.08, 0.08)]), y0 - 0.02, y1, 't_black_lac', axis='y')
    elif kind == 'jar':
        M.prism(P([(-0.1, -0.26), (0.1, -0.26), (0.2, -0.1), (0.2, 0.06), (0.09, 0.18), (0.11, 0.26), (-0.11, 0.26),
                   (-0.09, 0.18), (-0.2, 0.06), (-0.2, -0.1)]), y0, y1, m, axis='y')
    elif kind == 'leaf':
        M.prism(P([(0.0, -0.3), (0.12, -0.14), (0.16, 0.06), (0.06, 0.24), (0.0, 0.32), (-0.06, 0.24), (-0.16, 0.06),
                   (-0.12, -0.14)]), y0, y1, m, axis='y')
        M.prism(P([(-0.015, -0.34), (0.015, -0.34), (0.015, 0.2), (-0.015, 0.2)]), y0 - 0.02, y1, 't_black_lac', axis='y')
    elif kind == 'cup':
        M.prism(P([(-0.07, -0.26), (0.07, -0.26), (0.03, -0.2), (0.03, -0.06), (0.2, 0.06), (0.2, 0.22), (-0.2, 0.22),
                   (-0.2, 0.06), (-0.03, -0.06), (-0.03, -0.2)]), y0, y1, m, axis='y')
    elif kind == 'fish':
        M.prism(P([(-0.3, 0.0), (-0.12, 0.13), (0.1, 0.12), (0.2, 0.03), (0.32, 0.14), (0.3, -0.14), (0.2, -0.03),
                   (0.1, -0.12), (-0.12, -0.13)]), y0, y1, m, axis='y')
    elif kind == 'lozenge':
        M.prism(P([(0, -0.3), (0.22, 0), (0, 0.3), (-0.22, 0)]), y0, y1, m, axis='y')
        M.prism(P([(0, -0.12), (0.09, 0), (0, 0.12), (-0.09, 0)]), y0 - 0.02, y1, 't_red', axis='y')
    elif kind == 'lantern':
        M.prism(P([(-0.12, -0.24), (0.12, -0.24), (0.2, -0.1), (0.2, 0.1), (0.12, 0.24), (-0.12, 0.24), (-0.2, 0.1),
                   (-0.2, -0.1)]), y0, y1, 't_red', axis='y')
        M.prism(P([(-0.14, -0.04), (0.14, -0.04), (0.14, 0.04), (-0.14, 0.04)]), y0 - 0.02, y1, m, axis='y')
    elif kind == 'bowl':
        M.prism(P([(-0.24, 0.1), (0.24, 0.1), (0.18, -0.08), (0.08, -0.14), (0.1, -0.2), (-0.1, -0.2), (-0.08, -0.14),
                   (-0.18, -0.08)]), y0, y1, m, axis='y')
        M.prism(octagon(x, z + 0.17 * s, 0.09 * s, 8), y0, y1, m, axis='y')
    else:                                   # 'knot': an endless-knot lozenge lattice
        for a in (-1, 1):
            M.prism(P([(-0.24, a * 0.02 - 0.03), (0.24, -a * 0.18 - 0.03), (0.24, -a * 0.18 + 0.03),
                       (-0.24, a * 0.02 + 0.03)]), y0, y1, m, axis='y')
            M.prism(P([(-0.24, -a * 0.02 - 0.03), (0.24, a * 0.18 - 0.03), (0.24, a * 0.18 + 0.03),
                       (-0.24, -a * 0.02 + 0.03)]), y0, y1, m, axis='y')


def hanging_sign(M, x, z, kind, out=0.9, w=0.7, h=1.3, board='t_black_lac', frame='t_red', m='t_gild', tassel=True,
                 cloth=None):
    """A sign hanging under a bracket arm that sticks out of a wall frame's
    face at height z: the board turned edge-on to the wall so it is read by
    people walking along the street, an emblem on both faces."""
    M.box(x, -out / 2 + 0.06, z, 0.08, out + 0.12, 0.1, 't_timber_dark')
    M.prism([(0.05, z - 0.45), (-out * 0.55, z + 0.02), (0.05, z + 0.02)], x - 0.03, x + 0.03, 't_timber_dark', axis='x')
    yc = -out + 0.4
    for s in (-1, 1):
        M.box(x, yc + s * (w / 2 - 0.08), z - 0.25, 0.025, 0.025, 0.3, 't_iron')
    zb = z - 0.2 - h
    with M.at(x, yc, 0, math.pi / 2):        # board frame: its faces look along x of the wall
        if cloth:
            M.box(0, 0, zb, w, 0.05, h, cloth)
            M.box(0, 0, zb + h - 0.06, w + 0.12, 0.08, 0.1, 't_timber_dark')
            M.box(0, 0, zb - 0.03, w + 0.06, 0.07, 0.08, 't_timber_dark')
        else:
            M.box(0, 0, zb - 0.05, w + 0.12, 0.08, h + 0.1, frame)
            M.box(0, 0, zb, w, 0.12, h, board)
        for side in (1, -1):
            with M.at(0, 0, 0, 0.0 if side > 0 else math.pi):
                emblem(M, kind, 0, zb + h / 2, s=min(w, h) / 0.7, m=m, y0=-0.1, y1=-0.02)
        if tassel:
            for s in (-1, 1):
                M.box(s * w * 0.38, 0, zb - 0.32, 0.05, 0.05, 0.36, 't_cloth_red')


def banner(M, x, z, w=0.6, h=2.0, cloth='t_cloth_red', kind='lozenge', m='t_gild'):
    """A long cloth banner hung flat on a wall frame's face from a rod at z."""
    M.box(x, -0.12, z - 0.05, w + 0.2, 0.06, 0.06, 't_timber_dark')
    for s in (-1, 1):
        M.box(x + s * (w / 2 + 0.05), -0.06, z - 0.05, 0.05, 0.14, 0.06, 't_timber_dark')
    M.box(x, -0.12, z - h, w, 0.03, h - 0.02, cloth)
    M.prism([(x - w / 2, z - h + 0.01), (x + w / 2, z - h + 0.01), (x, z - h - 0.22)], -0.135, -0.105, cloth, axis='y')
    emblem(M, kind, x, z - h * 0.4, s=w / 0.7, m=m, y0=-0.17, y1=-0.12)


# ================================================================== the four shops
def _queti(M, x, z, w=0.6, h=0.32, m='t_green_lac', y=0.0, t=0.1):
    """Sparrow-brace brackets either side of a column top (in a wall frame)."""
    for s in (-1, 1):
        M.prism([(x, z), (x + s * w, z), (x + s * w * 0.55, z - h * 0.4), (x, z - h)], y - t / 2, y + t / 2, m, axis='y')


def brackets(M, w, d, z, step=2.4, out=0.45, hb=0.78, m='t_timber_dark', paint='t_green_lac', beam='t_red',
             sides=(0, 1, 2, 3), xs=None):
    """A light bracket band (dougong) under an eave round a w x d block whose
    walls rise to the plate z: a red architrave hb below the plate, a plate
    band on it, and bracket sets (a side-on piece of bearing block, arm and
    tip block in one, crossed by a painted arm).  The sets stop short of the
    eave's underside so the roof is not cut up by them: keep
    hb >= 0.47 + (out + 0.02) * the eave's slope.  Corner sets stand on the
    front and back only.  xs: positions along side 0."""
    za = z - hb
    prof = [(0.03, 0.0), (-0.2, 0.0), (-0.2, 0.15), (-out + 0.05, 0.15), (-out - 0.02, 0.22), (-out - 0.02, 0.43),
            (-out + 0.26, 0.43), (-out + 0.26, 0.3), (0.03, 0.3)]
    for s in sides:
        ln = M.side_len(w, d, s)
        with M.side(w, d, s):
            M.box(0, 0.06, za - 0.3, ln + 0.18, 0.3, 0.32, beam)
            M.box(0, 0.04, za + 0.0, ln + 0.06, 0.2, hb - 0.03, m)               # the plate band
            if xs is not None and s == 0:
                cs = list(xs)
            else:
                nb = max(1, int(round(ln / step)))
                cs = [-ln / 2 + ln * (i + 0.5) / nb for i in range(nb)]
                if s % 2 == 0:
                    cs = [-ln / 2 + 0.16] + cs + [ln / 2 - 0.16]
            for c in cs:
                M.prism([(py, za + pz) for py, pz in prof], c - 0.13, c + 0.13, m, axis='x')
                M.box(c, -0.16, za + 0.17, 0.9, 0.14, 0.13, paint)
    return za - 0.3


def shop_shell(M, tile='t_tile_grey', wall='t_plaster_white', dado='t_brick_grey', beam='t_red', col='t_red',
               paint='t_green_lac', ridge_orn='chiwei', orn_m=None, sign='coin', sign_m='t_gild', lanterns='t_lantern_red',
               upper_wall='t_plaster_white', board_m='t_black_lac'):
    """The shared two-storey body of the named shops.  Returns a dict of the
    heights and the inside faces."""
    W, D = 11.0, 8.0
    T.platform(M, 0, 0, 11.8, 8.8, PH, 't_stone', top='t_paving', steps=((0, 0.0, 7.0),))
    H = 3.6
    zg = PH + H                                  # ground-floor wall plate
    zb = PH - 0.05
    # walls: sides and back, a brick dado
    for s in (-1, 1):
        M.box(s * 5.25, 0.05, zb, 0.5, 7.9, zg - zb + 0.05, wall)
        M.box(s * 5.25, 0.05, zb, 0.58, 7.98, 0.95, dado)
    M.box(0, 3.75, zb, 10.1, 0.5, zg - zb + 0.05, wall)
    M.box(0, 3.75, zb, 10.1, 0.58, 0.95, dado)
    # timber frame on the outer faces of the sides and back
    if 'frame' not in OFF:
        T.timber_frame(M, W, D, PH + 0.85, zg, sides=(1, 2, 3))
    # front: columns, architrave, bracket sets under the pent roof
    hb = 0.85
    for x in (-5.25, -1.75, 1.75, 5.25):
        T.column(M, x, -3.85, PH, H - hb - 0.26, r=0.19, m=col)
    with M.side(W, D, 0):
        for x in (-1.75, 1.75):
            _queti(M, x, zg - hb - 0.28, m=paint, y=0.15)
    if 'br' not in OFF:
        brackets(M, W, D, zg, out=0.5, hb=hb, beam=beam, paint=paint, sides=(0,), xs=(-5.34, -3.5, -1.75, 0, 1.75, 3.5, 5.34))
    # the pent roof round the ground floor and the upper storey on its cap
    info = T.roof(M, 'skirt', 0, 0, zg, W + 2.4, D + 2.4, 5.5, tile=tile, over=1.2, u_top=0.4)
    cw, cd, cz = info['cap']
    uw, ud = min(cw - 0.3, 9.0), min(cd - 0.3, 5.9)
    H2 = 2.8
    z2 = cz + H2
    M.box(0, 0, cz - 0.25, uw, ud, H2 + 0.3, upper_wall)
    M.box(0, 0, cz - 0.25, uw + 0.1, ud + 0.1, 0.5, 't_timber_dark')          # sill beam on the roof
    if 'frame' not in OFF: T.timber_frame(M, uw, ud, cz + 0.2, z2, bays=None)
    with M.side(uw, ud, 0):
        for x in (-3.0, 3.0):
            T.lattice_window(M, x, cz + 0.75, 2.0, 1.35, 'bars', gap=0.2)
        T.signboard(M, 0, cz + 0.75, 2.2, 0.8, r=random.Random(len(M.name)), m=board_m, frame=beam, chars=3)
    for s in (1, 3):
        with M.side(uw, ud, s):
            T.lattice_window(M, 0, cz + 0.8, 1.4, 1.2, 'bars', gap=0.2)
    with M.side(uw, ud, 2):
        for x in (-2.4, 2.4):
            T.lattice_window(M, x, cz + 0.9, 1.1, 1.0, 'bars', gap=0.2)
    if 'br' not in OFF:
        brackets(M, uw, ud, z2, step=2.4, out=0.45, hb=0.75, beam=beam, paint=paint)
    T.roof(M, 'xieshan', 0, 0, z2, uw + 2.4, ud + 2.4, 2.7, tile=tile, over=1.2, ornament=ridge_orn, orn_m=orn_m)
    # lanterns in the outer bays, the hanging emblem sign on the right front column
    za = zg - hb - 0.3
    for x in (-3.5, 3.5):
        if 'lan' not in OFF: T.lantern(M, x, -3.92, za + 0.05, r=0.24, m=lanterns)
    with M.side(W, D, 0):
        hanging_sign(M, 5.25, za - 0.1, sign, out=1.15, w=0.62, h=1.05, m=sign_m, board=board_m, frame=beam)
    # colliders: platform (a step), side and back walls, the mass above
    M.collide(0, 0, -0.6, 11.8, 8.8, 0.6 + PH)
    for s in (-1, 1):
        M.collide(s * 5.25, 0.05, PH, 0.6, 7.9, zg - PH)
    M.collide(0, 3.75, PH, 10.1, 0.6, zg - PH)
    M.collide(0, 0, zg, W, D, z2 + 2.5 - zg)
    return {'zg': zg, 'za': za, 'cz': cz}


def inside(M, which):
    """A wall frame on an inside face of the shops' ground floor."""
    return {'back': M.at(0, 3.5, 0), 'left': M.at(-5.0, 0, 0, math.pi / 2),
            'right': M.at(5.0, 0, 0, -math.pi / 2)}[which]


def counter(M, x, y, w, d=0.8, h=0.95, body='t_timber', top='t_black_lac', panel='t_red_dull', yaw=0.0):
    """A shop counter standing on the platform, its top at PH + h."""
    with M.at(x, y, 0, yaw):
        M.box(0, 0, PH - 0.03, w, d, h - 0.03, body)
        M.box(0, 0, PH + h - 0.08, w + 0.12, d + 0.1, 0.08, top)
        M.box(0, -d / 2 - 0.01, PH + 0.12, w - 0.2, 0.06, h - 0.4, panel)
        M.box(0, 0, PH - 0.03, w + 0.06, d + 0.06, 0.12, 't_timber_dark')
    M.collide(x, y, PH, w + 0.1, d + 0.1, h, yaw=yaw)
    return PH + h


def shelves(M, x, w, z0, rows, gap, d=0.45, m='t_timber_dark', posts=3):
    """Open shelves on a wall frame's face (rows of boards from z0 up)."""
    for i in range(rows):
        M.box(x, -d / 2 + 0.03, z0 + i * gap, w, d, 0.05, m)
    for j in range(posts):
        M.box(x - w / 2 + w * j / (posts - 1), -d / 2 + 0.03, PH - 0.02, 0.07, d, z0 + (rows - 1) * gap + 0.1 - PH, m)
    return [z0 + i * gap + 0.05 for i in range(rows)]


def shop_weapon(M):
    """The weapon smith: black lacquer and iron under dark tiles, weapon racks
    inside and out, shields on the walls, a lamellar armour on a stand and a
    grindstone."""
    r = random.Random(11)
    s = shop_shell(M, tile='t_tile_dark', beam='t_black_lac', col='t_black_lac', paint='t_red', sign='blade',
                   sign_m='t_steel', board_m='t_red_dull', wall='t_plaster_ochre', upper_wall='t_plaster_ochre')
    # counter on the right with blades laid out
    zt = counter(M, 2.2, -2.3, 4.4, top='t_black_lac', panel='t_red_dull')
    for i, x in enumerate((0.6, 1.4, 2.2, 3.0, 3.8)):
        sword_flat(M, x, -2.3, zt, L=0.85 if i % 2 else 0.6, yaw=math.pi / 2 + r.uniform(-0.15, 0.15))
    # back wall: two rails and a row of swords and spears
    with inside(M, 'back'):
        for zz in (PH + 1.0, PH + 2.3):
            M.box(1.6, -0.05, zz, 6.4, 0.16, 0.1, 't_timber_dark')
        for i in range(9):
            x = -1.4 + i * 0.75
            if i % 3 == 1:
                polearm(M, x, -0.16, PH, L=3.0, kind=['spear', 'ji', 'dao'][i // 3])
            else:
                sword(M, x, -0.15, PH + 0.95, L=1.1 if i % 2 else 0.9)
        banner(M, -3.6, PH + 3.3, 0.8, 2.3, 't_cloth_red', 'blade', 't_gild')
    # shields on the side walls
    for side in ('left', 'right'):
        with inside(M, side):
            for i, x in enumerate((-1.6, 0.2, 2.0)):
                shield(M, x, PH + 2.3, 0.42 if i != 1 else 0.5, m=['t_red', 't_black_lac', 't_leather'][i])
    # a standing polearm rack at the back left
    with M.at(-3.9, 2.6, 0):
        for x in (-1.0, 1.0):
            M.box(x, 0, PH - 0.02, 0.14, 0.6, 2.55, 't_timber_dark')
        M.box(0, 0, PH - 0.02, 2.2, 0.7, 0.18, 't_timber_dark')
        M.box(0, 0, PH + 1.6, 2.14, 0.12, 0.1, 't_timber_dark')
        M.box(0, 0, PH + 2.45, 2.2, 0.2, 0.12, 't_red')
        for i in range(6):
            polearm(M, -0.8 + i * 0.32, 0.0, PH + 0.14, L=2.8 + 0.1 * (i % 2), kind=['spear', 'dao', 'ji'][i % 3])
    M.collide(-3.9, 2.6, PH, 2.3, 0.8, 2.6)
    # lamellar armour on a stand
    with M.at(-2.1, 0.3, 0):
        M.lathe(0, 0, [(0.3, 0), (0.25, 0.08)], 't_timber_dark', n=8, z=PH - 0.02)
        M.cyl(0, 0, PH, 0.05, 1.0, 't_timber_dark', n=6)
        M.frustum(0, 0, PH + 0.75, 0.46, 0.3, 0.56, 0.34, 0.62, 't_iron', mt='t_leather')
        M.box(0, 0, PH + 0.62, 0.52, 0.32, 0.18, 't_leather')
        for sx in (-1, 1):
            M.frustum(sx * 0.36, 0, PH + 1.08, 0.2, 0.3, 0.26, 0.32, 0.3, 't_iron')
        M.box(0, 0, PH + 1.32, 0.12, 0.12, 0.12, 't_timber_dark')
        M.lathe(0, 0, [(0.16, 0), (0.17, 0.12), (0.13, 0.26), (0.04, 0.33), (0.0, 0.36)], 't_iron', n=10, z=PH + 1.4)
        M.box(0, 0, PH + 1.73, 0.06, 0.06, 0.16, 't_cloth_red')
    M.collide(-2.1, 0.3, PH, 0.8, 0.8, 1.9)
    # grindstone
    with M.at(-0.7, 1.7, 0):
        M.box(0, 0, PH - 0.02, 1.2, 0.5, 0.4, 't_timber_dark')
        for x in (-0.15, 0.15):
            M.box(x, 0, PH + 0.3, 0.08, 0.12, 0.55, 't_timber_dark')
        M.prism(octagon(0.0, PH + 0.86, 0.32, 12), -0.1, 0.1, 't_stone_grey', axis='x')
        M.box(0, 0, PH + 0.82, 0.42, 0.08, 0.08, 't_iron')
        M.box(0.5, 0, PH + 0.36, 0.3, 0.42, 0.22, 't_timber')
    M.collide(-0.7, 1.7, PH, 1.3, 0.6, 1.2)
    # outside: two racks of polearms and two barrels of spears either side of the steps
    for sx in (-1, 1):
        with M.at(sx * 3.9, -4.75, 0):
            M.box(0, 0.05, -0.1, 1.4, 0.5, 0.35, 't_timber_dark')
            for x in (-0.62, 0.62):
                M.box(x, 0.05, -0.1, 0.12, 0.12, 2.3, 't_timber_dark')
            M.box(0, 0.05, 2.0, 1.5, 0.14, 0.14, 't_red')
            M.box(0, 0.05, 1.2, 1.3, 0.1, 0.08, 't_timber_dark')
            for i in range(3):
                polearm(M, -0.35 + i * 0.35, 0.05, 0.2, L=2.4, kind=['spear', 'ji', 'dao'][(i + sx) % 3])
            M.box(0, 0.38, -0.1, 1.4, 0.3, 0.2, 't_stone')                    # ties it to the platform
        M.collide(sx * 3.9, -4.75, 0, 1.5, 0.6, 2.4)
        with M.at(sx * 5.25, -4.75, 0):
            M.box(0, 0.3, -0.1, 0.8, 0.6, 0.15, 't_stone')
            M.lathe(0, 0, [(0.3, -0.05), (0.36, 0.4), (0.3, 0.8)], 't_timber', n=10, mt='t_timber_dark')
            for a in range(2):
                polearm(M, 0.12 * math.cos(a * 2.1), 0.12 * math.sin(a * 2.1), 0.3, L=2.0 + 0.2 * a,
                        kind=['spear', 'ji', 'dao'][a])
        M.collide(sx * 5.25, -4.75, 0, 0.8, 0.8, 1.6)
shop_weapon.ao = 768


def shop_tailor(M):
    """The tailor: shelves of cloth bolts, robes on rails, a cutting table and
    a frame of hanging silks outside."""
    r = random.Random(21)
    s = shop_shell(M, tile='t_tile_grey', beam='t_red', col='t_red', paint='t_blue_lac', sign='spool',
                   wall='t_plaster_white')
    cols = ['t_cloth_red', 't_cloth_indigo', 't_cloth_ochre', 't_cloth_green', 't_cloth_white', 't_blue_lac', 't_red_dull',
            't_green_lac']
    zt = counter(M, -1.6, -2.4, 4.8, top='t_timber_pale', panel='t_cloth_indigo')
    for i, x in enumerate((-3.4, -2.6, -1.8)):
        stack(M, x, -2.4, zt, 0.6, 0.45, 3 + i, [cols[(i * 2 + k) % 8] for k in range(6)], r=r)
    M.box(-0.4, -2.35, zt - 0.01, 1.6, 0.6, 0.03, 't_cloth_red')
    M.box(-0.4, -2.55, zt + 0.01, 1.2, 0.05, 0.03, 't_timber_dark')         # a measuring rod
    # back wall: shelves of bolts seen end on
    with inside(M, 'back'):
        zs = shelves(M, 0.0, 9.6, PH + 0.3, 5, 0.6, d=0.75, posts=5)
        for j, z in enumerate(zs[:-1] + [zs[-1]]):
            n = 24
            for i in range(n):
                x = -4.6 + 9.2 * (i + 0.5) / n
                if abs(x) < 0.15 or abs(abs(x) - 2.4) < 0.12:
                    continue
                bolt_end(M, x, z, r=0.15, L=0.66, m=cols[(i * 3 + j * 5 + r.randrange(2)) % 8], y0=-0.04)
    # left wall: a rail of hanging robes
    with inside(M, 'left'):
        M.box(0.0, -0.3, PH + 2.55, 6.0, 0.08, 0.08, 't_timber_dark')
        for x in (-2.9, 2.9):
            M.box(x, -0.17, PH + 2.5, 0.1, 0.34, 0.18, 't_timber_dark')
        for i, x in enumerate((-2.1, -0.7, 0.7, 2.1)):
            M.box(x, -0.3, PH + 2.3, 0.03, 0.03, 0.3, 't_timber_dark')
            robe(M, x, PH + 2.35, m=cols[(i * 3 + 1) % 8], trim=cols[(i * 3 + 4) % 8], s=1.05, y0=-0.27)
    # right wall: bolts standing in a rack
    with inside(M, 'right'):
        M.box(0.0, -0.4, PH - 0.02, 5.6, 0.8, 0.2, 't_timber_dark')
        M.box(0.0, -0.06, PH + 1.1, 5.6, 0.12, 0.1, 't_timber_dark')
        for i in range(14):
            x = -2.6 + 5.2 * i / 13
            bolt_up(M, x, -0.36 + 0.12 * (i % 2), PH + 0.17, r=0.13, h=1.25 + 0.15 * ((i * 7) % 3), m=cols[(i * 5) % 8])
    M.collide(4.6, 0.0, PH, 0.8, 5.6, 1.6)
    # a dress stand with a robe
    with M.at(2.6, 0.6, 0):
        M.lathe(0, 0, [(0.28, 0), (0.22, 0.07)], 't_timber_dark', n=8, z=PH - 0.02)
        M.cyl(0, 0, PH, 0.04, 1.2, 't_timber_dark', n=6)
        M.frustum(0, 0, PH + 0.35, 0.62, 0.42, 0.4, 0.26, 1.15, 't_cloth_green')
        M.box(0, 0, PH + 1.42, 0.62, 0.24, 0.1, 't_cloth_green')
        M.box(0, -0.13, PH + 1.0, 0.16, 0.04, 0.55, 't_cloth_ochre')
        M.box(0, 0, PH + 0.9, 0.56, 0.36, 0.12, 't_cloth_red')
    M.collide(2.6, 0.6, PH, 0.7, 0.7, 1.6)
    # outside: frames of silks drying either side of the steps
    for sx in (-1, 1):
        with M.at(sx * 4.6, -4.75, 0):
            M.box(0, 0.25, -0.1, 1.7, 0.4, 0.25, 't_stone')
            for x in (-0.75, 0.75):
                M.box(x, 0.1, -0.1, 0.12, 0.12, 2.75, 't_timber_dark')
            M.box(0, 0.1, 2.5, 1.8, 0.14, 0.14, 't_red')
            for i in range(4):
                c = cols[(i * 2 + (sx > 0)) % 8]
                M.box(-0.48 + i * 0.32, 0.1, 0.55 + 0.15 * (i % 2), 0.26, 0.04, 1.97 - 0.15 * (i % 2), c)
        M.collide(sx * 4.6, -4.75, 0, 1.8, 0.5, 2.6)
shop_tailor.ao = 768


def drawer_wall(M, x, w, z0, h, cols, rows, d=0.5, body='t_timber', line='t_timber_dark', pull='t_bronze', label=None):
    """A medicine cabinet of little drawers on a wall frame's face."""
    M.box(x, -d / 2 + 0.03, z0 - 0.02, w, d, h, body)
    M.box(x, -d / 2 + 0.03, z0 + h - 0.06, w + 0.14, d + 0.1, 0.1, line)
    dw, dh = w / cols, (h - 0.1) / rows
    for i in range(cols + 1):
        M.box(x - w / 2 + dw * i, -d + 0.01, z0 - 0.02, 0.04, 0.06, h - 0.06, line)
    for j in range(rows + 1):
        M.box(x, -d + 0.01, z0 + dh * j - 0.02, w, 0.06, 0.04, line)
    for i in range(cols):
        for j in range(rows):
            # the body's face is at y = -d + 0.03: pulls and labels overlap it
            M.box(x - w / 2 + dw * (i + 0.5), -d - 0.0, z0 + dh * (j + 0.5) - 0.03, 0.06, 0.1, 0.05, pull)
            if label and (i + j) % 3 == 0:
                M.box(x - w / 2 + dw * (i + 0.5), -d + 0.02, z0 + dh * (j + 0.78) - 0.05, dw * 0.4, 0.04, dh * 0.18, label)
    return z0 + h + 0.04


def shop_herb(M):
    """The apothecary: a wall of little drawers, side cabinets, a long counter
    of jars and scales, bundles of herbs from a beam, big jars outside and a
    gourd sign."""
    r = random.Random(31)
    s = shop_shell(M, tile='t_tile_grey', beam='t_green_lac', col='t_red', paint='t_red', sign='gourd',
                   wall='t_plaster_white', ridge_orn='chiwei', orn_m=None)
    zt = counter(M, 0.0, -2.4, 9.0, top='t_black_lac', panel='t_green_lac')
    for i, x in enumerate((-4.0, -3.4, -2.8, 2.6, 3.2, 3.8)):
        jar(M, x, -2.35, zt, s=0.55 + 0.1 * (i % 2), m=['t_pottery', 't_glaze_green', 't_glaze_amber'][i % 3],
            lid=['t_cloth_red', 't_paper', 't_cloth_indigo'][i % 3], n=8)
    scale(M, -1.2, -2.4, zt)
    M.lathe(0.2, -2.4, [(0.14, 0), (0.17, 0.12), (0.13, 0.14)], 't_stone_grey', n=10, z=zt - 0.01)     # mortar
    M.box(0.32, -2.4, zt + 0.08, 0.05, 0.05, 0.26, 't_stone_grey', yaw=0.0)
    stack(M, 1.2, -2.4, zt, 0.5, 0.36, 4, ['t_paper', 't_paper', 't_cloth_ochre'], h=0.05, r=r)
    for x in (-0.6, 1.8):
        basket(M, x, -2.4, zt, r=0.2, h=0.12, top=['t_herb', 't_cloth_ochre'][x > 0], n=8)
    # back wall of drawers, jars on top
    with inside(M, 'back'):
        zt2 = drawer_wall(M, 0.0, 9.6, PH, 3.0, 12, 7, d=0.6, label='t_paper')
        for i in range(9):
            vase(M, -4.0 + i * 1.0, -0.3, zt2, s=0.7 + 0.15 * (i % 3), m=['t_glaze_green', 't_pottery', 't_glaze_amber'][i % 3],
                 n=8)
    M.collide(0, 3.1, PH, 9.6, 0.8, 3.6)
    # side cabinets
    for side in ('left', 'right'):
        with inside(M, side):
            zt3 = drawer_wall(M, -0.3, 4.4, PH, 2.5, 6, 6, d=0.55, label='t_paper')
            for i in range(4):
                jar(M, -2.0 + i * 1.15, -0.28, zt3, s=0.6, m=['t_glaze_green', 't_pottery'][i % 2], lid='t_cloth_red', n=8)
    for sx in (-1, 1):
        M.collide(sx * 4.7, -0.3, PH, 0.6, 4.4, 3.0)
    # a beam across with bundles of herbs
    M.box(0, -0.4, s['zg'] - 0.45, 10.2, 0.16, 0.18, 't_timber_dark')
    for i in range(11):
        x = -4.2 + i * 0.84
        bundle(M, x, -0.4, s['zg'] - 0.42, m=['t_herb', 't_straw', 't_herb', 't_cloth_ochre'][i % 4], L=0.4 + 0.1 * (i % 3))
    # outside: big jars and a stand of drying baskets
    with M.at(-3.9, -4.75, 0):
        M.box(0, 0.25, -0.1, 1.6, 0.5, 0.2, 't_stone')
        for x in (-0.4, 0.4):
            jar(M, x, 0.0, 0.05, s=1.45, m='t_pottery' if x < 0 else 't_glaze_green', lid='t_cloth_red', n=12)
    M.collide(-3.9, -4.75, 0, 1.6, 0.8, 0.9)
    with M.at(4.1, -4.75, 0):
        M.box(0, 0.25, -0.1, 1.0, 0.5, 0.2, 't_stone')
        for x in (-0.4, 0.4):
            M.box(x, 0, -0.05, 0.08, 0.08, 1.4, 't_timber_dark')
        for z in (0.45, 0.95, 1.4):
            M.box(0, 0, z - 0.05, 0.95, 0.75, 0.06, 't_timber_dark')
            basket(M, 0, 0, z, r=0.34, h=0.08, top=['t_herb', 't_cloth_ochre', 't_cloth_red'][int(z * 2) % 3], n=10)
    M.collide(4.1, -4.75, 0, 1.0, 0.9, 1.5)
shop_herb.ao = 768


def display_case(M, x, y, w=2.3, d=0.85, h=0.95, r=None):
    """A jeweller's case: lacquered cabinet, a red-lined tray of goods, a
    light frame above (the glass is left to the imagination)."""
    r = r or random.Random(5)
    M.box(x, y, PH - 0.03, w, d, h - 0.05, 't_red')
    M.box(x, y, PH - 0.03, w + 0.08, d + 0.08, 0.14, 't_black_lac')
    M.box(x, y, PH + h - 0.1, w + 0.1, d + 0.1, 0.1, 't_black_lac')
    M.box(x, y - d / 2 - 0.01, PH + 0.2, w - 0.3, 0.05, h - 0.45, 't_black_lac')
    for sx in (-1, 1):
        M.box(x + sx * w * 0.25, y - d / 2 - 0.04, PH + 0.45, 0.14, 0.04, 0.1, 't_gild')
    zt = PH + h - 0.02
    M.box(x, y, zt - 0.02, w - 0.14, d - 0.14, 0.04, 't_cloth_red')
    zt += 0.01
    for sx in (-1, 1):
        for sy in (-1, 1):
            M.box(x + sx * (w / 2 - 0.02), y + sy * (d / 2 - 0.02), zt - 0.03, 0.05, 0.05, 0.42, 't_gild')
    for sy in (-1, 1):
        M.box(x, y + sy * (d / 2 - 0.02), zt + 0.36, w, 0.05, 0.05, 't_gild')
    for sx in (-1, 1):
        M.box(x + sx * (w / 2 - 0.02), y, zt + 0.36, 0.05, d, 0.05, 't_gild')
    for i in range(5):
        xx = x - w / 2 + 0.3 + (w - 0.6) * i / 4
        k = (i + r.randrange(3)) % 4
        if k == 0:
            ingot(M, xx, y, zt, 1.0)
        elif k == 1:
            bi_disc(M, xx, y, zt, 0.12)
        elif k == 2:
            M.lathe(xx, y, [(0.05, 0), (0.09, 0.08), (0.06, 0.16), (0.09, 0.2)], 't_gild', n=8, z=zt - 0.01)
        else:
            for j in range(3):
                M.lathe(xx - 0.08 + 0.08 * j, y + 0.05 * (j - 1), [(0.0, 0), (0.05, 0.04), (0.0, 0.08)],
                        ['t_jade', 't_paper', 't_red'][j], n=6, z=zt - 0.015)
    M.collide(x, y, PH, w + 0.1, d + 0.1, h + 0.4)


def curio_shelf(M, x, w, h, d=0.45, m='t_red_dull', r=None):
    """A curio cabinet (irregular compartments) on a wall frame's face, with
    vases, discs and coral in it."""
    r = r or random.Random(9)
    M.box(x, -d / 2 + 0.03, PH - 0.02, w, d, 0.14, m)
    M.box(x, -d / 2 + 0.03, PH + h - 0.12, w + 0.1, d + 0.06, 0.12, m)
    for sx in (-1, 1):
        M.box(x + sx * (w / 2 - 0.04), -d / 2 + 0.03, PH - 0.02, 0.08, d, h, m)
    M.box(x, -0.0, PH - 0.02, w, 0.06, h, 't_black_lac')
    levels = [PH + 0.12, PH + 0.75, PH + 1.35, PH + 1.95]
    for z in levels[1:]:
        M.box(x, -d / 2 + 0.03, z - 0.05, w - 0.04, d, 0.05, m)
    for k, z in enumerate(levels):
        if z + 0.55 > PH + h:
            break
        nx = 3 if k % 2 else 2
        for j in range(1, nx):
            M.box(x - w / 2 + w * j / nx + (0.15 if k % 2 else -0.1), -d / 2 + 0.03, z - 0.02, 0.05, d, 0.6, m)
        for j in range(nx):
            xx = x - w / 2 + w * (j + 0.5) / nx + (0.1 if k % 2 else 0)
            q = (j + k + r.randrange(2)) % 4
            if q == 0:
                vase(M, xx, -0.22, z, s=0.8, m=['t_glaze_green', 't_glaze_amber', 't_jade'][k % 3], n=8)
            elif q == 1:
                bi_disc(M, xx, -0.22, z, 0.15)
            elif q == 2:
                coral(M, xx, -0.22, z, 0.9)
            else:
                M.box(xx, -0.22, z - 0.01, 0.3, 0.22, 0.16, 't_black_lac', mt='t_gild')


def guardian(M, x, y, z=0.0, m='t_stone_grey'):
    """A small stone lion on a pedestal (seated, stylised)."""
    M.box(x, y, z - 0.1, 0.75, 0.75, 0.6, 't_stone')
    M.box(x, y, z + 0.45, 0.85, 0.85, 0.1, 't_stone')
    with M.at(x, y, z + 0.55):
        M.box(0, 0.1, 0, 0.44, 0.56, 0.2, m)                       # haunches
        M.frustum(0, -0.02, 0.18, 0.4, 0.32, 0.3, 0.26, 0.5, m)    # chest
        M.box(0, -0.12, 0.62, 0.36, 0.36, 0.3, m)                   # head
        M.box(0, -0.3, 0.64, 0.22, 0.12, 0.14, m)                   # muzzle
        M.lathe(0, -0.05, [(0.24, 0), (0.24, 0.12), (0.0, 0.16)], m, n=8, z=0.68)    # mane
        M.lathe(0.12, -0.22, [(0.09, 0), (0.1, 0.12), (0.0, 0.18)], m, n=8, z=-0.02)   # paw on a ball
    M.collide(x, y, 0, 0.85, 0.85, 1.6)


def shop_jewel(M):
    """The jeweller: blue glazed tiles and gilt, three display cases, a back
    counter with a balance, coral and jade, curio cabinets, guardian lions
    at the steps and a coin sign."""
    r = random.Random(41)
    s = shop_shell(M, tile='t_tile_blue', beam='t_red', col='t_red', paint='t_green_lac', sign='coin', sign_m='t_gild',
                   ridge_orn='chiwei', orn_m='t_gild', wall='t_plaster_rose', upper_wall='t_plaster_white')
    for x in (-3.2, 0.0, 3.2):
        display_case(M, x, -2.3, r=r)
    zt = counter(M, 0.0, 1.1, 7.0, d=0.9, h=0.95, top='t_black_lac', panel='t_red')
    scale(M, -2.6, 1.1, zt)
    coral(M, 2.4, 1.15, zt, 1.6)
    for i, x in enumerate((-1.6, -0.9, 0.9, 1.5)):
        M.box(x, 1.1, zt - 0.01, 0.34, 0.24, 0.18, ['t_black_lac', 't_red'][i % 2], mt='t_gild')
    M.lathe(0.0, 1.2, [(0.18, 0), (0.12, 0.1), (0.14, 0.3), (0.06, 0.55), (0.0, 0.62)], 't_jade', n=10, z=zt - 0.01)
    with inside(M, 'back'):
        for x in (-3.6, 3.6):
            curio_shelf(M, x, 2.2, 2.6, r=r)
        M.box(0, -0.04, PH + 0.6, 4.0, 0.08, 2.6, 't_red')                 # a painted screen panel
        M.box(0, -0.08, PH + 0.75, 3.7, 0.06, 2.3, 't_cloth_white')
        for i in range(3):
            M.prism(octagon(-1.0 + i * 1.0, PH + 1.9 - 0.25 * (i % 2), 0.32, 10), -0.12, -0.06,
                    ['t_jade', 't_cloth_red', 't_glaze_amber'][i], axis='y')
        M.box(0, -0.11, PH + 1.15, 3.4, 0.04, 0.06, 't_cloth_indigo')
    for sx in (-1, 1):
        M.collide(sx * 3.6, 3.2, PH, 2.2, 0.6, 2.6)
    for side in ('left', 'right'):
        with inside(M, side):
            M.box(0, -0.1, PH + 2.95, 5.0, 0.2, 0.12, 't_timber_dark')
            for i, x in enumerate((-1.6, 0.0, 1.6)):
                M.box(x, -0.04, PH + 1.1, 1.2, 0.08, 1.6, 't_red_dull')
                M.box(x, -0.08, PH + 1.2, 1.0, 0.04, 1.4, 't_cloth_white')
                emblem(M, ['coin', 'knot', 'lozenge'][i], x, PH + 1.9, s=1.1, m='t_gild', y0=-0.13, y1=-0.07)
    for sx in (-1, 1):
        guardian(M, sx * 4.45, -4.75)
        M.box(sx * 4.45, -4.25, -0.1, 0.6, 0.4, 0.4, 't_stone')       # tied to the platform
shop_jewel.ao = 768



# ================================================================== rows of shopfronts
@contextmanager
def inserted(M):
    """Parts made inside go in after the openings are cut (goods in a recess)."""
    n = len(M.parts['add'])
    yield
    new = M.parts['add'][n:]
    del M.parts['add'][n:]
    M.parts['ins'].extend(new)


GOODS = ('pottery', 'cloth', 'spice', 'tea', 'lantern', 'basket', 'fruit', 'metal')
SIGN_OF = {'pottery': 'jar', 'cloth': 'spool', 'spice': 'leaf', 'tea': 'cup', 'lantern': 'lantern', 'basket': 'knot',
           'fruit': 'bowl', 'metal': 'coin'}
GLAZES = ['t_pottery', 't_glaze_green', 't_glaze_amber', 't_pottery']
SPICES = ['t_cloth_red', 't_cloth_ochre', 't_herb', 't_glaze_amber', 't_earth_red', 't_straw']


def goods_row(M, kind, x, y, z, w, r, big=False):
    """Goods spread along a counter or shelf top at z, w wide, centred on (x, y)."""
    s = 1.25 if big else 1.0
    if kind == 'pottery':
        n = max(2, int(w / (0.42 * s)))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            if i % 2:
                vase(M, xx, y, z, s=0.6 * s + 0.2 * r.random(), m=r.choice(GLAZES), n=8)
            else:
                jar(M, xx, y, z, s=0.45 * s + 0.15 * r.random(), m=r.choice(GLAZES), lid=None, n=8)
    elif kind == 'cloth':
        n = max(1, int(w / 0.7))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            stack(M, xx, y, z, 0.55, 0.36, 2 + (i % 3), [r.choice(CLOTHS) for _ in range(4)], h=0.08, r=r)
    elif kind == 'spice':
        n = max(2, int(w / (0.38 * s)))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            sack(M, xx, y, z, r=0.15 * s, top=SPICES[(i + r.randrange(6)) % 6], n=8)
    elif kind == 'tea':
        n = max(2, int(w / 0.5))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            if i % 3 == 2:
                for j in range(3):
                    M.lathe(xx - 0.12 + 0.12 * j, y, [(0.035, 0), (0.06, 0.07)], 't_glaze_green', n=6, z=z - 0.01)
            else:
                for j in range(1 + i % 3):
                    M.box(xx, y, z + j * 0.08 - 0.01, 0.32, 0.22, 0.09, ['t_timber_dark', 't_cloth_ochre', 't_paper'][j % 3])
    elif kind == 'lantern':
        n = max(2, int(w / 0.5))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            m = ['t_lantern_red', 't_paper_lit'][i % 2]
            M.lathe(xx, y, [(0.08, 0), (0.15, 0.08), (0.16, 0.2), (0.12, 0.32), (0.06, 0.36)], m, n=8, z=z - 0.01)
    elif kind == 'basket':
        n = max(2, int(w / 0.55))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            M.lathe(xx, y, [(0.14, 0), (0.24, 0.16), (0.23, 0.18)], 't_straw', n=10, z=z - 0.01, mt='t_straw')
            if i % 2:
                M.lathe(xx, y, [(0.12, 0), (0.2, 0.13)], 't_straw', n=10, z=z + 0.14, mt='t_timber')
    elif kind == 'fruit':
        n = max(2, int(w / 0.55))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            M.box(xx, y, z - 0.01, 0.46, 0.34, 0.06, 't_straw')
            fm = ['t_glaze_green', 't_red', 't_glaze_amber'][i % 3]
            for j in range(3 if i % 3 else 2):
                if i % 3 == 0:            # long melons
                    M.lathe(xx - 0.1 + 0.2 * j, y, [(0.0, 0), (0.09, 0.03), (0.1, 0.12), (0.0, 0.2)], fm, n=6, z=z + 0.03,
                            sx=1.0, sy=1.6)
                else:
                    M.lathe(xx - 0.12 + 0.12 * j, y + 0.04 * (j % 2), [(0.0, 0), (0.06, 0.03), (0.06, 0.08), (0.0, 0.12)],
                            fm, n=6, z=z + 0.03)
    else:                                   # metal: bronze pots and mirrors
        n = max(2, int(w / 0.5))
        for i in range(n):
            xx = x - w / 2 + w * (i + 0.5) / n
            if i % 2:
                M.lathe(xx, y, [(0.1, 0), (0.16, 0.1), (0.15, 0.2), (0.17, 0.22)], 't_bronze', n=8, z=z - 0.01)
            else:
                M.box(xx, y, z - 0.01, 0.16, 0.12, 0.06, 't_timber_dark')
                M.prism(octagon(xx, z + 0.2, 0.15, 10), y - 0.02, y + 0.02, 't_bronze', axis='y')


CLOTHS = ['t_cloth_red', 't_cloth_indigo', 't_cloth_ochre', 't_cloth_green', 't_cloth_white', 't_blue_lac']


def shopfront(M, x, w, kind, r, zp, wall_m, post_m='t_timber_dark', front='awning', sign='board', two=False, cloth=None):
    """One unit's open front in the row's front wall frame (face at y = 0):
    a recess with shelves of goods, a counter, posts and a lintel, and an
    awning or a tiled pent eave, a signboard or a hanging emblem sign."""
    ow, oh, od = w - 0.7, 2.35, 1.7
    M.box(x, od / 2 - 0.2, zp, ow, od + 0.2, oh, 't_plaster_ochre', k='cut')
    with inserted(M):
        M.box(x, od - 0.05, zp - 0.02, ow + 0.04, 0.1, oh + 0.04, 't_timber_dark')        # boarded back of the recess
        for zz in (zp + 0.95, zp + 1.55):
            M.box(x, od - 0.25, zz, ow - 0.1, 0.42, 0.05, 't_timber_dark')
            goods_row(M, kind, x, od - 0.26, zz + 0.05, ow - 0.5, r)
        for sx in (-1, 1):
            M.box(x + sx * (ow / 2 - 0.05), od - 0.25, zp - 0.02, 0.06, 0.42, 1.65, 't_timber_dark')
        door = 0.95
        cw = ow - door
        cx = x - ow / 2 + cw / 2 if r.random() < 0.5 else x + ow / 2 - cw / 2
        M.box(cx, 0.06, zp - 0.02, cw, 0.6, 0.9, 't_timber', mt='t_black_lac')
        M.box(cx, -0.23, zp + 0.18, cw - 0.2, 0.04, 0.5, 't_red_dull' if kind != 'cloth' else 't_cloth_indigo')
        goods_row(M, kind, cx, 0.06, zp + 0.88, cw - 0.4, r, big=True)
    # posts, lintel and a fretwork frieze under it
    for sx in (-1, 1):
        M.box(x + sx * (w / 2 - 0.0), -0.08, zp - 0.05, 0.26, 0.2, oh + 0.45, post_m)
    M.box(x, -0.07, zp + oh, w, 0.2, 0.26, post_m)
    with inserted(M):
        M.box(x, -0.04, zp + oh - 0.26, ow + 0.04, 0.1, 0.06, post_m)
        nb = int(ow / 0.3)
        for i in range(1, nb):
            M.box(x - ow / 2 + ow * i / nb, -0.04, zp + oh - 0.24, 0.04, 0.08, 0.27, post_m)
    zt = zp + oh + 0.26
    if front == 'awning':
        T.awning(M, x, zt + 0.72, w - 0.3, d=1.35, cloth=cloth or r.choice(CLOTHS), drop=0.55)
    elif front == 'eave':                    # a tiled pent eave between the storeys
        T.roof(M, 'shed', x, -0.55, zt + 0.35, w + 0.1, 1.5, 0.4, tile='t_tile_grey', t=0.16)
        for sx in (-1, 1):
            px = x + sx * (w / 2 - 0.2)
            M.prism([(0.02, zt - 0.2), (-0.95, zt + 0.35), (-0.95, zt + 0.42), (0.02, zt + 0.42)], px - 0.06, px + 0.06,
                    post_m, axis='x')
    if 'board' in sign:
        T.signboard(M, x, zt + 0.04, min(2.2, w - 1.4), 0.5, r=r, chars=2 + (w > 5))
    if 'hang' in sign:
        hanging_sign(M, x + w / 2 - 0.3, zt + (0.1 if front == 'eave' else 0.4), SIGN_OF[kind], out=1.0, w=0.5, h=0.85)
    if 'banner' in sign:
        hanging_sign(M, x + w / 2 - 0.3, zt + 0.45, SIGN_OF[kind], out=1.0, w=0.5, h=1.5, cloth=r.choice(CLOTHS),
                     tassel=False)
    return zt


ROWS = {
    # segments: (units, storeys, roof kind, tile); unit goods; covers; signs
    0: dict(segs=[(2, 1, 'gable', 't_tile_grey'), (1, 2, 'xieshan', 't_tile_grey'), (1, 1, 'gable', 't_tile_dark')],
            goods=['pottery', 'spice', 'tea', 'basket'], wall='t_earth_light', seed=301),
    1: dict(segs=[(1, 2, 'gable', 't_tile_dark'), (1, 1, 'gable', 't_tile_grey'), (1, 2, 'xieshan', 't_tile_green')],
            goods=['cloth', 'fruit', 'lantern'], wall='t_plaster_white', seed=302),
    2: dict(segs=[(2, 1, 'gable', 't_tile_grey'), (1, 2, 'gable', 't_tile_dark'), (2, 1, 'gable', 't_tile_grey')],
            goods=['metal', 'spice', 'tea', 'fruit', 'pottery'], wall='t_earth', seed=303),
    3: dict(segs=[(1, 1, 'gable', 't_tile_grey'), (2, 2, 'xieshan', 't_tile_grey'), (1, 1, 'gable', 't_tile_dark')],
            goods=['basket', 'lantern', 'cloth', 'metal'], wall='t_plaster_ochre', seed=304),
}


def shoprow(M, k):
    """A row of joined shopfronts, 22 m long, its block 5.6 m deep (y from
    -2.6 to 3) on a plinth; roofs by segment, open counters on the street."""
    cfg = ROWS[k]
    r = random.Random(cfg['seed'])
    L_, y0, y1 = 22.0, -2.6, 3.0
    D = y1 - y0
    yc = (y0 + y1) / 2
    zp = 0.25
    units = sum(u for u, *_ in cfg['segs'])
    uw = L_ / units
    M.box(0, yc - 0.3, -0.5, L_ + 0.5, D + 1.1, zp + 0.5, 't_stone', mt='t_paving')               # plinth and kerb
    # one ground-storey block and one dado for the whole row (no coplanar seams between segments)
    M.box(0, yc, zp - 0.05, L_ + 0.02, D, 3.55 + 0.08, cfg['wall'])
    M.box(0, yc, zp - 0.05, L_ + 0.1, D + 0.08, 0.7, 't_brick_grey')
    xs = -L_ / 2
    ui = 0
    covers = ['awning', 'none']
    for si, (nu, st, kind, tile) in enumerate(cfg['segs']):
        sw = nu * uw
        sx = xs + sw / 2
        H = 3.55 if st == 1 else 6.3
        zw = zp + H
        wall = cfg['wall'] if st == 1 else ('t_plaster_white' if cfg['wall'] != 't_plaster_white' else 't_plaster_ochre')
        if st == 2:                                                  # the upper storey on the row block
            M.box(sx, yc, zp + 3.3, sw + 0.02, D, H - 3.3 + 0.08, wall)
        with M.at(sx, yc, 0):
            with M.side(sw, D, 0):
                for j in range(nu):
                    ux = -sw / 2 + uw * (j + 0.5)
                    g = cfg['goods'][ui]
                    shopfront(M, ux, uw, g, r, zp, wall, front=covers[(ui + k) % 2] if st == 1 else 'eave',
                              sign=[('board', 'hang'), ('board',), ('banner',)][(ui + k) % 3] if st == 1 else ('hang',))
                    ui += 1
                if st == 2:
                    zu = zp + 3.55
                    M.box(0, -0.05, zu - 0.05, sw + 0.05, 0.16, 0.22, 't_timber_dark')
                    nwin = max(1, int(sw / 2.6))
                    for j in range(nwin):
                        T.lattice_window(M, -sw / 2 + sw * (j + 0.5) / nwin, zu + 0.65, 1.5, 1.25, 'bars', gap=0.2)
                    T.signboard(M, 0, zw - 0.75, min(2.6, sw - 1.0), 0.5, r=r, chars=3) if nwin > 1 else None
                    for sx2 in (-1, 1):
                        T.wall_lantern(M, sx2 * (sw / 2 - 0.35), zu + 1.9)
            # back wall: small high windows
            with M.side(sw, D, 2):
                for j in range(nu):
                    T.lattice_window(M, -sw / 2 + uw * (j + 0.5), zp + 1.7, 0.8, 0.6, 'bars', gap=0.2)
            # row ends: a window and a frame
            for side in (1, 3):
                if (side == 3 and si == 0) or (side == 1 and si == len(cfg['segs']) - 1):
                    with M.side(sw, D, side):
                        T.lattice_window(M, 0.6, zp + 1.3, 1.0, 1.0, 'bars', gap=0.2)
                        M.box(-D / 2 + 0.1, -0.04, zp + 0.6, 0.2, 0.12, H - 0.6, 't_timber_dark')
                        M.box(D / 2 - 0.1, -0.04, zp + 0.6, 0.2, 0.12, H - 0.6, 't_timber_dark')
        # the segment's roof
        over = 0.9
        if kind == 'gable':
            T.roof(M, 'gable', sx, yc, zw, sw + 0.5, D + 2 * over, 1.9 + 0.35 * st, tile=tile, over=over,
                   body=(sw - 0.02, D, wall), res=0, ornament='simple')
        else:
            T.roof(M, 'xieshan', sx, yc, zw, sw + 2 * over, D + 2 * over, 2.3, tile=tile, over=over, res=0)
        xs += sw
    M.collide(0, yc, 0, L_ + 0.2, D + 0.3, 6.2)


BUILDERS = {'shop_weapon': shop_weapon, 'shop_tailor': shop_tailor, 'shop_herb': shop_herb, 'shop_jewel': shop_jewel}
for _k in ROWS:
    BUILDERS['shoprow_%d' % _k] = (shoprow, (_k,))
