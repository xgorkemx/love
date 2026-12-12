"""Dunhuang's protectors: light leather armour for archers and spearmen, bands 1 to 3.

Three sets of our own design, drawn from Tang-era frontier dress (caravan
guards, mounted archers and the rangers of the western garrisons): rawhide and
lacquered lamellar, split riding coats, quivers, archers' bracers, felt boots,
belts with hanging plaques and fur trims. Each grows on the one before, and
all stay plainer than Constantinople's protectors (bands 4 to 6).

    band 1 (Lv 1-8)    Rawhide      caravan guard: a cloth-wrapped cap with a neck
                                    cloth and knot tails, a rawhide jerkin with a
                                    sash, a diagonal quiver on the back, four short
                                    flaps, round shoulder caps, felt boots
    band 2 (Lv 9-16)   Oxblood Hide mounted-archer officer: a lacquered lamellar vest
                                    over a riding coat split to the knee, a round
                                    collar, a belt of plaques with hanging straps, a
                                    closed quiver at the right hip, a stiff cap with
                                    two hanging tails, riding boots
    band 3 (Lv 17-24)  Stormhide    frontier ranger: a tall felt hat with a fur
                                    brim and ear flaps, a fur collar over a short
                                    cape, two silver mirrors on the chest, a long
                                    coat to mid-calf under lamellar side panels,
                                    three-lame pauldrons, fur-topped boots

Each band function returns {slot: pieces}; east_armour.py joins every slot into
A_protector<band>_<slot> and supplies the helpers of city_armour.py and
build_characters.py (bpy, garment, ball, torus, seg, surf, tasset ...).
"""
import math

from mathutils import Vector


# ------------------------------------------------------------------ helpers of our own
def lamellar(p, row=0.05, cols=11, depth=0.011):
    """Rows of small plates laced edge to edge: each row stands out at its lower
    edge, and the plates of a row are parted by shallow grooves, staggered row to row."""
    r = math.floor(p.z / row)
    v = (p.z / row) % 1.0
    g = min(1.0, 2.5 * abs(math.sin(ang(p) * cols + r * 1.5708)))
    return depth * (1.0 - v) * (0.45 + 0.55 * g)


def prot_shell(k, A, off, mats, trim=1, smooth=6, subdiv=0):
    """The chest shell over the protector's regions (torso, upper arms, top of the hips)."""
    # a little looser over the hips: the smoothing pulls the seat in, onto the trousers
    off2 = lambda p, r: off(p, r) + 0.012 * smoothstep(k.Wst + 0.02, k.P - 0.02, p.z)
    return lean(shell(k, A, lambda c, r: r in ('Torso', 'UpperArms') or (r == 'Hips' and c.z > k.P - 0.03), off2, trim, smooth, Z(k.P - 0.03), mats, subdiv), 0.5)


def prot_legs(k, A, off, mats, smooth=6, ratio=0.6):
    """Trousers; they draw in under the boot tops and under the chest piece at
    the waist, so the two shells there never lie on one another."""
    def off2(p, r):
        o = off(p, r)
        o *= 1.0 - 0.55 * smoothstep(k.CA - 0.1, k.CA - 0.16, p.z)
        return o * (1.0 - 0.6 * smoothstep(k.P - 0.11, k.P - 0.05, p.z))
    return lean(legs_shell(k, A, 'protector', off2, mats=mats, smooth=smooth), ratio)


def fur_roll(k, mat, minor, pad, dz=0.0):
    """A thick roll of fur round the base of the neck (a light gorget)."""
    z = k.Nc + 0.022 + dz
    rx, ry, cy = slice_r(k, z, 0.012, 0.11)
    rx, ry = rx + pad, ry + pad
    m_ = (rx + ry) / 2
    return prim(k, N, 'torus', (0, cy, z), mat, 'neck_01', scale=(rx, ry, m_), major_radius=1.0, minor_radius=minor / m_, major_segments=28, minor_segments=6)


def by_height(o, bones):
    """Skin a rigid piece to several bones by height: `bones` is [(z, bone), ...] from top to bottom."""
    o.vertex_groups.clear()
    gs = [o.vertex_groups.new(name=b) for _, b in bones]
    for v in o.data.vertices:
        z = (o.matrix_world @ v.co).z
        w = [0.0] * len(bones)
        if z >= bones[0][0]:
            w[0] = 1.0
        elif z <= bones[-1][0]:
            w[-1] = 1.0
        else:
            for i in range(len(bones) - 1):
                za, zb_ = bones[i][0], bones[i + 1][0]
                if za >= z >= zb_:
                    f = (za - z) / (za - zb_)
                    w[i], w[i + 1] = 1.0 - f, f
                    break
        for g, x in zip(gs, w):
            if x > 0:
                g.add([v.index], x, 'REPLACE')
    return o


def vest(k, mats, z_top, z_bot, pad=0.032, row=0.055, depth=0.014, cols=0, groove=0.4, nu=48, thick=0.012, straps=True, strap_w=0.042):
    """A cuirass round the trunk from z_top down to z_bot, standing off the
    body's outline (so no muscle shows through), made of rows of plates that
    stand out at their lower edges; with `cols` the plates of a row are parted
    by grooves, staggered row to row. Straps over the shoulders join the front
    and back halves (a Tang-era two-piece cuirass)."""
    n = max(1, round((z_top - z_bot) / row))
    nv = n * 2
    rings = [at(k, z_top + (z_bot - z_top) * j / nv, pad) for j in range(nv + 1)]

    def f(u, v):
        j = min(nv, int(round(v * nv)))
        rx, ry, cy = rings[j]
        b = u * 2 * math.pi
        fr = (v * n) % 1.0 if v < 0.999 else 1.0
        o_ = depth * fr
        if cols:
            ri = int(v * n)
            o_ *= (1.0 - groove) + groove * min(1.0, 2.5 * abs(math.sin(b * cols / 2 + ri * 1.5708)))
        z = z_top + (z_bot - z_top) * v
        return Vector((math.sin(b) * (rx + o_), cy - math.cos(b) * (ry + o_), z))
    o = surf(k, f, nu, nv, mats, 'spine_03', thick, rim=(0, 0, 1, 1), close_u=True)
    by_height(o, [(k.S3 + 0.05, 'spine_03'), (k.b['spine_02'].z, 'spine_02'), (k.Wst - 0.02, 'spine_01')])
    out = [o]
    if straps:
        rx, ry, cy = rings[0]
        for s in (1, -1):
            x = s * 0.105
            zt = max(p.z for p in _pts(k) if abs(p.x - x) < 0.012 and abs(p.y - cy) < 0.05 and p.z < k.Nc + 0.03)
            yf = cy - ry * math.cos(math.asin(min(0.95, abs(x) / rx))) - 0.004
            yb = cy + ry * math.cos(math.asin(min(0.95, abs(x) / rx))) + 0.004
            top = Vector((x, cy + 0.005, zt + pad + 0.012))
            for y in (yf, yb):
                pts = [Vector((x, y, z_top - 0.01)), Vector((x, y + (top.y - y) * 0.3, z_top + (top.z - z_top) * 0.62)), top]
                for a_, b_ in zip(pts, pts[1:]):
                    out.append(strip(k, a_, b_, strap_w, 0.01, mats[1], 'spine_03'))
    return out


def ring_pt(k, z, b, pad):
    """A point on the body's outline at height z, `pad` out, at the angle b (0 = front, pi / 2 = left)."""
    rx, ry, cy = at(k, z, pad)
    return Vector((math.sin(b) * rx, cy - math.cos(b) * ry, z))


def belt_hangers(k, z, angles, L, mats, pad=0.05, w=0.018, pw=0.03, ph=0.036):
    """Short straps hanging from the belt, each ending in a plaque (a Tang belt's pendants)."""
    out = []
    for i, b in enumerate(angles):
        top = ring_pt(k, z, b, pad)
        Li = L * (0.8 + 0.2 * (i % 2))
        bot = top + Vector((math.sin(b) * 0.012, -math.cos(b) * 0.012, -Li))
        bone = 'pelvis' if abs(math.sin(b)) < 0.5 else 'thigh_' + ('l' if math.sin(b) > 0 else 'r')
        out.append(strip(k, top, bot, w, 0.006, mats[0], bone, wd=(math.cos(b), math.sin(b), 0)))
        out.append(plaque(k, bot + Vector((math.sin(b) * 0.004, -math.cos(b) * 0.004, -ph * 0.35)), pw, ph, 0.008, mats[1], bone, rot=(0, 0, b)))
    return out


def belt_plaques(k, z, angles, mat, pad=0.05, w=0.034, h=0.034):
    return [plaque(k, ring_pt(k, z, b, pad + 0.004), w, h, 0.01, mat, 'spine_01', rot=(0, 0, b)) for b in angles]


def back_line(k, z0, z1, r):
    """How far back a straight thing must lie to pass behind the body between two heights."""
    return max(back_y(k, z0 + (z1 - z0) * i / 6) for i in range(7)) + r


def quiver_back(k, mats, r0, r1, z0, z1, x0, x1, arrows, bone=None, gap=0.03):
    """A quiver slung across the back from (x0, z0) up to (x1, z1), with arrows standing from its mouth."""
    m, t, a = mats
    y = back_line(k, z0, z1, max(r0, r1) + gap)
    B, T = Vector((x0, y, z0)), Vector((x1, y, z1))
    d = (T - B).normalized()
    bone = bone or {'spine_03': 0.6, 'spine_02': 0.4}
    b0 = next(iter(bone))
    out = [seg(k, N, B, T, r0, r1, m, b0, 12),
           disc(k, N, B - d * 0.006, r0 + 0.004, 0.012, t, b0, rot=tuple(d.to_track_quat('Z', 'Y').to_euler()), verts=12),
           seg(k, N, T - d * 0.03, T + d * 0.004, r1 + 0.008, r1 + 0.01, t, b0, 12),
           seg(k, N, B + d * 0.06, B + d * 0.09, r0 + 0.006, r0 + 0.006, t, b0, 12)]
    side_ = d.cross(Vector((0, 1, 0))).normalized()
    for i in range(arrows):
        u = (i / max(1, arrows - 1) - 0.5) * 2
        off = side_ * (u * r1 * 0.6) + Vector((0, (i % 2 - 0.5) * r1 * 0.6, 0))
        dd = (d + side_ * u * 0.12).normalized()
        a0 = T + off - dd * 0.04
        a1 = T + off + dd * (0.13 + 0.02 * (i % 2))
        out.append(seg(k, N, a0, a1, 0.005, 0.005, t, b0, 5))
        out.append(fin(k, [a1 - dd * 0.07, a1 - dd * 0.005 + side_ * 0.014, a1 + dd * 0.005, a1 - dd * 0.005 - side_ * 0.014], a, b0, thick=0.003))
    return soft(out, bone)


def baldric(k, mat, minor=0.026, tilt=38.0, z=None, grow=1.24):
    """A strap round the chest from the right shoulder to the left hip."""
    z = k.S3 - 0.05 if z is None else z
    rx, ry, cy = at(k, k.S3 - 0.06, 0.045)
    return prim(k, N, 'torus', (0, cy, z), mat, 'spine_02', rot=(0, math.radians(tilt), 0), scale=(rx * grow, ry * 1.06, rx),
                major_radius=1.0, minor_radius=minor / rx, major_segments=36, minor_segments=6)


def coat_panels(k, mats, z, length, front=(0.08, 1.3), back=(1.85, 3.08), flare=0.08, pad=0.05, point=0.0, thick=0.012, nv=6, nu=6):
    """A riding coat's skirts, split before, behind and at the sides: four panels, each following its thigh."""
    out = []
    for s in (1, -1):
        out += [tasset(k, mats, s * front[0], s * front[1], z, length, pad=pad, flare=flare, point=point, bone='thigh_' + side(s), thick=thick, nv=nv, nu=nu),
                tasset(k, mats, s * back[0], s * back[1], z, length * 1.04, pad=pad, flare=flare * 1.1, point=point, bone='thigh_' + side(s), thick=thick, nv=nv, nu=nu)]
    return out


def strap(k, mat, a, b, w=0.032, off=0.036):
    """A strap cut from the trunk's surface along the plane through a and b
    (both in the x-z plane): it runs over the chest and round the back alike."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    n = Vector((-d.z, 0, d.x))
    return garment(k, N, lambda c, r: r in ('Torso', 'Hips') and c.z > k.P - 0.02 and abs((c - a).dot(n)) < w,
                   lambda p, r: off, [mat], smooth=2, cuts=[(a + n * w, n), (a - n * w, n)])


def lean(o, ratio):
    """Fewer triangles for a shell whose detail is the body's own (fingers, toes):
    collapse it to `ratio`, keeping its skin weights and materials."""
    d = o.modifiers.new('lean', 'DECIMATE')
    d.ratio = ratio
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_move_to_index(modifier='lean', index=0)
    bpy.ops.object.modifier_apply(modifier='lean')
    return o


def prot_gloves(k, A, off, mats, ratio=0.3):
    """Gloves and bracers over the protector's hands and forearms."""
    return lean(hands_shell(k, A, 'protector', off, mats=mats), ratio)


def prot_boots(k, A, mats, top, off=0.012, leg=0.022, flare=0.0, smooth=10):
    """Boots to `top` under the knee: the toes smoothed away into one round
    front (the bare foot's toes must not show), a little looser up the leg."""
    return lean(shell(k, A, lambda c, r: r == 'Feet' or (r == 'Calves' and c.z < top),
                      lambda p, r: off if r == 'Feet' else leg + flare * smoothstep(top - 0.14, top, p.z), 1, smooth, Z(top), mats), 0.4)


def sole(k, mat, minor=0.009, pad=0.004, h=0.012):
    """The welt of a boot sole round each foot just above the ground."""
    z = min(p.z for p in _pts(k)) + h
    out = []
    for s_ in (1, -1):
        ps = [p for p in _pts(k) if abs(p.z - z) < 0.01 and s_ * p.x > 0.01]
        cx, cy = (max(p.x for p in ps) + min(p.x for p in ps)) / 2, (max(p.y for p in ps) + min(p.y for p in ps)) / 2
        rx, ry = (max(p.x for p in ps) - min(p.x for p in ps)) / 2 + pad, (max(p.y for p in ps) - min(p.y for p in ps)) / 2 + pad
        m_ = (rx + ry) / 2
        out.append(prim(k, N, 'torus', (cx, cy, z), mat, 'foot_' + side(s_), scale=(rx, ry, m_), major_radius=1.0, minor_radius=minor / m_, major_segments=24, minor_segments=6))
    return out


def boot_toe(k, mat, pad=0.011):
    """A rounded boot toe over the toes of each foot, measured from the body."""
    out = []
    for s_ in (1, -1):
        bl = k.b['ball_' + side(s_)]
        ps = [p for p in _pts(k) if s_ * p.x > 0.01 and p.z < k.FO and p.y < bl.y]
        x0, x1 = min(p.x for p in ps), max(p.x for p in ps)
        y0 = min(p.y for p in ps)
        z0, z1 = min(p.z for p in ps), max(p.z for p in ps)
        c = Vector(((x0 + x1) / 2, (y0 + bl.y) / 2 - 0.004, (z0 + z1) / 2 + 0.004))
        out.append(ball(k, N, c, 1.0, mat, 'ball_' + side(s_), sc=((x1 - x0) / 2 + pad, (bl.y - y0) / 2 + pad, (z1 - z0) / 2 + pad * 0.8)))
    return out


# ================================================================== band 1: Rawhide
def protector1(k, A):
    """Rawhide: a caravan guard's kit. Cloth-wrapped cap with a neck cloth and a
    knot behind, a stitched rawhide jerkin under a cloth sash, a quiver slung
    across the back, four short flaps, round shoulder caps, felt boots."""
    # main: the rawhide; trim: the undyed felt and linen wraps; accent: a madder-dyed sash and cords
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.075
    # the jerkin: broad rawhide strips stitched one over the other
    S['chest'] = [prot_shell(k, A, lambda p, r: 0.016, [t, t], trim=1, smooth=14),
                  vest(k, [m, t], k.S3 + 0.07, k.Wst - 0.005, pad=0.03, row=0.095, depth=0.01, nu=40, strap_w=0.04),
                  gorget(k, t, 0.016, 0.022),
                  belt(k, a, zb, 0.03, 0.048), belt(k, a, zb + 0.036, 0.024, 0.046),
                  sash_ends(k, a, 0.1, zb + 0.01, (0.26, 0.2), w=0.06, out=0.06),
                  # the quiver, slung across the back
                  quiver_back(k, [m, a, t], 0.042, 0.048, k.P + 0.1, k.S3 + 0.13, 0.12, -0.11, 4),
                  coat_panels(k, [m, t], zb - 0.02, 0.25, flare=0.065, pad=0.048)]
    # the head: a cloth wound round a felt cap, a neck cloth behind, the knot and its two ends
    S['head'] = [helm(k, A, 0.05, 0.05, 0.02, smooth=10, mats=[t, t]),
                 head_band(k, N, k.EY + 0.05, 0.016, t, pad=0.03, rot=(0.12, 0, 0)),
                 head_band(k, N, k.EY + 0.072, 0.014, t, pad=0.028, rot=(-0.1, 0, 0)),
                 neck_guard(k, [t, t], drop=0.13, flare=0.03, start=-0.25, pad=0.01, z0=k.EY + 0.03),
                 ball(k, N, (0, hd.back + 0.012, k.EY + 0.06), 0.03, a, 'Head', sc=(1.2, 0.8, 0.9)),
                 [strip(k, (s * 0.015, hd.back + 0.04, k.EY + 0.055), (s * 0.05, hd.back + 0.07, k.EY - 0.07), 0.034 - 0.006 * (s < 0), 0.006, a, 'Head') for s in (1, -1)]]
    # the shoulders: a round rawhide cap on each, riveted
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, a], n=1, w=0.1, d=0.105, h=0.088, arm=0.45, nu=10, nv=4)
        c = shoulder(k, s, -0.03, 0.012)
        S['shoulders'].append(on_shoulder([ball(k, N, c + Vector((s * 0.05, e * 0.072, 0.05)), 0.012, t, 'upperarm_' + side(s)) for e in (1, -1)], s, 0.45))
    # the legs: loose linen trousers, rawhide patches on the knees
    S['legs'] = [prot_legs(k, A, lambda p, r: 0.015 + 0.016 * math.sin(math.pi * min(1.0, max(0.0, (k.Wst - p.z) / (k.Wst - k.CA)))), mats=[t, t], smooth=6)]
    for s in (1, -1):
        S['legs'].append(ball(k, N, knee(k, s, 0.016), 0.05, m, 'calf_' + side(s), sc=(1, 0.42, 1.2)))
    # the hands: rawhide bracers tied with red cord
    S['hands'] = [prot_gloves(k, A, lambda p, r: 0.005 if r == 'Hands' else 0.016, mats=[m, t]),
                  arm_ring(k, N, k.LA + 0.05, 0.008, a, pad=0.017, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.HA - 0.06, 0.008, a, pad=0.016, bones=('lowerarm_l', 'lowerarm_r'))]
    # the feet: rawhide boots to under the knee with a felt turn-down, a sole, a toe cap and a cord round the ankle
    S['feet'] = [prot_boots(k, A, [m, t], k.CA - 0.08, 0.013, 0.022),
                 [boot_cuff(k, s, [t, a], k.CA - 0.16, k.CA - 0.08, 0.012, 0.05) for s in (1, -1)],
                 leg_ring(k, N, k.FO + 0.1, 0.009, a, pad=0.024),
                 sole(k, t), boot_toe(k, m)]
    return S


# ================================================================== band 2: Oxblood Hide
def protector2(k, A):
    """Oxblood Hide: a mounted-archer officer. Lacquered lamellar vest over a
    riding coat split to the knee, a round collar, a belt of gilt plaques with
    hanging straps, a closed quiver at the right hip, a stiff cap with two
    hanging tails, lamellar shoulder guards, riding boots."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.075
    # the quiver at the right hip, hung behind it: closed, wider at the foot, with a lid
    rx, ry, cy = at(k, zb, 0.0)
    bq = -2.25
    qt = Vector((math.sin(bq) * (rx + 0.075), cy - math.cos(bq) * (ry + 0.075), zb - 0.02))
    qb = qt + Vector((-0.02, 0.06, -0.46))
    dq = (qb - qt).normalized()
    quiver = [seg(k, N, qt, qb, 0.04, 0.058, a, 'pelvis', 12),
              ball(k, N, qt, 0.045, a, 'pelvis', sc=(1, 1, 0.8)),
              [seg(k, N, qt + dq * f, qt + dq * (f + 0.022), 0.043 + 0.018 * f / 0.46 + 0.004, 0.043 + 0.018 * f / 0.46 + 0.005, t, 'pelvis', 12) for f in (0.05, 0.38)],
              disc(k, N, qb + dq * 0.004, 0.06, 0.01, t, 'pelvis', rot=tuple(dq.to_track_quat('Z', 'Y').to_euler()), verts=12),
              strip(k, ring_pt(k, zb, bq + 0.25, 0.05), qt + dq * 0.06, 0.02, 0.006, a, 'pelvis'),
              plaque(k, qt + dq * 0.22 + Vector((math.sin(bq), -math.cos(bq), 0)) * 0.05, 0.03, 0.06, 0.01, t, 'pelvis', rot=(0, 0, bq))]
    S['chest'] = [prot_shell(k, A, lambda p, r: 0.018, [a, t], trim=1, smooth=14),
                  vest(k, [m, t], k.S3 + 0.07, k.Wst - 0.005, pad=0.03, row=0.052, depth=0.013, cols=12, nu=48),
                  # the round collar of the riding coat
                  gorget(k, a, 0.022, 0.026),
                  belt(k, a, zb, 0.026, 0.052),
                  belt_plaques(k, zb, [i * 0.42 - 1.26 for i in range(7)], t, pad=0.048 + 0.02),
                  belt_hangers(k, zb - 0.02, (1.5, 1.85, 2.2, -1.5, -1.85), 0.1, [a, t], pad=0.07),
                  # the coat's skirts to the knee, a short lamellar skirt over them
                  coat_panels(k, [a, t], zb - 0.012, 0.42, flare=0.085, pad=0.05, point=0.02, nu=8),
                  [tasset(k, [m, t], s * 0.12, s * 1.35, zb - 0.015, 0.15, pad=0.066, flare=0.04, lame=2, bone='thigh_' + side(s)) for s in (1, -1)],
                  [tasset(k, [m, t], s * 1.85, s * 3.06, zb - 0.015, 0.15, pad=0.066, flare=0.04, lame=2, bone='thigh_' + side(s)) for s in (1, -1)],
                  quiver]
    # the head: a stiff dark cap with a raised crown behind and two tails hanging from its knot
    S['head'] = [helm(k, A, 0.05, -0.1, 0.022, smooth=10, mats=[a, a]),
                 ball(k, N, (0, hd.cy + 0.02, k.T - 0.0), 0.058, a, 'Head', sc=(0.85, 0.9, 0.85)),
                 head_band(k, N, k.EY + 0.05, 0.008, t, pad=0.026),
                 ball(k, N, ring_pt(k, k.EY + 0.05, 0.0, 0.03), 0.014, t, 'Head', sc=(1.2, 0.5, 1)),
                 ball(k, N, (0, hd.back + 0.01, k.EY + 0.075), 0.026, a, 'Head', sc=(1.4, 0.8, 0.9))]
    for s in (1, -1):
        r0 = Vector((s * 0.025, hd.back + 0.025, k.EY + 0.07))
        r1 = r0 + Vector((s * 0.08, 0.075, -0.2))
        S['head'].append(strip(k, r0, r1, 0.032, 0.006, a, 'Head'))
        S['head'].append(strip(k, r1, r1 + Vector((s * 0.025, 0.015, -0.08)), 0.044, 0.006, a, 'Head'))
    # the shoulders: two lacquered lames with a gilt rim and a rosette
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=2, w=0.112, d=0.112, h=0.098, step=0.05, drop=0.024, grow=0.05, sq=1.25, arm=0.42)
        c = shoulder(k, s, -0.03, 0.012)
        S['shoulders'].append(on_shoulder([disc(k, N, c + Vector((s * 0.02, 0, 0.098)), 0.024, 0.006, t, 'upperarm_' + side(s), verts=12),
                                           ball(k, N, c + Vector((s * 0.02, 0, 0.104)), 0.011, a, 'upperarm_' + side(s))], s, 0.42))
    # the legs: dark riding trousers, lacquered knee guards
    S['legs'] = [prot_legs(k, A, lambda p, r: 0.016 + 0.01 * math.sin(math.pi * min(1.0, max(0.0, (k.Wst - p.z) / (k.Wst - k.CA)))), mats=[a, a], smooth=6)]
    for s in (1, -1):
        kn = knee(k, s, 0.02)
        S['legs'] += [ball(k, N, kn, 0.052, m, 'calf_' + side(s), sc=(1, 0.45, 1.15)),
                      torus(k, N, kn + Vector((0, -0.004, 0)), 0.04, 0.006, t, 'calf_' + side(s), rot=(math.pi / 2, 0, 0))]
    # the hands: lacquered bracers in bands, a flared cuff at the wrist, gilt edges
    S['hands'] = [prot_gloves(k, A, lambda p, r: 0.005 if r == 'Hands' else 0.016 + lames(abs(p.x), 0.07, 0.008), mats=[m, t]),
                  arm_ring(k, N, k.LA + 0.03, 0.01, t, pad=0.02, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        S['hands'].append(cuff(k, s, [a, t], k.HA - 0.07, k.HA - 0.005, 0.05, 0.066, 'lowerarm_' + side(s)))
    # the feet: tall riding boots, their tops cut higher in front
    S['feet'] = [prot_boots(k, A, [a, t], k.CA - 0.05, 0.013, 0.022, 0.01),
                 sole(k, t, 0.009),
                 [boot_cuff(k, s, [a, t], k.CA - 0.1, k.CA - 0.04, 0.03, 0.045, peak=0.05) for s in (1, -1)],
                 leg_ring(k, N, k.FO + 0.085, 0.008, t, pad=0.028),
                 boot_toe(k, a)]
    return S


# ================================================================== band 3: Stormhide
def protector3(k, A):
    """Stormhide: an elite frontier ranger. Tall felt hat with a fur brim and ear
    flaps, a fur collar over a short cape, two silver mirrors on a lamellar
    cuirass, a long split coat to mid-calf under lamellar side panels, three-lame
    pauldrons with studs, long bracers, fur-topped boots."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.075
    zc = k.S3 + 0.01
    mirrors = []
    for s in (1, -1):
        c = chest_pt(k, zc, 0.052, s * 0.085)
        mirrors += [disc(k, N, c, 0.048, 0.008, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=20),
                    torus(k, N, c + Vector((0, -0.005, 0)), 0.046, 0.006, t, 'spine_03', rot=(math.pi / 2, 0, 0)),
                    ball(k, N, c + Vector((0, -0.006, 0)), 0.014, a, 'spine_03', sc=(1, 0.5, 1))]
    S['chest'] = [prot_shell(k, A, lambda p, r: 0.018, [m, t], trim=1, smooth=14),
                  vest(k, [m, t], k.S3 + 0.08, k.Wst - 0.005, pad=0.03, row=0.045, depth=0.012, cols=12, nu=48),
                  mirrors,
                  belt(k, t, zb, 0.022, 0.054),
                  belt(k, a, zb + 0.042, 0.026, 0.058),
                  belt_plaques(k, zb, [i * 0.36 - 1.26 for i in range(8)], t, pad=0.07),
                  belt_hangers(k, zb - 0.02, (1.45, 1.75, 2.05, 2.35, -1.45, -1.75, -2.05), 0.11, [m, t], pad=0.072),
                  sash_ends(k, a, -0.1, zb + 0.04, (0.4, 0.3), w=0.07, out=0.07),
                  # the coat: four long panels to mid-calf, lamellar plates over each hip
                  coat_panels(k, [a, t], zb - 0.012, 0.62, flare=0.11, pad=0.052, point=0.03, nv=6, nu=8),
                  [tasset(k, [m, t], s * 0.85, s * 2.05, zb - 0.01, 0.3, pad=0.07, flare=0.07, lame=3, point=0.02, bone='thigh_' + side(s)) for s in (1, -1)],
                  # a great quiver upright behind the right shoulder, fur round its mouth
                  quiver_back(k, [m, t, a], 0.05, 0.058, k.P + 0.12, k.S3 + 0.2, -0.05, -0.13, 7, gap=0.035)]
    # the head: a tall felt hat leaning back, a fur brim, fur flaps over the ears, a silver finial and a tassel
    zh0 = k.EY + 0.035
    tip = Vector((0, hd.cy + 0.05, k.T + 0.15))
    R0x, R0y = hd.rx + 0.022, hd.ry + 0.022

    def hat(u, v):
        b = u * 2 * math.pi
        sh = max(0.07, max(0.0, math.cos(v * math.pi / 2)) ** 0.7 * (1.0 + 0.06 * math.sin(v * math.pi)))
        return Vector((math.sin(b) * R0x * sh, hd.cy - math.cos(b) * R0y * sh + (tip.y - hd.cy) * v ** 1.6, zh0 + (tip.z - zh0) * v))
    S['head'] = [surf(k, hat, 20, 8, [m, m], 'Head', 0.01, rim=(0, 0, 0, 0), close_u=True),
                 helm(k, A, 0.04, -0.05, 0.008, smooth=8, mats=[m, m]),
                 head_band(k, N, zh0 + 0.008, 0.032, a, pad=0.036),
                 ball(k, N, hat(0.0, 0.22) + Vector((0, 0.002, 0)), 0.02, t, 'Head', sc=(1, 0.45, 1.15)),
                 ball(k, N, tip + Vector((0, 0, -0.005)), 0.02, t, 'Head'),
                 plume(k, tip + Vector((0, 0.005, -0.01)), (0, 0.6, -1), 0.24, 0.026, a, 'Head', flat=0.012),
                 [ball(k, N, (s * (hd.ear + 0.025), hd.cy + 0.005, k.EY - 0.04), 0.06, a, 'Head', sc=(0.36, 0.85, 1.25)) for s in (1, -1)]]
    # the shoulders: a fur collar and three studded lames on each shoulder
    S['shoulders'] = [fur_roll(k, a, 0.03, 0.05, -0.005), fur_roll(k, a, 0.024, 0.085, -0.04)]
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=3, w=0.118, d=0.114, h=0.1, step=0.05, drop=0.02, grow=0.06, sq=1.2, arm=0.42)
        c = shoulder(k, s, -0.03, 0.012)
        S['shoulders'].append(on_shoulder([ball(k, N, c + Vector((s * (0.075 + i * 0.05), e * 0.08, 0.08 - i * 0.022)), 0.011, t, 'upperarm_' + side(s), sc=(1, 1, 0.7)) for i in range(1, 2) for e in (1, -1)], s, 0.42))
    # the legs: trousers, silver-rimmed knee guards
    S['legs'] = [prot_legs(k, A, lambda p, r: 0.017, mats=[m, m], smooth=6)]
    for s in (1, -1):
        kn = knee(k, s, 0.02)
        S['legs'] += [disc(k, N, kn, 0.05, 0.012, m, 'calf_' + side(s), rot=(math.pi / 2, 0, 0), verts=16),
                      torus(k, N, kn + Vector((0, -0.008, 0)), 0.05, 0.007, t, 'calf_' + side(s), rot=(math.pi / 2, 0, 0)),
                      ball(k, N, kn + Vector((0, -0.012, 0)), 0.015, t, 'calf_' + side(s), sc=(1, 0.6, 1))]
    # the hands: long bracers of silver-edged lames, a fur trim at the wrist
    S['hands'] = [prot_gloves(k, A, lambda p, r: 0.005 if r == 'Hands' else 0.017 + lames(abs(p.x), 0.06, 0.01), mats=[m, t]),
                  arm_ring(k, N, k.LA + 0.03, 0.011, t, pad=0.022, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.HA - 0.025, 0.018, a, pad=0.024, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        S['hands'].append(strip(k, forearm(k, s, 0.15, up=0.038), forearm(k, s, 0.8, up=0.034), 0.02, 0.009, t, 'lowerarm_' + side(s), wd=(0, 1, 0)))
    # the feet: tall boots with fur tops and silver toe caps
    S['feet'] = [prot_boots(k, A, [m, t], k.CA - 0.05, 0.013, 0.022, 0.008),
                 sole(k, t, 0.009),
                 [boot_cuff(k, s, [a, a], k.CA - 0.12, k.CA - 0.03, 0.045, 0.065, thick=0.026) for s in (1, -1)],
                 leg_ring(k, N, k.FO + 0.085, 0.009, t, pad=0.028),
                 boot_toe(k, m)]
    return S
