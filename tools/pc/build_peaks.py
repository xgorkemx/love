"""Project-original landscape rock forms for the mountains round the region:
tall karst towers with pines on their heads, sheer cliff slabs to set into the
mountainsides, layered red Danxia buttresses for the desert edge, a natural
stone arch, balanced and overhanging crags, boulders and scree to blend their
feet into the ground.  Seen from hundreds of metres away, like the ink
landscapes they are drawn after.

Everything is made here from noise: a high-resolution form (a lathe, a rounded
box or a swept tube, carved by flutes, bedding notches, strata and noise), then
decimated to the game's budget (LOD0 1.5-6k triangles) and again for the far
level (LOD1 300-800).  The pines and shrubs on the heads are this kit's own
low-poly "painted" pines (layered umbrella crowns), joined into the piece so a
tower keeps its green cap at any distance.

No UVs: both games texture these by world position (triplanar) with the
terrain's own rock layer (assets/materials/rock, Poly Haven cliff_side, CC0).
What the texture cannot know rides in the vertex colour:
  rgb  a tint multiplied into the rock at twice its value (0.5 = as is):
       grey limestone, rain streaks, moss on ledges, red/buff Danxia strata
  a    0 = the rock as photographed (warm sandstone), 0.5 = the rock made grey
       (limestone), 1 = no rock at all, the tint is the colour (pines, shrubs)

Out: pc/assets/peaks/<name>.glb (nodes <name>_lod0, <name>_lod1, one material
"peak") and pc/assets/peaks/peaks.json (sizes, footprints, triangles).

Run: blender -b --factory-startup --python tools/pc/build_peaks.py [-- names] [--qa] [--blend keep.blend]
"""
import bpy, bmesh, math, os, sys, random, json
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "pc", "assets", "peaks")
SOURCE = "tools/pc/build_peaks.py"

# ------------------------------------------------------------------ noise
def fbm(x, y, z, octaves=4, seed=0.0):
    s, a, f, tot = 0.0, 1.0, 1.0, 0.0
    o = Vector((seed * 17.31, seed * 3.71, seed * 9.13))
    for _ in range(octaves):
        s += a * noise.noise(Vector((x * f, y * f, z * f)) + o)
        tot += a
        a *= 0.5
        f *= 2.03
    return s / tot


def smooth(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def hash01(i, seed=0):
    h = (int(i) * 374761393 + seed * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h & 0xFFFF) / 65535.0


# ------------------------------------------------------------------ mesh helpers
class M:
    """A mesh in arrays: verts (n,3) float, faces (list of index tuples), colours (n,4)."""
    def __init__(self, v=None, f=None, c=None):
        self.v = np.zeros((0, 3)) if v is None else np.asarray(v, float)
        self.f = [] if f is None else list(f)
        self.c = None if c is None else np.asarray(c, float)

    def add(self, other):
        base = len(self.v)
        self.v = np.vstack([self.v, other.v]) if len(self.v) else other.v.copy()
        self.f += [tuple(i + base for i in fc) for fc in other.f]
        if other.c is not None or self.c is not None:
            mine = self.c if self.c is not None else np.ones((base, 4))
            theirs = other.c if other.c is not None else np.ones((len(other.v), 4))
            self.c = np.vstack([mine, theirs])
        return self

    @property
    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def to_object(m, name):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in m.v], [], [tuple(f) for f in m.f])
    me.validate(clean_customdata=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def from_object(ob):
    me = ob.data
    v = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", v)
    f = [tuple(p.vertices) for p in me.polygons]
    return M(v.reshape(-1, 3), f)


def decimate(m, target, name="tmp"):
    """Collapse-decimate a mesh to about `target` triangles (triangulated)."""
    ob = to_object(m, name)
    # merge what the generators left at the poles and seams first
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    now = len(ob.data.polygons)
    if target < now:
        mod = ob.modifiers.new("dec", 'DECIMATE')
        mod.decimate_type = 'COLLAPSE'
        mod.ratio = target / now
        mod.use_collapse_triangulate = True
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        old = ob.data
        ob.modifiers.clear()
        ob.data = me
        bpy.data.meshes.remove(old)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    out = from_object(ob)
    me = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return out


def vertex_normals(m):
    n = np.zeros_like(m.v)
    for f in m.f:
        a, b, c = m.v[f[0]], m.v[f[1]], m.v[f[2]]
        fn = np.cross(b - a, c - a)
        for i in f:
            n[i] += fn
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    return n / ln


# ------------------------------------------------------------------ forms
BEDS = {}      # seed -> heights of the bedding planes of that tower (for the wet streaks under the ledges)


def lathe(H, R0, prof, seg=96, rings=110, under=25.0, flutes=12, flute_d=0.08, lean=(0.0, 0.0),
          seed=1, cross=0.18, notches=4, notch_d=0.07, detail=0.035, dome=0.55, twist=0.004,
          beds=True, steps=(), chips=0):
    """A tower: rings round a leaning axis, radius R0 * prof(t) (t = z / H),
    irregular in section, fluted by rain, notched by bedding planes, closed by
    a dome of height dome * top radius."""
    rng = random.Random(seed)
    notch_at = [(rng.uniform(0.15, 0.85) * H, rng.uniform(1.2, 3.5), rng.uniform(0.5, 1.0), rng.uniform(0, 6.3)) for _ in range(notches)]
    # deep clefts running down the tower, wandering a little: no round drum
    clefts = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.06, 0.12), rng.uniform(0.14, 0.26)) for _ in range(rng.randint(3, 5))]
    r_top = R0 * prof(1.0)
    dome_h = r_top * dome
    body_top = H - dome_h
    # horizontal joints every 3-8 m: a lip that hangs over a groove, round part of the tower
    planes = []
    if beds:
        zp = rng.uniform(2.0, 6.0)
        while zp < body_top - 2.0:
            planes.append((zp, rng.uniform(0.025, 0.07), rng.uniform(0.02, 0.06), rng.uniform(0, 6.3), rng.uniform(-0.3, 0.9)))
            zp += rng.uniform(3.0, 8.0)
    # step-ins: at these heights (t, fraction) the column narrows for good
    steps = [(t * H, fr, rng.uniform(0, 6.3)) for t, fr in steps]
    BEDS[seed] = [p_[0] for p_ in planes] + [st[0] for st in steps]
    zs = []
    nb = int(rings * 0.85)
    for k in range(nb + 1):
        u = k / nb
        zs.append(-under + (body_top + under) * u)
    for zp in BEDS[seed]:
        zs += [zp + d for d in (-1.1, -0.5, -0.05, 0.3, 0.8, 1.5) if -under < zp + d < body_top]
    zs.sort()
    zz = [zs[0]]
    for z in zs[1:]:
        if z - zz[-1] > 0.18:
            zz.append(z)
    zs = zz
    nd = rings - nb
    phis = [math.pi / 2 * (k + 1) / (nd + 1) for k in range(nd)]
    v, f = [], []

    def radius(theta, z, cap_scale):
        t = max(z, 0.0) / H
        r = R0 * prof(min(t, 1.0))
        if z < 0:
            r *= 1.0 + 0.12 * (-z / under)              # the foot spreads under the ground
        c, s = math.cos(theta), math.sin(theta)
        r *= 1.0 + cross * fbm(c * 1.1, s * 1.1, z * twist + seed * 1.7, 3, seed)
        fl = flute_d * cap_scale * smooth(-5, 8, z)
        if fl > 0:
            g = (0.5 + 0.5 * math.cos(flutes * theta + 1.6 * noise.noise(Vector((z * 0.012, seed * 3.1, 0.5))))) ** 4
            r *= 1.0 - fl * g
        for a0, w, d in clefts:
            da = math.atan2(math.sin(theta - a0 - 0.25 * noise.noise(Vector((z * 0.01, a0, 1.0)))), math.cos(theta - a0))
            r *= 1.0 - d * cap_scale ** 0.5 * math.exp(-(da / w) ** 2) * smooth(-10, 5, z)
        for hz, w, d, a0 in notch_at:
            # bedding planes: a notch round part of the tower only
            side = 0.5 + 0.5 * math.cos(theta - a0)
            r *= 1.0 - notch_d * d * cap_scale * side * math.exp(-((z - hz) / w) ** 2)
        for zp, lip, gro, a0, ext in planes:
            dz = z - zp
            if -2.0 < dz < 2.5:
                side = smooth(-0.35, 0.25, math.cos(theta - a0) + ext)
                r *= 1.0 + cap_scale * side * (lip * smooth(-0.1, 0.25, dz) * smooth(1.7, 0.7, dz)
                                               - gro * math.exp(-((dz + 0.55) / 0.4) ** 2))
        for zp, fr, a0 in steps:
            side = 0.55 + 0.45 * smooth(-0.6, 0.6, math.cos(theta - a0))
            r *= 1.0 - fr * side * smooth(zp - 0.2, zp + 0.4, z)
        x0, y0 = c * r, s * r
        r *= 1.0 + detail * fbm(x0 * 0.09, y0 * 0.09, z * 0.09, 3, seed + 7)
        return r

    def centre(z):
        t = max(z, 0.0) / H
        return lean[0] * t * t, lean[1] * t * t

    for z in zs:
        cx, cy = centre(z)
        for i in range(seg):
            th = 2 * math.pi * i / seg
            r = radius(th, z, 1.0)
            v.append((cx + math.cos(th) * r, cy + math.sin(th) * r, z))
    for phi in phis:
        z = body_top + dome_h * math.sin(phi)
        cx, cy = centre(z)
        for i in range(seg):
            th = 2 * math.pi * i / seg
            r = radius(th, body_top, max(0.0, 1.0 - phi)) * math.cos(phi)
            zz = z + dome_h * 0.12 * fbm(math.cos(th) * 2, math.sin(th) * 2, seed, 2, seed + 3)
            v.append((cx + math.cos(th) * r, cy + math.sin(th) * r, zz))
    nr = len(zs) + len(phis)
    for k in range(nr - 1):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            f.append((a, b, b + seg, a + seg))
    cx, cy = centre(H)
    top = len(v)
    v.append((cx, cy, H + dome_h * 0.05))
    for i in range(seg):
        f.append(((nr - 1) * seg + i, (nr - 1) * seg + (i + 1) % seg, top))
    bot = len(v)
    v.append((0.0, 0.0, -under))
    for i in range(seg):
        f.append(((i + 1) % seg, i, bot))
    m = M(v, f)
    # chunks broken out of the walls: flat fracture faces between two joints
    chip(m, rng, sorted(BEDS[seed]), chips, centre)
    return m


def chip(m, rng, joints, n, centre=lambda z: (0.0, 0.0)):
    """Break n chunks out of a form: each a flat fracture face cut between two joints
    (heights), on one side, 14-28% in from the outermost point there."""
    for _ in range(n if len(joints) > 3 else 0):
        k = rng.randrange(len(joints) - 2)
        z0, z1 = joints[k], joints[min(len(joints) - 1, k + rng.randint(1, 3))]
        a = rng.uniform(0, 2 * math.pi)
        d = np.array([math.cos(a), math.sin(a), rng.uniform(-0.15, 0.25)])
        d /= np.linalg.norm(d)
        cs = np.array([centre(z) for z in m.v[:, 2]])
        rel = m.v - np.stack([cs[:, 0], cs[:, 1], np.zeros(len(m.v))], axis=1)
        band = (m.v[:, 2] > z0) & (m.v[:, 2] < z1)
        if not band.any():
            continue
        sd = rel @ d
        cut = sd[band].max() * rng.uniform(0.72, 0.86)
        over = band & (sd > cut)
        m.v[over] -= np.outer(sd[over] - cut, d)
    return m


def cubesphere(n):
    """A cube of n x n quads a side, vertices shared along the edges ([-1,1]^3)."""
    key, v, f = {}, [], []

    def vid(p):
        k = (round(p[0], 6), round(p[1], 6), round(p[2], 6))
        if k not in key:
            key[k] = len(v)
            v.append(p)
        return key[k]
    axes = [(0, 1, 2, 1), (0, 1, 2, -1), (1, 2, 0, 1), (1, 2, 0, -1), (2, 0, 1, 1), (2, 0, 1, -1)]
    for a, b, c, s in axes:
        ids = [[0] * (n + 1) for _ in range(n + 1)]
        for i in range(n + 1):
            for j in range(n + 1):
                p = [0.0, 0.0, 0.0]
                p[a] = -1 + 2 * i / n
                p[b] = -1 + 2 * j / n
                p[c] = s
                ids[i][j] = vid(tuple(p))
        for i in range(n):
            for j in range(n):
                q = (ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1])
                f.append(q if s > 0 else q[::-1])
    return M(v, f)


def blob(n, dims, z0, roundness=0.6, seed=1):
    """A rounded box of half sizes dims=(hx, hy, hz) standing on z0 (its foot), as (verts, unit dirs)."""
    m = cubesphere(n)
    p = m.v
    ln = np.linalg.norm(p, axis=1, keepdims=True)
    q = p * (1 - roundness) + p / ln * math.sqrt(3) * roundness * 0.62
    mx = np.abs(q).max(axis=0)
    q = q / mx
    m.v = q * np.array(dims) + np.array([0.0, 0.0, z0 + dims[2]])
    return m, q


def facet(m, centre, planes, rng, depth=(0.72, 0.9)):
    """Cut flat faces into a rounded lump: rock that split along its joints."""
    c = np.array(centre, float)
    rel = m.v - c
    ext = np.abs(rel).max(axis=0)
    for _ in range(planes):
        d = np.array([rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.6)])
        d /= np.linalg.norm(d)
        reach = np.abs(d) @ ext
        cut = reach * rng.uniform(*depth)
        s = rel @ d
        over = np.maximum(s - cut, 0)
        rel -= np.outer(over * 0.9, d)
    m.v = rel + c
    return m


def sweep(path, radii, seg=56, under_caps=True, seed=1, detail=0.06):
    """A tube along `path` (list of points), cross-section half sizes radii(t)
    -> (in the path's plane, across it); the ends closed."""
    P = [Vector(p) for p in path]
    n = len(P)
    v, f = [], []
    Y = Vector((0, 1, 0))
    for k in range(n):
        t = k / (n - 1)
        T = (P[min(k + 1, n - 1)] - P[max(k - 1, 0)]).normalized()
        N = T.cross(Y).normalized()
        rn, ry = radii(t)
        for i in range(seg):
            a = 2 * math.pi * i / seg
            q = P[k] + N * (rn * math.cos(a)) + Y * (ry * math.sin(a))
            r = 1.0 + detail * fbm(q.x * 0.08, q.y * 0.08, q.z * 0.08, 3, seed)
            q = P[k] + (q - P[k]) * r
            v.append(tuple(q))
    for k in range(n - 1):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            f.append((a, a + seg, b + seg, b))
    for end, sgn in ((0, 1), (n - 1, -1)):
        c = len(v)
        v.append(tuple(P[end]))
        for i in range(seg):
            a, b = end * seg + i, end * seg + (i + 1) % seg
            f.append((b, a, c) if sgn > 0 else (a, b, c))
    return M(v, f)


def catmull(ctrl, per=12):
    out = []
    pts = [ctrl[0]] + ctrl + [ctrl[-1]]
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = [np.array(p, float) for p in pts[i - 1:i + 3]]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(np.array(ctrl[-1], float))
    return out


# ------------------------------------------------------------------ vegetation
TRUNK = (0.16, 0.11, 0.08)
PINE = [(0.05, 0.11, 0.03), (0.04, 0.095, 0.035), (0.065, 0.13, 0.035), (0.05, 0.1, 0.045)]
SHRUB = [(0.11, 0.18, 0.05), (0.09, 0.15, 0.045), (0.14, 0.19, 0.06)]


PINE_SRC = ["mountain_pine.glb", "mountain_pine_b.glb"]   # the wind-bent pines LANDMARKS made (pc/assets/architecture)
_PINES = None


def recolour(m, src):
    """Give a decimated mesh the colours of the nearest vertex of the mesh it came from."""
    kd = KDTree(len(src.v))
    for i, p in enumerate(src.v):
        kd.insert(Vector(p), i)
    kd.balance()
    m.c = np.array([src.c[kd.find(Vector(p))[1]] for p in m.v])
    return m


def pine_templates():
    """The project's mountain pines, read once: flat vertex colours (alpha 1) from their materials,
    canopy turned to +x, height 1, trunk foot at the origin; a near (lod 0) and a far (lod 1) cut."""
    global _PINES
    if _PINES is not None:
        return _PINES
    _PINES = []
    for fn in PINE_SRC:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "pc", "assets", "architecture", fn))
        new = [o for o in bpy.data.objects if o not in before]
        m = M()
        for ob in new:
            if ob.type != 'MESH':
                continue
            me = ob.data
            cols = []
            for mat in me.materials:
                col = (0.1, 0.1, 0.1)
                if mat and mat.node_tree:
                    for n in mat.node_tree.nodes:
                        if n.type == "BSDF_PRINCIPLED":
                            col = tuple(n.inputs["Base Color"].default_value)[:3]
                leafy = col[1] > col[0] * 1.3
                # a little brighter than in the town so they still read green through the haze
                cols.append(tuple(min(1.0, x * (1.5 if leafy else 1.2)) for x in col) + (1.0,))
            mw = ob.matrix_world
            v = [tuple(mw @ vv.co) for vv in me.vertices]
            vc = [(0.1, 0.1, 0.1, 1.0)] * len(v)
            for poly in me.polygons:
                for i in poly.vertices:
                    vc[i] = cols[poly.material_index] if cols else vc[i]
            m.add(M(v, [tuple(poly.vertices) for poly in me.polygons], vc))
        for ob in new:
            bpy.data.objects.remove(ob)
        # canopy direction: where the green leans
        leaf = m.c[:, 1] > m.c[:, 0] * 1.3
        d = m.v[leaf, :2].mean(axis=0)
        a = -math.atan2(d[1], d[0])
        rot = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        h = m.v[:, 2].max()
        m.v = (m.v @ rot.T) / h
        # the model is a hundred small intersecting cones and blades: fuse them into one skin
        # (voxel remesh, ~8 cm at its own size), then cut that down; loose bits snap back on
        fused = remesh(m, float(os.environ.get("PINE_VOXEL", "0.011")))
        lod0 = snap_islands(drop_crumbs(recolour(decimate(fused, int(os.environ.get("PINE_TRIS", "200"))), m)))
        lod1 = snap_islands(drop_crumbs(recolour(decimate(fused, 84), m), 4))
        _PINES.append((lod0, lod1))
    return _PINES


def drop_crumbs(m, min_faces=8):
    """Remove the small islands decimation leaves (a needle clump shrunk to a few faces)."""
    par = list(range(len(m.v)))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for f in m.f:
        for i in f[1:]:
            a, b = root(f[0]), root(i)
            if a != b:
                par[a] = b
    count = {}
    for f in m.f:
        count[root(f[0])] = count.get(root(f[0]), 0) + 1
    keep = [f for f in m.f if count[root(f[0])] >= min_faces]
    used = sorted({i for f in keep for i in f})
    remap = {o: n for n, o in enumerate(used)}
    return M(m.v[used], [tuple(remap[i] for i in f) for f in keep], m.c[used])


def islands(m):
    par = list(range(len(m.v)))

    def root(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for f in m.f:
        for i in f[1:]:
            a, b = root(f[0]), root(i)
            if a != b:
                par[a] = b
    groups = {}
    for i in {i for f in m.f for i in f}:
        groups.setdefault(root(i), []).append(i)
    return sorted(groups.values(), key=len, reverse=True)


def snap_islands(m):
    """Decimation shrinks the needle clumps off their branches: move each loose clump onto
    the nearest part already held (it goes 15% past the gap, so it sits a little inside)."""
    parts = islands(m)
    held = list(parts[0])
    rest = parts[1:]
    while rest:
        kd = KDTree(len(held))
        for i in held:
            kd.insert(Vector(m.v[i]), i)
        kd.balance()
        best = None
        for k, part in enumerate(rest):
            for i in part:
                co, j, d = kd.find(Vector(m.v[i]))
                if best is None or d < best[0]:
                    best = (d, k, np.array(co) - m.v[i])
        d, k, gap = best
        part = rest.pop(k)
        if d > 0.002:
            m.v[part] += gap * 1.15
        held += part
    return m


def far_pine(m, leaf):
    """The far cut of a pine: three green lumps where its canopy masses are, each drawn down
    to a point at the trunk's foot (so it stands in the rock), 24 triangles."""
    p = m.v[leaf]
    order = np.argsort(p[:, 0])
    out = M()
    for part in np.array_split(order, 3):
        q = p[part]
        c = q.mean(axis=0)
        e = np.maximum(q.std(axis=0) * 1.7, 0.04)
        v = [(c[0] + e[0], c[1], c[2]), (c[0], c[1] + e[1], c[2]), (c[0] - e[0], c[1], c[2]),
             (c[0], c[1] - e[1], c[2]), (c[0], c[1], c[2] + e[2]), (0.0, 0.0, -0.05)]
        f = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
        g = tuple(m.c[leaf][:, :3].mean(axis=0)) + (1.0,)
        out.add(M(v, f, [g] * 5 + [tuple(m.c[~leaf][:, :3].mean(axis=0)) + (1.0,)]))
    return out


def pine(base, height, rng, lod=0, lean=(0.0, 0.0)):
    """One of the project's wind-bent pines, scaled to `height`, its canopy reaching outwards
    (along `lean`, or away from the piece's axis) and tipped a little over the drop."""
    t = pine_templates()[rng.randrange(len(PINE_SRC))][min(lod, 1)]
    bx, by, bz = base
    out = lean if (lean[0] or lean[1]) else (bx, by)
    yaw = math.atan2(out[1], out[0]) + rng.uniform(-0.7, 0.7)
    tilt = rng.uniform(0.0, 0.2) + (0.15 if (lean[0] or lean[1]) else 0.0)
    s = height * rng.uniform(0.9, 1.1)
    v = t.v * s
    # tip over towards +x, then turn to the yaw
    ct, st = math.cos(tilt), math.sin(tilt)
    v = np.stack([v[:, 0] * ct + v[:, 2] * st, v[:, 1], -v[:, 0] * st + v[:, 2] * ct], axis=1)
    cy, sy = math.cos(yaw), math.sin(yaw)
    v = np.stack([v[:, 0] * cy - v[:, 1] * sy, v[:, 0] * sy + v[:, 1] * cy, v[:, 2]], axis=1)
    v += np.array([bx, by, bz - 0.04 * s])
    shade = rng.uniform(0.85, 1.12)
    c = t.c.copy()
    c[:, :3] = np.clip(c[:, :3] * shade, 0, 1)
    return M(v, list(t.f), c)


def shrub(base, size, rng, lod=0):
    """A low lumpy cushion of green (a squashed, jittered octahedron, split once near)."""
    bx, by, bz = base
    oct_v = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    oct_f = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    v, f = [np.array(p, float) for p in oct_v], list(oct_f)
    if lod == 0 and size > 2.6:
        mid = {}

        def mp(i, j):
            k = (min(i, j), max(i, j))
            if k not in mid:
                q = v[i] + v[j]
                v.append(q / np.linalg.norm(q))
                mid[k] = len(v) - 1
            return mid[k]
        f2 = []
        for a, b, c in f:
            ab, bc, ca = mp(a, b), mp(b, c), mp(c, a)
            f2 += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        f = f2
    ang = rng.uniform(0, 6.3)
    out = []
    for p in v:
        j = rng.uniform(0.75, 1.2)
        x, y = p[0] * math.cos(ang) - p[1] * math.sin(ang), p[0] * math.sin(ang) + p[1] * math.cos(ang)
        z = p[2] * (0.55 if p[2] > 0 else 0.45)
        out.append((bx + x * size * j, by + y * size * j * rng.uniform(0.7, 1.0), bz + size * 0.1 + z * size * j))
    col = SHRUB[rng.randrange(len(SHRUB))]
    cs = [tuple(min(1.0, x * rng.uniform(0.85, 1.15)) for x in col) + (1.0,) for _ in out]
    return M(out, f, cs)


def plant(rock_mesh, rng, spots, lod):
    """The pines and shrubs at the chosen spots [(kind, point, size, lean)]."""
    m = M()
    npine = 0
    # the spots were found on the near model: set them onto this model's own surface
    bvh = BVHTree.FromPolygons([Vector(q) for q in rock_mesh.v], rock_mesh.f)
    moved = []
    for kind, p, size, lean in spots:
        co, nrm, _, d = bvh.find_nearest(Vector(p))
        if co is not None and d > 0.05:
            p = tuple(co - nrm * 0.4)
        moved.append((kind, p, size, lean))
    for kind, p, size, lean in moved:
        r2 = random.Random(hash((round(p[0], 2), round(p[1], 2))) & 0xFFFF)
        if kind == "pine":
            npine += 1
            if lod == 1 and npine % 2 == 0:      # far away every other pine is enough
                continue
            m.add(pine(p, size, r2, lod, lean))
        elif lod == 0 or size > 2.5:
            m.add(shrub(p, size, r2, lod))
    return m


def find_spots(rock, rng, H, n_pines, n_shrubs, top_frac=0.8, pine_h=(7, 12), shrub_s=(1.5, 3.5), min_nz=0.62,
               ledges=0, side_pines=0):
    """Places on the rock's head (and ledges) where pines and shrubs can stand:
    rays straight down, kept where the ground is level enough and high up."""
    bvh = BVHTree.FromPolygons([Vector(p) for p in rock.v], rock.f)
    lo, hi = rock.v.min(axis=0), rock.v.max(axis=0)
    spots = []
    tries = 0
    n_pines = max(1, round(n_pines * 0.4))
    side_pines = min(side_pines, 2)
    want = [("pine", n_pines), ("shrub", n_shrubs)]
    for kind, count in want:
        got = 0
        while got < count and tries < 4000:
            tries += 1
            x, y = rng.uniform(lo[0], hi[0]), rng.uniform(lo[1], hi[1])
            hit, nrm, _, _ = bvh.ray_cast(Vector((x, y, hi[2] + 10)), Vector((0, 0, -1)))
            if hit is None or nrm.z < (min_nz if kind == "pine" else 0.3) or hit.z < H * top_frac:
                continue
            if any((Vector(s[1]) - hit).length < (7.0 if kind == "pine" else 2.5) for s in spots):
                continue
            size = rng.uniform(*pine_h) if kind == "pine" else rng.uniform(*shrub_s)
            spots.append((kind, (hit.x, hit.y, hit.z - 0.3), size, (0.0, 0.0)))
            got += 1
    # pines growing out of the sheer sides, leaning out over the drop
    got = 0
    while got < side_pines and tries < 8000:
        tries += 1
        z = rng.uniform(H * 0.45, H * 0.97)
        a = rng.uniform(0, 2 * math.pi)
        d = Vector((math.cos(a), math.sin(a), 0))
        org = Vector((0, 0, z)) + d * (max(hi[0] - lo[0], hi[1] - lo[1]) + 20)
        hit, nrm, _, _ = bvh.ray_cast(org, -d)
        if hit is None:
            continue
        size = rng.uniform(pine_h[0] * 0.7, pine_h[1] * 0.8)
        out = Vector((nrm.x, nrm.y, 0)).normalized() * size * 0.45
        spots.append(("pine", (hit.x - nrm.x * 0.6, hit.y - nrm.y * 0.6, hit.z), size, (out.x, out.y)))
        got += 1
    return spots


# ------------------------------------------------------------------ colours
GREY = np.array([0.56, 0.57, 0.6])
MOSS = np.array([0.27, 0.42, 0.14])
STAIN = np.array([0.36, 0.35, 0.36])
WARM = np.array([0.62, 0.52, 0.42])


def colour_karst(m, H, seed, moss=1.0, grey=GREY, alpha=0.5, foot_green=True):
    n = vertex_normals(m)
    beds = BEDS.get(seed, []) + BEDS.get(seed + 1, []) if seed == 11 else BEDS.get(seed, [])
    c = np.zeros((len(m.v), 4))
    for i, (p, nn) in enumerate(zip(m.v, n)):
        x, y, z = p
        col = grey.copy()
        # rain streaks: long dark and warm stains running down the walls
        s = fbm(x * 0.07, y * 0.07, z * 0.005, 3, seed + 11)
        col = col * (1.0 - 0.38 * smooth(0.05, 0.4, s))
        w = fbm(x * 0.05, y * 0.05, z * 0.01, 2, seed + 21)
        col = col + (WARM - col) * 0.45 * smooth(0.15, 0.45, w)
        # caves of the grooves and the undersides stay dark
        col *= 0.72 + 0.28 * smooth(-0.6, 0.2, nn[2] + 0.4)
        # pale weathered tops on the ledges and towards the head
        col = col + (np.array([0.74, 0.73, 0.7]) - col) * 0.45 * smooth(0.2, 0.6, nn[2]) * (0.6 + 0.4 * smooth(0, H, z))
        # dark wet streaks running down from the ledges (thin, in the angle; fading downwards)
        above = [zp for zp in beds if zp > z and zp - z < 22.0]
        if above:
            zp = min(above)
            st = smooth(0.15, 0.45, fbm(x * 0.28, y * 0.28, zp * 0.37, 2, seed + 31))
            col *= 1.0 - 0.5 * st * math.exp(-(zp - z) / 9.0)
        # lichen: pale yellow-grey and rusty patches
        li = fbm(x * 0.07 + 3.1, y * 0.07, z * 0.07, 3, seed + 41)
        lc = np.array([0.74, 0.7, 0.52]) if fbm(x * 0.03, y * 0.03, z * 0.03, 2, seed + 43) > 0 else np.array([0.64, 0.5, 0.33])
        col = col + (lc - col) * 0.55 * smooth(0.3, 0.42, li) * smooth(0.1, -0.4, nn[2])
        # moss and grass wherever the rock faces up, thickest on the head
        up = smooth(0.25, 0.75, nn[2]) * moss
        head = smooth(H * 0.7, H * 0.95, z) * smooth(0.0, 0.4, nn[2])
        g = min(1.0, up * (0.55 + 0.45 * smooth(-0.3, 0.3, fbm(x * 0.15, y * 0.15, z * 0.15, 2, seed))) + head * moss)
        if foot_green:
            g = max(g, 0.5 * smooth(6.0, 0.0, z) * moss)
        col = col + (MOSS * (0.8 + 0.3 * fbm(x * 0.2, y * 0.2, z * 0.2, 2, seed + 5)) - col) * g
        c[i, :3] = np.clip(col, 0, 1)
        c[i, 3] = alpha if g < 0.85 else alpha * 0.8
    m.c = c
    return m


DANXIA = [np.array([0.66, 0.36, 0.25]), np.array([0.6, 0.47, 0.37]), np.array([0.5, 0.27, 0.2]),
          np.array([0.7, 0.42, 0.28]), np.array([0.56, 0.38, 0.3])]


def colour_danxia(m, H, seed, band=4.5):
    n = vertex_normals(m)
    c = np.zeros((len(m.v), 4))
    for i, (p, nn) in enumerate(zip(m.v, n)):
        x, y, z = p
        zz = z + 2.5 * fbm(x * 0.012, y * 0.012, 0.3, 2, seed) + 0.8 * fbm(x * 0.05, y * 0.05, 0.9, 2, seed + 1)
        k = math.floor(zz / band)
        # beds come in packages of like colour, each bed a little lighter or darker
        pk = math.floor(zz / (band * 3.3) + 0.5 * hash01(k // 3, seed + 7))
        col = DANXIA[int(hash01(pk, seed) * len(DANXIA)) % len(DANXIA)] * (0.88 + 0.24 * hash01(k, seed + 3))
        # thin pale seams between the beds
        fr = zz / band - k
        col = col + (np.array([0.72, 0.6, 0.48]) - col) * (0.6 * smooth(0.86, 0.97, fr))
        s = fbm(x * 0.08, y * 0.08, z * 0.006, 3, seed + 3)
        col *= 1.0 - 0.35 * smooth(0.1, 0.45, s)
        col *= 0.75 + 0.25 * smooth(-0.6, 0.2, nn[2] + 0.4)
        g = smooth(0.55, 0.85, nn[2]) * (0.5 + 0.5 * smooth(-0.2, 0.3, fbm(x * 0.12, y * 0.12, z * 0.1, 2, seed)))
        g = max(g, smooth(H * 0.8, H, z) * smooth(0.3, 0.6, nn[2]))
        col = col + (np.array([0.4, 0.45, 0.2]) - col) * g * 0.9
        c[i, :3] = np.clip(col, 0, 1)
        c[i, 3] = 0.0 + 0.15 * g
    m.c = c
    return m


# ------------------------------------------------------------------ the pieces
PIECES = {}


def piece(fn):
    PIECES[fn.__name__] = fn
    return fn


def finish(hi, H, seed, colour, t0, t1, veg=None):
    """hi -> (lod0, lod1): decimated, coloured, with vegetation (veg(rock0, rng) -> spots)."""
    rng = random.Random(seed)
    r0 = decimate(hi, t0)
    r1 = decimate(hi, t1)
    colour(r0)
    colour(r1)
    if veg:
        spots = veg(r0, rng)
        r0.add(plant(r0, rng, spots, 0))
        # the far level keeps the pines (one crown each) and the bigger shrubs
        r1.add(plant(r1, rng, spots, 1))
    return r0, r1


def karst_veg(H, pines, shrubs, side=0, pine_h=(9, 15), top_frac=0.82):
    return lambda rock, rng: find_spots(rock, rng, H, pines, shrubs, top_frac, pine_h, side_pines=side)


def bump(t, at, w):
    return math.exp(-((t - at) / w) ** 2)


def remesh(m, voxel):
    """Fuse overlapping forms into one closed surface (voxel remesh)."""
    ob = to_object(m, "remesh")
    mod = ob.modifiers.new("rm", 'REMESH')
    mod.mode = 'VOXEL'
    mod.voxel_size = voxel
    mod.adaptivity = 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    out = M(np.array([v.co[:] for v in me.vertices]), [tuple(p.vertices) for p in me.polygons])
    old = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(old)
    bpy.data.meshes.remove(me)
    return out


@piece
def karst_tower_a():
    """The classic: 125 m, a flared foot, a narrow waist, a bulge, an
    overhanging brow under a rounded green head; leaning, cleft, fluted."""
    H, R = 125.0, 14.0
    prof = lambda t: 1.2 - 0.5 * t + 0.25 * bump(t, 0.58, 0.13) + 0.32 * bump(t, 0.9, 0.06) + 0.25 * bump(t, 0.0, 0.12)
    hi = lathe(H, R, prof, flutes=13, flute_d=0.1, lean=(10.0, -5.0), seed=3, cross=0.3, dome=0.55, notch_d=0.09,
               steps=[(0.33, 0.07), (0.71, 0.06)], chips=5)
    return H, finish(hi, H, 3, lambda m: colour_karst(m, H, 3), 4300, 500, karst_veg(H, 10, 14, side=3))


@piece
def karst_tower_b():
    """85 m and broad: tapering in two steps, a notch halfway, a head that hangs over."""
    H, R = 85.0, 20.0
    prof = lambda t: 1.15 - 0.42 * t - 0.12 * smooth(0.42, 0.5, t) + 0.1 * bump(t, 0.3, 0.1) + 0.3 * bump(t, 0.88, 0.07) - 0.16 * bump(t, 0.64, 0.07)
    hi = lathe(H, R, prof, flutes=16, flute_d=0.08, lean=(-7.0, 4.0), seed=5, cross=0.32, dome=0.45, notches=6, notch_d=0.1,
               steps=[(0.22, 0.06)], chips=6)
    return H, finish(hi, H, 5, lambda m: colour_karst(m, H, 5), 3900, 420, karst_veg(H, 12, 16, side=3, top_frac=0.8))


@piece
def karst_tower_c():
    """A 170 m needle, sheer and leaning, swelling twice on its way up, a few pines clinging to it."""
    H, R = 170.0, 11.0
    prof = lambda t: 1.3 - 0.62 * t + 0.18 * bump(t, 0.35, 0.08) + 0.2 * bump(t, 0.7, 0.07) + 0.25 * bump(t, 0.93, 0.05) - 0.2 * bump(t, 0.52, 0.06)
    hi = lathe(H, R, prof, flutes=10, flute_d=0.12, lean=(14.0, 8.0), seed=7, cross=0.34, dome=0.65, notches=6, rings=140,
               steps=[(0.42, 0.06), (0.8, 0.05)], chips=6)
    return H, finish(hi, H, 7, lambda m: colour_karst(m, H, 7), 4700, 520, karst_veg(H, 6, 8, side=5, pine_h=(8, 13)))


@piece
def karst_tower_d():
    """A 58 m haystack hill: wide at the foot, bulging, a round green head (Guilin)."""
    H, R = 58.0, 25.0
    prof = lambda t: 1.05 - 0.5 * t ** 1.3 + 0.1 * bump(t, 0.5, 0.15)
    hi = lathe(H, R, prof, flutes=14, flute_d=0.06, lean=(4.0, 2.0), seed=9, cross=0.25, dome=0.95, notches=2, rings=90, chips=4)
    col = lambda m: colour_karst(m, H, 9, moss=1.3)
    return H, finish(hi, H, 9, col, 3400, 380, karst_veg(H, 16, 14, top_frac=0.6, pine_h=(8, 13)))


@piece
def karst_twin():
    """Two towers (100 m and 64 m) grown together at the foot, leaning apart."""
    H = 100.0
    a = lathe(100.0, 13.0, lambda t: 1.15 - 0.45 * t + 0.2 * bump(t, 0.5, 0.12) + 0.28 * bump(t, 0.9, 0.06),
              flutes=12, flute_d=0.1, lean=(-9.0, 3.0), seed=11, cross=0.3, rings=100, steps=[(0.45, 0.06)], chips=4)
    b = lathe(64.0, 12.0, lambda t: 1.2 - 0.4 * t + 0.25 * bump(t, 0.85, 0.08), flutes=11, flute_d=0.09,
              lean=(10.0, -3.0), seed=12, cross=0.3, rings=80, under=21.0, chips=3)
    b.v += np.array([20.0, 6.0, 0.0])
    hi = remesh(a.add(b), 0.9)
    return H, finish(hi, H, 11, lambda m: colour_karst(m, H, 11), 4100, 460,
                     lambda rock, rng: find_spots(rock, rng, H, 14, 14, 0.55, (8, 14), side_pines=3))


def column_wall(seed, length, heights, depth, r_range, n):
    """A cliff face of fused columns: n towers along x (heights(u) for u in
    0..1, the face towards -y), and a buried mass behind them."""
    rng = random.Random(seed)
    m = M()
    for k in range(n):
        u = (k + 0.5) / n
        x = -length / 2 + length * u + rng.uniform(-0.25, 0.25) * length / n
        h = heights(u) * rng.uniform(0.85, 1.1)
        r = rng.uniform(*r_range)
        prof = (lambda a, b: (lambda t: 1.15 - 0.4 * t + a * bump(t, 0.55, 0.12) + b * bump(t, 0.9, 0.07)))(
            rng.uniform(0.0, 0.2), rng.uniform(0.1, 0.3))
        c = lathe(h, r, prof, seg=40, rings=int(30 + h * 0.4), flutes=rng.randint(7, 11), flute_d=0.1,
                  lean=(rng.uniform(-4, 4), rng.uniform(-3, 2)), seed=seed * 10 + k, cross=0.3,
                  dome=rng.uniform(0.7, 1.1), notches=3, under=25.0, chips=3,
                  steps=[(rng.uniform(0.3, 0.7), rng.uniform(0.05, 0.1))])
        # depth: every other column stands back (a gully), some come forward as buttresses
        dy = rng.uniform(4.0, 9.0) if k % 2 else -rng.uniform(0.0, 5.0)
        c.v += np.array([x, dy + abs(u - 0.5) * 6.0, 0.0])
        m.add(c)
    # a skirt of scree along the foot of the face
    for k in range(int(length / 9)):
        sx = -length / 2 + length * (k + rng.uniform(0.1, 0.9)) / int(length / 9)
        sz = rng.uniform(2.5, 5.0)
        b = boulder_mesh((rng.uniform(4.0, 7.0), rng.uniform(3.0, 5.0), sz), seed * 7 + k, 7)
        b.v += np.array([sx, -r_range[1] * rng.uniform(0.9, 1.3), rng.uniform(-1.0, 1.0)])
        m.add(b)
    # behind: the mountain the wall belongs to (low, broad, buried in the slope)
    for k in range(3):
        b, q = blob(16, (length * 0.22, depth, heights(0.2 + 0.3 * k) * 0.35), -25.0, 0.8, seed + k)
        b.v += np.array([-length * 0.32 + length * 0.32 * k, depth * 0.9, 0.0])
        m.add(b)
    return m


@piece
def cliff_slab_a():
    """A cliff face 140 m long of fused columns, 60-90 m high, highest left
    of the middle; its face looks along -y, its back goes into the mountain."""
    hi = column_wall(21, 120.0, lambda u: 62.0 + 26.0 * bump(u, 0.35, 0.3), 14.0, (10.0, 15.0), 9)
    hi = remesh(hi, 0.75)
    H = float(hi.v[:, 2].max())
    col = lambda mm: colour_karst(mm, H, 21, moss=1.1)
    return H, finish(hi, H, 21, col, 4000, 440,
                     lambda rock, rng: find_spots(rock, rng, H, 14, 18, 0.5, (8, 14), side_pines=4))


@piece
def cliff_slab_b():
    """A taller face, 90 m long, stepping up from 50 m to a 115 m horn at one end."""
    hi = column_wall(31, 75.0, lambda u: 48.0 + 68.0 * u ** 1.6, 12.0, (9.0, 13.0), 7)
    hi = remesh(hi, 0.7)
    H = float(hi.v[:, 2].max())
    col = lambda mm: colour_karst(mm, H, 31)
    return H, finish(hi, H, 31, col, 4100, 480,
                     lambda rock, rng: find_spots(rock, rng, H, 10, 14, 0.35, (8, 13), side_pines=4))


def danxia(W, D, H, seed, band, steps, round_=0.5, n=52, step_w=0.06, lean=(0.0, 0.0), chips=0):
    """Red sandstone: a rounded block stepping in by its beds in soft, rounded
    terraces, thin wavy strata with the soft beds weathered back."""
    m, q = blob(n, (W, D, H / 2 + 12.5), -25.0, round_, seed)
    v = m.v
    rng = random.Random(seed)
    terr = sorted(rng.uniform(0.2, 0.85) for _ in range(steps))
    for i, p in enumerate(v):
        x, y, z = p
        u = q[i]
        hd = math.hypot(u[0], u[1])
        if z > 0:
            z = z * (0.9 + 0.1 * (1 - hd)) * (1 + 0.08 * fbm(x * 0.02, y * 0.02, 0.4, 2, seed))
        t = max(z, 0) / H
        # rounded terraces: wide soft shoulders, uneven round the block
        inset = 0.0
        for k, at in enumerate(terr):
            at += 0.06 * fbm(u[0] * 1.3, u[1] * 1.3, k * 2.7, 2, seed + k)
            inset += (0.05 + 0.07 * hash01(k, seed + 5)) * smooth(at - step_w, at + step_w, t)
        # thin wavy beds; the soft ones weathered back into rounded grooves
        zz = z + 2.5 * fbm(x * 0.012, y * 0.012, 0.3, 2, seed) + 0.8 * fbm(x * 0.05, y * 0.05, 0.9, 2, seed + 1)
        k = math.floor(zz / band)
        fr = zz / band - k
        soft = hash01(k, seed + 1)
        groove = (0.5 - 0.5 * math.cos(2 * math.pi * fr)) * (0.6 + 0.4 * soft)
        rec = 0.028 * groove * smooth(-2, 4, z)
        # a few alcoves (honeycomb weathering) in the soft beds
        alc = 0.05 * smooth(0.55, 0.8, fbm(x * 0.06, y * 0.06, z * 0.09, 2, seed + 4)) * soft
        sc = 1.0 - inset - rec - alc + 0.03 * fbm(x * 0.04, y * 0.04, z * 0.04, 3, seed + 2) - 0.12 * t * t
        lx, ly = lean[0] * t * t, lean[1] * t * t
        if hd > 1e-3 and abs(u[2]) < 0.999:
            v[i] = (x * sc + lx, y * sc + ly, z)
        else:
            v[i] = (x + lx, y + ly, z)
    if chips:
        joints = [H * at for at in terr] + [H * rng.uniform(0.1, 0.9) for _ in range(4)]
        chip(m, rng, sorted(joints), chips, lambda z: (lean[0] * (max(z, 0) / H) ** 2, lean[1] * (max(z, 0) / H) ** 2))
    return m


@piece
def danxia_buttress_a():
    """A broad buttress of red sandstone, 70 m wide and 60 m high, stepping
    in by its beds, a green fleece on its head."""
    H = 60.0
    m = danxia(36.0, 22.0, H, 41, 2.2, 3, 0.6)
    return H, finish(m, H, 41, lambda mm: colour_danxia(mm, H, 41, 2.2), 4800, 600,
                     lambda rock, rng: find_spots(rock, rng, H, 5, 20, 0.72, (5, 9), shrub_s=(1.8, 3.5)))


@piece
def danxia_buttress_b():
    """A Danxia tower: 85 m high, sheer, banded, round-headed."""
    H = 85.0
    m = danxia(19.0, 17.0, H, 43, 2.6, 4, 0.6, step_w=0.018, lean=(7.0, -3.0), chips=4)
    return H, finish(m, H, 43, lambda mm: colour_danxia(mm, H, 43, 2.6), 4800, 640,
                     lambda rock, rng: find_spots(rock, rng, H, 4, 12, 0.78, (5, 9), shrub_s=(1.8, 3.5)))


@piece
def stone_arch():
    """A natural arch: two fluted legs and a thinning bridge, 64 m across and 48 m high."""
    S, Hc = 30.0, 48.0
    ctrl = [(-S, 0, -22), (-S - 1, 0, 6), (-S + 1, 0, 24), (-S * 0.6, 0, 40), (0, 0, Hc - 3),
            (S * 0.6, 0, 41), (S - 2, 0, 26), (S + 1, 0, 6), (S, 0, -22)]
    path = catmull(ctrl, 14)

    def radii(t):
        mid = math.sin(math.pi * t)                  # 0 at the feet, 1 at the crown
        return (11.0 - 6.5 * mid ** 1.5, 13.0 - 5.0 * mid)
    m = sweep(path, radii, seg=64, seed=51, detail=0.1)
    # flutes down the legs
    for i, p in enumerate(m.v):
        x, y, z = p
        g = (0.5 + 0.5 * math.cos(math.atan2(y, x - math.copysign(S, x)) * 9)) ** 4 * smooth(30, 5, z)
        d = Vector((x - math.copysign(S, x), y, 0))
        if d.length > 1e-3:
            d.normalize()
            m.v[i] = (x - d.x * g * 1.4, y - d.y * g * 1.4, z)
    H = Hc + 9
    col = lambda mm: colour_karst(mm, H, 51, grey=np.array([0.6, 0.55, 0.5]), alpha=0.32)
    return H, finish(m, H, 51, col, 5200, 680,
                     lambda rock, rng: find_spots(rock, rng, H, 5, 10, 0.68, (5, 9)))


@piece
def crag_balanced():
    """A fractured, angular block 15 m long tipped on the narrow worn head of a rough
    pedestal, overhanging it on one side and touching it on a small patch."""
    H0 = 22.0
    ped = lathe(H0, 6.5, lambda t: 1.0 - 0.45 * t ** 1.3 + 0.07 * math.sin(t * 7 + 1), flutes=7, flute_d=0.16,
                seed=61, cross=0.38, dome=0.12, notches=4, notch_d=0.12, rings=60, seg=56, under=15.0,
                lean=(2.0, -1.0))
    rng = random.Random(64)
    b, q = blob(22, (8.0, 5.5, 5.0), 0.0, 0.35, 64)
    b = facet(b, (0, 0, 5.0), 16, rng, (0.45, 0.8))
    for i, p in enumerate(b.v):
        b.v[i] = p * (1 + 0.035 * fbm(p[0] * 0.3, p[1] * 0.3, p[2] * 0.3, 3, 65))
    # tip it 14 degrees about y, then rest its lowest point 0.8 m into the pedestal's head, off centre
    a_ = math.radians(14)
    x, z = b.v[:, 0].copy(), b.v[:, 2].copy()
    b.v[:, 0] = x * math.cos(a_) + z * math.sin(a_)
    b.v[:, 2] = -x * math.sin(a_) + z * math.cos(a_)
    top = ped.v[np.hypot(ped.v[:, 0] - 2.5, ped.v[:, 1] + 1.0) < 1.5, 2].max()
    low = b.v[np.argmin(b.v[:, 2])]
    b.v += np.array([2.5 - low[0], -1.0 - low[1], top - low[2] - 0.8])
    hi = remesh(ped.add(b), 0.45)
    H = float(hi.v[:, 2].max())
    col = lambda mm: colour_karst(mm, H, 61, moss=0.45, grey=np.array([0.58, 0.56, 0.54]), alpha=0.4)
    return H, finish(hi, H, 61, col, 2600, 420,
                     lambda rock, rng: find_spots(rock, rng, H, 2, 4, 0.8, (4, 6), min_nz=0.6))


@piece
def crag_overhang():
    """A crag 40 m high leaning out over its foot, a pine reaching from its brow."""
    H = 40.0
    hi = lathe(H, 9.0, lambda t: 0.85 + 0.5 * t ** 2 - 0.15 * math.sin(t * 6), flutes=10, flute_d=0.09,
               lean=(16.0, 3.0), seed=71, cross=0.25, dome=0.3, notches=4, rings=80, seg=72)
    col = lambda mm: colour_karst(mm, H, 71, moss=1.0)
    return H, finish(hi, H, 71, col, 3000, 420,
                     lambda rock, rng: find_spots(rock, rng, H, 4, 6, 0.8, (5, 9), side_pines=2))


def boulder_mesh(dims, seed, planes=9):
    rng = random.Random(seed)
    b, q = blob(26, dims, -dims[2] * 0.5, 0.88, seed)
    b = facet(b, (0, 0, dims[2] * 0.5), planes, rng)
    for i, p in enumerate(b.v):
        b.v[i] = p * (1 + 0.05 * fbm(p[0] * 0.2, p[1] * 0.2, p[2] * 0.2, 3, seed))
    return b


@piece
def boulder_a():
    """A rounded grey boulder about 12 m across."""
    hi = boulder_mesh((6.5, 5.0, 4.0), 81)
    H = float(hi.v[:, 2].max())
    return H, finish(hi, H, 81, lambda m: colour_karst(m, H, 81, moss=0.9), 1300, 260)


@piece
def boulder_b():
    """A tall split block, 8 m across and 9 m high."""
    hi = boulder_mesh((4.2, 3.6, 5.5), 82, 11)
    H = float(hi.v[:, 2].max())
    return H, finish(hi, H, 82, lambda m: colour_karst(m, H, 82, moss=0.7), 1200, 240)


@piece
def boulder_c():
    """A red sandstone block for the desert edge, 10 m across."""
    hi = boulder_mesh((5.5, 4.5, 3.2), 83, 7)
    H = float(hi.v[:, 2].max())
    return H, finish(hi, H, 83, lambda m: colour_danxia(m, H, 83, 1.4), 1200, 240)


@piece
def scree_pile():
    """A fan of fallen blocks (1-4 m) heaped against a wall's foot, 26 m across."""
    rng = random.Random(91)
    rocks = []
    hi = M()
    for k in range(22):
        r = rng.uniform(1.0, 3.6) * (1.25 if k < 5 else 1.0)
        if not rocks:
            c = np.array([0.0, 0.0, r * 0.3])
        else:
            pr, prr = rocks[rng.randrange(len(rocks))]
            a = rng.uniform(-math.pi * 0.95, math.pi * -0.05)     # the fan opens towards -y
            c = pr + np.array([math.cos(a), math.sin(a), 0.0]) * (prr + r) * 0.62
            c[2] = r * 0.25 + max(0.0, 3.0 - np.hypot(c[0], c[1]) * 0.25)
        rocks.append((c, r))
        b = boulder_mesh((r, r * rng.uniform(0.7, 1.0), r * rng.uniform(0.55, 0.85)), 900 + k, 6)
        b.v += c - np.array([0, 0, r * 0.3])
        hi.add(b)
    H = float(hi.v[:, 2].max())
    return H, finish(hi, H, 91, lambda m: colour_karst(m, H, 91, moss=0.6), 2200, 480)


# ------------------------------------------------------------------ output
def material():
    mat = bpy.data.materials.get("peak") or bpy.data.materials.new("peak")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.92
    # (no colour node: with none in the tree the exporter writes the active
    # colour attribute with its alpha, which carries the rock / grey / leaf mask)
    return mat


def make_object(m, name, mat):
    ob = to_object(m, name)
    me = ob.data
    attr = me.color_attributes.new("Col", 'FLOAT_COLOR', 'POINT')
    attr.data.foreach_set("color", m.c.astype(np.float32).ravel())
    me.color_attributes.active_color = attr
    me.attributes.default_color_name = "Col"
    me.materials.append(mat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    try:
        me.set_sharp_from_angle(angle=math.radians(58))
    except AttributeError:
        me.use_auto_smooth = True
        me.auto_smooth_angle = math.radians(58)
    me.update()
    return ob


def footprint(m):
    """The piece's cut through the ground (z 0..4 m): x and Godot-z ranges and the radius round the origin."""
    sel = m.v[(m.v[:, 2] > -0.5) & (m.v[:, 2] < 4.0)]
    if len(sel) == 0:
        sel = m.v
    r = float(np.max(np.hypot(sel[:, 0], sel[:, 1])))
    # Blender y -> glTF / Godot -z
    return {"x": [round(float(sel[:, 0].min()), 2), round(float(sel[:, 0].max()), 2)],
            "z": [round(float(-sel[:, 1].max()), 2), round(float(-sel[:, 1].min()), 2)], "r": round(r, 2)}


def colliders(m, H):
    """Upright cylinders that cover the piece's cut through the ground (z 1-3 m),
    in Godot's axes: [[x, z, radius, height], ...] (radius a little inside the rock)."""
    bvh = BVHTree.FromPolygons([Vector(p) for p in m.v], m.f)
    lo, hi = m.v.min(axis=0), m.v.max(axis=0)
    step = 1.0
    xs = np.arange(lo[0], hi[0] + step, step)
    ys = np.arange(lo[1], hi[1] + step, step)
    inside = np.zeros((len(ys), len(xs)), bool)
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            # inside when a ray along +x crosses the surface an odd number of times at z = 2
            n, p = 0, Vector((x, y, 2.0))
            for _ in range(40):
                hit, _, _, _ = bvh.ray_cast(p, Vector((1, 0, 0)))
                if hit is None:
                    break
                n += 1
                p = hit + Vector((1e-3, 0, 0))
            inside[j, i] = n % 2 == 1
    total = inside.sum()
    out = []
    left = inside.copy()
    while left.sum() > 0.2 * total and len(out) < 10:
        # the cell deepest inside what is left: the centre of the next cylinder
        best, bi, bj = -1, 0, 0
        pts = np.argwhere(left)
        empty = np.argwhere(~inside)
        for (j, i) in pts[:: max(1, len(pts) // 1500)]:
            d = np.min(np.hypot(empty[:, 0] - j, empty[:, 1] - i)) if len(empty) else 99
            if d > best:
                best, bi, bj = d, i, j
        r = best * step * 0.92
        if out and r < max(2.5, out[0][2] * 0.3):
            break
        cx, cy = xs[bi], ys[bj]
        yy, xx = np.mgrid[0:len(ys), 0:len(xs)]
        left &= np.hypot(xs[xx] - cx, ys[yy] - cy) > r * 1.05
        out.append([round(float(cx), 2), round(float(-cy), 2), round(float(r), 2), round(float(min(H, 40.0)), 1)])
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    qa = "--qa" in argv
    sheet = argv[argv.index("--blend") + 1] if "--blend" in argv else ""
    names = [a for a in argv if a in PIECES] or list(PIECES)
    os.makedirs(OUT, exist_ok=True)
    man_p = os.path.join(OUT, "peaks.json")
    man = json.load(open(man_p)) if os.path.exists(man_p) else {}
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    mat = material()
    report = {}
    for name in names:
        H, (l0, l1) = PIECES[name]()
        o0 = make_object(l0, name + "_lod0", mat)
        o1 = make_object(l1, name + "_lod1", mat)
        for o in bpy.context.scene.objects:
            o.select_set(o in (o0, o1))
        p = os.path.join(OUT, name + ".glb")
        bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_yup=True,
                                  export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                                  export_normals=True, export_texcoords=False, export_materials='EXPORT')
        lo, hi = l0.v.min(axis=0), l0.v.max(axis=0)
        rock = M(l0.v, [f for f in l0.f if l0.c[f[0], 3] < 0.9])     # (without the pines)
        man[name] = {"file": name + ".glb", "height": round(float(hi[2]), 1),
                     "size": [round(float(hi[0] - lo[0]), 1), round(float(hi[2]), 1), round(float(hi[1] - lo[1]), 1)],
                     "under": round(float(-lo[2]), 1), "foot": footprint(rock), "colliders": colliders(rock, float(hi[2])), "tris": [l0.tris, l1.tris],
                     "kind": name.split("_")[0], "license": "project-original", "source": SOURCE}
        print("PEAK", name, man[name]["size"], "tris", l0.tris, l1.tris, "foot", man[name]["foot"], "cols", man[name]["colliders"])
        if qa:
            sys.path.insert(0, "/root/.claude/skills/blender-asset-qa/scripts")
            import qa_check
            for o in (o0, o1):
                r = qa_check.run(objects=[o.name], profile="game", eps=0.005, tol=0.05, uv=False)
                report[o.name] = {"pass": r["pass"], "errors": r["errors"][:6], "warnings": r["warnings"][:6],
                                  "tris": r["objects"].get(o.name, {}).get("tris")}
                print("QA", o.name, json.dumps(report[o.name]))
        if not sheet:
            for o in (o0, o1):
                me = o.data
                bpy.data.objects.remove(o)
                bpy.data.meshes.remove(me)
        else:
            o1.hide_render = True
            o1.hide_set(True)
    json.dump(man, open(man_p, "w"), indent=1, sort_keys=True)
    if qa:
        json.dump(report, open(os.environ.get("PEAKS_QA", "/dev/null"), "w"), indent=1)
    if sheet:
        bpy.ops.wm.save_as_mainfile(filepath=sheet)


if __name__ == "__main__":
    main()
