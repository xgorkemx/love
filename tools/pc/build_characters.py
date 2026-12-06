"""Builds the player character models for the PC client (Godot).

One GLB per body type (male / female) with a single armature (UE-style humanoid
bone names, the rig of the Quaternius Universal Animation Library) and every
interchangeable part as its own skinned mesh: head, eyes, brows, hairstyles,
outfit parts. The game shows one combination at a time by toggling visibility
and swapping materials (race / outfit colour variants are textures made here).

Sources (all CC0, downloaded by tools/pc/fetch_assets.sh into tools/pc/.cache):
  Universal Base Characters [Standard]       head, eyes, brows, hair
  Modular Character Outfits - Fantasy [Std]  peasant / ranger outfits
Project-original parts (made here): eastern robe skirt, sash, straw hat, lamellar
pauldrons, western tabard and cloak.

Run: blender -b --factory-startup --python tools/pc/build_characters.py
"""
import bpy, bmesh, os, sys, math, json
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, '.cache')
UBC = os.path.join(CACHE, 'universal-base-characters', 'Universal Base Characters[Standard]')
OUTF = os.path.join(CACHE, 'modular-character-outfits-fantasy', 'Modular Character Outfits - Fantasy[Standard]', 'Exports', 'glTF (Godot-Unreal)', 'Outfits')
HAIR = os.path.join(UBC, 'Hairstyles', 'Rigged to Head Bone', 'glTF (Godot -Unreal)')
OUT = os.path.join(HERE, '..', '..', 'pc', 'assets', 'characters')

HAIRS = {
    'male': ['Hair_SimpleParted', 'Hair_Buzzed', 'Hair_Long', 'Hair_Beard'],
    'female': ['Hair_Long', 'Hair_Buns', 'Hair_BuzzedFemale', 'Hair_SimpleParted'],
}


def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def drop(objs):
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)


def adopt(objs, arm, prefix):
    """Re-bind imported skinned meshes to the main armature; delete the rest."""
    kept = []
    for o in objs:
        if o.type != 'MESH' or o.name.startswith('Icosphere'):
            continue
        mw = o.matrix_world.copy()
        o.parent = arm
        o.matrix_world = mw
        for m in list(o.modifiers):
            if m.type == 'ARMATURE':
                o.modifiers.remove(m)
        if o.vertex_groups:
            mod = o.modifiers.new('Armature', 'ARMATURE')
            mod.object = arm
        else:                                  # rigid part: weight it fully to its bone
            pass
        kept.append(o)
    drop([o for o in objs if o not in kept])
    return kept


def keep_head(body):
    """Delete the body below the collar line: the outfits supply torso, arms, legs."""
    vg = {g.name: g.index for g in body.vertex_groups}
    keep_ids = {vg[n] for n in ('Head', 'neck_01') if n in vg}
    bm = bmesh.new()
    bm.from_mesh(body.data)
    dl = bm.verts.layers.deform.active
    kill = []
    for v in bm.verts:
        w = sum(v[dl].get(i, 0.0) for i in keep_ids) if dl else 0
        if w < 0.35:
            kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(body.data)
    bm.free()


def weight_from(target, sources):
    """Copy skin weights from the nearest surface of the source meshes."""
    for s in sources:
        for g in s.vertex_groups:
            if g.name not in target.vertex_groups:
                target.vertex_groups.new(name=g.name)
    bpy.context.view_layer.objects.active = target
    for s in sources[:1]:
        m = target.modifiers.new('dt', 'DATA_TRANSFER')
        m.object = s
        m.use_vert_data = True
        m.data_types_verts = {'VGROUP_WEIGHTS'}
        m.vert_mapping = 'POLYINTERP_NEAREST'
        m.layers_vgroup_select_src = 'ALL'
        m.layers_vgroup_select_dst = 'NAME'
        bpy.ops.object.modifier_apply(modifier=m.name)


def rigid(o, arm, bone):
    o.vertex_groups.clear()
    g = o.vertex_groups.new(name=bone)
    g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
    o.parent = arm
    mod = o.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm


def material(name, color, rough=0.8, metal=0.0, tex=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if tex:
        n = m.node_tree.nodes.new('ShaderNodeTexImage')
        n.image = bpy.data.images.load(tex)
        m.node_tree.links.new(n.outputs['Color'], b.inputs['Base Color'])
    return m


# ------------------------------------------------------------------ fabric textures
def fabric_png(path, base, accent, trim, pattern='brocade', size=512):
    """Procedural woven fabric: weave noise, a woven motif and a trim band at v=0."""
    y, x = np.mgrid[0:size, 0:size] / size
    rng = np.random.default_rng(abs(hash(path)) % 2**32)
    weave = 0.94 + 0.06 * np.sign(np.sin(x * size * math.pi * 0.5)) * np.sign(np.sin(y * size * math.pi * 0.5))
    noise = rng.normal(0, 1, (size // 8, size // 8))
    noise = np.kron(noise, np.ones((8, 8)))
    col = np.ones((size, size, 3)) * np.array(base)
    if pattern == 'brocade':
        cx, cy = (x * 8) % 1 - 0.5, (y * 8) % 1 - 0.5
        r = np.sqrt(cx * cx + cy * cy)
        a = np.arctan2(cy, cx)
        motif = ((np.abs(r - 0.28 - 0.06 * np.cos(a * 5)) < 0.035) | (r < 0.07)).astype(float)
        col = col * (1 - motif[..., None] * 0.6) + np.array(accent) * motif[..., None] * 0.6
    elif pattern == 'stripes':
        s = ((x * 12) % 1 < 0.12).astype(float)
        col = col * (1 - s[..., None]) + np.array(accent) * s[..., None]
    band = ((y > 0.90) | ((y > 0.84) & (y < 0.86))).astype(float)
    col = col * (1 - band[..., None]) + np.array(trim) * band[..., None]
    col *= (weave * (1 + 0.025 * noise))[..., None]
    img = bpy.data.images.new(os.path.basename(path), size, size)
    px = np.concatenate([np.clip(col, 0, 1), np.ones((size, size, 1))], 2)[::-1].astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    return path


def recolour_png(src, dst, hue=0.0, sat=1.0, val=1.0, tint=None, linen=None):
    """Hue-shifted copy of an outfit texture (race / class colour variants)."""
    img = bpy.data.images.load(src)
    w, h = img.size
    px = np.array(img.pixels[:], np.float32).reshape(h, w, 4)
    rgb = px[..., :3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn + 1e-6
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    H = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    S = np.where(mx > 0, d / (mx + 1e-6), 0)
    V = mx
    # only shift saturated (dyed) colours; leather, metal and skin barely move
    k = np.clip((S - 0.18) / 0.25, 0, 1)
    H = (H + hue * k) % 1
    S = np.clip(S * (1 + (sat - 1) * k), 0, 1)
    V = np.clip(V * (1 + (val - 1) * k), 0, 1)
    i = np.floor(H * 6).astype(int) % 6
    f = H * 6 - np.floor(H * 6)
    p, q, t = V * (1 - S), V * (1 - S * f), V * (1 - S * (1 - f))
    out = np.stack([
        np.choose(i, [V, q, p, p, t, V]), np.choose(i, [t, V, V, q, p, p]), np.choose(i, [p, p, t, V, V, q])], -1)
    if tint is not None:
        out = out * (1 - k[..., None] * 0.35) + np.array(tint) * k[..., None] * 0.35
    if linen is not None:
        # dye the pale undyed linen (light, low saturation) with a silk colour
        L = rgb.mean(-1)
        m = np.clip((L - 0.42) / 0.15, 0, 1) * np.clip((0.4 - S) / 0.15, 0, 1)
        dyed = np.array(linen) * (0.55 + 0.6 * L[..., None])
        out = out * (1 - m[..., None]) + dyed * m[..., None]
    px[..., :3] = out
    o = bpy.data.images.new(os.path.basename(dst), w, h)
    o.pixels.foreach_set(px.ravel())
    if w > 2048:
        o.scale(2048, 2048 * h // w)
    o.filepath_raw = dst
    o.file_format = 'PNG'
    o.save()
    bpy.data.images.remove(o)
    bpy.data.images.remove(img)


# ------------------------------------------------------------------ original parts
def skirt(arm, legs, name, z_top, z_bot, r_top, r_bot, mat, front_split=False):
    """A long robe skirt (hanfu / caftan lower part) skinned from the leg mesh."""
    bm = bmesh.new()
    seg, rings = 40, 14
    verts = []
    for j in range(rings + 1):
        t = j / rings
        z = z_top + (z_bot - z_top) * t
        r = r_top + (r_bot - r_top) * (t ** 0.8)
        row = []
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            fold = 1 + 0.035 * math.sin(a * 9) * t
            row.append(bm.verts.new((math.sin(a) * r * fold, -math.cos(a) * r * 0.82 * fold + 0.02, z)))
        verts.append(row)
    uv = bm.loops.layers.uv.new()
    for j in range(rings):
        for i in range(seg):
            if front_split and (i == 0 or i == seg - 1) and j > rings * 0.35:
                continue
            f = bm.faces.new([verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]])
            for l, (u, v) in zip(f.loops, [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]):
                l[uv].uv = (u / seg * 3, 1 - v / rings)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    sol = o.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.008
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='s')
    weight_from(o, [legs])
    # the hem follows the thighs only loosely: blend lower rings toward pelvis
    vg = {g.name: g for g in o.vertex_groups}
    if 'pelvis' not in vg:
        vg['pelvis'] = o.vertex_groups.new(name='pelvis')
    for v in me.vertices:
        t = (z_top - v.co.z) / (z_top - z_bot)
        blend = min(0.55, max(0.0, t * 0.6))
        for g in v.groups:
            g.weight *= (1 - blend)
        vg['pelvis'].add([v.index], blend, 'ADD')
    o.parent = arm
    o.modifiers.new('Armature', 'ARMATURE').object = arm
    return o


def straw_hat(arm, name, head_z, mat):
    """Conical bamboo hat (douli) fixed to the head bone."""
    bm = bmesh.new()
    seg = 36
    tip = bm.verts.new((0, 0, 0.17))
    ring = [bm.verts.new((math.cos(i / seg * 2 * math.pi) * 0.3, math.sin(i / seg * 2 * math.pi) * 0.3, 0)) for i in range(seg)]
    inner = [bm.verts.new((math.cos(i / seg * 2 * math.pi) * 0.29, math.sin(i / seg * 2 * math.pi) * 0.29, 0.012)) for i in range(seg)]
    uv = bm.loops.layers.uv.new()
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new([tip, ring[i], ring[j]])
        for l, c in zip(f.loops, [(0.5, 0.5), (0.5 + 0.5 * math.cos(i / seg * 6.283), 0.5 + 0.5 * math.sin(i / seg * 6.283)), (0.5 + 0.5 * math.cos(j / seg * 6.283), 0.5 + 0.5 * math.sin(j / seg * 6.283))]):
            l[uv].uv = c
        bm.faces.new([ring[j], ring[i], inner[i], inner[j]])
        bm.faces.new([tip, inner[j], inner[i]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    o.location = (0, 0.0, head_z + 0.165)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    rigid(o, arm, 'Head')
    return o


def plate_pauldron(arm, name, side, sh, mat):
    """Lamellar shoulder guard: overlapping curved plates on the upper arm."""
    bm = bmesh.new()
    for row in range(3):
        r = 0.085 - row * 0.003
        z0 = -row * 0.038
        seg = 10
        top = [bm.verts.new((math.cos(a) * r, math.sin(a) * r * 0.9, z0 + 0.02 * math.sin(a))) for a in [math.pi * (0.1 + 0.8 * i / seg) for i in range(seg + 1)]]
        bot = [bm.verts.new((math.cos(a) * (r + 0.015), math.sin(a) * (r + 0.015) * 0.9, z0 - 0.055)) for a in [math.pi * (0.1 + 0.8 * i / seg) for i in range(seg + 1)]]
        for i in range(seg):
            bm.faces.new([top[i], top[i + 1], bot[i + 1], bot[i]])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    sol = o.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.01
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='s')
    o.rotation_euler = (math.pi / 2, 0, side * math.pi / 2)
    o.location = sh
    o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True)
    rigid(o, arm, 'upperarm_l' if side > 0 else 'upperarm_r')
    return o


def cloak(arm, body, name, mat, top_z, bot_z, half_w):
    """A short travelling cape hanging from the shoulders."""
    bm = bmesh.new()
    cols, rows = 16, 12
    grid = []
    for j in range(rows + 1):
        t = j / rows
        z = top_z + (bot_z - top_z) * t
        w = half_w * (0.75 + 0.45 * t)
        row = []
        for i in range(cols + 1):
            s = i / cols * 2 - 1
            y = 0.13 + 0.06 * t + 0.03 * (1 - s * s) + 0.012 * math.sin(s * 9) * t
            row.append(bm.verts.new((s * w, y, z)))
        grid.append(row)
    uv = bm.loops.layers.uv.new()
    for j in range(rows):
        for i in range(cols):
            f = bm.faces.new([grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]])
            for l, (u, v) in zip(f.loops, [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]):
                l[uv].uv = (u / cols, 1 - v / rows)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    sol = o.modifiers.new('s', 'SOLIDIFY')
    sol.thickness = 0.01
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='s')
    o.vertex_groups.clear()
    groups = {n: o.vertex_groups.new(name=n) for n in ('spine_03', 'spine_02', 'spine_01', 'pelvis')}
    for v in me.vertices:
        t = (top_z - v.co.z) / (top_z - bot_z)
        ws = {'spine_03': max(0, 1 - t * 2), 'spine_02': max(0, 1 - abs(t - 0.45) * 2.5), 'spine_01': max(0, 1 - abs(t - 0.75) * 3), 'pelvis': max(0, t * 1.4 - 0.6)}
        tot = sum(ws.values()) or 1
        for n, w in ws.items():
            if w > 0:
                groups[n].add([v.index], w / tot, 'REPLACE')
    o.parent = arm
    o.modifiers.new('Armature', 'ARMATURE').object = arm
    return o


# ------------------------------------------------------------------ build
def build(gender):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    G = gender.capitalize()
    base = imp(os.path.join(UBC, 'Base Characters', 'Godot - UE', 'Superhero_%s_FullBody.gltf' % G))
    arm = [o for o in base if o.type == 'ARMATURE'][0]
    arm.name = 'Armature'
    parts = []
    for o in base:
        if o.type != 'MESH' or o.name.startswith('Icosphere'):
            continue
        mats = [s.material.name for s in o.material_slots if s.material]
        if any('Eyes' in m for m in mats):
            o.name = 'Eyes'
        elif any('Hair' in m for m in mats):
            o.name = 'Brows'
        else:
            o.name = 'Head'
            keep_head(o)
        parts.append(o)
    drop([o for o in base if o.type == 'MESH' and o.name.startswith('Icosphere')])
    for outfit in ('Peasant', 'Ranger'):
        objs = imp(os.path.join(OUTF, '%s_%s.gltf' % (G, outfit)))
        for o in adopt(objs, arm, outfit):
            o.name = 'Outfit_%s_%s' % (outfit, o.name.split('_', 2)[2])
            parts.append(o)
    for h in HAIRS[gender]:
        for o in adopt(imp(os.path.join(HAIR, h + '.gltf')), arm, 'Hair'):
            o.name = h
            if not o.vertex_groups:
                rigid(o, arm, 'Head')
            parts.append(o)
    legs = bpy.data.objects.get('Outfit_Peasant_Legs')
    body = bpy.data.objects.get('Outfit_Peasant_Body')
    head_z = (arm.matrix_world @ arm.data.bones['Head'].head_local).z
    pelvis_z = (arm.matrix_world @ arm.data.bones['pelvis'].head_local).z
    neck_z = (arm.matrix_world @ arm.data.bones['neck_01'].head_local).z
    upl = arm.matrix_world @ arm.data.bones['upperarm_l'].head_local
    w = 1.0 if gender == 'male' else 0.92
    tex = os.path.join(OUT, 'textures')
    os.makedirs(tex, exist_ok=True)
    silk = material('M_Robe', (1, 1, 1), 0.55, tex=fabric_png(os.path.join(tex, 'T_Robe_Silk.png'), (0.85, 0.83, 0.8), (0.55, 0.5, 0.45), (0.25, 0.2, 0.15)))
    wool = material('M_Cloak', (1, 1, 1), 0.9, tex=fabric_png(os.path.join(tex, 'T_Cloak_Wool.png'), (0.8, 0.8, 0.8), (0.65, 0.65, 0.65), (0.4, 0.38, 0.35), 'stripes'))
    straw = material('M_Straw', (0.78, 0.66, 0.42), 0.85, tex=fabric_png(os.path.join(tex, 'T_Straw.png'), (0.8, 0.68, 0.43), (0.66, 0.54, 0.32), (0.55, 0.42, 0.25), 'stripes'))
    lacq = material('M_Lamellar', (0.32, 0.05, 0.04), 0.3, 0.2)
    parts.append(skirt(arm, legs, 'East_RobeSkirt', pelvis_z + 0.06, 0.12, 0.2 * w, 0.33 * w, silk, front_split=True))
    parts.append(straw_hat(arm, 'East_StrawHat', head_z, straw))
    for s in (1, -1):
        parts.append(plate_pauldron(arm, 'East_Pauldron_%s' % ('L' if s > 0 else 'R'), s, (upl.x * s + 0.07 * s, upl.y, upl.z + 0.0), lacq))
    parts.append(cloak(arm, body, 'West_Cloak', wool, neck_z - 0.03, pelvis_z - 0.42, 0.21 * w))
    # colour variants of the kit outfits for the two cultures
    src = os.path.join(OUTF)
    variants = {
        'T_Peasant_East_BaseColor.png': ('T_Peasant_BaseColor.png', 0.55, 1.6, 0.85, (0.15, 0.2, 0.55), (0.16, 0.24, 0.52)),
        'T_Peasant_EastRed_BaseColor.png': ('T_Peasant_BaseColor.png', -0.05, 1.8, 0.9, (0.6, 0.1, 0.08), (0.62, 0.1, 0.07)),
        'T_Peasant_West_BaseColor.png': ('T_Peasant_BaseColor.png', 0.0, 1.0, 1.0, None, (0.5, 0.42, 0.3)),
        'T_Ranger_West_BaseColor.png': ('T_Ranger_BaseColor.png', 0.32, 1.1, 0.95, (0.15, 0.25, 0.5)),
        'T_Ranger_East_BaseColor.png': ('T_Ranger_BaseColor.png', 0.62, 1.4, 0.8, (0.55, 0.08, 0.08)),
    }
    for dst, v in variants.items():
        s, hue, sat, val, tint = v[:5]
        p = os.path.join(tex, dst)
        if not os.path.exists(p):
            recolour_png(os.path.join(src, s), p, hue, sat, val, tint, v[5] if len(v) > 5 else None)
    # T-pose rest stays; export
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.data.objects:
        o.select_set(o in parts or o == arm)
    for img in bpy.data.images:                       # 2K is plenty for a game character
        if img.size[0] > 2048:
            img.scale(2048, 2048 * img.size[1] // img.size[0])
    path = os.path.join(OUT, 'body_%s.gltf' % gender)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLTF_SEPARATE', export_texture_dir='textures',
                              use_selection=True, export_animations=False,
                              export_yup=True, export_apply=False, export_skins=True, export_morph=False,
                              export_image_format='AUTO')
    path = path[:-5] + '.bin'
    info = {'file': os.path.basename(path), 'parts': sorted(o.name for o in parts), 'bytes': os.path.getsize(path)}
    print('CHAR', json.dumps(info))
    return info


if __name__ == '__main__':
    man = {g: build(g) for g in ('male', 'female')}
    json.dump(man, open(os.path.join(OUT, 'characters.json'), 'w'), indent=1)
