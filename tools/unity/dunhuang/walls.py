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
    wall_3  10 m curtain (to the corners)   gate_0 / gate_1  city gates (passage 6.4 m clear, 9 m high)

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


@contextmanager
def sub(M, k='add'):
    """Parts made inside are first resolved among themselves (the first one
    is the base) and handed on as one solid: a roof with its ridges, a
    pavilion.  Keeps the solver's work on small meshes, and an awkward
    meeting inside the group cannot spoil the whole model."""
    saved = M.parts
    M.parts = {'add': [], 'cut': [], 'ins': []}
    try:
        yield
    finally:
        p = M.parts
        M.parts = saved
    if not p['add']:
        return
    base = p['add'][0]
    bpy.context.scene.collection.objects.link(base)
    M._union(base, p['add'][1:], 'UNION')
    M._union(base, p['cut'], 'DIFFERENCE')
    M._union(base, p['ins'], 'UNION')
    bpy.context.scene.collection.objects.unlink(base)
    bm = bmesh.new()
    bm.from_mesh(base.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(base.data)
    bm.free()
    saved[k].append(base)


def roof(M, *a, **kw):
    """tang.roof, resolved on its own first (see sub)."""
    with sub(M):
        return T.roof(M, *a, **kw)


# ------------------------------------------------------------------ small parts
def columns(M, pts, z, h, r=0.24, m='t_red', base='t_stone', n=10):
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
        gap = min([b - a for a, b in zip(pos, pos[1:])] + [3.0, ln / 2 - 0.85 - max([abs(p) for p in pos] + [0]) + 0.6])
        a1, a2, a3 = min(1.1, gap - 0.12), min(1.5, gap - 0.12), min(1.25, gap - 0.12)   # batched: must not touch
        with M.side(W, D, s):
            M.box(0, 0.0, zb - 0.34, ln + 0.36, 0.34, 0.36, beam)                 # architrave
            M.box(0, -out - 0.02, zb + 0.6, ln + 2 * out + 0.3, 0.26, z_eo + 0.08 - (zb + 0.6), m)   # eave purlin
            with batch(M):
                for c in pos:
                    M.box(c, -0.1, zb - 0.03, 0.44, 0.44, 0.25, blk)
            with batch(M):
                for c in pos:
                    M.box(c, -0.14, zb + 0.2, a1, 0.2, 0.2, m)
            with batch(M):
                for c in pos:
                    M.box(c, -0.14, zb + 0.41, a2, 0.2, 0.19, m)
            with batch(M):
                for c in pos:
                    M.prism([(0.22, zb + 0.18), (-0.5 * out, zb + 0.18), (-0.5 * out, zb + 0.4), (-out - 0.06, zb + 0.4),
                             (-out - 0.06, z_eo + 0.05), (0.22, z + 0.07 + slope * 0.22)], c - 0.11, c + 0.11, m, axis='x')
            with batch(M):
                for c in pos:
                    M.box(c, -out + 0.07, zb + 0.4, a3, 0.22, 0.24, blk)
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
    return {'foot': zb - 0.34, 'purlin': z_eo - 0.35, 'out': out + 0.02}


def opening_h(h, slope, out):
    """Wall height left for openings under a bracket band (see brackets)."""
    return h - slope * out - 1.29 - 0.12


def facade(M, ln, z0, h, xs, kinds, frame='t_red_dull', leaf='t_red', paper='t_paper', lit=False):
    """Openings between the columns at xs of a wall (in a wall frame) whose
    floor is z0, within h metres above it, one kind per bay: 'door', 'win',
    'tall' (a high bar window) or None."""
    bays = []
    for i, k in enumerate(kinds):
        if not k:
            continue
        a, b = xs[i], xs[i + 1]
        c, bw = (a + b) / 2, b - a
        if k == 'door':
            w, zs = bw - 1.0, z0 + 0.02
            hh = min(h - 0.15, 3.4)
        elif k == 'tall':
            w, zs = bw - 0.9, z0 + 0.75
            hh = min(2.4, h - 0.95)
        else:
            w = bw - 0.9
            zs = z0 + max(0.85, h * 0.35)
            hh = min(1.5, h - (zs - z0) - 0.25)
        if hh > 0.45 and w > 0.5:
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
                    nr = max(1, min(4, int(hh / 0.6)))
                    for row in range(nr):
                        for j in range(3):
                            M.box(c + s * w / 4 + (j - 1) * w * 0.13, dep - 0.02, zs + hh * (row + 1) / (nr + 1), 0.07, 0.06, 0.07,
                                  't_gild', k='ins')
            else:
                nb = max(3, int(w / 0.2))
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


def bar_house(M, W, D, z, h, xs, ys, front, back, sides, wall='t_plaster_white', r=0.22, lit=False, dado='t_red_dull',
              hop=None):
    """A plastered body W x D on z (walls up to z + h) with columns at the
    grid xs / ys on its faces and openings per bay (lists of kinds) within
    the lowest hop metres (under the bracket band)."""
    hop = hop or h - 1.9
    M.box(0, 0, z - 0.05, W, D, h + 0.12, wall)
    M.box(0, 0, z - 0.05, W + 0.06, D + 0.06, 0.55, dado)
    pts = [(x, sy * D / 2) for x in xs for sy in (-1, 1)] + [(sx * W / 2, y) for y in ys[1:-1] for sx in (-1, 1)]
    columns(M, pts, z, h, r=r)
    for s, kinds in ((0, front), (2, back), (1, sides), (3, sides)):
        with M.side(W, D, s):
            cs = xs if s % 2 == 0 else ys
            cs = [-c for c in reversed(cs)] if s >= 2 else cs
            facade(M, M.side_len(W, D, s), z, hop, cs, kinds, lit=lit)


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
    # rammed-earth lift lines (the shuttering courses) on both faces
    with batch(M):
        for side in (-1, 1):
            for zz in (1.75, 2.45, 3.55, 4.35, 5.45, 6.25, 7.35, 8.05, 8.85):
                M.box(0, side * wall_half(zz), zz, ln + 0.2, 0.2, 0.05, 't_earth', k='cut')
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
        za = WALK * (8.6 + 7.0) / 17.6                                     # ramp height at x = -7
        M.prism([(8.6, 0.0), (8.6, 0.95), (-7.0, za + 0.95), (-7.0, za - 0.1)], y1 - 0.4, y1, 't_brick_grey', axis='y',
                mt='t_stone_grey')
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
                facade(M, hw, 0.0, 2.3, [-1.6, 1.6], ['win'])
            roof(M, 'gable', 0, 0, 2.55, hw + 1.2, hd + 1.4, 1.5, tile='t_tile_grey', over=0.7,
                   body=(hw, hd, 't_plaster_ochre'), res=0, ornament='simple')
        for x in (4.0, 9.0):
            flag(M, x, -(WT / 2 + 0.2) + 0.32, WALK + 1.0, 5.2, 't_cloth_red' if x < 6 else 't_cloth_ochre')
    M.collide(0, 0, -0.6, ln, WB, WALK + 2.6)


# ------------------------------------------------------------------ storeys, pavilions on towers
def storey(M, W, D, z0, h, xs, ys, front, back, sides, kind='xieshan', over=1.5, rh=None, tile='t_tile_grey', out=0.95,
           gallery=0.0, lit=False, u_top=0.55, orn='chiwei', orn_m=None, r=0.22, res=1):
    """A timber storey: a plastered body W x D standing on z0 with walls up to
    the plate z0 + h, columns on the grid xs / ys, openings per bay, an
    optional open gallery `gallery` metres wide round it (its own ring of
    columns, tie beams), a bracket band and a roof of `kind` overhanging the
    outer ring by `over`.  Returns (roof info, bracket info, outer W, outer D)."""
    G = gallery
    OW, OD = W + 2 * G, D + 2 * G
    zp = z0 + h
    info = roof(M, kind, 0, 0, zp, OW + 2 * over, OD + 2 * over, rh or (0.27 * (OD + 2 * over) + 0.6), tile=tile, over=over,
                  ornament=orn, orn_m=orn_m, res=res, u_top=u_top)
    oxs = ([-OW / 2] + xs + [OW / 2]) if G else xs
    oys = ([-OD / 2] + ys + [OD / 2]) if G else ys
    br = brackets(M, OW, OD, zp, info['slope'], out=out, xs=oxs, ys=oys)
    bar_house(M, W, D, z0, h, xs, ys, front, back, sides, lit=lit, r=r, hop=br['foot'] - z0 - 0.08)
    if G:
        columns(M, [(x, sy * OD / 2) for x in oxs for sy in (-1, 1)] + [(sx * OW / 2, y) for y in oys[1:-1] for sx in (-1, 1)],
                z0, h, r=r + 0.02)
        zt = br['foot'] - 0.05
        with batch(M):                             # tie beams across the gallery
            for x in xs:
                for sy in (-1, 1):
                    M.box(x, sy * (D / 2 + G / 2), zt, 0.24, G - 0.1, 0.34, 't_red_dull')
            for y in ys:
                for sx in (-1, 1):
                    M.box(sx * (W / 2 + G / 2), y, zt, G - 0.1, 0.24, 0.34, 't_red_dull')
    return info, br, OW, OD


def eave_lanterns(M, br, OW, OD, xs, front=True, back=True, r=0.24):
    """Lanterns hanging from the eave purlin at xs along the front / back."""
    yo = OD / 2 + br['out']
    for x in xs:
        for sy, on in ((-1, front), (1, back)):
            if on:
                T.lantern(M, x, sy * yo, br['purlin'] + 0.1, r=r, cord=0.35)


def tower_body(M, W, D, H, back):
    """A brick-faced bastion: battered on the three outer faces, its back at
    y = back.  Returns the floor z."""
    return plinth_frustum(M, W, D, H, 't_brick_grey', plinth='t_stone_grey', back=back)


def bastion_parapets(M, W, D, back, z):
    """Crenellations round the three outer sides of a bastion top W x D
    (outer edge), a breast-wall at the back.  Returns (top W, top D, its
    centre y)."""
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


def terrace(M, W, D, z, h=0.45):
    M.box(0, 0, z - 0.1, W, D, h + 0.1, 't_stone_grey', mt='t_paving')
    return z + h


def wtower(M, v):
    if v == 0:                                     # bastion with a watch pavilion
        W, D, H, back = 12.0, 16.0, 12.2, 3.0
        zf = tower_body(M, W, D, H, back)
        Wt, Dt, y0 = bastion_parapets(M, W, D, back, zf)
        with M.at(0, y0 - 0.3, 0):
            z0 = terrace(M, 9.4, 6.6, zf, 0.4)
            xs, ys = grid(3, 2.6), grid(2, 2.5)
            info, br, OW, OD = storey(M, 7.8, 5.0, z0, 3.6, xs, ys, ['win', 'tall', 'win'], ['win', 'door', 'win'],
                                      ['win', 'win'], 'xieshan', over=1.45, rh=2.9, out=0.9, lit=True)
            eave_lanterns(M, br, OW, OD, (-2.6, 2.6), back=False, r=0.2)
        for sx in (-1, 1):
            flag(M, sx * (Wt / 2 - 0.31), y0 - Dt / 2 + 0.31, zf + 1.3, 5.6, 't_cloth_red')
        M.collide(0, y0, -0.6, Wt, Dt, zf + 2.2)
        M.collide(0, y0 - 0.3, zf, 9.0, 6.4, 6.6)
    elif v == 1:                                   # corner tower: two storeys, cross-ridged roof
        S, H = 16.0, 12.2
        zf = plinth_frustum(M, S, S, H, 't_brick_grey')
        St = S - 2 * 0.05 * (H + 0.15) + 0.4
        for s in range(4):
            with M.side(St, St, s):
                crenels(M, -St / 2, St / 2 - 0.62, 0.31, zf)
        for sx in (-1, 1):
            for sy in (-1, 1):
                flag(M, sx * (St / 2 - 0.31), sy * (St / 2 - 0.31), zf + 1.3, 5.8,
                     't_cloth_red' if sx * sy > 0 else 't_cloth_ochre', yaw=math.atan2(sy, sx))
        z0 = terrace(M, 11.6, 11.6, zf, 0.45)
        B, G = 7.2, 1.4
        bxs = grid(3, B / 3)
        sk, br, OW, OD = storey(M, B, B, z0, 3.8, bxs, bxs, ['win', 'door', 'win'], ['win', 'door', 'win'],
                                ['win', 'tall', 'win'], 'skirt', over=1.4, rh=4.6, out=0.85, gallery=G,
                                u_top=1 - (B / 2 + 0.45) / ((B + 2 * G + 2.8) / 2))
        for s in range(4):
            with M.side(OW, OD, s):
                T.lantern(M, 0, -br['out'], br['purlin'] + 0.1, r=0.22, cord=0.35)
        cw, cd, cz = sk['cap']
        M.box(0, 0, cz - 0.2, B + 1.2, B + 1.2, 0.35, 't_timber_dark')
        e = (B + 1.2) / 2 - 0.12
        rail(M, [(-e, -e), (e, -e), (e, e), (-e, e)], cz + 0.15, h=0.9)
        U = 6.0
        uxs = grid(2, U / 2)
        zu = cz + 0.15
        r1 = roof(M, 'xieshan', 0, 0, zu + 3.2, U + 3.0, U + 2.0, 3.4, tile='t_tile_grey', over=1.0)
        roof(M, 'xieshan', 0, 0, zu + 3.2, U + 2.0, U + 3.0, 3.4, tile='t_tile_grey', over=1.0)
        T.finial(M, 0, 0, r1['top'] - 0.3, 1.4)
        b2 = brackets(M, U, U, zu + 3.2, r1['slope'], out=0.7, xs=uxs, ys=uxs)
        bar_house(M, U, U, zu, 3.2, uxs, uxs, ['tall', 'tall'], ['tall', 'tall'], ['tall', 'tall'], lit=True,
                  hop=b2['foot'] - zu - 0.08)
        M.collide(0, 0, -0.6, St, St, zf + 2.2)
        M.collide(0, 0, zf, OW + 1.0, OD + 1.0, r1['top'] - zf)
    else:                                          # gate-flank tower: two storeys, pyramid roof
        W, D, H, back = 10.0, 13.0, 12.2, 3.0
        zf = tower_body(M, W, D, H, back)
        Wt, Dt, y0 = bastion_parapets(M, W, D, back, zf)
        with M.at(0, y0 - 0.2, 0):
            z0 = terrace(M, 6.6, 6.6, zf, 0.4)
            B = 5.0
            bxs = grid(2, B / 2)
            sk, br, OW, OD = storey(M, B, B, z0, 3.6, bxs, bxs, ['win', 'win'], ['door', 'win'], ['win', 'win'], 'skirt',
                                    over=1.3, rh=3.6, tile='t_tile_dark', out=0.8,
                                    u_top=1 - (B / 2 - 0.1) / ((B + 2.6) / 2))
            eave_lanterns(M, br, OW, OD, (0.0,), back=False, r=0.2)
            cw, cd, cz = sk['cap']
            M.box(0, 0, cz - 0.2, B + 0.8, B + 0.8, 0.32, 't_timber_dark')
            e = (B + 0.8) / 2 - 0.1
            rail(M, [(-e, -e), (e, -e), (e, e), (-e, e)], cz + 0.12, h=0.85)
            U = 4.2
            zu = cz + 0.12
            columns(M, [(sx * U / 2, sy * U / 2) for sx in (-1, 1) for sy in (-1, 1)], zu, 2.9, r=0.17)
            M.box(0, 0, zu - 0.1, U - 0.7, U - 0.7, 3.05, 't_plaster_white')
            with batch(M):
                for s in range(4):
                    with M.side(U - 0.7, U - 0.7, s):
                        M.box(0, -0.02, zu + 0.6, 1.5, 0.1, 1.2, 't_paper_lit')
            pr = roof(M, 'pyramid', 0, 0, zu + 2.9, U + 2.6, U + 2.6, 3.0, tile='t_tile_dark', over=1.3, orn_m='t_gild')
            brackets(M, U, U, zu + 2.9, pr['slope'], out=0.75, xs=[-U / 2, U / 2], ys=[-U / 2, U / 2])
        for sx in (-1, 1):
            flag(M, sx * (Wt / 2 - 0.31), y0 - Dt / 2 + 0.31, zf + 1.3, 5.2, 't_cloth_ochre')
        M.collide(0, y0, -0.6, Wt, Dt, zf + 2.2)
        M.collide(0, y0 - 0.2, zf, 7.6, 7.6, pr['top'] - zf)


# ------------------------------------------------------------------ gates
GW_, GD_, GH_ = 30.0, 18.0, 13.0           # gate platform: width along the wall, depth, floor height
PW, PS, PT, PH = 7.0, 7.0, 5.4, 9.0        # passage: width, height of its upright sides, top width, crown
FR = 0.85                                  # the stone surround of the passage mouths


def _yf(z):
    """y of the platform's battered field face at height z (plinth_frustum, batter 0.05)."""
    return -GD_ / 2 + 0.05 * (z + 0.6)


def gate_face(M, v):
    """What makes a gate platform's face read as the gate of a city rather
    than a plain brick slab (in a frame whose -y is the face): a stone
    surround round the passage mouth with a name tablet over it, battered
    brick buttresses, stone string courses and a stepped corbel cornice
    under the parapet, stone spouts, long banners hung from the parapet and
    lanterns on brackets either side of the mouth."""
    zt = GH_ - 0.45                                   # under the brick band at the top
    # the surround: a vertical stone frame round the trapezoid (the face batters behind it)
    o = [(-PW / 2 - FR, -0.6), (-PW / 2 - FR, PS + 0.25), (-PT / 2 - FR * 0.7, PH + FR), (PT / 2 + FR * 0.7, PH + FR),
         (PW / 2 + FR, PS + 0.25), (PW / 2 + FR, -0.6)]
    i = [(PW / 2 - 0.12, -0.6), (PW / 2 - 0.12, PS - 0.05), (PT / 2 - 0.1, PH - 0.1), (-PT / 2 + 0.1, PH - 0.1),
         (-PW / 2 + 0.12, PS - 0.05), (-PW / 2 + 0.12, -0.6)]
    # (put in after the passage is cut, so its reveal stays stone; it stands 0.12 into the mouth,
    # less than the timber lining does, so the way through is as wide as before)
    M.prism(o + i, -GD_ / 2 - 0.4, -GD_ / 2 + 1.3, 't_stone', axis='y', k='ins')
    # a moulding round its outer edge and a keystone block at the crown
    o2 = [(-PW / 2 - FR - 0.22, -0.6), (-PW / 2 - FR - 0.22, PS + 0.3), (-PT / 2 - FR * 0.7 - 0.2, PH + FR + 0.22),
          (PT / 2 + FR * 0.7 + 0.2, PH + FR + 0.22), (PW / 2 + FR + 0.22, PS + 0.3), (PW / 2 + FR + 0.22, -0.6)]
    M.prism(o2 + [(PW / 2 + FR - 0.1, -0.6), (PW / 2 + FR - 0.1, PS + 0.2), (PT / 2 + FR * 0.7 - 0.1, PH + FR - 0.1),
                  (-PT / 2 - FR * 0.7 + 0.1, PH + FR - 0.1), (-PW / 2 - FR + 0.1, PS + 0.2), (-PW / 2 - FR + 0.1, -0.6)],
            -GD_ / 2 - 0.28, -GD_ / 2 + 1.0, 't_stone_grey', axis='y')
    M.prism([(-0.75, PH - 0.12), (0.75, PH - 0.12), (0.95, PH + FR + 0.35), (-0.95, PH + FR + 0.35)],
            -GD_ / 2 - 0.55, -GD_ / 2 + 1.0, 't_stone_grey', axis='y', k='ins')
    # the gate's name over the mouth: a lacquered tablet in a red frame on a stone back
    zb = PH + FR + 0.45
    th = min(1.25, zt - 0.5 - zb)
    M.box(0, _yf(zb) + 0.32, zb - 0.22, 5.2, 0.8, th + 0.5, 't_stone_grey')
    with M.at(0, _yf(zb) - 0.08, 0):
        T.signboard(M, 0, zb, 4.3, th - 0.16, r=random.Random(31 + v), frame='t_red', chars=3)
    # battered buttresses (they follow the face, standing 0.4 proud of it)
    bxs = [s * x for x in (PW / 2 + FR + 2.6, 11.3) for s in (-1, 1)]
    with batch(M):
        for x in bxs:
            M.prism([(_yf(-0.6) - 0.4, -0.6), (_yf(-0.6) + 0.6, -0.6), (_yf(zt) + 0.6, zt + 0.4), (_yf(zt) - 0.4, zt + 0.4)],
                    x - 0.75, x + 0.75, 't_brick_grey', axis='x', mt='t_stone_grey')
    # their stone feet
    with batch(M):
        for x in bxs:
            M.box(x, _yf(1.4) + 0.15, 1.38, 1.9, 1.3, 0.3, 't_stone_grey')
    # stone string courses across the bays (not across the mouth or the buttresses)
    x0 = PW / 2 + FR + 0.1
    with batch(M):
        for z in (4.2, 8.1):
            hw = GW_ / 2 - 0.05 * (z + 0.6) - 0.05
            for s in (-1, 1):
                for a, b in ((x0, bxs[0 if s < 0 else 1] * s - 0.8), (bxs[0 if s < 0 else 1] * s + 0.8, 11.3 - 0.8),
                             (11.3 + 0.8, hw)):
                    if b - a > 0.3:
                        M.box(s * (a + b) / 2, _yf(z) + 0.1, z, b - a, 0.5, 0.24, 't_stone_grey')
    # a stepped corbel cornice under the parapet band, across the whole face
    for j, (z, out) in enumerate(((zt - 0.62, 0.12), (zt - 0.34, 0.26))):
        w = GW_ - 0.1 * (z + 0.6)
        M.box(0, _yf(z) + 0.4 - out, z, w + 2 * out, 0.8, 0.26, 't_brick_grey' if j else 't_stone_grey')
    # stone rain spouts through the cornice
    with batch(M):
        for x in (-10.15, -5.4, 5.4, 10.15):
            M.box(x, _yf(zt) - 0.35, zt - 0.95, 0.3, 1.2, 0.26, 't_stone_grey')
    # banners hung from the parapet in the bays between the buttresses: a bracket
    # into the parapet, a cross-bar, the cloth with a dark hem and two tails
    cloth = 't_cloth_red' if v == 0 else 't_cloth_ochre'
    yb = -(GD_ - 2 * 0.05 * (GH_ + 0.15) + 0.4) / 2 - 0.32       # in front of the parapet's face
    for x in (-9.0, 9.0, -13.4, 13.4):
        zc = GH_ + 0.75
        hang = 5.4 if abs(x) < 10 else 4.2
        M.box(x, yb + 0.38, zc - 0.1, 0.16, 0.95, 0.16, 't_timber_dark')
        M.box(x, yb, zc - 0.06, 1.9, 0.12, 0.12, 't_timber_dark')
        M.box(x, yb + 0.06, zc - hang, 1.5, 0.05, hang - 0.02, cloth)
        M.box(x, yb + 0.06, zc - hang - 0.02, 1.56, 0.08, 0.3, 't_cloth_indigo')
        for s in (-1, 1):
            M.box(x + s * 0.5, yb + 0.06, zc - hang - 0.7, 0.24, 0.04, 0.72, cloth)
        M.box(x, yb + 0.02, zc - hang * 0.45, 0.9, 0.05, 0.9, 't_cloth_white' if v == 0 else 't_cloth_red')
    # lanterns on brackets either side of the mouth
    for s in (-1, 1):
        with M.at(s * (PW / 2 + FR + 1.15), _yf(5.6) + 0.02, 0):
            M.box(0, 0.3, 5.45, 0.5, 0.7, 0.5, 't_stone_grey')
            T.wall_lantern(M, 0, 5.75, r=0.32, out=0.75)


def gate_platform(M, v):
    """The brick gate platform with its trapezoidal timber-lined passage
    (open: the colliders leave it free), its two faces dressed (gate_face),
    parapets.  Returns (floor z, top width, top depth)."""
    zf = plinth_frustum(M, GW_, GD_, GH_, 't_brick_grey')
    k = 0.05 * (GH_ + 0.15)
    Wt, Dt = GW_ - 2 * k + 0.4, GD_ - 2 * k + 0.4
    for yaw in (0.0, math.pi):
        with M.at(0, 0, 0, yaw):
            gate_face(M, v)
    trap = [(-PW / 2, -0.9), (PW / 2, -0.9), (PW / 2, PS), (PT / 2, PH), (-PT / 2, PH), (-PW / 2, PS)]
    M.prism(trap, -GD_ / 2 - 0.6, GD_ / 2 + 0.6, 't_earth', k='cut')
    # timber lining: posts, raking struts and lintels in frames, beams along the heads
    ribs = [-GD_ / 2 + 0.75 + (GD_ - 1.5) * i / 8 for i in range(9)]
    xp = PW / 2 - 0.14
    with batch(M):
        for y in ribs:
            for s in (-1, 1):
                M.box(s * xp, y, -0.05, 0.28, 0.28, PS + 0.05, 't_timber_dark', k='ins')
    dx, dz = PT / 2 - PW / 2, PH - PS
    ln = math.hypot(dx, dz)
    ux, uz = dx / ln, dz / ln
    nx, nz = -uz, ux                           # into the passage on the +x side (down and inwards)
    nx, nz = -abs(nx), -abs(nz)
    p0 = (PW / 2 - ux * 0.3, PS - uz * 0.3)
    p1 = (PT / 2 + ux * 0.3, PH + uz * 0.3)
    q = [(p0[0] - nx * 0.06, p0[1] - nz * 0.06), (p1[0] - nx * 0.06, p1[1] - nz * 0.06),
         (p1[0] + nx * 0.3, p1[1] + nz * 0.3), (p0[0] + nx * 0.3, p0[1] + nz * 0.3)]
    with batch(M):
        for y in ribs:
            M.prism(q, y - 0.13, y + 0.13, 't_timber_dark', k='ins')
            M.prism([(-a, b) for a, b in reversed(q)], y - 0.13, y + 0.13, 't_timber_dark', k='ins')
    with batch(M):
        for y in ribs:
            M.box(0, y, PH - 0.34, PT + 0.3, 0.28, 0.44, 't_timber_dark', k='ins')
    with batch(M):
        for s in (-1, 1):
            M.box(s * (xp - 0.02), 0, PS - 0.32, 0.3, GD_ - 1.0, 0.3, 't_red_dull', k='ins')
    # open gate leaves against the passage walls, studded
    lw = PW / 2 - 0.4
    for s in (-1, 1):
        M.box(s * (PW / 2 - 0.36), -0.9 - lw / 2, 0.0, 0.16, lw, PS - 0.35, 't_red', k='ins')
    with batch(M):
        for s in (-1, 1):
            for row in range(7):
                for j in range(5):
                    M.box(s * (PW / 2 - 0.46), -0.9 - lw + (j + 0.5) * lw / 5, 0.5 + row * (PS - 1.3) / 6, 0.08, 0.09, 0.09,
                          't_gild', k='ins')
    for sy in (-1, 1):
        M.light(0, sy * (GD_ / 2 + 0.6), PS, (1.0, 0.68, 0.4), 13.0)
    # parapets: crenels outside and on the field halves of the ends; breast-walls on the city side
    crenels(M, -Wt / 2, Wt / 2, -Dt / 2 + 0.31, zf)
    for s in (-1, 1):
        with M.at(s * (Wt / 2 - 0.31), 0, 0, math.pi / 2):
            crenels(M, -Dt / 2 + 0.62, -WT / 2 - 0.5, 0, zf)
            M.box((Dt / 2 + WT / 2 + 0.5) / 2, 0, zf - 0.05, Dt / 2 - WT / 2 - 0.5, 0.44, 0.95, 't_brick_grey')
    M.box(0, Dt / 2 - 0.22, zf - 0.05, Wt, 0.44, 0.95, 't_brick_grey')
    M.box(0, Dt / 2 - 0.22, zf + 0.86, Wt, 0.58, 0.12, 't_stone_grey')
    # colliders: two piers and the bridge over the passage (the passage stays open)
    pier = GW_ / 2 - PW / 2 + 0.3
    for s in (-1, 1):
        M.collide(s * (GW_ / 2 - pier / 2), 0, -0.6, pier, GD_, zf + 0.6)
    M.collide(0, 0, PH, PW + 0.6, GD_, zf + 0.6 - PH)
    return zf, Wt, Dt


def gate(M, v):
    zf, Wt, Dt = gate_platform(M, v)
    for sx in (-1, 1):                           # banners on the end parapets, clear of the eaves
        for y in (-4.3, 5.5):                      # on the platform floor inside the end parapets
            flag(M, sx * (Wt / 2 - 0.95), y, zf + 0.3, 7.5, 't_cloth_red' if v == 0 else 't_cloth_ochre', yaw=math.pi / 2)
    if v == 0:                                     # five bays, two storeys, hip roof
        BW, BD, G = 5 * 3.8, 3 * 3.2, 2.0
        bxs, bys = grid(5, 3.8), grid(3, 3.2)
        z1 = terrace(M, BW + 2 * G + 1.6, BD + 2 * G + 1.4, zf, 0.5)
        hD = (BD + 2 * G + 3.4) / 2
        sk, br, OW, OD = storey(M, BW, BD, z1, 5.2, bxs, bys, ['win', 'win', 'door', 'win', 'win'],
                                ['win', 'door', 'door', 'door', 'win'], ['win', 'win', 'win'], 'skirt',
                                over=1.7, rh=5.6, tile='t_tile_dark', out=1.0, gallery=G, r=0.24,
                                u_top=1 - (BD / 2 + 0.6) / hD)
        eave_lanterns(M, br, OW, OD, (-5.7, 5.7), r=0.27)
        cw, cd, cz = sk['cap']
        M.box(0, 0, cz - 0.25, BW + 1.8, BD + 1.8, 0.4, 't_timber_dark')
        e1, e2 = (BW + 1.8) / 2 - 0.12, (BD + 1.8) / 2 - 0.12
        rail(M, [(-e1, -e2), (e1, -e2), (e1, e2), (-e1, e2)], cz + 0.15, h=1.0)
        z2 = cz + 0.15
        mr, b2, _, _ = storey(M, BW, BD, z2, 4.7, bxs, bys, ['tall', 'tall', 'door', 'tall', 'tall'],
                              ['tall', 'tall', 'door', 'tall', 'tall'], ['tall', None, 'tall'], 'hip',
                              over=2.3, rh=5.4, tile='t_tile_dark', out=1.1, lit=True, r=0.24)
        with M.side(BW, BD, 0):                    # the gate's name board under the eave
            T.signboard(M, 0, b2['foot'] - 2.05, 1.15, 1.8, r=random.Random(11), vertical=True, chars=3)
        eave_lanterns(M, b2, BW, BD, (-5.7, 5.7), r=0.24)
        M.collide(0, 0, zf, OW + 1.0, OD + 1.0, mr['top'] - zf)
    else:                                          # five bays, one tall storey, double-eaved xieshan roof
        BW, BD, G = 5 * 3.4, 3 * 3.0, 1.9
        bxs, bys = grid(5, 3.4), grid(3, 3.0)
        z1 = terrace(M, BW + 2 * G + 1.6, BD + 2 * G + 1.4, zf, 0.5)
        hD = (BD + 2 * G + 3.2) / 2
        sk, br, OW, OD = storey(M, BW, BD, z1, 5.6, bxs, bys, ['win', 'win', 'door', 'win', 'win'],
                                ['win', 'door', 'door', 'door', 'win'], ['win', 'door', 'win'], 'skirt', over=1.6, rh=5.2,
                                tile='t_tile_green', out=0.95, gallery=G, r=0.24, u_top=1 - (BD / 2 + 0.05) / hD)
        eave_lanterns(M, br, OW, OD, (-3.4, 3.4), r=0.27)
        cw, cd, cz = sk['cap']
        # the clerestory between the two eaves, then the upper roof
        hc = 3.2
        z2 = cz + hc
        mr = roof(M, 'xieshan', 0, 0, z2, BW + 4.4, BD + 4.4, 5.0, tile='t_tile_green', over=2.2, orn_m='t_glaze_green')
        b2 = brackets(M, BW, BD, z2, mr['slope'], out=1.05, xs=bxs, ys=bys)
        M.box(0, 0, cz - 0.3, BW, BD, hc + 0.35, 't_plaster_white')
        with batch(M):
            for x in bxs:
                for sy in (-1, 1):
                    M.cyl(x, sy * BD / 2, cz - 0.3, 0.24, hc + 0.35, 't_red', n=12)
            for y in bys[1:-1]:
                for sx in (-1, 1):
                    M.cyl(sx * BW / 2, y, cz - 0.3, 0.24, hc + 0.35, 't_red', n=12)
        hop = b2['foot'] - cz - 0.1
        if hop > 0.6:                              # lit paper panels in red frames between the columns
            zs, hh = cz + 0.45, min(1.3, hop - 0.75)
            for s in range(4):
                with M.side(BW, BD, s):
                    cs = bxs if s % 2 == 0 else bys
                    with batch(M):
                        for a, b in zip(cs, cs[1:]):
                            M.box((a + b) / 2, -0.04, zs - 0.12, b - a - 0.9, 0.12, hh + 0.24, 't_red_dull')
                    with batch(M):
                        for a, b in zip(cs, cs[1:]):
                            M.box((a + b) / 2, -0.07, zs, b - a - 1.2, 0.1, hh, 't_paper_lit')
        with M.side(BW, BD, 0):
            T.signboard(M, 0, b2['foot'] - 1.15, 2.6, 1.0, r=random.Random(23), chars=3)
        # watch boxes on the two field-side corners of the platform
        for sx in (-1, 1):
            with M.at(sx * (Wt / 2 - 1.9), -Dt / 2 + 2.0, 0):
                M.box(0, 0, zf - 0.05, 2.4, 2.4, 2.55, 't_plaster_white')
                M.box(0, 0, zf - 0.05, 2.46, 2.46, 0.5, 't_red_dull')
                columns(M, [(a * 1.2, b * 1.2) for a in (-1, 1) for b in (-1, 1)], zf, 2.5, r=0.13)
                with M.side(2.4, 2.4, 0):
                    M.box(0, -0.02, zf + 1.0, 1.0, 0.1, 0.9, 't_dark')
                roof(M, 'pyramid', 0, 0, zf + 2.5, 3.8, 3.8, 1.7, tile='t_tile_green', over=0.7, res=0)
        M.collide(0, 0, zf, OW + 1.0, OD + 1.0, mr['top'] - zf)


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
    for x, z, yaw in ((R, R, 0.0), (-R, R, 0.0), (R, -R, 180.0), (-R, -R, 180.0)):
        a = math.radians(yaw) / 2
        out.append({'m': 'city1/wtower_1.glb', 'p': [x, 4.0, z], 'q': [0.0, round(math.sin(a), 6), 0.0, round(math.cos(a), 6)],
                    's': [1, 1, 1]})
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'place':
        ps = placements()
        json.dump({'models': ps}, open(os.path.join(HERE, 'extras_walls.json'), 'w'), indent=0)
        print('extras_walls.json: %d placements' % len(ps))
