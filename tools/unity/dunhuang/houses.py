"""The houses of Dunhuang, styles 0..3 (styles 4..7 live in houses2.py).

A style is a function house_<k>(M, seed, W, D, tall): it fills a W x D plot
centred on the origin, front (-y) to the street; `tall` plots (the old
house_tall, 11 m high) get more storeys than ordinary ones (7.8 m).  Every
size, colour, roof, opening and prop is drawn from the plot's seed, so no
two houses are alike.

  0  rammed-earth house: flat parapet roof, an outside stair up to the roof
     terrace, reed shade and jars on the roof, an upper room on tall plots
  1  courtyard house: an earth wall to the street with a tiled gatehouse,
     the hall at the back of the court, a side wing, a tree or a well
  2  town house: stone plinth, red columns, an upper floor set back behind a
     railed balcony, hip or hip-and-gable tile roof
  3  merchant's house: mud-brick gable walls, an open shop front with a
     counter and goods, awning, signboard, rooms above on tall plots
"""
import math, random
import citylib as L
import tang as T


def rnd(seed, k):
    return random.Random(seed * 7919 + k * 104729 + 11)


def pad(M, r, W, D):
    """The plot's own ground: everything stands on it."""
    M.box(0, 0, -0.6, W - 0.2, D - 0.2, 0.64, r.choice(['t_paving', 't_earth_light', 't_paving']))


# ------------------------------------------------------------------ props
TAU = 2 * math.pi


def jar(M, x, y, z=0.0, s=1.0, m='t_pottery', lid=None, k='add'):
    M.lathe(x, y, [(0.14 * s, 0), (0.27 * s, 0.25 * s), (0.2 * s, 0.55 * s), (0.15 * s, 0.68 * s)], m,
            n=6, z=z - 0.03, mt=lid or 't_dark', k=k)


def sack(M, x, y, z=0.0, s=1.0, m='t_felt', k='add'):
    M.lathe(x, y, [(0.2 * s, 0), (0.26 * s, 0.25 * s), (0.14 * s, 0.58 * s), (0.0, 0.66 * s)], m, n=6,
            z=z - 0.03, sx=1.0, sy=0.8, k=k)


def straw(M, x, y, z=0.0, s=1.0):
    M.lathe(x, y, [(0.3 * s, 0), (0.42 * s, 0.35 * s), (0.36 * s, 0.75 * s), (0.0, 0.9 * s)], 't_straw', n=7, z=z - 0.03)


def wood_pile(M, x, y, z=0.0, ln=1.4, yaw=0.0):
    with M.at(x, y, z, yaw):
        for i, (dx, dz) in enumerate(((-0.24, 0), (0.0, 0), (0.24, 0), (-0.12, 0.2), (0.12, 0.2), (0.0, 0.4))):
            M.box(dx, 0, dz - 0.02, 0.22, ln, 0.22, 't_timber_pale' if i % 2 else 't_timber')


def goods(M, r, x, y, z, w, kind=None, k='add'):
    """Wares spread along x (w wide) on a counter at z."""
    kind = kind or r.choice(['jars', 'cloth', 'sacks', 'pots'])
    n = max(2, int(w / 0.55))
    for i in range(n):
        gx = x - w / 2 + w * (i + 0.5) / n
        if kind == 'jars':
            jar(M, gx, y, z, r.uniform(0.6, 0.85), r.choice(['t_pottery', 't_glaze_green', 't_glaze_amber']), k=k)
        elif kind == 'cloth':
            M.box(gx, y, z - 0.02, w / n - 0.06, 0.5, r.uniform(0.12, 0.3), r.choice(T.CLOTH), k=k)
        elif kind == 'sacks':
            sack(M, gx, y, z, r.uniform(0.6, 0.8), r.choice(['t_felt', 't_cloth_white', 't_straw']), k=k)
        else:
            M.lathe(gx, y, [(0.12, 0), (0.2, 0.08), (0.22, 0.16)], r.choice(['t_pottery', 't_glaze_green', 't_bronze']), n=8,
                    z=z - 0.02, mt='t_dark', k=k)
    return kind


def street_props(M, r, w, y, count=None):
    """A few things against a front wall (y = the wall face, -y the street)."""
    kinds = ['jars', 'straw', 'wood', 'sacks', 'bench']
    for _ in range(count if count is not None else r.choice([1, 2, 2])):
        k = r.choice(kinds)
        kinds.remove(k)
        x = r.uniform(-w / 2 + 0.8, w / 2 - 0.8)
        if k == 'jars':
            for i in range(r.choice([2, 3])):
                jar(M, x + i * 0.55, y - 0.35, 0.04, r.uniform(0.8, 1.15))
        elif k == 'straw':
            straw(M, x, y - 0.45, 0.04, r.uniform(0.8, 1.1))
        elif k == 'wood':
            wood_pile(M, x, y - 0.4, 0.04, r.uniform(1.0, 1.5), math.pi / 2)
        elif k == 'sacks':
            for i in range(2):
                sack(M, x + i * 0.5, y - 0.35, 0.04, r.uniform(0.8, 1.0))
        else:
            M.box(x, y - 0.3, 0.0, 1.5, 0.38, 0.46, 't_timber', mt='t_timber_pale')


def tree(M, r, x, y, h=5.5, spread=1.8):
    """A courtyard elm (or desert poplar): trunk and a few clumps of leaves."""
    M.lathe(x, y, [(0.22, -0.3), (0.15, h * 0.5), (0.09, h * 0.78)], 'bark', n=7)
    for i in range(4):
        a = TAU * i / 4 + r.uniform(0, 1)
        d = spread * r.uniform(0.3, 0.55) if i else 0.0
        z = h * r.uniform(0.74, 0.9)
        rr = spread * r.uniform(0.55, 0.75)
        M.lathe(x + d * math.cos(a), y + d * math.sin(a), [(0.0, -rr * 0.7), (rr * 0.75, -rr * 0.45), (rr, 0), (rr * 0.7, rr * 0.5),
                                                          (0.0, rr * 0.75)], r.choice(['foliage', 'foliage_d']), n=7, z=z)


def windows(M, r, ln, z, n, w, h, kind, skip=(), **kw):
    for x in T.spread(ln, n, 0.6):
        if any(abs(x - s) < w / 2 + 0.9 for s in skip):
            continue
        T.lattice_window(M, x, z, w, h, kind, lit=r.random() < 0.15, **kw)


# ---------------------------------------------------------------- 0
def house_0(M, seed, W, D, tall):
    """Rammed earth under a flat roof, an outside stair to the roof terrace."""
    r = rnd(seed, 0)
    pad(M, r, W, D)
    e = r.choice(T.EARTH)
    foot = r.choice(['t_earth_red', 't_stone', 't_mudbrick', 't_stone_grey'])
    sx = r.choice([-1, 1])                       # the stair's side
    w = W - r.uniform(2.6, 3.2)
    d = D - r.uniform(1.3, 2.1)
    bx = -sx * (W / 2 - 0.35 - w / 2)
    by = r.uniform(-0.1, 0.3)
    h1 = r.uniform(3.2, 3.6) + (0.3 if tall else 0.0)
    with M.at(bx, by):
        M.frustum(0, 0, -0.5, w + 0.16, d + 0.16, w, d, h1 + 0.5, e)          # battered walls
        M.box(0, 0, -0.5, w + 0.24, d + 0.24, 1.0, foot)
        zr = T.flat_roof(M, w, d, h1, e, parapet=r.uniform(0.7, 0.95), top='t_earth_light',
                         cap=r.choice([None, 't_timber_pale', 't_mudbrick']))
        with M.side(w, d, 0):
            dx = r.uniform(-w / 2 + 1.4, w / 2 - 1.4) * 0.6
            T.door(M, dx, r.uniform(1.1, 1.3), r.uniform(2.0, 2.2), leaf=r.choice(['t_timber', 't_red_dull', 't_blue_lac']),
                   pins=r.random() < 0.5, knockers=True)
            M.box(dx, -0.12, 2.45, 2.2, 0.36, 0.2, 't_timber_dark')                # lintel beam
            porch = r.choice(['awning', 'shed', 'none'])
            if porch == 'awning':
                T.awning(M, dx, 2.9, 2.4, d=1.3, cloth=r.choice(T.AWNING))
            elif porch == 'shed':
                with M.at(dx, -0.7):
                    for s in (-1, 1):
                        M.box(s * 1.1, -0.45, -0.1, 0.14, 0.14, 2.75, 't_timber')
                    M.box(0, -0.45, 2.55, 2.5, 0.16, 0.16, 't_timber')
                    T.roof(M, 'shed', 0, 0.05, 2.62, 2.8, 1.6, 0.35, tile=r.choice(['t_tile_grey', 't_straw']), t=0.12,
                           under='t_timber')
            windows(M, r, w, r.uniform(1.6, 1.9), 2 if w > 6.5 else 1, 0.7, 0.6, r.choice(['grid', 'bars']), skip=(dx,),
                    depth=0.25, gap=0.28)
            T.wall_lantern(M, dx + r.choice([-1, 1]) * 1.15, 2.6) if r.random() < 0.6 else None
            street_props(M, r, w, 0)
        for s in (1, 2, 3):
            with M.side(w, d, s):
                if r.random() < 0.7:
                    windows(M, r, M.side_len(w, d, s), 1.9, 1, 0.6, 0.5, 'grid', depth=0.25, gap=0.28, sill=False)
        # the roof terrace
        if tall:
            uw, ud = w * r.uniform(0.5, 0.62), d * r.uniform(0.55, 0.7)
            ux = sx * -1 * (w / 2 - uw / 2 - 0.3) * r.choice([0, 1])
            uy = d / 2 - ud / 2 - 0.3
            h2 = r.uniform(2.6, 2.9)
            with M.at(ux, uy):
                M.box(0, 0, zr - 0.1, uw, ud, h2 + 0.1, e)
                T.flat_roof(M, uw, ud, zr + h2, e, parapet=0.5, spouts=False)
                with M.side(uw, ud, 0):
                    T.door(M, r.uniform(-0.4, 0.4) * uw / 2, 0.9, 1.85, z=zr, leaf=r.choice(['t_timber', 't_red_dull']),
                           pins=False, knockers=False)
                    T.lattice_window(M, uw / 2 - 0.8, zr + 0.9, 0.6, 0.7, 'grid', gap=0.28)
                M.collide(0, 0, zr, uw, ud, h2 + 0.6)
            sh_x = -ux * 0.4
        else:
            sh_x = 0.0
        shade = r.random() < 0.6
        if shade:                                   # a reed shade on four poles
            sw, sd = min(3.2, w * 0.4), min(2.6, d * 0.4)
            sy = -d / 2 + sd / 2 + 0.6
            for px in (-1, 1):
                for py in (-1, 1):
                    M.box(sh_x + px * (sw / 2 - 0.1), sy + py * (sd / 2 - 0.1), zr - 0.05, 0.12, 0.12, 2.15, 't_timber')
            for py in (-1, 1):                      # two beams and a row of slats, a cloth thrown over part
                M.box(sh_x, sy + py * (sd / 2 - 0.1), zr + 2.0, sw + 0.3, 0.14, 0.14, 't_timber')
            ns = max(4, int((sw + 0.2) / 0.32))
            for i in range(ns):
                M.box(sh_x - sw / 2 - 0.05 + (sw + 0.1) * (i + 0.5) / ns, sy, zr + 2.12, 0.1, sd + 0.3, 0.06, 't_timber_pale')
            if r.random() < 0.6:
                cw = sw * r.uniform(0.4, 0.6)
                M.box(sh_x + r.choice([-1, 1]) * (sw - cw) / 2 * 0.8, sy, zr + 2.16, cw, sd + 0.1, 0.03, r.choice(T.AWNING))
        for i in range(r.choice([1, 2, 3])):
            jar(M, r.uniform(-w / 2 + 0.7, w / 2 - 0.7), r.uniform(-d / 2 + 0.7, -d / 2 + 1.4), zr, r.uniform(0.9, 1.3))
        if r.random() < 0.6:
            straw(M, r.uniform(-w / 2 + 0.8, w / 2 - 0.8), -d / 2 + 0.8, zr, r.uniform(0.9, 1.2))
        # the stair up the side wall, landing at the back corner
        with M.side(w, d, 1 if sx > 0 else 3):
            run = min(0.3, (d - 0.8) / max(1, round(zr / 0.2)))
            n = max(1, int(round(zr / 0.2)))
            ys = (d / 2 - 0.3) if sx > 0 else -(d / 2 - 0.3)    # along the wall, towards the back
            yaw = -math.pi / 2 if sx > 0 else math.pi / 2
            with M.at(0, -0.55, 0, 0):
                for i in range(n):
                    ln = (n - i) * run
                    xx = ys - ln / 2 * (1 if sx > 0 else -1)
                    M.box(xx, 0.05, -0.3, ln + 0.02, 1.1, 0.3 + zr * (i + 1) / n, e if i % 4 else foot)
            M.box(ys, -0.15, zr + 0.05, 1.1, 1.5, 1.2, e, k='cut')                  # the way through the parapet
            M.collide(ys - (n * run / 2) * (1 if sx > 0 else -1), -0.55, 0, n * run, 1.0, zr)
        M.collide(0, 0, 0, w + 0.2, d + 0.2, zr + 0.9)


house_0.ao = 512


# ---------------------------------------------------------------- 1
def house_1(M, seed, W, D, tall):
    """A courtyard house: street wall with a gatehouse, hall at the back."""
    r = rnd(seed, 1)
    pad(M, r, W, D)
    e = r.choice(T.EARTH)
    pl = r.choice(T.PLASTER)
    frame = r.choice(['t_timber_dark', 't_red_dull', 't_timber_dark'])
    tile = T.roof_tile(r)
    wt = 0.45
    fy = -D / 2 + 0.45
    wh = r.uniform(2.5, 2.9)
    x0, x1 = -W / 2 + 0.35, W / 2 - 0.35
    # the hall at the back
    hd = D * r.uniform(0.4, 0.46) + (0.4 if tall else 0.0)
    over = 0.8
    hw = W - 0.7 - 2 * over
    hy = D / 2 - 0.35 - over - hd / 2
    kind = r.choice(['gable', 'xieshan', 'hip', 'gable'])
    h1 = r.uniform(3.0, 3.3)
    with M.at(0, hy):
        ph = r.uniform(0.3, 0.5)
        T.platform(M, 0, -0.2, hw + 0.6, hd + 0.8, ph, r.choice(['t_stone', 't_brick_grey']),
                   steps=((0, r.uniform(-1, 1), 1.6),), coping=None)
        zp = ph + h1
        floors = 2 if tall else 1
        H = ph + h1 + (2.8 if tall else 0.0)
        M.box(0, 0, ph - 0.05, hw, hd, H - ph + 0.1, pl)
        T.timber_frame(M, hw, hd, ph, H, frame, bays=3, sides=(0,), rail=zp if tall else None)
        with M.side(hw, hd, 0):
            T.door(M, 0, 1.3, 2.3, z=ph, leaf=r.choice(['t_red_dull', 't_timber', 't_red']), pins=True)
            for x in (-hw / 3, hw / 3):
                T.lattice_window(M, x, ph + 0.9, 1.1, 1.4, r.choice(['bars', 'bars', 'grid']), gap=0.28, lit=r.random() < 0.3)
            if tall:
                for x in (-hw / 4, hw / 4):
                    T.lattice_window(M, x, zp + 0.8, 1.0, 1.2, 'bars', gap=0.28)
                M.box(0, -0.55, zp - 0.15, hw - 0.4, 1.1, 0.15, 't_timber_dark')     # gallery floor
                T.railing(M, -hw / 2 + 0.4, hw / 2 - 0.4, -1.0, zp, 0.8, r.choice(['t_red', 't_timber_dark']), step=1.6)
                for x in (-hw / 2 + 0.3, hw / 2 - 0.3):
                    M.prism([(0.05, zp - 0.9), (-1.05, zp - 0.15), (0.05, zp - 0.1)], x - 0.07, x + 0.07, 't_timber_dark', axis='x')
        if kind == 'gable':
            T.roof(M, 'gable', 0, 0, H, hw + 1.0, hd + 2 * over, r.uniform(1.8, 2.3), tile=tile, over=over,
                   body=(hw, hd, r.choice(['t_red_dull', 't_timber_dark', 't_plaster_ochre'])), res=0, ornament=r.choice(['chiwei', 'simple']))
        else:
            T.roof(M, kind, 0, 0, H, hw + 2 * over, hd + 2 * over, r.uniform(2.0, 2.5), tile=tile, over=over, res=0)
        M.collide(0, 0, 0, hw, hd, H + 1.5)
    # the street wall and its gatehouse
    gx = r.choice([-1, 0, 1]) * (W / 2 - 2.4) * 0.6
    cap = r.choice(['t_tile_grey', 't_tile_dark'])
    M.box(0, fy, -0.5, x1 - x0, wt, wh + 0.5, e)
    M.gable(0, fy, wh - 0.02, x1 - x0 + 0.1, wt + 0.36, 0.22, cap, along='x', t=0.08, mb='t_timber_dark',
            infill=(wt, x1 - x0, e))
    # the side walls of the court
    cl = (D / 2 - 0.35) - fy
    court = (hy - hd / 2) - fy
    for s in (-1, 1):
        M.box(s * (W / 2 - 0.35 - wt / 2), fy + cl / 2, -0.5, wt, cl, wh + 0.37, e)
        M.gable(s * (W / 2 - 0.35 - wt / 2), fy + cl / 2, wh - 0.15, wt + 0.36, cl, 0.22, cap, along='y', t=0.08,
                mb='t_timber_dark', infill=(wt, cl, e))
        M.collide(s * (W / 2 - 0.35 - wt / 2), fy + cl / 2, 0, wt, cl, wh)
    gw, gd = 3.2, 1.6
    gh = wh + r.uniform(0.6, 0.9)
    with M.at(gx, fy):
        M.box(0, 0, -0.5, gw, gd, gh + 0.5, r.choice([pl, e, 't_brick_grey']))
        T.roof(M, 'gable', 0, 0, gh, gw + 1.0, gd + 1.6, 1.1, tile=r.choice([tile, 't_tile_grey']), over=0.8, t=0.2,
               body=(gw, gd, e), res=0, ornament='simple', hips=False)
        with M.side(gw, gd, 0):
            T.door(M, 0, 1.5, 2.3, leaf=r.choice(['t_red', 't_red_dull', 't_black_lac']), studs=r.choice([0, 2]),
                   step='t_stone')
            if r.random() < 0.7:
                for s in (-1, 1):
                    T.wall_lantern(M, s * 1.15, 2.55, r=0.17)
            if r.random() < 0.5:
                T.signboard(M, 0, 2.62, 1.2, 0.34, r, chars=2)
    M.collide(gx, fy, 0, gw, gd, gh + 1)
    for a, b in ((x0, gx - gw / 2), (gx + gw / 2, x1)):
        if b - a > 0.2:
            M.collide((a + b) / 2, fy, 0, b - a, wt, wh)
    # the court: a side wing, a tree or a well
    side = r.choice([-1, 1])
    sw_ = r.uniform(2.4, 2.9)
    sd = court - wt - 0.4
    if sd > 2.2 and r.random() < 0.8:
        with M.at(side * (W / 2 - 0.35 - wt - sw_ / 2 + 0.05), fy + wt / 2 + sd / 2 + 0.1):
            sh = r.uniform(2.6, 2.9)
            M.box(0, 0, -0.5, sw_, sd, sh + 0.5, e)
            T.roof(M, 'shed', 0, 0, sh - 0.1, sd + 0.2, sw_ + 0.4, 0.6, tile=tile, t=0.16, yaw=-side * math.pi / 2)
            with M.side(sw_, sd, 3 if side > 0 else 1):
                T.door(M, 0, 1.0, 1.9, leaf='t_timber', pins=False, knockers=False)
            M.collide(0, 0, 0, sw_, sd, sh + 0.8)
    cx = -side * W * 0.18
    cy = fy + court * 0.5
    if r.random() < 0.6:
        tree(M, r, cx, cy, h=r.uniform(5.0, 6.5), spread=r.uniform(1.5, 2.0))
        M.collide(cx, cy, 0, 0.5, 0.5, 3)
    else:
        M.lathe(cx, cy, [(0.75, 0), (0.75, 0.8), (0.62, 0.8), (0.62, 0.7)], 't_stone_grey', n=10, z=-0.1)
        M.lathe(cx, cy, [(0.64, 0), (0.64, 0.12)], 't_water', n=10, z=0.4)
        M.collide(cx, cy, 0, 1.5, 1.5, 0.8)
    for i in range(r.choice([1, 2])):
        jar(M, cx + r.uniform(1.2, 1.8) * (1 if i else -1), cy + r.uniform(-0.6, 0.6), 0.04, r.uniform(0.9, 1.2))


# ---------------------------------------------------------------- 2
def house_2(M, seed, W, D, tall):
    """A town house on a plinth with red columns: either an upper floor set
    back behind a railed balcony, or an upper floor rising out of a pent
    roof (a skirt of tiles round the ground floor)."""
    r = rnd(seed, 2)
    pad(M, r, W, D)
    over = r.uniform(0.9, 1.1)
    w, d = W - 0.4 - 2 * over, D - 0.4 - 2 * over
    ph = r.uniform(0.35, 0.55)
    T.platform(M, 0, 0, w + 0.9, d + 0.9, ph, r.choice(['t_stone', 't_brick_grey', 't_stone_grey']),
               steps=((0, r.uniform(-1.5, 1.5), 2.0),), coping=None)
    pl = r.choice(T.PLASTER)
    paint = r.choice(['t_red', 't_red', 't_red_dull'])
    frame = r.choice(['t_timber_dark', paint])
    tile = T.roof_tile(r)
    variant = r.choice(['balcony', 'pent', 'balcony'])
    f1 = r.uniform(3.0, 3.3) + (0.3 if tall else 0.0)
    f2 = r.uniform(2.5, 2.8) + (0.4 if tall else 0.0)
    gap = 0.3
    z1 = ph + f1
    M.box(0, 0, ph - 0.05, w, d, f1 + 0.1, pl)
    T.timber_frame(M, w, d, ph, z1 - 0.15, frame, bays=3 if w > 8 else 2, sides=(1, 2, 3))
    with M.side(w, d, 0):
        n = 3 if w > 8 else 2
        xs = [-w / 2 + w * i / n for i in range(n + 1)]
        for c in xs:
            T.column(M, c, -0.12, ph, f1 - 0.05, r=0.16, m=paint, cap=None, n=6)
        M.box(0, -0.12, z1 - 0.45, w + 0.1, 0.24, 0.3, paint)                     # architrave
        dx = (xs[n // 2] + xs[n // 2 - 1]) / 2 if n % 2 == 0 else 0.0
        T.door(M, dx, 1.4, 2.35, z=ph, leaf=r.choice(['t_red_dull', 't_timber', 't_black_lac']), studs=r.choice([0, 2]))
        for i in range(n):
            x = (xs[i] + xs[i + 1]) / 2
            if abs(x - dx) > 1.0:
                T.lattice_window(M, x, ph + 0.95, min(1.4, w / n - 0.8), 1.35, r.choice(['bars', 'bars', 'grid']), gap=gap,
                                 lit=r.random() < 0.25)
        if r.random() < 0.5:
            T.signboard(M, dx, ph + 2.62, 1.3, 0.36, r, chars=2)
        street_props(M, r, w, 0, r.choice([0, 1]))
    for s in (r.choice([1, 3]),):
        with M.side(w, d, s):
            T.lattice_window(M, r.uniform(-0.5, 0.5), ph + 1.1, 0.9, 1.0, 'bars', gap=gap)
    if variant == 'balcony':
        bal = r.uniform(1.0, 1.3)
        H = z1 + f2
        uw, ud, uy = w - 0.2, d - bal - 0.1, bal / 2 - 0.05       # inset: no faces shared with the ground floor
        M.box(0, uy, z1 - 0.05, uw, ud, f2 + 0.1, pl)
        M.box(0, 0, z1 - 0.18, w + 0.2, d + 0.2, 0.22, 't_timber_dark')              # the floor beams
        with M.side(w, d, 0):
            M.box(0, bal / 2 - 0.35, z1 - 0.05, w + 0.1, bal + 0.7, 0.12, 't_timber_pale')
            T.railing(M, -w / 2, w / 2, -0.6, z1 + 0.07, r.uniform(0.75, 0.9), r.choice([paint, 't_timber_dark']),
                      step=w / n)
            if r.random() < 0.7:
                for x in (-w / 2 + 0.4, w / 2 - 0.4):
                    T.lantern(M, x, -0.3, z1 + f2 - 0.1, 0.2)
        kind = r.choice(['xieshan', 'hip', 'xieshan'])
        T.roof(M, kind, 0, 0, H, w + 2 * over, d + 2 * over, r.uniform(2.1, 2.6) + (0.4 if tall else 0.0),
               tile=tile, over=over, res=0, gablem=r.choice(['t_red_dull', 't_timber_dark', paint]))
    else:
        so = over
        info = T.roof(M, 'skirt', 0, 0, z1, w + 2 * so, d + 2 * so, 2.6, tile=tile, over=so, res=0, u_top=0.6)
        cw, cd, cz = info['cap']
        uw, ud, uy = cw - 0.5, cd - 0.5, 0.0
        H = cz + f2 - 0.3
        M.box(0, 0, cz - 0.1, uw, ud, H - cz + 0.15, pl)
        T.timber_frame(M, uw, ud, cz, H, frame, bays=2, sides=(0, 1, 2, 3))
        if r.random() < 0.7:
            with M.side(w, d, 0):
                for x in (-w / 2 + 0.5, w / 2 - 0.5):
                    T.lantern(M, x, -0.35, z1 - 0.02, 0.2)
        o2 = min(over + 0.2, (W - 0.4 - uw) / 2)
        kind = r.choice(['xieshan', 'hip', 'pyramid' if abs(uw - ud) < 1.5 else 'hip'])
        T.roof(M, kind, 0, 0, H, uw + 2 * o2, ud + 2 * o2, r.uniform(1.9, 2.4) + (0.3 if tall else 0.0), tile=tile,
               over=o2, res=0, gablem=r.choice(['t_red_dull', 't_timber_dark']))
    with M.at(0, uy):
        with M.side(uw, ud, 0):
            zz = z1 + 0.07 if variant == 'balcony' else H - f2 + 0.3
            if variant == 'balcony':
                T.door(M, 0, 1.1, 2.0, z=zz, leaf=r.choice(['t_timber', 't_red_dull']), pins=False, knockers=False)
                xs2 = (-uw / 3, uw / 3)
            else:
                xs2 = (-uw / 4, uw / 4)
            for x in xs2:
                T.lattice_window(M, x, zz + 0.7, 1.0, 1.0, r.choice(['bars', 'bars', 'grid']), gap=gap, lit=r.random() < 0.3)
        for s in ((1, 3) if variant == 'pent' else ()):
            with M.side(uw, ud, s):
                T.lattice_window(M, 0, (z1 + 0.8) if variant == 'balcony' else H - f2 + 1.0, 0.8, 0.9, 'bars', gap=gap)
    if tall and variant == 'balcony' and r.random() < 0.5:
        T.bracket_band(M, w, d, H, step=2.4, out=0.45, slope=0.5, hb=0.45, sides=(0,), corners=False)
    M.collide(0, 0, 0, w, d, z1 + 1.0)
    M.collide(0, uy, z1, uw, ud, H - z1 + 1.5)


# ---------------------------------------------------------------- 3
def house_3(M, seed, W, D, tall):
    """A merchant's house: mud-brick gable walls, an open shop front."""
    r = rnd(seed, 3)
    pad(M, r, W, D)
    oe = 0.45
    w = W - 0.4 - 2 * oe
    ov = r.uniform(0.9, 1.1)
    d = D - 0.4 - 2 * ov
    side_m = r.choice(['t_mudbrick', 't_earth', 't_brick_grey', 't_earth_red'])
    pl = r.choice(T.PLASTER + ['t_timber'])
    paint = r.choice(['t_red', 't_red_dull', 't_green_lac', 't_blue_lac'])
    f1 = r.uniform(3.1, 3.4)
    f2 = r.uniform(2.6, 2.9) if tall else 0.0
    H = f1 + f2 + (0.2 if tall else r.uniform(0.75, 0.95))
    sd = r.uniform(1.4, 1.7)                     # depth of the open shop
    # side (gable) walls and back wall in brick/earth, front in timber
    M.box(0, 0, -0.5, w, d, H + 0.5, side_m)
    with M.side(w, d, 0):
        sw = w - r.uniform(1.7, 2.4)             # the open front's width
        sgn_ = r.choice([-1, 1])
        sx = sgn_ * (w - sw) / 2 * 0.6
        M.box(sx, sd / 2 - 0.15, 0.06, sw, sd + 0.3, f1 - 0.45, 't_dark', k='cut')
        M.box(sx, 0.02, f1 - 0.6, sw + 0.2, 0.2, 0.3, paint, k='ins')              # lintel beam
        for s in (-1, 1):
            M.box(sx + s * (sw / 2 + 0.06), 0.0, -0.1, 0.22, 0.24, f1 - 0.45, paint, k='ins')
        M.box(sx, sd + 0.12, 0.0, sw + 0.3, 0.3, f1, pl, k='ins')                 # the back of the shop
        cw = sw - 0.9
        M.box(sx, 0.55, 0.02, cw, 0.6, 0.92, 't_timber', k='ins', mt='t_timber_dark')   # counter
        goods(M, r, sx, 0.55, 0.94, cw - 0.3, k='ins')
        M.box(sx, sd - 0.12, 1.3, sw - 0.3, 0.36, 0.06, 't_timber_dark', k='ins')       # shelf
        for i in range(max(2, int((sw - 0.6) / 1.1))):
            jar(M, sx - sw / 2 + 0.5 + i * 1.1, sd - 0.12, 1.36, 0.55, r.choice(['t_pottery', 't_glaze_green', 't_glaze_amber']),
                k='ins')
        ddx = -sgn_ * (w / 2 - (w - sw) * 0.4)    # a narrow door beside the shop
        T.door(M, ddx, 0.9, 2.1, leaf=r.choice(['t_timber', 't_red_dull']), pins=False, knockers=False)
        T.awning(M, sx, f1 - 0.15, sw + 0.4, d=r.uniform(1.2, 1.5), cloth=r.choice(T.AWNING), drop=0.45)
        T.signboard(M, sx, f1 + 0.02, min(2.4, sw * 0.55), 0.42, r, chars=3)
        T.wall_lantern(M, sx + sgn_ * (sw / 2 + 0.35), f1 - 0.6, r=0.2)
        if tall:
            for x in T.spread(w, 3, 0.7):
                T.lattice_window(M, x, f1 + 0.95, 1.0, 1.1, r.choice(['bars', 'bars', 'grid']), gap=0.28, lit=r.random() < 0.25)
        street_props(M, r, w, 0, r.choice([0, 1]))
    if tall:
        T.timber_frame(M, w, d, f1, H, 't_timber_dark', bays=3, sides=(0,))
    for s in (1, 3):
        with M.side(w, d, s):
            if r.random() < 0.7:
                T.lattice_window(M, r.uniform(-1, 1), 1.7 + (f1 - 0.5 if tall else 0), 0.7, 0.7, 'grid', gap=0.28, depth=0.3)
    with M.side(w, d, 2):
        T.lattice_window(M, r.uniform(-1.5, 1.5), 1.6, 0.9, 0.8, 'bars', gap=0.28, depth=0.3)
    rh = r.uniform(2.0, 2.5) + (0.3 if tall else 0.0)
    T.roof(M, 'gable', 0, 0, H, w + 2 * oe, d + 2 * ov, rh, tile=T.roof_tile(r), over=ov, body=(w, d, side_m),
           res=0, ornament=r.choice(['chiwei', 'simple', 'simple']))
    M.collide(0, 0.0, 0, w, d, H + rh)


def plan():
    return {}
