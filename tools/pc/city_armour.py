"""Constantinople's armour: nine sets with meshes of their own (original art).

The armourer of the western city sells three bands above the first three
(Lv 32, 42 and 52) in each category. Where the first three bands share one
mesh per category and differ in colour only, every set here is modelled on
its own: the cut of the shell, the helmet, the pauldrons, the skirt and what
hangs on them are different from set to set.

    band 4 (Lv 32)  Tidewatch: sea steel, silver, teal
        armor      Sea-Wall         banded plate, fin helm, round pauldrons
        protector  Tidehunter       leather, baldric, one great shell pauldron
        garment    Seafoam          bell sleeves, pearl strings, wave curls
    band 5 (Lv 42)  Porphyry: purple and gold
        armor      Cataphract       scale coat to the knee, spired helm
        protector  Lionguard        brigandine, mane collar, lion pauldrons
        garment    Imperial Brocade stiff robe, jewelled collar, stole, diadem
    band 6 (Lv 52)  Sunfire: white gold and amber
        armor      Sunforged        fluted plate, ray crown, cape
        protector  Dawnfeather      feather collar, wings at the temples
        garment    Sunveil          standing collar, halo, flame crown

Every slot of a set is one mesh named A_<category><band>_<slot>, with the
materials AM_main / AM_trim / AM_accent the game recolours per set. A shell
covers the same body regions as the category's first mesh does (the game
hides the skin under a piece by category). Run through build_characters.py,
which passes its helpers in `h` and the Item Mall's helper module in `mm`.
"""
import math

from mathutils import Vector

BANDS = (4, 5, 6)
CATEGORIES = ('armor', 'protector', 'garment')
SLOTS = ('head', 'shoulders', 'chest', 'legs', 'hands', 'feet')


def build(k, A, h, mm):
    skip = ('build', 'THEMES', 'BANDS', 'CATEGORIES', 'SLOTS')
    vars(mm).update({n: v for n, v in h.items() if not n.startswith('__') and n not in skip})   # its helpers use them
    globals().update({n: v for n, v in vars(mm).items() if not n.startswith('__') and n not in skip})
    globals().update({n: v for n, v in h.items() if not n.startswith('__') and n not in skip})
    out = []
    for cat in CATEGORIES:
        for band in BANDS:
            slots = globals()['%s%d' % (cat, band)](k, A)
            assert sorted(slots) == sorted(SLOTS), (cat, band, sorted(slots))
            for slot in SLOTS:
                name = 'A_%s%d_%s' % (cat, band, slot)
                pieces = flat(slots[slot])
                o = join(pieces, name) if len(pieces) > 1 else pieces[0]
                o.name = name
                o.data.name = name
                out.append(o)
    return out


# ------------------------------------------------------------------ helpers
N = 'tmp'


def flat(x):
    if x is None:
        return []
    if isinstance(x, (list, tuple)):
        out = []
        for e in x:
            out += flat(e)
        return out
    return [x]


def soft(objs, weights):
    """Give rigid pieces several bones (a pauldron between collar bone and arm)."""
    for o in flat(objs):
        o.vertex_groups.clear()
        for b, w in weights.items():
            o.vertex_groups.new(name=b).add(list(range(len(o.data.vertices))), w, 'REPLACE')
    return objs


def side(s):
    return 'l' if s > 0 else 'r'


def ang(p):
    return math.atan2(p.x, -(p.y - 0.02))


def lames(v, period=0.07, depth=0.016):
    """Overlapping bands along the coordinate v: each one stands out at its lower edge."""
    return depth * (1.0 - (v / period) % 1.0)


def flutes(p, n=9, depth=0.013):
    return depth * abs(math.sin(ang(p) * n))


def scales(p, depth=0.015, row=0.055, n=9):
    r = math.floor(p.z / row)
    return depth * (1.0 - (p.z / row) % 1.0) * (0.45 + 0.55 * abs(math.sin(ang(p) * n + r * 1.5708)))


def arm_t(k, p):
    """0 at the shoulder, 1 at the wrist."""
    return min(1.0, max(0.0, (abs(p.x) - k.Sx) / (k.Wx - k.Sx)))


def shell(k, A, sel, off, trim=1, smooth=6, cuts=(), mats=None, subdiv=0):
    return garment(k, N, sel, off, mats or [A['main'], A['trim']], trim=trim, smooth=smooth, cuts=cuts, subdiv=subdiv)


def chest_shell(k, A, cat, off, trim=2, smooth=8, mats=None, subdiv=0):
    if cat == 'armor':
        return shell(k, A, lambda c, r: r == 'Torso' or (r == 'Hips' and c.z > k.P - 0.03), off, trim, smooth, Z(k.P - 0.03), mats, subdiv)
    if cat == 'protector':
        return shell(k, A, lambda c, r: r in ('Torso', 'UpperArms') or (r == 'Hips' and c.z > k.P - 0.03), off, trim, smooth, Z(k.P - 0.03), mats)
    return shell(k, A, lambda c, r: r in ('Torso', 'UpperArms', 'LowerArms', 'Hips'), off, trim, smooth, (), mats)


def legs_shell(k, A, cat, off, trim=1, smooth=6, mats=None):
    if cat == 'armor':
        return shell(k, A, lambda c, r: r in ('Hips', 'Thighs') or (r == 'Calves' and c.z > k.FO + 0.1), off, trim, smooth, Z(k.FO + 0.1), mats)
    if cat == 'protector':
        return shell(k, A, lambda c, r: r in ('Hips', 'Thighs', 'Calves'), off, trim, smooth, (), mats)
    return shell(k, A, lambda c, r: r in ('Hips', 'Thighs') or (r == 'Calves' and c.z > k.FO + 0.06), off, trim, smooth, Z(k.FO + 0.06), mats)


def feet_shell(k, A, cat, off, top=None, trim=1, mats=None):
    """Shoes; with `top` (a height under the knee) boots up to there."""
    if top is None:
        return shell(k, A, lambda c, r: r == 'Feet', lambda p, r: off(p, r), trim, 4, (), mats)
    return shell(k, A, lambda c, r: r == 'Feet' or (r == 'Calves' and c.z < top), off, trim, 4, Z(top), mats)


def hands_shell(k, A, cat, off, trim=1, smooth=3, mats=None):
    if cat == 'garment':
        return shell(k, A, lambda c, r: r == 'Hands' or (r == 'LowerArms' and abs(c.x) > k.LA + 0.07), off, trim, 2, X(k.LA + 0.07), mats)
    return shell(k, A, lambda c, r: r in ('Hands', 'LowerArms'), off, trim, smooth, (), mats)


def helm(k, A, fz, bz, off, smooth=10, trim=1, mats=None):
    """A cap over the skull above a tilted plane: fz above the eyes at the
    front, bz head heights above the head bone at the back (below 0: a hood)."""
    pl = PL((0, k.Hy - 0.12, k.EY + fz), (0, k.Hy + 0.12, k.Hd + bz * k.H))
    return shell(k, A, lambda c, r: r == 'Head' and above(c, pl), lambda p, r: off, trim, smooth, pl, mats)


def gorget(k, mat, minor=0.02, pad=0.03, dz=0.0, bone='neck_01'):
    z = k.Nc + 0.022 + dz
    rx, ry, cy = slice_r(k, z, 0.012, 0.11)
    return torus(k, N, (0, cy, z), 1.0, minor, mat, bone, sx=rx + pad, sy=ry + pad)


def recalc(o):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(o.data)
    bm.free()
    return o


def fin(k, pts, mat, bone, thick=0.008):
    """A flat plate with the outline `pts` (a fan from the first point), `thick` deep, closed on all sides."""
    import bmesh
    pts = [Vector(p) for p in pts]
    n = Vector((0, 0, 0))
    for i in range(1, len(pts) - 1):
        n += (pts[i] - pts[0]).cross(pts[i + 1] - pts[0])
    n = n.normalized() * (thick / 2)
    bm = bmesh.new()
    top = [bm.verts.new(p + n) for p in pts]
    bot = [bm.verts.new(p - n) for p in pts]
    for i in range(1, len(pts) - 1):
        bm.faces.new([top[0], top[i], top[i + 1]])
        bm.faces.new([bot[0], bot[i + 1], bot[i]])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new([top[i], bot[i], bot[j], top[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(N)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(N, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    rigid(o, k.arm, bone)
    return o


def limb_ring(k, z, minor, mat, pad=0.014, bones=('calf_l', 'calf_r')):
    """A ring round each leg at height z (the Item Mall's leg_ring measures too thin a slice above the knee)."""
    out = []
    for s, bone in zip((1, -1), bones):
        ps = [p for p in _pts(k) if abs(p.z - z) < 0.02 and s * p.x > 0.012]
        cx = (max(p.x for p in ps) + min(p.x for p in ps)) / 2
        cy = (max(p.y for p in ps) + min(p.y for p in ps)) / 2
        rx = (max(p.x for p in ps) - min(p.x for p in ps)) / 2 + pad
        ry = (max(p.y for p in ps) - min(p.y for p in ps)) / 2 + pad
        out.append(torus(k, N, (cx, cy, z), 1.0, minor, mat, bone, sx=rx, sy=ry))
    return out


def _body_bvh(k):
    if getattr(k, '_bvh', None) is None:
        import bmesh
        from mathutils.bvhtree import BVHTree
        bm = bmesh.new()
        bm.from_mesh(k.body.data)
        bm.transform(k.mw)
        k._bvh = BVHTree.FromBMesh(bm)
        bm.free()
    return k._bvh


def capelet(k, mats, r_out, drop, n_scallop=0, scallop=0.0, bone='spine_03', lift=0.0, point=0.0, y_scale=0.66, rows=6, clear=0.045):
    """A short cape lying on the shoulders, from the neck out to r_out (half
    width) and `drop` below the neck line; its edge can be scalloped (waves)
    or drawn out into points over the shoulders (`point`)."""
    import bmesh
    z0 = k.Nc + 0.012
    rx, ry, cy = slice_r(k, z0 + 0.012, 0.012, 0.11)
    rx, ry = rx + 0.022, ry + 0.022
    bm = bmesh.new()
    bvh = _body_bvh(k)
    cols = 48
    pos, up = [], []
    for j in range(rows + 1):
        v = j / rows
        prow, urow = [], []
        for i in range(cols):
            b = i / cols * 2 * math.pi
            sx, sy = math.sin(b), -math.cos(b)
            wave = (0.5 + 0.5 * math.cos(b * n_scallop)) if n_scallop else 0.0
            ex = r_out * (1.0 + point * abs(sx) ** 6 * v) + scallop * wave * v
            ey = r_out * y_scale + scallop * wave * v
            x = sx * (rx + (ex - rx) * v ** 0.9)
            y = cy + sy * (ry + (ey - ry) * v ** 0.9) + 0.012 * v
            z = z0 - drop * v ** 1.5 + lift * abs(sx) ** 6 * v - 0.02 * wave * v * (1 if scallop else 0)
            u = 0.0
            if j:
                # lie on the shoulders: never under the body (and the garment on it)
                hit = bvh.ray_cast(Vector((x, y, z0 + 0.03)), Vector((0, 0, -1)), 0.6)
                if hit[0] is not None:
                    u = max(0.0, hit[0].z + clear * min(1.0, 0.35 + v) - z)
            prow.append((x, y, z))
            urow.append(u)
        pos.append(prow)
        up.append(urow)
    # the lift spreads to the neighbours (no saw teeth where the edge leaves the chest), then evens out
    for j in range(1, rows + 1):
        wide = [max(up[j][(i + d) % cols] for d in (-2, -1, 0, 1, 2)) for i in range(cols)]
        up[j] = [max(wide[i], (wide[i - 1] + wide[i] + wide[(i + 1) % cols]) / 3) for i in range(cols)]
    grid = [[bm.verts.new((x, y, z + up[j][i])) for i, (x, y, z) in enumerate(pos[j])] for j in range(rows + 1)]
    for j in range(rows):
        for i in range(cols):
            f = bm.faces.new([grid[j][i], grid[j][(i + 1) % cols], grid[j + 1][(i + 1) % cols], grid[j + 1][i]])
            f.material_index = 1 if len(mats) > 1 and j == rows - 1 else 0
    me = bpy.data.meshes.new(N)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(N, me)
    bpy.context.scene.collection.objects.link(o)
    for m_ in mats:
        me.materials.append(m_)
    for pg in me.polygons:
        pg.use_smooth = True
    so = o.modifiers.new('s', 'SOLIDIFY')
    so.thickness = 0.01
    so.offset = 1
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='s')
    rigid(o, k.arm, bone)
    return recalc(o)


def belt(k, mat, z=None, minor=0.018, pad=0.04, bone='spine_01'):
    return body_ring(k, N, k.P + 0.075 if z is None else z, minor, mat, bone, pad=pad)


def chest_pt(k, z, out=0.04, x=0.0):
    return Vector((x, front_y(k, z, x) - out, z))


def back_pt(k, z, out=0.04):
    return Vector((0, back_y(k, z) + out, z))


def shoulder(k, s, dx=0.02, dz=0.05, dy=0.0):
    sh = k.b['upperarm_l']
    return Vector((s * (sh.x + dx), sh.y + dy, sh.z + dz))


def on_shoulder(objs, s, arm=0.5):
    return soft(objs, {'clavicle_' + side(s): 1.0 - arm, 'upperarm_' + side(s): arm})


def knee(k, s, out=0.03):
    x = s * k.b['calf_l'].x
    return Vector((x, front_y(k, k.CA, x, 0.04) - out, k.CA))


def forearm(k, s, t, up=0.0, front=0.0):
    """A point on the forearm: t = 0 at the elbow, 1 at the wrist; `up` above it, `front` before it."""
    b = k.b['lowerarm_l']
    return Vector((s * (k.LA + (k.HA - k.LA) * t), b.y - front, b.z + up))


def ankle(k, s, out=0.05, dz=0.02):
    b = k.b['foot_l']
    return Vector((s * (b.x + out), b.y + 0.01, b.z + dz))


def spike(k, a, d, L, r, mat, bone, verts=8):
    a = Vector(a)
    return seg(k, N, a, a + Vector(d).normalized() * L, r, r * 0.08, mat, bone, verts)


def plume(k, base, d, L, w, mat, bone, flat=0.008, twist=0.0):
    return feather(k, N, base, d, L, w, mat, bone, flat=flat, twist=twist)


def strip(k, a, b, w, t, mat, bone, wd=(1, 0, 0)):
    """A flat band from a to b (a strap, a stole, a lame), `w` wide along `wd`."""
    import bmesh
    a, b = Vector(a), Vector(b)
    ax_ = (b - a).normalized()
    wv = Vector(wd)
    wv = (wv - ax_ * wv.dot(ax_)).normalized() * (w / 2)
    tv = ax_.cross(wv).normalized() * (t / 2)
    bm = bmesh.new()
    vs = [bm.verts.new(p + sw * wv + st * tv) for p in (a, b) for sw, st in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(N)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(N, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    rigid(o, k.arm, bone)
    return o


def plaque(k, c, w, hgt, t, mat, bone, rot=(0, 0, 0)):
    return prim(k, N, 'cube', c, mat, bone, rot=rot, scale=(w / 2, t / 2, hgt / 2))


def hang(k, mats, z_top, z_bot, r_top, r_bot, split=True, band=0.035, stiff=0.85):
    return skirt3(k, N, z_top, z_bot, r_top, r_bot, mats, split=split, band=band, stiff=stiff)


def cape(k, mat, z_top, z_bot, half_w, out=0.06, trail=0.03, flare=0.45):
    return cloak(k.arm, k.body, N, mat, z_top, z_bot, half_w, y0=back_y(k, z_top - 0.1) + out - 0.03, trail=trail, flare=flare)


def round_fan(k, c, n, r0, L, w, mats, bone, axis='y', start=0.0, sweep=2 * math.pi, flat=0.006, kind='plume', tilt=0.0):
    """Rays or feathers round the centre c, in the plane across `axis`."""
    out = []
    c = Vector(c)
    for i in range(n):
        a = start + sweep * (i / n if abs(sweep - 2 * math.pi) < 1e-6 else i / max(1, n - 1))
        if axis == 'y':
            d = Vector((math.sin(a), tilt, math.cos(a)))
        elif axis == 'x':
            d = Vector((tilt, math.sin(a), math.cos(a)))
        else:
            d = Vector((math.sin(a), -math.cos(a), tilt))
        d.normalize()
        m = mats[i % len(mats)]
        if kind == 'spike':
            out.append(spike(k, c + d * r0, d, L, w, m, bone))
        else:
            out.append(plume(k, c + d * r0, d, L, w, m, bone, flat=flat))
    return out


# ================================================================== band 4: Tidewatch
def armor4(k, A):
    """Sea-Wall: plate in broad bands, a fin over the helm, round pauldrons with a rim."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.075
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.028 + lames(p.z, 0.085), trim=0, smooth=14),
                  gorget(k, t, 0.022, 0.035),
                  belt(k, t, zb, 0.02, 0.05),
                  ball(k, N, chest_pt(k, zb, 0.055), 0.032, a, 'spine_01', sc=(1, 0.45, 1)),
                  torus(k, N, chest_pt(k, zb, 0.06), 0.034, 0.007, t, 'spine_01', rot=(math.pi / 2, 0, 0)),
                  hang(k, [a, t], k.P + 0.03, k.TH - 0.16, 0.2, 0.25, split=True, band=0.03)]
    # the tassets: three broad lames over each hip
    for s in (1, -1):
        for i in range(3):
            z = k.P - 0.02 - i * 0.055
            S['chest'].append(ball(k, N, (s * (0.17 + i * 0.012), 0.03, z), 0.075, m, 'thigh_' + side(s), sc=(0.55, 1.0, 0.5)))
    fin_pts = [(0, hd.cy - hd.ry * 0.95, k.EY + 0.06)]
    for i in range(9):
        u = i / 8
        yy = hd.cy - hd.ry * 0.9 + u * hd.ry * 2.0
        fin_pts.append((0, yy, k.T + 0.03 + 0.085 * math.sin(math.pi * (0.12 + 0.8 * u))))
    fin_pts.append((0, hd.cy + hd.ry * 1.05, k.EY - 0.02))
    S['head'] = [helm(k, A, 0.03, -0.22, 0.034, smooth=10),
                 fin(k, fin_pts, t, 'Head', thick=0.012),
                 head_band(k, N, k.EY + 0.045, 0.013, t, pad=0.04),
                 ball(k, N, (0, hd.front - 0.04, k.EY + 0.05), 0.02, a, 'Head', sc=(1, 0.5, 1.2))]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.03, 0.045)
        S['shoulders'] += on_shoulder([ball(k, N, c, 0.1, m, 'upperarm_' + side(s), sc=(1.05, 0.95, 0.72)),
                                       torus(k, N, c + Vector((s * 0.01, 0, -0.035)), 1.0, 0.011, t, 'upperarm_' + side(s), sx=0.103, sy=0.094),
                                       ball(k, N, c + Vector((0, 0, 0.066)), 0.02, a, 'upperarm_' + side(s))], s, 0.5)
        S['shoulders'].append(ball(k, N, c + Vector((s * 0.085, 0, -0.03)), 0.075, m, 'upperarm_' + side(s), sc=(0.9, 0.95, 0.6)))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.024 + (lames(p.z, 0.1, 0.014) if r == 'Thighs' else 0.012 * smoothstep(0.1, 0.0, abs(p.z - k.CA))), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.035)
        S['legs'] += [ball(k, N, kn, 0.062, m, 'calf_' + side(s), sc=(1, 0.6, 1.1)),
                      fin(k, [kn + Vector((s * 0.045, 0.02, -0.05)), kn + Vector((s * 0.15, 0.07, 0.01)), kn + Vector((s * 0.045, 0.02, 0.07))], t, 'calf_' + side(s), thick=0.01)]
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.02 + lames(abs(p.x), 0.075, 0.014)),
                  arm_ring(k, N, k.LA + 0.03, 0.014, t, pad=0.03, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.HA - 0.035, 0.01, t, pad=0.022, bones=('lowerarm_l', 'lowerarm_r'))]
    S['feet'] = [feet_shell(k, A, 'armor', lambda p, r: 0.016 if r == 'Feet' else 0.028 + lames(p.z, 0.085, 0.014), top=k.CA - 0.04),
                 leg_ring(k, N, k.CA - 0.06, 0.013, t, pad=0.035)]
    return S


def protector4(k, A):
    """Tidehunter: a leather coat under a baldric, one great shell of a pauldron, finned bracers."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.07
    rx, ry, cy = at(k, k.S3 - 0.06, 0.045)
    S['chest'] = [chest_shell(k, A, 'protector', lambda p, r: 0.022 + (0.006 if r == 'UpperArms' else 0.0), trim=0, smooth=6), gorget(k, a, 0.012, 0.024),
                  # the baldric from the left shoulder to the right hip, with its buckle
                  prim(k, N, 'torus', (0, cy, k.S3 - 0.05), a, 'spine_02', rot=(0, math.radians(-38), 0), scale=(rx * 1.24, ry * 1.04, rx),
                       major_radius=1.0, minor_radius=0.03 / rx, major_segments=40, minor_segments=6),
                  disc(k, N, chest_pt(k, k.S3 - 0.04, 0.062, 0.02), 0.036, 0.008, t, 'spine_02', rot=(math.pi / 2, 0, 0), verts=8),
                  belt(k, a, zb, 0.022, 0.04),
                  plaque(k, chest_pt(k, zb, 0.06), 0.06, 0.05, 0.014, t, 'spine_01'),
                  box(k, N, (-(at(k, zb)[0] + 0.045), 0.02, zb - 0.07), (0.035, 0.05, 0.055), a, 'pelvis'),
                  hang(k, [m, t], k.P + 0.03, k.TH - 0.13, 0.19, 0.25, split=True, band=0.022)]
    tails = [plume(k, (s * 0.03, hd.back + 0.01, k.EY + 0.0), (s * 0.25, 0.35, -1), 0.2, 0.022, a, 'Head') for s in (1, -1)]
    S['head'] = [helm(k, A, 0.05, -0.3, 0.02, smooth=8),
                 head_band(k, N, k.EY + 0.06, 0.016, a, pad=0.027),
                 ball(k, N, (0, hd.back + 0.03, k.EY + 0.045), 0.028, a, 'Head'),
                 tails,
                 disc(k, N, (0, hd.front - 0.03, k.EY + 0.065), 0.022, 0.006, t, 'Head', rot=(math.pi / 2, 0, 0), verts=8)]
    # one great pauldron on the left: three shells one over the other; a small guard on the right
    L = shoulder(k, 1, 0.02, 0.05)
    big = [ball(k, N, L + Vector((i * 0.055, 0, -i * 0.022)), 0.105 - i * 0.012, m if i != 1 else t, 'upperarm_l', sc=(0.85, 1.0, 0.62)) for i in range(3)]
    big.append(torus(k, N, L + Vector((0.12, 0, -0.07)), 1.0, 0.009, t, 'upperarm_l', rot=(0, math.pi / 2, 0), sx=0.07, sy=0.075))
    R = shoulder(k, -1, 0.03, 0.04)
    S['shoulders'] = [on_shoulder(big[:1], 1, 0.5), big[1:],
                      on_shoulder([ball(k, N, R, 0.078, m, 'upperarm_r', sc=(0.9, 0.95, 0.55))], -1, 0.5),
                      torus(k, N, R + Vector((-0.07, 0, -0.045)), 1.0, 0.009, t, 'upperarm_r', rot=(0, math.pi / 2, 0), sx=0.062, sy=0.066)]
    S['legs'] = [legs_shell(k, A, 'protector', lambda p, r: 0.018, smooth=6),
                 limb_ring(k, k.CA + 0.16, 0.012, a, pad=0.024, bones=('thigh_l', 'thigh_r')),
                 limb_ring(k, k.CA + 0.125, 0.012, a, pad=0.024, bones=('thigh_l', 'thigh_r'))]
    for s in (1, -1):
        S['legs'].append(ball(k, N, knee(k, s, 0.022), 0.058, a, 'calf_' + side(s), sc=(1, 0.5, 1.25)))
    S['hands'] = [hands_shell(k, A, 'protector', lambda p, r: 0.005 if r == 'Hands' else 0.017)]
    for s in (1, -1):
        for i in range(3):
            b = forearm(k, s, 0.2 + i * 0.22, up=0.03)
            S['hands'].append(fin(k, [b + Vector((-s * 0.035, 0, 0)), b + Vector((s * 0.035, 0, 0)), b + Vector((-s * 0.045, 0, 0.075 - i * 0.012))], t, 'lowerarm_' + side(s), thick=0.007))
    S['feet'] = [feet_shell(k, A, 'protector', lambda p, r: 0.012 if r == 'Feet' else 0.022 + 0.022 * smoothstep(k.CA - 0.2, k.CA - 0.1, p.z), top=k.CA - 0.08),
                 leg_ring(k, N, k.FO + 0.1, 0.011, a, pad=0.03),
                 leg_ring(k, N, k.CA - 0.2, 0.014, t, pad=0.04)]
    return S


def garment4(k, A):
    """Seafoam: bell sleeves, a capelet, strings of pearls, wave curls on the shoulders."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.085
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + 0.075 * smoothstep(k.LA - 0.05, k.HA - 0.02, abs(p.x)) * (1.0 if p.z > k.Wst else 0.0), trim=2, smooth=6),
                  hang(k, [m, t], k.P + 0.05, k.FO + 0.04, 0.21, 0.36, split=False, band=0.05),
                  belt(k, a, zb, 0.026, 0.04),
                  strip(k, chest_pt(k, zb, 0.06, 0.07), Vector((0.085, front_y(k, k.TH - 0.2, 0.085) - 0.09, k.TH - 0.32)), 0.075, 0.012, a, 'pelvis'),
                  strip(k, chest_pt(k, zb, 0.065, 0.07), Vector((0.14, front_y(k, k.TH - 0.2, 0.1) - 0.085, k.TH - 0.2)), 0.06, 0.012, a, 'pelvis'),
                  ball(k, N, chest_pt(k, zb, 0.065, 0.07), 0.034, t, 'spine_01', sc=(1, 0.55, 1))]
    S['head'] = [helm(k, A, 0.04, -0.35, 0.036, smooth=10),
                 head_band(k, N, k.EY + 0.055, 0.012, t, pad=0.045),
                 [ball(k, N, (math.sin(i * 0.35 - 0.7) * (hd.rx + 0.04), hd.cy - math.cos(i * 0.35 - 0.7) * (hd.ry + 0.045), k.EY + 0.05 - 0.004 * (2 - abs(i - 2))), 0.011, t, 'Head') for i in range(5)],
                 ball(k, N, (0, hd.front - 0.045, k.EY + 0.025), 0.016, a, 'Head', sc=(0.8, 0.6, 1.4))]
    S['shoulders'] = [capelet(k, [m, t], 0.285, 0.15, n_scallop=10, scallop=0.03),
                      pearls(k, N, t, k.Nc + 0.0, n=20, r=0.014, pad=0.05, drop=0.0)]
    for s in (1, -1):
        c = shoulder(k, s, 0.045, 0.06)
        curl, _ = bent(k, N, c, (s * 0.85, 0, 0.5), [(0.055, 0.03, 0.026, 0, -s * 0.8), (0.05, 0.026, 0.019, 0, -s * 1.0), (0.042, 0.019, 0.011, 0, -s * 1.15), (0.032, 0.011, 0.003, 0, 0)], a, 'spine_03', 10)
        S['shoulders'] += curl
    S['legs'] = [legs_shell(k, A, 'garment', lambda p, r: 0.02 + 0.03 * math.sin(math.pi * min(1, max(0, (k.Wst - p.z) / (k.Wst - k.FO - 0.06)))), smooth=6)]
    S['hands'] = [hands_shell(k, A, 'garment', lambda p, r: 0.005 if r == 'Hands' else 0.012),
                  arm_ring(k, N, k.HA - 0.02, 0.012, t, pad=0.016, bones=('lowerarm_l', 'lowerarm_r'))]
    S['feet'] = [feet_shell(k, A, 'garment', lambda p, r: 0.011)]
    for s in (1, -1):
        b = k.b['ball_l']
        S['feet'].append(ball(k, N, (s * b.x, b.y - 0.02, b.z + 0.055), 0.016, t, 'foot_' + side(s)))
    return S


# ================================================================== band 5: Porphyry
def armor5(k, A):
    """Cataphract: a coat of scales to the knee, a spired helm with a neck curtain and a plume."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zc = k.S3 + 0.0
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.024 + scales(p, 0.02, 0.06, 8), trim=0, smooth=7, subdiv=1),
                  hang(k, [m, t], k.P + 0.03, k.CA + 0.05, 0.2, 0.3, split=True, band=0.045, stiff=0.6),
                  disc(k, N, chest_pt(k, zc, 0.05), 0.07, 0.008, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=24),
                  ball(k, N, chest_pt(k, zc, 0.058), 0.038, a, 'spine_03', sc=(1, 0.5, 1)),
                  round_fan(k, chest_pt(k, zc, 0.056), 8, 0.045, 0.03, 0.012, [t], 'spine_03', kind='plume', flat=0.005),
                  belt(k, a, k.P + 0.075, 0.026, 0.045),
                  # two straps over the shoulders
                  [strip(k, chest_pt(k, k.S3 + 0.05, 0.045, s * 0.105), Vector((s * 0.105, k.b['spine_03'].y, k.Nc + 0.03)), 0.05, 0.012, t, 'spine_03') for s in (1, -1)],
                  gorget(k, t, 0.02, 0.03)]
    rx, ry, cy = hd.rx, hd.ry, hd.cy
    curtain = tube(k, N, k.Nc - 0.02, k.EY - 0.03, cy, rx + 0.07, ry + 0.06, a, bone='Head', flare=0.62)
    keep(curtain, lambda p: p.y > cy - ry * 0.05)
    top = Vector((0, cy + 0.005, k.T + 0.02))
    S['head'] = [helm(k, A, 0.03, -0.1, 0.032, smooth=10),
                 curtain,
                 seg(k, N, top + Vector((0, 0, -0.02)), top + Vector((0, 0, 0.075)), 0.06, 0.016, m, 'Head', 16),
                 seg(k, N, top + Vector((0, 0, 0.07)), top + Vector((0, 0, 0.14)), 0.014, 0.006, t, 'Head', 10),
                 ball(k, N, top + Vector((0, 0, 0.145)), 0.018, t, 'Head'),
                 [plume(k, top + Vector((0, 0.005, 0.14)), (sx, 0.75, -0.55), 0.26, 0.03, a, 'Head', flat=0.012) for sx in (-0.22, 0.0, 0.22)],
                 head_band(k, N, k.EY + 0.045, 0.014, t, pad=0.04),
                 # the nasal bar
                 strip(k, (0, hd.front - 0.044, k.EY + 0.05), (0, hd.front - 0.052, k.EY - 0.055), 0.024, 0.01, t, 'Head')]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.03, 0.045)
        cap = [ball(k, N, c, 0.09, m, 'upperarm_' + side(s), sc=(1.0, 0.95, 0.6)),
               torus(k, N, c + Vector((0, 0, -0.012)), 1.0, 0.01, t, 'upperarm_' + side(s), sx=0.092, sy=0.088)]
        S['shoulders'] += on_shoulder(cap, s, 0.5)
        # hanging strips round the upper arm
        for i in range(7):
            b = -1.25 + i * 2.5 / 6
            top_p = c + Vector((s * 0.05, math.sin(b) * 0.085, math.cos(b) * 0.06 - 0.02))
            S['shoulders'].append(strip(k, top_p, top_p + Vector((s * 0.13, math.sin(b) * 0.014, -0.012)), 0.042, 0.01, t if i % 2 else a, 'upperarm_' + side(s), wd=(0, math.cos(b), -math.sin(b))))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.024 + (0.012 * (1.0 - (p.z / 0.055) % 1.0) if r != 'Calves' else 0.01), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.034)
        S['legs'] += [disc(k, N, kn, 0.058, 0.014, t, 'calf_' + side(s), rot=(math.pi / 2, 0, 0), verts=20),
                      ball(k, N, kn + Vector((0, -0.012, 0)), 0.03, a, 'calf_' + side(s), sc=(1, 0.5, 1))]
    S['legs'].append(leg_ring(k, N, k.CA - 0.075, 0.012, t, pad=0.03))
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.022),
                  [arm_ring(k, N, k.LA + 0.04 + i * 0.065, 0.011, t, pad=0.026, bones=('lowerarm_l', 'lowerarm_r')) for i in range(3)]]
    for s in (1, -1):
        # splints along the forearm
        for d in (-0.03, 0.03):
            S['hands'].append(strip(k, forearm(k, s, 0.12, up=0.042, front=d), forearm(k, s, 0.82, up=0.034, front=d), 0.022, 0.01, t, 'lowerarm_' + side(s), wd=(0, 1, 0)))
    S['feet'] = [feet_shell(k, A, 'armor', lambda p, r: 0.016 if r == 'Feet' else 0.03, top=k.CA - 0.04),
                 leg_ring(k, N, k.FO + 0.09, 0.012, t, pad=0.034),
                 leg_ring(k, N, k.CA - 0.1, 0.014, t, pad=0.036)]
    for s in (1, -1):
        S['feet'].append(strip(k, Vector((s * k.b['calf_l'].x, front_y(k, k.CA - 0.12, s * k.b['calf_l'].x, 0.04) - 0.034, k.CA - 0.1)),
                               Vector((s * k.b['calf_l'].x, front_y(k, k.FO + 0.1, s * k.b['calf_l'].x, 0.04) - 0.036, k.FO + 0.09)), 0.034, 0.01, t, 'calf_' + side(s)))
    return S


def protector5(k, A):
    """Lionguard: a studded brigandine under a mane, lion faces on the shoulders, a crest of mane on the helm."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    mane = []
    for row, (n_, L_, dz, pad_, down) in enumerate(((16, 0.12, 0.03, 0.02, 0.35), (18, 0.14, 0.0, 0.03, 0.75), (20, 0.15, -0.025, 0.045, 1.2))):
        rx, ry, cy = slice_r(k, k.Nc + 0.03, 0.012, 0.11)
        for i in range(n_):
            b = (i + 0.5 * (row % 2)) / n_ * 2 * math.pi
            base = Vector((math.sin(b) * (rx + pad_), cy - math.cos(b) * (ry + pad_), k.Nc + dz))
            mane.append(plume(k, base, (math.sin(b), -math.cos(b), -down), L_, 0.03, a, 'spine_03', flat=0.02, twist=-b))
    studs = []
    for x in (-0.09, 0.09):
        studs += buttons(k, N, t, k.S3 + 0.07, k.Wst + 0.03, 5, x=x, off=0.034, bone='spine_02')
    S['chest'] = [chest_shell(k, A, 'protector', lambda p, r: 0.025 + (0.004 * abs(math.sin(p.z * 60)) if r == 'Torso' else 0.004), trim=0, smooth=5),
                  mane,
                  studs,
                  belt(k, t, k.P + 0.075, 0.022, 0.04),
                  disc(k, N, chest_pt(k, k.P + 0.075, 0.06), 0.045, 0.01, t, 'spine_01', rot=(math.pi / 2, 0, 0), verts=16),
                  ball(k, N, chest_pt(k, k.P + 0.075, 0.068), 0.022, a, 'spine_01', sc=(1, 0.6, 1)),
                  hang(k, [m, t], k.P + 0.03, k.TH - 0.24, 0.195, 0.27, split=True, band=0.04)]
    crest = []
    for i in range(8):
        u = i / 7
        a0 = math.pi * (0.1 + 0.85 * u)
        base = Vector((0, hd.cy - math.cos(a0) * hd.ry * 0.95, k.EY + 0.03 + math.sin(a0) * (k.T - k.EY + 0.0)))
        crest.append(plume(k, base, (0, -math.cos(a0) * 0.6 + 0.35, 0.5 + math.sin(a0)), 0.1 + 0.05 * math.sin(a0), 0.024, a, 'Head', flat=0.014, twist=math.pi / 2))
    S['head'] = [helm(k, A, 0.04, -0.28, 0.026, smooth=8), crest,
                 head_band(k, N, k.EY + 0.05, 0.013, t, pad=0.032),
                 disc(k, N, (0, hd.front - 0.034, k.EY + 0.055), 0.026, 0.007, t, 'Head', rot=(math.pi / 2, 0, 0), verts=6)]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.045, 0.035)
        bone = 'upperarm_' + side(s)
        face = [ball(k, N, c, 0.085, t, bone, sc=(0.95, 0.95, 0.75)),
                ball(k, N, c + Vector((s * 0.062, 0, -0.012)), 0.045, t, bone, sc=(1.0, 0.8, 0.7)),       # the muzzle
                ball(k, N, c + Vector((s * 0.1, 0, -0.005)), 0.016, a, bone),                              # the nose
                [ball(k, N, c + Vector((s * 0.01, e * 0.06, 0.055)), 0.026, t, bone, sc=(0.7, 1, 1)) for e in (1, -1)],   # the ears
                [ball(k, N, c + Vector((s * 0.058, e * 0.036, 0.03)), 0.012, a, bone) for e in (1, -1)],                  # the eyes
                [plume(k, c + Vector((-s * 0.01, math.sin(i * 0.7 - 2.1) * 0.07, math.cos(i * 0.7 - 2.1) * 0.055)), (-s * 0.55, math.sin(i * 0.7 - 2.1), math.cos(i * 0.7 - 2.1)), 0.11, 0.03, a, bone, flat=0.018) for i in range(7)]]
        S['shoulders'] += on_shoulder(face, s, 0.5)
    S['legs'] = [legs_shell(k, A, 'protector', lambda p, r: 0.019 + (0.003 * abs(math.sin(p.z * 60)) if r == 'Thighs' else 0.0), smooth=5),
                 limb_ring(k, k.CA + 0.085, 0.011, t, pad=0.028, bones=('thigh_l', 'thigh_r')),
                 leg_ring(k, N, k.CA - 0.085, 0.011, t, pad=0.028)]
    for s in (1, -1):
        kn = knee(k, s, 0.026)
        S['legs'] += [ball(k, N, kn, 0.055, t, 'calf_' + side(s), sc=(1, 0.55, 1)),
                      [ball(k, N, kn + Vector((e * 0.035, 0.0, 0.045)), 0.018, t, 'calf_' + side(s)) for e in (1, -1)]]
    S['hands'] = [hands_shell(k, A, 'protector', lambda p, r: 0.005 if r == 'Hands' else 0.018),
                  arm_ring(k, N, k.LA + 0.035, 0.014, t, pad=0.026, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.HA - 0.04, 0.012, t, pad=0.02, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        hb = k.b['hand_l']
        for i in range(3):
            S['hands'].append(spike(k, (s * (hb.x + 0.025), hb.y - 0.03 + i * 0.03, hb.z + 0.02), (s * 1.0, 0, 0.25), 0.06, 0.011, t, 'hand_' + side(s)))
    S['feet'] = [feet_shell(k, A, 'protector', lambda p, r: 0.012 if r == 'Feet' else 0.024, top=k.CA - 0.08),
                 leg_ring(k, N, k.CA - 0.1, 0.02, a, pad=0.04),
                 leg_ring(k, N, k.FO + 0.085, 0.011, t, pad=0.03)]
    for s in (1, -1):
        b = k.b['ball_l']
        S['feet'].append(ball(k, N, (s * b.x, b.y - 0.045, b.z + 0.03), 0.05, t, 'foot_' + side(s), sc=(0.95, 1.1, 0.75)))
    return S


def garment5(k, A):
    """Imperial Brocade: a stiff straight robe, a broad jewelled collar, a stole down the front, a diadem with pendants."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    z1, z2, z3 = k.S3 + 0.02, k.P + 0.06, k.CA + 0.02
    stole = [strip(k, chest_pt(k, k.S3 + 0.1, 0.035), chest_pt(k, z2, 0.045), 0.1, 0.014, t, 'spine_02'),
             strip(k, chest_pt(k, z2, 0.045), Vector((0, front_y(k, k.TH - 0.1) - 0.09, z3)), 0.1, 0.014, t, 'pelvis')]
    gems = [ball(k, N, chest_pt(k, z, 0.052), 0.02, a, 'spine_02' if z > z2 else 'pelvis', sc=(1, 0.5, 1)) for z in (z1 + 0.04, z1 - 0.07, z2 + 0.02)]
    gems += [ball(k, N, Vector((0, front_y(k, k.TH - 0.1) - 0.09 - 0.008 + (z - z3) * 0.12, z)), 0.02, a, 'pelvis', sc=(1, 0.5, 1)) for z in (z2 - 0.14, z2 - 0.3)]
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + (0.028 * math.sin(math.pi * min(1.0, arm_t(k, p) * 2.2)) if r == 'UpperArms' else 0.0), trim=2, smooth=6),
                  hang(k, [m, t], k.P + 0.06, k.FO + 0.05, 0.19, 0.275, split=False, band=0.09, stiff=0.9),
                  belt(k, t, k.P + 0.085, 0.022, 0.045),
                  capelet(k, [t, t], 0.215, 0.075, y_scale=0.72, rows=4),
                  pearls(k, N, a, k.Nc - 0.05, n=20, r=0.015, pad=0.1, drop=0.0),
                  stole, gems,
                  [arm_ring(k, N, x, 0.012, t, pad=0.03, bones=bones) for x, bones in ((k.LA - 0.02, ('upperarm_l', 'upperarm_r')), (k.HA - 0.05, ('lowerarm_l', 'lowerarm_r')))]]
    front = []
    for i in range(5):
        b = (i - 2) * 0.42
        hgt = 0.075 - abs(i - 2) * 0.014
        c = Vector((math.sin(b) * (hd.rx + 0.032), hd.cy - math.cos(b) * (hd.ry + 0.034), k.EY + 0.055 + hgt / 2))
        front.append(plaque(k, c, 0.05, hgt, 0.012, t, 'Head', rot=(0, 0, -b)))
        front.append(ball(k, N, c + Vector((math.sin(b) * 0.008, -math.cos(b) * 0.008, 0.0)), 0.013, a, 'Head'))
    pend = []
    for s in (1, -1):
        for i in range(4):
            pend.append(ball(k, N, (s * (hd.ear + 0.036), hd.cy - 0.01, k.EY + 0.02 - i * 0.034), 0.013 if i < 3 else 0.019, a if i == 3 else t, 'Head'))
    S['head'] = [helm(k, A, 0.045, -0.3, 0.026, smooth=10),
                 head_band(k, N, k.EY + 0.055, 0.02, t, pad=0.034), front, pend]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.025, 0.075)
        bone = 'clavicle_' + side(s)
        board = [prim(k, N, 'cube', c, t, bone, scale=(0.095, 0.08, 0.012)),
                 prim(k, N, 'cube', c + Vector((0, 0, 0.012)), m, bone, scale=(0.078, 0.064, 0.008)),
                 ball(k, N, c + Vector((0, 0, 0.022)), 0.024, a, bone, sc=(1, 1, 0.6))]
        fringe = [seg(k, N, c + Vector((s * 0.09, y, -0.008)), c + Vector((s * 0.1, y, -0.085)), 0.01, 0.006, t, bone, 6) for y in (-0.064, -0.032, 0.0, 0.032, 0.064)]
        S['shoulders'] += on_shoulder(board + fringe, s, 0.25)
    S['legs'] = [legs_shell(k, A, 'garment', lambda p, r: 0.018, smooth=6)]
    S['hands'] = [hands_shell(k, A, 'garment', lambda p, r: 0.005 if r == 'Hands' else 0.016),
                  arm_ring(k, N, k.HA - 0.015, 0.016, t, pad=0.02, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        hb = k.b['hand_l']
        S['hands'].append(ball(k, N, (s * (hb.x + 0.045), hb.y, hb.z + 0.022), 0.016, a, 'hand_' + side(s), sc=(1, 1, 0.6)))
    S['feet'] = [feet_shell(k, A, 'garment', lambda p, r: 0.012)]
    for s in (1, -1):
        b = k.b['ball_l']
        S['feet'] += [ball(k, N, (s * b.x, b.y - 0.01, b.z + 0.06), 0.02, a, 'foot_' + side(s), sc=(1, 1, 0.6)),
                      torus(k, N, (s * b.x, b.y - 0.01, b.z + 0.058), 0.024, 0.006, t, 'foot_' + side(s))]
    return S


# ================================================================== band 6: Sunfire
def armor6(k, A):
    """Sunforged: fluted plate, a crown of sun rays behind the helm, rayed pauldrons, a cape."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zc = k.S3 + 0.01
    sun = chest_pt(k, zc, 0.052)
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.026 + flutes(p, 7, 0.018), trim=0, smooth=7, subdiv=1), gorget(k, t, 0.018, 0.03),
                  high_collar(k, N, [m, t], k.Nc - 0.03, 0.12, pad=0.045, amax=1.9, spread=0.5, lean=0.03, corner=0.5),
                  disc(k, N, sun, 0.05, 0.008, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=24),
                  ball(k, N, sun + Vector((0, -0.006, 0)), 0.03, a, 'spine_03', sc=(1, 0.55, 1)),
                  round_fan(k, sun, 12, 0.045, 0.06, 0.012, [t], 'spine_03', kind='plume', flat=0.005),
                  belt(k, t, k.P + 0.075, 0.02, 0.05),
                  hang(k, [m, t], k.P + 0.03, k.TH - 0.1, 0.2, 0.245, split=True, band=0.025),
                  cape(k, a, k.Nc - 0.02, k.CA + 0.02, 0.19, out=0.075, trail=0.05, flare=0.55)]
    # pointed tassets round the hips
    for i in range(8):
        b = (i + 0.5) / 8 * 2 * math.pi
        rx, ry, cy = at(k, k.P + 0.01, 0.055)
        base = Vector((math.sin(b) * rx, cy - math.cos(b) * ry, k.P + 0.02))
        d = Vector((math.sin(b) * 0.28, -math.cos(b) * 0.28, -1))
        S['chest'].append(plume(k, base, d, 0.2 if i in (0, 7, 3, 4) else 0.25, 0.05, t if i % 2 else m, 'pelvis', flat=0.01, twist=-b))
    back = Vector((0, hd.back + 0.045, k.EY + 0.05))
    S['head'] = [helm(k, A, 0.03, -0.2, 0.034, smooth=10),
                 round_fan(k, back, 9, 0.06, 0.2, 0.014, [t], 'Head', kind='spike', start=-1.35, sweep=2.7, tilt=0.22),
                 torus(k, N, back, 0.07, 0.012, t, 'Head', rot=(math.pi / 2, 0, 0)),
                 head_band(k, N, k.EY + 0.045, 0.014, t, pad=0.04),
                 ball(k, N, (0, hd.front - 0.045, k.EY + 0.06), 0.024, a, 'Head', sc=(1, 0.6, 1)),
                 # the comb from brow to crown
                 seg(k, N, (0, hd.front - 0.03, k.EY + 0.07), (0, hd.cy, k.T + 0.045), 0.014, 0.01, t, 'Head', 8),
                 seg(k, N, (0, hd.cy, k.T + 0.045), (0, hd.back - 0.0, k.EY + 0.1), 0.01, 0.014, t, 'Head', 8)]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.03, 0.05)
        bone = 'upperarm_' + side(s)
        ray = []
        for i in range(5):
            b = math.radians(-50 + i * 25)
            d = Vector((s * (0.75 + 0.2 * math.cos(b)), math.sin(b) * 0.75, 0.75 * math.cos(b)))
            ray.append(spike(k, c + d.normalized() * 0.07, d, 0.15 - abs(i - 2) * 0.025, 0.02, t, bone))
        S['shoulders'] += on_shoulder([ball(k, N, c, 0.1, m, bone, sc=(1.05, 1.0, 0.75)),
                                       torus(k, N, c + Vector((0, 0, -0.02)), 1.0, 0.011, t, bone, sx=0.105, sy=0.1),
                                       ball(k, N, c + Vector((s * 0.045, -0.045, 0.045)), 0.022, a, bone)] + ray, s, 0.45)
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.024 + 0.006 * abs(math.sin(math.atan2(p.x - math.copysign(k.b['thigh_l'].x, p.x), -(p.y - 0.03)) * 4)), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.034)
        bone = 'calf_' + side(s)
        S['legs'] += [ball(k, N, kn, 0.06, m, bone, sc=(1, 0.6, 1.05)),
                      ball(k, N, kn + Vector((0, -0.03, 0)), 0.02, a, bone),
                      [spike(k, kn + Vector((e * 0.03, 0.0, 0.03)), (e * 0.5, -0.15, 1), 0.12, 0.018, t, bone) for e in (-1, 0, 1)]]
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.02 + 0.03 * smoothstep(k.LA + 0.13, k.LA + 0.01, abs(p.x))),
                  arm_ring(k, N, k.HA - 0.04, 0.012, t, pad=0.022, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        for i in range(2):
            b = forearm(k, s, 0.5 - i * 0.28, up=0.035)
            S['hands'].append(spike(k, b, (-s * 1.0, 0, 0.55), 0.17 - i * 0.03, 0.02, t, 'lowerarm_' + side(s)))
        S['hands'].append(ball(k, N, forearm(k, s, 0.62, up=0.04), 0.018, a, 'lowerarm_' + side(s)))
    S['feet'] = [feet_shell(k, A, 'armor', lambda p, r: 0.016 if r == 'Feet' else 0.03 + 0.014 * smoothstep(k.CA - 0.14, k.CA - 0.04, p.z), top=k.CA - 0.04),
                 leg_ring(k, N, k.FO + 0.09, 0.012, t, pad=0.034)]
    for s in (1, -1):
        an = ankle(k, s, 0.055, 0.04)
        S['feet'] += [spike(k, an + Vector((0, 0.01 + i * 0.012, i * 0.03)), (s * 0.55, 0.75, 0.55 + i * 0.3), 0.13 - i * 0.02, 0.016, t, 'foot_' + side(s)) for i in range(3)]
    return S


def protector6(k, A):
    """Dawnfeather: a collar of feathers, wings at the temples, feathered pauldrons and skirt."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    rx, ry, cy = at(k, k.Nc + 0.03, 0.03)
    collar = []
    for i in range(14):
        b = (i + 0.5) / 14 * 2 * math.pi
        base = Vector((math.sin(b) * rx, cy - math.cos(b) * ry, k.Nc - 0.005))
        d = Vector((math.sin(b), -math.cos(b) * 0.9, -0.62 - 0.25 * abs(math.cos(b))))
        collar.append(plume(k, base, d, 0.17 + 0.03 * abs(math.cos(b)), 0.036, a if i % 2 else t, 'spine_03', flat=0.008, twist=-b))
    skirt = []
    for i in range(12):
        b = (i + 0.5) / 12 * 2 * math.pi
        rr = at(k, k.P + 0.02, 0.04)
        base = Vector((math.sin(b) * rr[0], rr[2] - math.cos(b) * rr[1], k.P + 0.04))
        d = Vector((math.sin(b) * 0.22, -math.cos(b) * 0.22, -1))
        skirt.append(plume(k, base, d, 0.27 + 0.03 * (i % 2), 0.045, a if i % 2 else m, 'pelvis' if i in (0, 11, 5, 6) else 'thigh_' + ('l' if math.sin(b) > 0 else 'r'), flat=0.008, twist=-b))
    gem = chest_pt(k, k.S3 - 0.02, 0.04)
    S['chest'] = [chest_shell(k, A, 'protector', lambda p, r: 0.022, trim=0, smooth=6),
                  collar, skirt,
                  ball(k, N, gem, 0.028, a, 'spine_03', sc=(1, 0.55, 1.2)),
                  torus(k, N, gem, 1.0, 0.007, t, 'spine_03', rot=(math.pi / 2, 0, 0), sx=0.032, sy=0.038),
                  belt(k, t, k.P + 0.07, 0.018, 0.035),
                  hang(k, [m, t], k.P + 0.03, k.TH - 0.08, 0.19, 0.23, split=True, band=0.02)]
    wings = []
    for s in (1, -1):
        root = Vector((s * (hd.ear + 0.03), hd.cy + 0.01, k.EY + 0.04))
        for i in range(5):
            d = Vector((s * (0.3 + i * 0.05), 1.0 - i * 0.1, 0.1 + i * 0.3))
            wings.append(plume(k, root + Vector((0, 0, i * 0.012)), d, 0.27 - i * 0.03, 0.022, t if i % 2 == 0 else a, 'Head', flat=0.006, twist=s * 1.2))
    S['head'] = [helm(k, A, 0.05, -0.3, 0.02, smooth=8), wings,
                 head_band(k, N, k.EY + 0.06, 0.011, t, pad=0.027),
                 ball(k, N, (0, hd.front - 0.03, k.EY + 0.06), 0.018, a, 'Head', sc=(0.8, 0.6, 1.3))]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.0, 0.055)
        bone = 'upperarm_' + side(s)
        fl = []
        for row in range(3):
            for j in range(3):
                y = (j - 1) * 0.055
                base = c + Vector((s * row * 0.03, y, -row * 0.012))
                d = Vector((s * 1.0, (j - 1) * 0.3, 0.22 - row * 0.2))
                fl.append(plume(k, base, d, 0.15 - row * 0.012, 0.036, (a, t, m)[row], bone, flat=0.008, twist=math.pi / 2))
        S['shoulders'] += on_shoulder(fl, s, 0.5)
    S['legs'] = [legs_shell(k, A, 'protector', lambda p, r: 0.018, smooth=6),
                 leg_ring(k, N, k.CA - 0.07, 0.01, t, pad=0.026)]
    for s in (1, -1):
        kn = knee(k, s, 0.02)
        bone = 'calf_' + side(s)
        S['legs'] += [plume(k, kn + Vector((0, 0, -0.07)), (0, -0.1, 1), 0.2, 0.05, t, bone, flat=0.012),
                      [plume(k, kn + Vector((e * 0.03, 0.005, -0.06)), (e * 0.3, -0.05, 1), 0.15, 0.03, a, bone, flat=0.008) for e in (1, -1)]]
    S['hands'] = [hands_shell(k, A, 'protector', lambda p, r: 0.005 if r == 'Hands' else 0.016),
                  arm_ring(k, N, k.HA - 0.035, 0.011, t, pad=0.02, bones=('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        root = forearm(k, s, 0.75, up=0.03)
        for i in range(3):
            S['hands'].append(plume(k, root, (-s * 1.0, (i - 1) * 0.28, 0.3 + (1 - abs(i - 1)) * 0.12), 0.2 - abs(i - 1) * 0.03, 0.032, a if i == 1 else t, 'lowerarm_' + side(s), flat=0.007, twist=math.pi / 2))
    S['feet'] = [feet_shell(k, A, 'protector', lambda p, r: 0.012 if r == 'Feet' else 0.022, top=k.CA - 0.08),
                 leg_ring(k, N, k.FO + 0.085, 0.011, t, pad=0.03)]
    for s in (1, -1):
        an = ankle(k, s, 0.045, 0.03)
        S['feet'] += [plume(k, an, (s * 0.35, 0.8, 0.4 + i * 0.35), 0.15 - i * 0.02, 0.028, a if i % 2 else t, 'foot_' + side(s), flat=0.007, twist=s * 0.6) for i in range(3)]
    return S


def garment6(k, A):
    """Sunveil: a tall standing collar, a halo behind the head, a crown of flames, a double skirt."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    halo = Vector((0, back_y(k, k.Nc) + 0.1, k.Hd + 0.07))
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + 0.11 * smoothstep(k.LA - 0.1, k.HA - 0.02, abs(p.x)) ** 1.6 * (1.0 if p.z > k.Wst else 0.0), trim=2, smooth=6),
                  high_collar(k, N, [m, t], k.Nc - 0.035, 0.17, pad=0.05, amax=1.6, spread=0.45, lean=0.06, corner=0.6),
                  hang(k, [m, t], k.P + 0.05, k.FO + 0.03, 0.21, 0.34, split=False, band=0.04),
                  hang(k, [a, t], k.P + 0.06, k.CA - 0.02, 0.225, 0.33, split=True, band=0.03, stiff=0.7),
                  torus(k, N, halo, 0.2, 0.012, t, 'spine_03', rot=(math.pi / 2, 0, 0)),
                  torus(k, N, halo, 0.15, 0.006, a, 'spine_03', rot=(math.pi / 2, 0, 0)),
                  round_fan(k, halo, 12, 0.205, 0.09, 0.012, [t, a], 'spine_03', kind='spike', start=-1.75, sweep=3.5),
                  strip(k, back_pt(k, k.S3 + 0.08, 0.03), halo + Vector((0, 0, -0.19)), 0.03, 0.012, t, 'spine_03'),
                  belt(k, t, k.P + 0.085, 0.02, 0.045),
                  ball(k, N, chest_pt(k, k.P + 0.085, 0.066), 0.032, a, 'spine_01', sc=(1, 0.5, 1)),
                  round_fan(k, chest_pt(k, k.P + 0.085, 0.062), 8, 0.03, 0.035, 0.009, [t], 'spine_01', kind='plume', flat=0.004)]
    crown = []
    for i in range(7):
        b = (i - 3) * 0.36
        hgt = 0.14 - abs(i - 3) * 0.028
        base = Vector((math.sin(b) * (hd.rx + 0.03), hd.cy - math.cos(b) * (hd.ry + 0.03), k.EY + 0.065))
        crown.append(plume(k, base, (math.sin(b) * 0.25, -math.cos(b) * 0.1, 1), hgt, 0.02, t if i % 2 == 0 else a, 'Head', flat=0.008, twist=-b))
    S['head'] = [helm(k, A, 0.04, -0.3, 0.03, smooth=10), crown,
                 head_band(k, N, k.EY + 0.06, 0.013, t, pad=0.038),
                 disc(k, N, (0, hd.front - 0.05, k.EY + 0.03), 0.022, 0.006, a, 'Head', rot=(math.pi / 2, 0, 0), verts=16)]
    S['shoulders'] = [capelet(k, [m, t], 0.25, 0.1, point=0.35, lift=0.05, y_scale=0.7)]
    for s in (1, -1):
        c = shoulder(k, s, 0.02, 0.055)
        bone = 'upperarm_' + side(s)
        tip = Vector((s * 0.385, k.b['spine_03'].y + 0.03, k.Nc + 0.085))
        S['shoulders'] += [ball(k, N, tip, 0.024, a, 'spine_03'),
                           torus(k, N, tip, 0.034, 0.005, t, 'spine_03', rot=(math.pi / 2, 0, 0))]
    S['legs'] = [legs_shell(k, A, 'garment', lambda p, r: 0.02 + 0.022 * math.sin(math.pi * min(1, max(0, (k.Wst - p.z) / (k.Wst - k.FO - 0.06)))), smooth=6)]
    S['hands'] = [hands_shell(k, A, 'garment', lambda p, r: 0.005 if r == 'Hands' else 0.012)]
    for s in (1, -1):
        hb = k.b['hand_l']
        c = Vector((s * (hb.x + 0.045), hb.y, hb.z + 0.022))
        S['hands'] += [disc(k, N, c, 0.02, 0.005, t, 'hand_' + side(s), verts=12),
                       ball(k, N, c + Vector((0, 0, 0.005)), 0.011, a, 'hand_' + side(s)),
                       round_fan(k, c, 8, 0.02, 0.022, 0.006, [t], 'hand_' + side(s), axis='z', kind='plume', flat=0.003)]
    S['feet'] = [feet_shell(k, A, 'garment', lambda p, r: 0.011), toe_curls(k, N, t)]
    return S
