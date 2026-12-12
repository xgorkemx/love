"""Dunhuang landmarks, part B: the two pagodas, the drum tower, the
caravanserai, the garden pavilions, the ceremonial archways (paifang) and the
central plaza.  Original designs in a Tang / Hexi-corridor manner, built on
tang.py.

Each one stands where the old town had a building of its kind (layout.py
maps them by name) and keeps that building's gameplay footprint: the pagoda
towers 8 x 8 on 14.2 m terraces, the drum tower's 22 x 16 base, the
caravanserai's 46 m enclosure with its gate on the front, the pavilions'
columns, the paifang posts at x = -6 -2 2 6 (the 5-bay one wider).  Terraces
are reached by step colliders no higher than 0.3 m each (the player's
CharacterController climbs 0.4 m).  The plaza's reflecting pool is drawn by
the game from extras_landmarks_b.json.

Blender axes: front is -y (Godot +z), z up.
"""
import math, os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import tang as T
L = T.L
TAU = math.tau


# ------------------------------------------------------------------ helpers
class Batch:
    """Many small boxes that do not touch each other, handed to the model as
    one solid (one boolean operation instead of dozens).  Coordinates are in
    the frame that is current when emit() is called."""
    def __init__(self):
        self.me = T._Mesh()
        self.n = 0

    def box(self, x, y, z, sx, sy, sz, m, yaw=0.0):
        c, s = math.cos(yaw), math.sin(yaw)
        pts = [(x + px * c - py * s, y + px * s + py * c) for px, py in
               ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
        lo = [(p[0], p[1], z) for p in pts]
        hi = [(p[0], p[1], z + sz) for p in pts]
        f = self.me.face
        f(lo[::-1], m)
        f(hi, m)
        for i in range(4):
            f([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]], m)
        self.n += 1

    def emit(self, M, k='add'):
        if self.n:
            T.emit(M, self.me, k)


def side_frame(W, D, s):
    """(ox, oy, yaw) of M.side(W, D, s), for placing things by hand."""
    return [(0, -D / 2, 0.0), (W / 2, 0, math.pi / 2), (0, D / 2, math.pi), (-W / 2, 0, -math.pi / 2)][s]


def to_global(fr, x, y):
    ox, oy, a = fr
    return ox + x * math.cos(a) - y * math.sin(a), oy + x * math.sin(a) + y * math.cos(a)


def circle(r, n, cx=0.0, cz=0.0, a0=0.0):
    return [(cx + r * math.cos(a0 + TAU * i / n), cz + r * math.sin(a0 + TAU * i / n)) for i in range(n)]


def arch_ring(w_in, hs, band, n=12):
    """Outline (x, z) of the band round a round-headed opening w_in wide
    springing at hs (a horseshoe)."""
    wo = w_in + 2 * band
    outer = L.arch(wo, hs, 'round', n)[2:]             # right to left over the top
    inner = L.arch(w_in, hs, 'round', n)[2:]
    return [(w_in / 2, 0.0), (wo / 2, 0.0)] + outer + [(-wo / 2, 0.0), (-w_in / 2, 0.0)] + inner[::-1]


def bell(M, x, y, z, s=1.0):
    """A bronze wind bell hanging from (x, y, z): the cord reaches 0.1 up into
    whatever carries it."""
    M.box(x, y, z - 0.24 * s, 0.035, 0.035, 0.34 * s, 't_iron')
    M.lathe(x, y, [(0.06 * s, 0.0), (0.12 * s, 0.03 * s), (0.12 * s, 0.13 * s), (0.08 * s, 0.24 * s), (0.0, 0.29 * s)],
            't_bronze', n=8, z=z - 0.48 * s)
    M.box(x, y, z - 0.62 * s, 0.1 * s, 0.02, 0.16 * s, 't_bronze')        # the clapper's wind plate


def spire(M, z, h=5.0, rings=7, s=1.0, m='t_gild'):
    """A gilded mast with rings (xianglun) on a lotus and an upturned bowl,
    topped by a pearl; its foot sinks 0.3 into the apex at z."""
    M.lathe(0, 0, [(0.55 * s, -0.3), (0.7 * s, 0.1 * s), (0.55 * s, 0.32 * s), (0.75 * s, 0.5 * s), (0.4 * s, 0.62 * s)],
            't_stone', n=12, z=z)
    M.lathe(0, 0, [(0.45 * s, 0.0), (0.62 * s, 0.25 * s), (0.5 * s, 0.55 * s), (0.2 * s, 0.7 * s)], m, n=12,
            z=z + 0.55 * s)
    M.cyl(0, 0, z + 1.0 * s, 0.1 * s, h, m, n=8)
    zr = z + 1.4 * s
    step = (h - 1.6 * s) / rings
    for i in range(rings):
        r = (0.48 - 0.03 * i) * s
        M.lathe(0, 0, [(r, 0), (r, 0.08 * s)], m, n=12, z=zr + i * step)
    zt = z + 1.0 * s + h
    M.lathe(0, 0, [(0.12 * s, -0.12), (0.3 * s, 0.1 * s), (0.22 * s, 0.32 * s), (0.08 * s, 0.42 * s), (0.18 * s, 0.6 * s),
                   (0.0, 0.85 * s)], m, n=10, z=zt)
    return zt + 0.85 * s


def poly_roof(M, x, y, z, R, n, h, over, tile='t_tile_green', t=0.28, lift=None, flare=None, sweep_len=None,
              under='t_timber_dark', ridge='t_ridge', a0=0.0, orn='t_gild', fin=1.0):
    """A pointed roof over a regular n-gon (corners at angles a0 + k tau/n),
    R the eave's corner radius; the walls / columns stand at corner radius
    R - over, the underside meeting them at the plate z.  Corners turn up by
    lift and out by flare.  Returns the apex z."""
    u_w = over / R
    side0 = 2 * R * math.sin(math.pi / n)
    lift = 0.35 + 0.06 * R if lift is None else lift
    flare = 0.2 + 0.04 * R if flare is None else flare
    S = sweep_len or max(side0 * 0.45, over + 0.3)
    ze = z + t - h * T._f(u_w)
    us = [u_w * i / 3 for i in range(4)] + [u_w + (1 - u_w) * i / 5 for i in range(1, 6)]
    kf = min(0.5, S / side0)
    FS = T._fracs(kf, 2)
    corners = [(math.cos(a0 + TAU * k / n), math.sin(a0 + TAU * k / n)) for k in range(n)]

    def ring(u, bottom=False):
        r = R * (1 - u)
        sl = side0 * (1 - u)
        pts = []
        for k in range(n):
            c0, c1 = corners[k], corners[(k + 1) % n]
            for f in FS[:-1]:
                px = r * (c0[0] + (c1[0] - c0[0]) * f)
                py = r * (c0[1] + (c1[1] - c0[1]) * f)
                d = min(f, 1 - f) * max(sl, 1e-6)
                g = max(0.0, 1 - d / S) ** 2 if r > 1e-6 else 0.0
                q = g * max(0.0, 1 - u / u_w)
                cn = c0 if f < 0.5 else c1
                zz = ze + h * T._f(u) + lift * q ** 1.2 - (t if bottom else 0.0)
                pts.append((x + px + cn[0] * flare * q, y + py + cn[1] * flare * q, zz))
        return pts
    me = T._Mesh()
    rings = [ring(u) for u in us]
    for j in range(len(us) - 1):
        A, B = rings[j], rings[j + 1]
        m_ = len(A)
        for i in range(m_):
            me.face([A[i], A[(i + 1) % m_], B[(i + 1) % m_], B[i]], tile)
    jw = 3
    bots = [ring(u, True) for u in us[:jw + 1]]
    A = rings[0]
    m_ = len(A)
    for i in range(m_):
        me.face([A[(i + 1) % m_], A[i], bots[0][i], bots[0][(i + 1) % m_]], under)
    for j in range(jw):
        P, Q = bots[j], bots[j + 1]
        for i in range(m_):
            me.face([P[(i + 1) % m_], P[i], Q[i], Q[(i + 1) % m_]], under)
    me.face(bots[jw][::-1], under)
    T.emit(M, me)
    sc = max(0.6, min(1.4, R / 4.5))
    per = len(FS) - 1
    for k in range(n):
        pts = [rings[j][k * per] for j in range(len(us)) if us[j] < 0.93]
        p0 = pts[0]
        cx, cy = corners[k]
        tip = (p0[0] + cx * 0.3 * sc, p0[1] + cy * 0.3 * sc, p0[2] + 0.28 * sc)
        T.sweep(M, [tip] + pts, 0.24 * sc, 0.26 * sc, ridge, sink=0.12)
    top = ze + h
    T.finial(M, x, y, top - 0.35, sc * fin, orn)
    return top


def brackets(M, w, d, z, step=1.8, out=0.5, slope=0.5, hb=0.6, m='t_timber_dark', paint='t_green_lac', beam='t_red',
             sides=(0, 1, 2, 3), corners=True):
    """tang.bracket_band, the same bracket sets, with each side's blocks,
    arms and eave blocks handed over as a few solids."""
    zb = z - hb
    for s in sides:
        ln = M.side_len(w, d, s)
        with M.side(w, d, s):
            M.box(0, 0.06, zb - 0.26, ln + 0.16, 0.3, 0.28, beam)
            M.box(0, 0.08, zb + 0.0, ln + 0.06, 0.22, 0.09, m)
            nb = max(1, int(round(ln / step)))
            xs = [-ln / 2 + ln * (i + 0.5) / nb for i in range(nb)]
            cs = [-ln / 2 + 0.12, ln / 2 - 0.12] if corners else []
            zt = z - out * slope + 0.06
            ln_out = out + 0.12
            top = max(zt - (zb + 0.34), 0.12)
            bb = [Batch() for _ in range(5)]
            for c in xs + cs:
                bb[0].box(c, -0.06, zb + 0.05, 0.36, 0.32, 0.2, m)
                bb[1 if c in xs else 2].box(c, -0.1, zb + 0.22, min(0.95, ln / nb - 0.08), 0.16, 0.15, paint)
                bb[3].box(c, -ln_out / 2 + 0.06, zb + 0.22, 0.16, ln_out, 0.16, m)
                bb[4].box(c, -out + 0.08, zb + 0.34, 0.28, 0.28, top, m)
            for b in bb:
                b.emit(M)
    return zb - 0.26


def lattice(M, x, z, w, h, kind='bars', frame='t_timber_dark', paper='t_paper', depth=0.2, fw=0.1, sill=True,
            bar=0.045, gap=0.15, lit=False):
    """tang.lattice_window with its bars handed over as one solid (and the
    rails of a grid as a second): far fewer boolean operations."""
    paper = 't_paper_lit' if lit else paper
    for sg in (-1, 1):
        M.box(x + sg * (w / 2 + fw / 2), -0.04, z - fw, fw, 0.14, h + 2 * fw, frame)
    M.box(x, -0.04, z + h, w + 2 * fw, 0.14, fw, frame)
    if sill:
        M.box(x, -0.06, z - fw - 0.04, w + 2 * fw + 0.1, 0.2, fw + 0.04, frame)
    else:
        M.box(x, -0.04, z - fw, w + 2 * fw, 0.14, fw, frame)
    M.box(x, (depth - 0.4) / 2, z, w, depth + 0.4, h, frame, k='cut')
    M.box(x, depth + 0.03, z - 0.03, w + 0.06, 0.1, h + 0.06, paper, k='ins')
    yb = depth * 0.45
    nb = max(2, int(w / gap))
    b = Batch()
    for i in range(nb):
        b.box(x - w / 2 + w * (i + 0.5) / nb, yb, z - 0.04, bar, bar, h + 0.08, frame)
    b.emit(M, 'ins')
    if kind in ('grid', 'cross'):
        nz = max(2, int(h / (gap * (1.0 if kind == 'grid' else 2.2))))
        r = Batch()
        for j in range(nz):
            r.box(x, yb + 0.03, z + h * (j + 0.5) / nz - bar / 2, w + 0.08, bar, bar, frame)
        r.emit(M, 'ins')


def step_colliders(M, x, y, w, top, n, run=0.3, yaw=0.0, side_y=0.0):
    """Colliders for a flight of n steps climbing towards +y up to `top`,
    whose top step meets the terrace edge at y (all in the frame given by
    x, yaw): each step is its own box, so no rise is over top / n."""
    with M.at(x, side_y, 0, yaw):
        for i in range(n):
            d = (n - i) * run
            M.collide(0, -d / 2, 0, w, d, top * (i + 1) / n)


# ------------------------------------------------------------------ halls
def hall_walls(M, w, d, z0, H, bays_w, bays_d, wall='t_plaster_white', col_r=0.2, doors=(0,), windows='bars',
               lit=False, door_w=None, rail='t_red_dull', sides=(0, 1, 2, 3), col='t_red', win_lo=0.95, win_h=2.2,
               door_bays=None):
    """A storey of a timber hall: plastered infill, red columns half sunk in
    the wall at every bay, a low dado rail, doors on the sides in `doors`
    (centre bay) and lattice windows in the other bays."""
    M.box(0, 0, z0 - 0.05, w, d, H + 0.1, wall)
    for s in sides:
        ln = M.side_len(w, d, s)
        nb = bays_w if s % 2 == 0 else bays_d
        with M.side(w, d, s):
            xs = [-ln / 2 + ln * i / nb for i in range(nb + 1)]
            cols = xs if s % 2 == 0 else xs[1:-1]
            for c in cols:
                T.column(M, c, -0.04, z0, H - 0.02, r=col_r, m=col)
            M.box(0, -0.02, z0, ln - 0.02, 0.1, 0.32, rail)
            bw = ln / nb
            for i in range(nb):
                cx = (xs[i] + xs[i + 1]) / 2
                if s in doors and (i in door_bays if door_bays is not None else i == nb // 2):
                    dw = door_w or min(bw - 0.8, 1.9)
                    T.door(M, cx, dw, min(H - 0.8, 2.9), z=z0, studs=3)
                elif bw > 1.4 and H > 2.0:
                    ww = min(bw - 0.8, 1.7)
                    lattice(M, cx, z0 + win_lo, ww, min(win_h, max(0.6, H - win_lo - 0.8)), windows, lit=lit)


def ring_railing(M, w, d, z, h=0.85, m='t_red', inset=0.12, step=1.1, post=0.1):
    """A balustrade round the edge of a w x d floor standing on z."""
    b = Batch()
    hw, hd = w / 2 - inset, d / 2 - inset
    pts = set()
    for (x0, y0, x1, y1) in ((-hw, -hd, hw, -hd), (hw, -hd, hw, hd), (hw, hd, -hw, hd), (-hw, hd, -hw, -hd)):
        ln = math.hypot(x1 - x0, y1 - y0)
        k = max(1, int(round(ln / step)))
        for i in range(k):
            px, py = x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k
            pts.add((round(px, 4), round(py, 4)))
    for px, py in pts:
        b.box(px, py, z - 0.05, post, post, h + 0.12, m)
    b.emit(M)
    for j, (zz, th, tw) in enumerate(((z + h - 0.06, 0.08, post * 0.95), (z + h * 0.45, 0.06, post * 0.55),
                                      (z, 0.1, post * 0.7))):
        M.box(0, -hd, zz, 2 * hw + 0.1, tw, th, m)
        M.box(0, hd, zz, 2 * hw + 0.1, tw, th, m)
        M.box(-hw, 0, zz + 0.012, tw, 2 * hd + 0.1, th, m)
        M.box(hw, 0, zz + 0.012, tw, 2 * hd + 0.1, th, m)


# ================================================================== pagodas
def pagoda_brick(M):
    """Seven storeys of buff brick on a stone terrace: each storey's faces
    split by pilasters into three bays with a round-headed opening in the
    middle one, corbelled brick eaves (stepped courses with a sawtooth course
    of bricks set on edge) stepping in to the storey above, bronze bells at
    the corners, a lotus and a gilded ringed spire on top."""
    P, ph = 14.2, 1.2
    T.platform(M, 0, 0, P, P, ph, 't_stone', top='t_paving', steps=((0, 0.0, 4.0), (2, 0.0, 3.0)))
    # a low balustrade round the terrace, open at the flights
    b = Batch()
    for s in range(4):
        fr = side_frame(P, P, s)
        for i in range(13):
            xx = -P / 2 + 0.35 + (P - 0.7) * i / 12
            if s % 2 == 1 and i in (0, 12):
                continue
            if s in (0, 2) and abs(xx) < (2.4 if s == 0 else 1.9):
                continue
            gx, gy = to_global(fr, xx, 0.3)
            b.box(gx, gy, ph - 0.05, 0.22, 0.22, 0.75, 't_stone', yaw=fr[2])
    b.emit(M)
    for s in range(4):
        ln = P - 0.7
        with M.side(P, P, s):
            if s in (0, 2):
                g = 2.4 if s == 0 else 1.9
                for sg in (-1, 1):
                    a, c = sg * g, sg * ln / 2
                    M.box((a + c) / 2, 0.3, ph + 0.48, abs(c - a), 0.16, 0.12, 't_stone')
            else:
                M.box(0, 0.3, ph + 0.49, ln, 0.16, 0.12, 't_stone')
    n = 7
    bs = [4.0 - 1.5 * i / (n - 1) for i in range(n)]           # half widths 4.0 .. 2.5
    Hs = [4.6] + [2.7 - 0.1 * (i - 1) for i in range(1, n)]
    z = ph
    M.box(0, 0, z - 0.1, 2 * bs[0] + 0.5, 2 * bs[0] + 0.5, 0.55, 't_stone')                 # plinth
    M.box(0, 0, z + 0.4, 2 * bs[0] + 0.3, 2 * bs[0] + 0.3, 0.12, 't_stone')
    for i in range(n):
        b0, H = bs[i], Hs[i]
        w = 2 * b0
        M.box(0, 0, z - 0.02, w, w, H + 0.04, 't_mudbrick')
        for s in range(4):
            with M.side(w, w, s):
                for c in (-b0 + 0.18, -w / 6, w / 6, b0 - 0.18):
                    M.box(c, -0.04, z, 0.34 if abs(c) > b0 - 0.3 else 0.26, 0.12, H - 0.35, 't_mudbrick')
                M.box(0, -0.05, z + H - 0.62, w + 0.06, 0.14, 0.3, 't_mudbrick')            # architrave
                M.box(0, -0.03, z + H - 0.3, w + 0.02, 0.1, 0.3, 't_plaster_white')        # painted frieze
                if i == 0:
                    dw, hs = (1.9, 2.4) if s == 0 else (1.5, 2.0)
                    M.prism(arch_ring(dw - 0.06, hs, 0.28), -0.16, 0.05, 't_stone', axis='y')
                    M.prism(L.arch(dw, hs, 'round', 12), -0.4, 0.9 if s == 0 else 0.5, 't_dark', k='cut')
                    if s == 0:
                        T.signboard(M, 0, z + hs + dw / 2 + 0.3, 1.6, 0.5, r=random.Random(3), chars=3)
                else:
                    aw, hs = (0.95 if i < 4 else 0.8), 0.7 + 0.05 * (6 - i)
                    zs = z + 0.5
                    with M.at(0, 0, zs):
                        M.prism(arch_ring(aw - 0.04, hs, 0.14, 10), -0.1, 0.05, 't_plaster_white', axis='y')
                        M.prism(L.arch(aw, hs, 'round', 10), -0.3, 0.55, 't_dark', k='cut')
        z += H
        # corbelled eave: courses stepping out, a sawtooth course, a top course,
        # then the brick 'roof' stepping back in to the storey above
        outs = [0.12, 0.26, 0.42, 0.6, 0.8]
        zc = z
        for k, o in enumerate(outs):
            hh = 0.14 if k != 2 else 0.17
            M.box(0, 0, zc - 0.01, w + 2 * o, w + 2 * o, hh + 0.01, 't_brick_grey' if k in (1, 3) else 't_mudbrick')
            if k == 2:
                saw = []
                hw = b0 + o + 0.06
                cnt = max(8, int(2 * hw / 0.32))
                for s in range(4):
                    fr = side_frame(2 * hw, 2 * hw, s)
                    for j in range(cnt):
                        for f, dd in ((j / cnt, 0.0), ((j + 0.5) / cnt, -0.1)):
                            xx = -hw + 2 * hw * f
                            saw.append(to_global(fr, xx, -dd))
                M.prism(saw, zc + 0.01, zc + 0.15, 't_brick_grey', axis='z')
            zc += hh
        top_o = outs[-1]
        nxt = bs[i + 1] if i + 1 < n else 1.7
        steps = 6
        for k in range(steps):
            o = top_o - (top_o + (b0 - nxt) + 0.1) * (k + 1) / steps
            M.box(0, 0, zc - 0.01, w + 2 * o, w + 2 * o, 0.13, 't_mudbrick' if k % 2 == 0 else 't_brick_grey')
            zc += 0.12
        # bells under the outermost course at the corners
        for sx in (-1, 1):
            for sy in (-1, 1):
                c = b0 + top_o - 0.12
                bell(M, sx * c, sy * c, z + 0.6, s=1.0 if i < 3 else 0.85)
        z = zc
    # the top: a brick pyramid, a lotus and the spire
    M.frustum(0, 0, z - 0.02, 3.4, 3.4, 1.2, 1.2, 0.9, 't_mudbrick')
    top = spire(M, z + 0.85, h=5.2, rings=7, s=1.0)
    # colliders: terrace, flights, tower
    M.collide(0, 0, -0.5, P, P, ph + 0.5)
    nst = max(1, int(round(ph / 0.17)))
    step_colliders(M, 0, 0, 4.0, ph, nst, side_y=-P / 2)
    step_colliders(M, 0, 0, 3.0, ph, nst, yaw=math.pi, side_y=-P / 2)
    M.collide(0, 0, ph, 2 * bs[0] + 0.5, 2 * bs[0] + 0.5, top - ph)
    for s in range(4):
        with M.side(P, P, s):
            if s in (0, 2):
                g = 2.4 if s == 0 else 1.9
                for sg in (-1, 1):
                    a, c = sg * g, sg * (P - 0.7) / 2
                    M.collide((a + c) / 2, 0.3, ph, abs(c - a), 0.3, 0.7)
            else:
                M.collide(0, 0.3, ph, P - 0.7, 0.3, 0.7)


def pagoda_timber(M):
    """Five storeys of red-columned timber halls, each with lattice doors and
    windows, a bracket band and an upturned grey-tiled eave; balconies with
    railings on the eaves below the upper storeys; the ground storey ringed
    by a colonnade under its own lean-to eave; a pyramid roof and a gilded
    ringed spire."""
    P, ph = 14.2, 1.2
    T.platform(M, 0, 0, P, P, ph, 't_stone', top='t_paving', steps=((0, 0.0, 4.0), (1, 0.0, 3.0), (3, 0.0, 3.0)))
    bs = [3.6, 3.15, 2.8, 2.45, 2.15]
    Hs = [6.2, 3.0, 2.8, 2.6, 2.5]
    tiles = 't_tile_grey'
    # the ground storey's colonnade and its lean-to eave
    cb, Hc = 4.6, 3.4
    zc = ph + Hc + 0.02
    for s in range(4):
        with M.side(2 * cb, 2 * cb, s):
            for c in (-cb, -cb / 2, 0, cb / 2):
                T.column(M, c, 0, ph, Hc, r=0.2)
            for c in (-cb * 0.75, -cb * 0.25, cb * 0.25, cb * 0.75):        # hanging lattice friezes (queti)
                M.box(c, 0.0, zc - 0.5 - 0.26 - 0.32, cb / 2 - 0.5, 0.08, 0.34, 't_green_lac')
    brackets(M, 2 * cb, 2 * cb, zc, step=2.3, out=0.5, slope=0.45, hb=0.5)
    T.roof(M, 'skirt', 0, 0, zc, 2 * cb + 2.6, 2 * cb + 2.6, 2.0, tile=tiles, over=1.3, u_top=0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bell(M, sx * (cb + 1.3 - 0.35), sy * (cb + 1.3 - 0.35), zc + 0.1, 0.9)
    z = ph
    top = 0.0
    for i in range(5):
        b, H = bs[i], Hs[i]
        w = 2 * b
        hall_walls(M, w, w, z, H, 3, 3, doors=(0, 1, 2, 3) if i == 0 else (0, 2), windows='bars',
                   lit=(i == 0), col_r=0.2 if i < 2 else 0.17, win_lo=0.95 if i == 0 else 0.7, win_h=1.9)
        if i == 0:
            # clerestory above the colonnade's eave, a name board in the middle
            for s in range(4):
                with M.side(w, w, s):
                    for c in (-w / 3, w / 3):
                        lattice(M, c, z + 4.3, 1.4, 1.0, 'bars', lit=True, gap=0.2)
                    if s == 0:
                        T.signboard(M, 0, z + 4.25, 1.7, 0.75, r=random.Random(11), chars=3, m='t_blue_lac')
                    else:
                        lattice(M, 0, z + 4.3, 1.4, 1.0, 'bars', lit=True, gap=0.2)
        zp = z + H
        brackets(M, w, w, zp, step=1.6, out=0.5, slope=0.45, hb=0.55)
        over = 1.5 - 0.08 * i
        W = w + 2 * over
        for sx in (-1, 1):
            for sy in (-1, 1):
                bell(M, sx * (W / 2 - 0.35), sy * (W / 2 - 0.35), zp + 0.1, 0.9)
        if i < 4:
            nb = bs[i + 1]
            bal = 2 * nb + 1.2
            u_top = max(1 - bal / W, over / (W / 2) + 0.09)
            info = T.roof(M, 'skirt', 0, 0, zp, W, W, 1.8 - 0.1 * i, tile=tiles, over=over, u_top=u_top)
            cw, cd, cz = info['cap']
            # the balcony (pingzuo) on the eave: slab, rim beam, railing
            M.box(0, 0, cz - 0.12, bal, bal, 0.42, 't_timber_dark', mt='t_timber')
            M.box(0, 0, cz - 0.3, bal - 0.3, bal - 0.3, 0.22, 't_red')
            ring_railing(M, bal, bal, cz + 0.3, h=0.8, step=1.0)
            z = cz + 0.3
        else:
            info = T.roof(M, 'pyramid', 0, 0, zp, W, W, 3.0, tile=tiles, over=over, orn_m='t_gild')
            top = spire(M, info['top'] - 0.2, h=4.6, rings=9, s=0.85)
    # hanging lanterns in the colonnade (from the bracket band's architrave)
    for s in (0, 2):
        with M.side(2 * cb, 2 * cb, s):
            for c in (-cb * 0.75, cb * 0.75):
                T.lantern(M, c, 0.06, zc - 0.5 - 0.12, r=0.24)
    M.collide(0, 0, -0.5, P, P, ph + 0.5)
    nst = max(1, int(round(ph / 0.17)))
    step_colliders(M, 0, 0, 4.0, ph, nst, side_y=-P / 2)
    step_colliders(M, 0, 0, 3.0, ph, nst, yaw=math.pi / 2, side_y=-P / 2)
    step_colliders(M, 0, 0, 3.0, ph, nst, yaw=-math.pi / 2, side_y=-P / 2)
    M.collide(0, 0, ph, 2 * bs[0], 2 * bs[0], top - ph)
    for s in range(4):
        with M.side(2 * cb, 2 * cb, s):
            for c in (-cb, -cb / 2, 0, cb / 2):
                M.collide(c, 0, ph, 0.45, 0.45, Hc)


# ================================================================== drum tower
def drum_tower(M):
    """A battered grey-brick base 22 x 16 m with an arched passage through
    it, stone-framed tablets over the arch and a crenellated parapet; on it
    a hall with a colonnade under a lower eave and a hip-and-gable roof, the
    great drum on its stand in the open middle bay."""
    W, D, Hb = 22.0, 16.0, 8.5
    M.box(0, 0, -0.5, W + 0.5, D + 0.5, 1.5, 't_stone')                                  # stone footing
    M.frustum(0, 0, 0.9, W, D, W - 0.9, D - 0.9, Hb - 0.9, 't_brick_grey')
    Wt, Dt = W - 0.9, D - 0.9
    M.box(0, 0, Hb - 0.05, Wt + 0.3, Dt + 0.3, 0.3, 't_stone')                            # coping
    zt = Hb + 0.25
    # the passage: a round-headed tunnel, a stone voussoir band on both faces
    pw, hs = 4.4, 3.4
    for s in (0, 2):
        with M.side(W, D, s):
            M.prism(arch_ring(pw - 0.1, hs, 0.55, 14), -0.25, 0.6, 't_stone', axis='y')
            zf = hs + pw / 2 + 0.45
            M.box(0, 0.12, zf, 3.6, 0.98, 1.55, 't_stone')                               # tablet frame
            with M.at(0, -0.37, 0):
                T.signboard(M, 0, zf + 0.17, 2.9, 1.05, r=random.Random(5 + s), chars=2, m='t_blue_lac')
    M.prism(L.arch(pw, hs, 'round', 14), -D / 2 - 1.0, D / 2 + 1.0, 't_stone', k='cut', axis='y')
    # parapet: plain inner walls, crenellated on the front and back
    pt = 0.5
    for sy in (-1, 1):
        M.box(0, sy * (Dt / 2 - pt / 2 + 0.1), zt - 0.05, Wt + 0.2, pt, 0.95, 't_brick_grey')
    for sx in (-1, 1):
        M.box(sx * (Wt / 2 - pt / 2 + 0.1), 0, zt - 0.05, pt, Dt + 0.2 - 2 * pt + 0.05, 0.95, 't_brick_grey')
    b = Batch()
    for sy in (-1, 1):
        k = 13
        for i in range(k):
            xx = -Wt / 2 + 0.6 + (Wt - 1.2) * i / (k - 1)
            b.box(xx, sy * (Dt / 2 - pt / 2 + 0.1), zt + 0.85, 0.75, pt + 0.04, 0.6, 't_brick_grey')
    for sx in (-1, 1):
        k = 9
        for i in range(1, k - 1):
            yy = -Dt / 2 + 0.6 + (Dt - 1.2) * i / (k - 1)
            b.box(sx * (Wt / 2 - pt / 2 + 0.1), yy, zt + 0.85, pt + 0.04, 0.75, 0.6, 't_brick_grey')
    b.emit(M)
    # the hall: a terrace, a colonnade 13 x 8 under a lower eave, a body 9.4 x 4.4
    M.box(0, 0, zt - 0.1, 14.4, 9.4, 0.45, 't_stone', mt='t_paving')
    z0 = zt + 0.35
    CW, CD, Hc = 13.0, 8.0, 3.9
    zc = z0 + Hc + 0.02
    for s in range(4):
        ln = M.side_len(CW, CD, s)
        nb = 5 if s % 2 == 0 else 3
        with M.side(CW, CD, s):
            xs = [-ln / 2 + ln * i / nb for i in range(nb + 1)]
            for c in (xs if s % 2 == 0 else xs[1:-1]):
                T.column(M, c, 0, z0, Hc, r=0.22)
            for i in range(nb):
                cx = (xs[i] + xs[i + 1]) / 2
                M.box(cx, 0.0, zc - 0.5 - 0.26 - 0.32, ln / nb - 0.55, 0.08, 0.34, 't_green_lac')
            if s != 0:
                T.railing(M, -ln / 2 + 0.25, ln / 2 - 0.25, 0.0, z0, h=0.75)
            else:
                for sg in (-1, 1):
                    a, c = sg * (ln / 10 + 0.25), sg * (ln / 2 - 0.25)
                    T.railing(M, min(a, c), max(a, c), 0.0, z0, h=0.75)
    brackets(M, CW, CD, zc, step=3.3, out=0.5, slope=0.45, hb=0.5)            # sparse sets: tri budget
    T.roof(M, 'skirt', 0, 0, zc, CW + 2.6, CD + 2.6, 2.0, tile='t_tile_grey', over=1.3, u_top=0.6)
    BW, BD, Hh = 9.4, 4.4, 7.2
    hall_walls(M, BW, BD, z0, Hh, 3, 1, doors=(2,), windows='bars', sides=(1, 2, 3), win_h=2.2)
    zu = z0 + 5.05
    for s in range(4):
        ln = M.side_len(BW, BD, s)
        with M.side(BW, BD, s):
            cs = (-ln / 3, 0.0, ln / 3) if s % 2 == 0 else (0.0,)
            for c in cs:
                lattice(M, c, zu, 1.6 if s % 2 == 0 else 2.0, 1.1, 'bars', lit=True, gap=0.2)
            if s == 0:
                xs = [-BW / 2 + BW * i / 3 for i in range(4)]
                for c in xs:
                    T.column(M, c, -0.04, z0, Hh - 0.02, r=0.2)
                M.box(0, -0.02, z0, BW - 0.02, 0.1, 0.32, 't_red_dull')
                for c in (-BW / 3, BW / 3):
                    lattice(M, c, z0 + 0.9, 1.7, 2.2, 'bars')
                M.box(0, 0.9, z0 + 0.02, 2.9, 2.2, 3.4, 't_dark', k='cut')           # the open middle bay
    # the drum: a barrel lying with its heads to the front, on a red stand
    zd = z0 + 1.55
    yd0, yd1 = -BD / 2 + 0.5, -BD / 2 + 1.75
    M.prism(circle(1.0, 18, 0, zd), yd0 + 0.08, yd1 - 0.08, 't_red', k='ins', axis='y', mend='t_red')
    M.prism(circle(0.92, 18, 0, zd), yd0, yd1, 't_cloth_white', k='ins', axis='y', mend='t_cloth_white')
    for yy in (yd0 + 0.12, yd1 - 0.12):
        M.prism(circle(1.04, 18, 0, zd), yy - 0.04, yy + 0.04, 't_gild', k='ins', axis='y')
    for sx in (-1, 1):
        M.box(sx * 0.75, (yd0 + yd1) / 2, z0 - 0.02, 0.16, 0.9, zd - 0.55 - z0, 't_red', k='ins')
    M.box(0, (yd0 + yd1) / 2, zd - 0.75, 1.7, 0.7, 0.16, 't_red', k='ins')
    zp = z0 + Hh
    brackets(M, BW, BD, zp, step=2.4, out=0.5, slope=0.45, hb=0.55)
    T.roof(M, 'xieshan', 0, 0, zp, BW + 3.2, BD + 3.2, 3.1, tile='t_tile_grey', over=1.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bell(M, sx * ((CW + 2.6) / 2 - 0.35), sy * ((CD + 2.6) / 2 - 0.35), zc + 0.1, 0.9)
    # lanterns in the colonnade
    with M.side(CW, CD, 0):
        for c in (-CW / 2 + CW / 5, CW / 2 - CW / 5):
            T.lantern(M, c, 0.06, zc - 0.5 - 0.12, r=0.26)
    # colliders: the base either side of the passage, the hall above
    half = (W - pw) / 2
    for sx in (-1, 1):
        M.collide(sx * (pw / 2 + half / 2), 0, -1.0, half, D, zt + 1.0)
    M.collide(0, 0, hs + pw / 2 - 0.1, pw, D, zt - (hs + pw / 2 - 0.1))
    M.collide(0, 0, zt, 14.4, 9.4, 11.0)


# ================================================================== caravanserai
def caravanserai(M):
    """A walled caravan court 46 m square: battered rammed-earth walls with a
    brick coping and crenels, corner towers with watch pavilions, a gate
    between two towers under a timber gatehouse; inside stables with
    lean-to roofs, mangers and stall boards along the side walls, a
    two-storey galleried lodge against the back wall, a well with a windlass
    under its own roof, stone troughs, a cart and stacked goods on a packed
    earth court with a paved way from the gate."""
    C, t, Hw = 23.0, 1.6, 7.4
    # the court's floor (everything inside stands on it)
    M.box(0, 0, -0.3, 2 * C - 0.4, 2 * C - 0.4, 0.34, 't_earth_light')
    M.box(0, -C / 2 - 0.5, 0.0, 4.6, C - 1.0, 0.06, 't_paving')
    segs = [(-13.75, -C, 18.7, 0.0), (13.75, -C, 18.7, 0.0), (0, C, 2 * C - 3.0, 0.0),
            (-C, 0, 2 * C - 3.0, math.pi / 2), (C, 0, 2 * C - 3.0, math.pi / 2)]
    for x, y, ln, yaw in segs:
        with M.at(x, y, 0, yaw):
            M.box(0, 0, -0.5, ln, t + 0.5, 1.2, 't_stone')
            M.frustum(0, 0, 0.6, ln, t + 0.2, ln, t - 0.3, Hw - 0.6, 't_earth')
            M.box(0, 0, Hw - 0.05, ln, t - 0.1, 0.25, 't_mudbrick')
    # crenels on the outer edge
    b = Batch()
    for x, y, ln, yaw in segs:
        nm = int(ln / 1.6)
        out = (-1 if y < 0 else 1) if yaw == 0 else (-1 if x < 0 else 1)
        for i in range(nm):
            a = -ln / 2 + 0.6 + (ln - 1.2) * i / max(1, nm - 1)
            if yaw == 0:
                b.box(x + a, y + out * (t / 2 - 0.35), Hw + 0.15, 0.8, 0.5, 0.85, 't_mudbrick')
            else:
                b.box(x + out * (t / 2 - 0.35), y + a, Hw + 0.15, 0.5, 0.8, 0.85, 't_mudbrick')
    b.emit(M)
    # corner towers with watch pavilions
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * C, sy * C
            M.box(cx, cy, -0.5, 5.4, 5.4, 1.2, 't_stone')
            M.frustum(cx, cy, 0.6, 5.0, 5.0, 4.5, 4.5, 9.4, 't_earth')
            M.box(cx, cy, 9.95, 4.8, 4.8, 0.3, 't_mudbrick')
            with M.at(cx, cy, 0):
                for px in (-1.7, 1.7):
                    for py in (-1.7, 1.7):
                        T.column(M, px, py, 10.1, 2.5, r=0.15, base=None)
                for s in range(4):
                    with M.side(3.4, 3.4, s):
                        M.box(0, 0, 10.15, 3.5, 0.12, 0.9, 't_red_dull')
                T.roof(M, 'pyramid', 0, 0, 12.55, 5.6, 5.6, 1.7, tile='t_tile_grey', over=1.1, res=0)
                T.lantern(M, 0, 0, 12.55, r=0.22, reach=10.0)
    # the gate: two towers, a passage 5 m wide, a gatehouse over it
    gy = -C
    for sx in (-1, 1):
        M.box(sx * 4.5, gy, -0.5, 4.4, 4.4, 1.2, 't_stone')
        M.frustum(sx * 4.5, gy, 0.6, 4.0, 4.0, 3.8, 3.8, Hw - 0.6, 't_earth')
    M.box(0, gy, 5.1, 5.3, 3.8, Hw - 5.1 + 0.2, 't_earth')                                 # over the passage
    with M.at(0, gy - 2.0, 0):
        for sx in (-1, 1):
            M.box(sx * 2.42, 0.1, 0, 0.3, 0.3, 5.15, 't_red')                             # gate posts
            M.prism([(sx * 2.22, 4.92), (sx * 1.3, 4.92), (sx * 2.22, 4.3)], -0.02, 0.22, 't_green_lac')
        M.box(0, 0.1, 4.9, 5.6, 0.34, 0.4, 't_red')                                      # lintel
        with M.at(0, 0.1, 0):
            T.signboard(M, 0, 5.55, 2.6, 0.9, r=random.Random(21), chars=3, m='t_blue_lac')
    # gate leaves swung open against the passage's inner mouth
    for sx in (-1, 1):
        M.box(sx * 2.45, gy + 3.05, 0.0, 0.16, 2.5, 4.7, 't_red_dull')
        stud = Batch()
        for r_ in range(4):
            for c_ in range(3):
                stud.box(sx * 2.36, gy + 2.25 + c_ * 0.8, 0.8 + r_ * 1.05, 0.04, 0.07, 0.07, 't_gild')
        stud.emit(M)
    # the gatehouse
    GW, GD, Gz = 12.4, 4.6, Hw + 0.2
    M.box(0, gy, Hw - 0.1, GW + 1.0, GD + 0.8, 0.4, 't_stone')
    with M.at(0, gy, 0):
        hall_walls(M, GW, GD, Gz, 3.2, 5, 2, doors=(), windows='bars', wall='t_plaster_ochre', col_r=0.18, win_lo=0.8,
                   lit=True)
        brackets(M, GW, GD, Gz + 3.2, step=1.6, out=0.45, slope=0.45, hb=0.5)
        T.roof(M, 'xieshan', 0, 0, Gz + 3.2, GW + 2.8, GD + 2.8, 2.6, tile='t_tile_grey', over=1.4)
        with M.side(GW, GD, 0):
            for c in (-3.75, 3.75):
                T.wall_lantern(M, c, Gz + 2.5)
    # stables along the side walls (lean-to roofs facing the court)
    for sx in (-1, 1):
        cx = sx * (C - t / 2 + 0.15) - sx * 2.7
        yaw = -sx * math.pi / 2
        T.roof(M, 'shed', cx, -1.0, 3.3, 27.0, 5.8, 1.3, tile='t_tile_dark', yaw=yaw)
        with M.at(cx, -1.0, 0, yaw):
            for i in range(9):
                xx = -13.0 + 26.0 * i / 8
                M.box(xx, -2.55, -0.1, 0.24, 0.24, 3.6, 't_timber_dark')
                if 0 < i < 8:
                    M.box(xx, 0.25, -0.05, 0.1, 4.6, 1.65, 't_timber')                   # stall boards
            M.box(0, -2.55, 3.05, 26.4, 0.26, 0.3, 't_timber_dark')                       # eave beam
            M.box(0, 2.3, -0.05, 25.8, 0.8, 0.95, 't_timber', mt='t_straw')               # manger with fodder
            hay = Batch()
            for i in (1, 4, 6):
                xx = -13.0 + 26.0 * (i + 0.5) / 8
                hay.box(xx, 1.6, -0.05, 1.4, 0.9, 0.75, 't_straw')
            hay.emit(M)
            T.lantern(M, -6.5, -2.55, 3.05, r=0.2)
            T.lantern(M, 6.5, -2.55, 3.05, r=0.2)
    # the lodge against the back wall: two storeys, a gallery, a lean-to roof
    LW, ly0, ly1 = 30.0, 16.8, C - t / 2 + 0.3
    LD = ly1 - ly0
    lc = (ly0 + ly1) / 2
    with M.at(0, lc, 0):
        hall_walls(M, LW, LD, 0.0, 3.3, 8, 1, doors=(0,), windows='bars', wall='t_plaster_white', sides=(0,), win_lo=1.0,
                   win_h=1.3, door_bays=(0, 2, 4, 6), door_w=1.2)
        M.box(0, 0, 3.2, LW, LD, 0.3, 't_timber_dark')
        hall_walls(M, LW, LD, 3.45, 2.9, 8, 1, doors=(), windows='bars', wall='t_plaster_ochre', sides=(0,), lit=True,
                   win_lo=0.7, win_h=1.4)
        with M.side(LW, LD, 0):
            # the gallery: columns, the balcony floor, its railing
            for i in range(9):
                xx = -LW / 2 + LW * i / 8
                T.column(M, xx, -1.9, 0.0, 6.4, r=0.18)
            M.box(0, -1.0, 3.15, LW + 0.3, 2.1, 0.3, 't_timber_dark', mt='t_timber')
            M.box(0, -1.9, 2.85, LW + 0.3, 0.26, 0.34, 't_red')
            T.railing(M, -LW / 2, LW / 2, -1.9, 3.45, h=0.85)
            M.box(0, -1.9, 6.0, LW + 0.3, 0.26, 0.34, 't_red')
            for i in (1, 3, 5, 7):
                T.lantern(M, -LW / 2 + LW * i / 8 + LW / 16, -1.9, 2.9, r=0.2)
        T.roof(M, 'shed', 0, -0.95, 6.3, LW + 1.0, LD + 2.4, 1.0, tile='t_tile_dark')
    # the well: an octagonal curb, a windlass under a little gable roof
    wy = 2.0
    M.lathe(0, wy, [(1.0, -0.1), (1.0, 0.72), (1.12, 0.72), (1.12, 0.86), (0.0, 0.86)], 't_stone', n=8, a0=TAU / 16)
    M.cyl(0, wy, 0.6, 0.75, 0.4, 't_dark', n=8, k='cut', a0=TAU / 16)
    M.cyl(0, wy, 0.4, 0.78, 0.3, 't_water', n=8, k='ins', a0=TAU / 16)
    for sx in (-1, 1):
        M.box(sx * 1.25, wy, -0.05, 0.2, 0.2, 3.35, 't_timber_dark')
    M.prism(circle(0.16, 8, wy, 1.6), -1.3, 1.3, 't_timber', axis='x')
    # tie beam and king post carry the little roof (it floated on the posts alone)
    M.box(0, wy, 2.35, 2.7, 0.18, 0.24, 't_timber_dark')
    M.box(0, wy, 2.5, 0.18, 0.18, 1.05, 't_timber_dark')
    for sy in (-1, 1):
        M.box(0, wy + sy * 0.6, 2.4, 2.9, 0.14, 0.3, 't_timber_dark')     # eave purlins under the plate
        M.box(0, wy + sy * 0.3, 2.45, 0.14, 0.75, 0.14, 't_timber_dark')
    T.roof(M, 'gable', 0, wy, 2.55, 3.4, 2.4, 0.9, tile='t_tile_grey', over=0.6, res=0, ornament='simple')
    # troughs where the old ones stood
    for x in (-7.0, 7.0):
        with M.at(x, 2.0, 0, math.pi / 2):
            M.box(0, 0, -0.1, 5.8, 1.0, 0.85, 't_stone')
            M.box(0, 0, 0.35, 5.4, 0.6, 0.6, 't_dark', k='cut')
            M.box(0, 0, 0.3, 5.45, 0.65, 0.22, 't_water', k='ins')
    # a cart and stacked goods
    with M.at(8.0, -12.0, 0, 0.5):
        M.box(0, 0, 0.75, 2.2, 3.4, 0.18, 't_timber')
        for sx in (-1, 1):
            M.box(sx * 1.05, 0, 0.9, 0.1, 3.4, 0.4, 't_timber')
            M.prism(circle(0.66, 12, 0.0, 0.62), sx * 1.15 - 0.07, sx * 1.15 + 0.07, 't_timber_dark', axis='x')
            M.box(sx * 0.4, -2.75, -0.05, 0.12, 2.8, 0.14, 't_timber')                   # shafts resting on the ground
        M.prism(circle(0.07, 6, 0.0, 0.62), -1.3, 1.3, 't_iron', axis='x')
        M.box(0, 0.4, 0.9, 1.6, 1.4, 0.7, 't_felt')
    g = Batch()
    for (x, y, sx, sy, sz, m) in ((-9.0, -14.0, 1.0, 1.0, 1.0, 't_timber'), (-7.9, -14.1, 0.9, 0.9, 0.8, 't_timber_pale'),
                                  (-10.1, -12.6, 0.8, 0.8, 0.8, 't_timber_pale'), (-14.0, 11.0, 1.2, 0.8, 0.7, 't_cloth_ochre'),
                                  (-12.6, 11.2, 1.0, 0.8, 0.6, 't_cloth_white'), (12.6, 11.0, 1.0, 1.0, 0.9, 't_timber')):
        g.box(x, y, -0.05, sx, sy, sz + 0.05, m)
    g.emit(M)
    M.box(-9.0, -14.0, 0.9, 0.7, 0.7, 0.6, 't_timber_pale')
    # colliders: the old enclosure and gate, the new buildings inside
    M.collide(0, C, -0.5, 46.0, 1.6, 8.4)
    M.collide(-C, 0, -0.5, 1.6, 46.0, 8.4)
    M.collide(C, 0, -0.5, 1.6, 46.0, 8.4)
    for sx in (-1, 1):
        M.collide(sx * 13.75, -C, -0.5, 18.5, 1.6, 8.4)
        M.collide(sx * 4.5, -C, -0.5, 4.0, 4.0, 11.0)
        for sy in (-1, 1):
            M.collide(sx * C, sy * C, -0.5, 5.0, 5.0, 11.0)
        M.collide(sx * 2.45, gy + 3.05, 0, 0.2, 2.5, 4.7)
    M.collide(0, gy, 5.0, 5.0, 4.0, 3.0)
    M.collide(0, lc, 0, LW, LD, 6.5)
    with M.at(0, lc, 0):
        with M.side(LW, LD, 0):
            for i in range(9):
                M.collide(-LW / 2 + LW * i / 8, -1.9, 0, 0.4, 0.4, 6.4)
    for sx in (-1, 1):
        cx = sx * (C - t / 2 + 0.15) - sx * 2.7
        with M.at(cx, -1.0, 0, -sx * math.pi / 2):
            M.collide(0, 2.3, 0, 25.8, 0.8, 0.9)
            for i in range(9):
                xx = -13.0 + 26.0 * i / 8
                M.collide(xx, -2.55, 0, 0.3, 0.3, 3.4)
                if 0 < i < 8:
                    M.collide(xx, 0.25, 0, 0.14, 4.6, 1.6)
        M.collide(sx * 7.0, 2.0, 0, 1.0, 5.8, 0.75)
    M.collide(0, wy, 0, 2.6, 2.6, 2.6)
    M.collide(8.0, -12.0, 0, 2.4, 3.6, 1.4, yaw=0.5)
    M.collide(-9.2, -13.6, 0, 2.6, 2.0, 1.5)


# ================================================================== pavilions
def pavilion_hex(M):
    """A hexagonal garden pavilion: a stone hexagonal terrace with two steps,
    six red columns with a hanging lattice frieze and a bracket band, curved
    'beauty's-rest' benches on five sides, a steep green-glazed pointed roof
    with upswept corners and a gilded finial; a lantern hangs inside."""
    Rc, n = 3.3, 6
    a0 = 0.0
    Rp, ph = 4.5, 0.6
    M.prism(circle(Rp, n, a0=a0), -0.5, ph - 0.1, 't_stone', axis='z')
    M.prism(circle(Rp + 0.1, n, a0=a0), ph - 0.15, ph, 't_stone', axis='z', mt='t_paving')
    ap = Rp * math.cos(math.pi / n)                        # apothem; the front side faces -y
    for i in range(3):
        M.box(0, -ap - 0.3 * (3 - i) / 2 + 0.05, -0.3, 2.4, 0.3 * (3 - i) + 0.1, 0.3 + ph * (i + 1) / 3, 't_stone')
    corners = circle(Rc, n, a0=a0)
    Hc = 3.1
    zc = ph
    for (x, y) in corners:
        T.column(M, x, y, zc, Hc, r=0.17)
    # beams, friezes and benches along the sides
    zb = zc + Hc
    for k in range(n):
        (x0, y0), (x1, y1) = corners[k], corners[(k + 1) % n]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        ln = math.hypot(x1 - x0, y1 - y0)
        yaw = math.atan2(y1 - y0, x1 - x0)
        with M.at(mx, my, 0, yaw):
            M.box(0, 0, zb - 0.55, ln + 0.25, 0.24, 0.32, 't_red')
            M.box(0, 0, zb - 0.25, ln + 0.3, 0.2, 0.33, 't_green_lac')
            M.box(0, 0, zb - 0.86, ln - 0.5, 0.07, 0.33, 't_green_lac')                 # lattice frieze
            for f in (-0.32, 0.0, 0.32):
                M.box(f * ln, 0, zb - 0.9, 0.05, 0.09, 0.38, 't_gild')
            front = abs(my - (-Rc * math.cos(math.pi / n))) < 0.05 and my < 0
            if not front:
                M.box(0, 0.12, zc, ln - 0.45, 0.42, 0.45, 't_timber', mt='t_red_dull')     # bench
                # the curved back rest leaning out
                M.prism([(-0.02, zc + 0.43), (0.05, zc + 0.43), (-0.28, zc + 1.05), (-0.36, zc + 1.02)],
                        -(ln - 0.5) / 2, (ln - 0.5) / 2, 't_red', axis='x')
    T.lantern(M, 0, 0, zb - 0.0, r=0.28, cord=0.5)
    M.cyl(0, 0, zb - 0.6, 0.06, 0.75, 't_timber_dark', n=6)
    # ceiling beams to carry the lantern's post
    for k in range(3):
        (x0, y0), (x1, y1) = corners[k], corners[k + 3]
        yaw = math.atan2(y1 - y0, x1 - x0)
        M.box(0, 0, zb - 0.35 + 0.01 * k, 2 * Rc - 0.1, 0.16, 0.2, 't_red', yaw=yaw)
    poly_roof(M, 0, 0, zb + 0.02, Rc + 1.55, n, 3.4, 1.55, tile='t_tile_green', a0=a0)
    # colliders: the terrace as three crossed boxes, its steps, columns, benches
    for k in range(3):
        a = a0 + k * math.pi / 3
        M.collide(0, 0, -0.5, Rp, 2 * ap, ph + 0.5, yaw=a)
    for i in range(3):
        d = 0.3 * (3 - i)
        M.collide(0, -ap - d / 2, 0, 2.4, d, ph * (i + 1) / 3)
    for (x, y) in corners:
        M.collide(x, y, ph, 0.45, 0.45, Hc)
    for k in range(n):
        (x0, y0), (x1, y1) = corners[k], corners[(k + 1) % n]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        if my < -2.0:
            continue
        ln = math.hypot(x1 - x0, y1 - y0)
        with M.at(mx, my, 0, math.atan2(y1 - y0, x1 - x0)):
            M.collide(0, 0.05, ph, ln - 0.45, 0.55, 0.9)


def pavilion_square(M):
    """A square double-eaved pavilion: four red columns on a stone terrace,
    railings with seats on three sides, a lower blue-glazed eave, a short
    lattice-walled upper storey and a pyramid roof with a gilded finial; a
    stone table with four drum stools inside."""
    P, ph = 7.6, 0.6
    T.platform(M, 0, 0, P, P, ph, 't_stone', top='t_paving', steps=((0, 0.0, 2.4),))
    c, Hc = 2.75, 3.2
    for sx in (-1, 1):
        for sy in (-1, 1):
            T.column(M, sx * c, sy * c, ph, Hc, r=0.19)
    for s in range(4):
        with M.side(2 * c, 2 * c, s):
            M.box(0, 0, ph + Hc - 0.6, 2 * c + 0.3, 0.24, 0.32, 't_red')
            M.box(0, 0, ph + Hc - 0.9, 2 * c - 0.9, 0.07, 0.28, 't_green_lac')
            if s != 0:
                M.box(0, 0.12, ph, 2 * c - 0.5, 0.42, 0.45, 't_timber', mt='t_red_dull')
                M.prism([(-0.02, ph + 0.43), (0.05, ph + 0.43), (-0.28, ph + 1.05), (-0.36, ph + 1.02)],
                        -c + 0.25, c - 0.25, 't_red', axis='x')
    brackets(M, 2 * c, 2 * c, ph + Hc + 0.02, step=1.4, out=0.45, slope=0.45, hb=0.5)
    info = T.roof(M, 'skirt', 0, 0, ph + Hc + 0.02, 2 * c + 2.6, 2 * c + 2.6, 1.6, tile='t_tile_blue', over=1.3, u_top=0.52)
    cw, cd, cz = info['cap']
    ub = min(cw, 3.6) - 0.3
    zu = cz - 0.1
    M.box(0, 0, zu, ub, ub, 1.25, 't_red_dull')
    for s in range(4):
        with M.side(ub, ub, s):
            lattice(M, 0, zu + 0.3, ub - 0.9, 0.7, 'bars', depth=0.12, sill=False, gap=0.24)
            for xx in (-ub / 2, ub / 2) if s % 2 == 0 else ():
                M.box(xx, -0.02, zu, 0.2, 0.1, 1.25, 't_red')
    brackets(M, ub, ub, zu + 1.25, step=1.6, out=0.4, slope=0.45, hb=0.45, corners=True)
    T.roof(M, 'pyramid', 0, 0, zu + 1.25, ub + 2.2, ub + 2.2, 2.2, tile='t_tile_blue', over=1.1, orn_m='t_gild')
    # table and stools
    M.lathe(0, 0, [(0.45, 0), (0.25, 0.15), (0.22, 0.55), (0.6, 0.62), (0.62, 0.78), (0.0, 0.78)], 't_marble', n=10,
            z=ph - 0.02)
    for a in range(4):
        x, y = 1.05 * math.cos(a * TAU / 4 + TAU / 8), 1.05 * math.sin(a * TAU / 4 + TAU / 8)
        M.lathe(x, y, [(0.2, 0), (0.26, 0.22), (0.2, 0.45), (0.0, 0.45)], 't_marble', n=8, z=ph - 0.02)
    for sx in (-1, 1):
        with M.side(2 * c, 2 * c, 0):
            T.lantern(M, sx * 1.4, 0.0, ph + Hc - 0.6, r=0.22)
    # colliders
    M.collide(0, 0, -0.5, P, P, ph + 0.5)
    nst = max(1, int(round(ph / 0.17)))
    step_colliders(M, 0, 0, 2.4, ph, nst, side_y=-P / 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            M.collide(sx * c, sy * c, ph, 0.45, 0.45, Hc)
    for s in (1, 2, 3):
        with M.side(2 * c, 2 * c, s):
            M.collide(0, 0.1, ph, 2 * c - 0.45, 0.55, 0.9)
    M.collide(0, 0, ph, 1.3, 1.3, 0.8)


# ================================================================== paifang
def paifang(M, posts, heights, plaque=True, tile='t_tile_green'):
    """A timber ceremonial archway: red posts on stone plinths clasped by
    drum stones, lintels with painted panels and gilded plaques, a bracket
    band and its own upswept roof over every bay (the middle one highest),
    open passages through every bay.  posts: x of each post; heights[i]:
    the plate height of bay i."""
    nb = len(posts) - 1
    mid = nb // 2
    pz = []
    for j, x in enumerate(posts):
        hb = max(heights[max(0, j - 1)], heights[min(nb - 1, j)])
        pz.append(hb)
        M.box(x, 0, -0.4, 0.95, 1.2, 0.85, 't_stone_grey')                                # plinth
        M.box(x, 0, 0.4, 0.8, 1.0, 0.12, 't_stone')
        for sy in (-1, 1):                                                                # clasping drum stones
            M.box(x, sy * 0.68, -0.3, 0.6, 0.9, 1.0, 't_stone')
            M.prism(circle(0.42, 12, sy * 0.72, 1.05), x - 0.26, x + 0.26, 't_stone', axis='x')
        M.box(x, 0, 0.45, 0.52, 0.52, hb - 0.3, 't_red')                                  # post
    for i in range(nb):
        x0, x1 = posts[i], posts[i + 1]
        cx, ln = (x0 + x1) / 2, x1 - x0
        zp = heights[i]
        big = i == mid
        zl = zp - (2.6 if big else 2.1)
        M.box(cx, 0, zl, ln + 0.1, 0.46, 0.45, 't_red')                                    # lower lintel
        M.box(cx, 0, zl + 0.4, ln - 0.5, 0.22, (1.1 if big else 0.8) + 0.1, 't_blue_lac')  # panel
        M.box(cx, 0, zl + 0.45 + (1.1 if big else 0.8), ln + 0.1, 0.42, 0.36, 't_red')      # upper lintel
        for sy in (-1, 1):
            M.box(cx, sy * 0.24, zl + 0.1, ln - 0.6, 0.04, 0.22, 't_gild')                 # gilt band
        # hanging cloud brackets (queti) under the lintel at both posts
        for sx in (-1, 1):
            xp = (x0 if sx < 0 else x1) - sx * 0.2
            M.prism([(xp, zl + 0.02), (xp - sx * 0.9, zl + 0.02), (xp - sx * 0.25, zl - 0.45), (xp, zl - 0.6)],
                    -0.08, 0.08, 't_green_lac')
        with M.at(cx, 0, 0):
            for s in (0, 2):
                with M.side(ln, 0.22, s):
                    if big and plaque:
                        T.signboard(M, 0, zl + 0.5, min(2.4, ln - 1.4), 0.75, r=random.Random(7 + int(cx)),
                                    chars=3, m='t_blue_lac', frame='t_gild')
                    else:
                        for f in (-0.25, 0.25):
                            M.box(f * ln, -0.02, zl + 0.6, ln * 0.3, 0.06, 0.5, 't_green_lac')
                            M.box(f * ln, -0.05, zl + 0.75, ln * 0.18, 0.06, 0.2, 't_gild')
        # the roof over the bay on its bracket block
        bw = ln + (0.5 if big else 0.2)
        bd = 0.7
        zb = zl + 0.45 + (1.1 if big else 0.8) + 0.36
        M.box(cx, 0, zb - 0.05, bw - 0.3, bd, zp - zb + 0.08, 't_red')
        with M.at(cx, 0, 0):
            brackets(M, bw - 0.3, bd, zp, step=0.9, out=0.42, slope=0.4, hb=min(0.55, zp - zb - 0.05), sides=(0, 2),
                           corners=False, beam='t_green_lac')
            over = 0.95
            # side roofs lean away from the middle so they do not hide its tablet
            shift = 0.0 if big else math.copysign(0.35, cx)
            T.roof(M, 'hip' if not big else 'xieshan', shift, 0, zp, bw - 0.3 + 2 * over - (0 if big else 0.4),
                   bd + 2 * over + 0.3, 1.5 if big else 1.15, tile=tile, over=over, res=0 if not big else 1)
    for j, x in enumerate(posts):
        M.collide(x, 0, 0, 1.0, 2.6, pz[j])


def paifang_3(M):
    paifang(M, [-6.0, -2.0, 2.0, 6.0], [5.6, 7.0, 5.6])


def paifang_5(M):
    paifang(M, [-10.4, -6.6, -2.5, 2.5, 6.6, 10.4], [5.0, 5.9, 7.4, 5.9, 5.0])


# ================================================================== plaza
POOL = (0.0, -10.2, 6.8, 8.8)        # centre x, y (Blender) and inner size of the reflecting pool
POOL_RIM = 0.55                      # top of the rim above the paving
POOL_WATER = 0.43                    # the water's surface (game draws it)


def stone_lantern(M, x, y):
    """A Tang stone lantern: octagonal foot, shaft, lotus, a lamp chamber
    with glowing paper between four posts, a flared cap and a jewel."""
    M.lathe(x, y, [(0.55, 0), (0.55, 0.2), (0.4, 0.3), (0.4, 0.38)], 't_stone_grey', n=8, a0=TAU / 16)
    M.lathe(x, y, [(0.16, 0), (0.14, 1.25)], 't_stone', n=8, z=0.35, a0=TAU / 16)
    M.lathe(x, y, [(0.18, 0), (0.42, 0.18), (0.45, 0.3)], 't_stone', n=8, z=1.55, a0=TAU / 16)
    M.cyl(x, y, 1.8, 0.24, 0.6, 't_paper_lit', n=8, a0=TAU / 16)
    for a in range(4):
        px, py = x + 0.3 * math.cos(TAU * a / 4 + TAU / 8), y + 0.3 * math.sin(TAU * a / 4 + TAU / 8)
        M.box(px, py, 1.8, 0.12, 0.12, 0.62, 't_stone')
    M.lathe(x, y, [(0.42, 0), (0.62, 0.08), (0.58, 0.18), (0.22, 0.42), (0.12, 0.5)], 't_stone_grey', n=8, z=2.38,
            a0=TAU / 16)
    M.lathe(x, y, [(0.1, -0.05), (0.14, 0.1), (0.0, 0.32)], 't_stone_grey', n=8, z=2.86)
    M.light(x, y, 2.1, (1.0, 0.7, 0.4), 9.0)


def ding(M, z, s=1.3):
    """An original bronze tripod cauldron: a deep round body with raised
    bands and bosses, three hoofed legs, two upright loop handles."""
    zb = z + 0.95 * s                   # the body's foot
    prof = [(0.0, 0.0), (0.75 * s, 0.05 * s), (1.05 * s, 0.3 * s), (1.15 * s, 0.75 * s), (1.2 * s, 1.15 * s),
            (1.3 * s, 1.22 * s), (1.3 * s, 1.32 * s), (1.16 * s, 1.32 * s), (1.08 * s, 1.0 * s), (0.0, 1.0 * s)]
    M.lathe(0, 0, prof, 't_bronze', n=20, z=zb)
    for zz, rr in ((0.55, 1.13), (0.9, 1.19)):
        M.lathe(0, 0, [(rr * s, 0), (rr * s + 0.05, 0.04), (rr * s + 0.05, 0.12), (rr * s, 0.16)], 'verdigris', n=20,
                z=zb + zz * s - 0.08)
    for a in range(8):
        aa = TAU * a / 8 + TAU / 16
        r = 1.15 * s
        M.box(r * math.cos(aa), r * math.sin(aa), zb + 0.68 * s, 0.2 * s, 0.2 * s, 0.22 * s, 't_bronze', yaw=aa)
    for a in range(3):
        aa = TAU * a / 3 - math.pi / 2
        lx, ly = 0.72 * s * math.cos(aa), 0.72 * s * math.sin(aa)
        M.lathe(lx, ly, [(0.2 * s, 0), (0.24 * s, 0.12 * s), (0.13 * s, 0.3 * s), (0.15 * s, 0.75 * s),
                         (0.22 * s, 0.98 * s), (0.18 * s, 1.15 * s)], 't_bronze', n=8, z=z)
    for sx in (-1, 1):
        with M.at(sx * 1.22 * s, 0, zb + 1.2 * s):
            M.prism(arch_ring(0.32 * s, 0.25 * s, 0.13 * s, 8), -0.08 * s, 0.08 * s, 't_bronze', axis='x')
    # a glowing ember bed in the bowl (seen from above) -- kept low so it reads as embers
    M.lathe(0, 0, [(1.05 * s, 0), (1.05 * s, 0.08), (0.0, 0.14)], 't_fire', n=16, z=zb + 0.96 * s)
    M.light(0, 0, zb + 1.6 * s, (1.0, 0.55, 0.25), 12.0)
    return zb + 1.32 * s


def xumizuo(M, w, z=0.0):
    """A carved Sumeru plinth w square: a stepped foot, a lotus moulding, a
    waisted middle framed into panels, an inverted lotus and a top slab."""
    M.box(0, 0, z - 0.3, w + 0.4, w + 0.4, 0.55, 't_stone_grey')
    M.box(0, 0, z + 0.22, w + 0.1, w + 0.1, 0.23, 't_stone_grey')
    M.frustum(0, 0, z + 0.44, w + 0.1, w + 0.1, w - 0.5, w - 0.5, 0.2, 't_marble')
    M.box(0, 0, z + 0.62, w - 0.7, w - 0.7, 0.7, 't_marble')
    for s in range(4):
        with M.side(w - 0.7, w - 0.7, s):
            ln = w - 0.7
            for c in (-ln / 2 + 0.12, -ln / 6, ln / 6, ln / 2 - 0.12):
                M.box(c, -0.03, z + 0.62, 0.2, 0.12, 0.7, 't_stone')
            for c in (-ln / 3, 0.0, ln / 3):
                M.box(c, -0.02, z + 0.78, ln / 3 - 0.55, 0.08, 0.38, 't_stone_grey')        # carved panel
                M.box(c, -0.06, z + 0.9, 0.22, 0.08, 0.14, 't_gild')                       # its boss
    M.frustum(0, 0, z + 1.3, w - 0.5, w - 0.5, w + 0.1, w + 0.1, 0.2, 't_marble')
    M.box(0, 0, z + 1.48, w + 0.2, w + 0.2, 0.2, 't_stone_grey')
    return z + 1.68


def plaza(M):
    """The central plaza: fine stone paving 41 m square with paved avenues
    out through the four archways, banded borders with inlaid diamonds, an
    octagonal medallion round a carved plinth carrying a bronze tripod
    cauldron, four stone lanterns, and a raised reflecting-pool basin with
    a dark floor towards the south (the game draws the water)."""
    S, AW, AL = 41.0, 8.0, 36.0
    top = 0.08
    M.box(0, 0, -0.5, S, S, 0.5 + top, 't_paving')
    for a in (0.0, math.pi / 2):
        for sg in (-1, 1):
            with M.at(0, 0, 0, a):
                M.box(sg * (S / 2 + (AL - S / 2) / 2 - 0.3), 0, -0.5, AL - S / 2 + 0.6, AW, 0.5 + top, 't_paving')
    # borders: a kerb round the square (open at the avenues), a marble band, a band of diamonds
    b = Batch()
    for s in range(4):
        fr = side_frame(S, S, s)
        for sg in (-1, 1):
            a, c = sg * (AW / 2 + 0.05), sg * (S / 2 if s % 2 == 0 else S / 2 - 0.61)
            gx, gy = to_global(fr, (a + c) / 2, 0.3)
            b.box(gx, gy, top - 0.03, abs(c - a), 0.6, 0.1, 't_stone_grey', yaw=fr[2])
    for a in (0.0, math.pi / 2):
        for sg in (-1, 1):
            for sy in (-1, 1):
                ln = AL - S / 2
                x0 = sg * (S / 2 + ln / 2 - 0.3)
                gx, gy = (x0, sy * (AW / 2 - 0.3)) if a == 0 else (sy * (AW / 2 - 0.3), x0)
                b.box(gx, gy, top - 0.03, ln - 0.6 if a == 0 else 0.6, 0.6 if a == 0 else ln - 0.6, 0.1, 't_stone_grey')
    b.emit(M)
    inset1, inset2 = 1.6, 2.6
    for inset, wd, m in ((inset1, 0.45, 't_marble'), (inset2 + 0.9, 0.3, 't_marble')):
        hw = S / 2 - inset
        for s in range(4):
            with M.side(2 * hw, 2 * hw, s):
                M.box(0, 0, top - 0.02 + (0.004 if s % 2 else 0.0), 2 * hw + wd, wd, 0.045, m)
    dm = Batch()
    hw = S / 2 - inset2 - 0.3
    for s in range(4):
        fr = side_frame(2 * hw, 2 * hw, s)
        k = 24
        for i in range(k + 1):
            xx = -hw + 2 * hw * i / k
            if s % 2 == 1 and i in (0, k):
                continue
            gx, gy = to_global(fr, xx, 0.0)
            dm.box(gx, gy, top - 0.02, 0.5, 0.5, 0.05, 't_brick_grey', yaw=math.pi / 4)
    dm.emit(M)
    # the medallion: octagonal rings and spokes round the monument
    R1, R2 = 5.2, 4.6
    o1 = circle(R1, 8, a0=TAU / 16)
    i1 = circle(R1 - 0.45, 8, a0=TAU / 16)
    for k in range(8):
        quad = [o1[k], o1[(k + 1) % 8], i1[(k + 1) % 8], i1[k]]
        M.prism(quad, top - 0.02, top + 0.025, 't_marble', axis='z')
    M.prism(circle(R2, 8, a0=TAU / 16), top - 0.02, top + 0.015, 't_stone_grey', axis='z')
    sp = Batch()
    for k in range(8):
        aa = TAU * k / 8
        r = (R2 + R1 - 0.45) / 2
        sp.box(r * math.cos(aa), r * math.sin(aa), top - 0.02, 0.5, 0.5, 0.04, 't_brick_grey', yaw=aa + math.pi / 4)
    sp.emit(M)
    # the monument
    pw = 4.4
    zt = xumizuo(M, pw, top)
    zr = ding(M, zt - 0.02)
    # stone lanterns on the medallion's diagonals
    for sx in (-1, 1):
        for sy in (-1, 1):
            stone_lantern(M, sx * 3.25, sy * 3.25)
    # the reflecting pool: a raised stone basin, a marble rim, a dark floor
    px, py, iw, idp = POOL
    rim = 0.45
    with M.at(px, py, 0):
        M.box(0, 0, top - 0.02, iw + 2 * rim, idp + 2 * rim, POOL_RIM - top + 0.02, 't_stone')
        M.box(0, 0, POOL_RIM - 0.06, iw + 2 * rim + 0.14, idp + 2 * rim + 0.14, 0.12, 't_marble')
        M.box(0, 0, 0.14, iw, idp, 1.0, 't_stone', k='cut')
        M.box(0, 0, 0.1, iw + 0.04, idp + 0.04, 0.08, 't_dark', k='ins')
        # carved corner posts with lotus caps, and low spouts at the far end
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = sx * (iw / 2 + rim / 2), sy * (idp / 2 + rim / 2)
                M.box(cx, cy, POOL_RIM - 0.08, 0.62, 0.62, 0.3, 't_marble')
                M.lathe(cx, cy, [(0.22, 0), (0.28, 0.1), (0.12, 0.28), (0.0, 0.38)], 't_marble', n=8, z=POOL_RIM + 0.2)
    # colliders: the plinth, the pool, the lanterns
    M.collide(0, 0, 0, pw + 0.4, pw + 0.4, zr)
    with M.at(px, py, 0):
        M.collide(0, 0, 0, iw + 2 * rim + 0.14, idp + 2 * rim + 0.14, POOL_RIM + 0.1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            M.collide(sx * 3.25, sy * 3.25, 0, 0.9, 0.9, 3.1)


plaza.ao = 1024
caravanserai.ao = 1024

BUILDERS = {
    'pagoda_0': pagoda_brick,
    'pagoda_1': pagoda_timber,
    'drum_tower': drum_tower,
    'caravanserai': caravanserai,
    'pavilion_0': pavilion_hex,
    'pavilion_1': pavilion_square,
    'paifang_0': paifang_3,
    'paifang_1': paifang_5,
    'plaza': plaza,
}
