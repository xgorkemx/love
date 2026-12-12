"""Test models for tang.py (built only when named: kit.py -- demo_*)."""
import tang as T


def demo_hall(M, kind='xieshan'):
    """A five-bay hall on a platform: columns, plaster walls, lattice windows,
    a door, a bracket band and a roof of the given kind."""
    W, D = 14.0, 9.0
    ph = T.platform(M, 0, 0, W + 1.6, D + 1.6, 0.75, 't_stone', top='t_paving', steps=((0, 0.0, 3.0),))
    H = 4.2
    zp = ph + H
    M.box(0, 0, ph - 0.05, W, D, H + 0.1, 't_plaster_white')
    for s in range(4):
        ln = M.side_len(W, D, s)
        with M.side(W, D, s):
            xs = [-ln / 2 + ln * i / 5 for i in range(6)] if s % 2 == 0 else [-ln / 2 + ln * i / 3 for i in range(4)]
            for c in xs:
                T.column(M, c, -0.08, ph, H - 0.55, r=0.2)
            M.box(0, -0.04, ph, ln + 0.2, 0.14, 0.5, 't_red')
            if s == 0:
                T.door(M, 0, 1.8, 2.7, z=ph, studs=3)
                for c in (-4.2, -1.4 * 0 - 2.6 + 0.0, 2.6, 4.2):
                    if abs(c) > 2:
                        T.lattice_window(M, c, ph + 1.0, 1.3, 1.5, 'bars')
                T.signboard(M, 0, ph + 3.0, 1.6, 0.6)
                for c in (-1.6, 1.6):
                    T.wall_lantern(M, c, ph + 2.9)
            elif s == 2:
                for c in (-3, 3):
                    T.lattice_window(M, c, ph + 1.0, 1.4, 1.4, 'grid')
    T.bracket_band(M, W, D, zp, step=2.8, out=0.55, slope=0.5)
    T.roof(M, kind, 0, 0, zp, W + 3.0, D + 3.0, 3.4, tile='t_tile_green' if kind == 'xieshan' else 't_tile_grey',
           over=1.5, orn_m='t_gild' if kind == 'pyramid' else None)
    M.collide(0, 0, 0, W, D, zp)


def demo_gable(M):
    W, D = 10.0, 7.0
    M.box(0, 0, -0.5, W, D, 4.0, 't_earth')
    with M.side(W, D, 0):
        T.door(M, 0, 1.4, 2.2)
        T.lattice_window(M, -3, 1.2, 1.0, 1.0, 'bars')
        T.awning(M, 3, 2.9, 2.2)
    T.roof(M, 'gable', 0, 0, 3.5, W + 1.2, D + 1.8, 2.2, over=0.9, body=(W, D, 't_earth'))
    M.collide(0, 0, 0, W, D, 4)


def demo_tower(M):
    w = 7.0
    M.box(0, 0, -0.5, w, w, 4.0, 't_plaster_ochre')
    info = T.roof(M, 'skirt', 0, 0, 3.5, w + 2.4, w + 2.4, 2.0, over=1.2)
    cw, cd, cz = info['cap']
    M.box(0, 0, cz - 0.1, cw - 0.6, cd - 0.6, 3.0, 't_plaster_white')
    T.roof(M, 'pyramid', 0, 0, cz + 2.9, cw + 1.4, cd + 1.4, 2.4, over=1.0, tile='t_tile_blue')
    M.collide(0, 0, 0, w, w, 7)


def demo_flat(M):
    w, d = 9.0, 7.0
    M.box(0, 0, -0.5, w, d, 3.6, 't_earth_light')
    T.flat_roof(M, w, d, 3.1)
    with M.side(w, d, 0):
        T.door(M, -1.5, 1.2, 2.0, leaf='t_timber')
        T.lattice_window(M, 2, 1.2, 0.9, 0.9, 'grid')
    T.roof(M, 'shed', 2.0, 0, 3.0 + 0.3, 3.0, 2.0, 0.6) if False else None
    M.collide(0, 0, 0, w, d, 4)


def plan():
    return {'demo_hall': (demo_hall, ('xieshan',)), 'demo_hip': (demo_hall, ('hip',)), 'demo_pyr': (demo_hall, ('pyramid',)),
            'demo_gable': (demo_gable, ()), 'demo_tower': (demo_tower, ()), 'demo_flat': (demo_flat, ())}
