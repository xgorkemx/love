"""The houses of Dunhuang, styles 4..7 (styles 0..3 live in houses.py).

A style is a function house_<k>(M, seed, W, D, tall): it fills a W x D plot
centred on the origin, front (-y) to the street; `tall` plots (the old
house_tall, 11 m high) get more storeys or a higher tower than ordinary ones
(7.8 m).  Every size, colour, roof, opening and prop is drawn from the
plot's seed, so no two houses are alike.  Colliders cover walls and solid
masses only; doors have low stone thresholds a player can walk onto.

  4  pent-roof town house: a narrow two or three storey block, its gable to
     the street, a tiled pent roof (or a railed balcony) at every floor line,
     brick ground storey, lean-to side room under a long single slope
  5  fortified manor (wubao): battered rammed-earth walls with merlons and
     putlog holes, a studded gate under a small tiled canopy, a corner
     watchtower with an open lookout under a pyramid roof, the hall's tiled
     roof rising behind the wall
  6  dyer's house: the dwelling at the back under a gable roof, a yard open
     to the street with an open timber work shed, dye vats, and tall racks
     of indigo, madder and ochre cloth hung out to dry, a shop banner pole
  7  vine-grower's house: a flat-roofed earth house with a grape arbor over
     the front yard (vine canopy, hanging bunches, a carpeted day bed under
     it), a ladder to the roof and a pierced mud-brick drying loft for raisins
"""
import math, random
import citylib as L
import tang as T

TAU = 2 * math.pi


def rnd(seed, k):
    return random.Random(seed * 7919 + k * 104729 + 23)


def pad(M, r, W, D):
    """The plot's own ground: everything stands on it."""
    M.box(0, 0, -0.6, W - 0.2, D - 0.2, 0.64, r.choice(['t_paving', 't_earth_light', 't_paving']))


# ------------------------------------------------------------------ props
def jar(M, x, y, z=0.0, s=1.0, m='t_pottery', lid=None):
    M.lathe(x, y, [(0.14 * s, 0), (0.27 * s, 0.22 * s), (0.25 * s, 0.48 * s), (0.13 * s, 0.62 * s), (0.15 * s, 0.68 * s)], m,
            n=8, z=z - 0.03, mt=lid or 't_dark')


def sack(M, x, y, z=0.0, s=1.0, m='t_felt'):
    M.lathe(x, y, [(0.2 * s, 0), (0.26 * s, 0.2 * s), (0.2 * s, 0.5 * s), (0.08 * s, 0.6 * s), (0.0, 0.66 * s)], m, n=7,
            z=z - 0.03, sy=0.8)


def props(M, r, x0, x1, y, n):
    """n small things (jars, sacks, a bench) along a front wall face at y."""
    for _ in range(n):
        x = r.uniform(x0, x1)
        k = r.choice(['jars', 'sacks', 'bench'])
        if k == 'jars':
            for i in range(r.choice([1, 2, 3])):
                jar(M, x + i * 0.5, y - 0.35, 0.04, r.uniform(0.8, 1.15), r.choice(['t_pottery', 't_pottery', 't_glaze_green']))
        elif k == 'sacks':
            for i in range(2):
                sack(M, x + i * 0.5, y - 0.35, 0.04, r.uniform(0.8, 1.0), r.choice(['t_felt', 't_cloth_white', 't_straw']))
        else:
            M.box(x, y - 0.3, 0.0, 1.4, 0.38, 0.46, 't_timber', mt='t_timber_pale')


def tree(M, r, x, y, h=5.0, spread=1.6):
    """A courtyard elm: trunk and a few clumps of leaves."""
    M.lathe(x, y, [(0.2, -0.3), (0.14, h * 0.5), (0.08, h * 0.78)], 'bark', n=7)
    for i in range(4):
        a = TAU * i / 4 + r.uniform(0, 1)
        d = spread * r.uniform(0.3, 0.55) if i else 0.0
        z = h * r.uniform(0.74, 0.9)
        rr = spread * r.uniform(0.55, 0.75)
        M.lathe(x + d * math.cos(a), y + d * math.sin(a), [(0.0, -rr * 0.7), (rr * 0.75, -rr * 0.45), (rr, 0), (rr * 0.7, rr * 0.5),
                                                          (0.0, rr * 0.75)], r.choice(['foliage', 'foliage_d']), n=7, z=z)


def rack(M, r, x, y, yaw, ln, h):
    """A cloth-drying rack ln long, h high, with dyed lengths hanging over it."""
    cols = ['t_cloth_indigo', 't_cloth_indigo', 't_cloth_red', 't_cloth_ochre', 't_cloth_white', 't_cloth_green']
    with M.at(x, y, 0, yaw):
        for px in (-ln / 2 + 0.1, ln / 2 - 0.1):
            M.box(px, 0, -0.3, 0.16, 0.16, h + 0.35, 't_timber')
            M.collide(px, 0, 0, 0.3, 0.3, 2.5)
        M.box(0, 0, h - 0.2, ln + 0.2, 0.14, 0.14, 't_timber')
        M.box(0, 0, h - 1.3, ln - 0.1, 0.1, 0.1, 't_timber_dark')
        n = max(2, int((ln - 0.4) / 0.8))
        for i in range(n):
            cx = -ln / 2 + 0.35 + (ln - 0.7) * (i + 0.5) / n
            cl = r.uniform(1.8, 2.4)
            M.box(cx, 0.06 if i % 2 else -0.06, h - 0.12 - cl, (ln - 0.7) / n - 0.1, 0.04, cl, r.choice(cols))


# ------------------------------------------------------------------ parts (in a wall frame)
def pent(M, x0, x1, zt, out, h, tile='t_tile_grey', under='t_timber_dark', back=0.25, t=0.16, lift=None, flare=0.12,
         ridge='t_ridge', cap=True):
    """A tiled pent (lean-to) roof on a wall face, from x0 to x1: it rises
    from its eave `out` metres in front of the face to zt, `back` metres
    inside the wall, in a concave sweep; its two eave corners turn up.
    Returns the top surface's height as a function of y (no corner lift)."""
    W = x1 - x0
    Lt = out + back
    lift = 0.16 + 0.06 * out if lift is None else lift
    S = min(1.1, W * 0.3)
    us = [0.0, 0.12, 0.3, 0.55, 0.8, 1.0]
    FX = T._fracs(S / W, 2)
    xm = (x0 + x1) / 2

    def P(f, u, bottom=False):
        px = x0 + W * f
        dx = min(px - x0, x1 - px)
        q = max(0.0, 1 - dx / S) ** 2 * max(0.0, 1 - u / 0.5)
        px += (flare if px > xm else -flare) * q
        y = -out + Lt * u - flare * 0.5 * q
        return (px, y, zt - h + h * T._f(u) + lift * q ** 1.2 - (t if bottom else 0.0))
    me = T._Mesh()
    nf, nu = len(FX), len(us)
    for j in range(nu - 1):
        for i in range(nf - 1):
            me.face([P(FX[i], us[j]), P(FX[i + 1], us[j]), P(FX[i + 1], us[j + 1]), P(FX[i], us[j + 1])], tile)
            me.face([P(FX[i], us[j + 1], True), P(FX[i + 1], us[j + 1], True), P(FX[i + 1], us[j], True), P(FX[i], us[j], True)],
                    under)
    for i in range(nf - 1):
        for u in (0.0, 1.0):
            me.face([P(FX[i + 1], u), P(FX[i], u), P(FX[i], u, True), P(FX[i + 1], u, True)], under)
    for j in range(nu - 1):
        for f in (0.0, 1.0):
            me.face([P(f, us[j]), P(f, us[j + 1]), P(f, us[j + 1], True), P(f, us[j], True)], under)
    T.emit(M, me)

    def zf(y):
        u = min(1.0, max(0.0, (y + out) / Lt))
        return zt - h + h * T._f(u)
    if cap:
        M.box(xm, 0.0, zf(0.0) - 0.08, W - 0.1, 0.26, 0.24, ridge)
    return zf


def balcony(M, x0, x1, z, out=0.8, rail='t_red', floor='t_timber_pale', beam='t_timber_dark'):
    """A railed balcony on joists and braces, its floor at z, out from the
    wall face (in a wall frame)."""
    ln = x1 - x0
    xm = (x0 + x1) / 2
    n = max(2, int(ln / 1.3) + 1)
    for i in range(n):
        xj = x0 + 0.12 + (ln - 0.24) * i / (n - 1)
        M.box(xj, -out / 2 + 0.1, z - 0.3, 0.14, out + 0.2, 0.2, beam)
        M.prism([(0.02, z - 0.28), (-out * 0.75, z - 0.28), (0.02, z - 0.28 - out * 0.75)], xj - 0.05, xj + 0.05, beam, axis='x')
    M.box(xm, -out / 2 + 0.05, z - 0.12, ln, out + 0.1, 0.14, floor)
    M.box(xm, -out + 0.02, z - 0.32, ln + 0.06, 0.1, 0.3, rail)
    T.railing(M, x0 + 0.06, x1 - 0.06, -out + 0.1, z + 0.02, 0.85, rail, step=1.0)
    for sx in (x0 + 0.06, x1 - 0.06):
        with M.at(sx, -out / 2, 0, math.pi / 2):
            T.railing(M, -out / 2 + 0.1, out / 2 - 0.02, 0, z + 0.02, 0.85, rail, step=1.0)


def merlons(M, ln, z, depth, m, step=1.0, w=0.55, h=0.55):
    """Crenellations along x (in a wall frame, on the wall's outer edge)."""
    n = max(1, int(ln / step))
    for i in range(n):
        x = -ln / 2 + ln * (i + 0.5) / n
        M.box(x, depth / 2, z - 0.05, w, depth, h + 0.05, m)


# ---------------------------------------------------------------- 4
def house_4(M, seed, W, D, tall):
    """A narrow town house with pent roofs at every floor, gable to the street."""
    r = rnd(seed, 4)
    pad(M, r, W, D)
    storeys = 3 if tall else 2
    eo = 0.5                                     # the gable roof's overhang
    wt = r.uniform(5.6, 6.3)
    annex = W - 0.7 - wt - eo >= 2.8
    s = r.choice([-1, 1])                        # the tower's side; the lean-to room on the other
    xt = s * (W / 2 - 0.35 - eo - wt / 2) if annex else 0.0
    yf = -D / 2 + 0.35 + 0.95
    yb = D / 2 - 0.35 - 0.75
    dt = yb - yf
    yc = (yf + yb) / 2
    H0 = r.uniform(3.1, 3.35)
    Hu = r.uniform(2.65, 2.85)
    zs = [0.0, H0] + [H0 + Hu * k for k in range(1, storeys)]
    ztop = zs[-1]
    ground = r.choice(['t_brick_grey', 't_stone_grey', 't_mudbrick'])
    upper = r.choice(T.PLASTER)
    frame = r.choice(['t_timber_dark', 't_timber_dark', 't_red_dull'])
    tile = r.choice(T.ROOF_TILES)
    paint = r.choice(['t_red', 't_red_dull', 't_green_lac'])
    balc = r.random() < 0.55
    with M.at(xt, yc):
        M.box(0, 0, -0.5, wt, dt, H0 + 0.55, ground)
        M.box(0, 0, H0, wt, dt, ztop - H0 + 0.05, upper)
        M.box(0, 0, -0.4, wt + 0.14, dt + 0.14, 0.75, 't_stone')                   # plinth course, top 0.35
        for z in zs[1:-1]:
            M.box(0, 0, z - 0.12, wt + 0.16, dt + 0.16, 0.24, frame)               # floor beams
        T.timber_frame(M, wt, dt, H0 + 0.1, ztop, frame, bays=2)
        with M.side(wt, dt, 0):
            sg = r.choice([-1, 1])
            dx = sg * (wt / 2 - 1.2)
            T.door(M, dx, 1.2, 2.3, z=0.35, leaf=r.choice(['t_red_dull', 't_timber', 't_black_lac']),
                   studs=r.choice([0, 2]), pins=True)
            M.box(dx, -0.32, -0.3, 1.7, 0.64, 0.48, 't_stone')                      # threshold step, top 0.18
            ww = min(2.0, wt - 3.8)
            T.lattice_window(M, -sg * (wt / 2 - 0.45 - ww / 2), 1.05, ww, 1.25, r.choice(['grid', 'cross']), gap=0.17,
                             lit=r.random() < 0.3)
            if r.random() < 0.6:
                T.signboard(M, dx - sg * 1.06, 0.95, 0.36, 1.3, r, vertical=True, chars=3)
            T.wall_lantern(M, dx + sg * 0.98, 2.55, r=0.18)
            for k in range(1, storeys):
                z = zs[k]
                if k == 1 and balc:
                    balcony(M, -wt / 2 + 0.05, wt / 2 - 0.05, z + 0.12, 0.8, rail=paint)
                    for x in (-wt / 4, wt / 4):
                        T.lattice_window(M, x, z + 0.16, 0.95, 1.85, 'grid', gap=0.17, sill=False, lit=r.random() < 0.3)
                else:
                    pent(M, -wt / 2 - 0.3, wt / 2 + 0.3, z + 0.42, 0.9, 0.52, tile)
                    for x in (-wt / 4, wt / 4):
                        T.lattice_window(M, x, z + 0.72, 1.0, 1.05, r.choice(['bars', 'grid']), gap=0.16, lit=r.random() < 0.25)
            T.lattice_window(M, 0, ztop + 0.35, 0.8, 0.55, 'bars', sill=False, gap=0.14)  # the gable's vent
        with M.side(wt, dt, 2):
            for k in range(1, storeys):
                pent(M, -wt / 2 - 0.3, wt / 2 + 0.3, zs[k] + 0.42, 0.75, 0.48, tile)
                T.lattice_window(M, r.uniform(-1, 1), zs[k] + 0.75, 0.9, 1.0, 'bars', gap=0.16)
            T.lattice_window(M, r.uniform(-1, 1), 1.2, 0.8, 0.9, 'grid', gap=0.16)
        for sd in (1, 3):
            with M.side(wt, dt, sd):
                lo = 1 if (annex and sd == (3 if s > 0 else 1)) else 0
                for k in range(lo, storeys):
                    if k == 0 and r.random() < 0.5:
                        continue
                    T.lattice_window(M, r.uniform(-1.2, 1.2), zs[k] + (1.2 if k == 0 else 0.8), 0.7, 0.8, 'bars', gap=0.16)
        T.roof(M, 'gable', 0, 0, ztop, wt + 2 * eo, dt + 2 * eo, r.uniform(1.9, 2.3), tile=tile, over=eo,
               body=(wt, dt, upper), ornament=r.choice(['chiwei', 'simple']), gablem=frame)
        M.collide(0, 0, 0, wt + 0.14, dt + 0.14, ztop + 1.0)
    with M.at(xt, yf):
        props(M, r, -wt / 2 + 0.6, wt / 2 - 1.2, 0, r.choice([0, 1]))
    if not annex:
        return
    # the lean-to room against the tower's side wall
    xw = xt - s * wt / 2
    xo = -s * (W / 2 - 0.35)
    wa = abs(xo - xw)
    ya0 = yf + r.uniform(0.0, 0.7)
    ya1 = yb - r.uniform(0.0, 1.0)
    da = ya1 - ya0
    yac = (ya0 + ya1) / 2
    e = r.choice(T.EARTH)
    zt = H0 + 0.25
    with M.at(xw, yac, 0, -s * math.pi / 2):
        zf = pent(M, -da / 2 - 0.25, da / 2 + 0.25, zt, wa + 0.25, r.uniform(0.85, 1.05), tile, cap=True)
        prof = [(0.05, -0.5), (-wa, -0.5)]
        for i in range(5):
            y = -wa + wa * i / 4
            prof.append((y, zf(y) - 0.16 + 0.03))
        prof.append((0.05, zf(0.05) - 0.16 + 0.03))
        M.prism(prof, -da / 2, da / 2, e, axis='x')
    with M.at((xw + xo) / 2, ya0):
        dx = s * (wa / 2 - 0.95)
        T.door(M, dx, 1.05, 2.0, z=0.0, leaf=r.choice(['t_timber', 't_red_dull', 't_blue_lac']), pins=False, knockers=True)
        M.box(dx, -0.2, -0.3, 1.4, 0.4, 0.38, 't_stone')                           # threshold, top 0.08
        if wa > 3.2:
            T.lattice_window(M, -s * (wa / 2 - 0.75), 1.15, 0.65, 0.6, 'grid', gap=0.15)
        props(M, r, -wa / 2 + 0.5, wa / 2 - 0.9, 0, r.choice([0, 1, 1]))
    M.collide((xw + xo) / 2, yac, 0, wa, da, zt)


house_4.ao = 512


# ---------------------------------------------------------------- 5
def house_5(M, seed, W, D, tall):
    """A fortified manor: earth walls, a gate, a corner watchtower."""
    r = rnd(seed, 5)
    pad(M, r, W, D)
    e = r.choice(['t_earth', 't_earth_light', 't_earth_red'])
    foot = r.choice(['t_earth_red', 't_stone', 't_mudbrick'])
    tile = r.choice(T.ROOF_TILES)
    cap = r.choice(['t_tile_grey', 't_tile_dark'])
    ex, ey = W / 2 - 0.6, D / 2 - 0.5            # the enclosure's half extents
    wt = 0.6
    hw = r.uniform(3.3, 3.6) + (0.3 if tall else 0.0)
    s = r.choice([-1, 1])                        # the tower's corner
    ts = r.uniform(3.1, 3.5)
    tx, ty = s * (ex - ts / 2 - 0.1), -ey + ts / 2 - 0.1
    crenel = r.random() < 0.7
    # walls, battered at the foot
    walls = [(0, -ey + wt / 2, 2 * ex, wt, 0), (0, ey - wt / 2, 2 * ex, wt, 2),
             (-ex + wt / 2, 0, wt, 2 * ey - 2 * wt + 0.04, 3), (ex - wt / 2, 0, wt, 2 * ey - 2 * wt + 0.04, 1)]
    for cx, cy, lx, ly, k in walls:
        M.box(cx, cy, -0.5, lx, ly, hw + 0.5, e)
        M.frustum(cx, cy, -0.5, lx + 0.36, ly + 0.36, lx + 0.02, ly + 0.02, 1.4, foot if k == 0 else e)
        along = 'x' if k in (0, 2) else 'y'
        if k == 2 or not crenel:
            M.gable(cx, cy, hw - 0.02, (lx + 0.1) if along == 'x' else (wt + 0.36), (wt + 0.36) if along == 'x' else ly,
                    0.22, cap, along=along, t=0.08, mb='t_timber_dark', infill=(wt, lx if along == 'x' else ly, e))
    if crenel:
        for k, ln in ((0, 2 * ex), (1, 2 * ey), (3, 2 * ey)):
            with M.side(2 * ex, 2 * ey, k):
                M.box(0, 0.3, hw - 0.05, ln - 0.1, 0.5, 0.2, foot)                  # parapet coping
                merlons(M, ln - 0.6, hw + 0.1, 0.42, e, step=1.05)
    gx = -s * r.uniform(0.4, max(0.5, ex - ts - 1.8))
    gw = 1.6
    # putlog holes along the street wall
    with M.side(2 * ex, 2 * ey, 0):
        for z in (1.5, 2.6):
            for i in range(int(2 * ex / 1.1)):
                x = -ex + 0.6 + i * 1.1 + (0.5 if z > 2 else 0.0)
                if abs(x - tx) < ts / 2 + 0.3 or abs(x - gx) < gw / 2 + 0.9 or x > ex - 0.4:
                    continue
                M.box(x, 0.0, z, 0.14, 0.4, 0.14, 't_dark', k='cut')
    # the hall inside, its tiled roof above the wall
    hd = r.uniform(3.3, 3.8)
    hwid = 2 * ex - 2 * wt + 0.1
    hy = ey - wt - hd / 2 + 0.05
    over = 0.7
    zp = hw + 1.1
    pl = r.choice(T.PLASTER)
    M.box(0, hy - 0.3, -0.3, hwid, hd + 0.6, 0.6, 't_stone', mt='t_paving')             # its platform
    M.box(0, hy, 0.25, hwid, hd, zp - 0.2, pl)
    with M.at(0, hy):
        with M.side(hwid, hd, 0):
            T.door(M, 0, 1.3, 2.3, z=0.3, leaf=r.choice(['t_red_dull', 't_timber']), pins=True)
            for x in (-hwid / 3.2, hwid / 3.2):
                T.lattice_window(M, x, 1.2, 1.1, 1.2, 'bars', gap=0.18)
            M.box(0, -0.04, zp - 0.75, hwid + 0.1, 0.2, 0.3, 't_red')               # architrave
        if tall:
            info = T.roof(M, 'skirt', 0, 0, zp, hwid + 2 * over, hd + 2 * over, 1.6, tile=tile, over=over, res=0)
            cw, cd, cz = info['cap']
            uw, ud, uh = cw - 0.5, cd - 0.5, 2.4
            M.box(0, 0, cz - 0.1, uw, ud, uh + 0.15, pl)
            T.timber_frame(M, uw, ud, cz, cz + uh, 't_timber_dark', bays=3, sides=(0,))
            with M.side(uw, ud, 0):
                for x in (-uw / 3, 0, uw / 3):
                    T.lattice_window(M, x, cz + 0.6, 0.9, 1.1, 'grid', gap=0.17, lit=r.random() < 0.3)
            T.roof(M, r.choice(['xieshan', 'hip']), 0, 0, cz + uh, uw + 1.6, ud + 1.6, 1.9, tile=tile, over=0.8, res=0)
        else:
            T.roof(M, r.choice(['xieshan', 'hip', 'xieshan']), 0, 0, zp, hwid + 2 * over, hd + 2 * over, r.uniform(1.9, 2.3),
                   tile=tile, over=over, res=0)
    # the court
    cy0, cy1 = -ey + wt, hy - hd / 2 - 0.6
    M.box(0, (cy0 + cy1) / 2, -0.3, 2 * ex - 2 * wt + 0.04, cy1 - cy0 + 0.04, 0.4, 't_paving')
    if r.random() < 0.6:
        tree(M, r, -s * (ex - 1.6), (cy0 + cy1) / 2, h=r.uniform(4.6, 5.6), spread=r.uniform(1.3, 1.7))
    else:
        jar(M, -s * (ex - 1.2), (cy0 + cy1) / 2, 0.1, 1.5)
    # the gate under a little tiled canopy
    with M.at(gx, -ey):
        M.box(0, -0.2, -0.3, gw + 1.3, 0.5, 3.25, r.choice(['t_brick_grey', 't_mudbrick', 't_stone']))
        with M.at(0, -0.45):
            T.door(M, 0, gw, 2.35, leaf=r.choice(['t_red', 't_black_lac', 't_red_dull']), studs=3, depth=0.35)
            M.box(0, -0.25, -0.3, gw + 0.7, 0.5, 0.42, 't_stone')                   # threshold, top 0.12
            for sx in (-1, 1):
                T.wall_lantern(M, sx * (gw / 2 + 0.42), 2.45, r=0.17)
        T.roof(M, 'gable', 0, -0.35, 3.2, gw + 2.2, 1.7, 0.7, tile=tile, over=0.45, t=0.18, res=0, ornament='simple',
               hips=False)
    # the watchtower
    th = r.uniform(4.4, 4.8) + (2.2 if tall else 0.0)
    with M.at(tx, ty):
        M.box(0, 0, -0.5, ts, ts, th + 0.5, e)
        M.frustum(0, 0, -0.5, ts + 0.45, ts + 0.45, ts + 0.02, ts + 0.02, 1.6, foot)
        for k in (0, 1 if s > 0 else 3):
            with M.side(ts, ts, k):
                for z in ([2.0, 4.2] if tall else [2.4]):
                    T.lattice_window(M, 0, z, 0.3, 0.75, 'bars', gap=0.1, sill=False)
                for z in (1.2, 3.3):
                    for x in (-0.9, 0.9):
                        M.box(x, 0.0, z, 0.14, 0.4, 0.14, 't_dark', k='cut')
        # the lookout: floor, posts, railing, roof
        lw = ts + 0.7
        M.box(0, 0, th - 0.05, lw, lw, 0.22, 't_timber_dark')
        for i in range(4):
            with M.side(lw, lw, i):
                for x in (-lw / 4, lw / 4):
                    M.box(x, 0.12, th - 0.32, 0.14, 0.5, 0.3, 't_timber_dark')         # joist ends
        lh = r.uniform(2.0, 2.2)
        cs = ts / 2 - 0.1
        for px in (-cs, cs):
            for py in (-cs, cs):
                T.column(M, px, py, th + 0.08, lh + 0.07, r=0.13, m=r.choice(['t_red', 't_red_dull']), base=None)
        for i in range(4):
            with M.side(lw - 0.1, lw - 0.1, i):
                T.railing(M, -lw / 2 + 0.1, lw / 2 - 0.1, 0.06, th + 0.12, 0.85, 't_red_dull', step=1.0)
        T.roof(M, r.choice(['pyramid', 'pyramid', 'hip']), 0, 0, th + 0.15 + lh, ts + 1.5, ts + 1.5, 1.6, tile=tile, over=0.75,
               res=0, orn_m='t_gild', flare=0.15, lift=0.32)
        T.lantern(M, 0, 0, th + 0.15 + lh + 0.3, 0.2, cord=0.5)
        M.collide(0, 0, 0, ts + 0.3, ts + 0.3, th + 0.2)
    M.collide(0, 0, 0, 2 * ex + 0.2, 2 * ey + 0.2, hw + 0.6)
    with M.at(0, -ey - 0.15):
        props(M, r, -ex + 0.8, ex - 1.5, 0, r.choice([0, 1]))


house_5.ao = 512


# ---------------------------------------------------------------- 6
def house_6(M, seed, W, D, tall):
    """A dyer's house: dwelling at the back, open yard with a work shed,
    dye vats and racks of cloth drying."""
    r = rnd(seed, 6)
    M.box(0, 0, -0.6, W - 0.2, D - 0.2, 0.64, r.choice(['t_earth_light', 't_paving']))
    pl = r.choice(T.PLASTER + ['t_earth'])
    tile = r.choice(T.ROOF_TILES)
    frame = r.choice(['t_timber_dark', 't_red_dull'])
    over = 0.7
    hw_ = W - 0.8 - 2 * over
    hd = r.uniform(3.8, 4.3)
    yb = D / 2 - 0.4 - over
    hy = yb - hd / 2
    H0 = r.uniform(3.1, 3.4)
    H = H0 + (2.7 if tall else 0.0)
    with M.at(0, hy):
        M.box(0, 0, -0.5, hw_, hd, H + 0.55, pl)
        M.box(0, 0, -0.4, hw_ + 0.14, hd + 0.14, 0.65, 't_stone')                   # plinth, top 0.25
        T.timber_frame(M, hw_, hd, 0.25, H, frame, bays=3 if hw_ > 7 else 2, sides=(0, 1, 3), rail=H0 if tall else None)
        with M.side(hw_, hd, 0):
            dx = r.choice([-1, 1]) * hw_ / 6
            T.door(M, dx, 1.2, 2.25, z=0.25, leaf=r.choice(['t_timber', 't_red_dull', 't_blue_lac']), pins=True)
            M.box(dx, -0.3, -0.3, 1.6, 0.6, 0.42, 't_stone')                        # threshold, top 0.12
            for x in (-hw_ / 3, hw_ / 3):
                if abs(x - dx) > 1.3:
                    T.lattice_window(M, x, 1.05, 1.1, 1.2, r.choice(['bars', 'grid']), gap=0.17, lit=r.random() < 0.25)
            if tall:
                balcony(M, -hw_ / 2 + 0.1, hw_ / 2 - 0.1, H0 + 0.1, 0.75, rail=r.choice(['t_red', 't_timber_dark']))
                for x in (-hw_ / 3, 0, hw_ / 3):
                    T.lattice_window(M, x, H0 + 0.3, 0.9, 1.6, 'grid', gap=0.17, sill=False, lit=r.random() < 0.25)
        T.roof(M, 'gable', 0, 0, H, hw_ + 2 * over, hd + 2 * over, r.uniform(1.9, 2.3) + (0.2 if tall else 0.0), tile=tile,
               over=over, body=(hw_, hd, pl), ornament=r.choice(['simple', 'chiwei']), gablem=frame)
        M.collide(0, 0, 0, hw_ + 0.14, hd + 0.14, H + 1.0)
    # the yard
    yf = -D / 2 + 0.4
    y1 = hy - hd / 2 - 0.15
    yl = y1 - yf
    s = r.choice([-1, 1])                        # the shed's side
    ws = r.uniform(3.3, 3.8)
    xs = s * (W / 2 - 0.4 - ws / 2)
    ls = yl - 0.1
    ys = yf + ls / 2
    sh = r.uniform(2.6, 2.8)
    pm = r.choice(['t_timber', 't_timber_dark'])
    for px in (-1, 1):
        for i in range(3):
            py = -ls / 2 + 0.15 + (ls - 0.3) * i / 2
            M.box(xs + px * (ws / 2 - 0.15), ys + py, -0.2, 0.16, 0.16, sh + 0.2, pm)
        M.box(xs + px * (ws / 2 - 0.15), ys, sh - 0.12, 0.22, ls, 0.22, pm)          # plates
    for py in (-ls / 2 + 0.15, ls / 2 - 0.15):
        M.box(xs, ys + py, sh - 0.1, ws - 0.1, 0.18, 0.18, pm)                        # tie beams
    T.roof(M, 'gable', xs, ys, sh + 0.08, ws + 0.8, ls + 0.7, 1.15, tile=r.choice([tile, 't_tile_dark']), over=0.4, t=0.16,
           res=0, ornament='simple', hips=False)
    T.lantern(M, xs, ys - ls / 2 + 0.15, sh - 0.08, 0.18)
    # vats under the shed, a work table
    dyes = ['t_cloth_indigo', 't_cloth_red', 't_cloth_ochre', 't_cloth_indigo', 't_cloth_green']
    r.shuffle(dyes)
    nv = 3 if ls > 3.6 else 2
    for i in range(nv):
        vy = ys - ls / 2 + 0.8 + (ls - 1.6) * i / max(1, nv - 1)
        vx = xs - s * 0.6
        M.lathe(vx, vy, [(0.44, 0), (0.5, 0.75), (0.43, 0.75), (0.43, 0.62)], 't_timber', n=10, z=-0.02, mt=dyes[i])
        M.lathe(vx, vy, [(0.47, 0), (0.5, 0.07)], 't_iron', n=10, z=0.5)
        M.collide(vx, vy, 0, 1.0, 1.0, 0.8)
    M.box(xs + s * (ws / 2 - 0.7), ys, 0.0, 0.8, min(2.4, ls - 0.6), 0.85, 't_timber', mt='t_timber_pale')
    for i in range(3):
        M.box(xs + s * (ws / 2 - 0.7), ys - 0.6 + i * 0.6, 0.84, 0.5, 0.28, 0.18, dyes[(i + 1) % len(dyes)])
    M.collide(xs + s * (ws / 2 - 0.7), ys, 0, 0.8, min(2.4, ls - 0.6), 0.9)
    # drying racks: one facing the street by the open side, one down the side wall
    rw = W - 0.8 - ws - 0.6
    rh = r.uniform(3.8, 4.2) + (0.4 if tall else 0.0)
    ra = min(rw, max(2.8, rw * r.uniform(0.55, 0.65)))
    rack(M, r, -s * (W / 2 - 0.5 - ra / 2), yf + 0.9, 0.0, ra, rh)
    lb = y1 - 0.4 - (yf + 2.1)
    if lb > 1.8:
        rack(M, r, -s * (W / 2 - 1.2), (yf + 2.1 + y1 - 0.4) / 2, math.pi / 2, lb, rh - 0.4)
    rx = -s * (W / 2 - 0.4 - rw / 2)
    # the shop's banner pole at the street
    bx = rx + s * (rw / 2 - 0.3) * -1
    by = yf + 0.15
    M.cyl(bx, by, -0.3, 0.08, 5.6, 't_timber_dark', n=6)
    M.box(bx + s * 0.45, by, 5.0, 1.0, 0.08, 0.08, 't_timber_dark')
    M.box(bx + s * 0.55, by, 2.4, 0.6, 0.04, 2.6, r.choice(['t_cloth_indigo', 't_cloth_red']))
    M.box(bx + s * 0.55, by, 4.5, 0.66, 0.06, 0.1, 't_timber_dark')
    M.collide(bx, by, 0, 0.3, 0.3, 3)
    # a low earth wall down the open side
    e = r.choice(T.EARTH)
    wx = -s * (W / 2 - 0.35)
    wl = yl + 0.2
    M.box(wx, yf + wl / 2, -0.4, 0.4, wl, 1.9, e, mt='t_mudbrick')
    M.collide(wx, yf + wl / 2, 0, 0.4, wl, 1.5)
    for i in range(r.choice([1, 2])):
        jar(M, wx + s * (0.55 + 0.6 * i), yf + 1.7 + r.uniform(-0.1, 0.1), 0.04, r.uniform(1.0, 1.2))


house_6.ao = 512


# ---------------------------------------------------------------- 7
def house_7(M, seed, W, D, tall):
    """A vine-grower's earth house: grape arbor in front, drying loft above."""
    r = rnd(seed, 7)
    pad(M, r, W, D)
    e = r.choice(T.EARTH)
    foot = r.choice(['t_earth_red', 't_stone', 't_mudbrick'])
    w = W - 0.8
    d = r.uniform(5.2, 5.7)
    yb = D / 2 - 0.4
    hy = yb - d / 2
    H1 = r.uniform(3.2, 3.5)
    H = H1 + (2.9 if tall else 0.0)
    with M.at(0, hy):
        M.frustum(0, 0, -0.5, w + 0.16, d + 0.16, w, d, H + 0.5, e)
        M.box(0, 0, -0.5, w + 0.26, d + 0.26, 1.0, foot)
        if tall:
            M.box(0, 0, H1 - 0.12, w + 0.12, d + 0.12, 0.22, 't_timber_dark')
        zr = T.flat_roof(M, w, d, H, e, parapet=0.55, top='t_earth_light', cap=r.choice([None, 't_mudbrick']))
        with M.side(w, d, 0):
            dx = r.uniform(-0.6, 0.6) * w / 4
            T.door(M, dx, 1.15, 2.15, leaf=r.choice(['t_timber', 't_blue_lac', 't_green_lac']), pins=True, knockers=True)
            M.box(dx, -0.25, -0.3, 1.5, 0.5, 0.42, 't_stone')                         # threshold, top 0.12
            T.wall_lantern(M, dx + r.choice([-1, 1]) * 1.05, 2.45, r=0.17)
            M.box(dx, -0.12, 2.38, 2.0, 0.34, 0.2, 't_timber_dark')                 # lintel
            for x in (-w / 2 + 1.6, w / 2 - 1.6):
                T.lattice_window(M, x, 1.15, 0.8, 0.8, r.choice(['grid', 'cross']), gap=0.16, depth=0.25,
                                 lit=r.random() < 0.25)
            if tall:
                for x in T.spread(w, 3, 0.8):
                    T.lattice_window(M, x, H1 + 0.8, 0.8, 0.9, 'grid', gap=0.16, depth=0.25, lit=r.random() < 0.25)
            for x in T.spread(w, int(w / 0.9), 0.3):                                  # roof beam ends
                M.box(x, -0.12, H - 0.38, 0.14, 0.4, 0.14, 't_timber')
        for k in (1, 2, 3):
            with M.side(w, d, k):
                if r.random() < 0.7:
                    T.lattice_window(M, r.uniform(-0.8, 0.8), 1.6, 0.6, 0.5, 'grid', gap=0.16, depth=0.25, sill=False)
        # the pierced drying loft on the roof
        lw = r.uniform(3.8, 4.8)
        ld = d - r.uniform(1.4, 2.0)
        sx = r.choice([-1, 1])
        lx = sx * (w / 2 - lw / 2 - 0.35)
        ly = d / 2 - ld / 2 - 0.35
        lh = r.uniform(2.2, 2.5)
        bm = r.choice(['t_mudbrick', 't_earth_light', 't_mudbrick'])
        with M.at(lx, ly):
            M.box(0, 0, zr - 0.1, lw, ld, lh + 0.1, bm)
            M.box(0, 0, zr + lh - 0.02, lw + 0.3, ld + 0.3, 0.16, 't_timber', mt='t_straw')
            for k in range(4):
                ln = M.side_len(lw, ld, k)
                with M.side(lw, ld, k):
                    nx = int((ln - 0.5) / 0.48)
                    for j, z in enumerate((zr + 0.45, zr + 0.95, zr + 1.45)):
                        for i in range(nx - (j % 2)):
                            x = -ln / 2 + 0.25 + 0.48 * (i + 0.5 + 0.5 * (j % 2)) + ((ln - 0.5) - 0.48 * nx) / 2
                            M.box(x, 0.05, z, 0.16, 0.3, 0.28, 't_dark', k='cut')
            M.collide(0, 0, zr, lw, ld, lh)
        for i in range(r.choice([2, 3])):
            jar(M, -lx * 0.5 + r.uniform(-1.2, 1.2), r.uniform(-d / 2 + 0.8, d / 2 - 0.8), zr, r.uniform(0.9, 1.2))
        M.collide(0, 0, 0, w + 0.26, d + 0.26, zr + 0.6)
    # the arbor over the front yard
    yf = -D / 2 + 0.45
    y1 = hy - d / 2
    yl = y1 - yf
    ah = r.uniform(2.6, 2.8)
    pm = r.choice(['t_timber', 't_timber_dark'])
    npost = 4 if w > 10 else 3
    pxs = [-w / 2 + 0.25 + (w - 0.5) * i / (npost - 1) for i in range(npost)]
    for px in pxs:
        M.box(px, yf + 0.2, -0.3, 0.16, 0.16, ah + 0.3, pm)
    M.box(0, yf + 0.2, ah - 0.05, w, 0.2, 0.2, pm)                                   # the front beam
    nraft = int(w / 0.7)
    for i in range(nraft + 1):
        x = -w / 2 + 0.15 + (w - 0.3) * i / nraft
        M.box(x, (yf + y1) / 2 + 0.05, ah + 0.12, 0.08, yl + 0.1, 0.1, pm)            # rafters into the wall
    for i in range(3):
        M.box(0, yf + 0.5 + (yl - 0.9) * (i + 0.5) / 3, ah + 0.2, w - 0.1, 0.06, 0.06, pm)
    # the vine: overlapping clumps of leaves over most of the rafters, bunches hanging
    leaf = ['foliage', 'foliage_d', 'foliage']
    nx, ny = max(4, int(w / 1.25)), max(2, int(yl / 1.2))
    for i in range(nx):
        for j in range(ny):
            if r.random() < 0.22:
                continue
            cx = -w / 2 + w * (i + 0.5) / nx + r.uniform(-0.25, 0.25)
            cy = yf + 0.3 + (yl - 0.5) * (j + 0.5) / ny + r.uniform(-0.2, 0.2)
            rr = r.uniform(0.55, 0.8)
            M.lathe(cx, cy, [(0.0, 0.0), (rr * 0.8, 0.07), (rr, 0.18), (rr * 0.7, 0.32), (0.0, 0.38 + rr * 0.1)], r.choice(leaf),
                    n=7, z=ah + 0.12, a0=r.uniform(0, 1), sx=r.uniform(1.0, 1.3), sy=r.uniform(0.8, 1.1))
            if r.random() < 0.55:
                gx, gy = cx + r.uniform(-0.25, 0.25), cy + r.uniform(-0.2, 0.2)
                M.lathe(gx, gy, [(0.0, -0.3), (0.09, -0.15), (0.1, -0.04), (0.06, 0.06)],
                        r.choice(['t_glaze_green', 't_cloth_indigo', 't_glaze_green']), n=6, z=ah + 0.15)
    for px in (pxs[0], pxs[-1]):
        M.lathe(px + 0.12, yf + 0.3, [(0.07, -0.2), (0.05, ah + 0.25)], 'bark', n=5)    # the vine's stems
    # a carpeted day bed under the arbor and a low table on it
    sg = 1 if dx >= 0 else -1
    bx = -sg * (w / 4 + r.uniform(0.0, 0.4))
    by = (yf + y1) / 2 + 0.2
    M.box(bx, by, -0.1, 2.0, 1.4, 0.55, 't_timber', mt=r.choice(['t_cloth_red', 't_cloth_red', 't_cloth_indigo']))
    M.box(bx + 0.2, by + 0.1, 0.44, 0.7, 0.5, 0.25, 't_red_dull')
    M.collide(bx, by, 0, 2.0, 1.4, 0.45)
    # a ladder to the roof
    lx2 = sg * (w / 2 - 0.55)
    zr_w = zr + 0.55
    for sx2 in (-0.25, 0.25):
        T.sweep(M, [(lx2 + sx2, y1 - 1.15, 0.0), (lx2 + sx2, y1 - 0.02, zr_w)], 0.07, 0.09, 't_timber', sink=0.05)
    n = int(zr_w / 0.32)
    for i in range(1, n):
        z = zr_w * i / n
        M.box(lx2, y1 - 1.15 + 1.13 * i / n, z - 0.02, 0.56, 0.05, 0.05, 't_timber')
    # a low street wall with a gap
    gx = r.uniform(-1.0, 1.0)
    for a, b in ((-W / 2 + 0.3, gx - 1.1), (gx + 1.1, W / 2 - 0.3)):
        if b - a > 0.3:
            M.box((a + b) / 2, -D / 2 + 0.35, -0.4, b - a, 0.35, 1.3, e, mt='t_mudbrick')
            M.collide((a + b) / 2, -D / 2 + 0.35, 0, b - a, 0.35, 1.0)


house_7.ao = 512
