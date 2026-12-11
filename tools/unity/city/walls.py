"""The land walls of Constantinople: curtains, towers and gates.

Outer face is -y, a curtain is 22 m long (x).  The sizes and the passages
match the places the city plan gives them (so roads, guards and colliders
stay where they are); the designs are the project's own.
"""
import math, random
import citylib as L
from parts import *


def slit(M, x, z, h=1.6, w=0.28):
    window(M, x, z, w, h, 'flat', depth=0.5, mull=None, glass='dark', sill=None, reveal='limestone_d')


def flag(M, x, y, z, h=5.0, cloth='cloth_red', yaw=0.0):
    M.cyl(x, y, z - 0.3, 0.07, h + 0.3, 'wood_dark', n=6)
    M.lathe(x, y, [(0.0, 0), (0.13, 0.12), (0.0, 0.3)], 'gild', n=6, z=z + h - 0.02)
    with M.at(x, y, z, yaw):
        M.box(0.95, 0, h - 1.5, 1.85, 0.04, 1.3, cloth)
        M.box(0.95, 0, h - 0.95, 1.86, 0.05, 0.2, 'gild')


def banded_lathe(M, x, y, z, r, h, n, stone, brick, course=1.5, band=0.45, a0=0.0, taper=0.0):
    t, top, i = z, z + h, 0
    while t < top - 1e-3:
        hh = course if i % 2 == 0 else band
        hh = min(hh, top - t)
        if top - (t + hh) < 0.25:
            hh = top - t
        r0 = r - taper * (t - z) / h
        r1 = r - taper * (t + hh - z) / h
        M.lathe(x, y, [(r0, 0), (r1, hh)], stone if i % 2 == 0 else brick, n=n, z=t, a0=a0)
        t += hh
        i += 1


def ring(M, x, y, r, n, a0=0.0):
    """Frames round a circle, x pointing outwards."""
    for i in range(n):
        a = a0 + TAU * i / n
        yield M.at(x + r * math.cos(a), y + r * math.sin(a), 0, a)


# ---------------------------------------------------------------- curtains
def wall(M, v):
    r = random.Random(100 + v)
    Lw, T, H = 22.0, 5.0, 12.0
    stone, brick, course, band = [('limestone', 'brick', 1.55, 0.5), ('ashlar', 'brick_d', 2.2, 0.36),
                                  ('limestone_d', 'brick_p', 1.15, 0.3), ('limestone', 'brick', 1.9, 0.75)][v]
    banded(M, 0, 0, -1.2, Lw, T, H + 1.2, stone, brick, course, band)
    M.box(0, 0, H - 0.05, Lw, T + 0.36, 0.26, 'limestone')
    merlons(M, -Lw / 2, Lw / 2, -T / 2 + 0.36, H + 0.2, stone, 1.15, 0.85, 1.45, 0.7, cap='limestone' if v in (1, 3) else None)
    M.box(0, T / 2 - 0.3, H + 0.2, Lw, 0.6, 0.95, stone, mt='limestone')
    with M.side(Lw, T, 2):                                   # the city side
        if v == 0:
            for c in (-5.5, 5.5):
                M.prism(L.arch(7.4, 3.2, 'round', x0=c, z0=0.0), -0.08, 0.2, brick)
                M.prism(L.arch(6.6, 3.2, 'round', x0=c, z0=0.0), -0.3, 0.75, stone, k='cut')
        elif v == 1:
            for c in (-7.2, 0, 7.2):
                M.prism(L.arch(5.4, 3.6, 'pointed', x0=c, z0=0.0), -0.08, 0.2, brick)
                M.prism(L.arch(4.8, 3.6, 'pointed', x0=c, z0=0.0), -0.3, 0.9, 'limestone_d', k='cut')
            door(M, 0, 1.3, 1.9, 'round', depth=1.1, leaf='wood_dark', step=False, front=0.95)
        elif v == 2:                                          # a stair up to the wall walk
            n = 30
            for i in range(n):
                M.box(-9.6 + i * 0.62, -0.75, -0.3, 0.64, 1.5, 0.3 + (i + 1) * H / n, stone if i % 5 else 'limestone')
            M.prism(L.arch(3.0, 2.6, 'round', x0=7.6, z0=0.0), -0.3, 0.8, brick, k='cut')
        else:
            for c in (-6.8, 0, 6.8):
                M.prism(L.arch(5.2, 2.6, 'segment', x0=c, z0=0.0), -0.3, 0.7, brick, k='cut')
            for c in (-3.4, 3.4):
                M.box(c, -0.3, -0.5, 1.3, 0.7, H + 0.4, stone)
        lantern(M, {1: 3.6, 2: 4.0}.get(v, r.choice([-9.5, 9.5, 0.2])), 4.6)
    with M.side(Lw, T, 0):                                   # the field side
        if v == 2:
            M.frustum(0, -0.9, -1.2, 4.4, 2.4, 3.6, 1.2, H * 0.72, stone, oy=0.5)
        if v == 3:
            M.box(0, -0.06, 6.2, 2.6, 0.2, 1.7, 'marble')
            M.box(0, -0.1, 6.5, 1.9, 0.2, 1.1, 'porphyry')
        for x in spread(Lw, 4, 1.6):
            if v == 2 and abs(x) < 3:
                continue
            if v == 3 and abs(x) < 2.5:
                continue
            slit(M, x, 7.2)
        for x in spread(Lw, 3, 3.0):
            M.box(x, -0.1, H - 0.5, 0.3, 0.4, 0.26, 'limestone_d')
    M.collide(0, 0, -1.2, Lw, T, H + 3.0)


def tower_sq(M, v):
    r = random.Random(200 + v)
    S, H = 12.0, 19.5
    stone, brick, course, band = [('limestone', 'brick', 1.55, 0.5), ('ashlar', 'brick_d', 2.0, 0.4), ('limestone_d', 'brick', 1.2, 0.32)][v]
    M.frustum(0, 0, -1.2, S + 0.7, S + 0.7, S, S, 3.6, stone)
    banded(M, 0, 0, 2.2, S, S, H - 2.2, stone, brick, course, band)
    for i in range(3):                                         # corbelled head
        M.box(0, 0, H - 0.1 + i * 0.26, S + 0.28 * (i + 1), S + 0.28 * (i + 1), 0.28, 'limestone' if i != 1 else brick)
    top = H + 0.68
    St = S + 0.84
    for s in range(4):
        with M.side(St, St, s):
            merlons(M, -St / 2, St / 2, 0.36, top, stone, 1.2, 0.9, 1.5, 0.7, cap='limestone' if v != 2 else None)
        with M.side(S, S, s):
            if s != 2:
                for x in (-2.6, 2.6):
                    slit(M, x, 6.0)
                    slit(M, x, 11.0)
            if v == 0:
                window(M, 0, 14.6, 1.3, 1.5, 'round', surround=brick, sw=0.3, depth=0.6, mull=None, glass='dark')
            elif v == 1:
                for x in (-1.5, 1.5):
                    window(M, x, 14.4, 1.0, 1.6, 'round', surround=brick, sw=0.25, depth=0.6, mull=None, glass='dark')
                M.box(0, -0.05, 9.0, 1.6, 0.16, 1.6, 'marble')
            else:
                window(M, 0, 14.2, 1.6, 1.4, 'pointed', surround='limestone', sw=0.3, depth=0.6, mull=None, glass='dark')
    with M.side(S, S, 2):
        door(M, 0, 1.6, 2.2, 'round', depth=0.7, leaf='wood_dark', surround=brick, step=False)
        lantern(M, 1.9, 3.6)
    if v == 1:
        M.box(0, 0, top - 0.1, S - 2.6, S - 2.6, 1.3, stone)
        M.hip(0, 0, top + 1.15, S - 1.8, S - 1.8, 3.6, 'roofclay_o', ridge=0)
    elif v == 2:                                               # a timber hoarding under a roof
        M.box(0, 0, top + 1.3, St + 1.2, St + 1.2, 0.2, 'wood_dark')
        for sx in (-1, 1):
            for sy in (-1, 1):
                M.box(sx * (St / 2 - 0.35), sy * (St / 2 - 0.35), top - 0.1, 0.3, 0.3, 3.6, 'wood_dark')
        M.box(0, 0, top + 1.45, St + 1.0, St + 1.0, 1.9, 'wood_raw')
        for s in range(4):
            with M.side(St + 1.0, St + 1.0, s):
                for x in spread(St + 1.0, 5, 0.6):
                    window(M, x, top + 1.9, 0.9, 0.7, 'flat', depth=0.3, mull=None, glass='dark', sill=None, reveal='wood_dark')
        M.hip(0, 0, top + 3.3, St + 2.4, St + 2.4, 2.6, 'roofslate', ridge=0)
    else:
        flag(M, 0, 0, top - 0.2, 6.5, r.choice(CLOTH))
    M.collide(0, 0, -1.2, S, S, H + 4.5)


def tower_oct(M, v):
    r = random.Random(300 + v)
    R, H = 6.7, 19.5
    a0 = TAU / 16
    stone, brick, course, band = [('limestone', 'brick', 1.55, 0.5), ('limestone_d', 'brick_p', 1.9, 0.4), ('ashlar', 'brick', 1.3, 0.5)][v]
    M.lathe(0, 0, [(R + 0.5, 0), (R, 3.6)], stone, n=8, z=-1.2, a0=a0)
    banded_lathe(M, 0, 0, 2.2, R, H - 2.2, 8, stone, brick, course, band, a0=a0)
    M.lathe(0, 0, [(R + 0.2, 0), (R + 0.55, 0.3), (R + 0.55, 0.62)], 'limestone', n=8, z=H - 0.1, a0=a0)
    top = H + 0.5
    ap = (R + 0.5) * math.cos(TAU / 16)                         # apothem of the head
    side = 2 * (R + 0.5) * math.sin(TAU / 16)
    for i, fr in enumerate(ring(M, 0, 0, ap, 8)):
        with fr:
            with M.at(0, 0, 0, math.pi / 2):                  # wall frame: -y outwards
                merlons(M, -side / 2 + 0.25, side / 2 - 0.25, 0.42, top, stone, 1.1, 0.8, 1.45, 0.7, cap='limestone' if v == 2 else None)
    apb = R * math.cos(TAU / 16)
    for i, fr in enumerate(ring(M, 0, 0, apb, 8)):
        with fr:
            with M.at(0, 0, 0, math.pi / 2):
                if i == 2:                                      # towards the city (+y)
                    door(M, 0, 1.5, 2.1, 'round', depth=0.7, leaf='wood_dark', surround=brick, step=False)
                    continue
                if i % 2 == 0 or v == 1:
                    slit(M, 0, 6.0)
                    slit(M, 0, 10.8)
                if v == 0:
                    window(M, 0, 14.6, 1.1, 1.4, 'round', surround=brick, sw=0.25, depth=0.6, mull=None, glass='dark')
                elif v == 2 and i % 2 == 1:
                    window(M, 0, 14.4, 1.4, 1.5, 'pointed', surround='limestone', sw=0.28, depth=0.6, mull=None, glass='dark')
    if v == 0:
        M.lathe(0, 0, [(R - 1.5, 0), (R - 1.5, 1.0), (R - 0.9, 1.2), (0, 6.2)], 'lead', n=8, z=top - 0.1, a0=a0, mb=stone)
        M.lathe(0, 0, [(0.12, 0), (0.3, 0.3), (0.1, 0.7), (0.0, 1.5)], 'gild', n=8, z=top + 5.9)
    elif v == 1:                                               # a second, narrower stage
        banded_lathe(M, 0, 0, top - 0.1, R - 2.2, 5.2, 8, stone, brick, course, band, a0=a0)
        M.lathe(0, 0, [(R - 2.0, 0), (R - 1.7, 0.3), (R - 1.7, 0.55)], 'limestone', n=8, z=top + 5.0, a0=a0)
        ap2 = (R - 1.7) * math.cos(TAU / 16)
        s2 = 2 * (R - 1.7) * math.sin(TAU / 16)
        for fr in ring(M, 0, 0, ap2, 8):
            with fr:
                with M.at(0, 0, 0, math.pi / 2):
                    merlons(M, -s2 / 2 + 0.2, s2 / 2 - 0.2, 0.36, top + 5.5, stone, 0.95, 0.7, 1.2, 0.6)
        flag(M, 0, 0, top + 5.3, 6.0, r.choice(CLOTH))
    else:
        flag(M, 0, 0, top - 0.2, 7.0, r.choice(CLOTH))
        M.cyl(0, 0, top - 0.1, 1.6, 0.9, stone, n=8, a0=a0)
    c = 2 * R * 0.863
    M.collide(0, 0, -1.2, c, c, H + 4.5)


def outer_wall(M, v):
    Lw, T, H = 22.0, 2.6, 7.0
    stone, brick = [('limestone_d', 'brick'), ('rubble', 'brick_d')][v]
    banded(M, 0, 0, -1.2, Lw, T, H + 1.2, stone, brick, 1.7 if v == 0 else 2.4, 0.4)
    M.box(0, 0, H - 0.05, Lw, T + 0.24, 0.22, 'limestone')
    merlons(M, -Lw / 2, Lw / 2, -T / 2 + 0.3, H + 0.15, stone, 1.0, 0.8, 1.2, 0.6)
    with M.side(Lw, T, 0):
        for x in spread(Lw, 5, 1.4):
            slit(M, x, 3.6, h=1.3)
        if v == 1:
            for x in (-7.3, 0, 7.3):
                M.frustum(x, -0.5, -1.2, 1.8, 1.6, 1.4, 0.5, H * 0.8, stone, oy=0.4)
    with M.side(Lw, T, 2):
        for x in spread(Lw, 4 if v == 0 else 3, 0.6):
            M.prism(L.arch(3.6, 2.0, 'segment' if v == 0 else 'round', x0=x, z0=0.0), -0.3, 0.6, brick, k='cut')
    M.collide(0, 0, -1.2, Lw, T, H + 3.4)


def outer_tower(M, v):
    H = 10.2
    if v == 0:                                                 # half-round, bowed to the field
        M.box(0, 1.6, -1.2, 7.0, 4.0, H + 1.2, 'limestone_d')
        banded_lathe(M, 0, 0, -1.2, 3.5, H + 1.2, 16, 'limestone_d', 'brick', 1.7, 0.4)
        M.lathe(0, 0, [(3.6, 0), (3.85, 0.25), (3.85, 0.5)], 'limestone', n=16, z=H - 0.1)
        for fr in ring(M, 0, 0, 3.5, 8, a0=TAU / 16 + math.pi):
            with fr:
                M.box(0, 0, H + 0.35, 0.6, 1.0, 1.2, 'limestone_d')
        M.box(0, 2.6, H - 0.05, 7.2, 2.4, 0.3, 'limestone')
        merlons(M, -3.5, 3.5, 3.4, H + 0.2, 'limestone_d', 0.9, 0.7, 1.1, 0.5)
        with M.at(0, -3.5):
            slit(M, 0, 4.0, h=1.4)
    else:
        banded(M, 0, 0, -1.2, 7.0, 7.0, H + 1.2, 'rubble', 'brick_d', 2.4, 0.4)
        M.box(0, 0, H - 0.05, 7.5, 7.5, 0.3, 'limestone')
        for s in range(4):
            with M.side(7.5, 7.5, s):
                merlons(M, -3.75, 3.75, 0.3, H + 0.2, 'rubble', 0.95, 0.7, 1.1, 0.6)
            with M.side(7.0, 7.0, s):
                if s != 2:
                    slit(M, 0, 4.0, h=1.4)
        M.hip(0, 0, H + 0.2, 5.2, 5.2, 1.9, 'roofclay_o', ridge=0)
    M.collide(0, 0, -1.2, 7.2, 8.2, H + 3.8)


# ---------------------------------------------------------------- gates
def great_gate(M):
    """The great gate: three arches (the middle one for the road) in a
    marble-faced gatehouse between two towers."""
    D = 14.0
    # the towers
    for s in (-1, 1):
        with M.at(s * 16.2, 0):
            M.frustum(0, 0, -1.2, 12.6, D + 0.6, 12.0, D, 4.0, 'marble')
            banded(M, 0, 0, 2.6, 12.0, D, 7.4, 'marble', 'porphyry', 3.3, 0.4)
            banded(M, 0, 0, 10.0, 12.0, D, 12.0, 'limestone', 'brick', 1.6, 0.5)
            for i in range(3):
                M.box(0, 0, 21.9 + i * 0.28, 12.3 + 0.3 * i, D + 0.3 + 0.3 * i, 0.3, 'limestone' if i != 1 else 'brick')
            for q in range(4):
                ln = 12.9 if q % 2 == 0 else D + 0.9
                with M.side(12.9, D + 0.9, q):
                    merlons(M, -ln / 2, ln / 2, 0.38, 22.7, 'limestone', 1.25, 0.9, 1.6, 0.75, cap='limestone')
            for q in (0, 2):
                with M.side(12.0, D, q):
                    for x in (-2.8, 2.8):
                        slit(M, x, 6.2, h=1.8)
                        window(M, x, 16.4, 1.3, 1.7, 'round', surround='brick', sw=0.3, depth=0.6, mull=None, glass='dark')
                    M.box(0, -0.05, 11.2, 3.0, 0.2, 2.2, 'marble')
                    M.box(0, -0.1, 11.6, 2.2, 0.2, 1.4, 'porphyry')
            M.box(0, 0, 22.6, 7.5, 9.0, 1.6, 'limestone')
            M.hip(0, 0, 24.15, 8.6, 10.2, 3.2, 'lead')
            flag(M, 0, 0, 27.3, 5.5, 'cloth_red')
        M.collide(s * 16.2, 0, -1.2, 12.0, D, 26.0)
    # the gatehouse
    banded(M, 0, 0, -1.2, 21.0, D, 14.0, 'marble', 'porphyry', 4.2, 0.35)
    M.box(0, 0, 12.6, 21.4, D + 0.4, 0.5, 'marble')
    M.box(0, 0, 13.0, 21.8, D + 0.8, 0.35, 'marble')
    banded(M, 0, 0, 13.3, 21.0, D, 4.7, 'limestone', 'brick', 1.5, 0.45)
    M.box(0, 0, 17.9, 21.6, D + 0.6, 0.4, 'limestone')
    for q in (0, 2):
        with M.side(21.6, D + 0.6, q):
            merlons(M, -10.8, 10.8, 0.38, 18.25, 'limestone', 1.2, 0.9, 1.5, 0.75, cap='limestone')
        with M.side(21.0, D, q):
            # the arches' marble frames, pilasters between them
            M.prism(L.arch(9.0, 7.4, 'round', x0=0, z0=0.0), -0.14, 0.2, 'marble')
            for s in (-1, 1):
                M.prism(L.arch(4.6, 5.6, 'round', x0=s * 7.2, z0=0.0), -0.12, 0.2, 'marble')
                for x in (4.6, 9.75):
                    M.box(s * x, -0.16, -1.0, 0.9, 0.4, 13.6, 'marble')
                    M.box(s * x, -0.2, 11.3, 1.2, 0.5, 0.5, 'marble')
                    M.box(s * x, -0.2, -1.0, 1.2, 0.5, 1.9, 'porphyry')
            # the attic: a bronze inscription between gilded roundels
            M.box(0, -0.06, 14.2, 11.0, 0.2, 2.2, 'marble')
            M.box(0, -0.1, 14.7, 9.6, 0.2, 0.35, 'bronze')
            M.box(0, -0.1, 15.4, 9.6, 0.2, 0.35, 'bronze')
            for s in (-1, 1):
                with M.at(s * 8.0, -0.02, 15.3):
                    M.prism([(0.9 * math.cos(TAU * i / 16), 0.9 * math.sin(TAU * i / 16)) for i in range(16)], -0.14, 0.1, 'gild')
    M.prism(L.arch(7.6, 7.6, 'round', x0=0, z0=0.03), -D / 2 - 0.5, D / 2 + 0.5, 'limestone', k='cut')
    for s in (-1, 1):
        M.prism(L.arch(3.6, 5.8, 'round', x0=s * 7.2, z0=0.03), -D / 2 - 0.5, D / 2 + 0.5, 'limestone', k='cut')
        # bronze leaves folded back inside the passage
        M.box(s * 3.72, -2.2, 0.0, 0.16, 3.6, 9.0, 'bronze', k='ins')
        M.box(s * 3.72, -2.2, 3.0, 0.24, 3.7, 0.3, 'gild', k='ins')
        M.box(s * 3.72, -2.2, 6.0, 0.24, 3.7, 0.3, 'gild', k='ins')
    for x in (-9.75, -4.6, 4.6, 9.75):
        M.collide(x, 0, -1.2, 1.6 if abs(x) < 5 else 1.5, D, 19.0)
    M.collide(0, 0, 12.8, 21.0, D, 7.2)
    for s in (-1, 1):
        M.light(s * 3.2, -D / 2 - 0.5, 6.0, reach=14)
        M.light(s * 3.2, D / 2 + 0.5, 6.0, reach=14)


def side_gate(M, v):
    """A lesser gate: one arch between two towers (octagonal, square or round)."""
    D = 10.0
    stone, brick = [('limestone', 'brick'), ('ashlar', 'brick_d'), ('limestone_d', 'brick_p')][v]
    kind = ['round', 'pointed', 'round'][v]
    for s in (-1, 1):
        with M.at(s * 8.8, 0):
            if v == 0:
                a0 = TAU / 16
                M.lathe(0, 0, [(5.4, 0), (4.95, 3.4)], stone, n=8, z=-1.2, a0=a0)
                banded_lathe(M, 0, 0, 2.0, 4.95, 15.6, 8, stone, brick, 1.5, 0.45, a0=a0)
                M.lathe(0, 0, [(5.1, 0), (5.4, 0.3), (5.4, 0.6)], 'limestone', n=8, z=17.5, a0=a0)
                ap, sd = 5.4 * math.cos(a0), 2 * 5.4 * math.sin(a0)
                for fr in ring(M, 0, 0, ap, 8):
                    with fr:
                        with M.at(0, 0, 0, math.pi / 2):
                            merlons(M, -sd / 2 + 0.2, sd / 2 - 0.2, 0.36, 18.0, stone, 1.0, 0.75, 1.3, 0.6)
                M.lathe(0, 0, [(3.4, 0), (3.4, 0.8), (3.9, 1.0), (0, 5.0)], 'lead', n=8, z=17.9, a0=a0, mb=stone)
                M.lathe(0, 0, [(0.1, 0), (0.26, 0.3), (0.0, 1.2)], 'gild', n=8, z=22.7)
                for fr in list(ring(M, 0, 0, 4.95 * math.cos(a0), 8))[::2]:
                    with fr:
                        with M.at(0, 0, 0, math.pi / 2):
                            slit(M, 0, 6.5)
                            slit(M, 0, 11.5)
            elif v == 1:
                M.frustum(0, 0, -1.2, 9.7, 9.7, 9.18, 9.18, 3.4, stone)
                banded(M, 0, 0, 2.0, 9.18, 9.18, 15.6, stone, brick, 2.0, 0.4)
                for i in range(3):
                    M.box(0, 0, 17.5 + i * 0.26, 9.4 + 0.3 * i, 9.4 + 0.3 * i, 0.28, 'limestone' if i != 1 else brick)
                for q in range(4):
                    with M.side(10.0, 10.0, q):
                        merlons(M, -5.0, 5.0, 0.36, 18.25, stone, 1.1, 0.8, 1.4, 0.65, cap='limestone')
                    with M.side(9.18, 9.18, q):
                        slit(M, -1.8, 6.5)
                        slit(M, 1.8, 11.5)
                flag(M, 0, 0, 18.0, 5.0, 'cloth_blue' if s < 0 else 'cloth_red')
            else:
                M.lathe(0, 0, [(5.2, 0), (4.6, 3.4)], stone, n=20, z=-1.2)
                banded_lathe(M, 0, 0, 2.0, 4.6, 14.6, 20, stone, brick, 1.3, 0.4)
                M.lathe(0, 0, [(4.7, 0), (5.2, 0.5), (5.2, 0.9)], 'limestone', n=20, z=16.5)
                for fr in ring(M, 0, 0, 4.9, 12):
                    with fr:
                        M.box(0, 0, 17.3, 0.55, 1.2, 1.2, stone)
                M.lathe(0, 0, [(4.4, 0), (4.4, 1.6), (5.0, 1.8), (0, 7.4)], 'roofclay_o', n=20, z=17.3, mb=stone)
                M.lathe(0, 0, [(0.1, 0), (0.26, 0.3), (0.0, 1.2)], 'gild', n=8, z=24.5)
                for fr in list(ring(M, 0, 0, 4.58, 6, a0=0.3)):
                    with fr:
                        with M.at(0, 0, 0, math.pi / 2):
                            slit(M, 0, 6.5)
                            slit(M, 0, 11.5)
        M.collide(s * 8.8, 0, -1.2, 9.18, 9.18, 21.0)
    banded(M, 0, 0, -1.2, 9.6, D, 14.6, stone, brick, 1.6, 0.45)
    M.box(0, 0, 13.3, 10.0, D + 0.4, 0.3, 'limestone')
    for q in (0, 2):
        with M.side(10.0, D + 0.4, q):
            merlons(M, -4.2, 4.2, 0.36, 13.55, stone, 1.1, 0.8, 1.35, 0.65)
        with M.side(9.6, D, q):
            M.prism(L.arch(6.2, 6.0, kind, x0=0, z0=0.0), -0.12, 0.2, 'marble' if v != 1 else brick)
            M.box(0, -0.06, 10.6, 3.0, 0.2, 1.4, 'marble')
            M.box(0, -0.1, 10.85, 2.4, 0.2, 0.9, ['porphyry', 'verde', 'bronze'][v])
    M.prism(L.arch(5.2, 6.2, kind, x0=0, z0=0.03), -D / 2 - 0.5, D / 2 + 0.5, 'limestone', k='cut')
    for s in (-1, 1):
        M.box(s * 2.52, -1.6, 0.0, 0.14, 2.6, 7.4, 'wood_dark', k='ins')
        M.box(s * 2.52, -1.6, 2.4, 0.2, 2.7, 0.25, 'iron', k='ins')
        M.box(s * 2.52, -1.6, 5.0, 0.2, 2.7, 0.25, 'iron', k='ins')
        M.collide(s * 3.2, 0, -1.2, 1.2, D, 15.0)
        M.light(s * 2.0, -D / 2 - 0.4, 5.0, reach=12)
    M.collide(0, 0, 9.5, 7.6, D, 5.5)


def plan():
    p = {}
    for v in range(4):
        p['wall_%d' % v] = (wall, (v,))
    for v in range(3):
        p['tower_sq_%d' % v] = (tower_sq, (v,))
        p['tower_oct_%d' % v] = (tower_oct, (v,))
        p['side_gate_%d' % v] = (side_gate, (v,))
    for v in range(2):
        p['outer_wall_%d' % v] = (outer_wall, (v,))
        p['outer_tower_%d' % v] = (outer_tower, (v,))
    p['great_gate'] = (great_gate, ())
    return p
