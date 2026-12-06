"""Project-original animated quadruped creatures (boar, wolf) for the PC client.

Each creature: a bone graph turned into a body with Blender's Skin modifier,
smoothed, skinned to an armature with automatic weights, vertex-coloured fur
(darker back, lighter belly, noise), plus rigid extras (tusks, ears, snout).
Actions are keyframed procedurally: Idle, Walk, Run, Attack, Hit, Death.
Facing -Y in Blender (= +Z in Godot), feet on z = 0, 1 unit = 1 m.

Run: blender -b --factory-startup --python tools/pc/build_creatures.py
"""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'creatures')
FPS = 30

SPECIES = {
    'boar': dict(len=1.2, height=0.86, girth=0.36, head=0.24, snout=0.26, neck=0.1, leg=0.075, tail=0.22,
                 radii=[0.02, 0.05, 0.3, 0.36, 0.4, 0.33, 0.24, 0.15, 0.1],
                 back=(0.16, 0.11, 0.08), belly=(0.32, 0.24, 0.17), tusks=True, ears=0.12, mane=True, gait=0.9),
    'wolf': dict(len=1.1, height=0.92, girth=0.22, head=0.14, snout=0.2, neck=0.26, leg=0.05, tail=0.5,
                 radii=[0.05, 0.07, 0.19, 0.2, 0.25, 0.19, 0.14, 0.08, 0.045],
                 back=(0.28, 0.27, 0.25), belly=(0.62, 0.6, 0.55), tusks=False, ears=0.11, mane=False, gait=1.25),
}


def build(name, sp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    L, Hh, G = sp['len'], sp['height'], sp['girth']
    leg_top = Hh - G * 0.6
    hip = Vector((0, L * 0.42, leg_top + G * 0.25))
    chest = Vector((0, -L * 0.3, leg_top + G * 0.35))
    neck_base = chest + Vector((0, -G * 0.4, G * 0.35))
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
    s0 = chain(body, br)
    for n, (top, knee, ankle, toe) in legs.items():
        root = s0 + (4 if n[0] == 'F' else 2)
        lr = sp['leg']
        k = chain([top, knee, ankle, toe], [lr * 2.4, lr * 1.2, lr * 0.85, lr * 0.8])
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
    me.skin_vertices[0].data[s0 + 2].use_root = True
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
        c = bm.verts.new(base + Vector((0.03 * sx, 0.06 if name == 'boar' else 0.01, e * (1.0 if name == 'boar' else 1.5))))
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
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.11 if name == 'boar' else 0.045)
    for v in bm.verts:
        v.co = v.co * Vector((1.0, 0.5, 0.85)) + nose + Vector((0, -0.01, 0))
    extras.append(('nose', bm, 'head'))
    # eyes
    for sx in (1, -1):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=0.022)
        for v in bm.verts:
            v.co += head_c + Vector((sx * sp['head'] * 0.62, -sp['head'] * 0.45, sp['head'] * 0.35))
        extras.append(('eye', bm, 'head'))
    # ---------------- colours
    rnd = random.Random(7)
    col = body_o.data.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
    back, belly = Vector(sp['back']), Vector(sp['belly'])
    for i, v in enumerate(body_o.data.vertices):
        n = v.normal
        k = max(0.0, min(1.0, 0.5 - n.z * 0.7))          # belly where normals point down
        c = back.lerp(belly, k)
        if v.co.z < 0.18:                                  # dark hooves / paws
            c = c * 0.35
        if name == 'wolf' and v.co.y < nose.y + 0.12:      # dark muzzle tip
            c = c * 0.5
        c = c * (0.85 + rnd.random() * 0.3)
        col.data[i].color = (c.x, c.y, c.z, 1)
    fur = bpy.data.materials.new('Fur')
    fur.use_nodes = True
    bs = fur.node_tree.nodes['Principled BSDF']
    vc = fur.node_tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Color'
    fur.node_tree.links.new(vc.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.92
    body_o.data.materials.append(fur)
    mats = {'ear': fur, 'tusk': None, 'nose': None, 'eye': None}

    def flat(n, c, r):
        m = bpy.data.materials.new(n)
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*c, 1)
        b.inputs['Roughness'].default_value = r
        return m

    mats['tusk'] = flat('Ivory', (0.85, 0.8, 0.68), 0.4)
    mats['nose'] = flat('Nose', (0.08, 0.05, 0.05) if name == 'wolf' else (0.35, 0.22, 0.2), 0.5)
    mats['eye'] = flat('Eye', (0.02, 0.01, 0.0), 0.1)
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

    def reset_all(frame):
        for b in pb:
            b.rotation_euler = (0, 0, 0)
            b.location = (0, 0, 0)
            b.keyframe_insert('rotation_euler', frame=frame)
            b.keyframe_insert('location', frame=frame)

    arm.animation_data_create()
    actions = {}

    def action(nm, length, fn, loop=True):
        act = bpy.data.actions.new(nm)
        arm.animation_data.action = act
        reset_all(1)
        n = length
        for f in range(1, n + 2, 2 if n > 20 else 1):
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

    def legs_cycle(f, t, amp, lift, bob):
        ph = t * 2 * math.pi
        poses = {}
        for n, off in (('FL', 0), ('BR', 0), ('FR', math.pi), ('BL', math.pi)):
            s = math.sin(ph + off)
            c = max(0.0, math.cos(ph + off))
            poses['upper' + n] = (s * amp, 0, 0)
            poses['lower' + n] = (-c * lift * (1 if n[0] == 'F' else -1), 0, 0)
            poses['foot' + n] = (c * lift * 0.5, 0, 0)
        poses['spine'] = (math.sin(ph * 2) * 0.03, 0, math.sin(ph) * 0.04)
        poses['neck'] = (math.sin(ph * 2 + 0.5) * 0.05, 0, 0)
        poses['tail1'] = (0.2, 0, math.sin(ph) * 0.25)
        poses['tail2'] = (0.1, 0, math.sin(ph - 0.6) * 0.3)
        key(f, poses)
        keyloc(f, 'hips', (0, 0, abs(math.sin(ph)) * bob))

    action('Walk', 30, lambda f, t: legs_cycle(f, t, 0.38, 0.5, 0.025))
    action('Run', 16, lambda f, t: legs_cycle(f, t, 0.75 * gait, 0.9, 0.06))

    def idle(f, t):
        ph = t * 2 * math.pi
        key(f, {'spine': (math.sin(ph) * 0.015, 0, 0), 'neck': (math.sin(ph) * 0.06 - 0.05, 0, math.sin(ph * 0.5) * 0.12),
                'head': (math.sin(ph * 2) * 0.03, 0, 0), 'tail1': (0.25, 0, math.sin(ph * 2) * 0.2), 'jaw': (max(0, math.sin(ph * 3)) * 0.1, 0, 0)})
    action('Idle', 90, idle)

    def attack(f, t):
        a = math.sin(min(1, t * 1.6) * math.pi)
        key(f, {'spine': (-0.1 * a, 0, 0), 'neck': (0.35 * a, 0, 0), 'head': (-0.25 * a, 0, 0), 'jaw': (0.45 * a, 0, 0),
                'upperFL': (-0.4 * a, 0, 0), 'upperFR': (-0.35 * a, 0, 0), 'upperBL': (0.25 * a, 0, 0), 'upperBR': (0.25 * a, 0, 0)})
        keyloc(f, 'hips', (0, -0.18 * a, 0.05 * a))
    action('Attack', 24, attack, loop=False)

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
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o == arm or o.parent == arm)
    p = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_animations=True,
                              export_animation_mode='NLA_TRACKS', export_yup=True, export_skins=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False)
    tris = sum(len(q.vertices) - 2 for q in body_o.data.polygons)
    print('CREATURE', name, tris, os.path.getsize(p), list(actions))


for n, sp in SPECIES.items():
    build(n, sp)
