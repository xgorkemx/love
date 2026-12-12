"""Dunhuang market stalls and inns (agent H).

    stall_0..5   six Tang market stalls on the old market_stall's plan: the
        counter collider 3.6 x 1.8 x 1.0 centred at (0, 0.2), footprint within
        about 4.6 x 3.3 (x +-2.3, y -1.8..1.6).  Customers stand at -y; the
        stall keeper stands at (0, 1.55), which is kept free.
        0 fruit (indigo awning, baskets, melons)       1 cloth (ridge tent, bolts)
        2 pottery (two parasols, jars on mats)          3 spices (tiled kiosk roof, open sacks)
        4 lanterns (hanging frame, glowing lanterns)    5 felt and carpets (felt lean-to, rugs)
    inn_0, inn_1   two-storey inns on the old inn's plan (16.8 x 12.8, door at
        the front centre).  inn_0: a walled front courtyard behind a gate house
        (the door), the hall at the back with a balcony on its pent roof.
        inn_1: a street-front tavern with a projecting balcony and a rear yard
        reached through a side courtyard gate.  Near the inn's front-left a
        stall keeper stands at (-6, -5.95), so walls stay behind y = -5.6 there.

Front is -y (citylib); every part overlaps what carries it.
"""
import math, random
import tang as T
import shops as S

TAU = 2 * math.pi


# ================================================================== small parts
def ball(M, x, y, z, r, m, n=8, sq=1.0):
    """A round fruit / melon resting on z."""
    h = 2 * r * sq
    M.lathe(x, y, [(0.0, 0.0), (r * 0.72, h * 0.12), (r, h * 0.5), (r * 0.72, h * 0.88), (0.0, h)], m, n=n, z=z - 0.01)


def post(M, x, y, h, m='t_timber_dark', s=0.1, z=-0.2):
    M.box(x, y, z, s, s, h - z, m)


def base(M, m='t_paving'):
    """The stall's plot: a slab of paving just proud of the street that
    everything stands on (so the stall is one connected piece)."""
    M.box(0, 0.05, -0.3, 4.5, 3.1, 0.33, m)


def trestle(M, y=-0.1, w=3.5, d=0.95, h=0.92, top='t_timber', leg='t_timber_dark', skirt=None):
    """A trestle counter: a thick board on two splayed A-legs, a stretcher
    and an optional cloth skirt hanging in front.  Returns the top z."""
    base(M)
    M.box(0, y, h - 0.08, w, d, 0.08, top)
    for sx in (-1, 1):
        x = sx * (w / 2 - 0.3)
        for s in (-1, 1):
            M.prism([(y + s * (d / 2 - 0.02), -0.15), (y + s * (d / 2 - 0.12), -0.15), (y + s * 0.05, h - 0.05),
                     (y + s * 0.16, h - 0.05)], x - 0.05, x + 0.05, leg, axis='x')
        M.box(x, y, h * 0.35, 0.08, d * 0.75, 0.08, leg)
    M.box(0, y, h * 0.35 + 0.01, w - 0.5, 0.07, 0.07, leg)
    if skirt:
        M.box(0, y - d / 2 + 0.01, h - 0.45, w - 0.1, 0.04, 0.42, skirt)
        M.box(0, y - d / 2 - 0.01, h - 0.12, w - 0.05, 0.06, 0.07, 't_timber_dark')
    M.collide(0, 0.2, 0, 3.6, 1.8, 1.0)
    return h


def valance(M, x0, x1, y, z, h=0.25, ms=('t_cloth_red', 't_cloth_ochre'), n=None):
    """A row of pointed cloth tabs hanging from z along x (in the y = y plane)."""
    n = n or max(2, int((x1 - x0) / 0.42))
    w = (x1 - x0) / n
    for i in range(n):
        a = x0 + i * w
        M.prism([(a, z + 0.04), (a + w, z + 0.04), (a + w, z - h * 0.5), (a + w / 2, z - h), (a, z - h * 0.5)],
                y - 0.015, y + 0.015, ms[i % len(ms)], axis='y')


def parasol(M, x, y, R, top, m='t_cloth_red', lin='t_cloth_white', pole='t_timber_dark', n=16, tilt_m=None):
    """A big oiled-paper market parasol on a pole: a scalloped shallow cone
    whose rim is at top - rise, with a knob on the apex."""
    rise = R * 0.32
    z0 = top - rise
    M.lathe(x, y, [(0.0, rise - 0.07), (R, 0.0), (R, 0.04), (0.0, rise)], m, n=n, z=z0, lobes=8, lobe=0.06)
    M.lathe(x, y, [(0.1, -0.05), (0.06, 0.1), (0.0, 0.2)], 't_gild', n=6, z=top - 0.04)
    M.cyl(x, y, -0.3, 0.045, top + 0.25, pole, n=6)
    M.lathe(x, y, [(0.16, 0), (0.12, 0.25), (0.0, 0.32)], 't_timber_dark', n=6, z=z0 - 0.3)   # runner
    for i in range(4):                                     # four ribs showing under the cone
        a = TAU * (i + 0.5) / 4
        T.sweep(M, [(x + 0.06 * math.cos(a), y + 0.06 * math.sin(a), z0 - 0.15),
                     (x + R * 0.55 * math.cos(a), y + R * 0.55 * math.sin(a), z0 + rise * 0.42)], 0.025, 0.025,
                pole, sink=0.03)


# ================================================================== stalls
def stall_0(M):
    """Fruit: an indigo awning sloping to the front on four posts, a red
    scalloped valance, baskets of apricots, grapes and pomegranates and a
    heap of Hami melons on a stepped display."""
    h = trestle(M, skirt='t_cloth_indigo')
    y = -0.1
    # a stepped back shelf on the counter
    M.box(0, y + 0.25, h - 0.01, 3.2, 0.38, 0.2, 't_timber')
    for x, m in ((-1.35, 't_cloth_ochre'), (-0.75, 't_herb'), (0.6, 't_cloth_red'), (1.25, 't_glaze_amber')):
        S.basket(M, x, y - 0.2, h, r=0.24, h=0.16, m='t_straw', top=m, n=8)
    for i, x in enumerate((-1.2, -0.4, 0.4, 1.2)):
        S.basket(M, x, y + 0.25, h + 0.19, r=0.2, h=0.14, m='t_straw',
                 top=('t_glaze_green', 't_cloth_ochre', 't_herb', 't_cloth_red')[i], n=8)
    for x, yy, zz in ((-0.18, -0.25, 0), (0.12, -0.15, 0), (-0.03, -0.22, 0.15)):
        ball(M, x, y + yy, h + zz, 0.13, 't_glaze_green', sq=0.75)
    # melons and crates on the ground at the right
    S.crate(M, 2.0, -0.7, 0, 0.55)
    for x, yy, zz in ((1.85, -0.8, 0.43), (2.1, -0.6, 0.43), (1.95, -0.68, 0.56)):
        ball(M, x, yy, zz, 0.14, 't_glaze_amber', sq=0.75)
    S.basket(M, -2.0, -0.75, 0, r=0.3, h=0.35, m='t_straw', top='t_cloth_ochre', n=8)
    # posts and awning
    for sx in (-1, 1):
        post(M, sx * 2.05, -1.35, 2.15)
        post(M, sx * 2.05, 1.25, 2.7)
    for yy, z in ((-1.35, 2.1), (1.25, 2.65)):
        M.box(0, yy, z - 0.08, 4.3, 0.1, 0.1, 't_timber_dark')
    M.prism([(-1.7, 2.05), (1.5, 2.72), (1.5, 2.77), (-1.7, 2.1)], -2.3, 2.3, 't_cloth_indigo', axis='x')
    valance(M, -2.3, 2.3, -1.68, 2.08, 0.3, ('t_cloth_red', 't_cloth_ochre'))
    # a hanging string of gourds at the left front post
    for i in range(3):
        ball(M, -1.9, -1.35, 1.75 - i * 0.24, 0.1, 't_glaze_amber', n=6, sq=1.1)
    M.box(-1.9, -1.35, 1.1, 0.02, 0.02, 0.98, 't_straw')


def stall_1(M):
    """Cloth: a red-and-ochre ridge tent on posts, bolts of silk standing at
    both ends of the counter, folded lengths on it and cloth hung on poles."""
    h = trestle(M, top='t_timber_pale', skirt='t_cloth_red')
    y = -0.1
    r = random.Random(11)
    cl = ['t_cloth_indigo', 't_cloth_red', 't_cloth_white', 't_cloth_green', 't_cloth_ochre']
    for i, x in enumerate((-0.9, -0.2, 0.5)):
        S.stack(M, x, y, h, 0.55, 0.45, 4 + i, [cl[(i + j) % 5] for j in range(5)], h=0.06, r=r)
    for x in (1.1, 1.38):
        S.bolt_end(M, x, h, r=0.12, L=0.6, m=cl[int(x * 10) % 5], y0=y + 0.3)
    for sx in (-1, 1):
        for j in range(4):
            S.bolt_up(M, sx * (1.95 + (j % 2) * 0.05), -0.75 + j * 0.27, 0, r=0.11, h=1.0 + 0.12 * (j % 3),
                      m=cl[(j + (sx > 0) * 2) % 5])
    # tent: posts, ridge, two cloth slopes
    for sx in (-1, 1):
        post(M, sx * 2.1, -1.3, 2.05)
        post(M, sx * 2.1, 1.3, 2.05)
        post(M, sx * 2.1, 0.0, 2.85, s=0.12)
    M.box(0, 0.0, 2.72, 4.4, 0.12, 0.12, 't_timber_dark')
    for s, m in ((-1, 't_cloth_red'), (1, 't_cloth_ochre')):
        M.prism([(0.0, 2.86), (s * 1.6, 2.0), (s * 1.6, 1.95), (0.0, 2.81)], -2.3, 2.3, m, axis='x')
    for sx in (-1, 1):                                   # gable flaps
        M.prism([(-1.55, 1.98), (1.55, 1.98), (0.0, 2.8)], sx * 2.28 - 0.02, sx * 2.28 + 0.02, 't_cloth_ochre', axis='x')
    valance(M, -2.3, 2.3, -1.585, 2.0, 0.22, ('t_cloth_white', 't_cloth_red'))
    # lengths of cloth hung from the side rails
    for sx in (-1, 1):
        M.box(sx * 2.1, -0.65, 1.95, 0.08, 1.3, 0.08, 't_timber_dark')
        for j, m in enumerate(('t_cloth_green', 't_cloth_indigo', 't_cloth_white')):
            M.box(sx * (2.1 + 0.02 * (j - 1)), -1.1 + j * 0.42, 1.15, 0.03, 0.34, 0.85, m)


def stall_2(M):
    """Pottery: two scalloped parasols, a low bench and straw mats set with
    green- and amber-glazed jars, vases and stacked bowls."""
    h = 0.55
    y = -0.05
    base(M, 't_stone')
    M.box(0, 0.35, -0.03, 3.9, 1.9, 0.05, 't_straw')                  # mat
    for sx in (-1, 1):                                                  # low benches
        M.box(sx * 0.95, y, h - 0.07, 1.5, 0.7, 0.07, 't_timber')
        for lx in (-0.6, 0.6):
            M.box(sx * 0.95 + lx, y, -0.05, 0.1, 0.6, h - 0.02, 't_timber_dark')
    M.collide(0, 0.2, 0, 3.6, 1.8, 1.0)
    gl = ['t_glaze_green', 't_glaze_amber', 't_pottery', 't_glaze_green']
    for i, x in enumerate((-1.5, -1.05, -0.6, 0.55, 1.0, 1.45)):
        S.vase(M, x, y - 0.1, h, s=0.9 + 0.25 * (i % 2), m=gl[i % 4], n=8)
    for x in (-0.3, 0.3):                                               # stacked bowls
        for k in range(3):
            M.lathe(x, y + 0.1, [(0.07, 0), (0.17, 0.09), (0.15, 0.1)], gl[k], n=8, z=h - 0.01 + k * 0.06)
    for x, s in ((-1.7, 1.2), (-1.15, 1.0), (1.2, 1.1), (1.75, 1.3)):
        S.jar(M, x, -0.85, 0, s=s, m='t_pottery' if s > 1.1 else 't_glaze_amber', lid=None, n=8)
    S.jar(M, 0.0, -0.95, 0, s=0.9, m='t_glaze_green', lid='t_cloth_red', n=8)
    for x in (-1.5, 1.4):
        S.jar(M, x, 0.95, 0, s=1.35, m='t_pottery', lid='t_cloth_indigo', n=8)
    parasol(M, -1.05, 0.15, 1.3, 2.75, m='t_cloth_red')
    parasol(M, 1.05, 0.15, 1.3, 2.6, m='t_cloth_ochre')


def stall_3(M):
    """Spices: a little tiled kiosk roof on four red posts, open sacks heaped
    with red, ochre, green and yellow spice, a beam balance and herb
    bundles hanging from the tie beam."""
    h = trestle(M, top='t_timber', skirt='t_cloth_green')
    y = -0.1
    tops = ['t_cloth_red', 't_cloth_ochre', 't_herb', 't_glaze_amber', 't_earth_red', 't_cloth_white']
    for i, x in enumerate((-1.4, -0.85, -0.3, 0.75, 1.3)):
        S.basket(M, x, y - 0.12, h, r=0.22, h=0.12, m='t_straw', top=tops[i], n=8)
    S.scale(M, 0.22, y + 0.2, h)
    for i, x in enumerate((-1.95, -1.45, 1.5, 2.0)):
        S.sack(M, x, -0.95, 0, r=0.22, m='t_cloth_white' if i % 2 else 't_felt', top=tops[(i + 2) % 6], n=8)
    for x in (-1.3, 1.3):
        S.jar(M, x, y + 0.3, h, s=0.55, m='t_glaze_green', lid='t_cloth_red', n=8)
    for sx in (-1, 1):
        T.column(M, sx * 1.95, -1.05, 0.0, 2.35, r=0.08, m='t_red', base='t_stone', n=6)
        T.column(M, sx * 1.95, 1.25, 0.0, 2.35, r=0.08, m='t_red', base='t_stone', n=6)
        M.box(sx * 1.95, 0.1, 2.2, 0.14, 2.6, 0.18, 't_timber_dark')
    for yy in (-1.05, 1.25):
        M.box(0, yy, 2.2, 4.2, 0.14, 0.18, 't_red')
    T.roof(M, 'xieshan', 0, 0.1, 2.38, 4.7, 3.3, 0.95, tile='t_tile_grey', over=0.45, res=0, ornament='simple')
    for i, x in enumerate((-1.2, -0.6, 0.6, 1.2)):
        S.bundle(M, x, -1.05, 2.22, m=('t_herb', 't_cloth_ochre', 't_herb', 't_earth_red')[i], L=0.35)
    with M.at(0, -1.12, 0):
        T.signboard(M, 0, 1.92, 0.9, 0.26, r=random.Random(3), chars=2)


def stall_4(M):
    """Lanterns: a frame of posts with two cross bars hung with glowing
    lanterns of several colours and sizes, a green cloth top, more lanterns
    and folded paper on the counter."""
    h = trestle(M, top='t_black_lac', skirt='t_cloth_red')
    y = -0.1
    for sx in (-1, 1):
        post(M, sx * 2.05, -1.2, 2.7, m='t_red', s=0.12)
        post(M, sx * 2.05, 1.2, 2.7, m='t_red', s=0.12)
        M.box(sx * 2.05, 0.0, 2.55, 0.12, 2.6, 0.12, 't_red')
    for yy in (-1.2, 1.2):
        M.box(0, yy, 2.55, 4.3, 0.12, 0.12, 't_red')
    M.box(0, -0.55, 2.55, 4.2, 0.08, 0.1, 't_timber_dark')
    M.box(0, 0.0, 2.66, 4.4, 2.75, 0.05, 't_cloth_green')
    valance(M, -2.2, 2.2, -1.38, 2.68, 0.25, ('t_cloth_green', 't_cloth_ochre'))
    lm = ['t_lantern_red', 't_paper_lit', 't_lantern_red', 't_fire', 't_lantern_red', 't_paper_lit']
    for i, x in enumerate((-1.75, -1.05, -0.35, 0.35, 1.05, 1.75)):
        T.lantern(M, x, -1.2, 2.57, r=0.18 + 0.05 * (i % 2), m=lm[i], light=i in (1, 4), cord=0.1 + 0.12 * (i % 3), n=8)
    for i, x in enumerate((-1.4, -0.7, 0.7, 1.4)):
        T.lantern(M, x, -0.55, 2.57, r=0.15, m=lm[(i + 2) % 6], light=False, cord=0.15 + 0.1 * (i % 2), n=6)
    for i, x in enumerate((-1.3, -0.65, 0.65)):                 # lanterns on the counter (unlit)
        M.lathe(x, y - 0.1, [(0.08, 0), (0.17, 0.12), (0.17, 0.28), (0.08, 0.4)], ('t_lantern_red', 't_paper', 't_cloth_ochre')[i],
                n=8, z=h - 0.01)
        M.box(x, y - 0.1, h + 0.38, 0.03, 0.03, 0.12, 't_timber_dark')
    S.stack(M, 0.15, y + 0.15, h, 0.5, 0.35, 5, ['t_paper', 't_cloth_white', 't_paper'], h=0.04)
    S.stack(M, 1.35, y + 0.1, h, 0.4, 0.3, 3, ['t_cloth_red', 't_paper'], h=0.05)


def stall_5(M):
    """Felt and carpets: a felt lean-to rising to the front on two tall poles
    with guy ropes, rugs draped over a rail, rolled carpets, stacked felt
    and felt hats on the counter."""
    h = trestle(M, w=3.3, top='t_timber', skirt='t_felt')
    y = -0.1
    rugs = ['t_cloth_red', 't_cloth_indigo', 't_felt', 't_cloth_ochre']
    S.stack(M, -0.9, y, h, 0.8, 0.6, 6, ['t_felt', 't_cloth_white', 't_felt', 't_cloth_red'], h=0.06)
    for i, x in enumerate((0.15, 0.6)):                                     # felt hats
        M.lathe(x, y - 0.1, [(0.2, 0), (0.2, 0.03), (0.12, 0.05), (0.1, 0.2), (0.0, 0.24)], ('t_felt', 't_cloth_white')[i],
                n=8, z=h - 0.01)
    M.prism(S.octagon(1.25, h + 0.1, 0.11, 8), y - 0.45, y + 0.4, 't_cloth_red', axis='y')    # a rolled carpet
    for k in range(3):                                                      # rolled carpets on the ground
        M.prism(S.octagon(-1.95 + k * 0.0, 0.12 + k * 0.2, 0.12, 8), -1.3 + k * 0.05, 0.4, rugs[k + 1], axis='y')
    # rail with draped rugs at the right side
    for yy in (-1.2, 0.7):
        post(M, 2.05, yy, 1.45)
    M.box(2.05, -0.25, 1.38, 0.1, 2.1, 0.08, 't_timber_dark')
    for j, (y0, y1, m) in enumerate(((-1.15, -0.55, 't_cloth_red'), (-0.5, 0.1, 't_cloth_indigo'), (0.15, 0.65, 't_felt'))):
        M.prism([(2.05 - 0.45, 0.25), (2.05, 1.47), (2.05 + 0.45, 0.25), (2.05 + 0.41, 0.25), (2.05, 1.42),
                 (2.05 - 0.41, 0.25)], y0, y1, m, axis='y')
    # lean-to: low at the back, high at the front on two tall poles
    for sx in (-1, 1):
        post(M, sx * 1.75, -1.4, 2.75, s=0.1)
        post(M, sx * 1.75, 1.3, 2.05, s=0.1)
        T.sweep(M, [(sx * 1.75, -1.4, 2.7), (sx * 2.25, -1.75, 0.0)], 0.025, 0.025, 't_straw', sink=0.05)   # guy rope
        M.box(sx * 2.25, -1.75, -0.1, 0.12, 0.12, 0.25, 't_timber_dark')                          # peg
    M.box(0, -1.4, 2.62, 3.7, 0.1, 0.1, 't_timber_dark')
    M.box(0, 1.3, 1.92, 3.7, 0.1, 0.1, 't_timber_dark')
    M.prism([(-1.55, 2.7), (1.45, 1.98), (1.45, 2.04), (-1.55, 2.76)], -2.05, 2.05, 't_felt', axis='x')
    M.box(0, -1.52, 2.25, 4.0, 0.04, 0.5, 't_cloth_red')                    # front flap with a band
    M.box(0, -1.55, 2.38, 4.0, 0.04, 0.08, 't_cloth_white')
    with M.at(0, -1.57, 0):
        S.emblem(M, 'lozenge', 0, 2.5, s=0.45, m='t_cloth_ochre', y0=-0.05, y1=0.01)


# ================================================================== inn parts
def wall_run(M, x0, y0, x1, y1, h, t=0.5, m='t_earth', cap='t_tile_grey', coll=True):
    """A compound wall with a small tiled coping (a ridge of tiles on a slab)."""
    L = math.hypot(x1 - x0, y1 - y0)
    with M.at((x0 + x1) / 2, (y0 + y1) / 2, 0, math.atan2(y1 - y0, x1 - x0)):
        M.box(0, 0, -0.5, L, t, h + 0.5, m)
        M.box(0, 0, h - 0.4, L + 0.02, t + 0.04, 0.12, 't_plaster_white')
        M.box(0, 0, h - 0.05, L + 0.3, t + 0.5, 0.1, 't_timber_dark')
        M.frustum(0, 0, h + 0.03, L + 0.3, t + 0.5, L + 0.1, 0.12, 0.38, cap)
        M.box(0, 0, h + 0.35, L + 0.16, 0.16, 0.14, 't_ridge')
        if coll:
            M.collide(0, 0, -0.5, L, t + 0.1, h + 1.0)


def wine_flag(M, x, y, H=7.6, cloth='t_cloth_white', band='t_cloth_indigo', arm_dir=1, glyph='t_cloth_red'):
    """A wine flag: a tall pole in a stone foot, a cross arm and a long
    banner with a coloured border and a red character hanging from it."""
    M.frustum(x, y, -0.3, 0.6, 0.6, 0.45, 0.45, 0.65, 't_stone')
    M.cyl(x, y, 0.0, 0.09, H, 't_timber_dark', n=8, r1=0.06)
    M.lathe(x, y, [(0.1, 0), (0.12, 0.12), (0.0, 0.3)], 't_gild', n=6, z=H - 0.05)
    ax = x + arm_dir * 0.75
    M.box(ax, y, H - 0.55, 1.6, 0.1, 0.1, 't_timber_dark')
    T.sweep(M, [(x, y, H - 1.4), (x + arm_dir * 1.4, y, H - 0.5)], 0.06, 0.06, 't_timber_dark', sink=0.05)
    bx, bw, bh = x + arm_dir * 0.85, 1.0, 3.3
    zt = H - 0.5
    M.box(bx, y, zt - bh, bw, 0.04, bh, cloth)
    for s in (-1, 1):
        M.box(bx + s * (bw / 2 - 0.06), y, zt - bh, 0.12, 0.06, bh - 0.02, band)
    M.box(bx, y, zt - 0.22, bw + 0.02, 0.06, 0.2, band)
    for i in range(3):                                            # swallow-tail ends
        a = bx - bw / 2 + i * bw / 3
        M.prism([(a, zt - bh + 0.02), (a + bw / 3, zt - bh + 0.02), (a + bw / 6, zt - bh - 0.35)], y - 0.015, y + 0.015,
                band if i % 2 else cloth)
    for sy in (-1, 1):                                            # the character "jiu", abstracted
        with M.at(bx, y + sy * 0.03, 0, 0.0 if sy < 0 else math.pi):
            M.box(0, 0, zt - 1.5, 0.12, 0.03, 0.9, glyph)
            M.box(0, 0, zt - 1.05, 0.6, 0.03, 0.1, glyph)
            M.box(0, 0, zt - 1.55, 0.5, 0.03, 0.1, glyph)
            M.box(-0.32, 0, zt - 1.45, 0.08, 0.03, 0.55, glyph)


def wine_jar(M, x, y, z=0.0, s=1.0):
    S.jar(M, x, y, z, s=s, m='t_pottery', lid='t_cloth_red', n=8)


def balcony_rail(M, w, d, z, front_y, sides=True, m='t_red'):
    """A railing round the front and sides of a balcony floor at z: along
    y = front_y from x -w/2..w/2, then back along both sides by d."""
    T.railing(M, -w / 2, w / 2, front_y, z, h=0.85, m=m, step=1.3)
    if sides:
        for sx in (-1, 1):
            with M.at(sx * w / 2, front_y, 0, math.pi / 2):
                T.railing(M, 0.0, d, 0.0, z, h=0.85, m=m, step=1.3)


# ================================================================== inn_0
def inn_0(M):
    """Front courtyard behind a gate house; a two-storey hall at the back
    with a pent roof whose top is a railed balcony, an upper storey under a
    hip-and-gable roof; a wine flag at the front right corner."""
    r = random.Random(5)
    T.platform(M, 0, 0, 16.8, 12.8, 0.12, 't_stone', top='t_paving', steps=())
    zy = 0.12
    # --- front wall with the gate house in the middle; side walls
    wall_run(M, -8.15, -5.35, -2.15, -5.35, 2.5)
    wall_run(M, 2.15, -5.35, 8.15, -5.35, 2.5)
    for sx in (-1, 1):
        wall_run(M, sx * 8.15, -5.6, sx * 8.15, -0.4, 2.5)
    # gate house: four red columns, beams, open leaves, a hip-and-gable roof
    for sx in (-1, 1):
        for yy in (-6.0, -4.7):
            T.column(M, sx * 1.75, yy, zy, 3.0, r=0.17, m='t_red', n=8)
        M.box(sx * 1.92, -5.35, -0.1, 0.36, 0.5, 2.62, 't_earth')            # wall ends round the posts
        M.box(sx * 1.25, -4.55, zy, 0.08, 1.1, 2.2, 't_red_dull', yaw=0.0)   # the open leaves
        for k in range(3):
            M.box(sx * 1.25 - sx * 0.05, -4.3 - k * 0.3, zy + 0.6 + k * 0.5, 0.06, 0.08, 0.08, 't_gild')
        M.collide(sx * 1.75, -5.35, 0, 0.45, 1.8, 3.2)
    for yy in (-6.0, -4.7):
        M.box(0, yy, 2.78, 3.9, 0.24, 0.34, 't_red')
    M.box(0, -5.35, 2.42, 3.6, 0.3, 0.22, 't_timber_dark')                   # lintel
    M.box(0, -5.35, zy - 0.05, 3.3, 0.35, 0.16, 't_stone')                    # threshold
    with M.at(0, -6.12, 0):
        T.signboard(M, 0, 2.2, 1.7, 0.5, r=r, m='t_black_lac', frame='t_red', chars=3)
    for sx in (-1, 1):
        T.lantern(M, sx * 1.0, -6.0, 2.8, r=0.24, light=sx > 0)
    T.roof(M, 'xieshan', 0, -5.35, 3.1, 5.3, 3.1, 1.5, tile='t_tile_dark', over=0.8, res=0, ornament='chiwei')
    M.box(0, -6.15, -0.3, 3.0, 0.5, 0.42, 't_stone')
    # --- courtyard furniture
    for i in range(5):
        wine_jar(M, -7.4 + i * 0.75, -4.6, zy, s=1.4 if i % 2 else 1.2)
    M.collide(-5.9, -4.6, 0, 4.0, 0.9, 1.0)
    for x in (5.6, 6.4):
        S.crate(M, x, -4.5, zy, 0.7, yaw=0.3 * (x - 6))
    M.box(6.0, -2.6, zy - 0.02, 1.8, 0.7, 0.55, 't_stone', mt='t_water')       # a horse trough
    M.collide(6.0, -2.6, 0, 1.8, 0.7, 0.7)
    # --- the hall at the back
    PH = 0.6
    hy = 2.95
    T.platform(M, 0, hy - 0.15, 15.8, 6.9, PH, 't_stone', top='t_paving', steps=((0, 0.0, 3.2),))
    W, D, H = 13.6, 5.4, 3.5
    zg = PH + H
    M.box(0, hy, PH - 0.05, W, D, H + 0.1, 't_plaster_white')
    M.box(0, hy, PH - 0.05, W + 0.06, D + 0.06, 0.9, 't_brick_grey')
    T.timber_frame(M, W, D, PH + 0.85, zg, sides=(1, 2, 3))
    with M.at(0, hy, 0):
        with M.side(W, D, 0):
            T.door(M, 0, 1.7, 2.5, z=PH, leaf='t_red_dull', studs=3)
            for x in (-4.8, -2.5, 2.5, 4.8):
                T.lattice_window(M, x, PH + 1.0, 1.5, 1.6, 'bars', gap=0.2, lit=abs(x) < 3)
            for x in (-6.8, -3.6, -1.25, 1.25, 3.6, 6.8):
                M.box(x, -0.05, PH, 0.26, 0.2, H, 't_red')
            S.hanging_sign(M, 1.25, zg - 1.2, 'cup', out=0.95, w=0.55, h=1.0)
        T.bracket_band(M, W, D, zg, step=2.7, out=0.5, hb=0.62, sides=(0,))
        info = T.roof(M, 'skirt', 0, 0, zg, W + 2.4, D + 2.4, 5.0, tile='t_tile_grey', over=1.2, u_top=0.42)
        cw, cd, cz = info['cap']
        # balcony: a deck on the pent roof's cap, railed, the upper storey set back
        M.box(0, 0, cz - 0.12, cw + 0.1, cd + 0.1, 0.16, 't_timber')
        uw, ud = cw - 1.2, cd - 1.7
        uy = 0.55
        balcony_rail(M, cw - 0.1, cd - 0.3, cz + 0.02, -cd / 2 + 0.1)
        H2 = 2.7
        z2 = cz + H2
        with M.at(0, uy, 0):
            M.box(0, 0, cz - 0.1, uw, ud, H2 + 0.15, 't_plaster_white')
            T.timber_frame(M, uw, ud, cz, z2, bays=None)
            with M.side(uw, ud, 0):
                for x in (-3.3, -1.1, 1.1, 3.3):
                    T.lattice_window(M, x, cz + 0.55, 1.5, 1.5, 'bars', gap=0.2, lit=x in (-1.1, 3.3))
                for x in (-4.3, 4.3):
                    T.wall_lantern(M, x, z2 - 0.75, r=0.22, light=x > 0)
            with M.side(uw, ud, 2):
                for x in (-2.5, 2.5):
                    T.lattice_window(M, x, cz + 0.8, 1.2, 1.0, 'bars', gap=0.2)
            T.bracket_band(M, uw, ud, z2, step=2.6, out=0.45, hb=0.55, sides=(0,))
            T.roof(M, 'xieshan', 0, 0, z2, uw + 2.4, ud + 2.4, 2.6, tile='t_tile_grey', over=1.2, ornament='chiwei')
    M.collide(0, hy - 0.15, 0, 15.8, 6.9, PH)
    M.collide(0, hy, PH, W, D, z2 + 2.0)
    wine_flag(M, 7.6, -6.05, H=7.8, arm_dir=-1)


# ================================================================== inn_1
def inn_1(M):
    """A street-front tavern: ochre walls and green beams, a balcony that
    juts over the street on struts under a big gabled roof, lit lattice
    fronts, a lantern row; behind it a walled yard with a stable shed, a
    well and a roofed courtyard gate in the right side wall; a wine flag at
    the front left."""
    r = random.Random(9)
    PH = 0.3
    T.platform(M, 0, 0, 16.8, 12.8, PH, 't_stone', top='t_paving', steps=((0, 0.0, 3.4),))
    # --- the tavern block at the front
    W, D, H = 15.4, 5.6, 3.4
    by = -2.6                                       # front face at y = -5.4
    zg = PH + H
    M.box(0, by, PH - 0.05, W, D, H + 0.1, 't_plaster_ochre')
    M.box(0, by, PH - 0.05, W + 0.06, D + 0.06, 0.8, 't_mudbrick')
    with M.at(0, by, 0):
        T.timber_frame(M, W, D, PH + 0.75, zg, sides=(1, 3), m='t_timber_dark')
        with M.side(W, D, 0):
            T.door(M, 0, 2.0, 2.6, z=PH, leaf='t_red_dull', open=True)
            for x in (-5.2, -2.7, 2.7, 5.2):
                T.lattice_window(M, x, PH + 0.75, 1.8, 1.7, 'grid', frame='t_green_lac', lit=True)
            for x in (-7.55, -3.95, -1.4, 1.4, 3.95, 7.55):
                M.box(x, -0.06, PH, 0.28, 0.22, H, 't_timber_dark')
            M.box(0, -0.08, zg - 0.45, W + 0.1, 0.24, 0.4, 't_green_lac')                  # green beam
            with M.at(-1.75, 0, 0):
                T.signboard(M, 0, PH + 0.6, 0.42, 1.9, r=r, vertical=True, chars=3)
            # balcony on struts
            zb = zg + 0.05
            M.box(0, -0.65, zb - 0.05, W + 0.2, 1.4, 0.2, 't_timber')
            for x in (-7.55, -3.95, -1.4, 1.4, 3.95, 7.55):
                M.box(x, -0.7, zb - 0.32, 0.18, 1.5, 0.3, 't_timber_dark')                       # joists
                T.sweep(M, [(x, 0.05, zg - 1.4), (x, -1.15, zb - 0.2)], 0.12, 0.12, 't_timber_dark', sink=0.06)
            T.railing(M, -W / 2 - 0.05, W / 2 + 0.05, -1.28, zb + 0.15, h=0.9, m='t_red', step=1.25)
            for sx in (-1, 1):
                with M.at(sx * (W / 2 + 0.05), -1.28, 0, -math.pi / 2 * sx):
                    T.railing(M, 0.0, 1.25, 0.0, zb + 0.15, h=0.9, m='t_red', step=1.25)
            for i, x in enumerate((-6.4, -3.2, 0.0, 3.2, 6.4)):                               # lanterns under it
                T.lantern(M, x, -1.0, zb - 0.02, r=0.24, light=i in (1, 3))
        # upper storey
        H2 = 2.8
        z2 = zb + 0.15 + H2
        M.box(0, 0.0, zb - 0.1, W, D, H2 + 0.35, 't_plaster_white')
        T.timber_frame(M, W, D, zb + 0.1, z2, bays=None)
        with M.side(W, D, 0):
            for x in (-5.2, -2.6, 2.6, 5.2):
                T.lattice_window(M, x, zb + 0.75, 1.6, 1.4, 'bars', gap=0.2, lit=x in (-2.6, 5.2))
            T.signboard(M, 0, zb + 1.0, 2.6, 0.7, r=r, frame='t_green_lac', chars=4)
        with M.side(W, D, 2):
            for x in (-4.5, 0.0, 4.5):
                T.lattice_window(M, x, zb + 0.9, 1.2, 1.0, 'bars', gap=0.2)
        T.bracket_band(M, W, D, z2, step=2.2, out=0.45, hb=0.55, sides=(0, 2), paint='t_green_lac', beam='t_green_lac')
        T.roof(M, 'gable', 0, 0, z2, W + 2.0, D + 3.0, 2.9, tile='t_tile_dark', over=1.0, ornament='chiwei',
               body=(W, D, 't_plaster_white'))
    M.collide(0, by, PH, W, D, z2 + 2.5)
    wine_flag(M, -8.1, -6.1, H=5.8, arm_dir=-1, cloth='t_cloth_white', band='t_cloth_red', glyph='t_black_lac')
    # --- rear yard: walls, the courtyard gate on the right side
    wall_run(M, -8.15, 0.3, -8.15, 6.2, 2.6)
    wall_run(M, -8.4, 6.15, 8.4, 6.15, 2.6)
    wall_run(M, 8.15, 0.3, 8.15, 2.0, 2.6)
    wall_run(M, 8.15, 4.4, 8.15, 6.2, 2.6)
    with M.at(8.15, 3.2, 0, math.pi / 2):           # gate frame: x along the wall, -y out (to +x)
        for sx in (-1, 1):
            T.column(M, sx * 1.35, 0.0, PH, 3.0, r=0.16, m='t_red', n=8)
            M.box(sx * 1.0, 0.95, PH, 0.08, 1.2, 2.3, 't_red_dull')
            M.collide(sx * 1.35, 0.0, 0, 0.4, 0.6, 3.2)
        M.box(0, 0, PH + 2.45, 3.1, 0.3, 0.35, 't_red')
        M.box(0, -0.18, PH + 2.1, 1.4, 0.1, 0.42, 't_black_lac')
        T.roof(M, 'gable', 0, 0, PH + 3.0, 3.9, 1.9, 0.9, tile='t_tile_dark', over=0.3, res=0, ornament='simple',
               body=(3.0, 0.5, 't_earth'))
        T.lantern(M, -0.9, -0.05, PH + 2.5, r=0.2, light=True)
    # stable shed along the back wall
    for x in (-7.5, -4.5, -1.5):
        post(M, x, 4.6, PH + 2.45, s=0.16)
    M.box(-4.5, 4.6, PH + 2.3, 6.2, 0.16, 0.18, 't_timber_dark')
    T.roof(M, 'shed', -4.5, 5.15, PH + 2.35, 7.0, 2.0, 0.7, tile='t_tile_grey')
    M.box(-6.0, 5.3, PH - 0.02, 2.2, 0.7, 0.55, 't_timber', mt='t_straw')       # manger with hay
    M.frustum(-3.2, 5.2, PH - 0.02, 1.8, 1.3, 0.9, 0.5, 0.9, 't_straw')       # hay heap
    M.collide(-4.5, 5.3, 0, 7.0, 1.6, 3.0)
    # well and jars
    M.cyl(3.0, 3.4, PH - 0.05, 0.65, 0.75, 't_stone', n=10, mt='t_water')
    for sx in (-1, 1):
        M.box(3.0 + sx * 0.6, 3.4, PH + 0.6, 0.12, 0.12, 1.5, 't_timber_dark')
    M.box(3.0, 3.4, PH + 1.95, 1.5, 0.14, 0.14, 't_timber_dark')
    M.collide(3.0, 3.4, 0, 1.4, 1.4, 1.0)
    for i in range(4):
        wine_jar(M, 5.6 + (i % 2) * 0.75, 0.9 + (i // 2) * 0.8, PH, s=1.3)
    M.collide(6.0, 1.3, 0, 1.6, 1.6, 1.0)
    M.collide(0, 0, -0.6, 16.8, 12.8, 0.6 + PH)


BUILDERS = {'stall_%d' % i: f for i, f in enumerate((stall_0, stall_1, stall_2, stall_3, stall_4, stall_5))}
BUILDERS.update({'inn_0': inn_0, 'inn_1': inn_1})
for _f in (stall_0, stall_1, stall_2, stall_3, stall_4, stall_5):
    _f.ao = 256
