"""Dunhuang's armour (category armor): three sets of iron, bronze and gilt plate.

Original designs after Tang-era sources (tomb guardian figures, the Dunhuang
murals of armoured guardians, excavated lamellae), not after any game:

    band 1 (Lv 2)
        Frontier Lamellar   iron, bronze, brown leather: a quilted leather coat under
                            a front and a back panel of iron lamellae hung from
                            shoulder straps (the "two-panel" liangdang), a short
                            lamellar skirt, a round bowl helmet with a knob and a
                            lamellar curtain, small shoulder caps, wrapped boots
    band 2 (Lv 12)
        Bronze Scale        bronze, teal lacquer, deep teal cloth: a scale coat to
                            the knee over a cloth robe, a standing lacquer neck
                            guard, a cord down the chest knotted round the ribs,
                            layered shoulder sleeves, a helmet with upturned ear
                            flaps and a red-less tassel, flared vambraces
    band 3 (Lv 22)
        Dawn Mirror         ivory lacquer, gold, crimson silk: the general's
                            "bright light" armour, two round chest mirrors on a
                            cross of cords, beasts' heads on the shoulders swallowing
                            the arms, a beast mask at the belly, a crimson apron and
                            streamers, a helmet with upswept phoenix wings and a
                            spike with a silk tassel, upturned boot toes

Every function returns {slot: pieces}; east_armour.py joins each slot into the
mesh A_armor<band>_<slot> with the materials AM_main / AM_trim / AM_accent and
injects the helpers of city_armour.py and build_characters.py here.
"""
import math

from mathutils import Vector


# ------------------------------------------------------------------ helpers of our own
def lamellar(p, row=0.045, n=26, depth=0.012):
    """Rows of small plates laced together: each row stands out at its lower
    edge, and the plates of a row are parted by shallow slits (staggered)."""
    v = p.z / row
    r = math.floor(v)
    f = v - r
    col = abs(math.sin(ang(p) * n / 2 + r * math.pi / 2))
    return depth * (0.6 * (1.0 - f) + 0.4 * min(1.0, col * 3.0))


def quilt(p, step=0.05, depth=0.006):
    """Padded cloth: shallow diamonds."""
    a = ang(p) * 0.18
    return depth * abs(math.sin((p.z + a) / step * math.pi)) * abs(math.sin((p.z - a) / step * math.pi))


def strap_over(k, s, z_front, z_back, w, mat, x=0.1, out=0.045, top=0.035):
    """A strap from the chest over the shoulder down the back (three straight runs)."""
    f = chest_pt(k, z_front, out, s * x)
    t0 = Vector((s * x, k.b['spine_03'].y - 0.05, k.Nc + top - 0.01))
    t1 = Vector((s * x, k.b['spine_03'].y + 0.05, k.Nc + top - 0.015))
    b = Vector((s * x, back_y(k, z_back) + out, z_back))
    return [strip(k, f, t0, w, 0.01, mat, 'spine_03'), strip(k, t0, t1, w, 0.01, mat, 'spine_03'), strip(k, t1, b, w, 0.01, mat, 'spine_03')]


def lace(objs, mat, z_top, period, frac=0.25, cols=0.0, shell=False, k=None):
    """Colour the lacing of lamellae: the lower `frac` of every row of plates
    (rows `period` high, counted down from z_top) and, with `cols` (radians),
    staggered seams between the plates of a row, take `mat` (added to the
    piece). shell: the piece is cut from the body (its coordinates are the body's)."""
    for o in flat(objs):
        me = o.data
        if mat.name not in [m_.name for m_ in me.materials if m_]:
            me.materials.append(mat)
        idx = [m_.name if m_ else '' for m_ in me.materials].index(mat.name)
        mw = k.mw if shell else None
        for pg in me.polygons:
            c = mw @ pg.center if shell else pg.center.copy()
            if pg.material_index != 0:
                continue
            v = (z_top - c.z) / period
            row = math.floor(v)
            f = v - row
            hit = f > 1.0 - frac
            if cols and not hit:
                u = ang(c) / cols + 0.5 * row
                hit = (u - math.floor(u)) < 0.16 and f > 0.1
            if hit:
                pg.material_index = idx
    return objs


def foot_box(k, s):
    """The extent of one foot below the ankle: x min/max, toe y, heel y, sole z."""
    ps = [p for p in _pts(k) if p.z < k.FO + 0.0 and s * p.x > 0.02]
    return (min(p.x for p in ps), max(p.x for p in ps), min(p.y for p in ps), max(p.y for p in ps), min(p.z for p in ps))


def boot(k, A, top, off_leg, mats=None, cap=None, sole=None, upturn=0.0, smooth=14):
    """Footwear: a boot shell washed smooth over the toes, a rounded toe cap,
    a sole standing out round the foot; `upturn` raises the toe into a curl."""
    mats = mats or [A['main'], A['trim']]
    o = [shell(k, A, lambda c, r: r == 'Feet' or (r == 'Calves' and c.z < top), lambda p, r: 0.016 + 0.01 * smoothstep(k.FO - 0.02, k.FO - 0.07, p.z) if r == 'Feet' else off_leg(p),
               1, smooth, Z(top), mats)]
    for s in (1, -1):
        x0, x1, ty, hy, zs = foot_box(k, s)
        cx, w = (x0 + x1) / 2, (x1 - x0) / 2
        fb, bb = 'foot_' + side(s), 'ball_' + side(s)
        L = hy - ty
        o.append(soft(prim(k, N, 'cube', (cx, (ty + hy) / 2 - 0.006, zs + 0.006), sole or A['trim'], fb, scale=(w + 0.016, L / 2 + 0.018, 0.011)), {fb: 0.6, bb: 0.4}))
        o.append(soft(ball(k, N, (cx, ty + 0.055, zs + 0.034), 1.0, cap or mats[0], bb, sc=(w + 0.017, 0.075, 0.04)), {bb: 0.8, fb: 0.2}))
        if upturn:
            t_, _ = bent(k, N, (cx, ty + 0.0, zs + 0.035), (0, -1, 0.5), [(0.03, 0.024, 0.018, -0.6, 0), (0.035, 0.018, 0.006, -0.8, 0)], cap or mats[0], bb, 10)
            o.append(t_)
    return o


def toe_y(k, s):
    fx = k.b['foot_l'].x * s
    return min(p.y for p in _pts(k) if p.z < k.FO - 0.02 and abs(p.x - fx) < 0.04)


def beast(k, s, mats, x_mouth):
    """A beast's head on the shoulder, looking down the arm; the arm comes out
    of its open jaws (a ring round the upper arm at x_mouth)."""
    t, a = mats
    bone = 'upperarm_' + side(s)
    c = shoulder(k, s, 0.0, 0.085)
    o = [ball(k, N, c, 0.072, t, bone, sc=(1.05, 0.95, 0.72)),                                    # the brow and skull
         ball(k, N, c + Vector((s * 0.058, 0, -0.022)), 0.046, t, bone, sc=(1.05, 0.9, 0.55)),       # the upper jaw over the arm
         ball(k, N, c + Vector((s * 0.1, 0, -0.03)), 0.018, a, bone, sc=(0.8, 1.3, 0.8)),            # the nose
         [ball(k, N, c + Vector((s * 0.05, e * 0.038, 0.022)), 0.014, a, bone) for e in (1, -1)],    # the eyes
         [ball(k, N, c + Vector((s * 0.036, e * 0.045, 0.03)), 0.022, t, bone, sc=(1.3, 0.6, 0.5)) for e in (1, -1)]]  # the brows
    # horns curving back over the shoulder
    for e in (1, -1):
        h, _ = bent(k, N, c + Vector((-s * 0.0, e * 0.04, 0.035)), (-s * 0.6, e * 0.35, 0.75),
                    [(0.045, 0.013, 0.01, 0, -s * 0.5), (0.04, 0.01, 0.003, 0, 0)], t, bone, 8)
        o.append(h)
    # fangs at the corners of the jaws
    for e in (1, -1):
        o.append(spike(k, c + Vector((s * 0.085, e * 0.038, -0.045)), (s * 0.2, 0, -1), 0.03, 0.008, t, bone))
    # a mane of flames behind the head
    for i in range(5):
        b = -1.0 + i * 0.5
        o.append(plume(k, c + Vector((-s * 0.04, math.sin(b) * 0.05, 0.01 + math.cos(b) * 0.03)), (-s * 0.6, math.sin(b) * 0.9, 0.6 + 0.4 * math.cos(b)),
                       0.08 + 0.02 * math.cos(b), 0.022, a if i % 2 else t, bone, flat=0.01, twist=math.pi / 2))
    return on_shoulder(o, s, 0.55)


# ================================================================== band 1
def armor1(k, A):
    """Frontier Lamellar: a quilted leather coat under two panels of iron
    lamellae hung from shoulder straps, a short lamellar skirt, a bowl helmet."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.075
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.022 + quilt(p), trim=1, smooth=8, mats=[a, t]),
                  # the two panels: lamellae in rows, front and back
                  lace([breast(k, [m, t], k.Nc - 0.07, k.Wst + 0.04, half=1.02, bulge=0.016, lame=6, pad=0.032, nu=24, nv=24),
                        breast(k, [m, t], k.Nc - 0.06, k.Wst + 0.04, half=1.0, bulge=0.012, lame=6, pad=0.032, nu=24, nv=24, back=True)],
                       a, k.Nc - 0.07, (k.Nc - 0.07 - k.Wst - 0.04) / 6, frac=0.2, cols=0.17),
                  [strap_over(k, s, k.Nc - 0.075, k.Nc - 0.07, 0.04, a, x=0.095, out=0.05) for s in (1, -1)],
                  [ball(k, N, chest_pt(k, k.Nc - 0.075, 0.058, s * 0.095), 0.011, t, 'spine_03') for s in (1, -1)],
                  # the padded collar
                  gorget(k, a, 0.022, 0.03),
                  belt(k, a, zb, 0.022, 0.06),
                  box(k, N, chest_pt(k, zb, 0.075), (0.03, 0.01, 0.026), t, 'spine_01'),
                  hang(k, [a, t], k.P + 0.03, k.TH - 0.2, 0.2, 0.27, split=True, band=0.03, stiff=0.6)]
    # the skirt: four lamellar flaps, parted at the front, the back and the hips
    for s in (1, -1):
        S['chest'] += lace([tasset(k, [m, t], s * 0.1, s * 1.5, zb - 0.02, 0.24, lame=3, pad=0.06, flare=0.07, point=0.0, nu=12, nv=12),
                            tasset(k, [m, t], s * 1.62, s * 3.06, zb - 0.02, 0.24, lame=3, pad=0.06, flare=0.07, point=0.0, nu=12, nv=12)],
                           a, zb - 0.02, 0.08, frac=0.25, cols=0.2)
    top = Vector((0, hd.cy, k.T + 0.03))
    S['head'] = [helm(k, A, 0.035, -0.12, 0.03, smooth=10),
                 head_band(k, N, k.EY + 0.05, 0.012, t, pad=0.04),
                 # four riveted bands over the bowl, meeting at the knob
                 [strip(k, (math.sin(b) * (hd.rx + 0.035), hd.cy - math.cos(b) * (hd.ry + 0.035), k.EY + 0.055),
                        (math.sin(b) * (hd.rx * 0.55), hd.cy - math.cos(b) * (hd.ry * 0.55), k.T + 0.015), 0.022, 0.008, t, 'Head',
                        wd=(math.cos(b), math.sin(b), 0)) for b in (0.0, math.pi / 2, math.pi, -math.pi / 2)],
                 disc(k, N, top + Vector((0, 0, -0.012)), 0.04, 0.012, t, 'Head', verts=16),
                 seg(k, N, top, top + Vector((0, 0, 0.05)), 0.014, 0.006, m, 'Head', 8),
                 ball(k, N, top + Vector((0, 0, 0.055)), 0.016, t, 'Head'),
                 # the lamellar curtain round the sides and back
                 lace(neck_guard(k, [m, t], drop=0.13, flare=0.05, start=0.32, lame=3, pad=0.04), a, k.EY, 0.13 / 3, frac=0.25)]
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=2, w=0.1, d=0.108, h=0.098, step=0.04, drop=0.035, grow=0.04, arm=0.45, nu=10, nv=4)
        S['shoulders'].append(on_shoulder(ball(k, N, shoulder(k, s, 0.0, 0.1), 0.014, t, 'upperarm_' + side(s)), s, 0.45))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.02 + (0.005 * abs(math.sin(p.z * 70)) if r == 'Calves' else quilt(p, 0.06, 0.005)), smooth=6, mats=[a, t])]
    for s in (1, -1):
        kn = knee(k, s, 0.026)
        S['legs'].append(ball(k, N, kn, 0.05, m, 'calf_' + side(s), sc=(1, 0.5, 1.1)))
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.018, mats=[a, t]),
                  arm_ring(k, N, k.HA - 0.04, 0.009, t, pad=0.02, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.LA + 0.05, 0.009, t, pad=0.022, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        # iron splints laced over the leather bracer
        for d in (-0.024, 0.0, 0.024):
            S['hands'].append(strip(k, forearm(k, s, 0.2, up=0.036, front=d), forearm(k, s, 0.78, up=0.03, front=d), 0.018, 0.008, m, 'lowerarm_' + side(s), wd=(0, 1, 0)))
    S['feet'] = [boot(k, A, k.CA - 0.05, lambda p: 0.026 + 0.004 * abs(math.sin(p.z * 70)), mats=[a, t], cap=a, sole=m),
                 leg_ring(k, N, k.CA - 0.08, 0.01, t, pad=0.03),
                 leg_ring(k, N, k.FO + 0.075, 0.012, t, pad=0.032)]
    return S


# ================================================================== band 2
def armor2(k, A):
    """Bronze Scale: a scale coat to the knee over a cloth robe, a lacquered
    neck guard, layered sleeves on the shoulders, a helmet with upturned flaps."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.08
    zr = k.S3 - 0.06
    S['chest'] = [lace(chest_shell(k, A, 'armor', lambda p, r: 0.026 + scales(p, 0.016, 0.045, 11), trim=1, smooth=16, subdiv=1), t, 0.0, 0.045, frac=0.3, shell=True, k=k),
                  # the cord: down from the collar, knotted, then round the ribs
                  strip(k, chest_pt(k, k.Nc - 0.03, 0.05), chest_pt(k, zr, 0.052), 0.022, 0.01, t, 'spine_03'),
                  body_ring(k, N, zr, 0.012, t, 'spine_03', pad=0.05),
                  ball(k, N, chest_pt(k, zr, 0.064), 0.022, t, 'spine_03', sc=(1.3, 0.7, 0.9)),
                  [strip(k, chest_pt(k, zr, 0.06, s * 0.02), chest_pt(k, zr - 0.09, 0.06, s * 0.05), 0.018, 0.008, t, 'spine_02') for s in (1, -1)],
                  # the belly plate of lacquer under the cord
                  breast(k, [t, m], k.Wst + 0.14, k.Wst + 0.02, half=0.85, bulge=0.012, pad=0.045, nv=4, nu=10),
                  # the belt with square plaques
                  belt(k, t, zb, 0.02, 0.06),
                  [plaque(k, Vector((math.sin(b) * (at(k, zb)[0] + 0.07), at(k, zb)[2] - math.cos(b) * (at(k, zb)[1] + 0.07), zb)), 0.032, 0.036, 0.012, m, 'pelvis', rot=(0, 0, -b))
                   for b in (-1.1, -0.65, -0.22, 0.22, 0.65, 1.1)],
                  hang(k, [a, t], k.P + 0.03, k.CA - 0.12, 0.2, 0.3, split=True, band=0.04, stiff=0.6)]
    for s in (1, -1):
        S['chest'] += lace([tasset(k, [m, t], s * 0.08, s * 1.55, zb - 0.025, 0.36, lame=5, pad=0.065, flare=0.09, point=0.0, nu=10, nv=20),
                            tasset(k, [m, t], s * 1.6, s * 3.08, zb - 0.025, 0.36, lame=5, pad=0.065, flare=0.09, point=0.0, nu=10, nv=20)],
                           t, zb - 0.025, 0.072, frac=0.3)
    # the helmet: a round bowl, ear flaps turned up against its sides, a neck curtain, a tassel
    flaps = []
    for s in (1, -1):
        x0 = s * (hd.rx + 0.045)
        pts = [(x0, hd.cy - 0.005, k.EY - 0.02)]
        for i in range(9):
            q = math.pi * (0.05 + 0.9 * i / 8)
            pts.append((x0 + s * 0.02 * math.sin(q), hd.cy - math.cos(q) * 0.085, k.EY + 0.01 + math.sin(q) * 0.085))
        flaps.append(fin(k, pts, t, 'Head', thick=0.01))
        flaps.append(ball(k, N, (x0 + s * 0.01, hd.cy - 0.005, k.EY + 0.02), 0.014, m, 'Head'))
    top = Vector((0, hd.cy, k.T + 0.025))
    S['head'] = [helm(k, A, 0.03, -0.12, 0.032, smooth=10),
                 head_band(k, N, k.EY + 0.045, 0.014, t, pad=0.042),
                 flaps,
                 neck_guard(k, [t, m], drop=0.12, flare=0.07, start=0.3, lame=2, pad=0.045),
                 # the brow plate: a point over the nose
                 fin(k, [(0, hd.front - 0.046, k.EY + 0.03), (-0.05, hd.front - 0.04, k.EY + 0.06), (0, hd.front - 0.05, k.EY + 0.1), (0.05, hd.front - 0.04, k.EY + 0.06)], t, 'Head', thick=0.01),
                 seg(k, N, top + Vector((0, 0, -0.02)), top + Vector((0, 0, 0.05)), 0.035, 0.012, t, 'Head', 12),
                 ball(k, N, top + Vector((0, 0, 0.055)), 0.017, m, 'Head'),
                 [plume(k, top + Vector((0, 0, 0.06)), (math.sin(b) * 0.5, math.cos(b) * 0.5 + 0.2, -0.6), 0.09, 0.016, a, 'Head', flat=0.01) for b in (0, 1.25, 2.5, 3.75, 5.0)]]
    # the shoulders: a lacquer neck guard lying on them, and layered sleeves of scale
    S['shoulders'] = [capelet(k, [t, m], 0.2, 0.07, rows=4, y_scale=0.72, clear=0.05)]
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=3, w=0.11, d=0.112, h=0.1, step=0.038, drop=0.04, grow=0.05, sq=1.0, arm=0.5, nu=12, nv=4)
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.022 + (0.01 * smoothstep(0.1, 0.0, abs(p.z - k.CA)) if r == 'Calves' else 0.004), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.03)
        bone = 'calf_' + side(s)
        S['legs'] += [disc(k, N, kn, 0.05, 0.012, t, bone, rot=(math.pi / 2, 0, 0), verts=16),
                      ball(k, N, kn + Vector((0, -0.01, 0)), 0.022, m, bone, sc=(1, 0.5, 1))]
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.02),
                  arm_ring(k, N, k.HA - 0.035, 0.011, t, pad=0.022, bones=('lowerarm_l', 'lowerarm_r')),
                  [cuff(k, s, [m, t], k.LA + 0.09, k.LA - 0.005, 0.06, 0.082, 'lowerarm_' + side(s)) for s in (1, -1)]]
    for s in (1, -1):
        S['hands'].append(strip(k, forearm(k, s, 0.25, up=0.04), forearm(k, s, 0.8, up=0.033), 0.03, 0.01, t, 'lowerarm_' + side(s), wd=(0, 1, 0)))
    S['feet'] = [boot(k, A, k.CA - 0.04, lambda p: 0.028, cap=t, sole=a),
                 [boot_cuff(k, s, [m, t], k.CA - 0.12, k.CA - 0.04, 0.03, 0.06, peak=0.05) for s in (1, -1)],
                 leg_ring(k, N, k.FO + 0.09, 0.011, t, pad=0.032)]
    for s in (1, -1):
        x = s * k.b['calf_l'].x
        S['feet'].append(strip(k, Vector((x, front_y(k, k.CA - 0.13, x, 0.04) - 0.034, k.CA - 0.12)),
                               Vector((x, front_y(k, k.FO + 0.1, x, 0.04) - 0.036, k.FO + 0.1)), 0.03, 0.01, t, 'calf_' + side(s)))
    return S


# ================================================================== band 3
def armor3(k, A):
    """Dawn Mirror: the general's armour of two round chest mirrors on a cross
    of cords, beasts on the shoulders, a beast mask at the belly, a crimson
    apron, a phoenix-winged helmet with a tasselled spike."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.08
    zm = k.S3 + 0.02
    zr = k.S3 - 0.085
    mx = 0.09 * k.w
    mirrors = []
    for s in (1, -1):
        c = chest_pt(k, zm, 0.058, s * mx)
        mirrors += [disc(k, N, c, 0.074, 0.012, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=28),
                    disc(k, N, c + Vector((0, -0.008, 0)), 0.058, 0.008, m, 'spine_03', rot=(math.pi / 2, 0, 0), verts=28),
                    torus(k, N, c + Vector((0, -0.013, 0)), 0.04, 0.004, t, 'spine_03', rot=(math.pi / 2, 0, 0)),
                    ball(k, N, c + Vector((0, -0.012, 0)), 0.018, t, 'spine_03', sc=(1, 0.5, 1))]
    bc = back_pt(k, zm, 0.05)
    mirrors += [disc(k, N, bc, 0.085, 0.012, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=24),
                disc(k, N, bc + Vector((0, 0.008, 0)), 0.068, 0.008, m, 'spine_03', rot=(math.pi / 2, 0, 0), verts=24)]
    # the belly mask: a beast face holding the belt in its jaws
    fc = chest_pt(k, zb + 0.005, 0.085)
    mask = [ball(k, N, fc, 0.056, t, 'spine_01', sc=(1.1, 0.5, 0.95)),
            ball(k, N, fc + Vector((0, -0.024, -0.018)), 0.026, t, 'spine_01', sc=(1.3, 0.8, 0.7)),
            [ball(k, N, fc + Vector((e * 0.026, -0.024, 0.018)), 0.011, a, 'spine_01') for e in (1, -1)],
            [spike(k, fc + Vector((e * 0.04, -0.01, 0.035)), (e * 0.7, 0.1, 1), 0.04, 0.01, t, 'spine_01') for e in (1, -1)],
            torus(k, N, fc + Vector((0, -0.028, -0.045)), 0.022, 0.006, t, 'spine_01', rot=(math.pi / 2, 0, 0))]
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.024 + (lamellar(p, 0.038, 30, 0.01) if p.z < k.S3 - 0.1 else 0.006), trim=1, smooth=8, subdiv=1),
                  # the chest plate behind the mirrors, and a gilt collar
                  breast(k, [m, t], k.Nc - 0.055, k.S3 - 0.08, half=1.2, bulge=0.02, pad=0.03, nu=14, nv=6),
                  breast(k, [m, t], k.Nc - 0.05, k.S3 - 0.06, half=1.1, bulge=0.012, pad=0.03, nv=5, back=True),
                  gorget(k, t, 0.022, 0.034),
                  mirrors,
                  # the cords: down from the collar between the mirrors, knotted, round the ribs
                  strip(k, chest_pt(k, k.Nc - 0.03, 0.05), chest_pt(k, zr, 0.056), 0.02, 0.01, a, 'spine_03'),
                  body_ring(k, N, zr, 0.012, a, 'spine_03', pad=0.052),
                  ball(k, N, chest_pt(k, zr, 0.068), 0.022, a, 'spine_03', sc=(1.4, 0.7, 0.9)),
                  [strip(k, chest_pt(k, zr - 0.01, 0.062, s * 0.02), chest_pt(k, zr - 0.11, 0.062, s * 0.055), 0.02, 0.008, a, 'spine_02') for s in (1, -1)],
                  belt(k, t, zb, 0.024, 0.065), belt(k, a, zb + 0.04, 0.016, 0.058),
                  mask,
                  # the crimson apron before the thighs, and two streamers behind
                  tabard(k, [a, t], zb - 0.03, k.CA + 0.02, 0.16, 0.13, out=0.085, fwd=0.05, tip=0.04),
                  [strip(k, back_pt(k, zb, 0.075) + Vector((s * 0.06, 0, -0.01)), back_pt(k, zb, 0.075) + Vector((s * 0.1, 0.07, -0.52)), 0.06, 0.01, a, 'pelvis') for s in (1, -1)],
                  hang(k, [a, t], k.P + 0.03, k.CA - 0.1, 0.2, 0.3, split=True, band=0.04, stiff=0.6)]
    # the skirt: long lamellar panels at the sides and behind, gilt-edged
    for s in (1, -1):
        S['chest'] += lace([tasset(k, [m, t], s * 0.42, s * 1.75, zb - 0.03, 0.4, lame=6, pad=0.07, flare=0.1, point=0.0, nu=12, nv=24),
                            tasset(k, [m, t], s * 1.8, s * 3.06, zb - 0.03, 0.4, lame=6, pad=0.07, flare=0.1, point=0.0, nu=12, nv=24)],
                           a, zb - 0.03, 0.4 / 6, frac=0.2, cols=0.16)
    # the helmet: phoenix wings swept up from the ear flaps, a spike with a tassel
    wings = []
    for s in (1, -1):
        x0 = s * (hd.rx + 0.04)
        root = (x0, hd.cy - 0.03, k.EY - 0.03)
        pts = [root, (x0, hd.cy + 0.06, k.EY - 0.04)]
        for i in range(7):
            q = i / 6
            # the feathered upper edge, sweeping up and back to a point
            pts.append((x0 + s * 0.05 * q, hd.cy + 0.07 + 0.06 * q - 0.012 * (i % 2), k.EY + 0.02 + 0.2 * q ** 1.2 + 0.012 * (i % 2)))
        pts += [(x0 + s * 0.06, hd.cy + 0.1, k.T + 0.11), (x0 + s * 0.035, hd.cy - 0.02, k.EY + 0.13), (x0 + s * 0.01, hd.cy - 0.07, k.EY + 0.04)]
        wings.append(fin(k, pts, t, 'Head', thick=0.012))
        wings.append(disc(k, N, (x0 + s * 0.008, hd.cy - 0.025, k.EY + 0.0), 0.026, 0.01, t, 'Head', rot=(0, math.pi / 2, 0), verts=14))
        wings.append(ball(k, N, (x0 + s * 0.014, hd.cy - 0.025, k.EY + 0.0), 0.012, a, 'Head'))
    top = Vector((0, hd.cy, k.T + 0.03))
    S['head'] = [helm(k, A, 0.03, -0.12, 0.034, smooth=10),
                 head_band(k, N, k.EY + 0.045, 0.015, t, pad=0.044),
                 wings,
                 neck_guard(k, [m, t], drop=0.13, flare=0.08, start=0.3, lame=3, pad=0.045),
                 # the brow: a gilt plaque with a jewel
                 fin(k, [(0, hd.front - 0.048, k.EY + 0.035), (-0.055, hd.front - 0.04, k.EY + 0.06), (-0.03, hd.front - 0.045, k.EY + 0.1), (0, hd.front - 0.05, k.EY + 0.125),
                         (0.03, hd.front - 0.045, k.EY + 0.1), (0.055, hd.front - 0.04, k.EY + 0.06)], t, 'Head', thick=0.01),
                 ball(k, N, (0, hd.front - 0.056, k.EY + 0.075), 0.015, a, 'Head', sc=(1, 0.6, 1.2)),
                 # the spike, its cup and the silk tassel round it
                 seg(k, N, top + Vector((0, 0, -0.025)), top + Vector((0, 0, 0.03)), 0.045, 0.02, t, 'Head', 14),
                 ball(k, N, top + Vector((0, 0, 0.04)), 0.022, t, 'Head'),
                 seg(k, N, top + Vector((0, 0, 0.05)), top + Vector((0, 0, 0.17)), 0.009, 0.002, t, 'Head', 8),
                 [plume(k, top + Vector((0, 0, 0.065)), (math.sin(b) * 0.55, math.cos(b) * 0.55 + 0.25, -0.5), 0.12, 0.018, a, 'Head', flat=0.012) for b in [i * 2 * math.pi / 7 for i in range(7)]]]
    S['shoulders'] = []
    for s in (1, -1):
        # a lamellar sleeve to mid arm, out of a beast's mouth
        S['shoulders'] += pauldron(k, s, [m, t], n=3, w=0.09, d=0.1, h=0.092, step=0.04, drop=0.035, grow=0.05, dx=0.075, dz=-0.03, arm=0.7, nu=12, nv=4)
        S['shoulders'] += beast(k, s, (t, a), k.UA + 0.1)
    S['shoulders'].append(arm_ring(k, N, k.UA + 0.085, 0.016, t, pad=0.05))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.022 + (lamellar(p, 0.04, 22, 0.008) if r == 'Thighs' else 0.004), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.032)
        bone = 'calf_' + side(s)
        # a lotus knee: a gilt boss in a ring of petals
        S['legs'] += [ball(k, N, kn, 0.05, m, bone, sc=(1, 0.55, 1.05)),
                      ball(k, N, kn + Vector((0, -0.02, 0)), 0.02, t, bone),
                      [plume(k, kn + Vector((0, 0.0, 0)), (math.sin(b), -0.35, math.cos(b)), 0.07, 0.026, t, bone, flat=0.008, twist=-b) for b in (-1.9, -0.95, 0.0, 0.95, 1.9)]]
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.02),
                  [cuff(k, s, [m, t], k.LA + 0.1, k.LA - 0.005, 0.06, 0.088, 'lowerarm_' + side(s)) for s in (1, -1)],
                  arm_ring(k, N, k.HA - 0.035, 0.012, t, pad=0.022, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.LA + 0.14, 0.009, t, pad=0.025, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        S['hands'].append(ball(k, N, forearm(k, s, 0.5, up=0.042), 0.016, a, 'lowerarm_' + side(s), sc=(1.2, 1, 0.7)))
    S['feet'] = [boot(k, A, k.CA - 0.04, lambda p: 0.03, cap=t, sole=a, upturn=1.0),
                 [boot_cuff(k, s, [t, t], k.CA - 0.11, k.CA - 0.03, 0.03, 0.07, peak=0.07) for s in (1, -1)],
                 leg_ring(k, N, k.FO + 0.09, 0.012, t, pad=0.034)]
    return S
