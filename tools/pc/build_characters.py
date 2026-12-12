"""Builds the player character models for the PC client (Godot).

One glTF per body type (male / female) with a single armature (UE-style humanoid
bone names, the rig of the Quaternius Universal Animation Library) and every
interchangeable part as its own skinned mesh. The game shows one combination at
a time by toggling visibility and recolouring materials (Avatar.apply_appearance).

  Body_<Region>   the full base body cut into 9 regions along straight planes
                  (neck, shoulders, elbows, wrists, waist, crotch, knees, ankles);
                  a garment that covers a region hides it, so skin never pokes through
  L_*             garments of the six original looks (3 per body)
  A_<cat>_<slot>  the shop armour pieces (armor / protector / garment x 6 slots)
  Hair_*, Eyes, Brows, East_StrawHat

Garments are cut from the body surface itself (garment()): the faces are copied,
relaxed to wash out the muscles, pushed out along the normals and keep the body's
skin weights, so they fit and follow every animation. Skirts, pauldrons, the hat
and small ornaments are modelled here. Detail textures (cloth, silk, leather,
embroidered trim, wraps, lamellar, ink tattoo) are generated here in greyscale
and tinted in game.

Source (CC0, downloaded by tools/pc/fetch_assets.sh into tools/pc/.cache):
  Universal Base Characters [Standard]       body, eyes, brows, hair

Run: blender -b --factory-startup --python tools/pc/build_characters.py [-- male female]
"""
import bpy, bmesh, os, sys, math, json
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, '.cache')
UBC = os.path.join(CACHE, 'universal-base-characters', 'Universal Base Characters[Standard]')
HAIR = os.path.join(UBC, 'Hairstyles', 'Rigged to Head Bone', 'glTF (Godot -Unreal)')
OUT = os.environ.get('CHAR_OUT') or os.path.join(HERE, '..', '..', 'pc', 'assets', 'characters')   # CHAR_OUT: a scratch folder for trial bodies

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


def cloak(arm, body, name, mat, top_z, bot_z, half_w, y0=0.13, trail=0.0, flare=0.45):
    """A travelling cape hanging from the shoulders."""
    bm = bmesh.new()
    cols, rows = 16, 12
    grid = []
    for j in range(rows + 1):
        t = j / rows
        z = top_z + (bot_z - top_z) * t
        w = half_w * (0.75 + flare * t)
        row = []
        for i in range(cols + 1):
            s = i / cols * 2 - 1
            y = y0 + 0.06 * t + trail * t * t + 0.03 * (1 - s * s) + 0.012 * math.sin(s * 9) * t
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


# ------------------------------------------------------------------ grain textures
def grain_png(path, kind, size=512):
    """Greyscale detail textures tinted in game: cloth, silk, leather, trim, metal."""
    y, x = np.mgrid[0:size, 0:size] / size
    rng = np.random.default_rng(len(path) * 7919 + size)

    def noise(cell):
        n = rng.normal(0, 1, (size // cell + 1, size // cell + 1))
        n = np.kron(n, np.ones((cell, cell)))[:size, :size]
        return n

    weave = np.sign(np.sin(x * size * math.pi * 0.5)) * np.sign(np.sin(y * size * math.pi * 0.5))
    if kind == 'cloth':
        v = 0.86 + 0.035 * weave + 0.02 * noise(8) + 0.015 * noise(32)
    elif kind == 'silk':
        cx, cy = (x * 6) % 1 - 0.5, (y * 6) % 1 - 0.5
        r = np.sqrt(cx * cx + cy * cy)
        a = np.arctan2(cy, cx)
        motif = ((np.abs(r - 0.3 - 0.06 * np.cos(a * 5)) < 0.03) | (r < 0.06)).astype(float)
        v = 0.9 - 0.14 * motif + 0.015 * weave + 0.01 * noise(16)
    elif kind == 'leather':
        v = 0.8 + 0.05 * noise(4) + 0.06 * noise(32) + 0.04 * noise(64)
        scratch = (np.abs(np.sin(x * 40 + 6 * np.sin(y * 9))) < 0.02).astype(float)
        v -= 0.06 * scratch
    elif kind == 'trim':
        # embroidered band: zigzag and dots between two lines
        zz = np.abs(((x * 16) % 1) - 0.5) * 2
        line = (np.abs(((y * 4) % 1) - zz * 0.6 - 0.2) < 0.07).astype(float)
        dots = ((((x * 16) % 1 - 0.5) ** 2 + (((y * 4) % 1) - 0.85) ** 2) < 0.01).astype(float)
        v = 0.72 + 0.26 * np.maximum(line, dots) + 0.02 * weave
    elif kind == 'lamellar':         # rows of small laced plates
        row = (y * 10) % 1
        col = (x * 20 + 0.5 * (np.floor(y * 10) % 2)) % 1
        edge = np.minimum(np.minimum(row, 1 - row) * 10, np.minimum(col, 1 - col) * 20)
        v = 0.62 + 0.3 * np.clip(edge, 0, 1) - 0.08 * row + 0.015 * noise(16)
        lace = ((np.abs(col - 0.5) < 0.05) & (row > 0.8)).astype(float)
        v -= 0.25 * lace
    elif kind == 'stripes':          # wrapped bands
        b = (y * 24) % 1
        v = 0.78 + 0.12 * np.sin(b * math.pi) + 0.03 * weave + 0.02 * noise(8)
    elif kind == 'diamond':          # harlequin diamonds, two tones
        a, b = np.floor(x * 8 + y * 6), np.floor(x * 8 - y * 6)
        v = np.where((a + b) % 2 == 0, 0.95, 0.42) + 0.015 * weave
    elif kind == 'stars':            # scattered stars and small moons on a darker ground
        cx, cy = (x * 10) % 1 - 0.5, (y * 10) % 1 - 0.5
        jit = np.sin(np.floor(x * 10) * 12.9 + np.floor(y * 10) * 78.2) * 0.25
        r = np.sqrt((cx - jit) ** 2 + (cy + jit * 0.6) ** 2)
        a = np.arctan2(cy + jit * 0.6, cx - jit)
        star = (r < 0.07 + 0.06 * np.cos(a * 5) ** 8).astype(float)
        v = 0.5 + 0.5 * star + 0.015 * weave
    else:                            # metal
        v = 0.86 + 0.03 * noise(64) + 0.02 * np.sin(y * 300 + noise(32))
    v = np.clip(v, 0, 1)
    col = np.stack([v, v, v, np.ones_like(v)], -1)[::-1].astype(np.float32)
    img = bpy.data.images.new(os.path.basename(path), size, size)
    img.pixels.foreach_set(col.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    return path


def tattoo_png(path, size=512):
    """Ink tattoo on a transparent background: flowing cloud scrolls and scales."""
    y, x = np.mgrid[0:size, 0:size] / size
    u, v = x * 2 * math.pi, y * 2 * math.pi
    flow = np.sin(u * 2 + 2.2 * np.sin(v * 1.5)) + 0.6 * np.sin(v * 3 + np.cos(u * 3))
    bands = np.abs(np.sin(flow * 2.4))
    ink = (bands < 0.22).astype(float)
    curls = (np.abs(np.sin(u * 4 + v * 2) * np.cos(v * 4 - u)) > 0.92).astype(float)
    a = np.clip(np.maximum(ink, curls * 0.9), 0, 1) * 0.92
    col = np.stack([np.full_like(a, 0.08), np.full_like(a, 0.1), np.full_like(a, 0.16), a], -1)[::-1].astype(np.float32)
    img = bpy.data.images.new(os.path.basename(path), size, size, alpha=True)
    img.alpha_mode = 'STRAIGHT'
    img.pixels.foreach_set(col.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    return path


# ------------------------------------------------------------------ body-derived garments
def region_of_group(n):
    if n in ('Head', 'neck_01'):
        return 'Head'
    if n.startswith('spine') or n.startswith('clavicle'):
        return 'Torso'
    if n in ('pelvis', 'root'):
        return 'Hips'
    for pre, reg in (('upperarm', 'UpperArms'), ('lowerarm', 'LowerArms'), ('thigh', 'Thighs'), ('calf', 'Calves'), ('foot', 'Feet'), ('ball', 'Feet')):
        if n.startswith(pre):
            return reg
    return 'Hands'


REGIONS = ['Head', 'Torso', 'Hips', 'UpperArms', 'LowerArms', 'Hands', 'Thighs', 'Calves', 'Feet']


def smoothstep(a, b, t):
    t = min(1.0, max(0.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Kit:
    """The full base body and its landmarks; garments are cut from its surface.
    The body is first sliced along the canonical cut planes (neck, shoulders,
    elbows, wrists, waist, crotch, knees, ankles) so body regions and garments
    share straight, matching edges."""

    def __init__(self, gender, arm, body):
        self.gender, self.arm, self.body = gender, arm, body
        self.mw = body.matrix_world.copy()
        self.b = {bn.name: arm.matrix_world @ bn.head_local for bn in arm.data.bones}
        b = self.b
        self.P, self.S3, self.N, self.Hd = b['pelvis'].z, b['spine_03'].z, b['neck_01'].z, b['Head'].z
        self.UA, self.LA, self.HA = b['upperarm_l'].x, b['lowerarm_l'].x, b['hand_l'].x
        self.UAz = b['upperarm_l'].z
        self.TH, self.CA, self.FO = b['thigh_l'].z, b['calf_l'].z, b['foot_l'].z
        self.Hy = b['Head'].y
        self.w = 1.0 if gender == 'male' else 0.92
        # canonical cuts
        self.Sx, self.Lx, self.Wx = self.UA + 0.015, self.LA, self.HA - 0.015
        self.Nc, self.Wst, self.Cr, self.Kn, self.An = self.N - 0.015, self.P + 0.08, self.TH - 0.13, self.CA, self.FO + 0.06
        bm = bmesh.new()
        bm.from_mesh(body.data)
        for co, no in X(self.Sx) + X(self.Lx) + X(self.Wx) + Z(self.Nc) + Z(self.Wst) + Z(self.Cr) + Z(self.Kn) + Z(self.An):
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, plane_co=co, plane_no=no)
        bm.to_mesh(body.data)
        bm.free()
        body.data.update()
        self.T = max((self.mw @ v.co).z for v in body.data.vertices)
        self.H = self.T - self.Hd          # head height above the head bone
        self.normals = {}
        for v in body.data.vertices:
            self.normals[tuple(round(c, 5) for c in v.co)] = v.normal.copy()

    def region(self, c):
        ax = abs(c.x)
        if c.z > self.Wst and ax > self.Sx:
            return 'UpperArms' if ax < self.Lx else ('LowerArms' if ax < self.Wx else 'Hands')
        if c.z > self.Nc:
            return 'Head'
        if c.z > self.Wst:
            return 'Torso'
        if c.z > self.Cr:
            return 'Hips'
        if c.z > self.Kn:
            return 'Thighs'
        if c.z > self.An:
            return 'Calves'
        return 'Feet'


def Z(v):
    return [(Vector((0, 0, v)), Vector((0, 0, 1)))]


def X(v):
    return [(Vector((v, 0, 0)), Vector((1, 0, 0))), (Vector((-v, 0, 0)), Vector((1, 0, 0)))]


def PL(a, b):
    """Plane through the x axis direction and the line a-b (both points in the y-z plane)."""
    a, b = Vector(a), Vector(b)
    n = Vector((1, 0, 0)).cross(b - a).normalized()
    return [(a, n)]


def finish(o, k, mats, solid=0.0):
    for m in mats:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    bpy.context.view_layer.objects.active = o
    if solid:
        s = o.modifiers.new('s', 'SOLIDIFY')
        s.thickness = solid
        s.offset = -1
        bpy.ops.object.modifier_apply(modifier='s')
    o.parent = k.arm
    o.matrix_world = k.mw.copy()
    o.modifiers.new('Armature', 'ARMATURE').object = k.arm
    return o


def garment(k, name, sel, off, mats, trim=0, smooth=4, uvs=3.0, solid=0.0, uvfn=None, cuts=(), subdiv=0):
    """Cut the faces `sel(centre, region)` from the body (after slicing it along
    `cuts`), relax them (washes out muscles), push them out along the normals by
    `off(pos, region)` metres and keep the body's skin weights. Faces within
    `trim` rings of the open edges get the second material (hems, cuffs)."""
    bm = bmesh.new()
    bm.from_mesh(k.body.data)
    for co, no in cuts:
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    mw = k.mw
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not sel(mw @ f.calc_center_median(), k.region(mw @ f.calc_center_median()))], context='FACES')
    if subdiv:
        # a finer surface, for garments whose offset carries a pattern (scales, flutes)
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=True)
    reg = {v: k.region(mw @ v.co) for v in bm.verts}
    inner = [v for v in bm.verts if not v.is_boundary]
    for _ in range(smooth):
        bmesh.ops.smooth_vert(bm, verts=inner, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    moves = [v.normal * off(mw @ v.co, reg[v]) for v in bm.verts]
    for v, d in zip(bm.verts, moves):
        v.co += d
    ring = {}
    front = [v for v in bm.verts if v.is_boundary]
    for v in front:
        ring[v] = 0
    for r in range(1, trim + 1):
        nxt = []
        for v in front:
            for e in v.link_edges:
                o = e.other_vert(v)
                if o not in ring:
                    ring[o] = r
                    nxt.append(o)
        front = nxt
    for f in bm.faces:
        f.material_index = 1 if trim and len(mats) > 1 and all(v in ring for v in f.verts) else 0
    uvl = bm.loops.layers.uv.active
    if uvl:
        for f in bm.faces:
            for l in f.loops:
                l[uvl].uv = uvfn(mw @ l.vert.co) if uvfn else l[uvl].uv * uvs
    nm = bpy.data.meshes.new(name)
    bm.to_mesh(nm)
    bm.free()
    for extra in [l.name for l in nm.uv_layers][1:]:
        if extra in nm.uv_layers:
            nm.uv_layers.remove(nm.uv_layers[extra])
    o = bpy.data.objects.new(name, nm)
    bpy.context.scene.collection.objects.link(o)
    for g in k.body.vertex_groups:
        o.vertex_groups.new(name=g.name)
    return finish(o, k, mats, solid)


def split_body(k, skin):
    """The body as one mesh per region (garments hide what they cover). The
    normals of the whole body are kept so the seams between pieces do not show."""
    parts = []
    for R in REGIONS:
        o = garment(k, 'Body_' + R, lambda c, r, R=R: r == R, lambda p, r: 0.0, [skin], smooth=0, uvs=1.0)
        me = o.data
        me.normals_split_custom_set_from_vertices([k.normals.get(tuple(round(c, 5) for c in v.co), v.normal) for v in me.vertices])
        parts.append(o)
    return parts


def skirt2(k, name, z_top, z_bot, r_top, r_bot, mats, split=False, band=0.035):
    o = skirt(k.arm, k.body, name, z_top, z_bot, r_top, r_bot, mats[0], front_split=split)
    if len(mats) > 1:
        o.data.materials.append(mats[1])
        for p in o.data.polygons:
            if (o.matrix_world @ p.center).z < z_bot + band:
                p.material_index = 1
    return o


def prim(k, name, kind, loc, mat, bone, rot=(0, 0, 0), scale=(1, 1, 1), **kw):
    before = set(bpy.data.objects)
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(location=loc, rotation=rot, **kw)
    o = [x for x in bpy.data.objects if x not in before][0]
    o.name = name
    o.scale = scale
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    rigid(o, k.arm, bone)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    objs[0].name = name
    objs[0].data.name = name
    return objs[0]


# ------------------------------------------------------------------ the six looks
def above(c, pl):
    co, no = pl[0]
    return (c - co).dot(no) > 0


def look_parts(k, M):
    """Garment pieces of the six original looks (3 per body). The game shows and
    colours them per look (Avatar.LOOKS)."""
    ax = lambda c: abs(c.x)
    G, out = garment, []
    cloth, trim, silk, leather, wraps, metal = M['cloth'], M['trim'], M['silk'], M['leather'], M['stripes'], M['metal']
    trunk = ('Torso', 'Hips')
    fem = k.gender == 'female'
    lower = ('Hips', 'Thighs', 'Calves')
    if not fem:
        # Wanderer: linen shirt with sleeves to mid-forearm, bandolier, shoulder guard
        out.append(G(k, 'L_Shirt', lambda c, r: r in ('Torso', 'UpperArms') or (r == 'LowerArms' and ax(c) < k.LA + 0.11) or (r == 'Hips' and c.z > k.P - 0.02),
                     lambda p, r: 0.022 if r == 'LowerArms' else 0.012 + 0.006 * smoothstep(k.Wst + 0.06, k.Wst - 0.04, p.z),
                     [cloth, cloth], trim=1, cuts=X(k.LA + 0.11) + Z(k.P - 0.02)))
        A, B = Vector((0.17, 0, k.UAz + 0.05)), Vector((-0.17, 0, k.P + 0.02))
        d = (B - A).normalized()
        n = Vector((-d.z, 0, d.x))
        out.append(G(k, 'L_Strap', lambda c, r: r in trunk and abs((c - A).dot(n)) < 0.032, lambda p, r: 0.03, [leather], smooth=2,
                     cuts=[(A + n * 0.032, n), (A - n * 0.032, n)]))
        sh = k.b['upperarm_l']
        out.append(plate_pauldron(k.arm, 'L_Pauldron_L', 1, (sh.x + 0.07, sh.y, sh.z), leather))
        # Blade Disciple: sleeveless tunic with jade hems over a split skirt
        out.append(G(k, 'L_Tunic', lambda c, r: r == 'Torso' or (r == 'Hips' and c.z > k.P - 0.04),
                     lambda p, r: 0.014, [silk, trim], trim=1, cuts=Z(k.P - 0.04)))
        knot = [prim(k, 'knot', 'uv_sphere', (0, k.Hy + 0.045, k.T - 0.005), cloth, 'Head', scale=(0.042, 0.042, 0.036), segments=14, ring_count=8),
                prim(k, 'tie', 'cylinder', (0, k.Hy + 0.045, k.T - 0.03), trim, 'Head', scale=(0.03, 0.03, 0.012), vertices=12)]
        out.append(join(knot, 'L_Topknot'))
        out.append(skirt2(k, 'L_TunicSkirt', k.P + 0.03, k.CA + 0.04, 0.2, 0.27, [silk, trim], split=True))
        # Fist Monk: ink over the left shoulder, chest and both upper arms; headband
        def tat_uv(p):
            if abs(p.x) > k.Sx:
                a = math.atan2(p.y, p.z - k.UAz)
                return ((a / (2 * math.pi) + 0.5) * 2, (abs(p.x) - k.UA) * 3.2)
            return (p.x * 3.2 + 0.3, p.z * 3.2)
        out.append(G(k, 'L_Tattoo', lambda c, r: r == 'UpperArms' or (r == 'Torso' and c.x > 0.01 and c.z > k.S3 - 0.1),
                     lambda p, r: 0.0025, [M['tattoo']], smooth=0, uvfn=tat_uv, cuts=Z(k.S3 - 0.1) + [(Vector((0.01, 0, 0)), Vector((1, 0, 0)))]))
        F = k.Hd + 0.62 * k.H
        out.append(G(k, 'L_Headband', lambda c, r: r == 'Head' and abs(c.z - F) < 0.02, lambda p, r: 0.018, [cloth], smooth=2, cuts=Z(F - 0.02) + Z(F + 0.02)))
        tails = [prim(k, 'tail', 'cube', (0.03 * s, k.Hy + 0.11, F - 0.07), cloth, 'Head', rot=(0.3, 0.25 * s, 0), scale=(0.018, 0.004, 0.08)) for s in (1, -1)]
        out.append(join(tails, 'L_Headband_Tail'))
    else:
        # Crimson Dancer: short dress with gold hems, dark sleeves
        out.append(G(k, 'L_Dress', lambda c, r: r == 'Torso' or (r == 'Hips' and c.z > k.P - 0.06),
                     lambda p, r: 0.012, [silk, trim], trim=1, cuts=Z(k.P - 0.06)))
        out.append(skirt2(k, 'L_DressSkirt', k.P + 0.02, k.TH - 0.2, 0.185, 0.27, [silk, trim]))
        out.append(G(k, 'L_Sleeves', lambda c, r: r in ('UpperArms', 'LowerArms'),
                     lambda p, r: 0.011 + 0.014 * smoothstep(k.LA, k.HA - 0.02, abs(p.x)), [cloth, trim], trim=1))
        # Sand Rover: leather crop top and short skirt
        out.append(G(k, 'L_CropTop', lambda c, r: r == 'Torso' and c.z > k.S3 - 0.07,
                     lambda p, r: 0.012, [leather, leather], trim=1, cuts=Z(k.S3 - 0.07)))
        out.append(skirt2(k, 'L_ShortSkirt', k.P + 0.0, k.TH - 0.17, 0.18, 0.245, [leather, leather], split=True, band=0.025))
        # Court Lady: robe with bell sleeves and a long skirt, hair ornaments
        out.append(G(k, 'L_Robe', lambda c, r: r in ('Torso', 'UpperArms', 'LowerArms', 'Hips'),
                     lambda p, r: 0.014 + 0.07 * smoothstep(k.LA, k.HA - 0.02, abs(p.x)) + (0.006 if r == 'Hips' else 0.0), [silk, trim], trim=2))
        out.append(skirt2(k, 'L_RobeSkirt', k.P + 0.04, k.FO + 0.0, 0.2, 0.34, [silk, trim]))
        pins = []
        for s in (1, -1):
            pins.append(prim(k, 'pin', 'cylinder', (0.0, k.Hy + 0.06, k.Hd + 0.82 * k.H), metal, 'Head',
                             rot=(0.0, math.pi / 2 + 0.35 * s, 0.0), scale=(0.006, 0.006, 0.13), vertices=8))
            pins.append(prim(k, 'flower', 'uv_sphere', (0.085 * s, k.Hy + 0.03, k.Hd + 0.86 * k.H), trim, 'Head',
                             scale=(0.028, 0.012, 0.028), segments=10, ring_count=6))
            pins.append(prim(k, 'bead', 'uv_sphere', (0.1 * s, k.Hy + 0.0, k.Hd + 0.66 * k.H), metal, 'Head',
                             scale=(0.008, 0.008, 0.02), segments=8, ring_count=5))
        out.append(join(pins, 'L_Ornament'))
    # shared pieces
    out.append(G(k, 'L_Collar', lambda c, r: r == 'Head' and c.z < k.Hd - 0.005, lambda p, r: 0.02, [silk, trim], trim=1, smooth=3, solid=0.005, cuts=Z(k.Hd - 0.005)))
    out.append(G(k, 'L_Trousers', lambda c, r: r in lower,
                 lambda p, r: 0.012 + 0.012 * smoothstep(k.FO + 0.22, k.FO + 0.06, p.z), [cloth, cloth], trim=1))
    out.append(G(k, 'L_WideTrousers', lambda c, r: r in ('Hips', 'Thighs') or (r == 'Calves' and c.z > k.FO + 0.2),
                 lambda p, r: 0.016 + 0.018 * smoothstep(k.Cr + 0.05, k.Cr - 0.08, p.z), [cloth, cloth], trim=1, smooth=6, cuts=Z(k.FO + 0.2)))
    out.append(G(k, 'L_ShinWraps', lambda c, r: r == 'Calves' and c.z < k.FO + 0.27, lambda p, r: 0.016, [wraps], smooth=3, cuts=Z(k.FO + 0.27)))
    out.append(G(k, 'L_ArmWraps', lambda c, r: r == 'LowerArms' and ax(c) > k.LA + 0.06, lambda p, r: 0.009, [wraps], smooth=2, cuts=X(k.LA + 0.06)))
    out.append(G(k, 'L_Boots', lambda c, r: r == 'Feet' or (r == 'Calves' and c.z < k.CA - 0.05),
                 lambda p, r: 0.011 if r == 'Feet' else 0.02 + 0.012 * smoothstep(k.CA - 0.16, k.CA - 0.05, p.z), [leather, leather], trim=1, cuts=Z(k.CA - 0.05)))
    out.append(G(k, 'L_Shoes', lambda c, r: r == 'Feet', lambda p, r: 0.008, [cloth, cloth], trim=1))
    out.append(G(k, 'L_Belt', lambda c, r: r in trunk and k.P + 0.03 < c.z < k.P + 0.09, lambda p, r: 0.026, [leather], smooth=2,
                 cuts=Z(k.P + 0.03) + Z(k.P + 0.09)))
    out.append(prim(k, 'L_Belt_Buckle', 'cube', (0.0, k.b['pelvis'].y - 0.135 * k.w - 0.01, k.P + 0.06), metal, 'pelvis', scale=(0.03, 0.008, 0.024)))
    out.append(G(k, 'L_Sash', lambda c, r: r in trunk and k.P + 0.05 < c.z < k.P + 0.16, lambda p, r: 0.034, [silk, trim], trim=1, smooth=3,
                 cuts=Z(k.P + 0.05) + Z(k.P + 0.16)))
    return out


# ------------------------------------------------------------------ Item Mall hats and attachments
def _pts(k):
    if not hasattr(k, 'pts'):
        k.pts = [k.mw @ v.co for v in k.body.data.vertices]
    return k.pts


def slice_r(k, z, band=0.012, xmax=0.2):
    """Half widths (x, y) and the y centre of the body slice at height z."""
    ps = [p for p in _pts(k) if abs(p.z - z) < band and abs(p.x) < xmax]
    cy = (max(p.y for p in ps) + min(p.y for p in ps)) / 2
    return max(abs(p.x) for p in ps), max(abs(p.y - cy) for p in ps), cy


def dome(k, name, z0, cy, rx, ry, h, mat, bone='Head'):
    """Upper half of an ellipsoid, open at the bottom."""
    o = prim(k, name, 'uv_sphere', (0, cy, z0), mat, bone, scale=(rx, ry, h), segments=32, ring_count=16)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < z0 - 1e-4], context='VERTS')
    bm.to_mesh(o.data)
    bm.free()
    return o


def tube(k, name, z0, z1, cy, rx, ry, mat, bone='Head', flare=1.0, fill='NOTHING'):
    """Elliptic tube from z0 to z1 (top radius scaled by flare)."""
    return prim(k, name, 'cone', (0, cy, (z0 + z1) / 2), mat, bone, scale=(rx, ry, 1),
                radius1=1.0, radius2=flare, depth=abs(z1 - z0), vertices=36, end_fill_type=fill)


def ring(k, name, z, cy, rx, ry, minor, mat, bone='Head', rot=(0, 0, 0)):
    return prim(k, name, 'torus', (0, cy, z), mat, bone, rot=rot, scale=(rx, ry, rx),
                major_radius=1.0, minor_radius=minor / rx, major_segments=40, minor_segments=10)


# ------------------------------------------------------------------ shop armour pieces
def armour_parts(k, A):
    """A_<category>_<slot>: armour = plate, protector = leather, garment = cloth.
    Materials AM_main / AM_trim / AM_accent are recoloured per set in game."""
    G, out = garment, []
    main, trim, acc = A['main'], A['trim'], A['accent']
    ax = lambda c: abs(c.x)
    flare = lambda p, a: a * smoothstep(k.LA, k.HA - 0.02, abs(p.x))
    lower = ('Hips', 'Thighs', 'Calves')
    # chest
    out.append(G(k, 'A_armor_chest', lambda c, r: r == 'Torso' or (r == 'Hips' and c.z > k.P - 0.03), lambda p, r: 0.034, [main, trim], trim=2, smooth=10, cuts=Z(k.P - 0.03)))
    out.append(skirt2(k, 'A_armor_chest_Skirt', k.P + 0.03, k.TH - 0.2, 0.2, 0.28, [acc, trim], split=True))
    out.append(G(k, 'A_protector_chest', lambda c, r: r in ('Torso', 'UpperArms') or (r == 'Hips' and c.z > k.P - 0.03),
                 lambda p, r: 0.022, [main, trim], trim=1, smooth=6, cuts=Z(k.P - 0.03)))
    out.append(skirt2(k, 'A_protector_chest_Skirt', k.P + 0.03, k.TH - 0.16, 0.19, 0.26, [acc, trim], split=True, band=0.025))
    out.append(G(k, 'A_garment_chest', lambda c, r: r in ('Torso', 'UpperArms', 'LowerArms', 'Hips'),
                 lambda p, r: 0.02 + flare(p, 0.05), [main, trim], trim=2, smooth=6))
    out.append(skirt2(k, 'A_garment_chest_Skirt', k.P + 0.05, k.FO + 0.03, 0.21, 0.34, [main, trim], split=True))
    # legs
    out.append(G(k, 'A_armor_legs', lambda c, r: r in ('Hips', 'Thighs') or (r == 'Calves' and c.z > k.FO + 0.1),
                 lambda p, r: 0.024 + 0.012 * smoothstep(0.1, 0.0, abs(p.z - k.CA)), [main, trim], trim=1, smooth=8, cuts=Z(k.FO + 0.1)))
    out.append(G(k, 'A_protector_legs', lambda c, r: r in lower, lambda p, r: 0.018, [main, trim], trim=1, smooth=6))
    out.append(G(k, 'A_garment_legs', lambda c, r: r in ('Hips', 'Thighs') or (r == 'Calves' and c.z > k.FO + 0.06),
                 lambda p, r: 0.02 + 0.016 * smoothstep(k.Cr + 0.05, k.Cr - 0.08, p.z), [main, trim], trim=1, smooth=6))
    # feet
    out.append(G(k, 'A_armor_feet', lambda c, r: r == 'Feet' or (r == 'Calves' and c.z < k.CA - 0.04),
                 lambda p, r: 0.016 if r == 'Feet' else 0.03 + 0.012 * smoothstep(k.CA - 0.14, k.CA - 0.04, p.z), [main, trim], trim=1, cuts=Z(k.CA - 0.04)))
    out.append(G(k, 'A_protector_feet', lambda c, r: r == 'Feet' or (r == 'Calves' and c.z < k.CA - 0.08),
                 lambda p, r: 0.012 if r == 'Feet' else 0.024, [main, trim], trim=1, cuts=Z(k.CA - 0.08)))
    out.append(G(k, 'A_garment_feet', lambda c, r: r == 'Feet', lambda p, r: 0.01, [main, trim], trim=1))
    # hands
    out.append(G(k, 'A_armor_hands', lambda c, r: r in ('Hands', 'LowerArms'),
                 lambda p, r: 0.007 if r == 'Hands' else 0.02 + 0.012 * smoothstep(k.LA + 0.1, k.LA + 0.02, abs(p.x)), [main, trim], trim=1, smooth=3))
    out.append(G(k, 'A_protector_hands', lambda c, r: r in ('Hands', 'LowerArms'),
                 lambda p, r: 0.005 if r == 'Hands' else 0.016, [main, trim], trim=1, smooth=3))
    out.append(G(k, 'A_garment_hands', lambda c, r: r == 'Hands' or (r == 'LowerArms' and ax(c) > k.LA + 0.07),
                 lambda p, r: 0.005 if r == 'Hands' else 0.012, [main, trim], trim=1, smooth=2, cuts=X(k.LA + 0.07)))
    # shoulders
    sh = k.b['upperarm_l']
    for s in (1, -1):
        out.append(plate_pauldron(k.arm, 'A_armor_shoulders_%s' % ('L' if s > 0 else 'R'), s, (s * (sh.x + 0.07), sh.y, sh.z + 0.01), main))
    out.append(G(k, 'A_protector_shoulders', lambda c, r: r in ('Torso', 'UpperArms') and 0.09 < ax(c) < k.UA + 0.13 and c.z > k.UAz - 0.03,
                 lambda p, r: 0.042, [main, trim], trim=1, smooth=6, cuts=X(0.09) + X(k.UA + 0.13) + Z(k.UAz - 0.03)))
    out.append(G(k, 'A_garment_shoulders', lambda c, r: (r == 'Torso' and c.z > k.S3 + 0.04) or (r == 'UpperArms' and ax(c) < k.UA + 0.09 and c.z > k.UAz - 0.04),
                 lambda p, r: 0.046, [main, trim], trim=2, smooth=8, cuts=Z(k.S3 + 0.04) + X(k.UA + 0.09) + Z(k.UAz - 0.04)))
    # head: a tilted cut keeps the face free (front edge higher than the back)
    def cap(fz, bz):
        return PL((0, k.Hy - 0.12, k.EY + fz), (0, k.Hy + 0.12, k.Hd + bz * k.H))
    for name, pl, off, sm in (('A_armor_head', cap(0.03, 0.15), 0.032, 10), ('A_protector_head', cap(0.05, 0.36), 0.022, 8),
                              ('A_garment_head', cap(0.04, -0.35), 0.04, 10)):
        out.append(G(k, name, lambda c, r, pl=pl: r == 'Head' and above(c, pl), lambda p, r, off=off: off, [main, trim], trim=1, smooth=sm, cuts=pl))
    out.append(prim(k, 'A_armor_head_Crest', 'cone', (0, k.Hy, k.T + 0.06), acc, 'Head', scale=(0.022, 0.022, 0.06), vertices=10))
    return out


# ------------------------------------------------------------------ build
def build(gender):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    G_ = gender.capitalize()
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(UBC, 'Base Characters', 'Godot - UE', 'Superhero_%s_FullBody.gltf' % G_), merge_vertices=True)
    base = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in base if o.type == 'ARMATURE'][0]
    arm.name = 'Armature'
    parts, body = [], None
    for o in base:
        if o.type != 'MESH' or o.name.startswith('Icosphere'):
            continue
        mats = [s.material.name for s in o.material_slots if s.material]
        if any('Eyes' in m for m in mats):
            o.name = 'Eyes'
            parts.append(o)
        elif any('Hair' in m for m in mats):
            o.name = 'Brows'
            parts.append(o)
        else:
            body = o
    drop([o for o in base if o.type == 'MESH' and o.name.startswith('Icosphere')])
    k = Kit(gender, arm, body)
    eyes = [o for o in parts if o.name == 'Eyes'][0]
    k.EY = max((eyes.matrix_world @ v.co).z for v in eyes.data.vertices)
    for h in HAIRS[gender]:
        for o in adopt(imp(os.path.join(HAIR, h + '.gltf')), arm, 'Hair'):
            o.name = h
            if not o.vertex_groups:
                rigid(o, arm, 'Head')
            parts.append(o)
    tex = os.path.join(OUT, 'textures')
    os.makedirs(tex, exist_ok=True)
    g = lambda n, kind: grain_png(os.path.join(tex, n), kind)
    M = {
        'cloth': material('M_Cloth', (1, 1, 1), 0.92, tex=g('T_Grain_Cloth.png', 'cloth')),
        'silk': material('M_Silk', (1, 1, 1), 0.5, tex=g('T_Grain_Silk.png', 'silk')),
        'leather': material('M_Leather', (1, 1, 1), 0.65, tex=g('T_Grain_Leather.png', 'leather')),
        'trim': material('M_Trim', (1, 1, 1), 0.4, 0.3, tex=g('T_Grain_Trim.png', 'trim')),
        'stripes': material('M_Wraps', (1, 1, 1), 0.9, tex=g('T_Grain_Wraps.png', 'stripes')),
        'metal': material('M_Metal', (0.8, 0.65, 0.3), 0.3, 0.9),
        'jade': material('M_Jade', (1, 1, 1), 0.2),
        'fur': material('M_Fur', (1, 1, 1), 0.95, tex=os.path.join(tex, 'T_Grain_Cloth.png')),
        'veil': material('M_Veil', (1, 1, 1), 0.6),
        'cloth2': material('M_Cloth2', (1, 1, 1), 0.9, tex=os.path.join(tex, 'T_Grain_Cloth.png')),
        'silk2': material('M_Silk2', (1, 1, 1), 0.45, tex=os.path.join(tex, 'T_Grain_Silk.png')),
        'leather2': material('M_Leather2', (1, 1, 1), 0.45, tex=os.path.join(tex, 'T_Grain_Leather.png')),
        'gem': material('M_Gem', (1, 1, 1), 0.08, 0.2),
        'glow': material('M_Glow', (1, 1, 1), 0.3),
        'ice': material('M_Ice', (1, 1, 1), 0.05, 0.1),
        'diamond': material('M_Diamond', (1, 1, 1), 0.55, tex=g('T_Grain_Diamond.png', 'diamond')),
        'stars': material('M_Stars', (1, 1, 1), 0.7, tex=g('T_Grain_Stars.png', 'stars')),
        'tattoo': material('M_Tattoo', (1, 1, 1), 0.6, tex=tattoo_png(os.path.join(tex, 'T_Tattoo.png'))),
    }
    tm = M['tattoo']
    tm.blend_method = 'CLIP'
    nt = tm.node_tree
    img = [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0]
    nt.links.new(img.outputs['Alpha'], nt.nodes['Principled BSDF'].inputs['Alpha'])
    A = {
        'main': material('AM_main', (1, 1, 1), 0.6, tex=g('T_Grain_Metal.png', 'metal')),
        'trim': material('AM_trim', (1, 1, 1), 0.4, 0.5, tex=os.path.join(tex, 'T_Grain_Trim.png')),
        'accent': material('AM_accent', (1, 1, 1), 0.7, tex=os.path.join(tex, 'T_Grain_Leather.png')),
    }
    g('T_Grain_Lamellar.png', 'lamellar')
    skin = body.material_slots[0].material
    # the kit multiplies the skin texture by a vertex colour; the cut pieces do not
    # carry it, so the texture drives the base colour directly
    nt = skin.node_tree
    bsdf = nt.nodes['Principled BSDF']
    timg = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'Dark' in n.image.name or n.type == 'TEX_IMAGE' and 'Light' in n.image.name][0]
    nt.links.new(timg.outputs['Color'], bsdf.inputs['Base Color'])
    parts += look_parts(k, M)
    parts += armour_parts(k, A)
    M['veil'].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.45
    for nm in ('veil', 'ice'):
        M[nm].blend_method = 'BLEND'
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mall_models
    # CHAR_EAST_ONLY=1: a quick body for working on the eastern sets (no mall pieces, no western sets)
    east_only = os.environ.get('CHAR_EAST_ONLY') == '1'
    bare = os.environ.get('CHAR_BARE') == '1'      # CHAR_BARE=1: no shop sets at all (quick bodies for the face work)
    if not east_only and not bare:
        parts += mall_models.build(k, M, globals())
        # the nine Constantinople sets (Lv 32/42/52), each with a mesh of its own per slot
        import city_armour
        parts += city_armour.build(k, A, globals(), mall_models)
    # the nine Dunhuang sets (Lv 2/12/22), each with a mesh of its own per slot
    if not bare:
        import east_armour
        parts += east_armour.build(k, A, globals(), mall_models)
    straw = material('M_Straw', (0.78, 0.66, 0.42), 0.85, tex=fabric_png(os.path.join(tex, 'T_Straw.png'), (0.8, 0.68, 0.43), (0.66, 0.54, 0.32), (0.55, 0.42, 0.25), 'stripes'))
    parts.append(straw_hat(arm, 'East_StrawHat', k.Hd, straw))
    parts += split_body(k, skin)
    bpy.data.objects.remove(body, do_unlink=True)
    # the eight preset faces of each body: shape keys Face1..Face8 on the head pieces
    # (Body_Head, Eyes, Brows, Hair_*), made by faces_<gender>.py when it exists; it returns
    # the pieces it adds (its sculpted hair), which are exported with the rest
    try:
        fm = __import__('faces_' + gender)
    except ImportError:
        fm = None
    if fm is not None:
        parts += [o for o in (fm.build(k, [o for o in parts if o.type == 'MESH'], globals()) or []) if o not in parts]
    for o in parts:
        if o.type == 'MESH':
            for a in [a.name for a in o.data.color_attributes if a.name]:
                o.data.color_attributes.remove(o.data.color_attributes[a])
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.data.objects:
        o.select_set(o in parts or o == arm)
    for im in bpy.data.images:
        if im.size[0] > 2048:
            im.scale(2048, 2048 * im.size[1] // im.size[0])
    path = os.path.join(OUT, 'body_%s.gltf' % gender)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLTF_SEPARATE', export_texture_dir='textures',
                              use_selection=True, export_animations=False,
                              export_yup=True, export_apply=False, export_skins=True, export_morph=True, export_morph_normal=False,
                              export_image_format='AUTO')
    # skin weights as bytes, face keys sparse and without sub-millimetre noise (pack_gltf.py):
    # keeps the bodies well under GitHub's 50 MB file size
    import pack_gltf
    pack_gltf.pack(path)
    path = path[:-5] + '.bin'
    info = {'file': os.path.basename(path), 'parts': sorted(o.name for o in parts), 'bytes': os.path.getsize(path),
            'verts': sum(len(o.data.vertices) for o in parts)}
    print('CHAR', json.dumps(info))
    if os.environ.get('CHAR_BLEND'):
        bpy.ops.wm.save_as_mainfile(filepath=os.environ['CHAR_BLEND'] % gender)
    return info


if __name__ == '__main__':
    genders = [a for a in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else ['male', 'female']
    man = {g: build(g) for g in genders}
    jp = os.path.join(OUT, 'characters.json')
    old = json.load(open(jp)) if os.path.exists(jp) else {}
    old.update(man)
    json.dump(old, open(jp, 'w'), indent=1)
    # the preset characters (face, textures, hair and build of each) for both games
    import body_presets
    print('PRESETS', body_presets.write_presets(OUT))
