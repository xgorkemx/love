"""Shared parts for Dunhuang (Jade Caravan's Silk-Road frontier town), in an
original Tang-dynasty / Hexi-corridor manner.

Style guide (both Dunhuang agents build from this file):
  * Timber-frame buildings stand on low stone or rammed-earth platforms
    (`platform`), on round red-lacquered columns (`column`); white or ochre
    plaster fills the bays between dark timber frames.
  * Lattice windows with vertical bars or a grid (`lattice_window`), plank
    doors with door pins and knockers (`door`).
  * A simplified bracket band (dougong) carries the eaves (`bracket_band`).
  * Roofs (`roof`): grey tiles, sweeping eaves whose corners turn up and out,
    a ridge with owl-tail ends, hip ridges; kinds hip, xieshan (hip-and-gable),
    gable, pyramid, skirt (a pent roof round a storey) and shed.  Important
    buildings take glazed green or blue tiles and gilded finials.
  * Common houses of the frontier are rammed earth and mud brick in warm
    tones, with flat parapet roofs (`flat_roof`) or simple gables.
  * Paper lanterns (emissive + M.light), cloth awnings and banners, painted
    shop signboards.  Warm, sun-bleached palette; accents in red lacquer,
    green and blue.

Conventions are citylib's: 1 unit = 1 m, z up, front of a model is -y; a
"wall frame" (Model.side / Model.at) has x along the wall, the wall face at
y = 0 and -y pointing out of it.  Everything made here is a closed solid that
the exact boolean unions with the rest, so parts must overlap what carries
them (QA rejects floating pieces).

API (stable; keyword arguments may be added, none removed):
  roof(M, kind, x, y, z, W, D, h, tile='t_tile_grey', over=1.1, t=0.3, lift=None, flare=None, sweep_len=None,
       under='t_timber_dark', ridge='t_ridge', ornament='chiwei', orn_m=None, gablem='t_red_dull', yaw=0.0,
       u_gable=0.5, u_top=0.55, body=None, res=1, hips=True, ridge_h=None) -> dict(top, eave, inner, slope, cap)
       kinds 'hip' 'xieshan' 'gable' 'pyramid' 'skirt' 'shed'; z = wall plate, W x D incl. eaves, walls are
       info['inner'] = (W - 2 over, D - 2 over); upturned, out-flared corners; ridge, hip ridges, chiwei/finial.
  ridge_end(M, x, y, z, s=1.0, kind='chiwei'|'simple', m='t_chiwei', side=1)
  ridge_cap(M, ln, z, w, h, m='t_ridge', x=0, y=0)   round capping roll along x    finial(M, x, y, z, s=1.0, m='t_gild')
  platform(M, x, y, W, D, h, m='t_stone', top=None, steps=((side, pos, width),), step_m=None, coping='t_stone', yaw=0) -> h
  column(M, x, y, z, h, r=0.17, m='t_red', base='t_stone', cap='t_timber_dark') -> top z
  bracket_band(M, w, d, z, step=1.8, out=0.5, slope=0.5, hb=0.6, m=, paint='t_green_lac', beam='t_red', sides=(0,1,2,3))
  timber_frame(M, w, d, z0, z1, m='t_timber_dark', bays=None, post=0.22, sides=(0,1,2,3), rail=None)
  flat_roof(M, w, d, z, m='t_earth', parapet=0.6, t=0.3, top='t_earth_light', spouts=True) -> roof floor z
  -- in a wall frame (M.side / M.at; x along the wall, face at y=0, -y out):
  lattice_window(M, x, z, w, h, kind='bars'|'grid'|'cross', frame='t_timber_dark', paper='t_paper', depth=0.2, lit=False)
  door(M, x, w, h, leaf='t_red_dull', frame='t_timber_dark', z=0, depth=0.25, studs=0, pins=True, knockers=True,
       step=None, open=False)
  signboard(M, x, z, w, h, r=None, m='t_black_lac', glyph='t_gild', frame='t_red', vertical=False, chars=None)
  awning(M, x, z, w, d=1.4, cloth='t_cloth_indigo', poles=True, drop=0.5)
  wall_lantern(M, x, z, r=0.2, m='t_lantern_red', out=0.55, light=True)
  railing(M, x0, x1, y, z, h=0.85, m='t_red', post=0.11, step=1.2, rails=2)
  -- free standing:
  lantern(M, x, y, z, r=0.22, m='t_lantern_red', light=True, ...)  hangs from (x, y, z); emissive + M.light
  stair(M, x, y, z0, z1, w, m='t_stone', run=0.3, yaw=0.0)
  sweep(M, pts, w, h, m, sink=0.1)   a bar along a 3D polyline
  spread(length, n, margin)
  Lists: ROOF_TILES GLAZED EARTH PLASTER CLOTH PAINT.  Materials: TMATS (all prefixed t_), registered in citylib.MATS.
"""
import math, os, sys, random
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
CITY = os.path.abspath(os.path.join(HERE, '..', 'city'))
if CITY not in sys.path:
    sys.path.append(CITY)           # after this directory: the city has its own houses.py, walls.py ...
import citylib as L

TAU = 2 * math.pi

# ------------------------------------------------------------------ materials
# name: (texture set, tint, metres per repeat, roughness, metallic, emission)
TMATS = {
    # roofs: grey tiles, glazed tiles (low roughness: Unity's probes reflect them)
    't_tile_grey':   ('roofgrey', (0.92, 0.95, 1.06), 0.9, 0.72, 0, 0),
    't_tile_dark':   ('roofgrey', (0.62, 0.64, 0.72), 0.9, 0.72, 0, 0),
    't_tile_ash':    ('roofgrey', (1.18, 1.14, 1.08), 0.9, 0.75, 0, 0),
    't_tile_char':   ('roofgrey', (0.44, 0.45, 0.50), 0.9, 0.68, 0, 0),
    't_tile_green':  ('roofgrey', (0.48, 1.22, 0.92), 0.9, 0.32, 0, 0),
    't_tile_blue':   ('roofgrey', (0.40, 0.80, 1.75), 0.9, 0.32, 0, 0),
    't_tile_amber':  ('roofgrey', (1.55, 1.08, 0.48), 0.9, 0.35, 0, 0),
    't_ridge':       ('roofgrey', (0.50, 0.51, 0.57), 0.9, 0.62, 0, 0),
    't_chiwei':      ('roofgrey', (0.30, 0.32, 0.38), 0.6, 0.3, 0, 0),     # dark glazed ridge-end fins
    # lacquer and paint
    't_red':         ('lacquer', (3.1, 1.0, 1.1), 1.5, 0.3, 0, 0),
    't_red_dull':    ('planks', (1.6, 0.56, 0.42), 2.0, 0.65, 0, 0),
    't_green_lac':   ('lacquer', (0.9, 3.4, 3.3), 1.5, 0.32, 0, 0),
    't_blue_lac':    ('lacquer', (0.9, 1.8, 6.0), 1.5, 0.32, 0, 0),
    't_black_lac':   ('lacquer', (0.55, 0.55, 0.65), 1.5, 0.28, 0, 0),
    # timber
    't_timber_dark': ('darkwood', (0.80, 0.85, 0.95), 2.0, 0.78, 0, 0),
    't_timber':      ('planks', (1.25, 1.10, 0.95), 2.0, 0.8, 0, 0),
    't_timber_pale': ('planks', (1.60, 1.45, 1.20), 2.0, 0.85, 0, 0),
    # walls
    't_plaster_white': ('plaster', (1.15, 1.12, 1.05), 3.0, 0.9, 0, 0),
    't_plaster_ochre': ('plaster', (1.15, 0.95, 0.68), 3.0, 0.9, 0, 0),
    't_plaster_rose':  ('plaster', (1.12, 0.88, 0.76), 3.0, 0.9, 0, 0),
    't_earth':       ('rammed', (1.15, 1.00, 0.80), 2.5, 0.95, 0, 0),
    't_earth_light': ('rammed', (1.30, 1.18, 0.98), 2.5, 0.95, 0, 0),
    't_earth_red':   ('rammed', (1.15, 0.86, 0.66), 2.5, 0.95, 0, 0),
    't_mudbrick':    ('brick', (1.35, 1.25, 1.10), 2.0, 0.92, 0, 0),
    't_brick_grey':  ('brick', (0.95, 1.20, 1.40), 2.0, 0.85, 0, 0),
    # stone
    't_stone':       ('sandstone', (1.05, 1.00, 0.92), 3.0, 0.85, 0, 0),
    't_stone_grey':  ('wallstone', (1.0, 1.0, 1.0), 3.0, 0.85, 0, 0),
    't_marble':      ('marble', (0.88, 0.89, 0.94), 2.5, 0.6, 0, 0),      # honed, not a mirror: wide floors of it burnt white in the sun
    't_paving':      ('paving', (1.15, 1.10, 1.00), 3.0, 0.8, 0, 0),
    't_jade':        ('marble', (0.45, 0.95, 0.70), 2.0, 0.25, 0, 0),
    # metal
    't_gild':        ('', (1.0, 0.76, 0.33), 1, 0.25, 1, 0),
    't_bronze':      ('', (0.55, 0.38, 0.20), 1, 0.5, 1, 0),
    't_iron':        ('', (0.09, 0.09, 0.10), 1, 0.55, 0.8, 0),
    't_steel':       ('', (0.55, 0.56, 0.58), 1, 0.3, 1, 0),
    # paper, light, openings
    't_paper':       ('', (0.86, 0.80, 0.66), 1, 0.85, 0, 0),
    't_paper_lit':   ('', (1.0, 0.78, 0.45), 1, 0.6, 0, 1.6),
    't_lantern_red': ('', (0.85, 0.16, 0.08), 1, 0.6, 0, 1.3),
    't_fire':        ('', (1.0, 0.45, 0.12), 1, 0.6, 0, 2.0),
    't_dark':        ('', (0.06, 0.05, 0.04), 1, 0.92, 0, 0),
    't_water':       ('', (0.05, 0.15, 0.16), 1, 0.05, 0, 0),
    # cloth and goods
    't_cloth_indigo': ('', (0.12, 0.18, 0.36), 1, 0.9, 0, 0),
    't_cloth_red':   ('', (0.60, 0.10, 0.07), 1, 0.9, 0, 0),
    't_cloth_ochre': ('', (0.72, 0.52, 0.22), 1, 0.9, 0, 0),
    't_cloth_white': ('', (0.82, 0.78, 0.68), 1, 0.9, 0, 0),
    't_cloth_green': ('', (0.22, 0.38, 0.24), 1, 0.9, 0, 0),
    't_felt':        ('', (0.55, 0.45, 0.32), 1, 0.95, 0, 0),
    't_leather':     ('', (0.36, 0.20, 0.10), 1, 0.7, 0, 0),
    't_pottery':     ('rammed', (1.30, 0.80, 0.55), 1.2, 0.85, 0, 0),
    't_glaze_green': ('', (0.18, 0.40, 0.25), 1, 0.25, 0, 0),
    't_glaze_amber': ('', (0.65, 0.42, 0.12), 1, 0.25, 0, 0),
    't_straw':       ('', (0.72, 0.62, 0.38), 1, 0.95, 0, 0),
    't_herb':        ('', (0.35, 0.42, 0.20), 1, 0.95, 0, 0),
}


def register():
    """Add the t_ materials to citylib's table (in place: NAMES and IDX are
    the lists Model and finish() read)."""
    for n, v in TMATS.items():
        if n not in L.MATS:
            L.MATS[n] = v
            L.IDX[n] = len(L.NAMES)
            L.NAMES.append(n)
    L.SET_COL.setdefault('lacquer', (0.18, 0.11, 0.06))
    L.SET_COL['roofgrey'] = (0.38, 0.36, 0.29)
    L.SET_COL['rammed'] = (0.57, 0.50, 0.44)
    L.SET_COL['plaster'] = (0.73, 0.69, 0.64)


register()


def roof_tile(r, glazed=0.12):
    """A house's tiles: mostly greys, now and then glazed green or blue."""
    return r.choice(GLAZED) if r.random() < glazed else r.choice(ROOF_TILES)


ROOF_TILES = ['t_tile_grey', 't_tile_grey', 't_tile_dark', 't_tile_dark', 't_tile_ash', 't_tile_char']
GLAZED = ['t_tile_green', 't_tile_blue']
EARTH = ['t_earth', 't_earth_light', 't_earth_red', 't_mudbrick']
PLASTER = ['t_plaster_white', 't_plaster_ochre', 't_plaster_rose']
CLOTH = ['t_cloth_indigo', 't_cloth_red', 't_cloth_ochre', 't_cloth_white', 't_cloth_green']
AWNING = ['t_cloth_indigo', 't_cloth_red', 't_cloth_ochre', 't_cloth_green']   # no white: it glares
PAINT = ['t_red', 't_red_dull', 't_green_lac', 't_blue_lac']


def spread(length, n, margin):
    """n positions spread evenly along a wall of that length."""
    return [(-length / 2 + margin + (length - 2 * margin) * (i + 0.5) / n) for i in range(n)]


# ------------------------------------------------------------------ helpers
class _Mesh:
    """A bmesh with vertices shared by position."""
    def __init__(self):
        self.bm = bmesh.new()
        self.v = {}

    def vert(self, p):
        k = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
        v = self.v.get(k)
        if v is None:
            v = self.v[k] = self.bm.verts.new(p)
        return v

    def face(self, ps, m):
        vs = []
        for p in ps:
            v = self.vert(p)
            if v not in vs:
                vs.append(v)
        if len(vs) < 3:
            return None
        try:
            f = self.bm.faces.new(vs)
        except ValueError:          # already there
            return None
        f.material_index = L.IDX[m]
        return f


def emit(M, mesh, k='add'):
    """Hand a closed bmesh to the model (in the current frame)."""
    return M._emit(mesh.bm, k)


def sweep(M, pts, w, h, m, sink=0.1, k='add', cap=True):
    """A rectangular bar w wide, h tall along a 3D polyline, its section kept
    upright (ridges along a roof's hips and verges).  The bar's foot is sunk
    `sink` below the line."""
    me = _Mesh()
    secs = []
    n = len(pts)
    for i, p in enumerate(pts):
        a = Vector(pts[max(0, i - 1)])
        b = Vector(pts[min(n - 1, i + 1)])
        t = b - a
        t.z = 0
        if t.length < 1e-6:
            t = Vector((1, 0, 0))
        t.normalize()
        s = Vector((-t.y, t.x, 0)) * (w / 2)
        P = Vector(p)
        lo, hi = P.z - sink, P.z + h
        secs.append([(P.x - s.x, P.y - s.y, lo), (P.x + s.x, P.y + s.y, lo),
                     (P.x + s.x, P.y + s.y, hi), (P.x - s.x, P.y - s.y, hi)])
    for i in range(n - 1):
        A, B = secs[i], secs[i + 1]
        for j in range(4):
            me.face([A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]], m)
    me.face(secs[0][::-1], m)
    me.face(secs[-1], m)
    return emit(M, me, k)


def _f(u, a=0.42):
    """The roof's section: flatter at the eave, steeper towards the ridge."""
    return a * u + (1 - a) * u * u


def _fracs(kf, mids, coarse=False):
    """Fractions across an edge, dense near both ends (within kf)."""
    kf = min(kf, 0.5)
    ends = [0.0, kf * 0.32, kf * 0.66, kf] if coarse else [0.0, kf * 0.22, kf * 0.48, kf * 0.75, kf]
    fs = ends + [kf + (1 - 2 * kf) * i / mids for i in range(1, mids)] + [1 - e for e in reversed(ends)]
    out = []
    for f in sorted(fs):
        if not out or f - out[-1] > 1e-4:
            out.append(f)
    return out


# ------------------------------------------------------------------ roofs
ROOF_KINDS = ('hip', 'xieshan', 'gable', 'pyramid', 'skirt', 'shed')


def roof(M, kind, x, y, z, W, D, h, tile='t_tile_grey', over=1.1, t=0.3, lift=None, flare=None, sweep_len=None,
         under='t_timber_dark', ridge='t_ridge', ornament='chiwei', orn_m=None, gablem='t_red_dull', yaw=0.0,
         u_gable=0.5, u_top=0.55, body=None, res=1, hips=True, ridge_h=None):
    """A Tang roof over a W x D footprint (eaves included), centred on (x, y).

    z is the wall plate: walls should rise to z (+0.05); the roof's underside
    meets the walls there and the eaves hang `over` metres beyond them, so
    the walls under a hip / xieshan / pyramid / skirt roof are
    (W - 2 over) x (D - 2 over).  h is the rise from the eave to the ridge.
    The ridge runs along the longer side.  Corners turn up by `lift` and out
    by `flare` over a sweep of `sweep_len` metres.

    kind: 'hip' (four slopes), 'xieshan' (hip below, gable above u_gable),
    'gable' (two slopes overhanging the gable walls by `over`; body =
    (w, d, material) fills the gable triangles), 'pyramid' (to an apex),
    'skirt' (a pent roof ring cut flat at u_top, for a storey above), 'shed'
    (one slope rising to the back, body fills the side triangles).
    ornament: 'chiwei' (owl-tail ridge ends), 'simple', None; a pyramid gets
    a finial in orn_m (gilded by default).  res 0 is a coarser mesh for small
    roofs.

    Returns a dict: top (ridge z), eave (lowest eave z), inner (w, d of the
    walls), slope (underside fall per metre at the wall line), cap ((w, d, z)
    of a skirt's flat top).
    """
    if kind not in ROOF_KINDS:
        raise ValueError(kind)
    if kind == 'shed':
        return _shed(M, x, y, z, W, D, h, tile, t, under, yaw, body)
    turn = W < D and kind != 'skirt' or (kind == 'skirt' and W < D)
    if turn:
        W, D = D, W
        yaw += math.pi / 2
        if body:
            body = (body[1], body[0], body[2])
    hD = D / 2
    over = min(over, hD * 0.6)
    u_w = over / hD
    sc = max(0.6, min(1.6, D / 9.0))
    if lift is None:
        lift = 0.22 + 0.04 * D
    if flare is None:
        flare = 0.15 + 0.025 * D
    if sweep_len is None:
        sweep_len = min(0.42 * D, 0.3 * W + 0.5, 4.5)
    S = max(sweep_len, over + 0.3)
    ze = z + t - h * _f(u_w)                  # top of the eave line
    info = {'inner': (W - 2 * over, D - 2 * over) if not turn else (D - 2 * over, W - 2 * over),
            'eave': ze - t - lift * 0.0, 'top': ze + h, 'slope': h * (0.42 + 2 * 0.58 * u_w) / hD}
    if kind == 'pyramid':
        info['inner'] = (W * (1 - u_w), D * (1 - u_w)) if not turn else (D * (1 - u_w), W * (1 - u_w))
    with M.at(x, y, 0, yaw):
        if kind == 'gable':
            _gable(M, W, D, h, ze, z, t, over, u_w, lift, flare, S, tile, under, ridge, ornament, orn_m, body, res, sc,
                   ridge_h, hips)
            return info
        # rings of the top surface, from the eave (u = 0) upwards
        u_g = max(u_gable, u_w + 0.12) if kind == 'xieshan' else 2.0
        u_end = min(u_top, 0.92) if kind == 'skirt' else 1.0
        if kind == 'skirt':
            u_end = max(u_end, u_w + 0.08)

        def X(u):
            if kind == 'pyramid':
                return W / 2 * (1 - u)
            return W / 2 - hD * min(u, u_g)

        def Y(u):
            if kind == 'pyramid':
                return D / 2 * (1 - u)
            return hD * (1 - u)
        nlow = 2 if res == 0 else 3
        us = [u_w * i / nlow for i in range(nlow + 1)]
        nup = 2 if res == 0 else 4
        for i in range(1, nup + 1):
            us.append(u_w + (u_end - u_w) * i / nup)
        if kind == 'xieshan':
            us.append(u_g)
        us = sorted(set(round(u, 6) for u in us if u <= u_end + 1e-9))
        kfx = S / W
        kfy = S / D
        FX = _fracs(kfx, 1 if res == 0 else 2, res == 0)
        FY = _fracs(kfy, 1, res == 0)

        def warp(px, py, u, bottom=False):
            dx = W / 2 - abs(px)
            dy = D / 2 - abs(py)
            gx = max(0.0, 1 - dx / S) ** 2
            gy = max(0.0, 1 - dy / S) ** 2
            q = gx * gy * max(0.0, 1 - u / u_w)
            sx = 1 if px >= 0 else -1
            sy = 1 if py >= 0 else -1
            zz = ze + h * _f(u) + lift * q ** 1.2 - (t if bottom else 0.0)
            return (px + sx * flare * q, py + sy * flare * q, zz)

        def ring(u, bottom=False):
            Xu, Yu = X(u), Y(u)
            pts, sides = [], []
            for f in FX:
                pts.append(warp(-Xu + 2 * Xu * f, -Yu, u, bottom))
            for f in FY[1:-1]:
                pts.append(warp(Xu, -Yu + 2 * Yu * f, u, bottom))
            for f in FX:
                pts.append(warp(Xu - 2 * Xu * f, Yu, u, bottom))
            for f in FY[1:-1]:
                pts.append(warp(-Xu, Yu - 2 * Yu * f, u, bottom))
            a, b = len(FX), len(FY)
            sides = ['F'] * (a - 1) + ['R'] * (b - 1) + ['B'] * (a - 1) + ['L'] * (b - 1)
            return pts, sides
        me = _Mesh()
        rings = [ring(u) for u in us]
        for j in range(len(us) - 1):
            A, sides = rings[j]
            B, _ = rings[j + 1]
            n = len(A)
            for i in range(n):
                m = gablem if (sides[i] in 'RL' and us[j] >= u_g - 1e-6) else tile
                me.face([A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]], m)
        # eave strip, underside, flat cap at the plate
        jw = us.index(round(u_w, 6))
        bots = [ring(u, True)[0] for u in us[:jw + 1]]
        A = rings[0][0]
        n = len(A)
        for i in range(n):
            me.face([A[(i + 1) % n], A[i], bots[0][i], bots[0][(i + 1) % n]], under)
        for j in range(jw):
            P, Q = bots[j], bots[j + 1]
            for i in range(n):
                me.face([P[(i + 1) % n], P[i], Q[i], Q[(i + 1) % n]], under)
        me.face(bots[jw][::-1], under)
        if kind == 'skirt':
            me.face(rings[-1][0], tile)
            Xc, Yc = X(u_end), Y(u_end)
            info['cap'] = (2 * Xc, 2 * Yc, ze + h * _f(u_end)) if not turn else (2 * Yc, 2 * Xc, ze + h * _f(u_end))
            info['top'] = ze + h * _f(u_end)
        emit(M, me)
        # ridges
        rw, rh = 0.22 * sc, (ridge_h or 0.32 * sc)
        ztop = ze + h
        if hips:
            hip_top = u_g if kind == 'xieshan' else u_end
            for sx in (-1, 1):
                for sy in (-1, 1):
                    pts = []
                    for u in [0.0] + [uu for uu in us if 0 < uu <= hip_top + 1e-9]:
                        px, py, pz = warp(sx * X(u), sy * Y(u), u)
                        pts.append((px, py, pz))
                    if kind == 'skirt':
                        pts = pts[:-1] + [(pts[-1][0], pts[-1][1], pts[-1][2])]
                    p0 = pts[0]
                    tip = (p0[0] + sx * 0.32 * sc, p0[1] + sy * 0.32 * sc, p0[2] + 0.3 * sc)
                    sweep(M, [tip] + pts, rw * 0.8, rh * 0.75, ridge, sink=0.12)
                    if kind == 'xieshan':           # the verge ridge down the gable's edge
                        vp = [warp(sx * X(u), sy * Y(u), u) for u in us if u >= u_g - 1e-9]
                        vp = [(px - sx * 0.05, py, pz) for px, py, pz in vp]
                        sweep(M, vp, rw * 0.7, rh * 0.7, ridge, sink=0.12)
        if kind in ('hip', 'xieshan') and X(1.0) > 0.2:
            Xr = X(1.0)
            M.box(0, 0, ztop - 0.18, 2 * Xr + 0.2, rw, rh + 0.18, ridge)
            ridge_cap(M, 2 * Xr + 0.3, ztop + rh - 0.04, rw * 0.75, 0.12 * sc, ridge)
            for s in (-1, 1):
                ridge_end(M, s * (Xr + 0.05), 0, ztop + rh - 0.06, sc, ornament, orn_m or 't_chiwei', s)
        elif kind in ('pyramid',) or (kind in ('hip',) and X(1.0) <= 0.2):
            finial(M, 0, 0, ztop - 0.2, sc, orn_m or 't_gild')
        info['top'] = info['top'] + (rh if kind in ('hip', 'xieshan') else 0)
    return info


def ridge_cap(M, ln, z, w, h, m='t_ridge', x=0.0, y=0.0):
    """A round-backed capping roll along x, its flat foot at z (sunk 0.04)."""
    prof = [(-w / 2, z - 0.04), (w / 2, z - 0.04), (w / 2, z + h * 0.45), (w * 0.3, z + h * 0.9), (0.0, z + h),
            (-w * 0.3, z + h * 0.9), (-w / 2, z + h * 0.45)]
    M.prism([(y + py, pz) for py, pz in prof], x - ln / 2, x + ln / 2, m, axis='x')


def _horn(M, spine, rad, m):
    """A tapering curved horn along spine [(x, z)] in the xz plane with
    section radii rad [(across in xz, across y)], hexagonal section, closed."""
    me = _Mesh()
    rings = []
    n = len(spine)
    for i, (px, pz) in enumerate(spine):
        a = spine[max(0, i - 1)]
        b = spine[min(n - 1, i + 1)]
        tx, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, tz) or 1.0
        nx, nz = -tz / ln, tx / ln                 # normal in the xz plane
        ra, rb = rad[i]
        ring = []
        for k in range(6):
            t = TAU * k / 6
            c, sn = math.cos(t), math.sin(t)
            ring.append((px + nx * ra * c, sn * rb, pz + nz * ra * c))
        rings.append(ring)
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(6):
            me.face([A[k], A[(k + 1) % 6], B[(k + 1) % 6], B[k]], m)
    me.face(rings[0], m)
    me.face(rings[-1][::-1], m)
    _fix_normals(me)
    return emit(M, me)


def _fix_normals(me):
    bmesh.ops.recalc_face_normals(me.bm, faces=me.bm.faces[:])


def ridge_end(M, x, y, z, s=1.0, kind='chiwei', m='t_chiwei', side=1):
    """The ornament at a ridge end, standing on z: 'chiwei' is a tall owl-tail
    horn rising from a broad foot that swallows the ridge, tapering and
    curling back in over it; 'simple' a raised block with an upturned lip.
    side = +1 at the +x end (local +x points away from the ridge)."""
    if not kind:
        return
    with M.at(x, y, z, 0.0 if side > 0 else math.pi):
        if kind == 'chiwei':
            sp = [(-0.18, -0.12), (0.0, 0.12), (0.1, 0.38), (0.12, 0.62), (0.05, 0.84), (-0.08, 0.98), (-0.24, 1.04),
                  (-0.36, 0.98)]
            rd = [(0.36, 0.17), (0.3, 0.15), (0.24, 0.13), (0.19, 0.11), (0.15, 0.09), (0.11, 0.075), (0.07, 0.06),
                  (0.035, 0.04)]
            _horn(M, [(px * s, pz * s) for px, pz in sp], [(a * s, b * s) for a, b in rd], m)
            # the fin of feathers down the horn's outer back
            M.prism([(px * s, pz * s) for px, pz in [(0.1, 0.0), (0.5, 0.18), (0.46, 0.4), (0.3, 0.62), (0.2, 0.55)]],
                    -0.035 * s, 0.035 * s, m)
        else:                       # a short upturned beak
            sp = [(-0.3, -0.08), (-0.05, 0.08), (0.14, 0.24), (0.24, 0.42), (0.2, 0.55)]
            rd = [(0.2, 0.15), (0.17, 0.13), (0.13, 0.1), (0.09, 0.075), (0.04, 0.04)]
            _horn(M, [(px * s, pz * s) for px, pz in sp], [(a * s, b * s) for a, b in rd], m)


def finial(M, x, y, z, s=1.0, m='t_gild'):
    """A pearl-and-gourd finial on an apex (base sunk into it)."""
    M.lathe(x, y, [(0.22 * s, -0.25), (0.3 * s, 0.12 * s), (0.16 * s, 0.3 * s), (0.27 * s, 0.55 * s), (0.2 * s, 0.78 * s),
                   (0.09 * s, 0.9 * s), (0.15 * s, 1.08 * s), (0.0, 1.35 * s)], m, n=10, z=z)


def _gable(M, W, D, h, ze, z, t, over, u_w, lift, flare, S, tile, under, ridge, ornament, orn_m, body, res, sc, ridge_h,
           verges):
    hD = D / 2
    nlow = 2 if res == 0 else 3
    us = [u_w * i / nlow for i in range(nlow + 1)]
    nup = 2 if res == 0 else 4
    us += [u_w + (1 - u_w) * i / nup for i in range(1, nup + 1)]
    FX = _fracs(min(0.5, S * 0.6 / W), 1 if res == 0 else 2, res == 0)
    lift *= 0.45
    flare *= 0.3
    S2 = S * 0.6

    def P(f, u, sy, bottom=False):
        px = -W / 2 + W * f
        dx = W / 2 - abs(px)
        q = max(0.0, 1 - dx / S2) ** 2 * max(0.0, 1 - u / u_w)
        py = sy * (hD * (1 - u) + flare * q)
        return (px, py, ze + h * _f(u) + lift * q ** 1.2 - (t if bottom else 0.0))
    me = _Mesh()
    for sy in (-1, 1):
        for j in range(len(us) - 1):
            for i in range(len(FX) - 1):
                me.face([P(FX[i], us[j], sy), P(FX[i + 1], us[j], sy), P(FX[i + 1], us[j + 1], sy), P(FX[i], us[j + 1], sy)], tile)
                me.face([P(FX[i], us[j + 1], sy, True), P(FX[i + 1], us[j + 1], sy, True), P(FX[i + 1], us[j], sy, True),
                         P(FX[i], us[j], sy, True)], under)
        for i in range(len(FX) - 1):
            me.face([P(FX[i + 1], 0, sy), P(FX[i], 0, sy), P(FX[i], 0, sy, True), P(FX[i + 1], 0, sy, True)], under)
    for f in (0.0, 1.0):
        loop = [P(f, u, -1) for u in us] + [P(f, u, 1) for u in reversed(us[:-1])]
        loop += [P(f, u, 1, True) for u in us] + [P(f, u, -1, True) for u in reversed(us[:-1])]
        me.face(loop, under)
    emit(M, me)
    if body:
        bw, bd, bm = body
        # the gable triangle under the slab, reaching 5 cm into it
        prof = [(-bd / 2, z - 0.05), (bd / 2, z - 0.05)]
        for u in us:                                  # up the back slope to the ridge
            yy = hD * (1 - u)
            if yy < bd / 2 - 1e-4:
                prof.append((yy, ze + h * _f(u) - t + 0.05))
        for u in reversed(us):                        # and down the front one
            yy = -hD * (1 - u)
            if u < 0.999 and -yy < bd / 2 - 1e-4:
                prof.append((yy, ze + h * _f(u) - t + 0.05))
        M.prism(prof, -bw / 2, bw / 2, bm, axis='x')
        for sx in (-1, 1):                            # the gable's tie beam and king post, proud of the infill
            M.box(sx * bw / 2, 0, z - 0.22, 0.14, bd - 0.1, 0.2, under)            # (kept clear of the roof slab)
            M.box(sx * bw / 2, 0, z - 0.1, 0.14, 0.18, ze + h - t - z, under)
    rw, rh = 0.22 * sc, (ridge_h or 0.32 * sc)
    zt = ze + h
    M.box(0, 0, zt - 0.18, W + 0.1, rw, rh + 0.18, ridge)
    ridge_cap(M, W + 0.2, zt + rh - 0.04, rw * 0.75, 0.12 * sc, ridge)
    if verges:
        for sx in (-1, 1):
            for sy in (-1, 1):
                f = 0.0 if sx < 0 else 1.0
                pts = [P(f, u, sy) for u in us]
                pts = [(px - sx * 0.12, py, pz) for px, py, pz in pts]
                sweep(M, pts, rw * 0.75, rh * 0.7, ridge, sink=0.12)
    for s in (-1, 1):
        ridge_end(M, s * (W / 2 + 0.02), 0, zt + rh - 0.06, sc * 0.9, ornament, orn_m or 't_chiwei', s)


def _shed(M, x, y, z, W, D, h, tile, t, under, yaw, body):
    """One slope over W x D, low at the front (-y), z at the front wall line."""
    with M.at(x, y, 0, yaw):
        zf, zb = z, z + h
        M.prism([(-D / 2, zf), (D / 2, zb), (D / 2, zb + t), (-D / 2, zf + t)], -W / 2, W / 2, under, axis='x', mt=tile)
        if body:
            bw, bd, bm = body
            k = h / D
            y0, y1 = -bd / 2, bd / 2
            M.prism([(y0, z - 0.05), (y1, z - 0.05), (y1, zf + (y1 + D / 2) * k + 0.05), (y0, zf + (y0 + D / 2) * k + 0.05)],
                    -bw / 2, bw / 2, bm, axis='x')
    return {'top': z + h + t, 'eave': z, 'inner': (W, D), 'slope': h / D}


# ------------------------------------------------------------------ platforms, columns, brackets
def platform(M, x, y, W, D, h, m='t_stone', top=None, steps=((0, 0.0, 2.4),), step_m=None, coping='t_stone', yaw=0.0):
    """A podium W x D, h high (its foot runs 0.6 m into the ground), with a
    coping band and flights of steps: steps = [(side, position along the
    side, width)], side 0 front (-y), 1 right, 2 back, 3 left.  Returns the
    top height."""
    with M.at(x, y, 0, yaw):
        M.box(0, 0, -0.6, W, D, h + 0.6, m, mt=top)
        if coping and h > 0.35:
            M.box(0, 0, h - 0.16, W + 0.12, D + 0.12, 0.16, coping, mt=top)
        n = max(1, int(round(h / 0.17)))
        for side, pos, sw in steps or ():
            with M.side(W, D, side):
                for i in range(n):
                    run = (n - i) * 0.3
                    M.box(pos, -run / 2 + 0.05, -0.3, sw, run + 0.1, 0.3 + h * (i + 1) / n - 0.0, step_m or m)
                if h > 0.5:
                    for s in (-1, 1):
                        M.prism([(0.05, h + 0.06), (-n * 0.3 - 0.05, 0.0), (-n * 0.3 - 0.05, -0.3), (0.05, -0.3)],
                                pos + s * (sw / 2 + 0.11) - 0.11, pos + s * (sw / 2 + 0.11) + 0.11, coping or m, axis='x')
    return h


def column(M, x, y, z, h, r=0.17, m='t_red', base='t_stone', cap='t_timber_dark', n=10):
    """A round column on a stone base with a bearing block (ludou) on top;
    the block's top is at z + h."""
    if base:
        M.lathe(x, y, [(r * 1.75, 0), (r * 1.75, 0.08), (r * 1.3, 0.2)], base, n=8, z=z - 0.06, a0=TAU / 16)
    M.lathe(x, y, [(r, 0), (r, (h - 0.25) * 0.85), (r * 0.86, h - 0.2)], m, n=n, z=z + 0.05)
    if cap:
        M.frustum(x, y, z + h - 0.26, r * 1.6, r * 1.6, r * 2.3, r * 2.3, 0.26, cap)
    return z + h


def bracket_band(M, w, d, z, step=1.8, out=0.5, slope=0.5, hb=0.6, m='t_timber_dark', paint='t_green_lac',
                 beam='t_red', sides=(0, 1, 2, 3), corners=True):
    """The eave's bracket band round a w x d block whose walls rise to the
    plate z: an architrave beam, and bracket sets (bearing block, cross arm,
    an arm stepping out under the eave) every `step` metres.  The sets reach
    up to the eave's underside (which falls `slope` per metre outwards)."""
    zb = z - hb
    for s in sides:
        ln = M.side_len(w, d, s)
        with M.side(w, d, s):
            M.box(0, 0.06, zb - 0.26, ln + 0.16, 0.3, 0.28, beam)            # architrave, 0.09 proud
            M.box(0, 0.08, zb + 0.0, ln + 0.06, 0.22, 0.09, m)                # the plate on it
            nb = max(1, int(round(ln / step)))
            xs = [-ln / 2 + ln * (i + 0.5) / nb for i in range(nb)]
            if corners:
                xs = [-ln / 2 + 0.12] + xs + [ln / 2 - 0.12]
            for c in xs:
                zt = z - out * slope + 0.06
                M.box(c, -0.06, zb + 0.05, 0.36, 0.32, 0.2, m)                 # bearing block
                M.box(c, -0.1, zb + 0.22, 0.95, 0.16, 0.15, paint)            # cross arm
                ln_out = out + 0.12
                M.box(c, -ln_out / 2 + 0.06, zb + 0.22, 0.16, ln_out, 0.16, m)  # arm out
                top = max(zt - (zb + 0.34), 0.12)
                M.box(c, -out + 0.08, zb + 0.34, 0.28, 0.28, top, m)          # block under the eave
    return zb - 0.26


# ------------------------------------------------------------------ openings (in a wall frame)
def lattice_window(M, x, z, w, h, kind='bars', frame='t_timber_dark', paper='t_paper', depth=0.2, fw=0.1, sill=True,
                   bar=0.045, gap=0.14, lit=False):
    """A window w x h with its sill at z: a timber frame proud of the wall,
    a lattice ('bars' upright rods, Tang's usual; 'grid'; 'cross' a grid
    with diagonal-looking double rails) over paper at the back."""
    paper = 't_paper_lit' if lit else paper
    M.box(x, -0.04, z - fw, w + 2 * fw, 0.14, h + 2 * fw, frame)           # one frame, the opening cut through it
    if sill:
        M.box(x, -0.06, z - fw - 0.04, w + 2 * fw + 0.1, 0.2, 0.1, frame)
    M.box(x, (depth - 0.4) / 2, z, w, depth + 0.4, h, frame, k='cut')
    M.box(x, depth + 0.03, z - 0.03, w + 0.06, 0.1, h + 0.06, paper, k='ins')
    yb = depth * 0.45
    if kind in ('bars', 'grid', 'cross'):
        n = max(2, int(w / gap))
        for i in range(n):
            bx = x - w / 2 + w * (i + 0.5) / n
            M.box(bx, yb, z - 0.04, bar, bar, h + 0.08, frame, k='ins')
    if kind in ('grid', 'cross'):           # rails just in front of the bars, held by the reveal (no crossings to cut)
        nz = max(2, int(h / (gap * 1.5)))
        for j in range(nz):
            M.box(x, yb - bar - 0.012, z + h * (j + 0.5) / nz - bar / 2, w + 0.08, bar, bar, frame, k='ins')
    if kind == 'cross':
        M.box(x, yb - 0.03, z + h / 2 - 0.04, w + 0.08, 0.05, 0.08, frame, k='ins')
        M.box(x, yb - 0.03, z - 0.04, 0.08, 0.05, h + 0.08, frame, k='ins')


def door(M, x, w, h, leaf='t_red_dull', frame='t_timber_dark', z=0.0, depth=0.25, studs=0, pins=True, knockers=True,
         step=None, open=False, inner='t_dark', fw=0.14):
    """A plank door w x h in a wall frame: posts and lintel proud of the wall,
    two door pins on the lintel, a threshold, double leaves at the back with
    `studs` rows of gilded studs and bronze knockers.  open=True leaves the
    opening dark (a shop front or passage seen from the street)."""
    for s in (-1, 1):
        M.box(x + s * (w / 2 + fw / 2), -0.06, z - 0.02, fw, 0.18, h + fw + 0.02, frame)
    M.box(x, -0.06, z + h, w + 2 * fw + 0.2, 0.18, fw + 0.04, frame)
    if pins:
        for s in (-1, 1):
            M.lathe(x + s * w * 0.25, -0.12, [(0.07, 0), (0.07, 0.14)], 't_gild', n=6, z=z + h + 0.02, a0=0.2)
    M.box(x, (depth - 0.4) / 2, z + 0.02, w, depth + 0.4, h, inner, k='cut')
    if step:
        M.box(x, -0.25, z - 0.3, w + 0.6, 0.6, 0.34, step)
    if open:
        M.box(x, depth + 0.04, z - 0.03, w + 0.06, 0.12, h + 0.06, inner, k='ins')
        return
    M.box(x, depth + 0.04, z - 0.03, w + 0.06, 0.12, h + 0.06, leaf, k='ins')
    M.box(x, depth - 0.01, z + 0.0, 0.04, 0.06, h + 0.02, frame, k='ins')
    for s in (-1, 1):
        for row in range(studs):
            zz = z + h * (row + 1) / (studs + 1)
            for c in range(3):
                M.box(x + s * (w / 4) + (c - 1) * w * 0.12, depth - 0.02, zz, 0.06, 0.06, 0.06, 't_gild', k='ins')
        if knockers:
            M.box(x + s * 0.12, depth - 0.02, z + h * 0.48, 0.12, 0.06, 0.12, 't_bronze', k='ins')


def lantern(M, x, y, z, r=0.22, m='t_lantern_red', light=True, cap='t_timber_dark', cord=0.18, colour=(1.0, 0.62, 0.38),
            reach=8.0, n=8):
    """A paper lantern hanging from the point (x, y, z): cord, cap, a round
    glowing body, a foot and a tassel.  The cord's top must overlap whatever
    carries it."""
    hb = r * 2.2
    M.box(x, y, z - cord - 0.02, 0.03, 0.03, cord + 0.1, 't_iron')
    zt = z - cord
    M.lathe(x, y, [(r * 0.45, -0.07), (r * 0.5, 0.0)], cap, n=6, z=zt - 0.02)
    M.lathe(x, y, [(r * 0.42, 0), (r * 0.95, hb * 0.28), (r * 0.95, hb * 0.72), (r * 0.42, hb)], m, n=n,
            z=zt - hb - 0.04)
    M.lathe(x, y, [(r * 0.45, -0.06), (r * 0.48, 0.03)], cap, n=6, z=zt - hb - 0.06)
    M.box(x, y, zt - hb - 0.34, 0.05, 0.05, 0.3, 't_cloth_red')
    if light:
        M.light(x, y, zt - hb / 2, colour, reach)
    return zt - hb - 0.34


def wall_lantern(M, x, z, r=0.2, m='t_lantern_red', out=0.55, light=True):
    """A bracket arm from the wall face (in a wall frame) at height z with a
    lantern hanging from its end."""
    M.box(x, -out / 2 + 0.05, z, 0.06, out + 0.1, 0.06, 't_timber_dark')
    M.prism([(0.04, z - 0.35), (-out * 0.6, z + 0.02), (0.04, z + 0.02)], x - 0.025, x + 0.025, 't_timber_dark', axis='x')
    lantern(M, x, -out + 0.06, z + 0.03, r, m, light)


def signboard(M, x, z, w, h, r=None, m='t_black_lac', glyph='t_gild', frame='t_red', vertical=False, chars=None):
    """A shop's painted board on the wall face (in a wall frame), its foot at
    z: a lacquered panel in a red frame with raised gilt characters (abstract
    strokes, drawn from r)."""
    r = r or random.Random(7)
    M.box(x, -0.05, z, w + 0.16, 0.12, h + 0.16, frame)
    M.box(x, -0.1, z + 0.08, w, 0.1, h, m)
    n = chars or (max(1, int(h / (w * 0.9))) if vertical else max(1, int(w / (h * 0.85))))
    for i in range(n):
        if vertical:
            cx, cz, cs = x, z + 0.08 + h * (n - i - 0.5) / n, min(w, h / n) * 0.62
        else:
            cx, cz, cs = x - w / 2 + w * (i + 0.5) / n, z + 0.08 + h / 2, min(h, w / n) * 0.62
        strokes = r.choice([((0, 0.35, 1, 0.12), (0, -0.1, 0.8, 0.1), (0, -0.4, 1, 0.12), (-0.1, 0, 0.12, 0.9)),
                            ((-0.3, 0, 0.12, 1), (0.3, 0, 0.12, 1), (0, 0.4, 0.7, 0.1), (0, -0.05, 0.6, 0.1)),
                            ((0, 0.42, 0.9, 0.1), (0, 0, 0.12, 0.8), (-0.25, -0.2, 0.5, 0.1), (0.25, -0.4, 0.5, 0.1)),
                            ((0, 0, 1, 0.12), (0, 0, 0.12, 1), (-0.3, 0.35, 0.3, 0.1), (0.3, -0.35, 0.3, 0.1))])
        for sx, sz, sw, sh in strokes[:3]:
            M.box(cx + sx * cs, -0.14, cz + sz * cs - sh * cs / 2, sw * cs, 0.05, sh * cs, glyph)


def awning(M, x, z, w, d=1.4, cloth='t_cloth_indigo', poles=True, drop=0.5, valance=0.22, pole_m='t_timber_dark'):
    """A cloth awning sloping out from the wall face (in a wall frame) at
    height z, w wide, d deep, on two poles."""
    M.prism([(0.05, z), (-d, z - drop), (-d, z - drop - 0.05), (0.05, z - 0.05)], x - w / 2, x + w / 2, cloth, axis='x')
    M.box(x, -d + 0.02, z - drop - valance, w, 0.03, valance + 0.02, cloth)
    M.box(x, 0.0, z - 0.06, w + 0.1, 0.12, 0.1, pole_m)
    if poles:
        for s in (-1, 1):
            M.cyl(x + s * (w / 2 - 0.08), -d + 0.1, -0.3, 0.045, z - drop + 0.3, pole_m, n=6)


def railing(M, x0, x1, y, z, h=0.85, m='t_red', post=0.11, step=1.2, rails=2):
    """A balustrade along x from x0 to x1 at y, standing on z."""
    ln = x1 - x0
    n = max(1, int(round(ln / step)))
    for i in range(n + 1):
        M.box(x0 + ln * i / n, y, z - 0.05, post, post, h + 0.12, m)
    M.box((x0 + x1) / 2, y, z + h - 0.05, ln + 0.12, post * 0.9, 0.08, m)
    for j in range(1, rails):
        M.box((x0 + x1) / 2, y, z + h * j / rails * 0.7, ln, post * 0.55, 0.06, m)
    M.box((x0 + x1) / 2, y, z + 0.0, ln, post * 0.7, 0.1, m)


def stair(M, x, y, z0, z1, w, m='t_stone', run=0.3, yaw=0.0):
    """A straight flight from z0 (outer foot) up to z1 at (x, y), climbing
    towards +y (turn it with yaw); solid underneath."""
    n = max(1, int(round((z1 - z0) / 0.18)))
    with M.at(x, y, 0, yaw):
        for i in range(n):
            M.box(0, -(n - i) * run / 2, z0 - 0.3, w, (n - i) * run + 0.02, 0.3 + (z1 - z0) * (i + 1) / n, m)
    return n * run


def flat_roof(M, w, d, z, m='t_earth', parapet=0.6, t=0.3, top='t_earth_light', spouts=True, cap=None):
    """A flat earth roof on a w x d block (walls up to z): a slab with a
    parapet round it and timber water spouts.  Returns the roof's floor z."""
    M.box(0, 0, z - 0.05, w + 0.1, d + 0.1, t, m, mt=top)
    pt = 0.3
    zr = z - 0.05 + t
    if parapet:
        for sy in (-1, 1):
            M.box(0, sy * (d / 2 + 0.05 - pt / 2), zr - 0.05, w + 0.1, pt, parapet + 0.05, m, mt=cap)
        for sx in (-1, 1):
            M.box(sx * (w / 2 + 0.05 - pt / 2), 0, zr - 0.05, pt, d + 0.1 - 2 * pt + 0.02, parapet + 0.05, m, mt=cap)
    if spouts:
        for s in (0, 2):
            with M.side(w + 0.1, d + 0.1, s):
                for xx in (-w / 3, w / 3):
                    M.box(xx, -0.25, zr - 0.02, 0.14, 0.75, 0.12, 't_timber')
    return zr


def timber_frame(M, w, d, z0, z1, m='t_timber_dark', bays=None, post=0.22, sides=(0, 1, 2, 3), rail=None):
    """Dark posts and rails standing proud of a plastered block's faces
    (between z0 and z1), dividing each side into bays."""
    for s in sides:
        ln = M.side_len(w, d, s)
        with M.side(w, d, s):
            n = bays or max(1, int(round(ln / 3.0)))
            for i in range(n + 1):
                M.box(-ln / 2 + ln * i / n, -0.02, z0, post, 0.12, z1 - z0, m)
            M.box(0, -0.02, z1 - 0.22, ln + 0.1, 0.12, 0.22, m)
            if rail:
                M.box(0, -0.02, rail, ln + 0.1, 0.12, 0.16, m)
