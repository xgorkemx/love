"""Dunhuang's garments: the three eastern cloth robes for casters (Lv 2, 12, 22).

Original designs after Tang-era dress (cross-collar robes, wide sleeves,
banbi half-sleeve jackets, pibo shawls, futou caps, Daoist ritual vestments
and guan crowns), each with an outline of its own:

    band 1 (Lv 2)   Hemp Robe     undyed hemp, moss hems, straw: a plain cross-collar
                                  robe to mid-calf, a straw rain cape with a fringe,
                                  a cord belt with a gourd, bound calves, a topknot
                                  with a wooden pin, straw sandals
    band 2 (Lv 12)  Cloudsilk     sky silk, ivory, ink: a long robe with deep rounded
                                  hanging sleeves, an ink banbi jacket with flared half
                                  sleeves, a broad sash with long ends, a futou cap with
                                  two trailing ties, cloud-toe shoes
    band 3 (Lv 22)  Sunweave      ochre silk, cinnabar, jade: a ritual vestment with
                                  square sleeves to the hip over a floor-length robe,
                                  layered collars, a ceremonial apron, jade pendants,
                                  an eight-sided emblem on the back, a pibo shawl that
                                  loops before the knees and streams down the back, a
                                  lotus crown with a long pin and tassels

Run through east_armour.py: garment<band>(k, A) -> {slot: pieces}; the helpers of
city_armour.py and build_characters.py (and the Item Mall's) are put into this
module's globals by east_armour.build.
"""
import math

import bpy
from mathutils import Vector

N = 'tmp'


# ------------------------------------------------------------------ helpers of our own
def clamp01(t):
    return min(1.0, max(0.0, t))


def skirt_r(z, zt, zb, rt, rb):
    """The radius (along x) of a hang() skirt at height z; along y it is 0.82 of it, about y = 0.02."""
    t = clamp01((zt - z) / (zt - zb))
    return rt + (rb - rt) * t ** 0.8


def weigh(o, fn):
    """Skin weights per vertex from its position: fn(p) -> {bone: weight}."""
    o.vertex_groups.clear()
    groups = {}
    mw = o.matrix_world
    for v in o.data.vertices:
        for b, w in fn(mw @ v.co).items():
            if w <= 1e-4:
                continue
            if b not in groups:
                groups[b] = o.vertex_groups.new(name=b)
            groups[b].add([v.index], w, 'REPLACE')
    return o


def spine_w(k, z):
    """Weights down the spine by height (spine_03 at the chest ... pelvis below the waist)."""
    hs = [('spine_03', k.b['spine_03'].z), ('spine_02', k.b['spine_02'].z), ('spine_01', k.b['spine_01'].z), ('pelvis', k.P)]
    if z >= hs[0][1]:
        return {hs[0][0]: 1.0}
    for (b0, z0), (b1, z1) in zip(hs, hs[1:]):
        if z >= z1:
            t = (z0 - z) / (z0 - z1)
            return {b0: 1.0 - t, b1: t}
    return {'pelvis': 1.0}


def _cr(ps, t):
    """Catmull-Rom through the points ps, t from 0 to 1."""
    n = len(ps) - 1
    x = min(n - 1e-6, max(0.0, t * n))
    i = int(x)
    u = x - i
    p0, p1, p2, p3 = ps[max(0, i - 1)], ps[i], ps[i + 1], ps[min(n, i + 2)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u)


def ribbon(k, ctrl, faces, w, mats, wfn, nv=40, thick=0.007, rim=(0, 0, 1, 1)):
    """A flat band along a smooth curve through `ctrl`; `faces` gives the way its
    face looks at each control point, `w` its width (a number or w(v))."""
    ps = [Vector(p) for p in ctrl]
    fs = [Vector(f).normalized() for f in faces]

    def f(u, v):
        p = _cr(ps, v)
        tg = (_cr(ps, min(1.0, v + 0.01)) - _cr(ps, max(0.0, v - 0.01))).normalized()
        fc = _cr(fs, v)
        wd = tg.cross(fc).normalized()
        ww = w(v) if callable(w) else w
        return p + wd * (u - 0.5) * ww
    o = surf(k, f, 2, nv, mats, 'spine_03', thick, rim=rim)
    return weigh(o, wfn)


def lapel(k, mats, a, b, w, off, smooth=2):
    """A collar band on the front of the torso from a = (x, z) to b = (x, z) (seen from the front), cut from the body."""
    pa, pb = Vector((a[0], 0, a[1])), Vector((b[0], 0, b[1]))
    d = (pb - pa).normalized()
    n = Vector((-d.z, 0, d.x))
    zlo = min(a[1], b[1])
    ys = k.b['spine_03'].y

    def sel(c, r):
        return r == 'Torso' and c.y < ys and abs((c - pa).dot(n)) < w / 2 and c.z > zlo
    return garment(k, N, sel, lambda p, r: off, mats, trim=0, smooth=smooth, cuts=[(pa + n * (w / 2), n), (pa - n * (w / 2), n)] + Z(zlo))


def waist_band(k, mats, z0, z1, off, trim=1):
    """A sash round the waist between two heights, cut from the body."""
    return garment(k, N, lambda c, r: r in ('Torso', 'Hips') and z0 < c.z < z1, lambda p, r: off, mats, trim=trim, smooth=2, cuts=Z(z0) + Z(z1))


def arm_r(k, x):
    """The y centre, z centre and half depths of the (left) arm's slice at x."""
    bw, ps = 0.008, []
    while len(ps) < 6:
        ps = [p for p in _pts(k) if abs(p.x - x) < bw and p.z > k.Wst]
        bw *= 1.6
    cy = (max(p.y for p in ps) + min(p.y for p in ps)) / 2
    cz = (max(p.z for p in ps) + min(p.z for p in ps)) / 2
    return cy, cz, (max(p.y for p in ps) - min(p.y for p in ps)) / 2, (max(p.z for p in ps) - min(p.z for p in ps)) / 2


def sleeve_bag(k, s, mats, x0, x1, pad0, pad1, drop, sq=1.0, round_end=0.35, nu=28, nv=10, thick=0.01, bone=None):
    """A wide sleeve hanging under the forearm: a closed loop round the arm
    whose lower half hangs `drop` deep (its outer end rounds up by
    `round_end`; `sq` above 1 squares the lower corners)."""
    cy0, cz0, ry0, rz0 = arm_r(k, x0)
    cy1, cz1, ry1, rz1 = arm_r(k, x1)

    def f(u, v):
        a_ = u * 2 * math.pi
        sn, cs = math.sin(a_), math.cos(a_)
        cy = cy0 + (cy1 - cy0) * v
        cz = cz0 + (cz1 - cz0) * v
        pad = pad0 + (pad1 - pad0) * v
        ry = ry0 + (ry1 - ry0) * v + pad
        rz = rz0 + (rz1 - rz0) * v + pad
        if cs >= 0:
            return Vector((s * (x0 + (x1 - x0) * v), cy + sn * ry, cz + cs * rz))
        D = drop * (0.3 + 0.7 * smoothstep(0.0, 0.45, v)) * (1.0 - round_end * smoothstep(0.55, 1.0, v) ** 2)
        if sq != 1.0:
            sn = math.copysign(abs(sn) ** (1 / sq), sn)
            cs = -abs(cs) ** (1 / sq)
        return Vector((s * (x0 + (x1 - x0) * v), cy + sn * ry, cz + cs * (rz + D)))
    return surf(k, f, nu, nv, mats, bone or 'lowerarm_' + side(s), thick, rim=(0, 0, 0, 1), close_u=True)


def top_z(k, x, y):
    """The height of the body's surface under (x, y), from above."""
    hit = _body_bvh(k).ray_cast(Vector((x, y, k.Nc + 0.15)), Vector((0, 0, -1)), 1.0)
    return hit[0].z if hit[0] is not None else k.Nc - 0.03


def fy(k, z, x):
    """front_y that never fails: beside the body it answers the front of the nearest slice there."""
    for zw, xw in ((0.02, 0.03), (0.02, 0.06), (0.03, 0.1), (0.05, 0.2), (0.1, 1.0)):
        ps = [p.y for p in _pts(k) if abs(p.z - z) < zw and abs(p.x - x) < xw]
        if ps:
            return min(ps)
    return k.b['spine_03'].y - 0.12


def by(k, z):
    """back_y that never fails."""
    for zw, xw in ((0.03, 0.12), (0.06, 0.2), (0.12, 1.0)):
        ps = [p.y for p in _pts(k) if abs(p.z - z) < zw and abs(p.x) < xw]
        if ps:
            return max(ps)
    return k.b['spine_03'].y + 0.12


def chest_pt(k, z, out=0.04, x=0.0):
    return Vector((x, fy(k, z, x) - out, z))


def back_pt(k, z, out=0.04):
    return Vector((0, by(k, z) + out, z))


def foot_box(k, s):
    ps = [p for p in _pts(k) if s * p.x > 0.01 and p.z < k.FO - 0.02]
    return (min(p.x for p in ps), max(p.x for p in ps), min(p.y for p in ps), max(p.y for p in ps), min(p.z for p in ps))


def sole(k, s, mat, thick=0.022, pad=0.01):
    x0, x1, y0, y1, z0 = foot_box(k, s)
    return plaque(k, ((x0 + x1) / 2, (y0 + y1) / 2 - 0.004, z0 + thick / 2 - 0.009), (x1 - x0) + 2 * pad, thick, (y1 - y0) + 2 * pad, mat, 'foot_' + side(s))


def cloud_toe(k, s, mat, h=0.07, w=0.05, lobes=3, lean=0.012, thick=0.012):
    """A cloud-shaped flap standing up over the toe of the shoe (qitou lü)."""
    x0, x1, y0, y1, z0 = foot_box(k, s)
    x = (x0 + x1) / 2
    yt = y0 + 0.012
    zb = z0 + 0.03
    pts = [Vector((x, yt + 0.015, zb + 0.005))]
    pts.append(Vector((x + w / 2, yt + 0.02, zb)))
    # the lobed top: half circles side by side, the middle one highest
    for i in range(lobes * 6 + 1):
        t = i / (lobes * 6)
        a_ = t * lobes * math.pi
        bump = abs(math.sin(a_)) * (0.018 + 0.006 * (1 - abs(2 * t - 1)))
        xx = x + w / 2 - w * t
        zz = zb + h * (0.75 + 0.25 * (1 - abs(2 * t - 1))) + bump
        pts.append(Vector((xx, yt - lean * (zz - zb) / h, zz)))
    pts.append(Vector((x - w / 2, yt + 0.02, zb)))
    # the plate stands across the foot: thickness along y
    return fin(k, pts, mat, 'ball_' + side(s), thick=thick)


def bead(k, c, r, mat, bone, sc=(1, 1, 1)):
    """A small ball with fewer faces than ball()."""
    return prim(k, N, 'uv_sphere', c, mat, bone, scale=(r * sc[0], r * sc[1], r * sc[2]), segments=10, ring_count=6)


def hoop(k, c, R, r, mat, bone, rot=(0, 0, 0)):
    """A small ring with fewer faces than torus()."""
    return prim(k, N, 'torus', c, mat, bone, rot=rot, major_radius=R, minor_radius=r, major_segments=18, minor_segments=6)


def wrist_ring(k, x, minor, mat, pad, bones=('lowerarm_l', 'lowerarm_r'), segs=20):
    """arm_ring with fewer faces."""
    out = []
    for s, bone in zip((1, -1), bones):
        cy, cz, ry, rz = arm_r(k, x)
        ry, rz = ry + pad, rz + pad
        m_ = (ry + rz) / 2
        o = prim(k, N, 'torus', (s * x, cy, cz), mat, bone, rot=(0, math.pi / 2, 0), major_radius=1.0, minor_radius=minor / m_, major_segments=segs, minor_segments=6)
        for v in o.data.vertices:
            v.co.x = s * x + (v.co.x - s * x) * m_
            v.co.y = cy + (v.co.y - cy) * ry
            v.co.z = cz + (v.co.z - cz) * rz
        out.append(o)
    return out


def no_loose(o):
    """Delete the vertices no face uses (a split skirt leaves its seam column loose)."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    return o


def tassel(k, top, L, r, mat, bone):
    top = Vector(top)
    return [seg(k, N, top, top + Vector((0, 0, -L * 0.55)), 0.004, 0.004, mat, bone, 6),
            bead(k, top + Vector((0, 0, -L * 0.55)), r * 0.8, mat, bone),
            seg(k, N, top + Vector((0, 0, -L * 0.6)), top + Vector((0, 0, -L)), r * 0.7, r * 1.1, mat, bone, 8)]


# ================================================================== band 1: Hemp Robe
def garment1(k, A):
    """Hemp Robe: a novice's plain cross-collar robe to mid-calf under a short
    straw rain cape with a fringe; a cord belt with a gourd; bound calves; a
    kerchief over a topknot held by a wooden pin; straw sandals."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zt, zb_, rt, rb = k.P + 0.05, k.CA - 0.2, 0.205, 0.29
    zbelt = k.P + 0.07
    sleeve = lambda p: 0.024 * smoothstep(k.LA - 0.05, k.HA - 0.03, abs(p.x)) * (1.0 if p.z > k.Wst else 0.0)
    rx_b = at(k, zbelt)[0]
    # the gourd at the right hip, outside the robe
    gx = -(skirt_r(k.P - 0.06, zt, zb_, rt, rb) + 0.055)
    gourd = [seg(k, N, (-(rx_b + 0.035), 0.0, zbelt - 0.01), (gx, 0.0, k.P - 0.005), 0.005, 0.005, t, 'pelvis', 6),
             ball(k, N, (gx, 0.0, k.P - 0.02), 0.024, a, 'pelvis'),
             seg(k, N, (gx, 0.0, k.P - 0.04), (gx, 0.0, k.P - 0.055), 0.011, 0.014, a, 'pelvis', 10),
             ball(k, N, (gx, 0.0, k.P - 0.095), 0.042, a, 'pelvis', sc=(1, 1, 1.05)),
             disc(k, N, (gx, 0.0, k.P - 0.002), 0.008, 0.006, t, 'pelvis', verts=8)]
    knot = chest_pt(k, zbelt, 0.035, 0.07)
    cords = []
    for i, (dx, L) in enumerate(((0.01, 0.24), (0.04, 0.2))):
        ze = knot.z - L
        e = Vector((knot.x + dx, min(knot.y - 0.02, 0.02 - 0.82 * skirt_r(ze, zt, zb_, rt, rb) * 1.04 - 0.02 - 0.008 * i), ze))
        cords += [seg(k, N, knot, e, 0.006, 0.006, t, 'pelvis', 6), bead(k, e, 0.011, t, 'pelvis', sc=(1, 1, 1.4))]
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.018 + sleeve(p), trim=0, smooth=6),
                  lapel(k, [t], (0.075, k.Nc + 0.01), (-0.15, k.S3 - 0.08), 0.045, 0.03),
                  lapel(k, [t], (-0.075, k.Nc + 0.01), (0.005, k.S3 - 0.0), 0.04, 0.026),
                  gorget(k, t, 0.016, 0.022, dz=-0.004),
                  hang(k, [m, t], zt, zb_, rt, rb, split=False, band=0.04),
                  belt(k, t, zbelt, 0.011, 0.05), belt(k, t, zbelt - 0.024, 0.011, 0.05),
                  wrist_ring(k, k.Wx - 0.012, 0.011, t, 0.04),
                  ball(k, N, knot, 0.02, t, 'pelvis'),
                  cords, gourd]
    # the head: a kerchief over a topknot, a wooden pin through the knot, the kerchief's two tails
    kt = Vector((0, hd.cy + 0.025, k.T + 0.015))
    tail0 = Vector((0, hd.back + 0.005, k.EY + 0.02))
    S['head'] = [helm(k, A, 0.055, -0.12, 0.018, smooth=10, mats=[t, t]),
                 ball(k, N, kt, 0.046, t, 'Head', sc=(1, 1, 0.9)),
                 seg(k, N, kt + Vector((-0.1, 0.0, 0.01)), kt + Vector((0.1, 0.0, -0.01)), 0.0075, 0.005, a, 'Head', 8),
                 ball(k, N, kt + Vector((-0.1, 0.0, 0.01)), 0.012, a, 'Head'),
                 [strip(k, tail0 + Vector((s * 0.017, 0, 0)), tail0 + Vector((s * 0.045, 0.05, -0.15)), 0.03, 0.006, t, 'Head') for s in (1, -1)],
                 ball(k, N, tail0, 0.022, t, 'Head', sc=(1.2, 0.8, 0.8))]
    # the straw rain cape: a short cape on the shoulders with a fringe of straw
    r_out, drop = 0.255, 0.16
    cape_ = capelet(k, [a, a], r_out, drop, n_scallop=16, scallop=0.012, y_scale=0.68, rows=6, clear=0.05)
    z0 = k.Nc + 0.012
    rx, ry, cy = slice_r(k, z0 + 0.012, 0.012, 0.11)
    from mathutils.bvhtree import BVHTree
    cbvh = BVHTree.FromObject(cape_, bpy.context.evaluated_depsgraph_get())
    fringe = []
    n_ = 44
    for i in range(n_):
        b = (i + 0.5) / n_ * 2 * math.pi
        sx, sy = math.sin(b), -math.cos(b)
        x = sx * r_out * 0.97
        y = cy + sy * r_out * 0.68 * 0.97 + 0.012
        z = max(z0 - drop * 0.97, top_z(k, x, y) + 0.045)
        L = 0.09 + 0.03 * ((i * 7) % 3) / 2
        d = Vector((sx * 0.35, sy * 0.35, -1)).normalized()
        hit = cbvh.find_nearest(Vector((x, y, z)))
        q = Vector(hit[0]) if hit[0] is not None else Vector((x, y, z))
        fringe.append(seg(k, N, q + Vector((0, 0, 0.01)), q + d * L, 0.013, 0.003, a, 'spine_03', 4))
    S['shoulders'] = [cape_, fringe,
                      ball(k, N, chest_pt(k, k.Nc - 0.03, 0.05), 0.018, t, 'spine_03')]
    S['legs'] = [legs_shell(k, A, 'garment', lambda p, r: 0.017 + (0.005 + lames(p.z + 0.3 * p.y, 0.035, 0.007) if p.z < k.CA - 0.02 else 0.01 * smoothstep(k.Cr, k.CA, p.z) - (0.005 if p.z > k.Cr else 0.0)), smooth=6),
                 limb_ring(k, k.CA - 0.03, 0.009, t, pad=0.026)]
    S['hands'] = [hands_shell(k, A, 'garment', lambda p, r: 0.004 + lames(abs(p.x) + 0.3 * p.z, 0.028, 0.004) if r == 'Hands' else 0.011, mats=[m, t]),
                  wrist_ring(k, k.HA + 0.012, 0.007, t, 0.01, bones=('hand_l', 'hand_r'))]
    S['feet'] = [feet_shell(k, A, 'garment', lambda p, r: 0.009, mats=[a, t])]
    for s in (1, -1):
        S['feet'] += [sole(k, s, t, 0.02, 0.004)]
    S['feet'].append(leg_ring(k, N, k.FO + 0.035, 0.007, t, pad=0.02))
    return S


# ================================================================== band 2: Cloudsilk
def garment2(k, A):
    """Cloudsilk: a court scholar's long silk robe with deep rounded hanging
    sleeves; an ink banbi jacket with flared half sleeves; a broad sash with
    two long ends; a futou cap with a raised crown and two trailing ties;
    shoes with cloud-shaped toes."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zt, zb_, rt, rb = k.P + 0.05, k.FO + 0.03, 0.21, 0.36
    zs0, zs1 = k.Wst - 0.03, k.Wst + 0.1
    sl = lambda p: (0.012 + 0.03 * smoothstep(k.Sx, k.LA - 0.04, abs(p.x))) * (1.0 if p.z > k.Wst and abs(p.x) > k.Sx else 0.0)
    ends = []
    c = chest_pt(k, zs0 + 0.03, 0.06, 0.0)
    for i, (dx, L, w) in enumerate(((0.035, 0.62, 0.075), (-0.035, 0.54, 0.065))):
        top_ = c + Vector((dx, 0, 0))
        zz = top_.z - L
        yy = 0.02 - 0.82 * skirt_r(zz, zt, zb_, rt, rb) * 1.04 - 0.035
        ends.append(strip(k, top_, Vector((dx * 1.5, yy - 0.005 * i, zz)), w, 0.01, a, 'pelvis', wd=(1, 0, 0)))
        ends.append(strip(k, Vector((dx * 1.5, yy - 0.005 * i, zz + 0.04)), Vector((dx * 1.5, yy - 0.005 * i - 0.002, zz - 0.001)), w + 0.004, 0.013, t, 'pelvis', wd=(1, 0, 0)))
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + sl(p), trim=0, smooth=6),
                  lapel(k, [t], (0.08, k.Nc + 0.01), (-0.15, k.S3 - 0.1), 0.055, 0.034),
                  lapel(k, [t], (-0.08, k.Nc + 0.01), (0.005, k.S3 - 0.02), 0.045, 0.03),
                  gorget(k, t, 0.019, 0.026, dz=-0.004),
                  hang(k, [m, t], zt, zb_, rt, rb, split=False, band=0.07),
                  waist_band(k, [a, t], zs0, zs1, 0.062),
                  belt(k, t, zs0 + 0.004, 0.012, 0.055),
                  ball(k, N, c + Vector((0, -0.005, 0)), 0.03, t, 'pelvis', sc=(1.3, 0.6, 1)),
                  ends,
                  [sleeve_bag(k, s, [m, t], k.LA - 0.035, k.HA - 0.022, 0.074, 0.09, 0.27, round_end=0.45) for s in (1, -1)]]
    # the futou: a black cap, its raised crown behind, two ties trailing down behind
    back = Vector((0, hd.back + 0.02, k.EY + 0.0))
    ties = []
    for s in (1, -1):
        p1 = back + Vector((s * 0.03, 0.035, -0.1))
        p2 = back + Vector((s * 0.075, 0.075, -0.22))
        ties += [strip(k, back + Vector((s * 0.012, 0, 0)), p1, 0.036, 0.006, a, 'Head', wd=(1, 0, 0)),
                 strip(k, p1 + Vector((0, 0.002, 0.01)), p2, 0.034, 0.006, a, 'Head', wd=(1, -0.3 * s, 0))]
    S['head'] = [helm(k, A, 0.05, -0.18, 0.026, smooth=10, mats=[a, a]),
                 ball(k, N, (0, hd.cy + 0.03, k.T + 0.01), 0.062, a, 'Head', sc=(0.95, 0.9, 1.05)),
                 head_band(k, N, k.EY + 0.062, 0.01, t, pad=0.031),
                 ball(k, N, back + Vector((0, -0.005, 0.005)), 0.024, a, 'Head', sc=(1.6, 0.7, 0.8)),
                 ties,
                 ball(k, N, (0, fy(k, k.EY + 0.068, 0.0) - 0.03, k.EY + 0.068), 0.014, t, 'Head', sc=(1.3, 0.6, 1))]
    # the banbi: a short jacket with flared half sleeves, open in a V at the front
    ys = k.b['spine_03'].y
    xe = k.UA + 0.16

    zv, ow = k.S3 - 0.12, 0.035
    vee = []
    for s in (1, -1):
        pa, pb = Vector((s * ow, 0, zv)), Vector((s * 0.15, 0, k.Nc + 0.01))
        d = (pb - pa).normalized()
        vee.append((pa, Vector((d.z, 0, -d.x)) * s))      # pointing out of the V

    def jsel(c_, r):
        if r not in ('Torso', 'UpperArms') or c_.z < zs1 - 0.025:
            return False
        if r == 'UpperArms' and abs(c_.x) > xe:
            return False
        if c_.y > ys:
            return True
        if c_.z < zv:
            return abs(c_.x) > ow
        return not all((c_ - pa).dot(n) < 0 for pa, n in vee)
    jacket = shell(k, A, jsel, lambda p, r: 0.045 + 0.055 * smoothstep(k.Sx - 0.02, xe, abs(p.x)) ** 1.5, trim=0, smooth=7,
                   cuts=X(xe) + Z(zs1 - 0.025) + X(ow) + [(pa, n) for pa, n in vee], mats=[a, t])
    zt_ = k.S3 - 0.11
    tie = [bead(k, chest_pt(k, zt_, 0.05, x_), 0.014, t, 'spine_03') for x_ in (-0.05, 0.05)]
    tie.append(seg(k, N, chest_pt(k, zt_, 0.05, -0.05), chest_pt(k, zt_, 0.05, 0.05), 0.006, 0.006, t, 'spine_03', 6))
    S['shoulders'] = [jacket, tie,
                      wrist_ring(k, xe - 0.008, 0.011, t, 0.098, bones=('upperarm_l', 'upperarm_r'), segs=24)]
    S['legs'] = [legs_shell(k, A, 'garment', lambda p, r: 0.02 + 0.03 * math.sin(math.pi * min(1, max(0, (k.Wst - p.z) / (k.Wst - k.FO - 0.06)))), smooth=6)]
    S['hands'] = [hands_shell(k, A, 'garment', lambda p, r: 0.005 if r == 'Hands' else 0.014),
                  wrist_ring(k, k.HA - 0.02, 0.012, t, 0.018)]
    for s in (1, -1):
        hb = k.b['hand_l']
        S['hands'].append(bead(k, (s * (hb.x + 0.04), hb.y - 0.005, hb.z + 0.022), 0.012, a, 'hand_' + side(s), sc=(1, 1, 0.6)))
    S['feet'] = [feet_shell(k, A, 'garment', lambda p, r: 0.012, mats=[a, t]),
                 [cloud_toe(k, s, t, h=0.06, w=0.05, lobes=3) for s in (1, -1)],
                 [sole(k, s, t, 0.018, 0.008) for s in (1, -1)]]
    return S


# ================================================================== band 3: Sunweave
def garment3(k, A):
    """Sunweave: a high priest's ritual vestment: square sleeves hanging to the
    hip over a floor-length cinnabar robe, layered collars, a ceremonial
    apron, jade pendants at the hips, an eight-sided emblem on the back, a
    pibo shawl looping before the knees and streaming down the back, a lotus
    crown with a long pin and tassels."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zt = k.P + 0.05
    L1 = (zt, k.FO + 0.02, 0.215, 0.42)              # the robe below, to the ground
    L2 = (zt, k.CA - 0.1, 0.24, 0.41)               # the vestment over it, split before
    sk = lambda z: max(skirt_r(z, *L1), skirt_r(z, *L2) if z > L2[1] else 0.0) * 1.04
    zs0, zs1 = k.Wst - 0.035, k.Wst + 0.075
    # the apron (bixi) hanging before the skirts
    ap_top, ap_bot, ap_out, ap_fwd = zs0 + 0.01, k.CA + 0.02, 0.075, 0.13
    ap_y0 = fy(k, ap_top, 0.0) - ap_out

    def ap_y(z):
        v = clamp01((ap_top - z) / (ap_top - ap_bot))
        return min(ap_y0 - ap_fwd * v ** 0.8 - 0.01, 0.02 - 0.82 * sk(z) - 0.02)
    apron = surf(k, lambda u, v: Vector(((u - 0.5) * (0.17 - 0.03 * v), ap_y(ap_top + (ap_bot - ap_top) * v) + 0.01 * (2 * u - 1) ** 2, ap_top + (ap_bot - ap_top) * v - 0.05 * v * v * (1.0 - abs(2 * u - 1)))),
                 4, 8, [t, a], 'pelvis', 0.01)
    # jade pendants at each hip: beads and discs on a cord, outside the skirts
    jade = []
    for s in (1, -1):
        zz = [zs0 - 0.005, k.P - 0.06, k.P - 0.16, k.P - 0.24, k.P - 0.33]
        ps = [Vector((s * (sk(z) + 0.035), 0.0, z)) for z in zz]
        ps[0] = Vector((s * (at(k, zs0)[0] + 0.05), 0.0, zs0 - 0.005))
        for p0, p1 in zip(ps, ps[1:]):
            jade.append(seg(k, N, p0, p1, 0.004, 0.004, t, 'pelvis', 6))
        jade += [bead(k, ps[1], 0.016, a, 'pelvis'),
                 hoop(k, ps[2], 0.034, 0.01, a, 'pelvis', rot=(math.pi / 2, 0, 0)),
                 bead(k, ps[3], 0.014, t, 'pelvis'),
                 hoop(k, ps[4] + Vector((0, 0, 0.01)), 0.024, 0.008, a, 'pelvis', rot=(math.pi / 2, 0, 0)),
                 tassel(k, ps[4] + Vector((0, 0, -0.016)), 0.12, 0.012, t, 'pelvis')]
    emb = back_pt(k, k.S3 - 0.04, 0.026)
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + 0.03 * smoothstep(k.Sx, k.LA - 0.05, abs(p.x)) * (1.0 if p.z > k.Wst else 0.0), trim=0, smooth=6),
                  # layered collars: cinnabar over jade over the robe, and three rings round the neck
                  lapel(k, [t], (0.085, k.Nc + 0.01), (-0.16, k.S3 - 0.1), 0.06, 0.036),
                  lapel(k, [a], (0.125, k.Nc - 0.01), (-0.125, k.S3 - 0.14), 0.04, 0.03),
                  lapel(k, [t], (-0.085, k.Nc + 0.01), (0.005, k.S3 - 0.02), 0.05, 0.03),
                  gorget(k, t, 0.02, 0.03, dz=-0.004), gorget(k, a, 0.013, 0.022, dz=0.02),
                  hang(k, [t, t], *L1, split=False, band=0.05),
                  no_loose(hang(k, [m, t], *L2, split=True, band=0.06)),
                  waist_band(k, [t, a], zs0, zs1, 0.05),
                  belt(k, a, zs0 + 0.004, 0.013, 0.062),
                  disc(k, N, chest_pt(k, (zs0 + zs1) / 2, 0.056), 0.034, 0.008, a, 'spine_01', rot=(math.pi / 2, 0, 0), verts=8),
                  apron, jade,
                  # the emblem on the back: an octagon with a disc in it
                  disc(k, N, emb, 0.11, 0.005, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=8),
                  disc(k, N, emb + Vector((0, 0.007, 0)), 0.085, 0.004, m, 'spine_03', rot=(math.pi / 2, 0, 0), verts=8),
                  disc(k, N, emb + Vector((0, 0.012, 0)), 0.04, 0.004, a, 'spine_03', rot=(math.pi / 2, 0, 0), verts=20),
                  # the square sleeves of the vestment
                  [sleeve_bag(k, s, [m, t], k.LA - 0.085, k.HA - 0.012, 0.066, 0.085, 0.38, sq=2.6, round_end=0.0, nu=32) for s in (1, -1)]]
    # the lotus crown on the topknot, a long pin through it with tassels at its ends
    cc = Vector((0, hd.cy + 0.02, k.T - 0.012))
    petals = []
    for i in range(6):
        b = i / 6 * 2 * math.pi + math.pi / 6
        rd = Vector((math.sin(b), -math.cos(b), 0))
        tv = Vector((math.cos(b), math.sin(b), 0))
        up = (Vector((0, 0, 1)) + rd * 0.42).normalized()
        c0 = cc + rd * 0.046 + Vector((0, 0, 0.014))
        petals.append(fin(k, [c0, c0 + tv * 0.03, c0 + tv * 0.044 + up * 0.045, c0 + tv * 0.03 + up * 0.085, c0 + up * 0.105,
                              c0 - tv * 0.03 + up * 0.085, c0 - tv * 0.044 + up * 0.045, c0 - tv * 0.03], m, 'Head', thick=0.008))
    pin_z = cc.z + 0.06
    S['head'] = [helm(k, A, 0.055, -0.2, 0.026, smooth=10, mats=[m, t]),
                 head_band(k, N, k.EY + 0.06, 0.011, t, pad=0.031),
                 seg(k, N, cc, cc + Vector((0, 0, 0.1)), 0.05, 0.042, t, 'Head', 12),
                 petals,
                 ball(k, N, cc + Vector((0, 0, 0.11)), 0.022, a, 'Head'),
                 seg(k, N, (-0.17, cc.y, pin_z), (0.17, cc.y, pin_z), 0.0075, 0.0075, a, 'Head', 8),
                 [bead(k, (s * 0.17, cc.y, pin_z), 0.016, a, 'Head') for s in (1, -1)],
                 [tassel(k, (s * 0.17, cc.y, pin_z - 0.012), 0.16, 0.012, t, 'Head') for s in (1, -1)],
                 ball(k, N, (0, fy(k, k.EY + 0.068, 0.0) - 0.03, k.EY + 0.068), 0.015, a, 'Head', sc=(1, 0.6, 1.2))]
    # the pibo: over the shoulders, a loop before the knees, both ends streaming down the back
    def sk_y(z, x, sgn):
        R = sk(z)
        return 0.02 + sgn * 0.82 * math.sqrt(max(0.0, R * R - x * x))

    def fr(z, x, gap=0.045):
        y = sk_y(z, x, -1) if z < zt else fy(k, z, x)
        if abs(x) < 0.12 and z < ap_top:
            y = min(y, ap_y(z))
        return y - gap
    pts, fcs = [], []
    for s in (-1, 1):
        sh = 0.135
        cy_ = k.b['clavicle_l'].y
        side_pts = [((s * 0.34, sk_y(k.FO + 0.22, 0.34, 1) + 0.08, k.FO + 0.22), (0, 1, 0)),
                    ((s * 0.27, sk_y(k.P - 0.25, 0.27, 1) + 0.06, k.P - 0.25), (0, 1, 0)),
                    ((s * 0.2, max(by(k, k.Wst) + 0.075, sk_y(zt, 0.2, 1) + 0.05), k.Wst + 0.02), (0, 1, 0)),
                    ((s * 0.16, by(k, k.S3) + 0.05, k.S3 + 0.02), (0, 1, 0.3)),
                    ((s * sh, cy_ + 0.05, top_z(k, s * sh, cy_ + 0.05) + 0.035), (0, 0.5, 1)),
                    ((s * sh, cy_ - 0.03, top_z(k, s * sh, cy_ - 0.03) + 0.035), (0, -0.5, 1)),
                    ((s * 0.16, fy(k, k.S3 + 0.06, s * 0.16) - 0.045, k.S3 + 0.06), (0, -1, 0.3)),
                    ((s * 0.2, min(fy(k, k.Wst + 0.02, s * 0.2) - 0.075, ap_y0 - 0.02), k.Wst + 0.02), (0, -1, 0)),
                    ((s * 0.25, fr(k.P - 0.18, s * 0.25), k.P - 0.18), (0, -1, 0)),
                    ((s * 0.19, fr(k.CA + 0.1, s * 0.19), k.CA + 0.1), (0, -1, 0))]
        if s > 0:
            side_pts = side_pts[::-1]
            pts.append((0.0, fr(k.CA - 0.01, 0.0), k.CA - 0.01))
            fcs.append((0, -1, 0))
        for p, f_ in side_pts:
            pts.append(p)
            fcs.append(f_)
    pibo = ribbon(k, pts, fcs, lambda v: 0.05 + 0.03 * (abs(2 * v - 1) ** 6), [a, t], lambda p: spine_w(k, p.z), nv=90, thick=0.007, rim=(0, 0, 2, 2))
    S['shoulders'] = [pibo]
    for s in (1, -1):
        y_ = k.b['clavicle_l'].y + 0.01
        c = Vector((s * 0.135, y_, top_z(k, s * 0.135, y_) + 0.05))
        S['shoulders'] += [bead(k, c, 0.022, t, 'spine_03', sc=(1, 1, 0.7)), hoop(k, c, 0.026, 0.006, a, 'spine_03')]
    S['legs'] = [legs_shell(k, A, 'garment', lambda p, r: 0.02 + 0.03 * math.sin(math.pi * min(1, max(0, (k.Wst - p.z) / (k.Wst - k.FO - 0.06)))), smooth=6)]
    S['hands'] = [hands_shell(k, A, 'garment', lambda p, r: 0.005 if r == 'Hands' else 0.014),
                  wrist_ring(k, k.HA - 0.035, 0.014, a, 0.02),
                  wrist_ring(k, k.HA - 0.012, 0.008, t, 0.016)]
    for s in (1, -1):
        hb = k.b['hand_l']
        c = Vector((s * (hb.x + 0.045), hb.y, hb.z + 0.022))
        S['hands'] += [disc(k, N, c, 0.018, 0.005, t, 'hand_' + side(s), verts=8), bead(k, c + Vector((0, 0, 0.006)), 0.011, a, 'hand_' + side(s))]
    S['feet'] = [feet_shell(k, A, 'garment', lambda p, r: 0.012, mats=[m, t]),
                 [cloud_toe(k, s, t, h=0.085, w=0.058, lobes=3) for s in (1, -1)],
                 [sole(k, s, t, 0.032, 0.01) for s in (1, -1)]]
    for s in (1, -1):
        x0, x1, y0, y1, z0 = foot_box(k, s)
        S['feet'].append(bead(k, ((x0 + x1) / 2, y0 - 0.002, z0 + 0.085), 0.013, a, 'ball_' + side(s)))
    return S
