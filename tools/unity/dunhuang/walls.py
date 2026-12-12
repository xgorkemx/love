"""Dunhuang's city wall: curtain segments, wall towers and the four gates.

Original designs in a Tang / Hexi-corridor manner: a battered rammed-earth
wall on a grey brick plinth, a brick band at the wall walk and a crenellated
brick parapet; brick-faced towers and gate platforms carrying timber
pavilions (red columns, bracket sets, sweeping tiled roofs with owl-tail
ridge ends); gates with the trapezoidal timber-framed passage of the period.

Model frame (citylib): x along the wall, -y the field side (outwards), +y the
city side, z up, the wall's centre line on y = 0.  In the game (Godot axes)
-y becomes +z, so a placement turns the model so its +z points out of town.

    wall_0  20 m curtain, plain             wtower_0  bastion with a watch pavilion
    wall_1  20 m curtain with a ramp        wtower_1  corner tower, cross-ridged roof
    wall_2  20 m curtain with a guard hut   wtower_2  gate-flank tower, two storeys
    wall_3  10 m curtain (to the corners)   gate_0 / gate_1  city gates (passage 6.2 m clear)

`python3 walls.py place` writes extras_walls.json (placements round the old
wall line, |x|, |z| = 130, gates on the axes).
"""
import math, os, sys, json, random
from contextlib import contextmanager

HERE = os.path.dirname(os.path.abspath(__file__))
TAU = 2 * math.pi

if __name__ != '__main__':
    import bpy, bmesh
    import tang as T
    import citylib as L

# ------------------------------------------------------------------ batching
@contextmanager
def batch(M):
    """Parts made inside are handed to the solver as one operand per kind
    (add / cut / ins).  They must not overlap each other (they may overlap
    everything else): rows of merlons, bars, studs, columns."""
    n0 = {k: len(v) for k, v in M.parts.items()}
    yield
    for k, v in M.parts.items():
        new = v[n0[k]:]
        if len(new) < 2:
            continue
        bm = bmesh.new()
        for o in new:
            bm.from_mesh(o.data)
        me = new[0].data
        bm.to_mesh(me)
        bm.free()
        for o in new[1:]:
            d = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(d)
        del v[n0[k] + 1:]


# ------------------------------------------------------------------ small parts
def columns(M, pts, z, h, r=0.24, m='t_red', base='t_stone', n=12):
    """Round columns (slight entasis) on octagonal stone bases; tops at z + h."""
    with batch(M):
        for x, y in pts:
            M.lathe(x, y, [(r * 1.8, 0), (r * 1.8, 0.12), (r * 1.35, 0.26)], base, n=8, z=z - 0.08, a0=TAU / 16)
    with batch(M):
        for x, y in pts:
            M.lathe(x, y, [(r, 0), (r * 1.02, h * 0.35), (r * 0.9, h - 0.05)], m, n=n, z=z + 0.1)


def brackets(M, W, D, z, slope, out=0.95, step=1.7, xs=None, ys=None, m='t_red_dull', blk='t_timber_dark',
             beam='t_red_dull', corners=True):
    """Bracket sets round a W x D block whose walls rise to the plate z, under
    an eave whose underside falls `slope` per metre outwards.  Each set: a
    bearing block, two cross arms, a stepped lever reaching out to a
    continuous eave purlin, a cross arm under it.  xs / ys: column positions
    along the long / short sides (sets stand on them and midway between);
    corner sets run out on the diagonal.  Returns the architrave's foot."""
    z_eo = z - slope * out
    zb = z_eo - 0.95
    for s in range(4):
        ln = M.side_len(W, D, s)
        cols = (xs if s % 2 == 0 else ys)
        if cols:
            cs = sorted(cols)
            pos = []
            for i in range(len(cs) - 1):
                pos += [cs[i], (cs[i] + cs[i + 1]) / 2]
            pos.append(cs[-1])
        else:
            nb = max(1, int(round(ln / step)))
            pos = [-ln / 2 + ln * i / nb for i in range(nb + 1)]
        pos = [p for p in pos if abs(p) < ln / 2 - 0.85]
        with M.side(W, D, s):
            M.box(0, 0.0, zb - 0.34, ln + 0.36, 0.34, 0.36, beam)                 # architrave
            M.box(0, -out - 0.02, zb + 0.6, ln + 2 * out + 0.3, 0.26, z_eo + 0.08 - (zb + 0.6), m)   # eave purlin
            with batch(M):
                for c in pos:
                    M.box(c, -0.1, zb - 0.03, 0.44, 0.44, 0.25, blk)
            with batch(M):
                for c in pos:
                    M.box(c, -0.14, zb + 0.2, 1.1, 0.2, 0.2, m)
            with batch(M):
                for c in pos:
                    M.box(c, -0.14, zb + 0.41, 1.5, 0.2, 0.19, m)
            with batch(M):
                for c in pos:
                    M.prism([(0.22, zb + 0.18), (-0.5 * out, zb + 0.18), (-0.5 * out, zb + 0.4), (-out - 0.06, zb + 0.4),
                             (-out - 0.06, z_eo + 0.05), (0.22, z + 0.07 + slope * 0.22)], c - 0.11, c + 0.11, m, axis='x')
            with batch(M):
                for c in pos:
                    M.box(c, -out + 0.07, zb + 0.4, 1.25, 0.22, 0.24, blk)
    if corners:
        oc = out * 1.38
        with batch(M):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    with M.at(sx * W / 2, sy * D / 2, 0, math.atan2(sx, -sy)):
                        M.prism([(0.4, zb + 0.15), (-0.5 * oc, zb + 0.15), (-0.5 * oc, zb + 0.4), (-oc, zb + 0.4),
                                 (-oc, z_eo + 0.12), (0.4, z + 0.1)], -0.13, 0.13, m, axis='x')
        with batch(M):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    M.box(sx * W / 2, sy * D / 2, zb - 0.05, 0.5, 0.5, 0.27, blk)
    return zb - 0.34


def facade(M, ln, z0, h, xs, kinds, frame='t_red_dull', leaf='t_red', paper='t_paper', lit=False):
    """Openings between the columns at xs of a wall (in a wall frame), one
    kind per bay: 'door', 'win', 'tall' (a high bar window) or None."""
    bays = []
    for i, k in enumerate(kinds):
        if not k:
            continue
        a, b = xs[i], xs[i + 1]
        c, bw = (a + b) / 2, b - a
        if k == 'door':
            w, hh, zs = bw - 1.0, min(h - 0.7, 3.4), z0 + 0.02
        elif k == 'tall':
            w, hh, zs = bw - 0.9, min(2.2, h * 0.5), z0 + h * 0.3
        else:
            w, hh, zs = bw - 0.9, min(1.5, h * 0.36), z0 + h * 0.4
        bays.append((k, c, w, hh, zs))
    if not bays:
        return
    dep = 0.24
    with batch(M):                                               # recesses
        for k, c, w, hh, zs in bays:
            M.box(c, (dep - 0.3) / 2, zs, w, dep + 0.3, hh, 't_dark', k='cut')
    with batch(M):                                               # leaves / paper at the back
        for k, c, w, hh, zs in bays:
            M.box(c, dep + 0.03, zs - 0.03, w + 0.06, 0.1, hh + 0.06, leaf if k == 'door' else ('t_paper_lit' if lit else paper),
                  k='ins')
    with batch(M):                                               # posts
        for k, c, w, hh, zs in bays:
            for s in (-1, 1):
                M.box(c + s * (w / 2 + 0.06), -0.04, zs - (0.0 if k == 'door' else 0.12), 0.12, 0.16,
                      hh + (0.12 if k == 'door' else 0.24), frame)
    with batch(M):                                               # lintels and sills
        for k, c, w, hh, zs in bays:
            M.box(c, -0.05, zs + hh, w + 0.36, 0.18, 0.13, frame)
            if k != 'door':
                M.box(c, -0.06, zs - 0.16, w + 0.36, 0.2, 0.14, frame)
    with batch(M):                                               # bars, studs
        for k, c, w, hh, zs in bays:
            if k == 'door':
                for s in (-1, 1):
                    for row in range(5):
                        for j in range(3):
                            M.box(c + s * w / 4 + (j - 1) * w * 0.13, dep - 0.02, zs + hh * (row + 1) / 6, 0.07, 0.06, 0.07,
                                  't_gild', k='ins')
            else:
                nb = max(3, int(w / 0.16))
                for i in range(nb):
                    M.box(c - w / 2 + w * (i + 0.5) / nb, dep * 0.45, zs - 0.03, 0.055, 0.055, hh + 0.06, frame, k='ins')


def rail(M, loop, z, h=0.95, m='t_red', panel='t_red_dull', step=1.3, closed=True, post=0.13):
    """A balustrade round a polygon (list of (x, y)), standing on z: posts,
    a top rail, a middle and a foot rail, panels between them."""
    n = len(loop)
    edges = [(loop[i], loop[(i + 1) % n]) for i in range(n if closed else n - 1)]
    posts = []
    for a, b in edges:
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(round(ln / step)))
        for i in range(k + (0 if closed else 1)):
            posts.append((a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k))
    if not closed:
        posts = list(dict.fromkeys(posts))
    with batch(M):
        for x, y in posts:
            M.box(x, y, z - 0.05, post, post, h + 0.2, m)
    for a, b in edges:
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        M.box(cx, cy, z + h - 0.06, ln + 0.16, post * 0.85, 0.09, m, yaw=yaw)
        M.box(cx, cy, z + h * 0.52, ln, post * 0.6, 0.07, m, yaw=yaw)
        M.box(cx, cy, z - 0.02, ln, post * 0.75, 0.12, m, yaw=yaw)
    with batch(M):                                               # panels
        for a, b in edges:
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(1, int(round(ln / step)))
            yaw = math.atan2(b[1] - a[1], b[0] - a[0])
            for i in range(k):
                t = (i + 0.5) / k
                M.box(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z + 0.08, ln / k - post - 0.04, 0.04,
                      h * 0.52 - 0.08, panel, yaw=yaw)


def crenels(M, x0, x1, y, z, t=0.62, solid=1.05, mh=0.95, w=1.45, gap=0.55, m='t_brick_grey', cap='t_brick_grey',
            loops=True):
    """A crenellated brick parapet along x (outer face at y - t/2): a solid
    breast-work, merlons with a coping and a loophole each."""
    ln = x1 - x0
    M.box((x0 + x1) / 2, y, z - 0.05, ln, t, solid + 0.05, m)
    n = max(1, int((ln + gap) / (w + gap)))
    stp = (ln - n * w) / max(n - 1, 1) if n > 1 else 0
    cs = [x0 + w / 2 + i * (w + stp) for i in range(n)] if n > 1 else [(x0 + x1) / 2]
    zt = z + solid
    with batch(M):
        for c in cs:
            M.box(c, y, zt - 0.04, w, t, mh + 0.04, m)
    with batch(M):
        for c in cs:
            M.box(c, y, zt + mh - 0.03, w + 0.1, t + 0.1, 0.12, cap)
    if loops:
        with batch(M):
            for c in cs:
                M.box(c, y, zt + 0.3, 0.16, t + 0.4, 0.34, 't_dark', k='cut')
    return zt + mh + 0.09


def flag(M, x, y, z, h=5.0, cloth='t_cloth_red', yaw=0.0, w=1.1, fh=2.2):
    """A banner pole standing on z: a long upright banner with tails, gilt tip."""
    M.cyl(x, y, z - 0.4, 0.065, h + 0.4, 't_timber_dark', n=6)
    M.lathe(x, y, [(0.0, -0.05), (0.1, 0.1), (0.05, 0.28), (0.0, 0.6)], 't_gild', n=6, z=z + h - 0.06)
    with M.at(x, y, z, yaw):
        M.box(w / 2 + 0.03, 0, h - 0.32, w + 0.12, 0.08, 0.1, 't_timber_dark')
        M.box(w / 2 + 0.03, 0, h - 0.3 - fh, w, 0.035, fh + 0.02, cloth)
        for i in range(3):
            M.box(0.2 + i * (w - 0.3) / 2, 0, h - 0.3 - fh - 0.55, 0.16, 0.03, 0.57, cloth)


def plinth_frustum(M, W, D, H, body, plinth='t_stone_grey', batter=0.05, band='t_brick_grey', back=None):
    """A battered podium W x D at the foot (running 0.6 m into the ground),
    H high above ground: a stone plinth, the body, a brick band at the top
    whose upper face is the floor.  back = y of a vertical back face (the
    batter then only on the other three sides).  Returns the floor z."""
    hh = H + 0.6 - 0.45
    k = batter * hh
    if back is None:
        M.frustum(0, 0, -0.6, W, D, W - 2 * k, D - 2 * k, hh + 0.02, body)
        M.frustum(0, 0, -0.6, W + 0.3, D + 0.3, W + 0.3 - 2 * batter * 2.0, D + 0.3 - 2 * batter * 2.0, 2.0, plinth, mt=plinth)
        M.box(0, 0, H - 0.45, W - 2 * k + 0.4, D - 2 * k + 0.4, 0.45, band)
    else:
        y0 = back - D / 2
        M.frustum(0, y0, -0.6, W, D, W - 2 * k, D - k, hh + 0.02, body, oy=k / 2)
        M.frustum(0, y0, -0.6, W + 0.3, D + 0.15, W + 0.3 - 0.2, D + 0.05, 2.0, plinth, mt=plinth, oy=0.05)
        M.box(0, y0 + k / 2 + 0.1, H - 0.45, W - 2 * k + 0.4, D - k + 0.2, 0.45, band)
    return H


def bar_house(M, W, D, z, h, xs, ys, front, back, sides, wall='t_plaster_white', r=0.22, lit=False, dado='t_red_dull'):
    """A plastered body W x D on z (walls up to z + h) with columns at the
    grid xs / ys on its faces and openings per bay (lists of kinds)."""
    M.box(0, 0, z - 0.05, W, D, h + 0.12, wall)
    M.box(0, 0, z - 0.05, W + 0.06, D + 0.06, 0.55, dado)
    pts = [(x, sy * D / 2) for x in xs for sy in (-1, 1)] + [(sx * W / 2, y) for y in ys[1:-1] for sx in (-1, 1)]
    columns(M, pts, z, h, r=r)
    for s, kinds in ((0, front), (2, back), (1, sides), (3, sides)):
        with M.side(W, D, s):
            cs = xs if s % 2 == 0 else ys
            cs = [-c for c in reversed(cs)] if s >= 2 else cs
            facade(M, M.side_len(W, D, s), z + 0.5, h - 0.5, cs, kinds, lit=lit)


def grid(n, bay):
    return [-n * bay / 2 + bay * i for i in range(n + 1)]


# ------------------------------------------------------------------ curtain wall
WB, WT = 9.1, 7.2               # wall thickness at the foot (z = -0.6) and at the top of the earth (z = 9.4)
WALK = 9.75                     # the wall walk


def wall_half(z):
    return WB / 2 - (WB - WT) / 2 * (z + 0.6) / 10.0


def curtain(M, ln, v):
    """A curtain ln long: battered rammed earth on a brick plinth, putlog
    holes from the shuttering, a brick band at the walk, a crenellated
    parapet outside, a breast-wall inside, drains down the city face."""
    r = random.Random(40 + v)
    M.frustum(0, 0, -0.6, ln, WB, ln, WT, 10.0, 't_earth')
    M.frustum(0, 0, -0.6, ln, WB + 0.5, ln, WB + 0.1, 2.0, 't_brick_grey', mt='t_stone_grey')
    M.box(0, 0, 9.3, ln, WT + 0.4, WALK - 9.3, 't_brick_grey')
    # putlog holes, staggered rows
    with batch(M):
        for side in (-1, 1):
            for j, zz in enumerate((2.6, 4.5, 6.4, 8.2) if side < 0 else (3.2, 6.0)):
                off = 0.0 if j % 2 == 0 else 0.9
                x = -ln / 2 + 0.7 + off
                while x < ln / 2 - 0.5:
                    M.box(x + r.uniform(-0.12, 0.12), side * wall_half(zz), zz, 0.17, 0.7, 0.15, 't_dark', k='cut')
                    x += 1.8
    # field side: crenellated parapet
    crenels(M, -ln / 2, ln / 2, -(WT / 2 + 0.2) + 0.32, WALK, t=0.64)
    # city side: breast-wall with a coping, drains
    M.box(0, WT / 2 + 0.2 - 0.24, WALK - 0.05, ln, 0.48, 0.95, 't_brick_grey')
    M.box(0, WT / 2 + 0.2 - 0.24, WALK + 0.86, ln + 0.0, 0.62, 0.12, 't_stone_grey')
    drains = [-ln / 4, ln / 4] if ln > 12 else [0.0]
    with batch(M):
        for x in drains:
            M.prism([(wall_half(-0.6) - 0.35, -0.6), (wall_half(-0.6) + 0.14, -0.6), (wall_half(9.3) + 0.14, 9.3),
                      (wall_half(9.3) - 0.35, 9.3)], x - 0.4, x + 0.4, 't_brick_grey', axis='x')
    with batch(M):
        for x in drains:
            M.box(x, wall_half(9.3) + 0.4, 9.32, 0.36, 1.0, 0.32, 't_stone_grey')
    with batch(M):
        for x in drains:
            M.box(x, wall_half(9.3) + 0.6, 9.56, 0.18, 1.0, 0.2, 't_dark', k='cut')


def wall(M, v):
    ln = 10.0 if v == 3 else 20.0
    curtain(M, ln, v)
    if v == 1:                                                  # a ramp up to the walk, on the city side
        y0, y1 = wall_half(0.0) - 1.0, wall_half(0.0) + 2.6
        n = 30
        pts = [(8.6, -0.6), (8.6, 0.0)]
        for i in range(n):
            xa = 8.6 - 17.6 * (i + 1) / n
            za = WALK * (i + 1) / n
            pts += [(xa + 17.6 / n, za), (xa, za)]
        pts += [(-9.0 - 0.01, WALK), (-9.0 - 0.01, -0.6)]
        pts = [pts[0]] + pts[1:]
        M.prism(pts, y0, y1, 't_brick_grey', mt='t_stone_grey')
        M.prism([(8.6, 0.0), (8.6, 1.0), (-9.0, WALK + 0.95), (-9.0, WALK - 0.1)], y1 - 0.4, y1, 't_brick_grey', axis='y',
                mt='t_stone_grey')
        M.box(9.0, y1 - 0.2, -0.6, 0.9, 0.55, 1.75, 't_stone_grey', mt='t_stone_grey')
        M.collide(0, (y0 + y1) / 2 + 0.4, -0.6, 18.0, y1 - y0 - 0.8, WALK + 0.6)
    if v == 2:                                                  # a guard hut on the walk, banners
        hw, hd = 4.4, 3.2
        with M.at(-3.5, 0.9, WALK):
            M.box(0, 0, -0.05, hw, hd, 2.6, 't_plaster_ochre')
            M.box(0, 0, -0.05, hw + 0.06, hd + 0.06, 0.45, 't_red_dull')
            columns(M, [(sx * hw / 2, sy * hd / 2) for sx in (-1, 1) for sy in (-1, 1)], 0.0, 2.55, r=0.15)
            with M.side(hw, hd, 2):
                T.door(M, 0, 1.0, 1.9, leaf='t_red_dull', studs=0, knockers=False, pins=False, depth=0.2)
            with M.side(hw, hd, 0):
                facade(M, hw, 0.6, 1.9, [-1.6, 1.6], ['win'])
            T.roof(M, 'gable', 0, 0, 2.55, hw + 1.2, hd + 1.4, 1.5, tile='t_tile_grey', over=0.7,
                   body=(hw, hd, 't_plaster_ochre'), res=0, ornament='simple')
        for x in (4.0, 9.0):
            flag(M, x, -(WT / 2 + 0.2) + 0.32, WALK + 1.0, 5.2, 't_cloth_red' if x < 6 else 't_cloth_ochre')
    M.collide(0, 0, -0.6, ln, WB, WALK + 2.6)


# ------------------------------------------------------------------ pavilions on towers
def pavilion(M, W, D, z, h, nx, ny, roof='xieshan', tile='t_tile_grey', over=1.5, rh=None, front=None, back=None,
             sides=None, orn='chiwei', terrace=0.4, lit=True, step=1.6):
    """A one-storey timber pavilion W x D on a stone terrace at z: columns,
    plastered walls with openings, a bracket band and a roof.  Returns the
    roof's info."""
    M.box(0, 0, z - 0.1, W + 1.4, D + 1.4, terrace + 0.1, 't_stone_grey', mt='t_paving')
    z0 = z + terrace
    xs, ys = grid(nx, W / nx), grid(ny, D / ny)
    front = front or ['win'] * nx
    back = back or ['win'] * nx
    sides = sides or ['win'] * ny
    bar_house(M, W, D, z0, h, xs, ys, front, back, sides, lit=lit)
    info = T.roof(M, roof, 0, 0, z0 + h, W + 2 * over, D + 2 * over, rh or (0.27 * (D + 2 * over) + 0.6), tile=tile, over=over,
                  ornament=orn, res=1)
    brackets(M, W, D, z0 + h, info['slope'], out=min(0.95, over * 0.62), xs=xs, ys=ys)
    return info


def tower_body(M, W, D, H, back):
    """A brick-faced bastion: battered on the three outer faces, its back at
    y = back.  Returns the floor z."""
    return plinth_frustum(M, W, D, H, 't_brick_grey', plinth='t_stone_grey', back=back)


def bastion_parapets(M, W, D, back, z, front_only=False):
    """Crenellations round the three outer sides of a bastion top W x D
    (outer edge), a breast-wall at the back."""
    k = 0.05 * (z + 0.15)
    Wt, Dt = W - 2 * k + 0.4, D - k + 0.2
    y0 = back - D / 2 + k / 2 + 0.1
    with M.at(0, y0, 0):
        crenels(M, -Wt / 2, Wt / 2, -Dt / 2 + 0.31, z)
        for s in (-1, 1):
            with M.at(s * (Wt / 2 - 0.31), 0, 0, math.pi / 2):
                crenels(M, -Dt / 2 + 0.62, Dt / 2 - 0.9, 0, z)
        M.box(0, Dt / 2 - 0.22, z - 0.05, Wt, 0.44, 0.95, 't_brick_grey')
        M.box(0, Dt / 2 - 0.22, z + 0.86, Wt, 0.58, 0.12, 't_stone_grey')
    return Wt, Dt, y0


def wtower(M, v):
    if v == 0:                                     # bastion with a watch pavilion
        W, D, H, back = 12.0, 16.0, 12.2, 3.0
        zf = tower_body(M, W, D, H, back)
        Wt, Dt, y0 = bastion_parapets(M, W, D, back, zf)
        with M.at(0, y0 - 0.3, 0):
            pavilion(M, 7.8, 5.0, zf, 3.3, 3, 2, 'xieshan', 't_tile_grey', over=1.45,
                     front=['win', 'win', 'win'], back=['win', 'door', 'win'], sides=['win', 'win'])
            for sx in (-1, 1):
                T.lantern(M, sx * 2.6, -2.5 - 0.95, zf + 0.4 + 3.3 - 0.95 - 0.34 - 0.36 + 0.12, r=0.2)
        for sx in (-1, 1):
            flag(M, sx * (Wt / 2 - 0.31), y0 - Dt / 2 + 0.31, zf + 2.0, 5.0, 't_cloth_red')
        with M.side(W, D, 2):
            pass
        M.collide(0, y0, -0.6, W, D - 0.2, zf + 2.2)
        M.collide(0, y0 - 0.3, zf, 9.0, 6.4, 6.0)
    elif v == 1:                                   # corner tower: two storeys, cross-ridged roof
        S, H = 16.0, 12.2
        zf = plinth_frustum(M, S, S, H, 't_brick_grey')
        St = S - 2 * 0.05 * (H + 0.15) + 0.4
        for s in range(4):
            with M.side(St, St, s):
                crenels(M, -St / 2, St / 2 - 0.62, 0.31, zf)
        for sx in (-1, 1):
            for sy in (-1, 1):
                flag(M, sx * (St / 2 - 0.31), sy * (St / 2 - 0.31), zf + 2.0, 5.5, 't_cloth_red' if sx * sy > 0 else 't_cloth_ochre')
        # lower storey with a gallery under a pent roof
        z0 = zf + 0.4
        M.box(0, 0, zf - 0.1, 11.4, 11.4, 0.5, 't_stone_grey', mt='t_paving')
        B, G = 7.2, 9.6
        bxs = grid(3, B / 3)
        bar_house(M, B, B, z0, 3.6, bxs, bxs, ['win', 'door', 'win'], ['win', 'door', 'win'], ['win', 'tall', 'win'])
        gxs = grid(4, G / 4)
        columns(M, [(x, sy * G / 2) for x in gxs for sy in (-1, 1)] + [(sx * G / 2, y) for y in gxs[1:-1] for sx in (-1, 1)],
                z0, 3.6, r=0.2)
        sk = T.roof(M, 'skirt', 0, 0, z0 + 3.6, G + 2.8, G + 2.8, 4.6, tile='t_tile_grey', over=1.4,
                    u_top=1 - (B / 2 + 0.5) / ((G + 2.8) / 2))
        brackets(M, G, G, z0 + 3.6, sk['slope'], out=0.85, xs=gxs, ys=gxs)
        cw, cd, cz = sk['cap']
        # upper storey: balcony, open hall, cross-ridged xieshan roofs
        M.box(0, 0, cz - 0.2, B + 1.2, B + 1.2, 0.35, 't_timber_dark')
        e = (B + 1.2) / 2 - 0.12
        rail(M, [(-e, -e), (e, -e), (e, e), (-e, e)], cz + 0.15, h=0.9)
        U = 6.0
        uxs = grid(2, U / 2)
        bar_house(M, U, U, cz + 0.15, 3.0, uxs, uxs, ['tall', 'tall'], ['tall', 'tall'], ['tall', 'tall'], lit=True)
        r1 = T.roof(M, 'xieshan', 0, 0, cz + 3.15, U + 3.0, U + 2.2, 3.3, tile='t_tile_grey', over=1.1)
        T.roof(M, 'xieshan', 0, 0, cz + 3.15, U + 2.2, U + 3.0, 3.3, tile='t_tile_grey', over=1.1)
        T.finial(M, 0, 0, r1['top'] - 0.25, 1.3)
        brackets(M, U, U, cz + 3.15, r1['slope'], out=0.7, xs=uxs, ys=uxs)
        for sx in (-1, 1):
            for sy in (-1, 1):
                T.lantern(M, sx * (G / 2 + 0.2), sy * (G / 2 + 0.2), z0 + 3.6 - 1.3, r=0.2)
        M.collide(0, 0, -0.6, S, S, zf + 2.2)
        M.collide(0, 0, zf, G + 1.0, G + 1.0, 11.0)
    else:                                          # gate-flank tower: two storeys, pyramid roof
        W, D, H, back = 10.0, 13.0, 12.2, 3.0
        zf = tower_body(M, W, D, H, back)
        Wt, Dt, y0 = bastion_parapets(M, W, D, back, zf)
        with M.at(0, y0 - 0.2, 0):
            M.box(0, 0, zf - 0.1, 6.4, 6.4, 0.5, 't_stone_grey', mt='t_paving')
            z0 = zf + 0.4
            B = 5.0
            bxs = grid(2, B / 2)
            bar_house(M, B, B, z0, 3.4, bxs, bxs, ['win', 'win'], ['door', 'win'], ['win', 'win'])
            sk = T.roof(M, 'skirt', 0, 0, z0 + 3.4, B + 2.6, B + 2.6, 3.6, tile='t_tile_dark', over=1.3,
                        u_top=1 - (B / 2 - 0.1) / ((B + 2.6) / 2))
            brackets(M, B, B, z0 + 3.4, sk['slope'], out=0.8, xs=bxs, ys=bxs, corners=True)
            cw, cd, cz = sk['cap']
            M.box(0, 0, cz - 0.2, B + 0.8, B + 0.8, 0.32, 't_timber_dark')
            e = (B + 0.8) / 2 - 0.1
            rail(M, [(-e, -e), (e, -e), (e, e), (-e, e)], cz + 0.12, h=0.85)
            U = 4.2
            columns(M, [(sx * U / 2, sy * U / 2) for sx in (-1, 1) for sy in (-1, 1)], cz + 0.12, 2.7, r=0.17)
            M.box(0, 0, cz + 0.05, U - 0.6, U - 0.6, 2.85, 't_plaster_white')
            with batch(M):
                for s in range(4):
                    with M.side(U - 0.6, U - 0.6, s):
                        M.box(0, -0.02, cz + 0.9, 1.5, 0.1, 1.3, 't_paper_lit')
            pr = T.roof(M, 'pyramid', 0, 0, cz + 2.82, U + 2.6, U + 2.6, 2.9, tile='t_tile_dark', over=1.3, orn_m='t_gild')
            brackets(M, U, U, cz + 2.82, pr['slope'], out=0.75, xs=[-U / 2, U / 2], ys=[-U / 2, U / 2], corners=True)
        for sx in (-1, 1):
            flag(M, sx * (Wt / 2 - 0.31), y0 - Dt / 2 + 0.31, zf + 2.0, 4.6, 't_cloth_ochre')
        M.collide(0, y0, -0.6, W, D - 0.2, zf + 2.2)
        M.collide(0, y0 - 0.2, zf, 7.6, 7.6, 10.0)


# ------------------------------------------------------------------ gates
GW_, GD_, GH_ = 30.0, 18.0, 10.5           # gate platform: width along the wall, depth, floor height
PW, PS, PT, PH = 7.0, 5.6, 5.2, 7.3        # passage: width, height of its upright sides, top width, crown


def gate_platform(M, v):
    """The brick gate platform with its trapezoidal timber-lined passage,
    parapets and banners.  Returns (floor z, top width, top depth)."""
    zf = plinth_frustum(M, GW_, GD_, GH_, 't_brick_grey')
    k = 0.05 * (GH_ + 0.15)
    Wt, Dt = GW_ - 2 * k + 0.4, GD_ - 2 * k + 0.4
    # the passage
    trap = [(-PW / 2, -0.9), (PW / 2, -0.9), (PW / 2, PS), (PT / 2, PH), (-PT / 2, PH), (-PW / 2, PS)]
    M.prism(trap, -GD_ / 2 - 0.6, GD_ / 2 + 0.6, 't_earth', k='cut')
    # brick relieving frame round both mouths
    for sy in (-1, 1):
        yy = sy * (GD_ / 2 - k * 0.0)
        with M.at(0, sy * (GD_ / 2 - 0.05 * 1.2), 0):
            pass
    ribs = [-GD_ / 2 + 0.6 + (GD_ - 1.2) * i / 12 for i in range(13)]
    xp = PW / 2 - 0.14
    with batch(M):
        for y in ribs:
            for s in (-1, 1):
                M.box(s * xp, y, -0.05, 0.28, 0.28, PS + 0.05, 't_timber_dark', k='ins')
    d = (PT / 2 - PW / 2, PH - PS)
    ln = math.hypot(*d)
    du = (d[0] / ln, d[1] / ln)
    nrm = (-du[1], du[0])                       # points into the passage for the right side
    nrm = (nrm[0] if nrm[0] < 0 else -nrm[0], -abs(nrm[1]))
    with batch(M):
        for y in ribs:
            for s in (-1, 1):
                p0 = (PW / 2 - du[0] * 0.2, PS - du[1] * 0.2)
                p1 = (PT / 2 + du[0] * 0.25, PH + du[1] * 0.25)
                o = 0.06
                q = [(p0[0] - nrm[0] * o, p0[1] - nrm[1] * o), (p1[0] - nrm[0] * o, p1[1] - nrm[1] * o),
                     (p1[0] + nrm[0] * 0.3, p1[1] + nrm[1] * 0.3), (p0[0] + nrm[0] * 0.3, p0[1] + nrm[1] * 0.3)]
                if s < 0:
                    q = [(-a, b) for a, b in reversed(q)]
                M.prism(q, y - 0.14, y + 0.14, 't_timber_dark', k='ins')
    with batch(M):
        for y in ribs:
            M.box(0, y, PH - 0.32, PT + 0.2, 0.28, 0.4, 't_timber_dark', k='ins')
    with batch(M):                                # long beams on the posts' heads
        for s in (-1, 1):
            M.box(s * xp, 0, PS - 0.3, 0.3, GD_ - 1.0, 0.3, 't_red_dull', k='ins')
    # open gate leaves against the passage walls, studded
    for s in (-1, 1):
        M.box(s * (PW / 2 - 0.36), -1.2, 0.0, 0.16, PW / 2 - 0.3, PS - 0.2, 't_red', k='ins')
    with batch(M):
        for s in (-1, 1):
            for row in range(7):
                for j in range(5):
                    M.box(s * (PW / 2 - 0.46), -1.2 - (PW / 2 - 0.3) / 2 + (j + 0.5) * (PW / 2 - 0.3) / 5,
                          0.55 + row * (PS - 1.2) / 6, 0.08, 0.09, 0.09, 't_gild', k='ins')
    for sy in (-1, 1):
        M.light(0, sy * (GD_ / 2 + 0.6), PS, (1.0, 0.68, 0.4), 13.0)
    # parapets: crenels outside and on the outer halves of the ends; breast-walls inside
    crenels(M, -Wt / 2, Wt / 2, -Dt / 2 + 0.31, zf)
    for s in (-1, 1):
        with M.at(s * (Wt / 2 - 0.31), 0, 0, math.pi / 2):
            crenels(M, -Dt / 2 + 0.62, -WT / 2 - 0.5, 0, zf)
            M.box((Dt / 2 - 0.0 + WT / 2 + 0.5) / 2, 0, zf - 0.05, Dt / 2 - WT / 2 - 0.5, 0.44, 0.95, 't_brick_grey')
    M.box(0, Dt / 2 - 0.22, zf - 0.05, Wt, 0.44, 0.95, 't_brick_grey')
    M.box(0, Dt / 2 - 0.22, zf + 0.86, Wt, 0.58, 0.12, 't_stone_grey')
    # colliders: two piers and the bridge over the passage, the tower
    M.collide((PW / 2 + GW_ / 2) / 2 + 0.0, 0, -0.6, GW_ / 2 - PW / 2 + 0.3, GD_, zf + 2.6)
    M.collide(-(PW / 2 + GW_ / 2) / 2 - 0.0, 0, -0.6, GW_ / 2 - PW / 2 + 0.3, GD_, zf + 2.6)
    M.collide(0, 0, PH, PW + 0.6, GD_, zf + 2.6 - PH)
    return zf, Wt, Dt


def gate(M, v):
    zf, Wt, Dt = gate_platform(M, v)
    flags = [-12.5, -7.5, 7.5, 12.5]
    for x in flags:
        flag(M, x, -Dt / 2 + 0.31, zf + 2.0, 6.0, 't_cloth_red' if v == 0 else 't_cloth_ochre')
    z1 = zf + 0.5
    if v == 0:                                     # seven bays, two storeys, hip roof
        NB, BAY, ND, DB, GAL = 7, 3.2, 3, 3.2, 2.0
        BW, BD = NB * BAY, ND * DB
        GWd, GDd = BW + 2 * GAL, BD + 2 * GAL
        M.box(0, 0, zf - 0.1, GWd + 1.4, GDd + 1.2, 0.6, 't_stone_grey', mt='t_paving')
        bxs, bys = grid(NB, BAY), grid(ND, DB)
        h1 = 5.0
        bar_house(M, BW, BD, z1, h1, bxs, bys, ['win', 'win', 'win', 'door', 'win', 'win', 'win'],
                  ['win', 'win', 'door', 'door', 'door', 'win', 'win'], ['win', 'win', 'win'])
        gxs = [-GWd / 2] + bxs + [GWd / 2]
        gys = [-GDd / 2] + bys + [GDd / 2]
        columns(M, [(x, sy * GDd / 2) for x in gxs for sy in (-1, 1)] + [(sx * GWd / 2, y) for y in gys[1:-1] for sx in (-1, 1)],
                z1, h1, r=0.26)
        ov1 = 1.7
        hD = (GDd + 2 * ov1) / 2
        sk = T.roof(M, 'skirt', 0, 0, z1 + h1, GWd + 2 * ov1, GDd + 2 * ov1, 5.6, tile='t_tile_dark', over=ov1,
                    u_top=1 - (BD / 2 + 0.55) / hD)
        brackets(M, GWd, GDd, z1 + h1, sk['slope'], out=1.0, xs=gxs, ys=gys)
        with batch(M):                             # tie beams across the gallery
            for x in bxs:
                for sy in (-1, 1):
                    M.box(x, sy * (BD / 2 + GAL / 2), z1 + h1 - 1.55, 0.24, GAL - 0.1, 0.34, 't_red_dull')
            for y in bys:
                for sx in (-1, 1):
                    M.box(sx * (BW / 2 + GAL / 2), y, z1 + h1 - 1.55, GAL - 0.1, 0.24, 0.34, 't_red_dull')
        cw, cd, cz = sk['cap']
        # upper storey
        M.box(0, 0, cz - 0.25, BW + 1.8, BD + 1.8, 0.4, 't_timber_dark')
        e1, e2 = (BW + 1.8) / 2 - 0.12, (BD + 1.8) / 2 - 0.12
        rail(M, [(-e1, -e2), (e1, -e2), (e1, e2), (-e1, e2)], cz + 0.15, h=1.0)
        h2 = 4.1
        z2 = cz + 0.15
        bar_house(M, BW, BD, z2, h2, bxs, bys, ['tall', 'tall', 'tall', 'door', 'tall', 'tall', 'tall'],
                  ['tall', 'tall', 'tall', 'door', 'tall', 'tall', 'tall'], ['tall', 'tall', 'tall'], lit=True)
        ov2 = 2.3
        mr = T.roof(M, 'hip', 0, 0, z2 + h2, BW + 2 * ov2, BD + 2 * ov2, 5.4, tile='t_tile_dark', over=ov2)
        brackets(M, BW, BD, z2 + h2, mr['slope'], out=1.1, xs=bxs, ys=bys)
        with M.side(BW, BD, 0):                    # the gate's name board under the eave
            T.signboard(M, 0, z2 + h2 - 2.75, 1.15, 1.75, r=random.Random(11), vertical=True, chars=3)
        for x in (-BAY * 1.5, BAY * 1.5):
            T.lantern(M, x, -(GDd / 2 + 0.95), z1 + h1 - 0.95 - 0.36 + 0.42, r=0.26)
            T.lantern(M, x, (GDd / 2 + 0.95), z1 + h1 - 0.95 - 0.36 + 0.42, r=0.26)
        M.collide(0, 0, zf, GWd + 1.0, GDd + 1.0, mr['top'] - zf)
    else:                                          # five bays, one tall storey, double-eaved xieshan roof
        NB, BAY, ND, DB, GAL = 5, 3.4, 3, 3.0, 1.9
        BW, BD = NB * BAY, ND * DB
        GWd, GDd = BW + 2 * GAL, BD + 2 * GAL
        M.box(0, 0, zf - 0.1, GWd + 1.4, GDd + 1.2, 0.6, 't_stone_grey', mt='t_paving')
        bxs, bys = grid(NB, BAY), grid(ND, DB)
        h1 = 5.4
        bar_house(M, BW, BD, z1, h1, bxs, bys, ['win', 'win', 'door', 'win', 'win'], ['win', 'door', 'door', 'door', 'win'],
                  ['win', 'door', 'win'])
        gxs = [-GWd / 2] + bxs + [GWd / 2]
        gys = [-GDd / 2] + bys + [GDd / 2]
        columns(M, [(x, sy * GDd / 2) for x in gxs for sy in (-1, 1)] + [(sx * GWd / 2, y) for y in gys[1:-1] for sx in (-1, 1)],
                z1, h1, r=0.26)
        ov1 = 1.6
        hD = (GDd + 2 * ov1) / 2
        sk = T.roof(M, 'skirt', 0, 0, z1 + h1, GWd + 2 * ov1, GDd + 2 * ov1, 5.2, tile='t_tile_green', over=ov1,
                    u_top=1 - (BD / 2 + 0.05) / hD)
        brackets(M, GWd, GDd, z1 + h1, sk['slope'], out=0.95, xs=gxs, ys=gys)
        with batch(M):
            for x in bxs:
                for sy in (-1, 1):
                    M.box(x, sy * (BD / 2 + GAL / 2), z1 + h1 - 1.5, 0.24, GAL - 0.1, 0.34, 't_red_dull')
            for y in bys:
                for sx in (-1, 1):
                    M.box(sx * (BW / 2 + GAL / 2), y, z1 + h1 - 1.5, GAL - 0.1, 0.24, 0.34, 't_red_dull')
        cw, cd, cz = sk['cap']
        # the clerestory between the two eaves
        hc = 2.3
        M.box(0, 0, cz - 0.3, BW, BD, hc + 0.35, 't_plaster_white')
        columns(M, [(x, sy * BD / 2) for x in bxs for sy in (-1, 1)] + [(sx * BW / 2, y) for y in bys[1:-1] for sx in (-1, 1)],
                cz - 0.1, hc + 0.05, r=0.24, base=None) if False else None
        with batch(M):
            for x in bxs:
                for sy in (-1, 1):
                    M.cyl(x, sy * BD / 2, cz - 0.3, 0.24, hc + 0.35, 't_red', n=12)
            for y in bys[1:-1]:
                for sx in (-1, 1):
                    M.cyl(sx * BW / 2, y, cz - 0.3, 0.24, hc + 0.35, 't_red', n=12)
        for s in range(4):
            with M.side(BW, BD, s):
                cs = bxs if s % 2 == 0 else bys
                facade(M, M.side_len(BW, BD, s), cz + 0.4, hc - 0.4, cs, ['win'] * (len(cs) - 1), lit=True)
        ov2 = 2.2
        z2 = cz + hc
        mr = T.roof(M, 'xieshan', 0, 0, z2, BW + 2 * ov2, BD + 2 * ov2, 5.0, tile='t_tile_green', over=ov2,
                    orn_m='t_glaze_green')
        brackets(M, BW, BD, z2, mr['slope'], out=1.05, xs=bxs, ys=bys)
        with M.side(BW, BD, 0):
            T.signboard(M, 0, z2 - 2.65, 1.1, 1.65, r=random.Random(23), vertical=True, chars=3)
        for x in (-BAY, BAY):
            T.lantern(M, x, -(GDd / 2 + 0.9), z1 + h1 - 0.95 - 0.36 + 0.42, r=0.26)
            T.lantern(M, x, (GDd / 2 + 0.9), z1 + h1 - 0.95 - 0.36 + 0.42, r=0.26)
        # watch boxes on the two outer corners of the platform
        for sx in (-1, 1):
            with M.at(sx * (Wt / 2 - 1.9), -Dt / 2 + 2.0, 0):
                M.box(0, 0, zf - 0.05, 2.4, 2.4, 2.55, 't_plaster_white')
                M.box(0, 0, zf - 0.05, 2.46, 2.46, 0.5, 't_red_dull')
                columns(M, [(a * 1.2, b * 1.2) for a in (-1, 1) for b in (-1, 1)], zf, 2.5, r=0.13)
                with M.side(2.4, 2.4, 0):
                    M.box(0, -0.02, zf + 1.0, 1.0, 0.1, 0.9, 't_dark')
                T.roof(M, 'pyramid', 0, 0, zf + 2.5, 3.8, 3.8, 1.7, tile='t_tile_green', over=0.7, res=0)
        M.collide(0, 0, zf, GWd + 1.0, GDd + 1.0, mr['top'] - zf)


# ------------------------------------------------------------------ the kit
def _mk(fn, *args, ao=512):
    def build(M):
        fn(M, *args)
    build.ao = ao
    build.__name__ = fn.__name__ + ''.join('_%s' % a for a in args)
    return build


BUILDERS = {}
for _v in range(4):
    BUILDERS['wall_%d' % _v] = _mk(wall, _v)
for _v in range(3):
    BUILDERS['wtower_%d' % _v] = _mk(wtower, _v)
for _v in range(2):
    BUILDERS['gate_%d' % _v] = _mk(gate, _v, ao=1024)


def plan():
    return {k: (f, ()) for k, f in BUILDERS.items()}


# ------------------------------------------------------------------ placements
R = 130.0


def placements():
    """Every wall model round the old wall line (Godot axes, ground y = 4).
    A model's +z (Godot) points out of town."""
    out = []

    def put(name, s, side, y=4.0):
        # side: 'N' z=+R, 'S' z=-R, 'E' x=+R, 'W' x=-R; s runs along the wall
        if side == 'N':
            x, z, yaw = s, R, 0.0
        elif side == 'S':
            x, z, yaw = -s, -R, 180.0
        elif side == 'E':
            x, z, yaw = R, -s, 90.0
        else:
            x, z, yaw = -R, s, -90.0
        a = math.radians(yaw) / 2
        out.append({'m': 'city1/%s.glb' % name, 'p': [round(x, 3), y, round(z, 3)],
                    'q': [0.0, round(math.sin(a), 6), 0.0, round(math.cos(a), 6)], 's': [1, 1, 1]})
    seq = {25: 'wall_0', 45: 'wall_1', 65: 'wall_0', 85: 'wall_2', 105: 'wall_0',
           -25: 'wall_0', -45: 'wall_2', -65: 'wall_0', -85: 'wall_1', -105: 'wall_0'}
    for side in 'NSEW':
        put('gate_0' if side in 'NS' else 'gate_1', 0.0, side)
        for s, name in seq.items():
            put(name, s, side)
        for s in (-120.0, 120.0):
            put('wall_3', s, side)
        for s in (-24.0, 24.0):
            put('wtower_2', s, side)
        for s in (-95.0, -60.0, 60.0, 95.0):
            put('wtower_0', s, side)
    for x, z, yaw in ((R, R, 45.0), (-R, R, -45.0), (R, -R, 135.0), (-R, -R, -135.0)):
        a = math.radians(yaw) / 2
        out.append({'m': 'city1/wtower_1.glb', 'p': [x, 4.0, z], 'q': [0.0, round(math.sin(a), 6), 0.0, round(math.cos(a), 6)],
                    's': [1, 1, 1]})
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'place':
        ps = placements()
        json.dump({'models': ps}, open(os.path.join(HERE, 'extras_walls.json'), 'w'), indent=0)
        print('extras_walls.json: %d placements' % len(ps))
