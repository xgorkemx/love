"""Building parts shared by the Constantinople kit: coursed masonry, windows,
doors, arcades, columns, battlements, chimneys, balconies, street furniture.

Windows and doors are placed in a wall frame (Model.side or Model.at): x runs
along the wall, z up, the wall's face is y = 0 and -y points out of it.
"""
import math
import citylib as L

TAU = 2 * math.pi
PLASTER = ['plaster_white', 'plaster_cream', 'plaster_ochre', 'plaster_rose', 'plaster_terra', 'plaster_blue',
           'plaster_sage', 'plaster_grey']
WOOD = ['wood_ochre', 'wood_oxblood', 'wood_cream', 'wood_slate', 'wood_green', 'wood_blue', 'wood_raw', 'wood_dark']
ROOF = ['roofclay', 'roofclay_o', 'roofclay_p', 'roofclay', 'roofslate']
STONE = ['limestone', 'ashlar', 'limestone_d', 'rubble']
BRICK = ['brick', 'brick_d', 'brick_p']
CLOTH = ['cloth_red', 'cloth_blue', 'cloth_sand', 'cloth_green']


def spread(length, n, margin):
    """n positions spread evenly along a wall of that length."""
    return [(-length / 2 + margin + (length - 2 * margin) * (i + 0.5) / n) for i in range(n)]


def banded(M, x, y, z, sx, sy, sz, stone, brick, course=1.4, band=0.42, yaw=0.0, first=None):
    """Coursed masonry: stone courses with brick bands between them."""
    t, top, i = z, z + sz, 0
    while t < top - 1e-3:
        h = (first if (i == 0 and first) else course) if i % 2 == 0 else band
        h = min(h, top - t)
        if top - (t + h) < 0.2:
            h = top - t
        M.box(x, y, t, sx, sy, h, stone if i % 2 == 0 else brick, yaw=yaw)
        t += h
        i += 1


def top_at(w, hs, kind, dx):
    """Height of an opening's outline above its sill, dx from its centre."""
    if kind == 'flat':
        return hs
    if kind == 'round':
        return hs + math.sqrt(max(0.0, (w / 2) ** 2 - dx * dx))
    if kind == 'segment':
        rise = w * 0.22
        r = (w * w / 4 + rise * rise) / (2 * rise)
        return hs + math.sqrt(max(0.0, r * r - dx * dx)) - (r - rise)
    r = w * 0.75
    return hs + math.sqrt(max(0.0, r * r - (abs(dx) + w / 4) ** 2))


def window(M, x, z, w, hs, kind='round', depth=0.3, reveal='limestone', glass='glass', sill='limestone',
           surround=None, sw=0.2, mull='white', bars=1, transom=True, grille=False, shutters=None, hood=None,
           front=0.25):
    """An opening w wide whose arch springs hs above the sill at z: a recess
    with a pane at its back, glazing bars, and (as asked) a surround standing
    proud of the wall, a sill, an iron grille, open shutters, a hood."""
    top = z + L.arch_h(w, hs, kind)
    if surround:
        if kind == 'flat':
            M.prism(L.arch(w + 2 * sw, hs + sw, 'flat', x0=x, z0=z), -0.06, 0.15, surround)
        else:
            M.prism(L.arch(w + 2 * sw, hs, kind, x0=x, z0=z), -0.06, 0.15, surround)
    if sill:
        M.box(x, -0.03, z - 0.165, w + 2 * sw + 0.14, 0.36, 0.16, sill)
    if hood:
        M.box(x, -0.06, top + sw + 0.02, w + 2 * sw + 0.3, 0.32, 0.1, hood)
    if shutters:
        for s in (-1, 1):
            M.box(x + s * (w * 0.75 + 0.04), -0.025, z + 0.02, w / 2 - 0.02, 0.07, hs * 0.98, shutters)
    M.prism(L.arch(w, hs, kind, x0=x, z0=z), -front, depth, reveal, k='cut')
    M.prism(L.arch(w + 0.06, hs + 0.03, kind, x0=x, z0=z - 0.03), depth - 0.05, depth + 0.12, glass, k='ins')
    if mull:
        for i in range(bars):
            bx = x + (i + 1) * w / (bars + 1) - w / 2
            M.box(bx, depth - 0.08, z - 0.02, 0.055, 0.1, top_at(w, hs, kind, bx - x) + 0.04, mull, k='ins')
        if transom and kind != 'flat':
            M.box(x, depth - 0.08, z + hs - 0.03, w + 0.06, 0.1, 0.055, mull, k='ins')
        elif transom:
            M.box(x, depth - 0.08, z + hs * 0.55, w + 0.06, 0.1, 0.055, mull, k='ins')
    if grille:
        n = max(2, int(w / 0.2))
        for i in range(n):
            bx = x + (i + 0.5) * w / n - w / 2
            M.box(bx, 0.05, z - 0.03, 0.03, 0.03, top_at(w, hs, kind, bx - x) + 0.06, 'iron', k='ins')
        for j in range(1, 3):
            M.box(x, 0.05, z + hs * j / 3, w + 0.08, 0.03, 0.03, 'iron', k='ins')


def door(M, x, w, hs, kind='round', depth=0.32, reveal='limestone', leaf='wood_dark', z=0.0, surround=None, sw=0.25,
         step=True, studs=True, front=0.25, split=True):
    """A doorway: a recess with its leaves at the back, a step in front."""
    if surround:
        if kind == 'flat':
            M.prism(L.arch(w + 2 * sw, hs + sw, 'flat', x0=x, z0=z - 0.3), -0.08, 0.15, surround)
        else:
            M.prism(L.arch(w + 2 * sw, hs + 0.3, kind, x0=x, z0=z - 0.3), -0.08, 0.15, surround)
    if step:
        M.box(x, -0.3, z - 0.5, w + 0.5, 0.75, 0.56, 'limestone_d')
    M.prism(L.arch(w, hs, kind, x0=x, z0=z + 0.06), -front, depth, reveal, k='cut')
    M.prism(L.arch(w + 0.06, hs + 0.03, kind, x0=x, z0=z + 0.03), depth - 0.05, depth + 0.14, leaf, k='ins')
    if split:
        M.box(x, depth - 0.06, z + 0.05, 0.05, 0.05, top_at(w, hs, kind, 0) - 0.02, 'iron', k='ins')
    if studs:
        for s in (-1, 1):
            for zz in (0.5, 1.0, 1.5):
                if zz < hs:
                    M.box(x + s * w * 0.25, depth - 0.07, z + zz, w * 0.36, 0.05, 0.05, 'iron', k='ins')


def column(M, x, y, z, h, r=0.2, m='marble', cap='marble', n=10, base=True):
    """A column: plinth, base, tapering shaft, capital and abacus; total height h.
    The pieces run well into each other (thin overlaps upset the solver)."""
    bh = r * 0.9 if base else 0.0
    ch = r * 1.5
    if base:
        M.box(x, y, z, r * 3.0, r * 3.0, r * 0.5, cap)
        M.lathe(x, y, [(r * 1.35, 0), (r * 1.4, r * 0.35), (r * 1.1, r * 0.65)], cap, n=n, z=z + r * 0.25, a0=0.19)
    M.lathe(x, y, [(r, 0), (r * 0.98, (h - bh - ch) * 0.4), (r * 0.84, h - bh - ch + 0.3 * r + 0.3 * ch)], m, n=n, z=z + bh - 0.3 * r, a0=0.07)
    M.frustum(x, y, z + h - ch, r * 1.75, r * 1.75, r * 2.7, r * 2.7, ch * 0.8, cap)
    M.box(x, y, z + h - ch * 0.45, r * 3.0, r * 3.0, ch * 0.45, cap)


def merlons(M, x0, x1, y, z, m, w=1.1, gap=0.85, h=1.4, t=0.7, cap=None):
    """A row of merlons along x, optionally with pointed caps."""
    n = max(1, int((x1 - x0 + gap) / (w + gap)))
    step = (x1 - x0 - n * w) / max(n - 1, 1) if n > 1 else 0
    for i in range(n):
        cx = x0 + w / 2 + i * (w + step)
        M.box(cx, y, z - 0.02, w, t, h, m)
        if cap:
            M.frustum(cx, y, z + h - 0.03, w + 0.12, t + 0.12, 0.0, t + 0.12, 0.38, cap)


def chimney(M, r, x, y, z, h, kind=None):
    kind = kind or r.choice(['brick', 'plaster', 'cone', 'pots'])
    if kind == 'cone':
        M.box(x, y, z, 0.8, 0.8, h - 0.7, 'plaster_white')
        M.box(x, y, z + h - 0.75, 0.95, 0.95, 0.12, 'brick')
        M.frustum(x, y, z + h - 0.64, 0.9, 0.9, 0.0, 0.0, 0.66, 'roofclay_o')
    elif kind == 'plaster':
        M.box(x, y, z, 0.85, 0.7, h - 0.25, 'plaster_white')
        M.box(x, y, z + h - 0.3, 1.05, 0.9, 0.14, 'limestone')
        M.box(x, y, z + h - 0.17, 0.7, 0.55, 0.17, 'dark')
    elif kind == 'pots':
        M.box(x, y, z, 1.1, 0.7, h - 0.5, 'brick')
        M.box(x, y, z + h - 0.55, 1.26, 0.86, 0.12, 'limestone')
        for s in (-1, 1):
            M.lathe(x + s * 0.28, y, [(0.16, 0), (0.13, 0.42), (0.17, 0.46)], 'terracotta', n=8, z=z + h - 0.46)
    else:
        M.box(x, y, z, 0.8, 0.8, h - 0.3, 'brick')
        M.box(x, y, z + h - 0.36, 1.0, 1.0, 0.14, 'brick_d')
        M.box(x, y, z + h - 0.24, 0.62, 0.62, 0.24, 'dark')


def balcony(M, r, x, z, w, d=0.9, rail=None, floor='wood_dark'):
    """A balcony on the wall face: slab on brackets, railing round it."""
    rail = rail or r.choice(['iron', 'wood', 'panel'])
    M.box(x, -d / 2 + 0.03, z - 0.14, w, d + 0.06, 0.14, floor)
    for s in (-1, 1):
        bx = x + s * (w / 2 - 0.2)
        M.prism([(0.03, z - 0.75), (-d * 0.85, z - 0.14), (0.03, z - 0.12)], bx - 0.07, bx + 0.07, floor, axis='x')
    rh = 0.95
    if rail == 'panel':
        col = r.choice(WOOD)
        M.box(x, -d + 0.05, z - 0.02, w, 0.06, rh, col)
        for s in (-1, 1):
            M.box(x + s * (w / 2 - 0.03), -d / 2 + 0.05, z - 0.02, 0.06, d - 0.04, rh, col)
    else:
        m = 'iron' if rail == 'iron' else 'wood_dark'
        t = 0.035 if rail == 'iron' else 0.07
        M.box(x, -d + 0.05, z + rh - 0.06, w, t + 0.02, 0.06, m)
        n = max(3, int(w / (0.16 if rail == 'iron' else 0.3)))
        for i in range(n + 1):
            M.box(x - w / 2 + t / 2 + (w - t) * i / n, -d + 0.05, z - 0.02, t, t, rh - 0.02, m)
        for s in (-1, 1):
            M.box(x + s * (w / 2 - t / 2), (-d + 0.05 + t / 2 + 0.01 + 0.03) / 2, z + rh - 0.06, t + 0.02, d - 0.03 - t / 2, 0.06, m)
            for j in range(1, 3):
                M.box(x + s * (w / 2 - t / 2), -d + 0.05 + (d - 0.05) * j / 3, z - 0.02, t, t, rh - 0.02, m)


def awning(M, r, x, z, w, d=1.5, cloth=None, poles=True, drop=0.55):
    """A cloth awning sloping out from the wall, on two poles."""
    cloth = cloth or r.choice(CLOTH)
    M.prism([(0.03, z), (-d, z - drop), (-d, z - drop - 0.05), (0.03, z - 0.05)], x - w / 2, x + w / 2, cloth, axis='x')
    M.box(x, -d + 0.02, z - drop - 0.22, w, 0.03, 0.2, cloth)
    if poles:
        for s in (-1, 1):
            M.cyl(x + s * (w / 2 - 0.08), -d + 0.1, -0.3, 0.045, z - drop + 0.3, 'wood_dark', n=6)


def barrel(M, x, y, z=0.0, r=0.36, h=0.9):
    M.lathe(x, y, [(r * 0.8, 0), (r * 0.96, h * 0.25), (r, h * 0.5), (r * 0.96, h * 0.75), (r * 0.8, h)], 'wood_raw', n=10,
            z=z - 0.02, mt='wood_dark')
    for t in (0.2, 0.8):
        M.lathe(x, y, [(r * 0.95 + 0.012, 0), (r * 0.95 + 0.012, 0.05)], 'iron', n=10, z=z + h * t)


def crate(M, x, y, z=0.0, s=0.7, yaw=0.0):
    M.box(x, y, z - 0.02, s, s, s, 'wood_raw', yaw=yaw)
    M.box(x, y, z + s * 0.42, s + 0.04, s + 0.04, 0.08, 'wood_dark', yaw=yaw)


def pot(M, x, y, z=0.0, s=1.0, plant=True, tall=False):
    M.lathe(x, y, [(0.16 * s, 0), (0.26 * s, 0.22 * s), (0.2 * s, 0.42 * s), (0.24 * s, 0.46 * s)], 'terracotta', n=8,
            z=z - 0.02, mt='earth')
    if plant:
        if tall:
            M.lathe(x, y, [(0.1 * s, 0), (0.24 * s, 0.5 * s), (0.2 * s, 1.1 * s), (0.0, 1.7 * s)], 'foliage_d', n=7, z=z + 0.4 * s)
        else:
            blob(M, x, y, z + 0.62 * s, 0.3 * s, 'foliage')


def blob(M, x, y, z, r, m='foliage', sq=0.8):
    """A rounded clump of leaves centred on z."""
    M.lathe(x, y, [(0.0, -r * sq), (r * 0.7, -r * sq * 0.7), (r, 0), (r * 0.7, r * sq * 0.7), (0.0, r * sq)], m, n=7, z=z)


def tree(M, r, x, y, h=5.0, spread=1.6):
    """A small courtyard tree: trunk and a few clumps of leaves."""
    M.lathe(x, y, [(0.2, -0.3), (0.14, h * 0.5), (0.09, h * 0.75)], 'bark', n=7)
    for i in range(5):
        a = TAU * i / 5 + r.uniform(0, 1)
        d = spread * r.uniform(0.3, 0.6) if i else 0.0
        blob(M, x + d * math.cos(a), y + d * math.sin(a), h * r.uniform(0.72, 0.92), spread * r.uniform(0.55, 0.8),
             r.choice(['foliage', 'foliage_d']), sq=0.75)


def bench(M, x, y, w=1.6, yaw=0.0):
    with M.at(x, y, 0, yaw):
        M.box(0, 0, 0.38, w, 0.4, 0.07, 'wood_raw')
        for s in (-1, 1):
            M.box(s * (w / 2 - 0.15), 0, -0.2, 0.1, 0.36, 0.6, 'wood_dark')


def sign(M, r, x, z, cloth=None):
    """A painted board hanging from an iron bracket on the wall face."""
    M.box(x, -0.45, z, 0.04, 0.96, 0.04, 'iron')
    M.prism([(0.02, z - 0.4), (-0.4, z + 0.02), (0.02, z)], x - 0.02, x + 0.02, 'iron', axis='x')
    M.box(x, -0.55, z - 0.62, 0.05, 0.6, 0.5, cloth or r.choice(WOOD))
    for dy in (-0.3, -0.8):
        M.box(x, dy, z - 0.14, 0.02, 0.02, 0.16, 'iron')


def lantern(M, x, z, lit=True):
    """A lamp on a bracket; the game lights it at dusk."""
    M.box(x, -0.3, z, 0.035, 0.66, 0.035, 'iron')
    M.box(x, -0.55, z - 0.2, 0.025, 0.025, 0.22, 'iron')
    M.frustum(x, -0.55, z - 0.5, 0.14, 0.14, 0.2, 0.2, 0.3, 'glass_lit' if lit else 'glass')
    M.frustum(x, -0.55, z - 0.21, 0.26, 0.26, 0.0, 0.0, 0.12, 'iron')
    M.box(x, -0.55, z - 0.53, 0.16, 0.16, 0.04, 'iron')
    if lit:
        M.light(x, -0.55, z - 0.35)


def pergola(M, r, x, y, z, w, d, h=2.3, vine=True):
    for sx in (-1, 1):
        for sy in (-1, 1):
            M.box(x + sx * (w / 2 - 0.08), y + sy * (d / 2 - 0.08), z - 0.02, 0.12, 0.12, h, 'wood_dark')
        M.box(x + sx * (w / 2 - 0.08), y, z + h - 0.06, 0.1, d + 0.3, 0.12, 'wood_dark')
    n = max(3, int(w / 0.5))
    n = max(3, int(d / 0.5))
    for i in range(n + 1):
        M.box(x, y - d / 2 + 0.08 + (d - 0.16) * i / n, z + h + 0.04, w + 0.5, 0.07, 0.07, 'wood_raw')
    if vine:
        for i in range(4):
            blob(M, x + r.choice([-1, 1]) * (w / 2 - 0.08), y + r.uniform(-d / 2, d / 2) * 0.8, z + h + 0.02, r.uniform(0.45, 0.8),
                 'foliage', sq=0.4)


def street_props(M, r, w, y, count=None):
    """A few things standing against a front wall (y is the wall's face,
    -y the street)."""
    kinds = ['barrel', 'crates', 'bench', 'pot', 'pots', 'amphora', 'wood']
    for _ in range(count if count is not None else r.choice([1, 2, 2, 3])):
        k = r.choice(kinds)
        kinds.remove(k)
        x = r.uniform(-w / 2 + 0.6, w / 2 - 0.6)
        if k == 'barrel':
            barrel(M, x, y - 0.42)
            if r.random() < 0.5:
                barrel(M, x + 0.78, y - 0.45, r=0.3, h=0.75)
        elif k == 'crates':
            crate(M, x, y - 0.45, s=0.7, yaw=r.uniform(-0.2, 0.2))
            if r.random() < 0.6:
                crate(M, x + 0.1, y - 0.45, 0.68, s=0.5, yaw=r.uniform(-0.4, 0.4))
        elif k == 'bench':
            bench(M, x, y - 0.3, w=r.uniform(1.3, 1.9))
        elif k == 'pot':
            pot(M, x, y - 0.4, s=r.uniform(1.0, 1.5), tall=r.random() < 0.4)
        elif k == 'pots':
            for i in range(3):
                pot(M, x + i * 0.55, y - 0.35, s=r.uniform(0.7, 1.1), plant=r.random() < 0.7)
        elif k == 'amphora':
            for i in range(2):
                M.lathe(x + i * 0.5, y - 0.35, [(0.07, 0), (0.22, 0.3), (0.2, 0.6), (0.08, 0.8), (0.11, 0.95)], 'terracotta',
                        n=8, z=-0.02, mt='dark')
        else:
            M.box(x, y - 0.32, -0.02, 1.3, 0.5, 0.55, 'bark', mt='wood_raw')
