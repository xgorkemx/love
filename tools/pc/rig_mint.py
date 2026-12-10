"""Monster meshes from Mint's free CC0 library, rigged onto the project's own
monster skeletons and animations.

The procedural builders (build_creatures.py: boar, wolf, cat;
build_monsters.py: spider, scorpion, golem) still make the armature and the
Idle / Walk / Run / Attack / Hit / Death actions. Just before export this
script swaps their procedural body for a CC0 model from
https://mint.gg/free-3d-models (licence: CC0 1.0, no attribution required;
recorded in pc/CREDITS.md and tools/pc/mint_sources.json):

  1. download the GLB (cached in tools/pc/.cache/mint/),
  2. reduce it to a game budget (Decimate) and its textures to 1024 px,
  3. scale it to the procedural creature's size (feet on the ground,
     facing -Y like every creature),
  4. fit the skeleton to the mesh: the rig is stretched to the mesh's
     proportions and every leg is moved onto the mesh's own foot (k-means
     on the lowest vertices, seeded with the rig's feet),
  5. skin it (Blender's automatic weights; any vertex left without a
     weight goes to its nearest bone),
  6. rename its material "Fur" so the game's per-species tint applies.

Run: blender -b --factory-startup --python tools/pc/rig_mint.py [-- name ...]
"""
import bpy, json, math, os, sys, urllib.request, importlib.util
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, '.cache', 'mint')
SOURCES = os.path.join(HERE, 'mint_sources.json')
SRC = json.load(open(SOURCES))

# per creature: the builder module, how the mesh is sized against the rig
# (by height or by length), triangle budget, foot band (share of height)
# and how far up a leg follows its foot (0 = only the tip moves).
SPEC = {
    'boar':     dict(mod='build_creatures', fit='z', tris=9000, low=0.12, follow=1.0),
    'wolf':     dict(mod='build_creatures', fit='z', tris=9000, low=0.10, follow=1.0),
    'cat':      dict(mod='build_creatures', fit='z', tris=9000, low=0.10, follow=1.0),
    'horse':    dict(mod='build_creatures', fit='z', tris=12000, low=0.07, follow=1.0),
    'spider':   dict(mod='build_monsters', fit='xy', tris=9000, low=0.16, follow=0.25),
    'scorpion': dict(mod='build_monsters', fit='y', tris=9000, low=0.12, follow=0.35),
    'golem':    dict(mod='build_monsters', fit='z', tris=10000, low=0.08, follow=1.0),
}


def _load(modname):
    spec = importlib.util.spec_from_file_location(modname, os.path.join(HERE, modname + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fetch(name):
    s = SRC['models'][name]
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, s['slug'] + '.glb')
    if not os.path.exists(p):
        req = urllib.request.Request(s['download'], headers={'User-Agent': 'jade-caravan-build'})
        with urllib.request.urlopen(req, timeout=60) as r, open(p, 'wb') as f:
            f.write(r.read())
    return p


def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def chains(name, arm):
    """Leg chains, root bone first."""
    bn = arm.data.bones.keys()
    out = []
    if 'upperFL' in bn:               # the four-legged rig (boar, wolf, cat and pets on them)
        for n in ('FL', 'FR', 'BL', 'BR'):
            out.append(['upper' + n, 'lower' + n, 'foot' + n])
    elif name == 'golem':
        for s in ('L', 'R'):
            out.append(['thigh' + s, 'shin' + s, 'foot' + s])
    else:
        legs = sorted({b[3:-1] for b in bn if b.startswith('leg') and b[-1] in 'abc'})
        for n in legs:
            out.append([b for b in ('leg' + n + 'a', 'leg' + n + 'b', 'leg' + n + 'c') if b in bn])
    return out


def kmeans(pts, seeds, iters=12):
    cs = [Vector(s) for s in seeds]
    for _ in range(iters):
        acc = [[Vector((0, 0)), 0] for _ in cs]
        for p in pts:
            i = min(range(len(cs)), key=lambda k: (p - cs[k]).length_squared)
            acc[i][0] += p
            acc[i][1] += 1
        cs = [a[0] / a[1] if a[1] else c for a, c in zip(acc, cs)]
    return cs


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (a + ab * t - p).length


def swap(name, arm, body):
    sp = SPEC[name]
    src = SRC['models'][name]
    old = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.parent == arm]
    plo, phi = bbox(old)
    # ---------------- import, join, budget
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=fetch(name))
    new = [o for o in bpy.context.scene.objects if o not in before]
    meshes = [o for o in new if o.type == 'MESH']
    for o in bpy.context.scene.objects:
        o.select_set(o in meshes)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    mo = bpy.context.view_layer.objects.active
    mo.parent = None
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in new:
        if o != mo and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    # glTF splits vertices along UV seams: weld them (UVs live on face
    # corners, so they survive) so the mesh is one closed skin for skinning
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0005)
    bpy.ops.object.mode_set(mode='OBJECT')
    tris = sum(len(p.vertices) - 2 for p in mo.data.polygons)
    if tris > sp['tris']:
        d = mo.modifiers.new('Decimate', 'DECIMATE')
        d.ratio = sp['tris'] / tris
        d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=d.name)
    for img in bpy.data.images:
        if img.size[0] > 1024:
            img.scale(1024, 1024)
            img.pack()
    # ---------------- size and place like the procedural creature
    mlo, mhi = bbox([mo])
    pe, me = phi - plo, mhi - mlo
    if sp['fit'] == 'z':
        s = pe.z / me.z
    elif sp['fit'] == 'y':
        s = pe.y / me.y
    else:
        s = (pe.x + pe.y) / (me.x + me.y)
    s *= float(src.get('size', 1.0))
    mc = Vector(((mlo.x + mhi.x) / 2, (mlo.y + mhi.y) / 2, mlo.z))
    pc = Vector(((plo.x + phi.x) / 2, (plo.y + phi.y) / 2, 0.0))
    for v in mo.data.vertices:
        v.co = pc + (v.co - mc) * s
    mo.data.update()
    mlo, mhi = bbox([mo])
    me = mhi - mlo
    # ---------------- fit the skeleton to the mesh
    k = Vector([max(0.6, min(1.7, me[i] / max(pe[i], 1e-6))) for i in range(3)])
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.scene.objects:
        o.select_set(o == arm)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.data.edit_bones

    def st(p):
        return Vector((pc.x + (p.x - pc.x) * k.x, pc.y + (p.y - pc.y) * k.y, p.z * k.z))
    for b in eb:
        b.head, b.tail = st(b.head), st(b.tail)
    low = [Vector((v.co.x, v.co.y)) for v in mo.data.vertices if v.co.z < me.z * sp['low']]
    legs = chains(name, arm)
    if low and legs:
        seeds = [Vector((eb[c[-1]].tail.x, eb[c[-1]].tail.y)) for c in legs]
        feet = kmeans(low, seeds)
        for c, tip, foot in zip(legs, seeds, feet):
            dlt = foot - tip
            if dlt.length > me.z * 0.6:
                dlt = dlt.normalized() * me.z * 0.6
            n = len(c)
            for i, bname in enumerate(c):
                b = eb[bname]
                for end, t in (('head', i / n), ('tail', (i + 1) / n)):
                    w = sp['follow'] + (1.0 - sp['follow']) * t
                    p = getattr(b, end)
                    setattr(b, end, Vector((p.x + dlt.x * w, p.y + dlt.y * w, p.z)))
    # nothing hangs off the root: it only carries the whole body
    for b in eb:
        b.use_deform = b.name != 'root'
    bpy.ops.object.mode_set(mode='OBJECT')
    # ---------------- the procedural body goes, the CC0 mesh is skinned
    for o in old:
        bpy.data.objects.remove(o, do_unlink=True)
    mo.name = name
    mo.data.name = name
    for o in bpy.context.scene.objects:
        o.select_set(o in (mo, arm))
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    bones = [(b.name, b.head_local, b.tail_local) for b in arm.data.bones if b.use_deform]
    groups = {g.index: g.name for g in mo.vertex_groups}
    fixed = 0
    for v in mo.data.vertices:
        if sum(g.weight for g in v.groups if g.group in groups) > 1e-4:
            continue
        nm = min(bones, key=lambda b: seg_dist(v.co, b[1], b[2]))[0]
        g = mo.vertex_groups.get(nm) or mo.vertex_groups.new(name=nm)
        g.add([v.index], 1.0, 'REPLACE')
        fixed += 1
    for m in list(bpy.data.materials):
        if m.name.startswith('Fur') and m not in mo.data.materials[:]:
            bpy.data.materials.remove(m)          # the procedural body's, gone with it
    for m in mo.data.materials:
        if m:
            m.name = 'Fur'
            break
    tris = sum(len(p.vertices) - 2 for p in mo.data.polygons)
    print('MINT', name, src['slug'], 'tris', tris, 'scale %.3f' % s, 'rig k', tuple(round(x, 2) for x in k), 'unweighted fixed', fixed)
    return mo


if __name__ == '__main__':
    want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else list(SPEC)
    mods = {}
    for n in want:
        mn = SPEC[n]['mod']
        if mn not in mods:
            mods[mn] = _load(mn)
        m = mods[mn]
        m.PRE_EXPORT = swap
        if mn == 'build_creatures':
            m.build(n, m.SPECIES[n])
        else:
            m.BUILDERS[n]()
