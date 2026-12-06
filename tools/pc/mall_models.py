"""Item Mall models: 10 hats, 10 dresses and 10 attachments per body, in ten
original themes (ninja, wedding, desert, carnival, vampire, wizard, pirate,
royal, winter festival, pharaoh). Built from the base body (garments are cut
from it and keep its skin weights) and from simple primitives fixed to bones.

Every item is one mesh named X_<item id>; the game shows the worn ones and
colours them per material (pc/scripts/logic/item_mall.gd). Run through
build_characters.py, which passes its helpers in `h`.
"""
import math

from mathutils import Euler, Vector


def build(k, M, h):
    globals().update({n: v for n, v in h.items() if not n.startswith('__')})
    fem = k.gender == 'female'
    out = []
    for kind in ('hat', 'dress', 'att'):
        for theme in THEMES:
            fn = globals()['%s_%s_%s' % (kind, theme, 'f' if fem else 'm')]
            pid = 'X_%s_%s_%s' % ('f' if fem else 'm', kind, theme)
            pieces = [p for p in fn(k, M) if p is not None]
            o = join(pieces, pid) if len(pieces) > 1 else pieces[0]
            o.name = pid
            o.data.name = pid
            out.append(o)
    return out


THEMES = ['ninja', 'wedding', 'desert', 'carnival', 'vampire', 'wizard', 'pirate', 'royal', 'winter', 'pharaoh']


# ------------------------------------------------------------------ helpers
class Hd:
    """Head measurements for hats."""

    def __init__(self, k, pad=0.012):
        self.zb = k.EY + 0.02
        rx, ry, self.cy = slice_r(k, self.zb)
        self.rx, self.ry = rx + pad, ry + pad
        self.T, self.EY = k.T, k.EY
        self.front = self.cy - self.ry
        self.back = self.cy + self.ry
        ex, _, _ = slice_r(k, k.EY - 0.04)
        self.ear = ex


def at(k, z, pad=0.0):
    rx, ry, cy = slice_r(k, z)
    return rx + pad, ry + pad, cy


def back_y(k, z, xw=0.12):
    return max(p.y for p in _pts(k) if abs(p.z - z) < 0.03 and abs(p.x) < xw)


def front_y(k, z, x=0.0, xw=0.03):
    return min(p.y for p in _pts(k) if abs(p.z - z) < 0.02 and abs(p.x - x) < xw)


def keep(o, pred):
    """Delete the vertices of `o` (world coordinates) that fail `pred`."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    mw = o.matrix_world
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not pred(mw @ v.co)], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    return o


def track(d):
    return tuple(Vector(d).normalized().to_track_quat('Z', 'Y').to_euler())


def seg(k, name, a, b, r0, r1, mat, bone, verts=16):
    """A cone frustum from point a (radius r0) to b (radius r1)."""
    a, b = Vector(a), Vector(b)
    return prim(k, name, 'cone', (a + b) / 2, mat, bone, rot=track(b - a), radius1=r0, radius2=r1, depth=(b - a).length, vertices=verts)


def bent(k, name, p, d, steps, mat, bone, verts=16):
    """A bent horn / hat tip: steps of (length, radius_from, radius_to, bend_x, bend_y)."""
    p, d, out = Vector(p), Vector(d).normalized(), []
    for L, r0, r1, bx, by in steps:
        q = p + d * L
        out.append(seg(k, name, p, q, r0, r1, mat, bone, verts))
        p = q
        d = (Euler((bx, by, 0)).to_matrix() @ d).normalized()
    return out, p


def ball(k, name, c, r, mat, bone, sc=(1, 1, 1), rot=(0, 0, 0)):
    return prim(k, name, 'uv_sphere', c, mat, bone, rot=rot, scale=(r * sc[0], r * sc[1], r * sc[2]), segments=14, ring_count=8)


def box(k, name, c, size, mat, bone, rot=(0, 0, 0)):
    return prim(k, name, 'cube', c, mat, bone, rot=rot, scale=size)


def disc(k, name, c, r, t, mat, bone, rot=(0, 0, 0), verts=20):
    return prim(k, name, 'cylinder', c, mat, bone, rot=rot, scale=(r, r, t), vertices=verts)


def torus(k, name, c, R, r, mat, bone, rot=(0, 0, 0), sx=1.0, sy=1.0):
    """A ring; with sx / sy (and R = 1) an elliptic ring of half widths sx, sy
    whose tube keeps radius r."""
    if sx != 1.0 or sy != 1.0:
        m = (sx + sy) / 2
        return prim(k, name, 'torus', c, mat, bone, rot=rot, scale=(sx, sy, m), major_radius=1.0, minor_radius=r / m, major_segments=36, minor_segments=8)
    return prim(k, name, 'torus', c, mat, bone, rot=rot, major_radius=R, minor_radius=r, major_segments=32, minor_segments=8)


def poly(k, name, pts, mat, bone, thick=0.006):
    """A flat polygon (fan from the first point), solidified."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    for i in range(1, len(vs) - 1):
        bm.faces.new([vs[0], vs[i], vs[i + 1]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    so = o.modifiers.new('s', 'SOLIDIFY')
    so.thickness = thick
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='s')
    rigid(o, k.arm, bone)
    return o


def high_collar(k, name, mats, z0, h, pad=0.05, amax=1.85, spread=0.55, lean=0.06, corner=0.6, z_size=None):
    """A tall standing collar around the back of the neck: a curved sheet,
    lower in the middle, rising to pointed outer corners, flaring gently
    outward and leaning back. mats[0] outside, mats[1] inside."""
    import bmesh
    rx, ry, cy = at(k, z0 + 0.02 if z_size is None else z_size, pad)
    bm = bmesh.new()
    cols, rows = 24, 8
    grid = []
    for j in range(rows + 1):
        v = j / rows
        row = []
        for i in range(cols + 1):
            a = (i / cols * 2 - 1) * amax
            e = abs(a) / amax
            r = 1 + spread * v * (0.35 + 0.65 * e)
            hz = h * (0.62 + corner * e ** 2.2)
            x = math.sin(a) * rx * r
            y = cy + math.cos(a) * ry * r + lean * v
            row.append(bm.verts.new((x, y, z0 + v * hz)))
        grid.append(row)
    for j in range(rows):
        for i in range(cols):
            bm.faces.new([grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    so = o.modifiers.new('s', 'SOLIDIFY')
    so.thickness = 0.007
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='s')
    if len(mats) > 1:
        for p in me.polygons:
            c = p.center
            out = Vector((c.x, c.y - cy, 0))
            p.material_index = 0 if out.length < 1e-6 or p.normal.dot(out.normalized()) > 0 else 1
    rigid(o, k.arm, 'spine_03')
    return o


def feather(k, name, base, d, L, w, mat, bone, flat=0.006, twist=0.0):
    d = Vector(d).normalized()
    e = Euler(track(d))
    e.rotate_axis('Z', twist)
    return prim(k, name, 'uv_sphere', Vector(base) + d * (L / 2), mat, bone, rot=tuple(e), scale=(w, flat, L / 2), segments=12, ring_count=8)


def fan(k, name, base, angles, length, w, mats, bone, lean=0.35, side_y=0.0, flat=0.006):
    """Feathers in the x-z plane leaning back by `lean`, angle 0 = straight up."""
    out = []
    for i, a in enumerate(angles):
        a = math.radians(a)
        L = length(i, a) if callable(length) else length
        d = Vector((math.sin(a), math.sin(lean) + side_y, math.cos(a)))
        out.append(feather(k, name, base, d, L, w, mats[i % len(mats)], bone, flat))
    return out


def head_band(k, name, z, minor, mat, pad=0.02, rot=(0, 0, 0)):
    rx, ry, cy = at(k, min(z, k.T - 0.02), pad)
    return torus(k, name, (0, cy, z), 1.0, minor, mat, 'Head', rot=rot, sx=rx, sy=ry)


def neck_ring(k, name, z, minor, mat, pad=0.02):
    rx, ry, cy = at(k, z, pad)
    return torus(k, name, (0, cy, z), 1.0, minor, mat, 'neck_01', sx=rx, sy=ry)


def body_ring(k, name, z, minor, mat, bone, pad=0.03):
    rx, ry, cy = at(k, z, pad)
    return torus(k, name, (0, cy, z), 1.0, minor, mat, bone, sx=rx, sy=ry)


def arm_ring(k, name, x, minor, mat, pad=0.012, bones=('upperarm_l', 'upperarm_r')):
    """A ring around both arms at |x| (rest pose: arms along x)."""
    out = []
    for s, bone in zip((1, -1), bones):
        bw, ps = 0.01, []
        while not ps:
            ps = [p for p in _pts(k) if abs(p.x - s * x) < bw and p.z > k.Wst]
            bw *= 1.6
        cy = (max(p.y for p in ps) + min(p.y for p in ps)) / 2
        cz = (max(p.z for p in ps) + min(p.z for p in ps)) / 2
        ry = (max(p.y for p in ps) - min(p.y for p in ps)) / 2 + pad
        rz = (max(p.z for p in ps) - min(p.z for p in ps)) / 2 + pad
        m = (ry + rz) / 2
        o = prim(k, name, 'torus', (s * x, cy, cz), mat, bone, rot=(0, math.pi / 2, 0), major_radius=1.0, minor_radius=minor / m, major_segments=32, minor_segments=8)
        for v in o.data.vertices:
            v.co.x = s * x + (v.co.x - s * x) * m
            v.co.y = cy + (v.co.y - cy) * ry
            v.co.z = cz + (v.co.z - cz) * rz
        out.append(o)
    return out


def leg_ring(k, name, z, minor, mat, pad=0.012, bones=('calf_l', 'calf_r')):
    out = []
    for s, bone in zip((1, -1), bones):
        bw, ps = 0.01, []
        while not ps:
            ps = [p for p in _pts(k) if abs(p.z - z) < bw and s * p.x > 0.01]
            bw *= 1.6
        cx = (max(p.x for p in ps) + min(p.x for p in ps)) / 2
        cy = (max(p.y for p in ps) + min(p.y for p in ps)) / 2
        rx = (max(p.x for p in ps) - min(p.x for p in ps)) / 2 + pad
        ry = (max(p.y for p in ps) - min(p.y for p in ps)) / 2 + pad
        out.append(torus(k, name, (cx, cy, z), 1.0, minor, mat, bone, sx=rx, sy=ry))
    return out


def toe_curls(k, name, mat):
    out = []
    for s, bone in ((1, 'foot_l'), (-1, 'foot_r')):
        fx = k.b[bone].x
        ys = [p.y for p in _pts(k) if p.z < k.FO - 0.02 and abs(p.x - fx) < 0.04]
        toe = min(ys)
        o, _ = bent(k, name, (fx, toe + 0.03, k.FO - 0.055), (0, -1, 0.2), [(0.05, 0.022, 0.014, -0.6, 0), (0.04, 0.014, 0.004, -0.9, 0)], mat, bone, 10)
        out += o
    return out


def skirt3(k, name, z_top, z_bot, r_top, r_bot, mats, split=False, band=0.035, stiff=0.85):
    """skirt2 skinned smoothly: the waist follows the pelvis, lower down a
    growing share follows the thighs, blended left/right across the middle (so
    the front and back centre never tear apart between the legs), and the hem
    is held mostly by the pelvis."""
    if z_bot > k.CA - 0.12:
        # knee length and shorter: the hem follows the thighs more, so knees
        # and boot tops stay inside when walking
        stiff = min(stiff, 0.45)
        r_bot += 0.02
    o = skirt2(k, name, z_top, z_bot, r_top, r_bot, mats, split=split, band=band)
    groups = {}
    for b in ('pelvis', 'thigh_l', 'thigh_r'):
        groups[b] = o.vertex_groups.get(b) or o.vertex_groups.new(name=b)
    side = 1.0 if k.b['thigh_l'].x > 0 else -1.0
    keep_ids = {g.index for g in groups.values()}
    for v in o.data.vertices:
        t = min(1.0, max(0.0, (z_top - v.co.z) / (z_top - z_bot)))
        pel = stiff * min(1.0, t * 1.6)
        legs = (1 - pel) * smoothstep(0.0, 0.3, t)
        pel = 1 - legs
        s = smoothstep(-0.09, 0.09, v.co.x * side)
        for g in list(v.groups):
            if g.group not in keep_ids:
                o.vertex_groups[g.group].remove([v.index])
        groups['pelvis'].add([v.index], pel, 'REPLACE')
        groups['thigh_l'].add([v.index], legs * s, 'REPLACE')
        groups['thigh_r'].add([v.index], legs * (1 - s), 'REPLACE')
    return o


# garments -----------------------------------------------------------
ax = lambda c: abs(c.x)
TRUNK = ('Torso', 'Hips')


def front_of(k, c, d=0.0):
    return c.y < k.b['spine_03'].y - d


def top(k, name, mats, sleeve='long', z_bot=None, off=0.014, trim=1, bell=0.0, puff=0.0, z_top=None, open_w=0.0, open_z=None, smooth=4):
    """Torso garment with sleeves none / short / elbow / long; optional bell or
    puffed sleeves, a neckline (open front strip) and a lower edge."""
    z_bot = k.Wst if z_bot is None else z_bot
    cuts = [] if z_bot == k.Wst else Z(z_bot)
    if z_top is not None:
        cuts += Z(z_top)
    xs = {'short': k.Lx - 0.06, 'elbow': k.LA + 0.1, 'long': k.Wx + 1}.get(sleeve, None)
    if sleeve in ('short', 'elbow'):
        cuts += X(xs)
    oz = open_z if open_z is not None else k.S3 - 0.1

    def sel(c, r):
        if z_top is not None and c.z > z_top and r != 'UpperArms':
            return False
        if open_w and abs(c.x) < open_w and front_of(k, c) and c.z > oz:
            return False
        if r == 'Torso':
            return True
        if r == 'Hips':
            return c.z > z_bot
        if r in ('UpperArms', 'LowerArms') and xs:
            return ax(c) < xs and (z_top is None or c.z < z_top + 0.2)
        return False

    def offs(p, r):
        o = off
        if r in ('UpperArms', 'LowerArms'):
            o += bell * smoothstep(k.LA, k.HA - 0.02, abs(p.x)) + puff * math.sin(math.pi * min(1, max(0, (abs(p.x) - k.Sx) / (k.HA - k.Sx))))
        return o
    return garment(k, name, sel, offs, mats, trim=trim, smooth=smooth, cuts=cuts)


def pants(k, name, mats, z_bot=None, off=0.012, wide=0.0, cuff=0.0, trim=1):
    z_bot = k.An if z_bot is None else z_bot
    cuts = [] if z_bot in (k.An, k.Kn, k.Cr) else Z(z_bot)
    return garment(k, name, lambda c, r: r in ('Hips', 'Thighs', 'Calves') and c.z > z_bot,
                   lambda p, r: off + wide * math.sin(math.pi * min(1, max(0, (k.Wst - p.z) / (k.Wst - z_bot)))) + cuff * smoothstep(z_bot + 0.06, z_bot, p.z),
                   mats, trim=trim, smooth=6 if wide else 4, cuts=cuts)


def boots(k, name, mats, z_top, off=0.012, flare=0.012, trim=1):
    regs = ('Feet', 'Calves', 'Thighs')
    return garment(k, name, lambda c, r: r in regs and c.z < z_top,
                   lambda p, r: off if r == 'Feet' else off + 0.006 + flare * smoothstep(z_top - 0.1, z_top, p.z), mats, trim=trim, cuts=Z(z_top))


def shoes(k, name, mats, off=0.009):
    return garment(k, name, lambda c, r: r == 'Feet', lambda p, r: off, mats, trim=1)


def gloves(k, name, mats, x_from, off=0.008, flare=0.0):
    return garment(k, name, lambda c, r: r in ('Hands', 'LowerArms', 'UpperArms') and ax(c) > x_from and c.z > k.Wst,
                   lambda p, r: off + flare * smoothstep(x_from + 0.08, x_from, abs(p.x)), mats, trim=1, cuts=X(x_from))


def band(k, name, z0, z1, mats, off=0.03, trim=1):
    return garment(k, name, lambda c, r: r in TRUNK and z0 < c.z < z1, lambda p, r: off, mats, trim=trim, smooth=2, cuts=Z(z0) + Z(z1))


def wraps(k, name, mats, z0, z1, off=0.016):
    return garment(k, name, lambda c, r: r in ('Calves', 'Thighs') and z0 < c.z < z1, lambda p, r: off, mats, smooth=3, cuts=Z(z0) + Z(z1))


def arm_wraps(k, name, mats, x0, x1, off=0.01):
    return garment(k, name, lambda c, r: r in ('LowerArms', 'UpperArms') and x0 < ax(c) < x1 and c.z > k.Wst, lambda p, r: off, mats, smooth=2, cuts=X(x0) + X(x1))


def collar_fan(k, name, mat, h=0.2, flare=1.7, z0=None):
    """A standing collar behind the neck (open at the front)."""
    z0 = k.Nc - 0.01 if z0 is None else z0
    rx, ry, cy = at(k, z0, 0.02)
    o = tube(k, name, z0, z0 + h, cy, rx, ry, mat, bone='spine_03', flare=flare)
    return keep(o, lambda p: p.y > cy - ry * 0.25)


def buttons(k, name, mat, z0, z1, n, x=0.0, off=0.03, bone='spine_03'):
    out = []
    for i in range(n):
        z = z0 + (z1 - z0) * i / max(1, n - 1)
        out.append(ball(k, name, (x, front_y(k, z, x) - off + 0.012, z), 0.011, mat, bone if z > k.Wst else 'pelvis', sc=(1, 0.5, 1)))
    return out


def usekh(k, name, mat, r_out=0.2):
    """Broad collar resting on the shoulders."""
    z = k.Nc - 0.035
    rx, ry, cy = at(k, k.Nc + 0.01, 0.015)
    return prim(k, name, 'cone', (0, cy, z), mat, 'spine_03', scale=(1, ry / rx, 1), radius1=r_out, radius2=rx, depth=0.06, vertices=40, end_fill_type='NOTHING')


def pearls(k, name, mat, z, n=26, r=0.012, pad=0.02, drop=0.03):
    rx, ry, cy = at(k, z, pad)
    out = []
    for i in range(n):
        a = i / n * 2 * math.pi
        sag = drop * max(0, -math.cos(a)) ** 2
        out.append(ball(k, name, (math.sin(a) * rx, cy - math.cos(a) * ry - sag * 0.3, z - sag), r, mat, 'spine_03'))
    return out


def ruff(k, name, mat, z, n=16, r=0.035, pad=0.035):
    rx, ry, cy = at(k, z, pad)
    return [ball(k, name, (math.sin(i / n * 6.283) * rx, cy - math.cos(i / n * 6.283) * ry, z), r, mat, 'spine_03',
                 sc=(1, 1, 0.55), rot=(0, 0, i / n * 6.283)) for i in range(n)]


def skirt_hem(k, name, z, r, mat, minor=0.03):
    return torus(k, name, (0, 0.02, z), 1.0, minor, mat, 'pelvis', sx=r, sy=r * 0.82)


# ================================================================== HATS
def hat_ninja_m(k, M):
    h = Hd(k)
    hood = garment(k, 'hood', lambda c, r: r == 'Head' and not (c.y < h.cy - h.ry * 0.3 and k.EY - 0.042 < c.z < k.EY + 0.01 and abs(c.x) < 0.07),
                   lambda p, r: 0.01 + 0.012 * smoothstep(k.EY, k.T, p.z), [M['cloth']], smooth=3,
                   cuts=Z(k.EY - 0.042) + Z(k.EY + 0.01) + X(0.07))
    bnd = head_band(k, 'band', h.zb + 0.03, 0.013, M['cloth2'], pad=0.022)
    plate = box(k, 'plate', (0, h.front - 0.028, h.zb + 0.03), (0.04, 0.006, 0.018), M['metal'], 'Head')
    tails = [box(k, 'tail', (s * 0.03, h.back + 0.05, h.zb - 0.04), (0.016, 0.004, 0.09), M['cloth2'], 'Head', rot=(0.4, s * 0.3, 0)) for s in (1, -1)]
    return [hood, bnd, plate] + tails


def hat_ninja_f(k, M):
    h = Hd(k)
    mask = garment(k, 'mask', lambda c, r: r == 'Head' and c.z < k.EY - 0.045 and c.z > k.Nc, lambda p, r: 0.008, [M['cloth']], smooth=2, cuts=Z(k.EY - 0.045))
    bnd = head_band(k, 'band', h.zb + 0.035, 0.012, M['cloth2'], pad=0.035)
    plate = box(k, 'plate', (0, h.front - 0.04, h.zb + 0.035), (0.045, 0.006, 0.02), M['metal'], 'Head')
    tails = [box(k, 'tail', (s * 0.03, h.back + 0.09, h.zb - 0.08), (0.017, 0.004, 0.16), M['cloth2'], 'Head', rot=(0.55, s * 0.35, 0)) for s in (1, -1)]
    return [mask, bnd, plate] + tails


def hat_wedding_m(k, M):
    h = Hd(k)
    crown = tube(k, 'crown', h.zb + 0.005, h.zb + 0.22, h.cy, h.rx + 0.008, h.ry + 0.008, M['cloth'], flare=1.07, fill='NGON')
    brim = prim(k, 'brim', 'cylinder', (0, h.cy, h.zb + 0.006), M['cloth'], 'Head', scale=(h.rx + 0.075, h.ry + 0.065, 0.006), vertices=40)
    bnd = tube(k, 'band', h.zb + 0.012, h.zb + 0.05, h.cy, h.rx + 0.011, h.ry + 0.011, M['silk'], flare=1.01)
    return [crown, brim, bnd]


def hat_wedding_f(k, M):
    h = Hd(k)
    z = k.T - 0.025
    tiara = [head_band(k, 'tiara', z, 0.007, M['metal'], pad=0.035)]
    rx, ry, cy = at(k, z, 0.035)
    for i in range(-4, 5):
        a = i * 0.22
        p = (math.sin(a) * rx, cy - math.cos(a) * ry, z)
        hgt = 0.05 - abs(i) * 0.008
        tiara.append(seg(k, 'spike', p, (p[0], p[1] - 0.006, z + hgt), 0.008, 0.001, M['metal'], 'Head', 6))
        tiara.append(ball(k, 'gem', (p[0], p[1] - 0.004, z + hgt * 0.45), 0.008, M['gem'], 'Head'))
    veil = cloak(k.arm, k.body, 'veil', M['veil'], k.T - 0.04, k.P + 0.05, 0.13, y0=h.back - 0.01, trail=0.05, flare=0.6)
    return tiara + [veil]


def hat_desert_m(k, M):
    h = Hd(k)
    cap = dome(k, 'cap', h.zb - 0.01, h.cy, h.rx + 0.012, h.ry + 0.012, h.T - h.zb + 0.035, M['cloth'])
    drape = tube(k, 'drape', k.Nc - 0.08, h.zb, h.cy + 0.02, (h.rx + 0.06) * 1.0, (h.ry + 0.05), M['cloth'], flare=(h.rx + 0.014) / (h.rx + 0.06))
    drape = keep(drape, lambda p: p.y > h.cy - h.ry * 0.35 or p.z > h.zb - 0.005)
    agal = [head_band(k, 'agal', h.zb + dz, 0.011, M['leather2'], pad=0.03) for dz in (0.03, 0.056)]
    return [cap, drape] + agal


def hat_desert_f(k, M):
    h = Hd(k)
    out = [head_band(k, 'circlet', h.zb + 0.005, 0.005, M['metal'], pad=0.03)]
    rx, ry, cy = at(k, h.zb + 0.005, 0.03)
    for i in range(-5, 6):
        a = i * 0.2
        out.append(disc(k, 'coin', (math.sin(a) * rx, cy - math.cos(a) * ry - 0.004, h.zb - 0.016 - (0.008 if i % 2 else 0)), 0.011, 0.002, M['metal'], 'Head',
                        rot=(math.pi / 2, 0, a), verts=12))
    out.append(ball(k, 'drop', (0, h.front - 0.02, h.zb - 0.035), 0.012, M['gem'], 'Head', sc=(0.8, 0.5, 1.2)))
    out.append(garment(k, 'veil', lambda c, r: r == 'Head' and c.z > k.Nc - 0.01 and c.z < k.EY - 0.04 and c.y < h.cy + 0.005,
                       lambda p, r: 0.014 + 0.012 * smoothstep(k.EY - 0.05, k.Nc, p.z), [M['veil']], smooth=2, cuts=Z(k.EY - 0.04)))
    return out


def hat_carnival_m(k, M):
    h = Hd(k)
    cap = dome(k, 'cap', h.zb - 0.005, h.cy, h.rx + 0.01, h.ry + 0.01, h.T - h.zb + 0.03, M['diamond'])
    bnd = head_band(k, 'band', h.zb, 0.018, M['silk2'], pad=0.018)
    out = [cap, bnd]
    for i, (dx, dy) in enumerate(((1, 0), (-1, 0), (0, 1))):
        p = (dx * h.rx * 0.7, h.cy + dy * h.ry * 0.7, h.T - 0.01)
        d = (dx * 0.9, dy * 0.9 + 0.1, 0.6)
        horn, tip = bent(k, 'horn', p, d, [(0.07, 0.04, 0.03, 0, -0.5 * dx), (0.07, 0.03, 0.018, 0.5 * dy, -0.6 * dx), (0.06, 0.018, 0.006, 0, 0)],
                         M['silk'] if i != 1 else M['silk2'], 'Head')
        out += horn + [ball(k, 'bell', tip, 0.018, M['metal'], 'Head')]
    mask = garment(k, 'mask', lambda c, r: r == 'Head' and c.y < h.cy - h.ry * 0.2 and k.EY - 0.04 < c.z < k.EY + 0.02 and
                   min(abs(c.x - 0.032), abs(c.x + 0.032)) > 0.017, lambda p, r: 0.006, [M['metal']], smooth=1,
                   cuts=Z(k.EY - 0.04) + Z(k.EY + 0.02))
    return out + [mask]


def hat_carnival_f(k, M):
    h = Hd(k)
    out = [head_band(k, 'band', h.zb + 0.02, 0.016, M['metal'], pad=0.035)]
    out.append(ball(k, 'jewel', (0, h.front - 0.05, h.zb + 0.03), 0.022, M['gem'], 'Head', sc=(1, 0.5, 1.2)))
    base = (0, h.cy + 0.02, h.zb + 0.04)
    out += fan(k, 'plume', base, range(-75, 80, 12), lambda i, a: 0.4 - abs(math.degrees(a)) * 0.0018, 0.045, [M['silk'], M['silk2']], 'Head', lean=0.25)
    out += fan(k, 'plume2', (0, h.cy + 0.0, h.zb + 0.05), range(-60, 65, 15), 0.22, 0.03, [M['trim']], 'Head', lean=0.15)
    return out


def hat_vampire_m(k, M):
    h = Hd(k)
    mask = garment(k, 'mask', lambda c, r: r == 'Head' and c.y < h.cy - h.ry * 0.15 and k.EY - 0.045 < c.z < k.EY + 0.03 and
                   min(math.hypot(c.x - 0.033, c.z - (k.EY - 0.015)), math.hypot(c.x + 0.033, c.z - (k.EY - 0.015))) > 0.019,
                   lambda p, r: 0.006, [M['leather2']], smooth=1, cuts=Z(k.EY - 0.045) + Z(k.EY + 0.03))
    z = k.T - 0.03
    out = [mask, head_band(k, 'crown', z, 0.009, M['metal'], pad=0.04)]
    rx, ry, cy = at(k, z, 0.04)
    for i in range(10):
        a = i / 10 * 2 * math.pi
        p = (math.sin(a) * rx, cy - math.cos(a) * ry, z)
        out.append(seg(k, 'spike', p, (p[0] * 1.15, cy + (p[1] - cy) * 1.15, z + (0.075 if i == 0 else 0.05)), 0.012, 0.001, M['metal'], 'Head', 6))
    out.append(ball(k, 'gem', (0, cy - ry - 0.005, z + 0.015), 0.013, M['gem'], 'Head'))
    return out


def hat_vampire_f(k, M):
    h = Hd(k)
    c = Vector((0.055, h.cy - 0.01, k.T - 0.005))
    hat = [disc(k, 'brim', c, 0.075, 0.004, M['cloth'], 'Head', rot=(0, 0.3, 0)),
           seg(k, 'crown', c, c + Vector((0.025, 0, 0.075)), 0.04, 0.046, M['cloth'], 'Head', 20),
           disc(k, 'top', c + Vector((0.025, 0, 0.075)), 0.046, 0.002, M['cloth'], 'Head', rot=(0, 0.3, 0)),
           seg(k, 'ribbon', c + Vector((0.004, 0, 0.012)), c + Vector((0.008, 0, 0.03)), 0.043, 0.044, M['silk'], 'Head', 20)]
    hat.append(ball(k, 'rose', c + Vector((0.0, -0.045, 0.02)), 0.022, M['gem'], 'Head', sc=(1, 0.7, 1)))
    net = prim(k, 'net', 'cone', c + Vector((0.0, -0.035, -0.04)), M['veil'], 'Head', rot=(0.5, 0.2, 0), radius1=0.09, radius2=0.04, depth=0.09, vertices=20, end_fill_type='NOTHING')
    hat.append(keep(net, lambda p: p.y < h.cy - 0.02))
    for s in (1, -1):
        hat.append(prim(k, 'batwing', 'cone', (-0.06 + s * 0.035, h.back - 0.0, k.T - 0.04), M['leather2'], 'Head', rot=(0, s * 1.2, 0), scale=(1, 0.2, 1), radius1=0.03, radius2=0.0, depth=0.06, vertices=3))
    return hat


def _wizard(k, M, tip_bend, r0, height, brim):
    h = Hd(k)
    base = h.zb + 0.012
    cone, tip = bent(k, 'cone', (0, h.cy, base), (0, 0, 1),
                     [(height * 0.55, r0, r0 * 0.45, tip_bend[0] * 0.5, tip_bend[1] * 0.5), (height * 0.27, r0 * 0.45, r0 * 0.2, tip_bend[0], tip_bend[1]), (height * 0.2, r0 * 0.2, 0.004, 0, 0)],
                     M['stars'], 'Head', 28)
    out = cone + [prim(k, 'brim', 'cylinder', (0, h.cy, base + 0.004), M['stars'], 'Head', scale=(brim, brim * 0.95, 0.005), vertices=48),
                  seg(k, 'band', (0, h.cy, base + 0.006), (0, h.cy, base + 0.04), r0 * 1.01, r0 * 0.93, M['silk'], 'Head', 28)]
    return out, h, base


def hat_wizard_m(k, M):
    out, h, base = _wizard(k, M, (-0.5, 0.0), max(h_r(k) + 0.03, 0.13), 0.46, 0.25)
    for i, (a, z) in enumerate(((0.4, 0.09), (-0.9, 0.15), (2.5, 0.12), (1.6, 0.21))):
        r = 0.12 * (1 - z / 0.3)
        out.append(ball(k, 'star', (math.sin(a) * r, h.cy - math.cos(a) * r, base + z), 0.014, M['glow'], 'Head'))
    return out


def hat_wizard_f(k, M):
    out, h, base = _wizard(k, M, (0.0, 0.7), max(h_r(k) + 0.04, 0.13), 0.52, 0.29)
    out.append(box(k, 'buckle', (0, h.cy - h_r(k) - 0.05, base + 0.024), (0.022, 0.004, 0.018), M['metal'], 'Head'))
    out.append(ball(k, 'flower', (0.09, h.cy - 0.08, base + 0.035), 0.022, M['gem'], 'Head', sc=(1, 0.6, 1)))
    return out


def h_r(k):
    h = Hd(k)
    return max(h.rx, h.ry)


def hat_pirate_m(k, M):
    h = Hd(k)
    cap = dome(k, 'cap', h.zb, h.cy, h.rx + 0.012, h.ry + 0.012, h.T - h.zb + 0.045, M['leather2'])
    R = 0.2
    corners = [Vector((math.sin(a) * R, h.cy + 0.01 - math.cos(a) * R, 0)) for a in (0, 2.094, 4.189)]
    out = [cap, poly(k, 'brim', [Vector((0, h.cy + 0.01, h.zb + 0.006))] + [c + Vector((0, 0, h.zb + 0.006)) for c in corners + corners[:1]], M['leather2'], 'Head', 0.008)]
    for i in range(3):
        a, b = corners[i], corners[(i + 1) % 3]
        mid = (a + b) / 2
        d = (b - a)
        n = Vector((0, h.cy + 0.01, 0)) - mid
        n.z = 0
        n.normalize()
        e = Euler((0, 0, math.atan2(d.y, d.x)))
        e.rotate_axis('X', -0.45)
        out.append(box(k, 'wall', (mid.x + n.x * 0.025, mid.y + n.y * 0.025, h.zb + 0.055), (d.length / 2 * 0.95, 0.006, 0.05), M['leather2'], 'Head', rot=tuple(e)))
        out.append(box(k, 'edge', (mid.x + n.x * 0.04, mid.y + n.y * 0.04, h.zb + 0.1), (d.length / 2 * 0.9, 0.008, 0.005), M['trim'], 'Head', rot=tuple(e)))
    out.append(feather(k, 'plume', (0.09, h.cy + 0.02, h.zb + 0.06), (0.5, 0.6, 0.6), 0.25, 0.03, M['silk'], 'Head'))
    out.append(ball(k, 'skull', (0, h.front - 0.055, h.zb + 0.07), 0.017, M['cloth2'], 'Head', sc=(1, 0.5, 1.1)))
    return out


def hat_pirate_f(k, M):
    h = Hd(k)
    out = [garment(k, 'bandana', lambda c, r: r == 'Head' and c.z > k.EY + 0.025, lambda p, r: 0.012 + 0.01 * smoothstep(k.EY, k.T, p.z), [M['silk']], smooth=3, cuts=Z(k.EY + 0.025))]
    out.append(ball(k, 'knot', (0, h.back + 0.015, h.zb + 0.01), 0.026, M['silk'], 'Head', sc=(1.2, 0.8, 0.9)))
    out += [box(k, 'tail', (s * 0.025, h.back + 0.04, h.zb - 0.06), (0.022, 0.005, 0.07), M['silk'], 'Head', rot=(0.35, s * 0.25, 0)) for s in (1, -1)]
    for s in (1, -1):
        out.append(torus(k, 'hoop', (s * (h.ear + 0.004), h.cy + 0.005, k.EY - 0.085), 0.024, 0.0035, M['metal'], 'Head', rot=(0, math.pi / 2, 0)))
    return out


def hat_royal_m(k, M):
    h = Hd(k)
    out = [tube(k, 'band', h.zb + 0.015, h.zb + 0.065, h.cy, h.rx + 0.016, h.ry + 0.016, M['metal'], flare=1.05),
           dome(k, 'velvet', h.zb + 0.06, h.cy, h.rx + 0.01, h.ry + 0.01, h.T - h.zb + 0.02, M['silk']),
           head_band(k, 'ermine', h.zb + 0.012, 0.016, M['fur'], pad=0.02)]
    rx, ry = h.rx + 0.018, h.ry + 0.018
    for i in range(8):
        a = i / 8 * 2 * math.pi
        p = (math.sin(a) * rx, h.cy - math.cos(a) * ry, h.zb + 0.06)
        out.append(seg(k, 'point', p, (p[0] * 1.05, h.cy + (p[1] - h.cy) * 1.05, h.zb + 0.13), 0.022, 0.004, M['metal'], 'Head', 4))
        out.append(ball(k, 'pearl', (p[0] * 1.06, h.cy + (p[1] - h.cy) * 1.06, h.zb + 0.135), 0.008, M['cloth2'], 'Head'))
        out.append(ball(k, 'gem', (p[0] * 1.04, h.cy + (p[1] - h.cy) * 1.04, h.zb + 0.04), 0.01, M['gem'], 'Head', sc=(1, 1, 1.2)))
    top = h.T + 0.04
    out.append(ball(k, 'orb', (0, h.cy, top), 0.022, M['metal'], 'Head'))
    out.append(box(k, 'cross', (0, h.cy, top + 0.04), (0.005, 0.005, 0.025), M['metal'], 'Head'))
    out.append(box(k, 'cross2', (0, h.cy, top + 0.045), (0.016, 0.005, 0.005), M['metal'], 'Head'))
    return out


def hat_royal_f(k, M):
    h = Hd(k)
    z = k.T - 0.03
    out = [head_band(k, 'tiara', z, 0.008, M['metal'], pad=0.04)]
    rx, ry, cy = at(k, z, 0.04)
    for i in range(-5, 6):
        a = i * 0.2
        p = Vector((math.sin(a) * rx, cy - math.cos(a) * ry, z))
        ht = 0.11 - abs(i) * 0.017
        out.append(prim(k, 'peak', 'cone', p + Vector((0, -0.004, ht / 2)), M['metal'], 'Head', rot=(0, 0, a), scale=(1, 0.25, 1), radius1=0.02, radius2=0.002, depth=ht, vertices=4))
        out.append(ball(k, 'gem', p + Vector((0, -0.012, ht * 0.35)), 0.008 + (0.008 if i == 0 else 0), M['gem'], 'Head', sc=(1, 0.6, 1.2)))
    for s in (1, -1):
        for j in range(5):
            out.append(ball(k, 'pearl', (s * (rx - 0.005), cy + 0.01, z - 0.02 - j * 0.02), 0.007, M['cloth2'], 'Head'))
    return out


def hat_winter_m(k, M):
    h = Hd(k)
    cone, tip = bent(k, 'cone', (0, h.cy, h.zb + 0.01), (0, 0.15, 1),
                     [(0.12, h_r(k) + 0.016, 0.075, 0, 0.5), (0.1, 0.075, 0.045, 0.2, 1.0), (0.1, 0.045, 0.012, 0, 0.6)], M['cloth'], 'Head', 28)
    return cone + [head_band(k, 'fur', h.zb + 0.01, 0.032, M['fur'], pad=0.02), ball(k, 'pom', tip, 0.04, M['fur'], 'Head')]


def hat_winter_f(k, M):
    h = Hd(k)
    z = k.T - 0.035
    out = [head_band(k, 'band', z, 0.01, M['metal'], pad=0.04)]
    rx, ry, cy = at(k, z, 0.04)
    for i in range(-4, 5):
        a = i * 0.24
        p = Vector((math.sin(a) * rx, cy - math.cos(a) * ry, z))
        ht = 0.17 - abs(i) * 0.03
        out.append(seg(k, 'shard', p, p + Vector((math.sin(a) * 0.02, -0.01, ht)), 0.02, 0.0, M['ice'], 'Head', 6))
    for s in (1, -1):
        out.append(ball(k, 'flake', (s * (rx + 0.005), cy, z - 0.01), 0.018, M['glow'], 'Head', sc=(0.4, 1, 1)))
    return out


def hat_pharaoh_m(k, M):
    h = Hd(k)
    cap = dome(k, 'cap', h.zb - 0.012, h.cy, h.rx + 0.014, h.ry + 0.014, h.T - h.zb + 0.04, M['stripes'])
    flare = tube(k, 'cloth', k.Nc - 0.03, h.zb - 0.005, h.cy + 0.02, h.rx + 0.08, h.ry + 0.05, M['stripes'], flare=(h.rx + 0.016) / (h.rx + 0.08))
    flare = keep(flare, lambda p: p.y > h.cy - h.ry * 0.2 or p.z > h.zb - 0.01)
    bnd = head_band(k, 'band', h.zb - 0.002, 0.009, M['metal'], pad=0.018)
    lap = [box(k, 'lappet', (s * (h.rx + 0.03), h.cy - 0.03, k.Nc - 0.09), (0.035, 0.012, 0.1), M['stripes'], 'Head') for s in (1, -1)]
    cobra, tip = bent(k, 'cobra', (0, h.front - 0.025, h.zb + 0.0), (0, -0.2, 1), [(0.03, 0.01, 0.009, 0.8, 0), (0.025, 0.009, 0.013, -0.9, 0)], M['metal'], 'Head', 10)
    tail = seg(k, 'queue', (0, h.back + 0.01, h.zb - 0.03), (0, h.back + 0.04, k.Nc - 0.12), 0.03, 0.012, M['stripes'], 'Head', 10)
    return [cap, flare, bnd, tail] + lap + cobra + [ball(k, 'hood', tip, 0.014, M['gem'], 'Head', sc=(1.3, 0.5, 1))]


def hat_pharaoh_f(k, M):
    h = Hd(k)
    cap = dome(k, 'cap', h.zb - 0.015, h.cy, h.rx + 0.014, h.ry + 0.014, h.T - h.zb + 0.04, M['metal'])
    wings = []
    for s in (1, -1):
        for j in range(4):
            wings.append(box(k, 'wing', (s * (h.rx + 0.012), h.cy + 0.01 - j * 0.004, h.zb - 0.03 - j * 0.03), (0.008, 0.05 - j * 0.006, 0.02), M['stripes'] if j % 2 else M['metal'], 'Head'))
    disc_ = disc(k, 'sun', (0, h.cy, h.T + 0.11), 0.06, 0.008, M['gem'], 'Head', rot=(math.pi / 2, 0, 0), verts=28)
    horns = []
    for s in (1, -1):
        o, _ = bent(k, 'horn', (s * 0.02, h.cy, h.T + 0.03), (s * 1, 0, 0.6), [(0.05, 0.012, 0.01, 0, -1.0 * s), (0.06, 0.01, 0.004, 0, -1.0 * s)], M['metal'], 'Head', 8)
        horns += o
    cobra = seg(k, 'cobra', (0, h.front - 0.02, h.zb), (0, h.front - 0.035, h.zb + 0.05), 0.012, 0.006, M['metal'], 'Head', 8)
    return [cap, disc_, cobra] + wings + horns


# ================================================================== DRESSES
def dress_ninja_m(k, M):
    return [top(k, 't', [M['cloth'], M['cloth']], 'long', off=0.013),
            pants(k, 'p', [M['cloth'], M['cloth']], wide=0.01),
            wraps(k, 'w', [M['stripes']], k.FO + 0.06, k.CA - 0.04, 0.02),
            arm_wraps(k, 'aw', [M['stripes']], k.LA + 0.06, k.Wx, 0.018),
            band(k, 'sash', k.P + 0.03, k.P + 0.13, [M['silk2'], M['silk2']], 0.032),
            shoes(k, 'tabi', [M['cloth2'], M['cloth2']], 0.01),
            box(k, 'knot', (0.08, front_y(k, k.P + 0.08, 0.08) - 0.035, k.P + 0.08), (0.03, 0.012, 0.025), M['silk2'], 'pelvis')]


def dress_ninja_f(k, M):
    return [top(k, 't', [M['cloth'], M['cloth2']], 'none', z_bot=k.P - 0.02, off=0.012),
            pants(k, 'shorts', [M['cloth'], M['cloth']], z_bot=k.Cr + 0.02, off=0.011),
            skirt3(k, 'skirt', k.P + 0.02, k.TH - 0.2, 0.19, 0.26, [M['cloth2'], M['silk2']], split=True),
            wraps(k, 'w', [M['stripes']], k.FO + 0.06, k.TH - 0.08, 0.016),
            arm_wraps(k, 'guard', [M['leather']], k.LA + 0.02, k.Wx, 0.016),
            band(k, 'sash', k.P + 0.03, k.P + 0.11, [M['silk2'], M['silk2']], 0.03),
            shoes(k, 'tabi', [M['cloth2'], M['cloth2']], 0.01)]


def dress_wedding_m(k, M):
    sy = k.b['spine_03'].y
    jk = garment(k, 'jacket', lambda c, r: (r == 'Torso' and not (abs(c.x) < 0.06 - (k.S3 + 0.06 - c.z) * 0.15 and front_of(k, c) and c.z > k.S3 - 0.16)) or
                 (r == 'Hips' and c.z > k.P - 0.08) or (r in ('UpperArms', 'LowerArms') and ax(c) < k.Wx - 0.03),
                 lambda p, r: 0.024, [M['cloth'], M['silk']], trim=2, cuts=Z(k.P - 0.08) + X(k.Wx - 0.03))
    by = back_y(k, k.P - 0.02, 0.1)
    tails = [box(k, 'tail', (s * 0.06, by + 0.025, k.P - 0.22), (0.065, 0.007, 0.16), M['cloth'], 'pelvis', rot=(-0.12, 0, s * 0.08)) for s in (1, -1)]
    fy = front_y(k, k.N - 0.03)
    bow = [prim(k, 'bow', 'cone', (s * 0.025, fy - 0.022, k.Nc - 0.02), M['silk'], 'spine_03', rot=(0, s * math.pi / 2, 0), scale=(1, 0.5, 1), radius1=0.02, radius2=0.004, depth=0.045, vertices=8) for s in (1, -1)]
    return [top(k, 'shirt', [M['cloth2'], M['cloth2']], 'long', off=0.011), jk, pants(k, 'p', [M['cloth'], M['cloth']]),
            shoes(k, 'shoes', [M['leather2'], M['leather2']], 0.01)] + tails + bow + buttons(k, 'btn', M['metal'], k.P + 0.04, k.S3 - 0.16, 3, off=0.03)


def dress_wedding_f(k, M):
    bod = garment(k, 'bodice', lambda c, r: (r == 'Torso' and c.z < k.S3 + 0.035) or (r == 'Hips' and c.z > k.P - 0.02),
                  lambda p, r: 0.012, [M['silk2'], M['trim']], trim=1, cuts=Z(k.S3 + 0.035) + Z(k.P - 0.02))
    gown = skirt3(k, 'gown', k.P + 0.02, k.FO - 0.03, 0.2, 0.62, [M['silk2'], M['trim']], band=0.05)
    return [bod, gown, gloves(k, 'gl', [M['cloth2'], M['cloth2']], k.LA + 0.02, 0.006),
            shoes(k, 'shoes', [M['cloth2'], M['cloth2']])] + pearls(k, 'pearl', M['cloth2'], k.Nc - 0.03, 24, 0.009, 0.012)


def dress_desert_m(k, M):
    robe = top(k, 'robe', [M['cloth2'], M['trim']], 'long', off=0.014, bell=0.03)
    skirt = skirt3(k, 'robe_s', k.P + 0.05, k.FO - 0.0, 0.2, 0.3, [M['cloth2'], M['trim']])
    vest = top(k, 'vest', [M['silk'], M['trim']], 'none', z_bot=k.P - 0.05, off=0.024, trim=2, open_w=0.035, open_z=k.P)
    return [robe, skirt, vest, band(k, 'sash', k.P + 0.04, k.P + 0.12, [M['silk2'], M['silk2']], 0.04),
            shoes(k, 'slip', [M['silk'], M['silk']], 0.012)] + toe_curls(k, 'curl', M['silk'])


def dress_desert_f(k, M):
    crop = garment(k, 'crop', lambda c, r: r == 'Torso' and c.z > k.S3 - 0.07, lambda p, r: 0.012, [M['silk2'], M['trim']], trim=1, cuts=Z(k.S3 - 0.07))
    sleeves = garment(k, 'sleeves', lambda c, r: r in ('UpperArms', 'LowerArms'), lambda p, r: 0.012 + 0.05 * smoothstep(k.LA, k.HA, abs(p.x)), [M['veil']], smooth=3)
    harem = pants(k, 'harem', [M['silk'], M['trim']], z_bot=k.An + 0.02, off=0.016, wide=0.06, cuff=0.0)
    coins = [disc(k, 'coin', (math.sin(a) * 0.12, front_y(k, k.S3 - 0.07, math.sin(a) * 0.12) - 0.016 + 0.02 * (1 - math.cos(a)), k.S3 - 0.085), 0.01, 0.002, M['metal'], 'spine_03',
                  rot=(math.pi / 2, 0, a)) for a in [i * 0.16 for i in range(-5, 6)]]
    return [crop, sleeves, harem, shoes(k, 'slip', [M['silk2'], M['silk2']], 0.012)] + toe_curls(k, 'curl', M['silk2']) + coins


def dress_carnival_m(k, M):
    return [top(k, 'suit', [M['diamond'], M['silk2']], 'long', off=0.013, puff=0.015),
            pants(k, 'legs', [M['diamond'], M['diamond']]),
            skirt3(k, 'puff', k.P + 0.04, k.TH - 0.12, 0.2, 0.27, [M['silk2'], M['trim']], band=0.03),
            shoes(k, 'shoes', [M['silk'], M['silk']])] + ruff(k, 'ruff', M['cloth2'], k.Nc - 0.03, 18, 0.032) + toe_curls(k, 'tip', M['silk']) + \
        [ball(k, 'bell', (s * 0.1, front_y(k, k.P - 0.15, 0.1) - 0.04, k.P - 0.17), 0.016, M['metal'], 'pelvis') for s in (1, -1)]


def dress_carnival_f(k, M):
    leo = top(k, 'leo', [M['silk'], M['trim']], 'none', z_bot=k.Cr + 0.04, off=0.01)
    tutu = skirt3(k, 'tutu', k.P - 0.0, k.TH - 0.13, 0.2, 0.38, [M['silk2'], M['trim']], band=0.025)
    puffs = [ball(k, 'puff', (s * (k.Sx - 0.01), k.b['upperarm_l'].y, k.UAz + 0.02), 0.06, M['silk2'], 'upperarm_l' if s > 0 else 'upperarm_r', sc=(1, 1, 0.8)) for s in (1, -1)]
    return [leo, tutu, gloves(k, 'gl', [M['silk'], M['trim']], k.LA - 0.02, 0.006), boots(k, 'boots', [M['leather'], M['trim']], k.CA + 0.02, 0.01, 0.02)] + puffs


def dress_vampire_m(k, M):
    coat = garment(k, 'coat', lambda c, r: (r == 'Torso' and not (abs(c.x) < 0.07 and front_of(k, c) and c.z > k.P + 0.05)) or (r == 'Hips' and c.z > k.P - 0.04) or r in ('UpperArms', 'LowerArms'),
                   lambda p, r: 0.026 + (0.03 * smoothstep(k.LA + 0.05, k.HA, abs(p.x)) if r == 'LowerArms' else 0), [M['silk'], M['silk2']], trim=2, cuts=Z(k.P - 0.04) + Z(k.P + 0.05))
    tails = skirt3(k, 'tails', k.P + 0.02, k.CA - 0.08, 0.215, 0.3, [M['silk'], M['silk2']], split=True)
    vest = top(k, 'vest', [M['silk2'], M['trim']], 'none', off=0.018)
    fy = front_y(k, k.S3)
    jabot = [ball(k, 'jabot', (0, fy - 0.03, k.S3 + 0.07 - i * 0.035), 0.03 - i * 0.004, M['cloth2'], 'spine_03', sc=(1, 0.45, 0.8)) for i in range(3)]
    return [top(k, 'shirt', [M['cloth2'], M['cloth2']], 'long', off=0.011), vest, coat, tails, pants(k, 'p', [M['cloth'], M['cloth']]),
            boots(k, 'boots', [M['leather2'], M['leather2']], k.CA + 0.04, 0.012, 0.02), high_collar(k, 'collar', [M['silk'], M['silk2']], k.Nc - 0.04, 0.11, pad=0.03, amax=1.6, spread=0.35, lean=0.03, corner=0.35)] + jabot


def dress_vampire_f(k, M):
    corset = garment(k, 'corset', lambda c, r: (r == 'Torso' and c.z < k.S3 + 0.02) or (r == 'Hips' and c.z > k.P - 0.02),
                     lambda p, r: 0.013, [M['leather2'], M['silk2']], trim=1, cuts=Z(k.S3 + 0.02) + Z(k.P - 0.02))
    sleeves = garment(k, 'sleeves', lambda c, r: r in ('UpperArms', 'LowerArms'), lambda p, r: 0.01 + 0.08 * smoothstep(k.LA, k.HA, abs(p.x)), [M['veil']], smooth=3)
    inner = skirt3(k, 'inner', k.P + 0.03, k.FO - 0.02, 0.19, 0.32, [M['silk2'], M['silk2']])
    outer = skirt3(k, 'outer', k.P + 0.04, k.FO - 0.03, 0.2, 0.4, [M['silk'], M['trim']], split=True)
    fy = front_y(k, k.S3 - 0.05)
    laces = [box(k, 'lace', (0, fy - 0.016, k.S3 - 0.02 - i * 0.04), (0.025, 0.002, 0.003), M['silk2'], 'spine_03', rot=(0, (-1) ** i * 0.5, 0)) for i in range(5)]
    return [corset, sleeves, inner, outer, high_collar(k, 'collar', [M['veil']], k.Nc - 0.04, 0.13, pad=0.025, amax=1.7, spread=0.5, lean=0.04, corner=0.4), shoes(k, 'shoes', [M['leather2'], M['leather2']])] + laces


def dress_wizard_m(k, M):
    robe = top(k, 'robe', [M['stars'], M['trim']], 'long', off=0.015, bell=0.09, trim=2)
    sk = skirt3(k, 'robe_s', k.P + 0.05, k.FO - 0.01, 0.21, 0.36, [M['stars'], M['trim']], band=0.05)
    rope = body_ring(k, 'rope', k.P + 0.07, 0.012, M['stripes'], 'pelvis', 0.04)
    tas = [seg(k, 'tassel', (s * 0.06, front_y(k, k.P + 0.06, 0.06) - 0.03, k.P + 0.05), (s * 0.065, front_y(k, k.P, 0.06) - 0.06, k.P - 0.18), 0.008, 0.012, M['stripes'], 'pelvis', 8)
           for s in (1, -1)]
    return [robe, sk, rope, collar_fan(k, 'collar', M['trim'], 0.07, 1.25), shoes(k, 'shoes', [M['leather'], M['leather']])] + tas


def dress_wizard_f(k, M):
    dr = top(k, 'dress', [M['stars'], M['trim']], 'long', z_bot=k.P - 0.04, off=0.013, bell=0.12, trim=2, open_w=0.04, open_z=k.S3 - 0.03)
    sk = skirt3(k, 'skirt', k.P + 0.03, k.FO - 0.02, 0.19, 0.4, [M['stars'], M['trim']], split=True, band=0.04)
    under = skirt3(k, 'under', k.P + 0.02, k.FO - 0.01, 0.18, 0.3, [M['silk'], M['silk']])
    gem = ball(k, 'gem', (0, front_y(k, k.P + 0.06) - 0.035, k.P + 0.06), 0.022, M['glow'], 'pelvis', sc=(1, 0.6, 1.2))
    return [dr, sk, under, band(k, 'belt', k.P + 0.03, k.P + 0.09, [M['metal'], M['metal']], 0.022), gem, shoes(k, 'shoes', [M['silk'], M['silk']])]


def dress_pirate_m(k, M):
    shirt = top(k, 'shirt', [M['cloth2'], M['cloth2']], 'long', off=0.012, puff=0.03, open_w=0.03, open_z=k.S3 - 0.04)
    coat = garment(k, 'coat', lambda c, r: (r == 'Torso' and not (abs(c.x) < 0.075 and front_of(k, c))) or (r == 'Hips' and c.z > k.P - 0.03 and not (abs(c.x) < 0.075 and front_of(k, c))) or
                   (r in ('UpperArms', 'LowerArms') and ax(c) < k.LA + 0.12), lambda p, r: 0.032, [M['silk'], M['trim']], trim=2, cuts=Z(k.P - 0.03) + X(k.LA + 0.12))
    tails = skirt3(k, 'tails', k.P + 0.02, k.CA - 0.02, 0.22, 0.3, [M['silk'], M['trim']], split=True)
    cuffs = arm_ring(k, 'cuff', k.LA + 0.1, 0.022, M['trim'], 0.03, ('lowerarm_l', 'lowerarm_r'))
    return [shirt, coat, tails, pants(k, 'p', [M['cloth'], M['cloth']], z_bot=k.Kn),
            boots(k, 'boots', [M['leather2'], M['leather2']], k.CA + 0.07, 0.013, 0.03),
            band(k, 'sash', k.P + 0.03, k.P + 0.12, [M['silk2'], M['silk2']], 0.04)] + cuffs + leg_ring(k, 'bcuff', k.CA + 0.05, 0.028, M['leather2'], 0.03)


def dress_pirate_f(k, M):
    blouse = top(k, 'blouse', [M['cloth2'], M['cloth2']], 'long', off=0.011, puff=0.035, open_w=0.03, open_z=k.S3 + 0.02)
    corset = garment(k, 'corset', lambda c, r: (r == 'Torso' and c.z < k.S3 + 0.01) or (r == 'Hips' and c.z > k.P - 0.01),
                     lambda p, r: 0.022, [M['leather'], M['trim']], trim=1, cuts=Z(k.S3 + 0.01) + Z(k.P - 0.01))
    sk = skirt3(k, 'skirt', k.P + 0.02, k.TH - 0.2, 0.2, 0.3, [M['silk'], M['silk']], split=True)
    return [blouse, corset, sk, pants(k, 'leg', [M['cloth'], M['cloth']], off=0.01),
            boots(k, 'boots', [M['leather2'], M['leather2']], k.CA + 0.1, 0.012, 0.03),
            band(k, 'sash', k.P + 0.02, k.P + 0.08, [M['silk2'], M['silk2']], 0.035)] + leg_ring(k, 'bcuff', k.CA + 0.08, 0.026, M['leather2'], 0.03)


def dress_royal_m(k, M):
    tunic = top(k, 'tunic', [M['silk'], M['trim']], 'long', off=0.015, trim=2)
    sk = skirt3(k, 'tunic_s', k.P + 0.04, k.CA - 0.1, 0.21, 0.29, [M['silk'], M['trim']], band=0.045)
    fy = front_y(k, k.S3 - 0.04)
    chain = pearls(k, 'chain', M['metal'], k.Nc - 0.04, 22, 0.01, 0.025, 0.12)
    medal = disc(k, 'medal', (0, fy - 0.03, k.S3 - 0.08), 0.03, 0.004, M['gem'], 'spine_03', rot=(math.pi / 2, 0, 0))
    return [tunic, sk, pants(k, 'hose', [M['cloth'], M['cloth']], off=0.01),
            boots(k, 'boots', [M['leather'], M['trim']], k.CA - 0.04, 0.012, 0.02), band(k, 'belt', k.P + 0.03, k.P + 0.09, [M['metal'], M['metal']], 0.026), medal] + chain


def dress_royal_f(k, M):
    bod = top(k, 'bodice', [M['silk'], M['trim']], 'long', z_bot=k.P - 0.03, off=0.013, bell=0.03, trim=2, open_w=0.06, open_z=k.S3 + 0.03)
    gown = skirt3(k, 'gown', k.P + 0.02, k.FO - 0.03, 0.2, 0.54, [M['silk'], M['trim']], band=0.06)
    puffs = [ball(k, 'puff', (s * (k.Sx + 0.01), k.b['upperarm_l'].y, k.UAz + 0.01), 0.065, M['silk2'], 'upperarm_l' if s > 0 else 'upperarm_r', sc=(1, 1, 0.85)) for s in (1, -1)]
    fy = front_y(k, k.S3 - 0.06)
    jewels = [ball(k, 'jewel', (0, fy - 0.022, k.S3 - 0.02 - i * 0.045), 0.016 - i * 0.002, M['gem'], 'spine_03', sc=(1, 0.5, 1.2)) for i in range(4)]
    return [bod, gown, shoes(k, 'shoes', [M['silk2'], M['silk2']])] + puffs + jewels + pearls(k, 'pearl', M['cloth2'], k.Nc - 0.025, 22, 0.008, 0.01)


def dress_winter_m(k, M):
    coat = top(k, 'coat', [M['cloth'], M['cloth']], 'long', off=0.022)
    sk = skirt3(k, 'coat_s', k.P + 0.05, k.TH - 0.14, 0.22, 0.29, [M['cloth'], M['cloth']])
    fy = front_y(k, k.S3)
    strip = box(k, 'strip', (0, fy - 0.03, (k.S3 + k.P) / 2 + 0.02), (0.03, 0.012, (k.S3 - k.P) / 2 + 0.08), M['fur'], 'spine_03')
    buckle = box(k, 'buckle', (0, front_y(k, k.P + 0.07) - 0.045, k.P + 0.07), (0.035, 0.006, 0.03), M['metal'], 'pelvis')
    return [coat, sk, strip, buckle, band(k, 'belt', k.P + 0.04, k.P + 0.1, [M['leather2'], M['leather2']], 0.04),
            pants(k, 'p', [M['cloth'], M['cloth']], off=0.016),
            boots(k, 'boots', [M['leather2'], M['leather2']], k.CA - 0.02, 0.013, 0.02),
            skirt_hem(k, 'hem', k.TH - 0.14, 0.29, M['fur'], 0.03), neck_ring(k, 'collar', k.Nc - 0.02, 0.03, M['fur'], 0.03)] + \
        arm_ring(k, 'cuff', k.Wx - 0.03, 0.026, M['fur'], 0.03, ('lowerarm_l', 'lowerarm_r')) + leg_ring(k, 'bfur', k.CA - 0.03, 0.03, M['fur'], 0.03)


def dress_winter_f(k, M):
    coat = top(k, 'coat', [M['silk'], M['silk']], 'long', z_bot=k.P - 0.03, off=0.016)
    sk = skirt3(k, 'coat_s', k.P + 0.03, k.CA - 0.08, 0.2, 0.34, [M['silk'], M['silk']])
    return [coat, sk, band(k, 'belt', k.P + 0.04, k.P + 0.09, [M['trim'], M['trim']], 0.03),
            boots(k, 'boots', [M['fur'], M['fur']], k.CA - 0.06, 0.02, 0.02),
            skirt_hem(k, 'hem', k.CA - 0.08, 0.34, M['fur'], 0.03), neck_ring(k, 'collar', k.Nc - 0.02, 0.035, M['fur'], 0.03)] + \
        arm_ring(k, 'cuff', k.Wx - 0.03, 0.026, M['fur'], 0.025, ('lowerarm_l', 'lowerarm_r')) + \
        [ball(k, 'pom', (s * 0.035, front_y(k, k.Nc - 0.06, s * 0.035) - 0.03, k.Nc - 0.08), 0.02, M['fur'], 'spine_03') for s in (1, -1)]


def dress_pharaoh_m(k, M):
    kilt = skirt3(k, 'kilt', k.P + 0.05, k.TH - 0.17, 0.2, 0.25, [M['cloth2'], M['trim']], split=True, band=0.02)
    pleat = box(k, 'apron', (0, front_y(k, k.P) - 0.06, k.P - 0.08), (0.06, 0.006, 0.12), M['stripes'], 'pelvis')
    return [kilt, pleat, band(k, 'belt', k.P + 0.03, k.P + 0.09, [M['metal'], M['metal']], 0.03), usekh(k, 'usekh', M['stripes'], 0.2 * k.w + 0.02),
            shoes(k, 'sandals', [M['leather'], M['leather']], 0.006)] + arm_ring(k, 'band', k.UA + 0.08, 0.012, M['metal'], 0.012) + \
        arm_ring(k, 'cuff', k.Wx - 0.04, 0.014, M['metal'], 0.01, ('lowerarm_l', 'lowerarm_r'))


def dress_pharaoh_f(k, M):
    sheath = garment(k, 'sheath', lambda c, r: (r == 'Torso' and c.z < k.S3 + 0.06) or r == 'Hips', lambda p, r: 0.011, [M['cloth2'], M['trim']], trim=1, cuts=Z(k.S3 + 0.06))
    sk = skirt3(k, 'skirt', k.P - 0.02, k.FO + 0.0, 0.19, 0.26, [M['cloth2'], M['trim']], split=True, band=0.025)
    panel = box(k, 'panel', (0, front_y(k, k.P) - 0.04, k.P - 0.25), (0.04, 0.006, 0.25), M['stripes'], 'pelvis')
    return [sheath, sk, panel, band(k, 'belt', k.P + 0.04, k.P + 0.09, [M['metal'], M['metal']], 0.024), usekh(k, 'usekh', M['stripes'], 0.19),
            shoes(k, 'sandals', [M['metal'], M['metal']], 0.006)] + arm_ring(k, 'band', k.UA + 0.07, 0.011, M['metal'], 0.01) + \
        arm_ring(k, 'cuff', k.Wx - 0.04, 0.013, M['metal'], 0.01, ('lowerarm_l', 'lowerarm_r'))


# ================================================================== ATTACHMENTS
def att_ninja_m(k, M):
    by = back_y(k, k.S3) + 0.035
    a = Vector((0.18, by, k.P + 0.05))
    b = Vector((-0.14, by + 0.02, k.UAz + 0.2))
    d = (b - a).normalized()
    sheath = seg(k, 'saya', a, a + d * 0.52, 0.02, 0.023, M['leather2'], 'spine_03', 12)
    guard = seg(k, 'tsuba', a + d * 0.52, a + d * 0.535, 0.038, 0.038, M['metal'], 'spine_03', 16)
    hilt = seg(k, 'tsuka', a + d * 0.535, a + d * 0.72, 0.017, 0.016, M['stripes'], 'spine_03', 10)
    cap = ball(k, 'kashira', a + d * 0.725, 0.017, M['metal'], 'spine_03')
    strap = box(k, 'strap', (0.0, by - 0.01, k.S3 - 0.02), (0.025, 0.006, 0.17), M['leather'], 'spine_03', rot=(0, 0.75, 0))
    return [sheath, guard, hilt, cap, strap]


def att_ninja_f(k, M):
    out = [neck_ring(k, 'scarf', k.Nc - 0.015, 0.03, M['silk'], 0.035)]
    by = back_y(k, k.UAz) + 0.02
    out.append(ball(k, 'knot', (0.02, by + 0.02, k.Nc - 0.04), 0.03, M['silk'], 'spine_03', sc=(1.2, 0.8, 1)))
    for s_, L, a in ((1, 0.62, 0.22), (-1, 0.5, -0.12)):
        top = Vector((0.02 + s_ * 0.02, by + 0.03, k.Nc - 0.05))
        c = top + Vector((math.sin(a) * L / 2, 0.06, -L / 2))
        out.append(box(k, 'tail', c, (0.035, 0.005, L / 2), M['silk'], 'spine_03', rot=(-0.15, -a, 0)))
    return out


def flatten(o, axis, f):
    c = sum((v.co for v in o.data.vertices), Vector()) / max(1, len(o.data.vertices))
    i = 'xyz'.index(axis)
    for v in o.data.vertices:
        v.co[i] = c[i] + (v.co[i] - c[i]) * f
    return o


def att_wedding_m(k, M):
    fy = front_y(k, k.S3 + 0.04, 0.09)
    rose = [ball(k, 'petal', (0.09 + dx, fy - 0.03, k.S3 + 0.04 + dz), 0.016, M['gem'], 'spine_03', sc=(1, 0.7, 1)) for dx, dz in ((0, 0), (0.012, 0.008), (-0.01, 0.009), (0.004, -0.01))]
    rose.append(box(k, 'leaf', (0.085, fy - 0.025, k.S3 + 0.01), (0.008, 0.004, 0.025), M['jade'], 'spine_03', rot=(0, 0.5, 0)))
    by = back_y(k, k.S3) + 0.02
    top = Vector((0.25, by + 0.1, k.T + 0.25))
    string = seg(k, 'string', (0.12, by, k.P + 0.05), top - Vector((0, 0, 0.1)), 0.002, 0.002, M['cloth2'], 'spine_03', 4)
    heart = [ball(k, 'lobe', top + Vector((s * 0.05, 0, 0.03)), 0.065, M['silk'], 'spine_03', sc=(1, 0.75, 1)) for s in (1, -1)]
    heart.append(prim(k, 'point', 'cone', top + Vector((0, 0, -0.04)), M['silk'], 'spine_03', rot=(math.pi, 0, 0), scale=(1, 0.65, 1), radius1=0.105, radius2=0.0, depth=0.12, vertices=20))
    return rose + [string] + heart


def att_wedding_f(k, M):
    by = back_y(k, k.P + 0.05, 0.1)
    train = cloak(k.arm, k.body, 'train', M['veil'], k.P + 0.06, k.FO - 0.05, 0.17, y0=by + 0.08, trail=0.55, flare=1.0)
    # a satin hem and edges frame the sheer tulle
    train.data.materials.append(M['silk'])
    zs = [v.co.z for v in train.data.vertices]
    z_lo = min(zs)
    for p in train.data.polygons:
        c = p.center
        w = max(abs(v.co.x) for v in train.data.vertices if abs(v.co.z - c.z) < 0.04)
        if c.z < z_lo + 0.05 or abs(c.x) > w - 0.03:
            p.material_index = 1
    # one sheer layer (cloth is drawn two-sided), held by the hips
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(train.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y < 0.2], context='FACES')
    bm.to_mesh(train.data)
    bm.free()
    train.vertex_groups.clear()
    pg = train.vertex_groups.new(name='pelvis')
    pg.add(list(range(len(train.data.vertices))), 1.0, 'REPLACE')
    bow = [ball(k, 'loop', (s * 0.08, by + 0.05, k.P + 0.06), 0.07, M['silk'], 'pelvis', sc=(1, 0.35, 0.6), rot=(0, s * 0.35, 0)) for s in (1, -1)]
    bow.append(ball(k, 'knot', (0, by + 0.06, k.P + 0.06), 0.03, M['silk'], 'pelvis'))
    bow += [box(k, 'ribbon', (s * 0.04, by + 0.06, k.P - 0.08), (0.025, 0.004, 0.12), M['silk'], 'pelvis', rot=(0.15, s * 0.3, 0)) for s in (1, -1)]
    lace = []
    t = 0.88
    top_z, bot_z, y0 = k.P + 0.06, k.FO - 0.05, by + 0.08
    for i in range(11):
        sx = (i / 10) * 1.7 - 0.85
        w = 0.17 * (0.75 + 1.0 * t)
        lace.append(ball(k, 'flower', (sx * w, y0 + 0.06 * t + 0.55 * t * t + 0.03 * (1 - sx * sx) + 0.012, top_z + (bot_z - top_z) * t), 0.018, M['silk'], 'pelvis', sc=(1, 0.35, 1)))
    return [train] + bow + lace


def att_desert_m(k, M):
    hx = max(abs(p.x) for p in _pts(k) if abs(p.z - k.P) < 0.02)
    p = Vector((hx + 0.03, k.b['pelvis'].y - 0.02, k.P + 0.05))
    hilt = seg(k, 'hilt', p + Vector((0.0, -0.1, 0.09)), p, 0.014, 0.015, M['leather'], 'pelvis', 10)
    guard = box(k, 'guard', p + Vector((0, 0, -0.005)), (0.012, 0.06, 0.008), M['metal'], 'pelvis')
    blade, tip = bent(k, 'sheath', p + Vector((0, 0, -0.01)), (0.05, 0.3, -1), [(0.18, 0.025, 0.026, 0.25, 0), (0.18, 0.026, 0.024, 0.35, 0), (0.15, 0.024, 0.01, 0.4, 0)], M['silk'], 'pelvis', 10)
    return [hilt, guard, ball(k, 'pommel', p + Vector((0, -0.1, 0.095)), 0.018, M['metal'], 'pelvis'), ball(k, 'chape', tip, 0.014, M['metal'], 'pelvis')] + \
        [flatten(b, 'x', 0.45) for b in blade]


def att_desert_f(k, M):
    scarf = garment(k, 'hipscarf', lambda c, r: r in ('Hips', 'Torso') and k.P - 0.08 < c.z < k.P + 0.06, lambda p, r: 0.034, [M['silk'], M['trim']], trim=1, smooth=2, cuts=Z(k.P - 0.08) + Z(k.P + 0.06))
    rx, ry, cy = at(k, k.P - 0.08, 0.04)
    coins = []
    for i in range(28):
        a = i / 28 * 2 * math.pi
        coins.append(disc(k, 'coin', (math.sin(a) * rx, cy - math.cos(a) * ry, k.P - 0.1 - 0.012 * (i % 2)), 0.011, 0.002, M['metal'], 'pelvis', rot=(math.pi / 2, 0, a), verts=12))
    tri = prim(k, 'point', 'cone', (0, cy - ry - 0.005, k.P - 0.14), M['silk'], 'pelvis', rot=(math.pi, 0, 0), scale=(1, 0.08, 1), radius1=0.09, radius2=0.0, depth=0.13, vertices=3)
    return [scarf, tri] + coins


def att_carnival_m(k, M):
    hx = max(abs(p.x) for p in _pts(k) if abs(p.z - k.P) < 0.02)
    c = Vector((-hx - 0.06, k.b['pelvis'].y - 0.08, k.P - 0.1))
    drum = [seg(k, 'shell', c + Vector((0, 0, -0.07)), c + Vector((0, 0, 0.07)), 0.12, 0.12, M['silk'], 'pelvis', 24),
            disc(k, 'skin', c + Vector((0, 0, 0.071)), 0.118, 0.003, M['cloth2'], 'pelvis', verts=24),
            torus(k, 'rim', c + Vector((0, 0, 0.07)), 0.12, 0.008, M['metal'], 'pelvis'),
            torus(k, 'rim2', c + Vector((0, 0, -0.07)), 0.12, 0.008, M['metal'], 'pelvis')]
    for i in range(6):
        a = i / 6 * 2 * math.pi
        drum.append(seg(k, 'cord', c + Vector((math.cos(a) * 0.121, math.sin(a) * 0.121, 0.065)), c + Vector((math.cos(a + 0.5) * 0.121, math.sin(a + 0.5) * 0.121, -0.065)), 0.003, 0.003, M['trim'], 'pelvis', 4))
    for s in (1, -1):
        drum.append(seg(k, 'stick', c + Vector((s * 0.03, -0.02, 0.08)), c + Vector((s * 0.12 + 0.02, -0.05, 0.25)), 0.006, 0.006, M['leather'], 'pelvis', 6))
    drum.append(box(k, 'strap', (0.0, front_y(k, k.S3 - 0.05) - 0.02, k.S3 - 0.05), (0.02, 0.005, 0.25), M['leather'], 'spine_03', rot=(0, -0.7, 0)))
    return drum


def att_carnival_f(k, M):
    by = back_y(k, k.S3 - 0.05) + 0.04
    base = (0, by, k.S3 - 0.08)
    out = fan(k, 'plume', base, range(-84, 90, 8), lambda i, a: 0.78 - abs(math.degrees(a)) * 0.0035, 0.06, [M['silk'], M['silk2']], 'spine_02', lean=0.45, flat=0.008)
    out += fan(k, 'inner', (0, by + 0.02, k.S3 - 0.08), range(-70, 75, 14), 0.42, 0.05, [M['trim']], 'spine_02', lean=0.5)
    out.append(ball(k, 'core', (0, by + 0.03, k.S3 - 0.08), 0.06, M['gem'], 'spine_02', sc=(1, 0.5, 1)))
    return out


def att_vampire_m(k, M):
    tb = back_y(k, k.UAz + 0.02, 0.14)
    cape = cloak(k.arm, k.body, 'cape', M['silk'], k.UAz + 0.03, k.FO + 0.02, 0.22 * k.w, y0=tb + 0.015, trail=0.2, flare=0.8)
    cape.data.materials.append(M['silk2'])
    for p in cape.data.polygons:
        if p.normal.y < 0:
            p.material_index = 1
    col = high_collar(k, 'collar', [M['silk'], M['silk2']], k.Nc - 0.03, 0.2, pad=0.045, amax=1.75, spread=0.5, lean=0.05, corner=0.5, z_size=k.Nc + 0.04)
    return [cape, col]


def att_vampire_f(k, M):
    by = back_y(k, k.S3) + 0.03
    out = []
    for s in (1, -1):
        root = Vector((s * 0.05, by, k.S3 + 0.03))
        arm = Vector((s * 0.3, by + 0.1, k.S3 + 0.28))
        tips = [Vector((s * 0.62, by + 0.16, k.S3 + 0.3)), Vector((s * 0.66, by + 0.17, k.S3 + 0.05)), Vector((s * 0.52, by + 0.15, k.S3 - 0.16)), Vector((s * 0.3, by + 0.1, k.S3 - 0.24))]
        pts = [root, arm]
        for t in tips:
            pts.append(t)
            mid = (t + (tips[tips.index(t) + 1] if tips.index(t) < 3 else root)) / 2
            pts.append(mid + (arm - mid) * 0.18)
        o = poly(k, 'wing', pts, M['leather2'], 'spine_03')
        out.append(o)
        out.append(seg(k, 'bone', root, arm, 0.012, 0.01, M['leather'], 'spine_03', 6))
        for t in tips:
            out.append(seg(k, 'finger', arm, t, 0.008, 0.003, M['leather'], 'spine_03', 6))
        out.append(prim(k, 'claw', 'cone', arm + Vector((0, 0, 0.03)), M['metal'], 'spine_03', radius1=0.01, radius2=0.0, depth=0.05, vertices=6))
    return out


def att_wizard_m(k, M):
    by = back_y(k, k.S3) + 0.045
    a = Vector((-0.2, by, k.P - 0.35))
    b = Vector((0.16, by + 0.03, k.T + 0.15))
    d = (b - a).normalized()
    staff = [seg(k, 'staff', a, b, 0.016, 0.02, M['leather'], 'spine_03', 10),
             ball(k, 'crystal', b + d * 0.07, 0.045, M['glow'], 'spine_03', sc=(0.8, 0.8, 1.3), rot=track(d))]
    for i in range(3):
        an = i / 3 * 2 * math.pi
        off = Vector((math.cos(an), 0.0, math.sin(an))) * 0.04
        staff.append(seg(k, 'claw', b, b + d * 0.11 + off * 1.2, 0.008, 0.002, M['metal'], 'spine_03', 6))
    staff.append(torus(k, 'ring', b - d * 0.02, 0.024, 0.006, M['metal'], 'spine_03', rot=track(d)))
    staff.append(box(k, 'strap', (0, by - 0.012, k.S3 - 0.02), (0.022, 0.005, 0.17), M['leather'], 'spine_03', rot=(0, -0.8, 0)))
    return staff


def att_wizard_f(k, M):
    by = back_y(k, k.S3) + 0.04
    out = []
    for i, (x, z) in enumerate(((0.28, k.UAz + 0.16), (-0.3, k.UAz + 0.08), (0.0, k.T + 0.13))):
        c = Vector((x, by + 0.08, z))
        out.append(ball(k, 'orb', c, 0.045, M['glow'], 'spine_03'))
        out.append(torus(k, 'ring', c, 0.07, 0.004, M['metal'], 'spine_03', rot=(0.9 + i * 0.5, 0.4 * i, 0)))
    hx = max(abs(p.x) for p in _pts(k) if abs(p.z - k.P) < 0.02)
    bk = Vector((hx + 0.03, k.b['pelvis'].y, k.P - 0.06))
    out.append(box(k, 'book', bk, (0.016, 0.06, 0.08), M['silk'], 'pelvis'))
    out.append(box(k, 'pages', bk + Vector((0.0, 0, 0)), (0.013, 0.058, 0.077), M['cloth2'], 'pelvis'))
    out.append(seg(k, 'chain', bk + Vector((0, 0, 0.08)), (hx + 0.015, k.b['pelvis'].y, k.P + 0.06), 0.003, 0.003, M['metal'], 'pelvis', 4))
    return out


def att_pirate_m(k, M):
    sh = Vector((k.Sx - 0.03, k.b['upperarm_l'].y + 0.0, k.UAz + 0.1))
    body = ball(k, 'body', sh + Vector((0, 0, 0.06)), 0.05, M['silk'], 'spine_03', sc=(0.8, 0.85, 1.3), rot=(0.25, 0, 0))
    head = ball(k, 'head', sh + Vector((0, -0.025, 0.15)), 0.037, M['silk'], 'spine_03')
    beak = prim(k, 'beak', 'cone', sh + Vector((0, -0.07, 0.145)), M['trim'], 'spine_03', rot=(math.pi / 2 + 0.6, 0, 0), radius1=0.014, radius2=0.0, depth=0.04, vertices=8)
    eyes = [ball(k, 'eye', sh + Vector((s * 0.025, -0.045, 0.16)), 0.007, M['leather2'], 'spine_03') for s in (1, -1)]
    wings = [ball(k, 'wing', sh + Vector((s * 0.04, 0.005, 0.05)), 0.045, M['silk2'], 'spine_03', sc=(0.25, 0.7, 1.4), rot=(0.3, 0, 0)) for s in (1, -1)]
    tail = [feather(k, 'tail', sh + Vector((0, 0.03, 0.0)), (s * 0.15, 0.5, -1), 0.17, 0.018, M['silk2'] if s else M['gem'], 'spine_03') for s in (-1, 0, 1)]
    feet = [seg(k, 'foot', sh + Vector((s * 0.015, 0, 0.0)), sh + Vector((s * 0.015, -0.02, -0.01)), 0.006, 0.004, M['trim'], 'spine_03', 6) for s in (1, -1)]
    return [body, head, beak] + eyes + wings + tail + feet


def att_pirate_f(k, M):
    hx = max(abs(p.x) for p in _pts(k) if abs(p.z - k.P) < 0.02)
    py = k.b['pelvis'].y
    a = Vector((hx + 0.03, py - 0.05, k.P + 0.0))
    b = a + Vector((0.02, 0.0, -0.3))
    glass = [seg(k, 'tube', a, b, 0.024, 0.02, M['leather'], 'pelvis', 14), torus(k, 'ring1', a, 0.025, 0.005, M['metal'], 'pelvis'),
             torus(k, 'ring2', (a + b) / 2, 0.023, 0.005, M['metal'], 'pelvis'), seg(k, 'lens', b, b + Vector((0.003, 0, -0.04)), 0.02, 0.016, M['metal'], 'pelvis', 14)]
    pouch = [ball(k, 'pouch', (-hx - 0.03, py - 0.04, k.P - 0.06), 0.06, M['leather'], 'pelvis', sc=(0.7, 0.6, 0.9)),
             box(k, 'flap', (-hx - 0.03, py - 0.075, k.P - 0.025), (0.04, 0.012, 0.03), M['leather2'], 'pelvis'),
             disc(k, 'coin', (-hx - 0.03, py - 0.087, k.P - 0.03), 0.012, 0.003, M['metal'], 'pelvis', rot=(math.pi / 2, 0, 0))]
    scroll = seg(k, 'map', (-hx - 0.0, py + 0.07, k.P + 0.05), (-hx + 0.02, py + 0.09, k.P - 0.15), 0.018, 0.018, M['cloth2'], 'pelvis', 10)
    return glass + pouch + [scroll]


def att_royal_m(k, M):
    tb = back_y(k, k.UAz + 0.02, 0.14)
    mantle = cloak(k.arm, k.body, 'mantle', M['silk'], k.UAz + 0.04, k.FO - 0.02, 0.24 * k.w, y0=tb + 0.02, trail=0.35, flare=0.9)
    collar = neck_ring(k, 'ermine', k.Nc - 0.04, 0.045, M['fur'], 0.07)
    spots = []
    rx, ry, cy = at(k, k.Nc - 0.04, 0.07)
    for i in range(16):
        a = i / 16 * 2 * math.pi + 0.2
        spots.append(ball(k, 'spot', (math.sin(a) * (rx + 0.03), cy - math.cos(a) * (ry + 0.03), k.Nc - 0.02), 0.009, M['leather2'], 'spine_03', sc=(1, 1, 1.8)))
    return [mantle, collar] + spots


def att_royal_f(k, M):
    tb = back_y(k, k.UAz + 0.02, 0.14)
    cape = cloak(k.arm, k.body, 'cape', M['silk'], k.UAz + 0.03, k.P - 0.05, 0.2 * k.w, y0=tb + 0.015, flare=0.5)
    ruffc = high_collar(k, 'ruff', [M['veil']], k.Nc - 0.03, 0.15, pad=0.04, amax=1.9, spread=0.6, lean=0.04, corner=0.25, z_size=k.Nc + 0.03)
    brooch = ball(k, 'brooch', (0, front_y(k, k.Nc - 0.05) - 0.03, k.Nc - 0.05), 0.022, M['gem'], 'spine_03', sc=(1, 0.5, 1))
    return [cape, ruffc, brooch]


def att_winter_m(k, M):
    by = back_y(k, k.S3) + 0.13
    c = Vector((0.05, by, k.S3 + 0.02))
    sack = [ball(k, 'sack', c, 0.2, M['cloth'], 'spine_03', sc=(0.85, 0.6, 1.0)),
            ball(k, 'lump', c + Vector((0.08, 0.03, 0.08)), 0.11, M['cloth'], 'spine_03'),
            ball(k, 'lump', c + Vector((-0.09, 0.02, -0.06)), 0.12, M['cloth'], 'spine_03'),
            seg(k, 'neck', c + Vector((-0.05, -0.02, 0.17)), c + Vector((-0.12, -0.04, 0.27)), 0.045, 0.02, M['cloth'], 'spine_03', 12),
            torus(k, 'tie', c + Vector((-0.07, -0.025, 0.2)), 0.04, 0.008, M['trim'], 'spine_03', rot=(0, 0.55, 0))]
    gift = c + Vector((0.06, -0.02, 0.24))
    sack += [box(k, 'gift', gift, (0.05, 0.05, 0.05), M['silk'], 'spine_03', rot=(0.2, 0.3, 0.4)),
             box(k, 'ribbon', gift, (0.052, 0.052, 0.012), M['trim'], 'spine_03', rot=(0.2, 0.3, 0.4)),
             box(k, 'gift2', c + Vector((-0.04, -0.03, 0.23)), (0.035, 0.035, 0.04), M['jade'], 'spine_03', rot=(-0.2, 0.1, 0.6))]
    return sack


def att_winter_f(k, M):
    by = back_y(k, k.S3) + 0.03
    out = []
    for s in (1, -1):
        base = Vector((s * 0.05, by, k.S3 + 0.02))
        for i, (ang, L) in enumerate(((25, 0.55), (45, 0.62), (65, 0.55), (90, 0.45), (115, 0.34), (140, 0.24))):
            a = math.radians(ang) * s
            d = Vector((math.sin(a), 0.35, math.cos(a)))
            out.append(prim(k, 'shard', 'cone', base + d.normalized() * (L / 2), M['ice'], 'spine_03', rot=track(d), scale=(1, 0.25, 1),
                            radius1=0.045, radius2=0.0, depth=L, vertices=4))
            if i % 2 == 0:
                out.append(ball(k, 'spark', base + d.normalized() * L * 0.7, 0.014, M['glow'], 'spine_03'))
    return out


def att_pharaoh_m(k, M):
    by = back_y(k, k.S3) + 0.04
    crook_a = Vector((-0.18, by, k.P - 0.05))
    crook_b = Vector((0.12, by + 0.02, k.T + 0.0))
    crook = [seg(k, 'crook', crook_a, crook_b, 0.014, 0.014, M['stripes'], 'spine_03', 10)]
    hook, _ = bent(k, 'hook', crook_b, (crook_b - crook_a), [(0.05, 0.014, 0.014, 0, -1.2), (0.05, 0.014, 0.014, 0, -1.2), (0.04, 0.014, 0.012, 0, -0.8)], M['stripes'], 'spine_03', 10)
    fa = Vector((0.18, by + 0.01, k.P - 0.05))
    fb = Vector((-0.12, by + 0.03, k.T - 0.05))
    flail = [seg(k, 'flail', fa, fb, 0.013, 0.013, M['metal'], 'spine_03', 10)]
    for j in (-1, 0, 1):
        for i in range(6):
            flail.append(ball(k, 'bead', fb + Vector((j * 0.025 - 0.01 * i, 0.01, -0.02 - i * 0.03)), 0.012, M['gem'] if i % 2 else M['metal'], 'spine_03'))
    return crook + hook + flail


def att_pharaoh_f(k, M):
    by = back_y(k, k.S3) + 0.03
    out = []
    for s in (1, -1):
        base = Vector((s * 0.05, by, k.S3 + 0.02))
        rows = ((M['metal'], 0.6, 0.05), (M['silk'], 0.48, 0.045), (M['silk2'], 0.36, 0.04))
        for r, (mat, L, w) in enumerate(rows):
            for i in range(7):
                ang = math.radians(55 + i * 11 + r * 4) * s
                d = Vector((math.sin(ang), 0.3 + r * 0.04, math.cos(ang) * 0.6))
                out.append(feather(k, 'feather', base + Vector((0, r * 0.01, -r * 0.02)), d, L * (1 - i * 0.07), w, mat, 'spine_03', 0.006))
    out.append(disc(k, 'sun', (0, by + 0.02, k.S3 + 0.04), 0.05, 0.006, M['gem'], 'spine_03', rot=(math.pi / 2, 0, 0)))
    return out
