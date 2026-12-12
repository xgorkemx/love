"""Dunhuang's armour (category armor): three sets of iron, bronze and blued steel.

Original designs after Tang-era sources (tomb guardian figures, the Dunhuang
murals of armoured guardians, excavated lamellae), not after any game:

    band 1 (Lv 2)
        Frontier Lamellar   iron, bronze, brown leather: a quilted leather coat under
                            a front and a back panel of iron lamellae laced with
                            leather, hung from shoulder straps (the "two-panel"
                            liangdang), a short lamellar skirt, a bowl helmet with
                            riveted bands, a knob and a lamellar curtain, small
                            shoulder caps, splinted bracers, wrapped boots
    band 2 (Lv 12)
        Bronze Scale        aged bronze, dark teal lacquer, deep teal cloth: a coat
                            of bronze lames laced with lacquer down to the knee over
                            a cloth robe, a lacquer neck guard on the shoulders, a
                            cord down the chest knotted round the ribs, layered
                            shoulder sleeves, a belt of plaques, a helmet with
                            upturned ear flaps and a tassel, flared vambraces
    band 3 (Lv 22)
        Bright Mirror       blued steel, old gold, crimson silk: the general's
                            "bright light" (mingguang) armour: two small round
                            mirrors high on a chest of lamellae, a cross of crimson
                            cords, beasts' heads on the shoulders with the sleeves
                            coming out of their jaws, a beast mask at the belt, a
                            crimson apron and streamers, a helmet with small
                            phoenix wings and a spike in a silk tassel, lotus knees,
                            upturned boot toes

Every function returns {slot: pieces}; east_armour.py joins each slot into the
mesh A_armor<band>_<slot> with the materials AM_main / AM_trim / AM_accent and
injects the helpers of city_armour.py and build_characters.py here (the round
pieces below override theirs with fewer faces, for this module only).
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


def lace_grid(objs, mat, nu, nv, per, frac=1, cols=0, stagger=True):
    """Lacing on a sheet made by surf() (nu x nv cells, rows of plates `per`
    cells high): the last `frac` cell rows of every row of plates and, every
    `cols` cells, a seam between plates (staggered row by row) take `mat`.
    The border keeps the trim."""
    for o in flat(objs):
        me = o.data
        if mat.name not in [m_.name for m_ in me.materials if m_]:
            me.materials.append(mat)
        idx = [m_.name if m_ else '' for m_ in me.materials].index(mat.name)
        n = nu * nv
        for pg in me.polygons:
            if pg.index >= 2 * n or pg.material_index != 0:
                continue
            f = pg.index % n
            j, i = f // nu, f % nu
            row = j // per
            hit = (j % per) >= per - frac
            if cols and not hit:
                hit = (i + (row * cols // 2 if stagger else 0)) % cols == 0
            if hit:
                pg.material_index = idx
    return objs


def leaf(k, base, d, L, w, mat, bone, flat=0.006, twist=0.0):
    """A plume of few faces (a tassel thread, a petal, a flame)."""
    from mathutils import Euler
    d = Vector(d).normalized()
    e = Euler(track(d))
    e.rotate_axis('Z', twist)
    return prim(k, N, 'uv_sphere', Vector(base) + d * (L / 2), mat, bone, rot=tuple(e), scale=(w, flat, L / 2), segments=8, ring_count=5)


def hoop(k, c, sx, sy, r, mat, bone, rot=(0, 0, 0)):
    """An elliptic ring of few faces."""
    m_ = (sx + sy) / 2
    return prim(k, N, 'torus', c, mat, bone, rot=rot, scale=(sx, sy, m_), major_radius=1.0, minor_radius=r / m_, major_segments=24, minor_segments=6)


def limb_hoops(k, axis, at_, r, mat, pad, bones):
    """A hoop round each arm (axis 'x', at |x|) or each leg (axis 'z', at height z)."""
    out = []
    for s, bone in zip((1, -1), bones):
        bw, ps = 0.01, []
        while not ps:
            if axis == 'x':
                ps = [p for p in _pts(k) if abs(p.x - s * at_) < bw and p.z > k.Wst]
            else:
                ps = [p for p in _pts(k) if abs(p.z - at_) < bw and s * p.x > 0.01]
            bw *= 1.6
        lo = [min(getattr(p, a) for p in ps) for a in 'xyz']
        hi = [max(getattr(p, a) for p in ps) for a in 'xyz']
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        if axis == 'x':
            c[0] = s * at_
            o = hoop(k, c, (hi[2] - lo[2]) / 2 + pad, (hi[1] - lo[1]) / 2 + pad, r, mat, bone, rot=(0, math.pi / 2, 0))
        else:
            c[2] = at_
            o = hoop(k, c, (hi[0] - lo[0]) / 2 + pad, (hi[1] - lo[1]) / 2 + pad, r, mat, bone)
        out.append(o)
    return out


def uv_box(S, scale=1.6):
    """Faces without a usable UV (pieces built without UVs: sheets, plates,
    strips; collapsed rims of the cloth skirt) get a box projection, so the
    grain textures run over them as over the shells. Loose vertices go, and
    no vertex keeps more than four bones."""
    import bmesh
    for objs in S.values():
        for o in flat(objs):
            me = o.data
            bm = bmesh.new()
            bm.from_mesh(me)
            loose = [v for v in bm.verts if not v.link_faces]
            if loose:
                bmesh.ops.delete(bm, geom=loose, context='VERTS')
                bm.to_mesh(me)
            bm.free()
            # at most four bones per vertex (the body's own weights and the decimation give five or six)
            for v in me.vertices:
                if len(v.groups) > 4:
                    gs = sorted(v.groups, key=lambda g_: -g_.weight)
                    drop_ = [g_.group for g_ in gs[4:]]
                    tot = sum(g_.weight for g_ in gs[:4]) or 1.0
                    for g_ in gs[:4]:
                        g_.weight /= tot
                    for gi in drop_:
                        o.vertex_groups[gi].remove([v.index])
            while len(me.uv_layers) > 1:
                me.uv_layers.remove(me.uv_layers[-1])
            fresh = not me.uv_layers
            uv = me.uv_layers.new(name='UVMap') if fresh else me.uv_layers[0]
            uv.name = 'UVMap'
            for pg in me.polygons:
                li = list(pg.loop_indices)
                if not fresh:
                    p0 = uv.data[li[0]].uv
                    area = 0.0
                    for a_, b_ in zip(li[1:-1], li[2:]):
                        e1, e2 = uv.data[a_].uv - p0, uv.data[b_].uv - p0
                        area += abs(e1.x * e2.y - e1.y * e2.x)
                    if area > 1e-9:
                        continue
                nx, ny, nz = (abs(c) for c in pg.normal)
                for l_ in li:
                    co = me.vertices[me.loops[l_].vertex_index].co
                    if nz >= nx and nz >= ny:
                        uv.data[l_].uv = (co.x * scale, co.y * scale)
                    elif nx >= ny:
                        uv.data[l_].uv = (co.y * scale, co.z * scale)
                    else:
                        uv.data[l_].uv = (co.x * scale, co.z * scale)
    return S


# lighter versions of the shared round pieces (same signatures): fewer faces
def ball(k, name, c, r, mat, bone, sc=(1, 1, 1), rot=(0, 0, 0)):
    big = r * max(sc) >= 0.035
    return prim(k, name, 'uv_sphere', c, mat, bone, rot=rot, scale=(r * sc[0], r * sc[1], r * sc[2]), segments=12 if big else 8, ring_count=7 if big else 5)


def ring_at(k, z, minor, mat, bone, pad):
    rx, ry, cy = at(k, z, pad)
    return hoop(k, (0, cy, z), rx, ry, minor, mat, bone)


def belt(k, mat, z=None, minor=0.018, pad=0.04, bone='spine_01'):
    return ring_at(k, k.P + 0.075 if z is None else z, minor, mat, bone, pad)


def body_ring(k, name, z, minor, mat, bone, pad=0.03):
    return ring_at(k, z, minor, mat, bone, pad)


def head_band(k, name, z, minor, mat, pad=0.02, rot=(0, 0, 0)):
    rx, ry, cy = at(k, min(z, k.T - 0.02), pad)
    return hoop(k, (0, cy, z), rx, ry, minor, mat, 'Head')


def gorget(k, mat, minor=0.02, pad=0.03, dz=0.0, bone='neck_01'):
    z = k.Nc + 0.022 + dz
    rx, ry, cy = slice_r(k, z, 0.012, 0.11)
    return hoop(k, (0, cy, z), rx + pad, ry + pad, minor, mat, bone)


def thin(o, ratio=0.5):
    """Fewer faces for a piece of fixed resolution (the cloth skirt under the plates)."""
    d = o.modifiers.new('d', 'DECIMATE')
    d.ratio = ratio
    bpy.context.view_layer.objects.active = o
    for m_ in list(o.modifiers):
        if m_.type == 'ARMATURE':
            o.modifiers.remove(m_)
    bpy.ops.object.modifier_apply(modifier='d')
    o.modifiers.new('Armature', 'ARMATURE').object = o.parent
    return o


def brow(k, pts, mat, out=0.04):
    """A plate on the helmet's brow: outline points (x, height above the eyes)."""
    return fin(k, [(x, front_y(k, min(k.EY + z, k.T - 0.03), x, 0.03) - out, k.EY + z) for x, z in pts], mat, 'Head', thick=0.01)


def foot_box(k, s):
    """The extent of one foot below the ankle: x min/max, toe y, heel y, sole z."""
    ps = [p for p in _pts(k) if p.z < k.FO + 0.0 and s * p.x > 0.02]
    return (min(p.x for p in ps), max(p.x for p in ps), min(p.y for p in ps), max(p.y for p in ps), min(p.z for p in ps))


def boot(k, A, top, off_leg, mats=None, cap=None, sole=None, upturn=0.0, smooth=14):
    """Footwear: a boot shell washed smooth over the toes, a rounded toe cap,
    a sole standing out round the foot; `upturn` raises the toe into a curl."""
    mats = mats or [A['main'], A['trim']]
    o = [shell(k, A, lambda c, r: r == 'Feet' or (r == 'Calves' and c.z < top), lambda p, r: 0.016 + 0.01 * smoothstep(k.FO - 0.02, k.FO - 0.07, p.z) if r == 'Feet' else off_leg(p) + 0.01,
               1, smooth, Z(top), mats)]
    thin(o[0], 0.6)
    for s in (1, -1):
        x0, x1, ty, hy, zs = foot_box(k, s)
        cx, w = (x0 + x1) / 2, (x1 - x0) / 2
        fb, bb = 'foot_' + side(s), 'ball_' + side(s)
        L = hy - ty
        o.append(soft(prim(k, N, 'cube', (cx, (ty + hy) / 2 + 0.004, zs + 0.005), sole or A['trim'], fb, scale=(w + 0.008, L / 2 + 0.004, 0.009)), {fb: 0.6, bb: 0.4}))
        o.append(soft(ball(k, N, (cx, ty + 0.06, zs + 0.036), 1.0, cap or mats[0], bb, sc=(w + 0.02, 0.078, 0.042)), {bb: 0.8, fb: 0.2}))
        if upturn:
            t_, _ = bent(k, N, (cx, ty + 0.0, zs + 0.035), (0, -1, 0.5), [(0.03, 0.024, 0.018, -0.6, 0), (0.035, 0.018, 0.006, -0.8, 0)], cap or mats[0], bb, 10)
            o.append(t_)
    return o


def toe_y(k, s):
    fx = k.b['foot_l'].x * s
    return min(p.y for p in _pts(k) if p.z < k.FO - 0.02 and abs(p.x - fx) < 0.04)


def beast(k, s, mats):
    """A beast's head on the shoulder, looking out along the arm; the arm and
    the sleeve of plates come out of its open jaws (a ring round the arm)."""
    t, a, g = mats
    bone = 'upperarm_' + side(s)
    u = k.b['upperarm_l']
    B = Vector((s * (k.UA + 0.06), u.y, u.z + 0.072))
    o = [ball(k, N, B, 0.074, t, bone, sc=(1.15, 1.0, 0.78)),                                       # the skull
         ball(k, N, B + Vector((s * 0.08, 0, -0.012)), 0.05, t, bone, sc=(1.25, 0.95, 0.55)),        # the upper jaw over the arm
         ball(k, N, B + Vector((s * 0.14, 0, -0.008)), 0.02, a, bone, sc=(0.8, 1.4, 0.8)),           # the nose
         [ball(k, N, B + Vector((s * 0.05, e * 0.052, 0.03)), 0.014, a, bone) for e in (1, -1)],     # the eyes
         [ball(k, N, B + Vector((s * 0.04, e * 0.05, 0.048)), 0.026, g, bone, sc=(1.3, 0.5, 0.45)) for e in (1, -1)],  # the brows
         [spike(k, B + Vector((s * 0.12, e * 0.03, -0.03)), (s * 0.15, 0, -1), 0.032, 0.008, t, bone) for e in (1, -1)]]  # the fangs
    # horns curving back over the shoulder
    for e in (1, -1):
        h, _ = bent(k, N, B + Vector((s * 0.0, e * 0.045, 0.045)), (-s * 0.5, e * 0.3, 0.8),
                    [(0.05, 0.014, 0.01, 0, -s * 0.5), (0.045, 0.01, 0.003, 0, 0)], g, bone, 8)
        o.append(h)
    # the lower jaw: a ring round the arm
    ps = [p for p in _pts(k) if abs(p.x - s * (k.UA + 0.13)) < 0.012 and p.z > k.Wst]
    cy = (max(p.y for p in ps) + min(p.y for p in ps)) / 2
    cz = (max(p.z for p in ps) + min(p.z for p in ps)) / 2
    ry = (max(p.y for p in ps) - min(p.y for p in ps)) / 2 + 0.03
    rz = (max(p.z for p in ps) - min(p.z for p in ps)) / 2 + 0.03
    o.append(hoop(k, (s * (k.UA + 0.13), cy, cz), rz, ry, 0.016, g, bone, rot=(0, math.pi / 2, 0)))
    # a mane of flames behind the head
    for i in range(5):
        b = -1.0 + i * 0.5
        o.append(leaf(k, B + Vector((-s * 0.035, math.sin(b) * 0.035, 0.01 + math.cos(b) * 0.025)), (-s * 0.6, math.sin(b) * 0.9, 0.6 + 0.4 * math.cos(b)),
                      0.1 + 0.02 * math.cos(b), 0.026, a if i % 2 else t, bone, flat=0.01, twist=math.pi / 2))
    return on_shoulder(o, s, 0.6)


# ================================================================== band 1
def armor1(k, A):
    """Frontier Lamellar: a quilted leather coat under two panels of iron
    lamellae hung from shoulder straps, a short lamellar skirt, a bowl helmet."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.075
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.022 + quilt(p), trim=1, smooth=8, mats=[a, t]),
                  # the two panels: iron lamellae in six rows, laced with leather
                  lace_grid([breast(k, [m, t], k.Nc - 0.07, k.Wst + 0.04, half=1.02, bulge=0.016, lame=6, pad=0.032, nu=20, nv=24),
                             breast(k, [m, t], k.Nc - 0.06, k.Wst + 0.04, half=1.0, bulge=0.012, lame=6, pad=0.032, nu=20, nv=24, back=True)],
                            a, 20, 24, 4, frac=1, cols=5),
                  [strap_over(k, s, k.Nc - 0.075, k.Nc - 0.07, 0.04, a, x=0.095, out=0.05) for s in (1, -1)],
                  [ball(k, N, chest_pt(k, k.Nc - 0.075, 0.058, s * 0.095), 0.011, t, 'spine_03') for s in (1, -1)],
                  # the padded collar, the belt and its buckle
                  gorget(k, a, 0.022, 0.03),
                  belt(k, a, zb, 0.022, 0.06),
                  box(k, N, chest_pt(k, zb, 0.075), (0.03, 0.01, 0.026), t, 'spine_01')]
    # the skirt: four lamellar flaps, parted at the front and the hips
    for s in (1, -1):
        S['chest'] += lace_grid([tasset(k, [m, t], s * 0.03, s * 1.6, zb - 0.012, 0.25, lame=3, pad=0.07, flare=0.07, point=0.0, nu=10, nv=12),
                                 tasset(k, [m, t], s * 1.5, s * 3.13, zb - 0.012, 0.25, lame=3, pad=0.058, flare=0.07, point=0.0, nu=10, nv=12)],
                                a, 10, 12, 4, frac=1, cols=4)
    # the helmet: a bowl of four plates under riveted bands, a knob, a lamellar curtain
    rx0, ry0, cy0 = at(k, k.EY + 0.055, 0.036)
    zt = k.T + 0.036
    bands = []
    for b in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        ps = [Vector((math.sin(b) * rx0 * math.cos(q), cy0 - math.cos(b) * ry0 * math.cos(q), k.EY + 0.055 + (zt - k.EY - 0.055) * math.sin(q)))
              for q in (0.0, 0.45, 0.9, 1.25)]
        bands += [strip(k, ps[i], ps[i + 1], 0.022, 0.008, t, 'Head', wd=(math.cos(b), math.sin(b), 0)) for i in range(3)]
    top = Vector((0, hd.cy, k.T + 0.03))
    S['head'] = [helm(k, A, 0.035, -0.12, 0.03, smooth=10),
                 head_band(k, N, k.EY + 0.05, 0.012, t, pad=0.04),
                 bands,
                 disc(k, N, top + Vector((0, 0, -0.004)), 0.035, 0.012, t, 'Head', verts=16),
                 seg(k, N, top, top + Vector((0, 0, 0.05)), 0.014, 0.006, m, 'Head', 8),
                 ball(k, N, top + Vector((0, 0, 0.055)), 0.016, t, 'Head'),
                 neck_guard(k, [m, t], drop=0.13, flare=0.05, start=0.32, lame=3, pad=0.04, z0=k.EY - 0.01)]
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=2, w=0.1, d=0.108, h=0.098, step=0.04, drop=0.035, grow=0.04, arm=0.45, nu=10, nv=4)
        S['shoulders'].append(on_shoulder(ball(k, N, shoulder(k, s, 0.0, 0.1), 0.014, t, 'upperarm_' + side(s)), s, 0.45))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.012 if r != 'Thighs' else 0.02 + quilt(p, 0.06, 0.005), smooth=6, mats=[a, t])]
    for s in (1, -1):
        kn = knee(k, s, 0.026)
        S['legs'].append(ball(k, N, kn, 0.05, m, 'calf_' + side(s), sc=(1, 0.5, 1.1)))
    S['hands'] = [thin(hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.018, mats=[a, t]), 0.55),
                  limb_hoops(k, 'x', k.HA - 0.04, 0.009, t, 0.02, ('lowerarm_l', 'lowerarm_r')),
                  limb_hoops(k, 'x', k.LA + 0.05, 0.009, t, 0.022, ('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        # iron splints laced over the leather bracer
        for d in (-0.024, 0.0, 0.024):
            S['hands'].append(strip(k, forearm(k, s, 0.2, up=0.036, front=d), forearm(k, s, 0.78, up=0.03, front=d), 0.018, 0.008, m, 'lowerarm_' + side(s), wd=(0, 1, 0)))
    S['feet'] = [boot(k, A, k.CA - 0.05, lambda p: 0.026 + 0.004 * abs(math.sin(p.z * 70)), mats=[a, t], cap=a, sole=m),
                 limb_hoops(k, 'z', k.CA - 0.08, 0.01, t, 0.044, ('calf_l', 'calf_r')),
                 limb_hoops(k, 'z', k.FO + 0.075, 0.012, t, 0.046, ('calf_l', 'calf_r'))]
    return uv_box(S)


# ================================================================== band 2
def armor2(k, A):
    """Bronze Scale: a scale coat to the knee over a cloth robe, a lacquered
    neck guard, layered sleeves on the shoulders, a helmet with upturned flaps."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.08
    zr = k.S3 - 0.06
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.026 + scales(p, 0.016, 0.045, 11), trim=1, smooth=16),
                  # the coat's body: rows of scale before and behind, laced with lacquer
                  lace_grid([breast(k, [m, t], k.Nc - 0.06, k.Wst + 0.03, half=1.48, bulge=0.012, lame=5, pad=0.05, nu=16, nv=15),
                             breast(k, [m, t], k.Nc - 0.05, k.Wst + 0.03, half=1.48, bulge=0.01, lame=5, pad=0.05, nu=16, nv=15, back=True)],
                            t, 16, 15, 3, frac=1),
                  # the cord: down from the collar, knotted, then round the ribs
                  strip(k, chest_pt(k, k.Nc - 0.03, 0.062), chest_pt(k, zr, 0.074), 0.022, 0.01, t, 'spine_03'),
                  body_ring(k, N, zr, 0.012, t, 'spine_03', pad=0.075),
                  ball(k, N, chest_pt(k, zr, 0.088), 0.022, t, 'spine_03', sc=(1.3, 0.7, 0.9)),
                  [strip(k, chest_pt(k, zr, 0.084, s * 0.02), chest_pt(k, zr - 0.09, 0.084, s * 0.05), 0.018, 0.008, t, 'spine_02') for s in (1, -1)],
                  # the belt with square plaques
                  belt(k, t, zb, 0.02, 0.06),
                  [plaque(k, Vector((math.sin(b) * (at(k, zb)[0] + 0.088), at(k, zb)[2] - math.cos(b) * (at(k, zb)[1] + 0.088), zb)), 0.032, 0.036, 0.012, m, 'pelvis', rot=(0, 0, -b))
                   for b in (-1.1, -0.65, -0.22, 0.22, 0.65, 1.1)],
                  hang(k, [a, t], k.P + 0.03, k.CA - 0.12, 0.2, 0.3, split=True, band=0.04, stiff=0.6)]
    # the skirt of scale: five rows of lames to the knee, laced with lacquer
    for s in (1, -1):
        S['chest'] += lace_grid([tasset(k, [m, t], s * 0.08, s * 1.58, zb - 0.012, 0.36, lame=5, pad=0.07, flare=0.09, point=0.0, nu=8, nv=15),
                                 tasset(k, [m, t], s * 1.52, s * 3.08, zb - 0.012, 0.36, lame=5, pad=0.06, flare=0.09, point=0.0, nu=8, nv=15)],
                                t, 8, 15, 3, frac=1)
    # the helmet: a round bowl, ear flaps turned up against its sides, a neck curtain, a tassel
    flaps = []
    for s in (1, -1):
        x0 = s * (hd.rx + 0.056)
        pts = [(x0, hd.cy - 0.005, k.EY - 0.02)]
        for i in range(9):
            q = math.pi * (0.05 + 0.9 * i / 8)
            pts.append((x0 + s * 0.02 * math.sin(q), hd.cy - math.cos(q) * 0.085, k.EY + 0.01 + math.sin(q) * 0.085))
        flaps.append(fin(k, pts, t, 'Head', thick=0.01))
        flaps.append(ball(k, N, (x0 + s * 0.012, hd.cy - 0.005, k.EY + 0.02), 0.014, m, 'Head'))
    top = Vector((0, hd.cy, k.T + 0.025))
    S['head'] = [helm(k, A, 0.03, -0.12, 0.032, smooth=10),
                 head_band(k, N, k.EY + 0.045, 0.014, t, pad=0.042),
                 flaps,
                 neck_guard(k, [t, m], drop=0.12, flare=0.07, start=0.3, lame=2, pad=0.045, z0=k.EY - 0.01),
                 # the brow plate: a point over the nose
                 brow(k, [(0, 0.03), (-0.05, 0.06), (0, 0.1), (0.05, 0.06)], t),
                 seg(k, N, top + Vector((0, 0, -0.02)), top + Vector((0, 0, 0.05)), 0.035, 0.012, t, 'Head', 12),
                 ball(k, N, top + Vector((0, 0, 0.055)), 0.017, m, 'Head'),
                 [leaf(k, top + Vector((0, 0, 0.06)), (math.sin(b) * 0.5, math.cos(b) * 0.5 + 0.2, -0.6), 0.09, 0.016, a, 'Head', flat=0.01) for b in (0, 1.25, 2.5, 3.75, 5.0)]]
    # the shoulders: layered sleeves of scale, and a lacquer neck guard lying on them
    S['shoulders'] = []
    for s in (1, -1):
        S['shoulders'] += pauldron(k, s, [m, t], n=3, w=0.11, d=0.112, h=0.1, step=0.038, drop=0.04, grow=0.05, sq=1.0, arm=0.5, nu=12, nv=4)
    S['shoulders'].append(capelet(k, [t, m], 0.2, 0.07, rows=4, y_scale=0.72, clear=0.05))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.012 + (0.01 * smoothstep(0.1, 0.0, abs(p.z - k.CA)) if r == 'Calves' else (0.014 if r == 'Thighs' else 0.0)), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.03)
        bone = 'calf_' + side(s)
        S['legs'] += [disc(k, N, kn, 0.05, 0.012, t, bone, rot=(math.pi / 2, 0, 0), verts=16),
                      ball(k, N, kn + Vector((0, -0.01, 0)), 0.022, m, bone, sc=(1, 0.5, 1))]
    S['hands'] = [thin(hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.02), 0.55),
                  limb_hoops(k, 'x', k.HA - 0.035, 0.011, t, 0.022, ('lowerarm_l', 'lowerarm_r')),
                  [cuff(k, s, [m, t], k.LA + 0.09, k.LA - 0.005, 0.06, 0.082, 'lowerarm_' + side(s)) for s in (1, -1)]]
    for s in (1, -1):
        S['hands'].append(strip(k, forearm(k, s, 0.25, up=0.04), forearm(k, s, 0.8, up=0.033), 0.03, 0.01, t, 'lowerarm_' + side(s), wd=(0, 1, 0)))
    S['feet'] = [boot(k, A, k.CA - 0.04, lambda p: 0.028, cap=t, sole=a),
                 [boot_cuff(k, s, [m, t], k.CA - 0.12, k.CA - 0.04, 0.03, 0.06, peak=0.05) for s in (1, -1)],
                 limb_hoops(k, 'z', k.FO + 0.09, 0.011, t, 0.048, ('calf_l', 'calf_r'))]
    for s in (1, -1):
        x = s * k.b['calf_l'].x
        S['feet'].append(strip(k, Vector((x, front_y(k, k.CA - 0.13, x, 0.04) - 0.034, k.CA - 0.12)),
                               Vector((x, front_y(k, k.FO + 0.1, x, 0.04) - 0.036, k.FO + 0.1)), 0.03, 0.01, t, 'calf_' + side(s)))
    return uv_box(S)


# ================================================================== band 3
def armor3(k, A):
    """Bright Mirror: the general's armour of two round chest mirrors on a cross
    of cords, beasts on the shoulders, a beast mask at the belly, a crimson
    apron, a phoenix-winged helmet with a tasselled spike."""
    m, t, a = A['main'], A['trim'], A['accent']
    hd = Hd(k)
    S = {}
    zb = k.P + 0.08
    zm = k.S3 + 0.06
    zr = k.S3 - 0.085
    mx = 0.11 * k.w
    mirrors = []
    for s in (1, -1):
        # two small flat mirrors high on the chest, wide apart
        c = chest_pt(k, zm, 0.066, s * mx)
        mirrors += [disc(k, N, c, 0.046, 0.006, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=20),
                    disc(k, N, c + Vector((0, -0.005, 0)), 0.036, 0.004, m, 'spine_03', rot=(math.pi / 2, 0, 0), verts=20),
                    ball(k, N, c + Vector((0, -0.008, 0)), 0.012, t, 'spine_03', sc=(1, 0.5, 1))]
    bc = back_pt(k, zm, 0.05)
    mirrors += [disc(k, N, bc, 0.06, 0.006, t, 'spine_03', rot=(math.pi / 2, 0, 0), verts=20),
                disc(k, N, bc + Vector((0, 0.005, 0)), 0.048, 0.004, m, 'spine_03', rot=(math.pi / 2, 0, 0), verts=20)]
    # the belly mask: a beast face holding the belt in its jaws
    fc = chest_pt(k, zb + 0.005, 0.085)
    mask = [ball(k, N, fc, 0.056, t, 'spine_01', sc=(1.1, 0.5, 0.95)),
            ball(k, N, fc + Vector((0, -0.024, -0.018)), 0.026, t, 'spine_01', sc=(1.3, 0.8, 0.7)),
            [ball(k, N, fc + Vector((e * 0.026, -0.024, 0.018)), 0.011, a, 'spine_01') for e in (1, -1)],
            [spike(k, fc + Vector((e * 0.04, -0.01, 0.035)), (e * 0.7, 0.1, 1), 0.04, 0.01, t, 'spine_01') for e in (1, -1)],
            hoop(k, fc + Vector((0, -0.028, -0.045)), 0.022, 0.022, 0.006, t, 'spine_01', rot=(math.pi / 2, 0, 0))]
    S['chest'] = [chest_shell(k, A, 'armor', lambda p, r: 0.024 + lamellar(p, 0.038, 30, 0.01) if p.z < k.S3 - 0.1 else 0.016, trim=1, smooth=8),
                  # the chest plate behind the mirrors: lamellae laced in crimson
                  lace_grid(breast(k, [m, t], k.Nc - 0.055, k.S3 - 0.08, half=1.2, bulge=0.014, lame=4, pad=0.03, nu=14, nv=12), a, 14, 12, 3, frac=1),
                  breast(k, [m, t], k.Nc - 0.05, k.S3 - 0.06, half=1.1, bulge=0.012, pad=0.03, nv=5, back=True),
                  gorget(k, m, 0.022, 0.034),
                  mirrors,
                  # the cords: down from the collar between the mirrors, knotted, round the ribs
                  strip(k, chest_pt(k, k.Nc - 0.03, 0.05), chest_pt(k, zr, 0.056), 0.02, 0.01, a, 'spine_03'),
                  body_ring(k, N, zr, 0.012, a, 'spine_03', pad=0.036),
                  ball(k, N, chest_pt(k, zr, 0.052), 0.022, a, 'spine_03', sc=(1.4, 0.7, 0.9)),
                  [strip(k, chest_pt(k, zr - 0.01, 0.05, s * 0.02), chest_pt(k, zr - 0.11, 0.052, s * 0.055), 0.02, 0.008, a, 'spine_02') for s in (1, -1)],
                  belt(k, t, zb, 0.024, 0.065), belt(k, a, zb + 0.042, 0.014, 0.042),
                  mask,
                  # the crimson apron before the thighs, and two streamers behind
                  tabard(k, [a, t], zb - 0.03, k.CA + 0.02, 0.16, 0.13, out=0.085, fwd=0.05, tip=0.04),
                  [strip(k, back_pt(k, zb, 0.075) + Vector((s * 0.06, 0, -0.01)), back_pt(k, zb, 0.075) + Vector((s * 0.1, 0.07, -0.52)), 0.06, 0.01, a, 'pelvis') for s in (1, -1)],
                  thin(hang(k, [a, a], k.P + 0.03, k.CA - 0.1, 0.2, 0.3, split=True, band=0.04, stiff=0.6), 0.4)]
    # the skirt: long lamellar panels at the sides and behind, gilt-edged, laced in crimson
    for s in (1, -1):
        S['chest'] += lace_grid([tasset(k, [m, t], s * 0.42, s * 1.78, zb - 0.015, 0.4, lame=5, pad=0.075, flare=0.1, point=0.0, nu=8, nv=15),
                                 tasset(k, [m, t], s * 1.72, s * 3.08, zb - 0.015, 0.4, lame=5, pad=0.064, flare=0.1, point=0.0, nu=8, nv=15)],
                                a, 8, 15, 3, frac=1)
    # the helmet: phoenix wings swept up from the ear flaps, a spike with a tassel
    wings = []
    for s in (1, -1):
        x0 = s * (hd.rx + 0.052)
        root = (x0, hd.cy - 0.03, k.EY - 0.03)
        pts = [root, (x0, hd.cy + 0.06, k.EY - 0.04)]
        for i in range(7):
            q = i / 6
            # the feathered upper edge, sweeping up and back to a point
            pts.append((x0 + s * 0.1 * q, hd.cy + 0.07 + 0.06 * q - 0.012 * (i % 2), k.EY + 0.02 + 0.2 * q ** 1.2 + 0.012 * (i % 2)))
        pts += [(x0 + s * 0.12, hd.cy + 0.1, k.T + 0.11), (x0 + s * 0.07, hd.cy - 0.02, k.EY + 0.13), (x0 + s * 0.02, hd.cy - 0.07, k.EY + 0.04)]
        # kept small (60 %): a helmet's wings, not a crown
        pts = [(x0 + (x - x0) * 0.6, root[1] + (y - root[1]) * 0.75, root[2] + (z - root[2]) * 0.6) for x, y, z in pts]
        wings.append(fin(k, pts, t, 'Head', thick=0.012))
        wings.append(disc(k, N, (x0 + s * 0.014, hd.cy - 0.025, k.EY + 0.0), 0.026, 0.005, t, 'Head', rot=(0, math.pi / 2, 0), verts=14))
        wings.append(ball(k, N, (x0 + s * 0.02, hd.cy - 0.025, k.EY + 0.0), 0.012, a, 'Head'))
    top = Vector((0, hd.cy, k.T + 0.03))
    S['head'] = [helm(k, A, 0.03, -0.12, 0.034, smooth=10),
                 head_band(k, N, k.EY + 0.045, 0.015, t, pad=0.044),
                 wings,
                 neck_guard(k, [m, t], drop=0.13, flare=0.08, start=0.3, lame=3, pad=0.045, z0=k.EY - 0.01),
                 # the brow: a gilt plaque with a jewel
                 brow(k, [(0, 0.035), (-0.055, 0.06), (-0.03, 0.1), (0, 0.125), (0.03, 0.1), (0.055, 0.06)], t),
                 ball(k, N, (0, front_y(k, k.EY + 0.075) - 0.05, k.EY + 0.075), 0.015, a, 'Head', sc=(1, 0.6, 1.2)),
                 # the spike, its cup and the silk tassel round it
                 seg(k, N, top + Vector((0, 0, -0.025)), top + Vector((0, 0, 0.03)), 0.045, 0.02, m, 'Head', 14),
                 ball(k, N, top + Vector((0, 0, 0.04)), 0.022, t, 'Head'),
                 seg(k, N, top + Vector((0, 0, 0.05)), top + Vector((0, 0, 0.17)), 0.009, 0.002, t, 'Head', 8),
                 [leaf(k, top + Vector((0, 0, 0.065)), (math.sin(b) * 0.55, math.cos(b) * 0.55 + 0.25, -0.5), 0.13, 0.02, a, 'Head', flat=0.012) for b in [i * 2 * math.pi / 8 for i in range(8)]]]
    S['shoulders'] = []
    for s in (1, -1):
        # a lamellar sleeve to mid arm, out of a beast's mouth
        S['shoulders'] += pauldron(k, s, [m, t], n=2, w=0.08, d=0.098, h=0.09, step=0.04, drop=0.03, grow=0.06, dx=0.13, dz=-0.035, arm=0.85, nu=10, nv=4)
        S['shoulders'] += beast(k, s, (m, a, t))
    S['legs'] = [legs_shell(k, A, 'armor', lambda p, r: 0.012 + ((0.01 + lamellar(p, 0.04, 22, 0.008)) if r == 'Thighs' else 0.0), smooth=8)]
    for s in (1, -1):
        kn = knee(k, s, 0.032)
        bone = 'calf_' + side(s)
        # a lotus knee: a gilt boss in a ring of petals
        S['legs'] += [ball(k, N, kn, 0.05, m, bone, sc=(1, 0.55, 1.05)),
                      ball(k, N, kn + Vector((0, -0.02, 0)), 0.02, t, bone),
                      [leaf(k, kn, (math.sin(b), -0.35, math.cos(b)), 0.075, 0.028, m, bone, flat=0.008, twist=-b) for b in (-1.9, -0.95, 0.0, 0.95, 1.9)]]
    S['hands'] = [thin(hands_shell(k, A, 'armor', lambda p, r: 0.007 if r == 'Hands' else 0.02), 0.55),
                  [cuff(k, s, [m, t], k.LA + 0.1, k.LA - 0.005, 0.06, 0.088, 'lowerarm_' + side(s)) for s in (1, -1)],
                  limb_hoops(k, 'x', k.HA - 0.035, 0.012, t, 0.022, ('lowerarm_l', 'lowerarm_r')),
                  limb_hoops(k, 'x', k.LA + 0.14, 0.009, a, 0.025, ('lowerarm_l', 'lowerarm_r'))]
    for s in (1, -1):
        S['hands'].append(ball(k, N, forearm(k, s, 0.5, up=0.042), 0.016, a, 'lowerarm_' + side(s), sc=(1.2, 1, 0.7)))
    S['feet'] = [boot(k, A, k.CA - 0.04, lambda p: 0.03, cap=m, sole=a, upturn=1.0),
                 [boot_cuff(k, s, [m, t], k.CA - 0.11, k.CA - 0.03, 0.03, 0.07, peak=0.07) for s in (1, -1)],
                 limb_hoops(k, 'z', k.FO + 0.09, 0.012, t, 0.05, ('calf_l', 'calf_r'))]
    return uv_box(S)
