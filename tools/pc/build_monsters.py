"""Project-original animated monsters for the PC client: spider, scorpion, golem.

Arthropods and the golem are built from rigid pieces (chitin plates, leg
segments, boulders), each bound fully to one bone, so their joints read as
real joints. Every piece is vertex-coloured (darker back, lighter belly,
noise mottling, joint bands) with a neutral palette that the game tints per
species ("Fur" material = the main body material). Eyes, stingers and crystal
cores are separate small materials; the golem's core and eyes glow.
Actions are keyframed procedurally: Idle, Walk, Run, Attack, Hit, Death.
Facing -Y in Blender (= +Z in Godot), feet on z = 0, 1 unit = 1 m.

Run: blender -b --factory-startup --python tools/pc/build_monsters.py [-- name ...]
"""
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix, Quaternion, noise

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anim_kit as K
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'creatures')
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
FWD = Vector((0, -1, 0))
## Optional hook (tools/pc/rig_mint.py): called before export with
## (name, armature, body) and may put another mesh on the rig.
PRE_EXPORT = None


class Rig:
    def __init__(self, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name = name
        self.rnd = random.Random(hash(name) & 0xffff)
        ad = bpy.data.armatures.new(name + '_rig')
        self.arm = bpy.data.objects.new('Armature', ad)
        bpy.context.scene.collection.objects.link(self.arm)
        bpy.context.view_layer.objects.active = self.arm
        bpy.ops.object.mode_set(mode='EDIT')
        self.parts = []          # (bmesh, bone, material key)
        self.mats = {}
        self.actions = []

    # ------------------------------------------------------------ skeleton
    def bone(self, n, h, t, parent=None):
        b = self.arm.data.edit_bones.new(n)
        b.head, b.tail = Vector(h), Vector(t)
        if parent:
            b.parent = self.arm.data.edit_bones[parent]
            b.use_connect = False
        return b

    def end_bones(self):
        bpy.ops.object.mode_set(mode='OBJECT')
        self.pb = self.arm.pose.bones
        for b in self.pb:
            b.rotation_mode = 'QUATERNION'

    # ------------------------------------------------------------ pieces
    def _bm(self):
        bm = bmesh.new()
        bm.verts.layers.float_color.new('Color')
        return bm

    def piece(self, bone, bm, mat='Fur', colour=None, flat=False):
        bm.normal_update()
        lay = bm.verts.layers.float_color['Color']
        for v in bm.verts:
            c = colour(v.co, v.normal) if colour else (0.6, 0.6, 0.6)
            v[lay] = (c[0], c[1], c[2], 1.0)
        for f in bm.faces:
            f.smooth = not flat
        self.parts.append((bm, bone, mat))

    def ellipsoid(self, bone, centre, radii, rot=None, mat='Fur', colour=None, seg=(14, 8), bumps=0.0, flat=False):
        bm = self._bm()
        bmesh.ops.create_uvsphere(bm, u_segments=seg[0], v_segments=seg[1], radius=1.0)
        m = rot.to_matrix() if isinstance(rot, Quaternion) else (rot if rot is not None else Matrix.Identity(3))
        for v in bm.verts:
            p = v.co.copy()
            if bumps:
                p *= 1.0 + noise.noise(p * 2.3 + Vector((self.rnd.random(), 0, 0))) * bumps
            v.co = m @ Vector((p.x * radii[0], p.y * radii[1], p.z * radii[2])) + Vector(centre)
        self.piece(bone, bm, mat, colour, flat)

    def segment(self, bone, a, b, r0, r1=None, mat='Fur', colour=None, seg=10):
        """A tapered, rounded limb segment from a to b."""
        a, b = Vector(a), Vector(b)
        r1 = r0 if r1 is None else r1
        d = b - a
        L = d.length
        bm = self._bm()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=8, radius=1.0)
        q = Y.rotation_difference(d.normalized())
        for v in bm.verts:
            t = (v.co.y + 1) / 2                       # 0 at a, 1 at b
            r = r0 + (r1 - r0) * t
            p = Vector((v.co.x * r, (t - 0.5) * L + v.co.y * min(r0, r1) * 0.35, v.co.z * r))
            v.co = q @ p + (a + b) / 2
        self.piece(bone, bm, mat, colour)

    def cone(self, bone, base, tip, r, mat, colour=None, seg=8):
        base, tip = Vector(base), Vector(tip)
        bm = self._bm()
        d = tip - base
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=seg, radius1=r, radius2=0.0, depth=d.length)
        q = Z.rotation_difference(d.normalized())
        for v in bm.verts:
            v.co = q @ v.co + (base + tip) / 2
        self.piece(bone, bm, mat, colour)

    def rock(self, bone, centre, size, mat='Fur', colour=None, seed=0.0, sub=1, rough=0.28, rot=None):
        bm = self._bm()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
        m = rot.to_matrix() if isinstance(rot, Quaternion) else Matrix.Identity(3)
        off = Vector((seed * 3.1, seed * 1.7, seed * 2.3))
        for v in bm.verts:
            p = v.co.copy()
            n = noise.noise(p * 1.6 + off) * rough + noise.noise(p * 4.0 + off) * rough * 0.35
            p *= 1.0 + n
            # boxy, chiselled shapes
            p = Vector([math.copysign(abs(c) ** 0.6, c) for c in p])
            v.co = m @ Vector((p.x * size[0], p.y * size[1], p.z * size[2])) + Vector(centre)
        self.piece(bone, bm, mat, colour, flat=True)

    # ------------------------------------------------------------ materials
    def material(self, key, base, rough=0.6, metal=0.0, emit=None, strength=0.0, vcol=False):
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*base, 1)
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if emit:
            b.inputs['Emission Color'].default_value = (*emit, 1)
            b.inputs['Emission Strength'].default_value = strength
        if vcol:
            vc = m.node_tree.nodes.new('ShaderNodeVertexColor')
            vc.layer_name = 'Color'
            m.node_tree.links.new(vc.outputs['Color'], b.inputs['Base Color'])
        self.mats[key] = m

    # ------------------------------------------------------------ build mesh
    def make_mesh(self):
        objs = []
        for i, (bm, bone, mk) in enumerate(self.parts):
            me = bpy.data.meshes.new('%s_%d' % (self.name, i))
            bm.to_mesh(me)
            bm.free()
            o = bpy.data.objects.new(me.name, me)
            bpy.context.scene.collection.objects.link(o)
            me.materials.append(self.mats[mk])
            g = o.vertex_groups.new(name=bone)
            g.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
            objs.append(o)
        for o in bpy.context.scene.objects:
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        body = bpy.context.view_layer.objects.active
        body.name = self.name
        body.data.name = self.name
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        body.parent = self.arm
        body.modifiers.new('Armature', 'ARMATURE').object = self.arm
        self.body = body

    # ------------------------------------------------------------ animation
    def rotq(self, bn, pairs):
        m = self.arm.data.bones[bn].matrix_local.to_3x3().inverted()
        q = Quaternion()
        for ax, ang in pairs:
            q = Quaternion((m @ Vector(ax)).normalized(), ang) @ q
        return q

    def key(self, f, poses, locs=None):
        for bn, pairs in poses.items():
            self.pb[bn].rotation_quaternion = self.rotq(bn, pairs)
            self.pb[bn].keyframe_insert('rotation_quaternion', frame=f)
        for bn, w in (locs or {}).items():
            m = self.arm.data.bones[bn].matrix_local.to_3x3().inverted()
            self.pb[bn].location = m @ Vector(w)
            self.pb[bn].keyframe_insert('location', frame=f)

    def action(self, nm, length, fn, loop=True, step=None):
        self.arm.animation_data_create()
        act = bpy.data.actions.new(nm)
        self.arm.animation_data.action = act
        for b in self.pb:
            b.rotation_quaternion = Quaternion()
            b.location = (0, 0, 0)
            b.keyframe_insert('rotation_quaternion', frame=1)
            b.keyframe_insert('location', frame=1)
        step = step or (2 if length > 20 else 1)
        for f in range(1, length + 2, step):
            fn(f, (f - 1) / length)
        act.use_fake_user = True
        if loop:
            act.use_cyclic = True
        tr = self.arm.animation_data.nla_tracks.new()
        tr.name = nm
        tr.strips.new(nm, 1, act)
        tr.mute = True
        self.arm.animation_data.action = None
        self.actions.append(nm)

    def export(self):
        if PRE_EXPORT:
            self.body = PRE_EXPORT(self.name, self.arm, self.body) or self.body
        for tr in self.arm.animation_data.nla_tracks:
            tr.mute = False
        os.makedirs(OUT, exist_ok=True)
        for o in bpy.context.scene.objects:
            o.select_set(o == self.arm or o.parent == self.arm)
        p = os.path.join(OUT, self.name + '.glb')
        bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_animations=True,
                                  export_animation_mode='NLA_TRACKS', export_yup=True, export_skins=True,
                                  export_vertex_color='ACTIVE', export_all_vertex_colors=False)
        tris = sum(len(q.vertices) - 2 for q in self.body.data.polygons)
        print('MONSTER', self.name, tris, os.path.getsize(p), self.actions)


def mottle(dark, light, freq=6.0, amt=0.18, band=None, seed=0.0):
    """Colour function: dark back, light belly, noise mottling."""
    dark, light = Vector(dark), Vector(light)

    def f(co, n):
        k = max(0.0, min(1.0, 0.5 - n.z * 0.6))
        c = dark.lerp(light, k)
        c = c * (1.0 + noise.noise(co * freq + Vector((seed, seed, 0))) * amt)
        if band and band(co):
            c = c * 0.55
        return (c.x, c.y, c.z)
    return f


# ================================================================== SPIDER
def spider():
    r = Rig('spider')
    H = 0.55                                   # body height
    ceph = Vector((0, -0.18, H))
    abd = Vector((0, 0.32, H + 0.08))
    r.bone('root', (0, 0, 0), (0, -0.3, 0))
    r.bone('body', ceph + Vector((0, 0.12, 0)), ceph + Vector((0, -0.08, 0)), 'root')
    r.bone('abdomen', ceph + Vector((0, 0.14, 0.02)), abd + Vector((0, 0.32, 0.05)), 'body')
    r.bone('fangL', ceph + Vector((0.05, -0.17, -0.02)), ceph + Vector((0.05, -0.24, -0.14)), 'body')
    r.bone('fangR', ceph + Vector((-0.05, -0.17, -0.02)), ceph + Vector((-0.05, -0.24, -0.14)), 'body')
    legs = {}
    angles = [-55, -20, 15, 50]                # front to back, degrees from lateral
    for side, sx in (('L', 1), ('R', -1)):
        for i, a in enumerate(angles):
            n = '%s%d' % (side, i + 1)
            ang = math.radians(a)
            o = Vector((sx * math.cos(ang), math.sin(ang), 0)).normalized()
            root = ceph + Vector((sx * 0.1, 0.04 + i * 0.045 - 0.07, -0.02))
            reach = 0.62 if i in (0, 3) else 0.55
            knee = root + o * reach * 0.42 + Z * 0.3
            ankle = root + o * reach * 0.95 + Z * 0.05
            tip = root + o * reach * 1.18 - Z * (H - 0.03)
            tip.z = 0.02
            r.bone('leg' + n + 'a', root, knee, 'body')
            r.bone('leg' + n + 'b', knee, ankle, 'leg' + n + 'a')
            r.bone('leg' + n + 'c', ankle, tip, 'leg' + n + 'b')
            legs[n] = (root, knee, ankle, tip, o)
    r.end_bones()
    r.material('Fur', (0.6, 0.6, 0.6), 0.55, vcol=True)
    r.material('Eye', (0.05, 0.02, 0.02), 0.05, emit=(0.9, 0.15, 0.05), strength=1.2)
    r.material('Fang', (0.12, 0.1, 0.08), 0.3)
    hairy = mottle((0.32, 0.3, 0.28), (0.6, 0.56, 0.5), freq=9.0, amt=0.25)
    # cephalothorax, abdomen with a pale back marking
    r.ellipsoid('body', ceph, (0.17, 0.21, 0.12), colour=hairy, seg=(16, 10))
    r.ellipsoid('body', ceph + Vector((0, -0.17, 0.02)), (0.09, 0.07, 0.08), colour=hairy)

    def abd_col(co, n):
        c = Vector(hairy(co, n))
        rel = co - abd
        # hourglass / chevrons on the back
        if n.z > 0.3 and abs(rel.x) < 0.06 + 0.05 * math.cos(rel.y * 18.0):
            c = c.lerp(Vector((0.92, 0.88, 0.8)), 0.65)
        return (c.x, c.y, c.z)
    r.ellipsoid('abdomen', abd, (0.27, 0.36, 0.25), colour=abd_col, seg=(20, 12), bumps=0.04)
    r.ellipsoid('abdomen', abd + Vector((0, 0.34, -0.04)), (0.05, 0.04, 0.04), colour=hairy)
    for k, sx in (('fangL', 1), ('fangR', -1)):
        r.segment(k, ceph + Vector((sx * 0.05, -0.2, 0.0)), ceph + Vector((sx * 0.05, -0.25, -0.07)), 0.035, 0.03, colour=hairy)
        r.cone(k, ceph + Vector((sx * 0.05, -0.25, -0.07)), ceph + Vector((sx * 0.035, -0.22, -0.16)), 0.022, 'Fang')
    # eight eyes
    for (ex, ey, ez, er) in ((0.04, -0.27, 0.06, 0.028), (0.085, -0.25, 0.075, 0.02), (0.03, -0.24, 0.1, 0.017), (0.09, -0.2, 0.1, 0.015)):
        for sx in (1, -1):
            r.ellipsoid('body', ceph + Vector((sx * ex, ey + 0.06, ez)), (er, er, er), mat='Eye', seg=(8, 6))
    for n, (root, knee, ankle, tip, o) in legs.items():
        jb = lambda co: False
        r.segment('leg' + n + 'a', root, knee, 0.045, 0.036, colour=hairy)
        r.segment('leg' + n + 'b', knee, ankle, 0.036, 0.026, colour=hairy)
        r.segment('leg' + n + 'c', ankle, tip, 0.024, 0.01, colour=mottle((0.2, 0.19, 0.18), (0.35, 0.33, 0.3)))
        r.ellipsoid('leg' + n + 'a', knee, (0.042, 0.042, 0.042), colour=mottle((0.22, 0.2, 0.19), (0.3, 0.28, 0.26)))
    r.make_mesh()
    up = lambda n: legs[n][4].cross(Z).normalized()          # lift axis for leg n

    def gait(f, t, amp, lift, bob, speed=1):
        ph = t * 2 * math.pi * speed
        poses = {}
        for n in legs:
            side, i = n[0], int(n[1])
            off = 0 if (side == 'L') == (i % 2 == 1) else math.pi
            s = math.sin(ph + off)
            c = max(0.0, math.cos(ph + off))
            poses['leg' + n + 'a'] = [(Z, s * amp), (up(n), c * lift)]
            poses['leg' + n + 'b'] = [(up(n), -c * lift * 0.6)]
        poses['abdomen'] = [(X, math.sin(ph * 2) * 0.05), (Z, math.sin(ph) * 0.06)]
        poses['body'] = [(Z, math.sin(ph) * 0.04)]
        r.key(f, poses, {'body': Vector((0, 0, abs(math.sin(ph)) * bob))})
    r.action('Walk', 30, lambda f, t: gait(f, t, 0.28, 0.35, 0.02))
    r.action('Run', 16, lambda f, t: gait(f, t, 0.42, 0.5, 0.035))

    def idle(f, t):
        ph = t * 2 * math.pi
        poses = {'abdomen': [(X, math.sin(ph) * 0.06)],
                 'fangL': [(X, max(0, math.sin(ph * 3)) * 0.25)], 'fangR': [(X, max(0, math.sin(ph * 3 + 0.4)) * 0.25)]}
        for n in ('L1', 'R1'):
            poses['leg' + n + 'a'] = [(up(n), max(0, math.sin(ph * 2 + (0 if n[0] == 'L' else 1.5))) * 0.25)]
        r.key(f, poses, {'body': Vector((0, 0, math.sin(ph) * 0.012))})
    r.action('Idle', 90, idle)

    # attacks, 1 s at 30 fps; the strike lands at t = 0.38 (HIT_TIME)
    HIT = 0.38

    def plunge(f, t):
        """Rear up with the front legs raised, then plunge the fangs down."""
        w = K.env(t, 0.0, 0.24, 0.27, 0.36)
        s = K.snap(t, 0.26, HIT, 0.5, 0.92)
        fang = K.env(t, 0.3, HIT, 0.45, 0.62)
        poses = {'body': [(X, -0.55 * w + 0.2 * s)], 'abdomen': [(X, 0.45 * w - 0.15 * s)],
                 'fangL': [(X, -0.4 * w + 0.9 * fang)], 'fangR': [(X, -0.4 * w + 0.9 * fang)]}
        for n in ('L1', 'R1', 'L2', 'R2'):
            k = 1.0 if n[1] == '1' else 0.55
            sd = 1 if n[0] == 'L' else -1
            poses['leg' + n + 'a'] = [(up(n), (1.0 * w - 0.3 * s) * k), (Z, -sd * 0.45 * s * k)]
            poses['leg' + n + 'b'] = [(up(n), (-0.9 * w + 0.45 * s) * k)]
        for n in ('L3', 'R3', 'L4', 'R4'):
            poses['leg' + n + 'a'] = [(up(n), -0.2 * w + 0.1 * s)]
        r.key(f, poses, {'body': Vector((0, 0.08 * w - 0.3 * s, 0.12 * w))})

    def stabs(f, t):
        """Two stabs with the front legs, left then right."""
        poses = {}
        up_ = 0.0
        st = {}
        for n, t0 in (('L1', 0.0), ('R1', 0.2)):
            rz = K.env(t, 0.02 + t0, 0.22 + t0, 0.25 + t0, HIT + t0)
            st[n] = K.snap(t, 0.25 + t0, HIT + t0, 0.42 + t0, 0.62 + t0)
            sd = 1 if n[0] == 'L' else -1
            poses['leg' + n + 'a'] = [(up(n), 1.3 * rz + 0.45 * st[n]), (Z, -sd * (0.35 * rz + 0.45 * st[n]))]
            poses['leg' + n + 'b'] = [(up(n), -0.5 * rz - 1.2 * st[n])]
            poses['leg' + n + 'c'] = [(up(n), -0.3 * rz - 0.6 * st[n])]
            up_ = max(up_, rz, st[n])
        chat = abs(K.wobble(t, 0.2, 0.8, 4.0))
        poses['body'] = [(X, -0.22 * up_), (Z, 0.12 * (st['L1'] - st['R1']))]
        poses['abdomen'] = [(X, 0.2 * up_)]
        poses['fangL'] = [(X, 0.5 * chat)]
        poses['fangR'] = [(X, 0.5 * chat)]
        r.key(f, poses, {'body': Vector((0, -0.12 * (st['L1'] + st['R1']), 0.06 * up_))})

    def leap(f, t):
        """Crouch, leap forward and land fangs first."""
        c = K.env(t, 0.0, 0.18, 0.2, 0.26)
        j = K.ph(t, 0.2, HIT)
        air = math.sin(math.pi * j)
        fwd = K.sm(j) * (1.0 - K.sm(K.ph(t, 0.55, 1.0)))
        land = K.env(t, HIT - 0.03, HIT + 0.02, 0.45, 0.72)
        fang = K.env(t, 0.22, 0.3, HIT + 0.02, 0.5)
        poses = {'body': [(X, 0.15 * c - 0.3 * air + 0.12 * land)], 'abdomen': [(X, -0.2 * c + 0.25 * air)],
                 'fangL': [(X, -0.4 * fang + 0.8 * land)], 'fangR': [(X, -0.4 * fang + 0.8 * land)]}
        for n in legs:
            front = int(n[1]) <= 2
            poses['leg' + n + 'a'] = [(up(n), 0.25 * c + (0.75 if front else 0.35) * air - 0.15 * land)]
            poses['leg' + n + 'b'] = [(up(n), -0.35 * c - 0.45 * air)]
        r.key(f, poses, {'body': Vector((0, -0.5 * fwd, -0.05 * c + 0.32 * air - 0.02 * land))})
    r.action('Attack', 30, plunge, loop=False, step=1)
    r.action('Attack2', 30, stabs, loop=False, step=1)
    r.action('Attack3', 30, leap, loop=False, step=1)

    def hit(f, t):
        a = math.sin(t * math.pi)
        r.key(f, {'body': [(X, 0.2 * a), (Z, 0.15 * a)], 'abdomen': [(X, -0.2 * a)]}, {'body': Vector((0, 0.08 * a, 0))})
    r.action('Hit', 14, hit, loop=False)

    def death(f, t):
        a = min(1.0, t * 1.4)
        e = a * a * (3 - 2 * a)
        poses = {'root': [(Y, e * 2.6)], 'abdomen': [(X, 0.3 * e)]}
        for n in legs:
            poses['leg' + n + 'a'] = [(up(n), 0.6 * e)]
            poses['leg' + n + 'b'] = [(up(n), -1.4 * e)]
            poses['leg' + n + 'c'] = [(up(n), -0.8 * e)]
        r.key(f, poses, {'root': Vector((0, 0, math.sin(a * math.pi) * 0.25 + e * 0.5))})
    r.action('Death', 36, death, loop=False)
    r.export()


# ================================================================== SCORPION
def scorpion():
    r = Rig('scorpion')
    H = 0.36
    thor = Vector((0, -0.05, H))
    r.bone('root', (0, 0, 0), (0, -0.3, 0))
    r.bone('body', thor + Vector((0, 0.25, 0)), thor + Vector((0, -0.25, 0)), 'root')
    # tail: five segments rising and curling forward over the back, stinger
    tail = [thor + Vector((0, 0.42, 0.02))]
    dirs = [(0.0, 1.0, 0.25), (0.0, 0.8, 0.8), (0.0, 0.2, 1.0), (0.0, -0.5, 0.9), (0.0, -0.95, 0.35)]
    lens = [0.2, 0.19, 0.18, 0.17, 0.16]
    for d, L in zip(dirs, lens):
        tail.append(tail[-1] + Vector(d).normalized() * L)
    par = 'body'
    for i in range(5):
        r.bone('tail%d' % (i + 1), tail[i], tail[i + 1], par)
        par = 'tail%d' % (i + 1)
    sting = tail[5] + Vector((0, -0.14, -0.12))
    r.bone('sting', tail[5], sting, 'tail5')
    # claws
    claws = {}
    for side, sx in (('L', 1), ('R', -1)):
        sh = thor + Vector((sx * 0.13, -0.26, 0.0))
        el = sh + Vector((sx * 0.2, -0.12, 0.04))
        wr = el + Vector((-sx * 0.02, -0.24, 0.0))
        tip = wr + Vector((0, -0.2, -0.02))
        r.bone('arm' + side, sh, el, 'body')
        r.bone('fore' + side, el, wr, 'arm' + side)
        r.bone('claw' + side, wr, tip, 'fore' + side)
        r.bone('pinch' + side, wr + Vector((-sx * 0.04, 0, 0)), tip + Vector((-sx * 0.07, 0.02, 0)), 'fore' + side)
        claws[side] = (sh, el, wr, tip, sx)
    legs = {}
    for side, sx in (('L', 1), ('R', -1)):
        for i, a in enumerate((-25, 0, 25, 50)):
            n = '%s%d' % (side, i + 1)
            ang = math.radians(a)
            o = Vector((sx * math.cos(ang), math.sin(ang), 0)).normalized()
            root = thor + Vector((sx * 0.13, -0.12 + i * 0.1, -0.05))
            knee = root + o * 0.2 + Z * 0.14
            tip = root + o * 0.42
            tip.z = 0.02
            r.bone('leg' + n + 'a', root, knee, 'body')
            r.bone('leg' + n + 'b', knee, tip, 'leg' + n + 'a')
            legs[n] = (root, knee, tip, o)
    r.end_bones()
    r.material('Fur', (0.6, 0.6, 0.6), 0.35, vcol=True)
    r.material('Sting', (0.12, 0.08, 0.06), 0.2, emit=(0.6, 0.15, 0.05), strength=0.4)
    r.material('Eye', (0.02, 0.02, 0.02), 0.05)
    shell = mottle((0.42, 0.38, 0.32), (0.75, 0.7, 0.6), freq=5.0, amt=0.15)
    # segmented carapace plates
    for i in range(6):
        c = thor + Vector((0, -0.2 + i * 0.1, 0.0))
        w = 0.17 - abs(i - 2) * 0.015
        r.ellipsoid('body', c, (w, 0.075, 0.085), colour=shell, seg=(14, 8))
    r.ellipsoid('body', thor + Vector((0, -0.28, -0.01)), (0.12, 0.08, 0.07), colour=shell)
    for sx in (1, -1):
        r.ellipsoid('body', thor + Vector((sx * 0.04, -0.32, 0.05)), (0.016, 0.016, 0.016), mat='Eye', seg=(8, 6))
    for i in range(5):
        a, b = tail[i], tail[i + 1]
        r.segment('tail%d' % (i + 1), a, b, 0.075 - i * 0.008, 0.07 - i * 0.008, colour=shell)
    r.ellipsoid('sting', tail[5] + Vector((0, -0.03, -0.02)), (0.06, 0.07, 0.055), colour=shell)
    r.cone('sting', tail[5] + Vector((0, -0.07, -0.05)), sting, 0.028, 'Sting')
    for side, (sh, el, wr, tip, sx) in claws.items():
        r.segment('arm' + side, sh, el, 0.045, 0.045, colour=shell)
        r.segment('fore' + side, el, wr, 0.05, 0.07, colour=shell)
        r.ellipsoid('fore' + side, wr + Vector((0, 0.02, 0)), (0.085, 0.1, 0.06), colour=shell)
        r.segment('claw' + side, wr, tip, 0.05, 0.015, colour=shell)
        r.segment('pinch' + side, wr + Vector((-sx * 0.04, 0, 0)), tip + Vector((-sx * 0.07, 0.02, 0)), 0.03, 0.01, colour=shell)
    for n, (root, knee, tip, o) in legs.items():
        r.segment('leg' + n + 'a', root, knee, 0.026, 0.022, colour=shell)
        r.segment('leg' + n + 'b', knee, tip, 0.022, 0.008, colour=shell)
    r.make_mesh()
    up = lambda n: legs[n][3].cross(Z).normalized()

    def gait(f, t, amp, lift, speed=1):
        ph = t * 2 * math.pi * speed
        poses = {}
        for n in legs:
            side, i = n[0], int(n[1])
            off = 0 if (side == 'L') == (i % 2 == 1) else math.pi
            s = math.sin(ph + off)
            c = max(0.0, math.cos(ph + off))
            poses['leg' + n + 'a'] = [(Z, s * amp), (up(n), c * lift)]
        poses['tail1'] = [(Z, math.sin(ph) * 0.05)]
        poses['tail3'] = [(X, math.sin(ph * 2) * 0.05)]
        poses['armL'] = [(Z, math.sin(ph) * 0.06)]
        poses['armR'] = [(Z, math.sin(ph) * 0.06)]
        r.key(f, poses)
    r.action('Walk', 30, lambda f, t: gait(f, t, 0.3, 0.3))
    r.action('Run', 14, lambda f, t: gait(f, t, 0.45, 0.45))

    def idle(f, t):
        ph = t * 2 * math.pi
        r.key(f, {'tail2': [(X, math.sin(ph) * 0.06)], 'tail4': [(X, math.sin(ph + 1) * 0.08)],
                  'sting': [(X, math.sin(ph * 2) * 0.1)],
                  'pinchL': [(Z, -max(0, math.sin(ph * 3)) * 0.3)], 'pinchR': [(Z, max(0, math.sin(ph * 3 + 1)) * 0.3)],
                  'armL': [(Z, math.sin(ph) * 0.08)], 'armR': [(Z, -math.sin(ph) * 0.08)]})
    r.action('Idle', 90, idle)

    # attacks, 1 s at 30 fps; the strike lands at t = 0.45 (HIT_TIME)
    HIT = 0.45
    S = 1.0             # tail sign: S * angle about X brings the stinger forward and down

    def tail(curl, strike, q=0.0):
        """Cock the tail (curl back) or drive the sting forward (strike)."""
        return {'tail1': [(X, -S * 0.25 * curl + S * 0.18 * strike)], 'tail2': [(X, -S * 0.3 * curl + S * 0.3 * strike)],
                'tail3': [(X, -S * 0.25 * curl + S * 0.38 * strike)], 'tail4': [(X, -S * 0.1 * curl + S * 0.45 * strike + 0.08 * q)],
                'sting': [(X, -S * 0.2 * curl + S * 0.6 * strike + 0.15 * q)]}

    def claws(l_open, r_open, l_snap=0.0, r_snap=0.0):
        """Arms spread / pincers open; a snap swings the arm in and shuts it."""
        return {'armL': [(Z, 0.3 * l_open - 0.45 * l_snap)], 'armR': [(Z, -0.3 * r_open + 0.45 * r_snap)],
                'pinchL': [(Z, -0.5 * l_open + 0.2 * l_snap)], 'pinchR': [(Z, 0.5 * r_open - 0.2 * r_snap)]}

    def sting(f, t):
        """Cock the tail, hold, strike with an overshoot, quiver."""
        w = K.env(t, 0.0, 0.3, 0.34, 0.42)
        s = K.snap(t, 0.34, HIT, 0.58, 0.95)
        q = K.wobble(t, HIT, 0.7, 4.0)
        op = K.env(t, 0.05, 0.3, 0.5, 0.85)
        poses = tail(w, s, q)
        poses.update(claws(op, op))
        poses['body'] = [(X, 0.08 * w - 0.12 * s)]
        r.key(f, poses, {'body': Vector((0, 0.06 * w - 0.12 * s, 0))})

    def pincers(f, t):
        """Left pincer, then right, the body twisting into each."""
        op = K.env(t, 0.0, 0.22, 0.6, 0.9)
        l = K.snap(t, 0.24, HIT - 0.08, 0.45, 0.7)
        rr = K.snap(t, 0.42, 0.55, 0.62, 0.9)
        poses = tail(0.4 * op, 0.0)
        poses.update(claws(op * (1 - l), op * (1 - rr), l, rr))
        poses['body'] = [(Z, -0.15 * l + 0.15 * rr), (X, -0.05 * (l + rr))]
        r.key(f, poses, {'body': Vector((0, -0.1 * (l + rr), 0))})

    def grab(f, t):
        """Seize with both pincers, then sting while holding."""
        op = K.env(t, 0.0, 0.16, 0.18, 0.26)
        hold = K.snap(t, 0.18, 0.28, 0.6, 0.85)
        w = K.env(t, 0.1, 0.3, 0.34, 0.42)
        s = K.snap(t, 0.34, HIT, 0.58, 0.95)
        poses = tail(w, s, K.wobble(t, HIT, 0.68, 3.0))
        poses.update(claws(op, op, hold, hold))
        poses['body'] = [(X, -0.08 * hold)]
        r.key(f, poses, {'body': Vector((0, -0.12 * hold, 0))})
    r.action('Attack', 30, sting, loop=False, step=1)
    r.action('Attack2', 30, pincers, loop=False, step=1)
    r.action('Attack3', 30, grab, loop=False, step=1)

    def hit(f, t):
        a = math.sin(t * math.pi)
        r.key(f, {'body': [(X, 0.15 * a), (Z, 0.12 * a)], 'tail2': [(X, 0.2 * a)]}, {'body': Vector((0, 0.06 * a, 0))})
    r.action('Hit', 14, hit, loop=False)

    def death(f, t):
        a = min(1.0, t * 1.4)
        e = a * a * (3 - 2 * a)
        poses = {'root': [(Y, e * 0.5)], 'tail1': [(X, -0.5 * e)], 'tail2': [(X, -0.5 * e)], 'tail3': [(X, -0.4 * e)],
                 'armL': [(Z, 0.4 * e)], 'armR': [(Z, -0.4 * e)]}
        for n in legs:
            poses['leg' + n + 'a'] = [(up(n), 0.5 * e)]
            poses['leg' + n + 'b'] = [(up(n), -1.0 * e)]
        r.key(f, poses, {'root': Vector((0, 0, -0.12 * e))})
    r.action('Death', 36, death, loop=False)
    r.export()


# ================================================================== GOLEM
def golem():
    r = Rig('golem')
    hip = Vector((0, 0.05, 0.95))
    chest = Vector((0, 0.0, 1.55))
    r.bone('root', (0, 0, 0), (0, -0.3, 0))
    r.bone('hips', hip, hip + Vector((0, 0, 0.2)), 'root')
    r.bone('spine', hip + Vector((0, 0, 0.2)), chest, 'hips')
    r.bone('head', chest + Vector((0, -0.12, 0.35)), chest + Vector((0, -0.18, 0.65)), 'spine')
    arms = {}
    for side, sx in (('L', 1), ('R', -1)):
        sh = chest + Vector((sx * 0.5, 0, 0.18))
        el = sh + Vector((sx * 0.18, 0.0, -0.5))
        wr = el + Vector((sx * 0.02, -0.08, -0.48))
        fist = wr + Vector((0, -0.02, -0.25))
        r.bone('shoulder' + side, chest + Vector((sx * 0.15, 0, 0.18)), sh, 'spine')
        r.bone('upper' + side, sh, el, 'shoulder' + side)
        r.bone('fore' + side, el, wr, 'upper' + side)
        r.bone('fist' + side, wr, fist, 'fore' + side)
        arms[side] = (sh, el, wr, fist, sx)
    legs = {}
    for side, sx in (('L', 1), ('R', -1)):
        th = hip + Vector((sx * 0.25, 0, -0.05))
        kn = Vector((sx * 0.28, -0.04, 0.48))
        an = Vector((sx * 0.28, 0.02, 0.12))
        toe = Vector((sx * 0.28, -0.2, 0.02))
        r.bone('thigh' + side, th, kn, 'hips')
        r.bone('shin' + side, kn, an, 'thigh' + side)
        r.bone('foot' + side, an, toe, 'shin' + side)
        legs[side] = (th, kn, an, toe, sx)
    r.end_bones()
    r.material('Fur', (0.6, 0.6, 0.6), 0.9, vcol=True)
    r.material('Glow', (1.0, 0.6, 0.2), 0.3, emit=(1.0, 0.5, 0.12), strength=2.2)
    r.material('Moss', (0.25, 0.4, 0.15), 0.95)

    def stone(seed):
        base = mottle((0.36, 0.35, 0.33), (0.52, 0.5, 0.47), freq=3.0, amt=0.25, seed=seed)

        def f(co, n):
            c = Vector(base(co, n))
            # cracks / strata: dark thin bands
            if abs(math.sin(co.z * 23.0 + noise.noise(co * 3.0) * 3.0)) < 0.08:
                c *= 0.55
            return (c.x, c.y, c.z)
        return f
    seed = 0.0

    def boulder(bone, c, s, **kw):
        nonlocal seed
        seed += 1.37
        r.rock(bone, c, s, colour=stone(seed), seed=seed, **kw)
    # torso: big chest boulder, belly stones, back slabs
    boulder('spine', chest + Vector((0, 0.02, 0.02)), (0.5, 0.36, 0.42))
    boulder('spine', chest + Vector((0, 0.18, 0.12)), (0.38, 0.22, 0.3))
    boulder('hips', hip + Vector((0, 0, 0.18)), (0.36, 0.28, 0.22))
    boulder('hips', hip + Vector((0, 0.03, -0.02)), (0.38, 0.26, 0.18))
    # glowing core in a crack of the chest
    r.ellipsoid('spine', chest + Vector((0, -0.33, 0.0)), (0.1, 0.06, 0.12), mat='Glow', seg=(10, 6))
    for sx in (1, -1):
        r.ellipsoid('spine', chest + Vector((sx * 0.2, -0.28, 0.25)), (0.05, 0.04, 0.03), mat='Glow', seg=(8, 6))
    # moss on the shoulders
    for sx in (1, -1):
        r.rock('spine', chest + Vector((sx * 0.3, 0.1, 0.38)), (0.16, 0.14, 0.05), mat='Moss', seed=sx * 4.0, sub=1)
    # head: small heavy stone sunk between the shoulders, glowing eyes
    hc = chest + Vector((0, -0.16, 0.5))
    boulder('head', hc, (0.2, 0.19, 0.17))
    boulder('head', hc + Vector((0, 0.02, 0.12)), (0.16, 0.14, 0.07))
    for sx in (1, -1):
        r.ellipsoid('head', hc + Vector((sx * 0.08, -0.17, 0.02)), (0.035, 0.02, 0.022), mat='Glow', seg=(8, 6))
    for side, (sh, el, wr, fist, sx) in arms.items():
        boulder('shoulder' + side, sh + Vector((0, 0, 0.05)), (0.26, 0.24, 0.22))
        boulder('upper' + side, sh.lerp(el, 0.55), (0.16, 0.16, 0.26))
        boulder('fore' + side, el.lerp(wr, 0.5), (0.18, 0.18, 0.28))
        boulder('fist' + side, fist + Vector((0, 0, 0.04)), (0.24, 0.22, 0.2))
        r.ellipsoid('fore' + side, el.lerp(wr, 0.5) + Vector((sx * 0.1, -0.08, 0)), (0.03, 0.03, 0.08), mat='Glow', seg=(6, 4))
    for side, (th, kn, an, toe, sx) in legs.items():
        boulder('thigh' + side, th.lerp(kn, 0.5), (0.2, 0.2, 0.27))
        boulder('shin' + side, kn.lerp(an, 0.5), (0.18, 0.18, 0.24))
        boulder('foot' + side, an.lerp(toe, 0.5) + Vector((0, 0, 0.0)), (0.17, 0.24, 0.1))
    r.make_mesh()

    def walk(f, t, amp, bob, lean=0.0):
        ph = t * 2 * math.pi
        s = math.sin(ph)
        poses = {'thighL': [(X, s * amp)], 'thighR': [(X, -s * amp)],
                 'shinL': [(X, -max(0, -math.cos(ph)) * amp * 1.2)], 'shinR': [(X, -max(0, math.cos(ph)) * amp * 1.2)],
                 'upperL': [(X, -s * amp * 0.7)], 'upperR': [(X, s * amp * 0.7)],
                 'foreL': [(X, 0.25)], 'foreR': [(X, 0.25)],
                 'spine': [(Z, s * 0.08), (X, -lean)], 'hips': [(Y, s * 0.04)], 'head': [(Z, -s * 0.05)]}
        r.key(f, poses, {'hips': Vector((0, 0, abs(math.cos(ph)) * bob - bob))})
    r.action('Walk', 40, lambda f, t: walk(f, t, 0.32, 0.04))
    r.action('Run', 24, lambda f, t: walk(f, t, 0.5, 0.07, 0.12))

    def idle(f, t):
        ph = t * 2 * math.pi
        r.key(f, {'spine': [(X, math.sin(ph) * 0.03)], 'head': [(Z, math.sin(ph * 0.5) * 0.15)],
                  'upperL': [(Y, math.sin(ph) * 0.04)], 'upperR': [(Y, -math.sin(ph) * 0.04)],
                  'foreL': [(X, 0.2)], 'foreR': [(X, 0.2)]},
              {'hips': Vector((0, 0, math.sin(ph) * 0.015))})
    r.action('Idle', 90, idle)

    # attacks, 1.2 s at 30 fps; the blow lands at 0.55 s (t = 0.46, HIT_TIME)
    HIT = 0.46

    def slam(f, t):
        """Both fists raised overhead, held, then brought down on the target."""
        up_ = K.env(t, 0.0, 0.34, 0.38, HIT)
        s = K.snap(t, 0.38, HIT, 0.62, 0.95)
        sq = K.env(t, HIT - 0.02, HIT + 0.03, 0.55, 0.78)
        shake = K.wobble(t, HIT, 0.62, 3.0)
        poses = {}
        for sd in 'LR':
            poses['upper' + sd] = [(X, -2.7 * up_ - 1.15 * s)]
            poses['fore' + sd] = [(X, -0.5 * up_ - 0.25 * s)]
            poses['fist' + sd] = [(X, -0.3 * up_)]
        poses.update({'spine': [(X, -0.22 * up_ + 0.42 * s + 0.04 * shake)], 'head': [(X, 0.15 * up_ - 0.1 * s)],
                      'thighL': [(X, -0.35 * sq)], 'thighR': [(X, -0.35 * sq)],
                      'shinL': [(X, 0.6 * sq)], 'shinR': [(X, 0.6 * sq)]})
        r.key(f, poses, {'hips': Vector((0, -0.06 * s, -0.16 * sq + 0.05 * up_))})

    def hook(f, t):
        """Wind back to the right and swing a right hook across."""
        w = K.env(t, 0.0, 0.34, 0.37, 0.44)
        s = K.snap(t, 0.36, HIT, 0.62, 0.95)
        poses = {'spine': [(Z, -0.5 * w + 0.6 * s), (X, -0.08 * w + 0.15 * s)], 'head': [(Z, 0.25 * w - 0.2 * s)],
                 'upperR': [(X, 0.6 * w - 1.5 * s), (Y, 0.6 * w + 0.35 * s)],
                 'foreR': [(X, -0.3 * w - 0.6 * s)],
                 'upperL': [(X, -0.5 * w - 0.3 * s), (Y, -0.2 * w)], 'foreL': [(X, -0.9 * w - 0.5 * s)],
                 'thighL': [(X, -0.3 * s)], 'shinL': [(X, 0.25 * s)], 'thighR': [(X, 0.15 * w)]}
        r.key(f, poses, {'hips': Vector((0, -0.08 * s, -0.04 * s))})

    def stomp(f, t):
        """Lift a foot high, arms out, and stamp the ground."""
        lift = K.env(t, 0.0, 0.34, 0.38, HIT)
        s = K.snap(t, 0.38, HIT, 0.6, 0.95)
        sq = K.env(t, HIT - 0.02, HIT + 0.03, 0.55, 0.78)
        poses = {'thighR': [(X, -1.45 * lift - 0.2 * s)], 'shinR': [(X, 1.3 * lift + 0.1 * s)],
                 'thighL': [(X, -0.25 * sq)], 'shinL': [(X, 0.4 * sq)],
                 'upperL': [(Y, -0.7 * lift - 0.3 * s), (X, -0.2 * s)], 'upperR': [(Y, 0.7 * lift + 0.3 * s), (X, -0.2 * s)],
                 'foreL': [(X, -0.4 * lift)], 'foreR': [(X, -0.4 * lift)],
                 'spine': [(X, -0.15 * lift + 0.3 * s)], 'head': [(X, 0.1 * s)]}
        r.key(f, poses, {'hips': Vector((0, -0.04 * s, 0.06 * lift - 0.15 * sq))})
    r.action('Attack', 36, slam, loop=False, step=1)
    r.action('Attack2', 36, hook, loop=False, step=1)
    r.action('Attack3', 36, stomp, loop=False, step=1)

    def hit(f, t):
        a = math.sin(t * math.pi)
        r.key(f, {'spine': [(X, 0.18 * a), (Z, 0.1 * a)], 'head': [(X, 0.15 * a)]}, {'hips': Vector((0, 0.05 * a, 0))})
    r.action('Hit', 16, hit, loop=False)

    def death(f, t):
        a = min(1.0, t * 1.3)
        e = a * a * (3 - 2 * a)
        r.key(f, {'root': [(X, e * 1.5)], 'spine': [(X, -0.2 * e)], 'upperL': [(X, 0.4 * e), (Y, 0.5 * e)],
                  'upperR': [(X, 0.4 * e), (Y, -0.5 * e)], 'thighL': [(X, -0.5 * e)], 'shinL': [(X, -0.9 * e)],
                  'thighR': [(X, -0.3 * e)], 'shinR': [(X, -0.6 * e)], 'head': [(X, 0.4 * e)]},
              {'root': Vector((0, 0, 0.1 * math.sin(a * math.pi)))})
    r.action('Death', 40, death, loop=False)
    r.export()


BUILDERS = {'spider': spider, 'scorpion': scorpion, 'golem': golem}

if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(BUILDERS)
    for n in want:
        BUILDERS[n]()
