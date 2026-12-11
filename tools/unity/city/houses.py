"""The houses of Constantinople: eight kinds of building, each drawn afresh
for its plot (size, floors, masonry, colours, roof, openings and street
furniture come from the plot's own random seed), so no two are the same.

Every house fits a W x D plot centred on the origin, front (-y) to the street.
"""
import math, random
import citylib as L
from parts import *


def roof(M, kind, x, y, z, W, D, h, m, mg=None, body=None):
    """A roof of that kind over W x D; body = (width, depth) of the walls
    under it, for the gable walls (in mg)."""
    if kind == 'hip':
        M.hip(x, y, z, W, D, h, m)
    elif kind == 'pyramid':
        M.hip(x, y, z, W, D, h, m, ridge=0)
    elif kind == 'gable_x':
        M.gable(x, y, z, W, D, h, m, along='x', infill=(body[1], body[0], mg) if body and mg else None)
    else:
        M.gable(x, y, z, W, D, h, m, along='y', infill=(body[0], body[1], mg) if body and mg else None)


def parapet(M, w, d, z, h, m, t=0.28, cap='limestone'):
    """A low wall round the edge of a flat roof."""
    for sy in (-1, 1):
        M.box(0, sy * (d / 2 - t / 2), z, w, t, h, m, mt=cap)
    for sx in (-1, 1):
        M.box(sx * (w / 2 - t / 2), 0, z, t, d - 2 * t, h, m, mt=cap)


def lit(r):
    return 'glass_lit' if r.random() < 0.12 else 'glass'


def side_windows(M, r, w, d, z, sides, wk, per=1.9, margin=0.8, **kw):
    """Windows on the given sides of a w x d block at height z."""
    for s in sides:
        ln = M.side_len(w, d, s)
        n = max(1, int((ln - 2 * margin) / per))
        with M.side(w, d, s):
            for x in spread(ln, n, margin):
                if r.random() < 0.88:
                    window(M, x, z, glass=lit(r), **wk, **kw)


# ---------------------------------------------------------------- 1
def h_byz(M, r, W, D):
    """A masonry town house in the old manner: stone courses banded with
    brick, round-arched windows in brick surrounds, a loggia, paired lights
    or a balcony over the door, a low tiled roof."""
    ov = r.uniform(0.35, 0.55)
    w, d = W - 2 * ov - 0.3, D - 2 * ov - 0.3
    f1, f2 = r.uniform(3.0, 3.5), r.uniform(2.9, 3.3)
    H = f1 + f2
    stone, brick = r.choice(STONE[:3]), r.choice(BRICK)
    banded(M, 0, 0, -0.6, w, d, H + 0.6, stone, brick, r.uniform(0.9, 1.5), r.choice([0.28, 0.42]), first=r.uniform(1.6, 2.0) + 0.6)
    M.box(0, 0, f1 - 0.1, w + 0.14, d + 0.14, 0.2, 'limestone')
    M.box(0, 0, H - 0.02, w + 0.2, d + 0.2, 0.16, brick)
    M.box(0, 0, H + 0.12, w + 0.44, d + 0.44, 0.14, 'limestone')
    rf = r.choice(ROOF)
    roof(M, r.choice(['hip', 'gable_x', 'hip']), 0, 0, H + 0.24, W, D, r.uniform(1.3, 2.0), rf, mg=brick, body=(w, d))
    wk = dict(w=r.uniform(0.7, 0.9), hs=r.uniform(0.9, 1.2), kind='round', surround=brick, reveal='limestone')
    front = r.choice(['loggia', 'biforia', 'balcony'])
    with M.side(w, d, 0):
        dx = r.choice([-1, 0, 1]) * (w / 2 - 1.5) * 0.8
        door(M, dx, 1.25, 1.75, 'round', leaf=r.choice(WOOD), surround=brick)
        for x in spread(w, 3, 0.9):
            if abs(x - dx) > 1.5:
                window(M, x, 1.35, 0.65, 0.75, 'round', surround=brick, grille=True, mull=None, glass='dark')
        z2 = f1 + 0.95
        if front == 'loggia':
            n = 3 if w > 7.5 else 2
            aw = (w - 1.0) / n - 0.4
            for x in spread(w, n, 0.5):
                M.prism(L.arch(aw, 1.2, 'round', x0=x, z0=z2), -0.1, 1.5, 'plaster_cream', k='cut')
            M.box(0, -0.02, z2 - 0.13, w - 0.5, 0.34, 0.13, 'marble')
        elif front == 'biforia':
            for x in spread(w, 2 if w < 8.5 else 3, 0.7):
                M.prism(L.arch(2.0, 0.95, 'round', x0=x, z0=z2), -0.06, 0.15, brick)
                for s in (-1, 1):
                    window(M, x + s * 0.42, z2, 0.6, 0.95, 'round', sill=None, bars=0, transom=False, glass=lit(r))
                M.box(x, -0.03, z2 - 0.16, 2.3, 0.36, 0.16, 'limestone')
        else:
            balcony(M, r, 0, f1 + 0.2, 2.4, d=min(0.9, ov + 0.3))
            window(M, 0, f1 + 0.22, 1.0, 1.6, 'round', sill=None, surround=brick, glass=lit(r))
            for s in (-1, 1):
                if w / 2 - 1.0 > 1.9:
                    window(M, s * (w / 2 - 1.2), z2, glass=lit(r), **wk)
        street_props(M, r, w, 0)
        if r.random() < 0.6:
            lantern(M, dx + r.choice([-1, 1]) * 1.2, 2.9)
    side_windows(M, r, w, d, f1 + 0.95, (1, 2, 3), wk, per=2.4)
    side_windows(M, r, w, d, 1.35, (1, 3), dict(w=0.6, hs=0.7, kind='round', surround=brick, grille=True, mull=None), per=3.0)
    if r.random() < 0.6:
        chimney(M, r, r.choice([-1, 1]) * w * 0.25, d * 0.2, H, r.uniform(2.4, 3.2))
    M.collide(0, 0, 0, w, d, H + 1)


# ---------------------------------------------------------------- 2
def h_konak(M, r, W, D):
    """A timber house: stone ground floor, upper floors of painted boards
    jettied out on brackets, a bay window, broad eaves."""
    eave, jet = r.uniform(0.7, 0.95), r.uniform(0.35, 0.5)
    floors = 3 if r.random() < 0.35 else 2
    uw, ud = W - 2 * eave, D - 2 * eave
    gw, gd, gy = uw - 2 * jet, ud - jet, jet / 2
    g, fh = r.uniform(2.8, 3.2), r.uniform(2.6, 2.9)
    base = r.choice(['rubble', 'limestone', 'limestone_d', 'plaster_white', 'ashlar'])
    M.box(0, gy, -0.6, gw, gd, g + 0.6, base)
    if base == 'plaster_white':
        M.box(0, gy, -0.6, gw + 0.1, gd + 0.1, 1.5, 'rubble')
    wood = r.choice(WOOD[:6])
    M.box(0, 0, g - 0.02, uw + 0.06, ud + 0.06, 0.22, 'wood_dark')
    wk = dict(w=r.uniform(0.7, 0.85), hs=r.uniform(1.35, 1.6), kind='flat', surround='white', sw=0.1, depth=0.14,
              reveal='white', sill='white')
    bay = r.choice(['centre', 'left', 'right', 'none', 'centre'])
    bw, bd = r.uniform(2.2, 3.0), min(eave - 0.12, 0.7)
    bx = {'centre': 0.0, 'left': -(uw / 2 - bw / 2 - 0.2), 'right': uw / 2 - bw / 2 - 0.2, 'none': 0.0}[bay]
    shut = r.choice([None, None, r.choice(WOOD)])
    for f in range(floors - 1):
        z0 = g + 0.2 + f * fh
        M.box(0, 0, z0, uw, ud, fh, wood)
        M.box(0, 0, z0 + fh - 0.12, uw + 0.08, ud + 0.08, 0.12, 'white')
        for sx in (-1, 1):
            for sy in (-1, 1):
                M.box(sx * (uw / 2 - 0.08), sy * (ud / 2 - 0.08), z0, 0.22, 0.22, fh, 'white')
        for s in range(4):
            ln = M.side_len(uw, ud, s)
            with M.side(uw, ud, s):
                for x in spread(ln, max(1, int((ln - 1.0) / 1.6)), 0.6):
                    if s == 0 and bay != 'none' and f == 0 and abs(x - bx) < bw / 2 + 0.6:
                        continue
                    if s == 2 and r.random() < 0.4:
                        continue
                    window(M, x, z0 + 0.75, glass=lit(r), shutters=shut if s == 0 else None, **wk)
    H = g + 0.2 + (floors - 1) * fh
    with M.side(uw, ud, 0):
        if bay != 'none':
            z0 = g + 0.2
            M.box(bx, -bd / 2 + 0.05, z0 - 0.15, bw, bd + 0.1, fh + 0.15, wood)
            M.box(bx, -bd / 2 + 0.05, z0 + fh - 0.12, bw + 0.08, bd + 0.18, 0.12, 'white')
            M.box(bx, -bd / 2 + 0.05, z0 - 0.2, bw + 0.08, bd + 0.18, 0.12, 'white')
            for s in (-1, 1):
                px = bx + s * (bw / 2 - 0.3)
                M.prism([(0.03 + jet, z0 - 1.0), (-bd, z0 - 0.15), (0.03 + jet, z0 - 0.1)], px - 0.06, px + 0.06, 'wood_dark', axis='x')
            with M.at(0, -bd):
                for x in spread(bw, 2 if bw < 2.7 else 3, 0.25):
                    window(M, bx + x, z0 + 0.75, glass=lit(r), **wk)
        for x in spread(uw, max(2, int(uw / 1.5)), 0.3):
            M.prism([(jet + 0.03, g - 0.75), (0.0, g - 0.02), (jet + 0.03, g + 0.05)], x - 0.07, x + 0.07, 'wood_dark', axis='x')
    with M.at(0, gy):
        with M.side(gw, gd, 0):
            dx = r.choice([-1, 0, 1]) * (gw / 2 - 1.2) * 0.8
            door(M, dx, 1.2, 1.95 if r.random() < 0.5 else 1.6, r.choice(['flat', 'segment', 'round']), leaf=r.choice(WOOD),
                 surround=r.choice([None, 'limestone', 'brick']))
            for x in spread(gw, 3, 0.8):
                if abs(x - dx) > 1.4:
                    window(M, x, 1.5, 0.6, 0.8, 'flat', grille=True, mull=None, glass='dark', surround=None)
            street_props(M, r, gw, 0)
            if r.random() < 0.5:
                lantern(M, dx + r.choice([-1, 1]) * 1.1, 2.6)
        for s in (1, 3):
            with M.side(gw, gd, s):
                for x in spread(gd, 2, 1.0):
                    if r.random() < 0.7:
                        window(M, x, 1.5, 0.6, 0.8, 'flat', grille=True, mull=None, glass='dark')
    M.hip(0, 0, H, W, D, r.uniform(1.4, 2.0), r.choice(ROOF))
    chimney(M, r, r.choice([-1, 1]) * uw * 0.22, ud * 0.15, H + 0.1, r.uniform(2.4, 3.0), r.choice(['plaster', 'cone', 'brick']))
    M.collide(0, gy, 0, gw, gd, g)
    M.collide(0, 0, g, uw, ud, H - g + 1)


# ---------------------------------------------------------------- 3
def h_shop(M, r, W, D):
    """A shop with rooms above: deep arched shop fronts with counters and
    goods under cloth awnings, shuttered windows, a roof terrace or a low
    roof."""
    aw = 1.35
    w, d = W - 0.8, D - aw - 0.5
    cy = (aw - 0.5) / 2 + 0.1
    g, f = r.uniform(3.2, 3.6), r.uniform(2.8, 3.1)
    lower = r.choice(['limestone', 'ashlar', 'brick', 'plaster_white', 'rubble'])
    upper = r.choice(PLASTER)
    inner = r.choice(['plaster_cream', 'plaster_white', 'dark'])
    with M.at(0, cy):
        M.box(0, 0, -0.6, w, d, g + 0.6, lower)
        M.box(0, 0, g - 0.02, w + 0.12, d + 0.12, 0.2, 'limestone')
        M.box(0, 0, g + 0.16, w, d, f, upper)
        H = g + 0.16 + f
        n = 3 if w > 8.5 else 2
        bay = (w - 0.6) / n
        kind = r.choice(['segment', 'round', 'flat'])
        with M.side(w, d, 0):
            for i, x in enumerate(spread(w, n, 0.3)):
                ow = bay - 0.5
                hs = 2.3 if kind != 'round' else 2.6 - ow / 2
                M.prism(L.arch(ow, hs, kind, x0=x, z0=0.03), -0.1, 1.5, inner, k='cut')
                if i == n - 1 and r.random() < 0.7:
                    M.box(x, 1.47, 0.0, 1.0, 0.12, 2.0, r.choice(WOOD), k='ins')      # the way in
                else:
                    M.box(x, 0.55, 0.0, ow - 0.2, 0.7, 0.85, 'wood_raw', k='ins', mt='wood_dark')
                    goods = r.choice(['cloth', 'pots', 'crates', 'bread'])
                    for j in range(3):
                        gx = x + (j - 1) * (ow - 0.6) / 3
                        if goods == 'cloth':
                            M.box(gx, 0.5, 0.84, 0.45, 0.5, 0.18 + 0.06 * j, r.choice(CLOTH), k='ins')
                        elif goods == 'pots':
                            M.lathe(gx, 0.5, [(0.1, 0), (0.17, 0.15), (0.1, 0.32), (0.13, 0.36)], 'terracotta', n=8, k='ins', z=0.84)
                        elif goods == 'crates':
                            M.box(gx, 0.5, 0.84, 0.4, 0.4, 0.3, 'wood_dark', k='ins', mt='straw')
                        else:
                            M.lathe(gx, 0.5, [(0.0, 0.0), (0.16, 0.03), (0.14, 0.1), (0.0, 0.14)], 'straw', n=8, k='ins', z=0.84)
                    M.box(x, 1.47, 1.2, ow - 0.4, 0.12, 0.9, 'wood_dark', k='ins')      # shelves at the back
                awning(M, r, x, 3.05, bay - 0.2, d=aw)
            if r.random() < 0.7:
                sign(M, r, r.choice([-1, 1]) * (w / 2 - 0.15), 3.9)
            z2 = g + 0.16 + 0.8
            wk = dict(w=r.uniform(0.75, 0.95), hs=r.uniform(1.2, 1.5), kind=r.choice(['flat', 'segment']), surround='limestone', sw=0.12)
            sh = r.choice(WOOD)
            if r.random() < 0.4:
                balcony(M, r, 0, g + 0.3, w * 0.5, d=0.8)
                window(M, 0, g + 0.32, 1.0, 1.9, wk['kind'], sill=None, surround='limestone', sw=0.12, glass=lit(r))
            else:
                for x in spread(w, n, 0.5):
                    window(M, x, z2, shutters=sh, glass=lit(r), **wk)
        side_windows(M, r, w, d, g + 0.96, (1, 2, 3), wk, per=2.6)
        if r.random() < 0.55:
            M.box(0, 0, H - 0.02, w + 0.16, d + 0.16, 0.16, 'limestone')
            parapet(M, w, d, H + 0.1, 0.8, upper)
            pergola(M, r, r.choice([-1, 1]) * w * 0.18, 0.3, H + 0.12, w * 0.5, d * 0.5)
            for i in range(r.choice([2, 3, 4])):
                pot(M, r.uniform(-w / 2 + 0.7, w / 2 - 0.7), r.uniform(-d / 2 + 0.7, d / 2 - 0.7), H + 0.14, s=r.uniform(0.9, 1.4), tall=r.random() < 0.3)
            top = H + 0.9
        else:
            M.box(0, 0, H - 0.02, w + 0.3, d + 0.3, 0.14, 'limestone')
            roof(M, r.choice(['hip', 'gable_x']), 0, 0, H + 0.1, w + 0.8, d + 0.9, r.uniform(1.1, 1.6), r.choice(ROOF), mg=upper, body=(w, d))
            top = H + 1
        M.collide(0, 0, 0, w, d, top)


# ---------------------------------------------------------------- 4
def h_tower(M, r, W, D):
    """A tower house: a tall stone tower with a jettied timber top, and a low
    wing leaning against it."""
    side = r.choice([-1, 1])
    tw = min(W, D) * r.uniform(0.52, 0.6)
    floors = r.choice([3, 3, 4])
    fh = 2.9
    tx = side * (W / 2 - tw / 2 - 0.75)
    ty = D / 2 - tw / 2 - 0.9
    stone = r.choice(['ashlar', 'rubble', 'limestone_d', 'limestone'])
    Ht = floors * fh
    with M.at(tx, ty):
        M.frustum(0, 0, -0.6, tw + 0.5, tw + 0.5, tw, tw, 2.2, stone)
        M.box(0, 0, 1.5, tw, tw, Ht - 1.5, stone)
        for f in range(1, floors):
            M.box(0, 0, f * fh - 0.08, tw + 0.1, tw + 0.1, 0.16, 'limestone')
        top = r.choice(['timber', 'timber', 'battle'])
        if top == 'timber':
            ow = tw + 1.1
            wood = r.choice(WOOD)
            M.box(0, 0, Ht - 0.1, ow, ow, 0.22, 'wood_dark')
            M.box(0, 0, Ht + 0.1, ow, ow, 2.5, wood)
            for s in range(4):
                with M.side(ow, ow, s):
                    for x in spread(ow, 3, 0.3):
                        window(M, x, Ht + 0.9, 0.7, 1.1, 'flat', surround='white', sw=0.09, depth=0.12, reveal='white', sill='white', glass=lit(r))
                with M.side(tw, tw, s):
                    for x in (-tw / 2 + 0.3, 0, tw / 2 - 0.3):
                        M.prism([(0.03, Ht - 0.9), (-0.52, Ht - 0.1), (0.03, Ht - 0.02)], x - 0.07, x + 0.07, 'wood_dark', axis='x')
            M.hip(0, 0, Ht + 2.6, ow + 1.3, ow + 1.3, r.uniform(1.8, 2.6), r.choice(ROOF), ridge=0)
            col_h = Ht + 3
        else:
            M.box(0, 0, Ht - 0.05, tw + 0.5, tw + 0.5, 0.3, 'limestone')
            for s in range(4):
                with M.side(tw + 0.5, tw + 0.5, s):
                    merlons(M, -tw / 2 - 0.25, tw / 2 + 0.25, 0.2, Ht + 0.25, stone, 0.8, 0.6, 1.0, 0.4)
            M.hip(0, 0, Ht + 0.2, tw - 0.6, tw - 0.6, 1.8, r.choice(ROOF), ridge=0)
            col_h = Ht + 1.2
        for s in range(4):
            with M.side(tw, tw, s):
                for f in range(1, floors):
                    if r.random() < 0.8:
                        if f == floors - 1 and top == 'battle':
                            window(M, 0, f * fh + 0.9, 0.8, 0.9, 'round', surround='brick', glass=lit(r))
                        else:
                            window(M, r.uniform(-0.6, 0.6), f * fh + 0.9, 0.28, 1.1, 'flat', mull=None, glass='dark', sill=None)
        M.collide(0, 0, 0, tw, tw, col_h)
    # the wing
    ww = W - tw - 1.0
    wd = D * r.uniform(0.6, 0.75)
    wx = -side * (W / 2 - ww / 2 - 0.5)
    wy = D / 2 - wd / 2 - 0.9
    wh = r.uniform(3.0, 3.5)
    pl = r.choice(PLASTER)
    with M.at(wx, wy):
        M.box(0, 0, -0.6, ww, wd, wh + 0.6, pl)
        M.box(0, 0, -0.6, ww + 0.1, wd + 0.1, 1.4, 'rubble')
        x0, x1 = -ww / 2 - 0.5, ww / 2 + 0.5
        lo_z, hi_z = wh, wh + 1.5
        za, zb = (lo_z, hi_z) if side > 0 else (hi_z, lo_z)          # higher against the tower
        M.prism(sorted_ccw([(x0, za), (x1, zb), (x1, zb + 0.14), (x0, za + 0.14)]), -wd / 2 - 0.5, wd / 2 + 0.4, r.choice(ROOF), mb='wood_dark')
        f0 = za + (zb - za) * 0.5 / (ww + 1.0)
        f1 = zb - (zb - za) * 0.5 / (ww + 1.0)
        M.prism(sorted_ccw([(-ww / 2 + 0.01, wh - 0.05), (ww / 2 - 0.01, wh - 0.05), (ww / 2 - 0.01, f1 + 0.03), (-ww / 2 + 0.01, f0 + 0.03)]),
                -wd / 2 + 0.01, wd / 2 - 0.01, pl)
        with M.side(ww, wd, 0):
            door(M, -side * ww * 0.2, 1.15, 1.7, r.choice(['round', 'segment']), leaf=r.choice(WOOD), surround='limestone')
            window(M, side * ww * 0.25, 1.3, 0.8, 0.9, 'segment', surround='limestone', shutters=r.choice(WOOD), glass=lit(r))
            street_props(M, r, ww, 0)
        with M.side(ww, wd, 3 if side > 0 else 1):
            for x in spread(wd, 2, 0.8):
                window(M, x, 1.3, 0.7, 0.9, 'segment', surround='limestone', glass=lit(r))
        M.collide(0, 0, 0, ww, wd, wh + 1)


# ---------------------------------------------------------------- 5
def h_court(M, r, W, D):
    """A courtyard house: a two-storey wing at the back with a timber
    gallery and stair, a low side wing, a walled court with a gate and a
    tree."""
    side = r.choice([-1, 1])
    mw, md = W - 1.2, D * 0.42
    my = D / 2 - md / 2 - 0.6
    f1, f2 = r.uniform(2.9, 3.2), r.uniform(2.7, 3.0)
    H = f1 + f2
    pl = r.choice(PLASTER)
    base = r.choice(['rubble', 'limestone', 'brick'])
    wood = r.choice(WOOD)
    with M.at(0, my):
        M.box(0, 0, -0.6, mw, md, f1 + 0.6, base)
        M.box(0, 0, f1, mw, md, f2, pl)
        M.box(0, 0, f1 - 0.1, mw + 0.1, md + 0.1, 0.18, 'wood_dark')
        roof(M, 'hip', 0, -0.5, H, mw + 1.2, md + 2.2, r.uniform(1.3, 1.8), r.choice(ROOF))
        with M.side(mw, md, 0):
            # the gallery along the court side
            gd = 1.25
            M.box(0, -gd / 2 + 0.03, f1 - 0.02, mw - 0.3, gd + 0.06, 0.14, 'wood_dark')
            n = max(3, int(mw / 2.2))
            for x in spread(mw - 0.5, n, 0.0):
                M.box(x, -gd + 0.1, -0.3, 0.16, 0.16, H + 0.3, 'wood_dark')
            M.box(0, -gd + 0.1, f1 + 0.95, mw - 0.4, 0.07, 0.08, 'wood_dark')
            nb = int(mw / 0.28)
            for i in range(nb + 1):
                M.box(-mw / 2 + 0.3 + (mw - 0.6) * i / nb, -gd + 0.1, f1 + 0.1, 0.05, 0.05, 0.88, wood)
            for x in spread(mw, max(2, int(mw / 2.6)), 0.8):
                door(M, x, 0.95, 1.9, 'flat', depth=0.2, leaf=wood, z=f1 + 0.06, step=False, studs=False, front=0.1)
            # the stair up to it
            sx = -side * (mw / 2 - 0.6)
            steps = 9
            for i in range(steps):
                zz = (i + 1) * f1 / steps
                M.box(sx, -gd - 0.15 - (steps - 1 - i) * 0.32, zz - 0.14, 1.0, 0.36, 0.14, 'wood_raw')
            M.prism([(-gd - 0.1, f1 - 0.2), (-gd - 0.1 - steps * 0.32, -0.1), (-gd - 0.1 - steps * 0.32 + 0.3, -0.1), (-gd + 0.2, f1 - 0.2)],
                    sx - 0.5, sx - 0.42, 'wood_dark', axis='x')
            M.prism([(-gd - 0.1, f1 - 0.2), (-gd - 0.1 - steps * 0.32, -0.1), (-gd - 0.1 - steps * 0.32 + 0.3, -0.1), (-gd + 0.2, f1 - 0.2)],
                    sx + 0.42, sx + 0.5, 'wood_dark', axis='x')
            for x in spread(mw, 2, 1.2):
                if abs(x - sx) > 1.5:
                    window(M, x, 1.2, 0.8, 1.0, 'segment', surround='limestone', glass=lit(r))
        side_windows(M, r, mw, md, f1 + 0.9, (1, 2, 3), dict(w=0.8, hs=1.1, kind=r.choice(['flat', 'segment']), surround='limestone', sw=0.12), per=2.4)
        M.collide(0, 0, 0, mw, md, H + 1)
        if r.random() < 0.7:
            chimney(M, r, side * mw * 0.3, 0.2, H, 2.6)
    # side wing
    sw_, sd = W * r.uniform(0.3, 0.38), D - md - 2.4
    sx2 = side * (W / 2 - sw_ / 2 - 0.6)
    sy2 = my - md / 2 - sd / 2 + 0.05
    sh = r.uniform(2.8, 3.1)
    with M.at(sx2, sy2):
        M.box(0, 0, -0.6, sw_, sd, sh + 0.6, r.choice([pl, base]))
        roof(M, 'gable_y', 0, 0, sh - 0.02, sw_ + 0.6, sd + 0.3, 1.0, r.choice(ROOF), mg=pl, body=(sw_, sd))
        with M.side(sw_, sd, 0):
            window(M, 0, 1.2, 0.8, 0.9, 'segment', surround='limestone', grille=True, glass='dark')
        with M.side(sw_, sd, 3 if side > 0 else 1):
            door(M, 0, 1.0, 1.8, 'segment', leaf=wood, step=False)
        M.collide(0, 0, 0, sw_, sd, sh + 1)
    # court wall with its gate
    t, wh = 0.45, r.uniform(2.3, 2.7)
    fy = -D / 2 + 0.6
    wl = W - 1.2 - sw_
    wx = -side * (W / 2 - 0.6 - wl / 2)
    wm = r.choice(['rubble', 'limestone', pl])
    M.box(wx, fy, -0.6, wl, t, wh + 0.6, wm)
    M.gable(wx, fy, wh - 0.02, wl + 0.1, t + 0.3, 0.22, 'roofclay_o', along='x', t=0.07, infill=(t, wl, wm))
    gx = wx - side * wl * 0.15
    M.box(gx, fy, -0.6, 2.4, t + 0.24, wh + 1.3, wm)
    M.gable(gx, fy, wh + 0.68, 2.8, t + 0.7, 0.4, 'roofclay_o', along='x', t=0.08, infill=(t + 0.24, 2.4, wm))
    with M.at(0, fy - t / 2 - 0.12):
        M.prism(L.arch(1.5, 1.8, 'round', x0=gx), -0.2, t + 0.5, 'limestone', k='cut')
        for s in (-1, 1):
            M.box(gx + s * 0.8, t + 0.75, 0.0, 0.08, 0.7, 2.3, wood, k='ins')
    ex = -side * (W / 2 - 0.6 - t / 2)
    el = D - md - 1.2
    M.box(ex, fy + el / 2 - t / 2, -0.6, t, el, wh + 0.6, wm)
    M.gable(ex, fy + el / 2 - t / 2, wh - 0.02, t + 0.3, el + 0.1, 0.22, 'roofclay_o', along='y', t=0.07, infill=(t, el, wm))
    for a, b in ((wx - wl / 2, gx - 0.75), (gx + 0.75, wx + wl / 2)):
        if b - a > 0.2:
            M.collide((a + b) / 2, fy, 0, b - a, t, wh)
    M.collide(ex, fy + el / 2 - t / 2, 0, t, el, wh)
    # the court
    cx = -side * (W / 2 - 0.6 - wl / 2) + side * 0.6
    cyy = fy + 2.2
    if r.random() < 0.75:
        tree(M, r, cx - side * wl * 0.2, cyy + 0.6, h=r.uniform(4.5, 6.0), spread=r.uniform(1.4, 1.9))
    if r.random() < 0.6:
        M.cyl(cx + side * wl * 0.15, cyy, -0.2, 0.7, 0.95, 'limestone', n=12, mt='dark')
        M.cyl(cx + side * wl * 0.15, cyy, 0.7, 0.55, 0.1, 'water', n=12)
    for i in range(r.choice([1, 2, 3])):
        pot(M, cx + r.uniform(-1.5, 1.5), cyy + r.uniform(1.0, 2.0), s=r.uniform(0.9, 1.4), tall=r.random() < 0.4)


# ---------------------------------------------------------------- 6
def h_dome(M, r, W, D):
    """A plastered house of flat roofs and a small dome: pointed windows in
    glazed-tile surrounds, a tile frieze, a roof terrace."""
    w, d = W - 0.9, D - 0.9
    h1 = r.uniform(3.8, 4.4)
    pl = r.choice(PLASTER)
    tile = r.choice(['tile_blue', 'tile_turq', 'tile_white'])
    M.box(0, 0, -0.6, w, d, h1 + 0.6, pl)
    M.box(0, 0, -0.6, w + 0.12, d + 0.12, 1.1, r.choice(['limestone', 'rubble', 'marble']))
    M.box(0, 0, h1 - 0.75, w + 0.05, d + 0.05, 0.3, tile)
    M.box(0, 0, h1 - 0.03, w + 0.2, d + 0.2, 0.16, 'limestone')
    for s in range(4):
        ln = M.side_len(w, d, s)
        with M.side(w, d, s):
            if r.random() < 0.6:
                M.box(r.uniform(-ln / 3, ln / 3), -0.2, h1 - 0.2, 0.16, 0.6, 0.12, 'terracotta')      # water spout
    parapet(M, w, d, h1 + 0.1, 0.7, pl)
    side = r.choice([-1, 1])
    uw, ud = w * r.uniform(0.5, 0.62), d * r.uniform(0.6, 0.85)
    ux, uy = side * (w / 2 - uw / 2), d / 2 - ud / 2
    h2 = r.uniform(2.6, 3.0)
    wk = dict(w=r.uniform(0.7, 0.9), hs=r.uniform(0.9, 1.2), kind='pointed', surround=tile, sw=0.14, reveal=pl)
    with M.at(ux, uy):
        M.box(0, 0, h1 - 0.05, uw, ud, h2 + 0.05, pl)
        M.box(0, 0, h1 + h2 - 0.03, uw + 0.2, ud + 0.2, 0.16, 'limestone')
        rr = min(uw, ud) / 2 - 0.35
        M.lathe(0, 0, [(rr + 0.15, 0), (rr + 0.15, 0.7), (rr + 0.05, 0.75)], pl, n=8, z=h1 + h2 + 0.1, a0=TAU / 16)
        M.dome(0, 0, h1 + h2 + 0.8, rr, r.choice(['lead', 'plaster_white', 'roofclay', 'verdigris']), n=16, rings=5, rise=r.uniform(0.8, 1.05))
        side_windows(M, r, uw, ud, h1 + 0.8, (0, 1, 2, 3), wk, per=2.0, margin=0.5)
    side_windows(M, r, w, d, 1.5, (1, 2, 3), wk, per=2.6)
    with M.side(w, d, 0):
        dx = r.choice([-1, 0, 1]) * (w / 2 - 1.4) * 0.8
        door(M, dx, 1.3, 1.7, 'pointed', leaf=r.choice(WOOD), surround=r.choice(['marble', tile, 'limestone']))
        for x in spread(w, 3, 0.9):
            if abs(x - dx) > 1.5:
                window(M, x, 1.5, glass=lit(r), grille=r.random() < 0.5, **wk)
        street_props(M, r, w, 0)
        if r.random() < 0.6:
            lantern(M, dx + r.choice([-1, 1]) * 1.2, 3.0)
    tx = -side * w * 0.22
    if r.random() < 0.6:
        pergola(M, r, tx, 0, h1 + 0.12, w * 0.38, d * 0.5)
    for i in range(r.choice([2, 3])):
        pot(M, tx + r.uniform(-1, 1), r.uniform(-d / 2 + 0.8, d / 2 - 0.8), h1 + 0.13, s=r.uniform(0.9, 1.4), tall=r.random() < 0.4)
    M.collide(0, 0, 0, w, d, h1 + 1)
    M.collide(ux, uy, h1, uw, ud, h2 + 1)


# ---------------------------------------------------------------- 7
def h_work(M, r, W, D):
    """A workshop: its gable to the street, a wide double door, a loft hatch
    under a hoist beam, a lean-to shed at the side, a big chimney."""
    side = r.choice([-1, 1])
    shed = r.uniform(2.2, 2.9)
    w, d = W - shed - 1.3, D - 1.3
    bx = -side * (W / 2 - w / 2 - 0.65)
    wh = r.uniform(3.4, 4.0)
    low = r.choice(['rubble', 'brick', 'limestone_d'])
    up = r.choice(PLASTER + ['brick', 'wood_raw'])
    rf = r.choice(ROOF)
    rh = w * r.uniform(0.32, 0.42)
    with M.at(bx, 0):
        M.box(0, 0, -0.6, w, d, 2.0, low)
        M.box(0, 0, 1.35, w - 0.06, d - 0.06, wh - 1.35, up)
        M.prism([(-w / 2 + 0.03, wh - 0.02), (w / 2 - 0.03, wh - 0.02), (0, wh + rh * (w - 0.06) / (w + 1.0))], -d / 2 + 0.03, d / 2 - 0.03, up)
        M.gable(0, 0, wh, w + 1.0, d + 0.9, rh, rf, along='y')
        if up != 'wood_raw' and r.random() < 0.6:       # timber framing on the gable
            for s in (0, 2):
                with M.side(w - 0.06, d - 0.06, s):
                    M.box(0, 0.0, wh - 0.1, w - 0.1, 0.1, 0.16, 'wood_dark')
                    for x in (-w / 4, w / 4):
                        M.box(x, 0.0, 1.35, 0.14, 0.1, wh - 1.4, 'wood_dark')
        with M.side(w, d, 0):
            door(M, 0, min(2.6, w - 1.6), 2.0, 'segment', leaf=r.choice(WOOD), surround=r.choice(['brick', 'limestone']), sw=0.3, step=False)
            M.box(0, 0.0, wh + 0.25, 0.95, 0.12, 1.05, 'white')
            M.box(0, -0.02, wh + 0.3, 0.8, 0.1, 0.95, r.choice(WOOD))
            zb = wh + min(1.5, rh * (w - 0.06) / (w + 1.0) - 0.3)      # the hoist beam, inside the gable
            M.box(0, -0.6, zb, 0.14, 1.5, 0.16, 'wood_dark')
            M.box(0, -1.25, zb - 0.36, 0.03, 0.03, 0.4, 'iron')
            street_props(M, r, w, 0)
            if r.random() < 0.6:
                sign(M, r, side * (w / 2 - 0.1), 3.3)
        side_windows(M, r, w, d, 1.7, (1 if side < 0 else 3, 2), dict(w=0.8, hs=0.8, kind='segment', surround='brick', sw=0.14), per=2.6)
        chimney(M, r, side * (w / 2 - 0.7), d / 2 - 0.9, wh, rh + r.uniform(1.6, 2.6), r.choice(['brick', 'pots', 'brick']))
        M.collide(0, 0, 0, w, d, wh + 1)
    # the lean-to
    sx = side * (W / 2 - shed / 2 - 0.5)
    x_in, x_out = side * (W / 2 - shed - 0.8), sx + side * shed / 2
    zt = wh - 0.5
    a, b = (x_in, zt), (x_out, zt - 1.0)
    M.prism(sorted_ccw([a, b, (b[0], b[1] + 0.1), (a[0], a[1] + 0.1)]), -d / 2 + 0.4, d / 2 - 0.6, rf, mb='wood_dark')
    for y in (-d / 2 + 0.6, 0.0, d / 2 - 0.8):
        M.box(x_out - side * 0.15, y, -0.3, 0.14, 0.14, zt - 0.7, 'wood_dark')
    M.box(x_out - side * 0.15, -0.1, zt - 1.1, 0.12, d - 1.2, 0.14, 'wood_dark')
    with M.at(sx, 0):
        k = r.choice(['barrels', 'anvil', 'oven', 'timber'])
        if k == 'barrels':
            for i in range(3):
                barrel(M, r.uniform(-0.5, 0.5), -d / 4 + i * 0.9)
        elif k == 'anvil':
            M.box(0, 0, -0.1, 0.5, 0.5, 0.6, 'bark')
            M.box(0, 0, 0.45, 0.25, 0.6, 0.22, 'iron')
            M.box(0.2, 1.4, -0.1, 1.0, 1.0, 0.9, 'brick', mt='dark')
        elif k == 'oven':
            M.box(0, 0.6, -0.1, 1.7, 1.8, 0.9, 'brick')
            M.dome(0, 0.6, 0.78, 0.85, 'plaster_white', n=12, rings=4, rise=0.8, finial=None)
            M.prism(L.arch(0.5, 0.2, 'round', x0=0.0, z0=0.85), -0.5, 0.2, 'dark', k='cut')
        else:
            for i in range(4):
                M.box(r.uniform(-0.2, 0.2), -0.3 + i * 0.05, i * 0.18 - 0.02, 0.9, d * 0.55, 0.2, 'wood_raw', yaw=r.uniform(-0.05, 0.05))
    M.collide(x_out - side * 0.15, 0, 0, 0.3, d - 1.2, 2)


def sorted_ccw(pts):
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    return sorted(pts, key=lambda p: math.atan2(p[1] - cz, p[0] - cx))


# ---------------------------------------------------------------- 8
def h_spolia(M, r, W, D):
    """A house behind an antique porch: columns of different marbles taken
    from older buildings carry an entablature and a pediment or a terrace."""
    pd = r.uniform(1.6, 2.0)
    w, d = W - 1.0, D - pd - 1.0
    cy = (pd) / 2
    f1, f2 = r.uniform(3.3, 3.8), r.uniform(2.8, 3.1)
    H = f1 + f2
    brick = r.choice(BRICK)
    pl = r.choice(PLASTER)
    with M.at(0, cy):
        if r.random() < 0.5:
            banded(M, 0, 0, -0.6, w, d, f1 + 0.6, 'limestone', brick, 1.0, 0.3, first=1.8)
        else:
            M.box(0, 0, -0.6, w, d, f1 + 0.6, brick)
        M.box(0, 0, f1, w, d, f2, pl)
        M.box(0, 0, f1 - 0.1, w + 0.16, d + 0.16, 0.22, 'marble')
        M.box(0, 0, H - 0.02, w + 0.3, d + 0.3, 0.16, 'limestone')
        M.hip(0, 0, H + 0.12, w + 1.0, d + 1.0, r.uniform(1.3, 1.8), r.choice(ROOF))
        n = 4 if w > 9 else r.choice([2, 3]) if w < 7.5 else r.choice([3, 4])
        pw = min(w - 0.4, n * 1.9)
        ch = f1 - 0.5
        style = r.choice(['pediment', 'terrace', 'pediment'])
        with M.side(w, d, 0):
            M.box(0, -pd / 2, -0.5, pw + 0.5, pd + 0.1, 0.7, 'limestone_d')
            M.box(0, -pd / 2 - 0.5, -0.5, pw - 0.6, pd, 0.5, 'limestone_d')
            for i in range(n):
                x = -pw / 2 + 0.25 + (pw - 0.5) * i / (n - 1)
                column(M, x, -pd + 0.3, 0.18, ch, r=r.uniform(0.2, 0.25), m=r.choice(['marble', 'porphyry', 'verde', 'granite', 'marble']))
            M.box(0, -pd / 2 + 0.05, 0.18 + ch - 0.02, pw + 0.3, pd + 0.1, 0.45, 'marble')
            M.box(0, -pd / 2 + 0.05, 0.18 + ch + 0.4, pw + 0.5, pd + 0.3, 0.14, 'marble')
            zt = 0.18 + ch + 0.52
            if style == 'pediment':
                M.prism([(-pw / 2 - 0.25, zt - 0.02), (pw / 2 + 0.25, zt - 0.02), (0, zt + pw * 0.17)], -pd - 0.1, 0.1, 'marble', mt='roofclay_o')
            else:
                for i in range(n):
                    x = -pw / 2 + 0.25 + (pw - 0.5) * i / (n - 1)
                    M.box(x, -pd + 0.2, zt - 0.02, 0.3, 0.3, 0.95, 'marble')
                M.box(0, -pd + 0.2, zt + 0.82, pw + 0.2, 0.2, 0.12, 'marble')
                nb = int(pw / 0.3)
                for i in range(nb + 1):
                    M.lathe(-pw / 2 + 0.2 + (pw - 0.4) * i / nb, -pd + 0.2, [(0.05, 0), (0.09, 0.3), (0.04, 0.6), (0.06, 0.85)], 'marble', n=6, z=zt - 0.02)
            door(M, 0, 1.4, 2.0, r.choice(['round', 'flat']), leaf=r.choice(WOOD), surround='marble', step=False)
            for s in (-1, 1):
                if w / 2 - 1.2 > 1.8:
                    window(M, s * (w / 2 - 1.3), 1.4, 0.8, 1.0, 'round', surround=brick, grille=True, glass='dark')
            wk = dict(w=r.uniform(0.8, 1.0), hs=r.uniform(1.0, 1.3), kind=r.choice(['round', 'flat']), surround='limestone', sw=0.14)
            for x in spread(w, 3, 0.6):
                if style == 'terrace' and abs(x) < 0.5:
                    window(M, x, f1 + 0.6, 1.0, 1.8, wk['kind'], sill=None, surround='limestone', glass=lit(r))
                else:
                    window(M, x, f1 + 1.0, glass=lit(r), **wk)
            if r.random() < 0.5:
                lantern(M, r.choice([-1, 1]) * 1.3, 3.0)
        side_windows(M, r, w, d, f1 + 1.0, (1, 2, 3), wk, per=2.4)
        side_windows(M, r, w, d, 1.4, (1, 3), dict(w=0.7, hs=0.9, kind='round', surround=brick, grille=True, mull=None), per=3.2)
        if r.random() < 0.6:
            chimney(M, r, r.choice([-1, 1]) * w * 0.25, d * 0.15, H, 2.6)
        M.collide(0, 0, 0, w, d, H + 1)
    with M.at(0, cy - d / 2 - pd + 0.3):
        for x in (-pw / 2 + 0.25, pw / 2 - 0.25):
            M.collide(x, 0, 0, 0.6, 0.6, 3)


STYLES = [h_byz, h_konak, h_shop, h_tower, h_court, h_dome, h_work, h_spolia]


def house(M, seed, W, D, style):
    r = random.Random(seed * 7919 + 13)
    # the plot's own pavement: everything stands on it
    M.box(0, 0, -0.6, W - 0.3, D - 0.3, 0.64, r.choice(['paving', 'paving', 'limestone_d', 'granite']))
    STYLES[style % len(STYLES)](M, r, W, D)
