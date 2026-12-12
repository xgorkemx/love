"""Constantinople's armour: nine sets with meshes of their own (original art).

The armourer of the western city sells three bands above the first three
(Lv 32, 42 and 52) in each category. Where the first three bands share one
mesh per category and differ in colour only, every set here is modelled on
its own and has its own colours: large layered pauldrons, plates and panels
hanging from the belt, tall helmets and crowns, capes and wings, so that the
nine can be told apart by their outline alone.

    band 4 (Lv 32)
        armor      Sea-Wall         sea steel, silver, teal: breastplate, stepped square
                                    pauldrons with neck plates, six lamed tassets and a
                                    tabard over a teal skirt, fin helm with a neck guard
        protector  Tidehunter       sea green, bronze, coral: baldric, double sash with
                                    hanging ends, coat tails, one great barbed pauldron
        garment    Seafoam          white, silver, navy: trumpet sleeves, overskirt of six
                                    dark petals, a shell fan behind the head
    band 5 (Lv 42)
        armor      Cataphract       black steel, gold, crimson: scale coat to the knee,
                                    mirror disc, crimson cape, spired helm with a plume
        protector  Lionguard        tawny leather, gold, dark mane: lion-head helm, mane
                                    collar, lion pauldrons, a kilt of twelve tongues, a pelt
        garment    Imperial Brocade purple, gold, ivory: wide sleeves, gold collar, stole,
                                    a trailing ivory mantle, a closed crown with a cross
    band 6 (Lv 52)
        armor      Sunforged        white gold, gold, amber: winged pauldrons, six sharp
                                    tassets, a crown of rays, an amber cape
        protector  Dawnfeather      azure, gold, white: two wings on the back, tail
                                    feathers, feather collar and pauldrons, temple wings
        garment    Sunveil          vermilion, gold, amber: standing collar, a rayed halo,
                                    an overskirt of eight flames, a tall flame crown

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


# ------------------------------------------------------- the large shapes
def surf(k, f, nu, nv, mats, bone, thick=0.012, rim=(1, 1, 1, 1), close_u=False):
    """A sheet through f(u, v) (u and v from 0 to 1), `thick` deep. The cells
    along its edges (`rim`: how many at u = 0, u = 1, v = 0, v = 1) take the
    second material: a border. `bone` is a bone name or a dict of weights."""
    import bmesh
    bm = bmesh.new()
    cols = nu if close_u else nu + 1
    grid = [[bm.verts.new(f(i / nu, j / nv)) for i in range(cols)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            i2 = (i + 1) % cols
            fc = bm.faces.new([grid[j][i], grid[j][i2], grid[j + 1][i2], grid[j + 1][i]])
            edge = j < rim[2] or j >= nv - rim[3] or (not close_u and (i < rim[0] or i >= nu - rim[1]))
            fc.material_index = 1 if edge and len(mats) > 1 else 0
            fc.smooth = True
    me = bpy.data.meshes.new(N)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(N, me)
    bpy.context.scene.collection.objects.link(o)
    for m_ in mats:
        me.materials.append(m_)
    so = o.modifiers.new('s', 'SOLIDIFY')
    so.thickness = thick
    so.offset = 0
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='s')
    if isinstance(bone, dict):
        rigid(o, k.arm, next(iter(bone)))
        soft(o, bone)
    else:
        rigid(o, k.arm, bone)
    return recalc(o)


def pauldron(k, s, mats, n=3, w=0.13, d=0.11, h=0.105, step=0.055, drop=0.022, grow=0.06, up=0.0, tip=0.0, span=1.7,
             dx=-0.03, dz=0.012, arm=0.4, sq=1.0, nu=12, nv=5, thick=0.012, lame_w=0.75):
    """Plates one over the other on the shoulder. The first is a dome that
    wraps the top of the arm (`d` deep, `h` high, reaching `w` outward); each
    further one is a band `step` further out and `drop` lower (and `grow`
    larger). The outer edge can curl `up` and run out into a point (`tip`);
    `sq` above 1 squares the arch."""
    out = []
    c0 = shoulder(k, s, dx, dz)
    for i in range(n - 1, -1, -1):
        ci = c0 + Vector((s * (i * step + (w * (1.0 - lame_w) if i else 0.0)), 0, -i * drop))
        g_ = 1.0 + grow * i
        wi = w if i == 0 else w * lame_w

        def f(u, v, ci=ci, g_=g_, wi=wi, top=(i == 0)):
            phi = (u - 0.5) * 2 * span
            sn, cs = math.sin(phi), math.cos(phi)
            if sq != 1.0:
                sn = math.copysign(abs(sn) ** (1 / sq), sn)
                cs = math.copysign(abs(cs) ** (1 / sq), cs)
            bulge = (0.58 + 0.42 * math.sin(v * math.pi / 2)) if top else (0.86 + 0.14 * v)
            x = v * wi * g_ + tip * v * v * (1.0 - (2 * u - 1) ** 2)
            return ci + Vector((s * x, sn * d * g_ * bulge, cs * h * g_ * bulge + up * v * v * max(0.0, cs)))
        out.append(surf(k, f, nu, nv, mats, 'upperarm_' + side(s), thick, rim=(1, 1, 0, 1)))
    return on_shoulder(out, s, arm)


def breast(k, mats, z_top, z_bot, half=1.2, pad=0.03, bulge=0.03, ridge=0.0, vee=0.0, lame=0, bone=None, nu=12, nv=8, thick=0.012, rim=(1, 1, 1, 1), back=False):
    """A plate over the chest (or the back) between two heights and `half`
    radians to either side: it stands off the body's outline taken at three
    heights, bulges in the middle, can carry a ridge down its middle, be made
    of `lame` bands, and end in a point (`vee`)."""
    zm = (z_top + z_bot) / 2
    r3 = [at(k, z, pad) for z in (z_top, zm, z_bot)]

    def ring(v):
        l0, l1, l2 = (v - 0.5) * (v - 1) * 2, -v * (v - 1) * 4, v * (v - 0.5) * 2
        return [r3[0][i] * l0 + r3[1][i] * l1 + r3[2][i] * l2 for i in range(3)]

    def f(u, v):
        rx, ry, cy = ring(v)
        b = (u - 0.5) * 2 * half + (math.pi if back else 0.0)
        mid = max(0.0, 1.0 - abs(2 * u - 1) * 3.0)
        o_ = bulge * math.sin(math.pi * min(1.0, 0.12 + v)) ** 0.6 * math.cos((u - 0.5) * 2 * half * 0.8) + ridge * mid
        if lame and v < 0.999:
            o_ += 0.013 * (1.0 - (v * lame) % 1.0)
        z = z_top + (z_bot - z_top) * v - vee * v * (1.0 - abs(2 * u - 1))
        return Vector((math.sin(b) * (rx + o_), cy - math.cos(b) * (ry + o_), z))
    return surf(k, f, nu, max(nv, lame * 2), mats, bone or {'spine_03': 0.6, 'spine_02': 0.4}, thick, rim=rim)


def tasset(k, mats, b0, b1, z_top, length, pad=0.045, flare=0.05, point=0.03, lame=0, bone=None, nu=6, nv=6, thick=0.012, taper=0.0, lift=0.0, rim=(1, 1, 1, 1)):
    """A plate or panel hanging from the waist between the angles b0 and b1
    (0 = front, pi / 2 = the left hip), `length` long, standing `flare`
    further out at its lower edge, which runs into a point (`point`); with
    `lame` it is made of that many overlapping bands."""
    rx, ry, cy = at(k, z_top, pad)
    bm_ = (b0 + b1) / 2
    if bone is None:
        bone = 'pelvis' if abs(math.sin(bm_)) < 0.3 else 'thigh_' + ('l' if math.sin(bm_) > 0 else 'r')
    if lame:
        nv = max(nv, lame * 2)

    def f(u, v):
        b = bm_ + (b1 - b0) * (u - 0.5) * (1.0 - taper * v)
        o_ = flare * v ** 1.3 + (0.014 * (1.0 - (v * lame) % 1.0) if lame and v < 0.999 else 0.0)
        z = z_top - length * v - point * v * (1.0 - abs(2 * u - 1)) + lift * v * abs(2 * u - 1)
        return Vector((math.sin(b) * (rx + o_), cy - math.cos(b) * (ry + o_), z))
    return surf(k, f, nu, nv, mats, bone, thick, rim=rim)


def tabard(k, mats, z_top, z_bot, w_top, w_bot, front=True, out=0.05, fwd=0.06, tip=0.06, bone='pelvis', thick=0.01, nu=4, nv=7):
    """A cloth panel hanging from the belt at the front (or the back), ending in a point."""
    y0 = (front_y(k, z_top) - out) if front else (back_y(k, z_top) + out)
    sg = -1.0 if front else 1.0

    def f(u, v):
        w_ = w_top + (w_bot - w_top) * v
        z = z_top + (z_bot - z_top) * v - tip * v * v * (1.0 - abs(2 * u - 1))
        return Vector(((u - 0.5) * w_, y0 + sg * (fwd * v ** 0.8 + 0.01 * (1.0 - (2 * u - 1) ** 2)), z))
    return surf(k, f, nu, nv, mats, bone, thick)


def cuff(k, s, mats, x0, x1, r0, r1, bone, nu=14, nv=3, thick=0.01, z=None, y=None):
    """A flared tube round the arm between the distances x0 and x1 from the middle of the body."""
    b = k.b['lowerarm_l']
    cy_, cz_ = (b.y if y is None else y), (b.z if z is None else z)

    def f(u, v):
        a_ = u * 2 * math.pi
        r_ = r0 + (r1 - r0) * v
        return Vector((s * (x0 + (x1 - x0) * v), cy_ + math.sin(a_) * r_, cz_ + math.cos(a_) * r_))
    return surf(k, f, nu, nv, mats, bone, thick, rim=(0, 0, 0, 1), close_u=True)


def boot_cuff(k, s, mats, z0, z1, pad0, pad1, bone=None, nu=14, nv=3, thick=0.01, peak=0.0):
    """A turned-down or flared top round the leg between the heights z0 and z1; `peak` raises its front."""
    ps = [p for p in _pts(k) if abs(p.z - z0) < 0.025 and s * p.x > 0.012]
    cx = (max(p.x for p in ps) + min(p.x for p in ps)) / 2
    cy_ = (max(p.y for p in ps) + min(p.y for p in ps)) / 2
    rx = (max(p.x for p in ps) - min(p.x for p in ps)) / 2
    ry = (max(p.y for p in ps) - min(p.y for p in ps)) / 2

    def f(u, v):
        a_ = u * 2 * math.pi
        pd = pad0 + (pad1 - pad0) * v
        return Vector((cx + math.sin(a_) * (rx + pd), cy_ - math.cos(a_) * (ry + pd), z0 + (z1 - z0) * v + peak * v * max(0.0, math.cos(a_)) ** 2))
    return surf(k, f, nu, nv, mats, bone or 'calf_' + side(s), thick, rim=(0, 0, 0, 1), close_u=True)


def neck_guard(k, mats, drop=0.12, flare=0.09, start=0.25, lame=0, bone='Head', pad=0.035, z0=None):
    """The flared back of a helmet, from ear to ear (`start`: how far forward of the ears it begins, 0..1)."""
    hd = Hd(k)
    z_top = k.EY + 0.0 if z0 is None else z0
    a0 = math.pi * (0.5 - 0.5 * start)

    def f(u, v):
        b = a0 + (2 * math.pi - 2 * a0) * u
        o_ = pad + flare * v ** 1.4 + (0.012 * (1.0 - (v * lame) % 1.0) if lame and v < 0.999 else 0.0)
        return Vector((math.sin(b) * (hd.rx + o_), hd.cy - math.cos(b) * (hd.ry + o_), z_top - drop * v))
    return surf(k, f, 14, max(4, lame * 2), mats, bone, 0.012, rim=(1, 1, 0, 1))


def wing(k, s, root, mats, n=7, L=0.42, w=0.05, a0=65.0, a1=-55.0, back=0.35, bone='spine_03', shrink=0.35, flat=0.008):
    """A wing of feathers fanned out from `root`: from a0 degrees above the horizon to a1 below it."""
    out = []
    for i in range(n):
        u = i / max(1, n - 1)
        a_ = math.radians(a0 + (a1 - a0) * u)
        d = Vector((s * math.cos(a_), back, math.sin(a_)))
        out.append(plume(k, Vector(root) + Vector((0, 0.004 * i, 0)), d, L * (1.0 - shrink * abs(u - 0.3)), w, mats[i % len(mats)], bone, flat=flat, twist=s * 0.5))
    return out


def sash_ends(k, mat, x, z_top, lengths=(0.34, 0.26), w=0.07, out=0.07, bone='pelvis', lean=0.03):
    """A knot at the belt with two ends hanging from it."""
    c = chest_pt(k, z_top, out, x)
    o = [ball(k, N, c, 0.04, mat, bone, sc=(1, 0.6, 0.8))]
    for i, L in enumerate(lengths):
        e = c + Vector(((i - 0.5) * 2 * lean + math.copysign(0.02, x or 1), -0.012 - 0.01 * i, -L))
        o.append(strip(k, c, e, w - 0.012 * i, 0.012, mat, bone))
    return o


# ================================================================== band 4: Tidewatch
def armor4(k, A):
    """Sea-Wall: plate in broad bands; stepped square pauldrons under standing
    neck plates; six lamed tassets and a tabard over a teal skirt; a finned
    helm with a broad neck guard."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.075
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.03 + lames(p.z, 0.085), trim=0, smooth=14),
                  gorget(k, t, 0.024, 0.04), gorget(k, m, 0.02, 0.032, dz=0.036),
                  breast(k, [m, t], k.Nc - 0.085, k.Wst + 0.035, half=1.12, bulge=0.034, ridge=0.012, vee=0.05),
                  breast(k, [m, t], k.Nc - 0.07, k.Wst + 0.05, half=1.05, bulge=0.02, lame=4, back=True),
                  belt(k, t, zb, 0.024, 0.055),
                  ball(k, N, chest_pt(k, zb, 0.065), 0.036, a, 'spine_01', sc=(1, 0.45, 1)),
                  torus(k, N, chest_pt(k, zb, 0.07), 0.038, 0.008, t, 'spine_01', rot=(math.pi / 2, 0, 0)),
                  hang(k, [a, t], k.P + 0.03, k.CA + 0.05, 0.2, 0.29, split=True, band=0.035, stiff=0.6),
                  tabard(k, [a, t], zb - 0.02, k.CA + 0.12, 0.13, 0.1, out=0.075, fwd=0.075, tip=0.05)]
    # the tassets: lamed plates before, beside and behind each hip
    for s in (1, -1):
        S['chest'] += [tasset(k, [m, t], s * 0.24, s * 0.98, zb - 0.02, 0.27, lame=3, pad=0.055, flare=0.09, point=0.03),
                       tasset(k, [m, t], s * 1.04, s * 2.12, zb - 0.02, 0.31, lame=3, pad=0.055, flare=0.11, point=0.0),
                       tasset(k, [m, t], s * 2.2, s * 3.02, zb - 0.02, 0.25, lame=3, pad=0.055, flare=0.09, point=0.03)]
    fin_pts = [(0, hd.cy - hd.ry * 0.95, k.EY + 0.06)]
    for i in range(9):
        u = i / 8
        yy = hd.cy - hd.ry * 0.9 + u * hd.ry * 2.0
        fin_pts.append((0, yy, k.T + 0.03 + 0.085 * math.sin(math.pi * (0.12 + 0.8 * u))))
    fin_pts.append((0, hd.cy + hd.ry * 1.05, k.EY - 0.02))
    S['head'] = [helm(k, A, 0.03, -0.22, 0.034, smooth=10),
                 fin(k, fin_pts, t, 'Head', thick=0.012),
                 head_band(k, N, k.EY + 0.045, 0.013, t, pad=0.04),
                 neck_guard(k, [m, t], drop=0.14, flare=0.1, start=0.2, lame=3),
                 [ball(k, N, (s * (hd.ear + 0.03), hd.cy - 0.035, k.EY - 0.05), 0.05, m, 'Head', sc=(0.3, 0.85, 1.25)) for s in (1, -1)],
                 ball(k, N, (0, hd.front - 0.04, k.EY + 0.05), 0.02, a, 'Head', sc=(1, 0.5, 1.2))]
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=3, w=0.12, d=0.118, h=0.108, step=0.05, drop=0.02, grow=0.07, sq=1.45, arm=0.4)
        c = shoulder(k, s, -0.035, 0.07)
        # the standing plate that guards the neck
        S['shoulders'].append(soft(fin(k, [c + Vector((0, -0.1, -0.02)), c + Vector((0, 0.1, -0.02)), c + Vector((s * 0.035, 0.085, 0.105)), c + Vector((s * 0.035, -0.085, 0.105))],
                                       t, 'clavicle_' + side(s), thick=0.012), {'clavicle_' + side(s): 1.0}))
        S['shoulders'].append(ball(k, N, shoulder(k, s, 0.02, 0.085), 0.022, a, 'clavicle_' + side(s)))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.024 + (lames(p.z, 0.1, 0.014) if r == 'Thighs' else 0.012 * smoothstep(0.1, 0.0, abs(p.z - k.CA))), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.035)
        S['legs'] += [ball(k, N, kn, 0.062, m, 'calf_' + side(s), sc=(1, 0.6, 1.1)),
                      fin(k, [kn + Vector((s * 0.045, 0.02, -0.05)), kn + Vector((s * 0.15, 0.07, 0.01)), kn + Vector((s * 0.045, 0.02, 0.07))], t, 'calf_' + side(s), thick=0.01)]
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.02 + lames(abs(p.x), 0.075, 0.014)),
                  arm_ring(k, N, k.LA + 0.03, 0.014, t, pad=0.03, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.HA - 0.035, 0.01, t, pad=0.022, bones=('lowerarm_l', 'lowerarm_r')),
                  [cuff(k, s, [m, t], k.LA + 0.1, k.LA - 0.005, 0.064, 0.086, 'lowerarm_' + side(s)) for s in (1, -1)]]
    S['feet'] = [feet_shell(k, A, 'armor', lambda p, r: 0.016 if r == 'Feet' else 0.028 + lames(p.z, 0.085, 0.014), top=k.CA - 0.04),
                 [boot_cuff(k, s, [m, t], k.CA - 0.12, k.CA - 0.035, 0.03, 0.065, peak=0.04) for s in (1, -1)]]
    return S


def protector4(k, A):
    """Tidehunter: a leather coat open at the front with swallow tails behind,
    a broad coral sash with hanging ends, one great upswept pauldron, a
    bandana with a fin, wide boot tops."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.07
    rx, ry, cy = at(k, k.S3 - 0.06, 0.045)
    S['chest'] = [chest_shell(k, A, 'protector', lambda p, r: 0.024 + (0.006 if r == 'UpperArms' else 0.0), trim=0, smooth=6), gorget(k, a, 0.03, 0.03),
                  # the baldric from the left shoulder to the right hip, with its buckle
                  prim(k, N, 'torus', (0, cy, k.S3 - 0.05), t, 'spine_02', rot=(0, math.radians(-38), 0), scale=(rx * 1.24, ry * 1.04, rx),
                       major_radius=1.0, minor_radius=0.03 / rx, major_segments=40, minor_segments=6),
                  disc(k, N, chest_pt(k, k.S3 - 0.04, 0.062, 0.02), 0.036, 0.008, t, 'spine_02', rot=(math.pi / 2, 0, 0), verts=8),
                  belt(k, a, zb, 0.036, 0.045), belt(k, a, zb + 0.045, 0.03, 0.04),
                  sash_ends(k, a, -0.11, zb, (0.44, 0.32)),
                  box(k, N, ((at(k, zb)[0] + 0.05), 0.02, zb - 0.08), (0.035, 0.05, 0.055), t, 'pelvis')]
    # the coat's skirts: a short flap over each hip, two long tails behind
    for s in (1, -1):
        S['chest'] += [tasset(k, [m, t], s * 0.55, s * 1.8, zb - 0.03, 0.33, flare=0.075, point=0.05, bone='thigh_' + side(s), thick=0.014),
                       tasset(k, [m, t], s * 1.86, s * 3.08, zb - 0.03, 0.66, flare=0.11, point=0.2, taper=0.3, bone='thigh_' + side(s), nv=8, thick=0.014)]
    tails = [plume(k, (s * 0.03, hd.back + 0.01, k.EY + 0.0), (s * 0.22, 0.3, -1), 0.4, 0.03, a, 'Head') for s in (1, -1)]
    crest = [(0, hd.cy - hd.ry * 0.55, k.T - 0.005)]
    crest += [(0, hd.cy - hd.ry * 0.2 + i * 0.07, k.T + 0.12 - (i * 0.05) ** 1.0 * 0.9) for i in range(3)]
    crest.append((0, hd.cy + hd.ry * 0.85, k.T - 0.05))
    S['head'] = [helm(k, A, 0.05, -0.3, 0.02, smooth=8),
                 head_band(k, N, k.EY + 0.06, 0.016, a, pad=0.027),
                 ball(k, N, (0, hd.back + 0.03, k.EY + 0.045), 0.028, a, 'Head'),
                 tails,
                 fin(k, crest, t, 'Head', thick=0.012),
                 [torus(k, N, (s * (hd.ear + 0.012), hd.cy + 0.0, k.EY - 0.085), 0.022, 0.005, t, 'Head', rot=(0, math.pi / 2, 0)) for s in (1, -1)],
                 disc(k, N, (0, hd.front - 0.03, k.EY + 0.065), 0.022, 0.006, t, 'Head', rot=(math.pi / 2, 0, 0), verts=8)]
    # one great pauldron on the left, upswept and barbed; a small guard on the right
    L = shoulder(k, 1, 0.02, 0.05)
    R = shoulder(k, -1, 0.03, 0.04)
    S['shoulders'] = [pauldron(k, 1, [m, t], n=3, w=0.13, d=0.12, h=0.11, step=0.055, drop=0.02, grow=0.06, up=0.06, tip=0.06, arm=0.4),
                      on_shoulder([spike(k, L + Vector((0.0 + i * 0.06, 0, 0.09 - i * 0.016)), (0.45, 0, 1), 0.13 - i * 0.02, 0.02, t, 'upperarm_l') for i in range(3)], 1, 0.4),
                      pauldron(k, -1, [m, t], n=1, w=0.1, d=0.095, h=0.085, arm=0.5),
                      torus(k, N, R + Vector((-0.1, 0, -0.04)), 1.0, 0.009, t, 'upperarm_r', rot=(0, math.pi / 2, 0), sx=0.062, sy=0.066)]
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
                 [boot_cuff(k, s, [m, a], k.CA - 0.17, k.CA - 0.06, 0.03, 0.085) for s in (1, -1)]]
    return S


def garment4(k, A):
    """Seafoam: great trumpet sleeves, a scalloped capelet, an overskirt of six
    dark petals over a white skirt to the ground, a shell fan behind the head."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.085
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + 0.14 * smoothstep(k.LA - 0.02, k.HA - 0.02, abs(p.x)) ** 1.4 * (1.0 if p.z > k.Wst else 0.0), trim=2, smooth=6),
                  hang(k, [m, t], k.P + 0.05, k.FO + 0.03, 0.21, 0.4, split=False, band=0.05),
                  [tasset(k, [a, t], (i + 0.5) * math.pi / 3 - 0.47, (i + 0.5) * math.pi / 3 + 0.47, zb - 0.03, 0.4 + 0.07 * (i % 2), pad=0.082, flare=0.15, point=0.1, thick=0.01) for i in range(6)],
                  belt(k, t, zb, 0.034, 0.062),
                  pearls(k, N, t, zb - 0.05, n=28, r=0.013, pad=0.1, drop=0.0),
                  ball(k, N, chest_pt(k, zb, 0.075), 0.036, a, 'spine_01', sc=(1, 0.55, 1)),
                  torus(k, N, chest_pt(k, zb, 0.08), 0.04, 0.007, t, 'spine_01', rot=(math.pi / 2, 0, 0))]
    S['head'] = [helm(k, A, 0.04, -0.35, 0.036, smooth=10),
                 head_band(k, N, k.EY + 0.055, 0.012, t, pad=0.045),
                 [ball(k, N, (math.sin(i * 0.35 - 0.7) * (hd.rx + 0.04), hd.cy - math.cos(i * 0.35 - 0.7) * (hd.ry + 0.045), k.EY + 0.05 - 0.004 * (2 - abs(i - 2))), 0.011, t, 'Head') for i in range(5)],
                 ball(k, N, (0, hd.front - 0.045, k.EY + 0.025), 0.016, a, 'Head', sc=(0.8, 0.6, 1.4)),
                 # the shell: a fan of ribs standing behind the head
                 round_fan(k, (0, hd.back - 0.005, k.EY + 0.04), 9, 0.03, 0.23, 0.036, [t, a], 'Head', axis='y', start=-1.15, sweep=2.3, flat=0.009, tilt=0.22),
                 ball(k, N, (0, hd.back + 0.01, k.EY + 0.05), 0.035, t, 'Head', sc=(1, 0.6, 1))]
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
                  hang(k, [m, t], k.P + 0.03, k.CA + 0.0, 0.205, 0.33, split=True, band=0.06, stiff=0.6),
                  disc(k, N, chest_pt(k, zc, 0.05), 0.09, 0.01, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=24),
                  ball(k, N, chest_pt(k, zc, 0.06), 0.05, a, 'spine_03', sc=(1, 0.5, 1)),
                  round_fan(k, chest_pt(k, zc, 0.058), 8, 0.06, 0.035, 0.014, [t], 'spine_03', kind='plume', flat=0.005),
                  belt(k, a, k.P + 0.075, 0.032, 0.05), belt(k, a, k.P + 0.115, 0.026, 0.045),
                  sash_ends(k, a, 0.1, k.P + 0.08, (0.42, 0.3)),
                  [tasset(k, [m, t], s * 0.95, s * 2.2, k.P + 0.05, 0.3, lame=4, pad=0.06, flare=0.12, point=0.03) for s in (1, -1)],
                  cape(k, a, k.Nc - 0.02, k.CA - 0.06, 0.2, out=0.085, trail=0.07, flare=0.6),
                  # two straps over the shoulders
                  [strip(k, chest_pt(k, k.S3 + 0.05, 0.045, s * 0.105), Vector((s * 0.105, k.b['spine_03'].y, k.Nc + 0.03)), 0.05, 0.012, t, 'spine_03') for s in (1, -1)],
                  gorget(k, t, 0.02, 0.03)]
    rx, ry, cy = hd.rx, hd.ry, hd.cy
    curtain = tube(k, N, k.Nc - 0.03, k.EY - 0.03, cy, rx + 0.085, ry + 0.07, m, bone='Head', flare=0.6)
    keep(curtain, lambda p: p.y > cy - ry * 0.05)
    top = Vector((0, cy + 0.005, k.T + 0.02))
    S['head'] = [helm(k, A, 0.03, -0.1, 0.032, smooth=10),
                 curtain,
                 seg(k, N, top + Vector((0, 0, -0.025)), top + Vector((0, 0, 0.1)), 0.075, 0.02, m, 'Head', 16),
                 torus(k, N, top + Vector((0, 0, 0.0)), 0.07, 0.009, t, 'Head'),
                 seg(k, N, top + Vector((0, 0, 0.095)), top + Vector((0, 0, 0.21)), 0.018, 0.006, t, 'Head', 10),
                 ball(k, N, top + Vector((0, 0, 0.215)), 0.022, t, 'Head'),
                 [plume(k, top + Vector((0, 0.005, 0.2)), (sx, 0.7, -0.6 - 0.15 * abs(sx)), 0.46 - 0.3 * abs(sx), 0.04, a, 'Head', flat=0.014) for sx in (-0.3, -0.12, 0.0, 0.12, 0.3)],
                 [ball(k, N, (s * (hd.ear + 0.028), hd.cy - 0.03, k.EY - 0.06), 0.05, t, 'Head', sc=(0.28, 0.8, 1.3)) for s in (1, -1)],
                 head_band(k, N, k.EY + 0.045, 0.014, t, pad=0.04),
                 # the nasal bar
                 strip(k, (0, hd.front - 0.044, k.EY + 0.05), (0, hd.front - 0.052, k.EY - 0.055), 0.024, 0.01, t, 'Head')]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.0, 0.012)
        S['shoulders'] += pauldron(k, s, [m, t], n=2, w=0.125, d=0.118, h=0.11, step=0.055, drop=0.02, grow=0.05, arm=0.4)
        S['shoulders'].append(on_shoulder(ball(k, N, c + Vector((s * 0.03, 0, 0.095)), 0.026, a, 'upperarm_' + side(s)), s, 0.4))
        # hanging strips round the upper arm, under the pauldron
        for i in range(8):
            b = -1.6 + i * 3.2 / 7
            top_p = c + Vector((s * 0.13, math.sin(b) * 0.1, math.cos(b) * 0.095))
            S['shoulders'].append(strip(k, top_p, top_p + Vector((s * 0.115, math.sin(b) * 0.012, -0.02 + math.cos(b) * 0.004)), 0.05, 0.01, t if i % 2 else a, 'upperarm_' + side(s), wd=(0, math.cos(b), -math.sin(b))))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.024 + (0.012 * (1.0 - (p.z / 0.055) % 1.0) if r != 'Calves' else 0.01), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.034)
        S['legs'] += [disc(k, N, kn, 0.058, 0.014, t, 'calf_' + side(s), rot=(math.pi / 2, 0, 0), verts=20),
                      ball(k, N, kn + Vector((0, -0.012, 0)), 0.03, a, 'calf_' + side(s), sc=(1, 0.5, 1))]
    S['legs'].append(leg_ring(k, N, k.CA - 0.075, 0.012, t, pad=0.03))
    S['hands'] = [hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.022),
                  [arm_ring(k, N, k.LA + 0.04 + i * 0.065, 0.011, t, pad=0.026, bones=('lowerarm_l', 'lowerarm_r')) for i in range(3)],
                  [cuff(k, s, [m, t], k.LA + 0.085, k.LA - 0.01, 0.062, 0.09, 'lowerarm_' + side(s)) for s in (1, -1)]]
    for s in (1, -1):
        # splints along the forearm
        for d in (-0.03, 0.03):
            S['hands'].append(strip(k, forearm(k, s, 0.12, up=0.042, front=d), forearm(k, s, 0.82, up=0.034, front=d), 0.022, 0.01, t, 'lowerarm_' + side(s), wd=(0, 1, 0)))
    S['feet'] = [feet_shell(k, A, 'armor', lambda p, r: 0.016 if r == 'Feet' else 0.03, top=k.CA - 0.04),
                 leg_ring(k, N, k.FO + 0.09, 0.012, t, pad=0.034),
                 leg_ring(k, N, k.CA - 0.1, 0.014, t, pad=0.036),
                 [boot_cuff(k, s, [m, t], k.CA - 0.11, k.CA - 0.03, 0.035, 0.07, peak=0.06) for s in (1, -1)]]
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
                  hang(k, [a, t], k.P + 0.03, k.TH - 0.2, 0.19, 0.24, split=True, band=0.02),
                  # the kilt: twelve leather tongues, every other one dark
                  [tasset(k, [m if i % 2 else a, t], (i + 0.5) * math.pi / 6 - 0.23, (i + 0.5) * math.pi / 6 + 0.23, k.P + 0.05, 0.33 + 0.04 * (i % 2),
                          pad=0.05, flare=0.085, point=0.045, nu=2, nv=4, rim=(0, 0, 0, 1)) for i in range(12)],
                  # a pelt over the back
                  cape(k, a, k.Nc - 0.03, k.P - 0.08, 0.2, out=0.085, trail=0.04, flare=0.25)]
    crest = []
    for i in range(8):
        u = i / 7
        a0 = math.pi * (0.1 + 0.85 * u)
        base = Vector((0, hd.cy - math.cos(a0) * hd.ry * 0.95, k.EY + 0.03 + math.sin(a0) * (k.T - k.EY + 0.0)))
        crest.append(plume(k, base, (0, -math.cos(a0) * 0.6 + 0.35, 0.5 + math.sin(a0)), 0.1 + 0.05 * math.sin(a0), 0.024, a, 'Head', flat=0.014, twist=math.pi / 2))
    # the helm is a lion's head: its upper jaw stands over the brow
    S['head'] = [helm(k, A, 0.04, -0.28, 0.03, smooth=8, mats=[t, t]), crest,
                 head_band(k, N, k.EY + 0.045, 0.014, a, pad=0.036),
                 ball(k, N, (0, hd.front - 0.045, k.EY + 0.095), 0.066, t, 'Head', sc=(1.0, 0.95, 0.62)),
                 ball(k, N, (0, hd.front - 0.108, k.EY + 0.09), 0.02, a, 'Head', sc=(1.2, 0.7, 0.8)),
                 [ball(k, N, (s * 0.05, hd.front - 0.02, k.EY + 0.135), 0.015, a, 'Head') for s in (1, -1)],
                 [ball(k, N, (s * hd.rx * 0.8, hd.cy + 0.0, k.T - 0.01), 0.048, t, 'Head', sc=(0.8, 0.45, 1.1)) for s in (1, -1)],
                 [spike(k, (s * 0.04, hd.front - 0.088, k.EY + 0.07), (0, 0.12, -1), 0.055, 0.012, t, 'Head') for s in (1, -1)]]
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=2, w=0.12, d=0.112, h=0.1, step=0.055, drop=0.02, grow=0.05, arm=0.4)
        c = shoulder(k, s, 0.05, 0.075)
        bone = 'upperarm_' + side(s)
        face = [ball(k, N, c, 0.085, t, bone, sc=(0.95, 0.95, 0.75)),
                ball(k, N, c + Vector((s * 0.062, 0, -0.012)), 0.045, t, bone, sc=(1.0, 0.8, 0.7)),       # the muzzle
                ball(k, N, c + Vector((s * 0.1, 0, -0.005)), 0.016, a, bone),                              # the nose
                [ball(k, N, c + Vector((s * 0.01, e * 0.06, 0.055)), 0.026, t, bone, sc=(0.7, 1, 1)) for e in (1, -1)],   # the ears
                [ball(k, N, c + Vector((s * 0.058, e * 0.036, 0.03)), 0.012, a, bone) for e in (1, -1)],                  # the eyes
                [plume(k, c + Vector((-s * 0.01, math.sin(i * 0.7 - 2.1) * 0.07, math.cos(i * 0.7 - 2.1) * 0.055)), (-s * 0.55, math.sin(i * 0.7 - 2.1), math.cos(i * 0.7 - 2.1)), 0.11, 0.03, a, bone, flat=0.018) for i in range(7)]]
        S['shoulders'] += on_shoulder(face, s, 0.4)
    S['legs'] = [legs_shell(k, A, 'protector', lambda p, r: 0.019 + (0.003 * abs(math.sin(p.z * 60)) if r == 'Thighs' else 0.0), smooth=5),
                 limb_ring(k, k.CA + 0.085, 0.011, t, pad=0.028, bones=('thigh_l', 'thigh_r')),
                 leg_ring(k, N, k.CA - 0.085, 0.011, t, pad=0.028)]
    for s in (1, -1):
        kn = knee(k, s, 0.026)
        S['legs'] += [ball(k, N, kn, 0.055, t, 'calf_' + side(s), sc=(1, 0.55, 1)),
                      [ball(k, N, kn + Vector((e * 0.035, 0.0, 0.045)), 0.018, t, 'calf_' + side(s)) for e in (1, -1)]]
    S['hands'] = [hands_shell(k, A, 'protector', lambda p, r: 0.005 if r == 'Hands' else 0.018),
                  arm_ring(k, N, k.LA + 0.035, 0.014, t, pad=0.026, bones=('lowerarm_l', 'lowerarm_r')),
                  arm_ring(k, N, k.HA - 0.04, 0.012, t, pad=0.02, bones=('lowerarm_l', 'lowerarm_r')),
                  [cuff(k, s, [a, a], k.LA + 0.1, k.LA + 0.0, 0.058, 0.088, 'lowerarm_' + side(s)) for s in (1, -1)]]
    for s in (1, -1):
        hb = k.b['hand_l']
        for i in range(3):
            S['hands'].append(spike(k, (s * (hb.x + 0.025), hb.y - 0.03 + i * 0.03, hb.z + 0.02), (s * 1.0, 0, 0.25), 0.06, 0.011, t, 'hand_' + side(s)))
    S['feet'] = [feet_shell(k, A, 'protector', lambda p, r: 0.012 if r == 'Feet' else 0.024, top=k.CA - 0.08),
                 [boot_cuff(k, s, [a, a], k.CA - 0.16, k.CA - 0.07, 0.03, 0.075) for s in (1, -1)],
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
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + (0.03 + 0.085 * smoothstep(k.Sx, k.HA - 0.04, abs(p.x))) * (1.0 if p.z > k.Wst and abs(p.x) > k.Sx else 0.0), trim=3, smooth=6),
                  hang(k, [m, t], k.P + 0.06, k.FO + 0.03, 0.2, 0.37, split=False, band=0.12, stiff=0.9),
                  belt(k, t, k.P + 0.085, 0.026, 0.05),
                  capelet(k, [t, t], 0.26, 0.12, y_scale=0.72, rows=5),
                  pearls(k, N, a, k.Nc - 0.06, n=22, r=0.017, pad=0.115, drop=0.0),
                  # the mantle: it trails on the ground behind
                  cape(k, a, k.Nc - 0.03, k.FO + 0.02, 0.24, out=0.1, trail=0.2, flare=0.75),
                  stole, gems]
    front = []
    for i in range(5):
        b = (i - 2) * 0.42
        hgt = 0.075 - abs(i - 2) * 0.014
        c = Vector((math.sin(b) * (hd.rx + 0.032), hd.cy - math.cos(b) * (hd.ry + 0.034), k.EY + 0.055 + hgt / 2))
        front.append(plaque(k, c, 0.05, hgt, 0.012, t, 'Head', rot=(0, 0, -b)))
        front.append(ball(k, N, c + Vector((math.sin(b) * 0.008, -math.cos(b) * 0.008, 0.0)), 0.013, a, 'Head'))
    pend = []
    for s in (1, -1):
        for i in range(6):
            pend.append(ball(k, N, (s * (hd.ear + 0.04), hd.cy - 0.01, k.EY + 0.02 - i * 0.034), 0.013 if i < 5 else 0.022, a if i % 2 else t, 'Head'))
    # the closed crown: a purple dome under two gold arches, a jewel and a cross on top
    zc_ = k.EY + 0.07
    hc = k.T - zc_ + 0.06
    arches = []
    for ax_ in (0, 1):
        for j in range(8):
            a0, a1 = math.pi * j / 8, math.pi * (j + 1) / 8
            pa = [Vector((-math.cos(q) * (hd.rx + 0.03) if ax_ == 0 else 0.0, hd.cy + (-math.cos(q) * (hd.ry + 0.03) if ax_ else 0.0), zc_ + math.sin(q) * (hc + 0.012))) for q in (a0, a1)]
            arches.append(strip(k, pa[0], pa[1], 0.03, 0.012, t, 'Head', wd=(0, 1, 0) if ax_ == 0 else (1, 0, 0)))
    topz = zc_ + hc + 0.012
    S['head'] = [helm(k, A, 0.045, -0.3, 0.026, smooth=10),
                 dome(k, N, zc_, hd.cy, hd.rx + 0.022, hd.ry + 0.022, hc, m),
                 arches,
                 ball(k, N, (0, hd.cy, topz + 0.02), 0.03, a, 'Head'),
                 strip(k, (0, hd.cy, topz + 0.04), (0, hd.cy, topz + 0.13), 0.022, 0.012, t, 'Head'),
                 strip(k, (-0.035, hd.cy, topz + 0.095), (0.035, hd.cy, topz + 0.095), 0.022, 0.012, t, 'Head', wd=(0, 0, 1)),
                 head_band(k, N, k.EY + 0.055, 0.022, t, pad=0.036), front, pend]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.025, 0.075)
        bone = 'clavicle_' + side(s)
        board = [prim(k, N, 'cube', c + Vector((s * 0.02, 0, 0)), t, bone, scale=(0.12, 0.095, 0.014)),
                 prim(k, N, 'cube', c + Vector((s * 0.02, 0, 0.014)), m, bone, scale=(0.1, 0.078, 0.009)),
                 prim(k, N, 'cube', c + Vector((s * 0.0, 0, 0.03)), t, bone, scale=(0.07, 0.06, 0.01)),
                 ball(k, N, c + Vector((0, 0, 0.045)), 0.03, a, bone, sc=(1, 1, 0.6))]
        fringe = [seg(k, N, c + Vector((s * 0.135, y, -0.008)), c + Vector((s * 0.15, y, -0.11)), 0.011, 0.006, t, bone, 6) for y in (-0.08, -0.048, -0.016, 0.016, 0.048, 0.08)]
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
    sun = chest_pt(k, zc + 0.03, 0.085)
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.026 + flutes(p, 7, 0.018), trim=0, smooth=7, subdiv=1), gorget(k, t, 0.018, 0.03),
                  high_collar(k, N, [m, t], k.Nc - 0.03, 0.12, pad=0.045, amax=1.9, spread=0.5, lean=0.03, corner=0.5),
                  disc(k, N, sun, 0.05, 0.008, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=24),
                  ball(k, N, sun + Vector((0, -0.006, 0)), 0.03, a, 'spine_03', sc=(1, 0.55, 1)),
                  round_fan(k, sun, 12, 0.045, 0.06, 0.012, [t], 'spine_03', kind='plume', flat=0.005),
                  belt(k, t, k.P + 0.075, 0.02, 0.05),
                  breast(k, [m, t], k.Nc - 0.085, k.S3 - 0.1, half=1.18, bulge=0.03, ridge=0.014, pad=0.03, nu=14),
                  breast(k, [m, t], k.S3 - 0.085, k.Wst - 0.0, half=0.95, bulge=0.016, lame=3, vee=0.08, pad=0.034),
                  breast(k, [m, t], k.Nc - 0.07, k.Wst + 0.05, half=1.05, bulge=0.02, back=True),
                  hang(k, [a, t], k.P + 0.03, k.TH - 0.16, 0.2, 0.25, split=True, band=0.025),
                  cape(k, a, k.Nc - 0.02, k.CA - 0.08, 0.21, out=0.085, trail=0.08, flare=0.65)]
    # six sharp tassets, like rays, round the hips
    zb = k.P + 0.055
    for s in (1, -1):
        S['chest'] += [tasset(k, [m, t], s * 0.16, s * 0.98, zb, 0.3, pad=0.055, flare=0.1, point=0.13, taper=0.35),
                       tasset(k, [m, t], s * 1.02, s * 2.1, zb, 0.36, pad=0.055, flare=0.13, point=0.15, taper=0.35),
                       tasset(k, [m, t], s * 2.14, s * 3.0, zb, 0.3, pad=0.055, flare=0.1, point=0.13, taper=0.35)]
    back = Vector((0, hd.back + 0.045, k.EY + 0.05))
    S['head'] = [helm(k, A, 0.03, -0.2, 0.034, smooth=10),
                 round_fan(k, back, 11, 0.06, 0.3, 0.017, [t], 'Head', kind='spike', start=-1.45, sweep=2.9, tilt=0.22),
                 [plume(k, (s * (hd.ear + 0.03), hd.cy + 0.0, k.EY + 0.04 + i * 0.012), (s * (0.35 + i * 0.1), 0.9 - i * 0.12, 0.25 + i * 0.4), 0.3 - i * 0.045, 0.03, t, 'Head', flat=0.007, twist=s * 1.2) for s in (1, -1) for i in range(3)],
                 torus(k, N, back, 0.07, 0.012, t, 'Head', rot=(math.pi / 2, 0, 0)),
                 head_band(k, N, k.EY + 0.045, 0.014, t, pad=0.04),
                 ball(k, N, (0, hd.front - 0.045, k.EY + 0.06), 0.024, a, 'Head', sc=(1, 0.6, 1)),
                 # the comb from brow to crown
                 seg(k, N, (0, hd.front - 0.03, k.EY + 0.07), (0, hd.cy, k.T + 0.045), 0.014, 0.01, t, 'Head', 8),
                 seg(k, N, (0, hd.cy, k.T + 0.045), (0, hd.back - 0.0, k.EY + 0.1), 0.01, 0.014, t, 'Head', 8)]
    S['shoulders'] = []
    for s in (1, -1):
        c = shoulder(k, s, 0.0, 0.03)
        bone = 'upperarm_' + side(s)
        # winged: each plate sweeps up and out into a point
        S['shoulders'] += pauldron(k, s, [m, t], n=3, w=0.125, d=0.118, h=0.108, step=0.055, drop=0.012, grow=0.09, up=0.085, tip=0.085, arm=0.38)
        ray = []
        for i in range(5):
            b = math.radians(-56 + i * 28)
            d = Vector((s * (0.25 + 0.2 * math.cos(b)), math.sin(b) * 0.8, 0.9 * math.cos(b)))
            ray.append(spike(k, c + d.normalized() * 0.085, d, 0.17 - abs(i - 2) * 0.03, 0.02, t, bone))
        S['shoulders'] += on_shoulder([ball(k, N, c + Vector((s * 0.045, -0.085, 0.045)), 0.026, a, bone)] + ray, s, 0.38)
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
                 leg_ring(k, N, k.FO + 0.09, 0.012, t, pad=0.034),
                 [boot_cuff(k, s, [m, t], k.CA - 0.1, k.CA - 0.02, 0.035, 0.07, peak=0.09) for s in (1, -1)]]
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
    gem = chest_pt(k, k.S3 - 0.06, 0.04)
    by = back_y(k, k.S3 + 0.1)
    S['chest'] = [chest_shell(k, A, 'protector', lambda p, r: 0.022, trim=0, smooth=6),
                  collar, skirt,
                  breast(k, [m, t], k.Nc - 0.2, k.Wst + 0.03, half=1.05, bulge=0.02, vee=0.06, pad=0.028),
                  # two wings from the shoulder blades, and three long tail feathers
                  [wing(k, s, (s * 0.075, by + 0.03, k.S3 + 0.13), [a, t, a], n=8, L=0.56, w=0.062, a0=72, a1=-52, back=0.5) for s in (1, -1)],
                  [ball(k, N, (s * 0.075, by + 0.035, k.S3 + 0.13), 0.04, t, 'spine_03', sc=(1, 0.6, 1)) for s in (1, -1)],
                  [plume(k, back_pt(k, k.P + 0.05, 0.035), (dx_, 0.42, -1), 0.62 - abs(dx_) * 0.5, 0.062, a if dx_ else t, 'pelvis', flat=0.009) for dx_ in (-0.22, 0.0, 0.22)],
                  ball(k, N, gem + Vector((0, -0.03, 0)), 0.03, a, 'spine_03', sc=(1, 0.55, 1.2)),
                  torus(k, N, gem + Vector((0, -0.03, 0)), 1.0, 0.007, t, 'spine_03', rot=(math.pi / 2, 0, 0), sx=0.034, sy=0.04),
                  belt(k, t, k.P + 0.07, 0.018, 0.035),
                  hang(k, [m, t], k.P + 0.03, k.TH - 0.08, 0.19, 0.23, split=True, band=0.02)]
    wings = []
    for s in (1, -1):
        root = Vector((s * (hd.ear + 0.03), hd.cy + 0.01, k.EY + 0.04))
        for i in range(6):
            d = Vector((s * (0.3 + i * 0.06), 1.0 - i * 0.1, 0.1 + i * 0.3))
            wings.append(plume(k, root + Vector((0, 0, i * 0.012)), d, 0.38 - i * 0.04, 0.032, t if i % 2 == 0 else a, 'Head', flat=0.006, twist=s * 1.2))
    S['head'] = [helm(k, A, 0.05, -0.3, 0.02, smooth=8), wings,
                 head_band(k, N, k.EY + 0.06, 0.011, t, pad=0.027),
                 ball(k, N, (0, hd.front - 0.03, k.EY + 0.06), 0.018, a, 'Head', sc=(0.8, 0.6, 1.3))]
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=1, w=0.13, d=0.105, h=0.095, arm=0.4)
        c = shoulder(k, s, 0.0, 0.1)
        bone = 'upperarm_' + side(s)
        fl = []
        for row in range(3):
            for j in range(3):
                y = (j - 1) * 0.07
                base = c + Vector((s * row * 0.04, y, -row * 0.014 - abs(j - 1) * 0.03))
                d = Vector((s * 1.0, (j - 1) * 0.35, 0.3 - row * 0.22))
                fl.append(plume(k, base, d, 0.22 - row * 0.02, 0.055, (a, t, a)[row], bone, flat=0.008, twist=math.pi / 2))
        S['shoulders'] += on_shoulder(fl, s, 0.4)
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
    S['chest'] = [chest_shell(k, A, 'garment', lambda p, r: 0.02 + 0.15 * smoothstep(k.LA - 0.1, k.HA - 0.02, abs(p.x)) ** 1.5 * (1.0 if p.z > k.Wst else 0.0), trim=2, smooth=6),
                  high_collar(k, N, [m, t], k.Nc - 0.035, 0.19, pad=0.05, amax=1.6, spread=0.5, lean=0.06, corner=0.6),
                  hang(k, [m, t], k.P + 0.05, k.FO + 0.03, 0.21, 0.38, split=False, band=0.05),
                  # the overskirt: eight tongues of flame
                  [tasset(k, [a, t], (i + 0.5) * math.pi / 4 - 0.37, (i + 0.5) * math.pi / 4 + 0.37, k.P + 0.055, 0.46 + 0.12 * (i % 2),
                          pad=0.08, flare=0.17, point=0.17, taper=0.55, thick=0.01, nv=8) for i in range(8)],
                  torus(k, N, halo, 0.25, 0.014, t, 'spine_03', rot=(math.pi / 2, 0, 0)),
                  torus(k, N, halo, 0.19, 0.007, a, 'spine_03', rot=(math.pi / 2, 0, 0)),
                  round_fan(k, halo, 14, 0.255, 0.14, 0.015, [t, a], 'spine_03', kind='spike', start=-1.85, sweep=3.7),
                  strip(k, back_pt(k, k.S3 + 0.08, 0.03), halo + Vector((0, 0, -0.24)), 0.03, 0.012, t, 'spine_03'),
                  belt(k, t, k.P + 0.085, 0.034, 0.06),
                  ball(k, N, chest_pt(k, k.P + 0.085, 0.085), 0.036, a, 'spine_01', sc=(1, 0.5, 1)),
                  round_fan(k, chest_pt(k, k.P + 0.085, 0.082), 8, 0.034, 0.04, 0.01, [t], 'spine_01', kind='plume', flat=0.004)]
    crown = []
    for i in range(9):
        b = (i - 4) * 0.3
        hgt = 0.24 - abs(i - 4) * 0.04
        base = Vector((math.sin(b) * (hd.rx + 0.03), hd.cy - math.cos(b) * (hd.ry + 0.03), k.EY + 0.065))
        crown.append(plume(k, base, (math.sin(b) * 0.3, -math.cos(b) * 0.1, 1), hgt, 0.028, t if i % 2 == 0 else a, 'Head', flat=0.008, twist=-b))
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
