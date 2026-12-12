"""Dunhuang's showpiece landmarks (agent E): the palace, the city hall
(yamen), the Buddhist temple and the jade temple.

Each stands where the old city had a building of that name (layout.py
places them by name) and keeps that building's walk-through plan: the
colliders are copied from pc/assets/architecture/architecture.json
(keep_plan), and the new masonry fills exactly the old platform / wall /
hall boxes, so roads, gates and courts stay where the game expects them.  A
few statues and lanterns add small colliders of their own beside the old
ones.

The designs are this project's own, in a general Tang manner: tiered stone
terraces with sumeru mouldings and balustrades, red columns on stone bases,
dougong bracket bands, lattice doors and moon windows, sweeping roofs with
owl-tail ridge ends, glazed tiles, bronze cauldrons and censers, stone
lanterns, steles, dharani pillars, lions, banners and paper lanterns.
Front of every model is -y (+z in the game).

Parts are merged in small groups (`grouped`) before they meet the whole
model, which keeps the exact boolean quick on these big models.
"""
import math, os, json, copy, random
from contextlib import contextmanager
import bpy
import tang as T
import citylib as L

TAU = 2 * math.pi
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = json.load(open(os.path.join(HERE, '..', '..', '..', 'pc', 'assets', 'architecture', 'architecture.json')))


def keep_plan(M, old):
    """Take over the walk-through plan (colliders) of the building this one replaces."""
    M.colliders = copy.deepcopy(OLD[old]['colliders'])


@contextmanager
def grouped(M):
    """Everything made inside is unioned into one solid per kind (add, cut,
    insert) before it joins the model."""
    n0 = {k: len(v) for k, v in M.parts.items()}
    try:
        yield
    finally:
        for k, lst in M.parts.items():
            new = lst[n0[k]:]
            if len(new) > 1:
                base = new[0]
                bpy.context.scene.collection.objects.link(base)
                M._union(base, new[1:], 'UNION')
                bpy.context.scene.collection.objects.unlink(base)
                del lst[n0[k]:]
                lst.append(base)


# ------------------------------------------------------------------ masonry
def sumeru(M, cx, cy, W, D, h, m='t_stone', band='t_stone', top='t_paving', foot=0.13, posts=2.6, skip=(),
           post_m=None, sink=0.9, z0=0.0):
    """A sumeru base W x D, h high on z0: the core fills the footprint
    exactly, a foot moulding and a cornice stand `foot` proud, and small
    pilasters divide the waist into panels.  skip: [(side, x0, x1)]
    stretches of a side's waist with no pilasters (where stairs meet it).
    Returns the top's z."""
    with grouped(M), M.at(cx, cy, z0):
        M.box(0, 0, -sink, W, D, h + sink, m, mt=top)
        fh = min(0.32, h * 0.2)
        M.box(0, 0, -sink, W + 2 * foot, D + 2 * foot, sink + fh, band)
        M.frustum(0, 0, fh - 0.02, W + 2 * foot, D + 2 * foot, W + 0.03, D + 0.03, 0.12, band)
        ch = min(0.26, h * 0.2)
        M.box(0, 0, h - ch, W + 2 * foot, D + 2 * foot, ch, band, mt=top)
        M.frustum(0, 0, h - ch - 0.12, W + 0.03, D + 0.03, W + 2 * foot, D + 2 * foot, 0.13, band)
        wz0, wz1 = fh + 0.1, h - ch - 0.12
        if posts and wz1 - wz0 > 0.2:
            for s in range(4):
                ln = M.side_len(W, D, s)
                n = max(1, int(round(ln / posts)))
                with M.side(W, D, s):
                    for i in range(n + 1):
                        px = -ln / 2 + ln * i / n
                        if any(s == ss and a - 0.2 < px < b + 0.2 for ss, a, b in skip):
                            continue
                        M.box(px, -0.02, wz0 - 0.02, 0.2, 0.1, wz1 - wz0 + 0.04, post_m or band)
    return z0 + h


def flight(M, x, y_edge, z0, z1, w, run, m='t_stone', cheek='t_stone', cheek_w=0.34, rail=None, rail_h=0.85,
           ramp=None):
    """Steps leaving a platform edge at y_edge (top z1) down to z0 towards -y,
    w wide between two sloping cheek walls.  rail: material of a balustrade on
    the cheeks.  ramp = (width, material): a carved slab up the middle (the
    flights then run either side of it).  Returns the outer foot's y."""
    n = max(2, int(round((z1 - z0) / 0.18)))
    L_ = (n - 1) * run
    yf = y_edge - L_
    rw = ramp[0] if ramp else 0.0
    with grouped(M):
        for k in range(1, n):
            ln = (n - k) * run
            zt = z0 + (z1 - z0) * k / n
            if ramp:
                fw = (w - rw) / 2
                for s in (-1, 1):
                    M.box(x + s * (rw / 2 + fw / 2), y_edge - ln / 2 + 0.05, z0 - 0.3, fw + 0.02, ln + 0.1, zt - z0 + 0.3, m)
            else:
                M.box(x, y_edge - ln / 2 + 0.05, z0 - 0.3, w, ln + 0.1, zt - z0 + 0.3, m)
        for s in (-1, 1):                              # cheeks (chuidai): sloping walls along both sides
            cx = x + s * (w / 2 + cheek_w / 2)
            M.prism([(y_edge + 0.1, z0 - 0.3), (y_edge + 0.1, z1 + 0.12), (yf - 0.25, z0 + 0.12), (yf - 0.25, z0 - 0.3)],
                    cx - cheek_w / 2, cx + cheek_w / 2, cheek, axis='x')
            if rail:
                pts = [(cx, yf - 0.1, z0 + 0.12), (cx, y_edge + 0.05, z1 + 0.12)]
                T.sweep(M, pts, 0.14, rail_h, rail, sink=-(rail_h - 0.12))
                T.sweep(M, pts, 0.1, rail_h * 0.42 + 0.1, rail, sink=-(rail_h * 0.42))
                nps = max(2, int(round(L_ / 1.9)) + 1)
                for i in range(nps):
                    f = i / (nps - 1)
                    py = yf + (y_edge - yf) * f
                    pz = z0 + 0.12 + (z1 - z0) * f
                    M.box(cx, py, pz - 0.1, 0.17, 0.17, rail_h + 0.12, rail)
                    M.frustum(cx, py, pz + rail_h, 0.2, 0.2, 0.0, 0.0, 0.24, rail)
                M.box(cx, yf - 0.1, z0 - 0.05, 0.32, 0.32, rail_h * 0.7, rail)          # drum stone at the foot
                M.lathe(cx, yf - 0.1, [(0.17, 0), (0.18, 0.1), (0, 0.3)], rail, n=6, z=z0 + rail_h * 0.7 - 0.05)
        if ramp:
            rm = ramp[1]
            M.prism([(y_edge + 0.1, z0 - 0.3), (y_edge + 0.1, z1 + 0.02), (yf - 0.1, z0 + 0.06), (yf - 0.1, z0 - 0.3)],
                    x - rw / 2, x + rw / 2, rm, axis='x')
            nb = 4                                     # relief: cloud bands up the slab
            ya, za, yb, zb = yf - 0.1, z0 + 0.06, y_edge + 0.1, z1 + 0.02

            def band(xc, wd, yc, ln):
                # a low wedge on the slab: its face leans back up the slope, so it catches the
                # light (an upright face, turned away from the sun, read as a black slot)
                zs = lambda y: za + (y - ya) * (zb - za) / (yb - ya)
                y0, y1 = yc - ln / 2, yc + ln / 2
                M.prism([(y0 - 0.12, zs(y0 - 0.12) - 0.06), (y1, zs(y1) - 0.06), (y1, zs(y1) + 0.1), (y0 + 0.1, zs(y0 + 0.1) + 0.1)],
                        xc - wd / 2, xc + wd / 2, rm, axis='x')
            for i in range(nb):
                f = (i + 0.6) / (nb + 0.4)
                py = yf + (y_edge - yf) * f
                band(x, rw * 0.7, py, 0.32)
                band(x + (0.25 if i % 2 else -0.25) * rw, rw * 0.3, py + 0.4, 0.5)
    return yf


def goulan(M, x0, x1, y, z, h=0.95, m='t_marble', step=2.0, post=0.19, gaps=(), vases=False, pearl=False):
    """A balustrade along x from x0 to x1 at y on z: posts with pointed (or
    pearl) caps, a base rail, a panel with a coping, a hand rail, and
    baluster blocks.  gaps: [(a, b)] stretches left open."""
    segs = [(x0, x1)]
    for a, b in gaps:
        nxt = []
        for s0, s1 in segs:
            if b <= s0 or a >= s1:
                nxt.append((s0, s1))
                continue
            if a > s0 + 0.3:
                nxt.append((s0, a))
            if b < s1 - 0.3:
                nxt.append((b, s1))
        segs = nxt
    zp = z + 0.14 + h * 0.38
    for s0, s1 in segs:
        ln = s1 - s0
        if ln < 0.4:
            continue
        mid = (s0 + s1) / 2
        n = max(1, int(round(ln / step)))
        M.box(mid, y, z - 0.06, ln, 0.24, 0.2, m)                          # base rail
        M.box(mid, y, z + 0.1, ln, 0.08, h * 0.38 + 0.06, m)               # panel
        M.box(mid, y, zp - 0.02, ln, 0.16, 0.08, m)                        # panel coping
        M.box(mid, y, z + h - 0.2, ln, 0.13, 0.1, m)                       # hand rail
        for i in range(n + 1):
            px = s0 + ln * i / n
            M.box(px, y, z - 0.04, post, post, h + 0.02, m)
            if pearl:
                M.lathe(px, y, [(post * 0.6, 0), (post * 0.68, 0.07), (post * 0.45, 0.16), (0, 0.32)], m, n=6,
                        z=z + h - 0.03)
            else:
                M.frustum(px, y, z + h - 0.03, post * 1.1, post * 1.1, 0.0, 0.0, 0.26, m)
            if i < n and vases:
                for f in (0.33, 0.67):
                    M.box(px + ln / n * f, y, zp, 0.11, 0.1, z + h - 0.2 - zp + 0.02, m)
            elif i < n:
                M.box(px + ln / n * 0.5, y, zp, 0.12, 0.1, z + h - 0.2 - zp + 0.02, m)


def goulan_rect(M, cx, cy, W, D, z, gaps=None, inset=0.2, sides=(0, 1, 2, 3), **kw):
    """A balustrade round a W x D platform top (z), set `inset` in from its
    edge.  gaps = {side: [(a, b)]} in that side's own x."""
    gaps = gaps or {}
    with grouped(M), M.at(cx, cy):
        for s in sides:
            ln = M.side_len(W, D, s)
            with M.side(W, D, s):
                goulan(M, -ln / 2 + inset, ln / 2 - inset, inset, z, gaps=gaps.get(s, ()), **kw)


def wall_run(M, x0, x1, y, h, t=1.0, m='t_plaster_rose', base='t_stone_grey', tile='t_tile_grey', eave=0.45, sink=0.8,
             piers=6.0):
    """A compound wall along x (x0..x1) at y, h tall: a stone footing, plaster
    body with shallow piers, a tiled coping."""
    ln = x1 - x0
    mid = (x0 + x1) / 2
    with grouped(M):
        M.box(mid, y, -sink, ln, t, h + sink, m)
        M.box(mid, y, -sink, ln + 0.1, t + 0.16, sink + 0.6, base)
        n = max(1, int(round(ln / piers)))
        for i in range(1, n):
            px = x0 + ln * i / n
            M.box(px, y, 0.4, 0.5, t + 0.12, h - 0.75, m)
        zc = h - 0.12
        M.box(mid, y, zc - 0.1, ln + 0.05, t + 0.2, 0.2, 't_timber_dark')
        hw = t / 2 + eave
        with M.at(0, y, 0):
            M.prism([(-hw, zc), (hw, zc), (hw, zc + 0.12), (0.0, zc + 0.62), (-hw, zc + 0.12)], x0 - 0.05, x1 + 0.05,
                    tile, axis='x', mb='t_timber_dark', mend='t_ridge')
            M.box(mid, 0, zc + 0.5, ln + 0.1, 0.22, 0.24, 't_ridge')


# ------------------------------------------------------------------ timber
def geshan(M, x, z, w, h, leaves=4, frame='t_red', panel='t_red', paper='t_paper', bars=3, lit=False):
    """Lattice doors (geshan) filling a w x h opening in a wall frame: stiles,
    rails, a solid lower panel, upright lattice over paper above."""
    paper = 't_paper_lit' if lit else paper
    M.box(x, 0.1, z + 0.02, w, 0.6, h, 't_dark', k='cut')
    M.box(x, 0.35, z, w + 0.06, 0.14, h + 0.06, paper, k='ins')
    for s in (-1, 1):
        M.box(x + s * (w / 2 + 0.07), -0.03, z - 0.02, 0.14, 0.18, h + 0.16, frame)
    M.box(x, -0.03, z + h, w + 0.28, 0.18, 0.16, frame)
    M.box(x, -0.05, z - 0.06, w + 0.3, 0.26, 0.12, frame)                  # threshold
    lw = w / leaves
    for i in range(leaves + 1):
        M.box(x - w / 2 + lw * i, 0.22, z, 0.09, 0.16, h + 0.02, frame, k='ins')
    zp = z + h * 0.34
    M.box(x, 0.25, z, w + 0.02, 0.1, h * 0.34, panel, k='ins')                    # lower panels
    for zz in (zp, z + h * 0.97 - 0.04, z + h * 0.62):
        M.box(x, 0.22, zz - 0.04, w + 0.02, 0.15, 0.08, frame, k='ins')
    for i in range(leaves):
        lx = x - w / 2 + lw * (i + 0.5)
        for j in range(bars):
            bx = lx - lw / 2 + lw * (j + 0.5) / bars
            M.box(bx, 0.26, zp, 0.05, 0.1, h * 0.63, frame, k='ins')


def round_window(M, x, z, r, frame='t_timber_dark', paper='t_paper', ring='t_jade', n=16, bars=5, lit=False):
    """A moon window (radius r, centre height z) in a wall frame: a carved
    ring proud of the wall, a lattice of rods over paper."""
    paper = 't_paper_lit' if lit else paper
    circ = [(x + r * math.cos(TAU * i / n), z + r * math.sin(TAU * i / n)) for i in range(n)]
    ro = [(x + (r + 0.16) * math.cos(TAU * i / n), z + (r + 0.16) * math.sin(TAU * i / n)) for i in range(n)]
    M.prism(ro, -0.07, 0.05, ring)
    M.prism(circ, -0.3, 0.3, 't_dark', k='cut')
    M.box(x, 0.32, z - r - 0.05, 2 * r + 0.1, 0.1, 2 * r + 0.1, paper, k='ins')
    for j in range(bars):
        bx = x - r + 2 * r * (j + 0.5) / bars
        hh = math.sqrt(max(0.0, r * r - (bx - x) ** 2)) + 0.05
        M.box(bx, 0.24, z - hh, 0.05, 0.12, 2 * hh, frame, k='ins')
    for zz in (z - r * 0.35, z + r * 0.35):
        ww = math.sqrt(max(0.0, r * r - (zz - z) ** 2)) + 0.05
        M.box(x, 0.24, zz - 0.025, 2 * ww, 0.12, 0.05, frame, k='ins')


def columned_hall(M, xs, ys, z0, plate, wall='t_plaster_white', porch=True, door_bays=(), door_kind='geshan',
                  back_windows=True, col_r=0.22, col_m='t_red', dado='t_brick_grey', hb=0.75, lit=False,
                  frame='t_red', window_kind='bars', moon=(), sill=1.0, round_cols=True, gap=0.2, back_bays=None,
                  ring='t_jade'):
    """A hall on a grid of column lines xs (left to right) and ys (ys[0] the
    front): red columns on stone bases round the edge (pilasters when not
    round_cols), a solid walled body (from ys[1] when there is a front
    porch), lattice (or plank) doors in door_bays, moon windows in the bays
    listed in moon, lattice windows over a brick dado elsewhere on the front,
    windows at the back.  The walls rise to the plate; columns stop under
    the bracket band's architrave (plate - hb - 0.26).  Returns the column
    tops' z."""
    x0, x1, y1 = xs[0], xs[-1], ys[-1]
    ye = ys[1] if porch else ys[0]
    cx = (x0 + x1) / 2
    W, De = x1 - x0, y1 - ye
    cye = (ye + y1) / 2
    zb = plate - hb
    ctop = zb - 0.2
    with grouped(M):
        M.box(cx, cye, z0 - 0.05, W, De, plate - z0 + 0.1, wall)
        if dado:
            M.box(cx, cye, z0 - 0.05, W + 0.08, De + 0.08, 0.95, dado)
        pts = set()
        for x in xs:
            pts.add((x, ys[0]))
            pts.add((x, y1))
            if porch:
                pts.add((x, ye))
        for y in ys:
            pts.add((x0, y))
            pts.add((x1, y))
        for x, y in sorted(pts):
            if round_cols or (porch and y == ys[0]):
                T.column(M, x, y, z0, ctop - z0, r=col_r, m=col_m, n=8)
            else:
                M.box(x, y, z0 - 0.04, 2 * col_r + 0.06, 2 * col_r + 0.06, ctop - z0, col_m)
        if porch:
            for x in xs:                                       # tie beams from the porch columns to the wall
                M.box(x, (ys[0] + ye) / 2, ctop - 0.75, 0.2, ye - ys[0], 0.3, frame)
    hd = min(3.0, ctop - z0 - 0.6)                             # door height
    with M.at(cx, cye):
        with M.side(W, De, 0):
            for i in range(len(xs) - 1):
                bx = (xs[i] + xs[i + 1]) / 2 - cx
                bw = xs[i + 1] - xs[i] - 2 * col_r - 0.32
                with grouped(M):
                    if i in door_bays:
                        if door_kind == 'geshan':
                            geshan(M, bx, z0, bw, hd, leaves=4 if bw > 2.2 else 2, frame=frame,
                                   lit=lit and abs(bx) < 0.1)
                        else:
                            T.door(M, bx, min(bw, 2.6), hd, leaf='t_red_dull', z=z0, studs=4, frame=frame)
                    elif i in moon:
                        rr = min(bw / 2 - 0.12, (hd - sill) * 0.5)
                        round_window(M, bx, z0 + sill + rr, rr, lit=lit, ring=ring)
                    else:
                        T.lattice_window(M, bx, z0 + sill, bw - 0.1, hd - sill - 0.15, window_kind, frame=frame, gap=gap)
            M.box(0, -0.03, z0 + hd + 0.25, W + 0.1, 0.12, 0.22, frame)           # lintel beam
        if back_windows:
            with M.side(W, De, 2):
                n = len(xs) - 1
                bays = back_bays if back_bays is not None else [i for i in range(n) if not (n > 3 and i in (0, n - 1))]
                for i in bays:
                    bx = (xs[i] + xs[i + 1]) / 2 - cx
                    bw = xs[i + 1] - xs[i] - 2 * col_r - 0.4
                    with grouped(M):
                        T.lattice_window(M, -bx, z0 + sill + 0.2, bw * 0.8, hd - sill - 0.4, window_kind, frame=frame,
                                         gap=gap)
                M.box(0, -0.03, z0 + hd + 0.25, W + 0.1, 0.12, 0.22, frame)
        for s in (1, 3):
            with M.side(W, De, s):
                M.box(0, -0.03, z0 + hd + 0.25, De + 0.1, 0.12, 0.22, frame)
    return ctop


def eaves(M, cx, cy, w, d, plate, kind, over, h, tile, step=1.5, out=0.55, hb=0.75, paint='t_green_lac',
          beam='t_red', orn=None, ridge='t_ridge', u_top=0.55, u_gable=0.5, res=1, **kw):
    """Bracket band round a w x d column rectangle (plate z) and the roof over
    it, eaves `over` beyond.  Returns the roof's info."""
    with grouped(M):
        info = T.roof(M, kind, cx, cy, plate, w + 2 * over, d + 2 * over, h, tile=tile, over=over, orn_m=orn, ridge=ridge,
                      u_top=u_top, u_gable=u_gable, res=res, **kw)
    with grouped(M), M.at(cx, cy):
        T.bracket_band(M, w, d, plate, step=step, out=out, slope=info['slope'], hb=hb, paint=paint, beam=beam)
    return info


def plaque(M, x, z, w, h, frame='t_blue_lac', m='t_black_lac', glyph='t_gild', seed=3, chars=3, y=0.0, vertical=False):
    """A name board in a wall frame (foot at z), standing `y` out."""
    with grouped(M), M.at(0, y, 0):
        T.signboard(M, x, z, w, h, r=random.Random(seed), m=m, glyph=glyph, frame=frame, chars=chars, vertical=vertical)


def lanterns(M, xs, y, z, r=0.26):
    with grouped(M):
        for x in xs:
            T.lantern(M, x, y, z, r=r)


# ------------------------------------------------------------------ props
def lion(M, x, y, z, s=1.0, m='t_stone_grey', paw=1, yaw=0.0):
    """A seated guardian lion facing -y on a block pedestal whose top is z
    (the pedestal itself is not made here); paw +1 rests a ball under the
    right paw, -1 under the left."""
    with grouped(M), M.at(x, y, z, yaw):
        M.box(0, 0.0, -0.05, 0.95 * s, 1.35 * s, 0.14 * s, m)                    # plinth slab
        M.frustum(0, 0.28 * s, 0.05, 0.78 * s, 0.7 * s, 0.6 * s, 0.5 * s, 0.55 * s, m)     # haunches
        M.frustum(0, -0.05 * s, 0.05, 0.62 * s, 0.6 * s, 0.56 * s, 0.42 * s, 1.05 * s, m, oy=-0.08 * s)   # chest
        for sx in (-1, 1):
            M.box(sx * 0.19 * s, -0.36 * s, 0.05, 0.17 * s, 0.22 * s, 0.82 * s, m)       # forelegs
            M.box(sx * 0.19 * s, -0.43 * s, 0.05, 0.2 * s, 0.24 * s, 0.12 * s, m)        # paws
            M.box(sx * 0.33 * s, 0.25 * s, 0.05, 0.14 * s, 0.6 * s, 0.32 * s, m)         # hind legs
        M.frustum(0, -0.12 * s, 0.82 * s, 0.74 * s, 0.6 * s, 0.6 * s, 0.5 * s, 0.6 * s, m)  # mane
        for sx in (-1, 0, 1):
            M.box(sx * 0.21 * s, -0.18 * s, 1.32 * s, 0.16 * s, 0.38 * s, 0.2 * s, m)  # curls on top
        M.box(0, -0.42 * s, 0.95 * s, 0.46 * s, 0.26 * s, 0.36 * s, m)                # face
        M.box(0, -0.58 * s, 0.93 * s, 0.32 * s, 0.14 * s, 0.2 * s, m)                 # muzzle
        for sx in (-1, 1):
            M.box(sx * 0.12 * s, -0.56 * s, 1.12 * s, 0.1 * s, 0.06 * s, 0.07 * s, 't_dark')   # eyes
            M.box(sx * 0.3 * s, -0.3 * s, 1.18 * s, 0.12 * s, 0.14 * s, 0.14 * s, m)        # ears
        M.prism([(0.25 * s, 0.05), (0.5 * s, 0.05), (0.62 * s, 0.4 * s), (0.5 * s, 0.75 * s), (0.36 * s, 0.6 * s),
                 (0.42 * s, 0.35 * s)], -0.09 * s, 0.09 * s, m, axis='x')                  # tail curl
        bx = paw * 0.2 * s
        M.lathe(bx, -0.5 * s, [(0.001, 0), (0.14 * s, 0.05 * s), (0.17 * s, 0.17 * s), (0.14 * s, 0.29 * s),
                               (0.0, 0.34 * s)], m, n=8, z=0.04)
        M.box(bx, -0.48 * s, 0.3 * s, 0.2 * s, 0.24 * s, 0.1 * s, m)


def lion_pedestal(M, x, y, w, d, h, m='t_stone', band='t_stone_grey', yaw=0.0):
    with grouped(M), M.at(x, y, 0, yaw):
        M.box(0, 0, -0.4, w + 0.14, d + 0.14, 0.55, band)
        M.box(0, 0, 0.1, w, d, h - 0.25, m)
        M.box(0, 0, h - 0.2, w + 0.12, d + 0.12, 0.2, band)
    return h


def ding(M, x, y, z, r=0.85, m='t_bronze'):
    """A bronze tripod cauldron standing on z."""
    with grouped(M):
        for i in range(3):
            a = TAU * i / 3 + TAU / 4
            lx, ly = x + 0.6 * r * math.cos(a), y + 0.6 * r * math.sin(a)
            M.lathe(lx, ly, [(0.13 * r, 0), (0.1 * r, 0.25 * r), (0.15 * r, 0.6 * r)], m, n=6, z=z)
        zb = z + 0.5 * r
        M.lathe(x, y, [(0.45 * r, 0), (0.85 * r, 0.12 * r), (0.98 * r, 0.42 * r), (0.95 * r, 0.78 * r), (1.05 * r, 0.86 * r),
                       (1.05 * r, 0.94 * r), (0.9 * r, 0.94 * r), (0.85 * r, 0.6 * r), (0.0, 0.5 * r)], m, n=12, z=zb)
        M.lathe(x, y, [(0.99 * r, 0), (1.0 * r, 0.1 * r)], 't_gild', n=12, z=zb + 0.6 * r)        # band
        for sx in (-1, 1):                                          # upright loop handles on the rim
            hx = x + sx * 0.8 * r
            M.box(hx, y - 0.22 * r, zb + 0.8 * r, 0.1 * r, 0.1 * r, 0.5 * r, m)
            M.box(hx, y + 0.22 * r, zb + 0.8 * r, 0.1 * r, 0.1 * r, 0.5 * r, m)
            M.box(hx, y, zb + 1.22 * r, 0.1 * r, 0.54 * r, 0.1 * r, m)
        for sy in (-1, 1):                                          # masks on the belly
            M.box(x, y + sy * 0.93 * r, zb + 0.3 * r, 0.36 * r, 0.14 * r, 0.26 * r, 't_gild')


def censer(M, x, y, z, s=1.0, m='t_bronze', tile=None, light=True, n=12):
    """A large incense burner standing on z: a round tripod bowl with a lid
    carrying a little pagoda roof and a pearl."""
    with grouped(M):
        for i in range(3):
            a = TAU * i / 3 + TAU / 4
            M.lathe(x + 0.48 * s * math.cos(a), y + 0.48 * s * math.sin(a),
                    [(0.12 * s, 0), (0.08 * s, 0.3 * s), (0.13 * s, 0.55 * s)], m, n=6, z=z)
        zb = z + 0.45 * s
        M.lathe(x, y, [(0.35 * s, 0), (0.72 * s, 0.12 * s), (0.82 * s, 0.38 * s), (0.78 * s, 0.6 * s), (0.88 * s, 0.68 * s),
                       (0.88 * s, 0.76 * s), (0.0, 0.76 * s)], m, n=n, z=zb)
        for sx in (-1, 1):
            M.box(x + sx * 0.82 * s, y, zb + 0.6 * s, 0.24 * s, 0.4 * s, 0.1 * s, m)
            M.box(x + sx * 0.92 * s, y, zb + 0.6 * s, 0.1 * s, 0.4 * s, 0.45 * s, m)
        zl = zb + 0.74 * s
        M.lathe(x, y, [(0.6 * s, 0), (0.6 * s, 0.32 * s), (0.5 * s, 0.36 * s)], m, n=n, z=zl)
        for i in range(6):                         # glowing embers through the pierced lid
            a = TAU * (i + 0.5) / 6
            M.box(x + 0.57 * s * math.cos(a), y + 0.57 * s * math.sin(a), zl + 0.1 * s, 0.16 * s, 0.14 * s, 0.14 * s,
                  't_fire', yaw=a)
        zr = zl + 0.34 * s
        T.roof(M, 'pyramid', x, y, zr, 1.5 * s, 1.5 * s, 0.6 * s, tile=tile or m, over=0.35 * s, t=0.08 * s, res=0,
               ridge=m, orn_m='t_gild', lift=0.12 * s, flare=0.08 * s, sweep_len=0.5 * s)
    if light:
        M.light(x, y, zl + 0.2 * s, (1.0, 0.55, 0.25), 5.0)


def stone_lantern(M, x, y, z, s=1.0, m='t_stone_grey', top='t_stone_grey', light=True):
    """A hexagonal stone lantern standing on z (about 2.4 s tall)."""
    a0 = TAU / 12
    with grouped(M):
        M.lathe(x, y, [(0.42 * s, 0), (0.42 * s, 0.16 * s), (0.3 * s, 0.24 * s), (0.14 * s, 0.3 * s)], m, n=6, z=z, a0=a0)
        M.lathe(x, y, [(0.12 * s, 0), (0.1 * s, 1.0 * s)], m, n=6, z=z + 0.25 * s, a0=a0)
        M.lathe(x, y, [(0.14 * s, 0), (0.34 * s, 0.12 * s), (0.36 * s, 0.22 * s)], m, n=6, z=z + 1.2 * s, a0=a0)
        zc = z + 1.42 * s
        M.lathe(x, y, [(0.26 * s, 0), (0.26 * s, 0.42 * s)], m, n=6, z=zc - 0.02, a0=a0)
        for i in range(3):
            a = TAU * i / 6
            M.box(x, y, zc + 0.06 * s, 0.22 * s, 0.56 * s, 0.28 * s, 't_paper_lit', yaw=a + math.pi / 2)
        M.lathe(x, y, [(0.2 * s, 0), (0.5 * s, 0.06 * s), (0.5 * s, 0.1 * s), (0.18 * s, 0.32 * s), (0.08 * s, 0.38 * s)],
                top, n=6, z=zc + 0.4 * s, a0=a0)
        M.lathe(x, y, [(0.1 * s, 0), (0.12 * s, 0.1 * s), (0.0, 0.26 * s)], top, n=6, z=zc + 0.76 * s, a0=a0)
    if light:
        M.light(x, y, zc + 0.2 * s, (1.0, 0.7, 0.4), 6.0)


def stele(M, x, y, w=0.85, d=0.45, h=2.8, m='t_stone_grey', tablet='t_black_lac', yaw=0.0):
    """A stone stele: a block base, a dark tablet in a stone frame, an arched
    crown with carved coils."""
    with grouped(M), M.at(x, y, 0, yaw):
        M.box(0, 0, -0.3, w + 0.12, d + 0.3, 0.62, m)
        M.frustum(0, 0, 0.3, w + 0.12, d + 0.3, w, d + 0.1, 0.12, m)
        th = h - 0.42 - 0.62
        M.box(0, 0, 0.4, w - 0.14, d - 0.16, th + 0.1, m)
        M.box(0, 0, 0.55, w - 0.34, d - 0.1, th - 0.3, tablet)
        zc = 0.4 + th
        n = 8
        arc = [(-w / 2, zc), (w / 2, zc)] + [(w / 2 * math.cos(math.pi * i / n), zc + 0.2 + 0.42 * math.sin(math.pi * i / n))
                                             for i in range(n + 1)]
        M.prism(arc, -d / 2 + 0.04, d / 2 - 0.04, m)
        for sx in (-1, 1):
            M.box(sx * w * 0.22, -d / 2 + 0.02, zc + 0.2, w * 0.3, 0.08, 0.22, m)
        M.box(0, -d / 2 + 0.02, zc + 0.08, w * 0.3, 0.08, 0.34, tablet)


def dharani(M, x, y, z=0.0, r=0.24, h=2.8, m='t_marble', cap='t_jade'):
    """An octagonal dharani pillar with canopy discs and a pearl top."""
    a0 = TAU / 16
    with grouped(M):
        M.lathe(x, y, [(r * 1.9, 0), (r * 1.9, 0.18), (r * 1.4, 0.3), (r * 1.15, 0.38)], m, n=8, z=z - 0.1, a0=a0)
        M.lathe(x, y, [(r, 0), (r, h * 0.5)], m, n=8, z=z + 0.25, a0=a0)
        zt = z + 0.25 + h * 0.5
        M.lathe(x, y, [(r * 0.9, -0.02), (r * 1.85, 0.12), (r * 1.6, 0.22), (r * 0.8, 0.26)], cap, n=8, z=zt, a0=a0)
        M.lathe(x, y, [(r * 0.75, 0), (r * 0.75, h * 0.2)], m, n=8, z=zt + 0.22, a0=a0)
        zt2 = zt + 0.22 + h * 0.2
        M.lathe(x, y, [(r * 0.7, -0.02), (r * 1.5, 0.1), (r * 1.3, 0.18), (r * 0.5, 0.24)], cap, n=8, z=zt2, a0=a0)
        M.lathe(x, y, [(r * 0.5, 0), (r * 0.62, 0.14), (r * 0.4, 0.3), (r * 0.5, 0.4), (0.0, 0.62)], 't_gild', n=8,
                z=zt2 + 0.2, a0=a0)


def flagpole(M, x, y, z, h=12.0, banner='t_cloth_red', trim='t_cloth_ochre', face=0.0):
    """A tall mast in two clamping stones with a long banner from a cross arm."""
    with grouped(M):
        for s in (-1, 1):
            M.box(x + s * 0.2, y, z - 0.2, 0.16, 0.6, 1.5, 't_stone_grey')
            M.frustum(x + s * 0.2, y, z + 1.28, 0.16, 0.6, 0.0, 0.3, 0.2, 't_stone_grey')
        M.box(x, y, z - 0.2, 0.62, 0.72, 0.3, 't_stone')
        M.cyl(x, y, z - 0.1, 0.12, h, 't_red', n=8, r1=0.08)
        M.lathe(x, y, [(0.12, 0), (0.16, 0.16), (0.06, 0.4), (0.0, 0.62)], 't_gild', n=8, z=z + h - 0.12)
        with M.at(x, y, 0, face):
            za = z + h - 1.0
            M.box(0.55, 0, za, 1.3, 0.1, 0.1, 't_timber_dark')
            M.box(0.6, 0, za - 4.6, 0.95, 0.06, 4.62, banner)
            M.box(0.6, 0, za - 4.95, 0.95, 0.06, 0.37, trim)
            for i in range(3):
                M.box(0.27 + 0.33 * i, 0, za - 5.45, 0.2, 0.05, 0.52, banner)
            M.box(0.6, 0, za - 0.15, 1.05, 0.09, 0.18, trim)


def drum_rack(M, x, y, z, r=0.62, yaw=0.0):
    """A big petition drum lying in a timber frame (its heads facing +-y)."""
    with grouped(M), M.at(x, y, z, yaw):
        n = 14
        L_ = r * 1.25
        pts = [(r * math.cos(TAU * i / n), r + 0.55 + r * math.sin(TAU * i / n)) for i in range(n)]
        M.prism(pts, -L_ / 2, L_ / 2, 't_red', mend='t_felt')
        pts2 = [(r * 1.05 * math.cos(TAU * i / n), r + 0.55 + r * 1.05 * math.sin(TAU * i / n)) for i in range(n)]
        for yy in (-L_ / 2 + 0.06, L_ / 2 - 0.06):
            M.prism(pts2, yy - 0.04, yy + 0.04, 't_timber_dark')
        for sx in (-1, 1):
            M.box(sx * (r + 0.12), 0, 0, 0.16, 0.5, 2 * r + 1.0, 't_timber_dark')
            M.box(sx * (r + 0.12), 0, 0, 0.36, 0.9, 0.12, 't_timber_dark')
        M.box(0, 0, 2 * r + 0.86, 2 * r + 0.6, 0.2, 0.16, 't_red')
        M.box(0, 0, r + 0.5, 2 * r + 0.3, 0.12, 0.1, 't_timber_dark')
        M.box(0, 0, 0, 2 * r + 0.3, 0.5, 0.1, 't_timber_dark')


def banner_strip(M, x, y, z, w=0.42, h=2.6, m='t_cloth_ochre', trim='t_cloth_red'):
    """A narrow temple banner (fan) hanging from z: a top bar, a cloth with
    two trims and two tails."""
    with grouped(M):
        M.box(x, y, z - 0.1, w + 0.14, 0.08, 0.14, 't_gild')
        M.box(x, y, z - h, w, 0.04, h - 0.06, m)
        M.box(x, y, z - h * 0.25, w + 0.02, 0.05, 0.12, trim)
        M.box(x, y, z - h * 0.75, w + 0.02, 0.05, 0.12, trim)
        for s in (-1, 1):
            M.box(x + s * w * 0.28, y, z - h - 0.5, w * 0.3, 0.035, 0.52, trim)


def spire(M, x, y, z, s=1.0, m='t_gild', rings=7):
    """A pagoda spire (xianglun) on z: a lotus base, stacked rings, a canopy
    and a pearl, turned as one solid."""
    p = [(0.5 * s, 0), (0.62 * s, 0.12 * s), (0.42 * s, 0.3 * s), (0.2 * s, 0.38 * s)]
    zz = 0.38 * s
    for i in range(rings):
        r = (0.36 - 0.02 * i) * s
        p += [(0.13 * s, zz), (r, zz + 0.04 * s), (r, zz + 0.12 * s), (0.13 * s, zz + 0.16 * s)]
        zz += 0.24 * s
    p += [(0.12 * s, zz), (0.5 * s, zz + 0.12 * s), (0.44 * s, zz + 0.2 * s), (0.12 * s, zz + 0.22 * s),
          (0.18 * s, zz + 0.36 * s), (0.2 * s, zz + 0.5 * s), (0.12 * s, zz + 0.64 * s), (0.0, zz + 0.95 * s)]
    with grouped(M):
        M.lathe(x, y, p, m, n=8, z=z - 0.15)


def corner_tower(M, x, y, h, s=3.0, tile='t_tile_green', m='t_earth_red'):
    """A watch pavilion on a square earth pier at a compound corner."""
    with grouped(M):
        M.box(x, y, -0.8, s, s, h + 0.8, m)
        M.box(x, y, -0.8, s + 0.16, s + 0.16, 1.4, 't_stone_grey')
        M.box(x, y, h - 0.05, s + 0.4, s + 0.4, 0.22, 't_stone')
        zc = h + 0.17
        c = s / 2 - 0.35
        for sx in (-1, 1):
            for sy in (-1, 1):
                M.box(x + sx * c, y + sy * c, zc - 0.05, 0.26, 0.26, 2.15, 't_red')
        for sx in (-1, 1):
            M.box(x + sx * c, y, zc + 2.0, 0.2, 2 * c + 0.3, 0.24, 't_red')
            M.box(x, y + sx * c, zc + 2.0, 2 * c + 0.3, 0.2, 0.24, 't_red')
            M.box(x, y + sx * c, zc, 2 * c, 0.1, 0.7, 't_red')
            M.box(x + sx * c, y, zc, 0.1, 2 * c, 0.7, 't_red')
        info = T.roof(M, 'pyramid', x, y, zc + 2.22, 2 * c + 2.2, 2 * c + 2.2, 1.6, tile=tile, over=1.05, res=0,
                      orn_m='t_gild')
    return info


def corridor(M, x0, y0, x1, y1, w=3.0, z=0.0, h=2.9, tile='t_tile_green', step=2.8, ends=(True, True), lamp=True):
    """A covered walk on red columns from (x0, y0) to (x1, y1), w wide, its
    floor a low stone kerb on z, a gabled roof along it."""
    ln = math.hypot(x1 - x0, y1 - y0)
    a = math.atan2(y1 - y0, x1 - x0)
    with grouped(M), M.at((x0 + x1) / 2, (y0 + y1) / 2, 0, a):
        M.box(0, 0, z - 0.4, ln + 0.4, w + 0.4, 0.62, 't_stone', mt='t_paving')
        zf = z + 0.22
        n = max(1, int(round(ln / step)))
        c = w / 2 - 0.25
        for i in range(n + 1):
            if (i == 0 and not ends[0]) or (i == n and not ends[1]):
                continue
            px = -ln / 2 + ln * i / n
            for sy in (-1, 1):
                T.column(M, px, sy * c, zf, h, r=0.14, base='t_stone', cap='t_timber_dark', n=6)
        for sy in (-1, 1):
            M.box(0, sy * c, zf + h - 0.3, ln + 0.3, 0.2, 0.32, 't_red')
            M.box(0, sy * (c + 0.12), zf + h - 0.26, ln, 0.08, 0.14, 't_green_lac')
        for i in range(n + 1):
            px = -ln / 2 + ln * i / n
            M.box(px, 0, zf + h - 0.04, 0.2, 2 * c + 0.2, 0.26, 't_red')              # cross beams
        zc = zf + h + 0.2
        hw = w / 2 + 0.75
        M.prism([(-hw, zc - 0.25), (hw, zc - 0.25), (hw, zc - 0.1), (0.0, zc + 1.05), (-hw, zc - 0.1)],
                -ln / 2 - 0.6, ln / 2 + 0.6, tile, axis='x', mb='t_timber_dark', mend='t_red_dull')
        M.box(0, 0, zc + 0.92, ln + 1.3, 0.26, 0.26, 't_ridge')
        if lamp:
            T.lantern(M, 0, 0, zf + h - 0.02, r=0.18)


# ------------------------------------------------------------------ the city hall (yamen)
def hall(M):
    """The city hall: a seven-bay hall with a front porch and a big
    hip-and-gable roof on a sumeru platform, its front terrace closed by a
    walled forecourt with a roofed gate, flagpoles, a petition drum, stone
    lanterns, and guardian lions at the foot of the steps."""
    PW, PD, PH = 28.2, 20.2, 1.6
    yf = -PD / 2
    sumeru(M, 0, 0, PW, PD, PH, m='t_stone', band='t_stone', top='t_paving', skip=[(0, -3.4, 3.4)])
    flight(M, 0, yf, 0.0, PH, 5.3, 0.294, m='t_stone', cheek='t_stone', cheek_w=0.35, rail='t_stone', rail_h=0.7)
    # balustrade: the back, and the sides behind the forecourt
    with grouped(M):
        with M.side(PW, PD, 2):
            goulan(M, -PW / 2 + 0.25, PW / 2 - 0.25, 0.25, PH, m='t_stone', step=2.3)
        for s in (1, 3):
            with M.side(PW, PD, s):
                a, b = (-PD / 2 + 6.8, PD / 2 - 0.25) if s == 1 else (-PD / 2 + 0.25, PD / 2 - 6.8)
                goulan(M, a, b, 0.25, PH, m='t_stone', step=2.3)
    # forecourt walls
    gw, gd = 4.6, 2.3                                          # gate columns: x +-2.3, y -9.75 .. -7.45
    gy0 = yf + 0.35
    gy1 = gy0 + gd
    wy = yf + 0.32
    wk = dict(t=0.45, m='t_plaster_rose', base='t_stone', tile='t_tile_grey', eave=0.3, sink=0.05, piers=3.2)
    with M.at(0, 0, PH):
        for s in (-1, 1):
            wall_run(M, *sorted((s * (gw / 2 + 0.15), s * (PW / 2 - 0.3))), wy, 2.5, **wk)
    with grouped(M):
        for s in (-1, 1):
            xw = s * (PW / 2 - 0.3)
            ye = -PD / 2 + 6.4
            with M.at(xw, (wy + ye) / 2, PH, math.pi / 2):
                ln = ye - wy
                wall_run(M, -ln / 2 - 0.25, ln / 2, 0, 2.5, **wk)
            M.box(xw, wy, PH - 0.05, 0.75, 0.75, 2.95, 't_stone')           # corner piers
            M.frustum(xw, wy, PH + 2.85, 0.6, 0.6, 0.0, 0.0, 0.42, 't_ridge')
            M.box(xw, ye, PH - 0.05, 0.6, 0.6, 2.7, 't_stone')
    # the gate house
    gz = PH
    with grouped(M):
        for x in (-gw / 2, gw / 2):
            for y in (gy0, gy1):
                T.column(M, x, y, gz, 3.25, r=0.19, n=8)
    plate_g = gz + 3.25 + 0.2 + 0.62
    ym = (gy0 + gy1) / 2
    eaves(M, 0, ym, gw + 0.3, gd + 0.3, plate_g, 'xieshan', 1.2, 2.3, 't_tile_grey', step=1.3, out=0.45, hb=0.62,
          u_gable=0.45, res=0)
    dw = 2.8                                       # doors on the middle line, standing open, leaves folded back
    with grouped(M):
        for s in (-1, 1):
            M.box(s * (dw / 2 + 0.12), ym, gz, 0.24, 0.3, 3.35, 't_timber_dark')           # door posts
            M.box(s * (gw / 2 + dw / 2 + 0.12) / 2 + s * 0.06, ym, gz, gw / 2 - dw / 2 - 0.2, 0.22, 3.3, 't_plaster_rose')
            lx = s * (dw / 2)
            M.box(lx, ym + 0.72, gz - 0.02, 0.1, 1.5, 3.05, 't_red_dull')
            for row in range(4):
                for c in range(3):
                    M.box(lx - s * 0.06, ym + 0.3 + 0.45 * c, gz + 0.5 + 0.65 * row, 0.05, 0.07, 0.07, 't_gild')
        M.box(0, ym, gz + 3.3, dw + 0.5, 0.3, 0.3, 't_timber_dark')                         # lintel
        for s in (-1, 1):
            M.lathe(s * 0.7, ym - 0.17, [(0.08, 0), (0.08, 0.16)], 't_gild', n=6, z=gz + 3.36)
    with M.at(0, gy0 - 0.15, 0):
        plaque(M, 0, gz + 2.85, 1.6, 0.55, seed=11, chars=3)
    # forecourt furniture
    drum_rack(M, -3.7, yf + 1.5, PH, r=0.55)
    for s in (-1, 1):
        stone_lantern(M, s * 6.0, -6.3, PH, s=0.9)
        flagpole(M, s * 12.6, yf + 1.4, PH, h=11.0, face=0.0 if s < 0 else math.pi)
    # the hall: 7 x 3 bays and a front porch
    xs = [-10.25, -7.4, -4.55, -1.7, 1.7, 4.55, 7.4, 10.25]
    ys = [-4.3, -1.8, 2.65, 7.1]
    plate = 7.5
    columned_hall(M, xs, ys, PH, plate, wall='t_plaster_rose', door_bays=(2, 3, 4), lit=True)
    cy = (ys[0] + ys[-1]) / 2
    w, d = xs[-1] - xs[0] + 0.3, ys[-1] - ys[0] + 0.3
    eaves(M, 0, cy, w, d, plate, 'xieshan', 2.3, 5.4, 't_tile_grey', step=1.7, out=0.6, hb=0.75)
    with M.at(0, cy), M.side(w, d, 0):
        plaque(M, 0, plate - 1.6, 2.6, 0.8, seed=5, chars=4, y=-0.05)
    lanterns(M, (-5.98, -3.12, 3.12, 5.98), ys[0] - 0.05, plate - 0.75 - 0.26 + 0.04)
    # guardian lions at the foot of the steps, on a paved apron
    M.box(0, yf - 1.35, -0.4, 11.4, 2.9, 0.46, 't_stone', mt='t_paving')
    for s in (-1, 1):
        lion_pedestal(M, s * 4.35, yf - 1.45, 1.0, 1.3, 0.9)
        lion(M, s * 4.35, yf - 1.45, 0.9, s=0.95, paw=s)
    keep_plan(M, 'hall')
    for s in (-1, 1):
        M.collide(s * 4.35, yf - 1.45, 0, 1.1, 1.4, 2.4)


hall.ao = 1024


# ------------------------------------------------------------------ the palace
def palace(M):
    """The governor's palace: a walled court (corner watch pavilions, a gate
    hall over a wide passage, lions outside), two side halls on their own
    platforms joined to the terrace by covered walks, bronze cauldrons, and
    the great hall: a nine-bay, double-eaved hip-roofed hall on a three-tier
    marble-railed terrace with a carved ramp up the middle of its stair."""
    # court floor, processional way, apron before the gate
    with grouped(M):
        M.box(0, 0, -0.6, 63.0, 55.0, 0.65, 't_paving')
        M.box(0, -17.6, -0.1, 6.2, 20.9, 0.2, 't_marble')
        M.box(0, -31.6, -0.3, 13.0, 6.5, 0.38, 't_paving')
    # compound walls and corner pavilions
    WH = 4.6
    wkw = dict(t=1.1, m='t_red_dull', base='t_stone_grey', tile='t_tile_grey', eave=0.5, piers=12.0)
    wall_run(M, -32.0, 32.0, 28.0, WH, **wkw)
    for s in (-1, 1):
        wall_run(M, *sorted((s * 6.4, s * 32.0)), -28.0, WH, **wkw)
        with M.at(s * 32.0, 0, 0, math.pi / 2):
            wall_run(M, -28.0, 28.0, 0, WH, **wkw)
    for sx in (-1, 1):
        for sy in (-1, 1):
            corner_tower(M, sx * 32.0, sy * 28.0, 5.4, s=3.0)
    # the gate: two piers, a deck on lintels, a gate hall on it
    with grouped(M):
        for s in (-1, 1):
            M.box(s * 6.0, -28.0, -0.8, 0.8, 5.4, 5.85, 't_brick_grey')
            M.box(s * 6.0, -28.0, -0.8, 1.0, 5.6, 1.3, 't_stone_grey')
            lx = s * (5.6 - 0.07)                       # a studded door leaf folded back against each pier
            M.box(lx, -26.9, 0.05, 0.12, 2.6, 4.2, 't_red')
            for row in range(5):
                for c in range(4):
                    M.box(lx - s * 0.07, -26.9 - 0.9 + 0.6 * c, 0.6 + 0.75 * row, 0.06, 0.1, 0.1, 't_gild')
            M.box(lx - s * 0.07, -27.4, 1.9, 0.08, 0.2, 0.2, 't_bronze')
        M.box(0, -28.0, 5.0, 14.6, 5.9, 0.5, 't_stone', mt='t_paving')
        for y in (-30.45, -25.55):
            M.box(0, y, 4.35, 12.4, 0.5, 0.7, 't_red')
            M.box(0, y + (-0.27 if y < -28 else 0.27), 4.55, 11.2, 0.06, 0.3, 't_green_lac')
        for y in (-29.0, -27.0):
            M.box(0, y, 4.55, 11.5, 0.35, 0.5, 't_timber_dark')
    with M.at(0, -30.72, 0):
        plaque(M, 0, 3.55, 3.0, 0.95, seed=21, chars=4)
    lanterns(M, (-3.6, 3.6), -30.45, 4.4, r=0.34)
    gxs = [-6.4, -2.2, 2.2, 6.4]
    gys = [-30.3, -29.2, -25.8]
    gz = 5.5
    gplate = gz + 3.0 + 0.95
    columned_hall(M, gxs, gys, gz, gplate, wall='t_plaster_white', door_bays=(1,), dado=None, sill=0.6, hb=0.75,
                  back_bays=(), gap=0.3)
    eaves(M, 0, -28.05, 12.8 + 0.3, 4.5 + 0.3, gplate, 'xieshan', 1.9, 3.1, 't_tile_green', step=3.2, out=0.5, res=0)
    goulan_rect(M, 0, -28.0, 14.6, 5.9, gz, inset=0.22, m='t_red', h=0.75, step=3.0)
    # guardian lions outside the gate
    for s in (-1, 1):
        lion_pedestal(M, s * 4.2, -33.0, 1.2, 1.8, 1.2)
        lion(M, s * 4.2, -33.0, 1.2, s=1.05, paw=s)
    # the three-tier terrace
    TY = 9.0
    sk = [(0, -3.9, 3.9)]
    sumeru(M, 0, TY, 36.0, 24.0, 1.2, m='t_stone', band='t_marble', top='t_paving', skip=sk, posts=3.4)
    sumeru(M, 0, TY, 34.0, 22.0, 1.05, m='t_stone', band='t_marble', top='t_paving', skip=sk, z0=1.2, sink=0.3, posts=0)
    sumeru(M, 0, TY, 32.0, 20.0, 1.05, m='t_stone', band='t_marble', top='t_paving', skip=sk, z0=2.25, sink=0.3,
           posts=0)
    gap = {0: [(-3.75, 3.75)]}
    goulan_rect(M, 0, TY, 32.0, 20.0, 3.3, gaps=gap, inset=0.25, h=0.95, step=3.2)
    with grouped(M):
        for (W, D, z) in ((36.0, 24.0, 1.2), (34.0, 22.0, 2.25), (32.0, 20.0, 3.3)):        # dragon-head spouts
            for sx in (-1, 1):
                for sy in (-1, 1):
                    M.box(sx * (W / 2 - 0.05), TY + sy * (D / 2 - 0.05), z - 0.3, 0.26, 0.9, 0.22, 't_marble',
                          yaw=sx * sy * math.pi / 4)
    flight(M, 0, -1.0, 0.0, 3.3, 6.4, 0.365, m='t_marble', cheek='t_marble', cheek_w=0.3, rail='t_marble', rail_h=0.9,
           ramp=(2.0, 't_marble'))
    for s in (-1, 1):
        flagpole(M, s * 17.3, -2.35, 1.2, h=13.0, face=0.0 if s < 0 else math.pi)
    # the great hall
    xs = [-11.1, -8.7, -6.3, -3.9, -1.5, 1.5, 3.9, 6.3, 8.7, 11.1]
    ys = [4.9, 7.4, 10.0, 12.55, 15.1]
    z0, plate = 3.3, 9.4
    columned_hall(M, xs, ys, z0, plate, wall='t_plaster_white', door_bays=(3, 4, 5), lit=True, col_r=0.24,
                  back_bays=(4,), gap=0.3)
    hc = (ys[0] + ys[-1]) / 2
    w, d = xs[-1] - xs[0] + 0.3, ys[-1] - ys[0] + 0.3
    low = eaves(M, 0, hc, w, d, plate, 'skirt', 2.4, 3.0, 't_tile_amber', step=2.6, out=0.62, u_top=0.5, res=0)
    cw, cd, cz = low['cap']
    uw, ud = cw - 1.3, cd - 1.2
    n2 = 6
    xs2 = [-uw / 2 + uw * i / n2 for i in range(n2 + 1)]
    ys2 = [hc - ud / 2, hc + ud / 2]
    plate2 = cz + 3.6
    columned_hall(M, xs2, ys2, cz - 0.05, plate2, wall='t_plaster_white', porch=False, dado=None, sill=0.35,
                  col_r=0.2, round_cols=False, back_bays=(), gap=0.36)
    eaves(M, 0, hc, uw + 0.3, ud + 0.3, plate2, 'hip', 2.1, 4.7, 't_tile_amber', step=2.8, out=0.62, orn='t_gild',
          res=0)
    with M.at(0, hc), M.side(uw, ud, 0):
        plaque(M, 0, cz + 0.55, 1.15, 1.9, frame='t_gild', m='t_blue_lac', seed=8, chars=3, y=0.06, vertical=True)
    lanterns(M, (-5.1, 0.0, 5.1), ys[0] - 0.05, plate - 0.75 - 0.26 + 0.04, r=0.3)
    # bronze cauldrons and lanterns along the way
    for s in (-1, 1):
        sumeru(M, s * 8.0, -10.0, 2.2, 2.2, 0.5, m='t_stone', band='t_stone_grey', top='t_stone', posts=0, sink=0.3,
               foot=0.08)
        ding(M, s * 8.0, -10.0, 0.5, r=0.72)
        stone_lantern(M, s * 4.6, -17.0, 0.05, s=0.85)
    # the side halls (they face the court) and their covered walks to the terrace
    for s in (-1, 1):
        with M.at(s * 22.0, -4.0, 0, -s * math.pi / 2):
            sumeru(M, 0, 0, 18.2, 10.2, 0.9, m='t_stone', band='t_marble', top='t_paving', skip=[(0, -3.3, 3.3)],
                   posts=0)
            flight(M, 0, -5.1, 0.0, 0.9, 5.4, 0.28, m='t_stone', cheek='t_marble', cheek_w=0.3)
            wxs = [-6.9 + 2.76 * i for i in range(6)]
            wys = [-2.1, -0.6, 3.3]
            wplate = 0.9 + 3.4 + 0.95
            columned_hall(M, wxs, wys, 0.9, wplate, wall='t_plaster_white', door_bays=(2,), lit=True, back_bays=(),
                          gap=0.3)
            eaves(M, 0, 0.6, 13.8 + 0.3, 5.4 + 0.3, wplate, 'xieshan', 1.7, 3.0, 't_tile_green', step=3.4, out=0.5,
                  res=0)
            lanterns(M, (-4.14, 4.14), -2.15, wplate - 0.75 - 0.26 + 0.04, r=0.24)
        corridor(M, s * 22.6, 4.9, s * 22.6, 13.4, ends=(False, True))
    keep_plan(M, 'palace')
    for s in (-1, 1):
        M.collide(s * 4.6, -17.0, 0, 0.8, 0.8, 2.2)


palace.ao = 1024


# ------------------------------------------------------------------ the temples
def _temple_base(M, stone, band, rail, ramp_m, apron=True):
    """The platform both temples share (the old temple plan): 26.2 x 20.2 x
    2.2 with a front stair and a balustrade, and a paved apron for the
    censer and the two monuments before it.  Returns the platform top."""
    PW, PD, PH = 26.2, 20.2, 2.2
    sumeru(M, 0, 0, PW, PD, PH, m=stone, band=band, top='t_paving', skip=[(0, -3.4, 3.4)], posts=2.9)
    flight(M, 0, -PD / 2, 0.0, PH, 5.3, 0.318, m=band, cheek=band, cheek_w=0.35, rail=rail, rail_h=0.8,
           ramp=(1.4, ramp_m))
    goulan_rect(M, 0, 0, PW, PD, PH, gaps={0: [(-3.1, 3.1)]}, inset=0.25, h=0.9, m=rail, step=2.3, pearl=True)
    if apron:
        M.box(0, -14.4, -0.4, 14.6, 3.9, 0.46, band, mt='t_paving')
    return PH


def temple(M):
    """The Buddhist temple: a five-bay hall with a front porch, plank doors
    in the three middle bays and lattice windows, double eaves (a pent
    roof, a short upper storey, a hip-and-gable roof with a gilt pearl on
    the ridge), banners and lanterns along the porch, on a grey-brick sumeru
    platform; a bronze censer and two steles at the foot of the stair."""
    PH = _temple_base(M, 't_brick_grey', 't_stone', 't_stone', 't_marble')
    xs = [-8.3, -5.1, -1.9, 1.9, 5.1, 8.3]
    ys = [-3.5, -1.2, 2.5, 5.9]
    plate = PH + 4.3 + 0.95
    columned_hall(M, xs, ys, PH, plate, wall='t_plaster_ochre', door_bays=(1, 2, 3), door_kind='plank', col_r=0.24,
                  back_bays=(2,))
    hc = (ys[0] + ys[-1]) / 2
    w, d = xs[-1] - xs[0] + 0.3, ys[-1] - ys[0] + 0.3
    low = eaves(M, 0, hc, w, d, plate, 'skirt', 2.0, 2.6, 't_tile_dark', step=1.6, out=0.6, u_top=0.5)
    cw, cd, cz = low['cap']
    uw, ud = cw - 1.2, cd - 1.0
    xs2 = [-uw / 2 + uw * i / 5 for i in range(6)]
    plate2 = cz + 2.7
    columned_hall(M, xs2, [hc - ud / 2, hc + ud / 2], cz - 0.05, plate2, wall='t_plaster_ochre', porch=False, dado=None,
                  sill=0.3, col_r=0.2, round_cols=False, back_bays=(2,), gap=0.24)
    up = eaves(M, 0, hc, uw + 0.3, ud + 0.3, plate2, 'xieshan', 1.9, 3.8, 't_tile_dark', step=1.6, out=0.6,
               u_gable=0.48)
    with grouped(M):                                   # the gilt pearl on a lotus in the middle of the ridge
        zt = up['top'] - 0.12
        M.lathe(0, hc, [(0.42, 0), (0.6, 0.18), (0.36, 0.34), (0.3, 0.36), (0.42, 0.6), (0.36, 0.84), (0.16, 0.98),
                        (0.0, 1.3)], 't_gild', n=8, z=zt)
    with M.at(0, hc), M.side(w, d, 0):
        plaque(M, 0, plate - 1.55, 2.4, 0.75, frame='t_gild', m='t_black_lac', seed=31, chars=3, y=-0.05)
    zl = plate - 0.75 - 0.26 + 0.04
    lanterns(M, (-3.5, 3.5), ys[0] - 0.05, zl, r=0.28)
    for x in (-6.7, 6.7):
        banner_strip(M, x, ys[0] - 0.05, zl + 0.05, w=0.5, h=2.4)
    for s in (-1, 1):
        stone_lantern(M, s * 5.4, -7.2, PH, s=0.95)
    # censer and steles before the stair
    sumeru(M, 0, -14.0, 2.2, 2.2, 0.45, m='t_stone', band='t_stone_grey', top='t_stone', posts=0, sink=0.3, foot=0.08)
    censer(M, 0, -14.0, 0.45, s=1.0)
    for s in (-1, 1):
        stele(M, s * 6.0, -15.0, w=0.85, d=0.45, h=2.8)
    keep_plan(M, 'temple')


temple.ao = 1024


def temple_jade(M):
    """The jade temple: a white marble platform with jade balustrades, a
    five-bay hall with lattice doors and moon windows, and a pagoda-like
    crown of green glazed roofs: a pent roof, a smaller upper storey with a
    second pent roof, a square lantern storey with a pyramid roof and a
    gilt spire.  A glazed censer and two dharani pillars before the stair."""
    PH = _temple_base(M, 't_marble', 't_marble', 't_jade', 't_jade')
    xs = [-8.3, -5.1, -1.9, 1.9, 5.1, 8.3]
    ys = [-3.5, -1.2, 2.5, 5.9]
    plate = PH + 4.3 + 0.95
    columned_hall(M, xs, ys, PH, plate, wall='t_plaster_white', door_bays=(1, 2, 3), moon=(0, 4), col_r=0.24, lit=True,
                  dado='t_marble', back_bays=(2,), sill=0.7)
    hc = (ys[0] + ys[-1]) / 2
    w, d = xs[-1] - xs[0] + 0.3, ys[-1] - ys[0] + 0.3
    low = eaves(M, 0, hc, w, d, plate, 'skirt', 2.0, 2.6, 't_tile_green', step=1.6, out=0.6, u_top=0.5,
                paint='t_blue_lac')
    cw, cd, cz = low['cap']
    # second storey and its pent roof
    uw, ud = 8.4, min(5.8, cd - 0.8)
    xs2 = [-uw / 2 + uw * i / 3 for i in range(4)]
    plate2 = cz + 2.5
    columned_hall(M, xs2, [hc - ud / 2, hc + ud / 2], cz - 0.05, plate2, wall='t_plaster_white', porch=False, dado=None,
                  sill=0.3, col_r=0.2, round_cols=False, moon=(1,), back_bays=(1,), gap=0.24)
    mid = eaves(M, 0, hc, uw + 0.3, ud + 0.3, plate2, 'skirt', 1.5, 2.0, 't_tile_green', step=1.4, out=0.5, u_top=0.5,
                paint='t_blue_lac', res=0)
    cw2, cd2, cz2 = mid['cap']
    # the lantern storey, its pyramid roof and the spire
    s3 = min(3.6, cw2 - 0.6, cd2 - 0.6)
    plate3 = cz2 + 2.3
    with grouped(M):
        M.box(0, hc, cz2 - 0.1, s3, s3, plate3 - cz2 + 0.15, 't_plaster_white')
        for sx in (-1, 1):
            for sy in (-1, 1):
                M.box(sx * s3 / 2, hc + sy * s3 / 2, cz2 - 0.1, 0.32, 0.32, plate3 - cz2 - 0.1, 't_red')
        M.box(0, hc, plate3 - 0.55, s3 + 0.2, s3 + 0.2, 0.3, 't_red')
        M.box(0, hc, plate3 - 0.25, s3 + 0.1, s3 + 0.1, 0.18, 't_blue_lac')
    with M.at(0, hc):
        for s in range(4):
            with M.side(s3, s3, s), grouped(M):
                round_window(M, 0, cz2 + 0.8, 0.5, lit=True, n=12, bars=3)
    top = eaves(M, 0, hc, s3 + 0.2, s3 + 0.2, plate3, 'pyramid', 1.3, 2.4, 't_tile_green', step=1.2, out=0.45,
                paint='t_blue_lac', hb=0.45, res=0)
    spire(M, 0, hc, top['top'] - 0.05, s=1.05)
    with M.at(0, hc), M.side(w, d, 0):
        plaque(M, 0, plate - 1.55, 2.4, 0.75, frame='t_jade', m='t_black_lac', seed=41, chars=3, y=-0.05)
    zl = plate - 0.75 - 0.26 + 0.04
    lanterns(M, (-3.5, 3.5), ys[0] - 0.05, zl, r=0.28)
    for x in (-6.7, 6.7):
        banner_strip(M, x, ys[0] - 0.05, zl + 0.05, w=0.5, h=2.4, m='t_cloth_green', trim='t_cloth_white')
    for s in (-1, 1):
        stone_lantern(M, s * 5.4, -7.2, PH, s=0.95, m='t_marble', top='t_jade')
    sumeru(M, 0, -14.0, 2.2, 2.2, 0.45, m='t_marble', band='t_jade', top='t_marble', posts=0, sink=0.3, foot=0.08)
    censer(M, 0, -14.0, 0.45, s=1.0, m='t_glaze_green', tile='t_tile_green')
    for s in (-1, 1):
        dharani(M, s * 6.0, -15.0, z=0.06, r=0.22, h=2.6)
    keep_plan(M, 'temple_jade')


temple_jade.ao = 1024


BUILDERS = {'hall': hall, 'palace': palace, 'temple': temple, 'temple_jade': temple_jade}
