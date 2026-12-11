"""The landmarks of Constantinople and its street furniture.

Each one stands where the city plan already has a building of that size, and
keeps that building's walk-through plan (the colliders are taken over from
it), so roads, courts and gateways stay where the game expects them.  The
designs are the project's own, drawn from Byzantine and Ottoman-era building
habits: banded masonry, domes on windowed drums, arcades, lead and tile.
"""
import math, random, json, os, copy
import citylib as L
from parts import *
from walls import slit, flag, banded_lathe, ring

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = json.load(open(os.path.join(HERE, '..', '..', '..', 'pc', 'assets', 'architecture', 'architecture.json')))


def keep_plan(M, old):
    """Take over the walk-through plan of the building this one replaces."""
    M.colliders = copy.deepcopy(OLD[old]['colliders'])


class Frames:
    """Wall frames that can be entered more than once."""
    def __init__(self, M, ps):
        self.M, self.ps = M, ps

    def __len__(self):
        return len(self.ps)

    def __getitem__(self, i):
        return self.M.at(*self.ps[i])

    def __iter__(self):
        return (self.M.at(*p) for p in self.ps)


def facets(M, x, y, r, n, a0=0.0):
    """Wall frames on the sides of an n-sided drum (corner radius r): x runs
    along the side, -y points out of it."""
    ap = r * math.cos(math.pi / n)
    ps = []
    for i in range(n):
        a = a0 + TAU * (i + 0.5) / n
        ps.append((x + ap * math.cos(a), y + ap * math.sin(a), 0, a + math.pi / 2))
    return Frames(M, ps)


def finial(M, x, y, z, s=1.0, m='gild'):
    M.lathe(x, y, [(0.1 * s, -0.2), (0.24 * s, 0.3 * s), (0.08 * s, 0.7 * s), (0.2 * s, 1.1 * s), (0.0, 1.9 * s)], m, n=8, z=z)


def drum_dome(M, x, y, z, r, h, n=16, stone='limestone', roof='lead', windows=0, rise=0.85, lit=2, wz=None, a0=0.0):
    """A dome on a drum; windows on every (n / windows)-th side."""
    M.lathe(x, y, [(r, 0), (r, h)], stone, n=n, z=z, a0=a0)
    M.lathe(x, y, [(r + 0.02, 0), (r + 0.3, 0.2), (r + 0.3, 0.42)], 'marble', n=n, z=z + h - 0.2, a0=a0)
    if windows:
        fr = facets(M, x, y, r, n, a0)
        step = n // windows
        w = min(1.1, 2 * r * math.sin(math.pi / n) * 0.55)
        for j, i in enumerate(range(0, n, step)):
            with fr[i]:
                window(M, 0, z + (wz if wz is not None else h * 0.28), w, h * 0.34, 'round', depth=0.4, mull=None, sill=None,
                       glass='glass_lit' if (lit and j % lit == 0) else 'glass', surround='marble', sw=0.12)
    M.dome(x, y, z + h + 0.15, r + 0.12, roof, n=n, rings=6, rise=rise)


# ------------------------------------------------------------ great church
def minaret(M, x, y, base, r, H, v):
    """A slender tower with galleries; four of them, no two alike."""
    stone = ['limestone', 'ashlar', 'limestone_d', 'limestone'][v]
    n = [16, 12, 8, 20][v]
    gal = [(0.62, 0.86), (0.5, 0.7, 0.9), (0.8,), (0.46, 0.84)][v]
    with M.at(x, y):
        if v % 2 == 0:
            M.box(0, 0, -1.2, base, base, 7.2, stone)
        else:
            banded(M, 0, 0, -1.2, base, base, 7.2, stone, 'brick', 1.5, 0.4)
        M.box(0, 0, 5.8, base + 0.36, base + 0.36, 0.4, 'marble')
        M.frustum(0, 0, 6.1, base - 0.2, base - 0.2, 2 * r * 0.8, 2 * r * 0.8, 3.2, stone if v != 2 else 'lead')
        z0 = 8.6
        h = H - z0
        if v == 1:
            banded_lathe(M, 0, 0, z0, r, h, n, stone, 'brick', 2.6, 0.4, taper=r * 0.12)
        elif v == 3:
            banded_lathe(M, 0, 0, z0, r, h, n, stone, 'marble', 5.0, 0.5, taper=r * 0.1)
        else:
            M.lathe(0, 0, [(r, 0), (r * 0.9, h)], stone, n=n, z=z0)
        for g in gal:
            gz = z0 + h * g
            M.lathe(0, 0, [(r * 0.5, -0.5), (r * 1.25, 0.5), (r * 1.6, 0.8), (r * 1.75, 1.3), (r * 1.75, 1.5)],
                    'marble' if v == 1 else 'limestone', n=n, z=gz, a0=0.013)   # edges off the shaft's
            M.lathe(0, 0, [(r * 1.64, 0), (r * 1.64, 1.1), (r * 1.72, 1.12), (r * 1.72, 1.26)], 'marble', n=n, z=gz + 1.3)
        M.lathe(0, 0, [(r * 0.78, 0), (r * 0.74, 3.2)], stone, n=n, z=H - 0.1)
        M.lathe(0, 0, [(r * 0.76, 0), (r * 0.98, 0.25), (r * 0.98, 0.5)], 'marble', n=n, z=H + 2.8)
        top = H + 3.2
        if v == 0:
            M.lathe(0, 0, [(r * 0.95, 0), (r * 0.88, 0.4), (0.0, 9.5)], 'lead', n=n, z=top)
            finial(M, 0, 0, top + 9.3, 1.3)
        elif v == 1:
            M.lathe(0, 0, [(r * 0.85, 0), (r * 1.06, 0.9), (r * 0.95, 1.9), (r * 0.42, 3.4), (0.0, 5.4)], 'lead', n=n, z=top)
            finial(M, 0, 0, top + 5.2, 1.5)
        elif v == 2:
            M.lathe(0, 0, [(r * 1.12, 0), (r * 1.0, 0.3), (0.0, 6.0)], 'roofclay_o', n=n, z=top)
            finial(M, 0, 0, top + 5.8, 1.1)
        else:
            M.lathe(0, 0, [(r * 0.92, 0), (r * 0.55, 3.2), (0.0, 11.5)], 'verdigris', n=n, z=top)
            finial(M, 0, 0, top + 11.3, 1.2)
        fr = facets(M, 0, 0, r * 0.97, n)
        for j, i in enumerate((n * 3 // 4, n // 4, n * 3 // 4)):
            with fr[i]:
                M.box(0, -0.02, z0 + h * (0.14 + 0.2 * j), 0.26, 0.14, 1.3, 'dark')


def great_church(M):
    cy, S, U = 14.0, 42.0, 26.0
    stone, brick = 'limestone', 'brick'
    with M.at(0, cy):
        M.frustum(0, 0, -1.2, S + 1.2, S + 1.2, S, S, 2.6, 'ashlar')
        banded(M, 0, 0, 1.2, S, S, 12.8, stone, brick, 1.7, 0.45)
        M.box(0, 0, 13.85, S + 0.7, S + 0.7, 0.45, 'marble')
        M.box(0, 0, 14.2, S - 0.6, S - 0.6, 0.5, 'lead')
        banded(M, 0, 0, 14.0, U, U, 10.0, stone, brick, 1.7, 0.45)
        M.box(0, 0, 23.85, U + 0.7, U + 0.7, 0.45, 'marble')
        M.frustum(0, 0, 24.2, U - 0.4, U - 0.4, 24.4, 24.4, 1.4, 'lead')
        R = 12.0
        M.lathe(0, 0, [(R + 0.5, 0), (R + 0.5, 0.7)], 'marble', n=32, z=25.1)
        banded_lathe(M, 0, 0, 25.6, R, 4.6, 32, stone, brick, 1.4, 0.35)
        M.lathe(0, 0, [(R + 0.1, 0), (R + 0.55, 0.3), (R + 0.55, 0.62)], 'marble', n=32, z=30.0)
        for i, fr in enumerate(facets(M, 0, 0, R, 32)):
            with fr:
                if i % 2 == 0:
                    window(M, 0, 26.6, 1.1, 1.9, 'round', depth=0.5, surround='marble', sw=0.18, mull=None, sill=None,
                           glass='glass_lit' if i % 4 == 0 else 'glass')
                else:
                    M.box(0, -0.25, 25.4, 0.9, 1.3, 5.0, stone, mt='lead')
        M.dome(0, 0, 30.4, R + 0.3, 'lead', n=32, rings=8, rise=0.82)
        for s in range(4):                                      # a half dome leaning on each side
            with M.side(U, U, s):
                M.lathe(0, 0, [(7.9, 0), (7.9, 3.1)], stone, n=24, z=14.4)
                M.lathe(0, 0, [(7.92, 0), (8.2, 0.25), (8.2, 0.5)], 'marble', n=24, z=17.2)
                M.dome(0, 0, 17.6, 7.95, 'lead', n=24, rings=6, rise=0.72, finial=None)
                fr = facets(M, 0, 0, 7.9, 24)
                for i in (13, 15, 17, 19, 21):
                    with fr[i]:
                        window(M, 0, 15.2, 0.9, 1.2, 'round', depth=0.4, mull=None, sill=None, surround='marble', sw=0.14,
                               glass='glass_lit' if i == 17 else 'glass')
                for x in (-10.6, 10.6):
                    window(M, x, 16.8, 1.5, 3.2, 'round', depth=0.5, surround='marble', sw=0.25, bars=1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                drum_dome(M, sx * 17.0, sy * 17.0, 14.4, 3.3, 2.3, 12, stone, 'lead', windows=4, rise=0.9, lit=2)
        xs = spread(S, 7, 2.0)
        step = xs[1] - xs[0]
        for s in range(4):
            with M.side(S, S, s):
                for i in range(8):
                    bx = xs[0] - step / 2 + step * i
                    if s == 0 and abs(bx) < 12:
                        continue
                    M.box(bx, -0.2, -1.0, 1.1, 0.9, 15.0, stone, mt='lead')
                for j, x in enumerate(xs):
                    window(M, x, 9.3, 1.4, 1.8, 'round', depth=0.5, surround=brick, sw=0.25, bars=1,
                           glass='glass_lit' if (j + s) % 3 == 0 else 'glass')
                    if s != 0 or abs(x) > 12:
                        window(M, x, 3.4, 1.7, 3.0, 'round', depth=0.6, surround='marble', sw=0.3, bars=2)
                if s == 0:
                    door(M, 0, 3.6, 4.4, 'round', depth=1.4, leaf='wood_dark', surround='marble', sw=0.55, front=0.3)
                    for x in (-9.2, 9.2):
                        door(M, x, 2.6, 3.4, 'round', depth=1.1, leaf='wood_dark', surround='marble', sw=0.4, front=0.3)
                        M.box(x * 0.52, -0.05, 2.6, 1.5, 0.18, 2.4, 'porphyry' if x < 0 else 'verde')
                        M.box(x * 0.52, -0.02, 2.4, 1.9, 0.14, 2.8, 'marble')
                    for x in (-3.3, 3.3):
                        lantern(M, x, 5.4)
    # the atrium: walls, a gateway, a fountain under a canopy
    Hc = 9.2
    for s in (-1, 1):
        banded(M, s * 21.0, -24.5, -1.2, 1.4, 35.0, Hc + 1.2, stone, brick, 1.7, 0.45)
        M.box(s * 21.0, -24.5, Hc - 0.1, 1.9, 35.5, 0.35, 'marble')
        for y in spread(34.0, 6, 0.8):
            M.frustum(s * 21.0, -24.0 + y + 2.75, Hc + 0.2, 1.0, 1.0, 0.0, 0.0, 0.7, 'lead')
        with M.at(s * 20.3, -24.0, 0, -s * math.pi / 2):
            for c in spread(34.0, 6, 0.8):
                M.prism(L.arch(4.3, 3.8, 'round', x0=c, z0=0.0), -0.3, 0.5, 'plaster_cream', k='cut')
            for c in (-8.5, 8.5):
                lantern(M, c - 0.05, 6.9)
        banded(M, s * 12.7, -41.0, -1.2, 16.6, 1.4, Hc + 1.2, stone, brick, 1.7, 0.45)
        M.box(s * 12.7, -41.0, Hc - 0.1, 16.9, 1.9, 0.35, 'marble')
        with M.at(s * 12.7, -41.7):
            for c in spread(15.0, 3, 0.6):
                M.prism(L.arch(3.4, 3.6, 'round', x0=c + s * 0.6, z0=0.0), -0.3, 0.45, 'plaster_cream', k='cut')
        M.box(s * 22.2, -4.4, -1.2, 1.6, 3.0, 9.0, stone)
    M.box(0, -41.0, -1.2, 12.4, 2.6, 12.4, 'ashlar')
    M.prism(L.arch(10.0, 4.5, 'round', x0=0, z0=-1.3), -42.45, -39.55, 'marble')
    M.prism(L.arch(8.6, 4.5, 'round', x0=0, z0=-1.3), -43.0, -39.0, 'marble', k='cut')
    M.box(0, -41.0, 11.0, 13.0, 3.1, 0.4, 'marble')
    M.gable(0, -41.0, 11.3, 13.2, 3.2, 1.5, 'roofclay', along='x', infill=(2.5, 12.2, 'ashlar'))
    with M.at(0, -42.3):
        M.box(0, -0.05, 8.6, 5.0, 0.2, 1.3, 'marble')
        M.box(0, -0.09, 8.8, 4.4, 0.2, 0.9, 'porphyry')
        M.box(0, -0.12, 9.15, 3.6, 0.2, 0.2, 'gild')
    for s in (-1, 1):
        M.light(s * 3.2, -43.2, 5.0, reach=14)
    M.box(0, -24.2, -0.5, 40.4, 34.4, 0.55, 'paving')
    with M.at(0, -24.0):
        a0 = TAU / 16
        M.lathe(0, 0, [(2.8, 0), (2.8, 0.42)], 'marble', n=8, z=-0.1, a0=a0)
        M.lathe(0, 0, [(1.9, 0), (2.05, 0.7)], 'marble', n=8, z=0.25, a0=a0)
        M.lathe(0, 0, [(1.75, 0), (1.75, 0.14)], 'water', n=8, z=0.86, a0=a0)
        M.lathe(0, 0, [(0.3, 0), (0.22, 1.1), (0.5, 1.25), (0.12, 1.45)], 'marble', n=8, z=0.9)
        for i in range(8):
            a = TAU * i / 8
            column(M, 2.42 * math.cos(a), 2.42 * math.sin(a), 0.3, 3.25, r=0.16, m='verde' if i % 2 else 'porphyry', n=8)
        M.lathe(0, 0, [(2.78, 0), (2.78, 0.45), (2.9, 0.47), (2.9, 0.6)], 'marble', n=8, z=3.4, a0=a0)
        M.dome(0, 0, 3.95, 2.6, 'lead', n=16, rings=5, rise=0.8)
    minaret(M, -23.6, -4.4, 4.5, 1.75, 53.0, 0)
    minaret(M, 23.6, -4.4, 4.5, 1.75, 53.0, 1)
    minaret(M, -23.6, -41.4, 4.0, 1.55, 44.6, 2)
    minaret(M, 23.6, -41.4, 4.0, 1.55, 44.6, 3)
    keep_plan(M, 'grand_mosque')


great_church.ao = 1024


# ------------------------------------------------------------------ chapel
def chapel(M):
    r = random.Random(11)
    S, H = 14.0, 9.0
    stone, brick = 'limestone_d', 'brick_p'
    M.box(0, -1.2, -0.5, 19.8, 22.4, 0.55, 'paving')
    banded(M, 0, 0, -1.0, S, S, H + 1.0, stone, brick, 1.3, 0.35)
    M.box(0, 0, H - 0.1, S + 0.5, S + 0.5, 0.35, 'limestone')
    M.box(0, 0, H + 0.1, S - 0.4, S - 0.4, 0.3, 'lead')
    M.gable(0, 0, H + 0.2, S + 0.6, 6.4, 2.0, 'roofclay', along='x', infill=(6.0, S, stone))
    M.gable(0, 0, H + 0.2, 6.4, S + 0.6, 2.0, 'roofclay', along='y', infill=(6.0, S, stone))
    drum_dome(M, 0, 0, H + 1.0, 3.6, 4.2, 8, stone, 'roofclay_o', windows=8, rise=0.85, lit=3, wz=1.7, a0=TAU / 16)
    with M.at(0, 7.0):                                         # the apse
        M.lathe(0, 0, [(3.3, 0), (3.3, 7.8)], stone, n=12, z=-1.0)
        M.lathe(0, 0, [(3.32, 0), (3.6, 0.2), (3.6, 0.4)], 'limestone', n=12, z=6.5)
        M.lathe(0, 0, [(3.7, 0), (0.0, 2.3)], 'roofclay', n=12, z=6.8)
        fr = facets(M, 0, 0, 3.3, 12)
        for i in (1, 2, 3, 4):
            with fr[i]:
                window(M, 0, 2.6, 0.7, 2.0, 'round', depth=0.4, mull=None, surround=brick, sw=0.15,
                       glass='glass_lit' if i in (2, 3) else 'glass')
    for s in (1, 3):
        with M.side(S, S, s):
            for x in (-4.3, 4.3):
                window(M, x, 3.0, 1.1, 2.4, 'round', depth=0.45, surround=brick, sw=0.22, bars=1)
            window(M, 0, 3.4, 1.5, 3.4, 'round', depth=0.45, surround='marble', sw=0.25, bars=2, glass='glass_lit')
    with M.side(S, S, 0):
        door(M, 0, 2.2, 3.0, 'round', depth=0.6, leaf='wood_oxblood', surround='marble', sw=0.4)
        for x in (-4.6, 4.6):
            window(M, x, 2.4, 1.0, 1.6, 'round', depth=0.4, surround=brick, sw=0.2, bars=1, grille=True)
        for x in (-2.2, 2.2):
            lantern(M, x, 4.3)
    for x in (-5.4, -1.8, 1.8, 5.4):                            # the porch
        column(M, x, -11.3, 0.03, 3.65, r=0.22, m='marble' if abs(x) > 2 else 'verde', n=10)
    M.box(0, -11.3, 3.6, 13.6, 0.7, 0.9, stone)
    M.box(0, -11.3, 4.42, 13.9, 0.85, 0.2, brick)
    for sx in (-1, 1):
        M.box(sx * 6.45, -9.1, 3.6, 0.6, 4.6, 0.9, stone)
    M.prism([(-12.3, 4.5), (-6.9, 6.0), (-6.9, 6.2), (-12.3, 4.7)], -7.4, 7.4, 'roofclay', axis='x', mb='wood_dark')
    with M.at(9.4, 4.6):                                       # the bell tower
        banded(M, 0, 0, -1.0, 2.8, 2.8, 10.0, stone, brick, 1.3, 0.35)
        M.box(0, 0, 8.9, 3.1, 3.1, 0.3, 'limestone')
        banded(M, 0, 0, 9.0, 2.2, 2.2, 15.2, stone, brick, 2.0, 0.3)
        M.box(0, 0, 24.0, 2.9, 2.9, 0.3, 'limestone')
        M.box(0, 0, 24.2, 2.6, 2.6, 4.0, stone)
        M.prism(L.arch(1.1, 1.7, 'round', x0=0, z0=24.9), -1.7, 1.7, 'limestone', k='cut')
        M.prism(L.arch(1.1, 1.7, 'round', x0=0, z0=24.9), -1.7, 1.7, 'limestone', k='cut', axis='x')
        M.lathe(0, 0, [(0.44, 0), (0.38, 0.3), (0.2, 0.6), (0.08, 0.78)], 'bronze', n=8, z=25.6, k='ins')
        M.box(0, 0, 26.3, 0.06, 0.06, 1.6, 'iron', k='ins')
        M.box(0, 0, 28.1, 3.0, 3.0, 0.3, 'limestone')
        M.hip(0, 0, 28.35, 3.5, 3.5, 3.2, 'roofclay_p', ridge=0)
        finial(M, 0, 0, 31.4, 0.9)
        with M.side(2.2, 2.2, 0):
            M.box(0, -0.02, 13.0, 0.24, 0.14, 1.2, 'dark')
            M.box(0, -0.02, 19.0, 0.24, 0.14, 1.2, 'dark')
    pot(M, -6.2, -8.0, 0.04, 1.4, tall=True)
    pot(M, 6.2, -8.0, 0.04, 1.4, tall=True)
    keep_plan(M, 'small_mosque')


# ------------------------------------------------------------- market hall
def shop_bay(M, r, x, w, hs, kind, depth=1.3, wall='plaster_cream', goods=True, z0=0.06):
    """A shop opening in a wall frame: a recess with a counter, a shelf and wares."""
    M.prism(L.arch(w, hs, kind, x0=x, z0=z0), -0.3, depth, wall, k='cut')
    M.box(x, 0.5, -0.05, w - 0.6, 0.6, 0.92, 'wood_raw', k='ins', mt='wood_dark')
    M.box(x, depth - 0.12, 1.5, w - 0.4, 0.3, 0.08, 'wood_dark', k='ins')
    if goods:
        cols = ['cloth_red', 'cloth_blue', 'cloth_sand', 'cloth_green', 'terracotta', 'bronze', 'tile_turq', 'wood_ochre']
        n = max(2, int((w - 0.8) / 0.55))
        for i in range(n):
            gx = x - (w - 0.9) / 2 + (w - 0.9) * (i + 0.5) / n
            if r.random() < 0.8:
                M.box(gx, depth - 0.14, 1.55, 0.32, 0.22, r.uniform(0.2, 0.42), r.choice(cols), k='ins')
            if r.random() < 0.6:
                M.box(gx, 0.5, 0.84, 0.3, 0.34, r.uniform(0.1, 0.3), r.choice(cols), k='ins')


def market_hall(M):
    r = random.Random(21)
    W, D, H = 48.0, 15.0, 7.4
    stone, brick = 'limestone', 'brick_d'
    M.box(0, 0, -0.5, W + 2.4, D + 3.2, 0.55, 'paving')
    banded(M, 0, 0, -1.0, W, D, H + 1.0, stone, brick, 1.5, 0.4)
    M.box(0, 0, H - 0.1, W + 0.5, D + 0.5, 0.35, 'limestone')
    M.box(0, 0, H + 0.15, W - 0.5, D - 0.5, 0.3, 'lead')
    M.prism(L.arch(7.0, 0.4, 'round', x0=0, z0=H - 0.05, n=8), -W / 2 + 1.2, W / 2 - 1.2, 'lead', axis='x')
    for j, x in enumerate(spread(W, 5, 3.0)):
        M.lathe(x, 0, [(3.0, 0), (3.0, 3.8)], stone, n=12, z=H + 1.0)
        M.lathe(x, 0, [(3.02, 0), (3.3, 0.2), (3.3, 0.4)], 'marble', n=12, z=H + 4.5)
        M.dome(x, 0, H + 4.85, 3.1, 'lead', n=12, rings=5, rise=0.8)
        fr = facets(M, x, 0, 3.0, 12)
        for i in (2, 3, 8, 9):
            with fr[i]:
                window(M, 0, H + 3.0, 0.7, 0.8, 'round', depth=0.35, mull=None, sill=None, surround=brick, sw=0.1,
                       glass='glass_lit' if (i + j) % 2 else 'glass')
    xs = spread(W, 8, 1.5)
    for s in (0, 2):
        with M.side(W, D, s):
            for j, x in enumerate(xs):
                shop_bay(M, r, x, 4.0, 2.6, 'pointed' if s == 0 else 'round', 1.3)
                if (j + s) % 3 != 1:
                    awning(M, r, x, 5.75, 4.6, d=1.7)
                else:
                    sign(M, r, x + 2.5, 5.2)
            for j in range(1, 8, 2):
                lantern(M, (xs[j - 1] + xs[j]) / 2, 4.6)
            street_props(M, r, W - 4, -0.6, 5)
    for s in (1, 3):
        with M.side(W, D, s):
            M.box(0, -0.6, -1.0, 7.4, 1.6, H + 2.8, stone)
            M.box(0, -0.6, H + 1.7, 7.8, 2.0, 0.35, 'marble')
            with M.at(0, -1.4):
                door(M, 0, 3.4, 3.4, 'pointed', depth=0.9, leaf='wood_dark', surround='marble', sw=0.45, step=False)
                M.box(0, -0.05, 7.0, 3.4, 0.2, 1.0, 'tile_blue' if s == 1 else 'tile_turq')
                M.box(0, -0.02, 6.85, 3.9, 0.14, 1.3, 'marble')
                merlons(M, -3.6, 3.6, 0.36, H + 2.0, stone, 0.9, 0.6, 1.0, 0.6, cap='limestone')
                for x in (-2.6, 2.6):
                    lantern(M, x, 4.4)
    keep_plan(M, 'bazaar')


market_hall.ao = 1024


# ------------------------------------------------------------ caravanserai
def caravanserai(M):
    r = random.Random(31)
    O, Dp, H = 34.0, 9.6, 10.2
    I = O - 2 * Dp
    c = (O - Dp) / 2
    stone, brick = 'rubble', 'brick'
    M.box(0, -0.6, -0.5, O + 1.6, O + 2.8, 0.55, 'paving')
    for s in (-1, 1):
        banded(M, 0, s * c, -1.0, O, Dp, H + 1.0, stone, brick, 1.6, 0.4)
        banded(M, s * c, 0, -1.0, Dp, I + 0.3, H + 1.0, stone, brick, 1.6, 0.4)
        M.box(0, s * c, H - 0.1, O + 0.5, Dp + 0.5, 0.35, 'limestone')
        M.box(s * c, 0, H - 0.1, Dp + 0.5, I + 0.9, 0.35, 'limestone')
        M.box(0, s * c, H + 0.15, O - 0.5, Dp - 0.5, 0.3, 'lead')
        M.box(s * c, 0, H + 0.15, Dp - 0.5, I + 0.7, 0.3, 'lead')
        for t in (-6.1, 0, 6.1):
            drum_dome(M, t, s * c, H + 0.3, 2.2, 0.9, 12, stone, 'lead', rise=0.75)
            drum_dome(M, s * c, t, H + 0.3, 2.2, 0.9, 12, stone, 'lead', rise=0.75)
        for s2 in (-1, 1):
            drum_dome(M, s * c, s2 * c, H + 0.3, 2.9, 1.3, 12, stone, 'lead', rise=0.8)
    for s in range(4):
        with M.side(I, I, s):                                  # the court's two tiers of arches
            with M.at(0, 0, 0, math.pi):
                for x in spread(I, 4, 0.5):
                    M.prism(L.arch(2.9, 2.3, 'round', x0=x, z0=0.1), -0.3, 2.2, 'plaster_cream', k='cut')
                    M.prism(L.arch(2.9, 1.8, 'pointed', x0=x, z0=5.3), -0.3, 2.2, 'plaster_cream', k='cut')
                    M.box(x, 0.12, 5.2, 3.1, 0.08, 1.0, 'wood_dark', k='ins')
        with M.side(O, O, s):
            xs = spread(O, 7, 1.5)
            for j, x in enumerate(xs):
                if s == 0 and abs(x) < 4.5:
                    continue
                window(M, x, 6.5, 0.9, 1.3, 'round', depth=0.4, surround=brick, sw=0.2, mull='wood_dark', bars=1,
                       transom=False, glass='glass_lit' if (j + s) % 4 == 0 else 'dark')
            for i in range(8):
                bx = xs[0] - (xs[1] - xs[0]) / 2 + (xs[1] - xs[0]) * i
                if s == 0 and abs(bx) < 5:
                    continue
                M.frustum(bx, -0.3, -1.0, 1.3, 1.1, 1.1, 0.5, 7.2, stone, oy=0.3)
    with M.side(O, O, 0):                                      # the gate
        M.box(0, -0.8, -1.0, 8.2, 2.0, H + 3.2, 'ashlar')
        M.box(0, -0.8, H + 2.1, 8.6, 2.4, 0.35, 'marble')
        with M.at(0, -1.8):
            door(M, 0, 3.6, 3.8, 'pointed', depth=1.0, leaf='wood_dark', surround='marble', sw=0.5, step=False)
            M.box(0, -0.02, 8.3, 3.8, 0.14, 1.5, 'marble')
            M.box(0, -0.06, 8.5, 3.2, 0.2, 1.1, 'tile_blue')
            merlons(M, -4.0, 4.0, 0.36, H + 2.4, 'ashlar', 0.9, 0.6, 1.0, 0.6)
            for x in (-2.9, 2.9):
                lantern(M, x, 4.8)
        street_props(M, r, O - 12, -0.6, 4)
    for x, y in ((-9, c + 2), (8, c - 2.5), (c + 2, 7), (-c - 2, -6), (-c + 2, 9), (10, -c + 2.5)):
        chimney(M, r, x, y, H + 0.3, r.uniform(1.6, 2.4))
    M.lathe(0, 0, [(1.3, 0), (1.3, 0.75)], 'limestone', n=10, z=-0.1)
    M.lathe(0, 0, [(1.05, 0), (1.05, 0.14)], 'water', n=10, z=0.56)
    tree(M, r, 4.2, 3.6, h=6.0, spread=2.4)
    for x, y in ((-4.5, -4.2), (-3.4, -5.0), (-5.2, 4.4)):
        barrel(M, x, y, 0.04)
    crate(M, 4.6, -4.6, 0.04, 0.8)
    keep_plan(M, 'han')


caravanserai.ao = 1024


# ------------------------------------------------------------------- baths
def baths(M):
    r = random.Random(41)
    stone, brick = 'rubble', 'brick'
    M.box(0, 0.2, -0.5, 19.6, 20.2, 0.55, 'paving')
    banded(M, 0, -5.0, -1.0, 14.0, 8.0, 9.0, stone, brick, 1.4, 0.4)
    M.box(0, -5.0, 7.9, 14.5, 8.5, 0.35, 'limestone')
    M.hip(0, -5.0, 8.2, 15.4, 9.4, 2.4, 'roofclay', ridge=5.0)
    M.box(0, -5.0, 9.6, 2.6, 2.6, 2.0, 'wood_cream')
    M.hip(0, -5.0, 11.5, 3.6, 3.6, 1.3, 'roofclay', ridge=0)
    finial(M, 0, -5.0, 12.7, 0.7)
    with M.at(0, -5.0):
        with M.side(2.6, 2.6, 0):
            window(M, 0, 10.3, 1.2, 0.8, 'flat', depth=0.2, mull='wood_dark', bars=2, sill=None, glass='glass_lit')
        with M.side(14.0, 8.0, 0):
            door(M, 0, 1.9, 2.7, 'pointed', depth=0.5, leaf='wood_green', surround='marble', sw=0.35)
            for x in (-4.4, 4.4):
                window(M, x, 4.6, 0.9, 1.4, 'pointed', depth=0.4, surround=brick, sw=0.18, bars=1, grille=True)
            lantern(M, 1.9, 4.2)
            bench(M, -4.2, -0.4, 2.0)
        for s in (1, 3):
            with M.side(14.0, 8.0, s):
                window(M, 0, 4.6, 0.9, 1.4, 'pointed', depth=0.4, surround=brick, sw=0.18, bars=1)
    banded(M, 0, 4.0, -1.0, 16.0, 11.0, 7.0, stone, brick, 1.4, 0.4)
    M.box(0, 4.0, 5.9, 16.5, 11.5, 0.35, 'limestone')
    M.box(0, 4.0, 6.15, 15.6, 10.6, 0.3, 'lead')
    for (x, y, rr) in ((-3.3, 4.2, 4.0), (4.6, 6.6, 2.5), (4.9, 1.4, 2.0)):
        M.lathe(x, y, [(rr, 0), (rr, 1.1)], stone, n=16, z=6.2)
        M.dome(x, y, 7.2, rr + 0.1, 'lead', n=16, rings=6, rise=0.7, finial=None if rr < 3 else 'gild')
        k = 8 if rr > 3 else 5
        for i in range(k):                                     # glass eyes that let the light in
            a = TAU * i / k + 0.3
            d = rr * 0.6
            M.lathe(x + d * math.cos(a), y + d * math.sin(a), [(0.22, 0), (0.2, 0.25), (0.0, 0.42)], 'glass_lit', n=6,
                    z=7.2 + math.sqrt((rr + 0.1) ** 2 - d * d) * 0.7 - 0.12)
    M.box(-6.9, 8.4, -1.0, 1.3, 1.3, 12.2, brick)
    M.box(-6.9, 8.4, 11.0, 1.6, 1.6, 0.3, 'limestone')
    M.box(-6.9, 8.4, 11.2, 0.9, 0.9, 0.5, 'dark')
    M.box(8.9, 5.0, -0.02, 1.2, 3.4, 1.1, 'bark', mt='wood_raw')
    with M.at(0, 4.0):
        for s in (1, 3):
            with M.side(16.0, 11.0, s):
                for x in (-2.8, 2.8):
                    M.box(x, -0.02, 3.4, 0.5, 0.14, 0.9, 'dark')
    keep_plan(M, 'hammam')


# ------------------------------------------------------------- watch tower
def watch_tower(M):
    stone, brick = 'limestone', 'brick'
    a0 = -TAU / 48
    M.lathe(0, 0, [(6.9, 0), (6.9, 0.5)], 'paving', n=24, z=-0.45, a0=a0)
    M.lathe(0, 0, [(6.0, 0), (5.3, 4.0)], 'ashlar', n=24, z=-1.2, a0=a0)
    banded_lathe(M, 0, 0, 2.6, 5.3, 27.6, 24, stone, brick, 2.2, 0.5, a0=a0, taper=0.9)
    M.lathe(0, 0, [(4.38, 0), (5.2, 0.8), (6.3, 1.6), (6.3, 2.2)], 'limestone', n=24, z=29.6, a0=a0)
    for fr in ring(M, 0, 0, 5.95, 16):
        with fr:
            M.box(0, 0, 31.7, 0.7, 1.3, 1.3, stone)
    banded_lathe(M, 0, 0, 31.6, 3.7, 8.6, 16, stone, brick, 2.0, 0.4)
    fr = facets(M, 0, 0, 3.7, 16)
    for i in range(0, 16, 2):
        with fr[i]:
            window(M, 0, 35.2, 0.9, 1.6, 'round', depth=0.4, mull=None, surround='marble', sw=0.15,
                   glass='glass_lit' if i % 4 == 0 else 'dark')
    M.lathe(0, 0, [(3.72, 0), (4.3, 0.5), (4.3, 0.9)], 'limestone', n=16, z=39.8)
    M.lathe(0, 0, [(4.5, 0), (4.3, 0.3), (0.0, 9.6)], 'lead', n=16, z=40.6)
    finial(M, 0, 0, 50.0, 1.4)
    for j in range(8):
        z = 5.0 + 3.0 * j
        rz = 5.3 - 0.9 * (z + 0.8 - 2.6) / 27.6
        with facets(M, 0, 0, rz, 24, a0)[(j * 5 + 3) % 24]:
            slit(M, 0, z)
    with facets(M, 0, 0, 5.5, 24, a0)[18]:
        door(M, 0, 1.6, 2.2, 'round', depth=0.9, leaf='wood_dark', front=0.6, step=True)
    with facets(M, 0, 0, 5.2, 24, a0)[19]:
        lantern(M, 0.0, 4.6)
    keep_plan(M, 'round_tower')


# ------------------------------------------------------------- palace gate
def palace_gate(M):
    stone, brick = 'ashlar', 'brick_d'
    M.box(0, -7.6, -0.5, 19.0, 6.6, 0.56, 'marble')
    M.box(0, 0, -1.0, 17.0, 11.0, 8.2, 'marble')
    banded(M, 0, 0, 7.1, 17.0, 11.0, 5.9, stone, brick, 1.5, 0.4)
    M.box(0, 0, 7.0, 17.3, 11.3, 0.3, 'porphyry')
    M.box(0, 0, 12.9, 17.6, 11.6, 0.4, 'marble')
    M.prism(L.arch(5.3, 4.6, 'round', x0=0, z0=0.0), -5.62, 5.62, 'gild')
    M.prism(L.arch(4.4, 4.6, 'round', x0=0, z0=0.04), -6.4, 6.4, 'limestone', k='cut')
    for s in (-1, 1):
        M.box(s * 2.16, -4.1, 0.0, 0.14, 2.4, 6.2, 'wood_oxblood', k='ins')
        for zz in (1.2, 3.0, 4.8):
            M.box(s * 2.16, -4.1, zz, 0.2, 2.5, 0.22, 'gild', k='ins')
        M.light(s * 1.6, -6.2, 5.2, reach=14)
    for q in (0, 2):
        with M.side(17.6, 11.6, q):
            merlons(M, -8.2, 8.2, 0.36, 13.25, stone, 1.1, 0.8, 1.35, 0.65, cap='marble')
        with M.side(17.0, 11.0, q):
            M.box(0, -0.03, 9.0, 6.4, 0.16, 2.6, 'marble')
            M.box(0, -0.07, 9.3, 5.6, 0.2, 2.0, 'porphyry')
            M.box(0, -0.11, 10.0, 4.6, 0.2, 0.5, 'gild')
            for x in (-5.6, 5.6):
                M.prism(L.arch(1.5, 2.4, 'round', x0=x, z0=1.6), -0.3, 0.5, 'porphyry' if q == 0 else 'verde', k='cut')
                M.box(x, -0.03, 9.2, 1.6, 0.16, 1.6, 'verde')
    a0 = TAU / 16
    for s in (-1, 1):
        with M.at(s * 11.5, 0):
            M.lathe(0, 0, [(3.75, 0), (3.35, 3.2)], 'marble', n=8, z=-1.0, a0=a0)
            banded_lathe(M, 0, 0, 2.0, 3.35, 15.0, 8, stone, brick, 1.5, 0.4, a0=a0)
            M.lathe(0, 0, [(3.37, 0), (3.8, 0.35), (3.8, 0.75)], 'marble', n=8, z=16.6, a0=a0)
            M.lathe(0, 0, [(3.6, 0), (3.3, 0.5), (0.0, 11.4)], 'lead', n=8, z=17.3, a0=a0)
            finial(M, 0, 0, 28.5, 1.2)
            fr = facets(M, 0, 0, 3.35, 8, a0)
            for i in (5, 6, 1, 2):
                with fr[i]:
                    window(M, 0, 12.2, 0.9, 1.5, 'round', depth=0.4, mull=None, surround='marble', sw=0.16,
                           glass='glass_lit' if i in (5, 6) else 'dark')
                    M.box(0, -0.02, 6.0, 0.26, 0.14, 1.3, 'dark')
    for i, x in enumerate((-7.7, -4.62, -1.54, 1.54, 4.62, 7.7)):    # the porch
        column(M, x, -9.4, 0.03, 6.45, r=0.34, m='porphyry' if i in (0, 5) else ('verde' if i in (2, 3) else 'marble'), n=12)
    M.box(0, -9.4, 6.4, 17.4, 1.0, 0.7, 'marble')
    M.box(0, -7.5, 7.0, 17.6, 4.6, 0.32, 'wood_oxblood')
    M.hip(0, -7.6, 7.25, 20.4, 6.6, 1.7, 'lead', ridge=14.0, fascia=0.2, mb='wood_oxblood')
    keep_plan(M, 'palace_gate')


# ---------------------------------------------------------------- monument
def monument(M):
    for s, h in ((6.0, 1.0), (5.0, 1.5), (4.0, 2.0)):
        M.box(0, 0, -0.5, s, s, h, 'marble')
    M.box(0, 0, 1.4, 3.0, 3.0, 3.2, 'marble')
    M.box(0, 0, 4.5, 3.5, 3.5, 0.4, 'marble')
    for s in range(4):
        with M.side(3.0, 3.0, s):
            M.box(0, -0.04, 2.0, 2.2, 0.14, 1.9, 'bronze')
    M.lathe(0, 0, [(1.5, 0), (1.62, 0.3), (1.25, 0.62)], 'marble', n=20, z=4.85)
    for i in range(6):
        M.lathe(0, 0, [(1.15 - 0.02 * i, 0), (1.13 - 0.02 * i, 2.44)], 'porphyry', n=20, z=5.4 + 2.4 * i)
        M.lathe(0, 0, [(1.2 - 0.02 * i, 0), (1.26 - 0.02 * i, 0.1), (1.2 - 0.02 * i, 0.2)], 'bronze', n=20, z=5.32 + 2.4 * i)
    M.frustum(0, 0, 19.75, 2.2, 2.2, 3.3, 3.3, 1.0, 'marble')
    M.box(0, 0, 20.7, 3.4, 3.4, 0.4, 'marble')
    M.lathe(0, 0, [(0.95, 0), (0.85, 0.6)], 'marble', n=12, z=21.05)
    M.lathe(0, 0, [(0.5, 0), (0.62, 0.5), (0.4, 1.5), (0.55, 2.2), (0.3, 2.7), (0.34, 3.1), (0.0, 3.5)], 'bronze', n=10, z=21.6)
    M.lathe(0.62, 0, [(0.045, 0), (0.045, 3.6), (0.1, 3.7), (0.0, 4.2)], 'gild', n=6, z=21.6)
    keep_plan(M, 'obelisk')


# ---------------------------------------------------------------- fountain
def fountain(M):
    M.box(0, 0, -0.5, 10.0, 10.0, 0.55, 'paving')
    M.box(0, 0, -0.4, 8.0, 8.0, 0.62, 'marble')
    M.box(0, 0, 0.0, 6.2, 6.2, 4.4, 'marble')
    for sx in (-1, 1):
        for sy in (-1, 1):
            column(M, sx * 3.1, sy * 3.1, 0.2, 4.2, r=0.24, m='verde', n=10)
    for s in range(4):
        with M.side(6.2, 6.2, s):
            M.prism(L.arch(2.6, 1.9, 'pointed', x0=0, z0=0.9), -0.3, 0.7, 'tile_blue' if s % 2 == 0 else 'tile_turq', k='cut')
            M.box(0, -0.45, 0.2, 2.4, 0.95, 0.75, 'marble')
            M.box(0, -0.45, 0.9, 2.0, 0.6, 0.08, 'water')
            M.box(0, 0.55, 1.5, 0.1, 0.4, 0.1, 'bronze', k='ins')
            M.box(0, -0.03, 3.55, 5.0, 0.12, 0.45, 'gild')
            for x in (-2.25, 2.25):
                M.box(x, -0.03, 1.2, 0.9, 0.12, 1.9, 'tile_white')
    M.hip(0, 0, 4.4, 10.2, 10.2, 1.5, 'lead', ridge=0, fascia=0.2, mb='wood_oxblood')
    M.lathe(0, 0, [(1.5, 0), (1.5, 0.8)], 'lead', n=12, z=5.2)
    M.dome(0, 0, 5.9, 1.55, 'lead', n=12, rings=5, rise=1.0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            M.dome(sx * 3.3, sy * 3.3, 4.95, 0.75, 'lead', n=10, rings=4, rise=1.0)
    keep_plan(M, 'cesme')


# ------------------------------------------------------------ shop arcades
def arcade(M, v):
    r = random.Random(60 + v)
    W, D = 22.0, 6.0
    M.box(0, -0.6, -0.5, W + 1.0, D + 2.2, 0.55, 'paving')
    if v == 0:                                                 # timber shop fronts under a jettied floor
        H = 3.0
        plaster, wood = r.choice(PLASTER), r.choice(WOOD[:6])
        M.box(0, 0, -0.8, W, D, H + 0.8, 'rubble')
        M.box(0, -0.3, H - 0.02, W + 0.3, D + 0.9, 0.3, 'wood_dark')
        M.box(0, -0.3, H + 0.2, W, D + 0.6, 2.2, plaster)
        M.gable(0, -0.3, H + 2.35, W + 0.8, D + 1.6, 1.4, 'roofclay', along='x', infill=(D + 0.6, W, plaster))
        with M.at(0, -0.3):
            with M.side(W, D + 0.6, 0):
                for x in spread(W, 6, 1.0):
                    window(M, x, H + 0.8, 1.0, 1.1, 'flat', depth=0.2, surround=wood, sw=0.12, shutters=wood, bars=1)
        with M.side(W, D, 0):
            for j, x in enumerate(spread(W, 6, 0.4)):
                shop_bay(M, r, x, 2.9, 2.3, 'flat', 1.4, 'wood_raw')
                if j % 2 == 0:
                    awning(M, r, x, 2.9, 3.0, d=1.5)
            lantern(M, 0.0, 2.9)
    elif v == 1:                                               # a stone arcade under tile
        H = 4.6
        banded(M, 0, 0, -0.8, W, D, H + 0.8, 'limestone', 'brick', 1.3, 0.35)
        M.box(0, 0, H - 0.1, W + 0.5, D + 0.5, 0.3, 'limestone')
        M.hip(0, 0, H + 0.15, W + 1.0, D + 1.0, 1.6, 'roofclay_o', ridge=W - 5.5)
        with M.side(W, D, 0):
            xs = spread(W, 5, 0.5)
            for j, x in enumerate(xs):
                shop_bay(M, r, x, 3.4, 1.9, 'round', 1.6)
            for i in range(6):
                column(M, xs[0] - (xs[1] - xs[0]) / 2 + (xs[1] - xs[0]) * i, -0.22, 0.03, 3.5, r=0.2, m='marble', n=8)
            for x in (xs[1] + 2.1, xs[3] + 2.1):
                sign(M, r, x, 4.3)
            lantern(M, xs[2] + 2.1, 4.4)
    elif v == 2:                                               # brick arches, a dome over every bay
        H = 4.4
        M.box(0, 0, -0.8, W, D, 1.9, 'limestone_d')
        M.box(0, 0, 1.0, W, D, H - 1.0, 'brick_d')
        M.box(0, 0, H - 0.1, W + 0.4, D + 0.4, 0.3, 'limestone')
        M.box(0, 0, H + 0.1, W - 0.4, D - 0.4, 0.25, 'lead')
        with M.side(W, D, 0):
            for j, x in enumerate(spread(W, 6, 0.5)):
                shop_bay(M, r, x, 3.0, 1.7, 'pointed', 1.5)
                if j % 3 == 1:
                    awning(M, r, x, 4.3, 3.2, d=1.4)
            lantern(M, 0.0, 4.2)
        for x in spread(W, 6, 0.5):
            M.lathe(x, 0, [(1.55, 0), (1.55, 0.5)], 'brick_d', n=10, z=H + 0.2)
            M.dome(x, 0, H + 0.65, 1.6, 'lead', n=10, rings=4, rise=0.8, finial=None)
    else:                                                      # plastered, a gabled middle
        H = 4.0
        plaster = r.choice(PLASTER)
        M.box(0, 0, -0.8, W, D, H + 0.8, plaster, mb='rubble')
        M.box(0, 0, -0.8, W + 0.1, D + 0.1, 1.5, 'rubble')
        M.hip(0, 0, H, W + 0.9, D + 0.9, 1.3, 'roofclay_p', ridge=W - 5.0)
        M.box(0, -0.2, -0.8, 6.4, D + 0.4, 6.4, plaster)
        M.gable(0, -0.2, 5.55, 7.2, D + 1.3, 1.5, 'roofclay_p', along='y', infill=(6.4, D + 0.4, plaster))
        with M.at(0, -0.2):
            with M.side(6.4, D + 0.4, 0):
                shop_bay(M, r, 0, 4.2, 2.0, 'segment', 1.5)
                for x in (-1.6, 1.6):
                    window(M, x, 4.0, 1.0, 1.1, 'round', depth=0.25, surround='wood_dark', sw=0.12, bars=1,
                           shutters=r.choice(WOOD[:6]))
                sign(M, r, 2.7, 3.6)
        with M.side(W, D, 0):
            for j, x in enumerate((-9.0, -5.4, 5.4, 9.0)):
                shop_bay(M, r, x, 2.8, 1.7, 'segment', 1.4)
                awning(M, r, x, 3.5, 3.0, d=1.5, cloth=CLOTH[j % 4])
            lantern(M, -7.2, 3.6)
            lantern(M, 7.2, 3.6)
    with M.side(W, D, 0):
        street_props(M, r, W - 3, -0.6, 3)
    keep_plan(M, 'shop_row')


# -------------------------------------------------------------- market stalls
def stall(M, v):
    r = random.Random(80 + v)
    cloth = CLOTH[v % 4]
    M.box(0, 0, -0.3, 3.7, 2.8, 0.34, 'paving')
    M.box(0, -0.8, -0.05, 3.5, 0.75, 0.92, 'wood_raw')
    M.box(0, -0.8, 0.84, 3.6, 0.85, 0.06, 'wood_dark')
    M.box(0, 1.05, -0.05, 3.3, 0.5, 1.5, 'wood_raw', mt='wood_dark')
    if v != 3:
        for sx in (-1, 1):
            M.box(sx * 1.72, -1.25, -0.1, 0.1, 0.1, 2.2, 'wood_dark')
            M.box(sx * 1.72, 1.25, -0.1, 0.1, 0.1, 2.65, 'wood_dark')
        if v == 2:                                              # striped
            for i in range(6):
                x0 = -1.86 + i * 0.62
                M.prism([(-1.5, 2.05), (1.4, 2.5), (1.4, 2.56), (-1.5, 2.11)], x0, x0 + 0.63, cloth if i % 2 else 'cloth_sand', axis='x')
        else:
            M.prism([(-1.5, 2.05), (1.4, 2.5), (1.4, 2.56), (-1.5, 2.11)], -1.86, 1.86, cloth, axis='x')
        M.box(0, -1.48, 1.84, 3.72, 0.04, 0.26, cloth)
    else:                                                      # a round canopy on one pole
        M.lathe(0, 0.3, [(0.07, 0), (0.07, 2.75)], 'wood_dark', n=6, z=-0.1)
        M.lathe(0, 0.3, [(1.85, 0), (1.85, 0.22), (0.0, 0.85)], cloth, n=10, z=1.95)
    if v == 0:                                                 # fruit
        for i in range(4):
            x = -1.3 + i * 0.87
            crate(M, x, -0.8, 0.86, 0.62)
            for j in range(3):
                blob(M, x + r.uniform(-0.15, 0.15), -0.8 + r.uniform(-0.15, 0.15), 1.52, 0.15,
                     r.choice(['cloth_red', 'wood_ochre', 'foliage']), sq=0.9)
    elif v == 1:                                               # pots
        for i in range(6):
            pot(M, -1.4 + i * 0.56, -0.8, 0.9, r.uniform(0.7, 1.0), plant=False)
        for i in range(4):
            pot(M, -1.2 + i * 0.8, 1.05, 1.45, r.uniform(0.8, 1.1), plant=False)
    elif v == 2:                                               # cloth
        for i in range(7):
            M.box(-1.45 + i * 0.48, -0.8, 0.88, 0.4, 0.66, r.uniform(0.12, 0.3), r.choice(CLOTH + ['wood_cream', 'tile_turq']))
        for i in range(5):
            M.lathe(-1.2 + i * 0.6, 1.05, [(0.11, 0), (0.11, 0.8)], r.choice(CLOTH), n=7, z=1.42)
    else:                                                      # oil and wine
        for sx in (-1, 1):
            barrel(M, sx * 1.15, 0.2, 0.02, 0.32, 0.85)
        for i in range(5):
            M.lathe(-1.3 + i * 0.65, -0.8, [(0.07, 0), (0.2, 0.25), (0.18, 0.5), (0.07, 0.68), (0.1, 0.8)], 'terracotta', n=8,
                    z=0.88, mt='dark')
    M.colliders = copy.deepcopy(OLD['bazaar_stall']['colliders'])


stall.ao = 256


# ------------------------------------------------------------------ graves
def graves(M, v):
    r = random.Random(90 + v)
    M.box(0, 0, -0.4, 12.0, 8.0, 0.43, 'earth')
    M.box(0, 3.75, -0.3, 12.0, 0.5, 1.0, 'rubble', mt='limestone_d')
    M.box(-5.75, 0.6, -0.3, 0.5, 6.6, 0.8 if v == 0 else 0.6, 'rubble', mt='limestone_d')
    if v == 1:
        M.box(5.75, 1.2, -0.3, 0.5, 5.4, 0.7, 'rubble', mt='limestone_d')
    for row in range(3):
        for col in range(5):
            if r.random() < 0.15:
                continue
            x = -4.4 + col * 2.2 + r.uniform(-0.3, 0.3)
            y = 2.3 - row * 2.4 + r.uniform(-0.25, 0.25)
            k = r.choice(['round', 'pointed', 'slab', 'chest', 'stub'] if v == 0 else ['chest', 'slab', 'round', 'stub', 'chest'])
            m = r.choice(['marble', 'limestone', 'limestone_d'])
            with M.at(x, y, 0, r.uniform(-0.12, 0.12)):
                if k in ('round', 'pointed'):
                    M.prism(L.arch(0.55, r.uniform(0.6, 1.0), k, x0=0, z0=-0.2, n=6), -0.07, 0.07, m)
                    M.box(0, -0.7, -0.1, 0.7, 1.4, 0.22, 'limestone_d')
                elif k == 'slab':
                    M.box(0, -0.4, -0.1, 0.9, 1.9, 0.3, m)
                elif k == 'chest':
                    M.box(0, -0.4, -0.1, 0.95, 2.0, 0.7, m)
                    M.prism([(-0.52, 0.55), (0.52, 0.55), (0.0, 0.9)], -1.44, 0.64, 'limestone_d')
                else:
                    M.lathe(0, 0, [(0.2, 0), (0.18, r.uniform(0.7, 1.3))], m, n=8, z=-0.2)
                    M.box(0, 0, -0.15, 0.6, 0.6, 0.25, 'limestone_d')
    for i in range(3):
        blob(M, r.uniform(-5, 5), r.uniform(-3.4, 3.0), 0.25, r.uniform(0.35, 0.6), 'foliage_d', sq=0.7)
    M.colliders = []


graves.ao = 256


# ------------------------------------------------------------ street lamps
def lamp(M, v):
    if v == 0:                                                 # an iron post
        M.box(0, 0, -0.3, 0.42, 0.42, 0.6, 'limestone_d')
        M.lathe(0, 0, [(0.07, 0), (0.05, 3.2)], 'iron', n=8, z=0.25)
        M.box(0, 0, 3.4, 0.5, 0.05, 0.05, 'iron')
        M.frustum(0, 0, 3.45, 0.18, 0.18, 0.28, 0.28, 0.38, 'glass_lit')
        M.frustum(0, 0, 3.82, 0.36, 0.36, 0.0, 0.0, 0.2, 'iron')
        M.light(0, 0, 3.65)
    elif v == 1:                                               # a brazier on a column
        column(M, 0, 0, -0.3, 3.0, r=0.13, m='marble', n=8)
        M.lathe(0, 0, [(0.1, 0), (0.3, 0.25), (0.34, 0.32)], 'bronze', n=10, z=2.66)
        M.lathe(0, 0, [(0.24, 0), (0.16, 0.25), (0.0, 0.6)], 'glass_lit', n=7, z=2.92)
        M.light(0, 0, 3.2)
    else:                                                      # two lanterns on a timber post
        M.box(0, 0, -0.3, 0.16, 0.16, 3.9, 'wood_dark')
        M.box(0, 0, 3.2, 0.58, 0.09, 0.09, 'wood_dark')
        for s in (-1, 1):
            M.box(s * 0.22, 0, 2.9, 0.025, 0.025, 0.34, 'iron')
            M.frustum(s * 0.22, 0, 2.62, 0.12, 0.12, 0.17, 0.17, 0.28, 'glass_lit')
            M.frustum(s * 0.22, 0, 2.89, 0.22, 0.22, 0.0, 0.0, 0.1, 'iron')
        M.light(0, 0, 2.8)
    M.collide(0, 0, 0, 0.5, 0.5, 3.4)


lamp.ao = 128


# ------------------------------------------------------------------- trees
def cypress(M, v):
    r = random.Random(120 + v)
    h = [13.0, 10.0, 11.5][v]
    w = [1.15, 1.35, 1.0][v]
    M.lathe(0, 0, [(0.22, 0), (0.14, 2.6)], 'bark', n=7, z=-0.3)
    prof = [(0.0, 0.0)]
    for i in range(1, 9):
        t = i / 9
        prof.append((w * (math.sin(math.pi * t ** 0.62) ** 0.8) * r.uniform(0.86, 1.06), (h - 1.4) * t))
    prof.append((0.0, h - 1.4))
    M.lathe(0, 0, prof, 'foliage_d', n=9, z=1.4, sx=1.0, sy=r.uniform(0.85, 1.0))
    for i in range(4 if v != 2 else 2):                        # a few boughs break the outline
        a = r.uniform(0, TAU)
        z = r.uniform(3.0, h * 0.6)
        blob(M, w * 0.6 * math.cos(a), w * 0.6 * math.sin(a), z, w * 0.55, 'foliage_d', sq=1.8)
    if v == 2:
        M.lathe(0.35, 0.1, [(0.0, 0), (0.45, 1.2), (0.3, 3.0), (0.0, 4.4)], 'foliage_d', n=7, z=h - 5.4)
    M.collide(0, 0, 0, 0.5, 0.5, 3.0)


def pine(M, v):
    r = random.Random(140 + v)
    h = 9.5 if v == 0 else 7.0
    M.lathe(0, 0, [(0.3, 0), (0.2, h * 0.55), (0.14, h * 0.96)], 'bark', n=8, z=-0.3)
    for i in range(7):
        a = TAU * i / 6
        d = 0.0 if i == 6 else r.uniform(1.4, 2.1)
        blob(M, d * math.cos(a), d * math.sin(a), h * (0.86 if i < 6 else 0.93), r.uniform(1.5, 2.0), 'foliage' if i % 2 else 'foliage_d',
             sq=0.42)
    M.collide(0, 0, 0, 0.6, 0.6, 3.0)


cypress.ao = pine.ao = 256


def plan():
    p = {'great_church': (great_church, ()), 'chapel': (chapel, ()), 'market_hall': (market_hall, ()),
         'caravanserai': (caravanserai, ()), 'baths': (baths, ()), 'watch_tower': (watch_tower, ()),
         'palace_gate': (palace_gate, ()), 'monument': (monument, ()), 'fountain': (fountain, ())}
    for v in range(4):
        p['arcade_%d' % v] = (arcade, (v,))
        p['stall_%d' % v] = (stall, (v,))
    for v in range(2):
        p['graves_%d' % v] = (graves, (v,))
        p['pine_%d' % v] = (pine, (v,))
    for v in range(3):
        p['lamp_%d' % v] = (lamp, (v,))
        p['cypress_%d' % v] = (cypress, (v,))
    return p
