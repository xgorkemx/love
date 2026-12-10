"""Project-original animated quadruped creatures (boar, wolf, cat) for the PC client.

Each creature: a bone graph turned into a body with Blender's Skin modifier,
smoothed, skinned to an armature with automatic weights, vertex-coloured fur
(darker back, lighter belly, noise), plus rigid extras (tusks, ears, snout).
Actions are keyframed procedurally: Idle, Walk, Run, Attack, Hit, Death.
Facing -Y in Blender (= +Z in Godot), feet on z = 0, 1 unit = 1 m.

Run: blender -b --factory-startup --python tools/pc/build_creatures.py
"""
import bpy, bmesh, math, os, random, sys
from mathutils import noise
from mathutils import Vector, Matrix, Euler, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import anim_kit as K
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
## moment the bite lands (s from the start of an attack); the game applies
## the damage then (CreatureModel.HIT_TIME)
HIT = 0.35
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'creatures')
FPS = 30
## Optional hook (tools/pc/rig_mint.py): called before export with
## (name, armature, body) and may put another mesh on the rig.
PRE_EXPORT = None

SPECIES = {
    'boar': dict(len=1.2, height=0.86, girth=0.36, head=0.24, snout=0.26, neck=0.1, leg=0.075, tail=0.22,
                 radii=[0.02, 0.05, 0.3, 0.36, 0.4, 0.33, 0.24, 0.15, 0.1],
                 back=(0.16, 0.11, 0.08), belly=(0.32, 0.24, 0.17), tusks=True, ears=0.12, mane=True, gait=0.9),
    'wolf': dict(len=1.1, height=0.92, girth=0.22, head=0.14, snout=0.2, neck=0.26, leg=0.05, tail=0.5,
                 radii=[0.05, 0.07, 0.19, 0.2, 0.25, 0.23, 0.14, 0.08, 0.045],
                 back=(0.28, 0.27, 0.25), belly=(0.62, 0.6, 0.55), tusks=False, ears=0.11, mane=False, gait=1.25),
    # snow leopard / big cat: long low body, small round head, very long tail, rosettes
    'cat': dict(len=1.25, height=0.8, girth=0.2, head=0.12, snout=0.07, neck=0.17, leg=0.052, tail=0.95,
                radii=[0.045, 0.06, 0.17, 0.19, 0.21, 0.18, 0.125, 0.075, 0.05],
                back=(0.74, 0.7, 0.62), belly=(0.93, 0.91, 0.86), tusks=False, ears=0.06, mane=False, gait=1.35, spots=True),
    # riding animals (rig_mounts.py: horses, camels, yak, zebra, reindeer):
    # long legs, a neck that rises (neck_up, radians) and a long head that
    # points down; a four-beat walk and a rotary gallop instead of the trot
    'horse': dict(len=1.45, height=1.55, girth=0.3, head=0.2, snout=0.3, neck=0.6, leg=0.06, tail=0.55,
                  radii=[0.03, 0.06, 0.3, 0.33, 0.36, 0.3, 0.16, 0.1, 0.07],
                  back=(0.4, 0.27, 0.16), belly=(0.55, 0.4, 0.28), tusks=False, ears=0.12, mane=False, gait=1.0,
                  neck_up=0.85, walk='four_beat', run='gallop'),
}

## Leg phases (share of the cycle at which each leg is furthest forward).
## trot: diagonal pairs together. four_beat: the walk of horses and camels,
## hind then front on one side, then the other (LH, LF, RH, RF a quarter
## apart). gallop: a rotary gallop, hind pair then front pair, each pair a
## little apart (one beat with all four feet off the ground).
PHASES = {
    'trot': {'FL': 0.0, 'BR': 0.0, 'FR': 0.5, 'BL': 0.5},
    'four_beat': {'BL': 0.0, 'FL': 0.25, 'BR': 0.5, 'FR': 0.75},
    'gallop': {'BL': 0.0, 'BR': 0.12, 'FR': 0.42, 'FL': 0.54},
}


def build(name, sp):
    kind = sp.get('kind', name)       # the base species (a pet built on its rig has its own name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    L, Hh, G = sp['len'], sp['height'], sp['girth']
    leg_top = Hh - G * 0.6
    hip = Vector((0, L * 0.42, leg_top + G * 0.25))
    chest = Vector((0, -L * 0.3, leg_top + G * 0.35))
    neck_base = chest + Vector((0, -G * 0.4, G * 0.35))
    if 'neck_up' in sp:          # a neck that rises at an angle, the head hangs down from it
        a = sp['neck_up']
        head_c = neck_base + Vector((0, -sp['neck'] * math.cos(a) - sp['head'] * 0.5, sp['neck'] * math.sin(a)))
        nose = head_c + Vector((0, -sp['head'] - sp['snout'] * 0.8, -sp['head'] * 0.4 - sp['snout'] * 0.55))
    else:
        head_c = neck_base + Vector((0, -sp['neck'] - sp['head'] * 0.8, sp['neck'] * 0.4 + 0.05))
        nose = head_c + Vector((0, -sp['head'] - sp['snout'], -sp['head'] * 0.35))
    # ---------------- armature
    arm_data = bpy.data.armatures.new(name + '_rig')
    arm = bpy.data.objects.new('Armature', arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones

    def bone(n, h, t, parent=None):
        b = eb.new(n)
        b.head, b.tail = h, t
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        return b

    bone('root', Vector((0, 0, 0)), Vector((0, -0.3, 0)))
    bone('hips', hip, hip + Vector((0, -0.2, 0)), 'root')
    bone('spine', hip + Vector((0, -0.05, 0)), chest, 'hips')
    bone('neck', neck_base, head_c + Vector((0, sp['head'] * 0.3, 0)), 'spine')
    bone('head', head_c + Vector((0, sp['head'] * 0.3, 0)), nose, 'neck')
    bone('jaw', head_c, nose + Vector((0, 0.02, -0.06)), 'head')
    t0 = hip + Vector((0, G * 0.6, G * 0.1))
    bone('tail1', t0, t0 + Vector((0, sp['tail'] * 0.5, -sp['tail'] * 0.2)), 'hips')
    bone('tail2', t0 + Vector((0, sp['tail'] * 0.5, -sp['tail'] * 0.2)), t0 + Vector((0, sp['tail'], -sp['tail'] * 0.55)), 'tail1')
    legs = {}
    for side, sx in (('L', 1), ('R', -1)):
        for end, base, par in (('F', chest, 'spine'), ('B', hip, 'hips')):
            top = base + Vector((sx * G * 0.5, 0, -G * 0.15))
            knee = Vector((top.x * 0.9, top.y + (-0.02 if end == 'F' else -0.09), leg_top * 0.52))
            ankle = Vector((top.x * 0.85, top.y + (0.01 if end == 'F' else 0.03), 0.1))
            toe = Vector((top.x, top.y - 0.08, 0.02))
            n = end + side
            bone('upper' + n, top, knee, par)
            bone('lower' + n, knee, ankle, 'upper' + n)
            bone('foot' + n, ankle, toe, 'lower' + n)
            legs[n] = (top, knee, ankle, toe)
    bpy.ops.object.mode_set(mode='OBJECT')
    # ---------------- skin body
    bm = bmesh.new()
    pts, edges, radii = [], [], []

    def chain(ps, rs):
        start = len(pts)
        for p, r in zip(ps, rs):
            pts.append(p)
            radii.append(r)
        for k in range(len(ps) - 1):
            edges.append((start + k, start + k + 1))
        return start

    tail_end = t0 + Vector((0, sp['tail'], -sp['tail'] * 0.55))
    muzzle = head_c.lerp(nose, 0.55) + Vector((0, 0, -0.02))
    body = [tail_end, t0, hip, hip.lerp(chest, 0.5), chest, neck_base, head_c, muzzle, nose]
    br = sp['radii']
    # densify: a node between every two, for a smoother skin
    dense, drad = [], []
    for k in range(len(body)):
        dense.append(body[k])
        drad.append(br[k])
        if k < len(body) - 1:
            dense.append(body[k].lerp(body[k + 1], 0.5))
            drad.append((br[k] + br[k + 1]) * 0.5)
    s0 = chain(dense, drad)
    for n, (top, knee, ankle, toe) in legs.items():
        root = s0 + (8 if n[0] == 'F' else 4)
        lr = sp['leg']
        k = chain([top, top.lerp(knee, 0.5), knee, ankle, toe], [lr * 2.4, lr * 1.9, lr * 1.2, lr * 0.85, lr * 0.8])
        edges.append((root, k))
    vs = [bm.verts.new(p) for p in pts]
    for a, b in edges:
        bm.edges.new((vs[a], vs[b]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    body_o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(body_o)
    sk = body_o.modifiers.new('skin', 'SKIN')
    sk.use_smooth_shade = True
    for v, r in zip(me.skin_vertices[0].data, radii):
        v.radius = (r, r * (1.15 if r > 0.15 else 1.0))
    me.skin_vertices[0].data[s0 + 4].use_root = True
    sub = body_o.modifiers.new('sub', 'SUBSURF')
    sub.levels = 2
    bpy.context.view_layer.objects.active = body_o
    bpy.ops.object.modifier_apply(modifier='skin')
    bpy.ops.object.modifier_apply(modifier='sub')
    # flatten the belly a little and widen the barrel
    for v in body_o.data.vertices:
        if v.co.z > leg_top * 0.95:
            v.co.x *= 1.05
    extras = []
    # ears
    for sx in (1, -1):
        bm = bmesh.new()
        e = sp['ears']
        base = head_c + Vector((sx * sp['head'] * 0.55, sp['head'] * 0.3, sp['head'] * 0.75))
        a = bm.verts.new(base + Vector((-0.05 * sx, 0, 0)))
        b = bm.verts.new(base + Vector((0.05 * sx, 0.03, 0)))
        c = bm.verts.new(base + Vector((0.03 * sx, 0.06 if kind == 'boar' else 0.01, e * (1.0 if kind == 'boar' else 1.5))))
        d = bm.verts.new(base + Vector((0, -0.02, 0.01)))
        bm.faces.new((a, b, c))
        bm.faces.new((b, d, c))
        bm.faces.new((d, a, c))
        extras.append(('ear', bm, 'head'))
    if sp['tusks']:
        for sx in (1, -1):
            bm = bmesh.new()
            base = nose + Vector((sx * 0.1, 0.1, -0.04))
            ring = [bm.verts.new(base + Vector((math.cos(i / 6 * 6.28) * 0.025, math.sin(i / 6 * 6.28) * 0.025, 0))) for i in range(6)]
            tip = bm.verts.new(base + Vector((sx * 0.08, -0.06, 0.16)))
            for i in range(6):
                bm.faces.new((ring[i], ring[(i + 1) % 6], tip))
            extras.append(('tusk', bm, 'jaw'))
    # snout disc / nose
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.11 if kind == 'boar' else 0.045)
    for v in bm.verts:
        v.co = v.co * Vector((1.0, 0.5, 0.85)) + nose + Vector((0, -0.01, 0))
    extras.append(('nose', bm, 'head'))
    # eyes: a glossy eyeball and a pupil in front of it
    for sx in (1, -1):
        ec = head_c + Vector((sx * sp['head'] * 0.62, -sp['head'] * 0.45, sp['head'] * 0.35))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.024)
        for v in bm.verts:
            v.co += ec
        extras.append(('eye', bm, 'head'))
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.013)
        for v in bm.verts:
            v.co = v.co * Vector((0.6 if kind == 'cat' else 1.0, 0.5, 1.0)) + ec + Vector((sx * 0.006, -0.017, 0.002))
        extras.append(('pupil', bm, 'head'))
    # hooves (boar) or claws (wolf, cat)
    for n, (top, knee, ankle, toe) in legs.items():
        if kind == 'boar':
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
            for v in bm.verts:
                v.co = v.co * Vector((0.05, 0.06, 0.045)) + toe + Vector((0, -0.01, 0.025))
                v.co.z = max(v.co.z, 0.0)
            extras.append(('hoof', bm, 'foot' + n))
        else:
            for cx in (-0.025, 0.0, 0.025):
                bm = bmesh.new()
                base = toe + Vector((cx, -0.035, 0.02))
                ring = [bm.verts.new(base + Vector((math.cos(i / 5 * 6.28) * 0.007, 0, math.sin(i / 5 * 6.28) * 0.007))) for i in range(5)]
                tip = bm.verts.new(base + Vector((0, -0.04, -0.018)))
                for i in range(5):
                    bm.faces.new((ring[i], ring[(i + 1) % 5], tip))
                extras.append(('claw', bm, 'foot' + n))
    # the boar's bristle ridge along the back
    if sp.get('mane'):
        for i in range(9):
            t = i / 8
            p = neck_base.lerp(hip, t) + Vector((0, 0, sp['radii'][4] * (0.95 - 0.15 * abs(t - 0.4))))
            bm = bmesh.new()
            ring = [bm.verts.new(p + Vector((math.cos(j / 5 * 6.28) * 0.035, math.sin(j / 5 * 6.28) * 0.03, -0.02))) for j in range(5)]
            tip = bm.verts.new(p + Vector((0, 0.05, 0.09 - 0.03 * abs(t - 0.3))))
            for j in range(5):
                bm.faces.new((ring[j], ring[(j + 1) % 5], tip))
            extras.append(('bristle', bm, 'spine' if t < 0.6 else 'hips'))
    # ---------------- colours
    rnd = random.Random(7)
    col = body_o.data.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
    back, belly = Vector(sp['back']), Vector(sp['belly'])
    flank = back.lerp(belly, 0.45)
    for i, v in enumerate(body_o.data.vertices):
        n = v.normal
        k = max(0.0, min(1.0, 0.5 - n.z * 0.7))          # belly where normals point down
        c = back.lerp(flank, min(1.0, k * 2.0)) if k < 0.5 else flank.lerp(belly, (k - 0.5) * 2.0)
        if v.co.z < leg_top * 0.45:                        # darker lower legs
            c = c * (0.75 + 0.25 * v.co.z / (leg_top * 0.45))
        if v.co.z < 0.18:                                  # dark hooves / paws
            c = c * (0.35 if kind == 'boar' else 0.6)
        if kind == 'wolf' and v.co.y < nose.y + 0.12:      # dark muzzle tip
            c = c * 0.5
        if kind == 'wolf' and n.z > 0.55 and chest.y < v.co.y < hip.y:   # dark saddle
            c = c * 0.7
        if sp.get('spots') and v.co.z > 0.15:              # rosettes: dark rings with a tawny centre
            r = noise.noise(v.co * 11.0)
            if 0.18 < r < 0.42:
                c = c * 0.32
            elif r >= 0.42:
                c = c * 0.85
        c = c * (0.9 + noise.noise(v.co * 7.0) * 0.12 + rnd.random() * 0.08)
        col.data[i].color = (c.x, c.y, c.z, 1)
    fur = bpy.data.materials.new('Fur')
    fur.use_nodes = True
    bs = fur.node_tree.nodes['Principled BSDF']
    vc = fur.node_tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Color'
    fur.node_tree.links.new(vc.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.92
    body_o.data.materials.append(fur)
    mats = {'ear': fur, 'tusk': None, 'nose': None, 'eye': None, 'pupil': None, 'hoof': None, 'claw': None, 'bristle': None}

    def flat(n, c, r):
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*c, 1)
        b.inputs['Roughness'].default_value = r
        return m

    mats['tusk'] = flat('Ivory', (0.85, 0.8, 0.68), 0.4)
    mats['nose'] = flat('Nose', (0.08, 0.05, 0.05) if kind == 'wolf' else (0.35, 0.22, 0.2), 0.5)
    mats['eye'] = flat('Eye', (0.55, 0.35, 0.08) if kind != 'boar' else (0.25, 0.12, 0.05), 0.08)
    mats['pupil'] = flat('Pupil', (0.01, 0.01, 0.01), 0.05)
    mats['hoof'] = flat('Hoof', (0.08, 0.06, 0.05), 0.45)
    mats['claw'] = flat('Claw', (0.12, 0.1, 0.09), 0.35)
    mats['bristle'] = flat('Bristle', tuple(back * 0.55), 0.95)
    mats['ear'] = flat('Ear', tuple(back * 0.9), 0.9)
    parts = [body_o]
    for kind, bm, bone_name in extras:
        me = bpy.data.meshes.new(kind)
        bm.to_mesh(me)
        o = bpy.data.objects.new(kind, me)
        bpy.context.scene.collection.objects.link(o)
        me.materials.append(mats[kind])
        g = o.vertex_groups.new(name=bone_name)
        g.add(list(range(len(me.vertices))), 1.0, 'REPLACE')
        parts.append(o)
    # ---------------- skinning
    for o in bpy.context.scene.objects:
        o.select_set(False)
    body_o.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    if not any(len(v.groups) for v in body_o.data.vertices[:50]):
        bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE')
    for o in parts[1:]:
        o.parent = arm
        o.modifiers.new('Armature', 'ARMATURE').object = arm
    # ---------------- animation
    pb = arm.pose.bones
    for b in pb:
        b.rotation_mode = 'XYZ'

    def key(frame, poses):
        for bn, (rx, ry, rz) in poses.items():
            b = pb[bn]
            b.rotation_euler = (rx, ry, rz)
            b.keyframe_insert('rotation_euler', frame=frame)

    def keyloc(frame, bn, loc):
        pb[bn].location = loc
        pb[bn].keyframe_insert('location', frame=frame)

    def keyw(frame, poses, locs=None):
        """Key rotations given about WORLD axes [(axis, angle), ...] (+X
        tips a forward-pointing bone down and swings a leg's foot back, +Z
        turns the front to the creature's left) and world offsets."""
        for bn, pairs in poses.items():
            m = arm.data.bones[bn].matrix_local.to_3x3().inverted()
            q = Quaternion()
            for ax, ang in pairs:
                q = Quaternion((m @ Vector(ax)).normalized(), ang) @ q
            pb[bn].rotation_euler = q.to_euler('XYZ')
            pb[bn].keyframe_insert('rotation_euler', frame=frame)
        for bn, w in (locs or {}).items():
            m = arm.data.bones[bn].matrix_local.to_3x3().inverted()
            pb[bn].location = m @ Vector(w)
            pb[bn].keyframe_insert('location', frame=frame)

    def reset_all(frame):
        for b in pb:
            b.rotation_euler = (0, 0, 0)
            b.location = (0, 0, 0)
            b.keyframe_insert('rotation_euler', frame=frame)
            b.keyframe_insert('location', frame=frame)

    arm.animation_data_create()
    actions = {}

    def action(nm, length, fn, loop=True, step=None):
        act = bpy.data.actions.new(nm)
        arm.animation_data.action = act
        reset_all(1)
        n = length
        for f in range(1, n + 2, step or (2 if n > 20 else 1)):
            t = (f - 1) / n
            fn(f, t)
        act.use_fake_user = True
        if loop:
            act.use_cyclic = True
        track = arm.animation_data.nla_tracks.new()
        track.name = nm
        track.strips.new(nm, 1, act)
        track.mute = True
        actions[nm] = act
        arm.animation_data.action = None

    gait = sp['gait']
    # stride: share of the leg swing (pets on this rig with short legs or a
    # round body take less, or the skin of the belly follows the legs)
    stride = sp.get('stride', 1.0)

    def legs_cycle(f, t, amp, lift, bob, phases='trot', flex=0.0):
        ph = t * 2 * math.pi
        poses = {}
        for n, frac in PHASES[phases].items():
            off = -frac * 2 * math.pi
            s = math.sin(ph + off)
            c = max(0.0, math.cos(ph + off))
            poses['upper' + n] = (s * amp, 0, 0)
            poses['lower' + n] = (-c * lift * (1 if n[0] == 'F' else -1), 0, 0)
            poses['foot' + n] = (c * lift * 0.5, 0, 0)
        if phases == 'gallop':
            # once per stride: the back gathers (hind legs under) and
            # stretches (front legs reach); the head and neck pump with it
            # and the body rises in the suspension after the front pair
            poses['spine'] = (math.sin(ph - 1.2) * flex, 0, 0)
            poses['neck'] = (math.sin(ph - 2.2) * flex * 1.6, 0, 0)
            poses['head'] = (math.sin(ph - 2.6) * flex * 0.8, 0, 0)
            poses['tail1'] = (0.35 + math.sin(ph) * 0.15, 0, math.sin(ph * 0.5) * 0.1)
            poses['tail2'] = (0.2 + math.sin(ph - 0.8) * 0.2, 0, 0)
            key(f, poses)
            keyloc(f, 'hips', (0, 0, (0.5 + 0.5 * math.sin(ph - 0.6 * math.pi)) * bob))
            return
        if phases == 'four_beat':
            # the head nods twice a stride, the back sways side to side
            poses['spine'] = (0, 0, math.sin(ph) * 0.03)
            poses['neck'] = (math.sin(ph * 2) * 0.06, 0, math.sin(ph) * 0.03)
            poses['tail1'] = (0.15, 0, math.sin(ph) * 0.12)
            poses['tail2'] = (0.05, 0, math.sin(ph - 0.6) * 0.15)
            key(f, poses)
            keyloc(f, 'hips', (0, 0, (0.5 + 0.5 * math.cos(ph * 4)) * bob))
            return
        poses['spine'] = (math.sin(ph * 2) * 0.03, 0, math.sin(ph) * 0.04)
        poses['neck'] = (math.sin(ph * 2 + 0.5) * 0.05, 0, 0)
        poses['tail1'] = (0.2, 0, math.sin(ph) * 0.25)
        poses['tail2'] = (0.1, 0, math.sin(ph - 0.6) * 0.3)
        key(f, poses)
        keyloc(f, 'hips', (0, 0, abs(math.sin(ph)) * bob))

    wk, rn = sp.get('walk', 'trot'), sp.get('run', 'trot')
    action('Walk', 36 if wk == 'four_beat' else 30,
           lambda f, t: legs_cycle(f, t, 0.3 * stride if wk == 'four_beat' else 0.38 * stride, 0.5 * stride, 0.02 if wk == 'four_beat' else 0.025, wk))
    if rn == 'gallop':
        action('Run', 14, lambda f, t: legs_cycle(f, t, 0.5 * gait * stride, 0.95 * stride, 0.09, 'gallop', 0.07), step=1)
    else:
        action('Run', 16, lambda f, t: legs_cycle(f, t, 0.75 * gait * stride, 0.9 * stride, 0.06))

    def idle(f, t):
        ph = t * 2 * math.pi
        key(f, {'spine': (math.sin(ph) * 0.015, 0, 0), 'neck': (math.sin(ph) * 0.06 - 0.05, 0, math.sin(ph * 0.5) * 0.12),
                'head': (math.sin(ph * 2) * 0.03, 0, 0), 'tail1': (0.25, 0, math.sin(ph * 2) * 0.2), 'jaw': (max(0, math.sin(ph * 3)) * 0.1, 0, 0)})
    action('Idle', 90, idle)

    # ---------------- attacks: three per creature, 1 s at 30 fps, the
    # strike landing at HIT (t = 0.35). Wind-up, a fast strike with an
    # overshoot, a follow-through (thrash, shake), then a slow recovery.
    Ls, Hs = sp['len'], sp['height']
    legs4 = ('FL', 'FR', 'BL', 'BR')

    def legs_pose(fr_reach, fr_fold, bk_push, bk_fold, side=None):
        """Front legs reach forward (-) / tuck back (+), knees fold; hind
        legs push back (+) / gather under (-)."""
        out = {}
        for n in legs4:
            k = 1.0 if side is None or n[1] == side else 0.8
            if n[0] == 'F':
                out['upper' + n] = [(X, fr_reach * k)]
                out['lower' + n] = [(X, fr_fold * k)]
            else:
                out['upper' + n] = [(X, bk_push * k)]
                out['lower' + n] = [(X, bk_fold * k)]
        return out

    def bite(f, t):
        """Crouch, lunge and bite, then shake the prey."""
        w = K.env(t, 0.0, 0.2, 0.22, 0.32)              # crouch, head drawn back
        s = K.snap(t, 0.2, HIT, 0.5, 0.95)              # lunge
        jaw = K.env(t, 0.14, 0.27, 0.31, 0.36)           # opens wide, snaps shut on HIT
        th = K.wobble(t, 0.36, 0.72, 2.0)                # head shake
        p = legs_pose(0.35 * w - 0.65 * s, -0.6 * w + 0.25 * s, -0.4 * w + 0.55 * s, 0.6 * w - 0.2 * s)
        p.update({'spine': [(X, 0.12 * w - 0.1 * s)],
                  'neck': [(X, -0.32 * w + 0.4 * s), (Z, 0.3 * th)],
                  'head': [(X, 0.12 * w - 0.22 * s), (Y, 0.22 * th)],
                  'jaw': [(X, 0.75 * jaw + 0.12 * abs(th))],
                  'tail1': [(X, 0.35 * s - 0.12 * w), (Z, 0.35 * th)], 'tail2': [(X, 0.15 * s), (Z, 0.3 * th)]})
        keyw(f, p, {'hips': Vector((0, 0.12 * w * Ls - 0.3 * s * Ls, -0.08 * w * Hs + 0.04 * s * Hs))})

    def gore(f, t):
        """Boar: head down, a short charge, then a tusk toss up and to the side."""
        w = K.env(t, 0.0, 0.2, 0.24, 0.32)              # head lowered, braced
        c = K.env(t, 0.12, 0.3, 0.4, 0.8)               # short charge forward
        s = K.snap(t, 0.24, HIT, 0.48, 0.9)             # toss
        p = legs_pose(-0.25 * c + 0.2 * w, -0.3 * w, 0.45 * c, 0.3 * w)
        p.update({'spine': [(X, 0.14 * w - 0.16 * s)],
                  'neck': [(X, 0.5 * w - 0.65 * s), (Z, 0.3 * s)],
                  'head': [(X, 0.3 * w - 0.35 * s), (Y, -0.35 * s)],
                  'jaw': [(X, 0.25 * s)],
                  'tail1': [(X, 0.5 * c)]})
        keyw(f, p, {'hips': Vector((0, -0.28 * c * Ls, -0.05 * w * Hs + 0.07 * s * Hs))})

    def swipe(f, t):
        """Wolf / cat: rear up on the hind legs and rake down with a fore paw."""
        r = K.env(t, 0.0, 0.24, 0.42, 0.8)              # rear up (the whole body pitches)
        raise_ = K.env(t, 0.04, 0.24, 0.26, HIT)         # paw up
        sw = K.snap(t, 0.25, HIT, 0.5, 0.9)              # rake down and across
        jaw = K.env(t, 0.1, 0.25, 0.4, 0.6)
        pitch = 0.3 * r
        # legs keep standing while the body pitches: hind legs swing to stay
        # upright, the free fore leg lifts from the shoulder
        p = legs_pose(-0.25 * r + pitch, -0.45 * r, pitch - 0.1 * r, 0.25 * r)
        p['upperFR'] = [(X, -0.7 * raise_ - 0.3 * r + 0.55 * sw), (Z, -0.2 * raise_ + 0.4 * sw)]
        p['lowerFR'] = [(X, -0.55 * raise_ + 0.3 * sw)]
        p['footFR'] = [(X, 0.5 * raise_ - 0.25 * sw)]
        p.update({'root': [(X, -pitch)],
                  'spine': [(X, -0.12 * r)],
                  'neck': [(X, 0.25 * r + 0.3 * sw), (Z, 0.2 * sw)],
                  'head': [(X, 0.1 * r), (Y, 0.15 * sw)],
                  'jaw': [(X, 0.5 * jaw)],
                  'tail1': [(X, 0.1 * r), (Z, 0.3 * sw)]})
        keyw(f, p, {'hips': Vector((0, -0.1 * sw * Ls, 0.5 * Ls * math.sin(pitch)))})

    def snaps(f, t):
        """Two quick snapping bites (the second for show)."""
        w = K.env(t, 0.0, 0.16, 0.18, 0.26)
        j1 = K.snap(t, 0.2, HIT, 0.37, 0.48)
        j2 = K.snap(t, 0.46, 0.6, 0.62, 0.8)
        jaw = K.env(t, 0.18, 0.28, 0.31, 0.35) + K.env(t, 0.44, 0.53, 0.56, 0.6)
        j = j1 + j2
        p = legs_pose(0.2 * w - 0.35 * j, -0.3 * w, -0.25 * w + 0.3 * j, 0.35 * w)
        p.update({'spine': [(X, 0.08 * w - 0.06 * j)],
                  'neck': [(X, -0.35 * w + 0.55 * j), (Z, 0.25 * j1 - 0.25 * j2)],
                  'head': [(X, 0.15 * w - 0.3 * j), (Y, -0.18 * j1 + 0.18 * j2)],
                  'jaw': [(X, 0.7 * jaw)],
                  'tail1': [(X, 0.25 * j), (Z, 0.2 * (j1 - j2))]})
        keyw(f, p, {'hips': Vector((0, 0.1 * w * Ls - 0.22 * j * Ls, -0.06 * w * Hs))})

    def pounce(f, t):
        """Cat: crouch low, spring forward and land on the prey with both paws."""
        c = K.env(t, 0.0, 0.18, 0.2, 0.26)              # crouch
        j = K.ph(t, 0.2, HIT)                            # in the air
        air = math.sin(math.pi * j)
        fwd = K.sm(j) * (1.0 - K.sm(K.ph(t, 0.55, 1.0)))
        land = K.env(t, HIT - 0.03, HIT + 0.02, 0.42, 0.7)
        jaw = K.env(t, 0.22, 0.3, HIT, 0.45)
        p = legs_pose(0.45 * c - 0.95 * air - 0.25 * land, -0.7 * c + 0.3 * air,
                      -0.5 * c + 0.85 * air, 0.7 * c - 0.2 * air)
        p.update({'spine': [(X, 0.12 * c - 0.15 * air + 0.12 * land)],
                  'neck': [(X, -0.25 * c + 0.3 * land)],
                  'head': [(X, 0.1 * c - 0.2 * land)],
                  'jaw': [(X, 0.65 * jaw)],
                  'tail1': [(X, 0.45 * air - 0.15 * c)], 'tail2': [(X, 0.3 * air)]})
        keyw(f, p, {'hips': Vector((0, 0.1 * c * Ls - 0.45 * fwd * Ls, -0.12 * c * Hs + 0.32 * air * Hs - 0.05 * land * Hs))})

    second = {'boar': gore}.get(kind, swipe)
    third = {'cat': pounce}.get(kind, snaps)
    action('Attack', 30, bite, loop=False, step=1)
    action('Attack2', 30, second, loop=False, step=1)
    action('Attack3', 30, third, loop=False, step=1)

    def hit(f, t):
        a = math.sin(t * math.pi)
        key(f, {'spine': (0.12 * a, 0, 0.1 * a), 'neck': (-0.3 * a, 0, 0.2 * a)})
        keyloc(f, 'hips', (0, 0.06 * a, 0))
    action('Hit', 14, hit, loop=False)

    def death(f, t):
        a = min(1.0, t * 1.5)
        e = a * a * (3 - 2 * a)
        key(f, {'root': (0, e * 1.45, 0), 'neck': (0.3 * e, 0, 0), 'jaw': (0.3 * e, 0, 0),
                'upperFL': (-0.5 * e, 0, 0), 'upperBL': (0.4 * e, 0, 0), 'upperFR': (-0.2 * e, 0, 0), 'upperBR': (0.3 * e, 0, 0)})
        keyloc(f, 'root', (0, 0, max(0.0, math.sin(a * math.pi) * 0.1)))
    action('Death', 36, death, loop=False)
    for tr in arm.animation_data.nla_tracks:
        tr.mute = False
    # ---------------- export
    if PRE_EXPORT:
        body_o = PRE_EXPORT(name, arm, body_o) or body_o
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o == arm or o.parent == arm)
    p = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_animations=True,
                              export_animation_mode='NLA_TRACKS', export_yup=True, export_skins=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False)
    tris = sum(len(q.vertices) - 2 for q in body_o.data.polygons)
    print('CREATURE', name, tris, os.path.getsize(p), list(actions))


if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(SPECIES)
    for n in want:
        build(n, SPECIES[n])
